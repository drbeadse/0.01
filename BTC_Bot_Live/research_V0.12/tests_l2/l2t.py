"""Shared helpers of the batch-L2 tests (PREREG-2 section 3). Run every test file with `python3 -I tests_l2/<file>.py` from
research_V0.12: no network, nothing written outside research_V0.12/cache (development results go to cache/dev/tests_l2/).

Contents: the path set-up (python -I adds neither the script's folder nor the working folder), the result lines, the four index
resolutions and the four-resolution test registry (L2-19), a fake minute store (synthetic data only; the real store is opened only by
tests that need it, through the snapshot), and a read-only loader of single V0.11 functions (their source, executed in a namespace of
the test's choosing, for before/after and identity checks; research_V0.11 is never imported as a package and never written).
Added by the completion round of the R1 and R2 fix rounds: seed_child (integer seeds derived from the seed table, D-V12-L2-5),
Results.s3_only (how an S3 check reports outside the acceptance run, D-V12-L2-1), Results.LAST (the rows of the last run of each
test file, for a caller in the same process), and snapshot_verified with the hash check inside snapshot_ready (the A8 analogue
before any check uses the snapshot). Added by the last fix round (2026-12-23): the one gate of every S3 check (S3_BATCHES, s3_batch_arg,
s3_gate, under_vault, run_s3; the owner's session's third sitting, L2_OWNER_SESSION.md), and stored_ref, the check of a byte copy under
cache/ref."""
import ast, json, os, shutil, sys, time, traceback

T_DIR = os.path.dirname(os.path.abspath(__file__))
R12 = os.path.dirname(T_DIR)
ROOT = os.path.dirname(R12)
V011 = os.path.join(ROOT, 'research_V0.11')
for _p in (T_DIR, R12):
    if _p not in sys.path: sys.path.insert(0, _p)
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ.setdefault(_v, '1')
sys.dont_write_bytecode = True

import numpy as np, pandas as pd
import lib

UNITS = ('s', 'ms', 'us', 'ns')
SEED = 20261222 + 1000 * 1 + 0          # PREREG-2 2.8 seed table: batch L2 (b = 1), shared inputs (a = 0); fixtures only
DEV = os.path.join(lib.CACHE, 'dev', 'tests_l2')
TMPD = os.path.join(lib.TMP, 'tests_l2')
for _d in (DEV, TMPD): os.makedirs(_d, exist_ok=True)

def rngs(n):
    """n independent generators from the seed-table seed (SeedSequence children)"""
    return [np.random.default_rng(s) for s in np.random.SeedSequence(SEED).spawn(n)]

def seed_child(*key):
    """an integer seed for a draw inside a statistic that takes `seed=` and builds its own generator (a bootstrap): the first 32-bit word
    of SeedSequence(SEED, spawn_key=key), so the draw descends from the seed-table seed of batch L2's shared inputs (PREREG-2 2.8: every
    random draw of this program; owner-session decision D-V12-L2-5: every new draw of the L2 tests uses the seed table). SEED + k is not
    used for this: 20262223 to 20262227 are the seed-table seeds of L2.C's calibration and size studies, of L2.N and of L2.F. Keys
    (1, item, k) are sub-batch R1's namespace (R2's fixtures use (2, item, k))."""
    return int(np.random.SeedSequence(SEED, spawn_key=tuple(int(v) for v in key)).generate_state(1)[0])


# ------------------------------------------------------------------ result lines
S3_NOT_RUN = 'not run here (S3 check, acceptance run only)'      # how an S3 check reports outside the acceptance run (D-V12-L2-1)

