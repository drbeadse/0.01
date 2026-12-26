"""V0.11 stage 1, task 63: the D2 frozen-file bot (tools/ci/frozencheck.py) flagged every frozen file as 'in the diff' when the base predates
the import of the bot folder (the pull request's base on main: frozen/ is ADDED by the import commit), so CI failed on every push of the
branch although no frozen file changed. Check 4 now reads only changed, deleted, renamed or retyped paths (git diff --diff-filter without A);
an added frozen file is pinned by checks 1-3 (its SHA256 line, the pinned hash of SHA256, no unlisted file). rules.toml [frozen]
diff_additions = "ignore" (default); "flag" = the stage-1 behaviour.
A throwaway git repository in the run's temporary folder: no network, no keys, no real orders."""
import os, sys, shutil, tempfile, subprocess, traceback, hashlib
here = os.path.dirname(os.path.abspath(__file__)); PKGD = os.path.abspath(os.path.join(here, '..')); CI = os.path.join(PKGD, 'tools', 'ci')
sys.path.insert(0, here); sys.path.insert(0, CI)
os.environ['BOT_NO_CONTINUE'] = '1'
import eng993 as EG
from eng993 import check
try:
    import common as C, frozencheck as FZ
except ImportError: C = FZ = None
PY = sys.executable
TMP = []
HAVE_GIT = shutil.which('git') is not None


def sect(name, fn):
    try: fn()
    except BaseException as e:
        if isinstance(e, SystemExit): raise
        check(name + ' (ran without an error)', False, traceback.format_exc()[-1500:])


def G(repo, *args):
    env = dict(os.environ, GIT_AUTHOR_NAME='t', GIT_COMMITTER_NAME='t', GIT_AUTHOR_EMAIL='nobody', GIT_COMMITTER_EMAIL='nobody')
    r = subprocess.run(['git', '-c', 'commit.gpgsign=false', '-c', 'init.defaultBranch=main'] + list(args), cwd=repo, capture_output=True, text=True, env=env, timeout=60)
    if r.returncode != 0: raise RuntimeError(f'git {args}: {r.stderr[-400:]}')
    return r.stdout.strip()


