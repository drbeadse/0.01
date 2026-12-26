"""V0.11 stage 2, the second fix round of batch S2C (B4): one part for each finding of the re-check of its first fix round. The executor itself (LiveBot on its own
RealVenue) against the in-process CEX.IO of s2c_scen.py on a simulated clock and the key's own budget of points, the engine's plan builder and its routes in a throwaway
folder, and the control page's own script in node with a small DOM. No internet, no keys, no real orders; synthetic prices only (no stored market data is read).

Each section stands alone. L = the emergency sale and the lookups' share, D = the dollars decide about a sale that is not found, E = an event whose booking failed,
R = one waiting request for a route, X = an experiment whose rule fails, C = the control page, Z = the switches off."""
import os, sys, json, time, shutil, tempfile, subprocess
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
# the helpers of the first fix round's file (check, sect, lone, rig, mode, pend, due...), without its sections
_p = os.path.join(here, 'test_v011_s2c_fix.py'); _s = open(_p, encoding='utf-8').read(); _g = {'__file__': _p, '__name__': 's2c_fix_helpers'}
exec(compile(_s[:_s.index("\nsect('")], _p, 'exec'), _g)
globals().update({k: _g[k] for k in ('SC', 'FAILED', 'check', 'sect', 'blocks', 'lone', 'sent', 'mode', 'pend', 'due')})
LAGS = ((0., 0.), (3., 0.), (12., 0.), (35., 0.), (3., 45.))


def rig(*a, **k):
    """the first round's rig, with the switch of this round at its default (R10 turns it off)"""
    r = _g['rig'](*a, **k); (r[0].conf.get('engine_safety') or {}).pop('route_last_word', None); return r


def sale(n=10, seed=5, core=False, app=None, **k): return SC.Sale(SC.make_schedule(seed), SC.INF, core=core, n=n, **dict(dict(land=3., lag=0., ended=0, crash=99), **k)).run()


def events(b, *words): return [e for e in b.st['events'] if all(w in str(e.get('text')) for w in words)]


# ================================================================ L. "sell everything" and a core sale with resting orders, on the key's real 200 points a minute (issue 1)
def l_press():
    # n resting sales; a cancel lands `land` seconds after it was accepted, the archive lists it `lag` seconds later still
    T = {(n, land, lag): sale(n, land=land, lag=lag) for n in (3, 10, 20) for land, lag in LAGS}; ok = lambda v, land: v['at'] is not None and v['at'] <= 10 * (-(-land // 10)) + 20 and v['held'] <= 2 and not v['exit_refused']
    check('L1. "sell everything" with 3, 10 and 20 resting orders, whose cancels land 0, 3, 12 and 35 s after they were accepted (and an archive that lists them 45 s later still): every BTC the exchange releases is sold in the next two steps, all of it is gone, and no sale is refused for points; '
          'until this fix the last sale went out 10, 30 and 90 s after the press (3, 10, 20 orders, cancels after 3 s)', all(ok(v, k[1]) for k, v in T.items()), {k: (v['at'], v['held']) for k, v in T.items() if not ok(v, k[1])})
    check('L2. ...and with cancels that land after 3 s the last sale is out in the first step after them: 10 s after the press for 3, 10 and 20 orders alike', [T[n, 3., 0.]['at'] for n in (3, 10, 20)] == [10, 10, 10], {n: T[n, 3., 0.]['at'] for n in (3, 10, 20)})
    # BTC that is free at the press goes at once, whatever the cancels do
    G = {}
    for land in (3., 12., 35.):
        s = next(s for s in range(500, 600) if _free(s)); G[land] = sale(10, seed=s, land=land)
    check('L3. BTC that is free at the press is sold with the press itself, and the rest in parts as the cancels land (3, 12, 35 s late)', all(v['free'] > 0 and v['sales'] and v['sales'][0][0] <= 1 and abs(v['sales'][0][1] - v['free']) < 2e-4 and v['btc'] < 1e-6 and v['held'] <= 2 for v in G.values()), {k: (v['free'], v['sales'], v['held']) for k, v in G.items()})
    U = {(n, e): sale(n, ended=e) for n in (3, 10, 20) for e in (8, 12)}
    check('L4. the same when the share of the lookups is used up at the press by 8 or 12 orders that ended and that the archive does not list yet: 10 s after the press everything is sold (until this fix: not at all in ten minutes)', all(v['at'] == 10 and v['held'] <= 2 for v in U.values()), {k: (v['at'], v['held']) for k, v in U.items()})


def _free(s):
    import random
    r = random.Random(s * 31 + 7); r.randint(3, 20); r.choice((0., 3., 12., 35.)); r.choice((0., 45.)); r.randint(0, 12); c = None if r.random() < .75 else r.randint(1, 3); r.uniform(30., 300.); return r.choice((0., .0021)) > 0


def l_core():
    T = {(n, e): sale(n, core=True, ended=e) for n in (3, 10, 20) for e in (0, 8, 12)}
    check('L5. the exchange cancels every resting order by itself and V7 goes to 0% in the same seconds: the core\'s sale is out within two steps with 3, 10 and 20 orders to read, also when the share is used up by ended orders the archive does not list; until this fix after 10, 40 and 80 s',
          all(v['at'] is not None and v['at'] <= 20 and not v['exit_refused'] for v in T.values()), {k: v['at'] for k, v in T.items()})
    # the take-profits that the exchange ended rest again: they are exits too
    def rests(n):
        LB, sim, x = SC.world(9, flat=True, btc=.0008 * n, usd=3000., p0=70000.); b = SC.bot(LB, sim, x, cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False), chase_max_hours=6., harvest_orders_per_day=1000), safety=dict(kill_switch=False)); b.st['core']['btc'] = 0.
        SC.ladder(b, sim, budget=1500., lots=[(.0008, 69000. + 10 * i, 74000. + 10 * i) for i in range(n)]); b.save(); P = dict(twin=SC.twin(0., 'd1', sim), harvest=dict(SC.HV_PLAN))
        for _ in range(30): SC.step(b, sim, plan=P)
        x.points = 200.; x.pt_t = sim.t; t0 = sim.t
        for o in x.orders_:
            if o['status'] == 'NEW': o['status'] = 'CANCELLED'
        for _ in range(30):
            SC.step(b, sim, plan=P)
            if sum(o['status'] == 'NEW' and o['side'] == 'SELL' for o in x.orders_) >= n: return round(sim.t - t0)
    R = {n: rests(n) for n in (3, 10, 15)}; check('L6. the harvest\'s take-profits that the exchange ended rest again within two steps with 3, 10 and 15 lots (until this fix: 70 s with 15)', all(v is not None and v <= 20 for v in R.values()), R)


