import sys, json, numpy as np, pandas as pd
APP = '/home/claude/research/pkg/v92/BTC_Bot_Live/app'; sys.path.insert(0, APP)
import pathmodel as P, futuremap as FM
m = pd.read_pickle('/home/claude/research/out/m1.pkl'); m = m[m.index >= '2013-01-01']; h = P.hourly(m); del m
D = h.resample('1D').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last'}).dropna(); D = D[D.index < D.index[-1]]
R = FM.calibration(D, '2022-01-01', (7, 30), 400, center=True); a7, a30 = R['7'], R['30']
R['gate'] = bool(75 <= a7['inside_pct'] <= 85 and 72 <= a30['inside_pct'] <= 88 and all(6 <= a7[k] <= 14 for k in ('below_pct', 'above_pct')) and all(4 <= a30[k] <= 16 for k in ('below_pct', 'above_pct')))
R['tail_gap_30'] = round(abs(a30['below_pct'] - a30['above_pct']), 1); R['passed'] = bool(R['gate'] and R['tail_gap_30'] < 5.0)
res = json.load(open('/home/claude/research/v26/r9y.json')); res['R24b'] = R; json.dump(res, open('/home/claude/research/v26/r9y.json', 'w'), indent=1, default=str); print(json.dumps(R))
