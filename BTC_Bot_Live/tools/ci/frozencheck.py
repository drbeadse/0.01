"""V0.11 stage 1, batch MB1B, D2: the frozen-file manifest (recommendations A.2 D2; charter section 4: "V7 frozen, not changed").

frozen/ never changes: the V7 code (reverse_bot_v2..v7.py), cm_btc.csv and rf_daily.csv. The core's V7ns target comes from this code and
must stay bit-identical. Checks (each finding blocks when [frozen] mode = "block" in tools/ci/rules.toml):
  1. every line of frozen/SHA256 matches its file (the logic of engine.frozen_bad(), which already refuses to start on a mismatch);
  2. frozen/SHA256 itself hashes to the value pinned in rules.toml [frozen] manifest_sha256, so a file changed together with its line
     in SHA256 is caught without git;
  3. no file in frozen/ that SHA256 does not list (compiled caches excepted: __pycache__, *.pyc);
  4. with git and a base revision (--base, CI: the push's 'before' or the pull request's base), no frozen file changed, deleted, renamed
     or retyped in the diff. A file the diff only ADDS is not flagged (rules.toml [frozen] diff_additions = "ignore", #63): when the base
     predates the import (the pull request's base on main), every frozen file is an addition, and checks 1-3 already pin each added file
     (its line in SHA256, the pinned hash of SHA256, no unlisted file); "flag" = the stage-1 behaviour (additions flagged too). A base
     that cannot be read, or an empty or all-zero one (a new branch's first push), is reported as a note (diff_unavailable), never passed
     in silence.
Run: python tools/ci/frozencheck.py [--home DIR] [--base REV]. Exit 1 on a blocking finding."""
import argparse, hashlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def manifest_lines(home):
    """[(sha, relative path)] of frozen/SHA256; None when it cannot be read"""
    try: txt = open(os.path.join(home, 'frozen', 'SHA256'), encoding='utf-8').read()
    except OSError: return None
    out = []
    for ln in txt.splitlines():
        if not ln.strip(): continue
        h, f = ln.split(None, 1); out.append((h.strip().lower(), f.strip().lstrip('*')))
    return out


def check(home, pinned=None, base=None, repo=None, additions='ignore'):
    """the findings: dict(rule, where, text, block=True)"""
    F = []; L = manifest_lines(home)

    def add(rule, where, text): F.append(dict(rule=rule, where=where, text=text, block=True))
    if L is None: add('manifest_missing', 'frozen/SHA256', 'the manifest of the frozen files is missing or unreadable'); return F
    for h, f in L:
        p = os.path.join(home, f)
        try: ok = sha256_file(p) == h
        except OSError: ok = False
        if not ok: add('hash_mismatch', f, 'the file does not match its line in frozen/SHA256 (changed or missing)')
    if pinned:
        got = sha256_file(os.path.join(home, 'frozen', 'SHA256'))
        if got != str(pinned).lower(): add('manifest_changed', 'frozen/SHA256', 'the manifest itself changed (its hash is pinned in tools/ci/rules.toml [frozen])')
    listed = {os.path.normpath(f) for _, f in L} | {os.path.normpath('frozen/SHA256')}
    for d, dirs, files in os.walk(os.path.join(home, 'frozen')):
        dirs[:] = [x for x in dirs if x != '__pycache__']
        for f in files:
            if f.endswith(('.pyc', '.pyo')): continue
            rel = os.path.normpath(os.path.relpath(os.path.join(d, f), home))
            if rel not in listed: add('unlisted_file', rel.replace(os.sep, '/'), 'a file in frozen/ that frozen/SHA256 does not list')
    if base:
        r = repo or C.repo_root(home)
        prefix = os.path.relpath(os.path.join(home, 'frozen'), r).replace(os.sep, '/')
        flt = ['--diff-filter=MDRTCUXB'] if additions != 'flag' else []      # #63: an ADDED frozen file is no change to a frozen file
        out = C.git(['diff', '--name-only'] + flt + [str(base), 'HEAD', '--', prefix], r)
        if out is None: F.append(dict(rule='diff_unavailable', where=str(base), text='the diff against the base could not be read (shallow checkout or unknown revision): checks 1-3 still ran', block=False))
        else:
            for x in out.split('\n'):
                if x.strip(): add('frozen_in_diff', x.strip(), 'a frozen file appears in the diff of this change')
    return F


def resolve_base(raw):
    """(base, note): the --base given on the command line. None (not given) = no diff asked; an empty or all-zero value (a new branch's
    first push has an all-zero 'before', an event without one gives '') has no diff to read, and that is REPORTED as a note (MB1B fix
    round: it was turned into 'no base' silently); checks 1-3 run either way, and the pull request's base checks the diff later"""
    if raw is None: return None, None
    r = str(raw).strip()
    if r and set(r) - {'0'}: return r, None
    return None, dict(rule='diff_unavailable', where=r or '(empty)', block=False,
                      text='no base revision for the diff (a new branch\'s first push or an event without one): the frozen diff was not checked; checks 1-3 ran')


def main(argv=None):
    ap = argparse.ArgumentParser(description='D2: the frozen-file manifest')
    ap.add_argument('--home', default=C.PKG); ap.add_argument('--base', default=None); ap.add_argument('--pinned', default=None)
    a = ap.parse_args(argv)
    rules = C.load_rules(); m = C.mode('frozen', rules=rules)
    base, note = resolve_base(a.base)
    F = check(os.path.abspath(a.home), pinned=a.pinned or C.setting('frozen', 'manifest_sha256', rules=rules), base=base,
              additions=str(C.setting('frozen', 'diff_additions', 'ignore', rules=rules)))
    if note: F.append(note)
    return C.report('frozen', F, m)


if __name__ == '__main__': sys.exit(main())
