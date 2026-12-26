"""9.9.6: the scenario engine's execution part. Three things, the same code for the tests, the history check, the live paper run and the
planner's evaluation:

  Book       the life of every order from sending to its end: pending_ack, open, partial, filled, pending_cancel, cancelled, expired,
             rejected, unknown (sent, no answer). The original quantity, the filled quantity, the open quantity and the average price are kept
             on the order. Events are idempotent: each has an id, a duplicate is ignored, and the filled quantity never goes down (an old
             snapshot that arrives after a newer one changes nothing). A cancel answer or a snapshot that shows more filled than the fill
             events seen so far is taken as the truth for the quantity; the late fill event of that part then adds nothing. So a fill during a
             cancel is counted once, whatever the order and the number of the messages.
  FillModel  how a limit fills on candles, where the queue position is unknown: optimistic (a touch of the price fills it all), base (the
             price must trade 0.05% through the limit, V7's rule), pessimistic (0.15% through for all of it; between 0.05% and 0.15%, half;
             orders start 2 minutes after they are sent; a taker pays 3 x the slippage). A touch is never proof of a fill in base.
  Sim        a market on candles (1 minute for the history check): orders become active after a latency, a cancel takes effect after a
             latency and the order can still fill in between (the cancel race), GTD orders expire, a stop is triggered at its price and
             executed at the market (both prices kept), and when a target and a stop fall inside the same candle the order is unknown: it is
             resolved by the run's rule (adverse by default) and flagged, so a report can give both results.
  evaluate   the planner's comparison: one action program (taker now, a limit fixed or pegged to the best price, a fallback at the deadline,
             a target, a stop and a time exit after a fill) run on every path of a PathSet with a fill model, against waiting with the same
             portfolio on the same paths (numba)."""
import math
import numpy as np

try:
    from numba import njit
except Exception:                                    # numba is in requirements.txt; without it the same code runs, slowly
    def njit(*a, **k):
        return (lambda f: f) if not (a and callable(a[0])) else a[0]

FINAL = ('filled', 'cancelled', 'expired', 'rejected')
STATUS_HE = {'pending_ack': 'ממתינה לאישור', 'open': 'פתוחה', 'partial': 'מולאה חלקית', 'filled': 'מולאה', 'pending_cancel': 'ממתינה לביטול',
             'cancelled': 'בוטלה', 'expired': 'פגה', 'rejected': 'נדחתה', 'unknown': 'לא ידוע אם התקבלה'}
EPS = 1e-12


class Order:
    """One order. side 'buy'/'sell'; kind 'limit', 'market' (taker, executes at the market) or 'stop' (a sell triggered at price stop)."""

    def __init__(self, cid, side, qty, price=None, kind='limit', t=0., tif='GTC', expire_t=None, role='', plan=None, stop=None, meta=None):
        self.cid = cid; self.side = side; self.qty = float(qty); self.price = None if price is None else float(price); self.kind = kind
        self.t = float(t); self.tif = tif; self.expire_t = expire_t; self.role = role; self.plan = plan; self.stop = stop; self.meta = dict(meta or {})
        self.status = 'pending_ack'; self.cum = 0.; self.fills_qty = 0.; self.notional = 0.; self.fee = 0.; self.seen = set(); self.log = []
        self.cancel_t = None; self.active_t = float(t); self.cancel_eff_t = None; self.trigger_px = None; self.exec_px = None; self.flags = []

    @property
    def filled(self): return min(self.qty, max(self.cum, self.fills_qty))

    @property
    def open_qty(self): return 0. if self.status in FINAL else max(self.qty - self.filled, 0.)

    @property
    def avg(self): return self.notional / self.filled if self.filled > EPS else None

    @property
    def final(self): return self.status in FINAL

    def view(self):
        return dict(cid=self.cid, side=self.side, kind=self.kind, role=self.role, qty=round(self.qty, 8), price=self.price, stop=self.stop, status=self.status,
                    status_he=STATUS_HE.get(self.status, self.status), filled=round(self.filled, 8), open=round(self.open_qty, 8),
                    avg=None if self.avg is None else round(self.avg, 2), fee=round(self.fee, 6), trigger_px=self.trigger_px, exec_px=self.exec_px,
                    expire_t=self.expire_t, plan=self.plan, flags=list(self.flags))


