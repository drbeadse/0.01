# R49: the cost at which small trends pay (PREREG_b part m). A report, not a pass test. Uses R38's engine unchanged.
import json, time, numpy as np, pandas as pd
src = open('/home/claude/research/v26/r9p.py').read(); src = src[:src.index("A = {}")].replace('@njit(cache=True)', '@njit')
g = {}; exec(src, g)
O, H, L, C, TS, NM, dayend, dayidx = (g[k] for k in ('O', 'H', 'L', 'C', 'TS', 'NM', 'dayend', 'dayidx')); t0 = time.time()
TFA = [('15m', 15), ('1h', 60), ('4h', 240), ('1d', 1440), ('1w', 10080), ('1mo', 43200), ('1y', 525600)]
A = {}
for nm, N in TFA:
    bh, bl, bs = g['bound_arrays'](nm, N); fh, fl, fs = g['free_arrays'](N)
    A[nm] = dict(bound=(bh, bl, bs, g['states'](bs, g['BAND'])), free=(fh, fl, fs, g['states'](fs, g['BAND'])))
HI = {'15m': '1d', '1h': '1d', '4h': '1w', '1d': '1mo', '1w': '1y'}
TF = ['15m', '1h', '4h', '1d', '1w']; METH = {'mom': 0, 'brk': 2, 'fade': 4, 'align': 6}; FEES = (.0025, .0015, .001, .0005, 0.)
PER = (('2018-2021', '2018-01-01', '2022-01-01'), ('2022+', '2022-01-01', '2026-11-09')); dummy = np.zeros(NM)
def ddv(v): return round(float((v / np.maximum.accumulate(v) - 1).min() * 100), 1)
res = dict(prereg='PREREG_b part m (R49), a report', bench={}, cases={})
for per, a, b in PER:
    i0, i1 = int(np.searchsorted(TS, pd.Timestamp(a, tz='UTC'))), int(np.searchsorted(TS, pd.Timestamp(b, tz='UTC')))
    di = dayidx[(dayidx >= pd.Timestamp(a, tz='UTC')) & (dayidx < pd.Timestamp(b, tz='UTC'))]
    dc = pd.Series(C[dayend], index=dayidx).reindex(di); p0 = O[i0]; hold = 1000 * dc / p0; basket = 500 + 500 * dc / p0; yrs = (TS[i1 - 1] - TS[i0]).days / 365.25
    res['bench'][per] = dict(hold=round(float(hold.iloc[-1]), 1), hold_dd=ddv(hold.values), basket_line=round(float(basket.iloc[-1]), 1))
    for mname, code in METH.items():
        for md in ('bound', 'free'):
            for nm in TF:
                lh, ll, sg, _ = A[nm][md]; sth = A[HI[nm]][md][3] if mname == 'align' else dummy
                for fee in FEES:
                    v, ntr, fees, u, q = g['sim'](O, H, L, C, i0, i1, code, lh, ll, sg, sth, dummy, g['BAND'], fee, g['SLIP'], g['EPS'], g['BORROW'], dayend)
                    v = pd.Series(v, index=di); row = dict(final=round(float(v.iloc[-1]), 1), dd=ddv(np.maximum(v.values, 1e-9)), trades_per_year=round(ntr / yrs, 1))
                    if per == '2022+':
                        row['years_above_line'] = int(sum(1 for y in range(2022, 2027) if (v.index.year == y).sum() > 5 and v[v.index.year == y].iloc[-1] / v[v.index.year == y].iloc[0] > basket[basket.index.year == y].iloc[-1] / basket[basket.index.year == y].iloc[0]))
                    res['cases'].setdefault(f'{mname}|{md}|{nm}', {}).setdefault(f'{fee * 100:g}%', {})[per] = row
    print('done', per, round(time.time() - t0, 1), 's', flush=True)
B1, B2 = res['bench']['2018-2021'], res['bench']['2022+']
def lvl1(c): x, y = c['2018-2021'], c['2022+']; return x['final'] > B1['hold'] and x['final'] > B1['basket_line'] and y['final'] > B2['hold'] and y['final'] > B2['basket_line'] and y['years_above_line'] >= 3 and y['dd'] >= B2['hold_dd']
for key, c in res['cases'].items():
    for f, r in c.items(): r['level1'] = bool(lvl1(r))
summ = {}
for key, c in res['cases'].items():
    mname, md, nm = key.split('|'); k_ = TF.index(nm); nb = [TF[j] for j in (k_ - 1, k_ + 1) if 0 <= j < len(TF)]
    top = None
    for fee in FEES:
        f = f'{fee * 100:g}%'
        if c[f]['level1']: top = f; break
    guard = [n2 for n2 in nb if top and res['cases'][f'{mname}|{md}|{n2}'][top]['level1']]
    summ[key] = dict(highest_fee_level1=top, neighbour_level1_at_that_fee=guard,
                     trades_per_year_2022=c['0.25%']['2022+']['trades_per_year'], final_2022_at={f: c[f]['2022+']['final'] for f in c}, final_2018_at={f: c[f]['2018-2021']['final'] for f in c})
res['summary'] = summ
print(json.dumps({k: (v['highest_fee_level1'], v['neighbour_level1_at_that_fee'], v['trades_per_year_2022']) for k, v in summ.items()}))
json.dump(res, open('r49.json', 'w'), indent=1); print('total', round(time.time() - t0, 1))
