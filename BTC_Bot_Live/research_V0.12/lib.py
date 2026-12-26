"""research_V0.12 shared library (batch L2 of PREREG-2, section 3). It starts as a byte copy of research_V0.11/lib.py (hash in
out/lib_provenance.csv); every change carries a comment naming the V0.11 deviation that found it. V0.11's description follows.

research_V0.11 shared library (batch L of PREREG.md, section 3). Core, loaders, daily frames, crash registry, synthetic series and the
synthetic replay book live here; the engine is in lib_engine.py and the statistics in lib_stats.py (PREREG allows the split). The power
table of L.11 is lib_power.py. `lib.<name>` forwards to those modules for names it does not define itself.

Rules this file enforces (PREREG 2.1, 2.3, 2.9, 2.13):
  * the store is opened read-only (sqlite uri mode=ro through histstore.Store(..., ro=True)); frozen/ is only read; app/ is never
    imported: every bot module comes from the batch-L snapshot in cache/app_snapshot (A8);
  * every backtest and forecast-evaluation entry point needs a registered trial key (Register.require, A6): the engine and sleeve
    backtests of lib_engine, har_benchmark() and scored() here, and the fits, tests and comparisons of lib_stats (lib_stats.GUARDED_NAMES);
    lib.GUARDED lists them all, and check_snapshot() refuses a batch script that calls their unguarded _<name> versions (audit_raw_calls);
  * every walk-forward fit uses closed_pairs() (label closure, 2.3 rule 2; A7) and every scorer checks origins <= window_end - H (rule 1);
  * downloads only from the allowed public hosts, logged in out/downloads.jsonl (URL, UTC time, bytes, SHA-256);
  * V0.12 (owner-session decision D-V12-L2-1): no loader of real data reads S3 (rows dated 2025-12-09 or later) unless the batch's
    vault_open line is in the register and the batch has opened the vault (s3_open); without it a window into S3, or without an end,
    is refused, and whole-series loaders end on 2025-12-08 ('the S3 guard' below; tests_l2/s3_registry.py classifies every loader). A
    vault line opens S3 for the reads it was written for only: a line that is closed or marked as used opens nothing.
No git, no network except dl(); nothing here places an order.

V0.12 (PREREG-2 section 3, systemic fixes, carry.md 2.4): every conversion of a time index or time stamp to integers goes through the
one time-unit helper below (epoch_s and the helpers built on it); tests_l2/ holds a lint that fails on any other raw conversion in lib.
Downloads and temporary files live under research_V0.12/cache/ (V0.11 deviation D-L1 kept them in a session scratch folder)."""
import os, sys, json, hashlib, time, importlib, importlib.util, io, zipfile, urllib.request, urllib.parse, datetime as _dt
sys.dont_write_bytecode = True                     # never write __pycache__ into frozen/ (read-only by rule)
import numpy as np, pandas as pd

# ------------------------------------------------------------------ 1. paths, windows, seeds (PREREG 2.1, 2.3, 2.8)
ROOT = '/home/user/0.01/BTC_Bot_Live'
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
CACHE = os.path.join(HERE, 'cache')
SNAP = os.path.join(CACHE, 'app_snapshot')
SNAP_TESTS = os.path.join(CACHE, 'tests_snapshot')       # V0.11's tests snapshot: not kept in V0.12 (L2-16), named for reference only
FROZEN = os.path.join(ROOT, 'frozen')
# V0.12 fix (V0.11 deviation D-L1: downloads were cached in a session scratch folder, which a cleanup can delete; PREREG-2 2.1 and
# section 3 "downloads cached under research_V0.12/cache/"): downloads under cache/dl, temporary files under cache/tmp, never /tmp.
TMP = os.path.join(CACHE, 'tmp')
DLCACHE = os.path.join(CACHE, 'dl')                # downloads (untrusted public data: parsed, never executed)
V011_DLCACHE = '/tmp/claude-0/s/396923183262/scratchpad/r2data'   # V0.11's download cache (D-L1); read-only, for identity checks only
NOTES = '/home/user/0.01/research_notes/למידת תחום הביטקוין והקריפטו'
for _d in (OUT, CACHE, DLCACHE, TMP): os.makedirs(_d, exist_ok=True)

# ------------------------------------------------------------------ the one time-unit helper (PREREG-2 section 3, systemic fixes)
# V0.12 fix (V0.11 deviations D-B1-16, D-B10-3, D-D3-9, D-D9-10, D-D10-12; carry.md 2.4): V0.11 converted time indexes to integers by
# reading the raw integer view and dividing by a nanosecond constant. Under pandas 3 the data's index is datetime64[s, UTC], so those
# conversions were wrong by a factor of a billion. Every conversion now goes through epoch_s, the one helper PREREG-2 section 3 names;
# the helpers built on it (epoch_ms for millisecond API stamps, epoch_min, epoch_day) never read the raw integer view (L2 fix round of
# R1: epoch_ms read it too and was exempt from the lint as a second helper; it is now epoch_s plus a Timedelta remainder). tests_l2's
# lint fails on any other raw conversion in lib*.py.
def _as_dtindex(x):
    """(DatetimeIndex, was_scalar) for a DatetimeIndex, a datetime Series, an array of datetime64, a Timestamp or anything T() reads;
    tz-naive values are taken as UTC (the convention of every loader here)"""
    if isinstance(x, pd.DatetimeIndex): return x, False
    if isinstance(x, pd.Series): return pd.DatetimeIndex(x), False
    if isinstance(x, np.ndarray) and np.issubdtype(x.dtype, np.datetime64): return pd.DatetimeIndex(x), False
    if isinstance(x, (list, tuple)): return pd.DatetimeIndex([T(v) for v in x]), False
    return pd.DatetimeIndex([T(x)]), True

# Missing stamps (L2 completion round of R1, the R1 verifier's finding 12; part of the same systemic time-unit fix, V0.11 deviations
# D-B1-16, D-B10-3, D-D3-9, D-D9-10, D-D10-12): a missing time stamp (NaT) has no epoch value. The raw integer view gives it the
# smallest 64-bit integer, which the first V0.12 version returned from epoch_s and epoch_ms and floor-divided in epoch_min and
# epoch_day into large negative minute and day numbers that mean nothing (and lib._day(NaT), so a loader's window start, became a day
# number before every stored day). An integer array cannot hold a missing value, so epoch_s now raises ValueError on any NaT, and
# with it every helper built on it (epoch_ms, epoch_min, epoch_day, _day). A caller with stamps that may be missing masks them first
# (as r3_record does for the open lots' day1). V0.11's raw conversions returned the same meaningless integers without an error.
def epoch_s(idx):
    """integer epoch seconds (UTC) of a time index or time stamp, whatever its resolution (s, ms, us, ns) or time zone; a sub-second
    part is floored. epoch_s(idx) = idx.as_unit('s').asi8 (PREREG-2 section 3); a scalar input gives an int. A missing stamp (NaT)
    raises ValueError (see the comment above)."""
    i, sc = _as_dtindex(idx)
    if i.hasnans: raise ValueError(f'a missing time stamp (NaT) has no epoch value: {int(np.sum(np.asarray(i.isna())))} of {len(i)} stamps are missing; mask them before the conversion')
    v = i.as_unit('s').asi8.astype(np.int64)
    return int(v[0]) if sc else v

def epoch_ms(idx):
    """integer epoch milliseconds (UTC), for the public APIs that take or return millisecond stamps; floored like epoch_s. Built on
    epoch_s: the whole seconds from epoch_s plus the sub-second part (the stamp minus its floor to the second, a Timedelta) in whole
    milliseconds, so it reads no raw integer view (L2 fix round of R1, PREREG-2 section 3: one time-unit helper; the systemic fix of
    V0.11 deviations D-B1-16, D-B10-3, D-D3-9, D-D9-10, D-D10-12). A missing stamp (NaT) raises ValueError, through epoch_s."""
    i, sc = _as_dtindex(idx); s = np.asarray(epoch_s(i), np.int64)        # raises on NaT, so the remainder below has no missing value
    u = i.tz_convert('UTC') if i.tz is not None else i            # floor in UTC (no daylight-saving ambiguity)
    v = s * 1000 + np.asarray((u - u.floor('s')) // pd.Timedelta(milliseconds=1), np.int64)
    return int(v[0]) if sc else v

def epoch_min(idx):
    """integer epoch minutes (UTC), floored: the store's minute numbering (em); a missing stamp (NaT) raises ValueError (epoch_s)"""
    v = epoch_s(idx); return v // 60

def epoch_day(idx):
    """integer epoch days (UTC), floored: the store's day numbering; a missing stamp (NaT) raises ValueError (epoch_s)"""
    v = epoch_s(idx); return v // 86400

def T(x):
    """a UTC Timestamp. V0.12 fix (V0.11 deviations D-D2-10 and D-D10-15): V0.11's pd.Timestamp(x, tz='UTC') raised on tz-aware input;
    now a tz-naive value is localized to UTC and a tz-aware one converted to UTC, so both give the same instant"""
    t = pd.Timestamp(x)
    return t.tz_localize('UTC') if t.tzinfo is None else t.tz_convert('UTC')

# the windows of 2.3 (inclusive dates)
S0 = (T('2011-08-18'), T('2013-12-31'))
S1 = (T('2014-01-01'), T('2021-12-31'))
S2 = (T('2022-01-01'), T('2025-12-08'))
S3 = (T('2025-12-09'), T('2026-12-08'))
S3Q = (T('2025-12-09'), T('2026-12-09'))           # quote data
FV0 = T('2026-12-13')
LAST_FULL = T('2026-12-08')                        # last complete UTC day of the minute store used for outcomes
WINDOWS = {
    'standard': dict(S0=S0, S1=S1, S2=S2, S3=S3),
    'binance_minutes': dict(S1=(T('2017-08-17'), T('2021-12-31')), S2=S2, S3=S3),
    'binance_deriv': dict(S1=(T('2020-09-01'), T('2023-06-30')), S2=(T('2023-07-01'), T('2025-12-08')), S3=S3),
    'short_leg': dict(S1=(T('2020-01-01'), T('2021-12-31')), S2=S2, stress=(T('2018-01-01'), T('2019-12-31')), S3=S3),
    'dvol': dict(S1=(T('2021-03-24'), T('2023-12-31')), S2=(T('2024-01-01'), T('2025-12-08')), S3=S3),
    'bvol': dict(S1=(T('2023-06-20'), T('2024-09-30')), S2=(T('2024-10-01'), T('2025-12-08')), S3=S3),
    'coinmetrics': dict(S1=S1, S2=S2, S3=(T('2025-12-09'), T('2026-05-23'))),
    'cex': dict(fit=(T('2024-09-30'), T('2025-06-30')), held=(T('2025-07-01'), T('2025-12-08')), S3=S3Q, slice=(T('2026-11-21'), T('2026-12-09'))),
    'fvol': dict(S1=(T('2018-01-01'), T('2021-12-31')), S2=S2, S3=S3),
}
SEED0 = 20261216
def seed_of(entry_number): return SEED0 + int(entry_number)

# ------------------------------------------------------------------ the S3 guard (PREREG-2 2.3, 2.9; owner-session decision D-V12-L2-1)
# V0.12 (L2 fix round of R3; owner-session decision D-V12-L2-1 items 3 and 4, L2_OWNER_SESSION.md; the R3 verifier's finding that
# lib.frame28 and lib.phase_grid read the whole store, S3 included, when called without a window. V0.11's lib had no guard at all: its
# loaders returned every stored row and each batch counted its S3 reads by hand, R 1.6's 29 vault openings; L2's own repair phase read
# S3 three ways before a vault_open line existed, D-V12-L2-1's table): no lib loader of real data reads S3 silently. S3 starts on
# 2025-12-09 (2.3). A process is in one of two states:
#   closed (the default): a loader refuses, or cuts away, every row dated 2025-12-09 or later BEFORE it queries or computes. A window
#     request [day0, day1) on the minute store needs an end at or before 2025-12-09 and raises S3Refused otherwise, also when it names
#     no end. A whole-series loader (daily closes, RV, Coin Metrics, the risk-free rate, funding, premium, metrics, the download
#     loaders, the engine inputs of lib_engine) returns its series cut at 2025-12-08 and raises S3Refused on an explicit end inside S3;
#   open for a named batch (s3_open(batch), or `with s3_reads(batch):`): possible only when the register holds that batch's line
#     'vault opened: research_V0.12 <batch>' (2.9; Register.vault_open writes it), so every S3 read is a counted vault opening. The
#     register must be the real one: under a throw-away register (temp_register: dry runs, tests) s3_open is refused. Tests and dry
#     runs open S3 on synthetic data with s3_open_synthetic and a register they name.
# A synthetic opening reaches synthetic data only (last fix round, 2026-12-23: the re-check's serious finding B-1 and the owner's
# session's third sitting, 'The S3 guard', L2_OWNER_SESSION.md). The first version asked only at the real minute store and the real
# engine-input cache whether the opening was a real one; every loader of files (Coin Metrics, the risk-free rate, funding, premium,
# metrics, the cached downloads) asked only whether some vault was open, so a line in a throw-away register was enough to read S3 rows
# from the real files. Now each reader names the file or folder its rows come from and s3_allowed(src) decides: a closed process, no; a
# batch with its line in the real register, yes; a synthetic opening, only when src is a fixture, i.e. lies under research_V0.12/cache/tmp
# with symbolic links followed (S3_FIXTURE_DIR; the rule that keeps every temporary file there). Everything else counts as real.
# A vault line opens S3 for the reads it was written for, and for nothing else (findings A-3 and B-4; the same paragraph of the third
# sitting): 'L2' (the repair-phase reads of 2026-12-22) is closed (S3_SPENT), a batch whose run has ended is marked as used
# (Register.vault_close: a second line under the same key, so no count changes), and s3_open refuses both. A later round that reads S3
# again opens its own line. V0.11's lib had no such rule: each V0.11 batch counted its openings by hand (R 1.6).
# Two clocks. Minute and quote rows are dated by their UTC minute stamp: the first S3 minute is 2025-12-09 00:00. Rows on the engine's
# daily clock (P 2.2: 5-minute bars right-closed and right-labelled) belong to the engine day they close: the minute and the bar stamped
# 2025-12-09 00:00 close engine day 2025-12-08, S2's last day, and are part of it (daily_close('engine'), lib_engine.cut_inputs);
# nothing later is read. Synthetic stores (the tests' FakeStore) hold no real data and are not guarded by the store guard.
S3_DAY = int(epoch_day(S3[0]))                     # 2025-12-09 as a store day number: the first S3 day
V011_DL_END = '2025-12-31'                         # V0.11's default end of its download loaders (23 days into S3): the default only with an open vault
_S3 = dict(batch=None, synthetic=False)            # the batch whose registered vault opening allows S3 reads in this process (None: closed)
REAL_CACHE = CACHE                                 # as imported: the real cache folder, also while a test points CACHE at fixtures
S3_FIXTURE_DIR = os.path.realpath(TMP)             # as imported: the one place of synthetic data (fixture files, synthetic stores, fake downloads)
S3_SPENT = {'L2': "it was written for the repair-phase reads of 2026-12-22 (D-V12-L2-1's table) and is closed (L2_OWNER_SESSION.md, third sitting)"}

class S3Refused(RuntimeError):
    """a request that would read S3 (a row dated 2025-12-09 or later) without an open vault: raised before anything is queried"""

def vault_line(batch):
    """the name of a batch's vault_open line in the register (PREREG-2 2.9)"""
    return f'vault opened: research_V0.12 {batch}'

def vault_registered(batch, reg=None):
    """True when the register (default: the V0.12 register) holds the batch's vault_open line: kind vault_open, family vault_2025,
    name 'vault opened: research_V0.12 <batch>', status ran (2.9)"""
    R = reg or register(); name = vault_line(batch)
    return any(r.get('kind') == 'vault_open' and r.get('family') == 'vault_2025' and r.get('name') == name and r.get('status') == 'ran' for r in R.T.rows())

def s3_batch(real=False):
    """the batch whose vault opening allows S3 reads in this process, or None (closed). real=True: None also under a synthetic opening
    (s3_open_synthetic): the question of a reader whose rows are always real (the engine inputs, pinned by their hashes)."""
    return None if (real and _S3['synthetic']) else _S3['batch']

def is_fixture(path):
    """True when a file or folder lies under research_V0.12/cache/tmp (S3_FIXTURE_DIR; symbolic links followed), the one place of
    synthetic data; everything else is taken as real data by the S3 guard"""
    p = os.path.realpath(path); return p == S3_FIXTURE_DIR or p.startswith(S3_FIXTURE_DIR + os.sep)

def s3_allowed(*src):
    """may rows dated 2025-12-09 or later be used that come from src (files or folders)? Closed: no. Under a batch whose line is in the
    real register (s3_open): yes. Under a synthetic opening (s3_open_synthetic): only when every src is a fixture (is_fixture). Without
    src the three folders lib reads files from are asked (ROOT, FROZEN, DLCACHE): one of them left at real data closes them all."""
    if _S3['batch'] is None: return False
    return not _S3['synthetic'] or all(is_fixture(p) for p in (src or (ROOT, FROZEN, DLCACHE)))

def vault_used(batch, reg=None):
    """why a batch's vault line opens nothing any more, or None: the line is closed by a decision (S3_SPENT) or marked as used in the
    register (default: the V0.12 register) by Register.vault_close: a line of the same kind, family and name with the status archived"""
    if batch in S3_SPENT: return S3_SPENT[batch]
    R = reg or register(); name = vault_line(batch)
    if any(r.get('kind') == 'vault_open' and r.get('family') == 'vault_2025' and r.get('name') == name and r.get('status') == 'archived' for r in R.T.rows()):
        return 'its run has ended: the register marks it as used (Register.vault_close)'
    return None

def _refuse_used(batch, reg):
    why = vault_used(batch, reg)
    if why: raise S3Refused(f"the vault line {vault_line(batch)!r} opens S3 no more: {why}. A later round that reads S3 opens its own line (L2_OWNER_SESSION.md, third sitting)")

def s3_open(batch):
    """allow S3 reads in this process under a named batch: refused (S3Refused) unless the real register (out/trials.jsonl) holds that
    batch's vault_open line, and refused when that line is closed or marked as used (vault_used). A batch registers it first:
    lib.register().vault_open('<batch>'), then lib.s3_open('<batch>') (D-V12-L2-1 item 4); when its S3 reads have ended,
    lib.register().vault_close('<batch>'). Under a throw-away register (temp_register) it is refused: a vault opening counts only in
    the real register."""
    R = register()
    if os.path.abspath(R.T.path) != os.path.abspath(REGISTER):
        raise S3Refused("the register in use is a throw-away register (lib.temp_register): a vault opening counts only in out/trials.jsonl; a dry run reads no S3 "
                        "(tests on synthetic fixtures use lib.s3_open_synthetic)")
    if not batch or not vault_registered(batch, R):
        raise S3Refused(f"no line {vault_line(batch)!r} in the register: a batch that reads S3 registers its vault opening first (PREREG-2 2.9, D-V12-L2-1)")
    _refuse_used(batch, R)
    _S3.update(batch=str(batch), synthetic=False); return vault_line(batch)

def s3_open_synthetic(batch, reg):
    """tests and dry runs only: open S3 for synthetic data (a synthetic store file, fixture files, fake downloads, all under cache/tmp)
    under a batch whose vault_open line is in the register `reg` (a throw-away one), by the same rules as s3_open. No loader of real
    data accepts this opening (s3_allowed): the real minute store, the engine inputs, the frozen files, the data folder, the real
    download cache and the benchmark cache stay closed, whatever the caller does."""
    if not batch or not vault_registered(batch, reg): raise S3Refused(f"no line {vault_line(batch)!r} in the register given")
    _refuse_used(batch, reg)
    _S3.update(batch=str(batch), synthetic=True); return vault_line(batch)

def s3_close():
    """back to the closed state: no S3 row is read"""
    _S3.update(batch=None, synthetic=False)

class s3_reads:
    """with lib.s3_reads('<batch>'): S3 reads are allowed inside the block (s3_open's rule); the state before it is restored after.
    Tests on synthetic fixtures pass synthetic_reg, the throw-away register that holds the line (s3_open_synthetic)."""
    def __init__(self, batch, synthetic_reg=None): self.batch = batch; self.reg = synthetic_reg
    def __enter__(self):
        self.old = dict(_S3)
        if self.reg is None: s3_open(self.batch)
        else: s3_open_synthetic(self.batch, self.reg)
        return self
    def __exit__(self, *exc): _S3.update(self.old); return False

def s3_days(what, day0=None, day1=None, src=()):
    """the guard of a window request [day0, day1) on real data (day numbers, dates or time stamps of any resolution; day1 exclusive):
    returns the two store day numbers (None where not given). Unless s3_allowed(*src) (src: the files or folders the rows come from) a
    request with no end, or with an end after 2025-12-09 (it would return a row of S3), raises S3Refused before anything is queried."""
    a, b = _day(day0), _day(day1)
    if not s3_allowed(*src) and (b is None or b > S3_DAY):
        raise S3Refused(f"{what}: days [{a}, {b}) " + ('have no end' if b is None else 'reach S3') + f" (S3 starts at day {S3_DAY}, 2025-12-09): end the window "
                        "at or before 2025-12-09, or register the batch's vault opening and call lib.s3_open('<batch>') (PREREG-2 2.9, D-V12-L2-1)")
    return a, b

def s3_end(end=None, what='data', exclusive=False, src=()):
    """the end of what a whole-series loader may return, as a UTC Timestamp. Inclusive (default): `end` when given, else 2025-12-08, the
    last day before S3 (LAST_FULL with an open vault, V0.11's default). exclusive=True, for loaders whose end is an exclusive time
    stamp: `end` when given, else 2025-12-09 00:00 (the day after LAST_FULL with an open vault). Unless s3_allowed(*src) (src: the files
    or folders the rows come from) an explicit end inside S3 raises S3Refused (inclusive: a stamp at or after 2025-12-09 00:00;
    exclusive: a stamp after it)."""
    op = s3_allowed(*src)
    if end is None:
        if exclusive: return (LAST_FULL + pd.Timedelta(days=1)) if op else S3[0]
        return LAST_FULL if op else S2[1]
    e = T(end)
    if not op and (e > S3[0] if exclusive else e >= S3[0]):
        raise S3Refused(f"{what}: the end {e} lies in S3 (from 2025-12-09): register the batch's vault opening and call lib.s3_open('<batch>') (PREREG-2 2.9, D-V12-L2-1)")
    return e

def s3_cut(x, what='data', engine_bars=False, src=()):
    """a time-indexed frame or series cut before S3 before anything is computed from it (returned unchanged when s3_allowed(*src); src:
    the files or folders the rows come from): the rows stamped before 2025-12-09 00:00 UTC; with engine_bars=True also the row stamped
    2025-12-09 00:00 itself (a minute or 5-minute bar on the engine's clock: it closes engine day 2025-12-08). A tz-naive index is
    taken as UTC, as everywhere in lib."""
    if s3_allowed(*src) or not len(x): return x
    i = pd.DatetimeIndex(x.index); lim = S3[0] if i.tz is not None else S3[0].tz_localize(None)
    return x[np.asarray(i <= lim if engine_bars else i < lim)]

# ------------------------------------------------------------------ the V0.12 snapshot of app/ (L2-16; PREREG-2 section 3; carry.md 2.1, 2.3)
# V0.12 fix (L2-16; carry.md 2.1: app/trials.py changed after V0.11's snapshot, SHA-256 prefix 617a975b -> 972b8532, and V0.12 entries
# import modules V0.11 never snapshotted): V0.11 hashed a fixed list of 14 modules plus tests/test_v81_harvest.py. V0.12's snapshot holds
# every app module that a V0.12 entry imports, found by an import-graph walk (import_graph) from the entries' imports (SNAP_ROOTS) over
# the committed V0.11 stage-1 app tree that the owner's session exported with git archive (cache/app_src_fac90a9, SOURCE.txt; research
# code never reads app/ itself, which another job is editing). l2_snapshot.py builds it once: the modules are byte copies of the
# source tree, cache/app_snapshot/PROVENANCE.json records the source commit, the roots, the walk and every edge, and
# out/app_snapshot.sha256 holds the hash of every file of the snapshot. The tests snapshot of V0.11 (test_v81_harvest.py) is not kept:
# it is not an app module, and no V0.12 lib function imports it (lib_engine.harvest_engine's port cites it as provenance only).
SNAP_SRC = os.path.join(CACHE, 'app_src_fac90a9')  # git archive fac90a9 BTC_Bot_Live/app, by the owner's session (SOURCE.txt)
SNAP_COMMIT = 'fac90a9837f3150b071358ae8dbf613756a8b36f'
SNAP_PROV = os.path.join(SNAP, 'PROVENANCE.json')
SNAP_HASHES = os.path.join(OUT, 'app_snapshot.sha256')
# the snapshot's modules (the walk's closure, from PROVENANCE.json once l2_snapshot.py has built it); kept under V0.11's name because
# V0.11's acceptance check A8 (rerun under the repaired library, PREREG-2 section 3 'Regression') reads lib.SNAP_MODULES
SNAP_MODULES = tuple(json.load(open(SNAP_PROV, encoding='utf-8'))['modules']) if os.path.exists(SNAP_PROV) else ()
# the roots of the walk: every bot module a V0.12 entry imports, with the entry or lib function that imports it (the list is printed by
# l2_snapshot.py and kept in PROVENANCE.json). (a) the modules PREREG-2 L2-16 names; (b) the bot modules the V0.12 lib imports itself
# (snap('...') in lib.py, lib_stats.py; snapshot_roots() also scans every research_V0.12 script for snap('...') literals); (c) the modules
# other PREREG-2 entries name as code they use.
SNAP_ROOTS = {
    'minmove': 'PREREG-2 L2-16 (MV0, MV1: minmove.DECISIONS, thresholds, loosens)',
    'hvgate': 'PREREG-2 L2-16 (section 7 element 3, L2-23: hvgate.step, size_for)',
    'harvest': 'PREREG-2 L2-16 (section 7: harvest.Ladder, EPS, n_allowed)',
    'registry': 'PREREG-2 L2-16 (L2-22: registry.r3_remark, recheck; 2.9: registry.TESTS, AUTO for the earlier-trial inventory, K13)',
    'learn28': 'PREREG-2 L2-16 (DX-LD: the learn28 labels)',
    'seqtest': 'PREREG-2 L2-16 (L2.N, L2.F, FW: the sequential tests)',
    'candlex': 'PREREG-2 L2-16 (CMD: candlex.decompose)',
    'costs': 'PREREG-2 L2-16 (the cost model of 2.6)',
    'measure': 'PREREG-2 L2-16 (DX-LD: measure.t_required)',
    'rangemodel': 'PREREG-2 L2-16 (TFB: the R53 band)',
    'livebot': 'PREREG-2 L2-16 (MV0: livebot._swing_levels; 2.12: hv_release_cash; A10, A10b: livebot.Limits)',
    'tf28': 'PREREG-2 L2-16 (2.7, L2-20: tf28.resample, merge, group, n_eff, sample_verdict, nests)',
    'histstore': 'PREREG-2 L2-16 (2.1: the read-only minute store; TF0.4: histstore.basis)',
    'trials': 'PREREG-2 L2-16 (2.9, L2-17, L2-18: the register, begin_run, count, dsr)',
    'magnitude': 'lib.rv1_daily and lib.har_benchmark (snap(magnitude); the HAR benchmark of 2.5, TFR)',
    'replayvenue': 'A10, A10b (L2-3, L2-19; the replay venue of P0-F1)',
    'execlearn': 'DX-EL (execlearn.events_from_v7)',
}
# cited by an entry but not imported by any (so not a root): engine.py's harvest_params gives the values cash 500 and cap 0.1 of section
# 7 element 10; the harvest arms call the frozen harvest_walk directly, as V0.11's b4_core.py did; importing app/engine.py would pull 147
# bot modules (the web engine), which no entry needs.
SNAP_NOT_ROOTS = {'engine': "cited for harvest_params' values (section 7 element 10: cash 500, cap 0.1); the frozen harvest_walk is called "
                            "directly, as V0.11's b4_core.py did; no V0.12 entry imports app/engine.py"}
# V0.12 (L2-16, L2 fix round of R3; the R3 verifier's finding, no V0.11 deviation: V0.11's snapshot held no module that reads a file
# from its own folder): an import-graph walk finds modules, not the data files a module reads from its own folder. livebot.LiveBot.
# __init__ loads guard_curve.json from the folder of livebot.py through load_curve, which returns None on any error, so a LiveBot built
# from a snapshot without that file runs without its expectation-floor guard and raises nothing (P0-F1 replays the shipped bot from the
# snapshot). The snapshot therefore also holds, as byte copies of the same source tree, hashed and listed in PROVENANCE.json, every
# committed data file that one of its modules reads from its own folder (SNAP_DATA); module_file_reads finds those reads, and
# snapshot_check fails on one that is neither copied nor listed in SNAP_DATA_NOT_COPIED with its reason.
SNAP_DATA = {'guard_curve.json': "livebot.LiveBot.__init__ (load_curve): the expectation-floor curves of the shipped bot's guard; without the file "
                                 "load_curve returns None and the guard is silently off"}
SNAP_DATA_NOT_COPIED = {
    'engine.py': "policy.engine_switches() parses the engine's source for the rules page's table of engine switches; app/engine.py is not a snapshot "
                 "module (SNAP_NOT_ROOTS) and a .py file in the snapshot folder would be importable, so it is not copied: engine_switches() returns {} "
                 "in research unless the caller gives the switches with policy.set_engine_switches(...)"}

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def sha256_bytes(b): return hashlib.sha256(b).hexdigest()

def _module_imports(path, modules):
    """every import in a Python file, at any depth (module level, inside functions, classes, try/except and if blocks), as
    (target, line, scope, how): target a module of `modules` (app edges) or any other top-level name (external); scope 'module' or
    'nested'; how 'import', 'from' or 'dynamic' (importlib.import_module / __import__ with a literal name). A dynamic import with a
    computed name cannot be followed by a static walk: it is returned as ('?', line, scope, 'dynamic: <source>')."""
    import ast
    src = open(path, encoding='utf-8').read(); tree = ast.parse(src, filename=path); out = []
    def walk(node, nested):
        for ch in ast.iter_child_nodes(node):
            inner = nested or isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef))
            sc = 'nested' if inner else 'module'
            if isinstance(ch, ast.Import):
                for a in ch.names: out.append((a.name.split('.')[0], ch.lineno, sc, 'import'))
            elif isinstance(ch, ast.ImportFrom):
                if ch.level and not ch.module: out.extend((a.name, ch.lineno, sc, 'from') for a in ch.names)
                elif ch.module: out.append((ch.module.split('.')[0], ch.lineno, sc, 'from'))
            elif isinstance(ch, ast.Call):
                f = ch.func; fn = f.attr if isinstance(f, ast.Attribute) else getattr(f, 'id', None)
                if fn in ('import_module', '__import__'):
                    a0 = ch.args[0] if ch.args else None
                    if isinstance(a0, ast.Constant) and isinstance(a0.value, str): out.append((a0.value.split('.')[0], ch.lineno, sc, 'dynamic'))
                    else: out.append(('?', ch.lineno, sc, 'dynamic: ' + (ast.get_source_segment(src, ch) or '')[:120]))
            walk(ch, inner)
    walk(tree, False)
    return out

