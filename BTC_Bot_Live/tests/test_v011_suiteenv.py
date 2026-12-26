"""V0.11 stage 1, task 63 follow-up: the D6 suite gate (tools/ci/suitegate.py) judged the CI run against a floor taken from the full
environment. GitHub Actions has no browser for tests/test_v009_ui.py and no local minute store, so test_v009_ui, test_v9923 and
test_v9924a-f run about 300 fewer checks there by design (the CI run of fac90a9: 124 files, 4403 checks, 0 failed, against the full floor
4694): the count ratchet failed although nothing shrank. The floor is now kept per environment: the top level is the full environment,
envs.ci is GitHub Actions' own floor (set from its own green run); CI passes --env ci (also detected from GITHUB_ACTIONS=true); a named
environment with no floor of its own is a report-only note and never borrows the richer floor; --raise-floor raises only the run's own
environment; --results-from-log reads a checkrun console log so the CI floor can be raised from a CI job log.
Throwaway files in the run's temporary folder only: no network, no keys, no real orders."""
import os, sys, json, copy, time, shutil, tempfile, subprocess, traceback
here = os.path.dirname(os.path.abspath(__file__)); PKGD = os.path.abspath(os.path.join(here, '..')); CI = os.path.join(PKGD, 'tools', 'ci')
sys.path.insert(0, here); sys.path.insert(0, CI)
os.environ['BOT_NO_CONTINUE'] = '1'
import eng993 as EG
from eng993 import check
try:
    import common as C, suitegate as SG
except ImportError: C = SG = None
PY = sys.executable
TMP = []


def sect(name, fn):
    try: fn()
    except BaseException as e:
        if isinstance(e, SystemExit): raise
        check(name + ' (ran without an error)', False, traceback.format_exc()[-1500:])


def tmpdir():
    d = tempfile.mkdtemp(prefix='suiteenv_'); TMP.append(d); return d


def results(**rows):
    o = dict(rows)
    o['_made'] = time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()); o['_total'] = sum(v.get('pass', 0) for v in rows.values())
    o['_failed'] = sum(v.get('fail', 0) for v in rows.values()); o['_files'] = len(rows); o['_timeouts'] = sorted(k for k, v in rows.items() if v.get('timeout'))
    return o


UP = 'test_v011_mb1b.py'
FULL = {'test_ui.py': {'pass': 180, 'fail': 0}, 'test_store.py': {'pass': 30, 'fail': 0}, 'test_core.py': {'pass': 100, 'fail': 0}, UP: {'pass': 50, 'fail': 0}}
CIRUN = {'test_ui.py': {'pass': 0, 'fail': 0}, 'test_store.py': {'pass': 0, 'fail': 0}, 'test_core.py': {'pass': 100, 'fail': 0}, UP: {'pass': 50, 'fail': 0}}
FLOOR = dict(total=360, files=4, by_file={k: v['pass'] for k, v in FULL.items()}, reason='full',
             envs={'ci': dict(total=150, files=4, by_file={k: v['pass'] for k, v in CIRUN.items()}, reason='ci')})


def blocks(F): return sorted(f['rule'] for f in F if f.get('block'))


