"""V0.11, the independent last checks of rules, pages and texts (batch FINB): one part for each finding. No internet, no keys, no real orders; synthetic prices only (no
stored market data is read; nothing here computes on a day after 2025-12-08).

Each section stands alone. B = the balance is confirmed before it stops the account (THIRD-T10); X = the waiting time of a limit: the study's clock, a proposal instead of a
change, the way back (OWN-1); G = the numbers a waiting approval was asked with, an experiment that ended (S2C-B2, S2C-B6); C = the checks that were missing (S2C-B5);
T = the texts of the rules page and of the messages (S2C-B7); D = the legal pages (THIRD-T7, THIRD-T8); Z = the switches. The checks of the comments (THIRD-T1) and of the
value the AI supervisor reads (THIRD-T6) stand beside the older ones in test_v011_third.py (K1b, K2b)."""
import os, sys, json, time, shutil, collections, random, re, tempfile
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
# the helpers of the first fix round's file (check, sect, blocks...), without its sections
_p = os.path.join(here, 'test_v011_s2c_fix.py'); _s = open(_p, encoding='utf-8').read(); _g = {'__file__': _p, '__name__': 's2c_fix_helpers'}
exec(compile(_s[:_s.index("\nsect('")], _p, 'exec'), _g)
globals().update({k: _g[k] for k in ('SC', 'FAILED', 'check', 'sect', 'blocks', 'sent')})


def lone(sleeves=None, manual=0., safety=None, enforce=None, cfg=None, usd=100000., seed=3, flat=True, halt='stop', **cex):
    """a real-money executor on the in-process exchange, with no sleeve of its own running: the test makes the chases. sleeves: {core|lab|bid: BTC}"""
    q = dict(sleeves or dict(lab=.5)); LB, sim, x = SC.world(seed, flat=flat, btc=sum(q.values()) + manual, usd=usd, **cex)
    b = SC.bot(LB, sim, x, cfg=dict(dict(chase_max_hours=1., chase_minutes=15, sleeves=dict(core=False, bid=False, swing=False, lab=False)), **(cfg or {})), enforce=enforce, safety=dict(dict(kill_switch=False), **(safety or {})), halt_mode=halt)
    b.st['core']['btc'] = q.get('core', 0.); b.st['lab']['lot'] = q.get('lab', 0.)
    if q.get('bid'): b.st['bid'].update(lot=q['bid'], state='exiting')
    if manual: b.st['manual'].update(lot=manual, keep=manual)
    b.save(); b.told = []; b.notify = lambda t, _b=b, _s=sim: _b.told.append((_s.t, str(t))); SC.step(b, sim); b._boot -= 3600.; return LB, sim, x, b          # (running for an hour: in the first five minutes after a start a difference waits, live.safety.own_fill_book, test_v011_look3)


def ev(b, *w): return [str(e.get('text')) for e in b.st['events'] if all(z in str(e.get('text')) for z in w)]
def gap(b, x): return round(x.btc - b._books_btc(), 8)
def halts(b): return [h['kind'] for h in b.st['halts']]
MIS = 'לא תואם לספרי הבוט'


# ================================================================ B. a difference of the balance is confirmed before it stops the account (THIRD-T10)
def fills_between(halt='stop', on=True, n=3, q=(.05, .06, .07), points=None, late=False):
    """the core, the lab and the range leave as resting limits; in each of n steps in a row another of their orders fills after the open orders were read and before the balance
    is: the exchange holds less than the books in every one of those steps, each time by another order. A fourth exit (the lab's second) starts after them.
    late: the last of the n fills in two halves, the second right after the balance was read: the balance of that step is already old when the orders are read again"""
    LB, sim, x, b = lone(dict(core=q[0], lab=q[1] + .08, bid=q[2]), halt=halt, safety=dict(balance_confirm=on))
    for s, z in zip(('core', 'lab', 'bid'), q): b._new_chase(s, 'sell', z, urgent=False)
    for _ in range(3): SC.step(b, sim)
    rest = [o for o in x.orders_ if o['status'] == 'NEW' and o['side'] == 'SELL']; assert len(rest) == 3, [o['status'] for o in x.orders_]
    todo = list(rest)[:n]; bal = x.balances; x.points = points; seen = []
    def balances(a):
        if todo and (not seen or seen[-1] != b._step_i):      # (one a step: the second read of a step finds nothing new)
            seen.append(b._step_i); o = todo.pop(0); h = round(o['qty'] / 2, 8) if late and not todo else o['qty']; x._fill(o, h, o['price']); r = bal(a)
            if h != o['qty']: x._fill(o, round(o['qty'] - h, 8), o['price'])
            return r
        return bal(a)
    x.balances = balances; b._bal_t = 0; diffs = []
    for i in range(3): SC.step(b, sim); diffs.append(round((b.st.get('reconcile') or {}).get('diff') or 0., 8))
    mid = (halts(b), list(b.st.get('warnings') or {}), len([t for _, t in b.told if MIS in t]))
    if 'balance' not in halts(b): b._new_chase('lab', 'sell', .08, urgent=True)
    for _ in range(12): SC.step(b, sim)
    return dict(diffs=diffs, stop=mid[0], warn=mid[1], pushed=mid[2], left=round(b.st['lab']['lot'], 8), gap=gap(b, x), mode=b.st['mode'], steps=seen, b=b, x=x, sim=sim)


def b_false():
    slim = lambda r: {k: v for k, v in r.items() if k not in ('b', 'x', 'sim')}
    R = {(h, on): fills_between(h, on) for h in ('stop', 'entry', 'warn') for on in (True, False)}
    check('B1. three steps in a row in which another resting sale filled between the read of the orders and the read of the balance: each step alone looks like missing bitcoin; the orders are read again before the balance is believed, so nothing stops, nothing is warned of and the last exit goes out; '
          'the books are the exchange\'s (stop, entry and warn alike)', all(not r['stop'] and 'balance' not in r['warn'] and not r['pushed'] and r['left'] < 2e-8 and r['gap'] == 0. and len(r['steps']) == 3 for (h, on), r in R.items() if on), {k: slim(v) for k, v in R.items() if k[1]})
    o = R['stop', False]; w = R['warn', False]
    check('B2. ...live.safety.balance_confirm off = as before: the same three steps stop the account with the last exit unsold (and in warn mode a false warning is pushed, while the exit goes on)', 'balance' in o['stop'] and o['left'] > .07 and o['pushed'] == 1 and 'balance' in w['warn'] and w['pushed'] == 1 and w['left'] < 2e-8, {k: slim(v) for k, v in R.items() if not k[1]})
    H = {h: fills_between(h, late=True) for h in ('stop', 'warn')}
    check('B10. ...also when the last of them fills in two halves and the second half comes right after the balance was read: the orders that are read again hold a sale that this balance does not, so the balance is read again after them', all(not r['stop'] and 'balance' not in r['warn'] and not r['pushed'] and r['left'] < 2e-8 and r['gap'] == 0. and len(r['steps']) == 3 for r in H.values()), {k: slim(v) for k, v in H.items()})


def b_unbooked():
    """a resting sale fills, and writing it into the books fails for a while (a full disk): the bitcoin is not missing, its sale is known and waits for the books"""
    R = {}
    for halt in ('stop', 'warn'):
        for half in (False, True):
            LB, sim, x, b = lone(dict(core=.05, lab=.2), halt=halt); b._new_chase('core', 'sell', .05, urgent=False)
            for _ in range(3): SC.step(b, sim)
            o = next(o for o in x.orders_ if o['side'] == 'SELL'); u = b._update0; n = [0]

            def broken(rec, a):
                if rec.get('cid') == o['cid'] and n[0] < 9: n[0] += 1; raise OSError('No space left on device')
                return u(rec, a)
            b._update0 = broken; x._fill(o, round(o['qty'] / 2, 8) if half else o['qty'], o['price']); d = []
            for _ in range(20): SC.step(b, sim); d.append(gap(b, x))
            R[halt, half] = (n[0], min(d), halts(b), 'balance' in (b.st.get('warnings') or {}), len([1 for _, t in b.told if MIS in t]), d[-1])
    check('B12b. a sale that filled and could not be written into the books for nine tries: the difference is that sale, so nothing stops and nothing is warned of, and the books are right once it is written', all(v[0] == 9 and v[1] < -.02 and not v[2] and not v[3] and not v[4] and v[5] == 0. for v in R.values()), R)


def loss(pieces, on=True, halt='stop', fail=None, points=None, every=1, steps=60, tol=None, exit_=False):
    """.1 BTC leaves the exchange without the bot (in `pieces`, one every `every` steps). fail(x, b, i): what the exchange does not answer. Returns the steps from the first piece to the stop (None: no stop)"""
    LB, sim, x, b = lone(dict(core=.3, lab=.2), halt=halt, safety=dict(balance_confirm=on)); b.st['flows_seen'] = True
    for _ in range(4): SC.step(b, sim)
    if points is not None: x.points = float(points); x.pt_t = sim.t
    t0 = sim.t; at = first = None; k = 0; pub = []
    for i in range(steps):
        if k < pieces and i % every == 0: x.btc -= .1 / pieces; k += 1
        if fail: fail(x, b, i)
        SC.step(b, sim)
        if first is None and b._streak >= 1: first = sim.t
        if at is None and ('balance' in halts(b) or 'balance' in (b.st.get('warnings') or {})): at = (i + 1, round(sim.t - t0), round(sim.t - (first or sim.t)))
        if at: break
    return dict(at=at, pushed=len([t for _, t in b.told if MIS in t]), b=b, x=x, sim=sim)


def b_real():
    A = {(p, ev_, on): loss(p, on, every=ev_)['at'] for p, ev_ in ((1, 1), (5, 1), (5, 2)) for on in (True, False)}
    check('B3. bitcoin that really left the exchange still stops the account: .1 BTC at once, in five pieces one a step and in five pieces one every two steps; the stop comes at most one step later than without the confirmation', all(A[p, e, True] and A[p, e, False] and A[p, e, True][0] <= A[p, e, False][0] + 1 for p, e in ((1, 1), (5, 1), (5, 2))), A)
    H = {(h, on): loss(1, on, halt=h) for h in ('warn', 'entry') for on in (True, False)}; t_ = {h: [[t for _, t in H[h, on]['b'].told if MIS in t] for on in (True, False)] for h in ('warn', 'entry')}
    check('B4. ...in warn and entry mode the confirmed difference is told as before, in the same words', all(v['at'] for v in H.values()) and all(a and a == c for a, c in t_.values()) and 'balance' in halts(H['entry', True]['b']) and 'balance' in (H['warn', True]['b'].st.get('warnings') or {}), ({h: v['at'] for h, v in H.items()}, t_))
    n = H['warn', True]['b']; x, sim = H['warn', True]['x'], H['warn', True]['sim']; c0 = len(x.calls_log); [SC.step(n, sim) for _ in range(12)]; told = [c for _, c in x.calls_log[c0:] if c == 'get_my_orders:open']
    check('B5. while that warning stands the difference is not read again at every step (one read of the open orders a step, as without a difference)', len(told) <= 13, len(told))
    # the times of the balance reads from the loss on, with the confirmation and without it
    def reads(on):
        r = loss(1, on, halt='warn'); b, x, sim = r['b'], r['x'], r['sim']; t0 = sim.t; i = len(x.calls_log); [SC.step(b, sim) for _ in range(20)]; return [round(t - t0, 1) for t, c in x.calls_log[i:] if c == 'get_my_account_status_v3'], b.st['gap0']['ok'], r['at']
    a, c = reads(True), reads(False); check('B11. a confirmed difference leaves nothing else behind: the balance is read at the same times after it, and what the books take as nobody\'s bitcoin is taken in the same step', a == c and len(a[0]) >= 4, (a, c))


