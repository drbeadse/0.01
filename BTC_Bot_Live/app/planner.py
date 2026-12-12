#!/usr/bin/env python3
"""Daily plan, scoreboard of every opinion, and self-review.
It reads what the frozen bots and forecasts already produced, writes down what was expected, and grades it when the outcome is known.
It does not change trades: combining opinions into trading decisions was tested walk-forward and did not beat the core.
What does correct itself is listed in `corrections`, and each item there passed its own test."""
import json, os, pickle
import numpy as np, pandas as pd

NAMES = {'core5': 'ליבה (אישור 5 ימים)', 'core3': 'ליבה (אישור 3)', 'core7': 'ליבה (אישור 7)', 'up7dn3': 'ליבה (עלייה 7, ירידה 3)', 'up5dn3': 'ליבה (עלייה 5, ירידה 3)', 'raw': 'המוח ללא אישור', 'rules': 'סל חוקי מגמה', 'ml': 'מודל למידה', 'sma20': 'ממוצע 20 יום', 'sma50': 'ממוצע 50 יום', 'sma100': 'ממוצע 100 יום', 'sma200': 'ממוצע 200 יום', 'don20': 'פריצת נמוך/גבוה 20', 'don55': 'פריצת נמוך/גבוה 55', 'value': 'הערכת שווי', 'voltarget': 'יעד תנודתיות', 'fc7': 'תחזית 7 ימים', 'fc30': 'תחזית 30 יום', 'hold': 'קנה והחזק'}
INDEP = ['rules', 'ml', 'sma50', 'sma100', 'sma200', 'don20', 'don55', 'fc7', 'fc30', 'value']


def _confirm(E, n):
    o = []; c = np.nan; p = None; k = 0
    for e in E.values:
        if np.isnan(e): o.append(np.nan); continue
        k = k + 1 if p == e else 1; p = e
        if np.isnan(c) or k >= n: c = e
        o.append(c)
    return pd.Series(o, index=E.index)


def _asym(E, up, dn):
    o = []; c = np.nan; p = None; k = 0
    for e in E.values:
        if np.isnan(e): o.append(np.nan); continue
        k = k + 1 if p == e else 1; p = e
        if np.isnan(c): c = e
        elif (e > c and k >= up) or (e < c and k >= dn): c = e
        o.append(c)
    return pd.Series(o, index=E.index)


def experts(px, d, E0, ml, rule, q, learn_dir):
    """Each opinion is a target exposure for day D using data through D's close."""
    idx = d.index; x = {'core5': _confirm(E0, 5), 'core3': _confirm(E0, 3), 'core7': _confirm(E0, 7), 'up7dn3': _asym(E0, 7, 3), 'up5dn3': _asym(E0, 5, 3), 'raw': E0, 'rules': (rule * 4).round() / 4, 'ml': (ml.fillna(rule) * 4).round() / 4, 'hold': pd.Series(1., index=idx)}
    for n in (20, 50, 100, 200): x[f'sma{n}'] = (px > px.rolling(n, min_periods=n).mean()).astype(float).reindex(idx)
    for n in (20, 55):
        H = d.high.rolling(n, min_periods=n).max().shift(1); L = d.low.rolling(n, min_periods=n).min().shift(1); st = pd.Series(np.nan, index=idx); st[d.high > H] = 1.; st[d.low < L] = 0.; x[f'don{n}'] = st.ffill().fillna(0.)
    x['value'] = pd.Series(np.select([q < .25, q > .85], [1., 0.], .5), index=idx).where(q.notna())
    sg = np.log(px).diff().rolling(30, min_periods=30).std().reindex(idx); x['voltarget'] = (.03 / sg).clip(upper=1.)
    f = f'{learn_dir}/oos.pkl'
    if os.path.exists(f):
        try:
            oos = pickle.load(open(f, 'rb'))['oos']
            for h, k in ((7, 'fc7'), (30, 'fc30')):
                p = pd.DataFrame.from_dict(oos[h], orient='index', columns=['p', 'lo', 'md', 'hi']).sort_index().reindex(idx).p; x[k] = ((p - .4) / .3).clip(0, 1)
        except Exception:
            pass
    return pd.DataFrame(x).reindex(idx)


