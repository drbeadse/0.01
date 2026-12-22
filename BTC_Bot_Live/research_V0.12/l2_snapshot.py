"""research_V0.12 batch L2, item L2-16 (PREREG-2 section 3; carry.md 2.1, 2.3): build the V0.12 snapshot of the bot's app/ modules.

Source: research_V0.12/cache/app_src_fac90a9, the committed V0.11 stage-1 app tree that the owner's session exported with
`git archive fac90a9 BTC_Bot_Live/app` (SOURCE.txt). This script never reads app/ (another job is editing it) and runs no git command.

What it does: (1) the import-graph walk (lib.import_graph) from every V0.12 entry import (lib.snapshot_roots(): the modules PREREG-2
L2-16 names, the bot modules the V0.12 lib loads, the modules other entries name; the list is printed), following every import
statement at any depth; (2) byte copies of the closure's modules into cache/app_snapshot/; (3) cache/app_snapshot/PROVENANCE.json with
the source commit (fac90a9837f3150b071358ae8dbf613756a8b36f), the roots, the walk rule, every edge, the external imports, the computed
dynamic imports a static walk cannot follow and the module-relative file reads; (4) out/app_snapshot.sha256, the SHA-256 of every file
of the snapshot; (5) the A8 analogue (lib.snapshot_check): hashes match, every lib import of a bot module resolves to the snapshot, the
walk finds no import outside it.

Run:  python3 -I l2_snapshot.py --dev    (development: cache/dev/r3/app_snapshot and cache/dev/r3/app_snapshot.sha256)
      python3 -I l2_snapshot.py          (the single final run: cache/app_snapshot and out/app_snapshot.sha256; refuses to run twice)
No network. Registration: the register (L2-18) and the snapshot's trials module do not exist before this build, so l2_register.py
registers this build right after it (an infrastructure key, with that note) and registers and reruns the A8 analogue (K5).

Fix round of sub-batch R3 (--fix1; the R3 verifier's findings on L2-16). (a) The walk finds modules, not the data files a module reads
from its own folder: livebot.LiveBot.__init__ loads guard_curve.json through load_curve, which returns None on any error, so a LiveBot
built from the snapshot ran without its expectation-floor guard and raised nothing. (b) lib.snapshot_check needed the gitignored source
tree, so K5 could not be verified from a clean checkout. `python3 -I l2_snapshot.py --fix1` (registered first, as an infrastructure
key; it runs once) keeps the first build's hash list as out/app_snapshot_build1.sha256, copies the data files of lib.SNAP_DATA into the
snapshot byte for byte, adds to PROVENANCE.json the data files, the module-folder reads that are not copied with their reasons, the
names of every module of the source tree and an `amendments` entry (the first build's hashes), rewrites out/app_snapshot.sha256, and
runs K5 again as a registered deterministic check (out/app_snapshot_k5_fix1.json; the first K5 record stays). No module file changes.
`--fix1 --dev` does the same on a copy under cache/dev/r3 without registration. A build from scratch (--dev) now copies the data files too."""
import sys; sys.dont_write_bytecode = True
import ast, hashlib, json, os, shutil, time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ.setdefault(_v, '1')
import lib


def file_reads(path):
    """module-relative file paths a module builds from its own __file__ (line, source): data files a byte copy of the module needs.
    The first build's scan, kept because PROVENANCE.json's module_relative_file_reads was written by it; it misses a path built through
    a module-level name (policy's HERE). lib.module_file_reads (fix round of R3) finds those too and tells a module-folder read from a
    bot-home read."""
    src = open(path, encoding='utf-8').read(); out = []
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Call) and any(isinstance(a, ast.Name) and a.id == '__file__' for a in ast.walk(n)) \
                and (getattr(n.func, 'attr', None) in ('join', 'load_curve') or getattr(n.func, 'id', None) in ('open', 'load_curve')):
            out.append([n.lineno, (ast.get_source_segment(src, n) or '')[:160]])
    keep = {}
    for line, s in out:                                  # one entry a line: the outermost call (open(os.path.join(...)) once, not twice)
        if line not in keep or len(s) > len(keep[line]): keep[line] = s
    return [[line, keep[line]] for line in sorted(keep)]


