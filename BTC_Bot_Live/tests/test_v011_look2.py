"""V0.11, the last independent look before the merge, second part: the findings MONEY-3 to MONEY-11 in the money path. H: a trade of the owner on the site stops nothing (balance_confirm); A: "align the books" and what the
exchange tells late (books_first); L: the emergency sale, old fills and a program that dies in the press (liq_parts); S: "sell all" beside a take-profit that has just filled (sell_now_chase); N: a balance from a moment before
an order ended (late_fill_book); O: a start on older books when the owner traded too. A simulated exchange, synthetic prices and amounts, no internet, no keys, no real orders. Each section stands alone."""
import os, sys, json, traceback
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
os.environ.update(BOT_NO_CONTINUE='1', BOT_CEX_PUBLIC='http://127.0.0.1:9/none'); os.environ['BOT_HALT_MODE'] = 'warn'
os.fsync = lambda fd: None                      # thousands of state writes; the durability itself is stage 0's test
import s2c_scen as SC, s2e_scen as SE
FAILED = []; CORE = dict(sleeves=dict(core=True, bid=False, swing=False, lab=False)); BUTTON = 'מכור הכול'


def check(name, ok, info=None):
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else ' ' + str(info)[:1500]), flush=True)
    if not ok: FAILED.append(name)


def sect(name, fn):
    try: fn()
    except Exception: check(name + ' (ran without an error)', False, traceback.format_exc()[-1800:])
    finally: SC.cleanup()


class W:
    """an account at the simulated exchange: core, the owner's own bitcoin (own) and, when asked, harvest lots [(BTC, bought at, sells at)] as parts of the price"""
    def __init__(s, core=.02, own=.02, lots=(), hm='warn', seed=7, vol=.1, usd=4000., safety=None, budget=300., cfg=None):
        s.LB, s.sim, s.x = SC.world(seed, usd=usd, btc=0., vol=vol); s.m = s.sim.mid(); s.x.btc = core + own + sum(l[0] for l in lots); s.hm = hm; s.safety = dict(dict(kill_switch=False), **(safety or {})); s.told = []; s.cfg = dict(CORE, **(cfg or {}))
        s.T = round(core * s.m / (usd + core * s.m), 3); s.d = 0; s.b = s.boot(); s.b.st['core'].update(btc=core, target=s.T, day=SE._day(0), pending=False); s.b.st['manual'].update(lot=own, keep=own)
        if lots: SC.ladder(s.b, s.sim, budget=budget, lots=[(q, s.m * a, s.m * z) for q, a, z in lots])
        s.b.save()

    def boot(s, home=None):
        os.environ['BOT_HALT_MODE'] = s.hm; b = SC.bot(s.LB, s.sim, s.x, home=home, cfg=s.cfg, safety=s.safety, enforce={}, halt_mode=s.hm); b.log = lambda *a: None; e0 = b._event
        b._event = lambda k, t, *a, **kw: (s.told.append((round(s.sim.t - s.sim.t0), k, str(t))), e0(k, t, *a, **kw))[1]; return b

    def step(s, n=1, dt=10.):
        for _ in range(n): SC.step(s.b, s.sim, dt=dt, plan=dict(twin=SC.twin(s.T, SE._day(s.d), s.sim), harvest=dict(SC.HV_PLAN, gate=False), lab=[]))
        return s

    def target(s, T): s.T = T; s.d += 1; return s

    def web(s, side, q, cid='web1'): s.x.settle(); return s.x._receive(s.sim.t, dict(cid=cid, side=side, otype='Market', qty=q, price=None, tif='IOC', exp=None, extra={}, stamp=s.sim.t))

    def again(s, off, state=None):
        """the program stops now and starts `off` seconds later, on its last written books or on `state`"""
        if state is not None: open(f'{s.b.dir}/state.json', 'w', encoding='utf-8').write(state)
        h = s.b.home; s.sim.advance(off); s.x.settle(); s.b = s.boot(h); return s

    def disk(s): return open(f'{s.b.dir}/state.json', encoding='utf-8').read()
    def gap(s): return round(s.x.btc - s.b._books_btc(), 8)
    def halts(s): return sorted(h['kind'] for h in s.b.st['halts'])
    def warns(s): return sorted(s.b.st.get('warnings') or {})
    def heard(s, *w): return any(all(z in t[2] for z in w) for t in s.told)
    def sold(s, pre='bl', side='SELL'): return round(sum(o['true'] for o in s.x.orders_ if o['cid'].startswith(pre) and o['side'] == side), 8)


