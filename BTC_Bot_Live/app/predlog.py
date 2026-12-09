#!/usr/bin/env python3
"""Live prediction ledger. Every forecast the bot shows is written down once, before its outcome exists, with the time it is due.
When the time passes it is graded against the real prices, and the record per kind of forecast says whether the bot's
probabilities and bands were honest: an 80% band should hold about 80% of the time, a 30% touch level should be touched
about 30% of the time, a 60% chance of a rise should come true about 60% of the time.
Kinds: dir (chance of a rise in 1, 7, 30 days, combined forecast), range (touch levels of the open 1-day and 4-hour windows,
frozen and self-corrected), mc (the account's 30-day 80% band from the expectations module). Nothing here changes a trade.

9.9.3 (audit v2 stage 3.4; research_safety.forecasts.metrics, display only): beside coverage and Brier, the summary gives
  PIT        where each outcome fell in its forecast (for a band: below / low half / high half / above, against 10/40/40/10% for an
             80% band with its middle);
  CRPS       approximated from the forecast's quantiles (twice the mean pinball loss over the band's low, middle and high);
  cond       conditional coverage (Christoffersen): the miss rate after a miss and after a hit, the independence and the
             coverage tests, so misses that come in runs are seen, not only the average;
  se         an overlap-aware standard error (Newey-West with lag h-1 for daily forecasts of h days): 30 overlapping 30-day forecasts
             are about two months of evidence, and the verdicts use this SE instead of the i.i.d. one."""
import json, math, os, threading
import numpy as np, pandas as pd

SAFE = dict(metrics=True)


def se_overlap(x, lag):
    """Newey-West (Bartlett) standard error of the mean of x with `lag` overlapping lags. None for fewer than 3 values."""
    x = np.asarray([v for v in x if v == v], float); n = len(x)
    if n < 3: return None
    e = x - x.mean(); g0 = float(e @ e) / n; v = g0
    for k in range(1, min(int(lag), n - 1) + 1): v += 2 * (1 - k / (lag + 1)) * float(e[k:] @ e[:-k]) / n
    return float(math.sqrt(max(v, 0.) / n))


def _chi2_sf(x, df):
    if x is None or x != x or x < 0: return None
    return float(math.erfc(math.sqrt(x / 2))) if df == 1 else float(math.exp(-x / 2))


def cond_coverage(hits, nominal):
    """Christoffersen's tests on a time-ordered 0/1 series of 'inside the band': unconditional coverage (LR_uc), independence of misses
    (LR_ind) and both (LR_cc), with p-values, and P(miss after miss) / P(miss after hit)."""
    h = np.asarray([v for v in hits if v == v], float); n = len(h)
    if n < 10: return dict(n=n)
    m = 1 - h; pi = m.mean(); p0 = 1 - float(nominal)
    a, b = m[:-1], m[1:]; n00 = int(((a == 0) & (b == 0)).sum()); n01 = int(((a == 0) & (b == 1)).sum()); n10 = int(((a == 1) & (b == 0)).sum()); n11 = int(((a == 1) & (b == 1)).sum())
    L = lambda k, q: k * math.log(q) if k and q > 0 else 0.
    pi01 = n01 / (n00 + n01) if (n00 + n01) else 0.; pi11 = n11 / (n10 + n11) if (n10 + n11) else 0.; pi1 = (n01 + n11) / max(1, n00 + n01 + n10 + n11)
    lr_ind = -2 * (L(n00 + n10, 1 - pi1) + L(n01 + n11, pi1) - L(n00, 1 - pi01) - L(n01, pi01) - L(n10, 1 - pi11) - L(n11, pi11))
    k = int(m.sum()); lr_uc = -2 * (L(n - k, 1 - p0) + L(k, p0) - L(n - k, 1 - pi) - L(k, pi)) if 0 < p0 < 1 else None
    lr_cc = None if lr_uc is None else lr_uc + lr_ind
    return dict(n=n, miss_pct=round(pi * 100, 1), p_miss_after_miss=round(pi11 * 100, 1) if (n10 + n11) else None, p_miss_after_hit=round(pi01 * 100, 1) if (n00 + n01) else None,
                lr_ind=round(lr_ind, 3), p_ind=None if _chi2_sf(lr_ind, 1) is None else round(_chi2_sf(lr_ind, 1), 4),
                lr_uc=None if lr_uc is None else round(lr_uc, 3), p_uc=None if lr_uc is None else round(_chi2_sf(lr_uc, 1), 4),
                p_cc=None if lr_cc is None else round(_chi2_sf(lr_cc, 2), 4))


