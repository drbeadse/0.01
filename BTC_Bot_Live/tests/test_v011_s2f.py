"""V0.11 stage 2, batch S2F: the goal and expectation cards (D7.3, D7.4, D14.4, D2.2, D3.3), the glide dial as an option of the owner (D1.4), the weight-0 forward
log of B7.5-4h (PREREG-2 O2 (b)) and the "not vault-grade" note of the G1 rule (O13 (a)).

The executor itself (LiveBot on its own RealVenue) runs against an in-process CEX.IO on a simulated clock (s2c_scen.py, s2e_scen.py, s2f_scen.py), and the engine in a
throwaway folder. No internet, no keys, no real orders; synthetic prices only: no stored market data is read (the plan check uses the frozen engine's own daily
targets up to 2025-12-08; the cards' numbers are compared with the text of the V0.11 research files, which is computed on nothing).

Each section stands alone. A = the equivalence with the code before this batch (tests/fixtures/s2f_base.json.gz, recorded on it), B = the glide in the executor, C = the
glide in the engine (plan, governance, privacy), D = the band, E = the cards and the G1 note, F = the registry and the documents, G = the fix round of its check."""
import os, sys, json, time, math, random, re, shutil, tempfile, traceback, csv, gzip
here = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(here, '..'); APP = os.path.join(ROOT, 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'; os.environ.setdefault('BOT_HALT_MODE', 'warn')
os.fsync = lambda fd: None                                          # thousands of state writes; the durability itself is stage 0's test
import s2c_scen as SC, s2e_scen as SE, s2f_scen as SF
FAILED = []


def check(name, ok, info=None):
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else ' ' + str(info)[:1500]), flush=True)
    if not ok: FAILED.append(name)


def sect(name, fn):
    try: fn()
    except Exception: check(name + ' (ran without an error)', False, traceback.format_exc()[-1500:])


def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()
def run(b, sim, k, dt, pl):
    for _ in range(k): SC.step(b, sim, dt=dt, plan=pl)
def settle(b, sim, pl, k=130, dt=20.): run(b, sim, k, dt, pl)          # a chase of the core on a flat price: its half hour passes and it crosses
def share(b, sim): return float(b.st['core']['btc']) * sim.mid() / b.equity(b.last_quote)
def orders(x, side, since=0.): return [o for o in x.orders_ if o['side'] == side and o['t'] > since]


# ================================================================ A. nothing changed by default: off and shadow, each halt mode, two dials of the owner
def a_equiv():
    B = SF.base()['runs']; bad = []; n = 0; W = {}
    for sw in ('off', 'shadow'):
        for hm, d in SF.CASES:
            r, b, _ = SF.run(hm, d, enforce=dict(glide=sw), cfg=dict(glide_monthly=5.)); k = SF.name(hm, d); n += len(r['orders']); bad += [(sw, k, q) for q in B[k] if B[k][q] != r.get(q)]; W[sw, k] = b.st.get('glide')
    check(f'A1. six compressed days with every module in real money, under halt_mode warn, entry and stop, at the owner\'s dial 1 and 0.6: with the glide off, and in shadow with a plan, every order, cancel, book, halt and journal line is the one of the code before this batch ({n} orders)', not bad and n > 200, bad[:6])
    w = W['shadow', 'warn:1'] or {}; w6 = W['shadow', 'warn:0.6'] or {}
    check('A2. the shadow is not empty: one line a decision day of what the core would hold less, and none where the owner\'s own dial is lower; off keeps nothing',
          len(w.get('would') or []) >= 4 and all(.75 <= r['g'] < 1 and r['less_usd'] >= 0 and r['mode'] == 'shadow' for r in w['would']) and sum(r['less_usd'] > 0 for r in w['would']) >= 4 and len({r['day'] for r in w['would']}) == len(w['would']) and w6.get('would') and not any(r['less_usd'] for r in w6['would']) and w6.get('g') and all(W['off', k] is None for k in ('warn:1', 'stop:0.6')), (w, w6))


def a_on():
    """on, with a plan so large that the glide is 1: also the same orders; and on with a low one: only the exposure is lower"""
    B = SF.base()['runs']; bad = []; low = {}
    for hm, d in SF.CASES:
        r, _, _ = SF.run(hm, d, enforce=dict(glide='on'), cfg=dict(glide_monthly=1e6)); k = SF.name(hm, d); bad += [(k, q) for q in B[k] if B[k][q] != r.get(q)]
    check('A3. on, while the deposits are large against the account (the glide is 1): the same orders in all six cases', not bad, bad[:6])
    top = []
    def watch(b):
        q = b.last_quote; t = b.st['core'].get('target')
        if q and t is not None and not b.st['core'].get('pending') and not b.st['chases']: top.append((share(b, S_), float(t) * .75))
    for hm in ('warn', 'stop'):
        S_ = None; LB = None
        r, b, x = SF.run(hm, 1., enforce=dict(glide='on'), cfg=dict(glide_monthly=0.)); low[hm] = r
        q0 = sum(o[7] for o in B[hm + ':1']['orders'] if o[1] == 'BUY'); q1 = sum(o[7] for o in r['orders'] if o[1] == 'BUY'); low[hm] = (round(q1 / q0, 3), r['halts'] == B[hm + ':1']['halts'], r['core'], B[hm + ':1']['core'])
    check('A4. on, with no deposits (the glide is 0.75): less is bought, and no halt is added', all(v[0] < .98 and v[1] for v in low.values()), low)


# ================================================================ B. the glide in the executor
def b_math():
    import goalcards as GC
    g = GC.glide; r = [g(1000, 0), g(1000, 10), g(1080, 10), g(2160, 10), g(1e9, 10), g(500, 10)]
    check('B1. the dial of D1.4: 0.75 x (1 + 36 deposits / value), never over 1 and never under 0.75; it starts to bind at three times the plan', r[0] == .75 and r[1] == r[2] == r[5] == 1. and abs(r[3] - .875) < 1e-12 and .75 <= r[4] < .751 and GC.binds_over(10) == 1080 and g(1080.01, 10) < 1, r)
    check('B2. without a value or a plan there is no dial (never a guess)', all(v is None for v in (g(None, 5), g(0, 5), g(-3, 5), g(1000, None), g(1000, -1), g(float('nan'), 5), g(1000, float('inf')), g('x', 5))), None)


def glider(m=0., mode='off', target=1., usd=1000., **kw):
    LB, sim, x, b = SE.real(7, flat=True, usd=usd, enforce=dict(glide=mode), cfg=dict(kw.pop('cfg', None) or {}, glide_monthly=m), **kw); settle(b, sim, SE.plan(sim, target, 0)); return LB, sim, x, b


def b_on():
    LB, sim, x, b = glider(); s0 = share(b, sim); t0 = sim.t; b.cfg['enforce'] = dict(glide='on'); SC.step(b, sim, plan=SE.plan(sim, 1., 0)); settle(b, sim, SE.plan(sim, 1., 0)); s1 = share(b, sim); sell = orders(x, 'SELL', t0); ev = [e for e in b.st.get('events') or [] if 'גלישה' in str(e)]
    check('B3. the owner\'s click to on, inside the day: the core is sized again at once, sells down to 0.75 of the target and buys nothing', s0 > .97 and abs(s1 - .75) < .02 and sell and not orders(x, 'BUY', t0) and b.dial() == .75 and b.dial_own() == 1. and len(ev) == 1, (s0, s1, len(sell), ev))
    n = len(x.orders_); run(b, sim, 200, 60., SE.plan(sim, 1., 0)); check('B4. and that is all for the day: no second order', len(x.orders_) == n, len(x.orders_) - n)
    t1 = sim.t; b.cfg['enforce'] = dict(glide='off'); settle(b, sim, SE.plan(sim, 1., 0)); a = len(orders(x, 'BUY', t1)); settle(b, sim, SE.plan(sim, .9, 1)); s2 = share(b, sim)
    check('B5. leaving on: nothing is bought inside the day; the next decision is sized with the owner\'s own dial', a == 0 and abs(s2 - .9) < .02 and list(b.st['glide']) == ['would'] and {r['mode'] for r in b.st['glide']['would']} == {'on'}, (a, s2, b.st.get('glide')))
    LB, sim, x, b = glider(cfg=dict(risk_dial=.6)); n = len(x.orders_); s0 = share(b, sim); b.cfg['enforce'] = dict(glide='on'); settle(b, sim, SE.plan(sim, 1., 0)); check('B6. an owner\'s dial that is lower than the glide stays the one in force, and nothing is traded', abs(s0 - .6) < .02 and b.dial() == .6 and len(x.orders_) == n, (s0, b.dial(), len(x.orders_) - n))


def b_day():
    LB, sim, x, b = glider(5., 'on'); g0 = b.st['glide']['g']; s0 = share(b, sim); W0 = b.st['glide']['equity']; x.usd += 500.; b.st.setdefault('flows', []); n = len(x.orders_); run(b, sim, 90, 60., SE.plan(sim, 1., 0)); g1 = b.st['glide']['g']
    settle(b, sim, SE.plan(sim, .99, 1)); g2 = b.st['glide']['g']; e = b.equity(b.last_quote)
    check('B7. taken once a decision day: money that arrives inside the day does not move it; the next decision takes the new value of the account', abs(g0 - .75 * (1 + 180 / W0)) < 1e-6 and abs(s0 - g0) < .02 and g1 == g0 and abs(g2 - .75 * (1 + 180 / e)) < 2e-3 and g2 < g0, (g0, g1, g2, W0, e))
    t0 = sim.t; b.cfg['glide_monthly'] = 0.; settle(b, sim, SE.plan(sim, .99, 1)); g3 = b.st['glide']['g']; s3 = share(b, sim); sold = len(orders(x, 'SELL', t0)); b.cfg['glide_monthly'] = 5.; t1 = sim.t; settle(b, sim, SE.plan(sim, .99, 1)); g4 = b.st['glide']['g']; bought = len(orders(x, 'BUY', t1)); settle(b, sim, SE.plan(sim, 1., 2)); g5 = b.st['glide']['g']
    b.cfg['glide_monthly'] = 4.9; q = {k: v * .5 if k in ('bid', 'ask', 'mid') else v for k, v in b.last_quote.items()}; b.last_quote = q; b._glide_step(q); low = min(1., .75 * (1 + 36 * 4.9 / b.equity(q))); check('B8b. a plan lowered inside a day in which the account fell: the dial does not go up before the next decision', b.st['glide']['monthly_deposit'] == 4.9 and low > g5 + .05 and b.st['glide']['g'] == g5, (low, g5, b.st['glide']['g']))
    check('B8. a plan the owner lowers lowers it at once and the core sells; a plan he raises waits for the next decision', g3 == .75 and abs(s3 - .7425) < .02 and sold and g4 == .75 and not bought and g5 > .8, (g3, s3, sold, g4, bought, g5))


def b_faults():
    import goalcards as GC
    LB, sim, x, b = glider(0., 'on'); s0 = share(b, sim); b.cfg['glide_monthly'] = None; settle(b, sim, SE.plan(sim, .98, 1)); w1 = b.st['glide']['why']; d1 = b.dial(); s1 = share(b, sim)
    check('B9. the plan is gone (a file that cannot be read): the dial of before stays, it does not go back up, and the reason is written', abs(s0 - .75) < .02 and w1 == 'no_plan' and d1 == .75 and s1 < .76, (s0, w1, d1, s1))
    b.cfg['glide_monthly'] = 5.; g = GC.glide
    try:
        GC.glide = lambda *a: 1 / 0; settle(b, sim, SE.plan(sim, .96, 2)); d2 = b.dial(); settle(b, sim, SE.plan(sim, 0., 3)); s2 = float(b.st['core']['btc'])
        GC.glide = lambda *a: None; settle(b, sim, SE.plan(sim, 0., 4)); w2 = b.st['glide']['why']
    finally: GC.glide = g
    check('B10. an error inside it: the dial of before stays, and an exit of the core goes out in full', d2 == .75 and s2 < 1e-6 and w2 == 'no_equity', (d2, s2, w2))
    out = []
    for broken in ('x', [1], dict(g='x', day='2027-01-15'), dict(g=None), dict(g=-5., day='2027-01-15', monthly_deposit='?')):
        LB, sim, x, b = glider(0., 'off'); b.cfg['enforce'] = dict(glide='on'); b.st['glide'] = broken
        try: d0 = b.dial(); settle(b, sim, SE.plan(sim, 1., 0), k=40); settle(b, sim, SE.plan(sim, .97, 1)); out.append((0 < d0 <= 1. and .05 <= b.dial() <= 1., abs(share(b, sim) - .97 * .75) < .02))
        except Exception as e: out.append(repr(e)[:80])
    check('B11. a broken record of it in the books: no error, a dial between the two bounds, and the next decision is right again', all(o == (True, True) for o in out), out)
    LB, sim, x, b = glider(None, 'on'); check('B12. on without a plan (a switch written by hand in config.json): not computed, said so, and the owner\'s own dial rules', b.dial() == 1. and b.st['glide']['why'] == 'no_plan' and abs(share(b, sim) - 1.) < .03, (b.dial(), b.st['glide']))


