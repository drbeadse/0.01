"""V0.11 stage 1, batch H61 fix round (the adversarial verifier's findings on the R3 gate ledger, app/hvgate.py and livebot._hv_ledger).
F1  a stale episode: the ledger did not watch the gate (its switch, or every H61 switch, off at a step of this run, or the previous run went on
    without it): the old episode is closed as stale (kept, with why) and a new one starts; a restart alone (the PC off) is no gap; the real
    ladder bought a lot during the episode (its seq moved): the episode ends and the twin starts again from the real ladder.
F2  the episode's start of the closure comes from the block ledger (the latest unbroken run of hv_test_fail lines, after the last real buy),
    not from the moment the ledger first ran; the panel says from when the ledger counts.
F3  hysteresis: R3 flapping does not close and reopen the episode every step (one episode, no events); it ends when the gate stays open
    hvgate.HOLD_S (at the moment it opened) or the real ladder buys; at the re-mark's validity edge (passed None) it does not say "passes".
F4  the twin buys only where the real ladder would: another gate of its chain (the Risk Authority, the PC clock, the refusal's backoff ...)
    stops it, a pause holds its resting buy (it may fill, nothing new), N kept as the real ladder keeps it (hv_n_sticky), the promoted
    measured minimum target; the entry gate asked by the twin writes no record (quiet).
F5  hv_test_would is a shadow record (kind 'would'): the gap attribution does not split hv_test_fail's lost dollars with it.
F6  a damaged paper state h['gate'] is repaired (logged once), never raised every step; the harvest's own step (and its sweep) goes on.
F7  "the next buy if the test passes" only while R3 is the reason (not when D's gate or all lots open stop the buy first), with another gate
    that would still stop it.
F8  the three hv_r3_* loop families are not registered at every start with their switches off; once recorded they are.
F9  a skipped lot written to the block ledger before a crash (state not saved) is not written again after the restart.
Each check fails on the code before the fix round and passes on it. Real orders are untouched throughout (the B3 equivalence of
test_v011_h61.py still holds). Throwaway folders, the in-process paper venue and mock amounts only."""
import os, sys, json, copy, shutil, traceback
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'
import hx993 as HX
from hx993 import Env
import eng993 as EG
from eng993 import check
import livebot as LB, harvest as HV, gapaudit as GA, hvgate as HVG

OFF = dict(hv_gate_ledger=False, hv_buy_shadow='off', hv_soft_gate='off')
ON = dict(hv_gate_ledger=True, hv_buy_shadow='shadow', hv_soft_gate='shadow')
PATH = [69500., 69000., 68700., 68560., 68300., 68000., 67600., 67300., 67150., 67100.]      # through 68,600 and 67,228 (maker)


def sect(name, fn):
    try: fn()
    except Exception: check(name + ' (ran without an error)', False, traceback.format_exc()[-1500:])


def failing(t=.02): return lambda tid: dict(passed=False, why=f't={t} < 2.4', t=t)
def passing(): return lambda tid: dict(passed=True, why='', t=3.)
def none_r3(): return lambda tid: dict(passed=None, why='re-mark not valid', t=None)
def near(a, b, tol=1e-6): return a is not None and b is not None and abs(float(a) - float(b)) <= tol


class Stub:
    expire_mode = None
    def sync_time(self): pass
    def orders(self, *a, **k): return []


def hv_env(safety=None, budget=100., usd=300., px=70000., test=None, vol=.02):
    E = Env(usd=usd, px=px, safety=safety); b = E.bot
    E.plan['harvest'] = dict(vol=vol, gate=True, k=1., m=2., widen=1.)
    E.cfg0 = dict(poll_sec=1, sleeves=dict(core=False, bid=False, swing=False, lab=False))
    b.test_check = test or passing(); E.harvest_on(budget); E.step(2); return E