def data_record(src, dest, mods):
    """the data files of lib.SNAP_DATA copied byte for byte from the source tree into dest, and what PROVENANCE.json says about them:
    (data_files, data_reads_not_copied, module_file_reads, source_modules). A module-folder read that is neither copied nor listed in
    lib.SNAP_DATA_NOT_COPIED stops the build."""
    reads = {m: lib.module_file_reads(os.path.join(dest, m + '.py')) for m in mods}; reads = {m: v for m, v in reads.items() if v}
    own = sorted({(m, x[2]) for m, v in reads.items() for x in v if x[1] == 1 and x[2]})
    loose = [x for x in own if x[1] not in lib.SNAP_DATA and x[1] not in lib.SNAP_DATA_NOT_COPIED]
    if loose: raise SystemExit(f'module-folder reads that are neither in lib.SNAP_DATA nor in lib.SNAP_DATA_NOT_COPIED: {loose}')
    data = {}
    for f, why in sorted(lib.SNAP_DATA.items()):
        s = os.path.join(src, f); d = os.path.join(dest, f)
        if not os.path.isfile(s): raise SystemExit(f'data file {f} is not in the source tree')
        shutil.copyfile(s, d); hs, hd = lib.sha256_file(s), lib.sha256_file(d)
        if hs != hd: raise SystemExit(f'copy of {f} differs from its source')
        data[f] = dict(sha256=hd, bytes=os.path.getsize(d), source_sha256=hs, read_by=sorted(m for m, ff in own if ff == f), why=why)
    not_copied = {f: dict(read_by=sorted(m for m, ff in own if ff == f), why=why) for f, why in sorted(lib.SNAP_DATA_NOT_COPIED.items())}
    return data, not_copied, reads, sorted(f[:-3] for f in os.listdir(src) if f.endswith('.py'))


def write_hashes(dest, hash_file, rel_prefix):
    lines = []
    for f in sorted(os.listdir(dest)):
        p = os.path.join(dest, f)
        if os.path.isfile(p): lines.append(f'{lib.sha256_file(p)}  {rel_prefix}/{f}\n')
    os.makedirs(os.path.dirname(hash_file), exist_ok=True)
    with open(hash_file + '.tmp', 'w', encoding='utf-8') as f: f.write(''.join(lines))
    os.replace(hash_file + '.tmp', hash_file)
    return len(lines)


def write_json(path, obj, sha_path=None, rel=None):
    data = (json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False, default=str) + '\n').encode('utf-8')
    with open(path + '.tmp', 'wb') as f: f.write(data)
    os.replace(path + '.tmp', path)
    if sha_path:
        with open(sha_path, 'w', encoding='utf-8') as f: f.write(f'{hashlib.sha256(data).hexdigest()}  {rel}\n')


FIX1_NOTE = ("fix1 (L2 fix round of R3): the note above that 'no V0.12 lib function constructs a LiveBot' is no reason to leave guard_curve.json out: P0-F1 replays the "
             "shipped bot from the snapshot, and load_curve returns None on a missing file, so the guard would be silently off; the file is now in the snapshot "
             "(data_files). policy's engine.py read is listed in data_reads_not_copied with its reason")


