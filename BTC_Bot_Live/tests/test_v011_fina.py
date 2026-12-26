"""V0.11, the independent last checks of orders and money (batch FINA): one part for each finding of the last checkers of the send path (S2C), the third check's leftovers and
the owner's exits. The executor itself (LiveBot on its own RealVenue) against the in-process CEX.IO of s2c_scen.py on a simulated clock. No internet, no keys, no real
orders; synthetic prices only (no stored market data is read).

Each section stands alone. A = the dollars decide about a lost sale, and the owner's own trades on the site (issue 1); F = one lot of the harvest has one live sale (2);
B = an exit the exchange does not fill (3, 11, 12, 13); L = the emergency sale (4, 5, 6, 8); O = an old fill waits (7); E = an experiment that ended by its loss cap (9);
R = the room for a harvest request (10); W = the watchdog's own checks (14); Z = the switches, the texts, and a healthy exchange.
Second fix round (FINA-R1 to R5): O6-O25 = an exit is never held by a booking, nor for good by an order the exchange does not answer about (R1); A17-A19 = a sale of the owner's that the bot already follows (R2); E = after the loss
cap (R3); L16-L17, Z6-Z7 = the texts of the emergency sale and of the kill switch's count (R4, R5)."""
import os, sys, json, time, shutil, collections
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
# the helpers of the first fix round's file (check, sect, blocks, lone...), without its sections
_p = os.path.join(here, 'test_v011_s2c_fix.py'); _s = open(_p, encoding='utf-8').read(); _g = {'__file__': _p, '__name__': 's2c_fix_helpers'}
exec(compile(_s[:_s.index("\nsect('")], _p, 'exec'), _g)
globals().update({k: _g[k] for k in ('SC', 'FAILED', 'check', 'sect', 'blocks', 'sent')})
import s2c_long as LG


def lone(sleeve='lab', btc=.5, manual=0., safety=None, enforce=None, cfg=None, usd=100000., seed=3, flat=True, **cex):
    """a real-money executor with no sleeve of its own running: the test makes the chases"""
    LB, sim, x = SC.world(seed, flat=flat, btc=btc + manual, usd=usd, **cex)
    b = SC.bot(LB, sim, x, cfg=dict(dict(chase_max_hours=1., chase_minutes=15, sleeves=dict(core=False, bid=False, swing=False, lab=False)), **(cfg or {})), enforce=enforce, safety=dict(dict(kill_switch=False), **(safety or {})))
    b.st['core']['btc'] = btc if sleeve == 'core' else 0.; b.st['lab']['lot'] = btc if sleeve == 'lab' else 0.
    if manual: b.st['manual'].update(lot=manual, keep=manual)
    b.save(); b.told = []; b.notify = lambda t, _b=b, _s=sim: _b.told.append((_s.t, str(t))); SC.step(b, sim); return LB, sim, x, b


def own(x, sim, side, qty, px=None, hide=0.):
    """the owner trades by hand on the site; the archive lists it `hide` seconds later"""
    x.settle(); cid = f'web{len(x.orders_)}'; x.hide[cid] = sim.t + hide
    return x._receive(sim.t, dict(cid=cid, side=side, otype='Limit' if px else 'Market', qty=qty, price=px, tif='GTC' if px else 'IOC', exp=None, extra={}, stamp=sim.t))


def ev(b, *w): return [str(e.get('text')) for e in b.st['events'] if all(z in str(e.get('text')) for z in w)]
def gap(b, x): return round(x.btc - b._books_btc(), 8)
def bot_sales(x, n0=0, pre='bl'): return [o for o in x.orders_[n0:] if o['cid'].startswith(pre) and o['side'] == 'SELL']
def total(L): return round(sum(o['true'] for o in L), 8)


# ================================================================ A. the dollars decide about a sale without an answer, but only when nothing else explains what is missing (issue 1)
def hand(sleeve, when, hq, lag=0., urgent=True, safety=None, q=.15, side='SELL', steps=200, how='lost'):
    """a sale of the bot that never arrived; the owner, told to look at the site, trades by hand there; the archive shows his trade `lag` seconds later"""
    LB, sim, x, b = lone(sleeve, btc=q, manual=.2, safety=safety)
    for _ in range(60): SC.step(b, sim, dt=30.)
    x.next_send = [how]; t0 = sim.t; n0 = len(x.orders_); b._new_chase(sleeve, 'sell', q, urgent=urgent); SC.step(b, sim); w = None; bal = 0
    for i in range(steps):
        if w is None and sim.t - t0 >= when: w = own(x, sim, side, hq, hide=lag)
        SC.step(b, sim); bal = max(bal, sum(1 for r in b.st['orders'].values() if r.get('from_bal') and not r.get('bal_back')))
    return dict(sold=total(bot_sales(x, n0)), gap=gap(b, x), manual=round(b.st['manual'].get('lot') or 0., 8), left=round((b.st['core']['btc'] if sleeve == 'core' else b.st['lab'].get('lot') or 0.), 8), booked=bal, b=b, x=x, sim=sim, t0=t0)


brief = lambda R: {k: {z: v[z] for z in v if z not in ('b', 'x', 'sim')} for k, v in R.items()}


def a_hand():
    C = [(s, w, hq, lag) for s in ('core', 'lab') for w, hq, lag in ((30, .15, 1200.), (30, .05, 1200.), (30, .05, 300.), (30, .05, 0.), (590, .05, 0.))]
    R = {c: hand(*c) for c in C}
    check('A1. an exit of the core or the lab whose sale never reached the exchange, and a sale by hand on the site of the same size or of a third of it (30 or 590 s after it; the archive lists it at once, 5 or 20 minutes later): all of the exit is sold and the books are the exchange\'s; '
          'until this fix the hand sale was taken for the bot\'s own in all ten (up to the whole exit was never sold, and the books held the difference for good)', all(abs(v['sold'] - .15) < 2e-8 and v['gap'] == 0. for v in R.values()), brief(R))
    N = {(s, g): hand(s, 30, .15, float(g)) for s in ('core', 'lab') for g in (680, 690, 700, 710)}
    check('A14. the archive lists his sale only in the last seconds before the decision (it was silent for eleven minutes): the archive is read there and then, not at the next two-minute look, so nothing is booked from the balance and all of the exit goes out', all(v['booked'] == 0 and abs(v['sold'] - .15) < 2e-8 and v['gap'] == 0. for v in N.values()), brief(N))
    r = R['lab', 30, .15, 1200.]; b = r['b']; J = SC.journal_rows(b); K = collections.Counter(j[1] for j in J); m = ev(b, 'שנרשמה לפי היתרה, לא בוצעה')
    check('A2. ...when the archive is silent past the decision the sale is booked from the balance first; the hand sale that appears later takes the booking back: the sleeve gets its BTC again, the hand sale is booked once against the owner\'s own lot, a journal row undoes the first, a pushed message says that the exit had not gone out and goes out now, and it does',
          r['booked'] == 1 and K.get('back') == 1 and len(m) == 1 and any('שנרשמה לפי היתרה, לא בוצעה' in t for _, t in b.told) and abs(r['manual'] - .05) < 1e-8 and r['left'] < 2e-8, (r['booked'], dict(K), m, r['manual'], r['left']))
    P = b.stats(); L = {k: (P['parts'].get(k) or {}).get('sells') for k in ('lab', 'manual')}; W = {k: round((P['parts'].get(k) or {}).get('sold_usd') or 0.) for k in L}
    check('A3. ...and the bot\'s own statistics hold each of the two sales once', L == dict(lab=1, manual=1) and W['lab'] == W['manual'] > 7000 and P['total']['fills'] == 2, (L, W, P['total'].get('fills')))


def a_later():
    # the way back when the bot is off for a day in between, and when the site lists the hand sale only four days later, while the bot runs (orders older than three days leave the books)
    def go(days, off):
        LB, sim, x, b = lone('lab', btc=.05, manual=.2)
        for _ in range(40): SC.step(b, sim, dt=30.)
        x.next_send = ['lost']; n0 = len(x.orders_); b._new_chase('lab', 'sell', .05, urgent=True); SC.step(b, sim); own(x, sim, 'SELL', .05, hide=3600. if off else days * 86400.)
        for _ in range(80): SC.step(b, sim)
        a = (sum(1 for r in b.st['orders'].values() if r.get('from_bal')), round(b.st['lab']['lot'], 8), total(bot_sales(x, n0)))
        if off: b.save(); sim.advance(days * 86400.); b = SC.bot(LB, sim, x, home=b.home, cfg=dict(sleeves=dict(core=False, bid=False, swing=False, lab=False)), safety=dict(kill_switch=False))
        else:
            for _ in range(int(days * 48)): SC.step(b, sim, dt=1800.)
        for _ in range(80): SC.step(b, sim)
        return dict(before=a, sold=total(bot_sales(x, n0)), gap=gap(b, x), lab=round(b.st['lab'].get('lot') or 0., 8), manual=round(b.st['manual']['lot'], 8))
    R = {k: go(*k) for k in ((1, True), (4, True), (4, False))}
    check('A5. the hand sale is found only a day or four days later, by the bot\'s next start or while it runs: the booking is taken back all the same, and the exit goes out then', all(v == dict(before=(1, 0., 0.), sold=.05, gap=0., lab=0., manual=.15) for v in R.values()), R)


def a_over():
    """the owner sells by hand more than his own lot: a part of what he sold was the sleeve's"""
    def go(sleeve, own_, hq):
        LB, sim, x, b = lone(sleeve, btc=.05, manual=own_)
        for _ in range(40): SC.step(b, sim, dt=30.)
        x.next_send = ['lost']; n0 = len(x.orders_); b._new_chase(sleeve, 'sell', .05, urgent=True); SC.step(b, sim); own(x, sim, 'SELL', hq, hide=1200.)
        for _ in range(200): SC.step(b, sim)
        return dict(sold=total(bot_sales(x, n0)), gap=gap(b, x), left=round(b.st['core']['btc'] if sleeve == 'core' else b.st['lab'].get('lot') or 0., 8), manual=round(b.st['manual'].get('lot') or 0., 8), back=sum(1 for r in b.st['orders'].values() if (r.get('bal_back') or {}) and r['cid'].startswith('bl')))
    R = {(s, m): go(s, m, .05) for s in ('lab', 'core') for m in (.02, 0.)}
    check('A16. the owner sold 0.05 by hand and only 0.02 (or nothing) of it was his: the booking is taken back, what he sold of the sleeve is gone from its books too, and the exit sells just what is left at the exchange', all(abs(v['sold'] - k[1]) < 2e-8 and v['gap'] == 0. and v['left'] < 1e-7 and v['manual'] == 0. and v['back'] == 1 for k, v in R.items()), R)


def a_day():
    """V7's target goes to 0, the core's sale is lost; the next decision ends that chase; a day later the core has to sell, and the owner sold by hand a minute before"""
    def go(hq):
        LB, sim, x, b = lone('core', btc=.05, manual=.2, cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False), chase_max_hours=6.), usd=20.); P = lambda w, d: dict(twin=SC.twin(w, d, sim))
        for _ in range(12): SC.step(b, sim, plan=P(1., 'd1'))
        t0 = sim.t; x.next_send = ['lost']; SC.step(b, sim, plan=P(0., 'd2')); SC.step(b, sim, plan=P(0., 'd2')); SC.step(b, sim, plan=P(1., 'd3')); lost = sum(bool(r['side'] == 'sell') for r in b.st['orders'].values())
        while sim.t - t0 < 86400: SC.step(b, sim, dt=120., plan=P(1., 'd3'))
        q1 = b.st['core']['btc']; n1 = len(x.orders_)
        if hq: own(x, sim, 'SELL', hq, hide=3600.)
        for _ in range(6): SC.step(b, sim, plan=P(1., 'd3'))
        for _ in range(80): SC.step(b, sim, plan=P(0., 'd4'))
        for _ in range(420): SC.step(b, sim, dt=60., plan=P(0., 'd4'))
        return dict(lost=lost, had=round(q1, 8), sold=total(bot_sales(x, n1)), gap=gap(b, x), left=round(b.st['core']['btc'], 8))
    R = {h: go(h) for h in (0., .01, .05)}
    check('A6. the core\'s sale was lost and a new daily target ended that exit; a day later V7 says 0% again, a minute after the owner sold 0, 0.01 or 0.05 by hand: the core sells all it holds (the balance of the day before does not decide); until this fix the owner\'s sale was booked as the core\'s and 0.01 or all of it stayed', all(v['lost'] >= 1 and v['sold'] > v['had'] - 2e-8 and v['gap'] == 0. and v['left'] < 1e-7 for v in R.values()), R)

    def again(sleeve, q, hq):
        LB, sim, x, b = lone(sleeve, btc=q, manual=.2)
        for _ in range(40): SC.step(b, sim)
        x.next_send = ['lost']; t0 = sim.t; n0 = len(x.orders_); b._new_chase(sleeve, 'sell', q, urgent=True); SC.step(b, sim); b.st['chases'].clear()
        while sim.t - t0 < 86400.: SC.step(b, sim, dt=60.)
        own(x, sim, 'SELL', hq, hide=3600.)
        for _ in range(6): SC.step(b, sim)
        b._new_chase(sleeve, 'sell', q, urgent=True)
        for _ in range(60): SC.step(b, sim)
        s1 = total(bot_sales(x, n0))
        for _ in range(80): SC.step(b, sim, dt=60.)
        return dict(sold=s1, end=total(bot_sales(x, n0)), gap=gap(b, x))
    G = {a: again(*a) for a in (('lab', .02, .02), ('lab', .02, .005), ('core', .02, .005))}
    check('A7. the same for the lab and the core with a chase that ended by itself and was asked again a day later: all of it is sold within ten minutes, whatever the owner sold a minute before (his sale is listed an hour later)', all(abs(v['sold'] - .02) < 2e-8 and v['end'] == v['sold'] and v['gap'] == 0. for v in G.values()), G)


