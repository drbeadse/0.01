"""research_V0.12 batch L2: the acceptance run of the repair part (PREREG-2 section 3, 'Acceptance of L2': K1 to K8 and K13; K9 to K12
belong to L2.P, L2.C, L2.N and L2.F).

  K1   every L2-1 .. L2-23 acceptance test: the files of tests_l2/ (ITEMS says which checks each item needs)
  K2   V0.11's acceptance checks A1 to A10 under the repaired library, and A10b: tests_l2/test_k2.py (D-V12-L2-13)
  K3   the register copy's hash and counts (1,493 lines, 678 keys); the lines appended since are listed beside
  K4   out/prereg.sha256 matches PREREG.md; no git call: a scan of every research script, and every way to start a process patched to raise
       during the whole run; the line of tools/ci/prereg_order.py that the owner's session gave (no research script runs it)
  K5   the snapshot's hashes and import resolution, with and without the exported source tree
  K6   out/env.json asserted
  K7   the four-resolution tests and the time-unit lint
  K8   the frame loader and the phase grids at offset 0 against the stored candles, field by field (l2_frame28.run_frame, 28 frames)
  K13  the earlier-trial inventory of 2.9, rebuilt from the snapshot (l2_inventory.py)

Every part runs in this one process, but starts from freshly imported modules (fresh()), as it does in its own process. Nothing here starts
a process: K4's scan reads this file too.

S3 (D-V12-L2-1, D-V12-L2-13, D-V12-L2-16). Twelve checks read rows dated 2025-12-09 or later (l2t.S3_CHECKS; ten tests in K, because
two pairs are the same computation). A development run leaves them off. The final run opens S3 once: the vault line of its batch is
written right before the first file that holds an S3 check, and only if every part without one has passed; it is marked as used when the last of
those files has ended (Register.vault_close). The checks print booleans, counts and maximum differences only.

Three ways to run it, from research_V0.12 (single-threaded, 10 to 15 minutes):
  python3 -I l2_accept.py --dev [--only=R1,K3] [--resume]    everything with the S3 checks off, throw-away registers, nothing in out/; results in
                                                             cache/accept/dev/. A complete pass writes cache/accept/dev/ready.json with the hash of
                                                             every code file. --resume keeps the parts that ran on the same code
  python3 -I l2_accept.py --final [--batch='L2 acceptance']  the acceptance run. It refuses without a ready.json made on the same code, and
                                                             when its record exists already. K1, K3 to K8 and K13 are registered before the first part
                                                             runs, K2's checks by test_k2.py. Each finished part is saved, so after a restart the
                                                             same command goes on where it stopped, under the same keys and the same vault line
  python3 -I l2_accept.py --rehearse                         the final run's whole path with every S3 check replaced by a stub that reads nothing;
                                                             only in a sandbox copy of this folder (it refuses unless the file SANDBOX_MARK is there)

What the final run writes, once: out/L2_accept.json (one row per check: id, pass, line; booleans and counts), out/L2_deviations.json (one
entry per D-V12-L2-<n> of L2_OWNER_SESSION.md) and out/L2_earlier_trials.json (K13's table), each with its .sha256. A row `<id>-as-written` holds a
registered test whose text does not hold as written; it does not decide `passed`, and the reading adopted is the row beside it.
No git, no network."""
import sys; sys.dont_write_bytecode = True
import collections, contextlib, gc, hashlib, importlib, inspect, json, os, pty, re, subprocess, time, traceback
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ.setdefault(_v, '1')

HERE = os.path.dirname(os.path.abspath(__file__)); BOT = os.path.dirname(HERE); TESTS = os.path.join(HERE, 'tests_l2')
for _p in (TESTS, HERE):
    if _p not in sys.path: sys.path.insert(0, _p)

RECORDS = {'L2 acceptance': 'L2_accept', 'L2 acceptance retry': 'L2_accept_retry', 'L2 close': 'L2_accept_close'}       # the batch -> the name of its record in out/ (a later round never replaces an earlier record)

# ===================================================================================================================== what each item needs
# item -> (its registered acceptance test in one line, {test file's tag: the checks that make it up}). The S3 checks are named like the
# others; l2t.S3_CHECKS says which they are. Any other check of an item (its id begins with the item's) is judged too, never ignored.
ITEMS = {
    'L2-1': ("split_assets: one asset id across a +96% day at s, ms, us and ns; a 30-day gap and a 2-day gap with +95% start new ids; ids equal split_assets_b1 and _b10 on the cached klines", {'R1': ('L2-1a', 'L2-1b', 'L2-1d')}),
    'L2-2': ("cex_quotes: exact staleness on synthetic quotes; equal to b_D3_fix1.stale_minutes and to D3's printed counts on every stored quote; an empty frame and no exception before 2024-09-30", {'R1': ('L2-2a', 'L2-2ac', 'L2-2b', 'L2-2c-real', 'L2-2b-D3counts')}),
    'L2-3': ("replay_book: t strictly increasing and minute-aligned; equal to replay_book_d9 and _d10 on the pinned day; the same output at four units; fill times differ from send times by whole minutes (A10b)", {'R1': ('L2-3a', 'L2-3c', 'L2-3b', 'L2-3b-synth', 'A10b')}),
    'L2-4': ("stepm: an identically-0 member has p = 1 and is out of every step-down maximum, the others are bit-identical to a run without it; B6.2-Q S2 gives 1 (the reading of D-V12-L2-6)", {'R2': ('L2-4a', 'L2-4a2', 'L2-4a3', 'L2-4a4', 'L2-4b', 'L2-4a-as-written')}),
    'L2-5': ("spa: an all-worse family gives p = 1 in all three values, unchanged when T > 0; equal to b4_core.spa_p in all three values and to b8_addons.spa_fixed in p (the reading of D-V12-L2-15)", {'R2': ('L2-5a', 'L2-5a2', 'L2-5b', 'L2-5c', 'L2-5d', 'L2-5e', 'L2-5c-as-written')}),
    'L2-6': ("DDM: no check while n <= warm start; D6's six validation streams give [1, 3, 0, 1, 1, 3]", {'R2': ('L2-6a', 'L2-6b')}),
    'L2-7': ("dl: the research-client identity, a disallowed host refused before any socket, the cache, one backoff, the log; B6's OKX lending parses identically on every stored row; one logged smoke page per host after the venues' terms",
             {'R3': ('L2-7a', 'L2-7b', 'L2-7c', 'L2-7d', 'L2-7d-S3-dry', 'L2-7e', 'L2-7g', 'L2-7h', 'L2-7i', 'L2-7j', 'L2-7-comments', 'L2-7-terms', 'L2-7-smoke', 'L2-7d-S3')}),
    'L2-8': ("corp: tied forecasts are pooled first, equal forecasts get equal values; equal to corp_pooled", {'R2': ('L2-8a', 'L2-8b', 'L2-8c', 'L2-8d')}),
    'L2-9': ("logistic_fit: a collinear design converges with finite coefficients and a non-decreasing likelihood; within 1e-8 of the old fit on a well-conditioned design", {'R2': ('L2-9a', 'L2-9b', 'L2-9c', 'L2-9d', 'L2-9e', 'L2-9f')}),
    'L2-10': ("ledoit_wolf_sharpe: block = max(10, Politis-White) on iid input", {'R2': ('L2-10',)}),
    'L2-11': ("one zero-variance and dust convention in every guarded statistic: synthetic constant, near-constant and identical series", {'R1': ('L2-11-cover', 'L2-11-dust', 'L2-11-sharpe', 'L2-11-t', 'L2-11-pairs', 'L2-11-families', 'L2-11-nan', 'L2-11-one', 'L2-11-identity', 'L2-11-power')}),
    'L2-12': ("lib.T and monthly_deposits: tz-naive and tz-aware inputs agree", {'R1': ('L2-12', 'L2-12-day')}),
    'L2-13': ("simulated fixed-b critical values, cached with seed and repetitions: the 95% value at b = 0.1 reproduced within its Monte Carlo SE; the known difference to the polynomial printed", {'R2': ('L2-13-ps', 'L2-13-v011', 'L2-13-cache', 'L2-13a', 'L2-13b', 'L2-13c', 'L2-13-save', 'L2-13d', 'L2-13d-as-written')}),
    'L2-14': ("two named minimum-order rules: A2 with min10 reproduces out/L A2's CAGR and MaxDD; cexmin reproduces A2's 85 USD correlation, on A2's own days too", {'R4': ('L2-14a', 'L2-14b', 'L2-14c', 'L2-14c-S3-dry', 'L2-14c-S3')}),
    'L2-15': ("bench(capital, start) per window equals a fresh engine run; the capped account equals the uncapped one while below the cap", {'R4': ('L2-15-unit', 'L2-15a', 'L2-15b', 'L2-15c', 'L2-15d', 'L2-15e', 'L2-15f')}),
    'L2-16': ("the snapshot by the import-graph walk: hashes match, every lib import of a bot module resolves to it, the walk finds no import outside it", {'R3': ('L2-16a', 'L2-16b', 'L2-16c', 'L2-16d', 'L2-16e', 'L2-16f', 'L2-16g', 'L2-16h'), 'R1': ('A8-snapshot',)}),
    'L2-17': ("registration never calls subprocess.run (patched to raise); its lines equal begin_run's but for retest_of and seen", {'R3': ('L2-17a', 'L2-17b', 'L2-17c', 'L2-17d', 'L2-17-K4')}),
    'L2-18': ("the register is a byte copy of V0.11's plus appends: 678 distinct keys on 1,493 lines, the per-family keys of R 1.6", {'R3': ('L2-18a', 'L2-18b', 'L2-18c', 'L2-18d', 'L2-18e', 'L2-18f', 'L2-18g', 'L2-18h')}),
    'L2-19': ("every time-indexed function has a test at four index resolutions that checks time stamps and units; A10b", {'L2-19': ('klines-stamps', 'L2-19-engine-start', 'L2-19-classified', 'L2-19-params', 'L2-19-names', 'L2-19-four', 'L2-19-source', 'L2-19-via', 'L2-19-A10b', 'L2-19-lint')}),
    'L2-20': ("frame28 is bit-equal to Store.frame on stored frames; merge(resample(m, child), parent) == resample(m, parent) for every nesting pair; n_eff and sample_verdict printed", {'R3': ('L2-20a', 'L2-20b-synthetic', 'L2-20c', 'L2-20-K8', 'L2-20e', 'L2-20f', 'L2-20-comments', 'L2-20g', 'L2-20h')}),
    'L2-21': ("one flow-neutral sleeve return: r = 0 on a flat price with any flows, the analytic value for known flows and prices, x_d = 0 at a constant BTC share, V0.11's three definitions where they agree", {'R4': ('L2-21a', 'L2-21b', 'L2-21c', 'L2-21d', 'L2-21e', 'L2-21f', 'L2-21g', 'L2-21h')}),
    'L2-22': ("r3_gate: r3_remark's t and verdict on the stored row at R3_REF_PX; True, False and None in the constructed cases, the 30-lot branch; the 2% branch counted and never a state", {'R4': ('L2-22a', 'L2-22b', 'L2-22c', 'L2-22d', 'L2-22e', 'L2-22f', 'L2-22g', 'L2-22h', 'L2-22i')}),
    'L2-23': ("the harvest port, the reading of D-V12-L2-2: no fill in the bar that set the anchor; equal to hvgate.step(rest=...) lot for lot on bars that avoid six cases; one fixture per case; equal to harvest_engine with rest memory off; four resolutions",
              {'R4': ('L2-23a', 'L2-23b-adopted', 'L2-23c', 'L2-23d', 'L2-23e', 'L2-23f', 'L2-23g', 'L2-23h', 'L2-23i', 'L2-23j', 'L2-23k', 'L2-23-K1', 'L2-23b-as-written')}),
}
ACHECKS = {       # K2: V0.11's checks (A9 holds its two functions; A5 is V0.11's L.1 study as an identity with its stored record) and A10b
    'A1': "the engine's hooks are neutral", 'A2': "V7ns reproduces the charter's numbers; the 85 USD correlation", 'A2b': 'the S0 warm-up', 'A3': "daily RV against the bot's own file", 'A3b': "the HAR port equals the snapshot's walk",
    'A3c': "RV5 against the store's 5-minute frame", 'A4': 'the size of the joint tests, the DM test, the fixed-b table, Kaplan-Meier (the fixed-b value under D-V12-L2-4)', 'A4_power_of_tests': 'the family tests detect a planted effect',
    'A5': "V0.11's L.1 study equals its stored record (D-V12-L2-13)", 'A6': "the trial wrapper refuses an unregistered call (two conditions under D-V12-L2-13)", 'A7': 'label closure', 'A8': 'the snapshot', 'A9': "dsr always with var_sr, read on the syntax tree (D-V12-L2-25); the power table on V0.11's stored table (D-V12-L2-13)",
    'A10': 'the replay book on the whole quote span', 'A10b': 'fill times differ from send times by whole minutes', 'stats_closed_forms': "the statistics' closed forms (V0.11's validations beside A4)"}
