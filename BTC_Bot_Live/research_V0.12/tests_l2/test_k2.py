"""Batch L2, K2 (PREREG-2 section 3, 'Acceptance of L2': 'K2 A1-A10 and A10b'): V0.11's acceptance checks A1 to A10 under the repaired
library, run as the owner's session decided in D-V12-L2-13 (L2_OWNER_SESSION.md; finding A-1 of the re-check), and A10b, PREREG-2's own
check (L2-3): test_r1.a10b, registered here like the others, so that K2 is complete in this file.

Run: python3 -I tests_l2/test_k2.py [--s3-batch=<batch>] [-k=<id>,<id>] [-x=<id>]   (from research_V0.12; no network, no git).

What D-V12-L2-13 fixes and this file does:
  1. The check functions are V0.11's own: research_V0.11/test_lib.py is loaded with its source unchanged (its SHA-256 is pinned) on the
     V0.12 libs. Only the harness around them is adapted:
       * each check is registered once, before it runs, as a deterministic key of L2 (lib.begin_run with the id of section 3 and the
         pinned-hash check; no git), and its outcome line is written under that key. The acceptance run (--s3-batch) writes the real
         register, every other run a throw-away one. V0.11's own main(), which registers without a PREREG id, is not used;
       * lib.SCRATCH, which V0.12's lib does not have, is a throw-away folder that holds links to the two stored files V0.11 kept in its
         session scratch folder (byte copies under cache/ref with pinned hashes), and is removed after the check;
       * b_L.py is V0.11's script, read where it is (research_V0.11): A6's audit of it, and A5's functions, taken from its source.
  2. A6. Two of its conditions are false by design after registered repairs and are recorded as V0.11 wrote them, never replaced:
     A6-rerun-as-written (a rerun returns the base key; L2-17 returns <key>|rerun1) and A6-entry-points-as-written (the guarded entry
     points are exactly V0.11's 32; L2-23 added lib_engine.harvest_port). A6 passes on the reading beside them: the rerun's key is the base
     key with |rerun1 and is in the register as a rerun; the entry points are V0.11's 32 and lib_engine.harvest_port, nothing else; every
     other part as V0.11 wrote it.
  3. A9's power-table part runs on the table it was written for, V0.11's stored out/power.csv (read only), with V0.12's lib_power.
     Its other part asks that every deflated-Sharpe call passes var_sr. V0.11 looks for that with a text pattern that ends at the first
     closing bracket of a call; its own result is recorded, never replaced (A9-as-written). A9 decides the same rule on the syntax trees
     of the same files (dsr_calls; the owner's session on D-V12-L2-25), and K2-A9-planted shows on planted calls what that reading finds.
  4. A5 is V0.11's L.1 study. Here it is an identity: recomputed under the repaired library, its numbers equal the stored record
     (research_V0.11/out/L/L1.json and L1_rerun.json). Booleans, counts and maximum differences only.
  5. The checks that V0.11 ran into S3 (A1, A2, A2b, A3, A3b, A3c, A5, A10) are S3 checks: they run once, in the acceptance run, under the
     'L2 acceptance' line, through l2t.run_s3, and each counts as one test in K (A2 is the computation of test_r4's L2-14c-S3, A10 that of
     test_r1's A10-S3: each pair is counted once). Every other run prints them DEFERRED.
A4 follows D-V12-L2-4: its fixed-b sub-check as V0.11 wrote it is recorded (A4-fixedb-as-written: cv95 == kv_cv(0.1, 0.95), false since
L2-13); A4 passes when every other part holds as V0.11 wrote it and fixedb_t's cv95 is the simulated value, its cv95_kv the polynomial.

K2-S3-dry runs the code of every S3 check with no vault open, on the days before S3 (D-V12-L2-1 item 4), so that it is verified before
its one real run. A check whose data V0.11 asked for without a window (A3c, A10, A1's second function) is refused before anything is
read; A3c and A10 then run with lib's loaders ended at 2025-12-09 for them, the others on what lib's guard leaves. A1's second function
builds the daily model from every stored minute: it runs on minutes and Coin Metrics rows cut at the end of S2, by the frozen build's own
cut (added by the acceptance step; the last fix round had tried it once outside this file). V0.11's functions also read stored files directly (rv.csv,
cm_btc.csv, the two reference files): the harness gives them a pandas whose read_csv and read_pickle drop the rows dated 2025-12-09 or
later unless the vault is open (GuardedPandas; K2-guard).

Seeds: replays keep the seeds V0.11 recorded (D-V12-L2-5): V0.11's own SEED0 + k inside its functions. This file draws nothing itself.
Output rules (section 3): booleans, counts and maximum differences; no CAGR, drawdown, capture or episode statistic is printed.
Development results go to cache/dev/tests_l2/test_k2.json, temporary files to cache/tmp/tests_l2/k2/."""
import sys; sys.dont_write_bytecode = True       # no __pycache__ in the research folder
import ast, contextlib, io, json, math, os, shutil, tempfile, time, warnings
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from l2t import *          # noqa: F401,F403  (lib, np, pd, Results, ...)
import l2t
import lib, lib_engine as LE, lib_stats as LS

TMPK = os.path.join(l2t.TMPD, 'k2')
OUT11 = os.path.join(l2t.V011, 'out')
S3_BATCH = [None]                    # the batch named with --s3-batch=<batch> (the acceptance run); None: the S3 checks are not run here
V011_SRC = {'test_lib.py': '83a02ebd34c3616e0778dc793eeb7fbd3057e1cb272f742d12ab003a344bf8de', 'b_L.py': '815ea73012a5f86e44f95874d7f9cdd3575a04e025c2f03c74327446e8a9ee12'}      # V0.11's files, pinned: 'their source unchanged'
SERIES = ('goal_feasibility_series.pkl', 'eb85bd36760bc69364a90e52c80bf6e202bcf1b35844af8382806cf903e79361', 'extra/goal_feasibility/out/series.pkl')      # (name under cache/ref, SHA-256, V0.11's path below lib.SCRATCH): A2
NOTE = ('btc_daily_close.csv', '5db3c0cbd8341e7155c388d946b5fd1be80ad50a2ef3c34070ac240da16e80c3', 'extra/crash_tail_model/out/btc_daily_close.csv')            # A5's third close definition
NEW_ENTRY = 'lib_engine.harvest_port'                                 # the guarded entry point that L2-23 added

@contextlib.contextmanager
def patched(obj, name, value):
    """obj.name = value inside the block; an attribute that was not there (lib.SCRATCH) is removed again"""
    has = name in vars(obj); old = vars(obj).get(name); setattr(obj, name, value)
    try: yield
    finally:
        if has: setattr(obj, name, old)
        else: delattr(obj, name)

def stored(name): return json.load(open(os.path.join(OUT11, 'L', name), encoding='utf-8'))


# ===================================================================================================================== V0.11's code, unchanged
class GuardedPandas:
    """pandas for V0.11's check functions: the same module, except that read_csv and read_pickle drop the rows dated 2025-12-09 or later
    before the caller sees them, unless the vault is open for the file (lib.s3_allowed). V0.11's checks read five stored files directly,
    past lib's loaders; D-V12-L2-1 item 4 asks every real-data access of the tests to do one or the other. A file without a rule here is
    refused while the vault is closed."""
    def __getattr__(self, n): return getattr(pd, n)
    @staticmethod
    def _cut(path, x):
        if lib.s3_allowed(path): return x
        n = os.path.basename(path); lim = lib.S3[0].tz_localize(None)
        if n == 'rv.csv': return x[x.day < l2t.S3_DAY]                                          # epoch days
        if n == 'cm_btc.csv': return x[pd.to_datetime(x['time']) < lim]
        if n == 'series.pkl': return {k: lib.s3_cut(v, n, src=(path,)) for k, v in x.items()}   # frames by UTC day
        if n == 'btc_daily_close.csv': return lib.s3_cut(x, n, src=(path,))                     # a tz-naive daily index
        if n == 'power.csv': return x                                                           # V0.11's power table: no dated row
        raise lib.S3Refused(f'{n}: no rule to cut this file before S3, and no vault is open')
    def read_csv(self, path, **k): return self._cut(path, pd.read_csv(path, **k))
    def read_pickle(self, path, **k): return self._cut(path, pd.read_pickle(path, **k))

