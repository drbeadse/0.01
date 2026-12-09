"""9.9.12: the minute history in one buffer (mergebuf.py) gives every bar the same frame as the old merge, to the last bit; the
replays of the hourly harvest and the continuous brain; the provisional standing of a family with no replay."""
import os, sys, time, json, tempfile
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP); sys.path.insert(0, here)
import numpy as np, pandas as pd
import mergebuf as MGB, loop as LP, loopseed as LSD, harvest as HV
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()

# ---------------------------------------------------------------- 1. one buffer = the old merge
def old_merge(m0, rows, until):
    """engine.merged_full + _fill_gaps of 9.9.3, word for word (the reference the fast merge of 9.9.4 was proven equal to)."""
    U = pd.Timestamp(until, unit='s', tz='UTC')
    if not rows: return m0[m0.index < U], 0
    d = pd.DataFrame(rows, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']); d.index = pd.to_datetime(d.pop('timestamp'), unit='s', utc=True); d = d.astype('float64')
    m = pd.concat([m0[m0.index < d.index[0]], d]); m = m[~m.index.duplicated(keep='last')].sort_index(); m = m[m.index < U]
    full = pd.date_range(m.index[0], m.index[-1], freq='1min'); miss = full.difference(m.index)
    if len(miss):
        r = m.reindex(full); c = r.close.ffill(); r['close'] = c
        for col in ('open', 'high', 'low'): r[col] = r[col].fillna(c)
        r['volume'] = r.volume.fillna(0.0); m = r
    return m, int(len(miss))
rng = np.random.default_rng(12); NB = 5000; t0 = 1767225600
ix = pd.to_datetime(np.arange(NB) * 60 + t0, unit='s', utc=True); base = pd.DataFrame(rng.random((NB, 5)) * 100 + 1, index=ix, columns=MGB.COLS)
B = MGB.Buf(base.copy(), spare_min=3000); end = t0 + NB * 60
check('1a. the base goes into one buffer, and the frame handed back is a view of it (no copy)', B.ok and np.shares_memory(B.base.to_numpy(), B.arr) and B.base.equals(base), B.why)
bad = 0; n = 0; worst = ''
for case in range(400):
    kind = case % 8; first = end + 60 * int(rng.integers(-40, 30)) if kind != 7 else end + 60 * int(rng.integers(1, 20))
    if kind == 6: first = end                                              # the usual case: live starts right after the base
    cnt = int(rng.integers(0, 300)); keep = rng.random(cnt) > (0. if kind in (0, 6) else .15)          # holes in the live minutes
    rows = [[first + 60 * i] + list(rng.random(5) * 100 + 1) for i in range(cnt) if keep[i]]
    if kind == 3 and rows: rows[len(rows) // 2][4] = float('nan')        # an empty close inside a live row
    until = first + 60 * int(rng.integers(-5, cnt + 20)); rows_u = [r for r in rows if r[0] < until]
    ref, miss_ref = old_merge(base, rows_u, until); got = B.merged(rows_u, pd.Timestamp(until, unit='s', tz='UTC')); n += 1
    if got is None: bad += 1; worst = f'case {case}: went the old way'; continue
    try:
        pd.testing.assert_frame_equal(got[0], ref, check_exact=True, check_freq=False); assert got[1] == miss_ref and got[0].index.dtype == ref.index.dtype
    except AssertionError as e: bad += 1; worst = f'case {case} kind {kind}: {str(e)[:200]}'
check('1b. 400 random bars (live minutes before, at and after the end of the base, holes, an empty value, a cut in the middle): the same frame as the old merge, to the last bit, and the same count of filled minutes', bad == 0 and n == 400, (bad, worst))
check('1c. ... and after all of them the base rows a live minute once replaced are back as loaded', B.merged([], pd.Timestamp(end + 600, unit='s', tz='UTC'))[0].equals(base))
v1 = B.merged([[end, 1., 2., .5, 1.5, 3.]], pd.Timestamp(end + 60, unit='s', tz='UTC'))[0]; v2 = B.merged([[end, 1., 2., .5, 1.5, 3.], [end + 60, 2., 2., 2., 2., 1.]], pd.Timestamp(end + 120, unit='s', tz='UTC'))[0]
check('1d. two bars share one buffer: the second frame is one row longer and nothing was copied', len(v2) == len(v1) + 1 and np.shares_memory(v1.to_numpy(), v2.to_numpy()) and float(v2.close.iloc[-1]) == 2.)
gap = base.drop(base.index[100]); nanb = base.copy(); nanb.iloc[5, 2] = np.nan
check('1e. a base with an empty value is not put in a buffer (the engine keeps the old merge and says why)', not MGB.Buf(nanb).ok and MGB.Buf(nanb).why)
gapb = base.drop(base.index[[100, 101, 102, 2500, 4990]]); BG = MGB.Buf(gapb.copy(), spare_min=3000); bad = 0; worst = ''; nold = 0
for case in range(300):
    first = end + 60 * int(rng.integers(-40, 30)); cnt = int(rng.integers(1, 200)); keep = rng.random(cnt) > .1
    rows = [[first + 60 * i] + list(rng.random(5) * 100 + 1) for i in range(cnt) if keep[i]]; until = first + 60 * int(rng.integers(-5, cnt + 20)); rows_u = [r for r in rows if r[0] < until]
    ref, miss_ref = old_merge(gapb, rows_u, until); got = BG.merged(rows_u, pd.Timestamp(until, unit='s', tz='UTC'))
    if got is None: nold += 1; continue
    try: pd.testing.assert_frame_equal(got[0], ref, check_exact=True, check_freq=False); assert got[1] == miss_ref, (got[1], miss_ref)
    except AssertionError as e: bad += 1; worst = f'case {case}: {str(e)[:200]}'
check('1e2. 9.9.16: a base with MISSING MINUTES (the real install, where 9.9.12 switched the buffer off): the holes are filled once, and 300 random bars give the same frame and the same count of filled minutes as the old merge; only a bar with no live minute goes the old way',
      BG.ok and len(BG.gaps) == 5 and bad == 0 and nold < 60, (BG.why, bad, nold, worst))
check('1f. a live minute off the minute grid, or beyond the spare room, goes the old way', B.merged([[end + 7, 1., 1., 1., 1., 1.]], pd.Timestamp(end + 600, unit='s', tz='UTC')) is None
      and B.merged([[end + 60 * 4000, 1., 1., 1., 1., 1.]], pd.Timestamp(end + 60 * 4001, unit='s', tz='UTC')) is None)
eng = src('engine.py')
check('1g. the engine: the buffer only when both switches are on; a bar the buffer cannot serve gets the old copy from the base as loaded',
      "if not (ES('merge_view') and ES('merge_fast')): return m0" in eng and 'm0=merge_base_plain(b_)' in eng and "m0=load_base(); log('loaded',len(m0)); m0=merge_base(m0)" in eng)

# ---------------------------------------------------------------- 2. more starting points, and a standing from the first week
idx = pd.date_range('2026-01-01', periods=24 * 60, freq='1h', tz='UTC'); px = 60000 * np.exp(np.cumsum(rng.normal(0, .006, len(idx))))
h = pd.DataFrame(dict(open=px, high=px * 1.004, low=px * .996, close=px, volume=1.), index=idx); dd = pd.date_range('2025-12-31', periods=70, freq='D', tz='UTC')
hs = LSD.harvest_hist_hourly(h, pd.Series(.02, index=dd), pd.Series(True, index=dd), dict(k=1., m=2., widen=1.), fee=.003)
S = HV.Ladder(cash=1000., fee=.003); ref = {}
for i, t_ in enumerate(idx):
    S.step_bar(str(t_), px[i] * 1.004, px[i] * .996, px[i], 1., .02, True, 1., 2., 1.); ref[(t_ + pd.Timedelta(hours=1) - pd.Timedelta(seconds=1)).floor('D')] = S.value(px[i])
check('2a. the hourly harvest replay is the ladder pathmodel steps, hour by hour', len(hs) == len(ref) and max(abs(hs[d] - ref[d]) for d in ref) < 1e-9 and len(S.closed) + len(S.lots) > 0, (len(hs), len(S.closed)))
check('2b. the continuous brain is replayed with its own code on a copy that saves nothing, and the engine seeds both', 'B.save = lambda: None' in src('loopseed.py') and 'BSH.Brain(tempfile.mkdtemp())' in src('loopseed.py')
      and "'hv_h','brain'" in eng and 'harvest_h=hh_,brain_h=bh_' in eng)
home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); L = LP.Loop(home); N = 80; days = pd.date_range('2026-06-01', periods=N, freq='D'); rb = rng.normal(0, .01, N)
bench = 1000 * np.cumprod(1 + rb); fam = 1000 * np.cumprod(1 + rb + .001 + rng.normal(0, .003, N)); LP.FAM['t_new'] = dict(label='new', test='t', passed=True, route='harvest')
def rec(a, b):
    for i in range(a, b): L.record(str(days[i].date()), dict(v7=float(bench[i]), t_new=float(fam[i])))
rec(0, 5); v = L.evaluate(); a_ = 'interim' not in v['t_new']
rec(5, 12); v = L.evaluate(); it = v['t_new'].get('interim') or {}
check('2c. a family with no replay: nothing provisional in its first days; from the 7th live day a standing marked provisional, with the days left to the verdict',
      a_ and v['t_new']['verdict'] == 'אוסף נתונים' and it.get('n') == 11 and it.get('left') == 45 and 'זמני' in v['t_new']['why'] and 'לא פסק דין' in v['t_new']['why'], (v['t_new']['why'], it))
rec(12, 60); v = L.evaluate()
check('2d. at 56 live days the verdict comes by itself, by the same rule (nothing to switch on)', v['t_new']['verdict'] != 'אוסף נתונים' and 'interim' not in v['t_new'] and (v['t_new'].get('vs_bench') or {}).get('n', 0) >= 56, (v['t_new']['verdict'], v['t_new']['why'][:90]))
row = next(x for x in L.view()['families'] if x['key'] == 't_new')
check('2e. the page gets the provisional standing', 'interim' in row and 'x.interim' in src('loop.html'))
cx = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8'))
check('3. the switch is in config.example.json, on, and explained', cx['engine_safety'].get('merge_view') is True and 'engine_safety.merge_view' in cx.get('_doc_9.9.12', {}))
print('ALL PASS' if not fails else f'FAILED: {len(fails)}: ' + ' | '.join(fails))
sys.exit(1 if fails else 0)