class Results:
    LAST = {}            # tag -> the Results of the last run of that test file in this process (an in-process caller, the acceptance run, reads its rows)

    def __init__(self, tag, only=None, skip=None):
        """only / skip: check ids to run alone or to leave out (development runs: python3 -I tests_l2/<file>.py -k=<id>,<id> or -x=<id>);
        a check that is left out is neither run nor recorded"""
        self.tag = tag; self.rows = []; self.t0 = time.time(); self.only = set(only or ()); self.skip = set(skip or ())
        Results.LAST[tag] = self

    def wanted(self, cid):
        return (not self.only or cid in self.only) and cid not in self.skip

    def add(self, cid, status, desc, detail='', **extra):
        if not self.wanted(cid): return True
        self.rows.append(dict(id=cid, status=status, desc=desc, detail=detail, **extra))
        print(f'[{self.tag}] {status} {cid}: {desc}' + (f' | {detail}' if detail else ''), flush=True)
        return status == 'PASS'

    def check(self, cid, cond, desc, detail=''):
        return self.add(cid, 'PASS' if cond else 'FAIL', desc, detail)

    def deferred(self, cid, desc, why):
        return self.add(cid, 'DEFERRED', desc, why)

    def s3_only(self, cid, desc, why=''):
        """a registered check that needs S3 data (rows dated 2025-12-09 or later), outside the acceptance run (owner-session decision
        D-V12-L2-1 items 1, 2 and 4): it is not run here. Its line says 'not run here (S3 check, acceptance run only)' and has the
        status DEFERRED, never PASS; it runs once, in the final acceptance run, which names its batch (--s3-batch=<batch>) after
        lib.register().vault_open(<batch>) has written that batch's vault_open line."""
        return self.add(cid, 'DEFERRED', desc, S3_NOT_RUN + (': ' + why if why else ''), s3_only=True)

    def run(self, cid, desc, fn):
        """fn() -> (bool, detail); an exception is a FAIL with its last trace lines"""
        if not self.wanted(cid): return True
        try: ok, detail = fn()
        except Exception as e:
            ok = False; detail = f'{type(e).__name__}: {e} :: ' + ' / '.join(traceback.format_exc().strip().splitlines()[-4:])
        return self.check(cid, ok, desc, detail)

    def record(self, cid, desc, fn):
        """a RECORDED result (L2 fix round of R4; PREREG-2 2.14 and the owner-session decision D-V12-L2-2): fn() -> (holds, detail) of a
        check that PREREG-2 registers and that cannot hold as written. Its as-written result is printed as it comes out, 'AS WRITTEN:
        HOLDS' or 'AS WRITTEN: DOES NOT HOLD', and kept beside the adopted reading; it is never replaced. The line is neither a PASS nor
        a FAIL of the test file: it is counted apart in the summary line and does not change the exit code. If fn() raises, the record
        could not be made and the line is a FAIL."""
        if not self.wanted(cid): return None
        try: holds, detail = fn()
        except Exception as e:
            self.check(cid, False, desc, f'{type(e).__name__}: {e} :: ' + ' / '.join(traceback.format_exc().strip().splitlines()[-4:])); return None
        self.add(cid, 'RECORDED', desc, ('AS WRITTEN: HOLDS. ' if holds else 'AS WRITTEN: DOES NOT HOLD. ') + detail, holds=bool(holds))
        return bool(holds)

    def summary(self):
        n = {s: sum(r['status'] == s for r in self.rows) for s in ('PASS', 'FAIL', 'DEFERRED')}
        rec = sum(r['status'] == 'RECORDED' for r in self.rows)       # as-written results recorded beside an adopted reading: named only where a file has one
        print(f'[{self.tag}] summary: {n["PASS"]} PASS, {n["FAIL"]} FAIL, {n["DEFERRED"]} DEFERRED' + (f', {rec} RECORDED' if rec else '') + f' ({time.time() - self.t0:.1f} s)', flush=True)
        if rec: n['RECORDED'] = rec
        return n

    def save(self, name):
        p = os.path.join(DEV, name + '.json')
        json.dump(dict(tag=self.tag, utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), rows=self.rows, summary=self.summary()), open(p, 'w'), indent=1, default=str)
        return p

    def exit_code(self):
        return 1 if any(r['status'] == 'FAIL' for r in self.rows) else 0


# ------------------------------------------------------------------ four index resolutions (L2-19)
FOUR = {}            # lib function (qualified name) -> [test functions]; a test function f(unit) returns a value that must be equal at every unit

def four_units(*names):
    def deco(fn):
        fn.covers = tuple(names)
        for n in names: FOUR.setdefault(n, []).append(fn)
        return fn
    return deco

def as_unit(x, unit):
    """a time index, Series index, frame index or Timestamp cast to a resolution (values unchanged)"""
    if isinstance(x, pd.Timestamp): return x.as_unit(unit)
    if isinstance(x, pd.DatetimeIndex): return x.as_unit(unit)
    if isinstance(x, (pd.Series, pd.DataFrame)):
        y = x.copy(); y.index = pd.DatetimeIndex(y.index).as_unit(unit); return y
    raise TypeError(type(x))

