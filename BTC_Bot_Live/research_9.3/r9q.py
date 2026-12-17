import json, math, numpy as np, pandas as pd, importlib.util
spec = importlib.util.spec_from_file_location('r9r', '/home/claude/research/v26/r9r.py')
m = pd.read_pickle('/home/claude/research/out/m1.pkl'); m = m[m.index >= '2017-12-01'][['open', 'high', 'low', 'close']].dropna()
O, H, L, C = (m[c].values.astype(np.float64) for c in ('open', 'high', 'low', 'close')); T = m.index; EPS = .0005
res = {}
# ---- R34: wider steps with the fixed grid (import the compiled function from r9r without rerunning its main part)
src = open('/home/claude/research/v26/r9r.py').read(); src = src[:src.index('res = {}')].replace('@njit(cache=True)', '@njit')
g = {}; exec(src, g)
for per, a, b in (('2022+', '2022-01-01', '2026-11-09'), ('2018-2021', '2018-01-01', '2022-01-01')):
    bl, rb = g['bench'](a, b); res.setdefault('R34', {})[per] = dict(basket_line=round(float(bl.iloc[-1]), 1), rebalanced_monthly=round(float(rb.iloc[-1]), 1), grid={})
    for s in (.05, .075, .10, .15, .20):
        v, row = g['run'](a, b, s, .0025); blr = bl.reindex(v.index, method='ffill')
        if per == '2022+': row['years_above_line'] = int(sum(1 for y in range(2022, 2027) if (v.index.year == y).sum() > 5 and v[v.index.year == y].iloc[-1] / v[v.index.year == y].iloc[0] > blr[blr.index.year == y].iloc[-1] / blr[blr.index.year == y].iloc[0]))
        res['R34'][per]['grid'][f'step {s * 100:g}%'] = row
    print('R34', per, res['R34'][per], flush=True)
A, B = res['R34']['2022+'], res['R34']['2018-2021']
res['R34_passed'] = {k: bool(A['grid'][k]['final'] > A['basket_line'] and B['grid'][k]['final'] > B['basket_line'] and A['grid'][k]['final'] > A['rebalanced_monthly'] and B['grid'][k]['final'] > B['rebalanced_monthly'] and A['grid'][k]['years_above_line'] >= 3) for k in A['grid']}
print('R34 passed', res['R34_passed'], flush=True)
# ---- R35: resting orders for the core's own changes
D7 = pd.read_pickle('/home/claude/research/v21/v7days.pkl'); tg = (D7.target.astype(float).ffill().fillna(0) / 100)
tg.index = pd.DatetimeIndex(tg.index).tz_localize('UTC') if tg.index.tz is None else tg.index
day0 = T.floor('D'); first = np.r_[True, day0[1:] != day0[:-1]]; starts = np.flatnonzero(first)
def core(a, b, x, W):
    i0, i1 = np.searchsorted(T, pd.Timestamp(a, tz='UTC')), np.searchsorted(T, pd.Timestamp(b, tz='UTC'))
    cash, q, prev = 1000., 0., None; vals, days = [], []; n = nf = 0; gain = []
    st = starts[(starts >= i0) & (starts < i1)]
    for j, s0 in enumerate(st):
        d = day0[s0]; tx = tg.get(d.tz_localize(None) if d.tz is not None and tg.index.tz is None else d, np.nan)
        e = st[j + 1] if j + 1 < len(st) else i1
        if tx == tx and (prev is None or abs(tx - prev) > 1e-9):
            p0 = O[s0]; E = cash + q * p0; dq = tx * E / p0 - q; prev = tx; n += 1
            pf, fee = p0 * (1.0005 if dq > 0 else .9995), .0025                               # baseline: market at the open, fee + 0.05% slippage
            if x > 0:
                lim = p0 * (1 - x) if dq > 0 else p0 * (1 + x); w_end = min(s0 + int(W * 60), e - 1); hit = -1
                seg = (L[s0:w_end + 1] <= lim * (1 - EPS)) if dq > 0 else (H[s0:w_end + 1] >= lim * (1 + EPS))
                k = np.flatnonzero(seg)
                if len(k): pf = lim; nf += 1
                else: pf = O[w_end] * (1.0005 if dq > 0 else .9995)
            if dq > 0: dq = min(dq, cash / (pf * (1 + fee)))
            cash -= dq * pf + abs(dq * pf) * fee; q += dq
            gain.append((p0 / pf - 1) * 100 if dq > 0 else (pf / p0 - 1) * 100)
        vals.append(cash + q * C[e - 1]); days.append(d)
    v = pd.Series(vals, index=pd.DatetimeIndex(days)); yrs = (T[i1 - 1] - T[i0]).days / 365.25
    return v, dict(final=round(float(v.iloc[-1]), 1), dd=round(float((v / v.cummax() - 1).min() * 100), 1), changes_per_year=round(n / yrs, 1),
                   filled_pct=round(nf / max(n, 1) * 100, 1), mean_gain_per_change_pct=round(float(np.mean(gain)), 3), btc_end=round(q, 5), usd_end=round(cash, 1))
R = {}
for per, a, b in (('2022+', '2022-01-01', '2026-11-09'), ('2018-2021', '2018-01-01', '2022-01-01')):
    vb, base = core(a, b, 0, 0); R[per] = dict(baseline=base, test={}); print('R35', per, 'baseline', base, flush=True)
    for x in (.003, .005, .01, .02):
        for W in (1, 4, 12, 24):
            v, row = core(a, b, x, W)
            if per == '2022+': row['years_better'] = int(sum(1 for y in range(2022, 2027) if (v.index.year == y).sum() > 5 and v[v.index.year == y].iloc[-1] / v[v.index.year == y].iloc[0] > vb[vb.index.year == y].iloc[-1] / vb[vb.index.year == y].iloc[0]))
            R[per]['test'][f'x {x * 100:g}% W {W}h'] = row; print('  ', f'x {x * 100:g}% W {W}h', row, flush=True)
res['R35'] = R; A, B = R['2022+'], R['2018-2021']
res['R35_passed'] = {k: bool(A['test'][k]['final'] > A['baseline']['final'] and B['test'][k]['final'] > B['baseline']['final'] and A['test'][k]['years_better'] >= 3 and A['test'][k]['dd'] >= A['baseline']['dd'] - 2) for k in A['test']}
print('R35 passed', res['R35_passed']); json.dump(res, open('/home/claude/research/v26/r9q.json', 'w'), indent=1)