class Book:
    """Every order and every event applied to it. apply() returns the change it made: (filled delta, its notional, its fee) or None."""

    def __init__(self):
        self.orders = {}; self.events = []; self._n = 0

    def new_cid(self, pre='sc'):
        self._n += 1; return f'{pre}{self._n:06d}'

    def add(self, o):
        self.orders[o.cid] = o; self.events.append(dict(t=o.t, cid=o.cid, kind='place', side=o.side, qty=o.qty, price=o.price, role=o.role)); return o

    def apply(self, cid, ev):
        """ev: dict(eid, kind, t, ...). kinds: ack, reject, fill(qty, px, fee), snapshot(status, cum, avg, fee_cum), cancel_req, cancel_ack(cum,
        avg), expire, no_ack, lost. Returns dict(delta, notional, fee) when the filled quantity changed, else None."""
        o = self.orders.get(cid)
        if o is None: return None
        eid = ev.get('eid') or f"{ev['kind']}@{ev.get('t')}@{ev.get('cum', ev.get('qty', ''))}"
        if eid in o.seen: o.log.append(dict(ev, dup=True)); return None              # a duplicate message changes nothing
        o.seen.add(eid); k = ev['kind']; f0, n0, fee0 = o.filled, o.notional, o.fee; st0 = o.status
        if k == 'ack':
            if o.status in ('pending_ack', 'unknown'): o.status = 'open'
        elif k == 'reject':
            if o.filled <= EPS and not o.final: o.status = 'rejected'
        elif k == 'no_ack':
            if o.status == 'pending_ack': o.status = 'unknown'
        elif k == 'fill':
            q = float(ev['qty']); px = float(ev['px']); room = max(o.qty - o.fills_qty, 0.); q = min(q, room)
            if q > EPS:
                o.fills_qty += q; add = max(o.filled - f0, 0.)              # what this event adds beyond what a snapshot had already shown
                if add > EPS: o.notional += add * px
                o.fee += float(ev.get('fee') or 0.) * (add / q if q > EPS else 0.)
        elif k in ('snapshot', 'cancel_ack'):
            cum = float(ev.get('cum') if ev.get('cum') is not None else o.cum)
            if cum > o.cum: o.cum = min(cum, o.qty)
            add = max(o.filled - f0, 0.)
            if add > EPS:
                avg = ev.get('avg'); px = float(avg) if avg else (o.price or 0.)
                if avg and o.filled > EPS:                                       # the exchange's own average over everything filled
                    o.notional = max(float(avg) * o.filled, n0)
                else: o.notional += add * px
                fc = ev.get('fee_cum')
                if fc is not None and float(fc) > o.fee: o.fee = float(fc)
            if k == 'cancel_ack' and not o.final: o.status = 'cancelled'
            elif k == 'snapshot':
                s = ev.get('status')
                if s in FINAL and not o.final: o.status = s
                elif s in ('open', 'partial') and o.final and ev.get('reopen'): o.status = s; o.flags.append('reopened')   # only when the exchange lists it open
        elif k == 'cancel_req':
            if not o.final: o.status = 'pending_cancel'; o.cancel_t = float(ev.get('t') or 0.)
        elif k == 'expire':
            if not o.final: o.status = 'expired'
        elif k == 'lost':
            if not o.final: o.status = 'unknown'; o.flags.append('lost')
        if o.filled >= o.qty - EPS and o.qty > 0: o.status = 'filled'
        elif o.filled > EPS and o.status in ('open', 'pending_ack', 'unknown'): o.status = 'partial'
        if k == 'fill' and st0 in FINAL and st0 != 'filled': o.flags.append('fill_after_final')     # money is real: counted, and flagged
        o.log.append(dict(ev, status=o.status, filled=round(o.filled, 10)))
        self.events.append(dict(t=ev.get('t'), cid=cid, kind=k, status=o.status, filled=round(o.filled, 10), eid=eid))
        d = o.filled - f0
        return dict(delta=d, notional=o.notional - n0, fee=o.fee - fee0, side=o.side, cid=cid) if d > EPS or o.fee - fee0 > EPS else None

    def live(self): return [o for o in self.orders.values() if not o.final]

    def unresolved(self, plan=None):
        """Orders whose state the exchange has not confirmed (sent without an answer, lost, or a cancel not yet answered). Nothing that adds
        exposure may replace them until they are resolved."""
        return [o for o in self.orders.values() if o.status in ('pending_ack', 'unknown', 'pending_cancel') and (plan is None or o.plan == plan)]

    def open_buy_usd(self):
        return sum(o.open_qty * (o.price or 0.) for o in self.live() if o.side == 'buy')

    def reconcile(self, exchange_open, lookup=None, t=0.):
        """After a restart or a disconnect: every order the exchange shows open is taken as open (with its filled quantity); every order of
        ours it does not show is looked up (lookup(cid) -> snapshot dict or None); not found stays 'unknown'. Returns the changes."""
        out = []; ex = {o['cid']: o for o in exchange_open}
        for cid, o in self.orders.items():
            if cid in ex:
                e = ex[cid]; r = self.apply(cid, dict(eid=f'rec@{t}@{cid}@{e.get("cum")}', kind='snapshot', t=t, status='open', cum=e.get('cum', 0.), avg=e.get('avg'), reopen=True))
                if o.status == 'pending_ack' or o.status == 'unknown': o.status = 'open' if o.filled <= EPS else 'partial'
                out.append((cid, 'open', r))
            elif not o.final:
                s = lookup(cid) if lookup else None
                if s is None: o.status = 'unknown'; out.append((cid, 'unknown', None))
                else: out.append((cid, s.get('status'), self.apply(cid, dict(s, kind='snapshot', eid=f'rec@{t}@{cid}', t=t))))
        return out


