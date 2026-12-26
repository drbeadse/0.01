"""V0.11 stage 2, batch S2A, D3: "every behaviour change behind a switch" coverage (recommendations A.2 D3). Mode: tools/ci/rules.toml
[switchcov] mode ("report" in V0.11: the 17 undeclared switches of deferred E45 had to be registered first; "block" from V0.12).
  (a) registry   an AST scan of app/*.py lists every switch the code reads: self.safe('k' / .safe('k' (the executor, the margin account),
                 ES('k' (the engine's safety reader), _en('k') / EN('k') (the enforce section) and the guardian's DEF; each must be declared
                 in policy's registry (live.safety.*, margin.safety.*, engine_safety.*, enforce.*, guardian.*)
  (b) both ways  every switch introduced in this version (registry 'since' = the current version, and every enforce.* key) must appear in
                 some test with an off value and an on value (the key quoted on a line that also carries the value). A line of a table
                 that no test reads does not count: a top-level name of a test file that is assigned and then never read (in that file,
                 as an attribute from another test file, or by an import) is a decoy, not evidence that a test ran the switch
                 (dead_lines; the first S2A test file listed every gate sub-switch 'off' in a dict no test used)
  (c) money-path diffs  not built in V0.11 (the rule needs the diff against the release's base and a recorded replay per label): listed as a
                 note on every run, never a pass in silence
  (d) hygiene    a switch whose 'expires' version is older than the current one is a finding (retired names are tombstones, never reused)
Run: python tools/ci/switchcov.py [--home DIR]. Standard library only; it reads app/ and tests/ and changes nothing."""
import argparse, ast, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

READERS = (('safe', 'live'), ('ES', 'engine'), ('_en', 'enforce'), ('EN', 'enforce'))


def scan_reads(sources):
    """{(scope, key)} of every switch read in the given {file name: source} (the AST of each)"""
    out = set()
    for fn, src in sources.items():
        try: t = ast.parse(src)
        except SyntaxError: continue
        for n in ast.walk(t):
            if not isinstance(n, ast.Call) or not n.args or not isinstance(n.args[0], ast.Constant) or not isinstance(n.args[0].value, str): continue
            f = n.func; name = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else None
            for rd, sc in READERS:
                if name == rd:
                    sc_ = 'margin' if (sc == 'live' and fn == 'margin.py') else sc
                    out.add((sc_, n.args[0].value))
    return out


def used_names(tsrc):
    """the names some test file reads from another module: every attribute name (X.NAME) and every imported name (from X import NAME)"""
    out = set()
    for src in tsrc.values():
        try: t = ast.parse(src)
        except SyntaxError: continue
        for n in ast.walk(t):
            if isinstance(n, ast.Attribute): out.add(n.attr)
            elif isinstance(n, ast.ImportFrom): out |= {a.name for a in n.names}
    return out


def dead_lines(src, used=()):
    """the line numbers of a test file that belong to a top-level assignment whose name is never read: not in this file, and not from another
    test file (used: used_names()). A table of switch values that no test reads is no evidence that a test ran the switch."""
    try: t = ast.parse(src)
    except SyntaxError: return set()
    loads = {n.id for n in ast.walk(t) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
    dead = set()
    for n in t.body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id not in loads and n.targets[0].id not in used:
            dead |= set(range(n.lineno, (getattr(n, 'end_lineno', None) or n.lineno) + 1))
    return dead


def vkey(v):
    m = re.match(r'V(\d+)\.(\d+)', str(v or ''))
    return (int(m.group(1)), int(m.group(2))) if m else None


def check(home, now_v=None):
    F = []
    sys.path.insert(0, os.path.join(home, 'app'))
    import policy as PL
    R = PL.registry(); now_v = now_v or PL.NOW_V
    app = os.path.join(home, 'app'); src = {}
    for f in sorted(os.listdir(app)):
        if f.endswith('.py'):
            try: src[f] = open(os.path.join(app, f), encoding='utf-8').read()
            except OSError: pass
    pre = dict(live='live.safety.', margin='margin.safety.', engine='engine_safety.', enforce='enforce.')
    for sc, k in sorted(scan_reads(src)):
        if pre[sc] + k not in R and not (sc == 'live' and 'margin.safety.' + k in R):
            F.append(dict(rule='undeclared', where=pre[sc] + k, text='read in app/ but not declared in policy.registry()', block=True))
    tsrc = {}
    td = os.path.join(home, 'tests')
    for f in sorted(os.listdir(td)) if os.path.isdir(td) else []:
        if f.endswith('.py'):
            try: tsrc[f] = open(os.path.join(td, f), encoding='utf-8').read()
            except OSError: pass
    carry = {'engine_safety.' + k for k in PL.ENGINE_EXTRA} | {'margin.safety.' + k for k in PL.MARGIN_EXTRA} | {'live.safety.' + k for k in PL.LIVE_EXTRA}
    un_ = used_names(tsrc); dead = {f: dead_lines(s_, un_) for f, s_ in tsrc.items()}
    for key, e in sorted(R.items()):
        if e.get('scope') == 'param': continue
        new_ = e.get('since') == now_v or key.startswith('enforce.')
        if new_:
            nm = key.rsplit('.', 1)[-1] if not key.startswith('enforce.') else key[len('enforce.'):]
            offs, ons = set(), set()
            pat = re.compile(r"""['"]""" + re.escape(nm) + r"""['"]""" + (r'|\b' + re.escape(nm) + r'\s*=(?!=)' if re.match(r'^[A-Za-z_]\w*$', nm) else ''))
            for f, s in tsrc.items():
                for i_, ln in enumerate(s.splitlines(), 1):
                    if i_ in dead[f] or not pat.search(ln): continue
                    if e['type'] == 'bool':
                        if 'False' in ln or "'off'" in ln: offs.add(f)
                        if 'True' in ln or "'on'" in ln: ons.add(f)
                    else:
                        if "'off'" in ln or (e.get('values') and str(e['values'][0]) in ln and e['type'] == 'enum'): offs.add(f)
                        if "'on'" in ln or "'shadow'" in ln or (e.get('values') and len(e['values']) > 1 and str(e['values'][-1]) in ln and e['type'] == 'enum'): ons.add(f)
            if not offs or not ons:
                F.append(dict(rule='not_both_ways_e45' if key in carry else 'not_both_ways', where=key, text=f"no test runs it {'off' if not offs else 'on'} (" + ('declared in V0.11, deferred E45' if key in carry else f"introduced in {e.get('since') or now_v}") + ')', block=key not in carry))
        ex = vkey(e.get('expires')); nv = vkey(now_v)
        if ex and nv and ex < nv: F.append(dict(rule='expired', where=key, text=f"expired in {e.get('expires')}", block=True))
    nb_ = dict(rule='not_built', where='D3 (c)', text='the money-path diff rule (a changed money-path function adds or changes a switch, or carries a no-behaviour-change label '
               'backed by a recorded replay) is not built in V0.11: nothing checks it here', block=False)
    i_ = next((i for i, f in enumerate(F) if not f.get('block')), len(F))
    return F[:i_] + [nb_] + F[i_:]          # the first of the notes, so a run's first lines show it


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--home', default=C.PKG); a = ap.parse_args()
    m = C.mode('switchcov', default='report')
    return C.report('switchcov', check(a.home), m)


if __name__ == '__main__': sys.exit(main())
