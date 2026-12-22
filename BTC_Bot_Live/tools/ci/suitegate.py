"""V0.11 stage 1, batch MB1B, D6: the test-suite gate (recommendations A.2 D6).

No release with a failing, timed-out or shrinking suite; each release loads the previous release's state. After app/checkrun.py has run
(it writes app/test_results.json after every file), this bot judges that file:
  results   the file is there, written by this run (--max-age-min), and lists at least one test file      [suite] mode
  failures  no file failed; a timeout counts as a failure, whether or not the row also counts a fail       [suite] mode
            (checkrun writes fail=1 and _timeouts; a row with timeout=true is a failure even when its fail is 0); a run the
            disk floor stopped part way (_stopped) fails too, and never raises the floor (MB1B fix round)
  ratchet   the number of checks (_total) and of test files is not below the floor in tools/ci/suite_floor.json   [suite] ratchet
            (the floor only rises: --raise-floor after a green run; lowering it is a hand edit with a reason, visible in the diff).
            The floor is kept PER ENVIRONMENT (task 63 follow-up): the top-level floor is the full environment (the development
            machine, with the browser for the UI test and the local minute store); envs.<name> holds the floor of a poorer
            environment, set from that environment's own green run. GitHub Actions has no browser and no minute store, so it runs
            about 300 fewer checks by design: CI passes --env ci (also detected from GITHUB_ACTIONS=true) and is judged against
            envs.ci only. A named environment without a floor of its own is a report-only note (never the richer floor).
            --raise-floor raises only the floor of the environment the run came from. --results-from-log reads a checkrun console
            log (for example a CI job's log) instead of test_results.json, so the CI floor can be raised from a CI run.
  upgrade   the upgrade fixtures (tests/fixtures/upgrade_v010: synthetic state files written by the previous release) are all there
            and unchanged (their MANIFEST.sha256), and the test file that loads them ran green              [suite] upgrade
The required status check on the default branch is an owner setting on GitHub (branch protection), not something a script can set.
Run: python tools/ci/suitegate.py [--results app/test_results.json | --results-from-log LOG] [--floor tools/ci/suite_floor.json] [--env ci]
     [--max-age-min 120] [--raise-floor]"""
import argparse, datetime as dt, hashlib, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

RESULTS = os.path.join(C.PKG, 'app', 'test_results.json')
FLOOR = os.path.join(C.HERE, 'suite_floor.json')
UPGRADE_DIR = os.path.join(C.PKG, 'tests', 'fixtures', 'upgrade_v010')
UPGRADE_TEST = 'test_v011_mb1b.py'


def rows_of(res):
    return {k: v for k, v in (res or {}).items() if not str(k).startswith('_') and isinstance(v, dict)}


def timed_out(row):
    return bool(row.get('timeout'))


def failures(res):
    """the failed files: a fail count above 0, or a timeout (a timeout is a failure, never a pass)"""
    out = []
    for k, v in sorted(rows_of(res).items()):
        if timed_out(v): out.append((k, 'timeout'))
        elif int(v.get('fail') or 0) > 0: out.append((k, f"{v.get('fail')} failed"))
    for k in (res or {}).get('_timeouts') or []:
        if k not in {x[0] for x in out}: out.append((k, 'timeout'))
    return out


def totals(res):
    R = rows_of(res)
    return dict(total=sum(int(v.get('pass') or 0) for v in R.values()), files=len(R))


def made_age_min(res, now=None):
    try: t = dt.datetime.strptime(str(res.get('_made')), '%Y-%m-%d %H:%M UTC').replace(tzinfo=dt.timezone.utc)
    except (TypeError, ValueError): return None
    now = now or dt.datetime.now(dt.timezone.utc)
    return (now - t).total_seconds() / 60.


def env_tag(explicit=None, environ=None):
    """the environment a run belongs to: the --env given, else 'ci' on GitHub Actions, else None (the full environment: top-level floor)"""
    if explicit: return str(explicit)
    return 'ci' if (environ if environ is not None else os.environ).get('GITHUB_ACTIONS') == 'true' else None


def floor_for(floor, env=None):
    """(the floor that judges a run of this environment, a note or None). No environment: the top-level floor (the full environment).
    A named environment: its own envs.<env> floor; without one, no floor and a report-only note: a richer environment's floor is never
    applied to a poorer one (the CI false alarm of task 63's follow-up: the full floor 4694 against CI's 4403 by design)"""
    if not floor: return None, None
    if not env: return {k: v for k, v in floor.items() if k != 'envs'}, None
    envs = floor.get('envs') or {}
    if env in envs and isinstance(envs[env], dict): return envs[env], None
    return None, dict(rule='no_env_floor', where='tools/ci/suite_floor.json', block=False,
                      text=f'no floor for the environment {env!r} (envs.{env}): the ratchet was not checked; set it from a green run of that environment')