def restart(E, safety=None):
    """the process dies (its memory is gone) and starts again on the same folder; the exchange (the paper venue) is the same"""
    old = E.bot; c = copy.deepcopy(E.cfg0)
    if safety: c['safety'] = dict(safety)
    b = LB.LiveBot(E.home, cfg=c, notify=E.msgs.append, clock=E.clock, sim_quote=E.quote, log=lambda *a: None, api_factory=lambda k, s: Stub())
    b.curves = None; b.venue = old.venue; b.test_check = old.test_check; b.set_plan(E.plan); b.px_live = (E.P[0], E.T[0]); E.bot = b
    return b


def walk(E, prices, n=1, dt=10.):
    for p in prices: E.P[0] = p; E.step(n, dt=dt)


def sw(b, **kw): b.cfg.setdefault('safety', {}).update(kw)
def G(b): return (b.st.get('harvest') or {}).get('gate') or {}


def blocks(b, code=None):
    d = os.path.join(b.dir, 'blocks'); out = []
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        out += [json.loads(x) for x in open(os.path.join(d, f), encoding='utf-8') if x.strip()]
    return [r for r in out if code is None or r.get('code') == code]


def errs(logs): return [x for x in logs if 'Traceback' in x or x.startswith('harvest gate')]      # the gate's own lines and every error (not the events)


def gate_events(b): return [e['text'] for e in (b.st['harvest'].get('events') or []) if 'R3' in e['text']]


# ================================================================ F1: stale episodes and the real ladder's buys
def f1_stale():
    E = hv_env(test=failing()); b = E.bot; walk(E, PATH[:5])
    E0 = G(b)['episode']; s0 = E0['since']; last0 = E0['last']
    sw(b, **OFF); b.test_check = passing(); walk(E, [68400.] * 3)              # every switch off; the gate opens and the real ladder buys
    real_buys = [o for o in E.hv_orders() if o[1] == 'buy' and o[4] > 0]
    E.step(1, dt=3 * 86400.); b.test_check = failing(); walk(E, [68400.] * 2)  # three days later the gate closes again
    sw(b, **ON); walk(E, [68400.])
    g = G(b); Ep = g.get('episode') or {}; eps = g.get('episodes') or []
    check('F1a. every H61 switch off while the gate opened (the real ladder bought) and closed again three days later, then on: the old episode '
          'is closed as stale at the twin\'s last step (kept, with why), and a new episode starts now, not the old one with its old since',
          len(real_buys) >= 1 and Ep.get('since') == E.T[0] and Ep.get('since') != s0 and len(eps) == 1 and eps[0]['since'] == s0 and near(eps[0]['until'], last0)
          and 'כבוי' in str(eps[0].get('why')) and Ep.get('seq0') == int(b.st['harvest']['real'].get('seq') or 0), (Ep.get('since'), s0, eps, real_buys))
    E2 = hv_env(test=failing()); walk(E2, PATH[:5]); s2 = G(E2.bot)['episode']['since']
    sw(E2.bot, hv_gate_ledger=False); walk(E2, [68300.] * 3); sw(E2.bot, hv_gate_ledger=True); walk(E2, [68300.])
    g2 = G(E2.bot)
    check('F1b. the ledger switch alone off for a few steps (the paper ladders on) and on again: the same, a new episode (the gate was not watched)',
          g2['episode']['since'] != s2 and [e['since'] for e in g2.get('episodes') or []] == [s2], (g2['episode']['since'], s2, g2.get('episodes')))


def f1_restart():
    E = hv_env(test=failing()); walk(E, PATH[:5]); s0 = G(E.bot)['episode']['since']
    sw(E.bot, **OFF); walk(E, [68300.] * 100)                                   # 1,000 s with the ledger off, the state saved every step
    b = restart(E); walk(E, [68300.])
    g = G(b)
    check('F1c. the previous run went on 1,000 s (more than hvgate.STALE_S) after the twin\'s last step with the ledger off, and the new run has it on: '
          'the episode is stale (closed and kept) and a new one starts', g['episode']['since'] != s0 and [e['since'] for e in g.get('episodes') or []] == [s0]
          and 'ההפעלה הקודמת' in str(g['episodes'][0].get('why')), (g['episode']['since'], s0, g.get('episodes')))
    E2 = hv_env(test=failing()); walk(E2, PATH[:5]); s2 = G(E2.bot)['episode']['since']; n2 = len(G(E2.bot)['episode']['skipped'])
    b2 = restart(E2); E2.T[0] += 86400.; walk(E2, [68300., 68000., 67600., 67300., 67150.])
    g2 = G(b2)
    check('F1d. a restart alone (the PC off for a day, the ledger on before and after): the same episode goes on (nothing was bought meanwhile) '
          'and its twin buys the next level', g2['episode']['since'] == s2 and not g2.get('episodes') and len(g2['episode']['skipped']) == n2 + 1, (g2['episode']['since'], s2, g2.get('episodes')))


