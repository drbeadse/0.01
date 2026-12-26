"""Batch L2, sub-batch R4 (PREREG-2 section 3): engine and harvest repairs. The acceptance tests of L2-14 (two named minimum-order rules,
min10 and cexmin, and A2 reproduced with them), L2-15 (bench(capital, start) per window and the capped-account construction), L2-21 (the
one flow-neutral sleeve return and the matched twin on the same base), L2-22 (lib.r3_gate with registry.r3_remark's arithmetic from the
snapshot) and L2-23 (the harvest port with rest memory), each as the L2.1 table writes it, and the four-resolution tests of the
time-indexed functions these items add (L2-19; run by test_l2_19's meta-check too).

Run: python3 -I tests_l2/test_r4.py [L2-14 L2-15 L2-21 L2-22 L2-23] [four] [--s3-batch=<batch>]   (from research_V0.12; no network, no git).

L2-23 and the owner-session decision D-V12-L2-2 (L2_OWNER_SESSION.md). PREREG-2's test (b), 'with rest memory the port equals
hvgate.step(rest=...) lot for lot on synthetic bars that never trigger the taker branch, the volume cap, a sell and a buy in the same bar,
or a re-price within the fill bar', does not hold as written: hvgate.step differs from section 7's element 3 in two more places, both in
its own code. E1: after a fill it places the next level only at its next step, so that level can fill from the second bar after the
fill (the port's next level, set at the close of the fill bar, rests from the next bar). E2: it sizes a lot (W / N) at the step's own
close also when no sell happened in the step (the port sizes at the close of b-1). The port follows section 7 and is unchanged. This
file records both results, as 2.14 and the decision require:
  * L2-23b-as-written: the equality as PREREG writes it, on bars that avoid only the four listed cases. Its line has the status
    RECORDED: it prints whether the equality holds, the number of paths tried and the cause of the first difference. It is neither a
    PASS nor a FAIL of this file, it is never replaced, and the acceptance record lists L2-23 among the checks that do not hold as
    written;
  * the adopted reading (a counted variant): L2-23b-adopted, the equality on bars that avoid six cases (the four, E1 and E2); L2-23c, one
    fixture per case (six) with the expected values of elements 3, 5 and 6 of section 7; L2-23d, equality with
    lib_engine.harvest_engine with rest memory off; the four-resolution test of the port. L2-23-K1 passes only if every part holds.

S3 (owner-session decision D-V12-L2-1; L2 fix round of R4). No check of this file computes on a row dated 2025-12-09 or later unless
the acceptance run names its batch:
  * the engine-input cache is pinned by hash and never rebuilt (R4-inputs); lib_engine.inputs() cuts it at the end of S2 on the engine's
    clock before anything is computed (the bar stamped 2025-12-09 00:00 closes engine day 2025-12-08 and is the last one kept,
    D-V12-L2-9); every engine path here also names its end, at or before 2025-12-08, except the frozen engine's own runs (it has no end
    hook) and one probe of R4-cut, which run to the end of the cut inputs, 2025-12-08;
  * every stored V0.11 artefact this file loads (the stored benchmark paths, A2's reference series) holds rows after 2025-12-08; each is
    cut on load by lib's own guard functions (lib_engine._cut_bench, lib.s3_cut) before anything is computed from it;
  * R4-cut is the test of the cut: the engine inputs' last bar and day, every engine path's last day and last ledger stamp, the rows
    each stored artefact kept, the refusals, and the cut functions on synthetic data that runs into S3;
  * one registered check needs S3 as written: A2's 85 USD correlation was computed by V0.11 on 4,724 days, 365 of them in S3. L2-14c runs
    it on the days to 2025-12-08; L2-14c-S3, the same on A2's own window, runs only with --s3-batch=<batch>, through l2t.run_s3, the one
    gate of every S3 check: the batch must be one of l2t.S3_BATCHES (the acceptance run: 'L2 acceptance'; 'L2', the line of the
    repair-phase reads, is refused: finding B-4 of the re-check), and lib.s3_reads opens the vault for that one check and is refused
    unless the real register holds the batch's vault_open line. Without a batch L2-14c-S3 prints DEFERRED; L2-14c-S3-dry runs its code
    in every run with no vault open, on the days to 2025-12-08;
  * L2-22a and L2-22g compute on the stored row of research_8.1/r3.json, the bot's own published R3 record (an aggregate over
    2022-01-01..2026-11-08, not a dated row): PREREG-2's L2-22 registers this identity on 'a stored artefact', and the row cannot be cut.
    It is read as a fixture, not as an S3 read (D-V12-L2-11, for the owner to confirm); R3_ROW_BATCH below moves both checks behind a
    named vault opening in one place if the owner reads it otherwise.
Identity checks on stored artefacts print booleans, counts and maximum differences only (section 3, 'Rules'); no return, score or test
statistic of market data is printed.

Seeds (PREREG-2 2.8 and D-V12-L2-5): every fixture here is new, so every draw comes from the seed table: batch L2 (b = 1), a = the
item's number: seed 20261222 + 1000 + a (L2-21: 21, L2-22: 22, L2-23: 23), one SeedSequence child per fixture (rng_of(item, k)); the
checks of L2-14 and L2-15 draw nothing. No check of this file replays a value recorded before PREREG-2 with other seeds.
Development results go to cache/dev/tests_l2/test_r4.json; temporary files to cache/tmp/tests_l2/r4/."""
import sys; sys.dont_write_bytecode = True       # no __pycache__ in the research folder
import ast, contextlib, io, json, math, os, pickle, shutil, textwrap, time, warnings
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from l2t import *          # noqa: F401,F403  (lib, np, pd, Results, four_units, ...)
import l2t
import lib

TMP4 = os.path.join(l2t.TMPD, 'r4')
S2_END = '2025-12-08'
S3T = lib.S3[0]                      # 2025-12-09 00:00 UTC: the first S3 stamp; the 5-minute bar stamped so closes engine day 2025-12-08 (D-V12-L2-9)
V011_CACHE = os.path.join(l2t.V011, 'cache')
R3_FILE = os.path.join(l2t.ROOT, 'research_8.1', 'r3.json')
# L2 fix round of R4 (verifier finding on L2-14c; the class of V0.11 deviation D-L1, a reference kept in a session scratch folder):
# V0.11 A2's 85 USD reference, goal_feasibility's series.pkl, as a byte copy under research_V0.12/cache/ref with its SHA-256 pinned
# here and written beside it. A missing or changed file fails the check; there is no fall-back to another reference.
A2_REF = os.path.join(lib.REAL_CACHE, 'ref', 'goal_feasibility_series.pkl')
A2_REF_SHA = 'eb85bd36760bc69364a90e52c80bf6e202bcf1b35844af8382806cf903e79361'
R3_ROW_BATCH = None                  # None: the stored R3 row is a fixture (D-V12-L2-11). A batch name ('L2 acceptance'): L2-22a and L2-22g run only under that batch's open vault
S3_BATCH = [None]                    # the batch named with --s3-batch=<batch> (the acceptance run); None: the S3 check of this file is DEFERRED
RUNS = []                            # every engine path of this file: (label, last day, last ledger stamp, vault state): the test of the cut
CUTS = []                            # every stored artefact loaded: (label, rows loaded, rows kept, last day kept, last ledger stamp kept)

def seed_of(item): return 20261222 + 1000 * 1 + int(item)          # PREREG-2 2.8: b = 1 (L2), a = the item's number
def rng_of(item, k): return np.random.default_rng(np.random.SeedSequence(seed_of(item), spawn_key=(int(k),)))

def TS(x, unit, tz='UTC'):
    t = pd.Timestamp(x).as_unit(unit)
    return t.tz_localize(tz) if tz else t

def fresh(name):
    d = os.path.join(TMP4, name); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); return d

@contextlib.contextmanager
def patched(obj, name, value):
    old = getattr(obj, name); setattr(obj, name, value)
    try: yield
    finally: setattr(obj, name, old)

def LE():
    import lib_engine
    return lib_engine

def refused(fn, *exc):
    """the name of the exception fn() raises among `exc` (default ValueError), or None when it raises none of them"""
    try: fn()
    except (exc or (ValueError,)) as e: return type(e).__name__
    return None

def engine_files():
    """(every engine-input cache file is on this machine, in research_V0.12/cache or in research_V0.11/cache; the reason when not)"""
    E = LE(); miss = [f for f in E.ENGINE_INPUT_SHA if not (os.path.exists(os.path.join(lib.CACHE, f)) or os.path.exists(os.path.join(E.V011_CACHE, f)))]
    if not l2t.snapshot_ready('store'): return False, 'the V0.12 snapshot (L2-16) is not built'
    return not miss, ('' if not miss else f'the engine-input cache is not on this machine ({miss}: research_V0.12/cache and research_V0.11/cache are not in the repository)')