OTHER = {       # rows that are no item of the L2.1 table and must hold as well
    'S3-guard': ("no loader, test or engine path reads a row dated 2025-12-09 or later without its batch's open vault line (D-V12-L2-1 item 4)", {'R1': ('no-S3', 'S3-checks-dry'), 'S3-registry': ('S3-registry-file',), 'R4': ('R4-inputs', 'R4-cut'),
                 'R3': ('S3-state', 'S3-synthetic', 'S3-used', 'S3-list', 'S3-store', 'S3-windows', 'S3-series', 'S3-files', 'S3-downloads', 'S3-engine', 'S3-fixtures', 'S3-real', 'S3-registry')}),
    'L2-rules': ("section 3's rules for the libs and the tests: byte copies at the start, two runs registered late (D-V12-L2-12), seeds from the seed table, every fix names its V0.11 deviation", {'R1': ('start', 'R1-registered', 'R1-seeds'), 'R2': ('R2-comments',)}),
    'K2-harness': ("V0.11's check functions run with their source unchanged, each registered once before it ran", {'K2': ('K2-source', 'K2-guard', 'K2-path', 'K2-S3-dry', 'K2-registered', 'K2-A9-planted')}),
    'runner': ('the tests of this runner and of the inventory (tests_l2/test_accept.py)', {'ACC': ()}),
    'run-rules': ("the run itself kept the rules of section 3: no process, no network, nothing written outside this folder, nothing opened in the bot's app/, state/ or secrets/", {'K4': ('run-rules',)}),
}
K7_NEED = {'R1': ('sys-epoch-floor', 'sys-epoch-nat', 'sys-epoch-units', 'sys-lint', 'sys-lint-before-after', 'sys-lint-probe'), 'L2-19': ('L2-19-classified', 'L2-19-four', 'L2-19-lint')}
# a registered test that does not hold as written: (file, its RECORDED line) -> the row of the record (the reading adopted is the row beside it)
AS_WRITTEN = {('R2', 'L2-4a-as-written'): 'L2-4-before-value-as-written', ('R2', 'L2-5c-as-written'): 'L2-5-as-written', ('R2', 'L2-13d-as-written'): 'A4-fixedb-as-written', ('K2', 'A4-fixedb-as-written'): 'A4-fixedb-as-written',
              ('R4', 'L2-23b-as-written'): 'L2-23-as-written', ('K2', 'A6-rerun-as-written'): 'A6-rerun-as-written', ('K2', 'A6-entry-points-as-written'): 'A6-entry-points-as-written',
              ('K2', 'A9-as-written'): 'A9-as-written'}          # D-V12-L2-25
BESIDE = {'L2-4-before-value-as-written': 'L2-4', 'L2-5-as-written': 'L2-5', 'A4-fixedb-as-written': 'A4', 'L2-23-as-written': 'L2-23', 'A6-rerun-as-written': 'A6', 'A6-entry-points-as-written': 'A6', 'A9-as-written': 'A9'}
SHOWN = {'L2-4': ('L2-4a', 'L2-4b'), 'L2-5': ('L2-5c',), 'L2-13': ('L2-13d',), 'L2-23': ('L2-23-K1',)}        # the checks that hold the reading adopted: their own lines are quoted in the item's row
# the parts, in the order of the run: K checks of this file by name, test files by tag. The files with S3 checks come last
FILES = {'R2': 'test_r2.py', 'L2-19': 'test_l2_19.py', 'AUDIT': 'test_audit_spa.py', 'S3-registry': 's3_registry.py', 'ACC': 'test_accept.py', 'R1': 'test_r1.py', 'R3': 'test_r3.py', 'R4': 'test_r4.py', 'K2': 'test_k2.py'}
PARTS = ('K3', 'K5', 'K6', 'K13', 'S3-registry', 'ACC', 'R2', 'L2-19', 'AUDIT', 'K8', 'R1', 'R3', 'R4', 'K2')
KEYED = {'K1': 'the L2-1 .. L2-23 acceptance tests', 'K3': "the register copy's hash and counts", 'K4': 'the pinned PREREG hash and no git call', 'K5': "the snapshot's hashes and import resolution", 'K6': 'the package versions of out/env.json',
         'K7': 'the four-resolution tests and the time-unit lint', 'K8': 'the frame loader and the phase grids at offset 0 against the stored candles', 'K13': 'the earlier-trial inventory of 2.9 rebuilt from the snapshot'}      # registered by this run (K2: check by check, test_k2.py)