_T = {}
def v011():
    """V0.11's test_lib.py as a module on the V0.12 libs, loaded once: its source is the pinned file's, unchanged; only its global `pd` is
    the guarded reader. RuntimeError when a V0.11 file is not the pinned one."""
    if 'm' not in _T:
        for f, h in V011_SRC.items():
            if lib.sha256_file(os.path.join(l2t.V011, f)) != h: raise RuntimeError(f'research_V0.11/{f} is not the pinned file')
        with contextlib.redirect_stdout(io.StringIO()): m = l2t.load_v011_module('test_lib.py', 'v011_test_lib_k2')
        m.pd = GuardedPandas(); _T['m'] = m
    return _T['m']

def b_l_functions():
    """(capture, l1) of research_V0.11/b_L.py from its source, in a namespace that holds its ERAS constant, the V0.12 lib and the guarded
    reader; the module itself is not imported (its import makes an out/L folder)"""
    tree = ast.parse(open(os.path.join(l2t.V011, 'b_L.py'), encoding='utf-8').read())
    eras = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'ERAS' for t in n.targets))
    ns = dict(lib=lib, os=os, ERAS=eras); cap = l2t.v011_func('b_L.py', 'capture', ns); g = cap.__globals__; g['pd'] = GuardedPandas(); g['np'] = np
    g2 = dict(g, capture=cap); fn = l2t.v011_func('b_L.py', 'l1', g2); fn.__globals__['pd'] = GuardedPandas(); return cap, fn

@contextlib.contextmanager
def scratch(*files):
    """lib.SCRATCH as a throw-away folder: V0.11's rL folder and links to the pinned byte copies under cache/ref (a link, so that the S3
    guard still sees a real file); removed afterwards. FileNotFoundError when a reference is not on this machine."""
    os.makedirs(TMPK, exist_ok=True); d = tempfile.mkdtemp(prefix='scratch_', dir=TMPK); os.makedirs(os.path.join(d, 'rL'))
    try:
        for name, sha, rel in files:
            src = l2t.stored_ref(name, sha); p = os.path.join(d, rel); os.makedirs(os.path.dirname(p), exist_ok=True); os.symlink(src, p)
        with patched(lib, 'SCRATCH', d): yield d
    finally: shutil.rmtree(d, ignore_errors=True)


# ===================================================================================================================== comparison with V0.11's stored record
SKIP = ('seconds', 'trace', 'key')
def leaves(x, p=''):
    """{path: value} of a nested record (dicts and lists), through JSON as V0.11 stored it"""
    if isinstance(x, dict): return {k2: v2 for k, v in x.items() if k not in SKIP for k2, v2 in leaves(v, f'{p}/{k}').items()}
    if isinstance(x, list): return {k2: v2 for i, v in enumerate(x) for k2, v2 in leaves(v, f'{p}/{i}').items()}
    return {p: _plain(x)}
def _plain(v):
    """V0.11 wrote its records with json.dump(default=str), which turned numpy booleans and integers into text: back to their values"""
    if not isinstance(v, str): return v
    if v in ('True', 'False'): return v == 'True'
    return int(v) if v.lstrip('-').isdigit() else v
def as_json(x): return json.loads(json.dumps(x, default=lambda v: v.item() if isinstance(v, np.generic) else str(v)))
def compare(new, old, keep=lambda k: True):
    """(same fields, numbers compared, the largest |difference| (NaN equal to NaN), other values compared, how many of those differ)"""
    a, b = ({k: v for k, v in leaves(as_json(x)).items() if keep(k)} for x in (new, old)); both = sorted(set(a) & set(b)); num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    d = [0. if a[k] == b[k] or (a[k] != a[k] and b[k] != b[k]) else abs(a[k] - b[k]) for k in both if num(a[k]) and num(b[k])]; d = [math.inf if v != v else v for v in d]
    oth = [k for k in both if not (num(a[k]) and num(b[k]))]
    return dict(same_fields=set(a) == set(b), numbers=len(d), max_diff=max(d, default=0.), others=len(oth), others_differ=sum(a[k] != b[k] for k in oth))
def shown(c): return (f"against V0.11's stored record (shown, not a criterion): {c['numbers']} numbers, max |difference| {c['max_diff']:.1e}; {c['others_differ']} of {c['others']} other values differ")


# ===================================================================================================================== the harness: registration
CODE = [os.path.join(lib.HERE, f) for f in ('lib.py', 'lib_engine.py', 'lib_stats.py', 'lib_power.py')] + [os.path.abspath(__file__), os.path.join(l2t.T_DIR, 'l2t.py')] + [os.path.join(l2t.V011, f) for f in V011_SRC]
def registered(cid, window, fn):
    """register the check as a deterministic key of L2 in the register in use, before it runs (section 3's id, the pinned-hash check), run
    fn(key) -> (ok, detail, count), and write its outcome line under the key. An exception leaves the line 'failed' and goes on up."""
    run = lib.begin_run('deterministic', f"L2 K2 {cid}: {OWN.get(cid, V011_CHECK)} (D-V12-L2-13; a regression, not a hypothesis test)", dict(item='K2', check=cid, reading='D-V12-L2-13'),
                        window, CODE, prereg=lib.prereg_id('3'), kind='test')
    KEYS[cid] = run.key
    try: ok, det, n = fn(run.key)
    except BaseException as e: run.done('failed', note=f'{type(e).__name__}'); raise
    how = 'the function of tests_l2/test_r1.py; result' if cid in OWN else "V0.11's own function(s), source unchanged; result " + ('under the recorded reading' if cid in ('A4', 'A6', 'A9') else 'as V0.11 wrote it')
    run.done('passed' if ok else 'failed', n=n, note=f'{how} {bool(ok)}')
    return ok, det
KEYS = {}
V011_CHECK = "V0.11's acceptance check under the repaired library"
OWN = {'A10b': "PREREG-2's own check (L2-3) under the repaired library"}

def acceptance_run(): return S3_BATCH[0] is not None and l2t.s3_gate(S3_BATCH[0]) is None

@contextlib.contextmanager
def register_in_use():
    """the real register in the acceptance run (a batch is named and may open S3 now), else a throw-away one"""
    if acceptance_run(): yield lib.register()
    else:
        with lib.temp_register() as REG: yield REG

def call(name, key):
    """V0.11's check `name` with its key; the functions print nothing, and what they return stays here"""
    T = v011(); T.KEY = key
    with contextlib.redirect_stdout(io.StringIO()), warnings.catch_warnings(): warnings.simplefilter('ignore', category=RuntimeWarning); return T.RES[name]()


# ===================================================================================================================== the checks without S3
def c_simple(name):
    def fn(key):
        r = call(name, key); return bool(r['ok']), f"V0.11's {name}: ok {r['ok']}; {shown(compare(r, stored('acceptance.json')[name]))}", None
    return fn

