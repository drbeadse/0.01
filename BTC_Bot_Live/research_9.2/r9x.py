import sys, json, math, time, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/research/v24'); sys.path.insert(0, '/home/claude/research/pkg/v91/BTC_Bot_Live/app')
import pathlib9 as P, harvest as HV
t00 = time.time(); res = {}
m = pd.read_pickle('/home/claude/research/out/m1.pkl'); m = m[m.index >= '2013-01-01']; h = P.hourly(m); del m
idx = h.index; O, H, L, C = (h[c].values.astype(np.float64) for c in ('open', 'high', 'low', 'close')); yr = idx.year.values
def save(): json.dump(res, open('/home/claude/research/v26/r9x.json', 'w'), indent=1, default=str)
def dd(v): v = np.asarray(v); return round(float((v / np.maximum.accumulate(v) - 1).min() * 100), 1)
# ---------------- R22 band rebalancing
D7 = pd.read_pickle('/home/claude/research/v21/v7days.pkl'); tg = (D7.target.astype(float).ffill().fillna(0) / 100); tg.index = tg.index.tz_localize('UTC') if tg.index.tz is None else tg.index
tgh = tg.reindex(idx.floor('D')).values
def core(band, a, b):
    i0, i1 = np.searchsorted(idx, pd.Timestamp(a, tz='UTC')), np.searchsorted(idx, pd.Timestamp(b, tz='UTC')); cash, q, prev, vals, days, ntr = 1000., 0., None, [], [], 0
    for i in range(i0, i1):
        x = tgh[i]
        if x != x: continue
        p = O[i]; E = cash + q * p
        if prev is None or abs(x - prev) > 1e-9 or (band is not None and abs(q * p / E - x) > band):
            dq = x * E / p - q; cash -= dq * p + abs(dq * p) * .003; q += dq; prev = x; ntr += 1
        if idx[i].hour == 23: vals.append(cash + q * C[i]); days.append(idx[i])
    return pd.Series(vals, index=days), ntr
R = {}
for per, a, b in (('2022+', '2022-01-01', '2026-11-09'), ('2016-2021', '2016-01-01', '2022-01-01')):
    base, nb = core(None, a, b); R[per] = dict(base=dict(final=round(float(base.iloc[-1]), 1), dd=dd(base.values), trades=nb))
    for band in (.025, .05, .10):
        s, n = core(band, a, b); yb = sum(1 for y in range(2022, 2027) if (s.index.year == y).sum() > 5 and s[s.index.year == y].iloc[-1] / s[s.index.year == y].iloc[0] > base[base.index.year == y].iloc[-1] / base[base.index.year == y].iloc[0])
        R[per][f'band {band*100:g}%'] = dict(final=round(float(s.iloc[-1]), 1), dd=dd(s.values), trades=n, years_better=yb)
for band in ('band 2.5%', 'band 5%', 'band 10%'):
    A, B = R['2022+'], R['2016-2021']
    R[band + ' passed'] = bool(A[band]['final'] > A['base']['final'] and A[band]['years_better'] >= 3 and B[band]['final'] > B['base']['final'] and A[band]['dd'] >= A['base']['dd'] - 1)
res['R22'] = R; save(); print('R22', json.dumps(R), flush=True)
# ---------------- R19 volatility-timed ladder
lr = np.log(h.close).diff(); rv = lambda k: (lr ** 2).rolling(k).mean() * 24
volh = np.sqrt(.4 * rv(24) + .4 * rv(168) + .2 * rv(720)).shift(1).values
d = h.close.resample('1D').last().dropna(); vold = np.log(d).diff().rolling(30).std().shift(1).reindex(idx, method='ffill').values
def ladder(vol, a, b):
    i0, i1 = np.searchsorted(idx, pd.Timestamp(a, tz='UTC')), np.searchsorted(idx, pd.Timestamp(b, tz='UTC')); Ld = HV.Ladder(cash=1000., fee=.003); vals, days = [], []
    for i in range(i0, i1):
        if vol[i] == vol[i]: Ld.step_bar(str(idx[i]), H[i], L[i], C[i], 1., float(vol[i]), True, 1., 2., 1.)
        if idx[i].hour == 23: vals.append(Ld.value(C[i])); days.append(idx[i])
    return pd.Series(vals, index=days), len(Ld.closed)