def f1_seq():
    E = hv_env(test=failing()); b = E.bot; walk(E, PATH[:5]); E0 = G(b)['episode']; s0 = E0['since']
    R = b.st['harvest']['real']; L = HV.Ladder(state=R)                       # a buy sent before the gate closed fills after it (the cancel's race)
    L.open_lot(E.T[0], 68600., 15., .02, 2., q=15. / 68600., ent=68600.); R.update(L.dump())
    walk(E, [68300.])
    g = G(b); Ep = g['episode']
    check('F1e. the real ladder bought a lot during the episode (its seq moved): the episode ends and the twin starts again from the real ladder '
          '(its lot included), so the twin never buys again a level the real ladder holds', Ep['since'] != s0 and Ep['seq0'] == L.seq and any(l['id'] == L.seq for l in Ep['twin']['lots'])
          and [e['since'] for e in g.get('episodes') or []] == [s0], (Ep.get('seq0'), L.seq, g.get('episodes')))


# ================================================================ F2: from when the gate closes the buys
def f2_since():
    E = hv_env(safety=OFF, test=failing()); b = E.bot
    for _ in range(20): E.step(1, dt=250.)                                      # 5,000 s of hv_test_fail lines (a first line and a heartbeat)
    TF = blocks(b, 'hv_test_fail'); t_first = min(min(float(r['t']), float(r.get('since') or r['t'])) for r in TF)
    sw(b, **ON); walk(E, [69900.])
    Ep = G(b)['episode']; v = b.hv_view(b.last_quote)['gate']['ledger']
    check('F2a. the first start of the ledger while the gate already closes the buys: the closure is dated from the block ledger\'s first hv_test_fail '
          'line, not from now; the panel counts the days from it and says the ledger counts its skipped buys from now', len(TF) >= 2 and any(r.get('hb') for r in TF)
          and near(Ep.get('closed_since'), t_first, 1.) and Ep['since'] == E.T[0] and v.get('before') is True and near(v['days'], (E.T[0] - t_first) / 86400., .01)
          and near(v.get('closed_since'), t_first, 1.), (Ep.get('closed_since'), t_first, v))
    def bought(gate_mode):
        """a run of hv_test_fail lines, a real buy while the gate is open, a second run: (the lots, the closure's start, the second run's first line, the buy)"""
        E2 = hv_env(safety=OFF, test=failing()); b2 = E2.bot; b2.cfg['enforce'] = dict(b2.cfg.get('enforce') or {}, gate=gate_mode); walk(E2, [69500.] * 3)
        b2.test_check = passing(); walk(E2, PATH[:5]); walk(E2, [68700.] * 3, dt=200.)      # the gate opens: the real ladder buys at 68,600 and rests the next buy
        t_buy = max(float(o.get('placed') or 0) for o in b2.st['orders'].values() if o.get('sleeve') == 'harvest' and o.get('side') == 'buy')
        b2.test_check = failing(); walk(E2, [68700.] * 3); t_close = min(float(r['t']) for r in blocks(b2, 'hv_test_fail') if float(r['t']) > t_buy)
        between = [r.get('code') for r in b2._hv_blocks(0.) if float(r['t']) < t_close and r.get('code') != 'hv_test_fail']
        sw(b2, **ON); walk(E2, [68700.]); return len(b2.st['harvest']['real'].get('lots') or []), G(b2)['episode'].get('closed_since'), t_close, t_buy, between
    # V0.11 stage 2: with the pre-trade gate off as well. With the gate in shadow its own record of the buy (gate_na) ends the first run too, and hid a break of this rule
    off_, sh_ = bought('off'), bought('shadow')
    check('F2b. a real buy after the first run of hv_test_fail lines: the closure is dated from the first line after it (the gate was open when the '
          'real ladder bought), with the pre-trade gate off (nothing else stands between the two runs) and in shadow',
          all(n_ >= 1 and near(c_, tc_, 1.) and c_ > tb_ for n_, c_, tc_, tb_, _ in (off_, sh_)) and off_[4] == [], (off_, sh_))
    E3 = hv_env(safety=OFF, test=failing()); b3 = E3.bot
    for gate_ in (True, False, True):                                           # hv_test_fail, then D's gate closed (hv_gate_closed), then hv_test_fail again
        E3.plan['harvest']['gate'] = gate_
        for _ in range(3): E3.step(1, dt=400.)
    t_gc = max(float(r['t']) for r in blocks(b3, 'hv_gate_closed')); t2 = min(float(r['t']) for r in blocks(b3, 'hv_test_fail') if float(r['t']) > t_gc)
    sw(b3, **ON); E3.step(1)
    check('F2c. a line of another reason of the harvest\'s buys (D\'s gate closed) between two runs of hv_test_fail lines: the closure is dated from the '
          'later run', len(blocks(b3, 'hv_gate_closed')) >= 1 and near(G(b3)['episode'].get('closed_since'), t2, 1.), (G(b3)['episode'].get('closed_since'), t2, t_gc))


