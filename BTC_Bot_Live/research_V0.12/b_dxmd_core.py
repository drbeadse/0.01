"""research_V0.12 batch DX-MD: the kernels (PREREG.md section 11, 2.5; tf28.md TF-MOVE-D, L1 to L8; the outputs are made in b_dxmd.py).

ONE CANDLE of LM minutes opens at o, the open of its minute 0. Prices are logs.
  reach        the first minute whose high is at o (1 + x) or above, or whose low is at o (1 - x) or below. No trade-through: the price got there
  first        up first, down first, the same minute (order unknown, counted apart) or neither
  resting buy  at b = o (1 - d), decided at t0, live from minute 1 (L12). It fills in the first minute with a trade whose low is below b by the trade-through
               (L4). Its target b (1 + x) counts from a later minute with a trade whose high is above it by the trade-through (L5). Without it the position is
               sold at the close of the candle's last minute less the half-spread (L8). A minute without a trade fills nothing
  proxy        what the candle's own fields (h, l, ih, il, lbh, hbl, ru_in of tf28) say without its minutes: 'certain' answers only (L7), the rest undetermined

BENCHMARKS of 2.5. two-barrier: a driftless Brownian motion with sigma_f. shuffled minutes: the candle's own minutes in random orders; a minute moves as a whole
(its gap, body, high, low and 'has a trade'), the gap before the candle's first minute counts as 0. The random orders are those of batch CM (the same hash of seed,
permutation and minute), so both batches can be compared candle by candle."""
import sys; sys.dont_write_bytecode = True
import math, os

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import b_dx_core as X
import numpy as np
from numba import njit

C, F, S = X.C, X.F, X.S; EPS = X.EPS; _mix = X.C._mix
FRAMES = {'5m': 5, '10m': 10, '15m': 15, '30m': 30, '1h': 60, '2h': 120, '3h': 180, '4h': 240, '6h': 360, '10h': 600, '12h': 720, '1d': 1440, '2d': 2880, '3d': 4320, '1w': 10080}
DS = np.array([0., .0025, .005]); ND = len(DS)
N, UP, DN, UPF, DNF, TIE, FI, TG, NET, NC = 0, 1, 2, 3, 4, 5, 6, 9, 12, 15                       # columns: candles, reached up, down, first up, down, same minute, 3 fills, 3 targets, 3 sums of net returns


@njit(cache=False)
def scan(lo, lh, ll, lc, tr, start, LM, x, ds, tt, live, half, cost):
    """per start minute: tu, td = the minute of the first reach up and down; f, g = per d the minutes of the fill and of the target (-1: none); net = per d the net return
    of the filled order (simple, less `cost` for both sides, and less `half` of its day when it is sold at the last close); fp = the candle-level proxy of the first
    passage (0 neither, 1 up, 2 down, 3 undetermined) and nv = the naive one (the extreme that came first; 3 the same minute); fr = the proxy of the resting
    buy (0 not filled, 1 filled only, 2 filled and reached, 3 undetermined)"""
    n = len(start); k = len(ds); tu = np.full(n, -1, np.int16); td = np.full(n, -1, np.int16); f = np.full((n, k), -1, np.int16); g = np.full((n, k), -1, np.int16); net = np.zeros((n, k), np.float32); fp = np.zeros(n, np.uint8); nv = np.zeros(n, np.uint8); fr = np.zeros((n, k), np.uint8)
    lu = math.log(1. + x) - EPS; ld = math.log(1. - x) + EPS; b = np.array([math.log(1. - d) for d in ds]); fl = b + math.log(1. - tt) + EPS; ta = b + math.log(1. + x) + math.log(1. + tt) - EPS
    for i in range(n):
        s = start[i]; o = lo[s]; h = -np.inf; l = np.inf; ih = 0; il = 0; lb = 0.; hb = 0.; ru = 0.
        for m in range(LM):
            u = lh[s + m] - o; v = ll[s + m] - o; r = u - (lo[s + m] - o)
            if u - l > r: r = u - l                                                         # the low printed before this minute
            if r > ru: ru = r
            if u > h: h = u; ih = m; lb = min(l, v)
            if v < l: l = v; il = m; hb = h
            if tu[i] < 0 and u >= lu: tu[i] = m
            if td[i] < 0 and v <= ld: td[i] = m
            if tr[s + m] and m >= live:
                for j in range(k):
                    if f[i, j] < 0:
                        if v <= fl[j]: f[i, j] = m
                    elif g[i, j] < 0 and u >= ta[j]: g[i, j] = m
        e = lc[s + LM - 1] - o
        for j in range(k):
            if f[i, j] >= 0: net[i, j] = (x if g[i, j] >= 0 else math.exp(e - b[j]) * (1. - half[i]) - 1.) - cost
            if l > fl[j]: fr[i, j] = 0
            elif il < live: fr[i, j] = 3
            elif h >= ta[j] and ih > il: fr[i, j] = 2
            elif h < ta[j] or ru < ta[j] - fl[j]: fr[i, j] = 1
            else: fr[i, j] = 3
        if h >= lu and l <= ld: fp[i] = 1 if lb > ld else 2 if hb < lu else 3; nv[i] = 1 if ih < il else 2 if il < ih else 3
        else: fp[i] = nv[i] = 1 if h >= lu else 2 if l <= ld else 0
    return tu, td, f, g, net, fp, nv, fr

