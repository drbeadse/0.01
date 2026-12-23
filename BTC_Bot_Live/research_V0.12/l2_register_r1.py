"""research_V0.12 batch L2, sub-batch R1 (completion round of the R1 fix round; the R1 verifier's finding 10): the two R1 runs that wrote
to out/ are registered as infrastructure keys (PREREG-2 2.9: deterministic and descriptive entries are registered and counted; section 3:
L2's runs are infrastructure or deterministic keys).

  * l2_start.py (2026-12-22 07:19 UTC): the byte copies of V0.11's four library files and out/lib_provenance.csv (section 3, "Rules");
  * l2_env.py   (2026-12-22 07:24 UTC): out/env.json, the package versions every batch asserts (section 3, "Systemic fixes"; K6).

Both ran before the register existed (L2-18 made it at 08:47 UTC, and the snapshot's trials module, which every registration uses, is
L2-16's), so they could not be registered before they ran; they are registered here, after the run, and each 'ran' line says so. That
order departs from 2.9 and is logged as deviation D-V12-L2-12 in L2_OWNER_SESSION.md (the same case as D-V12-L2-3 for L2-16 and L2-18).
Registration goes through lib.begin_run, the thin copy of the snapshot's trials.begin_run with committed= the pinned-hash check (L2-17):
no git. Each key's config holds the SHA-256 of the file the run wrote, and each 'ran' note ends with that hash's first hex digits, so
the line is tied to the artefact; before anything is written both artefacts are checked against their .sha256 files and against V0.11's
sources. The notes were written with 16 digits; the snapshot's trials module keeps the first 300 characters of a note, which left 10
digits on the start step's line and 16 on env.json's (this paragraph was corrected after the run; the code that ran is unchanged
except for the dry run's own check of those digits).

Run once from research_V0.12:  python3 -I l2_register_r1.py        (it refuses to run again once the register holds its lines)
Dry run:                       python3 -I l2_register_r1.py --dry  (the same code on a throw-away register; out/ is not written)
No git, no network, no market data."""
import sys; sys.dont_write_bytecode = True
import csv, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ.setdefault(_v, '1')
import lib

NAME_START = "L2 start: the four V0.12 library files as byte copies of V0.11's, hashes in out/lib_provenance.csv (not a hypothesis test)"
NAME_ENV = 'L2 env: the package versions written to out/env.json and asserted by every batch (K6; not a hypothesis test)'
WHY_LATE = ('before the register existed (L2-18 made it at 08:47 UTC; the snapshot holds the trials module every registration uses); registered after the run by '
            'l2_register_r1.py in the completion round of the R1 fix round (deviation D-V12-L2-12)')


def artefacts():
    """the two artefacts, checked: (rows of out/lib_provenance.csv, its SHA-256, out/env.json, its SHA-256); raises if one does not
    match its .sha256 file, if a V0.11 source no longer has the recorded hash, or if the versions are not the running ones"""
    p = os.path.join(lib.OUT, 'lib_provenance.csv'); hp = lib.sha256_file(p)
    if open(os.path.join(lib.OUT, 'lib_provenance.sha256'), encoding='utf-8').read().split()[0] != hp: raise SystemExit('out/lib_provenance.csv does not match out/lib_provenance.sha256')
    rows = list(csv.DictReader(open(p, encoding='utf-8')))
    for r in rows:
        if r['identical'] != 'True' or r['copy_sha256_at_start'] != r['source_sha256']: raise SystemExit(f"{r['file']}: not recorded as a byte copy")
        if lib.sha256_file(os.path.join(lib.ROOT, r['source'])) != r['source_sha256']: raise SystemExit(f"{r['source']} no longer has the recorded hash")
    e = os.path.join(lib.OUT, 'env.json'); he = lib.sha256_file(e)
    if open(os.path.join(lib.OUT, 'env.sha256'), encoding='utf-8').read().split()[0] != he: raise SystemExit('out/env.json does not match out/env.sha256')
    lib.check_env()
    return rows, hp, json.load(open(e, encoding='utf-8')), he


