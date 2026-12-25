"""research_V0.12 batch DX-HV: the resting orders of section 7's ladder, how long they wait, how long a lot is held, and how many fills a day there are (PREREG.md sections 7 and 11,
tf28.md TF-HV-D; the outputs are made in b_dxhv.py).

The ladder itself is batch HV's (b_hv_core: its inputs, its bars, its R3 gate; lib_engine.harvest_port). The port reports fills, not orders. order_log() walks once more over the same bars, takes every fill
from the port's own event log and derives from the ladder's state at each close which order rests from the next bar on. It is no second ladder: at every bar the order has to say whether
the port bought, at which level and how; one difference stops the run.

  order    one price that rests. It ends when it fills, when the ladder moves it by more than 0.5% (a new order), or when no order may rest (all lots bought, the meta gate closed, too little cash)
  wait     for the next lot, over every new price: from the first order for that lot to its fill; cut off when a sale changes which lot is the next one, or when no order may rest
  purchase the wait for the next purchase: from the same first orders to the bar in which the ladder buys again, whatever is sold or withdrawn in between. Nothing but the end of the data cuts it.
           Once per purchase: only from the first of the starts that wait for the same purchase
  holding  from the bar in which a lot is bought to the bar in which the last of it is sold at its target
Times run from the close of the bar that places the order (or in which the lot was bought) to the end of the bar of the event, so they are up to 5 minutes long. What has not ended when its window
ends, or when a year begins that TF0 left out, is cut off there (L11): Kaplan-Meier."""
import sys; sys.dont_write_bytecode = True
import math, os

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np, pandas as pd
from numba import njit
import lib, lib_engine as E, b_hv_core as C

MINABS, MINBTC = 10., .00026                                      # the exchange minimum ('cexmin', 2.6)
CAUSES = ('open', 'filled', 'moved', 'withdrawn', 'sold'); OPEN_, FILLED, MOVED, GONE, SOLD = range(5)          # how an order or a wait ends; sold: a lot was sold first, so another lot is the next one
UNITS = {'1h': 60, '4h': 240, '1d': 1440, '1w': 10080}; POINTS = (5, 60, 240, 1440, 10080, 43200, 129600, 525600); QS = (.25, .5, .75, .9)
HORIZON = {'1d': 1440, '1w': 10080, '1M': 43200}                 # a month is 30 days, as in batch HV
START = C.LADDER0; LOT = 50.                                     # USD a lot of R3's record: 1,000 USD in 20 lots


# ------------------------------------------------------------------ ladders
def ladder(B, key, size=1000., fee=0., n=None, share=None, fixed=False, fill='p05', start=START, budget=None):
    """section 7's ladder. n None: the lot rule at an account of `size` USD, as batch HV runs it; else n lots at every close. Returns (what the port gives, the budget)"""
    b = size / 2. if budget is None else budget; eps, rest = C.FILLS[fill]; kw = dict(k5=1., m5=2., w5=1.) if fixed else dict(zip(('k5', 'm5', 'w5'), B.k[fee])); kw.update(dict(nrule=1) if n is None else dict(nrule=0, Nfix=n))
    return E.harvest_port(B.b5, B.vol, gate5=B.meta, budget=b, fee_m=fee + C.COST, half5=B.half, size5=share, eps=eps, floor=C.floor_of(fee), rest=rest, start=start, key=key, **kw), b

def with_lots(B, key, n, **k):
    """the ladder with n lots at every close: 50 USD a lot as in R3's record, doubled until n lots of the exchange minimum fit into its value at every close. How far the value of a run falls
    short says how often to double before the next one"""
    b = LOT * n
    while True:
        r, b = ladder(B, key, n=n, budget=b, **k); d = r['daily']; short = float((np.maximum(MINABS, MINBTC * B.close.reindex(d.index).to_numpy(float)) * 1.02 * n / d.value.to_numpy()).max())
        if short <= 1.: return r, b
        b *= 2 ** max(1, int(math.log2(short)))
        if b > 1e12: raise RuntimeError(f'{n} lots of the exchange minimum never fit')


