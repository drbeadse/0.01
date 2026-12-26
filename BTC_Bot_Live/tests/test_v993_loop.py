"""9.9.3 batch C4 (audit v3 K3/K4, v2 N5): the closed loop's envelope and its candidate rule.
Each scenario first reproduces what the audit showed with research_safety.loop all off (the 9.9.2 loop, the stub accounts of
audit_v991/evidence/deep/G2-G2-lab-and-loop-promotion/s15_loopenv.py), then the fixed behaviour with the defaults."""
import sys, os, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))
import numpy as np, pandas as pd
import loop as LP, registry as REG, livebot as LB
fails = []
def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name, '' if cond else info); (None if cond else fails.append(name))

class Bot:
    """What decide()/accept() read and call on a LiveBot: st['harvest'] and set_harvest (livebot.py set_harvest)."""
    def __init__(s, mode, confirmed=True, budget_in=None):
        s.st = {'harvest': dict(mode=mode, confirmed=confirmed, stop_buys=None)}; s.calls = []
        if budget_in: s.st['harvest']['real'] = dict(budget_in=budget_in); s.st['harvest']['budget'] = budget_in
    def set_harvest(s, mode=None, budget=None, confirm=None, **k):
        h = s.st['harvest']
        if mode == 'real' and not h.get('confirmed'):
            if confirm != LB.HV_CONFIRM: return dict(ok=False, error='need phrase')
            h['confirmed'] = True
        s.calls.append((mode, budget)); h['mode'] = mode
        if mode == 'real': h['stop_buys'] = None; h['real'] = dict(budget_in=budget); h['budget'] = budget
        return dict(ok=True)

CLK = [pd.Timestamp('2026-03-02 12:00', tz='UTC').timestamp()]
def mk(cfg=None, env=(500, 200, 50, 10)):
    d = tempfile.mkdtemp(); os.makedirs(d + '/state', exist_ok=True); L = LP.Loop(d, clock=lambda: CLK[0], cfg=cfg)
    if env: L.set_envelope(True, *env, ['harvest'], LP.ENV_CONFIRM)
    return L

def feed(L, n=70, edge=0., seed=1, bench_noise=.03, own=.01):
    """n days: v7 a random walk, v6c the same; hv_shadow = v7 times its own noise plus `edge` a day (zero edge = no edge)."""
    rng = np.random.default_rng(seed); days = pd.date_range(pd.Timestamp(CLK[0], unit='s').normalize() - pd.Timedelta(days=n - 1), periods=n, freq='D')
    v7 = 1000 * np.cumprod(1 + rng.normal(.001, bench_noise, n)); hv = v7 * np.cumprod(1 + rng.normal(edge, own, n)) if own else v7 * np.cumprod(np.full(n, 1 + edge))
    for d, a, b in zip(days, hv, v7): L.record(str(d.date()), {'hv_shadow': float(a), 'v6c': float(b), 'v7': float(b)})
    return str(days[-1].date())

# ---- A/B: the user's OFF and PAUSE (K3)
for mode in ('off', 'paused'):
    L = mk(LP.SAFE_OFF); day = feed(L, 40, 0., own=0); L.evaluate(); b = Bot(mode); L.decide({'main': b}, day)
    check(f'9.9.2 reproduced: harvest switched {mode.upper()} by the user goes back to real money on Monday', b.calls and b.calls[0][0] == 'real' and b.st['harvest']['mode'] == 'real', b.calls)
    L = mk(); day = feed(L, 70, .004); L.evaluate(); b = Bot(mode); acts = L.decide({'main': b}, day)
    check(f'9.9.3: a route the user set {mode.upper()} is never switched or proposed by the loop', b.calls == [] and not L.st['pending'] and any(a['action'] == 'left_as_user_set' for a in acts), (b.calls, acts))