class FillModel:
    def __init__(self, name, eps_full=.0005, eps_part=None, part_frac=0., touch_full=False, latency_s=60., cancel_latency_s=60., hs=.0002, slip=.0003,
                 fm=.0025, ft=.0025):
        self.name = name; self.eps_full = eps_full; self.eps_part = eps_part; self.part_frac = part_frac; self.touch_full = touch_full
        self.latency_s = latency_s; self.cancel_latency_s = cancel_latency_s; self.hs = hs; self.slip = slip; self.fm = fm; self.ft = ft

    def taker_cost(self): return self.hs + self.slip                # the spread (half) and the slippage beyond it, counted once

    def view(self): return {k: getattr(self, k) for k in ('name', 'eps_full', 'eps_part', 'part_frac', 'touch_full', 'latency_s', 'cancel_latency_s', 'hs', 'slip', 'fm', 'ft')}

    def stressed(self, k=1.):
        """The predefined stress: fees x1.2, spread and slippage x3, latency x3 (minimum 3 minutes), the pessimistic fill."""
        return FillModel(self.name + '+stress', eps_full=max(self.eps_full, .0015), eps_part=.0005, part_frac=.5, touch_full=False,
                         latency_s=max(180., self.latency_s * 3), cancel_latency_s=max(180., self.cancel_latency_s * 3), hs=self.hs * 3, slip=self.slip * 3,
                         fm=self.fm * 1.2, ft=self.ft * 1.2)


def presets(fm=.0025, ft=.0025):
    return dict(script=FillModel('script', latency_s=0., cancel_latency_s=0., fm=fm, ft=ft),
                optimistic=FillModel('optimistic', eps_full=0., touch_full=True, latency_s=60., fm=fm, ft=ft),
                base=FillModel('base', eps_full=.0005, latency_s=60., fm=fm, ft=ft),
                # PREREG section 2: the order waits 2 minutes; the cancel 60 seconds "for all assumptions" (9.9.6 review: it was 120 s here)
                pessimistic=FillModel('pessimistic', eps_full=.0015, eps_part=.0005, part_frac=.5, latency_s=120., cancel_latency_s=60., slip=.0009, fm=fm, ft=ft))


# ---------------------------------------------------------------- the market on candles
@njit(cache=False)
def _scan(lo, hi, j0, j1, buy_lv, sell_lv, stop_lv, up_w, dn_w):
    """The first candle in [j0, j1) where a buy level is reached from above (low <= level), a sell level from below (high >= level), a
    stop (low <= stop) or a watch level (high >= up_w, low <= dn_w). j1 when none."""
    for j in range(j0, j1):
        if lo[j] <= buy_lv or hi[j] >= sell_lv or lo[j] <= stop_lv or hi[j] >= up_w or lo[j] <= dn_w: return j
    return j1


