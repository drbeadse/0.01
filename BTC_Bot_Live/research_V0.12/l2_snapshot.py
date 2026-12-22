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
registers this build right after it (an infrastructure key, with that note) and registers and reruns the A8 analogue (K5)."""
import sys; sys.dont_write_bytecode = True
import ast, hashlib, json, os, shutil, time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ.setdefault(_v, '1')
import lib


def file_reads(path):
    """module-relative file paths a module builds from its own __file__ (line, source): data files a byte copy of the module needs"""
    src = open(path, encoding='utf-8').read(); out = []
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Call) and any(isinstance(a, ast.Name) and a.id == '__file__' for a in ast.walk(n)) \
                and (getattr(n.func, 'attr', None) in ('join', 'load_curve') or getattr(n.func, 'id', None) in ('open', 'load_curve')):
            out.append([n.lineno, (ast.get_source_segment(src, n) or '')[:160]])
    keep = {}
    for line, s in out:                                  # one entry a line: the outermost call (open(os.path.join(...)) once, not twice)
        if line not in keep or len(s) > len(keep[line]): keep[line] = s
    return [[line, keep[line]] for line in sorted(keep)]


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
        notes=['the snapshot is imported only through lib.snap(): the snapshot folder first on sys.path, app/ removed from it, BOT_HOME refused',
               "with BOT_HOME unset, cexapi's config.json lookup, registry._home() and trials.PKG resolve to research_V0.12/cache (the snapshot's "
               'parent), which holds no config.json and no state; research passes paths explicitly (trials.begin_run root=, registry.r3_remark(row, px))',
               "module-relative file reads (livebot's guard_curve.json in LiveBot.__init__, policy's engine.py source) are not imports; no V0.12 "
               'lib function constructs a LiveBot or reads the policy table',
               'numba writes its caches of tf28 and candlex into the snapshot\'s __pycache__ (gitignored); hashes cover the files of the folder itself'])
    pb = (json.dumps(prov, indent=1, sort_keys=True, ensure_ascii=False) + '\n').encode('utf-8')
    with open(os.path.join(dest, 'PROVENANCE.json.tmp'), 'wb') as f: f.write(pb)
    os.replace(os.path.join(dest, 'PROVENANCE.json.tmp'), os.path.join(dest, 'PROVENANCE.json'))
    lines = []
    for f in sorted(os.listdir(dest)):
        p = os.path.join(dest, f)
        if os.path.isfile(p): lines.append(f'{lib.sha256_file(p)}  {rel_prefix}/{f}\n')
    os.makedirs(os.path.dirname(hash_file), exist_ok=True)
    with open(hash_file + '.tmp', 'w', encoding='utf-8') as f: f.write(''.join(lines))
    os.replace(hash_file + '.tmp', hash_file)
    print(f'[L2-16] wrote {len(g["modules"])} modules + PROVENANCE.json to {os.path.relpath(dest, HERE)}; {len(lines)} hashes to {os.path.relpath(hash_file, HERE)}')
    return prov


def main():
    dev = '--dev' in sys.argv[1:]
    lib.check_prereg(); lib.check_env()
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
