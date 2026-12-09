# R50: do the steps of a staircase continue more than chance? (PREREG_b part m addendum). Uses app/steps.py of 9.4 (the live code).
import sys, json, time, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/research/pkg/v94/BTC_Bot_Live/app'); import steps as S
t0 = time.time()
m = pd.read_pickle('/home/claude/research/out/m1.pkl'); m = m[m.index >= '2016-12-01'][['open', 'high', 'low', 'close']].dropna()
PER = (('2018-2021', '2018-01-01', '2022-01-01'), ('2022+', '2022-01-01', '2026-11-09'))
res = dict(prereg='PREREG_b part m addendum (R50)', code='app/steps.py walk() and score()', per_tf={}, random_walk_check={})
for name, N in S.TF:
    if name not in S.EVENT_TF: continue
    c = S.candles(m, name, N); w = S.walk(c.open.values, c.high.values, c.low.values, c.close.values, S.MED[name]); ix = c.index; row = dict(z_pct=round(S.MED[name] * 100, 3), candles=len(c), skipped=w['skipped'])
    for per, a, b in PER:
        A, B = pd.Timestamp(a, tz='UTC'), pd.Timestamp(b, tz='UTC'); ev = [e for e in w['events'] if A <= ix[e['k']] < B]
        row[per] = dict(long=S.score(ev, 'long'), short=S.score(ev, 'short'))
    res['per_tf'][name] = row; print(name, json.dumps(row), round(time.time() - t0, 1), flush=True)
    # the same walk on a random walk with this time frame's own candle sizes (a check of the baseline, not a gate)
    rng = np.random.default_rng(11); lr = np.log(c.close.values[1:] / c.close.values[:-1]); lr = lr[np.isfinite(lr)]; sh = rng.permutation(lr)
    Cr = c.close.values[0] * np.exp(np.cumsum(sh)); Or = np.r_[c.close.values[0], Cr[:-1]]; up = np.log(c.high.values[1:] / np.maximum(c.open.values[1:], c.close.values[1:])); dn = np.log(np.minimum(c.open.values[1:], c.close.values[1:]) / c.low.values[1:])
    up = rng.permutation(np.nan_to_num(up)); dn = rng.permutation(np.nan_to_num(dn))
    Hr = np.maximum(Or, Cr) * np.exp(up[:len(Cr)]); Lr = np.minimum(Or, Cr) * np.exp(-dn[:len(Cr)]); wr = S.walk(Or, Hr, Lr, Cr, S.MED[name])
    res['random_walk_check'][name] = S.score(wr['events'], 'long')
TFs = list(res['per_tf']); ok1 = {}; pos = {}
for k in TFs:
    r = res['per_tf'][k]; a, b = r['2018-2021']['long'], r['2022+']['long']
    ok1[k] = bool(a['n'] and b['n'] and a['edge_pts'] > 0 and (a['t_edge'] or 0) >= 2.4 and b['edge_pts'] > 0 and (b['t_edge'] or 0) >= 2.4 and a['net_mean_pct'] > 0 and (a['t_net'] or 0) >= 2.4 and b['net_mean_pct'] > 0 and (b['t_net'] or 0) >= 2.4)
    pos[k] = bool(a['n'] and b['n'] and a['edge_pts'] > 0 and b['edge_pts'] > 0)
res['R50_level'] = ok1
res['R50_passed'] = {k: bool(ok1[k] and any(pos[TFs[j]] for j in (i - 1, i + 1) if 0 <= j < len(TFs))) for i, k in enumerate(TFs)}
print('R50', res['R50_level'], res['R50_passed'], 'rw', json.dumps(res['random_walk_check'])); json.dump(res, open('r50.json', 'w'), indent=1); print('total', round(time.time() - t0, 1))