def b_never():
    LB, sim, x, b = glider(5., 'on'); rnd = random.Random(3); bad = 0
    for _ in range(4000):
        own = rnd.choice((1., .05, rnd.uniform(.05, 1.))); g = rnd.choice((None, 0., 1., 7., -1., rnd.uniform(.5, 1.2))); b.cfg['risk_dial'] = own; b.st['glide'] = dict(g=g); m = rnd.choice(('off', 'shadow', 'on')); b.cfg['enforce'] = dict(glide=m); d = b.dial(); bad += d > own + 1e-12 or d < .05 - 1e-12 or (m != 'on' and d != own)
    check('B13. 4,000 states drawn at random: the exposure is never above the owner\'s own, and off and shadow never change it', bad == 0, bad)


def b_page():
    LB, sim, x, b = glider(0., 'on'); b._publish(b.last_quote); r = b.status['risk']; j = b.set_risk(risk_dial=r['dial'], max_order_usd=0.); own = b.cfg['risk_dial']; b.cfg['enforce'] = dict(glide='off'); b._publish(b.last_quote); r2 = b.status['risk']
    check('B14. the live page shows and saves the owner\'s own dial (saving the page does not freeze the glide\'s number into it), and the glide beside it only while it is not off', r['dial'] == 1. and r['glide'] == dict(mode='on', dial=.75) and j['ok'] and own == 1. and 'glide' not in r2, (r, own, r2))
    LB, sim, x, b = glider(0., 'on'); b.curves = dict(halt=dict(curve=[[0., .6], [4000., .6]]), warn=dict(curve=[[0., .8], [4000., .8]])); settle(b, sim, SE.plan(sim, 1., 0), k=40); g = b.st.get('guard') or {}
    b.cfg['risk_dial'] = .5; settle(b, sim, SE.plan(sim, 1., 0), k=40); g2 = b.st.get('guard') or {}
    check('B15. the expectation lines stay on the owner\'s dial: the glide moves none of them (a tighter line than the measured one would halt entries for no reason)', abs(g.get('halt_floor', 0) - .6) < 1e-6 and abs(g.get('warn_floor', 0) - .8) < 1e-6 and abs(g2.get('halt_floor', 0) - .8) < 1e-6, (g, g2))
    b.cfg.update(risk_dial=1.); v = b.glide_view(); b.cfg['enforce'] = dict(glide='off'); b.st.pop('glide', None); v0 = b.glide_view()
    check('B16. the page\'s facts: what is in force, and while it is off what it would be now', v['mode'] == 'on' and v['g'] == .75 and v['dial'] == .75 and v['dial_own'] == 1. and v0['mode'] == 'off' and v0['g'] == .75 and v0['dial'] == 1. and v0['less_usd'] > 200, (v, v0))


def b_road():
    """the click, with a fresh plan, with a plan that has no target, and with an engine that stopped sending: the glide goes the road of the owner's own dial"""
    out = {}; pl = {'fresh': lambda sim: SE.plan(sim, 1., 0), 'no target': lambda sim: SE.plan(sim, None, 0)}
    for kind in ('fresh', 'no target', 'silent'):
        for how in ('own', 'glide'):
            LB, sim, x, b = glider(); t0 = sim.t; n = len(x.orders_)
            if how == 'own': b.set_risk(risk_dial=.75)
            else: b.cfg['enforce'] = dict(glide='on')
            if kind == 'silent':
                for _ in range(150): sim.advance(20.); b.px_live = (sim.mid(), sim.t); b.step()          # (no set_plan)
                held = share(b, sim); settle(b, sim, SE.plan(sim, 1., 0))
            else: held = None; settle(b, sim, pl[kind](sim))
            out[kind, how] = [(round(o['t'] - t0), o['side'], o['type'], round(o['qty'], 8), o['price'], o['status']) for o in x.orders_[n:]], round(share(b, sim), 4), held
    check('B17. the sale after the click is the one that follows the owner\'s own lower dial, order for order: with a plan, with a plan that has no target, and when the engine stops sending and comes back', all(out[k, 'own'] == out[k, 'glide'] and abs(out[k, 'glide'][1] - .75) < .02 and all(o[1] == 'SELL' for o in out[k, 'glide'][0]) for k in ('fresh', 'no target', 'silent')), out)


# ================================================================ C. the glide in the engine: the plan, the governance, what is private
_E = {}
def engine():
    """the engine in a throwaway folder (once for this file)"""
    if 'E' in _E: return _E['E']
    from eng993 import make_home, import_engine
    h = make_home(dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False))); E = import_engine(h); E.tg = lambda *a, **k: _E.setdefault('tg', []).append(str(a[0]) if a else ''); _E['E'] = E; return E


def rig(plan=None, mode='off', **kw):
    E = engine(); LB, sim, x, b = SE.real(7, flat=True, enforce=dict(glide=mode), **kw); settle(b, sim, SE.plan(sim, 1., 0)); E.ACCTS.clear(); E.ACCTS['main'] = b; E.LVB = b; _E['tg'] = []
    for f in ('glide.json', 'enforce_set.json', 'rules_log.jsonl', 'approvals.jsonl', 'manifest.json', 'overrides.jsonl'):
        if os.path.exists(f'{E.HOME}/state/{f}'): os.remove(f'{E.HOME}/state/{f}')
    E.conf.setdefault('enforce', {}).update(glide=mode); E.conf['monthly_deposit'] = 0; b.cfg['enforce'] = dict(E.conf['enforce'])
    with E.GOV_LK: G = E._gov_load(); G['pending'].clear(); G['done'] = []; E._gov_save(G)
    if plan is not None: E.glide_store(plan)
    return E, b, sim, x


def pend(E): return sorted(E._gov_load()['pending'])
def due(E, k):
    with E.GOV_LK: G = E._gov_load(); G['pending'][k]['at'] = 0; E._gov_save(G)
    E.gov_tick()


def c_routes():
    E, b, sim, x = rig(); C = E.CNSN.CLICK; K = 'enforce.glide'
    r0 = E.rules_set(dict(key=K, value='on')); r1 = E.rules_set(dict(key=K, value='on', confirm=C)); r2 = E.safety_switch_set(dict(scope='enforce', key='glide', value='on', reason='ההחלטה שלי')); m = E.EN('glide')
    check('C1. it is not turned on without the owner\'s own deposit plan, on either page', r0.get('need_confirm') and r1.get('code') == r2.get('code') == 'no_plan' and not r1['ok'] and m == 'off' and b.dial() == 1., (r0, r1, r2, m))
    p0 = E.glide_set(dict(monthly=0)); p1 = E.glide_set(dict(monthly=0, confirm=C)); r3 = E.rules_set(dict(key=K, value='on', confirm=C)); settle(b, sim, SE.plan(sim, 1., 0)); s = share(b, sim)
    check('C2. with a plan (0 = no deposits) and his click it is on at once (it only lowers the exposure), and the real account sells down', p0.get('need_confirm') and p1['ok'] and r3['ok'] and not r3.get('pending') and E.EN('glide') == 'on' and b.cfg['glide_monthly'] == 0. and abs(s - .75) < .02, (p0, p1, r3, s))
    sg = E.conf['enforce'].get('switch_gov'); rg = E.ES('rules_gov', True)
    try:
        E.conf['enforce']['switch_gov'] = 'off'; E.conf.setdefault('engine_safety', {})['rules_gov'] = False
        a1 = E.rules_set(dict(key=K, value='shadow', confirm=C)); a2 = E.safety_switch_set(dict(scope='enforce', key='glide', value='off', reason='ההחלטה שלי')); a3 = E.safety_switch_set(dict(scope='enforce', key='glide', value='off')); w = pend(E); m = E.EN('glide'); at = [E._gov_load()['pending'][k]['at'] - time.time() for k in w]
    finally: E.conf['enforce']['switch_gov'] = sg; E.conf['engine_safety']['rules_gov'] = rg
    check('C3. leaving on raises the exposure: 24 hours on both pages, also with the governance of the other switches turned off; no reason, no request', a1.get('pending') and a2.get('pending') and not a3['ok'] and w == ['rules:main:enforce.glide', 'safety:enforce:main:glide'] and m == 'on' and b.dial() == .75 and all(86000 < t < 86461 for t in at), (a1, a2, a3, w, m, at))
    E.gov_cancel('safety:enforce:main:glide', 'x'); due(E, 'rules:main:enforce.glide'); check('C4. after the 24 hours it is applied, by the same setter', E.EN('glide') == 'shadow' and b.dial() == 1. and pend(E) == [], (E.EN('glide'), pend(E), E.gov_of('rules:main:enforce.glide')))
    r4 = E.rules_set(dict(key=K, value='off', confirm=C)); r5 = E.rules_set(dict(key=K, value='shadow', confirm=C)); check('C5. between off and shadow, which do the same with money, nothing waits', r4['ok'] and not r4.get('pending') and r5['ok'] and not r5.get('pending') and E.EN('glide') == 'shadow', (r4, r5))
    bad = [E.rules_set(dict(key=K, value=v, confirm=C)) for v in ('yes', 1, True, None)]; check('C6. a value that is not one of its modes is refused', not any(r['ok'] for r in bad) and E.EN('glide') == 'shadow', bad)


def c_plan():
    E, b, sim, x = rig(5.); C = E.CNSN.CLICK; E.rules_set(dict(key='enforce.glide', value='on', confirm=C)); settle(b, sim, SE.plan(sim, 1., 0), k=60); d0 = b.dial()
    r1 = E.glide_set(dict(monthly=10, confirm=C)); w = pend(E); d1 = E.glide_plan(); r1b = E.glide_set(dict(monthly=10, confirm=C)); a0 = E._gov_load()['pending']['glide:plan']; r1c = E.glide_set(dict(monthly=8, confirm=C)); a1 = E._gov_load()['pending']['glide:plan']; time.sleep(1.1); r1d = E.glide_set(dict(monthly=20, confirm=C)); a2 = E._gov_load()['pending']['glide:plan']
    check('C7. a higher plan while it is on waits 24 hours; asked again it is the same request; a lower raise keeps the clock and a higher one starts its own', r1.get('pending') and w == ['glide:plan'] and d1 == 5. and r1b.get('already') and r1c.get('clock_kept') and a1['args']['monthly_deposit'] == 8. and a1['at'] == a0['at'] and a2['args']['monthly_deposit'] == 20. and a2['at'] > a0['at'], (r1, w, d1, r1b, r1c, a0, a1, a2))
    r2 = E.glide_set(dict(monthly=2, confirm=C)); w2 = pend(E); settle(b, sim, SE.plan(sim, 1., 0)); d2 = b.dial()
    check('C8. a lower plan holds at once and ends the raise that waited', r2['ok'] and not r2.get('pending') and r2.get('cancelled') and w2 == [] and E.glide_plan() == 2. and d2 < d0 - .03 and abs(share(b, sim) - d2) < .02, (r2, w2, d0, d2))
    E.glide_set(dict(monthly=9, confirm=C)); due(E, 'glide:plan'); g0 = b.dial(); run(b, sim, 5, 60., SE.plan(sim, 1., 0)); g1 = b.dial(); settle(b, sim, SE.plan(sim, .99, 1)); g2 = b.dial(); check('C9. a raise that came due is stored, and the exposure rises only at the next decision', E.glide_plan() == 9. and b.cfg['glide_monthly'] == 9. and g0 == g1 == d2 and g2 > g1 and pend(E) == [], (E.glide_plan(), g0, g1, g2, pend(E)))
    bad = [E.glide_set(dict(monthly=v, confirm=C)) for v in (-1, 1e7, 'x', None, float('nan'), float('inf'))]; check('C10. what is not an amount is refused and nothing changes', not any(r.get('ok') for r in bad) and E.glide_plan() == 9., bad)
    bad = [E.glide_set(dict(monthly=8, **q)) for q in ({}, dict(confirm=''), dict(confirm=False), dict(confirm='yes'))]; check('C10b. without his click no plan is stored', all(r.get('need_confirm') and not r.get('ok') for r in bad) and E.glide_plan() == 9., bad)
    p = f'{E.HOME}/state/glide.json'; E.conf['monthly_deposit'] = 9; open(p, 'w').write('{broken'); n = E.glide_plan(); os.remove(p); c = E.glide_plan(); E.conf['monthly_deposit'] = 0; z = E.glide_plan(); E.conf['monthly_deposit'] = 'x'; q = E.glide_plan(); E.conf['monthly_deposit'] = 0
    check('C11. a plan file that cannot be read is "not known", never replaced by another number (not even by the approved one, in config.json); without a file config.json\'s monthly_deposit holds when it is the approved plan, and 0 there is "not set"', n is None and c == 9. and z is None and q is None, (n, c, z, q))
    wj = E.wjson
    def full(*a, **k): raise OSError('disk full')
    try: E.wjson = full; r = E.glide_store(3)
    finally: E.wjson = wj
    check('C12. a plan that could not be written says so', not r['ok'] and r['code'] == 'not_saved', r); E.glide_store(4.); m = E.acct_cfg('main').get('glide_monthly', '-'); o = E.acct_cfg('sub1').get('glide_monthly', '-'); check('C13. after a restart the main account gets the plan, and only it (the deposits go there)', m == 4. and o == '-', (m, o))