@njit(cache=False)
def tally(day, groups, tu, td, f, g, net, nd, ng):
    """day sums: E[group, day, column]. groups: per candle the numbers of the groups that it belongs to (-1: none)"""
    E = np.zeros((ng, nd, NC)); v = np.empty(NC)
    for i in range(len(day)):
        a, b = tu[i], td[i]; v[N] = 1.; v[UP] = a >= 0; v[DN] = b >= 0; v[UPF] = a >= 0 and (b < 0 or a < b); v[DNF] = b >= 0 and (a < 0 or b < a); v[TIE] = a >= 0 and a == b
        for j in range(ND): v[FI + j] = f[i, j] >= 0; v[TG + j] = g[i, j] >= 0; v[NET + j] = net[i, j]
        for q in groups[i]:
            if q >= 0:
                for c in range(NC): E[q, day[i], c] += v[c]
    return E

@njit(cache=False)
def shuffled(lo, lh, ll, lc, tr, start, day, bins, LM, x, ds, tt, seed, p0, p1, nd, nb):
    """the outcomes of `scan` (live from minute 1) on candles whose minutes are put in a random order, permutations p0..p1. Returns the mean over them as day sums (days x 11: up, down,
    up first, down first, same minute, 3 fills, 3 targets) and as sums per bin B[outcome, bin] of the first four, with bins[i, outcome] the bin of the two-barrier
    probability of candle i"""
    k = len(ds); np_ = p1 - p0; E = np.zeros((nd, 5 + 2 * k)); B = np.zeros((4, nb)); lu = math.log(1. + x) - EPS; ld = math.log(1. - x) + EPS; q = np.array([math.log(1. - d) for d in ds]); fl = q + math.log(1. - tt) + EPS; ta = q + math.log(1. + x) + math.log(1. + tt) - EPS
    a = np.empty(LM); b = np.empty(LM); u = np.empty(LM); v = np.empty(LM); od = np.empty(LM, np.int64); T = np.empty(LM, np.bool_); f = np.empty(k, np.int64); cnt = np.zeros(5 + 2 * k); gold = np.uint64(0x9e3779b97f4a7c15); s32 = np.uint64(32); low = fl.min(); high = ta.max()
    for i in range(len(start)):
        t0 = start[i]; cnt[:] = 0.
        for m in range(LM): h = t0 + m; a[m] = lo[h] - lc[h - 1] if m else 0.; b[m] = lc[h] - lo[h]; u[m] = lh[h] - lo[h]; v[m] = ll[h] - lo[h]; T[m] = tr[h]
        for p in range(np_):
            r = _mix(np.uint64(seed) * gold + _mix(np.uint64(p0 + p) * gold + _mix(np.uint64(t0)))); y = 0.; tu = -1; td = -1; f[:] = -1; left = k
            for m in range(LM): od[m] = m
            for m in range(LM):
                r += gold; g = m + np.int64(((_mix(r) >> s32) * np.uint64(LM - m)) >> s32); c = od[g]; od[g] = od[m]; od[m] = c             # the next minute of the random order
                y += a[c]; hi = y + u[c]; lw = y + v[c]
                if tu < 0 and hi >= lu: tu = m
                if td < 0 and lw <= ld: td = m
                if left and m > 0 and T[c]:
                    for j in range(k):
                        if f[j] == -1:
                            if lw <= fl[j]: f[j] = m; cnt[5 + j] += 1.
                        elif f[j] >= 0 and hi >= ta[j]: cnt[5 + k + j] += 1.; f[j] = -2; left -= 1                    # done with this order
                if tu >= 0 and td >= 0 and left == 0: break
                y += b[c]
            if tu >= 0: cnt[0] += 1.
            if td >= 0: cnt[1] += 1.
            if tu >= 0 and tu == td: cnt[4] += 1.
            elif tu >= 0 and (td < 0 or tu < td): cnt[2] += 1.
            elif td >= 0: cnt[3] += 1.
        for c in range(len(cnt)): E[day[i], c] += cnt[c] / np_
        for c in range(4): B[c, bins[i, c]] += cnt[c] / np_
    return E, B


