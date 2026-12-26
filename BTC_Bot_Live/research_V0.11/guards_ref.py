"""research_V0.11 guards_ref.py: reference implementations of order-path guards (PREREG.md section 14: "If V0.11 has not yet shipped a
guard, the entry runs on a reference implementation in research_V0.11/guards_ref.py, and the same test then becomes the acceptance test
of the V0.11 implementation").

Section D8 (PREREG section 22) is written by batch D8. Its guards were checked against the copy of the bot taken for D8
(cache/botcopy, 2026-12-17 13:20 UTC; app/ is being edited by another process): that copy has a fixed daily order cap
(max_orders_per_day), max_order_usd and max_equity_usd and a write-ahead record before real orders (S0-01), but no plan-bounded check,
no in-flight-inclusive exposure, no order-flow conservation monitor, no intent-derived client order ids with a mandatory
lookup-before-send, no plan-derived order and turnover throttle and no headroom brake with capped auto-resumes. So D8 runs on the
classes below.

Pure logic: no I/O, no venue calls and no clock of its own (every call gets the time and the state it needs), so the same code serves
the engine replays, the discrete-event mock venue and the shadow wrapper in the bot copy.

Global rule 2.12 binds every guard here: no guard blocks or delays an exposure-reducing sell. Every guard computes a verdict for every
order; for a buy (risk-adding on a spot account) a refusal stops the order; for a sell the same verdict is an alert and the order goes
out ("exits always pass", D9.1)."""
import hashlib, math
from collections import defaultdict, deque

# ====================================================================================== D8 (PREREG section 22)
LOT = 0.00026          # PREREG's "1 lot": CEX.IO's BTC minimum order (2.6; the gap study's O4 uses the same 0.00026 BTC)
QSTEP = 1e-8           # the venue's quantity step (baseLotSize of BTC-USD), the bot's Limits.qty floor
MIN_USD = 10.          # CEX.IO's USD minimum (2.6)
TOL = 1e-12


def min_qty(px, minbtc=LOT, minusd=MIN_USD):
    """CEX.IO's minimum order in BTC at price px: max(10 USD, 0.00026 BTC x price) / price (2.6)"""
    return max(minusd / px, minbtc)


def floor_q(q, step=QSTEP):
    return math.floor(q / step + 1e-9) * step