def c_private():
    import privacy as PV
    E, b, sim, x = rig(5.); C = E.CNSN.CLICK; E.rules_set(dict(key='enforce.glide', value='on', confirm=C)); amt = 7313.77; E.glide_set(dict(monthly=amt, confirm=C)); g = json.dumps(E.gov_of('glide:plan')['pending'].get('he'), ensure_ascii=False); E.glide_set(dict(monthly=4.37, confirm=C)); settle(b, sim, SE.plan(sim, 1., 0), k=60)
    rows = json.dumps(E.rules_view(), ensure_ascii=False, default=str); log = open(f'{E.HOME}/state/rules_log.jsonl', encoding='utf-8').read(); tg = json.dumps(_E['tg'], ensure_ascii=False); ev = json.dumps(b.st.get('events') or [], ensure_ascii=False)
    check('C14. the plan\'s amount is in no request text, message, log line, event or public view', not any(a in t for a in ('7313', '7,313', '4.37') for t in (g, rows, log, tg, ev)) and 'glide.plan' in log and 'גלישה' in tg, [a for a in ('7313', '4.37') for t in (g, rows, log, tg, ev) if a in t])
    ks = {k: PV.kind(k) if hasattr(PV, 'kind') else None for k in ('monthly_deposit', 'less_usd', 'equity', 'dep90_usd')}; check('C15. where the amounts are kept, the export knows them as an account\'s amounts; the engine\'s view of the cards is not a public view', all(v == 'amount' for v in ks.values()) and not PV.PUBLIC.match('state/glide.json') and not PV.VIEW_PUBLIC.match('goalcards') and not PV.VIEW_PUBLIC.match('api_goalcards') and PV.PUBLIC.match('data/bandpid/log.jsonl'), ks)


def c_v7():
    """V7ns's target does not see any of it: the plan of the core with the glide off and on, bit for bit"""
    import numpy as np, pandas as pd
    E = engine(); LB, sim, x = SC.world(6, flat=True, btc=.01, usd=500., p0=50000.); sim.t = time.time(); sim.t0 = sim.t - 100; x.last_t = sim.t; b = SC.bot(LB, sim, x, cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False), glide_monthly=0.)); b.st['core']['btc'] = .01; b.st['started_at'] = sim.t - 86400 * 40; b.st['start_equity'] = 1000.; SC.step(b, sim)
    ix = pd.date_range(end=pd.Timestamp.now(tz='UTC').floor('min') - pd.Timedelta(minutes=1), periods=3 * 1440, freq='1min'); c = np.full(len(ix), 50000.); M = pd.DataFrame(dict(open=c, high=c, low=c, close=c, volume=1.), index=ix); T = dict(v=[.5, .5]); D0 = [time.strftime('%Y-%m-%d', time.gmtime(time.time() - 86400 * k)) for k in (1, 0)]
    def stub(m, pr, I_, F, start, capital, short=0., roll=0., pcost=.001, bot=None):
        return dict(order=dict(state=0, level=0., notional=0., placed_or_filled=0, setting={}), days=pd.DataFrame(dict(target=T['v']), index=pd.to_datetime(D0).tz_localize('UTC')), cash=500., btc=.01, bid_btc=0., short_btc=0., short_entry=None, gate=True, L=pd.DataFrame(columns=['time', 'track', 'side', 'price', 'usd']))
    sv = (E.decide_rt, E.harvest_inputs); E.decide_rt = stub; E.harvest_inputs = lambda pr: None; E.ACCTS.clear(); E.ACCTS['main'] = b; E.LVB = b; E.OCHM.update(H=None, alert_day=None, rel={})
    try:
        def plan(): E.live_plan_one(b, M, dict(day=D0[1], onchain={}, d=None), dict(b5=M), None, 50000., int(ix[-1].timestamp()), labt=[], extra=dict(cycle_id='c', parts=dict(dq='ok', risk='ok', state='ok'))); return json.dumps(b.plan['twin'], sort_keys=True, default=str), b.plan['twin']['core_target']
        rows = [r for r in json.load(gzip.open(os.path.join(here, 'fixtures', 'v7ns_daily_2014_2025.json.gz'), 'rt'))['rows'] if r[0] <= '2025-12-08']; ch = [(float(a[2]), float(q[2])) for a, q in zip(rows, rows[1:]) if a[2] != q[2]]; bad = 0
        for v in ch:
            T['v'] = list(v); b.cfg['enforce'] = dict(glide='off'); b.st.pop('glide', None); p0 = plan(); b.cfg['enforce'] = dict(glide='on'); b.st['glide'] = dict(g=.75, mode='on'); p1 = plan(); bad += p0 != p1 or p1[1] != v[1]
        check(f'C16. each of the {len(ch)} changes of V7ns\'s daily target from {rows[0][0]} to {rows[-1][0]}: the plan with the glide on is the plan without it, bit for bit (the dial works after the target)', bad == 0 and len(ch) >= 150 and b.dial() == .75, (bad, len(ch)))
    finally: E.decide_rt, E.harvest_inputs = sv


# ================================================================ D. the band of B7.5-4h: a forward log with weight 0
def prices(n, seed=1, t0='2024-01-01'):
    """hourly closes with a volatility that clusters (nothing else)"""
    import numpy as np, pandas as pd
    r = np.random.default_rng(seed); v = np.empty(n); s = 0.
    for i in range(n): s = .985 * s + .17 * r.standard_normal(); v[i] = .004 * math.exp(s / 2)
    return pd.Series(20000 * np.exp(np.cumsum(v * r.standard_normal(n))), index=pd.date_range(t0, periods=n, freq='1h', tz='UTC'))


def reference(s):
    """the band written again from PREREG.md B7.5 and b7_forecasts._pid, all at once on arrays and with numpy's own quantiles (the port goes hour by hour)"""
    import numpy as np
    c = s.values; N = len(c); h = 4; r = np.r_[0., np.diff(np.log(c))]; s2 = float(np.var(r[:500])); sg = np.empty(N)
    for i, x in enumerate(r): s2 = .94 * s2 + .06 * x * x; sg[i] = math.sqrt(s2)
    lc = np.log(c); z = np.full(N, np.nan); z[:N - h] = (lc[h:] - lc[:-h]) / (sg[:N - h] * 2.); wk = np.asarray(s.index.dayofweek >= 5, float); KI = 10.; T = 93006; Cs = 2 / math.pi * (math.ceil(KI * math.log(T)) - 1 / math.log(T)); den = math.exp(-1.2815515655446004 ** 2 / 2) / math.sqrt(2 * math.pi); eta = .005 / (2 * den)
    J = range(2880, N); q = np.full(N, np.nan); Q = np.full((N, 3), np.nan); X = {}; miss = {}; qt = None; E = 0.; nu = 0; integ = 0.; m = [0., 0., 0.]; P = []; S = []; b = np.zeros(6); act = False
    for j in J:
        o = j - h
        if o in miss:
            e = miss[o]; qt += eta * (e - .2); E += e - .2; nu += 1; a = E * math.log(nu + 1) / (Cs * (nu + 1)); integ = KI * math.tan(max(-math.pi / 2 * .999, min(math.pi / 2 * .999, a))); m = [e] + m[:2]; P.append(X[o]); S.append(abs(z[o] - Q[o, 1]))
            if len(P) >= 1000 and (len(P) % 24 == 0 or not act):
                A = np.array(P); b = np.linalg.solve(A.T @ A + 1e-8 * np.eye(6), A.T @ np.array(S))
                if not act: qt -= float((A @ b).mean()); act = True
        X[j] = np.array([1., 100 * sg[j], *m, wk[j]]); pool = z[max(0, j - h - 2 - 8760 + 1): j - h - 2 + 1]; pool = pool[np.isfinite(pool)]          # a sample enters two hours after it closed
        if len(pool) < 2000: continue
        Q[j] = np.quantile(pool, [.1, .5, .9]); qt = (Q[j, 2] - Q[j, 0]) / 2 if qt is None else qt; q[j] = max(0., qt + integ + (float(X[j] @ b) if act else 0.)); miss[j] = 1. if np.isfinite(z[j]) and abs(z[j] - Q[j, 1]) > q[j] else 0.
    return q, Q, sg


def d_port():
    import numpy as np, bandpid as BP
    s = prices(12500); q, Q, sg = reference(s); f = BP.Pid4(); r = np.r_[0., np.diff(np.log(s.values))]; f.s2 = float(np.var(r[:500])); out = [f.step(float(x), t.dayofweek >= 5) for t, x in s.items()]
    ok = [i for i in range(len(s)) if out[i]]; dq = max(abs(out[i]['q'] - q[i]) for i in ok); dQ = max(max(abs(out[i][k] - Q[i, j]) for j, k in enumerate(('q10', 'c', 'q90'))) for i in ok)
    check(f'D1. the hour-by-hour forecaster is the registered one: {len(ok):,} bands on synthetic prices, against the same rules written again on whole arrays', len(ok) == int(np.isfinite(q).sum()) > 9000 and dq < 1e-9 and dQ < 1e-9 and f.active and abs(BP.CSAT - 73.1556) < 1e-3, (len(ok), int(np.isfinite(q).sum()), dq, dQ))
    f2 = BP.Pid4(); o2 = f2.warm(s.values, (s.index.dayofweek >= 5).tolist()); check('D2. the history taken at once (the start of a process) ends in the same state', o2['q'] == out[-1]['q'] and o2['c'] == out[-1]['c'], (o2, out[-1]))
    p = s.values.copy(); p[9000:] *= 1.5; f3 = BP.Pid4(); f3.s2 = f.s2 if False else float(np.var(r[:500])); o3 = [f3.step(float(x), t.dayofweek >= 5) for t, x in zip(s.index, p)]
    check('D3. nothing of the future: prices changed from an hour on change no band written before it', all((a is None and b is None) or (a['q'], a['c'], a['sig']) == (b['q'], b['c'], b['sig']) for a, b in zip(out[:9000], o3[:9000])) and out[9100]['q'] != o3[9100]['q'], None)


def minutes(s, upto=None, tail=0):
    """a minute frame whose hour ends at the labels of s: minutes at :00, :30 and :59 of each hour (the band reads only the last one)"""
    import pandas as pd
    a = s if upto is None else s[:upto]; ix = a.index; x = pd.concat([pd.Series(a.values * k, index=ix - pd.Timedelta(minutes=m)) for m, k in ((60, .97), (30, 1.03), (1, 1.))]).sort_index()
    if tail: e = ix[-1]; x = pd.concat([x, pd.Series([float(a.iloc[-1]) * 1.2] * tail, index=pd.date_range(e, periods=tail, freq='1min'))])
    return x.to_frame('close')


def logrig(n=7000, seed=5):
    import bandpid as BP
    s = prices(n, seed, '2016-01-01'); h = tempfile.mkdtemp(prefix='s2f_'); SC.HOMES.append(h); C = dict(t=0.); L = BP.Log(h, clock=lambda: C['t']); return BP, s, h, C, L


