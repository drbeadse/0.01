"""Batch L2, sub-batch R1 (PREREG-2 section 3): the library copies, the environment, the time-unit helper and its lint, and the
acceptance tests of L2-1 (split_assets), L2-2 (cex_quotes), L2-3 (replay_book, A10b), L2-11 (the zero-variance and dust convention)
and L2-12 (tz-aware inputs), each as the L2.1 table writes it, with the before/after where the table gives one. L2-19's meta-check
is tests_l2/test_l2_19.py (it imports this file for its four-resolution tests).

Run: python3 -I tests_l2/test_r1.py   (from research_V0.12; no network). Parts that need the real store or the replay venue need the
V0.12 snapshot that L2-16 builds (cache/app_snapshot); until it exists they print DEFERRED. Identity checks on stored data print booleans,
counts and maximum differences only (PREREG-2 section 3, "Rules").

S3 (L2 fix round of R1; PREREG-2 L2.P "L2 reads no S3 minute and needs no vault_open", 2.3, 2.9): every real-store check reads only days
before S3 (2025-12-09) and runs inside l2t.no_s3(), a guard that refuses any store request reaching S3 before the store is queried; the
cached klines of L2-1d are read for months up to 2025-11 only. The first version of this file compared the whole quote span (through
2026-12-09) and S3 minutes in L2-2b and A10; the regression run of sub-batch R4 (2026-12-22 10:00 UTC, cache/logs/r4_regress_test_r1.log)
executed it once, without a vault_open (see the fix round's notes for the owner). The parts that need S3 (D3's printed counts, A10 over
the full quote span) print DEFERRED until the owner's section-16 amendment decides them."""
import sys; sys.dont_write_bytecode = True       # no __pycache__ in the research folder
import ast, csv, datetime as dt, glob, hashlib, json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from l2t import *          # noqa: F401,F403  (lib, np, pd, Results, four_units, FakeStore, ...)
import l2t, l2scan
import lib, lib_stats as LS, lib_engine as LE

UTC = dt.timezone.utc
def epoch(*a):
    """epoch seconds of a UTC calendar time by the standard library (independent of pandas)"""
    return int(dt.datetime(*a, tzinfo=UTC).timestamp())

LIBFILES = ('lib.py', 'lib_stats.py', 'lib_engine.py', 'lib_power.py')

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
                ('L = 3.6e12', '3.6e12 (ns per hour)'), ('M = t.value // 60', '.value / number'), ('N = 2.5e9 + 1e6 + 10 ** 6', None)]
        open(p, 'w').write('\n'.join(r for r, _ in rows) + '\n')
        hits = l2scan.lint([p]); by_line = {}
        for _, ln, lab, _ in hits: by_line.setdefault(ln, set()).add(lab)
        miss = [(i, r, w) for i, (r, w) in enumerate(rows, 1) if w is not None and w not in by_line.get(i, set())]
        extra = [(i, r, sorted(by_line[i])) for i, (r, w) in enumerate(rows, 1) if w is None and i in by_line]
        old = l2scan.lint([p], helpers={'lib.epoch_s', 'lib.epoch_ms'}); old_ms = any(h[1] == 12 for h in old)
        shutil.rmtree(d, ignore_errors=True)
        return not miss and not extra and not old_ms, (f'probe file of {len(rows)} lines: every pattern caught (missed {miss}); the helper body and '
                                                       f'other numbers not flagged (extra {extra}); epoch_ms body flagged now, exempt under the first version\'s two-helper lint {not old_ms}')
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
    R.run('L2-1d', 'ids equal split_assets_b1 / split_assets_b10 on cached klines (booleans)', l2_1d)

LAST_KLINE_MONTH = '2025-11'      # the last month whose kline file holds no S3 day (S3 starts 2025-12-09; L2 reads no S3 data)

def kline_month(path):
    """'YYYY-MM' of a cached daily kline file name (spot_<SYMBOL>_1d_YYYY-MM.zip)"""
    return os.path.basename(path).rsplit('_', 1)[1][:7]