def b_silent():
    # the reads the confirmation needs are not answered: the open orders (from the third difference on), or the lookup of one resting order that is not listed any more
    def orders_off(x, b, i):
        if b._streak >= 2 and not x.__dict__.get('_cut'):
            x._cut = True; f = b.venue.open_orders; b.venue._n = 0
            def open_orders(*a, **k):
                import inspect
                if any(z.function == '_bal_confirm' for z in inspect.stack()[1:4]): b.venue._n += 1; raise x.CX.CexError('get_my_orders: timeout', action='get_my_orders', retry=True)
                return f(*a, **k)
            b.venue.open_orders = open_orders
    r = loss(1, True, fail=orders_off); off = loss(1, False)['at']
    check('B6. the confirmation gets no answer: it is asked again at every step and the stop comes five minutes after the first difference, as it would have without it (a real loss is never kept quiet)', r['at'] and 300 <= r['at'][2] <= 320 and r['x'].__dict__.get('_cut') and r['b'].venue._n > 20 and off[2] <= 30, (r['at'], off, getattr(r['b'].venue, '_n', None)))
    # the points of the key: with fewer than the exits' own share left the two reads wait; an exit of the same minute goes out before them
    asked = []; import inspect
    def poor(x, b, i):
        x.points = min(x.points, 34.); x.pt_t = b.clock() + 10.
        if b.venue.__dict__.get('_seen'): return
        f = b.venue.open_orders; b.venue._seen = True          # (which reads of the open orders are the confirmation's, and when)
        b.venue.open_orders = lambda *a, **k: (asked.append(b.clock()) if any(z.function == '_bal_confirm' for z in inspect.stack()[1:4]) else None, f(*a, **k))[1]
    r = loss(1, True, fail=poor, points=34.); b, x = r['b'], r['x']; end = r['sim'].t; asked1 = list(asked)
    check('B7. with only the points left that are kept for exits (param.send.exit_points) the confirmation waits; the stop still comes five minutes after the first difference', r['at'] and 300 <= r['at'][2] <= 330, (r['at'], x.points))
    check('B7b. ...and it asks the exchange for nothing before that', r['at'] and all(end - t < 30. for t in asked1), (r['at'], [round(end - t) for t in asked1]))
    LB, sim, x, b = lone(dict(core=.3, lab=.2)); [SC.step(b, sim) for _ in range(4)]; x.points = 34.; x.pt_t = sim.t; x.btc -= .1; out = []
    b._new_chase('lab', 'sell', .1, urgent=True)
    for i in range(6): poor(x, b, i); SC.step(b, sim); out.append((round(sum(o['true'] for o in x.orders_ if o['side'] == 'SELL'), 8), halts(b), b._streak))
    check('B8. ...and an exit that is due in those steps is sent before them', out[0][0] == .1 or out[1][0] == .1, out)


def b_wait():
    """the confirmation cannot be read (the points are the exits' own): what goes out until it can, or until the five minutes are over"""
    def go(halt, on, end=None):
        LB, sim, x, b = lone(dict(core=.3, lab=.2), halt=halt, safety=dict(balance_confirm=on)); b.st['flows_seen'] = True; [SC.step(b, sim) for _ in range(4)]; x.btc -= .1; x.points = 34.; n0 = len(x.orders_); at = None
        for i in range(24):
            if end is None or i < end: x.points = min(x.points, 34.); x.pt_t = b.clock() + 10.
            elif i == end: x.btc += .1; x.points = 200.; x.pt_t = sim.t; b._bal_t = 0          # (what was missing is there again, and there are points: the next reads find nothing)
            SC.step(b, sim)
            if at is None and (b._streak >= 3 or 'balance' in halts(b)): at = i; gate = (b._entry_gate('lab') or (None,))[0], b.blocked(entry=True); b._new_chase('lab', 'buy', .05, urgent=True); b._new_chase('core', 'sell', .1, urgent=True)
        S = lambda s: round(sum(o['true'] for o in x.orders_[n0:] if o['side'] == s and o['cid'].startswith('bl')), 8); return dict(at=at, gate=gate, buy=S('BUY'), sell=S('SELL'), halts=halts(b))
    R = {(h, on): go(h, on) for h in ('stop', 'entry', 'warn') for on in (True, False)}; back = go('stop', True, end=12)
    check('B12. until the difference is confirmed no new entry is let through in stop and entry mode, as under the block it waits for; in stop mode no buy goes out at all, and an exit does; once the reads find nothing missing the buy goes out too',
          all(R[h, True]['at'] is not None and not R[h, True]['halts'] and R[h, True]['gate'] == ('halt_entry', True) and R[h, False]['gate'][1] and R[h, True]['sell'] == .1 for h in ('stop', 'entry')) and R['stop', True]['buy'] == 0. and back['buy'] == .05 and not back['halts'], (R, back))
    check('B13. ...and nothing that went out without the confirmation is held by it: in every mode the buy already under way and the exit go out at least as before, and in warn mode no entry is refused',
          all(R[h, True][s] >= R[h, False][s] for h in ('stop', 'entry', 'warn') for s in ('buy', 'sell')) and R['entry', True]['buy'] == .05 and R['warn', True]['gate'] == (None, False), R)


def b_random():
    # random schedules: three exits in pieces with fills at random moments of a step (before the orders are read, between the two reads, after both), the key's points on, stop mode
    bad = []; off = 0; n = 40
    for on in (True, False):
        for seed in range(n):
            r = random.Random(seed * 31 + 7); q = {s: round(r.uniform(.02, .12), 4) for s in ('core', 'lab', 'bid')}
            LB, sim, x, b = lone(q, seed=seed, safety=dict(balance_confirm=on), cfg=dict(max_order_usd=r.choice((0., 1200., 2500.))))
            for s in q: b._new_chase(s, 'sell', q[s], urgent=False)
            x.points = 200.; x.pt_t = sim.t; bal = x.balances; p_ = r.choice((.3, .6, .9))
            def hit(p):
                L = [o for o in x.orders_ if o['status'] == 'NEW' and o['side'] == 'SELL' and o['price']]
                if L and r.random() < p: o = r.choice(L); x._fill(o, o['qty'] if r.random() < .8 else round(o['qty'] * r.random(), 8), o['price'])
            seen = [None]
            def balances(a):                             # (the two reads of the confirmation follow each other at once: only the step's own read has time for a fill before it)
                if seen[0] != b._step_i: seen[0] = b._step_i; hit(p_)
                return bal(a)
            x.balances = balances; b._bal_t = 0
            for _ in range(150): SC.step(b, sim); hit(.1)
            x.balances = bal; [SC.step(b, sim) for _ in range(6)]
            if 'balance' in halts(b) or gap(b, x) or (on and any(MIS in t for _, t in b.told)): off += not on; bad += [(seed, halts(b), gap(b, x))] if on else []
            shutil.rmtree(b.home, ignore_errors=True)
    check(f'B9. {n} random schedules (three exits in pieces, fills between any two reads, the key\'s 200 points): no false stop and no false message; without the confirmation some of the same schedules stop', not bad and off >= 3, (bad[:5], off))


# ---- second fix round: the order that filled has ENDED, and its record shows the fill later than the balance does (a model of the exchange, not a measurement of it)
def parts(q, halt='stop', on=True, late=25., share=.6, mo=1000., points=None, loss_at=None, seed=3, steps=70, more=None, stop=None, rnd=None, safety=None, hold=None):
    """exits in many immediate pieces: the exchange fills `share` of each and ends it, the balance has the fill at once and the record of the order shows it `late` seconds after it (a number, or
    late(i, rnd); None = at once). hold: BTC of sleeves that are not sold. loss_at: .01 BTC leaves the exchange without the bot before this step. more(b, x, sim, i) runs after step i; stop: leave the loop at the first balance message"""
    LB, sim, x, b = lone(dict(q, **(hold or {})), halt=halt, seed=seed, safety=dict(dict(balance_confirm=on), **(safety or {})), cfg=dict(max_order_usd=mo, chase_max_hours=0.)); b.st['flows_seen'] = True; rc, r = x._receive, rnd or random.Random(seed); n = [0]
    def receive(t, a):
        if a['tif'] != 'IOC' or a['side'] != 'SELL' or (b.st['orders'].get(a['cid']) or {}).get('sleeve') == 'liq': return rc(t, a)
        f0 = x._fill; d = late(n[0], r) if callable(late) else late; s_ = share(r) if callable(share) else share; n[0] += 1
        def fill(o, z, px, record=True):
            z = round(o['qty'] * s_, 8); f0(o, z, px, d is None)
            if d is not None and z > 0: x.late.append((sim.t + d, o, z))
        x._fill = fill
        try: o = rc(t, a)
        finally: x._fill = f0
        if o['status'] in ('NEW', 'PARTIALLY_FILLED'): o['status'] = 'CANCELLED'
        return o
    x._receive = receive; call = x._call
    def tick(*a, **k): sim.t += .05; return call(*a, **k)          # (time moves with every request, as at the exchange: a balance read before an order in the same step is older than its end)
    x._call = tick; x.points = points; x.pt_t = sim.t; t0 = sim.t; lost = first = at = None; waits = 0; n0 = len(x.orders_)
    for s, z in q.items(): b._new_chase(s, 'sell', z, urgent=False)
    for i in range(steps):
        if loss_at is not None and i == loss_at: x.btc = round(x.btc - .01, 8); lost = sim.t
        SC.step(b, sim); waits += bool(b.__dict__.get('_bal_wait'))
        if first is None and b._streak and (lost is not None or loss_at is None): first = sim.t
        if more: more(b, x, sim, i)
        if at is None and ('balance' in halts(b) or 'balance' in (b.st.get('warnings') or {})): at = sim.t
        if at is not None and stop: break
    S = [o for o in x.orders_[n0:] if o['side'] == 'SELL']; told = [t for _, t in b.told if MIS in t]
    return dict(halts=halts(b), warn=list(b.st.get('warnings') or {}), told=len(told), left=round(sum(max(float(c['qty']) - float(c.get('filled') or 0.), 0.) for c in b.st['chases'].values()), 8), gap=gap(b, x), n=len(S), waits=waits, sold=round(sum(o['true'] for o in S), 8),
                stop_after=None if at is None or lost is None else round(at - lost), counted=None if at is None or first is None else round(at - first), sizes=[(round(o['t'] - t0), o['qty']) for o in S], b=b, x=x, sim=sim, t0=t0)


def slim(r): return {k: v for k, v in r.items() if k not in ('b', 'x', 'sim', 'sizes', 't0')}


def b_late():
    Q = dict(core=.12, lab=.08); R = {(h, on): parts(Q, h, on) for h in ('stop', 'entry', 'warn') for on in (True, False)}
    check('B14. an exit in many pieces, each of them ended with a rest and shown as filled only 25 seconds after the balance shows it: the ended orders are read again and what filled is booked before the balance is believed, so nothing stops, nothing is warned of and the exit ends with the books of the exchange (stop, entry and warn alike)',
          all('balance' not in r['halts'] and 'balance' not in r['warn'] and not r['told'] and r['left'] < 1e-3 and r['gap'] == 0. and r['n'] >= 8 for (h, on), r in R.items() if on), {k: slim(v) for k, v in R.items() if k[1]})
    check('B15. ...live.safety.balance_confirm off = as before: the same exit is stopped before its end (stop mode), a false block of new buys is told (entry), a false warning is pushed (warn)',
          'balance' in R['stop', False]['halts'] and R['stop', False]['sold'] < .195 < R['stop', True]['sold'] and 'balance' in R['entry', False]['halts'] and 'balance' in R['warn', False]['warn'] and all(R[h, False]['told'] for h in ('stop', 'entry', 'warn')), {k: slim(v) for k, v in R.items() if not k[1]})
    a, c = (R['warn', on]['sizes'] for on in (True, False)); sent_ = lambda L, u: sum(z for v, z in L if v <= u); check('B16. ...and the exit itself never waits for that reading: at no second has less of it been sent with the confirmation than without it (warn mode, where nothing is held; the reads can only show an earlier piece sooner)',
          all(sent_(a, u) >= sent_(c, u) - 1e-9 for u in range(0, 330, 10)) and len(a) >= 15, (a, c))
    L = {d: parts(Q, 'stop', True, late=d) for d in (3., 12., 22., 29.)}; check('B17. ...whatever the delay is inside param.gate.settle_s (3, 12, 22 and 29 seconds)', all(not r['halts'] and not r['told'] and r['gap'] == 0. for r in L.values()), {d: slim(r) for d, r in L.items()})
    z = parts(Q, 'stop', True, late=lambda i, r: 55.); z0 = parts(Q, 'stop', True, late=lambda i, r: 55., safety=dict(own_fill_book=False)); check('B18. records that come 55 seconds late: the exchange\'s list of finished orders is read before the stop, and what it shows by then is booked (live.safety.own_fill_book; off: such a record cannot be told from bitcoin that is gone, and stops the account); the limit is named in KNOWN_LIMITS', not z['halts'] and z['gap'] == 0. and 'balance' in z0['halts'] and 'settle_s' in open(os.path.join(APP, '..', 'KNOWN_LIMITS.txt'), encoding='utf-8').read(), slim(z))