# ------------------------------------------------------------------ the orders behind the fills
@njit(cache=False)
def _orders(O, L, C_, V, half, vol, gate, size, k, widen, s, e, cash, eps, cap, nrule, Nfix, nmax, eb, es, eq, eu, ep, ei, el, eh):
    """see order_log. Returns (bar of the first difference to the port or -1, orders: placed, level, how, lots held, ended, cause; waits: first placed, lots held, ended, cause; fills refused)"""
    qty = np.zeros(nmax + 1); ent = np.zeros(nmax + 1); lid = np.zeros(nmax + 1, np.int64); nl = 0; anchor = C_[s]; kind = 0; R = 0.; Z = 0.; ON = 0; p = 0; m = len(eb); refused = 0
    A = [(0, 0., 0, 0, 0, 0)][:0]; W = [(0, 0, 0, 0)][:0]; at = -1; an = 0; w0 = -1; wn = 0          # an: the lots held when the resting order was placed
    for t in range(s, e):
        sold = False
        while p < m and eb[p] == t and es[p] < 0:
            j = 0
            while j < nl and lid[j] != ei[p]: j += 1
            if j == nl: return t, A, W, refused
            qty[j] -= eq[p]; cash += eu[p]; p += 1
            if qty[j] <= 1e-12:
                for i in range(j, nl - 1): qty[i] = qty[i + 1]; ent[i] = ent[i + 1]; lid[i] = lid[i + 1]
                nl -= 1; sold = True
        if nl == 0: anchor = max(anchor, C_[t])
        if sold and w0 >= 0: W.append((w0, wn, t, 4)); w0 = -1                                 # the next lot is another one now
        buy = False
        if kind > 0 and V[t] > 0 and nl < ON and cash > 1e-9 and (kind == 2 or L[t] < R * (1 - eps)):
            px = R if kind == 1 else O[t] * (1 + half[t]); z = min(Z, cash); buy = z >= max(MINABS, MINBTC * px) and cap * V[t] * px >= .2 * z; refused += not buy
        has = p < m and eb[p] == t
        if buy != has or (has and (es[p] < 0 or el[p] != R or eh[p] != kind)): return t, A, W, refused
        if has:
            qty[nl] = eq[p]; ent[nl] = ep[p]; lid[nl] = ei[p]; cash -= eu[p]; p += 1; A.append((at, R, kind, an, t, 1)); at = -1
            if w0 >= 0: W.append((w0, wn, t, 1)); w0 = -1
            nl += 1; kind = 0
        new = 0; lv = 0.; z = 0.; N = Nfix
        if t + 1 < e:
            b = t + 1; LV = 0.
            for j in range(nl): LV += qty[j] * C_[t]
            val = cash + LV; mn = max(MINABS, MINBTC * C_[t]); v = vol[b]
            if nrule == 1: N = max(0, min(nmax, int(val / (mn * 1.02))))
            if v == v and nl < N and cash > 1e-9 and gate[b] and size[b] > 0:
                ref = anchor if nl == 0 else ent[nl - 1]; lv = ref * (1 - min(.6, max(k[b] * v, .01) * widen[b] ** nl)); full = min(cash, val / N, val - LV); z = full * size[b]
                if size[b] < 1 and z < mn * 1.02: z = min(full, mn * 1.02)
                if z > 1e-9 and z >= max(MINABS, MINBTC * lv): new = 3 if kind == 1 and abs(R / lv - 1) <= .005 else 2 if lv >= C_[t] * (1 + half[t]) else 1       # 3: the order keeps its price
            if new != 3:
                if at >= 0: A.append((at, R, kind, an, t, 2 if new > 0 else 3)); at = -1
                if new > 0: at = t; an = nl; R = lv
            if new > 0:
                Z = z; ON = N
                if w0 < 0: w0 = t; wn = nl
            elif w0 >= 0: W.append((w0, wn, t, 3)); w0 = -1
            kind = (kind if new == 3 else new)
        else:
            if at >= 0: A.append((at, R, kind, an, t, 0))
            if w0 >= 0: W.append((w0, wn, t, 0))
    return -1 if p == m else e, A, W, refused

