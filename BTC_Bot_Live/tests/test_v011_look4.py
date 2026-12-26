"""V0.11, the fourth independent look at the money path (live.safety.own_fill_book, on): what the owner does by hand beside the harvest and the emergency sale (H4-2 to H4-9), and starts on older books beside other orders and other
transfers (RESTART4-4, 4-6, 4-7). H4-1, RESTART4-1 and 4-5 are in test_v011_look3.py. Small worlds with a simulated exchange; synthetic prices. python tests/test_v011_look4.py [section]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_v011_look3 import W, SC, BUTTON, END, check, main

TP = [(.004, .998, 1.004), (.004, .996, 1.006)]


def gap(w): w.x.settle(); return round(w.gap(), 8) + 0.


def h_cut():
    def run(gone, wait, hm='warn'):
        """the core is empty, two take-profits rest; the owner withdraws `gone` BTC, aligns, and the price comes to both"""
        w = W(core=0., own=.01, lots=TP, hm=hm, vol=.02).step(12); w.x.btc = round(w.x.btc - gone, 8); w.step(wait); k = 0
        while not w.b.rebase().get('ok') and k < 30: w.step(3); k += 1
        left = round(sum(l['q'] for l in w.lots()), 8); w.step(3); w.sim.shift(80); w.step(30); r = (gap(w), round(w.b.st['manual']['lot'], 8) <= .01, round(w.done('blha'), 8) <= left + 1e-8, w.bad() if hm == 'warn' else []); SC.cleanup(); return r
    R = {k: run(*k) for k in ((.0132, 1), (.0132, 6), (.0142, 1), (.0132, 1, 'stop'))}; check('H12. he withdraws more than the core and his own lot hold, and aligns: a take-profit that rests with the old size is cancelled and goes out again with the size its lot has now', all(v == (0., True, True, []) for v in R.values()), R)


def h_same():
    def run(f, lots, hm='warn', web=True, safety=None):
        """no lot of the owner; he sells on the site (web), or withdraws, about as much as all the harvest's lots together"""
        Q = .0032; w = W(core=.02, own=0., lots=[(Q / lots, 1 - .002 * (i + 1), 1.02 + .004 * i) for i in range(lots)], hm=hm, vol=.02, safety=safety).step(9); q = round(Q * f, 8)
        if web: w.web('SELL', q)
        else: w.x.settle(); w.x.btc = round(w.x.btc - q, 8)
        w.step(40); r = (gap(w), any(k == 'fix' for _, k, _ in w.told), 'balance' in w.bad()); SC.cleanup(); return r
    R = {(f, n, hm): run(f, n, hm) for f in (.97, 1., 1.03) for n, hm in ((1, 'warn'), (2, 'stop'))}; check('H13. he sells on the site as much as the harvest holds: the sale is booked once, the books are not "corrected" for a double count, and nothing stops', all(v == (0., False, False) for v in R.values()), R)
    R = {(f, n): run(f, n, 'warn', True, dict(exit_cash_check=False)) for f in (.97, 1., 1.03) for n in (1, 2)}; check('H13c. the same when the bot keeps no balance to compare with (exit_cash_check off): his sale is looked for on the exchange before anything is "corrected"', all(v == (0., False, False) for v in R.values()), R)
    R = {(f, hm): run(f, 1, hm, False) for f in (1., 1.03) for hm in ('warn', 'stop')}; check('H13b. as much as the harvest holds leaves the account: it is told as a difference of the balance (or stops the account), and not written off as a correction', all(v[0] < 0. and not v[1] and v[2] for v in R.values()), R)