def b_late_loss():
    """a real loss in the middle of an exit in many pieces: every piece ends with a rest, so at every moment some ended order is still inside its param.gate.settle_s"""
    T = {}
    for name, k in dict(shown=dict(late=None), late=dict(late=25.), points=dict(late=25., points=200.), three=dict(late=20., points=200., q=dict(core=.3, lab=.25, bid=.25)), entry=dict(late=25., halt='entry'), warn=dict(late=25., halt='warn')).items():
        k = dict(k); q = k.pop('q', dict(core=.3, lab=.3)); T[name] = parts(q, k.pop('halt', 'stop'), True, share=.5, mo=600., loss_at=4, steps=60, stop=True, **k)
    W = max(r['stop_after'] or 9e9 for r in T.values())
    check(f'B19. .01 BTC that really left the exchange in the middle of an exit in many pieces stops the account (or blocks, or warns) at the limit at the latest, five minutes after the first difference, whatever the pieces that go on going out say: the longest time from the loss was {W} seconds, and the exit went on selling until then',
          all(r['stop_after'] is not None and r['stop_after'] <= 340 and r['counted'] <= 320 and r['told'] and (r['n'] >= 15 or r['stop_after'] < 200) for r in T.values()) and W >= 290, {k: (v['stop_after'], v['counted'], v['n'], v['told']) for k, v in T.items()})
    # an order without any answer in the middle of the wait: the comparison skips that step, as before, and the five minutes are not counted anew
    def unknown(b, x, sim, i):
        if i == 18: b.st['orders']['zz1'] = dict(cid='zz1', sleeve='lab', side='sell', qty=.001, status='unknown', final=False, filled=0., t=b.clock(), placed=b.clock(), price=50000.); b._order_lookup = (lambda f: lambda c, r: (None, None) if c == 'zz1' else f(c, r))(b._order_lookup)
        if i == 20: b.st['orders'].pop('zz1', None)
    r = parts(dict(core=.3, lab=.3), 'stop', True, late=None, share=.5, mo=600., loss_at=4, steps=70, stop=True, more=unknown); v = parts(dict(core=.3, lab=.3), 'stop', True, late=None, share=.5, mo=600., loss_at=4, steps=70, stop=True, more=lambda b, x, sim, i: unknown(b, x, sim, i - 10) if i != 30 else None)
    check('B20. ...an order without an answer in the middle of that wait does not begin the five minutes again, and one that stays without an answer does not push the limit', all(z['stop_after'] is not None and z['stop_after'] <= 350 for z in (r, v)) and 'zz1' in v['b'].st['orders'], (slim(r), slim(v)))


def b_late_exits():
    """what goes out while the confirmation waits for an ended order, and what it reads when the key's points are only the exits' own"""
    import inspect
    def go(on, act, halt='stop'):
        out = []
        def more(b, x, sim, i):
            if i == 14: out.append((b.__dict__.get('_bal_wait'), len(x.orders_))); act(b)
        r = parts(dict(core=.3, lab=.2), halt, on, late=None, share=.5, mo=600., loss_at=4, steps=24, more=more, hold=dict(bid=.0123)); x = r['x']; k = out[0][1]
        return dict(wait=out[0][0], buy=round(sum(o['true'] for o in x.orders_[k:] if o['side'] == 'BUY'), 8), bid=round(sum(o['true'] for o in x.orders_[k:] if (r['b'].st['orders'].get(o['cid']) or {}).get('sleeve') == 'bid'), 8), sold=round(sum(o['true'] for o in x.orders_[k:] if o['side'] == 'SELL'), 8), halts=r['halts'], b=r['b'], x=x)
    A = go(True, lambda b: (b._new_chase('lab', 'buy', .01, urgent=True), b._new_chase('bid', 'sell', .0123, urgent=True)))
    check('B21. while an ended order is waited for: a buy does not go out (stop mode), a new sale and the pieces of the exits do', A['wait'] == 'stop' and A['buy'] == 0. and A['bid'] > 0. and A['sold'] > .05 and 'balance' not in A['halts'], {k: v for k, v in A.items() if k not in ('b', 'x')})
    B = go(True, lambda b: b.liquidate('מכור הכול'))
    check('B22. ...and an emergency sale starts at once and sells everything', B['wait'] == 'stop' and B['b'].st.get('core', {}).get('btc', 1.) + B['b'].st['lab']['lot'] + B['b'].st['bid'].get('lot', 0.) < .02, {k: v for k, v in B.items() if k not in ('b', 'x')})
    # the points: fewer than one read above the exits' share. The ended orders are not read by the confirmation, not even after the five minutes; the exits' pieces keep going out
    def poor(b, x, sim, i):
        x.points = (40., 66., 80., 90., 120.)[i % 5]; x.pt_t = sim.t + 10.
    reads = []
    def spy(b, x, sim, i):
        if i == 0:
            f = b._order_lookup
            def look(c, r, *a, **k):
                if any(z.function == '_bal_confirm' for z in inspect.stack()[1:3]): reads.append((sim.t, bool(r.get('final')), b._lk_left()))
                return f(c, r, *a, **k)
            b._order_lookup = look
        if i >= 6: poor(b, x, sim, i)
    r = parts(dict(core=.3, lab=.3), 'stop', True, late=None, share=.5, mo=600., points=200., loss_at=4, steps=60, stop=True, more=spy); E = [z for z in reads if z[1]]
    check('B23. ...a read of an ended order never takes a point that is kept for the exits (param.send.exit_points): every one of them was made with enough left for itself and for them; what does not fit is "not now", and the stop comes at the limit all the same', len(E) >= 5 and all(l >= 45. for _, _, l in E) and r['stop_after'] is not None and r['stop_after'] <= 350 and r['n'] >= 15, (E[:4], len(E), slim(r)))
    # the balance itself: while an ended order inside its time has shown nothing new, another read of the balance could not end the wait, so its points are not spent
    import sendpath as SP
    bal = [0, 0]
    def count(b, x, sim, i):
        if i == 0:
            f = b.venue.balances
            def balances(*a, **k):
                if any(z.function == '_bal_confirm' for z in inspect.stack()[1:3]) and not b._need_bal and b.clock() - b._streak_t < 290. and any((SP.unsettled(r, b.clock(), 30.) or 0.) > 1. for r in b.st['orders'].values()): bal[0] += 1
                return f(*a, **k)
            b.venue.balances = balances
        bal[1] += bool(b.__dict__.get('_bal_wait'))
    r = parts(dict(core=.3, lab=.3), 'stop', True, late=None, share=.5, mo=600., loss_at=4, steps=24, more=count)
    check('B25. while an ended order inside its time has shown nothing new, the confirmation does not read the balance again (the read could not end the wait and costs the key\'s points)', bal[0] == 0 and bal[1] >= 10, (bal, slim(r)))


def b_late_random():
    bad = []; off = 0; n = 36
    for seed in range(n):
        for on in (True, False):
            r = random.Random(seed * 53 + 11); q = {s: round(r.uniform(.02, .1), 4) for s in ('core', 'lab', 'bid')[:r.randint(1, 3)]}; hm = r.choice(('stop', 'stop', 'entry', 'warn'))
            v = parts(q, hm, on, late=lambda i, z: z.uniform(1., 29.) if z.random() < .3 else None, share=lambda z: z.choice((.5, .6, .75, 1.)), mo=r.choice((700., 1500., 3000.)), points=200., seed=seed, steps=90, rnd=r)
            f = 'balance' in v['halts'] or 'balance' in v['warn'] or v['told'] > 0
            if on and (f or v['gap'] or v['left'] > 1e-3): bad.append((seed, slim(v)))
            off += f and not on; shutil.rmtree(v['b'].home, ignore_errors=True)
    check(f'B24. {n} random schedules (one to three exits in pieces, three of ten pieces shown 1 to 29 seconds late, the key\'s 200 points, all three modes): no false stop, block or warning, and every exit ends; without the confirmation some of the same schedules have one', not bad and off >= 3, (bad[:3], off))


# ================================================================ X. the waiting time of a limit: the study's clock, and a proposal instead of a change (OWN-1)
_W = {}


def world_x(**st):
    """the engine in a throwaway folder with one real-money executor as its main account, and no proposal answered, request waiting or study kept from before"""
    import consent as CN
    E = _g['engine'](); LB, sim, x = SC.world(3, flat=True, btc=.1, usd=1000.); b = SC.bot(LB, sim, x, cfg=dict(chase_max_hours=st.pop('cfg', 4.)), safety=dict(kill_switch=False)); b.told = []; b.notify = lambda t: b.told.append(str(t)); b.st.update(st); b.save()
    E.ACCTS.clear(); E.ACCTS['main'] = b; E.LVB = b; E.gov_delay_on = lambda: True; E.log = lambda *a, **k: None; E.EMSG = []; E.tg = lambda t, *a, **k: E.EMSG.append(str(t)); [E.conf.setdefault('engine_safety', {}).pop(k, None) for k in ('exec_propose', 'exec_auto', 'route_last_word')]
    with E.GOV_LK: G = E._gov_load(); G['pending'].clear(); G['done'] = []; E._gov_save(G)
    for f in (E.PROPP, E.XL.__dict__.get('_p') or os.path.join(E.HOME, 'state', 'execlearn.json')):
        if os.path.exists(f): os.remove(f)
    row = lambda now=None: next((r for r in E.PRP.build(dict(E.proposals_facts(), **({'now': now} if now else {})), E.PRP.load(E.PROPP)) if r['id'] == 'exec_wait:main'), None)
    return E, b, row, (lambda yes=True: E.proposal_answer(dict(id='exec_wait:main', accept=yes, confirm=CN.CLICK))), (lambda: dict(E._gov_load()['pending']).get('exec_wait:main')), sim


def found(E, policy='h1', t=-2.6, bp=-3.4, times=2, real=None, keep=True, **k):
    """a study as execlearn.study writes it, kept as the engine keeps it"""
    r = dict(ok=True, n=66, n_train=39, n_test=27, since='2022-01-11', until='2025-11-02', text='x', train={}, test={}, chosen=dict(policy=policy, label=E.XL.POLICY_HE[policy], vs_h4_bp=bp, t=t, n=27), reality=dict(real or dict(n=10, core_n=10, core_mean_bp=5.)), made='2025-11-03 00:20', **k)
    if times: r['times'] = times
    if keep: E.XL.save(E.HOME, r)
    return r


def x_clock():
    """the times of the study's events against the engine's own ledger, on made-up bars of 5 minutes"""
    import numpy as np, pandas as pd
    E, b, row, say, wait, sim = world_x(); days = 560; ix = pd.date_range(end=pd.Timestamp('2025-06-30 23:55', tz='UTC'), periods=days * 288, freq='5min'); c = 30000. * np.exp(np.cumsum(np.random.default_rng(3).normal(0, .003, len(ix))))
    m = pd.DataFrame(dict(open=c, high=c * 1.002, low=c * .998, close=c, volume=1.), index=ix); pr = E.prep(m, '2018-01-01'); I_ = E.light_I(m, pr); F_ = E.W4.forecast(I_['b5'], '1d'); keep = dict(E.CUR); s0 = E.XL.study; got = []
    try:
        E.CUR.update(m=m, pr=pr, I=I_, F=F_, day=pr['day']); E.XL.study = lambda m_, ev_, **k: (got.append(list(ev_)), dict(ok=False, why='x'))[1]; E.exec_study()          # the frame and the call are the engine's own
    finally: E.XL.study = s0; E.CUR.clear(); E.CUR.update(keep)
    L = E.decide_v7(m, pr, '2016-01-01', I_, F_, hist=True)['L']; L = L[L.track == 'CORE']; real = {pd.Timestamp(t): 1 if s == 'BUY' else -1 for t, s in zip(L.time, L.side)}; ev_ = got[0]
    hit = lambda d: sum(1 for t, s in ev_ if real.get(t + pd.Timedelta(days=d)) is not None); big = [pd.Timestamp(t) for t, u in zip(L.time[1:], L.usd[1:]) if u >= 100.]          # (the other trades put the same share back after the price moved, 20 to 40$ of an account of 1,000$; the first one is the opening)
    check('X1. the study\'s events are at the engine\'s own trades: every change of V7\'s target is at the time its ledger has the trade of that change (00:05 UTC of the day of the new target), in its direction, and every trade of the ledger of 100$ and more is one of them; moved by a day in either direction they are not (until this fix they were a day late)',
          len(ev_) >= 20 and hit(0) == len(ev_) and len(big) >= 15 and set(big) <= {t for t, _ in ev_} and hit(1) < len(ev_) / 2 and hit(-1) < len(ev_) / 2 and all(real[t] == s for t, s in ev_), (len(ev_), len(big), hit(-1), hit(0), hit(1), [t for t in big if t not in {z for z, _ in ev_}], ev_[:3]))
    check('X2. the engine keeps the mark of these times with the study', (E.XL.load(E.HOME) or {}).get('times') == E.XL.TIMES == 2, E.XL.load(E.HOME))


