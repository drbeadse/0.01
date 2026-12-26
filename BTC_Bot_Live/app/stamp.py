#!/usr/bin/env python3
"""9.9.24: the stamp. Every recommendation and every order carries a small record of how much stands behind it:

    grade A-D, score 0-100, ready, edge_net (the measured net profit a trade of this kind and size made, percent), p (the percentage
    it is built on), p_hit (how often that was reached), n, n_eff, t and the bar t_req, robust {pass, of, worst_net}, basis, why[]

The score is a fixed sum, written before any result (research_9.9.24/PREREG.md), of what the measurement already says:
    evidence   0-40   t against the bar it had to pass, in the hold period:  40 * min(1, t / t_req)   (0 when t <= 0 or n_eff < 10)
    edge       0-20   20 when the frame has a realizable percentage (verdict alive), 10 when the verdict is 'interesting' and the
                      hold mean is positive, else 0
    robust     0-20   20 * (cells of the sensitivity sweep that stay positive / all cells)
    sample     0-10   10 when n_eff >= 30, 5 when >= 10, else 0
    quality    0-10   5 when the slippage was measured from the recorded order book (not assumed), 5 when the history store
                      passed its last check and is up to date
    grade: A from 80, B from 60, C from 40, D below. ready = grade A or B, a positive edge_net, and no active lesson against it.
The stamp RECORDS. It never blocks an order by itself: a block comes only from a lesson (lessons.py), which the user can see, switch
off and override. Pure functions on dictionaries, standard library only (livebot may import it), a few microseconds a call."""
import time

GRADES = ((80, 'A'), (60, 'B'), (40, 'C'), (0, 'D'))
SLEEVE_TF = dict(core='1d', bid='1d', swing='1w', harvest='1d', lab='1d', manual='1d')         # the frame a sleeve is read at until its own holding time is measured
SIZES = (10., 100., 1000., 10000.)
HE = dict(A='A: עבר את הרף, יציב', B='B: ראיות טובות', C='C: ראיות חלקיות', D='D: אין ראיות מספיקות')


def size_key(usd):
    """the measured order size an order of `usd` dollars is read at: the smallest one that is not smaller (a larger order costs more)"""
    try: u = float(usd or 0)
    except Exception: u = 0.
    return str(int(next((s for s in SIZES if s >= u), SIZES[-1])))


def grade_of(score): return next(g for lim, g in GRADES if score >= lim)


def make(ev):
    """ev: the evidence for one recommendation, every field optional:
       verdict, realizable (percent or None), p, hit_pct, mean_net (hold, percent), t, t_req, n, n_eff, robust {passed, of, worst_net},
       cost_assumed (bool), store_ok (bool), lessons_against (list of lesson ids), basis (text), tf, usd, cost_pct"""
    ev = ev or {}; why = []; t = ev.get('t'); t_req = ev.get('t_req') or 0; n_eff = ev.get('n_eff') if ev.get('n_eff') is not None else ev.get('n'); n_eff = float(n_eff or 0)
    e1 = 0.
    if t is not None and t > 0 and t_req > 0 and n_eff >= 10: e1 = 40. * min(1., float(t) / float(t_req))
    if e1 < 40: why.append('אין מדידה לטווח הזה' if t is None else f't בתקופת המבחן {float(t):.2f} מול רף {t_req}' if n_eff >= 10 else f'מדגם קטן ({n_eff:.0f})')
    v = ev.get('verdict'); mean = ev.get('mean_net'); e2 = 20. if ev.get('realizable') is not None and v == 'חי' else 10. if v == 'מעניין' and (mean or 0) > 0 else 0.
    if e2 < 20: why.append('אין אחוז בר-מימוש אחרי עמלה והחלקה' + (f' (פסיקה: {v})' if v else ''))
    rb = ev.get('robust') or {}; of = rb.get('of') or 0; e3 = 20. * float(rb.get('passed') or 0) / of if of else 0.
    if of and e3 < 20: why.append(f"עמידות: {rb.get('passed')} מתוך {of} תאים חיוביים")
    elif not of: why.append('אין בדיקת עמידות')
    e4 = 10. if n_eff >= 30 else 5. if n_eff >= 10 else 0.
    e5 = (0. if ev.get('cost_assumed', True) else 5.) + (5. if ev.get('store_ok') else 0.)
    if ev.get('cost_assumed', True): why.append('ההחלקה מונחת (אין הקלטה של ספר הפקודות)')
    if not ev.get('store_ok'): why.append('מאגר ההיסטוריה לא אומת או לא מעודכן')
    if ev.get('venue') and 'לא נבד' in str(ev.get('venue')): why.append(str(ev['venue'])[:90])
    score = int(round(e1 + e2 + e3 + e4 + e5)); g = grade_of(score); against = list(ev.get('lessons_against') or [])
    if against: why.append(f'{len(against)} לקחים פעילים נגד')
    edge = mean
    return dict(grade=g, grade_he=HE[g], score=score, ready=bool(g in ('A', 'B') and (edge or 0) > 0 and not against), edge_net=edge, p=ev.get('p'), p_hit=ev.get('hit_pct'), n=ev.get('n'), n_eff=round(n_eff, 1), t=t, t_req=t_req or None,
                robust=dict(passed=rb.get('passed'), of=of or None, worst_net=rb.get('worst_net')), basis=ev.get('basis') or 'אין בסיס נמדד', tf=ev.get('tf'), usd=ev.get('usd'), cost_pct=ev.get('cost_pct'), verdict=v, realizable=ev.get('realizable'),
                parts=dict(evidence=round(e1, 1), edge=e2, robust=round(e3, 1), sample=e4, quality=e5), why=why[:6], lessons_against=against)