# ================================================================ F3: hysteresis
def f3_flap():
    E = hv_env(test=failing()); b = E.bot; walk(E, [69500.]); s0 = G(b)['episode']['since']; ev0 = len(gate_events(b))
    for i in range(20): b.test_check = passing() if i % 2 == 0 else failing(); walk(E, [69500.])
    g = G(b)
    check('F3a. R3 flapping every step for 20 steps (the real ladder buys nothing): one episode, no new gate event, the brief openings counted',
          g['episode']['since'] == s0 and not g.get('episodes') and len(gate_events(b)) == ev0 and g['episode'].get('reopened') == 10, (len(g.get('episodes') or []), len(gate_events(b)) - ev0, g['episode'].get('reopened')))
    b.test_check = passing(); walk(E, [69500.]); t_open = E.T[0]; walk(E, [69500.], dt=HVG.HOLD_S / 2)
    held = bool(G(b).get('episode'))
    walk(E, [69500.], dt=HVG.HOLD_S / 2)
    g = G(b); eps = g.get('episodes') or []
    check('F3b. the gate stays open hvgate.HOLD_S: the episode ends then, dated when it opened ("passes again"), and the event says the gate opened',
          held and not g.get('episode') and len(eps) == 1 and near(eps[0]['until'], t_open) and eps[0]['why'] == 'המבחן עובר שוב'
          and any('שער המבחן R3 נפתח' in x for x in gate_events(b)[-2:]), (held, eps))
    E2 = hv_env(test=failing()); b2 = E2.bot; walk(E2, [69500.]); b2.test_check = none_r3(); walk(E2, [69500.]); walk(E2, [69500.], dt=HVG.HOLD_S)
    e2 = (G(b2).get('episodes') or [{}])[-1]
    check('F3c. the re-mark is not valid (R3 passed None) for hvgate.HOLD_S: the episode ends without saying the test passes again',
          e2.get('why') and 'עובר שוב' not in e2['why'] and 'אין תוצאה תקפה' in e2['why'], e2)
    E3 = hv_env(test=failing()); b3 = E3.bot; walk(E3, PATH[:5]); b3.set_harvest(mode='paused'); walk(E3, [68300.]); g3 = G(b3)
    E4 = hv_env(test=failing()); b4 = E4.bot; walk(E4, PATH[:5]); sw(b4, hv_test_gate=False); walk(E4, [68300.]); g4 = G(b4)
    check('F3d. the harvest leaves real money (paused), or the R3 gate itself is turned off: the episode ends at once (no hold), with why',
          not g3.get('episode') and (g3.get('episodes') or [{}])[-1].get('why') == 'הקציר לא בכסף אמיתי' and near(g3['episodes'][-1]['until'], E3.T[0])
          and not g4.get('episode') and 'hv_test_gate' in str((g4.get('episodes') or [{}])[-1].get('why')), (g3.get('episodes'), g4.get('episodes')))


