"""Batch L2, sub-batch R1 (PREREG-2 section 3): the library copies, the environment, the time-unit helper and its lint, and the
acceptance tests of L2-1 (split_assets), L2-2 (cex_quotes), L2-3 (replay_book, A10b), L2-11 (the zero-variance and dust convention)
and L2-12 (tz-aware inputs), each as the L2.1 table writes it, with the before/after where the table gives one. L2-19's meta-check
is tests_l2/test_l2_19.py (it imports this file for its four-resolution tests).

Run: python3 -I tests_l2/test_r1.py [--s3-batch=<batch>] [-k=<id>,<id>] [-x=<id>]   (from research_V0.12; no network, no git). Parts that
need the real store or the replay venue need the V0.12 snapshot that L2-16 builds (cache/app_snapshot); until it exists they print
DEFERRED, and once it exists it must match out/app_snapshot.sha256 before any check uses it (A8-snapshot). Identity checks on stored
data print booleans, counts and maximum differences only (PREREG-2 section 3, "Rules").

S3 (owner-session decision D-V12-L2-1, L2_OWNER_SESSION.md; PREREG-2 2.3, 2.9). Two registered checks of this file need S3 data (rows
dated 2025-12-09 or later), and they stand as registered:
  * L2-2b-D3counts: L2-2's equality with b_D3_fix1.stale_minutes and with D3's printed counts (maximum 322 minutes; 0.89% of minutes
    stale >= 15 minutes). D3 computed them on the whole quote span, 2024-09-30..2026-12-09;
  * A10-S3: V0.11's A10 as V0.11 wrote it (research_V0.11/test_lib.py; K2's A10): the replay book of 2024-09-29..2026-12-09 against
    every stored quote minute, the pre-quote pad, the venue on the pinned day.
Both are S3 checks: they run only in the final acceptance run, which names its batch (--s3-batch='L2 acceptance') after
lib.register().vault_open('L2 acceptance') has written that batch's vault_open line. lib.s3_reads opens the vault around each check
and is refused unless the real register holds the line, so a run that names a batch without its line fails and reads nothing. Only
the openings of D-V12-L2-1 item 2 are accepted as the batch (l2t.S3_BATCHES, one list for every test file: 'L2 acceptance', and 'L2
acceptance retry' or 'L2 close' if that step reads S3 again); any other name fails both checks without reading, 'L2' included, whose
line covers the repair-phase reads and is closed (lib.S3_SPENT; the owner's session's third sitting).
In every other run both print 'not run here (S3 check, acceptance run only)' with the status DEFERRED, never PASS. Their code runs
in every run on a synthetic store under a throw-away vault line (S3-checks-dry), so it is verified before its one real run. Each
counts as one test in L2.C's K (D-V12-L2-1 item 6); A10-S3 is the same computation as K2's A10 and is counted once.
Every other real-store check reads only days before S3 and runs inside l2t.no_s3(), a guard that refuses a store request reaching S3
before the store is queried, on top of the same guard in lib (no-S3). Two of them are the identities on the days before S3, kept as
additional checks: L2-2b (row by row, and the maximum and the >= 15-minute share from the two code paths, 2024-09-30..2025-12-08) and
A10 (the same windows). L2-1 (d) opens V0.11's cached daily klines of months up to 2025-11 only (21,901 of 26,379 files). PREREG-2
registers it as 'ids equal split_assets_b1 / _b10 on cached klines (booleans)' and names no span, so the months before S3 are within
the registered text (D-V12-L2-14, L2_OWNER_SESSION.md); no file of a later month is opened and every row loaded is dated before
2025-12-09. Where the klines are not on the machine, or not all of them, the check prints DEFERRED, never PASS and not a failure.
History: the first version of this file read S3 without a vault_open line (the kline files of 2025-12..2026-11 in L2-1 (d) in five
runs, and the whole quote span in L2-2b and A10 in the regression run of sub-batch R4, 2026-12-22 10:00 UTC; D-V12-L2-1's table).
The L2 fix round of R1 cut both checks to the days before S3; this version (the completion round) restores them as S3 checks.

Seeds (PREREG-2 2.8; owner-session decision D-V12-L2-5). Every fixture of this file is new, so every draw comes from the seed table:
batch L2 (b = 1), shared inputs (a = 0), l2t.SEED = 20262222. Fixture series: SeedSequence(SEED) children (l2t.rngs). Every bootstrap
inside a statistic (paired_boot, stepm, spa, mcs, ledoit_wolf_sharpe, cluster_boot) gets seed=BOOT (= l2t.SEED); a loop that needs
one seed per draw, and every generator built in this file (the simulated worlds of L2-11-power), gets l2t.seed_child(1, <item>, k), an
integer derived from SEED (R1-seeds checks all of this on the file's own syntax tree). A V0.11 function that computes a before value on
the same fixture gets the same seed (it is a new draw too). No check of this file replays a value recorded before PREREG-2. V0.11's
fixedb_t is called for its t only and reads V0.11's own stored table (research_V0.11/cache/fixedb_cv.json, V0.11's seed 7; a stored
artefact), copied to a temporary file. The first version used the statistics' default seed 0 and seed 3 (the R1 verifier's finding 9).
Development results go to cache/dev/tests_l2/test_r1.json; temporary files to cache/tmp/tests_l2/."""
import sys; sys.dont_write_bytecode = True       # no __pycache__ in the research folder
import ast, contextlib, csv, datetime as dt, glob, hashlib, io, json, os, shutil, sys, time, warnings
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from l2t import *          # noqa: F401,F403  (lib, np, pd, Results, four_units, FakeStore, ...)
import l2t, l2scan
import lib, lib_stats as LS, lib_engine as LE

UTC = dt.timezone.utc
def epoch(*a):
    """epoch seconds of a UTC calendar time by the standard library (independent of pandas)"""
    return int(dt.datetime(*a, tzinfo=UTC).timestamp())

LIBFILES = ('lib.py', 'lib_stats.py', 'lib_engine.py', 'lib_power.py')
BOOT = l2t.SEED                      # the seed of every bootstrap inside a statistic called here: the seed table's L2 seed (module docstring, Seeds; D-V12-L2-5)
S3_BATCH = [None]                    # the batch named with --s3-batch=<batch> (the acceptance run); None: the S3 checks of this file are not run here
S3_BATCHES = l2t.S3_BATCHES; under_vault = l2t.under_vault            # the one list and the one path of every S3 check (l2t; findings A-3 and B-4)

def snap_state(kind):
    """'ready' (the snapshot is built and matches out/app_snapshot.sha256), 'absent' (L2-16 has not built it: a real-store check is
    DEFERRED) or the text of the mismatch (a real-store check then FAILS: a changed snapshot is never used)"""
    try: return 'ready' if l2t.snapshot_ready(kind) else 'absent'
    except l2t.SnapshotMismatch as e: return str(e)

def real_checks(R, kind, checks, why_absent, store=True):
    """run the real-store checks [(id, description, function)] when the snapshot is ready; DEFERRED while it is not built; FAIL, without
    running, when it does not match its hashes (L2 completion round of R1, the R1 verifier's finding 10). DEFERRED too when the bot's
    minute store is not on this machine (last fix round, finding B-11); store=False: the checks use a synthetic store only."""
    st = snap_state(kind); here, gone = l2t.store_here()
    for cid, desc, fn in checks:
        if st == 'ready' and store and not here: R.deferred(cid, desc, gone)
        elif st == 'ready': R.run(cid, desc, fn)
        elif st == 'absent': R.deferred(cid, desc, why_absent)
        else: R.check(cid, False, desc, 'not run: ' + st)
    return st == 'ready'

# ===================================================================================================================== Start
def t_start(R):
    def f():
        p = os.path.join(lib.OUT, 'lib_provenance.csv'); rows = list(csv.DictReader(open(p)))
        sha_ok = open(os.path.join(lib.OUT, 'lib_provenance.sha256')).read().split()[0] == lib.sha256_file(p)
        files_ok = tuple(r['file'] for r in rows) == LIBFILES
        src_same = all(lib.sha256_file(os.path.join(l2t.V011, r['file'])) == r['source_sha256'] for r in rows)
        at_start = all(r['copy_sha256_at_start'] == r['source_sha256'] and r['identical'] == 'True' for r in rows)
        changed = {r['file']: lib.sha256_file(os.path.join(l2t.R12, r['file'])) != r['source_sha256'] for r in rows}
        return (sha_ok and files_ok and src_same and at_start), f'rows {len(rows)}; sha256 file matches {sha_ok}; V0.11 sources unchanged {src_same}; byte copies at start {at_start}; changed since start {changed}'
    R.run('start', "research_V0.12/lib*.py began as byte copies of V0.11's four files, hashes in out/lib_provenance.csv", f)

# ===================================================================================================================== systemic fixes
WHOLE = ['1970-01-01 00:00:00', '2024-09-30 00:00:00', '2024-09-30 00:01:59', '1969-12-31 23:59:59', '2026-12-09 04:43:00']
WHOLE_S = [0, epoch(2024, 9, 30), epoch(2024, 9, 30, 0, 1, 59), -1, epoch(2026, 12, 9, 4, 43)]