def env_floor():
    if SG is None: check('S0. the suite gate exists (tools/ci/suitegate.py)', False); return
    full, ci = results(**copy.deepcopy(FULL)), results(**copy.deepcopy(CIRUN))
    flat = {k: v for k, v in FLOOR.items() if k != 'envs'}
    check('S1. without an environment the top-level floor judges, as before (a flat floor of the old shape too): the full run passes, the CI-shaped run '
          'fails the ratchet against it (the false alarm of the CI run of fac90a9)', SG.judge(full, FLOOR, rules={}, upgrade=False) == []
          and SG.judge(full, flat, rules={}, upgrade=False) == [] and blocks(SG.judge(ci, FLOOR, rules={}, upgrade=False)) == ['ratchet_total'],
          SG.judge(ci, FLOOR, rules={}, upgrade=False))
    Jci = SG.judge(ci, FLOOR, rules={}, upgrade=False, env='ci')
    check('S2. the CI-shaped run against envs.ci passes (its own floor), and a real shrink in CI still blocks', Jci == []
          and blocks(SG.judge(results(**dict(copy.deepcopy(CIRUN), **{'test_core.py': {'pass': 60, 'fail': 0}})), FLOOR, rules={}, upgrade=False, env='ci')) == ['ratchet_total']
          and blocks(SG.judge(results(**{k: v for k, v in copy.deepcopy(CIRUN).items() if k != 'test_ui.py'}), FLOOR, rules={}, upgrade=False, env='ci')) == ['file_gone', 'ratchet_files'], Jci)
    Jn = SG.judge(ci, FLOOR, rules={}, upgrade=False, env='owner_pc')
    check('S3. an environment named without a floor of its own: a report-only note (no_env_floor), never the richer top-level floor',
          [f['rule'] for f in Jn] == ['no_env_floor'] and not blocks(Jn), Jn)
    check('S4. the environment tag: --env wins; GITHUB_ACTIONS=true gives ci; otherwise the full environment (None)',
          SG.env_tag('x', {'GITHUB_ACTIONS': 'true'}) == 'x' and SG.env_tag(None, {'GITHUB_ACTIONS': 'true'}) == 'ci' and SG.env_tag(None, {}) is None
          and SG.env_tag(None, {'GITHUB_ACTIONS': 'false'}) is None)


def raising():
    if SG is None: return
    p = os.path.join(tmpdir(), 'floor.json'); json.dump(FLOOR, open(p, 'w'))
    more = results(**dict(copy.deepcopy(CIRUN), **{'test_core.py': {'pass': 120, 'fail': 0}}))
    n = SG.raise_floor(more, p, env='ci'); d = json.load(open(p))
    check('S5. --raise-floor with an environment raises only envs.<env> (top level untouched, reason kept), and never lowers it',
          n['total'] == 170 and d['envs']['ci']['total'] == 170 and d['envs']['ci']['reason'] == 'ci' and d['total'] == 360 and d['by_file'] == FLOOR['by_file']
          and SG.raise_floor(results(**copy.deepcopy(CIRUN)), p, env='ci')['total'] == 170, d)
    n2 = SG.raise_floor(results(**dict(copy.deepcopy(FULL), **{'test_core.py': {'pass': 130, 'fail': 0}})), p); d2 = json.load(open(p))
    check('S6. --raise-floor without an environment raises only the top-level floor and keeps envs as they are',
          n2['total'] == 390 and d2['total'] == 390 and d2['envs']['ci']['total'] == 170 and 'envs' not in n2, d2)
    p3 = os.path.join(tmpdir(), 'new.json'); n3 = SG.raise_floor(more, p3, env='ci'); d3 = json.load(open(p3))
    check('S7. a first floor for an environment can be created from a green run (the file had none)', n3['total'] == 170 and d3 == {'envs': {'ci': n3}}, d3)


LOG = """2026-12-22T07:07:44.1Z Running the package's tests one file at a time (local mock servers only: no internet, no keys, no real orders).
2026-12-22T07:08:01.2Z [1/4] test_core.py                   pass  100  fail 0     12.0s
2026-12-22T07:09:01.2Z [2/4] test_store.py                  pass    0  fail 0      3.0s
2026-12-22T07:22:14.2Z [3/4] test_ui.py                     pass    0  fail 0      0.1s
2026-12-22T07:23:14.2Z [4/4] test_v011_mb1b.py              pass   50  fail 0      9.9s
2026-12-22T08:09:25.7Z
2026-12-22T08:09:25.7Z 4 files, 150 checks passed, 0 failed, in 61 minutes. Written to app\\test_results.json (the Ready page shows it).
"""