# ================================================================ F4: the twin and the real ladder's other gates
def f4_gates():
    E = hv_env(test=failing()); b = E.bot; E.plan['risk'] = dict(block_entries=True, why=['בדיקה']); walk(E, PATH)
    Ep = G(b)['episode']
    check('F4a. the Risk Authority blocks entries while R3 fails: the real ladder would not buy either, so the twin buys nothing and the ledger '
          'credits R3 with no skipped buy; the panel says which gate holds', not Ep['skipped'] and not blocks(b, 'hv_test_would') and (Ep.get('also') or {}).get('code') == 'risk_block'
          and (Ep['also'].get('how') == 'stop'), (Ep.get('skipped'), Ep.get('also')))
    E2 = hv_env(test=failing()); b2 = E2.bot; b2.st['harvest']['buy_backoff_until'] = E2.T[0] + 7200.; walk(E2, PATH)
    check('F4b. the refusal\'s backoff (hv_backoff): no skipped buy', not G(b2)['episode']['skipped'] and G(b2)['episode']['also']['code'] == 'hv_backoff', G(b2)['episode'].get('also'))
    E3 = hv_env(test=failing()); b3 = E3.bot; walk(E3, PATH[:3]); r3_ = G(b3)['episode'].get('rest')
    b3.st['pauses']['test'] = 'בדיקה'; walk(E3, PATH[3:])
    S3 = G(b3)['episode']['skipped']
    check('F4c. a pause (the real executor keeps its resting buy and sends nothing new): the twin\'s buy resting at 68,600 fills there, the next level '
          '(67,228) is never placed', near(r3_, 68600., .01) and len(S3) == 1 and near(S3[0]['px'], 68600., .01) and G(b3)['episode']['also']['how'] == 'hold', (r3_, S3, G(b3)['episode'].get('also')))
    E4 = hv_env(test=failing()); b4 = E4.bot; E4.plan['harvest'].update(target_min=.08, target_real=True); walk(E4, PATH[:5])
    S4 = G(b4)['episode']['skipped']
    check('F4d. a promoted measured minimum target (target_real): the twin\'s lot is sent with it, as the real buy would be (68,600 x 1.08)',
          len(S4) == 1 and near(S4[0]['tp'], 68600. * 1.08, .05), S4)
    L = HV.Ladder(cash=300., fee=0.); fn = lambda p: .0009 * p; p_ = 300. / (5 * 1.02 * .0009) * 1.004
    n0 = L.n_allowed(p_, fn(p_)); a = HVG.n_sticky(L, p_, fn, keep=n0 + 1); b_ = HVG.n_sticky(L, p_, fn, keep=None); c_ = HVG.n_sticky(L, p_, fn, keep=n0 + 1, on=False)
    check('F4e. N as the real ladder keeps it (hv_n_sticky): the kept N while it is allowed within 0.5% of the price, the rule\'s N otherwise or when '
          'the switch is off; the executor keeps the twin\'s own', a == (n0 + 1, n0 + 1) and b_ == (n0, n0) and c_ == (n0, None) and G(b)['episode'].get('n_keep') is not None, (n0, a, b_, c_))
    E5 = hv_env(test=failing()); b5 = E5.bot; b5.st['loss_stop'] = dict(cum=0., peak=0., fills=[], since=E5.T[0], breached=dict(dd=5., limit=3.))
    n_ = len(blocks(b5, 'loss_stop_would')); q_ = b5._entry_gate('harvest', pauses=False, sync=False, quiet=True); n1 = len(blocks(b5, 'loss_stop_would'))
    b5._entry_gate('harvest', pauses=False, sync=False); n2 = len(blocks(b5, 'loss_stop_would'))
    check('F4f. the entry gate asked by the twin (quiet) writes no record (the loss stop in shadow writes its line only when the real path asks)', q_ is None and n1 == n_ and n2 == n_ + 1, (n_, n1, n2))