def rel(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    return float(np.nanmax(np.abs(a - b) / np.maximum(np.abs(b), 1e-300))) if len(a) else 0.

def ledger_cut(Lg, end=S2_END):
    """an engine ledger's rows up to the last bar of engine day `end` (the bar stamped end + 1 day 00:00)"""
    z = lib.T(end) + pd.Timedelta(days=1)
    return Lg[pd.DatetimeIndex(Lg.time) <= z].reset_index(drop=True)

def note_run(label, r):
    """record an engine path's last day and last ledger stamp for the test of the cut (R4-cut); returns the path"""
    L = r.get('L'); lt = pd.DatetimeIndex(L.time).max() if L is not None and len(L) else None
    RUNS.append((label, r['days'].index[-1], lt, lib.s3_batch())); return r

def erun(label, *a, **k):
    """lib_engine._run, the path recorded for the test of the cut"""
    return note_run(label, LE()._run(*a, **k))

def eclose(label, end):
    """lib_engine.engine_close up to a named end, recorded for the test of the cut"""
    c = LE().engine_close(end); RUNS.append((label, c.index[-1], None, lib.s3_batch())); return c

def v011_bench(nm, cap, ex='cex0'):
    """V0.11's stored 2014-start benchmark path (research_V0.11/cache, read-only) cut at the end of S2 before anything is computed from
    it: lib_engine._cut_bench, the S3 guard's own cut (the daily rows to 2025-12-08, the ledger rows to the bar stamped 2025-12-09 00:00,
    which closes that engine day). The file's later rows are loaded and dropped, never compared (D-V12-L2-1 item 3); the row counts
    before and after the cut go to the test of the cut (R4-cut)."""
    p = os.path.join(V011_CACHE, f'bench_{nm}_{int(cap)}_{ex}_2014-01-01.pkl')
    raw = pickle.load(open(p, 'rb')); n0 = len(raw['days']); st = LE()._cut_bench(raw); del raw
    L = st.get('L')
    CUTS.append((os.path.basename(p), n0, len(st['days']), st['days'].index[-1], pd.DatetimeIndex(L.time).max() if L is not None and len(L) else None))
    return st

def a2_reference():
    """V0.11 A2's 85 USD reference: the V7ns daily returns of goal_feasibility's series.pkl (A2_REF: the byte copy under cache/ref). The
    file must exist and match the pinned SHA-256 (and the hash file beside it) before the pickle is loaded: FileNotFoundError or
    RuntimeError otherwise, never another reference. Its rows from 2025-12-09 are cut before anything is computed from it (lib.s3_cut:
    the S3 guard's cut; with an open vault, the acceptance run's L2-14c-S3, the series is returned whole)."""
    if not os.path.isfile(A2_REF): raise FileNotFoundError(f"A2's reference is missing: {os.path.relpath(A2_REF, l2t.R12)} (a byte copy of goal_feasibility's series.pkl, SHA-256 {A2_REF_SHA[:16]}...)")
    if lib.sha256_file(A2_REF) != A2_REF_SHA: raise RuntimeError(f"A2's reference {os.path.relpath(A2_REF, l2t.R12)} does not match its pinned SHA-256: not loaded")
    side = lib.read_hash_file(A2_REF + '.sha256')
    if side.get(os.path.basename(A2_REF)) != A2_REF_SHA: raise RuntimeError("the hash file beside A2's reference does not hold the pinned SHA-256")
    raw = pd.read_pickle(A2_REF)['V7ns']['ret']; n0 = len(raw); ref = lib.s3_cut(raw, "A2's reference"); del raw
    CUTS.append((os.path.basename(A2_REF), n0, len(ref), ref.index[-1], None))
    return ref


# ===================================================================================================================== the engine inputs
def t_inputs(R):
    """R4-inputs: the engine-input cache is pinned, byte-identical to V0.11's and never rebuilt (owner-session decision D-V12-L2-1 item 5;
    L2 fix round of R4, verifier finding: l2_engine_inputs.py had rebuilt it from every stored minute, S3 included). Returns (the engine
    checks can run, the reason when not)."""
    desc = 'the engine-input cache is pinned by hash, byte-identical to V0.11\'s and never rebuilt (D-V12-L2-1 item 5)'
    ok, why = engine_files()
    if not ok: R.deferred('R4-inputs', desc, why); return False, why
    E = LE()
    def f():
        E.build_inputs()                 # checks the four files against their pinned SHA-256; copies a missing one byte for byte from V0.11's cache; builds nothing
        pins = all(lib.sha256_file(os.path.join(lib.CACHE, f_)) == h for f_, h in E.ENGINE_INPUT_SHA.items())
        v011 = [lib.sha256_file(os.path.join(E.V011_CACHE, f_)) == h for f_, h in E.ENGINE_INPUT_SHA.items() if os.path.exists(os.path.join(E.V011_CACHE, f_))]
        rebuild = refused(lambda: E.build_inputs(force=True), lib.S3Refused)
        calls = []                       # every build_inputs call of l2_engine_inputs.py: no positional argument, force absent or the literal False
        for nd in ast.walk(ast.parse(open(os.path.join(l2t.R12, 'l2_engine_inputs.py'), encoding='utf-8').read())):
            if isinstance(nd, ast.Call) and getattr(nd.func, 'attr', getattr(nd.func, 'id', None)) == 'build_inputs':
                calls.append(not nd.args and all(isinstance(k_.value, ast.Constant) and k_.value.value is False for k_ in nd.keywords))
        closed = lib.s3_batch() is None and E._vault() is None
        ok_ = pins and all(v011) and rebuild == 'S3Refused' and len(calls) >= 1 and all(calls) and closed
        return ok_, (f"cache/I.pkl, F.pkl, trips.pkl and funding_binance.csv match their pinned SHA-256 {pins}; {sum(v011)} of the {len(v011)} files present in research_V0.11/cache "
                     f"are byte-identical to them; lib_engine.build_inputs() builds nothing (a missing file is copied byte for byte from V0.11's cache) and a rebuild from the "
                     f"store is refused without an open vault: {rebuild}; l2_engine_inputs.py calls build_inputs {len(calls)} time(s), never with force {bool(calls) and all(calls)}; "
                     f"no vault is open in this process {closed}")
    return R.run('R4-inputs', desc, f), 'the engine-input check failed (R4-inputs)'


# ===================================================================================================================== L2-14
def a2_corr(ref, end, label):
    """A2's 85 USD comparison (research_V0.11/test_lib.py A2, with the named rules): the hooked engine at 85 USD with each minimum-order
    rule against the reference's daily returns from 2014-01-02. end: the last engine day run and compared; None: to the data end, A2's
    own window, which is possible only with an open vault (the acceptance run's L2-14c-S3). Returns {rule: (rule recorded, correlation,
    days, max |daily return difference|, last day compared)}."""
    out = {}
    for rule in ('cexmin', 'min10'):
        r85 = erun(f'{label} V7ns 85 {rule}', 'cex0', X={} if end is None else dict(end=end), short=0., no_rf=True, capital=85., min_rule=rule)
        q = r85['days'].value.pct_change()
        j = pd.concat([q.rename('a'), ref.rename('b')], axis=1).dropna(); j = j[j.index >= lib.T('2014-01-02')]
        if end is not None: j = j[j.index <= lib.T(end)]
        out[rule] = (r85['min_rule'], float(j.corr().iloc[0, 1]), int(len(j)), float(np.max(np.abs(j.a.values - j.b.values))), j.index[-1])
    return out

S3_DESC = "A2's 85 USD correlation 1.000000 on A2's own window (4,724 days from 2014-01-02, 365 of them in S3), as V0.11 wrote A2"

def t_l2_14(R, ready):
    E = LE()
    def a():
        X = E.min_rule_X
        ok = (X(85., 'min10') == dict(minabs=10., minbtc=0.) and X(85., 'cexmin') == dict(minabs=10., minbtc=.00026)
              and X(1000., 'fixed') == X(1000., 'min10') and X(85., 'price') == X(85., 'cexmin')
              and E.min_rule_name(85.) == 'cexmin' and E.min_rule_name(250.) == 'cexmin' and E.min_rule_name(1000.) == 'min10')
        try: X(85., 'fixedlot'); raised = False
        except ValueError: raised = True
        src = open(os.path.join(lib.HERE, 'lib_engine.py'), encoding='utf-8').read()
        cmt = 'V0.12 fix (L2-14; V0.11 deviation D-B10-24' in src
        return ok and raised and cmt, (f'min10 {X(85., "min10")}, cexmin {X(85., "cexmin")}; V0.11 names: fixed -> {E.min_rule_name(85., "fixed")}, '
                                       f'price -> {E.min_rule_name(85., "price")}; auto: 85 USD {E.min_rule_name(85.)}, 250 USD {E.min_rule_name(250.)}, '
                                       f'1,000 USD {E.min_rule_name(1000.)}; an unknown name raises {raised}; the fix names D-B10-24 {cmt}')
    R.run('L2-14a', 'two named minimum-order rules: min10 (the frozen engine\'s flat 10 USD) and cexmin (max(10 USD, 0.00026 BTC x price))', a)
    if not ready[0]:
        for c, d in (('L2-14b', 'A2 with min10 reproduces CAGR 71.44% and MaxDD -65.51% (out/L A2)'), ('L2-14c', "cexmin reproduces A2's 85 USD correlation 1.000000")):
            R.deferred(c, d, ready[1])
        return
    import lib_stats as LS
    def b():
        r = erun('L2-14b V7ns 1000 min10', 'cex0', X=dict(end=S2_END), short=0., no_rf=True, capital=1000., min_rule='min10')
        v = r['days'].value; v = v[(v.index >= lib.T('2014-01-01')) & (v.index <= lib.T(S2_END))]; x = v.pct_change().dropna()
        c, m = LS.cagr(x) * 100, LS.maxdd(x) * 100
        st = json.load(open(os.path.join(l2t.V011, 'out', 'L', 'acceptance.json'), encoding='utf-8'))['A2']
        dc, dm = abs(c - st['cagr']), abs(m - st['maxdd'])
        eq2c, eq2m = round(c, 2) == 71.44, round(m, 2) == -65.51
        tol = abs(c - 71.) <= 2. and abs(m + 65.5) <= 1.5
        ends = r['days'].index[-1] == lib.T(S2_END)
        return (r['min_rule'] == 'min10' and eq2c and eq2m and tol and ends,
                f"the result records rule {r['min_rule']}; CAGR equals the published 71.44% to 2 decimals: {eq2c}; MaxDD equals -65.51%: {eq2m}; within A2's "
                f"tolerances (71 +- 2, -65.5 +- 1.5): {tol}; |difference| to V0.11's stored A2 values (out/L/acceptance.json): CAGR {dc:.1e} points, MaxDD {dm:.1e} "
                f"points; the engine stopped at the end of S2 (A2's own window for these two numbers): {ends}")
    R.run('L2-14b', 'A2 with min10 reproduces CAGR 71.44% and MaxDD -65.51% (out/L A2), V7ns 2014-01-01..2025-12-08, 1,000 USD, cex0', b)
    def c():
        ref = a2_reference(); loaded = CUTS[-1]                 # raises when the reference is missing or changed: the check fails, it does not fall back
        out = a2_corr(ref, S2_END, 'L2-14c')
        cut = ref.index[-1] == lib.T(S2_END) and loaded[1] > loaded[2] and all(out[k][4] == lib.T(S2_END) for k in out)
        d = fresh('a2ref'); bad = os.path.join(d, os.path.basename(A2_REF)); open(bad, 'wb').write(b'not the pinned file')
        open(bad + '.sha256', 'w').write(f'{A2_REF_SHA}  {os.path.basename(A2_REF)}\n'); me = sys.modules[__name__]
        with patched(me, 'A2_REF', os.path.join(d, 'absent.pkl')): missing = refused(a2_reference, FileNotFoundError)
        with patched(me, 'A2_REF', bad): changed = refused(a2_reference, RuntimeError)
        ok = all(out[k][0] == k and round(out[k][1], 6) == 1.0 for k in out) and cut and missing == 'FileNotFoundError' and changed == 'RuntimeError'
        det = '; '.join(f'{k}: rule recorded {out[k][0]}, correlation 1.000000 to 6 decimals {round(out[k][1], 6) == 1.0} over {out[k][2]} days (to {S2_END}), '
                        f'max |daily return difference| {out[k][3]:.1e}' for k in out)
        return ok, (f"reference: goal_feasibility series.pkl (V0.11 A2's reference), the byte copy under cache/ref with its pinned SHA-256; {loaded[1]} rows loaded, "
                    f"{loaded[2]} kept: its rows from 2025-12-09 are cut before anything is computed {cut}; a missing reference fails with {missing} and a changed one with "
                    f"{changed} (no fall-back to another reference); {det}")
    R.run('L2-14c', "cexmin reproduces A2's 85 USD correlation 1.000000 (and min10 beside it, as A2 printed both), on the days to 2025-12-08", c)


A2_S3_DAYS = 365                     # the S3 days of A2's window (2025-12-09..2026-12-08): what L2-14c-S3 compares beyond L2-14c

def a2_s3():
    """L2-14c-S3's computation, A2's 85 USD comparison without an end: on A2's own window with an open vault (l2t.run_s3), and to
    2025-12-08 without one (the engine inputs and the reference are cut there: the dry run). Returns (every correlation 1.000000, {rule:
    (days compared, V0.11's stored count)}, the last day compared, the detail text)."""
    out = a2_corr(a2_reference(), None, 'L2-14c-S3')
    st = json.load(open(os.path.join(l2t.V011, 'out', 'L', 'acceptance.json'), encoding='utf-8'))['A2']
    n = {'cexmin': (out['cexmin'][2], st['corr_85_price_n']), 'min10': (out['min10'][2], st['corr_85_fixed_n'])}
    det = '; '.join(f'{k}: correlation 1.000000 to 6 decimals {round(out[k][1], 6) == 1.0} over {out[k][2]} days, max |daily return difference| {out[k][3]:.1e}' for k in out)
    return all(out[k][0] == k and round(out[k][1], 6) == 1.0 for k in out), n, max(v[4] for v in out.values()), det

def a2_as_written():
    """L2-14c-S3 as V0.11 wrote A2: the correlations and V0.11's own day counts"""
    corr, n, _, det = a2_s3(); n_ok = all(a == b for a, b in n.values())
    return corr and n_ok, f"{det}; the day counts equal V0.11's stored A2 ({n['cexmin'][1]} and {n['min10'][1]}) {n_ok}"

def t_s3(R, ready):
    """L2-14c-S3: the one check of this file that needs S3 as written; the last check of the file. It runs through l2t.run_s3, the gate of
    every S3 check: only when the acceptance run names a batch of l2t.S3_BATCHES (D-V12-L2-1 items 1, 2 and 4). L2-14c-S3-dry runs its
    code with no vault open (every run), so that it is verified before its one real run."""
    def dry():
        corr, n, last, det = a2_s3(); written = a2_as_written(); refused_ = {}
        for nm in ('L2', 'L2 acceptance (typo)', 'D3'):              # the names rule, with the computation replaced: nothing can be read even if the rule failed
            Q = Results('R4-s3-name-rule'); ran = []
            with contextlib.redirect_stdout(io.StringIO()): l2t.run_s3(Q, 'L2-14c-S3', S3_DESC, lambda: ran.append(1) or (True, ''), nm)
            refused_[nm] = [(r['status'], r['detail'].startswith('not run: --s3-batch=')) for r in Q.rows] == [('FAIL', True)] and not ran
        Results.LAST.pop('R4-s3-name-rule', None)
        pre = all(b - a == A2_S3_DAYS for a, b in n.values()) and last == lib.T(S2_END)
        return corr and pre and not written[0] and all(refused_.values()) and lib.s3_batch() is None, (
            f"with no vault open the check's own code compares the days to {last.date()} only: {det}; {A2_S3_DAYS} days fewer than V0.11's stored counts for both rules {pre}, so the check as "
            f"written does not pass here {not written[0]}; a batch name outside {list(l2t.S3_BATCHES)}, 'L2' among them, fails without running it {refused_}")
    if ready[0]: R.run('L2-14c-S3-dry', "the code of L2-14c-S3 is verified before its one real run: with no vault open it stops at 2025-12-08; another batch's name is refused", dry)
    else: R.deferred('L2-14c-S3-dry', 'the code of L2-14c-S3 with no vault open', ready[1])
    l2t.run_s3(R, 'L2-14c-S3', S3_DESC, a2_as_written, S3_BATCH[0], state='ready' if ready[0] else 'absent', absent=ready[1],
               why="it runs once, in the final acceptance run, after lib.register().vault_open('L2 acceptance'), with --s3-batch='L2 acceptance' (D-V12-L2-1 items 1, 2 and 4); "
                   "L2-14c above is the same comparison on the days to 2025-12-08. It is the same computation as K2's A2 and is counted once (D-V12-L2-13)")


# ===================================================================================================================== L2-15
def t_l2_15(R, ready):
    E = LE()
    def unit():
        rd = E.reset_dates('2014-01-01', S2_END, 'year'); rw = E.reset_dates('2014-01-01', S2_END, 'window'); r0 = E.reset_dates('2022-01-01', S2_END, 'year')
        ok = (len(rd) == 11 and rd[0] == lib.T('2015-01-01') and rd[-1] == lib.T('2025-01-01') and rw == [lib.T('2018-01-01'), lib.T('2022-01-01')]
              and r0 == [lib.T('2023-01-01'), lib.T('2024-01-01'), lib.T('2025-01-01')] and E.reset_dates('2014-01-01', S2_END, None) == [])
        k1 = E.bench_key('V7ns', 85., 'cex0', '2022-01-01', S2_END, None); k2 = E.bench_key('V7ns', 85., 'cex0', '2022-01-01', S2_END, 'year')
        ok = ok and k1 != k2 and 'cexmin' in k1 and E.WINDOW_BOUNDS['S2'] == ('2022-01-01', '2025-12-08') and E.WINDOW_BOUNDS['S1i'][0] == '2018-01-01'
        src = open(os.path.join(lib.HERE, 'lib_engine.py'), encoding='utf-8').read()
        cmt = 'V0.12 fix (L2-15; V0.11 deviation D-L18' in src and 'V0.12 (L2-15; V0.11 deviation D-L18' in src
        # last fix round (finding B-12 of the re-check): the first version kept the start's date and the whole dollars only, so two
        # different paths could share one file and the later one replaced the earlier
        K = lambda cap, st, **kk: E.bench_key('V7ns', cap, 'cex0', st, S2_END, None, 'min10', **kk); P = lambda cap: os.path.basename(E.bench_path('V7', cap, 'cex0', '2014-01-01'))
        keys = [K(cap, st) for cap in (42., 42.5) for st in ('2022-01-01', '2022-01-01 13:00', '2022-01-01 13:05')]
        first = lambda cap, st: f'benchw_V7ns_{int(cap)}_cex0_{lib.T(st).date()}_{S2_END}_none_min10'            # the first version's name
        names = len(set(keys)) == 6 and len({first(cap, st) for cap in (42., 42.5) for st in ('2022-01-01', '2022-01-01 13:00', '2022-01-01 13:05')}) == 1 and P(42.5) != P(42.)
        kept = K(85., '2022-01-01') == first(85., '2022-01-01') and K(85, lib.T('2022-01-01')) == first(85., '2022-01-01') and P(85.) == P(85) == 'bench_V7_85_cex0_2014-01-01.pkl'
        ok = ok and names and kept
        return ok and cmt, (f'year resets 2015..2025: {len(rd)}; window resets {[str(x.date()) for x in rw]}; from 2022: {[str(x.date()) for x in r0]}; keys distinct {k1 != k2}; the fix names D-L18 {cmt}; '
                            f'42 and 42.5 USD, and starts at 00:00, 13:00 and 13:05 of one day, give six file names (one in the first version) {names}; the names for whole dollars and dates are unchanged {kept}')
    R.run('L2-15-unit', 'reset dates (each year start or window start after the start), cache keys, window bounds of 2.3', unit)
    if not ready[0]:
        for c in ('L2-15a', 'L2-15b', 'L2-15c', 'L2-15d', 'L2-15e', 'L2-15f'): R.deferred(c, 'engine check', ready[1])
        return
    E.inputs()
    def a():
        res = []
        for nm, cap in (('V7ns', 85.), ('V7ns', 250.), ('V7ns', 1000.), ('v7z', 85.), ('v7q', 85.), ('V7', 1000.)):
            st = v011_bench(nm, cap)                           # V0.11's stored path, cut at 2025-12-08 on load (lib_engine._cut_bench)
            kw = {k: v for k, v in E.BENCH[nm].items() if v is not None}
            r = erun(f'L2-15a {nm} {int(cap)}', 'cex0', X=dict(end=S2_END), capital=cap, start='2014-01-01', min_rule='min10' if nm == 'V7' else 'auto', **kw)
            va = r['days'].value; vb = st['days'].value
            same_ix = va.index.equals(vb.index); d = rel(va.values, vb.values) if same_ix else np.inf
            leq = st['L'].reset_index(drop=True).equals(r['L'].reset_index(drop=True))
            res.append((nm, int(cap), same_ix, d, leq))
        ok = all(x[2] and x[3] == 0. and x[4] for x in res)
        return ok, '; '.join(f'{n} {c} USD: same days {s}, max rel. value difference {d:.1e}, ledger equal {l}' for n, c, s, d, l in res) + \
            ' (V0.11\'s V7 path came from the frozen engine: the hooked engine with min10 and both new hooks neutral equals it, an A1-type identity on a stored artefact)'
    R.run('L2-15a', 'the new hooks are neutral: the hooked engine reproduces V0.11\'s stored 2014-start benchmark paths exactly to 2025-12-08 (values and ledgers)', a)
    d4 = fresh('bench')
    def b():
        out = []; fro = []
        with lib.temp_register() as REG, patched(lib, 'CACHE', d4):
            key = REG.register('infrastructure', 'L2-15 window benchmarks (test_r4)', dict(t='r4'), ('2014-01-01', S2_END), [], kind='test', label='exploratory')
            for nm, cap, w in (('V7ns', 85., 'S2'), ('V7', 250., 'S2'), ('v7z', 85., 'S1'), ('hold', 85., 'S2'), ('V7ns', 250., 'S1i')):
                a_, z_ = E.WINDOW_BOUNDS[w]
                note_run(f'L2-15b bench_run {nm} {int(cap)} {w}', E.bench_run(nm, cap, 'cex0', start=a_, end=z_, key=key))
                d = E.bench_window(nm, cap, 'cex0', w)                     # the cached path, reloaded
                v = d['days'].value
                if nm == 'hold':                                           # P 2.5: bought at the first daily close of the window
                    c = eclose(f'L2-15b engine close {w}', z_); c = c[c.index >= lib.T(a_)]; fv = cap * c / c.iloc[0]; leq = d['L'] is None
                    first = v.index[0] == lib.T(a_)
                else:
                    kw = {k: v_ for k, v_ in E.BENCH[nm].items() if v_ is not None}
                    rr = erun(f'L2-15b fresh {nm} {int(cap)} {w}', 'cex0', X=dict(end=z_), capital=cap, start=a_, min_rule='min10' if nm == 'V7' else 'auto', **kw); fv = rr['days'].value
                    leq = d['L'].reset_index(drop=True).equals(rr['L'].reset_index(drop=True))
                    first = v.index[0] == lib.T(a_) - pd.Timedelta(days=1) and v.index[1] == lib.T(a_)      # the engine's start-day row, then the window's first day
                same = v.index.equals(fv.index); dd = rel(v.values, fv.values) if same else np.inf
                out.append((nm, int(cap), w, same, dd, leq, abs(v.iloc[0] - cap) < 1e-9, first, v.index[-1] == lib.T(z_), float(d['set_aside'].abs().sum()) == 0.))
            # L2 fix round of R4 (verifier finding: the comparison above runs bench_run's own engine call again, a shared code path): the same
            # window paths against the frozen engine itself (frozen/reverse_bot_v7.simulate: no hook, no end hook, its own flat 10 USD
            # minimum), where the frozen engine can run the path, i.e. with min10. The frozen engine runs to the end of the cut inputs
            # (2025-12-08); its days and ledger are compared up to the window's last day.
            for nm, cap, w, rule in (('V7', 250., 'S2', 'auto'), ('V7ns', 1000., 'S2', 'auto'), ('V7ns', 85., 'S1i', 'min10'), ('v7z', 85., 'S1', 'min10')):
                a_, z_ = E.WINDOW_BOUNDS[w]; kw = {k: v_ for k, v_ in E.BENCH[nm].items() if v_ is not None}
                d = note_run(f'L2-15b bench_run {nm} {int(cap)} {w} {rule}', E.bench_run(nm, cap, 'cex0', start=a_, end=z_, min_rule=rule, key=key, save=False))
                fz = note_run(f'L2-15b frozen {nm} {int(cap)} {w}', E._run('cex0', frozen=True, capital=cap, start=a_, **kw))
                fv = fz['days'].value; fv = fv[fv.index <= lib.T(z_)]; v = d['days'].value; same = v.index.equals(fv.index)
                fro.append((nm, int(cap), w, d['min_rule'], same, rel(v.values, fv.values) if same else np.inf, d['L'].reset_index(drop=True).equals(ledger_cut(fz['L'], z_))))
            refused_ = refused(lambda: E.bench_run('V7ns', 85., 'cex0', start='2022-01-01', end=S2_END, key=None, save=False), lib.UnregisteredTrial) is not None
        ok = all(x[3] and x[4] == 0. and all(x[5:]) for x in out) and refused_ and all(x[3] == 'min10' and x[4] and x[5] == 0. and x[6] for x in fro)
        def line(n, c, w, _, dd, l, s0, f0, l0, na):
            if n == 'hold':
                return (f'hold {c} USD {w}: equals capital x close / the first close of the window (max rel. diff {dd:.1e}; it has no ledger {l}), starts at the stated size {s0}, '
                        f'its first row is the window\'s first day (P 2.5) {f0}, its last day the window\'s last {l0}, nothing set aside {na}')
            return (f'{n} {c} USD {w}: equals a fresh engine run (max rel. diff {dd:.1e}, ledger equal {l}), starts at the stated size {s0}, its first row is the start-day row '
                    f'(the engine day before the window) and its second the window\'s first day {f0}, its last day the window\'s last {l0}, nothing set aside {na}')
        return ok, '; '.join(line(*x) for x in out) + \
            f'; refused without a key {refused_}; against the frozen engine itself (an independent path: no hook, no end hook): ' + \
            '; '.join(f'{n} {c} USD {w} ({mr}): same days {s}, max rel. diff {dd:.1e}, ledger equal {l}' for n, c, w, mr, s, dd, l in fro)
    R.run('L2-15b', 'bench(capital, start) per window: the window-start path equals a fresh engine run from the window\'s first day, and the frozen engine\'s own run where it can make one', b)
    def c():
        kw = dict(short=0., no_rf=True); res = {}
        for rule in ('cexmin', 'min10'):
            res[('S2', rule)] = erun(f'L2-15c S2 {rule}', 'cex0', X=dict(end=S2_END), capital=85., start='2022-01-01', min_rule=rule, **kw)['days'].value
            res[('2014', rule)] = erun(f'L2-15c 2014 {rule}', 'cex0', X=dict(end=S2_END), capital=85., start='2014-01-01', min_rule=rule, **kw)['days'].value
        s2 = lambda v: v[v.index >= lib.T('2022-01-01')]
        bind_window = not np.array_equal(res[('S2', 'cexmin')].values, res[('S2', 'min10')].values)
        bind_2014 = not np.array_equal(s2(res[('2014', 'cexmin')]).values, s2(res[('2014', 'min10')]).values)
        r_w = res[('S2', 'cexmin')].pct_change().iloc[1:]; r_g = s2(res[('2014', 'cexmin')]).pct_change().iloc[1:]
        differ = not np.allclose(r_w.values, r_g.reindex(r_w.index).values, rtol=0, atol=1e-12)
        return bind_window and not bind_2014 and differ, (f'85 USD, S2: on the window-start path the two minimum rules give different paths (the price-dependent minimum '
                                                          f'binds on the stated size): {bind_window}; on the 2014-start path they give the same S2 path (D-L18: it never binds on '
                                                          f'the grown account): {not bind_2014}; the window path\'s S2 returns differ from the 2014 path\'s: {differ}')
    R.run('L2-15c', 'the fix does what D-L18 asked: in S2 the 85 USD window path meets the price-dependent minimum, the 2014-start path does not', c)
    def d():
        kw = dict(short=0., no_rf=True); cap = 85.
        rd = E.reset_dates('2014-01-01', S2_END, 'year')
        u = erun('L2-15d uncapped', 'cex0', X=dict(end=S2_END), capital=cap, start='2014-01-01', **kw)
        k = erun('L2-15d capped yearly', 'cex0', X=dict(end=S2_END, cap_resets=[(x, cap) for x in rd]), capital=cap, start='2014-01-01', **kw)
        uv = u['days'].value; kv = k['days'].value; a_ = k['set_aside'].reindex(kv.index).fillna(0.)
        bind = a_[a_ > 0].index
        first = bind[0] if len(bind) else None
        eq_before = first is not None and np.array_equal(uv[uv.index < first].values, kv[kv.index < first].values)
        exact = all(abs((kv[kv.index < x].iloc[-1] - a_[x]) - cap) <= 1e-9 * cap for x in bind)
        idle = all(a_.get(x, 0.) == 0. for x in rd if x not in bind)
        idle_below = all(kv[kv.index < x].iloc[-1] <= cap * (1 + 1e-12) for x in rd if x not in bind)
        dep = abs(k['deposited'] - (cap - a_.sum())) <= 1e-9 * max(1., a_.sum())
        nb = erun('L2-15d cap never binds', 'cex0', X=dict(end=S2_END, cap_resets=[(x, 1e12) for x in rd]), capital=cap, start='2014-01-01', **kw)
        never = np.array_equal(nb['days'].value.values, uv.values) and float(nb['set_aside'].sum()) == 0. and nb['L'].equals(u['L'])
        # the capped holding: its flow-neutral return equals the uncapped holding's on every day (a holding is scale-free), through bench_returns
        d4 = fresh('capped')
        with lib.temp_register() as REG, patched(lib, 'CACHE', d4):
            key = REG.register('infrastructure', 'L2-15 capped account (test_r4)', dict(t='r4c'), ('2014-01-01', S2_END), [], kind='test', label='exploratory')
            hu = note_run('L2-15d hold', E.bench_run('hold', cap, 'cex0', start='2014-01-01', end=S2_END, key=key, save=False))
            hc = note_run('L2-15d hold capped', E.bench_run('hold', cap, 'cex0', start='2014-01-01', end=S2_END, resets='year', key=key, save=False))
            vw = note_run('L2-15d V7ns window resets', E.bench_run('V7ns', cap, 'cex0', start='2014-01-01', end=S2_END, resets='window', key=key, save=False))
        hr = float(np.max(np.abs(E.bench_returns(hc).values - E.bench_returns(hu).values)))
        hb = hc['set_aside'][hc['set_aside'] > 0].index
        hexact = all(abs(hu['days'].value[hu['days'].value.index < x].iloc[-1] * (hc['days'].value.loc[x] / hu['days'].value.loc[x]) - cap) <= 1e-9 * cap for x in hb)
        wv = vw['days'].value; wa = vw['set_aside']; wb = wa[wa > 0].index
        weq = len(wb) == 0 or np.array_equal(uv[uv.index < wb[0]].values, wv[wv.index < wb[0]].values)
        # the capped engine path's flow-neutral return on a reset day is its return on the cap: (V_d - cap) / cap (bench_returns; the amounts set aside all on its days)
        kr = E.bench_returns(dict(days=k['days'], set_aside=k['set_aside']))
        onreset = all(abs(kr.loc[x] - (kv.loc[x] - cap) / cap) <= 1e-12 for x in bind)
        ok = eq_before and exact and idle and idle_below and dep and len(bind) > 0 and never and hr <= 1e-12 and hexact and len(hb) > 0 and weq and onreset
        return ok, (f'yearly resets at 85 USD: at least one reset binds {len(bind) > 0}; the capped path equals the uncapped one exactly on every day before the first '
                    f'binding reset {eq_before}; at each binding reset the account restarts at the cap (value at the previous close less the amount set aside = 85 USD) '
                    f'{exact}; a reset with the account at or below the cap sets nothing aside {idle and idle_below}; deposited = 85 USD less the amounts set aside {dep}; '
                    f'a cap that never binds gives the uncapped path, ledger included {never}; the capped holding\'s flow-neutral return equals the uncapped holding\'s '
                    f'(max |difference| {hr:.1e}) and restarts at the cap {hexact}; on a binding reset day the capped engine path\'s flow-neutral return is (V - cap) / cap '
                    f'{onreset}; window resets (S1i, S2 starts): equal to the uncapped path before the first binding reset {weq}')
    R.run('L2-15d', 'the capped account (capital reset to the stated size at each year or window start, the excess set aside) equals the uncapped one while below the cap', d)
    def e():
        # L2 fix round of R4 (verifier finding on L2-15 / L2-19): sub-batch R4's bench_run raised on the real engine for every tz-aware
        # Timestamp start (the frozen simulate converts its start with pd.Timestamp(start, tz='UTC')), and its four-resolution test never ran
        # the engine. The R1 fix round's lib_engine._engine_start repairs the conversion; here bench_run runs the real engine with the
        # window's first day as a UTC and a Tokyo stamp at s, ms, us and ns, a New York stamp and a tz-naive one (each the instant
        # 2022-01-01 00:00 UTC), and must give the date-string path each time. The ends are stamps of the same zones.
        z = '2022-03-31'; d5 = fresh('tzstart'); res = []
        frozen_conv = refused(lambda: pd.Timestamp(TS('2022-01-01', 'ns'), tz='UTC'))       # the frozen engine's own conversion of a tz-aware start (the 'before')
        cases = [(u, zone, TS(st, u, zone), TS(en, u, zone)) for u in l2t.UNITS for zone, st, en in (('UTC', '2022-01-01', z), ('Asia/Tokyo', '2022-01-01 09:00', '2022-03-31 09:00'))]
        cases += [('us', 'America/New_York', TS('2021-12-31 19:00', 'us', 'America/New_York'), TS('2022-03-30 20:00', 'us', 'America/New_York')), ('ns', 'tz-naive', TS('2022-01-01', 'ns', None), TS(z, 'ns', None))]
        with lib.temp_register() as REG, patched(lib, 'CACHE', d5):
            key = REG.register('infrastructure', 'L2-15 tz-aware starts (test_r4)', dict(t='r4tz'), ('2022-01-01', z), [], kind='test', label='exploratory')
            ref = note_run('L2-15e date strings', E.bench_run('V7ns', 85., 'cex0', start='2022-01-01', end=z, key=key, save=False))
            href = note_run('L2-15e hold date strings', E.bench_run('hold', 85., 'cex0', start='2022-01-01', end=z, key=key, save=False))
            for u, zone, s0, e0 in cases:
                d = note_run(f'L2-15e {u} {zone}', E.bench_run('V7ns', 85., 'cex0', start=s0, end=e0, key=key, save=False))
                h = note_run(f'L2-15e hold {u} {zone}', E.bench_run('hold', 85., 'cex0', start=s0, end=e0, key=key, save=False))
                res.append((u, zone, d['days'].index.equals(ref['days'].index) and d['days'].value.equals(ref['days'].value), d['L'].reset_index(drop=True).equals(ref['L'].reset_index(drop=True)),
                            h['days'].index.equals(href['days'].index) and h['days'].value.equals(href['days'].value), (d['start'], d['end']) == ('2022-01-01', z)))
        stamps = (lib.epoch_s(ref['days'].index)[0] == lib.epoch_s(lib.T('2021-12-31')) and ref['days'].index[1] == lib.T('2022-01-01') and ref['days'].index[-1] == lib.T(z)
                  and href['days'].index[0] == lib.T('2022-01-01') and href['days'].index[-1] == lib.T(z) and len(ref['days']) == 91 and len(href['days']) == 90)
        ok = all(all(x[2:]) for x in res) and stamps and frozen_conv == 'ValueError' and len(res) == 10
        return ok, (f"the frozen engine's own conversion of a tz-aware start raises {frozen_conv} (what R4's first version handed it); bench_run on the real engine, V7ns 85 USD, "
                    f"2022-01-01..{z}, the start and end given as " + ', '.join(f'{u} {zone}' for u, zone, *_ in res) + f": each equals the date-string path (days, values and "
                    f"ledger) {all(x[2] and x[3] for x in res)}, hold too {all(x[4] for x in res)}, the recorded window is the UTC dates {all(x[5] for x in res)}; stamps of the "
                    f"date-string paths: the engine path's first row is 2021-12-31 and its second 2022-01-01, hold's first row is 2022-01-01, both end on {z} {stamps}")
    R.run('L2-15e', 'bench_run on the real engine with tz-aware starts at four resolutions equals the date-string path (the frozen engine refuses a tz-aware start)', e)
    def f():
        # L2 fix round of R4 (verifier finding on L2-15): hold follows P 2.5, which PREREG-2 2.5 keeps unchanged ('BTC bought at the first
        # daily close of the window'). Sub-batch R4's first version bought at the close of the engine day before the window. The check:
        # bench_run's hold from 2014-01-01 equals V0.11's stored hold path (build_benchmarks) to 2025-12-08, and a window hold starts on the
        # window's first day at the stated size; the first version's path (one day earlier) is shown beside.
        st = v011_bench('hold', 85., ex='none'); d6 = fresh('hold')
        with lib.temp_register() as REG, patched(lib, 'CACHE', d6):
            key = REG.register('infrastructure', 'L2-15 hold (test_r4)', dict(t='r4h'), ('2014-01-01', S2_END), [], kind='test', label='exploratory')
            h = note_run('L2-15f hold 2014', E.bench_run('hold', 85., 'cex0', start='2014-01-01', end=S2_END, key=key, save=False))
            h2 = note_run('L2-15f hold S2', E.bench_run('hold', 250., 'cex0', start='2022-01-01', end=S2_END, key=key, save=False))
        v = h['days'].value; sv = st['days'].value; same = v.index.equals(sv.index) and np.array_equal(v.values, sv.values)
        c = eclose('L2-15f engine close', S2_END); c2 = c[c.index >= lib.T('2022-01-01')]; v2 = h2['days'].value
        p25 = (v.index[0] == lib.T('2014-01-01') and v.iloc[0] == 85. and v2.index[0] == lib.T('2022-01-01') and v2.iloc[0] == 250. and len(v2) == 1438
               and np.array_equal(v2.values, (250. * c2 / c2.iloc[0]).values) and E.bench_returns(h2).index[0] == lib.T('2022-01-02'))
        c0 = c[c.index >= lib.T('2013-12-31')]; old = 85. * c0 / c0.iloc[0]            # the first version: bought at the close of the engine day before the window
        before = len(old) == len(v) + 1 and old.index[0] == lib.T('2013-12-31') and not np.array_equal(old.reindex(v.index).values, v.values)
        src = open(os.path.join(lib.HERE, 'lib_engine.py'), encoding='utf-8').read()
        cmt = "V0.11's P 2.5" in src and 'bought at the first daily close of the window' in src
        return same and p25 and before and cmt, (f"bench_run's hold from 2014-01-01 equals V0.11's stored hold path (cut at 2025-12-08 on load) on all {len(v)} days, bit for bit "
                                                 f"{same}; a window hold starts on the window's first day at the stated size, is capital x close / the first close of the window on "
                                                 f"S2's 1,438 days, and its first return falls on the window's second day {p25}; the first version's path (bought one engine day "
                                                 f"earlier) has one more row and differs from V0.11's {before}; the code names P 2.5 {cmt}")
    R.run('L2-15f', "hold follows P 2.5, unchanged: BTC bought at the first daily close of the window (V0.11's stored hold path reproduced)", f)


def t_cut(R, ready):
    """R4-cut: the test of the cut (D-V12-L2-1 items 3 and 4), after every engine check of this invocation has run"""
    desc = 'the test of the cut: no engine path and no stored artefact of this file holds a row after 2025-12-08; an end inside S3 is refused'
    if not ready[0]: R.deferred('R4-cut', desc, ready[1]); return
    E = LE()
    def f():
        closed = lib.s3_batch() is None and E._vault() is None
        B = E.inputs(); I = B['I']
        inp = dict(last_day=I['idx'][-1] == lib.S2[1], last_bar=I['b5'].index[-1] == S3T, bars_meet_days=int(np.asarray(I['day'])[-1]) == len(I['idx']) - 1,
                   trips=all(len(x) == 0 or x.t.max() <= S3T for tt in B['trips'].values() for x in tt.values()), funding=B['FUND'].index.max() < S3T, rf=B['RF'].index.max() < S3T)
        noend = erun('R4-cut no end named', 'cex0', capital=85., start='2025-11-01', short=0., no_rf=True)         # a path that names no end stops with the cut inputs
        runs = list(RUNS); run_ok = len(runs) > 0 and all(x[3] is None and x[1] <= lib.S2[1] and (x[2] is None or x[2] <= S3T) for x in runs)
        full = sum(x[1] == lib.S2[1] for x in runs); last_ledger = max((x[2] for x in runs if x[2] is not None), default=None)
        cuts = list(CUTS); cut_ok = all(c_[3] <= lib.S2[1] and (c_[4] is None or c_[4] <= S3T) and c_[1] > c_[2] for c_ in cuts)
        ref = {"_run(X end 2025-12-09)": refused(lambda: E._run('cex0', X=dict(end='2025-12-09'), capital=85., start='2022-01-01', short=0., no_rf=True), lib.S3Refused),
               "bench_run(end 2026-01-01)": refused(lambda: E.bench_run('hold', 85., 'cex0', '2022-01-01', '2026-01-01', key=None, save=False), lib.S3Refused),
               "engine_close('2025-12-09')": refused(lambda: E.engine_close('2025-12-09'), lib.S3Refused)}
        # the two cut functions on synthetic data that runs into S3 (no real row): days 2025-12-05..12, ledger bars 2025-12-08 23:50..2025-12-09 00:10
        idx = pd.date_range('2025-12-05', '2025-12-12', freq='D', tz='UTC'); bars = pd.date_range('2025-12-08 23:50', '2025-12-09 00:10', freq='5min', tz='UTC')
        syn = E._cut_bench(dict(days=pd.DataFrame(dict(value=np.arange(8.)), index=idx), L=pd.DataFrame(dict(time=bars, usd=np.arange(5.)))))
        ser = lib.s3_cut(pd.Series(np.arange(8.), index=idx), 'synthetic')
        syn_ok = (len(syn['days']) == 4 and syn['days'].index[-1] == lib.S2[1] and len(syn['L']) == 3 and pd.DatetimeIndex(syn['L'].time).max() == S3T
                  and len(ser) == 4 and ser.index[-1] == lib.S2[1])
        ok = closed and all(inp.values()) and noend['days'].index[-1] == lib.S2[1] and run_ok and cut_ok and all(v == 'S3Refused' for v in ref.values()) and syn_ok
        return ok, (f"no vault is open {closed}; the engine inputs as loaded: {len(I['b5']):,} bars and {len(I['idx']):,} days, the last day 2025-12-08 and the last bar the one "
                    f"stamped 2025-12-09 00:00, which closes it (D-V12-L2-9): {inp}; {len(runs)} engine and hold paths and engine closes in this invocation, every one ends on or before 2025-12-08 and its "
                    f"ledger at or before that bar {run_ok} ({full} end on 2025-12-08; a path that names no end stops there too {noend['days'].index[-1] == lib.S2[1]}); "
                    f"{len(cuts)} stored artefacts loaded (V0.11's benchmark paths and A2's reference): each held rows after 2025-12-08 and each was cut on load before anything "
                    f"was computed, {sum(c_[1] - c_[2] for c_ in cuts):,} daily rows dropped in all, none kept {cut_ok}; refused without an open vault: {ref}; on synthetic data that "
                    f"runs into S3 the two cut functions (lib_engine._cut_bench, lib.s3_cut) keep the days to 2025-12-08 and the ledger to the bar stamped 2025-12-09 00:00 {syn_ok}")
    R.run('R4-cut', desc, f)


# ===================================================================================================================== L2-21
def synth_book(rng, n=300, flat=False, flows=True, intraday=True, unit='ns', share=None, fixed_q=False, external=True):
    """a synthetic daily sleeve book: BTC held over each day, one intraday trade at a known price, flows at the start of the day (deposits,
    withdrawals (external=True), a sweep of all cash out and its return later, grown by 3% outside). Returns the daily frame (value,
    lots_value, close, flow, parked: the swept cash's value outside at each close) and the analytic r and x. share: hold a constant BTC
    share of the next day's base, rebalanced at each close (no intraday trade); fixed_q: hold a fixed BTC quantity (no trade)."""
    idx = pd.date_range('2024-01-01', periods=n, freq='D', tz='UTC').as_unit(unit)
    c = np.full(n, 60000.) if flat else 60000. * np.exp(np.cumsum(np.r_[0., rng.normal(0, .03, n - 1)]))
    F = np.zeros(n)
    if flows:
        for d in range(1, n):
            u = rng.random()
            if not external: continue
            if u < .08: F[d] = rng.uniform(5, 200)                            # deposit
            elif u < .14: F[d] = -rng.uniform(1, 50)                          # withdrawal (cash permitting, checked below)
        sw = rng.choice(np.arange(5, n - 30), 6, replace=False)               # sweeps: all cash out, back 1-20 days later
    q = np.zeros(n); cash = np.zeros(n); V = np.zeros(n); LV = np.zeros(n); ra = np.full(n, np.nan); xa = np.full(n, np.nan)
    q[0] = .01; cash[0] = 500.; V[0] = cash[0] + q[0] * c[0]; LV[0] = q[0] * c[0]; parked = 0.; eps_ = []; d_out = None
    if share is not None:
        q[0] = share * (V[0] + F[1]) / c[0]; cash[0] = V[0] - q[0] * c[0]; LV[0] = q[0] * c[0]
    for d in range(1, n):
        f = F[d]
        if flows and d in set(sw.tolist()) and parked == 0. and cash[d - 1] > 0:
            f = F[d] - cash[d - 1]; parked = cash[d - 1]; d_out = d
        elif flows and parked > 0 and rng.random() < .15:
            f = F[d] + parked * 1.03; eps_.append((d_out, d, parked)); parked = 0.     # the swept cash comes back, grown by 3% elsewhere
        if cash[d - 1] + f < 0: f = -cash[d - 1] * .5
        F[d] = f
        base = V[d - 1] + f; cs = cash[d - 1] + f; qh = q[d - 1]
        dq = 0.; pm = c[d]
        if intraday and share is None and not fixed_q:
            pm = c[d - 1] * (1 + rng.uniform(-.02, .02)) if not flat else c[d]
            dq = rng.uniform(-.5, .5) * qh if rng.random() < .5 else rng.uniform(0, .3) * max(cs, 0.) / pm
            cs -= dq * pm
        qn = qh + dq; V[d] = cs + qn * c[d]
        ra[d] = (qh * (c[d] - c[d - 1]) + dq * (c[d] - pm)) / base; xa[d] = dq * (c[d] - pm) / base
        if share is not None:                                                  # rebalance at the close to `share` of tomorrow's base
            nxt = F[d + 1] if d + 1 < n else 0.
            qn = share * (V[d] + nxt) / c[d]; cs = V[d] - qn * c[d]
        q[d] = qn; cash[d] = cs; LV[d] = qn * c[d]
    X = np.zeros(n)                                                            # the swept cash outside, growing to 1.03 x by its return day
    for a, b, amt in eps_:
        for dd in range(a, b): X[dd] = amt * 1.03 ** ((dd - a + 1) / (b - a))
    if parked > 0: X[d_out:] = parked
    D = pd.DataFrame(dict(value=V, lots_value=LV, close=c, flow=F, parked=X), index=idx)
    return D, pd.Series(ra, index=idx).iloc[1:], pd.Series(xa, index=idx).iloc[1:]

def v011_sleeve_defs():
    """V0.11's three sleeve-return definitions (B4.2), each from V0.11's own files, read-only:
    registered: the time-weighted index with the flows out (b4_core.hv_sim: base = V_{d-1} + in_d - out_d, idx *= V_d / base; transcribed,
    the source lines checked); fix round 1: the sleeve's own money (b4_fix1.NEW, executed from its source); post hoc: V + the parked cash
    with its return elsewhere (b4_posthoc.py's S = V + X, pct_change; transcribed, the source line checked)"""
    core = open(os.path.join(l2t.V011, 'b4_core.py'), encoding='utf-8').read()
    anchors = ('base = Vprev + in_d - out_d' in core) and ('if base > 1e-9: idx_ = idx_ * (Vn / base)' in core)
    fx = open(os.path.join(l2t.V011, 'b4_fix1.py'), encoding='utf-8').read(); new = None
    for nd in ast.parse(fx).body:
        if isinstance(nd, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'NEW' for t in nd.targets): new = ast.literal_eval(nd.value)
    ns = dict(np=np, pd=pd); exec(compile(textwrap.dedent(new), 'research_V0.11/b4_fix1.py::NEW', 'exec'), ns); own = ns['sleeve_ret']
    ph = open(os.path.join(l2t.V011, 'b4_posthoc.py'), encoding='utf-8').read()
    anchors = anchors and ".fillna(0.)).dropna(); r = S.pct_change().dropna()" in ph
    def registered(V, inflow, outflow):
        idx_ = [1.]
        for d in range(1, len(V)):
            base = V.iloc[d - 1] + inflow.iloc[d] - outflow.iloc[d]
            idx_.append(idx_[-1] * (V.iloc[d] / base) if base > 1e-9 else idx_[-1])
        I = pd.Series(idx_, index=V.index); return (I / I.shift(1)).dropna() - 1
    def fix1(V, inflow, outflow): return own(pd.DataFrame(dict(V=V, inflow=inflow, outflow=outflow)))
    def posthoc(V, X): S = (V + X.fillna(0.)).dropna(); return S.pct_change().dropna()
    return registered, fix1, posthoc, anchors

def synth_ladder(rng, ndays=36, flat_days=10, flows=True, fee=.001, N=6, budget=500., unit='ns'):
    """a synthetic harvest ladder with cash flows (L2-21's 'synthetic ladders with deposits, withdrawals and sweeps'; L2 fix round of R4,
    verifier finding: the other L2-21 checks use generic books): the snapshot's harvest.Ladder, the frozen rule's state machine, stepped
    bar by bar (step_bar) on synthetic 5-minute bars, with a deposit, a withdrawal or a sweep of all free cash (returned 1 to 5 days later)
    booked at the start of a day, before its first bar. The last `flat_days` days are flat (every bar at the last price) with the gate
    closed, so the ladder holds its lots there and does not trade. Returns the daily frame D (value, lots_value, close, flow at each
    engine close; trades: the day's number of fills; flat), the analytic frame A computed from the ladder's own fills and the lots held
    over the day, independently of the daily values (r: the day's profit over V_{d-1} + F_d; x: the part of it made by the day's fills
    against the day's close, over the same base), the bars and the per-bar gate."""
    HV = lib.snap('harvest'); Ld = HV.Ladder(cash=budget, fee=fee); vol = .02; nb = 288; n = ndays * nb; move = ndays - flat_days
    lr = rng.normal(0., 3e-3, n); lr[(move - 1) * nb:move * nb] -= .06 / nb        # the last moving day drifts down by 6%: lots are usually open when the flat days begin
    lr[move * nb:] = 0.
    c = 60000. * np.exp(np.cumsum(lr)); o = np.r_[c[0], c[:-1]]
    hi = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 1e-3, n))); lo = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 1e-3, n)))
    hi[move * nb:] = c[move * nb:]; lo[move * nb:] = c[move * nb:]; gate = np.arange(n) < move * nb
    V = np.zeros(ndays); LV = np.zeros(ndays); F = np.zeros(ndays); RA = np.full(ndays, np.nan); XA = np.full(ndays, np.nan); NT = np.zeros(ndays, np.int64); CL = np.zeros(ndays)
    parked = 0.; back = -1
    for d in range(ndays):
        f = 0.
        if flows and d >= 1:
            u = rng.random()
            if parked > 0 and d >= back: f = parked; parked = 0.                                 # the swept cash comes back
            elif u < .12: f = rng.uniform(5, 150)                                                # a deposit
            elif u < .22 and Ld.cash > 2.: f = -rng.uniform(1, min(60., Ld.cash * .8))           # a withdrawal, cash permitting
            elif u < .32 and parked == 0. and Ld.cash > 1.: parked = Ld.cash; f = -parked; back = d + int(rng.integers(1, 6))   # a sweep of all free cash
        Ld.cash += f; F[d] = f
        held = {l['id']: l['q'] for l in Ld.lots}; bought = {}; sold_old = []; pnl = 0.; trade = 0.; cprev = c[d * nb - 1] if d else np.nan; cd = c[(d + 1) * nb - 1]
        for t in range(d * nb, (d + 1) * nb):
            for e in Ld.step_bar(t, hi[t], lo[t], c[t], 1e12, vol, bool(gate[t]), 1., 2., 1., n_allowed=N):
                NT[d] += 1
                if e[0] == 'buy': bought[e[1]] = (e[3], e[3] * e[2] * (1 + fee))                 # (q, dollars spent = q x level x (1 + fee))
                else:
                    got = e[3] * e[2] * (1 - fee)                                                # a whole lot sold at its target
                    if e[1] in bought: x = got - bought.pop(e[1])[1]; pnl += x; trade += x       # bought and sold today
                    else: q = held.pop(e[1]); pnl += got - q * cprev; sold_old.append((q, got))  # held from the previous close, sold today
        for q in held.values(): pnl += q * (cd - cprev)                                           # held over the whole day
        for q, got in sold_old: trade += got - q * cd
        for q, amt in bought.values(): pnl += q * cd - amt; trade += q * cd - amt                 # bought today, held at the close
        V[d] = Ld.value(cd); LV[d] = Ld.lots_value(cd); CL[d] = cd
        if d:
            base = V[d - 1] + f
            if base > 0: RA[d] = pnl / base; XA[d] = trade / base
    idx = pd.date_range('2024-01-01', periods=ndays, freq='D', tz='UTC').as_unit(unit)
    D = pd.DataFrame(dict(value=V, lots_value=LV, close=CL, flow=F, trades=NT, flat=np.arange(ndays) >= move), index=idx)
    A = pd.DataFrame(dict(r=RA, x=XA), index=idx).iloc[1:]
    b5 = pd.DataFrame(dict(open=o, high=hi, low=lo, close=c, volume=np.full(n, 1e12)), index=pd.date_range('2024-01-01 00:05', periods=n, freq='5min', tz='UTC').as_unit(unit))
    return D, A, b5, gate

