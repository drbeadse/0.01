"""9.9.13: track 1 (the autonomy ladder: the loop raises by itself in steps, only inside the envelope and only after the user's phrase)
and track 4 (one board of what every part thinks, contradictions, who was right; the factory's ideas judged by the loop).
No exchange, no internet: the accounts here are stand-ins that record what the loop asked of them."""
import os, sys, time, json, tempfile
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP); sys.path.insert(0, here)
import numpy as np, pandas as pd
import loop as LP, consensus as CN, liveness as LIV
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()

class Bot:
    """What the loop needs of an account: its harvest state and set_harvest, as livebot keeps them."""
    def __init__(self, confirmed=True, mode='shadow', free=1000.):
        self.st = dict(harvest=dict(mode=mode, confirmed=confirmed, budget=0., real=None)); self.last_quote = dict(mid=60000.); self.calls = []; self.free = free
    def set_harvest(self, mode=None, budget=None, confirm=None, **k):
        h = self.st['harvest']; self.calls.append((mode, budget))
        if budget is not None:
            if budget < 12: return dict(ok=False, error='היתרה קטנה ממנה אחת')
            if h.get('real') and h['mode'] in ('real', 'paused'): h['real']['cash'] += budget - h['real']['budget_in']; h['real']['budget_in'] = budget
            h['budget'] = budget
        if mode == 'real':
            if not h.get('confirmed'): return dict(ok=False, error='לא אושר')
            h['real'] = dict(cash=h['budget'], lots=[], budget_in=h['budget'])
        if mode: h['mode'] = mode
        return dict(ok=True)
def mk(route_ok=True):
    home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); clock = [time.mktime((2026, 12, 7, 12, 0, 0, 0, 0, 0))]; told = []
    L = LP.Loop(home, clock=lambda: clock[0], notify=told.append); L.route_check = lambda r: dict(ok=route_ok, why=None if route_ok else 't=1.1 < 2.4'); return L, clock, told
def cand(L, yes=True):
    L.st['verdicts'] = dict(hv_shadow=dict(label='קציר טווח (צל)', route='harvest', verdict='מועמד לקידום' if yes else 'פועל כרגיל', why='t=3.1 על 400 ימים' if yes else 't=1.0'))
PH = LP.ENV_CONFIRM
# ---------------------------------------------------------------- 1. the ladder
L, clock, told = mk(); bots = dict(main=Bot())
check('1a. the rungs: no envelope = 0; envelope on = 1; 2 only with the envelope on AND the autonomy phrase', L.level() == 0 and not L.set_autonomy(2, LP.AUTO_CONFIRM)['ok']
      and L.set_envelope(True, 200, 100, 10, 20, ['harvest'], PH)['ok'] and L.level() == 1 and not L.set_autonomy(2, 'כן')['ok'] and L.level() == 1 and L.set_autonomy(2, LP.AUTO_CONFIRM)['ok'] and L.level() == 2)
cand(L); a = L.decide(bots, '2026-12-07'); h = bots['main'].st['harvest']
check('1b. level 2, a candidate the user approved once: the loop itself puts it in real money at step 1 = 25% of the per-family budget (not all of it)',
      h['mode'] == 'real' and abs(h['real']['budget_in'] - 25.) < 1e-9 and any(x['action'] == 'ladder_up' and x['done'] for x in a) and L.st['autonomy']['steps']['main']['step'] == 1 and not L.st['pending'], [(x['action'], x.get('budget')) for x in a])