# ================================================================ F5: the gap attribution
def f5_gap():
    opp = dict(t0=1000, t1=1100, a=100., b=110., up=True, pct=10., net_pct=9.5, cls='5-10', minutes=100)
    B = [dict(t=1000 * 60. + 30, acct='main', sleeve='harvest', side='buy', code='hv_test_fail'), dict(t=1000 * 60. + 40, acct='main', sleeve='harvest', side='buy', code='hv_test_would', lot=3)]
    a = GA.attribute([opp], B, [], usd=100.)
    bc = a['by_code']
    check('F5. hv_test_would is a shadow record (kind would): a rise lost while R3 held the buys is the R3 gate\'s alone (its lost dollars are not split in '
          'half with its own what-would-have-happened record)', GA.GATES['hv_test_would']['kind'] == 'would' and 'hv_test_would' not in bc
          and near(bc['hv_test_fail']['lost_usd'], 9.5, 1e-6) and a['rows'][0]['stage'] == 'signal_blocked', bc)


# ================================================================ F6: a damaged paper state
def f6_corrupt():
    E = hv_env(test=failing()); b = E.bot; logs = []; b.log = lambda *a: logs.append(' '.join(str(x) for x in a))
    b.st['harvest']['gate'] = ['x']; walk(E, PATH[:5])
    g = G(b)
    check('F6a. h[\'gate\'] damaged (a list): repaired at once and logged once (not a traceback every step); the ledger then works (an episode, a '
          'skipped buy)', isinstance(b.st['harvest']['gate'], dict) and g.get('episode') and len(g['episode']['skipped']) == 1 and len(errs(logs)) == 1 and 'Traceback' not in errs(logs)[0], errs(logs))
    E2 = hv_env(test=failing()); b2 = E2.bot; logs2 = []; b2.log = lambda *a: logs2.append(' '.join(str(x) for x in a))
    b2.set_harvest(mode='off'); b2.st['harvest']['gate'] = ['x']; walk(E2, [69000.] * 5)
    check('F6b. the harvest off with a damaged h[\'gate\']: its step never raises (no "live harvest" error, so its dormant record is swept as usual)',
          not any('Traceback' in x for x in logs2) and len(errs(logs2)) == 1 and isinstance(b2.st['harvest']['gate'], dict), errs(logs2))
    E3 = hv_env(test=failing()); b3 = E3.bot; walk(E3, PATH[:5]); logs3 = []; b3.log = lambda *a: logs3.append(' '.join(str(x) for x in a))
    G(b3)['episode']['twin'] = 'x'; G(b3)['trio']['buy'] = 5; walk(E3, [68300.] * 5)
    v3 = b3.hv_view(b3.last_quote).get('gate') or {}
    check('F6c. a damaged episode or paper ladder is dropped (the others kept), logged once, and the panel still has its part',
          G(b3).get('episode') and isinstance(G(b3)['episode']['twin'], dict) and isinstance(G(b3)['trio']['buy'], dict) and len(errs(logs3)) == 1 and 'Traceback' not in errs(logs3)[0] and v3.get('ledger') is not None, (errs(logs3), list(G(b3))))


# ================================================================ F7: the next buy if the test passes
def f7_next():
    E = hv_env(test=failing()); b = E.bot; E.plan['harvest']['gate'] = False; walk(E, PATH[:3])
    v = b.hv_view(b.last_quote)
    check('F7a. D\'s daily gate closed and R3 failing: the real ladder\'s reason is D\'s gate, so no "if the test passes" line (it would not buy then either)',
          b.st['harvest'].get('no_buy_code') == 'hv_gate_closed' and 'next_if_pass' not in (v.get('gate') or {}), (b.st['harvest'].get('no_buy_code'), (v.get('gate') or {}).get('next_if_pass')))
    E2 = hv_env(test=failing()); b2 = E2.bot; E2.plan['risk'] = dict(block_entries=True, why=['בדיקה']); walk(E2, PATH[:3])
    N2 = (b2.hv_view(b2.last_quote).get('gate') or {}).get('next_if_pass') or {}
    E3 = hv_env(test=failing()); b3 = E3.bot; walk(E3, PATH[:3]); N3 = (b3.hv_view(b3.last_quote).get('gate') or {}).get('next_if_pass') or {}
    check('F7b. R3 is the reason: the line is there; another gate (the Risk Authority) that would still stop the buy is named in it (the page shows it)',
          N2.get('level') is not None and (N2.get('also') or {}).get('code') == 'risk_block' and N3.get('level') is not None and not N3.get('also')
          and 'function hvAlso(N)' in open(os.path.join(APP, 'live.html'), encoding='utf-8').read(), (N2, N3))


