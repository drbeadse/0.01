"""The S3 guard's registry (L2 fix round of R3; owner-session decision D-V12-L2-1 item 4: every real-data access of the lib loaders
either refuses rows after 2025-12-08 before it queries, or names a batch whose vault_open line is in the register; a loader called
without a window must not read S3 silently).

tests_l2/test_r3.py (check S3-registry) scans every function of research_V0.12/lib*.py for a call that can read stored or downloaded
data (SOURCES below) and requires each such function to be classified here, so a later lib function that reads data cannot be added
without saying how S3 is kept out of it. Pure reading: nothing here imports or runs a lib module.

Classes (each checked on the function's code, comments and strings blanked):
  'guard'     the function applies the guard itself: its code calls one of GUARDS (s3_allowed, s3_days, s3_end, s3_cut, _dl_end,
              _files_before_s3, _window_days, cut_inputs, _cut_bench, _funding_daily, s3_batch, lib_engine's _vault) before or right
              after it loads. That a synthetic opening opens none of them on real data is test_r3's S3-synthetic (finding B-1);
  'store'     its only source is the minute store behind lib.store(), which is the guarded store (lib._guarded_store_class): a
              window without an end, or into S3, is refused there before the query; the code calls store() or takes a store argument;
  'via'       its data come only from the named lib functions, each of them classified 'guard', 'store' or 'via';
  'not data'  the call reads no market data (the register, hash and provenance files, the download log, source files, a simulated
              table, a file the caller names for a synthetic fixture); the reason says what it reads.
"""
import os, re, sys
sys.dont_write_bytecode = True
if os.path.dirname(os.path.abspath(__file__)) not in sys.path: sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))    # python3 -I adds no script folder
import l2scan

# a call that can read stored or downloaded rows
SOURCES = re.compile(r"\bstore\s*\(\s*\)|\.\s*(?:m1|alt|bars|one|frame|last_min|m1_minute|daily_closes|daily_rv)\s*\(|\bdl\s*\(|\bread_csv\s*\(|\b_zip_rows\s*\(|"
                     r"\bpickle\s*\.\s*load\s*\(|\bjson\s*\.\s*load\s*\(|\bopen\s*\(|\bload_rf\s*\(|\bload_funding\s*\(|\bread_pickle\s*\(")
GUARDS = re.compile(r"\b(?:s3_allowed|s3_days|s3_end|s3_cut|_dl_end|_files_before_s3|_window_days|cut_inputs|_cut_bench|_funding_daily|s3_batch|_vault)\s*\(|_S3\s*\[")
RAW_FILES = re.compile(r"\bread_csv\s*\(|\b_zip_rows\s*\(|\bpickle\s*\.\s*load\s*\(|\bread_pickle\s*\(")

