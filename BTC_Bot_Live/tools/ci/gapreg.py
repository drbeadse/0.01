"""V0.11 stage 2, batch S2A, D4: gate and fault-registry completeness, the "gap registry" (recommendations A.2 D4). Mode: tools/ci/rules.toml
[gapreg] codes / faults / docs.
  (a) codes   every gate, skip or pause code the executor and the gate can write (self._block('code', code='code', the pause and halt kinds,
              the gate's G_* codes and their '_would' shadow records) is registered in gapaudit.GATES with its layer and text: the gap
              ledger cannot price an unregistered code
  (b) faults  every fault class of the gate's fault registry (pretrade.FAULTS) has a check of the gate; the ones whose check is n/a in this
              build (its provider is not built yet) are listed as uncovered (a note, never a pass in silence). Of the audits' catalogue
              (E01-E47, the engine's F1-F48, the learning F*, S0-01..S0-27) only the stage-0 items are mapped in V0.11: each of S0-01..S0-27
              must be named by a check of tests/test_v011_stage0.py (catalogue_no_test when one is not); the E and F items have no
              machine-readable map to regression test ids yet, which every run lists as a note (catalogue_unmapped; report in V0.11)
  (c) research registry  the extension of registry.check to missing entries is not built in V0.11: listed as a note on every run
  (d) docs    every switch declared in this version (registry 'since' = the current version, and every enforce.* key) has its _doc text in
              config.example.json (its section's _doc or _doc_V0.11); the switches stage 1 only declared (deferred E45: read for versions, never
              declared, listed in policy's LIVE_EXTRA / ENGINE_EXTRA / MARGIN_EXTRA) are listed as notes until they get their text
Run: python tools/ci/gapreg.py [--home DIR]. Standard library only (it imports the bot's gapaudit, pretrade and policy); changes nothing."""
import argparse, ast, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C


def emitted(lb_src, scan_events=True):
    """the codes the executor's source can write: _block('code', code='code' (events), the pause and halt kinds"""
    lit = set(re.findall(r"self\._block\('([A-Za-z0-9_]+)'", lb_src))
    if scan_events: lit |= set(re.findall(r"(?<![a-z_])code='([A-Za-z0-9_]+)'", lb_src))
    lit = {c for c in lit if not c.endswith('_')}
    dyn = {'pause_' + k for k in re.findall(r"st\['pauses'\]\['(\w+)'\] = ", lb_src)}
    return lit | dyn


S0_ITEMS = tuple(f'S0-{i:02d}' for i in range(1, 28))          # the stage-0 items of the audits' catalogue (recommendations A.5)


def check_names(src):
    """the text of every check's name in a test file: the string constants inside the first argument of each check(...) call"""
    out = []
    try: t = ast.parse(src)
    except SyntaxError: return out
    for n in ast.walk(t):
        if isinstance(n, ast.Call) and getattr(n.func, 'id', getattr(n.func, 'attr', None)) == 'check' and n.args:
            out.append(' '.join(str(c.value) for c in ast.walk(n.args[0]) if isinstance(c, ast.Constant) and isinstance(c.value, str)))
    return out


def catalogue(home, s0_src=None):
    """D4 (b), the part that is mapped: every stage-0 item is named by at least one check of tests/test_v011_stage0.py"""
    F = []
    if s0_src is None:
        try: s0_src = open(os.path.join(home, 'tests', 'test_v011_stage0.py'), encoding='utf-8').read()
        except OSError: s0_src = ''
    names = check_names(s0_src)
    for it in S0_ITEMS:
        if not any(re.search(re.escape(it) + r'(?!\d)', nm) for nm in names):
            F.append(dict(rule='catalogue_no_test', where=it, text='no check of tests/test_v011_stage0.py names this stage-0 item (a closed fault keeps its regression test)', block=C.mode('gapreg', 'faults', 'report') == 'block'))
    F.append(dict(rule='catalogue_unmapped', where='E01-E47, F1-F48, learning F*', text="the audits' E and F items have no machine-readable map to regression test ids in this build "
                  '(D4 (b) is report in V0.11): only S0-01..S0-27 are checked', block=False))
    F.append(dict(rule='not_built', where='D4 (c)', text='the research registry is not checked for missing entries (rules, sleeves and families referenced in code) in V0.11', block=False))
    return F


