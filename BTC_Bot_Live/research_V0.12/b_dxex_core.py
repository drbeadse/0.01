"""research_V0.12 batch DX-EX: the orders and their fills on CEX.IO quotes (PREREG.md section 11, 2.7 L1 to L12; tf28.md TF-EXEC-D; the outputs are made in
b_dxex.py).

ONE ORDER is decided at the start of a UTC hour, minute t0, and rests until the candle of LM minutes that opens there has ended. Which field each step reads:
  price        the OPEN of bid and ask of minute t0: a buy at the bid ('join') or 2 or 5 bp below it, a sell at the ask or 2 or 5 bp above it, on the venue's price step of
               0.1 USD, rounded away from the market (V0.11's B5.2). at = 1 (the order that b_dxex.py calls 'live'): the open of minute t0 + 1
  live         from minute t0 + 1. With at = 0 this is L12: nothing of minute t0 after its open is used, so the order knows no price that decides about it. With at = 1 the order can
               fill in the very minute whose open gives its price: the open comes before that minute's high and low, so it knows none of them, but L12's minute of latency is not there
  quotes       a buy fills in the first live minute whose ask LOW is below its price, a sell whose bid HIGH is above it: the other side came through the order
  bitstamp     a buy fills in the first live minute in which Bitstamp traded and whose LOW is at or below its price less the trade-through, a sell mirrored (L4). The price is
               still the one from CEX.IO: the proxy is asked about the same order
  mark         the mid of the CLOSES of bid and ask of the candle's last minute, and of the last minute one candle later
  decision     the mid of the OPENS of minute t0, for both prices and for a trade at once: the drift and the shortfall start here, so with at = 1 they hold one minute of market movement
               from before the order exists. A markout starts from the order's own price
  end          an order that has not filled buys at the ask CLOSE of the candle's last minute (sells at the bid close)
  at once      the ask OPEN of minute t0 + 1 (bid open for a sell): the first minute in which an order decided at t0 can trade
A minute with a missing quote or without a change of quote for 15 minutes or more (TF0.5) fills nothing under either rule, places no order and gives no mark.
Whether a minute is stale is known when it ends: the two minutes that placements() looks at are over before the order of at = 0 is live; at = 1 needs a fresh minute t0 + 1 as well.

Signs: every number is in bp of the price it starts from. A markout is good for the order when positive; a drift, a cost and a shortfall are bad when positive."""
import sys; sys.dont_write_bytecode = True
import os

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import v12_run as R
import numpy as np
from numba import njit
import lib, b_tf0 as TF0

FRAMES = {'5m': 5, '15m': 15, '1h': 60, '4h': 240, '1d': 1440}; SIDES = ('buy', 'sell'); SG = np.array([1., -1.]); RULES = ('quotes', 'bitstamp'); OFFS = (0., 2e-4, 5e-4); ORDERS = ('join', '2 bp', '5 bp')
DAY0, DAY1 = lib._day(TF0.CEX0), lib._day(TF0.END); HELD = lib._day(TF0.HELD0); DAYS = DAY1 - DAY0
WINDOWS = {'fit': (0, HELD - DAY0), 'held': (HELD - DAY0, DAYS)}                          # days of the axis, never pooled (2.3)
TICK = .1; BP = 1e4; EPS = 1e-12; LONG = max(FRAMES.values())


# ------------------------------------------------------------------ data
def load(stale_min):
    """the minutes 2024-09-30..2025-12-08 on one axis: open, high, low, close of bid and ask, Bitstamp's high, low and 'has a trade'; has = both quotes are there, on = and one of
    them has changed within the last `stale_min` minutes"""
    st = lib.store(); D = {}
    for s, src in (('b', 'cex_bid'), ('a', 'cex_ask')): x, k = TF0.dense(st.alt(src, DAY0, DAY1), 'ohlc', DAY0, DAY1); D.update({s + c: v for c, v in zip('ohlc', x)}); D['has'] = D.get('has', True) & k
    M = st.m1(DAY0, DAY1); (D['hi'], D['lo'], f), k = TF0.dense(dict(em=M['em'], h=M['h'], l=M['l'], f=np.asarray(M['flag'], float)), 'hlf', DAY0, DAY1); D['tr'] = k & (f == 0); D['tr11'] = k & (f != 1)          # traded: as batch CM reads it; as V0.11's B5 did
    q = lib.cex_quotes(DAY0, DAY1); age = np.full(DAYS * 1440, np.inf); age[np.asarray(lib.epoch_min(q.index)) - DAY0 * 1440] = q.stale_min.to_numpy(float); D['on'] = D['has'] & (age < stale_min)
    return D