def a_other():
    """another order of the bot itself explains the missing BTC: a resting take-profit that fills, shown some seconds later"""
    def go(hq, q=.01, safety=None):
        LB, sim, x, b = lone('lab', btc=q, manual=.05, safety=safety); m = sim.mid(); P = dict(harvest=dict(SC.HV_PLAN)); SC.ladder(b, sim, budget=3000., lots=[(hq, m * .99, m * 1.004)]); x.btc += hq; b.save()
        for _ in range(40): SC.step(b, sim, plan=P)
        x.next_send = ['lost']; n0 = len(x.orders_); b._new_chase('lab', 'sell', q, urgent=True); SC.step(b, sim, plan=P); b.st['chases'].clear()
        for _ in range(90): SC.step(b, sim, plan=P)
        tp = next(o for o in x.orders_ if o['side'] == 'SELL' and o['status'] == 'NEW'); x._fill(tp, tp['qty'], tp['price'], record=False); x.late.append((sim.t + 25., tp, tp['qty'])); b._new_chase('lab', 'sell', q, urgent=True)
        for _ in range(30): SC.step(b, sim, plan=P)
        return dict(sold=total(bot_sales(x, n0, 'blla')), gap=gap(b, x), bal=[r['from_bal']['btc'] for r in b.st['orders'].values() if r.get('from_bal')])
    R = {h: go(h) for h in (.01, .003)}
    check('A8. a resting sale of the harvest fills and its record says so 25 s later, while the lab\'s sale from a quarter of an hour ago is still lost: the BTC that is missing is the harvest\'s, the lab sells its whole lot and nothing is booked from the balance; until this fix the lab\'s exit was booked with no sale at all', all(v == dict(sold=.01, gap=0., bal=[]) for v in R.values()), R)


def a_limit():
    """what cannot be told apart, said in the message; and what the dollars rule was made for, unchanged"""
    def go(dq, how='lost', hide=0., later=0.):
        LB, sim, x, b = lone('lab', btc=.05, manual=.2)
        for _ in range(40): SC.step(b, sim, dt=30.)
        x.next_send = [how]; n0 = len(x.orders_); b._new_chase('lab', 'sell', .05, urgent=True); SC.step(b, sim); m = sim.mid()
        for o in x.orders_[n0:]: x.hide[o['cid']] = sim.t + hide
        x.btc -= dq; x.usd += dq * m
        for _ in range(100): SC.step(b, sim)
        if later:
            own(x, sim, 'SELL', later)
            for _ in range(40): SC.step(b, sim)
        return dict(sold=total(bot_sales(x, n0)), n=len(bot_sales(x, n0)), gap=gap(b, x), manual=round(b.st['manual']['lot'], 8), said=[t for t in ev(b, 'היתרה מראה') if 'הפקדת דולרים' in t or 'הפקד' in t], told=any('היתרה מראה' in t for _, t in b.told))
    H = go(.05); T = go(0., 'noanswer', 2400.)
    check('A9. the stated limit: BTC taken out and dollars of the same worth put in while the sale is lost look exactly like the sale: the exit does not go out, and the pushed message names this case and asks the owner to look at the site and sell himself', H['sold'] == 0. and H['gap'] == 0. and len(H['said']) == 1 and H['told'] and 'משכת' in H['said'][0] and 'באתר' in H['said'][0], H)
    check('A10. a sale that did fill while the archive is silent for 40 minutes is still booked once from the balance and never sent a second time (passes on both)', T['n'] == 1 and T['sold'] == .05 and T['gap'] == 0., T)
    U = go(0., 'noanswer', 7200., later=.05)
    check('A15. the same, and a quarter of an hour after the booking the owner sells just as much by hand: his sale is later than the span of the booking, so the booking stays, his own lot pays for his sale, and the exit is not sent a second time (passes on both)', U['n'] == 1 and U['sold'] == .05 and U['gap'] == 0. and U['manual'] == .15, U)
    O = {s: hand('lab', 30, .05, 1200., safety=s and dict(exit_cash_check=False)) for s in (None,)}; F = hand('lab', 30, .05, 1200., safety=dict(exit_cash_check=False)); rec = [r for r in F['b'].st['orders'].values() if r.get('sleeve') == 'lab']
    check('A11. live.safety.exit_cash_check off: the second sale goes out without the dollars, nothing is booked from the balance and no field of this rule is in the books, as before', F['booked'] == 0 and abs(F['sold'] - .15) < 2e-8 and not any(k in r for r in rec for k in ('from_bal', 'ask_t', 'ask_gap', 'bal_back')) and 'cash0' not in F['b'].st and O[None]['gap'] == 0., (brief({'off': F}), [sorted(r) for r in rec][:2]))


def a_harvest():
    """the lot of the harvest: 'sell now' lost, the owner sells the same size by hand, the archive is silent for 25 minutes"""
    def go(hq):
        LB, sim, x, b = lone('core', btc=0., manual=.05); m = sim.mid(); P = dict(harvest=dict(SC.HV_PLAN)); SC.ladder(b, sim, budget=3000., lots=[(.01, m * .99, m * 1.2)]); x.btc += .01; b.save()
        for _ in range(10): SC.step(b, sim, plan=P)
        n0 = len(x.orders_); x.next_send = ['lost']; l = b.st['harvest']['real']['lots'][0]; b._cancel(b.st['orders'][l['sell_cid']]); l['sell_now'] = True          # (hv_sell_all, one lot)
        SC.step(b, sim, plan=P); own(x, sim, 'SELL', hq, hide=1500.); mid_ = None
        for i in range(260):
            SC.step(b, sim, plan=P)
            if i == 100: mid_ = (round(b.hv_btc(), 8), sum(1 for r in b.st['orders'].values() if r.get('from_bal')))
        c = b.st['harvest']['real']; return dict(mid=mid_, unclear=len(ev(b, 'לא ברור שהיא בוצעה')), sold=total(bot_sales(x, n0)), lots=[round(l['q'], 8) for l in c['lots']], gap=gap(b, x), manual=round(b.st['manual']['lot'], 8), back=len(ev(b, 'שנרשמה לפי היתרה, לא בוצעה')))
    R = go(.01)
    Q = go(.0033)
    check('A4. only a third of a lost sale\'s BTC is missing, and the sale was a limit order that can rest, not an immediate one: that is not said to be the sale (nothing shows that a third of it filled): nothing is booked from the balance and the whole lot is sold, with the warning; until this fix a third was booked as sold', Q['mid'][1] == 0 and Q['unclear'] == 1 and Q['back'] == 0 and Q['sold'] == .01 and Q['lots'] == [] and Q['gap'] == 0., Q)
    check('A12. a lot of the harvest that was booked as sold from the balance is opened again when the owner\'s hand sale shows up, and is sold then, once', R['mid'] == (0., 1) and R['back'] == 1 and R['sold'] == .01 and R['lots'] == [] and R['gap'] == 0. and R['manual'] == .04, R)


def a_arm():
    """some schedules of the long run's own arm (tests/s2c_long.py, arm 'hand'): a lost sale, a silent archive and the owner's hand trades of random size and time"""
    R = [SC.Hand(SC.make_schedule(s), list(SC.DEDUP.values())[s % 4], enforce=LG.OFF, fast=True).run() for s in ARM]
    bad = [{k: r[k] for k in ('seed', 'sleeve', 'gap', 'done', 'sold', 'q', 'over', 'hand')} for r in R if LG.isbad(r)]
    check(f'A13. {len(ARM)} drawn schedules of the arm "hand" that the code before this fix failed: the books are the exchange\'s and every exit took place, or the owner was told', not bad and sum(r['back'] for r in R) >= 4, (bad, sum(r['back'] for r in R)))


