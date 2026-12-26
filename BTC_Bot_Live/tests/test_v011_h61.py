"""V0.11 stage 1, batch H61 (the owner's decision, task 61): the harvest's R3 test gate measured on paper (app/hvgate.py).
H61-1  the gate ledger (live.safety.hv_gate_ledger, on): while the R3 recheck fails and holds the real ladder's buys, a paper twin of the real
       ladder buys on live prices with the measured fill model; each lot it buys is a skipped buy, written once to the block ledger
       (code hv_test_would, registered in gapaudit.GATES and priced by the gap audit's ledger); the panel shows how many, their dollars,
       what they are worth now, and the next level if the test passes. The episode is kept when the test passes again. On the replay venue
       the twin's skipped buys are the buys the real ladder makes on the same day with the gate open (the same levels, the same count).
H61-2  the buying shadow (live.safety.hv_buy_shadow, shadow): the paper ladders 'gated' and 'buy' start together on the same prices and fill
       model; the measured fill model (the account's measured maker/taker fees, the trade-through widened by the tape's fill audit); rule
       G1 judges 'buy' against 'gated' only on the loop's fixed evaluation dates (once per date), needs 7 closed days, and a gate that costs
       money becomes a proposal for the owner, sent once and never applied. The engine records the families and shows the proposals.
H61-3  the softened gate (live.safety.hv_soft_gate, shadow): a quarter lot while R3 fails with t above -1.96, none at or under it; a quarter
       under the exchange minimum is raised to it (never above a full lot); counted in the trial register; 'on' is not a value.
Off-equivalence and shadow-equivalence (rules 0.3-1 and 0.3-2): with every H61 switch on, the real orders and the books are identical to
every switch off, under halt_mode warn, entry and stop, with the core trading and the harvest's real lots selling; with them off no H61 state
is written at all. Each check fails on the stage-0 code (the module, the switches, the paper state, the records, the code or the panel do not
exist there) and passes on the change. Throwaway folders, the in-process paper venue, the replay venue and mock amounts only."""
import os, sys, json, time, copy, re, random, traceback, tempfile, shutil, subprocess
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'
import hx993 as HX
from hx993 import Env
import eng993 as EG
from eng993 import check
import livebot as LB, harvest as HV, gapaudit as GA, loop as LP, policy as PL, unified as UNI, replayvenue as RV, trials as TRLM, costs as CO
try: import hvgate as HVG
except ImportError: HVG = None
import numpy as np, pandas as pd

OFF = dict(hv_gate_ledger=False, hv_buy_shadow='off', hv_soft_gate='off')


def sect(name, fn):
    try: fn()
    except Exception: check(name + ' (ran without an error)', False, traceback.format_exc()[-1500:])


def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()
def near(a, b, tol=1e-6): return a is not None and b is not None and abs(float(a) - float(b)) <= tol


def failing(t=.02): return lambda tid: dict(passed=False, why=f't={t} < 2.4', t=t)
def passing(): return lambda tid: dict(passed=True, why='', t=3.)


def hv_env(safety=None, budget=100., usd=300., px=70000., test=None, core_target=None, vol=.02, shadow_budget=None):
    """the harness's live account with a real harvest; test: the R3 recheck the engine would give (passing by default)"""
    E = Env(usd=usd, px=px, safety=safety, core_target=core_target); b = E.bot
    E.plan['harvest'] = dict(vol=vol, gate=True, k=1., m=2., widen=1.)
    if shadow_budget: b.set_harvest(shadow_budget=shadow_budget)
    b.test_check = test or passing(); E.harvest_on(budget); E.step(2); return E


def walk(E, prices, n=1):
    for p in prices: E.P[0] = p; E.step(n)


def blocks(b, code=None):
    d = os.path.join(b.dir, 'blocks'); out = []
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        out += [json.loads(x) for x in open(os.path.join(d, f), encoding='utf-8') if x.strip()]
    return [r for r in out if code is None or r.get('code') == code]


def G(b): return (b.st.get('harvest') or {}).get('gate') or {}


PATH = [69500., 69000., 68700., 68560., 68300., 68000., 67600., 67300., 67150., 67100.]      # through 68,600 (maker) and 67,228 (maker)