def l_share():
    """what the share still limits, and what stays for the exits"""
    import cexapi as CX
    LB, sim, x, b = lone('lab', btc=.5); x.points = 200.; x.pt_t = sim.t; ids = [b._place('lab', 'buy', .0005, 40000. - i, 'Limit', 'GTC')['cid'] for i in range(14)]; SC.step(b, sim)
    for c in ids: x.by_cid[c][0]['status'] = 'CANCELLED'
    SC.step(b, sim)
    for c in ids: x.hide[c] = sim.t + 3600.
    n0 = len(x.calls_log); t0 = sim.t; low = 200.
    for _ in range(18): SC.step(b, sim); low = min(low, x.points)
    n = sum(1 for t, a in x.calls_log[n0:] if a in ('do_get_my_orders:id', 'do_get_my_orders', 'get_my_orders') or 'orders' in a) * 5 / ((sim.t - t0) / 60.)
    check('L7. fourteen ended orders that the archive does not list, and nothing to sell: the lookups that no exit waits for stay inside their share, and the key keeps more than half of its points', low >= 100. and n <= 110., (low, n))
    # the key's points are short: what is left for the exits, and who is asked first
    LB, sim, x, b = lone('lab', btc=.5); O = b.st['orders']
    for i in range(24): O[f'c{i:02d}'] = dict(cid=f'c{i:02d}', sleeve='lab', side='sell' if i % 3 == 2 else 'buy', status='unknown', qty=.001, filled=0., placed=sim.t, final=False)
    x.points = 125.; x.pt_t = sim.t; b.__dict__.pop('_lk_exit', None); may = b._lk_plan({}); b._lk_for_exit(O['c00'], O['c01']); x.points = 45.; short = b._lk_plan({}); x.points = 200.; full = b._lk_plan({})
    check('L13. 24 orders without an answer and 125 of the key\'s points left: nine are read and 30 points stay for the exits themselves (param.send.exit_points); the sales are asked first, all eight of them. With 45 left the two that a sale waits for come before the rest and leave 25; with 200 left 17 are read in this step and the rest in the next',
          may is not None and len(may) == 9 and all(c in may for c in O if O[c]['side'] == 'sell') and short == {'c00', 'c01'} and full is not None and 17 <= len(full) <= 18 and {'c00', 'c01'} <= full, (may, short, full))
    # a read that an exit waits for is not taken from the share
    LB, sim, x, b = lone('lab', btc=.5); ids = [b._place('lab', 'sell', .001, 60000. + i, 'Limit', 'GTC')['cid'] for i in range(8)]; SC.step(b, sim)
    for c in ids: x.by_cid[c][0]['status'] = 'CANCELLED'
    SC.step(b, sim); fin = [c for c in ids if b.st['orders'][c].get('final')]; used = sum(p for t, p in b.__dict__.get('_lk_pts') or []); room = b._lk_room(60.)
    check('L14. eight sales that the exchange ended are read in one step (they were not final yet): none of it is taken from the share, so the reads that no exit waits for have all of it', len(fin) == 8 and used == 0 and room is True, (len(fin), used, room))
    # the first in line is always asked: two buys whose cancel was asked, and fewer points than the exits' reserve
    LB, sim, x, b = lone('lab', btc=.5); SC.step(b, sim); O = b.st['orders']; O.clear(); b.__dict__.pop('_lk_exit', None)
    for c in ('c0', 'c1'): O[c] = dict(cid=c, sleeve='core', side='buy', status='open', qty=.001, filled=0., placed=sim.t, final=False, cancel_req=True)
    seen = []
    for _ in range(4):
        x.points = 29.; x.pt_t = sim.t; m = b._lk_plan({}); seen.append(m)
        for c in m or (): b._lk_at[c] = (float(sim.t), float(sim.t))
        sim.t += 1.
    b.st['liq_pending'] = dict(t=sim.t, n=0); x.points = 12.; x.pt_t = sim.t; lq = b._lk_plan({}); b.st.pop('liq_pending')
    for c in O: O[c].update(status='cancelled', final=True, final_t=round(sim.t) - 60, cancel_req=None)
    x.points = 5.; x.pt_t = sim.t; b._lk_pts = []; e1 = b._lk_plan({}); b._lk_pts = [(float(sim.t), 66.)]; e2 = b._lk_plan({}); b._lk_pts = []; b.st['liq_pending'] = dict(t=sim.t, n=0); e3 = b._lk_plan({}); b.st.pop('liq_pending')
    check('L15. 29 of the key\'s points left (the reserve of the exits is 30) and two buys whose cancel was asked: one of them is read in every step, each in its turn, so no order waits for good; while an emergency sale is out its own balance read and send come first',
          [len(m) for m in seen] == [1] * 4 and seen[0] != seen[1] and seen[0] == seen[2] and lq == set(), (seen, lq))
    check('L16. the same for the second read of an order that ended, which its sleeve waits for: with 5 points left one is read in this step, inside the share of the lookups (none once the 66 points are used up, none while an emergency sale is out)',
          e1 is not None and len(e1) == 1 and e2 == set() and e3 == set(), (e1, e2, e3))
    B = CX.Bucket(200); a = B.left(); B.take(30); c = B.left(); d_ = B.left(); check('L8. the client says how many points are left without taking any', a >= 199. and 169. <= c <= 172. and abs(d_ - c) < 1., (a, c, d_))


def one_by_one(safety=None):
    """sell everything with eight resting sales whose cancels land one after the other, 20 s apart"""
    LB, sim, x = SC.world(9, flat=True, btc=.0008 * 8, usd=3000., p0=70000.); b = SC.bot(LB, sim, x, cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False), harvest_orders_per_day=1000), safety=dict(dict(kill_switch=False), **(safety or {}))); b.st['core']['btc'] = 0.
    SC.ladder(b, sim, budget=2000., lots=[(.0008, 69000. + 10 * i, 76000. + 10 * i) for i in range(8)]); b.save(); P = dict(twin=SC.twin(0., 'd1', sim), harvest=dict(SC.HV_PLAN))
    for _ in range(30): SC.step(b, sim, plan=P)
    rest = [o for o in x.orders_ if o['status'] == 'NEW' and o['side'] == 'SELL']; Q = [[sim.t + 15. + 20. * i, o] for i, o in enumerate(rest)] + [[sim.t + 15., o] for o in x.orders_ if o['status'] == 'NEW' and o['side'] == 'BUY']; st0 = x.settle
    def settle():
        for k in [k for k in Q if k[0] <= sim.t]: Q.remove(k); k[1].update(status='CANCELLED' if k[1]['status'] == 'NEW' else k[1]['status'])
        return st0()
    x.settle = settle; x.cancel = lambda cid, oid=None: x._call('do_cancel_my_order') or {}; t0 = sim.t; b.liquidate('מכור הכול'); early = None
    for i in range(30):
        SC.step(b, sim, plan=P)
        if early is None and events(b, 'הושלמה'): early = (round(sim.t - t0), round(x.btc, 6), sum(o['status'] == 'NEW' and o['side'] == 'SELL' for o in x.orders_))
    return rest, [(round(o['t'] - t0), o['true']) for o in x.orders_ if o['cid'].startswith('blli') and o['true'] > 0], early, x, b


def l_tries():
    """a sale in parts: a part that filled is not one of the five tries; it is complete only when no order can still release or buy BTC"""
    rest, S, early, x, b = one_by_one()
    check('L9. eight resting sales whose cancels land one after the other, 20 s apart: eight parts are sold (a part that filled is not one of the five tries), and the sale says "complete" only when nothing is left that can release or buy BTC', len(rest) == 8 and len(S) == 8 and x.btc < 1e-6 and early is not None and early[1:] == (0., 0) and 'liq_pending' not in b.st, (len(rest), S, early, x.btc))
    # an order that never ends: the sale does not say that it is done, and it says what is left
    LB, sim, x, b = lone('lab', btc=.02); c = b._place('lab', 'sell', .01, 60000., 'Limit', 'GTC')['cid']; SC.step(b, sim); x.cancel = lambda cid, oid=None: x._call('do_cancel_my_order') or {}; t0 = sim.t; b.liquidate('מכור הכול')
    for _ in range(100): SC.step(b, sim)
    done = events(b, 'הושלמה'); stop = events(b, 'מכירת חירום הופסקה'); check('L10. a cancel that never lands: the free half is sold with the press, "complete" is never said, and after 15 minutes the message names what is still held and by which order', not done and stop and c in str(stop[-1].get('text')) and '0.01000000' in str(stop[-1].get('text')) and abs(x.btc - .01) < 1e-9, (done, stop, x.btc))
    # its own order whose answer is unknown is waited for, two minutes at most
    LB, sim, x, b = lone('lab', btc=.02); x.next_send = ['noanswer']; x.fail_lookups = True; t0 = sim.t; b.liquidate('מכור הכול'); x.btc += .005; T = []
    for _ in range(20): SC.step(b, sim); T += [round(o['t'] - t0) for o in x.orders_ if o['cid'].startswith('blli') and o['t'] > t0 + 1 and round(o['t'] - t0) not in T]
    check('L11. the sale\'s own first order got no answer: the next one waits for it, two minutes at most, and not for good', T and 120 <= T[0] <= 140, T)