def order_log(B, r, budget, fee=0., n=None, share=None, fixed=False, fill='p05'):
    """(orders, waits, fills that a thin bar refused) of a ladder that ladder() has run with the same arguments. Bars are numbers in B.b5; lots = the lots held when the order was placed"""
    b5 = B.b5; m = len(b5); f = lambda x: np.asarray(x, float).copy(); ev = r['events']; kk, _, ww = (np.ones(m),) * 3 if fixed else B.k[fee]; i = lambda x: ev[x].to_numpy(np.int64).copy(); g = lambda x: ev[x].to_numpy(float).copy()
    bad, A, W, no = _orders(f(b5.open), f(b5.low), f(b5.close), f(b5.volume), f(B.half), f(B.vol), np.asarray(B.meta, bool).copy(), np.ones(m) if share is None else f(share), f(kk), f(ww), r['s'], r['e'], float(budget), C.FILLS[fill][0], .1, int(n is None), int(n or 20), 20,
                            i('bar'), i('side'), g('q'), g('usd'), g('px'), i('id'), g('level'), i('how'))
    if bad >= 0: raise RuntimeError(f'the orders derived from the ladder\'s state do not explain its fills (bar {bad}): no time is measured')
    return pd.DataFrame(A, columns=['placed', 'level', 'how', 'lots', 'ended', 'cause']), pd.DataFrame(W, columns=['placed', 'lots', 'ended', 'cause']), int(no)


# ------------------------------------------------------------------ times
def next_buy(r, start):
    """per start (the bar whose close places an order, in the order of time): the bar of the ladder's next purchase after it and True, or its last bar and False; and whether it is the first start that waits for
    this purchase. Several starts wait for the same purchase when lots are sold or orders withdrawn before it"""
    ev = r['events']; b = ev[ev.side > 0].bar.to_numpy(np.int64); j = np.searchsorted(b, np.asarray(start, np.int64), side='right'); hit = j < len(b)
    return np.where(hit, np.r_[b, 0][j], r['e'] - 1), hit, np.diff(j, prepend=-1) != 0

def cut_at(day, removed, end):
    """per day number of a start: the day number on which its window stops being observed: the window's end or 1 January of the next year that TF0 left out"""
    out = np.full(len(day), end, np.int64)
    for y in sorted(removed, reverse=True): a = lib._day(f'{int(y)}-01-01'); out[(day < a) & (a < end)] = np.minimum(out[(day < a) & (a < end)], a)
    return out

def spans(B, start, end, ended, window, removed=()):
    """durations in minutes for what starts inside a window. start, end: bar numbers; ended: whether the event happened. Returns (which rows, minutes, event, day of the window, minutes that were left to
    observe). The start is a bar's close: the close at midnight belongs to the day it opens"""
    em = np.asarray(lib.epoch_min(B.idx), np.int64); start, end = (np.asarray(x, np.int64) for x in (start, end)); a, z = lib._day(str(window[0].date())), lib._day(str(window[1].date())) + 1; t0 = em[start]; day = t0 // 1440
    yr = 1970 + (day.astype('datetime64[D]').astype('datetime64[Y]').astype(np.int64)); k = (day >= a) & (day < z) & ~np.isin(yr, [int(y) for y in removed]); lim = cut_at(day, removed, z) * 1440; t1 = np.minimum(em[end], lim); ev = np.asarray(ended, bool) & (em[end] <= lim)
    return k, (t1 - t0)[k], ev[k], (day - a)[k], (lim - t0)[k]