S3_READS = {       # what each S3 check reads, in words (no value)
    'L2-2b-D3counts': 'CEX.IO best bid and ask minutes 2024-09-30..2026-12-09', 'A10-S3': 'the same quotes and the Bitstamp minutes of the same days', 'L2-7d-S3': "B6's stored OKX lending pages and rows, 2021-12..2026-12",
    'L2-14c-S3': "the engine inputs 2014-01-01..2026-12-08 and A2's reference series", 'A1': 'the engine inputs 2014-01-01..2026-12-08; its second function every stored Bitstamp minute and the Coin Metrics file', 'A2': 'the same as L2-14c-S3',
    'A2b': 'the engine inputs 2011-08-18..2026-12-08', 'A3': "daily realized variance 2011-08-18..2026-12-08 and the bot's own rv.csv", 'A3b': 'daily realized variance 2011-08-18..2026-12-08', 'A3c': "daily realized variance and the store's 5-minute frame, 2011-08-18..2026-12-08",
    'A5': 'daily closes 2014-01-01..2026-12-08 under three definitions and the V7ns paths of the engine', 'A10': 'the same as A10-S3'}


STOPPED = ':exception'              # the id of the row of a part that ended with an exception: <part>:exception (no check id holds a colon)

def assign(tag, cid):
    """the row that judges a check of a test file, or None: a check that no row takes makes the run fail (it is never dropped)"""
    if (tag, cid) in AS_WRITTEN: return AS_WRITTEN[(tag, cid)]
    for name, (_, need) in OTHER.items():
        if cid in need.get(tag, ()): return name
    if cid in K7_NEED.get(tag, ()) and tag == 'R1': return 'K7'
    if tag == 'K2': return cid if cid in ACHECKS else None
    if tag == 'ACC': return 'runner'
    if tag == 'AUDIT': return 'SPA-audit'
    if tag == 'L2-19': return 'L2-19'
    for item, (_, need) in ITEMS.items():
        if cid in need.get(tag, ()): return item
    if (tag, cid) == ('R1', 'sys-env'): return 'K6'
    if (tag, cid) in (('R1', 'A10'), ('R1', 'A10-S3')): return 'A10'      # the days before S3, and the whole quote span as the first version of test_r1 ran it
    m = re.match(r'(L2-\d+)(?!\d)', cid); return m.group(1) if m and m.group(1) in ITEMS else None


# ===================================================================================================================== the process: fresh modules, no process, facts
def fresh():
    """(lib, l2t), imported again: every module of this folder, of V0.11, of the frozen engine and of the snapshot is dropped first, so a part starts
    from the module state its own process would have (V0.11's modules register entry points in lib.GUARDED, the engine keeps its inputs)"""
    for n, m in list(sys.modules.items()):
        f = getattr(m, '__file__', None)
        if n != '__main__' and f and os.path.abspath(f).startswith(BOT + os.sep): del sys.modules[n]
    gc.collect(); return importlib.import_module('lib'), importlib.import_module('l2t')

PROCESS_CALLS = {subprocess: ('run', 'call', 'check_call', 'check_output', 'getoutput', 'getstatusoutput'), pty: ('spawn', 'fork'),
                 os: ('system', 'popen', 'execv', 'execve', 'execvp', 'execvpe', 'execl', 'execle', 'execlp', 'execlpe', 'spawnv', 'spawnve', 'spawnvp', 'spawnvpe', 'spawnl', 'spawnle', 'spawnlp', 'spawnlpe', 'posix_spawn', 'posix_spawnp', 'fork', 'forkpty')}

class ProcessRefused(RuntimeError):
    """something in the acceptance run tried to start a process (git or any other): refused before it starts"""

@contextlib.contextmanager
def no_processes():
    """K4: every way to start a process raises ProcessRefused while the block runs; yields the list of the attempts"""
    hits = []
    def refuse(name):
        def f(*a, **k): hits.append(name); raise ProcessRefused(f'{name}: the acceptance run starts no process (PREREG-2 2.13, K4)')
        return f
    class Popen(subprocess.Popen):                    # a class, so that a library may still derive from it
        def __init__(self, *a, **k): hits.append('subprocess.Popen'); raise ProcessRefused('subprocess.Popen: the acceptance run starts no process (PREREG-2 2.13, K4)')
        def __del__(self, *a, **k): pass
    old = [(m, n, getattr(m, n)) for m, ns in PROCESS_CALLS.items() for n in ns if hasattr(m, n)] + [(subprocess, 'Popen', subprocess.Popen)]
    for m, n, _ in old: setattr(m, n, Popen if n == 'Popen' else refuse(f'{m.__name__}.{n}'))
    try: yield hits
    finally:
        for m, n, f in old: setattr(m, n, f)

_SINKS = []; _HOOK = [False]            # the records being filled (facts()), and whether the audit hook is installed
_PROCESS_EVENTS = {'subprocess.Popen', 'os.system', 'os.exec', 'os.posix_spawn', 'os.spawn', 'os.fork', 'os.forkpty', 'pty.spawn'}
_CLOSED = tuple(os.path.join(BOT, d) + os.sep for d in ('app', 'state', 'secrets'))

def _facts(ev, args):
    """the audit hook: it only notes, and never raises (an exception in a hook would stop the call it looks at)"""
    if not _SINKS: return
    try:
        k = v = None
        if ev == 'open':
            p, _, fl = args
            if isinstance(p, bytes): p = os.fsdecode(p)
            if not isinstance(p, str): return
            q = p if p.startswith(os.sep) else os.path.abspath(p)
            if q.startswith(_CLOSED): k, v = 'bot', os.path.relpath(q, BOT)
            elif isinstance(fl, int) and fl & (os.O_WRONLY | os.O_RDWR) and not q.startswith(HERE + os.sep) and not q.startswith('/dev/'): k, v = 'writes', q
        elif ev in _PROCESS_EVENTS: k, v = 'process', ev
        elif ev == 'socket.connect':
            h = args[1][0] if isinstance(args[1], tuple) else str(args[1])
            if h not in ('127.0.0.1', '::1', 'localhost'): k, v = 'hosts', str(h)[:80]
        if k: [x[k].append(v) for x in _SINKS]
    except Exception: pass

@contextlib.contextmanager
def facts():
    """what the interpreter itself reports while the block runs (an audit hook, installed once per process; it cannot be removed and notes nothing outside a
    block): process starts, hosts other than this machine, files opened for writing outside this folder, files opened in app/, state/ or secrets/"""
    if not _HOOK[0]: sys.addaudithook(_facts); _HOOK[0] = True
    F = dict(process=[], hosts=[], writes=[], bot=[]); _SINKS.append(F)
    try: yield F
    finally: _SINKS.remove(F)

class ran_code:
    """with ran_code() as t: t.files() are the files under this folder and V0.11's whose Python functions ran in the block (sys.monitoring; each
    function is noted once, so an engine run is not slowed). Which lib files an S3 check rests on is found this way, not by hand."""
    TOOL = 4
    def __enter__(self):
        M = sys.monitoring; self.seen = set(); self.on = M.get_tool(self.TOOL) is None
        if self.on:
            M.use_tool_id(self.TOOL, 'l2_accept'); M.register_callback(self.TOOL, M.events.PY_START, self._note); M.set_events(self.TOOL, M.events.PY_START); M.restart_events()
        return self
    def _note(self, code, offset): self.seen.add(code.co_filename); return sys.monitoring.DISABLE
    def __exit__(self, *e):
        if self.on: M = sys.monitoring; M.set_events(self.TOOL, 0); M.register_callback(self.TOOL, M.events.PY_START, None); M.free_tool_id(self.TOOL)
        return False
    def files(self):
        own = os.path.abspath(__file__)                # this file's own functions (the end of the block) are no code that a check rests on
        return sorted(os.path.relpath(f, BOT) for f in self.seen if os.path.isabs(f) and os.path.abspath(f) != own and os.path.abspath(f).startswith((HERE + os.sep, os.path.join(BOT, 'research_V0.11') + os.sep)) and os.path.isfile(f))


# ===================================================================================================================== small helpers
def sha(p):
    with open(p, 'rb') as f: return hashlib.sha256(f.read()).hexdigest()

def write(path, obj):
    """a JSON file through a temporary one; returns its SHA-256"""
    data = (json.dumps(obj, indent=1, ensure_ascii=False, default=str) + '\n').encode('utf-8'); os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'wb') as f: f.write(data)
    os.replace(path + '.tmp', path); return hashlib.sha256(data).hexdigest()

def load(path):
    with open(path, encoding='utf-8') as f: return json.load(f)

def utc(): return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())

