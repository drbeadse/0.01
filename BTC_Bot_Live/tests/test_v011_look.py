"""V0.11, the last independent look before the merge: its two findings in the money path. T = MONEY-1: a take-profit of the harvest whose fill the exchange tells late is not taken for bitcoin that was counted
twice (live.safety.hv_autofix_confirm); O = MONEY-2: after a start on an older copy of the books, the bot's own order that those books do not have is counted, cancelled and booked, and nothing goes out twice
(live.safety.own_rest_counts). A simulated exchange, synthetic prices and amounts, no internet, no keys, no real orders. Each section stands alone."""
import os, sys, random, traceback
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
os.environ.update(BOT_NO_CONTINUE='1', BOT_CEX_PUBLIC='http://127.0.0.1:9/none'); os.environ['BOT_HALT_MODE'] = 'warn'
os.fsync = lambda fd: None                      # thousands of state writes; the durability itself is stage 0's test
import s2c_scen as SC, s2e_scen as SE
FAILED = []


def check(name, ok, info=None):
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else ' ' + str(info)[:1500]), flush=True)
    if not ok: FAILED.append(name)


def sect(name, fn):
    try: fn()
    except Exception: check(name + ' (ran without an error)', False, traceback.format_exc()[-1800:])
    finally: SC.cleanup()


def told(b, sim):
    """what the bot says from now on: (seconds, kind, text)"""
    L = []; e0 = b._event; b._event = lambda k, t, *a, **kw: (L.append((round(sim.t - sim.t0), k, str(t))), e0(k, t, *a, **kw))[1]; b.log = lambda *a: None; return L


CORE = dict(sleeves=dict(core=True, bid=False, swing=False, lab=False))


# ================================================================ T. the take-profit that is told late
def tp(late, sd=0, safety=None, twice=0., hold=True, hm='warn', n=40):
    """core 0.02 and one harvest lot of 0.002 with its sell at the exchange; the price reaches it and its record says so `late` seconds later. twice: the core's books hold the lot too (the fault that the
    correction is for), and no price reaches the lot"""
    LB, sim, x = SC.world(100 + sd, usd=4000., btc=0., vol=.6 if not twice else .05); m = sim.mid(); core = .02; x.btc = core + (0. if twice else .002); T = round(core * m / 5000., 3); rng = random.Random(sd); S = dict(kill_switch=False, **(safety or {}))
    b = SC.bot(LB, sim, x, cfg=CORE, safety=S, enforce={}, halt_mode=hm); q = core if not twice else core - .002; b.st['core'].update(btc=q, target=T, day=SE._day(0), pending=False)
    SC.ladder(b, sim, budget=300., lots=[(.002, m * .995, m * (1.004 if not twice else 1.09))]); L = told(b, sim); pl = dict(twin=SC.twin(T, SE._day(0), sim), harvest=dict(SC.HV_PLAN, gate=False), lab=[])
    if not hold: h0 = x.balances; x.balances = lambda a: (lambda d: dict(d, BTC=dict(d['BTC'], balanceOnHold='0.00000000')))(h0(a))
    for _ in range(3): SC.step(b, sim, dt=10., plan=pl)
    if twice: b.st['core']['btc'] = core
    else: x.p_open_late = 1.; x.late_max_s = late; x.rng.uniform = lambda a, b_: float(late); sim.advance(rng.uniform(0., 10.)); sim.shift(60)
    for _ in range(n): SC.step(b, sim, dt=10., plan=pl)
    return dict(fix=any('ספרי הליבה תוקנו' in t[2] for t in L), gap=round(x.btc - b._books_btc(), 8), warn=sorted(b.st.get('warnings') or {}), halts=sorted(h['kind'] for h in b.st['halts']), lots=len(b._hv()['real']['lots']), core=round(b.st['core']['btc'], 8))


