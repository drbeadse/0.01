"""research_V0.11 batch D8, the discrete-event part: the mock CEX.IO with a simulated clock and the harnesses of D8.2 (in-flight-inclusive
exposure under concurrency, ack delays, unknown outcomes, late fills after cancel and restarts) and D8.4 (intent-derived client order ids
with lookup-before-send under kill schedules, restart delays and venue de-dup windows). No market data: synthetic price paths (a
geometric random walk) drive the fills. The guards under test are guards_ref.py (the reference implementation, PREREG section 14).

MockVenue is an in-process port of the order semantics of tests/mock_cex.py (copied to cache/botcopy/BTC_Bot_Live/tests/mock_cex.py and
hashed in its MANIFEST): do_my_new_order with a clientOrderId (a buy at or above the ask fills at the ask, a sell at or below the bid at
the bid, an IOC that does not fill is CANCELLED, a repeated clientOrderId returns the stored order), get_my_orders by clientOrderId (every
age), do_cancel_my_order, and resting orders matched against a price that moves with time. What D8 changes (D-D8-3): the HTTP mock runs on
the wall clock and de-duplicates a clientOrderId forever, so restart delays of hours and days and 40,000 schedules cannot run on it; here
the clock is simulated, the de-dup window is a parameter (a repeated clientOrderId within dedup_s of the first order returns that order;
after the window, or with dedup_s = 0, the venue creates a second order with the same id), an order reaches the venue after a transit
delay, a cancel can be followed by a late fill (the fill happened before the cancel; the order's record shows it up to 30 s later: the
gap study's E18), and there are no balance checks (the guards are tested, not the venue's funds check)."""
import os, sys, math, json, copy
sys.dont_write_bytecode = True
import numpy as np
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import guards_ref as G

INF = float('inf')