REGISTRY = {
    # ---- lib.py: the guard itself and the guarded store
    'lib.vault_registered': ('not data', 'the register (a trial log), read through trials.Trials.rows'),
    'lib._guarded_store_class': ('guard', 'the guarded store: every Store method that reads rows checks the vault state first'),
    'lib.guarded_store': ('via', 'builds the guarded store', ('_guarded_store_class',)),
    'lib.store': ('via', 'the guarded store on the bot\'s minute store file', ('guarded_store',)),
    # ---- lib.py: window loaders on the minute store
    'lib.minutes': ('store', 'Store.m1 with the caller\'s window'),
    'lib._alt_frame': ('store', 'Store.alt with the caller\'s window (binance_minutes, cex_quotes)'),
    'lib.daily_closes_ext': ('store', 'Store.daily_closes: the daily closes before the minutes begin (2010-07-18 .. 2011-08-17), no row near S3'),
    'lib.frame': ('store', 'Store.frame with the caller\'s window'),
    'lib._store_minute_span': ('store', 'first_min always; last_min only when the window reaches the store\'s last day (refused there without a vault)'),
    'lib._prev_close': ('store', 'Store.m1 on days before the window start'),
    'lib._frame_low': ('store', 'Store.m1 block by block inside the window that _window_days checked'),
    'lib.frame28': ('guard', 'the window through _window_days (s3_days on a guarded store), then Store.m1 inside it (_frame_low, _frame_high)'),
    'lib.phase_grid': ('guard', 'the window through _window_days (s3_days on a guarded store), then Store.m1 inside it'),
    'lib.binance_minutes': ('via', 'Store.alt with the caller\'s window', ('_alt_frame',)),
    'lib.cex_quotes': ('via', 'Store.alt with the caller\'s window', ('_alt_frame',)),
    'lib._window_days': ('guard', 's3_days on a guarded store before any query'),
    'lib._minutes_to_engine_close': ('store', 'Store.m1 up to the end day and Store.m1_minute for the one minute that closes it (the engine clock)'),
    'lib.daily_close': ('guard', 's3_end, then the minutes up to that end only'),
    'lib.rv1_daily': ('guard', 's3_end sets the last day the snapshot\'s magnitude.daily_rv reads; the cache file is per vault state'),
    'lib.rv5_daily': ('guard', 's3_end; the minutes up to the allowed end only; the cache file is per vault state'),
    # ---- lib.py: stored files
    'lib.cm': ('guard', 's3_cut right after the time column is parsed, and again after the lag'),
    'lib.rf': ('guard', 's3_cut before the numeric conversion'),
    'lib._zip_rows': ('not data', 'reads the csv of one zip file its caller names; the callers (funding, metrics, premium, the kline and BVOL loaders) pick the files and cut the rows'),
    'lib.funding': ('guard', '_files_before_s3 (no file of an S3 month is opened) and s3_cut'),
    'lib.metrics': ('guard', '_files_before_s3 (no daily file from 2025-12-09) and s3_cut'),
    'lib.premium': ('guard', '_files_before_s3 and s3_cut'),
    # ---- lib.py: downloads
    'lib.dl': ('not data', 'downloads a file as bytes into the cache and logs it; parses nothing (the loaders that parse it are guarded)'),
    'lib.dl_identity_status': ('not data', 'the download log (URLs, statuses)'),
    'lib.binance_klines': ('guard', '_dl_end for the months asked for, s3_cut on the rows'),
    'lib.bvol': ('guard', '_dl_end for the daily files asked for, s3_cut on the rows'),
    'lib.deribit_dvol': ('guard', '_dl_end for the range asked for, s3_cut on the rows'),
    'lib.fred': ('guard', 's3_cut on the whole-history file'),
    'lib.cex_trades': ('guard', 's3_end (exclusive) on day1; the rows are cut at day1'),
    'lib.hl_funding': ('guard', '_dl_end (exclusive); the rows are cut at that end'),
    'lib.kraken_funding': ('guard', 's3_cut on the whole-history file'),
    'lib.okx_funding': ('guard', 's3_cut on the paged history'),
    'lib.okx_lending': ('guard', 's3_cut on the paged history'),
    # ---- lib.py: not market data
    'lib.sha256_file': ('not data', 'hashes a file\'s bytes'),
    'lib._module_imports': ('not data', 'Python source of a module (the import-graph walk)'),
    'lib.module_file_reads': ('not data', 'Python source of a module'),
    'lib.snap_literals': ('not data', 'Python source of the research files'),
    'lib.read_hash_file': ('not data', 'a .sha256 file'),
    'lib.snapshot_modules': ('not data', 'PROVENANCE.json of the snapshot'),
    'lib.snapshot_check': ('not data', 'PROVENANCE.json and the hash list of the snapshot'),
    'lib.check_prereg': ('not data', 'out/prereg.sha256'),
    'lib.check_env': ('not data', 'out/env.json'),
    'lib.prereg_committed': ('not data', 'out/prereg.sha256'),
    'lib.v011_register_bytes': ('not data', 'the V0.11 register and its pinned hash'),
    'lib.check_register': ('not data', 'the first bytes of the register'),
    'lib.Register.own_rows': ('not data', 'the first bytes of the register file (is it the V0.11 copy plus appends?)'),
    'lib.register_prefix_rows': ('not data', 'the V0.11 prefix of the register'),
    'lib.earlier_trials': ('not data', 'the counts of the earlier trials (out/L2_earlier_trials.json, K13)'),
    'lib.audit_raw_calls': ('not data', 'Python source of the running batch script'),
    'lib._dl_log': ('not data', 'appends a line to the download log'),
    'lib.replay_book': ('via', 'minutes and quotes of the caller\'s window', ('minutes', 'cex_quotes')),
    'lib._r3_fn': ('not data', 'the source of registry.r3_remark from the snapshot'),
    # ---- lib_engine.py
    'lib_engine.load_frozen': ('not data', 'imports the frozen engine\'s code'),
    'lib_engine._input_file': ('not data', 'hashes and, when missing, byte-copies an engine-input cache file (a byte copy is not a read, D-V12-L2-1 item 3)'),
    'lib_engine.build_inputs': ('guard', 'checks the pinned files; the rebuild from the store needs force=True and an open vault (_vault)'),
    'lib_engine._funding_daily': ('guard', 'cuts the funding rows before S3 before the frozen loader\'s daily sums (s3_batch, lib.S3)'),
    'lib_engine.inputs': ('guard', 'cut_inputs and s3_cut right after the load, before Prep'),
    'lib_engine.reduced_inputs': ('guard', 'the cached file is cut like the inputs (s3_batch); the build is refused without an open vault'),
    'lib_engine.bench': ('guard', 'the file of the current vault state, or a whole-span file through _cut_bench'),
    'lib_engine.bench_window': ('not data', 'a window benchmark file that bench_run wrote with its explicit end in the name (bench_run refuses an end inside S3)'),
    'lib_engine.bench_run': ('guard', 'without an open vault a path to the data end ends on 2025-12-08 and is named so; an end inside S3 is refused (s3_batch, s3_end); it writes the file'),
    'lib_engine.build_benchmarks': ('not data', 'writes the benchmark files (open for writing, named per vault state); its paths come from run() and engine_close(), which read the guarded inputs()'),
    'lib_engine.MinuteData.__init__': ('via', 'minutes of the caller\'s window', ('lib.minutes',)),
    # ---- lib_stats.py
    'lib_stats._fb_load': ('not data', 'the simulated fixed-b critical values cached in cache/fixedb_cv.json'),
    'lib_stats._fb_save': ('not data', 'writes the simulated fixed-b critical values'),
}


