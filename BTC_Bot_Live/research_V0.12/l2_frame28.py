"""research_V0.12 batch L2, item L2-20 and acceptance check K8 (PREREG-2 section 3; tf28.md 4.4, TF-0.7): the frame loader and the
phase grids at offset 0 against the stored candles, field by field, on the minute store (read-only, through the snapshot).

For each of the 28 frames: (a) L2-20: lib.frame28 (Store.m1 through the snapshot's tf28) against histstore.Store.frame, bit for bit on
the store's column types; (b) K8: lib.phase_grid at offset 0 (tf28.group under lib.phase_key) against the stored candles (Store.bars,
the bar table; for 1m the stored minutes). Only candles complete inside the window are compared on both sides; for a frame read from
the bar table the window ends at the end of its last whole candle before S3, so no candle that holds an S3 minute is read.
Window: the first stored day .. 2025-12-08 (S0, S1, S2; S3 is never read by L2, 2.9 and section 3). Prints and writes booleans, counts
and maximum differences only (no price, return or statistic); n_eff and sample_verdict per window (lib.frame28_windows).

Run:  python3 -I l2_frame28.py --dev   (development: a 120-day window, writes cache/dev/r3/frame28_k8_dev.json; no registration)
      nohup nice -n 10 python3 -I l2_frame28.py > cache/logs/r3_l2_20_k8.log 2>&1 &   (the single final run: registered in out/trials.jsonl as a
      deterministic check, checkpointed per frame in cache/r3_k8_ckpt/ so a restart resumes, writes out/frame28_k8.json and its .sha256)
No git, no network.

Fix round of sub-batch R3 (--fix1; the R3 verifier's two findings on the K8 record). (1) K8 reads 'the frame loader and the phase
grids at offset 0 equal to the stored candles field by field', but the first record compared lib.frame28 with Store.frame only, and
for the 14 frames built from minutes Store.frame is the same tf28 code on the same minutes, never the bar table. This version also
compares lib.frame28 with the bar table itself (Store.bars) for the 27 frames that have one (c). (2) Store.frame asks for the store's
last minute, which unpacks the day block of 2026-12-09; the first record's note 'S3 and later never read' was therefore not accurate
(no S3 minute and no price was read). The store is now behind lib's S3 guard (lib.store()), which answers that question from the
day index; this version records every request that reaches the snapshot's Store (the largest end day and minute, the last_min calls).
      nohup nice -n 10 python3 -I l2_frame28.py --fix1 > cache/logs/r3fix_l2_20_k8.log 2>&1 &   (the fix-round run: registered as a
      deterministic check before it runs, checkpointed in cache/r3_k8_fix1_ckpt/, writes out/frame28_k8_fix1.json and its .sha256
      beside the first record, which is not changed; it runs once)"""
import sys; sys.dont_write_bytecode = True
import hashlib, json, os, time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ.setdefault(_v, '1')
import numpy as np
import lib

S3_DAY = lib._day(lib.S3[0])                            # 2025-12-09: the first day L2 never reads


def last_whole_end(TF, nm, b):
    """the end minute of the last candle of `nm` (calendar grid) that ends at or before day b"""
    k = int(TF.cid(np.array([b * 1440 - 1]), nm)[0]); t0, t1 = TF.bounds(nm, np.array([k]))
    return int(t1[0]) if int(t1[0]) <= b * 1440 else int(t0[0])


def inside(r, a, b_min, first):
    if r is None or not len(r['t0']): return np.zeros(0, bool)
    t0 = np.asarray(r['t0'], np.int64); t1 = np.asarray(r['t1'], np.int64)
    return (t1 <= b_min) & ((t0 >= a * 1440) | (first >= a * 1440))


def day_iso(d):
    return str((lib.pd.Timestamp('1970-01-01') + lib.pd.Timedelta(days=int(d))).date())