def a4_parts(r, key):
    """A4's parts from V0.11's own result and its fixed-b sub-check under both readings (D-V12-L2-4)"""
    x = LS.fixedb_t(np.random.default_rng(1).standard_normal(500), key=key)                    # the sub-check's own input (V0.11's seed 1)
    two = all(round(LS.kv_cv(.1, float(lv)), 2) == v['table_2dp'] and v['lib'] == round(LS.kv_cv(.1, float(lv)), 4) for lv, v in r['fixedb_bartlett_b01'].items()) and len(r['fixedb_bartlett_b01']) == 4
    return dict(families=r['fwer']['stepm'] <= .07 and r['fwer']['spa'] <= .07 and r['fwer']['mcs05'] <= .07, dm_sizes=r['dm']['size_h1'] <= .07 and r['dm']['size_h7'] <= .07, monte_carlo=bool(r['fixedb_mc_ok']),
                kaplan_meier=bool(r['km_ok']), polynomial_two_decimals=two), x['cv95'] == LS.kv_cv(.1, .95), x['cv95'] == LS.fixedb_cv(.95) and x['cv95_kv'] == LS.kv_cv(.1, .95), bool(r['fixedb_ok'])

def c_a4(key):
    r = call('A4', key); parts, written, adopted, theirs = a4_parts(r, key); NOTES['A4'] = (written, theirs)
    c = compare(r, stored('acceptance.json')['A4'], keep=lambda k: k.startswith(('/fwer', '/dm', '/km', '/sims', '/B')))
    return all(parts.values()) and adopted, (f"every part but the fixed-b critical value as V0.11 wrote it: {parts}; the fixed-b part under D-V12-L2-4: cv95 is the simulated value and cv95_kv the polynomial {adopted}; "
                                             f"the family, DM and Kaplan-Meier parts {shown(c)}"), r['sims']

def c_a6(key):
    """A6 with lib.HERE at research_V0.11 (its b_L.py is audited where it is) and lib.SCRATCH a throw-away folder. A6 registers its unit
    trial in its own throw-away register without a label, which V0.12's begin_run refuses: the harness adds label='exploratory' there,
    and notes the two keys it returns."""
    seen = []; orig = lib.Register.register
    def reg(self, family, name, config, window, *a, **k):
        if os.path.abspath(self.T.path) == os.path.abspath(lib.REGISTER): raise RuntimeError("A6's unit trial must stay in a throw-away register")
        if not k.get('prereg') and not k.get('label'): k['label'] = 'exploratory'
        out = orig(self, family, name, config, window, *a, **k); seen.append((out, [dict(r) for r in self.T.rows() if r.get('key') == out])); return out
    with scratch(), patched(lib, 'HERE', l2t.V011), patched(lib.Register, 'register', reg): r = call('A6', key)
    old = stored('acceptance.json')['A6']['guarded_entry_points']; now = set(r['guarded_entry_points']); k1, k2 = seen[0][0], seen[1][0]; row = seen[1][1]
    rerun = len(seen) == 2 and k2 == k1 + '|rerun1' and len(row) == 1 and row[0]['status'] == 'registered' and row[0]['kind'] == 'variant' and str(row[0].get('note', '')).startswith('rerun')
    points = set(old) <= now and now - set(old) == {NEW_ENTRY} and len(old) == 32
    rest = dict(refused_without_key=r['refused_without_key'], refused_unregistered_key=r['refused_unregistered_key'], ran_backtest=r['ran_backtest_after_register'], ran_forecast=r['ran_forecast_after_register'],
                bad_script_refused=r['audit']['bad'].startswith('refused'), good_script_passes=r['audit']['good'] == 'passed', b_L_passes=r['audit']['b_L.py'] == 'passed')
    NOTES['A6'] = dict(rerun=(bool(r['rerun_registered_again']), k2 == k1), points=(now == set(old), len(now), sorted(now - set(old))), ok=bool(r['ok']))
    return rerun and points and all(rest.values()), (f"every other part as V0.11 wrote it {rest}; the rerun's key is the base key with |rerun1 and is in the register as a rerun {rerun}; the guarded entry points are V0.11's "
                                                     f"{len(old)} and {NEW_ENTRY}, nothing else {points} ({len(now)})"), len(now)
NOTES = {}

def dsr_calls(paths, place=5):
    """every place in these files where the deflated Sharpe ratio, the function `dsr` (lib_stats.dsr, the snapshot's Trials.dsr), is called or used in another way, read on their syntax trees: [dict(file, line, col, ok, why)].
    A call is <anything>.dsr(...), dsr(...), or what is fetched by the text 'dsr' and called at once (getattr(x, 'dsr')(...), vars(x)['dsr'](...), x.get('dsr')(...)). It is ok when it shows a var_sr that is not None, by name or as its
    sixth argument (`place`, counted from 0; both functions have it there, and V0.11's own pattern counts five commas). A call with * or ** hides its arguments and is not ok, whatever else it passes.
    Every other use of the function is not ok, because the calls that follow from it are not followed: a second name (an assignment, :=, a class attribute, a default argument, an import with `as`), an argument, a list, functools.partial, an
    attribute that is set. So a call by a second name is not looked for, and the place that makes the second name is the row. Not seen: a name that is computed when the code runs, text that exec runs, the function taken by the text 'dsr' from a
    dictionary that is not called there and does not show that it holds a module's names (d = vars(x); f = d['dsr'], which looks like a table of numbers), and a second name that a file outside this list makes"""
    text = lambda n: n.value if isinstance(n, ast.Constant) else None; called = lambda n: getattr(n.func, 'id', getattr(n.func, 'attr', None)); by_text = lambda n: (isinstance(n, ast.Subscript) and text(n.slice) == 'dsr') or (isinstance(n, ast.Call) and 'dsr' in map(text, n.args))
    names_of = lambda n: getattr(n, 'attr', None) == '__dict__' or (isinstance(n, ast.Call) and called(n) in ('vars', 'globals', 'locals'))          # does the expression show that it is the dictionary of a module's names?
    def the_function(n, here):
        """does the expression n give the function itself? here: the file defines the plain name dsr or imports it"""
        if isinstance(n, ast.Name): return n.id == 'dsr' and here and isinstance(n.ctx, ast.Load)
        if isinstance(n, ast.Attribute): return n.attr == 'dsr'
        return by_text(n) and (names_of(n.value) if isinstance(n, ast.Subscript) else called(n) in ('getattr', 'attrgetter', 'methodcaller', '__getattribute__') or names_of(getattr(n.func, 'value', None)))
    def verdict(n):
        if any(k.arg is None for k in n.keywords) or any(isinstance(x, ast.Starred) for x in n.args): return False, 'hides its arguments (* or **)'
        v = next((k.value for k in n.keywords if k.arg == 'var_sr'), n.args[place] if len(n.args) > place else None); by = 'by name' if any(k.arg == 'var_sr' for k in n.keywords) else f'as argument {place + 1}'
        return (False, 'no var_sr') if v is None else (False, f'var_sr {by} is None, the default') if isinstance(v, ast.Constant) and v.value is None else (True, f'var_sr {by}')
    rows = []
    for p in paths:
        ns = list(ast.walk(ast.parse(open(p, encoding='utf-8').read(), filename=p))); add = lambda n, ok, why: rows.append(dict(file=os.path.basename(p), line=n.lineno, col=n.col_offset, ok=ok, why=why)); seen = set()
        here = any((isinstance(n, ast.FunctionDef) and n.name == 'dsr') or (isinstance(n, ast.ImportFrom) and any(a.name in ('dsr', '*') for a in n.names)) for n in ns)
        for n in ns:
            if isinstance(n, ast.Call) and (the_function(n.func, here) or by_text(n.func) or getattr(n.func, 'id', None) == 'dsr'): seen.add(id(n.func)); add(n, *verdict(n))
            elif isinstance(n, ast.ImportFrom) and any(a.name == 'dsr' and a.asname not in (None, 'dsr') for a in n.names): add(n, False, 'the function is imported under a second name, and calls by that name are not followed')
        for n in ns:
            if the_function(n, here) and id(n) not in seen: add(n, False, 'the function gets a second name or is handed on, and the calls that follow are not seen')
    return sorted(rows, key=lambda r: (r['file'], r['line'], r['col']))