def _ret(E, close, cost=.0015):
    r = close.pct_change(); x = E.ffill().shift(1); return x.mul(r, axis=0).sub(cost * x.diff().abs().fillna(0.), axis=0)


def scoreboard(E, close):
    R = _ret(E, close); rows = []
    span = {'r30': 30, 'r90': 90, 'r365': 365}; tot = lambda s, n: None if s.tail(n).isna().all() else round(float((1 + s.tail(n).fillna(0.)).prod() - 1) * 100, 1); h = {k: tot(R['hold'], n) for k, n in span.items()}
    for k in E.columns:
        s = R[k]; o = dict(key=k, name=NAMES.get(k, k), stance=None if np.isnan(E[k].iloc[-1]) else round(float(E[k].iloc[-1]) * 100), **{a: tot(s, n) for a, n in span.items()}); o['changes_365'] = int((E[k].tail(365).diff().abs() > 0).sum())
        if k == 'hold': o['status'] = 'מדד השוואה'
        elif o['r365'] is None or o['r90'] is None: o['status'] = 'אין מספיק נתונים'
        elif o['r365'] > h['r365'] and o['r90'] > h['r90']: o['status'] = 'מוביל'
        elif o['r365'] > h['r365']: o['status'] = 'נחלש לאחרונה'
        elif o['r90'] > h['r90']: o['status'] = 'מתאושש'
        else: o['status'] = 'מפגר'
        rows.append(o)
    rows.sort(key=lambda x: -(x['r365'] if x['r365'] is not None else -1e9))
    return rows


def consensus(E):
    x = E[[k for k in INDEP if k in E.columns]].ffill().iloc[-1].dropna(); bull = [NAMES[k] for k, v in x.items() if v >= .5]; bear = [NAMES[k] for k, v in x.items() if v < .5]
    return dict(pct=round(len(bull) / max(len(x), 1) * 100), bull=bull, bear=bear, n=int(len(x)))


def pending_change(E0, target):
    """How close the core is to changing its target."""
    x = E0.dropna(); now = float(x.iloc[-1]); k = 0
    for v in x.values[::-1]:
        if v == now: k += 1
        else: break
    return dict(proposal=round(now * 100), days=k, need=5, current=None if target is None else round(target), changing=bool(target is not None and round(now * 100) != round(target)))


def make_plan(price, acct, ranges, cons, pend, forecast, skill, order):
    target = (acct or {}).get('target'); exp = (acct or {}).get('exposure'); ladder = []; o = order or {}
    rv = (ranges or {}).get('1d'); lvl = o.get('level') if o.get('state') == 1 else None
    if rv:
        for p, tag in (('70', 'low'), ('50', 'low'), ('30', 'low'), ('20', 'low')):
            x = rv['levels'][p]['low']; act = 'אין פעולה'
            if lvl is not None and abs(x - lvl) <= .02: act = 'כאן פקודת הקנייה על הנייר מתמלאת'
            elif lvl is not None and x < lvl: act = 'הפקודה כבר מולאה, מחזיקים עד היציאה לפי הזמן'
            ladder.append(dict(price=x, dist=None if not price else round((x / price - 1) * 100, 2), touch=int(p), side='למטה', action=act))
        ladder = ladder[::-1]
        for p in ('70', '50', '30', '20'):
            x = rv['levels'][p]['high']; ladder.append(dict(price=x, dist=None if not price else round((x / price - 1) * 100, 2), touch=int(p), side='למעלה', action='לא מוכרים בגבוה: הבדיקה הראתה הפסד'))
        ladder.sort(key=lambda r: r['price'])
    fc = []
    for f in forecast or []:
        s = (skill or {}).get(str(f['h'])) or (skill or {}).get(f['h']) or {}; sk = s.get('brier_skill_vs_base_pct'); fc.append(dict(h=f['h'], target=f['target'], p_up=f['p_up'], low=f['low'], high=f['high'], skill=sk, band=s.get('band_80_coverage_pct'), trust='יש יתרון קטן על הבסיס' if sk is not None and sk > 0 else 'לא עדיף על שיעור הבסיס'))
    why = [f"{cons['pct']}% מהדעות העצמאיות חיוביות ({len(cons['bull'])} מתוך {cons['n']})."] if cons else []
    if pend: why.append(f"המוח מציע חשיפה {pend['proposal']}% כבר {pend['days']} ימים; שינוי דורש {pend['need']} ימים רצופים." if pend['changing'] else f"המוח מסכים עם היעד הנוכחי כבר {pend['days']} ימים.")
    if o.get('state') == 1: why.append(f"פקודת קנייה על נייר פעילה ב-{o['level']:,.0f}$.")
    elif o.get('state') == 2: why.append('קניית טווח פתוחה, ממתינה ליציאה לפי הזמן.')
    elif o.get('vol_ratio') is not None and o.get('vol_needed') is not None: why.append(f"אין קניית טווח: תנודתיות צפויה פי {o['vol_ratio']}, סף פי {o['vol_needed']}.")
    return dict(target=target, exposure=exp, why=why, ladder=ladder, forecasts=fc, consensus=cons, pending=pend)


