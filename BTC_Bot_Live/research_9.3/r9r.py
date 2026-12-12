import json, math, numpy as np, pandas as pd
from numba import njit
m = pd.read_pickle('/home/claude/research/out/m1.pkl'); m = m[m.index >= '2017-12-01'][['open', 'high', 'low', 'close']].dropna()
O, H, L, C = (m[c].values.astype(np.float64) for c in ('open', 'high', 'low', 'close')); T = m.index; EPS = .0005
@njit(cache=True)
def grid(O, H, L, C, s, fee, i0, i1, day_end):
    p0 = O[i0]; u = 500.; q = 500. / p0; ls = math.log(1 + s); lev = 0                         # level index of the last fill, price = p0 * (1+s)^lev
    out = np.empty(i1 - i0); ntr = 0; seg = np.empty(5)
    prev = O[i0]; bad = 0
    for i in range(i0, i1):
        seg[0] = prev
        if C[i] >= O[i]: seg[1] = O[i]; seg[2] = L[i]; seg[3] = H[i]; seg[4] = C[i]
        else: seg[1] = O[i]; seg[2] = H[i]; seg[3] = L[i]; seg[4] = C[i]
        for k in range(1, 5):
            a = seg[k - 1]; b = seg[k]
            if b < a:                                                                          # moving down: every resting buy crossed fills
                while True:
                    lv = p0 * math.exp((lev - 1) * ls)
                    if b <= lv * (1 - EPS):
                        E = u + q * lv; dq = (E / 2 - q * lv) / lv
                        if dq > 0:
                            cost = dq * lv * (1 + fee)
                            if cost <= u: u -= cost; q += dq; ntr += 1
                        lev -= 1
                    else: break
            elif b > a:
                while True:
                    lv = p0 * math.exp((lev + 1) * ls)
                    if b >= lv * (1 + EPS):
                        E = u + q * lv; dq = (q * lv - E / 2) / lv
                        if dq > 0: u += dq * lv * (1 - fee); q -= dq; ntr += 1
                        lev += 1
                    else: break
        prev = C[i]
        if C[i] < p0 * math.exp((lev - 1) * ls) * (1 - EPS) or C[i] > p0 * math.exp((lev + 1) * ls) * (1 + EPS): bad += 1
        out[i - i0] = u + q * C[i]
    return out, ntr, u, q, bad
def run(a, b, s, fee):
    i0, i1 = int(np.searchsorted(T, pd.Timestamp(a, tz='UTC'))), int(np.searchsorted(T, pd.Timestamp(b, tz='UTC')))
    eq, n, u, q, bad = grid(O, H, L, C, s, fee, i0, i1, 0); v = pd.Series(eq, index=T[i0:i1]).resample('1D').last().dropna(); p0 = O[i0]; p1 = C[i1 - 1]
    yrs = (T[i1 - 1] - T[i0]).days / 365.25
    return v, dict(final=round(float(v.iloc[-1]), 1), dd=round(float((v / v.cummax() - 1).min() * 100), 1), trades_per_year=round(n / yrs, 0),
                   btc_end_vs_start=round(float(q / (500 / p0)), 3), usd_end_vs_start=round(float(u / 500), 3), minutes_off_grid=int(bad))
def bench(a, b):
    px = pd.Series(C, index=T)[(T >= pd.Timestamp(a, tz='UTC')) & (T < pd.Timestamp(b, tz='UTC'))].resample('1D').last().dropna(); po = O[int(np.searchsorted(T, pd.Timestamp(a, tz='UTC')))]
    basket = 500 + 500 * px / po; reb = [500 + 500 * px.iloc[0] / po]; w = (500 * px.iloc[0] / po) / reb[0]
    for i in range(1, len(px)):
        r = px.iloc[i] / px.iloc[i - 1] - 1; v = reb[-1] * (1 + w * r); w = w * (1 + r) / (1 + w * r)
        if px.index[i].day == 1: v *= 1 - .0025 * abs(w - .5); w = .5
        reb.append(v)
    return basket, pd.Series(reb, index=px.index)
res = {}
for per, a, b in (('2022+', '2022-01-01', '2026-11-09'), ('2018-2021', '2018-01-01', '2022-01-01')):
    bl, rb = bench(a, b); res[per] = dict(basket_line=round(float(bl.iloc[-1]), 1), rebalanced_monthly=round(float(rb.iloc[-1]), 1), grid={})
    for fee in (.0025, .001, .0005):
        for s in (.003, .005, .0075, .01, .015, .02, .03):
            v, row = run(a, b, s, fee); blr = bl.reindex(v.index, method='ffill')
            row['above_line_pct_days'] = round(float((v > blr).mean() * 100), 1); row['vs_line_pct'] = round(float((v.iloc[-1] / bl.iloc[-1] - 1) * 100), 1)
            if per == '2022+': row['years_above_line'] = int(sum(1 for y in range(2022, 2027) if (v.index.year == y).sum() > 5 and v[v.index.year == y].iloc[-1] / v[v.index.year == y].iloc[0] > blr[blr.index.year == y].iloc[-1] / blr[blr.index.year == y].iloc[0]))
            res[per]['grid'][f'fee {fee * 100:g}% step {s * 100:g}%'] = row
    print(per, 'line', res[per]['basket_line'], 'reb', res[per]['rebalanced_monthly'], flush=True)
    for k, r in res[per]['grid'].items(): print(' ', k, r, flush=True)
A, B = res['2022+'], res['2018-2021']; res['R33_passed'] = {}; res['note'] = 'second run after the fix in PREREG_b part g; the first run is r9r_first_run_bug.json'
for s in (.003, .005, .0075, .01, .015, .02, .03):
    k = f'fee 0.25% step {s * 100:g}%'; a_, b_ = A['grid'][k], B['grid'][k]
    res['R33_passed'][f'step {s * 100:g}%'] = bool(a_['final'] > A['basket_line'] and b_['final'] > B['basket_line'] and a_['final'] > A['rebalanced_monthly'] and b_['final'] > B['rebalanced_monthly'] and a_['years_above_line'] >= 3)
print('R33', res['R33_passed']); json.dump(res, open('/home/claude/research/v26/r9r.json', 'w'), indent=1)