class Sim:
    """Orders on candles. t = each candle's open time (seconds), dt = its length. now = the time up to which candles are processed."""

    def __init__(self, t, o, h, l, c, dt, fill, cash=0., btc=0., ambiguity='adverse', start=None):
        self.t = np.asarray(t, np.int64); self.o = np.asarray(o, float); self.h = np.asarray(h, float); self.l = np.asarray(l, float); self.c = np.asarray(c, float)
        self.dt = int(dt); self.fill = fill; self.amb = ambiguity; self.book = Book(); self.cash = float(cash); self.btc = float(btc)
        self.j = 0 if start is None else int(np.searchsorted(self.t, int(start)))
        self.now = float(start) if start is not None else (float(self.t[0]) if len(self.t) else 0.)        # a start after the last candle (the live paper run) is valid
        self.fees = 0.; self.trades = []; self.flags = dict(ambiguous=0, partial=0, cancel_race=0, touch_no_fill=0, gap_stop=0); self.sleeve = {'core': float(btc)} if btc else {}
        self.oco = {}                                                     # cid -> the cid cancelled when this one fills (target <-> stop)

    # the quote the bot sees at a time: the last complete candle's close, +- half the spread
    def mid(self, at=None):
        j = int(np.searchsorted(self.t, int(self.now if at is None else at) - self.dt, side='right')) - 1
        return float(self.c[max(j, 0)])

    def quote(self, at=None):
        m = self.mid(at); return dict(bid=m * (1 - self.fill.hs), ask=m * (1 + self.fill.hs), mid=m, src='sim')     # the same feed as the candles

    def place(self, side, qty, price=None, kind='limit', tif='GTC', expire_t=None, role='', plan=None, stop=None, sleeve='core', meta=None, ack=True):
        o = Order(self.book.new_cid(), side, qty, price, kind, self.now, tif, expire_t, role, plan, stop, meta)
        o.active_t = self.now + self.fill.latency_s; o.meta['sleeve'] = sleeve; self.book.add(o)
        if ack: self.book.apply(o.cid, dict(eid=f'ack:{o.cid}', kind='ack', t=self.now))
        return o

    def cancel(self, cid):
        o = self.book.orders.get(cid)
        if o is None or o.final or o.status == 'pending_cancel': return o
        self.book.apply(cid, dict(eid=f'creq:{cid}', kind='cancel_req', t=self.now)); o.cancel_eff_t = self.now + self.fill.cancel_latency_s; return o

    def _book_fill(self, o, q, px, fee_rate, t, eid, kind='maker'):
        if q <= EPS: return None
        r = self.book.apply(o.cid, dict(eid=eid, kind='fill', qty=q, px=px, fee=q * px * fee_rate, t=t))
        if not r: return None
        d, notional, fee = r['delta'], r['notional'], r['fee']; sl = o.meta.get('sleeve', 'core')
        if o.side == 'buy': self.cash -= notional + fee; self.btc += d; self.sleeve[sl] = self.sleeve.get(sl, 0.) + d
        else: self.cash += notional - fee; self.btc -= d; self.sleeve[sl] = self.sleeve.get(sl, 0.) - d
        self.fees += fee
        if o.status == 'pending_cancel': self.flags['cancel_race'] += 1                # filled while its cancel was on the way
        self.trades.append(dict(t=t, cid=o.cid, side=o.side, qty=d, px=notional / d if d > EPS else px, fee=fee, kind=kind, role=o.role, plan=o.plan, sleeve=sl,
                                trigger_px=o.trigger_px))
        if o.final and o.cid in self.oco:
            # a target and a stop on the same lot are one-cancels-the-other: when one is done the other ends at once in the simulation
            # (live, the bot cancels it and caps every sell by the lot's own BTC, so a late fill of the other leg cannot sell more)
            other = self.oco.pop(o.cid); self.oco.pop(other, None); x = self.book.orders.get(other)
            if x is not None and not x.final: self.book.apply(other, dict(eid=f'oco:{other}', kind='cancel_ack', t=t, cum=x.filled))
        return r

    def _held(self, o):
        """A sell never sells more than its own part of the account holds (the core's BTC is not the range lot's)."""
        return max(min(self.btc, self.sleeve.get(o.meta.get('sleeve', 'core'), 0.)), 0.)

    def pair(self, a, b):
        self.oco[a] = b; self.oco[b] = a

    def _levels(self):
        bl, sl, st = -1e300, 1e300, -1e300
        for o in self.book.live():
            if o.kind == 'limit' and o.price:
                if o.side == 'buy': bl = max(bl, o.price * (1 + 1e-9))
                else: sl = min(sl, o.price * (1 - 1e-9))
            elif o.kind == 'stop' and o.stop: st = max(st, o.stop)
            elif o.kind == 'market': bl = 1e300                                   # act at the next candle
        return bl, sl, st

    def run_until(self, T, up_watch=None, dn_watch=None, stop_on_fill=False):
        """Process the candles that start before time T. Returns the events; stops early after the first candle that crosses a watch level
        (event 'watch', the time = that candle's end), so the strategy can decide again at once."""
        evs = []; T = float(T); n = len(self.t); uw = 1e300 if up_watch is None else float(up_watch); dw = -1e300 if dn_watch is None else float(dn_watch)
        while self.j < n and self.t[self.j] < T:
            jT = int(np.searchsorted(self.t, int(math.ceil(T)), side='left')); live = self.book.live(); t_j = float(self.t[self.j])
            # an order becoming active later, and every cancel or expiry still to apply (also one due at or before this candle's start:
            # the candle is then processed; 9.9.6 review: one dropped here stayed live until a price touched it)
            sched = [o.active_t for o in live if o.active_t > t_j] + [x for o in live for x in (o.cancel_eff_t, o.expire_t) if x is not None]
            lim = jT if not sched else min(jT, int(np.searchsorted(self.t, int(math.ceil(min(sched))), side='left')))
            lim = max(lim, self.j)
            if any(o.kind == 'market' and o.active_t <= t_j for o in live): jj = self.j
            else:
                bl, sl, st = self._levels(); jj = int(_scan(self.l, self.h, self.j, lim, bl, sl, st, uw, dw))
            if jj >= jT: self.j = jT; break
            ev_ = self._candle(jj); evs.extend(ev_); self.j = jj + 1; self.now = float(self.t[jj] + self.dt)
            if self.h[jj] >= uw or self.l[jj] <= dw:
                evs.append(dict(kind='watch', t=self.now, hi=float(self.h[jj]), lo=float(self.l[jj]))); return evs
            if stop_on_fill and any(e['kind'] in ('fill', 'stop', 'stop_triggered', 'cancelled', 'expired') for e in ev_): return evs     # the plan reacts in the same minute
        self.now = max(self.now, T)
        return evs

    def _candle(self, j):
        """Everything that happens inside one candle, in a fixed order: cancels that took effect at its start, expiries, market orders,
        then limit and stop fills by the fill model; a target and a stop both reached inside it are resolved by the ambiguity rule."""
        t0 = float(self.t[j]); t1 = t0 + self.dt; o_, h_, l_, c_ = self.o[j], self.h[j], self.l[j], self.c[j]; F = self.fill; evs = []
        for o in list(self.book.live()):
            if F.name == 'script' and o.status == 'pending_cancel': continue           # the answer comes as a message (inject 'cancel_ack')
            if o.cancel_eff_t is not None and o.cancel_eff_t <= t0:
                self.book.apply(o.cid, dict(eid=f'cack:{o.cid}', kind='cancel_ack', t=o.cancel_eff_t, cum=o.filled)); evs.append(dict(kind='cancelled', t=o.cancel_eff_t, cid=o.cid))
            elif o.expire_t is not None and o.expire_t <= t0:
                self.book.apply(o.cid, dict(eid=f'exp:{o.cid}', kind='expire', t=o.expire_t)); evs.append(dict(kind='expired', t=o.expire_t, cid=o.cid))
        live = [o for o in self.book.live() if o.active_t <= t0]
        if F.name == 'script':                               # fills are separate events (inject); prices only trigger stops and watches
            for o in live:
                if o.kind == 'stop' and o.stop and l_ <= o.stop and o.trigger_px is None:
                    o.trigger_px = float(o.stop); o.meta['triggered_t'] = t0; evs.append(dict(kind='stop_triggered', t=t0, cid=o.cid, trigger=o.trigger_px))
            return evs
        for o in [x for x in live if x.kind == 'market']:
            px = o_ * (1 + F.taker_cost()) if o.side == 'buy' else o_ * (1 - F.taker_cost()); q = o.open_qty
            if o.side == 'buy': q = min(q, max(self.cash, 0.) / (px * (1 + F.ft)))
            else: q = min(q, self._held(o))
            if q > EPS: self._book_fill(o, q, px, F.ft, t0, f'mkt:{o.cid}', 'taker'); evs.append(dict(kind='fill', t=t0, cid=o.cid, taker=True))
            if not o.final: self.book.apply(o.cid, dict(eid=f'ioc:{o.cid}', kind='cancel_ack', t=t0, cum=o.filled)); evs.append(dict(kind='ioc_rest_cancelled', t=t0, cid=o.cid))
        hit_t = [o for o in live if o.kind == 'limit' and o.side == 'sell' and o.price and h_ >= o.price * (1 + (0. if F.touch_full else (F.eps_part if F.eps_part is not None else F.eps_full)))]
        hit_s = [o for o in live if o.kind == 'stop' and o.stop and l_ <= o.stop]
        pair = [(a, b) for a in hit_t for b in hit_s if self.oco.get(a.cid) == b.cid]
        order_ = []
        if pair:
            self.flags['ambiguous'] += len(pair)
            for a, b in pair: a.flags.append('same_candle_unknown_order'); b.flags.append('same_candle_unknown_order')
            first = 'stop' if self.amb == 'adverse' else 'target'; evs.append(dict(kind='ambiguous', t=t0, pairs=[(a.cid, b.cid) for a, b in pair], first=first))
        stops_first = bool(pair) and self.amb == 'adverse'
        groups = (hit_s, [o for o in live if o.kind == 'limit']) if stops_first else ([o for o in live if o.kind == 'limit'], hit_s)
        for grp in groups:
            for o in grp:
                if o.final: continue
                if o.kind == 'stop':
                    o.trigger_px = float(o.stop); ex = min(float(o.stop), o_) * (1 - F.taker_cost()); q = min(o.open_qty, self._held(o))
                    if o_ < o.stop: self.flags['gap_stop'] += 1
                    o.exec_px = ex
                    if q > EPS: self._book_fill(o, q, ex, F.ft, t0, f'stop:{o.cid}', 'taker'); evs.append(dict(kind='stop', t=t0, cid=o.cid, trigger=o.trigger_px, exec=ex))
                    if not o.final: self.book.apply(o.cid, dict(eid=f'stopend:{o.cid}', kind='cancel_ack', t=t0, cum=o.filled))
                    continue
                P = o.price; q = 0.
                if o.side == 'buy':
                    thr = (P * (1 - F.eps_full)) if not F.touch_full else P
                    if l_ <= thr: q = o.open_qty
                    elif F.eps_part is not None and l_ <= P * (1 - F.eps_part): q = o.open_qty * F.part_frac; self.flags['partial'] += 1
                    elif l_ <= P: self.flags['touch_no_fill'] += 1
                    q = min(q, max(self.cash, 0.) / (P * (1 + F.fm))) if q > EPS else 0.
                else:
                    thr = (P * (1 + F.eps_full)) if not F.touch_full else P
                    if h_ >= thr: q = o.open_qty
                    elif F.eps_part is not None and h_ >= P * (1 + F.eps_part): q = o.open_qty * F.part_frac; self.flags['partial'] += 1
                    elif h_ >= P: self.flags['touch_no_fill'] += 1
                    q = min(q, self._held(o)) if q > EPS else 0.
                if q > EPS: self._book_fill(o, q, P, F.fm, t0, f'lim:{o.cid}:{j}'); evs.append(dict(kind='fill', t=t0, cid=o.cid, qty=q, px=P))
        return evs

    def value(self, px=None): return self.cash + self.btc * (self.mid() if px is None else px)

    def inject(self, cid, kind, **ev):
        """An exchange message, separate from the prices: kind 'fill' (qty, px, fee optional, eid), 'snapshot' (status, cum, avg), 'cancel_ack'
        (cum), 'reject', 'expire'. The account follows the quantity the book accepts, so a duplicate or a late message changes nothing."""
        o = self.book.orders[cid]; F = self.fill; ev = dict(ev, kind=kind, t=ev.get('t', self.now)); ev.setdefault('eid', f'inj:{cid}:{kind}:{ev.get("qty", ev.get("cum"))}:{ev["t"]}')
        if kind == 'fill':
            ev.setdefault('fee', float(ev['qty']) * float(ev['px']) * (F.ft if o.kind in ('market', 'stop') else F.fm))
            if o.kind == 'stop' and o.exec_px is None: o.exec_px = float(ev['px'])
        r = self.book.apply(cid, ev)
        if r:
            d, notional, fee = r['delta'], r['notional'], r['fee']; sl = o.meta.get('sleeve', 'core')
            if o.side == 'buy': self.cash -= notional + fee; self.btc += d; self.sleeve[sl] = self.sleeve.get(sl, 0.) + d
            else: self.cash += notional - fee; self.btc -= d; self.sleeve[sl] = self.sleeve.get(sl, 0.) - d
            self.fees += fee
            if o.status == 'pending_cancel' or kind == 'cancel_ack' and d > EPS: self.flags['cancel_race'] += 1
            self.trades.append(dict(t=ev['t'], cid=cid, side=o.side, qty=d, px=notional / d if d > EPS else ev.get('px'), fee=fee, kind='event', role=o.role, plan=o.plan,
                                    sleeve=sl, trigger_px=o.trigger_px))
            if o.final and cid in self.oco:
                other = self.oco.pop(cid); self.oco.pop(other, None); x = self.book.orders.get(other)
                if x is not None and not x.final: self.book.apply(other, dict(eid=f'oco:{other}', kind='cancel_ack', t=ev['t'], cum=x.filled))
        return r