def compare(x, y):
    """field-by-field comparison on the store's column types: candles (of x), the other side's count, equal, mismatched fields, max
    |difference| (floats, ints)"""
    nx, ny = int(len(x['cid'])), int(len(y['cid']))
    if nx != ny or not np.array_equal(np.asarray(x['cid'], np.int64), np.asarray(y['cid'], np.int64)):
        return dict(candles=nx, candles_other=ny, equal=False, fields_bad=['cid'], max_abs_float=None, max_abs_int=None)
    bad, mf, mi = [], 0., 0
    for c in lib.FRAME_COLS:
        dt = np.int64 if c in lib.FRAME_INTS else np.float64
        a, b = np.ascontiguousarray(x[c], dt), np.ascontiguousarray(y[c], dt)
        if a.tobytes() != b.tobytes(): bad.append(c)
        if len(a):
            d = np.abs(a - b).max()
            if dt is np.float64: mf = max(mf, float(d))
            else: mi = max(mi, int(d))
    return dict(candles=nx, candles_other=ny, equal=not bad, fields_bad=bad, max_abs_float=mf, max_abs_int=mi)


def merge_cmp(acc, r):
    if acc is None: return dict(r)
    acc['candles'] += r['candles']; acc['candles_other'] += r['candles_other']
    acc['equal'] = acc['equal'] and r['equal']; acc['fields_bad'] = sorted(set(acc['fields_bad']) | set(r['fields_bad']))
    for k in ('max_abs_float', 'max_abs_int'):
        acc[k] = None if acc[k] is None or r[k] is None else max(acc[k], r[k])
    return acc


def stored_minutes(TF, st, x, y):
    M = st.m1(x, y)
    return TF.minute_rows(M['em'], M['o'], M['h'], M['l'], M['c'], M['vs'], M['flag'])


class StoreRequests:
    """records every request that reaches the snapshot's Store (underneath lib's guarded store): the end day of each m1 request, the end
    minute of each bars request and each last_min call (fix round of R3: the K8 record states what was read)"""
    def __init__(self, H): self.H = H; self.reset()
    def reset(self): self.m1 = []; self.bars = []; self.last_min = 0
    def __enter__(self):
        H = self.H; self.old = (H.Store.m1, H.Store.bars, H.Store.last_min); rec = self
        def m1(obj, day0=None, day1=None, check=None): rec.m1.append(day1); return rec.old[0](obj, day0, day1, check)
        def bars(obj, name, t_from=None, t_to=None, *a, **k): rec.bars.append(t_to); return rec.old[1](obj, name, t_from, t_to, *a, **k)
        def last_min(obj): rec.last_min += 1; return rec.old[2](obj)
        H.Store.m1, H.Store.bars, H.Store.last_min = m1, bars, last_min
        return self
    def __exit__(self, *e):
        self.H.Store.m1, self.H.Store.bars, self.H.Store.last_min = self.old; return False
    def summary(self):
        big = 2 ** 62
        return dict(m1_requests=len(self.m1), max_m1_end_day=max((big if d is None else int(d) for d in self.m1), default=0), bars_requests=len(self.bars),
                    max_bars_end_minute=max((big if t is None else int(t) for t in self.bars), default=0), last_min_calls=int(self.last_min))


