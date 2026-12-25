"""V0.11 stage 2, batch S2C: the crash harness of the send path (not a test itself; tests/test_v011_s2c.py runs it).

The executor itself (livebot.LiveBot in real-money mode, its own RealVenue, _place, _send, _sync, _boot_relink and _chases) against an
in-process CEX.IO on a simulated clock. Research D8.4 (research_V0.11 b_D8_sim.make_schedule, b_D8_fix1's transit arm) proved the protocol on
a reference implementation; here the same kill schedules drive the bot's own code, so what passes is the bot's wiring and not a port.

Cex            the exchange as the bot's client sees it (the CexSpot calls RealVenue and LiveBot make). A parameter for everything D8.4 and the
               design (M8) name: the de-duplication window of a clientOrderId (0, 1 minute, 1 hour, unlimited: a repeated id after the window
               creates a second order), a transit delay of an order whose answer is lost, the 30-second window of the order's own timestamp (a
               request that arrives later is refused, as trade.cex.io/docs states), a lookup that lags (an order is not shown for a while after
               it arrived), lookups that fail, a late fill after a cancel (the record shows it up to 30 s later; late_bal: the balance too), a resting
               order that fills and is shown open for up to 30 s more (p_open_late), stale snapshots (an older record after a newer one), the owner's own orders,
               and the key's own budget (points: 200 a minute, the cost of each call as in cexapi.COST, a call waits up to 20 s for its points and is then refused).
Sim            the clock, the price path (a geometric walk) and the wall clock of livebot's module (time.time) tied to the simulated one.
Run            one kill schedule on one de-dup window: legs (buys and sells, urgent or resting) as chases of the core and the lab sleeve, 1-3
               kills at the named points of the send protocol (or at any line of the money-path functions: kill_lines), restarts after seconds,
               minutes, hours or days with a new LiveBot on the same folder. Measured on the exchange's own record: duplicate exposure of a leg
               (filled + open above its quantity), orders of the bot the books do not know (orphans), orders whose outcome the books do not know
               (unknown), the books against the exchange's BTC, legs that never finished. p_book: the booking of an event fails (a disk error or any
               exception, before or after the fill is in the books); gone: BTC of the owner's own lot that was withdrawn while the books still hold it;
               outage: every restart comes after an hour to two days.
Sale           "sell everything" (or a core sale after the exchange cancelled everything) with 3 to 20 resting orders, on the key's own budget: how long BTC that
               the exchange shows free stays unsold, and whether all of it is gone at the end."""
import os, sys, json, math, random, shutil, tempfile, copy, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
INF = float('inf')
DAY = 86400.
QSTEP = 1e-8
HOMES = []


def app_path(app=None):
    a = app or os.path.join(HERE, '..', 'app')
    if a not in sys.path: sys.path.insert(0, a)
    return a


class Killed(BaseException):
    """the process dies here (a BaseException: no 'except Exception' of the bot may hold it)"""


class WallClock:
    """livebot's module 'time' with time() on the simulated clock (RealVenue stamps quotes and limits with the wall clock); the rest is the real one"""
    def __init__(self, real, sim): self._r = real; self._s = sim
    def __getattr__(self, k): return getattr(self._r, k)
    def time(self): return self._s.t
    def sleep(self, s): self._s.advance(float(s))