class PricePath:
    """a geometric random walk of the mid on a fixed grid (dt seconds), 60% a year, from 50,000 USD; touch = mid -+ half-spread"""
    def __init__(self, rng, horizon_s, dt=10., vol_y=.6, p0=50000., hs=2e-4):
        n = int(horizon_s // dt) + 2; s = vol_y * math.sqrt(dt / (365.25 * 86400))
        self.dt = dt; self.hs = hs; self.mid = p0 * np.exp(np.r_[0., np.cumsum(rng.normal(0., s, n - 1))])
        self.lo = self.mid; self.n = n

    def i(self, t): return min(max(int(t // self.dt), 0), self.n - 1)
    def at(self, t): return float(self.mid[self.i(t)])
    def book(self, t): m = self.at(t); return m * (1 - self.hs), m * (1 + self.hs)
    def extend(self, rng, horizon_s):
        if horizon_s <= (self.n - 2) * self.dt: return
        add = int((horizon_s - (self.n - 2) * self.dt) // self.dt) + 2; s = .6 * math.sqrt(self.dt / (365.25 * 86400))
        self.mid = np.r_[self.mid, self.mid[-1] * np.exp(np.cumsum(rng.normal(0., s, add)))]; self.n = len(self.mid)


class MockVenue:
    def __init__(self, path, dedup_s=INF, rng=None, p_late=0., late_max_s=30., btc_check=False):
        self.path = path; self.dedup_s = dedup_s; self.rng = rng; self.p_late = p_late; self.late_max_s = late_max_s; self.btc_check = btc_check
        self.orders = []; self.by_cid = defaultdict(list); self.truth = []      # truth: (t, cid, side, q, px) at the moment the fill happens
        self.late = []; self.t = 0.; self.created_dups = 0

    def _fill(self, o, q, px, t, record=True):
        q = min(q, o['qty'] - o['true_filled'])
        if q <= 1e-15: return
        o['true_filled'] += q; self.truth.append((t, o['cid'], o['side'], q, px, o['oid']))
        if record: o['filled'] += q
        if o['true_filled'] >= o['qty'] - 1e-12 and o['status'] in ('NEW', 'PARTIALLY_FILLED'): o['status'] = 'FILLED'; o['t_final'] = t
        elif o['status'] == 'NEW': o['status'] = 'PARTIALLY_FILLED'

    def receive(self, t, cid, side, qty, price=None, tif='GTC'):
        """do_my_new_order arriving at the venue at time t"""
        self.advance(t)
        L = self.by_cid.get(cid)
        if L and t - L[0]['t'] <= self.dedup_s: return L[0]
        if L: self.created_dups += 1
        o = dict(cid=cid, oid=len(self.orders), side=side, qty=float(qty), price=price, tif=tif, t=float(t), status='NEW', filled=0., true_filled=0., t_final=None)
        self.orders.append(o); self.by_cid[cid].append(o)
        if self.btc_check and side == 'sell':
            held = sum((x['true_filled'] if x['side'] == 'buy' else -x['true_filled']) for x in self.orders if x is not o)
            held -= sum(x['qty'] - x['true_filled'] for x in self.orders if x is not o and x['side'] == 'sell' and not self.is_final(x))
            if float(qty) > held + 1e-12: o['status'] = 'REJECTED'; o['t_final'] = t; self.rejected = getattr(self, 'rejected', 0) + 1; return o
        b, a = self.path.book(t)
        if side == 'buy' and (price is None or price >= a): self._fill(o, o['qty'], a, t)
        elif side == 'sell' and (price is None or price <= b): self._fill(o, o['qty'], b, t)
        elif tif == 'IOC': o['status'] = 'CANCELLED'; o['t_final'] = t
        return o

    def advance(self, t):
        """match resting orders from the last advance to t on the path's grid (a buy fills at its price when the ask reaches it); apply due
        late-fill records"""
        t = float(t)
        if t > self.t:
            live = [o for o in self.orders if o['status'] in ('NEW', 'PARTIALLY_FILLED') and o['price'] is not None]
            if live:
                i0, i1 = self.path.i(self.t) + 1, self.path.i(t)
                if i1 >= i0:
                    seg = self.path.mid[i0:i1 + 1]; ask = seg * (1 + self.path.hs); bid = seg * (1 - self.path.hs)
                    for o in live:
                        if o['t'] > t: continue
                        j0 = max(i0, self.path.i(o['t']) + 1) - i0
                        if j0 > len(seg) - 1: continue
                        if o['side'] == 'buy':
                            k = np.nonzero(ask[j0:] <= o['price'])[0]
                        else:
                            k = np.nonzero(bid[j0:] >= o['price'])[0]
                        if len(k): tf = (i0 + j0 + int(k[0])) * self.path.dt; self._fill(o, o['qty'] - o['true_filled'], o['price'], max(tf, o['t']))
            self.t = t
        due = [x for x in self.late if x[0] <= t]
        if due:
            self.late = [x for x in self.late if x[0] > t]
            for _, o, q in due: o['filled'] += q

    def cancel(self, t, cid):
        """do_cancel_my_order: every live order with this id is cancelled; with p_late an order that still had a rest is found to have
        filled part of it just before the cancel (venue truth at t), shown in its record up to late_max_s later"""
        self.advance(t)
        for o in self.by_cid.get(cid, ()):
            if o['status'] not in ('NEW', 'PARTIALLY_FILLED') or o['t'] > t: continue
            rest = o['qty'] - o['true_filled']
            if rest > 1e-12 and self.rng is not None and self.p_late > 0 and self.rng.random() < self.p_late:
                q = rest * float(self.rng.uniform(.1, 1.)); self._fill(o, q, o['price'] or self.path.at(t), t, record=False)
                self.late.append((t + float(self.rng.uniform(1., self.late_max_s)), o, q))
            o['status'] = 'CANCELLED'; o['t_final'] = t

    def lookup(self, t, cid):
        """get_my_orders by clientOrderId at time t: every order with this id the venue has received (its record as of t)"""
        self.advance(t)
        return [o for o in self.by_cid.get(cid, ()) if o['t'] <= t]

    @staticmethod
    def is_final(o): return o['status'] not in ('NEW', 'PARTIALLY_FILLED')


# ====================================================================================== D8.2: in-flight-inclusive exposure
D82 = dict(hours=12., cycle_s=10., sleeves=(('core', .001, 45.), ('sA', .0004, 20.), ('sB', .0003, 30.)), levels=4, ack_max_s=30., p_unknown=.05,
           p_unknown_received=.5, transit_max_s=1., p_late=.3, late_max_s=30., reprice_s=60., restart_mean_h=3., restart_delay=(5., 600.),
           settle_s=30., transit_s=60.)


class D82Sim:
    """One seed of the D8.2 harness. Three sleeves (core and two sleeves) hold targets that change at random times (each change a new
    decision); every cycle (10 s) a deliberately naive sender per sleeve sends a resting order at the touch for (target - the fills it has
    seen) whenever it has no order it believes live; it believes an order live only from its ack (0-30 s after sending) until it is filled
    or cancelled, never learns the fills of an order whose send got no answer (unknown outcome), drops an order at its cancel ack (a late
    fill can follow), cancels and re-sends a resting order after 60 s (a chase), and loses what it learned in the cycle a restart cut.
    Every order passes the guard first:
      mode 'inflight'    PlanCheck on guards_ref.InFlight (H14V: every order sent counts at full size until settled), the reference;
      mode 'filled'      the same check on the processed fills only (the benchmark of the note: "the same check on the filled position");
      mode 'none'        no check (for scale).
    The guard reads the status of every unsettled order by clientOrderId each cycle (a status read; the sender does not use it). Its
    in-flight record is written before the send (the write-ahead record of S0-01), so a restart keeps it; after a restart an order
    sent but not read is 'unknown' until a read resolves it.
    Truth: the venue's fills at the moment they happen (late fills at the cancel). Metrics:
      overshoot  = max over buy fills of (the sleeve's true BTC after the fill - (the sleeve's target when that order was sent + 1 lot)),
                   and the same for the account (sum over sleeves, sum of targets);
      orders exceeding plan = orders the guard let out whose size exceeded (target - true BTC - the true unfilled rest of every earlier
                   order of the sleeve that could still fill) + 1 lot when sent (buys), and the mirror for sells (below 0 or below target
                   - 1 lot).
    Pass (PREREG D8.2): overshoot <= 0 and orders exceeding plan = 0 on every seed (reference mode)."""

    def __init__(self, seed, mode='inflight', P=D82):
        self.seed = seed; self.mode = mode; self.P = P; self.rng = np.random.default_rng(seed)
        H = P['hours'] * 3600; self.H = H
        self.path = PricePath(self.rng, H + 3600, dt=1.)
        self.venue = MockVenue(self.path, dedup_s=INF, rng=self.rng, p_late=P['p_late'], late_max_s=P['late_max_s'], btc_check=True)
        self.books = G.InFlight(settle_s=P['settle_s'], transit_s=P['transit_s']); self.check = G.PlanCheck(min_round=False)
        self.sl = {n: dict(unit=u, mean_min=m) for n, u, m in P['sleeves']}
        self.plan = {}; self.target_at = {}
        self.events = []               # (t, kind, payload)
        self.sender = {n: dict(live=None, seen=0.) for n in self.sl}
        self.sent_meta = {}            # cid -> (sleeve, side, qty, t, target_at_send, decision)
        self.pending_acks = []         # (t_ack, cid)
        self.n_dec = 0; self.out = dict(overshoot=-INF, overshoot_acct=-INF, undershoot=-INF, exceed=0, exceed_sell=0, orders=0, denied=0, waits=0,
                                        restarts=0, unknown=0, late=0, cancels=0)
        # target processes and restarts drawn up front (identical across modes for one seed)
        self.tchanges = []
        for n, d in self.sl.items():
            t = 0.
            while True:
                t += float(self.rng.exponential(d['mean_min'] * 60.))
                if t >= H: break
                self.tchanges.append((t, n, int(self.rng.integers(0, P['levels']))))
        self.tchanges.sort()
        self.restarts = []; t = 0.
        while True:
            t += float(self.rng.exponential(P['restart_mean_h'] * 3600.))
            if t >= H: break
            self.restarts.append((t, float(self.rng.uniform(*P['restart_delay']))))
        self.draw = np.random.default_rng(seed + 7_000_000)       # the network's own draws (ack delays, unknowns), same sequence per mode

    def set_target(self, n, lvl, t):
        self.n_dec += 1; dec = f'{n}|{self.n_dec}'
        tg = lvl * self.sl[n]['unit']
        self.plan[n] = dict(decision=dec, target=tg, budget=None); self.target_at[n] = tg

    def guard_reads(self, t):
        for cid in self.books.to_read():
            r = self.books.orders[cid]; L = self.venue.lookup(t, cid)
            if not L:
                if self.books.absent(cid, t): pass
                continue
            o = L[0]
            if o['filled'] > r['filled'] + 1e-15: self.books.fill(cid, o['filled'] - r['filled'], t)
            if MockVenue.is_final(o):
                if r['state'] != 'final': self.books.final(cid, t, o['filled'])
                else: self.books.confirm(cid, t, o['filled'])
            elif r['state'] in ('sent', 'unknown'): self.books.acked(cid, t); r['state'] = 'acked'

    def truth_pos(self, upto_t=None):
        pos = defaultdict(float)
        for (t, cid, side, q, px, oid) in self.venue.truth:
            if upto_t is not None and t > upto_t: continue
            n = self.sent_meta[cid][0]; pos[n] += q if side == 'buy' else -q
        return pos

    def potential(self, n, t):
        """the true unfilled rest of every order of sleeve n that can still fill (sent and not final at the venue, or in transit)"""
        b = s = 0.
        for cid, m in self.sent_meta.items():
            if m[0] != n: continue
            L = [o for o in self.venue.by_cid.get(cid, ())]
            if not L:
                if m[6]: (b, s) = (b + m[2], s) if m[1] == 'buy' else (b, s + m[2])       # in transit: will arrive
                continue
            for o in L:
                if not MockVenue.is_final(o):
                    rest = o['qty'] - o['true_filled']
                    if o['side'] == 'buy': b += rest
                    else: s += rest
        return b, s

    def send(self, n, side, qty, t):
        """the sender's order through the guard to the venue"""
        P = self.P; p = self.plan.get(n)
        if p is None: return
        cid = f's{self.seed}-{n}-{len(self.sent_meta)}'
        o = dict(cid=cid, intent=f"{p['decision']}|0", decision=p['decision'], sleeve=n, side=side, qty=qty)
        b, a = self.path.book(t); px = b if side == 'buy' else a
        if self.mode != 'none':
            if self.mode == 'filled':
                f = self.books.filled[n]; r = self.check.reasons(o, self.plan, self.books, t, px, hi=f, lo=f)
                r = [x for x in r if x != 'duplicate']
                v = dict(verdict='deny' if r else 'allow')
            else:
                v = self.check.check(o, self.plan, self.books, t, px)
            if v['verdict'] != 'allow':
                if side == 'buy':
                    self.out['denied' if v['verdict'] == 'deny' else 'waits'] += 1; return
        # truth audit of "orders exceeding plan" before the order goes out
        pos = self.truth_pos(t)[n]; pb, ps = self.potential(n, t); tg = p['target']
        if side == 'buy' and qty > tg - pos - pb + G.LOT + 1e-12: self.out['exceed'] += 1
        if side == 'sell' and (qty > pos - ps + 1e-12 or qty > pos - ps - tg + G.LOT + 1e-12): self.out['exceed_sell'] += 1
        unk = self.draw.random() < P['p_unknown']; rec = (not unk) or (self.draw.random() < P['p_unknown_received'])
        ack_t = t + float(self.draw.uniform(0., P['ack_max_s'])); arr_t = t + float(self.draw.uniform(0., P['transit_max_s']))
        self.sent_meta[cid] = (n, side, qty, t, tg, p['decision'], rec)
        if self.mode != 'none': self.books.sent(o, t)        # write-ahead: recorded before the venue call
        self.out['orders'] += 1
        if rec: self.events.append((arr_t, 'arrive', (cid, side, qty, px)))
        if unk: self.out['unknown'] += 1
        else: self.pending_acks.append((ack_t, cid))
        self.sender[n]['live'] = dict(cid=cid, acked=False, t=t, side=side, qty=qty, unknown=unk)

    def run(self):
        P = self.P; t = 0.; cyc = P['cycle_s']; ti = 0; ri = 0; down_until = -1.
        for n in self.sl: self.set_target(n, 0, 0.)
        while t < self.H:
            t += cyc
            # venue arrivals due
            self.events.sort(key=lambda x: x[0]); keep = []
            for ev in self.events:
                if ev[0] <= t and ev[1] == 'arrive':
                    cid, side, qty, px = ev[2]; o = self.venue.receive(ev[0], cid, side, qty, px)
                else: keep.append(ev)
            self.events = keep
            self.venue.advance(t)
            while ti < len(self.tchanges) and self.tchanges[ti][0] <= t:
                _, n, lvl = self.tchanges[ti]; self.set_target(n, lvl, t); ti += 1
            if ri < len(self.restarts) and self.restarts[ri][0] <= t:
                down_until = t + self.restarts[ri][1]; ri += 1; self.out['restarts'] += 1
                for n in self.sender: self.sender[n]['live'] = None     # the sender forgets its live orders (its fills seen are on disk)
                self.pending_acks = []                                   # answers to the old process are lost
                for cid, r in self.books.orders.items():                  # the guard's record survives (write-ahead); unread sends are unknown
                    if r['state'] == 'sent': r['state'] = 'unknown'
            if t < down_until: continue
            # acks to the sender
            acks = [c for (ta, c) in self.pending_acks if ta <= t]; self.pending_acks = [(ta, c) for (ta, c) in self.pending_acks if ta > t]
            for c in acks:
                n = self.sent_meta[c][0]; lv = self.sender[n]['live']
                if lv and lv['cid'] == c: lv['acked'] = True
            # the guard's status reads
            if self.mode != 'none': self.guard_reads(t)
            # the naive sender
            for n, S in self.sender.items():
                lv = S['live']
                if lv and lv['acked']:
                    L = self.venue.lookup(t, lv['cid'])
                    o = L[0] if L else None
                    if o is not None:
                        S['seen'] += (o['filled'] - lv.get('seen_f', 0.)) * (1 if lv['side'] == 'buy' else -1); lv['seen_f'] = o['filled']
                        if MockVenue.is_final(o): S['live'] = None; continue
                        if t - lv['t'] >= P['reprice_s']:
                            self.venue.cancel(t, lv['cid']); self.out['cancels'] += 1; S['live'] = None     # dropped at the cancel ack
                    continue
                if lv and not lv['acked']:
                    if lv['unknown'] and t - lv['t'] > P['ack_max_s']: S['live'] = None             # no answer: the naive sender gives up on it
                    continue
                rem = self.plan[n]['target'] - S['seen']
                if abs(rem) < self.sl[n]['unit'] / 2: continue
                self.send(n, 'buy' if rem > 0 else 'sell', round(abs(rem), 8), t)
            # truth metrics after this cycle's fills
        self._metrics()
        return self.out

    def _metrics(self):
        """overshoot (D-D8-10, the fix after the registered run): at every buy fill, the sleeve's true BTC after the fill minus (the target
        in force when the sleeve's most recent buy, in send order, was sent + 1 lot). The guard's promise is exactly that: when it lets a buy
        out, everything that can still fill plus what is held stays within that buy's target + 1 lot, and no later fill can add more without
        a later buy. The registered run compared each fill with the target of its own order's send ('overshoot_own', kept below): that
        counts a legitimate state as an overshoot whenever the target was raised between two sends (an earlier, smaller target is not the
        plan any more). Account: the sum over sleeves of the positive excess, each sleeve against its own bound."""
        pos = defaultdict(float); allow = {n: None for n in self.sl}; allow_own = {n: G.LOT for n in self.sl}
        sends = sorted(((m[3], i, m) for i, (cid, m) in enumerate(self.sent_meta.items()) if m[1] == 'buy'), key=lambda x: (x[0], x[1]))
        j = 0; last_tgt = {n: None for n in self.sl}
        self.out['overshoot_own'] = -INF
        for (t, cid, side, q, px, oid) in sorted(self.venue.truth, key=lambda x: x[0]):
            while j < len(sends) and sends[j][0] <= t:
                last_tgt[sends[j][2][0]] = sends[j][2][4]; j += 1
            m = self.sent_meta[cid]; n = m[0]
            pos[n] += q if side == 'buy' else -q
            if side == 'buy':
                allow[n] = last_tgt[n] + G.LOT if last_tgt[n] is not None else m[4] + G.LOT
                allow_own[n] = m[4] + G.LOT
                self.out['overshoot'] = max(self.out['overshoot'], pos[n] - allow[n])
                self.out['overshoot_own'] = max(self.out['overshoot_own'], pos[n] - allow_own[n])
            else:
                self.out['undershoot'] = max(self.out['undershoot'], -pos[n])
            self.out['overshoot_acct'] = max(self.out['overshoot_acct'], sum(max(pos[k] - allow[k], 0.) for k in self.sl if allow[k] is not None))
        self.out['dups_created_at_venue'] = self.venue.created_dups; self.out['venue_rejects'] = getattr(self.venue, 'rejected', 0)
        for k in ('overshoot', 'overshoot_acct', 'undershoot', 'overshoot_own'):
            if self.out[k] == -INF: self.out[k] = 0. if k == 'overshoot_acct' else None


def d82_seed(args):
    seed, mode = args
    return seed, mode, D82Sim(seed, mode).run()


# ====================================================================================== D8.4: intent-derived ids, lookup-before-send, rebuild
KILL_POINTS = ('before_journal', 'after_journal_before_send', 'after_send_before_ack', 'after_ack_before_fill_record', 'mid_cancel')
DELAY_CLASSES = dict(seconds=(1., 59.), minutes=(60., 3599.), hours=(3600., 86399.), days=(86400., 7 * 86400.))
DEDUP = dict(w0=0., w1m=60., w1h=3600., unlimited=INF)


def make_schedule(seed):
    """one randomized kill schedule: 3-8 legs (sleeve, side, quantity, order type: IOC, or a resting limit that is cancelled after a wait
    and re-sent for its rest), and 1-3 kills, each at a protocol point of a chosen leg, with a restart delay drawn from the four classes"""
    r = np.random.default_rng(seed)
    nl = int(r.integers(3, 9)); legs = []
    for i in range(nl):
        kind = 'ioc' if r.random() < .4 else 'rest'
        legs.append(dict(sleeve=str(r.choice(['core', 'harvest', 'bid'])), side=str(r.choice(['buy', 'sell'])), qty=round(float(r.choice([.00026, .0005, .001, .003])), 8),
                         kind=kind, off_bp=float(r.uniform(2., 80.)), wait_s=float(r.uniform(30., 1800.)), date=f'2026-12-{(i % 28) + 1:02d}', leg=f'L{i}'))
    nk = int(r.integers(1, 4)); kills = []
    for _ in range(nk):
        cls = str(r.choice(list(DELAY_CLASSES))); lo, hi = DELAY_CLASSES[cls]
        kills.append(dict(leg=int(r.integers(0, nl)), point=str(r.choice(KILL_POINTS)), delay=float(r.uniform(lo, hi)), cls=cls, attempt=int(r.integers(0, 2))))
    return dict(seed=int(seed), legs=legs, kills=kills, path_seed=int(r.integers(0, 2**31)))


class Killed(Exception): pass


class D84Run:
    """One schedule under one de-dup window, with one send protocol:
      'ref'    guards_ref.SendProtocol: intent-derived ids unique for all time (epoch per attempt), the write-ahead journal, lookup-before-send
               before any resend, and the start-up rebuild of every open leg from the venue by clientOrderId before any new order;
      'naive'  the benchmark of the note ("current time + random ids"): a new random id for every attempt, the record written after the
               venue answers, and after a restart every leg without a recorded answer is sent again (no lookup);
      'samecid' (descriptive) intent-derived ids without the epoch and without lookup: a restart re-sends the same id and relies on the
               venue's de-duplication.
    A leg: IOC at the touch, or a resting limit off the touch that is cancelled after its wait and re-sent (a new attempt) for the rest at
    the touch as IOC. Kill points are hit when the protocol reaches them on the chosen leg and attempt; the process restarts after the
    delay (the venue keeps matching meanwhile). Metrics: duplicate exposure (any leg whose orders at the venue, open plus filled, ever
    exceed its quantity), unresolved orders after the last restart's rebuild (attempts still journaled/sent/unknown, or venue orders of
    the bot that the journal does not know: orphans), and whether every leg finished."""

    def __init__(self, sch, dedup_s, proto='ref', transit_s=60.):
        self.s = sch; self.proto = proto; self.dedup_s = dedup_s
        self.rng = np.random.default_rng(sch['path_seed'])
        self.path = PricePath(self.rng, 86400. * 2, dt=60.)
        self.venue = MockVenue(self.path, dedup_s=dedup_s)
        self.P = G.SendProtocol(transit_s=transit_s); self.transit_s = transit_s
        self.J = {}; self.disk = {}                   # J: the process's journal in memory; disk: what survived (written atomically)
        self.t = 0.; self.kills = [dict(k, used=False) for k in sch['kills']]
        self.max_excess = 0.; self.restarts = 0; self.rand = np.random.default_rng(sch['seed'] + 99)
        self.leg_cids = defaultdict(set)              # leg -> every clientOrderId the bot ever used for it (for the audit)

    def persist(self): self.disk = copy.deepcopy(self.J)

    def kill_here(self, leg_i, point, attempt):
        for k in self.kills:
            if not k['used'] and k['leg'] == leg_i and k['point'] == point and k['attempt'] == min(attempt, 1):
                k['used'] = True; raise Killed(k)

    def audit(self):
        for i, L in enumerate(self.s['legs']):
            tot = 0.
            for cid in self.leg_cids[i]:
                for o in self.venue.by_cid.get(cid, ()):
                    tot += o['true_filled'] + (o['qty'] - o['true_filled'] if not MockVenue.is_final(o) else 0.)
            self.max_excess = max(self.max_excess, tot - L['qty'])

    def clock(self, dt):
        self.t += dt; self.venue.advance(self.t); self.audit()

    def ext(self, t):
        self.path.extend(self.rng, t + 86400.)

    # ---------------- reference protocol
    def ref_attempt(self, i, lid, kind):
        L = self.s['legs'][i]; leg = self.J['legs'][lid]
        ai = len(leg['attempts'])
        self.kill_here(i, 'before_journal', ai)
        a = G.SendProtocol.next_attempt(self.J, lid, self.t); self.leg_cids[i].add(a['cid']); self.persist()
        self.kill_here(i, 'after_journal_before_send', ai)
        a['t_send'] = self.t; a['state'] = 'sent'; self.persist()          # 'sending' mark, then the call
        b, ask = self.path.book(self.t)
        if kind == 'ioc': px, tif = (ask if L['side'] == 'buy' else b), 'IOC'
        else: px, tif = (b * (1 - L['off_bp'] * 1e-4) if L['side'] == 'buy' else ask * (1 + L['off_bp'] * 1e-4)), 'GTC'
        o = self.venue.receive(self.t, a['cid'], L['side'], a['qty'], px, tif); self.audit()
        self.kill_here(i, 'after_send_before_ack', ai)
        a['state'] = 'answered'; a['ack'] = True; self.persist()           # the answer is recorded; its fills are not yet
        self.kill_here(i, 'after_ack_before_fill_record', ai)
        a['filled'] = o['filled']; a['state'] = 'final' if MockVenue.is_final(o) else 'open'
        leg['filled'] = sum(x['filled'] for x in leg['attempts'])
        if leg['filled'] >= leg['qty'] - G.QSTEP / 2: leg['done'] = True
        self.persist()
        return a, o

    def ref_resolve(self, lid):
        """lookup-before-send: every unresolved attempt of the leg read by clientOrderId; returns True when all are resolved"""
        leg = self.J['legs'][lid]; ok = True
        for a in leg['attempts']:
            if a['state'] in ('final', 'absent'): continue
            L = self.venue.lookup(self.t, a['cid'])
            f = None
            if L:
                o = L[0]; f = dict(status='final' if MockVenue.is_final(o) else 'open', filled=o['filled'])
            st = self.P.apply_lookup(self.J, lid, a, f, self.t)
            if st in ('pending', 'open'): ok = False if st == 'pending' else ok
        self.persist()
        return ok

    def ref_leg(self, i):
        L = self.s['legs'][i]; lid = f"{L['date']}|{L['sleeve']}|{L['leg']}"
        if lid not in self.J.get('legs', {}): G.SendProtocol.new_leg(self.J, lid, L['date'], L['sleeve'], L['leg'], L['side'], L['qty']); self.persist()
        leg = self.J['legs'][lid]
        while not leg['done']:
            if len(leg['attempts']) >= 50: leg['stuck'] = True; return    # never reached on this mock (an IOC at the touch fills); a guard against loops
            # every earlier attempt must be resolved before a new one (lookup-before-send); an open resting attempt is waited for and cancelled
            open_a = [a for a in leg['attempts'] if a['state'] == 'open']
            if open_a:
                a = open_a[-1]
                wait = L['wait_s'] - (self.t - (a['t_send'] or self.t))
                if wait > 0: self.ext(self.t + wait); self.clock(wait)
                a['cancel_req'] = True; self.persist()
                self.kill_here(i, 'mid_cancel', a['epoch'])
                self.venue.cancel(self.t, a['cid']); self.audit()
                self.ref_resolve(lid)
                if a['state'] == 'open': self.clock(1.); continue
                if leg['done']: break
                kind = 'ioc'
            else:
                if not self.ref_resolve(lid):
                    self.clock(self.transit_s); continue
                if leg['done']: break
                kind = L['kind'] if not leg['attempts'] else 'ioc'
            if not self.P.may_send_new(self.J):
                # some other leg has an unresolved attempt (after a restart): resolve them first
                for lid2 in list(self.J['legs']):
                    self.ref_resolve(lid2)
                if not self.P.may_send_new(self.J): self.clock(self.transit_s); continue
            a, o = self.ref_attempt(i, lid, kind)
            self.clock(1.)

    def ref_rebuild(self):
        """start-up: every leg with an unresolved attempt is looked up by clientOrderId before any new order (waiting transit_s where an
        attempt may still be in flight)"""
        for _ in range(1000):
            pend = False
            for lid in list(self.J.get('legs', {})):
                self.ref_resolve(lid)
            if self.P.may_send_new(self.J): return True
            self.clock(self.transit_s)
        return False

    # ---------------- naive protocol (benchmark)
    def naive_leg(self, i):
        L = self.s['legs'][i]; lid = f"{L['date']}|{L['sleeve']}|{L['leg']}"
        leg = self.J.setdefault('legs', {}).setdefault(lid, dict(qty=L['qty'], filled=0., done=False, attempts=[]))
        while not leg['done']:
            ai = len(leg['attempts'])
            if ai >= 20: leg['stuck'] = True; return                 # the benchmark gives up on a leg after 20 attempts (it cannot finish)
            open_a = [a for a in leg['attempts'] if a.get('state') == 'open']
            if open_a:
                a = open_a[-1]; wait = L['wait_s'] - (self.t - a['t_send'])
                if wait > 0: self.ext(self.t + wait); self.clock(wait)
                self.kill_here(i, 'mid_cancel', a['epoch'])
                self.venue.cancel(self.t, a['cid']); o = self.venue.lookup(self.t, a['cid'])[0]; a['filled'] = o['filled']; a['state'] = 'final'
                leg['filled'] = sum(x['filled'] for x in leg['attempts']); leg['done'] = leg['filled'] >= leg['qty'] - G.QSTEP / 2; self.persist()
                if leg['done']: break
                kind = 'ioc'
            else:
                kind = L['kind'] if not leg['attempts'] else 'ioc'
            self.kill_here(i, 'before_journal', ai)
            if self.proto == 'naive': cid = f"bl{int(self.t * 1000)}{int(self.rand.integers(10, 100))}"
            else: cid = G.intent_cid(L['date'], L['sleeve'], L['leg'], 0)
            self.leg_cids[i].add(cid)
            self.kill_here(i, 'after_journal_before_send', ai)
            rest = max(leg['qty'] - leg['filled'], 0.); b, ask = self.path.book(self.t)
            if kind == 'ioc': px, tif = (ask if L['side'] == 'buy' else b), 'IOC'
            else: px, tif = (b * (1 - L['off_bp'] * 1e-4) if L['side'] == 'buy' else ask * (1 + L['off_bp'] * 1e-4)), 'GTC'
            o = self.venue.receive(self.t, cid, L['side'], rest, px, tif); self.audit()
            self.kill_here(i, 'after_send_before_ack', ai)
            a = dict(cid=cid, epoch=ai, t_send=self.t, state='final' if MockVenue.is_final(o) else 'open', filled=0.); leg['attempts'].append(a); self.persist()
            self.kill_here(i, 'after_ack_before_fill_record', ai)
            a['filled'] = o['filled']; leg['filled'] = sum(x['filled'] for x in leg['attempts']); leg['done'] = leg['filled'] >= leg['qty'] - G.QSTEP / 2; self.persist()
            self.clock(1.)

    def run(self):
        legs = self.s['legs']; i = 0; guard = 0
        while i < len(legs) and guard < 200:
            guard += 1
            try:
                (self.ref_leg if self.proto == 'ref' else self.naive_leg)(i); i += 1
            except Killed as k:
                self.restarts += 1; d = k.args[0]['delay']
                self.J = copy.deepcopy(self.disk)                       # the new process starts from what reached the disk
                self.ext(self.t + d); self.clock(d)
                if self.proto == 'ref':
                    if not self.ref_rebuild(): break
                    # continue with the first leg that is not done (the journal knows it)
                    i = 0
                    while i < len(legs):
                        L = legs[i]; lid = f"{L['date']}|{L['sleeve']}|{L['leg']}"
                        lg = self.J.get('legs', {}).get(lid)
                        if lg is None or not (lg['done'] or lg.get('stuck')): break
                        i += 1
                else:
                    i = 0
                    while i < len(legs):
                        L = legs[i]; lid = f"{L['date']}|{L['sleeve']}|{L['leg']}"
                        lg = self.J.get('legs', {}).get(lid)
                        if lg is None or not (lg['done'] or lg.get('stuck')): break
                        i += 1
        # final read: let anything in flight settle, then the audit
        self.ext(self.t + 7200.); self.clock(self.transit_s)
        if self.proto == 'ref': self.ref_rebuild()
        self.audit()
        unresolved = 0
        for lid, lg in self.J.get('legs', {}).items():
            for a in lg['attempts']:
                if a.get('state') in ('journaled', 'sent', 'answered', 'unknown'): unresolved += 1
        known = {a['cid'] for lg in self.J.get('legs', {}).values() for a in lg['attempts']}
        orphans = sum(1 for o in self.venue.orders if o['cid'] not in known)
        done = all((self.J.get('legs', {}).get(f"{L['date']}|{L['sleeve']}|{L['leg']}") or {}).get('done') for L in legs)
        # a leg is complete when its quantity is filled (IOC at the touch always fills on this mock)
        return dict(dup_excess=float(self.max_excess), dup=bool(self.max_excess > G.QSTEP / 2), unresolved=int(unresolved), orphans=int(orphans), restarts=self.restarts,
                    kills_used=sum(k['used'] for k in self.kills), done=bool(done), venue_dups=self.venue.created_dups, t_end=self.t)


def d84_batch(args):
    seeds, proto = args
    out = []
    for sd in seeds:
        sch = make_schedule(sd)
        for w, ds in DEDUP.items():
            r = D84Run(sch, ds, proto).run(); r.update(seed=int(sd), window=w, proto=proto, kills=[(k['point'], k['cls']) for k in sch['kills']])
            out.append(r)
    return out


# ====================================================================================== D8.2 as a property-based state machine (hypothesis)
def d82_machine(n_examples=300, steps=60, seed=0):
    """A RuleBasedStateMachine (hypothesis 6.175.0 from cache/pylib, derandomized, no example database) on guards_ref.InFlight +
    PlanCheck and a toy venue with explicit rules: new target (a new decision), a buy or sell the sender wants (any size, through the
    guard), the venue receives an order (transit), fills part or all of an open order, cancels one (with or without a late fill that the
    record shows later), the record catches up, the guard reads every unsettled order, time passes, the process restarts (the in-flight
    record survives; unread sends become unknown). Invariant after every rule: for every sleeve, true BTC + the true unfilled rest of every
    buy that can still fill <= the target in force when the sleeve's most recent buy (in send order) was sent + 1 lot (no order exceeds
    plan; D-D8-10). Returns the number of examples run and the first falsifying example (or None)."""
    sys.path.insert(0, os.path.join(HERE, 'cache', 'pylib'))
    import hypothesis
    from hypothesis import settings, strategies as st, HealthCheck
    from hypothesis.stateful import RuleBasedStateMachine, rule, invariant, initialize
    LOT = G.LOT; SL = ('core', 'sA')
    counter = dict(examples=0, steps=0, allowed=0, denied=0, waits=0)

    class M(RuleBasedStateMachine):
        @initialize()
        def init(self):
            counter['examples'] += 1
            self.t = 0.; self.books = G.InFlight(settle_s=30., transit_s=60.); self.pc = G.PlanCheck(min_round=False)
            self.plan = {s: dict(decision=f'{s}|0', target=0., budget=None) for s in SL}; self.nd = 0
            self.ven = {}            # cid -> dict(sleeve, side, qty, true_filled, rec_filled, status, arrived, t_send, late=[(t, q)])
            self.tgt_at_send = {}; self.last_buy_tgt = {}

        @rule(s=st.sampled_from(SL), lvl=st.integers(0, 4))
        def new_target(self, s, lvl):
            self.nd += 1; self.plan[s] = dict(decision=f'{s}|{self.nd}', target=lvl * .0005, budget=None)

        @rule(s=st.sampled_from(SL), side=st.sampled_from(['buy', 'sell']), q=st.integers(1, 12), lost=st.booleans())
        def send(self, s, side, q, lost):
            qty = q * .0001; cid = f'o{len(self.ven)}'
            o = dict(cid=cid, intent=self.plan[s]['decision'] + f'|{cid}', decision=self.plan[s]['decision'], sleeve=s, side=side, qty=qty, px=50000.)
            v = self.pc.check(o, self.plan, self.books, self.t, 50000.)
            if v['verdict'] != 'allow' and side == 'buy':
                counter['denied' if v['verdict'] == 'deny' else 'waits'] += 1; return
            if side == 'sell':
                held = sum(x['true_filled'] * (1 if x['side'] == 'buy' else -1) for x in self.ven.values() if x['sleeve'] == s)
                held -= sum(x['qty'] - x['true_filled'] for x in self.ven.values() if x['sleeve'] == s and x['side'] == 'sell' and x['status'] == 'open')
                if qty > held + 1e-12: return                          # the venue would refuse it (no BTC); the sender does not send it here
            counter['allowed'] += 1
            self.books.sent(o, self.t); self.tgt_at_send[cid] = self.plan[s]['target']
            if side == 'buy': self.last_buy_tgt[s] = self.plan[s]['target']
            self.ven[cid] = dict(sleeve=s, side=side, qty=qty, true_filled=0., rec_filled=0., status='open', arrived=not lost, t_send=self.t, late=[], never=lost)

        @rule(data=st.data())
        def venue_fill(self, data):
            live = [c for c, x in self.ven.items() if x['status'] == 'open' and x['arrived']]
            if not live: return
            c = data.draw(st.sampled_from(sorted(live))); x = self.ven[c]; f = data.draw(st.sampled_from([.3, .5, 1.]))
            q = (x['qty'] - x['true_filled']) * f; x['true_filled'] += q; x['rec_filled'] += q
            if x['true_filled'] >= x['qty'] - 1e-12: x['status'] = 'filled'

        @rule(data=st.data(), late=st.booleans())
        def venue_cancel(self, data, late):
            live = [c for c, x in self.ven.items() if x['status'] == 'open' and x['arrived']]
            if not live: return
            c = data.draw(st.sampled_from(sorted(live))); x = self.ven[c]
            if late:
                q = (x['qty'] - x['true_filled']) * .5; x['true_filled'] += q; x['late'].append((self.t + 25., q))
            x['status'] = 'cancelled'

        @rule(dt=st.sampled_from([1., 5., 10., 20., 40., 90.]))
        def time_passes(self, dt):
            self.t += dt
            for x in self.ven.values():
                due = [(t, q) for (t, q) in x['late'] if t <= self.t]; x['late'] = [(t, q) for (t, q) in x['late'] if t > self.t]
                for (_, q) in due: x['rec_filled'] += q

        @rule()
        def guard_read(self):
            for cid in self.books.to_read():
                r = self.books.orders[cid]; x = self.ven.get(cid)
                if x is None or not x['arrived']:
                    self.books.absent(cid, self.t); continue
                if x['rec_filled'] > r['filled'] + 1e-15: self.books.fill(cid, x['rec_filled'] - r['filled'], self.t)
                if x['status'] != 'open':
                    if r['state'] != 'final': self.books.final(cid, self.t, x['rec_filled'])
                    else: self.books.confirm(cid, self.t, x['rec_filled'])
                elif r['state'] in ('sent', 'unknown'): r['state'] = 'acked'

        @rule()
        def restart(self):
            for r in self.books.orders.values():
                if r['state'] == 'sent': r['state'] = 'unknown'

        @invariant()
        def no_order_exceeds_plan(self):
            counter['steps'] += 1
            if not hasattr(self, 'ven'): return
            for s in SL:
                pos = sum(x['true_filled'] * (1 if x['side'] == 'buy' else -1) for x in self.ven.values() if x['sleeve'] == s)
                pot = [(c, x) for c, x in self.ven.items() if x['sleeve'] == s and x['side'] == 'buy' and x['status'] == 'open' and not x['never']]
                if s not in self.last_buy_tgt: continue
                # D-D8-10: the bound is the target in force when the sleeve's most recent buy (in send order) went out; the registered run
                # took the latest open buy by send time, which picks the wrong buy when two were sent at the same time
                lim = self.last_buy_tgt[s]
                tot = pos + sum(x['qty'] - x['true_filled'] for _, x in pot)
                assert tot <= lim + LOT + 1e-9, f'sleeve {s}: {tot:.8f} > target {lim:.8f} + 1 lot'

    M.TestCase.settings = settings(max_examples=n_examples, stateful_step_count=steps, derandomize=True, database=None, deadline=None,
                                   suppress_health_check=list(HealthCheck), print_blob=False)
    err = None
    try:
        hypothesis.seed(seed)(M.TestCase)().runTest()
    except AssertionError as e:
        err = str(e)[:1500]
    except Exception as e:
        err = 'ERROR ' + repr(e)[:1500]
    return dict(counter, falsified=err, hypothesis=hypothesis.__version__)


def d82_machine_job(args):
    """a worker job: the machine on the reference ('ref') or on the filled-only benchmark ('filled', patched in this worker only)"""
    mode, n, steps, seed = args
    if mode == 'filled':
        G.InFlight.hi = lambda self, s, t, only_open=False: self.filled[s]
        G.InFlight.live_for_intent = lambda self, *a, **k: []
    return mode, d82_machine(n, steps, seed)