R = {}
for per, a, b in (('2022+', '2022-01-01', '2026-11-09'), ('2018-2021', '2018-01-01', '2022-01-01')):
    s0, n0 = ladder(vold, a, b); s1, n1 = ladder(volh, a, b)
    yb = sum(1 for y in range(2022, 2027) if (s1.index.year == y).sum() > 5 and s1[s1.index.year == y].iloc[-1] / s1[s1.index.year == y].iloc[0] > s0[s0.index.year == y].iloc[-1] / s0[s0.index.year == y].iloc[0])
    R[per] = dict(base=dict(final=round(float(s0.iloc[-1]), 1), dd=dd(s0.values), closed=n0), timed=dict(final=round(float(s1.iloc[-1]), 1), dd=dd(s1.values), closed=n1, years_better=yb))
A, B = R['2022+'], R['2018-2021']
R['passed'] = bool(A['timed']['final'] > A['base']['final'] and A['timed']['years_better'] >= 3 and B['timed']['final'] > B['base']['final'] and A['timed']['dd'] >= A['base']['dd'] - 2)
res['R19'] = R; save(); print('R19', json.dumps(R), flush=True)
# ---------------- R6b half-size short
src = open('/home/claude/research/v22/r6r7.py').read().split("zero = pd.Series")[0]; g = {}; exec(src, g)
zero = pd.Series(0., index=g['tgt'].index); half = g['sfrac'] * .5; R = {}
for per, st, en in (('2022+', '2022-01-01', None), ('2016-2021', '2016-01-01', '2021-12-31')):
    base, _ = g['run'](g['tgt'], zero, st, en); new, trips = g['run'](g['tgt'], half, st, en); row = dict(base=g['stats'](base), half_short=g['stats'](new), trips=len(trips))
    if trips:
        best = max(trips, key=lambda t: t['pnl']); rob, _ = g['run'](g['tgt'], half, st, en, drop_trip=(best['entry'], best['exit'])); row['without_best_trip'] = g['stats'](rob)
    row['ok'] = bool(row['half_short']['final'] > row['base']['final'] and row['half_short']['max_dd'] >= row['base']['max_dd'] - 2)
    R[per] = row
R['passed'] = bool(R['2022+']['ok'] and R['2016-2021']['ok'] and R['2022+'].get('without_best_trip', R['2022+']['base'])['final'] >= R['2022+']['base']['final'])
res['R6b'] = R; save(); print('R6b', json.dumps(R), flush=True)
# ---------------- R23 event study
FED = '2022-01-26 2022-03-16 2022-05-04 2022-06-15 2022-07-27 2022-09-21 2022-11-02 2022-12-14 2023-02-01 2023-03-22 2023-05-03 2023-06-14 2023-07-26 2023-09-20 2023-11-01 2023-12-13 2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18 2025-01-29 2025-03-19 2025-05-07 2025-06-18 2025-07-30 2025-09-17 2025-10-29 2025-12-10 2026-01-28 2026-03-18 2026-04-29 2026-06-17 2026-07-29 2026-09-16 2026-10-28'.split()
x = lr.abs()[idx >= pd.Timestamp('2022-01-01', tz='UTC')]; ix = x.index; hr = ix.hour; dow = ix.dayofweek; dstr = ix.strftime('%Y-%m-%d')
lastfri = pd.Series(ix.to_series().dt.strftime('%Y-%m-%d').values, index=ix)[(dow == 4)].groupby(ix[dow == 4].strftime('%Y-%m')).max().values
ev = {'funding_hour': np.isin(hr, (0, 8, 16)), 'expiry_day': np.isin(dstr, lastfri), 'weekend': dow >= 5, 'month_edge': (ix.day == 1) | (ix.is_month_end), 'us_open': (dow < 5) & np.isin(hr, (13, 14)),
      'fed_decision': np.isin(dstr, FED) & np.isin(hr, (18, 19))}