def c_a9(key):
    """A9: V0.11's two functions, source unchanged. Of A9_dsr's own result the scan of the calls is recorded as it is (A9-as-written); here the same rule is decided on the syntax trees of the files that its scan reads (D-V12-L2-25)"""
    r = call('A9_dsr', key); import inspect, lib_power as LP; keep = dict(vars(LP)); arms = list(LP.ARMS)
    try:
        with patched(lib, 'OUT', OUT11): p = call('A9_power_table', key)
    finally: LP.ARMS[:] = arms; LP.__dict__.update({k: v for k, v in keep.items() if k != 'ARMS'})
    files = v011().glob.glob(os.path.join(lib.HERE, '*.py')); C = dsr_calls(files); bad = [f"{c['file']}:{c['line']} {c['why']}" for c in C if not c['ok']]; NOTES['A9'] = (bool(r['ok']), r['calls'], r['calls_without_var_sr'])
    sixth = all(list(inspect.signature(f).parameters).index('var_sr') == 5 for f in (LS.dsr, lib.snap('trials').Trials.dsr))
    return bool(r['raises_without_var_sr'] and r['equals_trials_dsr'] and C and not bad and sixth and p['ok']), (
        f"A9_dsr: raises without var_sr {r['raises_without_var_sr']}, equals the snapshot's Trials.dsr {r['equals_trials_dsr']}; on the syntax trees of the {len(files)} files that its scan reads (research_V0.12/*.py) {len(C)} calls of dsr, by name "
        f"{sum(c['why'] == 'var_sr by name' for c in C)} and as the sixth argument {sum(c['why'] == 'var_sr as argument 6' for c in C)} (its place in both functions {sixth}), without var_sr, with hidden arguments or by a second name {bad} (D-V12-L2-25; the text pattern's own result is A9-as-written); "
        f"A9_power_table on V0.11's stored out/power.csv with V0.12's lib_power: ok {p['ok']} ({p['rows']} rows, {p['arms']} arms, missing {p['missing']}, hash as recorded {p['hash_ok']})"), p['rows']

def c_a10b(key):
    import test_r1
    ok, det = test_r1.a10b(); return ok, 'test_r1.a10b on the pinned day 2025-03-03: ' + det, 1

NO_S3 = (('stats_closed_forms', "the statistics' closed forms and worked examples (V0.11's validations beside A4)", ('synthetic', 'synthetic'), c_simple('stats_closed_forms')),
         ('A4', "size of the joint tests, DM-HLN size, fixed-b table, Kaplan-Meier (the fixed-b critical value under D-V12-L2-4)", ('synthetic', 'synthetic'), c_a4),
         ('A4_power_of_tests', 'the family tests detect a planted effect', ('synthetic', 'synthetic'), c_simple('A4_power_of_tests')),
         ('A6', "the trial wrapper refuses an unregistered call (the rerun's key and the entry points under D-V12-L2-13)", ('2025-01-01', '2025-12-08'), c_a6),
         ('A7', 'label closure of every walk-forward fit and scorer', ('synthetic', 'synthetic'), c_simple('A7')),
         ('A8', 'the snapshot: hashes, no module from outside it, app/ not on the path', ('snapshot', 'snapshot'), c_simple('A8')),
         ('A9', "dsr always with var_sr, read on the syntax tree (D-V12-L2-25); the power table's arms and hash, on V0.11's stored table (D-V12-L2-13)", ('stored', 'stored'), c_a9),
         ('A10b', "on the pinned day the replay venue's fill times differ from the send times by whole minutes", ('2025-03-03', '2025-03-03'), c_a10b))


# ===================================================================================================================== the S3 checks
def c_a1(key):
    r = call('A1', key); h = call('A1_value_percentile_hook', key); mx = max([c['max_rel'] for c in r['cases']] + [r['bid_mask_ones_vs_V7ns'], r['bid_mask_zeros_vs_v7z'], r['deposit_hook_vs_frozen_monthly']])
    return bool(r['ok'] and h['ok']), (f"A1: ok {r['ok']} ({len(r['cases'])} configurations, ledgers equal {all(c['ledger_equal'] for c in r['cases'])}; bid mask and deposit hook; largest relative difference {mx:.1e}); "
                                       f"A1_value_percentile_hook: ok {h['ok']} (max |E0 difference| {h['max_abs_E0_diff']:.1e})"), len(r['cases'])

def a1_first(key):
    """A1 without its second function, whose build reads every stored minute (refused with no vault open): for the dry run"""
    r = call('A1', key); return bool(r['ok']) and all(c['ledger_equal'] for c in r['cases']), f"{len(r['cases'])} configurations", len(r['cases'])

def c_a2(key):
    with scratch(SERIES): r = call('A2', key)
    st = stored('acceptance.json')['A2']; n = (r['corr_85_fixed_n'], r['corr_85_price_n']); NOTES['A2'] = (n, (st['corr_85_fixed_n'], st['corr_85_price_n']))
    return bool(r['ok']) and r['series_pkl'].startswith('present'), (f"A2: ok {r['ok']} (CAGR within its tolerance {r['cagr_ok']}, MaxDD {r['maxdd_ok']}, the 85 USD correlation {r['corr_ok']} on {n[0]} days, the reference present "
                                                                     f"{r['series_pkl'].startswith('present')}); {shown(compare(r, st))}"), n[0]

def c_a2b(key):
    r = call('A2b', key); c = compare(r, stored('acceptance.json')['A2b']); NOTES['A2b'] = c
    return bool(r['ok']), f"A2b (V0.11 wrote it as a report, ok always): ok {r['ok']}; S0's first target day, spans and first model day {shown(c)}", c['numbers'] + c['others']

def c_a3(name):
    def fn(key):
        r = call(name, key); k = {'A3': ('common_days', 'max_abs_rel'), 'A3b': ('h1_n', 'h1_max_rel', 'h7_max_rel'), 'A3c': ('common_days', 'p99_abs_rel')}[name]; NOTES[name] = r[k[0]]
        return bool(r['ok']), f"{name}: ok {r['ok']} on {r[k[0]]:,} days ({', '.join(f'{x} {r[x]:.1e}' for x in k[1:])})", r[k[0]]
    return fn

def a5_study(key):
    """V0.11's L.1 study under the repaired library: the 85 and 1,000 USD V7ns paths (b_L.py read them from build_benchmarks' files; here
    they are run again), then b_L.l1 unchanged"""
    _, l1 = b_l_functions(); V = {c: LE.run('cex0', capital=c, start='2014-01-01', key=key, **LE.BENCH['V7ns'])['days'].value for c in (85., 1000.)}
    with scratch(NOTE), warnings.catch_warnings(): warnings.simplefilter('ignore', category=RuntimeWarning); return as_json(l1(V[85.], V[1000.]))

def a5_equal(L1):
    """(L1 equals both stored records, the detail): every field, count, boolean and number; L1_rerun.json's two extra fields (its key and
    its own comparison with the first run) are left out"""
    out = {}
    for f in ('L1.json', 'L1_rerun.json'): o = stored(f); same_first = o.pop('identical_to_first_run', True); o.pop('key', None); out[f] = dict(compare(L1, o), identical_to_first_run=same_first)
    ok = all(c['same_fields'] and c['max_diff'] == 0. and c['others_differ'] == 0 and c['identical_to_first_run'] is True for c in out.values()) and L1['closes'] == ['engine', 'utc0', 'note_file']
    return ok, '; '.join(f"{f}: same fields {c['same_fields']}, {c['numbers']} numbers with max |difference| {c['max_diff']:.1e}, {c['others_differ']} of {c['others']} other values differ" for f, c in out.items())

