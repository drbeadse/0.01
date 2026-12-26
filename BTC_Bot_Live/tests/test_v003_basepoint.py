"""V0.03: the baseline point (basepoint.py). Written once at the first start of each version, after the continuation and the merge: the
version and day, how far back each record reaches, the loop's days and verdicts, the real account, the tests, the rating and the
lessons. It is never rewritten; the rating and ready pages show what changed since it, and the backup and the export carry it."""
import os, sys, json, tempfile, shutil
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP)
import basepoint as BP
fails = []; TMP = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, '' if c else str(i)[:400]); (None if c else fails.append(n))
def W(root, rel, txt):
    p = os.path.join(root, *rel.split('/')); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', encoding='utf-8').write(txt)

h = tempfile.mkdtemp(); TMP.append(h)
W(h, 'state/loop.json', json.dumps(dict(ledger=dict(v7=[['2026-12-07', 1.], ['2026-12-08', 1.], ['2026-12-09', 1.]], hv_h=[['2026-12-09', 1.]]),
                                        verdicts=dict(hv_h=dict(verdict='אוסף נתונים')), lineage=dict(v7=dict(days_from={'9.9.23': 2})))))
W(h, 'state/live/state.json', json.dumps(dict(mode='live', started_at=1796842080, costs=[dict(mode='live', fee_verified=True), dict(mode='live'), dict(mode='paper')], harvest=dict(mode='real', budget=50.))))
W(h, 'state/live/journal.csv', 't,kind\n2026-12-09 19:33:21,place\n2026-12-11 03:00:46,fill\n')
W(h, 'state/predictions.csv', 'key,made\nk1,2026-12-07 00:05\nk2,2026-12-11 16:05\n')
W(h, 'state/events.csv', '2026-12-07 16:37:30\t0\ta\n2026-12-11 20:53:10\t1\tb\n')
W(h, 'app/test_results.json', json.dumps(dict(_files=90, _total=3110, _failed=0))); W(h, 'app/mutation_report.json', json.dumps(dict(n=52, caught=52)))
W(h, 'state/lessons/lessons.json', json.dumps(dict(lessons=dict(L1=dict(status='shadow'), L2=dict(status='shadow'), L3=dict(status='ready')))))
p = BP.write(h, '0.03', dict(rating=dict(total=7.1, real=5.7)))
check('1a. the point: version, day, the loop (days, verdict, days from older versions), the real account and its checked fees',
      p['version'] == '0.03' and p['loop']['v7']['days'] == 3 and p['loop']['v7']['from_older'] == 2 and p['loop']['hv_h']['verdict'] == 'אוסף נתונים' and p['loop_max_days'] == 3
      and p['live']['mode'] == 'live' and p['live']['fills'] == 2 and p['live']['fills_fee_checked'] == 1 and p['live']['harvest']['budget'] == 50., p)
cv = p['coverage']
check('1b. how far back each record reaches', cv['הלולאה'] == dict(first='2026-12-07', last='2026-12-09', rows=3) and cv['תחזיות']['first'] == '2026-12-07' and cv['אירועים']['last'] == '2026-12-11'
      and cv['החשבון האמיתי (יומן)']['rows'] == 2, cv)
check('1c. the tests, the deliberate breakages, the lessons, and what the engine adds (the rating)', p['tests']['total'] == 3110 and p['mutations']['caught'] == 52 and p['lessons'] == {'shadow': 2, 'ready': 1} and p['rating']['real'] == 5.7)
check('1d. written once per version: a second start of the same version writes nothing', BP.write(h, '0.03', {}) is None and len(BP.points(h)) == 1)
W(h, 'state/loop.json', json.dumps(dict(ledger=dict(v7=[['2026-12-0%d' % i, 1.] for i in range(1, 10)]))))
s = BP.since(h, BP.build(h, '0.03', dict(rating=dict(total=7.4, real=6.1))))
check('1e. since the point: the real rating and the loop\'s days, was and now', s['ok'] and s['rating_real'] == dict(was=5.7, now=6.1, change=.4) and s['loop_max_days'] == dict(was=3, now=9, change=6), s)
check('1f. a written point is never changed', json.load(open(os.path.join(BP.folder(h), BP.points(h)[0]['_file']), encoding='utf-8'))['loop_max_days'] == 3)
p2 = BP.write(h, '0.03', {}, once_per_version=False)
check('1g. on request a new point is written beside it (a new file)', p2 and len(BP.points(h)) == 2)
check('1h. no point yet: said, not guessed', BP.since(tempfile.mkdtemp(), {})['ok'] is False)
import scorecard as SC
bk = dict(churn=True, fee_measured=False, books_ok=True, equity=100., misallocated_usd=90., core_too_small=True, store_ok=True, backup_full=False, record_days=3, registry_bad=0, super_age_days=1,
          alive_sources=0, fmap_calibrated=True, jobs_total=10, jobs_alive=9, lessons_promoted=0, loop_candidates=0, tests_total=3110, tests_failed=0, mut_n=52, mut_caught=52, live_days=3, t_vs_v7=None)
g0 = SC.goal_rating(bk); g1 = SC.goal_rating(dict(bk, churn=False, fee_measured=True, backup_full=True, misallocated_usd=0., core_too_small=False, record_days=14))
check('3a. the real rating is the five trading areas only; infrastructure (data, research, safety) is apart: 2.5 on the backup of 11.12, 5.7 after V0.02 and the authority',
      g0['real'] == 2.5 and g0['infra'] == 8.2 and g1['real'] == 5.7 and g1['infra'] == 10. and set(g0['real_areas']) == {'execution', 'allocation', 'prediction', 'learning', 'profit'}
      and all(g0['areas'][k]['kind'] == 'infra' for k in ('data', 'research', 'safety')), (g0['real'], g0['infra'], g1['real'], g1['infra']))
check('3b. the weakest areas named are trading areas (the infrastructure cannot hide them)', all(x['key'] in g0['real_areas'] for x in g0['lowest']))
eng = open(os.path.join(APP, 'engine.py'), encoding='utf-8').read(); tl = open(os.path.join(APP, 'tools.py'), encoding='utf-8').read()
check('2a. the engine writes it once per version after the start, serves it with "since", and it is part of the state the backup carries',
      "threading.Timer(float(cfgv('continuity','basepoint_after_s',600)),basepoint_job).start()" in eng and "('/api/basepoint',basepoint_view)" in eng and "since=BPT.since(HOME,now_)" in eng
      and BP.folder('X').replace(os.sep, '/').endswith('state/basepoint'))
for t in TMP: shutil.rmtree(t, ignore_errors=True)
print(f'FAILED {len(fails)}: {fails}' if fails else 'FAILED: 0'); sys.exit(1 if fails else 0)