# ------------------------------------------------------------------ the two-barrier benchmark
@njit(cache=False)
def barrier(v, a, b):
    """of a driftless Brownian motion with total variance v: P(reaches a), P(reaches -b), P(a before -b), P(-b before a). The series of images in erfc"""
    n = len(v); P = np.zeros((n, 4)); w = a + b
    for i in range(n):
        if not v[i] > 0.: continue
        z = 1. / math.sqrt(2. * v[i]); P[i, 0] = math.erfc(a * z); P[i, 1] = math.erfc(b * z); s = 0.; t = 0.
        for k in range(100000):
            x = math.erfc((a + 2 * k * w) * z) - math.erfc((a + 2 * b + 2 * k * w) * z); y = math.erfc((b + 2 * k * w) * z) - math.erfc((b + 2 * a + 2 * k * w) * z); s += x; t += y
            if x + y < 1e-13: break
        P[i, 2] = s; P[i, 3] = t
    return P

@njit(cache=False)
def erfc_(x):
    """math.erfc of every element: P(a driftless motion of variance 1/2 reaches x)"""
    y = np.empty(len(x))
    for i in range(len(x)): y[i] = math.erfc(x[i])
    return y


# ------------------------------------------------------------------ Kaplan-Meier
def km(dur, ev, day, a, b, LM, wt):
    """the share reached within 1..LM minutes, right-censored: (curve, draws x LM of the curve under the day weights wt). dur: the minutes until the event or until the
    candle's end; the draws weigh whole days, so windows that overlap stay together"""
    k = (day >= a) & (day < b); dur, ev, day = dur[k].astype(np.int64), ev[k], day[k] - a; n = b - a; key = day * (LM + 1) + dur; out = np.bincount(key, minlength=n * (LM + 1)).reshape(n, LM + 1).astype(np.float32); e = np.bincount(key[ev], minlength=n * (LM + 1)).reshape(n, LM + 1).astype(np.float32)
    def curve(o, h):
        risk = np.cumsum(o[..., ::-1], -1)[..., ::-1]                                       # those whose duration is at least u
        with np.errstate(invalid='ignore', divide='ignore'): return 1. - np.cumprod(np.where(risk[..., 1:] > .5, 1. - h[..., 1:] / risk[..., 1:], 1.), -1)
    return curve(out.sum(0, dtype=float), e.sum(0, dtype=float)), (curve((wt @ out).astype(float), (wt @ e).astype(float)) if wt is not None else None)

def when(curve, q):
    """the first minute by which the share q is reached; None when the candle ends before it. curve: ... x LM"""
    hit = curve >= q - 1e-12; m = np.where(hit.any(-1), hit.argmax(-1) + 1, 0); return m


if __name__ == '__main__': print(__doc__)