# ================================================================ F8: the optional loop families
def f8_fam():
    home = EG.make_home(); E = EG.import_engine(home); LPm = E.LP
    k0 = [r['key'] for r in E.TRL.rows() if str(r.get('key') or '').startswith('family|hv_r3')]
    inf = E.influence_view(); fr = [r.get('key') for r in inf.get('rows') or [] if r.get('kind') == 'family']
    check('F8a. with nothing recorded the engine does not register the R3 gate\'s three paper families at its start (TRL.count(\'loop\') does not grow '
          'by them) and the influence map does not list them', not k0 and not any(k in fr for k in HVG.FAM_KEY.values()) and 'v7' in fr, (k0, [k for k in fr if str(k).startswith('hv_r3')]))
    b = E.LVB; L_ = HV.Ladder(cash=100., fee=.0025); L_.mark(70000.)
    b.st.setdefault('harvest', dict(LB.HV_DEF))['gate'] = dict(trio={v: dict(L_.dump(), started=1., budget=100.) for v in HVG.VARIANTS})
    b.last_quote = dict(bid=69995., ask=70005., mid=70000.); vals = {}; n_ = E.hv_gate_vals(vals)
    k1 = [r['key'] for r in E.TRL.rows() if str(r.get('key') or '').startswith('family|hv_r3')]
    E.LOOP.record('2027-01-02', vals); fr2 = [r.get('key') for r in E.influence_view().get('rows') or [] if r.get('kind') == 'family']
    check('F8b. once the loop records them (their switches on), each is a trial in the register once and the influence map lists it', n_ == 3
          and sorted(k1) == sorted(f'family|{k}' for k in HVG.FAM_KEY.values()) and all(k in fr2 for k in HVG.FAM_KEY.values()), (k1, fr2))


# ================================================================ F9: a skipped lot written once, also across a crash
def f9_crash():
    E = hv_env(test=failing()); b = E.bot; walk(E, PATH[:3]); b.save()
    snap = open(os.path.join(b.dir, 'state.json'), encoding='utf-8').read()
    walk(E, PATH[3:5]); W0 = blocks(b, 'hv_test_would')
    open(os.path.join(b.dir, 'state.json'), 'w', encoding='utf-8').write(snap)          # the crash: the line is written, the state after it is not
    b2 = restart(E); walk(E, PATH[3:5]); W1 = blocks(b2, 'hv_test_would')
    S = G(b2)['episode']['skipped']
    check('F9. a crash after a skipped lot\'s line was written but before the state was saved: the restarted twin buys that lot again, and its line is '
          'not written a second time (the gap audit counts it once)', len(W0) == 1 and len(W1) == 1 and len(S) == 1 and S[0]['id'] == W0[0]['lot'], (W0, W1, S))


for n_, f_ in (('F1 stale', f1_stale), ('F1 restart', f1_restart), ('F1 seq', f1_seq), ('F2 since', f2_since), ('F3 flap', f3_flap), ('F4 gates', f4_gates),
               ('F5 gap', f5_gap), ('F6 corrupt', f6_corrupt), ('F7 next', f7_next), ('F8 families', f8_fam), ('F9 crash', f9_crash)):
    sect(n_, f_)
for h in HX.HOMES: EG.HOMES.append(h)
if HX.FAILS: EG.FAILS.extend(HX.FAILS)
EG.done()