# ---------------------------------------------------------------- the planner's evaluation on paths
# program: a numeric vector (see PROG) so numba gets plain arrays
PROG = ('side', 'qty', 'now_frac', 'lim_mode', 'lim_rel', 'reprice', 'lim_from', 'lim_to', 'fallback', 'tp_rel', 'sl_rel', 'exit_step', 'mark_step', 'arm_lag', 'pos0', 'avg0')


def program(side=1, qty=0., now_frac=0., lim_mode=0, lim_rel=0., reprice=3, lim_from=1, lim_to=0, fallback=0, tp_rel=np.nan, sl_rel=np.nan, exit_step=-1,
            mark_step=0, arm_lag=1, pos0=0., avg0=0.):
    """side +1 buy / -1 sell. qty in BTC. now_frac: share bought or sold at once (taker). lim_mode 0 none, 1 a limit at ref x exp(lim_rel),
    2 a limit pegged to the best price (bid for a buy, ask for a sell), moved every `reprice` steps. The limit is live from step lim_from to
    lim_to; then the rest is cancelled (fallback 0) or done at the market (fallback 1). After a buy fills: a target sell at
    entry-ref x exp(tp_rel) (maker), a stop at exp(sl_rel) (taker), a time exit at exit_step (taker); armed arm_lag steps after the fill.
    mark_step: the step at which every result is valued. pos0/avg0: a lot already held (its BTC is in the btc given to evaluate) that the
    same exits manage from the first step: holding a position with its target, stop and time exit is a program too."""
    return np.array([side, qty, now_frac, lim_mode, lim_rel, reprice, lim_from, lim_to, fallback, tp_rel, sl_rel, exit_step, mark_step, arm_lag, pos0, avg0], np.float64)