R = {}
for k, mk in ev.items():
    a_, b_ = x[mk].dropna(), x[~mk].dropna(); t = float((a_.mean() - b_.mean()) / math.sqrt(a_.var() / len(a_) + b_.var() / len(b_)))
    R[k] = dict(hours=int(len(a_)), mean_abs_pct=round(float(a_.mean() * 100), 3), others_pct=round(float(b_.mean() * 100), 3), ratio=round(float(a_.mean() / b_.mean()), 2), t=round(t, 1))
res['R23'] = R; save(); print('R23', json.dumps(R), flush=True)
# ---------------- R12e richer model, and R11b whitelist planner
F = P.features(h); c = h.close
F['r336'] = np.log(c / c.shift(336)).shift(1); F['r720'] = np.log(c / c.shift(720)).shift(1)
F['pk24'] = np.sqrt((np.log(h.high / h.low) ** 2).rolling(24).mean() / (4 * math.log(2))).shift(1); F['vov'] = (F.v24.rolling(168).std() / F.v24.rolling(168).mean())
F['volz'] = ((h.volume - h.volume.rolling(168).mean()) / h.volume.rolling(168).std()).shift(1)
mx = h.high.rolling(720).max(); mn = h.low.rolling(720).min(); F['pos720'] = ((c - mn) / (mx - mn)).shift(1); F['hi30'] = (c / mx - 1).shift(1); F['lo30'] = (c / mn - 1).shift(1)
F['ath'] = (c / c.cummax() - 1).shift(1); F['up24'] = (lr > 0).rolling(24).sum().shift(1); F['dom'] = idx.day
cm = pd.read_csv('/home/claude/research/pkg/v91/BTC_Bot_Live/frozen/cm_btc.csv', parse_dates=['time']).set_index('time'); cm.index = cm.index.tz_localize('UTC')
oc = pd.DataFrame(dict(mvrv=cm.CapMVRVCur.astype(float), nf=(cm.FlowInExUSD.astype(float) - cm.FlowOutExUSD.astype(float)).rolling(7).sum() / cm.CapMrktCurUSD.astype(float),
                       adr=np.log(cm.AdrActCnt.astype(float).rolling(7).mean() / cm.AdrActCnt.astype(float).rolling(30).mean()), hash=np.log(cm.HashRate.astype(float).rolling(7).mean() / cm.HashRate.astype(float).rolling(30).mean())))
oc.index = oc.index + pd.Timedelta(days=2)                      # a day's on-chain value is published the next day: usable from the day after that
for k in oc: F[k] = oc[k].reindex(idx, method='ffill').values
F = F.replace([np.inf, -np.inf], np.nan); X = F.values; okX = np.all(np.isfinite(F.iloc[:, :15].values), 1); day = idx.floor('D')
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
TG = {'path0': P.path_label(O, H, L, .01, 24), 'path1': P.path_label(O, H, L, .02, 48), 'dir0': P.dir_label(O, C, 4), 'dir1': P.dir_label(O, C, 24)}
pred = {k: np.full(len(idx), np.nan) for k in TG}; base = {k: np.full(len(idx), np.nan) for k in TG}
for Y in range(2018, 2027):
    tr = okX & (idx < pd.Timestamp(f'{Y}-01-01', tz=idx.tz) - pd.Timedelta(hours=72)); te = okX & (yr == Y)
    for k, y in TG.items():
        mk_ = tr & np.isfinite(y) & (y >= 0); g1 = P.hgb().fit(X[mk_], y[mk_]); g2 = make_pipeline(SimpleImputer(strategy='median'), StandardScaler(), LogisticRegression(C=.1, max_iter=300)).fit(X[mk_], y[mk_])
        pred[k][te] = (g1.predict_proba(X[te])[:, 1] + g2.predict_proba(X[te])[:, 1]) / 2; base[k][te] = y[mk_].mean()
    print('R12e year', Y, round(time.time() - t00), flush=True)
