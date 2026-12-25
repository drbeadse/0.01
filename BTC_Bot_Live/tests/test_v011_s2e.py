"""V0.11 stage 2, batch S2E (the owner's request, task 60; PREREG-2 P0-C1, P0-C2, O13, O15, O24(a)): every module of real money moves to shadow and back by the
owner's click, paper twins measure how well the paper engine reproduces the real account, and every promotion and demotion is a proposal.

The executor itself (LiveBot on its own RealVenue) runs against an in-process CEX.IO on a simulated clock (s2c_scen.py, s2e_scen.py), and the engine in a throwaway
folder. No internet, no keys, no real orders; synthetic prices only: no stored market data is read (the plan check uses the frozen engine's own daily targets up to 2025-12-08).

Each section stands alone. A = the equivalence with the code before this batch (tests/fixtures/s2e_base.json.gz, recorded on it), B = the moves, C = the harvest's cash, D = the twins,
E = the proposals, F = the engine (governance, pages), G = the registry and the documents."""
import os, sys, json, gzip, time, math, random, traceback, collections, copy, re, shutil, inspect
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'; os.environ.setdefault('BOT_HALT_MODE', 'warn')
os.fsync = lambda fd: None                                          # thousands of state writes; the durability itself is stage 0's test
import s2c_scen as SC, s2e_scen as SE
FAILED = []
HM = ('warn', 'entry', 'stop')


def check(name, ok, info=None):
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else ' ' + str(info)[:1500]), flush=True)
    if not ok: FAILED.append(name)


def sect(name, fn):
    try: fn()
    except Exception: check(name + ' (ran without an error)', False, traceback.format_exc()[-1500:])


def jj(x): return json.loads(json.dumps(x))
def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()
def base(): return json.load(gzip.open(os.path.join(here, 'fixtures', 's2e_base.json.gz'), 'rt', encoding='utf-8'))
def buys(x, s, since=0.): return [o for o in x.orders_ if o['side'] == 'BUY' and str(o['cid']).startswith('bl' + s[:2]) and o['t'] > since]
def sells(x, s, since=0.): return [o for o in x.orders_ if o['side'] == 'SELL' and str(o['cid']).startswith('bl' + s[:2]) and o['t'] > since]
def live(x, s, side='BUY'): return [o for o in x.orders_ if o['side'] == side and str(o['cid']).startswith('bl' + s[:2]) and o['status'] in ('NEW', 'PARTIALLY_FILLED')]
def codes(b):
    out = collections.Counter(); d = f'{b.dir}/blocks'
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []: out.update(json.loads(x)['code'] for x in open(f'{d}/{f}', encoding='utf-8') if x.strip())
    return out
def run(b, sim, k, dt, pl):
    for _ in range(k): SC.step(b, sim, dt=dt, plan=pl)
def settle(b, sim, pl, k=130, dt=20.): run(b, sim, k, dt, pl)          # a chase of the core on a flat price: its half hour passes and it crosses
def iso(t): return time.strftime('%Y-%m-%d %H:%M', time.gmtime(t))


NEW = ('twins', 'hv_move_cash', 'demote_by_owner', 'raise_by_owner')
OFF = {k: 'off' for k in NEW}


class Driver:
    """the engine's part around an executor: a twin layer that follows every step"""
    def __init__(self, mode='shadow'): self.mode = mode; self.L = None; self.n = 0
    def hook(self, b, i=0):
        import twins as TW
        if self.L is None: self.L = TW.Layer(b.home, {'main': b}, lambda: self.mode, clock=b.clock)
        self.L.attach()
    def watch(self, b): self.n += self.L.tick()


# ================================================================ A. nothing changed by default: off and shadow, each halt mode
def a_equiv():
    B = base()
    for hm in HM:
        D = Driver('shadow'); r, b, x = SE.mods(hm, enforce=dict(twins='shadow', hv_move_cash='shadow', demote_by_owner='shadow', raise_by_owner='shadow'), hook=D.hook, watch=D.watch); r = jj(r)
        check(f'A1. {hm}: six days with every module in real money, the paper twin beside them and the four switches in shadow: every order, cancel, book, halt and journal line as before this batch', r == B['mods'][hm] and D.n > 300 and len(r['orders']) >= 20,
              ([k for k in r if r[k] != B['mods'][hm].get(k)], D.n))
        r0 = jj(SE.mods(hm, enforce=OFF, safety=dict(module_moves=False))[0])
        check(f'A2. {hm}: the same with every switch of the batch off', r0 == B['mods'][hm], [k for k in r0 if r0[k] != B['mods'][hm].get(k)])
    a = jj(SC.native('entry', faults=True, enforce=OFF)[0]); c = jj(SC.native('entry', faults=True)[0])
    check('A3. with faults of the exchange (entry mode): the same orders off, at the defaults and before this batch', a == c == B['native']['faults:entry'], None)
    # a day on the recorded-book venue (0.3-1): the twin follows a LiveBot that trades on a ReplayVenue
    import s2a_fix_scen as SF, livebot as LB, twins as TW
    R = {}; s0 = LB.LiveBot.step; got = [0]
    for m in ('off', 'shadow'):
        LY = {}
        def st(self):
            if type(self) is not LB.LiveBot: return s0(self)
            if id(self) not in LY: LY[id(self)] = TW.Layer(self.home, {'main': self}, lambda: m, clock=self.clock)
            LY[id(self)].attach(); r = s0(self); got[0] += LY[id(self)].tick(); return r
        LB.LiveBot.step = st
        try: R[m] = {hm: jj({k: v for k, v in SF.rday(hm, dict(OFF, twins=m) if m == 'off' else None).items() if k != 'bot'}) for hm in HM}
        finally: LB.LiveBot.step = s0
    check('A4. six hours on the replay venue, warn, entry and stop: the same with the layer off and with the twin following every step', R['off'] == R['shadow'] and got[0] > 1000, (got, [h for h in HM if R['off'][h] != R['shadow'][h]]))


# ================================================================ B. the moves
def b_core():
    for hm in HM:
        LB, sim, x, b = SE.real(5, hm, sleeves=dict(bid=True, swing=True, lab=True), budget=150., lots=[(.0004, 50000., 50600.)], btc=.0004, flat=True)
        pl = SE.plan(sim, .5, 0, lab=.5); settle(b, sim, pl); h0 = b._held('core'); lab0 = b._held('lab'); r = b.module_shadow('core', 'מבחן'); t0 = sim.t; run(b, sim, 100, 30., pl)
        ok = r['ok'] and h0 > .005 and b._held('core') < 1e-6 and not buys(x, 'core', t0) and sells(x, 'core', t0) and b.st['core']['target'] == .5 and abs(b._held('lab') - lab0) < 1e-3 and b.module_state('core') == 'shadow'
        run(b, sim, 30, 30., SE.plan(sim, .75, 1, lab=.5)); still = not buys(x, 'core', t0) and b.st['core']['target'] == .75
        check(f'B1. {hm}: the core to shadow: it sells all it holds by its own orders and buys nothing more, also at V7\'s next raise; V7\'s target goes on being taken and recorded, and the other modules go on', ok and still, (r, h0, b._held('core'), b.st['core'], len(buys(x, 'core', t0)), lab0, b._held('lab')))
        why = b.module_real_why('core'); t1 = sim.t; q = b.module_real('core'); run(b, sim, 100, 30., SE.plan(sim, .75, 1, lab=.5)); eq = x.usd + x.btc * sim.mid()
        check(f'B2. {hm}: back in real money the core buys up to V7\'s target again', why is None and q['ok'] and buys(x, 'core', t1) and .55 * eq < b._held('core') * sim.mid() < .80 * eq, (why, q, b._held('core') * sim.mid() / eq))


def b_sleeves():
    for hm in HM:
        LB, sim, x, b = SE.real(5, hm, sleeves=dict(bid=True, swing=True, lab=True), flat=True); sg = dict(at=iso(sim.t), p=.8, theta=.65); bd = dict(state=1, placed=iso(sim.t), level=sim.mid() * .99, notional=200., hold_days=2)
        pl = SE.plan(sim, .5, 0, bid=bd, swing=sg, lab=.5); run(b, sim, 8, 10., pl); rest = {s: len(live(x, s)) for s in ('bid', 'swing')}; t0 = sim.t
        r = {s: b.module_shadow(s, 'מבחן')['ok'] for s in ('bid', 'swing', 'lab')}; now = {s: len(live(x, s)) for s in ('bid', 'swing', 'lab')}; sim.shift(-250); run(b, sim, 40, 30., pl)
        check(f'B3. {hm}: the range buy, the swing and the laboratory\'s rule to shadow: their resting buys leave the exchange at the click, and a price that falls through their levels buys nothing',
              all(r.values()) and rest['bid'] and not any(now.values()) and not any(buys(x, s, t0) for s in r) and b._held('lab') * sim.mid() < 1. and b._held('bid') == b._held('swing') == 0., (r, rest, now, {s: b._held(s) for s in r}))
        LB, sim, x, b = SE.real(5, hm, sleeves=dict(lab=True), flat=True); pl = SE.plan(sim, .5, 0, lab=.8); settle(b, sim, pl); l0 = b._held('lab') * sim.mid(); b.module_shadow('lab', 'מבחן'); t0 = sim.t; run(b, sim, 100, 30., pl)
        check(f'B3b. {hm}: what the rule of the laboratory really held is sold by its own sells, while the rule goes on asking for it', l0 > 5. and b._held('lab') * sim.mid() < 1. and sells(x, 'lab', t0) and not buys(x, 'lab', t0), (l0, b._held('lab'), len(sells(x, 'lab', t0))))
        # a module that holds: its own exit still goes
        LB, sim, x, b = SE.real(5, hm, sleeves=dict(swing=True), flat=True); sg = dict(at=iso(sim.t), p=.8, theta=.65); pl = SE.plan(sim, .5, 0, swing=sg); run(b, sim, 4, 10., pl); sim.shift(-150); run(b, sim, 30, 30., pl); held = b._held('swing'); t0 = sim.t
        b.module_shadow('swing', 'מבחן'); run(b, sim, 6, 30., pl); kept = b._held('swing'); sim.shift(900); run(b, sim, 60, 60., pl)
        check(f'B4. {hm}: a swing that holds is not dumped at the click: it leaves by its own target, and then nothing is left', held > 0 and abs(kept - held) < 1e-9 and [o for o in sells(x, 'swing') if o['status'] == 'FILLED' or o['true'] > 0] and b._held('swing') < 1e-9 and b._mod('swing').get('flat'), (held, kept, b._held('swing'), b._mod('swing')))


def b_faults():
    # the exchange does not answer at the click; it is tried again on every step, and the books say shadow at once
    LB, sim, x, b = SE.real(5, sleeves=dict(bid=True), flat=True); bd = dict(state=1, placed=iso(sim.t), level=sim.mid() * .99, notional=200., hold_days=2); pl = SE.plan(sim, 0., 0, bid=bd); run(b, sim, 6, 10., pl); n = len(live(x, 'bid'))
    x.fail_all = True; r = b.module_shadow('bid', 'מבחן'); s = b.module_state('bid'); still = len(live(x, 'bid')); x.fail_all = False; run(b, sim, 3, 10., pl)
    check('B5. the exchange does not answer at the click: the move holds in the books at once, and the resting buy is cancelled at the next steps', n == 1 and r['ok'] and s == 'shadow' and still == 1 and not live(x, 'bid'), (n, r, s, still, len(live(x, 'bid'))))
    # the restart: from the last state, and from an older copy of it (the owner's click is read back from the audit journal)
    LB, sim, x, b = SE.real(5, sleeves=dict(bid=True, lab=True), flat=True); pl = SE.plan(sim, .5, 0, lab=.5); settle(b, sim, pl); old = open(f'{b.dir}/state.json', encoding='utf-8').read(); b.module_shadow('core', 'מבחן'); t0 = sim.t
    LB, sim, x, b2 = SE.real(5, sleeves=dict(bid=True, lab=True), home=b.home, sim=sim, x=x, LB=LB); s1 = b2.module_state('core')
    for f in os.listdir(b.dir):
        if f.startswith('state.json'): os.remove(f'{b.dir}/{f}')
    open(f'{b.dir}/state.json', 'w', encoding='utf-8').write(old)
    LB, sim, x, b3 = SE.real(5, sleeves=dict(bid=True, lab=True), home=b.home, sim=sim, x=x, LB=LB); s2 = b3.module_state('core'); run(b3, sim, 110, 30., SE.plan(sim, .75, 1, lab=.5))
    check('B6. a restart keeps the move, also when the books came back from a copy older than the click', s1 == s2 == 'shadow' and not buys(x, 'core', t0) and b3._held('core') < 1e-6, (s1, s2, b3._held('core')))
    b3.module_real('core'); LB, sim, x, b4 = SE.real(5, sleeves=dict(bid=True, lab=True), home=b.home, sim=sim, x=x, LB=LB); check('B7. and the way back too', b4.module_state('core') == 'real', b4.st.get('modules'))
    # halts: a hard stop does not end the move, and the exits of a module in shadow go under an entry-only block
    LB, sim, x, b = SE.real(5, 'entry', flat=True); pl = SE.plan(sim, .5, 0); settle(b, sim, pl); b.st['halts'] = [dict(kind='balance', reason='מבחן', t=sim.t, last=sim.t + 1e6, entry_only=True)]; h0 = b._held('core'); b.module_shadow('core', 'מבחן'); run(b, sim, 100, 30., pl)
    check('B8. an entry-only block is on: the core in shadow still sells to 0 (an exit is never held)', h0 > .005 and b._held('core') < 1e-6, (h0, b._held('core')))
    b.st['halts'] = [dict(kind='manual', reason='מבחן', t=sim.t)]; w = b.module_real_why('core'); r = b.module_real('core')
    check('B9. a stopped account takes no module back to real money', w and not r['ok'] and b.module_state('core') == 'shadow', (w, r))


def b_refuse():
    LB, sim, x, b = SE.real(5, sleeves=dict(swing=False, lab=True), flat=True); run(b, sim, 6, 10., SE.plan(sim, .5, 0))
    r = [b.module_shadow('nothing'), b.module_shadow('swing'), b.module_real('core'), b.module_real('swing')]
    check('B10. an unknown module, one that is not in real money, and a way back that was never left are refused with a reason', all(not q['ok'] and q['error'] for q in r), r)
    b.cfg['safety']['module_moves'] = False; r = b.module_shadow('core'); b.cfg['safety']['module_moves'] = True; b.module_shadow('core'); b.cfg['safety']['module_moves'] = False; t0 = sim.t; run(b, sim, 40, 30., SE.plan(sim, 1., 1))
    check('B11. the switch off: no move from the page; a module already in shadow stays there (turning a switch off raises no risk)', not r['ok'] and b.module_state('core') == 'shadow' and not buys(x, 'core', t0), (r, b.module_state('core')))
    # the two guards, each alone (either one hides that the other is gone in a whole run)
    LB, sim, x, b = SE.real(5, sleeves=dict(bid=True, lab=True), flat=True); pl = SE.plan(sim, .5, 0, lab=.5); settle(b, sim, pl); g0 = {s: b._entry_gate(s) for s in ('core', 'bid', 'lab')}; b.module_shadow('lab'); b.module_shadow('core'); g1 = {s: (b._entry_gate(s) or (None,))[0] for s in ('core', 'bid', 'lab')}
    b.cfg['safety']['one_gate'] = False; old = [b.blocked(entry=True, sleeve=s) for s in ('core', 'bid', 'lab')] + [b.blocked(sleeve='lab'), b._entry_code('lab'), b._entry_why('lab') == LB.MOD_WHY]; b.cfg['safety']['one_gate'] = True
    check('B11b. the entry gate alone: it names the modules in shadow and no other, with its own code; what is not an entry is not blocked; the same with the old gate (one_gate off)', g0 == dict(core=None, bid=None, lab=None) and g1 == dict(core='module_shadow', bid=None, lab='module_shadow') and old == [True, False, True, False, 'module_shadow', True], (g0, g1, old))
    q = b.last_quote; n0 = len(x.orders_); r = {s: b._place(s, 'buy', .0006, round(q['bid'] * .99, 1), tif='GTC') for s in ('core', 'lab')}; n1 = len(x.orders_); s1 = b._place('lab', 'sell', min(.0004, b._held('lab')), round(q['ask'] * 1.02, 1), tif='GTC'); n2 = len(x.orders_)
    check('B11c. the last guard alone: a buy of a module in shadow that reaches _place by any path sends nothing and is recorded; its sell goes out', r == dict(core=None, lab=None) and n1 == n0 and n2 == n1 + 1 and s1 is not None and codes(b)['module_shadow'] >= 2, (r, n0, n1, n2, s1, codes(b)))
    b._ctl()['sl']['lab'] = dict(b._ctl()['sl'].get('lab') or {}, state='HALTED', stopped=True); b.module_shadow('lab') if b.module_state('lab') == 'real' else b._mod_set('lab', sim.t, 'x')
    check('B12. a module that was also stopped does not come back by this way: the stop has its own', 'עצור' in (b.module_real_why('lab') or '') and not b.module_real('lab')['ok'], b.module_real_why('lab'))
    LB, sim, x, b = SE.real(5, flat=True, budget=150.); run(b, sim, 4, 10., SE.plan(sim, .5, 0)); b.module_shadow('harvest'); a = b.set_harvest(mode='real', budget=150., confirm=LB.HV_CONFIRM); c = b.auto_raise('loop', 'x', mode='real', budget=150.)
    run(b, sim, 3, 20., SE.plan(sim, .5, 0)); n1 = b._hv().get('no_buy_code'); b._hv()['mode'] = 'real'; t0 = sim.t; run(b, sim, 20, 20., SE.plan(sim, .5, 0)); n2 = b._hv().get('no_buy_code'); hb = buys(x, 'harvest', t0); b._hv()['mode'] = 'paused'
    check('B13b. the harvest itself says why it does not buy, and buys nothing even when its books say "real" (a state file from before the move)', n1 == n2 == 'module_shadow' and not hb, (n1, n2, len(hb)))
    check('B13. a harvest the owner moved to shadow is not brought back by any other caller (the loop, the old button): the reason says so', not a['ok'] and a.get('code') == 'module_shadow' and not c['ok'] and b._hv()['mode'] == 'paused' and b.module_state('harvest') == 'shadow', (a, c))
    b.cfg['safety']['hv_real'] = True; q = b.hv_owner_real(mode='real', budget='x', confirm=LB.HV_CONFIRM); s0 = b.module_state('harvest'); b._need_bal = True; run(b, sim, 2, 10., SE.plan(sim, .5, 0)); q2 = b.hv_owner_real(mode='real', budget=150., confirm=LB.HV_CONFIRM)
    check('B14. the owner\'s own approved request brings it back; one that fails leaves it in shadow', not q['ok'] and s0 == 'shadow' and q2['ok'] and b.module_state('harvest') == 'real', (q, s0, q2, b.module_state('harvest')))


def b_random():
    """2,400 steps, random moves of every module to shadow and back, in the three halt modes: what must hold after every step"""
    bad = []; moves = 0; n = 0; sold = 0
    for sd in range(6):
        hm = HM[sd % 3]; rnd = random.Random(sd); LB, sim, x, b = SE.real(100 + sd, hm, sleeves=dict(bid=True, swing=True, lab=True), budget=150., lots=[(.0004, 50000., 50800.)], btc=.0004, vol=1.5); since = {}; k = 0; ap = 0.; rel0 = 0.
        run(b, sim, 3, 10., SE.plan(sim, .5, 0)); tgt = .5; bd = None; sg = None; lab = .5; hv0 = b.hv_value(sim.mid())
        for i in range(400):
            if i % 25 == 0: k += 1; tgt = rnd.choice([0., .25, .5, .75, 1.]); lab = rnd.choice([0., .5, 1.]); sg = dict(at=iso(sim.t), p=.8, theta=.65); bd = dict(state=1, placed=iso(sim.t), level=sim.mid() * .995, notional=150., hold_days=1)
            if rnd.random() < .06:
                s = rnd.choice(LB.MODULES); m = b.module_state(s)
                if m in ('real', 'paused'): q = b.module_shadow(s, 'x'); moves += q['ok']; since[s] = sim.t if q['ok'] else since.get(s)
                elif m == 'shadow' and s != 'harvest': q = b.module_real(s); moves += q['ok']; (since.pop(s, None) if q['ok'] else None)
            SC.step(b, sim, dt=rnd.choice([10., 30., 120.]), plan=SE.plan(sim, tgt, k, bid=bd, swing=sg, lab=lab)); n += 1
            for s, t in since.items():
                if buys(x, s, t): bad.append((sd, i, s, 'bought in shadow'))
                if i % 5 == 0 and [o for o in live(x, s) if o['t'] <= t] and sim.t > t + 300: bad.append((sd, i, s, 'an old buy still rests'))
            if 'harvest' in since:
                R = b._hv().get('real') or {}
                if abs(float(R.get('paid_out') or 0.)) > 1e-6 or float(R.get('budget_in') or 0.) < 150. - 1e-6 + float(0.): bad.append((sd, i, 'the harvest\'s money moved', R.get('paid_out'), R.get('budget_in')))
            if abs(b._books_btc() - x.btc) > 1e-6: bad.append((sd, i, 'books', b._books_btc(), x.btc)); break
        sold += len(sells(x, 'core'))
    check(f'B15. {n} random steps with {moves} moves: a module in shadow never sends a buy and leaves none resting, the harvest\'s money never leaves it, and the books equal the exchange', not bad and moves > 60 and sold > 3, (bad[:4], len(bad), moves))


def _older(b, old):
    """the account's books replaced by an older copy; the journal of the owner's acts stays"""
    for f in os.listdir(b.dir):
        if f.startswith('state.json'): os.remove(f'{b.dir}/{f}')
    open(f'{b.dir}/state.json', 'w', encoding='utf-8').write(old)


