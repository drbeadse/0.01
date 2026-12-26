import sys, json, math, numpy as np, pandas as pd
APP = '/home/claude/research/pkg/v92/BTC_Bot_Live/app'; sys.path.insert(0, APP)
import pathmodel as P, harvest as HV
m = pd.read_pickle('/home/claude/research/out/m1.pkl'); m = m[m.index >= '2013-01-01']; h = P.hourly(m); del m
idx = h.index; H, L, C = (h[c].values.astype(np.float64) for c in ('high', 'low', 'close'))
d = h.close.resample('1D').last().dropna(); vold = np.log(d).diff().rolling(30).std().shift(1).reindex(idx, method='ffill').values
def run(a, b):
    i0, i1 = np.searchsorted(idx, pd.Timestamp(a, tz='UTC')), np.searchsorted(idx, pd.Timestamp(b, tz='UTC')); Ld = HV.Ladder(cash=1000., fee=.003); vals, days = [], []; S = 1e6     # prices scaled so that lot sizes stay sensible
    for i in range(i0, i1):
        if vold[i] == vold[i]: Ld.step_bar(str(idx[i]), S / L[i], S / H[i], S / C[i], 1e12, float(vold[i]), True, 1., 2., 1.)   # volume large: the ladder's volume cap is in units of the price and must not bind (it never binds in the dollar runs)
        if idx[i].hour == 23: vals.append(Ld.value(S / C[i])); days.append(idx[i])
    s = pd.Series(vals, index=days); pn = np.array([c_['pnl'] for c_ in Ld.closed]) if Ld.closed else np.array([])
    yrs = {int(y): round(float(g.iloc[-1] / g.iloc[0] - 1) * 100, 1) for y, g in s.groupby(s.index.year)}
    p0, p1 = C[i0], C[i1 - 1]
    return dict(final_btc_units=round(float(s.iloc[-1]), 1), dd=round(float((s / s.cummax() - 1).min() * 100), 1), closed=int(len(pn)), open=len(Ld.lots),
                mean_closed_pct=round(float(pn.mean() * 100), 3) if len(pn) else None, t_closed=round(float(pn.mean() / pn.std() * math.sqrt(len(pn))), 2) if len(pn) > 1 else None,
                years_pct=yrs, usd_vs_holding_pct=round(float(s.iloc[-1] / 1000 - 1) * 100, 1), price_change_pct=round(float(p1 / p0 - 1) * 100, 1))
R = {'2022+': run('2022-01-01', '2026-11-09'), '2018-2021': run('2018-01-01', '2022-01-01')}; A = R['2022+']
R['passed'] = bool(A['mean_closed_pct'] and A['mean_closed_pct'] > 0 and (A['t_closed'] or 0) >= 2.4 and A['final_btc_units'] > 1000 and sum(1 for v in A['years_pct'].values() if v > 0) >= 3)
res = json.load(open('/home/claude/research/v26/r9y.json')); res['R28'] = R; json.dump(res, open('/home/claude/research/v26/r9y.json', 'w'), indent=1, default=str); print(json.dumps(R))