def l2_1d():
    b1 = l2t.v011_func('b1_crash.py', 'split_assets_b1'); b10 = l2t.v011_func('b10_data.py', 'split_assets_b10')
    src = os.path.join(lib.V011_DLCACHE, 'data.binance.vision')
    if not os.path.isdir(src): raise FileNotFoundError(f'V0.11 kline cache not found: {src}')
    def frame(paths, normalize=False):
        parts = [lib._zip_rows(p, header=False) for p in paths]
        x = lib._klines_frame(pd.concat(parts, ignore_index=True)); x = x[~x.index.duplicated(keep='last')].sort_index()
        if normalize: x.index = x.index.normalize()
        return x
    res = {}; nsym = {}; nfiles = 0; skipped = 0; opened = []
    alts = ('ETHUSDT', 'LTCUSDT', 'XRPUSDT', 'BNBUSDT', 'ADAUSDT', 'BCHUSDT', 'LINKUSDT', 'TRXUSDT')      # b1_crash.ALTS
    eq_b1 = []
    for s in alts:
        # L2 fix round of R1: files of months after LAST_KLINE_MONTH hold S3 days and are not opened (the first version read every
        # cached month, through 2026-11); b1_crash itself cut its frames at 2025-12-08 (CUT_TRAD)
        allp = sorted(glob.glob(os.path.join(src, f'spot_{s}_1d_*.zip'))); ps = [p for p in allp if kline_month(p) <= LAST_KLINE_MONTH]
        skipped += len(allp) - len(ps); nfiles += len(ps); opened += ps
        x = frame(ps); a = lib.split_assets(x, s)['asset_id'].tolist(); b = b1(x, s)['asset_id'].tolist(); c = b10(x, s)['asset_id'].tolist()
        eq_b1.append(a == b == c)
    res['B1 alts'] = all(eq_b1); nsym['B1 alts'] = len(alts)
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
    return all(res.values()) and miss == 0 and no_s3, (f'equal {res}; symbols {nsym}; kline files read {nfiles} (V0.11 cache, read-only), all of months up to '
                                                     f'{LAST_KLINE_MONTH} {no_s3}; files of S3 months not opened {skipped}; listed files missing {miss}')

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
    if not l2t.snapshot_ready('store'):
        R.deferred('L2-2b', 'equality with b_D3_fix1.stale_minutes on the stored quotes and D3\'s printed counts (322 minutes; 0.89% >= 15)', 'needs the real store through the V0.12 snapshot (L2-16 not built yet)')
        R.deferred('L2-2c-real', 'no exception on the real store before 2024-09-30', 'needs the V0.12 snapshot (L2-16)')
        return
    R.run('L2-2b', "equality with b_D3_fix1.stale_minutes on the stored quotes of the CEX.IO fit and held windows (2024-09-30..2025-12-08; no S3)", stored)
    R.deferred('L2-2b-D3counts', "D3's printed counts (maximum 322 minutes; 0.89% of minutes stale >= 15 minutes)",
               'not run: D3 computed them on 2024-09-30..2026-12-09, which includes S3, and L2 reads no S3 (PREREG-2 L2.P, 2.3, 2.9); '
               "needs the owner's section-16 amendment (the fix round's notes); the pre-S3 maximum and >= 15-minute share are compared in L2-2b")
    def early():
        with l2t.no_s3() as g: e = lib.cex_quotes('2024-01-01', '2024-01-05')
        return len(e) == 0 and tuple(e.columns) == lib.QUOTE_COLS and g.max_day() < l2t.S3_DAY, f'rows {len(e)}, columns {list(e.columns)}; store requests before S3 only {g.max_day() < l2t.S3_DAY}'
    R.run('L2-2c-real', 'no exception before 2024-09-30 on the real store', early)

# the CEX.IO windows of PREREG-2 2.3 before S3: fit 2024-09-30..2025-06-30 and held 2025-07-01..2025-12-08 (day1 exclusive)
PRE_S3_QUOTES = ('2024-09-30', '2025-12-09')
PRE_S3_BOOK = ('2024-09-29', '2025-12-09')      # one Bitstamp day before the first quote (A10's pre-quote pad)