# ================================================================ H61-1: the gate ledger
def l1_ledger():
    E = hv_env(test=failing()); b = E.bot; n_orders0 = len(E.hv_orders())
    walk(E, PATH)
    g = G(b); Ep = g.get('episode') or {}; S = Ep.get('skipped') or []
    check('L1a. the R3 recheck fails: the real ladder places no buy (stage 0), and from the moment the gate closed a paper twin of the real ladder '
          'buys at its levels on live prices (68,600 and 67,228 here, as resting buys at the maker fee)', len(E.hv_orders()) == n_orders0 == 0 and b.st['harvest'].get('no_buy_code') == 'hv_test_fail'
          and len(S) == 2 and near(S[0]['lv'], 68600., .01) and near(S[1]['lv'], 68600. * .98, .5) and all(r['how'] == 'maker' for r in S) and near(S[0]['px'], 68600., .01), (E.hv_orders(), S))
    W = blocks(b, 'hv_test_would')
    check('L1b. each skipped buy is written once to the block ledger as a what-would-have-happened record: code hv_test_would, the harvest, a buy, '
          'its dollars and its fill price, the lot and the episode; not a heartbeat', len(W) == 2 and all(not r.get('hb') for r in W) and [r['lot'] for r in W] == [S[0]['id'], S[1]['id']]
          and all(near(r['want_usd'], x['usd'], .006) and near(r['px_fill'], x['px'], .01) and r['sleeve'] == 'harvest' and r['side'] == 'buy' and r['episode'] == Ep['since'] for r, x in zip(W, S)), W)
    v = b.hv_view(b.last_quote); L = (v.get('gate') or {}).get('ledger') or {}; px = b.last_quote['mid']; mk = g['fills']['maker']
    w_ = sum(x['q'] * px * (1 - mk) for x in S); u_ = sum(x['usd'] for x in S)
    check('L2. the panel: how many buys were skipped since the gate closed, their dollars, what they are worth now (open lots at the price now '
          'less the maker fee) and the profit', L.get('n') == 2 and near(L.get('usd'), u_, .01) and near(L.get('worth'), w_, .01) and near(L.get('pnl_usd'), w_ - u_, .011)
          and L.get('since') == Ep['since'] and L.get('open') == 2 and len(L.get('rows') or []) == 2, (L, w_, u_))
    R = v.get('real') or {}; N = (v.get('gate') or {}).get('next_if_pass') or {}
    check('L3. "the next buy if the test passes": the real ladder\'s own next level and lot (the panel\'s numbers, not the twin\'s), and the '
          'KPI line of the page says it', N.get('level') is not None and N.get('level') == R.get('next_level') and N.get('size') == R.get('next_size') and near(N['level'], 68600., .1)
          and 'hvNextIf(H)' in src('live.html') and "' · אם המבחן יעבור: '" in src('live.html'), (N, R.get('next_level')))
    b.test_check = passing(); walk(E, [67100., 67100., 67100.])
    g = G(b); eps = g.get('episodes') or []
    check('L4. the test passes again: the real ladder buys again by itself, and then the episode ends and is kept (since, until, how many, the '
          'dollars, the worth then; fix round: not at the first step the test passes, see test_v011_h61_fix.py), and the harvest\'s event says so', not g.get('episode') and len(eps) == 1 and eps[0]['n'] == 2 and near(eps[0]['usd'], u_, .01) and eps[0]['worth'] is not None
          and any('שער המבחן R3 נפתח' in e['text'] for e in b.st['harvest']['events'][-4:]) and len([o for o in E.hv_orders() if o[1] == 'buy']) >= 1, (eps, E.hv_orders()))


def l5_close():
    E = hv_env(test=failing()); b = E.bot
    walk(E, PATH[:5])                                 # one skipped lot at 68,600 (target 68,600 x 1.04 = 71,344)
    S = G(b)['episode']['skipped']; tp = S[0]['tp']
    walk(E, [70000., 71000., tp + 100.])
    g = G(b); S = g['episode']['skipped']; L = b.hv_view(b.last_quote)['gate']['ledger']; mk = g['fills']['maker']
    check('L5. a skipped lot whose target the price later trades through is closed in the ledger at its target (less the maker fee), and its '
          'worth is what that sale got', len(S) == 1 and S[0].get('got') is not None and near(S[0]['got'], S[0]['q'] * tp * (1 - mk), .001) and L['closed'] == 1 and L['open'] == 0
          and near(L['worth'], S[0]['got'], .01) and L['pnl_usd'] > 0, (S, L))


def l6_gap():
    check('L6a. the code is registered (the gap registry, gapaudit.GATES), not relaxable by a lesson, a rule-layer block', 'hv_test_would' in GA.GATES and not GA.GATES['hv_test_would']['relax']
          and GA.GATES['hv_test_would']['layer'] == 'rule' and 'hv_test_would' not in GA.RELAXABLE)
    BASE = 29_000_000; n = 1300; c = 100. * np.cumprod(np.r_[1., np.full(n - 1, 1.00003)]); o = np.r_[100., c[:-1]]
    M = dict(em=BASE + np.arange(n, dtype=np.int64), o=o, h=np.maximum(o, c) * 1.001, l=np.minimum(o, c), c=c)
    sec = lambda i: (BASE + i) * 60. + 30.
    BL = [dict(t=sec(i), acct='main', mode='live', cycle='', sleeve='harvest', side='buy', code='hv_test_would', want_usd=20., got_usd=0., px=100., text='', lot=k) for k, i in enumerate((100, 200, 300))]
    LG = GA.ledger(BL, M, CO.Costs(), None, ref_usd=100., min_n=30, sleeve_tf=dict(core='1h', bid='1h', swing='1h', harvest='1h', lab='1h'))
    r = next((x for x in LG['rows'] if x['code'] == 'hv_test_would'), None)
    check('L6b. the gap audit prices the skipped buys like every gate (what each would have done from the minutes after it, on its own dollars): '
          'its row has the three records, graded, with the dollars kept back and its worth', r is not None and r['blocks'] == 3 and r['graded'] == 3 and near(r['usd_kept_back'], 60., .01)
          and r['value_usd'] is not None and r['n_indep'] == 3, r)
    gr = HVG.gap_rows(dict(at='x', days=30, ledger=dict(rows=LG['rows'] + [dict(code='hv_test_fail', he='y', blocks=1)])))
    check('L6c. the panel takes the gap audit\'s two rows of the R3 gate (its blocks and its skipped buys), nothing else', sorted(x['code'] for x in gr['rows']) == ['hv_test_fail', 'hv_test_would'], gr)