def code_files():
    """{path in this folder: SHA-256} of everything a result of this run rests on: the libs, the L2 scripts, the tests, the pinned lists in out/"""
    fs = [f for f in os.listdir(HERE) if re.fullmatch(r'(lib\w*|l2_\w+)\.py', f)] + [os.path.join('tests_l2', f) for f in os.listdir(TESTS) if f.endswith('.py')]
    fs += [os.path.join('out', f) for f in ('app_snapshot.sha256', 'prereg.sha256', 'env.json', 'v011_register.sha256')]
    return {f.replace(os.sep, '/'): sha(os.path.join(HERE, f)) for f in sorted(fs)}

def signature(code): return hashlib.sha256(json.dumps(code, sort_keys=True).encode()).hexdigest()

def floats_in(x, key=''):
    """the keys of the numbers of a record that are not whole numbers (the record holds booleans and counts; `secs` are run times)"""
    if isinstance(x, dict): return [h for k, v in x.items() for h in floats_in(v, k)]
    if isinstance(x, (list, tuple)): return [h for v in x for h in floats_in(v, key)]
    return [key] if isinstance(x, float) and key != 'secs' else []

def deviations(text):
    """[(id, title)] of every D-V12-L2-<n> entry of L2_OWNER_SESSION.md, in the order of n; ValueError when an id is missing or given twice"""
    out = {}
    for ln in text.splitlines():
        m = re.match(r'## D-V12-L2-(\d+): (.+)$', ln) or re.match(r'\*\*D-V12-L2-(\d+) (\(.+?)\.?\*\*', ln)
        if not m: continue
        n = int(m.group(1)); t = m.group(2).strip()
        if n in out: raise ValueError(f'D-V12-L2-{n} is given twice')
        if t.startswith('('):                         # '(L2-7; added by ...): title', or the whole title in the brackets, '(L2-1 (d): title)'
            depth = 0
            for i, c in enumerate(t):
                depth += (c == '(') - (c == ')')
                if depth == 0: break
            head, rest = t[1:i], t[i + 1:].lstrip(': '); t = f"{rest} [{head.split(';')[0]}]" if rest else head
        out[n] = t.rstrip('.')
    if sorted(out) != list(range(1, len(out) + 1)): raise ValueError(f'the ids of the deviations are not 1..n: {sorted(out)}')
    return [(f'D-V12-L2-{n}', out[n]) for n in sorted(out)]

LAST = 16         # the last deviation that existed at the acceptance run of 2026-12-23. A later component of L2 may add its own entry: it touches no row of this
                  # record unless TOUCHES names one, and is listed as added after it (the runner as it ran is in the commit of the acceptance record)
TOUCHES = {       # the rows of the record that each deviation touches
    1: ('L2-2', 'L2-7', 'L2-14', 'A1', 'A2', 'A2b', 'A3', 'A3b', 'A3c', 'A5', 'A10', 'S3-guard'), 2: ('L2-23', 'L2-23-as-written'), 3: ('L2-16', 'L2-18', 'K3', 'K5'), 4: ('A4', 'A4-fixedb-as-written', 'L2-13'), 5: ('L2-4', 'L2-5', 'L2-6', 'L2-13', 'A4', 'L2-rules'),
    6: ('L2-4', 'L2-4-before-value-as-written'), 7: ('L2-5', 'SPA-audit'), 8: ('L2-7',), 9: ('S3-guard', 'L2-14', 'L2-15'), 10: ('L2-16', 'L2-20', 'K5', 'K8'), 11: ('L2-22',), 12: ('L2-rules', 'K6'),
    13: ('A1', 'A2', 'A2b', 'A3', 'A3b', 'A3c', 'A5', 'A6', 'A6-rerun-as-written', 'A6-entry-points-as-written', 'A9', 'A10', 'K2-harness'), 14: ('L2-1',), 15: ('L2-5', 'L2-5-as-written'), 16: ('L2-7', 'S3-guard'),
    25: ('L2-17', 'K1', 'K2', 'K4', 'A9', 'A9-as-written', 'K2-harness', 'runner')}          # added after the acceptance run; it touches rows: the two scans that failed on the final tree


