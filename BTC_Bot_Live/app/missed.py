"""8.0: the daily missed-opportunity report.

For one UTC day: every window of 15 minutes, 1 hour, 4 hours and the day in which the price moved at least 0.51% from the window's
open in either direction (the move a 10$ order needs to clear more than 0.001$ after CEX.IO's 0.25% fee on each side), and every
swing of at least 0.51% between a low and a high. For each one: what a perfect trade would have earned in hindsight (an upper bound,
not a strategy), what one simple fixed rule would have done (a buy limit 0.5% under the window's open, sold 0.6% above the fill or at
the window's end), and what the bot really did, with the reason when it did nothing: no keys, real trading off, the cost gate closed,
no proven method (all methods in shadow), an order that rested and did not fill, or a fill.
This is a report: it reads data the bot already has and decides nothing.

9.9.3 (audit v2 N9, stage 6.2; research_safety.missed, on by default; off = 9.9.2):
  real_reasons  the reason comes from the gates recorded in the minute snapshot of that moment (the account's mode and its stop
                reason, the core's target against the holdings, the range buy's state and level, the swing signal and whether the
                swing may trade real money, the cost gate), not from a fixed sentence; nothing known only afterwards is used.
                9.9.2 ended every reason with "no proven method ... in shadow until 8.1", which was wrong after 8.1;
  shadow_fills  fills of an account in shadow mode are counted (as 'a fill in shadow'), not reported as 'did nothing'."""
import os, json, csv, time, datetime as dt
import numpy as np, pandas as pd

SAFE = dict(real_reasons=True, shadow_fills=True)

FEE = .0025; NEED = 2 * FEE + .0001            # 0.51%: round trip plus 0.01% so that a 10$ order clears more than 0.001$
WINDOWS = (('15m', 15), ('1h', 60), ('4h', 240), ('1d', 1440))
WIN_HE = {'15m': '15 דקות', '1h': 'שעה', '4h': '4 שעות', '1d': 'יום'}


def swings(lo, hi, close, idx, th=NEED):
    """Zigzag: alternating lows and highs at least th apart (from minute highs and lows). Returns [(t_from, t_to, kind, pct)];
    the last one may still be running."""
    out = []; n = len(lo)
    if n < 2: return out
    mode = 0; ehi, ehi_i, elo, elo_i = hi[0], 0, lo[0], 0; piv_i = piv_p = ext_i = ext_p = None
    for i in range(1, n):
        if mode == 0:
            if hi[i] > ehi: ehi, ehi_i = hi[i], i
            if lo[i] < elo: elo, elo_i = lo[i], i
            if ehi / elo - 1 >= th:
                if elo_i < ehi_i: mode, piv_i, piv_p, ext_i, ext_p = 1, elo_i, elo, ehi_i, ehi
                else: mode, piv_i, piv_p, ext_i, ext_p = -1, ehi_i, ehi, elo_i, elo
            continue
        if mode == 1:
            if hi[i] > ext_p: ext_i, ext_p = i, hi[i]
            elif 1 - lo[i] / ext_p >= th:
                out.append((idx[piv_i], idx[ext_i], 'עלייה', (ext_p / piv_p - 1) * 100)); piv_i, piv_p = ext_i, ext_p; mode, ext_i, ext_p = -1, i, lo[i]
        else:
            if lo[i] < ext_p: ext_i, ext_p = i, lo[i]
            elif hi[i] / ext_p - 1 >= th:
                out.append((idx[piv_i], idx[ext_i], 'ירידה', (1 - ext_p / piv_p) * 100)); piv_i, piv_p = ext_i, ext_p; mode, ext_i, ext_p = 1, i, hi[i]
    if mode and abs(ext_p / piv_p - 1) >= th: out.append((idx[piv_i], idx[ext_i], 'עלייה' if mode == 1 else 'ירידה', abs(ext_p / piv_p - 1) * 100))
    return out