def l7_off():
    E = hv_env(safety=OFF, test=failing()); b = E.bot; walk(E, PATH)
    v = b.hv_view(b.last_quote)
    check('L7. every H61 switch off: no paper twin, no paper ladders, no record and no panel part (the state and the view of stage 0)',
          'gate' not in b.st['harvest'] and not blocks(b, 'hv_test_would') and 'gate' not in v and b.st['harvest'].get('no_buy_code') == 'hv_test_fail', list(b.st['harvest']))
    E2 = hv_env(safety=dict(hv_test_gate=False), test=failing()); b2 = E2.bot; walk(E2, PATH[:5])
    check('L7b. the R3 gate itself off (live.safety.hv_test_gate): the real ladder buys and there is no gate episode (nothing was skipped)',
          not G(b2).get('episode') and len([o for o in E2.hv_orders() if o[1] == 'buy']) >= 1, (G(b2).get('episode'), E2.hv_orders()))


def l9_key():
    E = hv_env(test=failing()); b = E.bot
    walk(E, [69500., 68000., 66500.])                 # two levels within 20 seconds: two records, not one line and a heartbeat
    W = blocks(b, 'hv_test_would')
    check('L9. two skipped buys within 5 minutes are two records (the dedupe key is the lot), not one line and a heartbeat; the other gates '
          'keep one line per episode', len(W) == 2 and not any(r.get('hb') for r in W) and len(blocks(b, 'hv_test_fail')) == 1, W)


# ---- the replay venue: the twin buys what the real ladder buys with the gate open, on the same recorded day
def replay(gate_open, hours=4., p0=70000., p1=64000.):
    h = tempfile.mkdtemp(); os.makedirs(h + '/state', exist_ok=True); HX.HOMES.append(h); t0 = 1_800_000_000.; n = int(hours * 120)
    P = [p0 + (p1 - p0) * i / n for i in range(n)] + [p1] * 60
    bk = [(t0 + 30 * i, p - 2., p + 2., .5, .5) for i, p in enumerate(P)]
    tr = [(t0 + 30 * i + 15, p - 3., p + 3., 1., 1.) for i, p in enumerate(P)]
    lim = LB.Limits({'baseMin': '0.00026', 'quoteMin': '10', 'baseLotSize': '0.00000001', 'pricePrecision': 1, 'basePrecision': 8})
    v_ = RV.ReplayVenue(bk, tr, limits=lim, fm=0., bal={'USD': 1000., 'BTC': 0.}, t0=t0)
    c = dict(poll_sec=1, sleeves=dict(core=False, bid=False, swing=False, lab=False)); c['safety'] = dict(kill_switch=False)
    bot = LB.LiveBot(h, cfg=c, clock=lambda: v_.now, sim_quote=v_._quote, log=lambda *a: None); bot.curves = None; bot.venue = v_
    bot.st.update(mode='live', started_at=t0, start_equity=1000., start_price=p0, flows_v80=True)
    bot.test_check = passing() if gate_open else failing()
    pl = dict(t='x', px=p0, harvest=dict(vol=.02, gate=True, k=1., m=2., widen=1.), short=dict(window=False)); bot.set_plan(pl); bot.step()
    bot.set_harvest(budget=200.); r_ = bot.set_harvest(mode='real', confirm=LB.HV_CONFIRM); assert r_.get('ok'), r_
    while v_.now < bk[-1][0]:
        v_.step(v_.now + 30); pl['px'] = v_._quote()['last']; bot.set_plan(pl); bot.px_live = (pl['px'], v_.now); bot._bal_t = 0; bot.step()
    return bot, v_


def l8_replay():
    bo, vo = replay(True); bc, vc = replay(False)
    real = [float(l['lv']) for l in (bo.st['harvest']['real'].get('lots') or [])]
    sk = [float(r['lv']) for r in (G(bc).get('episode') or {}).get('skipped') or []]
    check('L8. on the replay venue (the recorded-book queue model) the twin\'s skipped buys are the buys the real ladder makes on the same day with the '
          'gate open: the same count and the same levels (within 0.1%); the gated bot sent no buy', len(real) >= 3 and len(sk) == len(real)
          and all(abs(a / b_ - 1) < .001 for a, b_ in zip(real, sk)) and not any(p[2] == 'buy' for p in vc.placed if str(p[1]).startswith('blha')), (real, sk))