def pit_bins(y, lo, mid, hi, band):
    """Where each outcome fell: below lo, lo..mid, mid..hi, above hi (%), against the shares an honest band of `band` (0..1) with its
    median in the middle would give."""
    y, lo, mid, hi = (np.asarray(v, float) for v in (y, lo, mid, hi)); n = len(y)
    if not n: return None
    c = [float(np.mean(y < lo)), float(np.mean((y >= lo) & (y < mid))), float(np.mean((y >= mid) & (y <= hi))), float(np.mean(y > hi))]
    t = (1 - band) / 2; e = [t, band / 2, band / 2, t]
    return dict(n=n, observed=[round(x * 100, 1) for x in c], expected=[round(x * 100, 1) for x in e], gap=round(float(np.mean(np.abs(np.array(c) - np.array(e)))) * 100, 2))


def crps_q(y, qs):
    """CRPS approximated from quantiles {level: values}: 2 x the mean pinball loss over the levels. In the units of y."""
    y = np.asarray(y, float); L = []
    for a, q in qs.items():
        q = np.asarray(q, float); d = y - q; L.append(np.mean(np.where(d >= 0, a * d, (a - 1) * d)))
    return float(2 * np.mean(L)) if L else None

COLS = ['key', 'kind', 'made', 'due', 'h', 'rule', 'set', 'side', 'prob', 'p', 'lo', 'hi', 'level', 'ref', 'y', 'outcome']
LK = threading.Lock(); _keys = {}
DUR = {'1h': 3600, '4h': 14400, '1d': 86400}


def _path(home): return f'{home}/state/predictions.csv'


def _load(home):
    p = _path(home)
    if not os.path.exists(p): return pd.DataFrame(columns=COLS)
    try: return pd.read_csv(p)
    except Exception: return pd.DataFrame(columns=COLS)


def add(home, rows):
    """rows: dicts with at least key, kind, made, due. A key already written is never written again."""
    if not rows: return 0
    with LK:
        if home not in _keys: _keys[home] = set(_load(home).key.astype(str))
        ks = _keys[home]; new = [r for r in rows if str(r['key']) not in ks and r.get('ref') is not None and np.isfinite(r['ref'])]
        if not new: return 0
        d = pd.DataFrame(new).reindex(columns=COLS); p = _path(home)
        d.to_csv(p, mode='a', header=not os.path.exists(p), index=False); ks.update(str(r['key']) for r in new)
        return len(new)


def dir_rows(day, close, comb):
    out = []
    for x in comb or []:
        h = int(x['h']); out.append(dict(key=f'dir{h}_{day}', kind='dir', made=day, due=str((pd.Timestamp(day) + pd.Timedelta(days=h)).date()), h=h, p=x['p_up'] / 100, ref=float(close)))
    return out


def dir_c2_rows(day, close, shr):
    """9.3: the 1-day forecast after the error engine's correction (R41, C2), written beside the raw one so both are graded live."""
    if not shr or not shr.get('ok') or shr.get('p_c2') is None: return []
    return [dict(key=f'dirc2_1_{day}', kind='dir', rule='c2', made=day, due=str((pd.Timestamp(day) + pd.Timedelta(days=1)).date()), h=1, p=shr['p_c2'] / 100, ref=float(close))]


def range_rows(rv):
    out = []
    for rule, x in (rv or {}).items():
        if rule not in ('1d', '4h') or not x: continue
        due = str(pd.Timestamp(x['start']) + pd.Timedelta(seconds=DUR[rule]))[:16]
        for st, lv in (('frozen', x.get('levels')), ('aci', (x.get('aci') or {}).get('levels'))):
            for p, v in (lv or {}).items():
                for side in ('low', 'high'):
                    out.append(dict(key=f"r_{rule}_{x['start']}_{st}_{side}_{p}", kind='range', made=x['start'], due=due, rule=rule, set=st, side=side, prob=int(p), level=float(v[side]), ref=float(x['ref'])))
    return out


def mc_rows(day, value, mc):
    out = []
    for x in (mc or {}).get('rows') or []:
        if x['days'] > 90: continue
        out.append(dict(key=f"mc{x['days']}_{day}", kind='mc', made=day, due=str((pd.Timestamp(day) + pd.Timedelta(days=x['days'])).date()), h=x['days'], lo=x['low'] / 1000, hi=x['high'] / 1000, p=x['mid'] / 1000, prob=x['band'], ref=float(value)))
    return out


