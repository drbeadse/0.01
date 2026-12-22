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
No git, no network."""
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
        res['window_end_day'] = int(bd)
        rows_all = {k: fr[k][m1] for k in lib.FRAME_COLS}
    else:
        e = last_whole_end(TF, nm, b) if nm != '1m' else b * 1440
        acc1 = acc2 = None; x = a; parts = []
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
            parts.append({k: fr[k][m1] for k in ('t0', 't1', 'done')})
            x = y
        res['frame28_vs_Store_frame'] = acc1; res['phase0_vs_stored'] = acc2; res['window_end_day'] = int(b)
        rows_all = {k: np.concatenate([p[k] for p in parts]) for k in ('t0', 't1', 'done')}
    res['windows'] = lib.frame28_windows(nm, rows_all, a, res['window_end_day'], first, None)
    res['secs'] = round(time.time() - t_0, 1)
    return res


def main():
    dev = '--dev' in sys.argv[1:]
    lib.check_prereg(); lib.check_env(); lib.check_snapshot()
    TF = lib.snap('tf28'); H = lib.snap('histstore'); st = lib.store()
    sp = st.span(); first_day = int(sp['day0'])
    first = int(st.first_min())
    if dev:
        a, b = lib._day('2019-01-17'), lib._day('2019-05-17')            # 120 days, not aligned to the 30-day blocks (edge cases)
        ck = None; outp = os.path.join(lib.CACHE, 'dev', 'r3', 'frame28_k8_dev.json'); run = None
    else:
        a, b = first_day, S3_DAY
        ck = os.path.join(lib.CACHE, 'r3_k8_ckpt'); os.makedirs(ck, exist_ok=True); outp = os.path.join(lib.OUT, 'frame28_k8.json')
        if os.path.exists(outp): raise SystemExit('out/frame28_k8.json exists: K8 already ran (it runs once)')
        cfg = dict(item='L2-20', check='K8', day0=a, day1=b, frames=list(TF.NAMES), app_snapshot_sha256=lib.sha256_file(lib.SNAP_HASHES))
        name = 'L2-20 K8: lib.frame28 vs Store.frame and the phase grids at offset 0 vs the stored candles, field by field (identity check)'
        mark = os.path.join(ck, 'registered.json')
        if os.path.exists(mark): run = None; key = json.load(open(mark))['key']        # a resumed run keeps its registration
        else:
            run = lib.begin_run('deterministic', name, cfg, (day_iso(a), day_iso(b - 1)),
                                [os.path.join(HERE, 'l2_frame28.py'), os.path.join(HERE, 'lib.py')], prereg=lib.prereg_id('L2.1'), kind='test')
            key = run.key; json.dump(dict(key=key, kind=run.kind, family=run.family, name=run.name, label=run.label, prereg=run.prereg), open(mark, 'w'))
    print(f'[L2-20] window: days {a}..{b} (exclusive; first stored day {first_day}, S3 starts at day {S3_DAY}); 28 frames', flush=True)
    t0 = time.time(); results = {}
    for nm in TF.NAMES:
        cp = os.path.join(ck, f'{TF.SAFE[nm]}.json') if ck else None
        if cp and os.path.exists(cp): results[nm] = json.load(open(cp)); print(f'[L2-20] {nm}: resumed from its checkpoint', flush=True); continue
        r = run_frame(TF, H, st, nm, a, b, first, None)
        if cp: json.dump(r, open(cp + '.tmp', 'w'), default=str); os.replace(cp + '.tmp', cp)
        results[nm] = r
        f1, f2 = r['frame28_vs_Store_frame'], r['phase0_vs_stored']
        print(f"[L2-20] {nm}: frame28 == Store.frame {f1['equal']} ({f1['candles']} candles; fields differing {f1['fields_bad']}; max |diff| {f1['max_abs_float']}, {f1['max_abs_int']}); "
              f"phase grid at offset 0 == stored candles {f2['equal']} ({f2['candles']} candles; fields differing {f2['fields_bad']}) [{r['secs']} s]", flush=True)
        for w in r['windows']: print(f"[frame28] {nm} {w['window']} {w['start']}..{w['end']}: n_eff {w['n_eff']:,.1f} ({w['verdict_en']}); complete candles {w['candles']:,}", flush=True)
    ok20 = all(r['frame28_vs_Store_frame']['equal'] for r in results.values()); ok8 = all(r['phase0_vs_stored']['equal'] for r in results.values())
    n20 = sum(r['frame28_vs_Store_frame']['candles'] for r in results.values()); n8 = sum(r['phase0_vs_stored']['candles'] for r in results.values())
    out = dict(item='L2-20, K8', window_days=[a, b], window=[day_iso(a), day_iso(b - 1)],
               frames=results, frame28_equals_Store_frame=ok20, phase0_equals_stored=ok8, candles_compared_frame28=n20, candles_compared_phase0=n8,
               prereg=lib.check_prereg(), app_snapshot_sha256=lib.sha256_file(lib.SNAP_HASHES), secs=round(time.time() - t0, 1),
               utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), dev=dev,
               note='booleans, counts and maximum differences only; S3 and later never read; frames read from the bar table end at their last whole candle before S3')
    data = (json.dumps(out, indent=1, sort_keys=True, default=str) + '\n').encode()
    with open(outp + '.tmp', 'wb') as f: f.write(data)
    os.replace(outp + '.tmp', outp)
    if not dev:
        with open(os.path.join(lib.OUT, 'frame28_k8.sha256'), 'w') as f: f.write(f'{hashlib.sha256(data).hexdigest()}  out/frame28_k8.json\n')
        R = lib.register(); st_ = 'passed' if (ok20 and ok8) else 'failed'
        R.update(key, st_, n=n8, note=f'28 frames; frame28 == Store.frame {ok20} on {n20} candles; phase grids at offset 0 == stored candles {ok8} on {n8} candles; days {a}..{b}')
    print(f"[L2-20] {'PASS' if ok20 else 'FAIL'} L2-20: lib.frame28 equals Store.frame bit for bit on all 28 frames ({n20:,} candles)", flush=True)
    print(f"[L2-20] {'PASS' if ok8 else 'FAIL'} K8: the phase grids at offset 0 equal the stored candles field by field on all 28 frames ({n8:,} candles)", flush=True)
    print(f'[L2-20] wrote {os.path.relpath(outp, HERE)}' + ('' if dev else ' and out/frame28_k8.sha256') + f' ({round(time.time() - t0, 1)} s)', flush=True)
    return 0 if (ok20 and ok8) else 1


if __name__ == '__main__':
    sys.exit(main())