def fixed_rule(o, h, l, c, a=.005, b=.006):
    """A buy limit a under the open; sold b above the fill, or at the window's close. Returns net % (after fees) or None if not filled."""
    e = o[0] * (1 - a)
    for i in range(len(o)):
        if l[i] <= e:
            tg = e * (1 + b)
            for j in range(i + 1, len(o)):
                if h[j] >= tg: return (tg * (1 - FEE) / (e * (1 + FEE)) - 1) * 100
            return (c[-1] * (1 - FEE) / (e * (1 + FEE)) - 1) * 100
    return None


def _ts(x): return int(pd.Timestamp(x).timestamp())


def bot_activity(home, t0, t1):
    """Real-account fills and order placements, and events, between t0 and t1 (all accounts): {acct: dict(fills, places, events)}."""
    out = {}
    for d in [x for x in os.listdir(os.path.join(home, 'state')) if x.startswith('live')] if os.path.isdir(os.path.join(home, 'state')) else []:
        name = 'main' if d == 'live' else d[5:]; a = dict(fills=[], places=[], events=[])
        try:
            for r in csv.DictReader(open(os.path.join(home, 'state', d, 'journal.csv'), encoding='utf-8')):
                try: t = int(dt.datetime.strptime(r['t'][:19], '%Y-%m-%d %H:%M:%S').replace(tzinfo=dt.timezone.utc).timestamp())
                except Exception: continue
                if t0 <= t < t1 and r.get('mode') == 'live':
                    (a['fills'] if r.get('kind') == 'fill' else a['places'] if r.get('kind') == 'place' else []).append(dict(t=t, sleeve=r.get('sleeve'), side=r.get('side'), price=r.get('price'), usd=r.get('usd')))
                elif t0 <= t < t1 and r.get('mode') == 'shadow' and SAFE.get('shadow_fills') and r.get('kind') == 'fill':
                    a.setdefault('shadow_fills', []).append(dict(t=t, sleeve=r.get('sleeve'), side=r.get('side'), price=r.get('price'), usd=r.get('usd')))
        except Exception: pass
        out[name] = a
    return out


def gate_reasons(s, acct='main', gates=None):
    """9.9.3 (N9): the gates in force in snapshot s (snapshots.py / engine.snap_payload): what stood between the move and an order."""
    a = (s.get('real') or {}).get(acct) or {}; pl = s.get('plan') or {}; gates = gates or {}; why = []; px = s.get('px')
    md = a.get('mode')
    if not a: return ['אין חשבון אמיתי בתמונת המצב של הרגע הזה']
    if md in (None, 'off'): why.append('המסחר האמיתי כבוי')
    elif md == 'shadow': why.append('מצב צל: פקודות מדומות בלבד')
    if a.get('not_trading'): why.append(str(a['not_trading']).split('.')[0])
    ct = pl.get('core_target') if pl.get('core_target') is not None else a.get('core_target'); eq = a.get('equity')
    if ct is not None:
        tv = float(ct) * (100 if abs(float(ct)) <= 1.0001 else 1)
        if eq and px and a.get('btc') is not None:
            xp = float(a['btc']) * float(px) / float(eq) * 100
            if abs(xp - tv) < 3: why.append(f'הליבה ביעד ({tv:.0f}%, מוחזק {xp:.0f}%): V7 משנה יעד רק אחרי 5 ימים באותה הצעה, לא לפי תנועה בתוך היום')
            else: why.append(f'הליבה בדרך ליעד {tv:.0f}% (מוחזק {xp:.0f}%)' + ('; פקודת ליבה ממתינה' if any((o or {}).get('sleeve') == 'core' for o in a.get('orders') or []) else ''))
        else: why.append(f'יעד הליבה {tv:.0f}%: V7 לא סוחר בתנודות תוך יומיות')
    bs = pl.get('bid_state'); bl = pl.get('bid_level')
    if bs in ('placed', 'resting'): why.append(f'קניית טווח ממתינה ב-{float(bl):,.0f}$' if bl else 'קניית טווח ממתינה')
    elif bs == 'filled': why.append('קניית הטווח של היום כבר בוצעה')
    elif gates.get('bid', True): why.append('אין קניית טווח פתוחה ברגע הזה (השער שלה או הרמה של היום)')
    sp = pl.get('swing_p')
    if sp is not None:
        th = gates.get('swing_theta')
        if md == 'live' and not gates.get('swing_real', False): why.append(f'תנודה קצרה: סיכוי {float(sp)*100:.0f}%; בכסף אמיתי רק עם safety.swing_real והמשפט שלה (כבוי), האות נרשם בנייר')
        elif md == 'live' and gates.get('swing_needs_confirm', True) and not gates.get('swing_ok'): why.append(f'תנודה קצרה: סיכוי {float(sp)*100:.0f}%; ממתינה למשפט שלה')
        elif th is not None and float(sp) < float(th): why.append(f'תנודה קצרה: סיכוי {float(sp)*100:.0f}% מתחת לסף {float(th)*100:.0f}%')
    if pl.get('short'): why.append('חלון השורט פתוח: בספוט אין שורט')
    gate = next((b for b in s.get('board') or [] if b[0] == 'cost_gate'), None)
    if gate and 'סגור' in str(gate[1]): why.append('שער העלות סגור: התנועה הצפויה לשעה קטנה מעלות סבב')
    return why or ['אף שער לא נרשם כחוסם ברגע הזה, ואף מסלול לא שלח פקודה']