def register_both():
    """the two registrations and their 'ran' lines through lib.begin_run, on the register lib.register() returns; returns the two keys"""
    rows, hp, env, he = artefacts()
    r1 = lib.begin_run('infrastructure', NAME_START,
                       dict(item='L2 start', lib_provenance_sha256=hp, files={r['file']: r['source_sha256'] for r in rows}), None,
                       [os.path.join(HERE, 'l2_start.py')], prereg=lib.prereg_id('3'))
    r1.done('ran', n=len(rows), note=f"ran {rows[0]['utc']} {WHY_LATE}; out/lib_provenance.csv sha256 {hp[:16]}")
    r2 = lib.begin_run('infrastructure', NAME_ENV,
                       dict(item='L2 env', env_sha256=he, python=env['python'], packages=env['packages']), None,
                       [os.path.join(HERE, 'l2_env.py'), os.path.join(HERE, 'lib.py')], prereg=lib.prereg_id('L2.1'))
    r2.done('ran', n=len(env['packages']), note=f"ran {env['utc']} {WHY_LATE}; out/env.json sha256 {he[:16]}")
    return r1.key, r2.key


def lines_of(path):
    return [json.loads(x) for x in open(path, encoding='utf-8') if x.strip()]


def main(argv=()):
    dry = '--dry' in argv
    prereg = lib.check_prereg(); lib.check_env(); lib.check_snapshot(); n0, size0 = lib.check_register()
    have = [r for r in lines_of(lib.REGISTER) if r.get('name') in (NAME_START, NAME_ENV)]
    if dry:
        with lib.temp_register() as REG:
            k1, k2 = register_both(); rows = lines_of(REG.T.path)
        same = os.path.getsize(lib.REGISTER) == size0
        shape = [(r['family'], r['kind'], r['status'], r['key'] == (k1 if r['name'] == NAME_START else k2)) for r in rows]
        _, hp, _, he = artefacts(); digits = [r['note'].rsplit('sha256 ', 1)[1] for r in rows if r['status'] == 'ran']       # as stored: a note is cut at 300 characters
        tied = len(digits) == 2 and all(len(d) >= 8 and h.startswith(d) for d, h in zip(digits, (hp, he)))
        ok = shape == [('infrastructure', 'research', 'registered', True), ('infrastructure', 'research', 'ran', True)] * 2 and k1 != k2 and same and tied
        for r in rows: print('[R1 register, dry]', {k: str(v) for k, v in r.items() if k in ('family', 'kind', 'name', 'status', 'label', 'prereg', 'note', 'n')})
        print(f"[R1 register, dry] {'PASS' if ok else 'FAIL'}: 4 lines on a throw-away register (two registrations, two 'ran' lines, two keys); each 'ran' note ends with "
              f"{[len(d) for d in digits]} leading hex digits of its file's SHA-256 {tied}; the real register is unchanged {same}")
        return 0 if ok else 1
    if have: raise SystemExit(f'the register already holds {len(have)} line(s) of these two runs: they are registered once')
    k1, k2 = register_both()
    tail = [r for r in lines_of(lib.REGISTER) if r.get('name') in (NAME_START, NAME_ENV)]
    n1, size1 = lib.check_register()
    ok = len(tail) == 4 and n1 == n0 and size1 > size0 and {r['key'] for r in tail} == {k1, k2}
    print(f'[R1 register] PREREG {prereg[:16]} matches out/prereg.sha256 (committed= the pinned-hash check: {lib.prereg_committed(lib.PREREG_FILE)}; no git)')
    for r in tail: print('[R1 register]', r['status'], '|', r['name'][:80], '|', r.get('prereg', ''), '|', (r.get('note') or '')[:200])
    print(f"[R1 register] {'PASS' if ok else 'FAIL'}: 4 lines appended to out/trials.jsonl ({size0:,} -> {size1:,} bytes); the V0.11 prefix is intact {n1 == n0}")
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