a = L.decide(bots, '2026-12-14')
check('1c. a week later: no step yet (14 days at a step first), and the reason is written', abs(h['real']['budget_in'] - 25.) < 1e-9 and any(x['action'] == 'ladder_hold' and '14' in x['text'] for x in a), [x['text'][:70] for x in a])
a = L.decide(bots, '2026-12-21'); s2 = h['real']['budget_in']; a2 = L.decide(bots, '2026-12-28'); a3 = L.decide(bots, '2027-01-04'); s3 = h['real']['budget_in']; a4 = L.decide(bots, '2027-01-18')
check('1d. after 14 days: 50%; 14 more: 100%; then nothing more to raise', abs(s2 - 50.) < 1e-9 and abs(s3 - 100.) < 1e-9 and abs(h['real']['budget_in'] - 100.) < 1e-9 and L.st['autonomy']['steps']['main']['step'] == 3, (s2, s3, h['real']['budget_in']))
# holds
def at_step1(route_ok=True, conf=True):
    L, clock, told = mk(route_ok); b = Bot(confirmed=conf); L.set_envelope(True, 200, 100, 10, 20, ['harvest'], PH); L.set_autonomy(2, LP.AUTO_CONFIRM); cand(L); return L, b
L, b = at_step1(); L.decide(dict(main=b), '2026-12-07'); b.st['harvest']['real']['cash'] = 20.; a = L.decide(dict(main=b), '2026-12-21')
check('1e. the sleeve is below the money put into it: the step is held', abs(b.st['harvest']['real']['budget_in'] - 25.) < 1e-9 and any(x['action'] == 'ladder_hold' and 'פחות מ' in x['text'] for x in a), [x['text'][:80] for x in a])
L, b = at_step1(); L.decide(dict(main=b), '2026-12-07'); L.route_check = lambda r: dict(ok=False, why='t=1.1 < 2.4'); a = L.decide(dict(main=b), '2026-12-21')
check('1f. the route\'s own test does not hold today: the step is held', abs(b.st['harvest']['real']['budget_in'] - 25.) < 1e-9 and any('מבחן המסלול' in x['text'] for x in a))
L, b = at_step1(route_ok=False); a = L.decide(dict(main=b), '2026-12-07')
check('1g. ... and the first step is not taken at all while that test fails, or with no way to recompute it', b.st['harvest']['mode'] == 'shadow' and any(x['action'] == 'blocked_test' for x in a))
L, b = at_step1(); L.route_check = None; a = L.decide(dict(main=b), '2026-12-07'); g2 = b.st['harvest']['mode'] == 'shadow'
L, b = at_step1(conf=False); a = L.decide(dict(main=b), '2026-12-07')
check('1h. the ladder never opens a route the user did not approve once with its own phrase, and never raises blind', g2 and b.st['harvest']['mode'] == 'shadow' and not b.calls and any('לא אושר' in x['text'] for x in a))
L, b = at_step1(); b.st['harvest']['mode'] = 'off'; a = L.decide(dict(main=b), '2026-12-07')
check('1i. a route the user switched off stays off', b.st['harvest']['mode'] == 'off' and not b.calls and any(x['action'] == 'left_as_user_set' for x in a))
L, b = at_step1(); L.decide(dict(main=b), '2026-12-07'); cand(L, False); a1 = L.decide(dict(main=b), '2026-12-14'); m1 = b.st['harvest']['mode']; a2 = L.decide(dict(main=b), '2026-12-21')
check('1j. no longer a candidate: one week = hold, two weeks in a row = the ladder pauses the route (lots keep their sells; nothing is sold)',
      m1 == 'real' and b.st['harvest']['mode'] == 'paused' and any(x['action'] == 'ladder_paused' and x['done'] for x in a2) and 'main' not in L.st['autonomy']['steps'] and ('real', None) not in b.calls[1:], (m1, b.st['harvest']['mode'], b.calls))