def d_log():
    BP, s, h, C, L = logrig(); n0 = 6900; at = lambda k, late=70.: C.update(t=s.index[k - 1].timestamp() + late); rows = lambda: BP._rows(L.p)
    at(n0); r = L.tick(minutes(s, n0)); f = BP.Pid4(); o = f.warm(s.values[:n0], (s.index[:n0].dayofweek >= 5).tolist()); px = float(s.iloc[n0 - 1])
    check('D4. a complete hour writes one row: its origin, the price, both bands and the definition\'s id', len(rows()) == 1 and r['t'] == s.index[n0 - 1].strftime('%Y-%m-%d %H:%M') and r['phase'] == s.index[n0 - 1].hour % 4 and abs(r['px'] - px) < .01 and abs(r['pid'][0] - px * math.exp((o['c'] - o['q']) * o['sig'])) < .01 and abs(r['r53'][1] - px * math.exp(o['q90'] * o['sig'])) < .01 and r['spec'] == BP.SPEC_ID and r['late_s'] == 70, r)
    a = L.tick(minutes(s, n0)); b = L.tick(minutes(s, n0, tail=40)); check('D5. the same hour again, or a part of the next one, writes nothing', a is None and b is None and len(rows()) == 1, (a, b))
    for k in range(n0 + 1, n0 + 9): at(k); L.tick(minutes(s, k))
    at(n0 + 9, 1000.); late = L.tick(minutes(s, n0 + 9)); at(n0 + 10, -30.); early = L.tick(minutes(s, n0 + 10)); at(n0 + 12); r2 = L.tick(minutes(s, n0 + 12)); T = [x['t'] for x in rows()]
    check('D6. a band that was not written in time (over 15 minutes late, a clock that is behind, an hour the bot was off) never enters the log, not even afterwards; the next one does', late is None and early is None and r2 and len(T) == 10 and len(set(T)) == 10 and T == sorted(T) and all(s.index[k - 1].strftime('%Y-%m-%d %H:%M') not in T for k in (n0 + 9, n0 + 10, n0 + 11)), (late, early, T))
    v = L.view(); check('D7. the page is told how many were missed', v['missing'] == 3 and v['weight'] == 0 and v['waiting'] == 1 and v['first'] == T[0] and v['last'] == T[-1], {k: v[k] for k in ('missing', 'weight', 'waiting')})
    L2 = BP.Log(h, clock=lambda: C['t']); again = L2.tick(minutes(s, n0 + 12)); at(n0 + 13); nx = L2.tick(minutes(s, n0 + 13)); at(n0 + 13); L.tick(minutes(s, n0 + 13)); check('D8. a restart writes no hour twice and goes on with the same numbers', again is None and nx and nx['pid'] == L.now['pid'] and nx['r53'] == L.now['r53'], (again, nx, L.now))
    open(L.p, 'a').write('{"t": broken\n'); at(n0 + 14); L3 = BP.Log(h, clock=lambda: C['t']); r3 = L3.tick(minutes(s, n0 + 14)); check('D9. a broken line in the log (a cut write) stops nothing', r3 and r3['t'] == s.index[n0 + 13].strftime('%Y-%m-%d %H:%M'), r3)
    BP2, s2, h2, C2, S2 = logrig(4000); C2['t'] = s2.index[-1].timestamp() + 5; check('D10. a history too short for the pool: no band, no row, no error', S2.tick(minutes(s2)) is None and not os.path.exists(S2.p) and S2.view()['pooled'] == dict(n=0), None)
    at(n0 + 40); r4 = L.tick(minutes(s[n0 + 20:n0 + 40])); f0 = L.f; r5 = L.tick(minutes(s, n0 + 40)); check('D11. minutes that do not reach back to the last hour it saw: no band from a hole; with the history it starts again and goes on', r4 is None and f0 is None and r5 and r5['t'] == s.index[n0 + 39].strftime('%Y-%m-%d %H:%M'), (r4, r5))


def d_score():
    BP, s, h, C, L = logrig(7400, 9); k0 = 7000
    for k in range(k0, 7400): C['t'] = s.index[k - 1].timestamp() + 60; L.tick(minutes(s, k) if k == k0 else minutes(s[k - 60 * 24:k] if k > 60 * 24 else s[:k]))
    R = BP._rows(L.p); S = BP._rows(L.ps); px = {t.strftime('%Y-%m-%d %H:%M'): float(v) for t, v in s.items()}; bad = 0; is_ = {'pid': [], 'r53': []}; W = {}
    for r in S:
        q = next(x for x in R if x['t'] == r['t']); i = s.index.get_loc(__import__('pandas').Timestamp(r['t'], tz='UTC')); y = math.log(float(s.iloc[i + 4]) / q['px'])
        for k in ('pid', 'r53'):
            lo, hi = (math.log(v / q['px']) for v in q[k]); e = (hi - lo) + 10 * max(lo - y, 0) + 10 * max(y - hi, 0); is_[k].append(e); bad += abs(e - r['is_' + k]) > 1e-6 or r['miss_' + k] != int(y < lo or y > hi)
        W[r['t']] = r
    v = L.view(); p = v['pooled']; m = lambda a: sum(a) / len(a)
    check(f'D12. {len(S)} bands were scored when their 4 hours closed, each once, with the 80% interval score of both bands; the four still open are not', bad == 0 and len(S) == len(R) - 4 == len(W) and len(S) > 380, (bad, len(S), len(R)))
    hr = sorted(W); nx = lambda t: W.get((__import__('pandas').Timestamp(t) + __import__('pandas').Timedelta(hours=4)).strftime('%Y-%m-%d %H:%M')); a = [nx(t)['miss_pid'] for t in hr if W[t]['miss_pid'] and nx(t)]
    check('D13. the registered score: the mean interval score pooled over the four phases against R53\'s; each phase, the coverage and the misses after a miss (4 hours later, in the same phase) beside it', p['n'] == len(S) and abs(p['vs_pct'] - (m(is_['pid']) / m(is_['r53']) - 1) * 100) < .01 and [x['phase'] for x in v['phases']] == [0, 1, 2, 3] and sum(x['n'] for x in v['phases']) == len(S) and p['nmm_pid'] == len(a) and abs(p['pmm_pid'] - 100 * m(a)) < .06 and abs(p['cover_pid'] - 100 * (1 - m([r['miss_pid'] for r in S]))) < .06, (p, len(a)))
    lose = [dict(r, is_pid=2., is_r53=1.) for r in S[:40]]; check('D14. a worse band is shown as worse', BP.card(lose)['pooled']['vs_pct'] == 100., BP.card(lose)['pooled'])
    check('D15. what it says about itself: weight 0, one phase of four, a chance of 3% to 12%, no proposal; and it is not the research vault\'s record', 'משקל 0' in v['note'] and '3% עד 12%' in v['note'] and 'לא תיכתב' in v['note'] and 'vault_2026_B7_5-4h' in BP.__doc__ and 'not the research vault' in BP.__doc__, None)


def d_weight():
    """nothing that decides reads it"""
    rd = sorted(f for f in os.listdir(APP) if f.endswith('.py') and re.search(r'\bbandpid\b|\bpid4\b|band_pid', src(f)) and f != 'bandpid.py'); E = src('engine.py'); use = [l.strip() for l in E.splitlines() if re.search(r'\bBPD\b|\bbpd\(|band_pid_job|band_pid_due|band_pid_view|pid4', l) and not l.strip().startswith('#')]
    pages = sorted(f for f in os.listdir(APP) if f.endswith('.html') and 'pid4' in src(f)); import policy as PL
    check('D16. weight 0: only its declaration, the privacy list and the engine name it; the engine writes it once an hour and shows it on the page of the targets; it has no "on"', rd == ['engine.py', 'policy.py', 'privacy.py'] and pages == ['targets.html'] and len(use) == 11 and PL.registry()['enforce.band_pid']['values'] == ('off', 'shadow'), (rd, pages, len(use), use))
    gc = [f for f in os.listdir(APP) if f.endswith('.py') and re.search(r'^\s*import .*\bgoalcards\b', src(f), re.M)]; lv = re.findall(r'GC\.(\w+)', src('livebot.py')); check('D17. and the executor reads of the cards only the arithmetic of the dial and its lower end', sorted(gc) == ['engine.py', 'livebot.py'] and set(lv) == {'glide', 'GLIDE_DIAL'}, (gc, set(lv)))
    E = engine(); E.R99.pop('bpd', None); s = prices(7000, 4, '2016-01-01'); m = minutes(s); lg = []; L0 = E.log; E.conf.setdefault('enforce', {})['band_pid'] = 'off'; d = f'{E.HOME}/data/bandpid'
    try:
        E.log = lambda *a: lg.append(a); E.band_pid_job(m); off = not os.path.exists(d) and E.R99.get('bpd') is None; vw = E.cached; E.R99['t'].pop('ranges_view', None); E.cached = lambda k, f, t=0: dict(ok=True, rows=[]) if k == 'ranges_view' else f(); v0 = E.ranges_view(); E.conf['enforce']['band_pid'] = 'shadow'; E.band_pid_job(m); v1 = E.ranges_view()
        t = E.BPD.Log.tick; E.BPD.Log.tick = lambda *a: 1 / 0; E.band_pid_job(m); E.BPD.Log.tick = t; n = len(lg); half = E.R99.get('bpd'); E.band_pid_job(m); ok = E.R99['bpd'].f is not None
    finally: E.log = L0; E.cached = vw; E.R99.pop('bpd', None); E.conf['enforce']['band_pid'] = 'shadow'
    import pandas as pd; J = E.JOBS.thread; ran = []; E.JOBS.thread = lambda n, f, *a, **k: ran.append((n, f is E.band_pid_job)); E.BHX.pop('pid4', None); T = lambda s: pd.DataFrame(index=pd.date_range('2016-02-01 08:00', s, freq='min'))
    try: got = [bool(E.band_pid_due(T('2016-02-01 ' + s))) for s in ('10:58', '10:59', '11:00', '11:58', '11:59', '12:00')]; E.conf['enforce']['band_pid'] = 'off'; got.append(bool(E.band_pid_due(T('2016-02-01 12:59')))); E.conf['enforce']['band_pid'] = 'shadow'
    finally: E.JOBS.thread = J; E.BHX.pop('pid4', None)
    check('D20. its job runs once for each hour, on the first bar that completes it, and never while it is off', got == [True, True, False, False, True, False, False] and ran == [('band_pid', True)] * 3 and src('engine.py').count('band_pid_due(m) ') == 1, (got, ran))
    check('D18. off: not computed, no folder, and the ranges view as before; in shadow the view has it beside R53', off and 'pid4' not in v0 and v1['pid4']['weight'] == 0 and v1['ok'] and v1['rows'] == [], (off, v0, list(v1)))
    check('D19. an error in it is logged, stops nothing, and the next hour starts again from the history', n == 1 and half is None and ok, (n, half, ok))


# ================================================================ E. the cards and the note of the G1 rule
OWN = dict(days=12, max_dd_pct=-3.2, v7ns=dict(max_dd_pct=-4.4, days=90), min_usd=10., equity=1000., divergence_pct=-.4, fees_usd=1.5, since='2027-01-01', twr_pct=2.2, hold_pct=1.1, sells_year=7)