def import_graph(src_dir, roots):
    """the import-graph walk of L2-16: from `roots` (module names) over the Python modules of src_dir (a flat app tree), following every
    import at any depth (_module_imports) whose target is a module of the tree. Returns dict(modules: the closure (sorted), edges:
    {module: [[target, line, scope, how]]} for app targets, external: {module: sorted non-app top-level imports}, dynamic: computed
    dynamic imports [[module, line, scope, source]], missing_roots: roots that are not modules of the tree)."""
    mods = {f[:-3] for f in os.listdir(src_dir) if f.endswith('.py')}
    seen, todo, edges, ext, dyn = set(), sorted(set(roots) & mods), {}, {}, []
    while todo:
        m = todo.pop()
        if m in seen: continue
        seen.add(m); edges[m] = []; ext[m] = set()
        for tgt, line, sc, how in _module_imports(os.path.join(src_dir, m + '.py'), mods):
            if tgt == '?': dyn.append([m, line, sc, how]); continue
            if tgt in mods:
                edges[m].append([tgt, line, sc, how])
                if tgt not in seen: todo.append(tgt)
            else: ext[m].add(tgt)
    return dict(modules=sorted(seen), edges={k: sorted(v) for k, v in sorted(edges.items())}, external={k: sorted(v) for k, v in sorted(ext.items())},
                dynamic=sorted(dyn), missing_roots=sorted(set(roots) - mods))

def module_file_reads(path):
    """the file paths a module builds from its own location: [[line, depth, file, source]] of every os.path.join(...) call whose first
    argument is built from __file__ (directly, or through a module-level name bound to such an expression, e.g. HERE =
    os.path.dirname(os.path.abspath(__file__))). depth: how many dirname() calls lie on the way: 1 = the module's own folder (a data
    file that travels with the module: a snapshot needs it), 2 = its parent (the bot home: config, state, research folders; research
    passes those paths explicitly and never copies them). file: the joined string literals ('guard_curve.json'), or None when the
    call adds a computed name. A bare sys.path.insert(0, os.path.dirname(...)) joins nothing and is not a read."""
    import ast
    src = open(path, encoding='utf-8').read(); tree = ast.parse(src, filename=path)
    def depth_of(node, names):
        """the dirname depth of an expression built from __file__ or from a name in `names` (None: not built from the module's location)"""
        base = None; extra = 0
        for n in ast.walk(node):
            if isinstance(n, ast.Name) and n.id == '__file__': base = max(base or 0, 0)
            elif isinstance(n, ast.Name) and n.id in names: base = max(base or 0, names[n.id])
            elif isinstance(n, ast.Call) and getattr(n.func, 'attr', None) == 'dirname': extra += 1
        return None if base is None else base + extra
    names = {}
    for n in tree.body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
            d = depth_of(n.value, names)
            if d is not None: names[n.targets[0].id] = d
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and getattr(n.func, 'attr', None) == 'join' and n.args:
            d = depth_of(n.args[0], names)
            if d is None: continue
            lits = [a.value for a in n.args[1:] if isinstance(a, ast.Constant) and isinstance(a.value, str)]
            f = '/'.join(lits) if lits and len(lits) == len(n.args) - 1 else None
            out.append([n.lineno, d, f, (ast.get_source_segment(src, n) or '')[:160]])
    return sorted(out, key=lambda x: (x[0], x[1], str(x[2])))

def research_files():
    """the research code of V0.12 that may import a bot module: lib*.py, the batch scripts (l2_*.py and later *.py at the top of
    research_V0.12) and tests_l2/*.py; design/ holds design-time sims only (they import no bot module)"""
    import glob
    fs = sorted(glob.glob(os.path.join(HERE, '*.py'))) + sorted(glob.glob(os.path.join(HERE, 'tests_l2', '*.py')))
    return [f for f in fs if os.path.isfile(f)]

def snap_literals(paths=None):
    """{module: [file:line]} of every snap('<module>') or lib.snap('<module>') call with a literal name in the research code"""
    import ast
    out = {}
    for p in (paths or research_files()):
        tree = ast.parse(open(p, encoding='utf-8').read(), filename=p)
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and (getattr(n.func, 'id', None) == 'snap' or getattr(n.func, 'attr', None) == 'snap') and n.args \
                    and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str):
                out.setdefault(n.args[0].value, []).append(f'{os.path.relpath(p, HERE)}:{n.lineno}')
    return out

def snapshot_roots():
    """SNAP_ROOTS plus every module a research_V0.12 file loads with a literal snap('...') (each with where it is loaded)"""
    roots = dict(SNAP_ROOTS)
    for m, where in sorted(snap_literals().items()):
        if m not in roots: roots[m] = 'snap() in ' + ', '.join(where[:3])
    return roots

def snapshot_files(d=None):
    """{path relative to research_V0.12: sha256} of every file of a snapshot folder (numba's and Python's __pycache__ excluded)"""
    d = d or SNAP; out = {}
    for f in sorted(os.listdir(d)):
        p = os.path.join(d, f)
        if os.path.isfile(p): out[os.path.relpath(p, HERE)] = sha256_file(p)
    return out

def snapshot_hashes():
    return snapshot_files(SNAP)

def read_hash_file(path):
    want = {}
    with open(path, encoding='utf-8') as f:
        for ln in f:
            if ln.strip(): h, p = ln.split(None, 1); want[p.strip()] = h
    return want

def snapshot_modules():
    """the snapshot's modules (the walk's closure, from PROVENANCE.json)"""
    return tuple(json.load(open(SNAP_PROV, encoding='utf-8'))['modules'])

def check_snapshot():
    """A8 (V0.12: L2-16, K5): every file of cache/app_snapshot hashes to out/app_snapshot.sha256 and no file is missing or extra; every
    batch calls this before it runs."""
    want = read_hash_file(SNAP_HASHES); have = snapshot_hashes()
    bad = sorted(p for p in set(want) | set(have) if want.get(p) != have.get(p))
    if bad: raise RuntimeError(f'app snapshot differs from out/app_snapshot.sha256: {bad}')
    audit_raw_calls()                              # the running batch script must not bypass the trial wrapper (2.9; batch L fix round)
    return True

def _snap_path():
    # the snapshot first; app/ must never be importable from research code.
    # V0.12 (L2-16): the snapshot's cexapi reads <BOT_HOME>/config.json at import and registry and trials take the bot's home from
    # BOT_HOME; research reads no config.json (PREREG-2 2.13), so lib refuses to import a bot module while BOT_HOME is set. Without it
    # those lookups resolve to research_V0.12/cache (the snapshot's parent), which holds no config.json and no state.
    if os.environ.get('BOT_HOME'): raise RuntimeError('BOT_HOME is set: research imports no bot module with the bot home (config.json, state/) visible')
    app = os.path.join(ROOT, 'app')
    sys.path[:] = [p for p in sys.path if os.path.abspath(p or '.') != app]
    if SNAP not in sys.path: sys.path.insert(0, SNAP)

def _in_snap(path):
    return bool(path) and os.path.dirname(os.path.abspath(path)) == os.path.abspath(SNAP)

def snap(name):
    """import a bot module from the snapshot (never from app/)"""
    _snap_path()
    if name in sys.modules:
        m = sys.modules[name]
        if not _in_snap(getattr(m, '__file__', '')): raise RuntimeError(f'{name} was imported from outside the snapshot: {getattr(m, "__file__", None)}')
        return m
    m = importlib.import_module(name)
    if not _in_snap(m.__file__): raise RuntimeError(f'{name} resolved outside the snapshot: {m.__file__}')
    return m

def snapshot_check(import_all=True):
    """the A8 analogue of L2-16 (K5), as booleans and counts: (1) hashes: every file of the snapshot matches out/app_snapshot.sha256,
    none missing or extra, every module is a byte copy of its source in cache/app_src_fac90a9 and PROVENANCE.json names the source
    commit; (2) resolution: every bot module a research file loads with snap('...') is in the snapshot, every module of the snapshot
    imports from it (import_all), every bot module in sys.modules lives in it, and app/ is not on sys.path; (3) closure: the walk over the
    snapshot's own modules from the roots reaches exactly the snapshot (no import outside it); computed dynamic imports are listed;
    (4) data files (L2 fix round of R3): every data file a module reads from its own folder is in the snapshot as a hashed byte copy
    (SNAP_DATA) or is listed as not copied with its reason. Without the gitignored source tree (a clean checkout) the source-tree
    comparisons run against PROVENANCE.json's record of it (source_tree_present says which)."""
    r = {}
    want = read_hash_file(SNAP_HASHES); have = snapshot_hashes()
    r['hash_files'] = len(want); r['hash_mismatch'] = sorted(p for p in set(want) | set(have) if want.get(p) != have.get(p))
    P = json.load(open(SNAP_PROV, encoding='utf-8')); mods = list(P['modules'])
    r['commit'] = P.get('source_commit'); r['commit_ok'] = P.get('source_commit') == SNAP_COMMIT
    # V0.12 (L2 fix round of R3; the R3 verifier's finding, no V0.11 deviation: V0.11's A8 needed app/ itself): cache/app_src_fac90a9 is
    # gitignored, so a clean checkout has no source tree. The two checks that used it then run against what PROVENANCE.json recorded
    # from the source tree at the build (each module's source hash, the walk's edges, the tree's module names); PROVENANCE.json is itself
    # hashed in out/app_snapshot.sha256, which is committed. r['source_tree_present'] says which of the two was checked.
    src = os.path.isfile(os.path.join(SNAP_SRC, 'SOURCE.txt')); r['source_tree_present'] = src
    rec = P.get('files', {}); here = lambda f: have.get(os.path.relpath(os.path.join(SNAP, f), HERE))
    if src: r['source_copy_ok'] = all(os.path.isfile(os.path.join(SNAP_SRC, m + '.py')) and sha256_file(os.path.join(SNAP_SRC, m + '.py')) == here(m + '.py') for m in mods)
    else: r['source_copy_ok'] = all(here(m + '.py') is not None and rec.get(m + '.py', {}).get('source_sha256') == here(m + '.py') for m in mods)
    r['source_checked_against'] = ('cache/app_src_fac90a9 (the exported source tree)' if src else
                                   "PROVENANCE.json's record of the source tree (cache/app_src_fac90a9 is gitignored and absent here; SOURCE.txt's command recreates it)")
    r['py_files_are_modules'] = sorted(f[:-3] for f in os.listdir(SNAP) if f.endswith('.py')) == sorted(mods)
    lits = snap_literals(); r['snap_literals'] = sorted(lits); r['snap_literals_outside'] = sorted(set(lits) - set(mods))
    app_names = {f[:-3] for f in os.listdir(SNAP_SRC) if f.endswith('.py')} if src else set(P.get('source_modules') or mods)
    if import_all:
        for m in mods: snap(m)
    outside = sorted(n for n in app_names if n in sys.modules and not _in_snap(getattr(sys.modules[n], '__file__', '')))
    r['imported'] = sorted(n for n in app_names if n in sys.modules); r['imported_outside_snapshot'] = outside
    r['app_on_sys_path'] = any(os.path.abspath(p or '.') == os.path.join(ROOT, 'app') for p in sys.path)
    g = import_graph(SNAP, P['roots']); r['closure_equal'] = g['modules'] == sorted(mods)
    r['edges_outside'] = sorted({e[0] for v in g['edges'].values() for e in v} - set(mods))
    if src: gs = import_graph(SNAP_SRC, P['roots']); r['walk_reproduced_from_source'] = gs['modules'] == sorted(mods) and gs['edges'] == g['edges']
    else: r['walk_reproduced_from_source'] = g['modules'] == sorted(mods) and g['edges'] == P.get('edges')
    r['missing_roots'] = g['missing_roots']; r['dynamic_unresolved'] = g['dynamic']
    # the data files a snapshot module reads from its own folder (SNAP_DATA): byte copies, hashed, and no such read left unresolved
    D = P.get('data_files') or {}; nc = P.get('data_reads_not_copied') or {}
    r['data_files'] = sorted(D)
    r['data_files_ok'] = all(here(f) is not None and here(f) == v.get('sha256') == v.get('source_sha256')
                             and (not src or (os.path.isfile(os.path.join(SNAP_SRC, f)) and sha256_file(os.path.join(SNAP_SRC, f)) == here(f))) for f, v in D.items())
    own = sorted({(m, x[2]) for m in mods for x in module_file_reads(os.path.join(SNAP, m + '.py')) if x[1] == 1 and x[2]})
    r['module_folder_reads'] = [list(x) for x in own]
    r['module_folder_reads_unresolved'] = [list(x) for x in own if x[1] not in D and x[1] not in nc]
    r['ok'] = (not r['hash_mismatch'] and r['commit_ok'] and r['source_copy_ok'] and r['py_files_are_modules'] and not r['snap_literals_outside']
               and not outside and not r['app_on_sys_path'] and r['closure_equal'] and not r['edges_outside'] and r['walk_reproduced_from_source']
               and not r['missing_roots'] and r['data_files_ok'] and not r['module_folder_reads_unresolved'])
    return r

