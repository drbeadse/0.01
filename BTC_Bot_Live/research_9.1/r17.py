import sys, json, math, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/research/v24'); sys.path.insert(0, '/home/claude/research/pkg/v91/BTC_Bot_Live/app')
import pathlib9 as P, harvest as HV
m = pd.read_pickle('/home/claude/research/out/m1.pkl'); m = m[m.index >= '2013-01-01']
res = {'R17': {}}
PER = (('2022+', '2022-01-01', '2026-11-09'), ('2018-2021', '2018-01-01', '2022-01-01'))
FEES = (.0025, .001, .0005)
for s in (1, 5, 15, 60, 240, 1440):
    c = m.close if s == 1 else m.close.resample(f'{s}min').last().dropna(); r = np.log(c).diff().dropna()
    sd = r.rolling(500).std().shift(1); row = {}
    for per, a, b in PER:
        x = r[(r.index >= a) & (r.index < b)]; prev = x.shift(1); d = x.index.floor('D'); out = dict(bars=int(len(x)), ac1=round(float(x.autocorr(1)), 4), mean_abs_bp=round(float(x.abs().mean() * 1e4), 2))
        def rule(g, name):
            g = g.dropna(); g = g[g != 0] if name == 'big' else g
            dm = g.groupby(g.index.floor('D')).mean(); t = float(dm.mean() / dm.std() * math.sqrt(len(dm))) if len(dm) > 2 and dm.std() > 0 else 0.
            return dict(n=int(len(g)), mean_bp=round(float(g.mean() * 1e4), 3), t=round(t, 2), breakeven_fee_pct=round(float(g.mean() / 2 * 100), 4))
        mom = np.sign(prev) * x; out['momentum'] = rule(mom, 'mom'); out['reversal'] = rule(-mom, 'rev')
        big = prev.abs() > 2 * sd.reindex(x.index); gb = (np.sign(prev) * x)[big]
        fb = rule(gb, 'big'); fd = rule(-gb, 'big'); out['after_big'] = dict(fb, side='follow') if fb['mean_bp'] >= fd['mean_bp'] else dict(fd, side='fade')
        days = max(1, (x.index[-1] - x.index[0]).days)
        out['moves_per_day_above_cost'] = {f'{f*100:g}%': round(float((x.abs() > 2 * f + .001).sum() / days), 2) for f in FEES + (0.,)}
        row[per] = out
    row['passed'] = {k: bool(all(row[p][k]['breakeven_fee_pct'] >= .25 and row[p][k]['t'] >= 2.4 for p in ('2022+', '2018-2021'))) for k in ('momentum', 'reversal', 'after_big')}
    res['R17'][f'{s}m'] = row
    print(s, {p: (row[p]['ac1'], row[p]['momentum']['mean_bp'], row[p]['reversal']['breakeven_fee_pct'], row[p]['reversal']['t'], row[p]['after_big']['side'], row[p]['after_big']['breakeven_fee_pct'], row[p]['after_big']['t'], row[p]['moves_per_day_above_cost']) for p in row if p != 'passed'}, flush=True)
# ---- R18x
h = P.hourly(m); F = P.features(h); X = F.values; idx = h.index; O, C = h.open.values.astype(float), h.close.values.astype(float)
y = P.dir_label(O, C, 4); ok = np.all(np.isfinite(X[:, :15]), 1); pred = np.full(len(idx), np.nan); base = np.full(len(idx), np.nan)
for Y in range(2022, 2027):
    tr = ok & (idx < pd.Timestamp(f'{Y}-01-01', tz=idx.tz) - pd.Timedelta(hours=72)) & np.isfinite(y); te = ok & (idx.year == Y)
    mdl = P.hgb().fit(X[tr], y[tr]); pred[te] = mdl.predict_proba(X[te])[:, 1]; base[te] = y[tr].mean()
d = h.close.resample('1D').last().dropna(); vol = np.log(d).diff().rolling(30).std().shift(1).reindex(idx, method='ffill').values
i0 = int(np.searchsorted(idx, pd.Timestamp('2022-01-01', tz=idx.tz)))
def run(gated):
    L = HV.Ladder(cash=1000., fee=.003); vals = []
    for i in range(i0, len(idx)):
        g = True if not gated else bool(np.isfinite(pred[i]) and pred[i] >= base[i] + .02)
        L.step_bar(str(idx[i]), h.high.values[i], h.low.values[i], C[i], 1., vol[i], g, 1., 2., 1.)
        if idx[i].hour == 23: vals.append(L.value(C[i]))
    v = np.array(vals); return dict(final=round(float(v[-1]), 1), max_dd=round(float((v / np.maximum.accumulate(v) - 1).min() * 100), 1), closed=len(L.closed), open=len(L.lots))
res['R18x'] = dict(plain=run(False), gated=run(True), share_hours_gate_open=round(float(np.nanmean(pred[i0:] >= base[i0:] + .02)), 3))
print('R18x', res['R18x'])
json.dump(res, open('r17.json', 'w'), indent=1)