# ================================================================ H61-2: the buying shadow, the fill model, G1
def b1_trio():
    E = hv_env(test=failing()); b = E.bot; g = G(b); T = g.get('trio') or {}
    check('B1a. the paper ladders gated, buy and soft start together, with the shadow budget, on the same step', set(T) == {'gated', 'buy', 'soft'}
          and len({T[v]['started'] for v in T}) == 1 and all(near(T[v]['budget'], 100.) for v in T), {v: (T[v].get('started'), T[v].get('budget')) for v in T})
    walk(E, PATH); T = G(b)['trio']
    check('B1b. while R3 fails the gated ladder buys nothing (as real money) and the buying ladder buys at its levels', len(T['gated']['lots']) == 0 and len(T['buy']['lots']) == 2
          and T['gated']['last_code'] == 'r3_fail' and T['buy']['last_code'] == 'buy', {v: len(T[v]['lots']) for v in T})
    E2 = hv_env(test=passing()); walk(E2, PATH); T2 = G(E2.bot)['trio']
    check('B1c. while R3 passes, gated and buy are the same ladder (the same lots at the same prices)', [round(l['ent'], 2) for l in T2['gated']['lots']] == [round(l['ent'], 2) for l in T2['buy']['lots']]
          and len(T2['gated']['lots']) == 2, {v: [l['ent'] for l in T2[v]['lots']] for v in T2})
    E3 = hv_env(safety=dict(hv_soft_gate='off'), test=failing()); walk(E3, PATH[:3]); b3 = E3.bot; b3.cfg['safety']['hv_soft_gate'] = 'shadow'; walk(E3, PATH[3:5])
    T3 = G(b3)['trio']
    check('B1d. a ladder whose switch is turned on later starts as a copy of the gated ladder at that moment (same cash, lots and anchor), so the two '
          'differ only by the gate\'s rule from then on', (T3['soft'].get('forked') or {}).get('from_') == 'gated' and T3['soft']['started'] > T3['gated']['started'], T3['soft'].get('forked'))
    v = E.bot.hv_view(E.bot.last_quote)['gate']['trio']
    check('B1e. the panel lists the three ladders with value, profit, lots and what each does now', set(v) == {'gated', 'buy', 'soft'} and all(v[k].get('value') and v[k].get('family') == HVG.FAM_KEY[k] for k in v), v)


def b2_fills():
    fm = dict(rate=0., maker=0., taker=.001, observed=0., taker_measured=True, source='נמדד', source_taker='נמדד')
    F = HVG.fills(fm, dict(filled=50, agree_pct=60.)); F1 = HVG.fills(fm, dict(filled=250, agree_pct=95.)); F2 = HVG.fills(fm, dict(filled=250, agree_pct=80.)); F3 = HVG.fills(fm, dict(filled=250, agree_pct=60.))
    check('B2a. the fill model takes the account\'s measured fees (maker for a resting order, taker for one at the market), and the trade-through '
          'from the tape\'s fill audit: the rule\'s 0.05% until 200 levels are graded or while 90%+ agree, 0.10% at 75-90%, 0.15% under 75%',
          F['maker'] == 0. and F['taker'] == .001 and F['through'] == HV.EPS and F1['through'] == HV.EPS and F2['through'] == .001 and F3['through'] == .0015 and F['measured'], (F, F2, F3))
    L = HV.Ladder(cash=100., fee=0.); L.mark(70000.)                 # level 68,600 at vol 2%
    q = lambda p: dict(bid=p - 5, ask=p + 5, mid=p)
    e0 = HVG.step(L, 1., q(68610.), 68600. * (1 - .0004), 68605., .02, True, 1., 2., 1., 4, 1., F1)
    e1 = HVG.step(L, 2., q(68610.), 68600. * (1 - .0006), 68605., .02, True, 1., 2., 1., 4, 1., F1)
    check('B2b. a resting buy fills only when the lowest ask of the step trades through the level by the trade-through, at the level, at the maker fee',
          not e0 and len(e1) == 1 and e1[0][0] == 'buy' and e1[0][2] == 68600. and e1[0][5] == 'maker' and abs(L.lots[0]['q'] * 68600. / L.lots[0]['amt'] - 1) < 1e-9, (e0, e1))
    L2 = HV.Ladder(cash=100., fee=0.); L2.anchor = 75000.          # an old anchor: the level (73,500) is above the market
    e2 = HVG.step(L2, 1., q(70000.), 70005., 69995., .02, True, 1., 2., 1., 4, 1., F1)
    check('B2c. a level above the ask buys at the ask at the taker fee (the real executor\'s market buy, hv_px_market), never at the level',
          len(e2) == 1 and e2[0][2] == 70005. and e2[0][5] == 'taker' and abs(L2.lots[0]['q'] * 70005. * 1.001 / L2.lots[0]['amt'] - 1) < 1e-9, e2)
    tp = L.lots[0]['tp']; e3 = HVG.step(L, 3., q(tp), tp - 5, tp * (1 + HV.EPS * .5), .02, True, 1., 2., 1., 4, 1., F1); e4 = HVG.step(L, 4., q(tp), tp - 5, tp * (1 + HV.EPS * 1.5), .02, True, 1., 2., 1., 4, 1., F1)
    check('B2d. a lot\'s sale rests at its target and fills only when the highest bid trades through it (maker fee)', not [x for x in e3 if x[0] == 'sell'] and [x[0] for x in e4] == ['sell'] and not L.lots, (e3, e4))
    L3 = HV.Ladder(cash=100., fee=0.); L3.mark(70000.); D3 = {}
    e5 = HVG.step(L3, 1., q(68700.), 68705., 68695., .02, True, 1., 2., 1., 4, 1., F1, rest=D3); r5 = D3.get('rest')
    e6 = HVG.step(L3, 2., q(68590.), 68600. * (1 - .0004), 68585., .02, True, 1., 2., 1., 4, 1., F1, rest=D3); r6 = D3.get('rest')
    e7 = HVG.step(L3, 3., q(68560.), 68600. * (1 - .0006), 68555., .02, True, 1., 2., 1., 4, 1., F1, rest=D3)
    check('B2e. with memory (the executor\'s ladders): a buy placed at its level in one step rests; the price touching the level is not a fill; trading '
          'through it by the trade-through fills it at the level as a maker, even though the level is then above the ask (not a market buy)',
          not e5 and r5 == 68600. and not e6 and r6 == 68600. and len(e7) == 1 and e7[0][2] == 68600. and e7[0][5] == 'maker' and D3.get('rest') is None, (e5, r5, e6, e7, D3))