def stored():
    """L2-2b on the stored quotes before S3 (L2 fix round of R1: the first version read the whole quote span through 2026-12-09):
    row-by-row equality of lib.cex_quotes' staleness with b_D3_fix1.stale_minutes, and on the minute grid of the same span the maximum
    and the share of minutes stale >= 15 minutes from the two code paths (booleans, counts and the maximum difference only)"""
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
    if l2t.snapshot_ready('store'): R.run('L2-3b', 'equality with replay_book_d9 / _d10 on the pinned day 2025-03-03', l2_3b_real)
    else: R.deferred('L2-3b', 'equality with replay_book_d9 / _d10 on the pinned day 2025-03-03', 'needs the real store through the V0.12 snapshot (L2-16 not built yet)')
    if l2t.snapshot_ready('venue'):
        R.run('A10', "V0.11's A10 under the repaired library, on the CEX.IO fit and held windows (2024-09-29..2025-12-08; no S3)", a10)
        R.deferred('A10-S3', "V0.11's A10 over the full quote span (through 2026-12-09)",
                   "not run: the span includes S3 and L2 reads no S3 (PREREG-2 L2.P, 2.3, 2.9); needs the owner's section-16 amendment (the fix round's notes)")
        R.run('A10b', "on the pinned day the replay venue's fill times differ from the send times by whole minutes", a10b)
    else:
        for cid, desc in (('A10', "V0.11's A10 under the repaired library (bid/ask identity, pad, venue accepts)"),
                          ('A10b', "on the pinned day the replay venue's fill times differ from the send times by whole minutes")):
            R.deferred(cid, desc, 'needs the real store and the replay venue (replayvenue.py, livebot.py) in the V0.12 snapshot (L2-16 not built yet)')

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