# ================================================================ F. one lot of the harvest has at most one live sale, checked where it is sent (issue 2)
def f_lot():
    def go(hid, core=.02, own_=.05, enforce=None, newer_part=False):
        LB, sim, x, b = lone('core', btc=core, manual=own_, enforce=enforce); m = sim.mid(); P = dict(harvest=dict(SC.HV_PLAN)); q = .01; SC.ladder(b, sim, budget=3000., lots=[(q, m * .99, m * 1.004)]); x.btc += q; b._need_bal = True; b.save(); t0 = sim.t; x.next_send = ['noanswer']; n0 = len(x.orders_)          # (_need_bal: the lot is put in the books by hand; the balance read before it does not have it)
        SC.step(b, sim, plan=P)
        for o in x.orders_[n0:]: x.hide[o['cid']] = t0 + hid
        two = 0; S = lambda: [o for o in x.orders_ if o['side'] == 'SELL' and o['cid'].startswith('blha')]
        for i in range(int(hid // 10) + 60):
            SC.step(b, sim, plan=P); R_ = b.st['orders']; two = max(two, sum(1 for o in S() if o['status'] == 'NEW' and (R_.get(o['cid']) or {}).get('status') == 'open' and not R_[o['cid']].get('cancel_req')))
        live = [o for o in S() if o['status'] == 'NEW']; lot = b.st['harvest']['real']['lots'][0]; ptr = lot.get('sell_cid') == (live[0]['cid'] if len(live) == 1 else None)
        for o in live: x._fill(o, o['qty'], o['price'])
        for i in range(30): SC.step(b, sim, plan=P)
        return dict(live=len(live), two=two, ptr=ptr, sent=len(S()), sold=total(S()), gap=gap(b, x), manual=round(b.st['manual']['lot'], 8), core=round(b.st['core']['btc'], 8))
    R = {(h, c): go(h, c) for h in (60., 150., 300., 580.) for c in (0., .02)}
    check('F1. a take-profit without an answer that the exchange shows only 60, 150, 300 or 580 s later, with and without a core: the lot has one live sale at the end and points to it, it sells its 0.01 once, and the owner\'s own lot and the core keep theirs; until this fix two sales of the lot were live and both filled', all(v['live'] == 1 and v['two'] <= 1 and v['ptr'] and v['sold'] == .01 and v['gap'] == 0. and v['manual'] == .05 and v['core'] == k[1] for k, v in R.items()), R)
    N = {(h, c): go(h, c) for h in (900., 1500.) for c in (0., .02)}
    check('F5. ...and one that is hidden for 15 or 25 minutes, so that a second sale went out after ten (when the account has other BTC): when the first is found the second is cancelled, the first is the lot\'s again, and the lot is sold once', all(v['live'] == 1 and v['two'] <= 1 and v['ptr'] and v['sold'] == .01 and v['gap'] == 0. and v['manual'] == .05 and v['core'] == k[1] and v['sent'] == (2 if k[1] else 1) for k, v in N.items()), N)
    O = go(300., enforce=dict(lookup_before_resend='off')); check('F2. with enforce.lookup_before_resend off the second sale goes out, as before', O['sold'] == .02, O)


def f_place():
    """the one place that sends: a live sale of the lot that no pointer names (a restart, a record cleared) is seen there"""
    LB, sim, x, b = lone('core', btc=0., manual=.05); m = sim.mid(); P = dict(harvest=dict(SC.HV_PLAN)); SC.ladder(b, sim, budget=3000., lots=[(.01, m * .99, m * 1.004)]); x.btc += .01; b.save()
    for _ in range(5): SC.step(b, sim, plan=P)
    a = [o['cid'] for o in x.orders_ if o['side'] == 'SELL' and o['status'] == 'NEW']; b.st['harvest']['real']['lots'][0]['sell_cid'] = None
    for _ in range(5): SC.step(b, sim, plan=P)
    c = [o['cid'] for o in x.orders_ if o['side'] == 'SELL' and o['status'] == 'NEW']
    check('F3. the pointer of the lot is lost while its sale is live (what two of the older long run\'s seeds had after a start): the place that sends finds the live order and points to it; no second one goes out', len(a) == 1 and c == a and b.st['harvest']['real']['lots'][0]['sell_cid'] == a[0], (a, c, b.st['harvest']['real']['lots'][0].get('sell_cid')))


def f_others():
    """the same for the harvest's own buy, the swing's target and the sale of the range buy"""
    def go(what, hid=300., core=0.):
        LB, sim, x, b = lone('core', btc=core, manual=.05, usd=3000., cfg=dict(chase_max_hours=6.)); m = sim.mid(); P = dict(harvest=dict(SC.HV_PLAN)) if what == 'hv_buy' else {}; n0 = len(x.orders_); x.next_send = ['noanswer']; pre = dict(hv_buy='blha', swing='blsw', bid='blbi')[what]; side = 'BUY' if what == 'hv_buy' else 'SELL'
        if what == 'hv_buy': SC.ladder(b, sim, budget=1000., lots=[])
        else:
            x.btc += .01
            if what == 'swing': b.cfg['sleeves']['swing'] = True; b.st['swing'].update(state='holding', lot=.01, entry=m, sl=m * .9, tp=m * 1.03, until=sim.t + 7 * 86400)
            else: b.cfg['sleeves']['bid'] = True; b.st['bid'].update(state='holding', lot=.01, entry=m, exit_at=sim.t - 1)
        b.save(); k = 0
        while len(x.orders_) == n0 and k < 60: t0 = sim.t; SC.step(b, sim, plan=P); k += 1          # (BTC that the books lack right after a start holds the first sale back for a moment: live.safety.own_fill_book)
        for o in x.orders_[n0:]: x.hide[o['cid']] = t0 + hid
        for _ in range(int(hid // 10) + 90): SC.step(b, sim, plan=P)
        L = [o for o in x.orders_[n0:] if o['side'] == side and o['cid'].startswith(pre) and o['type'] == 'Limit']; live = [o for o in L if o['status'] == 'NEW']; used = sum(o['qty'] for o in live)
        return dict(live=len(live), sent=len(L), qty=round(used, 8), gap=gap(b, x), hidden=len(x.hide), found=len(ev(b, 'שנמצאה פתוחה בבורסה היא שוב')))
    R = {w: go(w) for w in ('hv_buy', 'swing', 'bid')}; N = {w: go(w, 1200., .02) for w in ('hv_buy', 'swing', 'bid')}
    check('F4. the same for the harvest\'s next buy, the swing\'s target and the range buy\'s sale: the order found open after five minutes is the sleeve\'s again, and only one of each rests', all(v['live'] == 1 and v['gap'] == 0. for v in R.values()) and R['swing']['qty'] == R['bid']['qty'] == .01, R)
    check('F6. ...and after twenty minutes, when a newer one had gone out: one of each rests in the end, and the newer one went out once', all(v['live'] == 1 and v['gap'] == 0. and v['sent'] <= 2 for v in N.values()) and N['swing']['qty'] == N['bid']['qty'] == .01, N)
    check('F6b. ...and in each of them the order was hidden and found (the cases above are what they say)', all(v['hidden'] == 1 for v in [*R.values(), *N.values()]) and all(v['found'] == 1 for v in N.values()), (R, N))


# ================================================================ B. an exit the exchange does not fill: one rule for every sleeve (issues 3, 11, 12, 13)
def fills(x, f):
    """the exchange's answer to the bot's immediate sales (and the harvest's "sell now"): f(k, a) = the part of order k that fills, or 'reject'"""
    rc = x._receive; k = [0]

    def receive(t, a):
        now_ = a['side'] == 'SELL' and a['cid'].startswith('bl') and (a['tif'] == 'IOC' or a['cid'].startswith('blha') and float(a['price'] or 0.) < x.sim.book(t)[0])
        if not now_: return rc(t, a)
        k[0] += 1; r = f(k[0], a); f0 = x._fill
        if r == 'reject':
            o = dict(cid=a['cid'], oid=len(x.orders_) + 1, side=a['side'], type=a['otype'], status='REJECTED', qty=a['qty'], true=0., filled=0., quote=0., price=a['price'], tif=a['tif'], exp=a['exp'], t=t, reject='Order rejected: try again later', stop=None, fills=[]); x.orders_.append(o); x.by_cid.setdefault(a['cid'], []).append(o); return o

        def part(o, q, px, record=True):
            q = min(q, -(-round(o['qty'] * r * 1e8, 4) // 1) / 1e8)
            if q > 0: f0(o, q, px, record)
        x._fill = part
        try: o = rc(t, a)
        finally: x._fill = f0
        if o['status'] in ('NEW', 'PARTIALLY_FILLED'): o['status'] = 'CANCELLED'
        return o
    x._receive = receive


EXITS = ('core', 'lab', 'swing', 'bid', 'harvest')


def leaving(sl, f, q=.02, safety=None, cfg=None, urgent=False, kill=False, **k):
    """an exit of sleeve sl begins now, on an exchange that fills f(k, order) of each immediate sale (they begin after 72 seconds: chase_max_hours .02)"""
    LB, sim, x, b = lone('core' if sl not in ('core', 'lab') else sl, btc=q if sl in ('core', 'lab') else 0., manual=k.pop('manual', 0.), safety=dict(dict(kill_switch=kill), **(safety or {})), cfg=dict(dict(max_orders_per_day=30, chase_max_hours=.02), **(cfg or {})), **k); m = sim.mid(); P = {}
    if sl not in ('core', 'lab'): x.btc += q
    fills(x, f); n0 = len(x.orders_)
    if sl in ('core', 'lab'): b._new_chase(sl, 'sell', q, urgent=urgent)
    elif sl == 'swing': b.cfg['sleeves']['swing'] = True; b.st['swing'].update(state='holding', lot=q, entry=m, sl=m * 1.01, tp=m * 1.05, until=sim.t + 7 * 86400)
    elif sl == 'bid': b.cfg['sleeves']['bid'] = True; b.st['bid'].update(state='holding', lot=q, entry=m, exit_at=sim.t - 1)
    else:
        P = dict(harvest=dict(SC.HV_PLAN)); SC.ladder(b, sim, budget=3000., lots=[(q, m * .99, m * 1.2)]); [SC.step(b, sim, plan=P) for _ in range(3)]; l = b.st['harvest']['real']['lots'][0]; b._cancel(b.st['orders'][l['sell_cid']]); l['sell_now'] = True; n0 = len(x.orders_)
    b.save(); b.told = []; left = lambda: dict(core=b.st['core']['btc'], lab=b.st['lab'].get('lot') or 0., swing=b.st['swing'].get('lot') or 0., bid=b.st['bid'].get('lot') or 0., harvest=b.hv_btc())[sl]
    return b, sim, x, left, (lambda dt=10.: SC.step(b, sim, dt=dt, plan=P)), n0


stall = lambda b: [t for t in b.told if 'ניסיונות מיידיים' in t[1] or 'דחתה 3 פעמים' in t[1] or 'שלא התמלאה הושלמה' in t[1]]


def b_nothing():
    """an exchange that fills nothing"""
    def hours(sl, f=0., n=2, **k):
        b, sim, x, left, step, n0 = leaving(sl, lambda k_, a: f, **k); t0 = sim.t; H = []
        for h in range(n): a = len(x.orders_); [step() for _ in range(360)]; H.append(sum(1 for o in x.orders_[a:] if o['side'] == 'SELL'))
        return dict(orders=H, told=[sum(1 for t in stall(b) if t0 + 3600 * h <= t[0] < t0 + 3600 * (h + 1)) for h in range(n)], left=round(left(), 8))
    R = {s: hours(s, 'reject' if s == 'harvest' else 0.) for s in EXITS}
    check('B1. an exchange that fills nothing (it refuses, for the harvest\'s "sell now"): the core, the lab, the swing\'s stop, the range buy\'s exit and the harvest send at most 75 orders in the first hour and at most 62 in the next, with at most three messages in an hour, and none gives up; '
          'until this fix the swing and the range buy sent 300 to 360 orders an hour with a message for every five, and the core stopped for an hour after five', all(5 < v['orders'][0] <= 75 and 5 < v['orders'][1] <= 62 and max(v['told']) <= 3 and v['told'][0] >= 1 and v['left'] == .02 for v in R.values()), R)
    O = hours('swing', n=1, safety=dict(exit_backoff=False)); c = hours('core', n=1, safety=dict(exit_backoff=False))
    check('B2. live.safety.exit_backoff off: as before (the swing starts five new tries at once, the core\'s chase ends after five)', O['orders'][0] > 250 and c['orders'][0] == 6, (O, c))          # (one that rested, five at once)

    def refused(sl, **k):
        b, sim, x, left, step, n0 = leaving(sl, lambda k_, a: 'reject', **k); a = len(b.told); [step() for _ in range(720)]
        return dict(told=len(b.told) - a, refusals=sum(1 for t in b.told[a:] if 'הפקודה נדחתה' in t[1]), logged=len(ev(b, 'הפקודה נדחתה')))
    J = {s: refused(s) for s in EXITS}; K = refused('swing', safety=dict(exit_backoff=False))
    check('B11. an exchange that refuses every sale for two hours: the owner gets the first three refusals, one message that the exit stalls and one more in the second hour (and at most two of the exit\'s own beginning); every later refusal is in the log only; with the switch off (and before this fix) each one is a message',
          all(v['told'] <= 7 and v['refusals'] == 3 and v['logged'] > 15 for v in J.values()) and K['refusals'] > 30, (J, K))

    def later(sl):
        T = {}; b, sim, x, left, step, n0 = leaving(sl, lambda k_, a: ('reject' if sl == 'harvest' else 0.) if a['stamp'] < T['t'] else 1.); T['t'] = t1 = sim.t + 1200.; end = None
        for _ in range(240):
            step()
            if end is None and left() < 1e-9: end = round(sim.t - t1)
        return dict(done=end, over=sum('הושלמה' in t[1] for t in stall(b)), stalls=sum('הושלמה' not in t[1] for t in stall(b)))
    L = {s: later(s) for s in EXITS}
    check('B3. nothing fills for 20 minutes and then the exchange works again: every one of them is sold within six minutes of that, with one message at the stall and one when it is done; until this fix the core waited out its hour', all(v['done'] is not None and 0 <= v['done'] <= 360 and v['over'] == 1 and v['stalls'] == 1 for v in L.values()), L)


def b_row():
    """tries and refusals are counted in a row; an order that fills at least half begins the count again"""
    def go(f, sl='core', steps=700, **k):
        b, sim, x, left, step, n0 = leaving(sl, f, **k); t0 = sim.t; end = None; w = 0
        for _ in range(steps):
            step(); w = max([w] + [int(c.get('bo_n') or 0) for c in b.st['chases'].values()])
            if end is None and left() * sim.mid() < 10.: end = round(sim.t - t0)
        return dict(end=end, left=round(left() * sim.mid(), 1), waits=w, told=len(stall(b)), orders=len(x.orders_) - n0)
    C = dict(max_order_usd=20.); D = {'one in 5 fills 40%': lambda k, a: .4 if k % 5 == 0 else 1., 'one in 5 fills nothing': lambda k, a: 0. if k % 5 == 0 else 1., 'one in 5 is refused': lambda k, a: 'reject' if k % 5 == 0 else 1.}
    R = {(s, n): go(f, s, cfg=C, q=.016) for s in ('core', 'lab') for n, f in D.items()}
    check('B4. an exit of 800$ in pieces of 20$, in which one order in five fills 40%, fills nothing or is refused, never two in a row: it is sold to the end without a pause and without a message; until this fix five such orders in the whole exit (three refusals) ended it with 40 to 70% unsold', all(v['end'] is not None and v['waits'] == 0 and v['told'] == 0 for v in R.values()), R)
    H = go(lambda k, a: .5, q=.008); B = go(lambda k, a: .49, q=.008, steps=40)
    check('B5. an order that fills exactly half of itself is a filled piece (six halves in a row: no pause); one that fills 49% is a try (the exit pauses after five)', H['end'] is not None and H['waits'] == 0 and H['end'] <= 160 and B['waits'] >= 1, (H, B))
    A = go(lambda k, a: 'reject' if k in (1, 2, 4, 5, 7, 8) else 1., cfg=C, q=.004); check('B6. two refusals in a row, three times over, with a filled piece between them, are not three in a row', A['end'] is not None and A['waits'] == 0, A)


def b_kill():
    """the automatic stop (kill_switch): the pieces of one exit are one order, and its message says until when buys are blocked"""
    P = lambda b: [h for h in b.st['halts'] if h['kind'] == 'kill']
    b, sim, x, left, step, n0 = leaving('core', lambda k, a: 1., q=.016, cfg=dict(max_order_usd=40.), kill=True); on = False
    for _ in range(120): step(); on = on or bool(P(b))
    n = len(x.orders_) - n0; b._new_chase('core', 'buy', .001, urgent=True); [step() for _ in range(3)]; bought = b.st['core']['btc']
    check('B7. an exit of 800$ in pieces of 40$ that all fill (20 orders in a few minutes): the automatic stop does not take it for activity without a plan, and the core can buy at once when V7 asks; until this fix its next buys were blocked for an hour and a half', n >= 18 and not on and bought >= .001 - 1e-9 and left() >= .001 - 1e-9, (n, on, bought))
    b, sim, x, left, step, n0 = leaving('core', lambda k, a: 0. if k <= 13 else 1., q=.016, kill=True); t1 = said = None; off = None; r = None
    for _ in range(1200):
        step()
        if P(b) and t1 is None: t1 = sim.t; said = next((t for _, t in b.told if 'מתג עצירה אוטומטי' in t), ''); r = P(b)[0]
        if t1 is not None and off is None and not P(b): off = sim.t
    import re
    h = re.search(r'עד (\d\d):(\d\d) UTC', said or ''); at = None if not h or off is None else abs((int(h[1]) * 60 + int(h[2])) - (int(off % 86400) // 60))
    check('B8. more than twelve tries that filled nothing still set it off, and the message gives the hour at which buys come back (until the last hour is clean, and 30 minutes more), not "for 30 minutes": they do come back then (to within three minutes)', t1 is not None and at is not None and min(at, 1440 - at) <= 3 and off - t1 > 3000, (t1, said, off and off - t1, at))
    O = leaving('core', lambda k, a: 1., q=.016, cfg=dict(max_order_usd=40.), kill=True, safety=dict(exit_pieces=False, exit_backoff=False, kill_switch=True, kill_orders_h=4)); on = False
    for _ in range(30): O[4](); on = on or bool(P(O[0]))
    check('B9. with live.safety.exit_pieces off every immediate order counts for it, as before', on, (len(O[2].orders_) - O[5], on))


def b_edge():
    """the rest of an exit is a little more than the exchange's minimum at the middle price, and less than it at the price its order will have"""
    def go(sl, e):
        q = .008; b, sim, x, left, step, n0 = leaving(sl, lambda k, a: 1. if k > 1 else 1. - (10. * e / 49992.5) / q, q=q); t0 = sim.t; end = None
        busy = lambda: any(c['sleeve'] == sl for c in b.st['chases'].values()) or (b.st[sl].get('state') not in (None, 'idle') if sl == 'bid' else False)
        for _ in range(400):
            step()
            if end is None and not busy(): end = round(sim.t - t0)
        return dict(end=end, small=sum('מתחת למינימום' in str(z.get('text')) for z in b.st['events']), orders=len(x.orders_) - n0, core=round(b.st['core']['btc'], 8), gap=gap(b, x))
    R = {(s, e): go(s, e) for s in ('core', 'lab', 'bid') for e in (1.0005, 1.0025, 1.004)}
    check('B10. the rest of an exit is worth 10.005, 10.025 or 10.04$ at the middle price and less than 10$ at the price of its order: the exit is over at once, with one line; until this fix it hung for hours with an order or a line every step (an exchange minimum it could never meet)', all(v['end'] is not None and v['end'] <= 130 and v['small'] <= 2 and v['gap'] == 0. for v in R.values()), R)


# ================================================================ L. "sell everything" (issues 4, 5, 6, 8)
class Press(SC.Sale):
    """the emergency sale with n resting take-profits of 0.0008 and `free` BTC of the owner's own. gap_s: the cancels land one by one, so many seconds apart; stale: the balance the
    exchange answers is so many seconds old; hold: the BTC of an order that was cancelled stays on hold so many seconds more (shown: the balance says so); dead: no balance at
    all is answered for so many seconds from the press on; after(self, t): called before every step"""
    def __init__(s, n=5, land=3., gap_s=0., stale=0., hold=0., free=0., safety=None, after=None, seed=9300001, shown=True, dead=0.):
        super().__init__(SC.make_schedule(seed), SC.INF, n=n, land=land, lag=0., ended=0, crash=99, safety=safety); s.gap_s, s.stale, s.after = gap_s, stale, after; s.x.btc += free - s.free; s.free = free; s.b.st['manual'].update(lot=free, keep=free); s.b.save()
        x, sim = s.x, s.sim; ob = x.balances; s.hist = []; H = s.H = []; s.t0 = None

        def raw():
            p, x.points = x.points, None
            try: r = ob(x.ACC)
            finally: x.points = p
            h = sum(q for t, q in H if t > sim.t) if shown else 0.; r['BTC']['balanceOnHold'] = f"{float(r['BTC']['balanceOnHold']) + h:.8f}"; return r

        def bal(acc):
            x._call('get_my_account_status_v3'); r = raw()
            if s.t0 is not None and sim.t - s.t0 < dead: raise RuntimeError('no balance')
            old = [z for t, z in s.hist if t <= sim.t - s.stale]; return old[-1] if s.stale and old else r
        s.note = lambda: s.hist.append((sim.t, raw())); x.balances = bal
        if hold:
            rc = x._receive

            def receive(t, a): return rc(t, dict(a, qty=1e6) if a['side'] == 'SELL' and a['qty'] > x.btc - x.holds()[1] - sum(q for t_, q in H if t_ > sim.t) + 1e-9 else a)          # (what is on hold cannot be sold)
            x._receive = receive
        s.hold = hold

    def press(s, steps=110):
        b, x, sim = s.b, s.x, s.sim
        for _ in range(30): s.step()
        for _ in range(3): s.note(); s.step()
        x.points = 200.; x.pt_t = sim.t; n0 = len(x.orders_); t0 = s.t0 = sim.t; c0 = x.cancel

        def cancel(cid, oid=None):
            if s.hold: H = c0(cid, oid); s.H.extend((sim.t + s.hold, s.LOT) for o in x.by_cid.get(cid, []) if o['side'] == 'SELL'); return H
            x._call('do_cancel_my_order')
            if not any(k[1] == cid for k in s.Q): s.Q.append((sim.t + s.land + s.gap_s * len(s.Q), cid))
            return {}
        x.cancel = cancel; s.note(); ok = b.liquidate('מכור הכול').get('ok'); end = at = None; most = 0
        for i in range(steps):
            if s.after: s.after(s, sim.t - t0)
            m0 = len(x.orders_); s.step(); x.settle(); s.note(); most = max(most, sum(o['cid'].startswith('blli') for o in x.orders_[m0:]))
            if end is None and 'liq_pending' not in b.st: end = round(sim.t - t0); at = round(x.btc, 8)
        L = [o for o in x.orders_[n0:] if o['cid'].startswith('blli') and o['side'] == 'SELL']; T = [str(e.get('text')) for e in b.st['events'] if 'מכירת חירום ה' in str(e.get('text'))]
        return dict(ok=ok, end=end, at_end=at, btc=round(x.btc, 8), sold=total(L), n=len(L), refused=sum(o['status'] == 'REJECTED' for o in L), most=most, said=T[-1] if T else None, books=round(b._books_btc(), 8))


def l_tries():
    R = {(st, n, g): Press(n=n, gap_s=g, stale=st).press() for st in (12., 22.) for n, g in ((3, 20.), (8, 20.), (10, 40.), (20, 20.))}
    check('L1. the exchange\'s balance is 12 or 22 s old and the cancels of 3 to 20 orders land 20 or 40 s apart: sales that were refused for lack of BTC (the balance was old) are none of the five tries, and tries are counted in a row: everything is sold, with at most one order in a step; '
          'until this fix the sale ended after five of them with up to half of the BTC left', all(v['btc'] < 1e-6 and 'הושלמה' in str(v['said']) and v['most'] <= 1 for v in R.values()), {k: v for k, v in R.items() if v['btc'] > 1e-6 or v['most'] > 1 or 'הושלמה' not in str(v['said'])})
    import random

    def rnd(sd, T=200., st=12.):
        r = random.Random(sd); z = Press(n=r.randint(5, 20), stale=st, seed=9310000 + sd); q0 = z.Q; cls = type(z)

        class Q(list):
            def append(self, v): list.append(self, (z.sim.t + r.uniform(0., T), v[1]))
        z.Q = Q(); return z.press()['btc']
    left = [rnd(sd) for sd in range(8)]; check('L2. the same with 5 to 20 orders whose cancels land in any order within 200 s (8 draws): no BTC is left; until this fix three of the eight kept up to 0.0048', max(left) < 1e-6, left)
    # a rule for a sale that nothing fills: five tries in a row while nothing of the bot holds BTC
    z = Press(n=3, land=0., free=.01); fills(z.x, lambda k, a: 0.); v = z.press()
    check('L3. a market that fills nothing ends it after five tries in a row, and the message names what is left (passes on both)', v['n'] >= 5 and v['end'] is not None and v['end'] <= 120 and 'חמישה ניסיונות' in str(v['said']) and '0.01240000 BTC פנויים' in str(v['said']), v)

    z = Press(n=3, land=0., free=.05); fills(z.x, lambda k, a: .6 if k % 3 == 2 else 0.); v = z.press()
    check('L14. a thin market in which two tries of three fill nothing and the third a part: the tries are counted in a row, so the sale goes on until all is sold; until this fix it stopped after five in all', v['btc'] * 60000. < 10. and 'הושלמה' in str(v['said']), v)


def l_read():
    """what the exchange's own answers do to the count"""
    v = Press(n=5, land=0., hold=300., shown=False, free=.002).press(); check('L11. the exchange refuses the sale for lack of BTC for five minutes (it still locks the BTC of the cancelled orders) while its balance shows it as free: a refusal is none of the five tries, the next try waits for another balance or 30 s, and all is sold in the end',
          v['btc'] < 1e-6 and 'הושלמה' in str(v['said']) and 5 <= v['refused'] <= 12, v)
    w = Press(n=3, land=0., dead=60., free=.002); r = w.press(); check('L12. the balance is not answered at the press nor for a minute after it: the answer to the owner says that the bot goes on by itself, and everything is sold when the balance is read; until this fix nothing was sold until he pressed again', r['btc'] < 1e-6 and r['sold'] == .0044 and 'הושלמה' in str(r['said']), r)


def l_mine():
    """what comes into the account after the press"""
    def go(at, what, never=0):
        D = {}

        def after(s, t):
            if t < at or D: return
            D['x'] = 1
            if what == 'deposit': s.x.btc += .01
            elif what == 'buy': own(s.x, s.sim, 'BUY', .01)
            elif what == 'withdraw': s.x.btc = max(s.x.btc - .001, 0.)
        z = Press(n=5, land=12., free=.002, after=after)
        if never:                                                         # orders that ended and that the archive never lists: the sale goes on for its 15 minutes
            for _ in range(20): z.step()
            ids = [z.b._place('lab', 'buy', .0005, 40000. - i, 'Limit', 'GTC')['cid'] for i in range(never)]; z.step()
            for c in ids: z.x.by_cid[c][0]['status'] = 'CANCELLED'
            z.step()
            for c in ids: z.x.hide[c] = z.sim.t + 7200.
        return z.press()
    R = {(w, a, e): go(a, w, e) for w in ('deposit', 'buy') for a, e in ((5., 0), (300., 0), (300., 3))}; W = go(5., 'withdraw')
    check('L4. the press means what is in the account at the press: 0.01 BTC that the owner buys on the site or deposits 5 s or 5 minutes later stays, whatever the sale still waits for, everything else is sold, and the last message names the 0.01 when it came while the sale ran; until this fix it was sold with the rest',
          all(abs(v['btc'] - .01) < 1e-6 and abs(v['sold'] - .006) < 1e-6 and abs(v['books'] - .01 * (k != ('deposit', 300., 0))) < 1e-6 for k, v in R.items()) and all('0.01000000 BTC נכנסו לחשבון' in str(v['said']) for k, v in R.items() if k[1] == 5. or k[2]), R)
    check('L5. BTC taken out after the press: what is there is sold, and the sale ends (passes on both)', W['btc'] < 1e-6 and 'הושלמה' in str(W['said']), W)

    def late_buy():
        """a buy of the bot, sent before the press and without an answer, that filled: its BTC is part of the sale when the exchange says so"""
        z = Press(n=3, land=60., free=.002); b, x, sim = z.b, z.x, z.sim
        for _ in range(20): z.step()
        x.next_send = ['noanswer']; n0 = len(x.orders_); b._place('lab', 'buy', .004, sim.mid() * 1.01, 'Limit', 'IOC'); bc = x.orders_[n0]; x.btc -= .004; bc['true'] = 0.; bc['status'] = 'NEW'; bc['price'] = 100.; bc['filled'] = bc['quote'] = 0.; bc['fills'] = []; x.usd += .004 * sim.mid() * 1.0; x.hide[bc['cid']] = sim.t + 420.          # (it fills only after the press)
        def after(s, t):
            if t > 30 and bc['status'] == 'NEW': bc.update(status='FILLED', true=.004, filled=.004, quote=.004 * sim.mid(), price=sim.mid()); x.btc += .004; bc['fills'].append((sim.t, .004, sim.mid()))
        z.after = after; return z.press()
    V = late_buy(); check('L6. a buy the bot had sent before the press, whose answer never came, fills half a minute after it: its BTC is sold too', V['btc'] < 1e-6 and abs(V['sold'] - .0084) < 1e-6, V)


def l_both():
    """the cancels land, one take-profit fills in the same second, and the archive shows all of it only 45 s later"""
    def go(owner):
        D = {}

        def after(s, t):
            if t >= 0. and not D:
                D['o'] = next(o for o in s.x.orders_ if o['status'] == 'NEW' and o['side'] == 'SELL'); s.x._fill(D['o'], D['o']['qty'], D['o']['price'], False); s.x.late.append((s.sim.t + 45., D['o'], D['o']['qty'])); s.x.hide[D['o']['cid']] = s.sim.t + 45.; s.x.btc += owner
                for o in s.x.orders_:
                    if o['status'] == 'NEW' and o['cid'].startswith('bl'): o['status'] = 'CANCELLED'; s.x.hide[o['cid']] = s.sim.t + 45.
        z = Press(n=5, land=60., free=.002, after=after); v = z.press(); return dict(v, first=round((min([o['t'] for o in z.x.orders_ if o['cid'].startswith('blli') and o['true'] > 0 and o['t'] > z.t0] or [1e18]) - z.t0)))
    A, B = go(0.), go(.01)
    check('L13. all the resting orders ended at once (one of them filled), and the archive says so only 45 s later: without other BTC in the account the rest is sold in the next step; when the owner deposits 0.01 in the same seconds the sale waits for the archive, and his 0.01 stays whole',
          A['btc'] < 1e-6 and A['first'] <= 20 and B['btc'] == .01 and B['first'] >= 40 and A['sold'] == B['sold'] == .0052, (A, B))


def l_hold():
    """BTC that the exchange holds and that no order explains"""
    R = {h: Press(n=5, land=0., hold=h, free=.002).press() for h in (10., 45., 90.)}
    check('L7. the exchange says a cancel is done and keeps the BTC on hold 10, 45 or 90 s more: the sale is not called complete before it is sold; until this fix it ended with 0.004 BTC left and "complete: no free BTC"', all(v['btc'] < 1e-6 and 'הושלמה' in str(v['said']) for v in R.values()), R)
    N = Press(n=5, land=0., hold=5000., free=.002).press(); check('L8. a hold that is never released: the sale ends after its 15 minutes and names the BTC that is still held', 880 <= (N['end'] or 0) <= 930 and '0.00400000 BTC מוחזקים בבורסה' in str(N['said']), N)
    T = Press(n=1, land=0., free=.00309); fills(T.x, lambda k, a: .0038 / a['qty'] if k == 1 else 1.); w = T.press()          # (the sale fills 0.0038 of its 0.00389)
    U = Press(n=1, land=0., free=.00009).press(); check('L9. a rest smaller than the exchange\'s minimum is named with its amount in the closing sentence; "no free BTC" is said only when nothing is left', U['btc'] < 1e-6 and 'אין ביטקוין פנוי' in str(U['said']) and .00005 < w['btc'] < .0001 and f"נשארו {w['btc']:.8f} BTC" in str(w['said']), (w, U))


def l_resume():
    """the owner resumes the trading while the sale still waits for an order's end: what the sleeves buy then is theirs"""
    import consent as CN
    CN.CFG['min_wait_s'] = 0.

    def go(who, land):
        LB, sim, x, b = lone('lab', btc=.02, usd=3000.); c = b._place('lab', 'sell', .01, 60000., 'Limit', 'GTC')['cid']; SC.step(b, sim); held = x.by_cid[c][0]; x.cancel = lambda cid, oid=None: x._call('do_cancel_my_order') or {}; t0 = sim.t; b.liquidate('מכור הכול')
        for _ in range(4): SC.step(b, sim)
        b.resume(kind='manual', confirm=CN.CLICK); b.st['mode'] = 'live'; b.st['halts'] = []; n0 = len(x.orders_); b._place(who, 'buy', .005, sim.mid() * 1.01, 'Limit', 'IOC')
        for i in range(100):
            if land == 'fills' and sim.t - t0 >= 100. and c not in x.hide: x._fill(held, held['qty'], held['price'], False); x.hide[c] = sim.t + 90.; x.late.append((sim.t + 90., held, held['qty']))
            elif land not in (None, 'fills') and sim.t - t0 >= land and held['status'] == 'NEW': held['status'] = 'CANCELLED'
            SC.step(b, sim)
        r = dict(core=b.st['core']['btc'], lab=b.st['lab'].get('lot') or 0.); return dict(theirs=round(r[who], 8), sold=total([o for o in x.orders_[n0:] if o['cid'].startswith('blli')]), btc=round(x.btc, 8), gap=gap(b, x), over='liq_pending' not in b.st)
    R = {(w, l): go(w, l) for w in ('lab', 'core') for l in (None, 200.)}; H = {w: go(w, 'fills') for w in ('lab', 'core')}
    check('L15. ...and when the old order fills and the archive shows it only 90 s later: the BTC in the account is the sleeve\'s 0.005 alone, and the sale takes none of it', all(v['theirs'] == .005 and v['sold'] == 0. and v['btc'] == .005 and v['over'] and v['gap'] == 0. for v in H.values()), H)
    check('L10. "sell everything" with one cancel that never lands, or lands after 200 s; the owner resumes the trading after 40 s and the core or the lab buys 0.005: that 0.005 stays the sleeve\'s, and the sale sells only the 0.01 of the old order when it is released; until this fix it sold the new lot',
          all(v['theirs'] == .005 and v['over'] and v['sold'] == (.01 if k[1] else 0.) and v['btc'] == (.005 if k[1] else .015) for k, v in R.items()), R)


# ================================================================ O. a fill from before the start that the balance does not show yet (issue 7)
def o_wait():
    def go(shown=None, ends=None):
        """a take-profit of the harvest filled, and the bot was off for two days; the harvest's next buy of the same size filled too, but its answer shows it open until `shown` minutes after the
        start: together they explain the balance, the sale alone looks as if it were not there. ends: the sale is not in the balance at all, and the buy, which could hide it, really rests
        and ends so many minutes after the start"""
        LB, sim, x, b = lone('core', btc=0., manual=.05); m = sim.mid(); P = dict(harvest=dict(SC.HV_PLAN)); SC.ladder(b, sim, budget=1000., lots=[(.001, m * .99, m * 1.02)]); x.btc += .001; b.save()
        for _ in range(4): SC.step(b, sim, plan=P)
        s, y = (next(o for o in x.orders_ if o['side'] == k) for k in ('SELL', 'BUY')); sim.advance(2 * 86400.); x._fill(s, s['qty'], s['price']); t1 = sim.t
        if ends: x.btc += .001; x.usd -= .001 * s['price']
        else:
            x._fill(y, y['qty'], y['price'], False); c0 = x.cancel; x.cancel = lambda cid, oid=None: {} if cid == y['cid'] else c0(cid, oid)          # (an order that filled cannot be cancelled)
        b2 = SC.bot(LB, sim, x, home=b.home, cfg=dict(sleeves=dict(core=False, bid=False, swing=False, lab=False)), safety=dict(kill_switch=False)); b2.told = []; b2.notify = lambda t, _s=sim: b2.told.append((_s.t, str(t))); up = at = None; tries = 0
        for i in range(int((ends or shown) * 6) + 90):
            t = (sim.t - t1) / 60.
            if shown and t >= shown and y['filled'] < y['true']: y.update(filled=y['true'], quote=y['true'] * y['price'], status='FILLED')
            if ends and t >= ends and y['status'] == 'NEW': y['status'] = 'CANCELLED'; P = {}; b2.st['harvest'].update(mode='off')
            SC.step(b2, sim, plan=P); r = b2.st['orders'][s['cid']]; tries = max(tries, int((r.get('ev_q') or {}).get('n') or 0))
            if up is None and r.get('old_fill'): up = round((sim.t - t1) / 60., 1)
            if at is None and r.get('filled'): at = round((sim.t - t1) / 60., 1)
        return dict(up=up, at=at, tries=tries, lots=[l['q'] for l in b2.st['harvest']['real']['lots']], gap=gap(b2, x), said=[t for _, t in b2.told if s['cid'] in t or 'לא נרשם בספרים' in t][:4])
    R = {k: go(k) for k in (.5, 3., 12., 28., 45.)}
    check('O1. a take-profit of the harvest that filled before the bot was off for two days, and its next buy, which filled too but is shown open for 30 seconds to 45 minutes after the start: the fill waits and both are booked when the buy is, at the latest after thirty minutes (45 minutes: the order that is shown open, unchanged, prolongs nothing); the wait takes none of the twelve tries of a booking that '
          'failed; until this fix the fill was thrown away after twelve steps (two minutes) with "another copy of the bot handled it", and the lot was sold again', all(v['up'] is None and v['lots'] == [] and v['gap'] == 0. and v['tries'] == 0 for v in R.values()) and all(k <= R[k]['at'] <= k + 5.5 for k in (.5, 3., 12., 28.)) and 30. <= R[45.]['at'] <= 36., R)
    check('O2. the owner is told once when it begins to wait (only the booking waits, exits go on), and once more when it is booked after thirty minutes by the exchange\'s own answer: that the balance did not confirm it, with both numbers', len(R[12.]['said']) == 1 and 'רק הרישום ממתין: יציאות ממשיכות' in R[12.]['said'][0]
          and len(R[45.]['said']) == 2 and 'היתרה לא אישרה אותו' in R[45.]['said'][1] and '0.05000000' in R[45.]['said'][1] and 'בדוק באתר' in R[45.]['said'][1], (R[12.]['said'], R[45.]['said']))
    N = go(ends=50.); check('O3. a fill that the balance never shows, while the next buy of the harvest really rests, unchanged, for 50 minutes: it waits thirty minutes and is booked then (the exchange\'s archive is its own word about the order), with one message; until the second fix round it waited as long as any order of the bot was open',
                            N['up'] is None and 30. <= N['at'] <= 36. and N['lots'] == [] and N['gap'] == .001 and len(N['said']) == 2 and 'היתרה לא אישרה אותו' in N['said'][1], N)


def o_lost():
    """the order that hides the old fill is one the bot never had an answer for, and the exchange's archive lists it only 25 minutes after the start"""
    LB, sim, x, b = lone('core', btc=0., manual=.05); m = sim.mid(); P = dict(harvest=dict(SC.HV_PLAN)); SC.ladder(b, sim, budget=1000., lots=[(.001, m * .99, m * 1.02)]); x.btc += .001; b._need_bal = True; b.save(); x.next_send = ['ok', 'noanswer']; SC.step(b, sim, plan=P)
    s, y = (next(o for o in x.orders_ if o['side'] == k) for k in ('SELL', 'BUY')); b.save(); sim.advance(2 * 86400.); x._fill(s, s['qty'], s['price']); x._fill(y, y['qty'], y['price']); t1 = sim.t; x.hide[y['cid']] = t1 + 1500.
    b2 = SC.bot(LB, sim, x, home=b.home, cfg=dict(sleeves=dict(core=False, bid=False, swing=False, lab=False)), safety=dict(kill_switch=False)); up = None
    lost = None
    for i in range(240):
        SC.step(b2, sim, plan={}); r = b2.st['orders'][s['cid']]
        if lost is None and b2.st['orders'][y['cid']].get('lost'): lost = round((sim.t - t1) / 60., 1)
        if up is None and r.get('old_fill'): up = round((sim.t - t1) / 60., 1)
    check('O5. the buy that hides the old fill is one without an answer, which the archive lists 25 minutes after the start: the fill waits its thirty minutes at least, also after the bot has called the buy lost (15 minutes), and both are booked', up is None and gap(b2, x) == 0. and lost is not None and lost < 24. and len(ev(b2, 'שהמתין 25 דקות')) == 1, (up, lost, gap(b2, x)))


def o_no():
    """a fill the balance never shows (another copy undid it): booked after the wait by the exchange's own word, and the message says what the balance shows"""
    LB, sim, x, b = lone('lab', btc=.02, manual=.05); a = b._place('lab', 'sell', .01, 60000., 'Limit', 'GTC')['cid']
    for _ in range(3): SC.step(b, sim)
    b.save(); o = x.by_cid[a][0]; sim.advance(2 * 86400.); x._fill(o, .01, 60000.); x.btc += .01; b2 = SC.bot(LB, sim, x, home=b.home, cfg=dict(sleeves=dict(core=False, bid=False, swing=False, lab=False)), safety=dict(kill_switch=False)); t0 = sim.t
    for _ in range(260): SC.step(b2, sim)
    m = ev(b2, 'היתרה לא אישרה אותו'); r = b2.st['orders'][a]; check('O4. a fill the balance does not show, and nothing else of the bot could explain it: after thirty minutes it is booked (the exchange shows the order as filled), and the one message says that the balance did not confirm it, what the balance shows, what the books hold, and to check on the site or to set the books from the balance',
          not r.get('old_fill') and r['filled'] == .01 and round(b2.st['lab']['lot'], 8) == .01 and len(m) == 1 and 'עותק' not in m[0] and '0.07000000' in m[0] and '0.06000000' in m[0] and 'באתר' in m[0] and 'יישר ספרים ליתרה' in m[0] and 'fill_wait' not in b2.st, (m, r.get('old_fill'), b2.st['lab']['lot']))


# ================================================================ R. the room for a harvest request (issue 10)
def r_room():
    def go(refuse=False, **sf):
        """a halt cancels the core's resting buy (99.7$ of the account's 100$); in the next step the order is read as cancelled. Every 5 seconds: is a request for 30$ of the harvest accepted?"""
        LB, sim, x = SC.world(3, flat=True, btc=0., usd=100., p0=74000.); b = SC.bot(LB, sim, x, cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False), chase_max_hours=1., chase_minutes=15, reprice_minutes=15), safety=dict(dict(kill_switch=False), **sf)); b.st['core']['btc'] = 0.; h = b._hv(); h['budget'] = 30.
        P = lambda: dict(twin=SC.twin(1., '2027-01-15', sim), harvest=dict(SC.HV_PLAN)); rest = lambda: sum(o['qty'] * float(o['price']) for o in x.orders_ if o['status'] == 'NEW')
        for i in range(16):
            SC.step(b, sim, plan=P())
            if rest() > 90 and float(b.last_bal['USD']['hold']) > 90: break
        held = rest(); b.halt('manual', 'x'); out = []; ob = x.balances
        if refuse:
            def dead(acc): raise RuntimeError('no balance')
            x.balances = dead
        for i in range(8): SC.step(b, sim, dt=5., plan=P()); out.append(b.hv_real_check(30.) or 'ok')
        return dict(held=round(held), out=out)
    G = go(); O = go(hv_room_cancelling=False); D = go(refuse=True)
    check('R1. a halt has just cancelled the core\'s resting buy (99.7$ of an account of 100$): a request for 30$ of the harvest in real money is accepted from the next step on; until this fix it was refused for 30 seconds with "0.05$ free, 0.00$ of the core"', G['held'] >= 99 and set(G['out']) == {'ok'}, G)
    check('R2. while the balance cannot be read the refusal says that it is being read again, not a wrong number of dollars', any('היתרה נקראת שוב' in t for t in D['out']) and not any('0.00$' in t for t in D['out']), D)
    check('R3. with live.safety.hv_room_cancelling off it is refused for those seconds, as before', sum('0.00$' in t for t in O['out']) >= 3 and O['out'][-1] == 'ok', O)


# ================================================================ W. the exit watchdog's own count, and the account's value in the supervisor's facts (issue 14)
_w = os.path.join(here, 'test_v011_third.py'); W3 = {}


def third():
    if not W3:
        t = '\n'.join(l for l in open(_w, encoding='utf-8').read().split('\n') if not l.startswith('sect(')); W3.update({'__file__': _w, '__name__': 'third_helpers'}); exec(compile(t[:t.rindex('\nif HX.FAILS')], _w, 'exec'), W3)
    return W3


def w_count():
    D3 = third()

    def run(dies, usd=1000., again=None, less=None):
        """the core leaves in pieces of 100$; the exchange fills none after the first `dies` of them; again: after so many pieces a new day of V7 says 0% again; less: after so many the owner lowers the largest order to 20$"""
        D = D3['Dog'](usd=usd, px=70000., core_target=1., cfg=dict(chase_max_hours=.05, max_order_usd=0)); E, b = D.E, D.b; D.go(6, fill=True); b.cfg['max_order_usd'] = 100.; v = b.venue; p0 = v.place; k = [0]

        def place(cid, side, otype, qty, price=None, tif=None, expire_ms=None, extra=None):
            if tif != 'IOC' or side != 'sell': return p0(cid, side, otype, qty, price, tif, expire_ms, extra=extra)
            k[0] += 1; f1 = v._fill
            if k[0] > dies: v._fill = lambda *a, **kw: None
            try: return p0(cid, side, otype, qty, price, tif, expire_ms, extra=extra)
            finally: v._fill = f1
        v.place = place; D.dec(0., '2027-02-01'); at = None; did = False; said = lambda: sum(1 for z in D3['blocks'](b) if z.get('code') == 'mon_exit_attempts')
        for _ in range(6 * 60):
            if again and k[0] >= again and not did: did = True; D.dec(0., '2027-02-02')
            if less and k[0] >= less: b.cfg['max_order_usd'] = 20.
            D.go(1)
            if at is None and said(): at = k[0]
            if b.st['core']['btc'] * E.P[0] < 10.: break
        return dict(at=at, n=k[0], said=said(), left=round(b.st['core']['btc'] * E.P[0]))
    R = {u: run(4, u) for u in (1000., 2000.)}; N = run(99); A = run(99, 2600., again=16); S = run(99, 2000., less=16)
    check('W1. an exit of the core in 10 or 20 pieces, of which 4 fill and the rest do not: the watchdog writes "more attempts than the cadence explains" (mon_exit_attempts) once, at the 13th order beyond the pieces of the exit (order 23 and 33): the pieces that filled are counted once, and the rest from what is left; until this fix the core stood still after nine orders, so the count was never reached', R[1000.]['at'] == 23 and R[2000.]['at'] == 33 and all(v['said'] == 1 for v in R.values()), R)
    check('W2. an exit whose pieces all fill writes nothing, also when a new daily target of V7 begins its chase again after 16 of 26 pieces (the pieces known before stay in the count) (passes on both)', N['said'] == A['said'] == 0 and N['left'] < 10 and A['left'] < 10 and A['n'] == 26, (N, A))
    check('W3. the owner lowers his largest order from 100$ to 20$ after 16 of 20 pieces, so the exit needs 36 orders: they all fill, and nothing is written (the pieces that filled count beside those the rest needs now) (passes on both)', S['said'] == 0 and S['left'] < 10 and S['n'] >= 34, S)


# ================================================================ second fix round: an exit is never held by a booking (O6 on)
NONE_ = dict(core=False, bid=False, swing=False, lab=False)


def stopped(sleeve='core', dep=0., hv=None, urgent=True, part=.5, hours=6., safety=None, restarts=(), minutes=45., q=.02, sell_all=None, hook=None, ask=1.):
    """an exit of `sleeve` rested when the bot went off for two days; `part` of it filled meanwhile and the exchange ended it; the owner moved `dep` BTC in or out; the harvest has a next
    buy ('buy'), or a take-profit too ('tp'), that really rests on. The rest of the sleeve is asked for again after the start (urgent: it crosses at once). When is all of it sold, by the
    exchange's own orders, and what do the books hold at the end? restarts: the program starts again at these seconds; sell_all: "sell everything" is pressed then; ask: under 1, the plan has a new target after the start (as in _core): the old exit is replaced by one for this part of what the books hold"""
    cf = dict(chase_max_hours=hours, chase_minutes=5, sleeves=NONE_); LB, sim, x, b = lone(sleeve, btc=q, manual=.05, usd=3000., cfg=cf, safety=safety); m = sim.mid(); P = dict(harvest=dict(SC.HV_PLAN)) if hv else {}
    if hv: SC.ladder(b, sim, budget=1000., lots=[(.004, m * .99, m * 1.05)] if hv == 'tp' else []); x.btc += .004 if hv == 'tp' else 0.; b.save()
    for _ in range(6): SC.step(b, sim, plan=P)
    b._new_chase(sleeve, 'sell', q, urgent=False)
    for _ in range(3): SC.step(b, sim, plan=P)
    pre = {'core': 'blco', 'lab': 'blla'}[sleeve]; s = next(o for o in x.orders_ if o['cid'].startswith(pre) and o['status'] == 'NEW'); b.save(); sim.advance(2 * 86400.)
    if part: x._fill(s, round(q * part, 8), s['price'])
    if s['status'] in ('NEW', 'PARTIALLY_FILLED'): s['status'] = 'CANCELLED'
    x.btc += dep; told = []; t0 = sim.t; done = at = None; k = 0; todo = list(restarts); sure = True; pressed = False

    def start():
        b = SC.bot(LB, sim, x, home=home, cfg=cf, safety=dict(dict(kill_switch=False), **(safety or {}))); b.notify = lambda t: told.append((round(sim.t - t0), str(t))); return b
    home = b.home; b2 = start(); sold = lambda: total([o for o in x.orders_ if o['cid'].startswith(pre)])
    if hook: hook(b2, x, sim, s)
    if ask < 1.: c = b2._chase_of(sleeve); b2._chase_end(c, 'יעד חדש'); del b2.st['chases'][c['id']]; b2._new_chase(sleeve, 'sell', round((b2.st['core']['btc'] if sleeve == 'core' else b2.st['lab']['lot']) * ask, 8), urgent=urgent)
    while sim.t - t0 < minutes * 60.:
        if todo and sim.t - t0 >= todo[0]: todo.pop(0); b2.save(); b2 = start(); hook(b2, x, sim, s) if hook else None
        if sell_all is not None and sim.t - t0 >= sell_all and not pressed: pressed = b2.liquidate('מכור הכול').get('ok')
        if k == 3 and not b2._chase_of(sleeve): b2._new_chase(sleeve, 'sell', b2.st['core']['btc'] if sleeve == 'core' else b2.st['lab']['lot'], urgent=urgent)
        SC.step(b2, sim, dt=10. if k < 60 else 30., plan=P); k += 1; sure = sure and x.btc >= .05 + (.004 if hv == 'tp' else 0.) + min(dep, 0.) - 1e-8 or pressed
        if done is None and sold() >= q + min(dep, 0.) - 1e-7: done = round(sim.t - t0)          # (what the balance lacks right after a start waits five minutes with its part of the exit: live.safety.own_fill_book)
        if at is None and b2.st['orders'][s['cid']].get('filled'): at = round((sim.t - t0) / 60., 1)
    r = dict(done=done, at=at, sold=sold(), gap=round(gap(b2, x) - dep, 8), left=round((b2.st['core']['btc'] if sleeve == 'core' else b2.st['lab']['lot']), 8), manual=b2.st['manual']['lot'], hv=round(b2.hv_btc() + b2.hv_pending_btc(), 8), others=sure, wait=len(b2.st.get('fill_wait') or {}), told=[t for _, t in told if 'מלפני ההפעלה' in t]); r.update(b=b2, x=x, s=s, flows=[f['usd'] for f in b2.st.get('flows') or [] if f['t'] > t0], halts=[h.get('kind') for h in b2.st.get('halts') or []])
    return r


short = lambda R: {k: {z: v[z] for z in v if z not in ('b', 'x', 's', 'told', 'flows', 'halts')} for k, v in R.items()}
whole = lambda v, q=.02: v['sold'] == q and v['gap'] == 0. and v['left'] == 0. and v['manual'] == .05 and v['others'] and not v['wait']


def o_exit():
    D = (.0005, .0008, -.002); R = {(s, d, h): stopped(s, d, h) for i, s in enumerate(('core', 'lab')) for j, d in enumerate(D) for h in (('buy', 'tp') if (i + j) % 2 else ('tp', 'buy'))[:1 + (j % 3 == 0)]}
    check('O6. an exit of the core or the lab rested when the bot went off for two days, half of it filled, the owner moved a little BTC in or out (0.0005 to 0.002), and an order of the harvest really rests: the rest is sold within seconds of the start, as without them; nothing of the owner\'s, of the harvest\'s or twice is '
          'sold, and the books are the exchange\'s; until this fix the exit was never done', all(whole(v) and v['done'] is not None and v['done'] <= (20 if k[1] > 0 else 60) and v['hv'] == (.004 if k[2] == 'tp' else 0.) for k, v in R.items()), short(R))
    check('O7. ...and the old fill is booked after thirty minutes, not later, although the harvest\'s order rests on: one that the exchange shows open and unchanged hides nothing. The owner hears it twice: that only the booking waits, and that it is booked by the exchange\'s own answer, with what the balance shows; the deposit check counts what the owner moved and nothing else. (After a withdrawal a sale looks as if it were there, and is booked at once)',
          all((v['at'] is not None and 30. <= v['at'] <= 36. and len(v['told']) == 2 and 'רק הרישום ממתין: יציאות ממשיכות' in v['told'][0] and 'היתרה לא אישרה אותו' in v['told'][1]) if k[1] > 0 else v['at'] is not None and v['at'] <= .5 and not v['told'] for k, v in R.items())
          and all(len(v['flows']) <= 1 and all(abs(u - k[1] * 50000.) < 1. for u in v['flows']) and not v['halts'] and not ev(v['b'], 'הדולרים בבורסה שונים') for k, v in R.items()), {k: (v['at'], [t[:160] for t in v['told']]) for k, v in R.items()})
    Q = {(s, d, h): stopped(s, d, h, urgent=False, hours=.2) for s, d, h in (('core', 0., None), ('core', .0005, 'buy'), ('core', -.002, 'tp'), ('lab', 0., None), ('lab', .0008, 'tp'), ('lab', -.0005, 'buy'))}
    Q.update({(s, d, h, 1.): stopped(s, d, h, urgent=False, hours=1., minutes=66.) for s, d, h in (('core', 0., None), ('core', .0005, 'buy'))})
    check('O8. the same with an exit that rests first and crosses after its time (12 minutes, before the booking, or an hour, after it): done when it would be without the harvest\'s order and without the move', all(whole(v) and v['done'] is not None and abs(v['done'] - (Q[(k[0], 0., None) + k[3:]]['done'] or 0)) <= 60 for k, v in Q.items()), short(Q))
    K = {(u, w): stopped('core', .0005, 'buy', urgent=u, hours=1., minutes=80., ask=.75, restarts=w) for u, w in ((True, ()), (False, ()), (True, (600., 2400.)))}
    check('O25. the core goes down to a quarter of what it held, not to nothing, while the fill of the old half waits: only the quarter that is still missing is sold, and when the fill is booked the exit that ran meanwhile counts it: nothing more is sold, and the last quarter stays with the core', all(v['sold'] == .015 and v['left'] == .005 and v['gap'] == 0. and v['manual'] == .05 and v['at'] is not None and 30. <= v['at'] <= 36. and not v['wait'] and not v['b']._chase_of('core') for v in K.values()), short(K))


def o_part():
    A = {(p, s): stopped(s, .0005, 'buy', part=p) for p, s in ((.1, 'core'), (.9, 'lab'), (1., 'core'))}
    check('O9. a tenth, nine tenths or all of the old exit had filled: only what is left is sold (nothing in the last case)', all(whole(v) and v['done'] is not None and v['done'] <= 60 for v in A.values()), short(A))
    B = {w: stopped(s, d, 'tp', restarts=w) for s, d, w in (('core', .0005, (25., 900., 1900.)), ('lab', .0008, (15., 40., 60., 1750.)), ('core', .0008, (1795., 1810.)))}
    check('O10. the program starts again in the middle of the wait, before and after the exit: the fill still waits, its thirty minutes go on, nothing is sold twice and it is booked once', all(whole(v) and v['done'] is not None and v['done'] <= 90 and v['at'] is not None and 30. <= v['at'] <= 37. and sum(1 for j in SC.journal_rows(v['b']) if j[1] == 'fill' and round(float(j[4]), 8) == .01) == 2 for v in B.values()), short(B))
    L = {(s, d): stopped(s, d, 'tp', sell_all=300., urgent=False, hours=6.) for s, d in (('core', .0005), ('lab', -.002))}
    check('O11. "sell everything" while a fill waits: it is booked first and all of the account is sold; the wait is over', all(v['x'].btc < 1e-8 and v['gap'] + (.0005 if k[1] > 0 else -.002) == 0. and not v['wait'] and v['at'] is not None and v['at'] <= 6. for k, v in L.items()), {k: (v['x'].btc, v['gap'], v['at'], v['wait']) for k, v in L.items()})


def o_buy():
    """a buy of the core that filled in part while the bot was off, and the owner took a little BTC out: it looks as if it were not there. Today V7 says 0%"""
    def go(wd, tp=True, minutes=60., sell_all=None):
        cf = dict(sleeves=dict(NONE_, core=True), chase_max_hours=.1, chase_minutes=5); LB, sim, x, b = lone('core', btc=.02, manual=.05, usd=1500., cfg=cf); m = sim.mid(); P = lambda w, d: dict(harvest=dict(SC.HV_PLAN), twin=SC.twin(w, d, sim)); SC.ladder(b, sim, budget=500., lots=[(.004, m * .99, m * 1.05)] if tp else []); x.btc += .004 if tp else 0.; b.save()
        for _ in range(8): SC.step(b, sim, plan=P(1., 'd2'))
        s = next(o for o in reversed(x.orders_) if o['side'] == 'BUY' and o['status'] == 'NEW' and o['cid'].startswith('blco')); c0 = b.st['core']['btc']; b.save(); sim.advance(2 * 86400.); x._fill(s, round(s['qty'] * .5, 8), s['price']); s['status'] = 'EXPIRED'
        x.btc -= wd; b2 = SC.bot(LB, sim, x, home=b.home, cfg=cf, safety=dict(kill_switch=False)); t0 = sim.t; done = None; k = 0; was = None; sold = lambda: total([o for o in x.orders_ if o['side'] == 'SELL' and o['cid'].startswith('blco')])
        while sim.t - t0 < minutes * 60.:
            if sell_all is not None and was is None and sim.t - t0 >= sell_all: was = (len(b2.st.get('fill_wait') or {}), b2.liquidate('מכור הכול').get('ok'), len(b2.st.get('fill_wait') or {}))
            SC.step(b2, sim, dt=10. if k < 60 else 30., plan=P(0., 'd4')); k += 1
            if done is None and sold() >= c0 - 1e-7: done = round(sim.t - t0)
        return dict(done=done, core=round(b2.st['core']['btc'], 8), all=round(sold() - c0 - s['true'], 8), gap=round(gap(b2, x) + wd, 8), manual=b2.st['manual']['lot'], wait=len(b2.st.get('fill_wait') or {}), was=was, btc=round(x.btc, 8), books=round(b2._books_btc(), 8), said=[t for t in ev(b2, 'נרשם עכשיו')])
    R = {w: go(*w) for w in ((0., True), (.0005, True), (.002, True), (.0005, False))}
    check('O12. what the core holds in the books leaves in the time it needs without the withdrawal; the BTC of the buy leaves after its booking; nothing else is sold and the books are the exchange\'s; until this fix the core sold nothing', all(v['done'] is not None and v['done'] <= R[0., True]['done'] + 60 and v['core'] == 0. and v['all'] == 0. and v['gap'] == 0. and v['manual'] == .05 and not v['wait'] for v in R.values()), R)
    W = go(.0005, True, 45., 300.)
    check('O12b. "sell everything" while that buy waits for its booking: it is booked before the sale, so all of it is sold and nothing is added to the books afterwards', W['was'] == (1, True, 0) and W['btc'] < 1e-8 and W['books'] < 1e-8 and not W['wait'], W)


def o_v7():
    """V7 said 0% when the bot went off and says it today: the core's own exit rests for 45 minutes, and the old fill is booked in the middle"""
    def go(dep):
        cf = dict(sleeves=dict(NONE_, core=True), chase_max_hours=.75, chase_minutes=5); LB, sim, x, b = lone('core', btc=.02, manual=.05, usd=2000., cfg=cf); P = lambda w, d: dict(harvest=dict(SC.HV_PLAN), twin=SC.twin(w, d, sim)); SC.ladder(b, sim, budget=1000., lots=[]); b.save()
        for d, w in (('d1', 1.), ('d2', 0.)):
            for _ in range(6): SC.step(b, sim, plan=P(w, d))
        s = next(o for o in reversed(x.orders_) if o['side'] == 'SELL' and o['status'] == 'NEW'); b.save(); sim.advance(2 * 86400.); x._fill(s, round(s['qty'] * .5, 8), s['price']); s['status'] = 'EXPIRED'; x.btc += dep
        b2 = SC.bot(LB, sim, x, home=b.home, cfg=cf, safety=dict(kill_switch=False)); t0 = sim.t; done = None; k = 0; q = s['qty']
        while sim.t - t0 < 5400.:
            SC.step(b2, sim, dt=10. if k < 60 else 30., plan=P(0., 'd4')); k += 1
            if done is None and total([o for o in x.orders_ if o['side'] == 'SELL' and o['cid'].startswith('blco')]) >= q - 1e-7: done = round(sim.t - t0)
        return dict(done=done, core=round(b2.st['core']['btc'], 8), gap=round(gap(b2, x) - dep, 8), told=[e[:120] for e in ev(b2, 'אין ניסיון')])
    R = {d: go(d) for d in (0., .0005, .0008)}
    check('O20. the core\'s own exit of V7 (it rests for 45 minutes first), half of whose old order filled: sold when it would be without the deposit; the booking in the middle does not start its time again', all(v['done'] is not None and abs(v['done'] - R[0.]['done']) <= 60 and v['core'] == 0. and v['gap'] == 0. for v in R.values()), R)


def o_own():
    """who waits for a fill that waits, and who does not"""
    LB, sim, x, b = lone('core', btc=.02, manual=.05, usd=9000.); b.st['lab']['lot'] = .01; x.btc += .01; b.save(); b._new_chase('core', 'sell', .02, urgent=False)
    for _ in range(3): SC.step(b, sim)
    s = next(o for o in x.orders_ if o['cid'].startswith('blco')); b.st['chases'].clear(); b.save(); sim.advance(2 * 86400.); x._fill(s, .01, s['price']); s['status'] = 'CANCELLED'; x.btc += .0005; b2 = SC.bot(LB, sim, x, home=b.home, cfg=dict(sleeves=NONE_), safety=dict(kill_switch=False)); t0 = sim.t; SC.step(b2, sim); m = sim.mid(); f = dict(next(iter((b2.st.get('fill_wait') or {}).values()), {}))
    SC.step(b2, sim); r1 = b2._place('core', 'buy', .001, m * .98, 'Limit', 'GTC'); r2 = b2._place('lab', 'buy', .001, m * .98, 'Limit', 'GTC'); r3 = b2._place('lab', 'sell', .01, m * 1.02, 'Limit', 'GTC'); r4 = b2._place('core', 'sell', .02, m * 1.02, 'Limit', 'GTC')
    check('O13. the fill is kept in a record of its own (order, sleeve, side, quantity, price, since). A buy of the same sleeve waits; a buy and a sale of another sleeve go out whole; a sale of the same sleeve goes out at what the sleeve still holds, whatever was asked for', f.get('sleeve') == 'core' and f.get('side') == 'sell' and f.get('qty') == .01 and f.get('price') and f.get('since') is not None and f.get('cid') == s['cid']
          and r1 is None and r2 is not None and r3 is not None and r3['qty'] == .01 and r4 is not None and r4['qty'] == .01, (f, r1, r2 and r2['qty'], r3 and r3['qty'], r4 and r4['qty']))
    for r in (r2, r3, r4): b2._cancel(r) if r else None
    for _ in range(70): SC.step(b2, sim, dt=30.)
    r5 = b2._place('core', 'buy', .001, m * .98, 'Limit', 'GTC'); check('O14. ...and once it is booked a buy of that sleeve goes out again', r5 is not None and not b2.st.get('fill_wait') and b2.st['core']['btc'] == .01, (r5, b2.st.get('fill_wait'), b2.st['core']['btc']))


def o_end():
    """the end of the wait in every case: another order without an answer, no answer about the order itself, an order that the exchange no longer knows"""
    def mute(cid_of, until):
        def hook(b, x, sim, s):
            if not hasattr(x, 't00'): x.t00 = sim.t; x.f0 = x.orders
            c = cid_of(x, s)

            def orders(*a, **k):
                r = x.f0(*a, **k)
                if sim.t - x.t00 < until and k.get('client_id') == c: raise x.CX.CexError('timeout', retry=True)
                return [z for z in r if sim.t - x.t00 >= until or z.get('clientOrderId') != c] if r else r
            x.orders = orders
        return hook
    buy = lambda x, s: next(o['cid'] for o in reversed(x.orders_) if o['side'] == 'BUY' and o['cid'].startswith('blha'))
    A = {u: stopped('core', .0005, 'buy', hook=mute(buy, u), minutes=135., hours=.1) for u in (3000., 1e9)}
    check('O15. an order that can hide the fill (no answer about it) holds the booking longer than the thirty minutes, until it is answered (50 minutes) and at the latest two hours; the exit is done in the first minute all the same', all(v['sold'] == .02 and (v['done'] or 9e9) <= 60 and v['at'] is not None and v['left'] == 0. and v['manual'] == .05 for v in A.values()) and 50. <= A[3000.]['at'] <= 56. and 120. <= A[1e9]['at'] <= 126., short(A))

    def gone(b, x, sim, s):          # the exchange showed the order as half filled in the first minute; it undid it, and does not know it later
        if not hasattr(x, 'g0'):
            x.g0 = sim.t; f0 = x.orders; x.btc += .01; x.usd -= s['quote']; s['true'] = 0.; x.orders = lambda *a, **k: [z for z in (f0(*a, **k) or []) if sim.t - x.g0 < 60. or z.get('clientOrderId') != s['cid']]
    G = stopped('core', .0005, 'buy', hook=gone); r = G['b'].st['orders'][G['s']['cid']]; m = [t for t in G['told'] if 'לא מכירה את הפקודה' in t]
    check('O16. the exchange no longer knows the order when the thirty minutes are over: only then is the fill thrown away, the message says so, and what it had held back of the exit is sold now', bool(r.get('old_fill')) and not r.get('filled') and len(m) == 1 and 'באתר' in m[0] and whole(G) and 1800 <= (G['done'] or 0) <= 2200, (r.get('old_fill'), r.get('filled'), m, short(dict(g=G))))

    def deaf(b, x, sim, s):          # no balance at all is answered for three hours
        if not hasattr(x, 'd0'):
            x.d0 = sim.t; f0 = x.balances

            def bal(acc):
                if sim.t - x.d0 < 10800.: raise x.CX.CexError('no balance', retry=True)
                return f0(acc)
            x.balances = bal
    def unlisted(b, x, sim, s):          # half of it filled and the rest of it is still open, but the exchange's list of open orders does not show it in the first ten minutes
        if not hasattr(x, 'u0'): x.u0 = sim.t; s.update(status='NEW', exp=None); f0 = x.orders; x.orders = lambda *a, **k: [z for z in (f0(*a, **k) or []) if k.get('client_id') or k.get('archived') or sim.t - x.u0 >= 600. or z.get('clientOrderId') != s['cid']]
    U = stopped('core', .0005, 'buy', hook=unlisted); check('O21. the list of open orders does not show the old order and its own lookup says open: it is over for the sleeve and its cancel is asked for; the rest is sold once', whole(U) and U['done'] is not None and U['done'] <= 120 and U['s']['status'] in ('CANCELLED',) and U['s']['true'] == .01, (short(dict(u=U)), U['s']['status'], U['s']['true']))
    V = stopped('lab', 0., None, hook=deaf, minutes=135.); check('O17. no balance is answered for hours: the fill is booked after two hours at the latest, by what the exchange says of the order', V['at'] is not None and 120. <= V['at'] <= 126. and not V['wait'], short(dict(v=V)))


def o_mute():
    """the exchange answers everything but the question about the old exit itself: not in its open orders, and no lookup of it is answered (for 25 minutes, or for good)"""
    def mute(until):
        def hook(b, x, sim, s):
            if hasattr(x, 'm0'): return
            x.m0 = sim.t; f0 = x.orders

            def orders(*a, **k):
                r = f0(*a, **k)
                if sim.t - x.m0 < until and k.get('client_id') == s['cid']: raise x.CX.CexError('timeout', retry=True)
                return [z for z in r if sim.t - x.m0 >= until or z.get('clientOrderId') != s['cid']] if r else r
            x.orders = orders
        return hook
    R = {(s, h, p, w): stopped(s, 0., h, part=p, restarts=w, hook=mute(u)) for s, h, p, w, u in (('core', 'buy', .5, (), 1e9), ('lab', 'tp', .5, (), 1e9), ('core', None, .1, (), 1e9), ('core', 'tp', 0., (), 1e9), ('core', 'buy', .5, (60., 300., 900.), 1500.))}
    R['quiet'] = stopped('core', 0., 'buy', urgent=False, hours=.1, hook=mute(1e9))
    check('O23. no answer at all about the old exit, for 25 minutes or for good: after two minutes the exit goes out once more, at exactly what the balance shows as left (all of it when nothing had filled), and the owner\'s, the harvest\'s and the other sleeve\'s BTC stay; until this fix the lock that the missing order '
          'no longer had became part of the difference that "was there before", so the exit was taken for one that is locked, and it was never sent', all(v['sold'] == .02 and v['done'] is not None and v['done'] <= 180 and v['others'] and v['manual'] == .05 and v['hv'] == (.004 if 'tp' in k else 0.) for k, v in R.items()) and whole(R['core', 'buy', .5, (60., 300., 900.)]), short(R))
    L = stopped('lab', .0008, 'buy', hook=mute(600.)); m = [t for t in ev(L['b'], 'שתי המכירות בוצעו') if '0.00080000 BTC נמכרו מהביטקוין שלך' in t]
    check('O24. the limit of that, as it is written in KNOWN_LIMITS.txt: BTC the owner moved in while the bot was off looks in that balance like the exit\'s own, so the second sale can take it too, never more than the first one\'s size; when the exchange answers, a message names the amount, and it is off his lot in the books; until this fix the old fill was thrown away then, the books were wrong and no message named it',
          L['sold'] == .0208 and L['done'] <= 180 and L['manual'] == .0492 and L['left'] == 0. and L['gap'] == 0. and len(m) == 1, (short(dict(l=L)), m))


def o_off():
    a, b = stopped('core', .0005, 'buy', minutes=5., safety=dict(old_fill_set=False)), stopped('lab', .0008, 'tp', minutes=5., safety=dict(old_fill_set=False))
    check('O18. with live.safety.old_fill_set off nothing waits: a fill that the balance does not show is left out of the books at once, as before stage 2 (passes on both)', all(v['b'].st['orders'][v['s']['cid']].get('old_fill') and not v['b'].st.get('fill_wait') and not any('ממתין' in t for t in v['told']) for v in (a, b)), (short(dict(a=a, b=b)), a['told'], b['told']))
    c = stopped('core', .0005, 'buy', minutes=5., safety=dict(event_order=False)); t = [z for z in c['told'] if 'לא נרשם בספרים' in z]
    check('O22. with live.safety.event_order off nothing can wait either: left out at once, and the message says what the balance shows and what the books hold, not that another copy handled it (passes on both)', bool(c['b'].st['orders'][c['s']['cid']].get('old_fill')) and not c['b'].st.get('fill_wait') and len(t) == 1 and 'עותק' not in t[0] and '0.06050000' in t[0] and 'באתר' in t[0], c['told'])


OUT3 = (9000078, 9000322, 9000407, 9000440, 9001055)


def o_arm():
    """the schedules of the long run's arm "out3" (three sleeves, bookings that fail, restarts after an hour to two days) that the first checker's own seeds had failed (issue 7)"""
    _, cls, _, kw = next(a for a in LG.ARMS if a[0] == 'out3'); R = [getattr(SC, cls)(SC.make_schedule(s), SC.DEDUP[list(SC.DEDUP)[s % 4]], enforce=LG.OFF, fast=True, **kw).run() for s in OUT3]
    check('O19. five schedules of the arm "out3" in which an old fill had been thrown away: done, one order for each intent, the books are the exchange\'s (passes on both)', not [r['seed'] for r in R if LG.isbad(r)], [{k: r.get(k) for k in ('seed', 'gap', 'done', 'dup', 'sell_excess')} for r in R])


# ================================================================ second fix round: a sale of the owner's on the site that the bot already follows (A17 on)
def rest(sleeve, d, lag, hq=.05, q=.05, arrive=0., blind=False, tail=150):
    """the owner's limit sale rests on the site and the bot follows it. A sale of the bot gets no answer (it never arrived, or it did and the archive is silent about it for `arrive` seconds); his fills d seconds before (-) or after that, and the
    archive shows it `lag` seconds later. blind: the first half of the rule (is the dollars' answer clear?) is taken out, so that the second half (the way back) has to do it alone"""
    LB, sim, x, b = lone('lab' if sleeve == 'harvest' else sleeve, btc=0. if sleeve == 'harvest' else q, manual=.2); P = None
    if sleeve == 'harvest': m = sim.mid(); P = dict(harvest=dict(SC.HV_PLAN)); SC.ladder(b, sim, budget=9000., lots=[(q, m * .99, m * 1.2)]); x.btc += q; b.save()
    w = own(x, sim, 'SELL', hq, px=sim.mid() * 1.01)
    for _ in range(40): SC.step(b, sim, dt=30., plan=P)
    if blind: b._ext_unsure = lambda *a: False
    T = sim.t + 600.; n0 = len(x.orders_); sent_ = filled = False
    for i in range(60 + tail):
        if not filled and sim.t >= T + d: x._fill(w, w['qty'], w['price']); x.hide[w['cid']] = sim.t + lag; filled = True
        if not sent_ and sim.t >= T:
            x.next_send = ['noanswer' if arrive else 'lost']; k = len(x.orders_); sent_ = True
            if sleeve == 'harvest': l = b.st['harvest']['real']['lots'][0]; b._cancel(b.st['orders'][l['sell_cid']]); l['sell_now'] = True
            else: b._new_chase(sleeve, 'sell', q, urgent=True)
            SC.step(b, sim, plan=P)
            if arrive:
                for o in x.orders_[k:]: x.hide[o['cid']] = sim.t + arrive
        SC.step(b, sim, plan=P)
    for _ in range(50): SC.step(b, sim, dt=60., plan=P)
    F = [o for o in b.st['orders'].values() if o['cid'].startswith('bl') and (o.get('from_bal') or o.get('bal_back'))]
    return dict(sold=total(bot_sales(x, n0)), gap=gap(b, x), manual=round(b.st['manual']['lot'], 8), left=round(b.st['core']['btc'] + b.st['lab']['lot'] + b.hv_btc(), 8), booked=len(F), back=sum(1 for o in F if o.get('bal_back')), own=w['true'])


def a_rest():
    C = [(s, d, lag, hq) for s, d, lag, hq in [('lab', d, lag, .05) for d in (-500., -300., -100., -20., 30., 200.) for lag in (1200., 2400.)] + [('lab', -100., 600., .05), ('lab', 30., 900., .05), ('lab', -100., 1200., .02), ('core', -400., 2400., .05), ('core', -20., 1200., .05), ('core', 30., 1200., .02), ('harvest', -400., 1200., .05), ('harvest', -100., 1200., .02), ('harvest', 30., 1200., .05)]]
    ok = lambda v: abs(v['sold'] - .05) < 2e-8 and v['gap'] == 0. and v['left'] == 0. and abs(v['manual'] - .2 + v['own']) < 1e-8; R = {c: rest(*c) for c in C}
    check('A17. a limit sale of the owner\'s that the bot has followed for twenty minutes fills between 500 s before and 200 s after a sale of the core, the lab or a harvest lot is lost, and the archive is silent about it for ten to forty minutes: all of the exit is sold and the books are the exchange\'s; '
          'until this fix the dollars of his sale were taken for the bot\'s own: nothing was sold and the owner\'s lot paid for it in the books', all(ok(v) and v['booked'] == 0 for v in R.values()), R)
    B = {c + ('blind',): rest(*c, blind=True) for c in (('lab', -400., 2400.), ('lab', -100., 1200.), ('lab', -20., 900.), ('lab', 30., 2400.), ('lab', 100., 1200.), ('core', -100., 1200., .02), ('harvest', -100., 1200.))}
    check('A18. the second half alone (the first is taken out of this run, so the sale is booked from the balance): when his fill becomes known the booking is taken back in the same step and the exit goes out. It is judged by when his sale filled, not by when it was made', all(ok(v) and v['booked'] == v['back'] == 1 for v in B.values()), B)


def a_asked():
    """the two worlds the balance cannot tell apart: the bot's lost sale filled and the owner's rests on; or the bot's never arrived and the owner's filled in that minute, while the exchange still showed it open. The
    sale is booked from the balance; then his order goes missing, the bot has given it up (it asks for a missing order for seven days), and the archive shows how it ended"""
    LB, sim, x, b = lone('lab', btc=.05, manual=.2); w = own(x, sim, 'SELL', .05, px=sim.mid() * 1.01); r0 = x._raw; x._raw = lambda o, snap=None: dict(r0(o, snap), lastUpdateTimestamp=str(int((o['fills'][-1][0] if o['fills'] else o['t']) * 1000)))          # (the exchange says when an order changed last)
    for _ in range(40): SC.step(b, sim, dt=30.)
    x.next_send = ['noanswer']; n0 = len(x.orders_); b._new_chase('lab', 'sell', .05, urgent=True); SC.step(b, sim); o = x.orders_[n0]; t_ = o['fills'][-1][0]; x.hide[o['cid']] = 1e18
    for _ in range(90): SC.step(b, sim)
    booked = [r['cid'] for r in b.st['orders'].values() if r.get('from_bal')]; r = b.st['orders'][w['cid']]; r.update(status='lost', final=True, lost=False, late_watch=False, lost_t=sim.t - 8 * 86400., placed=sim.t - 9 * 86400., created=t_ - 60.); b.save()
    x.orders_.remove(o); x.by_cid.pop(o['cid']); w.update(true=.05, filled=.05, quote=.05 * w['price'], status='FILLED', fills=[(t_ + 5., .05, w['price'])]); x.hide[w['cid']] = sim.t + 1800.; a0 = sim.t + 1800.
    for _ in range(100): SC.step(b, sim, dt=60.)
    went = [round(y['t'] - a0) for y in bot_sales(x, n0)]          # (the second sale: how long after the exchange can say how his order ended)
    check('A20. a sale booked from the balance: the end of every sale of the owner\'s that was open at the booking is asked for until it is known, also when the bot had given it up, and it stays in the books until then: it filled in that span, so the booking is taken back and the exit goes out within minutes of the answer, not after the half hour that an old fill can wait for its booking',
          len(booked) == 1 and len(went) == 1 and 0 <= went[0] <= 660 and total(bot_sales(x, n0)) == .05 and gap(b, x) == 0. and round(b.st['manual']['lot'], 8) == .15, (went, booked, total(bot_sales(x, n0)), gap(b, x), b.st['manual'], (b.st['orders'].get(w['cid']) or {}).get('status')))


def a_clear():
    N = {(s, d): rest(s, d, 0., arrive=7200.) for s, d in (('lab', 1e9), ('core', 1e9), ('harvest', 1e9), ('lab', 1500.), ('core', 1500.))}
    check('A19. the normal case with such a sale of his: the bot\'s sale did arrive, his rests on unchanged, or fills well after the booking: booked once from the balance, no second sale, and it stays booked (passes on both)', all(v['sold'] == .05 and v['booked'] == 1 and v['back'] == 0 and v['gap'] == 0. and v['left'] == 0. for v in N.values()), N)
    LB, sim, x, b = lone('lab', btc=.05, manual=.2); w = own(x, sim, 'SELL', .05, px=sim.mid() * 1.01)
    for _ in range(40): SC.step(b, sim, dt=30.)
    r = b.st['orders'][w['cid']]; S = []
    for k in ({}, dict(fw=1), dict(lost=True), dict(late_watch=True)):          # (as the step's read shows it now; then one of the ways in which its end is not known)
        q = dict(r, **{a: v for a, v in k.items() if a != 'fw'}); b.st.pop('fill_wait', None); b.st.update(fill_wait={w['cid']: dict(cid=w['cid'], filled=.05)}) if 'fw' in k else None; S.append(b._ext_unsure(q, 1e-8))
    b.st.pop('fill_wait', None); S.append(b._ext_unsure(dict(r, filled=.05), 1e-8)); b._open_now = (b._open_now[0], b._open_now[1], set()); b._lk = {}; S.append(b._ext_unsure(r, 1e-8))
    check('A21. a sale of his is clear while this step\'s read shows it open and unchanged, or when all of it is booked; it is not when its booking waits, when it is lost, watched for a late fill, or not among the open orders of this step', S == [False, True, True, True, False, True], S)


# ================================================================ second fix round: E. after the loss cap of an experiment (E1 on)
def e_cap():
    def go(env, restart, old=False, sf=None):
        """the experiment ends by its loss cap; two days later the core is where V7 wants it, and the plan has no target of V7 for five minutes, three times"""
        cf = dict(sleeves=dict(NONE_, core=True), chase_max_hours=.02); LB, sim, x = SC.world(6, flat=True, btc=0., usd=1000.); mk = lambda **k: SC.bot(LB, sim, x, cfg=cf, enforce=dict(envelope=env), safety=dict(dict(kill_switch=False), **(sf or {})), **k)
        b = mk(); b.st['core'].update(btc=0.); b.st['core_mode'] = 'experiment'; b.st['experiment'] = dict(id='i1', state='on', budget_usd=400., loss_cap_pct=20.); b.save()
        P = lambda d, e=None, t=.5: dict(twin=SC.twin(t, d, sim) if t is not None else {}, experiment=dict(id='i1', target=1., day=d) if e else None)
        for _ in range(30): SC.step(b, sim, dt=20., plan=P('2027-01-15', 1))
        sim.shift(-3500.)
        for _ in range(4): SC.step(b, sim, dt=20., plan=P('2027-01-15', 1, None))
        n1 = [round(b.st['core']['btc'], 6)]
        for _ in range(12): SC.step(b, sim, dt=20., plan=P('2027-01-15', None, None))
        n1.append(round(b.st['core']['btc'], 6))
        for _ in range(60): SC.step(b, sim, dt=60., plan=P('2027-01-15', 1))
        for _ in range(100): SC.step(b, sim, dt=1200., plan=P('2027-01-17'))
        a = round(b.st['core']['btc'], 6); n0 = len(x.orders_); low = a; mark = b.st['experiment'].get('cap_over')
        if old: b.st['experiment'].pop('cap_over', None)          # (books that the version before wrote)
        for k in range(3):
            if restart: b.save(); sim.advance(60.); b = mk(home=b.home)
            for _ in range(30): SC.step(b, sim, dt=10., plan=P('2027-01-17', None, None)); low = min(low, round(b.st['core']['btc'], 6))
            for _ in range(20): SC.step(b, sim, dt=10., plan=P('2027-01-17'))
        return dict(why=b.st['experiment'].get('stopped'), cap=n1, held=a, low=low, end=round(b.st['core']['btc'], 6), orders=len(x.orders_) - n0, mark=bool(mark))
    R = {(e, r): go(e, r) for e in ('on', 'shadow', 'off') for r in (False, True)}; R['on', 'old books'] = go('on', True, old=True)
    check('E1. two days after an experiment ended by its loss cap (envelope on), five minutes of plans without a target of V7, three times, also after a restart each, and with books an earlier version wrote: no order at all; until this fix all of the core was sold and bought back each time. With the envelope in shadow or off the core is at 0% as before',
          all(v['orders'] == 0 and v['held'] == v['low'] == v['end'] and v['why'] == 'תקרת ההפסד' and (v['held'] > .004 if k[0] == 'on' else v['held'] == 0.) for k, v in R.items()), R)
    check('E2. the cap itself is as before: with no target of V7 in any plan the experiment\'s dollars are sold at once, the next plan with one buys back, and that moment is written in the books (cap_over)', all(v['cap'][1] == 0. for v in R.values()) and R['on', False]['mark'] and R['on', True]['mark'], R)


# ================================================================ second fix round: what an emergency sale cannot tell apart is said (L16 on)
def l_late():
    def go(D, lag, at=60., fill=True, steps=130, **sf):
        F = {}

        def after(s, t):
            if D and t >= at and 'x' not in F: F['x'] = 1; s.x.btc += D
            if fill and t >= 5 and 'f' not in F: o = next(o for o in s.x.orders_ if o['status'] == 'NEW' and o['side'] == 'SELL' and o['cid'].startswith('bl')); F['f'] = o['qty']; s.x._fill(o, o['qty'], o['price'], False); s.x.late.append((s.sim.t + lag, o, o['qty']))
        z = Press(n=4, land=30., free=.002, after=after, seed=9500000, safety=sf or None); z.b.told = T = []; z.b.notify = lambda t: T.append(str(t)); v = z.press(steps=steps); return dict(lost=round(D - v['btc'], 8), end=v['end'], said=[t for t in T if 'נמכרו גם הם' in t], text=[e for e in ev(z.b, 'נמכרו גם הם')])
    A = {(D, lag): go(D, lag, at=30. if lag < 60 else 60.) for D, lag in ((.0004, 45.), (.0002, 300.), (.0008, 300.), (.0012, 300.), (.004, 300.))}
    check('L16. a take-profit that filled at the press, that the exchange shows as cancelled with nothing filled and only 45 or 300 s later as filled, and a deposit of the owner\'s after the press: when the fill shows, one pushed message names how much of the deposit was sold (up to the size of that fill: 0.0008); until now nothing said it',
          all(v['lost'] == min(D, .0008) and len(v['said']) == len(v['text']) == 1 and f"{v['lost']:.8f} BTC" in v['said'][0] for (D, _), v in A.items()), A)
    B = dict(no_fill=go(.0008, 0., fill=False), no_deposit=go(0., 300.), shown=go(.0008, 0.), never=go(.0008, 1e9)); check('L17. no such message when nothing was hidden, when nothing came in, when the fill showed at once, and while it has not shown (passes on both)', not any(v['text'] for v in B.values()) and B['no_fill']['lost'] == B['shown']['lost'] == 0., B)


# ================================================================ Z. the switches, the texts, and a healthy exchange
MINE = ('exit_backoff', 'exit_pieces', 'exit_cash_check', 'liq_parts', 'old_fill_set', 'hv_room_cancelling', 'exp_end_v7ns')


def z_same():
    a, b, x = SC.native('warn'); n = {}
    for k in MINE: n[k], _, _ = SC.native('warn', safety={k: False})
    d = {k: [z for z in a if a[z] != v[z]] for k, v in n.items()}
    check('Z1. an exchange that answers, four days of the core, the harvest and the range buy: every order, every cancel and the books are the same with each switch this batch touches on and off: V7\'s target reaches the exchange unchanged (passes on both)', not any(d.values()) and len(a.get('orders') or a) > 5, d)


def z_doc():
    d = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); D = d['_doc_V0.11']; import livebot as LB, policy as POL
    check('Z2. the new switch is on by default, in the example, explained, and on the rules page', d['live']['safety'].get('exit_backoff') is True and LB.V006_SAFE['exit_backoff'][0] is True and 'live.safety.exit_backoff' in D and any('exit_backoff' in str(k) for k in POL.registry('live')))
    check('Z3. the new number is a parameter, marked as not calibrated, and named in the example', POL.PARAMS['send.old_fill_wait_s'][1] == 1800. and '[?]' in POL.PARAMS['send.old_fill_wait_s'][5] and 'old_fill_wait_s, 1800' in D['param.*'])
    T = D['live.safety.exit_pieces'] + LB.V006_SAFE['exit_pieces'][1]; check('Z4. no text names the bound that could never be reached; what ends the immediate tries is said by the rule of exit_backoff', 'ועוד חמש' not in T and 'exit_backoff' in D['live.safety.exit_pieces'], T[:600])
    L = open(os.path.join(APP, '..', 'KNOWN_LIMITS.txt'), encoding='utf-8').read(); check('Z5. what the dollars cannot tell apart is stated: BTC taken out while dollars of the same worth come in', 'משיכה של ביטקוין יחד עם הפקדה של דולרים' in L and 'מכור בעצמך' in L)
    q = lambda k: (D['live.safety.' + k], LB.V006_SAFE[k][1]); K = ('מבוטלת בלי מילוי', 'שהפקדת', 'עד הגודל של המילוי הזה')
    check('Z6. the limit of the emergency sale is written as it is, in the limits, in the example and in the switch: an old order shown as cancelled with nothing filled, whose fill shows later, and a deposit made since', all(all(w in t for w in K) for t in q('liq_parts')) and all(w in L for w in K) and 'live.safety.liq_parts' in L, K)
    check('Z7. the count of the kill switch is named after the switch it depends on (exit_pieces, not exit_backoff), in the limits, in the example and in the switch', all('exit_pieces' in t and 'ולא ב-exit_backoff' in t for t in q('exit_pieces')) and 'live.safety.exit_pieces ולא ב-exit_backoff' in L and 'live.safety.exit_pieces' in d['_doc_V0.06']['live.safety.kill_switch'], q('exit_pieces'))
    check('Z8. that only the booking of an old fill waits, for how long and what ends it, is said in the limits, in the example, in the switch and at the parameter', all('יציאה אף פעם לא מחכה' in t or 'אף יציאה לא מחכה לו' in t for t in q('old_fill_set')) and all('הבורסה לא מכירה את הפקודה' in t for t in q('old_fill_set')) and 'live.safety.old_fill_set' in L and 'כשהבורסה לא עונה בכלל על יציאה כזאת' in L and 'פי ארבעה' in D['live.safety.old_fill_set'] and 'יציאות לא מחכות לו' in str(POL.PARAMS['send.old_fill_wait_s']), q('old_fill_set'))


ARM = (500673, 593013, 593028, 593445, 594160, 594250, 594261, 594322)
sect('A_hand', a_hand)
sect('A_later', a_later)
sect('A_over', a_over)
sect('A_day', a_day)
sect('A_other', a_other)
sect('A_limit', a_limit)
sect('A_harvest', a_harvest)
sect('A_arm', a_arm)
sect('F_lot', f_lot)
sect('F_place', f_place)
sect('F_others', f_others)
sect('B_nothing', b_nothing)
sect('B_row', b_row)
sect('B_kill', b_kill)
sect('B_edge', b_edge)
sect('L_tries', l_tries)
sect('L_read', l_read)
sect('L_mine', l_mine)
sect('L_both', l_both)
sect('L_hold', l_hold)
sect('L_resume', l_resume)
sect('O_wait', o_wait)
sect('O_lost', o_lost)
sect('O_no', o_no)
sect('O_exit', o_exit)
sect('O_part', o_part)
sect('O_buy', o_buy)
sect('O_v7', o_v7)
sect('O_own', o_own)
sect('O_end', o_end)
sect('O_mute', o_mute)
sect('O_off', o_off)
sect('O_arm', o_arm)
sect('A_rest', a_rest)
sect('A_asked', a_asked)
sect('A_clear', a_clear)
sect('E_cap', e_cap)
sect('L_late', l_late)
sect('R_room', r_room)
sect('W_count', w_count)
sect('Z_same', z_same)
sect('Z_doc', z_doc)
if __name__ == '__main__':
    SC.cleanup(); print('\n' + ('ALL PASS' if not FAILED else f'{len(FAILED)} FAILED: ' + '; '.join(FAILED)[:2000])); sys.exit(1 if FAILED else 0)