def canon(v):
    """a comparable form: time indexes by their UTC nanosecond values (not their resolution), frames by index, columns and values"""
    if isinstance(v, pd.DatetimeIndex):
        i = v.tz_convert('UTC') if v.tz is not None else v
        return ('dtindex', tuple(int(t.value) for t in i))
    if isinstance(v, pd.Timestamp): return ('ts', int(v.value), str(v.tz))
    if isinstance(v, pd.DataFrame):
        return ('df', canon(v.index) if isinstance(v.index, pd.DatetimeIndex) else tuple(v.index), tuple(v.columns), canon(v.to_numpy()))
    if isinstance(v, pd.Series):
        return ('s', canon(v.index) if isinstance(v.index, pd.DatetimeIndex) else tuple(v.index), canon(v.to_numpy()))
    if isinstance(v, np.ndarray):
        if v.dtype.kind == 'M': return ('dt64', tuple(pd.DatetimeIndex(v.ravel()).as_unit('ns').asi8.tolist()))
        if v.dtype.kind == 'f':
            x = v.ravel().astype(float); m = np.isnan(x); return ('f', v.shape, tuple(np.where(m, 0., x).tolist()), tuple(m.tolist()))
        return ('a', v.shape, tuple(v.ravel().tolist()))
    if isinstance(v, dict): return ('d', tuple((k, canon(v[k])) for k in sorted(v, key=str)))
    if isinstance(v, (list, tuple)): return ('l', tuple(canon(x) for x in v))
    if isinstance(v, float) and v != v: return ('nan',)
    if isinstance(v, (np.floating,)): return canon(float(v))
    if isinstance(v, (np.integer,)): return int(v)
    return v

def run_four(names=None):
    """run every registered four-resolution test (or those covering `names`); returns {function: [(test name, {unit: 'ok' or error},
    equal across units)]}"""
    out = {}; done = {}
    for fn_name, tests in sorted(FOUR.items()):
        if names and fn_name not in names: continue
        for t in tests:
            if t not in done:
                per = {}; vals = {}
                for u in UNITS:
                    try: vals[u] = canon(t(u)); per[u] = 'ok'
                    except Exception as e: per[u] = f'{type(e).__name__}: {e}'[:300]
                eq = all(per[u] == 'ok' for u in UNITS) and all(vals[u] == vals[UNITS[0]] for u in UNITS)
                done[t] = (t.__name__, per, eq)
            out.setdefault(fn_name, []).append(done[t])
    return out


# ------------------------------------------------------------------ a fake minute store (synthetic data; the interface of histstore.Store)
class FakeStore:
    """m1, alt, frame and daily_closes of histstore.Store on synthetic arrays: minutes keyed by epoch minute (em); day = em // 1440"""
    def __init__(self, m1=None, alt=None, closes=None):
        self.M = m1 or {}; self.A = alt or {}; self.C = closes; self.calls = []

    @staticmethod
    def _cut(d, day0, day1):
        if not d or not len(d['em']): return {k: np.asarray(v)[:0] for k, v in d.items()} if d else d
        day = np.asarray(d['em'], np.int64) // 1440; k = np.ones(len(day), bool)
        if day0 is not None: k &= day >= int(day0)
        if day1 is not None: k &= day < int(day1)
        return {c: np.asarray(v)[k] for c, v in d.items()}

    def m1(self, day0=None, day1=None, check=None):
        self.calls.append(('m1', day0, day1)); return self._cut(self.M, day0, day1)

    def alt(self, src, day0=None, day1=None):
        self.calls.append(('alt', src, day0, day1))
        d = self.A.get(src)
        if d is None: return dict(em=np.zeros(0, np.int64), o=np.zeros(0), h=np.zeros(0), l=np.zeros(0), c=np.zeros(0), vs=np.zeros(0, np.int64))
        return self._cut(d, day0, day1)

    def frame(self, name, day0=None, day1=None, done_only=True, cols=None):
        self.calls.append(('frame', name, day0, day1)); return dict(name=name, day0=day0, day1=day1, cols=cols)

    def daily_closes(self):
        return self.C


