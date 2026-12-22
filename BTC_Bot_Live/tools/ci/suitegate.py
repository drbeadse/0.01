"""V0.11 stage 1, batch MB1B, D6: the test-suite gate (recommendations A.2 D6).

No release with a failing, timed-out or shrinking suite; each release loads the previous release's state. After app/checkrun.py has run
(it writes app/test_results.json after every file), this bot judges that file:
  results   the file is there, written by this run (--max-age-min), and lists at least one test file      [suite] mode
  failures  no file failed; a timeout counts as a failure, whether or not the row also counts a fail       [suite] mode
            (checkrun writes fail=1 and _timeouts; a row with timeout=true is a failure even when its fail is 0); a run the
            disk floor stopped part way (_stopped) fails too, and never raises the floor (MB1B fix round)
  ratchet   the number of checks (_total) and of test files is not below the floor in tools/ci/suite_floor.json   [suite] ratchet
            (the floor only rises: --raise-floor after a green run; lowering it is a hand edit with a reason, visible in the diff)
  upgrade   the upgrade fixtures (tests/fixtures/upgrade_v010: synthetic state files written by the previous release) are all there
            and unchanged (their MANIFEST.sha256), and the test file that loads them ran green              [suite] upgrade
The required status check on the default branch is an owner setting on GitHub (branch protection), not something a script can set.
Run: python tools/ci/suitegate.py [--results app/test_results.json] [--floor tools/ci/suite_floor.json] [--max-age-min 120] [--raise-floor]"""
import argparse, datetime as dt, hashlib, json, os, sys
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


def judge(res, floor=None, max_age_min=None, upgrade=True, fdir=UPGRADE_DIR, upgrade_test=UPGRADE_TEST, rules=None, now=None):
    """the findings (dict rule, where, text, block) of one results file against the floor"""
    rules = C.load_rules() if rules is None else rules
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


def raise_floor(res, path=FLOOR):
    """the floor rises to this green run's counts (never falls); returns the new floor or None when the run is not green"""
    if failures(res) or not rows_of(res) or res.get('_stopped'): return None
    old = load_json(path) or {}; t = totals(res)
    new = dict(old, total=max(int(old.get('total') or 0), t['total']), files=max(int(old.get('files') or 0), t['files']), made=res.get('_made'),
               by_file={k: max(int((old.get('by_file') or {}).get(k) or 0), int(v.get('pass') or 0)) for k, v in rows_of(res).items()})
    tmp = path + '.tmp'; json.dump(new, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True); os.replace(tmp, path)
    return new


def main(argv=None):
    ap = argparse.ArgumentParser(description='D6: the test-suite gate')
    ap.add_argument('--results', default=RESULTS); ap.add_argument('--floor', default=FLOOR); ap.add_argument('--max-age-min', type=float, default=None)
    ap.add_argument('--raise-floor', action='store_true'); ap.add_argument('--no-upgrade', action='store_true')
    a = ap.parse_args(argv)
    res = load_json(a.results); floor = load_json(a.floor)
    F = judge(res, floor, a.max_age_min, upgrade=not a.no_upgrade)
    t = totals(res) if isinstance(res, dict) else dict(total=0, files=0)
    print(f"[suite] {t['files']} files, {t['total']} checks passed; floor {(floor or {}).get('total')} checks, {(floor or {}).get('files')} files")
    code = C.report('suite', F, 'block' if any(f['block'] for f in F) else 'report')
    if a.raise_floor and code == 0:
        n = raise_floor(res, a.floor); print('[suite] floor ' + (f"raised to {n['total']} checks, {n['files']} files" if n else 'not raised (the run is not green)'))
    return code


if __name__ == '__main__': sys.exit(main())