_ROW = re.compile(r'\[(\d+)/(\d+)\]\s+(test_\S+?\.py)\s+pass\s+(\d+)\s+fail\s+(\d+)\s+([\d.]+)s(.*)$')
_SUM = re.compile(r'(\d+) files, (\d+) checks passed, (\d+) failed, in (\d+) minutes')


def results_from_log(text):
    """a results dict from a checkrun console log (app/checkrun.py's progress lines; a CI log's time-stamp prefixes are ignored). A log
    without checkrun's final summary line, or with 'Stopped before the end', is marked _stopped (an unfinished run never raises a floor)"""
    rows, summ, stopped, made = {}, None, None, None
    for ln in str(text or '').splitlines():
        m = _ROW.search(ln)
        if m:
            r = dict(**{'pass': int(m.group(4)), 'fail': int(m.group(5)), 'secs': float(m.group(6))})
            if 'נגמר הזמן' in m.group(7): r['timeout'] = True
            rows[m.group(3)] = r; continue
        m2 = _SUM.search(ln)
        if m2:
            summ = tuple(int(x) for x in m2.groups()[:3])
            ts = re.match(r'\s*(\d{4}-\d\d-\d\d)T(\d\d:\d\d)', ln)          # a CI log's own time stamp on the summary line
            made = f'{ts.group(1)} {ts.group(2)} UTC' if ts else None
        if 'Stopped before the end' in ln: stopped = ln.split('Stopped before the end', 1)[1].strip(' :') or 'stopped'
    o = dict(rows)
    o['_made'] = made; o['_total'] = sum(v['pass'] for v in rows.values()); o['_failed'] = sum(v['fail'] for v in rows.values())
    o['_files'] = len(rows); o['_timeouts'] = sorted(k for k, v in rows.items() if v.get('timeout'))
    if stopped: o['_stopped'] = stopped
    elif summ is None: o['_stopped'] = 'the log has no final summary line of app/checkrun.py (the run did not finish, or the log is cut)'
    elif summ[0] != len(rows) or summ[1] != o['_total']: o['_stopped'] = f'the summary line ({summ[0]} files, {summ[1]} checks) does not match the progress lines ({len(rows)} files, {o["_total"]} checks)'
    return o


def upgrade_state(fdir=UPGRADE_DIR):
    """(ok, why): every file of the fixtures' MANIFEST.sha256 is there with its hash, and the manifest lists at least one state file"""
    m = os.path.join(fdir, 'MANIFEST.sha256')
    try: L = [ln.split(None, 1) for ln in open(m, encoding='utf-8').read().splitlines() if ln.strip()]
    except OSError: return False, 'the upgrade fixtures are missing (tests/fixtures/upgrade_v010/MANIFEST.sha256)'
    if not L: return False, 'the upgrade fixtures list no file'
    for h, f in L:
        p = os.path.join(fdir, f.strip())
        try: ok = hashlib.sha256(open(p, 'rb').read()).hexdigest() == h.strip()
        except OSError: ok = False
        if not ok: return False, f'upgrade fixture changed or missing: {f.strip()}'
    return True, f'{len(L)} fixture files'