class use_store:
    """with use_store(FakeStore(...)): lib.store() returns the fake store inside the block"""
    def __init__(self, st): self.st = st
    def __enter__(self): self.old = lib._STORE; lib._STORE = self.st; return self.st
    def __exit__(self, *e): lib._STORE = self.old; return False


# ------------------------------------------------------------------ the S3 guard (L2 fix round of R1)
S3_DAY = int(lib._day(lib.S3[0]))       # 2025-12-09: the first S3 day; L2 reads no S3 minute or quote (PREREG-2 section 3, L2.P, 2.3, 2.9)

class _S3RefusedLocal(RuntimeError):
    """a store request that would read S3 data (a day >= S3_DAY, or an open-ended range); raised before the store is queried"""

# L2 fix round of R3 (owner-session decision D-V12-L2-1 item 4): the same guard now lives in lib (lib.S3Refused, lib.s3_days, the
# guarded store behind lib.store()); the tests' guard raises lib's exception class, so one `except l2t.S3Refused` catches both layers
S3Refused = getattr(lib, 'S3Refused', _S3RefusedLocal)

class NoS3Store:
    """a guard around a minute store (the real one or a FakeStore): every m1, alt or frame request must name a bounded day range that
    ends at or before S3's first day (day1 <= S3_DAY; day1 is exclusive), otherwise S3Refused is raised before the request reaches the
    store, so no S3 row is ever read. The verifier of R1 found that L2-2b and A10 read the whole quote span (through 2026-12-09) and S3
    minutes with no vault_open; every real-store check of the L2 tests runs inside this guard. Store metadata (span, alt_span,
    daily_closes: the pre-2011 closes) passes through. `calls` records (method, source, day0, day1) of every request let through."""
    def __init__(self, st, s3_day=S3_DAY): self.st = st; self.s3 = int(s3_day); self.calls = []

    def _ok(self, what, day0, day1):
        if day1 is None: raise S3Refused(f'{what}: open-ended range (day1 None) would read S3 (first S3 day {self.s3})')
        if int(day1) > self.s3 or (day0 is not None and int(day0) >= self.s3):
            raise S3Refused(f'{what}: days [{day0}, {day1}) reach S3 (first S3 day {self.s3})')

    def m1(self, day0=None, day1=None, check=None):
        self._ok('m1', day0, day1); self.calls.append(('m1', None, day0, day1))
        return self.st.m1(day0, day1) if check is None else self.st.m1(day0, day1, check)

    def alt(self, src, day0=None, day1=None):
        self._ok(f'alt {src}', day0, day1); self.calls.append(('alt', src, day0, day1)); return self.st.alt(src, day0, day1)

    def frame(self, name, day0=None, day1=None, done_only=True, cols=None):
        self._ok(f'frame {name}', day0, day1); self.calls.append(('frame', name, day0, day1))
        return self.st.frame(name, day0, day1, done_only=done_only, cols=cols)

    def daily_closes(self): return self.st.daily_closes()

    def __getattr__(self, name):
        # metadata passes; on a store that carries lib's own S3 guard (the real store behind lib.store(), L2 fix round of R3) every
        # other method passes to that guard, which refuses an S3 read itself; on an unguarded (fake) store nothing else is allowed
        if name in ('span', 'alt_span', 'meta', 'last_min', 'daily_closes_n') or getattr(self.st, 's3_guard', False): return getattr(self.st, name)
        raise S3Refused(f'store method {name} is not allowed through the S3 guard')

    def max_day(self):
        """the largest day1 (exclusive) of any request let through (None if none)"""
        return max((int(c[3]) for c in self.calls), default=None)

class no_s3:
    """with no_s3() as g: lib.store() inside the block is the S3 guard around the current store (the real one unless a test set a fake)"""
    def __enter__(self):
        self.old = lib._STORE; self.g = NoS3Store(lib.store()); lib._STORE = self.g; return self.g
    def __exit__(self, *e): lib._STORE = self.old; return False