def e_cards():
    import goalcards as GC, policy as PL
    g = dict(mode='off', dial_own=1., dial=1., g=.8, monthly=10., less_usd=5., dep90_usd=30., waiting=[]); C = GC.build(OWN, g, None, PL.TAX_TYPES); N = GC.build({}, {}, None, PL.TAX_TYPES); ids = [c['id'] for c in C]
    check('E1. the six cards, each with its own numbers and the research\'s, every row labelled', ids == ['D7.3', 'D7.4', 'D14.4', 'D1.4', 'D2.2', 'D3.3'] and not any(c.get('error') for c in C + N) and all(r['src'] in ('own', 'research') for c in C for r in c['rows']) and all(any(r['src'] == 'own' for r in c['rows']) for c in C) and all('מחקר' in c['src'] and 'בתוך המדגם' in c['src'] and c['research'].startswith('out/') for c in C), [(c['id'], c.get('error')) for c in C + N])
    own = {(c['id'], r['he']): r for c in N for r in c['rows'] if r['src'] == 'own'}; blank = [k for k, r in own.items() if r['value'] == GC.NOT_YET]; res = lambda X: [(r['he'], r['value']) for c in X for r in c['rows'] if r['src'] == 'research']
    check('E2. without the bot\'s own data the row says so; no research number takes its place, and the research rows are the same with it and without it', len(blank) >= 12 and res(C) == res(N) and not {r['value'] for r in own.values()} & {v for _, v in res(N)}, (len(blank), [k for k in own if k not in blank]))
    k = [sum(r['src'] == 'research' for r in c['rows']) for c in N]; v = sorted(r['value'] for r in own.values() if r['value'] != GC.NOT_YET); check('E2b. every number of the research is marked so (3 rows on the drawdowns, 2 on the friction, 4 on the timing, 5 on the tax, 3 on the venue), and without the bot\'s own data nothing marked as the owner\'s holds a number, except the one venue the bot uses', k == [3, 2, 4, 0, 5, 3] and [x for x in v if re.search(r'\d', x)] == ['1'], (k, v))
    t = json.dumps(C, ensure_ascii=False); w = [x for x in ('ישראל', 'ארה"ב', 'ארצות הברית', 'גרמניה', 'בריטניה', 'קפריסין', 'פורטוגל', 'Israel', 'Germany', 'United States', 'USA', 'UK ', 'Cyprus', 'EU ') if x in t + src('goalcards.py')]
    a = {k: next(c for c in GC.build(OWN, g, k, PL.TAX_TYPES) if c['id'] == 'D2.2') for k in PL.TAX_TYPES}; check('E3. the accountant flag knows rule types and no country: none is named, and an unset profile is said to be unset', not w and next(c for c in C if c['id'] == 'D2.2')['rows'][0]['value'] == 'לא נקבע' and all(not c.get('error') for c in a.values()) and 'רואה חשבון' in t and 'לא ייעוץ מס' in t, w)
    b = GC.build(dict(OWN, days='x', equity='?', min_usd=None, max_dd_pct='nan'), dict(g, mode='zz')); check('E4. a card whose numbers are broken says so and the others stay', len(b) == 6 and sum(bool(c.get('error')) for c in b) <= 3 and any(not c.get('error') for c in b), [(c['id'], c.get('error')) for c in b])
    s = {m: next(c for c in GC.build(OWN, dict(g, mode=m), None, {}) if c['id'] == 'D1.4') for m in ('off', 'shadow', 'on')}; v = {m: s[m]['rows'][0]['value'] for m in s}; check('E5. the glide\'s card: its mode in words, the dial against his own, from which value it binds and what he gives up', len(set(v.values())) == 3 and s['off']['rows'][1]['value'].startswith('×0.80') and s['off']['rows'][3]['usd'] == 1080. and 'המחיר' in s['off']['note'] and '24 שעות' in s['off']['note'], v)


def e_numbers():
    """every research number of the cards, against the numbers of the research's own result files (tests/fixtures/s2f_research.json, itself compared with the files)"""
    import goalcards as GC, bandpid as BP
    N = json.load(open(os.path.join(here, 'fixtures', 's2f_research.json')))['numbers']; L = SF.research(); bad = []; used = set(); Y = ('1 y', '3 y', '6 y')
    check('E6a. the recorded research numbers are the ones in the research files' + (' (the research folder is not here: not compared)' if L is None else ''), L is None or L == N, None if L is None else [(k, N.get(k), L.get(k)) for k in sorted(set(N) | set(L)) if N.get(k) != L.get(k)][:8])
    def eq(k, a, tol=.051): used.add(k); bad.append((k, a, N.get(k))) if k not in N or abs(float(a) - N[k]) > tol else None
    for cap, T in GC.DD.items(): [eq(f'DD {cap} {d} {y}', v[q]) for d, v in T.items() for q, y in enumerate(Y)]
    for d, (a, b) in GC.DD_SPLIT.items(): [(eq(f'S1 {d} {y}', a[q]), eq(f'S2 {d} {y}', b[q])) for q, y in enumerate(Y)]
    [eq(f'NAV {d} {y}', v[q]) for d, v in GC.NAV.items() for q, y in enumerate(Y)]; eq('deepest', GC.DD_HIST)
    [eq('friction ' + q, v, .006) for q, v in GC.FRICTION.items()]; [eq('starts ' + q, v) for q, v in GC.STARTS.items()]; [eq('hours ' + q, v) for q, v in GC.HOURS.items()]; [eq('venue ' + q, v) for q, v in GC.VENUE.items()]
    T = GC.TAX; [eq('tax ' + q, T[q]) for q in ('t_sold', 't_never', 'w_never')]
    for q, v in GC.GLIDE_R.items(): eq(f'glide {q} median', v['median'], 1e-9); eq(f'glide {q} p10', v['p10'], 1e-9); eq(f'glide {q} wins', v['wins']); bad.append((q, 'over', v['over'])) if v['over'] != GC.binds_over(float(q)) else None
    check(f'E6. {len(used)} research numbers of the cards are the ones in the research\'s files (out/D7, D14, D2, D1, D3)', not bad and len(used) > 90, bad[:8])
    m0 = len(bad); [(eq(f'beat {k} sold', a), eq(f'beat {k} never', b)) for k, (a, b) in T['beat'].items()]; check('E7. the shares of five-year windows after tax are the tax file\'s own', len(bad) == m0, bad[m0:]); m0 = len(bad)
    for w, k in (('2018-2021', 'S1'), ('2022 עד 8.12.2025', 'S2')): v = BP.RESEARCH['windows'][w]; k = f'band {k} '; eq(k + 'n', v['n'], 0); eq(k + 'is_pid', v['is_pid'], 5.1e-5); eq(k + 'is_r53', v['is_r53'], 5.1e-5); eq(k + 'pmm', v['pmm'], 5.1e-4); bad.append((k, 'vs')) if abs(v['vs_pct'] - 100 * (N[k + 'is_pid'] / N[k + 'is_r53'] - 1)) > .0051 else None
    check('E8. the band\'s research numbers are the pooled ones of batch B7 (to 2025-12-08), and no recorded number is left unread', len(bad) == m0 and used == set(N), (bad[m0:], sorted(set(N) - used)[:6]))


def e_view():
    E, b, sim, x = rig(5.); b.st['journal_n'] = 1; b.st['flows'] = [dict(t=sim.t - 5 * 86400, usd=30.), dict(t=sim.t - 200 * 86400, usd=500.)]; b.st['started_at'] = sim.t - 40 * 86400; b._publish(b.last_quote); r = E.goalcards_view(); c = {q['id']: q for q in r.get('cards') or []}; gl = {q['he']: q for q in c['D1.4']['rows']}
    check('E9. the page\'s address: the cards with the account\'s own facts, the deposits of the last 90 days, the plan and what waits', r['ok'] and r['on'] and len(c) == 6 and not any(q.get('error') for q in c.values()) and next(v for k, v in gl.items() if 'ב-90' in k)['usd'] == 30. and r['glide']['mode'] == 'off' and r['glide']['monthly'] == 5. and r['consent'] == 'rules_edit' and 'לא קוראת' in r['note'], {k: v.get('error') for k, v in c.items()})
    C = E.CNSN.CLICK; E.rules_set(dict(key='enforce.glide', value='on', confirm=C)); E.glide_set(dict(monthly=50, confirm=C)); E.rules_set(dict(key='enforce.glide', value='off', confirm=C)); w = [q['kind'] for q in E.goalcards_view()['glide']['waiting']]; check('E10. both requests that raise the exposure are on the card, with their cancel', sorted(w) == ['glide:plan', 'rules:main:enforce.glide'], w)
    b.cfg['enforce'] = dict(E.conf['enforce']); b._glide_step(b.last_quote); q = next(q for q in E.rules_view()['rows'] if q['key'] == 'live.risk_dial'); z = E.rules_set(dict(key='live.risk_dial', value=.95, confirm=C)); check('E10b. the rules page shows and changes the owner\'s own dial while the glide holds the exposure lower: 1 to 0.95 is a cut and applies at once', b.dial() < .93 and q['now'] == 1. and z.get('ok') and not z.get('pending') and b.dial_own() == .95, (b.dial(), q['now'], z))
    n = len(orders(x, 'SELL')); p = f'{b.dir}/journal.csv'; y = time.strftime('%Y', time.gmtime(sim.t)); rows = [dict(t=f'{y}-03-01 10:00:00', mode='live', kind='fill', side='sell', cid='a'), dict(t=f'{y}-03-01 10:00:05', mode='live', kind='fill', side='sell', cid='a'), dict(t=f'{y}-03-02 10:00:00', mode='live', kind='fill', side='buy', cid='b'), dict(t='2001-03-02 10:00:00', mode='live', kind='fill', side='sell', cid='c'), dict(t=f'{y}-04-02 10:00:00', mode='shadow', kind='fill', side='sell', cid='d'), dict(t=f'{y}-04-02 10:00:00', mode='live', kind='place', side='sell', cid='e')]
    with open(p, 'w', newline='', encoding='utf-8') as f: q = csv.DictWriter(f, fieldnames=['t', 'mode', 'kind', 'sleeve', 'side', 'qty', 'price', 'usd', 'fee', 'cid', 'note', 'cycle']); q.writeheader(); q.writerows(rows)
    o = E.goal_own(b); check('E11. a sale counts once, only real ones, only this year\'s', o['sells_year'] == 1, o)
    E.ACCTS.clear(); lv = E.LVB; E.LVB = None
    try: z = E.goalcards_view(); own0 = E.goal_own(None)
    finally: E.LVB = lv; E.ACCTS['main'] = b
    check('E12. before there is an account: the cards with "no data yet" and no error', z['ok'] and len(z['cards']) == 6 and not any(q.get('error') for q in z['cards']) and 'equity' not in own0, [(q['id'], q.get('error')) for q in z['cards']])
    s0 = E.conf.setdefault('engine_safety', {}).get('goal_cards', True); E.conf['engine_safety']['goal_cards'] = False
    try: v = E.goalcards_view()
    finally: E.conf['engine_safety']['goal_cards'] = s0
    check('E13. off: no cards (and no card is computed)', v == dict(ok=True, on=False, cards=[]), v)


def e_g1():
    import proposals as PR
    E, b, sim, x = rig(); st = E.LOOP.st; sv = json.loads(json.dumps(st.get('hv_gate') or {}, default=str)); H = E.HVG; N = PR.G1_NOTE
    ev = dict(day='2027-01-01', rows=dict(buy=dict(verdict='costs', verdict_he=H.VERDICT_HE['costs'], days=40), soft=dict(verdict='saves', verdict_he=H.VERDICT_HE['saves'], days=40)))
    st['hv_gate'] = dict(evals=[ev], proposals=[dict(id='p1', day='2027-01-01', variant='buy', rule='G1', what='x', evidence='y', how='z', state='waiting')])
    try:
        v = E.hv_gate_view(b); raw = json.dumps(st['hv_gate'], ensure_ascii=False); s0 = E.conf.setdefault('engine_safety', {}).get('goal_cards', True); E.conf['engine_safety']['goal_cards'] = False; v0 = E.hv_gate_view(b); E.conf['engine_safety']['goal_cards'] = s0
        es = [e for e in [v.get('standing')] + list(v.get('evals') or []) if e]; r = [e['rows'] for e in es if e.get('rows')]
        check('E14. every "the gate costs money" of G1 (the verdict\'s name, each evaluation, the proposal) says "not vault-grade"; "saves" does not', r and all('לא ברמת הכספת' in x_['buy']['verdict_he'] and 'הכספת' not in x_['soft']['verdict_he'] for x_ in r) and 'לא ברמת הכספת' in v['verdict_he']['costs'] and v['proposals'][0]['note'] == N and 'הכספת' in N, (r, v.get('verdict_he'), v.get('proposals')))
        check('E15. the loop\'s own record is not changed by the label, and off is the view of before', 'הכספת' not in raw and 'הכספת' not in json.dumps(v0, ensure_ascii=False), None)
    finally: st['hv_gate'] = sv
    p = f'{E.HOME}/state/trials.jsonl'; tv = E.TRL.view if hasattr(E, 'TRL') else None
    s = src('engine.py'); L = src('live.html'); check('E16. so do the live page\'s row, the phone message and the trials list', re.search(r"p_\.get\('text'\)\)\[:900\]\+\(' '\+PRP\.G1_NOTE if ES\('goal_cards',True\) else ''\)", s) and "${p.note?' <b>'+p.note+'</b>':''}" in L and re.search(r"label=PRP\.G1_NOTE\) if r_\.get\('family'\)=='harvest_gate' and r_\.get\('status'\)=='passed'", s), None)
    G = [f for f in sorted(os.listdir(APP)) if f.endswith('.html') and re.search(r'hv_gate|hvGate|כלל G1', src(f))]; check('E17. no other page shows a verdict of G1 without the engine\'s label', set(G) <= {'live.html', 'rules.html'}, G)