def check_prereg():
    want = open(os.path.join(OUT, 'prereg.sha256')).read().split()[0]
    have = sha256_file(os.path.join(HERE, 'PREREG.md'))
    if want != have: raise RuntimeError('PREREG.md changed since its hash was written')
    return have

# ------------------------------------------------------------------ package versions (PREREG-2 section 3, systemic fixes; carry.md 2.1)
# V0.12 (systemic fix of PREREG-2 section 3; carry.md 2.1, 2.4): the versions are written once to out/env.json (l2_env.py) and every
# V0.12 batch asserts them with check_env() before it runs. The V0.11 deviations that found it: D-B1-16, D-B10-3, D-D3-9, D-D9-10 and
# D-D10-12, all caused by pandas 3 changing the index resolution under V0.11's unchanged code (the defects behind L2-1, L2-2, L2-3).
ENV_PACKAGES = (('pandas', 'pandas'), ('numpy', 'numpy'), ('scipy', 'scipy'), ('scikit-learn', 'sklearn'), ('numba', 'numba'))
ENV_DESIGN = {'pandas': '3.0.5', 'numpy': '2.5.3', 'scipy': '1.18.1', 'scikit-learn': '1.9.1', 'numba': '0.68.1'}   # PREREG-2 section 3

def env_versions():
    """the running Python and package versions (each package's imported __version__)"""
    out = {}
    for name, mod in ENV_PACKAGES: out[name] = str(importlib.import_module(mod).__version__)
    return dict(python='%d.%d.%d' % sys.version_info[:3], packages=out)

def check_env(path=None):
    """assert that the running versions equal out/env.json (every V0.12 batch calls this before it runs); returns the versions"""
    want = json.load(open(path or os.path.join(OUT, 'env.json')))
    have = env_versions()
    bad = {k: (want['packages'].get(k), v) for k, v in have['packages'].items() if want['packages'].get(k) != v}
    if want.get('python') != have['python']: bad['python'] = (want.get('python'), have['python'])
    missing = sorted(set(want['packages']) - set(have['packages']))
    if bad or missing: raise RuntimeError(f'package versions differ from out/env.json (wanted, running): {bad}; missing {missing}; rerun L2 (PREREG-2 section 3)')
    return have

# ------------------------------------------------------------------ the register and the trial wrapper (2.9, A6; ported from research_V0.06/r_v006.py::count_vault)
# V0.12 (PREREG-2 2.9; L2-17, L2-18; carry.md 2.1, 2.3, 6.1):
#  * the register research_V0.12/out/trials.jsonl starts as a byte copy of research_V0.11/out/trials.jsonl (l2_register.py, once; its
#    SHA-256 in out/v011_register.sha256) and V0.12 only appends: Register() on the real register checks that prefix first;
#  * every V0.12 registration goes through begin_run below, a thin copy of the snapshot's trials.begin_run that adds the fields retest_of
#    and seen to the registration line and passes committed=prereg_committed, the pinned-hash check (the _pinned_ok logic), so no git
#    command runs (L2-17; V0.11's lib.Register wrote its own lines and had no PREREG check, and app/trials.begin_run's default check
#    spawns git ls-files and git status);
#  * rerun keys (L2-17, L2-18; L2 fix round of R3). This is a V0.12 change that follows from L2-17, not the repair of a V0.11
#    deviation: no V0.11 deviation names it. V0.11's Register.register always returned the base key k, also for a rerun (whose
#    registration line it wrote under k|rerunN), and its known() and update() took the base key. begin_run returns a rerun's own key
#    k|rerunN (trials.begin_run's rule), so V0.11's comparison of the stored key's base with the key passed would never find it.
#    The first V0.12 version compared the bases of both sides, and so accepted any k|rerunN whose base was registered: update() then
#    wrote a status line under a rerun key that had no registration line, which count() counted as one more trial, and the registered-
#    key guard on backtests (A6) accepted it (the R3 verifier's finding; owner-session decision of 2026-12-22: the rerun-key guard
#    must not accept an unregistered rerun key). Now known(), require() and update() need a registration line with exactly the key
#    passed: a base key, or a rerun key that begin_run registered;
#  * only a registration line that V0.12 wrote counts (Register.own_rows; last fix round, finding B-9 of the re-check): the lines of the
#    V0.11 prefix are history, for the counts of 2.9, not a licence to run a V0.12 backtest.
V011_REGISTER = os.path.join(ROOT, 'research_V0.11', 'out', 'trials.jsonl')
REGISTER = os.path.join(OUT, 'trials.jsonl')
V011_REGISTER_SHA = os.path.join(OUT, 'v011_register.sha256')
PREREG_FILE = os.path.join(HERE, 'PREREG.md')

class UnregisteredTrial(RuntimeError): pass

def prereg_committed(path):
    """L2-17: the committed= check of every V0.12 registration: the _pinned_ok logic of the snapshot's trials.py (the file's SHA-256
    equals <its folder>/out/prereg.sha256, for this program research_V0.12/out/prereg.sha256), returned as True or False and never None,
    so trials.check_prereg never falls back to its git check. No git, no subprocess."""
    p = os.path.join(os.path.dirname(os.path.abspath(path)), 'out', 'prereg.sha256')
    try: want = open(p, encoding='utf-8').read().split()[0].lower()
    except (OSError, IndexError): return False
    try: return sha256_file(path) == want
    except OSError: return False

def prereg_id(block):
    """the PREREG id of a block of research_V0.12/PREREG.md: research_V0.12/PREREG.md#<block>@<sha16> (trials.prereg_id, relative to the
    bot folder, 2.9)"""
    return snap('trials').prereg_id(PREREG_FILE, block, root=ROOT)

def begin_run(family, name, config, window=None, code_files=(), prereg=None, label=None, kind='research', retest_of=None, seen=None,
              T=None, by='research', mode=None):
    """register a V0.12 run before it runs (PREREG-2 2.9, L2-17): a thin copy of the snapshot's trials.begin_run (same check_prereg,
    run_key, rerun rule, labels and Run) with two differences: committed=prereg_committed (the pinned-hash check, never git) and root =
    the bot folder, and the fields retest_of and seen on the registration line (written only when not None; count() reads only family,
    kind, key and status, so they change no count). T: a trials.Trials (default: register().T, the V0.12 register). Returns a trials.Run
    (run.key; run.done(status, sr, n, note) writes the outcome line under the same key)."""
    TR = snap('trials')
    if T is None: T = register().T
    mode = mode or TR.hygiene()
    if mode == 'off': return TR.Run(None, None, kind, family, name, by, label or ('confirmatory' if prereg else 'exploratory'), prereg, counted=False)
    note = None; lab = 'confirmatory' if prereg else label
    if prereg:
        c = TR.check_prereg(prereg, ROOT, prereg_committed)
        if not c['ok']:
            if mode == 'on': raise TR.PreregRefused(c['code'], c['why'])
            note = f"would_refuse {c['code']}"; lab = 'exploratory'
    elif label != 'exploratory':
        if mode == 'on': raise TR.PreregRefused('no_prereg' if label in (None, 'confirmatory') else 'no_label')
        note = 'would_refuse no_prereg'; lab = 'exploratory'
    k = TR.run_key(dict(config or {}, family=family, name=name), window, code_files)
    extra = dict(retest_of=retest_of, seen=seen)       # the two V0.12 fields (Trials.add writes extras that are not None)
    old = [r for r in T.rows() if str(r.get('key', '')).split('|rerun')[0] == k and r.get('status') == 'registered']
    if old:
        key = f'{k}|rerun{len(old)}'; T.add('variant', family, name, by, status='registered', key=key, note=('rerun' + (f'; {note}' if note else '')), label=lab, prereg=prereg, **extra)
        return TR.Run(T, key, 'variant', family, name, by, lab, prereg)
    T.add(kind, family, name, by, status='registered', key=k, note=note, label=lab, prereg=prereg, **extra)
    return TR.Run(T, k, kind, family, name, by, lab, prereg)

def v011_register_bytes():
    """V0.11's register as bytes, checked against the SHA-256 that l2_register.py pinned in out/v011_register.sha256"""
    b = open(V011_REGISTER, 'rb').read(); want = open(V011_REGISTER_SHA, encoding='utf-8').read().split()[0]
    if sha256_bytes(b) != want: raise RuntimeError('research_V0.11/out/trials.jsonl no longer matches out/v011_register.sha256')
    return b

def check_register(path=None):
    """L2-18: the V0.12 register starts with V0.11's register byte for byte (V0.12 only appends); returns (prefix bytes, total bytes)"""
    path = path or REGISTER; v = v011_register_bytes()
    if not os.path.exists(path): raise RuntimeError('out/trials.jsonl does not exist: run l2_register.py (L2-18) before any registration')
    with open(path, 'rb') as f: head = f.read(len(v))
    if head != v: raise RuntimeError('out/trials.jsonl does not start with the byte copy of research_V0.11/out/trials.jsonl (L2-18)')
    return len(v), os.path.getsize(path)

def register_prefix_rows(path=None):
    """the rows of the V0.11 prefix of the V0.12 register (the byte copy), parsed as trials.Trials.rows() parses lines"""
    n, _ = check_register(path)
    with open(path or REGISTER, 'rb') as f: b = f.read(n)
    out = []
    for x in b.decode('utf-8').split('\n'):
        x = x.strip()
        if x:
            try: out.append(json.loads(x))
            except Exception: pass
    return out

# V0.12 (PREREG-2 2.9: 'Earlier trials outside V0.11's register ... are added to N by lib from a table that L2 builds'; L2's acceptance check
# K13. No V0.11 deviation: V0.11's DSR N held the register's keys and the mapped BACKFILL lines only, R 1.6). l2_inventory.py rebuilds the
# table from the app snapshot, and the acceptance run writes it once.
EARLIER_TRIALS = os.path.join(OUT, 'L2_earlier_trials.json')

def earlier_trials(name=None, path=None):
    """2.9's inventory of the trials that no register holds: {list: count} for harvest, direction, band_range, volatility, execution,
    frames28 and b3_3_keys (which arms carry which list: 2.9's Family N table), or the count of one list (KeyError for another name).
    RuntimeError when the table is missing, does not match its .sha256 or is not the record of a passed K13: no N is computed
    without the inventory."""
    p = path or EARLIER_TRIALS; h = p.rsplit('.', 1)[0] + '.sha256'
    if not (os.path.isfile(p) and os.path.isfile(h)): raise RuntimeError(f'{os.path.basename(p)} or its .sha256 is missing: L2\'s acceptance run writes it (K13)')
    if next(iter(read_hash_file(h).values()), None) != sha256_file(p): raise RuntimeError(f'{os.path.basename(p)} does not match its .sha256')
    with open(p, encoding='utf-8') as f: t = json.load(f)
    if t.get('ok') is not True: raise RuntimeError(f'{os.path.basename(p)} is not the record of a passed K13')
    n = {k: int(v['count']) for k, v in t['lists'].items()}
    return n if name is None else n[name]

class Register:
    """the research register out/trials.jsonl, written through the snapshot's trials.Trials; V0.12 registrations through begin_run"""
    def __init__(self, path=None):
        TR = snap('trials'); self.TR = TR
        if path is None: check_register()             # the real register: the byte copy of V0.11's plus appends, or nothing is written
        self.T = TR.Trials(OUT); self.T.path = path or REGISTER; self.T._rows = None

    @staticmethod
    def make_key(config, window, code_files=()):
        """trials.run_key with family and name in the config, as begin_run computes it (V0.11 hashed the code files' contents only)"""
        return snap('trials').run_key(config, window, code_files)

    def register(self, family, name, config, window, code_files=(), kind='test', note=None, prereg=None, label=None, retest_of=None, seen=None):
        """register a run through begin_run (kind as given; without a PREREG id the run must say label='exploratory', as begin_run
        requires; V0.12 lines are begin_run's, so a note goes on the status line: update() or Run.done()). Returns the run's key."""
        if note is not None: raise ValueError('a V0.12 registration line is begin_run\'s (2.9): write the note on the status line (update or Run.done)')
        run = begin_run(family, name, config, window, code_files, prereg=prereg, label=label, kind=kind, retest_of=retest_of, seen=seen, T=self.T)
        self.last_run = run
        return run.key

    def own_rows(self):
        """the rows that V0.12 wrote: on a register that starts with V0.11's bytes (the real one, or a copy of it: L2-18) the rows after
        that prefix, on a throw-away register every row. V0.12 fix (last fix round, finding B-9 of the re-check, on L2-17 and L2-18; no
        V0.11 deviation: V0.11's register held V0.11's own keys only): the register starts with V0.11's 1,493 lines, so the
        registered-key guard (A6) accepted any key that only V0.11 had registered: a V0.12 backtest ran without a V0.12 registration, and
        update() wrote a V0.12 status line under a V0.11 trial."""
        rows = self.T.rows(); n = getattr(self, '_v011_rows', None)
        if n is None:
            v = v011_register_bytes()
            try:
                with open(self.T.path, 'rb') as f: head = f.read(len(v))
            except OSError: head = b''
            n = len(register_prefix_rows(self.T.path)) if head == v else 0
            if n or len(head) == len(v): self._v011_rows = n       # settled: a register is only appended to; a file shorter than the prefix is looked at again
        return rows[n:]

    def _registration(self, key):
        """V0.12's registration line of exactly this key (a base key, or a rerun key k|rerunN that begin_run registered), or None"""
        if key is None: return None
        k = str(key)
        return next((r for r in self.own_rows() if r.get('status') == 'registered' and str(r.get('key', '')) == k), None)

    def known(self, key):
        """True when V0.12 wrote a registration line under exactly this key (L2 fix round of R3: a rerun key whose own registration is
        missing is unknown, whatever its base key; last fix round: a key that only V0.11 registered is unknown too, own_rows)"""
        return self._registration(key) is not None

    def require(self, key):
        if key is None or not self.known(key): raise UnregisteredTrial(f'no V0.12 registration for key {key!r}: register the arm before running it (PREREG 2.9)')
        return key

    def update(self, key, status, sr=None, n=None, note=None):
        """a status line (ran, passed, failed) under the trial's own key, as Run.done writes it, so trials.count() counts the trial
        once. The key must have its own registration line (L2 fix round of R3: no fall-back to the base key of a rerun key)."""
        r0 = self._registration(key)
        if r0 is None: raise UnregisteredTrial(f'no V0.12 registration line for key {key!r}: a status line is written only under a key that V0.12 registered (PREREG 2.9)')
        return self.T.add(r0['kind'], r0['family'], r0['name'], r0.get('by', 'research'), status=status, sr=sr, n=n, note=note, key=key, label=r0.get('label'), prereg=r0.get('prereg'))

    def _vault_row(self, batch, status):
        name = vault_line(batch)
        return next((r for r in self.T.rows() if r.get('kind') == 'vault_open' and r.get('family') == 'vault_2025' and r.get('name') == name and r.get('status') == status), None)

    def vault_open(self, batch):
        """2.9: a V0.12 batch that reads S3 adds this line (V0.12: V0.11's lib wrote 'research_V0.11 <batch>' under its own key); the
        batch then calls lib.s3_open(batch), which allows S3 reads only while this line is in the register (the S3 guard). One line per
        opening: a batch whose line is there and still open gets that line back (a run that was interrupted goes on under it); a batch
        whose line is closed or marked as used is refused (S3Refused): a later round that reads S3 again needs its own line, under its
        own name (vault_used; the owner's session's third sitting, L2_OWNER_SESSION.md)."""
        if not batch: raise ValueError('a vault opening names its batch (PREREG-2 2.9)')
        _refuse_used(batch, self)
        return self._vault_row(batch, 'ran') or self.T.add('vault_open', 'vault_2025', vault_line(batch), 'research', status='ran')

    def vault_close(self, batch):
        """the batch's run has ended: its vault_open line is marked as used, and lib.s3_open refuses it from then on (findings A-3 and B-4;
        the owner's session's third sitting: 'A batch whose run has ended is marked as used and is refused afterwards'). The mark is a
        line of the same key, kind, family and name with the status archived, so trials.count() is unchanged. A run that opens the vault
        in several files marks it once, at its end. Returns the mark; UnregisteredTrial for a batch without its vault_open line."""
        if self._vault_row(batch, 'ran') is None: raise UnregisteredTrial(f'no line {vault_line(batch)!r} in the register: nothing to close')
        return self._vault_row(batch, 'archived') or self.T.add('vault_open', 'vault_2025', vault_line(batch), 'research', status='archived',
                                                                note='used: the run has ended; lib.s3_open refuses this line from here on (L2_OWNER_SESSION.md, third sitting)')

_REG = None
def register():
    global _REG
    if _REG is None: _REG = Register()
    return _REG

GUARDED = {}                                       # 'module.name' -> the guarded entry point (filled as lib, lib_engine and lib_stats load)

def guarded(fn):
    """wrap a backtest or forecast-evaluation entry point: it refuses to run without a registered key (methodology-R7, A6)"""
    def w(*a, key=None, **k):
        register().require(key); return fn(*a, **k)
    w.__name__ = fn.__name__; w.__doc__ = fn.__doc__; w.__wrapped__ = fn; w.guarded = True
    GUARDED[f'{fn.__module__}.{fn.__name__.lstrip("_")}'] = w
    return w

def all_guarded():
    """every guarded entry point of lib, lib_engine and lib_stats (imports the two modules so that their wrappers are registered)"""
    importlib.import_module('lib_engine'); importlib.import_module('lib_stats')
    return dict(GUARDED)

class temp_register:
    """a throw-away register (scratch) for unit tests and for development on synthetic series (2.13); never for a run on real data"""
    def __enter__(self):
        import tempfile
        global _REG
        # V0.12: under cache/tmp (V0.11 used a session scratch folder, D-L1)
        d = os.path.join(TMP, 'rL'); os.makedirs(d, exist_ok=True); self.dir = tempfile.mkdtemp(prefix='rv012_tmpreg_', dir=d)
        self.old = _REG; _REG = Register(os.path.join(self.dir, 'trials.jsonl')); return _REG
    def __exit__(self, *exc):
        global _REG
        _REG = self.old
        import shutil; shutil.rmtree(self.dir, ignore_errors=True)
        return False

# files of batch L itself that may use the unguarded implementations: the lib modules, the power table's synthetic worlds and the unit
# tests of the lib (b_L.py is audited like any batch script)
AUDIT_EXEMPT = ('lib.py', 'lib_engine.py', 'lib_stats.py', 'lib_power.py', 'test_lib.py')

def raw_names():
    return {'_' + n.split('.', 1)[1] for n in all_guarded()}

def audit_raw_calls(path=None, force=False):
    """refuse a batch script that bypasses the trial wrapper: any attribute access or import of an unguarded _<name> of a guarded entry
    point, any use of __wrapped__, or of lib_stats.RAW. path None = the running script (__main__), when it lives in research_V0.11.
    Returns the list of findings (empty) or raises UnregisteredTrial."""
    import ast
    if path is None:
        m = sys.modules.get('__main__'); path = getattr(m, '__file__', None)
        if not path: return []
    path = os.path.abspath(path)
    if not force and (os.path.dirname(path) != HERE or os.path.basename(path) in AUDIT_EXEMPT): return []
    raw = raw_names(); bad = []
    tree = ast.parse(open(path, encoding='utf-8').read(), filename=path)
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and (node.attr in raw or node.attr in ('__wrapped__', 'RAW')):
            bad.append(f'line {node.lineno}: .{node.attr}')
        elif isinstance(node, ast.ImportFrom) and node.module in ('lib', 'lib_engine', 'lib_stats'):
            bad += [f'line {node.lineno}: from {node.module} import {a.name}' for a in node.names if a.name in raw or a.name == '*']
    if bad: raise UnregisteredTrial(f'{os.path.basename(path)} bypasses the trial wrapper (PREREG 2.9): ' + '; '.join(bad[:10]))
    return bad