def W(root, rel, text):
    p = os.path.join(root, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f: f.write(text)


def manifest(home):
    L = []
    for f in sorted(os.listdir(os.path.join(home, 'frozen'))):
        if f == 'SHA256': continue
        L.append(f"{hashlib.sha256(open(os.path.join(home, 'frozen', f), 'rb').read()).hexdigest()}  frozen/{f}")
    W(home, 'frozen/SHA256', '\n'.join(L) + '\n')
    return FZ.sha256_file(os.path.join(home, 'frozen', 'SHA256'))


def rules_of(F): return sorted(f['rule'] for f in F if f.get('block'))


def repo():
    """repo/ with commit c0 (no bot folder), c1 (the import: Bot/frozen/{a.txt,b.txt,SHA256} added), c2 (a.txt changed with its line and the
    manifest re-pinned: the case only check 4 can catch), c3 (b.txt deleted), c4 (SHA256 renamed out of frozen/)"""
    r = tempfile.mkdtemp(prefix='frzdiff_'); TMP.append(r); G(r, 'init', '-q')
    W(r, 'README', 'x\n'); G(r, 'add', '-A'); G(r, 'commit', '-qm', 'c0'); c0 = G(r, 'rev-parse', 'HEAD')
    h = os.path.join(r, 'Bot'); W(h, 'frozen/a.txt', 'a\n'); W(h, 'frozen/b.txt', 'b\n'); p1 = manifest(h)
    G(r, 'add', '-A'); G(r, 'commit', '-qm', 'c1'); c1 = G(r, 'rev-parse', 'HEAD')
    W(h, 'frozen/a.txt', 'a changed\n'); p2 = manifest(h); G(r, 'add', '-A'); G(r, 'commit', '-qm', 'c2'); c2 = G(r, 'rev-parse', 'HEAD')
    return r, h, dict(c0=c0, c1=c1, c2=c2, p1=p1, p2=p2)


def t63():
    if FZ is None: check('F63. the frozen-manifest bot exists (tools/ci/frozencheck.py)', False); return
    if not HAVE_GIT: check('F63. git is not installed here: the diff checks are skipped (checks 1-3 are covered by test_v011_mb1b.py)', True); return
    r, h, c = repo()
    G(r, 'checkout', '-q', c['c1'])
    F_ign = FZ.check(h, pinned=c['p1'], base=c['c0'], repo=r)
    F_flag = FZ.check(h, pinned=c['p1'], base=c['c0'], repo=r, additions='flag')
    check('F63a. the base predates the import (every frozen file ADDED, like the pull request\'s base on main): no finding by default; '
          '"flag" gives the stage-1 behaviour (each added file flagged)', F_ign == [] and rules_of(F_flag) == ['frozen_in_diff'] * 3, (F_ign, F_flag))
    G(r, 'checkout', '-q', c['c2'])
    F_mod = FZ.check(h, pinned=c['p2'], base=c['c1'], repo=r)
    check('F63b. a frozen file changed together with its SHA256 line and a re-pinned manifest (checks 1-3 all pass) is still caught by the diff',
          sorted(f['where'] for f in F_mod if f.get('block')) == ['Bot/frozen/SHA256', 'Bot/frozen/a.txt'] and set(rules_of(F_mod)) == {'frozen_in_diff'}, F_mod)
    os.remove(os.path.join(h, 'frozen', 'b.txt')); p3 = manifest(h); G(r, 'add', '-A'); G(r, 'commit', '-qm', 'c3'); c3 = G(r, 'rev-parse', 'HEAD')
    F_del = FZ.check(h, pinned=p3, base=c['c2'], repo=r)
    check('F63c. a deleted frozen file (its line removed and the manifest re-pinned) is caught by the diff',
          'Bot/frozen/b.txt' in [f['where'] for f in F_del if f['rule'] == 'frozen_in_diff'], F_del)
    os.makedirs(os.path.join(h, 'old'), exist_ok=True); shutil.move(os.path.join(h, 'frozen', 'a.txt'), os.path.join(h, 'old', 'a.txt'))
    G(r, 'add', '-A'); G(r, 'commit', '-qm', 'c4')
    F_ren = FZ.check(h, pinned=p3, base=c3, repo=r)
    check('F63d. a frozen file renamed out of frozen/ is caught (by the diff and by its SHA256 line)',
          'Bot/frozen/a.txt' in [f['where'] for f in F_ren if f['rule'] == 'frozen_in_diff'] and 'hash_mismatch' in rules_of(F_ren), F_ren)
    W(h, 'frozen/new.txt', 'n\n'); G(r, 'add', '-A'); G(r, 'commit', '-qm', 'c5')
    F_add = FZ.check(h, pinned=p3, base=c3, repo=r)
    check('F63e. a NEW file added to frozen/ without the manifest is still blocked (check 3: unlisted_file), even though the diff ignores additions',
          'unlisted_file' in rules_of(F_add) and 'Bot/frozen/new.txt' not in [f['where'] for f in F_add if f['rule'] == 'frozen_in_diff'], F_add)


def real():
    if FZ is None or not HAVE_GIT: check('F63f. (skipped: no git here)', True); return
    root = C.repo_root(PKGD)
    if not root: check('F63f. (skipped: the package is not in a git work tree, as on the owner\'s computer)', True); return
    check('F63f. rules.toml [frozen] diff_additions is "ignore" (the default this fix ships with)', C.setting('frozen', 'diff_additions') == 'ignore', C.setting('frozen', 'diff_additions'))
    first = C.git(['log', '--max-parents=0', '--format=%H', 'HEAD'], root)
    pre = os.path.relpath(os.path.join(PKGD, 'frozen'), root).replace(os.sep, '/')
    t0 = subprocess.run(['git', 'ls-tree', '-r', '--name-only', first.split()[-1], '--', pre], cwd=root, capture_output=True, text=True, timeout=60) if first else None
    tree0 = t0.stdout if t0 is not None and t0.returncode == 0 else None
    if not first or tree0 is None or tree0.strip():
        check('F63g. (skipped: the root commit already holds frozen/, or the history is shallow)', True); return
    rc = subprocess.run([PY, os.path.join(CI, 'frozencheck.py'), '--base', first.split()[-1]], capture_output=True, text=True, cwd=PKGD, timeout=120)
    check('F63g. the bot as CI runs it, with the repository\'s first commit (before the import) as the base, passes on this tree', rc.returncode == 0, rc.stdout[-600:])


def wiring():
    src = open(os.path.join(CI, 'frozencheck.py'), encoding='utf-8').read()
    check('F63h. check 4 filters the diff without A (added) unless diff_additions = "flag", and main() passes the rules.toml setting',
          "'--diff-filter=MDRTCUXB'" in src and "C.setting('frozen', 'diff_additions'" in src)
    mu = open(os.path.join(here, 'mutate.py'), encoding='utf-8').read()
    check('F63i. tests/mutate.py has an entry that drops the filter, run against this file', 'test_v011_frozendiff.py' in mu)


sect('F63', t63)
sect('real', real)
sect('wiring', wiring)
for d in TMP: shutil.rmtree(d, ignore_errors=True)
EG.done()