def reason_at(snaps, t, acct='main', gates=None):
    """Why the real account did nothing at t, from the nearest minute snapshot: list of short reasons."""
    s = None
    for r in snaps:
        if r['t'] <= t: s = r
        else: break
    if s is None: return ['אין תמונת מצב לרגע הזה (לפני 8.0)']
    if SAFE.get('real_reasons'): return gate_reasons(s, acct, gates)
    a = (s.get('real') or {}).get(acct) or {}; why = []
    if a.get('not_trading'): why.append(a['not_trading'].split('.')[0])
    elif a.get('mode') == 'shadow': why.append('מצב הצללה: פקודות מדומות בלבד')
    gate = next((b for b in s.get('board') or [] if b[0] == 'cost_gate'), None)
    if gate and 'סגור' in str(gate[1]): why.append('שער העלות סגור: התנועה הצפויה לשעה קטנה מעלות סבב')
    if not why: why.append('אין שיטה עם יתרון מוכח שמחוברת לכסף: "כל תנודה" רץ בצל עד 8.1')
    return why


def measured_rule(o, h, c, p, cost_limit, cost_close):
    """9.9.24: the measured rule beside the fixed one. Bought at the window's open (decided at the close before it); sold by a limit p
    above the buy when a LATER minute trades there, else at the window's close. Net of the measured cost, percent. p and the costs
    come from measure.py and costs.py: nothing here is a number chosen in advance."""
    e = o[0]; tg = e * (1 + p)
    for j in range(1, len(o)):
        if h[j] >= tg: return (p - cost_limit) * 100
    return (c[-1] / e - 1 - cost_close) * 100


