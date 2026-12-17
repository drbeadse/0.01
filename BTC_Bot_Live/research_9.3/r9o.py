# R39: momentum and vote with a dead band scaled to each window (PREREG_b part j). Reuses the R38 engine unchanged.
import json, time, numpy as np, pandas as pd
src = open('/home/claude/research/v26/r9p.py').read(); src = src[:src.index("A = {}")].replace('@njit(cache=True)', '@njit')
g = {}; exec(src, g); t0 = time.time()
TF, NM, O, H, L, C, TS, dayend, dayidx, sim, states = (g[k] for k in ('TF', 'NM', 'O', 'H', 'L', 'C', 'TS', 'dayend', 'dayidx', 'sim', 'states'))
# medians of |return over T| before 2018 only
m1 = pd.Series(C, index=TS); pre = m1[(m1.index >= '2016-12-01') & (m1.index < '2018-01-01')]
d1 = pd.read_pickle('/home/claude/research/out/b_1d.pkl').close; d1 = d1[(d1.index >= '2013-01-01') & (d1.index < '2018-01-01')]
MED = {}
for nm, N in TF:
    if N < 1440: MED[nm] = float((pre / pre.shift(N) - 1).abs().median())
    else: dn = N // 1440; MED[nm] = float((d1 / d1.shift(dn) - 1).abs().median())
print('median |return| before 2018:', {k: round(v * 100, 3) for k, v in MED.items()}, flush=True)
ARR = {}
for nm, N in TF:
    bh, bl, bs = g['bound_arrays'](nm, N); fh, fl, fs = g['free_arrays'](N); ARR[nm] = dict(bound=bs, free=fs)
V7 = {'2018-2021': 6601.6, '2022+': 3287.8}; KS = (.25, .5, 1.)
PER = (('2018-2021', '2018-01-01', '2022-01-01'), ('2022+', '2022-01-01', '2026-11-09'))
def ddv(v): return round(float((v / np.maximum.accumulate(v) - 1).min() * 100), 1)
res = dict(prereg='PREREG_b part j', median_abs_return_pct={k: round(v * 100, 3) for k, v in MED.items()}, bench={}, cases={}); dummy = np.zeros(NM)
VOTE = {(md, k): np.mean([states(ARR[nm][md], k * MED[nm]) for nm, _ in TF], axis=0) for md in ('bound', 'free') for k in KS}
for per, a, b in PER:
    i0, i1 = int(np.searchsorted(TS, pd.Timestamp(a, tz='UTC'))), int(np.searchsorted(TS, pd.Timestamp(b, tz='UTC')))
    di = dayidx[(dayidx >= pd.Timestamp(a, tz='UTC')) & (dayidx < pd.Timestamp(b, tz='UTC'))]
    dc = pd.Series(C[dayend], index=dayidx).reindex(di); p0 = O[i0]; hold = 1000 * dc / p0; basket = 500 + 500 * dc / p0; yrs = (TS[i1 - 1] - TS[i0]).days / 365.25
    res['bench'][per] = dict(hold=round(float(hold.iloc[-1]), 1), hold_dd=ddv(hold.values), basket_line=round(float(basket.iloc[-1]), 1), v7_core=V7[per])
    for k in KS:
        for md in ('bound', 'free'):
            jobs = [(mn, cd, nm) for mn, cd in (('mom', 0), ('mom_ls', 1)) for nm in ('1d', '1w', '1mo', '1y')] + [('vote', 7, 'all')]
            for mn, cd, nm in jobs:
                sg = ARR[nm][md] if nm != 'all' else dummy; band = k * MED[nm] if nm != 'all' else 0.; tg = VOTE[(md, k)] if mn == 'vote' else dummy
                v, ntr, fees, u, q = sim(O, H, L, C, i0, i1, cd, dummy, dummy, sg, dummy, tg, band, g['FEE'], g['SLIP'], g['EPS'], g['BORROW'], dayend)
                v = pd.Series(v, index=di); key = f'{mn}|{md}|{nm}|k{k:g}'
                row = dict(final=round(float(v.iloc[-1]), 1), dd=ddv(np.maximum(v.values, 1e-9)), trades_per_year=round(ntr / yrs, 1),
                           fees_pct_per_year=round(float(fees / yrs / v.mean() * 100), 2) if v.mean() > 0 else None,
                           above_line_pct_days=round(float((v > basket).mean() * 100), 1), btc_vs_basket=round(float(q / (500 / p0)), 3), usd_vs_basket=round(float(u / 500), 3))
                if per == '2022+':
                    row['years_above_line'] = int(sum(1 for y in range(2022, 2027) if (v.index.year == y).sum() > 5 and v[v.index.year == y].iloc[0] > 0 and v[v.index.year == y].iloc[-1] / v[v.index.year == y].iloc[0] > basket[basket.index.year == y].iloc[-1] / basket[basket.index.year == y].iloc[0]))
                res['cases'].setdefault(key, {})[per] = row
    print('done', per, round(time.time() - t0, 1), 's', flush=True)
B1, B2 = res['bench']['2018-2021'], res['bench']['2022+']
def lvl1(c): x, y = c['2018-2021'], c['2022+']; return x['final'] > B1['hold'] and x['final'] > B1['basket_line'] and y['final'] > B2['hold'] and y['final'] > B2['basket_line'] and y['years_above_line'] >= 3 and y['dd'] >= B2['hold_dd']
for key, c in res['cases'].items(): c['level1'] = bool(lvl1(c)); c['level2'] = bool(c['level1'] and c['2018-2021']['final'] > B1['v7_core'] and c['2022+']['final'] > B2['v7_core'])
TFO = ['1d', '1w', '1mo', '1y']
for key, c in res['cases'].items():
    mn, md, nm, kk = key.split('|'); k = float(kk[1:]); j = KS.index(k); nb = []
    for k2 in [KS[x] for x in (j - 1, j + 1) if 0 <= x < len(KS)]: nb.append(f'{mn}|{md}|{nm}|k{k2:g}')
    if nm != 'all':
        t = TFO.index(nm); nb += [f'{mn}|{md}|{TFO[x]}|{kk}' for x in (t - 1, t + 1) if 0 <= x < len(TFO)]
    c['neighbour_level1'] = [n for n in nb if res['cases'].get(n, {}).get('level1')]; c['counts'] = bool(c['level1'] and c['neighbour_level1'])
res['summary'] = dict(cases=len(res['cases']), level1=[k for k, c in res['cases'].items() if c['level1']], level2=[k for k, c in res['cases'].items() if c['level2']], counted=[k for k, c in res['cases'].items() if c['counts']])
json.dump(res, open('/home/claude/research/v26/r9o.json', 'w'), indent=1)
print(json.dumps(res['summary'])); 
for key, c in res['cases'].items():
    a, b = c['2018-2021'], c['2022+']; print(f"{key:24s} {a['final']:>8.0f} {b['final']:>7.0f} t{b['trades_per_year']:>6.1f} f{b['fees_pct_per_year']} dd{b['dd']} y{b['years_above_line']} L1 {c['level1']} L2 {c['level2']}")
