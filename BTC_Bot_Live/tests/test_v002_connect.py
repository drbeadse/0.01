"""V0.02: every part connected to the decisions (the user's request of 12.12: "connect everything so that all the data is useful for
decisions and trading"). 20 loop families had no way to real money; now the best candidate among them drives the core's target
(core_follow), V8, the factory's ideas and the hourly harvest variants move money by their own routes, all under the authority only.
The influence map says for every part how it reaches money, and the bot rates itself against the goal from facts."""
import os, sys, json, tempfile
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..', 'app'))
import loop as LP, authority as AUT, unified as UNI, liveness as LIV, scorecard as SC
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, '' if c else str(i)[:400]); (None if c else fails.append(n))

T = [1_850_000_000.]
def clock(): return T[0]


def world(cands=('brain',), t=(2.8,), expo=(80.,), limits=dict(expand_auto=True)):
    # V0.11 (S0-21): sections 1-2 are V0.02's authority that raises by itself (expand_auto True = engine_safety.authority_reduce_only off,
    # V0.10 exactly); section 5 is the default since V0.11 (limits=None)
    h = tempfile.mkdtemp(prefix='t002c_'); os.makedirs(f'{h}/state', exist_ok=True)
    L = LP.Loop(h, log=lambda *a: None, notify=lambda t_: None, clock=clock)
    for f, tt, ex in zip(cands, t, expo):
        L.st['verdicts'][f] = dict(verdict='מועמד לקידום', vs_bench=dict(t=tt)); L.st['ledger'][f] = [['2026-12-10', 1000., ex], ['2026-12-11', 1010., ex]]
    A = AUT.Authority(L, notify=lambda t_: None, log=lambda *a: None, clock=clock, limits=limits); A.A.update(on=True); L.st['envelope'] = dict(on=True, per_family_usd=56., total_usd=56.)
    return L, A


def run(A, L, day, routes=None, frozen=False):
    if frozen: A.A['frozen'] = dict(t='x', why='בדיקה')
    return A._connect(L.st['verdicts'], day, routes or {}, bool(A.A.get('frozen')), True)


# ---- 1. core_follow: the champion drives the core, in steps, at most 25% a day
L, A = world(); run(A, L, '2026-12-01')
check('1a. the loop\'s candidate without a route becomes the champion, step 1', (A.A.get('champion') or {}).get('f') == 'brain' and A.A['champion']['step'] == 1, A.A.get('champion'))
c = A.champion_target(.5, lambda f: .8, now=T[0])
check('1b. step 1: the core\'s target moves 25% of the way from V7 (50%) to the champion (80%): 57.5%', abs(c['target'] - .575) < 1e-9 and c['family'] == 'brain', c)
run(A, L, '2026-12-05'); check('1c. not before 7 days: still step 1', A.A['champion']['step'] == 1)
run(A, L, '2026-12-08'); run(A, L, '2026-12-15')
check('1d. a step a week: 3 steps after 14 days', A.A['champion']['step'] == 3, A.A['champion'])
T[0] += 86400; c = A.champion_target(.5, lambda f: .8, now=T[0])
check('1e. step 3 is the whole way (80%), but never more than 25% from the day before (57.5% -> 80%: 22.5%)', abs(c['target'] - .8) < 1e-9, c)
T[0] += 86400; c = A.champion_target(.0, lambda f: .9, now=T[0])
check('1f. the next day the champion is at 90% (V7 at 0%): 80% -> 90% is inside the 25% a day', abs(c['target'] - .9) < 1e-9, c)
T[0] += 86400; c = A.champion_target(.0, lambda f: .0, now=T[0])
check('1g. the champion goes to 0: the core comes down at most 25% a day (from 90% to 65%)', abs(c['target'] - .65) < 1e-9, c)
L.st['verdicts']['brain']['verdict'] = 'אוסף נתונים'
for d in range(14): run(A, L, f'2026-12-{16 + d:02d}' if 16 + d <= 31 else '2027-01-01')
check('1h. no longer a candidate for 14 days: the core back to V7 (no champion)', A.A.get('champion') is None)
L2, A2 = world(('brain', 'planner'), (2.6, 3.1), (70., 30.)); run(A2, L2, '2026-12-01')
check('1i. two candidates: the one with the higher t against V7 leads', A2.A['champion']['f'] == 'planner')
L3, A3 = world(('mt_alloc', 'hold', 'hv_h'), (5., 5., 5.), (50., 50., 50.)); run(A3, L3, '2026-12-01')
check('1j. benchmarks, futures on many coins and the harvest variants never drive the core', A3.A.get('champion') is None)
L4, A4 = world(); run(A4, L4, '2026-12-01', frozen=True)
check('1k. frozen: no new champion', A4.A.get('champion') is None)
L5, A5 = world(); run(A5, L5, '2026-12-01'); A5.A['on'] = False
check('1l. authority off: no target from the champion', A5.champion_target(.5, lambda f: .8) is None)