def check(home, lb_src=None, scan_events=True, s0_src=None, enforce=None):
    """enforce: an enforce section to judge the fault registry under (the self-test asks "and with this provider off?"); None = the build's declared defaults"""
    F = []
    app = os.path.join(home, 'app'); sys.path.insert(0, app)
    import gapaudit as GA, pretrade as PT, policy as PL, livebot as LB
    lb = lb_src if lb_src is not None else open(os.path.join(app, 'livebot.py'), encoding='utf-8').read()
    codes = emitted(lb, scan_events) | {'halt_' + k for k in LB.HALT_BLOCK + LB.HALT_ENTRY} | set(PT.HE) | {c + '_would' for c in PT.HE}
    codes -= set(getattr(LB, 'HV_CODES', ()))
    for c in sorted(codes - set(GA.GATES)):
        F.append(dict(rule='code_unregistered', where=c, text='the code can be written but gapaudit.GATES does not register it (the ledger cannot price it)', block=C.mode('gapreg', 'codes', 'block') == 'block'))
    na = PT.na_checks({k: PL.mode(enforce or {}, k) for k in PL.ENFORCE}, set(PL.ENFORCE))          # the build's declared defaults (or the section given)
    for f, (ck, code) in sorted(PT.FAULTS.items()):
        if ck not in PT.CHECKS or code not in PT.HE: F.append(dict(rule='fault_no_check', where=f, text=f'{ck} / {code} is not a check or code of the gate', block=True))
        else:
            # a part of a check with a provider of its own (the headroom of check 9) can be n/a while its check is not
            pt_ = next((c_ for c_, k_ in PT.PROVIDER.items() if k_ == PT.CODE_PROVIDER.get(code)), None)
            w_ = ck if ck in na else (pt_ if pt_ in na else None)
            if w_ is not None: F.append(dict(rule='fault_uncovered', where=f, text=f'caught by check {ck}' + ('' if w_ == ck else f' (its part {w_})') + f', n/a in this build ({na[w_]})', block=False))
    F += catalogue(home, s0_src)           # before the long list of E45 notes, so a run's first lines show what is not mapped
    try: cx = json.load(open(os.path.join(home, 'config.example.json'), encoding='utf-8'))
    except Exception: cx = {}
    dv = cx.get('_doc_V0.11') or {}
    carry = {'engine_safety.' + k for k in PL.ENGINE_EXTRA} | {'margin.safety.' + k for k in PL.MARGIN_EXTRA} | {'live.safety.' + k for k in PL.LIVE_EXTRA}
    for key, e in sorted(PL.registry().items()):
        if e.get('scope') == 'param': continue
        if not (e.get('since') == PL.NOW_V or key.startswith('enforce.')): continue
        sec = key.split('.')[0]; nm = key.rsplit('.', 1)[-1]
        sd = str(((cx.get(sec) or {}) if isinstance(cx.get(sec), dict) else {}).get('_doc') or '') + str((((cx.get('live') or {}).get('safety') or {}) if sec == 'live' else {}).get('_doc') or '')
        if key not in dv and (key[len(sec) + 1:] if sec == 'enforce' else nm) not in sd:
            if key in carry: F.append(dict(rule='switch_undocumented_e45', where=key, text='declared in V0.11 (deferred E45: read before, never declared), no _doc text yet', block=False))
            else: F.append(dict(rule='switch_undocumented', where=key, text='no _doc text in config.example.json (its section or _doc_V0.11)', block=C.mode('gapreg', 'docs', 'block') == 'block'))
    return F


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--home', default=C.PKG); a = ap.parse_args()
    m = C.mode('gapreg', default='block')
    return C.report('gapreg', check(a.home), m)


if __name__ == '__main__': sys.exit(main())
