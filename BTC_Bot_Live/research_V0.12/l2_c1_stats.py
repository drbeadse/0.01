"""L2.C, component C1 of batch L2 (PREREG-2 2.7 F3-F6, 2.8): the statistics of the size studies in compiled form. Each equals the lib_stats
function named beside it (tests_l2/test_c1.py):

  hac          lib_stats.lrv(x, max(0.1 n, 1)): the Bartlett fixed-b long-run variance (partial-sum form, O(n));
  block_len    lib_stats.politis_white(x, floor);
  sb_var       the variance of the stationary bootstrap mean at mean block b (Politis and Romano 1994, Lemma 1): what the SD^2 over the
               B = 5,000 draws of lib_stats.sb_indices estimates (StepM's and the pooled statistic's scale);
  sb_draw      one row of lib_stats.sb_indices' law. A size study draws one resample per world (warp speed: Giacomini, Politis and White
               2013) and pools the centred, studentized resampled statistics of all worlds of a world type into the null distribution."""
import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np
from numba import njit

@njit(cache=False)
def _kv(S, n, M):
    """M x the Bartlett variance at integer bandwidth M from the partial sums of the demeaned series"""
    a = 0.; c = 0.
    for t in range(n - 1): a += S[t] * S[t]
    for t in range(n - 1 - M): c += S[t] * S[t + M]
    return 2. / n * (a - c)

@njit(cache=False)
def hac(x, b=.1):
    n = len(x); M = max(b * n, 1.); m = 0.
    for v in x: m += v
    m /= n; S = np.empty(n); c = 0.
    for t in range(n): c += x[t] - m; S[t] = c
    M0 = int(math.floor(M)); f = M - M0                                       # M x v(M) is linear between integers
    r = _kv(S, n, M0)
    return (r if f == 0. else (1. - f) * r + f * _kv(S, n, M0 + 1)) / M

@njit(cache=False)
def hac2(x, y, b=.1):
    """the fixed-b covariance of two series (polarization)"""
    return (hac(x + y, b) - hac(x - y, b)) / 4.

@njit(cache=False)
def sb_var(x, block):
    n = len(x); q = 1. - 1. / max(block, 1.); m = 0.
    for v in x: m += v
    m /= n; g0 = 0.; s1 = 0.; s2 = 0.; w1 = 0.; w2 = 0.; a = 0.; b = 0.; P = 0.; Q = 0.; qj = 1.; lq = math.log(q) if q > 0. else -1e9
    for t in range(n):
        u = x[t] - m; g0 += u * u; s1 += u * a; s2 += u * b                    # a = sum_k q^k u_{t-k}, b = sum_k k q^k u_{t-k}
        z = math.exp(lq * (n - t)); w1 += u * z * (t * P - Q)                   # the wrap: sum_k k q^(n-k) u_{t-k}, P = sum_j q^j u_j, Q = sum_j j q^j u_j
        P += qj * u; Q += t * qj * u; qj *= q
        b = q * (b + a + u); a = q * (a + u)
    return (g0 + 2. * (s1 - s2 / n) + 2. * w1 / n) / n / n

@njit(cache=False)
def block_len(x, floor=0.):
    n = len(x)
    if n < 20: return floor if floor > 0. else 1.
    m = 0.
    for v in x: m += v
    m /= n; u = x - m; KN = max(5, int(math.ceil(math.sqrt(math.log10(n))))); mmax = int(math.ceil(math.sqrt(n))) + KN; bmax = int(math.ceil(min(3 * math.sqrt(n), n / 3)))
    R = np.empty(mmax + KN + 1)
    for k in range(len(R)): R[k] = np.dot(u[:n - k], u[k:]) / n if k < n else 0.
    if R[0] <= 0: return floor if floor > 0. else 1.
    thr = 2. * math.sqrt(math.log10(n) / n) * R[0]; mh = mmax
    for k in range(1, mmax + 1):
        good = True
        for i in range(k + 1, k + KN + 1):
            if not abs(R[i]) < thr: good = False; break
        if good: mh = k; break
    M = min(2 * mh, mmax); G = 0.; g = R[0]
    for k in range(1, M + 1):
        s = k / M; w = 1. if s <= .5 else 2 * (1 - s); G += 2 * w * k * R[k]; g += 2 * w * R[k]
    D = 2 * g * g; b = (2 * G * G / D) ** (1 / 3) * n ** (1 / 3) if D > 0 else 1.
    b = min(max(b, 1.), float(bmax)); return max(b, floor)

@njit(cache=False)
def sb_draw(u0, u1, u2, block):
    """one stationary-bootstrap index row from n uniforms of new blocks (u1), n of their starts (u2) and one of the first start (u0)"""
    n = len(u1); p = 1. / max(block, 1.); idx = np.empty(n, np.int64); i = int(u0 * n); idx[0] = i
    for t in range(1, n):
        i = int(u2[t] * n) if u1[t] < p else (i + 1 if i + 1 < n else 0)
        idx[t] = i
    return idx

def draw(rng, n, block): u = rng.random((2, n)); return sb_draw(float(rng.random()), u[0], u[1], float(block))

# ------------------------------------------------------------------ fixed-b quantiles of 2.8 (lib_stats' simulated table)
def cv(level): import lib_stats as LS; return LS.fixedb_cv(level, .1, 'bartlett')

def p_upper(t):
    """the one-sided p of fixed-b t values (lib_stats.fixedb_t's p_one)"""
    import lib_stats as LS
    tab = LS.fixedb_table('bartlett', .1); lv = np.array(tab['levels']); q = np.array(tab['q']); t = np.asarray(t, float); a = np.abs(t)
    up = np.where(a <= q[0], .5, np.where(a >= q[-1], 1 - lv[-1], 1 - np.interp(a, q, lv))); return np.where(t >= 0, up, 1 - up)

def holm_rows(P):
    """lib_stats.holm for every row of P (worlds x members)"""
    P = np.asarray(P, float); k = P.shape[1]; o = np.argsort(P, 1); s = np.take_along_axis(P, o, 1); a = np.minimum(1., s * (k - np.arange(k))[None, :]); a = np.maximum.accumulate(a, 1)
    out = np.empty_like(a); np.put_along_axis(out, o, a, 1); return out

def rate(x): x = np.asarray(x, bool); n = len(x); p = float(x.mean()) if n else math.nan; return p, math.sqrt(max(p * (1 - p), 0.) / n) if n else math.nan
