"""9.9: the target planner and the nested plan. Board items: rec 13 (for every plan T1 to T3, an entry ladder E1 to E3 and a cancel level,
with a calibrated chance for every level from the map of the future, judged by how often each level is reached), rec 28 (year, month,
week, day and hour connected, and every order knows which plan it belongs to), the board's target-point drawing (T3 / T2 / T1 / now /
E1 / E2 / E3 / cancel) and the map's "path: what comes first, the target or the stop".

The day's levels come from fwdplan.calibrate_day (test R25b: by type of day, rolling 730 days, calibrated). The hour comes from the range
model (R53, calibrated). The money question was tested: R51, buying at E1..E3 with a target per lot, lost on history (the lots not sold
in 10 days cost more than all the targets reached), so the plan runs in shadow: it is written every day before the day happens, graded
the next day, and shown with the levels' stated chance beside how often they were really reached. Nothing here sends an order."""
import json, math, os, time
import numpy as np, pandas as pd
import fwdplan as FP

E_PROBS = (.7, .5, .3); T_PROBS = (.7, .5, .3); T_SHARE = (.5, .3, .2); CANCEL_PROB = .1; COST_RT = .006
R51 = 'R51 (9.9): קנייה ב-E1 עד E3 עם יעד לכל מנה הפסידה על ההיסטוריה: היעדים הושגו ב-75% עד 89% מהפעמים, אבל המנות שלא נמכרו תוך 10 ימים הפסידו יותר מכל הרווחים'


def day_plan(d, day, open_px, ctx=None):
    """d: daily OHLC up to the day before `day`; open_px: the day's open. Returns the plan with ids, prices, chances and gains."""
    cal = FP.calibrate_day(d, day)
    if not cal or not cal.get('sigma'): return None
    sig = cal['sigma']; lv = {x['prob']: x for x in FP.levels(cal, open_px, sig)}; pid = f'P{str(pd.Timestamp(day).date())}'
    ent = [dict(id=f'{pid}-E{i + 1}', kind='E', name=f'E{i + 1}', price=lv[p]['down'], chance=p, note=('קנייה ראשונה' if i == 0 else 'קנייה שנייה' if i == 1 else 'קנייה עמוקה')) for i, p in enumerate(E_PROBS)]
    tgt = [dict(id=f'{pid}-T{i + 1}', kind='T', name=f'T{i + 1}', price=lv[p]['up'], chance=p, share=T_SHARE[i]) for i, p in enumerate(T_PROBS)]
    for t in tgt: t['gain_from_E1_pct'] = round((t['price'] / ent[0]['price'] - 1) * 100, 2); t['net_from_E1_pct'] = round(t['gain_from_E1_pct'] - COST_RT * 100, 2); t['covers_cost'] = t['net_from_E1_pct'] > 0
    cancel = dict(id=f'{pid}-X', kind='X', name='ביטול', price=lv[CANCEL_PROB]['down'], chance=CANCEL_PROB, note='מתחת לזה היום מחוץ לטווח הרגיל שלו: התוכנית שגויה, לא רק יקרה')
    return dict(id=pid, day=str(pd.Timestamp(day).date()), open=round(float(open_px), 2), sigma_pct=round(sig * 100, 3), group=cal.get('group'), entries=ent, targets=tgt, cancel=cancel,
                levels=[dict(prob=p, down=lv[p]['down'], up=lv[p]['up']) for p in FP.PROBS], test='R25b', money=R51)


def grade_plan(plan, hi, lo):
    """Which levels the day reached (the day's high and low)."""
    g = {}
    for e in plan['entries']: g[e['name']] = bool(lo <= e['price'])
    for t in plan['targets']: g[t['name']] = bool(hi >= t['price'])
    g['ביטול'] = bool(lo <= plan['cancel']['price']); return g