def t_l2_21(R):
    def a():
        worst = 0.; n0 = 0; xs = 0.
        for k in range(8):
            D, _, _ = synth_book(rng_of(21, k), flat=True, flows=True)
            S = lib.sleeve_returns(D.value, D.lots_value, D.close, D.flow)
            worst = max(worst, float(S.r.abs().max())); xs = max(xs, float(S.x.abs().max())); n0 += int((D.flow != 0).sum())
        return worst == 0. and xs == 0. and n0 > 50, f'8 synthetic books on a flat price, {n0} days with a deposit, withdrawal or sweep: max |r| {worst:.1e}, max |x| {xs:.1e} (dust rule of L2-11: |r| < 1e-12 is 0)'
    R.run('L2-21a', 'r = 0 on a flat price with any flows (deposits, withdrawals, sweeps of all cash out and back)', a)
    def b():
        dr = dx = 0.; nf = 0
        for k in range(8):
            D, ra, xa = synth_book(rng_of(21, 10 + k), flows=True)
            S = lib.sleeve_returns(D.value, D.lots_value, D.close, D.flow)
            dr = max(dr, float(np.max(np.abs(S.r.values - ra.values)))); dx = max(dx, float(np.max(np.abs(S.x.values - xa.values)))); nf += int((D.flow != 0).sum())
        return dr <= 1e-12 and dx <= 1e-12, f'8 books with flows ({nf} flow days), BTC held over each day and one intraday trade at a known price: max |r - analytic| {dr:.1e}, max |x - analytic| {dx:.1e}'
    R.run('L2-21b', 'r equals the analytic value for known flows and prices; x equals the analytic intraday-trade term', b)
    def c():
        m1 = m2 = 0.
        for k in range(6):
            D, _, _ = synth_book(rng_of(21, 20 + k), flows=True, share=[.3, .7, 1., .05, .5, .9][k])
            m1 = max(m1, float(lib.sleeve_returns(D.value, D.lots_value, D.close, D.flow).x.abs().max()))
            D2, _, _ = synth_book(rng_of(21, 30 + k), flows=True, fixed_q=True)
            m2 = max(m2, float(lib.sleeve_returns(D2.value, D2.lots_value, D2.close, D2.flow).x.abs().max()))
        return m1 == 0. and m2 == 0., f'a sleeve holding a constant BTC share (rebalanced at each close, with flows): max |x| {m1:.1e}; a fixed BTC holding with flows: max |x| {m2:.1e}'
    R.run('L2-21c', "the twin's x_d = 0 when the sleeve holds a constant BTC share (flows included)", c)
    def d():
        reg, fix1, post, anchors = v011_sleeve_defs()
        dn = 0.
        for k in range(6):
            D, _, _ = synth_book(rng_of(21, 40 + k), flows=False)
            r = lib.flow_neutral_returns(D.value)
            z = pd.Series(0., index=D.index)
            for g in (reg(D.value, z, z), fix1(D.value, z, z), post(D.value, z)):
                dn = max(dn, float(np.max(np.abs(g.values - r.values))))
        # before / after with flows: the registered index is the same formula; the other two differ from the flow-neutral return
        D, ra, _ = synth_book(rng_of(21, 50), flows=True, external=False)    # B4.2's setting: every flow is a sweep to or from outside
        inflow = D.flow.clip(lower=0.); outflow = (-D.flow).clip(lower=0.)
        r = lib.flow_neutral_returns(D.value, D.flow); g1 = reg(D.value, inflow, outflow); g2 = fix1(D.value, inflow, outflow)
        g3 = post(D.value, D.parked)                                         # the parked cash with its return outside (post hoc)
        d1 = float(np.max(np.abs(g1.values - r.values))); d2 = float(np.max(np.abs(g2.values - ra.values))); d3 = float(np.max(np.abs(g3.values - ra.values)))
        ok = dn <= 1e-15 and anchors and d1 <= 1e-12 and d2 > 1e-6 and d3 > 1e-6
        return ok, (f'without flows the three V0.11 definitions (registered time-weighted index, fix round 1\'s own money, the post-hoc parked-cash measure; V0.11 source '
                    f'lines checked: {anchors}) equal the flow-neutral return: max |difference| {dn:.1e}. Before/after with flows: the registered index is the same formula '
                    f'(max |difference| {d1:.1e}); fix round 1 (released cash at 0%) and post hoc (parked cash with its 3% return) miss the analytic return by up to {d2:.4f} and {d3:.4f}')
    R.run('L2-21d', "equality with V0.11's three definitions where they agree (no flows); with flows the before/after", d)
    def e():
        D, _, _ = synth_book(rng_of(21, 60), flows=True); A, _, _ = synth_book(rng_of(21, 61), flows=True)
        A.index = D.index; A['close'] = D.close.values
        sv = lib.sleeve_returns(D.value, D.lots_value, D.close, D.flow); sg = lib.sleeve_returns(A.value, A.lots_value, A.close, A.flow)
        m = lib.matched_excess(sv, sg); m2 = (sv.r - sg.r) - (sv.e_prev - sg.e_prev) * sv.r_btc
        src = open(os.path.join(lib.HERE, 'lib.py'), encoding='utf-8').read()
        cmt = 'V0.12 fix (L2-21; V0.11 deviation D-B4-11' in src
        return float(np.max(np.abs(m.values - (sv.x - sg.x).values))) <= 1e-12 and float(np.max(np.abs(m.values - m2.where(~(m2.abs() < 1e-12), 0.).values))) <= 1e-15 and cmt, \
            f'HV2\'s m_d = (r_var - r_gated) - (e_var - e_gated) x r_BTC = x_var - x_gated on the same base: True; the fix names D-B4-11 {cmt}'
    R.run('L2-21e', "HV2's exposure-matched excess m_d on the same base (lib.matched_excess)", e)
    def f():
        # L2 fix round of R4 (verifier finding on L2-21): the first version aligned the flows with a plain reindex, so a flow stamped off the
        # value series' days was dropped without an error. The verifier's example: V = [100, 110, 165, 160, 0, 50], F = [0, 0, +50, 0,
        # -160, +50]; r = [0.1, 0.03125, -0.0303.., NaN (no capital at the start of the day), 0].
        idx = pd.date_range('2024-01-01', periods=6, freq='D', tz='UTC')
        V = pd.Series([100., 110., 165., 160., 0., 50.], index=idx); F = pd.Series([0., 0., 50., 0., -160., 50.], index=idx)
        want = np.array([.1, 5. / 160., -5. / 165., np.nan, 0.])
        eq = lambda a: bool(np.allclose(np.asarray(a, float), want, rtol=0, atol=1e-15, equal_nan=True))
        def first_version(value, flow):                                  # sub-batch R4's first version (the 'before')
            v = pd.Series(value, dtype='float64'); f_ = pd.Series(flow, dtype='float64').reindex(v.index).fillna(0.)
            base = v.shift(1) + f_; r = (v - v.shift(1) - f_) / base; r = r.where(base > 0); return r.where(~(r.abs() < 1e-12), 0.).iloc[1:]
        naive = pd.Series(F.values, index=idx.tz_localize(None)); late = pd.Series(F.values, index=idx + pd.Timedelta(minutes=5))
        tokyo = pd.Series(F.values, index=idx.tz_convert('Asia/Tokyo')); zeros_off = pd.concat([F, pd.Series([0., 0.], index=[idx[1] + pd.Timedelta(hours=3), idx[4] + pd.Timedelta(minutes=5)])])
        before = dict(aligned=eq(first_version(V, F)), tz_naive_flows=eq(first_version(V, naive)), flows_at_0005=eq(first_version(V, late)))
        after = dict(aligned=eq(lib.flow_neutral_returns(V, F)), tz_naive_flows=eq(lib.flow_neutral_returns(V, naive)), tokyo_flows=eq(lib.flow_neutral_returns(V, tokyo)),
                     zero_flows_off_the_days=eq(lib.flow_neutral_returns(V, zeros_off)), undated=eq(lib.flow_neutral_returns(list(V.values), list(F.values))))
        units = all(eq(lib.flow_neutral_returns(pd.Series(V.values, index=idx.as_unit(u)), pd.Series(F.values, index=idx.as_unit(w)))) for u in l2t.UNITS for w in l2t.UNITS)
        ref = dict(flows_at_0005=refused(lambda: lib.flow_neutral_returns(V, late)), a_flow_on_a_missing_day=refused(lambda: lib.flow_neutral_returns(V.drop(idx[2]), F)),
                   undated_flows_on_dated_values=refused(lambda: lib.flow_neutral_returns(V, list(F.values))))
        # the sleeve return: a day of the value series without a close or a lots value, or a flow off its days, is refused; another zone or a tz-naive index is not
        LVs = V * .5; C = pd.Series([100., 101., 99., 103., 104., 102.], index=idx); S0 = lib.sleeve_returns(V, LVs, C, F)
        same = lambda S: bool(np.array_equal(S.to_numpy(float), S0.to_numpy(float), equal_nan=True))
        zones = same(lib.sleeve_returns(V, pd.Series(LVs.values, index=idx.tz_localize(None)), pd.Series(C.values, index=idx.tz_convert('America/New_York')), tokyo))
        longer = same(lib.sleeve_returns(V, LVs, pd.concat([pd.Series([98.], index=[idx[0] - pd.Timedelta(days=1)]), C]), F))     # a close series that covers more days
        ref.update(a_day_without_a_close=refused(lambda: lib.sleeve_returns(V, LVs, C.drop(idx[3]), F)), a_day_without_a_lots_value=refused(lambda: lib.sleeve_returns(V, LVs.drop(idx[1]), C, F)),
                   sleeve_flows_at_0005=refused(lambda: lib.sleeve_returns(V, LVs, C, late)))
        # the matched excess: two frames on different days, or on different closes, are refused (the first version joined them on their common days)
        S1 = lib.sleeve_returns(V * 1.1, LVs, C, F); m0 = lib.matched_excess(S1, S0); S1z = S1.copy(); S1z.index = S1.index.tz_convert('Asia/Tokyo').as_unit('ms')
        mz = bool(np.array_equal(lib.matched_excess(S1z, S0).to_numpy(float), m0.to_numpy(float), equal_nan=True))
        first_join = len(S1.iloc[1:][['r']].join(S0[['x']], how='inner')) == len(S0) - 1            # the first version: a shorter series, no error
        ref.update(frames_on_different_days=refused(lambda: lib.matched_excess(S1.iloc[1:], S0)), frames_on_different_closes=refused(lambda: lib.matched_excess(lib.sleeve_returns(V * 1.1, LVs, C * np.array([1., 1., 1.01, 1., 1., 1.]), F), S0)))
        ok = (before == dict(aligned=True, tz_naive_flows=False, flows_at_0005=False) and all(after.values()) and units and all(v == 'ValueError' for v in ref.values())
              and zones and longer and mz and first_join)
        return ok, (f"V = [100, 110, 165, 160, 0, 50], F = [0, 0, +50, 0, -160, +50]: the first version gave the right returns {before} (wrong without an error for a tz-naive flow "
                    f"index and for flows stamped 00:05); now {after}, equal at all 16 pairs of index resolutions {units}; refused with {sorted(set(ref.values()))}: {sorted(ref)}; "
                    f"the sleeve return is the same with a tz-naive lots value, a New York close and Tokyo flows (the same instants) {zones} and with a close that covers more "
                    f"days {longer}; the matched excess is the same with one frame indexed in Tokyo at ms {mz}; the first version's join of frames on different days gave a "
                    f"shorter series without an error {first_join}")
    R.run('L2-21f', 'flows, lots values and closes are aligned by UTC instant; a flow off the value series\' days, a missing day and mismatched frames are refused, never dropped', f)
    def g():
        # L2 fix round of R4 (verifier finding): PREREG's L2-21 names synthetic ladders. The snapshot's harvest.Ladder on synthetic bars
        # with deposits, withdrawals and sweeps (synth_ladder); the analytic values come from the ladder's own fills.
        dr = dx = 0.; flat_r = flat_x = quiet_x = 0.; nflow = nflat = ntrade = nquiet = nlad = 0; nanpat = True; flat_notrade = True
        for k in range(8):
            D, A, _, _ = synth_ladder(rng_of(21, 70 + k), flows=True); nlad += 1
            S = lib.sleeve_returns(D.value, D.lots_value, D.close, D.flow)
            fin = np.isfinite(A.r.values); nanpat = nanpat and bool(np.array_equal(np.isfinite(S.r.values), fin)) and bool(np.array_equal(np.isfinite(S.x.values), fin))
            dr = max(dr, float(np.max(np.abs(S.r.values[fin] - A.r.values[fin])))); dx = max(dx, float(np.max(np.abs(S.x.values[fin] - A.x.values[fin]))))
            flat = D.flat.values[1:] & fin; tr = D.trades.values[1:] > 0; quiet = ~tr & fin; flat_notrade = flat_notrade and not bool(tr[D.flat.values[1:]].any())
            lots_open = (D.lots_value.shift(1).values[1:] > 0)
            if flat.any(): flat_r = max(flat_r, float(np.max(np.abs(S.r.values[flat])))); flat_x = max(flat_x, float(np.max(np.abs(S.x.values[flat]))))
            if quiet.any(): quiet_x = max(quiet_x, float(np.max(np.abs(S.x.values[quiet]))))
            nflow += int((D.flow != 0).sum()); nflat += int((flat & lots_open & (D.flow.values[1:] != 0)).sum()); ntrade += int(tr.sum()); nquiet += int((quiet & lots_open).sum())
        # without flows: the ladder's value path is the harvest port's with rest memory off (lib_engine._harvest_port, the ladder HV1 scores), and V0.11's three definitions agree
        reg, fix1, post, anchors = v011_sleeve_defs(); dn = dp = 0.
        for k in range(3):
            D, A, b5, gate = synth_ladder(rng_of(21, 80 + k), flows=False)
            r = lib.flow_neutral_returns(D.value); z = pd.Series(0., index=D.index)
            for g_ in (reg(D.value, z, z), fix1(D.value, z, z), post(D.value, z)): dn = max(dn, float(np.max(np.abs(g_.values - r.values))))
            P = LE()._harvest_port(b5, np.full(len(b5), .02), gate5=gate, budget=500., fee_m=.001, min_rule='min10', nrule=0, Nfix=6, rest=False)['daily']
            dp = max(dp, rel(P.value.values, D.value.values), float(np.max(np.abs(P.lots_value.values - D.lots_value.values))), 0. if P.index.equals(D.index) else np.inf)
            dn = max(dn, float(np.max(np.abs(r.values - A.r.values))))
        ok = (dr <= 1e-12 and dx <= 1e-12 and nanpat and flat_r == 0. and flat_x == 0. and quiet_x == 0. and flat_notrade and nflat >= 10 and ntrade >= 40 and nquiet >= 40
              and anchors and dn <= 1e-13 and dp <= 1e-9)
        return ok, (f"{nlad} synthetic harvest ladders (the snapshot's harvest.Ladder on 5-minute bars) with {nflow} deposits, withdrawals and sweeps of all free cash: r equals "
                    f"the analytic value from the ladder's own fills (max |difference| {dr:.1e}) and x the fills' own part (max {dx:.1e}), NaN only on days that start without "
                    f"capital {nanpat}; on the flat days (lots held, no fill {flat_notrade}; {nflat} of them with a flow and lots open) max |r| {flat_r:.1e} and max |x| {flat_x:.1e}; "
                    f"on the {nquiet} days without a fill on which the ladder holds its lots (a constant BTC holding, flows included) max |x| {quiet_x:.1e}; {ntrade} days with fills. "
                    f"Without flows: V0.11's three definitions and the analytic value equal the flow-neutral return (max |difference| {dn:.1e}) and the ladder's daily value and lots "
                    f"value are the harvest port's with rest memory off (max difference {dp:.1e})")
    R.run('L2-21g', 'synthetic harvest ladders with deposits, withdrawals and sweeps: r = 0 on a flat price, r and x equal the analytic values from the fills, x = 0 while the lots are held', g)