def judge(res, floor=None, max_age_min=None, upgrade=True, fdir=UPGRADE_DIR, upgrade_test=UPGRADE_TEST, rules=None, now=None, env=None):
    """the findings (dict rule, where, text, block) of one results file against the floor of its environment (floor_for)"""
    rules = C.load_rules() if rules is None else rules
    floor, env_note = floor_for(floor, env)
    m_suite = C.mode('suite', rules=rules); m_rat = C.mode('suite', 'ratchet', rules=rules); m_up = C.mode('suite', 'upgrade', rules=rules)
    F = []

    def add(rule, where, text, m): F.append(dict(rule=rule, where=where, text=text, block=(m == 'block')))
    if not isinstance(res, dict) or not rows_of(res):
        add('no_results', 'app/test_results.json', 'no results: the test run wrote nothing (or the file is not a results file)', m_suite); return F
    age = made_age_min(res, now)
    if max_age_min is not None and (age is None or age > float(max_age_min)):
        add('stale_results', 'app/test_results.json', f"the results were not written by this run (written {res.get('_made')}; at most {max_age_min} minutes old allowed)", m_suite)
    if res.get('_stopped'):         # MB1B fix round: the disk floor stopped the run part way: the files after it never ran
        add('stopped', 'app/test_results.json', f"the run stopped before its end: {str(res.get('_stopped'))[:200]}", m_suite)
    for k, why in failures(res): add('failed' if why != 'timeout' else 'timeout', k, why, m_suite)
    t = totals(res)
    if env_note: F.append(env_note)
    if floor:
        if t['total'] < int(floor.get('total') or 0): add('ratchet_total', 'checks', f"{t['total']} checks passed, the floor is {floor['total']} (the suite may not shrink)", m_rat)
        if t['files'] < int(floor.get('files') or 0): add('ratchet_files', 'files', f"{t['files']} test files, the floor is {floor['files']}", m_rat)
        for k, n in sorted((floor.get('by_file') or {}).items()):
            r = rows_of(res).get(k)
            if r is None: add('file_gone', k, 'a test file of the floor is not in the run', m_rat)
            elif int(r.get('pass') or 0) < int(n): F.append(dict(rule='file_shrank', where=k, text=f"{r.get('pass')} checks, {n} at the floor", block=False))
    if upgrade:
        ok, why = upgrade_state(fdir)
        if not ok: add('upgrade_fixtures', 'tests/fixtures/upgrade_v010', why, m_up)
        r = rows_of(res).get(upgrade_test)
        if r is None or int(r.get('pass') or 0) <= 0 or int(r.get('fail') or 0) > 0 or timed_out(r):
            add('upgrade_test', upgrade_test, 'the test that loads the previous release\'s state did not run green', m_up)
    return F


def load_json(p):
    try: return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError): return None


def _raised(old, res):
    t = totals(res)
    return dict(old, total=max(int(old.get('total') or 0), t['total']), files=max(int(old.get('files') or 0), t['files']), made=res.get('_made') or old.get('made'),
                by_file={k: max(int((old.get('by_file') or {}).get(k) or 0), int(v.get('pass') or 0)) for k, v in rows_of(res).items()})


def raise_floor(res, path=FLOOR, env=None):
    """the floor of the run's environment rises to this green run's counts (never falls; the other environments' floors are kept);
    returns the new floor of that environment, or None when the run is not green"""
    if failures(res) or not rows_of(res) or res.get('_stopped'): return None
    whole = load_json(path) or {}
    if env:
        envs = dict(whole.get('envs') or {}); new = _raised(dict(envs.get(env) or {}), res); envs[env] = new; whole = dict(whole, envs=envs)
    else:
        new = _raised({k: v for k, v in whole.items() if k != 'envs'}, res)
        whole = dict(new, envs=whole['envs']) if whole.get('envs') else new
    tmp = path + '.tmp'; json.dump(whole, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True); os.replace(tmp, path)
    return new


def main(argv=None):
    ap = argparse.ArgumentParser(description='D6: the test-suite gate')
    ap.add_argument('--results', default=RESULTS); ap.add_argument('--floor', default=FLOOR); ap.add_argument('--max-age-min', type=float, default=None)
    ap.add_argument('--raise-floor', action='store_true'); ap.add_argument('--no-upgrade', action='store_true')
    ap.add_argument('--env', default=None, help="the environment of the run (CI: ci); default: 'ci' when GITHUB_ACTIONS=true, else the full environment")
    ap.add_argument('--results-from-log', default=None, help='read the counts from a checkrun console log (for example a CI job log) instead of --results')
    a = ap.parse_args(argv)
    env = env_tag(a.env)
    if a.results_from_log:
        try: res = results_from_log(open(a.results_from_log, encoding='utf-8', errors='replace').read())
        except OSError: res = None
        max_age = None                                            # a log carries no time stamp of its own; the summary line proves it finished
    else: res = load_json(a.results); max_age = a.max_age_min
    floor = load_json(a.floor)
    F = judge(res, floor, max_age, upgrade=not a.no_upgrade, env=env)
    t = totals(res) if isinstance(res, dict) else dict(total=0, files=0); fl, _ = floor_for(floor, env)
    print(f"[suite] {t['files']} files, {t['total']} checks passed; environment {env or 'full'}: floor {(fl or {}).get('total')} checks, {(fl or {}).get('files')} files")
    code = C.report('suite', F, 'block' if any(f['block'] for f in F) else 'report')
    if a.raise_floor and code == 0:
        n = raise_floor(res, a.floor, env=env); print('[suite] floor ' + (f"of the environment {env or 'full'} raised to {n['total']} checks, {n['files']} files" if n else 'not raised (the run is not green)'))
    return code


if __name__ == '__main__': sys.exit(main())