# ================================================================ H. his own trade on the site
def h_hand():
    R = {}
    for side in ('SELL', 'BUY'):
        for q in (.0005, .01):
            for off in (0, 3, 6, 9):
                w = W(hm='stop', vol=.3).step(20 + off); w.web(side, q); w.step(30); R[(side, q, off)] = dict(halts=w.halts(), gap=w.gap(), warn=w.warns(), told=w.heard('נקלטה לחלק הידני')); SC.cleanup()
    bad = {k: v for k, v in R.items() if v != dict(halts=[], gap=0., warn=[], told=True)}
    check('H1. the owner buys or sells at the market on the site, at any moment of the two minutes between two looks at the finished orders, in the mode that stops: nothing stops, and the trade is in the books', not bad, bad)
    w = W(hm='stop').step(40); w.x.btc -= .003; w.step(30); t = next((a for a, k, _ in w.told if k == 'halt'), None); check('H2. bitcoin that is really gone still stops the account within a minute and a half', w.halts() == ['balance'] and t is not None and t - 400 <= 90, (w.halts(), t))
    w = W(hm='stop').step(20); a0 = w.b.venue.api.orders
    def orders(*a, **k):
        if k.get('archived'): raise w.LB.CX.CexError('timeout')
        return a0(*a, **k)
    w.b.venue.api.orders = orders; w.x.btc -= .003; w.step(20); h1 = w.halts(); n = len(w.b.st['orders']); w.target(.6).step(2); buys = [o for o in w.x.orders_ if o['side'] == 'BUY']; w.step(20); check('H3. the same while the exchange does not answer about the finished orders: not sure for five minutes, no buy goes out meanwhile, and then the stop comes', h1 == [] and not buys and w.halts() == ['balance'], (h1, len(buys), w.halts()))


# ================================================================ A. the books are set from the balance
def a_align():
    R = {}
    for side in ('SELL', 'BUY'):
        for wait in (0, 1, 3):
            w = W(vol=.3).step(20); w.web(side, .003); w.step(wait); w.sim.advance(5.); r = w.b.rebase(); w.sim.advance(31.); r2 = w.b.rebase(); w.step(30); R[(side, wait)] = (not r.get('ok') and 'התמלאה לפני פחות מ-' in r['error'] and r2.get('ok') if wait < 3 else r2.get('ok'), w.gap(), round(w.b.st['manual']['lot'] + w.b.st['core']['btc'], 8), w.warns()); SC.cleanup()
    check('A1. a trade of his on the site, and "align the books" seconds later: half a minute more is asked for (the balance can be behind the trade), and the trade is in the books once', all(v[0] and v[1] == 0. and v[2] == (.043 if k[0] == 'BUY' else .037) and not v[3] for k, v in R.items()), R)
    w = W(vol=.3, safety=dict(manage_manual=False)).step(20); w.web('BUY', .003); w.sim.advance(5.); w.b.rebase(); check('A2. what he bought is his (his lot), not the core\'s', round(w.b.st['manual']['lot'], 8) == .023 and round(w.b.st['core']['btc'], 8) == .02, (w.b.st['manual'], w.b.st['core']['btc']))
    w = W(vol=.3).step(20); w.x.hide['web1'] = w.sim.t + 900.; w.web('SELL', .003); w.sim.advance(5.); r = w.b.rebase(); n0 = w.gap(); w.step(120); check('A3. the exchange lists his sale only fifteen minutes later: it was in the balance the books were set from, so it is not booked again, and he is told', r.get('ok') and n0 == 0. and w.gap() == 0. and w.heard('בוצעה לפני שהספרים יושרו') and not w.warns(), (r, n0, w.gap(), w.warns()))
    w.web('SELL', .002, 'web2'); w.step(20); check('A4. a trade after the alignment is booked as always', w.gap() == 0. and round(w.x.btc, 8) == .035, (w.gap(), w.x.btc)); SC.cleanup()
    R = {}
    for k in ('buy', 'sale', 'take-profit'):
        w = W(own=.01, lots=[(.002, .995, 1.01)], seed=5).step(6)
        if k == 'take-profit': pre = 'blha'
        else: s_ = 1 if k == 'buy' else -1; pre = 'blco'; w.target(.45 if s_ > 0 else 0.); w.sim.shift(5 * s_); w.step(1); w.sim.shift(-60 * s_)
        w.sim.advance(4.); w.x.settle(); [w.x._fill(o, o['qty'] - o['true'], o['price']) for o in w.x.orders_ if o['status'] == 'NEW' and o['cid'].startswith(pre)]; f = w.sold('bl') + w.sold('bl', 'BUY'); r = w.b.rebase(); w.sim.advance(31.); r2 = w.b.rebase(); w.step(60); R[k] = (f > 0, not r.get('ok') and r2.get('ok'), w.gap(), w.warns()); SC.cleanup()
    check('A5. an order of the bot that filled in the seconds before the alignment (a buy, a sale, a take-profit): booked first, and once; the books are set half a minute later', all(v == (True, True, 0., []) for v in R.values()), R)
    w = W(vol=.3, safety=dict(books_first=False)).step(20); w.web('SELL', .003); w.sim.advance(5.); w.b.rebase(); w.step(30); check('A6. live.safety.books_first off: as before (his sale is taken off twice)', w.gap() == .003, w.gap())


