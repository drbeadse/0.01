import sys, json, math, time, numpy as np, pandas as pd
APP = '/home/claude/research/pkg/v92/BTC_Bot_Live/app'; sys.path.insert(0, APP)
import pathmodel as P, harvest as HV, futuremap as FM, fwdplan as FP
from sklearn.neighbors import NearestNeighbors
t00 = time.time(); res = {}
def save(): json.dump(res, open('/home/claude/research/v26/r9y.json', 'w'), indent=1, default=str)
def dd(v): v = np.asarray(v); return round(float((v / np.maximum.accumulate(v) - 1).min() * 100), 1)
m = pd.read_pickle('/home/claude/research/out/m1.pkl'); m = m[m.index >= '2013-01-01']; h = P.hourly(m); del m
idx = h.index; O, H, L, C = (h[c].values.astype(np.float64) for c in ('open', 'high', 'low', 'close')); yr = idx.year.values; day = idx.floor('D')
# ---------------- R12e-live
cm = pd.read_csv(f'{APP}/../frozen/cm_btc.csv', parse_dates=['time']).set_index('time'); cm.index = cm.index.tz_localize('UTC')
F = P.features_rich(h, P.onchain_frame(cm)); X = F.values; okX = np.all(np.isfinite(X[:, :15]), 1)
TG = {'path0': P.path_label(O, H, L, .01, 24), 'path1': P.path_label(O, H, L, .02, 48), 'dir0': P.dir_label(O, C, 4), 'dir1': P.dir_label(O, C, 24)}
pred = {k: np.full(len(idx), np.nan) for k in TG}; base = {k: np.full(len(idx), np.nan) for k in TG}
for Y in range(2018, 2027):
    tr = okX & (idx < pd.Timestamp(f'{Y}-01-01', tz=idx.tz) - pd.Timedelta(hours=72)); te = okX & (yr == Y)
    for k, y in TG.items():
        mk_ = tr & np.isfinite(y) & (y >= 0); M2 = P.fit2(X[mk_], y[mk_]); pred[k][te] = P.predict2(M2, X[te]); base[k][te] = y[mk_].mean()
    print('year', Y, round(time.time() - t00), flush=True)
R = {'features': list(F.columns)}
for k, y in TG.items():
    mk_ = np.isfinite(pred[k]) & np.isfinite(y) & (y >= 0); df = pd.DataFrame(dict(d=day[mk_], bm=(pred[k][mk_] - y[mk_]) ** 2, bb=(base[k][mk_] - y[mk_]) ** 2, y=yr[mk_])); row = {}
    for per, a, b in (('2022+', 2022, 2026), ('2018-2021', 2018, 2021)):
        gq = df[(df.y >= a) & (df.y <= b)].groupby('d')[['bm', 'bb']].mean(); dq = gq.bb - gq.bm
        row[per] = dict(bss_pct=round(float(1 - gq.bm.mean() / gq.bb.mean()) * 100, 2), t=round(float(dq.mean() / dq.std() * math.sqrt(len(dq))), 2))
    R[k] = row
res['R12e_live'] = R; save(); print('R12e_live', json.dumps({k: v for k, v in R.items() if k != 'features'}), flush=True)
gate = (pred['dir0'] >= base['dir0'] + .02)
# ---------------- R18e
d = h.close.resample('1D').last().dropna(); vold = np.log(d).diff().rolling(30).std().shift(1).reindex(idx, method='ffill').values
def ladder(g, a, b):
    i0, i1 = np.searchsorted(idx, pd.Timestamp(a, tz='UTC')), np.searchsorted(idx, pd.Timestamp(b, tz='UTC')); Ld = HV.Ladder(cash=1000., fee=.003); vals, days = [], []
    for i in range(i0, i1):
        if vold[i] == vold[i]: Ld.step_bar(str(idx[i]), H[i], L[i], C[i], 1., float(vold[i]), bool(g[i]), 1., 2., 1.)
        if idx[i].hour == 23: vals.append(Ld.value(C[i])); days.append(idx[i])
    return pd.Series(vals, index=days), len(Ld.closed)
