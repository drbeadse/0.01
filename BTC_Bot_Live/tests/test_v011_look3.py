"""V0.11, the recheck of the last look's repairs (live.safety.own_fill_book and the hands' road). R: a start on older books: what the exchange's record says of the bot's own orders is booked, each in its sleeve, and nothing is
sold or bought a second time; H: "align the books" and the emergency sale beside a balance that is behind the orders, an exchange that does not answer, or one that never shows what is locked; C: the counter of differences.
A simulated exchange, synthetic prices and amounts, no internet, no keys, no real orders. Each section stands alone."""
import os, sys, json, traceback
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
os.environ.update(BOT_NO_CONTINUE='1', BOT_CEX_PUBLIC='http://127.0.0.1:9/none'); os.environ['BOT_HALT_MODE'] = 'warn'
os.fsync = lambda fd: None                      # thousands of state writes; the durability itself is stage 0's test
import s2c_scen as SC, s2e_scen as SE
FAILED = []; BUTTON = 'מכור הכול'; OFF = dict(own_fill_book=False)


def check(name, ok, info=None):
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else ' ' + str(info)[:1800]), flush=True)
    if not ok: FAILED.append(name)


def sect(name, fn):
    try: fn()
    except Exception: check(name + ' (ran without an error)', False, traceback.format_exc()[-1800:])
    finally: SC.cleanup()


class W:
    """an account at the simulated exchange: core, the owner's own bitcoin (own), the lab's and, when asked, harvest lots [(BTC, bought at, sells at)] as parts of the price. upd: the exchange says when an order changed last"""
    def __init__(s, core=.02, own=.02, lab=0., lots=(), hm='warn', seed=5, vol=.05, usd=4000., safety=None, budget=300., upd=True):
        s.LB, s.sim, s.x = SC.world(seed, usd=usd, btc=0., vol=vol); s.m = s.sim.mid(); s.x.btc = core + own + lab + sum(l[0] for l in lots); s.hm = hm; s.safety = dict(dict(kill_switch=False), **(safety or {})); s.told = []; s.lab = bool(lab); s.LT = 1. if lab else 0.; s.gate = False
        s.cfg = dict(sleeves=dict(core=True, bid=False, swing=False, lab=s.lab), lab_rules=['r1'], lab_trial_share=.1, poll_sec=10); upd and s._upd()
        s.T = round(core * s.m / (usd + s.x.btc * s.m), 3); s.d = 0; s.b = s.boot(); s.b.st['core'].update(btc=core, target=s.T, day=SE._day(0), pending=False); s.b.st['manual'].update(lot=own, keep=own); s.b.st['lab']['lot'] = lab
        if lots: SC.ladder(s.b, s.sim, budget=budget, lots=[(q, s.m * a, s.m * z) for q, a, z in lots])
        s.b.save()

    def _upd(s):
        x = s.x; r0, f0, c0 = x._raw, x._fill, x.cancel
        def raw(o, snap=None): return dict(r0(o, snap), lastUpdateTimestamp=str(int((o.get('chg') or o['t']) * 1000)))
        def fill(o, q, px, record=True): f0(o, q, px, record); o['chg'] = s.sim.t
        def cancel(cid, oid=None):
            L = [o for o in x.by_cid.get(cid, ()) if o['status'] in ('NEW', 'PARTIALLY_FILLED')]; z = c0(cid, oid); [o.update(chg=s.sim.t) for o in L]; return z
        x._raw, x._fill, x.cancel = raw, fill, cancel

    def boot(s, home=None):
        os.environ['BOT_HALT_MODE'] = s.hm; b = SC.bot(s.LB, s.sim, s.x, home=home, cfg=s.cfg, safety=s.safety, enforce={}, halt_mode=s.hm); b.log = lambda *a: None; e0 = b._event
        b._event = lambda k, t, *a, **kw: (s.told.append((round(s.sim.t - s.sim.t0), k, str(t))), e0(k, t, *a, **kw))[1]; return b

    def step(s, n=1, dt=10.):
        for _ in range(n): SC.step(s.b, s.sim, dt=dt, plan=dict(twin=SC.twin(s.T, SE._day(s.d), s.sim), harvest=dict(SC.HV_PLAN, gate=s.gate), lab=[dict(id='r1', target=s.LT)] if s.lab else []))
        return s

    def target(s, T): s.T = T; s.d += 1; return s
    def web(s, side, q, cid='web1', price=None): s.x.settle(); return s.x._receive(s.sim.t, dict(cid=cid, side=side, otype='Limit' if price else 'Market', qty=q, price=price, tif='GTC' if price else 'IOC', exp=None, extra={}, stamp=s.sim.t))

    def send(s, pre, side, q, price):
        """an order of the bot put at the exchange, which its books do not have"""
        o = s.x._receive(s.sim.t, dict(cid=f'bl{pre}{int(s.sim.t * 1000):013d}00', side=side, otype='Limit', qty=q, price=price, tif='GTC', exp=None, extra={}, stamp=s.sim.t)); o['t'] = s.sim.t; return o

    def out(s, pre='blco', n=1):
        """steps until n new orders of the bot are at the exchange"""
        n0 = len(s.x.orders_); k = 0
        while sum(1 for o in s.x.orders_[n0:] if o['cid'].startswith(pre)) < n and k < 60: s.step(1, 5.); k += 1
        return [o for o in s.x.orders_[n0:] if o['cid'].startswith(pre)]

    def files(s, old, how='older'):
        for f in os.listdir(s.b.dir):
            if f.startswith('state') and os.path.isfile(f'{s.b.dir}/{f}'): os.remove(f'{s.b.dir}/{f}')
        if how == 'older': open(f'{s.b.dir}/state.json', 'w', encoding='utf-8').write(old); return
        # (a power cut: the broken file's time is now, the copy's time is when it was written)
        open(f'{s.b.dir}/state.json', 'w').write('{"mode": "li'); open(f'{s.b.dir}/state.json.1', 'w', encoding='utf-8').write(old); t_ = float(json.loads(old).get('saved_at') or s.sim.t)
        os.utime(f'{s.b.dir}/state.json', (s.sim.t, s.sim.t)); os.utime(f'{s.b.dir}/state.json.1', (t_, t_))

    def again(s, off, old=None, how='older'):
        h = s.b.home
        if old is not None: s.files(old, how)
        s.sim.advance(off); s.x.settle(); s.b = s.boot(h); s.t1 = s.sim.t; return s

    def fill(s, o, part=1., record=True): s.x._fill(o, round(part * o['qty'], 8) if part < 1. else o['qty'] - o['true'], o['price'], record); return o
    def behind(s, lag, q, px):
        """from now on, for lag seconds, the balance is that of before a sale (q > 0) or a buy (q < 0) of q BTC at px"""
        b0 = s.x.balances; t = s.sim.t
        def bal(a):
            d = b0(a)
            if s.sim.t < t + lag: d['BTC']['balance'] = f"{float(d['BTC']['balance']) + q:.8f}"; d['USD']['balance'] = f"{float(d['USD']['balance']) - q * px:.8f}"
            return d
        s.x.balances = bal
    def silent(s, names, dur):
        c0 = s.x._call; t = s.sim.t + dur
        def call(name):
            if s.sim.t < t and any(name.startswith(n) for n in names): c0(name); raise s.x.CX.CexError(f'{name}: timeout', action=name, retry=True)
            return c0(name)
        s.x._call = call

    def disk(s): return open(f'{s.b.dir}/state.json', encoding='utf-8').read()
    def gap(s): return round(s.x.btc - s.b._books_btc(), 8) + 0.
    def core(s): return round(s.b.st['core']['btc'], 8)
    def his(s): return round(s.b.st['manual']['lot'], 8)
    def lots(s): return ((s.b.st.get('harvest') or {}).get('real') or {}).get('lots') or []
    def bad(s): return sorted(h['kind'] for h in s.b.st['halts']) + sorted(s.b.st.get('warnings') or {})
    def heard(s, *w): return any(all(z in t[2] for z in w) for t in s.told)
    def first(s, *w): return next((round(t[0] - (s.t1 - s.sim.t0)) for t in s.told if t[0] >= s.t1 - s.sim.t0 and all(z in t[2] for z in w)), None)
    def done(s, pre='bl', side='SELL', t0=0.): return round(sum(o['true'] for o in s.x.orders_ if o['cid'].startswith(pre) and o['side'] == side and o['t'] >= t0), 8)