def x_row():
    E, b, row, say, wait, sim = world_x(); r = found(E); a = E.exec_apply(r); w0 = b._wait_h(); p = row()
    check('X3. a choice that passes (one hour, t=-2.6) changes nothing by itself: the wait stays 4 hours, and there is one row in the proposals with the number of events, the difference in basis points, t, the wait now and the wait proposed; it says that the study is read every day and that t is not corrected for it',
          a.get('action') == 'proposed' and w0 == 4. and 'exec_auto' not in b.st and p and p['kind'] == 'change' and p['kind_he'] == 'שינוי' and all(t in p['why'] for t in ('3.4', 't=-2.6', '27 שינויי יעד', 'ההמתנה עכשיו: 4 שעות', 'המוצעת: 1', 'בכל יום', 'לא מתוקן')) and 'מ-4 ל-1' in p['he'] and p['yes'] == 'אשר' and not p['gov'] and '28' in p['no'], (a, w0, p))
    v = say(); e = ev(b, 'זמן ההמתנה'); q = b.st.get('exec_auto') or {}
    check('X4. yes to a shorter wait holds at once: the wait is an hour, with the owner as the one who set it and the mark of the study; the message says "with your approval" and not "by itself"; the row is gone', v.get('ok') and b._wait_h() == 1. and q.get('by') == 'owner' and q.get('study') == 2 and wait() is None and row() is None and len(e) == 1 and 'לבד' not in e[0] and 'אישרת' in e[0], (v, q, e, row()))
    E, b, row, say, wait, sim = world_x(); r = found(E, 'h24', -3.1, -8.); p = row(); v = say(); w = wait(); g = [z for z in E.modules_api()['gov']['pending'] if z.get('kind') == 'exec_wait:main']
    check('X5. a longer wait (24 hours) leaves an unfilled exit open longer: the row says so, and the yes starts the 24 hours; until then the wait is 4 hours, no second row is there, and the page lists what waits', p['gov'] and '24 שעות' in p['yes'] and p['note'] and v.get('pending') and w and abs(float(w['at']) - float(w['asked']) - 86400) < 5 and b._wait_h() == 4. and row() is None and len(g) == 1, (p, v, w, g))
    E.gov_tick(); a = b._wait_h(); _g['due'](E, 'exec_wait:main'); check('X6. ...it comes into force when its time comes, once', a == 4. and b._wait_h() == 24. and wait() is None and b.st['exec_auto']['by'] == 'owner', (a, b.st.get('exec_auto'), wait()))
    out = {}
    for how, f in (('study', lambda: found(E, 'h24', -1.4, -2.)), ('other', lambda: found(E, 'm15', -2.4, -2.)), ('limit_only', lambda: b.st.update(limit_only=True)), ('off', lambda: E.conf['engine_safety'].update(exec_auto=False)), ('old', lambda: found(E, 'h24', -3.1, -8., times=None))):
        E, b, row, say, wait, sim = world_x(); found(E, 'h24', -3.1, -8.); say(); f(); _g['due'](E, 'exec_wait:main'); out[how] = (b._wait_h(), wait() is None, any('לא הופעל' in t for t in E.EMSG))
    check('X7. ...and is checked again then: when the study does not propose it any more (t=-1.4, another choice, an old study), limit-only mode is on or engine_safety.exec_auto is off, nothing changes and the message says so', all(v == (4., True, True) for v in out.values()), out)
    out = {}
    for h, w in ((4., 'h4'), (4., 'h1'), (1., 'h1'), (1., 'h24')): E, b, row, say, wait, sim = world_x(cfg=h); found(E, w, None if w == 'h4' else -2.); p = row(); out[h, w] = p and (p['wait']['now'], p['wait']['to'], p['gov'])
    N = {}
    for k, z in dict(weak=dict(t=-1.99), none=dict(t=None), old=dict(times=None), first=dict(times=1)).items(): E, b, row, say, wait, sim = world_x(); r = found(E, **z); N[k] = (row(), E.exec_apply(r), b._wait_h())
    E, b, row, say, wait, sim = world_x(limit_only=True); found(E); N['limit_only'] = (row(), None, b._wait_h()); E, b, row, say, wait, sim = world_x(); found(E); E.conf['engine_safety']['exec_auto'] = False; N['auto_off'] = (row(), None, b._wait_h()); b.cfg['safety'] = dict(b.cfg.get('safety') or {}, exec_auto=False); E.conf['engine_safety'].pop('exec_auto'); N['live_off'] = (row(), None, b._wait_h())
    check('X8. no row without a reason for one: the choice is the wait in force, t above -2 or missing, a study with the times of before this fix, limit-only mode, or a switch off', out == {(4., 'h4'): None, (4., 'h1'): (4., 1., False), (1., 'h1'): None, (1., 'h24'): (1., 24., True)} and all(v[0] is None and v[2] == 4. for v in N.values()), (out, N))


def x_no():
    E, b, row, say, wait, sim = world_x(); found(E); v = say(False); t = time.time(); a = row(); D = 86400.; at = [d for d in (1, 14, 27.9, 28.01, 60) if row(t + d * D)]; x_ = 'הצעה פתוחה' in E.exec_view()['wait']['he']; found(E, 'now', -2.2, -1.); n = row()
    check('X9. no: the row is hidden for 28 days and comes back then if the study still says so; the page does not call it open meanwhile; another wait is another proposal', v.get('ok') and a is None and at == [28.01, 60] and not x_ and n and n['wait']['to'] == 0. and b._wait_h() == 4., (v, a, at, x_, n))
    E, b, row, say, wait, sim = world_x(); found(E, 'h24', -3., -5.); say(); w = wait(); E.gov_cancel('exec_wait:main', 'x'); p = row(); check('X10. a request that waits can be cancelled, and the row is there again', w and wait() is None and p, (w, p))
    # a proposal of another module keeps its rule: hidden until its evidence changes
    P = E.PRP; r = P._row('g1:x', 'main', 'info', 'harvest', 'a', 'b', 'c', no='x', sig='s'); F = dict(accts={}, g1=dict(proposals=[dict(id='x', what='a', evidence='b')])); r = P.build(F)[0]; check('X11. the other rows stay hidden until their evidence changes, as before', P.build(dict(F, now=9e9), {r['id']: dict(sig=r['sig'], t=0.)}) == [], r)


def x_back():
    R = {}
    for k, (h, by, cfg, st) in dict(study_long=(24., 'owner', 4., dict(policy='h4', t=None, bp=0.)), study_short=(1., None, 4., dict(policy='h4', t=None, bp=0.)), fills=(1., 'owner', 4., dict(policy='h1', real=dict(n=40, core_n=31, core_mean_bp=8.3))), few=(1., 'owner', 4., dict(policy='h1', real=dict(n=40, core_n=29, core_mean_bp=8.3))), near=(1., 'owner', 4., dict(policy='h1', real=dict(n=40, core_n=31, core_mean_bp=6.9)))).items():
        E, b, row, say, wait, sim = world_x(cfg=cfg); b.set_exec_auto(h, 'w', base_bp=5., fills=10, study=2, by=by); r = found(E, **st); E.exec_apply(r); w0 = b._wait_h(); p = row(); v = say() if p else None; w1 = b._wait_h()
        if wait(): _g['due'](E, 'exec_wait:main')
        R[k] = (w0, p and p['wait'], bool(v and v.get('pending')), w1, b._wait_h(), 'exec_auto' in b.st)
    check('X12. the study\'s own choice is the setting again (4 hours): a value the study had brought is proposed to go back, and nothing moves before the yes: from 24 hours at once, from one hour (a longer wait) after 24 hours. Until this fix nothing brought it back but 20 new fills of the core', R['study_long'] == (24., dict(now=24., to=4.), False, 4., 4., False) and R['study_short'] == (1., dict(now=1., to=4.), True, 1., 4., False), R)
    check('X13. ...the same when 20 real fills since cost over 2 basis points more than before; not after 19, and not at 1.9', R['fills'] == (1., dict(now=1., to=4.), True, 1., 4., False) and R['few'][1] is None and R['near'][1] is None and R['few'][4] == R['near'][4] == 1., R)


def x_off():
    E, b, row, say, wait, sim = world_x(); E.conf['engine_safety']['exec_propose'] = False; r = found(E, 'h24', -2.4, -6.); a = E.exec_apply(r); q = dict(b.st.get('exec_auto') or {}); e = ev(b, 'זמן ההמתנה'); r = found(E, real=dict(n=50, core_n=40, core_mean_bp=9.)); c = E.exec_apply(r)
    E2 = (a, q.get('hours'), q.get('study'), q.get('by'), len(e), 'לבד' in (e or [''])[0], c, row())
    check('X14. engine_safety.exec_propose off: the bot sets the wait by itself as before (with the mark of the corrected study), goes back after worse fills, and proposes nothing', a == dict(action='set', hours=24.) and q.get('hours') == 24. and q.get('study') == 2 and 'by' not in q and 'לבד' in e[0] and c == dict(action='reverted') and row() is None and b._wait_h() == 4., E2)
    b.set_exec_auto(1., 'w', base_bp=5., fills=0, study=2, by='owner'); a = [E.exec_apply(found(E, 'h24', -4., -9.)), E.exec_apply(found(E, real=dict(n=50, core_n=40, core_mean_bp=99.)))]; check('X15. ...and never changes a value the owner approved', b._wait_h() == 1. and all(z['action'] == 'none' for z in a), (a, b.st.get('exec_auto')))


def x_boot():
    """what an earlier version set by itself is taken back once, at the first start"""
    def go(q, cfg=4., **k):
        LB, sim, x = SC.world(3, flat=True, btc=.1, usd=1000.); b = SC.bot(LB, sim, x, cfg=dict(chase_max_hours=cfg)); b.st['exec_auto'] = q; b.save(); out = []; w0 = b._wait_h()
        for _ in range(3):
            told = []; b = LB.LiveBot(b.home, cfg=b.cfg, notify=lambda t: told.append(str(t)), log=lambda *a: None, clock=lambda: sim.t, api_factory=lambda k_, s: x); SC.step(b, sim); out.append((b._wait_h(), len(ev(b, 'זמן ההמתנה')), [t for t in told if 'זמן ההמתנה' in t]))
        return w0, out
    old = dict(hours=24., was=4., since=1., why='x', base_bp=5., fills0=3); a = go(dict(old)); m = {k: go(dict(old, **q))[1] for k, q in dict(study=dict(study=2), owner=dict(by='owner'), both=dict(study=2, by='owner')).items()}
    t = (a[1][0][2] or [''])[0]
    check('X16. a wait of 24 hours that an earlier version had set by itself goes back to the setting at the first start, once, with one event and one pushed message that names both values and the reason; the next starts say nothing', a[0] == 24. and [z[0] for z in a[1]] == [4.] * 3 and [z[1] for z in a[1]] == [1] * 3 and [len(z[2]) for z in a[1]] == [1, 0, 0] and all(w in t for w in ('4 שעות', '24 שעות', 'יום אחרי', 'רק מציע')), a)
    check('X17. a value with the mark of the corrected study, or one the owner approved, stays, and no value is no message', all([z[0] for z in v] == [24.] * 3 and not any(z[2] for z in v) for v in m.values()) and [z[:2] for z in go(None)[1]] == [(4., 0)] * 3, m)