s0, n0 = ladder(np.ones(len(idx), bool), '2022-01-01', '2026-11-09'); s1, n1 = ladder(gate, '2022-01-01', '2026-11-09')
yb = sum(1 for y in range(2022, 2027) if s1[s1.index.year == y].iloc[-1] / s1[s1.index.year == y].iloc[0] > s0[s0.index.year == y].iloc[-1] / s0[s0.index.year == y].iloc[0])
i22 = idx >= pd.Timestamp('2022-01-01', tz='UTC')
R = dict(plain=dict(final=round(float(s0.iloc[-1]), 1), dd=dd(s0.values), closed=n0), gated=dict(final=round(float(s1.iloc[-1]), 1), dd=dd(s1.values), closed=n1, years_better=yb), share_hours_gate_open=round(float(gate[i22].mean()), 3))
R['passed'] = bool(R['gated']['final'] > R['plain']['final'] and yb >= 3 and R['gated']['dd'] >= R['plain']['dd'] - 2)
res['R18e'] = R; save(); print('R18e', json.dumps(R), flush=True)
# ---------------- R4b (R4's code on the same hourly index, the trade condition replaced by the gate)
lr = np.log(h.close).diff(); f = pd.DataFrame(index=idx)
f['v7'] = lr.rolling(168).std(); f['v1'] = lr.rolling(24).std(); f['m7'] = h.close / h.close.rolling(168).mean() - 1; f['m30'] = h.close / h.close.rolling(720).mean() - 1
mx = h.high.rolling(168).max(); mn = h.low.rolling(168).min(); f['pos'] = (h.close - mn) / (mx - mn)
f['hs'] = np.sin(2 * np.pi * idx.hour / 24); f['hc'] = np.cos(2 * np.pi * idx.hour / 24); f['ws'] = np.sin(2 * np.pi * idx.dayofweek / 7); f['wc'] = np.cos(2 * np.pi * idx.dayofweek / 7)
f = f.shift(1); n = len(h); ii = np.arange(n - 4)
SL = np.stack([L[ii + j] / O[ii] - 1 for j in range(4)], 1); SH = np.stack([H[ii + j] / O[ii] - 1 for j in range(4)], 1); SC = C[ii + 3] / O[ii] - 1; lowmin = SL.min(1); highmax = SH.max(1); c_ = .003
def plan_net(sl, sh, sc, a, b):
    k = sl.shape[0]; fill = sl <= (a - .0005)[:, None]; fi = np.where(fill.any(1), fill.argmax(1), -1); out = np.full(k, np.nan)
    for j in range(4):
        sel = fi == j
        if not sel.any(): continue
        later = sh[sel, j + 1:] if j < 3 else np.zeros((sel.sum(), 0)); bb = b[sel]; aa = a[sel]
        hit = (later >= (bb + .0005)[:, None]).any(1) if later.shape[1] else np.zeros(sel.sum(), bool)
        out[sel] = (1 + np.where(hit, bb, sc[sel])) / (1 + aa) * (1 - c_) ** 2 - 1
    return out
Fq = f.iloc[:n - 4]; ok4 = Fq.notna().all(1).values & (Fq.index >= '2016-01-01'); X4 = Fq.values
mu = np.nanmean(X4[ok4 & (Fq.index < '2022-01-01')], 0); sd = np.nanstd(X4[ok4 & (Fq.index < '2022-01-01')], 0); Z = (X4 - mu) / sd; trades = []
for Y in range(2022, 2027):
    pool = np.where(ok4 & (Fq.index < pd.Timestamp(f'{Y-1}-12-01', tz='UTC')))[0]
    test = np.where(ok4 & (Fq.index >= pd.Timestamp(f'{Y}-01-01', tz='UTC')) & (Fq.index < pd.Timestamp(f'{Y+1}-01-01', tz='UTC')) & gate[:n - 4])[0]
    if not len(test): continue
    _, J = NearestNeighbors(n_neighbors=200).fit(Z[pool]).kneighbors(Z[test]); J = pool[J]
    a = np.quantile(lowmin[J], .25, axis=1); b = np.maximum(np.median(highmax[J], axis=1), a + .0001); net = plan_net(SL[test], SH[test], SC[test], a, b)
    for i in np.where(~np.isnan(net))[0]: trades.append((Fq.index[test[i]], float(net[i])))
    print('R4b', Y, 'gate hours', len(test), 'filled', int((~np.isnan(net)).sum()), flush=True)
