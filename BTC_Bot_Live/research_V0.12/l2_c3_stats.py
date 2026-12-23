"""L2.N and L2.F, component C3 of batch L2 (PREREG-2 sections 2.10 and 3): the statistics of the forward test, on arrays of worlds (rows) by days.

Ports of research_V0.11/b_D5.py (batch D5), unchanged but for two V0.12 conventions, both checked against V0.11's own functions by
tests_l2/test_c3.py: a daily difference below 1e-12 is 0 and a variance at or below 1e-18 gives t = 0 (L2-11; D5 used the second one already), and
the harm bound uses the simulated fixed-b value of L2-13 (V0.11: the polynomial's 1.866, which stays the reading beside).

  the box        730 days; looks on days 28, 56, .., 728 (26); no pass before look 7 (day 196) nor before the first day of a top-decile volatility
  the statistic  t of the mean with the Bartlett fixed-b long-run variance, M = 0.1 x days (2.8)
  boundaries     Lan-DeMets O'Brien-Fleming-type spending in information time, mapped look by look to the fixed-b law ('tLD', D5's choice)
  futility       conditional power under the current trend below 10% from look 13 on
  harm           the Wang-Ramdas unknown-variance t e-process (O1, option (b)), killed at e >= 20 from day 28; the return harm bound
Everything here is arithmetic on arrays: no file is read, no random number is drawn except in q_draws (a replay of D5's draws at its recorded seed)."""
import math
import numpy as np
from numba import njit
from scipy import stats as sst
from scipy.optimize import brentq
from scipy.special import logsumexp

T_DAYS = 730; LOOKS = np.arange(28, 729, 28); K = len(LOOKS); INFO = LOOKS / 728.; LOOKS13 = LOOKS[:13]
FLOOR_LOOK = 7; FUT_FROM = 12; CP_MIN = .10; NONE = K                              # looks are counted from 0 in arrays; NONE: no such look
DUST = 1e-12; VFLOOR = 1e-18
WR_C = 100.; KILL_E = 20.; MIN_N = 28; NO_DAY = T_DAYS + 1                          # the e-process: prior scale 1 / sqrt(c) = 0.1 SD a day, read from day 28
R_MIX = .1; HARM_POINTS = -.01                                                    # the mSPRT's r; the return harm bound, one point a year
KIND_B = dict(fbB1=('bartlett', .1), fbB2=('bartlett', .2), fbQ1=('qs', .1), fbQ2=('qs', .2)); FFT_KINDS = ('nw10',) + tuple(KIND_B)

def dust(x): return np.where(np.abs(x) < DUST, 0., x)

# ------------------------------------------------------------------ the t of the mean at the looks
_W = {}
def kernel_w(kind, n):
    """the weights of lags 1 .. n-1"""
    if (kind, n) in _W: return _W[(kind, n)]
    k = np.arange(1, n, dtype=float)
    if kind == 'nw10': w = np.where(k <= 10, 1 - k / 11., 0.)
    else:
        kern, b = KIND_B[kind]; M = max(b * n, 1.)
        if kern == 'bartlett': w = np.clip(1 - k / M, 0, None)
        else: z = 6 * np.pi * (k / M) / 5; w = 25 / (12 * np.pi ** 2 * (k / M) ** 2) * (np.sin(z) / z - np.cos(z))
    _W[(kind, n)] = w; return w

def acov(xc):
    n = xc.shape[1]; nfft = 1 << int(np.ceil(np.log2(2 * n))); F = np.fft.rfft(xc, nfft, axis=1); return np.fft.irfft(F * np.conj(F), nfft, axis=1)[:, :n] / n