# ---- 2. the other routes
calls = []
routes = dict(core_mode=lambda m: calls.append(('core', m)) or dict(ok=True), experiment=lambda i, b: calls.append(('exp', i, b)) or dict(ok=True))
L6, A6 = world(('v7v', 'fx_I57de6286', 'hv_h_dir4'), (2.6, 2.7, 2.8), (40., 40., 40.)); run(A6, L6, '2026-12-01', routes)
check('2a. V8 a candidate: the core goes to its conservative mode', ('core', 'conservative') in calls and A6.A.get('cons'))
check('2b. a factory idea a candidate: the small-money experiment, a quarter of the envelope (14$)', ('exp', 'I57de6286', 14.) in calls, calls)
check('2c. an hourly harvest variant a candidate: the real harvest takes its gate', A6.A.get('hv_variant') == 'hv_h_dir4')
check('2d. the harvest gate: open only when both are open', A6.harvest_gate(True, lambda v: False) is False and A6.harvest_gate(True, lambda v: True) is True and A6.harvest_gate(False, lambda v: True) is False)
L6.st['verdicts']['v7v']['verdict'] = 'אוסף נתונים'
for d in range(14): run(A6, L6, f'2026-12-{2 + d:02d}', routes)
check('2e. V8 no longer a candidate for 14 days: the core back to V7', ('core', 'v7') in calls and not A6.A.get('cons'))

# ---- 3. the influence map
part_keys = [p[0] for p in LIV.PARTS] + ['costs', 'stamp', 'candlex']
V = UNI.influence(LP.FAM, {'brain': dict(verdict='מועמד לקידום', vs_bench=dict(t=2.8))}, dict(on=True), part_keys)
keys = {r['key'] for r in V['rows']}
check('3a. every watched part and every loop family is on the map, none unmapped', set(part_keys) <= keys and set(LP.FAM) <= keys and not V['unmapped'], (set(part_keys) - keys, set(LP.FAM) - keys, V['unmapped']))
check('3b. every row has a channel and says how it reaches money (or why not)', all(r['channel'] in UNI.CHANNEL_HE and r['how'] for r in V['rows']))
check('3c. the 20 families that had no route now reach money through core_follow', sum(1 for r in V['rows'] if r['kind'] == 'family' and r['channel'] == 'follow') >= 15, V['by_channel'])
br = next(r for r in V['rows'] if r['key'] == 'brain')
check('3d. a candidate under the authority moves money now; with the authority off it says what is missing', br['moves_money_now']
      and 'סמכות' in (next(r for r in UNI.influence(LP.FAM, {'brain': dict(verdict='מועמד לקידום')}, dict(on=False), part_keys)['rows'] if r['key'] == 'brain')['needs'] or ''))

# ---- 4. the rating against the goal
base = dict(churn=True, fee_measured=False, books_ok=True, equity=100., misallocated_usd=90., core_too_small=True, store_ok=True, backup_full=False, record_days=2, registry_bad=0,
            super_age_days=1, alive_sources=0, fmap_calibrated=True, jobs_alive=23, jobs_total=23, lessons_promoted=0, loop_candidates=0, tests_total=3001, tests_failed=0, mut_n=42, mut_caught=42, live_days=4)
r0 = SC.goal_rating(base)
check('4a. the backup of 11.12 rates about 4.5 of 10 (as the rating written by hand)', 4. <= r0['total'] <= 5., r0['total'])
r1 = SC.goal_rating(dict(base, churn=False, fee_measured=True, misallocated_usd=0., core_too_small=False, backup_full=True, record_days=14))
check('4b. with V0.02 installed and the harvest\'s money moved: execution, allocation and data at 10, the total about 7.4', r1['areas']['execution']['score'] == 10. and r1['areas']['allocation']['score'] == 10.
      and 7. <= r1['total'] <= 7.8, (r1['total'], {k: a['score'] for k, a in r1['areas'].items()}))
r2 = SC.goal_rating(dict(base, live_days=10, t_vs_v7=3.))
check('4c. profit does not rise without 30 live days, whatever the t', r2['areas']['profit']['score'] == 2.)
r3 = SC.goal_rating(dict(base, live_days=40, t_vs_v7=2.))
check('4d. 40 days and t=2 against V7: profit 10', r3['areas']['profit']['score'] == 10.)
check('4e. each area says what gave its points and, under 8, what would raise it', all(a['parts'] and (a['score'] >= 8 or a['raise_by']) for a in r0['areas'].values()))
eng = open(os.path.join(here, '..', 'app', 'engine.py'), encoding='utf-8').read()
check('4f. the engine: /api/influence and /api/goal, the champion in the core target, the harvest gate, the routes', "('/api/influence',influence_view),('/api/goal',goal_view)" in eng
      and 'ch_=AUTH.champion_target(tg_,loop_exposure)' in eng and 'harvest=auth_harvest(x28_harvest(harvest_inputs(pr)))' in eng and 'routes=auth_routes(b_)' in eng)