def synth_minutes(day0='2024-09-29', ndays=3, seed_k=0, missing=(), flag1=()):
    """a deterministic synthetic minute set (the store's m1 arrays): close = 60,000 x (1 + 0.001 sin(i / 37) + 0.0005 cos(i / 11)),
    minutes listed in `missing` (offsets) left out, those in `flag1` flagged 1 (no trade)"""
    e0 = int(lib.epoch_min(lib.T(day0))); n = ndays * 1440; i = np.arange(n)
    c = 60000. * (1 + .001 * np.sin(i / 37.) + .0005 * np.cos(i / 11.)); o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) * (1 + 1e-4); l = np.minimum(o, c) * (1 - 1e-4); vs = ((i % 7) + 1) * 10 ** 7; flag = np.zeros(n, np.int8)
    flag[list(flag1)] = 1; vs[list(flag1)] = 0
    keep = np.ones(n, bool); keep[list(missing)] = False
    return dict(em=(e0 + i)[keep].astype(np.int64), o=o[keep], h=h[keep], l=l[keep], c=c[keep], vs=vs[keep].astype(np.int64), flag=flag[keep])


def synth_quotes(day0='2024-09-30', ndays=2, changes=None):
    """synthetic CEX.IO best bid and ask minute closes from day0 (alt rows): bid/ask change only at the listed minute offsets
    (`changes` = {offset: 'bid' | 'ask' | 'both'}); returns (bid alt dict, ask alt dict, the expected staleness per row)"""
    e0 = int(lib.epoch_min(lib.T(day0))); n = ndays * 1440; changes = changes or {}
    bid = np.empty(n); ask = np.empty(n); b, a = 59990., 60010.; last = 0; stale = np.empty(n)
    for k in range(n):
        w = changes.get(k)
        if w in ('bid', 'both'): b += 1.5
        if w in ('ask', 'both'): a += 2.5
        if k == 0 or w is not None: last = k
        bid[k] = b; ask[k] = a; stale[k] = k - last
    em = (e0 + np.arange(n)).astype(np.int64); z = np.zeros(n, np.int64)
    return (dict(em=em, o=bid, h=bid, l=bid, c=bid, vs=z), dict(em=em.copy(), o=ask, h=ask, l=ask, c=ask, vs=z.copy()), stale)


# ------------------------------------------------------------------ synthetic stores in the bot's own file format (L2 fix round of R3)
def sqlite_store(name, M, alt=None, derive=True):
    """a minute store file in the bot's own format (the snapshot's histstore.Store: day blocks, the bar table built by its derive()),
    filled with synthetic minutes M (m1 arrays) and synthetic other series alt ({source: alt arrays}), under cache/tmp/tests_l2/stores.
    Returns its path; open it with lib.guarded_store(path) (lib's S3 guard) or the snapshot's Store(path, ro=True) (plain)."""
    H = lib.snap('histstore'); d = os.path.join(TMPD, 'stores'); os.makedirs(d, exist_ok=True); p = os.path.join(d, name + '.sqlite')
    for q in (p, p + '-wal', p + '-shm'):
        if os.path.exists(q): os.remove(q)
    S = H.Store(p)
    S.ingest(M['em'], M['o'], M['h'], M['l'], M['c'], M['vs'], 'synthetic', flag=M['flag'], sat=True)
    for src, A in (alt or {}).items(): S.ingest_alt(src, A['em'], A['o'], A['h'], A['l'], A['c'])
    if derive: S.derive(full=True)
    S.close(); return p


class counted:
    """with counted(H.Store, 'm1', 'last_min') as calls: every call of those methods of the class is recorded as (name, args) before it
    runs; shows which requests reach the snapshot's Store underneath lib's guard"""
    def __init__(self, cls, *names): self.cls = cls; self.names = names; self.calls = []
    def __enter__(self):
        self.old = {n: getattr(self.cls, n) for n in self.names}
        for n in self.names:
            def w(obj, *a, _n=n, _f=self.old[n], **k): self.calls.append((_n, a)); return _f(obj, *a, **k)
            setattr(self.cls, n, w)
        return self.calls
    def __exit__(self, *e):
        for n, f in self.old.items(): setattr(self.cls, n, f)
        return False


