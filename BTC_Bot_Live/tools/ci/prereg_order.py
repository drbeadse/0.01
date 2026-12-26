"""V0.11 stage 1, batch MB1B, X2 (the CI part): the PREREG commit precedes the first commit of every result file (recommendations A.4 X2).

For each research folder (research_*/ with a PREREG*.md), the commit that first added its PREREG must be a strict ancestor of the commit
that first added each of its result files (everything under out/, and RESULTS*.md). A result committed with or before its PREREG, or a
result in a folder whose PREREG is not committed at all, is a finding. The runtime half of X2 is app/trials.py (begin_run refuses a counted
study without a committed PREREG id, and counts every run).
Folders: rules.toml [prereg] folders (block mode: V0.11 on) and the older research_* folders, made before this rule ([prereg] legacy,
report). Needs the history (CI: actions/checkout with fetch-depth 0); a shallow or missing history is a blocking finding in block mode
(the order cannot be shown). Read-only git (log, merge-base --is-ancestor, rev-parse).
Run: python tools/ci/prereg_order.py [--root DIR]"""
import argparse, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C


def first_adds(repo, folder):
    """{path: the commit that first added it} for every file ever added under folder (read from one git log, newest first)"""
    out = C.git(['log', '--diff-filter=A', '--format=@%H', '--name-only', '--', folder], repo, timeout=300)
    if out is None: return None
    first = {}; cur = None
    for ln in out.splitlines():
        if ln.startswith('@'): cur = ln[1:].strip(); continue
        if ln.strip() and cur: first[ln.strip()] = cur          # older commits come later: the last one seen is the first add
    return first


def is_result(rel_in_folder):
    p = rel_in_folder.replace('\\', '/')
    return p.startswith('out/') or re.match(r'^RESULTS[^/]*\.md$', p) is not None


def check_folder(repo, folder, block):
    """the findings of one research folder (folder: relative to repo)"""
    F = []
    tracked = C.git(['ls-files', '--', folder], repo)
    if tracked is None: return [dict(rule='history_unavailable', where=folder, text='git is not available here', block=block)]
    files = [x for x in tracked.splitlines() if x.strip()]
    if not files: return F
    pre = [f for f in files if re.match(r'^PREREG[^/]*\.md$', f[len(folder) + 1:])]
    res = [f for f in files if is_result(f[len(folder) + 1:])]
    if not res: return F
    if not pre:
        local = [x for x in os.listdir(os.path.join(repo, folder)) if re.match(r'^PREREG[^/]*\.md$', x)] if os.path.isdir(os.path.join(repo, folder)) else []
        F.append(dict(rule='prereg_not_committed' if local else 'no_prereg', where=folder, text=f'{len(res)} result files are committed and no PREREG of the folder is', block=block)); return F
    adds = first_adds(repo, folder)
    if adds is None: return [dict(rule='history_unavailable', where=folder, text='the history could not be read', block=block)]
    pc = [adds.get(p) for p in pre if adds.get(p)]
    if not pc: return [dict(rule='history_unavailable', where=folder, text='the commit that added the PREREG is not in the history (shallow checkout?)', block=block)]
    anc = {}

    def before(a, b):                      # a strictly precedes b
        if a == b: return False
        if (a, b) not in anc: anc[(a, b)] = C.git(['merge-base', '--is-ancestor', a, b], repo) is not None
        return anc[(a, b)]
    for r in res:
        rc = adds.get(r)
        if rc is None: F.append(dict(rule='history_unavailable', where=r, text='the commit that added this result is not in the history', block=block)); continue
        if not any(before(p, rc) for p in pc):
            F.append(dict(rule='result_before_prereg', where=r, text=f'first committed in {rc[:10]}, not after the PREREG commit ({", ".join(x[:10] for x in pc)})', block=block))
    return F


def main(argv=None):
    ap = argparse.ArgumentParser(description='X2: PREREG before results'); ap.add_argument('--root', default=None)
    a = ap.parse_args(argv)
    rules = C.load_rules(); m = C.mode('prereg', rules=rules); lm = C.mode('prereg', 'legacy', default='report', rules=rules)
    repo = os.path.abspath(a.root) if a.root else C.repo_root()
    pkg = os.path.relpath(C.PKG, repo).replace(os.sep, '/') if os.path.abspath(C.PKG).startswith(repo) else ''
    base = os.path.join(repo, pkg) if pkg and pkg != '.' else repo
    want = [x.strip() for x in str(C.setting('prereg', 'folders', 'research_V0.11', rules=rules)).split(',') if x.strip()]
    shallow = C.git(['rev-parse', '--is-shallow-repository'], repo)
    F = []
    if shallow is None or shallow.strip() == 'true':
        F.append(dict(rule='history_unavailable', where=repo, text='no git history here (or a shallow checkout: CI needs fetch-depth 0)', block=(m == 'block')))
    else:
        for d in sorted(os.listdir(base)):
            if not d.startswith('research_') or not os.path.isdir(os.path.join(base, d)): continue
            rel = (pkg + '/' + d) if pkg and pkg != '.' else d
            new = d in want or d > 'research_V0.11'            # every research folder made after V0.11 is checked in block mode too
            F += check_folder(repo, rel, block=(m == 'block') if new else (lm == 'block'))
    return C.report('prereg', F, 'block' if any(f['block'] for f in F) else 'report')


if __name__ == '__main__': sys.exit(main())