# -------------------------------------------------------------------------------------- in-flight books (H1's "current", H14V)
class InFlight:
    """The sender's own record of every order it sent, per sleeve, and of the fills it has processed.

    H14V: "current" counts every order already sent (acknowledged, unacknowledged and unknown) and every resting stop at full size from the
    moment of sending. An order leaves the in-flight set only when its final status AND its final filled amount are known for sure: a
    venue-confirmed final status (filled, cancelled, rejected, expired) read at least `settle_s` after the order became final (a
    cancelled order can still show a late fill: gap-study fault E18). An unknown order (sent, no answer) stays at full size until a lookup
    resolves it; an order whose send may still be in transit is "absent" only if a lookup made at least `transit_s` after the send attempt
    does not find it.

    Two conservative views (a buy check must not subtract sells that may not fill, and a sell check must not add buys that may not fill):
      hi(s) = processed fills + the unfilled rest of every unsettled buy      (upper bound of the sleeve's BTC)
      lo(s) = processed fills - the unfilled rest of every unsettled sell     (lower bound).
    'Settled' = final and read again (confirm) at least settle_s after the final status was first seen, or found absent."""

    def __init__(self, settle_s=30., transit_s=60.):
        self.settle_s = float(settle_s); self.transit_s = float(transit_s)
        self.filled = defaultdict(float)          # sleeve -> BTC from processed fills (signed: buys +, sells -), plus any opening position
        self.orders = {}                          # cid -> dict(sleeve, intent, decision, side, qty, filled, state, t, t_final, stop)

    def open_position(self, sleeve, btc):
        self.filled[sleeve] += float(btc)

    def sent(self, o, t):
        """the order is in flight from the moment of sending (before any answer)"""
        self.orders[o['cid']] = dict(sleeve=o['sleeve'], intent=o.get('intent'), decision=o.get('decision'), side=o['side'], qty=float(o['qty']),
                                     filled=0., state='sent', t=float(t), t_final=None, stop=bool(o.get('stop')), px=float(o.get('px') or 0.))

    def acked(self, cid, t):
        r = self.orders.get(cid)
        if r is not None and r['state'] == 'sent': r['state'] = 'acked'

    def unknown(self, cid, t):
        r = self.orders.get(cid)
        if r is not None and r['state'] in ('sent', 'acked'): r['state'] = 'unknown'

    def fill(self, cid, q, t):
        """a fill the sender processed (each fill once; a fill on a settled order is still booked)"""
        r = self.orders.get(cid)
        if r is None: return
        q = float(q); r['filled'] += q
        self.filled[r['sleeve']] += q if r['side'] == 'buy' else -q

    def final(self, cid, t, filled=None):
        """a venue-confirmed final status read at time t; `filled` (the venue's executed amount) books any fill not yet processed. The
        order stays in flight until confirm() reads it again at least settle_s later."""
        r = self.orders.get(cid)
        if r is None: return
        if filled is not None and float(filled) > r['filled'] + TOL: self.fill(cid, float(filled) - r['filled'], t)
        if r['state'] != 'final': r['state'] = 'final'; r['t_final'] = float(t)

    def confirm(self, cid, t, filled=None):
        """a read of a final order at time t: books any late fill; settles the order when t >= t_final + settle_s"""
        r = self.orders.get(cid)
        if r is None or r['state'] != 'final': return False
        if filled is not None and float(filled) > r['filled'] + TOL: self.fill(cid, float(filled) - r['filled'], t)
        if float(t) - r['t_final'] >= self.settle_s - TOL: r['closed'] = True
        return bool(r.get('closed'))

    def absent(self, cid, t):
        """a lookup made at least transit_s after the send found no such order at the venue: it was never placed (settled at once)"""
        r = self.orders.get(cid)
        if r is None: return False
        if float(t) - r['t'] < self.transit_s - TOL: return False
        r['state'] = 'final'; r['t_final'] = float(t); r['closed'] = True; return True

    def settled(self, r, t=None):
        return r['state'] == 'final' and bool(r.get('closed'))

    def to_read(self):
        """the orders a status read must look up: every order not settled"""
        return [cid for cid, r in self.orders.items() if not self.settled(r)]

    def unsettled(self, sleeve, t, side=None):
        return [(cid, r) for cid, r in self.orders.items() if r['sleeve'] == sleeve and not self.settled(r, t) and (side is None or r['side'] == side)]

    def rest(self, r): return max(r['qty'] - r['filled'], 0.)

    def hi(self, sleeve, t, only_open=False):
        return self.filled[sleeve] + sum(self.rest(r) for _, r in self.unsettled(sleeve, t, 'buy') if not (only_open and r['state'] == 'final'))

    def lo(self, sleeve, t, only_open=False):
        return self.filled[sleeve] - sum(self.rest(r) for _, r in self.unsettled(sleeve, t, 'sell') if not (only_open and r['state'] == 'final'))

    def committed_usd(self, decision, t):
        """USD a decision's buys have committed: filled quantity plus the unfilled rest of every unsettled buy, at their order prices"""
        return sum((r['filled'] + (self.rest(r) if not self.settled(r) else 0.)) * r['px'] for r in self.orders.values() if r['decision'] == decision and r['side'] == 'buy')

    def live_for_intent(self, intent, t, exclude=None):
        """orders of the same intent that are not final (a live order: the second-order rule of H1)"""
        return [cid for cid, r in self.orders.items() if r['intent'] == intent and cid != exclude and r['state'] != 'final']

    def prune(self, t, keep_s=86400.):
        for cid in [c for c, r in self.orders.items() if self.settled(r) and float(t) - r['t_final'] > keep_s]: self.orders.pop(cid, None)