def t_l2_21_inputs(R):
    def h():
        # last fix round (finding B-8 of the re-check): a value series whose days are out of order (the previous day is the row before) and a
        # missing flow (read as no flow) still gave wrong returns without an error. The verifier's example, by hand: V = [100, 110, 165,
        # 160, 100, 120], F = [0, 0, +50, 0, -40, 0]; r = [0.1, 5/160, -5/165, -20/120, 0.2]
        idx = pd.date_range('2024-01-01', periods=6, freq='D', tz='UTC'); V = pd.Series([100., 110., 165., 160., 100., 120.], index=idx); F = pd.Series([0., 0., 50., 0., -40., 0.], index=idx)
        want = np.array([.1, 5. / 160., -5. / 165., -20. / 120., .2]); C = pd.Series([100., 101., 99., 103., 104., 102.], index=idx); LVs = V * .5
        good = bool(np.allclose(lib.flow_neutral_returns(V, F).values, want, rtol=0, atol=1e-15)) and bool(np.allclose(lib.sleeve_returns(V, LVs, C, F).r.values, want, rtol=0, atol=1e-15))
        mix = [2, 0, 1, 5, 4, 3]
        def first_version(v, f_):                                        # the version before this round: by position, a missing flow read as 0
            f2 = f_.reindex(v.index).fillna(0.); base = v.shift(1) + f2; r = (v - v.shift(1) - f2) / base; return r.where(base > 0).iloc[1:]
        w0 = first_version(V.iloc[mix], F).reindex(idx[1:]); n_wrong = int((~np.isclose(w0.values.astype(float), want, atol=1e-12)).sum()); nan3 = F.where(F != 50.); r3 = float(first_version(V, nan3).iloc[1])
        S = V.iloc[mix]; dup = pd.Series(V.values, index=idx[[0, 1, 2, 2, 4, 5]])
        ref = dict(days_out_of_order=refused(lambda: lib.flow_neutral_returns(S, F)), out_of_order_without_flows=refused(lambda: lib.flow_neutral_returns(S)), repeated_day=refused(lambda: lib.flow_neutral_returns(dup)),
                   newest_first=refused(lambda: lib.flow_neutral_returns(V.iloc[::-1], F)), sleeve_out_of_order=refused(lambda: lib.sleeve_returns(S, LVs, C, F)),
                   missing_flow=refused(lambda: lib.flow_neutral_returns(V, nan3)), sleeve_missing_flow=refused(lambda: lib.sleeve_returns(V, LVs, C, nan3)), infinite_flow=refused(lambda: lib.flow_neutral_returns(V, F.where(F != 50., np.inf))),
                   missing_flow_off_the_days=refused(lambda: lib.flow_neutral_returns(V.iloc[:5], F.where(F.index != idx[5]))))
        others = lib.flow_neutral_returns(V, F.iloc[mix]).equals(lib.flow_neutral_returns(V, F)) and lib.sleeve_returns(V, LVs.iloc[mix], C.iloc[mix], F.iloc[mix]).equals(lib.sleeve_returns(V, LVs, C, F))
        ok = good and n_wrong >= 3 and r3 == .5 and all(v == 'ValueError' for v in ref.values()) and others
        return ok, (f"V = [100, 110, 165, 160, 100, 120], F = [0, 0, +50, 0, -40, 0]: the returns equal the hand values {good}; before, with the days shuffled {n_wrong} of 5 returns were wrong or missing and with "
                    f"the third flow missing its return was {r3} instead of 0.03125, without an error; now refused with {sorted(set(map(str, ref.values())))}: {sorted(ref)}; flows, lots values and closes given in another "
                    f"order are aligned by their stamps {others}")
    R.run('L2-21h', 'a value series out of time order and a missing flow are refused, never read as something else', h)


# ===================================================================================================================== L2-22
def r3_lots(days0, days1, pnls, costs):
    """a lots table of the harvest port's shape (day0, day1 (NaT while open), closed, pnl, q, spent)"""
    d0 = pd.DatetimeIndex([lib.T(x) for x in days0]); d1 = pd.DatetimeIndex([lib.T(x) if x is not None else pd.NaT for x in days1], tz='UTC')
    cl = np.array([x is not None for x in days1]); q = np.ones(len(d0))
    return pd.DataFrame(dict(day0=d0, day1=d1, closed=cl, pnl=np.where(cl, pnls, np.nan), q=q, spent=np.asarray(costs, float) * q))

def value_path(start, end, yearly):
    """a daily value series whose calendar-year return is `yearly[y]` (a fraction) in each year (geometric within the year)"""
    idx = pd.date_range(start, end, freq='D', tz='UTC'); v = np.empty(len(idx)); x = 1000.
    for i, d in enumerate(idx):
        if i: x *= (1 + yearly.get(d.year, 0.)) ** (1 / 365.)
        v[i] = x
    return pd.Series(v, index=idx)

def direct_verdict(pn, marks, yrs):
    a = np.r_[np.asarray(pn, float), np.asarray(marks, float)]; mu = a.mean(); sd = a.std(ddof=1); t = mu / sd * math.sqrt(len(a))
    return bool(mu > 0 and t >= 2.4 and sum(1 for v in yrs.values() if v > 0) >= 3), t

ROW_WHY = ("the stored R3 row is read only in the acceptance run, under the open vault of the batch that R3_ROW_BATCH names (--s3-batch=<that batch>; the owner's "
           "reading of D-V12-L2-1 item 3 for this stored aggregate, D-V12-L2-11)")

def stored_r3_row():
    """(the stored row of research_8.1/r3.json, '') : the bot's published R3 record, the row that registry.recheck re-marks. With
    R3_ROW_BATCH None (D-V12-L2-11: the row is a fixture) it is read in every run. With R3_ROW_BATCH a batch name it is read only when
    the run names that batch (--s3-batch) and lib.s3_reads opens its vault, which needs the batch's vault_open line in the real
    register; otherwise (None, why) and the checks that use the row are DEFERRED."""
    load = lambda: json.load(open(R3_FILE, encoding='utf-8'))['2022-01-01']
    if R3_ROW_BATCH is None: return load(), ''
    if S3_BATCH[0] != R3_ROW_BATCH: return None, ROW_WHY
    try:
        with lib.s3_reads(R3_ROW_BATCH): return load(), ''
    except lib.S3Refused as e: return None, f'{ROW_WHY}; refused: {e}'

def r3_remark_raw(RG, row, px):
    """registry.r3_remark's own answer with its t left unrounded (the module's round shadowed for one call)"""
    RG.round = lambda v, n=None: v
    try: return RG.r3_remark(row, px)
    finally: del RG.round

def r3_reconstruct(row, ref_px, fee, px=None, first='2022-01-01', last='2026-11-08'):
    """a reference record that reproduces a stored R3 row (research_8.1/r3.json's shape): `closed` closed lots whose mean and SD (ddof 1)
    are the row's (the SD as registry.r3_remark derives it, mean x sqrt(n) / t_closed), half at mean + a and half at mean - a (one at the
    mean when n is odd), closed on days spread over first..last; the row's open lots, each with the cost that gives its stored mark at
    ref_px (mark = ref_px x (1 - fee) / cost - 1); a daily value path whose calendar-year returns (the year's last value over its first)
    are the row's years; a close of px (default ref_px) on every day. Returns (lots, value, close) for lib.r3_record."""
    n = int(row['closed']); m = float(row['mean_closed_pct']) / 100; tc = float(row['t_closed']); sd = m * math.sqrt(n) / tc
    h = n // 2; a = sd * math.sqrt((n - 1) / (2 * h)); pn = np.r_[np.full(h, m + a), np.full(h, m - a), np.full(n - 2 * h, m)]
    d0 = lib.T(first); z = lib.T(last); span = (z - d0).days
    d1 = [d0 + pd.Timedelta(days=int(round(i * span / (n - 1)))) for i in range(n)]
    marks = [float(x) / 100 for x in row['open_mtm_pct']]; costs = [ref_px * (1 - fee) / (1 + x) for x in marks]
    L = r3_lots([x - pd.Timedelta(days=2) for x in d1] + [z - pd.Timedelta(days=30)] * len(marks), d1 + [None] * len(marks), list(pn) + [np.nan] * len(marks), [100.] * n + costs)
    idx = pd.date_range(d0 - pd.Timedelta(days=31), z, freq='D'); v = np.empty(len(idx)); x = 1000.
    yrs = {int(y): float(g) / 100 for y, g in row['years'].items()}
    for y in sorted(set(idx.year)):
        k = np.flatnonzero(idx.year == y); v[k] = x * (1 + yrs.get(y, 0.)) ** (np.arange(len(k)) / max(1, len(k) - 1)); x = v[k[-1]]
    return L, pd.Series(v, index=idx), pd.Series(float(ref_px if px is None else px), index=idx)