def b3_equiv():
    def run(mode, safety):
        random.seed(11)
        E = Env(usd=1000., px=70000., safety=safety, core_target=.3); b = E.bot; b.st['halt_mode'] = mode
        E.plan['harvest'] = dict(vol=.02, gate=True, k=1., m=2., widen=1.); b.test_check = passing(); E.harvest_on(150.); E.step(2)
        walk(E, [69500., 68560., 68400.])                                    # a real lot at 68,600
        b.test_check = failing(); walk(E, PATH[5:])                         # the gate closes: the twin and the paper ladders buy
        E.plan['twin'].update(core_target=.1, decision_day='2027-01-02'); walk(E, [67000., 67000., 67000.])      # the core sells (de-risking toward V7's target)
        b.test_check = failing(-2.5); walk(E, [69000., 70500., 71500., 72000.])     # the real lot's target (71,344) sells
        b.test_check = passing(); walk(E, [71000., 70000., 69000.])
        ords = [(o['side'], round(o['qty'], 8), o['price'], o['status'], round(o['filled'], 8), c[:4]) for c, o in sorted(b.venue.ords.items(), key=lambda kv: kv[1]['t'])]
        hv = {k: v for k, v in b.st['harvest'].items() if k not in ('gate', 'events')}
        ev = [e['text'] for e in b.st['events'] if 'שער המבחן R3' not in e['text'] and 'המבחן R3 סגר' not in e['text']]
        return ords, json.dumps(hv, sort_keys=True, default=str), json.dumps(b.st['core'], sort_keys=True, default=str), ev, b
    for mode in ('warn', 'entry', 'stop'):
        o0, h0, c0, e0, b0 = run(mode, OFF); o1, h1, c1, e1, b1 = run(mode, None)
        sells = [x for x in o1 if x[0] == 'sell' and x[4] > 0]
        check(f'B3 ({mode}). every H61 switch on against every one off: the same real orders (buys, the core\'s sale and the harvest lot\'s sale at its '
              'target), the same books of the core and of the harvest, the same events apart from the gate\'s own; off writes no H61 state',
              o0 == o1 and h0 == h1 and c0 == c1 and e0 == e1 and len(sells) >= 2 and 'gate' not in b0.st['harvest'] and G(b1).get('trio') and (G(b1).get('episodes') or G(b1).get('episode')),
              (mode, [x for x in o0 if x not in o1][:3], [x for x in o1 if x not in o0][:3], h0 == h1, c0 == c1, len(sells)))


def g1_loop(kind, closed=10, days=55):
    h = tempfile.mkdtemp(); os.makedirs(h + '/state', exist_ok=True); HX.HOMES.append(h)
    Lp = LP.Loop(h, clock=lambda: 1_800_000_000.); rng = np.random.default_rng(3); g = b_ = s_ = 1000.
    d0 = pd.Timestamp('2027-01-10') - pd.Timedelta(days=days - 1); R3 = []
    for i in range(days):
        d = str((d0 + pd.Timedelta(days=i)).date()); r = float(rng.normal(0, .01))
        x = {'buy': .004, 'saves': -.004, 'flat': 0.}[kind] + float(rng.normal(0, .0005)); g *= 1 + r; b_ *= 1 + r + x; s_ *= 1 + r + x / 2
        Lp.record(d, {'hv_r3_gated': g, 'hv_r3_buy': b_, 'hv_r3_soft': s_}); R3.append([d, 100, 50 if i < closed else 0, .1, .2])
    return Lp, R3, h