def a_wait():
    w = W(own=.01, lots=[(.002, .995, 1.01)], seed=5).step(6); o = next(o for o in w.x.orders_ if o['side'] == 'SELL'); w.x._fill(o, o['qty'], o['price'], False); w.x.late.append((w.sim.t + 20., o, o['qty'])); r = w.b.rebase(); c = w.b.st['core']['btc']; w.sim.advance(25.); r1 = w.b.rebase(); w.sim.advance(31.); r2 = w.b.rebase(); w.step(30)
    check('A7. a take-profit has filled and the exchange still shows it open, with nothing locked for it: the books are not set now, and he is asked to press again until half a minute after the fill was told; then they are, and everything is right', not r['ok'] and not r1['ok'] and 'לחץ שוב' in r['error'] and abs(c - .02) < 1e-9 and r2.get('ok') and w.gap() == 0. and abs(w.b.st['core']['btc'] - .02) < 1e-9, (r, r1, r2, w.gap(), c)); SC.cleanup()
    w = W(seed=5).step(6); w.target(0.); w.sim.shift(-5); w.step(1); o = next(o for o in w.x.orders_ if o['side'] == 'SELL'); w.x.cancel(o['cid']); w.sim.advance(5.); r = w.b.rebase(); w.sim.advance(35.); r2 = w.b.rebase()
    check('A8. an order that ended a moment ago with a rest can still show a fill: the same', not r['ok'] and o['cid'] in r['error'] and r2.get('ok'), (r, r2)); SC.cleanup()
    w = W(seed=5).step(6); a0 = w.b.venue.api.orders
    def orders(*a, **k):
        if k.get('archived'): raise w.LB.CX.CexError('timeout')
        return a0(*a, **k)
    w.b.venue.api.orders = orders; w.x.btc += .001; R = []
    for _ in range(12): R.append(w.b.rebase().get('ok')); w.sim.advance(30.)
    check('A9. the list of finished orders is not answered: refused, and after five minutes of pressing the books are set all the same', R[:10] == [False] * 10 and R[10] is True and w.gap() == 0. and round(w.b.st['core']['btc'], 8) == .021, (R, w.gap()))