def l_off():
    # the switch off: the wait for every order, as before this round
    a = one_by_one(dict(liq_parts=False))[1]; b = one_by_one()[1]
    check('L12. with live.safety.liq_parts off the sale waits for the last of the eight cancels and sells once, as before; with it on every part goes in the two steps after its cancel', len(a) == 1 and a[0][0] >= 150 and [t for t, _ in b] == [20 + 20 * i for i in range(8)], (a, b))



# ================================================================ D. ten minutes of "not there" about a sale: the dollars decide first (issue 5)
def d_case(sleeve='lab', what='filled', hide=900., safety=None, qty=.15):
    """the first sale got no answer and the exchange says "not there" about it for `hide` seconds. what: filled (it filled in full), moved (it never arrived, and the owner withdrew the
    same BTC), deposit (it filled, and the owner deposited dollars in the same minutes), usd (it filled, and he withdrew dollars). 0.2 BTC of his own is in the account"""
    hv = sleeve == 'harvest'; LB, sim, x, b = lone('lab' if hv else sleeve, btc=0. if hv else qty, manual=.2, safety=safety, cfg=dict(sleeves=dict(core=False, bid=False, swing=False, lab=False)))
    P = None
    if hv: qty = .01; m = sim.mid(); SC.ladder(b, sim, budget=2000., lots=[(qty, m * .99, m * 1.0001)]); x.btc += qty; b.save(); P = dict(harvest=dict(SC.HV_PLAN)); b.cfg['harvest_orders_per_day'] = 1000
    n0 = len(x.orders_)
    if hv: x.next_send = ['lost' if what == 'moved' else 'noanswer']
    for _ in range(4 if hv else 60): SC.step(b, sim, dt=10. if hv else 30., plan=P)
    if not hv: x.next_send = ['lost' if what == 'moved' else 'noanswer']; n0 = len(x.orders_); t0 = sim.t; b._new_chase(sleeve, 'sell', qty, urgent=True); SC.step(b, sim)
    S = lambda: [o for o in x.orders_[n0:] if o['side'] == 'SELL' and abs(o['qty'] - qty) < 1e-9]
    if hv: t0 = sim.t
    if what == 'moved': x.btc -= qty
    else:
        o = S()[0]
        if o['true'] < qty - 1e-12: x._fill(o, qty - o['true'], float(o['price']))
        x.hide[o['cid']] = sim.t + hide
    if what == 'deposit': x.usd += 500.
    if what == 'usd': x.usd -= 4000.
    if hv: b.st['harvest']['real']['lots'][0]['tp'] = sim.mid() * .999
    low = x.btc
    for _ in range(130): SC.step(b, sim, plan=P); low = min(low, x.btc)
    T = [(round(o['t'] - t0), round(o['true'], 8)) for o in S()]
    return dict(sales=T, left=round(x.btc, 8), low=round(low, 8), books=round(b._books_btc(), 8), manual=b.st['manual']['lot'], fix=[str(e.get('text')) for e in events(b, 'נרשמה לפי היתרה')], warn=[str(e.get('text')) for e in events(b, 'הביטקוין שלך')], usd=round(x.usd, 2), b=b, x=x)


def d_cash():
    show = lambda R: {k: {q: v[q] for q in ('sales', 'left', 'books', 'manual', 'fix', 'warn')} for k, v in R.items()}
    R = {s: d_case(s) for s in ('core', 'lab', 'harvest')}
    check('D1. the exchange filled a sale of the core, of the lab and of the harvest, never answered it, and says "not there" about it for 15 minutes: the dollars it brought are in the balance and its BTC is not, so it is booked from the balance and nothing is sent again. Until this fix a second sale of the same size went out after 740 s, out of the owner\'s own 0.2 BTC',
          all(len(v['sales']) == 1 and abs(v['left'] - .2) < 1e-9 and v['manual'] == .2 for v in R.values()), show(R))
    check('D2. ...the books are the exchange\'s, and the owner is told that it was booked by the balance and to look at the site', all(abs(v['books'] - v['left']) < 1e-9 and v['fix'] and 'באתר' in v['fix'][0] for v in R.values()), show(R))
    j = SC.journal_rows(R['lab']['b']); s = [r for r in j if r[3] == 'sell']; check('D3. it is in the journal once, with the dollars the balance shows (0.15 at about 50,000$)', len(s) == 1 and abs(float(s[0][4]) - .15) < 1e-9 and abs(float(s[0][6]) - 7500.) < 60., s)
    M = {s: d_case(s, 'moved') for s in ('core', 'lab')}
    check('D4. the same silence about a sale that never arrived, while the owner withdrew just as much BTC: no dollars came in, so it was a withdrawal and the exit goes out once more after ten minutes (never held for good), as before', all(len([q for t, q in v['sales'] if q > 0]) == 1 and 600 <= v['sales'][-1][0] <= 780 and not v['fix'] for v in M.values()), show(M))
    U = {w: d_case('lab', w) for w in ('deposit', 'usd')}
    check('D5. it filled, and in the same minutes the owner deposited 500$, or withdrew 4,000$: the dollars do not say so clearly, so the exit goes out once more, and the warning says that the second sale can be made of the owner\'s own BTC, at most the size of the first',
          all(len(v['sales']) == 2 and 600 <= v['sales'][1][0] <= 780 and v['warn'] and 'לכל היותר' in v['warn'][0] and not v['fix'] and v['left'] >= .05 - 1e-9 for v in U.values()), show(U))
    O = d_case('lab', safety=dict(exit_cash_check=False)); check('D6. with live.safety.exit_cash_check off the second sale goes out as before, and no field of this fix is in the books', len(O['sales']) == 2 and abs(O['left'] - .05) < 1e-9 and 'cash0' not in O['b'].st, show(dict(off=O)))


# ================================================================ E. an event whose booking failed and still waits (issue 2)
def crash_booked(cls, seed, w, kw, p=.35):
    """a crash schedule in which the booking of a fill fails after the fill was applied (the disk), as the re-check injected it"""
    import random
    R = cls(SC.make_schedule(seed), SC.DEDUP[w], fast=True, **kw); L = R.LB.LiveBot; rg = random.Random(seed); a0 = L._apply_fill; s0 = R.settle_all
    def af(self, *a, **k):
        r = a0(self, *a, **k)
        if rg.random() < p: raise OSError('injected: the fill was applied in part, then the disk failed')
        return r
    def sa(): L._apply_fill = a0; return s0()
    L._apply_fill = af; R.settle_all = sa
    try: return R.run()
    finally: L._apply_fill = a0


def bad_(r): return bool(r['dup'] or r['orphans'] or r['unknown'] or not r['done'] or abs(r['gap']) > 1e-7 or r['sell_excess'] > 1e-7)