def stats_at(X, n, kinds=('fbB1',)):
    """the mean of the first n days and, per variance kind, its standard error (inf where the variance is at the floor, so t = 0)"""
    xn = X[:, :n]; m = xn.mean(1); xc = xn - m[:, None]; g0 = (xc * xc).sum(1) / n; se = {}
    if 'iid' in kinds: v = g0 * n / (n - 1); se['iid'] = np.where(v > VFLOOR, np.sqrt(v / n), np.inf)
    fk = [k for k in kinds if k in FFT_KINDS]
    if fk:
        ac = acov(xc)[:, 1:n]
        for k in fk: v = g0 + 2 * ac @ kernel_w(k, n); se[k] = np.where(v > VFLOOR, np.sqrt(np.maximum(v, 1e-300) / n), np.inf)
    if 'weekly' in kinds:                                                         # t on the complete weeks, held as the se that gives it
        nw = n // 7; S = xn[:, :nw * 7].reshape(len(xn), nw, 7).sum(2); vs = S.var(1, ddof=1)
        with np.errstate(divide='ignore', invalid='ignore'): tw = np.where(vs > 49 * VFLOOR, S.mean(1) / np.sqrt(vs / nw), 0.); se['weekly'] = np.where(tw != 0, m / tw, np.inf)
    return m, se

def tstat(m, se):
    with np.errstate(divide='ignore', invalid='ignore'): t = m / se
    return np.where(np.isfinite(t), t, 0.)

def look_stats(X, looks=LOOKS, kinds=('fbB1',)):
    """(means, {kind: standard errors}), each worlds x looks"""
    M = np.empty((len(X), len(looks))); SE = {k: np.empty((len(X), len(looks))) for k in kinds}
    for j, n in enumerate(looks):
        M[:, j], se = stats_at(X, int(n), kinds)
        for k in kinds: SE[k][:, j] = se[k]
    return M, SE

def look_t(X, looks=LOOKS, kind='fbB1'): M, SE = look_stats(X, looks, (kind,)); return tstat(M, SE[kind])

def first_true(B, none): a = B.any(1); return np.where(a, B.argmax(1), none)

# ------------------------------------------------------------------ the mixture SPRT (app/seqtest.py) and the Wang-Ramdas e-process, read daily
def running(X):
    n = np.arange(1, X.shape[1] + 1, dtype=float); cs = np.cumsum(X, 1); cs2 = np.cumsum(X * X, 1); m = cs / n
    with np.errstate(invalid='ignore', divide='ignore'): v = np.where(n > 1, (cs2 - n * m * m) / np.maximum(n - 1, 1), np.nan)
    return n, m, np.maximum(np.nan_to_num(v, nan=1e-10), 1e-10), cs, cs2            # seqtest.stats: the variance is at least 1e-10

def msprt_loge(n, m, v, r): a = 1 + n * r * r; return .5 * np.log(1 / a) + n * n * r * r * m * m / (2 * v * a)

def msprt_maxloge(loge, m, n, h, sign=1): return np.where((n >= MIN_N) & (sign * m > 0), loge, -np.inf)[:, :h].max(1)

def wr_loge(S, V, n, c=WR_C):
    """log of the Wang-Ramdas (Lai) scale-invariant normal-mixture t e-process of H0 'mean <= 0' after n days with sum S and sum of squares V:
    0.5 log(c / (n + c)) - (n / 2) log(1 - S^2 / ((n + c) V)); -inf while the sum is not above 0. Adding a positive constant to every day raises
    S^2 / V, so on a series with a mean below 0 it is at most what it is on the centred one"""
    with np.errstate(invalid='ignore', divide='ignore'): q = np.where(V > 0, S * S / ((n + c) * V), 0.)
    return np.where(S > 0, .5 * np.log(c / (n + c)) - n / 2 * np.log1p(-q), -np.inf)

def wr_daily(Y): return wr_loge(np.cumsum(Y, 1), np.cumsum(Y * Y, 1), np.arange(1, Y.shape[1] + 1, dtype=float))

def kill_day(Y, thr=KILL_E):
    """the first day from day 28 on which the e-process of 'the mean of y is above 0' reaches thr (NO_DAY: none); the harm direction is y = -x"""
    ok = wr_daily(Y) >= math.log(thr); ok[:, :MIN_N - 1] = False; f = first_true(ok, Y.shape[1]); return np.where(f < Y.shape[1], f + 1, NO_DAY)

