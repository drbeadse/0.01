"""Measurement (no gate), 15.11.2026: the lowest and highest in every time frame, and every swing that cleared the cost, since 2022.
Part 1: for minute, hour, day, week, month and year: the mean range (high / low - 1), how many round-trip costs (0.6%) it holds, and where in
the period the low and the high fall, against the random-walk baseline (arcsine law: 20.5% in the first tenth, 20.5% in the last).
Part 2: the zigzag of minute highs and lows at thresholds 0.3% .. 30%: up-legs per year, their size and length, the hindsight net per leg
after costs (an upper bound, not a strategy), and the net of the mechanical rule that buys when the low is confirmed (price up th from it)
and sells when the top is confirmed (price down th from it)."""
import json, math, numpy as np, pandas as pd
from numba import njit
C2 = .003; RT = (1 - C2) ** 2
m = pd.read_pickle('/home/claude/research/out/m1.pkl'); m = m[m.index >= '2013-06-01'][['open', 'high', 'low', 'close']].dropna()
res = {}
# ---------------- part 1
A = m[m.index >= '2022-01-01']
def where(g, col, fn):
    t = getattr(g[col], fn)(); return t
R = {}
for name, rule in (('minute', None), ('hour', 'h'), ('day', 'D'), ('week', 'W-MON'), ('month', 'MS'), ('year', 'YS')):
    src = m if name == 'year' else A
    if name == 'year': src = src[(src.index >= '2014-01-01') & (src.index < '2026-01-01')]
    if rule is None:
        rg = (src.high / src.low - 1); R[name] = dict(periods=int(len(rg)), mean_range_pct=round(float(rg.mean() * 100), 3), median_range_pct=round(float(rg.median() * 100), 3),
                                                      share_over_cost_pct=round(float((rg > .006).mean() * 100), 2)); continue
    key = src.index.floor('h') if rule == 'h' else src.index.floor('D') if rule == 'D' else src.index.to_period({'W-MON': 'W-SUN', 'MS': 'M', 'YS': 'Y'}[rule]).start_time.tz_localize('UTC')
    g = src.groupby(key); hi = g.high.max(); lo = g.low.min(); n = g.size(); full = n >= n.median() * .95
    rg = (hi / lo - 1)[full]
    t_lo = g.low.idxmin()[full]; t_hi = g.high.idxmax()[full]; t0 = g.apply(lambda x: x.index[0])[full] if name in ('month', 'year') else pd.Series(rg.index, index=rg.index)
    t1 = g.apply(lambda x: x.index[-1])[full] if name in ('month', 'year') else None
    span = {'hour': 3600, 'day': 86400, 'week': 7 * 86400}.get(name)
    f_lo = ((t_lo - t0).dt.total_seconds() / ((t1 - t0).dt.total_seconds() if span is None else span)).clip(0, 1)
    f_hi = ((t_hi - t0).dt.total_seconds() / ((t1 - t0).dt.total_seconds() if span is None else span)).clip(0, 1)
    row = dict(periods=int(full.sum()), mean_range_pct=round(float(rg.mean() * 100), 2), median_range_pct=round(float(rg.median() * 100), 2), round_trips=round(float(rg.median() / .006), 1),
               share_over_cost_pct=round(float((rg > .006).mean() * 100), 1),
               low_first_tenth_pct=round(float((f_lo <= .1).mean() * 100), 1), low_last_tenth_pct=round(float((f_lo >= .9).mean() * 100), 1),
               high_first_tenth_pct=round(float((f_hi <= .1).mean() * 100), 1), high_last_tenth_pct=round(float((f_hi >= .9).mean() * 100), 1),
               low_before_high_pct=round(float((t_lo < t_hi).mean() * 100), 1))
    if name == 'day':
        hl = t_lo.dt.hour.value_counts(normalize=True).sort_values(ascending=False); hh = t_hi.dt.hour.value_counts(normalize=True).sort_values(ascending=False)
        row['low_top_hours_utc'] = {int(k): round(v * 100, 1) for k, v in hl.head(3).items()}; row['high_top_hours_utc'] = {int(k): round(v * 100, 1) for k, v in hh.head(3).items()}
        row['low_bottom_hours_utc'] = {int(k): round(v * 100, 1) for k, v in hl.tail(3).items()}
    if name == 'week':
        row['low_by_weekday_pct'] = {int(k): round(v * 100, 1) for k, v in t_lo.dt.dayofweek.value_counts(normalize=True).sort_index().items()}
        row['high_by_weekday_pct'] = {int(k): round(v * 100, 1) for k, v in t_hi.dt.dayofweek.value_counts(normalize=True).sort_index().items()}
    if name == 'year':
        row['by_year'] = {int(k.year): dict(range_pct=round(float(v * 100), 0)) for k, v in rg.items()}
        row['low_month'] = {int(k.year): int(v.month) for k, v in t_lo.items()}; row['high_month'] = {int(k.year): int(v.month) for k, v in t_hi.items()}
    R[name] = row; print(name, json.dumps(row)[:400], flush=True)