def t_l2_22(R):
    RG = lib.snap('registry'); row, row_why = stored_r3_row()
    def a():
        x = RG.r3_remark(row, RG.R3_REF_PX); y = lib.r3_stat(row, RG.R3_REF_PX)
        RG.round = lambda v, n=None: v                               # r3_remark's own unrounded t (the module's round shadowed for one call)
        try: xr = RG.r3_remark(row, RG.R3_REF_PX)
        finally: del RG.round
        same_v = x['passed'] == y['passed']; same_t = x['t'] == y['t']; dt = abs(xr['t'] - y['t_raw']); dm = abs(round(xr['mean_pct'], 3) - y['mean_pct'])
        ok = same_v and same_t and dt == 0. and dm == 0. and y['branch2'] is False and x['passed'] is not None
        return ok, (f'the stored row of research_8.1/r3.json at R3_REF_PX: verdict equal {same_v}; t equal as r3_remark returns it (2 decimals) {same_t}; |unrounded t '
                    f'difference| {dt:.1e}; mean equal {dm == 0.}; the 2% branch does not fire on it {y["branch2"] is False} (r3_remark gives a verdict, not None)')
    if row is None: R.deferred('L2-22a', 'lib.r3_stat on the stored row of research_8.1/r3.json', row_why)
    else: R.run('L2-22a', "on the stored row of research_8.1/r3.json at R3_REF_PX lib.r3_stat reproduces registry.r3_remark's t and verdict exactly", a)
    def b():
        rng = rng_of(22, 0); worst = 0.; agree = 0; n = 0; br = 0; br_ok = True
        for i in range(300):
            nc = int(rng.integers(5, 300)); m = rng.normal(.02, .03); tc = round(float(rng.normal(2., 2.)), 2) or .5
            o = list(np.round(rng.uniform(-30, 1.9, int(rng.integers(0, 25))), 1))
            row = dict(closed=nc, mean_closed_pct=round(m * 100, 3), t_closed=tc, open_mtm_pct=o, years={y: float(rng.normal(5, 30)) for y in range(2022, 2027)})
            px = RG.R3_REF_PX * float(rng.uniform(.6, 1.05))
            x = RG.r3_remark(row, px); y = lib.r3_stat(row, px)
            if x['passed'] is None:
                br += 1; br_ok = br_ok and y['branch2'] is True and y['passed'] in (True, False)
                continue
            RG.round = lambda v, n=None: v
            try: xr = RG.r3_remark(row, px)
            finally: del RG.round
            n += 1; agree += x['passed'] == y['passed'] and x['t'] == y['t']
            if xr['t'] is not None: worst = max(worst, abs(xr['t'] - y['t_raw']))
        return agree == n and worst == 0. and br > 0 and br_ok, (f'300 synthetic rows re-marked at random prices: where r3_remark gives a verdict ({n}) the verdict and t agree in {agree} '
                                                                  f'(max |unrounded t difference| {worst:.1e}); where its 2% branch returns None ({br}) lib gives a verdict and flags branch2: {br_ok}')
    R.run('L2-22b', "the transformed arithmetic is r3_remark's on random rows; the 2% branch is a flag, not a state", b)
    def c():
        rng = rng_of(22, 1); day = '2020-06-15'; end = lib.T(day) - pd.Timedelta(days=1)
        pos = {y: .2 for y in range(2014, 2021)}; close = pd.Series(100., index=pd.date_range('2014-01-01', '2021-01-01', freq='D', tz='UTC'))
        def rec(pn, val=pos, extra=()):
            k = len(pn); d1 = [end - pd.Timedelta(days=int(x)) for x in rng.integers(0, 1500, k)]; d0 = [x - pd.Timedelta(days=20) for x in d1]
            L = r3_lots(d0 + [x[0] for x in extra], d1 + [x[1] for x in extra], list(pn) + [x[2] for x in extra], [100.] * k + [x[3] for x in extra])
            return lib.r3_record(L, value_path('2014-01-01', '2021-01-01', val), close)
        out = {}
        g = lib.r3_gate(rec(rng.normal(.03, .01, 40)), day); out['True (mean > 0, t >> 2.4, 5 positive years)'] = g['passed'] is True
        g = lib.r3_gate(rec(rng.normal(-.01, .01, 40)), day); out['False (mean < 0)'] = g['passed'] is False
        g = lib.r3_gate(rec(rng.normal(.001, .03, 40)), day); out['False (t < 2.4)'] = g['passed'] is False and g['t_raw'] < 2.4
        neg3 = dict(pos); neg3.update({2016: -.3, 2017: -.3, 2018: -.3})
        g = lib.r3_gate(rec(rng.normal(.03, .01, 40), val=neg3), day); out['False (2 of 5 years positive)'] = g['passed'] is False and g['npos'] == 2
        g = lib.r3_gate(rec(rng.normal(.03, .01, 29)), day); out['None (29 lots in the window)'] = g['passed'] is None and g['n'] == 29
        g = lib.r3_gate(rec(rng.normal(.03, .01, 30)), day); out['a verdict at exactly 30 lots (the 30-lot branch)'] = g['passed'] is True and g['n'] == 30
        # open lots marked at the close of day - 1 enter the statistic: equal to a direct pooled computation
        pn = rng.normal(.02, .02, 35); op = [(end - pd.Timedelta(days=5), None, np.nan, c_) for c_ in (95., 103., 120.)]
        r_ = rec(pn, extra=op); g = lib.r3_gate(r_, day)
        marks = [100. * (1 - .0025) / c_ - 1 for c_ in (95., 103., 120.)]
        yrs, _ = lib.r3_years(r_, lib.epoch_day(end)); dv, dt = direct_verdict(pn, marks, yrs)
        out['open lots marked at the previous close, pooled as a direct computation'] = g['n_open'] == 3 and g['passed'] == dv and abs(g['t_raw'] - dt) <= 1e-12 * abs(dt)
        return all(out.values()), '; '.join(f'{k}: {v}' for k, v in out.items())
    R.run('L2-22c', 'synthetic records give passed True / False / None in the constructed cases (the 30-lot branch exercised)', c)
    def d():
        # window, timing, initial state and the expanding reading
        day = lib.T('2021-03-01'); end = day - pd.Timedelta(days=1); close = pd.Series(100., index=pd.date_range('2014-01-01', '2022-01-01', freq='D', tz='UTC'))
        val = value_path('2014-01-01', '2022-01-01', {y: .2 for y in range(2014, 2023)})
        a_ = end - pd.Timedelta(days=1772)                                           # the window's first day (1,773 days ending with day - 1)
        rng = rng_of(22, 2); base = list(rng.normal(.03, .01, 29))
        d1 = [end - pd.Timedelta(days=int(x)) for x in rng.integers(1, 1700, 29)]
        def gate_with(extra_day1, day_=day, expanding=False):
            L = r3_lots([x - pd.Timedelta(days=3) for x in d1 + [extra_day1]], d1 + [extra_day1], base + [.03], [100.] * 30)
            return lib.r3_gate(lib.r3_record(L, val, close), day_, expanding=expanding)
        inside = gate_with(a_)['n'] == 30; outside = gate_with(a_ - pd.Timedelta(days=1))['n'] == 29
        gd = gate_with(day); gn = gate_with(day, day + pd.Timedelta(days=1))                       # a lot closed on day d: open (marked) on day d,
        today = gd['n_closed'] == 29 and gd['n_open'] == 1 and gn['n_closed'] == 30 and gn['n_open'] == 0   # closed from day d + 1
        exp = gate_with(a_ - pd.Timedelta(days=400), expanding=True)['n'] == 30 and gate_with(a_ - pd.Timedelta(days=400))['n'] == 29
        # initial state: open (None) until the record first holds 30 lots
        L = r3_lots([lib.T('2014-02-01') + pd.Timedelta(days=10 * i) for i in range(40)], [lib.T('2014-02-05') + pd.Timedelta(days=10 * i) for i in range(40)], [.03] * 40, [100.] * 40)
        rc = lib.r3_record(L, val, close)
        g = lib.r3_gate_series(rc, pd.date_range('2014-02-01', '2015-06-01', freq='D', tz='UTC'))
        first30 = g.index[g.n >= 30][0]
        init = bool(g.passed[g.index < first30].isna().all()) and g.passed[g.index >= first30].notna().all()
        return inside and outside and today and exp and init, (f'a lot closed on the window\'s first day counts {inside}, one day earlier not {outside}; a lot closed on day d '
                                                              f'is an open lot (marked) on day d and a closed one from day d + 1 (state computed at the close of d - 1) {today}; the expanding reading counts a lot outside '
                                                              f'the rolling window {exp}; open (None) until the record first holds 30 lots {init}')
    R.run('L2-22d', 'the rolling 1,773-day window ending at the previous close, the one-day lag, the initial state and the expanding reading', d)
    def e():
        # the descriptive 2%-branch counter: a constructed record with an open lot marked above +2% on known days; the state never changes by it
        days = pd.date_range('2020-01-01', '2020-03-31', freq='D', tz='UTC'); close = pd.Series(100., index=pd.date_range('2014-01-01', '2021-01-01', freq='D', tz='UTC'))
        hot = days[10:40]                                                              # the close is 106 on these days: the open lot (cost 103) is marked +2.6%
        close.loc[hot - pd.Timedelta(days=1)] = 106.
        val = value_path('2014-01-01', '2021-01-01', {y: .2 for y in range(2014, 2022)}); rng = rng_of(22, 3)
        pn = rng.normal(.03, .01, 40); d1 = [lib.T('2019-06-01') + pd.Timedelta(days=int(i)) for i in range(40)]
        L = r3_lots([x - pd.Timedelta(days=2) for x in d1] + [lib.T('2019-12-01')], d1 + [None], list(pn) + [np.nan], [100.] * 40 + [103.])
        rc = lib.r3_record(L, val, close); g = lib.r3_gate_series(rc, days)
        cnt = int(g.branch2.sum()); flags = lib.r3_gate_flags(g, dict(Q1=(days[0], days[-1])))['Q1']
        same = True
        for d_ in days:
            row = g.loc[d_]; end = lib.epoch_day(d_) - 1; px = close.loc[d_ - pd.Timedelta(days=1)]
            yrs, _ = lib.r3_years(rc, end); dv, dt = direct_verdict(pn, [px * (1 - .0025) / 103. - 1], yrs)
            same = same and row.passed == dv and abs(row.t_raw - dt) <= 1e-12 * abs(dt)
        ok = cnt == len(hot) and set(g.index[g.branch2]) == set(hot) and abs(flags['branch2_share'] - len(hot) / len(days)) < 1e-15 and same and g.passed.notna().all()
        return ok, (f'branch2 flagged on exactly the {len(hot)} constructed days: {cnt == len(hot) and set(g.index[g.branch2]) == set(hot)}; the flags\' share '
                    f'{flags["branch2_share"]:.4f} = {len(hot)}/{len(days)}; on every day the state equals the verdict without any branch (a direct pooled computation) '
                    f'{same} and is never None {bool(g.passed.notna().all())}')
    R.run('L2-22e', 'the descriptive 2%-branch counter counts a constructed record correctly and never changes the gate state', e)
    def f():
        S = lib.r3_size_share
        ok = (S('gated', False, 1.) == 0. and S('gated', None, None) == 1. and S('gated', True, 3.) == 1. and S('buy', False, -5.) == 1.
              and S('soft', False, -1.) == .25 and S('soft', False, -1.96) == 0. and S('soft', False, None) == 0. and S('soft', None, None) == 1.)
        src = open(os.path.join(lib.HERE, 'lib.py'), encoding='utf-8').read()
        cmt = 'V0.12 (L2-22; V0.11 deviation D-B4-3' in src
        pats = all(lib._R3X['src'].count(b) == 1 for a, b in lib.R3_PATTERNS) if lib._R3X else False
        return ok and cmt and pats, f'hvgate.size_for from the snapshot: gated/buy/soft shares as H61-3 writes them {ok}; the transformation patterns each applied once {pats}; the code names D-B4-3 {cmt}'
    R.run('L2-22f', "the gate state maps to each ladder's lot share through the snapshot's hvgate.size_for; counted source patterns", f)
    def g():
        # L2 fix round of R4 (verifier finding on L2-22a): L2-22a checks lib.r3_stat, the arithmetic core, on the stored row; the acceptance
        # test names lib.r3_gate. Here the whole function, end to end, on a reference record rebuilt from the stored row (r3_reconstruct):
        # 246 closed lots with the row's mean and SD, 20 open lots whose costs give the stored marks at R3_REF_PX, a value path with the
        # stored years, the live record's own window (2022-01-01..2026-11-08, 1,773 days) ending the day before the decision day. Run under
        # both readings of the reference ladder's cost level that are open for batch HV (0.25% and 0.30%; L2_OWNER_SESSION.md, proposed
        # entry B): the check does not depend on that choice. Then the record re-marked at 40 other prices against r3_remark at the same price.
        res = {}; g_ = None
        for fee in (.0025, .0030):
            L, val, close = r3_reconstruct(row, RG.R3_REF_PX, fee)
            rec = lib.r3_record(L, val, close, fee=fee, start='2022-01-01'); g_ = lib.r3_gate(rec, '2026-11-09')
            x = RG.r3_remark(row, RG.R3_REF_PX); xr = r3_remark_raw(RG, row, RG.R3_REF_PX)
            yrs, ylist = lib.r3_years(rec, g_['end'])
            years_ok = ylist == [2022, 2023, 2024, 2025, 2026] and sorted(yrs) == ylist and all(abs(yrs[int(y)] - float(v)) <= 1e-9 for y, v in row['years'].items())
            res[fee] = dict(verdict=g_['passed'] == x['passed'] and x['passed'] is not None, t=g_['t'] == x['t'], dt=abs(g_['t_raw'] - xr['t']), mean=g_['mean_pct'] == x['mean_pct'],
                            lots=g_['n'] == x['n'] and g_['n_closed'] == int(row['closed']) and g_['n_open'] == len(row['open_mtm_pct']), years=years_ok, branch2=g_['branch2'] is False)
        window = (lib.T('2026-11-08') - lib.T('2022-01-01')).days + 1 == lib.R3_WINDOW_DAYS and g_['end'] == int(lib.epoch_day(lib.T('2026-11-08')))
        rng = rng_of(22, 10); agree = nv = br = 0; br_ok = True; worst = 0.
        for i in range(40):
            px = RG.R3_REF_PX * float(rng.uniform(.6, 1.25))
            L, val, close = r3_reconstruct(row, RG.R3_REF_PX, .0025, px=px); gg = lib.r3_gate(lib.r3_record(L, val, close, fee=.0025, start='2022-01-01'), '2026-11-09')
            x = RG.r3_remark(row, px)
            if x['passed'] is None:                              # r3_remark's 2% branch: no verdict there; lib gives the verdict and flags the branch
                br += 1; br_ok = br_ok and gg['branch2'] is True and gg['passed'] in (True, False); continue
            xr = r3_remark_raw(RG, row, px); nv += 1; agree += bool(gg['passed'] == x['passed'] and gg['t'] == x['t'] and gg['branch2'] is False); worst = max(worst, abs(gg['t_raw'] - xr['t']))
        dts = max(v['dt'] for v in res.values())
        ok = all(all(v[k] for k in v if k != 'dt') for v in res.values()) and dts <= 1e-12 and window and agree == nv and nv > 0 and br > 0 and br_ok and worst <= 1e-12
        return ok, (f"lib.r3_gate on a reference record rebuilt from the stored row, the decision day 2026-11-09 (window 2022-01-01..2026-11-08 = 1,773 days {window}): under the "
                    f"0.25% reading and under the 0.30% reading alike the verdict equals r3_remark's at R3_REF_PX {all(v['verdict'] for v in res.values())}, t equal as r3_remark "
                    f"returns it (2 decimals) {all(v['t'] for v in res.values())}, |unrounded t difference| {dts:.1e}, mean equal {all(v['mean'] for v in res.values())}, lot counts "
                    f"equal {all(v['lots'] for v in res.values())}, the stored years reproduced {all(v['years'] for v in res.values())}, the 2% flag off "
                    f"{all(v['branch2'] for v in res.values())}; re-marked at 40 prices: where r3_remark gives a verdict ({nv}) verdict and t agree in {agree} (max |unrounded t "
                    f"difference| {worst:.1e}); where its 2% branch gives none ({br}) lib gives a verdict and flags the branch {br_ok}")
    if row is None: R.deferred('L2-22g', 'lib.r3_gate end to end on the stored row', row_why)
    else: R.run('L2-22g', "lib.r3_gate, end to end, reproduces registry.r3_remark's t and verdict on a record rebuilt from the stored row of research_8.1/r3.json", g)
    def h():
        # L2 fix round of R4 (verifier finding): r3_record took the calendar year of each value day in the value index's own zone, while every
        # day number is a UTC day. A value path that falls by 30% inside every UTC calendar year and jumps up on each 1 January: with UTC
        # years no year is positive (passed False). Indexed in New York (the same instants: 00:00 UTC is 19:00 the day before), the first
        # version put each 1 January into the year before, so four of the five years came out positive and the gate passed.
        day = lib.T('2021-03-01'); end = day - pd.Timedelta(days=1); idx = pd.date_range('2014-01-01', '2021-12-31', freq='D', tz='UTC'); v = np.empty(len(idx)); x = 1000.
        for y in sorted(set(idx.year)):
            k = np.flatnonzero(idx.year == y); x *= 1.9; v[k] = x * .7 ** (np.arange(len(k)) / (len(k) - 1)); x = v[k[-1]]
        rng = rng_of(22, 20); pn = rng.normal(.03, .01, 40); d1 = [end - pd.Timedelta(days=int(q)) for q in rng.integers(0, 1500, 40)]
        L = r3_lots([q - pd.Timedelta(days=20) for q in d1], d1, list(pn), [100.] * 40); val = pd.Series(v, index=idx); close = pd.Series(100., index=idx)
        def zoned(tz):
            f_ = (lambda i: pd.DatetimeIndex(i).tz_localize(None)) if tz is None else (lambda i: pd.DatetimeIndex(i).tz_convert(tz))
            Lz = L.copy(); Lz['day0'] = f_(L.day0); Lz['day1'] = f_(L.day1)
            return lib.r3_record(Lz, pd.Series(val.values, index=f_(val.index)), pd.Series(close.values, index=f_(close.index)))
        g_utc = lib.r3_gate(lib.r3_record(L, val, close), day); rec_ny = zoned('America/New_York'); g_ny = lib.r3_gate(rec_ny, day); g_naive = lib.r3_gate(zoned(None), day)
        g_tokyo = lib.r3_gate(zoned('Asia/Tokyo'), day)
        old = dict(rec_ny); old['vyear'] = np.asarray(val.index.tz_convert('America/New_York').year)       # the first version's year of each value day (the 'before')
        g_old = lib.r3_gate(old, day)
        ok = g_utc == g_ny == g_naive == g_tokyo and g_utc['passed'] is False and g_utc['npos'] == 0 and g_old['passed'] is True and g_old['npos'] == 4
        return ok, (f"a value path that falls inside every UTC calendar year: with the record's days indexed in UTC, New York, Tokyo or tz-naive (the same instants) the gate is "
                    f"the same {g_utc == g_ny == g_naive == g_tokyo}: {g_utc['npos']} positive years of 5, passed {g_utc['passed']}; with the first version's local-zone years "
                    f"the New York record had {g_old['npos']} positive years and passed {g_old['passed']}")
    R.run('L2-22h', "the R3 record's calendar years are UTC years whatever zone its series are indexed in (r3_record)", h)


def t_l2_22_missing(R):
    def i():
        # last fix round (finding B-5 of the re-check): section 7 leaves the gate open (None) 'only while the window holds fewer than 30
        # lots'. The first version also returned None, whatever the number of lots, when a lot was open and the close of day - 1 was
        # missing: missing data opened the gate, so the gated ladder bought.
        day = lib.T('2020-06-15'); end = day - pd.Timedelta(days=1); rng = rng_of(22, 30); span = pd.date_range('2014-01-01', '2021-01-01', freq='D', tz='UTC'); full = pd.Series(100., index=span)
        val = value_path('2014-01-01', '2021-01-01', {y: .2 for y in range(2014, 2021)}); d1 = [end - pd.Timedelta(days=int(x)) for x in rng.integers(1, 1500, 60)]
        def rec(n, close, v=val, op=True):
            L = r3_lots([x - pd.Timedelta(days=20) for x in d1[:n]] + ([end - pd.Timedelta(days=5)] if op else []), d1[:n] + ([None] if op else []), list(rng.normal(-.01, .01, n)) + ([np.nan] if op else []), [100.] * (n + op))
            return lib.r3_record(L, v, close)
        gap = full.drop(end); nan_ = full.copy(); nan_.loc[end] = np.nan; short = full[full.index < end]; vgap = val.drop(end)
        base = lib.r3_gate(rec(60, full), day); share = lib.r3_size_share('gated', base['passed'], base['t'])
        ref = dict(no_close=refused(lambda: lib.r3_gate(rec(60, gap), day)), nan_close=refused(lambda: lib.r3_gate(rec(60, nan_), day)), closes_end_early=refused(lambda: lib.r3_gate(rec(60, short), day)),
                   no_value=refused(lambda: lib.r3_gate(rec(60, full, vgap), day)), series=refused(lambda: lib.r3_gate_series(rec(60, gap), pd.date_range('2020-06-10', '2020-06-20', freq='D', tz='UTC'))),
                   closes_out_of_order=refused(lambda: rec(60, full.iloc[::-1])), values_out_of_order=refused(lambda: rec(60, full, val.iloc[::-1])))
        # None stays what section 7 says: fewer than 30 lots, with or without the close; and no open lot needs no close
        few = [lib.r3_gate(rec(28, c_), day) for c_ in (full, gap)]; none_ok = all(g['passed'] is None and g['n'] == 29 and g['why'].startswith('fewer than 30') for g in few)
        noopen = lib.r3_gate(rec(60, gap, op=False), day); shut = noopen['passed'] is False and noopen['n_open'] == 0
        ok = base['passed'] is False and base['n'] == 61 and base['n_open'] == 1 and share == 0. and all(v == 'ValueError' for v in ref.values()) and none_ok and shut
        return ok, (f"60 losing closed lots and one open lot: passed {base['passed']} on {base['n']} lots, lot share {share:g}; without the close of day - 1, with a NaN there, with closes that end before it, or without the "
                    f"reference sleeve's value there: {ref} (before: passed None, so the lot share went to 1 without an error); with fewer than 30 lots None as section 7 writes it, close or no close {none_ok}; without an "
                    f"open lot no close is needed {shut}")
    R.run('L2-22i', 'the gate is open (None) only while the window holds fewer than 30 lots; a missing close or value of day - 1 raises', i)


# ===================================================================================================================== L2-23
def mkbars(rows, day0='2024-01-01', step='5min', stamps=None, unit='ns'):
    """bars from rows (open, high, low, close, volume), right-labelled from day0 00:05 every `step` (or explicit stamps)"""
    idx = pd.DatetimeIndex([lib.T(s) for s in stamps]) if stamps is not None else pd.date_range(lib.T(day0) + pd.Timedelta(minutes=5), periods=len(rows), freq=step)
    a = np.asarray(rows, float)
    return pd.DataFrame(dict(open=a[:, 0], high=a[:, 1], low=a[:, 2], close=a[:, 3], volume=a[:, 4]), index=idx.as_unit(unit))

def port(b5, **kw):
    E = LE(); p = dict(vol5=.02, budget=1000., fee_m=0., half5=2.2e-4, eps=.0005, cap=.1, min_rule='min10', nrule=0, Nfix=4, rest=True)
    p.update(kw); v = p.pop('vol5'); return E._harvest_port(b5, np.full(len(b5), v) if np.ndim(v) == 0 else v, **p)

def buys(r): return r['events'][r['events'].side > 0].reset_index(drop=True)
def sells(r): return r['events'][r['events'].side < 0].reset_index(drop=True)