# ------------------------------------------------------------------ boundaries
GRID = np.linspace(-12, 18, 12001); DX = GRID[1] - GRID[0]

def ld_spend(t, alpha): return 2 * sst.norm.sf(sst.norm.isf(alpha / 2) / np.sqrt(t))

def ld_recursion(info, alpha=None, bounds=None, theta=0.):
    """the score process B(I) ~ N(theta I, I) read at the information fractions `info`: with alpha, the one-sided Lan-DeMets O'Brien-Fleming-type
    boundaries (z scale) that spend it (theta must be 0); with bounds, the probability of crossing them by each look (Armitage-McPherson-Rowe)"""
    x = GRID; dens = None; prev = 0.; spent = 0.; b = []; cum = []; p = 0.
    for k, I in enumerate(info):
        dI = I - prev; s = math.sqrt(dI)
        if dens is None: dens = sst.norm.pdf(x, theta * dI, s)
        else: h = int(8 * s / DX + abs(theta) * dI / DX) + 1; kx = np.arange(-h, h + 1) * DX; dens = np.convolve(dens, sst.norm.pdf(kx, theta * dI, s) * DX, mode='same')
        tail = np.cumsum(dens[::-1])[::-1] * DX - dens * DX / 2                    # the mass above each grid point, by the trapezoid rule
        if bounds is None:
            target = ld_spend(I, alpha) - spent
            if target <= 0 or target < tail[-1]: c = x[-1]; bk = np.inf
            else:
                i = min(max(np.searchsorted(-tail, -target), 1), len(x) - 1); t0, t1 = tail[i - 1], tail[i]; c = x[i - 1] + (t0 - target) / max(t0 - t1, 1e-300) * DX; bk = c / math.sqrt(I)
            b.append(bk); spent = float(ld_spend(I, alpha))
        else:
            c = bounds[k] * math.sqrt(I); p += float(np.interp(c, x, tail)) if c < x[-1] else 0.; cum.append(p)
        dens = np.where(x >= c, 0., dens); prev = I
    return np.array(b if bounds is None else cum)

def ld_bounds(info, alpha): return ld_recursion(info, alpha)
def known_power(ir, bounds, info=INFO, days=728): return ld_recursion(info, bounds=bounds, theta=ir * math.sqrt(days / 365.))

def known_mde80(alpha, info=INFO, days=728):
    """the annual IR with power 0.8 by the last look under known variance (power.md 5.2, sim H: 1.84, 2.04, 2.35 at 0.05, 0.025, 0.0125)"""
    b = ld_bounds(info, alpha); return brentq(lambda ir: known_power(ir, b, info, days)[-1] - .8, .1, 8., xtol=1e-4)

def q_draws(looks, Rq, seed, kind='fbB1'):
    """D5's null draws of the fixed-b variance factor of iid N(0, 1) paths (b_D5.q_draws: 730-day paths, 2,000 at a time)"""
    rng = np.random.default_rng(seed); out = {int(n): [] for n in looks}
    for s in range(0, Rq, 2000):
        X = rng.standard_normal((min(2000, Rq - s), T_DAYS))
        for n in out: xn = X[:, :n]; xc = xn - xn.mean(1)[:, None]; out[n].append(np.maximum((xc * xc).sum(1) / n + 2 * acov(xc)[:, 1:n] @ kernel_w(kind, n), 1e-300))
    return {n: np.concatenate(v) for n, v in out.items()}

def fb_sf(c, Q): return float(np.exp(logsumexp(sst.norm.logsf(c * np.sqrt(Q))) - np.log(len(Q))))

def fb_map(cz, Q):
    """the fixed-b boundary with the marginal tail of the z boundary cz at this look (b_D5.fb_map)"""
    if not np.isfinite(cz): return np.inf
    target = sst.norm.logsf(cz); f = lambda c: np.log(fb_sf(c, Q)) - target; lo, hi = max(cz * .5, 1e-3), cz * 2 + 5
    while f(hi) > 0: hi *= 2
    return brentq(f, lo, hi, xtol=1e-6)

