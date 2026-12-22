"""research_V0.12 batch L2, item L2-18 (PREREG-2 2.9 and section 3; carry.md 2.3, 6.1; O12 (a)): the V0.12 trial register.

(1) research_V0.12/out/trials.jsonl becomes a byte copy of research_V0.11/out/trials.jsonl (V0.11 is only read), its SHA-256 written to
out/v011_register.sha256; V0.12 only appends. (2) The first appends, through lib.begin_run (the thin copy of the snapshot's
trials.begin_run with committed= the pinned-hash check, L2-17; PREREG id research_V0.12/PREREG.md#L2.1@<sha16>):
  - infrastructure: the L2-16 snapshot build and this copy (both made before the register could hold a line: the copy is the register,
    and the snapshot holds the trials module every registration uses; each line says so);
  - deterministic (kind test, as V0.11's deterministic entries), registered before they run: K3, trials.Trials.count() over the copy (the V0.11 prefix of the register): 678 distinct
    keys on 1,493 lines and the per-family keys of R 1.6; K5, the A8 analogue of the snapshot (lib.snapshot_check).
(3) out/register_k3.json and out/app_snapshot_k5.json with their .sha256 files (booleans and counts only).

Run once from research_V0.12:  python3 -I l2_register.py   (it refuses to run again once out/trials.jsonl exists). No git, no network."""
import sys; sys.dont_write_bytecode = True
import hashlib, json, os, shutil, time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ.setdefault(_v, '1')
import lib

# R 1.6 (research_V0.11/RESULTS.md 1.6; PREREG-2 L2-18): keys per family in the V0.11 register
R16 = {'F-CRASH': 31, 'F-SLEEVE': 36, 'F-RISK': 75, 'F-FALLBACK': 68, 'F-CORECLAIM': 12, 'F-EXEC': 17, 'F-SHORT': 2, 'F-VOL': 49, 'F-DIST': 63,
       'F-MULTI': 11, 'descriptive': 6, 'deterministic': 250, 'vault_2025': 29, 'infrastructure': 29}
LINES, KEYS = 1493, 678


def write_out(name, obj):
    data = (json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False, default=str) + '\n').encode('utf-8')
    p = os.path.join(lib.OUT, name)
    with open(p + '.tmp', 'wb') as f: f.write(data)
    os.replace(p + '.tmp', p)
    with open(os.path.join(lib.OUT, name.rsplit('.', 1)[0] + '.sha256'), 'w', encoding='utf-8') as f: f.write(f'{hashlib.sha256(data).hexdigest()}  out/{name}\n')
    return p


def k3_counts(TR, rows, lines):
    T = TR.Trials(lib.OUT); T.path = lib.REGISTER; T._rows = rows          # rows set by hand: the V0.11 prefix of the register
    fam = {f: T.count(f) for f in sorted({r.get('family') for r in rows})}
    V = TR.Trials(lib.OUT); V.path = lib.V011_REGISTER; V._rows = None      # cross-check: count() over V0.11's own file (read-only)
    return dict(lines=lines, lines_ok=lines == LINES, keys=T.count(), keys_ok=T.count() == KEYS, per_family=fam,
                per_family_ok=fam == R16, families_extra=sorted(set(fam) - set(R16)), families_missing=sorted(set(R16) - set(fam)),
                per_family_diff={f: (fam.get(f), R16.get(f)) for f in sorted(set(fam) | set(R16)) if fam.get(f) != R16.get(f)},
                equals_count_over_v011_file=V.count() == T.count() and all(V.count(f) == n for f, n in fam.items()))


