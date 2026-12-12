import sys, json, numpy as np, pandas as pd
APP = '/home/claude/research/pkg/v92/BTC_Bot_Live/app'; sys.path.insert(0, APP)
import pathmodel as P, fwdplan as FP
m = pd.read_pickle('/home/claude/research/out/m1.pkl'); m = m[m.index >= '2013-01-01']; h = P.hourly(m); del m
D = h.resample('1D').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last'}).dropna(); D = D[D.index < D.index[-1]]
sig = np.log(D.close).diff().rolling(30, min_periods=20).std().shift(1); zl = (np.log(D.low / D.open) / sig).values; zh = (np.log(D.high / D.open) / sig).values
dw = D.index.dayofweek.values; call = FP.calibrate(D); R = {}
klo, khi = FP.rolling_k(D, 730)                                   # for each day and each chance: the multiplier from the 730 days before, same type of day
for per, a, b in (('2022+', '2022-01-01', '2100-01-01'), ('2018-2021', '2018-01-01', '2022-01-01')):
    te = (D.index >= pd.Timestamp(a, tz='UTC')) & (D.index < pd.Timestamp(b, tz='UTC')); R[per] = {}
    for g, dows in (('weekend', (5, 6)), ('weekday', (0, 1, 2, 3, 4))):
        mk_ = te & np.isin(dw, dows) & np.isfinite(zl) & np.isfinite(zh) & np.isfinite(klo[:, 0]); rows = []; eu = ec = 0.
        for j, p in enumerate(FP.PROBS):
            u_lo = float((zl[mk_] <= -call['lo'][p]).mean() * 100); c_lo = float((zl[mk_] <= -klo[mk_, j]).mean() * 100)
            u_hi = float((zh[mk_] >= call['hi'][p]).mean() * 100); c_hi = float((zh[mk_] >= khi[mk_, j]).mean() * 100)
            eu += abs(u_lo - p * 100) + abs(u_hi - p * 100); ec += abs(c_lo - p * 100) + abs(c_hi - p * 100)
            rows.append(dict(declared=p * 100, one_low=round(u_lo, 1), roll_low=round(c_lo, 1), one_high=round(u_hi, 1), roll_high=round(c_hi, 1)))
        R[per][g] = dict(days=int(mk_.sum()), gap_one_pts=round(eu / 12, 2), gap_roll_pts=round(ec / 12, 2), rows=rows)
    x = R[per]; x['ok'] = bool(x['weekend']['gap_roll_pts'] < x['weekend']['gap_one_pts'] and x['weekday']['gap_roll_pts'] < x['weekday']['gap_one_pts'] and (x['weekend']['gap_roll_pts'] + x['weekday']['gap_roll_pts']) / 2 <= 2.5)
R['passed'] = bool(R['2022+']['ok'] and R['2018-2021']['ok'])
res = json.load(open('/home/claude/research/v26/r9y.json')); res['R25b'] = R; json.dump(res, open('/home/claude/research/v26/r9y.json', 'w'), indent=1, default=str)
print(json.dumps({p: {g: {k: v for k, v in R[p][g].items() if k != 'rows'} for g in ('weekend', 'weekday')} | {'ok': R[p]['ok']} for p in ('2022+', '2018-2021')}), R['passed'])
for p in ('2022+',):
    for g in ('weekend', 'weekday'): print(g, R[p][g]['rows'])