def grade(home, b5, close, value):
    """b5: 5-minute bars (index = bar end, UTC). close: daily closes by day. value: the account's daily value by day."""
    with LK:
        d = _load(home)
        if not len(d): return 0
        todo = d.outcome.isna(); n = 0
        if not todo.any(): return 0
        cl = close.copy(); cl.index = pd.DatetimeIndex(cl.index).tz_localize(None) if getattr(cl.index, 'tz', None) is not None else pd.DatetimeIndex(cl.index)
        va = value.copy(); va.index = pd.DatetimeIndex(va.index).tz_localize(None) if getattr(va.index, 'tz', None) is not None else pd.DatetimeIndex(va.index)
        last_bar = b5.index[-1]; bt = b5.index.tz_localize(None) if b5.index.tz is not None else b5.index; lo_ = b5.low.values; hi_ = b5.high.values
        for i in np.where(todo.values)[0]:
            r = d.iloc[i]
            if not np.isfinite(r.ref): continue
            try:
                if r.kind == 'dir':
                    t = pd.Timestamp(r.due)
                    if t not in cl.index: continue
                    y = float(cl[t]); d.at[d.index[i], 'y'] = y; d.at[d.index[i], 'outcome'] = 1. if y > r.ref else 0.; n += 1
                elif r.kind == 'mc':
                    t = pd.Timestamp(r.due)
                    if t not in va.index: continue
                    y = float(va[t]) / r.ref; d.at[d.index[i], 'y'] = y; d.at[d.index[i], 'outcome'] = 1. if r.lo <= y <= r.hi else 0.; n += 1
                elif r.kind == 'range':
                    s = pd.Timestamp(r.made) - pd.Timedelta(minutes=5); e = pd.Timestamp(r.due) - pd.Timedelta(minutes=5)
                    if pd.Timestamp(e, tz='UTC') > last_bar: continue
                    a, b = np.searchsorted(bt.values, np.datetime64(s), 'right'), np.searchsorted(bt.values, np.datetime64(e), 'right')
                    if b <= a: continue
                    hit = (lo_[a:b].min() <= r.level) if r.side == 'low' else (hi_[a:b].max() >= r.level)
                    d.at[d.index[i], 'outcome'] = 1. if hit else 0.; n += 1
            except Exception:
                continue
        if n:
            if len(d) > 200000: d = d.tail(150000)
            tmp = _path(home) + '.tmp'; d.to_csv(tmp, index=False); os.replace(tmp, _path(home))
        return n


def summary(home):
    with LK: d = _load(home)
    g = d.dropna(subset=['outcome']) if len(d) else d; out = dict(total=int(len(d)), graded=int(len(g)), waiting=int(len(d) - len(g)), dir=[], range=[], mc=[])
    try: out['history'] = json.load(open(f'{home}/state/predictions_history.json', encoding='utf-8'))
    except Exception: out['history'] = None
    if not len(g): return out
    se = lambda p, n: np.sqrt(p * (1 - p) / max(n, 1)) * 100
    rl = g['rule'].astype(str).where(g['rule'].notna(), '') if 'rule' in g else pd.Series('', index=g.index); out['dir_c2'] = []
    for key, sub in (('dir', g[(g.kind == 'dir') & (rl != 'c2')]), ('dir_c2', g[(g.kind == 'dir') & (rl == 'c2')])):
      for h, x in sub.groupby('h'):
        o = x.outcome.values; p = x.p.values; br = float(((p - o) ** 2).mean())
        row = dict(h=int(h), n=len(x), hit=round(float(((p > .5) == (o > .5)).mean()) * 100, 1), brier=round(br, 4), skill_vs_coin=round((1 - br / .25) * 100, 1), mean_p=round(float(p.mean()) * 100, 1), rose=round(float(o.mean()) * 100, 1),
                   verdict='מוקדם מדי' if len(x) < 30 else ('יש יתרון על מטבע' if br < .25 - 2 * np.std((p - o) ** 2) / np.sqrt(len(x)) else 'אין יתרון מוכח'))
        if SAFE.get('metrics'):                                  # 9.9.3: the SE of the Brier score with the overlap of h-day forecasts
            xs = x.sort_values('made'); bs = ((xs.p.values - xs.outcome.values) ** 2); se_ = se_overlap(bs, max(0, int(h) - 1))
            row.update(brier_se=None if se_ is None else round(se_, 4), overlap_lag=max(0, int(h) - 1), n_eff=None if not se_ else round(float(np.var(bs) / (se_ * se_)), 1),
                       verdict='מוקדם מדי' if len(x) < 30 else ('יש יתרון על מטבע' if se_ is not None and br < .25 - 2 * se_ else 'אין יתרון מוכח'))
        out[key].append(row)
    for (rule, st), x in g[g.kind == 'range'].groupby(['rule', 'set']):
        rows = []
        for (side, pr), y in x.groupby(['side', 'prob']):
            ob = float(y.outcome.mean()) * 100; rows.append(dict(side=side, prob=int(pr), n=len(y), observed=round(ob, 1), ok=bool(abs(ob - pr) <= 2 * se(pr / 100, len(y)))))
        gap = float(np.mean([abs(r['observed'] - r['prob']) for r in rows])); nw = int(x.made.nunique())
        out['range'].append(dict(rule=rule, set=st, windows=nw, gap=round(gap, 2), levels=rows, verdict='מוקדם מדי' if nw < 30 else ('מכויל' if all(r['ok'] for r in rows) else 'סטייה')))
    for h, x in g[g.kind == 'mc'].groupby('h'):
        c = float(x.outcome.mean()) * 100; b = float(x.prob.iloc[-1])
        row = dict(h=int(h), n=len(x), coverage=round(c, 1), band=b, above_mid=round(float((x.y > x.p).mean()) * 100, 1), verdict='מוקדם מדי' if len(x) < 30 else ('מכויל' if abs(c - b) <= 2 * se(b / 100, len(x)) else 'סטייה'))
        if SAFE.get('metrics'):                                  # 9.9.3: PIT, CRPS, conditional coverage, overlap-aware SE
            xs = x.sort_values('made'); ins = xs.outcome.values.astype(float); lag = max(0, int(h) - 1); s_ = se_overlap(ins, lag); bb = b / 100 if b > 1 else b
            row.update(cond=cond_coverage(ins, bb), coverage_se=None if s_ is None else round(s_ * 100, 2), overlap_lag=lag,
                       pit=pit_bins(xs.y.values, xs.lo.values, xs.p.values, xs.hi.values, bb), crps=round(crps_q(xs.y.values, {(1 - bb) / 2: xs.lo.values, .5: xs.p.values, (1 + bb) / 2: xs.hi.values}), 5),
                       verdict='מוקדם מדי' if len(x) < 30 else ('מכויל' if s_ is not None and abs(c - b) <= 2 * s_ * 100 else 'סטייה'))
        out['mc'].append(row)
    out['note'] = 'כל תחזית נרשמת לפני שהתוצאה קיימת, ונבדקת כשמגיע זמנה. תחזיות יומיות חופפות זו לזו, אז 30 תחזיות של 30 יום הן בערך ראיה של חודשיים, לא של 30 חודשים.'
    if SAFE.get('metrics'): out['note'] += ' מ-9.9.3 פסק הדין משתמש בטעות תקן שמתחשבת בחפיפה, ולכל פס מוצגים PIT, CRPS וכיסוי מותנה (האם פספוסים באים ברצף).'
    return out