def fix1(dev):
    """the fix-round amendment of the final snapshot (see the module text): data files, the source tree's record, K5 again. dev: the
    same steps on a copy of the first build under cache/dev/r3/fix1, without registration (the dry run before the single final run)"""
    src = lib.SNAP_SRC
    if dev:
        d0 = os.path.join(lib.CACHE, 'dev', 'r3', 'fix1'); shutil.rmtree(d0, ignore_errors=True); os.makedirs(d0)
        dest = os.path.join(d0, 'app_snapshot'); shutil.copytree(lib.SNAP, dest, ignore=shutil.ignore_patterns('__pycache__'))
        hf = os.path.join(d0, 'app_snapshot.sha256'); b1 = os.path.join(d0, 'app_snapshot_build1.sha256'); k5p = os.path.join(d0, 'app_snapshot_k5_fix1.json'); k5s = None
        write_hashes(dest, hf, os.path.relpath(dest, HERE).replace(os.sep, '/'))
        lib.SNAP = dest; lib.SNAP_PROV = os.path.join(dest, 'PROVENANCE.json'); lib.SNAP_HASHES = hf      # this process only, before any bot module is imported
    else:
        dest, hf = lib.SNAP, lib.SNAP_HASHES; b1 = os.path.join(lib.OUT, 'app_snapshot_build1.sha256'); k5p = os.path.join(lib.OUT, 'app_snapshot_k5_fix1.json')
        k5s = os.path.join(lib.OUT, 'app_snapshot_k5_fix1.sha256')
        if os.path.exists(b1) or os.path.exists(k5p): raise SystemExit('out/app_snapshot_build1.sha256 or out/app_snapshot_k5_fix1.json exists: the fix already ran (it runs once)')
    P = json.load(open(os.path.join(dest, 'PROVENANCE.json'), encoding='utf-8'))
    if 'amendments' in P or 'data_files' in P: raise SystemExit('PROVENANCE.json is already amended: --fix1 (and its dry run) is for the first build only')
    if lib.read_hash_file(hf) != lib.snapshot_files(dest): raise SystemExit('the snapshot does not match its hash list: not amended')
    first_hash_list = lib.sha256_file(hf); first_prov = lib.sha256_file(os.path.join(dest, 'PROVENANCE.json')); pid = lib.prereg_id('L2.1'); run = None
    if not dev:
        run = lib.begin_run('infrastructure', 'L2-16 fix (R3 fix round): the snapshot gains the data file its livebot module loads (guard_curve.json) and a record of the source tree (not a hypothesis test)',
                            dict(item='L2-16', fix='fix1: data files', first_build_hash_list_sha256=first_hash_list, data_files=sorted(lib.SNAP_DATA), source_commit=lib.SNAP_COMMIT), None,
                            [os.path.join(HERE, 'l2_snapshot.py'), os.path.join(HERE, 'lib.py')], prereg=pid)
    shutil.copyfile(hf, b1)                                  # the first build's hash list, kept byte for byte
    if lib.sha256_file(b1) != first_hash_list: raise SystemExit('the copy of the first hash list differs')
    data, not_copied, reads, source_modules = data_record(src, dest, P['modules'])
    P['data_files'] = data; P['data_reads_not_copied'] = not_copied; P['module_file_reads'] = reads; P['source_modules'] = source_modules
    P['notes'] = list(P['notes']) + [FIX1_NOTE]
    P['amendments'] = [dict(id='fix1', utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), by='research_V0.12/l2_snapshot.py --fix1 (L2 fix round of sub-batch R3)',
                            why=("the R3 verifier's findings: a LiveBot from the snapshot ran without guard_curve.json and raised nothing; lib.snapshot_check could not run "
                                 "without the gitignored source tree"),
                            added=dict(files=sorted(data), provenance_keys=['data_files', 'data_reads_not_copied', 'module_file_reads', 'source_modules', 'amendments']),
                            modules_unchanged=True,
                            first_build=dict(built_utc=P['built_utc'], provenance_sha256=first_prov, hash_list='out/app_snapshot_build1.sha256', hash_list_sha256=first_hash_list,
                                             hash_list_lines=len(lib.read_hash_file(b1))))]
    write_json(os.path.join(dest, 'PROVENANCE.json'), P)
    n = write_hashes(dest, hf, os.path.relpath(dest, HERE).replace(os.sep, '/'))
    new_hash = lib.sha256_file(hf)
    for f, v in data.items(): print(f"[L2-16 fix] data file {f}: {v['bytes']} bytes, sha256 {v['sha256'][:16]}..., read by {v['read_by']}", flush=True)
    for f, v in not_copied.items(): print(f"[L2-16 fix] module-folder read not copied: {f} (read by {v['read_by']}): {v['why'][:110]}...", flush=True)
    print(f"[L2-16 fix] the source tree's {len(source_modules)} module names recorded; {n} hashes in {os.path.relpath(hf, HERE)}; the first build's {len(lib.read_hash_file(b1))} kept in "
          f"{os.path.relpath(b1, HERE)}", flush=True)
    if run is not None: run.done('ran', n=n, note=f"data files {sorted(data)} added as byte copies; the 28 modules unchanged; first build's hash list kept in out/app_snapshot_build1.sha256; {n} hashes now")
    # K5 again, registered before it runs
    rk5 = None
    if not dev:
        rk5 = lib.begin_run('deterministic', 'L2-16 K5 (R3 fix round): the A8 analogue of the snapshot with its data file (hashes, import resolution, the walk, data files; with and without the source tree)',
                            dict(item='L2-16', check='K5', fix='fix1', app_snapshot_sha256=new_hash), None, [os.path.join(HERE, 'l2_snapshot.py'), os.path.join(HERE, 'lib.py')], prereg=pid, kind='test')
    k5 = lib.snapshot_check(import_all=True)
    real_src = lib.SNAP_SRC; lib.SNAP_SRC = os.path.join(lib.CACHE, 'no_such_source_tree')
    try: clean = lib.snapshot_check(import_all=False)
    finally: lib.SNAP_SRC = real_src
    k5.update(app_snapshot_sha256_file_sha256=new_hash, prereg_id=pid, utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), first_build_hash_list_sha256=first_hash_list,
              fix='fix1 (L2 fix round of R3)',
              without_source_tree=dict(ok=clean['ok'], source_tree_present=clean['source_tree_present'], source_copy_ok=clean['source_copy_ok'],
                                       walk_reproduced_from_source=clean['walk_reproduced_from_source'], data_files_ok=clean['data_files_ok'], source_checked_against=clean['source_checked_against']))
    ok = bool(k5['ok'] and clean['ok'] and clean['source_tree_present'] is False)
    write_json(k5p, k5, k5s, 'out/app_snapshot_k5_fix1.json')
    if rk5 is not None:
        rk5.done('passed' if ok else 'failed', n=k5['hash_files'],
                 note=f"{k5['hash_files']} files hash-matched, data files {k5['data_files']} ok {k5['data_files_ok']}, unresolved module-folder reads {len(k5['module_folder_reads_unresolved'])}, "
                      f"closure equal {k5['closure_equal']}; without the source tree ok {clean['ok']}")
    print(f"[L2-16 fix] K5: hashes match {not k5['hash_mismatch']} ({k5['hash_files']} files); byte copies of the source {k5['source_copy_ok']}; data files {k5['data_files']} ok {k5['data_files_ok']}; "
          f"module-folder reads unresolved {k5['module_folder_reads_unresolved']}; {len(k5['imported'])} bot modules imported, outside the snapshot {k5['imported_outside_snapshot']}; "
          f"walk closure equal {k5['closure_equal']}; ok {k5['ok']}", flush=True)
    print(f"[L2-16 fix] K5 without the source tree (a clean checkout): source hashes from PROVENANCE.json {clean['source_copy_ok']}, walk against its recorded edges {clean['walk_reproduced_from_source']}, ok {clean['ok']}", flush=True)
    print(f"[L2-16 fix] {'PASS' if ok else 'FAIL'} K5 on the snapshot with its data file ({'dev copy under cache/dev/r3/fix1; nothing registered' if dev else 'final; wrote out/app_snapshot_k5_fix1.json and its .sha256'})", flush=True)
    return 0 if ok else 1