def e_pages():
    R, T, L, s = src('risk.html'), src('targets.html'), src('live.html'), src('engine.py')
    check('E18. the risk page: the section of the cards, the plan\'s field, the three modes with a click each, and the cancel of what waits', all(x in R for x in ("fetch('/api/goalcards'", "'/api/glide/plan'", "key:'enforce.glide'", "approve('rules_edit'", "'/api/governance/cancel'", 'id="goal"', "'מחקר'", "'שלך'")) and "x.src=='own'" in R, None)
    check('E19. the targets page: the second band under R53\'s, with the pooled score first and its note', "pid4(G.pid4)" in T and T.index("[['ארבע הפאזות יחד") < T.index('V.phases') and 'V.note' in T and 'id="pid4" style="display:none"' in T, None)
    check('E20. the live page says when the glide holds the exposure lower than the number in its field', 'R.glide&&R.glide.mode==\'on\'' in L, None)
    check('E21. the addresses: the cards are read, the plan is a POST', "('/api/goalcards',goalcards_view)" in s and re.search(r"self\.path\.startswith\('/api/glide/plan'\):[^\n]*\n\s*return self\.send_\(J\(glide_set\(b\)\),jt\)", s), None)


# ================================================================ G. the fix round of S2F: the eight findings of its independent check
def rows_of(b, code):
    """the lines of one code in the account's blocks ledger"""
    d = f'{b.dir}/blocks'; out = []
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []: out += [r for r in map(json.loads, open(f'{d}/{f}', encoding='utf-8')) if r['code'] == code]
    return out


def day(t): return time.strftime('%Y-%m-%d', time.gmtime(t))
def card(cs, id): return {r['he']: r for r in next(c for c in cs if c['id'] == id)['rows']}
def silent(b, sim, dt=20.): sim.advance(dt); b.px_live = (sim.mid(), sim.t); b.step()          # a step without a new plan of the engine
def books_of(b, sim, days_=40):
    """an account that started days_ ago, with deposits, an opening gap, an earlier run and a journal"""
    f = lambda t, usd, **k: dict(id=f'f{int(t)}', t=int(t), usd=usd, **k); t = sim.t; b.st.update(started_at=t - days_ * 86400, start_price=sim.mid() / 2, flows=[f(t - 10 * 86400, 30.), f(t - 9 * 86400, 7., gap_h=30.)], flows_prev=[f(t - 80 * 86400, 11.), f(t - 200 * 86400, 500.)])
    with open(f'{b.dir}/journal.csv', 'w', newline='', encoding='utf-8') as h:
        q = csv.DictWriter(h, fieldnames=['t', 'mode', 'kind', 'sleeve', 'side', 'qty', 'price', 'usd', 'fee', 'cid', 'note', 'cycle']); q.writeheader(); q.writerow(dict(t=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(t - 39 * 86400)), mode='live', kind='fill', sleeve='core', side='buy', qty=.01, price=100., usd=1., fee=.25, cid='a'))
    return f


def g_base():
    """issue 1: every own number and its date come from one base"""
    for how in ('page', 'auto'):
        E, b, sim, x = rig(5.); f = books_of(b, sim); t0 = sim.t; b._st_t = 0; b._publish(b.last_quote); o0 = E.goal_own(b); c0 = E.goalcards_view()['cards']; first = day(t0 - 40 * 86400)
        if how == 'page': r = b.perf_restart(confirm=E.CNSN.CLICK)
        else:
            p = f'{E.HOME}/state/continued.json'; json.dump(dict(ok=True, at='z', version='9.15.3', idle_days=12), open(p, 'w')); E.LVB = b; E.perf_restart_auto(); os.remove(p); r = dict(ok=bool(b.st.get('perf_from')))
        tp = sim.t; settle(b, sim, SE.plan(sim, 1., 0), k=30, dt=60.); b._st_t = 0; b._publish(b.last_quote); o1 = E.goal_own(b); c1 = E.goalcards_view()['cards']; e1 = b.st.get('divergence_pct')
        eq = b.equity(b.last_quote); sim.advance(2 * 86400); b.st['flows'].append(f(sim.t, 20., eq_before=round(eq, 4))); settle(b, sim, SE.plan(sim, 1., 2), k=30, dt=60.); b._st_t = 0; b._publish(b.last_quote); o2 = E.goal_own(b); V = E.goalcards_view(); c2 = V['cards']; t2 = sim.t; dp = V['glide']
        if how == 'page':
            check('G1. before any new starting point: the numbers are counted from the account\'s start, and the words say so', o0['since'] == first and not o0['new_point'] and abs(o0['days'] - 40) < .1 and o0['hold_pct'] == 100. and f'מאז ההתחלה, {first}' in card(c0, 'D7.3')['הירידה המרבית בחשבון שלך']['note'] and card(c0, 'D14.4')['מתי החשבון התחיל']['value'] == first, o0)
        check(f'G2 ({how}). after a new starting point: the date, the days, the return, the holding, the drawdown and the gap are all counted from it, and the words name it (never the old date beside a number of the new period)',
              r['ok'] and o2['new_point'] and o2['since'] == day(tp) == o2['gap_since'] and abs(o2['days'] - (t2 - tp) / 86400) < 1e-6 and abs(o2['hold_pct'] - (sim.mid() / b.st['start_price'] - 1) * 100) < .02 and abs(o2['twr_pct'] - (b.perf_ratio(b.equity(b.last_quote)) - 1) * 100) < .05 and o2['divergence_pct'] == b.st['divergence_pct'] and o2['max_dd_pct'] is not None
              and f'מאז נקודת ההתחלה האחרונה, {day(tp)}' in card(c2, 'D7.3')['הירידה המרבית בחשבון שלך']['note'] and card(c2, 'D14.4')['נקודת ההתחלה האחרונה של המספרים שלך']['value'] == day(tp) and f'החשבון עצמו התחיל ב-{first}' in card(c2, 'D14.4')['נקודת ההתחלה האחרונה של המספרים שלך']['note']
              and day(tp) in card(c2, 'D7.4')['הפער בין החשבון שלך לתאום של V7 על נייר']['note'] and not any(first in str(q.get('note')) + str(q.get('value')) for c in ('D7.3', 'D14.4') for k, q in card(c2, c).items() if q['src'] == 'own' and 'נקודת ההתחלה' not in k) and 'מאז ההתחלה' not in json.dumps([card(c2, c) for c in ('D7.3', 'D7.4', 'D14.4')], ensure_ascii=False), (o2, card(c2, 'D7.4')))
        nd = [card(c1, 'D7.3')['הירידה המרבית בחשבון שלך'], card(c1, 'D7.4')['הפער בין החשבון שלך לתאום של V7 על נייר'], card(c1, 'D14.4')['התשואה שלך מאז, בלי הפקדות ומשיכות']]
        check(f'G3 ({how}). on the first day, before a full day of data: "no data yet" for the return, the holding, the drawdown and the gap', all(o1[k] is None for k in ('days', 'hold_pct', 'twr_pct', 'max_dd_pct', 'divergence_pct')) and o1['since'] == day(tp) and all(q['value'] == 'עוד אין נתון' for q in nd) and 'פחות מיממה' in nd[0]['note'] and e1 is not None, (o1, nd))
        check(f'G4 ({how}). the net deposits of 90 days are counted over the new starting point and an earlier run; an opening gap is left out, and said', dp['dep90_usd'] == 61. and dp['dep90_gaps'] == 1 and dp['dep90_since'] is None and 'פערי פתיחה' in card(c2, 'D1.4')['הפקדות נטו ב-90 הימים האחרונים']['note'], dp)
        n = card(c2, 'D7.4')['עמלות ששולמו בפועל']; check(f'G5 ({how}). the fees and this year\'s sales are of the whole journal and name their own base', n['usd'] == .25 and day(t0 - 39 * 86400) in n['note'] and 'מכל היומן' in n['note'] and 'מכל היומן' in card(c2, 'D2.2')['מכירות בחשבון שלך השנה']['note'], n)
    b.st.update(perf_from=sim.t - 50 * 86400, started_at=sim.t - 3 * 86400); check('G6. a real start after the last starting point is the base (an old point says nothing of a new run)', b.perf_base() == (sim.t - 3 * 86400, False), b.perf_base())
    b.st.update(flows=[], flows_prev=[], perf_segments=[]); d = b.deposits_in(90.); check('G6b. a history shorter than the 90 days says from when it is counted', d == dict(usd=0., n=0, gaps=0, since=day(sim.t - 3 * 86400)), d)


def g_gap():
    """issue 1, the gap itself: both sides from one point"""
    LB, sim, x, b = glider(); P = lambda v, **q: lambda: dict(SE.plan(sim, 1., 0)(), twin=dict(SE.plan(sim, 1., 0)()['twin'], value=1000. * v, capital=1000., **q)); ev = lambda: sum('נקודות מול התאום' in str(e) for e in b.st['events'])
    b.st.update(started_at=sim.t - 40 * 86400, start_equity=b.equity(b.last_quote) / 1.2); run(b, sim, 5, 20., P(1.2)); d0 = b.st['divergence_pct']; sim.advance(5.); b.perf_restart(auto=True); silent(b, sim); none = b.st.get('divergence_pct'); run(b, sim, 3, 20., P(1.2)); d1 = b.st['divergence_pct']; n = ev(); run(b, sim, 3, 20., P(1.26)); d2 = b.st['divergence_pct']
    check('G7. after a new starting point V7 on paper is measured from the same point: no gap before a plan that came after it, then 0, then what really opened (before: the account of a day against V7 since the start, minus 20 points, and an alert)', abs(d0) < .3 and none is None and abs(d1) < .05 and n == 0 and abs(d2 + 5) < .1, (d0, none, d1, n, d2))
    run(b, sim, 2, 20., P(1.26, basis='b0')); run(b, sim, 2, 20., P(1.38, basis='b1')); d3 = b.st['divergence_pct']; b.cfg['safety']['div_perf_base'] = False; b.st.pop('div_offset'); run(b, sim, 2, 20., P(1.26, basis='b1')); d4 = b.st['divergence_pct']; off = 'div_from' in b.st
    check('G8. a jump of the twin\'s own data after it is still left out; with the switch off the gap is the one of before', abs(d3 + 5) < .1 and abs(d4 + 26) < .1 and not off, (d3, d4, off))
    b.cfg['safety']['div_perf_base'] = True; sim.advance(3 * 86400); silent(b, sim); wait = b.st.get('divergence_pct'); run(b, sim, 2, 20., P(1.5)); D = b.st['div_from']; check('G9. a point whose first plan came days later: the gap starts at that plan and carries its own date', wait is None and abs(b.st['divergence_pct']) < .05 and abs(D['since'] - sim.t) < 60 and D['t'] == b.st['perf_from'], (wait, D))