def x_page():
    E, b, row, say, wait, sim = world_x(); V = dict(plain=E.exec_view()); found(E, times=None); V['old'] = E.exec_view(); found(E); V['open'] = E.exec_view(); say(); V['mine'] = E.exec_view(); found(E, 'h24', -3., -9.); say(); V['waits'] = E.exec_view(); T = {k: v['wait']['he'] for k, v in V.items()}
    E.conf['engine_safety']['exec_propose'] = False; T['auto'] = E.exec_view()['wait']['he']; E.conf['engine_safety']['exec_auto'] = False; T['none'] = E.exec_view()['wait']['he']
    check('X18. the page of the study says what the wait is now, who set it and what the study may do: only propose; an open proposal; approved by the owner; a longer one that waits, with its hour; by itself (exec_propose off); nothing (exec_auto off)',
          '4 שעות (ההגדרה שלך)' in T['plain'] and 'לא משנה אותה לבד' in T['plain'] and 'הצעה פתוחה עכשיו: מ-4 ל-1' in T['open'] and '1 שעות (באישור שלך; ההגדרה: 4)' in T['mine'] and 'אישרת, נכנס לתוקף' in T['waits'] and 'משנה אותה לבד' in T['auto'] and 'exec_propose כבוי' in T['auto'] and 'לא משנה אותה ולא מציע' in T['none'], T)
    check('X19. a study with the old times is not shown as a result: the page says that it measured a day late and runs again', V['old']['ok'] is False and 'יום אחרי' in V['old']['why'] and V['open']['ok'] is True, V['old'])
    s = open(os.path.join(APP, 'learning.html'), encoding='utf-8').read(); check('X20. ...and the page draws that text, with a study and without one', s.count('.wait||{}).he') == 2, s.count('.wait||{}).he'))
    # the study runs again soon when the kept one has the old times
    got = []; E, b, row, say, wait, sim = world_x()
    class R:
        def collect(s_, src): got.append(src.get('exec')); raise KeyError('enough')
    r0 = E.research; E.research = lambda: R()
    try:
        for t in (None, 2):
            found(E, times=t)
            try: E.research_daily({}, '2025-11-04')
            except KeyError: pass
    finally: E.research = r0
    import autoresearch as AR; check('X21. a kept study with the old times counts as none, so the bot\'s own research asks for a new one the same day; one with the right times waits its 30 days', [g['last'] for g in got] == [None, '2025-11-03 00:20'], got)


def x_rows():
    """the fixed numbers and the card of the study stand on the same page (learning): they say the same thing about the waiting time, in each state of the two switches"""
    def says(he): return 'off' if 'לא מציע' in he or 'ולא מציע' in he else 'propose' if 'רק מציע' in he or 'לא משנה אותה לבד' in he else 'auto' if 'לבד' in he else '?'
    def clash(row, card): return says(row) != says(card) or row.startswith('כן') != (says(card) == 'auto')
    V = {}
    for name, es, lv in (('propose', {}, {}), ('auto', dict(exec_propose=False), {}), ('off', dict(exec_auto=False), {}), ('live_off', {}, dict(exec_auto=False)), ('both', dict(exec_auto=False, exec_propose=False), {})):
        E, b, row, say, wait, sim = world_x(); E.conf['engine_safety'].update(es); b.cfg['safety'] = dict(b.cfg.get('safety') or {}, **lv); L = E.learning_view(); C = L.get('constants') or {}; R = {z['k']: z for z in C.get('rows') or []}
        V[name] = dict(row=R.get('wait_h') or {}, t=R.get('exec_t') or {}, card=E.exec_view()['wait']['he'], n=C.get('adaptive'), all=C.get('n'), why=(L.get('_why') or {}).get('constants'))
    want = dict(propose='propose', auto='auto', off='off', live_off='off', both='off'); old = 'כן, מ-9.9.17: מחקר הביצוע משנה אותו כשיש חלופה זולה במובהק, ומחזיר אם המציאות גרועה'
    check('X23. the row of the waiting time in the fixed numbers and the card of the study say the same in every state of the switches: only proposes (the default), by itself (exec_propose off), neither (exec_auto off, in the engine or in the account); the sentence that was there until now is reported by this check',
          all(v['card'] and says(v['card']) == want[k] and not clash(v['row'].get('adaptive') or '', v['card']) for k, v in V.items()) and clash(old, V['propose']['card']) and not clash(V['auto']['row']['adaptive'], V['auto']['card']), {k: (v['row'].get('adaptive'), v['card'][:160], v['why']) for k, v in V.items()})
    p, a = V['propose'], V['auto']; check('X24. ...the row says what a yes does (a longer wait after 24 hours, a shorter one at once), the number is not counted among those that adapt by themselves, and its threshold is the one of a proposal; with exec_propose off both are as before',
          '24 שעות' in p['row']['adaptive'] and 'מיד' in p['row']['adaptive'] and p['n'] == a['n'] - 1 and p['all'] == a['all'] >= 14 and 'להצעה' in p['t']['he'] and 'אוטומטי' not in p['t']['he'] and a['t']['he'] == 'הסף לשינוי אוטומטי של זמן ההמתנה', (p, a))
    check('X25. ...the result of 9.9.14 stays as history, with its fault: that study measured every order a day late, so it must be read again', all(w in p['row']['tested'] for w in ('9.9.14', 'יממה', 'V0.11', 'מחדש')), p['row'].get('tested'))
    E, b, row, say, wait, sim = world_x(); found(E); say(); R = {z['k']: z for z in (E.learning_view().get('constants') or {}).get('rows') or []}; check('X26. ...and it shows the wait in force: after your yes to one hour the row says one hour, as the card does', b._wait_h() == 1. and R['wait_h']['value'] == '1 שעות' and '1 שעות' in E.exec_view()['wait']['he'], (R.get('wait_h'), b._wait_h()))


def x_random():
    """studies, answers and hours at random: the wait moves only after a yes, and up only 24 hours after one"""
    bad = []; n = collections.Counter()
    for seed in range(80):
        r = random.Random(seed * 17 + 5); E, b, row, say, wait, sim = world_x(cfg=r.choice((1., 4., 4., 4.))); asked = None
        for i in range(24):
            w0 = b._wait_h(); act = r.choice(('study', 'study', 'yes', 'no', 'due', 'tick', 'start')); ok = None
            if act == 'study': E.exec_apply(found(E, r.choice(sorted(set(E.XL.POLICY_HE) - {'limit'})), r.choice((-3.2, -2., -1.2, None)), -abs(r.gauss(3, 2)), real=dict(n=99, core_n=r.randint(0, 80), core_mean_bp=r.uniform(-5, 15))))
            elif act == 'yes': p = row(); v = say(); ok = p and p['wait']['to']; asked = ok if v.get('pending') else asked
            elif act == 'no': say(False)
            elif act == 'due' and wait(): _g['due'](E, 'exec_wait:main'); ok = 'due'
            elif act == 'tick': E.gov_tick()
            elif act == 'start': b._exec_auto_boot()
            w1 = b._wait_h()
            if w1 != w0: n['up' if w1 > w0 else 'down'] += 1
            if w1 > w0 and not (ok == 'due' and w1 == asked) or w1 < w0 and not (act == 'yes' and w1 == ok or ok == 'due' and w1 == asked): bad.append((seed, i, act, w0, w1, ok, asked))
    check('X22. 80 random runs of studies, answers, restarts and minutes: the wait changes only by a yes of the owner, a longer one only 24 hours after it', not bad and n['up'] >= 5 and n['down'] >= 5, (bad[:5], n))


# ================================================================ G. the numbers a waiting approval was asked with (S2C-B2), and an experiment that ended (S2C-B6)
def world_g(name='main'):
    """the engine's plan builder and one account; its clock can be moved on (at the end: E.time is the real one again)"""
    import consent as CN
    E, b, sim, x, plan, T, D0 = _g['rig'](name, v7=.1); (E.conf.get('engine_safety') or {}).pop('route_last_word', None); _g['mode'](E, b, 'on'); E.log = lambda *a, **k: None; E.EMSG = []; E.tg = lambda t, *a, **k: E.EMSG.append(str(t)); b.st.pop('harm', None)
    A = lambda r='one_real', a=name: {k: v for k, v in (E.env_approvals(a).get(r) or {}).items() if k in ('state', 'delta_lots', 'turn_max', 'idea', 'budget_usd', 'loss_cap_pct')}
    def P(n, tm=None): E.conf['params'] = {'envelope.delta_lots': float(n), **({'envelope.turn_max': float(tm)} if tm else {})}
    row = lambda r='one_real': next(z for z in E.env_view(name)['routes'] if z['route'] == r); click = lambda r='one_real', **q: E.env_route_set(dict(route=r, acct=name, confirm=CN.CLICK, **q)); pend = lambda: _g['pend'](E)
    return E, b, A, P, row, click, pend


class Clock:
    """every module's time.time, moved on by hours"""
    def __enter__(s): s.real = time.time; s.off = 0.; time.time = lambda: s.real() + s.off; return s
    def __exit__(s, *a): time.time = s.real
    def adv(s, h): s.off += h * 3600.


KINDS_G = dict(one_real='one_real', ai_authority='ai_authority')          # the request's kind: the route whose approval it carries
KINDS_G['authority:follow'] = 'champion'


def other(E, kind):
    """the owner asks for the thing itself (not for the route's approval): what is applied in 24 hours is only noted"""
    return E.gov_request(kind, 'הבקשה', dict(on=True, by=None))


def quiet(E):
    done = []; f = lambda *a: (done.append(a[0]), dict(ok=True))[1]; keep = (E._gov_one_apply, E._gov_ai_apply, E.authority_apply); E._gov_one_apply = E._gov_ai_apply = f; E.authority_apply = lambda k, a: f('authority:' + k); return done, (lambda: E.__dict__.update(_gov_one_apply=keep[0], _gov_ai_apply=keep[1], authority_apply=keep[2]))


def g_numbers():
    R = {}; S = {}; U = {}; V = {}; Z = {}; O = {}
    with Clock() as c:
        for kind, rt in KINDS_G.items():
            for case in ('param', 'later', 'less', 'revoked', 'old', 'old_none', 'off'):
                E, b, A, P, row, click, pend = world_g(); done, back = quiet(E); E.conf['engine_safety']['route_last_word'] = case != 'off'
                try:
                    P(1.)
                    if case != 'old_none': E.route_approval(rt, 'main', 'click')
                    P(7. if case == 'less' else 1.); r = other(E, kind); w = dict(pend()[kind]); c.adv(23.)
                    if case.startswith('old'):
                        with E.GOV_LK: G = E._gov_load(); G['pending'][kind]['args'].pop('route_limits', None); E._gov_save(G)
                    P(50.); q = other(E, kind); k = f'route:{rt}:main'
                    if case == 'later': click(rt)
                    if case == 'less': P(2.); E.route_approval(rt, 'main', 'page'); P(50.)
                    if case == 'revoked': E.route_approval(rt, 'main', 'page', revoke=True)
                    c.adv(1.02); E.gov_tick(); a = A(rt); p = pend().get(k); R[kind, case] = (a.get('state'), a.get('delta_lots'), bool(done), bool(p) and round((float(p['at']) - time.time()) / 3600))
                    if case == 'param': S[kind] = (w['args'].get('route_limits'), '1 מנות' in w['he'], '1 מנות' in str(r.get('limits_he')), '1 מנות' in str(q.get('limits_he')), q.get('already'), any('1 מנות' in t for t in E.EMSG))
                finally: back()
    K = list(KINDS_G); on = lambda case, want: all(R[k, case][:2] == want and R[k, case][2] for k in K)
    check('G1. a request for the one decision, for the AI\'s authority or for the authority\'s champion brings the route\'s approval with it, with the number it was asked with (1 lot): the parameter became 50 a hour before it came due, and 1 is what comes into force. Until this fix 50 came into force after one hour', on('param', ('ok', 1.)), R)
    check('G2. ...the request itself, its message and the answer to a second click name that number', all(v == (dict(delta_lots=1., turn_max=1.), True, True, True, True, True) for v in S.values()), S)
    check('G3. he asked for 50 lots by the route\'s own button an hour before the other request came due: that one waits its own 24 hours, and 1 stays in force', on('later', ('ok', 1.)) and all(R[k, 'later'][3] == 23 for k in K), R)
    check('G4. a smaller approval he gave after the request (2 lots in place of 7) is his later word: the older request does not go beyond it; an approval he ended after it stays ended', on('less', ('ok', 2.)) and all(R[k, 'revoked'][0] == 'revoked' for k in K), R)
    check('G5. a request written before this rule holds no numbers: the smaller of the ones in force and the parameter (1); with nothing in force the parameter', on('old', ('ok', 1.)) and on('old_none', ('ok', 50.)), R)
    check('G6. engine_safety.route_last_word off: the parameter of the moment, as before (the authority\'s champion had no record at all)', all(R[k, 'off'][:2] == ('ok', 50.) for k in ('one_real', 'ai_authority')) and R['authority:follow', 'off'][1] == 1., R)