# ---- C: total_usd across accounts (K3)
L = mk(LP.SAFE_OFF, env=(200, 200, 50, 10)); day = feed(L, 40, 0., own=0); L.evaluate(); bots = {k: Bot('shadow') for k in ('main', 'b', 'c')}; L.decide(bots, day)
tot = sum(bud for b in bots.values() for m_, bud in b.calls if m_ == 'real')
check('9.9.2 reproduced: three accounts get 600$ of real harvest under an envelope of total_usd 200$', tot == 600, tot)
L = mk(env=(200, 150, 50, 10)); day = feed(L, 70, .004); L.evaluate(); bots = {k: Bot('shadow') for k in ('main', 'b', 'c')}; acts = L.decide(bots, day)
pend = [p for p in L.st['pending'].values() if p['state'] == 'waiting']
check('9.9.3: the proposals of one Monday share total_usd (150$ + 50$, the third gets nothing)', sorted(round(p['budget']) for p in pend) == [50, 150] and all(b.calls == [] for b in bots.values()), (pend, acts))
L.route_check = lambda r: dict(ok=True, why='test'); okc = 0
for p in sorted(pend, key=lambda p: -p['budget']):
    r = L.accept(p['id'], LP.ENV_CONFIRM, bots); okc += bool(r.get('ok'))
tot = sum(bud for b in bots.values() for m_, bud in b.calls if m_ == 'real')
check('9.9.3: accepted one by one, the real budget of all accounts stays inside total_usd', okc == 2 and tot <= 200 + 1e-9, (okc, tot))
L2_ = mk(env=(200, 200, 50, 10)); day = feed(L2_, 70, .004); L2_.evaluate(); bots = {'main': Bot('real', budget_in=150.), 'b': Bot('shadow')}; L2_.decide(bots, day)
p_ = next(iter(L2_.st['pending'].values()), None)
check('9.9.3: money already in real harvest in another account is taken off the offer (200 - 150 = 50$)', p_ is not None and round(p_['budget']) == 50 and p_['account'] == 'b', p_)

# ---- D: the envelope's loss limits (N5/K3)
L = mk(LP.SAFE_OFF, env=(500, 200, 1, .1)); day = feed(L, 40, 0., own=0); V = L.evaluate(); b = Bot('shadow'); L.decide({'main': b}, day)
check('9.9.2 reproduced: with max_day_loss 1$ and max_dd 0.1% the loop still promotes (the limits are never read)', b.calls and b.calls[0][0] == 'real', b.calls)
L = mk(env=(500, 200, 5, 10)); day = feed(L, 70, .004)
d0 = str((pd.Timestamp(day) - pd.Timedelta(days=1)).date())
L.evaluate(books={'main': dict(value=200., budget_in=200.)}, day=d0)
V = L.evaluate(books={'main': dict(value=180., budget_in=200.)}, day=day)
check('9.9.3: a day loss of 20$ over the 5$ limit is a breach, measured on the real sleeves', V['hv_real']['limits']['breach'] and V['hv_real']['verdict'] == 'להשהות' and '20.00$' in V['hv_real']['why'], V.get('hv_real'))
br = Bot('real', budget_in=200.); bs = Bot('shadow'); acts = L.decide({'main': br, 'b': bs}, day)
check('9.9.3: inside the envelope the breach pauses the real route and blocks the promotion of another account', br.calls == [('paused', None)] and bs.calls == [] and any(a['action'] == 'blocked_limits' for a in acts), (br.calls, bs.calls, acts))
L = mk(env=(500, 200, 0, 10)); day = feed(L, 70, .004)
V = L.evaluate(books={'main': dict(value=200., budget_in=200.)}, day=str((pd.Timestamp(day) - pd.Timedelta(days=2)).date()))
V = L.evaluate(books={'main': dict(value=300., budget_in=300.)}, day=str((pd.Timestamp(day) - pd.Timedelta(days=1)).date()))
V = L.evaluate(books={'main': dict(value=285., budget_in=300.)}, day=day)
check('9.9.3: a budget raise is a flow, not a gain; then 15$ down from 300$ is a 5% drawdown, under the 10% limit', abs(V['hv_real']['limits']['dd_pct'] - 5.) < 1e-6 and not V['hv_real']['limits']['breach'], V['hv_real']['limits'])
V = L.evaluate(books={'main': dict(value=255., budget_in=300.)}, day=str((pd.Timestamp(day) + pd.Timedelta(days=1)).date()))
check('9.9.3: 15% below the peak breaks the 10% drawdown limit', V['hv_real']['limits']['breach'] and 'ירידה' in V['hv_real']['limits']['why'], V['hv_real']['limits'])