def c_a5(key):
    L1 = a5_study(key); ok, det = a5_equal(L1)
    return ok, f"V0.11's L.1 study recomputed under the repaired library equals its stored record {ok}: {det}", len(leaves(L1))

def c_a10(key):
    r = call('A10', key); return bool(r['ok']), (f"A10: ok {r['ok']} (bid and ask identical {r['bid_ask_identical']}, every quote minute covered {r['covered'] == r['quote_minutes']}, the pad {r['pre_quote_pad_ok']}, the venue accepts "
                                                 f"{r['venue_accepts']}); quote minutes as V0.11 stored them {r['quote_minutes'] == stored('acceptance.json')['A10']['quote_minutes']}"), r['quote_minutes']

A_SPAN = ('2014-01-01', '2026-12-08')
S3_CHECKS = (('A1', "the engine's hooks are neutral (both functions: the hooks, and the value-percentile patch)", A_SPAN, c_a1), ('A2', "V7ns reproduces the charter's numbers; the 85 USD correlation", A_SPAN, c_a2),
             ('A2b', 'the S0 warm-up', ('2011-08-18', '2026-12-08'), c_a2b), ('A3', "daily RV against the bot's own rv.csv", ('2011-08-18', '2026-12-08'), c_a3('A3')), ('A3b', "the HAR port equals the snapshot's magnitude.walk", ('2011-08-18', '2026-12-08'), c_a3('A3b')),
             ('A3c', "RV5 against the store's 5-minute frame", ('2011-08-18', '2026-12-08'), c_a3('A3c')), ('A5', "V0.11's L.1 study, as an identity with its stored record (D-V12-L2-13)", A_SPAN, c_a5), ('A10', 'the synthetic replay book on the whole quote span', ('2024-09-29', '2026-12-09'), c_a10))

def data_here():
    """(the real store, the engine inputs, the data folder and the two reference files are on this machine, what is missing)"""
    H = lib.snap('histstore') if l2t.snapshot_ready('venue') else None
    need = [H.path_of(lib.ROOT) if H else os.path.join(lib.SNAP, 'histstore.py'), os.path.join(lib.ROOT, 'data', 'research_cache', 'rv.csv')] + [os.path.join(lib.REAL_CACHE, 'ref', x[0]) for x in (SERIES, NOTE)]
    miss = [os.path.relpath(p, l2t.ROOT) for p in need if not os.path.isfile(p)] + [f for f in LE.ENGINE_INPUT_SHA if not any(os.path.isfile(os.path.join(d, f)) for d in (lib.CACHE, LE.V011_CACHE))]
    return not miss, f'not on this machine: {miss} (data/ and the cache folders are not in the repository)'

def t_dry(R):
    """K2-S3-dry: every S3 check's own code with no vault open"""
    H = lib.snap('histstore')
    def f():
        out = {}; st = stored('acceptance.json'); cdir = os.path.join(TMPK, 'dry_cache'); shutil.rmtree(cdir, ignore_errors=True); os.makedirs(cdir)
        def go(cid, fn):
            try: ok, _, n = fn(REG_KEY); out[cid] = ('ran', bool(ok), n)
            except lib.S3Refused: out[cid] = ('S3Refused', None, None)
        with lib.temp_register() as REG, l2t.counted(H.Store, 'm1', 'alt', 'bars', 'last_min', 'frame') as calls:
            REG_KEY = REG.register('deterministic', 'K2 dry run', dict(t='dry'), None, [], label='exploratory'); LE.inputs()
            go('A1', a1_first); go('A1, the second function', lambda k: (call('A1_value_percentile_hook', k)['ok'], '', None)); go('A2', c_a2); go('A2b', c_a2b)
            with patched(lib, 'CACHE', cdir):
                go('A3', c_a3('A3')); go('A3b', c_a3('A3b')); go('A3c', c_a3('A3c'))
                frame0, quotes0, book0 = lib.frame, lib.cex_quotes, lib.replay_book; z = '2025-12-09'                 # the same functions with their windowless requests ended before S3
                with patched(lib, 'frame', lambda name, day0=None, day1=None, **k: frame0(name, day0, day1 or z, **k)): go('A3c to 2025-12-08', c_a3('A3c'))
            L1 = a5_study(REG_KEY); go('A10', c_a10)
            with patched(lib, 'cex_quotes', lambda day0=None, day1=None, **k: quotes0(day0, day1 or z, **k)), patched(lib, 'replay_book', lambda a, b, **k: book0(a, min(b, z), **k)): go('A10 to 2025-12-08', c_a10)
            # A1's second function (added by the acceptance step): reduced_inputs' rebuild on minutes and on-chain rows cut before S3 by the frozen build's own cut, beside the cut inputs; the store's guard stays closed
            V = LE.W7.V; build0, minutes0, base = V.build, lib.minutes, LE.inputs()
            with patched(V, 'build', lambda hist, latest, cm, cut=None, tfs=(): build0(hist, latest, cm, z, tfs)), patched(lib, 'minutes', lambda *a, **k: minutes0(None, z)), patched(LE, 'inputs', lambda: base), patched(LE, '_vault', lambda: 'dry run'):
                go('A1, the second function to 2025-12-08', lambda k: (call('A1_value_percentile_hook', k)['ok'], '', None))
        shutil.rmtree(cdir, ignore_errors=True)
        ran = {k: v[1] for k, v in out.items() if v[0] == 'ran'}; refused_ = sorted(k for k, v in out.items() if v[0] == 'S3Refused')
        n2, s2 = NOTES['A2']; fewer = dict(A2=[b - a for a, b in zip(n2, s2)], A3=st['A3']['common_days'] - NOTES['A3'], A3b=st['A3b']['h1_n'] - NOTES['A3b'], A3c=st['A3c']['common_days'] - NOTES['A3c'])
        # A5 on the days before S3: the same fields as the stored record, and the same episode counts in every era that ended long before S3
        o = stored('L1.json'); early = [k for k in o['eras'] if k.split('|')[2] in ('2014-17', '2018-21', '2022-23', 'S1')]; a5 = set(leaves(L1)) == set(leaves(o)) and all(L1['eras'][k] == o['eras'][k] for k in early) and len(early) == 48
        full = a5_equal(o)[0]; ch = as_json(o); k_ = sorted(ch['capture'])[0]; ch['capture'][k_]['median_capture'] += 1e-12; wrong = not a5_equal(ch)[0] and not a5_equal(L1)[0]
        # every request that reached the snapshot's Store names its last day (exclusive), at or before 2025-12-09; no last_min
        at = {'m1': 1, 'alt': 2, 'frame': 2}; ends = [c[1][at[c[0]]] if c[0] in at and len(c[1]) > at[c[0]] else ('minute', c[1][2] if len(c[1]) > 2 else None) if c[0] == 'bars' else None for c in calls]
        late = [e for e in ends if e is None or (isinstance(e, tuple) and (e[1] is None or e[1] > l2t.S3_DAY * 1440)) or (not isinstance(e, tuple) and int(e) > l2t.S3_DAY)]; days = [int(e) for e in ends if e is not None and not isinstance(e, tuple)]
        ok = (all(ran.values()) and sorted(ran) == ['A1', 'A1, the second function to 2025-12-08', 'A10 to 2025-12-08', 'A2', 'A2b', 'A3', 'A3b', 'A3c to 2025-12-08'] and refused_ == ['A1, the second function', 'A10', 'A3c'] and fewer == dict(A2=[365, 365], A3=365, A3b=365, A3c=365)
              and NOTES['A2b']['max_diff'] == 0. and NOTES['A2b']['others_differ'] == 0
              and a5 and full and wrong and not late and lib.s3_batch() is None)
        return ok, (f"no vault open: {sorted(ran)} run on the days to 2025-12-08 and hold by V0.11's own rules {ran}; {refused_} ask for S3 and are refused before anything is read; days fewer than V0.11's stored counts {fewer}; A2b's fields equal "
                    f"the stored ones {NOTES['A2b']['max_diff'] == 0. and NOTES['A2b']['others_differ'] == 0}; A5's study runs, with the fields of the stored record and its {len(early)} episode counts of 2014-2023 {a5}; its comparison accepts the "
                    f"stored record itself {full} and refuses a value moved by 1e-12 and the study without S3 {wrong}; requests that reached the snapshot's Store: {len(calls)}, the last day asked for {max(days, default=None)} "
                    f"(2025-12-09, exclusive), none into S3 or without an end {not late} {late[:3] if late else ''}")
    here, why = data_here(); desc = "the code of K2's eight S3 checks is verified before its one real run: with no vault open it reads no S3 row"
    if here: R.run('K2-S3-dry', desc, f)
    else: R.deferred('K2-S3-dry', desc, why)