def price(bid, ask, side, off):
    """the order's price on the venue's price step; `join` is the quote itself. The arithmetic is V0.11's, so that B5.3 can be made again: a buy 2 or 5 bp away can lie one rounding error above its step, and an ask
    exactly at that step then counts as below the price (up to 0.07 percentage points of the fills of a cell on two synthetic worlds, 0.14 of its buys; never at a sell); kept by decision, named in the text"""
    if off == 0.: return bid if side > 0 else ask
    return np.floor(bid * (1. - off) / TICK + 1e-9) * TICK if side > 0 else np.ceil(ask * (1. + off) / TICK - 1e-9) * TICK


# ------------------------------------------------------------------ orders
@njit(cache=False)
def first_fill(t0, P, side, live, last, al, bh, hi, lo, tr, on, tt):
    """per order the first minute after t0, from `live` to `last`, in which it fills by quotes and by Bitstamp; 0: in none of them. tt = 0: Bitstamp only has to trade beyond the price"""
    n = len(t0); k = np.zeros((n, 2), np.int64); N = len(on)
    for i in range(n):
        p = P[i]; b = p * (1. - side * tt); e = EPS * p
        for m in range(live, min(last, N - 1 - t0[i]) + 1):
            t = t0[i] + m
            if not on[t]: continue
            if k[i, 0] == 0 and (al[t] < p if side > 0 else bh[t] > p): k[i, 0] = m
            if k[i, 1] == 0 and tr[t]:
                if tt > 0.: x = lo[t] <= b + e if side > 0 else hi[t] >= b - e
                else: x = lo[t] < p if side > 0 else hi[t] > p
                if x: k[i, 1] = m
            if k[i, 0] > 0 and k[i, 1] > 0: break
    return k