def hvgate_run(b5, vol=.02, k=1., m=2., w=1., budget=1000., fee=0., eps=.0005, half=2.2e-4, N=4, gate=None, min_usd=10., trace=False, size=1.):
    """the snapshot's hvgate.step driven bar by bar (step b: bar b's low as the lowest ask, its high as the highest bid, its close as the mid,
    ask = close x (1 + half)), with its rest memory. Returns (events, the Ladder). trace=True adds, per case, the first step at which
    hvgate.step's own run triggers one of the cases L2-23 excludes (None where never): a taker buy; a sell and a buy in one step; a
    re-price within the fill bar (the level that rested was traded through, and hvgate.step, which computes the level from the step's
    own close after the step's own sells, moved it by more than 0.5% instead of filling it). hvgate.step has no volume input. size: the
    lot share of each step (a number, or one value per bar)."""
    HV = lib.snap('harvest'); HG = lib.snap('hvgate')
    Ld = HV.Ladder(cash=budget, fee=fee); rest = {}; F = dict(through=eps, maker=fee, taker=fee); ev = []; four = dict(taker=None, sell_and_buy=None, reprice=None)
    C = b5.close.to_numpy(float); Lo = b5.low.to_numpy(float); Hi = b5.high.to_numpy(float)
    for b in range(len(b5)):
        c = float(C[b]); q = dict(bid=c * (1 - half), ask=c * (1 + half), mid=c); lo = float(Lo[b])
        g = True if gate is None else bool(gate[b]); rp = rest.get('rest'); sz = float(size if np.ndim(size) == 0 else size[b])
        st = HG.step(Ld, b, q, lo, float(Hi[b]), vol, g, k, m, w, N, sz, F, min_usd=min_usd, rest=rest)
        for e in st: ev.append((b,) + tuple(e))
        if trace:
            kinds = [e[0] for e in st]
            if four['taker'] is None and any(e[0] == 'buy' and e[5] == 'taker' for e in st): four['taker'] = b
            if four['sell_and_buy'] is None and 'buy' in kinds and 'sell' in kinds: four['sell_and_buy'] = b
            if four['reprice'] is None and rp and 'buy' not in kinds and lo < rp * (1 - eps) and g and len(Ld.lots) < N and Ld.cash > 1e-9:
                lv = Ld.level(vol, k, w)
                if lv is not None and abs(rp / lv - 1) > .005: four['reprice'] = b
    return (ev, Ld, four) if trace else (ev, Ld)

def port_four(r, b5, vol, k=1.):
    """the first bar, per case, at which the port's run triggers one of the four cases L2-23 excludes (None where never): a taker buy
    (element 6); a fill cut by the volume cap (element 5); a sell and a buy in one bar; a re-price within the fill bar (a flat ladder's
    resting level filled in a bar whose close moves its anchor, and with it the level, by more than 0.5%: hvgate.step would re-price
    instead of filling. With lots open and no sell in the bar the level cannot move). The anchor is rebuilt from the port's own events:
    the running maximum of the closes of the bars at which no lot is open after the bar's sells (whole-lot sells: any capped fill is
    flagged by the cap case first)."""
    P = r['events']; n = len(b5); C = b5.close.to_numpy(float); out = dict(taker=None, cap=None, sell_and_buy=None, reprice=None)
    if not len(P): return out
    bar = P.bar.to_numpy(); side = P.side.to_numpy()
    tk = bar[(side > 0) & (P.how.to_numpy() == 2)]; out['taker'] = int(tk[0]) if len(tk) else None
    cp = bar[P.capped.to_numpy() > 0]; out['cap'] = int(cp[0]) if len(cp) else None
    nb = np.bincount(bar[side > 0], minlength=n); ns = np.bincount(bar[side < 0], minlength=n)
    both = np.flatnonzero((nb > 0) & (ns > 0)); out['sell_and_buy'] = int(both[0]) if len(both) else None
    flat = (np.cumsum(nb) - nb - np.cumsum(ns)) == 0
    anchor = np.maximum.accumulate(np.where(flat, C, -np.inf)); s0 = max(k * vol, .01)
    for row in P[(P.side > 0) & (P.how == 1)].itertuples():
        if flat[row.bar] and abs(row.level / (anchor[row.bar] * (1 - min(.6, s0))) - 1) > .005: out['reprice'] = int(row.bar); break
    return out

def first_difference(r, ev, b5, rtol=1e-11):
    """(None, 'equal') when the port's events equal hvgate.step's lot for lot (same bars, sides and prices; quantities and dollars within
    rtol), else (bar, cause) of the first difference. 'E1': the port buys at the level it set at the close of the previous bar, in which
    both bought, and hvgate.step, which places its next level only at this step, does not buy. 'E2': both buy at the same price in a bar
    without a sell, with lots open and a close that differs from the previous close, and the dollars differ (hvgate.step sizes W / N at
    the step's own close). Anything else: 'other'."""
    P = r['events']; H = [(e[0], 1 if e[1] == 'buy' else -1, e[3], e[4], e[5] if e[1] == 'buy' else None) for e in ev]; m = min(len(P), len(H)); i = None
    for j, row in enumerate(P.iloc[:m].itertuples()):
        h = H[j]
        if row.bar != h[0] or row.side != h[1] or abs(row.px - h[2]) > rtol * h[2] or abs(row.q - h[3]) > rtol * h[3] or (h[4] is not None and abs(row.usd - h[4]) > rtol * h[4]): i = j; break
    if i is None and len(P) == len(H): return None, 'equal'
    i = m if i is None else i
    pe = P.iloc[i] if i < len(P) else None; he = H[i] if i < len(H) else None
    b = min(x for x in (None if pe is None else int(pe.bar), None if he is None else int(he[0])) if x is not None)
    pbuy = pe is not None and int(pe.bar) == b and pe.side > 0; hbuy = he is not None and he[0] == b and he[1] > 0
    prev_buy = i > 0 and int(P.bar.iloc[i - 1]) == b - 1 and P.side.iloc[i - 1] > 0                 # the common history: both bought in the bar before
    nopen = int((P.side.iloc[:i] > 0).sum() - (P.side.iloc[:i] < 0).sum()); C = b5.close.to_numpy(float)
    if pbuy and not hbuy and prev_buy and pe.how == 1: return b, 'E1'
    no_sell = not bool(((P.bar.iloc[:i] == b) & (P.side.iloc[:i] < 0)).any())
    if pbuy and hbuy and no_sell and abs(pe.px - he[2]) <= rtol * he[2] and nopen > 0 and b > 0 and C[b] != C[b - 1] and abs(pe.usd - he[4]) > rtol * he[4]: return b, 'E2'
    return b, 'other'

def port_vs_hvgate(b5, vol=.015, N=20, fee=0., cut=True):
    """the port with rest memory and hvgate.step(rest=...) on the same bars, as L2-23's test (b) compares them, with the four excluded
    cases looked for in both runs (port_four; hvgate_run's trace). cut=True: a path on which either run triggers one of the four cases
    is cut before the first such bar (both engines are causal, so the kept bars give the same events), and the kept bars never trigger
    them. Returns dict(equal, bar, cause, bars, cut, four_absent, nbuy, r, ev, Ld)."""
    def both(bb):
        r = port(bb, vol5=vol, fee_m=fee, Nfix=N, budget=1000.); ev, Ld, hf = hvgate_run(bb, vol=vol, N=N, fee=fee, trace=True)
        return r, ev, Ld, [x for x in list(port_four(r, bb, vol).values()) + list(hf.values()) if x is not None]
    r, ev, Ld, hits = both(b5); c = min(hits) if hits else None
    if c is not None and cut and c > 0: b5 = b5.iloc[:c]; r, ev, Ld, hits = both(b5)
    bar, cause = first_difference(r, ev, b5)
    return dict(equal=cause == 'equal', bar=bar, cause=cause, bars=len(b5), cut=c, four_absent=not hits, nbuy=int((r['events'].side > 0).sum()), r=r, ev=ev, Ld=Ld, b5=b5)

def rw_bars(rng, n=2000):
    """random-walk bars without any constraint (close-to-close SD 0.25%, wicks of about 0.2%), unlimited volume"""
    c = 60000. * np.exp(np.cumsum(rng.normal(0, 2.5e-3, n))); o = np.r_[c[0], c[:-1]]
    hi = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 2e-3, n))); lo = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 2e-3, n)))
    return mkbars(np.c_[o, hi, lo, c, np.full(n, 1e12)])

def gen_bars(rng, nbars=3000, vol=.015, k=1., m=2., w=1., budget=1000., fee=0., eps=.0005, half=2.2e-4, N=20, p_dip=.04, e1=False, e2=False):
    """a synthetic bar path that never triggers the four cases L2-23 excludes (the taker branch, the volume cap, a sell and a buy in one
    bar, a re-price within the fill bar), built step by step with the snapshot's hvgate.step as the state oracle: a fill happens only on a
    'dip bar' whose low trades through the resting level while no lot's target is in reach; every other bar's low stays 0.1% above every
    level that could rest. The two further differences of the owner-session decision D-V12-L2-2 are avoided unless allowed:
      E1 (e1=True allows it): a dip bar directly after a buy bar, through the level that the port set at the close of the buy bar
         (hvgate.step places that level only in this step);
      E2 (e2=True allows it): a dip bar with lots open whose close differs from the previous close.
    With both False (the default) this is the fixture of the adopted reading: six cases avoided. Returns the bars, the oracle's event
    list and its Ladder."""
    HV = lib.snap('harvest'); HG = lib.snap('hvgate')
    Ld = HV.Ladder(cash=budget, fee=fee); rest = {}; F = dict(through=eps, maker=fee, taker=fee); ev = []
    rows = []; pc = 60000.; bought = False
    for b in range(nbars):
        rp = rest.get('rest') if rest.get('rest') else None
        nxt = Ld.level(vol, k, w) if (len(Ld.lots) < N and Ld.cash > 1e-9 and Ld.anchor) else None
        guard = max([x for x in (rp, nxt) if x] or [0.])
        tps = [l['tp'] for l in Ld.lots]; tmin = min(tps) if tps else np.inf
        quiet = pc * 1.0005 < tmin * (1 + eps) * (1 - 1e-4)                       # no lot's target in reach of a dip bar's high
        lvl = None
        if rp is not None and not bought: lvl = rp                                 # the level that rests in both engines
        elif e1 and bought and nxt is not None and Ld.cash >= 10. * N: lvl = nxt   # E1: the level the port set at the close of the buy bar
        dip = lvl is not None and rng.random() < (.5 if bought else p_dip) and quiet      # (the draw before the target test: the R4 fixtures' own stream)
        if dip:
            c = pc; o = pc
            if e2 and Ld.lots:                                                     # E2: lots open and the close moves (above the level, every target out of reach)
                c = min(max(pc * math.exp(rng.normal(0., 1.5e-3)), lvl * 1.003), tmin * (1 + eps) * (1 - 1e-4) / 1.0005 * (1 - 1e-6))
            lo = lvl * (1 - eps) * (1 - rng.uniform(2e-4, 3e-3)); hi = max(o, c) * (1 + min(abs(rng.normal(0, 3e-4)), 4e-4))
        else:
            c = pc * math.exp(rng.normal(2e-5, 2e-3)); o = pc
            lo = min(o, c) * (1 - abs(rng.normal(0, 8e-4))); hi = max(o, c) * (1 + abs(rng.normal(0, 8e-4)))
            if guard > 0 and lo < guard * 1.001:
                lo = guard * 1.001 * (1 + abs(rng.normal(0, 2e-4))); c = max(c, lo * (1 + 1e-4)); o = max(o, lo); hi = max(hi, c, o)
        rows.append((o, hi, lo, c, 1e12))
        q = dict(bid=c * (1 - half), ask=c * (1 + half), mid=c)
        st = HG.step(Ld, b, q, lo, hi, vol, True, k, m, w, N, 1., F, min_usd=10., rest=rest)
        bought = any(e[0] == 'buy' for e in st)
        for e in st: ev.append((b,) + tuple(e))
        pc = c
    return mkbars(rows), ev, Ld

def compare_events(r, ev, rtol=1e-11):
    """the port's events against hvgate's: same bars, sides and prices, quantities and dollars within rtol"""
    P = r['events']; H = [(e[0], 1 if e[1] == 'buy' else -1, e[3], e[4], e[5] if e[1] == 'buy' else None) for e in ev]
    if len(P) != len(H): return False, f'{len(P)} port events vs {len(H)} hvgate events'
    for i, (row, h) in enumerate(zip(P.itertuples(), H)):
        if row.bar != h[0] or row.side != h[1] or abs(row.px - h[2]) > rtol * h[2] or abs(row.q - h[3]) > rtol * h[3] or (h[4] is not None and abs(row.usd - h[4]) > rtol * h[4]):
            return False, f'event {i} differs: port {(row.bar, row.side, row.px, row.q, row.usd)} hvgate {h}'
    return True, f'{len(P)} events equal'