T = pd.DataFrame(trades, columns=['t', 'net']); by = T.groupby(T.t.dt.year).net.agg(['count', 'mean']); dm = T.groupby(T.t.dt.floor('D')).net.mean()
tt = float(T.net.mean() / T.net.std() * math.sqrt(len(T))); td = float(dm.mean() / dm.std() * math.sqrt(len(dm)))
R = dict(trades=len(T), mean_net_pct=round(float(T.net.mean() * 100), 3), t=round(tt, 2), t_daily_means=round(td, 2), win_pct=round(float((T.net > 0).mean() * 100), 1),
         years={int(k): dict(n=int(v['count']), mean_pct=round(v['mean'] * 100, 3)) for k, v in by.iterrows()})
R['passed'] = bool(T.net.mean() > 0 and tt >= 2.4 and sum(1 for v in R['years'].values() if v['mean_pct'] > 0) >= 3)
res['R4b'] = R; save(); print('R4b', json.dumps(R), flush=True)
# ---------------- R24 the map of the future: calibration
D = h.resample('1D').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last'}).dropna(); D = D[D.index < D.index[-1]]
R = FM.calibration(D, '2022-01-01', (7, 30), 400); a7, a30 = R['7'], R['30']
R['passed'] = bool(75 <= a7['inside_pct'] <= 85 and 72 <= a30['inside_pct'] <= 88 and all(6 <= a7[k] <= 14 for k in ('below_pct', 'above_pct')) and all(4 <= a30[k] <= 16 for k in ('below_pct', 'above_pct')))
res['R24'] = R; save(); print('R24', json.dumps(R), round(time.time() - t00), flush=True)
# ---------------- R25 levels by the type of day
sig = np.log(D.close).diff().rolling(30, min_periods=20).std().shift(1); zl = np.log(D.low / D.open) / sig; zh = np.log(D.high / D.open) / sig
te = D.index >= pd.Timestamp('2022-01-01', tz='UTC'); dw = D.index.dayofweek.values; call = FP.calibrate(D); R = {}
FED = set('2022-01-26 2022-03-16 2022-05-04 2022-06-15 2022-07-27 2022-09-21 2022-11-02 2022-12-14 2023-02-01 2023-03-22 2023-05-03 2023-06-14 2023-07-26 2023-09-20 2023-11-01 2023-12-13 2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18 2025-01-29 2025-03-19 2025-05-07 2025-06-18 2025-07-30 2025-09-17 2025-10-29 2025-12-10 2026-01-28 2026-03-18 2026-04-29 2026-06-17 2026-07-29 2026-09-16 2026-10-28'.split())
for g, dows in (('weekend', (5, 6)), ('weekday', (0, 1, 2, 3, 4))):
    cg = FP.calibrate(D, dow=dows); mk_ = te & np.isin(dw, dows) & np.isfinite(zl.values) & np.isfinite(zh.values); rows = []; eu = ec = 0.
    for p in FP.PROBS:
        u_lo = float((zl.values[mk_] <= -call['lo'][p]).mean() * 100); c_lo = float((zl.values[mk_] <= -cg['lo'][p]).mean() * 100)
        u_hi = float((zh.values[mk_] >= call['hi'][p]).mean() * 100); c_hi = float((zh.values[mk_] >= cg['hi'][p]).mean() * 100)
        eu += abs(u_lo - p * 100) + abs(u_hi - p * 100); ec += abs(c_lo - p * 100) + abs(c_hi - p * 100)
        rows.append(dict(declared=p * 100, one_low=round(u_lo, 1), sep_low=round(c_lo, 1), one_high=round(u_hi, 1), sep_high=round(c_hi, 1), k_one=round(call['lo'][p], 3), k_sep=round(cg['lo'][p], 3)))
    R[g] = dict(days=int(mk_.sum()), gap_one_pts=round(eu / 12, 2), gap_sep_pts=round(ec / 12, 2), rows=rows)
fm = te & np.isin(D.index.strftime('%Y-%m-%d'), list(FED)) & np.isfinite(zl.values)
R['fed_days'] = dict(days=int(fm.sum()), rows=[dict(declared=p * 100, low=round(float((zl.values[fm] <= -call['lo'][p]).mean() * 100), 1), high=round(float((zh.values[fm] >= call['hi'][p]).mean() * 100), 1)) for p in FP.PROBS])
R['passed'] = bool(R['weekend']['gap_sep_pts'] < R['weekend']['gap_one_pts'] and R['weekday']['gap_sep_pts'] < R['weekday']['gap_one_pts'] and (R['weekend']['gap_sep_pts'] + R['weekday']['gap_sep_pts']) / 2 <= 2.5)
res['R25'] = R; save(); print('R25', json.dumps(R), flush=True); print('done', round(time.time() - t00))