def t_late():
    R = {(l, s): tp(l, s) for l in (12, 18, 28) for s in range(4)}; bad = {k: v for k, v in R.items() if v['fix'] or v['gap'] or v['warn'] or v['halts'] or v['lots']}
    check('T1. a take-profit whose fill is told 12, 18 or 28 seconds late, in 12 runs: the core\'s books stay whole, the lot is closed, no warning and no stop', not bad, bad)
    # (the newer rule off: own_fill_book waits for the same fill in another way, and hid a rule that was broken on purpose)
    OFF = dict(own_fill_book=False); R = {(l, s): tp(l, s, safety=OFF) for l in (28, 45, 70) for s in range(2)}; bad = {k: v for k, v in R.items() if v['fix'] or v['gap'] or v['warn'] or v['halts'] or v['lots']}
    check('T7. live.safety.own_fill_book off, the fill told 28 to 70 seconds late: the order still stands open in the list and nothing is locked for it, so the comparison waits: no warning', not bad, bad)
    r = tp(28, 1, hm='stop'); check('T2. the same in the mode that stops: nothing stops', not r['fix'] and not r['halts'] and r['gap'] == 0., r)
    r = tp(0, 1, twice=1.); check('T3. bitcoin that the core\'s books and the harvest\'s both hold is still corrected: the lot\'s own sell rests at the exchange, which keeps that bitcoin locked', r['fix'] and r['gap'] == 0. and r['core'] == .018 and r['lots'] == 1, r)
    r = tp(0, 1, twice=1., hold=False); check('T4. the same picture, but the exchange shows nothing locked: no proof that the lot is there, so the books are not touched and the ordinary comparison tells the owner', not r['fix'] and r['core'] == .02 and r['warn'] == ['balance'], r)
    LB, sim, x = SC.world(3, usd=4000., btc=.02, vol=.05); b = SC.bot(LB, sim, x, cfg=CORE, safety={}, enforce={}); bal = dict(BTC=dict(total=.02, hold=.002), USD=dict(total=4000., hold=0.)); t = b.clock(); O = b.st['orders']; f = lambda **k: (O.clear(), O.update(a=dict(dict(cid='a', side='sell', qty=.002, filled=0., final=False, status='open', type='Limit'), **k)), b._hv_there(bal))[2]
    r = dict(rests=f(), none=(O.clear(), b._hv_there(bal))[1], more=f(qty=.004), part=f(qty=.004, filled=.002), ended=f(final=True, status='cancelled', final_t=t), read=f(final=True, status='cancelled', final_t=t, settled=True), lost=f(final=True, status='lost', lost=True), stop=f(qty=.01, type='Stop Limit'), buy=f(qty=.01, side='buy')); O.clear()
    check('T6. what can explain bitcoin that is missing: a resting sell that is not locked, a sale that ended a moment ago with a rest, a lost one; not a sale that was read after its time, a stop or a buy', r == dict(rests=True, none=True, more=False, part=True, ended=False, read=True, lost=False, stop=True, buy=True), r)
    r = [tp(22, s, safety=dict(hv_autofix_confirm=False)) for s in range(3)]; check('T5. live.safety.hv_autofix_confirm off: as before (the books of the core are cut by a take-profit that is told late)', any(v['fix'] and v['gap'] for v in r), r)