def b4_g1():
    Lp, R3, h = g1_loop('buy'); T = TRLM.Trials(h)
    r0 = HVG.judge_day(Lp, '2027-01-09', r3_days=R3, want=('buy', 'soft'), trials=T)
    check('B4a. before a fixed evaluation date: a provisional standing only (no verdict, no proposal, nothing in the trial register)', r0['due'] is None and not r0['new']
          and not (Lp.st['hv_gate'].get('proposals')) and r0['next'] == '2027-01-10' and not any(r.get('family') == 'harvest_gate' for r in T.rows()), r0)
    r1 = HVG.judge_day(Lp, '2027-01-10', r3_days=R3, want=('buy', 'soft'), trials=T); P = Lp.st['hv_gate']['proposals']
    check('B4b. on the evaluation date (loop rules L4): the buying ladder ahead of the gated one by the anytime-valid test at alpha 0.025 with 10 closed days: '
          '"the gate costs money", a proposal for the owner (waiting, never applied) with its evidence and what only the owner can do',
          r1['due'] == '2027-01-10' and r1['standing']['buy']['verdict'] == 'costs' and len(r1['new']) >= 1 and P[0]['variant'] == 'buy' and P[0]['state'] == 'waiting' and P[0]['applied'] is False
          and 'hv_test_gate' in P[0]['how'] and P[0]['numbers']['closed_days'] == 10 and P[0]['numbers']['n'] >= 28, (r1['standing'], P[:1]))
    tr = [r for r in T.rows() if r.get('family') == 'harvest_gate']
    check('B4c. each verdict is a trial in the register (family harvest_gate, kind variant), for the buying and the softened ladder', len(tr) == 2 and all(r['kind'] == 'variant' for r in tr)
          and {r['key'].split('|')[2] for r in tr} == {'hv_r3_buy', 'hv_r3_soft'}, tr)
    n_ = len(Lp.st['hv_gate']['proposals']); r2 = HVG.judge_day(Lp, '2027-01-10', r3_days=R3, want=('buy', 'soft'), trials=T); r3 = HVG.judge_day(Lp, '2027-01-11', r3_days=R3, want=('buy', 'soft'), trials=T)
    check('B4d. once per evaluation date: the same day again or the day after makes no new proposal', not r2['new'] and not r3['new'] and len(Lp.st['hv_gate']['proposals']) == n_, (r2['new'], r3['new']))
    Lp2, R32, h2 = g1_loop('buy', closed=3); r4 = HVG.judge_day(Lp2, '2027-01-10', r3_days=R32, want=('buy',))
    check('B4e. with only 3 days on which the gate was closed there is no evidence about the gate: no verdict and no proposal', r4['standing']['buy']['verdict'] == 'no_evidence' and not r4['new'], r4['standing'])
    Lp3, R33, h3 = g1_loop('saves'); r5 = HVG.judge_day(Lp3, '2027-01-10', r3_days=R33, want=('buy',))
    check('B4f. the gated ladder ahead: "the gate saves money", no proposal', r5['standing']['buy']['verdict'] == 'saves' and not r5['new'], r5['standing'])
    Lp4, R34, h4 = g1_loop('flat'); r6 = HVG.judge_day(Lp4, '2027-01-10', r3_days=R34, want=('buy',))
    check('B4g. no difference: undecided, no proposal', r6['standing']['buy']['verdict'] == 'undecided' and not r6['new'], r6['standing'])
    Lp5, R35, h5 = g1_loop('flat', closed=40)
    L5 = Lp5.st['ledger']['hv_r3_buy']
    for row in L5[30:]: row[1] *= 10.                                          # the buying ladder restarted on day 30 with ten times the budget
    t30 = pd.Timestamp(L5[30][0] + ' 12:00', tz='UTC').timestamp(); t0_ = pd.Timestamp(L5[0][0], tz='UTC').timestamp()
    r7 = HVG.judge_day(Lp5, '2027-01-09', r3_days=R35, want=('buy',), starts=dict(gated=t0_, buy=t30)); c7 = r7['standing']['buy']
    r8 = HVG.judge_day(Lp5, '2027-01-09', r3_days=R35, want=('buy',)); c8 = r8['standing']['buy']
    check('B4i. a ladder that restarted (its switch off and on, another budget) starts a new comparison: only the days strictly after the later start '
          'count, so the jump of the restart is never a daily return', c7['since'] == L5[30][0] and c7['first'] > L5[30][0] and c7['n'] == len(L5) - 32
          and c8['n'] == len(L5) - 1 and (c8.get('gap_pts') or 0) > 500 and abs(c7.get('gap_pts') or 0) < 50, (c7, c8.get('n'), c8.get('gap_pts')))
    V = HVG.view(Lp.st)
    check('B4h. the view for the page: the standing, the last evaluation date and only the waiting proposals', V['last_eval'] == '2027-01-10' and len(V['proposals']) == n_ and V['rule']['version'] == 'G1', V.get('last_eval'))