def g_words():
    with Clock() as c:
        out = {}; lim = {}
        for kind, rt in KINDS_G.items():
            E, b, A, P, row, click, pend = world_g(); done, back = quiet(E)
            try:
                P(3.); other(E, kind); a = kind in pend(); r = E.env_route_set(dict(route=rt, acct='main', revoke=True)); b_ = kind in pend(); lim[kind] = tuple(E.gov_route_limits(rt, dict(asked=time.time() + z, args=dict(route_limits=dict(delta_lots=1.)))) for z in (-60., 60.)); c.adv(25.); E.gov_tick(); out[kind] = (a, b_, bool(done), A(rt).get('state'))
            finally: back()
        check('G7b. ...and a request that is still there brings back nothing: asked before the approval was ended it has no limits to bring (False), asked after it its own', all(v == (False, dict(delta_lots=1.)) for v in lim.values()), lim)
        check('G7. the owner ends the approval of a route on the page while a request of another kind that carries it waits: that request is cancelled too, or a day later it would bring back what he ended', all(v == (True, False, False, 'revoked') for v in out.values()), out)
        # the page shows the numbers before the click
        E, b, A, P, row, click, pend = world_g(); P(3.); s = E.control_view()['state'] if hasattr(E, 'control_view') else {}; t = {k: str((s.get(k) or {}).get('route_he')) for k in ('one_real', 'ai_authority')}
        import consent as CN; v = {z: (y or {}) for z, y in (E.control_view().get('consent') or {}).get('kinds', {}).items()}; w = {k: ('3 מנות' in str(v.get(k, {}).get('what')), v.get(k, {}).get('fresh')) for k in ('one_real', 'ai_authority')}
        check('G8. the approval window of the one decision and of the AI\'s authority names the numbers of the route\'s approval, read at the click', all('3 מנות' in z for z in t.values()) and all(z == (True, True) for z in w.values()), (t, w))
        g_card()


def g_card():
    """the proposals of the authority: on its card (/api/loop) and in the list of proposals (the rules page)"""
    E, b, A, P, row, click, pend = world_g(); P(3.); a0 = E.LOOP.st.get('authority'); L = ('follow', 'ai', 'lesson:x'); q = {k: dict(text='הטקסט של ' + k, kind=k, he='השם של ' + k, since='2025-01-01') for k in L}; R = {}; pick = lambda v: {(x.get('kind')): x.get('text') for x in (v.values() if isinstance(v, dict) else v)}
    try:
        for how, z in (('on', {}), ('word_off', dict(route_last_word=False)), ('reduce_off', dict(authority_reduce_only=False)), ('none', {})):
            E.LOOP.st['authority'] = dict(on=True, frozen=None, proposals={} if how == 'none' else {k: dict(v) for k, v in q.items()}); E.conf['engine_safety'].update(z); en_ = E.conf.get('enforce'); E.conf['enforce'] = dict(en_ or {}, raise_by_owner='off', demote_by_owner='off') if how == 'reduce_off' else dict(en_ or {})          # merged with S2E: an owner's switch on 'on' keeps the proposals on the card too
            V = E.loop_view_auth()['authority']
            R[how] = (V.get('proposals'), {r['id']: r['he'] for r in E.PRP.build(E.proposals_facts()) if r['id'].startswith('auth:')}, {k: v['text'] for k, v in E.LOOP.st['authority']['proposals'].items()}); [E.conf['engine_safety'].pop(k, None) for k in z]; E.conf.pop('enforce', None) if en_ is None else E.conf.update(enforce=en_)
    finally: E.LOOP.st.pop('authority', None) if a0 is None else E.LOOP.st.update(authority=a0)
    N = 'אישור המסלול שייכנס לתוקף איתו: סטייה של עד 3 מנות'; c, r = pick(R['on'][0]), R['on'][1]
    check('G15. a proposal of the authority that carries a route\'s approval (the champion, the AI) names its numbers in the text the click approves, on its card and in the list of proposals; one that carries none is as it was, and the stored text is not touched',
          all(N in c[k] and N in r['auth:' + k] for k in ('follow', 'ai')) and c['lesson:x'] == q['lesson:x']['text'] and r['auth:lesson:x'] == q['lesson:x']['he'] and R['on'][2] == {k: v['text'] for k, v in q.items()}, R['on'])
    check('G16. engine_safety.route_last_word off: the same proposals with the texts of before (they are not taken off the card); engine_safety.authority_reduce_only off: none on the card; no proposal: an empty list, as before',
          pick(R['word_off'][0] or {}) == {k: v['text'] for k, v in q.items()} and R['word_off'][1] == {'auth:' + k: v['he'] for k, v in q.items()} and R['reduce_off'][0] is None and R['none'][0] in ({}, []) and R['none'][0] is not None, R)


CONSENT = r"""const fs=require('fs');let N=0,said=[];global.window=globalThis;global.document={querySelector:()=>null};global.confirm=m=>{said.push(m);return true};global.alert=()=>{};
let OFF=false;global.fetch=async()=>{N++;if(OFF)throw new Error('no answer');return {json:async()=>({consent:{kinds:{one_real:{he:'A',what:'numbers of read '+N,fresh:true},swing:{he:'B',what:'plain '+N}}}})}};(0,eval)(fs.readFileSync(process.argv[2],'utf8'));
(async()=>{await approve('one_real');await approve('swing');await approve('one_real');const n=N,s=said.slice();OFF=true;const z=await approve('one_real');console.log(JSON.stringify([s,n,z,said.length]))})();
"""


def g_window():
    import subprocess
    node = shutil.which('node') or shutil.which('nodejs')
    if not node: check('G14. (node is not here: the page is checked by tests/test_v009_ui.py in CI)', True); return
    d = tempfile.mkdtemp(prefix='finb_'); SC.HOMES.append(d); js = os.path.join(d, 'c.js'); open(js, 'w', encoding='utf-8').write(CONSENT); r = subprocess.run([node, js, os.path.join(APP, 'consent.js')], capture_output=True, text=True, encoding='utf-8', timeout=60)
    try: said, n, z, m = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: said, n, z, m = (r.stdout + r.stderr)[-900:], None, 0, 0
    check('G14. an approval text that names numbers of now is read again at every click, also hours after the page was loaded; the other texts are read once', n == 3 and 'read 2' in said[0] and 'plain 2' in said[1] and 'read 3' in said[2], (said, n))
    check('G17. ...and when the bot does not answer that read nothing is asked and nothing is approved: no question without its numbers', z is None and m == 3, (z, m))


def g_random():
    """requests, approvals, revocations, parameters and hours at random: a larger number is in force only 24 hours after the owner was shown it"""
    bad = []; n = collections.Counter(); LIM = ('delta_lots', 'turn_max'); le = lambda a, z: all(float(a.get(k) or 0) <= float(z.get(k) or 0) + 1e-9 for k in LIM)
    with Clock() as c:
        for seed in range(30):
            r = random.Random(seed * 7 + 1); kind = r.choice(list(KINDS_G)); rt = KINDS_G[kind]; E, b, A, P, row, click, pend = world_g(); done, back = quiet(E); P(1., 1.); E.route_approval(rt, 'main', 'click'); shown = [(time.time() - 9e6, dict(delta_lots=1., turn_max=1.))]; cur = A(rt)
            try:
                for i in range(40):
                    act = r.choice(('param', 'param', 'other', 'other', 'click', 'adv', 'adv', 'adv', 'revoke', 'tick')); now = lambda: {k: E.route_limits(rt, 'main').get(k) for k in LIM}
                    if act == 'param': P(r.choice((1, 2, 7, 50)), r.choice((.5, 1., 2.)))
                    elif act == 'other': f = kind in pend(); other(E, kind); shown += [] if f else [(time.time(), now())]
                    elif act == 'click': click(rt); shown.append((time.time(), now()))
                    elif act == 'adv': c.adv(r.choice((1., 6., 23., 25.)))
                    elif act == 'revoke': E.env_route_set(dict(route=rt, acct='main', revoke=True)); shown = []
                    E.gov_tick(); a = A(rt)
                    if a != cur:
                        up = a.get('state') == 'ok' and (cur.get('state') != 'ok' or not le(a, cur)); n['up' if up else 'other'] += 1
                        if up and not any(t <= time.time() - 86400 + 61 and le(a, L) for t, L in shown): bad.append((seed, i, act, kind, cur, a))
                        cur = a
            finally: back()
    check('G9. 30 random runs of requests, clicks, changed parameters, revocations and hours on the three kinds: a number larger than the one in force comes into force only when the owner was shown it (or a larger one) 24 hours before', not bad and n['up'] >= 20, (bad[:4], n))


def g_ended():
    """a larger budget of an experiment waits, and the experiment ends in every way it can"""
    R = {}
    with Clock() as c:
        for on in (True, False):
            for how in ('cap', 'stop', 'other', 'v7', 'envelope', 'runs'):
                E, b, A, P, row, click, pend = world_g('sub'); E.conf['engine_safety']['route_last_word'] = on; k = 'route:experiment:sub'; b.st['core_mode'] = 'experiment'; b.st['experiment'] = dict(id='i1', state='on', budget_usd=100., loss_cap_pct=20.); E.route_approval('experiment', 'sub', 'click'); b.st['experiment']['budget_usd'] = 200.
                if on: r = click('experiment'); w = dict(pend().get(k) or {})
                else: E.gov_request(k, 'x', dict(route='experiment', acct='sub', limits=E.route_limits('experiment', 'sub'))); w = dict(pend().get(k) or {})
                if how == 'cap': b.st['experiment'].update(state='off', stopped=sys.modules['livebot'].EXP_CAP)
                elif how == 'stop': b.stop_experiment('x') if hasattr(b, 'stop_experiment') else None
                elif how == 'other': b.st['experiment'].update(id='i2', budget_usd=50.)
                elif how == 'v7': b.set_core_mode('v7')
                elif how == 'envelope': b.st['experiment'].update(state='off', stopped='הורד לפי הצעת שומר הנזק', to='v7ns')
                E.EMSG.clear(); E.gov_tick(); gone = k not in pend(); say = ' '.join(E.EMSG); d = (E._gov_load().get('done') or [{}])[-1].get('why') or ''; c.adv(25.); E.gov_tick(); R[how, on] = (bool(w), gone, A('experiment').get('budget_usd'), say, d)
    e = {k[0]: v for k, v in R.items() if k[1]}
    check('G10. a budget of 200$ in place of 100$ waits, and the experiment ends: by its loss cap, by the owner\'s stop, by another experiment, by the core\'s way back to V7 or by a demotion. The request ends in the next minute and 200$ never come into force; until this fix the page said that it was coming, and it did a day after the experiment had ended',
          all(e[h][0] and e[h][1] and e[h][2] == 100. for h in ('cap', 'stop', 'other', 'v7', 'envelope')), R)
    check('G11. ...the message and the list of what was done say why, and that it has to be asked for again', all('לבקש מחדש' in e[h][3] and 'לבקש מחדש' in e[h][4] for h in ('cap', 'other', 'v7', 'envelope')) and 'i2' in e['other'][3], e)
    check('G12. a request of an experiment that still runs goes on waiting and comes into force; with engine_safety.route_last_word off one of an ended experiment waits too, as before', e['runs'][:3] == (True, False, 200.) and not R['cap', False][1] and R['cap', False][2] == 200., R)
    with Clock() as c:
        E, b, A, P, row, click, pend = world_g('sub'); k = 'route:experiment:sub'; b.st['core_mode'] = 'experiment'; b.st['experiment'] = dict(id='i1', state='on', budget_usd=100., loss_cap_pct=20.); E.route_approval('experiment', 'sub', 'click'); b.st['experiment']['budget_usd'] = 200.; click('experiment'); c.adv(23.); b.st['experiment'].update(state='off', stopped='x'); E.gov_tick()
        b.st['experiment'] = dict(id='i1', state='on', budget_usd=200., loss_cap_pct=20.); g = E.route_clicked(b, 'experiment', {}, dict(ok=True)); p = pend().get(k) or {}; check('G13. the same experiment is started again with 200$: a request of its own with 24 hours of its own, not the hour that was left of the old one', (g or {}).get('pending') and abs(float(p.get('at') or 0) - time.time() - 86400) < 5 and A('experiment').get('budget_usd') == 100., (g, p))


# ================================================================ C. checks that were missing (S2C-B5): each of them fails with its planted fault (tests/mutate.py, FINB)
def web(x, sim, side, qty):
    """the owner trades by hand on the site; the exchange lists it at once"""
    x.settle(); return x._receive(sim.t, dict(cid=f'web{len(x.orders_)}', side=side, otype='Market', qty=qty, price=None, tif='IOC', exp=None, extra={}, stamp=sim.t))