class Sim:
    """the clock and the price: a geometric random walk on a 10 s grid from p0 (vol a year), spread hs each side"""
    def __init__(self, seed=0, t0=1_800_000_000., p0=50000., vol=.6, hs=1e-4, flat=False):
        self.t = float(t0); self.t0 = float(t0); self.rng = random.Random(seed); self.p = [float(p0)]; self.dt = 10.; self.s = 0. if flat else vol * math.sqrt(self.dt / (365.25 * DAY)); self.hs = hs
        self.f = 1.

    def idx(self, t): return max(int((t - self.t0) // self.dt), 0)

    def mid(self, t=None):
        i = self.idx(self.t if t is None else t)
        while len(self.p) <= i:
            self.p.append(self.p[-1] * (math.exp(self.rng.gauss(0., self.s)) if self.s else 1.) * self.f); self.f = 1.
        return self.p[i]

    def shift(self, bp):
        """the price steps bp basis points (up: positive) at the next grid point (the market moves away from an order that just rested)"""
        self.mid(); self.f *= math.exp(float(bp) * 1e-4)

    def book(self, t=None):
        m = self.mid(t); return round(m * (1 - self.hs), 1), round(m * (1 + self.hs) + .05, 1)

    def advance(self, dt): self.t += float(dt)


class _Bucket:
    def __init__(self, x=None): self.used = []; self.x = x
    def last_minute(self): return 0
    def left(self): return self.cap if self.x is None or self.x.points is None else min(200., self.x.points + (self.x.sim.t - self.x.pt_t) * 200. / 60.)      # (the key's own points, as Cex._take counts them)
    cap = tokens = 1e9


class Cex:
    """the exchange (one sub-account, BTC-USD). Amounts in the exchange's own field names and text values, as cexapi returns them."""
    KEY, SECRET, ACC = 'k' * 12, 's' * 12, 'sub1'

    def __init__(self, sim, usd=100000., btc=0., dedup_s=INF, fee=0., seed=1, stamp_window_s=30., base_min='0.0001', quote_min='10'):
        self.sim = sim; self.usd = float(usd); self.btc = float(btc); self.dedup_s = dedup_s; self.fee_ = float(fee); self.rng = random.Random(seed); self.stamp_window_s = stamp_window_s
        self.orders_ = []; self.by_cid = {}; self.pending = []; self.late = []; self.last_t = sim.t; self.calls_log = []; self.refused_late = 0; self.dups_created = 0
        self.lag_s = 0.; self.fail_lookups = False; self.fail_all = False; self.p_late = self.p_open_late = 0.; self.late_max_s = 30.; self.late_bal = False; self.next_send = []; self.stale = {}; self.hide = {}
        self.kill_send = None; self.kill_cancel = None                 # set by the harness: a callable(cid) that may raise Killed
        self.points = None; self.pt_t = sim.t; self.pt_low = INF; self.pt_wait = 0.; self.pt_refused = 0; self.sell_wait = []; self.sell_refused = 0       # the key's points (None: no budget)
        self.base_min, self.quote_min = base_min, quote_min
        # what RealVenue and LiveBot read of the client
        self.offset = 0.; self.synced_at = sim.t; self.expire_mode = 'fix'; self.secret_mode = 'raw'; self.calls = 0; self.fails = 0; self.consecutive_fails = 0; self.last_error = None; self.prv_bucket = _Bucket(self); self.pub_bucket = _Bucket()

    # ---- the client's calls
    def _take(self, name, wait=20.):
        """cexapi.Bucket.take on the simulated clock: 200 points a minute, a call that finds too few waits up to 20 s for them and is then refused (never sent)"""
        n = float(self.CX.COST.get(name.split(':')[0], 1)); end = self.sim.t + wait
        while True:
            self.points = min(200., self.points + (self.sim.t - self.pt_t) * 200. / 60.); self.pt_t = self.sim.t
            if self.points >= n: self.points -= n; self.pt_low = min(self.pt_low, self.points); return
            if self.sim.t > end: self.pt_refused += 1; raise self.CX.CexError('rate budget exhausted (the request was not sent)', action=name, retry=True, not_sent=True)
            self.sim.advance(.25); self.pt_wait += .25

    def _call(self, name):
        if self.points is not None and name != 'get_ticker': self._take(name)
        self.settle(); self.calls += 1; self.calls_log.append((self.sim.t, name))
        if self.fail_all: self.fails += 1; self.consecutive_fails += 1; self.last_error = 'timeout'; raise self.CX.CexError(f'{name}: timeout', action=name, retry=True)
        self.consecutive_fails = 0

    def has_keys(self): return True
    def sync_time(self): self.synced_at = self.sim.t; return 0.
    def pairs(self): return {'BTC-USD': dict(base='BTC', quote='USD', baseMin=self.base_min, baseMax='100', baseLotSize='0.00000001', quoteMin=self.quote_min, basePrecision='8', quotePrecision='2', pricePrecision='1')}
    def ticker(self, pair): self._call('get_ticker'); b, a = self.sim.book(); return dict(bestBid=str(b), bestAsk=str(a), last=str(round((a + b) / 2, 1)))
    def book(self, pair): b, a = self.sim.book(); return dict(bids=[[str(b), '1']], asks=[[str(a), '1']])
    def fee(self, pair): return self.fee_
    def prv(self, action, params=None): self._call(action); return {'tradingFee': {'BTC-USD': {'percent': str(self.fee_ * 100)}}} if action == 'get_my_current_fee' else {}

    def holds(self):
        hu = hb = 0.
        for o in self.orders_:
            if o['status'] not in ('NEW', 'PARTIALLY_FILLED') or o.get('stop'): continue
            rest = o['qty'] - o['true']
            if o['side'] == 'BUY': hu += rest * float(o['price'] or 0) * (1 + self.fee_)
            else: hb += rest
        return hu, hb

    def balances(self, account):
        self._call('get_my_account_status_v3'); hu, hb = self.holds(); u, c = self.usd, self.btc
        if self.late_bal:                                             # the balance is as late as the order's record: a fill that the record does not show yet is not in it either
            for t, o, q in self.late: s = 1 if o['side'] == 'BUY' else -1; c -= s * q; u += s * q * float(o['price']) + q * float(o['price']) * self.fee_
        return {'USD': dict(balance=f'{u:.8f}', balanceOnHold=f'{max(hu, 0.):.8f}'), 'BTC': dict(balance=f'{c:.8f}', balanceOnHold=f'{max(hb, 0.):.8f}')}

    def _raw(self, o, snap=None):
        x = dict(snap or o); ex = x['filled']
        return dict(clientOrderId=x['cid'], orderId=str(x['oid']), side=x['side'], orderType=x['type'], status=x['status'], requestedAmountCcy1=f"{x['qty']:.8f}", executedAmountCcy1=f'{ex:.8f}', executedAmountCcy2=f"{x['quote']:.8f}",
                    averagePrice=None if ex <= 0 else f"{x['quote'] / ex:.8f}", feeAmount=f"{x['quote'] * self.fee_:.8f}", feeCurrency='USD', price=None if x['price'] is None else str(x['price']), rejectReason=x.get('reject'),
                    expireTime=x.get('exp'), serverCreateTimestamp=str(int(x['t'] * 1000)), pair='BTC-USD')

    def _seen(self, o): return self.sim.t >= o['t'] + self.lag_s and self.sim.t >= self.hide.get(o['cid'], 0.)

    def orders(self, account, archived=False, pair=None, client_id=None, since_ms=None):
        self._call('get_my_orders:' + ('id' if client_id else 'arch' if archived else 'open'))
        if self.fail_lookups and (client_id or archived): raise self.CX.CexError('get_my_orders: timeout', action='get_my_orders', retry=True)
        out = []
        for o in self.orders_:
            if not self._seen(o): continue
            opn = o['status'] in ('NEW', 'PARTIALLY_FILLED')
            if client_id:
                if o['cid'] != client_id: continue
            elif archived:
                if opn or o['t'] * 1000 < float(since_ms or 0): continue
            elif not opn: continue
            st = self.stale.pop(o['cid'], None) if client_id else None         # one older snapshot after a newer one (a lagging replica)
            out.append(self._raw(o, st))
        return out

    def new_order(self, account, cid, side, otype, amount_base=None, amount_quote=None, price=None, tif=None, expire_ms=None, comment=None, pair='BTC-USD', extra=None):
        w0 = self.pt_wait
        try: self._call('do_my_new_order')
        except self.CX.CexError as e: self.sell_refused += side.upper() == 'SELL' and bool(getattr(e, 'not_sent', False)); raise
        if side.upper() == 'SELL': self.sell_wait.append(self.pt_wait - w0)
        a = dict(cid=cid, side=side, otype=otype, qty=float(amount_base), price=None if price is None else float(price), tif=tif, exp=expire_ms, extra=dict(extra or {}), stamp=self.sim.t + self.offset)
        how = self.next_send.pop(0) if self.next_send else 'ok'
        if how == 'lost':                                             # the request never reached the exchange
            self.fails += 1; raise self.CX.CexError('do_my_new_order: timeout', action='do_my_new_order', retry=True)
        if isinstance(how, tuple):                                    # ('late', d): the answer is lost and the request arrives d seconds after it was sent
            self.pending.append((self.sim.t + float(how[1]), a)); self.fails += 1; self.settle()
            if self.kill_send: self.kill_send(cid)
            raise self.CX.CexError('do_my_new_order: timeout', action='do_my_new_order', retry=True)
        o = self._receive(self.sim.t, a)
        if self.kill_send: self.kill_send(cid)
        if how == 'noanswer': raise self.CX.CexError('do_my_new_order: timeout', action='do_my_new_order', retry=True)
        return self._raw(o)

    def cancel(self, cid, oid=None):
        self._call('do_cancel_my_order')
        if self.kill_cancel: self.kill_cancel(cid, 'before')
        L = [o for o in self.by_cid.get(cid, ()) if self._seen(o)]
        if not L: raise self.CX.CexError('do_cancel_my_order: Order not found', http=400, action='do_cancel_my_order')
        for o in L:
            if o['status'] not in ('NEW', 'PARTIALLY_FILLED'): continue
            rest = o['qty'] - o['true']
            if rest > 1e-12 and self.p_late > 0 and self.rng.random() < self.p_late:         # part of it had filled just before the cancel; its record says so later
                q = rest * self.rng.uniform(.1, 1.) if self.rng.random() < .5 else rest
                q = round(q, 8); self._fill(o, q, float(o['price']), record=False); self.late.append((self.sim.t + self.rng.uniform(1., self.late_max_s), o, q))
            o['status'] = 'CANCELLED'
        if self.kill_cancel: self.kill_cancel(cid, 'after')
        return {}

    # ---- the matching engine
    def _fill(self, o, q, px, record=True):
        q = min(q, o['qty'] - o['true'])
        if q <= 1e-15: return
        o['true'] += q; s = 1 if o['side'] == 'BUY' else -1
        self.btc += s * q; self.usd -= s * q * px + q * px * self.fee_
        o['fills'].append((self.sim.t, q, px))
        if record: o['filled'] = round(o['filled'] + q, 12); o['quote'] += q * px
        else: o['lateq'] = o.get('lateq', 0.) + q
        if o['true'] >= o['qty'] - 1e-12: o['status'] = 'FILLED' if record else o['status']
        elif o['status'] == 'NEW': o['status'] = 'PARTIALLY_FILLED'

    def _receive(self, t, a):
        """do_my_new_order reaching the exchange at time t: the order's own timestamp may be at most stamp_window_s old"""
        if self.stamp_window_s is not None and abs(t - a['stamp']) > self.stamp_window_s:
            self.refused_late += 1; return dict(cid=a['cid'], oid='NONE', side=a['side'], type=a['otype'], status='REJECTED', qty=a['qty'], true=0., filled=0., quote=0., price=a['price'], t=t, reject='timestamp', fills=[])
        L = self.by_cid.get(a['cid']) or []
        if L and t - L[0]['t'] <= self.dedup_s: return L[0]
        if L: self.dups_created += 1
        o = dict(cid=a['cid'], oid=len(self.orders_) + 1, side=a['side'], type=a['otype'], status='NEW', qty=a['qty'], true=0., filled=0., quote=0., price=a['price'], tif=a['tif'], exp=a['exp'], t=t, reject=None, stop=(a['extra'] or {}).get('stopPrice'), fills=[], how=a.get('how'))
        b, k = self.sim.book(t); hu, hb = self.holds(); p = a['price'] or k
        if a['side'] == 'BUY' and a['qty'] * p * (1 + self.fee_) > self.usd - hu + 1e-6: o.update(status='REJECTED', reject='Insufficient funds')
        elif a['side'] == 'SELL' and not o['stop'] and a['qty'] > self.btc - hb + 1e-12: o.update(status='REJECTED', reject='Insufficient funds')
        elif a['qty'] < float(self.base_min) - 1e-12 or a['qty'] * p < float(self.quote_min) - 1e-9: o.update(status='REJECTED', reject='minOrderAmount')
        elif (a['extra'] or {}).get('postOnly') and ((a['side'] == 'BUY' and p >= k) or (a['side'] == 'SELL' and p <= b)): o.update(status='REJECTED', reject='post-only order would take liquidity')
        self.orders_.append(o); self.by_cid.setdefault(a['cid'], []).append(o)
        if o['status'] == 'NEW' and not o['stop']:
            if a['side'] == 'BUY' and (a['price'] is None or a['price'] >= k): self._fill(o, o['qty'], k)
            elif a['side'] == 'SELL' and (a['price'] is None or a['price'] <= b): self._fill(o, o['qty'], b)
            elif a['tif'] == 'IOC': o['status'] = 'CANCELLED'
        return o

    def settle(self):
        """the exchange brought to the clock: requests that arrive now, resting orders the price reached, expiries, late records"""
        t = self.sim.t
        due = sorted((x for x in self.pending if x[0] <= t), key=lambda x: x[0]); self.pending = [x for x in self.pending if x[0] > t]
        for ta, a in due: self._receive(ta, dict(a, how='late'))
        live = [o for o in self.orders_ if o['status'] in ('NEW', 'PARTIALLY_FILLED') and o['price'] is not None and not o.get('stop')]
        if live and t > self.last_t:
            i0, i1 = self.sim.idx(self.last_t) + 1, self.sim.idx(t); self.sim.mid(t); seg = self.sim.p[i0:i1 + 1]
            if len(seg) > 20000: seg = seg[:20000]
            for o in live:
                k0 = max(self.sim.idx(o['t']) + 1 - i0, 0); xs = seg[k0:]
                if not xs: continue
                if (o['side'] == 'BUY' and min(xs) * (1 + self.sim.hs) <= o['price']) or (o['side'] == 'SELL' and max(xs) * (1 - self.sim.hs) >= o['price']):
                    q = o['qty'] - o['true']; u = 0.
                    if q > 1e-15 and self.p_open_late > 0 and self.rng.random() < self.p_open_late:          # its record says so some seconds after the price reached it
                        j = next(j for j, p in enumerate(xs) if (p * (1 + self.sim.hs) <= o['price'] if o['side'] == 'BUY' else p * (1 - self.sim.hs) >= o['price'])); u = self.sim.t0 + (i0 + k0 + j) * self.sim.dt + self.rng.uniform(1., self.late_max_s)
                    self._fill(o, q, o['price'], record=u <= t)
                    if u > t: self.late.append((u, o, q))
        for o in self.orders_:
            if o['status'] in ('NEW', 'PARTIALLY_FILLED') and o.get('exp') and t * 1000 >= float(o['exp']): o['status'] = 'EXPIRED'
        for x in [x for x in self.late if x[0] <= t]: x[1]['filled'] = round(x[1]['filled'] + x[2], 12); x[1]['quote'] += x[2] * float(x[1]['price']); x[1]['status'] = 'FILLED' if x[1]['status'] in ('NEW', 'PARTIALLY_FILLED') and x[1]['filled'] >= x[1]['qty'] - 1e-12 else x[1]['status']
        self.late = [x for x in self.late if x[0] > t]; self.last_t = t


def world(seed=0, app=None, flat=False, p0=50000., vol=.6, **cex):
    """(livebot module, Sim, Cex) with livebot's wall clock on the simulated one"""
    app_path(app); import livebot as LB, cexapi as CX
    import time as _t
    Cex.CX = CX; sim = Sim(seed, flat=flat, p0=p0, vol=vol); x = Cex(sim, seed=seed + 1, **cex)
    LB.time = WallClock(_t, sim); return LB, sim, x


def bot(LB, sim, x, home=None, cfg=None, safety=None, enforce=None, plan=None, halt_mode='warn'):
    """a LiveBot in real money on this exchange. home None: a new folder whose books hold the exchange's BTC as the core's"""
    new = home is None
    if new:
        home = tempfile.mkdtemp(prefix='s2c_'); HOMES.append(home); os.makedirs(f'{home}/state/live', exist_ok=True); os.makedirs(f'{home}/secrets', exist_ok=True)
        json.dump(dict(key=x.KEY, secret=x.SECRET, account_id=x.ACC), open(f'{home}/secrets/cex_keys.json', 'w'))
        m = sim.mid()
        json.dump(dict(mode='live', halt_mode=halt_mode, started_at=sim.t - 60, start_equity=x.usd + x.btc * m, start_price=m, flows_v80=True, core=dict(btc=x.btc, target=None, day=None, pending=False), fees=[x.fee_, x.fee_], saved_at=sim.t - 5),
                  open(f'{home}/state/live/state.json', 'w'))
    c = dict(poll_sec=10, sleeves=dict(core=False, bid=False, swing=False, lab=False)); c.update(cfg or {})
    if safety: c['safety'] = dict(c.get('safety') or {}, **safety)
    if enforce is not None: c['enforce'] = dict(enforce)
    b = LB.LiveBot(home, cfg=c, notify=lambda t: None, log=lambda *a: None, clock=lambda: sim.t, api_factory=lambda k, s: x)
    b.curves = None; b.halt_mode_ = halt_mode
    if plan is not None: b.set_plan(plan)
    return b


def full_plan(sim, **k):
    p = dict(t='x', px=sim.mid(), cycle_id=f'c{int(sim.t // 300)}', short=dict(window=False), parts=dict(dq='ok', risk='ok', state='ok', lessons='ok', as_of=sim.t), risk=dict(v=1, block_entries=False, why=[], size_factor=1., max_buy_usd=None, t=sim.t), dq=dict(blocked=[], ok=True))
    p.update(k); return p


def step(b, sim, dt=10., plan=None, fresh_bal=False):
    """one step of the executor dt seconds later, with a fresh plan and live price"""
    sim.advance(dt); pl = dict(full_plan(sim), **{k: v for k, v in dict(plan() if callable(plan) else (plan or b.plan or {})).items() if k not in ('px', 'parts', 'risk', 'dq', 'cycle_id')})      # the engine's plan of this bar
    b.set_plan(pl); b.px_live = (sim.mid(), sim.t)
    if fresh_bal: b._bal_t = 0
    b.step()


# ====================================================================================== D8.4's kill schedules on the executor
POINTS = ('before_journal', 'after_journal_before_send', 'after_send_before_ack', 'after_ack_before_fill_record', 'mid_cancel')
DELAYS = dict(seconds=(1., 59.), minutes=(60., 3599.), hours=(3600., 86399.), days=(DAY, 7 * DAY))
DEDUP = dict(w0=0., w1m=60., w1h=3600., unlimited=INF)


def make_schedule(seed):
    """D8.4's randomized schedule (b_D8_sim.make_schedule: 3-8 legs, 1-3 kills), drawn with the standard library"""
    r = random.Random(int(seed) * 7919 + 13); legs = []; nl = r.randint(3, 8)
    for i in range(nl):
        legs.append(dict(sleeve=r.choice(['core', 'lab']), side=r.choice(['buy', 'sell']), qty=r.choice([.00026, .0005, .001, .003]), kind='ioc' if r.random() < .4 else 'rest', off_bp=r.uniform(2., 80.), wait_s=r.uniform(30., 1800.)))
    kills = []
    for _ in range(r.randint(1, 3)):
        cls = r.choice(sorted(DELAYS)); lo, hi = DELAYS[cls]
        kills.append(dict(leg=r.randrange(nl), point=r.choice(POINTS), delay=r.uniform(lo, hi), cls=cls, attempt=r.randint(0, 1)))
    return dict(seed=int(seed), legs=legs, kills=kills)


class Run:
    PLAN = None

    def __init__(self, sch, dedup_s, app=None, transit=None, lag_s=0., p_late=0., p_noanswer=0., p_stale=0., p_open_late=0., enforce=None, safety=None, cfg=None, lines=False, stamp_window_s=30., keep=False, dt=10., fast=False, p_book=0., gone=0., points=False, outage=False):
        self.s = sch; self.LB, self.sim, self.x = world(sch['seed'], app=app, dedup_s=dedup_s, btc=1., usd=100000., stamp_window_s=stamp_window_s)
        self.x.lag_s = float(lag_s); self.x.p_late = float(p_late); self.x.p_open_late = float(p_open_late); self.rng = random.Random(sch['seed'] + 99); self.transit = transit; self.p_noanswer = p_noanswer; self.p_stale = p_stale; self.dt = dt
        self.kills = [dict(k, used=False, **({'delay': 3600. + k['delay'] % (2 * DAY)} if outage else {})) for k in sch['kills']]; self.leg = 0; self.leg_ch = {}; self.leg_cids = {i: set() for i in range(len(sch['legs']))}; self.attempt = {i: 0 for i in range(len(sch['legs']))}
        self.excess = 0.; self.restarts = 0; self.lines = lines; self.fast = fast; self.disk = None; self.left = None; self.enf = enforce; self.saf = safety; self.cfg = cfg; self.keep = keep; self.b = None; self.dead_t = None; self.killed_at = []
        self.x.kill_send = self._k_send; self.x.kill_cancel = self._k_cancel; self.in_place = False; self.on_disk = set()
        self.p_book = float(p_book); self.rg_book = random.Random(sch['seed'] + 4242); self.booked_bad = 0; self.wdr = float(gone)
        if points: self.x.points = 200.
        self.start(None)

    # ---- the process
    def start(self, home):
        wait_h = 1.
        c = dict(sleeves=dict(core=False, bid=False, swing=False, lab=False), chase_max_hours=wait_h, chase_minutes=15, max_orders_per_day=100000, harvest_orders_per_day=100000, poll_sec=10, adopt_external=True)
        c.update(self.cfg or {})
        self.b = b = bot(self.LB, self.sim, self.x, home=home, cfg=c, safety=dict(dict(kill_switch=False), **(self.saf or {})), enforce=self.enf)
        if home is None:
            b.st['lab']['lot'] = .5; b.st['core']['btc'] = .5
            if self.wdr and not isinstance(self, Pair): b.st['manual'].update(lot=Pair.OWN, keep=Pair.OWN); self.x.btc += Pair.OWN - self.wdr      # the owner withdrew BTC of the lot that is his own; the books still hold all of it
            b.save()
        self.note_legs(); self.hook(b)
        if self.lines: self.arm_line()
        return b

    # ---- a kill at any line: the process dies before the n-th line it runs inside the send path's own functions
    PATH = {'_place', '_send', '_sync', '_update', '_update0', '_apply_fill', '_chases', '_cancel', '_boot_relink', '_order_lookup', '_resend', '_resend_buy', '_resend_exit', '_lk_now', '_absent_note', '_preds', '_intent_add', '_intent_cid',
            '_late_home', '_late_fill', '_journal', '_journal0', '_persist', 'save', '_settle_due', '_put_back', '_new_chase', 'place', '_after_end', '_bal_split', '_bot_free', '_buy_wait', '_exit_wait', '_exit_lost_due',
            '_may_have', '_late_part', '_in_told', '_late_keep', '_just_ended', '_gone', '_gap_note', '_in_doubt', '_old_fill_unsupported', '_old_fill_set',
            '_booked', '_lk_plan', '_lk_room', '_lk_used', '_lk_skip', '_stop_step', '_waits', '_passing', '_wait_rec', '_wait_missed',
            '_liq_followup', '_liq_parts', '_liq_open', '_lk_for_exit', '_lk_exit_waits', '_lk_left', '_cash_fill', '_cash0_add', '_resend_exit', '_late_fee', 'liquidate',
            '_liq_start', '_liq_sums', '_liq_own', '_refound', '_lot_live', '_fill_waits', '_old_fill_asks', '_old_fill_left', '_exit_waits', '_exit_back', '_exit_over', '_exit_ok', '_cash_other', '_bal_back', '_take_back', '_take_back0', '_hv_unsell', '_scan_external', '_adopt', '_sale_to_own', '_hv_final',
            '_fw', '_fw_pop', '_fw_btc', '_fw_near', '_rest_of', '_fw_over', '_fw_due', '_fw_sync', '_fw_book', '_fw_flush', '_fw_drop', '_fw_booked', '_fw_gate', '_ext_unsure', '_ext_fill', '_ext_in_span', '_ext_ask', '_liq_late', '_cap_over'}

    def arm_line(self):
        k = next((k for k in self.kills if not k['used']), None); self.left = None if k is None else self.rng.randint(1, 1500); me = self
        if k is None: sys.settrace(None); return
        def local(fr, ev, arg):
            if ev == 'line' and me.left is not None and me.leg_ch:
                me.left -= 1
                if me.left <= 0:
                    me.left = None; k['used'] = True; sys.settrace(None); me.killed_at.append((fr.f_code.co_name, k['cls'])); me.kill_line = (fr.f_code.co_name, fr.f_lineno); raise Killed(k)
            return local
        def tr(fr, ev, arg): return local if fr.f_code.co_name in me.PATH and fr.f_code.co_filename.endswith('livebot.py') else None
        sys.settrace(tr)

    def hook(self, b):
        """the kill points around the executor's own functions (the bot's code is not touched)"""
        pl0, ps0, up0, sd0 = b._place, b._persist, b._update, b._send
        if self.fast:                                                     # the stand-alone run of thousands of schedules: the state file is kept in memory and written only when the process dies (what a restart reads is the same), and the page is not drawn
            def ps0(): b.st['saved_at'] = b.clock(); self.disk = json.dumps(b.st, ensure_ascii=False, default=str)
            b._publish = lambda q: None

        def place(*a, **k):
            self.in_place = True; self.journaled = False
            try: return pl0(*a, **k)
            finally: self.in_place = False

        def persist():
            if self.in_place and not self.journaled:
                self._kill('before_journal'); r = ps0(); self.journaled = True; self._kill('after_journal_before_send'); return r
            return ps0()

        def update(rec, o):
            if self.in_place and self.journaled: self._kill('after_ack_before_fill_record')
            return up0(rec, o)

        def send(order, *a, **k):
            i = self.leg_of(order); cid = order.get('cid')
            if i is not None: self.leg_cids[i].add(cid); self.attempt[i] += 1; self.now_leg = i
            if self.transit is not None and i is not None and self._will_kill('after_send_before_ack'): self.x.next_send.append(('late', self.rng.uniform(*self.transit)))
            if i is not None and self.s['legs'][i]['kind'] == 'rest' and order.get('tif') != 'IOC': self.sim.shift(self.s['legs'][i]['off_bp'] * (1 if order.get('side') == 'buy' else -1))      # D8.4's resting limit off the touch
            if self.x.next_send: pass
            elif self.p_noanswer and self.rng.random() < self.p_noanswer: self.x.next_send.append(self.rng.choice(['noanswer', 'lost', ('late', self.rng.uniform(.5, 29.))]))
            return sd0(order, *a, **k)
        b._place = place; b._persist = persist; b._update = update; b._send = send
        if self.p_book:
            af0 = b._apply_fill

            def apply_fill(*a, **k):                                      # the booking of an event fails: before anything is written, or with a part of it in the books
                bad = self.p_book and self.rg_book.random() < self.p_book; first = bad and self.rg_book.random() < .5
                if first: self.booked_bad += 1; raise RuntimeError('injected: the booking failed')
                r = af0(*a, **k)
                if bad: self.booked_bad += 1; raise OSError(28, 'injected: the disk is full')
                return r
            b._apply_fill = apply_fill
        if self.fast: ps0()

    def leg_of(self, order):
        rec = self.b.st['orders'].get(order.get('cid')) or {}
        return next((i for i, k in self.leg_ch.items() if k == rec.get('chase')), None)

    def _due(self, point):
        i = getattr(self, 'now_leg', self.leg)
        return next((k for k in self.kills if not k['used'] and k['leg'] == i and k['point'] == point and k['attempt'] == min(max(self.attempt.get(i, 1) - (0 if point in ('before_journal', 'after_journal_before_send') else 1), 0), 1)), None)

    def _will_kill(self, point): return self._due(point) is not None

    def _kill(self, point):
        if self.lines: return
        self.now_leg = self.leg; k = self._due(point)
        if k is not None: k['used'] = True; self.killed_at.append((point, k['cls'])); raise Killed(k)

    def _k_send(self, cid): self._kill('after_send_before_ack')
    def _k_cancel(self, cid, when):
        if when == 'after': self._kill('mid_cancel')

    # ---- the exchange's own record of a leg
    def audit(self):
        for i, L in enumerate(self.s['legs']):
            tot = 0.
            for c in self.leg_cids[i]:
                for o in self.x.by_cid.get(c, ()): tot += o['true'] + (o['qty'] - o['true'] if o['status'] in ('NEW', 'PARTIALLY_FILLED') else 0.)
            if L['side'] == 'buy': self.excess = max(self.excess, tot - L['qty'])
            else: self.sell_excess = max(getattr(self, 'sell_excess', 0.), tot - L['qty'])

    def one(self, dt=None):
        step(self.b, self.sim, dt=self.dt if dt is None else dt, plan=self.PLAN); self.note_legs(); self.x.settle(); self.audit()
        if self.p_stale and self.rng.random() < self.p_stale:                    # one older snapshot of a random order of the bot comes back at its next lookup
            o = self.rng.choice(self.x.orders_) if self.x.orders_ else None
            if o is not None and o['filled'] > 0: self.x.stale[o['cid']] = dict(o, status='NEW', filled=0., quote=0.)

    def leg_open(self, i):
        """the leg still has its chase in the books of the process that runs now"""
        return self.leg_ch.get(i) in self.b.st['chases']

    def note_legs(self):
        """the chases with an order in books that a restart reads (just loaded, or saved at the end of a step): the executor forgets an order three days
        after it was sent, and such a leg is not one that never began"""
        self.on_disk |= {(r or {}).get('chase') for r in self.b.st['orders'].values()}

    def leg_sent(self, i): return self.leg_ch.get(i) in self.on_disk

    def run(self, max_steps=6000):
        legs = self.s['legs']; n = 0
        while self.leg < len(legs) and n < max_steps:
            i = self.leg; L = legs[i]
            try:
                if i not in self.leg_ch:
                    self.b.cfg['chase_max_hours'] = L['wait_s'] / 3600.
                    k = self.b._new_chase(L['sleeve'], L['side'], L['qty'], urgent=L['kind'] == 'ioc'); self.leg_ch[i] = k
                while self.leg_open(i) and n < max_steps:
                    n += 1; self.one()
                # the decision is behind it: what the sleeve does when the chase died before its first write (nothing was ever sent) is to decide again
                if not self.leg_open(i): self.leg += 1
            except Killed as k:
                k = k.args[0]; n += 1; self.restarts += 1; home = self.b.home; self.in_place = False; sys.settrace(None)
                if self.fast: open(f'{self.b.dir}/state.json', 'w', encoding='utf-8').write(self.disk)
                self.sim.advance(k['delay']); self.x.settle(); self.audit()
                self.start(home); self.b.cfg['chase_max_hours'] = L['wait_s'] / 3600.
                if not self.leg_open(i) and not self.leg_sent(i): self.leg_ch.pop(i, None)
        self.settle_all(); return self.result(n)

    def settle_all(self):
        """everything in flight settles, then the last reads (two hours and a day of steps, as D8.4's final read)"""
        self.p_book = 0.                                                  # the last reads have no booking fault: what they find must be booked
        try:
            if self.lines: sys.settrace(None)
            for dt in [10.] * 30 + [60.] * 30 + [600.] * 12 + [3600.] * 4 + [21600.] * 4: self.one(dt)
        except Killed: pass
        finally: sys.settrace(None)

    def result(self, n):
        x, b = self.x, self.b; st = b.st['orders']; known = set(st); arch = set()
        try: arch = {json.loads(l)['cid'] for l in open(f'{b.dir}/orders_archive.jsonl', encoding='utf-8')}
        except OSError: pass
        orphans = [o['cid'] for o in x.orders_ if o['cid'] not in known and o['cid'] not in arch and o['cid'] not in getattr(self, 'gone', ()) and self.sim.t - o['t'] < 3 * DAY and o['status'] != 'REJECTED']
        unknown = [c for c, r in st.items() if not r.get('absent') and ((not r.get('final') and r.get('status') in ('sent', 'unknown')) or r.get('status') == 'lost' or r.get('lost'))]
        books = b._books_btc() - (float(b.st['manual'].get('lot') or 0.) - Pair.OWN + self.wdr if self.wdr else 0.); done = self.leg >= len(self.s['legs'])
        r = dict(seed=self.s['seed'], dup=self.excess > 1e-7, dup_excess=round(self.excess, 8), sell_excess=round(max(getattr(self, 'sell_excess', 0.), getattr(self, 'over', 0.)), 8), orphans=orphans, unknown=unknown, books=round(books, 8), btc=round(x.btc, 8),
                 gap=round(x.btc - books, 8), restarts=self.restarts, kills=self.killed_at, done=done, steps=n, venue_dups=x.dups_created, open_left=[o['cid'] for o in x.orders_ if o['status'] in ('NEW', 'PARTIALLY_FILLED')])
        if self.booked_bad: r['book_faults'] = self.booked_bad
        if x.points is not None: r.update(exit_wait=round(max(x.sell_wait, default=0.), 2), exit_refused=x.sell_refused, points_low=round(x.pt_low, 1), points_wait=round(x.pt_wait, 1), calls=x.calls)
        if not self.keep: shutil.rmtree(b.home, ignore_errors=True)
        return r


# ====================================================================================== the executor's own flows (core, harvest, range buy, swing)
def twin(t, day, sim, **k):
    d = dict(value=1000., capital=1000., start='2027-01-01', core_target=t, v7_target=t, decision_day=day, v7_day=day, gate=True, cons_scale=.8, bid=dict(state=0), cash=500., btc=.01, actions=[]); d.update(k); return d


def ladder(b, sim, budget=200., lots=()):
    """the harvest in real money with this budget (as set_harvest leaves it), and any open lots"""
    import harvest as HV
    L = HV.Ladder(cash=budget, fee=0.); L.mark(sim.mid()); R = dict(L.dump(), budget_in=budget, started=sim.t, peak=budget)
    b.st['harvest'] = dict(b._hv(), mode='real', budget=budget, confirmed=True, real=R, max_loss_pct=50.)
    for q, ent, tp in lots: R['seq'] = int(R.get('seq') or 0) + 1; R['lots'].append(dict(id=R['seq'], t=sim.t, q=q, ent=ent, lv=ent, tp=tp, amt=q * ent, vol=.02)); R['cash'] -= q * ent


HV_PLAN = dict(vol=.03, k=1., m=1.2, widen=1., gate=True)


def native(hm='warn', app=None, enforce=None, safety=None, faults=False, seed=11, envelope=False, cfg=None):
    """four compressed days of the executor's own sleeves on the fake exchange: core decisions up and down, a harvest ladder with lots and re-prices, a range buy
    window, a stale plan, a price pause, BTC taken out at the end (a balance mismatch); faults: answers that never came, requests that never arrived,
    a lagging lookup. Returns what the exchange saw, each with its time (every order and every cancel), and the books and halts at the end."""
    LB, sim, x = world(seed, app=app, usd=1000., btc=.0008, vol=1.6); os.environ['BOT_HALT_MODE'] = hm
    b = bot(LB, sim, x, cfg=dict(dict(sleeves=dict(core=True, bid=True, swing=False, lab=False), chase_max_hours=.5, chase_minutes=5, reprice_minutes=5, halt_mode=hm), **(cfg or {})), safety=dict(safety or {}), enforce=enforce, halt_mode=hm)
    b.st['core'].update(btc=0.); m0 = sim.mid(); ladder(b, sim, lots=[(.0004, m0, m0 * 1.012), (.0004, m0 * .99, m0 * 1.03)]); T0 = sim.t; seen = []; st0 = dict(k=0)
    cancels = []; c0 = x.cancel
    def cancel(cid, oid=None): cancels.append((round(sim.t - T0, 1), next((o['side'] + ':' + str(o['qty']) for o in x.by_cid.get(cid, ())), '?'))); return c0(cid, oid)
    x.cancel = cancel; day = lambda k: f'2027-01-{15 + k:02d}'
    def plan(tg, k, bid=None):
        def f():
            p = full_plan(sim, twin=twin(tg, day(k), sim, bid=bid or dict(state=0)), harvest=dict(HV_PLAN))
            if envelope: p['envelope'] = dict(v=1, mode='shadow', t=sim.t, target=tg, F=tg, v7=tg, accepted=[], codes=[], sleeves=dict(harvest=dict(ok=True, route='harvest_real', why=None)))
            return p
        return f
    def go(n, dt, pl):
        for _ in range(n): step(b, sim, dt=dt, plan=pl)
    if faults: x.next_send = ['noanswer', 'lost', 'ok', ('late', 12.), 'ok', 'lost']; x.lag_s = 25.
    go(60, 10., plan(.5, 0)); go(30, 120., plan(.5, 0))
    w = time_txt(sim.t); go(20, 10., plan(.5, 0, dict(state=1, placed=w, level=sim.mid() * .997, notional=200., hold_days=1))); go(40, 300., plan(.5, 0, dict(state=1, placed=w, level=sim.mid() * .997, notional=200., hold_days=1)))
    if faults: x.next_send = ['lost', 'noanswer', 'lost', 'ok']
    sim.advance(3 * 3600); go(60, 10., plan(.25, 1)); go(20, 120., plan(.25, 1))
    keep = b.plan; [(sim.advance(60.), setattr(b, 'px_live', (sim.mid(), sim.t)), b.step()) for _ in range(20)]          # no new plan for 20 minutes
    go(20, 60., plan(.25, 1)); b.px_live = (sim.mid() * 1.05, sim.t); b.step(); go(10, 30., plan(.75, 2)); go(40, 120., plan(.75, 2))
    if faults: x.fail_lookups = True; x.next_send = ['lost']; go(20, 10., plan(1., 3)); x.fail_lookups = False
    go(60, 10., plan(1., 3)); go(30, 120., plan(1., 3)); go(60, 10., plan(0., 4)); go(20, 120., plan(0., 4))
    go(40, 10., plan(.5, 5)); x.btc = max(x.btc - .002, 0.); go(30, 60., plan(.5, 5)); go(20, 60., plan(.1, 6))
    b._hv(); st = b.st
    out = dict(orders=[(round(o['t'] - T0, 1), o['side'], o['type'], round(o['qty'], 8), o['price'], o['tif'], bool(o.get('exp')), round(o['true'], 8), o['status']) for o in x.orders_], cancels=cancels,
               usd=round(x.usd, 4), btc=round(x.btc, 8), core=round(float(st['core']['btc']), 8), pending=bool(st['core'].get('pending')), target=st['core'].get('target'), bid=(st['bid'].get('state'), round(float(st['bid'].get('lot') or 0.), 8)),
               hv=[(l['id'], round(l['q'], 8), round(l['tp'], 2)) for l in (st['harvest'].get('real') or {}).get('lots') or []], hv_cash=round(float((st['harvest'].get('real') or {}).get('cash') or 0.), 4),
               halts=sorted((h['kind'], bool(h.get('entry_only'))) for h in st['halts']), warns=sorted(k for k in (st.get('warnings') or {})) if isinstance(st.get('warnings'), dict) else None, pauses=sorted(st['pauses']),
               journal=[r for r in journal_rows(b)])
    return out, b, x


def time_txt(t):
    import time as _t
    return _t.strftime('%Y-%m-%d %H:%M', _t.gmtime(t))


def journal_rows(b):
    import csv
    try: return [[r['t'], r['kind'], r['sleeve'], r['side'], r['qty'], r['price'], r['usd'], r['fee']] for r in csv.DictReader(open(f'{b.dir}/journal.csv', encoding='utf-8'))]
    except OSError: return []


def cleanup():
    for h in HOMES: shutil.rmtree(h, ignore_errors=True)
    del HOMES[:]


class Pair(Run):
    """the same schedules with the core and the lab at work at the same time: the next leg begins as soon as its own sleeve is free (Run waits for the leg
    before it), and 0.2 BTC of the owner's own lies in the same account"""
    OWN = .2

    def run(self, max_steps=6000):
        legs = self.s['legs']; n = 0; nxt = 0; act = {}; b = self.b; self.x.btc += self.OWN - self.wdr; b.st['manual'].update(lot=self.OWN, keep=self.OWN); b.save()
        if self.fast: self.disk = json.dumps(b.st, default=str)
        while (nxt < len(legs) or act) and n < max_steps:
            try:
                while nxt < len(legs) and legs[nxt]['sleeve'] not in act:
                    L = legs[nxt]; self.b.cfg['chase_max_hours'] = L['wait_s'] / 3600.
                    if nxt not in self.leg_ch: self.leg_ch[nxt] = self.b._new_chase(L['sleeve'], L['side'], L['qty'], urgent=L['kind'] == 'ioc')
                    act[L['sleeve']] = nxt; self.leg = nxt; nxt += 1
                n += 1; self.one()
                for sl, i in list(act.items()):
                    if not self.leg_open(i): del act[sl]
            except Killed as k:
                k = k.args[0]; n += 1; self.restarts += 1; home = self.b.home; self.in_place = False; sys.settrace(None)
                if self.fast: open(f'{self.b.dir}/state.json', 'w', encoding='utf-8').write(self.disk)
                self.sim.advance(k['delay']); self.x.settle(); self.audit(); self.start(home)
                for sl, i in list(act.items()):
                    if not self.leg_open(i) and not self.leg_sent(i): self.leg_ch.pop(i, None); del act[sl]; nxt = min(nxt, i)
        self.leg = len(legs) if nxt >= len(legs) and not act else 0
        self.settle_all(); return self.result(n)


class Trio(Pair):
    """...and the harvest's ladder between them: three lots with their resting sales and its resting buy, on a market that moves enough to fill them. over: BTC it had on
    offer beyond what it owned"""
    LOTS, LOT, MOVE, PLAN = 3, .0008, 6., dict(harvest=HV_PLAN)

    def start(self, home):
        b = super().start(home)
        if home is None:
            self.sim.s *= self.MOVE; m = self.sim.mid(); ladder(b, self.sim, budget=400., lots=[(self.LOT, m, m * (1.004 + .004 * i)) for i in range(self.LOTS)]); self.x.btc += self.LOT * self.LOTS; self.over = 0.; b.save()
        return b

    def audit(self):
        super().audit(); H = [o for o in self.x.orders_ if o['cid'][2:4] == 'ha']; own = self.LOT * self.LOTS + sum(o['true'] * (1 if o['side'] == 'BUY' else -1) for o in H)
        self.over = max(self.over, sum(o['qty'] - o['true'] for o in H if o['side'] == 'SELL' and o['status'] in ('NEW', 'PARTIALLY_FILLED')) - own); self.fills = sum(o['true'] > 0 for o in H)

    def settle_all(self):
        self.x.p_late = self.x.p_open_late = self.p_noanswer = self.p_stale = 0.; self.transit = None; super().settle_all()          # the ladder goes on trading in the last reads: no new fault there


class Sale:
    """the emergency sale ("sell everything") with resting orders, or (core) the core's sale on a day V7 goes to 0% in the seconds after the exchange cancelled every
    resting order, on the key's own 200 points a minute. Drawn from the seed: 3 to 20 lots with a resting sale each, BTC of the owner's own that is free at the press, how many seconds
    after it was accepted a cancel lands (0, 3, 12, 35), how long the archive does not list an ended order (0, 45), up to 12 orders that ended before and that the
    archive does not list at all (they take the lookups' share), and for one press in four a crash in the middle. held: the longest time, in steps, in which the
    exchange showed BTC free (or, core: the core's sale was not out) while the process ran; more than 2 is bad"""
    LOT = .0008

    def __init__(self, sch, dedup_s, app=None, enforce=None, safety=None, fast=False, core=False, n=None, land=None, lag=None, ended=None, crash=None):
        r = random.Random(sch['seed'] * 31 + 7); pick = lambda v, d: d if v is None else v
        self.s = sch; self.core = core; self.L = pick(n, r.randint(3, 20)); self.land = pick(land, r.choice((0., 3., 12., 35.))); self.lag = pick(lag, r.choice((0., 45.))); self.ended = pick(ended, r.randint(0, 12)); self.crash = pick(crash, None if r.random() < .75 else r.randint(1, 3)); self.wait = r.uniform(30., 300.)
        self.free = r.choice((0., .0021)); own = .02 if core else self.free; self.app = app; self.r = r
        self.LB, self.sim, self.x = world(sch['seed'], app=app, flat=r.random() < .5, btc=self.LOT * self.L + own, usd=5000., p0=70000., dedup_s=dedup_s); self.Q = []
        self.kw = dict(cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False), chase_max_hours=6., chase_minutes=600, harvest_orders_per_day=100000, max_orders_per_day=100000), safety=dict(dict(kill_switch=False), **(safety or {})), enforce=enforce); self.b = bot(self.LB, self.sim, self.x, **self.kw)
        self.b.st['core']['btc'] = own if core else 0.; self.b.st['manual'].update(lot=0. if core else self.free, keep=0. if core else self.free); ladder(self.b, self.sim, budget=2000., lots=[(self.LOT, 69000. + 10 * i, 76000. + 10 * i) for i in range(self.L)]); self.b.save(); self.T = (.9 if core else 0., 'd1')
        x = self.x; st0 = x.settle; me = self

        def settle():                                                     # a cancel lands some seconds after it was accepted, and the archive lists the order later still
            for k in [k for k in me.Q if k[0] <= me.sim.t]:
                me.Q.remove(k)
                for o in x.by_cid.get(k[1], []):
                    if o['status'] in ('NEW', 'PARTIALLY_FILLED'):
                        o['status'] = 'CANCELLED'
                        if me.lag: x.hide[k[1]] = me.sim.t + me.lag
            return st0()

        def cancel(cid, oid=None):
            x._call('do_cancel_my_order')
            if not any(k[1] == cid for k in me.Q): me.Q.append((me.sim.t + me.land, cid))
            return {}
        x.settle = settle; self.slow = cancel

    def step(self): step(self.b, self.sim, plan=dict(twin=twin(self.T[0], self.T[1], self.sim), harvest=dict(HV_PLAN)))

    def run(self):
        b, x, sim = self.b, self.x, self.sim
        for _ in range(30): self.step()
        ids = [(b._place('lab', 'buy', .0005, 40000. - i, 'Limit', 'GTC') or {}).get('cid') for i in range(self.ended)]; ids = [c for c in ids if c]; self.step()
        for c in ids: x.by_cid[c][0]['status'] = 'CANCELLED'
        self.step()
        for c in ids: x.hide[c] = sim.t + 7200.
        for _ in range(4): self.step()
        self.rest = [o for o in x.orders_ if o['status'] == 'NEW']; x.points = 200.; x.pt_t = sim.t; n0 = len(x.orders_); t0 = sim.t; held = run_ = 0; restarts = 0; at = None; low = 0.; btc0 = float(b.st['core']['btc'])
        if self.core:
            for o in self.rest: o['status'] = 'CANCELLED'
            self.T = (0., 'd2')
        else: x.cancel = self.slow; b.liquidate('מכור הכול')
        for i in range(90):
            if self.crash == i:
                restarts += 1; sim.advance(self.wait); self.b = b = bot(self.LB, sim, x, home=b.home, **self.kw); run_ = 0
            fr = x.btc - x.holds()[1] if not self.core else btc0 - sum(o['qty'] for o in x.orders_[n0:] if o['side'] == 'SELL' and o['cid'].startswith('blco')); run_ = run_ + 1 if fr >= .00015 else 0
            self.step(); x.settle(); held = max(held, run_); low = min(low, x.btc)
            out = x.btc < 1e-6 if not self.core else btc0 - sum(o['qty'] for o in x.orders_[n0:] if o['side'] == 'SELL' and o['cid'].startswith('blco')) < 1e-8
            if at is None and out: at = round(sim.t - t0)
        books = b._books_btc()
        res = dict(seed=self.s['seed'], dup=False, dup_excess=0., sell_excess=round(max(-low, 0.), 8), orphans=[o['cid'] for o in x.orders_ if o['cid'] not in b.st['orders'] and o['status'] != 'REJECTED'], unknown=[], books=round(books, 8), btc=round(x.btc, 8), gap=round(x.btc - books, 8), restarts=restarts,
                   kills=[('sale', 'minutes')] * restarts, done=at is not None and held <= 2, steps=125, held=held, at=at, n=len(self.rest), land=self.land, lag=self.lag, ended=self.ended, free=self.free, sales=[(round(o['t'] - t0), round(o['true'], 8)) for o in x.orders_[n0:] if o['side'] == 'SELL'], exit_wait=round(max(x.sell_wait, default=0.), 2), exit_refused=x.sell_refused, points_low=round(x.pt_low, 1))
        shutil.rmtree(b.home, ignore_errors=True); return res