def evidence(summ, tf, usd=100., kind='open', store_ok=False, lessons_against=None, basis=None):
    """the evidence for one frame and order size, from measure.py's summary (state/measure/summary.json): the best proposal that is
    alive when there is one, else the proposal of `kind` as it was judged"""
    f = ((summ or {}).get('frames') or {}).get(tf) or {}; u = size_key(usd); real = f.get('real') or {}; cands = []
    for k in ('open', 'pull'):
        x = (real.get(k) or {}).get(u)
        if x: cands.append((k, x))
    x = (((f.get('rolling') or {}).get('real')) or {}).get(u)
    if x: cands.append(('rolling', x))
    if not f.get('ok') or not cands: return dict(tf=tf, usd=float(u), store_ok=store_ok, cost_assumed=True, lessons_against=lessons_against, basis=basis or 'אין מדידה לטווח הזה')
    alive = [c for c in cands if c[1].get('realizable') is not None]; k, x = max(alive, key=lambda c: (c[1].get('hold') or {}).get('t') or 0) if alive else next((c for c in cands if c[0] == kind), cands[0])
    h = x.get('hold') or {}; rb = f.get('robust') or {}
    return dict(tf=tf, usd=float(u), verdict=x.get('verdict'), realizable=x.get('realizable'), p=x.get('p'), hit_pct=x.get('hit_pct'), mean_net=x.get('edge_min', h.get('mean_net')), venue=(x.get('venue_note') or None), t=h.get('t'), t_req=(summ or {}).get('bar'), n=h.get('n'), n_eff=h.get('n_eff') if h.get('n_eff') is not None else h.get('n'),
                robust=dict(passed=rb.get('passed'), of=rb.get('of'), worst_net=rb.get('worst_net')) if rb else None, cost_assumed=bool(x.get('assumed', (f.get('net') or {}).get('assumed', True))), cost_pct=x.get('cost_pct') or (f.get('net') or {}).get('cost_pct'),
                store_ok=store_ok, lessons_against=lessons_against, basis=basis or f"מדידת {f.get('he') or tf}, {'חלונות מתגלגלים' if k == 'rolling' else 'כניסה בפתיחה' if k == 'open' else 'כניסה בנסיגה'}")


def for_plan(summ, store_ok=False, lessons=None, sleeve_tf=None, now=None):
    """the stamps the engine puts in the plan (plan['stamp']): for every sleeve and every measured order size. lessons: lessons.py's
    plan part ({blocks: [{id, sleeve}], ...}); sleeve_tf: measured holding frames per sleeve when the engine has them."""
    stf = dict(SLEEVE_TF, **(sleeve_tf or {})); out = dict(at=int(now or time.time()), by_sleeve={}, sizes=[int(s) for s in SIZES], records_only=True)
    for sl, tf in stf.items():
        ag = [b.get('id') for b in ((lessons or {}).get('blocks') or []) if b.get('sleeve') in (None, '*', sl)]
        out['by_sleeve'][sl] = dict(tf=tf, by_size={size_key(u): make(evidence(summ, tf, u, store_ok=store_ok, lessons_against=ag)) for u in SIZES})
    ref = [v['by_size']['100'] for v in out['by_sleeve'].values()]; out['best'] = max(ref, key=lambda s: s['score']) if ref else None; out['worst'] = min(ref, key=lambda s: s['score']) if ref else None
    return out


def for_order(plan_stamp, sleeve, usd):
    """the compact stamp one order carries (livebot._place): the sleeve's stamp at the order's own size"""
    try:
        s = ((plan_stamp or {}).get('by_sleeve') or {}).get(sleeve)
        if not s: return dict(grade='D', score=0, ready=False, basis='אין חותמת למסלול הזה', usd=round(float(usd or 0), 2))
        x = s['by_size'][size_key(usd)]
        return dict(grade=x['grade'], score=x['score'], ready=x['ready'], edge_net=x['edge_net'], p=x['p'], t=x['t'], t_req=x['t_req'], n_eff=x['n_eff'], tf=x['tf'], verdict=x['verdict'], cost_pct=x['cost_pct'], usd=round(float(usd or 0), 2),
                    size_read_at=x['usd'], basis=x['basis'], why=x['why'][:3], lessons_against=x['lessons_against'][:5], at=(plan_stamp or {}).get('at'))
    except Exception as e: return dict(grade='D', score=0, ready=False, basis=f'חותמת לא חושבה: {type(e).__name__}')