def nested(ctx):
    """Year -> month -> week -> day -> hour -> minute. ctx: year (start_value, start_btc, start_px, value, btc, px), v7_target_pct,
    weekly_state, f1, plan (day plan), ranges (1h/4h), fill (fill audit summary)."""
    y = ctx.get('year') or {}; px = ctx.get('px'); rows = []
    if y.get('start_value') and y.get('start_px') and px:
        basket = y['start_value'] / 2 + y['start_value'] / 2 * px / y['start_px']; ex = (y.get('value') or 0) - basket
        rows.append(dict(level='שנה', question='כמה לצבור מכל מטבע', plan=f"להיות מעל קו הסל (חצי-חצי מתחילת השנה): הקו {basket:,.0f}$, השווי {(y.get('value') or 0):,.0f}$",
                         state='מעל הקו' if ex >= 0 else 'מתחת לקו', number=round(ex, 2), bound='הקו הוא הגבול: עודף מעליו הוא מה שאפשר לחלק לשני המטבעות'))
    else: rows.append(dict(level='שנה', question='כמה לצבור מכל מטבע', plan='מחכה לשווי של תחילת השנה', state='—', number=None, bound='—'))
    t = ctx.get('v7_target_pct')
    if t is not None:
        lo_, hi_ = max(0, t - 25), min(100, t + 25)
        rows.append(dict(level='חודש', question='רצועת החשיפה', plan=f'V7 ‏{t:.0f}%; רצועה {lo_:.0f}% עד {hi_:.0f}%', state='בתוך הרצועה', number=t, bound=f'אות קצר לא מעביר את החשבון מחוץ ל-{lo_:.0f}..{hi_:.0f}%'))
    w = ctx.get('weekly_state')
    rows.append(dict(level='שבוע', question='היעד', plan=('המומנטום השבועי בפנים' if w == 1 else 'המומנטום השבועי בחוץ' if w == 0 else 'מחכה לנתונים') + ' (נייר; F1 קדימה)', state=(ctx.get('f1') or '—'), number=w, bound='בנייר בלבד עד ש-F1 יעבור'))
    p = ctx.get('plan')
    if p: rows.append(dict(level='יום', question='הסולם', plan=f"E1 {p['entries'][0]['price']:,.0f} · E2 {p['entries'][1]['price']:,.0f} · E3 {p['entries'][2]['price']:,.0f} · T1 {p['targets'][0]['price']:,.0f} · ביטול {p['cancel']['price']:,.0f}",
                           state='בצל (R51 נכשל)', number=None, bound='קציר הטווח האמיתי (R3) פועל לפי הכללים שלו'))
    r = (ctx.get('ranges') or {}).get('1h')
    if r: rows.append(dict(level='שעה', question='התזמון', plan=f"80% מהשעות בין {r['q10']:,.0f} ל-{r['q90']:,.0f}", state='מכויל (R53)', number=r.get('sigma_pct'), bound='טווח בלבד, לא כיוון'))
    f = ctx.get('fill') or {}
    rows.append(dict(level='דקה ושנייה', question='הביצוע', plan='מייקר קודם: פקודות לימיט שלא חוצות את הפער' + (f"; {f.get('note')}" if f.get('note') else ''), state='פעיל', number=None, bound='ביטול מגן ופיצול: ראו דף "סיכון וביצוע"'))
    return rows


class Planner:
    def __init__(self, home, clock=time.time):
        self.dir = os.path.join(home, 'data', 'targets'); os.makedirs(self.dir, exist_ok=True); self.path = os.path.join(self.dir, 'plans.jsonl'); self.clock = clock

    def rows(self):
        out = []
        if os.path.exists(self.path):
            for ln in open(self.path, encoding='utf-8'):
                try: out.append(json.loads(ln))
                except Exception: pass
        return out

    def write(self, plan):
        """One plan a day, written before the day (its open) and never changed afterwards."""
        if not plan: return False
        if any(r.get('day') == plan['day'] for r in self.rows()): return False
        with open(self.path, 'a', encoding='utf-8') as f: f.write(json.dumps(plan, ensure_ascii=False) + '\n')
        return True

    def calibration(self, d):
        """For every level: the stated chance against how often the level was reached, over the graded days."""
        rows = [r for r in self.rows()]; days = {str(t.date()): (float(h), float(l)) for t, h, l in zip(d.index, d.high, d.low)} if d is not None and len(d) else {}
        acc = {}; n = 0
        for r in rows:
            if r['day'] not in days: continue
            n += 1; g = grade_plan(r, *days[r['day']])
            for e in r['entries'] + r['targets'] + [r['cancel']]:
                a = acc.setdefault(e['name'], dict(chance=e['chance'], n=0, hit=0)); a['n'] += 1; a['hit'] += int(g[e['name']])
        for a in acc.values(): a['hit_pct'] = round(a['hit'] / a['n'] * 100, 1) if a['n'] else None; a['chance_pct'] = round(a['chance'] * 100)
        return dict(days=n, levels=acc)

    def view(self, d, ctx=None):
        rows = self.rows(); last = rows[-1] if rows else None
        return dict(ok=True, today=last, calibration=self.calibration(d), nested=nested(dict(ctx or {}, plan=last)), money=R51, history=[dict(day=r['day'], open=r['open'], E1=r['entries'][0]['price'], T1=r['targets'][0]['price']) for r in rows[-30:]])