def b_replay():
    """S2E fix round: the owner's acts replayed on books older than them end where living through them ended: each module, in each order of the acts; the harvest first"""
    K = dict(sleeves=dict(bid=True, swing=True, lab=True), safety=dict(hv_real=True)); RT = lambda b, sim, x, LB: SE.real(7, home=b.home, sim=sim, x=x, LB=LB, **K)[3]
    def rig_(w=1.):
        LB, sim, x, b = SE.real(7, 'warn', budget=200., flat=True, **K); pl = SE.plan(sim, w, 0, lab=.5); settle(b, sim, pl); return LB, sim, x, b, SE.plan(sim, w, 1, lab=.5)
    def back(b, s, LB, budget=200.): return b.hv_owner_real(mode='real', budget=budget, confirm=LB.HV_CONFIRM) if s == 'harvest' else b.module_real(s)
    def sig(b): h = b._hv(); R = h.get('real') or {}; return dict({m: b.module_state(m) for m in ('core', 'harvest', 'bid', 'swing', 'lab')}, mode=h['mode'], budget=R.get('budget_in'), cash=round(float(R.get('cash') or 0.), 2), keep=b._hv_keep(), down=bool(b.st['core'].get('owner_down')), rel=bool(h.get('rel')), stop=h.get('stop_buys'), ok=bool(h.get('confirmed')))
    for s in ('harvest', 'core', 'bid', 'swing', 'lab'):
        out = {}
        for acts in (('shadow',), ('shadow', 'real'), ('shadow', 'real', 'shadow')):
            LB, sim, x, b, pl = rig_(); old = open(f'{b.dir}/state.json', encoding='utf-8').read(); ok = True
            for a in acts:
                r = b.module_shadow(s, 'מבחן') if a == 'shadow' else back(b, s, LB); ok &= bool(r.get('ok')); sim.advance(1.)
            lived = sig(b); _older(b, old); b2 = RT(b, sim, x, LB); again = sig(b2); c0 = b2._held('core'); v0 = b2.hv_value(sim.mid()); n0 = x.usd; t0 = sim.t; run(b2, sim, 90, 120., pl)
            rich = (b2._held('core') - c0) * sim.mid(); out['+'.join(acts)] = dict(ok=ok, same=lived == again, lived=lived, again=again, hv=(round(v0, 1), round(b2.hv_value(sim.mid()), 1)), core=round(rich, 1), doubt=b2._mod(s).get('doubt'))
        good = all(o['ok'] and o['same'] and o['again'][s] == ('real' if k.endswith('real') else 'shadow') and not o['doubt'] and o['hv'][0] > 195. and o['hv'][1] > 195. and (o['core'] < (55. if s == 'lab' else 2.) if s != 'core' or k.endswith('real') else o['core'] < -400.) for k, o in out.items())
        check(f'B16. {s}: a start on books older than the owner\'s acts (to shadow; and back; and to shadow again) ends in the same state as living through them, and in the three hours after it not a dollar of the harvest leaves it (the core gets at most what the laboratory\'s rule itself sold)', good, {k: {a: c for a, c in o.items() if a not in ('lived', 'again')} | {a: (c, o['again'][a]) for a, c in o['lived'].items() if c != o['again'][a]} for k, o in out.items()})
    # the core that comes back: nothing is left of the exit order that its move gave (owner_down), as after module_real
    LB, sim, x, b, pl = rig_(); b.module_shadow('core', 'מבחן'); old = open(f'{b.dir}/state.json', encoding='utf-8').read(); d0 = json.loads(old)['core'].get('owner_down'); b.module_real('core'); _older(b, old); b = RT(b, sim, x, LB)
    check('B17. the core taken back to real money and read back from the journal: the exit order of its move to shadow is not left behind, as when he clicks', d0 is True and b.module_state('core') == 'real' and not b.st['core'].get('owner_down') and b.st['core'].get('pending'), (d0, b.st['core']))
    # another budget was approved after these books were written; an approved release goes on
    LB, sim, x, b, pl = rig_(.5); old = open(f'{b.dir}/state.json', encoding='utf-8').read(); b.module_shadow('harvest', 'מבחן'); r = back(b, 'harvest', LB, 260.); s0 = sig(b); _older(b, old); b = RT(b, sim, x, LB); s1 = sig(b)
    check('B18. he took the harvest back with another budget: the replay gives it the budget he approved', r['ok'] and s0 == s1 and s1['budget'] == 260. and s1['cash'] == 260. and s1['mode'] == 'real', (r, s0, s1))
    LB, sim, x, b, pl = rig_(); old = open(f'{b.dir}/state.json', encoding='utf-8').read(); b.module_shadow('harvest', 'מבחן'); r = b.hv_move_release(80.); v = b.hv_value(sim.mid()); _older(b, old); b = RT(b, sim, x, LB); run(b, sim, 5, 30., pl); w = b.hv_value(sim.mid())
    check('B19. a release he approved, and a crash onto older books: the same sum leaves, once', r['ok'] and abs(v - 120.) < .5 and abs(w - v) < .5 and b.module_state('harvest') == 'shadow' and not b._hv().get('rel'), (r, v, w))
    # what cannot be read with certainty: the harvest is held, and the page says why
    res = {}
    def cut(name, books=None, line=True, acts=('shadow', 'real'), nolots=False):
        LB, sim, x, b, pl = rig_(); old = json.loads(open(f'{b.dir}/state.json', encoding='utf-8').read())
        if not line: b._mod_facts = lambda s: {}          # the journal's line as the build before wrote it: the act and nothing of the money
        if nolots: f0 = b._mod_facts; b._mod_facts = lambda s: {k: v for k, v in f0(s).items() if k not in ('open', 'stop', 'sell')}          # (a line of the build before the last checks: its numbers, without its lots)
        for a in acts: b.module_shadow('harvest', 'מבחן') if a == 'shadow' else back(b, 'harvest', LB); sim.advance(1.)
        if books: books(old, x)
        _older(b, json.dumps(old)); b = RT(b, sim, x, LB); c0 = b._held('core'); v0 = b.hv_value(sim.mid()); run(b, sim, 90, 120., pl); row = next(r for r in b.modules_view()['rows'] if r['module'] == 'harvest')
        res[name] = dict(state=b.module_state('harvest'), why=row.get('doubt'), core=round((b._held('core') - c0) * sim.mid(), 1), hv=(round(v0, 1), round(b.hv_value(sim.mid()), 1)), buys=len(live(x, 'harvest')))
    cut('the line of an earlier build', line=False)
    def lots_(o, x): x.btc += .001; x.usd -= 50.; o['harvest']['real'].update(started=1., seq=1, lots=[dict(id=1, t=1.79e9, q=.001, ent=50000., lv=50000., tp=50500., amt=50., vol=.02)], cash=150.)
    cut('open lots of another ladder', lots_)
    def less(o, x): o['harvest']['real'].update(budget_in=500.)
    cut('a budget that does not fit', less, nolots=True)          # (a line that names its lots has the cash of that moment: tests/test_v011_fine.py L)
    check('B20. the mode or the budget cannot be read with certainty (a journal line of an earlier build; books with the lots of another ladder; a budget that does not fit): the harvest stays in shadow, its money set aside, and the page says why',
          all(r['state'] == 'shadow' and r['why'] and r['core'] < 2. and r['buys'] == 0 and abs(r['hv'][0] - r['hv'][1]) < 1. for r in res.values()) and len({r['why'] for r in res.values()}) == 3 and all(k in src('rules.html') for k in ('x.doubt',)), res)
    LB, sim, x, b, pl = rig_(); old = json.loads(open(f'{b.dir}/state.json', encoding='utf-8').read()); b.module_shadow('harvest', 'מבחן'); back(b, 'harvest', LB); old['harvest'] = dict(mode='shadow'); _older(b, json.dumps(old)); b = RT(b, sim, x, LB); s1 = sig(b); run(b, sim, 60, 60., pl)
    check('B21. books that have no ladder at all: the harvest is made again from the journal, in real money with its budget; its first step is an ordinary one', s1['harvest'] == 'real' and s1['mode'] == 'real' and s1['budget'] == 200. and s1['cash'] == 200. and not b._hard(), (s1, b.st['halts']))
    # a request that was cancelled while it ran (hv_restore): the journal says so too
    LB, sim, x, b, pl = rig_(); old = open(f'{b.dir}/state.json', encoding='utf-8').read(); b.module_shadow('harvest', 'מבחן'); snap = b.hv_snapshot(); back(b, 'harvest', LB); b.hv_restore(snap, 'בוטל'); s0 = sig(b); _older(b, old); b = RT(b, sim, x, LB)
    check('B22. a return to real money that was cancelled while it ran: the harvest is in shadow again, and stays there after a crash onto older books', s0['harvest'] == 'shadow' and sig(b)['harvest'] == 'shadow' and sig(b)['keep'] == 'mod', (s0, sig(b)))


def b_dust():
    """S2E fix round: a core in shadow leaves to the exchange's minimum, not to V7's trade band"""
    res = {}
    for hm in HM:
        for usd, w in ((9820., 180.), (1000., 60.), (100., 25.)):
            LB, sim, x, b = SE.real(5, hm, flat=True, usd=usd, btc=w / 50000.); pl = SE.plan(sim, w / (usd + w), 0); run(b, sim, 20, 30., pl); h0 = b._held('core') * sim.mid(); b.module_shadow('core', 'מבחן'); run(b, sim, 120, 60., pl); res[hm, w] = (round(h0, 1), round(b._held('core') * sim.mid(), 2), bool(b._mod('core').get('flat')), b._mod('core').get('dust'))
    check('B23. a core under V7\'s 2% band moved to shadow is sold: two hours later it holds nothing, in each halt mode', all(h > 20. and a < .01 and f and not d for h, a, f, d in res.values()), res)
    LB, sim, x, b = SE.real(5, 'warn', flat=True, usd=9820., btc=180. / 50000.); D = {}
    for on in (True, False):
        LB, sim, x, b = SE.real(5, 'warn', flat=True, usd=9820., btc=180. / 50000., safety=dict(module_moves=on)); run(b, sim, 20, 30., SE.plan(sim, .018, 0)); t0 = sim.t; run(b, sim, 60, 60., SE.plan(sim, 0., 1)); D[on] = (round(b._held('core') * sim.mid(), 1), b.st['core'].get('gap_why') or '', len(sells(x, 'core', t0)))
    check('B24. V7\'s own band of a core in real money does not change: at V7\'s target 0 the same small core is kept, as before', D[True] == D[False] and D[True][0] > 170. and D[True][2] == 0, D)
    # under the exchange's minimum: said in numbers, never as "flat"; and sold when the price brings it over
    LB, sim, x, b = SE.real(5, 'warn', flat=True, usd=1000., btc=.00008); lim = b.venue.limits(); mn = lim.min_usd(sim.mid()); run(b, sim, 10, 30., SE.plan(sim, .004, 0)); b.module_shadow('core', 'מבחן'); run(b, sim, 30, 60., SE.plan(sim, .004, 0)); row = next(r for r in b.modules_view()['rows'] if r['module'] == 'core'); ev = [e for e in b.st['events'] if 'למינימום של הבורסה' in str(e)]
    left = b._held('core') * sim.mid(); d = row.get('dust') or {}
    check('B25. what is under the exchange\'s minimum: the page\'s row has what is left and the minimum, in numbers, the event says it once, and the module is not called empty', 0 < left < mn and not row['flat'] and abs(d.get('usd', 0) - left) < .02 and abs(d.get('min_usd', 0) - mn) < .02 and len(ev) == 1 and 'x.dust' in src('rules.html') and 'מתחת למינימום של הבורסה' in src('rules.html'), (left, mn, row, len(ev)))
    L_ = {}
    for lot in (.0012, .00012):          # 60$ of an account of about 10,000$: under a tenth of the rule's share, over the exchange's minimum; and 6$
        LB, sim, x, b = SE.real(5, 'warn', flat=True, usd=9900., btc=lot, sleeves=dict(core=True, lab=True)); b.st['core']['btc'] = 0.; b.st['lab']['lot'] = lot; b.save(); pl = SE.plan(sim, .0, 0, lab=.01); run(b, sim, 3, 20., pl); l0 = b._held('lab') * sim.mid(); b.module_shadow('lab', 'מבחן'); run(b, sim, 60, 60., pl); L_[lot] = (round(l0, 1), round(b._held('lab') * sim.mid(), 2), b._mod('lab').get('flat'), b._mod('lab').get('dust'), len(buys(x, 'lab')))
    check('B26. the laboratory\'s rule in shadow the same way: its own band (a tenth of its share) does not hold what the exchange takes; what the exchange does not take is said in numbers', L_[.0012][0] > 55. and L_[.0012][1] < .01 and L_[.0012][2] and L_[.00012][1] > 5. and not L_[.00012][2] and (L_[.00012][3] or {}).get('min_usd') and not any(v[4] for v in L_.values()), L_)


def b_noex():
    """S2E fix round: the click with no exchange at all; the texts; what module_moves refuses"""
    LB, sim, x, b = SE.real(5, sleeves=dict(bid=True), flat=True, budget=200.); bd = dict(state=1, placed=iso(sim.t), level=sim.mid() * .99, notional=200., hold_days=2); pl = SE.plan(sim, .5, 0, bid=bd); settle(b, sim, pl); n = len(live(x, 'bid')); v = b.venue; b.venue = None
    r = {s: b.module_shadow(s, 'מבחן') for s in ('bid', 'core')}; st_ = {s: b.module_state(s) for s in r}; still = len(live(x, 'bid')); rows = {q['module']: q for q in b.modules_view()['rows']}; ev = ' '.join(str(e) for e in b.st['events'][-4:]); jr = open(f'{b.dir}/state.json', encoding='utf-8').read(); b.venue = v; run(b, sim, 2, 10., pl); after = len(live(x, 'bid')); rows2 = {q['module']: q for q in b.modules_view()['rows']}
    check('B27. no connection to the exchange at the click: the move is recorded at once, the answer, the event and the page\'s row say that the orders are cancelled at the first step in which the exchange answers; and they are', n == 1 and all(q['ok'] and 'בצעד הראשון שבו הבורסה עונה' in q['note'] and 'אין עכשיו חיבור לבורסה' in q['note'] for q in r.values()) and st_ == dict(bid='shadow', core='shadow')
          and still == 1 and rows['bid'].get('waits') and 'אין עכשיו חיבור' in ev and json.loads(jr)['modules'].keys() >= {'bid', 'core'} and after == 0 and not rows2['bid'].get('waits') and 'x.waits' in src('rules.html'), (n, r, st_, still, rows['bid'], after, rows2['bid'].get('waits')))
    T = {}
    for m in ('off', 'shadow'):
        LB, sim, x, b = SE.real(5, sleeves=dict(bid=True, swing=True, lab=True), flat=True, budget=200., enforce=dict(twins=m)); run(b, sim, 5, 10., SE.plan(sim, .5, 0)); T[m] = {s: b.module_say(s) for s in LB.MODULES}
    check('B28. what a move says of the paper twin follows enforce.twins as it is: with the twins off no row promises that a twin goes on', all('התאום שלו ממשיך' in v and 'כבויים' not in v for v in T['shadow'].values()) and all('התאום שלו ממשיך' not in v and 'כבויים' in v for v in T['off'].values()), T)
    LB, sim, x, b = SE.real(5, sleeves=dict(bid=True, lab=True), flat=True, budget=200., safety=dict(module_moves=False), enforce=dict(demote_by_owner='on')); run(b, sim, 5, 10., SE.plan(sim, .5, 0)); H = b.st.setdefault('harm', {}); out = {}
    for s in ('harvest', 'lab'): H.setdefault('s', {})[s] = {}; H.setdefault('cards', {})[s] = dict(id='h' + s, stream=s, state='waiting', act='stop', he=s, text='x')
    b.auto_pause('loop', 'x'); btn = b.module_shadow('bid', 'x'); out['pause'] = b.demote_answer(True); out['pause_state'] = b.module_state('harvest'); b._hv()['mode'] = 'real'; b.st['modules'].pop('harvest', None); out['harm'] = b.harm_answer('harvest', True, to='shadow'); out['lab'] = b.harm_answer('lab', True, to='shadow')
    check('B29. live.safety.module_moves off closes the buttons only: his yes to a proposal that lowers risk (the pause, the harm monitor\'s) moves the module to shadow all the same', not btn['ok'] and all(out[k]['ok'] for k in ('pause', 'harm', 'lab')) and out['pause_state'] == 'shadow' and b.module_state('harvest') == b.module_state('lab') == 'shadow', (btn, out))


# ================================================================ C. the harvest's cash never reaches the core without the owner's release
def _hv(hm='warn', lots=(), enforce=None, safety=None, target=1.):
    LB, sim, x, b = SE.real(7, hm, budget=200., lots=lots, btc=sum(q for q, _, _ in lots), flat=True, enforce=enforce, safety=safety); settle(b, sim, SE.plan(sim, target, 0)); pl = SE.plan(sim, target, 1); settle(b, sim, pl); return LB, sim, x, b, pl          # (two decisions: the core is whole before the test starts)


def c_cash():
    lot = [(.001, 50000., 50500.)]
    for hm in HM:
        LB, sim, x, b, pl = _hv(hm, lot); c0 = b._held('core'); v0 = b.hv_value(sim.mid()); r = b.module_shadow('harvest', 'מבחן'); t0 = sim.t; run(b, sim, 60, 120., pl); held = b._held('core'); cash = b.hv_reserved(booked=True); tp = [o for o in live(x, 'harvest', 'SELL')]
        sim.shift(150); run(b, sim, 60, 120., pl); v1 = b.hv_value(sim.mid()); gone = not b._hv()['real']['lots']; c2 = b._held('core')
        check(f'C1. {hm}: the harvest to shadow with a core at 100%: four hours later its cash is still its own (the core bought nothing with it), its lot keeps its sell order, sells at its target, and the dollars of the sale stay set aside too',
              r['ok'] and cash > 100. and held <= c0 + 2e-5 and tp and gone and c2 <= c0 + 2e-5 and v1 >= v0 - .5 and not buys(x, 'harvest', t0), (r, c0, held, c2, cash, v0, v1, gone))
        q = b.hv_move_release(100.); run(b, sim, 60, 60., pl); c3 = b._held('core'); left = b.hv_value(sim.mid())
        check(f'C2. {hm}: his approved release moves the sum he approved and not a dollar more; the core then buys with it', q['ok'] and q['usd'] == 100. and abs(left - (v1 - 100.)) < .5 and 60. < (c3 - c2) * sim.mid() <= 101., (q, left, v1, (c3 - c2) * sim.mid()))
        b.hv_move_release(); run(b, sim, 3, 30., pl); check(f'C3. {hm}: the rest, when he releases it: the harvest is empty and ends (shadow), still moved by the owner', b.hv_value(sim.mid()) < .01 and b._hv()['mode'] == 'shadow' and b.module_state('harvest') == 'shadow' and not b._hv().get('rel'), (b.hv_value(sim.mid()), b._hv()['mode'], b._hv().get('rel')))
    # a release asked for while a lot is open goes on as the lot is sold
    LB, sim, x, b, pl = _hv('warn', lot); b.module_shadow('harvest', 'מבחן'); v = b.hv_value(sim.mid()); r = b.hv_move_release(v); p1 = b.hv_value(sim.mid()); LB, sim, x, b = SE.real(7, home=b.home, sim=sim, x=x, LB=LB); run(b, sim, 5, 30., pl); sim.shift(150); run(b, sim, 60, 60., pl); w = b.hv_value(sim.mid())
    check('C4. a release approved while a lot is open: the free cash now, the lot\'s dollars when it sells (also after a restart), up to the approved sum; the profit above it stays the harvest\'s', r['ok'] and r['usd'] < v - 40. and p1 > 40. and 0 < w < 3., (r, v, p1, w))


def c_paths():
    lot = [(.001, 50000., 50500.)]; res = {}
    def path(name, act, enforce, lots=lot, dt=300., n=60):
        LB, sim, x, b, pl = _hv('warn', lots, enforce=enforce); c0 = b._held('core'); r = act(b, sim); run(b, sim, n, dt, pl); return (b._held('core') - c0) * sim.mid(), b, r
    acts = dict(shadow=lambda b, s: b.set_harvest(mode='shadow'), off=lambda b, s: b.set_harvest(mode='off'), pause=lambda b, s: b.set_harvest(mode='paused'), stop=lambda b, s: b.stop_sleeve('harvest', why='x'), cut=lambda b, s: (b.set_harvest(mode='paused'), b.set_harvest(budget=75.)),
                authority=lambda b, s: (b.set_harvest('paused'), b.hv_release_cash(45.)))
    for k, a in acts.items():
        lots = [] if k in ('shadow', 'off') else lot
        old, _, _ = path(k, a, OFF, lots); sh, bs, _ = path(k, a, dict(hv_move_cash='shadow'), lots); on, bo, ro = path(k, a, dict(hv_move_cash='on'), lots); res[k] = (round(old, 1), round(sh, 1), round(on, 1), codes(bs)['hv_move_cash_would'], bo.hv_value(bo.last_quote['mid']))
    check('C5. every way the harvest\'s cash used to reach the core (its mode turned to shadow or off, an hour of a pause, a stopped sleeve, a smaller budget, the authority\'s release): off = as before, shadow = as before and recorded, on = the core buys nothing with it and the harvest still has it',
          all(o > 30. and abs(o - s) < 1. and n and h < 2. and v > 120. for o, s, h, n, v in res.values()), res)
    lots = []; r, b, q = path('m', lambda b, s: b.module_shadow('harvest'), OFF, lots); e = [b.hv_release_cash(45.), b.set_harvest(budget=75.), b.set_harvest(mode='off'), b.set_harvest(mode='shadow')]; x_ = b.hv_value(b.last_quote['mid']); b.auto_pause('loop', 'x')
    check('C6. after the button every one of these ways is closed, with the switch off too: the cash stays set aside until the release', r < 2. and x_ > 190. and not e[0]['ok'] and e[0].get('code') == 'hv_cash_held' and not e[1]['ok'] and b.hv_value(b.last_quote['mid']) > 190. and b.hv_reserved() > 190., (r, x_, e[:2], b._hv()['mode']))
    # demotions through the list: the module moves to shadow, its cash stays
    import monitors as MO
    LB, sim, x, b, pl = _hv('warn', lot); c0 = b._held('core'); H = b.st.setdefault('harm', {}); H.setdefault('s', {})['harvest'] = {}; H.setdefault('cards', {})['harvest'] = dict(id='h1', stream='harvest', state='waiting', act='stop', he='קציר טווח', text='x'); r = b.harm_answer('harvest', True, to='shadow'); run(b, sim, 60, 120., pl)
    check('C7. a harm proposal accepted from the list moves the harvest to shadow and its money stays out of the core (the stop of the control page gives it to the core, as before)', r['ok'] and b.module_state('harvest') == 'shadow' and b._held('core') <= c0 + 2e-5 and b.hv_value(sim.mid()) > 190., (r, b._held('core') - c0, b.hv_value(sim.mid())))
    # the emergency sale is not held by any of it
    LB, sim, x, b, pl = _hv('warn', lot); b.module_shadow('harvest', 'x'); run(b, sim, 3, 20., pl); CN = __import__('consent'); CN.CFG['min_wait_s'] = 0.; r = b.liquidate(confirm=CN.ticket('liquidate', {})['ticket']); run(b, sim, 20, 30., pl)
    check('C8. the emergency sale sells everything, a harvest in shadow with its open lot too', x.btc < 2e-6, (r, x.btc))


# ================================================================ D. the twins
def _far(b):
    """the paper venue with the mock exchange's own fill rule (a touch), so what is left is the layer itself"""
    import twins as TW
    TW.own_through = lambda T: {m: 0. for m in TW.MODS}


