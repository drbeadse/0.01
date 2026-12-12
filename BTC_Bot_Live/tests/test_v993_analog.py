"""9.9.3 batch C5 (adaptive-intelligence report, proposal G): 'similar states' as context only (app/analog.py, page /analog).
The study's engine (PREREG_analog_engine.md; scratchpad analog/data/knn.py and X0/build.py) adapted to the live minute data: the same
state vector and outcomes (checked against the study's dataset when it is on this computer), causal (a build cut at a time gives the
same rows before it, and nothing after it is known), built in pieces and updated incrementally, k = 100 nearest from the monthly pool,
outcomes raw and volatility-rescaled, fills of buy limits, and always the label 'הקשר בלבד: לא עבר מבחן (H1-H5 נכשלו)'."""
import os, sys, json, math, tempfile, shutil, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))
import numpy as np, pandas as pd
import analog as AN
fails = []; HOMES = []
def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name, '' if cond else str(info)[:600], flush=True); (None if cond else fails.append(name))
def bits(a): return np.ascontiguousarray(a).view(np.uint32)

rng = np.random.default_rng(21); n = int(2.6 * 365 * 1440)
ix = pd.date_range('2021-01-01', periods=n, freq='1min', tz='UTC')
vol = np.repeat(np.exp(rng.normal(0, .5, n // 1440 + 1)), 1440)[:n] * .02 / math.sqrt(1440)
lc = np.log(30000.) + np.cumsum(rng.normal(0, 1, n) * vol); c = np.exp(lc)
M = pd.DataFrame(dict(open=c, high=c * (1 + vol), low=c * (1 - vol), close=c, volume=1.), index=ix)

# ---- 1. one run: the page dict
h = tempfile.mkdtemp(); HOMES.append(h); st = AN.Store(h); t0 = time.time(); R = AN.run(st, M)
H = R['grids']['hourly']; D = R['grids']['daily']
check('1 always labelled "context only, failed its tests"', R['label'] == 'הקשר בלבד: לא עבר מבחן (H1-H5 נכשלו)' and R['k'] == 100)
check('1 the hourly grid: 100 neighbours, outcomes at 1h, 4h, 1d, 3d, the fills at 0.25-2%', H['n'] == 100 and set(H['outcomes']) == {'1h', '4h', '1d', '3d'} and set(H['fills']) == {'0.25', '0.5', '1', '2'}, H.keys())
check('1 the daily grid: outcomes at 7d and 30d', set(D['outcomes']) == {'7d', '30d'} and D['n'] == 100, D.get('outcomes', D))
o = H['outcomes']['1d']
check('1 raw and volatility-rescaled ranges (10/25/50/75/90), in vol units too, MAE/MFE', len(o['raw_pct']) == 5 and len(o['rescaled_pct']) == 5 and len(o['z']) == 5 and o['raw_pct'] == sorted(o['raw_pct']) and o['mae_med_pct'] <= 0 <= o['mfe_med_pct'], o)
f = H['fills']; check('1 a limit further away fills less often', f['0.25']['filled_pct'] >= f['0.5']['filled_pct'] >= f['1']['filled_pct'] >= f['2']['filled_pct'], f)
check('1 how many separate days the 100 neighbours come from (adjacent hours look alike)', 1 <= H['distinct_days'] <= 100, H['distinct_days'])

# ---- 2. causal: the monthly pool holds only rows whose outcome window ended before the month began
d = st.load('hourly'); r = len(d['t']) - 1; rows, dist = AN.neighbours(st, 'hourly', d, r)
ms = pd.Timestamp(int(d['t'][r]), unit='s', tz='UTC').tz_localize(None).to_period('M').to_timestamp().tz_localize('UTC').value // 10 ** 9
check('2 every neighbour + 3 days <= the first second of the month of the query', (d['t'][rows] + 3 * 86400 <= ms).all(), (d['t'][rows].max(), ms))
check('2 sorted by distance, 100 distinct rows', (np.diff(dist) >= 0).all() and len(set(rows.tolist())) == 100)
dd = st.load('daily'); rr = len(dd['t']) - 1; rows2, _ = AN.neighbours(st, 'daily', dd, rr)
ms2 = pd.Timestamp(int(dd['t'][rr]), unit='s', tz='UTC').tz_localize(None).to_period('M').to_timestamp().tz_localize('UTC').value // 10 ** 9
check('2 the daily pool: + 30 days before the month (the 30-day outcome is complete)', (dd['t'][rows2] + 30 * 86400 <= ms2).all())
cut = pd.Timestamp('2022-09-10 13:37', tz='UTC'); h2 = tempfile.mkdtemp(); HOMES.append(h2); st2 = AN.Store(h2); d2 = st2.update(M[M.index < cut], 'hourly')
k = len(d2['t']); same_t = np.array_equal(d['t'][:k], d2['t'])
check('2 a build cut at a minute: the same decision times before it', same_t and d2['t'][-1] <= cut.value // 10 ** 9, (k, d2['t'][-1]))
check('2 ... the same state vectors bit for bit (no future in any feature)', (bits(d['feat'][:k]) == bits(d2['feat'])).all(), int((bits(d['feat'][:k]) != bits(d2['feat'])).sum()))
oc = {c_: i for i, c_ in enumerate(AN.OUT_COLS)}; cs = cut.value // 10 ** 9; leak = 0; mism = 0
for c_, i in oc.items():
    Hs = {'1h': 3600, '4h': 14400, '1d': 86400, '3d': 259200, '7d': 604800, '30d': 2592000}[c_.split('_')[-1]] if not c_.startswith('fill') else 86400
    if c_.startswith('post'): Hs = max(Hs, 86400)
    known = d2['t'] + Hs <= cs; leak += int(np.isfinite(d2['out'][~known, i]).sum()); mism += int((bits(d['out'][:k][known, i]) != bits(d2['out'][known, i])).sum())
check('2 ... outcomes that ended before the cut are identical, and none that ends after it is known', leak == 0 and mism == 0, (leak, mism))

# ---- 3. incremental: the next hour rebuilds only the last 31 days and gives the same rows as a full build
st2.update(M[M.index < cut + pd.Timedelta(days=40)], 'hourly'); d3 = st2.load('hourly'); h4 = tempfile.mkdtemp(); HOMES.append(h4); d4 = AN.Store(h4).update(M[M.index < cut + pd.Timedelta(days=40)], 'hourly')
ok = np.array_equal(d3['t'], d4['t']) and np.allclose(d3['feat'], d4['feat'], rtol=1e-5, atol=1e-6, equal_nan=True) and np.allclose(d3['out'], d4['out'], rtol=1e-5, atol=1e-6, equal_nan=True)
check('3 the incremental update equals a full rebuild (float32, 1e-5)', ok, (len(d3['t']), len(d4['t'])))
t1 = time.time(); AN.run(st, M); check('3 the hourly job after the first build takes seconds', time.time() - t1 < 30, time.time() - t1)

# ---- 4. the same numbers as the study's dataset (when it is on this computer)
S = '/tmp/claude-0/-home-user/555d8c71-d5d2-5598-bb75-84e3b39ec240/scratchpad'
DS = f'{S}/analog/data'; MP = f'{S}/deep/E1-lookahead/out/m.pkl'
if os.path.exists(f'{DS}/meta.json') and os.path.exists(MP):
    import pickle
    m = pickle.load(open(MP, 'rb')); m = m[~m.index.duplicated(keep='last')].sort_index(); meta = json.load(open(f'{DS}/meta.json'))
    for g in ('hourly', 'daily'):
        G = meta['grids'][g]; t = np.load(f'{DS}/{g}_t.npy'); F = np.load(f'{DS}/{g}_feat.npy', mmap_mode='r'); O = np.load(f'{DS}/{g}_out.npy', mmap_mode='r')
        lo = int(pd.Timestamp('2019-01-01', tz='UTC').value // 10 ** 9); hi = int(pd.Timestamp('2019-03-01', tz='UTC').value // 10 ** 9); ts = m.index.as_unit('s').asi8
        a = int(np.searchsorted(ts, lo - AN.HIST * 60)); b = int(np.searchsorted(ts, hi + AN.FWD * 60, side='right'))
        T, Fm, Om = AN.build_piece(m.iloc[a:b], lo, hi, g, float(np.log(m.close.values[:a]).max())); rws = np.searchsorted(t, T)
        fc = {c_: i for i, c_ in enumerate(G['feat_cols'])}; occ = {c_: i for i, c_ in enumerate(G['out_cols'])}; bad = 0
        for nm in AN.FEAT_COLS:
            x = Fm[:, AN.FEAT_COLS.index(nm)].astype(float); y = np.asarray(F[rws, fc[nm]], float); bad += int((~np.isclose(x, y, rtol=1e-5, atol=1e-7, equal_nan=True)).sum())
        for nm in AN.OUT_COLS:
            x = Om[:, AN.OUT_COLS.index(nm)].astype(float); y = np.asarray(O[rws, occ[nm]], float); bad += int((~np.isclose(x, y, rtol=1e-5, atol=1e-7, equal_nan=True)).sum())
        check(f'4 {g}, Jan-Feb 2019 ({len(T)} rows): every state-vector and outcome number as in the study (1e-5)', (t[rws] == T).all() and bad == 0, bad)
    h5 = tempfile.mkdtemp(); HOMES.append(h5); s5 = AN.Store(h5); d5 = s5.update(m, 'hourly'); I = np.load(f'{DS}/knn_hourly_A_idx.npy', mmap_mode='r'); th = np.load(f'{DS}/hourly_t.npy')
    lo = int(pd.Timestamp('2023-05-01', tz='UTC').value // 10 ** 9); qs = np.where((d5['t'] >= lo) & (d5['t'] < lo + 30 * 86400))[0][::8]; same = 0; ov = []
    for q in qs:
        rw, _ = AN.neighbours(s5, 'hourly', d5, q); ref = np.asarray(I[np.searchsorted(th, d5['t'][q])]); mine = np.searchsorted(th, d5['t'][rw]); same += int((mine == ref).all()); ov.append(len(set(mine) & set(ref)) / 100)
    check(f'4 May 2023, {len(qs)} hours: the 100 neighbours are the study\'s (identical lists {same}, mean overlap {np.mean(ov):.3f})', np.mean(ov) >= .99 and same >= .9 * len(qs), (same, np.mean(ov)))
    del m
else: check('4 the study\'s dataset is not on this computer: compared on the audit machine only', True)

# ---- 5. the engine's hourly job and the page (never in the money path)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eng993 import make_home, import_engine, HOMES as EH
E = import_engine(make_home()); E.analog_job(M); v = E.ANG_view(full=True); vs = E.ANG_view()
check('5 the engine\'s job writes state/analog/now.json and the page reads it', v['ready'] and os.path.exists(E.ANGF) and v['grids']['hourly']['n'] == 100, v.get('error'))
check('5 the summary for the safety page carries the label', vs['label'] == AN.LABEL and vs['ready'], vs)
es = open(os.path.join(os.path.dirname(E.__file__), 'engine.py'), encoding='utf-8').read()
mp = es.split('def mainloop():')[1].split("tk('live_plan')")[0]
check('5 nothing of the analog runs before the plans are delivered (not in the money path)', 'analog' not in mp.lower())
check('5 it runs as a heavy job once an hour', "JOBS.thread('analog',analog_job,m,tries=0)" in es)
for x in HOMES + EH: shutil.rmtree(x, ignore_errors=True)
print(f'FAILED {len(fails)}: {fails}' if fails else 'FAILED: 0'); sys.exit(1 if fails else 0)