def silent(b, x, sim, sleeve, qty, hide, arrives=True):
    """a sale of the sleeve without an answer: it filled in full and the archive says "not there" about it for `hide` seconds, or it never reached the exchange"""
    n0 = len(x.orders_); x.next_send = ['noanswer' if arrives else 'lost']; b._new_chase(sleeve, 'sell', qty, urgent=True); SC.step(b, sim); o = next((o for o in x.orders_[n0:] if o['side'] == 'SELL'), None)
    if arrives:
        if o['true'] < qty - 1e-12: x._fill(o, qty - o['true'], float(o['price']))
        x.hide[o['cid']] = sim.t + hide
    return o


def c_cash():
    def go(side, hq, q=.15, fee=0.):
        LB, sim, x, b = lone(dict(lab=q), manual=.2, usd=300000., halt='warn', fee=fee); b.st['fees'] = [fee, fee]; b.save()
        if side == 'SELL': x.btc += 2.; b.st['manual'].update(lot=2.2, keep=2.2)
        for _ in range(60): SC.step(b, sim, dt=30.)
        n0 = len(x.orders_); have = x.btc; o = silent(b, x, sim, 'lab', q, 1500.)
        for _ in range(3): SC.step(b, sim)
        web(x, sim, side, hq)
        for _ in range(130): SC.step(b, sim)
        S = [z for z in x.orders_[n0:] if z['cid'].startswith('bl') and z['side'] == 'SELL' and z['true'] > 0]
        return dict(sales=len(S), sold=round(sum(z['true'] for z in S), 8), gap=gap(b, x), manual=round(b.st['manual']['lot'], 8), left=round(b.st['lab']['lot'], 8))
    R = {(s, f): go(s, .05, fee=f) for s in ('BUY', 'SELL') for f in (0., .0025)}; ok = lambda v, m: v == dict(sales=1, sold=.15, gap=0., manual=m, left=0.)
    check('C1. a sale of the lab filled and the exchange says "not there" about it; in the same minutes the owner buys or sells .05 by hand on the site: his trade is in the books and in the dollars the check compares with, so the lab\'s sale is booked from the balance, once, and none of his own bitcoin is sent after it (L6)',
          all(ok(v, .25 if k[0] == 'BUY' else 2.15) for k, v in R.items()), R)
    F = {s: go(s, 1., q=.01, fee=.0025) for s in ('BUY', 'SELL')}
    check('C2. ...also when his trade is a hundred times larger and its fee alone is a quarter of what the lab\'s sale brought: the fee is in those dollars too (L5)', all(v['sales'] == 1 and v['sold'] == .01 and v['gap'] == 0. for v in F.values()), F)


def both(filled, second, steps=100):
    """the core's exit and the lab's, of one size, are asked in one step, and neither sale gets an answer: the one of `filled` filled, the other never reached the exchange, and
    it says "not there" about both. Ten minutes later the balance decides about both in one step, the core first. second: what happens to the core's second sale
    ('ok' it fills; 'rest' its exit is a patient one: the limit is taken and waits, the price moved away)"""
    LB, sim, x, b = lone(dict(lab=.15, core=.15), manual=.2, halt='warn'); [SC.step(b, sim, dt=30.) for _ in range(60)]; n0 = len(x.orders_); no = x.new_order; n = collections.Counter(); T = []
    def new_order(account, cid, side, otype, *a, **k):
        if side != 'SELL': return no(account, cid, side, otype, *a, **k)
        s = 'core' if cid.startswith('blco') else 'lab'; n[s] += 1
        if n[s] == 1: x.next_send = ['noanswer' if s == filled else 'lost']
        elif n[s] == 2: T.append((s, sim.t)); x.next_send = ['ok']
        if n[s] == 2 and s == 'core' and second == 'rest': k = dict(k, price=round(float(k['price']) * 1.02, 1))
        try: return no(account, cid, side, otype, *a, **k)
        finally:
            for o in x.orders_[n0:]:
                if o['cid'] == cid and n[s] == 1: x.hide[cid] = sim.t + 1e9; (o['true'] < o['qty'] - 1e-12 and x._fill(o, o['qty'] - o['true'], float(o['price'])))
    x.new_order = new_order; [b._new_chase(s, 'sell', .15, urgent=s == 'lab' or second != 'rest') for s in ('core', 'lab')]; [SC.step(b, sim) for _ in range(steps)]; S = lambda p: round(sum(o['true'] for o in x.orders_[n0:] if o['cid'].startswith(p) and o['side'] == 'SELL'), 8)
    return dict(lab=S('blla'), core=S('blco'), left=(round(b.st['lab']['lot'], 8), round(b.st['core']['btc'], 8)), bal=[r['sleeve'] for r in b.st['orders'].values() if r.get('from_bal')], step=len({t for _, t in T}) == 1 and len(T))


def c_two():
    # another sale of the bot can be the one that moved the balance: then neither is booked from it, and both exits go out (one that silently did not take place is worse than a second sale)
    def late(k=None):
        LB, sim, x, b = lone(dict(lab=.15, core=.15), manual=.2, halt='warn'); [SC.step(b, sim, dt=30.) for _ in range(60)]; n0 = len(x.orders_); silent(b, x, sim, 'lab', .15, 1e9); at = None
        for i in range(170):
            if i == k: x.next_send = ['lost']; b._new_chase('core', 'sell', .15, urgent=True)
            SC.step(b, sim)
            if at is None and any(r.get('from_bal') for r in b.st['orders'].values()): at = i
        return at, round(sum(o['true'] for o in x.orders_[n0:] if o['cid'].startswith('blla')), 8), round(sum(o['true'] for o in x.orders_[n0:] if o['cid'].startswith('blco')), 8), [t for _, t in b.told if 'יש עוד פקודה שלא ידוע איך הסתיימה' in t]
    k = late(); a = late(k[0] - 1) if k[0] else None
    check('C3. a sale of the lab that filled without an answer is booked from the balance after ten minutes; when a sale of the core was sent just before that and has no answer yet, nothing is booked from the balance: the lab\'s exit goes out, and the message says why (L7)', k[0] and k[1] == .15 and a[0] is None and a[1] == .3 and a[2] == .15 and len(a[3]) == 1, (k, a))
    c = both('lab', 'ok'); check('C4. two sales of the same size have no answer and only one of them filled, the lab\'s: the dollars fit both, so the core\'s, asked about first, is not taken for it; both exits go out (L8)', c['step'] == 2 and c['core'] == .15 and c['lab'] == .3 and not c['bal'] and c['left'] == (0., 0.), c)
    r = both('core', 'rest'); check('C13. the core\'s first sale filled and its second one waits unfilled in the exchange: the first can still be the one that took the bitcoin, so the lab\'s sale, which never reached the exchange, is not booked in its place and its exit goes out (until this fix it was booked, and nothing said that it had not taken place)',
          r['step'] == 2 and r['lab'] == .15 and not r['bal'] and r['left'][0] == 0., r)
    # a lost sale of the core in a moment when no bitcoin was missing cannot have been the one: the lab's silent fill is still booked from the balance, once
    LB, sim, x, b = lone(dict(lab=.15, core=.3), manual=.2, halt='warn'); [SC.step(b, sim, dt=30.) for _ in range(60)]; n0 = len(x.orders_); silent(b, x, sim, 'core', .15, 0., arrives=False); [SC.step(b, sim) for _ in range(20)]; silent(b, x, sim, 'lab', .15, 1e9); [SC.step(b, sim) for _ in range(100)]
    z = (round(sum(o['true'] for o in x.orders_[n0:] if o['cid'].startswith('blla')), 8), [r['sleeve'] for r in b.st['orders'].values() if r.get('from_bal')], round(b.st['lab']['lot'], 8), round(x.btc, 8), [bool(r.get('rel_miss')) for r in b.st['orders'].values() if r.get('released')])
    check('C14. ...but a lost sale of the core that went out again while nothing was missing does not count: the lab\'s sale that filled without an answer is booked from the balance, and nothing is sold twice', z == (.15, ['lab'], 0., round(.2 + .15, 8), [False]), z)


def c_rest():
    # an experiment that an earlier version ended, with bitcoin still in the core and no plan yet
    def go(plan):
        LB, sim, x, b = lone(dict(core=.008), usd=1000., cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False), chase_max_hours=.02)); b.st['core_mode'] = 'experiment'; b.st['experiment'] = dict(id='i1', state='off', stopped='x', budget_usd=400., loss_cap_pct=20.); b.save(); n0 = len(x.orders_)
        for _ in range(30): SC.step(b, sim, dt=20., plan=plan)
        return round(x.btc, 8), len(x.orders_) - n0
    a, c = go({}), go(dict(twin=dict(core_target=.5, decision_day='2027-01-15')))
    check('C5. an experiment that ended by anything but its loss cap waits for a plan before its bitcoin is sold; only the cap sells without one (L4)', a == (.008, 0) and c[0] == 0., (a, c))
    import cexapi as CX
    real = time.time; off = [0.]; time.time = lambda: real() + off[0]
    try: B = CX.Bucket(200); B.take(150); p = [round(B.left())]; off[0] = 15.; p.append(round(B.left())); off[0] = 90.; p.append(round(B.left())); off[0] = 89.; p.append(round(B.left()))
    finally: time.time = real
    check('C6. the points the client says are left include the ones the clock has given back since the last call (200 a minute, never more than 200): or lookups would wait although there is room (L12)', p == [50, 100, 200, 200], p)


def c_routes():
    E, b, A, P, row, click, pend = world_g('sub'); k = 'route:experiment:sub'; b.st['core_mode'] = 'experiment'; X = b.st['experiment'] = dict(id='i1', state='on', budget_usd=200., loss_cap_pct=20.); E.route_approval('experiment', 'sub', 'click'); X['loss_cap_pct'] = 35.; r = click('experiment'); w = k in pend(); a = A('experiment'); X.update(loss_cap_pct=10.); q = click('experiment'); z = A('experiment'); left = k in pend()
    check('C7. a larger loss cap of an experiment is a larger number by itself, with the same budget: it waits 24 hours; a smaller one holds at once (E3)', r.get('pending') and w and a['loss_cap_pct'] == 20. and q.get('renewed') and z['loss_cap_pct'] == 10., (r, a, q, z))
    check('C15. ...and the larger one that waited ends with it, in the account the approval belongs to (E4)', w and not left, (w, left))
    E, b, A, P, row, click, pend = world_g(); P(3.); E.route_approval('one_real', 'main', 'click'); b.st['harm'] = dict(s={}, cards={}, pages=[], demoted=dict(one_real=dict(t=1))); s = row()['say']; r = click(); d = 'one_real' in b.st['harm']['demoted']
    check('C8. a route the owner demoted, with its approval still in force and no number larger: the click asks for a new approval, which waits 24 hours, and the demotion holds until then (E5)', r.get('pending') and d and 'route:one_real:main' in pend() and 'אחרי 24 שעות' in s, (r, d, s))
    b.st.pop('harm'); E, b, A, P, row, click, pend = world_g(); P(3.); click(); P(9.); v = row(); check('C9. the row of a route shows the waiting request with the numbers it was asked with, also after the parameter changed (E10)', '3 מנות' in str(v.get('wait_he')) and '9 מנות' not in str(v.get('wait_he')), v.get('wait_he'))
    f0 = E.freeze_why; E.conf['enforce']['slo_freeze'] = 'on'; E.freeze_why = lambda *a, **k_: ['תקלה']
    try: s = click(); n = pend()['route:one_real:main']['args']['limits']['delta_lots']; P(2.); t = click(); m = pend()['route:one_real:main']['args']['limits']['delta_lots']
    finally: E.freeze_why = f0; E.conf['enforce'].pop('slo_freeze', None)
    check('C10. while new risk is frozen a request with a larger number is refused and the one that waits stays as it is; smaller numbers in its place lower what will come into force, so they are taken (E14)', s.get('ok') is False and s.get('code') == 'slo_freeze' and n == 3. and t.get('pending') and t.get('clock_kept') and m == 2., (s, n, t, m))


CLICKS = r""" Q.shift()(J(C.old));await spin();out.first=see();
 load();await spin();const a=Q.shift();load();await spin();const b_=Q.shift();b_(J(C.new));await spin();out.newer=see();a(J(C.older));await spin();out.older=see();          // two redraws with no click between: the first one is answered last
 load();await spin();Q.shift()(J(C.old));await spin();const b=row().children[2].children.find(x=>x.tagName==='button');const p=b.onclick();await spin();PA();await p;out.no=see();
 load();await spin();while(Q.length)Q.shift()(J(C.old));await spin();out.again=see();console.log(JSON.stringify(out))})();
"""