def d_fidelity():
    import twins as TW
    keep = TW.own_through
    try:
        for hm in HM:
            _far(None); D = Driver(); LB, sim, x, b = SE.real(33, hm, sleeves=dict(bid=True, swing=True, lab=True), budget=200., lots=[(.0004, 50000., 50600.), (.0004, 49500., 51000.)], btc=.0008, vol=.7); tr = 0
            for i in range(1500):
                if i % 150 == 0: k = i // 150; bd = dict(state=1, placed=iso(sim.t), level=sim.mid() * .997, notional=150., hold_days=1); sg = dict(at=iso(sim.t), p=.8, theta=.65); pl = SE.plan(sim, (.5, .75, .25, 1., 0.)[k % 5], k, bid=bd, swing=sg, lab=(.5, 1., 0.)[k % 3])
                D.hook(b); SC.step(b, sim, dt=20., plan=pl); D.watch(b)
            a = D.L.A['main']; d = a.rec['day']; tot = {m: abs(d['real'].get(m, 0.) - d['twin'].get(m, 0.)) for m in TW.MODS}; fills = collections.Counter(j[2] for j in SC.journal_rows(b))
            check(f'D1. {hm}: eight hours, 1,500 steps, ten changes of target: on a venue with the paper engine\'s own fill rule the twin of every module ends within 5 basis points of the real account, with the same bitcoin, and no anchor but the first',
                  sum(tot.values()) <= 5. and all(abs(a.m._held(m) - b._held(m)) * sim.mid() < 5. for m in TW.MODS) and set(d['anchors']) == {'start'} and sum(fills.values()) >= 25 and not a.m.errs, (tot, d['anchors'], dict(fills), a.m.err))
    finally: TW.own_through = keep
    # with the default trade-through the paper engine fills later than this exchange does: the difference is measured, not hidden, and the module's own orders say which rule is right
    D = Driver(); LB, sim, x, b = SE.real(33, 'warn', sleeves=dict(lab=True), vol=1.2)
    for i in range(500):
        if i % 25 == 0: pl = SE.plan(sim, (.5, 1., .25, .75, 0.)[(i // 25) % 5], i // 25, lab=(.5, 1., 0.)[(i // 25) % 3])
        D.hook(b); SC.step(b, sim, dt=20., plan=pl); D.watch(b)
    a = D.L.A['main']; d = a.rec['day']; T = a.rec['own']['core']; far = abs(sum(d['real'].values()) - sum(d['twin'].values())); u0 = TW.own_through(a.rec['own']); T2 = dict(core=dict(T, fills=200)); u1 = TW.own_through(T2)
    check('D2. a real difference in fills is measured (more than 0.5 basis points), the table of the module\'s own orders finds the exchange\'s rule (a touch), and it is used only from 200 own fills on', far > .5 and T['n'] >= 12 and T['ok'][0] == max(T['ok']) > max(T['ok'][1:]) and u0 == {} and u1 == {'core': 0.}, (far, T, u0, u1))
    F0 = TW.fill_model(dict(maker=.001, taker=.002), None); F1 = TW.fill_model(dict(maker=.001, taker=.002), dict(filled=199, agree_pct=60.)); F2 = TW.fill_model(dict(maker=.001, taker=.002), dict(filled=250, agree_pct=60.))
    TW.CONF = dict(params={'twin.dense_fills': 400}); F3 = TW.fill_model(dict(maker=.001, taker=.002), dict(filled=250, agree_pct=60.)); TW.CONF = None
    check('D3. the fill model: the measured fees; the audit of the fills sets the trade-through only where it is dense (200), and nothing else does: the function sees no price, no volatility and no state of the market', F0['through'] == F1['through'] == .0005 and not F1['dense'] and F2['through'] == .0015 and F2['dense'] and F3['through'] == .0005 and not F3['dense'] and F0['maker'] == .001 and list(inspect.signature(TW.fill_model).parameters) == ['fee_model', 'audit'] and list(inspect.signature(TW.own_through).parameters) == ['T'], (F0, F1, F2))


def d_isolated():
    """the twin reaches nothing outside its folder"""
    import twins as TW, livebot as LB
    D = Driver(); LB, sim, x, b = SE.real(33, sleeves=dict(bid=True, swing=True, lab=True), budget=200., lots=[(.0004, 50000., 50600.)], btc=.0004, vol=1.2); json.dump(dict(key='K', secret='S', account_id='1'), open(f'{b.home}/secrets/cex_keys.json', 'w')) if os.path.isdir(f'{b.home}/secrets') else None
    told = []; b.notify = lambda t: told.append(t)
    def tree(): return {os.path.join(r, f): (os.path.getsize(os.path.join(r, f)), open(os.path.join(r, f), 'rb').read()) for r, _, fs in os.walk(b.home) for f in fs if f'{os.sep}twins' not in r}
    n0 = 0; diff = []; calls = 0
    for i in range(120):
        if i % 20 == 0: pl = SE.plan(sim, (.5, 1., .25)[(i // 20) % 3], i // 20, lab=(.5, 0.)[(i // 20) % 2])
        D.hook(b); SC.step(b, sim, dt=60., plan=pl); t0 = tree(); c0 = x.calls; m0 = len(told); s0 = json.dumps(b.st, default=str); D.watch(b); t1 = tree(); diff += [k for k in set(t0) | set(t1) if t0.get(k) != t1.get(k)]; calls += x.calls - c0 + len(told) - m0 + (json.dumps(b.st, default=str) != s0)
    a = D.L.A['main']; m = a.m; a.save(); files = sorted(os.path.relpath(os.path.join(r, f), a.dir) for r, _, fs in os.walk(a.dir) for f in fs)
    try: m.api_factory('k', 's'); net = True
    except RuntimeError: net = False
    check('D4. 120 steps of the twin: no file outside state/twins, no call to the exchange, no message, and the real books are not touched; it has no keys, no exchange client, and keeps two files',
          not diff and not calls and m.keys() == {} and not net and files == ['mirror/state.json', 'record.json'] and not isinstance(m.venue, LB.RealVenue) and not m.set_mode('off')['ok'] and not m.save_keys(key='a')['ok'], (diff[:3], calls, files, net))
    e = [m._audit('x', {}), m._block('acct_off', 'x'), m._journal(kind='x'), m._life({}, 'sent'), m._approve_page('x', {})]; check('D5. its records go nowhere (the audit journal, the block ledger, the trade journal, the approvals)', e == [None] * 5 and not os.path.exists(f'{a.dir}/mirror/journal.csv'), e)
    # a twin that breaks never touches the account
    run_ok = b.set_harvest(budget=150.)['ok']
    f0 = TW.TwinBot.step; TW.TwinBot.step = lambda self: 1 / 0
    try: D.hook(b); SC.step(b, sim, dt=60., plan=pl); D.watch(b); ok1 = 'main' not in D.L.A and D.L.err
    finally: TW.TwinBot.step = f0
    for i in range(3): D.hook(b); SC.step(b, sim, dt=60., plan=pl); D.watch(b)
    check('D6. an error inside the twin: the real step had already ended; the layer notes it and starts that twin again from the real books, counted as a restart', ok1 and run_ok and D.L.A['main'].rec['day']['anchors'].get('restart') == 1 and abs(D.L.A['main'].m._hv()['real']['budget_in'] - 150.) < 1e-6, (ok1, run_ok, D.L.A['main'].rec['day']['anchors']))
    D.mode = 'off'; D.L.tick(); off = b.twin_feed; D2 = Driver('off'); LB, sim, x, b = SE.real(33, flat=True); D2.hook(b); SC.step(b, sim, plan=SE.plan(sim, .5, 0)); D2.watch(b); check('D7. off: the real executor hands over nothing and no folder is made', off is None and b.twin_feed is None and not os.path.exists(f'{b.home}/state/twins'), off)
    b.twin_feed = type('X', (), dict(begin=lambda s, b: 1 / 0, note=lambda s, *a: 1 / 0, __call__=lambda s, b, q: 1 / 0))(); settle(b, sim, SE.plan(sim, .5, 0)); check('D8. a feed that fails in each of its three calls does not stop an order: the core still reaches its target', b._held('core') * sim.mid() > 400., b._held('core') * sim.mid())


def d_anchor():
    import twins as TW
    keep = TW.own_through; _far(None)
    try:
        D = Driver(); LB, sim, x, b = SE.real(33, sleeves=dict(lab=True), budget=200., lots=[(.0004, 50000., 50600.)], btc=.0004, vol=.5); pl = SE.plan(sim, .5, 0, lab=.5)
        def go(n, dt=20., p=None):
            for _ in range(n): D.hook(b); SC.step(b, sim, dt=dt, plan=p or pl); D.watch(b)
        go(60); a = D.L.A['main']; d = a.rec['day']; d0 = sum(d['real'].values()) - sum(d['twin'].values()); b.set_harvest(budget=150.); go(1); d1 = sum(d['real'].values()) - sum(d['twin'].values())
        check('D9. a click on the harvest between two steps: only the harvest\'s (and the core\'s, whose money it changed) books are copied again, it is counted by name, and it moves no result', d['anchors'].get('harvest') == 1 and 'lab' not in d['anchors'] and abs(d1 - d0) < .5 and abs(a.m.hv_value(sim.mid()) - b.hv_value(sim.mid())) < .01, (d['anchors'], d0, d1))
        n0 = dict(d['anchors']); b.st['flows'] = (b.st.get('flows') or []) + [dict(usd=300., t=sim.t, id='f')]; x.usd += 300.; b._need_bal = True; b.st['flow_ref'] = None; r0 = sum(d['real'].values()) - sum(d['twin'].values()); go(5); r1 = sum(d['real'].values()) - sum(d['twin'].values()); eq = x.usd + x.btc * sim.mid()
        check('D10. a deposit is no result and no anchor: the twin gets the same dollars', abs(a.m._eq(sim.mid()) - eq) < 3. and abs(r1 - r0) < 2. and d['anchors'].get('start') == 1, (a.m._eq(sim.mid()), eq, r0, r1))
        s0 = d['secs']; sim.advance(3 * 3600.); go(3); d = a.rec['day']; check('D11. three hours without prices: the time is not counted, nothing in it is a result of either side, and the twin starts again from the real books', d['anchors'].get('gap') == 1 and d['secs'] - s0 < 200., (d['anchors'], d['secs'] - s0))
        # a restart of the engine: the twin goes on from its files; when an order was filled meanwhile it is copied again
        go(30); a.save(); h = {m: a.m._held(m) for m in TW.MODS}; D = Driver(); LB, sim, x, b = SE.real(33, sleeves=dict(lab=True), home=b.home, sim=sim, x=x, LB=LB); go(2); a = D.L.A['main']; d = a.rec['day']; n1 = d['anchors'].get('restart', 0)
        a.save(); D = Driver(); LB, sim, x, b = SE.real(33, sleeves=dict(lab=True), home=b.home, sim=sim, x=x, LB=LB); b.st['core']['btc'] += .0005; x.btc += .0005; go(2); d = D.L.A['main'].rec['day']
        check('D12. a restart: with nothing changed the twin goes on from its own files; when the books are not what it last saw it is copied again, counted', n1 == 0 and d['anchors'].get('restart') == 1 and all(abs(h[m] - a.m._held(m)) < 2e-4 for m in h), (n1, d['anchors']))
    finally: TW.own_through = keep


def d_counter():
    """a module in shadow goes on trading on paper"""
    import twins as TW
    D = Driver(); LB, sim, x, b = SE.real(41, sleeves=dict(lab=True), budget=200., lots=[(.0004, 50000., 50400.)], btc=.0004, vol=.9); k = [0]
    def go(n, dt=30.):
        for _ in range(n):
            k[0] += 1; D.hook(b); SC.step(b, sim, dt=dt, plan=SE.plan(sim, .5, 0, lab=(.5, 1., 0.)[(k[0] // 40) % 3])); D.watch(b)
    sim.t += 86400. - (sim.t % 86400.) + 3600.; go(40); b.module_shadow('lab', 'x'); b.module_shadow('harvest', 'x'); t0 = sim.t; go(1); a = D.L.A['main']; c = a.c; mode1 = c._hv()['mode'] if c else None; go(500); lab_paper = [o for o in c.venue.ords.values() if str(o['cid']).startswith('blla') and o['filled'] > 0 and o['t'] > t0]; hv = len(c._hv()['real'].get('closed') or [])
    check('D13. the laboratory\'s rule and the harvest moved to shadow: in real money they buy nothing, on paper (the counter twin) the rule goes on buying and selling and the harvest goes on as it was', not buys(x, 'lab', t0) and not buys(x, 'harvest', t0) and mode1 == 'real' and len({o['side'] for o in lab_paper}) == 2 and len(lab_paper) >= 4
          and c.module_state('lab') == 'real' and a.m.module_state('lab') == 'shadow' and a.m._held('lab') < 1e-9, (mode1, len(lab_paper), hv, a.rec['day'].get('paper'), a.m._held('lab')))
    P = a.rec['day'].get('paper') or {}; check('D14. its result is kept apart as a paper result, only for the modules in shadow', set(P) == {'lab', 'harvest'} and abs(P['lab']) > 0, P)
    cb = c._hv()['real'].get('budget_in'); b.hv_move_release(); go(3); check('D15. the release of the harvest\'s money in the real account does not take the paper harvest\'s money', abs(c._hv()['real'].get('budget_in') - cb) < 1e-9 and c._hv()['mode'] == 'real', (cb, c._hv()['real'].get('budget_in'), c._hv()['mode']))
    a.save(); files = os.path.exists(f'{a.dir}/counter/state.json'); h0 = c._held('lab'); D = Driver(); LB, sim, x, b = SE.real(41, sleeves=dict(lab=True), home=b.home, sim=sim, x=x, LB=LB); go(2); a = D.L.A['main']
    check('D16. it is kept over a restart', files and a.c is not None and a.c.module_state('lab') == 'real' and b.module_state('lab') == 'shadow', (files, a.c))
    b.module_real('lab'); go(2); one = a.c is not None; b._mod_set('harvest', sim.t, 'x'); b.st['modules'].pop('harvest'); go(2); check('D17. when no module is in shadow the counter twin ends', one and a.c is None, (one, a.c))


def d_verdict():
    import twins as TW
    def rec(n, f, ok=True, **k): return {time.strftime('%Y-%m-%d', time.gmtime(1.8e9 + 86400 * i)): dict(dict(ok=ok, diff=f(i), mods=dict(core=f(i)), on=['core'], errs=0), **k) for i in range(n)}
    V = lambda d, m=None: TW.verdict(d, m)['verdict']; s = lambda i: 1. if i % 2 else -1.
    lim = [V({}), V(rec(89, s)), V(rec(90, s)), V(rec(90, lambda i: 5.1 if i < 5 else -.3)), V(rec(90, lambda i: 5.1 if i < 4 else -.24)), V(rec(90, lambda i: 1.6)), V(rec(90, lambda i: 1.7)), V(rec(200, s, ok=False))]
    check('D18. P0-C1 as registered: 90 counted days; within 5 basis points of equity on 95% of them; at most 0.5 points a month of cumulative difference. Fewer days: not decided; no day: not measured; a day with a gap is not counted',
          lim == ['not_run', 'inconclusive', 'pass', 'fail', 'pass', 'pass', 'fail', 'not_run'], lim)
    late = rec(180, lambda i: s(i) if i < 90 else 6.); r = TW.verdict(late); q = TW.verdict(rec(100, lambda i: 2. * s(i)))
    check('D19. a twin that was faithful and is not any more fails too; the spread of the daily difference is measured (2 basis points a day here)', r['verdict'] == 'fail' and r['first']['share'] == 1. and abs(q['sd_bp'] - 2.01) < .02 and V(late, 'core') == 'fail' and V(late, 'swing') == 'not_run', (r, q['sd_bp']))
    c0 = TW.p0c2(); c1 = TW.p0c2(3.2); check('D20. the P0-C2 card is a place holder that says so: not computed, the planning value of 5 basis points a day, then the measured one beside it', not c0['computed'] and c0['sd_bp'] == 5. and c0['sd_src'] == 'planning' and 'עוד לא חושב' in c0['he'] and '5 נקודות' in c0['he'] and c1['sd_bp'] == 3.2 and c1['sd_src'] == 'measured' and not c1['computed'] and c0['kill_e'] == 20 and c0['null_days'] == 730, c0)
    # what may be published: unitless, no account, no amount, no folder
    LB, sim, x, b = SE.real(33, flat=True); b2 = type('B', (), dict(twin_feed=None, name='zz-private', st={}))(); L = TW.Layer(b.home, {'main': b, 'zz-private': b2}, lambda: 'shadow'); L._days = lambda n: rec(95, s); os.makedirs(L.root, exist_ok=True); L.publish(); t = open(f'{L.root}/p0c1_public.json', encoding='utf-8').read(); e = json.loads(t)
    check('D21. what is published (O15): pass or fail and unitless numbers for each account by its place only: no name, dollars, balance, id or folder', [r['verdict'] for r in e['series']] == ['pass', 'pass'] and set(e['series'][0]) == {'series', 'verdict', 'n', 'need_days', 'share', 'sd_bp', 'te_pts', 'days_anchored', 'uncounted'} and not re.search(r'zz-private|main|usd|USD|\$|btc|/home|/tmp|state', t.replace('test_v011_s2e', '')), t[:600])


def d_export():
    """the export of the state for a review: the twin's folder holds a copy of the account's books, so it is scrubbed as the account's own folder is"""
    import privacy as PV
    D = Driver(); LB, sim, x, b = SE.real(33, sleeves=dict(lab=True), budget=187.31, lots=[(.00041237, 50000., 50600.)], btc=.00041237, vol=.8, usd=1234.56); pl = SE.plan(sim, .5, 0, lab=.5)
    for _ in range(200): D.hook(b); SC.step(b, sim, dt=20., plan=pl); D.watch(b)
    a = D.L.A['main']; a.save(); D.L.publish(); P = PV.Privacy(b.home) if hasattr(PV, 'Privacy') else [v for k, v in vars(PV).items() if isinstance(v, type) and hasattr(v, 'file')][0](b.home); bad = []; seen = 0
    amt = {round(v, 8) for v in [a.rec['day']['eq'], x.usd, x.btc, b._hv()['real']['cash'], b._hv()['real']['budget_in']] + [b._held(m) for m in LB.MODULES] + [a.m._held(m) for m in LB.MODULES] + [l['q'] for l in b._hv()['real']['lots']] if v}
    def nums(v, out):
        if isinstance(v, dict): [nums(q, out) for q in v.values()]
        elif isinstance(v, list): [nums(q, out) for q in v]
        elif isinstance(v, (int, float)) and not isinstance(v, bool): out.add(round(float(v), 8))
        return out
    import tools as TL, zipfile, io
    Z = zipfile.ZipFile(io.BytesIO(TL.export_for_claude(b.home, 'x', P, {})[0])); names = [n for n in Z.namelist() if '/twins/' in n]; raw = open(f'{b.home}/state/twins/main/record.json', encoding='utf-8').read(); seen = nums(json.loads(raw), set()) & amt
    bad = nums(json.loads(Z.read('files/state/twins/main/record.json')), set()) & amt; pub = json.load(open(f'{b.home}/state/twins/p0c1_public.json', encoding='utf-8')); c = json.loads(Z.read('files/state/twins/p0c1_public.json'))
    check('D22. the export of the state for a review: the twin\'s copy of the account\'s books stays on the computer, its record goes with the amounts masked, the unitless file goes whole', len(seen) >= 3 and not bad and c == pub and sorted(names) == ['files/state/twins/main/record.json', 'files/state/twins/p0c1_public.json'], (len(seen), bad, names, {k: (v, c.get(k)) for k, v in pub.items() if c.get(k) != v}))


# ================================================================ E. the proposals
def e_auto():
    """the two places that moved real money without a question: the pause and the raise of the harvest"""
    out = {}
    for m in ('off', 'shadow', 'on'):
        LB, sim, x, b, pl = _hv('warn', [], enforce=dict(demote_by_owner=m, raise_by_owner=m), target=.5); t = []; b.notify = lambda s: t.append(s); r = b.auto_pause('loop', 'המבחן לא מחזיק'); r2 = b.auto_pause('loop', 'שוב'); md = b._hv()['mode']; P = copy.deepcopy(b.st.get('demote_props') or {})
        b._hv()['mode'] = 'real'; q = b.auto_raise('loop', 'צעד 2', step=2, budget=250.); out[m] = dict(ok=r['ok'], mode=md, prop=(P.get('harvest') or {}).get('state'), pushes=len(t), up=q['ok'], upc=q.get('code'), budget=round(b._hv()['real']['budget_in']), P=b.st.get('demote_props'), codes={k: codes(b)[k] for k in ('demote_wait', 'demote_auto', 'raise_wait', 'raise_auto')}); out[m]['b'] = b
    f, s, o = out['off'], out['shadow'], out['on']
    check('E1. the loop\'s and the authority\'s own pause of the harvest (O24(a)): off = done, as before; shadow = done and recorded; on = not done: one proposal waits, said once', f['ok'] and f['mode'] == 'paused' and f['prop'] is None and s['ok'] and s['mode'] == 'paused' and s['prop'] == 'done' and s['codes']['demote_auto'] == 1
          and not o['ok'] and o['mode'] == 'real' and o['prop'] == 'waiting' and o['pushes'] == 2 and o['codes']['demote_wait'] == 1, {k: {a: c for a, c in v.items() if a not in ('b', 'P')} for k, v in out.items()})
    check('E2. the ladder\'s own raise the same way: on = nothing changes in real money until the owner answers', f['up'] and f['budget'] == 250 and s['up'] and s['budget'] == 250 and s['codes']['raise_auto'] == 1 and not o['up'] and o['upc'] == 'raise_wait' and o['budget'] == 200 and o['P']['harvest_up']['kw'] == dict(budget=250.), (o['P'], s['budget']))
    b = o['b']; n0 = b.auto_pause('loop', 'x'); r = b.demote_answer(False); n1 = b.auto_pause('loop', 'x'); st1 = b.st['demote_props']['harvest']['state']; b.st['demote_props']['harvest']['answered'] -= 29 * 86400; b.auto_pause('loop', 'x'); st2 = b.st['demote_props']['harvest']['state']; r2 = b.demote_answer(True)
    check('E3. a refused pause is not asked again for 28 days; an accepted one moves the harvest to shadow, its money set aside', r['ok'] and not n1['ok'] and st1 == 'rejected' and st2 == 'waiting' and r2['ok'] and b.module_state('harvest') == 'shadow' and b.hv_value(b.last_quote['mid']) > 190., (st1, st2, r2))
    a, l = src('authority.py'), src('loop.py'); left = [ln.strip()[:90] for ln in (a + l).split('\n') if re.search(r"b\.set_harvest\((?!budget=max)", ln) and 'auto_pause' not in ln and 'hasattr' not in ln]
    check('E4. the loop and the authority have no other way to move the harvest', a.count("b.auto_pause('authority'") == 1 and l.count("b.auto_pause('loop'") == 2 and l.count('self._raise(b,') == 3 and not left, left)
    import authority as AU
    check('E5. authority._hv_cut takes nothing of a harvest whose money is set aside', AU._hv_cut(b) == 0., AU._hv_cut(b))


def e_routes():
    """the loop and the authority themselves, on the real executor, in the three modes"""
    import loop as LP, authority as AU
    from livebot import LiveBot
    out = {}
    for m in ('off', 'shadow', 'on'):
        LB, sim, x, b, pl = _hv('warn', [], enforce=dict(demote_by_owner=m, raise_by_owner=m), target=.5); t = []; L = LP.Loop(b.home, clock=lambda: sim.t); L._route_ok = lambda r: True
        L.st['envelope'].update(on=True, total_usd=1000., per_family_usd=1000., allowed=['harvest']); L.st['autonomy'] = dict(level=2, steps={}); b._hv()['confirmed'] = True
        L.st['autonomy']['steps']['main'] = dict(step=1, since='2026-01-01', budget=200., off=0); acts = []; v = dict(verdict='מועמד לקידום', why='טוב', label='קציר'); go = lambda w, day: L._ladder('hv_shadow', w, 'main', b, b._hv(), {'main': b}, 0., False, {}, day, acts)
        LP_steps = LP.LADDER['steps']; L._budget = lambda bots, alloc=0.: 60.; go(v, '2026-06-01'); up = (round(b._hv()['real']['budget_in'], 2), L.st['autonomy']['steps']['main']['step'], acts[-1]['action'], acts[-1]['done'])
        for k in range(LP.LADDER['off_weeks']): go(dict(v, verdict='נייר', why='חלש'), f'2026-06-{8 + 7 * k:02d}')
        down = (b._hv()['mode'], acts[-1]['action'], acts[-1]['done'], 'main' in L.st['autonomy']['steps'])
        # the authority: three days of a test that does not hold, and three more passes on the last day
        b._hv()['mode'] = 'real'; L.st['verdicts'] = dict(hv_shadow=dict(t=-1., why='t=-1.0')); A = AU.Authority(L, notify=t.append, clock=lambda: sim.t); A.A.update(on=True); keep = AU.t_of; AU.t_of = lambda w: -1. if w else None; c0 = b._held('core'); n0 = len(b.st.get('events') or [])
        try:
            for d in ('2026-07-01', '2026-07-02', '2026-07-03', '2026-07-03', '2026-07-03', '2026-07-03'): A.daily({'main': b}, d, route_ok=lambda r: 'לא עבר'); A.A['last_day'] = d
        finally: AU.t_of = keep
        acts2 = [a['action'] for a in A.A['actions']]; run(b, sim, 60, 60., pl); out[m] = dict(up=up, down=down, mode=b._hv()['mode'], acts=acts2, told=sum('ladder' not in a and 'סולם' not in a for a in t), core=round((b._held('core') - c0) * sim.mid(), 1), hv=round(b.hv_value(sim.mid()), 1))
    f, s, o = out['off'], out['shadow'], out['on']
    check('E12. the ladder and the authority on the real executor: off and shadow do as before this batch (a step up, a pause, the freed money to the core)', f == s and f['up'][0] > 200. and f['up'][1] == 2 and f['down'][:3] == ('paused', 'ladder_paused', True) and f['mode'] == 'paused' and 'demote' in f['acts'] and f['core'] > 50. and f['hv'] < 12., (f, s))
    check('E13. on: no step, no pause and not a dollar to the core; each of them is said as a proposal that waits, once for the day and not as a failure', o['up'] == (200., 1, 'ladder_hold', False) and o['down'][:2] == ('real', 'ladder_hold') and o['mode'] == 'real' and o['acts'].count('demote_wait') == 1 and 'demote' not in o['acts'] and o['told'] == 0 and o['hv'] > 190. and o['core'] < 5., o)


def e_list():
    import proposals as PR
    he = dict(harvest='קציר טווח', lab='כלל מהמעבדה', swing='תנודה קצרה')
    A = lambda v, alarm=dict(day='d', e=22.): dict(label='ראשי', sleeve_he=he, modules=dict(core='real', harvest='real', lab='shadow'), say=dict(harvest='אומר'), harm=[dict(id='h1', stream='harvest', state='waiting', act='stop', he='קציר טווח', text='מזיק'), dict(id='h2', stream='lab', state='dismissed', act='stop')],
                                                    demote=dict(harvest=dict(id='d1', by='authority', why='לא מחזיק', state='waiting'), harvest_up=dict(id='u1', why='צעד', state='waiting', kw=dict(mode='real', budget=50.))), twin=dict(c1=dict(verdict=v)), paper=dict(lab=dict(n=40, mean=1.2, sum=48., alarm=alarm)))
    F = lambda v, **k: dict(accts=dict(main=A(v, **k)), trials=dict(loop=37, twins=2), loop=[dict(id='hv_main_x', account='main', budget=60., why='מועמד', day='2027-01-02')], auth=[dict(kind='champion:v7q', he='אלוף', text='טוב יותר', since='s')],
                           g1=dict(proposals=[dict(id='g-1', variant='soft', what='שער רך', evidence='t=2.1', how='איך', numbers=dict(trials=9), state='waiting')]), candidates=[dict(family='v7v', he='שמרני', why='עבר')], move=dict(mode='shadow', by=dict(hv_tp=dict(n=5, stricter=3, looser=2))))
    R = PR.build(F('pass')); I = {r['id']: r for r in R}
    check('E6. one list: the harm monitor, a pause and a raise that wait, the loop, the authority, the paper result of a module in shadow, the harvest gate, a candidate with no way to real money, the move policy; each with its evidence and its trial count',
          set(I) == {'harm:main:harvest', 'pause:main', 'raise:main', 'loop:hv_main_x', 'auth:champion:v7q', 'twin:main:lab', 'g1:g-1', 'cand:v7v', 'move'} and all(r['why'] and r['trials_he'] and r['trials'] is not None for r in R), [(r['id'], r['trials']) for r in R])
    check('E7. every promotion waits the 24 hours, a demotion is at once and comes first; a row with no way to act has no approve button', all(r['gov'] for r in R if r['kind'] == 'promote') and not any(r['gov'] for r in R if r['kind'] == 'demote') and [r['kind'] for r in R][:2] == ['demote', 'demote'] and all(I[k]['yes'] is None for k in ('g1:g-1', 'cand:v7v', 'move')) and all(I[k]['yes'] for k in ('harm:main:harvest', 'raise:main', 'twin:main:lab')), [(r['id'], r['kind'], r['gov'], r['yes']) for r in R])
    check('E8. a G1 proposal says it is not vault-grade, with the measured false pass (0.148), and its trial count (O13); no row claims the vault', '0.148' in I['g1:g-1']['value'] and 'אינו ראיה ברמת הכספת' in I['g1:g-1']['value'] and I['g1:g-1']['trials'] == 9 and not any(r['vault'] for r in R), I['g1:g-1'])
    f = {v: {r['id']: r for r in PR.build(F(v))}['twin:main:lab'] for v in ('fail', 'inconclusive', 'not_run')}; q = {r['id']: r for r in PR.build(F('pass', alarm=None))}['twin:main:lab']
    check('E9. the paper result of a module in shadow is a proposal only when the twin passed P0-C1 and the evidence reached the bar; a twin that failed is called unfaithful and supports none', f['fail']['kind'] == 'info' and 'לא נאמן' in f['fail']['value'] and all(x['yes'] is None for x in f.values()) and q['yes'] is None and I['twin:main:lab']['yes'], {k: (v['kind'], v['value'], v['yes']) for k, v in f.items()})
    d = os.path.join(SC.tempfile.mkdtemp(), 'state'); p = f'{d}/proposals.json'; PR.dismiss(p, 'g1:g-1', I['g1:g-1']['sig'], 1.); F2 = F('pass'); a = {r['id'] for r in PR.build(F2, PR.load(p))}; F2['g1']['proposals'][0]['id'] = 'g-1'; PR.dismiss(p, 'twin:main:lab', 'd', 2.); F2['accts']['main']['paper']['lab']['alarm'] = dict(day='later', e=30.); c = {r['id'] for r in PR.build(F2, PR.load(p))}
    check('E10. a refused row leaves the list, and comes back when its evidence changed', 'g1:g-1' not in a and len(a) == len(R) - 1 and 'twin:main:lab' in c, (a, c)); shutil.rmtree(os.path.dirname(d), ignore_errors=True)
    rnd = random.Random(4); fp = sum(bool(PR.benefit([(i, rnd.gauss(0., 5.)) for i in range(365)])['alarm']) for _ in range(300)); tp = sum(bool(PR.benefit([(i, rnd.gauss(1.5, 5.)) for i in range(365)])['alarm']) for _ in range(100))
    check(f'E11. the evidence count of a module in shadow, looked at on each of 365 days: with no edge it reaches the bar in {fp} of 300 (at most 5%), with a real edge of 0.3 of a day\'s spread in {tp} of 100', fp <= 15 and tp >= 80, (fp, tp))


def _acts_in_code():
    """every place where the loop, the authority or the lessons call something that changes real money, or set what the real core and harvest are led by: {(file, function, what)}; and what is not known here"""
    import ast
    SET = {'set_harvest', 'auto_pause', 'auto_raise', 'hv_release_cash', 'hv_owner_real', 'hv_move_release', 'module_shadow', 'module_real', 'set_core_mode', 'start_experiment', 'set_experiment', 'stop_experiment', 'set_envelope', 'set_autonomy', 'set_mode', 'set_authority', 'promote',
           '_raise', 'check_authority', 'stop_sleeve', 'resume_sleeve', 'harm_answer', 'demote_answer', 'raise_answer', 'hv_restore', 'set_risk'}
    READ = {'safe', '_hv_keep', 'hv_reserved', 'reindex'}          # what the two files ask of an account and that changes nothing
    LED = {'A': {'cons', 'gates', 'hv_variant', 'champion', 'experiment', 'ai_by_authority', 'frozen'}, 'C': {'step', 'approved', 'end'}, 'E': {'total_usd'}, 'F': {'ramp'}}
    REC = {'A': {'actions', 'on', 'at', 'peak', 'prev', 'last_day', 'strikes', 'equity_at_on', 'on_reduce_only', 'proposals', 'dd_pct', 'day_pct', 'demoted', 'rejected', 'hv_off', 'limits', 'reduce_only'}, 'C': {'since', 'off', 'v7', 'base', 'applied_day', 'applied'}, 'E': {'per_family_usd', 'max_day_loss_usd'}, 'F': {'archived', 'since'}}
    out = set(); new = set()
    def key(f, fn, name, k):
        if name not in LED or f == 'lessons.py' or (f == 'loop.py' and name in ('A', 'C')): return
        if k in LED[name]: out.add((f, fn, f'{name}:{k}'))
        elif k not in REC[name]: new.add((f, fn, f'{name}:{k}'))
    def walk(f, n, fn):
        for c in ast.iter_child_nodes(n):
            g = fn if fn else c.name if isinstance(c, ast.FunctionDef) else None
            if isinstance(c, ast.Call):
                F = c.func; a0 = c.args[0].value if c.args and isinstance(c.args[0], ast.Constant) else None
                if isinstance(F, ast.Attribute):
                    own = ast.unparse(F.value)
                    if F.attr in SET: out.add((f, fn, F.attr))
                    elif own in ('b', 'bot') and f != 'engine.py' and F.attr not in READ: new.add((f, fn, 'b.' + F.attr))
                    if F.attr == 'update' and f != 'engine.py':
                        for k in c.keywords:
                            if k.arg and isinstance(F.value, ast.Name): key(f, fn, own, k.arg)
                            if f == 'lessons.py' and k.arg == 'status' and "'active'" in ast.unparse(k.value): out.add((f, fn, 'active'))
                    if F.attr == 'pop' and own in ('A', 'C') and f != 'engine.py' and a0: key(f, fn, own, a0)
                if isinstance(F, ast.Subscript) and isinstance(F.slice, ast.Constant) and 'routes' in ast.unparse(F.value): out.add((f, fn, 'route:' + str(F.slice.value)))
                if isinstance(F, ast.Name) and F.id == 'route' and a0: out.add((f, fn, 'route:' + a0))
            if isinstance(c, (ast.Assign, ast.AugAssign)) and f != 'engine.py':
                for T in (c.targets if isinstance(c, ast.Assign) else [c.target]):
                    for z in ast.walk(T):
                        if not (isinstance(z, ast.Subscript) and isinstance(z.slice, ast.Constant) and isinstance(z.ctx, ast.Store)): continue
                        if isinstance(z.value, ast.Name): key(f, fn, z.value.id, z.slice.value)
                        if z.slice.value == 'level' and 'autonomy' in ast.unparse(z.value): out.add((f, fn, 'autonomy:0'))
                        if f == 'lessons.py' and z.slice.value == 'status' and 'active' in ast.unparse(c.value): out.add((f, fn, 'active'))
            walk(f, c, g)
    for f in ('authority.py', 'loop.py', 'lessons.py', 'engine.py'):
        t = ast.parse(src(f))
        for n in t.body: walk(f, n if isinstance(n, ast.ClassDef) else ast.Module(body=[n], type_ignores=[]), None)
    # the setters' own bodies, and in the engine what runs only from the owner's click or from a request of his that came due
    MINE = {'do_POST', 'sleeve_set', 'module_set', 'proposal_answer', '_gov_module_apply', '_gov_harvest_apply', '_gov_ai_apply', 'gov_tick', 'rules_apply', 'authority_approve', 'auth_routes'}
    return {x for x in out if not (x[0] == 'engine.py' and x[1] in MINE)}, new


def e_table():
    """S2E fix round (O24(a)): one table of every act on real money that the loop and the authority do by themselves, with its direction; and the code has no other"""
    import proposals as PR, authority as AU, gapaudit as GA
    import s2e_writers as WR
    code, new = _acts_in_code(); tab = {tuple(p) for a in PR.AUTO.values() for p in a['at']}; wr, wt = WR.scan(APP), WR.table(); more = {k: sorted(wr.get(k, set()) - wt.get(k, set())) for k in wr if wr[k] - wt.get(k, set())}; less = {k: sorted(wt[k] - wr.get(k, set())) for k in wt if wt[k] - wr.get(k, set())}
    check('E14. the table of the automatic acts (proposals.AUTO) and the code say the same: no call that moves real money, and nothing that the real core or harvest is led by, is set in authority.py, loop.py, lessons.py or a part of the engine that is not the owner\'s click, and is not in the table; and nothing in the table is gone from the code. And in the whole of app/ every call that changes real money, and every write of the state it reads (the harvest, the core\'s mode, the experiment, the swing\'s approval, the laboratory\'s rules, the modules, the enforcement of the allocator, the champion and its step, the AI\'s authority; an order, a halt and its end, the core\'s target, the harvest\'s release, held money and stops, a stopped sleeve, a demoted route, the enforce switches in memory; such a function under another name), stands in a function of the list in tests/s2e_writers.py. It covers functions, not lines. It does not see: a key or a function name built at run time, a part of the state handed to another function or kept there under another name, one more line inside a function that is allowed, and a value from the settings file',
          len(code) > 40 and code == tab and not new and not more and not less and len(wr) > 40, dict(not_in_the_table=sorted(code - tab), not_in_the_code=sorted(tab - code), not_known=sorted(new), not_allowed=more, gone=less))
    D = {k: a['d'] for k, a in PR.AUTO.items()}; lower = {'demote', 'paused', 'ladder_paused', 'gates_on', 'lessons_a'}; up = {'ladder_up', 'promoted', 'release_cash', 'ai_on', 'follow_on', 'follow_step', 'experiment', 'cons_off', 'gates_off', 'hv_variant_off'}
    kinds = set(re.findall(r"_act\('(\w+)'", src('authority.py'))) | set(re.findall(r"kind == '(\w+)'", src('authority.py'))) | {'hv_variant_off'}; nm = lambda k: dict(ai='ai_on', follow='follow_on', lesson='promote_lesson').get(k, k); kinds = set(map(nm, kinds)); P = set(map(nm, AU.PROPOSAL_HE))
    check('E15. each act has its direction as the owner decided: what lowers risk goes by demote_by_owner, what raises it or is mixed by raise_by_owner; every act that the authority records, and every proposal it can make, is in the table or is a record of nothing done',
          {k for k, d in D.items() if d == 'lower'} == lower and {k for k, d in D.items() if d == 'raise'} == up and {k for k, d in D.items() if d == 'split'} == {'promote_lesson', 'hv_variant', 'follow_off', 'ai_off', 'cons_on'} and set(D.values()) == {'lower', 'raise', 'split', 'lock', 'click'}
          and PR.AUTO_SWITCH == {'lower': 'demote_by_owner', 'raise': 'raise_by_owner'} and kinds <= set(D) | set(PR.AUTO_NOT) and P <= set(D), (sorted(kinds - set(D) - set(PR.AUTO_NOT)), sorted(P - set(D)), D))
    T = {(d, r): PR.auto_he(d, r) for d in ('off', 'shadow', 'on') for r in ('off', 'shadow', 'on')}; he = lambda d: [a['he'] for a in PR.AUTO.values() if a['d'] == d]
    S_ = dict(on='הן הצעות שמחכות לך ברשימה', shadow='עדיין קורות לבד, וכל אחת נרשמת', off='עדיין קורות לבד (')
    check('E16. what the page says of these acts is made from the table and from the two switches as they are: the shipped ones (the raises wait for the owner, the reductions still happen by themselves), and every other pair', all(all(x in t for x in he('lower') + he('raise') + he('split')) and f'raise_by_owner: {r}' in t and f'demote_by_owner: {d}' in t for (d, r), t in T.items())
          and all(('עוד 24 שעות' in t) == (r == 'on') and ('הסיכון נשאר עד שתענה' in t) == (d != 'on') for (d, r), t in T.items()) and len(set(T.values())) == 9
          and all(f'העלאות סיכון של הלולאה והסמכות {S_[r]}' in t and f'הורדות סיכון שלהן {S_[d]}' in t for (d, r), t in T.items()), T['shadow', 'on'])


def _auth(m_up='on', m_low='shadow', xa=False, enforce=None, target=.5, hv=False, cfg=None):
    """the authority itself on the real executor of one account, with every act's route; what it wrote in the gap ledger"""
    import authority as AU, threading
    LB, sim, x, b, pl = _hv('warn', [], enforce=dict(demote_by_owner=m_low, raise_by_owner=m_up, **(enforce or {})), target=target)
    class L:
        lock = threading.RLock()
        def __init__(s): s.st = dict(decisions=[], envelope=dict(on=True, per_family_usd=100., total_usd=1000.), autonomy=dict(level=1), verdicts={}); s.ch = None; s.cfg = {}
        def save(s): pass
        def champion(s): return s.ch
        def set_autonomy(s, *a, **k): return dict(ok=True)
    l = L(); N = []; T = []; A = AU.Authority(l, notify=T.append, clock=lambda: sim.t); A.lim['expand_auto'] = xa; A.A['on'] = True; A.mode_fn = lambda k: dict(raise_by_owner=m_up, demote_by_owner=m_low)[k]; A.note_fn = lambda c, t, k: N.append((c, k))
    R = []; ro = dict(core_mode=lambda m: (R.append(('core_mode', m)), b.set_core_mode(m))[1], gates=lambda on: (R.append(('gates', on)), dict(ok=True))[1], experiment=lambda fam, bud: (R.append(('experiment', fam)), dict(ok=True))[1], release=lambda n, u: (R.append(('release', u)), b.hv_move_release(u, via='authority'))[1])
    return A, l, b, sim, pl, R, ro, N, T


CAND = dict(verdict='מועמד לקידום', why='t=2.9', label='x')


def e_auth():
    """the acts of the authority, each in off, shadow and on: what lowers, what raises, what depends on the moment"""
    import datetime as dt
    day = lambda i: str(dt.date(2027, 2, 1) + dt.timedelta(days=i))
    def world(m_up, m_low, xa=True):
        A, l, b, sim, pl, R, ro, N, T = _auth(m_up, m_low, xa); acts = []; log = {}
        def go(i, passes=1):
            for _ in range(passes): acts.extend((i, a['action'], a.get('done')) for a in A.daily({'main': b}, day(i), routes=ro))
        l.st['verdicts'] = dict(v7v=dict(CAND), hv_h_dir4e=dict(CAND), alloc=dict(CAND), v7q=dict(CAND)); l.ch = ('v7q', 2.6); go(0, 3); log['day0'] = (b.st.get('core_mode', 'v7'), bool(A.A.get('gates')), A.A.get('hv_variant'), (A.A.get('champion') or {}).get('step'), sorted(A.A.get('proposals') or {}))
        return A, l, b, sim, pl, R, ro, N, T, acts, go, log
    O = {}
    for m in ('off', 'shadow', 'on'):
        A, l, b, sim, pl, R, ro, N, T, acts, go, log = world(m, m)
        if m == 'on': A.A['cons'] = dict(since=day(0), off=0); b.set_core_mode('conservative'); A.A['gates'] = dict(since=day(0), off=0); A.A['hv_variant'] = 'hv_h_dir4e'; A.A['champion'] = dict(f='v7q', t=2.6, step=1, since=day(0), off=0, approved=True); acts.clear(); T.clear(); R.clear()
        for i in range(1, 9): go(i, 2)
        log['week'] = ((A.A.get('champion') or {}).get('step'), sorted(A.A.get('proposals') or {})); C = A.A['champion']; A.champion_target(.75, lambda f: .1, now=sim.t); l.st['verdicts'] = {}; l.ch = None
        for i in range(9, 26): go(i, 2)
        log['end'] = (b.st.get('core_mode', 'v7'), bool(A.A.get('gates')), A.A.get('hv_variant'), bool(A.A.get('champion')), {k: p['dir'] for k, p in (A.A.get('proposals') or {}).items()}); O[m] = dict(log, acts=[a for a in acts if a[2]], codes=collections.Counter(c for c, _ in N), told=len(T), R=list(R))
    f, s, o = O['off'], O['shadow'], O['on']; same = {k: (f[k], s[k]) for k in ('day0', 'week', 'end', 'acts', 'R') if f[k] != s[k]}
    check('E17. the authority with both switches off or in shadow does what V0.10 did (with expand_auto: V8, the allocator\'s enforcement, the hourly gate, the champion and its step; and 14 days after they stopped being candidates, all of it undone); in shadow each act leaves its line in the gap ledger',
          not same and f['day0'][:4] == ('conservative', True, 'hv_h_dir4e', 1) and f['week'][0] == 2 and f['end'] == ('v7', False, None, False, {}) and not f['codes'] and s['codes']['raise_auto'] >= 5 and s['codes']['demote_auto'] == 3 and not (set(s['codes']) - {'raise_auto', 'demote_auto'}), (same, f, dict(s['codes'])))
    check('E18. on: the next step of the champion, and the undoing of all four 14 days later, are not done: each is one proposal with its direction (the end of a champion that holds less than V7 is a raise), told once and not on each pass; what the account runs is what it ran',
          o['week'] == (1, ['follow_step']) and o['end'] == ('conservative', True, 'hv_h_dir4e', True, dict(cons_off='raise', gates_off='raise', hv_variant_off='raise', follow_off='raise')) and not o['acts'] and o['told'] <= 5 and not [r for r in o['R'] if r[0] == 'core_mode' or r == ('gates', False)] and o['codes']['raise_wait'] >= 4 and not o['codes']['raise_auto'], (o, o['told']))
    check('E18b. on, also when the authority may raise by itself (engine_safety.authority_reduce_only off, expand_auto): on the first day the champion is not followed; it is a proposal that waits, with the other three', o['day0'][:4] == ('v7', False, None, None) and set(o['day0'][4]) == {'cons_on', 'follow', 'gates_on', 'hv_variant'}, o['day0'])
    A, l, b, sim, pl, R, ro, N, T, acts, go, log = world('on', 'on', False); ld = {k: p['dir'] for k, p in A.A['proposals'].items() if p.get('dir')}
    check('E19. on, the first day: V8, the allocator\'s enforcement and a first gate are proposals that lower risk; the champion is one that raises it; nothing was done, in three passes', log['day0'][:4] == ('v7', False, None, None) and ld == dict(cons_on='lower', gates_on='lower', hv_variant='lower') and 'follow' in A.A['proposals'] and not [r for r in R if r != ('gates', True)] and not [r for r in R if r == ('gates', True)] and len(T) == 4, (log, ld, R, len(T)))
    y = A.apply('cons_on', A.A['proposals']['cons_on'], routes=ro, day=day(0)); n = A.reject('gates_on', day(0)); no2 = A.reject('gates_on'); go(1, 2); again = 'gates_on' in A.A['proposals']; go(27); still = 'gates_on' in A.A['proposals']; go(28); back = 'gates_on' in A.A['proposals']
    check('E20. the owner\'s yes does the act by its own route; his no takes the row off the list, and the same act comes back only after 28 days', y['ok'] and b.st.get('core_mode') == 'conservative' and A.A['cons'] and 'cons_on' not in A.A['proposals'] and n['ok'] and not no2['ok'] and not again and not still and back, (y, n, no2, again, still, back))
    A.A['frozen'] = dict(why='x'); A.A['champion'] = dict(f='v7z', t=2., step=3, since=day(0), off=20, applied=.9, v7=.5, approved=True); A.A['cons']['off'] = 20; l.st['verdicts'].pop('v7v'); go(29); p = dict(A.A['proposals']); r2 = A.apply('cons_off', dict(dir='raise'), routes=ro, day=day(29)); r3 = A.apply('follow', dict(f='v7q'), routes=ro, day=day(29)); r1 = A.apply('follow_off', p.get('follow_off') or {}, routes=ro, day=day(29))
    check('E21. a frozen authority offers and carries out what lowers risk (the end of a champion that holds more than V7), and nothing that raises it', list(p) == ['follow_off'] and p['follow_off']['dir'] == 'lower' and r1['ok'] and not A.A['champion'] and not r2['ok'] and not r3['ok'] and b.st.get('core_mode') == 'conservative', (p, r1, r2, r3))
    # what the same act does now decides its direction; and the reason is asked again when the yes comes due
    A, l, b, sim, pl, R, ro, N, T = _auth('on', 'shadow'); D = {}
    for nm, ex, v in (('above', 1., .5), ('below', .0, .5), ('equal', .5, .5)): A.A['champion'] = dict(f='v7q', t=2., step=3, since=day(0), off=13); A.A['last_day'] = None; A.champion_target(v, lambda f: ex, now=sim.t); D[nm] = A._follow_dir(A.A['champion'])
    A.A['champion'] = dict(f='v7q', t=2., step=3, since=day(0), off=20); unk = A._follow_dir(A.A['champion']); A.A['hv_variant'] = 'hv_a'; l.st['verdicts'] = dict(hv_h_dir4e=dict(CAND)); A.daily({'main': b}, day(1), routes=ro); sw = (A.A['proposals'].get('hv_variant') or {}).get('dir')
    check('E22. the end of a champion\'s lead lowers risk only when it holds the core above V7 now; below it, equal or not known it is a raise; a first gate for the harvest lowers risk, another gate in place of one is a raise', D == dict(above='lower', below='raise', equal='raise') and unk == 'raise' and sw == 'raise', (D, unk, sw))
    A.A['champion'] = dict(f='v7q', t=2., step=1, since=day(0), off=0, approved=True); l.st['verdicts'] = dict(v7q=dict(CAND)); A.daily({'main': b}, day(9), routes=ro); p = dict(A.A['proposals']['follow_step']); l.st['verdicts'] = {}; r1 = A.apply('follow_step', p, routes=ro, day=day(10)); st1 = A.A['champion']['step']; l.st['verdicts'] = dict(v7q=dict(CAND)); r2 = A.apply('follow_step', p, routes=ro, day=day(10)); st2 = A.A['champion']['step']; r3 = A.apply('follow_step', p, routes=ro, day=day(30))
    check('E23. his yes is checked again when it comes due: a step whose reason is gone, or that was taken already, is not taken', not r1['ok'] and st1 == 1 and r2['ok'] and st2 == 2 and not r3['ok'] and A.A['champion']['step'] == 2, (r1, st1, r2, st2, r3))
    # the freeze, and a bar in which the champion's exposure is not known, with the champion holding the core under V7
    H = {}
    for m in ('off', 'shadow', 'on'):
        A, l, b, sim, pl, R, ro, N, T = _auth(m, 'shadow'); A.A['champion'] = dict(f='v7q', t=2., step=3, since=day(0), off=0, approved=True); c1 = A.champion_target(.5, lambda f: .3, now=sim.t)['target']; no = A.champion_target(.5, lambda f: None, now=sim.t); A.daily({'main': b}, day(1), ratio=1., routes=ro); A.daily({'main': b}, day(2), ratio=.7, routes=ro); fr = A.champion_target(.75, lambda f: .3, now=sim.t); lo = A.champion_target(.1, lambda f: .3, now=sim.t)
        H[m] = (c1, no and no['target'], bool(A.A.get('frozen')), fr and fr['target'], lo and lo['target'], 'raise_by_owner' in str([a['text'] for a in A.A['actions'] if a['action'] == 'frozen']))
    check('E24. the freeze of the authority (a fall of the account) ended the lead of a champion that holds the core under V7, and the core then bought up to V7 by itself: with raise_by_owner on it stays at the lower target until the owner answers, never above V7\'s own; off and shadow as before', H['off'] == H['shadow'] == (.3, None, True, None, None, False) and H['on'] == (.3, .3, True, .3, None, True), H)
    # the harvest's cash that the authority moved to the core
    Q = {}
    for m in ('off', 'shadow', 'on'):
        A, l, b, sim, pl, R, ro, N, T = _auth(m, 'shadow'); b.cfg['safety']['hv_release'] = False; l.st['verdicts'] = dict(hv_shadow=dict(t=-1., why='t=-1.0')); import authority as AU; keep = AU.t_of; AU.t_of = lambda w: -1. if w else None; c0 = b._held('core')
        try:
            for i in range(3): A.daily({'main': b}, day(i), route_ok=lambda r: 'לא עבר', routes=ro)
            run(b, sim, 90, 60., pl); A.daily({'main': b}, day(3), route_ok=lambda r: 'לא עבר', routes=ro); run(b, sim, 90, 60., pl)
        finally: AU.t_of = keep
        Q[m] = dict(mode=b._hv()['mode'], core=round((b._held('core') - c0) * sim.mid(), 1), hv=round(b.hv_value(sim.mid()), 1), p=dict(A.A.get('proposals') or {}).get('release_cash:main'), codes=collections.Counter(c for c, _ in N), n=len([a for a in A.A['actions'] if a['action'] == 'release_cash' or 'עוברים לליבה' in a['text']]))
        if m == 'on': r = A.apply('release_cash:main', dict(Q[m]['p'] or {}), routes=ro, day=day(4)); run(b, sim, 90, 60., pl); Q['yes'] = (r.get('ok'), round((b._held('core') - c0) * sim.mid(), 1), round(b.hv_value(sim.mid()), 1))
    check('E25. the pause of the harvest and the move of its cash to the core are two acts: with raise_by_owner on the authority still pauses it (demote_by_owner in shadow), and its cash waits as a proposal, with the sum; on the owner\'s yes it moves; off and shadow move it by themselves', Q['off']['core'] == Q['shadow']['core'] > 90. and Q['shadow']['codes']['raise_auto'] >= 1 and Q['on']['mode'] == 'paused' and Q['on']['core'] < 2. and Q['on']['hv'] > 190. and (Q['on']['p'] or {}).get('dir') == 'raise' and Q['on']['p']['usd'] > 190. and Q['on']['n'] == 0 and Q['yes'][0] and Q['yes'][1] > 90. and Q['yes'][2] < 2., Q)


def e_lessons():
    """S2E fix round: a tightening lesson that mode a puts in force: the owner's own choice of the mode, and the authority's"""
    import lessons as LS
    out = {}
    for by, md in (('user', 'on'), ('הסמכות שהפעלת', 'off'), ('הסמכות שהפעלת', 'shadow'), ('הסמכות שהפעלת', 'on')):
        h = SC.tempfile.mkdtemp(); X = LS.Loop(h); N = []; X.demote_fn = lambda: md; X.note_fn = lambda c, t, k: N.append(c); X.st.update(mode='a', mode_by=by, lessons=dict(L1=dict(id='L1', kind='tighten', status='shadow', passed=True, text='x', samples=[], shadow_since=1.), L2=dict(id='L2', kind='expand', status='shadow', passed=True, text='x', samples=[], shadow_since=1.)))
        X._apply_mode(); out[by == 'user', md] = (X.st['lessons']['L1']['status'], X.st['lessons']['L2']['status'], N); shutil.rmtree(h, ignore_errors=True)
    check('E26. a tightening lesson: mode a that the owner chose himself puts it in force as before; mode a that the authority set does it by demote_by_owner: off as before, shadow with a line, on not (it stays in shadow, and the authority proposes it when it is ready); an expanding one never', out == {(True, 'on'): ('active', 'shadow', []), (False, 'off'): ('active', 'shadow', []), (False, 'shadow'): ('active', 'shadow', ['demote_auto']), (False, 'on'): ('shadow', 'shadow', [])}, out)
    A, l, b, sim, pl, R, ro, N, T = _auth('on', 'on'); P = []
    class LL: st = dict(lessons=dict(L1=dict(id='L1', kind='tighten', status='ready', text='x'), L2=dict(id='L2', kind='expand', status='ready', text='y'), L3=dict(id='L3', kind='report', status='ready', text='z'))); promote = staticmethod(lambda lid, by=None: P.append((lid, by)) or dict(ok=True))
    A.daily({'main': b}, '2027-02-01', lessons=LL, routes=ro); p = {k: (v.get('dir'), v['he']) for k, v in A.A['proposals'].items()}; n0 = list(P); r = A.apply('lesson:L1', A.A['proposals']['lesson:L1'], lessons=LL, routes=ro, day='2027-02-01'); A2, l2, b2, *_ , N2, T2 = _auth('on', 'shadow'); A2.daily({'main': b2}, '2027-02-01', lessons=LL, routes=ro)
    check('E27. a lesson that is ready: a tightening one is a proposal that lowers risk when demote_by_owner is on and is taken by itself in shadow; an expanding one is always a proposal', n0 == [] and p['lesson:L1'] == ('lower', 'קידום לקח מהדק') and 'lesson:L2' in p and 'lesson:L3' not in p and r['ok'] and P[0][0] == 'L1' and P[1][0] == 'L1' and len(P) == 2 and 'lesson:L2' in A2.A['proposals'] and ('demote_auto', 'lesson:L1') in N2, (p, n0, r, P, N2))


# ================================================================ F. the engine: governance, the list's answers, the pages
_E = {}
def engine():
    """the engine in a throwaway folder (once for this file)"""
    if 'E' in _E: return _E['E']
    from eng993 import make_home, import_engine
    h = make_home(dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False))); E = import_engine(h); E.tg = lambda *a, **k: _E.setdefault('tg', []).append(a[0] if a else ''); _E['E'] = E; m_ = getattr(E.AUTH, '_mode', lambda d: None); _E['auth0'] = m_('raise'), m_('lower'); return E


def rig(lots=(), target=1., **kw):
    E = engine(); LB, sim, x, b = SE.real(7, budget=kw.pop('budget', 200.), lots=lots, btc=sum(q for q, _, _ in lots), flat=True, sleeves=dict(swing=True, lab=True), **kw); settle(b, sim, SE.plan(sim, target, 0)); settle(b, sim, SE.plan(sim, target, 1)); E.ACCTS.clear(); E.ACCTS['main'] = b; E.LVB = b
    with E.GOV_LK: G = E._gov_load(); G['pending'].clear(); E._gov_save(G)
    E.TWL.A.clear(); shutil.rmtree(E.TWL.root, ignore_errors=True); E.wjson(E.PROPP, {}); return E, b, sim, x


def due(E, k):
    with E.GOV_LK: G = E._gov_load(); G['pending'][k]['at'] = 0; E._gov_save(G)
    E.gov_tick()


def pend(E): return sorted(E._gov_load()['pending'])


def f_gov():
    E, b, sim, x = rig(); C = E.CNSN.CLICK
    r0 = E.module_set('shadow', dict(module='lab')); s0 = b.module_state('lab'); r1 = E.module_set('shadow', dict(module='lab', confirm=C)); s1 = b.module_state('lab')
    check('F1. to shadow: his click is asked for, and then it holds at once, with no wait', r0.get('need_confirm') and s0 == 'real' and r1['ok'] and s1 == 'shadow' and not pend(E), (r0, r1, s0, s1))
    r2 = E.module_set('real', dict(module='lab')); r3 = E.module_set('real', dict(module='lab', confirm=C)); s2 = b.module_state('lab'); w = pend(E); at = E._gov_load()['pending']['module:lab:main']['at'] - time.time(); r4 = E.module_set('real', dict(module='lab', confirm=C)); E.gov_tick(); s3 = b.module_state('lab')
    check('F2. back to real money: his approval, and then nothing changes for 24 hours; a second click does not restart the clock', r2.get('need_confirm') and r3.get('pending') and s2 == s3 == 'shadow' and w == ['module:lab:main'] and 86000 < at <= 86461 and r4.get('already'), (r2, r3, s2, s3, w, at))
    due(E, 'module:lab:main'); s4 = b.module_state('lab'); ap = (E.env_approvals('main').get('lab_rule') or {}).get('state'); check('F3. after 24 hours it is in real money again, and the request is its route\'s approval', s4 == 'real' and ap == 'ok' and not pend(E), (s4, ap, pend(E)))
    E.module_set('shadow', dict(module='core', confirm=C)); E.module_set('real', dict(module='core', confirm=C)); E.gov_cancel('module:core:main', 'x'); g = pend(E); E.module_set('real', dict(module='core', confirm=C)); w0 = pend(E); E.module_set('shadow', dict(module='core', confirm=C)); w1 = pend(E)
    check('F4. the request can be cancelled; and a click back to shadow is his last word: it ends the request that waits', g == [] and w0 == ['module:core:main'] and w1 == [] and b.module_state('core') == 'shadow', (g, w0, w1))
    E.module_set('real', dict(module='core', confirm=C)); b.st['halts'].append(dict(kind='manual', reason='מבחן', t=sim.t)); due(E, 'module:core:main'); s5 = b.module_state('core'); last = E.gov_of('module:core:main')['last']; b.st['halts'] = []
    check('F5. an account stopped meanwhile: the due request is checked again and not applied, and it says why', s5 == 'shadow' and 'עצור' in str(last.get('error')) and not pend(E), last)
    E.module_set('real', dict(module='core', confirm=C)); E.raises_end('עצירה כללית'); check('F6. a stop of everything ends it', pend(E) == [], pend(E))
    with E.GOV_LK: G = E._gov_load(); G['pending'].update({'loop:x': dict(he='x', at=time.time() + 9e4, args='broken'), 'loop:y': dict(he='y', at=time.time() + 9e4, args=dict(acct='other'))}); E._gov_save(G)
    E.raises_end('עצירה', 'main'); w = pend(E); E.gov_cancel('loop:y', 'x'); check('F6b. a stop of one account ends its own waiting promotions only, and one of the wrong shape is ended and breaks nothing', w == ['loop:y'], w)
    gd = E.gov_delay_on; E.gov_delay_on = lambda: False
    try: r = E.module_set('real', dict(module='core', confirm=C)); nc = E.module_set('real', dict(module='lab')); check('F7. with the 24 hours turned off in the settings: at once, still only with his click', r['ok'] and b.module_state('core') == 'real' and nc.get('need_confirm'), (r, nc))
    finally: E.gov_delay_on = gd
    bad = [E.module_set('shadow', dict(module='x', confirm=C)), E.module_set('shadow', dict(module='core', acct='zz', confirm=C)), E.module_set('nothing', {}), E.module_set('real', dict(module='core', confirm=C)), E.module_set('release', dict(confirm=C))]; check('F8. what makes no sense is refused', not any(r['ok'] for r in bad) and not pend(E), bad)


def f_harvest():
    E, b, sim, x = rig(lots=[(.001, 50000., 50500.)]); C = E.CNSN.CLICK; pl = SE.plan(sim, 1., 1); c0 = b._held('core')
    E.gov_request('harvest_real:main', 'x', dict(acct='main', mode='real', budget=100.)); r = E.module_set('shadow', dict(module='harvest', confirm=C)); w = pend(E); run(b, sim, 40, 120., pl); c1 = b._held('core')
    check('F9. the harvest to shadow from the page: a waiting request to raise it is cancelled, and its money does not reach the core', r['ok'] and w == [] and c1 <= c0 + 2e-5 and b.hv_value(sim.mid()) > 190., (r, w, c1 - c0))
    v = b.hv_value(sim.mid()); a = E.module_set('release', {}); q = E.module_set('release', dict(confirm=C)); run(b, sim, 5, 60., pl); c2 = b._held('core'); w = pend(E); usd = E._gov_load()['pending']['hv_release:main']['args']['usd']; due(E, 'hv_release:main'); run(b, sim, 60, 60., pl); c3 = b._held('core')
    check('F10. the release of its money to the core is a raise of risk: his approval, 24 hours, and then no more than the sum he saw', a.get('need_confirm') and q.get('pending') and w == ['hv_release:main'] and c2 <= c0 + 2e-5 and abs(usd - v) < 1. and (c3 - c2) * sim.mid() > 100. and b.hv_value(sim.mid()) < 60., (a, q, w, usd, v, (c3 - c2) * sim.mid(), b.hv_value(sim.mid())))
    E, b, sim, x = rig(); E.module_set('shadow', dict(module='harvest', confirm=C)); run(b, sim, 3, 20., SE.plan(sim, 1., 1)); r0 = E.module_set('real', dict(module='harvest', confirm=C, budget=1.)); r1 = E.module_set('real', dict(module='harvest', confirm=C, budget=200.)); w = pend(E); s0 = b.module_state('harvest'); due(E, 'harvest_real:main'); s1 = b.module_state('harvest')
    check('F11. and back: through the harvest\'s own request, with its budget and its checks, after 24 hours; with less than what is set aside it is refused (the rest would reach the core without its own approval)', not r0['ok'] and 'שחרר' in r0['error'] and r1.get('pending') and w == ['harvest_real:main'] and s0 == 'shadow' and s1 == 'real' and b._hv()['mode'] == 'real', (r0, r1, w, s0, s1, E.gov_of('harvest_real:main')['last']))
    b.auto_raise; E.module_set('shadow', dict(module='harvest', confirm=C)); E.module_set('release', dict(confirm=C)); b.module_shadow; E.raises_end('x', 'main'); check('F12. an emergency sale ends a waiting release too', pend(E) == [], pend(E))


def f_answers():
    E, b, sim, x = rig(target=.5); C = E.CNSN.CLICK; E.conf.setdefault('enforce', {}); _loop0(E); _ladder_ok(E); b.cfg.setdefault('enforce', {}).update(demote_by_owner='on', raise_by_owner='on'); b.auto_pause('authority', 'המבחן לא מחזיק'); b.auto_raise('loop', 'צעד 2 מתוך 4', step=2, budget=230.); md = b._hv()['mode']
    A = lambda: {r['id']: r for r in E.modules_api()['proposals']}; ids = set(A()); r0 = E.proposal_answer(dict(id='raise:main', accept=True)); r1 = E.proposal_answer(dict(id='raise:main', accept=True, confirm=C)); w = pend(E); bi = b._hv()['real']['budget_in']; due(E, 'raise:main'); bj = b._hv()['real']['budget_in']; stp = ((E.LOOP.st.get('autonomy') or {}).get('steps') or {}).get('main')
    check('F13. a raise that waits: his click asks for the 24 hours, and only then the budget changes; the ladder goes on from that step', md == 'real' and {'pause:main', 'raise:main'} <= ids and r0.get('need_confirm') and r1.get('pending') and w == ['raise:main'] and abs(bi - 200.) < 1e-6 and abs(bj - 230.) < 1e-6 and (stp or {}).get('step') == 2, (ids, r0, r1, w, bi, bj, stp, E.gov_of('raise:main')['last']))
    b.st['demote_props']['harvest_up'].update(state='waiting', id='u9', kw=dict(budget=260.)); E.proposal_answer(dict(id='raise:main', accept=True, confirm=C)); w0 = pend(E); r2 = E.proposal_answer(dict(id='pause:main', accept=True, confirm=C)); w1 = pend(E)
    check('F14. the pause that waits: his click moves the harvest to shadow at once, and ends the raise that waited', w0 == ['raise:main'] and r2['ok'] and b.module_state('harvest') == 'shadow' and w1 == [] and 'pause:main' not in A(), (w0, w1, r2))
    E.LOOP.st.setdefault('pending', {})['hv_main_t'] = dict(id='hv_main_t', family='hv_shadow', route='harvest', account='main', budget=50., why='מועמד', day=time.strftime('%Y-%m-%d'), state='waiting', t='t'); called = []; ac = E.LOOP.accept; E.LOOP.accept = lambda pid, c, bots, owner=False, still=None: called.append((pid, c, owner)) or dict(ok=True)
    try:
        r3 = E.proposal_answer(dict(id='loop:hv_main_t', accept=True, confirm=C)); c0 = list(called); w = pend(E); due(E, 'loop:hv_main_t'); c1 = list(called)
    finally: E.LOOP.accept = ac
    r4 = E.proposal_answer(dict(id='loop:hv_main_t', accept=False, confirm=C)); check('F15. a promotion of the loop from the list: 24 hours, and then the loop\'s own acceptance with all its checks; a refusal is the loop\'s refusal', r3.get('pending') and c0 == [] and w == ['loop:hv_main_t'] and c1 == [('hv_main_t', C, True)] and r4['ok'] and E.LOOP.st['pending']['hv_main_t']['state'] == 'rejected', (r3, c0, w, c1, r4))
    gone = E.proposal_answer(dict(id='nothing', accept=True, confirm=C)); G = E.LOOP.st.setdefault('hv_gate', {}); G['proposals'] = [dict(id='g-7', variant='soft', what='שער רך', evidence='t=2.2', how='איך', numbers=dict(trials=4), state='waiting')]; k = 'g1:g-7'; h0 = k in A(); y = E.proposal_answer(dict(id=k, accept=True, confirm=C)); n = E.proposal_answer(dict(id=k, accept=False, confirm=C)); G['proposals'] = [] if k in A() else G['proposals']
    check('F16. an answer to what is no longer open, and an approval of a row that has none, do nothing; "seen" takes a G1 row off the list', not gone['ok'] and h0 and not y['ok'] and n['ok'] and k not in A() and G['proposals'], (gone, h0, y, n)); G['proposals'] = []
    # the switch whose on leaves risk in: always the 24 hours
    sg = E.conf['enforce'].get('switch_gov'); E.conf['enforce'].update(switch_gov='shadow', demote_by_owner='shadow'); r5 = E.safety_switch_set(dict(scope='enforce', key='demote_by_owner', value='on')); r6 = E.safety_switch_set(dict(scope='enforce', key='demote_by_owner', value='on', reason='ההחלטה שלי')); v0 = E.EN('demote_by_owner'); w = pend(E); r7 = E.safety_switch_set(dict(scope='enforce', key='demote_by_owner', value='off', reason='פחות')); v1 = E.EN('demote_by_owner'); r8 = E.safety_switch_set(dict(scope='enforce', key='hv_move_cash', value='on', reason='שומר בצד')); E.conf['enforce']['switch_gov'] = sg or 'shadow'
    check('F17. enforce.demote_by_owner to on leaves real money at risk that would have been taken down: it needs a reason and waits the 24 hours whatever switch_gov says; taking it down, and turning hv_move_cash on, are at once', not r5['ok'] and r6.get('pending') and v0 == 'shadow' and w == ['safety:enforce:main:demote_by_owner'] and r7['ok'] and v1 == 'off' and r8['ok'] and E.EN('hv_move_cash') == 'on', (r5, r6, v0, w, r7, r8)); E.conf['enforce'].update(demote_by_owner='shadow', hv_move_cash='shadow'); E.gov_cancel(w[0] if w else 'x', 'x')


def f_view():
    E, b, sim, x = rig(lots=[(.001, 50000., 50500.)]); C = E.CNSN.CLICK; E.TWL.attach(); run(b, sim, 20, 20., SE.plan(sim, 1., 1)); n = E.TWL.tick(); E.module_set('shadow', dict(module='harvest', confirm=C)); run(b, sim, 5, 20., SE.plan(sim, 1., 1)); E.TWL.tick(); V = E.modules_api('main'); R = {r['module']: r for r in V['modules']['rows']}; json.dumps(V, default=str)
    check('F18. GET /api/modules: every module with where it is, what a move does in numbers, the harvest\'s money that is set aside, the twin, both cards and what waits', V['ok'] and n >= 19 and set(R) == set(E.LV.MODULES) and R['harvest']['state'] == 'shadow' and R['core']['can_shadow'] and 'BTC' in R['core']['say'] and V['modules']['hold']['value'] > 190. and V['twin']['on'] and V['twin']['c1']['verdict'] == 'not_run' and V['twin']['c2']['sd_bp'] == 5. and 'demote_by_owner: shadow' in V['note'], (n, R.get('harvest'), V['modules']['hold']))
    en = dict(b.cfg.get('enforce') or {}); T = {}
    for d_, r_ in (('shadow', 'on'), ('shadow', 'shadow'), ('on', 'shadow'), ('on', 'on'), ('off', 'off')): b.cfg['enforce'] = dict(en, demote_by_owner=d_, raise_by_owner=r_); T[d_, r_] = E.modules_api('main')['note']
    b.cfg['enforce'] = en; wait_, self_ = 'הן הצעות שמחכות לך ברשימה', 'עדיין קורות לבד'
    check('F18b. the page says what still happens by itself, by the switches as they are: it says that an act waits for the owner only with that act\'s switch on, and that it still happens by itself with it in shadow; what the harvest\'s free cash does is said too',
          all(k in t for t in T.values() for k in ('demote_by_owner: ', 'raise_by_owner: ', 'hv_move_cash: ')) and all((t.count(wait_), t.count(self_)) == ((d == 'on') + (r == 'on'), (d != 'on') + (r != 'on')) for (d, r), t in T.items()) and 'auto_he' in src('auth.js'), T)
    cv = E.control_view()['state']; check('F19. the control page\'s rows', cv['module_shadow']['shadow'] == ['קציר טווח'] and cv['hv_release']['usd'] > 190. and 'waiting' in cv['proposal_answer'] and cv['module_real']['pending'] == 0, {k: cv.get(k) for k in ('module_shadow', 'module_real', 'hv_release', 'proposal_answer')})
    P = b.modules_view(); s = E.PRM.inventory(b.rule_facts()); mods = [r['rule'] for r in s['rows']] if isinstance(s, dict) and 'rows' in s else [r['rule'] for r in (s if isinstance(s, list) else s.get('rules'))]; rows = s['rows'] if isinstance(s, dict) and 'rows' in s else s if isinstance(s, list) else s['rules']
    check('F20. the modules are exactly the rules the inventory marks as modules, and it says which one is in shadow', tuple(E.PRM.MODULES) == tuple(E.LV.MODULES) and [r['rule'] for r in rows if r['module']] == list(E.LV.MODULES) and [r['rule'] for r in rows if r['moved']] == ['harvest'], [(r['rule'], r['module'], r['moved']) for r in rows])
    e = src('engine.py'); h = src('rules.html'); c = src('control.html')
    check('F21. the wiring: the address and its POST, the twin\'s thread started before the executors, the section with its buttons on the rules page (its one line for each act), the four approvals on the control page', "('/api/modules',modules_api)" in e and "self.path.startswith('/api/module/')" in e and e.index("SUP.keep('twins',TWL.run") < e.index("SUP.keep('live_'+n_,b_.run") and all(k in h for k in ('id="modules"', 'id="proposals"', 'id="mdrows"', "'module_shadow'", "'module_real'", "'hv_release'", "'proposal_answer'", '/api/module/')) and all(k + ':{link' in c for k in ('module_shadow', 'module_real', 'hv_release', 'proposal_answer')), None)


def f_plan():
    """V7ns's target does not see the layer: every plan of the core with the core in shadow, bit for bit"""
    import numpy as np, pandas as pd
    E = engine(); LB, sim, x = SC.world(6, flat=True, btc=.01, usd=500., p0=50000.); sim.t = time.time(); sim.t0 = sim.t - 100; x.last_t = sim.t; b = SC.bot(LB, sim, x, cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False))); b.st['core']['btc'] = .01; b.st['started_at'] = sim.t - 86400 * 40; b.st['start_equity'] = 1000.; SC.step(b, sim)
    ix = pd.date_range(end=pd.Timestamp.now(tz='UTC').floor('min') - pd.Timedelta(minutes=1), periods=3 * 1440, freq='1min'); c = np.full(len(ix), 50000.); M = pd.DataFrame(dict(open=c, high=c, low=c, close=c, volume=1.), index=ix); T = dict(v=[.5, .5]); D0 = [time.strftime('%Y-%m-%d', time.gmtime(time.time() - 86400 * k)) for k in (1, 0)]
    def stub(m, pr, I_, F, start, capital, short=0., roll=0., pcost=.001, bot=None):
        return dict(order=dict(state=0, level=0., notional=0., placed_or_filled=0, setting={}), days=pd.DataFrame(dict(target=T['v']), index=pd.to_datetime(D0).tz_localize('UTC')), cash=500., btc=.01, bid_btc=0., short_btc=0., short_entry=None, gate=True, L=pd.DataFrame(columns=['time', 'track', 'side', 'price', 'usd']))
    sv = (E.decide_rt, E.harvest_inputs); E.decide_rt = stub; E.harvest_inputs = lambda pr: None; E.ACCTS.clear(); E.ACCTS['main'] = b; E.LVB = b; E.OCHM.update(H=None, alert_day=None, rel={})
    try:
        def plan(): E.live_plan_one(b, M, dict(day=D0[1], onchain={}, d=None), dict(b5=M), None, 50000., int(ix[-1].timestamp()), labt=[], extra=dict(cycle_id='c', parts=dict(dq='ok', risk='ok', state='ok'))); return json.dumps(b.plan['twin'], sort_keys=True, default=str), b.plan['twin']['core_target']
        rows = [r for r in json.load(gzip.open(os.path.join(here, 'fixtures', 'v7ns_daily_2014_2025.json.gz'), 'rt'))['rows'] if r[0] <= '2025-12-08']; ch = [(float(a[2]), float(q[2])) for a, q in zip(rows, rows[1:]) if a[2] != q[2]]; bad = 0
        for v in ch:
            T['v'] = list(v); b.st.pop('modules', None); p0 = plan(); b._mod_set('core', sim.t, 'x'); p1 = plan(); bad += p0 != p1 or p1[1] != v[1]
        check(f'F22. each of the {len(ch)} changes of V7ns\'s daily target from {rows[0][0]} to {rows[-1][0]}: the plan of an account whose core is in shadow is the plan of one in real money, bit for bit', bad == 0 and len(ch) >= 150, (bad, len(ch)))
    finally: E.decide_rt, E.harvest_inputs = sv


def _sw(E, b, **kw):
    """the switches of the engine and of the account, as _enforce_set leaves them (the same section)"""
    E.conf.setdefault('enforce', {}).update(kw); b.cfg['enforce'] = dict(E.conf['enforce'])


def _loop0(E):
    """an empty loop and authority"""
    for k in ('authority', 'ai_off', 'pending', 'loop_paused', 'decisions'): E.LOOP.st.pop(k, None)
    E.LOOP.st.update(verdicts={}, envelope=dict(on=False, allowed=[], total_usd=0., per_family_usd=0.), autonomy=dict(level=1, steps={}), decisions=[], pending={}, misses=E.LOOP.st.get('misses') or []); E.AIB.st['authority'] = dict(on=False, at=None); E.wjson(E.PROPP, {})


def _ladder_ok(E, on=True):
    """the loop's state in which its ladder raises the harvest (and its route's test holds today)"""
    E.LOOP.st['envelope'].update(on=on, allowed=['harvest'], total_usd=1000., per_family_usd=1000.); E.LOOP.st['autonomy'].update(level=2); E.LOOP.st['verdicts'] = dict(hv_shadow=dict(CAND, route='harvest')); E.LOOP._route_ok = lambda r: True


def f_waits():
    """S2E fix round: the three switches whose change leaves more real money at risk wait 24 hours at both doors, whatever rules_gov and switch_gov say; the amount is in the request"""
    out = {}; E, b, sim, x = rig(); C = E.CNSN.CLICK; es = E.conf.setdefault('engine_safety', {}); rg0 = es.get('rules_gov')
    door = dict(safety=lambda k, v: E.safety_switch_set(dict(scope='enforce', key=k, value=v, reason='ההחלטה שלי')), rules=lambda k, v: E.rules_set(dict(key='enforce.' + k, value=v, confirm=C)))
    for page, f in door.items():
        for k, a, z in (('demote_by_owner', 'shadow', 'on'), ('demote_by_owner', 'off', 'on'), ('hv_move_cash', 'on', 'shadow'), ('hv_move_cash', 'on', 'off'), ('raise_by_owner', 'on', 'shadow'), ('raise_by_owner', 'on', 'off')):
            for sg, rg in (('off', False), ('shadow', True), ('on', False)):
                es['rules_gov'] = rg; _sw(E, b, switch_gov=sg, **{k: a}); r = f(k, z); w = pend(E); g = E._gov_load()['pending'].get(w[0]) if w else {}; now = E.EN(k); at = g.get('at', 0) - time.time()
                if w: due(E, w[0])
                late = E.EN(k); r2 = f(k, a); out[page, k, a, z, sg] = (bool(r.get('pending')), len(w), now == a, 86000 < at < 86500, late == z, bool(r2.get('ok')) and not r2.get('pending') and E.EN(k) == a, k != 'hv_move_cash' or '200.00$' in g.get('he', ''))
    es['rules_gov'] = True if rg0 is None else rg0
    _sw(E, b, switch_gov='shadow', demote_by_owner='shadow', hv_move_cash='shadow', raise_by_owner='on')
    check('F23. demote_by_owner to on, and hv_move_cash or raise_by_owner away from on: at both doors (the safety switches and the rules page), with switch_gov off, shadow or on and with rules_gov off, it waits 24 hours and only then changes; the way back is at once; the request of hv_move_cash says how many dollars it is about',
          len(out) == 36 and all(all(v) for v in out.values()), {k: v for k, v in out.items() if not all(v)})
    # the money that is set aside when the switch leaves 'on'
    E, b, sim, x = rig(target=1.); pl = SE.plan(sim, 1., 1); _sw(E, b, hv_move_cash='on'); c0 = b._held('core'); b.set_harvest(mode='off'); run(b, sim, 90, 60., pl); V0 = b.modules_view()['hold']; r = E.safety_switch_set(dict(scope='enforce', key='hv_move_cash', value='shadow', reason='חזרה לצל')); he = E._gov_load()['pending'][pend(E)[0]]['he']
    due(E, pend(E)[0]); run(b, sim, 200, 60., pl); c1 = b._held('core'); V1 = b.modules_view()['hold']; r1 = E.module_set('release', dict(confirm=E.CNSN.CLICK)); w = pend(E); due(E, 'hv_release:main'); run(b, sim, 90, 60., pl); c2 = b._held('core')
    check('F24. what hv_move_cash already set aside stays set aside when the switch leaves on: three hours later the core has not a dollar of it, the page says so, and it moves only by the owner\'s approved release', E.EN('hv_move_cash') == 'shadow' and '200.00$' in he and 'נשארים שמורים' in he and V0['keep'] == 'on' and V1['keep'] == 'held' and V1['value'] > 190. and abs(c1 - c0) < 2e-5 and r1.get('pending') and w == ['hv_release:main'] and (c2 - c1) * sim.mid() > 150. and "H.keep=='held'" in src('rules.html'), (he, V0, V1, (c1 - c0) * sim.mid(), r1, w, (c2 - c1) * sim.mid()))
    E, b, sim, x = rig(target=1.); _sw(E, b, hv_move_cash='on'); b.set_harvest(mode='paused'); run(b, sim, 90, 60., pl); _sw(E, b, hv_move_cash='shadow'); b.save(); LB, sim, x, b2 = SE.real(7, home=b.home, sim=sim, x=x, LB=E.LV, enforce=dict(hv_move_cash='shadow')); run(b2, sim, 60, 60., pl); k2 = b2._hv_keep(); b2.set_harvest(mode='real', budget=200., confirm=LB.HV_CONFIRM); run(b2, sim, 3, 20., pl); k3 = b2._hv_keep()
    check('F25. the same for a paused harvest and over a restart; when it is in real money again the mark is gone', k2 == 'held' and b2.hv_value(sim.mid()) > 190. and k3 is None, (k2, k3, b2.hv_value(sim.mid())))
    _sw(E, b, hv_move_cash='shadow')


def f_lower():
    """S2E fix round: every row of the list that lowers risk, with the buttons of the modules off: his yes holds at once"""
    out = {}
    for mv in (True, False):
        for row in ('harm', 'harm_lab', 'pause', 'lpause', 'auth', 'ai_off'):
            E, b, sim, x = rig(target=.5); C = E.CNSN.CLICK; _loop0(E); _sw(E, b, demote_by_owner='on', raise_by_owner='on'); b.cfg['safety']['module_moves'] = mv; H = b.st.setdefault('harm', {})
            if row.startswith('harm'): s = 'lab' if row == 'harm_lab' else 'harvest'; H.setdefault('s', {})[s] = {}; H.setdefault('cards', {})[s] = dict(id='h1', stream=s, state='waiting', act='stop', he=s, text='מזיק'); id_ = f'harm:main:{s}'; done = lambda: b.module_state(s) == 'shadow'
            elif row == 'pause': b.auto_pause('loop', 'x'); id_ = 'pause:main'; done = lambda: b.module_state('harvest') == 'shadow'
            elif row == 'lpause': E.LOOP.st['verdicts'] = dict(hv_real=dict(verdict='להשהות', why='t=-3', route='harvest')); id_ = 'lpause:main'; done = lambda: b.module_state('harvest') == 'shadow'
            elif row == 'auth': E.AUTH.A.update(on=True, frozen=None); E.LOOP.st['verdicts'] = dict(v7v=dict(CAND)); E.auth_sync(); E.AUTH.daily({'main': b}, '2027-02-01', routes=E.auth_routes(b)); id_ = 'auth:cons_on'; done = lambda: b.st.get('core_mode') == 'conservative'
            else: E.AIB.st.update(authority=dict(on=True, at='x'), rt_hist=[[time.time(), .9]]); E.LOOP.st['verdicts'] = dict(ai=dict(verdict='נייר')); ended = E.ai_authority_end(.5); id_ = 'auth:ai_off'; done = lambda: not E.AIB.st['authority']['on']
            R = {r['id']: r for r in E.modules_api()['proposals']}; q = R.get(id_) or {}; r0 = E.proposal_answer(dict(id=id_, accept=True)); was = done(); r = E.proposal_answer(dict(id=id_, accept=True, confirm=C)); out[mv, row] = dict(kind=q.get('kind'), gov=q.get('gov'), yes=bool(q.get('yes')), ask=bool(r0.get('need_confirm')), was=was, ok=r.get('ok'), wait=bool(r.get('pending')), done=done(), pend=pend(E), gone=id_ not in {r['id'] for r in E.modules_api()['proposals']}, r=r.get('error'))
            b.cfg['safety']['module_moves'] = True; b.st.pop('core_mode', None)
    want = dict(kind='demote', gov=False, yes=True, ask=True, was=False, ok=True, wait=False, done=True, pend=[], gone=True, r=None)
    check('F26. every row that lowers risk (the harm monitor\'s for the harvest and the laboratory, a pause that waits, a pause the loop asks for and may not make, an act of the authority, the end of an AI authority that holds more than V7), with live.safety.module_moves on and off: his click, and it holds at once, with no 24 hours', len(out) == 12 and all(v == want for v in out.values()), {k: {a: c for a, c in v.items() if c != want[a]} for k, v in out.items() if v != want})
    _loop0(E); _sw(E, b, demote_by_owner='shadow', raise_by_owner='on')


def f_missing():
    """S2E fix round: the rows that were missing: every candidate of the loop, and its verdict to pause a harvest it may not pause"""
    E, b, sim, x = rig(target=.5); C = E.CNSN.CLICK; _loop0(E); _sw(E, b, demote_by_owner='shadow', raise_by_owner='on'); b._hv().update(mode='shadow', confirmed=False); 
    fam = dict(v7v=dict(CAND, route='core_conservative'), fx_a1=dict(CAND, route='experiment'), v7q=dict(CAND), hv_shadow=dict(CAND, route='harvest'), alloc=dict(CAND), ai=dict(CAND), hv_h_dir4e=dict(CAND), zz_new=dict(CAND)); E.LOOP.st['verdicts'] = json.loads(json.dumps(fam)); L = lambda: {r['id']: r for r in E.modules_api()['proposals']}
    R = L(); rows = {f: R.get('cand:' + f) for f in fam}
    check('F27. a candidate of the loop whose way to real money does not exist or is off (the authority off, the loop\'s envelope off, a family with no rule) has a row that says what is missing, and nothing to approve in it', all(r and r['kind'] == 'info' and r['yes'] is None and r['note'] and ('חסר' in r['note'] or 'אין למסלול הזה דרך' in r['note']) for r in rows.values()) and 'הסמכות כבויה' in rows['zz_new']['note'] and 'הסמכות כבויה' in rows['v7v']['note'] and 'המעטפת' in rows['hv_shadow']['note'] and 'אין למסלול הזה דרך' in rows['v7q']['note'], {k: r and (r['kind'], r['yes'], r['note']) for k, r in rows.items()})
    y = E.proposal_answer(dict(id='cand:v7v', accept=True, confirm=C)); n = E.proposal_answer(dict(id='cand:v7v', accept=False, confirm=C)); gone = 'cand:v7v' not in L()
    # the way is there: the row is the authority's own proposal, and the information row leaves
    E.AUTH.A.update(on=True, frozen=None); E.auth_sync(); _sw(E, b, demote_by_owner='on'); E.AUTH.daily({'main': b}, '2027-02-01', routes=E.auth_routes(b)); R2 = L(); _loop0(E); E.LOOP.st['verdicts'] = dict(hv_shadow=dict(CAND, route='harvest')); b._hv()['mode'] = 'real'; R3 = L()
    check('F28. an approval of such a row does nothing, and "seen" takes it off the list; when the way is open the act\'s own proposal is there and the information row is not; a family that is in real money already has none', not y['ok'] and n['ok'] and gone and 'auth:cons_on' in R2 and 'auth:gates_on' in R2 and 'cand:v7v' not in R2 and 'cand:alloc' not in R2 and 'cand:hv_shadow' not in R3, (y, n, sorted(R2), sorted(R3)))
    _loop0(E); _sw(E, b, demote_by_owner='shadow'); E.LOOP.st['verdicts'] = dict(hv_real=dict(verdict='להשהות', label='hv', why='t=-3.1', route='harvest')); acts = E.LOOP.decide(bots=E.ACCTS, day='2027-02-08'); q = L().get('lpause:main') or {}; md = b._hv()['mode']; r = E.proposal_answer(dict(id='lpause:main', accept=False, confirm=C)); g1 = 'lpause:main' in L(); P = E.PRP.load(E.PROPP); P['lpause:main']['t'] -= 29 * 86400; P['lpause:main']['sig'] = 'old'; E.wjson(E.PROPP, P); g2 = 'lpause:main' in L(); E.LOOP.st['envelope'].update(on=True, allowed=['harvest']); g3 = 'lpause:main' in L()
    check('F29. the loop says that the harvest in real money should be paused and may not pause it (its envelope is off): a row, first in the list, with why the loop does not do it; his no holds for 28 days; with the envelope on the loop\'s own route is the only one', md == 'real' and q.get('kind') == 'demote' and q.get('yes') and 't=-3.1' in q['why'] and 'המעטפת' in q['why'] and r['ok'] and not g1 and g2 and not g3 and any(a['action'] == 'propose_pause' and not a['done'] for a in acts), (md, q, r, g1, g2, g3, acts))
    _loop0(E)


def f_raise():
    """S2E fix round: a raise of the loop and of the authority in the engine: 24 hours, its reason asked again, a stopped account, a stop of everything"""
    E, b, sim, x = rig(target=.5); C = E.CNSN.CLICK; _loop0(E); _sw(E, b, demote_by_owner='shadow', raise_by_owner='on'); keep = E.LOOP._route_ok; L = lambda: {r['id']: r for r in E.modules_api()['proposals']}; B_ = lambda: round(b._hv()['real']['budget_in'], 2)
    try:
        _ladder_ok(E); b.auto_raise('loop', 'צעד 2', step=2, budget=230.); q0 = L()['raise:main']; res = {}
        for nm, brk, fix in (('envelope', lambda: E.LOOP.st['envelope'].update(on=False), lambda: E.LOOP.st['envelope'].update(on=True)), ('level', lambda: E.LOOP.st['autonomy'].update(level=1), lambda: E.LOOP.st['autonomy'].update(level=2)), ('verdict', lambda: E.LOOP.st['verdicts']['hv_shadow'].update(verdict='נייר'), lambda: E.LOOP.st['verdicts']['hv_shadow'].update(verdict=CAND['verdict'])),
                             ('limit', lambda: E.LOOP.st['verdicts'].update(hv_real=dict(limits=dict(breach=True, why='x'))), lambda: E.LOOP.st['verdicts'].pop('hv_real')), ('size', lambda: E.LOOP.st['envelope'].update(per_family_usd=100.), lambda: E.LOOP.st['envelope'].update(per_family_usd=1000.)), ('test', lambda: setattr(E.LOOP, '_route_ok', lambda r: 'לא עבר'), lambda: setattr(E.LOOP, '_route_ok', lambda r: True))):
            r = E.proposal_answer(dict(id='raise:main', accept=True, confirm=C)); brk(); q = L().get('raise:main') or {}; due(E, 'raise:main'); last = E.gov_of('raise:main')['last']; res[nm] = (bool(r.get('pending')), q.get('kind'), q.get('yes'), B_() == 200., bool((last or {}).get('error'))); fix()
        ok = {k: v[0] and v[3] and v[4] and (k in ('test', 'size') or (v[1] == 'info' and v[2] is None)) for k, v in res.items()}
        check('F30. a step of the ladder that he approved is asked again when its 24 hours are over: the envelope, the ladder\'s level, the loop\'s verdict, the envelope\'s limits, its size and the route\'s test of today; when one of them does not hold any more nothing is raised, and its row has no approve button', q0['kind'] == 'promote' and q0['gov'] and all(ok.values()), res)
        E.proposal_answer(dict(id='raise:main', accept=True, confirm=C)); due(E, 'raise:main'); check('F31. and with all of them holding it is raised, once', B_() == 230. and 'raise:main' not in L(), (B_(), E.gov_of('raise:main')['last']))
    finally: E.LOOP._route_ok = keep
    # the authority's raises
    _loop0(E); E.AUTH.A.update(on=True, frozen=None, cons=dict(since='2027-01-01', off=20)); b.set_core_mode('conservative'); E.auth_sync(); out = {}
    for ro_ in (True, False):          # engine_safety.authority_reduce_only off = V0.10's expand_auto: the proposals of raise_by_owner are on the card all the same
        es = E.conf.setdefault('engine_safety', {}); k0 = es.get('authority_reduce_only'); es['authority_reduce_only'] = ro_; E.auth_sync(); E.AUTH.A['last_day'] = None; E.AUTH.daily({'main': b}, '2027-02-01', routes=E.auth_routes(b)); q = L().get('auth:cons_off') or {}; r = E.proposal_answer(dict(id='auth:cons_off', accept=True, confirm=C)); w = pend(E); m0 = b.st.get('core_mode'); b.st['halts'].append(dict(kind='manual', reason='מבחן', t=sim.t)); due(E, 'authority:cons_off'); m1 = b.st.get('core_mode'); b.st['halts'] = []; E.proposal_answer(dict(id='auth:cons_off', accept=True, confirm=C)); w1 = pend(E); E.raises_end('עצירה כללית'); w2 = pend(E)
        E.proposal_answer(dict(id='auth:cons_off', accept=True, confirm=C)); due(E, 'authority:cons_off'); m2 = b.st.get('core_mode', 'v7'); out[ro_] = (q.get('kind'), q.get('gov'), bool(r.get('pending')), w, m0, m1, w1, w2, m2); b.set_core_mode('conservative'); E.AUTH.A['cons'] = dict(since='2027-01-01', off=20); es['authority_reduce_only'] = True if k0 is None else k0
    want = ('promote', True, True, ['authority:cons_off'], 'conservative', 'conservative', ['authority:cons_off'], [], 'v7')
    check('F32. the core back from V8 to V7 is a raise of risk: a row, his click, 24 hours, and then it holds; an account that was stopped meanwhile gets nothing, a stop of everything ends the request; the same with authority_reduce_only off; and the authority knows the two switches from the first moment of a start', out == {True: want, False: want} and _E['auth0'] == ('on', 'shadow'), (out, _E['auth0']))
    b.st.pop('core_mode', None); _loop0(E); E.auth_sync()


def f_aioff():
    """S2E fix round: the end of the AI's authority when the loop's verdict changed: by the same two switches"""
    E, b, sim, x = rig(target=.5); C = E.CNSN.CLICK; out = {}; L = lambda: {r['id']: r for r in E.modules_api()['proposals']}
    for m in ('off', 'shadow', 'on'):
        for nm, tgt in (('above', .9), ('below', .1)):
            _loop0(E); _sw(E, b, demote_by_owner=m, raise_by_owner=m); E.AIB.st.update(authority=dict(on=True, at='x'), rt_hist=[[time.time(), tgt]]); E.LOOP.st['verdicts'] = dict(ai=dict(CAND)); a = E.ai_authority_end(.5); E.LOOP.st['verdicts'] = dict(ai=dict(verdict='נייר')); c0 = codes(b); e = [E.ai_authority_end(.5) for _ in range(3)]; q = L().get('auth:ai_off') or {}; out[m, nm] = (a, e, E.AIB.st['authority']['on'], q.get('kind'), q.get('gov'), sorted(k for k, n in (codes(b) - c0).items()))
    base_ = (False, [True, False, False], False, None, None); check('F33. off and shadow: the AI\'s authority ends at once when the verdict changes, as before (shadow: with its line in the gap ledger, by the direction); on: it is a proposal, a demotion when it holds more than V7 and a raise when it holds less', all(out['off', k][:5] == base_ and out['shadow', k][:5] == base_ for k in ('above', 'below')) and out['shadow', 'above'][5] == ['demote_auto'] and out['shadow', 'below'][5] == ['raise_auto'] and out['on', 'above'][:5] == (False, [False] * 3, True, 'demote', False) and out['on', 'below'][:5] == (False, [False] * 3, True, 'promote', True), out)
    r = E.proposal_answer(dict(id='auth:ai_off', accept=True, confirm=C)); w = pend(E); s0 = E.AIB.st['authority']['on']; due(E, 'ai_off'); s1 = E.AIB.st['authority']['on']; g = 'auth:ai_off' in L()
    E.AIB.st['authority'] = dict(on=True, at='x'); E.ai_authority_end(.5); E.proposal_answer(dict(id='auth:ai_off', accept=False, confirm=C)); E.ai_authority_end(.5); n1 = 'auth:ai_off' in L(); E.LOOP.st['ai_off']['answered'] -= 29 * 86400; E.wjson(E.PROPP, {}); E.ai_authority_end(.5); n2 = 'auth:ai_off' in L(); E.proposal_answer(dict(id='auth:ai_off', accept=True, confirm=C)); w1 = pend(E); E.LOOP.st['verdicts'] = dict(ai=dict(CAND)); E.ai_authority_end(.5); w2 = pend(E)
    check('F34. its raise waits 24 hours after his yes; his no holds for 28 days; when the AI is a candidate again the request ends', r.get('pending') and w == ['ai_off'] and s0 and not s1 and not g and not n1 and n2 and w1 == ['ai_off'] and w2 == [] and E.AIB.st['authority']['on'], (r, w, s0, s1, g, n1, n2, w1, w2))
    _loop0(E); _sw(E, b, demote_by_owner='shadow', raise_by_owner='on')


# ================================================================ H. S2E second fix round
def h_champion():
    """S2E-R1, the champion on the authority itself and the real executor of one account: from the day its end is due (14 days no candidate) it decides nothing (the checker's v1, and the no, a restart, a V7 target that is not known, a candidate again)"""
    import authority as AU, datetime as dt
    day = lambda i: str(dt.date(2027, 2, 1) + dt.timedelta(days=i)); O = {}
    for m in ('off', 'shadow', 'on'):
        A, l, b, sim, pl, R, ro, N, T = _auth(m, 'shadow'); A.A['champion'] = dict(f='v7q', t=2.6, step=3, since=day(0), off=0, approved=True); ex = [.5]; V = [.5]; seq = []; n0 = None
        for i in range(24):
            A.daily({'main': b}, day(i), routes=ro)
            if i == 15: n0 = buys_of(b)
            if i == 17: ex[0] = 1.          # the failed family's own rule goes to 100%
            r = A.champion_target(V[0], lambda f: ex[0], now=sim.t + i * 86400); tg = r['target'] if r else V[0]; seq.append((bool(A.A['champion']), tg)); run(b, sim, 6, 3600., SE.plan(sim, tg, i))
        O[m] = dict(seq=seq, buys=buys_of(b) - n0, row=(A.A.get('proposals') or {}).get('follow_off'))
    due_ = 13          # the daily pass of day 13 is the 14th with no candidate
    check('H1. (the checker\'s v1) a champion that was no candidate for 14 days and whose end waits for the owner: when its own rule goes to 100% the core stays at V7\'s 50%, and not one order is sent; with the switches off or in shadow its lead ends by itself on that day, as before',
          all(c and tg <= .5 for c, tg in O['on']['seq'][due_:]) and O['on']['buys'] == 0 and (O['on']['row'] or {}).get('dir') == 'raise' and O['off']['seq'] == O['shadow']['seq'] and not any(c for c, _ in O['off']['seq'][due_:]) and all(tg == .5 for _, tg in O['off']['seq'][due_:]), {k: (v['seq'][due_ - 1:], v['buys']) for k, v in O.items()})
    # the level it held under V7, V7 moving around it, the no, a restart, an unknown V7, the freeze, and a candidate again
    A, l, b, sim, pl, R, ro, N, T = _auth('on', 'shadow'); t0 = sim.t; A.A['champion'] = dict(f='v7q', t=2.6, step=3, since=day(0), off=0, approved=True); l.st['verdicts'] = dict(v7q=dict(CAND)); G = lambda v, i, e=1., a=A: (a.champion_target(v, lambda f: e, now=t0 + i * 86400) or {}).get('target')
    A.daily({'main': b}, day(0), routes=ro); s0 = G(.5, 0, .3); l.st['verdicts'] = {}
    for i in range(1, 15): A.daily({'main': b}, day(i), routes=ro)
    p0 = dict(A.A['proposals']['follow_off']); s1 = [G(v, 14 + k) for k, v in enumerate((.5, 1., .1, .25, 1., 0., .3, .5))]; p1 = dict(A.A['proposals']['follow_off']); told = [x for x in T if 'כבר לא מועמד' in x]
    check('H2. a champion that held the core at 30% under V7\'s 50%: the core is min(V7 now, 30%) on every bar: down with V7, up again to 30% and not above it, whatever the family asks; the row says the three numbers and that the family decides nothing, and it was sent once', s0 == .3 and s1 == [.3, .3, .1, .25, .3, 0., .3, .3] and all(x in p1['text'] for x in ('30%', '50%', 'לא מחליט יותר כלום')) and p1['dir'] == 'raise' and p1['since'] == p0['since'] and len(told) == 1, (s0, s1, p1['text'], told))
    r = A.reject('follow_off', day(15)); s2 = [G(1., 22), G(.2, 23), G(1., 24)]; A.daily({'main': b}, day(20), routes=ro); q1 = 'follow_off' in A.A['proposals']; back = AU.Authority(type(l)(), clock=lambda: sim.t); back.loop.st.update(json.loads(json.dumps(l.st))); back.mode_fn = A.mode_fn; s3 = [G(1., 25, a=back), G(.2, 26, a=back)]
    s4 = [back.champion_target(None, lambda f: 1.), back.champion_target(None, lambda f: 0.)]; s5 = G(1., 27, a=back); A.daily({'main': b}, day(43), routes=ro); q2 = 'follow_off' in A.A['proposals']; A.A['frozen'] = dict(why='x'); s6 = G(1., 28); A.A.pop('frozen')
    check('H3. his no keeps the level and gives the family nothing back; it is asked again after 28 days; a restart keeps the level; with no V7 target the last target holds and does not rise; and so with the freeze', r['ok'] and s2 == [.3, .2, .3] and not q1 and q2 and s3 == [.3, .2] and [x and x['target'] for x in s4] == [.2, .2] and s5 == .3 and s6 == .3, (r, s2, s3, s4, s5, s6, q1, q2))
    l.st['verdicts'] = dict(v7q=dict(CAND)); A.daily({'main': b}, day(44), routes=ro); s7 = [G(.5, 44 + k, 1.) for k in range(4)]; gone = 'follow_off' not in A.A['proposals'] and 'end' not in A.A['champion']; held = A.held()
    check('H4. a candidate again: it leads again, from what the core holds and a quarter a day at most; its row and its record are gone', s7 == [.55, .8, 1., 1.] and gone and held is None, (s7, gone))
    # a level above V7: the core comes down to V7 at once although demote_by_owner waits for the owner, and the end is offered as one that raises nothing now
    A, l, b, sim, pl, R, ro, N, T = _auth('on', 'on'); t0 = sim.t; A.A['champion'] = dict(f='v7q', t=2.6, step=3, since=day(0), off=13, approved=True); s8 = G(.5, 0, .7, a=A); A.daily({'main': b}, day(1), routes=ro); s9 = [G(v, 1 + k, 1., a=A) for k, v in enumerate((.5, .6, .4))]; p = A.A['proposals']['follow_off']; d1 = p['dir']; s9 += [G(1., 5, 1., a=A)]; d2 = A.A['proposals']['follow_off']['dir']
    check('H5. a champion above V7 whose end waits: the core is V7\'s own target from then on and never above it; the row\'s direction follows V7 on every bar', s8 == .7 and s9 == [.5, .6, .4, .7] and (d1, d2) == ('lower', 'raise'), (s8, s9, d1, d2))
    # held under V7, V7 comes under the level for a while: the end is not made by itself then (demote_by_owner in shadow), so the core does not rise above the level later without his answer
    A, l, b, sim, pl, R, ro, N, T = _auth('on', 'shadow'); t0 = sim.t; A.A['champion'] = dict(f='v7q', t=2.6, step=3, since=day(0), off=13, approved=True); G(.5, 0, .3, a=A); A.daily({'main': b}, day(1), routes=ro); a = [G(v, 1, 1., a=A) for v in (.5, .1)]; A.daily({'main': b}, day(2), routes=ro); a.append(G(1., 2, 1., a=A))
    check('H6. a moment in which V7 is under the level does not end the lead by itself: the core goes down with V7 and comes back to the level, not above it', a == [.3, .1, .3] and bool(A.A['champion']), (a, A.A.get('champion')))


def buys_of(b): return len([r for r in b.st['orders'].values() if r.get('sleeve') == 'core' and str(r.get('side')).lower() == 'buy'])


def _prig(target=.5):
    """the engine's own plan of a bar (live_plan_one) for a real-money executor on the fake exchange: bar(v7, k) makes the plan of the decision day k with V7's target v7 and gives the executor two steps of it"""
    import numpy as np, pandas as pd
    E = engine(); LB, sim, x = SC.world(6, flat=True, btc=.01, usd=500., p0=50000.); sim.t = time.time(); sim.t0 = sim.t - 100; x.last_t = sim.t; b = SC.bot(LB, sim, x, cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False))); b.st['core']['btc'] = .01; b.st['started_at'] = sim.t - 86400 * 40; b.st['start_equity'] = 1000.; SC.step(b, sim)
    ix = pd.date_range(end=pd.Timestamp.now(tz='UTC').floor('min') - pd.Timedelta(minutes=1), periods=3 * 1440, freq='1min'); c = np.full(len(ix), 50000.); M = pd.DataFrame(dict(open=c, high=c, low=c, close=c, volume=1.), index=ix); T = dict(v=target, k=0, oc={}); d = lambda k: time.strftime('%Y-%m-%d', time.gmtime(time.time() + 86400 * k))
    def stub(m, pr, I_, F, start, capital, short=0., roll=0., pcost=.001, bot=None):
        return dict(order=dict(state=0, level=0., notional=0., placed_or_filled=0, setting={}), days=pd.DataFrame(dict(target=[T['v']] * 2), index=pd.to_datetime([d(T['k'] - 1), d(T['k'])]).tz_localize('UTC')), cash=500., btc=.01, bid_btc=0., short_btc=0., short_entry=None, gate=True, L=pd.DataFrame(columns=['time', 'track', 'side', 'price', 'usd']))
    sv = (E.decide_rt, E.harvest_inputs, E.loop_exposure, E.AIB.clock); E.decide_rt = stub; E.harvest_inputs = lambda pr: None; E.ACCTS.clear(); E.ACCTS['main'] = b; E.LVB = b; E.OCHM.update(H=None, alert_day=None, rel={}); E.ENVM['S'] = {}
    with E.GOV_LK: G = E._gov_load(); G['pending'].clear(); E._gov_save(G)
    E.wjson(E.PROPP, {}); _loop0(E); _sw(E, b, demote_by_owner='shadow', raise_by_owner='on', envelope='shadow'); E.AIB.st.update(rt_hist=[], decisions=[]); now = [time.time()]; E.AIB.clock = lambda: now[0]
    def bar(v7, k, steps=2, dt=300.):
        T.update(v=v7, k=k); now[0] += dt; E.live_plan_one(b, M, dict(day=d(k), onchain=dict(T['oc']), d=None), dict(b5=M), None, 50000., int(ix[-1].timestamp()), labt=[], extra=dict(cycle_id='c', parts=dict(dq='ok', risk='ok', state='ok'))); P = b.plan
        for _ in range(steps): SC.step(b, sim, dt=60., plan=lambda: P)
        return P['twin']['core_target']
    def end():
        E.decide_rt, E.harvest_inputs, E.loop_exposure, E.AIB.clock = sv; _loop0(E); E.AIB.st.update(rt_hist=[], decisions=[]); _sw(E, b, demote_by_owner='shadow', raise_by_owner='on', envelope='shadow'); E.ENVM['S'] = {}
        try: os.remove(E.OCH_PATH())
        except OSError: pass
    dec = lambda e: E.AIB.st['decisions'].append(dict(id=f'd{len(E.AIB.st["decisions"])}', t=now[0], exposure=e, next_h=24, source='claude', harvest=False))
    return E, b, sim, x, bar, end, dec, now, T, d


def h_ai():
    """S2E-R1, the AI's authority through the engine's own plan: the checker's v2, v10 and v16, and the no, the 24 hours, a restart, a V7 target that is not known, the envelope"""
    E, b, sim, x, bar, end, dec, now, T, d = _prig(); C = E.CNSN.CLICK; tg0 = E.tg; said = []; E.tg = lambda t, *a, **k: said.append(str(t)); buys = lambda: len([o for o in x.orders_ if o['side'] == 'BUY']); L = lambda: {r['id']: r for r in E.modules_api()['proposals']}; cand = lambda on: E.LOOP.st.update(verdicts=dict(ai=dict(verdict=CAND['verdict'] if on else 'נייר')))
    try:
        E.AIB.st['authority'] = dict(on=True, at='x'); cand(True); dec(.5); a0 = bar(.5, 0); n0 = buys(); cand(False); a1 = bar(.5, 0); now[0] += 20 * 3600; dec(1.); a2 = [bar(.5, 1) for _ in range(3)]; now[0] += 86400; dec(1.); a3 = [bar(.5, 2) for _ in range(3)]
        q = L().get('auth:ai_off') or {}; push = [s for s in said if 'הנמוך מבין' in s]
        check('H7. (the checker\'s v2) the loop\'s verdict on the AI fell and the end of its authority waits for the owner: when the AI decides 100% a day later the core stays at V7\'s 50%, no order is sent, and the authority is formally still on; one push when it starts, the row says the numbers and that the AI decides nothing',
              (a0, a1) == (.5, .5) and a2 == a3 == [.5] * 3 and buys() == n0 and E.AIB.st['authority']['on'] and len(push) == 1 and '50%' in push[0] and all(s in q.get('why', '') for s in ('לא מחליט יותר כלום', 'V7 רוצה עכשיו 50%')) and 'בתוקף, עם כל המנעולים' not in ' '.join(said), (a0, a1, a2, a3, buys() - n0, q.get('why'), push))
        # the level it held: 20% under V7's 50% (v10: also in the 24 hours after his yes; the no; a restart)
        _loop0(E); E.AIB.st.update(rt_hist=[], decisions=[]); E.AIB.st['authority'] = dict(on=True, at='x'); cand(True); dec(.2); b0 = bar(.5, 3); cand(False); b1 = [bar(v, k) for v, k in ((.5, 3), (1., 4), (.1, 5), (.1, 5), (.3, 6))]; q = L()['auth:ai_off']; r = E.proposal_answer(dict(id='auth:ai_off', accept=True, confirm=C)); now[0] += 5 * 3600; dec(1.); b2 = [bar(.5, 6), bar(1., 7), bar(.1, 8), bar(1., 9)]; core = b.st['core']['target']
        check('H8. (the checker\'s v10) an AI that held the core at 20% under V7: the core is min(V7 now, 20%) on every bar while its end waits, and also during the 24 hours after his yes, whatever the AI decides; the executor\'s own core target is the plan\'s', b0 == .2 and b1 == [.2, .2, .1, .1, .2] and r.get('pending') and E.AIB.st['authority']['on'] and b2 == [.2, .2, .1, .2] and core == .2 and q['kind'] == 'promote' and q['gov'], (b0, b1, b2, core, r, q['kind']))
        due(E, 'ai_off'); b3 = bar(1., 10); on1 = E.AIB.st['authority']['on']; low = bar(1., 11)
        check('H9. when his yes comes into force the core is V7\'s own target again', b3 == 1. and not on1 and low == 1. and 'auth:ai_off' not in L(), (b3, on1, low))
        _loop0(E); E.AIB.st.update(rt_hist=[], decisions=[]); E.AIB.st['authority'] = dict(on=True, at='x'); cand(True); dec(.2); bar(.5, 12); cand(False); bar(.5, 12); E.proposal_answer(dict(id='auth:ai_off', accept=False, confirm=C)); dec(1.); c1 = [bar(1., 13), bar(.1, 14), bar(1., 15)]; gone = 'auth:ai_off' not in L(); wk = str(E.weekly_report(force=True))
        import aibrain as AB; f = E.AIB.path if hasattr(E.AIB, 'path') else None; B2 = AB.AIBrain(E.HOME, state=os.path.basename(f) if f else 'aibrain.json'); B2.clock = lambda: now[0]; c2 = [B2.real_target(base=v)['target'] for v in (1., .1, 1.)]; s1 = E.AIB.st; E.AIB.st = B2.st; E.LOOP.st['verdicts'] = {}; c3 = [bar(1., 16), bar(.5, 17)]; E.AIB.st = s1
        check('H10. his no keeps the level and gives the AI nothing back (the weekly digest says it, with the numbers); a restart keeps it, also while the loop has no verdict yet', c1 == [.2, .1, .2] and gone and 'מחכה לתשובה שלך. מוח AI' in wk and '20%' in wk and c2 == [.2, .1, .2] and c3 == [.2, .2], (c1, gone, wk, c2, c3))
        # (v16) five days, a decision of 100% every day, V7 at 25%, in both modes of demote_by_owner
        mx = {}
        for dm in ('shadow', 'on'):
            _loop0(E); _sw(E, b, demote_by_owner=dm); E.AIB.st.update(rt_hist=[], decisions=[]); E.AIB.st['authority'] = dict(on=True, at='x'); cand(True); dec(.25); seq = [bar(.25, 19)]; cand(False)
            for i in range(6):
                if i: now[0] += 86400 - 600; dec(1.)
                seq += [bar(.25, 20 + i), bar(.25, 20 + i)]
            mx[dm] = max(seq)
        check('H11. (the checker\'s v16) an AI with no verdict that decides 100% on each of five days, V7 at 25%: the core\'s highest target is 25%, with demote_by_owner in shadow and on', mx == dict(shadow=.25, on=.25), mx)
        # above V7: the core comes down to V7 in the bar in which the end becomes due (a new decision id), in both modes of demote_by_owner
        z = {}
        for dm in ('shadow', 'on'):
            _loop0(E); _sw(E, b, demote_by_owner=dm); E.AIB.st.update(rt_hist=[], decisions=[]); E.AIB.st['authority'] = dict(on=True, at='x'); cand(True); dec(.7); u = [bar(.5, 30)]; t1 = b.st['core']['target']; cand(False); u.append(bar(.5, 30)); z[dm] = (u, t1, b.st['core']['target'], E.AIB.st['authority']['on'])
        check('H12. an AI above V7: in the bar in which its end becomes due the core\'s target is V7\'s (in the plan and in the executor, inside the same decision day); with demote_by_owner on the end itself waits for the owner', z == dict(shadow=([.7, .5], .7, .5, False), on=([.7, .5], .7, .5, True)), z)
        # a V7 target that is not known (the on-chain hold cannot be read, S0-14): the last target holds
        _loop0(E); _sw(E, b, demote_by_owner='shadow'); E.AIB.st.update(rt_hist=[], decisions=[]); E.AIB.st['authority'] = dict(on=True, at='x'); cand(True); dec(.2); bar(.5, 32); cand(False); bar(.5, 32); bar(.1, 33); g0 = b.st['core']['target']; T['oc'] = dict(on=True, source='live', mode='reduced', age_days=3.2, why='mock'); open(E.OCH_PATH(), 'w').write('{'); E.OCHM.update(H=None, alert_day=None, rel={}); dec(1.); g1 = bar(1., 34); g2 = b.st['core']['target']; row = L()['auth:ai_off']; T['oc'] = {}; os.remove(E.OCH_PATH()); E.OCHM.update(H=None, alert_day=None, rel={}); g3 = bar(1., 35)
        check('H13. a bar with no V7 target: the core keeps its last target (10%), does not rise to the level, and the row says that V7\'s target is not known; the next bar with one is min(V7, 20%)', g0 == .1 and g1 is None and g2 == .1 and g3 == .2 and 'היעד של V7 לא ידוע עכשיו' in row['why'] and row['kind'] == 'promote', (g0, g1, g2, g3, row['why']))
        # the envelope: the held level is a constraint, not a proposal whose age or approval is asked
        e = {}
        for en in ('off', 'shadow', 'on'):
            _loop0(E); _sw(E, b, envelope=en); E.ENVM['S'] = {}; E.AIB.st.update(rt_hist=[[now[0] - 60, .2]], decisions=[dict(id='z', t=now[0] - 30 * 86400, exposure=.2, next_h=24, source='claude', harvest=False)]); E.AIB.st['authority'] = dict(on=True, at='x'); cand(False); e[en] = [bar(v, k) for v, k in ((.5, 40), (1., 41), (.1, 42))]; ev = b.plan.get('envelope')
        check('H14. with the envelope off, in shadow and on the held level is the same: a constraint that only lowers, with no approval and no age; the envelope\'s own floor is it', e == {k: [.2, .2, .1] for k in ('off', 'shadow', 'on')} and ev['F'] == .1 and ev['target'] == .1 and not ev['codes'], (e, ev))
        # off and shadow: at once, as before
        w = {}
        for m in ('off', 'shadow'):
            _loop0(E); _sw(E, b, demote_by_owner=m, raise_by_owner=m, envelope='shadow'); E.AIB.st.update(rt_hist=[], decisions=[]); E.AIB.st['authority'] = dict(on=True, at='x'); cand(True); dec(.2); u = [bar(.5, 50)]; cand(False); u += [bar(.5, 50), bar(.5, 51)]; w[m] = (u, E.AIB.st['authority']['on'], b.plan['twin']['decision_day'], 'lead_end' in b.plan['twin'])
        check('H15. with both switches off or in shadow the lead ends at once and the plan is V7\'s own, as before', all(v == ([.2, .5, .5], False, d(51), False) for v in w.values()), w)
        # an AI that did not lead when its end became due (its last decision is old) while the champion leads: its end moves nothing
        _loop0(E); _sw(E, b, demote_by_owner='shadow', raise_by_owner='on'); E.AIB.st.update(rt_hist=[[now[0] - 60, .1]], decisions=[dict(id='z', t=now[0] - 30 * 86400, exposure=.1, next_h=24, source='claude', harvest=False)]); E.AIB.st['authority'] = dict(on=True, at='x'); E.loop_exposure = lambda f: .6; E.LOOP.st['authority'] = dict(on=True, at='x', peak=None, prev=None, last_day=None, frozen=None, strikes={}, demoted={}, actions=[], champion=dict(f='v7q', t=2.6, step=3, since='2026-01-01', off=0, approved=True)); cand(False)
        y = [bar(.5, 60), bar(.5, 61)]; q = L()['auth:ai_off']; check('H16. an AI whose decisions were too old to lead, with an approved champion that leads: the champion goes on, and the row of the AI\'s end says that it did not lead', y == [.6, .6] and 'לא הוביל' in q['why'] and q['kind'] == 'promote', (y, q['why']))
    finally: E.tg = tg0; end()


def h_dir():
    """S2E-R3: the direction of an act that depends on the state is asked at the click and again when it comes into force; the checker's v3"""
    E, b, sim, x, bar, end, dec, now, T, d = _prig(.3); C = E.CNSN.CLICK; L = lambda: {r['id']: r for r in E.modules_api()['proposals']}; auth0 = lambda **k: E.LOOP.st.update(authority=dict(on=True, at='x', peak=None, prev=None, last_day=None, frozen=None, strikes={}, demoted={}, actions=[], **k)); ex = [.55]; E.loop_exposure = lambda f: ex[0]; ans = lambda i, **k: E.proposal_answer(dict(id=i, accept=True, confirm=C, **k)); today = time.strftime('%Y-%m-%d', time.gmtime())
    try:
        _sw(E, b, demote_by_owner='on', raise_by_owner='on'); auth0(champion=dict(f='v7q', t=2.6, step=3, since='2026-01-01', off=13, approved=True)); a0 = bar(.3, 0); E.authority_daily(today); q0 = L()['auth:follow_off']; a1 = bar(1., 1); q1 = L()['auth:follow_off']; r = ans('auth:follow_off', gov=q0['gov']); w = pend(E); a2 = bar(1., 1); on = bool(E.AUTH.A['champion'])
        check('H17. (the checker\'s v3) the row of the champion\'s end said "at once" in the morning, and V7 rose since: the row follows V7 on every bar; his yes waits 24 hours, the answer says so with the numbers, and the core does not rise', a0 == .55 and q0['kind'] == 'demote' and not q0['gov'] and q1['kind'] == 'promote' and q1['gov'] and r.get('pending') and r.get('turned') == 'raise' and all(s in r['note'] for s in ('100%', '55%', 'הפכה להעלאת חשיפה')) and w == ['authority:follow_off'] and a1 == a2 == .55 and on, (a0, a1, a2, q0['kind'], q1['kind'], r, w))
        a3 = bar(.3, 2); E.gov_tick(); a4 = (bool(E.AUTH.A['champion']), pend(E), bar(.3, 2)); check('H18. an approved raise that has become a reduction (V7 came down under the level) is done at once, not when its 24 hours are over', a3 == .3 and a4 == (False, [], .3), (a3, a4))
        # the AI
        _loop0(E); _sw(E, b, demote_by_owner='on', raise_by_owner='on'); E.AIB.st.update(rt_hist=[], decisions=[]); E.AIB.st['authority'] = dict(on=True, at='x'); E.LOOP.st['verdicts'] = dict(ai=dict(CAND)); dec(.55); bar(.3, 3); bar(.3, 4); E.LOOP.st['verdicts'] = dict(ai=dict(verdict='נייר')); bar(.3, 4); q0 = L()['auth:ai_off']; bar(1., 5); r = ans('auth:ai_off', gov=q0['gov']); w = pend(E); on = E.AIB.st['authority']['on']; bar(.3, 6); E.gov_tick(); s1 = (E.AIB.st['authority']['on'], pend(E))
        check('H19. the same for the end of the AI\'s authority', q0['kind'] == 'demote' and r.get('pending') and r.get('turned') == 'raise' and '100%' in r['note'] and w == ['ai_off'] and on and s1 == (False, []), (q0['kind'], r, w, on, s1))
        # the harvest's hourly gate: a first gate lowers, another in place of one is a raise
        _loop0(E); _sw(E, b, demote_by_owner='on', raise_by_owner='on'); auth0(); E.LOOP.st['verdicts'] = dict(hv_h_dir4e=dict(CAND)); E.auth_sync(); E.authority_daily(today); q0 = L()['auth:hv_variant']; E.AUTH.A['hv_variant'] = 'hv_h_dir4'; r = ans('auth:hv_variant', gov=q0['gov']); w = pend(E); p = E.AUTH.A['proposals']['hv_variant']; g0 = E.AUTH.A['hv_variant']; E.AUTH.A['hv_variant'] = None; E.gov_tick(); g1 = (E.AUTH.A['hv_variant'], pend(E))
        check('H20. the harvest\'s gate: a first gate when the row was made, one in place of another at the click: 24 hours, and the row is corrected; when there is none again it is done at once', q0['kind'] == 'demote' and r.get('pending') and r.get('turned') == 'raise' and w == ['authority:hv_variant'] and p['dir'] == 'raise' and 'במקום השער' in p['text'] and g0 == 'hv_h_dir4' and g1 == ('hv_h_dir4e', []), (q0['kind'], r, w, p, g0, g1))
        # V8's conservative core in place of an experiment that runs the core: not known to lower
        _loop0(E); _sw(E, b, demote_by_owner='on', raise_by_owner='on'); auth0(); E.LOOP.st['verdicts'] = dict(v7v=dict(CAND)); E.auth_sync(); E.authority_daily(today); q0 = L()['auth:cons_on']; b.st['core_mode'] = 'experiment'; r = ans('auth:cons_on', gov=q0['gov']); w = pend(E); m0 = b.st['core_mode']; b.st['core_mode'] = 'v7'; E.gov_tick(); m1 = (b.st['core_mode'], pend(E)); b.st['core_mode'] = 'v7'
        check('H21. V8\'s conservative core in place of a running experiment may be more than the experiment holds: 24 hours; without the experiment it only lowers: at once', q0['kind'] == 'demote' and r.get('pending') and r.get('turned') == 'raise' and w == ['authority:cons_on'] and m0 == 'experiment' and m1 == ('conservative', []), (q0['kind'], r, w, m0, m1))
        # his yes to the champion's end waits its 24 hours, and the family is a candidate again meanwhile: the request does not wait on
        _loop0(E); _sw(E, b, demote_by_owner='on', raise_by_owner='on'); auth0(champion=dict(f='v7q', t=2.6, step=3, since='2026-01-01', off=13, approved=True)); bar(.3, 0); E.authority_daily(today); bar(1., 1); ans('auth:follow_off', gov=True); w = pend(E); E.LOOP.st['verdicts'] = dict(v7q=dict(CAND)); E.authority_daily(today)
        check('H23. a champion that is a candidate again leads again, and the request that ends its lead, which waited its 24 hours, is cancelled', w == ['authority:follow_off'] and pend(E) == [] and not isinstance(E.AUTH.A['champion'].get('end'), dict) and 'follow_off' not in (E.AUTH.A.get('proposals') or {}), (w, pend(E), E.AUTH.A['champion']))
        # a lesson whose kind changed, and an act that came into force as a reduction and is a raise by then
        class LL: st = dict(lessons=dict(L1=dict(id='L1', kind='expand', status='ready', text='x'))); promote = staticmethod(lambda lid, by=None: dict(ok=True))
        import authority as AU; A, l, b2, sim2, pl, R, ro, N, T2 = _auth('on', 'on'); A.A['proposals'] = {'lesson:L1': dict(dir='lower', text='x', id='L1')}; k = A.apply('lesson:L1', dict(dir='lower', id='L1'), lessons=LL, routes=ro, day='2027-02-01'); d1 = A.recheck('lesson:L1', lessons=LL, routes=ro)
        A.A['champion'] = dict(f='v7q', t=2., step=3, since='2026-01-01', off=20, applied=.3, v7=.9); j = A.apply('follow_off', dict(f='v7q', dir='lower'), routes=ro, day='2027-02-01'); fixed = [kk for kk, a in __import__('proposals').AUTO.items() if a['d'] == 'split']; dirs = {kk: A.act_dir({'promote_lesson': 'lesson:L1'}.get(kk, kk), dict(f='x'), LL, ro) for kk in fixed if kk != 'ai_off'}
        check('H22. an act approved as a reduction that raises by the time it would come into force is refused there too; every act of the table whose direction depends on the state has its direction asked (none is left out)', not k['ok'] and k.get('dir') == 'raise' and d1 == 'raise' and A.A['proposals']['lesson:L1']['dir'] == 'raise' and not j['ok'] and j.get('dir') == 'raise' and A.A['champion'] and set(fixed) == {'promote_lesson', 'hv_variant', 'follow_off', 'ai_off', 'cons_on'} and all(v in ('raise', 'lower') for v in dirs.values()), (k, d1, j, fixed, dirs))
    finally: end()


# ---- S2E-R2: the audit journal and the modules' modes and budgets
K2 = dict(sleeves=dict(bid=True, swing=True, lab=True), safety=dict(hv_real=True))
CLK = __import__('consent').CLICK
def _jrig(budget=200., w=1., **k):
    LB, sim, x, b = SE.real(7, 'warn', budget=budget, flat=True, **dict(K2, **k)); settle(b, sim, SE.plan(sim, w, 0, lab=.5)); return LB, sim, x, b, SE.plan(sim, w, 1, lab=.5)
def _jbooks(b): return open(f'{b.dir}/state.json', encoding='utf-8').read()
def _jback(b, sim, x, LB, old=None, **k):
    """the process ends here and the next one starts on older books (old), or with none at all; the journal stays"""
    for f in os.listdir(b.dir):
        if f.startswith('state') and os.path.isfile(f'{b.dir}/{f}'): os.remove(f'{b.dir}/{f}')
    if old is not None: open(f'{b.dir}/state.json', 'w', encoding='utf-8').write(old)
    b2 = SE.real(7, 'warn', home=b.home, sim=sim, x=x, LB=LB, **dict(K2, **k))[3]; b2.notify = lambda t: None; return b2
def _jsig(b):
    h = b._hv(); R = h.get('real') or {}; ex = b.st.get('experiment') or {}
    return dict(mode=h['mode'], ok=bool(h.get('confirmed')), budget=R.get('budget_in'), cash=round(float(R.get('cash') or 0.), 2), maxl=h.get('max_loss_pct'), keep=b._hv_keep(), rel=bool(h.get('rel')), off={m: b._mod(m).get('state') for m in ('core', 'bid', 'harvest', 'swing', 'lab')},
                core=b.st.get('core_mode', 'v7'), ex=(ex.get('state'), ex.get('start_equity'), ex.get('to')) if ex else None, sw=bool((b.st.get('swing_ok') or {}).get('on')), lab=list(b.cfg.get('lab_rules') or []), share=b.cfg.get('lab_trial_share'))
def _jold(home):
    """the journal as the build before this one wrote it: the owner's moves and releases, with the money of the harvest, and no other line"""
    import auditlog as AL; p = AL.jpath(home); L = AL.entries(home); os.remove(p); AL._TAIL.clear(); keep = ('op', 'sleeve', 'why', 'via', 'usd', 'mode', 'max_loss_pct', 'depth', 'budget', 'cash', 'paid', 'started', 'lots', 'route', 'id', 'stream')
    for o in L:
        d = o.get('data') or {}
        if o['kind'] == 'sleeve' and d.get('op') == 'mod_set': continue
        AL.append(home, o['kind'], {k: v for k, v in d.items() if k in keep} if o['kind'] == 'sleeve' else d, acct=o.get('acct'), t=o['t'])


def h_journal():
    """S2E-R2: a start on lost or older books ends as living through the acts, or safer; an act that lowers real money is never undone by it"""
    import auditlog as AL; hb = lambda x, n0: len([o for o in x.orders_[n0:] if o['side'] == 'BUY' and str(o['cid']).startswith('blha')])
    # the checker's v13: to shadow and back (approved), and later off, paused, or paused by the loop or the authority; the emergency sale and "sell all" the same
    later = dict(off=lambda b, LB: b.set_harvest(mode='off'), paused=lambda b, LB: b.set_harvest(mode='paused'), loop=lambda b, LB: b.auto_pause('loop', 'לא מחזיק'), authority=lambda b, LB: b.auto_pause('authority', 'לא מחזיק'), sell_all=lambda b, LB: b.hv_sell_all('מכור'), shadow=lambda b, LB: b.module_shadow('harvest', 'מבחן'), less=lambda b, LB: b.set_harvest(budget=120.)); res = {}
    for case in ('older', 'lost'):
        for nm, act in later.items():
            LB, sim, x, b, pl = _jrig(); old = _jbooks(b); b.module_shadow('harvest', 'מבחן'); run(b, sim, 3, 30., pl); q = b.hv_owner_real(mode='real', budget=200., confirm=LB.HV_CONFIRM); run(b, sim, 3, 30., pl); r = act(b, LB); by = [(o['data'].get('by'), o['data'].get('mode')) for o in AL.entries(b.home, kinds=('sleeve',))][-1]; b.save(); lived = {k: v for k, v in _jsig(b).items() if k not in ('sw', 'share', 'lab')}
            b2 = _jback(b, sim, x, LB, old if case == 'older' else None); s = {k: v for k, v in _jsig(b2).items() if k in lived}; n0 = len(x.orders_); run(b2, sim, 100, 60., pl) if case == 'older' else None
            res[case, nm] = dict(ok=bool(q.get('ok') and r.get('ok')), same=lived == s, diff={k: (lived[k], s[k]) for k in lived if lived[k] != s[k]}, mode=s['mode'], buys=hb(x, n0) if nm != 'less' else 0, by=by)
    # the owner session's decision on S2E-E2 and S2E-E7 (FINE, second round): with no books at all a harvest whose last line says 'real' waits paused, in shadow, for his own request; its budget and its cash are the line's
    q = res['lost', 'less']; q['same'] = q['diff'] == dict(mode=('real', 'paused'), ok=(True, False), keep=(None, 'mod'), off=({m: None for m in LB.MODULES}, dict({m: None for m in LB.MODULES}, harvest='shadow')))
    check('J1. (the checker\'s v13) the harvest to shadow, back in real money with his approval, and later switched off, paused (by him, by the loop, by the authority), sold, moved to shadow or cut: a start on books older than all of it, and one with no books, ends as living through it (with no books real money waits for him: paused); not one buy of it leaves',
          all(v['ok'] and v['same'] and v['buys'] == 0 for v in res.values()) and all((v['mode'] != 'real') == (k != ('older', 'less')) for k, v in res.items()) and res['older', 'loop']['by'] == ('loop', 'paused') and res['older', 'authority']['by'] == ('authority', 'paused') and res['older', 'off']['by'][0] == 'owner', {k: v for k, v in res.items() if not v['ok'] or not v['same'] or v['buys']} or res)
    # v14: the books are lost after "off", and one click turns the account to real money
    LB, sim, x, b, pl = _jrig(w=.5); b.module_shadow('harvest', 'מבחן'); run(b, sim, 3, 30., pl); b.hv_owner_real(mode='real', budget=200., confirm=LB.HV_CONFIRM); run(b, sim, 3, 30., pl); b.set_harvest(mode='off'); run(b, sim, 100, 60., pl)
    b2 = _jback(b, sim, x, LB); m0 = b2._hv()['mode']; n0 = len(x.orders_); r = b2.set_mode('live', confirm=LB.CONFIRM); run(b2, sim, 200, 60., pl)
    check('J2. (the checker\'s v14) the harvest was switched off and the books were lost: his one click that turns the account to real money turns on the account, not the harvest: it stays off and sends no buy', r.get('ok') and m0 == 'off' and b2._hv()['mode'] == 'off' and b2.hv_value(sim.mid()) == 0. and hb(x, n0) == 0, (r.get('ok'), m0, b2._hv()['mode'], hb(x, n0)))
    # v15: no module move at all in the journal; the click is newer than the books. And the resting buy that the older books know is cancelled
    out = {}
    for nm in ('off', 'paused', 'loop', 'authority'):
        LB, sim, x, b, pl = _jrig(); run(b, sim, 30, 60., pl); rest = [r_['cid'] for r_ in b._mod_buys('harvest')]; old = _jbooks(b); b.venue.cancel = lambda *a, **k: (_ for _ in ()).throw(LB.CX.CexError('mock')); later[nm](b, LB); b2 = _jback(b, sim, x, LB, old); m0 = b2._hv()['mode']; run(b2, sim, 3, 30., pl); open_ = [o['cid'] for o in b2.venue.open_orders() if str(o['cid']).startswith('blha') and str(o.get('side')).lower() == 'buy']; n0 = len(x.orders_); run(b2, sim, 100, 60., pl); out[nm] = (m0, len(rest), len(open_), hb(x, n0))
    check('J3. (the checker\'s v15) with no move of a module in the journal at all, a harvest that was switched off or paused after the books were written stays so; the resting buy that the books still have is cancelled at the first steps, also when the exchange did not take the first cancel', all(v[0] != 'real' and v[2] == 0 and v[3] == 0 for v in out.values()) and any(v[1] for v in out.values()), out)
    # the journal of the build before: its last word on the harvest is "real", and that build did not write a pause
    old_ = {}
    for case in ('older', 'lost'):
        LB, sim, x, b, pl = _jrig(); old = _jbooks(b); b.module_shadow('harvest', 'מבחן'); run(b, sim, 3, 30., pl); b.hv_owner_real(mode='real', budget=200., confirm=LB.HV_CONFIRM); run(b, sim, 3, 30., pl); b.set_harvest(mode='paused'); _jold(b.home)
        b2 = _jback(b, sim, x, LB, old if case == 'older' else None); s = _jsig(b2); row = next(r for r in b2.modules_view()['rows'] if r['module'] == 'harvest'); v0 = b2.hv_value(sim.mid()); n0 = len(x.orders_); rel = b2.hv_release_cash(); live_ = b2.set_mode('live', confirm=LB.CONFIRM) if case == 'lost' else None; run(b2, sim, 200, 60., pl); old_[case] = (s['mode'], s['keep'], s['ok'], round(v0, 2), round(b2.hv_value(sim.mid()), 2), hb(x, n0), rel.get('code'), row['doubt'])
    r1 = b2.hv_owner_real(mode='real', budget=200., confirm=LB.HV_CONFIRM)
    check('J4. a journal that the build before wrote, whose last line is the return to real money, does not prove that nothing came after it: the harvest comes back paused with its cash held, no consent is made up (books with none have none), the page says why and how he turns it on, the cash does not go to the core without his approved release, and his own request brings it back',
          all(v[0] == 'paused' and v[1] == 'mod' and v[3] == v[4] == 200. and v[5] == 0 and v[6] == 'hv_cash_held' and 'גרסה קודמת' in v[7] and 'החזר לכסף אמיתי' in v[7] for v in old_.values()) and old_['lost'][2] is False and r1['ok'] and b2._hv()['mode'] == 'real', (old_, r1.get('error')))
    # the consent is the line's, never the replay's
    LB, sim, x, b, pl = _jrig(); old = json.loads(_jbooks(b)); old['harvest'].update(mode='off', confirmed=False); b._ctl_op(op='mod_set', sleeve='harvest', by='owner', j=LB.MOD_J, **dict(b._mod_facts('harvest'), consent=False)); b2 = _jback(b, sim, x, LB, json.dumps(old)); s1 = _jsig(b2)
    LB, sim, x, b, pl = _jrig(); old = json.loads(_jbooks(b)); old['harvest'].update(mode='off', confirmed=False); b.set_harvest(mode='paused'); b.set_harvest(mode='real', confirm=LB.HV_CONFIRM); b2 = _jback(b, sim, x, LB, json.dumps(old)); s2 = _jsig(b2)
    check('J5. a last line that says real money with no consent in it does not start the harvest, and gives it no consent; one that has it does, as his click did', s1['mode'] == 'paused' and s1['keep'] == 'mod' and not s1['ok'] and s2['mode'] == 'real' and s2['ok'] and s2['budget'] == 200., (s1, s2))
    # the other modules: each act alone, and in both orders
    acts = dict(sw_on=lambda b, LB: b.set_swing(True, CLK), sw_off=lambda b, LB: b.set_swing(False), cons=lambda b, LB: b.set_core_mode('conservative'), v7=lambda b, LB: b.set_core_mode('v7'), lab_off=lambda b, LB: b.set_risk(lab_rules=[]), lab_less=lambda b, LB: b.set_risk(lab_trial_share=.05),
                bid_sh=lambda b, LB: b.module_shadow('bid', 'מבחן'), bid_re=lambda b, LB: b.module_real('bid'), sw_sh=lambda b, LB: b.module_shadow('swing', 'מבחן'), sw_re=lambda b, LB: b.module_real('swing'), lab_sh=lambda b, LB: b.module_shadow('lab', 'מבחן'), lab_re=lambda b, LB: b.module_real('lab'), core_sh=lambda b, LB: b.module_shadow('core', 'מבחן'), core_re=lambda b, LB: b.module_real('core')); M = {}
    for seq in (('sw_on',), ('sw_on', 'sw_off'), ('sw_off', 'sw_on'), ('sw_sh', 'sw_re', 'sw_off'), ('sw_on', 'sw_sh', 'sw_re'), ('cons',), ('cons', 'v7'), ('core_sh', 'cons', 'core_re'), ('cons', 'core_sh'), ('lab_off',), ('lab_less',), ('lab_sh', 'lab_re', 'lab_off'), ('bid_sh', 'bid_re'), ('bid_sh', 'bid_re', 'bid_sh')):
        for case in ('older', 'lost'):
            LB, sim, x, b, pl = _jrig(); b.st['swing_ok'] = dict(on='sw_on' not in seq, t='x'); b.save(); old = _jbooks(b); rs = [bool(acts[a](b, LB).get('ok')) for a in seq]; lived = _jsig(b); b2 = _jback(b, sim, x, LB, old if case == 'older' else None); s = _jsig(b2); keys = {'sw': ('sw',), 'co': ('core',), 'ca': ('core',), 'v7': ('core',), 'la': ('lab', 'share'), 'bi': ()}[seq[0][:2]] + ('off',); M[case, '+'.join(seq)] = (all(rs), {k: (lived[k], s[k]) for k in keys if lived[k] != s[k]}, b2.cfg_back if hasattr(b2, 'cfg_back') else None)
    check('J6. the swing\'s approval, the core\'s mode, the laboratory\'s rules and share and the range buy, in every order of the acts: a start on older books and one with no books end as living through them; the laboratory\'s rules that were taken away are given to the engine to be written in the settings', all(v[0] and not v[1] for v in M.values()) and M['older', 'lab_off'][2] == dict(lab_rules=[]) and M['older', 'lab_less'][2] == dict(lab_trial_share=.05) and "ACM.save_settings(n_,x_)" in src('engine.py'), {k: v for k, v in M.items() if not v[0] or v[1]} or M)
    # a rule of the laboratory that is not in the settings is not added from the journal
    LB, sim, x, b, pl = _jrig(); old = _jbooks(b); b.set_risk(lab_rules=[SE.LAB, 'other'], confirm=CLK); b2 = _jback(b, sim, x, LB, old); l1 = list(b2.cfg['lab_rules']); L = AL.entries(b.home, kinds=('sleeve',)); has = L[-1]['data'].get('rules')
    check('J7. a rule that the journal has and the account\'s settings do not is not added by a start: the settings file can be newer than the line', l1 == [SE.LAB] and has == [SE.LAB, 'other'], (l1, has))
    # an experiment (a separate account): started, its first equity, stopped by him, by its loss cap, by the harm monitor
    E_ = {}
    for nm in ('start', 'traded', 'stop', 'cap', 'harm'):
        for case in ('older', 'lost'):
            LB, sim, x, b, pl = _jrig(budget=0.); b.name = 'main2'; old = _jbooks(b); ok = b.set_experiment('f1', 100., 20., CLK)
            if nm != 'start': b.plan = dict(pl() if callable(pl) else pl, experiment=dict(id='f1', target=.5, day='d1')); b._experiment_target(1000.)
            if nm == 'stop': b.stop_experiment('עצרת מהדף')
            if nm == 'cap': b._experiment_target(970.)
            if nm == 'harm': b.stop_experiment('הורד', by='owner')
            lived = _jsig(b); L = [json.loads(l) for l in open(AL.jpath(b.home), encoding='utf-8')]; b.name = 'main'; os.remove(AL.jpath(b.home)); AL._TAIL.clear(); [AL.append(b.home, o['kind'], o['data'], acct='main', t=o['t']) for o in L]; b2 = _jback(b, sim, x, LB, old if case == 'older' else None); s = _jsig(b2); E_[case, nm] = (ok.get('ok'), lived['core'], lived['ex'], {k: (lived[k], s[k]) for k in ('core', 'ex') if lived[k] != s[k]})
    check('J8. an experiment: its start, the equity that its loss is counted from, his stop and its loss cap are read back from the journal: a start on older books does not start it again and does not forget what it lost', all(v[0] and not v[3] for v in E_.values()) and E_['older', 'traded'][2][:2] == ('on', 1000.) and E_['older', 'cap'][2][0] == 'off', E_)
    # an earlier build's return of the core and of the swing
    LB, sim, x, b, pl = _jrig(); b.st['swing_ok'] = dict(on=True, t='x'); b.st['experiment'] = dict(id='f1', budget_usd=100., loss_cap_pct=20., state='on', start_equity=1000.); b.st['core_mode'] = 'experiment'; b.save(); old = _jbooks(b)
    for m in ('core', 'swing', 'bid', 'lab'): b.module_shadow(m, 'מבחן'); b.module_real(m)
    _jold(b.home); b2 = _jback(b, sim, x, LB, old); s = _jsig(b2); said = str(b2.st['events'][-3:])
    check('J9. the same for the other four: the move back that he approved is done, and what that build did not write is not taken as granted: the swing\'s approval is off until he gives it again, an experiment is ended, and the start says so; nothing is left of the exit order that the core\'s move to shadow gave', not any(s['off'].values()) and b2.st['core'].get('pending') and not b2.st['core'].get('owner_down') and s['sw'] is False and s['ex'][0] == 'off' and 'האישור שלה כבוי' in said and 'הניסוי שלה נעצר' in said, (s, said[-600:]))
    # his stop of a sleeve, the emergency sale, and the bot's own release of a paused harvest's cash
    Z = {}
    for nm in ('stop', 'liquidate', 'release'):
        LB, sim, x, b, pl = _jrig(enforce=dict(sleeve_ctl='shadow')); old = _jbooks(b)
        if nm == 'stop': r = b.stop_sleeve('harvest')
        elif nm == 'liquidate': r = b.liquidate('מכור הכול')
        else: r = b.set_harvest(mode='paused'); run(b, sim, 90, 60., pl)
        lived = _jsig(b); b2 = _jback(b, sim, x, LB, old, enforce=dict(sleeve_ctl='shadow')); run(b2, sim, 4, 30., pl); s = _jsig(b2); run(b2, sim, 60, 60., pl); s2 = _jsig(b2); Z[nm] = (bool(r.get('ok')), {k: (lived[k], s[k]) for k in ('mode', 'budget', 'cash', 'keep') if lived[k] != s[k]}, s2['mode'], s2['cash'])
    check('J10. his stop of the harvest, the emergency sale and the hourly release of a paused harvest\'s cash: the same after a start on older books, and the cash moves once', all(v[0] and not v[1] and v[2] != 'real' for v in Z.values()) and Z['release'][3] == 0., Z)


def h_first():
    """S2E-R2: every change of a module's mode or budget has its line, and the line is written before the change"""
    import auditlog as AL
    def one(nm, act, look, prep=None, budget=200., name=None):
        LB, sim, x, b, pl = _jrig(budget=budget, enforce=dict(sleeve_ctl='shadow'))
        if name: b.name = name
        if prep: prep(b, LB, sim, pl)
        a0 = look(b); seen = []; f = b._ctl_op; cancels = []; c0 = b._cancel; b._cancel = lambda *a, **k: (cancels.append(len(seen)), c0(*a, **k))[1]
        def spy(**d): seen.append((look(b), d)); return f(**d)
        b._ctl_op = spy; r = act(b, LB); return nm, bool((r or {}).get('ok', True)), a0, [s for s, _ in seen][:1], look(b), [d.get('by') for _, d in seen], [d.get('op') for _, d in seen], sum(1 for c in cancels if c == 0)
    hm = lambda b: (b._hv()['mode'], round(float((b._hv().get('real') or {}).get('budget_in') or 0.), 2)); disk = lambda b: round(float(json.loads(_jbooks(b))['harvest']['real']['budget_in']), 2); sh = lambda b, LB, sim, pl: b.module_shadow('harvest', 'מבחן'); lab = lambda b: (list(b.cfg.get('lab_rules') or []),); ex = lambda b: (b.st.get('core_mode', 'v7'), (b.st.get('experiment') or {}).get('state')); sw = lambda b: bool((b.st.get('swing_ok') or {}).get('on')); mod = lambda s: lambda b: b._mod(s).get('state'); exp = lambda b, LB, sim, pl: (b.set_experiment('f1', 100., 20., CLK), b.st['experiment'].update(start_equity=1000.), setattr(b, 'plan', dict(pl() if callable(pl) else pl, experiment=dict(id='f1', target=.5, day='d1'))))
    T = [one('harvest off', lambda b, LB: b.set_harvest(mode='off'), hm), one('harvest paused', lambda b, LB: b.set_harvest(mode='paused'), hm), one('harvest budget', lambda b, LB: b.set_harvest(budget=150.), disk), one('harvest real', lambda b, LB: b.set_harvest(mode='real', confirm=LB.HV_CONFIRM), hm, lambda b, LB, sim, pl: b.set_harvest(mode='paused')),
         one('harvest pause of the loop', lambda b, LB: b.auto_pause('loop', 'x'), hm), one('harvest pause of the authority', lambda b, LB: b.auto_pause('authority', 'x'), hm), one('harvest raise of the ladder', lambda b, LB: b.auto_raise('loop', 'x', budget=155.), disk, lambda b, LB, sim, pl: (b.cfg.setdefault('enforce', {}).update(raise_by_owner='off'), b.set_harvest(budget=150.))),
         one('harvest sell all', lambda b, LB: b.hv_sell_all('מכור'), hm), one('harvest release', lambda b, LB: b.hv_release_cash(50.), hm), one('harvest move', lambda b, LB: b.hv_move_release(80.), lambda b: bool(b._hv().get('rel')) or hm(b), sh), one('harvest back', lambda b, LB: b.hv_owner_real(mode='real', budget=200., confirm=LB.HV_CONFIRM), hm, sh), one('emergency sale', lambda b, LB: b.liquidate('מכור הכול'), hm), one('harvest stop', lambda b, LB: b.stop_sleeve('harvest'), hm),
         one('core mode', lambda b, LB: b.set_core_mode('conservative'), ex), one('swing on', lambda b, LB: b.set_swing(True, CLK), sw, lambda b, LB, sim, pl: b.set_swing(False)), one('swing off', lambda b, LB: b.set_swing(False), sw, lambda b, LB, sim, pl: b.set_swing(True, CLK)), one('lab', lambda b, LB: b.set_risk(lab_rules=[]), lab),
         one('experiment', lambda b, LB: b.set_experiment('f1', 100., 20., CLK), ex, name='main2'), one('experiment stop', lambda b, LB: b.stop_experiment(), ex, exp, name='main2'), one('experiment cap', lambda b, LB: (b._experiment_target(900.), dict(ok=True))[1], ex, exp, name='main2')] + [one(f'{s} to shadow', lambda b, LB, s=s: b.module_shadow(s, 'x'), mod(s)) for s in ('core', 'bid', 'harvest', 'swing', 'lab')] + [one(f'{s} back', lambda b, LB, s=s: b.module_real(s), mod(s), lambda b, LB, sim, pl, s=s: b.module_shadow(s, 'x')) for s in ('core', 'bid', 'swing', 'lab')]
    bad = [t for t in T if not (t[1] and t[2] != t[4] and t[3] and t[3][0] == t[2] and (t[7] == 0 or t[0] == 'emergency sale'))]          # (the emergency sale stops the account and cancels first: that act has its own line)
    who = {t[0]: (t[5] or [None])[0] for t in T}
    check('J11. each of the acts that change a module\'s mode or budget writes its line in the audit journal before the change (a budget: before it is saved), and before the first cancel, with who did it', not bad and who['harvest pause of the loop'] == 'loop' and who['harvest pause of the authority'] == 'authority' and who['harvest release'] == 'bot' and who['harvest move'] == 'governance' and who['harvest off'] == 'owner' and who['experiment cap'] == 'bot', (bad, who))
    # a request that is refused writes nothing; one that raises in the middle ends in the journal as it ended
    LB, sim, x, b, pl = _jrig(); n = lambda: len(AL.entries(b.home, kinds=('sleeve',))); n0 = n(); r1 = b.set_harvest(mode='real', budget='x'); r2 = b.set_harvest(budget=1e9); r3 = b.set_core_mode('nothing'); r4 = b.set_swing(True, None); n1 = n(); old = _jbooks(b); f = b._event; b._event = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('mock'))
    try: b.set_harvest(mode='paused'); boom = False
    except RuntimeError: boom = True
    b._event = f; m0 = b._hv()['mode']; b2 = _jback(b, sim, x, LB, old)
    check('J12. a request that is refused leaves no line; one that fails in the middle is undone, and the journal ends with what the harvest is', not any(r['ok'] for r in (r1, r2, r3, r4)) and n1 == n0 and boom and m0 == 'real' and b2._hv()['mode'] == 'real', (n0, n1, boom, m0, b2._hv()['mode']))


# ================================================================ G. the registry and the documents
def g_reg():
    import policy as PL, gapaudit as GA, consent as CN, promote as PM, livebot as LB
    R = PL.registry(); c = json.load(open(os.path.join(here, '..', 'config.example.json'), encoding='utf-8')); dv = c['_doc_V0.11']; en = c['enforce']
    want = dict(twins=('shadow', False), hv_move_cash=('shadow', False), demote_by_owner=('shadow', False), raise_by_owner=('on', True))          # S2E fix round: raise_by_owner ships 'on' (the owner's decision: it withholds only automatic raises)
    check('G1. the four switches and the buttons\' switch: declared at the shipped defaults, in config.example.json, explained there twice; the twins have no "on" to turn on', all(R['enforce.' + k]['default'] == v == en[k] and bool(R['enforce.' + k]['deny']) == d and 'enforce.' + k in dv and k in en['_doc'] for k, (v, d) in want.items()) and R['enforce.twins']['values'] == ('off', 'shadow') and R['live.safety.module_moves']['default'] is True and c['live']['safety']['module_moves'] is True and 'live.safety.module_moves' in dv, {k: R['enforce.' + k]['default'] for k in want})
    L = PL.loosens; check('G2. which way raises risk: demote_by_owner to on (and only that way); for the others lowering the mechanism', L('enforce.demote_by_owner', 'shadow', 'on') and L('enforce.demote_by_owner', 'off', 'on') and not L('enforce.demote_by_owner', 'on', 'off') and not L('enforce.demote_by_owner', 'off', 'shadow') and L('enforce.hv_move_cash', 'on', 'shadow') and not L('enforce.hv_move_cash', 'shadow', 'on') and L('enforce.raise_by_owner', 'on', 'off') and all(PL.has_direction('enforce.' + k) for k in want if k != 'twins'), None)
    p = [k for k in PL.PARAMS if k.startswith('twin.')]; check('G3. the numbers of the layer are declared, marked as not calibrated, and those of P0-C1 are its registered ones', len(p) == 8 and all('param.' + k in PL.uncalibrated() for k in p) and (PL.param('twin.daily_bp'), PL.param('twin.day_share'), PL.param('twin.te_pts'), PL.param('twin.days'), PL.param('twin.plan_sd_bp')) == (5., .95, .5, 90, 5.) and 'params.twin' in dv, p)
    codes_ = ('module_shadow', 'hv_cash_held', 'hv_move_cash_would', 'demote_wait', 'demote_auto', 'raise_wait', 'raise_auto'); check('G4. every new code is in the gap registry, and the four approvals are declared (no typing, none of them critical: a raise has its 24 hours)', all(k in GA.GATES for k in codes_) and all(k in CN.KINDS and not CN.KINDS[k][2] and CN.KINDS[k][3] is None for k in ('module_shadow', 'module_real', 'hv_release', 'proposal_answer')), None)
    kl = re.sub(r'\s+', ' ', open(os.path.join(here, '..', 'KNOWN_LIMITS.txt'), encoding='utf-8').read()); d_ = {k: R['enforce.' + k]['default'] for k in want}
    check('G6. the documents say what happens by itself by the shipped values of the switches: KNOWN_LIMITS, the text of the settings file and the declaration; no text says that nothing moves by itself', all(f'enforce.{k} על {d_[k]}' in kl for k in ('raise_by_owner', 'demote_by_owner')) and 'proposals.py' in kl and 'hv_move_cash, והוא בצל' in kl.replace('enforce.', '') and 'demote_by_owner (shadow) and raise_by_owner (on)' in en['_doc'] and 'on (ברירת המחדל' in dv['enforce.raise_by_owner']
          and 'בצל (ברירת המחדל)' in dv['enforce.demote_by_owner'] and 'מתבצעות לבד' in kl and "by the owner's decision: raise_by_owner" in en['_doc'], [x for x in ('enforce.raise_by_owner על on', 'enforce.demote_by_owner על shadow') if x not in kl])
    t = src('twins.py') + src('proposals.py'); no_net = not re.search(r'^\s*(import|from)\s+[^\n]*\b(urllib|http|socket|requests|cexapi|websockets)\b', t, re.M); check('G5. the new files have no network code and send no order', no_net and '.place(' not in t and '_send(' not in t, None)


sect('equivalence', a_equiv)
sect('core', b_core)
sect('sleeves', b_sleeves)
sect('faults', b_faults)
sect('replay', b_replay)
sect('dust', b_dust)
sect('no exchange', b_noex)
sect('refusals', b_refuse)
sect('random', b_random)
sect('cash', c_cash)
sect('cash paths', c_paths)
sect('fidelity', d_fidelity)
sect('isolated', d_isolated)
sect('anchors', d_anchor)
sect('counter', d_counter)
sect('verdict', d_verdict)
sect('export', d_export)
sect('automatic', e_auto)
sect('routes', e_routes)
sect('list', e_list)
sect('table', e_table)
sect('authority', e_auth)
sect('lessons', e_lessons)
sect('governance', f_gov)
sect('harvest', f_harvest)
sect('answers', f_answers)
sect('view', f_view)
sect('waits', f_waits)
sect('lower', f_lower)
sect('missing', f_missing)
sect('raise', f_raise)
sect('ai off', f_aioff)
sect('plan', f_plan)
sect('lead: champion', h_champion)
sect('lead: ai', h_ai)
sect('direction', h_dir)
sect('journal', h_journal)
sect('journal first', h_first)
sect('registry', g_reg)
SC.cleanup()
try:
    from eng993 import HOMES
    for h_ in HOMES: shutil.rmtree(h_, ignore_errors=True)
except Exception: pass
print('FAILED:', len(FAILED), flush=True)
sys.exit(1 if FAILED else 0)