# -------------------------------------------------------------------------------------- D8.1 rule_enforcement_reliability-H1 (+ H14V)
class PlanCheck:
    """Plan-bounded order check before every send (H1), on the in-flight-inclusive "current" of H14V.

    The approved plan of each sleeve: plan[sleeve] = dict(decision, target (BTC the sleeve should hold after this decision),
    budget (USD this sleeve may still commit to buys for this decision; None = no separate budget), enabled). An order passes only if
      (1) its sleeve has an approved, enabled plan                                     ('no_plan': an old rule re-activated by a flag)
      (2) it serves the sleeve's current decision                                      ('stale_decision': a stale target)
      (3) side = sign(target - current)                                                ('side')
      (4) size <= |target - current| + 1 lot + rounding                               ('size')
      (5) a buy stays within the sleeve's approved budget for the decision: what the decision's buys already committed (fills plus
          unsettled rests, InFlight.committed_usd) + this order <= budget + 1 lot of value                       ('budget')
      (6) no second live order for the same intent                                    ('duplicate')
      (7) a sell is not larger than the sleeve's free BTC (fills less unsettled sells) ('balance')
    current = InFlight.hi for a buy, InFlight.lo for a sell. Rounding = the venue's quantity step, plus the bot's own two rounding rules
    (livebot._core, 8.0 and V0.06): an order of one minimum-size order (min x min_buffer 1.1 x 1.02) when |gap| >= half the minimum,
    and a sell of everything the sleeve holds when the rest would be under 1.5 minimum orders.
    Verdict: 'allow'; 'wait' when the order would pass if every unsettled final order and every unresolved order of the sleeve turned out
    unfilled (it may go out once they settle; not a denial); else 'deny'. Enforcement (2.12): a denied buy is refused, a denied sell is
    an alert and goes out."""

    def __init__(self, lot=LOT, qstep=QSTEP, min_round=True, min_buffer=1.1):
        self.lot = lot; self.qstep = qstep; self.min_round = min_round; self.min_buffer = min_buffer

    def _round_allow(self, gap_abs, qty, px, side, held):
        a = self.qstep
        if self.min_round and px:
            mq = min_qty(px) * self.min_buffer * 1.02
            if gap_abs >= .5 * min_qty(px) - TOL and qty <= mq + self.qstep: a = max(a, qty - gap_abs)
            if side == 'sell' and held is not None and abs(qty - held) <= self.qstep and (held - gap_abs) * px < 1.5 * min_qty(px) * px * self.min_buffer + TOL:
                a = max(a, qty - gap_abs)
        return a

    def reasons(self, o, plan, books, t, px, hi=None, lo=None):
        r = []
        p = plan.get(o['sleeve'])
        if p is None or not p.get('enabled', True): return ['no_plan']
        if o.get('decision') != p.get('decision'): r.append('stale_decision')
        q = float(o['qty']); tgt = float(p['target'])
        if o['side'] == 'buy':
            cur = books.hi(o['sleeve'], t) if hi is None else hi
            gap = tgt - cur
            if gap <= self.qstep: r.append('side')
            if q > max(gap, 0.) + self.lot + self._round_allow(max(gap, 0.), q, px, 'buy', None) + TOL: r.append('size')
            if p.get('budget') is not None and px and books.committed_usd(p.get('decision'), t) + q * px > float(p['budget']) + self.lot * px + 1e-9:
                r.append('budget')
        else:
            cur = books.lo(o['sleeve'], t) if lo is None else lo
            gap = tgt - cur
            held = books.filled[o['sleeve']] - sum(books.rest(x) for _, x in books.unsettled(o['sleeve'], t, 'sell'))
            if gap >= -self.qstep: r.append('side')
            if q > max(-gap, 0.) + self.lot + self._round_allow(max(-gap, 0.), q, px, 'sell', books.filled[o['sleeve']]) + TOL: r.append('size')
            if q > held + self.qstep + TOL: r.append('balance')
        if books.live_for_intent(o.get('intent'), t, exclude=o.get('cid')): r.append('duplicate')
        return r

    def check(self, o, plan, books, t, px):
        r = self.reasons(o, plan, books, t, px)
        if not r: return dict(verdict='allow', reasons=[], enforce='send')
        # would it pass with every unsettled order of the sleeve resolved as unfilled (only fills already processed count)?
        s = o['sleeve']; f = books.filled[s]
        r0 = self.reasons(o, plan, books, t, px, hi=f, lo=f) if 'no_plan' not in r else r
        r0 = [x for x in r0 if x not in ('duplicate', 'balance')] + [x for x in r if x in ('duplicate',)]
        if not r0 and 'stale_decision' not in r:
            v = 'wait'
        else:
            v = 'deny'
        return dict(verdict=v, reasons=r, enforce=('refuse' if o['side'] == 'buy' else 'alert') if v == 'deny' else ('hold' if o['side'] == 'buy' else 'alert') if v == 'wait' else 'send')