END = dict(SELL=0., BUY=.45); more = lambda w, o, side='SELL': w.done(side=side) > o * 1.02 + 3e-4          # (sold or bought more than was decided)


# ================================================================ R. a start on older books
def r_part():
    def run(side='SELL', part=.4, hm='warn', own=.02, safety=None, age=4000.):
        w = W(hm=hm, own=own, safety=safety).step(8); old = w.disk(); w.sim.advance(age); w.x.settle(); w.target(END[side]); o = w.out()[0]; w.fill(o, part); w.again(40., old).step(30); w.sim.shift(100 if side == 'SELL' else -100); w.step(270)
        r = (more(w, o['qty'], side), w.gap(), w.bad(), w.x.btc >= own - 1e-7); SC.cleanup(); return r
    R = {str(k): run(**k) for k in (dict(), dict(part=.8), dict(own=0.), dict(hm='stop'), dict(hm='entry'), dict(side='BUY'))}
    check('R1. an order of the bot that the older books do not have had filled in part and rests: the part that filled is not sold (or bought) again', all(v == (False, 0., [], True) for v in R.values()), R)
    r = run(safety=OFF); check('R1b. live.safety.own_fill_book off: as before (the filled part is sold a second time)', r[0], r)


def r_two():
    def run(pre='co', side='SELL', when='off', hm='warn', safety=None, starts=2, off=60.):
        w = W(hm=hm, lots=[(.002, .995, 1.05)] if pre == 'ha' else (), budget=1200., safety=safety).step(8); old = w.disk(); w.sim.advance(4000. if pre == 'co' else 0.); w.x.settle()
        if pre == 'co': w.target(END[side]); o = w.out()[0]
        else: o = w.send('ha', 'BUY', .002, round(w.sim.mid() * .997, 1)); w.sim.advance(3.)
        w.again(40., old, 'older' if pre == 'co' else 'cut').step(20)
        for k in range(starts - 1):
            if k == starts - 2 and when == 'off': w.fill(o)
            w.again(off).step(20)
        if when != 'off': w.x.settle(); w.fill(o) if o['status'] == 'NEW' else None
        w.sim.shift(100 if side == 'SELL' else -10); w.step(320); r = (pre == 'co' and more(w, o['qty'], side), w.gap(), w.bad(), round(sum(l['q'] for l in w.lots()), 8)); SC.cleanup(); return r
    R = {str(k): run(**k) for k in (dict(), dict(off=3600.), dict(when='on'), dict(side='BUY'), dict(starts=3), dict(hm='stop'), dict(pre='ha', side='BUY'), dict(pre='ha', side='BUY', hm='stop'))}
    check('R2. two and three starts in a row, and the held order fills while the program is off between them: it is decided once and booked, a buy of the ladder as a lot of the harvest', all(v[:3] == (False, 0., []) and v[3] == (.004 if 'ha' in k else 0.) for k, v in R.items()), R)
    w = W().step(8); w.again(40., w.disk()).step(3); w.again(5.); check('R2c. a start a moment after another: the exchange\'s finished orders are read again before anything is decided', w.b.st.get('_ext_scan') == 0 and w.b.st['own_win']['lo'] < w.t1 - 120., (w.b.st.get('_ext_scan'), w.b.st.get('own_win'))); SC.cleanup()
    r = run(safety=OFF); check('R2b. off: as before (neither booked nor decided once)', r[0] or r[1] != 0. or r[2], r)