def g_plan():
    """issue 2: the plan is part of the approved settings"""
    E, b, sim, x = rig(); C = E.CNSN.CLICK; H = E.HOME; p = f'{H}/state/glide.json'; rd = lambda f: open(f'{H}/state/{f}', encoding='utf-8').read(); chk = lambda: E.ALG.check(H, E.trail_manifest(), 'shadow', version=E.PKG); why = lambda: E.glide_plan_state()['why']
    chk(); E.trail_approve(dict(confirm=C)); m0 = chk().get('diff'); same = []
    for d in (0, 50):
        E.conf['monthly_deposit'] = d; same.append(E.eng_part() == E.eng_part(running=True) == E.POL.subset_engine(E.conf))
    E.conf['monthly_deposit'] = 0; check('G10. while the glide is off and no plan was stored, the approved settings are exactly those of before', not m0 and all(same), (m0, same))
    amt = 7313.77; r = E.glide_set(dict(monthly=amt, confirm=C)); a = E.ALG.approvals(H, 5)[-1]; h = E.glide_hash(amt); s0 = E.PRV._salt; E.PRV._salt = 'y' * 32; h2 = E.glide_hash(amt); E.PRV._salt = s0; t = rd('approvals.jsonl') + rd('audit.jsonl') + rd('manifest.json')
    check('G11. a plan stored on the page writes its approval, as every other setting: the hash of the plan (with this install\'s own salt), never the amount; and the settings that run are the approved ones', r['ok'] and a['kind'] == 'glide_plan' and a['limits'] == dict(plan=h) and a['by'] == 'user' and 'part' not in str(a['limits']) and list(a['manifest']) == ['engine'] and h != h2 and '7313' not in t and E.eng_part()['glide_plan'] == h and not chk().get('diff') and E.glide_plan() == amt, (r, a, chk()))
    E.glide_set(dict(monthly=1, confirm=C)); E.rules_set(dict(key='enforce.glide', value='on', confirm=C)); settle(b, sim, SE.plan(sim, 1., 0)); d0 = b.dial(); json.dump(dict(monthly_deposit=1e5), open(p, 'w')); E.TRAIL['t'] = 0; E.trail_tick(); k1 = (b.cfg.get('glide_monthly'), b.cfg.get('glide_plan_why')); f1 = chk(); settle(b, sim, SE.plan(sim, .99, 1)); settle(b, sim, SE.plan(sim, 1., 2)); d1 = b.dial(); s1 = share(b, sim); c = E.acct_cfg('main'); V = E.goalcards_view(); w = card(V['cards'], 'D1.4')['למה היא עומדת']
    check('G12. a plan written by hand into state/glide.json does not count: the exposure stays at its last value over the next decisions (before: up to full), the manifest shows the change, and the card says why', abs(d0 - .777) < .002 and d1 == d0 and abs(s1 - d0) < .02 and k1 == (None, 'plan_unapproved') and E.glide_plan() is None and why() == 'plan_unapproved' and c['glide_monthly'] is None and c['glide_plan_why'] == 'plan_unapproved' and (f1.get('diff') or (E.ALG.m_load(H).get('pending') or {}).get('diff')) == ['part:engine'] and 'נכתבה ביד' in w['value'] and 'בערכה האחרון' in w['note'] and V['glide']['plan_usd'] == 1e5, (d0, d1, s1, k1, f1, w))
    k0 = len(E.ALG.approvals(H, 10 ** 6)); g1 = []
    for q in (lambda: E.rules_set(dict(key='tax.profile', value='F20', confirm=C)), lambda: E.safety_switch_set(dict(scope='enforce', key='band_pid', value='shadow')), lambda: E.safety_switch_set(dict(scope='engine', key='goal_cards', value=True))):
        r = q(); g1.append((bool(r.get('ok')), E.eng_part()['glide_plan'] == E.glide_hash(1), E.ALG.m_load(H)['approved']['parts']['engine'] == E.ALG.part_hash(E.eng_part()) != E.trail_manifest()['parts']['engine']))
    kinds = [q['kind'] for q in E.ALG.approvals(H, 10 ** 6)[k0:]]; E.conf.pop('tax', None); r = E.trail_approve(dict(confirm=C))
    check('G13. a click on another setting does not approve it (the rules page, the enforcement, the safety switches), and neither does the approval of the running code and settings (a raise never goes around the 24 hours): the answer says what to do', g1 == [(True, True, True)] * 3 and kinds == ['rules', 'enforce', 'safety'] and r.get('ok') and 'שמור אותה' in r.get('note', '') and E.glide_plan() is None, (g1, kinds, r))
    r1 = E.glide_set(dict(monthly=5, confirm=C)); w1 = pend(E); E.gov_cancel('glide:plan', 'x'); r2 = E.glide_set(dict(monthly=1, confirm=C)); w2 = E.glide_plan(); json.dump(dict(monthly_deposit=1e5), open(p, 'w')); r3 = E.glide_set(dict(monthly=0, confirm=C)); w3 = E.glide_plan()
    check('G14. while the plan in force is not known: a typed plan waits 24 hours and the answer says why; the plan approved last, and 0, cannot raise and hold at once', r1.get('pending') and 'לא ידועה' in r1['note'] and 'בערכה האחרון' in r1['note'] and w1 == ['glide:plan'] and r2['ok'] and not r2.get('pending') and w2 == 1. and r3['ok'] and not r3.get('pending') and w3 == 0., (r1, w1, r2, w2, r3, w3))
    E, b, sim, x = rig(3.); was = rd('glide.json'); ap = E.ALG.record_approval
    try: E.ALG.record_approval = lambda *a, **k: dict(ok=False, code='write', error='OSError'); r = E.glide_store(9.); now = rd('glide.json'); os.remove(p); r0 = E.glide_store(9.); gone = not os.path.exists(p)
    finally: E.ALG.record_approval = ap
    check('G15. a plan whose approval cannot be written is not stored: the one of before stays', not r['ok'] and r['code'] == 'not_saved' and now == was and not r0['ok'] and gone, (r, now, was, r0, gone))
    E, b, sim, x = rig(); E.conf['monthly_deposit'] = 50; V = E.goalcards_view(); r = E.rules_set(dict(key='enforce.glide', value='on', confirm=C)); f0 = chk().get('diff'); E.rules_set(dict(key='enforce.glide', value='shadow', confirm=C)); run_ = E.eng_part(running=True).get('glide_plan'); ok_ = E.eng_part().get('glide_plan'); E.glide_set(dict(monthly=50, confirm=C)); z = E.glide_plan(); E.conf['monthly_deposit'] = 0
    check('G16. a number in config.json is shown in the field and does not count before he stores it on the page: the glide is not turned on with it and the refusal says why; with the glide not off the manifest shows it', V['glide']['monthly'] is None and V['glide']['plan_usd'] == 50. and r.get('code') == 'no_plan' and 'נכתבה ביד' in r['error'] and run_ == E.glide_hash(50) and ok_ is None and z == 50., (V['glide'], r, f0, run_, ok_, z))
    open(p, 'w').write('{broken'); u = E.glide_plan_state(); y = E.eng_part(running=True)['glide_plan']; os.remove(p); check('G17. a file that cannot be read is its own reason and a change of the manifest', u['v'] is None and u['why'] == 'plan_unreadable' and y == 'unreadable', (u, y))


def g_ledger():
    """issue 3: the shadow in the blocks ledger, and what stays when it goes off"""
    LB, sim, x, b = glider(5., 'shadow'); a = rows_of(b, 'glide_would'); b.cfg['glide_monthly'] = 1.; settle(b, sim, SE.plan(sim, 1., 0), k=5); low = b.st['glide']['would'][-1]['g']; b._blk = {}; b.st['glide'].pop('t'); settle(b, sim, SE.plan(sim, 1., 0), k=5); one = rows_of(b, 'glide_would'); settle(b, sim, SE.plan(sim, .5, 1), k=60); settle(b, sim, SE.plan(sim, .5, 2), k=60); L = rows_of(b, 'glide_would'); W = b.st['glide']['would']; r = L[-1]
    check('G18. in shadow one line a decision day in the blocks ledger (a plan lowered inside the day and a restart write no second one), with the dollars and the percent of the account the core would hold less', len(a) == len(one) == 1 and low < .8 and [q['day'] for q in L] == [q['day'] for q in W] and len(L) == 3 and r['sleeve'] == 'core' and r['want_usd'] == W[-1]['less_usd'] > 0 and r['got_usd'] == 0 and abs(r['less_pct'] - 50 * (1 - W[-1]['g'])) < .02 and f"{r['less_pct']:.1f}%" in r['text'] and '$' not in r['text'], (len(a), len(one), L, W))
    b.cfg['risk_dial'] = .6; settle(b, sim, SE.plan(sim, .5, 3), k=60); z = rows_of(b, 'glide_would')[-1]; b.cfg['risk_dial'] = 1.; check('G19. a day on which it would change nothing has its line too, and says so', z['want_usd'] == 0. and z['less_pct'] == 0. and 'לא הייתה מקטינה' in z['text'], z)
    b.cfg['enforce'] = dict(glide='on'); settle(b, sim, SE.plan(sim, .5, 4), k=60); n = len(rows_of(b, 'glide_would')); b.cfg['enforce'] = dict(glide='off'); settle(b, sim, SE.plan(sim, .5, 4), k=3); G = b.st.get('glide'); v = b.glide_view(); m = [q['mode'] for q in G['would']]
    check('G20. on writes no "would" line; and switching off deletes nothing: the days stay with their mode, and only they', n == 4 and set(G) == {'would'} and m == ['shadow'] * 4 + ['on'] and v['would_days'] == 4 and v['would_n'] == 3 and 'glide_dial' not in b.st, (n, G, v))
    import gapaudit as GA, privacy as PV
    t = PV.Privacy(b.dir, price=lambda: 50000.).file('state/live/blocks/2027-01.jsonl', '\n'.join(json.dumps(q, ensure_ascii=False) for q in L)); o = [json.loads(q) for q in t.splitlines()]; k = GA.GATES['glide_would']; g = GA.ledger([dict(q, t=float(q['t'])) for q in L], None, None)['rows']
    check('G21. its code is registered as a note (it holds back no entry, so it is never judged as a gate that costs money), and an export masks the dollars and keeps the percent', k['kind'] == 'note' and k['layer'] == 'user' and all(q['want_usd'] == PV.MASK for q in o) and [q['less_pct'] for q in o] == [q['less_pct'] for q in L] and g[0]['blocks'] == 0, (k, o[:1], g[:1]))


def g_stuck():
    """issue 4: a glide that stands still says so"""
    import goalcards as GC
    LB, sim, x, b = glider(2., 'on'); show = lambda: {r['he']: r for r in GC.glide_card(b.glide_view())['rows']}; ok = show(); g = GC.glide; S = {}; D = b.dial()
    def broken(*a): raise ValueError('x')
    def keep(k): c = show(); S[k] = (c['המצב']['value'], c.get('למה היא עומדת') or {}, b.dial() == D, b.glide_view()['why'])
    try:
        b.cfg.update(glide_monthly=None); t1 = sim.t; run(b, sim, 40, 60., SE.plan(sim, 1., 1)); keep('no_plan'); b.cfg['glide_plan_why'] = 'plan_unapproved'; run(b, sim, 2, 60., SE.plan(sim, 1., 1)); keep('plan_unapproved'); b.cfg['glide_plan_why'] = 'plan_unreadable'; keep('plan_unreadable'); b.cfg.pop('glide_plan_why'); b.cfg['glide_monthly'] = 2.
        GC.glide = lambda *a: None; run(b, sim, 2, 60., SE.plan(sim, 1., 1)); keep('no_equity'); GC.glide = broken; run(b, sim, 2, 60., SE.plan(sim, 1., 1)); GC.glide = g; keep('error'); run(b, sim, 2, 60., SE.plan(sim, 1., 1)); back = show(); t2 = sim.t; D = b.dial()
        for _ in range(60): silent(b, sim)
        keep('no_engine'); since = b.glide_view()['why_since']; run(b, sim, 2, 60., SE.plan(sim, 1., 1)); m = b.st['mode']; b.st['mode'] = 'off'; keep('acct_off'); b.st['mode'] = m
    finally: GC.glide = g
    bad = [k for k, (a, w, same, y) in S.items() if not (a.startswith('עומדת') and w.get('value') == GC.STUCK[k] and 'בערכה האחרון' in w.get('note', '') and same and y == k)]
    check('G22. the glide that stands still says why, that the exposure stays at its last value, and since when: no plan, a plan not approved or not readable, no value of the account, an error, an engine that sends nothing, an account that is off', not bad and len(S) == 7 and len({w['value'] for _, w, _, _ in S.values()}) == 7, (bad, S))
    check('G23. "working" is written only when the last decision used what is known now; the time is that of the first step without it', ok['המצב']['value'].startswith('פועלת') and 'למה היא עומדת' not in ok and back['המצב']['value'].startswith('פועלת') and 'למה היא עומדת' not in back and time.strftime('%Y-%m-%d %H:%M', time.gmtime(t1 + 60)) in S['no_plan'][1]['note'] and since == time.strftime('%Y-%m-%d %H:%M', time.gmtime(t2)), (ok['המצב'], back['המצב'], S['no_plan'][1], since))
    LB, sim, x, b = glider(2.); b.cfg['enforce'] = dict(glide='on'); y = b.glide_view(); b.cfg['enforce'] = dict(glide='shadow'); GC.glide = lambda *a: None
    try: run(b, sim, 2, 60., SE.plan(sim, 1., 0)); z = show()
    finally: GC.glide = g
    check('G24. between the click and the bot\'s next step it says "not computed yet"; in shadow it says that nothing is recorded, and never that an exposure is held', y['why'] == 'not_yet' and z['המצב']['value'].startswith('עומדת: בצל') and 'שום פקודה' in z['למה היא עומדת']['note'], (y, z['המצב']))