# ------------------------------------------------------------------ the group-sequential rule
def crossing(t, bounds): return first_true(t >= np.asarray(bounds)[None, :], t.shape[1])

def futility(t, bounds, info=INFO, frm=FUT_FROM):
    """the first look from `frm` on (never the last) with conditional power under the current trend below 10%, below the boundary"""
    n = t.shape[1]; c = bounds[-1]
    with np.errstate(divide='ignore', invalid='ignore'): cp = sst.norm.sf((c - t[:, :n - 1] / np.sqrt(info[None, :n - 1])) / np.sqrt(1 - info[None, :n - 1]))
    return first_true((cp < CP_MIN) & (np.arange(n - 1)[None, :] >= frm) & (t[:, :n - 1] < np.asarray(bounds)[None, :n - 1]), n)

def gst_pass(t, bounds, last=K - 1, fut_from=None, info=INFO):
    """pass by look `last` (0-based) of the bare one-sided test, or of the test with the futility stop when fut_from is given"""
    fc = crossing(t, bounds); ok = (fc < t.shape[1]) & (fc <= last); return ok if fut_from is None else ok & (fc < futility(t, bounds, info, fut_from))

def scale_factor(T, bounds, alpha):
    """(factor, pass rate at the nominal boundaries): the smallest common factor >= 1 on every boundary at which the pass rate over the worlds (rows of
    T) is <= alpha, rounded up to 1e-6. With n worlds at most floor(alpha n) may pass, so the factor lies just above the next largest of the
    worlds' max_k t_k / b_k"""
    m = (T / np.asarray(bounds)[None, :]).max(1); n = len(m); k = int(math.floor(alpha * n + 1e-9)); s = np.sort(m)[::-1]; rate = float((m >= 1.).mean())
    if k >= n or rate <= alpha: return 1., rate
    f = max(1., (math.floor(s[k] * 1e6) + 1) / 1e6); assert (m >= f).sum() <= k; return f, rate

def harm_bound_look(M, SE, cv, ann_sd=None, unit_sd=None):
    """the first look at which the one-sided 95% upper bound of the annualized mean is below -1 point a year; the series is first put on the record's
    own scale: ann_sd (points a year / 100) over unit_sd (the series' annual SD). A look without a variance has no bound beyond its mean"""
    s = 1. if ann_sd is None else ann_sd / unit_sd; return first_true(365 * s * (M + cv * np.where(np.isfinite(SE), SE, 0.)) < HARM_POINTS, M.shape[1])

def classify(promo, fut, harm, kill):
    """the first event of a record's box (b_D5_report.classify): looks (NONE = none) for promotion, futility and the harm bound, a day for the kill.
    A stop on the day of a promotion wins; kill before harm bound before futility. Returns the masks and the day of the promotion"""
    big = 10 ** 6; d = lambda k: np.where(k < K, LOOKS[np.minimum(k, K - 1)], big); tp, th, tf = d(promo), d(harm), d(fut); tk = np.where(kill <= T_DAYS, kill, big)
    p = (tp < big) & (tp < np.minimum(np.minimum(th, tf), tk)); k = ~p & (tk < big) & (tk <= th) & (tk <= tf); h = ~p & ~k & (th < big) & (th <= tf); f = ~p & ~k & ~h & (tf < big)
    return dict(promote=p, kill=k, harm=h, futile=f, day=tp)

def binom_band(p, n, looks=K, level=.05):
    """the exact binomial band of a cumulative crossing count at simultaneous level 95% over the looks (D5.5)"""
    if p <= 0: return 0, 0
    q = level / (2 * looks); return int(sst.binom.ppf(q, n, p)), int(sst.binom.isf(q, n, p))

def d5_band(n, p0=.05): return p0 + 1.96 * math.sqrt(p0 * (1 - p0) / n)          # D5's reading of '<= 5%' at n runs (0.0543 at 10,000)
def se(p, n): return math.sqrt(max(p * (1 - p), 0.) / n) if n else float('nan')

if __name__ == '__main__': print(__doc__)
