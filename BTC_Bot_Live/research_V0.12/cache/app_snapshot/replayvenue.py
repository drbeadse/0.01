"""V0.06 (the research, package 3): a venue that plays the recorded CEX.IO market to the executor (livebot.LiveBot), so a change in how
orders are placed is tested on the real book before it touches money.

What it plays
  The recorder's CEX.IO files (data/record/cex/YYYY-MM-DD_book10s.csv.gz: best bid and ask, five levels a side, every 15 s;
  YYYY-MM-DD_trades1s.csv.gz: per second (CEX.IO: every 30 s) low, high, and the volume taken by buyers and by sellers), or the same rows
  handed in a list (the tests). The clock is the replay's: step(t) moves it, and quote() answers with the book row in force at t.

How a resting order fills (a queue, not a touch)
  A buy resting at price p waits behind what stood at p when it was placed (the size at that level, from the book; nothing if p improves
  the best bid). Seller-initiated volume that trades at or below p (the second's low is under p: all of that second's sell volume; the
  low equals p: half of it) first eats the queue ahead, then fills the order, piece by piece (partial fills). A sell mirrors it with buyer
  volume and the high. An order that crosses the book fills at once at the touch, at the taker fee, up to the size shown at the touch
  (the rest walks to the next level). SimVenue (the paper venue) fills a resting order whole once the price trades 0.02% through it.

What it refuses, in CEX.IO's own words
  post-only that would take liquidity; below the minimum (minOrderAmountCcy1 check failed ... less than minOrderAmountCcy1 <min>);
  not enough balance (Insufficient funds); more than `max_orders_day` orders in a UTC day (Too many orders).

A record only of a replay: it never talks to an exchange."""
import bisect, gzip, os, time

import livebot as LB


def _read(path, cols):
    rows = []
    try:
        with gzip.open(path, 'rt', encoding='utf-8') as f:
            hd = f.readline().strip().split(','); ix = [hd.index(c) if c in hd else None for c in cols]
            for x in f:
                r = x.rstrip('\n').split(',')
                try: rows.append(tuple(float(r[i]) if i is not None and r[i] != '' else None for i in ix))
                except Exception: pass
    except Exception: pass
    return rows


BOOK_COLS = ('t', 'bid', 'ask', 'bq1', 'aq1', 'b1', 'a1')
TRADE_COLS = ('t', 'l', 'h', 'buy', 'sell')


def load_days(home, days, venue='cex'):
    """the book and trade rows of the given UTC days, in time order"""
    B, T = [], []
    for d in days:
        B += _read(os.path.join(home, 'data', 'record', venue, f'{d}_book10s.csv.gz'), BOOK_COLS)
        T += _read(os.path.join(home, 'data', 'record', venue, f'{d}_trades1s.csv.gz'), TRADE_COLS)
    return sorted(B), sorted(T)