def t_l2_23(R):
    E = LE()
    def a():
        # bar 0 closes at 100 (the level 98 rests); bar 1's close sets a new anchor (103) and its low (100.5) is under the new anchor's level
        # (100.94 x (1 - 0.0005) = 100.89) but above the resting one (98): harvest_engine's same-bar arithmetic fills in bar 1 at 100.94 (the
        # look-ahead); the port with rest memory does not, re-prices at bar 1's close and fills in bar 2 at 100.94
        b5 = mkbars([(100, 100, 100, 100, 1e9), (100, 104, 100.5, 103, 1e9), (103, 103, 100.8, 101.5, 1e9), (101.5, 101.6, 101.4, 101.5, 1e9)])
        on = buys(port(b5)); off = buys(port(b5, rest=False))
        day, _ = E.engine_days(b5.index)
        h = E.harvest_engine(b5.high.values, b5.low.values, b5.close.values, b5.volume.values, np.full(4, .02), np.ones(4, bool), np.ones(4), np.full(4, 2.), np.ones(4),
                             4, 0., .0005, .1, 1000., 0, 4, day, int(day[-1]) + 1, 10., 0.)
        lv = 103 * .98
        ok = (len(on) == 1 and on.bar[0] == 2 and abs(on.px[0] - lv) < 1e-9 and len(off) == 1 and off.bar[0] == 1 and abs(off.px[0] - lv) < 1e-9
              and list(h[5]) == [1] and abs(h[7][0] - lv) < 1e-9)
        return ok, (f'rest memory: one buy, in bar {on.bar[0] if len(on) else None} (the bar after the one whose close set the anchor) at the re-priced level; '
                    f'same-bar arithmetic (port with rest off and lib_engine.harvest_engine alike): in bar {off.bar[0] if len(off) else None}, the bar that set the anchor')
    R.run('L2-23a', 'no fill in the bar that set the anchor (rest memory), where the frozen same-bar arithmetic fills', a)
    FAM = {}
    def families():
        """the paths of the as-written record, computed once: A, random-walk bars; B, constructed bars that avoid the four cases and E2
        but not E1; C, constructed bars that avoid the four cases and E1 but not E2; each compared by port_vs_hvgate, which cuts a path
        before the first bar where either run would trigger one of the four cases"""
        if not FAM:
            FAM['A'] = [port_vs_hvgate(rw_bars(rng_of(23, 500 + kk)), fee=0. if kk % 3 else .0025) for kk in range(30)]
            FAM['B'] = [port_vs_hvgate(gen_bars(rng_of(23, 300 + kk), fee=0. if kk % 3 else .0025, e1=True)[0], fee=0. if kk % 3 else .0025) for kk in range(12)]
            FAM['C'] = [port_vs_hvgate(gen_bars(rng_of(23, 400 + kk), fee=0. if kk % 3 else .0025, e2=True)[0], fee=0. if kk % 3 else .0025) for kk in range(12)]
        return FAM
    def count(xs, key='cause'):
        c = {}
        for x in xs: c[x[key]] = c.get(x[key], 0) + 1
        return dict(sorted(c.items()))
    def as_written():
        # PREREG-2's L2-23 test (b) as it is written: bars that never trigger the taker branch, the volume cap, a sell and a buy in the same
        # bar, or a re-price within the fill bar, and nothing else excluded. Owner-session decision D-V12-L2-2: expected not to hold; the
        # result is recorded as it comes out and never replaced.
        Fm = families(); allp = Fm['A'] + Fm['B'] + Fm['C']; n = len(allp); neq = sum(x['equal'] for x in allp)
        four = all(x['four_absent'] for x in allp); ncut = sum(x['cut'] is not None for x in allp); bars = sorted(x['bars'] for x in allp)
        before = [int((x['r']['events'].bar < x['bar']).sum()) for x in allp if x['bar'] is not None]      # events that agree before the first difference
        det = (f"PREREG-2's L2-23 test (b) as written, on synthetic bars that never trigger the taker branch, the volume cap, a sell and a buy in the same bar, or a "
               f"re-price within the fill bar. Paths tried: {n} (30 random-walk paths of 2,000 bars; 12 constructed paths of 3,000 bars that also avoid E2 but not E1; 12 that "
               f"also avoid E1 but not E2). The four cases are absent in both runs on every path: {four} (paths cut before a bar where one would occur: {ncut}; bars per path "
               f"{bars[0]:,} to {bars[-1]:,}). The port equals hvgate.step(rest=...) lot for lot on {neq} of {n} paths. Cause of the first difference: {count(allp)} "
               f"(random-walk paths {count(Fm['A'])}; E2 avoided {count(Fm['B'])}; E1 avoided {count(Fm['C'])}); events that agree before it, per path: "
               f"{min(before) if before else 0} to {max(before) if before else 0}. E1: after a fill hvgate.step places the next level only at its next step. E2: it "
               f"sizes W / N at the step's own close also without a sell in the step. The port follows section 7, element 3, and is unchanged (D-V12-L2-2); the adopted "
               f"reading is L2-23b-adopted, L2-23c and L2-23d")
        return neq == n, det
    R.record('L2-23b-as-written', 'as PREREG-2 writes it: with rest memory the port equals hvgate.step(rest=...) lot for lot on synthetic bars that never trigger the four listed cases', as_written)
    def b():
        rs = []; nb = ns = 0; worst = ''
        for kk in range(12):
            rng = rng_of(23, kk); fee = 0. if kk % 3 else .0025
            b5, ev0, _ = gen_bars(rng, fee=fee)                       # neither E1 nor E2 allowed: the six cases avoided
            x = port_vs_hvgate(b5, fee=fee, cut=False); r = x['r']; ev = x['ev']; Ld = x['Ld']
            P = r['events']; bb = P[P.side > 0].bar.values; sb = set(P[P.side < 0].bar.values.tolist())
            clean = dict(four_cases=x['four_absent'] and x['cut'] is None, taker=int((P.how == 2).sum()) == 0 and not any(e[1] == 'buy' and e[6] == 'taker' for e in ev),
                         capped=int(P.capped.sum()) == 0, sell_and_buy=not any(y in sb for y in bb), buy_after_buy=not any((y + 1) in set(bb.tolist()) for y in bb))
            C = b5.close.values; nopen = 0; e2 = True                     # E2: every fill with lots open happens on a bar whose close equals the previous one
            for row in P.itertuples():
                if row.side > 0:
                    if nopen > 0 and C[row.bar] != C[row.bar - 1]: e2 = False
                    nopen += 1
                else: nopen -= 1
            clean['moved_close_fill'] = e2
            okc, det = compare_events(r, ev)
            vend = r['daily'].value.iloc[-1]; hend = Ld.cash + sum(l['q'] for l in Ld.lots) * float(b5.close.iloc[-1])
            rs.append((okc and x['equal'] and ev == ev0 and all(clean.values()) and abs(vend - hend) <= 1e-9 * hend, det, clean)); nb += len(bb); ns += len(sb)
            if not rs[-1][0]: worst = f'path {kk}: {det} {clean}'
        ok = all(y[0] for y in rs)
        return ok, (f'the adopted reading (D-V12-L2-2 item 3, a counted variant): 12 synthetic paths of 3,000 bars (fees 0% and 0.25%) that avoid six cases, the four of '
                    f'L2-23, E1 and E2: {nb} buys and {ns} sell bars; the port equals hvgate.step(rest=...) lot for lot on every path, the end values too: {ok}; the six cases '
                    f'absent on every path, in both runs: {all(all(y[2].values()) for y in rs)} {worst}')
    R.run('L2-23b-adopted', 'the adopted reading: with rest memory the port equals hvgate.step(rest=...) lot for lot on synthetic bars that avoid six cases (the four, E1 and E2)', b)
    def c():
        out = {}; det = {}        # det: each fixture triggers its own case, by the detectors of the as-written check
        # (1) taker branch (element 6): the gate is closed on day 1 while the price falls under the level; the gate opens on day 2 under it
        # bar 3's low (95.7) would fill a next level taken from the lot's level (98 x 0.98 = 96.04); taken from the fill price it is 0.98 x px
        # = 93.61, which bar 4's low (93.5) fills, as a maker buy
        b5 = mkbars([(100, 100, 100, 100, 1e9), (100, 100, 95, 95, 1e9), (95.5, 96, 95.2, 95.8, 1e9), (95.8, 96, 95.7, 95.9, 1e9), (95.9, 95.9, 93.5, 95.9, 1e9)],
                    stamps=['2024-01-01 00:05', '2024-01-01 00:10', '2024-01-02 00:05', '2024-01-02 00:10', '2024-01-02 00:15'])
        gate = np.array([False, False, True, True, True])
        r = port(b5, gate5=gate, fee_t=.0025); B = buys(r)
        px = 95.5 * (1 + 2.2e-4); q = 250. / (px * 1.0025); lv = 98.; nxt = px * (1 - .02)
        lot = r['lots'].iloc[0] if len(r['lots']) else None
        e6 = (len(B) == 2 and B.bar[0] == 2 and B.how[0] == 2 and abs(B.px[0] - px) < 1e-12 * px and abs(B.q[0] - q) < 1e-12 * q and abs(B.usd[0] - 250.) < 1e-9
              and abs(lot.level - lv) < 1e-12 and abs(lot.tp - lv * 1.04) < 1e-9 and B.bar[1] == 4 and B.how[1] == 1 and abs(B.px[1] - nxt) < 1e-12 * nxt)
        ev, _ = hvgate_run(b5, gate=gate, fee=.0025)
        hb = [e for e in ev if e[1] == 'buy']
        out['taker'] = (e6, hb and hb[0][0] == 2 and hb[0][6] == 'taker' and abs(hb[0][3] - 95.8 * (1 + 2.2e-4)) < 1e-9)
        det['taker'] = port_four(r, b5, .02)['taker'] == 2
        # (2) volume cap (element 5): a partial buy (10% of the bar's volume), a buy too small to fill (under 20% of the lot), a partial sell
        b5 = mkbars([(100, 100, 100, 100, 1e9), (100, 100, 97.9, 99, 15.), (99, 99, 95.9, 99, 1.), (99, 99, 98.9, 99, 1e9), (99, 99, 95.9, 99, 100.),
                     (99, 102.1, 99, 102, 5.), (102, 102.1, 101.9, 102, 1e9)])
        r = port(b5); B = buys(r); S = sells(r)
        a1 = .1 * 15. * 98.; q1 = a1 / 98.
        W2 = (1000. - a1) + q1 * 99.; Z2 = min(1000. - a1, W2 / 4.); lv2 = 98. * .98; q2 = Z2 / lv2
        e5 = (len(B) == 2 and B.bar[0] == 1 and abs(B.usd[0] - a1) < 1e-9 and B.capped[0] == 1 and B.bar[1] == 4 and abs(B.usd[1] - Z2) < 1e-9 * Z2 and abs(B.px[1] - lv2) < 1e-12
              and len(S) >= 3 and S.bar[0] == 5 and abs(S.q[0] - min(q1, .5)) < 1e-12 and S.capped[0] == 1 and abs(S.px[0] - 98. * 1.04) < 1e-9)
        lots = r['lots']; full = lots.loc[lots.closed].iloc[0] if lots.closed.any() else None
        e5 = e5 and full is not None and full.parts == 2 and abs(full.pnl - (98. * 1.04 / 98. - 1)) < 1e-12
        ev, _ = hvgate_run(b5)
        out['volume cap'] = (e5, any(e[1] == 'buy' and abs(e[5] - 250.) < 1e-9 for e in ev))
        det['volume cap'] = port_four(r, b5, .02)['cap'] == 1
        # (3) a sell and a buy in the same bar (element 3): lot 1 sells at its target and the second level, resting from the previous close, fills
        b5 = mkbars([(100, 100, 100, 100, 1e9), (100, 100, 97.9, 99, 1e9), (99, 102, 95.9, 100, 1e9), (99.5, 99.6, 99.4, 99.5, 1e9)])   # bar 3 stays under lot 2's target
        r = port(b5); B = buys(r); S = sells(r)
        q1 = 250. / 98.; W = 750. + q1 * 99.; Z = min(750., W / 4.); lv2 = 98. * .98
        e3 = (len(B) == 2 and B.bar[1] == 2 and abs(B.px[1] - lv2) < 1e-12 and abs(B.usd[1] - Z) < 1e-9 * Z and len(S) == 1 and S.bar[0] == 2 and abs(S.px[0] - 101.92) < 1e-9)
        ev, _ = hvgate_run(b5)
        out['sell and buy in one bar'] = (e3, not any(e[1] == 'buy' and e[0] == 2 for e in ev))
        det['sell and buy in one bar'] = port_four(r, b5, .02)['sell_and_buy'] == 2
        # (4) a re-price within the fill bar (element 3): the low trades through the resting level and the close raises the flat ladder's anchor by 1%
        b5 = mkbars([(100, 100, 100, 100, 1e9), (100, 101.2, 97.9, 101, 1e9), (101, 101.1, 100.9, 101, 1e9)])
        r = port(b5); B = buys(r); lot = r['lots'].iloc[0] if len(r['lots']) else None
        e3b = len(B) == 1 and B.bar[0] == 1 and abs(B.px[0] - 98.) < 1e-12 and abs(B.usd[0] - 250.) < 1e-9 and abs(lot.tp - 98. * 1.04) < 1e-9
        ev, _ = hvgate_run(b5)
        out['re-price within the fill bar'] = (e3b, not any(e[1] == 'buy' and e[0] == 1 for e in ev))
        det['re-price within the fill bar'] = port_four(r, b5, .02)['reprice'] == 1 and hvgate_run(b5, trace=True)[2]['reprice'] == 1
        # (E1, owner-session decision D-V12-L2-2) a buy in the bar after a buy: the port's next level rests from the close of the buy bar; hvgate places it one step later
        b5 = mkbars([(100, 100, 100, 100, 1e9), (100, 100, 97.9, 98.5, 1e9), (98.5, 98.6, 95.9, 98.5, 1e9), (98.5, 98.6, 95.9, 98.5, 1e9)])
        r = port(b5); B = buys(r); W = 750. + (250. / 98.) * 98.5; Z = min(750., W / 4.)
        e1 = len(B) == 2 and B.bar[1] == 2 and B.how[1] == 1 and abs(B.px[1] - 98. * .98) < 1e-12 and abs(B.usd[1] - Z) < 1e-9 * Z
        ev, _ = hvgate_run(b5); hb = [e[0] for e in ev if e[1] == 'buy']
        out['E1, a buy in the bar after a buy'] = (e1, hb == [1, 3])
        x = port_vs_hvgate(b5, vol=.02, N=4); det['E1'] = x['cause'] == 'E1' and x['bar'] == 2 and x['four_absent'] and x['cut'] is None
        # (E2, owner-session decision D-V12-L2-2) a fill with lots open on a bar whose close differs from the previous one: the port sizes at the previous close
        b5 = mkbars([(100, 100, 100, 100, 1e9), (100, 100, 97.9, 99, 1e9), (99, 99.1, 98.5, 99, 1e9), (99, 99.1, 95.9, 97, 1e9)])
        r = port(b5); B = buys(r); q1 = 250. / 98.; Zp = min(750., (750. + q1 * 99.) / 4.); Zh = min(750., (750. + q1 * 97.) / 4.)
        e2 = len(B) == 2 and B.bar[1] == 3 and B.how[1] == 1 and abs(B.px[1] - 98. * .98) < 1e-12 and abs(B.usd[1] - Zp) < 1e-9 * Zp
        ev, _ = hvgate_run(b5); hb = [e for e in ev if e[1] == 'buy']
        out['E2, a fill with lots open and a moved close'] = (e2, len(hb) == 2 and abs(hb[1][5] - Zh) < 1e-9 * Zh and abs(Zh - Zp) > 1e-6)
        x = port_vs_hvgate(b5, vol=.02, N=4); det['E2'] = x['cause'] == 'E2' and x['bar'] == 3 and x['four_absent'] and x['cut'] is None
        ok = len(out) == 6 and all(v[0] and v[1] for v in out.values()) and len(det) == 6 and all(det.values())
        return ok, '; '.join(f'{k}: the port has the expected values of elements 3, 5 and 6 {v[0]}, hvgate.step differs there {bool(v[1])}' for k, v in out.items()) + \
            f'; each fixture triggers its own case, by the detectors of the as-written check (for E1 and E2 none of the four listed cases, and the first difference is E1 or E2): {det}'
    R.run('L2-23c', 'one fixture per case, six (the four of L2-23: taker, volume cap, sell and buy in one bar, re-price within the fill bar; E1 and E2 of D-V12-L2-2), with the expected values of elements 3, 5 and 6', c)
    def d():
        res = []; worst = 0.
        for kk in range(10):
            rng = rng_of(23, 100 + kk); n = 288 * 12
            c = 60000. * np.exp(np.cumsum(rng.normal(0, 2e-3, n))); o = np.r_[c[0], c[:-1]]
            hi = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 1.5e-3, n))); lo = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 1.5e-3, n)))
            vv = np.where(rng.random(n) < .05, 0., rng.lognormal(-1.5, 1.2, n))          # some bars without a trade, many small volumes (the cap binds)
            b5 = pd.DataFrame(dict(open=o, high=hi, low=lo, close=c, volume=vv), index=pd.date_range('2024-01-01 00:05', periods=n, freq='5min', tz='UTC'))
            day, days = E.engine_days(b5.index); nd = len(days)
            vol = np.where(day < 1, np.nan, np.repeat(rng.uniform(.01, .04, nd), 288)[:n]); gate = np.repeat(rng.random(nd) < .8, 288)[:n]
            km = np.repeat(rng.choice([.5, 1., 1.5], nd), 288)[:n]; mm = np.repeat(rng.choice([1., 2., 3.], nd), 288)[:n]; ww = np.repeat(rng.choice([1., 1.2], nd), 288)[:n]
            N = [20, 6, 3][kk % 3]; fee = [0., .0025, .001][kk % 3]; minbtc = [0., .00026][kk % 2]; mr = 'min10' if minbtc == 0. else 'cexmin'
            h = E.harvest_engine(b5.high.values, b5.low.values, b5.close.values, b5.volume.values, vol, gate, km, mm, ww, N, fee, .0005, .1, 1000., 0, n, day, nd, 10., minbtc)
            r = E._harvest_port(b5, vol, gate5=gate, budget=1000., fee_m=fee, k5=km, m5=mm, w5=ww, eps=.0005, cap=.1, min_rule=mr, nrule=0, Nfix=N, rest=False)
            P = r['events']
            same_eq = np.array_equal(h[0], r['daily'].value.reindex(days).values, equal_nan=True)
            same_ev = len(h[5]) == len(P) and np.array_equal(h[5], P.bar.values) and np.array_equal(h[6], P.side.values) and np.array_equal(h[7], P.px.values) and np.array_equal(h[8], P.q.values)
            same_pnl = np.array_equal(h[1], r['pnl']); same_open = h[2] == r['open_end']['n'] and np.array_equal(h[3], r['open_end']['ent']) and np.array_equal(h[4], r['open_end']['q'])
            res.append(same_eq and same_ev and same_pnl and same_open)
            worst = max(worst, int(P.capped.sum()))
        return all(res), f'10 random paths of 12 days (bars without a trade, the volume cap binding on {worst}+ fills of a path, gates, NaN vol, varying k, m, widen, N 20/6/3, fees 0/0.25%/0.1%, min10 and cexmin): daily equity, event log, closed pnl and open lots identical to lib_engine.harvest_engine on {sum(res)} of 10'
    R.run('L2-23d', 'with rest memory off the port equals lib_engine.harvest_engine lot for lot (as b4_core\'s port did)', d)
    def e():
        bad = []
        for kk in range(4):
            rng = rng_of(23, 200 + kk); n = 288 * 8; c = 60000. * np.exp(np.cumsum(rng.normal(0, 2e-3, n))); o = np.r_[c[0], c[:-1]]
            b5 = pd.DataFrame(dict(open=o, high=np.maximum(o, c) * 1.0015, low=np.minimum(o, c) * .9985, close=c, volume=np.full(n, 1e9)),
                              index=pd.date_range('2024-01-01 00:05', periods=n, freq='5min', tz='UTC'))
            r = port(b5, vol5=.015, Nfix=20)
            for row in r['events'][r['events'].side > 0].itertuples():
                if row.how == 1:
                    prev_max = float(b5.close.values[:row.bar].max())
                    if row.level > prev_max * (1 - .015) * (1 + 1e-12) and (r['lots'].loc[row.id].level == row.level): bad.append((kk, row.bar))
        return not bad, f'4 random paths: no resting level that filled exceeds the highest close before its bar x (1 - s0) (it was set from state known at the previous close): {not bad}'
    R.run('L2-23e', 'on random bars every filled level was set from closes before its bar (no same-bar anchor)', e)
    def f():
        with lib.temp_register() as REG:
            b5 = mkbars([(100, 100, 100, 100, 1e9), (100, 100, 97.9, 99, 1e9)])
            try: E.harvest_port(b5, np.full(2, .02)); refused = False
            except lib.UnregisteredTrial: refused = True
            key = REG.register('infrastructure', 'L2-23 port (test_r4)', dict(t='r4p'), ('2024-01-01', '2024-01-02'), [], kind='test', label='exploratory')
            ran = len(E.harvest_port(b5, np.full(2, .02), key=key, min_rule='min10', nrule=0, Nfix=4)['events']) == 1
        src = open(os.path.join(lib.HERE, 'lib_engine.py'), encoding='utf-8').read()
        cmt = 'V0.12 fix (L2-23; V0.11\'s harvest port' in src and 'out/B4 D-B4-3' in src
        try: E._harvest_port(b5, np.full(2, .02), min_rule='auto'); named = False
        except ValueError: named = True
        return refused and ran and cmt and named, f'the guarded entry refuses without a key {refused} and runs with one {ran}; a named minimum rule is required {named}; the fix names its V0.11 source {cmt}'
    R.run('L2-23f', 'the port is a guarded backtest entry point; named minimum rule; the fix comment', f)
    def g():
        # element 9: N = min(20, floor(value / (cexmin x 1.02))) set at each close, on flat bars (no trade happens: the level is never reached)
        out = []
        for budget, px, want in ((500., 60000., 20), (500., 94000., 20), (500., 126000., 14), (42.5, 40000., 4), (42.5, 60000., 2), (42.5, 100000., 1)):
            b5 = mkbars([(px, px, px, px, 1e9)] * 6)
            r = port(b5, budget=budget, min_rule='cexmin', nrule=1, Nfix=20)
            N = int(r['daily'].N.dropna().iloc[-1]); exp_ = min(20, int(budget / (max(10., .00026 * px) * 1.02)))
            out.append((budget, int(px), N, N == exp_ == want))
        return all(x[3] for x in out), '; '.join(f'sleeve {b} USD at {p:,}: N {n} (expected {"yes" if ok else "no"})' for b, p, n, ok in out) + ' (PREREG-2 2.6\'s lot arithmetic)'
    R.run('L2-23g', "element 9's lot rule at the close: N = min(20, floor(value / (cexmin x 1.02))), PREREG-2 2.6's numbers", g)
    def h():
        # the diagnosis behind D-V12-L2-2, as a pass/fail check: on bars that avoid the four listed cases every first difference between the
        # port and hvgate.step is E1 or E2, each of the two alone breaks the equality, and where neither can occur (one lot: no lot sizing
        # against open lots, no consecutive buys) the two agree on the same unconstrained random bars
        Fm = families(); cA, cB, cC = count(Fm['A']), count(Fm['B']), count(Fm['C'])
        one = [port_vs_hvgate(rw_bars(rng_of(23, 500 + kk)), N=1, fee=0. if kk % 3 else .0025) for kk in range(30)]; c1 = count(one)
        four = all(x['four_absent'] for v in Fm.values() for x in v) and all(x['four_absent'] for x in one)
        known = set(cA) <= {'E1', 'E2', 'equal'} and set(cB) == {'E1'} and set(cC) == {'E2'} and ('E1' in cA or 'E2' in cA)
        ok = known and four and c1 == {'equal': 30}
        return ok, (f'30 unconstrained random-walk paths of 2,000 bars, N = 20: first difference {cA}; 12 constructed paths that avoid the four cases and E2 but not E1: {cB}; '
                    f'12 that avoid the four cases and E1 but not E2: {cC}; no difference of another kind {known}; the four listed cases absent in both runs on every kept '
                    f'path {four}; with N = 1 on the same random-walk bars (no lot sizing against open lots, no consecutive buys): {c1}')
    R.run('L2-23h', 'on bars that avoid the four listed cases every first difference from hvgate.step is E1 or E2 (D-V12-L2-2); with one lot the two agree', h)
    def i():
        # L2 fix round of R4 (verifier finding): engine_days floored a tz-aware bar index in its own zone and converted to UTC afterwards, so
        # bars indexed in another zone (the same instants) got engine days that began at local midnight and the port's daily table closed on
        # the wrong bars. Three UTC days of bars, indexed in UTC, Tokyo, New York and tz-naive: the same engine days, daily table, events and lots.
        n = 288 * 3; j = np.arange(n); px = 60000 * (1 + .03 * np.sin(j / 60.)); u = pd.date_range('2024-01-01 00:05', periods=n, freq='5min', tz='UTC')
        mk = lambda ix: pd.DataFrame(dict(open=np.r_[px[0], px[:-1]], high=px * 1.002, low=px * .998, close=px, volume=np.full(n, 5.)), index=ix)
        def first_version(index):                                    # sub-batch R4's first version of engine_days (the 'before')
            ii = pd.DatetimeIndex(index); lab = (ii - pd.Timedelta(seconds=1)).floor('D'); d0 = lab[0]
            day = ((lab - d0).days).values.astype(np.int64); days = pd.DatetimeIndex(d0 + pd.to_timedelta(np.arange(int(day[-1]) + 1), unit='D'))
            if days.tz is None: days = days.tz_localize('UTC')
            return day, days.tz_convert('UTC')
        d_u, days_u = E.engine_days(u); r_u = E._harvest_port(mk(u), np.full(n, .02), budget=1000., fee_m=0.); s_u = E._harvest_sleeve(mk(u), np.full(n, .02), np.ones(n, bool), 1000., fee=0., N=4)
        res = {}
        for nm, ix in (('Asia/Tokyo', u.tz_convert('Asia/Tokyo')), ('America/New_York', u.tz_convert('America/New_York')), ('tz-naive', u.tz_localize(None))):
            d_z, days_z = E.engine_days(ix); r_z = E._harvest_port(mk(ix), np.full(n, .02), budget=1000., fee_m=0.); s_z = E._harvest_sleeve(mk(ix), np.full(n, .02), np.ones(n, bool), 1000., fee=0., N=4)
            res[nm] = (bool(np.array_equal(d_z, d_u)) and days_z.equals(days_u), r_z['daily'].equals(r_u['daily']) and r_z['events'].equals(r_u['events']) and r_z['lots'].equals(r_u['lots']),
                       bool(np.array_equal(s_z['day'], s_u['day'])) and bool(np.array_equal(s_z['eq'], s_u['eq'], equal_nan=True)))
        b_day, b_days = first_version(u.tz_convert('Asia/Tokyo'))
        before = len(b_days) == 4 and b_days[0] == lib.T('2023-12-31 15:00') and not np.array_equal(b_day, d_u)
        stamps = (list(lib.epoch_s(days_u)) == [int(lib.epoch_s(lib.T(x))) for x in ('2024-01-01', '2024-01-02', '2024-01-03')] and d_u[287] == 0 and d_u[288] == 1 and len(r_u['daily']) == 3
                  and len(r_u['events']) > 0 and str(E.utc_index(u.tz_localize(None)).tz) == 'UTC')
        ok = all(all(v) for v in res.values()) and before and stamps
        return ok, (f"three UTC days of bars indexed in Tokyo, New York and tz-naive (the same instants): engine_days gives the UTC engine days "
                    f"{all(v[0] for v in res.values())}; the port's daily table, events and lots are those of the UTC index {all(v[1] for v in res.values())}; "
                    f"_harvest_sleeve's days and equity too {all(v[2] for v in res.values())}; three daily rows stamped 00:00 UTC, the bar stamped 00:00 closes the day before "
                    f"{stamps}; the first version gave the Tokyo index 4 engine days starting 2023-12-31 15:00 UTC {before}")
    R.run('L2-23i', 'the engine day of a bar is its UTC engine day whatever zone the bar index is in (engine_days, the port, _harvest_sleeve)', i)


def t_l2_23_inputs(R):
    E = LE()
    def j():
        # last fix round (finding B-6 of the re-check): the compiled kernel has no bounds check, so a per-bar input shorter than the bars was
        # read past its end: a wrong ladder without an error. 40 synthetic days; each per-bar input given for the first 10 days only.
        rng = rng_of(23, 700); n = 288 * 40; c = 60000. * np.exp(np.cumsum(rng.normal(0, 2e-3, n))); o = np.r_[c[0], c[:-1]]
        b5 = mkbars(np.c_[o, np.maximum(o, c) * 1.0015, np.minimum(o, c) * .9985, c, np.full(n, 1e9)]); s = 288 * 10
        full = dict(vol5=np.full(n, .02), gate5=np.ones(n, bool), size5=np.ones(n), half5=np.full(n, 2.2e-4), k5=np.ones(n), m5=np.full(n, 2.), w5=np.ones(n))
        run = lambda **kw: E._harvest_port(b5, **dict(full, budget=1000., fee_m=0., min_rule='min10', nrule=0, Nfix=6) | kw)
        base = run(); out = {}
        for k_ in full: out[k_] = (refused(lambda: run(**{k_: full[k_][:s]})), refused(lambda: run(**{k_: np.r_[full[k_], full[k_][:1]]})), refused(lambda: run(**{k_: np.c_[full[k_], full[k_]]})))
        dated = pd.Series(full['vol5'], index=b5.index); late = pd.Series(full['vol5'], index=b5.index + pd.Timedelta(minutes=5)); hole = full['gate5'].astype(object).copy(); hole[7] = np.nan
        nanv = full['vol5'].copy(); nanv[:300] = np.nan; one_nan = lambda k_: np.where(np.arange(n) == 9, np.nan, full[k_])
        ref = dict(other_stamps=refused(lambda: run(vol5=late)), a_missing_gate=refused(lambda: run(gate5=hole)), **{f'a missing {k_}': refused(lambda k_=k_: run(**{k_: one_nan(k_)})) for k_ in ('size5', 'half5', 'k5', 'm5', 'w5')},
                   no_bar_in_the_window=refused(lambda: run(start='2030-01-01')))
        same = lambda r: r['daily'].equals(base['daily']) and r['events'].equals(base['events'])
        fine = dict(scalars=same(run(vol5=.02, gate5=True, size5=1., half5=2.2e-4, k5=1., m5=2., w5=1.)), defaults=same(run(gate5=None, size5=None, k5=None, m5=None, w5=None)), dated_series=same(run(vol5=dated)),
                    tokyo_stamps=same(run(vol5=pd.Series(dated.values, index=b5.index.tz_convert('Asia/Tokyo')))), undated_series=same(run(vol5=pd.Series(full['vol5']))), a_list=same(run(vol5=list(full['vol5']))),
                    a_volatility_not_known_yet=int(run(vol5=nanv)['events'].bar.min()) >= 300)
        # the frozen same-bar sleeve (V0.11's) had the same gap: its volatility, its gate, and a last bar beyond the data
        H = lambda v=full['vol5'], g=full['gate5'], **k: E._harvest_sleeve(b5, v, g, 1000., fee=0., N=6, **k); sl = dict(vol5=refused(lambda: H(v=full['vol5'][:s])), gate=refused(lambda: H(g=full['gate5'][:s])), e=refused(lambda: H(e=n + 5)), runs=len(H()['ev']) > 0)
        dep = refused(lambda: E._run('cex0', X=dict(dep=np.zeros(7)), short=0., no_rf=True, capital=85.)) if engine_files()[0] else 'ValueError'
        ok = all(v == ('ValueError',) * 3 for v in out.values()) and all(v == 'ValueError' for v in ref.values()) and all(fine.values()) and sl == dict(vol5='ValueError', gate='ValueError', e='ValueError', runs=True) and dep == 'ValueError' and len(base['events']) > 10
        return ok, (f"40 synthetic days: each of {sorted(out)} given for the first 10 days, with one value too many, or as a table, is refused {all(v == ('ValueError',) * 3 for v in out.values())} (before: read past its end, no "
                    f"error); refused too: {ref}; the same ladder ({len(base['events'])} events) from {fine}; lib_engine._harvest_sleeve: {sl}; a deposit array of another length in the engine: {dep}")
    R.run('L2-23j', 'every per-bar input of the harvest kernels has exactly one value per bar, on the bars\' stamps, none missing (a volatility apart); anything else is refused', j)
    def k():
        # last fix round (finding B-7 of the re-check): no test used the port's lot share size5, which HV2's 'soft' and 'gated' ladders need.
        # The snapshot's hvgate.step with the same share on the adopted fixture's bars (the six cases avoided), at budgets where the quarter
        # lot is above the minimum (1,000 USD), and raised to the minimum x 1.02 (300 and 220 USD)
        res = {}; raised = nb_ = 0
        for size in (.25, .5):
            for bud in (1000., 300., 220.):
                eq = 0
                for q in range(3):
                    fee = 0. if q % 3 else .0025; kk = 600 + q + 10 * int(size == .5) + 100 * [1000., 300., 220.].index(bud)
                    b5, _, _ = gen_bars(rng_of(23, kk), nbars=1500, budget=bud, fee=fee); ev, Ld = hvgate_run(b5, vol=.015, N=20, fee=fee, budget=bud, size=size)
                    r = port(b5, vol5=.015, fee_m=fee, Nfix=20, budget=bud, size5=size); same, _ = compare_events(r, ev); B = buys(r); fullb = buys(port(b5, vol5=.015, fee_m=fee, Nfix=20, budget=bud))
                    vend = float(r['daily'].value.iloc[-1]); hend = Ld.cash + sum(l['q'] for l in Ld.lots) * float(b5.close.iloc[-1])
                    eq += same and len(B) > 0 and abs(vend - hend) <= 1e-9 * hend and float(B.usd.iloc[0]) < float(fullb.usd.iloc[0]) - 1e-6; nb_ += len(B); raised += int((np.abs(B.usd - 10.2) < 1e-9).sum())
                res[(size, int(bud))] = eq
        # share 0: no buy; and a share that becomes 0 stops the buys while the open lots go on to their targets
        b5, _, _ = gen_bars(rng_of(23, 990), nbars=1500); cut = 900; sz = np.where(np.arange(1500) < cut, .25, 0.); ev, _ = hvgate_run(b5, vol=.015, N=20, size=sz); r = port(b5, vol5=.015, Nfix=20, size5=sz)
        zero = len(buys(port(b5, vol5=.015, Nfix=20, size5=0.))) == 0; stop, _ = compare_events(r, ev); stop = stop and len(buys(r)) > 0 and int(buys(r).bar.max()) < cut and int(buys(port(b5, vol5=.015, Nfix=20)).bar.max()) >= cut
        ok = all(v == 3 for v in res.values()) and raised > 50 and nb_ - raised > 50 and zero and stop
        return ok, (f"at lot shares 0.25 and 0.5 and budgets of 1,000, 300 and 220 USD the port equals hvgate.step(size=...) lot for lot, the end values too, on {sum(res.values())} of 18 paths of 1,500 bars ({nb_} buys, "
                    f"{raised} of them raised to the minimum x 1.02); the first soft lot is smaller than the full one on each; share 0 buys nothing {zero}; a share that falls to 0 at a bar stops the buys there in both {stop}")
    R.run('L2-23k', "the port's lot share (HV2's 'soft' quarter lot and the shut gate's 0) equals the snapshot's hvgate.step with the same share", k)