def e_booking():
    W = list(SC.DEDUP); K = [{}, dict(p_late=.3), dict(transit=(0., 29.), p_noanswer=.3, lag_s=45.)]; C = [SC.Run, SC.Pair, SC.Trio]; go = lambda sd, **k: crash_booked(C[sd % 3], sd, W[(sd // 3) % 4], dict(K[(sd // 12) % 3], **k))
    r = go(98123); check('E1. schedule 98123 of the re-check (a sale whose booking failed, the bot down for hours, the balance read before the event is booked again): the books equal the exchange and nothing is sold twice; until this fix 0.0008 BTC was sold a second time', not bad_(r), r)
    import s2c_long as LG
    k = [a[0] for a in LG.ARMS].index('out2'); r = SC.Pair(SC.make_schedule(460006), SC.DEDUP['w1h'], enforce=LG.OFF, fast=True, **LG.ARMS[k][3]).run(); check('E1b. schedule 460006 of this round\'s own long run (a core sale that ended and had filled; its booking failed hours later, in the step in which the core sells again): not sold twice', not bad_(r), r)
    k = [a[0] for a in LG.ARMS].index('out3'); r = SC.Trio(SC.make_schedule(470226), SC.DEDUP['unlimited'], enforce=LG.OFF, fast=True, **LG.ARMS[k][3]).run(); check('E1c. schedule 470226 of the same run (a booking failed in the first step after a start, and the lab sold at the market beside its own order of the previous run, which still rested): not sold twice', not bad_(r), r)
    N = int(os.environ.get('S2C_FULL') or 24); B = [r for r in (go(sd, outage=True) for sd in range(97000, 97000 + N)) if bad_(r)]
    check(f'E2. {N} more schedules with failed bookings around a restart after one hour to two days (the long run, tests/fixtures/s2c_crash.json, has hundreds; S2C_FULL=300 runs 300 here): none sold twice, no orphan, the books equal the exchange', not B, B[:3])


def e_gap():
    """the 120 seconds after which a difference between the books and the exchange is taken for a withdrawal are counted while the bot runs, and not while an event waits for its booking"""
    LB, sim, x, b = lone('lab', btc=.01, manual=.2)
    for _ in range(20): SC.step(b, sim)
    x.btc -= .05; SC.step(b, sim); b._need_bal = True; SC.step(b, sim); g0 = dict(b.st['gap0']); b.save(); sim.advance(5 * 3600.); b2 = SC.bot(LB, sim, x, home=b.home, safety=dict(kill_switch=False), cfg=dict(chase_max_hours=1., chase_minutes=15)); at = None; t0 = sim.t
    for i in range(40):
        b2._need_bal = True; SC.step(b2, sim)
        if at is None and abs((b2.st['gap0'].get('ok') or [0.])[0] - .05) < 1e-7: at = round(sim.t - t0)
    check('E3. BTC is missing, and the bot is off for five hours a few seconds later: the hours are no answer of the exchange, so the difference is taken for a withdrawal only after two minutes of reads and the first five minutes of the run (live.safety.own_fill_book: until then it can be a fill the exchange has not listed yet), not at the first read', abs(g0['v'][0] - .05) < 1e-7 and abs(g0['ok'][0]) < 1e-7 and at is not None and 300 <= at <= 360, (g0, at))
    R = {}
    for how in ('asleep', 'off_old'):          # (the computer slept and the program lived on; and the restart above without the five minutes of own_fill_book)
        sf = dict(kill_switch=False, **(dict(own_fill_book=False) if how == 'off_old' else {})); LB, sim, x, b = lone('lab', btc=.01, manual=.2, safety=sf)
        for _ in range(40): SC.step(b, sim)
        x.btc -= .05; SC.step(b, sim); b._need_bal = True; SC.step(b, sim); g0 = dict(b.st['gap0']); b.save(); sim.advance(5 * 3600.); at = None; t0 = sim.t
        if how == 'off_old': b = SC.bot(LB, sim, x, home=b.home, safety=sf, cfg=dict(chase_max_hours=1., chase_minutes=15))
        for i in range(40):
            b._need_bal = True; SC.step(b, sim)
            if at is None and abs((b.st['gap0'].get('ok') or [0.])[0] - .05) < 1e-7: at = round(sim.t - t0)
        R[how] = (round(g0['v'][0], 8), round(g0['ok'][0], 8), at)
    check('E3b. the same when the computer slept those five hours and the program lived on, and after a restart without the five minutes: the hours asleep count as one minute at most, so the first read after them decides nothing', all(abs(v[0] - .05) < 1e-7 and abs(v[1]) < 1e-7 and v[2] is not None and 50 <= v[2] <= 180 for v in R.values()), R)
    LB, sim, x, b = lone('lab', btc=.01, manual=.2)
    for _ in range(20): SC.step(b, sim)
    r = b._place('lab', 'sell', .001, 60000., 'Limit', 'GTC'); SC.step(b, sim); x.btc -= .001
    for _ in range(3): b.st['orders'][r['cid']]['ev_q'] = dict(n=1, t=round(sim.t), err='x'); b._need_bal = True; SC.step(b, sim, dt=60.); b.st['orders'][r['cid']]['ev_q'] = dict(n=1, t=round(sim.t), err='x'); b.venue.balances(); b._gap_note()
    ok1 = list(b.st['gap0']['ok']); d1 = b._in_doubt(sim.t); b.st['orders'][r['cid']].pop('ev_q'); d2 = b._in_doubt(sim.t); check('E4. an order with a booking that still waits counts as in doubt: what its fill moved is not taken for a withdrawal', d1 is True and d2 is False and abs(ok1[0]) < 1e-7, (ok1, d1, d2))


def e_known():
    """an ended order that was read, but whose fill could not be booked: the exchange has said how much filled, so the next order leaves out that much and waits for nothing"""
    def go(side, want, part=.002, fails=2):
        LB, sim, x, b = lone('lab', btc=.01, manual=.2, usd=3000.)
        for _ in range(5): SC.step(b, sim)
        c = b._place('lab', side, .002, 60000. if side == 'sell' else 40000., 'Limit', 'GTC')['cid']; SC.step(b, sim); o = x.by_cid[c][0]; o['status'] = 'CANCELLED'; SC.step(b, sim); fin = b.st['orders'][c].get('final'); x.hide[c] = sim.t + 1500.; x.p_late = 0.
        x._fill(o, part, float(o['price'])); o['status'] = 'CANCELLED'
        a0 = b._apply_fill; n = [fails]
        def af(rec, *a, **k):
            if rec.get('cid') == c and n[0]: n[0] -= 1; raise OSError('injected')
            return a0(rec, *a, **k)
        b._apply_fill = af
        for _ in range(170):
            SC.step(b, sim)
            if n[0] < fails: break
        n0 = len(x.orders_); late = round(sim.t - x.by_cid[c][0]['t']); b._new_chase('lab', side, want, urgent=True); b.st['orders'][c]['chase'] = next(iter(b.st['chases']))
        for _ in range(14): SC.step(b, sim)
        return fin and late > 1400, round(sum(q['true'] for q in x.orders_[n0:] if q['side'] == side.upper()), 8), n[0], abs(b._books_btc() - x.btc) < 1e-8, b.st['lab']['lot']
    R = dict(sell_all=go('sell', .002), sell_more=go('sell', .005), buy_all=go('buy', .002), part=go('sell', .002, part=.0008), long=go('sell', .005, fails=9))
    check('E7. the lab\'s order ended and had filled; 25 minutes later the exchange says so and its booking fails in the step in which the lab trades again: what filled is not traded a second time (a sale of 0.002 sends nothing, one of 0.005 sends 0.003 at once, a buy of 0.002 buys nothing, a fill of 0.0008 leaves 0.0012), also when the booking fails nine times in a row',
          all(v[0] and v[3] for v in R.values()) and [R[k][1] for k in ('sell_all', 'sell_more', 'buy_all', 'part', 'long')] == [0., .003, 0., .0012, .003], R)


def e_start():
    """the first step after a start: an order of the previous run that rests at the exchange, and that no sleeve points to yet, is linked to its sleeve in that step also when a booking or a
    lookup of another order fails in it; until now that waited for a sync without any failure, and the sleeve sent a second order"""
    def go(what, enforce=None):
        LB, sim, x, b = lone('lab', btc=.01, manual=.2, usd=3000.)
        for _ in range(5): SC.step(b, sim)
        k = b._new_chase('lab', 'sell', .002, urgent=True); m = sim.mid(); A = b._place('lab', 'sell', .002, round(m * 1.05), 'Limit', 'GTC', chase=k)['cid']; x.by_cid[A][0]['status'] = 'CANCELLED'; b.st['orders'][A].update(status='cancelled', final=True, settled=True, final_t=round(sim.t))
        b.st['chases'][k]['cid'] = A; B = b._place('lab', 'sell', .002, round(m * 1.05), 'Limit', 'GTC', chase=k)['cid']; C = b._place('core', 'buy', .001, round(m * .9), 'Limit', 'GTC')['cid']; b.st['chases'][k]['cid'] = A; b.save(); n0 = len(x.orders_)
        o = x.by_cid[C][0]
        if what != 'clean': x._fill(o, .001, float(o['price']))
        b2 = SC.bot(LB, sim, x, home=b.home, safety=dict(kill_switch=False), enforce=enforce); a0 = b2._apply_fill; v0 = b2.venue.order; n = [1]
        def af(*a, **q):
            if n[0]: n[0] -= 1; raise OSError('injected')
            return a0(*a, **q)
        def vo(cid, *a, **q):
            if cid == C and n[0]: n[0] -= 1; raise LB.CX.CexError('injected', retry=True)
            return v0(cid, *a, **q)
        if what == 'booking': b2._apply_fill = af
        if what == 'lookup': b2.venue.order = vo
        asked = []; c0 = x.cancel; x.cancel = lambda cid, oid=None: (asked.append(cid), c0(cid, oid))[1]
        SC.step(b2, sim); x.cancel = c0; two = [q for q in x.orders_[n0:] if q['side'] == 'SELL']; cid = (b2.st['chases'].get(k) or {}).get('cid'); buys = [q for q in x.orders_[n0:] if q['side'] == 'BUY']
        for _ in range(3): SC.step(b2, sim)
        return dict(second=len(two), linked=cid == B, cancels=['C' if a_ == C else 'B' if a_ == B else a_ for a_ in asked], booked=abs(b2._books_btc() - x.btc) < 1e-8, core_buys=len(buys), lab=sum(q['true'] for q in x.orders_ if q['side'] == 'SELL'))
    R = {w: go(w) for w in ('clean', 'booking', 'lookup')}; O = go('booking', dict(lookup_before_resend='off'))
    check('E8. a chase of the lab whose order of the previous run rests at the exchange: linked to it in the first step after the start, and no second sale goes out beside it, also when the booking of another order\'s fill, or its lookup, fails in that step; an order no sleeve points to is cancelled only once every order was read', not R['booking']['cancels'] and not R['lookup']['cancels'] and all(v['second'] == 0 and v['linked'] and v['booked'] and v['lab'] <= .002 + 1e-9 for v in R.values()) and R['clean']['cancels'] == ['C'], R)
    check('E9. with enforce.lookup_before_resend off the link waits for a sync without a failure, as before', O['second'] == 1 and not O['linked'], O)


def e_text():
    """the event says "in full" only when the fill is in the books"""
    def go(old):
        LB, sim, x, b = lone('lab', btc=.01, manual=.2)
        for _ in range(5): SC.step(b, sim)
        r = b._place('lab', 'sell', .002, 60000., 'Limit', 'GTC'); SC.step(b, sim); o = x.by_cid[r['cid']][0]; a0 = b._apply_fill; n = [1]
        def af(*a, **k):
            if n[0]: n[0] -= 1; raise OSError('injected')
            return a0(*a, **k)
        b._apply_fill = af; x._fill(o, .002, 60000.)
        if old: b._old_fill_unsupported = lambda *a, **k: n[0] == 0          # (the booking fails once; at the next read the balance does not hold the fill)
        for _ in range(4): SC.step(b, sim)
        return [str(e.get('text')) for e in b.st['events'] if r['cid'] in str(e.get('text')) and 'שנכשל' in str(e.get('text')) or r['cid'] in str(e.get('text')) and 'נקרא שוב' in str(e.get('text'))], round(b.st['lab']['lot'], 8), b.st['orders'][r['cid']]
    a, la, ra = go(False); c, lc, rc = go(True)
    check('E5. a booking that failed once and then went through: "recorded in full"', len(a) == 1 and 'במלואו' in a[0] and la == .008, (a, la))
    check('E6. one whose fill the old-fill guard then keeps out of the books (the balance does not hold it) is not said to be recorded in full: the text says that the fill was not recorded and to check on the site', rc.get('old_fill') and lc == .01 and len(c) == 1 and 'במלואו' not in c[0] and 'לא נרשם בספרים' in c[0] and 'באתר' in c[0], (c, lc, rc.get('old_fill')))


# ================================================================ R. a route has one waiting request, and what the owner did last counts (issue 3)
def r_routes():
    import consent as CN
    E, b, sim, x, plan, T, D0 = rig(v7=.1); C = CN.CLICK; mode(E, b, 'on'); A = lambda r='one_real': E.env_approvals('main').get(r) or {}; k = 'route:one_real:main'; ask = lambda n, tm=None, **q: (E.conf.update(params={'envelope.delta_lots': n, **({'envelope.turn_max': tm} if tm else {})}), E.env_route_set(dict(route='one_real', confirm=C, **q)))[1]
    row = lambda: [z for z in E.env_view('main')['routes'] if z['route'] == 'one_real'][0]; told = []; E.tg = lambda t, *a, **q: told.append(str(t)); shift = lambda h: _shift(E, k, h); done = lambda: E._gov_load().get('done') or []
    E.route_approval('one_real', 'main', 'click'); ask(50.); shift(10.); p0 = dict(pend(E)[k]); E.conf['params'] = {'envelope.delta_lots': 3.}; v = row(); r = ask(3.); p1 = dict(pend(E)[k])
    check('R1. 50 lots wait, ten hours later 3 are asked for: the request that waits is the one with 3, with the start time of the first (no number of it is larger)', p1['args']['limits']['delta_lots'] == 3. and p1['at'] == p0['at'] and p1['asked'] == p0['asked'] and p1['id'] != p0['id'] and r.get('pending') and r.get('clock_kept') is True and r.get('at') == p0['at_s'], (p0, p1, r))
    check('R2. the confirm text before that click, the answer and the row after it name 3 lots and the hour in which they come into force; the text and the answer name the request that is dropped (50)',
          all(t in v['say'] for t in ('3 מנות', '50 מנות', p0['at_s'], 'המספרים האלה מחליפים')) and 'אחרי 24 שעות' not in v['say'] and '3 מנות' in str(r.get('limits_he')) and '50 מנות' in str(r.get('dropped')) and '3 מנות' in str(row().get('wait_he')) and row()['wait'] == p0['at_s'], (v['say'], r, row()))
    check('R3. the event says which request was dropped, and it is on the list of what was done with the reason', any('50 מנות' in t and '3 מנות' in t for t in told) and done()[-1]['result'] == 'הוחלף' and done()[-1]['args']['limits']['delta_lots'] == 50. and done()[-1].get('why'), (told[-2:], done()[-1:]))
    due(E, k); check('R4. what comes into force is what he asked for last: 3', A().get('delta_lots') == 3. and k not in pend(E), A())
    # a larger one, or one with a single larger number, starts its own 24 hours
    ask(5.); shift(20.); q0 = dict(pend(E)[k]); E.conf['params'] = {'envelope.delta_lots': 8.}; v5 = row()['say']; r5 = ask(8.); q1 = dict(pend(E)[k]); left = (float(q1['at']) - time.time()) / 3600; shift(20.); q2 = dict(pend(E)[k]); r6 = ask(7., tm=2.); q3 = dict(pend(E)[k]); left3 = (float(q3['at']) - time.time()) / 3600
    check('R5. a request in which a number is larger than in the one that waits (8 for 5 lots; fewer lots and a larger move a day) replaces it and waits its own 24 hours', q1['args']['limits']['delta_lots'] == 8. and left > 23.9 and not r5.get('clock_kept') and r5.get('dropped') and q3['args']['limits'] == dict(delta_lots=7., turn_max=2.) and left3 > 23.9 and all(t in v5 for t in ('8 מנות', '5 מנות', 'אחרי 24 שעות', 'תוחלף בזו')), (left, r5, left3, q3, v5))
    v6 = row()['say']; again = ask(7., tm=2.); check('R6. the same numbers once more: the request goes on waiting, nothing is replaced, and the confirm text says so with its time', 'כבר ממתינה' in v6 and q3['at_s'] in v6 and 'אחרי 24 שעות' not in v6 and again.get('already') and pend(E)[k]['id'] == q3['id'] and again.get('limits_he'), again)
    # a renewal that applies at once ends a larger one that waits
    v = row() if E.conf.update(params={'envelope.delta_lots': 2.}) is None else None; n0 = len(told); r7 = ask(2.); check('R7. a renewal with the numbers in force or smaller ones applies at once and ends the larger one that waited; the confirm text and the answer say so, with the numbers now in force', r7.get('renewed') and k not in pend(E) and A().get('delta_lots') == 2. and '2 מנות' in r7.get('note', '') and '7 מנות' in r7.get('note', '') and 'מיד' in v['say'] and '7 מנות' in v['say'] and any('7 מנות' in t for t in told[n0:]), (v['say'], r7, told[n0:]))
    # the numbers of the confirm window are the ones he approves
    now = dict(row()['now']); E.conf['params'] = {'envelope.delta_lots': 1.}; r8 = E.env_route_set(dict(route='one_real', confirm=C, seen=now)); r9 = E.env_route_set(dict(route='one_real', confirm=C, seen=json.loads(json.dumps(row()['now']))))
    check('R8. a parameter that changed between the page and the click: nothing is written and the answer says so; with the numbers of now it goes through', r8.get('ok') is False and r8.get('code') == 'changed' and '1 מנות' in r8.get('error', '') and r9.get('renewed') and A().get('delta_lots') == 1., (r8, r9))
    # a request that waits for its approval by another button: the governance request of the harvest, made before it, does not end it
    E.route_ask('harvest_real', 'main'); h = 'route:harvest_real:main'; t = float(pend(E)[h]['asked']); E.route_gov_approval('harvest_real:main', dict(asked=t - 100.)); a = h in pend(E); E.route_gov_approval('harvest_real:main', dict(asked=t + 100.)); check('R9. an approval that comes from another request of his ends a route\'s request that is older than it, and not one he made after it', a and h not in pend(E), (a, list(pend(E))))
    # the switch off
    E.conf.setdefault('engine_safety', {})['route_last_word'] = False; E.conf['params'] = {'envelope.delta_lots': 1.}; ask(50.); p = dict(pend(E)[k]); r = ask(3.); o1 = pend(E)[k] == p and r.get('already') and 'dropped' not in r; E.conf['params'] = {'envelope.delta_lots': 1.}; r = ask(1.); o2 = r.get('renewed') and k in pend(E) and 'note' not in r
    check('R10. with engine_safety.route_last_word off: the first request stays with its own numbers, also after a later approval, as before', o1 and o2, (o1, o2, r))
    ended = {}
    for sw in (False, True):
        E.conf['engine_safety']['route_last_word'] = sw; E.conf['params'] = {'envelope.delta_lots': 60. + sw}; ask(60. + sw); w = k in pend(E); r = E.env_route_set(dict(route='one_real', revoke=True)); ended[sw] = (w, k in pend(E), bool(r.get('ok')), A().get('state'))
    check('R14. ending an approval ends the request of the same route that still waits, with the switch off too', all(v == (True, False, True, 'revoked') for v in ended.values()), ended)


def _shift(E, k, h):
    """the request was made h hours earlier"""
    with E.GOV_LK:
        G = E._gov_load(); p = G['pending'][k]; f = lambda t: time.strftime('%Y-%m-%d %H:%M', time.gmtime(t)); p.update(asked=p['asked'] - round(h * 3600), at=p['at'] - round(h * 3600)); p.update(asked_s=f(p['asked']), at_s=f(p['at'])); E._gov_save(G)


def r_exper():
    """an experiment: another idea replaces the request that waits"""
    E, b, sim, x, plan, T, D0 = rig('sub'); mode(E, b, 'on'); b.st['core_mode'] = 'experiment'; b.st['experiment'] = dict(id='i1', state='on', budget_usd=200., loss_cap_pct=20.); q = lambda: E.route_clicked(b, 'experiment', {}, dict(ok=True)); A = lambda: E.env_approvals('sub').get('experiment') or {}; k = 'route:experiment:sub'
    q(); b.st['experiment'].update(budget_usd=500.); q(); w = dict(pend(E)[k]['args']['limits']); b.st['experiment'].update(id='i2', budget_usd=100.); g = q(); a = dict(A()); note = E.route_note(dict(ok=True), g)
    if k in pend(E): due(E, k)
    p = plan(); check('R11. a larger budget of experiment i1 waits, and i2 is started: its approval is in force at once and the request of i1 is gone, so a day later i2 still runs on its own approval (until this fix i1\'s came into force and i2 was refused)', w['idea'] == 'i1' and a.get('idea') == 'i2' and A().get('idea') == 'i2' and A().get('budget_usd') == 100. and not (p.get('experiment') or {}).get('refused') and g.get('dropped'), (w, a, A(), p.get('experiment'), note))
    # both of them wait (the route was revoked): the later idea replaces the earlier, with a clock of its own although its numbers are smaller
    E.env_route_set(dict(route='experiment', acct='sub', revoke=True)); q(); _shift(E, k, 5.); b.st['experiment'].update(id='i3', budget_usd=50.); g = q(); p = pend(E)[k]; n = E.route_note(dict(ok=True), g); check('R12. a request of another idea starts its own 24 hours also with smaller numbers, and the answer of the click names both', p['args']['limits']['idea'] == 'i3' and (float(p['at']) - time.time()) / 3600 > 23.9 and '50$' in n.get('note', '') and '100$' in n.get('note', '') and p['at_s'] in n.get('note', ''), (p, n))
    E.last_word('sub', 'x', route='experiment'); check('R13. the end of an experiment ends its request', k not in pend(E) and "last_word(bot.name,'הניסוי נעצר',route='experiment')" in open(os.path.join(APP, 'engine.py'), encoding='utf-8').read())


# ================================================================ X. an experiment whose own rule raises, and its loss cap (issue 4)
def x_rule():
    def go(case, m, off=False):
        E, b, sim, x, plan, T, D0 = rig('sub'); b.st['core_mode'] = 'experiment'; b.st['experiment'] = dict(id='i1', state='on', budget_usd=200., loss_cap_pct=20.); E.route_approval('experiment', 'sub', 'click'); mode(E, b, m); p = plan()
        for _ in range(20): SC.step(b, sim, plan=lambda: p, dt=20.)
        a = b.st['core']['btc']
        if 'revoked' in case: E.route_approval('experiment', 'sub', 'page', revoke=True)
        if 'demoted' in case: b.st['harm'] = dict(s={}, cards={}, pages=[], demoted=dict(experiment=dict(t=1)))
        if 'raises' in case:
            class F:
                def experiment_target(s, i, C): raise ValueError('the rule of the idea fails')
                def __getattr__(s, k): raise AttributeError(k)
            E.fac = lambda: F()
        p = plan()
        for _ in range(30): SC.step(b, sim, plan=lambda: p, dt=20.)
        e = p.get('envelope') or {}; return dict(a=round(a, 5), c=round(b.st['core']['btc'], 5), px=p.get('experiment'), why=(e.get('experiment') or {}).get('why'), codes=[c for c in e.get('codes') or [] if c[0] == 'experiment'])
    R = {(c, m): go(c, m) for c in ('raises', 'raises revoked', 'raises demoted', 'revoked', 'demoted') for m in ('on', 'shadow')}; R['raises', 'off'] = go('raises', 'off')
    check('X1. envelope on, an approved experiment (100% of its 200$) whose rule raises an error: a stale input. The core goes to V7ns\' target (25%) on the experiment\'s own dollars, and the plan says so with its own code (rule_error)', R['raises', 'on']['a'] == .004 and R['raises', 'on']['c'] == .001 and R['raises', 'on']['why'] == 'rule_error' and R['raises', 'on']['codes'] == [['experiment', 'rule_error']], R['raises', 'on'])
    check('X2. a revoked or a demoted approval gives the same whether the rule raises or not (demoted: in shadow too)', all(R['raises ' + c, m]['c'] == R[c, m]['c'] and R['raises ' + c, m]['why'] == R[c, m]['why'] == w for c, w in (('revoked', 'revoked'), ('demoted', 'harm')) for m in ('on', 'shadow')) and R['raises demoted', 'shadow']['c'] == .001, {k: (v['c'], v['why']) for k, v in R.items()})
    check('X3. in shadow it is recorded only: the plan carries no experiment and the core keeps its last, as with the envelope off', R['raises', 'shadow']['why'] == 'rule_error' and R['raises', 'shadow']['px'] is None and R['raises', 'off']['px'] is None and R['raises', 'off']['why'] is None and R['raises', 'shadow']['c'] == R['raises', 'off']['c'] == .004, (R['raises', 'shadow'], R['raises', 'off']))
    import envelope as EV
    check('X4. the reason has its words on the page', 'rule_error' in EV.WHY_HE and EV.WHY_HE['rule_error'] in EV.why_he([('experiment', 'rule_error')]))


def x_cap():
    """an experiment that has lost more than its cap ends in the next step, whatever the plan carries"""
    def go(has, env='shadow', sf=None, tw=True):
        LB, sim, x = SC.world(6, flat=True, btc=0., usd=1000.); b = SC.bot(LB, sim, x, cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False), chase_max_hours=.02), enforce=dict(envelope=env), safety=dict(kill_switch=False, **(sf or {}))); b.st['core'].update(btc=0.); b.st['core_mode'] = 'experiment'; b.st['experiment'] = dict(id='i1', state='on', budget_usd=400., loss_cap_pct=20.); b.save(); d = '2027-01-15'
        P = lambda e, t=True: dict(twin=SC.twin(0., d, sim) if t else {}, experiment=dict(id='i1', target=1., day=d) if e else None)
        for _ in range(30): SC.step(b, sim, dt=20., plan=P(True))
        a = b.st['core']['btc']; sim.shift(-3500.); n0 = len(x.orders_); t0 = sim.t; at = None
        for _ in range(30):
            SC.step(b, sim, dt=20., plan=P(has, tw))
            if at is None and b.st['experiment']['state'] == 'off': at = round(sim.t - t0)
        return dict(before=round(a, 5), left=round(b.st['core']['btc'], 5), state=b.st['experiment']['state'], at=at)
    R = {(h, e): go(h, e) for h in (True, False) for e in ('shadow', 'on')}; N = go(False, tw=False); O = go(False, sf=dict(exp_end_v7ns=False)); NO = go(False, 'on', tw=False)
    check('X5. an experiment on 400$ of an account that lost 35% of them (its cap is 20%): it ends in the next step and its BTC is sold, with the experiment in the plan and also when the plan carries none (its rule failed); until this fix the core kept it', all(v['before'] == .008 and v['left'] == 0. and v['state'] == 'off' and v['at'] <= 40 for v in R.values()), R)
    check('X6. ...and when the plan has no target of V7 either (a start in a new folder), with the envelope on too (until the last checks\' fix it was marked ended there and its BTC was not sold until a plan came); with the switch off (live.safety.exp_end_v7ns) it stays, as before', all(v['left'] == 0. and v['state'] == 'off' and v['at'] <= 40 for v in (N, NO)) and O['left'] == .008 and O['state'] == 'on', (N, NO, O))


# ================================================================ C. the control page: the answer is in the row in the same moment (the extra item)
PAGE = r"""// control.html's own script in a small DOM that knows the few selectors it uses; /api/control answers when the test says so
const fs=require('fs');const html=fs.readFileSync(process.argv[2],'utf8');const C=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const scr=[...html.matchAll(/<script(?![^>]*src=)[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).join('\n;\n');
const walk=(e,f,o=[])=>{for(const c of e.children){if(f(c))o.push(c);walk(c,f,o)}return o};
class El{constructor(tag,id){this.tagName=tag;this.id=id||'';this.children=[];this.style={};this.className='';this._t='';this.dataset={};this.value='';this.checked=false;this.files=[]}
 get textContent(){return this._t+this.children.map(c=>c.textContent).join('')} set textContent(v){this._t=String(v);this.children=[]}
 set innerHTML(v){this._t=''} get innerHTML(){return ''} append(...c){this.children.push(...c)} appendChild(c){this.children.push(c);return c} replaceChildren(...c){this.children=[...c]}
 setAttribute(){} addEventListener(){} remove(){} focus(){} querySelectorAll(s){return walk(this,x=>s==='.res'?String(x.className).split(' ')[0]==='res':s==='td[data-k]'?x.tagName==='td'&&'k' in x.dataset:false)} querySelector(s){return this.querySelectorAll(s)[0]||null}
 get classList(){return {add(){},remove(){},toggle(){},contains:()=>false}}}
const E={};for(const m of html.matchAll(/<(\w+)[^>]*\sid="([A-Za-z0-9_]+)"/g))E[m[2]]=new El(m[1].toLowerCase(),m[2]);
global.document={getElementById:i=>E[i]||(E[i]=new El('div',i)),createElement:t=>new El(t),createElementNS:(n,t)=>new El(t),querySelectorAll:s=>s.startsWith('#groups ')?E.groups.querySelectorAll(s.slice(8)):[],querySelector:()=>null,body:new El('body'),addEventListener(){}};
global.window={addEventListener(){}};global.location={hash:'',search:'',pathname:'/control'};global.setInterval=()=>0;global.setTimeout=()=>0;global.clearTimeout=()=>{};global.localStorage={getItem:()=>null,setItem(){}};global.confirm=()=>true;global.alert=()=>{};
const Q=[],POSTS=[];let PA=null;                // the /api/control requests that wait for their answer; the click's
global.fetch=async(u,o)=>{u=String(u);if(o&&o.method==='POST'){POSTS.push([u,o.body?JSON.parse(o.body):null]);await new Promise(r=>{PA=r});return {status:200,ok:true,json:async()=>C.answer}}
 if(u.includes('/api/control')){const j=await new Promise(r=>Q.push(r));return {status:200,ok:true,json:async()=>j}}if(u.includes('/api/trail')&&C.trail)return {status:200,ok:true,json:async()=>C.trail};return {status:200,ok:true,json:async()=>({})}};
process.on('unhandledRejection',e=>{console.log(JSON.stringify({unhandled:String((e&&e.stack)||e)}));process.exit(3)});
try{(0,eval)(scr)}catch(e){console.log(JSON.stringify({evalerr:String(e)}));process.exit(2)}
const spin=async(n=12)=>{for(let i=0;i<n;i++)await new Promise(r=>setImmediate(r))};
(async()=>{await spin();const J=(n)=>{const c=JSON.parse(JSON.stringify(C.control));c.state[C.kind]=Object.assign({},c.state[C.kind],n);return c},row=()=>walk(E.groups,x=>x.tagName==='tr'&&x.children[0]&&x.children[0].textContent.startsWith(C.he))[0];
 const see=()=>{const t=row(),r=t.children[2].querySelectorAll('.res');return {state:t.children[1].textContent,res:r.map(x=>x.textContent),cls:r.map(x=>x.className),toast:E.toast.textContent}};const out={};
 global.approve=async(k,q)=>{(out.asked=out.asked||[]).push([k,q||null]);return 'T1'};
 Q.shift()(J(C.old));await spin();out.first=see();
 load();await spin();const s1=Q.shift();load();await spin();const s2=Q.shift();          // two redraws that start before the click
 const b=row().children[2].children.find(x=>x.tagName==='button');const p=b.onclick();await spin();out.sending=see();
 PA();await p;out.answered=see();                               // no redraw has run since the click
 s1(J(C.older));await spin();out.stale=see();                    // one of them is answered now
 load();await spin();while(Q.length)Q.shift()(J(C.new));await spin();out.redrawn=see();s2(J(C.old));await spin();out.late=see();          // and one after the next redraw
 if(C.trail){await routes();await spin();const t=walk(E.rtt,x=>x.tagName==='tr')[0];out.route=t.children[2].textContent;const bb=walk(t,x=>x.tagName==='button')[0];const n=POSTS.length,pp=bb.onclick();await spin();PA&&PA();await pp;out.post=POSTS[n];out.rtm=E.rtm.textContent}
 console.log(JSON.stringify(out))})();
"""


def c_page():
    node = shutil.which('node') or shutil.which('nodejs')
    if not node: check('C1. (node is not here: the page is checked by tests/test_v009_ui.py in CI)', True); return
    import consent as CN
    d = tempfile.mkdtemp(prefix='s2cpage_'); SC.HOMES.append(d); js = os.path.join(d, 'p.js'); cf = os.path.join(d, 'c.json'); open(js, 'w', encoding='utf-8').write(PAGE); K = 'swing_real' if 'swing_real' in CN.KINDS else next(iter(CN.KINDS))
    src = open(os.path.join(APP, 'control.html'), encoding='utf-8').read(); import re
    K = 'loss_stop' if re.search(r'\bloss_stop:\{', src) and 'loss_stop' in CN.KINDS else K; g = CN.KINDS[K].get('group', 'g') if isinstance(CN.KINDS[K], dict) else 'g'
    env = dict(mode='on', routes=[dict(route='one_real', he='ההחלטה האחת', state='ok', expires=2e9, limits_he='סטייה של עד 1 מנות', say='לאשר? 3 מנות', wait='2027-01-02 10:00', wait_he='סטייה של עד 3 מנות', now=dict(delta_lots=3., turn_max=1.))], plan={})
    C = dict(kind=K, he='השורה', control=dict(ok=True, consent=dict(kinds={K: dict(he='השורה', group='g', what='x')}, groups=[dict(key='g', he='g')]), state={K: {}}, log=[], acct='main'), old=dict(mode='shadow', on=False), older=dict(mode='on', on=True), new=dict(mode='on', on=True), answer=dict(ok=True, pending=True, at='2027-01-02 10:00', asked='2027-01-01 10:00', limits_he='סטייה של עד 3 מנות', dropped='סטייה של עד 50 מנות', clock_kept=True),
             trail=dict(envelope=dict(main=env), sleeves=dict(main=dict(inventory=[dict(route='one_real', he='ההחלטה האחת', rule='one', state='live', state_he='חי', purpose='p')])), sendpath=dict(main={})))
    json.dump(C, open(cf, 'w', encoding='utf-8'), ensure_ascii=False); r = subprocess.run([node, js, os.path.join(APP, 'control.html'), cf], capture_output=True, text=True, encoding='utf-8', timeout=120)
    try: o = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: o = dict(err=(r.stdout + r.stderr)[-1200:])
    s, a, z, w, l = (o.get(k_) or {} for k_ in ('sending', 'answered', 'stale', 'redrawn', 'late'))
    check('C1. a click in the control page: "sending" and then the answer are in the row in the same moment as in the note at the bottom, before any redraw, in one place that is replaced', s.get('res') == [s.get('toast')] and 'שולח' in str(s.get('toast')) and a.get('res') == [a.get('toast')] and 'ממתין' in str(a.get('toast')), o)
    check('C2. a redraw whose request started before the click does not take the answer away or put an older state over it, neither at once nor after the next one, which draws the new state and the same answer', z.get('res') == w.get('res') == l.get('res') == a.get('res') and z.get('state') == a.get('state') and w.get('state') != a.get('state') and l.get('state') == w.get('state'), o)
    check('C3. the answer names the numbers that come into force and the hour, and the request that was dropped', all(t in str(a.get('toast')) for t in ('3 מנות', '50 מנות', '2027-01-02 10:00', 'השעון שלה נשמר')), a)
    check('C4. the row of a route shows the waiting request with its own numbers and its time, and the click sends the numbers that were shown', all(t in str(o.get('route')) for t in ('אישור חדש ממתין', '3 מנות', '2027-01-02 10:00')) and (o.get('post') or [0, {}])[1].get('seen') == dict(delta_lots=3, turn_max=1), (o.get('route'), o.get('post')))


# ================================================================ Z. the documents
def z_doc():
    d = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); D = d['_doc_V0.11']; import livebot as LB, policy as POL
    check('Z1. the switches of this round are on by default, in the example, explained, and on the rules page', all(d['live']['safety'].get(k) is True and LB.V006_SAFE[k][0] is True and ('live.safety.' + k) in D for k in ('liq_parts', 'exit_cash_check')) and d['engine_safety'].get('route_last_word') is True and 'engine_safety.route_last_word' in D and 'engine_safety.route_last_word' in POL.registry('engine'))
    check('Z2. the two numbers of this round are parameters, marked as not calibrated, and named in the example', all(k in POL.PARAMS for k in ('send.exit_points', 'send.cash_tol_pct')) and 'exit_points, 30' in D['param.*'] and 'cash_tol_pct, 2' in D['param.*'])
    check('Z3. the texts say that in the unclear case the second sale can be made of the owner\'s own BTC, at most the size of the first', 'מהביטקוין שלך' in D['live.safety.exit_cash_check'] and 'לכל היותר בגודל של המכירה הראשונה' in D['live.safety.exit_cash_check'] and 'לכל היותר בגודל של הראשונה' in D['enforce.lookup_before_resend'])


sect('press', l_press)
sect('core', l_core)
sect('share', l_share)
sect('tries', l_tries)
sect('liqoff', l_off)
sect('cash', d_cash)
sect('booking', e_booking)
sect('gap', e_gap)
sect('known', e_known)
sect('start', e_start)
sect('text', e_text)
sect('routes', r_routes)
sect('exper', r_exper)
sect('rule', x_rule)
sect('cap', x_cap)
sect('page', c_page)
sect('doc', z_doc)
if __name__ == '__main__':
    SC.cleanup(); print('\n' + ('ALL PASS' if not FAILED else f'{len(FAILED)} FAILED: ' + '; '.join(FAILED)[:2000])); sys.exit(1 if FAILED else 0)
