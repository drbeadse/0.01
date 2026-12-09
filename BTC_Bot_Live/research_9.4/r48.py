# R48: reload inside the trend (steps), PREREG_b part m. Minute path engine; the baseline is R35's V7 core (market at the day's first minute).
import json, numpy as np, pandas as pd
from numba import njit
m = pd.read_pickle('/home/claude/research/out/m1.pkl'); m = m[m.index >= '2017-12-01'][['open', 'high', 'low', 'close']].dropna()
O, H, L, C = (m[c].values.astype(np.float64) for c in ('open', 'high', 'low', 'close')); T = m.index
D7 = pd.read_pickle('/home/claude/research/v21/v7days.pkl'); tg = (D7.target.astype(float).ffill().fillna(0) / 100)
tg.index = pd.DatetimeIndex(tg.index).tz_localize('UTC') if tg.index.tz is None else tg.index
day0 = T.floor('D'); first = np.r_[True, day0[1:] != day0[:-1]]; dayend = np.r_[first[1:], True]
tday = np.full(len(T), np.nan); fi = np.flatnonzero(first); tday[fi] = tg.reindex(day0[fi]).values
@njit
def run(O, H, L, C, tday, dayend, i0, i1, X, z, fee, slip, eps):
    u = 1000.; q = 0.; prev = -1.; tx = 0.; low = 0.; top = 0.; conf = False; wait = False; sq = 0.; sp = 0.; proceeds = 0.
    nd = 0
    for i in range(i0, i1):
        if dayend[i]: nd += 1
    vals = np.empty(nd); k = 0; nsell = 0; nlim = 0; nstop = 0; ncore = 0; seg = np.empty(5); pc = C[i0 - 1]
    for i in range(i0, i1):
        x = tday[i]
        if x == x and abs(x - prev) > 1e-9:                                  # the core changes target: it decides the whole position
            p0 = O[i]; E = u + q * p0; dq = x * E / p0 - q; pf = p0 * (1 + slip) if dq > 0 else p0 * (1 - slip)
            if dq > 0: dq = min(dq, u / (pf * (1 + fee)))
            u -= dq * pf + abs(dq * pf) * fee; q += dq; ncore += 1
            if dq > 0: low = pf; conf = False
            wait = False; prev = x; tx = x
        seg[0] = pc; seg[1] = O[i]
        if C[i] >= O[i]: seg[2] = L[i]; seg[3] = H[i]
        else: seg[2] = H[i]; seg[3] = L[i]
        seg[4] = C[i]
        if X < 1e8 and tx > 0:
            for g in range(1, 5):
                a = seg[g - 1]; b = seg[g]
                if wait:
                    lm = sp * (1 - z); st = top * 1.002
                    if b < a and b <= lm * (1 - eps):
                        px = a if a <= lm * (1 - eps) else lm; dq = min(proceeds / (px * (1 + fee)), u / (px * (1 + fee)))
                        u -= dq * px * (1 + fee); q += dq; wait = False; low = px; conf = False; nlim += 1; continue
                    if b > a and b >= st:
                        px = (a if a >= st else st) * (1 + slip); dq = min(proceeds / (px * (1 + fee)), u / (px * (1 + fee)))
                        u -= dq * px * (1 + fee); q += dq; wait = False; low = px; conf = False; nstop += 1; continue
                elif q > 0:
                    if not conf:
                        if b < low: low = b
                        if b >= low * (1 + X): conf = True; top = b
                    else:
                        if b > top: top = b
                        lv = top * (1 - z)
                        if b < a and b <= lv:
                            px = (a if a <= lv else lv) * (1 - slip); sq = q * .5; proceeds = sq * px * (1 - fee); u += proceeds; q -= sq
                            sp = (a if a <= lv else lv); wait = True; nsell += 1
        pc = C[i]
        if dayend[i]: vals[k] = u + q * C[i]; k += 1
    return vals, nsell, nlim, nstop, ncore
FEE, SLIP, EPS = .0025, .0005, .0005
days = day0[dayend]
res = dict(prereg='PREREG_b part m (R48)', periods={})
for per, a, b in (('2018-2021', '2018-01-01', '2022-01-01'), ('2022+', '2022-01-01', '2026-11-09')):
    i0, i1 = int(np.searchsorted(T, pd.Timestamp(a, tz='UTC'))), int(np.searchsorted(T, pd.Timestamp(b, tz='UTC')))
    di = pd.DatetimeIndex(days[(days >= pd.Timestamp(a, tz='UTC')) & (days < pd.Timestamp(b, tz='UTC'))])
    vb, *_ = run(O, H, L, C, tday, dayend, i0, i1, 1e9, .02, FEE, SLIP, EPS); vb = pd.Series(vb, index=di)
    row = dict(v7_core=dict(final=round(float(vb.iloc[-1]), 1), dd=round(float((vb / vb.cummax() - 1).min() * 100), 1)), variants={})
    for X in (.05, .10):
        for z in (.02, .04):
            v, ns, nl, nt, nc = run(O, H, L, C, tday, dayend, i0, i1, X, z, FEE, SLIP, EPS); v = pd.Series(v, index=di)
            yrs = (di[-1] - di[0]).days / 365.25
            r = dict(final=round(float(v.iloc[-1]), 1), dd=round(float((v / v.cummax() - 1).min() * 100), 1), sells_per_year=round(ns / yrs, 1),
                     reload_by_limit_pct=round(nl / max(ns, 1) * 100, 1), reload_by_stop_pct=round(nt / max(ns, 1) * 100, 1))
            if per == '2022+': r['years_better'] = int(sum(1 for y in range(2022, 2027) if (v.index.year == y).sum() > 5 and v[v.index.year == y].iloc[-1] / v[v.index.year == y].iloc[0] > vb[vb.index.year == y].iloc[-1] / vb[vb.index.year == y].iloc[0]))
            row['variants'][f'X{int(X * 100)} z{int(z * 100)}'] = r
    res['periods'][per] = row; print(per, json.dumps(row), flush=True)
A, B = res['periods']['2018-2021'], res['periods']['2022+']; ok = {}
for kk in A['variants']:
    a_, b_ = A['variants'][kk], B['variants'][kk]
    ok[kk] = bool(a_['final'] > A['v7_core']['final'] and b_['final'] > B['v7_core']['final'] and b_['years_better'] >= 3 and a_['dd'] >= A['v7_core']['dd'] - 2 and b_['dd'] >= B['v7_core']['dd'] - 2)
nb = {'X5 z2': ['X10 z2', 'X5 z4'], 'X5 z4': ['X10 z4', 'X5 z2'], 'X10 z2': ['X5 z2', 'X10 z4'], 'X10 z4': ['X5 z4', 'X10 z2']}
both = {kk: bool(A['variants'][kk]['final'] > A['v7_core']['final'] and B['variants'][kk]['final'] > B['v7_core']['final']) for kk in A['variants']}
res['R48_passed'] = {kk: bool(ok[kk] and any(both[n] for n in nb[kk])) for kk in ok}; res['R48_level'] = ok
print('R48', res['R48_level'], res['R48_passed']); json.dump(res, open('r48.json', 'w'), indent=1)