def g_replaced():
    """issue 5: the amount of a request that was replaced"""
    E, b, sim, x = rig(5.); C = E.CNSN.CLICK; H = E.HOME; E.rules_set(dict(key='enforce.glide', value='on', confirm=C)); E.glide_set(dict(monthly=7313.77, confirm=C)); E.glide_set(dict(monthly=8424.88, confirm=C)); over = lambda p: 'new'
    for q in (85.5, 97.25): E.gov_request('route:t:main', f'אישור מסלול: ניסוי, עד {q}$', dict(route='t', limits=dict(idea='i1', budget_usd=q, loss_cap_pct=20., slices=3)), over=over)
    R = [json.loads(l) for l in open(f'{H}/state/overrides.jsonl', encoding='utf-8')]; R = [r['args'] for r in R if r['what'] == 'gov_replace']; t = json.dumps(R, ensure_ascii=False); gv = open(f'{H}/state/governance.json', encoding='utf-8').read(); ex = E.PRV.file('state/governance.json', gv); n = E.no_amounts
    check('G25. the row that a replaced request leaves in state/overrides.jsonl names the field and holds no amount: the deposit plan, and any other request (its text too); what is no amount stays', len(R) == 2 and R[0]['dropped_args'] == dict(monthly_deposit='changed') and R[1]['dropped_args']['limits'] == dict(idea='i1', budget_usd='changed', loss_cap_pct=20., slices=3) and not any(a in t for a in ('7313', '8424', '85.5')) and n(dict(key='live.max_equity_usd', value=500.)) == dict(key='live.max_equity_usd', value='changed') and n(dict(key='live.risk_dial', value=.5))['value'] == .5 and n(dict(ok=True, budget=None)) == dict(ok=True, budget=None), R)
    check('G26. where the amount is while a raise waits: in the request itself, on this computer (the documentation says so), and an export of that file has none', '8424.88' in gv and '8424' not in ex and '7313' not in ex and 'monthly_deposit' in ex and 'governance.json' in E.glide_set.__doc__ and 'governance.json' in E.glide_store.__doc__, ex[:300])
    with E.GOV_LK: G = E._gov_load(); G['pending'].clear(); G['done'] = []; E._gov_save(G)


BAD = (float('nan'), float('inf'), float('-inf'), 'x', '', True, False, None, [], -3., 0., .05, .74, 1.2, 1e12)
def g_damaged():
    """issue 6: a damaged number in the books or in the settings is not a dial of 0.05"""
    LB, sim, x, b = glider(5., 'on'); g0 = b.dial(); out = []; ev = lambda s: sum(s in str(e) for e in b.st['events'])
    for v in BAD:
        b.st['glide']['g'] = v; d = b.dial(); k = b.st.pop('glide_dial'); d2 = b.dial(); b.st['glide_dial'] = k; n = ev('הייתה פגומה'); m = len(x.orders_); run(b, sim, 3, 20., SE.plan(sim, 1., 0)); out.append((d == g0, d2 == 1., ev('הייתה פגומה') - n == 1, b.st['glide']['g'] == g0 == b.dial(), len(x.orders_) == m))
    check(f'G27. {len(BAD)} damaged values of the glide\'s record (NaN, infinity, text, a boolean, a negative number, one outside 0.75 to 1): the last good value holds, or the owner\'s own dial when there is none; nothing is traded, one event says it, and the record is right again', all(all(o) for o in out), [(v, o) for v, o in zip(BAD, out) if not all(o)][:4])
    q = {k: v * .5 if k in ('bid', 'ask', 'mid') else v for k, v in b.last_quote.items()}; b.last_quote = q; up = min(1., .75 * (1 + 180 / b.equity(q)))
    for rec in (dict(g=float('nan'), day=b.st['glide']['day']), dict(g=.9, day='zz'), 'x'): b.st['glide'] = rec; b._glide_step(q); out.append(b.st['glide']['g'] == g0)
    check('G28. a record that is computed again inside the day is never above the last good value (the account fell meanwhile, and the glide alone would be higher)', up > g0 + .05 and all(out[-3:]), (up, g0, out[-3:], b.st['glide']))
    LB, sim, x, b = glider(cfg=dict(risk_dial=.5)); s0 = share(b, sim); out = []
    for n, v in enumerate((float('nan'), float('inf'), 'x', True, None)):
        m = len(x.orders_); e = sum('פגומה' in str(q) for q in b.st['events']); b.cfg['risk_dial'] = v; d = b.dial_own(); settle(b, sim, SE.plan(sim, 1., n + 1), k=40); e2 = sum('פגומה' in str(q) for q in b.st['events']); out.append((d == .5 == b.dial(), len(x.orders_) == m, e2 - e == 1)); b.cfg['risk_dial'] = .5; run(b, sim, 2, 20., SE.plan(sim, 1., n + 1))
    check('G29. the owner\'s own dial is no number (a damaged settings file): the last good one stays, nothing is sold or bought, one event', abs(s0 - .5) < .02 and all(all(o) for o in out), out)
    LB, sim, x, b = glider(); t0 = sim.t; b.cfg['risk_dial'] = float('nan'); settle(b, sim, SE.plan(sim, .99, 1), k=60); s1 = share(b, sim); k = 'dial_own' in b.st; b.cfg['safety']['dial_checked'] = False; o = {repr(v): (b.cfg.update(risk_dial=v), b.dial_own())[1] for v in (float('nan'), 'x', None, .3)}; b.cfg['safety']['dial_checked'] = True; z = {repr(v): (b.cfg.update(risk_dial=v), b.dial_own())[1] for v in ('0.5', 0, 3, -1, .3)}
    b.cfg['risk_dial'] = 1.; m = len(x.orders_); w = [b.set_risk(risk_dial=v) for v in (float('nan'), float('inf'), 'x', True)]; same = b.cfg['risk_dial'] == 1. and not any(q['ok'] for q in w); u = b.set_risk(risk_dial=.8)['ok'] and b.cfg['risk_dial'] == .8; b.cfg['safety']['dial_checked'] = False; b.set_risk(risk_dial=float('nan')); was = b.cfg['risk_dial']; b.cfg['safety']['dial_checked'] = True; b.set_risk(risk_dial=1.)
    check('G30b. such a value is not stored from the page either (before: NaN was saved as 0.05 and infinity as 1); a number is; with the switch off as before', same and len(x.orders_) == m and u and was == .05, (w, u, was))
    check('G30. a NaN there at the full exposure sells nothing (before: 95% of the core); with the switch off it reads as before; a number out of its range is still cut to it', s1 > .97 and not k and o == {'nan': .05, "'x'": 1., 'None': 1., '0.3': .3} and z == {"'0.5'": .5, '0': .05, '3': 1., '-1': .05, '0.3': .3}, (s1, o, z))


def g_words():
    """issues 7 and 8: what is said before the click, and the years from 2022 on"""
    import goalcards as GC
    R = src('risk.html'); i = R.index('GMODE.forEach'); w = R[i:R.index('(G.waiting||[])', i)]; a = [q for q in ("if(G.mode!='on')", 'חלה מיד', 'תמכור את ההפרש', 'יציאה מהחוגה ממתינה 24 שעות', 'נמוך מחשיפה מלאה ברוב החלונות') if q not in w]
    check('G31. beside the buttons, before the click: it applies at once, the core sells the difference, leaving waits 24 hours, and in the research it ended lower than full exposure in most windows', not a and max(v['wins'] for v in GC.GLIDE_R.values()) < 50, a)
    n = next(r for r in GC.venue({})['rows'] if 'הנחות' in r['he'])['note']; check('G32. the second venue\'s card has the numbers of the runs from 2022 on, as the other two cards have theirs', f"{GC.VENUE['s2_small']} מ-12 בחשבון קטן" in n and f"{GC.VENUE['s2_big']} מ-12 בחשבון של 1,000$" in n and '2022' in n and (GC.VENUE['s2_small'], GC.VENUE['s2_big'], GC.VENUE['s2_of']) == (0, 2, 12), n)


# ================================================================ F. the registry and the documents
def f_reg():
    import policy as PL, bandpid as BP
    R = PL.registry(); c = json.load(open(os.path.join(ROOT, 'config.example.json'), encoding='utf-8')); dv = c['_doc_V0.11']; en = c['enforce']; L = PL.loosens; k = 'enforce.glide'
    check('F1. the three switches: declared at the shipped defaults (the glide off, the band in shadow, the cards on), in config.example.json and explained there', R[k]['default'] == 'off' == en['glide'] and R[k]['deny'] and R['enforce.band_pid']['default'] == 'shadow' == en['band_pid'] and not R['enforce.band_pid']['deny'] and c['engine_safety']['goal_cards'] is True and all(x in dv for x in (k, 'enforce.band_pid', 'engine_safety.goal_cards')) and all(x in en['_doc'] for x in ('glide', 'band_pid')), None)
    check('F2. which way raises risk: only out of on; into on, and between off and shadow, nothing', L(k, 'on', 'off') and L(k, 'on', 'shadow') and not any(L(k, a, b) for a, b in (('off', 'on'), ('shadow', 'on'), ('off', 'shadow'), ('shadow', 'off'), ('on', 'on'))) and PL.has_direction(k) and PL.ENFORCE_WAITS == {'glide', 'demote_by_owner', 'hv_move_cash', 'raise_by_owner'}, None)          # (S2E fix round, the owner's decisions: + leaving 'on' of hv_move_cash and raise_by_owner)
    import goalcards as GC; u = [x for x in PL.uncalibrated() if x.startswith(('param.glide', 'param.band_pid'))]; check('F3. the glide\'s two numbers are the registered definition of D1.4; the one number of this batch that nothing calibrated is declared and marked so, and the log takes it from there', (GC.GLIDE_DIAL, GC.GLIDE_MONTHS) == (.75, 36) and u == ['param.band_pid.late_s'] and PL.param('band_pid.late_s') == BP.LATE_S == 900 and 'params.band_pid' in dv and "late_s=POL.param('band_pid.late_s',conf)" in src('engine.py'), u)
    check('F4. the definition of the band is frozen: a change of any number of it changes its id, and the log\'s rows carry the id', BP.SPEC_ID == 'f81a30d497a0' and BP.SPEC['horizon_h'] == 4 and BP.SPEC['KI'] == 10., BP.SPEC_ID)
    t = src('goalcards.py') + src('bandpid.py'); check('F5. the new files have no network code, no key and no order', not re.search(r'^\s*(import|from)\s+[^\n]*\b(urllib|http|socket|requests|cexapi|websockets)\b', t, re.M) and '.place(' not in t and '_send(' not in t and 'secrets' not in t, None)
    K = open(os.path.join(ROOT, 'KNOWN_LIMITS.txt'), encoding='utf-8').read(); check('F6. the limits file says what these are not', K.count('S2F') >= 3 and 'לא תחזית' in K, None)


sect('equivalence', a_equiv)
sect('on', a_on)
sect('arithmetic', b_math)
sect('click', b_on)
sect('day', b_day)
sect('faults', b_faults)
sect('never above', b_never)
sect('page', b_page)
sect('road', b_road)
sect('routes', c_routes)
sect('plan', c_plan)
sect('private', c_private)
sect('target', c_v7)
sect('band port', d_port)
sect('band log', d_log)
sect('band score', d_score)
sect('band weight', d_weight)
sect('cards', e_cards)
sect('numbers', e_numbers)
sect('view', e_view)
sect('G1', e_g1)
sect('pages', e_pages)
sect('registry', f_reg)
sect('base', g_base)
sect('gap base', g_gap)
sect('approved plan', g_plan)
sect('ledger', g_ledger)
sect('stuck', g_stuck)
sect('replaced', g_replaced)
sect('damaged', g_damaged)
sect('words', g_words)
SC.cleanup()
try:
    from eng993 import HOMES
    for h_ in HOMES: shutil.rmtree(h_, ignore_errors=True)
except Exception: pass
print('FAILED:', len(FAILED), flush=True)
sys.exit(1 if FAILED else 0)