class Hand:
    """V0.11 last checks: a sale of the bot whose answer is lost meets the owner's own trades on the site. Drawn from the seed: whose sale it is (the core's by V7's target,
    the lab's, a harvest lot's) and its size (above V7's band of 2%); whether it reached the exchange (it never arrived, it filled and nobody was told, it arrived some seconds later) and whether the
    second try is lost too; one to three trades by hand of random size (four in ten exactly the sale's, one in five a buy) from two minutes before it
    to 25 minutes after it; how long the archive does not list the bot's order (0 to 50 minutes) and the hand trades (0 to 40 minutes each); resting orders of
    the harvest beside it whose fills are shown up to 30 s late; dollars put in or taken out; for one in five the bot is off for 5 to 40 minutes.
    Judged at the end, when the exchange lists everything: the books are the exchange's (gap), and the exit took place, or the owner was told (done).
    sell_excess: BTC the bot sold beyond its own without a message that says so. band: dollars that came in while the exit was half done make the core decide again, and V7's own band of 2% keeps what is
    left of it (an older rule, the page says so): counted, not bad. BTC taken out together with dollars of the same worth put in cannot be told
    from the sale (a stated limit): not drawn here"""
    OWN = 1.

    def __init__(self, sch, dedup_s, app=None, enforce=None, safety=None, fast=False, **pin):
        r = random.Random(sch['seed'] * 37 + 11); D = lambda k, v: pin.get(k, v)
        self.s = sch; self.app = app; self.fast = fast; self.sl = D('sleeve', r.choice(('core', 'lab', 'harvest'))); self.q = D('qty', round(r.uniform(.004, .02) if self.sl == 'harvest' else r.uniform(.03, .2), 8)); self.how = D('how', r.choices(('lost', 'noanswer', 'late'), (.65, .25, .1))[0]); self.late = r.uniform(1., 29.)
        self.two = D('two', r.random() < .2); self.now = D('now', r.random() < .75); self.hide = D('hide', r.choice((0., r.uniform(60., 3000.)))); self.own_usd = D('own_usd', r.choice((0., 0., 0., 0., 300., -300., 4000.))); self.ut = r.uniform(0., 600.); n = r.choice((1, 1, 1, 2, 3)); H = []
        for _ in range(n):
            sz = self.q if r.random() < .4 else round(self.q * r.choice((r.uniform(.05, 1.), r.uniform(.05, 1.), r.uniform(1., 1.6))), 8); H.append((r.choice((r.uniform(0., 130.), r.uniform(0., 130.), r.uniform(0., 130.), r.uniform(0., 600.), r.uniform(-120., 1500.))), 'BUY' if r.random() < .2 else 'SELL', sz, r.choice((0., r.uniform(30., 900.), r.uniform(900., 2400.), r.uniform(900., 2400.), r.uniform(900., 2400.)))))
        self.hand = sorted(D('hand', H)); self.beside = D('beside', r.random() < .35); self.off = D('off', (r.uniform(20., 1500.), r.uniform(300., 2400.)) if r.random() < .2 else None); base = self.q if self.sl != 'harvest' else 0.
        self.LB, self.sim, self.x = world(sch['seed'], app=app, flat=False, btc=base + self.OWN, usd=100000., dedup_s=dedup_s); x, sim = self.x, self.sim; x.p_open_late = 1. if self.beside else 0.
        self.kw = dict(cfg=dict(sleeves=dict(core=self.sl == 'core', bid=False, swing=False, lab=False), chase_max_hours=1., chase_minutes=15, harvest_orders_per_day=100000, max_orders_per_day=100000), safety=dict(dict(kill_switch=False), **(safety or {})), enforce=enforce)
        self.b = b = bot(self.LB, sim, x, **self.kw); b.st['core']['btc'] = base if self.sl == 'core' else 0.; b.st['lab']['lot'] = base if self.sl == 'lab' else 0.; b.st['manual'].update(lot=self.OWN, keep=self.OWN); m = sim.mid(); L = []
        if self.sl == 'harvest': L.append((self.q, m * .99, m * (1.2 if self.now else 1.004)))
        if self.beside: L += [(round(r.uniform(.003, .01), 8), m * .99, m * (1.0015 + .001 * i)) for i in range(3)]
        if L: ladder(b, sim, budget=20000., lots=L); x.btc += sum(l[0] for l in L)
        self.T = (.99, 'd1') if self.sl == 'core' else None
        if self.sl == 'core': x.usd = 5.                                  # (the core is full: it does not buy; what the owner buys on the site is the core's, _adopt_manual)
        b.save(); self.sent = 0; self.hook()

    def hook(self):
        """the answer of the first sale of this exit is lost (and of the second one, two)"""
        b = self.b; sd0 = b._send; self.persist = b._persist
        if self.fast: b._persist = lambda: None; b._publish = lambda q: None          # (thousands of schedules: the state file is written only when the bot goes off, the page is not drawn)

        def send(order, *a, **k):
            rec = b.st['orders'].get(order.get('cid')) or {}
            if self.armed and rec.get('sleeve') == self.sl and rec.get('side') == 'sell' and (self.sl != 'harvest' or rec.get('hv_lot') == 1) and self.sent < (2 if self.two else 1):
                self.sent += 1; self.x.next_send.append((('late', self.late) if self.how == 'late' else self.how) if self.sent == 1 else 'lost')
                r = None
                try: return sd0(order, *a, **k)
                finally:
                    if self.hide: self.x.hide[order.get('cid')] = self.sim.t + self.hide
            return sd0(order, *a, **k)
        b._send = send
    armed = False

    def step(self, dt=10.):
        P = {}
        if self.T: P['twin'] = twin(self.T[0], self.T[1], self.sim)
        if self.sl == 'harvest' or self.beside: P['harvest'] = dict(HV_PLAN)
        step(self.b, self.sim, dt=dt, plan=P)

    def trade(self, side, q, hide):
        """the owner trades by hand on the site, at the market"""
        x, sim = self.x, self.sim; x.settle(); cid = f'web{len(x.orders_)}_{int(sim.t)}'
        if hide: x.hide[cid] = sim.t + hide
        x._receive(sim.t, dict(cid=cid, side=side, otype='Market', qty=q, price=None, tif='IOC', exp=None, extra={}, stamp=sim.t))

    def run(self):
        x, sim = self.x, self.sim; H = list(self.hand); restarts = 0; pre = max(130., -min(h[0] for h in H) if H else 0.) if H else 130.; t1 = sim.t + pre; usd = self.own_usd; off = self.off
        n0 = None; said = []; grab = lambda: said.extend(str(e.get('text')) for e in self.b.st['events'] if str(e.get('text')) not in said)

        def hands():
            nonlocal usd
            while H and sim.t + 10. >= t1 + H[0][0]: h = H.pop(0); sim.advance(max(t1 + h[0] - sim.t, 0.)); self.trade(h[1], h[2], h[3])
            if usd and sim.t >= t1 + self.ut: x.usd += usd; usd = 0.
        while sim.t < t1 - 10.: hands(); self.step()
        self.armed = True; n0 = len(x.orders_); b = self.b
        if self.sl == 'core': self.T = (0., 'd2')
        elif self.sl == 'lab': b._new_chase('lab', 'sell', self.q, urgent=self.now)
        else:
            old = [o for o in x.orders_ if o['side'] == 'SELL' and o['status'] == 'NEW' and abs(o['qty'] - self.q) < 1e-9]
            for l in b.st['harvest']['real']['lots']:
                if l['id'] != 1: continue
                if self.now: b._cancel(b.st['orders'][l['sell_cid']]); l['sell_now'] = True          # the owner's "sell now" (hv_sell_all, one lot)
                else: l['tp'] = sim.mid() * 1.0005                          # a take-profit near the price that has to rest again
            if not self.now:
                for o in old: o['status'] = 'CANCELLED'                    # (the exchange ended the one that rested)
        for i in range(240):
            hands()
            if off and sim.t >= t1 + off[0]:
                self.persist(); sim.advance(off[1]); off = None; restarts += 1; self.b = b = bot(self.LB, sim, x, home=b.home, **self.kw); self.hook()
            self.step(); grab()
        for dt in [60.] * 45 + [600.] * 8: hands(); self.step(dt); grab()
        x.p_open_late = 0.; [(self.step(20.), grab()) for _ in range(3)]          # (the records of the last fills)
        b = self.b; books = b._books_btc(); mine = lambda o: (b.st['orders'].get(o['cid']) or {}).get('sleeve') == self.sl and (self.sl != 'harvest' or (b.st['orders'].get(o['cid']) or {}).get('hv_lot') == 1) and o['side'] == 'SELL' and o['cid'].startswith('bl')
        sold = round(sum(o['true'] for o in x.orders_ if mine(o)), 8); has = lambda *w: [t for t in said if all(z in t for z in w)]
        left = dict(core=b.st['core']['btc'], lab=b.st['lab'].get('lot') or 0., harvest=sum(l['q'] for l in ((b.st.get('harvest') or {}).get('real') or {}).get('lots') or [] if l['id'] == 1))[self.sl]
        took = sold >= self.q - .00025; band = self.sl == 'core' and not took and 'קטן מהרצועה של V7' in str(b.st['core'].get('gap_why')) and left * sim.mid() < .02 * (x.usd + x.btc * sim.mid()); live = self.sl == 'harvest' and any(mine(o) and o['status'] in ('NEW', 'PARTIALLY_FILLED') for o in x.orders_) and abs(left + sold - self.q) < 1e-7          # (a lot whose sale rests at the exchange: the exit is out)
        bal = has('היתרה מראה שהיא בוצעה'); back = has('שנרשמה לפי היתרה, לא בוצעה'); warn = has('יוצאת מכירה שנייה') + has('שתי המכירות בוצעו') + has('יוצאת מכירה חוזרת'); over = max(sold - self.q - (sum(o['true'] for o in x.orders_ if o['side'] == 'BUY' and (o['cid'].startswith('blco') or o['cid'].startswith('web'))) if self.sl == 'core' else 0.), 0.); told = bool(bal) and not back
        res = dict(seed=self.s['seed'], dup=False, dup_excess=0., sell_excess=0. if over <= 1e-7 or warn else round(over, 8), over=round(over, 8), orphans=[], unknown=[], books=round(books, 8), btc=round(x.btc, 8), gap=round(x.btc - books, 8), restarts=restarts, kills=[('off', 'minutes')] * restarts, done=bool(took or live or told or band), band=band, tried=self.sent,
                   took=took, steps=313, sleeve=self.sl, q=self.q, how=self.how, sold=sold, left=round(left, 8), booked=len(bal), back=len(back), second=len(has('יוצאת מכירה שנייה')), hand=[(round(h[0]), h[1], h[2], round(h[3])) for h in self.hand], errors=len(has('נכשל')))
        shutil.rmtree(b.home, ignore_errors=True); return res
