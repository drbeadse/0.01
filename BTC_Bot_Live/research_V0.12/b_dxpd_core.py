"""research_V0.12 batch DX-PD: the kernels and the statistics (PREREG.md section 11, tf28.md TF-PATH-D; the outputs are made in b_dxpd.py).

THE CURVES of a frame, over all its candles and phases: the share of candles whose high came before their low (candles whose high and low fall into one minute
are ties, counted apart); the time of the high and of the low (cumulative shares at 1/10 .. 9/10 of the candle); the three legs open -> first extreme -> second
extreme -> close in units of sigma_f (cumulative shares at nine fixed sizes); the share of candles whose high, low or both are already made after k children.

A high that is printed again at the same price later in the candle counts half at its first and half at its last print, a low likewise. With first prints alone (the
bot's rule) the grid of prices makes extremes look early, and the signed paths, which leave the grid, do not share that: on driftless worlds with a grid of 0.6 bp the
1h frame then departed in both windows of every world.

THE NULL. The minutes are cut into steps of 5 minutes. A step keeps what happened in it (its open-to-close move, its high and low and their minutes, the gap
before it), and gets a random sign: a step with sign -1 is mirrored, a rise becomes a fall and its high its low. The path that the signed steps make is a driftless
random walk of 5-minute steps with exactly the volatility of the real path, step by step: its clusters, its hours of the day, its fat tails and the minutes
without a trade are those of the real one. All candles, phases and days are computed on the same signed path, so overlap and dependence are in the null as well.
Under the hypothesis that the signs of the steps are independent and fair the real path is one of these paths, and a rank among them is an exact p-value.
Not in the null: a lean of the steps (skew), a volatility that depends on the sign of the moves before (leverage), the exact cents of the price grid. The
bounce between bid and ask is kept inside the steps, its rest across their borders is not: 3 bp to each side are enough to depart. So the same test is made a second
time with steps of an hour (frames 2h to 1d), whose borders are twelve times fewer. A bounce reaches it less often, not never: one of 3 bp in both windows hardly where the
volatility changes from day to day only, always (8 of 8 worlds) where it also clusters within the day (b_dx_core.BOUNCES).

THE DISTANCE of a point of a curve: |share - null share| over the SD of that share on the signed paths; of a frame in a window: the largest over all points.
FOLDED: up and down taken together (the mean of the high's and the low's time shares, the legs, both made; no share of high first). A path and its mirror image have the
same folded points, so what only tells up from down cancels to the first order: a drift, a lean, a volatility that rises after falls. What is left of the last one is enough to
depart when it is strong, with steps of an hour as well (b_dx_core.FALLS)."""
import sys; sys.dont_write_bytecode = True
import math, os

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import b_dx_core as X
import numpy as np
from numba import njit

C, F, W, S = X.C, X.F, X.W, X.S
FRAMES = ('1h', '2h', '4h', '6h', '12h', '1d'); LEN = np.array([60, 120, 240, 360, 720, 1440]); STEP = np.array([5, 60, 60, 60, 60, 60])
LADDER = {'1h': ('15m', '5m'), '2h': ('30m', '10m'), '4h': ('1h', '15m'), '6h': ('2h', '30m'), '12h': ('4h', '1h'), '1d': ('6h', '2h')}            # tf28.ladder's first two steps
KIDS = np.array([12, 12, 16, 12, 12, 12])                                                    # children of the second step in one candle; the first step's borders are among theirs
LEGS = np.array([[.05, .12, .2, .3, .42, .56, .75, 1., 1.4], [.6, .8, 1., 1.15, 1.35, 1.55, 1.8, 2.15, 2.7], [.1, .2, .32, .45, .6, .78, 1., 1.25, 1.7]])      # sizes in sigma_f, near the deciles of a Brownian motion
BL = 5; HOUR = 60; TOL = 1e-10                                                                       # minutes of a step; a later high counts only if it is higher by more than a rounding error
N, NT, HF, TH0, TL0, LG0, MB0, MH0, ML0, NC = 0, 1, 2, 3, 13, 23, 53, 69, 85, 101             # columns: candles, not tied, high first, 10 bins high, 10 low, 3 x 10 legs, 16 both made, 16 high, 16 low