# ================================================================ L. the emergency sale
def l_sale():
    R = {}
    for side in ('BUY', 'SELL'):
        for wait in (0, 3):
            w = W(vol=.3).step(20); w.web(side, .003); w.step(wait); w.sim.advance(5.); r = w.b.liquidate(BUTTON); w.step(40); R[(side, wait)] = (r.get('ok'), round(w.x.btc, 8), round(w.b._books_btc(), 8), w.warns()); SC.cleanup()
    check('L1. a trade of his on the site and the emergency sale seconds later: everything is sold, and the trade is not booked after it', all(v == (True, 0., 0., []) for v in R.values()), R)
    R = {}
    for side in ('BUY', 'SELL'):
        w = W(vol=.3, safety=dict(own_fill_book=False)).step(20); w.web(side, .003); w.step(3); w.sim.advance(5.); r = w.b.liquidate(BUTTON); w.step(40); R[side] = (r.get('ok'), round(w.x.btc, 8), round(w.b._books_btc(), 8), w.warns()); SC.cleanup()
    check('L1b. the same with live.safety.own_fill_book off (it marks the time of the balance too)', all(v == (True, 0., 0., []) for v in R.values()), R)
    R = {}
    for off in (2., 26., 60.):
        for n in (0, 3):
            w = W(own=.01, lots=[(.002, .995, 1.01)], seed=5).step(6); w.target(.45); w.sim.shift(5); w.step(1); w.sim.advance(5.); w.sim.shift(-60); w.again(off * 3600.); w.x.fail_lookups = True; w.step(n); w.b.liquidate(BUTTON); w.step(6); w.x.fail_lookups = False; w.step(260); R[(off, n)] = (w.sold('blco', 'BUY') > .02, round(w.x.btc, 8), round(w.b._books_btc(), 8)); SC.cleanup()
    check('L2. a buy of the core filled while the computer was off, and the emergency sale is pressed before the exchange answered about it: what it bought is sold with the rest and enters no sleeve, also half an hour later', all(v == (True, 0., 0.) for v in R.values()), R)
    w = W(own=.01, seed=5).step(6); w.target(0.); w.sim.shift(-5); w.step(1); w.sim.advance(5.); w.sim.shift(60); w.again(26 * 3600.); w.x.fail_lookups = True; w.b.liquidate(BUTTON); w.step(3); w.x.fail_lookups = False; w.step(20)
    check('L2b. the same with a sale of the core: it is booked at once as part of what is sold, and nothing waits half an hour', w.sold('blco') == .02 and round(w.x.btc, 8) == 0. and round(w.b._books_btc(), 8) == 0. and not w.b._fw() and not w.warns(), (w.sold('blco'), w.x.btc, w.b._books_btc(), w.b._fw(), w.warns())); SC.cleanup()
    w = W(own=0., seed=5).step(6); b = w.b; x = w.x; b.st['core']['btc'] = 0.; b.st['manual'].update(lot=0., keep=0.); x.btc = 0.; out = []
    for i, bal in enumerate((0., .01)):
        rec = dict(cid=f'blco18000000{i}', sleeve='core', side='buy', type='Limit', qty=.01, price=50000., filled=0., fee=0., avg=None, final=False, status='open', placed=w.sim.t - 60., created=w.sim.t - 60., liq_old=True); b.st['orders'][rec['cid']] = rec; x.btc = bal; b._need_bal = True
        b._update(rec, dict(cid=rec['cid'], side='buy', status='filled', qty=.01, filled=.01, quote=500., avg=50000., fee=0.)); out.append((round(b.st['core']['btc'], 8), bool(rec.get('liq_gone'))))
    check('L3. a buy from before the sale that is told after the sale ended: not in the balance: it was sold with the rest; in the balance: it filled later, and the core holds it', out == [(0., True), (.01, False)], out)


def l_dies():
    R = {}
    for off in (20., 700., 7200., 1.2 * 86400):
        w = W(own=.001, lots=[(.002, .995, 1.05)], seed=5, vol=.3).step(4); n0 = w.x.new_order
        def new_order(*a, **k): n0(*a, **k); w.x.new_order = n0; raise SC.Killed('after')
        w.x.new_order = new_order; died = False
        try: w.b.liquidate(BUTTON)
        except SC.Killed: died = True
        w.x.new_order = n0; w.again(off).step(60); R[off] = (died, round(w.x.btc, 8), round(w.b._books_btc(), 8), w.halts(), bool(w.b.st.get('liq_pending')), w.b._hv()['mode']); SC.cleanup()
    check('L4. the program dies after the order of the sale has reached the exchange, and starts 20 seconds to a day later: the books follow the sale, and the trading stays stopped', all(v == (True, 0., 0., ['manual'], False, 'off') for v in R.values()), R)
    R = {}
    for off in (20., 7200.):
        for n in (1, 2, 3):
            w = W(own=.001, lots=[(.002, .995, 1.05)], seed=5, vol=.3).step(4); c0 = w.x._call; k = [0]
            def call(name):
                k[0] += 1
                if k[0] == n: w.x._call = c0; raise SC.Killed(name)
                return c0(name)
            w.x._call = call; died = False
            try: w.b.liquidate(BUTTON)
            except SC.Killed: died = True
            w.x._call = c0; w.again(off).step(60); R[(off, n)] = (died, round(w.x.btc, 8), w.gap(), w.halts(), bool(w.b.st.get('liq_pending')), w.heard('ושום מכירה לא נשלחה')); SC.cleanup()
    check('L5. it dies before the order went out (at the cancel, the balance or the price): within the fifteen minutes the sale goes on after the start; later nothing is sold, the books stay as they were, he is told, and the trading is stopped', all(v == ((True, 0., 0., ['manual'], False, False) if k[0] < 900 else (True, .023, 0., ['manual'], False, True)) for k, v in R.items()), R)
    w = W(own=.001, lots=[(.002, .995, 1.05)], seed=5, vol=.3).step(4); n0 = w.x.new_order
    def new_order(*a, **k): n0(*a, **k); w.x.new_order = n0; raise SC.Killed('after')
    w.x.new_order = new_order
    try: w.b.liquidate(BUTTON)
    except SC.Killed: pass
    w.x.new_order = n0; w.again(7200.); w.x.fail_lookups = True; w.step(6); p = bool(w.b.st.get('liq_pending')); w.x.fail_lookups = False; w.step(30)
    check('L6. the same, and the exchange does not answer about that order at first: the end waits for the answer', p and round(w.b._books_btc(), 8) == 0. and round(w.x.btc, 8) == 0. and not w.b.st.get('liq_pending'), (p, w.b._books_btc(), w.x.btc))