@njit(cache=False)
def _eval(c, h, l, ref, cash0, btc0, P, eps_full, eps_part, part_frac, touch, hs, slip, fm, ft, adverse):
    N, n1 = c.shape; out = np.zeros((N, 9))
    side = P[0]; Q = P[1]; nowf = P[2]; mode = int(P[3]); lrel = P[4]; rep = max(int(P[5]), 1); a0 = int(P[6]); a1 = int(P[7]); fb = int(P[8])
    tp = P[9]; sl = P[10]; xs = int(P[11]); mk = min(int(P[12]), n1 - 1); lag = max(int(P[13]), 0); tk = hs + slip
    for p in range(N):
        cash = cash0; btc = btc0; filled = 0.; spent = 0.; fstep = -1; ex = 0; amb = 0; vmin = 1e300; xmax = 0.
        q_now = Q * nowf
        if q_now > 0.:
            if side > 0:
                px = ref * (1. + tk); cash -= q_now * px * (1. + ft); btc += q_now; filled += q_now; spent += q_now * px; fstep = 0
            else:
                q_now = min(q_now, btc); px = ref * (1. - tk); cash += q_now * px * (1. - ft); btc -= q_now; filled += q_now; spent += q_now * px; fstep = 0
        rest = Q - q_now; lim = 0.; pos = filled if side > 0 else 0.; armed = -1
        p0 = P[14]; a0v = P[15]
        if p0 > 0.:
            pos += p0; filled += p0; spent += p0 * a0v; armed = lag
        if mode == 1: lim = ref * math.exp(lrel)
        for k in range(1, mk + 1):
            pk = ref * math.exp(c[p, k]); hk = ref * math.exp(h[p, k]); lk = ref * math.exp(l[p, k]); pprev = ref * math.exp(c[p, k - 1])
            if mode == 2 and (k == a0 or (k - a0) % rep == 0): lim = pprev * (1. - hs) if side > 0 else pprev * (1. + hs)
            # the entry limit
            if mode > 0 and rest > 1e-12 and k >= a0 and k <= a1:
                q = 0.
                if side > 0:
                    thr = lim if touch else lim * (1. - eps_full)
                    if lk <= thr: q = rest
                    elif eps_part >= 0. and lk <= lim * (1. - eps_part): q = rest * part_frac
                    q = min(q, max(cash, 0.) / (lim * (1. + fm)))
                    if q > 1e-12:
                        cash -= q * lim * (1. + fm); btc += q; rest -= q; filled += q; spent += q * lim; pos += q
                        if fstep < 0: fstep = k
                        if armed < 0: armed = k + lag
                else:
                    thr = lim if touch else lim * (1. + eps_full)
                    if hk >= thr: q = rest
                    elif eps_part >= 0. and hk >= lim * (1. + eps_part): q = rest * part_frac
                    q = min(q, btc)
                    if q > 1e-12:
                        cash += q * lim * (1. - fm); btc -= q; rest -= q; filled += q; spent += q * lim
                        if fstep < 0: fstep = k
            if k == a1 and rest > 1e-12 and fb == 1:
                if side > 0:
                    px = pk * (1. + tk); q = min(rest, max(cash, 0.) / (px * (1. + ft)))
                    cash -= q * px * (1. + ft); btc += q; rest -= q; filled += q; spent += q * px; pos += q
                    if fstep < 0: fstep = k
                    if armed < 0: armed = k + lag
                else:
                    q = min(rest, btc); px = pk * (1. - tk); cash += q * px * (1. - ft); btc -= q; rest -= q; filled += q; spent += q * px
            if k == a1: rest = 0.
            # the exits of a buy (target, stop, time), on the quantity really bought
            if side > 0 and pos > 1e-12 and armed >= 0 and k >= armed and ex == 0:
                avg = spent / filled if filled > 0 else ref
                tgt = avg * math.exp(tp) if tp == tp else 1e300; stp = avg * math.exp(sl) if sl == sl else -1e300
                hit_t = hk >= (tgt if touch else tgt * (1. + eps_full)); hit_s = lk <= stp
                if hit_t and hit_s:
                    amb = 1
                    if adverse: hit_t = False
                    else: hit_s = False
                if hit_s:
                    px = min(stp, pprev) * (1. - tk); cash += pos * px * (1. - ft); btc -= pos; pos = 0.; ex = 2
                elif hit_t:
                    cash += pos * tgt * (1. - fm); btc -= pos; pos = 0.; ex = 1
                elif xs > 0 and k >= xs:
                    px = pk * (1. - tk); cash += pos * px * (1. - ft); btc -= pos; pos = 0.; ex = 3
            v = cash + btc * pk
            if v < vmin: vmin = v
            x = btc * pk + (rest * lim if side > 0 and mode > 0 and rest > 0 else 0.)
            if x > xmax: xmax = x
        pend = ref * math.exp(c[p, mk])
        fq = filled - p0
        out[p, 0] = cash + btc * pend; out[p, 1] = fq / Q if Q > 0 else 0.; out[p, 2] = fstep; out[p, 3] = ex; out[p, 4] = amb
        out[p, 5] = vmin; out[p, 6] = xmax; out[p, 7] = cash; out[p, 8] = (spent - p0 * a0v) / fq if fq > 1e-12 else np.nan
    return out