# ------------------------------------------------------------------ the one gate of the S3 checks (last fix round; findings A-3 and B-4 of the re-check)
# The owner's session, third sitting ('The S3 guard, for the last fix round', L2_OWNER_SESSION.md): 'A vault line opens S3 for the reads it
# was written for, and for nothing else ... One list of allowed batches serves every test file.' The first versions had the list in
# test_r1.py only: test_r4.py took any batch, so --s3-batch=L2 would have read S3 under the line of the repair-phase reads. Every test
# file with a registered S3 check now takes --s3-batch=<batch> through s3_batch_arg and runs the check through run_s3, and nothing else
# opens the real vault in the tests. Outside the acceptance run no batch is named and no S3 check runs.
S3_BATCHES = ('L2 acceptance', 'L2 acceptance retry', 'L2 close')      # D-V12-L2-1 item 2: the vault openings of L2's S3 checks; 'L2' (the repair-phase reads) is closed
# The S3 checks of L2 (D-V12-L2-1 items 1, 2 and 6; D-V12-L2-13; D-V12-L2-16), by test file. In the acceptance run: register the opening
# once (lib.register().vault_open('L2 acceptance')), run each of these files once with --s3-batch='L2 acceptance' (python3 -I
# tests_l2/<file>, or its main([...]) in one process), and when the last one has ended mark the line as used
# (lib.register().vault_close('L2 acceptance')). Each counts as one test in K, a pair in S3_SAME once: ten tests. The other test files
# have no S3 check; they accept --s3-batch and ignore it. The results that do not hold as written print RECORDED (Results.record):
# L2-4a-as-written, L2-5c-as-written, L2-13d-as-written (test_r2), L2-23b-as-written (test_r4), A4-fixedb-as-written (the same sub-check
# as L2-13d-as-written), A6-rerun-as-written, A6-entry-points-as-written and A9-as-written (test_k2). test_r3's S3-list checks this table.
S3_CHECKS = {'test_r1.py': ('L2-2b-D3counts', 'A10-S3'), 'test_r3.py': ('L2-7d-S3',), 'test_r4.py': ('L2-14c-S3',), 'test_k2.py': ('A1', 'A2', 'A2b', 'A3', 'A3b', 'A3c', 'A5', 'A10')}
S3_SAME = {'A10-S3': 'A10', 'L2-14c-S3': 'A2'}      # the same computation in two files: counted once in K

def s3_batch_arg(argv):
    """the batch named with --s3-batch=<batch> on a test file's command line, or None (quotes kept around the name by the shell are dropped)"""
    v = [a.split('=', 1)[1].strip().strip("'\"").strip() for a in argv if a.startswith('--s3-batch=')]
    return (v[-1] or None) if v else None

def s3_gate(batch):
    """None when L2's registered S3 checks may run under this batch now, else the reason: the name must be one of S3_BATCHES, the real
    register must hold its vault_open line, and the line must not be marked as used (lib.vault_used). Reads the register only."""
    if batch not in S3_BATCHES: return f"--s3-batch={batch!r} is not a vault opening under which L2's S3 checks run ({list(S3_BATCHES)}, D-V12-L2-1 item 2)"
    if not lib.vault_registered(batch): return f'the register holds no line {lib.vault_line(batch)!r}: the acceptance step registers it first (lib.register().vault_open)'
    why = lib.vault_used(batch)
    return None if why is None else f'the line {lib.vault_line(batch)!r} opens S3 no more: {why}'

def under_vault(batch, fn):
    """fn() with S3 reads open for the named batch (lib.s3_reads: lib.S3Refused, and nothing is read, unless out/trials.jsonl holds the
    line 'vault opened: research_V0.12 <batch>' and it is not marked as used); the vault is closed again when it ends, whatever fn does"""
    with lib.s3_reads(batch): ok, det = fn()
    closed = lib.s3_batch() is None
    return ok and closed, f'under the registered vault opening {lib.vault_line(batch)!r}: {det}; the vault is closed again {closed}'

def run_s3(R, cid, desc, fn, batch, why='', state='ready', absent='needs the real store through the V0.12 snapshot (L2-16 not built yet)'):
    """one registered S3 check (D-V12-L2-1 items 1, 2 and 4): without a batch it is not run (R.s3_only: DEFERRED, 'not run here (S3 check,
    acceptance run only)'); with a batch that s3_gate does not let through it FAILS and nothing is read; otherwise fn runs once with the
    vault open (under_vault). state: 'ready', 'absent' (its data or the snapshot are not on this machine: DEFERRED with `absent`) or the
    reason why it must not run (FAIL)."""
    if batch is None: return R.s3_only(cid, desc, why)
    no = None if batch in S3_BATCHES else s3_gate(batch)          # the name first; the line itself is lib.s3_reads' to refuse
    if no: return R.check(cid, False, desc, f'not run: {no}; nothing was read')
    if state == 'absent': return R.deferred(cid, desc, absent)
    if state != 'ready': return R.check(cid, False, desc, 'not run: ' + state)
    return R.run(cid, desc, lambda: under_vault(batch, fn))