def update_journal(path, F, E, close, ledger, equity, today_only=False):
    """One row per finished day: what was expected when the day began, and what happened."""
    old = pd.read_csv(path) if os.path.exists(path) else pd.DataFrame(); have = set(old.date.astype(str)) if len(old) else set()
    g = F.dropna(subset=['up', 'Rhat', 'kd_30']).tail(90); R = _ret(E, close); ind = [k for k in INDEP if k in E.columns]; ex = E[ind].ffill(); rows = []; first = not len(old)
    for ts, x in g.iterrows():
        day = (ts - pd.Timedelta(minutes=5)).floor('D'); key = str(day.date())
        if key in have: continue
        prior = day - pd.Timedelta(days=1)
        if prior not in E.index or day not in R.index: continue
        v = ex.loc[prior].dropna(); bull = float((v >= .5).mean()) * 100 if len(v) else None; rr = R.loc[day].drop(labels=['hold'], errors='ignore').dropna(); ret = float(close.loc[day] / close.loc[prior] - 1) * 100
        act = ledger[(ledger.time >= ts) & (ledger.time < ts + pd.Timedelta(days=1))] if len(ledger) else ledger; bid = int(((act.track == 'BID') & (act.side == 'BUY')).sum()) if len(act) else 0
        rows.append(dict(date=key, expected_range_pct=round(float(np.expm1(x.Rhat)) * 100, 2), actual_range_pct=round(float(np.expm1(x.R)) * 100, 2), ratio=round(float(x.R / x.Rhat), 3), touch_low30=int(x.dn >= x.kd_30 * x.Rhat), touch_high30=int(x.up >= x.ku_30 * x.Rhat), consensus_pct=None if bull is None else round(bull), market_ret_pct=round(ret, 2), consensus_right=None if bull is None or bull == 50 else int((bull > 50) == (ret > 0)), bid_fills=bid, best=NAMES.get(rr.idxmax(), rr.idxmax()) if len(rr) else None, worst=NAMES.get(rr.idxmin(), rr.idxmin()) if len(rr) else None, source='replay' if first else 'live'))
    if rows:
        a = pd.concat([old, pd.DataFrame(rows)], ignore_index=True).sort_values('date'); tmp = path + '.tmp'; a.to_csv(tmp, index=False); os.replace(tmp, path); return a
    return old