@four_units('lib.epoch_s', 'lib.epoch_ms', 'lib.epoch_min', 'lib.epoch_day', 'lib._as_dtindex')
def fu_epoch(unit):
    i = pd.DatetimeIndex(WHOLE, tz='UTC').as_unit(unit)
    out = []
    for x in (i, i.tz_convert('Asia/Jerusalem'), i.tz_localize(None), pd.Series(i), i.values):
        s = lib.epoch_s(x); assert list(s) == WHOLE_S, (unit, list(s))
        assert list(lib.epoch_ms(x)) == [v * 1000 for v in WHOLE_S]
        assert list(lib.epoch_min(x)) == [v // 60 for v in WHOLE_S] and list(lib.epoch_day(x)) == [v // 86400 for v in WHOLE_S]
        out.append(list(s))
    sc = lib.epoch_s(pd.Timestamp(WHOLE[1], tz='UTC').as_unit(unit)); assert isinstance(sc, int) and sc == WHOLE_S[1]
    return out

def t_systemic(R):
    def floors():
        a = lib.epoch_s(pd.Timestamp('1969-12-31 23:59:59.5', tz='UTC')); b = lib.epoch_ms(pd.Timestamp('2024-09-30 00:00:00.7499', tz='UTC'))
        c = lib.epoch_min(pd.Timestamp('2024-09-30 00:00:59.999999999', tz='UTC'))
        return (a == -1 and b == epoch(2024, 9, 30) * 1000 + 749 and c == epoch(2024, 9, 30) // 60), f'sub-second parts floored: {a}, {b % 1000} ms, minute {c - epoch(2024, 9, 30) // 60}'
    R.run('sys-epoch-floor', 'epoch_s/epoch_ms/epoch_min floor a sub-second part (also before 1970)', floors)

    def missing_stamps():
        # L2 completion round of R1 (the R1 verifier's finding 12): a missing stamp (NaT) has no epoch value. The first V0.12 version
        # returned the raw view's smallest integer from epoch_s and epoch_ms and floor-divided it in epoch_min and epoch_day (and in
        # lib._day) into large negative minute and day numbers; every helper now raises ValueError
        raw = int(pd.DatetimeIndex([pd.NaT]).as_unit('s').asi8[0]); before = dict(epoch_s=raw, epoch_min=raw // 60, epoch_day=raw // 86400)
        got = set()
        for u in UNITS:
            i = pd.DatetimeIndex([pd.NaT, '2024-09-30'], tz='UTC').as_unit(u)
            for nm in ('epoch_s', 'epoch_ms', 'epoch_min', 'epoch_day'):
                for x in (i, i.tz_convert('Asia/Tokyo'), pd.Series(i), i.tz_localize(None).values, [pd.NaT, '2024-09-30'], pd.NaT, None):
                    try: getattr(lib, nm)(x); got.add(f'{nm} returned a value at {u}')
                    except ValueError: got.add('ValueError')
        try: lib._day(pd.NaT); got.add('_day(NaT) returned a value')
        except ValueError: got.add('ValueError')
        i = pd.DatetimeIndex([pd.NaT, '2024-09-30'], tz='UTC'); masked = list(lib.epoch_day(i[~i.isna()])) == [epoch(2024, 9, 30) // 86400]
        none_ok = lib._day(None) is None                       # "no date given" is not a missing stamp: _day passes None through
        return got == {'ValueError'} and masked and none_ok, (f'a missing stamp in an index, a Series, an array, a list or alone, at four resolutions: every helper and lib._day raise '
                                                              f'{sorted(got)}; before (the first V0.12 version and V0.11\'s raw conversions): {before}; an index with its missing stamps masked converts {masked}; '
                                                              f'lib._day(None) is still None {none_ok}')
    R.run('sys-epoch-nat', 'a missing time stamp (NaT) has no epoch value: epoch_s, epoch_ms, epoch_min, epoch_day and lib._day raise instead of returning a meaningless integer', missing_stamps)

    def lint_now():
        hits = l2scan.lint(); one = l2scan.LINT_HELPERS == {'lib.epoch_s'}
        return hits == [] and one, f'{len(hits)} hits in {len(l2scan.lib_files())} lib files (code, comments and strings scanned; the one exempt helper body: {sorted(l2scan.LINT_HELPERS)}, as PREREG-2 names it {one})' + (f'; {hits[:5]}' if hits else '')
    R.run('sys-lint', 'lint: no .asi8, // 10 **, 60_000_000_000, 86400e9 or 86_400_000_000_000 (nor another spelling of a raw conversion) in lib*.py outside lib.epoch_s', lint_now)

    def lint_before():
        old = l2scan.lint(sorted(glob.glob(os.path.join(l2t.V011, 'lib*.py'))), helpers=set())
        sites = sorted({(f, ln) for f, ln, _, _ in old})
        return len(sites) >= 9, f'before (V0.11 lib*.py): {len(sites)} lines hit ({sites}); after (V0.12): 0'
    R.run('sys-lint-before-after', 'the lint catches every V0.11 raw conversion (the sites behind L2-1, L2-2, L2-3)', lint_before)

    def lint_probe():
        d = os.path.join(l2t.TMPD, 'lint_probe'); os.makedirs(d, exist_ok=True); p = os.path.join(d, 'lib.py')
        # (line, the label it must raise or None for the exempt helper body); the second block is the L2 fix round of R1 (verifier
        # finding): epoch_ms is no longer exempt, and the other spellings of a raw conversion are caught
        rows = [('def epoch_s(idx):', None), ('    return idx.as_unit("s").asi8 // 10 ** 9 + 60_000_000_000 + 86400e9 + 86_400_000_000_000', None),
                ('def other(i):', None), ('    return i.asi8', '.asi8'), ('def b(x): return x // 10 ** 6', '// 10 **'), ('A = 60_000_000_000', '60_000_000_000'),
                ('B = 86400e9', '86400e9'), ('C = 86_400_000_000_000', '86_400_000_000_000'), ('D = 86400_000_000_000  # same number', '86400_000_000_000 (same number)'),
                ('# a comment with .asi8', '.asi8'),
                ('def epoch_ms(idx):', None), ('    return idx.as_unit("ms").asi8', '.asi8'), ('E = getattr(i, "asi8")', 'asi8 by name'),
                ("F = i.view('i8')", 'integer view'), ('G = ts.value / 1e9', '.value / number'), ('H = x // 1_000_000_000', '1_000_000_000 (ns per second)'),
                ('I = int(6e10)', '6e10 (ns per minute)'), ('J = 8.64e13', '8.64e13 (ns per day)'), ('K = x / 10 ** 9', '10 ** 9 (ns per second)'),
                ('L = 3.6e12', '3.6e12 (ns per hour)'), ('M = t.value // 60', '.value / number'), ('N = 2.5e9 + 1e6 + 10 ** 6', None),
                # last fix round (finding A-7 of the re-check): an integer cast of a time index, in its common spellings; casts of epoch
                # numbers and of counts are none
                ("O = idx.astype('int64') // 60", 'integer cast of a time index'), ('P = idx.astype(np.int64) // 60', 'integer cast of a time index'), ("Q = x.index.values.astype('i8')", 'integer cast of a time index'),
                ("R = pd.to_datetime(s, utc=True).astype(int)", 'integer cast of a time index'), ("S = df.index.to_numpy(dtype='int64')", 'integer cast of a time index'),
                ("U = np.asarray(idx, dtype='int64')", 'integer array of a time index'), ('V = np.array(idx, np.int64)', 'integer array of a time index'), ('W = np.ascontiguousarray(b.index, int)', 'integer array of a time index'),
                ('Y = pd.to_numeric(df.index)', 'to_numeric of a time index'),
                ("a1 = M['em'].astype('int64') * 60; a2 = (epoch_s(m.index) + 60).astype(np.int64); a3 = np.asarray(epoch_day(v.index), np.int64)", None),
                ("a4 = ((lab - d0).days).values.astype(np.int64); a5 = x.calc_time.astype('int64'); a6 = np.asarray(em, np.int64); a7 = lots.index.isin(c)", None)]
        # the first version's patterns on the same lines (before)
        was = [rx for lab, rx in l2scan.LINT_PATTERNS if not lab.endswith('of a time index')]; casts = [r for r, w in rows if w is not None and w.endswith('of a time index')]
        before = sum(any(rx.search(r) for rx in was) for r in casts)
        open(p, 'w').write('\n'.join(r for r, _ in rows) + '\n')
        hits = l2scan.lint([p]); by_line = {}
        for _, ln, lab, _ in hits: by_line.setdefault(ln, set()).add(lab)
        miss = [(i, r, w) for i, (r, w) in enumerate(rows, 1) if w is not None and w not in by_line.get(i, set())]
        extra = [(i, r, sorted(by_line[i])) for i, (r, w) in enumerate(rows, 1) if w is None and i in by_line]
        old = l2scan.lint([p], helpers={'lib.epoch_s', 'lib.epoch_ms'}); old_ms = any(h[1] == 12 for h in old)
        shutil.rmtree(d, ignore_errors=True)
        return not miss and not extra and not old_ms and len(casts) == 9 and before == 0, (
            f'probe file of {len(rows)} lines: every pattern caught (missed {miss}); the helper body and '
            f'other numbers not flagged (extra {extra}); epoch_ms body flagged now, exempt under the first version\'s two-helper lint {not old_ms}; '
            f'{len(casts)} spellings of an integer cast of a time index caught, {before} of them before (finding A-7)')
    R.run('sys-lint-probe', 'the lint fails on each of the five patterns, the same numbers spelled otherwise, the other raw conversions and in comments; only lib.epoch_s is exempt', lint_probe)

    def env():
        v = lib.check_env(); e = json.load(open(os.path.join(lib.OUT, 'env.json')))
        sha_ok = open(os.path.join(lib.OUT, 'env.sha256')).read().split()[0] == lib.sha256_file(os.path.join(lib.OUT, 'env.json'))
        bad = dict(e); bad['packages'] = dict(e['packages'], pandas='0.0.0'); pb = os.path.join(l2t.TMPD, 'env_bad.json'); json.dump(bad, open(pb, 'w'))
        try: lib.check_env(pb); refused = False
        except RuntimeError: refused = True
        os.remove(pb)
        eq = all(e['equal_to_prereg'].values())
        return sha_ok and refused and eq, f'running {v["packages"]} python {v["python"]}; out/env.sha256 matches {sha_ok}; a changed version is refused {refused}; equal to PREREG-2 section 3 {eq}'
    R.run('sys-env', 'out/env.json holds the package versions and lib.check_env() asserts them', env)

# ===================================================================================================================== L2-1 split_assets
def daily(n, day0='2024-11-20', gaps=None, jumps=None, unit='ns'):
    """a daily close frame: n rows from day0, extra calendar days skipped before row k (gaps {k: days}), close multiplied at row k (jumps)"""
    d = []; c = []; cur = pd.Timestamp(day0, tz='UTC'); px = 1.
    for k in range(n):
        if k and gaps and k in gaps: cur += pd.Timedelta(days=gaps[k])
        if jumps and k in jumps: px *= jumps[k]
        d.append(cur); c.append(px); cur += pd.Timedelta(days=1)
    return pd.DataFrame({'close': c}, index=pd.DatetimeIndex(d).as_unit(unit))

@four_units('lib.split_assets')
def fu_split(unit):
    one = lib.split_assets(daily(40, jumps={15: 1.96}, unit=unit), 'TRX')['asset_id'].tolist()
    g30 = lib.split_assets(daily(40, gaps={20: 30}, unit=unit), 'X')['asset_id'].tolist()
    g2j = lib.split_assets(daily(40, gaps={20: 1}, jumps={20: 1.95}, unit=unit), 'X')['asset_id'].tolist()
    g2s = lib.split_assets(daily(40, gaps={20: 1}, jumps={20: 1.50}, unit=unit), 'X')['asset_id'].tolist()
    assert len(set(one)) == 1, ('+96% day without a gap', unit, sorted(set(one)))
    assert len(set(g30)) == 2 and g30[19] != g30[20], ('30-day gap', unit)
    assert len(set(g2j)) == 2 and g2j[19] != g2j[20], ('2-day gap with +95%', unit)
    assert len(set(g2s)) == 1, ('2-day gap with +50% (control)', unit)
    return [one, g30, g2j, g2s]

def t_l2_1(R):
    old = l2t.v011_func('lib.py', 'split_assets')
    def ab():
        before = {u: int(old(daily(40, jumps={15: 1.96}, unit=u), 'TRX')['asset_id'].nunique()) for u in UNITS}
        after = {u: int(lib.split_assets(daily(40, jumps={15: 1.96}, unit=u), 'TRX')['asset_id'].nunique()) for u in UNITS}
        return all(v == 1 for v in after.values()), f'asset ids for a synthetic +96% day without a gap, by index unit: before (V0.11) {before}, after {after}'
    R.run('L2-1a', 'one asset id for a synthetic +96% day at s, ms, us and ns units', ab)
    def gaps():
        r = {u: fu_split(u) for u in UNITS}
        return True, f'30-day gap: 2 ids; 2-day gap with +95%: 2 ids; 2-day gap with +50%: 1 id (control); at {list(UNITS)}'
    R.run('L2-1b', 'a 30-day gap and a 2-day gap with +95% start new ids (at four units)', gaps)
    run_1d(R)
    def absent():
        # D-V12-L2-14: 'Where the klines are not on the machine the check prints DEFERRED, not a failure' (finding A-4 of the re-check: the
        # first version raised FileNotFoundError). Tried on an empty folder and on one that holds a single file
        d = os.path.join(l2t.TMPD, 'r1_no_klines'); shutil.rmtree(d, ignore_errors=True); os.makedirs(os.path.join(d, 'data.binance.vision')); old = lib.V011_DLCACHE; got = {}
        try:
            for nm in ('no klines', 'one file of them'):
                if nm != 'no klines': open(os.path.join(d, 'data.binance.vision', 'spot_ETHUSDT_1d_2018-01.zip'), 'wb').write(b'x')
                lib.V011_DLCACHE = d; Q = l2t.Results('R1-no-klines')
                with contextlib.redirect_stdout(io.StringIO()): run_1d(Q)
                got[nm] = [(r['status'], r['detail'].startswith('the cached klines are not on this machine')) for r in Q.rows]
        finally: lib.V011_DLCACHE = old; l2t.Results.LAST.pop('R1-no-klines', None); shutil.rmtree(d, ignore_errors=True)
        return all(v == [('DEFERRED', True)] for v in got.values()), f'L2-1d on a machine without the klines, and on one with a single file of them: {got}'
    R.run('L2-1d-absent', 'where the cached klines are not on the machine, or not all of them, L2-1 (d) prints DEFERRED: no PASS on a part, no failure (D-V12-L2-14)', absent)

# L2-1 (d) and S3 (D-V12-L2-14, L2_OWNER_SESSION.md): PREREG-2 registers this identity as 'ids equal split_assets_b1 / _b10 on cached
# klines (booleans)' and names no span, so the cached months before S3 are within the registered text. It is not an S3 check and needs
# no vault opening: no file of a month after LAST_KLINE_MONTH is opened, and every row loaded is dated before 2025-12-09.
LAST_KLINE_MONTH = '2025-11'      # the last month whose kline file holds no S3 day (S3 starts 2025-12-09)
KLINE_FILES = 21901               # the files the check opens (D-V12-L2-14: 21,901 of 26,379); fewer on this machine: DEFERRED
B1_ALTS = ('ETHUSDT', 'LTCUSDT', 'XRPUSDT', 'BNBUSDT', 'ADAUSDT', 'BCHUSDT', 'LINKUSDT', 'TRXUSDT')      # b1_crash.ALTS

def kline_month(path):
    """'YYYY-MM' of a cached daily kline file name (spot_<SYMBOL>_1d_YYYY-MM.zip)"""
    return os.path.basename(path).rsplit('_', 1)[1][:7]

def klines_missing():
    """how many of the KLINE_FILES files of L2-1 (d) are not on this machine: V0.11's download cache (b1_crash's symbols, listed from the
    folder) and the files that B10's own list names (research_V0.11/cache/b10/files.json); neither is in the repository"""
    src = os.path.join(lib.V011_DLCACHE, 'data.binance.vision'); lst = os.path.join(l2t.V011, 'cache', 'b10', 'files.json')
    if not os.path.isdir(src) or not os.path.isfile(lst): return KLINE_FILES
    have = set(os.listdir(src)); n = sum(f.startswith(f'spot_{s}_1d_') and kline_month(f) <= LAST_KLINE_MONTH for s in B1_ALTS for f in have)
    n += sum(f'spot_{b}USDT_1d_{m}.zip' in have for b, ms in json.load(open(lst)).items() for m in ms if m <= LAST_KLINE_MONTH)
    return KLINE_FILES - n

def run_1d(R):
    desc = 'ids equal split_assets_b1 / split_assets_b10 on cached klines (booleans)'; miss = klines_missing()
    if miss > 0: return R.deferred('L2-1d', desc, f'the cached klines are not on this machine: {miss:,} of {KLINE_FILES:,} files are missing (D-V12-L2-14)')
    return R.run('L2-1d', desc, l2_1d)

def l2_1d():
    b1 = l2t.v011_func('b1_crash.py', 'split_assets_b1'); b10 = l2t.v011_func('b10_data.py', 'split_assets_b10')
    src = os.path.join(lib.V011_DLCACHE, 'data.binance.vision')
    last_rows = []; cut_rows = [0]
    def frame(paths, normalize=False):
        parts = [lib._zip_rows(p, header=False) for p in paths]
        x = lib._klines_frame(pd.concat(parts, ignore_index=True)); x = x[~x.index.duplicated(keep='last')].sort_index()
        if len(x): last_rows.append(x.index.max())
        n = len(x); x = lib.s3_cut(x, 'L2-1d klines'); cut_rows[0] += n - len(x)     # lib's own cut, a second guard: it finds nothing to cut
        if normalize: x.index = x.index.normalize()
        return x
    res = {}; nsym = {}; nfiles = 0; skipped = 0; opened = []
    eq_b1 = []
    for s in B1_ALTS:
        # L2 fix round of R1: files of months after LAST_KLINE_MONTH hold S3 days and are not opened (the first version read every
        # cached month, through 2026-11); b1_crash itself cut its frames at 2025-12-08 (CUT_TRAD)
        allp = sorted(glob.glob(os.path.join(src, f'spot_{s}_1d_*.zip'))); ps = [p for p in allp if kline_month(p) <= LAST_KLINE_MONTH]
        skipped += len(allp) - len(ps); nfiles += len(ps); opened += ps
        x = frame(ps); a = lib.split_assets(x, s)['asset_id'].tolist(); b = b1(x, s)['asset_id'].tolist(); c = b10(x, s)['asset_id'].tolist()
        eq_b1.append(a == b == c)
    res['B1 alts'] = all(eq_b1); nsym['B1 alts'] = len(B1_ALTS)
    files = json.load(open(os.path.join(l2t.V011, 'cache', 'b10', 'files.json')))
    eq_b10 = []; miss = 0
    for base, months in sorted(files.items()):
        pre = [m for m in months if m <= LAST_KLINE_MONTH]; skipped += len(months) - len(pre)      # S3 months not opened (fix round)
        ps = [os.path.join(src, f'spot_{base}USDT_1d_{m}.zip') for m in pre]; ex = [p for p in ps if os.path.exists(p)]; miss += len(ps) - len(ex)
        if not ex: continue
        nfiles += len(ex); opened += ex; x = frame(ex, normalize=True); x = x[(x.close > 0) & np.isfinite(x.close)]
        if not len(x): continue
        a = lib.split_assets(x, base)['asset_id'].tolist(); b = b10(x, base)['asset_id'].tolist(); c = b1(x, base)['asset_id'].tolist()
        eq_b10.append(a == b == c)
    res['B10 universe'] = all(eq_b10); nsym['B10 universe'] = len(eq_b10)
    no_s3 = all(kline_month(p) <= LAST_KLINE_MONTH for p in opened)
    rows_pre = all(t < lib.S3[0] for t in last_rows) and cut_rows[0] == 0 and lib.s3_batch() is None
    return all(res.values()) and miss == 0 and no_s3 and rows_pre and nfiles == KLINE_FILES, (f'equal {res}; symbols {nsym}; kline files read {nfiles} (V0.11 cache, read-only), all of months up to '
                                                     f'{LAST_KLINE_MONTH} {no_s3}; files of S3 months not opened {skipped}; every row loaded is dated before 2025-12-09 (lib.s3_cut '
                                                     f'cut {cut_rows[0]} rows, no vault open) {rows_pre}; listed files missing {miss}; the months before S3 are within PREREG-2\'s text '
                                                     f"('on cached klines', no span named; D-V12-L2-14)")

# ===================================================================================================================== L2-2 cex_quotes
CHG = {0: 'both', 3: 'bid', 7: 'ask', 8: 'both', 40: 'bid', 400: 'ask', 1500: 'both', 2000: 'bid'}

def alt_frame_of(d, unit):
    idx = pd.to_datetime(np.asarray(d['em'], np.int64) * 60, unit='s', utc=True).as_unit(unit)
    return pd.DataFrame({'open': d['o'], 'high': d['h'], 'low': d['l'], 'close': d['c'], 'volume': np.asarray(d['vs'], float) / 1e8}, index=idx)

@four_units('lib.quotes_frame')
def fu_quotes(unit):
    b, a, stale = l2t.synth_quotes(changes=CHG)
    q = lib.quotes_frame(alt_frame_of(b, unit), alt_frame_of(a, unit))
    assert np.array_equal(q.stale_min.values, stale), ('staleness', unit, float(np.max(np.abs(q.stale_min.values - stale))))
    assert list(lib.epoch_s(q.index)[:2]) == [epoch(2024, 9, 30), epoch(2024, 9, 30, 0, 1)]
    e = lib.quotes_frame(alt_frame_of(b, unit).iloc[:0], alt_frame_of(a, unit).iloc[:0])
    assert len(e) == 0 and tuple(e.columns) == lib.QUOTE_COLS and str(e.index.tz) == 'UTC'
    return q

@four_units('lib.cex_quotes', 'lib._alt_frame', 'lib._day')
def fu_cex_quotes(unit):
    b, a, stale = l2t.synth_quotes(changes=CHG)
    with use_store(FakeStore(alt={'cex_bid': b, 'cex_ask': a})):
        q = lib.cex_quotes(pd.Timestamp('2024-09-30', tz='UTC').as_unit(unit), pd.Timestamp('2024-10-01 12:00', tz='UTC').as_unit(unit))
        e = lib.cex_quotes(pd.Timestamp('2024-01-01', tz='UTC').as_unit(unit), pd.Timestamp('2024-01-05', tz='UTC').as_unit(unit))
    assert np.array_equal(q.stale_min.values, stale[:1440]), unit        # day1 2024-10-01 12:00 -> the store's day 2024-10-01 is excluded
    assert len(e) == 0 and tuple(e.columns) == lib.QUOTE_COLS
    return q

def t_l2_2(R):
    b, a, stale = l2t.synth_quotes(changes=CHG)
    def exact():
        r = {u: fu_quotes(u) for u in ('s', 'ms', 'ns')}; r2 = {u: fu_cex_quotes(u) for u in UNITS}
        return True, f'staleness equal to the constructed values at s, ms, ns (and us; through cex_quotes at all four): {int((stale > 0).sum())} stale rows, maximum {int(stale.max())} minutes'
    R.run('L2-2a', 'exact staleness on synthetic quotes at three units', exact)
    def ab():
        frames = {'cex_bid': alt_frame_of(b, 's'), 'cex_ask': alt_frame_of(a, 's')}
        old = l2t.v011_func('lib.py', 'cex_quotes', dict(_alt_frame=lambda src, d0, d1: frames[src]))
        before = float(old().stale_min.max())
        e0 = {k: v.iloc[:0] for k, v in frames.items()}; old_e = l2t.v011_func('lib.py', 'cex_quotes', dict(_alt_frame=lambda src, d0, d1: e0[src]))
        try: old_e(); before_empty = 'no exception'
        except Exception as ex: before_empty = type(ex).__name__
        with use_store(FakeStore(alt={'cex_bid': b, 'cex_ask': a})):
            after = float(lib.cex_quotes('2024-09-30', '2024-10-02').stale_min.max()); e = lib.cex_quotes('2024-01-01', '2024-01-05')
        return after == stale.max() and len(e) == 0, f'maximum staleness on the seconds index: before (V0.11) {before}, after {after} (constructed {stale.max()}); empty range: before {before_empty}, after an empty frame with columns {list(e.columns)}'
    R.run('L2-2ac', 'before/after: staleness 0 on every row and an exception on an empty range (V0.11) vs exact values and an empty frame', ab)
    # the registered check of L2-2 on the stored quotes (equality with b_D3_fix1.stale_minutes and D3's printed counts, whole quote
    # span) is the S3 check L2-2b-D3counts (t_s3, D-V12-L2-1); L2-2b is the same identity on the days before S3, kept as an additional check
    real_checks(R, 'store', [('L2-2b', "additional check (no S3): equality with b_D3_fix1.stale_minutes on the stored quotes of the CEX.IO fit and held windows (2024-09-30..2025-12-08)", stored),
                             ('L2-2c-real', 'no exception before 2024-09-30 on the real store', early)], 'needs the real store through the V0.12 snapshot (L2-16 not built yet)')

def early():
    with l2t.no_s3() as g: e = lib.cex_quotes('2024-01-01', '2024-01-05')
    return len(e) == 0 and tuple(e.columns) == lib.QUOTE_COLS and g.max_day() < l2t.S3_DAY, f'rows {len(e)}, columns {list(e.columns)}; store requests before S3 only {g.max_day() < l2t.S3_DAY}'

# the CEX.IO windows of PREREG-2 2.3 before S3: fit 2024-09-30..2025-06-30 and held 2025-07-01..2025-12-08 (day1 exclusive)
PRE_S3_QUOTES = ('2024-09-30', '2025-12-09')
PRE_S3_BOOK = ('2024-09-29', '2025-12-09')      # one Bitstamp day before the first quote (A10's pre-quote pad)

def stored():
    """L2-2b, the additional check on the stored quotes before S3 (the registered check on the whole quote span is d3_counts, an S3
    check): row-by-row equality of lib.cex_quotes' staleness with b_D3_fix1.stale_minutes, and on the minute grid of the same span the
    maximum and the share of minutes stale >= 15 minutes from the two code paths (booleans, counts and the maximum difference only)"""
    st = l2t.v011_func('b_D3_fix1.py', 'stale_minutes')
    with l2t.no_s3() as g: q = lib.cex_quotes(*PRE_S3_QUOTES)
    s_old = st(q)
    eq = bool(np.array_equal(q.stale_min.values, s_old.values)); mx = float(np.max(np.abs(q.stale_min.values - s_old.values)))
    grid = pd.date_range(lib.T(PRE_S3_QUOTES[0]), lib.T(PRE_S3_QUOTES[1]), freq='min', inclusive='left')
    gn = q.stale_min.reindex(grid).values.astype(float); go = s_old.reindex(grid).values.astype(float)
    max_eq = bool(np.nanmax(gn) == np.nanmax(go)); share_eq = bool(np.mean(gn >= 15) == np.mean(go >= 15))
    pre = bool(q.index[-1] < lib.S3[0]) and g.max_day() <= l2t.S3_DAY
    return eq and max_eq and share_eq and pre, (f'row-by-row equal {eq} (maximum difference {mx}); on the pre-S3 minute grid ({len(grid)} minutes) the maximum '
                                                 f'staleness equal {max_eq} and the share stale >= 15 minutes equal {share_eq}; rows {len(q)}, all before S3 {pre}')

# ===================================================================================================================== L2-3 replay_book
def synth_m_q(unit):
    M = l2t.synth_minutes('2024-09-29', 3, missing=(1500, 1501, 3000), flag1=(10, 2000))
    b, a, _ = l2t.synth_quotes('2024-09-30', 2, changes=CHG)
    m = pd.DataFrame({'open': M['o'], 'high': M['h'], 'low': M['l'], 'close': M['c'], 'volume': M['vs'] / 1e8, 'flag': M['flag']},
                     index=pd.to_datetime(M['em'] * 60, unit='s', utc=True).as_unit(unit))
    q = lib.quotes_frame(alt_frame_of(b, unit), alt_frame_of(a, unit))
    return M, (b, a), m, q

def check_stamps(B, Tr):
    t = B.t.values.astype(np.int64); ts = np.array([int(x.timestamp()) for x in B.index.to_pydatetime()], np.int64)
    assert np.all(np.diff(t) > 0), 'book t not strictly increasing'
    assert np.all((t - 60) % 60 == 0), 'book t not minute-aligned'
    assert np.array_equal(t - 60, ts), 'book t - 60 differs from the minute epoch second'
    tt = Tr.t.values.astype(np.int64); assert np.array_equal(tt - 60, np.array([int(x.timestamp()) for x in Tr.index.to_pydatetime()], np.int64))
    return True

@four_units('lib.replay_frames')
def fu_replay_frames(unit):
    M, _, m, q = synth_m_q(unit)
    B, Tr = lib.replay_frames(m, q); check_stamps(B, Tr)
    assert len(B) == len(m) + 3, 'the three quote minutes without a Bitstamp minute are added'   # missing 1500, 1501, 3000 fall inside the quotes
    return lib.replay_rows(B, Tr)

@four_units('lib.replay_book', 'lib.minutes')
def fu_replay_book(unit):
    M, (b, a), m, q = synth_m_q('s')
    with use_store(FakeStore(m1=M, alt={'cex_bid': b, 'cex_ask': a})):
        book, trades, B, Tr = lib.replay_book(pd.Timestamp('2024-09-29', tz='UTC').as_unit(unit), pd.Timestamp('2024-10-02', tz='UTC').as_unit(unit))
        pre = lib.replay_book(pd.Timestamp('2024-09-29', tz='UTC').as_unit(unit), pd.Timestamp('2024-09-30', tz='UTC').as_unit(unit))
    check_stamps(B, Tr); check_stamps(pre[2], pre[3])
    assert len(pre[0]) == 1440 and np.allclose(pre[2].bid.values, m.close.values[:1440] * (1 - 2.2e-4)) and np.allclose(pre[2].ask.values, m.close.values[:1440] * (1 + 2.2e-4)), 'a quote-less day falls back to the pad'
    return [book, trades, pre[0], pre[1]]

def t_l2_3(R):
    def ab():
        M, (b, a), m, q = synth_m_q('s')
        oldq = l2t.v011_func('lib.py', 'cex_quotes', dict(_alt_frame=lambda src, d0, d1: {'cex_bid': alt_frame_of(b, 's'), 'cex_ask': alt_frame_of(a, 's')}[src]))
        old = l2t.v011_func('lib.py', 'replay_book', dict(minutes=lambda d0, d1: m, cex_quotes=oldq))
        _, _, Bo, _ = old('2024-09-29', '2024-10-02', rows=False)
        Bn, Tn = lib.replay_frames(m, q)
        before = sorted(set(Bo.t.astype(np.int64).tolist()))[:3]; check_stamps(Bn, Tn)
        return len(set(Bo.t.tolist())) == 1, f'book t on a seconds index: before (V0.11) distinct values {len(set(Bo.t.tolist()))} {before}; after strictly increasing, minute-aligned, t - 60 = the minute epoch second on all {len(Bn)} rows'
    R.run('L2-3a', 't strictly increasing and minute-aligned (before: every row t = 61)', ab)
    def units():
        r = l2t.run_four(['lib.replay_frames', 'lib.replay_book'])
        ok = all(eq for v in r.values() for _, _, eq in v)
        return ok, f'identical rows with the minute index cast to s, ms, us, ns: {ok}; a quote-less range uses the 2.2 bp pad without raising'
    R.run('L2-3c', 'same output at four units', units)
    def d9_synth():
        M, (b, a), m, q = synth_m_q('s')
        class Shim:
            T = staticmethod(lib.T)
            @staticmethod
            def minutes(d0, d1):
                with use_store(FakeStore(m1=M)): return lib.minutes(d0, d1)
            @staticmethod
            def cex_quotes(d0, d1):
                with use_store(FakeStore(alt={'cex_bid': b, 'cex_ask': a})): return lib.cex_quotes(d0, d1)
        d9 = l2t.v011_func('b_D9.py', 'replay_book_d9', dict(lib=Shim, CEX0=lib.T('2024-09-30')))
        d10 = l2t.v011_func('b_D10.py', 'replay_book_d10', dict(lib=Shim, TT=lib.T))
        out = []
        for d0, d1 in (('2024-09-29', '2024-10-02'), ('2024-09-29', '2024-09-30')):
            t0, t1 = lib.T(d0), lib.T(d1)
            with use_store(FakeStore(m1=M, alt={'cex_bid': b, 'cex_ask': a})): book, trades, B, Tr = lib.replay_book(t0, t1)
            bk9, tr9 = d9(t0, t1); B10, tr10 = d10(t0, t1)
            bk10 = [tuple(float(v) for v in r) for r in B10[['t', 'bid', 'ask', 'bq1', 'aq1', 'b1', 'a1']].itertuples(index=False)]
            out.append(book == bk9 == bk10 and trades == tr9 == tr10)
        return all(out), f'rows equal replay_book_d9 and replay_book_d10 on synthetic days (with quotes, quote-less): {out}'
    R.run('L2-3b-synth', 'equality with replay_book_d9 / _d10 on synthetic days (beside the pinned-day check)', d9_synth)
    real_checks(R, 'store', [('L2-3b', 'equality with replay_book_d9 / _d10 on the pinned day 2025-03-03', l2_3b_real)], 'needs the real store through the V0.12 snapshot (L2-16 not built yet)')
    # the registered A10 (V0.11's A10 as V0.11 wrote it, on the whole quote span) is the S3 check A10-S3 (t_s3, D-V12-L2-1); A10 here is
    # the same check on the days before S3, kept as an additional check
    real_checks(R, 'venue', [('A10', "additional check (no S3): V0.11's A10 under the repaired library on the CEX.IO fit and held windows (2024-09-29..2025-12-08)", a10),
                             ('A10b', "on the pinned day the replay venue's fill times differ from the send times by whole minutes", a10b)],
                'needs the real store and the replay venue (replayvenue.py, livebot.py) in the V0.12 snapshot (L2-16 not built yet)')

PIN = ('2025-03-03', '2025-03-04')
def l2_3b_real():
    d9 = l2t.v011_func('b_D9.py', 'replay_book_d9', dict(lib=lib, CEX0=lib.T('2024-09-30')))
    d10 = l2t.v011_func('b_D10.py', 'replay_book_d10', dict(lib=lib, TT=lib.T))
    t0, t1 = lib.T(PIN[0]), lib.T(PIN[1])
    with l2t.no_s3():
        book, trades, B, Tr = lib.replay_book(t0, t1); check_stamps(B, Tr)
        bk9, tr9 = d9(t0, t1); B10, tr10 = d10(t0, t1)
    bk10 = [tuple(float(v) for v in r) for r in B10[['t', 'bid', 'ask', 'bq1', 'aq1', 'b1', 'a1']].itertuples(index=False)]
    e9 = book == bk9 and trades == tr9; e10 = book == bk10 and trades == tr10
    return e9 and e10, f'equal to replay_book_d9 {e9}, to replay_book_d10 {e10}; rows {len(book)}; stamps checked'

def a10_core(B, q, m, book, trades):
    """the conditions of V0.11's A10 (research_V0.11/test_lib.py) on loaded frames: the replay book B holds every quote minute of q
    with identical bid and ask; before the first quote it is the Bitstamp close of m -+ 2.2 bp; the replay venue on the pinned day's
    rows accepts a resting post-only bid and fills a marketable limit. Returns (V0.11's `ok`, the detail text)."""
    j = B.reindex(q.index); cover = int(j.bid.notna().sum()); eq = bool(np.array_equal(j.bid.values, q.bid.values) and np.array_equal(j.ask.values, q.ask.values))
    pre = B[B.index < q.index[0]]; mc = m.close.reindex(pre.index)
    pad_ok = bool(mc.notna().all() and np.allclose(pre.bid.values, mc.values * (1 - 2.2e-4)) and np.allclose(pre.ask.values, mc.values * (1 + 2.2e-4)))
    RV = lib.snap('replayvenue'); LB = lib.snap('livebot')
    v = RV.ReplayVenue(book, trades, limits=LB.Limits({'baseMin': .00026, 'quoteMin': 10.}), fm=0., ft=0., bal={'USD': 1000., 'BTC': 0.})
    t0 = book[0][0]; v.step(t0 + 60); qd = v._quote()
    o1 = v.place('a10-1', 'buy', 'Limit', .001, price=qd['bid'], extra={'postOnly': True}); o2 = v.place('a10-2', 'buy', 'Limit', .001, price=qd['ask'] * 1.001)
    for k in range(1, 240): v.step(t0 + 60 + 60 * k)
    accepted = o1['status'] in ('open', 'filled') and o2['status'] == 'filled'
    return eq and cover == len(q) and pad_ok and accepted, f'quote minutes {len(q)} covered {cover}; bid/ask identical {eq}; pre-quote pad ({len(pre)} minutes) {pad_ok}; venue accepts {accepted}'

def a10():
    """A10, the additional check on the days before S3: V0.11's A10 on the CEX.IO fit and held windows (the registered A10, on the whole
    quote span, is a10_full, an S3 check). L2 fix round of R1: the first version read replay_book('2024-09-29', '2026-12-10') and every
    quote, S3 included, without a vault opening"""
    with l2t.no_s3() as g:
        _, _, B, _ = lib.replay_book(*PRE_S3_BOOK, rows=False); q = lib.cex_quotes(*PRE_S3_QUOTES)
        m = lib.minutes('2024-09-29', '2024-10-01'); book, trades, _, _ = lib.replay_book(*PIN)
    ok, det = a10_core(B, q, m, book, trades)
    before_s3 = bool(B.index[-1] < lib.S3[0] and q.index[-1] < lib.S3[0]) and g.max_day() <= l2t.S3_DAY
    return ok and before_s3, f'{det}; every row before S3 {before_s3}'

def venue_fills(RV, LB, book, trades, n=12, gap_min=97):
    """resting post-only limits (buy at the bid, sell at the ask, alternately) sent every gap_min minutes on a replay venue; returns
    {cid: (send time, first fill time or None)}; fill times are the trade rows' t at which the venue filled them"""
    v = RV.ReplayVenue(book, trades, limits=LB.Limits({'baseMin': .00026, 'quoteMin': 10.}), fm=0., ft=0., bal={'USD': 1e5, 'BTC': 10.}, t0=book[0][0])
    fills = {}; orig = v._trade
    def trade(tr):
        before = {c: o['filled'] for c, o in v.ords.items()}
        orig(tr)
        for c, o in v.ords.items():
            if o['filled'] > before.get(c, 0.) and c not in fills: fills[c] = float(tr[0])
    v._trade = trade
    t0 = float(book[0][0]); sends = {}
    for k in range(n):
        tk = t0 + 60 * (1 + gap_min * k); v.step(tk); qd = v._quote(); side = 'buy' if k % 2 == 0 else 'sell'
        o = v.place(f'a10b-{k}', side, 'Limit', .001, price=qd['bid'] if side == 'buy' else qd['ask'], extra={'postOnly': True})
        if o['status'] == 'open': sends[f'a10b-{k}'] = tk
    v.step(t0 + 86400 + 3600)
    return {c: (s, fills.get(c)) for c, s in sends.items()}

def a10b():
    with l2t.no_s3(): book, trades, B, Tr = lib.replay_book(*PIN)
    check_stamps(B, Tr)
    RV = lib.snap('replayvenue'); LB = lib.snap('livebot')
    r = venue_fills(RV, LB, book, trades); have = {c: (s, f) for c, (s, f) in r.items() if f is not None}
    whole = all((f - s) % 60 == 0 and f > s for s, f in have.values())
    distinct = len({f for _, f in have.values()}) == len(have) and len(have) >= 2 and not any(f == 61. for _, f in have.values())
    # before: the same orders on V0.11's rows (every row t = 61)
    oldq = l2t.v011_func('lib.py', 'cex_quotes', dict(_alt_frame=lib._alt_frame))
    old = l2t.v011_func('lib.py', 'replay_book', dict(minutes=lib.minutes, cex_quotes=oldq))
    with l2t.no_s3(): bo, tro, Bo, _ = old(*PIN)
    distinct_t = len(set(Bo.t.tolist()))
    try: ro = venue_fills(RV, LB, bo, tro); before = f'{sum(f is not None for _, f in ro.values())} of {len(ro)} filled'
    except Exception as e: before = f'{type(e).__name__}'
    return whole and distinct, f'after: {len(have)} of {len(r)} resting orders filled, fill - send in whole minutes and > 0 {whole}, fill times distinct and none at t = 61 {distinct}; before (V0.11 rows, {distinct_t} distinct t): {before}'

# ===================================================================================================================== the S3 checks (D-V12-L2-1)
# The two registered checks of this file that need S3 data, as PREREG-2 and V0.11 wrote them. Each reads every stored quote, so each is
# called only with the vault open: in the acceptance run through under_vault (lib.s3_reads: refused unless the real register holds the
# batch's vault_open line), and in every run on a synthetic store under a throw-away vault line (s3_dry). Called with no vault open they
# raise lib.S3Refused before the store is queried (lib's guard on a loader called without a window).
D3_MAX_MIN, D3_SHARE_PCT = 322., .89       # D3's printed counts (PREREG-2 L2-2): maximum 322 minutes; 0.89% of minutes stale >= 15 minutes
D3_GRID_DAY0 = '2024-09-30'                # b_D3.Quotes: the minute grid from 2024-09-30 00:00 to the end of the last quote day
A10_BOOK = ('2024-09-29', '2026-12-10')    # V0.11's A10: the replay book from one Bitstamp day before the first quote to the end of the quotes
A10_PAD = ('2024-09-29', '2024-10-01')     # V0.11's A10: the Bitstamp minutes of the pre-quote pad
D3_DESC = ("REGISTERED check of L2-2 on the stored quotes (S3 check): on every stored quote (2024-09-30..2026-12-09) equality with b_D3_fix1.stale_minutes "
           "and D3's printed counts (maximum 322 minutes; 0.89% of minutes stale >= 15 minutes)")
A10_DESC = "REGISTERED check (S3 check): V0.11's A10 as V0.11 wrote it, on the whole quote span (the replay book of 2024-09-29..2026-12-09 against every quote minute)"

def d3_counts(want_max=D3_MAX_MIN, want_share_pct=D3_SHARE_PCT, grid_day0=D3_GRID_DAY0, stored_json=True):
    """L2-2's registered acceptance test on the stored quotes (PREREG-2 L2.1; as the first version of this file ran it), on every
    stored quote: (1) row-by-row equality of lib.cex_quotes' staleness with b_D3_fix1.stale_minutes; (2) D3's printed counts on D3's
    own grid (b_D3.Quotes: every minute from grid_day0 to the end of the last quote day; b_D3_fix1.main: np.nanmax of the staleness
    and np.nanmean(staleness >= 15) on that grid): the maximum equals want_max and the share, in percent to two decimals, equals
    want_share_pct. Beside them, not a criterion: whether both equal the values stored in out/D3/D3_fix1.json exactly. The defaults
    are the registered values; s3_dry passes the values constructed for its synthetic quotes. Booleans, counts and the maximum
    difference only. It reads S3: the vault must be open (under_vault, or s3_dry's throw-away vault on a synthetic store)."""
    st = l2t.v011_func('b_D3_fix1.py', 'stale_minutes')
    q = lib.cex_quotes(); s_old = st(q)
    eq = bool(np.array_equal(q.stale_min.values, s_old.values)); mx = float(np.max(np.abs(q.stale_min.values - s_old.values)))
    t0 = lib.T(grid_day0); nday = int((q.index[-1].normalize() - t0) / pd.Timedelta(days=1)) + 1
    grid = pd.date_range(t0, periods=nday * 1440, freq='min')
    g = q.stale_min.reindex(grid).values.astype(float); go = s_old.reindex(grid).values.astype(float)
    gmax = float(np.nanmax(g)); share = float(np.nanmean(g >= 15)); n15 = int(np.sum(g >= 15))
    m_ok = gmax == float(want_max); s_ok = round(100 * share, 2) == want_share_pct
    old_same = bool(float(np.nanmax(go)) == gmax and float(np.nanmean(go >= 15)) == share)
    det = (f"rows {len(q):,}, row-by-row equal {eq} (maximum difference {mx}); D3's grid of {len(grid):,} minutes ({nday} days): maximum staleness equals {want_max:g} minutes "
           f"{m_ok}; minutes stale >= 15: {n15:,}, their share rounds to {want_share_pct}% {s_ok}; the same two numbers from b_D3_fix1.stale_minutes {old_same}")
    if stored_json:
        c = json.load(open(os.path.join(l2t.V011, 'out', 'D3', 'D3_fix1.json'), encoding='utf-8'))['staleness_check']
        det += f"; equal to the values stored in out/D3/D3_fix1.json exactly: maximum {gmax == c['corrected_max']}, share {share == c['corrected_share_ge15']} (shown, not a criterion)"
    return eq and m_ok and s_ok and old_same, det

def a10_full(book=A10_BOOK, pad=A10_PAD, pin=PIN, stored_json=True):
    """V0.11's A10 as V0.11 wrote it (research_V0.11/test_lib.py A10), under the repaired library: the replay book of `book` against
    every stored quote minute (lib.cex_quotes() without a window), the pre-quote pad from the Bitstamp minutes of `pad`, the replay
    venue on the pinned day. The pass rule is V0.11's `ok` (a10_core). Beside it, not a criterion: whether the number of quote minutes
    equals the one V0.11 stored (out/L/acceptance.json). s3_dry passes the ranges of its synthetic store. It reads S3: the vault must
    be open (under_vault, or s3_dry's throw-away vault on a synthetic store)."""
    _, _, B, _ = lib.replay_book(*book, rows=False); q = lib.cex_quotes()
    m = lib.minutes(*pad); bk, tr, _, _ = lib.replay_book(*pin)
    ok, det = a10_core(B, q, m, bk, tr)
    if stored_json:
        a = json.load(open(os.path.join(l2t.V011, 'out', 'L', 'acceptance.json'), encoding='utf-8'))['A10']
        det += f"; the number of quote minutes equals V0.11's stored A10 ({a['quote_minutes']:,}) {len(q) == a['quote_minutes']} (shown, not a criterion)"
    return ok, det

S3_CHECKS = (('L2-2b-D3counts', D3_DESC, 'store', d3_counts, 'L2-2b'), ('A10-S3', A10_DESC, 'venue', a10_full, 'A10'))

def t_s3(R):
    """the two registered checks that need S3 (D-V12-L2-1 items 1, 2 and 4): the last checks of the file, through l2t.run_s3. Outside the
    acceptance run (no --s3-batch) they are not run: their lines say 'not run here (S3 check, acceptance run only)' and are DEFERRED,
    never PASS. A batch that is not in S3_BATCHES fails both without reading ('L2' too, whose line covers the repair-phase reads)."""
    for cid, desc, kind, fn, pre in S3_CHECKS:
        l2t.run_s3(R, cid, desc, fn, S3_BATCH[0], state='ready' if S3_BATCH[0] is None else (snap_state(kind) if l2t.store_here()[0] else 'absent'),
                   why=(f"it runs once, in the final acceptance run, after lib.register().vault_open('L2 acceptance'), with --s3-batch='L2 acceptance' "
                        f"(D-V12-L2-1 items 1, 2 and 4); {pre} is the same check on the days before S3 and S3-checks-dry runs this check's code on a synthetic store"))

DRY_CHG = {0: 'both', 3: 'bid', 700: 'ask', 2000: 'both', 2900: 'bid', 4000: 'ask', 5000: 'both', 5740: 'bid'}
DRY_BATCH = 'L2 test on a synthetic store'

def s3_dry():
    """the code of the two S3 checks on a synthetic store that runs across the start of S3 (minutes 2025-12-06..2025-12-10, quotes
    2025-12-07..2025-12-10; a store file in the bot's own format behind lib's guard; no real data), so that it is verified before
    its one real run: (1) with no vault open both checks are refused before any request reaches the snapshot's Store; (2) under a
    throw-away vault line (l2t.temp_vault: the real store and the real files stay closed) both hold with the values constructed for
    the synthetic quotes, and each fails when a constructed value or range is changed; (3) through under_vault, the acceptance run's
    path, a batch without its vault_open line in the real register is refused and nothing is read; (4) t_s3 runs neither check for
    a batch name that is not one of S3_BATCHES ('L2' included, although the register holds its line), and for the acceptance run's
    own name it reaches lib.s3_reads, which refuses while the register lacks that line."""
    H = lib.snap('histstore')
    M = l2t.synth_minutes('2025-12-06', 5, missing=(1500, 1501), flag1=(10, 2000)); b, a, stale = l2t.synth_quotes('2025-12-07', 4, changes=DRY_CHG)
    pth = l2t.sqlite_store('r1_s3dry', M, alt={'cex_bid': b, 'cex_ask': a}, derive=False)
    book = ('2025-12-06', '2025-12-11'); pad = ('2025-12-06', '2025-12-08'); pin = ('2025-12-08', '2025-12-09')
    want_max = float(stale.max()); want_pct = round(100 * float(np.mean(stale >= 15)), 2)
    d3 = lambda **k: d3_counts(**dict(dict(want_max=want_max, want_share_pct=want_pct, grid_day0='2025-12-07', stored_json=False), **k))
    a10f = lambda **k: a10_full(**dict(dict(book=book, pad=pad, pin=pin, stored_json=False), **k))
    def outcome(fn):
        try: fn(); return 'ran'
        except lib.S3Refused: return 'S3Refused'
    with use_store(lib.guarded_store(pth)):
        with l2t.counted(H.Store, 'm1', 'alt', 'bars', 'last_min', 'frame') as calls:
            closed = {'d3_counts': outcome(d3), 'a10_full': outcome(a10f)}; reached = len(calls)
        with l2t.temp_vault(DRY_BATCH):
            ok1, det1 = d3(); ok2, det2 = a10f()
            wrong = {'maximum + 1': d3(want_max=want_max + 1)[0], 'share + 0.01': d3(want_share_pct=round(want_pct + .01, 2))[0],
                     'A10 with the pad read from another day': a10f(pad=('2025-12-09', '2025-12-10'))[0]}
            in_s3 = int((lib.cex_quotes().index >= lib.S3[0]).sum())
        shut = lib.s3_batch() is None
        with l2t.counted(H.Store, 'm1', 'alt') as calls2:
            unreg = outcome(lambda: under_vault('L2 dry run without a vault line', d3))
            # t_s3's rule on the batch name: 'L2' has a vault_open line in the real register (the repair-phase reads), and still no S3
            # check may run under it. Tried here with lib's store pointed at the synthetic file, so that nothing real could be read
            # even if the rule failed; S3_BATCH is put back afterwards
            keep = S3_BATCH[0]; names = {}
            try:
                for nm_ in ('L2', 'L2 acceptance (typo)', DRY_BATCH):
                    S3_BATCH[0] = nm_; Q = l2t.Results('R1-s3-name-rule')          # a scratch result list; its lines are not printed
                    with contextlib.redirect_stdout(io.StringIO()): t_s3(Q)
                    names[nm_] = sorted({(r['status'], r['detail'].startswith('not run: --s3-batch=')) for r in Q.rows})
                # the acceptance run's own name passes that rule and reaches lib.s3_reads, which refuses while the register lacks its
                # line (tried only while it does; the store in use is still the synthetic file)
                acc = S3_BATCHES[0]; acc_line = lib.vault_registered(acc)
                if not acc_line:
                    S3_BATCH[0] = acc; Q = l2t.Results('R1-s3-name-rule')
                    with contextlib.redirect_stdout(io.StringIO()): t_s3(Q)
                    here = l2t.store_here()[0]            # without the bot's store on this machine both checks are DEFERRED before the vault is asked (finding B-11)
                    acc_ok = len(Q.rows) == 2 and all((r['status'] == 'FAIL' and r['detail'].startswith('S3Refused')) if here else r['status'] == 'DEFERRED' for r in Q.rows)
                else: acc_ok = True
            finally: S3_BATCH[0] = keep; l2t.Results.LAST.pop('R1-s3-name-rule', None)
            reached2 = len(calls2)
        name_rule = all(v == [('FAIL', True)] for v in names.values()) and len(names) == 3 and acc_ok
    ok = (all(v == 'S3Refused' for v in closed.values()) and reached == 0 and ok1 and ok2 and not any(wrong.values()) and in_s3 > 0 and shut
          and unreg == 'S3Refused' and reached2 == 0 and name_rule and lib.s3_batch() is None)
    return ok, (f"synthetic store across the start of S3 ({in_s3:,} of its quote rows are dated 2025-12-09 or later; no real data). No vault open: {closed}, requests that reached "
                f"the snapshot's Store {reached}. Under a throw-away vault line: d3_counts holds with the constructed maximum {want_max:g} and share {want_pct}% {ok1} [{det1}]; "
                f"a10_full holds {ok2} [{det2}]; with a changed value they fail {wrong}; the vault is closed afterwards {shut}. The acceptance run's path (under_vault) for a "
                f"batch without its line in the real register: {unreg}; t_s3 run with a batch name outside {list(S3_BATCHES)} (among them 'L2', whose line the register holds "
                f"for the repair-phase reads): both S3 checks FAIL without running, and with the acceptance run's own name "
                + ("they are refused by lib.s3_reads while the register lacks its line" if not acc_line else "(its line is in the register now: not tried here)")
                + f" {name_rule}; requests that reached the Store in these attempts {reached2}")

# ===================================================================================================================== the S3 guard (L2 fix round of R1)
REAL_STORE_CHECKS = ('stored', 'early', 'l2_3b_real', 'a10', 'a10b')
LOADERS = ('cex_quotes', 'minutes', 'replay_book', '_alt_frame', 'binance_minutes', 'frame', 'frame28', 'phase_grid', 'daily_close', 'rv5_daily')

def t_no_s3(R):
    def guard():
        # synthetic quotes and minutes that run into S3 (2025-12-07 .. 2025-12-10), in a fake store: no real data are read here
        M = l2t.synth_minutes('2025-12-07', 4); b, a, _ = l2t.synth_quotes('2025-12-07', 4)
        first = {}
        with use_store(FakeStore(m1=M, alt={'cex_bid': b, 'cex_ask': a})):
            for nm, call in (('cex_quotes()', lambda: lib.cex_quotes()), ("replay_book('2024-09-29', '2026-12-10')", lambda: lib.replay_book('2024-09-29', '2026-12-10', rows=False)),
                             ('minutes()', lambda: lib.minutes()), ("cex_quotes('2025-12-09', '2025-12-11')", lambda: lib.cex_quotes('2025-12-09', '2025-12-11'))):
                with l2t.no_s3():
                    try: call(); first[nm] = 'read'
                    except l2t.S3Refused: first[nm] = 'refused'
            with l2t.no_s3() as g:
                q = lib.cex_quotes(*PRE_S3_QUOTES); _, _, B, _ = lib.replay_book(*PRE_S3_BOOK, rows=False); lib.replay_book(*PIN)
            after_ok = g.max_day() <= l2t.S3_DAY and len(q) == 2 * 1440 and B.index[-1] < lib.S3[0]
        before_ok = all(v == 'refused' for v in first.values())
        # every loader call in the real-store checks names its range (no bare cex_quotes() as in the first version)
        tree = ast.parse(open(os.path.abspath(__file__), encoding='utf-8').read()); bare = []
        found = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name in REAL_STORE_CHECKS]
        for fn in found:
            for c in ast.walk(fn):
                if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and c.func.attr in LOADERS and isinstance(c.func.value, ast.Name) and c.func.value.id == 'lib' and not c.args:
                    bare.append((fn.name, c.lineno))
        all_found = sorted({n.name for n in found}) == sorted(REAL_STORE_CHECKS)
        # the two S3 check functions read the whole quote span by design; they are named only in S3_CHECKS (run by t_s3 through
        # under_vault, which opens the registered vault) and in s3_dry (a throw-away vault on a synthetic store)
        S3F = ('d3_counts', 'a10_full'); fn_nodes = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
        in_fn = {id(c) for fn in fn_nodes for c in ast.walk(fn) if isinstance(c, ast.Name) and c.id in S3F}
        refs_fn = sorted({fn.name for fn in fn_nodes for c in ast.walk(fn) if isinstance(c, ast.Name) and c.id in S3F})
        top = [nd for nd in tree.body if any(isinstance(c, ast.Name) and c.id in S3F and id(c) not in in_fn for c in ast.walk(nd))]
        top_ok = len(top) == 1 and isinstance(top[0], ast.Assign) and [t.id for t in top[0].targets if isinstance(t, ast.Name)] == ['S3_CHECKS']
        s3_refs_ok = refs_fn == ['s3_dry'] and top_ok
        return before_ok and after_ok and not bare and all_found and s3_refs_ok, (
            f"the first version's requests under the guard (fake store; before): {first}; this version's ranges (after): last requested day {g.max_day()} <= first S3 day "
            f"{l2t.S3_DAY} {after_ok}; loader calls without a range in {list(REAL_STORE_CHECKS)}: {bare}; the two S3 check functions {list(S3F)} are named only in S3_CHECKS "
            f"(run under the registered vault) and in s3_dry (a synthetic store) {s3_refs_ok}")
    R.run('no-S3', 'the checks outside the acceptance run read no S3 day: the S3 guard refuses an open or S3 range before the store is queried (PREREG-2 2.3, 2.9; D-V12-L2-1)', guard)
    real_checks(R, 'venue', [('S3-checks-dry', "the two S3 checks' code is verified on a synthetic store before its one real run: refused with no vault open, correct under a vault line, "
                              "refused for a batch without its line or with another batch's name", s3_dry)], "needs the snapshot's histstore, replayvenue and livebot (L2-16 not built yet)", store=False)

def t_snapshot(R):
    """A8-snapshot (L2 completion round of R1, the R1 verifier's finding 10): the real-store checks of this file call lib.store() and
    lib.snap() directly, and the first versions only looked at whether the snapshot's files exist. The snapshot must match
    out/app_snapshot.sha256 (the A8 analogue's hash check) before any check uses it; on a changed snapshot every real-store check
    fails without running (real_checks, t_s3)."""
    desc = 'before any real-store check uses the app snapshot, every file of it matches out/app_snapshot.sha256 (the A8 analogue); a changed snapshot is refused'
    st = snap_state('venue')
    if st == 'absent': R.deferred('A8-snapshot', desc, 'the V0.12 snapshot (L2-16) is not built yet'); return
    def f():
        ok, det = l2t.snapshot_verified(refresh=True)
        d = os.path.join(l2t.TMPD, 'snap_changed'); shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(lib.SNAP, d, ignore=shutil.ignore_patterns('__pycache__'))
        with open(os.path.join(d, 'tf28.py'), 'a', encoding='utf-8') as fh: fh.write('\n# one changed line\n')
        real = lib.SNAP; lib.SNAP = d
        try:
            before = l2t.snapshot_ready('venue', verify=False)            # the first versions' test: the files exist
            try: l2t.snapshot_ready('venue'); after = 'accepted'
            except l2t.SnapshotMismatch: after = 'SnapshotMismatch'
            state = snap_state('venue'); bad = l2t.snapshot_verified()[1]
        finally:
            lib.SNAP = real; l2t._SNAP_OK.pop(os.path.abspath(d), None); shutil.rmtree(d, ignore_errors=True)
        again = l2t.snapshot_ready('venue')
        return ok and st == 'ready' and before is True and after == 'SnapshotMismatch' and state not in ('ready', 'absent') and again, (
            f"the snapshot: {det}; a copy with one line added to tf28.py: accepted by the first versions' existence test (before) {before}, now {after} "
            f"(a real-store check then fails without running; {bad}); the real snapshot is accepted again {again}")
    R.run('A8-snapshot', desc, f)

# ===================================================================================================================== L2-12 tz-aware inputs
@four_units('lib.T')
def fu_T(unit):
    base = pd.Timestamp('2024-09-30 13:05:00').as_unit(unit)
    forms = [lib.T('2024-09-30 13:05'), lib.T(base), lib.T(base.tz_localize('UTC')), lib.T(base.tz_localize('UTC').tz_convert('Asia/Jerusalem')),
             lib.T(pd.Timestamp('2024-09-30 15:05:00+02:00').as_unit(unit)), lib.T(dt.datetime(2024, 9, 30, 13, 5, tzinfo=UTC)), lib.T(np.datetime64('2024-09-30T13:05:00', unit))]
    assert all(f == forms[0] for f in forms) and all(str(f.tz) == 'UTC' for f in forms), [str(f) for f in forms]
    assert lib.epoch_s(forms[3]) == epoch(2024, 9, 30, 13, 5)
    return [f.value for f in forms]

@four_units('lib_engine.monthly_deposits')
def fu_deposits(unit):
    s = pd.Timestamp('2024-01-15 10:00').as_unit(unit); e = pd.Timestamp('2024-06-03').as_unit(unit)
    a = LE.monthly_deposits(s, 85., e); b = LE.monthly_deposits(s.tz_localize('UTC'), 85., e.tz_localize('UTC').tz_convert('America/New_York'))
    c = LE.monthly_deposits('2024-01-15 10:00', 85., '2024-06-03')
    assert a == b == c and [d.strftime('%Y-%m-%d') for d, _ in a][:2] == ['2024-02-01', '2024-03-01'] and all(str(d.tz) == 'UTC' for d, _ in a)
    return [(d.value, x) for d, x in a]

def t_l2_12(R):
    def ab():
        oldT = l2t.v011_func('lib.py', 'T')
        try: oldT(pd.Timestamp('2024-09-30', tz='UTC')); before = 'no exception'
        except Exception as e: before = type(e).__name__
        class LibShim: T = staticmethod(oldT)
        oldD = l2t.v011_func('lib_engine.py', 'monthly_deposits', dict(lib=LibShim, inputs=None))
        try: oldD('2024-01-15', 85., pd.Timestamp('2024-06-03', tz='UTC')); before_d = 'no exception'
        except Exception as e: before_d = type(e).__name__
        r = l2t.run_four(['lib.T', 'lib_engine.monthly_deposits']); ok = all(eq for v in r.values() for _, _, eq in v)
        return ok, f'lib.T on a tz-aware stamp: before (V0.11) {before}, after the same UTC instant as the tz-naive input; monthly_deposits with a tz-aware end: before {before_d}, after the same deposit dates (naive, UTC-aware, New York-aware; four units)'
    R.run('L2-12', 'tz-naive and tz-aware inputs agree (lib.T, lib._day, lib_engine.monthly_deposits)', ab)

@four_units('lib._day', 'lib.frame')
def fu_day(unit):
    x = pd.Timestamp('2024-09-30 23:30').as_unit(unit)
    days = [lib._day(x), lib._day(x.tz_localize('UTC')), lib._day(x.tz_localize('UTC').tz_convert('Asia/Tokyo')), lib._day('2024-09-30 23:30'), lib._day(19996)]
    assert days == [epoch(2024, 9, 30) // 86400] * 5, days
    with use_store(FakeStore()) as st: r = lib.frame('h4', x, x.tz_localize('UTC') + pd.Timedelta(days=2))
    assert (r['day0'], r['day1']) == (19996, 19998)
    return days

# ===================================================================================================================== L2-11 the zero-variance and dust convention
def t_l2_11(R):
    """the L2-11 checks; lib_stats' fixed-b cache path is pointed at a temporary copy for them and restored afterwards, so that a later
    test file run in the same process (the acceptance run) finds the real cache"""
    real_fb = LS._FB_CACHE
    try: l2_11_checks(R, real_fb)
    finally: LS._FB_CACHE = real_fb

def l2_11_checks(R, real_fb):
    rg = l2t.rngs(4); x = rg[0].standard_normal(600) * .01; y = rg[1].standard_normal(600) * .01
    noise = rg[2].standard_normal(600) * 1e-16
    const = np.full(600, .003); near = .003 + noise; zero = np.zeros(600); dustd = noise
    # The fixed-b tables. This file never writes the real cache (L2-13 owns it): lib_stats reads a temporary copy of it (the primary
    # table, seed-table seed 20262222; simulated into the temporary file if the real cache is not there yet). V0.11's fixedb_t, called
    # here for its t only, reads a temporary copy of V0.11's own stored table (research_V0.11/cache/fixedb_cv.json, V0.11's seed 7: a
    # stored artefact; if that file is absent V0.11's function simulates its own table with its own seed, a replay under D-V12-L2-5).
    LS._FB_CACHE = os.path.join(l2t.TMPD, 'fixedb_cv_r1.json')
    if os.path.isfile(real_fb): shutil.copyfile(real_fb, LS._FB_CACHE)
    V = l2t.load_v011_module('lib_stats.py', 'v011_lib_stats'); V._FB_CACHE = os.path.join(l2t.TMPD, 'fixedb_cv_r1_v011.json')
    v011_fb = os.path.join(l2t.V011, 'cache', 'fixedb_cv.json')
    if os.path.isfile(v011_fb): shutil.copyfile(v011_fb, V._FB_CACHE)

    def guarded_lists():
        a = set(LS.CONVENTION_APPLIES); b = set(LS.CONVENTION_NA); g = set(LS.GUARDED_NAMES)
        return a | b == g and not (a & b), f'{len(a)} guarded statistics apply the convention, {len(b)} have no variance or t (reason each); together exactly the {len(g)} GUARDED_NAMES'
    R.run('L2-11-cover', 'every guarded statistic is either under the convention or listed with the reason it has none', guarded_lists)

    def diffs():
        la = np.abs(x) + .5; lb = la + noise; d = LS.loss_diff(lb, la); d2 = LS.loss_diff(la + .001, la)
        return bool(np.all(d == 0.) and np.allclose(d2, .001) and LS.all_dust(d) and not LS.all_dust(d2)), f'float-noise differences (|d| up to {np.abs(noise).max():.1e}) become exactly 0; a real difference of 0.001 is kept'
    R.run('L2-11-dust', 'abs(d) < 1e-12 is 0 in a loss differential (lib_stats.loss_diff, dust)', diffs)

    def sharpe_():
        b = (V.sharpe(const), V.sharpe(near)); a = (LS.sharpe(const), LS.sharpe(near), LS.sr_moments(near)['sr'], float(LS._v_sharpe(np.vstack([const, near, x]))[0]))
        same = LS.sharpe(x) == V.sharpe(x)
        return a[:3] == (0., 0., 0.) and a[3] == 0. and same, f'Sharpe of a constant / near-constant series: before (V0.11) {b}, after {a[:2]} (sr_moments {a[2]}, vectorized {a[3]}); ordinary series bit-identical {same}'
    R.run('L2-11-sharpe', 'a constant series has Sharpe 0 (also near-constant; vectorized and per-day forms)', sharpe_)

    def tstats():
        out = {}; ok = True
        for nm in ('newey_west', 'fixedb_t'):
            f = getattr(LS, '_' + nm); g = getattr(V, '_' + nm)
            r0, rd, rc, rn, rx = f(zero), f(dustd), f(const), f(near), f(x); bx = g(x)
            ok &= r0['constant'] and rd['constant'] and np.isnan(r0['t']) and r0['p_one'] == 1. and rd['p_one'] == 1.
            ok &= rc['var_floor'] and rc['t'] == 0. and rn['var_floor'] and rn['t'] == 0.
            ok &= rx['t'] == bx['t'] and not rx['constant'] and not rx['var_floor']
            out[nm] = dict(before_near=float(g(near)['t']), before_dust=float(g(dustd)['t']), after_near=rn['t'], after_dust=rd['t'])
        for nm in ('dm_hln',):
            f = LS._dm_hln; g = V._dm_hln
            r0, rd, rn, rx = f(zero), f(dustd), f(near), f(x); bx = g(x)
            ok &= r0['constant'] and rd['constant'] and r0['p_one'] == 1. and rn['var_floor'] and rn['stat'] == 0. and rx['stat'] == bx['stat']
            out[nm] = dict(before_near=float(g(near)['stat']), before_dust=float(g(dustd)['stat']), after_near=rn['stat'], after_dust=rd['stat'])
        yy = x + .002; cw = LS._clark_west(yy, x, x); cw2 = LS._clark_west(yy, x, x + 1e-17)
        ok &= cw['constant'] and cw['p_one'] == 1. and cw2['constant']
        return bool(ok), f't on near-constant / all-dust input, before (V0.11) -> after: ' + '; '.join(f"{k}: {v['before_near']:.3g} / {v['before_dust']:.3g} -> {v['after_near']} / {v['after_dust']}" for k, v in out.items()) + f"; clark_west with identical forecasts constant {cw['constant']}; ordinary series bit-identical"
    R.run('L2-11-t', 'newey_west, fixedb_t, dm_hln, clark_west: dust is 0, all-dust is constant (p = 1), variance <= 1e-18 gives t = 0 flagged', tstats)

    def pairs():
        ok = True; det = []
        for stat in ('mean', 'cvar', 'sharpe'):
            r = LS._paired_boot(x, x, stat, B=300, seed=BOOT); r2 = LS._paired_boot(x, x + noise, stat, B=300, seed=BOOT)
            ok &= r['constant'] and r['p'] == 1. and np.isnan(r['t']) and r2['constant']
        rv = LS._paired_boot(x + .001, x, 'mean', B=300, seed=BOOT); ok &= rv['var_floor'] and rv['t'] == 0.          # a constant nonzero difference
        ro = LS._paired_boot(x, y, 'mean', B=300, seed=BOOT); bo = V._paired_boot(x, y, 'mean', B=300, seed=BOOT); ok &= ro['t'] == bo['t'] and ro['p'] == bo['p']
        det.append(f"paired_boot identical: constant, p 1; constant nonzero difference: t {rv['t']} flagged; ordinary equal to V0.11 {ro['t'] == bo['t']}")
        # R2 (L2-10, V0.11 deviation D-B4-15) moved the automatic block floor from 5 to 10, so this L2-11 identity on ordinary series is
        # checked at one explicit block (the V0.12 automatic block) in both versions; L2-10's own test (test_r2.py) checks the floor
        bl = int(round(max(10., LS.politis_white(x - y))))
        lw = LS._ledoit_wolf_sharpe(x, x, B=100, seed=BOOT); lw2 = LS._ledoit_wolf_sharpe(x, near, B=100, seed=BOOT); lwo = LS._ledoit_wolf_sharpe(x, y, B=100, block=bl, seed=BOOT); lwb = V._ledoit_wolf_sharpe(x, y, B=100, block=bl, seed=BOOT)
        blw = V._ledoit_wolf_sharpe(x, near, B=100, seed=BOOT)['stat']
        ok &= lw['constant'] and lw['p_one'] == 1. and lw2['var_floor'] and lw2['stat'] == 0. and lwo['stat'] == lwb['stat'] and lwo['p_one'] == lwb['p_one']
        det.append(f"ledoit_wolf_sharpe identical: constant; against a near-constant series: before {blw:.3g}, after t 0 flagged; ordinary equal at block {bl} {lwo['stat'] == lwb['stat']}")
        cb = LS._cluster_boot(lambda i: float(np.mean(zero[i])), np.arange(600) // 20, B=200, seed=BOOT); cbo = LS._cluster_boot(lambda i: float(np.mean(x[i])), np.arange(600) // 20, B=200, seed=BOOT)
        cbb = V._cluster_boot(lambda i: float(np.mean(x[i])), np.arange(600) // 20, B=200, seed=BOOT)
        ok &= cb['constant'] and cb['p'] == 1. and cbo['t'] == cbb['t']
        det.append(f"cluster_boot on a zero statistic: constant, p 1 (before t {V._cluster_boot(lambda i: float(np.mean(zero[i])), np.arange(600) // 20, B=200, seed=BOOT)['t']}); ordinary equal {cbo['t'] == cbb['t']}")
        p1 = (x > 0).astype(float); dl = LS._delong(p1, x, x); dl1 = LS._delong(p1, x)
        ok &= dl['constant'] and dl['p_two'] == 1. and dl1['var_floor'] and dl1['z'] == 0.
        det.append(f"delong identical forecasts: constant, p 1; perfect separation: z 0 flagged (before {V._delong(p1, x)['z']})")
        return bool(ok), '; '.join(det)
    R.run('L2-11-pairs', 'paired_boot, ledoit_wolf_sharpe, cluster_boot, delong: identical series constant (p = 1), degenerate variance t = 0 flagged', pairs)

    def families():
        D = np.c_[x, zero, x + .0005, dustd]; s = LS._stepm(D, B=400, seed=BOOT); s2 = LS._stepm(D[:, [0, 2]], B=400, seed=BOOT); sb = V._stepm(D, B=400, seed=BOOT)
        ok = bool(s['constant'][1] and s['constant'][3] and s['p_adj'][1] == 1. and s['p_adj'][3] == 1. and np.array_equal(s['p_adj'][[0, 2]], s2['p_adj']))
        so = LS._stepm(np.c_[x, y], B=400, seed=BOOT); sob = V._stepm(np.c_[x, y], B=400, seed=BOOT); ok &= bool(np.array_equal(so['p_adj'], sob['p_adj']))
        sp = LS._spa(np.c_[zero, dustd, zero], B=300, seed=BOOT); spb = V._spa(np.c_[zero, dustd, zero], B=300, seed=BOOT)
        ok &= sp['p'] == 1. and sp['p_lower'] == 1. and sp['p_upper'] == 1.
        spo = LS._spa(np.c_[x + .001, y], B=300, seed=BOOT); spob = V._spa(np.c_[x + .001, y], B=300, seed=BOOT); ok &= spo['p'] == spob['p'] and spo['T'] == spob['T']
        L = np.c_[x ** 2, x ** 2, y ** 2]; mc = LS._mcs(L[:, :2], B=300, seed=BOOT); mcb = V._mcs(L[:, :2], B=300, seed=BOOT); mco = LS._mcs(np.c_[x ** 2, y ** 2], B=300, seed=BOOT); mcob = V._mcs(np.c_[x ** 2, y ** 2], B=300, seed=BOOT)
        ok &= bool(np.all(mc['p'] == 1.) and mc['constant'] and not mc['var_floor'] and np.array_equal(mco['p'], mcob['p']))
        # L2 fix round of R1 (verifier finding on mcs): members that differ by a fixed amount every day have a degenerate variance (t = 0,
        # p = 1 by the t = 0 rule) but are not identical: var_floor only, never `constant`
        sh = LS._mcs(np.c_[x ** 2, x ** 2, x ** 2 + .001], B=300, seed=BOOT); shb = V._mcs(np.c_[x ** 2, x ** 2, x ** 2 + .001], B=300, seed=BOOT)
        ok &= bool(np.all(sh['p'] == 1.) and not sh['constant'] and sh['var_floor'])
        return bool(ok), (f"stepm: the identically-0 and all-dust members constant with p 1 (before {sb['p_adj'][[1, 3]].round(3).tolist()}), the others equal to a run without them {np.array_equal(s['p_adj'][[0, 2]], s2['p_adj'])}; "
                          f"spa on identical series: before {(spb['p'], spb['p_lower'], spb['p_upper'])}, after {(sp['p'], sp['p_lower'], sp['p_upper'])}; mcs on two identical members: before {mcb['p'].tolist()}, after {mc['p'].tolist()} (constant {mc['constant']}); "
                          f"mcs with a member worse by 0.001 every day: before {shb['p'].tolist()}, after {sh['p'].tolist()}, constant {sh['constant']}, var_floor {sh['var_floor']}; ordinary families equal to V0.11")
    R.run('L2-11-families', 'stepm, spa, mcs: constant members p = 1 and out of the step-down; identical families p = 1 and constant; shifted members var_floor only', families)

    def missing():
        # L2 fix round of R1 (verifier finding): the convention covers constant, near-constant and identical series, not missing data. A
        # NaN day gives NaN statistics (as in V0.11 where V0.11 gave NaN), never t = 0, Sharpe 0, `constant` or `var_floor`
        xn = x.copy(); xn[17] = np.nan; zn = zero.copy(); zn[17] = np.nan; out = {}; bad = []
        def chk(name, val, flags=()):
            out[name] = val if not isinstance(val, float) or np.isfinite(val) else 'nan'
            if not (isinstance(val, float) and np.isnan(val)): bad.append((name, val))
            for f_, v_ in flags:
                if v_: bad.append((name, f_))
        chk('sharpe', LS.sharpe(xn)); chk('sharpe([0.01])', LS.sharpe([.01])); chk('sharpe([])', LS.sharpe([]))
        chk('_v_sharpe', float(LS._v_sharpe(np.vstack([xn, x]))[0])); chk('sr_moments', LS.sr_moments(xn)['sr'])
        for nm, v in (('newey_west', xn), ('newey_west zeros+NaN', zn), ('fixedb_t', xn), ('fixedb_t zeros+NaN', zn)):
            r = getattr(LS, '_' + nm.split()[0])(v); chk(nm, float(r['t']), (('constant', r['constant']), ('var_floor', r['var_floor'])))
            chk(nm + ' p', float(r['p_one']))
        r = LS._dm_hln(np.array([np.nan, np.nan, 1.])); chk('dm_hln one finite day', float(r['stat']), (('constant', r['constant']),))
        dd = LS._dm_hln(xn); ok_dm = dd['stat'] == LS._dm_hln(np.delete(xn, 17))['stat']          # V0.11 drops non-finite days by design
        for st in ('mean', 'cvar', 'sharpe'):
            r = LS._paired_boot(xn, y, st, B=300, seed=BOOT); chk(f'paired_boot {st}', float(r['t']), (('constant', r['constant']), ('var_floor', r['var_floor']))); chk(f'paired_boot {st} p', float(r['p'])); chk(f'paired_boot {st} est', float(r['est']))
        r = LS._paired_boot(zn, zero, 'mean', B=300, seed=BOOT); chk('paired_boot zeros+NaN', float(r['t']), (('constant', r['constant']),))
        r = LS._ledoit_wolf_sharpe(xn, y, B=50, seed=BOOT); chk('ledoit_wolf_sharpe', float(r['stat']), (('constant', r['constant']), ('var_floor', r['var_floor']))); chk('ledoit_wolf_sharpe p', float(r['p_one']))
        r = LS._cluster_boot(lambda i: float(np.mean(xn[i])), np.arange(600) // 20, B=100, seed=BOOT); chk('cluster_boot', float(r['t']), (('constant', r['constant']), ('var_floor', r['var_floor']))); chk('cluster_boot p', float(r['p']))
        r = LS._delong((x > 0).astype(float), xn, y); chk('delong', float(r['z']), (('constant', r['constant']), ('var_floor', r['var_floor'])))
        r = LS._clark_west(y + .002, xn, y); chk('clark_west', float(r['stat']), (('constant', r['constant']), ('var_floor', r['var_floor'])))
        try: LS._mcs(np.c_[xn ** 2, y ** 2], B=100, seed=BOOT); mcs_ref = 'no exception'
        except ValueError: mcs_ref = 'ValueError'
        cw0 = LS._clark_west(y + .002, x, x)      # the convention itself is unchanged: identical forecasts stay `constant`
        before = dict(sharpe=V.sharpe(xn), newey_west=V._newey_west(xn)['t'], paired_boot_mean_p=V._paired_boot(xn, y, 'mean', B=300, seed=BOOT)['p'],
                      ledoit_wolf_p=V._ledoit_wolf_sharpe(xn, y, B=50, block=10, seed=BOOT)['p_one'], cluster_boot_p=V._cluster_boot(lambda i: float(np.mean(xn[i])), np.arange(600) // 20, B=100, seed=BOOT)['p'])
        good = not bad and ok_dm and mcs_ref == 'ValueError' and cw0['constant']
        return good, (f'a NaN day gives NaN t, p and Sharpe with no constant or var_floor flag in {len(out)} cases (failures {bad}); dm_hln drops non-finite days '
                      f'as V0.11 {ok_dm}; mcs refuses NaN losses ({mcs_ref}); identical forecasts still constant {cw0["constant"]}; V0.11 on the same NaN input: '
                      + ', '.join(f'{k} {v if np.isfinite(v) else "nan"}' for k, v in before.items()))
    R.run('L2-11-nan', 'missing data are not under the convention: a NaN day gives NaN statistics, never t = 0, Sharpe 0, constant or var_floor', missing)

    def one_value():
        # last fix round (finding A-6 of the re-check): a series of one value has no measured variance. The comment above DUST promised NaN;
        # newey_west, fixedb_t, paired_boot, clark_west, ledoit_wolf_sharpe and cluster_boot (one cluster) gave t = 0, p = 0.5, var_floor
        o = np.array([.01]); q = np.array([.02]); out = {}; bad = []; isn = lambda v: isinstance(v, float) and v != v
        def chk(name, r, keys, est=None, want=None):
            v = {k: float(r[k]) for k in keys}; out[name] = v
            if not all(isn(x_) for x_ in v.values()) or r['constant'] or r['var_floor']: bad.append((name, v, r['constant'], r['var_floor']))
            if est is not None and r[est] != want: bad.append((name, est, r[est]))
        chk('newey_west', LS._newey_west(o), ('t', 'se', 'p_one', 'p_two'), 'mean', .01); chk('newey_west of one 0', LS._newey_west([0.]), ('t', 'p_one'), 'mean', 0.)
        chk('fixedb_t', LS._fixedb_t(o), ('t', 'se', 'p_one'), 'mean', .01); chk('clark_west', LS._clark_west(o, [0.], q), ('stat', 'p_one'))
        for st in ('mean', 'cvar', 'sharpe'): chk(f'paired_boot {st}', LS._paired_boot(o, q, st, B=100, seed=BOOT, mean_block=1.), ('t', 'se', 'p'))
        chk('paired_boot est', LS._paired_boot(o, q, 'mean', B=100, seed=BOOT, mean_block=1.), ('t',), 'est', -.01)
        chk('ledoit_wolf_sharpe', LS._ledoit_wolf_sharpe(o, q, B=50, block=1, seed=BOOT), ('stat', 'p_one', 'p_two'))
        chk('cluster_boot, one cluster', LS._cluster_boot(lambda i: float(np.mean(x[i])), np.zeros(600), B=50, seed=BOOT), ('t', 'se', 'p'), 'est', float(np.mean(x)))
        ref = not LS._fixedb_t(o)['reject5'] and isn(LS.sharpe(o)) and isn(float(LS._dm_hln(o)['stat']))
        def refuses(fn):
            try: fn(); return False
            except ValueError: return True
        mcs1 = refuses(lambda: LS._mcs(np.c_[o ** 2, q ** 2], B=50, seed=BOOT))
        # members of a family with one observation, or none, on the union of days; and an infinite value
        D = np.c_[x + .0005, np.full(600, np.nan), y, np.full(600, np.nan)]; D[100, 1] = .3
        inf = D.copy(); inf[7, 0] = np.inf; D2 = np.ascontiguousarray(D[:, [0, 2]])      # row order: numpy sums a column-ordered copy pairwise, which moves the last bit
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')                       # nanmean of a member without a day
            s = LS._stepm(D, B=300, seed=BOOT); s2 = LS._stepm(D2, B=300, seed=BOOT); p1 = LS._spa(D, B=300, seed=BOOT, mean_block=10); p2 = LS._spa(D2, B=300, seed=BOOT, mean_block=10)
        fam = (all(isn(float(s['t'][k])) and s['p_adj'][k] == 1. for k in (1, 3)) and not s['constant'].any() and not s['var_floor'].any() and not s['reject'][[1, 3]].any()
               and np.array_equal(s['t'][[0, 2]], s2['t']) and np.array_equal(s['p_adj'][[0, 2]], s2['p_adj']) and s['block'] == s2['block'])
        fam_spa = not p1['constant'].any() and not p1['var_floor'].any() and all(p1[k] == p2[k] for k in ('T', 'p', 'p_lower', 'p_upper'))
        infs = (refuses(lambda: LS._stepm(inf, B=50, seed=BOOT)), refuses(lambda: LS._spa(inf, B=50, seed=BOOT)))
        ok = not bad and ref and mcs1 and fam and fam_spa and infs == (True, True)
        return ok, (f"a series of one value (one cluster for cluster_boot): t, SE and p NaN, no `constant` or `var_floor`, the estimate kept, in {len(out)} cases (failures {bad}), as sharpe and "
                    f"dm_hln {ref}; mcs refuses one day {mcs1}. In a family a member with one observation or none has t NaN, adjusted p 1 and no flag, and the others' t, p and block are those of "
                    f"a run without it: stepm {fam}, spa {fam_spa}; an infinite value is refused by stepm and spa {infs} (before: t 0 and var_floor)")
    R.run('L2-11-one', 'a series of one value has no measured variance: NaN statistics and no flag; families: a member with fewer than two observations, an infinite value', one_value)

    def identity():
        # L2 fix round of R1 (verifier finding): t = est / se, V0.11's formula, so ordinary series give bit-identical t and p (the first
        # version computed est / sqrt(se * se * n / n), which differed in the last bit in a few percent of draws)
        rg2 = l2t.rngs(6)[5]; diff = dict(paired_boot=0, ledoit_wolf_sharpe=0, cluster_boot=0, delong=0, newey_west=0, fixedb_t=0, dm_hln=0); n_ = 200
        for k in range(n_):
            a_ = rg2.standard_normal(300) * .01; b_ = rg2.standard_normal(300) * .01 + .0003; cl = np.arange(300) // 10
            sk = l2t.seed_child(1, 11, k)                         # one bootstrap seed per pair, derived from the seed-table seed (D-V12-L2-5)
            r1 = LS._paired_boot(a_, b_, 'mean', B=100, seed=sk); r0 = V._paired_boot(a_, b_, 'mean', B=100, seed=sk); diff['paired_boot'] += (r1['t'] != r0['t']) or (r1['p'] != r0['p'])
            r1 = LS._ledoit_wolf_sharpe(a_, b_, B=10, block=10, seed=sk); r0 = V._ledoit_wolf_sharpe(a_, b_, B=10, block=10, seed=sk); diff['ledoit_wolf_sharpe'] += (r1['stat'] != r0['stat']) or (r1['p_one'] != r0['p_one'])
            r1 = LS._cluster_boot(lambda i: float(np.mean(a_[i])), cl, B=40, seed=sk); r0 = V._cluster_boot(lambda i: float(np.mean(a_[i])), cl, B=40, seed=sk); diff['cluster_boot'] += (r1['t'] != r0['t']) or (r1['p'] != r0['p'])
            yy = (a_ + .01 * rg2.standard_normal(300) > 0).astype(float)
            r1 = LS._delong(yy, a_, b_); r0 = V._delong(yy, a_, b_); diff['delong'] += (r1['z'] != r0['z']) or (r1['p_two'] != r0['p_two'])
            r1 = LS._delong(yy, a_); r0 = V._delong(yy, a_); diff['delong'] += (r1['z'] != r0['z'])
            r1 = LS._newey_west(a_ - b_); r0 = V._newey_west(a_ - b_); diff['newey_west'] += (r1['t'] != r0['t']) or (r1['p_one'] != r0['p_one'])
            r1 = LS._fixedb_t(a_ - b_); r0 = V._fixedb_t(a_ - b_); diff['fixedb_t'] += (r1['t'] != r0['t'])      # p: the simulated table of L2-13
            r1 = LS._dm_hln(a_ - b_); r0 = V._dm_hln(a_ - b_); diff['dm_hln'] += (r1['stat'] != r0['stat']) or (r1['p_one'] != r0['p_one'])
        return all(v == 0 for v in diff.values()), f'{n_} synthetic pairs: draws whose t or p differs from V0.11 (bit for bit) {diff}'
    R.run('L2-11-identity', 'on ordinary series every statistic under the convention gives V0.11\'s t and p bit for bit (200 synthetic pairs)', identity)


    def power_stats():
        # L2 completion round of R1 (the R1 verifier's finding 11; L2-11's "one convention"): the power worlds' own t statistics in
        # lib_power (_lrv_t, _dcvar_t, the t of sim_crash, sim_ratio and sim_mae) kept V0.11's handling (a variance floored at 1e-300,
        # `SD > 0 else 0`); they now follow lib_stats' convention, and lib_power's pass rules read an undefined statistic as "not met".
        # V0.11's code is compiled from its source (single functions) or loaded as a module bound to V0.12's lib and lib_stats, so a
        # difference can only come from lib_power's own code. Seeds (D-V12-L2-5; all new draws, seed table): the series from l2t.rngs,
        # each simulated world's generator from l2t.seed_child(1, 11, 500 + w) (sim_prob), (1, 11, 1000 + w) and (1, 11, 2000 + w) (the
        # other simulators), the templates from (1, 11, 90), the same for V0.11's code and V0.12's. Nothing here runs c_max's or
        # _logit_b's own simulation (they keep V0.11's seeds): the settings avoid them, or c_max is replaced by fixed values.
        import lib_power as LP
        v_lrv = l2t.v011_func('lib_power.py', '_lrv_t'); v_dcv = l2t.v011_func('lib_power.py', '_dcvar_t', dict(_cvar_if=l2t.v011_func('lib_power.py', '_cvar_if')))
        def v_iid(x_):                                           # sim_crash's nested tstat in V0.11, transcribed
            s_ = x_.std(ddof=1); return x_.mean() / s_ * np.sqrt(len(x_)) if s_ > 0 else 0.
        VP = l2t.load_v011_module('lib_power.py', 'v011_lib_power_r1')
        nan = lambda v: isinstance(v, float) and v != v
        xn = x.copy(); xn[17] = np.nan
        with warnings.catch_warnings(), np.errstate(all='ignore'):
            warnings.simplefilter('ignore')
            rows = {}
            for nm, new, old, cases in (('_lrv_t', LP._lrv_t, v_lrv, (('constant 0.003', const, 0.), ('near-constant', near, 0.), ('all dust', dustd, 'nan'), ('zeros', zero, 'nan'), ('a missing day', xn, 'nan'),
                                                                      ('one value', np.array([.01]), 'nan'))),
                                        ('_iid_t', LP._iid_t, v_iid, (('constant 0.003', const, 0.), ('near-constant', near, 0.), ('all dust', dustd, 'nan'), ('zeros', zero, 'nan'), ('a missing day', xn, 'nan'),
                                                                      ('one value', np.array([.01]), 'nan')))):
                for cn, v, want in cases:
                    a_, b_ = float(new(v)), float(old(v)); rows[f'{nm} {cn}'] = (b_, a_, (nan(a_) if want == 'nan' else a_ == want))
            for cn, (ra, rb), want in (('identical arms', (x, x), 'nan'), ('identical up to float noise', (x + noise, x), 'nan'), ('arms a fixed 0.001 apart', (x + .001, x), 0.)):
                a_, b_ = float(LP._dcvar_t(ra, rb)[0]), float(v_dcv(ra, rb)[0]); rows[f'_dcvar_t {cn}'] = (b_, a_, (nan(a_) if want == 'nan' else a_ == want))
            rows['_dcvar_t one value'] = (np.nan, float(LP._dcvar_t(np.array([.01]), np.array([.02]))[0]), nan(float(LP._dcvar_t(np.array([.01]), np.array([.02]))[0])))      # finding A-6
            conv = all(ok_ for _, _, ok_ in rows.values())
            # ordinary series: V0.11's values bit for bit
            rg3 = l2t.rngs(8)[7]; diff = dict(_lrv_t=0, _dcvar_t=0, _iid_t=0); n_ = 200
            for k in range(n_):
                a_ = rg3.standard_normal(300) * .01; b_ = rg3.standard_normal(300) * .01 + .0003
                diff['_lrv_t'] += int(LP._lrv_t(a_ - b_) != v_lrv(a_ - b_)); diff['_iid_t'] += int(LP._iid_t(a_ - b_) != v_iid(a_ - b_))
                r1, r0 = LP._dcvar_t(a_, b_), v_dcv(a_, b_); diff['_dcvar_t'] += int(tuple(float(v) for v in r1) != tuple(float(v) for v in r0))
            # the pass rules: an undefined statistic never passes
            rules = (LP._below(np.nan, 1.) is True and LP._below(.5, 1.) is True and LP._below(1., 1.) is False and LP._below(2., 1.) is False
                     and LP._not_below(np.nan, .05) is True and LP._not_below(.05, .05) is True and LP._not_below(.01, .05) is False)
            # sim_prob at skill 0 with a t >= 3.8 hurdle: the arm's forecast equals its benchmark's on every day, so the differential is
            # identically 0. Three versions: V0.11 as it was (its lib_power on its own lib_stats, where dm_hln gave t = 0); the first
            # V0.12 version (V0.11's lib_power code on V0.12's lib_stats, where L2-11 made that t undefined, NaN); and now
            A0 = dict(windows=[dict(n=400)], hurdle=3.8)
            V11 = l2t.load_v011_module('lib_power.py', 'v011_lib_power_r1_own'); V11.LS = V          # V0.11's lib_power bound to V0.11's lib_stats
            v011 = [bool(V11.sim_prob(A0, 0., np.random.default_rng(l2t.seed_child(1, 11, 500 + w)))) for w in range(20)]
            before = [bool(VP.sim_prob(A0, 0., np.random.default_rng(l2t.seed_child(1, 11, 500 + w)))) for w in range(20)]
            after = [bool(LP.sim_prob(A0, 0., np.random.default_rng(l2t.seed_child(1, 11, 500 + w)))) for w in range(20)]
            # ordinary worlds: the simulators decide exactly as V0.11's code does (same draws)
            # (settings chosen so that some worlds pass and some fail; the two crash settings together reach its four t rules)
            specs = (('crash, pooled and mirror rules', 'crash', dict(flags=2, pooled=(1990, .10), holm_m=1, mirror=True, mirror_rate=.10, btc=[(1200, .10)]), .6),
                     ('crash, window and pooled-hurdle rules', 'crash', dict(flags=1, pooled=(4000, .10), holm_m=1, btc=[(2000, .10)], btc_ci=True, pooled_hurdle=2.), .8),
                     ('ratio', 'ratio', dict(windows=[dict(clusters=250, per_cluster=1, p0=.1)], side='above', bar=1.5, hurdle=3.8), 2.),
                     ('mae', 'mae', dict(n=120, bar=.10, holm_m=4), .12))
            sims = {}
            for lab, nm, A, dl in specs:
                o1 = [bool(LP.SIM[nm](A, dl, np.random.default_rng(l2t.seed_child(1, 11, 1000 + w)))) for w in range(150)]
                o0 = [bool(VP.SIM[nm](A, dl, np.random.default_rng(l2t.seed_child(1, 11, 1000 + w)))) for w in range(150)]
                sims[lab] = (o1 == o0, sum(o1), 150)
            # the simulators that need templates (sim_mean, sim_cov, sim_money with money_conditions and _lrv_t, sim_fallback), on
            # synthetic templates from the seed table; c_max is replaced by fixed critical values in both versions, so that its rules
            # are reached and nothing is simulated with V0.11's own seed. lib_power's templates and c_max are put back afterwards.
            gt = np.random.default_rng(l2t.seed_child(1, 11, 90)); e_ = gt.standard_normal(1500); q_ = np.zeros(1500)
            for i in range(1, 1500): q_[i] = .3 * q_[i - 1] + e_[i]
            tpl = dict(qlike_diff=pd.Series(q_), bench=gt.standard_normal(2500) * .03 + .001, gate_noise=gt.standard_normal(2500) * .0005)
            crit = lambda m, alpha=.05, **k: (2.1 if alpha == .05 else 1.8) if m > 1 else 1.645
            specs2 = (('mean', 'mean', dict(windows=[dict(n=400), dict(n=350)], sigma_rel=.31, gain_bar=0., p_bar=.05, holm_m=2, t_min=1., hurdle=1.5, stepm_m=3), .045),
                      ('cov', 'cov', dict(windows=[dict(n=600)], loss_delta=True, sigma_rel=.31, stepm_m=3), .03),
                      ('money', 'money', dict(windows=[dict(n=6500), dict(n=1200)], hurdle=2., fam_m=3, noise='gate', noise_scale=10., cagr_ni=False, maxdd_better=False), .06),
                      ('fallback', 'fallback', dict(windows=[dict(n=1400)], gap=2.7, holm_m=2), 2.),
                      ('prob', 'prob', dict(windows=[dict(n=500), dict(n=400)], p_bar=.05, holm_m=2, gain_bar=0., hurdle=1.5, stepm_m=3), .03))
            keep_tpl, keep_cmax = dict(LP.TPL), LP.c_max; bkey = ('b', round(.03, 6), 'bss', .5)      # _logit_b's cache key for sim_prob at skill 0.03
            try:
                # sim_prob's logistic slope is given (0.35) instead of found by _logit_b's simulation, in both versions
                for M_ in (LP, VP): M_.TPL.clear(); M_.set_templates(**tpl); M_.c_max = crit; M_._CM[bkey] = .35
                for lab, nm, A, dl in specs2:
                    o1 = [bool(LP.SIM[nm](A, dl, np.random.default_rng(l2t.seed_child(1, 11, 2000 + w)))) for w in range(60)]
                    o0 = [bool(VP.SIM[nm](A, dl, np.random.default_rng(l2t.seed_child(1, 11, 2000 + w)))) for w in range(60)]
                    sims[lab] = (o1 == o0, sum(o1), 60)
            finally: LP.TPL.clear(); LP.TPL.update(keep_tpl); LP.c_max = keep_cmax; LP._CM.pop(bkey, None)
        src = open(os.path.join(l2t.R12, 'lib_power.py'), encoding='utf-8').read(); tree = ast.parse(src)
        floor_left = [n.lineno for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, float) and n.value == 1e-300]
        raw_rule = [n.lineno for n in ast.walk(tree) if isinstance(n, ast.Compare) and len(n.ops) == 1 and isinstance(n.ops[0], ast.Lt) and isinstance(n.left, (ast.Name, ast.Call))
                    and (getattr(n.left, 'id', None) in ('t', 'td') or getattr(getattr(n.left, 'func', None), 'id', None) == 'tstat') and not (isinstance(n.comparators[0], ast.Name) and n.comparators[0].id == 'n')]
        named = all(k_ in src for k_ in ('L2-11', 'D-D5-3', 'D-D5-4', 'D-D12-7'))
        good = (conv and all(v == 0 for v in diff.values()) and rules and not any(v011) and all(before) and not any(after) and all(eq for eq, _, _ in sims.values())
                and all(0 < np_ < nw for _, np_, nw in sims.values()) and not floor_left and not raw_rule and named and LP.c_max is keep_cmax)
        fmt = lambda v: 'nan' if v != v else f'{v:.3g}'
        return good, ('lib_power\'s own t statistics, before (V0.11\'s code) -> after: ' + '; '.join(f'{k_}: {fmt(b_)} -> {fmt(a_)}' for k_, (b_, a_, _) in rows.items())
                      + f' (as the convention gives them {conv}); on {n_} ordinary synthetic pairs, values that differ from V0.11\'s (bit for bit) {diff}; the pass rules read an undefined '
                      f'statistic as not met {rules}: sim_prob at skill 0 with a t >= 3.8 hurdle (identical forecasts) passed in {sum(v011)} of 20 worlds in V0.11 (its dm_hln gave '
                      f't = 0), in {sum(before)} of 20 in the first V0.12 version (L2-11 made that t undefined and V0.11\'s rule `t < c` is False for NaN) and passes in {sum(after)} '
                      f'now; on ordinary worlds every simulator with a rewritten rule decides as V0.11\'s code does (same draws): '
                      + ', '.join(f'{k_} {eq} ({np_} of {nw} worlds pass)' for k_, (eq, np_, nw) in sims.items()) + f'; no variance floor of 1e-300 left {not floor_left}, '
                      f'no rule left as a bare `t < c` {not raw_rule}; the fix names L2-11 and its deviations {named}')
    R.run('L2-11-power', "one convention also in lib_power: its own t statistics follow lib_stats' zero-variance and dust rules, and an undefined statistic never passes a rule", power_stats)


REG_NAMES = ('L2 start: the four V0.12 library files as byte copies', 'L2 env: the package versions written to out/env.json')

def t_registered(R):
    """R1-registered (L2 completion round of R1, the R1 verifier's finding 10): the two R1 runs that wrote to out/ (l2_start.py: the
    library copies and out/lib_provenance.csv; l2_env.py: out/env.json) are registered as infrastructure keys (PREREG-2 2.9; section 3).
    Both ran before the register existed, so l2_register_r1.py registered them after the run: deviation D-V12-L2-12."""
    desc = "R1's two runs that wrote to out/ (the library copies, env.json) are registered as infrastructure keys; registered after they ran, a logged deviation (D-V12-L2-12)"
    if not os.path.exists(lib.REGISTER): R.deferred('R1-registered', desc, 'the register (L2-18) does not exist yet'); return
    def f():
        TR = lib.snap('trials'); n11 = len(lib.v011_register_bytes())
        tail = [json.loads(x) for x in open(lib.REGISTER, 'rb').read()[n11:].decode('utf-8').splitlines() if x.strip()]
        arts = (lib.sha256_file(os.path.join(lib.OUT, 'lib_provenance.csv')), lib.sha256_file(os.path.join(lib.OUT, 'env.json')))
        res = []
        for nm, art in zip(REG_NAMES, arts):
            rows = [r for r in tail if str(r.get('name', '')).startswith(nm)]
            reg = [r for r in rows if r.get('status') == 'registered']; ran = [r for r in rows if r.get('status') == 'ran']
            one = len(reg) == 1 and len(ran) == 1 and reg[0]['key'] == ran[0]['key'] and all(r.get('family') == 'infrastructure' for r in rows)
            pre = one and TR.check_prereg(reg[0].get('prereg'), lib.ROOT, lib.prereg_committed)['ok']
            note = ran[0].get('note', '') if one else ''
            # each 'ran' note ends with the first hex digits of the SHA-256 of the file the run wrote (the trials module keeps 300
            # characters of a note, which left 10 digits for the start step and 16 for env.json)
            hx = note.rsplit('sha256 ', 1)[1] if 'sha256 ' in note else ''
            res.append(dict(lines=len(rows), one=one, prereg=bool(pre), says_late='before the register existed' in note and 'D-V12-L2-12' in note,
                            digits=len(hx), artefact=len(hx) >= 8 and all(c in '0123456789abcdef' for c in hx) and art.startswith(hx), key=reg[0]['key'] if one else None, name=reg[0]['name'] if one else None))
        # the start step's key is rebuilt from the files (its code file, l2_start.py, has not changed since it ran): it binds the whole
        # SHA-256 of out/lib_provenance.csv and the four source hashes. env.json's key also hashes lib.py as it was at registration.
        prov = list(csv.DictReader(open(os.path.join(lib.OUT, 'lib_provenance.csv'), encoding='utf-8')))
        key0 = lib.Register.make_key(dict(item='L2 start', lib_provenance_sha256=arts[0], files={r['file']: r['source_sha256'] for r in prov}, family='infrastructure', name=res[0]['name']),
                                     None, [os.path.join(l2t.R12, 'l2_start.py')])
        key_ok = res[0]['key'] is not None and key0 == res[0]['key']
        own = open(os.path.join(l2t.R12, 'L2_OWNER_SESSION.md'), encoding='utf-8').read(); rec = '**D-V12-L2-12 ' in own
        ok = all(r['one'] and r['prereg'] and r['says_late'] and r['artefact'] for r in res) and key_ok and rec
        return ok, (f"l2_start.py's run and l2_env.py's run in the register: lines {[r['lines'] for r in res]}, one registration and one 'ran' line under one infrastructure key each "
                    f"{[r['one'] for r in res]}, a valid PREREG-2 id (the pinned-hash check, no git) {[r['prereg'] for r in res]}; each 'ran' line says it was registered after the run "
                    f"{[r['says_late'] for r in res]} and ends with the first hex digits ({[r['digits'] for r in res]}) of the SHA-256 of the file the run wrote, equal to the file's "
                    f"now {[r['artefact'] for r in res]}; the start step's key, rebuilt from out/lib_provenance.csv and l2_start.py, equals the registered key {key_ok}; the order is "
                    f"logged as deviation D-V12-L2-12 in L2_OWNER_SESSION.md {rec}")
    R.run('R1-registered', desc, f)


BOOT_FUNCS = ('_paired_boot', '_ledoit_wolf_sharpe', '_cluster_boot', '_spa', '_mcs', '_stepm', '_corp')      # the statistics that draw a bootstrap from `seed=`

def t_seeds(R):
    """R1-seeds (L2 completion round of R1, the R1 verifier's finding 9; PREREG-2 2.8, D-V12-L2-5): every random draw of this file
    comes from the seed table. A scan of this file's own syntax tree: every call of a bootstrap statistic passes seed=BOOT (l2t.SEED,
    the seed table's L2 seed) or seed=sk (l2t.seed_child, an integer derived from it), and every generator built here is seeded with
    l2t.seed_child; fixture series come from l2t.rngs (SeedSequence children of the same seed)."""
    def f():
        tree = ast.parse(open(os.path.abspath(__file__), encoding='utf-8').read())
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in BOOT_FUNCS]
        seeds = [next((ast.unparse(k.value) for k in n.keywords if k.arg == 'seed'), None) for n in calls]
        bad = sorted({(n.lineno, sd) for n, sd in zip(calls, seeds) if sd not in ('BOOT', 'sk')})
        gens = [ast.unparse(n) for n in ast.walk(tree) if isinstance(n, ast.Call) and ast.unparse(n.func).endswith('random.default_rng')]
        bad_gen = [g for g in gens if not g.endswith(')') or 'l2t.seed_child(' not in g]
        sk_ok = all(ast.unparse(n.value).startswith('l2t.seed_child(') for n in ast.walk(tree) if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'sk' for t in n.targets))
        table = BOOT == l2t.SEED == 20261222 + 1000 * 1 + 0
        by = {v: seeds.count(v) for v in sorted(set(map(str, seeds)))}
        return not bad and not bad_gen and sk_ok and table, (f'{len(calls)} calls of the bootstrap statistics {list(BOOT_FUNCS)}: seed arguments {by}; a call without a seed or with '
                                                             f'another one {bad}; BOOT = l2t.SEED = 20262222, the seed table\'s seed of batch L2\'s shared inputs {table}; sk is always '
                                                             f'l2t.seed_child(...) {sk_ok}; {len(gens)} generators built in this file, all from l2t.seed_child {not bad_gen}. The first '
                                                             f'version: 32 of these calls used the statistics\' default seed 0, 5 used seed 3 and 6 the loop counter')
    R.run('R1-seeds', 'every bootstrap and generator of this file is seeded from the seed table (PREREG-2 2.8; D-V12-L2-5)', f)


# ===================================================================================================================== main
def main(argv=()):
    """every check, or a development run on some of them (-k=<id>,<id> only these; -x=<id>,<id> without these; saved under another
    name). --s3-batch=<batch> is the acceptance run's switch: the two S3 checks run under that batch's registered vault opening
    (t_s3); without it they are not run here."""
    S3_BATCH[0] = l2t.s3_batch_arg(argv)
    only = [x for a in argv if a.startswith('-k=') for x in a[3:].split(',') if x]; skip = [x for a in argv if a.startswith('-x=') for x in a[3:].split(',') if x]
    R = Results('R1', only=only, skip=skip)
    t_start(R); t_registered(R); t_seeds(R); t_systemic(R)
    r = l2t.run_four(['lib.epoch_s']); R.check('sys-epoch-units', all(eq for v in r.values() for _, _, eq in v),
                                             'epoch_s, epoch_ms, epoch_min, epoch_day: exact epoch values at s, ms, us, ns (UTC, other zone, naive, Series, array)', str({k: v[0][1] for k, v in r.items()}))
    t_snapshot(R); t_no_s3(R); t_l2_1(R); t_l2_2(R); t_l2_3(R); t_l2_12(R)      # the snapshot's hash check first: the checks after it use the snapshot
    r = l2t.run_four(['lib._day']); R.check('L2-12-day', all(eq for v in r.values() for _, _, eq in v), 'lib._day: naive, UTC-aware and Tokyo-aware stamps give the same UTC day at four units (V0.11 dropped the zone)', '')
    t_l2_11(R)
    t_s3(R)                          # last: the two registered checks that need S3 (not run here unless the acceptance run names its batch)
    R.save('test_r1' if not (only or skip) else 'test_r1_partial')
    return R.exit_code()

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
