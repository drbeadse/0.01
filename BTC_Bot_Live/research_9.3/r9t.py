"""Measurement (no gate), 15.11.2026: does "move to what worked lately" beat "stay with what passed its test"?
Nine families as daily values from 2016 (the same code as research_9.2: V7's core, bands of 10% (R22), V7 with half its short (R6b), the
hourly harvest ladder (R3 rules) and its volatility-timed variant (R19), the 3% and 10% "buy after confirmation" rules, holding, cash).
Each month: rank the families by their return over the last 90 and 365 days; (a) does that rank say anything about the next month
(Spearman correlation, mean over months, t); (b) four ways to choose, from 2018 and from 2022: stay with V7's core; move every month to
the best of the last 90 days; to the best of the last 365 days; an equal mix of the three that passed (V7 core, harvest, half short).
A move costs 0.3% of what moved."""
import sys, json, math, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/research/v24'); sys.path.insert(0, '/home/claude/research/pkg/v92/BTC_Bot_Live/app')
import pathlib9 as P, harvest as HV, loop as LP
from numba import njit
m = pd.read_pickle('/home/claude/research/out/m1.pkl'); m = m[m.index >= '2013-01-01']; h = P.hourly(m); del m
idx = h.index; O, H, L, C = (h[c].values.astype(np.float64) for c in ('open', 'high', 'low', 'close'))
A, B = '2016-01-01', '2026-11-09'; i0, i1 = np.searchsorted(idx, pd.Timestamp(A, tz='UTC')), np.searchsorted(idx, pd.Timestamp(B, tz='UTC'))
D7 = pd.read_pickle('/home/claude/research/v21/v7days.pkl'); tg = (D7.target.astype(float).ffill().fillna(0) / 100); tg.index = tg.index.tz_localize('UTC') if tg.index.tz is None else tg.index
tgh = tg.reindex(idx.floor('D')).values
def daily(vals, days): return pd.Series(vals, index=pd.DatetimeIndex(days).floor('D'))
def core(band):
    cash, q, prev, vals, days = 1000., 0., None, [], []
    for i in range(i0, i1):
        x = tgh[i]
        if x != x: continue
        p = O[i]; E = cash + q * p
        if prev is None or abs(x - prev) > 1e-9 or (band is not None and abs(q * p / E - x) > band):
            dq = x * E / p - q; cash -= dq * p + abs(dq * p) * .003; q += dq; prev = x
        if idx[i].hour == 23: vals.append(cash + q * C[i]); days.append(idx[i])
    return daily(vals, days)
lr = np.log(h.close).diff(); rv = lambda k: (lr ** 2).rolling(k).mean() * 24
volh = np.sqrt(.4 * rv(24) + .4 * rv(168) + .2 * rv(720)).shift(1).values
d = h.close.resample('1D').last().dropna(); vold = np.log(d).diff().rolling(30).std().shift(1).reindex(idx, method='ffill').values
def ladder(vol):
    Ld = HV.Ladder(cash=1000., fee=.003); vals, days = [], []
    for i in range(i0, i1):
        if vol[i] == vol[i]: Ld.step_bar(str(idx[i]), H[i], L[i], C[i], 1., float(vol[i]), True, 1., 2., 1.)
        if idx[i].hour == 23: vals.append(Ld.value(C[i])); days.append(idx[i])
    return daily(vals, days)
@njit(cache=True)
def zzrule(H, L, C, th, c):
    n = len(H); eq = np.empty(n); cash = 1000.; q = 0.; hi = H[0]; lo = L[0]; d = 0
    for i in range(n):
        if d == 0:
            hi = max(hi, H[i]); lo = min(lo, L[i])
            if H[i] >= lo * (1 + th): d = 1; px = lo * (1 + th); q = cash * (1 - c) / px; cash = 0.; hi = H[i]
            elif L[i] <= hi * (1 - th): d = -1; lo = L[i]
        elif d == 1:
            if H[i] > hi: hi = H[i]
            elif L[i] <= hi * (1 - th): d = -1; px = hi * (1 - th); cash = q * px * (1 - c); q = 0.; lo = L[i]
        else:
            if L[i] < lo: lo = L[i]
            elif H[i] >= lo * (1 + th): d = 1; px = lo * (1 + th); q = cash * (1 - c) / px; cash = 0.; hi = H[i]
        eq[i] = cash + q * C[i]
    return eq
F = {}
F['hold'] = daily(1000 * C[i0:i1] / C[i0], idx[i0:i1]).groupby(level=0).last()
F['v7_core'] = core(None); F['band10'] = core(.10)
ms = LP.margin_short_value(D7, pd.Timestamp(A), size=.5); ms.index = pd.DatetimeIndex(ms.index).tz_localize('UTC') if ms.index.tz is None else ms.index; F['v7_half_short'] = ms
F['harvest'] = ladder(vold); F['harvest_timed'] = ladder(volh)
for th in (.03, .10):
    e = zzrule(H[i0:i1], L[i0:i1], C[i0:i1], th, .003); F[f'zz{int(th * 100)}'] = daily(e, idx[i0:i1]).groupby(level=0).last()
