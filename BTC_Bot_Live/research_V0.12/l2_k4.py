"""research_V0.12 batch L2, acceptance check K4 (PREREG-2 section 3, header item (2); L2-17): the record K4 needs, written once.

K4 has three parts: (1) out/prereg.sha256 matches PREREG.md (checked here from the files, no git); (2) no git call by any research
script (checked here: a syntax-tree scan of every Python file of research_V0.12 outside cache/ for a call that starts a process:
subprocess.*, os.system, os.popen, os.exec*, os.spawn*, os.posix_spawn*, pty.spawn; and lib.begin_run passes committed=
lib.prereg_committed, tested in tests_l2/test_r3.py L2-17); (3) tools/ci/prereg_order.py, which runs git, is run by the owner's session,
never by a research script: its pass line, given to L2 by the owner's session, is recorded here verbatim.

Run once:  python3 -I l2_k4.py   (writes out/l2_k4.json and out/l2_k4.sha256; refuses to run again). No git, no network."""
import sys; sys.dont_write_bytecode = True
import ast, glob, hashlib, json, os, time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib

OWNER_LINE = ('python3 tools/ci/prereg_order.py -> "[prereg] mode report: 0 blocking, 1 report-only finding(s) / note no_prereg: '
              'BTC_Bot_Live/research_V0.04 ... / [prereg] passed", rc=0: no finding for research_V0.12')
OWNER_CONTEXT = ('run by the owner\'s session on 2026-12-22 after commit fac90a9 (and before it after the pin commit); PREREG.md committed alone '
                 'in 4d6931c, out/prereg.sha256 committed in 6def92e; given to L2 in the batch-L2 task text')
SPAWN = {('subprocess', n) for n in ('run', 'Popen', 'call', 'check_call', 'check_output', 'getoutput', 'getstatusoutput')} | \
        {('os', n) for n in ('system', 'popen', 'execv', 'execve', 'execvp', 'execvpe', 'execl', 'execle', 'execlp', 'execlpe', 'spawnv',
                             'spawnve', 'spawnvp', 'spawnvpe', 'spawnl', 'spawnle', 'spawnlp', 'spawnlpe', 'posix_spawn', 'posix_spawnp', 'fork', 'forkpty')} | \
        {('pty', 'spawn'), ('asyncio', 'create_subprocess_exec'), ('asyncio', 'create_subprocess_shell')}


def research_python_files():
    """every Python file of research_V0.12 except the caches (the app snapshot and its source are bot code, not research scripts)"""
    out = []
    for p in sorted(glob.glob(os.path.join(HERE, '**', '*.py'), recursive=True)):
        rel = os.path.relpath(p, HERE)
        if rel.split(os.sep)[0] == 'cache': continue
        out.append(p)
    return out


def spawn_calls(paths):
    """[(file, line, call)] of every call that starts a process, by module attribute (subprocess.run, os.system, ...) or by a name
    imported from those modules (from subprocess import run)"""
    hits = []
    for p in paths:
        tree = ast.parse(open(p, encoding='utf-8').read(), filename=p); alias = {}
        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom) and n.module in ('subprocess', 'os', 'pty', 'asyncio'):
                for a in n.names:
                    if (n.module, a.name) in SPAWN: alias[a.asname or a.name] = (n.module, a.name)
            if isinstance(n, ast.Import):
                for a in n.names:
                    if a.name in ('subprocess', 'os', 'pty', 'asyncio') and a.asname: alias[a.asname] = (a.name, None)
        for n in ast.walk(tree):
            if not isinstance(n, ast.Call): continue
            f = n.func
            if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name):
                mod = alias.get(f.value.id, (f.value.id, None))[0]
                if (mod, f.attr) in SPAWN: hits.append((os.path.relpath(p, HERE), n.lineno, f'{f.value.id}.{f.attr}'))
            elif isinstance(f, ast.Name) and f.id in alias and alias[f.id][1]: hits.append((os.path.relpath(p, HERE), n.lineno, f.id))
    return hits


def main():
    p = os.path.join(lib.OUT, 'l2_k4.json')
    if os.path.exists(p): raise SystemExit('out/l2_k4.json exists: the K4 record was already written (it is written once)')
    want = open(os.path.join(lib.OUT, 'prereg.sha256'), encoding='utf-8').read().split()[0]
    have = lib.sha256_file(lib.PREREG_FILE)
    files = research_python_files(); hits = spawn_calls(files)
    rec = dict(check='K4', prereg_sha256_file=want, prereg_sha256=have, prereg_matches=want == have, prereg_committed_check=lib.prereg_committed(lib.PREREG_FILE),
               research_python_files=len(files), process_starting_calls=hits, no_git_call_by_research_scripts=not hits,
               begin_run_committed='lib.begin_run passes committed=lib.prereg_committed (the pinned-hash check; tests_l2/test_r3.py L2-17 patches subprocess to raise)',
               owner_prereg_order_line=OWNER_LINE, owner_prereg_order_context=OWNER_CONTEXT, owner_prereg_order_passed=True,
               utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
    rec['ok'] = bool(rec['prereg_matches'] and rec['prereg_committed_check'] and rec['no_git_call_by_research_scripts'] and rec['owner_prereg_order_passed'])
    data = (json.dumps(rec, indent=1, sort_keys=True, ensure_ascii=False) + '\n').encode('utf-8')
    with open(p + '.tmp', 'wb') as f: f.write(data)
    os.replace(p + '.tmp', p)
    with open(os.path.join(lib.OUT, 'l2_k4.sha256'), 'w', encoding='utf-8') as f: f.write(f'{hashlib.sha256(data).hexdigest()}  out/l2_k4.json\n')
    print(f"[K4] out/prereg.sha256 {want[:16]}... matches PREREG.md: {rec['prereg_matches']} (lib.prereg_committed: {rec['prereg_committed_check']})")
    print(f"[K4] no git call by any research script: {rec['no_git_call_by_research_scripts']} ({len(files)} Python files scanned; process-starting calls {hits})")
    print(f'[K4] the owner\'s session\'s line, recorded verbatim: {OWNER_LINE}')
    print(f"[K4] {'PASS' if rec['ok'] else 'FAIL'} K4; wrote out/l2_k4.json and out/l2_k4.sha256")
    return 0 if rec['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