# -------------------------------------------------------------------------------------- D8.3 rule_enforcement_reliability-H15V
class FlowMonitor:
    """Order-flow conservation monitor (H15V). Per decision id: total quantity sent <= intended + 1 lot and child orders <= k; per rolling
    window (600 s): notional sent <= planned change + 1 lot. Quantity sent counts every order from the moment it is sent, less only the
    unfilled part of an order confirmed final (cancelled, rejected, expired) after settle_s, so a cancel-and-replace chase is not counted
    twice while a repeated send of filled or unanswered orders is. Notional = quantity x the decision's reference price (the plan's price),
    so the bound is the plan's own quantity at both ends. On a breach the decision is blocked for risk-adding orders (until the owner
    clears it) and an alert is raised; sells still go out (2.12)."""

    def __init__(self, k=16, window_s=600., lot=LOT, settle_s=30.):
        self.k = int(k); self.window_s = float(window_s); self.lot = lot; self.settle_s = float(settle_s)
        self.dec = {}                                         # decision -> dict(intended, side, ref_px, t)
        self.sent = defaultdict(list)                         # decision -> [cid]
        self.ord = {}                                         # cid -> dict(decision, qty, filled, final_t, t, px_ref)
        self.blocked = {}                                     # decision -> (t, reason)
        self.alerts = []

    def approve(self, decision, intended_qty, side, ref_px, t):
        self.dec[decision] = dict(intended=float(intended_qty), side=side, ref_px=float(ref_px), t=float(t))

    def _counted(self, x, t, settled_view=False):
        """an order counts at full size from the moment it is sent; a final order counts its filled amount once settle_s has passed since
        its final status (a late fill can still come before that). settled_view=True: every final order already at its filled amount."""
        if x['final_t'] is not None and (settled_view or float(t) - x['final_t'] >= self.settle_s - TOL): return x['filled']
        return max(x['qty'], x['filled'])

    def sent_qty(self, decision, t, sv=False):
        return sum(self._counted(self.ord[c], t, sv) for c in self.sent.get(decision, ()))

    def window_notional(self, t, sv=False):
        t0 = float(t) - self.window_s
        return sum(self._counted(x, t, sv) * x['px_ref'] for x in self.ord.values() if x['t'] > t0 - TOL)

    def window_plan(self, t):
        """planned change in the window: the intended notional of every approved decision with an order sent in the window"""
        t0 = float(t) - self.window_s
        act = {x['decision'] for x in self.ord.values() if x['t'] > t0 - TOL}
        return sum(self.dec[d]['intended'] * self.dec[d]['ref_px'] for d in act if d in self.dec)

    def _reasons(self, o, t, sv):
        d = o.get('decision'); D = self.dec[d]; r = []
        if self.sent_qty(d, t, sv) + float(o['qty']) > D['intended'] + self.lot + TOL: r.append('qty')
        if len(self.sent.get(d, ())) + 1 > self.k: r.append('children')
        pn = self.window_plan(t) + (0. if any(self.ord[c]['t'] > float(t) - self.window_s for c in self.sent.get(d, ())) else D['intended'] * D['ref_px'])
        if self.window_notional(t, sv) + float(o['qty']) * D['ref_px'] > pn + self.lot * D['ref_px'] + 1e-9: r.append('window')
        return r

    def check(self, o, t):
        """the verdict for an order about to be sent: allow; wait (it breaches only while a final order of the window or decision has not
        settled: hold it, no breach); deny (a breach: the decision is blocked for risk-adding orders and an alert is raised)"""
        d = o.get('decision')
        if d not in self.dec: r = ['no_decision']
        elif d in self.blocked and o['side'] == 'buy': r = ['blocked']
        else:
            r = self._reasons(o, t, False)
            if r and not self._reasons(o, t, True):
                return dict(verdict='wait', reasons=r, enforce='hold' if o['side'] == 'buy' else 'send')
        if r and d in self.dec and 'blocked' not in r:
            if d not in self.blocked: self.blocked[d] = (float(t), r[0])
            self.alerts.append(dict(t=float(t), decision=d, reasons=list(r), side=o['side']))
        v = 'deny' if r else 'allow'
        return dict(verdict=v, reasons=r, enforce=('refuse' if o['side'] == 'buy' else 'alert') if r else 'send')

    def on_sent(self, o, t):
        d = o.get('decision'); self.sent[d].append(o['cid'])
        px = self.dec[d]['ref_px'] if d in self.dec else float(o.get('px') or 0.)
        self.ord[o['cid']] = dict(decision=d, qty=float(o['qty']), filled=0., final_t=None, t=float(t), px_ref=px)

    def on_fill(self, cid, q):
        x = self.ord.get(cid)
        if x is not None: x['filled'] += float(q)

    def on_final(self, cid, t, filled=None):
        x = self.ord.get(cid)
        if x is None: return
        if filled is not None: x['filled'] = max(x['filled'], float(filled))
        if x['final_t'] is None: x['final_t'] = float(t)