def review(j):
    """Self-grading over the recent past, with a plain verdict."""
    if j is None or not len(j): return None
    out = {}
    for n in (7, 30, 90):
        x = j.tail(n); cr = x.consensus_right.dropna()
        out[str(n)] = dict(n=int(len(x)), median_ratio=round(float(x.ratio.median()), 2), abs_err_pct=round(float(np.exp(np.abs(np.log(x.ratio.clip(lower=.05))).mean()) - 1) * 100), touch_low=round(float(x.touch_low30.mean()) * 100), touch_high=round(float(x.touch_high30.mean()) * 100), consensus_hit=None if not len(cr) else round(float(cr.mean()) * 100), bids=int(x.bid_fills.sum()))
    y = j.iloc[-1]; last = dict(date=str(y.date), expected=float(y.expected_range_pct), actual=float(y.actual_range_pct), market=float(y.market_ret_pct), best=y.best, worst=y.worst, bid_fills=int(y.bid_fills))
    m = out['30']; notes = []
    if m['median_ratio'] > 1.25: notes.append('השוק נע יותר מהצפוי ב-30 הימים האחרונים. הטווח הצפוי נמוך מדי.')
    elif m['median_ratio'] < .75: notes.append('השוק נע פחות מהצפוי ב-30 הימים האחרונים. הטווח הצפוי גבוה מדי.')
    else: notes.append('בחודש האחרון, בחציון, גודל הטווח הצפוי תואם את המציאות.')
    for side, v in (('הנמוך', m['touch_low']), ('הגבוה', m['touch_high'])):
        if abs(v - 30) >= 15 and m['n'] >= 30: notes.append(f'רמת {side} נגעה ב-{v}% מהימים במקום 30%.')
    if m['consensus_hit'] is not None and m['n'] >= 30: notes.append(f"הרוב בין הדעות צדק בכיוון ב-{m['consensus_hit']}% מהימים.")
    return dict(periods=out, last=last, notes=notes, rows=len(j), alert=(m['n'] >= 30 and (m['median_ratio'] > 1.25 or m['median_ratio'] < .75 or abs(m['touch_low'] - 30) >= 15 or abs(m['touch_high'] - 30) >= 15)), table=j.tail(14).iloc[::-1].replace({np.nan: None}).to_dict('records'))


def corrections(choices, review_learner, aware_state, F):
    cur = choices[-1] if choices else None; prev = None
    for c in choices[::-1][1:]:
        if cur and c['setting'] != cur['setting']: prev = c; break
    now = pd.Timestamp.now(tz='UTC'); nq = pd.date_range(now.floor('D'), periods=100, freq='QS')[0]
    n1 = 30 - (len(F) % 30)
    upd = 0
    if aware_state:
        upd = sum(int(x.get('n') or 0) for x in aware_state.get('horizons', []))
    return [dict(item='הגדרות קניית הטווח', how='בוחר מחדש כל רבעון מ-48 אפשרויות, רק לפי סבבים שנסגרו', tested='עבר, על 2022 ואילך', state=None if not cur else f"נבחר ב-{cur['quarter']}", next=str(nq.date()), extra=None if not prev else f"שינוי אחרון אחרי {prev['quarter']}"),
            dict(item='מודל הטווח', how='מתאמן מחדש כל 30 יום ומכייל את הרמות לפי מה שקרה', tested='עבר, הנגיעות תואמות', state='פעיל', next=f'בעוד {n1} ימים', extra=None),
            dict(item='תחזיות 1/7/30 ימים', how='כיול מחדש כל רבעון וכיווץ 50% לשיעור הבסיס', tested='מקטין טעות, אין יתרון ברור על הבסיס', state='פעיל', next=str(nq.date()), extra=None),
            dict(item='תחזיות קצרות', how='מעדכן משקלים אחרי כל תחזית שהבשילה', tested='עדיין אין הוכחה', state=f'{upd} בדיקות נאספו', next='רציף', extra=None),
            dict(item='המאתגר', how='בוחן מדי שבוע 26 חלופות מול היסטוריה', tested='מוצג בלבד, לא משנה עסקאות', state=None if not review_learner else f"עברו {review_learner.get('passed')} מתוך {review_learner.get('candidates')}", next='שבועי', extra=None)]