R = {}
for k, y in TG.items():
    mk_ = np.isfinite(pred[k]) & np.isfinite(y) & (y >= 0); df = pd.DataFrame(dict(d=day[mk_], bm=(pred[k][mk_] - y[mk_]) ** 2, bb=(base[k][mk_] - y[mk_]) ** 2, y=yr[mk_])); row = {}
    for per, a, b in (('2022+', 2022, 2026), ('2018-2021', 2018, 2021)):
        gq = df[(df.y >= a) & (df.y <= b)].groupby('d')[['bm', 'bb']].mean(); dq = gq.bb - gq.bm
        row[per] = dict(bss_pct=round(float(1 - gq.bm.mean() / gq.bb.mean()) * 100, 2), t=round(float(dq.mean() / dq.std() * math.sqrt(len(dq))), 2))
    row['passed'] = bool(row['2022+']['bss_pct'] >= 1 and row['2022+']['t'] >= 2.4); R[k] = row
res['R12e'] = R; save(); print('R12e', json.dumps(R), flush=True)
iv, ir = list(F.columns).index('v24'), list(F.columns).index('r168'); hrs = idx.hour.values; R = {}
for fee in (.0025, .001, .0005):
    LAB = [P.plan_label(O, H, L, C, o, tp, sl, P.TF, P.TH, fee, .0005) for (o, tp, sl) in P.PLANS]; ev = np.full((len(idx), len(P.PLANS)), -1.); nwl = {}
    for Y in range(2022, 2027):
        tr = okX & (idx < pd.Timestamp(f'{Y}-01-01', tz=idx.tz) - pd.Timedelta(hours=72)); te = okX & (yr == Y); vt = np.quantile(X[tr, iv], [1 / 3, 2 / 3])
        cell = np.searchsorted(vt, np.nan_to_num(X[:, iv])) * 8 + (X[:, ir] > 0) * 4 + hrs // 6; n_ = 0
        for j in range(len(P.PLANS)):
            cls, pn, _ = LAB[j]; mk_ = tr & (cls > 0); df = pd.DataFrame(dict(c=cell[mk_], d=day[mk_], p=pn[mk_]))
            for cc, gq in df.groupby('c'):
                dm = gq.groupby('d').p.mean()
                if len(dm) >= 60 and dm.std() > 0 and dm.mean() / dm.std() * math.sqrt(len(dm)) >= 2: ev[te & (cell == cc), j] = float(gq.p.mean()); n_ += 1
        nwl[Y] = n_
    E, slots, trades = 1000., [], []; i0 = int(np.searchsorted(idx, pd.Timestamp('2022-01-01', tz=idx.tz)))
    for i in range(i0, len(idx) - P.TF - P.TH - 2):
        if slots:
            for s_ in [s_ for s_ in slots if s_[0] <= i]: E += s_[1]
            slots = [s_ for s_ in slots if s_[0] > i]
        j = int(np.argmax(ev[i]))
        if len(slots) >= 3 or ev[i, j] <= 0 or LAB[j][0][i] < 0: continue
        slots.append((LAB[j][2][i] + 1, E / 3 * LAB[j][1][i])); trades.append((i, int(LAB[j][0][i]), float(LAB[j][1][i])))
    E += sum(s_[1] for s_ in slots); pn = np.array([t[2] for t in trades if t[1] != 0]); ys = {}
    for t in trades:
        if t[1] != 0: ys.setdefault(int(yr[t[0]]), []).append(t[2])
    tt = float(pn.mean() / pn.std() * math.sqrt(len(pn))) if len(pn) > 1 else 0.
    row = dict(final=round(E, 1), placed=len(trades), filled=len(pn), mean_pct=round(float(pn.mean() * 100), 3) if len(pn) else None, t=round(tt, 2), year_sum_pct={y: round(sum(v) * 100, 1) for y, v in sorted(ys.items())}, whitelisted=nwl)
    row['passed'] = bool(len(pn) and pn.mean() > 0 and tt >= 2.4 and sum(1 for v in row['year_sum_pct'].values() if v > 0) >= 3 and E > 1000); R[f'fee {fee*100:g}%'] = row
res['R11b'] = R; save(); print('R11b', json.dumps(R), flush=True); print('done', round(time.time() - t00))