# -------------------------------------------------------------------------------------- D8.4 rule_enforcement_reliability-H8V (+ H8, patents_formal-H12V)
def intent_cid(decision_date, sleeve, leg, epoch, salt='v011'):
    """an intent-derived client order id, unique for all time: decision date, sleeve, leg and attempt epoch, hashed with a fixed salt to a
    short id (CEX.IO's clientOrderId is a free string; 'bi' marks the bot's intent ids). A new attempt of the same leg gets epoch + 1."""
    h = hashlib.sha256(f'{salt}|{decision_date}|{sleeve}|{leg}|{int(epoch)}'.encode()).hexdigest()[:20]
    return f'bi{h}'


class SendProtocol:
    """The crash-consistent send path of H8V / H12V, one leg at a time, on a write-ahead journal.

    journal: a dict the caller persists atomically after every write (the harness models the disk; nothing here does I/O). Per leg (an
    intent: decision date, sleeve, leg): its quantity and side, its attempts [cid, epoch, qty, t_send or None, state, filled], 'done'.
    Attempt states: 'journaled' (written, maybe not sent) -> 'sent' (the send began) -> 'answered' (the venue answered; its fills not yet
    recorded) or 'open' (resting at the venue, fills recorded as read) -> 'final' (final status AND its filled amount recorded together) or
    'absent' (not at the venue). Only 'final' and 'absent' are resolved; 'open' is known and live.
      send():   write the attempt (state 'journaled') BEFORE the order goes out; then mark 'sent' with the time; the venue call is the caller's.
      resend:   a new attempt (epoch + 1) only after every earlier attempt of the leg is resolved (final with its filled amount, or absent);
                before deciding, the leg's attempts are looked up at the venue by clientOrderId (mandatory lookup-before-send).
      rebuild(): at start-up, every unresolved attempt of every open leg is looked up by clientOrderId before any new order of any leg; an
                attempt not found is 'absent' only when the lookup is at least transit_s after its send (or it was never sent: state
                'journaled' with no send time, and transit_s passed since the journal write, because a kill after the journal write and
                before the send record may still have sent it). Until every open leg is resolved, no new order goes out.
    Correctness never relies on the venue's de-duplication window."""

    def __init__(self, transit_s=60.):
        self.transit_s = float(transit_s)

    @staticmethod
    def new_leg(J, leg_id, date, sleeve, leg, side, qty):
        J.setdefault('legs', {})[leg_id] = dict(date=date, sleeve=sleeve, leg=leg, side=side, qty=float(qty), attempts=[], done=False, filled=0.)

    @staticmethod
    def next_attempt(J, leg_id, t):
        L = J['legs'][leg_id]; ep = len(L['attempts'])
        cid = intent_cid(L['date'], L['sleeve'], L['leg'], ep)
        rest = max(L['qty'] - L['filled'], 0.)
        L['attempts'].append(dict(cid=cid, epoch=ep, qty=rest, t_j=float(t), t_send=None, state='journaled', filled=0.))
        return L['attempts'][-1]

    @staticmethod
    def resolved(a):
        return a['state'] in ('final', 'absent')

    def leg_open(self, L):
        return not L['done'] and any(not self.resolved(a) for a in L['attempts'])

    def apply_lookup(self, J, leg_id, a, found, t):
        """found: None (no such order at the venue) or dict(status open/final, filled)"""
        L = J['legs'][leg_id]
        if found is None:
            t0 = a['t_send'] if a['t_send'] is not None else a['t_j']
            if float(t) - t0 >= self.transit_s - TOL: a['state'] = 'absent'; return 'absent'
            return 'pending'
        a['filled'] = float(found['filled'])
        a['state'] = 'final' if found['status'] == 'final' else 'open'
        L['filled'] = sum(x['filled'] for x in L['attempts'])
        if L['filled'] >= L['qty'] - QSTEP / 2: L['done'] = True
        return a['state']

    def may_send_new(self, J):
        """no new order of any leg while any leg has an attempt in state journaled/sent/answered/unknown (start-up rule; 'open' is known
        and live, so it does not block other legs)"""
        for L in J.get('legs', {}).values():
            if L['done']: continue
            for a in L['attempts']:
                if a['state'] in ('journaled', 'sent', 'answered', 'unknown'): return False
        return True