# ------------------------------------------------------------------ steps and paths
@njit(cache=False)
def steps(lo, lh, ll, lc, a, b, bl):
    """the minutes [a, b) as steps of bl minutes: gap from the close before, high, low and close less the step's own open, the first and the last minutes of its high and its low"""
    n = (b - a) // bl; g = np.empty(n); h = np.empty(n); l = np.empty(n); c = np.empty(n); T = np.empty((4, n), np.int32)
    for j in range(n):
        s = a + j * bl; o = lo[s]; g[j] = o - lc[s - 1] if s > 0 else 0.; x = -np.inf; y = np.inf
        for m in range(bl):
            u = lh[s + m] - o; v = ll[s + m] - o
            if u > x + TOL: x = u; T[0, j] = m
            if u >= x - TOL: T[2, j] = m
            if v < y - TOL: y = v; T[1, j] = m
            if v <= y + TOL: T[3, j] = m
        h[j] = x; l[j] = y; c[j] = lc[s + bl - 1] - o
    return g, h, l, c, T

@njit(cache=False)
def walk(st, sg, bl):
    """the path of the steps under the signs sg (+1 or -1): open, high, low, close of every step in log units and the minutes of its high and low, first and last prints
    (rows of the last array: first high, first low, last high, last low)"""
    g, h, l, c, T = st; n = len(g); O = np.empty(n); H = np.empty(n); L = np.empty(n); K = np.empty(n); t = np.empty((n, 4), np.int32); p = 0.
    for j in range(n):
        s = j * bl
        if sg[j] > 0: p += g[j]; O[j] = p; H[j] = p + h[j]; L[j] = p + l[j]; t[j, 0] = s + T[0, j]; t[j, 1] = s + T[1, j]; t[j, 2] = s + T[2, j]; t[j, 3] = s + T[3, j]; p += c[j]
        else: p -= g[j]; O[j] = p; H[j] = p - l[j]; L[j] = p - h[j]; t[j, 0] = s + T[1, j]; t[j, 1] = s + T[0, j]; t[j, 2] = s + T[3, j]; t[j, 3] = s + T[2, j]; p -= c[j]
        K[j] = p
    return O, H, L, K, t

@njit(cache=False)
def merge(O, H, L, K, t, m):
    """m consecutive rows as one, the first and the last print of an extreme kept"""
    n = len(O) // m; o = np.empty(n); h = np.empty(n); l = np.empty(n); k = np.empty(n); r = np.empty((n, 4), np.int32)
    for i in range(n):
        s = i * m; o[i] = O[s]; k[i] = K[s + m - 1]; x = H[s]; y = L[s]; r[i] = t[s]
        for q in range(s + 1, s + m):
            if H[q] >= x - TOL:
                r[i, 2] = t[q, 2]
                if H[q] > x + TOL: x = H[q]; r[i, 0] = t[q, 0]
            if L[q] <= y + TOL:
                r[i, 3] = t[q, 3]
                if L[q] < y - TOL: y = L[q]; r[i, 1] = t[q, 1]
        h[i] = x; l[i] = y
    return o, h, l, k, r

@njit(cache=False)
def candles(O, H, L, K, t, row, LM, win):
    """the candle of LM minutes that starts at every row (rows of `row` minutes). M: the minutes from its open to the first print of its high and of its low and to their last prints
    (-1: not computed, win < 0); V: high less open, open less low, close less open, in log units"""
    m = LM // row; n = len(win); M = np.full((n, 4), -1, np.int32); V = np.zeros((n, 3))
    for i in range(n):
        if win[i] < 0: continue
        x = H[i]; y = L[i]; a, b, c, d = t[i, 0], t[i, 1], t[i, 2], t[i, 3]
        for j in range(i + 1, i + m):
            if H[j] >= x - TOL:
                c = t[j, 2]
                if H[j] > x + TOL: x = H[j]; a = t[j, 0]
            if L[j] <= y + TOL:
                d = t[j, 3]
                if L[j] < y - TOL: y = L[j]; b = t[j, 1]
        s = i * row; M[i, 0] = a - s; M[i, 1] = b - s; M[i, 2] = c - s; M[i, 3] = d - s; V[i, 0] = x - O[i]; V[i, 1] = O[i] - y; V[i, 2] = K[i + m - 1] - O[i]
    return M, V