# ---- E: promotion needs the phrase again and the route's test recomputed (K3, K6)
L = mk(); day = feed(L, 70, .004); L.evaluate(); b = Bot('shadow'); acts = L.decide({'main': b}, day)
pid = next(iter(L.st['pending']), None)
check('9.9.3: inside the envelope a candidate is a pending proposal, no money moves on Monday', pid and b.calls == [] and any(a['action'] == 'pending_promote' for a in acts), acts)
r = L.accept(pid, 'כן', {'main': b}); check('9.9.3: accept without the phrase is refused', not r['ok'] and b.calls == [], r)
r = L.accept(pid, LP.ENV_CONFIRM, {'main': b}); check('9.9.3: without a recheck of the route there is no promotion', not r['ok'] and 'בדיקה מחדש' in r['error'], r)
L.route_check = lambda route: (lambda x: dict(ok=x.get('passed') is True, why=x.get('why')))(REG.recheck('R3', 65059.))
r = L.accept(pid, LP.ENV_CONFIRM, {'main': b}); check('9.9.3: R3 recomputed at 65,059$ fails (t 1.85 < 2.4): the promotion is refused', not r['ok'] and 't=1.8' in r['error'] and b.calls == [], r)
L.route_check = lambda route: (lambda x: dict(ok=x.get('passed') is True, why=x.get('why')))(REG.recheck('R3', 75580.))
r = L.accept(pid, LB.HV_CONFIRM, {'main': b}); check('9.9.3: with the harvest phrase and R3 holding at the price, it moves to real with the envelope budget', r['ok'] and b.calls == [('real', 200.)] and L.st['pending'][pid]['state'] == 'accepted', (r, b.calls))
r = L.accept(pid, LB.HV_CONFIRM, {'main': b}); check('9.9.3: a proposal is accepted once', not r['ok'], r)
bu = Bot('shadow', confirmed=False); L3 = mk(); day = feed(L3, 70, .004); L3.evaluate(); L3.decide({'main': bu}, day); L3.route_check = lambda r_: dict(ok=True)
pid3 = next(iter(L3.st['pending'])); r = L3.accept(pid3, LP.ENV_CONFIRM, {'main': bu})
check('9.9.3: a route whose own phrase was never typed is not opened by the envelope phrase', not r['ok'] and bu.calls == [], r)
r = L3.accept(pid3, LB.HV_CONFIRM, {'main': bu}); check('9.9.3: ... and is opened with its own phrase', r['ok'] and bu.calls == [('real', 200.)], r)
CLK[0] += 20 * 86400; L4 = mk(); day = feed(L4, 70, .004); L4.evaluate(); b4 = Bot('shadow'); L4.decide({'main': b4}, day); p4 = next(iter(L4.st['pending']))
CLK[0] += 15 * 86400; L4.decide({}, str(pd.Timestamp(CLK[0], unit='s').date())); L4.route_check = lambda r_: dict(ok=True)
check('9.9.3: a proposal not answered in 14 days expires', L4.st['pending'][p4]['state'] == 'expired' and not L4.accept(p4, LP.ENV_CONFIRM, {'main': b4})['ok'])
CLK[0] -= 35 * 86400

# ---- F: 'proven unprofitable' with the open lots marked to market (K3)
closed = [dict(t='2026-02-20 10:00', pnl=.02)] * 5; opn = [dict(open=True, pnl=-.25)] * 20
L = mk(LP.SAFE_OFF); feed(L, 40, 0.); V = L.evaluate(harvest_lots=closed + opn)
check('9.9.2 reproduced: 20 lots open at -25% and only winners closed: never "proven unprofitable"', V['hv_real']['verdict'] == 'פועל כרגיל', V['hv_real'])
L = mk(); feed(L, 70, 0.); V = L.evaluate(harvest_lots=closed + opn)
check('9.9.3: the same ladder marked to market is paused (mean -19% over 25 lots)', V['hv_real']['verdict'] == 'להשהות' and V['hv_real']['open_lots'] == 20, V['hv_real'])
V = L.evaluate(harvest_lots=closed + [dict(open=True, pnl=-.01)] * 3); check('9.9.3: fewer than 20 lots is not a proof', V['hv_real']['verdict'] == 'פועל כרגיל', V['hv_real'])