def placements(D, left):
    """the minutes at which orders are placed: every UTC hour whose first minute and the minute before it hold fresh quotes, on days that TF0 left in. Both are known before the order is
    live. A price whose quote is stale, or was when the hour began, is no price"""
    t = np.arange(0, DAYS * 1440, 60); on = D['on']; return t[on[t] & on[np.maximum(t - 1, 0)] & (t > 0) & left[t // 1440]]

def orders(D, t0, live=1, tt=1e-4, last=LONG - 1, at=0):
    """price[side, offset, order] and fill minute k[side, offset, order, rule]; the longest candle's life holds every shorter one: an order of LM minutes has filled when 0 < k < LM.
    at: the minute whose open gives the price"""
    P = np.stack([np.stack([price(D['bo'][t0 + at], D['ao'][t0 + at], s, o) for o in OFFS]) for s in SG]); k = np.zeros((2, len(OFFS), len(t0), 2), np.int64)
    for i, s in enumerate(SG):
        for j in range(len(OFFS)): k[i, j] = first_fill(t0, P[i, j], s, live, last, D['al'], D['bh'], D['hi'], D['lo'], D['tr'], D['on'], float(np.asarray(tt)))
    return P, k

def passed(D, t0, P):
    """how the market stands when the orders of minute t0 go live, at the open of t0 + 1. Per side and offset: whether the other side has already come through the price, and by how many bp. A real order
    would then trade at once and at that better quote, or be refused as post-only; the registered rule fills it at its own price"""
    f = np.minimum(t0 + 1, len(D['on']) - 1); q = np.stack([D['ao'][f], D['bo'][f]])[:, None]; g = SG[:, None, None] * (1. - q / P) * BP; return D['on'][f] & (g > EPS), g

def inside(t0, LM):
    """0 for the fit window, 1 for the held one, -1 for neither: the order's candle and the one after it have to end inside the window (2.3, L11)"""
    e = t0 + 2 * LM; w = np.full(len(t0), -1)
    for i, (a, b) in enumerate(WINDOWS.values()): w[(t0 >= a * 1440) & (e <= b * 1440)] = i
    return w

def member(D, t0, LM):
    """inside(), and -1 for an order whose candle has a minute without a quote"""
    w = inside(t0, LM); c = np.r_[0, np.cumsum(D['has'])]; k = np.minimum(t0 + LM, len(D['has'])); w[c[k] - c[t0] != LM] = -1; return w

def results(D, t0, LM, P, k):
    """per side, offset, order and rule, in bp: F filled within the candle; mk, mk2 = the markout at the candle's end and one candle later (a filled order); dr = the drift from the mid at the decision (the opens of t0, whatever
    minute gave the price) to the candle's end; sf = the shortfall against the mid at the decision when what has not filled trades at the candle's end; once[side, order] = the same for a trade at once; ps = the
    market had passed the price before the order was live. m1, m2: the two marks are fresh"""
    on = D['on']; n = len(on); e1 = t0 + LM - 1; e2 = np.minimum(t0 + 2 * LM - 1, n - 1); m1 = on[np.minimum(e1, n - 1)] & (e1 < n); e1 = np.minimum(e1, n - 1); m2 = on[e2] & (t0 + 2 * LM <= n); m0 = (D['bo'][t0] + D['ao'][t0]) / 2.; M1, M2 = ((D['bc'][e] + D['ac'][e]) / 2. for e in (e1, e2)); s = SG[:, None, None, None]
    F = (k > 0) & (k < LM); p = P[..., None]; end = np.stack([D['ac'][e1], D['bc'][e1]])[:, None, :, None]; f = np.minimum(t0 + 1, n - 1); touch = np.stack([D['ao'][f], D['bo'][f]]); z = lambda x, ref: s * (x / ref - 1.) * BP; m0_ = m0[None, None, :, None]
    return dict(F=F, ps=passed(D, t0, P)[0][..., None], m1=m1, m2=m2, mk=z(M1[None, None, :, None], p), mk2=z(M2[None, None, :, None], p), dr=np.broadcast_to(z(M1[None, None, :, None], m0_), (2, 1, len(t0), 1)), sf=np.where(F, z(p, m0_), z(end, m0_)), once=SG[:, None] * (touch / m0 - 1.) * BP, once_ok=on[f])

COLS = ('n', 'fill', 'm', 'mf', 'mk', 'm2f', 'mk2', 'mu', 'dr', 'sf', 'once', 'once_n', 'ps', 'fr'); NC = len(COLS); I_ = {c: i for i, c in enumerate(COLS)}
def day_sums(x, day, use, groups, ng, nd):
    """E[group, offset, rule, day, column] over the orders in `use`. groups: a list of (side or None for both, group number of every order)"""
    E = np.zeros((ng, len(OFFS), 2, nd, NC)); d = day[use]; m1, m2 = x['m1'][use], x['m2'][use]
    for i in range(2):
        for j in range(len(OFFS)):
            for r in range(2):
                g = lambda k: np.broadcast_to(x[k], x['F'].shape)[i, j][use, r]; F = g('F'); o = x['once'][i][use]; ok = m1 & x['once_ok'][use]
                V = np.stack([np.ones(len(d)), F, m1, F & m1, np.where(F & m1, g('mk'), 0.), F & m2, np.where(F & m2, g('mk2'), 0.), ~F & m1, np.where(~F & m1, g('dr'), 0.), np.where(m1, g('sf'), 0.), np.where(ok, o, 0.), ok, g('ps'), F & ~g('ps')], 1)
                for s, q in groups:
                    if s in (None, i):
                        z = q[use] * nd + d
                        for c in range(NC): E[:, j, r, :, c] += np.bincount(z, V[:, c], ng * nd).reshape(ng, nd)
    return E

STATS = ('fill_rate', 'markout_close_bp', 'markout_one_candle_later_bp', 'unfilled_share', 'drift_unfilled_bp', 'cost_as_written_bp', 'cost_weighted_bp', 'shortfall_bp', 'at_once_bp', 'passed_before_live', 'fill_rate_if_passed_are_refused')
def stats(S):
    """the statistics from sums (... x NC). cost as written: tf28.md's P(no fill) x E[drift | no fill] - E[markout | fill]; weighted: the markout also times P(fill), which makes it a mean per
    order; shortfall: against the mid at the decision, what did not fill traded at the candle's end; refused: an order whose price the market has passed when it goes live counts as not filled (post-only).
    A mean over no order is NaN; a share of 0 needs no mean behind it"""
    c = lambda k: S[..., I_[k]]
    with np.errstate(invalid='ignore', divide='ignore'):
        no = c('dr') / c('m'); mk = c('mk') / c('mf')
        return np.stack([c('fill') / c('n'), mk, c('mk2') / c('m2f'), c('mu') / c('m'), c('dr') / c('mu'), no - mk, no - c('mk') / c('m'), c('sf') / c('m'), c('once') / c('once_n'), c('ps') / c('n'), c('fr') / c('n')], -1)


# ------------------------------------------------------------------ the scatter from day to day
def scatter(a, b, day):
    """of the paired difference a - b of two policies on the same orders: its mean over days, the standard deviation of the UTC-day means and their correlation from one day to the next (days that
    follow each other only)"""
    m = np.isfinite(a) & np.isfinite(b); d = day[m]; x = (a - b)[m]; o = dict(orders=int(m.sum()), days=0, mean_of_days_bp=None, sd_of_days_bp=None, lag1=None)
    if not len(d): return o
    n = np.bincount(d); k = np.flatnonzero(n); y = np.bincount(d, x)[k] / n[k]; o.update(days=len(k), mean_of_days_bp=float(y.mean())); s = np.diff(k) == 1
    if len(k) > 1: o['sd_of_days_bp'] = float(y.std(ddof=1))
    if s.sum() > 2 and y[:-1][s].std() > 0 and y[1:][s].std() > 0: o['lag1'] = float(np.corrcoef(y[:-1][s], y[1:][s])[0, 1])
    return o


if __name__ == '__main__': print(__doc__)