@njit(cache=False)
def _km(dur, ev, w, points, qs):
    """the product-limit curve of weighted, sorted durations (events first at a tie) at `points` and its quantiles. A point after the longest time observed is NaN, a quantile that is not reached inf"""
    n = len(dur); P = np.full(len(points), np.nan); Q = np.full(len(qs), np.inf); risk = 0.
    for i in range(n): risk += w[i]
    S = 1.; i = 0; a = 0; b = 0
    while i < n and risk > 1e-9:
        t = dur[i]; d = 0.; c = 0.
        while a < len(points) and points[a] < t: P[a] = 1. - S; a += 1
        while i < n and dur[i] == t: c += w[i]; d += w[i] * ev[i]; i += 1
        if d > 0: S *= 1. - d / risk
        while b < len(qs) and 1. - S >= qs[b] - 1e-12: Q[b] = t; b += 1
        risk -= c; last = t
        if risk <= 1e-9:
            while a < len(points) and (points[a] <= last or S <= 1e-12): P[a] = 1. - S; a += 1                                    # everything has happened: the curve stays at 1
    return P, Q

@njit(cache=False)
def _kms(dur, ev, day, wt, points, qs):
    B = len(wt); P = np.empty((B, len(points))); Q = np.empty((B, len(qs))); w = np.empty(len(dur))
    for b in range(B):
        for i in range(len(dur)): w[i] = wt[b, day[i]]
        P[b], Q[b] = _km(dur, ev, w, points, qs)
    return P, Q

def times(dur, ev, day, wt):
    """Kaplan-Meier with 90% intervals from the day weights wt (draws x days): shares by POINTS and the quantiles QS in minutes"""
    o = np.lexsort((~ev, dur)); d, v, g = dur[o].astype(np.int64), ev[o].astype(float), day[o].astype(np.int64); pt, qs = np.array(POINTS, np.int64), np.array(QS); out = dict(n=len(d), events=int(ev.sum()))
    if not len(d): return out
    P, Q = _km(d, v, np.ones(len(d)), pt, qs); PP, QQ = _kms(d, v, g, wt.astype(float), pt, qs); lo = lambda x, p: float(np.quantile(x, p, method='nearest'))
    for i, q in enumerate(QS): out.update({f'q{int(100 * q)}_min': float(Q[i]), f'q{int(100 * q)}_min_low': lo(QQ[:, i], .05), f'q{int(100 * q)}_min_high': lo(QQ[:, i], .95)})
    for i, p in enumerate(POINTS):
        x = PP[:, i]; x = x[np.isfinite(x)]; out.update({f'by_{p}': float(P[i]), f'by_{p}_low': lo(x, .05) if len(x) and np.isfinite(P[i]) else np.nan, f'by_{p}_high': lo(x, .95) if len(x) and np.isfinite(P[i]) else np.nan})
    return out


# ------------------------------------------------------------------ what the fills were worth on their day
def worth(B, r, budget, costs):
    """per engine day of a ladder and per cost a side: what its fills were worth at the close of their own UTC day, on the value of the close before. A buy of q at px: q (close - px (1 + cost)); a sale:
    q (px (1 - cost) - close). At the cost that the ladder itself paid this is the day's return less the return of the coins held since the day before"""
    ev = r['events']; D = r['daily']; c = B.close.reindex(D.index).to_numpy(float); i = D.index.get_indexer(pd.DatetimeIndex(ev.day)); v0 = np.r_[budget, D.value.to_numpy()[:-1]]; q, px, s = (ev[x].to_numpy(float) for x in ('q', 'px', 'side')); out = {}
    for name, f in costs.items(): out[name] = np.bincount(i, s * q * (c[i] - px * (1 + s * f)), len(D)) / v0
    return pd.DataFrame(out, index=D.index).iloc[1:]


if __name__ == '__main__': print(__doc__)
