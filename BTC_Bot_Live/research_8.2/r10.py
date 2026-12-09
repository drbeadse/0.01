# R10: can a learned model (gradient boosting) predict BTC direction? Walk-forward, refit every 1 January. Pre-registered in PREREG.md.
import json, numpy as np, pandas as pd
from scipy.stats import binomtest
from sklearn.ensemble import HistGradientBoostingClassifier
m = pd.read_pickle('/home/claude/research/out/m1.pkl')
d = m.resample('1D').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'volume': 'sum'}).dropna()
cm = pd.read_csv('/home/claude/research/pkg/v80/BTC_Bot_Live/frozen/cm_btc.csv', parse_dates=['time']).set_index('time'); cm.index = cm.index.tz_localize('UTC')
cm = cm.reindex(d.index).ffill()
c = d.close; lr = np.log(c).diff(); X = pd.DataFrame(index=d.index)
for k in (1, 2, 3, 5, 7, 14, 21, 30, 60, 90): X[f'r{k}'] = np.log(c / c.shift(k))
for k in (7, 14, 30, 60, 90): X[f'v{k}'] = lr.rolling(k).std()
X['vr'] = X.v7 / X.v30
for k in (20, 50, 200): X[f'ma{k}'] = c / c.rolling(k).mean() - 1
for k in (14, 30, 90):
    hi = d.high.rolling(k).max(); lo = d.low.rolling(k).min(); X[f'pos{k}'] = (c - lo) / (hi - lo)
X['rng'] = np.log(d.high / d.low); X['rng7'] = X.rng.rolling(7).mean(); X['body'] = np.log(c / d.open)
X['vol7'] = np.log(d.volume.rolling(7).mean() / d.volume.rolling(60).mean()); X['vol1'] = np.log(d.volume / d.volume.rolling(30).mean())
X['dow'] = d.index.dayofweek; X['dd'] = c / c.cummax() - 1
for col, nm in (('AdrActCnt', 'adr'), ('HashRate', 'hash'), ('TxCnt', 'tx'), ('FlowInExUSD', 'fin'), ('FlowOutExUSD', 'fout')):
    s = cm[col].astype(float); X[f'{nm}30'] = np.log(s.rolling(7).mean() / s.rolling(30).mean())
X['mvrv'] = cm.CapMVRVCur.astype(float); X['mvrv_ch'] = X.mvrv / X.mvrv.shift(30) - 1
X['netflow'] = (cm.FlowInExUSD.astype(float) - cm.FlowOutExUSD.astype(float)).rolling(7).sum() / cm.CapMrktCurUSD.astype(float)
X = X.replace([np.inf, -np.inf], np.nan)
Y = {'1d': (c.shift(-1) > c).astype(float).where(c.shift(-1).notna()), '7d': (c.shift(-7) > c).astype(float).where(c.shift(-7).notna())}
res = dict(features=list(X.columns), n_features=X.shape[1])
for name, y in Y.items():
    preds = []
    for yr in range(2016, 2027):
        tr = (X.index < pd.Timestamp(f'{yr}-01-01', tz='UTC') - pd.Timedelta(days=8)) & y.notna()
        te = (X.index.year == yr) & y.notna()
        if te.sum() == 0: continue
        mdl = HistGradientBoostingClassifier(max_iter=200, learning_rate=.05, max_leaf_nodes=15, l2_regularization=1., random_state=0)
        mdl.fit(X[tr], y[tr]); p = mdl.predict_proba(X[te])[:, 1]
        maj = float(y[tr].mean() >= .5); clim = float(y[tr].mean())
        preds.append(pd.DataFrame(dict(p=p, y=y[te].values, maj=maj, clim=clim), index=X.index[te]))
    P = pd.concat(preds); J = P[P.index >= '2022-01-01']
    if name == '7d': J = J.iloc[::7]
    hit = float(((J.p >= .5) == (J.y == 1)).mean()); base = float((J.maj == J.y).mean())
    k = int(((J.p >= .5) == (J.y == 1)).sum()); n = len(J)
    pv = float(binomtest(k, n, base, alternative='greater').pvalue)
    brier = float(((J.p - J.y) ** 2).mean()); bclim = float(((J.clim - J.y) ** 2).mean())
    # calibration by decile and a simple trading read: long when p>=.55, flat otherwise (spot, 0.6% round trip), vs hold
    yrs = {int(yy): round(float(((g.p >= .5) == (g.y == 1)).mean()) * 100, 1) for yy, g in J.groupby(J.index.year)}
    row = dict(n=n, hit_pct=round(hit * 100, 2), baseline_pct=round(base * 100, 2), p_value=round(pv, 4), brier=round(brier, 4), brier_climatology=round(bclim, 4), hit_by_year=yrs)
    row['passed'] = bool(hit - base >= .02 and pv < .01 and brier < bclim)
    pre = P[(P.index >= '2016-01-01') & (P.index < '2022-01-01')]; pre = pre.iloc[::7] if name == '7d' else pre
    row['secondary_2016_2021_hit_pct'] = round(float(((pre.p >= .5) == (pre.y == 1)).mean()) * 100, 2)
    res[name] = row
json.dump(res, open('r10.json', 'w'), indent=1); print(json.dumps({k: v for k, v in res.items() if k != 'features'}, indent=1))
