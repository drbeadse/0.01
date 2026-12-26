"""V0.11 stage 2, batch S2D: D10.1's replay through the bot's own monitor (app/dqmon.py) on the stored minutes, 2014-01-01 to 2025-12-08 (not a test
itself: it needs data/hist and the research folder, which the package does not carry). The clean years' false alarms, and the research's injections
(every 14 days: the closing minute x1.10 and x0.90, two hours served again, a missing day, a tenfold on-chain column, four stale on-chain rows).
Nothing after 2025-12-08 is read into a check. `python3 tests/s2d_dq_replay.py > tests/fixtures/s2d_dq_replay_to_2025-12-08.json`; the test compares the
hash of the checks' code, so a change of a check asks for a new run."""
import sys, os, json, time, hashlib, inspect
sys.dont_write_bytecode = True
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path[:0] = [B + '/app', B + '/research_V0.11']
import numpy as np, pandas as pd, lib, dqmon as Q
P = Q.MON; DAY = pd.Timedelta(days=1); END = pd.Timestamp('2025-12-08', tz='UTC'); T0 = pd.Timestamp('2014-01-01', tz='UTC'); X0 = pd.Timestamp('2017-08-17', tz='UTC')
m = lib.minutes()[['open', 'high', 'low', 'close', 'volume']]; m = m[m.index < END + DAY]
b = lib.binance_minutes()[['close']]; b = b[(~b.index.duplicated(keep='last')) & (b.index < END + DAY)].sort_index(); bt = b.index.as_unit('s').asi8; bc = b.close.values.astype(float)
cm = pd.read_csv(B + '/frozen/cm_btc.csv', parse_dates=['time']).set_index('time'); cm.index = cm.index.tz_localize('UTC'); cm = cm[cm.index <= END]
t = m.index.as_unit('s').asi8.astype(np.int64); X = m.values; al = Q.align(t, bt, bc); s = lambda z: int(z.timestamp())
w0, wx = np.searchsorted(t, [s(T0), s(X0)]); ya = (t[-1] - t[w0]) / (365.25 * 86400); yx = (t[-1] - t[wx]) / (365.25 * 86400)
n = lambda a, i: len(Q.episodes(t[i:], a[i:]))
A = Q.xv(X[:, 3], al); R = Q.repeats(X); C = Q.frozen_px(X[:, 3], al); lab = pd.Series(1, index=(m.index - pd.Timedelta(seconds=1)).floor('D')).groupby(level=0).sum()
full = lab.reindex(pd.date_range(T0, END, freq='D')).fillna(0); j, eq = Q.onchain(cm); ce = cm.index >= T0
clean = dict(a=n(A, wx), b=n(R, w0), c=n(C, wx), d=int((full < P['day_min_frac'] * 1440).sum()), e_jump=int(j[ce].sum()), e_same=int(eq[ce].sum()))
clean['per_year'] = round(clean['a'] / yx + clean['c'] / yx + (clean['b'] + clean['d'] + clean['e_jump'] + clean['e_same']) / ya, 3)
# the design's grid (D-D10-2): every 14 days from 2014-01-01 plus the seeded offset
off = int(np.random.default_rng(lib.seed_of(1001)).integers(0, 14))
G = pd.date_range(T0 + pd.Timedelta(days=off), END - 4 * DAY, freq='14D'); det = {}
def put(k, D, v): det.setdefault(k, []).append((D >= X0, bool(v)))
def rows(D): return int(m.index.searchsorted(D, side='right')), int(m.index.searchsorted(D + DAY, side='right'))
def lk(F, D, c=None, now=None): return Q.look(F, now or s(D + DAY) + 300, (bt[max(0, np.searchsorted(bt, s(D) - 5 * 86400)):np.searchsorted(bt, s(D + DAY) + 300)], bc[max(0, np.searchsorted(bt, s(D) - 5 * 86400)):np.searchsorted(bt, s(D + DAY) + 300)]), c)
t_0 = time.time(); clean_days = 0; kinds = 0
for i, D in enumerate(G):
    a, z = rows(D)
    if z <= a: continue
    a0 = max(a - 3 * 1440, 0); F = m.iloc[a0:z]; base = {(x['k'], x['t0'] // 3600) for x in lk(F, D)['bad']}; clean_days += bool(base)
    new = lambda r: any((x['k'], x['t0'] // 3600) not in base for x in r['bad'])
    for f, kn in ((1.1, 'spike'), (.9, 'spike')):
        Y = F.copy(); Y.iloc[-1, :4] *= f; put(kn, D, new(lk(Y, D)))
    r0 = max(int(F.index.searchsorted(F.index[-1] - pd.Timedelta(minutes=119))), 1); Y = F.copy(); Y.iloc[r0:] = Y.iloc[r0 - 1].values; put('stale2h', D, new(lk(Y, D)))
    put('missing', D, any(x['k'] == 'd' for x in lk(m.iloc[a0:a], D)['bad']))
    if D in cm.index:
        col = Q.CM_FEAT[i % 7]; now = s(D + 2 * DAY) + 300                       # the decision that reads row D (two days later)
        y = cm[cm.index <= D].iloc[-60:].copy()
        if np.isfinite(y[col].iloc[-1]): y.iloc[-1, y.columns.get_loc(col)] *= 10; put('oc_x10', D, any(x['k'] == 'e' for x in Q.look(m.iloc[a0:z], now, None, y)['bad']))
        hit = False
        for k in range(4):
            y = cm[cm.index <= D + k * DAY].iloc[-60:].copy(); q = y.index >= D
            if (D - DAY) in y.index: y.loc[q] = np.repeat(cm.loc[[D - DAY]].values, q.sum(), axis=0); hit = hit or any(x['k'] == 'e' for x in Q.look(m.iloc[a0:z], s(D + (k + 2) * DAY) + 300, None, y)['bad'])
        put('oc_stale4', D, hit)
S = {k: dict(n=len(v), pct=round(100. * sum(d for _, d in v) / len(v), 2), n_2017=sum(x for x, _ in v), pct_2017=round(100. * sum(d for x, d in v if x) / max(1, sum(x for x, _ in v)), 2)) for k, v in det.items()}
code = hashlib.sha256(''.join(inspect.getsource(f) for f in (Q.align, Q.xv, Q.repeats, Q.frozen_px, Q.onchain, Q.episodes)).encode()).hexdigest()[:16]
print(json.dumps(dict(code=code, span=['2014-01-01', '2025-12-08'], binance_from='2017-08-17', grid=[str(G[0].date()), str(G[-1].date()), len(G)], clean=clean, detection=S, grid_days_with_a_clean_alarm=clean_days, params={k: P[k] for k in P}, sec=round(time.time() - t_0))))