def r_both():
    def run(age=4000., hm='warn', how='older'):
        w = W(lab=.008, hm=hm, usd=8000.).step(12); w.sim.shift(-60); w.step(30); lab = w.b.st['lab']['lot']; old = w.disk(); w.sim.advance(age); w.x.settle(); s0 = w.done(); w.target(0.); w.LT = 0.; w.out('bl', 2); w.again(40., old, how).step(6); w.sim.shift(100); w.step(290)
        r = (round(w.done() - s0 - .02 - lab, 8) <= 3e-4, w.gap(), w.bad(), w.core(), round(w.b.st['lab']['lot'], 8)); SC.cleanup(); return r
    R = {str(k): run(**k) for k in (dict(), dict(hm='stop'), dict(age=0.), dict(age=0., how='cut'))}; check('R3. two exits of two sleeves fill between two steps after the start: both are booked together, each in its sleeve', all(v == (True, 0., [], 0., 0.) for v in R.values()), R)


def r_other():
    def run(part, hm='warn'):
        """the exit of the core filled whole before the start; the lab's exit rests and has filled in part"""
        w = W(lab=.008, hm=hm, usd=8000.).step(12); w.sim.shift(-60); w.step(30); old = w.disk(); w.x.settle(); w.target(0.); w.LT = 0.; O = w.out('bl', 2); c = next(o for o in O if o['cid'].startswith('blco')); l = next(o for o in O if o['cid'].startswith('blla')); l['price'] = round(w.sim.mid() * 1.01, 1)
        w.fill(c); w.fill(l, part); w.again(40., old).step(6); r = (w.core() <= 1e-8, 'balance' in w.bad(), w.first('נרשמו בספרים'), w.heard('לא מראה עדיין')); w.sim.shift(150); w.step(290); r += (w.gap(), round(w.b.st['lab']['lot'], 8)); SC.cleanup(); return r
    R = {(p, m): run(p, m) for p in (.3, .7) for m in ('warn', 'stop')}; check('R3b. one exit filled before the start and another still rests with a part filled: the first is booked at once, the part of the other is not taken for a difference of the balance', all(v[:2] == (True, False) and v[2] is not None and v[2] <= 40 and v[3:] == (False, 0., 0.) for v in R.values()), R)


W0 = []          # own_win of the copies that r_filled starts on