def build(mins, day, home=None, snaps=None, paper_ledger=None, account_usd=None, gates=None, measured=None, move=None):
    """mins: DataFrame of one-minute bars (UTC index; open, high, low, close). day: 'YYYY-MM-DD'. Returns the report dict.
    move (V0.11 stage 1, P58): the minimum-move policy for NEED (minmove.use('missed_need', NEED, ...)); None = the report of stage 0 exactly.
    'on' / 'measured': a window counts from the policy's move (and the swings too); 'shadow': NEED decides and the report adds, per window
    kind, how many windows the minimum move would have counted (move_policy)."""
    mm_ = move if isinstance(move, dict) and move.get('mode') in ('shadow', 'on', 'measured') else None
    need = NEED if mm_ is None or mm_['mode'] == 'shadow' else float(mm_['use']); wneed = float(mm_['policy']) if mm_ is not None and mm_['mode'] == 'shadow' else None
    would = {}
    # 9.9.24: measured = dict(cost_limit, cost_close (fractions of a round trip, from costs.py), p={window: the measured realizable fraction
    # or None}, why={window: text}). With it every window also says what the MEASURED move and rule did; the fixed 0.51% and the fixed
    # 0.5% / 0.6% rule stay exactly as they were, beside them. None = the report of 9.9.23.
    ME_ = measured if isinstance(measured, dict) and measured.get('cost_limit') is not None else None
    t0 = pd.Timestamp(day, tz='UTC'); t1 = t0 + pd.Timedelta(days=1)
    m = mins[(mins.index >= t0) & (mins.index < t1)]
    if len(m) < 30: return dict(day=day, error=f'אין מספיק נרות דקה ליום הזה ({len(m)})')
    O, H, L_, C = (m[k].to_numpy(float) for k in ('open', 'high', 'low', 'close')); idx = m.index
    act = bot_activity(home, int(t0.timestamp()), int(t1.timestamp())) if home else {}
    snaps = snaps or []; rows = []; summary = {}
    for lab, w in WINDOWS:
        n = len(m) // w if lab != '1d' else 1; cnt = up = dn = 0; real_hit = 0; shadow_hit = 0; fixed = []; best = []
        mp = ((ME_ or {}).get('p') or {}).get(lab); mcnt = 0; mrule = []
        for k in range(n):
            a, b = k * w, min((k + 1) * w, len(m))
            if b - a < max(5, w // 2): continue
            o = O[a]; hi = H[a:b].max(); lo = L_[a:b].min()
            mu, md = hi / o - 1, 1 - lo / o
            mr = None
            if ME_:
                mcnt += mu > ME_['cost_limit']
                if mp is not None: mr = measured_rule(O[a:b], H[a:b], C[a:b], float(mp), ME_['cost_limit'], ME_.get('cost_close', ME_['cost_limit'])); mrule.append(mr)
            if wneed is not None and max(mu, md) >= wneed: would[lab] = would.get(lab, 0) + 1
            if max(mu, md) < need: continue
            cnt += 1; up += mu >= need; dn += md >= need
            ihi = a + int(np.argmax(H[a:b])); ilo = a + int(np.argmin(L_[a:b]))
            first_low = ilo < ihi
            perfect = (hi / lo - 1) if first_low else (hi / lo - 1)     # buy at the low and sell at the high (in either order with a short)
            perfect_net = (perfect - 2 * FEE) * 100
            fr = fixed_rule(O[a:b], H[a:b], L_[a:b], C[a:b]); (fixed.append(fr) if fr is not None else None); best.append(perfect_net)
            ws, we = int(idx[a].timestamp()), int(idx[b - 1].timestamp()) + 60
            fills = [f for x in act.values() for f in x['fills'] if ws <= f['t'] < we]; places = [p for x in act.values() for p in x['places'] if ws <= p['t'] < we]
            sfills = [f for x in act.values() for f in x.get('shadow_fills') or [] if ws <= f['t'] < we]
            real_hit += bool(fills); shadow_hit += bool(sfills) and not fills
            paper = [x for x in (paper_ledger or []) if ws <= x['t'] < we]
            if lab in ('1h', '4h', '1d') or len(rows) < 400:
                rows.append(dict(window=lab, window_he=WIN_HE[lab], t=ws, at=idx[a].strftime('%H:%M'), up_pct=round(mu * 100, 2), down_pct=round(md * 100, 2),
                                 first='ירידה ואז עלייה' if first_low else 'עלייה ואז ירידה', perfect_net_pct=round(perfect_net, 2),
                                 perfect_on_10=round(10 * perfect_net / 100, 3), perfect_on_account=None if not account_usd else round(account_usd * perfect_net / 100, 2),
                                 fixed_rule_pct=None if fr is None else round(fr, 2), **({'measured_rule_pct': None if mr is None else round(mr, 2)} if ME_ else {}), real=('מילוי' if fills else 'מילוי בצל' if sfills else 'פקודה ממתינה שלא מולאה' if places else 'לא פעל'),
                                 why=None if (fills or sfills) else reason_at(snaps, ws, gates=gates), paper_v7=('פעל' if paper else 'לא פעל')))
        summary[lab] = dict(windows=int(n), with_move=int(cnt), up=int(up), down=int(dn), real_captured=int(real_hit), shadow_captured=int(shadow_hit), fixed_rule_n=len(fixed), fixed_rule_avg_pct=None if not fixed else round(float(np.mean(fixed)), 3),
                            fixed_rule_wins=sum(1 for x in fixed if x > 0), perfect_avg_pct=None if not best else round(float(np.mean(best)), 2))
        if ME_: summary[lab]['measured'] = dict(p_pct=None if mp is None else round(float(mp) * 100, 4), why=None if mp is not None else (((ME_.get('why') or {}).get(lab)) or 'אין אחוז בר-מימוש לטווח הזה'), rises_above_cost=int(mcnt), rule_n=len(mrule),
                                                rule_avg_pct=None if not mrule else round(float(np.mean(mrule)), 3), rule_wins=sum(1 for x in mrule if x > 0))
    sw = swings(L_, H, C, idx) if mm_ is None else swings(L_, H, C, idx, th=need)
    reasons = {}
    for r in rows:
        for w_ in r.get('why') or []: reasons[w_] = reasons.get(w_, 0) + 1
    extra = {} if not ME_ else dict(measured=dict(cost_limit_pct=round(ME_['cost_limit'] * 100, 4), cost_close_pct=round(ME_.get('cost_close', ME_['cost_limit']) * 100, 4), usd=ME_.get('usd'), at=ME_.get('at'),
                                               note='"כלל נמדד": קנייה בפתיחת החלון ומכירה בלימיט באחוז שהמדידה מצאה בר-מימוש לטווח הזה (או בסגירת החלון), אחרי העלות שנמדדה. כשאין אחוז בר-מימוש, אין כלל: זו תשובה, לא חוסר.'))
    if mm_ is not None:
        extra['move_policy'] = dict(mode=mm_['mode'], need_pct=round(need * 100, 4), stage0_need_pct=round(NEED * 100, 4), policy_need_pct=round(float(mm_['policy']) * 100, 4),
                                    **(dict(would_count={lab: int(would.get(lab, 0)) for lab, _ in WINDOWS}) if wneed is not None else {}))
    return dict(day=day, minutes=int(len(m)), need_pct=round(need * 100, 2), **extra, summary=summary, swings=[dict(t_from=a.strftime('%H:%M'), t_to=b.strftime('%H:%M'), kind=k, pct=round(float(p), 2)) for a, b, k, p in sw],
                rows=rows, reasons=sorted(reasons.items(), key=lambda x: -x[1]), account_usd=account_usd, made=time.strftime('%Y-%m-%d %H:%M'),
                note='"מושלם בדיעבד" הוא גבול עליון: קנייה בנמוך ומכירה בגבוה של אותו חלון, אחרי עמלות. אף שיטה לא יודעת זאת מראש. '
                     '"כלל קבוע" הוא כלל פשוט אחד, להשוואה; על ההיסטוריה מאז 2022 כללים מהסוג הזה הפסידו ברוב המצבים.')


def save(home, rep):
    d = os.path.join(home, 'state', 'missed'); os.makedirs(d, exist_ok=True)
    p = os.path.join(d, f"{rep['day']}.json"); json.dump(rep, open(p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, default=str); os.replace(p + '.tmp', p); return p


def load(home, day=None):
    d = os.path.join(home, 'state', 'missed')
    try: days = sorted(f[:10] for f in os.listdir(d) if f.endswith('.json'))
    except Exception: days = []
    if not days: return dict(days=[], report=None)
    day = day if day in days else days[-1]
    try: rep = json.load(open(os.path.join(d, f'{day}.json'), encoding='utf-8'))
    except Exception: rep = None
    return dict(days=days[-60:], report=rep)