def resolve_dynamic(src_dir, module, line):
    """candidate names of a computed dynamic import: a name bound by an enclosing `for <name>, ... in <TUPLE>` over a module-level
    constant tuple (as costs.audit's loop over LEGACY)"""
    src = open(os.path.join(src_dir, module + '.py'), encoding='utf-8').read(); tree = ast.parse(src)
    consts = {}
    for n in tree.body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
            try: consts[n.targets[0].id] = ast.literal_eval(n.value)
            except Exception: pass
    for n in ast.walk(tree):
        if isinstance(n, ast.For) and n.lineno <= line <= (n.end_lineno or n.lineno) and isinstance(n.iter, ast.Name) and n.iter.id in consts:
            v = consts[n.iter.id]
            if isinstance(v, (tuple, list)) and all(isinstance(x, (tuple, list)) and x and isinstance(x[0], str) for x in v):
                return n.iter.id, sorted({x[0] for x in v})
    return None, []


def build(dest, hash_file, rel_prefix):
    src = lib.SNAP_SRC
    if not os.path.isfile(os.path.join(src, 'SOURCE.txt')): raise SystemExit('cache/app_src_fac90a9/SOURCE.txt missing: the source tree is not the exported one')
    source_txt = open(os.path.join(src, 'SOURCE.txt'), encoding='utf-8').read()
    if 'fac90a9' not in source_txt: raise SystemExit('SOURCE.txt does not name commit fac90a9')
    roots = lib.snapshot_roots()
    g = lib.import_graph(src, roots)
    if g['missing_roots']: raise SystemExit(f'roots that are not modules of the source tree: {g["missing_roots"]}')
    print(f'[L2-16] source: {os.path.relpath(src, HERE)} (commit {lib.SNAP_COMMIT}); {sum(f.endswith(".py") for f in os.listdir(src))} Python modules in the tree')
    print(f'[L2-16] roots ({len(roots)}): ' + ', '.join(sorted(roots)))
    for m in sorted(roots): print(f'[L2-16]   root {m}: {roots[m]}')
    for m, why in sorted(lib.SNAP_NOT_ROOTS.items()): print(f'[L2-16]   not a root: {m}: {why}')
    print(f'[L2-16] closure ({len(g["modules"])} modules, every import at any depth): ' + ', '.join(g['modules']))
    added = sorted(set(g['modules']) - set(roots))
    print(f'[L2-16] reached through imports only ({len(added)}): ' + ', '.join(added))
    dyn = []
    for m, line, sc, how in g['dynamic']:
        name, cands = resolve_dynamic(src, m, line)
        inside = sorted(set(cands) & set(g['modules']))
        dyn.append(dict(module=m, line=line, scope=sc, source=how, candidates_from=name, candidates=cands, candidates_in_snapshot=inside,
                        verdict=('not followed: a computed name; ' + (f'its candidates (from {m}.{name}) are page-helper modules outside the snapshot; ' if name else '')
                                 + 'app/ is never on sys.path in research, so such an import can only fail, never load a module from outside the snapshot')))
        print(f'[L2-16] computed dynamic import {m}:{line} ({sc}): {how[:90]} -> candidates {cands} (in the snapshot: {inside})')
    os.makedirs(dest, exist_ok=True)
    if any(f.endswith('.py') or f == 'PROVENANCE.json' for f in os.listdir(dest)): raise SystemExit(f'{os.path.relpath(dest, HERE)} already holds a snapshot: not overwritten')
    files = {}; reads = {}
    for m in g['modules']:
        s = os.path.join(src, m + '.py'); d = os.path.join(dest, m + '.py')
        shutil.copyfile(s, d)
        hs, hd = lib.sha256_file(s), lib.sha256_file(d)
        if hs != hd: raise SystemExit(f'copy of {m}.py differs from its source')
        files[m + '.py'] = dict(sha256=hd, bytes=os.path.getsize(d), source_sha256=hs)
        fr = file_reads(d)
        if fr: reads[m] = fr
    for m, fr in reads.items():
        for line, s in fr: print(f'[L2-16] module-relative file read {m}:{line}: {s[:110]}')
    data, not_copied, reads2, source_modules = data_record(src, dest, g['modules'])      # fix round of R3: the data files of lib.SNAP_DATA
    for f, v in data.items(): print(f"[L2-16] data file {f}: {v['bytes']} bytes, read by {v['read_by']}")
    prov = dict(
        source_commit=lib.SNAP_COMMIT,
        source_tree='research_V0.12/cache/app_src_fac90a9: the committed V0.11 stage-1 app tree, exported by the owner\'s session with git archive (SOURCE.txt)',
        source_txt=source_txt, source_txt_sha256=lib.sha256_file(os.path.join(src, 'SOURCE.txt')),
        built_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), builder='research_V0.12/l2_snapshot.py (L2-16)',
        prereg_sha256=lib.check_prereg(),
        walk=('import-graph walk from the roots over the Python modules of the source tree: every import statement at any depth (module '
              'level, inside functions and classes, inside try/except and if blocks) and importlib.import_module / __import__ with a literal '
              'name is an edge when its target is a module of the tree; the closure is copied byte for byte'),
        roots=roots, not_roots=lib.SNAP_NOT_ROOTS, modules=g['modules'], reached_through_imports_only=added, files=files, edges=g['edges'],
        external_imports=g['external'], dynamic_unresolved=dyn, module_relative_file_reads=reads,
        data_files=data, data_reads_not_copied=not_copied, module_file_reads=reads2, source_modules=source_modules,
        notes=['the snapshot is imported only through lib.snap(): the snapshot folder first on sys.path, app/ removed from it, BOT_HOME refused',
               "with BOT_HOME unset, cexapi's config.json lookup, registry._home() and trials.PKG resolve to research_V0.12/cache (the snapshot's "
               'parent), which holds no config.json and no state; research passes paths explicitly (trials.begin_run root=, registry.r3_remark(row, px))',
               "module-relative file reads (livebot's guard_curve.json in LiveBot.__init__, policy's engine.py source) are not imports; no V0.12 "
               'lib function constructs a LiveBot or reads the policy table',
               'numba writes its caches of tf28 and candlex into the snapshot\'s __pycache__ (gitignored); hashes cover the files of the folder itself'])
    pb = (json.dumps(prov, indent=1, sort_keys=True, ensure_ascii=False) + '\n').encode('utf-8')
    with open(os.path.join(dest, 'PROVENANCE.json.tmp'), 'wb') as f: f.write(pb)
    os.replace(os.path.join(dest, 'PROVENANCE.json.tmp'), os.path.join(dest, 'PROVENANCE.json'))
    n = write_hashes(dest, hash_file, rel_prefix)
    print(f'[L2-16] wrote {len(g["modules"])} modules, {len(data)} data file(s) + PROVENANCE.json to {os.path.relpath(dest, HERE)}; {n} hashes to {os.path.relpath(hash_file, HERE)}')
    return prov