def r_filled():
    def run(age, side='SELL', how='older', hm='warn', own=.02, safety=None, n0=8):
        w = W(hm=hm, own=own, safety=safety).step(n0); old = w.disk(); W0.append(w.b.st.get('own_win')); w.step(int(age // 10)); w.target(END[side]); o = w.out()[0]; w.fill(o); w.again(40., old, how); w.sim.shift(5 if side == 'SELL' else -5); w.step(120)
        r = (more(w, o['qty'], side), w.gap(), w.bad(), w.x.btc >= own - 1e-7); SC.cleanup(); return r
    R = {str(a): run(*a) for a in ((200.,), (400.,), (4000.,), (400., 'BUY'), (400., 'SELL', 'cut'), (400., 'SELL', 'older', 'stop'), (400., 'SELL', 'older', 'warn', 0.))}
    check('R4. books that are minutes or an hour old, and the exit (or the buy) filled before the start: booked at the first look, nothing goes out again', all(v == (False, 0., [], True) for v in R.values()), R)
    r = run(400., safety=OFF); check('R4b. off: as before (the exit is sold a second time)', r[0], r)
    # (the copy above is from the first minutes after a start, whose own search was still open and reaches back far enough: here that search was over)
    W0.clear(); R = {str(a): run(*a, n0=90) for a in ((400.,), (400., 'BUY'), (4000.,))}
    check('R4c. the same from a copy that was written when no search was open any more: the search begins before the copy was written, not at the start of the program', W0 == [None] * 3 and all(v == (False, 0., [], True) for v in R.values()), (W0, R))


def r_beside():
    def run(hand=None, stand=0., late=0., lag=0., hm='warn', known=None, safety=None, side='SELL', off=600.):
        lots = [(.002, .999, 1.004), (.003, .998, 1.03)] if known else (); w = W(hm=hm, usd=6000., lots=lots, budget=500., safety=safety); w.gate = bool(known); w.step(8)
        if stand: w.x.btc = round(w.x.btc + stand, 8); w.step(60)
        K = [o for o in w.x.orders_ if o['cid'].startswith('blha') and o['status'] == 'NEW']; old = w.disk(); w.sim.advance(5.); w.x.settle(); w.target(END[side]); o = w.out()[0]; w.sim.advance(3.); w.x.lag_s = lag
        if late: w.fill(o, record=False); w.x.late.append((w.sim.t + late, o, o['qty'])); off = 5.
        else: w.fill(o)
        if known: k = next(z for z in K if z['side'] == known[0] and (known[0] == 'BUY' or abs(z['qty'] - .002) < 1e-9)); w.fill(k, known[1])
        w.files(old, 'cut'); h = w.b.home; w.sim.advance(off / 2); hand and w.web(*hand); w.sim.advance(off / 2); w.x.settle(); w.b = w.boot(h); w.t1 = w.sim.t; w.step(90); w.sim.shift(60 if side == 'SELL' else -60); w.step(40)
        r = (w.done('blco', side) <= o['qty'] * 1.02 + 3e-4 + (hand[1] if hand and hand[0] == 'BUY' else 0.), round(w.gap() - stand, 8) + 0., 'balance' in w.bad()); SC.cleanup(); return r
    R = {str(k): run(**k) for k in (dict(hand=('BUY', .003)), dict(hand=('SELL', .003)), dict(hand=('SELL', .003), hm='stop'), dict(stand=.003), dict(stand=-.003), dict(known=('SELL', 1.)), dict(known=('SELL', .5)), dict(known=('BUY', .6)), dict(known=('BUY', 1.), side='BUY'))}
    check('R5. beside the bot\'s fill the owner traded while the computer was off, the balance had a difference already, or an order that the books know filled too: every fill once, and the difference that was there stays the only one', all(v[:2] == (True, 0.) and (v[2] is False or 'stand' in k) for k, v in R.items()), R)
    R = {str(k): run(**k) for k in (dict(lag=15., off=5.), dict(lag=20., off=5.), dict(lag=60., off=30.), dict(lag=20., off=5., hm='stop'), dict(late=40.), dict(late=60.), dict(late=200.), dict(late=60., side='BUY'), dict(late=60., hm='stop'))}
    check('R6. the exchange lists the order, or its fill, only up to minutes after the start: the balance shows that something is missing, so nothing of that side goes out until it is known (five minutes at most)', all(v[:2] == (True, 0.) for v in R.values()), R)
    R = [run(lag=60., off=30., safety=OFF), run(late=60., safety=OFF)]; check('R6b. off: as before (it goes out again ten seconds after the start)', not R[0][0] and not R[1][0], R)


def r_waits():
    def run(flow, side='SELL', off=600., safety=None):
        """an order of the core filled whole before the start, and bitcoin came in or left (never told to the bot) while the program was off: the balance does not show exactly the fill"""
        w = W(usd=6000., safety=safety).step(8); old = w.disk(); w.sim.advance(5.); w.x.settle(); w.target(END[side]); o = w.out()[0]; w.sim.advance(3.); w.fill(o); w.files(old, 'cut'); h = w.b.home; w.x.btc = round(w.x.btc + flow(o['qty']), 8); w.sim.advance(off); w.b = w.boot(h); w.t1 = w.sim.t; n0 = len(w.x.orders_)
        w.step(20); a = (w.done('blco', side) == o['qty'], len(w.b._own_unb), w.core()); n = sum(1 for z in w.x.orders_[n0:] if z['cid'].startswith('blco')); w.step(12); w.sim.shift(60 if side == 'SELL' else -60); w.step(40); r = a, w.done('blco', side) <= o['qty'] * 1.02 + 3e-4, round(w.gap() - flow(o['qty']), 8) + 0., w.gap(), w.first('לפי רשומת הפקודות'), w.first('לא נרשמו'), n; SC.cleanup(); return r
    r = run(lambda q: .0011); check('R12. the exit had filled, and a deposit came in while the program was off: for five minutes the sleeve sends nothing more and one message says what is waited for; then the exit is booked by the exchange\'s record and the deposit is what is told',
          r[0] == (True, 1, .02) and r[1] and r[2] == 0. and r[4] is not None and 290 <= r[4] <= 330 and r[5] is None and r[6] == 0, r)
    r = run(lambda q: q + .01); check('R12b. the same, and the deposit is larger than the exit, so the balance shows more than the books: only the fill that waits holds the sleeve, and the exit does not go out a second time', r[0] == (True, 1, .02) and r[1] and r[2] == 0. and r[4] is not None and 290 <= r[4] <= 330 and r[6] == 0, r)
    r = run(lambda q: -q, 'BUY'); check('R13. a buy had filled, and as much bitcoin was withdrawn while the program was off: the balance says that the books are right without it, so after five minutes it is set aside and said, and not booked', r[0][1] == 1 and r[3] == 0. and r[5] is not None and 290 <= r[5] <= 330 and r[4] is None, r)


def r_liq():
    def run(own=0., lots=(), hm='warn', steps=1):
        w = W(own=own, hm=hm, lots=lots, budget=500.).step(6); old = w.disk(); w.step(3); w.b.liquidate(BUTTON); w.step(steps); w.again(60., old, 'cut'); w.step(3); g = w.gap(); h = 'manual' in w.bad(); w.step(60); r = (g, h, w.done('bl', 'BUY', w.t1), w.gap(), 'manual' in w.bad(), 'balance' in w.bad(), len(w.lots()), w.core(), w.heard('מכירת חירום שביקשת')); SC.cleanup(); return r
    L = [(.002, .999, 1.004), (.003, .998, 1.03)]; R = {str(k): run(**k) for k in (dict(), dict(own=.02), dict(lots=L), dict(lots=L, own=.02, hm='stop'), dict(lots=L, steps=0))}
    check('R7. "sell everything", then a power cut before the next copy of the books: the sale is booked at the start, every sleeve is empty, the trading stays stopped, and he is told', all(v == (0., True, 0., 0., True, False, 0, 0., True) for v in R.values()), R)
    w = W(own=.0).step(6); old = w.disk(); w.step(3); w.b.liquidate(BUTTON); w.step(2); w.b.resume('manual', 'המשך'); w.target(.3).step(12); w.sim.shift(-100); w.step(2); n = w.done('blco', 'BUY'); w.again(60., old, 'cut'); w.step(40); r = (n > 0, 'manual' in w.bad(), w.gap(), w.core() == round(w.x.btc, 8)); SC.cleanup()
    check('R7b. he had resumed and the bot had bought again before the cut: the buy is booked too, and the trading is not stopped a second time', r == (True, False, 0., True), r)


def r_sleeve():
    def run(sleeve='lab', core=.02, hm='warn', part=.4):
        w = W(hm=hm, core=core, lab=.006 if sleeve == 'lab' else 0., usd=6000., vol=.02).step(40); q = round(w.b.st['lab']['lot'], 8) if sleeve == 'lab' else core; ex = w.x.btc; old = w.disk(); w.sim.advance(4000.); w.x.settle(); o = w.send(sleeve[:2], 'SELL', q, round(w.sim.mid() * 1.01, 1))
        if sleeve == 'lab': w.LT = 0.
        else: w.target(0.)
        w.again(30., old).step(10); w.fill(o, part); w.step(110); rec = (w.b.st['orders'].get(o['cid']) or {}).get('sleeve'); w.step(110); w.sim.shift(150); w.step(100); r = (round(ex - w.x.btc - q, 6) <= 0., w.gap(), w.bad(), w.his(), rec, w.core()); SC.cleanup(); return r
    R = {str(k): run(**k) for k in (dict(), dict(core=0.), dict(hm='stop'), dict(sleeve='core'))}
    check('R8. a held sale that is cancelled after its fifteen minutes: what it had filled is taken off the sleeve that its id names, never off the owner\'s bitcoin', all(v[:4] == (True, 0., [], .02) and v[4] == ('core' if 'core\'}' in k else 'lab') for k, v in R.items()), R)
    def ha(part=.5, hm='warn'):
        w = W(hm=hm, lots=[(.002, .995, 1.05)], budget=1200.).step(8); old = w.disk(); w.step(10); o = w.send('ha', 'BUY', .004, round(w.sim.mid() * .998, 1)); part and w.fill(o, part); w.again(30., old, 'cut'); seen = set()
        for _ in range(150): w.step(1); seen |= set(w.bad())
        r = (sorted(seen), w.gap(), round(sum(l['q'] for l in w.lots()), 8), w.core()); SC.cleanup(); return r
    R = {(p, m): ha(p, m) for p in (.5, 1.) for m in ('warn', 'stop')}; check('R9. a buy of the ladder that the books do not have had filled in part: no false stop while it is held, and the part is a lot of the harvest', all(v == ([], 0., round(.002 + .004 * k[0], 8), .02) for k, v in R.items()), R)


def r_lot():
    def run(off, hm='warn', how='cut'):
        """a buy of the ladder that the books know fills, its lot's sale goes out and fills while the program is off, and the start is on the copy from before the buy"""
        w = W(hm=hm, lots=[(.002, .995, 1.05)], budget=1200.); w.gate = True; w.step(8); o = next(o for o in w.x.orders_ if o['cid'].startswith('blha') and o['side'] == 'BUY' and o['status'] == 'NEW'); old = w.disk(); w.fill(o); w.step(3)
        z = next(z for z in w.x.orders_ if z['cid'].startswith('blha') and z['side'] == 'SELL' and abs(z['qty'] - o['qty']) < 1e-8); w.gate = False; w.sim.advance(off / 2); w.fill(z); w.again(off / 2, old, how).step(3); w.sim.shift(60); w.step(60)
        r = (w.done('blha') == z['qty'], w.his(), w.gap(), round(sum(l['q'] for l in w.lots()), 8), w.bad()); SC.cleanup(); return r
    R = {(o, m): run(o, m) for o in (600., 2 * 86400.) for m in ('warn', 'stop')}; check('R9b. a buy that the books know had filled, and the sale of its lot too: the buy is booked first and the sale closes that lot; it is not sold again out of the owner\'s bitcoin', all(v == (True, .02, 0., .002, []) for v in R.values()), R)


def r_whole():
    w = W(usd=6000., vol=.02).step(8); old = w.disk(); T0 = w.T; w.sim.advance(5.); w.x.settle(); w.target(round(T0 * .5, 3)); o = w.out()[0]; o['price'] = round(w.sim.mid() * 1.02, 1); w.files(old, 'cut'); h = w.b.home; w.target(0.); w.sim.advance(60.); w.x.settle(); w.b = w.boot(h); t = w.sim.t; w.step(30)
    L = [(round(z['t'] - t), z['qty']) for z in w.x.orders_ if z['cid'].startswith('blco') and z['t'] > t]; check('R10. a small old exit is being cancelled and the whole core is to be sold: the exit waits for that end (a minute) and goes out whole, not first the part beyond it', L and L[0][1] == .02 and L[0][0] <= 60, (o['qty'], L)); SC.cleanup()


# ================================================================ H. his hands
def h_align():
    def run(kind, lag, ago, press=None):
        w = W(own=.01, lots=[(.002, .995, 1.01)]).step(6)
        if kind != 'tp': s_ = 1 if kind == 'BUY' else -1; w.target(.45 if s_ > 0 else 0.); w.sim.shift(5 * s_); w.step(1); w.sim.shift(-60 * s_)
        w.sim.advance(1.); w.x.settle(); L = [o for o in w.x.orders_ if o['status'] == 'NEW' and o['cid'].startswith('blha' if kind == 'tp' else 'blco')]; q = sum((1 if o['side'] == 'SELL' else -1) * (o['qty'] - o['true']) for o in L); px = L[0]['price']; [w.fill(o) for o in L]
        w.behind(lag, q, px); w.sim.advance(ago); r = w.b.rebase(); w.step(100); g = w.gap(); r2 = w.b.rebase(); v = (r.get('ok'), g, w.bad(), r2.get('ok')); SC.cleanup(); return v, r
    R = {(k, a): run(k, *a)[0] for k in ('tp', 'SELL', 'BUY') for a in ((2., 1.), (5., 4.), (15., 8.))}
    check('H1. an order of the bot filled seconds before "align the books" and the balance is behind it: the press asks for half a minute more, and the fill is in the books once', all(v == (False, 0., [], True) for v in R.values()), R)
    r = run('SELL', 60., 40.); check('H1b. the balance is a whole minute behind: it still lacks a fill the books have, so the books are not set from it', r[0] == (False, 0., [], True) and 'עוד לא כוללת' in r[1]['error'], r)
    R = {}
    for side in ('SELL', 'BUY'):
        for lag in (8., 20.): w = W(vol=.3).step(20); w.x.hide['web1'] = w.sim.t + lag; o = w.web(side, .003); w.behind(lag, .003 if side == 'SELL' else -.003, float(o['quote'] / o['true'])); w.sim.advance(5.); r = w.b.rebase(); w.step(60); R[(side, lag)] = (r.get('ok'), w.gap(), w.bad()); SC.cleanup()
    check('H1c. his own trade on the site, and neither the list nor the balance has it yet when he presses: it is booked when both show it', all(v == (True, 0., []) for v in R.values()), R)


def h_clock():
    R = {}
    for t2 in (100., 330., 700.):
        w = W(own=.01, lots=[(.002, .995, 1.01)]).step(6); c = 'blco1800000000001'; w.b.st['orders'][c] = dict(cid=c, sleeve='core', side='sell', type='Limit', tif='GTC', qty=.001, price=60000., filled=0., fee=0., avg=None, final=True, status='cancelled', final_t=w.sim.t - 2, placed=w.sim.t - 60.); r1 = w.b.rebase(); w.step(int(t2 // 10))
        o = next(o for o in w.x.orders_ if o['side'] == 'SELL'); w.x._fill(o, o['qty'], o['price'], False); w.x.late.append((w.sim.t + 20., o, o['qty'])); r2 = w.b.rebase(); w.step(60); R[t2] = (r1.get('ok'), r2.get('ok'), w.gap(), w.bad(), w.core()); SC.cleanup()
    check('H2. refused once, and pressed again minutes later when a take-profit has just filled and is told late: the five minutes belong to the reason, not to the first press', all(v == (False, False, 0., [], .02) for v in R.values()), R)


def h_part():
    R = {}
    for side in ('BUY', 'SELL'):
        for n in range(1, 5):
            w = W(own=.01, lots=[(.002, .995, 1.05)]).step(40); x = w.x; c0 = x._call; k = [0]
            def call(name):
                k[0] += 1
                if k[0] == n: o = w.web(side, .004, price=round(w.sim.mid() * (.999 if side == 'BUY' else 1.001), 1)); x._fill(o, .0015, o['price'])
                w.sim.advance(.4); return c0(name)
            x._call = call; r = w.b.rebase(); x._call = c0; w.step(4); r = r if r.get('ok') else w.b.rebase(); w.step(60); R[(side, n)] = (r.get('ok'), w.gap(), w.bad()); SC.cleanup()
    check('H3. an order of his on the site is made, and fills in part, at any call inside the press: what it had filled is in the balance once', all(v == (True, 0., []) for v in R.values()), R)


def h_warn():
    w = W(hm='warn').step(40); w.x.btc -= .002; w.step(20); a = w.bad(); r = w.b.rebase(); b = w.bad(); n = len(w.told); w.x.btc -= .0004; w.step(60)
    check('H4. a difference is told, he aligns the books, and later bitcoin is missing again: it is told again', a == ['balance'] and r.get('ok') and b == [] and w.bad() == ['balance'] and any('לא תואם' in t[2] for t in w.told[n:]), (a, r, b, w.bad(), w.told[n:])); SC.cleanup()


def h_silent():
    L = [(.002, .995, 1.02), (.003, .99, 1.03)]; w = W(own=.01, lots=L).step(6); w.silent(('get_', 'do_'), 1200.); r = w.b.liquidate(BUTTON); w.step(140)
    check('H5. the emergency sale, and the exchange answers nothing for twenty minutes: nothing was sold, so no lot is closed in the books, and he is told why (the program did not stop)', not r.get('ok') and len(w.lots()) == 2 and w.gap() == 0. and w.done() == 0. and w.heard('הבורסה לא נתנה את היתרה או את המחיר') and not w.heard('התוכנית נפסקה באמצע'), (r, len(w.lots()), w.gap(), w.done(), [t for t in w.told if 'חירום' in t[2]])); SC.cleanup()
    w = W(own=.01, lots=L).step(6); w.silent(('get_my_account',), 60.); w.x.next_send = ['lost'] * 300; r = w.b.liquidate(BUTTON); f = lambda: (len(w.lots()), w.core(), w.his(), w.done(), w.gap()); w.step(30); a = f(); w.step(110)
    check('H5c. the balance is back after a minute, and none of the sale\'s orders reaches the exchange: nothing was sold, so the books stay whole while it tries and after it gave up', a == f() == (2, .02, .01, 0., 0.) and w.bad() == ['manual'], (a, f(), w.bad())); SC.cleanup()
    w = W(own=.01, lots=L).step(6); w.silent(('get_my_account',), 300.); r = w.b.liquidate(BUTTON); w.step(140); check('H5b. the balance is silent for five minutes only: the sale goes on by itself, and then the lots are closed', w.done() == .035 and not w.lots() and w.gap() == 0. and round(w.x.btc, 8) == 0. and w.bad() == ['manual'], (r, w.done(), w.lots(), w.gap(), w.x.btc, w.bad())); SC.cleanup()


def h_tail():
    R = {}
    for off in (1200., 7200.):
        for quiet in (0., 600.):
            w = W(own=.01, lots=[(.002, .995, 1.05)], vol=.3).step(4); x = w.x; n0 = x.new_order; a0 = x.orders
            def new_order(*a, **k): n0(*a, **k); x.new_order = n0; raise SC.Killed('after')
            x.new_order = new_order
            try: w.b.liquidate(BUTTON)
            except SC.Killed: pass
            x.new_order = n0; w.again(off); t = w.sim.t + quiet
            def orders(*a, **k):
                if (k.get('client_id') or k.get('archived')) and w.sim.t < t: raise x.CX.CexError('timeout', action='get_my_orders', retry=True)
                return a0(*a, **k)
            x.orders = orders; w.step(200); R[(off, quiet)] = (w.gap(), w.core(), w.his(), len(w.lots()), w.bad(), w.done()); SC.cleanup()
    check('H6. the program died in the press after the sale had reached the exchange, starts later than the fifteen minutes, and the exchange answers about that order only ten minutes after the start: the books follow the sale then', all(v == (0., 0., 0., 0, ['manual'], .032) for v in R.values()), R)


def h_rest():
    def thin(part, hm='warn', n=30, safety=None):
        """an emergency sale in a thin book: every piece of it fills only `part` of what it asked for"""
        w = W(own=.01, hm=hm, safety=safety).step(6); rc = w.x._receive
        def receive(t, a):
            if a['tif'] != 'IOC' or a['side'] != 'SELL': return rc(t, a)
            f0 = w.x._fill; w.x._fill = lambda o, z, px, record=True: f0(o, round(o['qty'] * part, 8), px, record)
            try: o = rc(t, a)
            finally: w.x._fill = f0
            if o['status'] in ('NEW', 'PARTIALLY_FILLED'): o['status'] = 'CANCELLED'
            return o
        w.x._receive = receive; w.b.liquidate(BUTTON); w.step(n); w.x._receive = rc; r = (bool(w.b.st.get('liq_pending')), w.x.btc > 0., w.gap(), w.his() == round(w.x.btc, 8), w.core()); w.b.resume('manual', 'המשך'); w.T = 0.; w.step(60); r += (w.bad(), w.heard('רשומים עכשיו כשלך')); SC.cleanup(); return r
    R = {(p, m): thin(p, m, n) for p, n in ((.9, 30), (.08, 120)) for m in ('warn', 'stop')}
    check('H9. an emergency sale in a thin book ends with a rest: less than the exchange sells, or its fifteen minutes are over. The rest is his lot, he is told so, and after a resume no difference of the balance stands', all(v == (False, True, 0., True, 0., [], True) for v in R.values()), R)
    r = thin(.9, safety=OFF); check('H9b. off: as before (the rest is in nobody\'s books)', r[2] > 0. and not r[6], r)


def h_ladder():
    R = {}
    for hm in ('stop', 'warn'):
        for lag in (0., 1., 6.):
            bad = 0
            for seed in range(3):
                w = W(own=.01, hm=hm, lots=[(.002, .998, 1.002), (.002, .997, 1.004), (.002, .996, 1.006), (.002, .995, 1.008)], seed=seed, usd=5000., budget=900.).step(40); x = w.x; SN = [(w.sim.t - 1e6, x.usd, x.btc)]; f0 = x._fill; b0 = x.balances
                def fill(o, q, px, record=True): f0(o, q, px, record); SN.append((w.sim.t, x.usd, x.btc))
                def bal(a): d = b0(a); u, c = next((u, c) for t, u, c in reversed(SN) if t <= w.sim.t - lag); d['USD']['balance'] = f'{u:.8f}'; d['BTC']['balance'] = f'{c:.8f}'; return d
                x._fill = fill; x.balances = bal
                for k in range(4): w.sim.advance(9.); w.sim.shift(20); w.sim.advance(.5); x.settle(); w.step(1, dt=.6)
                w.step(10); bad += w.heard('לא תואם לספרי הבוט') or w.gap() != 0.; G = w.b.st.get('bal_lag') or {}; SC.cleanup()
            R[(hm, lag)] = (bad, G.get('n', 0) > 0, (G.get('late', 0) > 0) == (lag > 0))
    check('H7. four take-profits fill one after another and the balance is some seconds behind the orders: no false stop, and how far it was behind is measured (st bal_lag)', all(v == (0, True, True) for v in R.values()), R)


def h_locks():
    def run(shown):
        w = W(own=0., lots=[(.002, .995, 1.05)], budget=1200.); b0 = w.x.balances
        if not shown: w.x.balances = lambda a: {c: dict(d, balanceOnHold='0.00000000') for c, d in b0(a).items()}
        w.step(60); w.x.btc -= .003; w.b.last_bal = None; r = w.b.rebase(); v = (r.get('ok'), w.gap(), w.b.st.get('lock')); SC.cleanup(); return v
    a, b = run(True), run(False); check('H8. an exchange that never shows what is locked: after five such reads nothing is concluded from it, and the books can be aligned at once', a[0] and a[2] == dict(seen=True) and b[0] and b[1] == 0. and b[2] == dict(none=5), (a, b))


# ================================================================ C. the counter of differences
def h_early():
    w = W(usd=6000.).step(8); old = w.disk(); w.sim.advance(5.); w.x.settle(); w.target(0.); o = w.out()[0]; w.sim.advance(3.); w.fill(o); w.files(old, 'cut'); h = w.b.home; w.x.hide[o['cid']] = w.sim.t + 150.; w.sim.advance(30.); w.b = w.boot(h); w.t1 = w.sim.t; w.step(4); r = w.b.rebase(); n = len(w.told); g = w.gap(); w.step(40)
    check('H10. he aligns the books right after a start, before the exchange has listed the bot\'s own fill of a moment before it: it was in that balance, so it is not booked again when it is listed, nothing waits for it and nothing is said', r.get('ok') and g == 0. and w.gap() == 0. and w.core() <= 1e-8 and not w.b._own_unb and not [t for t in w.told[n:] if o['cid'] in t[2]], (r, g, w.gap(), w.core(), w.told[n:][:6])); SC.cleanup()


def c_count():
    def run(lag, dt, press, hm='stop'):
        L = [(.0028, .999, 1.02), (.0029, .998, 1.03), (.0027, .997, 1.04)]; w = W(hm=hm, core=.04, lots=L, budget=700., vol=.02).step(40); x = w.x; x.lag_s = lag; c0 = x._receive; todo = []; n = [0]
        def rc(t, a):
            if a['cid'].startswith('blha') and a['side'] == 'SELL': a = dict(a, price=round(w.sim.mid() * 1.004, 1))
            o = c0(t, a)
            if a['cid'].startswith('blha') and a['side'] == 'SELL' and o['status'] == 'NEW': x._fill(o, round(.5 * o['qty'], 8), o['price']); todo.append((t + dt[n[0] % 3], o)); n[0] += 1
            return o
        x._receive = rc; seen = set()
        for i in range(60):
            if i < press: w.b.hv_sell_all('מכור')
            w.sim.advance(9.5)
            for z in [z for z in todo if z[0] <= w.sim.t]: x._fill(z[1], round(z[1]['qty'] - z[1]['true'], 8), z[1]['price']); todo.remove(z)
            w.step(1, .5); seen |= set(w.bad())
        SC.cleanup(); return sorted(seen)
    R = {(l, d, p): run(l, d, p) for p in (2, 3) for d in ((9., 19., 29.), (9., 9., 19.)) for l in (12., 20.)}; check('C1. "sell all" beside new orders that the exchange lists only 12 to 20 seconds late, nothing missing at any time: no stop', all(not v for v in R.values()), R)
    def clock(k, safety=None):
        """one short difference (a buy that filled between two steps), and more than five minutes later an exit that the exchange lists late beside "sell all": k seconds after it was sent"""
        w = W(hm='stop', core=.02, lots=[(.0017, .999, 1.006), (.0009, .998, 1.007), (.0019, .997, 1.008)], budget=700., vol=.02, seed=7, safety=safety).step(20); w.x.lag_s = 20.; w.target(.45); o = w.out('blco')[0]; w.fill(o); d0 = max(w.step(1, 4.).b._streak for _ in range(4)); w.step(90); seen = set(w.bad()); w.target(.2); o = w.out('blco')[0]; w.b.hv_sell_all('מכור')
        c0 = w.x._call; t = w.sim.t + k          # (every question takes .3 s, so the fill can come between the reads of one step)
        def call(name):
            w.sim.advance(.3)
            if w.sim.t >= t and o['status'] == 'NEW': w.fill(o)
            return c0(name)
        w.x._call = call
        for _ in range(12): w.step(1, 10.); seen |= set(w.bad())
        w.x.lag_s = 0.; w.step(20); r = (d0 > 0, sorted(seen), w.gap()); SC.cleanup(); return r
    K_ = (.3, 9., 10.5)
    R = {k: clock(k) for k in K_}; check('C3. a difference that closed long ago does not make the next one a stop without the second read', all(v == (True, [], 0.) for v in R.values()), R)
    w = W(hm='stop').step(40); w.x.btc -= .003; t = w.sim.t; w.step(20); h = next((a for a, k, _ in w.told if k == 'halt'), None); check('C2. bitcoin that is really gone still stops the account within a minute and a half', 'balance' in w.bad() and h is not None and h - (t - w.sim.t0) <= 90., (w.bad(), h)); SC.cleanup()


def r_cancel():
    def run(k, side='SELL', safety=None):
        """an order of the previous run rests at the exchange, the copy of the books does not have it, and the first k requests to cancel it get no answer"""
        w = W(usd=4000., safety=safety).step(8); old = w.disk(); w.sim.advance(100.); w.x.settle(); f0 = w.x._fill; w.x._fill = lambda o, q, px, record=True: None; w.target(END[side]); o = w.out()[0]; w.x._fill = f0
        d = 1. if side == 'SELL' else -1.; w.sim.shift(-d); c0 = w.x.cancel; T = []
        def cancel(cid, oid=None, *a, **kw):
            if str(cid) == o['cid']:
                T.append(w.sim.t)
                if len(T) <= k: raise w.x.CX.CexError('do_cancel_my_order: timeout', action='do_cancel_my_order', retry=True)
            return c0(cid, oid, *a, **kw)
        w.x.cancel = cancel; w.again(40., old, 'cut'); w.step(60); w.sim.shift(2 * d); w.step(200); r = (w.done('blco', side) <= o['qty'] * 1.02 + 3e-4, w.done('blco', side) > .9 * o['qty'], w.gap(), len(T) == k + 1); SC.cleanup(); return r
    R = {(k, side): run(k, side) for k in (0, 1, 9) for side in ('SELL', 'BUY')}; check('R14. the request to cancel an order of the previous run gets no answer: it is asked again until the exchange answers, and the decision goes out once', all(v == (True, True, 0., True) for v in R.values()), R)


def r_days():
    def run(off, side='SELL', mute='fail_all', safety=None):
        """an order of the core filled whole, the books do not have it; the start after it could not read the exchange, and the computer was off for `off` hours after that"""
        w = W(usd=4000., safety=safety).step(8); old = w.disk(); w.sim.advance(100.); w.x.settle(); w.target(END[side]); o = w.out()[0]
        if o['status'] == 'NEW': w.fill(o)
        w.files(old, 'cut'); w.sim.advance(120.); w.b = w.boot(w.b.home); setattr(w.x, mute, True); w.step(6); setattr(w.x, mute, False); w.again(off * 3600.); w.step(100); r = (round(w.done('blco', side) - o['qty'], 8), w.gap(), round(w.b.st['manual']['lot'], 8)); SC.cleanup(); return r
    R = {k: run(*k) for k in ((30., 'SELL'), (30., 'BUY'), (30., 'SELL', 'fail_lookups'), (100., 'SELL'))}; check('R15. the start after the power cut had no internet, and the computer was off for days: the filled order is still looked for, booked once, and not sent again', all(v == (0., 0., .02) for v in R.values()), R)


def h_twice():
    def run(side, hide1, wait, hide2, safety=None):
        """the owner trades on the site, presses align three seconds later, and trades the same amount again `wait` seconds after the first; the exchange lists each trade hide1 / hide2 seconds late"""
        w = W(own=.03, vol=.3, safety=safety).step(6); q = round(100. / w.sim.mid(), 8); t0 = w.sim.t; w.x.hide['web1'] = t0 + hide1; w.web(side, q, 'web1'); w.sim.advance(3.); k = 0
        while not w.b.rebase().get('ok') and k < 30: w.step(3); k += 1
        w.step(int(max(wait - (w.sim.t - t0), 0.) // 10)); w.x.hide['web2'] = w.sim.t + hide2; w.web(side, q, 'web2'); w.step(70); r = (w.gap(), w.bad()); SC.cleanup(); return r
    R = {k: run(*k) for k in (('BUY', 0., 20., 0.), ('BUY', 20., 100., 0.), ('SELL', 0., 60., 0.), ('SELL', 0., 200., 30.), ('BUY', 20., 100., 40.), ('SELL', 20., 100., 0.), ('SELL', 20., 100., 40.))}; check('H11. a trade on the site, "align the books", and the same trade again: each is in the books once', all(v[0] == 0. and 'balance' not in v[1] for v in R.values()), R)


S = [('filled in part', r_part), ('starts in a row', r_two), ('two sleeves', r_both), ('another rests', r_other), ('filled before', r_filled), ('beside others', r_beside), ('waits', r_waits), ('sell everything', r_liq), ('whose', r_sleeve), ('a lot', r_lot), ('whole', r_whole), ('align', h_align), ('its clock', h_clock), ('his order in the press', h_part),
     ('told again', h_warn), ('no answer', h_silent), ('found later', h_tail), ('a rest', h_rest), ('a ladder', h_ladder), ('early', h_early), ('locks', h_locks), ('the counter', c_count), ('a cancel', r_cancel), ('days off', r_days), ('twice', h_twice)]
def main(S):
    for n_, f_ in S:
        if len(sys.argv) < 2 or n_ in sys.argv[1:]: sect(n_, f_)
    print(f'\nFAILED: {len(FAILED)}' if FAILED else '\nALL PASS'); sys.exit(1 if FAILED else 0)


if __name__ == '__main__': main(S)