@njit(cache=False)
def legs(p, q, v):
    """the three legs of a candle whose high was made at p and whose low at q; the first and the third are 0 when both fall into one minute (the order is unknown)"""
    if p < q: return v[0], v[0] + v[1], v[2] + v[1]
    if q < p: return v[1], v[0] + v[1], v[0] - v[2]
    return 0., v[0] + v[1], 0.

@njit(cache=False)
def tally(M, V, win, day, z, LM, kids, sizes, E, T):
    """add the candles to the sums per day E (days x NC) and per window T (2 x NC). z: sigma_f of every candle. An extreme that is printed again at the same price counts half at its
    first and half at its last print"""
    ns = sizes.shape[1]
    for i in range(len(win)):
        w = win[i]
        if w < 0: continue
        d = day[i]; one = M[i, 0] == M[i, 2] and M[i, 1] == M[i, 3]; u = 1. if one else .5
        for k in range(1 if one else 2):
            p = M[i, 2 * k]; q = M[i, 2 * k + 1]; e = max(p, q)
            for c in (N, TH0 + p * 10 // LM, TL0 + q * 10 // LM, MB0 + e * kids // LM, MH0 + p * kids // LM, ML0 + q * kids // LM): E[d, c] += u; T[w, c] += u
            if p == q: continue
            E[d, NT] += u; T[w, NT] += u
            if p < q: E[d, HF] += u; T[w, HF] += u
            g = legs(p, q, V[i])
            for j in range(3):
                v = g[j] / z[i]; c = 0
                while c < ns and v > sizes[j, c]: c += 1
                c += LG0 + 10 * j; E[d, c] += u; T[w, c] += u


# ------------------------------------------------------------------ one path on every frame
class Paths:
    """what the paths of one series share: the days [A18, AE) of the minutes P as steps of bl minutes (5 or 60), the candles that count (inside a window, on days left in), their
    sigma_f. Steps of an hour have no candles of 1h: that frame stays empty"""
    def __init__(self, P, hv, ok=None, bl=BL):
        lc = P['lc']; self.bl = bl; self.nd = X.AE - X.A18; self.st = steps(P['lo'], P['lh'], P['ll'], lc, X.A18 * 1440, X.AE * 1440, bl); self.n = len(self.st[0]); ok = np.ones(X.AE, bool) if ok is None else ok; cum, ver = C.profile(lc[:X.AE * 1440]); self.f = []
        for LM, step in zip(LEN, STEP):
            t0 = np.arange(X.A18 * 1440, X.AE * 1440, step); d = t0 // 1440; end = t0 + LM; win = X.window_of(d, end); q = LM // 1440 if LM > 1440 else 0
            last = np.minimum((end - 1) // 1440, X.AE - 1); win[~(ok[d] & ok[last])] = -1; e = t0 % 1440; sh = cum[ver[d], e + LM] - cum[ver[d], e]; self.f.append(dict(LM=int(LM), step=int(step), win=win.astype(np.int64), day=(d - X.A18).astype(np.int64), z=np.sqrt(hv[d] * sh), phase=(e % LM // step).astype(np.int64)))

    def candles(self, sg, st=None):
        """per frame what `candles` gives; None for a frame whose candles start inside a step"""
        x = walk(st or self.st, sg, self.bl); h1 = x if self.bl == 60 else merge(*x, 60 // self.bl); return [None if f['step'] < self.bl else candles(*(h1 if f['step'] == 60 else x), f['step'], f['LM'], f['win']) for f in self.f]

    def add(self, sg, E=None, st=None):
        """the sums per window of one path (2 x frames x NC); its sums per day are added to E (days x frames x NC)"""
        T = np.zeros((2, len(FRAMES), NC)); E = np.zeros((self.nd, len(FRAMES), NC)) if E is None else E
        for j, (f, c) in enumerate(zip(self.f, self.candles(sg, st))):
            if c is not None: tally(*c, f['win'], f['day'], f['z'], f['LM'], int(KIDS[j]), LEGS, E[:, j], T[:, j])
        return T

def signs(g, n): return np.unpackbits(np.frombuffer(g.bytes((n + 7) // 8), np.uint8))[:n].astype(np.int8) * 2 - 1


# ------------------------------------------------------------------ the curves
def points(T):
    """the points of the curves from sums (... x NC): (share, its denominator column). Order: high first; high and low by tenth; legs; both made"""
    T = np.asarray(T, float); n, nt = T[..., N:N + 1], T[..., NT:NT + 1]; cum = lambda a, k: np.cumsum(T[..., a:a + k], -1)[..., :k - 1]
    with np.errstate(invalid='ignore', divide='ignore'): return np.concatenate([T[..., HF:HF + 1] / nt, cum(TH0, 10) / n, cum(TL0, 10) / n] + [cum(LG0 + 10 * k, 10) / nt for k in range(3)] + [cum(MB0, 16) / n], -1)

NAMES = ['high first'] + [f'high made by {k}/10' for k in range(1, 10)] + [f'low made by {k}/10' for k in range(1, 10)] + [f'leg {i} up to {x:g} sigma' for i, r in zip((1, 2, 3), LEGS) for x in r] + [f'both made after child {k}' for k in range(1, 16)]
KIND = np.array(['first'] + ['time of the high'] * 9 + ['time of the low'] * 9 + ['legs'] * 27 + ['both made'] * 15); NP = len(NAMES)
def denominators(T): T = np.asarray(T, float); return np.concatenate([T[..., NT:NT + 1]] + [np.repeat(T[..., N:N + 1], 18, -1), np.repeat(T[..., NT:NT + 1], 27, -1), np.repeat(T[..., N:N + 1], 15, -1)], -1)
def numerators(T):
    T = np.asarray(T, float); cum = lambda a, k: np.cumsum(T[..., a:a + k], -1)[..., :k - 1]; return np.concatenate([T[..., HF:HF + 1], cum(TH0, 10), cum(TL0, 10)] + [cum(LG0 + 10 * k, 10) for k in range(3)] + [cum(MB0, 16)], -1)


# ------------------------------------------------------------------ the tests
def exact(q, use=None):
    """q: (1 + B) x windows x frames x points, row 0 the real path; use (frames x points): the points that count. A point's distance of a row is |row - mean of the other rows| over
    the SD of the other rows: for the real path the mean and SD of the null, and the same function for every row, so that under the null all rows have one law and the rank
    of the real one is an exact p-value. Returns the largest distances M (1 + B, windows, frames) and for the real path the distances with their sign, the null's mean and SD"""
    n = len(q); m = q.mean(0); ss = ((q - m) ** 2).sum(0); null, sd = q[1:].mean(0), q[1:].std(0, ddof=1); ok = np.isfinite(ss) & (sd > 1e-12) & (True if use is None else use); M = np.zeros(q.shape[:3])
    for i in range(0, n, 200):                                                              # in parts: the memory of 2,000 rows at once is not needed
        e = np.where(ok, q[i:i + 200] - m, 0.) * n / (n - 1.); v = np.where(ok, np.maximum(ss - e * e * (n - 1.) / n, 1e-300), 1.) / (n - 2.); M[i:i + 200] = (np.abs(e) / np.sqrt(v)).max(-1)
    sd = np.where(ok, sd, np.inf); return M, np.where(ok, (q[0] - null) / sd, 0.), null, sd

def folded(q, use=None):
    """the points with up and down taken together (see FOLDED above): (points, use)"""
    f = lambda x, y: np.concatenate([y(x[..., 1:10], x[..., 10:19]), x[..., 19:]], -1); return f(q, lambda a, b: (a + b) / 2.), None if use is None else f(use, np.logical_and)

FOLDED = [f'high or low made by {k}/10' for k in range(1, 10)] + NAMES[19:]

def rank_p(x): """the share of the rows whose value is at least the real one's (row 0), the real one included"""; return float((x >= x[0]).mean())

def rules(M):
    """the readings of 'departs' from the distances M (1 + B, 2 windows, frames). any: the largest over windows and frames; both: a frame's weaker window, the largest over
    frames; window: per window the largest over frames, 0.05 in S1i and in S2 for the same frame"""
    A = M.max((1, 2)); lo = M.min(1); Bt = lo.max(1); r = lambda x, pool: float((pool >= x).mean()); nf = M.shape[2]
    pw = [[r(M[0, w, f], M[:, w].max(1)) for f in range(nf)] for w in range(2)]
    return dict(any_p=rank_p(A), any_frame_p=[[r(M[0, w, f], A) for f in range(nf)] for w in range(2)], any_critical=float(np.quantile(A, .95)), both_p=rank_p(Bt), both_frame_p=[r(lo[0, f], Bt) for f in range(nf)], both_critical=float(np.quantile(Bt, .95)),
                window_p=[rank_p(M[:, w].max(1)) for w in range(2)], window_frame_p=pw, window_critical=[float(np.quantile(M[:, w].max(1), .95)) for w in range(2)], each_frames=[f for f in range(nf) if pw[0][f] <= .05 and pw[1][f] <= .05])

def day_band(Er, E0, seeds, se0=None, longest=1440, B=X.B_DRAWS, cols=None):
    """the registered day-block band: per window the points' distances from a null curve E0 (sums per day), both as day sums (days x frames x NC), and the family-wise 95% limit of
    the largest, from resampled blocks of days of the paired influence series. se0 (windows x frames x points): the SD of every point under the null, the unit of the distances; without
    it the unit is the bootstrap's own SD, whose errors the largest of many points picks up (then far too many departures on driftless worlds). seeds: one per window; cols: the
    points used. Returns per window {d, unit, t: frames x points, limit, p, block, max_draws}"""
    out = []; cols = np.arange(NP) if cols is None else cols
    for w, (a, b) in enumerate(X.WINDOWS.values()):
        s = slice(a - X.A18, b - X.A18); U = []; D = []
        for x in (Er, E0): y, n = numerators(x[s])[..., cols], denominators(x[s])[..., cols]; e = y.sum(0) / n.sum(0); D.append(e); U.append((y - e * n) / n.mean(0))
        u = (U[0] - U[1]).reshape(b - a, -1); d = (D[0] - D[1]).ravel(); block = X.block_days(np.abs(u).mean(1), longest); wt = X.draws(b - a, block, seeds[w], B); z = (wt @ u.astype(np.float32)) / (b - a) - u.mean(0); se = z.std(0, ddof=1) if se0 is None else se0[w][:, cols].ravel(); ok = np.isfinite(se) & (se > 1e-9)
        t = np.where(ok, np.abs(d) / np.where(ok, se, 1.), 0.); mx = (np.abs(z[:, ok]) / se[ok]).max(1); f = lambda x: x.reshape(D[0].shape)
        out.append(dict(d=f(d), unit=f(se), t=f(t), limit=float(np.quantile(mx, .95)), max_draws=mx, p=float((1 + (mx >= t.max()).sum()) / (1 + len(mx))), block=block))
    return out

def arcsine_sums(E):
    """the sums per day that the arcsine law would give for the time bins: 10 shares of the day's candles (the other columns stay those of E)"""
    A = E.copy(); q = np.diff(2. / np.pi * np.arcsin(np.sqrt(np.arange(11) / 10.))); n = E[..., N:N + 1]; A[..., TH0:TH0 + 10] = n * q; A[..., TL0:TL0 + 10] = n * q; A[..., HF] = E[..., NT] / 2.; return A

@njit(cache=False)
def gauss_steps(z, sd, bl):
    """steps of a Gaussian walk minute by minute with the SDs sd: the high and low of a minute are the larger and smaller of its open and close"""
    n = len(z) // bl; h = np.zeros(n); l = np.zeros(n); c = np.empty(n); T = np.zeros((4, n), np.int32)
    for j in range(n):
        p = 0.; x = 0.; y = 0.
        for m in range(bl):
            p += z[j * bl + m] * sd[j * bl + m]
            if p > x: x = p; T[0, j] = T[2, j] = m
            if p < y: y = p; T[1, j] = T[3, j] = m
        h[j] = x; l[j] = y; c[j] = p
    return np.zeros(n), h, l, c, T

def parametric(paths, hv, lc, g, reps):
    """the null as tf28.md words it: a driftless Gaussian walk with the day's sigma-hat and the intraday profile, minute by minute. Sums per day, mean over reps"""
    cum, ver = C.profile(lc[:X.AE * 1440]); d = np.arange(X.A18, X.AE); sd = np.sqrt(hv[d][:, None] * np.diff(cum[ver[d]][:, :1441], axis=1)).ravel(); E = np.zeros((paths.nd, len(FRAMES), NC)); one = np.ones(len(sd) // paths.bl, np.int8)
    for _ in range(reps): paths.add(one, E, gauss_steps(g.standard_normal(len(sd)), sd, paths.bl))
    return E / reps


if __name__ == '__main__': print(__doc__)