def candidates(paths=None):
    """{qualified name: sorted source calls} of every lib function whose code calls a data source"""
    out = {}
    for p in (paths or l2scan.lib_files()):
        for name, node, seg in l2scan.functions(p):
            hits = sorted({m.group(0).replace(' ', '') for m in SOURCES.finditer(l2scan.blank_strings_comments(seg))})
            if hits: out[name] = hits
    return out


def check(paths=None, registry=None):
    """dict(unclassified, stale, guard_without_call, store_with_file, via_bad): each must be empty"""
    reg = REGISTRY if registry is None else registry
    cand = candidates(paths); allf = {}
    for p in (paths or l2scan.lib_files()):
        for name, node, seg in l2scan.functions(p): allf[name] = l2scan.blank_strings_comments(seg)
    r = dict(unclassified=sorted(set(cand) - set(reg)), stale=sorted(set(reg) - set(allf)), guard_without_call=[], store_with_file=[], via_bad=[])
    for name, ent in sorted(reg.items()):
        code = allf.get(name)
        if code is None: continue
        if ent[0] == 'guard' and not GUARDS.search(code): r['guard_without_call'].append(name)
        if ent[0] == 'store' and (RAW_FILES.search(code) or not re.search(r"\bstore\s*\(\s*\)|\bst\b|\bS\b", code)): r['store_with_file'].append(name)
        if ent[0] == 'via':
            mod = name.split('.')[0]
            for h in ent[2]:
                q = h if '.' in h else f'{mod}.{h}'
                if reg.get(q, ('',))[0] not in ('guard', 'store', 'via') and not GUARDS.search(allf.get(q, '')): r['via_bad'].append((name, h))
                if not re.search(r"\b" + re.escape(h.split('.')[-1]) + r"\s*\(", code): r['via_bad'].append((name, h, 'not called'))
        if ent[0] not in ('guard', 'store', 'via', 'not data') or not ent[1]: r['via_bad'].append((name, 'class or reason missing'))
    return r


if __name__ == '__main__':
    _r = check(); _c = candidates()
    print(f"[S3-registry] {len(_c)} lib functions call a data source; unclassified {_r['unclassified']}; stale {_r['stale']}; 'guard' without a guard call {_r['guard_without_call']}; "
          f"'store' that reads a file {_r['store_with_file']}; 'via' problems {_r['via_bad']}: {'PASS' if not any(_r.values()) else 'FAIL'}")
    sys.exit(1 if any(_r.values()) else 0)