# ================================================================ O. the order that the books do not have
def older(side='sell', how='state.json.1', own=.02, part=0., safety=None, fill=None, steps=400, age=0., move=None, fake=None, mute=False, pre='co', keep=False, target=None, shift=None, away=0):
    """V7 leaves (or enters): its order rests at the exchange, and the start reads books from before it. part: so much of it had filled; fill: the price reaches it so many seconds after the start; age: the books are
    so much older; mute: the exchange never confirms a cancel; away: the price moves so far from the order first; pre: the letters of the order's sleeve; keep: return the bot too"""
    LB, sim, x = SC.world(5, usd=4000., btc=0., vol=.05); m = sim.mid(); core = .02; x.btc = core + own; T = round(core * m / (4000. + (core + own) * m), 3)
    mk = lambda home=None: SC.bot(LB, sim, x, home=home, cfg=CORE, safety=dict(kill_switch=False, **(safety or {})), enforce={}, halt_mode='warn')
    b = mk(); b.log = lambda *a: None; b.st['core'].update(btc=core, target=T, day=SE._day(0), pending=False); b.st['manual'].update(lot=own, keep=own); b.save(); P = dict(t=T, d=0)
    pl = lambda: dict(twin=SC.twin(P['t'], SE._day(P['d']), sim), harvest=dict(SC.HV_PLAN, gate=False), lab=[])
    for _ in range(8): SC.step(b, sim, dt=10., plan=pl())
    old = open(f'{b.dir}/state.json', encoding='utf-8').read()
    if age: sim.advance(age); x.settle()
    P.update(t=(0. if side == 'sell' else .45) if target is None else target, d=1); n = 0
    while not x.orders_ and n < 30: SC.step(b, sim, dt=5., plan=pl()); n += 1
    o1 = x.orders_[0]; want = o1['qty']
    if part: x._fill(o1, round(part * want, 8), float(o1['price']))
    if pre != 'co': c = o1['cid']; x.by_cid[c].remove(o1); o1['cid'] = 'bl' + pre + c[4:]; x.by_cid[o1['cid']] = [o1]
    for f in os.listdir(b.dir):
        if f.startswith('state') and os.path.isfile(f'{b.dir}/{f}'): os.remove(f'{b.dir}/{f}')
    if how == 'state.json.1': open(f'{b.dir}/state.json', 'w').write('{"mode": "li'); open(f'{b.dir}/state.json.1', 'w', encoding='utf-8').write(old)
    else: open(f'{b.dir}/state.json', 'w', encoding='utf-8').write(old)
    sim.advance(40.); x.settle(); b = mk(b.home); L = told(b, sim); t0 = sim.t
    if mute: x.cancel = lambda cid, oid=None: {}
    up = 100 if side == 'sell' else -100
    if away: sim.shift(-away * up / 100)
    if shift is None and fill is None: shift = 30.
    for _ in range(steps):
        if fill is not None and sim.t - t0 >= fill: sim.shift(up); fill = None
        if shift is not None and sim.t - t0 >= shift: sim.shift(up); shift = None
        SC.step(b, sim, dt=10., plan=pl())
    S = {o['cid']: o['true'] for o in x.orders_ if o['side'] == side.upper()}; new = [o for o in x.orders_ if o['t'] > t0]
    r = dict(want=want, done=round(sum(S.values()), 8), gap=round(x.btc - b._books_btc(), 8), core=round(b.st['core']['btc'], 8), manual=round(b.st['manual'].get('lot') or 0., 8), first=(o1['status'], round(o1['true'], 8)), n=len(new), at=round(new[0]['t'] - t0) if new else None, warn=sorted(b.st.get('warnings') or {}), told=[t for t in L if t[1] in ('external', 'skip', 'warn', 'fix', 'cancel')])
    return (r, b, sim, x, pl, o1) if keep else r


once = lambda r, side: abs(r['done'] - r['want']) <= 2e-5 and r['gap'] == 0. and not r['warn'] and (side == 'buy' or r['core'] == 0.)


def o_once():
    R = {(s, h, o): older(s, h, o) for s in ('sell', 'buy') for h in ('state.json.1', 'older state.json') for o in (.02, 0.)}; bad = {k: v for k, v in R.items() if not once(v, k[0]) or v['manual'] != k[2] or v['first'][0] != 'CANCELLED'}
    check('O1. an exit and a buy of V7 that the books read at the start do not have (from state.json.1 and from an older state.json, with and without bitcoin of the owner): the order is cancelled, its sleeve decides again when its end is known, and in all exactly what V7 decided goes out; the owner\'s own bitcoin and the books are right', not bad, bad)
    r = R[('sell', 'state.json.1', .02)]; check('O2. the exit does not wait for the fifteen minutes: the new order goes out within a minute, and he is told what was found', r['at'] is not None and r['at'] <= 60 and any(t[1] == 'external' and 'מבוטלת עכשיו' in t[2] for t in r['told']), (r['at'], r['told'][:4]))
    R = {(s, p): older(s, 'state.json.1', .02, part=p) for s in ('sell', 'buy') for p in (.4, .8)}; bad = {k: v for k, v in R.items() if not (abs(v['done'] - v['want']) <= 3e-4 and v['gap'] == 0. and v['manual'] == .02 and not v['warn'])}
    check('O3. the same when a part of it had filled: the part is in the books, and only the rest goes out again', not bad, bad)
    r = [older('sell', safety=dict(own_rest_counts=False)), older('buy', safety=dict(own_rest_counts=False))]; check('O4. live.safety.own_rest_counts off: as before (the exit and the buy go out twice)', all(v['done'] > 1.9 * v['want'] for v in r), [(v['done'], v['want']) for v in r])