def main():
    dev = '--dev' in sys.argv[1:]
    lib.check_prereg(); lib.check_env()
    if '--fix1' in sys.argv[1:]:
        if not dev: lib.check_snapshot(); lib.check_register()
        return fix1(dev)
    if dev:
        dest = os.path.join(lib.CACHE, 'dev', 'r3', 'app_snapshot'); hf = os.path.join(lib.CACHE, 'dev', 'r3', 'app_snapshot.sha256')
        if os.path.isdir(dest): shutil.rmtree(dest)
        if os.path.exists(hf): os.remove(hf)
        lib.SNAP = dest; lib.SNAP_PROV = os.path.join(dest, 'PROVENANCE.json'); lib.SNAP_HASHES = hf     # this process only
    else:
        dest, hf = lib.SNAP, lib.SNAP_HASHES
        if os.path.exists(hf): raise SystemExit('out/app_snapshot.sha256 exists: the snapshot was already built (this step runs once)')
    build(dest, hf, os.path.relpath(dest, HERE).replace(os.sep, '/'))
    r = lib.snapshot_check(import_all=True)
    print(f"[L2-16] A8 analogue (K5): hashes match out/app_snapshot.sha256 {not r['hash_mismatch']} ({r['hash_files']} files; mismatches {r['hash_mismatch']}); "
          f"PROVENANCE.json names commit {r['commit']} {r['commit_ok']}; every module a byte copy of its source {r['source_copy_ok']}")
    print(f"[L2-16] A8 analogue (K5): research snap() literals {r['snap_literals']} all in the snapshot {not r['snap_literals_outside']}; "
          f"{len(r['imported'])} bot modules imported, all from the snapshot {not r['imported_outside_snapshot']}; app/ on sys.path {r['app_on_sys_path']}")
    print(f"[L2-16] A8 analogue (K5): the walk over the snapshot reaches exactly the snapshot {r['closure_equal']}; edges outside it {r['edges_outside']}; "
          f"the walk reproduced from the source tree {r['walk_reproduced_from_source']}; computed dynamic imports listed {len(r['dynamic_unresolved'])}")
    print(f"[L2-16] {'PASS' if r['ok'] else 'FAIL'} A8 analogue ({'dev build, cache/dev' if dev else 'final build'})")
    return 0 if r['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