def evaluate(ps, prog, fill, cash, btc, adverse=True, base=None):
    """One action program on every path of the PathSet, and waiting on the same paths. Returns per-action numbers in dollars: the expected
    result against waiting, the chance of a full, partial or no fill, the 5% worst result, the largest exposure, the cash left, and what
    happened after a fill (target, stop, time exit, same-step unknown)."""
    if ps.c is None: return None
    P = np.asarray(prog, np.float64).copy(); mk = int(P[12]) if P[12] > 0 else ps.n; P[12] = min(mk, ps.n)
    if P[7] <= 0: P[7] = P[12]
    ep = -1. if fill.eps_part is None else float(fill.eps_part)
    R = _eval(ps.c.astype(np.float64), ps.h.astype(np.float64), ps.l.astype(np.float64), ps.ref, float(cash), float(btc), P, float(fill.eps_full), ep,
              float(fill.part_frac), bool(fill.touch_full), float(fill.hs), float(fill.slip), float(fill.fm), float(fill.ft), bool(adverse))
    bc, bb = (cash, btc) if base is None else base                  # waiting is valued from the state before any trade of this action
    wait = bc + bb * ps.ref * np.exp(ps.c[:, int(P[12])].astype(np.float64)); d = R[:, 0] - wait; fr = R[:, 1]
    full = fr >= 1 - 1e-9; none = fr <= 1e-9; ex = R[:, 3]
    v0 = bc + bb * ps.ref
    return dict(ev=float(d.mean()), ev_se=float(d.std() / math.sqrt(len(d))), p_full=float(full.mean()), p_part=float((~full & ~none).mean()), p_none=float(none.mean()),
                q05=float(np.quantile(d, .05)), q50=float(np.median(d)), worst_value=float(np.quantile(R[:, 5], .05) - v0), max_exposure=float(np.quantile(R[:, 6], .95)),
                cash_left=float(np.quantile(R[:, 7], .05)), p_tp=float((ex == 1).mean()), p_sl=float((ex == 2).mean()), p_time=float((ex == 3).mean()),
                p_ambiguous=float(R[:, 4].mean()), ev_if_filled=float(d[~none].mean()) if (~none).any() else None, ev_if_not=float(d[none].mean()) if none.any() else None,
                avg_fill=float(np.nanmean(R[:, 8])) if (~none).any() else None, n=int(len(d)), _d=d)