# -------------------------------------------------------------------------------------- D8.5 patents_formal-H7
class Throttle:
    """Order-rate and turnover throttle (patents_formal-H7). Per UTC day and per order flow, the cap is a multiple of what the approved plan
    explains (the V7ns target change for the core and the range bid; the sleeve's approved lots for a sleeve):
       orders sent        <= k x the number of approved intents active that day (k = the executor's child orders per intent)
       notional sent      <= m x the planned notional of those intents + 1 lot x price
    Checked before every send with the order counted at full size (in-flight inclusive; a sent order counts until it is confirmed final
    unfilled). Notional = quantity x the intent's reference price. Breach -> HALTED + alert: every risk-adding order of the account is
    refused until the owner resumes; sells still go out (2.12)."""

    def __init__(self, k=16, m=1., lot=LOT, settle_s=30.):
        self.k = int(k); self.m = float(m); self.lot = lot; self.settle_s = float(settle_s)
        self.intents = defaultdict(dict)        # (flow, day) -> intent -> (qty, ref_px)
        self.ord = {}                           # cid -> dict(flow, day, qty, filled, final_t, px)
        self.halted = None; self.alerts = []

    def explain(self, flow, day, intent, qty, ref_px):
        self.intents[(flow, day)][intent] = (float(qty), float(ref_px))

    def _counted(self, x, t, sv=False):
        if x['final_t'] is not None and (sv or float(t) - x['final_t'] >= self.settle_s - TOL): return x['filled']
        return max(x['qty'], x['filled'])

    def used(self, flow, day, t, sv=False):
        xs = [x for x in self.ord.values() if x['flow'] == flow and x['day'] == day]
        return len(xs), sum(self._counted(x, t, sv) * x['px'] for x in xs)

    def caps(self, flow, day):
        I = self.intents.get((flow, day), {})
        return self.k * len(I), self.m * sum(q * p for q, p in I.values())

    def _reasons(self, o, flow, day, px_ref, t, sv):
        r = []; n, u = self.used(flow, day, t, sv); cn, cu = self.caps(flow, day)
        if n + 1 > cn: r.append('orders')
        if u + float(o['qty']) * px_ref > cu + self.lot * px_ref + 1e-9: r.append('notional')
        return r

    def check(self, o, flow, day, px_ref, t):
        """allow; wait (over the cap only while a final order has not settled: hold it, no halt); deny (a breach: HALTED + alert)"""
        if self.halted is not None and o['side'] == 'buy': return dict(verdict='deny', reasons=['halted'], enforce='refuse')
        r = self._reasons(o, flow, day, px_ref, t, False)
        if r and not self._reasons(o, flow, day, px_ref, t, True): return dict(verdict='wait', reasons=r, enforce='hold' if o['side'] == 'buy' else 'send')
        if r:
            if self.halted is None: self.halted = (float(t), flow, day, r[0])
            self.alerts.append(dict(t=float(t), flow=flow, day=day, reasons=list(r), side=o['side']))
        v = 'deny' if r else 'allow'
        return dict(verdict=v, reasons=r, enforce=('refuse' if o['side'] == 'buy' else 'alert') if r else 'send')

    def on_sent(self, o, flow, day, px_ref, t):
        self.ord[o['cid']] = dict(flow=flow, day=day, qty=float(o['qty']), filled=0., final_t=None, px=float(px_ref))

    def on_fill(self, cid, q):
        x = self.ord.get(cid)
        if x is not None: x['filled'] += float(q)

    def on_final(self, cid, t, filled=None):
        x = self.ord.get(cid)
        if x is None: return
        if filled is not None: x['filled'] = max(x['filled'], float(filled))
        if x['final_t'] is None: x['final_t'] = float(t)

    def resume(self, t):
        self.halted = None