# ------------------------------------------------------------------ the logged download helper (2.1; L2-7)
# V0.12 fix (L2-7; V0.11 deviations D-B6-10 and D-B5-1, and B10's U2): V0.11's dl sent urllib's default client identity (Python-urllib),
# which www.okx.com refused for the lending history (HTTP 403, D-B6-10; b6_short.dl_b6 then sent a browser-like 'Mozilla/5.0 (research
# client)') and trade.cex.io refused for the trade prints and the pair list (D-B5-1, B10 U2); it also retried every error, a 403 four
# times. Now (owner decision O16, 2026-12-22): one honest research-client identity (it names a research client, imitates no browser,
# carries no personal or account detail and no key), the same allow-list, cache, budget and log line (with the profile id, the HTTP
# status and the attempts); https only to the allowed hosts; the host is checked before any socket; a cached file makes no request; on
# HTTP 403 or 429 one backoff and one more attempt, then the download is 'refused': logged, raised as DownloadRefused, nothing
# substituted (2.1). Whether the identity caused the refusals is a hypothesis (PREREG-2 2.1); l2_smoke.py sends one logged smoke page
# per host after the venues' API terms are recorded. Tests talk to a local fixture server through dl_fixture (plain http to 127.0.0.1,
# no proxy, cache and log under cache/tmp).
# L2 fix round of R3 (the R3 verifier's serious finding on L2-7; no V0.11 deviation recorded it, V0.11's dl had the same gap): the
# allow-list and the https rule were checked for the first URL only, and urllib's default redirect handler followed a 301/302/303/307/
# 308 to any http, https or ftp host: the research identity went to the new host, the body was cached under the first host's name and
# the log line named the first URL only. Now every redirect hop is checked like a first URL before any socket to it (_DlRedirect): a
# hop to a host outside the allow-list, to plain http, of a POST, or beyond DL_MAX_REDIRECTS ends the download as
# DownloadRedirectRefused, logged as 'redirect_refused' with the target; a followed hop is logged (redirects, final_url, hosts).
# Last fix round (finding B-10 of the re-check; no V0.11 deviation, V0.11's dl had the same gap): the redirects that urllib itself does
# not follow (a file:, data: or javascript: target, no Location, a target that is no URL, the statuses 300, 304 and 305) never reached
# that rule. They counted as transient errors: up to four requests to the first host, then status 'error' with no redirect in the log.
# They now end the download at once like every other refused redirect: one request, 'redirect_refused', the target logged.
# The identity and FRED (the R3 verifier's finding): V0.11's dl kept urllib's default identity on purpose, with the comment 'FRED refuses
# unknown ones'. The research identity is now sent to every allowed host (L2-7's registered fix: one honest identity), but only
# trade.cex.io and www.okx.com have been seen to accept it (the O16 smoke pages, out/smoke_pages.json); fred.stlouisfed.org and the
# other hosts have not been asked under it (no PREREG-2 entry uses FRED). dl_identity_status() reports per host what the log shows; a
# host's first request under the identity is its own smoke page: if it is refused the data are 'not run' and nothing is substituted
# (2.1), and a per-host identity for FRED would be an owner decision, not a silent fallback to urllib's default.
ALLOWED_HOSTS = ('data.binance.vision', 'www.bitstamp.net', 'trade.cex.io', 'fred.stlouisfed.org', 'www.deribit.com', 'api.hyperliquid.xyz',
                 'futures.kraken.com', 'www.okx.com')
DL_PROFILE = 'research-client-v012-1'
DL_USER_AGENT = 'research-client/1.0 (read-only public market data; no account)'
DL_JSON_HOSTS = ('trade.cex.io', 'www.okx.com', 'www.deribit.com', 'api.hyperliquid.xyz', 'futures.kraken.com', 'www.bitstamp.net')
DL_LOG = os.path.join(OUT, 'downloads.jsonl')
DL_BACKOFF_S = 20.                                 # the one backoff on 403/429 (a Retry-After header is honoured up to DL_BACKOFF_MAX_S)
DL_BACKOFF_MAX_S = 120.
DL_MAX_REDIRECTS = 3                               # redirect hops followed inside one request, each checked like a first URL
DL_V011_IDENTITY_NOTE = {'fred.stlouisfed.org': "V0.11's dl kept urllib's default identity because 'FRED refuses unknown ones' (research_V0.11/lib.py, dl)"}
_DL_BYTES = [0]
DL_BUDGET = 3 * 1024 ** 3
_DL_FIXTURE = {}                                   # tests only (dl_fixture): {host: True} served over plain http on 127.0.0.1

class DownloadRefused(RuntimeError):
    """the host refused the research client twice (HTTP 403 or 429, one backoff between): recorded as 'refused', nothing substituted"""
    def __init__(self, url, code, attempts):
        self.url, self.code, self.attempts = url, code, attempts
        super().__init__(f'refused: {url}: HTTP {code} after one backoff (attempts {attempts})')

class DownloadRedirectRefused(RuntimeError):
    """a redirect that dl does not follow (a host outside the allow-list, plain http, a POST, too many hops): the download ends, logged
    as 'redirect_refused'; no request goes to the target"""
    def __init__(self, url, code, target, why):
        self.url, self.code, self.target, self.why = url, code, target, why
        super().__init__(f'redirect refused: {url}: HTTP {code} to {target}: {why}')

def _dl_check_url(url, fixture=False):
    """the rule of every URL dl sends a request to, the first one and every redirect hop, checked before any socket: an allowed host
    over https (tests: a fixture host over plain http; a download that began on a fixture host never leaves the fixture hosts).
    Returns the host; raises RuntimeError otherwise."""
    u = urllib.parse.urlparse(url); host = u.hostname
    if any(c in u.netloc for c in '@\\') or any(c.isspace() or ord(c) < 32 for c in u.netloc):      # user:password@host, host\@host: two readings of one URL
        raise RuntimeError(f'host not allowed: {host} (the host part holds user details, a backslash or a blank)')
    if host in _DL_FIXTURE: return host
    if fixture: raise RuntimeError(f'host not allowed: {host} (a fixture download stays on its fixture hosts)')
    if host not in ALLOWED_HOSTS: raise RuntimeError(f'host not allowed: {host}')
    if u.scheme != 'https': raise RuntimeError(f'only https to the allowed hosts: {url}')
    return host

class _DlRedirect(urllib.request.HTTPRedirectHandler):
    """dl's redirect rule: every hop is checked by _dl_check_url before any socket to it and recorded in `chain` ([[status, target]]);
    a refused hop raises DownloadRedirectRefused. A followed hop is a GET with the research client's headers for the new host."""
    def __init__(self, fixture, chain): self.fixture = fixture; self.chain = chain
    def http_error_302(self, req, fp, code, msg, headers):
        loc = headers.get('location') or headers.get('uri')
        try: urllib.parse.urlparse(loc or '')
        except ValueError as e:                                    # urllib would raise it too, and dl would take it for a network error
            self.chain.append([int(code), str(loc)[:300]]); raise DownloadRedirectRefused(req.full_url, code, loc, f'the target is no URL: {e}')
        return super().http_error_302(req, fp, code, msg, headers)
    http_error_301 = http_error_303 = http_error_307 = http_error_308 = http_error_302
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        self.chain.append([int(code), str(newurl)[:300]])
        if req.get_method() != 'GET': raise DownloadRedirectRefused(req.full_url, code, newurl, 'a POST is not sent again to another URL')
        if len(self.chain) > DL_MAX_REDIRECTS: raise DownloadRedirectRefused(req.full_url, code, newurl, f'more than {DL_MAX_REDIRECTS} redirects')
        try: host = _dl_check_url(newurl, self.fixture)
        except (RuntimeError, ValueError) as e: raise DownloadRedirectRefused(req.full_url, code, newurl, str(e))
        return urllib.request.Request(newurl, headers=dl_headers(host), method='GET', origin_req_host=req.origin_req_host, unverifiable=True)

def dl_headers(host, post=False):
    """the request headers of the research client for a host: the identity, Accept, and a JSON content type only on POST (no cookie,
    no key, no account or personal detail)"""
    h = {'User-Agent': DL_USER_AGENT, 'Accept': 'application/json' if host in DL_JSON_HOSTS else '*/*'}
    if post: h['Content-Type'] = 'application/json'
    return h

def dl_cache_path(url, name=None, post=None):
    """where dl caches a URL (V0.11's naming: the SHA-256 of the URL and the POST body, then the path's file name)"""
    host = urllib.parse.urlparse(url).hostname
    name = name or hashlib.sha256((url + json.dumps(post or {})).encode()).hexdigest()[:24] + '_' + os.path.basename(urllib.parse.urlparse(url).path)[:60]
    return os.path.join(DLCACHE, host, name)

def _dl_log(rec):
    os.makedirs(os.path.dirname(DL_LOG), exist_ok=True)
    with open(DL_LOG, 'a', encoding='utf-8') as f: f.write(json.dumps(rec, ensure_ascii=False) + '\n')

def _retry_after(e):
    try: v = float(e.headers.get('Retry-After'))
    except Exception: return DL_BACKOFF_S
    return min(max(v, 0.), DL_BACKOFF_MAX_S)

def _err_url(e, url):
    """the URL an HTTP error came from (the last redirect hop when there was one), else the URL asked for"""
    try: return e.geturl() or url
    except Exception: return getattr(e, 'filename', None) or url

def dl(url, name=None, post=None, refresh=False, timeout=120, retries=3, sleep=None):
    """download a public file once into DLCACHE (untrusted data: parsed, never executed) and log it (URL, UTC time, bytes, SHA-256,
    profile, HTTP status, attempts, and the redirect record: redirects, final_url, hosts). retries: further attempts after a transient
    error (network, 5xx); a 403 or 429 gets exactly one backoff and one more attempt, then DownloadRefused; 404 raises
    FileNotFoundError; a redirect is followed only to an allowed https host (a GET, at most DL_MAX_REDIRECTS hops, each checked
    before any socket to it), otherwise DownloadRedirectRefused. Returns the cached file's path."""
    sleep = sleep or time.sleep
    host = urllib.parse.urlparse(url).hostname; fixture = host in _DL_FIXTURE
    _dl_check_url(url)                                                                                 # the allow-list and https, before any socket
    p = dl_cache_path(url, name, post)
    if os.path.exists(p) and not refresh: return p                                                     # a cached file makes no request
    os.makedirs(os.path.dirname(p), exist_ok=True)
    data = None if post is None else json.dumps(post).encode()
    req = urllib.request.Request(url, data=data, headers=dl_headers(host, post is not None), method='POST' if data is not None else 'GET')
    chain = []; red = _DlRedirect(fixture, chain)                                                      # every redirect hop is checked like a first URL (fix round of R3)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), red) if fixture else urllib.request.build_opener(red)
    base = dict(url=url, post=post, profile=DL_PROFILE, user_agent=DL_USER_AGENT)
    now = lambda: time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    def trail(final=None):
        """the redirect record of a log line: the hops of the last attempt ([[status, target]]), the URL that answered and every host a request went to"""
        hosts = [host] + [urllib.parse.urlparse(t).hostname for _, t in (chain if final is not None else chain[:-1])]
        return dict(redirects=[list(c) for c in chain], final_url=final, hosts=list(dict.fromkeys(hosts)))
    attempts, tries, backed_off = [], 0, False
    while True:
        err = None; del chain[:]
        try:
            with opener.open(req, timeout=timeout) as r: b = r.read(); code = r.status; final = r.geturl()
            attempts.append(code); break
        except DownloadRedirectRefused as e:
            attempts.append(int(e.code))
            _dl_log(dict(base, utc=now(), status='redirect_refused', http=int(e.code), attempts=attempts, refused_target=str(e.target)[:300], why=e.why[:200], **trail())); raise
        except urllib.error.HTTPError as e:
            attempts.append(e.code)
            if 300 <= e.code < 400:                            # a redirect that urllib does not follow and hands back as an error (finding B-10): refused, not retried
                tgt = e.headers.get('Location') if e.headers is not None else None; tgt = None if tgt is None else str(tgt)[:300]
                why = 'no Location' if tgt is None else (f'the status {e.code} is not followed' if e.code in (300, 304, 305, 306) else f'a target that is not http or https ({e.reason})')
                chain.append([int(e.code), tgt])
                _dl_log(dict(base, utc=now(), status='redirect_refused', http=int(e.code), attempts=attempts, refused_target=tgt, why=why[:200], **trail()))
                raise DownloadRedirectRefused(url, e.code, tgt, why) from e
            if e.code == 404:
                _dl_log(dict(base, utc=now(), status='not_found', http=404, attempts=attempts, **trail(_err_url(e, url)))); raise FileNotFoundError(url)
            if e.code in (403, 429):
                if backed_off:
                    _dl_log(dict(base, utc=now(), status='refused', http=e.code, attempts=attempts, **trail(_err_url(e, url))))
                    raise DownloadRefused(url, e.code, attempts)
                backed_off = True; sleep(_retry_after(e)); continue                                    # the one backoff, then one more attempt
            err = e
        except Exception as e:
            attempts.append(type(e).__name__); err = e
        if tries >= retries:
            _dl_log(dict(base, utc=now(), status='error', error=f'{type(err).__name__}: {err}'[:300], attempts=attempts, **trail(url if not chain else chain[-1][1])))
            raise RuntimeError(f'download failed: {url}: {err}')
        tries += 1; sleep(2 + 3 * (tries - 1))
    _DL_BYTES[0] += len(b)
    if _DL_BYTES[0] > DL_BUDGET: raise RuntimeError('download budget of this batch exceeded')
    with open(p + '.tmp', 'wb') as f: f.write(b)
    os.replace(p + '.tmp', p)
    _dl_log(dict(base, utc=now(), status='ok', http=code, attempts=attempts, bytes=len(b), sha256=sha256_bytes(b), file=os.path.relpath(p, DLCACHE), **trail(final)))
    return p

def dl_identity_status(log=None):
    """what the download log (default out/downloads.jsonl) shows per allowed host for the research-client identity (DL_PROFILE):
    'accepted' (a request under it was answered), 'refused' (only refusals), or 'not requested yet'; with V0.11's note where it had one
    (FRED). A host not yet 'accepted' has not been seen to take the identity: its first request is its own smoke page (2.1)."""
    p = log or DL_LOG; rows = []
    if os.path.exists(p):
        for x in open(p, encoding='utf-8'):
            if x.strip(): rows.append(json.loads(x))
    out = {}
    for h in ALLOWED_HOSTS:
        mine = [r for r in rows if r.get('profile') == DL_PROFILE and urllib.parse.urlparse(r.get('url', '')).hostname == h]
        st = 'accepted' if any(r.get('status') == 'ok' for r in mine) else ('refused' if any(r.get('status') == 'refused' for r in mine) else 'not requested yet')
        out[h] = dict(status=st, requests=len(mine), v011_note=DL_V011_IDENTITY_NOTE.get(h))
    return out

class dl_fixture:
    """tests only: dl() may talk plain http to `hosts` (a local fixture server on 127.0.0.1, never through a proxy), with its cache and
    log in `root` (under cache/tmp); every other host keeps the allow-list and the https rule"""
    def __init__(self, root, hosts=('127.0.0.1',)):
        self.root = root; self.hosts = tuple(hosts)
    def __enter__(self):
        global DLCACHE, DL_LOG
        self.old = (DLCACHE, DL_LOG, dict(_DL_FIXTURE), _DL_BYTES[0])
        DLCACHE = os.path.join(self.root, 'dl'); DL_LOG = os.path.join(self.root, 'downloads.jsonl'); os.makedirs(DLCACHE, exist_ok=True)
        for h in self.hosts: _DL_FIXTURE[h] = True
        return self
    def __exit__(self, *exc):
        global DLCACHE, DL_LOG
        DLCACHE, DL_LOG, fx, _DL_BYTES[0] = self.old; _DL_FIXTURE.clear(); _DL_FIXTURE.update(fx)
        return False

# ------------------------------------------------------------------ 2. loaders of 2.1
_STORE = None
_GS = {}