def c_page():
    import subprocess, consent as CN
    node = shutil.which('node') or shutil.which('nodejs')
    if not node: check('C11. (node is not here: the page is checked by tests/test_v009_ui.py in CI)', True); return
    src = open(os.path.join(here, 'test_v011_s2c_fix2.py'), encoding='utf-8').read(); P = src[src.index('PAGE = r"""') + 11:]; P = P[:P.index('"""')]; P = P[:P.index(" Q.shift()(J(C.old))")] + CLICKS
    d = tempfile.mkdtemp(prefix='finb_'); SC.HOMES.append(d); js, cf = os.path.join(d, 'p.js'), os.path.join(d, 'c.json'); open(js, 'w', encoding='utf-8').write(P); K = 'loss_stop'
    C = dict(kind=K, he='השורה', control=dict(ok=True, consent=dict(kinds={K: dict(he='השורה', group='g', what='x')}, groups=[dict(key='g', he='g')]), state={K: {}}, log=[], acct='main'), old=dict(mode='shadow', on=False), older=dict(mode='shadow', on=False), new=dict(mode='on', on=True), answer=dict(ok=False, error='הבקשה נדחתה'))
    json.dump(C, open(cf, 'w', encoding='utf-8'), ensure_ascii=False); r = subprocess.run([node, js, os.path.join(APP, 'control.html'), cf], capture_output=True, text=True, encoding='utf-8', timeout=120)
    try: o = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: o = dict(err=(r.stdout + r.stderr)[-1200:])
    f, n, z, x, g = (o.get(k) or {} for k in ('first', 'newer', 'older', 'no', 'again'))
    check('C11. two redraws of the control page run at once and the older is answered last: the row keeps the newer state (H6)', n.get('state') and n['state'] != f.get('state') and z.get('state') == n['state'], o)
    check('C12. a refusal is written in the row with the colour of an error, at once and after the next redraw (H5)', x.get('res') and 'הבקשה נדחתה' in x['res'][0] and 'bad' in x['cls'][0].split() and g.get('cls') == x['cls'], o)


# ================================================================ T. the texts of the rules page and of the messages (S2C-B7)
def t_texts():
    import policy as POL
    off = {(s, k): str(v.get('off_means') or '') for s in ('live', 'engine', 'param', 'enforce') for k, v in POL.registry(s).items()}; he = lambda s, k: str(POL.registry(s)[k].get('he') or '')
    odd = [k for k, t in off.items() if t.count('(') != t.count(')')]; cut = [k for k, t in off.items() if t.startswith('כבוי') and not re.match(r'כבוי\s*[=:]', t)]
    F = {t: POL._off_means(t) for t in ('א (כבוי = כמו קודם)', 'א (כבוי = כמו קודם (V0.10))', 'מתג שהיה כבוי. ב. כבוי = חמישה (או שישה) ימים', 'כשהוא כבוי אין הסבר', 'א כבוי: ב', None)}
    check('T1. what a switch does when it is off is read from the sentence that says it, whole: no text of the rules page is cut in the middle of its brackets, and none begins at another place where the word is written', not odd and not cut and list(F.values()) == ['כבוי = כמו קודם', 'כבוי = כמו קודם (V0.10)', 'כבוי = חמישה (או שישה) ימים', None, 'כבוי: ב', None] and len(off) > 150, (odd[:6], cut[:6], F))
    with Clock() as c:
        E, b, A, P, row, click, pend = world_g('sub'); b.st['core_mode'] = 'experiment'; X = b.st['experiment'] = dict(id='i1', state='on', budget_usd=300., loss_cap_pct=20.); E.route_approval('experiment', 'sub', 'click'); E.env_route_set(dict(route='experiment', acct='sub', revoke=True)); f = lambda: E.route_note(dict(ok=True), E.route_clicked(b, 'experiment', {}, dict(ok=True))).get('note') or ''
        a = f(); c.adv(20.); X['budget_usd'] = 100.; z = f(); y = f(); at = pend()['route:experiment:sub']['at_s']
    check('T2. the answer of a click says "waits 24 hours" only of a request that starts its 24 hours now; one that keeps the clock of an earlier request (20 of its 24 hours have passed), or was there already, names the hour alone', 'ממתין 24 שעות: עד ' + at in a and all('24 שעות' not in t and 'ממתין עד ' + at in t for t in (z, y)), (a, z, y))
    LB, sim, x = SC.world(3, flat=True, btc=0., usd=1.); b = SC.bot(LB, sim, x); d = [str(s.get('detail')) for s in b.test_connection().get('steps') or []]; s = open(os.path.join(APP, 'livebot.py'), encoding='utf-8').read()
    check('T3. "not enough free dollars" of the connection test and of the two order tests is followed by the amount that is needed, and says so', any(re.search(r'אין מספיק דולרים פנויים לבדיקה \(דרושים \d+\.\d\d\$\)', t) for t in d) and s.count('(דרושים {qty') == 3 and not re.search(r'דולרים פנויים[^(\n\']{0,12}\(\{qty', s), d)
    D = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); t = D['_doc_V0.11']['enforce.lookup_before_resend']
    z = D['_doc_V0.11']['live.safety.exp_end_v7ns']; check('T5. the explanation of live.safety.exp_end_v7ns says what happens when there is no plan yet: after the loss cap the bitcoin is sold at once, after any other end it waits for the next plan (what C5 checks in the code)', 'אחרי סוף מכל סיבה אחרת הביטקוין של הניסוי ממתין לתוכנית הבאה' in z and 'אחרי תקרת ההפסד, כשהמעטפת ב-on ואין עדיין אף תוכנית' in z, z)
    check('T4. the explanation of enforce.lookup_before_resend begins with what it does, and what happens after a start stands near its end', t.index('בדיקה מול הבורסה לפני שליחה חוזרת') < 120 and t.index('אחרי הפעלה, פקודה של הריצה הקודמת') > len(t) * .6 and t.count('אחרי הפעלה, פקודה של הריצה הקודמת') == 1, t[:200])


def d_legal():
    import venuewatch as VW
    S = lambda k: f'The keeper number {k} of the village tells you in this paragraph how the lamp is lit and put out.'; D = lambda t, d, *ls: '\n'.join((t, f'Last update: {d}') + ls)
    def go(a, b): W = {}; VW.l2c_step(W, 'x', '\n'.join(a), 1e9); c = VW.l2c_step(W, 'x', '\n'.join(b), 1e9 + 86400); return '' if c is None else VW.l2c_text(c)
    two = go([D('Card Rules', '2025-01-01', S(1)), D('Card Rules', '2025-02-01', S(2))], [D('Card Rules', '2026-01-01', S(11)), D('Card Rules', '2026-02-01', S(12))]); order = go([D('Card Rules', '2025-01-01', S(1)), D('Card Rules', '2025-02-01', S(1))], [D('Card Rules', '2025-02-01', S(1)), D('Card Rules', '2025-01-01', S(1))])
    check('D1. two documents of one title that both changed, or only changed places: "documents of this title changed or changed places", with no number of them (until this fix "one of the documents")', all('מסמכים בכותרת הזו השתנו או החליפו מקום' in t and 'אחד המסמכים' not in t for t in (two, order)), (two[:200], order[:200]))
    short = go([D('Notice', '2025-01-01', 'Short words.'), D('Terms Of Use', '2025-04-01', S(6))], [D('Notice', '2026-01-01', 'Short words.'), D('Terms Of Use', '2026-04-01', S(7))]); L = VW.legal_docs('\n'.join((D('Notice', '2025-01-01', 'Short words.'), D('Bare', '2025-01-02'), D('Terms Of Use', '2025-04-01', 'a', 'b', S(6)))))
    check('D2. the first sentence of a document is searched only up to the title of the next one: a short document that got a new date is "updated from A to B" also when its neighbour was rewritten', '2025-01-01 ← 2026-01-01' in short and [x['intro'] for x in L] == ['Short words.', '', S(6)], (short[:300], L))
    k = open(os.path.join(APP, '..', 'KNOWN_LIMITS.txt'), encoding='utf-8').read(); p = k[k.index('עמודים משפטיים של הזירה'):][:1200]; same = go([D('A', '2025-01-01', S(1))], [D('A', '2025-01-01', S(2))]); moved = go([D('A', '2025-01-01', S(1))], [D('B', '2025-01-01', S(1))]); date = go([D('A', '2025-01-01', S(1))], [D('A', '2025-01-02', S(1))])
    check('D3. the known limits say what is true: a new title or date is never missed, a text that changed under the same date is not seen', same == '' and moved and date and 'לא מתפספס' in p and 'בלי שהתאריך שלו השתנה' in p and 'אף שינוי לא מתפספס' not in k, (same, moved[:80], date[:80], p[:300]))


def z_same():
    import livebot as LB, policy as POL
    d = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); D = d['_doc_V0.11']; R = POL.registry('engine')
    check('Z1. the switches of this batch are on by default, in the example, explained and on the rules page: live.safety.balance_confirm and engine_safety.exec_propose; engine_safety.exec_auto says what happens now', d['live']['safety'].get('balance_confirm') is True and LB.V006_SAFE['balance_confirm'][0] is True and 'live.safety.balance_confirm' in D
          and d['engine_safety'].get('exec_propose') is True and 'engine_safety.exec_propose' in R and R['engine_safety.exec_propose'].get('off_means', '').startswith('כבוי =') and 'exec_propose' in R['engine_safety.exec_auto'].get('he', '') + str(R['engine_safety.exec_auto']) and 'רק מציע' in D['engine_safety.exec_propose'], (R.get('engine_safety.exec_propose'), R.get('engine_safety.exec_auto')))
    kl = [x for x in open(os.path.join(APP, '..', 'KNOWN_LIMITS.txt'), encoding='utf-8').read().split('\n- ') if 'live.safety.balance_confirm' in x]
    check('Z3. the switch says that ended orders are read again too, for how long (param.gate.settle_s), what the outer limit is (5 minutes from the first difference, whatever else goes out), and that a late record is an assumption and not a measurement of the exchange; the limit of a record later than that is named, with a number',
          all('param.gate.settle_s' in x and '5 דקות מההפרש הראשון, גם כש' in x and 'לא מדידה של הבורסה' in x and 'שהסתיימו לא מזמן' in x for x in (LB.V006_SAFE['balance_confirm'][1], D['live.safety.balance_confirm'])) and any('param.gate.settle_s' in x and 'מתוך 60' in x and 'לא נמדד' in x for x in kl), (LB.V006_SAFE['balance_confirm'][1], kl))
    # a healthy exchange: the same orders and the same calls with the confirmation of the balance and without it
    def go(on):
        LB_, sim, x, b = lone(dict(core=.3, lab=.2), flat=False, halt='warn', safety=dict(balance_confirm=on)); b._new_chase('core', 'sell', .1, urgent=False); [SC.step(b, sim) for _ in range(40)]; b._new_chase('lab', 'sell', .2, urgent=True); [SC.step(b, sim) for _ in range(40)]
        return [(o['side'], o['qty'], o['price'], o['true']) for o in x.orders_], [c for _, c in x.calls_log], round(b._books_btc(), 8)
    a, c = go(True), go(False); check('Z2. on an exchange that answers in time the confirmation of the balance costs nothing: the same orders, the same requests, the same books', a == c and len(a[0]) >= 2, (len(a[1]), len(c[1]), a[0][:3], c[0][:3]))


sect('B1_false', b_false)
sect('B3_real', b_real)
sect('B6_silent', b_silent)
sect('B12_wait', b_wait)
sect('B12b_unbooked', b_unbooked)
sect('B9_random', b_random)
sect('B14_late', b_late)
sect('B19_late_loss', b_late_loss)
sect('B21_late_exits', b_late_exits)
sect('B24_late_random', b_late_random)
sect('X1_clock', x_clock)
sect('X3_row', x_row)
sect('X9_no', x_no)
sect('X12_back', x_back)
sect('X14_off', x_off)
sect('X16_boot', x_boot)
sect('X18_page', x_page)
sect('X22_random', x_random)
sect('X23_rows', x_rows)
sect('G1_numbers', g_numbers)
sect('G7_words', g_words)
sect('G14_window', g_window)
sect('G9_random', g_random)
sect('G10_ended', g_ended)
sect('C1_cash', c_cash)
sect('C3_two', c_two)
sect('C5_rest', c_rest)
sect('C7_routes', c_routes)
sect('C11_page', c_page)
sect('T1_texts', t_texts)
sect('D1_legal', d_legal)
sect('Z1_same', z_same)

if __name__ == '__main__':
    SC.cleanup(); print('\n' + ('ALL PASS' if not FAILED else f'{len(FAILED)} FAILED: ' + '; '.join(FAILED)[:2000])); sys.exit(1 if FAILED else 0)