R['random_walk_tenth_pct'] = round(2 / math.pi * math.asin(math.sqrt(.1)) * 100, 1)
res['extremes'] = R
# ---------------- part 2
@njit(cache=True)
def zz(H, L, th):
    n = len(H); typ = np.zeros(n, np.int8); px = np.zeros(n); idx = np.zeros(n, np.int64); k = 0
    hi = H[0]; lo = L[0]; ihi = 0; ilo = 0; d = 0
    for i in range(1, n):
        if d == 0:
            if H[i] > hi: hi = H[i]; ihi = i
            if L[i] < lo: lo = L[i]; ilo = i
            if hi >= lo * (1 + th) and ilo < ihi:
                typ[k] = -1; px[k] = lo; idx[k] = ilo; k += 1; d = 1
            elif lo <= hi * (1 - th) and ihi < ilo:
                typ[k] = 1; px[k] = hi; idx[k] = ihi; k += 1; d = -1
        elif d == 1:
            if H[i] > hi: hi = H[i]; ihi = i
            elif L[i] <= hi * (1 - th):
                typ[k] = 1; px[k] = hi; idx[k] = ihi; k += 1; d = -1; lo = L[i]; ilo = i
        else:
            if L[i] < lo: lo = L[i]; ilo = i
            elif H[i] >= lo * (1 + th):
                typ[k] = -1; px[k] = lo; idx[k] = ilo; k += 1; d = 1; hi = H[i]; ihi = i
    return typ[:k], px[:k], idx[:k]
H = A.high.values.astype(np.float64); L = A.low.values.astype(np.float64); T = A.index; yrs = (T[-1] - T[0]).days / 365.25; Z = {}
for th in (.003, .005, .01, .02, .03, .05, .1, .2, .3):
    typ, px, ix = zz(H, L, th); legs = []
    for j in range(len(typ) - 1):
        if typ[j] == -1 and typ[j + 1] == 1: legs.append((px[j], px[j + 1], ix[j], ix[j + 1]))
    lg = np.array(legs); s = lg[:, 1] / lg[:, 0] - 1; dur_h = (lg[:, 3] - lg[:, 2]) / 60.
    orc = (1 + s) * RT - 1; cap = lg[:, 1] * (1 - th) / (lg[:, 0] * (1 + th)) * RT - 1
    yr = T[lg[:, 2].astype(int)].year; by = pd.Series(np.log1p(cap)).groupby(yr).sum()
    Z[f'{th * 100:g}%'] = dict(up_legs_per_year=round(len(lg) / yrs, 1), median_leg_pct=round(float(np.median(s) * 100), 2), median_hours=round(float(np.median(dur_h)), 1),
        hindsight_net_per_leg_pct=round(float(orc.mean() * 100), 2), hindsight_net_per_year_pct=round(float(np.expm1(np.log1p(orc).sum() / yrs) * 100), 0),
        rule_net_per_leg_pct=round(float(cap.mean() * 100), 3), rule_t=round(float(cap.mean() / cap.std() * math.sqrt(len(cap))), 2), rule_win_pct=round(float((cap > 0).mean() * 100), 1),
        rule_per_year_pct=round(float(np.expm1(np.log1p(cap).sum() / yrs) * 100), 1), rule_years_positive=f'{int((by > 0).sum())}/{len(by)}')
    print(f'{th * 100:g}%', json.dumps(Z[f'{th * 100:g}%']), flush=True)
res['zigzag'] = Z; res['hold_per_year_pct'] = round(float(((A.close.iloc[-1] / A.close.iloc[0]) ** (1 / yrs) - 1) * 100), 1)
json.dump(res, open('/home/claude/research/v26/r9u.json', 'w'), indent=1, default=str); print('hold/yr', res['hold_per_year_pct'])