def h_after():
    def run(at, pre):
        w = W(core=.02, own=.01, lots=[(.002, .998, 1.02), (.002, .996, 1.024)]).step(pre); w.b.liquidate(BUTTON); k = int(at // 10); w.step(k); w.sim.advance(at - 10 * k); w.web('BUY', .003); w.step(40); r = (gap(w), round(w.b.st['manual']['lot'], 8)); SC.cleanup(); return r
    R = {(a, p): run(a, p) for a in (4., 25., 55.) for p in range(2, 14, 2)}; check('H14. he buys on the site within a minute after "sell everything": the bitcoin is in his lot once, whenever the list of finished orders is read', all(v == (0., .003) for v in R.values()), R)


def h_mute():
    def run(tg, part, hm='warn'):
        """the first order of the emergency sale fills by `part`, and from then on the exchange is silent for longer than the sale's 15 minutes"""
        w = W(core=.02, own=0., lots=[(.002, .998, 1.05)], hm=hm, vol=.05, usd=1000.).step(8); x = w.x; c0 = x._call; t0 = w.sim.t; f0 = x._fill
        x._call = lambda name: (_ for _ in ()).throw(x.CX.CexError('timeout', action=name, retry=True)) if t0 < w.sim.t < t0 + 1000. else c0(name)
        if part < 1.: x._fill = lambda o, q, px, record=True: f0(o, round(q * part, 8), px, record)
        w.b.liquidate(BUTTON); x._fill = f0; w.sim.advance(5.); w.step(110); r1 = (gap(w), round(w.b.st['manual']['lot'], 8) == round(x.btc, 8)); w.b.resume('manual', 'המשך'); w.target(tg).step(120); r = r1 + (gap(w), abs(x.btc * w.sim.mid() / (x.usd + x.btc * w.sim.mid()) - tg) < .02, w.bad()); SC.cleanup(); return r
    R = {k: run(*k) for k in ((.5, 1.), (0., 1.), (.5, .5), (.5, 1., 'stop'))}; check('H15. the emergency sale sold, and the exchange is silent until its 15 minutes are over: his lot is what the first balance after that shows, not what was there before the sale, and V7 goes on from there', all(v == (0., True, 0., True, []) for v in R.values()), R)


def h_dead():
    def run(off, tg, wait=2, hm='warn', filled=None):
        """the program dies while the emergency sale sends its first order, starts again `off` s later, and the owner lifts the stop. filled: V7's order (BUY / SELL) rests at the press and fills while the program is off"""
        w = W(core=.02, own=.01, lots=[(.002, .998, 1.03)], hm=hm, usd=4000., vol=.02).step(8); x = w.x; n0 = x.new_order; one = [1]; o = None; f0 = x._fill
        if filled:
            x._fill = lambda o, q, px, record=True: None; w.target(tg); o = w.out()[0]; x._fill = f0; c0 = x.cancel; x.cancel = lambda *a, **k: (_ for _ in ()).throw(x.CX.CexError('timeout', action='do_cancel_my_order', retry=True))
        def new_order(acc, cid, *a, **k):
            if one[0] and cid.startswith('blli'): one[0] = 0; raise SC.Killed('before')
            return n0(acc, cid, *a, **k)
        x.new_order = new_order
        try: w.b.liquidate(BUTTON)
        except SC.Killed: pass
        if filled: x.cancel = c0; w.fill(o) if o['status'] == 'NEW' else None
        w.again(off); w.step(wait); w.b.resume('manual', 'המשך'); w.target(tg).step(30); w.sim.shift(-3 if tg else 3); w.step(120); v = x.btc * w.sim.mid() / (x.usd + x.btc * w.sim.mid()); r = (gap(w), 'balance' in w.bad(), round(v, 3)); SC.cleanup(); return r
    R = {k: run(*k) for k in ((30., .7), (30., .35), (90., .7), (30., .7, 8), (30., .7, 2, 'stop'))}; check('H16. the program dies in the press of "sell everything", goes on with the sale after a start, and he lifts the stop meanwhile: what was sold leaves the books, and V7 buys to its target', all(v[:2] == (0., False) and abs(v[2] - k[1]) < .02 for k, v in R.items()), R)
    R = {k: run(*k) for k in ((1300., .5, 4, 'warn', 'BUY'), (1300., 0., 4, 'warn', 'SELL'), (1300., .5, 4, 'stop', 'BUY'))}; check('H17. the program starts after the 15 minutes and nothing was sold; an order of V7 had filled meanwhile: it is booked in its sleeve, and not sent a second time', all(v[:2] == (0., False) and v[2] < k[1] + .2 for k, v in R.items()), R)


def r_doubt():
    def run(k, hide=0., side='SELL', hm='warn'):
        """the copy of the books has a take-profit that was cancelled since; an exit of the core filled just before the power cut; the first k reads of the finished orders get no answer (or show that fill `hide` s late)"""
        w = W(core=.02, own=.02, lots=[(.002, .995, 1.05), (.003, .99, 1.06)], hm=hm, usd=4000., upd=False).step(8); x = w.x; tp = [o for o in x.orders_ if o['cid'].startswith('blha') and o['status'] == 'NEW']; old = w.disk(); w.sim.advance(100.); x.settle(); w.target(END[side]); tp[-1]['status'] = 'CANCELLED'; o = w.out()[0]
        if o['status'] == 'NEW': w.fill(o)
        w.files(old, 'cut'); h = w.b.home; l0 = x.orders; n = []
        if hide: x.hide[o['cid']] = w.sim.t + 60. + hide
        w.sim.advance(60.)
        def orders(a, archived=False, client_id=None, **kw):
            if archived and not client_id and len(n) < k: n.append(1); raise x.CX.CexError('get_my_orders: timeout', action='get_my_orders', retry=True)
            return l0(a, archived=archived, client_id=client_id, **kw)
        x.orders = orders; w.b = w.boot(h); w.step(1); w.sim.shift(8 if side == 'SELL' else -8); w.step(200); r = (round(w.done('blco', side) - o['qty'], 8) + 0., gap(w), round(w.b.st['manual']['lot'], 8)); SC.cleanup(); return r
    R = {k: run(*k) for k in ((1,), (0, 20.), (1, 0., 'BUY'), (1, 0., 'SELL', 'stop'))}; check('R16. an old order of the harvest is in doubt right after the start: the exit of the core that had filled still waits for the exchange\'s list, and is not sent again', all(v == (0., 0., .02) for v in R.values()), R)


def r_mixed():
    ref = {}
    def run(sil, side, mv, hide=0.):
        """an order of the core filled and is not in the books; bitcoin came in or left while the computer was off; the list of the finished orders gets no answer for `sil` s, or shows that order `hide` s late"""
        w = W(core=.02, own=.05, usd=5000.).step(8); x = w.x; old = w.disk(); w.sim.advance(100.); x.settle(); w.target(END[side]); o = w.out()[0]
        if o['status'] == 'NEW': w.fill(o)
        w.files(old, 'cut'); h = w.b.home; l0 = x.orders; w.sim.advance(30.); x.btc = round(x.btc + mv, 8); w.sim.advance(30.); t0 = w.sim.t
        if hide: x.hide[o['cid']] = t0 + hide
        def orders(a, archived=False, client_id=None, **kw):
            if archived and not client_id and w.sim.t < t0 + sil: raise x.CX.CexError('get_my_orders: timeout', action='get_my_orders', retry=True)
            return l0(a, archived=archived, client_id=client_id, **kw)
        x.orders = orders; w.b = w.boot(h); g0 = list((w.b.st.get('gap0') or {}).get('ok') or [0., 0.]); w.step(50); ref[sil, side, hide] = [round(a - b, 8) + 0. for a, b in zip((w.b.st.get('gap0') or {}).get('ok') or [0., 0.], g0)]; w.step(200); r = round(gap(w) - mv, 8) + 0.; SC.cleanup(); return r
    R = {k: run(*k) for k in ((600., 'BUY', .005), (600., 'SELL', -.005), (430., 'BUY', .005))}; check('R17b. until the list was read once, that difference does not become the one the bot measures from', ref[600., 'BUY', 0.] == ref[600., 'SELL', 0.] == [0., 0.], ref); check('R17. the list of finished orders is not answered for ten minutes after the start, and bitcoin was moved while the computer was off: the fill is booked when it appears, and only the transfer is told', all(v == 0. for v in R.values()), R)
    R = {k: run(*k) for k in ((0., 'SELL', 0., 900.), (0., 'BUY', 0., 1500.))}; check('R18. the exchange lists the filled order only 15 or 25 minutes after the start: while the difference stands the look goes on, and the fill is booked', all(v == 0. for v in R.values()), R)


def r_ref():
    def stand(x, hm='warn'):
        """a difference that is there for long (x BTC, told as a warning), then an exit that filled and that the copy of the books does not have: how long until it is booked"""
        w = W(hm=hm).step(8); w.x.btc = round(w.x.btc + x, 8); w.step(60); old = w.disk(); w.sim.advance(5.); w.x.settle(); w.target(0.); o = w.out()[0]
        if o['status'] == 'NEW': w.fill(o)
        w.again(60., old, 'cut').step(60); r = (w.first('נרשמו בספרים'), round(gap(w) - x, 8) + 0.); SC.cleanup(); return r
    R = {x: stand(x) for x in (.003, -.003)}; check('R19. the balance had a difference before the power cut, and it is told as such: the fill that the books do not have is booked at once beside it, and does not wait five minutes for the balance to be exact', all(v[0] is not None and v[0] <= 60 and v[1] == 0. for v in R.values()), R)

    def rests(part, hm='warn'):
        """two exits of one sleeve that the books do not have: one filled whole, the other rests with a part filled"""
        w = W(core=.04, hm=hm).step(8); old = w.disk(); w.sim.advance(4000.); w.x.settle(); a = w.send('co', 'SELL', .01, round(w.sim.mid() * 1.02, 1)); w.sim.advance(3.); b = w.send('co', 'SELL', .012, round(w.sim.mid() * 1.03, 1)); w.fill(a); w.fill(b, part); w.again(60., old).step(8); r = (w.first('נרשמו בספרים'), w.heard('לא מראה עדיין')); w.step(200); r += (gap(w),); SC.cleanup(); return r
    R = {p: rests(p) for p in (.3, .7)}; check('R20. beside the fill to book another order of the bot still rests with a part filled: that part is counted in the comparison, and the fill is booked at once', all(v[0] is not None and v[0] <= 60 and v[1:] == (False, 0.) for v in R.values()), R)


def r_base():
    def run(p1, end, hm='warn'):
        """an exit that the books do not have rests with p1 filled; the owner aligns the books (that part is in the balance); then the rest fills (or it is cancelled at the exchange)"""
        w = W(core=.03, hm=hm).step(8); old = w.disk(); w.sim.advance(4000.); w.x.settle(); o = w.send('co', 'SELL', .02, round(w.sim.mid() * 1.02, 1)); w.fill(o, p1); w.again(60., old).step(3); r = {}; k = 0
        while not r.get('ok') and k < 40: r = w.b.rebase(); k += 1; r.get('ok') or w.step(3)
        g = gap(w); (w.fill(o) if end == 'fills' else w.x.cancel(o['cid'])) if o['status'] in ('NEW', 'PARTIALLY_FILLED') else None; w.step(120); z = (bool(r.get('ok')), g, gap(w), w.bad()); SC.cleanup(); return z
    R = {(p, e): run(p, e) for p in (.3, .6) for e in ('fills', 'ends')}; check('R21. he aligns the books while an order of the bot that they do not have rests with a part filled: that part is in the balance once, and only what fills after the alignment is booked', all(v == (True, 0., 0., []) for v in R.values()), R)


def r_old():
    w = W().step(8); w.target(0.); o = w.out()[0]; w.fill(o) if o['status'] == 'NEW' else None; w.step(30); c = o['cid']; ok = w.core() <= 1e-8 and gap(w) == 0.; w.b.st['orders'].pop(c, None); w.b.st['ext_seen'] = [x for x in w.b.st.get('ext_seen') or [] if x != c]; w.b.save(); w.step(400, 30.); w.again(60., w.disk()); n = len(w.told); w.step(60)
    check('R22. an order that ended hours before the copy of the books was written, and that the books dropped since: it is not taken for a fill they lack, and nothing is said about it', ok and gap(w) == 0. and w.core() <= 1e-8 and not [t for t in w.told[n:] if 'נרשמו' in t[2] or c in t[2]], (ok, gap(w), w.core(), w.told[n:][:5])); SC.cleanup()


def h_once():
    w = W(core=.02, own=.01).step(12); w.x.settle(); w.x.btc = round(w.x.btc + .004, 8); w.step(12); b0 = w.b.venue.balances; n = [0]
    def bal(*a, **k): n[0] += 1; return b0(*a, **k)
    w.b.venue.balances = bal; r = w.b.rebase(); w.b.venue.balances = b0
    check('H18. the alignment reads the balance once: the books are set from the very read that was checked against the orders', r.get('ok') and n[0] == 1 and gap(w) == 0., (r, n, gap(w))); SC.cleanup()


def h_parts():
    def run(side, lag, ago):
        """an exit (or a buy) of the core fills in two parts, a minute apart; he aligns the books `ago` s after the second, and the balance has only the first"""
        w = W(own=.01).step(6); s_ = 1 if side == 'BUY' else -1; w.target(END[side]); w.sim.shift(5 * s_); w.step(1); w.sim.shift(40 * s_); o = next(o for o in w.x.orders_ if o['status'] == 'NEW' and o['cid'].startswith('blco')); w.fill(o, .4); w.step(6); q = round(o['qty'] - o['true'], 8)
        w.fill(o); w.behind(lag, -s_ * q, o['price']); w.sim.advance(ago); r = w.b.rebase(); w.step(60); v = (q > .005, r.get('ok'), gap(w), w.bad()); SC.cleanup(); return v
    R = {(s, l): run(s, l, a) for s in ('SELL', 'BUY') for l, a in ((8., 3.), (15., 6.))}; check('H19. an order that filled in two parts, and the balance has only the first when he aligns: what is missing is no whole order, and the press still asks for half a minute more', all(v == (True, False, 0., []) for v in R.values()), R)


def c_hidden():
    def run(what):
        """long after the start. new: an exit is sent, half of it fills two seconds later, and the exchange lists the order only 58 s after it was sent; open: a resting exit fills, and for two minutes its record shows it open and empty"""
        w = W(hm='stop', vol=.02).step(45)
        if what == 'new':
            w.x.lag_s = 58.; w.target(0.); w.sim.shift(-5); w.step(1); w.sim.shift(-40); w.x.settle(); o = next(o for o in w.x.orders_ if o['status'] == 'NEW' and o['cid'].startswith('blco')); w.sim.advance(2.); w.fill(o, .5)
        else: w.target(0.); w.sim.shift(-5); w.step(1); w.sim.shift(60); w.x.settle(); o = next(o for o in w.x.orders_ if o['status'] == 'NEW' and o['cid'].startswith('blco')); w.fill(o, record=False); w.x.late.append((w.sim.t + 120., o, o['qty']))
        seen = set()
        for _ in range(11): seen |= set(w.step(1).bad())
        n = len(w.x.orders_); w.x.lag_s = 0.; w.sim.shift(80); w.step(90); r = (sorted(seen), gap(w), w.bad(), w.core() <= 1e-8); SC.cleanup(); return r
    r = run('new'); check('C4. half of an exit fills two seconds after it was sent, and the exchange lists the order only 58 s after it was sent: the balance is not called wrong before the order is listed', r == ([], 0., [], True), r)
    r = run('open'); check('C5. a sale filled, its bitcoin is neither there nor locked, and its record still says open and empty for two minutes: the account waits for the record and is not stopped', r == ([], 0., [], True), r)


if __name__ == '__main__': main([('cut', h_cut), ('the same size', h_same), ('after the sale', h_after), ('silent', h_mute), ('dead', h_dead), ('in doubt', r_doubt), ('moved', r_mixed), ('the reference', r_ref), ('aligned', r_base), ('dropped', r_old), ('one read', h_once), ('two parts', h_parts), ('hidden', c_hidden)])