class RefMismatch(RuntimeError):
    """a byte copy under cache/ref differs from its pinned SHA-256: it is not used and there is no fall-back"""

def stored_ref(name, sha):
    """the path of a reference file kept as a byte copy under research_V0.12/cache/ref after its check: FileNotFoundError when it is not on
    this machine (cache/ is not under version control; the caller prints DEFERRED), RefMismatch when its SHA-256 is not the pinned one or
    the hash file beside it does not hold it"""
    p = os.path.join(lib.REAL_CACHE, 'ref', name)
    if not os.path.isfile(p): raise FileNotFoundError(f'{os.path.relpath(p, R12)} is not on this machine')
    if lib.sha256_file(p) != sha or lib.read_hash_file(p + '.sha256').get(name) != sha: raise RefMismatch(f'{os.path.relpath(p, R12)} does not match its pinned SHA-256')
    return p


_REAL_FILES = {n: getattr(lib, n) for n in ('ROOT', 'FROZEN', 'DLCACHE')}; _REAL_DL = lib.dl      # as imported: lib's folders of real files and its real download function

def _no_download(url, *a, **k):
    raise S3Refused(f"a test's synthetic vault opening downloads nothing and reads no real cached download ({str(url)[:80]}): give lib a fake dl")

class temp_vault:
    """with temp_vault('<batch>') as REG: a throw-away register (lib.temp_register) that holds the batch's vault_open line, and S3 reads
    open under it for synthetic fixtures inside the block (lib.s3_open_synthetic). Nothing real can be read past 2025-12-08 inside it,
    whatever the test calls: lib's own rule keeps every loader of real data closed under a synthetic opening (lib.s3_allowed: only what
    lies under cache/tmp is a fixture; finding B-1 of the re-check, and test_r3's S3-synthetic calls lib without this helper). On top of
    it, so that a test which forgot its fixtures fails loudly instead of getting real rows from before S3: lib's folders of real files
    (lib.ROOT, lib.FROZEN, lib.DLCACHE) point at an empty fixture folder unless the test already pointed them at its own fixtures, and
    lib.dl raises unless the test gave a fake (lib.store() in a process that has not opened the store yet looks for it under the empty
    folder and finds none). The real register is never written."""
    def __init__(self, batch='test batch'): self.batch = batch
    def __enter__(self):
        self.tr = lib.temp_register(); REG = self.tr.__enter__(); REG.vault_open(self.batch)
        empty = os.path.join(TMPD, 'no_real_files'); shutil.rmtree(empty, ignore_errors=True); os.makedirs(empty); self.empty = empty
        self.saved = {'_STORE': lib._STORE}           # a store that lib.store() opens inside the block (under the empty folder: no file there) is not kept after it
        for n, real in _REAL_FILES.items():
            if getattr(lib, n) == real: self.saved[n] = real; setattr(lib, n, os.path.join(empty, n.lower()))
        if lib.dl is _REAL_DL: self.saved['dl'] = _REAL_DL; lib.dl = _no_download
        try: self.ctx = lib.s3_reads(self.batch, synthetic_reg=REG); self.ctx.__enter__()
        except BaseException:
            self._restore(); self.tr.__exit__(None, None, None); raise
        return REG
    def _restore(self):
        for n, v in self.saved.items(): setattr(lib, n, v)
        shutil.rmtree(self.empty, ignore_errors=True)
    def __exit__(self, *e):
        try: self.ctx.__exit__(*e)
        finally: self._restore()
        return self.tr.__exit__(*e)


# ------------------------------------------------------------------ read-only loading of single V0.11 functions (before/after, identity)
def v011_source(fname, func):
    """the source text of a top-level function of research_V0.11/<fname> (read-only)"""
    src = open(os.path.join(V011, fname), encoding='utf-8').read()
    for n in ast.parse(src).body:
        if isinstance(n, ast.FunctionDef) and n.name == func: return ast.get_source_segment(src, n)
    raise KeyError(f'{fname}::{func}')