def o_hold():
    # an order from long after the books, or of a sleeve whose orders are left alone: held as before, but counted
    r = older('sell', 'older state.json', .02, age=4000., fill=300.); check('O5. an exit sent long after the older books were written (it can be another copy\'s): it is left alone as before, but no second one goes out beside it; it fills five minutes later, and the fill is booked: sold once', once(r, 'sell') and r['manual'] == .02 and r['first'] == ('FILLED', r['want']) and r['n'] == 0, r)
    r = older('buy', 'older state.json', .02, age=4000., fill=300.); check('O6. the same for a buy', abs(r['done'] - r['want']) <= 2e-5 and r['gap'] == 0. and r['first'][0] == 'FILLED', r)
    r = older('sell', 'older state.json', .02, age=4000., shift=1500.); check('O7. the same exit that does not fill: after the fifteen minutes it is cancelled as before, and what V7 decided is sold then, once', once(r, 'sell') and r['manual'] == .02 and r['first'][0] == 'CANCELLED' and r['at'] >= 900, r)
    (r, b, sim, x, pl, o1) = older('sell', 'older state.json', .02, age=4000., steps=20, shift=9e9, away=300, keep=True); x.cancel(o1['cid']); [SC.step(b, sim, dt=10., plan=pl()) for _ in range(12)]; new = [o for o in x.orders_ if o is not o1]
    check('O8. the owner cancels it on the site, nothing filled: it is let go, and V7\'s exit goes out within two minutes', len(new) == 1 and new[0]['qty'] == r['want'] and not b.__dict__.get('_own_gone'), (len(new), b.__dict__.get('_own_gone')))
    (r, b, sim, x, pl, o1) = older('sell', 'older state.json', .02, age=4000., steps=20, shift=9e9, away=300, keep=True, safety=dict(own_fill_book=False)); x.cancel(o1['cid']); [SC.step(b, sim, dt=10., plan=pl()) for _ in range(12)]; new = [o for o in x.orders_ if o is not o1]
    check('O17. the same with live.safety.own_fill_book off: it is let go by its own rule, and V7\'s exit goes out within two minutes', len(new) == 1 and new[0]['qty'] == r['want'] and not b.__dict__.get('_own_gone') and not b.safe('own_fill_book', True), (len(new), b.__dict__.get('_own_gone')))
    r = older('buy', 'state.json.1', .02, pre='ha', fill=300., steps=200); check('O9. a buy of the harvest that rests there after such a start: no new buy goes out while it does, nothing is cancelled in the fifteen minutes, and its fill is booked', r['first'][0] == 'FILLED' and r['gap'] == 0. and all(t[1] != 'cancel' for t in r['told']), r)
    r = older('buy', 'state.json.1', .02, pre='ma', fill=600., steps=200); check('O10. his own order from the page is not cancelled: it goes on, and its fill is his', r['first'][0] == 'FILLED' and r['gap'] == 0. and r['manual'] == round(.02 + r['want'], 8), r)