def fromlog():
    if SG is None: return
    r = SG.results_from_log(LOG)
    check('S8. a checkrun console log (CI time-stamp prefixes) gives the same rows and totals, the summary line\'s time as _made, and is not stopped',
          r['_files'] == 4 and r['_total'] == 150 and r['_failed'] == 0 and r['test_ui.py'] == {'pass': 0, 'fail': 0, 'secs': 0.1}
          and r['_made'] == '2026-12-22 08:09 UTC' and not r.get('_stopped'), r)
    cut = SG.results_from_log('\n'.join(LOG.splitlines()[:4]))
    to = SG.results_from_log(LOG.replace('pass    0  fail 0      0.1s', 'pass    0  fail 1    900.0s  (נגמר הזמן)').replace('0 failed', '1 failed'))
    bad = SG.results_from_log(LOG.replace('4 files, 150 checks', '4 files, 999 checks'))
    p = os.path.join(tmpdir(), 'f.json')
    check('S9. a cut log (no summary line) and a log whose summary disagrees are _stopped and never raise a floor; a timeout line is a timeout failure',
          cut.get('_stopped') and bad.get('_stopped') and SG.raise_floor(cut, p, env='ci') is None and SG.raise_floor(bad, p, env='ci') is None
          and to['_timeouts'] == ['test_ui.py'] and ('test_ui.py', 'timeout') in SG.failures(to), (cut.get('_stopped'), bad.get('_stopped'), to['_timeouts']))
    d = tmpdir(); lp = os.path.join(d, 'ci.log'); open(lp, 'w', encoding='utf-8').write(LOG); fp = os.path.join(d, 'floor.json'); json.dump(FLOOR, open(fp, 'w'))
    env = dict(os.environ); env.pop('GITHUB_ACTIONS', None)
    run = lambda *a: subprocess.run([PY, os.path.join(CI, 'suitegate.py'), '--floor', fp, '--no-upgrade'] + list(a), capture_output=True, text=True, env=env, timeout=120)
    r_ci, r_full = run('--env', 'ci', '--results-from-log', lp), run('--results-from-log', lp)
    env2 = dict(env, GITHUB_ACTIONS='true'); r_gh = subprocess.run([PY, os.path.join(CI, 'suitegate.py'), '--floor', fp, '--no-upgrade', '--results-from-log', lp],
                                                                capture_output=True, text=True, env=env2, timeout=120)
    check('S10. the bot as CI runs it: the CI log passes with --env ci (and with GITHUB_ACTIONS=true and no flag) and fails against the full floor',
          r_ci.returncode == 0 and r_gh.returncode == 0 and r_full.returncode == 1 and 'ratchet_total' in r_full.stdout, (r_ci.stdout[-300:], r_full.stdout[-300:]))


def committed():
    if SG is None: return
    fl = json.load(open(SG.FLOOR, encoding='utf-8')); ci = (fl.get('envs') or {}).get('ci') or {}
    check('S11. the committed floor keeps the full environment at the top (>= 4000 checks) and holds envs.ci from CI\'s own green run (>= 4403 checks, '
          '>= 124 files, below the full floor, with its reason)', fl.get('total', 0) >= 4000 and ci.get('total', 0) >= 4403 and ci.get('files', 0) >= 124
          and ci['total'] < fl['total'] and ci.get('reason') and 'test_v009_ui.py' in (ci.get('by_file') or {}), {k: ci.get(k) for k in ('total', 'files', 'made')})
    y = None
    for cand in (os.path.join(PKGD, '..', '.github', 'workflows', 'tests.yml'), os.path.join(PKGD, '.github', 'workflows', 'tests.yml')):
        if os.path.isfile(cand): y = open(cand, encoding='utf-8').read(); break
    check('S12. the CI workflow runs the suite gate with --env ci (skipped where the package has no workflow file, as on the owner\'s computer)',
          y is None or 'tools/ci/suitegate.py --env ci' in y, (y or '')[-600:])
    mu = open(os.path.join(here, 'mutate.py'), encoding='utf-8').read()
    check('S13. tests/mutate.py has entries for the environment floor and the per-environment raise, run against this file', mu.count("'test_v011_suiteenv.py'") >= 2)


sect('env floor', env_floor)
sect('raising', raising)
sect('from log', fromlog)
sect('committed', committed)
for d in TMP: shutil.rmtree(d, ignore_errors=True)
EG.done()