# ================================================================ S. "sell all" of the harvest
def s_sell():
    R = {}
    for own, core in ((.02, 0.), (0., .02), (.02, .02)):
        for lb in (True, False):
            for how in ('press', 'start'):
                w = W(core=core, own=own, lots=[(.002, .999, 1.004)], budget=500., seed=5, vol=.6).step(6); x = w.x; x.p_late = 1.; x.late_bal = lb; x.late_max_s = 25.; x.rng.uniform = lambda a, b: 25.
                if how == 'press': w.b.hv_sell_all('מכור')
                else: w.b.st['harvest'].update(mode='paused', sell_back=dict(ids=[l['id'] for l in w.b.st['harvest']['real']['lots']], t=round(w.sim.t))); w.b._hv_settle()
                x.p_late = 0.; w.step(60); R[(own, core, lb, how)] = (w.sold('blha'), w.sold('blco'), w.gap(), round(w.b.st['manual']['lot'], 8) == own, len(w.b._hv()['real']['lots']), w.warns()); SC.cleanup()
    check('S1. "sell all" when the take-profit filled at the cancel of the press and the exchange tells it 25 seconds late (the balance late too, or in time; pressed now, or gone on with after a start): the lot is sold once, nobody else\'s bitcoin is', all(v == (.002, 0., 0., True, 0, []) for v in R.values()), R)
    w = W(core=0., lots=[(.002, .999, 1.05)], budget=500., seed=5, vol=.05).step(6); n = len(w.x.orders_); t = w.sim.t; w.b.hv_sell_all('מכור'); w.step(3); L = [o for o in w.x.orders_[n:] if o['side'] == 'SELL']
    check('S2. a take-profit that rests far above the market cannot have filled: the sale goes out at the next step', len(L) == 1 and L[0]['t'] - t <= 11., [(o['t'] - t, o['qty']) for o in L]); SC.cleanup()


def s_loss():
    def run(loss, nl):
        w = W(own=.01, lots=[(.004, .995 - .001 * i, 1.02 + .01 * i) for i in range(nl)], budget=1500., usd=6000., hm='stop', seed=5, vol=.05, cfg=dict(chase_minutes=5, max_orders_per_day=100000, harvest_orders_per_day=100000)).step(35); x = w.x; rc = x._receive; drop = [0]; t0 = w.sim.t
        def receive(t, a):
            if a['side'] != 'SELL' or not a['cid'].startswith('blha'): return rc(t, a)
            f0 = x._fill; x._fill = lambda o, q, px, record=True: f0(o, round(q * .3, 8), px, record)
            try: return rc(t, a)
            finally: x._fill = f0; drop[0] += 1
        x._receive = receive; w.b.hv_sell_all('מכור'); lost = None; n = 0
        for i in range(90):
            if lost is None and w.sim.t - t0 >= 60.: lost = w.sim.t; x.btc -= loss; w.target(.6)
            w.step(1)
            if drop[0] and n < 40: w.sim.shift(-60); n += 1; drop[0] = 0
            if 'balance' in w.halts(): break
        return round(w.sim.t - lost), 'balance' in w.halts(), [round(o['t'] - lost) for o in x.orders_ if o['side'] == 'BUY' and o['t'] > lost + 30.]
    r = run(.009, 1); check('S3. bitcoin is really gone while a chase of "sell now" waits, more than its sales can explain: the stop comes within a minute and a half, not after ten', r[1] and r[0] <= 90, r); SC.cleanup()
    r = run(.005, 3); check('S4. as much as they could explain: it comes when they were read (eleven minutes at most), and no new buy goes out in between', r[1] and r[0] <= 700 and not r[2], r)