F['cash'] = pd.Series(1000., index=F['hold'].index)
V = pd.DataFrame({k: v.groupby(level=0).last() for k, v in F.items()}).dropna(); print('families', list(V.columns), V.index[0], V.index[-1], len(V), flush=True)
print({k: round(float(V[k].iloc[-1] / V[k].iloc[0] * 1000), 0) for k in V}, flush=True)
R = V.pct_change().fillna(0.); months = V.resample('MS').first().index
res = dict(families=list(V.columns), final_from_2016={k: round(float(V[k].iloc[-1] / V[k].iloc[0] * 1000), 1) for k in V})
# (a) persistence of the ranking
pers = {}
for look in (90, 365):
    rh = []
    for mo in months:
        t = V.index[V.index.searchsorted(mo)] if mo >= V.index[0] else None
        if t is None or (t - V.index[0]).days < look + 5: continue
        nxt = mo + pd.offsets.MonthBegin(1)
        if nxt > V.index[-1]: break
        past = V.loc[:t].iloc[-1] / V.loc[:t - pd.Timedelta(days=look)].iloc[-1] - 1; fut = V.loc[:nxt].iloc[-1] / V.loc[:t].iloc[-1] - 1
        fam = [c for c in V.columns if c != 'cash']; rh.append(pd.Series(past[fam]).rank().corr(pd.Series(fut[fam]).rank()))
    rh = np.array(rh); pers[f'{look}d'] = dict(months=int(len(rh)), mean_rank_corr=round(float(rh.mean()), 3), t=round(float(rh.mean() / rh.std() * math.sqrt(len(rh))), 2))
res['persistence'] = pers; print('persistence', pers, flush=True)
# (b) four ways to choose
def run(start, rule):
    st = pd.Timestamp(start, tz='UTC'); val = 1000.; cur = None; w = None; out = []; days = V.index[V.index >= st]; moves = 0
    for i, t in enumerate(days):
        if i == 0 or t.month != days[i - 1].month:
            if rule == 'fixed': nw = {'v7_core': 1.}
            elif rule == 'mix_passed': nw = {'v7_core': 1 / 3, 'harvest': 1 / 3, 'v7_half_short': 1 / 3}
            else:
                look = 90 if rule == 'chase90' else 365; past = V.loc[:t].iloc[-2] / V.loc[:t - pd.Timedelta(days=look)].iloc[-1] - 1; nw = {past.idxmax(): 1.}
            if w is not None:
                turn = sum(abs(nw.get(k, 0) - w.get(k, 0)) for k in set(nw) | set(w)) / 2; val *= 1 - .003 * turn; moves += turn > 1e-9
            w = nw
        if i > 0: val *= 1 + sum(wt * R.loc[t, k] for k, wt in w.items())
        out.append(val)
    s = pd.Series(out, index=days); return dict(final=round(float(s.iloc[-1]), 1), dd=round(float((s / s.cummax() - 1).min() * 100), 1), switches=int(moves))
res['choice'] = {per: {r: run(st, r) for r in ('fixed', 'chase90', 'chase365', 'mix_passed')} for per, st in (('2018+', '2018-01-01'), ('2022+', '2022-01-01'))}
print('choice', json.dumps(res['choice']), flush=True)
# (c) who was best each month, and how often a family that failed its test beat V7's core
best = {}; beat = {}
for mo in months[1:]:
    nxt = mo + pd.offsets.MonthBegin(1)
    if mo < V.index[0] or nxt > V.index[-1]: continue
    t = V.index[V.index.searchsorted(mo)]; fut = V.loc[:nxt].iloc[-1] / V.loc[:t].iloc[-1] - 1; b = fut.idxmax(); best[b] = best.get(b, 0) + 1
    for k in V.columns:
        if k not in ('v7_core', 'cash'): beat[k] = beat.get(k, 0) + int(fut[k] > fut['v7_core'])
nm = sum(best.values()); res['best_month_share_pct'] = {k: round(v / nm * 100, 1) for k, v in sorted(best.items(), key=lambda x: -x[1])}
res['beat_v7_core_months_pct'] = {k: round(v / nm * 100, 1) for k, v in beat.items()}; res['months'] = nm
print('best', res['best_month_share_pct'], 'beat', res['beat_v7_core_months_pct'], flush=True)
json.dump(res, open('/home/claude/research/v26/r9t.json', 'w'), indent=1, default=str)