def v011_func(fname, func, ns=None):
    """the V0.11 function compiled from its own source into the namespace ns (np and pd are added); nothing of V0.11 is imported"""
    g = dict(np=np, pd=pd); g.update(ns or {})
    exec(compile(v011_source(fname, func), f'research_V0.11/{fname}::{func}', 'exec'), g)
    return g[func]

def load_v011_module(fname, modname):
    """a whole V0.11 module loaded read-only under another name (for lib_stats' before values); never written to"""
    import importlib.util
    spec = importlib.util.spec_from_file_location(modname, os.path.join(V011, fname)); m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m); return m


class SnapshotMismatch(RuntimeError):
    """the app snapshot does not match out/app_snapshot.sha256: no check may use it"""

_SNAP_OK = {}

def snapshot_verified(refresh=False):
    """(ok, detail) of the A8 analogue's hash check on the snapshot in lib.SNAP: every file of the snapshot hashes to its line in
    out/app_snapshot.sha256 and none is missing or extra (what lib.check_snapshot asserts for a batch script). Remembered per snapshot
    folder for the process (refresh=True recomputes)."""
    key = os.path.abspath(lib.SNAP)
    if refresh or key not in _SNAP_OK:
        # by file name inside the snapshot folder (the hash list names the files as cache/app_snapshot/<name>), so that a test can
        # point lib.SNAP at a changed copy and see the check refuse it
        want = {os.path.basename(k): v for k, v in lib.read_hash_file(lib.SNAP_HASHES).items()} if os.path.isfile(lib.SNAP_HASHES) else {}
        have = {os.path.basename(k): v for k, v in lib.snapshot_files(lib.SNAP).items()} if os.path.isdir(lib.SNAP) else {}
        bad = sorted(p for p in set(want) | set(have) if want.get(p) != have.get(p))
        _SNAP_OK[key] = (bool(want) and not bad, f'{len(have)} files of the snapshot against the {len(want)} lines of out/app_snapshot.sha256: missing, extra or changed {bad[:6]}')
    return _SNAP_OK[key]

# ------------------------------------------------------------------ what a clean checkout does not have (last fix round, finding B-11 of the re-check)
# data/ (the bot's minute store) and the cache folders are not in the repository. On a machine without them a check that needs them is
# DEFERRED with the reason; it is no failure of the code, and never a PASS. The acceptance run needs them all.
def store_here():
    """(the bot's minute store is on this machine, the reason when not)"""
    p = os.path.join(ROOT, 'data', 'hist', 'btc.sqlite'); ok = os.path.isfile(p)
    return ok, '' if ok else 'data/hist/btc.sqlite is not on this machine (data/ is not in the repository)'

def engine_here():
    """(every engine-input cache file is on this machine, in research_V0.12/cache or in research_V0.11/cache, the reason when not)"""
    import lib_engine as LE
    miss = [f for f in LE.ENGINE_INPUT_SHA if not any(os.path.isfile(os.path.join(d, f)) for d in (lib.REAL_CACHE, LE.V011_CACHE))]
    return not miss, '' if not miss else f'the engine-input cache is not on this machine ({miss}: the cache folders are not in the repository)'

def snapshot_ready(kind='store', verify=True):
    """True once L2-16 has built research_V0.12/cache/app_snapshot with the modules a check needs: 'store' (histstore and tf28, for
    the real minute store) or 'venue' (also replayvenue and livebot, for A10 and A10b); False while they are not there (the check is
    then DEFERRED). L2 completion round of R1 (the R1 verifier's finding 10: the real-store checks call lib.store() directly, and this
    function looked only at whether the files exist): when the files are there, the snapshot must also match its hashes
    (snapshot_verified, the A8 analogue's hash check) before any check uses a module of it; if it does not, SnapshotMismatch is
    raised, so a check on a changed snapshot fails loudly: it is never deferred and never passes."""
    need = ('histstore.py', 'tf28.py') + (('replayvenue.py', 'livebot.py') if kind == 'venue' else ())
    if not all(os.path.isfile(os.path.join(lib.SNAP, f)) for f in need): return False
    if verify:
        ok, det = snapshot_verified()
        if not ok: raise SnapshotMismatch(f'the app snapshot differs from out/app_snapshot.sha256 ({det}): no check may use it')
    return True