def run_frame(TF, H, st, nm, a, b, first, last):
    t_0 = time.time(); res = dict(frame=nm)
    if nm in H.HIGH or nm == '1d':
        e = last_whole_end(TF, nm, b); bd = e // 1440                      # day-aligned for 1d and every calendar frame from a week up
        fr = lib.frame28(nm, a, bd, log=None); sf = st.frame(nm, a, bd)
        m1, m2 = inside(fr, a, e, first), inside(sf, a, e, first)
        res['frame28_vs_Store_frame'] = compare({k: fr[k][m1] for k in lib.FRAME_COLS}, {k: np.asarray(sf[k])[m2] for k in lib.FRAME_COLS})
        pg = lib.phase_grid(nm, 0, a, bd); sb = st.bars(nm, a * 1440, e, limit=None)
        m3, m4 = inside(pg, a, e, first), inside(sb, a, e, first)
        res['phase0_vs_stored'] = compare({k: pg[k][m3] for k in lib.FRAME_COLS}, {k: np.asarray(sb[k])[m4] for k in lib.FRAME_COLS})
        res['frame28_vs_bar_table'] = compare({k: fr[k][m1] for k in lib.FRAME_COLS}, {k: np.asarray(sb[k])[m4] for k in lib.FRAME_COLS})   # (c), fix round of R3
        res['window_end_day'] = int(bd)
        rows_all = {k: fr[k][m1] for k in lib.FRAME_COLS}
    else:
        e = last_whole_end(TF, nm, b) if nm != '1m' else b * 1440
        acc1 = acc2 = acc3 = None; x = a; parts = []
        while x < b:
            y = min((x // H.BLOCK_DAYS + 1) * H.BLOCK_DAYS, b)
            fr = lib.frame28(nm, x, y, log=None); sf = st.frame(nm, x, y)
            ye = min(y * 1440, e)
            m1, m2 = inside(fr, x, ye, first), inside(sf, x, ye, first)
            acc1 = merge_cmp(acc1, compare({k: fr[k][m1] for k in lib.FRAME_COLS}, {k: np.asarray(sf[k])[m2] for k in lib.FRAME_COLS}))
            pg = lib.phase_grid(nm, 0, x, y)
            if nm == '1m':
                sm = stored_minutes(TF, st, x, y); sm['done'] = np.ones(len(sm['cid']), np.int64)
                sb = sm
            else: sb = st.bars(nm, x * 1440, ye, limit=None)
            m3, m4 = inside(pg, x, ye, first), inside(sb, x, ye, first)
            acc2 = merge_cmp(acc2, compare({k: pg[k][m3] for k in lib.FRAME_COLS}, {k: np.asarray(sb[k])[m4] for k in lib.FRAME_COLS}))
            if nm != '1m':                                 # (c), fix round of R3: the frame loader against the bar table itself (1m has no bar table)
                acc3 = merge_cmp(acc3, compare({k: fr[k][m1] for k in lib.FRAME_COLS}, {k: np.asarray(sb[k])[m4] for k in lib.FRAME_COLS}))
            parts.append({k: fr[k][m1] for k in ('t0', 't1', 'done')})
            x = y
        res['frame28_vs_Store_frame'] = acc1; res['phase0_vs_stored'] = acc2; res['frame28_vs_bar_table'] = acc3; res['window_end_day'] = int(b)
        rows_all = {k: np.concatenate([p[k] for p in parts]) for k in ('t0', 't1', 'done')}
    res['windows'] = lib.frame28_windows(nm, rows_all, a, res['window_end_day'], first, None)
    res['secs'] = round(time.time() - t_0, 1)
    return res


def main():
    dev = '--dev' in sys.argv[1:]; fix1 = '--fix1' in sys.argv[1:]
    lib.check_prereg(); lib.check_env(); lib.check_snapshot()
    TF = lib.snap('tf28'); H = lib.snap('histstore'); st = lib.store()
    tag = 'frame28_k8_fix1' if fix1 else 'frame28_k8'
    sp = st.span(); first_day = int(sp['day0'])
    first = int(st.first_min())
    if dev:
        a, b = lib._day('2019-01-17'), lib._day('2019-05-17')            # 120 days, not aligned to the 30-day blocks (edge cases)
        ck = None; outp = os.path.join(lib.CACHE, 'dev', 'r3', 'frame28_k8_dev.json'); run = None
    else:
        a, b = first_day, S3_DAY
        ck = os.path.join(lib.CACHE, 'r3_k8_fix1_ckpt' if fix1 else 'r3_k8_ckpt'); os.makedirs(ck, exist_ok=True); outp = os.path.join(lib.OUT, tag + '.json')
        if os.path.exists(outp): raise SystemExit(f'out/{tag}.json exists: this K8 run already ran (it runs once)')
        cfg = dict(item='L2-20', check='K8', day0=a, day1=b, frames=list(TF.NAMES), app_snapshot_sha256=lib.sha256_file(lib.SNAP_HASHES))
        name = 'L2-20 K8: lib.frame28 vs Store.frame and the phase grids at offset 0 vs the stored candles, field by field (identity check)'
        if fix1:
            cfg['fix'] = 'fix1: frame28 against the bar table; the guarded store'
            name = ('L2-20 K8 (R3 fix round): lib.frame28 vs Store.frame and vs the bar table, and the phase grids at offset 0 vs the stored candles, field by field '
                    '(identity check; the store behind the S3 guard)')
        mark = os.path.join(ck, 'registered.json')
        if os.path.exists(mark): run = None; key = json.load(open(mark))['key']        # a resumed run keeps its registration
        else:
            run = lib.begin_run('deterministic', name, cfg, (day_iso(a), day_iso(b - 1)),
                                [os.path.join(HERE, 'l2_frame28.py'), os.path.join(HERE, 'lib.py')], prereg=lib.prereg_id('L2.1'), kind='test')
            key = run.key; json.dump(dict(key=key, kind=run.kind, family=run.family, name=run.name, label=run.label, prereg=run.prereg), open(mark, 'w'))
    print(f'[L2-20] window: days {a}..{b} (exclusive; first stored day {first_day}, S3 starts at day {S3_DAY}); 28 frames', flush=True)
    t0 = time.time(); results = {}; SR = StoreRequests(H)
    for nm in TF.NAMES:
        cp = os.path.join(ck, f'{TF.SAFE[nm]}.json') if ck else None
        if cp and os.path.exists(cp): results[nm] = json.load(open(cp)); print(f'[L2-20] {nm}: resumed from its checkpoint', flush=True); continue
        SR.reset()
        with SR: r = run_frame(TF, H, st, nm, a, b, first, None)
        r['store_requests'] = SR.summary()               # what this frame asked of the snapshot's Store (kept in its checkpoint, so a resumed run still knows)
        if cp: json.dump(r, open(cp + '.tmp', 'w'), default=str); os.replace(cp + '.tmp', cp)
        results[nm] = r
        f1, f2, f3 = r['frame28_vs_Store_frame'], r['phase0_vs_stored'], r['frame28_vs_bar_table']
        print(f"[L2-20] {nm}: frame28 == Store.frame {f1['equal']} ({f1['candles']} candles; fields differing {f1['fields_bad']}; max |diff| {f1['max_abs_float']}, {f1['max_abs_int']}); "
              f"phase grid at offset 0 == stored candles {f2['equal']} ({f2['candles']} candles; fields differing {f2['fields_bad']}); frame28 == the bar table "
              + (f"{f3['equal']} ({f3['candles']} candles; fields differing {f3['fields_bad']})" if f3 else 'n/a (1m has no bar table)')
              + f"; store requests: m1 to day {r['store_requests']['max_m1_end_day']}, bars to minute {r['store_requests']['max_bars_end_minute']}, last_min {r['store_requests']['last_min_calls']} [{r['secs']} s]", flush=True)
        for w in r['windows']: print(f"[frame28] {nm} {w['window']} {w['start']}..{w['end']}: n_eff {w['n_eff']:,.1f} ({w['verdict_en']}); complete candles {w['candles']:,}", flush=True)
    ok20 = all(r['frame28_vs_Store_frame']['equal'] for r in results.values()); ok8 = all(r['phase0_vs_stored']['equal'] for r in results.values())
    # every frame but 1m has a bar table; in the full window each holds at least one complete candle (a short development window holds none of the longest frames)
    okb = all(r['frame28_vs_bar_table']['equal'] and (dev or r['frame28_vs_bar_table']['candles'] > 0) for nm, r in results.items() if nm != '1m') and results['1m']['frame28_vs_bar_table'] is None
    n20 = sum(r['frame28_vs_Store_frame']['candles'] for r in results.values()); n8 = sum(r['phase0_vs_stored']['candles'] for r in results.values())
    nb = sum(r['frame28_vs_bar_table']['candles'] for r in results.values() if r['frame28_vs_bar_table'])
    sq = [r['store_requests'] for r in results.values()]
    store = dict(guarded_store=bool(getattr(st, 's3_guard', False)), m1_requests=sum(x['m1_requests'] for x in sq), max_m1_end_day=max(x['max_m1_end_day'] for x in sq),
                 bars_requests=sum(x['bars_requests'] for x in sq), max_bars_end_minute=max(x['max_bars_end_minute'] for x in sq), last_min_calls=sum(x['last_min_calls'] for x in sq),
                 first_s3_day=int(S3_DAY), first_s3_minute=int(S3_DAY) * 1440)
    clean = store['guarded_store'] and store['last_min_calls'] == 0 and store['max_m1_end_day'] <= S3_DAY and store['max_bars_end_minute'] <= S3_DAY * 1440
    out = dict(item='L2-20, K8' + (' (fix round of R3)' if fix1 else ''), window_days=[a, b], window=[day_iso(a), day_iso(b - 1)],
               frames=results, frame28_equals_Store_frame=ok20, phase0_equals_stored=ok8, frame28_equals_bar_table=okb, candles_compared_frame28=n20, candles_compared_phase0=n8,
               candles_compared_bar_table=nb, store_requests=store, no_row_dated_2025_12_09_or_later_read=clean,
               prereg=lib.check_prereg(), app_snapshot_sha256=lib.sha256_file(lib.SNAP_HASHES), lib_sha256=lib.sha256_file(os.path.join(HERE, 'lib.py')), secs=round(time.time() - t0, 1),
               utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), dev=dev,
               note=('booleans, counts and maximum differences only. Every request that reached the snapshot\'s Store is counted in store_requests: no minute request ends after day '
                     f'{S3_DAY} (2025-12-09, exclusive), no bar request after minute {S3_DAY * 1440}, and Store.last_min is not called (the guarded store answers Store.frame from the day '
                     'index), so no row dated 2025-12-09 or later is read; frames read from the bar table end at their last whole candle before S3. The first record '
                     '(out/frame28_k8.json) is unchanged: its Store.frame calls read the stamp of the store\'s last minute (a day block of 2026-12-09; no price) and it did not compare '
                     'lib.frame28 with the bar table.'))
    data = (json.dumps(out, indent=1, sort_keys=True, default=str) + '\n').encode()
    os.makedirs(os.path.dirname(outp), exist_ok=True)
    with open(outp + '.tmp', 'wb') as f: f.write(data)
    os.replace(outp + '.tmp', outp)
    good = ok20 and ok8 and okb and clean
    if not dev:
        with open(os.path.join(lib.OUT, tag + '.sha256'), 'w') as f: f.write(f'{hashlib.sha256(data).hexdigest()}  out/{tag}.json\n')
        R = lib.register(); st_ = 'passed' if good else 'failed'
        R.update(key, st_, n=n8, note=(f'28 frames; frame28 == Store.frame {ok20} on {n20} candles; phase grids at offset 0 == stored candles {ok8} on {n8}; frame28 == the bar table {okb} '
                                       f'on {nb} (27 frames); no S3 row read {clean}; days {a}..{b}'))
    print(f"[L2-20] {'PASS' if ok20 else 'FAIL'} L2-20: lib.frame28 equals Store.frame bit for bit on all 28 frames ({n20:,} candles)", flush=True)
    print(f"[L2-20] {'PASS' if ok8 else 'FAIL'} K8: the phase grids at offset 0 equal the stored candles field by field on all 28 frames ({n8:,} candles)", flush=True)
    print(f"[L2-20] {'PASS' if okb else 'FAIL'} K8: lib.frame28 equals the bar table field by field on the 27 frames that have one ({nb:,} candles)", flush=True)
    print(f"[L2-20] {'PASS' if clean else 'FAIL'} no row dated 2025-12-09 or later read: {store}", flush=True)
    print(f'[L2-20] wrote {os.path.relpath(outp, HERE)}' + ('' if dev else f' and out/{tag}.sha256') + f' ({round(time.time() - t0, 1)} s)', flush=True)
    return 0 if good else 1


if __name__ == '__main__':
    sys.exit(main())