def _guarded_store_class():
    """the S3 guard around the snapshot's histstore.Store (D-V12-L2-1 item 4; the comment of 'the S3 guard' above names what found it),
    as a subclass, so that Store.frame's own reads of the minutes, of the bar table and of the store's last minute pass through the
    guard too. Without an open vault (s3_open):
      m1, alt        a day range needs an end at or before S3's first day (s3_days), checked before the query;
      bars, one      the last candle of the range must end at or before 2025-12-09 00:00 (a week, month or year candle that holds
                     S3 minutes is refused: end the range at the last whole candle before S3);
      last_min       refused when the store's last day lies in or after S3 (it unpacks that day block);
      frame          the window is checked like m1's; Store.frame asks for the store's last minute only to bound its last block and
                     to mark candles done, and for a window that ends more than three days (the longest candle built from minutes)
                     before the store's last day that value changes nothing, so it is answered from the store's day index, without
                     unpacking a block (the R3 verifier's finding: K8 and L2-20c read the last minute's stamp of the 2026-12-09
                     block through Store.frame); a window too close to a last day inside S3 is refused;
      m1_minute      one stored minute by its stamp, for the engine's daily clock (daily_close): up to the one stamped 2025-12-09
                     00:00, which closes engine day 2025-12-08;
      verify, stats, export   read every row: refused.
    Metadata (span, alt_span, meta, first_min, daily_closes: the closes before 2011-08-18) passes. With an open vault every method is
    the snapshot's own."""
    H = snap('histstore')
    if _GS.get('H') is H: return _GS['cls']
    TF = snap('tf28'); LIM = S3_DAY * 1440
    def closed(st):
        """no vault is open for this store file: none at all, or only a synthetic opening while the file is not a fixture (the bot's real
        store, or any store file outside cache/tmp: s3_allowed)"""
        return not s3_allowed(st.path)
    def refuse(what, why):
        raise S3Refused(f"{what}: {why} (S3 starts 2025-12-09): end before S3, or register the batch's vault opening and call lib.s3_open('<batch>') (PREREG-2 2.9, D-V12-L2-1)")
    def whole(st, what):
        if closed(st): refuse(f'Store.{what}', 'it reads every stored row')
    def days(st, what, day0, day1):
        if closed(st) and (day1 is None or int(day1) > S3_DAY):
            refuse(what, f"days [{day0}, {day1}) " + ('have no end' if day1 is None else f'reach S3 (first S3 day {S3_DAY})'))

    class GuardedStore(H.Store):
        s3_guard = True

        def s3_closed(self):
            """True when this store answers no request into S3 (no vault open for it)"""
            return closed(self)

        def m1(self, day0=None, day1=None, check=None):
            days(self, 'Store.m1', day0, day1); return H.Store.m1(self, day0, day1, check)

        def alt(self, src, day0=None, day1=None):
            days(self, f'Store.alt({src})', day0, day1); return H.Store.alt(self, src, day0, day1)

        def m1_minute(self, em):
            """the one stored minute stamped em (epoch minutes) as m1 arrays (empty when the store does not hold it)"""
            em = int(em)
            if closed(self) and em > LIM: refuse('Store.m1_minute', f'minute {em} lies in S3')
            M = H.Store.m1(self, em // 1440, em // 1440 + 1); k = np.asarray(M['em'], np.int64) == em
            return {c: np.asarray(v)[k] for c, v in M.items()}

        def bars(self, name, t_from=None, t_to=None, limit=5000, done_only=False, tail=False):
            if closed(self):
                nm = TF.name_of(name)
                if t_to is None: refuse(f'Store.bars({nm})', 'the range has no end')
                k = int(TF.cid(np.array([int(t_to) - 1]), nm)[0]); end = int(TF.bounds(nm, np.array([k]))[1][0])
                if end > LIM: refuse(f'Store.bars({nm})', f'the last candle of the range ends at minute {end}, so it holds S3 minutes')
            return H.Store.bars(self, name, t_from, t_to, limit, done_only, tail)

        def one(self, name, cid):
            if closed(self):
                nm = TF.name_of(name)
                if int(TF.bounds(nm, np.array([int(cid)]))[1][0]) > LIM: refuse(f'Store.one({nm})', 'the candle holds S3 minutes')
            return H.Store.one(self, name, cid)

        def last_min(self):
            b = getattr(self.tl, 's3_last_bound', None)
            if b is not None: return b
            if closed(self):
                d1 = self.span().get('day1')
                if d1 is not None and int(d1) >= S3_DAY: refuse('Store.last_min', "the store's last day block lies in or after S3")
            return H.Store.last_min(self)

        def frame(self, name, day0=None, day1=None, done_only=True, cols=None):
            if not closed(self): return H.Store.frame(self, name, day0, day1, done_only=done_only, cols=cols)
            days(self, f'Store.frame({name})', day0, day1)
            nm = TF.name_of(name); sp = self.span()
            if sp['days'] and int(sp['day1']) >= S3_DAY:
                b = min(int(day1), int(sp['day1']) + 1)
                if nm not in H.HIGH and nm != '1d' and b + 3 > int(sp['day1']):
                    refuse(f'Store.frame({nm})', "the window ends within three days of the store's last day, which lies in S3, so the store's last minute would decide its last candles")
                self.tl.s3_last_bound = (int(sp['day1']) + 1) * 1440 - 1        # the end of the last stored day, from the day index alone
            try: return H.Store.frame(self, name, day0, day1, done_only=done_only, cols=cols)
            finally: self.tl.s3_last_bound = None

        def verify(self, *a, **k): whole(self, 'verify'); return H.Store.verify(self, *a, **k)
        def stats(self): whole(self, 'stats'); return H.Store.stats(self)
        def export(self, *a, **k): whole(self, 'export'); return H.Store.export(self, *a, **k)

    _GS['H'] = H; _GS['cls'] = GuardedStore
    return GuardedStore

def guarded_store(path, ro=True):
    """a minute store file (the snapshot's histstore.Store, read-only by default) behind the S3 guard (_guarded_store_class)"""
    return _guarded_store_class()(path, ro=ro)

def store():
    global _STORE
    if _STORE is None:
        H = snap('histstore'); _STORE = guarded_store(H.path_of(ROOT))
    return _STORE

def _day(x):
    """the store's day number of a date: an int passes through; anything else is read by T() (tz-naive = UTC, tz-aware converted to
    UTC) and floored to its UTC day. V0.12 fix (D-D2-10; systemic time-unit fix): V0.11 dropped a time zone without converting it, so
    a tz-aware non-UTC date gave its local day, and divided the nanosecond value by hand"""
    if x is None: return None
    if isinstance(x, (int, np.integer)): return int(x)
    return int(epoch_day(T(x)))

def minutes(day0=None, day1=None, frame=True):
    """Bitstamp minutes [day0, day1) from Store.m1(): o h l c, volume in BTC, flag (0 traded, 1 zero-volume, 2 repaired, 3 live).
    Flag-1 minutes are kept for prices; trade-based features must drop them (2.1). Port of goal_research/vol_core/common.py::minutes."""
    M = store().m1(_day(day0), _day(day1))
    if not frame: return M
    idx = pd.to_datetime(M['em'].astype('int64') * 60, unit='s', utc=True)
    m = pd.DataFrame({'open': M['o'].astype('float64'), 'high': M['h'].astype('float64'), 'low': M['l'].astype('float64'), 'close': M['c'].astype('float64'),
                      'volume': M['vs'].astype('float64') / 1e8, 'flag': M['flag'].astype('int8')}, index=idx)
    return m[~m.index.duplicated(keep='last')].sort_index()

def _alt_frame(src, day0=None, day1=None):
    A = store().alt(src, _day(day0), _day(day1))
    idx = pd.to_datetime(A['em'].astype('int64') * 60, unit='s', utc=True)
    return pd.DataFrame({'open': A['o'], 'high': A['h'], 'low': A['l'], 'close': A['c'], 'volume': A['vs'].astype('float64') / 1e8}, index=idx)

def binance_minutes(day0=None, day1=None):
    """Binance BTCUSDT 1-minute OHLC + volume, 2017-08-17 to 2026-11-30 (Store.alt('binance'))"""
    return _alt_frame('binance', day0, day1)

QUOTE_COLS = ('bid', 'ask', 'mid', 'half_spread', 'stale_min')

def quotes_frame(b, a):
    """the cex_quotes frame from a bid and an ask minute frame (each with a 'close' column on a UTC minute index of any resolution).
    V0.12 fixes: staleness from epoch minutes through the time-unit helper (V0.11 deviation D-D3-9: V0.11 divided the raw integer index
    by a nanosecond constant, so under pandas 3's seconds index every row had staleness 0; b_D3_fix1.stale_minutes was the corrected
    copy); an empty range returns an empty frame with the columns (V0.11 deviation D-D9-10: V0.11 raised on an empty range)."""
    j = b[['close']].rename(columns={'close': 'bid'}).join(a[['close']].rename(columns={'close': 'ask'}), how='inner')
    if not len(j):
        return pd.DataFrame({c: pd.Series(dtype='float64') for c in QUOTE_COLS}, index=pd.DatetimeIndex([], tz='UTC').as_unit('s'))
    j['mid'] = (j.bid + j.ask) / 2; j['half_spread'] = (j.ask - j.bid) / 2 / j.mid
    ch = (j.bid.diff() != 0) | (j.ask.diff() != 0); ch.iloc[0] = True
    em = epoch_min(j.index); last = pd.Series(np.where(ch.values, em, np.nan)).ffill().values
    j['stale_min'] = em - last
    return j

def cex_quotes(day0=None, day1=None):
    """CEX.IO best bid and ask by minute (2024-09-30 to 2026-12-09): bid, ask (minute closes), mid, half-spread (fraction of mid) and
    staleness (minutes since the last change of either side). Port of goal_research/zero_fee_edge/load.py::cex. A range without
    quotes (for example before 2024-09-30) gives an empty frame with the columns (V0.12, D-D9-10)."""
    return quotes_frame(_alt_frame('cex_bid', day0, day1), _alt_frame('cex_ask', day0, day1))

def daily_closes_ext():
    """daily closes before the minutes begin (Coin Metrics), 2010-07-18 to 2011-08-17 (table ext_d1)"""
    d, c = store().daily_closes()
    return pd.Series(c, index=pd.to_datetime(d * 86400, unit='s', utc=True), name='close')

def frame(name, day0=None, day1=None, cols=None):
    return store().frame(name, _day(day0), _day(day1), cols=cols)

# ---- the 28-frame loader and the phase grids (L2-20; PREREG-2 2.2, 2.7 F7, K8; tf28.md 3.1, 4.4, TF-0.7)
# V0.12 (L2-20; carry.md 2.3: P 2.1 lists Store.frame(name) for the 27 derived frames, but no lib loader built frames through
# tf28.resample or checked the merge identity): frame28 builds any of the 28 frames from Store.m1 through the snapshot's tf28 (resample,
# fill_empty, merge) with Store.frame's block construction, and prints n_eff and sample_verdict per window; phase_grid builds a frame's
# candles on any offset of the phase grid of 2.2 with tf28.group. At offset 0 both equal the stored candles field by field (K8).
FRAME_COLS = ('cid', 't0', 't1', 'o', 'h', 'l', 'c', 'vs', 'n', 'n_trade', 'n_exp', 'done', 'ih', 'il', 'tie', 'lbh', 'hbl', 'dd_in', 'ru_in')   # histstore.COLS
FRAME_INTS = ('cid', 't0', 't1', 'vs', 'n', 'n_trade', 'n_exp', 'done', 'ih', 'il', 'tie')                                   # histstore.INTS
# the phase grid (PREREG-2 2.2; tf28.md 3.1): 1-minute steps for 5m, 5-minute steps up to 1h, hourly steps from 2h to 1d, daily steps
# for 2d-3w; 1m, the months and the years have one phase (calendar candles only)
PHASE_STEP_MIN = {'5m': 1, '10m': 5, '15m': 5, '30m': 5, '1h': 5, '2h': 60, '3h': 60, '4h': 60, '6h': 60, '10h': 60, '12h': 60, '1d': 60,
                  '2d': 1440, '3d': 1440, '1w': 1440, '2w': 1440, '3w': 1440}
S1I = (T('2018-01-01'), T('2021-12-31'))           # 2.3: the first window of intraday, frame and harvest entries
S1E = (T('2014-01-01'), T('2017-12-31'))           # 2.3: the kill-only replication window of OHLC-only endpoints of 1h and longer
FRAME_WINDOWS = dict(S0=S0, S1=S1, S1i=S1I, S1e=S1E, S2=S2, S3=S3)
VERDICT_EN = {'נמדד': 'measured', 'מדווח בלבד': 'descriptive', 'לא הוכרע': 'undecided'}   # tf28.sample_verdict's labels (2.7 F7)

def _store_minute_span(st, need_last=True):
    """(first stored minute, last stored minute) in epoch minutes; the last only when need_last (the real store reads its last day
    block for it); (None, None) for an empty store"""
    if hasattr(st, 'first_min') and hasattr(st, 'last_min'):
        f = st.first_min()
        return f, (st.last_min() if need_last and f is not None else None)
    M = st.m1(None, None); em = np.asarray(M['em'], np.int64)
    return (int(em[0]), int(em[-1])) if len(em) else (None, None)

def _store_last_day(st):
    """the last stored day from the store's index (metadata only, no day block read); None when the store cannot tell"""
    if hasattr(st, 'span'):
        d = st.span().get('day1'); return None if d is None else int(d)
    return None

def _frame_name(name):
    TF = snap('tf28'); nm = TF.name_of(name)
    if nm is None: raise ValueError(f'not one of the 28 frames: {name!r}')
    return TF, nm

def _canon_rows(r, done):
    """the rows as histstore.COLS with the store's column types (histstore.INTS int64, the rest float64), done as given"""
    out = {}
    for k in FRAME_COLS:
        v = done if k == 'done' else r[k]
        out[k] = np.ascontiguousarray(v, np.int64 if k in FRAME_INTS else np.float64)
    return out

def _complete(t0, t1, a, b, first, last):
    """done: the candle is complete inside the window [a, b) (days) as far as the store holds minutes, and closed in the store"""
    ok = (np.asarray(t1) <= b * 1440) & ((np.asarray(t0) >= a * 1440) | (first >= a * 1440))
    if last is not None: ok &= np.asarray(t1) <= last + 1
    return ok.astype(np.int64)

def _window_days(day0, day1, st):
    """the window [day0, day1) of frame28 and phase_grid as store day numbers, with the store's first minute and, only when the window
    reaches the store's last day, its last minute. V0.12 (L2 fix round of R3; D-V12-L2-1 item 4; the R3 verifier's finding): on a
    guarded store (the real one) a call without an end day, or with an end inside S3, is refused before any query unless a vault is
    open (s3_days): V0.12's first version read the whole store, S3 included, when called without a window."""
    a = _day(day0); b = _day(day1); ld = _store_last_day(st)
    if getattr(st, 's3_guard', False) and st.s3_closed() and (b is None or b > S3_DAY):
        raise S3Refused(f"frame28 / phase_grid: days [{a}, {b}) " + ('have no end' if b is None else 'reach S3') + f" (S3 starts at day {S3_DAY}, 2025-12-09): end the "
                        "window at or before 2025-12-09, or register the batch's vault opening and call lib.s3_open('<batch>') (PREREG-2 2.9, D-V12-L2-1)")
    need_last = b is None or ld is None or b > ld                    # the store's last minute matters only when the window reaches it
    first, last = _store_minute_span(st, need_last)
    if first is None: return None
    if a is None: a = first // 1440
    if b is None: b = last // 1440 + 1
    return a, b, first, last

def _prev_close(st, a, first):
    """the close of the last stored minute before day a (None when the store holds none): the close that an empty candle at the start
    of a window carries (tf28.fill_empty's prev_close). Read backwards in growing day ranges, never before the first stored minute."""
    if first is None or a * 1440 <= first: return None
    lo = first // 1440; y = a; w = 1
    while y > lo:
        x = max(lo, y - w); c = np.asarray(st.m1(x, y)['c'])
        if len(c): return float(c[-1])
        y = x; w = min(w * 4, 360)
    return None

def _frame_low(TF, st, nm, a, b, first, last):
    """Store.frame's construction for the frames built from minutes (1m .. 3d): blocks of histstore.BLOCK_DAYS days, each resampled
    with tf28.resample and its empty candles filled with tf28.fill_empty (the previous block's last close carried), here from day a
    (Store.frame widens a down to a 30-day block). V0.12 (L2-20, L2 fix round of R3; the R3 verifier's finding, no V0.11 deviation:
    V0.11 had no such loader): when the window starts inside a minute gap, the candles without a minute at its start are filled with
    the close of the last stored minute before the window (_prev_close), as Store.frame fills them from its wider first block and as
    the bar table stores them; the first version passed no previous close to the first block and so dropped them."""
    H = snap('histstore'); parts = []; pc = None; x = a
    while x < b:
        y = min((x // H.BLOCK_DAYS + 1) * H.BLOCK_DAYS, b); M = st.m1(x, y)
        end_min = (y * 1440 if last is None else min(y * 1440, last + 1)) - 1
        if nm == '1m': r = TF.minute_rows(M['em'], M['o'], M['h'], M['l'], M['c'], M['vs'], M['flag'])
        else:
            r = TF.resample(M['em'], M['o'], M['h'], M['l'], M['c'], M['vs'], nm, M['flag']); k_from = int(TF.cid(np.array([x * 1440]), nm)[0])
            if pc is None and (not len(r['cid']) or int(r['cid'][0]) > k_from): pc = _prev_close(st, x, first)   # the block starts inside a gap
            r = TF.fill_empty(r, nm, prev_close=pc, k_from=k_from, k_to=int(TF.cid(np.array([end_min]), nm)[0]) if end_min >= x * 1440 else None)
        if len(r['cid']): pc = float(r['c'][-1]); parts.append(r)
        x = y
    if not parts: return None
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}

def _frame_high(TF, st, nm, a, b, first, last):
    """the frames from a week up for the days [a, b): tf28.merge of the 1d candles (as histstore.derive builds them), with the candles
    that hold no minute filled (tf28.fill_empty) from the candle that holds day a to the one that holds the window's last minute, so
    a window that starts or ends inside a gap of whole candles holds them as the bar table does (L2 fix round of R3, as _frame_low)"""
    d1 = _frame_low(TF, st, '1d', a, b, first, last)
    if d1 is None: return None
    r = TF.merge(d1, nm); end_min = (b * 1440 if last is None else min(b * 1440, last + 1)) - 1
    k_from = int(TF.cid(np.array([a * 1440]), nm)[0]); pc = None
    if not len(r['cid']) or int(r['cid'][0]) > k_from: pc = _prev_close(st, a, first)
    return TF.fill_empty(r, nm, prev_close=pc, k_from=k_from, k_to=int(TF.cid(np.array([end_min]), nm)[0]) if end_min >= a * 1440 else None)

def frame28_windows(name, rows, day0, day1, first=None, last=None):
    """per window of FRAME_WINDOWS that meets [day0, day1): the span in minutes (the window, the request and the stored minutes
    intersected), tf28.n_eff of that span, tf28.sample_verdict (and its English label, 2.7 F7) and the complete candles of `rows`
    that lie inside the window"""
    TF, nm = _frame_name(name); a, b = _day(day0), _day(day1); out = []
    for w, (w0, w1) in FRAME_WINDOWS.items():
        s = max(epoch_min(w0), a * 1440, first if first is not None else -2 ** 62); e = min(epoch_min(w1) + 1440, b * 1440, last + 1 if last is not None else 2 ** 62)
        if e <= s: continue
        ne = TF.n_eff(e - s, nm); v = TF.sample_verdict(ne)
        k = (rows['t0'] >= epoch_min(w0)) & (rows['t1'] <= epoch_min(w1) + 1440) & (rows['done'] == 1) if rows is not None and len(rows['t0']) else np.zeros(0, bool)
        out.append(dict(window=w, start=str(w0.date()), end=str(w1.date()), span_min=int(e - s), n_eff=float(ne), verdict=v, verdict_en=VERDICT_EN.get(v, v), candles=int(np.sum(k))))
    return out

def frame28(name, day0=None, day1=None, done_only=True, log=print):
    """the candles of one of the 28 frames for the days [day0, day1) (day numbers, dates or time stamps of any resolution; tz-naive = UTC),
    from Store.m1 through the snapshot's tf28 (L2-20): frames up to 3 days by tf28.resample block by block (Store.frame's construction,
    empty candles filled by tf28.fill_empty), the frames from a week up by tf28.merge of the 1d candles (as histstore.derive builds them).
    Returns histstore.COLS as arrays with the store's column types. done = 1 only for a candle complete inside [day0, day1) and closed in
    the store (a candle cut by the window, or holding minutes before day0, has done = 0); done_only drops the others. Prints n_eff and
    sample_verdict per window (frame28_windows; also kept in frame28.windows). A candle without any minute is a row with n = 0 at the
    close before it, also at the start of a window that begins inside a minute gap (_frame_low). On the real store a call without an
    end day, or with an end inside S3, raises S3Refused unless a vault is open (the S3 guard, _window_days)."""
    TF, nm = _frame_name(name); H = snap('histstore'); st = store()
    w = _window_days(day0, day1, st)
    if w is None: return {k: np.empty(0, np.int64 if k in FRAME_INTS else np.float64) for k in FRAME_COLS}
    a, b, first, last = w
    if nm in H.HIGH: r = _frame_high(TF, st, nm, a, b, first, last)
    else: r = _frame_low(TF, st, nm, a, b, first, last)
    if r is None or not len(r['cid']): rows = {k: np.empty(0, np.int64 if k in FRAME_INTS else np.float64) for k in FRAME_COLS}
    else:
        rows = _canon_rows(r, _complete(r['t0'], r['t1'], a, b, first, last))
        if done_only: m = rows['done'] == 1; rows = {k: v[m] for k, v in rows.items()}
    frame28.windows = frame28_windows(nm, rows, a, b, first, last)
    if log:
        for x in frame28.windows:
            log(f"[frame28] {nm} {x['window']} {x['start']}..{x['end']}: n_eff {x['n_eff']:,.1f} ({x['verdict_en']}); complete candles in the window {x['candles']:,}")
    return rows

def phase_offsets(name):
    """the offsets (minutes) of a frame's phase grid (2.2): 0, step, 2 step, ... below the frame's length; (0,) for 1m and the calendar frames"""
    TF, nm = _frame_name(name); step = PHASE_STEP_MIN.get(nm)
    return (0,) if step is None else tuple(range(0, int(TF.LEN_MIN[nm]), step))

def phase_key(em, name, offset=0):
    """the candle key of each minute (epoch minutes) on the phase grid of `name` shifted by `offset` minutes: (em - offset) // L for the
    minute and day frames (counted from the epoch, as tf28.cid), (em + 3 days - offset) // L for the week frames (weeks start on Monday,
    as tf28.cid); months and years have one phase (tf28.cid). Offset 0 gives tf28.cid exactly."""
    TF, nm = _frame_name(name); kd = TF.kind(nm); em = np.asarray(em, np.int64); L = int(TF.LEN_MIN[nm])
    if offset not in phase_offsets(nm): raise ValueError(f'offset {offset} is not on the phase grid of {nm} (2.2)')
    if kd in ('min', 'day'): return (em - offset) // L
    if kd == 'week': return (em + 3 * 1440 - offset) // L
    return TF.cid(em, nm)

def phase_bounds(name, k, offset=0):
    """the open minute and the end minute (exclusive) of candle k of the phase grid (the inverse of phase_key)"""
    TF, nm = _frame_name(name); kd = TF.kind(nm); k = np.asarray(k, np.int64); L = int(TF.LEN_MIN[nm])
    if kd in ('min', 'day'): t0 = k * L + offset
    elif kd == 'week': t0 = k * L - 3 * 1440 + offset
    else: return TF.bounds(nm, k)
    return t0, t0 + L

def phase_grid(name, offset=0, day0=None, day1=None, done_only=True):
    """the candles of `name` on the phase grid shifted by `offset` minutes (2.2, tf28.md 4.4), for the days [day0, day1): tf28.group
    of the minutes (frames up to 3 days, in blocks that start on the grid) or of the 1d candles (the week, month and year frames, whose
    offsets are whole days) under phase_key. histstore.COLS with the store's column types; cid is the phase key; done as frame28;
    a candle without any minute is absent (offset 0 is checked against the stored candles, which hold none, K8)."""
    TF, nm = _frame_name(name); H = snap('histstore'); st = store(); L = int(TF.LEN_MIN[nm])
    w = _window_days(day0, day1, st)
    empty = {k: np.empty(0, np.int64 if k in FRAME_INTS else np.float64) for k in FRAME_COLS}
    if w is None: return empty
    a, b, first, last = w; phase_key(np.zeros(1, np.int64), nm, offset)          # validates the offset
    parts = []
    if nm in H.HIGH:
        d1 = _frame_low(TF, st, '1d', a, b, first, last)
        if d1 is not None:
            k = phase_key(d1['t0'], nm, offset); g = TF.group(d1, k); parts.append(g)
    else:
        s = int(phase_bounds(nm, phase_key(np.array([a * 1440]), nm, offset), offset)[0][0])     # the start of the candle that holds day a
        while s < b * 1440:
            e = s + max(1, (H.BLOCK_DAYS * 1440) // L) * L                    # a block of whole candles of the grid
            e = min(e, int(phase_bounds(nm, phase_key(np.array([b * 1440 - 1]), nm, offset), offset)[1][0]))
            M = st.m1(max(s // 1440, a), min(-(-e // 1440), b)); em = np.asarray(M['em'], np.int64); m = (em >= s) & (em < e)
            if m.any():
                R = TF.minute_rows(em[m], M['o'][m], M['h'][m], M['l'][m], M['c'][m], M['vs'][m], M['flag'][m])
                parts.append(TF.group(R, phase_key(R['t0'], nm, offset)))
            s = e
    parts = [p for p in parts if len(p['k'])]
    if not parts: return empty
    g = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
    t0, t1 = phase_bounds(nm, g['k'], offset)
    r = dict(g, cid=g['k'], t0=np.asarray(t0, np.int64), t1=np.asarray(t1, np.int64)); r['n_exp'] = r['t1'] - r['t0']
    rows = _canon_rows(r, _complete(r['t0'], r['t1'], a, b, first, last))
    if done_only: m = rows['done'] == 1; rows = {k: v[m] for k, v in rows.items()}
    return rows

def cm(lag_days=1, path=None):
    """frozen/cm_btc.csv (Coin Metrics community daily) with every column shifted by lag_days (a value of day D is first used on D+lag);
    the AssetCompletionTime column is kept unshifted beside it for the point-in-time audit"""
    p = path or os.path.join(FROZEN, 'cm_btc.csv'); d = pd.read_csv(p, low_memory=False)
    d['time'] = pd.to_datetime(d['time'], utc=True); d = d.set_index('time').sort_index()
    d = s3_cut(d, 'cm', src=(p,))                      # S3 guard: the file runs to 2026-05-23; its S3 rows are cut before anything is computed
    act = d['AssetCompletionTime'] if 'AssetCompletionTime' in d.columns else None
    x = d.drop(columns=[c for c in ('AssetCompletionTime',) if c in d.columns]).apply(pd.to_numeric, errors='coerce')
    x = x.shift(lag_days, freq='D') if lag_days else x
    if act is not None: x['AssetCompletionTime_raw'] = act.reindex(x.index)
    return s3_cut(x, 'cm', src=(p,))                   # and the lagged rows indexed inside S3 (the value of 2025-12-08, first used on 2025-12-09)

def rf():
    p = os.path.join(FROZEN, 'rf_daily.csv'); d = pd.read_csv(p)
    d = s3_cut(d.set_index(pd.to_datetime(d[d.columns[0]], utc=True)), 'rf', src=(p,))       # S3 guard: cut before anything is computed
    s = pd.Series(pd.to_numeric(d[d.columns[1]], errors='coerce').values, index=d.index)
    return s.sort_index()

def _zip_rows(path, header=True):
    z = zipfile.ZipFile(path); raw = z.read(z.namelist()[0])
    return pd.read_csv(io.BytesIO(raw), header=0 if header else None)

def _files_before_s3(names, src=()):
    """the S3 guard for a folder of files named by month (...-YYYY-MM.zip) or day (...-YYYY-MM-DD.zip): unless s3_allowed(*src) (src: the
    folder and its files, _folder_src) the files whose whole period lies in S3 (a month after 2025-12, a day from 2025-12-09) are not
    opened at all; the file of 2025-12 is, and its rows are cut by the loader (s3_cut). A name without such a date is kept (its rows are
    cut the same way)."""
    import re
    if s3_allowed(*src): return sorted(names)
    out = []
    for f in sorted(names):
        m = re.search(r'(\d{4})-(\d{2})(?:-(\d{2}))?\.[A-Za-z0-9]+$', f)
        if m and (int(m.group(1)), int(m.group(2)), int(m.group(3) or 1)) >= (S3[0].year, S3[0].month, S3[0].day if m.group(3) else 32): continue
        out.append(f)
    return out

def _folder_src(d):
    """what a loader of a whole folder names to the S3 guard: the folder and every file in it, so that a file linked into a fixture
    folder from the real data counts as real (s3_allowed follows symbolic links)"""
    return (d, *(os.path.join(d, f) for f in os.listdir(d)))

def funding():
    """Binance BTCUSDT funding (data/research_cache/funding, 2020-01 onward): t (UTC), rate per interval, interval hours. S3 guard:
    without an open vault the files of S3 months are not opened and the rows from 2025-12-09 are cut before anything is computed."""
    d = os.path.join(ROOT, 'data/research_cache/funding'); parts = []; src = _folder_src(d)
    for f in _files_before_s3(os.listdir(d), src):
        x = _zip_rows(os.path.join(d, f))
        parts.append(pd.DataFrame({'t': x.calc_time.astype('int64'), 'rate': x.last_funding_rate.astype(float), 'interval_h': x.funding_interval_hours.astype(float)}))
    x = pd.concat(parts)
    if not s3_allowed(*src): x = x[x.t < epoch_ms(S3[0])]          # the S3 rows of the 2025-12 file, cut before anything is computed
    x = x.drop_duplicates('t').sort_values('t')
    x.index = pd.to_datetime(x.t, unit='ms', utc=True); return x

def funding_daily():
    """daily sums of the funding rate by UTC date (the frozen engine's load_funding convention)"""
    f = funding(); return f.rate.resample('1D').sum()

def metrics():
    """Binance BTCUSDT 5-minute metrics rows (open interest, long/short ratios), 2020-09 onward"""
    d = os.path.join(ROOT, 'data/research_cache/metrics'); parts = []; src = _folder_src(d)
    for f in _files_before_s3(os.listdir(d), src):     # S3 guard: the daily files from 2025-12-09 are not opened without an open vault
        try: parts.append(_zip_rows(os.path.join(d, f)))
        except Exception: pass
    x = pd.concat(parts, ignore_index=True)
    x['t'] = pd.to_datetime(x.create_time, utc=True); x = s3_cut(x.set_index('t'), 'metrics', src=src)
    x = x[~x.index.duplicated(keep='first')].sort_index()
    return x.drop(columns=['create_time'])

KLINE_COLS = ['open_time', 'open', 'high', 'low', 'close', 'volume', 'close_time', 'quote_volume', 'trades', 'taker_buy_base', 'taker_buy_quote', 'ignore']

def _klines_frame(rows):
    x = rows.copy(); x.columns = KLINE_COLS[:x.shape[1]]
    x = x[pd.to_numeric(x.open_time, errors='coerce').notna()].astype({'open_time': 'int64'})
    ot = x.open_time.values; ot = np.where(ot > 10 ** 14, ot // 1000, ot)      # microsecond stamps (2025+ spot files) -> ms
    x.index = pd.to_datetime(ot, unit='ms', utc=True)
    for c in KLINE_COLS[1:6] + KLINE_COLS[7:11]:
        if c in x: x[c] = pd.to_numeric(x[c], errors='coerce')
    return x.drop(columns=[c for c in ('open_time', 'close_time', 'ignore') if c in x]).sort_index()

def premium():
    """Binance BTCUSDT premium-index daily klines (data/research_cache/premium, 2020 onward)"""
    d = os.path.join(ROOT, 'data/research_cache/premium'); parts = []; src = _folder_src(d)
    for f in _files_before_s3(os.listdir(d), src): parts.append(_zip_rows(os.path.join(d, f), header=False))    # S3 guard: no file of an S3 month
    x = s3_cut(_klines_frame(pd.concat(parts, ignore_index=True)), 'premium', src=src); return x[~x.index.duplicated(keep='last')]

# ---- downloads (L.2): binance klines, quarterly futures, BVOL, DVOL, FRED, CEX.IO trades, venue funding
def _months(start, end):
    # V0.12 (L2-12; V0.11 deviation D-D2-10's class): a tz-aware date is converted to UTC before its month is read (V0.11 dropped the zone
    # and read the local month); tz-naive dates are unchanged
    a = T(start).tz_localize(None).to_period('M'); b = T(end).tz_localize(None).to_period('M')
    return [str(p) for p in pd.period_range(a, b, freq='M')]

def _dl_end(end, what, exclusive=False):
    """the end of a download loader (S3 guard): `end` when given (s3_end: refused inside S3 without an open vault); when not given,
    the last day before S3 (2025-12-08; as an exclusive stamp 2025-12-09 00:00), or V0.11's default 2025-12-31 with an open vault. The
    loaders name the download cache (DLCACHE) to the guard here, and every file dl() returned when they cut the rows (s3_cut)."""
    if end is None and s3_allowed(DLCACHE): return T(V011_DL_END)
    return s3_end(end, what, exclusive, src=(DLCACHE,))

def binance_klines(symbol, interval='1d', market='spot', start='2017-08-01', end=None, allow_missing=True):
    """monthly zips from data.binance.vision (market: spot, futures/um, futures/cm); keeps number of trades and taker-buy volume.
    Returns the frame with an `asset_id` column: a symbol whose klines have a gap of >= 30 days, or whose price moves by > 90% across a
    gap, starts a new asset id (B10 shared). Missing months are skipped (the symbol may not exist yet). S3 guard: end defaults to
    2025-12-08 (_dl_end) and the rows from 2025-12-09 (the rest of the 2025-12 file) are cut before the asset ids are computed."""
    end = _dl_end(end, 'binance_klines')
    base = {'spot': 'https://data.binance.vision/data/spot/monthly/klines', 'futures/um': 'https://data.binance.vision/data/futures/um/monthly/klines',
            'futures/cm': 'https://data.binance.vision/data/futures/cm/monthly/klines'}[market]
    parts = []; got = [DLCACHE]
    for m in _months(start, end):
        url = f'{base}/{symbol}/{interval}/{symbol}-{interval}-{m}.zip'
        try: p = dl(url, name=f'{market.replace("/", "_")}_{symbol}_{interval}_{m}.zip')
        except FileNotFoundError:
            if allow_missing: continue
            raise
        got.append(p); parts.append(_zip_rows(p, header=False))
    if not parts: return pd.DataFrame(columns=KLINE_COLS[1:6] + KLINE_COLS[7:11] + ['asset_id'])
    x = s3_cut(_klines_frame(pd.concat(parts, ignore_index=True)), 'binance_klines', src=got); x = x[~x.index.duplicated(keep='last')]
    return split_assets(x, symbol)

def split_assets(x, symbol):
    """B10 shared: a gap of 30 days or more, or a > 90% price move across a gap, starts a new asset id. V0.12 fix (V0.11 deviations
    D-B1-16 and D-B10-3): the median step is the median gap in days from Timedelta seconds, as b1_crash.split_assets_b1 and
    b10_data.split_assets_b10 did; V0.11 divided the raw integer index by a nanosecond constant, so under pandas 3 (millisecond kline
    index) the step was 1e-06 days, every row counted as a gap and any day above +90% started a new asset id. The empty case no longer
    writes into the caller's frame."""
    if not len(x): x = x.copy(); x['asset_id'] = []; return x
    gap = x.index.to_series().diff().dt.total_seconds().fillna(0) / 86400
    jump = (x.close / x.close.shift(1) - 1).abs().fillna(0)
    step = float(np.median(gap.values[1:])) if len(x) > 2 else 1.
    new = (gap >= 30) | ((gap > 1.5 * step) & (jump > .9))
    x = x.copy(); x['asset_id'] = [f'{symbol}#{k}' for k in new.cumsum().values]; return x

def quarterly_contracts(kind='cm', start='2020-01-01', end='2026-12-31'):
    """quarterly futures enumeration: coin-margined BTCUSD_YYMMDD ('cm') or USDT-margined BTCUSDT_YYMMDD ('um'); expiry = the last Friday
    of Mar/Jun/Sep/Dec at 08:00 UTC. Returns [(symbol, expiry)]"""
    out = []
    for y in range(pd.Timestamp(start).year, pd.Timestamp(end).year + 1):
        for mth in (3, 6, 9, 12):
            d = pd.Timestamp(year=y, month=mth, day=1) + pd.offsets.MonthEnd(0)
            while d.weekday() != 4: d -= pd.Timedelta(days=1)
            exp = T(d.strftime('%Y-%m-%d')) + pd.Timedelta(hours=8)
            if T(start) <= exp <= T(end) + pd.Timedelta(days=200):
                out.append((('BTCUSD_' if kind == 'cm' else 'BTCUSDT_') + d.strftime('%y%m%d'), exp))
    return out

def front_quarter(day, kind='cm', roll_days=7):
    """the front contract by calendar on `day`, rolled 7 days before expiry"""
    day = pd.Timestamp(day); day = day.tz_localize('UTC') if day.tzinfo is None else day
    for s, e in quarterly_contracts(kind, (day - pd.Timedelta(days=200)).strftime('%Y-%m-%d'), (day + pd.Timedelta(days=400)).strftime('%Y-%m-%d')):
        if day < e - pd.Timedelta(days=roll_days): return s, e
    return None, None

def quarterly_klines(kind='cm', interval='1d', start='2020-09-01', end=None):
    """daily klines of every quarterly contract alive in [start, end] (lib enumeration; 2020-09+); end as binance_klines (S3 guard)"""
    out = {}; end = _dl_end(end, 'quarterly_klines')
    for s, e in quarterly_contracts(kind, start, end):
        if e < T(start): continue
        x = binance_klines(s, interval, 'futures/cm' if kind == 'cm' else 'futures/um', (e - pd.Timedelta(days=200)).strftime('%Y-%m-%d'), min(e, T(end)).strftime('%Y-%m-%d'))
        if len(x): out[s] = (e, x)
    return out

def bvol(symbol='BTCBVOLUSDT', start='2023-06-20', end=None):
    """Binance BVOL index files (daily zips of index ticks, data.binance.vision/data/option/daily/BVOLIndex), from 2023-06-20; end as
    binance_klines (S3 guard: no daily file from 2025-12-09 is asked for without an open vault). start and end are UTC days (lib.T)."""
    parts = []; end = _dl_end(end, 'bvol'); got = [DLCACHE]
    for d in pd.date_range(T(start).normalize(), T(end).normalize(), freq='D'):
        ds = d.strftime('%Y-%m-%d'); url = f'https://data.binance.vision/data/option/daily/BVOLIndex/{symbol}/{symbol}-BVOLIndex-{ds}.zip'
        try: p = dl(url, name=f'bvol_{symbol}_{ds}.zip')
        except FileNotFoundError: continue
        got.append(p); parts.append(_zip_rows(p))
    if not parts: return pd.DataFrame()
    x = pd.concat(parts, ignore_index=True)
    tc = [c for c in x.columns if 'time' in c.lower()][0]; x.index = pd.to_datetime(pd.to_numeric(x[tc]), unit='ms', utc=True)
    return s3_cut(x.sort_index(), 'bvol', src=got)

def deribit_dvol(resolution='3600', start='2021-03-24', end=None, currency='BTC'):
    """Deribit public get_volatility_index_data, paged backwards (at most 1,000 rows a call): open/high/low/close of DVOL; end as
    binance_klines (S3 guard; a row stamped 2025-12-09 00:00 or later is cut)"""
    end = _dl_end(end, 'deribit_dvol')
    # V0.12 (time-unit helper: the systemic fix after V0.11 deviations D-B1-16, D-B10-3, D-D3-9, D-D9-10, D-D10-12; V0.11's Timestamp.value arithmetic here was right, so a refactor for the lint)
    a = epoch_ms(T(start)); b = epoch_ms(T(end) + pd.Timedelta(days=1)); rows = {}; end_ = b; got = [DLCACHE]
    for _ in range(2000):
        url = f'https://www.deribit.com/api/v2/public/get_volatility_index_data?currency={currency}&start_timestamp={a}&end_timestamp={end_}&resolution={resolution}'
        p = dl(url); got.append(p); d = json.load(open(p)).get('result', {})
        data = d.get('data') or []
        for r in data: rows[int(r[0])] = r[1:5]
        cont = d.get('continuation')
        if not data or not cont or int(cont) <= a or int(cont) >= end_: break
        end_ = int(cont)
    x = pd.DataFrame.from_dict(rows, orient='index', columns=['open', 'high', 'low', 'close']).sort_index()
    x.index = pd.to_datetime(x.index, unit='ms', utc=True); return s3_cut(x, 'deribit_dvol', src=got)

def fred(series_id):
    """FRED fredgraph.csv?id=... (US closes; used from the next UTC day, 2.1)"""
    p = dl(f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}', name=f'fred_{series_id}.csv')
    x = pd.read_csv(p); dc = x.columns[0]; x.index = pd.to_datetime(x[dc], utc=True); x = s3_cut(x, 'fred', src=(DLCACHE, p))     # S3 guard: the whole-history file is cut
    return pd.to_numeric(x[x.columns[1]], errors='coerce').rename(series_id)

def cex_trades(day0, day1, pair='BTC-USD'):
    """trade.cex.io public trade history (from 2024-10-01): POST get_trade_history paged by time"""
    # V0.12 (time-unit helper: the systemic fix after V0.11 deviations D-B1-16, D-B10-3, D-D3-9, D-D9-10, D-D10-12; V0.11's Timestamp.value arithmetic here was right, so a refactor for the lint; also the nt line below)
    day1 = s3_end(day1, 'cex_trades', exclusive=True, src=(DLCACHE,))      # S3 guard: an exclusive end after 2025-12-09 00:00 is refused without an open vault
    out = {}; t = epoch_ms(T(day0)); t1 = epoch_ms(T(day1)); got = [DLCACHE]
    for _ in range(100000):
        p = dl('https://trade.cex.io/api/spot/rest-public/get_trade_history', post=dict(pair=pair, fromDateISO=pd.Timestamp(t, unit='ms', tz='UTC').isoformat().replace('+00:00', 'Z'), pageSize=1000))
        got.append(p); d = json.load(open(p)); tr = (d.get('data') or {}).get('trades') or []
        if not tr: break
        for x in tr: out[str(x.get('tradeId'))] = x
        nt = max(epoch_ms(T(x['dateISO'])) for x in tr)
        if nt <= t or nt >= t1: break
        t = nt
    x = pd.DataFrame(list(out.values()))
    if len(x): x.index = pd.to_datetime(x.dateISO, utc=True); x = x.sort_index(); x = s3_cut(x[x.index < T(day1)], 'cex_trades', src=got)
    return x

def hl_funding(start='2023-05-12', end=None):
    """Hyperliquid BTC funding history (public info endpoint, POST fundingHistory, paged). Port of extra/short_leg_small_venue/code/dl_funding.py.
    end is exclusive; S3 guard: it defaults to 2025-12-09 00:00 (V0.11's 2025-12-31 with an open vault) and an end inside S3 is refused."""
    end = _dl_end(end, 'hl_funding', exclusive=True)
    # V0.12 (time-unit helper: the systemic fix after V0.11 deviations D-B1-16, D-B10-3, D-D3-9, D-D9-10, D-D10-12; V0.11's Timestamp.value arithmetic here was right, so a refactor for the lint)
    out = {}; t = epoch_ms(T(start)); t1 = epoch_ms(T(end)); got = [DLCACHE]
    for _ in range(10000):
        p = dl('https://api.hyperliquid.xyz/info', post={'type': 'fundingHistory', 'coin': 'BTC', 'startTime': t})
        got.append(p); d = json.load(open(p))
        if not d: break
        for x in d: out[int(x['time'])] = float(x['fundingRate'])
        nt = max(int(x['time']) for x in d) + 1
        if nt <= t or nt >= t1: break
        t = nt
    s = pd.Series(out).sort_index(); s.index = pd.to_datetime(s.index, unit='ms', utc=True); return s3_cut(s[s.index < T(end)], 'hl_funding', src=got)

def kraken_funding(symbol='PF_XBTUSD'):
    """Kraken Futures public historical funding rates (relativeFundingRate per hour)"""
    p = dl(f'https://futures.kraken.com/derivatives/api/v4/historicalfundingrates?symbol={symbol}', name=f'kraken_{symbol}.json')
    r = json.load(open(p)).get('rates', [])
    return s3_cut(pd.Series([x['relativeFundingRate'] for x in r], index=pd.to_datetime([x['timestamp'] for x in r], utc=True)).sort_index(), 'kraken_funding', src=(DLCACHE, p))

def okx_funding(inst='BTC-USDT-SWAP'):
    """OKX public funding-rate history: only about the last 3 months exist, so this never feeds a backtest (2.1)"""
    out = {}; after = ''; got = [DLCACHE]
    for _ in range(40):
        p = dl('https://www.okx.com/api/v5/public/funding-rate-history?instId=' + inst + '&limit=100' + (f'&after={after}' if after else ''))
        got.append(p); d = json.load(open(p)).get('data', [])
        if not d: break
        for x in d: out[int(x['fundingTime'])] = float(x['fundingRate'])
        na = min(int(x['fundingTime']) for x in d)
        if after and na >= int(after): break
        after = str(na)
    s = pd.Series(out).sort_index(); s.index = pd.to_datetime(s.index, unit='ms', utc=True); return s3_cut(s, 'okx_funding', src=got)

def okx_lending(ccy='USDT', pages=1000):
    """OKX public savings lending-rate history (hourly, from 2021-12), paged backwards. Port of extra/short_leg_small_venue/code/dl_okx_lend.py"""
    out = {}; after = ''; got = [DLCACHE]
    for _ in range(pages):
        p = dl(f'https://www.okx.com/api/v5/finance/savings/lending-rate-history?ccy={ccy}&limit=100' + (f'&after={after}' if after else ''))
        got.append(p); d = json.load(open(p)).get('data', [])
        if not d: break
        for x in d: out[int(x['ts'])] = (float(x['rate']), float(x['lendingRate']))
        na = min(int(x['ts']) for x in d)
        if after and na >= int(after): break
        after = str(na)
    x = pd.DataFrame.from_dict(out, orient='index', columns=['rate', 'lendingRate']).sort_index(); x.index = pd.to_datetime(x.index, unit='ms', utc=True)
    return s3_cut(x, 'okx_lending', src=got)           # S3 guard: the history is paged back from today; its rows from 2025-12-09 are cut

# ------------------------------------------------------------------ 3. daily frames (2.2, 2.5)
def _minutes_to_engine_close(end):
    """the stored minutes (m1 arrays) up to and including the one stamped end + 1 day 00:00, the minute whose close is the engine's
    close of day `end` (P 2.2: the minutes stamped D 00:01 .. D+1 00:00 belong to engine day D). For end = 2025-12-08 that minute is
    the one row stamped 2025-12-09 that belongs to S2's last engine day (the S3 guard's engine clock); no other row of that day is
    returned, and the guarded store refuses any later minute."""
    st = store(); d = _day(end) + 1
    M = st.m1(None, d)
    B = st.m1_minute(d * 1440) if hasattr(st, 'm1_minute') else st.m1(d, d + 1)
    k = np.asarray(B['em'], np.int64) == d * 1440
    return {c: np.concatenate([np.asarray(M[c]), np.asarray(B[c])[k]]) for c in M}

def daily_close(kind='engine', day1=None):
    """kind 'engine': the close of the last 5-minute bar of the UTC day in the frozen engine's convention (bars right-closed and
    right-labelled, I['day'] of vol_core/lib.py): the minutes stamped D 00:01 .. D+1 00:00 belong to day D, so the close is that of
    the minute stamped D+1 00:00 (the latest minute of that 5-minute bin that exists). kind 'utc0': the close of the last minute stamped
    on day D (the 00:00 UTC close). Ends at day1 when given. V0.12 (S3 guard; D-V12-L2-1 item 4: V0.11 read every stored minute and
    then cut at LAST_FULL): without day1 it ends at 2025-12-08, the last day before S3 (LAST_FULL with an open vault); a day1 inside S3
    is refused without one; only the minutes up to the end are read, for 'engine' through the one stamped end + 1 day 00:00."""
    end = s3_end(day1, 'daily_close')
    if kind == 'utc0': M = store().m1(None, _day(end) + 1)
    elif kind == 'engine': M = _minutes_to_engine_close(end)
    else: raise ValueError(kind)
    em = M['em'].astype(np.int64); c = M['c'].astype(np.float64)
    if kind == 'utc0':
        d = em // 1440
    else:
        b = (em + 4) // 5 * 5                          # right-closed 5-minute bin label (minutes): a minute stamped hh:m0 is in the bin labelled hh:m0
        d = (b * 60 - 1) // 86400                      # (label - 1 s).floor('D'), as reverse_bot_v3.build
    last = np.r_[d[1:] != d[:-1], True] if len(d) else np.zeros(0, bool)
    s = pd.Series(c[last], index=pd.to_datetime(d[last] * 86400, unit='s', utc=True), name='close')
    return s[s.index <= end]

def rv_cache_name(kind):
    """the cache file of rv1_daily ('rv1') or rv5_daily ('rv5'). S3 guard: a closed process keeps its own file (rv1_s2.csv, rv5_s2.csv),
    which never holds an S3 day, and a process with an open vault the whole-span file (V0.11's rv1.csv, rv5.csv), so neither reads a
    file cut for the other state. Under a synthetic opening the whole-span file is used only in a fixture cache (s3_allowed(CACHE))."""
    return f'{kind}.csv' if s3_allowed(CACHE) else f'{kind}_s2.csv'

def rv1_daily():
    """magnitude.daily_rv (from the snapshot): per UTC day the last close c and rv = sqrt(sum of squared 1-minute log returns), cached
    (rv_cache_name); only complete days: up to 2025-12-08 without an open vault (S3 guard: the store is read up to that day only),
    up to LAST_FULL with one (V0.11's span)"""
    MG = snap('magnitude'); end = s3_end(None, 'rv1_daily', src=(CACHE,)); today = _day(end) + 1
    D = MG.daily_rv(store(), cache_path=os.path.join(CACHE, rv_cache_name('rv1')), today_day=today)
    return D[D.index <= end]

def rv5_daily(day1=None):
    """RV5 of 2.2: per UTC day the sum of squared 5-minute log returns from the minute closes sampled every 5 minutes (the last minute
    of each [hh:m0, hh:m5) bin, carried forward over empty bins; the first return of a day from the previous day's last 5-minute close),
    as a variance. Columns: rv5 (variance), c (last 5-minute close), n5 (bins with a minute)."""
    end = s3_end(day1, 'rv5_daily', src=(CACHE,)); p = os.path.join(CACHE, rv_cache_name('rv5'))      # S3 guard: day1 inside S3 is refused without an open vault
    if os.path.exists(p):
        x = pd.read_csv(p, float_precision='round_trip'); x.index = pd.to_datetime(x.day * 86400, unit='s', utc=True)
        x = x.drop(columns=['day'])
        return x[x.index <= end]
    # V0.12 (S3 guard; V0.11 read every stored minute): the minutes up to the last allowed day only (2025-12-08 without an open vault)
    M = store().m1(None, _day(s3_end(None, 'rv5_daily', src=(CACHE,))) + 1); em = M['em'].astype(np.int64); c = M['c'].astype(np.float64)
    k = em // 5; last = np.r_[k[1:] != k[:-1], True]; kb = k[last]; cb = c[last]
    full = np.arange(kb[0], kb[-1] + 1); cf = pd.Series(cb, index=kb).reindex(full).ffill().values
    has = np.isin(full, kb)
    r = np.r_[np.nan, np.diff(np.log(cf))]; day = full * 5 // 1440
    df = pd.DataFrame(dict(day=day, r2=r ** 2, c=cf, has=has))
    g = df.groupby('day').agg(rv5=('r2', lambda v: np.nansum(v)), c=('c', 'last'), n5=('has', 'sum'))
    g = g.iloc[1:]                                      # the first day has no previous close
    g.reset_index().to_csv(p, index=False, float_format='%.17g')
    g.index = pd.to_datetime(g.index * 86400, unit='s', utc=True)
    return g[g.index <= end]

def closed_pairs(t_refit, origins, horizon, unit='D'):
    """label closure (2.3 rule 2): a boolean mask of the forecast-outcome pairs usable at refit time t_refit. A pair made at origin day o
    (data through the end of o) with horizon H closes at the end of day o + H, known at o + H + 1 day; it is usable iff that is <= the
    refit time, where a refit at the end of day r happens at r + 1 day. So usable iff o + H <= r. Works on day timestamps or integers."""
    o = pd.DatetimeIndex(origins) if not isinstance(origins, (np.ndarray, list)) or (len(origins) and not np.issubdtype(np.asarray(origins).dtype, np.number)) else np.asarray(origins)
    if isinstance(o, pd.DatetimeIndex):
        return np.asarray(o + pd.Timedelta(int(horizon), unit) <= pd.Timestamp(t_refit))
    return np.asarray(o) + horizon <= t_refit

def check_origins(origins, H, window_end, unit='D'):
    """scorer guard (2.3 rule 1): every scored origin must be <= window_end - H; raises otherwise"""
    o = pd.DatetimeIndex(origins); lim = pd.Timestamp(window_end) - pd.Timedelta(int(H), unit)
    if len(o) and o.max() > lim: raise ValueError(f'origin {o.max()} is later than window_end - H = {lim} (2.3 rule 1)')
    return True

def _scored(series, window, H):
    """the part of a per-origin series scored in a window: origins in [window start, window end - H] (guarded as scored(..., key=))"""
    a, b = window; lim = b - pd.Timedelta(int(H), 'D'); s = series[(series.index >= a) & (series.index <= lim)]
    check_origins(s.index, H, b); return s

def _walk_lstsq(Xv, yv, origin_rows, h, refit_rows, min_train, smear):
    """magnitude.walk's level regression (row arithmetic exactly as magnitude.walk: fit on rows [0, i-h), refit every refit_rows rows)"""
    N = len(Xv); pred = np.full(N, np.nan); fac = np.full(N, np.nan); s_ = np.full(N, np.nan); fit_at = np.full(N, -1, np.int64)
    i = min_train; log = []
    while i < N:
        n = i - h
        A = np.c_[np.ones(n), Xv[:n]]; kl = np.isfinite(yv[:n])
        wl = np.linalg.lstsq(A[kl], yv[:n][kl], rcond=None)[0]
        e = yv[:n][kl] - A[kl] @ wl; sm = float(np.mean(np.exp(2 * e))) if smear else 1.; sd = float(np.std(e, ddof=A.shape[1]))
        te = slice(i, min(i + refit_rows, N)); B = np.c_[np.ones(te.stop - te.start), Xv[te]]
        pred[te] = B @ wl; fac[te] = sm; s_[te] = sd; fit_at[te] = i
        log.append(dict(row=i, n=int(kl.sum()), s=sd, smear=sm)); i += refit_rows
    return pred, fac, s_, fit_at, log

def _har_benchmark(h=1, target='rv5', smear=True, cal=True, start=None):
    """the mag_1d_cal spec (magnitude.features(D, cal=True): log rv, log 5- and 22-day means, weekend and Monday terms; least squares on
    the log of the h-day volatility; refit every 90 rows from 730 rows; label-closed by n = i - h; rows from SPEC['start'] = 2016-01-01)
    refitted on `target` ('rv5' or 'rv1'). Returns per origin day: logvol (y-hat), var_unc = exp(2 y-hat) (har5_cal), smear (mean of
    exp(2 e) over the fit's rows), var_bc = var_unc * smear (har5_cal_bc; smear=False gives var_bc = var_unc), s (residual SD of the
    log-vol fit), pred (exp(y-hat), the walk().pred scale), realized (the h-day variance that follows) and fit_row. Port of
    app/magnitude.py::walk (level part), with the Duan correction of PREREG 2.5."""
    MG = snap('magnitude')
    if target == 'rv1': D = rv1_daily()[['c', 'rv']]
    elif target == 'rv5':
        R = rv5_daily(); D = pd.DataFrame(dict(c=R.c, rv=np.sqrt(R.rv5)))
    else: raise ValueError(target)
    D = D[(D.c > 0) & (D.rv > 0)]
    X = MG.features(D, cal); y, thr, now = MG.target(D, h)
    ok = X.notna().all(1) & thr.notna() & (X.index >= T(start or MG.SPEC['start']))
    X, now = X[ok], now[ok]
    ly = np.log(now.shift(-h)).values
    pred, fac, s_, fit_at, log = _walk_lstsq(X.values, ly, None, h, MG.SPEC['refit_rows'], MG.SPEC['min_train'], smear)
    out = pd.DataFrame(dict(logvol=pred, pred=np.exp(pred), var_unc=np.exp(2 * pred), smear=fac, s=s_, fit_row=fit_at), index=X.index)
    out['var_bc'] = out.var_unc * out.smear
    out['realized'] = (now.shift(-h) ** 2).values
    out.attrs['refits'] = log
    return out

scored = guarded(_scored)
har_benchmark = guarded(_har_benchmark)

def ewma_sigma(close, lam=.94):
    """EWMA sigma-hat (lambda 0.94) of daily log returns of the daily close; the value at t uses returns through t (known at the end of t)"""
    r = np.log(close).diff()
    v = np.full(len(r), np.nan); rv = r.values; s2 = np.nan
    for i in range(1, len(rv)):
        if not np.isfinite(rv[i]): v[i] = s2; continue
        s2 = rv[i] ** 2 if not np.isfinite(s2) else lam * s2 + (1 - lam) * rv[i] ** 2
        v[i] = s2
    return pd.Series(np.sqrt(v), index=close.index, name='ewma_sigma')

def sigma_hat(close=None, har=None, key=None):
    """BTC 'HAR sigma-hat' of 2.5: the EWMA sigma-hat before the switch date (the first har5_cal_bc 1-day forecast), the har5_cal_bc
    sigma-hat from it on. The value on origin day t is the forecast for day t+1 made at the end of t. Returns (series, switch date)."""
    close = daily_close('engine') if close is None else close
    har = har_benchmark(1, 'rv5', True, key=key) if har is None else har
    e = ewma_sigma(close); h = np.sqrt(har.var_bc.dropna())
    sw = h.index[0]; s = e.copy(); s[s.index >= sw] = h.reindex(s.index[s.index >= sw]).values
    return s, sw

# ------------------------------------------------------------------ 8. the crash registry (2.7)
EVENTS = dict(E7=dict(kind='vol', k=1.0, H=7), E30=dict(kind='vol', k=1.5, H=30), F7=dict(kind='fixed', thr=-.10, H=7), F30=dict(kind='fixed', thr=-.20, H=30),
              M30=dict(kind='mirror', k=1.5, H=30))

def trailing_sigma(close, rows=365, min_rows=255):
    return np.log(close).diff().rolling(rows, min_periods=min_rows).std()

def crash_events(close, rows=365, min_rows=255, horizon_rows=None):
    """per origin t: m_t(H) (min log return over t+1..t+H), fixed min simple return, the mirror max, the thresholds and the event flags of
    2.7 (NaN where the window runs past the data end or sigma is missing). horizon_rows maps calendar H to rows (trading-day series)."""
    c = close.astype(float); lc = np.log(c.values); n = len(c); sig = trailing_sigma(c, rows, min_rows).values
    out = pd.DataFrame(index=c.index); out['close'] = c.values; out['sigma'] = sig
    for name, e in EVENTS.items():
        H = (horizon_rows or {}).get(e['H'], e['H'])
        mn = np.full(n, np.nan); mx = np.full(n, np.nan)
        if n > H:
            from numpy.lib.stride_tricks import sliding_window_view as swv
            W = swv(lc[1:], H)                          # W[t] = lc[t+1 .. t+H]
            mn[:n - H] = W.min(1) - lc[:n - H]; mx[:n - H] = W.max(1) - lc[:n - H]
        if e['kind'] == 'vol':
            thr = -e['k'] * sig * np.sqrt(H); val = mn
            ev = np.where(np.isfinite(val) & np.isfinite(thr), (val <= thr).astype(float), np.nan)
        elif e['kind'] == 'mirror':
            thr = e['k'] * sig * np.sqrt(H); val = mx
            ev = np.where(np.isfinite(val) & np.isfinite(thr), (val >= thr).astype(float), np.nan)
        else:
            thr = np.full(n, e['thr']); val = np.expm1(mn)
            ev = np.where(np.isfinite(val), (val <= thr).astype(float), np.nan)
        out[name + '_val'] = val; out[name + '_thr'] = thr; out[name] = ev
        out[name + '_border'] = np.where(np.isfinite(val) & np.isfinite(thr), (np.abs(val - thr) <= .0025).astype(float), np.nan)
    return out

def decluster(flag, H):
    """episodes: an event day starting within H days of the previous event day belongs to the same episode (2.7). Returns an int array of
    episode ids (0 = no event) aligned with flag, and the list of (onset index, last event index)."""
    f = np.nan_to_num(np.asarray(flag, float)) > 0; ids = np.zeros(len(f), np.int64); eps = []; last = None
    for t in np.flatnonzero(f):
        if last is None or t - last > H: eps.append([t, t])
        else: eps[-1][1] = t
        ids[t] = len(eps); last = t
    return ids, eps

def crash_registry(close=None):
    """the registry of 2.7 on the engine close (2.2): every origin with its event flags, episode ids and borderline marks"""
    close = daily_close('engine') if close is None else close
    R = crash_events(close)
    for name, e in EVENTS.items():
        ids, _ = decluster(R[name].values, e['H']); R[name + '_ep'] = ids
    R.index.name = 'date'
    return R

# ------------------------------------------------------------------ 9. synthetic series (2.13)
def politis_white_block(x):
    """mean block length of the stationary bootstrap (Politis-White 2004 with the Patton-Politis-White 2009 correction)"""
    from lib_stats import politis_white
    return politis_white(x)

def synthetic(base, n=None, seed=0, k=1, rho=None, mean_block=None, demean=True, floor=10):
    """stationary-bootstrap series of (demeaned) returns of `base` (development data, 2.13; null worlds of D5/D6). With k > 1 and rho,
    k series at a pre-set cross-correlation: x_i = sqrt(rho) z_common + sqrt(1 - rho) z_i, all z drawn by the same stationary bootstrap
    of the standardized base and rescaled to its SD. Returns an array of length n (k == 1) or (k, n)."""
    x = np.asarray(pd.Series(base).dropna(), float); n = len(x) if n is None else int(n)
    mu = x.mean() if demean else 0.; sd = x.std(); z = (x - x.mean()) / sd
    b = max(floor, politis_white_block(x)) if mean_block is None else mean_block
    rng = np.random.default_rng(seed)
    def draw():
        idx = np.empty(n, np.int64); t = 0; p = 1. / b
        while t < n:
            s = rng.integers(len(z)); L = rng.geometric(p); L = min(L, n - t)
            idx[t:t + L] = (s + np.arange(L)) % len(z); t += L
        return z[idx]
    if k == 1: return (draw() * sd + (x.mean() - mu))
    zc = draw() if rho else None
    out = np.empty((k, n))
    for i in range(k):
        zi = draw(); out[i] = (np.sqrt(rho) * zc + np.sqrt(1 - rho) * zi if rho else zi) * sd + (x.mean() - mu)
    return out

# ------------------------------------------------------------------ 12. the synthetic replay book (L.12)
def replay_frames(m, q, top_qty=.01, level_bp=1., pad_bp=2.2):
    """the replay book's frames (B: t, bid, ask, bq1, aq1, b1, a1; Tr: t, l, h, buy, sell) from a minute frame m (lib.minutes columns)
    and a quote frame q (cex_quotes columns, possibly empty), each on a UTC minute index of any resolution. t is the minute's epoch
    second + 60 (its end, when its close is known). V0.12 fixes: t through the time-unit helper (V0.11 deviations D-D9-10 and D-D10-12:
    V0.11 divided the raw integer index by 10^9, so with pandas 3's seconds index every row got t = 61; replay_book_d9 and
    replay_book_d10 were the corrected copies); a range without quotes falls back to the Bitstamp pad without raising (cex_quotes
    returns an empty frame there)."""
    t = (epoch_s(m.index) + 60).astype(np.int64)
    bid = m.close * (1 - pad_bp * 1e-4); ask = m.close * (1 + pad_bp * 1e-4)
    B = pd.DataFrame(dict(t=t, bid=bid.values, ask=ask.values), index=m.index)
    if len(q):
        qi = q.index.intersection(B.index)
        B.loc[qi, 'bid'] = q.loc[qi, 'bid'].values; B.loc[qi, 'ask'] = q.loc[qi, 'ask'].values
        extra = q.index.difference(B.index)                     # quote minutes with no Bitstamp minute
        if len(extra):
            E = pd.DataFrame(dict(t=(epoch_s(extra) + 60).astype(np.int64), bid=q.loc[extra, 'bid'].values, ask=q.loc[extra, 'ask'].values), index=extra)
            B = pd.concat([B, E]).sort_index()
    B['bq1'] = top_qty; B['aq1'] = top_qty; B['b1'] = B.bid * (1 - level_bp * 1e-4); B['a1'] = B.ask * (1 + level_bp * 1e-4)
    vol = m.volume.where(m.flag != 1, 0.)
    Tr = pd.DataFrame(dict(t=t, l=m.low.values, h=m.high.values, buy=vol.values / 2, sell=vol.values / 2), index=m.index)
    return B, Tr

def replay_rows(B, Tr):
    """the row tuples replayvenue.ReplayVenue takes (BOOK_COLS, TRADE_COLS order). V0.12 (L2-3; V0.11 deviations D-D9-10, D-D10-12): V0.11's
    replay_book built these rows inline, unchanged here; split out so that the rows of replay_frames' fixed stamps are built once and
    tested at four resolutions (L2-19)"""
    book = [tuple(float(v) for v in r) for r in B[['t', 'bid', 'ask', 'bq1', 'aq1', 'b1', 'a1']].itertuples(index=False)]
    trades = [tuple(float(v) for v in r) for r in Tr[['t', 'l', 'h', 'buy', 'sell']].itertuples(index=False)]
    return book, trades

def replay_book(day0, day1, top_qty=.01, level_bp=1., pad_bp=2.2, rows=True):
    """rows for app/replayvenue.py (BOOK_COLS t, bid, ask, bq1, aq1, b1, a1; TRADE_COLS t, l, h, buy, sell): one book row a minute with
    the touch from alt_day CEX.IO best bid and ask (minute closes, 2024-09-30 onward; before that the Bitstamp minute close +- 2.2 bp),
    stamped at the minute's end (when its close is known); top-level sizes 0.01 BTC, the next level 1 bp deeper; one trade row a minute
    from the Bitstamp minute low, high and volume split half to buyers and half to sellers. Queue positions are not realistic: guard
    tests only, never a fill-rate or cost estimate. V0.12: the frames come from replay_frames (time stamps fixed, D-D9-10, D-D10-12)."""
    B, Tr = replay_frames(minutes(day0, day1), cex_quotes(day0, day1), top_qty, level_bp, pad_bp)
    if not rows: return None, None, B, Tr
    book, trades = replay_rows(B, Tr)
    return book, trades, B, Tr

# ------------------------------------------------------------------ 13. the flow-neutral sleeve return and its matched twin (L2-21; PREREG-2 2.5, section 7)
# V0.12 fix (L2-21; V0.11 deviation D-B4-11 and batch B4's fix round 2 items 1-2: V0.11's sleeve-return measure under cash flows was
# defective. The registered measure, a time-weighted index with the flows taken out, compared a paused sleeve whose cash had been swept to
# the core (its base shrank to the open lots) with a sleeve that carried idle cash, so it measured the sweep; fix round 1's own-money
# measure (released cash at 0 return) subtracted the core's gain on returned cash and levered later drawdowns; neither held the sleeve's
# exposure fixed): one flow-neutral return, r_d = (V_d - V_{d-1} - F_d) / (V_{d-1} + F_d) with F_d the net inflow booked at the start of
# day d, the BTC share measured on the same base, e_d = lots value_d / (V_d + F_{d+1}) at the close of d, and the daily exposure-matched
# twin on that base, twin_d = e_{d-1} x r_BTC,d (cash at 0%), so x_d = r_d - twin_d removes the return the sleeve's own BTC share earns
# whatever the flows (HV1's x_d; HV2's m_d = x_var,d - x_gated,d). The dust convention of L2-11: |r| < 1e-12 is 0.
DUST = 1e-12

# V0.12 fix (L2-21, L2 fix round of R4; the verifier's finding on sub-batch R4's first version of this section, the same class as the
# defect L2-21 repairs, out/B4 D-B4-11: a return measure that silently mishandles the sleeve's flows): the first version aligned the
# flows, the lots' value and the close to the value series with a plain reindex. A flow stamped off the value series' days (a tz-naive
# flow index beside tz-aware values, a flow stamped 00:05 instead of the day stamp) was dropped without an error and the returns were
# wrong; two sleeve frames on different days were silently cut to their common days. Now every series is aligned by UTC instant
# (tz-naive = UTC, the convention of lib.T, L2-12, D-D2-10 and D-D10-15) and a loss is refused: a nonzero flow that is not on a day of
# the value series, a day of the value series without a lots value or a close, and two frames on different days or closes raise.
# Last fix round (finding B-8 of the re-check; the same class, D-B4-11): two inputs still gave wrong returns without an error. A value
# series whose days are out of order (the previous day is taken by position), and a missing flow (NaN), which was read as no flow. Both
# are refused now, the NaN flow on any stamp: an unknown flow is not a flow of zero.
def _check_value_days(index, what):
    """the days of a value series must be distinct and in time order (the previous day is the row before): ValueError otherwise"""
    if not index.is_unique: raise ValueError(f'{what}: duplicate time stamps')
    if not index.is_monotonic_increasing: raise ValueError(f'{what}: the days of the value series are not in time order (the previous day is the row before): sort it first (L2-21)')

def _utc_stamps(index):
    """an index as UTC instants, for alignment: a DatetimeIndex is localized (tz-naive = UTC, lib's convention) or converted to UTC, at
    any resolution; any other index is returned unchanged"""
    if isinstance(index, pd.DatetimeIndex): return index.tz_localize('UTC') if index.tz is None else index.tz_convert('UTC')
    return index

def _on_value_days(x, index, what, flow=False):
    """the series x on the value series' index `index`, aligned by UTC instant (_utc_stamps), without a silent loss. The value series'
    days must be distinct and in time order (_check_value_days). flow=True: every flow given must be a finite number (a missing flow is
    not a flow of zero), and a stamp of x that is not a stamp of the value series must carry 0, else ValueError; days of the value series
    that x does not name get 0. flow=False (the lots' value, the close): every stamp of the value series must be a stamp of x, else
    ValueError. Returned on `index` itself."""
    s = pd.Series(x, dtype='float64'); si = _utc_stamps(s.index); vi = _utc_stamps(index); _check_value_days(vi, what)
    if not si.is_unique: raise ValueError(f'{what}: duplicate time stamps')
    s = pd.Series(s.to_numpy(), index=si)
    if flow:
        bad = ~np.isfinite(s.to_numpy())
        if bad.any(): raise ValueError(f'{what}: {int(bad.sum())} missing or infinite flow(s) (first at {si[bad][0]}): an unknown flow is not a flow of zero; give 0 where nothing flowed (L2-21)')
        off = s[~si.isin(vi)]; off = off[off != 0.]
        if len(off):
            raise ValueError(f"{what}: {len(off)} nonzero flow(s) stamped off the value series' days (first {off.index[0]}): a flow is booked at the start of a "
                             "day of the value series; an unaligned flow would be dropped and the returns would be wrong (L2-21)")
        out = s.reindex(vi, fill_value=0.)
    else:
        miss = ~vi.isin(si)
        if miss.any(): raise ValueError(f'{what}: no value for {int(miss.sum())} day(s) of the value series (first {vi[miss][0]}) (L2-21)')
        out = s.reindex(vi)
    out.index = index
    return out

def flow_neutral_returns(value, flow=None):
    """the flow-neutral daily return r_d = (V_d - V_{d-1} - F_d) / (V_{d-1} + F_d) for every day after the first (V: the value at the day's
    close, cash plus lots marked at the engine close; F: the net inflow booked at the start of day d, deposits and returned cash positive,
    withdrawals and sweeps out negative; default none). A base V_{d-1} + F_d <= 0 gives NaN (no capital to earn on); |r| < 1e-12 is 0.
    The flows are aligned to the value series by UTC instant; a nonzero flow that is not on a day of the value series, and a missing (NaN)
    flow, raise ValueError (_on_value_days: a flow is never dropped silently), as do days out of order. The first day has no return, so
    a flow on it is not used."""
    v = pd.Series(value, dtype='float64'); _check_value_days(_utc_stamps(v.index), 'flow_neutral_returns: value')
    f = pd.Series(0., index=v.index) if flow is None else _on_value_days(flow, v.index, 'flow_neutral_returns: flow', flow=True)
    base = v.shift(1) + f; r = (v - v.shift(1) - f) / base
    r = r.where(base > 0); r = r.where(~(r.abs() < DUST), 0.)
    return r.iloc[1:]

def sleeve_returns(value, lots_value, close, flow=None):
    """the sleeve's flow-neutral daily return and its daily exposure-matched twin on the same base (L2-21; section 7, HV1's x_d). value,
    lots_value: the sleeve's value and its lots' value at each day's engine close; close: the engine close; flow: the net inflow booked at
    the start of each day (default none). Returns a DataFrame indexed by day (from the second day): r (flow_neutral_returns), e_prev (the
    BTC share of the previous close on this day's base, e_{d-1} = lots value_{d-1} / (V_{d-1} + F_d)), r_btc (close_d / close_{d-1} - 1),
    twin (e_prev x r_btc), x (r - twin; |x| < 1e-12 is 0), base (V_{d-1} + F_d) and flow (F_d). Every series is aligned to `value` by UTC
    instant (_on_value_days): days of `value` out of order, a day without a lots value or a close, a missing (NaN) flow or a nonzero flow
    off its days raise ValueError."""
    v = pd.Series(value, dtype='float64'); lv = _on_value_days(lots_value, v.index, 'sleeve_returns: lots_value')
    c = _on_value_days(close, v.index, 'sleeve_returns: close')
    f = pd.Series(0., index=v.index) if flow is None else _on_value_days(flow, v.index, 'sleeve_returns: flow', flow=True)
    r = flow_neutral_returns(v, f).reindex(v.index)
    base_next = v + f.shift(-1).fillna(0.); e = lv / base_next.where(base_next > 0)
    rb = c / c.shift(1) - 1; twin = e.shift(1) * rb; x = r - twin; x = x.where(~(x.abs() < DUST), 0.)
    out = pd.DataFrame(dict(r=r, e_prev=e.shift(1), r_btc=rb, twin=twin, x=x, base=v.shift(1) + f, flow=f), index=v.index)
    return out.iloc[1:]

def matched_excess(var, gated):
    """HV2's exposure-matched excess of a variant over 'gated' (section 7): m_d = (r_var,d - r_gated,d) - (e_var,d-1 - e_gated,d-1) x
    r_BTC,d = x_var,d - x_gated,d, from two sleeve_returns frames on the same days and closes; |m| < 1e-12 is 0. The two frames must be
    on the same days (by UTC instant) and carry the same r_btc: otherwise ValueError (the first version joined them on their common
    days, so a mismatch shortened the series without an error). Returned on the variant's index."""
    vi = _utc_stamps(var.index); gi = _utc_stamps(gated.index)
    if len(vi) != len(gi) or not bool(np.all(np.asarray(vi == gi))):
        raise ValueError("matched_excess: the two sleeve frames are not on the same days (HV2's ladders run on the same days and closes)")
    rb = var['r_btc'].to_numpy(float); rg = gated['r_btc'].to_numpy(float); fin = np.isfinite(rb) & np.isfinite(rg)
    if bool(np.any(np.isfinite(rb) != np.isfinite(rg))) or (fin.any() and float(np.max(np.abs(rb[fin] - rg[fin]))) > DUST):
        raise ValueError('matched_excess: the two sleeve frames carry different BTC returns (they must be computed from the same engine close)')
    m = pd.Series((var['r'].to_numpy(float) - gated['r'].to_numpy(float)) - (var['e_prev'].to_numpy(float) - gated['e_prev'].to_numpy(float)) * rb, index=var.index)
    return m.where(~(m.abs() < DUST), 0.)

# ------------------------------------------------------------------ 14. the R3 gate reconstructed in-sample (L2-22; PREREG-2 section 7)
# V0.12 (L2-22; V0.11 deviation D-B4-3: no lib function reconstructed the R3 gate, so batch B4 recorded the route's own R3 test as 'not
# replayable' and left the gate out of B4.2): section 7's pinned reconstruction. Its arithmetic is the snapshot's registry.r3_remark,
# transformed by counted source patterns (each must match exactly once, as lib_engine transforms the frozen engine), so a change of
# r3_remark in a later snapshot fails loudly instead of silently changing the gate:
#   * the 2% 're-run' branch (None when an open lot is marked more than 2% above its entry) is not part of the primary reconstruction:
#     its condition is computed and returned (branch2), for section 7's descriptive counter, and never changes the state;
#   * the year condition takes its year list as an argument (r3_remark hard-codes 2022-2026): the last 5 calendar years ending with the
#     current one (the year of the window's last day), each year's return computed as r3.py computed the stored row's years (the last
#     value of the year over its first, years with more than 5 daily values);
#   * the closed lots' (n, mean, sd) and the open lots' marks can be passed directly (the stored row has only the rounded aggregates);
#   * passed None only while the window holds fewer than 30 lots (section 7's None branch and initial state).
R3_PATTERNS = [
    ("def r3_remark(row, px, ref_px=R3_REF_PX, gate_t=2.4):", "def r3_remark_x(row, px, ref_px=R3_REF_PX, gate_t=2.4, _years=None, _cagg=None, _marks=None):"),
    ("sd = m * math.sqrt(n) / tc if tc else 0.\n",
     "sd = m * math.sqrt(n) / tc if tc else 0.\n    if _cagg is not None: n, m, sd = int(_cagg[0]), float(_cagg[1]), float(_cagg[2])\n"),
    ("oo = [(1 + x) * k - 1 for x in o]\n",
     "oo = [(1 + x) * k - 1 for x in o]\n    if _marks is not None: oo = [float(x) for x in _marks]\n    _b2 = bool(oo and max(oo) > .02)\n"),
    ("    if oo and max(oo) > .02:\n", "    if False:\n"),
    ("if 2022 <= int(y) <= 2026]", "if (2022 <= int(y) <= 2026 if _years is None else int(y) in _years)]"),
    ("t=None if t is None else round(t, 2),", "t=None if t is None else round(t, 2), t_raw=t, branch2=_b2, npos=npos, n_years=len(yrs),"),
]
R3_WINDOW_DAYS = 1773            # the live record's length: 2022-01-01..2026-11-08 inclusive (section 7)
R3_MIN_LOTS = 30
R3_GATE_T = 2.4
_R3X = {}

def _r3_fn():
    if 'f' not in _R3X:
        import inspect
        RG = snap('registry'); src = inspect.getsource(RG.r3_remark)
        for a, b in R3_PATTERNS:
            if src.count(a) != 1: raise RuntimeError(f'r3_remark pattern count {src.count(a)}: {a[:60]!r} (the snapshot changed; L2-22)')
            src = src.replace(a, b)
        ns = dict(RG.__dict__); exec(compile(src, 'r3_remark_x', 'exec'), ns); _R3X['f'] = ns['r3_remark_x']; _R3X['src'] = src
    return _R3X['f']

def r3_stat(row, px, ref_px=None, years=None, closed=None, open_marks=None, gate_t=R3_GATE_T):
    """registry.r3_remark's arithmetic from the snapshot (R3_PATTERNS) without its 2% branch: the mean per lot with the open lots marked,
    its t, the year condition (years: the list of years counted; None = r3_remark's 2022-2026) and the verdict (mean > 0, t >= gate_t,
    at least 3 positive years). row: a stored record row (closed, mean_closed_pct, t_closed, open_mtm_pct, years); px / ref_px re-mark
    its open lots (ref_px None = registry.R3_REF_PX); closed = (n, mean, sd) and open_marks (fractions) override the row's aggregates.
    Returns r3_remark's dict plus t_raw (unrounded t), branch2 (the 2% branch's condition), npos and n_years."""
    f = _r3_fn(); ref = snap('registry').R3_REF_PX if ref_px is None else ref_px
    return f(row, px, ref_px=ref, gate_t=gate_t, _years=None if years is None else {int(y) for y in years}, _cagg=closed, _marks=open_marks)

def r3_record(lots, value, close, fee=.0025, start='2014-01-01'):
    """the reference record of the R3 gate (section 7): the always-buying reference ladder's lots (lib_engine.harvest_port's lots table:
    day0, day1 (NaT while open), closed, pnl, q, spent), its daily value by engine day, the engine close, the fee that marks its open lots
    (0.25%, R3's cost level) and its first day. Arrays are prepared once for r3_gate."""
    L = lots
    d0 = epoch_day(pd.DatetimeIndex(L['day0'])) if len(L) else np.zeros(0, np.int64)
    if len(L):
        # V0.12 (L2 fix round of R4): an open lot's day1 is NaT; it is replaced by 'never' through the closed flag and the NaT mask, with
        # no fill value (the first version filled NaT with a UTC stamp, which fails on tz-naive day stamps; the tz class of L2-12)
        i1 = pd.DatetimeIndex(L['day1']); ok1 = L['closed'].to_numpy().astype(bool) & ~np.asarray(i1.isna())
        d1 = np.full(len(L), np.iinfo(np.int64).max, np.int64)
        if ok1.any(): d1[ok1] = epoch_day(i1[ok1])
    else: d1 = np.zeros(0, np.int64)
    v = pd.Series(value, dtype='float64'); c = pd.Series(close, dtype='float64'); vday = np.asarray(epoch_day(v.index), np.int64)
    # V0.12 fix (L2 fix round of R4, verifier finding; the tz class of V0.11 deviations D-D2-10 and D-D10-15 that L2-12 fixed in lib.T):
    # the calendar year of each value day is the year of its UTC day (vday), as every other day number here; the first version took
    # the year in the value index's own zone, so a non-UTC index put the days around a new year into the wrong year of r3_years
    vyear = np.asarray(pd.to_datetime(vday * 86400, unit='s', utc=True).year); cday = np.asarray(epoch_day(c.index), np.int64)
    for nm, dd in (('value', vday), ('close', cday)):                 # last fix round (B-5 and B-8's class): r3_years and r3_gate search these days by position
        if np.any(np.diff(dd) <= 0): raise ValueError(f'r3_record: the days of the {nm} series are not distinct and in time order')
    return dict(d0=np.asarray(d0, np.int64), d1=np.asarray(d1, np.int64), pnl=np.asarray(L['pnl'], 'float64') if len(L) else np.zeros(0),
                cost=(np.asarray(L['spent'], 'float64') / np.asarray(L['q'], 'float64')) if len(L) else np.zeros(0),
                vday=vday, v=v.values, vyear=vyear, cday=cday, c=c.values,
                fee=float(fee), start=int(epoch_day(T(start))))

def r3_years(rec, end_day):
    """the reference sleeve's calendar-year returns (in %) over the last 5 calendar years ending with the year of end_day (an epoch day),
    each the year's last value over its first up to end_day (the current year partial), years with more than 5 values (as r3.py computed
    the stored row's years)"""
    Y = int(pd.Timestamp(int(end_day) * 86400, unit='s', tz='UTC').year); out = {}
    for y in range(Y - 4, Y + 1):
        k = (rec['vyear'] == y) & (rec['vday'] <= end_day)
        if k.sum() > 5:
            vv = rec['v'][k]; out[y] = (vv[-1] / vv[0] - 1) * 100
    return out, list(range(Y - 4, Y + 1))

def r3_gate(rec, day, expanding=False, window_days=R3_WINDOW_DAYS, min_lots=R3_MIN_LOTS, gate_t=R3_GATE_T):
    """the reconstructed R3 gate for the buy decisions of UTC day `day` (section 7): computed at the engine close of day - 1 from the
    reference record rec (r3_record): the lots closed inside the window (the last window_days days ending with day - 1; expanding=True: from
    the record's first day, the G8 reading), plus the lots open at its end marked at that close (close x (1 - fee) / cost per unit - 1, as
    harvest.stats and r3.py mark them); r3_stat's arithmetic with the 5 years ending with the current one. passed None (the gate stays
    open, as hvgate.size_for treats None) only while the window holds fewer than min_lots lots; else True or False. A record that does not
    reach the close of day - 1 raises ValueError: no close there while lots are open or no value of the reference sleeve there, once the
    window holds min_lots lots. Returns dict(passed, t, t_raw, mean_pct, n, n_closed, n_open, npos, branch2, end) with branch2 = the 2%
    branch's condition (descriptive; never the state)."""
    end = int(_day(day)) - 1
    a = int(rec['start']) if expanding else end - int(window_days) + 1
    kc = (rec['d1'] >= a) & (rec['d1'] <= end); ko = (rec['d0'] <= end) & (rec['d1'] > end)
    pn = rec['pnl'][kc]; nc = int(kc.sum()); no = int(ko.sum()); out = dict(end=end, n=nc + no, n_closed=nc, n_open=no)
    ic = np.searchsorted(rec['cday'], end, side='right') - 1
    px = float(rec['c'][ic]) if ic >= 0 and rec['cday'][ic] == end else np.nan
    marks = list(px * (1 - rec['fee']) / rec['cost'][ko] - 1) if no else []
    out['branch2'] = bool(marks and max(marks) > .02)
    if nc + no < min_lots:
        out.update(passed=None, t=None, t_raw=None, mean_pct=None, npos=None, why='fewer than %d lots in the window' % min_lots)
        return out
    # V0.12 fix (L2-22; last fix round, finding B-5 of the re-check; V0.11 deviation D-B4-3 is the gate's own): section 7 gives None 'only
    # while the window holds fewer than 30 lots'. The first version also returned None when lots were open and the close of day - 1 was
    # missing or NaN; None opens the gate, so missing data made the gated ladder buy without an error. Missing data now raises.
    if no and not np.isfinite(px): raise ValueError(f'r3_gate: {no} lot(s) are open and the record has no close of day {end} (day - 1): the gate cannot be computed (section 7)')
    iv = np.searchsorted(rec['vday'], end, side='right') - 1
    if iv < 0 or rec['vday'][iv] != end or not np.isfinite(rec['v'][iv]):
        raise ValueError(f'r3_gate: the record has no value of the reference sleeve at day {end} (day - 1): its years cannot be computed (section 7)')
    m = float(pn.mean()) if nc else 0.; sd = float(pn.std(ddof=1)) if nc > 1 else 0.
    yrs, ylist = r3_years(rec, end)
    s = r3_stat(dict(closed=0, mean_closed_pct=0., t_closed=0., open_mtm_pct=[], years=yrs), 1., 1., years=ylist, closed=(nc, m, sd), open_marks=marks, gate_t=gate_t)
    out.update(passed=bool(s['passed']), t=s['t'], t_raw=s['t_raw'], mean_pct=s['mean_pct'], npos=s['npos'], branch2=bool(s['branch2']))
    return out

def r3_gate_series(rec, days, **kw):
    """r3_gate for each UTC day of `days` (a DatetimeIndex), as a DataFrame indexed by day"""
    rows = [r3_gate(rec, d, **kw) for d in days]
    return pd.DataFrame(rows, index=pd.DatetimeIndex(days))

def r3_size_share(variant, passed, t):
    """the lot share of an HV2 ladder for a gate state (the snapshot's hvgate.size_for: 'gated' 0 while passed False; 'buy' 1; 'soft' a
    quarter while passed False and t > -1.96, none at or under it or without a t; None keeps the gate open)"""
    return float(snap('hvgate').size_for(variant, dict(passed=passed, t=t))[0])

def r3_gate_flags(g, windows=None, lots_skipped=None):
    """the gate's descriptive flags (section 7; one counted key, 2.9) from an r3_gate_series frame: per window, the days closed (passed
    False), the longest closed run, whether the gate is closed for the whole rest of the window, and the share of days on which the 2%
    branch would have fired (descriptive: it never changes the gate state); lots_skipped: per window, if the caller counted them"""
    windows = windows or dict(S1i=S1I, S2=S2); out = {}
    for w, (a, z) in windows.items():
        x = g[(g.index >= a) & (g.index <= z)]
        closed = np.array([p is False or p is np.False_ for p in x.passed.values], bool)       # None is open, not closed
        run = best = 0
        for c in closed:
            run = run + 1 if c else 0; best = max(best, run)
        out[w] = dict(days=int(len(x)), days_closed=int(closed.sum()), longest_closed_run=int(best),
                      closed_to_end=bool(len(x) and closed[-1]), final_closed_run=int(run),
                      branch2_share=float(x.branch2.mean()) if len(x) else None, lots_skipped=None if lots_skipped is None else lots_skipped.get(w))
    return out

# ------------------------------------------------------------------ forwarding to the other lib modules
def __getattr__(name):
    for mod in ('lib_engine', 'lib_stats', 'lib_power'):
        try: m = importlib.import_module(mod)
        except ImportError: continue
        if hasattr(m, name): return getattr(m, name)
    raise AttributeError(name)