def b5_engine():
    home = EG.make_home(); E = EG.import_engine(home); b = E.LVB
    check('B5a. the engine imports the module, gives every account the fill audit, and puts the panel\'s part in /api/live only with an H61 switch on',
          'import hvgate as HVG' in src('engine.py') and "b_.fill_audit_fn=lambda: S.get('fill_audit')" in src('engine.py') and "**({'hv_gate':hv_gate_view(b_)} if b_._hv_gate_on() else {})" in src('engine.py')
          and callable(getattr(b, 'fill_audit_fn', None)), None)
    L_ = HV.Ladder(cash=100., fee=.0025); L_.mark(70000.)
    b.st.setdefault('harvest', dict(LB.HV_DEF))['gate'] = dict(trio={v: dict(L_.dump(), started=1., budget=100.) for v in HVG.VARIANTS}, r3_days=[[str(d.date()), 10, 5, .1, .2] for d in pd.date_range('2026-11-16', '2027-01-10')])
    b.last_quote = dict(bid=69995., ask=70005., mid=70000.); vals = {}; n_ = E.hv_gate_vals(vals)
    check('B5b. the loop records the main account\'s three paper ladders as families hv_r3_gated, hv_r3_buy and hv_r3_soft', n_ == 3 and set(vals) == set(HVG.FAM_KEY.values()) and near(vals['hv_r3_buy'], 100.), vals)
    b.cfg.setdefault('safety', {}).update(hv_buy_shadow='off', hv_soft_gate='off'); vals2 = {}; E.hv_gate_vals(vals2); b.cfg['safety'].update(hv_buy_shadow='shadow', hv_soft_gate='shadow')
    check('B5c. their switches off: nothing recorded', vals2 == {}, vals2)
    rng = np.random.default_rng(5); g = x = 1000.
    for d in pd.date_range('2026-11-16', '2027-01-10'):
        r = float(rng.normal(0, .01)); g *= 1 + r; x *= 1 + r + .004 + float(rng.normal(0, .0005)); E.LOOP.record(str(d.date()), {'hv_r3_gated': g, 'hv_r3_buy': x, 'hv_r3_soft': g})
    sent = []; tg0 = E.tg; E.tg = lambda t: sent.append(t); sw0 = json.dumps(b.cfg.get('safety'), sort_keys=True, default=str); ss0 = json.dumps(b.st.get('safety_set'), sort_keys=True, default=str)
    try: r1 = E.hv_gate_daily('2027-01-10'); r2 = E.hv_gate_daily('2027-01-10')
    finally: E.tg = tg0
    P = (E.LOOP.st.get('hv_gate') or {}).get('proposals') or []
    check('B5d. the engine\'s daily rule G1: on the evaluation date the gate costs money on paper: one proposal, sent once, kept in the loop\'s state; '
          'the R3 gate of real money is not changed (nothing is applied)', len(P) == 1 and P[0]['variant'] == 'buy' and len(sent) == 1 and 'הצעה' in sent[0] and not r2['new']
          and b.safe('hv_test_gate', True) is True and json.dumps(b.cfg.get('safety'), sort_keys=True, default=str) == sw0 and json.dumps(b.st.get('safety_set'), sort_keys=True, default=str) == ss0, (P, sent, r2))
    V = E.hv_gate_view(b)
    check('B5e. /api/live\'s part: G1\'s standing and the waiting proposal, and the gap audit\'s rows of the R3 gate', V is not None and len(V['proposals']) == 1 and 'gap' in V and 'standing' in V, V and list(V))
    b.cfg['safety'].update(hv_gate_ledger=False, hv_buy_shadow='off', hv_soft_gate='off'); V0 = E.hv_gate_view(b); r0 = E.hv_gate_daily('2027-02-07')
    b.cfg['safety'].update(hv_gate_ledger=True, hv_buy_shadow='shadow', hv_soft_gate='shadow')
    check('B5f. every H61 switch off: no panel part and no judgement', V0 is None and r0 is None, (V0, r0))
    F = LP.FAM
    check('B5g. the loop families exist with no route and no pass (they never move money, never the champion the core follows), the trial register '
          'counts them, and the influence map shows them as records', all(F[k]['route'] is None and F[k]['passed'] is False for k in HVG.FAM_KEY.values())
          and all(UNI.FAM_FIXED[k][0] == 'record' for k in HVG.FAM_KEY.values()) and all(any(r.get('key') == f'family|{k}' for r in E.TRL.rows()) for k in HVG.FAM_KEY.values()), None)
    hc = tempfile.mkdtemp(); HX.HOMES.append(hc); Lc = LP.Loop(hc); Lc.st['verdicts'] = {k: dict(verdict='מועמד לקידום', vs_bench=dict(t=9.)) for k in HVG.FAM_KEY.values()}
    for k in HVG.FAM_KEY.values(): Lc.st['ledger'][k] = [['2027-01-01', 100., 50.]]
    check('B5h. a paper ladder of H61 that the loop called a candidate is still never the champion the core follows', Lc.champion() is None, Lc.champion())


# ================================================================ H61-3: the softened gate
def s1_size():
    sz = lambda p, t: HVG.size_for('soft', dict(passed=p, t=t))
    check('S1. the softened gate: a full lot while the test passes (or cannot be re-marked), a quarter while it fails with t above -1.96, none at or '
          'under -1.96 or without a t; the gated ladder none while it fails; the buying ladder always a full lot',
          sz(True, 3.) == (1., 'r3_ok') and sz(None, None) == (1., 'r3_ok') and sz(False, .02) == (.25, 'r3_soft') and sz(False, -1.95) == (.25, 'r3_soft') and sz(False, -1.96) == (0., 'r3_sig_neg')
          and sz(False, -3.) == (0., 'r3_sig_neg') and sz(False, None) == (0., 'r3_no_t') and HVG.size_for('gated', dict(passed=False, t=1.))[0] == 0. and HVG.size_for('buy', dict(passed=False, t=-9.))[0] == 1.
          and HVG.T_SIG == -1.96 and HVG.SOFT_SIZE == .25)


def s2_exec():
    E = hv_env(test=failing(.5), shadow_budget=1000.); b = E.bot; walk(E, PATH)
    T = G(b)['trio']; sl = T['soft']['lots']; bl = T['buy']['lots']
    check('S2a. in the executor, with a budget where a quarter lot is above the exchange minimum: the softened ladder buys a quarter of the buying '
          'ladder\'s lot at the same level while R3 fails with t=0.5', len(sl) == 2 and len(bl) == 2 and near(sl[0]['amt'], bl[0]['amt'] * .25, .01) and near(sl[0]['lv'], bl[0]['lv'], .01)
          and (G(b).get('counts') or {}).get('soft', {}).get('r3_soft') == 2, ([l['amt'] for l in sl], [l['amt'] for l in bl]))
    E2 = hv_env(test=failing(-2.5), shadow_budget=1000.); walk(E2, PATH); T2 = G(E2.bot)['trio']
    check('S2b. R3\'s t significantly negative (-2.5): the softened ladder stops, the buying one buys', not T2['soft']['lots'] and len(T2['buy']['lots']) == 2 and T2['soft']['last_code'] == 'r3_sig_neg', T2['soft'].get('last_code'))
    E3 = hv_env(test=failing(.5), budget=100.); walk(E3, PATH); g3 = G(E3.bot); T3 = g3['trio']; mn = E3.bot.venue.limits().min_usd(E3.bot.last_quote['mid'])
    check('S2c. at a small budget a quarter lot is under the exchange minimum: it is raised to the minimum (counted), never above the full lot',
          len(T3['soft']['lots']) == 2 and all(l['amt'] >= mn * 1.0199 and l['amt'] <= bl_ + 1e-9 for l, bl_ in zip(T3['soft']['lots'], [x['amt'] for x in T3['buy']['lots']]))
          and (g3.get('counts') or {}).get('soft', {}).get('min_raised') == 2, ([l['amt'] for l in T3['soft']['lots']], mn))
    L = HV.Ladder(cash=100., fee=0.); L.mark(70000.); F = HVG.fills(dict(maker=0., taker=0.))
    e = HVG.step(L, 1., dict(bid=68000., ask=68010., mid=68005.), 68010., 68000., .02, True, 1., 2., 1., 1, .25, F, min_usd=200.)
    check('S2d. a full lot itself under the exchange minimum: no paper buy (a physical limit, as for real money)', not e and not L.lots, e)


