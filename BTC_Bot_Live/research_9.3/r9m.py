# R40: the weekly momentum beside V7 (PREREG_b part k).
import json, numpy as np, pandas as pd
src = open('/home/claude/research/v26/r9p.py').read(); src = src[:src.index("A = {}")].replace('@njit(cache=True)', '@njit')
g = {}; exec(src, g)
O, H, L, C, TS, NM, dayend, dayidx = (g[k] for k in ('O', 'H', 'L', 'C', 'TS', 'NM', 'dayend', 'dayidx'))
band = json.load(open('/home/claude/research/v26/r9o.json'))['median_abs_return_pct']['1w'] / 100
bh, bl, bs = g['bound_arrays']('1w', 10080); dummy = np.zeros(NM)
D7 = pd.read_pickle('/home/claude/research/v21/v7days.pkl'); tg = (D7.target.astype(float).ffill().fillna(0) / 100)
tg.index = pd.DatetimeIndex(tg.index).tz_localize('UTC') if tg.index.tz is None else tg.index
day0 = TS.floor('D'); first = np.r_[True, day0[1:] != day0[:-1]]; starts = np.flatnonzero(first)
def v7(i0, i1):                                                    # the R35 baseline: market at the day's first minute, 0.25% + 0.05%
    cash, q, prev = 1000., 0., None; vals, days = [], []; st = starts[(starts >= i0) & (starts < i1)]
    for j, s0 in enumerate(st):
        d = day0[s0]; tx = tg.get(d, np.nan); e = st[j + 1] if j + 1 < len(st) else i1
        if tx == tx and (prev is None or abs(tx - prev) > 1e-9):
            p0 = O[s0]; E = cash + q * p0; dq = tx * E / p0 - q; prev = tx; pf = p0 * (1.0005 if dq > 0 else .9995)
            if dq > 0: dq = min(dq, cash / (pf * 1.0025))
            cash -= dq * pf + abs(dq * pf) * .0025; q += dq
        vals.append(cash + q * C[e - 1]); days.append(d)
    return pd.Series(vals, index=pd.DatetimeIndex(days))
def ddv(v): v = np.asarray(v); return round(float((v / np.maximum.accumulate(v) - 1).min() * 100), 1)
res = dict(prereg='PREREG_b part k (R40)', band_pct=round(band * 100, 3), periods={})
for per, a, b in (('2018-2021', '2018-01-01', '2022-01-01'), ('2022+', '2022-01-01', '2026-11-09')):
    i0, i1 = int(np.searchsorted(TS, pd.Timestamp(a, tz='UTC'))), int(np.searchsorted(TS, pd.Timestamp(b, tz='UTC')))
    di = dayidx[(dayidx >= pd.Timestamp(a, tz='UTC')) & (dayidx < pd.Timestamp(b, tz='UTC'))]
    vm, *_ = g['sim'](O, H, L, C, i0, i1, 0, dummy, dummy, bs, dummy, dummy, band, g['FEE'], g['SLIP'], g['EPS'], g['BORROW'], dayend)
    vm = pd.Series(vm, index=di); vv = v7(i0, i1); vv.index = vv.index.floor('D'); vv = vv.reindex(di).ffill()
    rv = vv.pct_change().fillna(vv.iloc[0] / 1000 - 1); rm = vm.pct_change().fillna(vm.iloc[0] / 1000 - 1)
    row = dict(v7=dict(final=round(float(vv.iloc[-1]), 1), dd=ddv(vv.values)), mom_w=dict(final=round(float(vm.iloc[-1]), 1), dd=ddv(vm.values)),
               corr_daily=round(float(np.corrcoef(rv, rm)[0, 1]), 3), mix={})
    for f in (.1, .2, .3):
        a_, b_ = 1000 * (1 - f), 1000 * f; out = []
        for k, d in enumerate(di):
            a_ *= 1 + rv.iloc[k]; b_ *= 1 + rm.iloc[k]
            if d.day == 1 and k > 0:
                E = a_ + b_; mv = abs(b_ - f * E); E -= mv * .003; a_, b_ = (1 - f) * E, f * E
            out.append(a_ + b_)
        s = pd.Series(out, index=di); r = dict(final=round(float(s.iloc[-1]), 1), dd=ddv(s.values))
        if per == '2022+': r['years_better'] = int(sum(1 for y in range(2022, 2027) if (s.index.year == y).sum() > 5 and s[s.index.year == y].iloc[-1] / s[s.index.year == y].iloc[0] > vv[vv.index.year == y].iloc[-1] / vv[vv.index.year == y].iloc[0]))
        row['mix'][f'{int(f * 100)}%'] = r
    res['periods'][per] = row; print(per, json.dumps(row), flush=True)
A, B = res['periods']['2018-2021'], res['periods']['2022+']
res['R40_passed'] = {k: bool(A['mix'][k]['final'] > A['v7']['final'] and B['mix'][k]['final'] > B['v7']['final'] and B['mix'][k]['years_better'] >= 3 and A['mix'][k]['dd'] >= A['v7']['dd'] - 2 and B['mix'][k]['dd'] >= B['v7']['dd'] - 2) for k in A['mix']}
print('R40', res['R40_passed']); json.dump(res, open('r9m.json', 'w'), indent=1)