# ===================================================================================================================== the run
class Accept:
    """one run of the acceptance: mode 'dev' (S3 checks off, nothing registered, nothing in out/), 'final', or 'rehearse' (the final run's path with
    stubs for the S3 checks). base: its folder under cache/accept; out: where the record goes; parts: {part: function of this object ->
    dict(rows, ...)} in the place of the real ones (the runner's tests); every part of PARTS must be there."""
    def __init__(self, mode, batch='L2 acceptance', base=None, out=None, parts=None, lib=None, say=print):
        if mode not in ('dev', 'final', 'rehearse'): raise ValueError(mode)
        if batch not in RECORDS: raise ValueError(f'{batch!r} is no batch of an acceptance run: {list(RECORDS)}')
        self.mode, self.batch, self.name, self.say, self.stub = mode, batch, RECORDS[batch], say, parts; self.final = mode != 'dev'
        self.lib = lib or fresh()[0]; self.base = base or os.path.join(HERE, 'cache', 'accept', 'dev' if mode == 'dev' else self.name); self.ready = os.path.join(HERE, 'cache', 'accept', 'dev', 'ready.json')
        self.out = out or (os.path.join(self.base, 'out') if mode == 'dev' else self.lib.OUT); self.code = code_files(); self.sig = signature(self.code); self.done = {}; self.s3 = {}; self.state = {}
        self.FA, self.hits = dict(process=[], hosts=[], writes=[], bot=[]), []; self.keep = False; self.t0 = time.time()

    # ------------------------------------------------------------------ parts and their checkpoints
    def s3_parts(self):
        """the parts that hold S3 checks: the files of l2t.S3_CHECKS"""
        l2t = importlib.import_module('l2t'); return {t for t, f in FILES.items() if f in l2t.S3_CHECKS}
    def path(self, part): return os.path.join(self.base, 'parts', part + '.json')
    def finished(self, part):
        """the saved result of a part that ended on the same code, or None"""
        p = self.path(part)
        if not os.path.exists(p): return None
        r = load(p); return r if r.get('sig') == self.sig else None

    def kept(self, part):
        """finished(part), with what the interpreter reported while it ran added to this process's own facts (K4 speaks of the whole run)"""
        r = self.finished(part)
        if r:
            for k, v in self.FA.items(): v.extend(r['facts'][k])
            self.hits.extend(r['facts']['refused'])
        return r

    def run_part(self, part, s3=False):
        """one part from fresh modules; an exception in it is a failed row, and its end is saved"""
        t = time.time(); m = {k: len(v) for k, v in self.FA.items()}; mh = len(self.hits); self.say(f'[accept] ---- {part}' + (f' ({FILES[part]})' if part in FILES else '') + (f', S3 open for {self.batch!r}' if s3 else ''), flush=True); self.s3 = {}
        starts = self.state.setdefault('starts', {}); starts[part] = starts.get(part, 0) + 1; self.save_state()
        try: r = self.stub[part](self) if self.stub else (self.test_file(part, s3) if part in FILES else getattr(self, part.lower())())
        except Exception as e: r = dict(rows=[dict(id=f'{part}{STOPPED}', status='FAIL', desc=f'{part} ended with an exception', detail=f'{type(e).__name__}: {e} :: ' + ' / '.join(traceback.format_exc().strip().splitlines()[-6:]))])
        r.update(part=part, sig=self.sig, s3=self.s3, secs=round(time.time() - t, 1), utc=utc(), facts=dict({k: v[m[k]:] for k, v in self.FA.items()}, refused=self.hits[mh:])); write(self.path(part), r); self.done[part] = r
        n = collections.Counter(x['status'] for x in r['rows']); self.say(f"[accept] {part}: {dict(n)} ({r['secs']} s)", flush=True); return r

    def test_file(self, tag, s3):
        """one file of tests_l2 through its own main(), in this process; with the batch named when S3 is open for it"""
        lib, l2t = fresh(); f = FILES[tag]
        if s3: l2t.run_s3 = self.watched(l2t, tag, l2t.run_s3)
        m = importlib.import_module(f[:-3])
        if tag == 'S3-registry':
            r = m.check(); n = len(m.candidates()); return dict(rows=[dict(id='S3-registry-file', status='FAIL' if any(r.values()) else 'PASS', desc='every lib function that reads stored or downloaded data is classified', detail=f'{n} functions: {r}')])
        if s3 and self.mode == 'rehearse' and tag == 'K2': m.S3_CHECKS = tuple((c, d, w, lambda key: (True, 'a stub: nothing is read (rehearsal)', 1)) for c, d, w, _ in m.S3_CHECKS)
        m.main([f'--s3-batch={self.batch}'] if s3 else []) if inspect.signature(m.main).parameters else m.main()
        if lib.s3_batch() is not None: raise RuntimeError(f'{f} left the S3 vault open')
        rows = [dict(id=r['id'], status=r['status'], desc=r['desc'], detail=r['detail'], **({'holds': r['holds']} if 'holds' in r else {})) for r in l2t.Results.LAST[tag].rows]
        return dict(rows=rows, loaded=sorted(n for n in ('lib', 'lib_engine', 'lib_stats', 'lib_power') if n in sys.modules))

    def watched(self, l2t, tag, orig):
        """l2t.run_s3 for the S3 checks of this file: the same call, with the code files the check runs noted beside it (a rehearsal puts a stub in the
        place of the check's function, so it reads nothing)"""
        mine = l2t.S3_CHECKS[FILES[tag]]
        def run_s3(R, cid, desc, fn, batch, *a, **k):
            if batch != self.batch or cid not in mine or R.tag != tag: return orig(R, cid, desc, fn, batch, *a, **k)
            if self.mode == 'rehearse' and tag != 'K2': fn = lambda: (True, 'a stub: nothing is read (rehearsal)')
            t = time.time()
            with ran_code() as c: r = orig(R, cid, desc, fn, batch, *a, **k)
            self.s3[cid] = dict(file='tests_l2/' + FILES[tag], ran_code_of=c.files(), secs=round(time.time() - t, 1)); return r
        return run_s3

    # ------------------------------------------------------------------ the K checks of this file
    @staticmethod
    def row(cid, ok, line, **kw): return dict(rows=[dict(id=cid, status='PASS' if ok else 'FAIL', desc=KEYED.get(cid, cid), detail=line)], **kw)

    def k3(self):
        lib, _ = fresh(); LR = importlib.import_module('l2_register'); src = open(lib.V011_REGISTER, 'rb').read(); want = open(lib.V011_REGISTER_SHA, encoding='utf-8').read().split()[0]
        n, total = lib.check_register(); lines = sum(1 for x in src.decode('utf-8').split('\n') if x.strip()); k = LR.k3_counts(lib.snap('trials'), lib.register_prefix_rows(), lines); rec = load(os.path.join(HERE, 'out', 'register_k3.json'))
        ok = hashlib.sha256(src).hexdigest() == want == rec['v011_register_sha256'] and n == len(src) and k['lines_ok'] and k['keys_ok'] and k['per_family_ok'] and k['equals_count_over_v011_file']
        return self.row('K3', ok, f"out/trials.jsonl starts with research_V0.11/out/trials.jsonl byte for byte {n == len(src)} ({n:,} bytes; SHA-256 as pinned {hashlib.sha256(src).hexdigest() == want}); Trials.count() over the copy: {k['keys']} distinct keys on {lines:,} lines, "
                                  f"the keys of {len(k['per_family'])} families as R 1.6 lists them {k['per_family_ok']}, equal to count() over V0.11's own file {k['equals_count_over_v011_file']}", n=lines)

    def k5(self):
        lib, _ = fresh(); r = lib.snapshot_check(import_all=True); keep = lib.SNAP_SRC
        try: lib.SNAP_SRC = os.path.join(lib.CACHE, 'no_such_source_tree'); q = lib.snapshot_check(import_all=False)
        finally: lib.SNAP_SRC = keep
        ok = r['ok'] and q['ok'] and r['hash_files'] == 30 and len(r['imported']) == 28
        return self.row('K5', ok, f"{r['hash_files']} files of the snapshot match out/app_snapshot.sha256, none missing or extra {not r['hash_mismatch']}; source commit as recorded {r['commit_ok']}; its {len(r['imported'])} modules imported from it, none from outside "
                                  f"{not r['imported_outside_snapshot']}; app/ on sys.path {r['app_on_sys_path']}; every snap() name of the research code is in it {not r['snap_literals_outside']}; the import-graph walk reaches exactly its modules {r['closure_equal']} and finds no import "
                                  f"outside {not r['edges_outside']} ({len(r['dynamic_unresolved'])} import with a computed name, listed); against the exported source tree {r['source_copy_ok'] and r['walk_reproduced_from_source']} (present here {r['source_tree_present']}); without it, against "
                                  f"PROVENANCE.json, {q['ok']}", n=r['hash_files'])

    def k6(self):
        lib, _ = fresh(); v = lib.check_env(); e = load(os.path.join(HERE, 'out', 'env.json')); h = open(os.path.join(HERE, 'out', 'env.sha256'), encoding='utf-8').read().split()[0] == sha(os.path.join(HERE, 'out', 'env.json')); same = v['packages'] == lib.ENV_DESIGN
        return self.row('K6', h and same and v['packages'] == e['packages'] and v['python'] == e['python'], f"lib.check_env() asserts out/env.json: python and {len(v['packages'])} packages as recorded {v['packages'] == e['packages'] and v['python'] == e['python']}; the file matches out/env.sha256 {h}; the versions are the ones PREREG-2 section 3 names {same}", n=len(v['packages']) + 1)

    def k13(self):
        lib, _ = fresh(); I = importlib.import_module('l2_inventory'); t = I.build(); return self.row('K13', t['ok'], I.line(t), n=t['checks']['rows'], table=t)

    def k8(self):
        """l2_frame28's comparison on all 28 frames under the final libs: the first stored day .. 2025-12-08, a checkpoint per frame
        (used only when a run goes on: a restarted final run, or --resume)"""
        lib, _ = fresh(); F = importlib.import_module('l2_frame28'); TF = lib.snap('tf28'); H = lib.snap('histstore'); st = lib.store(); a, b, first = int(st.span()['day0']), F.S3_DAY, int(st.first_min()); d = os.path.join(self.base, 'k8'); os.makedirs(d, exist_ok=True); R = {}
        for nm in TF.NAMES:
            p = os.path.join(d, TF.SAFE[nm] + '.json'); r = load(p) if self.keep and os.path.exists(p) else None
            if r is None or r.get('sig') != self.sig:
                with F.StoreRequests(H) as SR: r = F.run_frame(TF, H, st, nm, a, b, first, None)
                r = dict(f28=r['frame28_vs_Store_frame'], phase=r['phase0_vs_stored'], bars=r['frame28_vs_bar_table'], asked=SR.summary(), sig=self.sig); write(p, r)
            R[nm] = r; self.say(f"[accept] K8 {nm}: {r['f28']['candles']:,} candles, equal {r['f28']['equal'] and r['phase']['equal'] and (r['bars'] is None or r['bars']['equal'])}", flush=True)
        rec = load(os.path.join(HERE, 'out', 'frame28_k8_fix1.json')); tot = lambda k: sum(x[k]['candles'] for x in R.values() if x[k]); eq = lambda k: all(x[k]['equal'] and x[k]['candles'] > 0 for x in R.values() if x[k]); q = [x['asked'] for x in R.values()]
        last_day, last_min, lm = max(x['max_m1_end_day'] for x in q), max(x['max_bars_end_minute'] for x in q), sum(x['last_min_calls'] for x in q); clean = bool(getattr(st, 's3_guard', False)) and last_day <= b and last_min <= b * 1440 and lm == 0
        same = (tot('f28'), tot('phase'), tot('bars')) == (rec['candles_compared_frame28'], rec['candles_compared_phase0'], rec['candles_compared_bar_table']); ok = len(R) == 28 and eq('f28') and eq('phase') and eq('bars') and [k for k in R if R[k]['bars'] is None] == ['1m'] and clean
        return self.row('K8', ok, f"28 frames from the first stored day to 2025-12-08, every field bit for bit: lib.frame28 equals Store.frame {eq('f28')} ({tot('f28'):,} candles), the phase grids at offset 0 equal the stored candles {eq('phase')} ({tot('phase'):,}), lib.frame28 equals the bar "
                                  f"table on the 27 frames that have one {eq('bars')} ({tot('bars'):,}); the counts are those of out/frame28_k8_fix1.json {same}; no row dated 2025-12-09 or later was asked for {clean}", n=tot('phase'))

    def k4(self):
        """K4, at the end: the pinned hash, the scan, the patch that held during the whole run, the owner's session's line"""
        lib = self.lib; hits, FA = self.hits, self.FA; K = importlib.import_module('l2_k4'); fs = K.research_python_files(); calls = K.spawn_calls(fs); want = open(os.path.join(HERE, 'out', 'prereg.sha256'), encoding='utf-8').read().split()[0]; have = sha(lib.PREREG_FILE); rec = load(os.path.join(HERE, 'out', 'l2_k4.json'))
        own = rec['owner_prereg_order_line'] == K.OWNER_LINE and 'prereg_order.py' in K.OWNER_LINE and K.OWNER_LINE.endswith('rc=0: no finding for research_V0.12'); ok = want == have and lib.prereg_committed(lib.PREREG_FILE) and not calls and not hits and not FA['process'] and own
        out = self.row('K4', ok, f"out/prereg.sha256 matches PREREG.md {want == have}; {len(fs)} research Python files hold no call that starts a process {not calls}; every way to start a process was patched to raise during the whole run (registrations, tests, libs, snapshot): attempts "
                                  f"{len(hits)}, starts the interpreter reported {len(FA['process'])}; the line of the owner's session of 2026-12-22, recorded verbatim in out/l2_k4.json {own}: {K.OWNER_LINE}", n=len(fs))
        odd = {'other hosts': FA['hosts'], 'written outside this folder': FA['writes'], 'opened in app/, state/ or secrets/': FA['bot']}; out['rows'].append(dict(id='run-rules', status='PASS' if not hits and not FA['process'] and not any(odd.values()) else 'FAIL', desc=OTHER['run-rules'][0],
                                       detail=f"as the interpreter reported it during the whole run: {', '.join(f'{k} {len(set(v))}' + (f' {sorted(set(v))[:4]}' if v else '') for k, v in odd.items())}; attempts to start a process {len(hits) + len(FA['process'])}")); return out

    # ------------------------------------------------------------------ judging
    def judge(self):
        """the rows of the record from the parts that ran: {row id: dict(id, pass, line, decides, checks)}, and the checks that no row takes"""
        got = collections.defaultdict(list); lost = []; S3C = importlib.import_module('l2t').S3_CHECKS; s3 = {(t, c) for t, f in FILES.items() for c in S3C.get(f, ())}      # by file and id: test_r1.py's own A10 (the days before S3) is none
        for part in (*PARTS, 'K4'):
            for r in self.done.get(part, dict(rows=[]))['rows']:
                k = part if r['id'] == part and part in KEYED else (None if r['id'].endswith(STOPPED) else assign(part, r['id']))
                (got[k].append((part, r)) if k else lost.append((part, r)))
        out = {}; many = lambda rs: [[p, r['id'], r['status'], r['desc']] for p, r in rs]
        def put(cid, title, need, decides=True, detail=False):
            rs = got.get(cid, []); st = collections.defaultdict(list)
            for p, r in rs: st[(p, r['id'])].append(r['status'])
            miss = [i for t, ids in need.items() for i in ids if (t, i) not in st and (t, i) not in AS_WRITTEN]; bad = [r['id'] for _, r in rs if r['status'] not in ('PASS', 'RECORDED', 'DEFERRED')]; off = [(p, r['id']) for p, r in rs if r['status'] == 'DEFERRED']
            ok = not miss and not bad and bool(rs) and (not off if self.final else set(off) <= s3); n = sum(r['status'] == 'PASS' for _, r in rs); m = sum(r['status'] != 'RECORDED' for _, r in rs); ok = None if ok and off and not n else ok      # None: only in a development run, all its checks are S3 checks and were off
            say = f'{title}: {n} of {m} checks pass' + (f'; failed {bad}' if bad else '') + (f'; missing {miss}' if miss else '') + (f'; not run {[i for _, i in off]}' if off else '')
            tell = [r for p, r in rs if (detail or (p, r['id']) in s3 or r['id'] in SHOWN.get(cid, ())) and r['status'] in ('PASS', 'FAIL')]; say += ''.join(f". {r['id']}{'' if r['status'] == 'PASS' else ' FAILED'}: {r['detail'][:1200]}" for r in tell)
            out[cid] = {'id': cid, 'pass': ok, 'line': say, 'decides': decides, 'checks': many(rs)}
        for it, (title, need) in ITEMS.items(): put(it, title, need)
        for a, title in ACHECKS.items(): put(a, title, {'K2': (a,), **({'R1': ('A10', 'A10-S3')} if a == 'A10' else {})}, detail=True)
        for o, (title, need) in OTHER.items(): put(o, title, need, detail=o == 'run-rules')
        put('SPA-audit', 'the tests of the count-only audit of D-V12-L2-7 (not a K check)', {}, decides=False)
        for k in ('K3', 'K5', 'K6', 'K8', 'K13', 'K4'):
            rs = got.get(k, []); own = [r for _, r in rs if r['id'] == k]; ok = bool(own) and all(r['status'] == 'PASS' for _, r in rs); out[k] = {'id': k, 'pass': ok, 'line': own[0]['detail'] if own else 'did not run', 'decides': True, 'checks': many(rs)}
        four = [(p, r) for p, r in got.get('L2-19', []) if r['id'].startswith('L2-19')] + got.get('K7', []); st = {(p, r['id']): r['status'] for p, r in four}; miss = [i for t, ids in K7_NEED.items() for i in ids if (t, i) not in st]
        L = importlib.import_module('l2scan').lint(); T4 = sum(v[0] == 'four' for v in importlib.import_module('time_registry').REGISTRY.values()); ok = not miss and not L and all(r['status'] == 'PASS' for _, r in four)
        out['K7'] = {'id': 'K7', 'pass': ok, 'line': f"{T4} time-indexed lib functions, each with a test at s, ms, us and ns that gives equal outputs and checks its stamps; {sum(r['status'] == 'PASS' for _, r in four)} of {len(four)} lines on them, on the one time-unit helper and on the lint pass; the lint finds {len(L)} raw conversions "
                     f"in the lib files" + (f'; missing {miss}' if miss else ''), 'decides': True, 'checks': many(four)}
        k1 = [out[i] for i in ITEMS]; good = lambda rs: all(r['pass'] is not False for r in rs); say = lambda rs: '' if all(r['pass'] for r in rs) else f"; failed {[r['id'] for r in rs if r['pass'] is False]}, not run {[r['id'] for r in rs if r['pass'] is None]}"
        out['K1'] = {'id': 'K1', 'pass': good(k1), 'line': f"{sum(bool(r['pass']) for r in k1)} of {len(k1)} items L2-1 .. L2-23 pass, on {sum(len(r['checks']) for r in k1)} checks" + say(k1), 'decides': True, 'checks': []}
        k2 = [out[a] for a in ACHECKS]; out['K2'] = {'id': 'K2', 'pass': good(k2), 'line': f"{sum(bool(r['pass']) for r in k2)} of {len(k2)} lines pass: V0.11's A1 to A10 under the repaired library, and A10b" + say(k2), 'decides': True, 'checks': []}
        for name, beside in BESIDE.items():
            rs = got.get(name, []); ok = bool(rs) and all(r.get('holds') for _, r in rs); main = next((r for _, r in rs if r['id'] == name), rs[0][1] if rs else None); out[name] = {'id': name, 'pass': ok, 'line': (main['detail'] if main else 'did not run') + f' (the reading adopted is the row {beside})', 'decides': False, 'as_written': True, 'checks': many(rs)}
            if (not rs and any(p in self.done for (p, _), n in AS_WRITTEN.items() if n == name)) or any(r['status'] != 'RECORDED' for _, r in rs): lost.append((name, dict(id=name, status='FAIL', desc='an as-written result was not recorded', detail=str([(p, r['id'], r['status']) for p, r in rs]))))
        order = ['K1', *ITEMS, 'K2', *ACHECKS, 'K3', 'K4', 'K5', 'K6', 'K7', 'K8', 'K13', *OTHER, 'SPA-audit', *BESIDE]; return {k: out[k] for k in order}, lost

    # ------------------------------------------------------------------ the register
    def register_checks(self):
        """one deterministic key per K check of this file, registered before the first part runs (2.9; committed= the pinned hash, no git)"""
        lib = self.lib; pid = lib.prereg_id('L2.B'); files = [os.path.join(HERE, f) for f in ('l2_accept.py', 'l2_inventory.py', 'lib.py', 'lib_engine.py', 'lib_stats.py', 'lib_power.py')]; keys = {}
        for k, t in KEYED.items(): keys[k] = lib.begin_run('deterministic', f'{self.batch} {k}: {t} (not a hypothesis test)', dict(item='L2 acceptance', check=k, batch=self.batch, code_sha256=self.sig), None, files, prereg=pid, kind='test').key
        return keys

    def outcomes(self, passed, n, note):
        """the outcome line of each key, once (a restart after the record was fixed adds only the missing ones)"""
        R = self.lib.register(); there = self.ended()
        for k, key in self.state['keys'].items():
            if key not in there: R.update(key, 'passed' if passed.get(k) else 'failed', n=n.get(k), note=note)

    def ended(self): return {r.get('key') for r in self.lib.register().T.rows() if r.get('status') in ('passed', 'failed')}

    def open_vault(self):
        """the batch's vault line, once, right before the first S3 check; its presence in the file itself is confirmed"""
        lib = self.lib; lib.register().vault_open(self.batch); line = lib.vault_line(self.batch); there = [r for r in (json.loads(x) for x in open(lib.REGISTER, encoding='utf-8') if x.strip()) if r.get('name') == line and r.get('status') == 'ran']
        if len(there) != 1 or there[0].get('family') != 'vault_2025': raise RuntimeError(f'{line!r} is not in the register once: {len(there)}')
        self.state.setdefault('vault_opened', there[0]['t']); self.save_state(); self.say(f'[accept] the register holds the line {line!r} ({there[0]["t"]} UTC)', flush=True)

    def close_vault(self):
        m = self.lib.register().vault_close(self.batch); self.state.setdefault('vault_closed', m['t']); self.save_state(); self.say(f"[accept] the line is marked as used ({m['t']} UTC): it opens S3 no more", flush=True)

    def save_state(self): write(os.path.join(self.base, 'state.json'), dict(self.state, batch=self.batch, mode=self.mode, sig=self.sig))

    # ------------------------------------------------------------------ the record
    def vault_lines(self):
        """every vault_2025 line of the register: (openings, marks), each as dict(t, name)"""
        rs = [r for r in (json.loads(x) for x in open(self.lib.REGISTER, encoding='utf-8') if x.strip()) if r.get('family') == 'vault_2025']; f = lambda s: [dict(t=r['t'], name=r['name']) for r in rs if r['status'] == s]; return f('ran'), f('archived')

    def record(self, rows, lost):
        lib = self.lib; FA, hits = self.FA, self.hits; l2t = importlib.import_module('l2t'); opened, marks = self.vault_lines(); own = [r for r in (json.loads(x) for x in open(lib.REGISTER, encoding='utf-8') if x.strip())][1493:]; s3 = {c: dict(v, part=p) for p, d in self.done.items() for c, v in d.get('s3', {}).items()}
        libs = lambda v: sorted({f.split('/')[-1] for f in v['ran_code_of'] if re.fullmatch(r'research_V0\.12/lib\w*\.py', f)}); imported = lambda v: sorted({n + '.py' for n in self.done[v['part']].get('loaded', [])} | set(libs(v)))
        ss = {c: dict(file=v['file'], reads=S3_READS[c], passed=next(r['status'] for r in self.done[v['part']]['rows'] if r['id'] == c) == 'PASS', counted_in_k=c not in l2t.S3_SAME, same_as=l2t.S3_SAME.get(c), secs=v['secs'], lib_files={f: self.code[f] for f in imported(v)}, lib_files_run=libs(v),
                      other_code={f: sha(os.path.join(BOT, f)) for f in v['ran_code_of'] if not re.fullmatch(r'research_V0\.12/lib\w*\.py', f) and '/cache/' not in f}) for c, v in s3.items()}
        audit = load(os.path.join(HERE, 'out', 'L2_audit_spa.json')); ok = all(r['pass'] is True or (r['pass'] is None and not self.final) for r in rows.values() if r['decides']) and not lost and all(p in self.done for p in PARTS) and (not self.final or (sorted(s3) == sorted(c for v in l2t.S3_CHECKS.values() for c in v) and all(v['lib_files_run'] for v in ss.values())))
        fails = [r['id'] for r in rows.values() if r['decides'] and (r['pass'] is False or (self.final and r['pass'] is None))] + [f"{p}:{r['id']}" for p, r in lost] + [p for p in PARTS if p not in self.done]; aw = [r['id'] for r in rows.values() if r.get('as_written') and not r['pass']]; dev = self.deviation_file(rows); T = lib.register().T
        return dict(item="PREREG-2 section 3, batch L2: acceptance of the repair part (K1 to K8, K13)", batch=self.batch, mode=self.mode, utc=utc(), passed=bool(ok), owner_acceptance_required=True, failures=fails, as_written_failures=aw, deviations=[d['id'] for d in dev['deviations']],
                    checks=list(rows.values()), s3=dict(checks=ss, in_k=[c for c in ss if ss[c]['counted_in_k']], count_in_k=sum(v['counted_in_k'] for v in ss.values()), opened=self.state.get('vault_opened'), closed=self.state.get('vault_closed'),
                                                       note="lib_files: the hashes of the lib files that the check's file imports; the close step reruns the check only if one of them has changed (D-V12-L2-1 item 2). lib_files_run: the ones whose functions the check itself ran, shown for the reader. Each check counts as one test in L2.C's K, a pair that is the same computation once (D-V12-L2-1 item 6)"),
                    vault_2025=dict(openings=len(opened), by_v011=sum('research_V0.11' in x['name'] for x in opened), by_v012=[x for x in opened if 'research_V0.12' in x['name']], marked_as_used=marks, lines=[x['name'] for x in opened]),
                    spa_audit=dict(what="D-V12-L2-7, the count-only audit of V0.11's stored SPA runs (not a K check): out/L2_audit_spa.json's summary", summary=audit['summary'], sha256=sha(os.path.join(HERE, 'out', 'L2_audit_spa.json'))),
                    register=dict(lines=1493 + len(own), distinct_keys=T.count(), appended_by_v012=[[r['t'], r['family'], r['status'], r['name']] for r in own], note="the lines after V0.11's 1,493; this run's outcome lines for K1, K3 to K8 and K13 are written after this record"),
                    run=dict(started=self.state.get('started'), parts={p: dict(secs=d['secs'], utc=d['utc'], starts=self.state.get('starts', {}).get(p)) for p, d in self.done.items()}, development_run=load(self.ready) if self.final and os.path.exists(self.ready) else None, process_starts=len(FA['process']) + len(hits),
                             hosts_other_than_this_machine=sorted(set(FA['hosts'])), files_written_outside_this_folder=sorted(set(FA['writes'])), files_opened_in_app_state_or_secrets=sorted(set(FA['bot']))),
                    code_sha256=self.code, code_signature=self.sig, prereg_sha256=sha(lib.PREREG_FILE), owner_session_file_sha256=dev['source_sha256'], snapshot_list_sha256=self.code['out/app_snapshot.sha256'],
                    note=('One row per check: id, pass, line; `checks`: the lines of the test files it rests on, as [file tag, id, status, what it checks]. `decides` false: the row does not decide `passed` (an as-written result, or the SPA audit). Booleans, counts and maximum differences only. The full lines of the tests are in the log of the run (cache/logs, not under version control). '
                          'No other batch runs before the owner accepts this record with its deviations.')), dev

    def owner_file(self):
        """L2_OWNER_SESSION.md as this run reads it: a final run copies it into its folder when it starts, because the owner's session may add an entry while it runs"""
        p = os.path.join(HERE, 'L2_OWNER_SESSION.md'); q = os.path.join(self.base, 'L2_OWNER_SESSION.md')
        if not self.final: return p
        if not self.state.get('owner_file_sha256'):
            data = open(p, 'rb').read(); os.makedirs(self.base, exist_ok=True); open(q, 'wb').write(data); self.state['owner_file_sha256'] = hashlib.sha256(data).hexdigest()
        if sha(q) != self.state['owner_file_sha256']: raise RuntimeError(f'{q} changed since the run started')
        return q

    def deviation_file(self, rows=None):
        """out/L2_deviations.json: one entry per deviation of L2_OWNER_SESSION.md with the rows it touches; ValueError for an entry without a list or a row
        that does not exist (rows None: only the lists are checked, before anything runs)"""
        p = self.owner_file(); D = deviations(open(p, encoding='utf-8').read()); out = []
        for did, title in D:
            n = int(did.rsplit('-', 1)[1]); t = TOUCHES.get(n)
            if n > LAST and t is None: out.append(dict(id=did, title=title, checks=[], decided_by_reading=[], added_after='L2 acceptance')); continue
            if not t or (rows is not None and any(x not in rows for x in t)): raise ValueError(f'{did}: the rows it touches are not listed, or one does not exist: {t}')
            out.append(dict(id=did, title=title, checks=list(t), decided_by_reading=[x for x in t if rows and rows[x].get('as_written')]))
        if not set(TOUCHES) <= set(range(1, len(D) + 1)): raise ValueError(f'{len(TOUCHES)} deviations have a list of rows, {len(D)} are in L2_OWNER_SESSION.md')
        return dict(item='the deviations of batch L2 (PREREG-2 2.14), from L2_OWNER_SESSION.md', source_sha256=sha(p), deviations=out, note='checks: the rows of the acceptance record that the deviation touches; decided_by_reading: the as-written results it records. The full text of each is in L2_OWNER_SESSION.md')

    # ------------------------------------------------------------------ the whole run
    def refuse(self):
        """why this run must not start, or None"""
        if self.mode == 'dev': return None
        if self.mode == 'rehearse' and not os.path.exists(os.path.join(HERE, 'SANDBOX_MARK')): return 'a rehearsal runs only in a sandbox copy of this folder (the file SANDBOX_MARK is not here)'
        done = os.path.join(self.out, self.name + '.json'); fixed = self.state.get('recorded')
        if os.path.exists(done) and (not fixed or sha(done) != fixed['files'][self.name + '.json']): return f'{os.path.basename(done)} exists: this acceptance has run (a later round has its own batch)'
        if fixed: return None if self.missing() else 'this acceptance has run: its record and its outcome lines are complete'
        if self.state and self.state.get('sig') != self.sig: return 'the code changed since this run started: it cannot be continued'
        r = load(self.ready) if os.path.exists(self.ready) else {}
        if r.get('sig') != self.sig or r.get('passed') is not True: return 'no complete development run has passed on this code (python3 -I l2_accept.py --dev): S3 is opened only when everything else passes'
        why = self.lib.vault_used(self.batch)            # a line that is marked as used is no obstacle to a run that read all it had to read under it
        return f'the vault line of {self.batch!r} opens S3 no more: {why}' if why and not (self.state and all(self.finished(p) for p in self.s3_parts())) else None

    def missing(self):
        """what publish() has still to write: the files of the fixed record and the outcome lines"""
        there = self.ended(); return [n for f in self.state['recorded']['files'] for n in (f, f[:-5] + '.sha256') if not os.path.exists(os.path.join(self.out, n))] + [k for k, key in self.state['keys'].items() if key not in there]

    def publish(self):
        """puts the files of the fixed record into out/, each with its .sha256, and writes the outcome line of every key. What is there already is left
        as it is and nothing is replaced, so a restart at this point completes the run and changes nothing else"""
        fx = self.state['recorded']; d = os.path.join(self.base, 'record')
        for n, h in fx['files'].items():
            data = open(os.path.join(d, n), 'rb').read(); p = os.path.join(self.out, n)
            if hashlib.sha256(data).hexdigest() != h: raise RuntimeError(f'{n}: the saved copy changed since the record was fixed')
            if os.path.exists(p) and sha(p) != h: raise RuntimeError(f'out/{n} is there with another content: it is never replaced')
            for q, x in ((p, data), (p[:-5] + '.sha256', f'{h}  out/{n}\n'.encode())):
                if not os.path.exists(q):
                    with open(q + '.tmp', 'wb') as f: f.write(x)
                    os.replace(q + '.tmp', q)
        rec = load(os.path.join(d, self.name + '.json')); self.outcomes({c['id']: c['pass'] for c in rec['checks']}, fx['n'], f"{self.batch}: passed {rec['passed']}; out/{self.name}.json sha256 {fx['files'][self.name + '.json'][:16]}"); return 0 if rec['passed'] else 1

    def run(self, only=None, resume=False):
        """0 when the run passed. Development: every part (or `only` some), S3 off. Final: registered, S3 opened once, the record written"""
        sp = os.path.join(self.base, 'state.json'); self.state = load(sp) if os.path.exists(sp) and self.final else {}
        if self.state.get('stopped'): self.state = {}                       # a run that stopped before S3 was opened: the next one starts anew
        why = self.refuse()
        if why: self.say(f'[accept] refused: {why}', flush=True); return 2
        if self.state.get('recorded'): self.say(f'[accept] the record was fixed before the stop; still to write: {self.missing()}', flush=True); return self.publish()
        L = self.lib; L.check_prereg(); L.check_env(); L.check_register(); first = not self.state; self.deviation_file()
        with no_processes() as self.hits, facts() as self.FA:
            L.check_snapshot(); self.state.setdefault('started', utc())
            if self.final and 'keys' not in self.state: self.state['keys'] = self.register_checks(); self.say(f"[accept] {len(self.state['keys'])} checks registered before anything ran: {', '.join(self.state['keys'])}", flush=True)
            if first: self.save_state()
            keep = self.keep = bool(resume or (self.final and not first)); s3 = self.s3_parts(); todo = [p for p in PARTS if not only or p in only]
            for p in [x for x in todo if x not in s3]: self.done[p] = (self.kept(p) if keep else None) or self.run_part(p)
            bad = [f"{p}:{r['id']}" for p, d in self.done.items() for r in d['rows'] if r['status'] == 'FAIL' and p not in s3]
            if self.final and bad:
                self.state['stopped'] = utc(); self.save_state(); self.outcomes({}, {}, f'stopped before S3 was opened: {bad}'[:290]); self.say(f'[accept] STOPPED before S3 was opened; failed: {bad}', flush=True); return 1
            left = [p for p in todo if p in s3 and not (keep and self.finished(p))]
            if self.final and left: self.open_vault()
            for p in [x for x in todo if x in s3]: self.done[p] = (self.kept(p) if keep else None) or self.run_part(p, s3=self.final)
            if self.final: self.close_vault()
        self.done['K4'] = dict(self.k4(), sig=self.sig, secs=0.0, utc=utc(), part='K4'); return self.end(only)

    def end(self, only):
        """judge what ran, print a line per row, write the record (a partial development run only prints). A final run first fixes the record in its own
        folder, notes its hashes, and then publishes it (publish())"""
        rows, lost = self.judge(); rec, dev = self.record(rows, lost) if not only else (None, None)
        for r in rows.values(): self.say(f"[accept] {('NOT RUN' if r['pass'] is None else 'PASS' if r['pass'] else 'FAIL') if not r.get('as_written') else ('AS WRITTEN: HOLDS' if r['pass'] else 'AS WRITTEN: DOES NOT HOLD')} {r['id']}: {r['line']}", flush=True) if r['checks'] or not only else None
        for p, r in lost: self.say(f"[accept] FAIL {p}:{r['id']} ({r['status']}): {r['desc']} | {r['detail']}", flush=True)
        if only: return 0 if not lost and all(r['pass'] is not False for r in rows.values() if r['checks'] and r['decides']) else 1
        odd = floats_in(rec)
        if odd: raise RuntimeError(f'the record holds numbers that are not counts: {sorted(set(odd))}')
        d = os.path.join(self.base, 'record') if self.final else self.out; O = lambda n: os.path.join(d, n); h = {}; table = self.done['K13'].get('table') if 'K13' in self.done else None; pre = 'L2' if self.name == 'L2_accept' else self.name
        def put(n, x):
            h[n] = write(O(n), x)
            with open(O(n[:-5] + '.sha256'), 'w', encoding='utf-8') as f: f.write(f'{h[n]}  out/{n}\n')
        put(f'{pre}_deviations.json', dev)
        if table is not None:                          # the table as lib gives it to every later step (2.9)
            put(f'{pre}_earlier_trials.json', table); back = self.lib.earlier_trials(path=O(f'{pre}_earlier_trials.json')); same = back == {k: v['count'] for k, v in table['lists'].items()}; rec['earlier_trials'] = dict(counts=back, read_back_by_lib=same)
            if not same: rec['passed'] = False; rec['failures'].append('lib.earlier_trials')
        rec['files_written_beside'] = dict(h); put(self.name + '.json', rec); x = h[self.name + '.json']
        if self.final:
            n = {k: self.done.get(k, {}).get('n') or len(rows[k]['checks']) for k in KEYED}; n['K1'] = sum(len(rows[i]['checks']) for i in ITEMS)
            self.state['recorded'] = dict(utc=utc(), files=h, n=n); self.save_state(); self.publish()
        elif rec['passed']: write(self.ready, dict(sig=self.sig, passed=True, utc=utc(), checks=len(rec['checks']), s3_checks_off=sum(r[2] == 'DEFERRED' for c in rec['checks'] for r in c['checks'])))
        elif os.path.exists(self.ready): os.remove(self.ready)
        self.say(f"[accept] {'PASSED' if rec['passed'] else 'FAILED'}: {sum(bool(r['pass']) for r in rows.values() if r['decides'])} of {sum(r['decides'] for r in rows.values())} deciding rows pass{'' if self.final else f", {sum(r['pass'] is None for r in rows.values())} not run"}; as written, these do not hold: {rec['as_written_failures']}; failures {rec['failures']}; "
                 f"{'S3 checks run ' + str(len(rec['s3']['checks'])) + ', ' + str(rec['s3']['count_in_k']) + ' tests in K' if self.final else 'the S3 checks were off'}; vault openings in the register {rec['vault_2025']['openings']}; wrote {os.path.relpath(os.path.join(self.out, self.name + '.json'), HERE)} ({x[:16]}...) "
                 f"({time.time() - self.t0:.0f} s)", flush=True); return 0 if rec['passed'] else 1


def main(argv=()):
    a = list(argv); mode = [m for m in ('dev', 'final', 'rehearse') if '--' + m in a]; opt = lambda k: next((x.split('=', 1)[1].strip('\'"') for x in a if x.startswith(f'--{k}=')), None)
    known = all(x in ('--dev', '--final', '--rehearse', '--resume') or x.startswith(('--only=', '--batch=')) for x in a)
    if len(mode) != 1 or not known or (opt('only') and mode[0] != 'dev'): raise SystemExit("usage: l2_accept.py --dev [--only=<part>,...] [--resume] | --final [--batch='L2 acceptance'] | --rehearse")
    only = [x for x in (opt('only') or '').split(',') if x]
    if set(only) - set(PARTS): raise SystemExit(f'no such part: {sorted(set(only) - set(PARTS))}; the parts are {list(PARTS)}')
    return Accept(mode[0], opt('batch') or 'L2 acceptance').run(only=only, resume='--resume' in a)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