def t_source(R):
    def f():
        T = v011(); src = open(os.path.join(l2t.V011, 'test_lib.py'), encoding='utf-8').read(); tree = ast.parse(src); marked = [n.name for n in tree.body if isinstance(n, ast.FunctionDef) and any(ast.unparse(d) == 'check' for d in n.decorator_list)]
        import inspect
        same = all(inspect.getsource(T.RES[n]) == ast.get_source_segment(src, x) or inspect.getsource(T.RES[n]).strip().endswith(ast.get_source_segment(src, x)) for n in marked for x in tree.body if isinstance(x, ast.FunctionDef) and x.name == n)
        mine = {'stats_closed_forms', 'A4', 'A4_power_of_tests', 'A6', 'A7', 'A8', 'A9_dsr', 'A9_power_table', 'A1', 'A1_value_percentile_hook', 'A2', 'A2b', 'A3', 'A3b', 'A3c', 'A10'}
        rec = set(stored('acceptance.json')); ids = [x[0] for x in NO_S3 + S3_CHECKS]
        own = open(os.path.join(l2t.R12, 'L2_OWNER_SESSION.md'), encoding='utf-8').read(); dec = '**D-V12-L2-13 (K2: how V0.11' in own
        ok = same and set(marked) == set(T.RES) == mine == rec and len(ids) == len(set(ids)) == 16 and set(ids) - {'A10b', 'A5', 'A9'} == mine - {'A9_dsr', 'A9_power_table', 'A1_value_percentile_hook'} and {x[0] for x in S3_CHECKS} == {'A1', 'A2', 'A2b', 'A3', 'A3b', 'A3c', 'A5', 'A10'} and T.LS is LS and T.LE is LE and T.lib is lib and dec
        return ok, (f"research_V0.11/test_lib.py (pinned hash) loaded on the V0.12 libs; its {len(marked)} check functions have the file's own source {same}, are the {len(rec)} of V0.11's acceptance record {set(marked) == rec} and are all run here, "
                    f"with b_L.py's L.1 study as A5 and PREREG-2's own A10b (test_r1.a10b), under {len(ids)} lines of K2; the reading is D-V12-L2-13 in L2_OWNER_SESSION.md {dec}")
    R.run('K2-source', "K2 runs V0.11's own check functions, source unchanged, all of them", f)
    def g():
        d = os.path.join(TMPK, 'guard'); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); P = GuardedPandas(); days = pd.date_range('2025-12-06', periods=6, freq='D')
        iso = [str(x.date()) for x in days]; files = {'rv.csv': dict(day=[int(v) for v in lib.epoch_day(days)], rv=1.), 'cm_btc.csv': dict(time=iso, PriceUSD=1.), 'btc_daily_close.csv': dict(date=iso, c=1.), 'power.csv': dict(arm=list('abcdef')), 'other.csv': dict(x=[1])}
        for n, x in files.items(): pd.DataFrame(x).to_csv(os.path.join(d, n), index=False)
        pd.to_pickle({'V7ns': pd.DataFrame(dict(ret=np.arange(6.)), index=days.tz_localize('UTC'))}, os.path.join(d, 'series.pkl'))
        read = lambda: dict(rv=len(P.read_csv(os.path.join(d, 'rv.csv'))), cm=len(P.read_csv(os.path.join(d, 'cm_btc.csv'), parse_dates=['time'])), note=len(P.read_csv(os.path.join(d, 'btc_daily_close.csv'), index_col=0, parse_dates=True)),
                            series=len(P.read_pickle(os.path.join(d, 'series.pkl'))['V7ns']['ret']), power=len(P.read_csv(os.path.join(d, 'power.csv'))))
        closed = read()
        try: P.read_csv(os.path.join(d, 'other.csv')); unknown = 'read'
        except lib.S3Refused: unknown = 'S3Refused'
        with l2t.temp_vault('L2 test on synthetic files'): opened = read()
        attr = P.DataFrame is pd.DataFrame and P.concat is pd.concat; shutil.rmtree(d, ignore_errors=True)
        ok = closed == dict(rv=3, cm=3, note=3, series=3, power=6) and opened == dict(rv=6, cm=6, note=6, series=6, power=6) and unknown == 'S3Refused' and attr
        return ok, f"synthetic files with the names V0.11's checks read, rows from 2025-12-06 to 2025-12-11: rows given to V0.11's code with no vault open {closed}, under a throw-away vault line {opened}; a file without a rule {unknown}; every other pandas name is pandas' own {attr}"
    R.run('K2-guard', "V0.11's checks read stored files past lib's loaders: their reader drops the rows from 2025-12-09 unless the vault is open", g)