class ReplayVenue(LB.SimVenue):
    kind = 'replay'

    def __init__(self, book_rows, trade_rows, limits=None, fm=0., ft=.0025, bal=None, max_orders_day=200, t0=None):
        """book_rows: (t, bid, ask, bid_size, ask_size[, b1, a1]); trade_rows: (t, low, high, buy_volume, sell_volume)"""
        self.B = sorted(book_rows); self.T = sorted(trade_rows); self.BT = [r[0] for r in self.B]; self.TT = [r[0] for r in self.T]
        self.now = float(t0 if t0 is not None else (self.B[0][0] if self.B else time.time())); self._ti = bisect.bisect_right(self.TT, self.now)
        super().__init__(self._quote, limits or LB.Limits(None), fm, ft, state=dict(bal=dict(bal or {'USD': 1000., 'BTC': 0.}), ords={}), clock=lambda: self.now)
        self.max_day = int(max_orders_day); self.day_n = {}; self.cancels = []; self.placed = []

    # ---- the clock and the book
    def _row(self):
        i = bisect.bisect_right(self.BT, self.now) - 1
        return self.B[max(i, 0)] if self.B else (self.now, 0., 0., 0., 0.)

    def _quote(self):
        r = self._row(); return dict(bid=r[1], ask=r[2], last=(r[1] + r[2]) / 2, t=self.now)

    def step(self, t):
        """move the clock to t: every trade row between the last step and t is matched against the resting orders"""
        t = float(t)
        j = bisect.bisect_right(self.TT, t)
        for k in range(self._ti, j): self._trade(self.T[k])
        self._ti = max(self._ti, j); self.now = t
        for o in self.ords.values():
            if o['status'] == 'open' and o.get('expire') and self.now * 1000 >= o['expire']: o['status'] = 'expired'

    def _match(self, q):          # SimVenue's touch fill is replaced by the queue (step/_trade)
        self.lo = q['bid']; self.hi = q['ask']

    def _trade(self, tr):
        t, lo, hi, vb, vs = (tr + (None,) * 5)[:5]
        for o in sorted(self.ords.values(), key=lambda o: o['t']):
            if o['status'] != 'open' or o.get('stop') or o['t'] > t: continue
            p = float(o['price']); left = o['qty'] - o['filled']
            if o['side'] == 'buy' and lo is not None and vs:
                v = float(vs) if lo < p else (float(vs) * .5 if abs(lo - p) < 1e-9 else 0.)
            elif o['side'] == 'sell' and hi is not None and vb:
                v = float(vb) if hi > p else (float(vb) * .5 if abs(hi - p) < 1e-9 else 0.)
            else: v = 0.
            if v <= 0: continue
            q_ = float(o.get('queue') or 0.)
            if q_ > 0: eat = min(q_, v); o['queue'] = q_ - eat; v -= eat
            if v > 1e-12: self._fill(o, min(left, v), p, self.fm)

    # ---- orders
    def place(self, cid, side, otype, qty, price=None, tif=None, expire_ms=None, extra=None):
        self._call(); side = side.lower(); r = self._row(); extra = extra or {}; d = time.strftime('%Y-%m-%d', time.gmtime(self.now))
        if cid in self.ords: return dict(self.ords[cid])
        o = dict(cid=cid, side=side, type=otype, qty=qty, price=price, tif=tif, expire=expire_ms, status='open', filled=0., quote=0., avg=None, fee=0., quote_spent=0., t=self.now,
                 reject=None, stop=None, armed=False, queue=0.)
        hu, hb = self._holds()                              # what the orders already resting hold (not this one)
        self.ords[cid] = o; self.placed.append((self.now, cid, side, price, qty))
        bid, ask, bq, aq = r[1], r[2], (r[3] or 0.), (r[4] or 0.)
        self.day_n[d] = self.day_n.get(d, 0) + 1
        if self.day_n[d] > self.max_day: o.update(status='rejected', reject='Too many orders'); return dict(o)
        ref = price if price is not None else (ask if side == 'buy' else bid)
        if not self.lim.ok(qty, ref):
            o.update(status='rejected', reject=f'minOrderAmountCcy1 check failed: amount {qty} is less than minOrderAmountCcy1 {self.lim.base_min}'); return dict(o)
        cross = otype == 'Market' or (side == 'buy' and price >= ask) or (side == 'sell' and price <= bid)
        if extra.get('postOnly') and otype == 'Limit' and cross: o.update(status='rejected', reject='post-only order would take liquidity'); return dict(o)
        if side == 'buy' and qty * ref * (1 + max(self.fm, self.ft)) > self.bal['USD'] - hu + 1e-9: o.update(status='rejected', reject='Insufficient funds'); return dict(o)
        if side == 'sell' and qty > self.bal['BTC'] - hb + 1e-12: o.update(status='rejected', reject='Insufficient funds'); return dict(o)
        if cross:
            px = ask if side == 'buy' else bid
            if otype != 'Market' and ((side == 'buy' and px > price) or (side == 'sell' and px < price)): px = price
            top = aq if side == 'buy' else bq
            first = min(qty, top) if top > 0 else qty
            self._fill(o, first, px, self.ft)
            if o['filled'] < qty - 1e-12:      # the rest walks one tick deeper (a small book): 2 bp worse
                self._fill(o, qty - o['filled'], px * (1.0002 if side == 'buy' else .9998), self.ft)
            return dict(o)
        if tif == 'IOC': o['status'] = 'cancelled'; return dict(o)
        # the queue ahead: what stood at the order's price when it arrived (nothing if it improves the touch)
        o['queue'] = bq if (side == 'buy' and abs(price - bid) < 1e-9) else (aq if side == 'sell' and abs(price - ask) < 1e-9 else 0.)
        return dict(o)

    def cancel(self, cid):
        self._call(); o = self.ords.get(cid)
        if o and o['status'] == 'open': o['status'] = 'cancelled'; self.cancels.append((self.now, cid))


def run_bot(bot, venue, t_end, every=60.):
    """drive a LiveBot on a replay venue: the clock moves `every` seconds, the bot steps; returns the venue's order counts"""
    bot.venue = venue; bot.clock = lambda: venue.now
    while venue.now < t_end:
        venue.step(venue.now + every); bot.step()
    return dict(placed=len(venue.placed), cancels=len(venue.cancels), filled=sum(1 for o in venue.ords.values() if o['status'] == 'filled'),
                rejected=sum(1 for o in venue.ords.values() if o['status'] == 'rejected'))