L, b = at_step1(); L.decide(dict(main=b), '2026-12-07'); L.st['verdicts']['hv_real'] = dict(route='harvest', verdict='פועל כרגיל', limits=dict(breach=True, why='ירידה 25% מהשיא')); a = L.decide(dict(main=b), '2026-12-21')
check('1k. the envelope\'s limit is breached: no step up', abs(b.st['harvest']['real']['budget_in'] - 25.) < 1e-9 and any('גבול המעטפת' in x['text'] for x in a))
L, b = at_step1(); L.set_envelope(True, 48, 100, 10, 20, ['harvest'], PH); L.set_autonomy(2, LP.AUTO_CONFIRM); cand(L)
for d_ in ('2026-12-07', '2026-12-21', '2027-01-04', '2027-01-18'): L.decide(dict(main=b), d_)
check('1l. the envelope\'s total is the ceiling for every step (48$ in all: 12, 24, 48 and no more)', abs(b.st['harvest']['real']['budget_in'] - 48.) < 1e-9 and [c[1] for c in b.calls] == [12., 24., 48.], (b.st['harvest']['real']['budget_in'], b.calls))
L, b = at_step1(); L.set_envelope(False); lv0 = L.level(); L.set_envelope(True, 200, 100, 10, 20, ['harvest'], PH); a = L.decide(dict(main=b), '2026-12-07')
check('1m. turning the envelope off takes the level back to 0, and turning it on again does not bring level 2 back: the promotion waits for the phrase as before',
      lv0 == 0 and L.level() == 1 and b.st['harvest']['mode'] == 'shadow' and any(x['action'] == 'pending_promote' for x in a), [x['action'] for x in a])
Lo, _, _ = mk(); Lo.cfg['ladder'] = False; Lo.set_envelope(True, 200, 100, 10, 20, ['harvest'], PH)
check('1n. research_safety.loop.ladder off: level 2 cannot be chosen', not Lo.set_autonomy(2, LP.AUTO_CONFIRM)['ok'] and Lo.level() == 1)
v = L.view()['autonomy']
check('1o. the page shows the rung, the phrase and the steps, and has the control', v.get('now') == 1 and v.get('phrase') == LP.AUTO_CONFIRM and 'autoSet(2)' in src('loop.html') and "/api/loop/autonomy" in src('engine.py'))

# ---------------------------------------------------------------- 2. the factory's ideas are families of the loop
L, clock, told = mk(); rng = np.random.default_rng(3); N = 100; days = pd.date_range('2026-06-01', periods=N, freq='D'); rb = rng.normal(0, .01, N); bench = 1000 * np.cumprod(1 + rb)
okf = 1000 * np.cumprod(1 + rb + .002 + rng.normal(0, .003, N))
r1 = L.register('fx_I1', 'מפעל: מגמה 100', 'מפעל: עבר', True, route='experiment'); r2 = L.register('fx_I2', 'מפעל: פריצה', 'מפעל: חדר המתנה', False); r3 = L.register('v7', 'x', 'x', True)
for i in range(70): L.record(str(days[i].date()), dict(v7=float(bench[i]), fx_I1=float(okf[i]), fx_I2=float(okf[i])))
v = L.evaluate(); a = L.decide({}, str(days[69].date())); a_again = L.decide({}, str(days[69].date()))
check('2a. an idea registered at run time is judged by the same rule; only keys that start with fx_ can be registered (the fixed families cannot be overwritten)',
      r1 and r2 and not r3 and v['fx_I1']['label'] == 'מפעל: מגמה 100' and v['fx_I1']['verdict'] == 'מועמד לקידום' and v['fx_I2']['verdict'] == 'פספוס לחקירה', (v['fx_I1']['verdict'], v['fx_I2']['verdict']))
check('2b. a candidate idea becomes a proposal for a small-money experiment (never money by itself), once a day', sum(1 for x in a if x['action'] == 'propose_experiment') == 1 and not any(x['action'] == 'propose_experiment' for x in a_again) and not any(x.get('done') for x in a))
L2 = LP.Loop(L.home)
check('2c. the registration survives a restart', L2.meta('fx_I1')['route'] == 'experiment' and L2.meta('nope')['label'] == 'nope')
eng = src('engine.py')
check('2d. the engine: every factory idea with a paper value is recorded; an idea that failed but is ahead of V7 goes back to the factory\'s test queue; its seed is its own rule on the daily closes',
      "LOOP.register(k_,'מפעל: '" in eng and "fac().trigger(k_[3:]" in eng and "HNS.run(FAC.TEMPLATES[i_['template']]['fn'](cl_,**i_['params']),cl_)" in eng and "f_.startswith('fx_')" in eng)