def history(home, comb, ranges, cals):
    """Walk-forward record on history, so verdicts exist from day one instead of after months of live forecasts.
    comb: selfcorr.combined output (with history); ranges: selfcorr.range_record outputs; cals: {30: cal, 90: cal} from expect.calibration."""
    o = dict(made=pd.Timestamp.now(tz='UTC').strftime('%Y-%m-%d %H:%M'), dir=[], range=[], mc=[],
             note='בדיקה על ההיסטוריה כמו בזמן אמת: כל תחזית חושבה רק ממה שהיה ידוע לפניה, ואז הושוותה למה שקרה. זה מחליף את ההמתנה, לא את המעקב החי.')
    for x in comb or []:
        h = x.get('history') or {}; a = h.get('all')
        if not a: continue
        sv = a['skill_vs_base']; o['dir'].append(dict(h=x['h'], since=h.get('since'), **a, by_year=h.get('by_year'), verdict='יתרון קטן מעל הבסיס' if sv > 1 else ('יתרון זניח' if sv > 0 else 'אין יתרון')))
    for r in ranges or []:
        if not r: continue
        for st in ('frozen', 'aci'):
            R = [z for z in r['rows'] if z['set'] == st]
            if not R: continue
            ok = [abs(z['observed'] - z['prob']) <= max(2., 2 * np.sqrt(z['prob'] * (100 - z['prob']) / z['n'])) for z in R]
            o['range'].append(dict(rule=r['rule'], set=st, since=r['since'], windows=max(z['n'] for z in R), gap=round(float(np.mean([abs(z['observed'] - z['prob']) for z in R])), 2),
                                   gap365=round(float(np.mean([abs(z['last365'] - z['prob']) for z in R])), 2), levels=R, verdict='מכויל' if all(ok) else 'סטייה'))
    for h, c in sorted((cals or {}).items()):
        if c: o['mc'].append(dict(h=int(h), n=c['n'], coverage=c['coverage'], coverage_c=c['coverage_c'], above_mid=c['above_mid'], verdict=c['verdict'], verdict_c=c['verdict_c']))
    try:
        tmp = f'{home}/state/predictions_history.json.tmp'; json.dump(o, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False); os.replace(tmp, f'{home}/state/predictions_history.json')
    except Exception: pass
    return o