A9_PLANTS = (        # (what is planted, its source, the verdict of every row in the order of the text: file, line, column); LS is lib_stats, T the snapshot's Trials. TOO is planted beside each source that names planted_too
    ('without var_sr', 'LS.dsr(.1, 100, 5, 0., 3.)', [False]), ('with **kwargs', 'LS.dsr(.1, 100, 5, **kw)', [False]), ('with **kwargs beside var_sr', 'LS.dsr(.1, 100, 5, 0., 3., var_sr=v, **kw)', [False]), ('with *args', 'LS.dsr(*a)', [False]),
    ('var_sr last, after a nested bracket', 'T.dsr(x / math.sqrt(n), n, N, skew=0., kurt=3., var_sr=v)', [True]), ('a nested bracket and no var_sr', 'T.dsr(x / math.sqrt(n), n, N, skew=0., kurt=3.)', [False]),
    ('an alias, without', 'f = LS.dsr\nf(.1, 100, 5, 0., 3.)', [False]), ('an alias, with (its calls are not followed)', 'f = LS.dsr\nf(.1, 100, 5, 0., 3., var_sr=v)', [False]), ('an alias of an alias', 'f = LS.dsr\ng = f\ng(.1, 100, 5)', [False]),
    ('a local name inside a function', "def h():\n    q = lib.snap('trials').Trials.dsr\n    return q(.1, 100, 5)", [False]), ('imported under another name', 'from lib_stats import dsr as d\nd(.1, 100, 5, 0., 3.)', [False]), ('imported with *', 'from lib_stats import *\ndsr(.1, 100, 5, 0., 3.)', [False]),
    ('imported under its own name', 'from lib_stats import dsr\ndsr(.1, 100, 5, 0., 3., v)\ndsr(.1, 100, 5)\nf = dsr', [True, False, False]), ('an alias of another file', 'import planted_too as P\nP.e(.1, 100, 5)', [False]), ('imported from another file', 'from planted_too import e as z\nz(.1, 100, 5, 0., 3., v)', [False]),
    ('getattr', "getattr(LS, 'dsr')(.1, 100, 5)", [False]), ("the module's dictionary", "vars(LS)['dsr'](.1, 100, 5)", [False]), ('getattr, with', "getattr(LS, 'dsr')(.1, 100, 5, 0., 3., v)", [True]),
    ('as the sixth argument', "LS.dsr(m['sr'], m['n'], A['dsr'], m['skew'], m['kurt'], 1. / m['n'])", [True]), ('the sixth argument is None', 'LS.dsr(.1, 100, 5, 0., 3., None)', [False]), ('var_sr=None', 'T.dsr(.1, 100, 5, var_sr=None)', [False]), ('five arguments, the last with brackets and commas', 'LS.dsr(.1, 100, 5, 0., g(1, 2, 3))', [False]),
    ('functools.partial', 'functools.partial(LS.dsr, var_sr=v)', [False]), ('handed on as an argument', 'map(LS.dsr, xs)', [False]), ('a call without inside a call with', 'LS.dsr(LS.dsr(.1, 100, 5), 100, 5, 0., 3., v)', [True, False]), ('no call at all', "# LS.dsr(.1, 100, 5)\nx = 'LS.dsr(.1, 100, 5)'\narm(dsr=3)\nA.get('dsr'); A['dsr']", []),
    ('a class attribute', 'class K:\n    f = LS.dsr\nK.f(.1, 100, 5)', [False]), ('a class attribute, called by self', 'class K:\n    f = LS.dsr\n    def g(self): return self.f(.1, 100, 5)', [False]), ('imported in a class', 'class K:\n    from lib_stats import dsr as f\nK.f(.1, 100, 5)', [False]), (':= called at once', '(f := LS.dsr)(.1, 100, 5)', [False]),
    ("a second name of the alias's module", 'import planted_too as P\nQ = P\nQ.e(.1, 100, 5)', [False]), ("the alias's module from importlib", "P = importlib.import_module('planted_too')\nP.e(.1, 100, 5)", [False]), ('a second name of the module itself', 'Q = LS\nQ.dsr(.1, 100, 5)', [False]),
    ("vars().get", "vars(LS).get('dsr')(.1, 100, 5)", [False]), ("vars().get, kept", "f = vars(LS).get('dsr')\nf(.1, 100, 5)", [False]), ('__dict__.get', "LS.__dict__.get('dsr')(.1, 100, 5)", [False]), ('a kept dictionary, called at once', "d = vars(LS)\nd['dsr'](.1, 100, 5)\nd.get('dsr')(.1, 100, 5)", [False, False]),
    ('a default argument', 'def h(q=LS.dsr): return q(.1, 100, 5)', [False]), ('returned by a function', 'def h(): return LS.dsr\nh()(.1, 100, 5)', [False]), ('in a dictionary', "D = {'f': LS.dsr}\nD['f'](.1, 100, 5)", [False]), ('__call__', 'LS.dsr.__call__(.1, 100, 5)', [False]), ('attrgetter', "operator.attrgetter('dsr')(LS)(.1, 100, 5)", [False]))
TOO = 'import lib_stats as LS\ne = LS.dsr'
A9_ROW = ('without var_sr', 'with **kwargs', 'var_sr last, after a nested bracket', 'an alias, without', 'a local name inside a function', 'as the sixth argument', 'handed on as an argument', 'a class attribute', ':= called at once', "a second name of the alias's module", 'vars().get')      # these go through the whole row A9 too
def t_a9(R):
    def f():
        d = os.path.join(TMPK, 'a9'); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); real = v011().glob.glob(os.path.join(lib.HERE, '*.py')); q = os.path.join(d, 'planted.py'); too = os.path.join(d, 'planted_too.py'); wrong = {}; row = {}; keep = dict(NOTES)
        def plant(src):
            """the source, and TOO beside it if the source names it; returns the planted files"""
            fs = {q: src, **({too: TOO} if 'planted_too' in src else {})}
            for p in (q, too): (open(p, 'w', encoding='utf-8').write(fs[p] + '\n') if p in fs else os.path.exists(p) and os.remove(p))
            return list(fs)
        for nm, src, want in A9_PLANTS:
            got = [c['ok'] for c in dsr_calls(plant(src))]
            if got != want: wrong[nm] = got
        try:                                                                  # the row A9 itself on a copy of the folder's files, without and with one planted file; V0.11's function reads the same copy
            for x in real: shutil.copyfile(x, os.path.join(d, os.path.basename(x)))
            for p in (q, too): os.path.exists(p) and os.remove(p)
            with patched(lib, 'HERE', d):
                row['the files as they are'] = c_a9('no key: a planted copy')[0]; want = {'the files as they are': True}
                for nm, src, w in A9_PLANTS:
                    if nm in A9_ROW: plant(src); row[nm] = c_a9('no key: a planted copy')[0]; want[nm] = all(w)
        finally: NOTES.clear(); NOTES.update(keep); shutil.rmtree(d, ignore_errors=True)
        dec = "**Owner's session on D-V12-L2-25 (" in open(os.path.join(l2t.R12, 'L2_OWNER_SESSION.md'), encoding='utf-8').read()
        return not wrong and row == want and len(row) == len(A9_ROW) + 1 and dec, (f"{len(A9_PLANTS)} planted sources are read as they must be {not wrong} {wrong or ''}: {', '.join(nm for nm, _, _ in A9_PLANTS)}; the whole row A9 on a copy of the {len(real)} files, as they are and with one planted file: passes {row}; "
                                                   f"the decision is in L2_OWNER_SESSION.md {dec}")
    R.run('K2-A9-planted', "A9's reading on the syntax tree finds planted calls without var_sr, also where the text pattern cannot (D-V12-L2-25)", f)

def run_checks(R, no_s3, s3, here, why):
    """the checks without S3, then the S3 checks through l2t.run_s3, each registered before it runs in the register in use, and the check
    of those register lines"""
    with register_in_use():
        for cid, desc, window, fn in no_s3:
            if cid in ('A6', 'A10b') and not here: R.deferred(cid, desc, ("its backtest needs the engine inputs; " if cid == 'A6' else 'it replays a stored day; ') + why); continue
            R.run(cid, f"{OWN.get(cid, V011_CHECK)}: {desc}", lambda cid=cid, window=window, fn=fn: registered(cid, window, fn))
        if 'A4' in NOTES:
            w, theirs = NOTES['A4']
            R.record('A4-fixedb-as-written', "A4's fixed-b sub-check as V0.11 wrote it: fixedb_t's cv95 equals the polynomial kv_cv(0.1, 0.95)", lambda: (w and theirs, f"cv95 == kv_cv(0.1, 0.95) {w}, V0.11's own fixedb_ok {theirs}: since L2-13 cv95 is "
                     "the simulated value (D-V12-L2-4); the reading beside it is A4"))
        if 'A6' in NOTES:
            a = NOTES['A6']
            R.record('A6-rerun-as-written', "A6's rerun condition as V0.11 wrote it: registering the same run again returns the base key", lambda: (all(a['rerun']), f"V0.11's own rerun_registered_again {a['rerun'][0]}: L2-17's begin_run returns "
                     "<key>|rerun1 (D-V12-L2-13); the reading beside it is A6"))
            R.record('A6-entry-points-as-written', "A6's entry points as V0.11 wrote them: the guarded entry points are exactly V0.11's 32", lambda: (a['points'][0], f"{a['points'][1]} guarded entry points now, beyond V0.11's 32: {a['points'][2]} "
                     f"(L2-23); so V0.11's own ok of A6 is {a['ok']} (D-V12-L2-13); the reading beside it is A6"))
        if 'A9' in NOTES:
            ok9, n9, bad9 = NOTES['A9']
            R.record('A9-as-written', "A9's scan as V0.11 wrote it: in every .dsr( call the text up to the first closing bracket holds var_sr or five commas", lambda: (ok9, f"V0.11's own ok of A9_dsr {ok9}: of the {n9} places that its text pattern finds it "
                     f"reports {[x[0] for x in bad9]} as without var_sr; the pattern ends at the first closing bracket, also at one inside an argument (D-V12-L2-25); the reading beside it is A9"))
        for cid, desc, window, fn in s3:
            l2t.run_s3(R, cid, f"V0.11's acceptance check under the repaired library (S3 check): {desc}", lambda cid=cid, window=window, fn=fn: registered(cid, window, fn), S3_BATCH[0], state='ready' if here else 'absent', absent=why,
                       why="it runs once, in the final acceptance run, after lib.register().vault_open('L2 acceptance'), with --s3-batch='L2 acceptance' (D-V12-L2-13), and counts as one test in K; K2-S3-dry runs its code on the days before S3")
        if KEYS: t_registered(R, no_s3 + s3)