def o_owner():
    # the fifteen minutes are over and the old exit is cancelled: a part of it had filled a moment before, and its record says so later
    (r, b, sim, x, pl, o1) = older('sell', 'older state.json', .02, age=4000., steps=80, shift=9e9, away=300, keep=True); x.p_late = 1.; x.late_max_s = 20.; k0 = b.st['manual']['keep']; [SC.step(b, sim, dt=10., plan=pl()) for _ in range(14)]; x.p_late = 0.; m1 = b.st['manual']['lot']; [SC.step(b, sim, dt=10., plan=pl()) for _ in range(60)]
    s_ = sum(o['true'] for o in x.orders_ if o['side'] == 'SELL'); check('O15. the old exit fills in part just before it is cancelled, and that is told late: the new one waits for it and sells only the rest, and the bitcoin sold is the core\'s, not the owner\'s', 0. < o1['true'] and abs(s_ + b.st['core']['btc'] - .02) <= 1e-8 and b.st['core']['btc'] <= 3e-4 and m1 == b.st['manual']['lot'] == b.st['manual']['keep'] == k0 == .02 and abs(x.btc - b._books_btc()) <= 1e-8, (o1['true'], s_, b.st['core']['btc'], m1, b.st['manual'], x.btc))
    LB, sim, x = SC.world(7, usd=4000., btc=.03, vol=.05); b = SC.bot(LB, sim, x, cfg=CORE, safety={}, enforce={}); out = []
    for core, lot, keep, q in ((.02, .02, .02, .02), (.005, .02, .02, .01), (.02, .02, .005, .02), (0., .02, .02, .01)):
        b.st['core']['btc'] = core; b.st['manual'].update(lot=lot, keep=keep); rec = dict(cid='blco180000000000012', sleeve='stale', side='sell', qty=q, filled=q, placed=sim.t, status='filled'); b._apply_fill(rec, q, 50000.); out.append((round(b.st['core']['btc'], 8), round(b.st['manual']['lot'], 8), round(b.st['manual']['keep'], 8)))
    check('O16. a sale of the bot from before the start takes the bitcoin that is nobody\'s first, then the core\'s, and the owner\'s own last', out == [(0., .02, .02), (0., .015, .015), (.015, .005, .005), (0., .01, .01)], out)


def o_bounds():
    r = older('sell', 'state.json.1', .02, mute=True, steps=60, shift=9e9, away=300); check('O11. the exchange never confirms the cancel: the exit waits five minutes at most, and then it goes out', r['at'] is not None and 280 <= r['at'] <= 340, (r['at'], r['told'][:6]))
    (r, b, sim, x, pl, o1) = older('sell', 'older state.json', .02, age=4000., steps=3, shift=9e9, away=300, keep=True); f = b._own_rest; q = r['want']
    v = dict(sell=round(f('core', 'sell'), 8), buy=f('core', 'buy'), other=f('swing', 'sell'), harvest=f('harvest', 'sell'), all=round(f(), 8)); n = [o['cid'] for o in x.orders_]
    b.st['core']['btc'] += .01; x.btc += .01; [SC.step(b, sim, dt=10., plan=pl()) for _ in range(6)]; more = [round(o['qty'], 8) for o in x.orders_ if o['cid'] not in n]
    check('O12. it is counted for its own sleeve and side only; of an exit that is larger than it, what is beyond it goes out now', v == dict(sell=q, buy=0., other=0., harvest=0., all=q) and more == [.01], (v, more, q))
    sim.advance(1800.); check('O13. half an hour after the start nothing is held for it any more', f() == 0. and f('core', 'sell') == 0., f())
    (r, b, sim, x, pl, o1) = older('buy', 'state.json.1', .02, pre='ha', steps=3, shift=9e9, away=300, keep=True); g = b._gen_hold(); n = len(x.orders_); x.cancel(o1['cid']); [SC.step(b, sim, dt=10., plan=pl()) for _ in range(10)]
    check('O14. after a start on an older copy every new buy waits while such an order rests there, also after the exchange\'s list of finished orders was read; when it is gone they go out', g is True and n == 1 and b._gen_hold() is False and len(x.orders_) > 1, (g, n, b._gen_hold(), len(x.orders_)))


sect('the take-profit that is told late', t_late)
sect('the order that the books do not have', o_once)
sect('an order that is left alone', o_hold)
sect('whose bitcoin it was', o_owner)
sect('the limits', o_bounds)
print(f'\nFAILED: {len(FAILED)}' if FAILED else '\nALL PASS'); sys.exit(1 if FAILED else 0)