pages = {f: open(os.path.join(here, '..', 'app', f), encoding='utf-8').read() for f in ('unified.html', 'scorecard.html', 'ready.html')}
check('4g. the pages: the map on the unified page, the rating on the scorecard and ready pages', "fetch('/api/influence'" in pages['unified.html'] and all("fetch('/api/goal'" in pages[f] for f in ('scorecard.html', 'ready.html')))

# ---- 5. V0.11 (S0-21): the default: the champion the core follows and the factory's experiment are proposals you approve (through the
# governance delay in the engine: tests/test_v011_stage0.py, B6); V8's conservative core, a harvest variant's gate and the allocator's and the
# market state's enforcement stay automatic (they lower risk or only shrink and block entries)
calls5 = []; gates5 = []
routes5 = dict(core_mode=lambda m: calls5.append(('core', m)) or dict(ok=True), experiment=lambda i, b: calls5.append(('exp', i, b)) or dict(ok=True), gates=lambda on: gates5.append(on) or dict(ok=True))
L7, A7 = world(('brain', 'v7v', 'fx_I57de6286', 'hv_h_dir4', 'alloc'), (2.8, 2.6, 2.7, 2.8, 2.5), (80., 40., 40., 40., 40.), limits=None); run(A7, L7, '2026-12-01', routes5)
check('5a. the loop\'s champion is a proposal, not a champion: no core target from it (V0.10: the core followed it at once)',
      A7.A.get('champion') is None and A7.champion_target(.5, lambda f: .8, now=T[0]) is None and (A7.A.get('proposals') or {}).get('follow', {}).get('f') == 'brain', (A7.A.get('champion'), A7.A.get('proposals')))
check('5b. the factory idea\'s experiment is a proposal: none started', not [c for c in calls5 if c[0] == 'exp'] and (A7.A['proposals'].get('experiment') or {}).get('f') == 'fx_I57de6286', calls5)
check('5c. what lowers risk is still automatic: V8\'s conservative core, the harvest variant\'s AND gate, the allocator\'s and the market state\'s enforcement',
      ('core', 'conservative') in calls5 and A7.A.get('hv_variant') == 'hv_h_dir4' and gates5 == [True] and A7.A.get('gates'), (calls5, gates5, A7.A.get('hv_variant')))
r7 = A7.apply('follow', dict(f='brain'), day='2026-12-02'); c7 = A7.champion_target(.5, lambda f: .8, now=T[0])
check('5d. your approval (apply, once the delay has passed): the champion, approved, and the core moves 25% of the way, at most 25% a day (as V0.10)',
      r7['ok'] and A7.A['champion']['approved'] is True and abs(c7['target'] - .575) < 1e-9 and 'follow' not in A7.A['proposals'], (r7, c7))
r8 = A7.apply('experiment', dict(f='fx_I57de6286'), routes=routes5)
check('5e. ...and the experiment, a quarter of the envelope (14$)', r8['ok'] and ('exp', 'I57de6286', 14.) in calls5 and A7.A['experiment']['f'] == 'fx_I57de6286', (r8, calls5))
L7.st['verdicts']['brain']['verdict'] = 'אוסף נתונים'; r9 = A7.apply('follow', dict(f='brain'))
check('5f. an approval of a family that is no longer a candidate when it comes due is refused', not r9['ok'], r9)
L8, A8 = world(limits=None); A8.A['champion'] = dict(f='brain', t=2.8, step=1, since='2026-11-01', off=0); run(A8, L8, '2026-12-01'); c8 = A8.champion_target(.5, lambda f: .8, now=T[0])
check('5g. a champion of V0.10 (no approval) is kept with its target (no jump back to V7), but does not step up without your approval; its next steps are proposed',
      A8.A['champion']['step'] == 1 and c8 is not None and (A8.A.get('proposals') or {}).get('follow', {}).get('f') == 'brain', (A8.A['champion'], c8, A8.A.get('proposals')))
A8.apply('follow', dict(f='brain')); run(A8, L8, '2026-12-02')
check('5h. approved: its steps go on, a week apart', A8.A['champion']['step'] == 2 and A8.A['champion']['approved'] is True, A8.A['champion'])
cnd5 = {'brain': dict(verdict='מועמד לקידום', vs_bench=dict(t=2.8))}
b5 = next(r for r in UNI.influence(LP.FAM, cnd5, dict(on=True, reduce_only=True), part_keys)['rows'] if r['key'] == 'brain')
b6 = next(r for r in UNI.influence(LP.FAM, cnd5, dict(on=True, reduce_only=True, champion=dict(f='brain', approved=True)), part_keys)['rows'] if r['key'] == 'brain')
check('5i. the influence map (engine_safety.authority_reduce_only on): a candidate moves no money until you approve it, and says so; once approved it does (3d is the switch off: V0.10)',
      not b5['moves_money_now'] and 'האישור שלך' in (b5['needs'] or '') and b6['moves_money_now'] and b6['needs'] is None, (b5, b6))
print(f'FAILED {len(fails)}: {fails}' if fails else 'FAILED: 0'); sys.exit(1 if fails else 0)