def t_k1(R, four):
    """L2-23-K1 (owner-session decision D-V12-L2-2 item 4): K1's line for L2-23 passes only if every part of the adopted reading holds;
    the as-written result stays beside it as recorded"""
    need = ['L2-23a', 'L2-23b-adopted', 'L2-23c', 'L2-23d', 'L2-19:lib_engine._harvest_port', 'L2-19:lib_engine.engine_days']
    st = {r['id']: r['status'] for r in R.rows}; rec = next((r for r in R.rows if r['id'] == 'L2-23b-as-written' and r['status'] == 'RECORDED'), None)
    desc = "K1's line for L2-23 under the adopted reading (D-V12-L2-2 items 3 and 4): every part holds"
    if not four or rec is None or any(k not in st for k in need):
        R.deferred('L2-23-K1', desc, 'its parts did not all run in this invocation (run the file without arguments)'); return
    R.check('L2-23-K1', all(st[k] == 'PASS' for k in need), desc,
            'no fill in the bar that set the anchor (L2-23a) ' + st['L2-23a'] + '; equality with hvgate.step on bars that avoid six cases (L2-23b-adopted) ' + st['L2-23b-adopted']
            + '; one fixture per case, six (L2-23c) ' + st['L2-23c'] + '; equality with lib_engine.harvest_engine with rest memory off (L2-23d) ' + st['L2-23d']
            + '; four resolutions (L2-19: _harvest_port ' + st['L2-19:lib_engine._harvest_port'] + ', engine_days ' + st['L2-19:lib_engine.engine_days'] + '). As written '
            + f"(L2-23b-as-written, RECORDED): the equality {'holds' if rec.get('holds') else 'does not hold'}"
            + ('' if rec.get('holds') else '; the acceptance record lists L2-23 among the checks that do not hold as written'))


# ===================================================================================================================== four resolutions (L2-19)
@four_units('lib.flow_neutral_returns', 'lib.sleeve_returns', 'lib.matched_excess', 'lib._utc_stamps', 'lib._on_value_days')
def fu_sleeve(unit):
    D, ra, xa = synth_book(rng_of(21, 90), n=60, flows=True, unit=unit)
    S = lib.sleeve_returns(D.value, D.lots_value, D.close, D.flow); r = lib.flow_neutral_returns(D.value, D.flow)
    assert lib.epoch_s(S.index)[0] == int(pd.Timestamp('2024-01-02', tz='UTC').timestamp()) and np.all(np.diff(lib.epoch_s(S.index)) == 86400)
    assert S.index.equals(r.index) and np.max(np.abs(S.r.values - ra.values)) <= 1e-12
    # L2 fix round of R4: the flows and the close at every resolution and in other zones (the same instants) give the same frame, on the value series' own index
    for w in l2t.UNITS:
        f2 = pd.Series(D.flow.values, index=D.index.as_unit(w).tz_convert('Asia/Tokyo')); c2 = pd.Series(D.close.values, index=D.index.as_unit(w).tz_localize(None))
        S2 = lib.sleeve_returns(D.value, D.lots_value, c2, f2)
        assert np.array_equal(S2.to_numpy(float), S.to_numpy(float), equal_nan=True) and S2.index.equals(S.index), w
    G, _, _ = synth_book(rng_of(21, 91), n=60, flows=True, unit=unit); G['close'] = D.close.values
    Sg = lib.sleeve_returns(G.value, G.lots_value, G.close, G.flow); m = lib.matched_excess(S, Sg)
    Sg2 = Sg.copy(); Sg2.index = Sg.index.as_unit('s' if unit != 's' else 'ns').tz_convert('America/New_York')
    assert np.array_equal(lib.matched_excess(S, Sg2).to_numpy(float), m.to_numpy(float), equal_nan=True) and m.index.equals(S.index)
    st = lib._utc_stamps(D.index.tz_localize(None)); al = lib._on_value_days(pd.Series(D.flow.values, index=D.index.tz_convert('Asia/Tokyo')), D.index, 'fu_sleeve', flow=True)
    assert str(st.tz) == 'UTC' and st.unit == unit and lib.epoch_s(st)[0] == lib.epoch_s(D.index)[0] and al.index.equals(D.index) and np.array_equal(al.values, D.flow.values)
    return [S, r, m, st, al]

@four_units('lib._check_value_days')
def fu_value_days(unit):
    i = pd.date_range('2024-01-01', periods=4, freq='D', tz='UTC').as_unit(unit); out = []
    for ix in (i, i.tz_convert('Asia/Tokyo'), i.tz_localize(None), i[::-1], i[[0, 1, 1, 3]], i[[1, 0, 2, 3]]): out.append(refused(lambda: lib._check_value_days(ix, 'fu')))
    assert out == [None, None, None, 'ValueError', 'ValueError', 'ValueError'], out
    return out

@four_units('lib_engine._per_bar')
def fu_per_bar(unit):
    E = LE(); i = pd.date_range('2024-01-01 00:05', periods=6, freq='5min', tz='UTC').as_unit(unit); v = np.arange(6.); out = []
    for w in l2t.UNITS:                                                 # the input's own resolution and zone do not matter: the same instants are the same bars
        for z in ('UTC', 'Asia/Tokyo', None):
            j = i.as_unit(w).tz_convert(z) if z else i.as_unit(w).tz_localize(None); a = E._per_bar(pd.Series(v, index=j), 6, E.utc_index(i), 'fu'); assert np.array_equal(a, v) and a.dtype == np.float64, (w, z)
            out.append(refused(lambda: E._per_bar(pd.Series(v, index=j + pd.Timedelta(minutes=5)), 6, E.utc_index(i), 'fu')))
    assert out == ['ValueError'] * 12
    return [E._per_bar(pd.Series(v, index=i), 6, E.utc_index(i), 'fu'), E._per_bar(None, 6, E.utc_index(i), 'fu', True, np.bool_), out]

def r3_fixture_unit(unit, tz='UTC'):
    days1 = [pd.Timestamp('2019-01-01', tz='UTC') + pd.Timedelta(days=13 * i) for i in range(45)]
    L = r3_lots([x - pd.Timedelta(days=5) for x in days1] + [pd.Timestamp('2020-05-01', tz='UTC')], days1 + [None], list(np.linspace(-.01, .05, 45)) + [np.nan], [100.] * 45 + [97.])
    L['day0'] = pd.DatetimeIndex(L.day0).as_unit(unit).tz_convert(tz); L['day1'] = pd.DatetimeIndex(L.day1).as_unit(unit).tz_convert(tz)
    val = value_path('2014-01-01', '2021-01-01', {y: .1 for y in range(2014, 2022)}); val.index = val.index.as_unit(unit).tz_convert(tz)
    close = pd.Series(100., index=pd.date_range('2014-01-01', '2021-01-01', freq='D', tz='UTC').as_unit(unit).tz_convert(tz))
    return lib.r3_record(L, val, close, start=TS('2014-01-01', unit))

@four_units('lib.r3_record', 'lib.r3_gate', 'lib.r3_gate_series', 'lib.r3_gate_flags')
def fu_r3(unit):
    rc = r3_fixture_unit(unit)
    g1 = lib.r3_gate(rc, TS('2020-06-15', unit)); g2 = lib.r3_gate(rc, TS('2020-06-15 09:00', unit, 'Asia/Tokyo'))     # Tokyo 09:00 = 00:00 UTC
    gs = lib.r3_gate_series(rc, pd.date_range('2020-06-01', '2020-06-30', freq='D', tz='UTC').as_unit(unit))
    fl = lib.r3_gate_flags(gs, dict(J=(TS('2020-06-01', unit), TS('2020-06-30', unit))))
    # open at the close of 2020-06-14: the constructed open lot and the lot entered 2020-06-12 that closes on 2020-06-17
    assert g1 == g2 and g1['end'] == int(pd.Timestamp('2020-06-14', tz='UTC').timestamp()) // 86400 and g1['n_open'] == 2 and fl['J']['days'] == 30
    assert lib.epoch_s(gs.index)[0] == int(pd.Timestamp('2020-06-01', tz='UTC').timestamp())
    # L2 fix round of R4: the record's series and lot stamps indexed in New York (the same instants) give the same record and the same gate
    rn = r3_fixture_unit(unit, 'America/New_York')
    assert all(np.array_equal(rn[k], rc[k]) for k in ('d0', 'd1', 'vday', 'vyear', 'cday')) and lib.r3_gate(rn, TS('2020-06-15', unit)) == g1
    return [g1, gs, fl]

@four_units('lib_engine.engine_days', 'lib_engine._harvest_port', 'lib_engine.utc_index')
def fu_port(unit):
    E = LE(); n = 288 * 3; i = np.arange(n); px = 60000 * (1 + .03 * np.sin(i / 60.))
    b5 = pd.DataFrame(dict(open=np.r_[px[0], px[:-1]], high=px * 1.002, low=px * .998, close=px, volume=np.full(n, 5.)),
                      index=pd.date_range('2024-01-01 00:05', periods=n, freq='5min', tz='UTC').as_unit(unit))
    day, days = E.engine_days(b5.index)
    r = E._harvest_port(b5, np.full(n, .02), budget=1000., fee_m=0., start=TS('2024-01-01 06:00', unit, 'Asia/Tokyo'), end=TS('2024-01-02', unit, None))
    assert day[0] == 0 and day[287] == 0 and day[288] == 1 and lib.epoch_s(days)[0] == int(pd.Timestamp('2024-01-01', tz='UTC').timestamp())
    assert r['s'] == 0 and r['e'] == 576 and lib.epoch_s(r['daily'].index)[-1] == int(pd.Timestamp('2024-01-02', tz='UTC').timestamp())     # Tokyo 06:00 = 2023-12-31 21:00 UTC
    ev = r['events']; assert len(ev) and all(lib.epoch_s(pd.DatetimeIndex(ev.t))[j] == lib.epoch_s(b5.index)[ev.bar.values[j]] for j in range(len(ev)))
    # L2 fix round of R4 (verifier finding): the same bars indexed in Tokyo and tz-naive (the same instants) give the same engine days and the same port run
    for z in ('Asia/Tokyo', None):
        bz = b5.copy(); bz.index = b5.index.tz_convert(z) if z else b5.index.tz_localize(None); dz, daysz = E.engine_days(bz.index); uz = E.utc_index(bz.index)
        rz = E._harvest_port(bz, np.full(n, .02), budget=1000., fee_m=0., start=TS('2024-01-01 06:00', unit, 'Asia/Tokyo'), end=TS('2024-01-02', unit, None))
        assert np.array_equal(dz, day) and daysz.equals(days) and str(uz.tz) == 'UTC' and uz.unit == unit and np.array_equal(lib.epoch_s(uz), lib.epoch_s(b5.index)), z
        assert rz['daily'].equals(r['daily']) and rz['events'].equals(ev) and rz['lots'].equals(r['lots']), z
    L = r['lots']                                                       # the lots table in a comparable form (NaN-safe arrays, stamps as indexes)
    return [day, days, r['daily'], ev, L[['bar0', 'level', 'ent', 'q', 'spent', 'tp', 'how', 'got', 'parts', 'pnl', 'bar1']].to_numpy(float),
            pd.DatetimeIndex(L.t0), pd.DatetimeIndex(L.day0), pd.DatetimeIndex(L.t1), pd.DatetimeIndex(L.day1)]

@four_units('lib_engine._end_bar', 'lib_engine._end_guard', 'lib_engine._capv_bars', 'lib_engine.reset_dates', 'lib_engine.bench_key')
def fu_hooks(unit):
    E = LE(); b = pd.DataFrame(index=pd.date_range('2023-12-31 00:05', periods=288 * 4, freq='5min', tz='UTC').as_unit(unit))
    e = E._end_bar(dict(end=TS('2024-01-01 18:00', unit)), b, len(b)); e0 = E._end_bar({}, b, len(b))
    v = E._capv_bars(dict(cap_resets=[(TS('2024-01-01', unit), 85.), (TS('2024-01-02 09:00', unit, 'Asia/Tokyo'), 90.)]), b, len(b))
    rd = E.reset_dates(TS('2014-01-01', unit), TS('2016-06-30', unit, 'Asia/Tokyo'), 'year'); k = E.bench_key('V7ns', 85., 'cex0', TS('2022-01-01', unit), TS(S2_END, unit), 'year')
    assert e == 288 * 2 and e0 == len(b) and lib.epoch_s(b.index)[e - 1] == int(pd.Timestamp('2024-01-02', tz='UTC').timestamp())   # the bar stamped 2024-01-02 00:00 closes 2024-01-01
    assert np.flatnonzero(v).tolist() == [288, 288 * 2] and v[288] == 85. and v[576] == 90.                                        # Tokyo 09:00 = 00:00 UTC
    assert rd == [lib.T('2015-01-01'), lib.T('2016-01-01')]
    # L2 fix round of R4: the S3 guard on an explicit end: the last S2 day passes in any zone; 2025-12-09 00:00 UTC, as a UTC or a Tokyo stamp, is refused
    g = [refused(lambda x=x: E._end_guard(dict(end=x)), lib.S3Refused) for x in (TS(S2_END, unit), TS('2025-12-08 23:55', unit), TS('2025-12-09 08:59', unit, 'Asia/Tokyo'),
                                                                                 TS('2025-12-09', unit), TS('2025-12-09 09:00', unit, 'Asia/Tokyo'), TS('2026-03-01', unit, None))] + [refused(lambda: E._end_guard({}), lib.S3Refused)]
    assert g == [None, None, None, 'S3Refused', 'S3Refused', 'S3Refused', None], g
    return [e, e0, v, rd, k, g]

@four_units('lib_engine.bench_run', 'lib_engine.bench_returns')
def fu_bench(unit):
    """bench_run through the real lib_engine.run and _run (the start normalized by _engine_start) into a fake engine that applies the
    frozen simulate's own conversion of its start, pd.Timestamp(start, tz='UTC'), which raises on a tz-aware start. L2 fix round of R4
    (verifier finding): the first version replaced lib_engine.run itself, so a start never reached that conversion and the test covered
    argument passing only. The real engine runs with tz-aware starts in L2-15e. Hold follows P 2.5 (its first row is the window's first day)."""
    E = LE(); d = os.path.join(TMP4, f'bench_{unit}'); os.makedirs(d, exist_ok=True)
    idx = pd.date_range('2021-12-30', periods=400, freq='D', tz='UTC').as_unit(unit); c = pd.Series(100. * np.exp(np.linspace(0, .5, 400)), index=idx)
    seen = []
    def fake_sim(X, I, start=None, capital=None, **kw):
        st = pd.Timestamp(start, tz='UTC')                              # the frozen engine's conversion of its start argument, verbatim
        seen.append((start, st, X.get('end'), X.get('cap_resets'))); X['_aside'] = np.zeros(len(I['idx']))
        v = c[(c.index >= st - pd.Timedelta(days=1)) & (c.index <= lib.T(X['end']))] * capital / 100.      # from the engine's start-day row
        return dict(days=pd.DataFrame(dict(value=v)), L=None)
    B = dict(I=dict(idx=idx), P=None, trips={'cex0': None}, RF=pd.Series([0.]), F=None, FUND=None)
    starts = [TS('2022-01-01', unit), TS('2022-01-01 09:00', unit, 'Asia/Tokyo'), TS('2022-01-01', unit, None), TS('2021-12-31 19:00', unit, 'America/New_York'), '2022-01-01']
    with lib.temp_register() as REG, patched(E, 'inputs', lambda: B), patched(E, 'SIMX', fake_sim), patched(E, 'engine_close', lambda end=None: c[c.index <= lib.T(end)]), patched(lib, 'CACHE', d):
        key = REG.register('infrastructure', 'fu_bench', dict(t='fu'), ('2022-01-01', '2023-01-31'), [], kind='test', label='exploratory')
        xs = [E.bench_run('V7ns', 85., 'cex0', start=s0, end=TS('2023-01-31', unit, 'Asia/Tokyo'), resets='year', key=key) for s0 in starts]
        hs = [E.bench_run('hold', 85., 'cex0', start=s0, end=TS('2023-01-31', unit), resets='year', key=key) for s0 in starts]
    assert len(seen) == len(starts) and {s for _, s, _, _ in seen} == {pd.Timestamp('2022-01-01', tz='UTC')} and len({a for a, _, _, _ in seen}) == 1     # one instant, handed over in one form
    assert all(lib.T(e) == lib.T('2023-01-30 15:00') and cr == [(lib.T('2023-01-01'), 85.)] for _, _, e, cr in seen)                # Tokyo midnight = 15:00 UTC the day before
    x = xs[0]; h = hs[0]
    assert all(y['days'].value.equals(x['days'].value) and os.path.basename(y['path']) == os.path.basename(x['path']) for y in xs) and all(y['days'].value.equals(h['days'].value) for y in hs)
    assert lib.epoch_s(x['days'].index)[0] == int(pd.Timestamp('2021-12-31', tz='UTC').timestamp()) and x['days'].index[-1] == lib.T('2023-01-30')          # the engine's start-day row
    assert lib.epoch_s(h['days'].index)[0] == int(pd.Timestamp('2022-01-01', tz='UTC').timestamp()) and h['set_aside'].loc[lib.T('2023-01-01')] > 0     # P 2.5: bought at the window's first close
    rh = E.bench_returns(h); ru = c[(c.index >= lib.T('2022-01-01')) & (c.index <= lib.T('2023-01-31'))].pct_change().iloc[1:]
    assert np.max(np.abs(rh.values - ru.values)) <= 1e-12 and lib.epoch_s(rh.index)[0] == int(pd.Timestamp('2022-01-02', tz='UTC').timestamp())
    return [os.path.basename(x['path']), x['resets'], x['days'], h['days'], rh]


def main(argv=()):
    R = Results('R4'); S3_BATCH[0] = l2t.s3_batch_arg(argv)
    want = set(a for a in argv if a.startswith('L2-')) or {'L2-14', 'L2-15', 'L2-21', 'L2-22', 'L2-23'}
    four = 'four' in argv or not any(a.startswith('L2-') for a in argv)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', category=RuntimeWarning)
        for k, fn in (('L2-21', t_l2_21), ('L2-21', t_l2_21_inputs), ('L2-22', t_l2_22), ('L2-22', t_l2_22_missing), ('L2-23', t_l2_23), ('L2-23', t_l2_23_inputs)):
            if k in want: fn(R)
        ready = None
        if want & {'L2-14', 'L2-15'}:
            ready = t_inputs(R)
            if 'L2-14' in want: t_l2_14(R, ready)
            if 'L2-15' in want: t_l2_15(R, ready)
            t_cut(R, ready)
        if four:
            names = ('lib.flow_neutral_returns', 'lib.sleeve_returns', 'lib.matched_excess', 'lib._utc_stamps', 'lib._on_value_days', 'lib.r3_record', 'lib.r3_gate',
                     'lib.r3_gate_series', 'lib.r3_gate_flags', 'lib_engine.engine_days', 'lib_engine._harvest_port', 'lib_engine.utc_index', 'lib_engine._end_bar', 'lib_engine._end_guard',
                     'lib_engine._capv_bars', 'lib_engine.reset_dates', 'lib_engine.bench_key', 'lib_engine.bench_run', 'lib_engine.bench_returns', 'lib._check_value_days', 'lib_engine._per_bar')
            res = l2t.run_four(names)
            for fn_, tests in sorted(res.items()):
                for tname, per, eq in tests:
                    R.check(f'L2-19:{fn_}', eq, f'{fn_}: equal outputs and checked stamps at s, ms, us, ns ({tname})', str(per) if not eq else '')
        if 'L2-23' in want: t_k1(R, four)
        if 'L2-14' in want: t_s3(R, ready)          # last: the one S3 check of this file (DEFERRED unless the acceptance run names its batch)
    R.save('test_r4')
    return R.exit_code()

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