# ================================================================ N. the order of the reads
def n_reads():
    w = W(own=.02, seed=5).step(6); b = w.b; x = w.x; lim = b.venue.limits(); n = [0]; v0 = b.venue.balances; b.venue.balances = lambda: (n.__setitem__(0, n[0] + 1), v0())[1]
    def ask():
        t = b.clock(); rec = dict(cid=f'blco1800000{n[0]}{len(b.st["orders"])}', sleeve='core', side='sell', type='Limit', tif='IOC', qty=.005, price=50000., filled=0., fee=0., avg=None, final=False, status='open', placed=t - 1.); b.st['orders'].clear(); b.st['orders'][rec['cid']] = rec
        b.last_bal = v0(); b._bal_t = t; b._bal_n += 1; b._need_bal = False; b._update(rec, dict(cid=rec['cid'], side='sell', status='cancelled', qty=.005, filled=0., quote=0., avg=None, fee=0.)); return rec, n[0]
    rec, k = ask(); x.btc -= .005; r = b._after_end('core', 'sell', .02, 50000., {}, lim); a = (n[0] - k, r and r.get('qty')); r2 = b._after_end('core', 'sell', .02, 50000., {}, lim); c = n[0] - k
    check('N1. a balance read in the same instant, but before the order ended, is not taken for one of after it: it is read again, once, and what that order had sold is not sold a second time', a == (1, .015) and c == 1 and r2 and r2.get('qty') == .015, (a, c, r2))


# ================================================================ O. older books, and he traded too
def older_(safety=None):
    R = {}
    for side in ('sale', 'buy'):
        for hand in (None, 'SELL', 'BUY'):
            w = W(seed=5, safety=safety).step(8); old = w.disk(); n0 = len(w.x.orders_); w.target(0. if side == 'sale' else .45)
            for i in range(12):
                w.step(1); [w.x._fill(o, o['qty'] - o['true'], o['price']) for o in w.x.orders_[n0:] if o['status'] == 'NEW' and o['cid'].startswith('blco')]
                if hand and i == 5: w.web(hand, .003)
            q = [w.sold('blco'), w.sold('blco', 'BUY')]; w.again(20., old); n1 = len(w.x.orders_)
            for i in range(60):
                w.step(1); [w.x._fill(o, o['qty'] - o['true'], o['price']) for o in w.x.orders_[n1:] if o['status'] == 'NEW' and i % 20 == 19]
            own = .02 - .003 * (hand == 'SELL'); more = round(w.sold('blco') - q[0], 8); R[(side, hand)] = (w.gap(), w.warns(), round(w.b.st['manual']['lot'], 8) >= own - 1e-8, w.x.btc >= own - 1e-8, more <= 3e-4, max(q) >= .02); SC.cleanup()
    return R


def o_older():
    R = older_()
    check('O1. a start on books from two minutes ago, after the core\'s order filled and the owner traded on the site: his trade is booked first, then the bot\'s fill, which the balance shows exactly; nothing goes out twice', all(v == (0., [], True, True, True, True) for v in R.values()), R)
    R = older_(dict(own_fill_book=False)); check('O2. the same with live.safety.own_fill_book off (it finds the same fills in another way): his trade first, then the bot\'s', all(v == (0., [], True, True, True, True) for v in R.values()), R)


S = [('his own trade', h_hand), ('align', a_align), ('align: not now', a_wait), ('emergency sale', l_sale), ('it dies in the press', l_dies), ('sell all', s_sell), ('a loss during a chase', s_loss), ('the order of the reads', n_reads), ('older books', o_older)]
for n_, f_ in S:
    if len(sys.argv) < 2 or n_ in sys.argv[1:]: sect(n_, f_)
print(f'\nFAILED: {len(FAILED)}' if FAILED else '\nALL PASS'); sys.exit(1 if FAILED else 0)