# ---------------------------------------------------------------- 3. one board, contradictions, who was right
check('3a. the lean of each kind of view', [CN.lean('prob', .58, .52), CN.lean('prob', .53, .52), CN.lean('prob', .40, .52), CN.lean('exposure', .5), CN.lean('exposure', .25), CN.lean('exposure', 0.), CN.lean('plan', True), CN.lean('plan', False), CN.lean('prob', 'x')]
      == [1, 0, -1, 1, 0, -1, 1, 0, None])
S_ = [dict(src='v7', label='V7', kind='exposure', h=720, value=.5), dict(src='comb30', label='משולב 30', kind='prob', h=720, value=.40, base=.55), dict(src='comb7', label='משולב 7', kind='prob', h=168, value=.60, base=.54),
      dict(src='p9', label='4 שעות', kind='prob', h=4, value=.45, base=.5), dict(src='brain', label='מוח רציף', kind='plan', h=4, value=True), dict(src='bad', kind='prob', h=4, value=None)]
B = CN.build(S_, px=60000., now=1000.)
check('3b. a contradiction is two opposite leans inside the same horizon group; different horizons may differ', B['n'] == 5 and {c['group'] for c in B['contradictions']} == {'long', 'short'} and B['groups']['week']['lean'] == 1
      and CN.digest(B)['groups'] == dict(short=0, week=1, long=0) and len(CN.digest(B)['contradictions']) == 2, B['contradictions'])
home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); now = [1000.]; G = CN.Log(home, clock=lambda: now[0])
a1 = G.add(B, '2026-12-02'); a2 = G.add(B, '2026-12-02'); now[0] = 1000. + 25 * 3600; g1 = G.grade(lambda t: 61000.); rec = {r['src']: r for r in G.record()}
check('3c. one row a day; after a day the short group is graded: the price rose 1.7%, so the part that leaned up was right and won the contradiction, the part that leaned down lost it',
      a1 and not a2 and g1 == 1 and rec['brain']['right'] == 1 and rec['brain']['contra_won'] == 1 and rec['p9']['wrong'] == 1 and rec['p9']['contra_won'] == 0 and 'v7' not in rec, rec)
now[0] = 1000. + 31 * 86400; g2 = G.grade(lambda t: 60100. if t > 1000. + 20 * 86400 else 61000.); rec = {r['src']: r for r in G.record()}
check('3d. a move smaller than the cost of acting (0.5%) makes a lean neither right nor wrong; few cases are marked as too few', g2 == 2 and rec['v7']['n'] == 1 and rec['v7']['right'] == 0 and rec['v7']['wrong'] == 0 and rec['v7']['note'], rec.get('v7'))
check('3e. the price is asked only for a time that passed (no grade from a price that is not known yet)', CN.Log(tempfile.mkdtemp() + '/x', clock=lambda: 0).grade(lambda t: 1.) == 0 and G.grade(lambda t: None) == 0)
check('3f. the board goes to the decision record, to the brains\' context, to the learning page and to the export; it is written once a day and its liveness is watched',
      "consensus=CNS.digest(CNB.get('board'))" in eng and 'return dict(consensus=cn_,market=mk' in eng and "ex['consensus']=consensus_view()" in eng and "/api/consensus" in eng and 'consensus_daily(day)' in eng
      and 'cntb' in src('learning.html') and any(p[0] == 'consensus' for p in LIV.PARTS))
cx = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8'))
check('4. the switches are in config.example.json, on, and explained', cx['research_safety']['loop'].get('ladder') is True and cx['research_safety']['loop'].get('factory_families') is True and cx['engine_safety'].get('consensus') is True
      and all(k in cx.get('_doc_9.9.13', {}) for k in ('research_safety.loop.ladder', 'research_safety.loop.factory_families', 'engine_safety.consensus')))
print('ALL PASS' if not fails else f'FAILED: {len(fails)}: ' + ' | '.join(fails))
sys.exit(1 if fails else 0)
