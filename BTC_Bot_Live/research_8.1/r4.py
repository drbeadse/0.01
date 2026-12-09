# R4 (14ז): hourly plans from the 200 most similar past hours. Pre-registered in PREREG.md. Pool for year Y = 2016-01-01 .. (Y-1)-12-01 (no look-ahead, >= 30 days gap).
import json, numpy as np, pandas as pd
from sklearn.neighbors import NearestNeighbors
m = pd.read_pickle('/home/claude/research/out/m1.pkl'); m = m[m.index >= '2015-10-01']
h = m.resample('1h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last'}).dropna()
lr = np.log(h.close).diff()
f = pd.DataFrame(index=h.index)
f['v7'] = lr.rolling(168).std(); f['v1'] = lr.rolling(24).std()
f['m7'] = h.close / h.close.rolling(168).mean() - 1; f['m30'] = h.close / h.close.rolling(720).mean() - 1
mx = h.high.rolling(168).max(); mn = h.low.rolling(168).min(); f['pos'] = (h.close - mn) / (mx - mn)
f['hs'] = np.sin(2 * np.pi * h.index.hour / 24); f['hc'] = np.cos(2 * np.pi * h.index.hour / 24)
f['ws'] = np.sin(2 * np.pi * h.index.dayofweek / 7); f['wc'] = np.cos(2 * np.pi * h.index.dayofweek / 7)
f = f.shift(1)            # known at the open of the hour
O = h.open.values; H = h.high.values; L = h.low.values; C = h.close.values; n = len(h)
# the next 4 one-hour sub-bars, relative to the window open
idx = np.arange(n - 4)
SL = np.stack([L[idx + j] / O[idx] - 1 for j in range(4)], 1); SH = np.stack([H[idx + j] / O[idx] - 1 for j in range(4)], 1); SC = C[idx + 3] / O[idx] - 1
lowmin = SL.min(1); highmax = SH.max(1)
c = .003
def plan_net(sl, sh, sc, a, b):
    # buy at a (<0, relative to open), target b; fill in the first sub-bar with low <= a*(1+.0005 margin); target only in a later sub-bar
    k = sl.shape[0]; fill = sl <= (a - .0005)[:, None] if np.ndim(a) else sl <= a - .0005
    fi = np.where(fill.any(1), fill.argmax(1), -1)
    out = np.full(k, np.nan)
    for j in range(4):
        sel = fi == j
        if not sel.any(): continue
        later = sh[sel, j + 1:] if j < 3 else np.zeros((sel.sum(), 0))
        bb = b[sel] if np.ndim(b) else b; aa = a[sel] if np.ndim(a) else a
        hit = (later >= (bb + .0005)[:, None] if np.ndim(bb) else later >= bb + .0005).any(1) if later.shape[1] else np.zeros(sel.sum(), bool)
        exitp = np.where(hit, bb, sc[sel])
        out[sel] = (1 + exitp) / (1 + aa) * (1 - c) ** 2 - 1
    return out
F = f.iloc[:n - 4]; ok = F.notna().all(1).values & (F.index >= '2016-01-01')
X = F.values; mu = np.nanmean(X[ok & (F.index < '2022-01-01')], 0); sd = np.nanstd(X[ok & (F.index < '2022-01-01')], 0); Z = (X - mu) / sd
trades = []
for Y in range(2022, 2027):
    pool = np.where(ok & (F.index < pd.Timestamp(f'{Y-1}-12-01', tz='UTC')))[0]
    test = np.where(ok & (F.index >= pd.Timestamp(f'{Y}-01-01', tz='UTC')) & (F.index < pd.Timestamp(f'{Y+1}-01-01', tz='UTC')))[0]
    nn = NearestNeighbors(n_neighbors=200).fit(Z[pool]); _, J = nn.kneighbors(Z[test]); J = pool[J]
    a = np.quantile(lowmin[J], .25, axis=1); b = np.median(highmax[J], axis=1)
    b = np.maximum(b, a + .0001)
    # the analogs' own expected net for this plan
    exp = np.array([np.nanmean(np.nan_to_num(plan_net(SL[j], SH[j], SC[j], a[i], b[i]), nan=0.)) for i, j in enumerate(J)])
    pfill = np.array([np.mean(lowmin[j] <= a[i] - .0005) for i, j in enumerate(J)])
    go = exp > 0
    net = plan_net(SL[test], SH[test], SC[test], a, b)
    for i in np.where(go & ~np.isnan(net))[0]: trades.append((F.index[test[i]], float(net[i]), float(exp[i]), float(pfill[i])))
    print(Y, 'hours', len(test), 'go', int(go.sum()), 'filled', int((go & ~np.isnan(net)).sum()), flush=True)
T = pd.DataFrame(trades, columns=['t', 'net', 'exp', 'pfill'])
by = T.groupby(T.t.dt.year).net.agg(['count', 'mean', 'sum']).round(5)
tt = float(T.net.mean() / T.net.std() * np.sqrt(len(T))) if len(T) > 1 else None
res = dict(trades=len(T), mean_net_pct=round(float(T.net.mean() * 100), 3) if len(T) else None, t=round(tt, 2) if tt else None, win_pct=round(float((T.net > 0).mean() * 100), 1) if len(T) else None,
           mean_expected_pct=round(float(T.exp.mean() * 100), 3) if len(T) else None, years={int(k): dict(n=int(v['count']), mean_pct=round(v['mean'] * 100, 3)) for k, v in by.iterrows()})
res['passed'] = bool(len(T) and T.net.mean() > 0 and (tt or 0) >= 2.4 and sum(1 for v in res['years'].values() if v['mean_pct'] > 0) >= 3)
json.dump(res, open('r4.json', 'w'), indent=1); print(json.dumps(res, indent=1))