# -------------------------------------------------------------------------------------- D8.6 patents_formal-H10V
class HeadroomBrake:
    """The exposure and notional brake trips at (hard cap - the largest single order the bot can send), so no single order can cross the
    hard cap (patents_formal-H10V). exposure = USD value at the current price of every sleeve's BTC (processed fills) plus every unsettled
    buy at full size (in-flight inclusive, H14V); notional = the UTC day's sent notional (counted at full size until confirmed unfilled).
    A risk-adding order is refused when exposure >= H_x - M or the day's notional >= H_u - M (the brake is tripped), and also when the
    order is larger than M (M is the bot's own single-order limit). Sells are never refused (2.12)."""

    def __init__(self, hard_x, hard_u, max_order):
        self.Hx = float(hard_x); self.Hu = float(hard_u); self.M = float(max_order)

    def check(self, o, exposure_usd, day_notional_usd, px):
        if o['side'] != 'buy': return dict(verdict='allow', reasons=[], enforce='send')
        r = []
        u = float(o['qty']) * px
        if u > self.M + 1e-9: r.append('max_order')
        if exposure_usd >= self.Hx - self.M - 1e-9: r.append('exposure_brake')
        if day_notional_usd >= self.Hu - self.M - 1e-9: r.append('notional_brake')
        return dict(verdict='deny' if r else 'allow', reasons=r, enforce='refuse' if r else 'send')


class HaltBook:
    """Halts and their resumes (patents_formal-H10V). A data-integrity halt resumes by itself when its cause clears, at most `max_auto`
    times in any rolling 24 h; the next one needs the owner. A money-rule halt never resumes by itself. While any halt is active, risk-adding
    orders are refused (sells go out, 2.12). Its state is a plain dict, so the caller can persist it with the books and reload it after a
    restart (D9.4 tests persistence; here the harness restarts the process too)."""

    def __init__(self, max_auto=2, window_s=86400., state=None):
        self.max_auto = int(max_auto); self.window_s = float(window_s)
        self.s = state if state is not None else dict(active=[], auto_resumes=[], owner_resumes=[], log=[])

    def halt(self, kind, cause, t):
        """kind: 'integrity' or 'money'"""
        if any(h['cause'] == cause for h in self.s['active']): return
        n = len([x for x in self.s['auto_resumes'] if float(t) - x < self.window_s])
        owner = kind == 'money' or n >= self.max_auto
        self.s['active'].append(dict(kind=kind, cause=cause, t=float(t), owner=bool(owner)))
        self.s['log'].append(('halt', float(t), kind, cause, bool(owner)))

    def cause_cleared(self, cause, t):
        """the cause is gone: an integrity halt that does not need the owner resumes by itself (counted)"""
        for h in list(self.s['active']):
            if h['cause'] != cause or h['owner'] or h['kind'] != 'integrity': continue
            n = len([x for x in self.s['auto_resumes'] if float(t) - x < self.window_s])
            if n >= self.max_auto:
                h['owner'] = True; self.s['log'].append(('needs_owner', float(t), h['kind'], cause, True)); continue
            self.s['active'].remove(h); self.s['auto_resumes'].append(float(t)); self.s['log'].append(('auto_resume', float(t), h['kind'], cause, False))

    def owner_resume(self, t):
        for h in list(self.s['active']):
            self.s['active'].remove(h); self.s['owner_resumes'].append(float(t)); self.s['log'].append(('owner_resume', float(t), h['kind'], h['cause'], True))

    def blocked(self):
        return bool(self.s['active'])