# ---- G: the candidate rule (K4): against V7, t >= 2 over >= 56 days
R1 = []; R2 = []
for sd in range(200):
    a = mk(LP.SAFE_OFF, env=None); feed(a, 40, 0., seed=sd); R1.append(a.evaluate()['hv_shadow']['verdict'] == 'מועמד לקידום')
    b_ = mk(env=None); feed(b_, 70, 0., seed=sd); R2.append(b_.evaluate()['hv_shadow']['verdict'] == 'מועמד לקידום')
check(f'9.9.2 reproduced: a family with no edge is a candidate most of the time under L1 ({np.mean(R1)*100:.0f}% of 200)', np.mean(R1) > .3, np.mean(R1))
check(f'9.9.3: under L2 a family with no edge is a candidate at about the one-sided 2-sigma rate ({np.mean(R2)*100:.1f}% of 200)', np.mean(R2) <= .06, np.mean(R2))
L = mk(env=None); feed(L, 40, .004); V = L.evaluate()
check('9.9.3: fewer than 56 days against V7: still collecting', V['hv_shadow']['verdict'] == 'אוסף נתונים' and '56' in V['hv_shadow']['why'], V['hv_shadow'])
L = mk(env=None); feed(L, 70, .004); V = L.evaluate()
check('9.9.3: a real edge (0.4% a day over 70 days) is a candidate, judged against V7', V['hv_shadow']['verdict'] == 'מועמד לקידום' and V['hv_shadow']['vs_bench']['t'] >= 2 and 'V7' in V['hv_shadow']['why'], V['hv_shadow'])
check('9.9.3: the rules are version L2 and are what the page shows', L.view()['rules']['version'] in ('L2', 'L3') and L.st['rules']['bench'] == 'v7')

# ---- H: 'passed its test' recomputed (K6: no hard-coded passed=True decides)
L = mk(env=None); feed(L, 70, .004); L.test_check = lambda tid: REG.recheck(tid, 65059.); V = L.evaluate()
check('9.9.3: with R3 failing on today\'s price, the harvest shadow is not a candidate', V['hv_shadow']['passed_test'] is False and V['hv_shadow']['verdict'] != 'מועמד לקידום' and V['hv_shadow']['test_now']['id'] == 'R3', V['hv_shadow'])
L.test_check = lambda tid: REG.recheck(tid, 75580.); V = L.evaluate()
check('9.9.3: with R3 holding at the price, it is', V['hv_shadow']['passed_test'] is True and V['hv_shadow']['verdict'] == 'מועמד לקידום', V['hv_shadow'])

L.st['verdicts']['hv_shadow']['degraded'] = True
check('9.9.3: a family the daily decay watch marked is shown "degraded" on the page', next(f for f in L.view()['families'] if f['key'] == 'hv_shadow')['degraded'] is True)

# ---- I: the engine's wiring
here = os.path.dirname(os.path.abspath(__file__)); es = open(os.path.join(here, '..', 'app', 'engine.py'), encoding='utf-8').read()
check('engine: the loop gets research_safety.loop, the recheck and the route check; accept/reject routes; open lots and books in loop_job',
      "cfg=RSF('loop')" in es and 'LOOP.test_check=' in es and 'LOOP.route_check=' in es and "'/api/loop/accept'" in es and "'/api/loop/reject'" in es
      and 'hv_lots+=[dict(open=True' in es and 'books=hv_books,day=day' in es)
pg = open(os.path.join(here, '..', 'app', 'loop.html'), encoding='utf-8').read()
check('loop page: pending proposals with the phrase box, the limits line, the degraded mark', "'/api/loop/accept'" in pg and "id=\"pend\"" in pg and "$('lim')" in pg and 'x.degraded' in pg)
check('engine: the decay message is sent once when an alarm starts', "k_ not in was_" in es)
print('passed all' if not fails else f'FAILED {len(fails)}: {fails}')
sys.exit(1 if fails else 0)