def t_path(R):
    """K2-path: the acceptance run's path (the real register, the opened vault, the eight S3 checks) on a copy of the register taken as the
    real one and with every check function replaced by a stub that reads nothing, so that the path is tried before its one real use"""
    def f():
        d = os.path.join(TMPK, 'path'); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); cp = os.path.join(d, 'trials.jsonl'); acc = l2t.S3_BATCHES[0]; lines_ = {lib.vault_line(b) for b in l2t.S3_BATCHES}
        real = open(lib.REGISTER, 'rb').read(); v = len(lib.v011_register_bytes()); open(cp, 'wb').write(real[:v] + b''.join(x for x in real[v:].splitlines(True) if json.loads(x).get('name') not in lines_))      # as before the acceptance step
        keep = (S3_BATCH[0], dict(KEYS), dict(NOTES)); saw = {}; out = {}
        def stub(cid, s3):
            def fn(key): saw[cid] = (lib.s3_batch(real=True), lib.register().known(key), os.path.abspath(lib.register().T.path) == cp); return cid != 'A3', 'a stub', 1
            return fn
        A = tuple((c, x, w, stub(c, False)) for c, x, w, _ in NO_S3); B = tuple((c, x, w, stub(c, True)) for c, x, w, _ in S3_CHECKS)
        try:
            with patched(lib, 'REGISTER', cp), patched(lib, '_REG', lib.Register(cp)):
                for nm, batch in (('no line yet', acc), ('open', acc), ('again after the run', acc), ('no batch', None)):
                    if nm == 'open': lib.register().vault_open(acc)
                    if nm == 'again after the run': lib.register().vault_close(acc)
                    KEYS.clear(); NOTES.clear(); saw.clear(); S3_BATCH[0] = batch; Q = Results('K2-path'); n0 = len(open(cp, 'rb').read().splitlines())
                    with contextlib.redirect_stdout(io.StringIO()): run_checks(Q, A, B, True, '')
                    out[nm] = dict(rows={r['id']: r['status'] for r in Q.rows}, added=len(open(cp, 'rb').read().splitlines()) - n0, saw=dict(saw))
        finally: S3_BATCH[0] = keep[0]; KEYS.clear(); KEYS.update(keep[1]); NOTES.clear(); NOTES.update(keep[2]); Results.LAST.pop('K2-path', None); lib.s3_close()
        tail = [json.loads(x) for x in open(cp, encoding='utf-8')][-34:]; shutil.rmtree(d, ignore_errors=True); a, b = [x[0] for x in NO_S3], [x[0] for x in S3_CHECKS]
        st = lambda nm, ids: {out[nm]['rows'].get(i) for i in ids}
        shut = all(st(nm, b) == {'FAIL'} and st(nm, a) == {'PASS'} and out[nm]['added'] == 0 and not set(out[nm]['saw']) & set(b) for nm in ('no line yet', 'again after the run'))          # nothing run, nothing written to the real register
        opened = (st('open', a) == {'PASS'} and out['open']['rows']['A3'] == 'FAIL' and {out['open']['rows'][i] for i in b if i != 'A3'} == {'PASS'} and out['open']['rows']['K2-registered'] == 'FAIL' and out['open']['added'] == 2 * (len(a) + len(b))
                  and all(out['open']['saw'][i] == (acc, True, True) for i in b) and all(out['open']['saw'][i] == (None, True, True) for i in a))
        none = st('no batch', b) == {'DEFERRED'} and st('no batch', a) == {'PASS'} and out['no batch']['added'] == 0 and out['no batch']['rows']['K2-registered'] == 'PASS'
        keys = [r for r in tail if r.get('family') == 'deterministic']; failed = [r['name'].split(':')[0] for r in keys if r['status'] == 'failed'] == ['L2 K2 A3']
        ok = shut and opened and none and failed and lib.s3_batch() is None and open(lib.REGISTER, 'rb').read() == real
        return ok, (f"a copy of the register taken as the real one, every check function a stub that reads nothing. Without the batch's line, and again once the line is marked as used, the eight S3 checks fail without running and the real register "
                    f"gets no line {shut}. With the line open: each S3 check runs with the vault open for {acc!r} and its key already registered in the real register, the others with the vault closed; {out['open']['added']} lines, one "
                    f"registration and one outcome each; a stub that fails is written 'failed' and turns its line and K2-registered to FAIL {opened} {failed}. Without a batch the S3 checks are DEFERRED and a throw-away register is used {none}; "
                    f"the real register is untouched {open(lib.REGISTER, 'rb').read() == real}")
    R.run('K2-path', "the acceptance run's path of this file is tried before its one real use: the real register, the opened vault, the used mark", f)

def t_registered(R, checks):
    def f():
        T = lib.register().T; out = {}
        for cid, key in KEYS.items():
            rows = [r for r in T.rows() if r.get('key') == key]; out[cid] = [r['status'] for r in rows] == ['registered', 'passed'] and rows[0]['family'] == 'deterministic' and rows[0]['kind'] in ('test', 'variant') and rows[0].get('prereg') == lib.prereg_id('3') and rows[0]['label'] == 'confirmatory'
        real = os.path.abspath(T.path) == os.path.abspath(lib.REGISTER)
        ran = {r['id'] for r in R.rows if r['status'] in ('PASS', 'FAIL') and r['id'] in {x[0] for x in checks} and not r['detail'].startswith('not run')}
        return all(out.values()) and set(out) == ran and real == acceptance_run() and T.count('deterministic') >= len(out), (
            f"{len(out)} checks, each with one registration line before it ran and its outcome line under the same deterministic key, with the id of section 3 and the pinned-hash check {out}; the register in use is "
            f"{'the real one (the acceptance run)' if real else 'a throw-away one (a development run)'}")
    R.run('K2-registered', 'each check is registered once, before it runs, as a deterministic key of L2 (D-V12-L2-13 item 1)', f)


def main(argv=()):
    """every check, or a development run on some of them (-k=<id>,<id> only these; -x=<id>,<id> without these; saved under another name).
    --s3-batch=<batch> is the acceptance run's switch: the eight S3 checks run under that batch's registered vault opening, and every
    check is registered in the real register; without it the S3 checks are not run here."""
    S3_BATCH[0] = l2t.s3_batch_arg(argv); KEYS.clear(); NOTES.clear()
    only = [x for a in argv if a.startswith('-k=') for x in a[3:].split(',') if x]; skip = [x for a in argv if a.startswith('-x=') for x in a[3:].split(',') if x]
    R = Results('K2', only=only, skip=skip); os.makedirs(TMPK, exist_ok=True)
    if not l2t.snapshot_ready('venue'): R.deferred('K2', 'A1 to A10 under the repaired library', 'needs the V0.12 snapshot (L2-16)'); R.save('test_k2_partial'); return R.exit_code()
    t_source(R); t_a9(R); here, why = data_here(); t_path(R); t_dry(R); run_checks(R, NO_S3, S3_CHECKS, here, why)
    R.save('test_k2' if not (only or skip) else 'test_k2_partial')
    return R.exit_code()

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