def main():
    prereg = lib.check_prereg(); lib.check_env(); lib.check_snapshot()
    if os.path.exists(lib.REGISTER) or os.path.exists(lib.V011_REGISTER_SHA): raise SystemExit('out/trials.jsonl or out/v011_register.sha256 exists: the copy was already made (this step runs once)')
    TR = lib.snap('trials')
    # ---- (1) the byte copy
    src = open(lib.V011_REGISTER, 'rb').read(); h = hashlib.sha256(src).hexdigest()
    shutil.copyfile(lib.V011_REGISTER, lib.REGISTER)
    dst = open(lib.REGISTER, 'rb').read()
    if dst != src or hashlib.sha256(dst).hexdigest() != h: raise SystemExit('the copy differs from its source')
    with open(lib.V011_REGISTER_SHA + '.tmp', 'w', encoding='utf-8') as f: f.write(f'{h}  research_V0.11/out/trials.jsonl\n')
    os.replace(lib.V011_REGISTER_SHA + '.tmp', lib.V011_REGISTER_SHA)
    nlines = sum(1 for x in src.decode('utf-8').split('\n') if x.strip())
    print(f'[L2-18] research_V0.11/out/trials.jsonl copied byte for byte to out/trials.jsonl: {len(src):,} bytes, {nlines:,} lines, SHA-256 {h}')
    print('[L2-18] wrote out/v011_register.sha256')
    pid = lib.prereg_id('L2.1')
    print(f'[L2-18] PREREG id of the L2 library-repair rows: {pid} (committed= the pinned-hash check: {lib.prereg_committed(lib.PREREG_FILE)})')
    snap_sha = lib.sha256_file(lib.SNAP_HASHES); P = json.load(open(lib.SNAP_PROV, encoding='utf-8'))
    utc = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    # ---- (2a) the two builds that precede the register (infrastructure)
    r16 = lib.begin_run('infrastructure', 'L2-16: the V0.12 app snapshot from commit fac90a9 by the import-graph walk (not a hypothesis test)',
                        dict(item='L2-16', source_commit=lib.SNAP_COMMIT, app_snapshot_sha256=snap_sha, modules=P['modules']), None,
                        [os.path.join(HERE, 'l2_snapshot.py'), os.path.join(HERE, 'lib.py')], prereg=pid)
    r16.done('ran', n=len(P['modules']), note=f'built by l2_snapshot.py at {P["built_utc"]} before the register existed (the snapshot holds the trials module every registration uses); registered by l2_register.py right after the copy')
    r18 = lib.begin_run('infrastructure', "L2-18: the V0.12 register as a byte copy of V0.11's (not a hypothesis test)",
                        dict(item='L2-18', v011_register_sha256=h, bytes=len(src), lines=nlines), None,
                        [os.path.join(HERE, 'l2_register.py'), os.path.join(HERE, 'lib.py')], prereg=pid)
    r18.done('ran', n=nlines, note='the copy is the register, so it is registered as its first appended line after the copy')
    # ---- (2b) K3, registered before it runs: count() over the copy (the V0.11 prefix of the register)
    rk3 = lib.begin_run('deterministic', "L2-18 K3: the register copy's hash and counts (678 distinct keys on 1,493 lines; R 1.6 per family)",
                        dict(item='L2-18', check='K3', v011_register_sha256=h, want_lines=LINES, want_keys=KEYS, want_per_family=R16), None,
                        [os.path.join(HERE, 'l2_register.py'), os.path.join(HERE, 'lib.py')], prereg=pid, kind='test')
    rows = lib.register_prefix_rows()
    k3 = k3_counts(TR, rows, nlines)
    k3.update(v011_register_sha256=h, copy_sha256_at_copy=hashlib.sha256(dst).hexdigest(), copy_identical=dst == src, bytes=len(src),
              prefix_intact_after_appends=lib.check_register()[0] == len(src), prereg_id=pid, utc=utc)
    k3['ok'] = bool(k3['lines_ok'] and k3['keys_ok'] and k3['per_family_ok'] and k3['equals_count_over_v011_file'] and k3['copy_identical'])
    rk3.done('passed' if k3['ok'] else 'failed', n=nlines, note=f"keys {k3['keys']} on {nlines} lines; per family equal to R 1.6 {k3['per_family_ok']}")
    print(f"[L2-18] K3: count() over the copy: {k3['keys']} distinct keys on {nlines:,} lines (want {KEYS} on {LINES:,}): {k3['keys_ok'] and k3['lines_ok']}")
    print(f"[L2-18] K3: per-family keys {k3['per_family']}")
    print(f"[L2-18] K3: equal to R 1.6 {k3['per_family_ok']} (differences {k3['per_family_diff']}); equal to count() over research_V0.11's own file {k3['equals_count_over_v011_file']}")
    # ---- (2c) K5, registered before it runs: the A8 analogue of the snapshot
    rk5 = lib.begin_run('deterministic', 'L2-16 K5: the A8 analogue of the snapshot (hashes, import resolution, the import-graph walk)',
                        dict(item='L2-16', check='K5', app_snapshot_sha256=snap_sha), None,
                        [os.path.join(HERE, 'l2_register.py'), os.path.join(HERE, 'lib.py')], prereg=pid, kind='test')
    k5 = lib.snapshot_check(import_all=True); k5.update(app_snapshot_sha256_file_sha256=snap_sha, prereg_id=pid, utc=utc)
    rk5.done('passed' if k5['ok'] else 'failed', n=k5['hash_files'], note=f"{k5['hash_files']} files hash-matched, {len(k5['imported'])} bot modules imported from the snapshot, closure equal {k5['closure_equal']}")
    print(f"[L2-16] K5: hashes match {not k5['hash_mismatch']} ({k5['hash_files']} files); source commit {k5['commit_ok']}; byte copies {k5['source_copy_ok']}; "
          f"snap() literals in the snapshot {not k5['snap_literals_outside']}; imported outside the snapshot {k5['imported_outside_snapshot']}; app/ on sys.path {k5['app_on_sys_path']}; "
          f"walk closure equal {k5['closure_equal']}, edges outside {k5['edges_outside']}: {'PASS' if k5['ok'] else 'FAIL'}")
    # ---- (3) outputs
    write_out('register_k3.json', k3); write_out('app_snapshot_k5.json', k5)
    TA = TR.Trials(lib.OUT); TA.path = lib.REGISTER; TA._rows = None
    n_all = TA.count(); n_lines = sum(1 for x in open(lib.REGISTER, encoding='utf-8') if x.strip())
    print(f'[L2-18] after the L2 lines: {n_all} distinct keys on {n_lines:,} lines (678 + {n_all - KEYS} L2 keys); the V0.11 prefix intact {lib.check_register()[0] == len(src)}')
    print('[L2-18] wrote out/register_k3.json, out/register_k3.sha256, out/app_snapshot_k5.json, out/app_snapshot_k5.sha256')
    print(f"[L2-18] {'PASS' if k3['ok'] else 'FAIL'} K3; {'PASS' if k5['ok'] else 'FAIL'} K5")
    return 0 if (k3['ok'] and k5['ok']) else 1


if __name__ == '__main__':
    sys.exit(main())
