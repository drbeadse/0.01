"""Whole dry worlds of batch HV with every loader and every step watched (python3 -B tests_b/test_hv_worlds.py [world ...]): with the power gate on, as in the real run,
no value handed to a step or by a step holds a time after the bar that closes 2025-12-08, and no vault line is written. PW-small takes about two minutes, W0 (the length
of the store) about six; test_hv.py holds the short checks. Synthetic data only."""
import sys; sys.dont_write_bytecode = True
import datetime, functools, json, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bt
import numpy as np, pandas as pd
import v12_run as R, lib, lib_engine as E
import b_hv as B, b_hv_core as C, b_hv_out as OUT

check = bt.check
NONE = pd.Timestamp('1900-01-01', tz='UTC'); END = pd.Timestamp('2025-12-09', tz='UTC')
def stamp(x): x = pd.Timestamp(x); return NONE if x is pd.NaT else x.tz_localize('UTC') if x.tz is None else x.tz_convert('UTC')
def last(x):
    """the latest time anywhere inside a value"""
    if isinstance(x, (datetime.date, np.datetime64)): return stamp(x)            # a Timestamp is a date too
    if isinstance(x, pd.DatetimeIndex): return stamp(x.max()) if len(x) else NONE
    if isinstance(x, pd.DataFrame): return max([last(x.index), *(last(x[c]) for c in x.columns)])
    if isinstance(x, pd.Series): return max(last(x.index), stamp(x.max()) if pd.api.types.is_datetime64_any_dtype(x) and x.notna().any() else last(x.to_numpy()))
    if isinstance(x, np.ndarray): return stamp(x.max()) if x.dtype.kind == 'M' and x.size else last(list(x)) if x.dtype.kind == 'O' else NONE
    if isinstance(x, dict): return max([NONE, *(last(v) for v in x.values())])
    if isinstance(x, (list, tuple)): return max([NONE, *(last(v) for v in x)])
    if isinstance(x, str): return stamp(x[:19]) if re.match(r'20\d\d-\d\d-\d\d( \d\d:\d\d:\d\d.*)?$', x) else NONE
    return last(vars(x)) if isinstance(x, C.Bars) else NONE

def run(world):
    """the dry run: (exit code, its log, {(step, source): latest time}, folder)"""
    seen = {}; at = [None]; old = []
    def note(name, v): seen[at[0], name] = max(seen.get((at[0], name), NONE), last(v)); return v
    def watch(o, n):
        f = getattr(o, n); old.append((o, n, f))
        @functools.wraps(f)
        def g(*a, **k): v = f(*a, **k); return note(n, v) if at[0] else v
        setattr(o, n, g)
    def step(sid, f):
        def g(ctx): at[0] = sid; note('the steps before', dict(ctx.r)); v = note('the step itself', f(ctx)); note('kept bars', B._KEEP.get('B')); at[0] = None; return v
        return g
    for o, n in ((lib, 'minutes'), (lib, 'cex_quotes'), (C, 'engine_input'), (C, 'reference'), (C, 'gates'), (C, 'ladder'), (C, 'table'), (E, 'bench_run'), (E, 'bench_returns')): watch(o, n)
    steps = B.BATCH.steps; B.BATCH.steps = [(s, step(s, f)) for s, f in steps]; d = bt.folder('worlds')
    try: c, log = bt.run(B.BATCH, '--dry', world, '--to', d)
    finally:
        B.BATCH.steps = steps
        for o, n, f in old: setattr(o, n, f)
    return c, log, seen, os.path.join(d, world)

def gate_on(world):
    c, log, seen, d = run(world)
    if c: raise RuntimeError(log[-1500:])
    late = [k for k, v in seen.items() if v > END]; check(f'{world}: no value that a step gets or gives holds a time after the bar that closes 2025-12-08', not late and {k for k, _ in seen} == {'inputs', 'ladders', 'account', 's3', 'tests'} and seen['inputs', 'engine_input'] == END and str(seen['ladders', 'the step itself'].date()) == '2025-12-08', late or f'{len(seen)} sources watched, the latest time is {max(seen.values())}')
    L = bt.lines(os.path.join(d, 'trials.jsonl')); o = os.path.join(d, 'out', 'HV'); t = bt.load(o, 'runtime.json'); check(f'{world}: no vault line in the register, no S3 read in the log of the run, and the log says so', not any('vault' in json.dumps(x) for x in L) and t['s3_reads'] == [] and t['vault_line'] is None and not os.path.exists(os.path.join(d, 'state', 'HV', 's3_reads.jsonl')) and OUT.NO_S3 in log and bt.load(o, 'gate.json')['s3_read_for'] == [])
    e = pd.read_csv(os.path.join(o, 'HV_estimates.csv')); w = pd.read_csv(os.path.join(o, 'HV_walk.csv')); y = pd.read_csv(os.path.join(o, 'HV_years.csv')); check(f'{world}: the S3 columns are empty, the walk ends with January 2025', e[list(OUT.S3_COLUMNS)].isna().all().all() and w.january.max() == 2025 and str(y.period.max()) == '2025')

def watcher():
    """the watcher itself: it finds a late time in every kind of value, else its silence would mean nothing"""
    t = pd.Timestamp('2026-03-01', tz='UTC'); i = pd.DatetimeIndex([END, t]); check('the watcher sees a time of S3 in a frame, a series, an index, an array, a text and inside lists and records', all(last(x) == t for x in (pd.DataFrame(dict(a=[1, 2]), index=i), pd.Series([1, 2], index=i), pd.Series(i), i, i.to_numpy(), i.tz_localize(None).to_numpy(), t.date(), pd.DataFrame(dict(a=['x', '2026-03-01'])), '2026-03-01', dict(a=[1, dict(b=(i,))]), [pd.DataFrame(dict(a=i))])) and last([1., 'text', None]) == NONE)

bt.group(watcher)
for world in sys.argv[1:] or ('PW-small',):
    def group(): gate_on(world)
    bt.group(group)
bt.end()