def a10():
    """V0.11's A10 (bid/ask identity of the replay book with the quotes, the pre-quote pad, the venue accepts orders) on the CEX.IO fit
    and held windows only (L2 fix round of R1: the first version read replay_book('2024-09-29', '2026-12-10') and every quote, i.e. S3)"""
    with l2t.no_s3() as g:
        _, _, B, _ = lib.replay_book(*PRE_S3_BOOK, rows=False); q = lib.cex_quotes(*PRE_S3_QUOTES)
        m = lib.minutes('2024-09-29', '2024-10-01'); book, trades, _, _ = lib.replay_book(*PIN)
    j = B.reindex(q.index); cover = int(j.bid.notna().sum()); eq = bool(np.array_equal(j.bid.values, q.bid.values) and np.array_equal(j.ask.values, q.ask.values))
    pre = B[B.index < q.index[0]]; mc = m.close.reindex(pre.index)
    pad_ok = bool(mc.notna().all() and np.allclose(pre.bid.values, mc.values * (1 - 2.2e-4)) and np.allclose(pre.ask.values, mc.values * (1 + 2.2e-4)))
    before_s3 = bool(B.index[-1] < lib.S3[0] and q.index[-1] < lib.S3[0]) and g.max_day() <= l2t.S3_DAY
    RV = lib.snap('replayvenue'); LB = lib.snap('livebot')
    v = RV.ReplayVenue(book, trades, limits=LB.Limits({'baseMin': .00026, 'quoteMin': 10.}), fm=0., ft=0., bal={'USD': 1000., 'BTC': 0.})
    t0 = book[0][0]; v.step(t0 + 60); qd = v._quote()
    o1 = v.place('a10-1', 'buy', 'Limit', .001, price=qd['bid'], extra={'postOnly': True}); o2 = v.place('a10-2', 'buy', 'Limit', .001, price=qd['ask'] * 1.001)
    for k in range(1, 240): v.step(t0 + 60 + 60 * k)
    accepted = o1['status'] in ('open', 'filled') and o2['status'] == 'filled'
    return eq and cover == len(q) and pad_ok and accepted and before_s3, f'quote minutes {len(q)} covered {cover}; bid/ask identical {eq}; pre-quote pad {pad_ok}; venue accepts {accepted}; every row before S3 {before_s3}'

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
        return before_ok and after_ok and not bare and all_found, (f"the first version's requests under the guard (fake store; before): {first}; this version's ranges (after): "
                                                     f"last requested day {g.max_day()} <= first S3 day {l2t.S3_DAY} {after_ok}; loader calls without a range in {list(REAL_STORE_CHECKS)}: {bare}")
    R.run('no-S3', 'the real-store checks read no S3 day: the S3 guard refuses an open or S3 range before the store is queried (PREREG-2 L2.P, 2.3, 2.9)', guard)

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
    rg = l2t.rngs(4); x = rg[0].standard_normal(600) * .01; y = rg[1].standard_normal(600) * .01
    noise = rg[2].standard_normal(600) * 1e-16
    const = np.full(600, .003); near = .003 + noise; zero = np.zeros(600); dustd = noise
    LS._FB_CACHE = os.path.join(l2t.TMPD, 'fixedb_cv_r1.json')     # never write the real cache from a test (L2-13 owns it)
    V = l2t.load_v011_module('lib_stats.py', 'v011_lib_stats'); V._FB_CACHE = LS._FB_CACHE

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
            r = LS._paired_boot(x, x, stat, B=300); r2 = LS._paired_boot(x, x + noise, stat, B=300)
            ok &= r['constant'] and r['p'] == 1. and np.isnan(r['t']) and r2['constant']
        rv = LS._paired_boot(x + .001, x, 'mean', B=300); ok &= rv['var_floor'] and rv['t'] == 0.          # a constant nonzero difference
        ro = LS._paired_boot(x, y, 'mean', B=300); bo = V._paired_boot(x, y, 'mean', B=300); ok &= ro['t'] == bo['t'] and ro['p'] == bo['p']
        det.append(f"paired_boot identical: constant, p 1; constant nonzero difference: t {rv['t']} flagged; ordinary equal to V0.11 {ro['t'] == bo['t']}")
        # R2 (L2-10, V0.11 deviation D-B4-15) moved the automatic block floor from 5 to 10, so this L2-11 identity on ordinary series is
        # checked at one explicit block (the V0.12 automatic block) in both versions; L2-10's own test (test_r2.py) checks the floor
        bl = int(round(max(10., LS.politis_white(x - y))))
        lw = LS._ledoit_wolf_sharpe(x, x, B=100); lw2 = LS._ledoit_wolf_sharpe(x, near, B=100); lwo = LS._ledoit_wolf_sharpe(x, y, B=100, block=bl); lwb = V._ledoit_wolf_sharpe(x, y, B=100, block=bl)
        blw = V._ledoit_wolf_sharpe(x, near, B=100)['stat']
        ok &= lw['constant'] and lw['p_one'] == 1. and lw2['var_floor'] and lw2['stat'] == 0. and lwo['stat'] == lwb['stat'] and lwo['p_one'] == lwb['p_one']
        det.append(f"ledoit_wolf_sharpe identical: constant; against a near-constant series: before {blw:.3g}, after t 0 flagged; ordinary equal at block {bl} {lwo['stat'] == lwb['stat']}")
        cb = LS._cluster_boot(lambda i: float(np.mean(zero[i])), np.arange(600) // 20, B=200); cbo = LS._cluster_boot(lambda i: float(np.mean(x[i])), np.arange(600) // 20, B=200)
        cbb = V._cluster_boot(lambda i: float(np.mean(x[i])), np.arange(600) // 20, B=200)
        ok &= cb['constant'] and cb['p'] == 1. and cbo['t'] == cbb['t']
        det.append(f"cluster_boot on a zero statistic: constant, p 1 (before t {V._cluster_boot(lambda i: float(np.mean(zero[i])), np.arange(600) // 20, B=200)['t']}); ordinary equal {cbo['t'] == cbb['t']}")
        p1 = (x > 0).astype(float); dl = LS._delong(p1, x, x); dl1 = LS._delong(p1, x)
        ok &= dl['constant'] and dl['p_two'] == 1. and dl1['var_floor'] and dl1['z'] == 0.
        det.append(f"delong identical forecasts: constant, p 1; perfect separation: z 0 flagged (before {V._delong(p1, x)['z']})")
        return bool(ok), '; '.join(det)
    R.run('L2-11-pairs', 'paired_boot, ledoit_wolf_sharpe, cluster_boot, delong: identical series constant (p = 1), degenerate variance t = 0 flagged', pairs)

    def families():
        D = np.c_[x, zero, x + .0005, dustd]; s = LS._stepm(D, B=400, seed=3); s2 = LS._stepm(D[:, [0, 2]], B=400, seed=3); sb = V._stepm(D, B=400, seed=3)
        ok = bool(s['constant'][1] and s['constant'][3] and s['p_adj'][1] == 1. and s['p_adj'][3] == 1. and np.array_equal(s['p_adj'][[0, 2]], s2['p_adj']))
        so = LS._stepm(np.c_[x, y], B=400, seed=3); sob = V._stepm(np.c_[x, y], B=400, seed=3); ok &= bool(np.array_equal(so['p_adj'], sob['p_adj']))
        sp = LS._spa(np.c_[zero, dustd, zero], B=300); spb = V._spa(np.c_[zero, dustd, zero], B=300)
        ok &= sp['p'] == 1. and sp['p_lower'] == 1. and sp['p_upper'] == 1.
        spo = LS._spa(np.c_[x + .001, y], B=300); spob = V._spa(np.c_[x + .001, y], B=300); ok &= spo['p'] == spob['p'] and spo['T'] == spob['T']
        L = np.c_[x ** 2, x ** 2, y ** 2]; mc = LS._mcs(L[:, :2], B=300); mcb = V._mcs(L[:, :2], B=300); mco = LS._mcs(np.c_[x ** 2, y ** 2], B=300); mcob = V._mcs(np.c_[x ** 2, y ** 2], B=300)
        ok &= bool(np.all(mc['p'] == 1.) and mc['constant'] and not mc['var_floor'] and np.array_equal(mco['p'], mcob['p']))
        # L2 fix round of R1 (verifier finding on mcs): members that differ by a fixed amount every day have a degenerate variance (t = 0,
        # p = 1 by the t = 0 rule) but are not identical: var_floor only, never `constant`
        sh = LS._mcs(np.c_[x ** 2, x ** 2, x ** 2 + .001], B=300); shb = V._mcs(np.c_[x ** 2, x ** 2, x ** 2 + .001], B=300)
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
            r = LS._paired_boot(xn, y, st, B=300); chk(f'paired_boot {st}', float(r['t']), (('constant', r['constant']), ('var_floor', r['var_floor']))); chk(f'paired_boot {st} p', float(r['p'])); chk(f'paired_boot {st} est', float(r['est']))
        r = LS._paired_boot(zn, zero, 'mean', B=300); chk('paired_boot zeros+NaN', float(r['t']), (('constant', r['constant']),))
        r = LS._ledoit_wolf_sharpe(xn, y, B=50); chk('ledoit_wolf_sharpe', float(r['stat']), (('constant', r['constant']), ('var_floor', r['var_floor']))); chk('ledoit_wolf_sharpe p', float(r['p_one']))
        r = LS._cluster_boot(lambda i: float(np.mean(xn[i])), np.arange(600) // 20, B=100); chk('cluster_boot', float(r['t']), (('constant', r['constant']), ('var_floor', r['var_floor']))); chk('cluster_boot p', float(r['p']))
        r = LS._delong((x > 0).astype(float), xn, y); chk('delong', float(r['z']), (('constant', r['constant']), ('var_floor', r['var_floor'])))
        r = LS._clark_west(y + .002, xn, y); chk('clark_west', float(r['stat']), (('constant', r['constant']), ('var_floor', r['var_floor'])))
        try: LS._mcs(np.c_[xn ** 2, y ** 2], B=100); mcs_ref = 'no exception'
        except ValueError: mcs_ref = 'ValueError'
        cw0 = LS._clark_west(y + .002, x, x)      # the convention itself is unchanged: identical forecasts stay `constant`
        before = dict(sharpe=V.sharpe(xn), newey_west=V._newey_west(xn)['t'], paired_boot_mean_p=V._paired_boot(xn, y, 'mean', B=300)['p'],
                      ledoit_wolf_p=V._ledoit_wolf_sharpe(xn, y, B=50, block=10)['p_one'], cluster_boot_p=V._cluster_boot(lambda i: float(np.mean(xn[i])), np.arange(600) // 20, B=100)['p'])
        good = not bad and ok_dm and mcs_ref == 'ValueError' and cw0['constant']
        return good, (f'a NaN day gives NaN t, p and Sharpe with no constant or var_floor flag in {len(out)} cases (failures {bad}); dm_hln drops non-finite days '
                      f'as V0.11 {ok_dm}; mcs refuses NaN losses ({mcs_ref}); identical forecasts still constant {cw0["constant"]}; V0.11 on the same NaN input: '
                      + ', '.join(f'{k} {v if np.isfinite(v) else "nan"}' for k, v in before.items()))
    R.run('L2-11-nan', 'missing data are not under the convention: a NaN day gives NaN statistics, never t = 0, Sharpe 0, constant or var_floor', missing)

    def identity():
        # L2 fix round of R1 (verifier finding): t = est / se, V0.11's formula, so ordinary series give bit-identical t and p (the first
        # version computed est / sqrt(se * se * n / n), which differed in the last bit in a few percent of draws)
        rg2 = l2t.rngs(6)[5]; diff = dict(paired_boot=0, ledoit_wolf_sharpe=0, cluster_boot=0, delong=0, newey_west=0, fixedb_t=0, dm_hln=0); n_ = 200
        for k in range(n_):
            a_ = rg2.standard_normal(300) * .01; b_ = rg2.standard_normal(300) * .01 + .0003; cl = np.arange(300) // 10
            r1 = LS._paired_boot(a_, b_, 'mean', B=100, seed=k); r0 = V._paired_boot(a_, b_, 'mean', B=100, seed=k); diff['paired_boot'] += (r1['t'] != r0['t']) or (r1['p'] != r0['p'])
            r1 = LS._ledoit_wolf_sharpe(a_, b_, B=10, block=10, seed=k); r0 = V._ledoit_wolf_sharpe(a_, b_, B=10, block=10, seed=k); diff['ledoit_wolf_sharpe'] += (r1['stat'] != r0['stat']) or (r1['p_one'] != r0['p_one'])
            r1 = LS._cluster_boot(lambda i: float(np.mean(a_[i])), cl, B=40, seed=k); r0 = V._cluster_boot(lambda i: float(np.mean(a_[i])), cl, B=40, seed=k); diff['cluster_boot'] += (r1['t'] != r0['t']) or (r1['p'] != r0['p'])
            yy = (a_ + .01 * rg2.standard_normal(300) > 0).astype(float)
            r1 = LS._delong(yy, a_, b_); r0 = V._delong(yy, a_, b_); diff['delong'] += (r1['z'] != r0['z']) or (r1['p_two'] != r0['p_two'])
            r1 = LS._delong(yy, a_); r0 = V._delong(yy, a_); diff['delong'] += (r1['z'] != r0['z'])
            r1 = LS._newey_west(a_ - b_); r0 = V._newey_west(a_ - b_); diff['newey_west'] += (r1['t'] != r0['t']) or (r1['p_one'] != r0['p_one'])
            r1 = LS._fixedb_t(a_ - b_); r0 = V._fixedb_t(a_ - b_); diff['fixedb_t'] += (r1['t'] != r0['t'])      # p: the simulated table of L2-13
            r1 = LS._dm_hln(a_ - b_); r0 = V._dm_hln(a_ - b_); diff['dm_hln'] += (r1['stat'] != r0['stat']) or (r1['p_one'] != r0['p_one'])
        return all(v == 0 for v in diff.values()), f'{n_} synthetic pairs: draws whose t or p differs from V0.11 (bit for bit) {diff}'
    R.run('L2-11-identity', 'on ordinary series every statistic under the convention gives V0.11\'s t and p bit for bit (200 synthetic pairs)', identity)


# ===================================================================================================================== main
def main():
    R = Results('R1')
    t_start(R); t_systemic(R)
    r = l2t.run_four(['lib.epoch_s']); R.check('sys-epoch-units', all(eq for v in r.values() for _, _, eq in v),
                                             'epoch_s, epoch_ms, epoch_min, epoch_day: exact epoch values at s, ms, us, ns (UTC, other zone, naive, Series, array)', str({k: v[0][1] for k, v in r.items()}))
    t_no_s3(R); t_l2_1(R); t_l2_2(R); t_l2_3(R); t_l2_12(R)
    r = l2t.run_four(['lib._day']); R.check('L2-12-day', all(eq for v in r.values() for _, _, eq in v), 'lib._day: naive, UTC-aware and Tokyo-aware stamps give the same UTC day at four units (V0.11 dropped the zone)', '')
    t_l2_11(R)
    R.save('test_r1')
    return R.exit_code()

if __name__ == '__main__':
    sys.exit(main())