def s3_registry():
    ok_ = all(PL.validate('live.safety.' + k, 'shadow')['ok'] and PL.validate('live.safety.' + k, 'off')['ok'] and not PL.validate('live.safety.' + k, 'on')['ok'] for k in ('hv_buy_shadow', 'hv_soft_gate'))
    sp = {k: PL.spec('live.safety.' + k) for k in ('hv_gate_ledger', 'hv_buy_shadow', 'hv_soft_gate')}
    check('S3. the switches are declared (M1 registry): hv_gate_ledger a bool on by default; hv_buy_shadow and hv_soft_gate off | shadow, shadow by default, '
          '"on" refused (real money only through an approved proposal); none can deny an entry', ok_ and sp['hv_gate_ledger']['type'] == 'bool' and sp['hv_gate_ledger']['default'] is True
          and sp['hv_buy_shadow']['default'] == 'shadow' and sp['hv_soft_gate']['default'] == 'shadow' and not any(s['deny'] for s in sp.values()) and sp['hv_soft_gate']['risk'] is None, sp)


# ================================================================ the switches, the docs, the import rules, the page
def d_switches():
    cx = json.load(open(os.path.join(here, '..', 'config.example.json'), encoding='utf-8')); D = cx['_doc_V0.11']; s = cx['live']['safety']
    check('D1. config.example.json: live.safety hv_gate_ledger (on), hv_buy_shadow and hv_soft_gate (shadow), each documented in _doc_V0.11 with rule G1; '
          'the executor declares them (V006_SAFE)', s.get('hv_gate_ledger') is True and s.get('hv_buy_shadow') == 'shadow' and s.get('hv_soft_gate') == 'shadow'
          and all('live.safety.' + k in D for k in ('hv_gate_ledger', 'hv_buy_shadow', 'hv_soft_gate')) and 'rule G1 (H61)' in D
          and LB.V006_SAFE['hv_gate_ledger'][0] is True and LB.V006_SAFE['hv_buy_shadow'][0] == 'shadow' and LB.V006_SAFE['hv_soft_gate'][0] == 'shadow')
    lb = src('livebot.py'); imp = [ln for ln in lb.split('\n') if re.match(r'^(import|from) ', ln)]
    check('D2. the executor imports what it imported before (hvgate is loaded inside the methods that use it); hvgate sends nothing and opens no network; '
          'the frozen code does not use it', imp == ['import re, json, os, time, math, threading, traceback, random, csv, calendar, copy', 'import cexapi as CX', 'import harvest as HV', 'import execution as EXE']
          and 'import hvgate as HVG' in lb and not re.search(r'urllib|http\.client|socket|requests|websocket|cexapi|\.place\(|\.cancel\(', src('hvgate.py'))
          and not any('hvgate' in open(os.path.join(here, '..', 'frozen', f), encoding='utf-8', errors='replace').read() for f in os.listdir(os.path.join(here, '..', 'frozen')) if f.endswith('.py')), imp)
    lh = src('live.html'); ok_ = 'id="hv_gate_c"' in lh and 'function hvGate()' in lh and 'try{hvGate()}catch(e){console.log(e)}' in lh
    node = shutil.which('node') or shutil.which('nodejs')
    if node:
        for k, js in enumerate(re.findall(r'<script>(.*?)</script>', lh, re.S)):
            d = tempfile.mkdtemp(); HX.HOMES.append(d); tp = os.path.join(d, f'live_{k}.js'); open(tp, 'w', encoding='utf-8').write(js)
            ok_ = ok_ and subprocess.run([node, '--check', tp], capture_output=True).returncode == 0
    check('D3. the harvest panel has the gate card (the ledger, the next level, the paper ladders, G1 and the proposals) and the page\'s scripts parse', ok_)


if HVG is None: check('H0. app/hvgate.py exists (the R3 gate measured, task 61)', False)
else:
    for n_, f_ in (('L1-L4 ledger', l1_ledger), ('L5 closed', l5_close), ('L6 gap', l6_gap), ('L7 off', l7_off), ('L8 replay', l8_replay), ('L9 key', l9_key),
                   ('B1 trio', b1_trio), ('B2 fills', b2_fills), ('B3 equivalence', b3_equiv), ('B4 G1', b4_g1), ('S1 size', s1_size), ('S2 soft', s2_exec), ('S3 registry', s3_registry),
                   ('D switches', d_switches), ('B5 engine', b5_engine)):
        sect(n_, f_)
for h in HX.HOMES: EG.HOMES.append(h)
if HX.FAILS: EG.FAILS.extend(HX.FAILS)
EG.done()
