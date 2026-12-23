"""research_V0.12 statistics: a byte copy of research_V0.11/lib_stats.py at the start of batch L2 (hash in out/lib_provenance.csv);
every change carries a comment naming the V0.11 deviation that found it. V0.11's description follows.

research_V0.11 statistics (batch L, L.7; PREREG 2.8). Packages arch/statsmodels/lifelines/river are not installed, so everything is
implemented here and validated in batch L (test_lib.py, acceptance A4). Ported pieces: the stationary bootstrap and the metric helpers of
goal_research/vol_core/stats_lib.py (rewritten, vectorized); everything else is written from the cited papers.

Trial wrapper (2.9, methodology-R7; batch L fix round): every fit, test and comparison named in GUARDED_NAMES (end of file) refuses a call
without a registered key (call it with key=...); the unguarded implementations _<name> are for lib's own composition, lib_power's
synthetic worlds and test_lib only (lib.audit_raw_calls refuses a batch script that uses them).

Conventions: daily simple returns; CVaR 5% = the mean of the worst ceil(5% n) daily returns (a negative number; "better" = higher);
loss differentials d_t = loss(benchmark) - loss(arm), so d > 0 favours the arm; one-sided tests are for the arm being better."""
import math, json, os, itertools, warnings
import numpy as np, pandas as pd
from scipy import stats as sst

A = 365.

# ------------------------------------------------------------------ the zero-variance and dust convention (PREREG-2 L2-11)
# V0.12 fix (V0.11 deviations D-D5-3 and D-D5-4, D-D12-7, R 2.4 B3 finding 5; carry.md 2.3 L2-11): V0.11's batches treated zero
# variance and float noise differently (sharpe gave NaN for a constant series, fixedb_t divided by 1e-300, differences of 1e-16 to 1e-21
# produced t-values from rounding). One convention for every guarded statistic of this file:
#   * abs(d) < DUST is 0 in every loss differential and every series a statistic tests (dust());
#   * a constant series has Sharpe 0;
#   * a difference of two identical series (every value dust) is `constant`: t undefined (NaN), p = 1;
#   * a variance estimate per observation <= VAR_MIN gives t = 0, flagged `var_floor` (p then follows from t = 0).
# The thresholds are absolute, so the series must be on a scale where real differences exceed 1e-12 (returns, bp, QLIKE and the other
# scale-free losses of PREREG 2.8 are; a loss on raw minute variances would not be). Every result dict of a statistic that applies the
# convention carries the keys `constant` and `var_floor`.
# Missing data are not under the convention (L2 fix round 1 of R1, verifier finding on L2-11; V0.11 deviations D-D5-3, D-D5-4, D-D12-7):
# the convention covers constant, near-constant and identical series only. A series with a NaN (a missing day), an empty series or one
# value, and a variance or SD that is not finite give NaN statistics (t, p, Sharpe), never t = 0, Sharpe 0, `constant` or `var_floor`
# (the first V0.12 version turned a NaN variance into the floor and ignored NaN in all_dust, so a missing day produced a plausible t = 0,
# p = 0.5 or p = 1). Where V0.11 returned NaN, V0.12 returns NaN; where V0.11 returned a number computed from NaN (paired_boot's
# p = 0.0, ledoit_wolf_sharpe's p = 1 / (B + 1), cluster_boot's p = 0.0 for a NaN estimate; sr_moments' 0), V0.12 returns NaN.
# One value (last fix round, finding A-6 of the re-check on L2-11; the same V0.11 deviations): newey_west, fixedb_t, paired_boot,
# clark_west and ledoit_wolf_sharpe still gave t = 0, p = 0.5 and `var_floor` for a series of one value, and cluster_boot for one
# cluster: a variance that was never measured. They return NaN now, as sharpe and dm_hln did (their estimate is kept).
# stepm and spa keep NaN as "no observation" (a member off its span, their documented input). A member with fewer than two observations
# has no measured variance: t NaN, neither `constant` nor `var_floor`, out of the step-downs and of T with adjusted p = 1 (it can never
# be rejected). An infinite value is no observation and no loss: stepm and spa refuse it (ValueError; before, such a member got t = 0 and
# `var_floor`). mcs refuses NaN, infinite values and fewer than two days (its input has none).
DUST = 1e-12
VAR_MIN = 1e-18

def dust(x):
    """a float copy of x with every abs(value) < DUST set to exactly 0 (NaN kept)"""
    x = np.array(x, dtype=float)
    with np.errstate(invalid='ignore'): x[np.abs(x) < DUST] = 0.
    return x

def loss_diff(loss_ref, loss_arm):
    """the loss differential d = loss(reference) - loss(arm) (d > 0 favours the arm) with the dust convention applied; batch scripts form
    every loss differential through this function (PREREG-2 L2-11)"""
    return dust(np.asarray(loss_ref, float) - np.asarray(loss_arm, float))

def all_dust(x, nan_ok=False):
    """True if x is the difference of identical series: it has at least one value, no NaN, and every value is dust. V0.12 fix round
    (L2-11; V0.11 deviations D-D5-3, D-D5-4): a NaN (a missing day) or an empty series is not `constant` (the first V0.12 version ignored
    NaN, so zeros and a NaN were `constant` with p = 1). nan_ok=True is for stepm and spa only, whose NaN entries mean that a member has no
    observation on that day (off its span): there only the finite values count (a member with none is dust here; stepm and spa take a
    member with fewer than two observations out before they ask, finding A-6)."""
    x = np.asarray(x, float)
    if nan_ok: x = x[np.isfinite(x)]; return bool(np.all(np.abs(x) < DUST))
    with np.errstate(invalid='ignore'): return bool(len(x) > 0 and np.all(np.abs(x) < DUST))

def conv_t(mean, var, n, constant=False, se=None):
    """t under the convention (L2-11; V0.11 deviations D-D5-3, D-D5-4): (NaN, False) if constant; (NaN, False) if the mean, the variance
    or se is NaN (missing data are not under the convention, L2 fix round of R1); (0, True) if var <= VAR_MIN; else (t, False) with t = mean / se when se is given (V0.11's own
    formula, so t is bit-identical to V0.11's on ordinary series; L2 fix round of R1, verifier finding: mean / sqrt(se * se * n / n)
    differed from V0.11's mean / se in the last bit) or mean / sqrt(var / n) otherwise. var is the variance per observation (the long-run
    variance for HAC statistics)."""
    if constant: return np.nan, False
    if np.isnan(var) or np.isnan(mean) or (se is not None and np.isnan(se)): return np.nan, False
    if var <= VAR_MIN: return 0., True
    return float(mean / se) if se is not None else float(mean / np.sqrt(var / n)), False

def _nan_input(*xs):
    """True if any of the arrays holds a NaN or infinite value, or is empty (missing data: the statistic is NaN; L2 fix round of R1 on L2-11,
    V0.11 deviations D-D5-3, D-D5-4)"""
    return any((len(np.asarray(v, float)) == 0) or not np.all(np.isfinite(np.asarray(v, float))) for v in xs)

def _flat(x):
    """True if x has finite values and they are all equal within DUST (a zero-variance series known before any resampling; PREREG-2
    L2-4, V0.11 deviation D-B6-16); an all-dust series is `constant` (all_dust) and is tested before this"""
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return bool(len(x) > 0 and float(x.max() - x.min()) < DUST)

def _zero_var(x):
    """True if x has finite values and is flat (_flat) or its sample variance per observation (ddof 0, over the finite values) is
    <= VAR_MIN: a zero-variance series known before any resampling. L2 fix round of R2 (verifier finding on L2-4; V0.11 deviation
    D-B6-16): stepm screened only the range (< DUST), so a near-constant member (range >= DUST, variance <= VAR_MIN) was found only by
    the bootstrap, after it had taken part in the automatic block choice"""
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return bool(len(x) > 0 and (float(x.max() - x.min()) < DUST or float(np.var(x)) <= VAR_MIN))

# ------------------------------------------------------------------ block length and the stationary bootstrap
def _acov(x, k):
    x = np.asarray(x, float) - np.mean(x); n = len(x)
    return float(np.dot(x[:n - k], x[k:]) / n) if k < n else 0.

def politis_white(x, floor=None):
    """optimal mean block of the stationary bootstrap: Politis-White (2004) with the Patton-Politis-White (2009) correction
    (flat-top lag window, m-hat rule with c = 2 and K_N = max(5, sqrt(log10 n)))"""
    x = np.asarray(pd.Series(x).dropna(), float); n = len(x)
    if n < 20: return float(floor or 1)
    KN = max(5, int(np.ceil(np.sqrt(np.log10(n))))); mmax = int(np.ceil(np.sqrt(n))) + KN; bmax = int(np.ceil(min(3 * np.sqrt(n), n / 3)))
    c = 2.; g0 = _acov(x, 0)
    if g0 <= 0: return float(floor or 1)
    rho = np.array([_acov(x, k) / g0 for k in range(mmax + KN + 1)])
    thr = c * np.sqrt(np.log10(n) / n); mhat = None
    for m in range(1, mmax + 1):
        if np.all(np.abs(rho[m + 1:m + KN + 1]) < thr): mhat = m; break
    if mhat is None: mhat = mmax
    M = min(2 * mhat, mmax)
    lam = lambda s: 1. if abs(s) <= .5 else (2 * (1 - abs(s)) if abs(s) <= 1 else 0.)
    G = 0.; g = 0.
    for k in range(-M, M + 1):
        R = _acov(x, abs(k)); w = lam(k / M) if M > 0 else (1. if k == 0 else 0.)
        G += w * abs(k) * R; g += w * R
    D = 2 * g * g
    b = (2 * G * G / D) ** (1 / 3) * n ** (1 / 3) if D > 0 else 1.
    b = float(min(max(b, 1.), bmax))
    return max(b, float(floor)) if floor else b

def sb_indices(T, B, mean_block, seed=0, rng=None):
    """stationary bootstrap (Politis-Romano 1994) index matrix (B, T): geometric blocks with mean `mean_block`, circular wrap"""
    rng = rng or np.random.default_rng(seed); p = 1. / max(mean_block, 1.)
    idx = np.empty((B, T), np.int64); idx[:, 0] = rng.integers(0, T, size=B)
    new = rng.random((B, T)) < p; jump = rng.integers(0, T, size=(B, T))
    for t in range(1, T):
        idx[:, t] = np.where(new[:, t], jump[:, t], (idx[:, t - 1] + 1) % T)
    return idx

def block_of(x, floor=10): return max(float(floor), politis_white(x))

# ------------------------------------------------------------------ return metrics
def to_returns(eq): e = pd.Series(eq).dropna(); return e.pct_change().dropna()

def cagr(r):
    r = np.asarray(r, float); return float(np.exp(np.log1p(r).sum() * A / len(r)) - 1) if len(r) else np.nan

def maxdd(r):
    c = np.cumprod(1 + np.asarray(r, float)); pk = np.maximum.accumulate(np.r_[1., c])[1:]; return float((c / pk - 1).min())

def cvar(r, a=.05):
    r = np.sort(np.asarray(r, float)); k = max(1, int(np.ceil(a * len(r)))); return float(r[:k].mean())

def sharpe(r):
    """annualized Sharpe ratio; V0.12 (L2-11, V0.11 deviation D-D12-7): a constant series (variance <= VAR_MIN) has Sharpe 0, not NaN;
    a series with a NaN, or with fewer than two values (SD not finite), has Sharpe NaN as in V0.11 (L2 fix round: the first V0.12
    version gave 0 there)"""
    r = np.asarray(r, float)
    if len(r) < 2: return np.nan
    s = r.std(ddof=1)
    if not np.isfinite(s): return np.nan
    return float(r.mean() / s * np.sqrt(A)) if s * s > VAR_MIN else 0.

def calmar(r): m = maxdd(r); return float(cagr(r) / abs(m)) if m < 0 else np.nan

def under_water(r):
    c = np.cumprod(1 + np.asarray(r, float)); pk = np.maximum.accumulate(np.r_[1., c])[1:]; uw = c < pk * (1 - 1e-12)
    best = cur = 0
    for u in uw: cur = cur + 1 if u else 0; best = max(best, cur)
    return float(uw.mean()), int(best)

def metrics(r):
    r = np.asarray(r, float); uw = under_water(r)
    return dict(cagr=cagr(r) * 100, maxdd=maxdd(r) * 100, cvar5=cvar(r) * 100, sharpe=sharpe(r), calmar=calmar(r), uw_share=uw[0] * 100, uw_longest=uw[1],
                vol=float(r.std(ddof=1) * np.sqrt(A) * 100), n=int(len(r)))

# vectorized over bootstrap rows (R: (B, T))
def _v_cagr(R): return np.exp(np.log1p(R).sum(-1) * A / R.shape[-1]) - 1
def _v_mdd(R):
    c = np.cumprod(1 + R, axis=-1); pk = np.maximum.accumulate(np.concatenate([np.ones(R.shape[:-1] + (1,)), c], -1), -1)[..., 1:]; return (c / pk - 1).min(-1)
def _v_cvar(R, a=.05):
    k = max(1, int(np.ceil(a * R.shape[-1]))); return np.sort(R, -1)[..., :k].mean(-1)
def _v_sharpe(R):
    # V0.12 (L2-11, V0.11 deviation D-D12-7): a constant row has Sharpe 0; a row with a NaN (SD not finite) has Sharpe NaN, as in V0.11
    # (L2 fix round: the first V0.12 version gave such a row Sharpe 0)
    sd = R.std(-1, ddof=1); fin = np.isfinite(sd); ok = fin & (sd * sd > VAR_MIN)
    return np.where(ok, R.mean(-1) / np.where(ok, sd, 1.) * np.sqrt(A), np.where(fin, 0., np.nan))
def _v_mean(R): return R.mean(-1)
VSTAT = dict(cagr=_v_cagr, maxdd=_v_mdd, cvar=_v_cvar, sharpe=_v_sharpe, mean=_v_mean)

def paired_boot(ra, rb, stat='cvar', B=5000, seed=0, mean_block=None, floor=10, chunk=500):
    """paired stationary bootstrap of stat(ra) - stat(rb) on the same resampled days. Returns est, se, t = est/se, the one-sided p of
    H0: delta <= 0 (centred: P*(delta* - est >= est)), 90% and 95% percentile CIs and the block. stat in cagr, maxdd, cvar, sharpe, mean."""
    a = np.asarray(ra, float); b = np.asarray(rb, float); f = VSTAT[stat] if isinstance(stat, str) else stat
    if mean_block is None: mean_block = block_of(a - b, floor)
    # V0.12 fix round (L2-11; V0.11 deviations D-D5-3, D-D5-4): a missing day (NaN) in either arm gives a NaN result, never the
    # convention (V0.11 returned t NaN with p = 0.0 for 'mean' and finite numbers for 'cvar'; the first V0.12 version returned t = 0
    # flagged, p = 0.5, or a finite Sharpe difference)
    if _nan_input(a, b) or len(a) < 2:             # one day (finding A-6): its estimate exists, its variance was never measured
        e1 = np.nan if _nan_input(a, b) else float(f(a[None])[0] - f(b[None])[0])
        return dict(est=e1, se=np.nan, t=np.nan, p=np.nan, ci90=(np.nan, np.nan), ci95=(np.nan, np.nan), block=float(mean_block), B=int(B), constant=False, var_floor=False)
    if all_dust(a - b):                            # V0.12 (L2-11; D-D5-3, D-D5-4): identical series are `constant` (t undefined, p = 1)
        return dict(est=0., se=0., t=np.nan, p=1., ci90=(0., 0.), ci95=(0., 0.), block=float(mean_block), B=int(B), constant=True, var_floor=False)
    est = float(f(a[None])[0] - f(b[None])[0]); rng = np.random.default_rng(seed); D = []
    if abs(est) < DUST: est = 0.                   # V0.12 (L2-11; D-D5-3): dust
    for s in range(0, B, chunk):
        idx = sb_indices(len(a), min(chunk, B - s), mean_block, rng=rng); D.append(f(a[idx]) - f(b[idx]))
    D = np.concatenate(D); se = float(D.std(ddof=1))
    # V0.12 (L2-11; D-D5-4): the bootstrap variance per observation <= VAR_MIN gives t = 0, flagged; otherwise t = est / se, V0.11's formula
    t, vf = conv_t(est, se * se * len(a), len(a), se=se)
    p = .5 if vf else float(np.mean((D - est) >= est))
    return dict(est=est, se=se, t=t, p=p, ci90=(float(np.percentile(D, 5)), float(np.percentile(D, 95))),
                ci95=(float(np.percentile(D, 2.5)), float(np.percentile(D, 97.5))), block=float(mean_block), B=int(B), constant=False, var_floor=vf)

# ------------------------------------------------------------------ HAC, fixed-b
def lrv(x, M, kernel='bartlett'):
    """long-run variance of x (demeaned) with bandwidth M (in lags; fixed-b uses M = b T) and kernel bartlett (w = 1 - k/M) or qs"""
    x = np.asarray(x, float) - np.mean(x); n = len(x); v = float(np.dot(x, x) / n)
    if kernel == 'bartlett':
        for k in range(1, n):
            w = 1 - k / M
            if w <= 0: break
            v += 2 * w * _acov(x, k)
        return v
    if kernel == 'qs':
        for k in range(1, n):
            z = 6 * np.pi * (k / M) / 5; w = 25 / (12 * np.pi ** 2 * (k / M) ** 2) * (np.sin(z) / z - np.cos(z)); v += 2 * w * _acov(x, k)
        return v
    raise ValueError(kernel)

def newey_west(x, lag=None):
    """t of the mean with the Newey-West (Bartlett, lag L, weights 1 - k/(L+1)) variance"""
    x = dust(x); n = len(x); L = int(lag if lag is not None else np.floor(4 * (n / 100) ** (2 / 9)))   # V0.12 (L2-11; D-D5-3): dust
    if n < 2: return dict(mean=float(x[0]) if n else np.nan, se=np.nan, t=np.nan, p_one=np.nan, p_two=np.nan, lag=L, constant=False, var_floor=False)   # no data, or one value (finding A-6): NaN
    xc = x - x.mean(); v = float(np.dot(xc, xc) / n)
    for k in range(1, L + 1): v += 2 * (1 - k / (L + 1)) * _acov(xc, k)
    # V0.12 (L2-11, D-D5-4): no division by 1e-300; a constant (all-dust) series has t undefined and p = 1, a variance <= VAR_MIN t = 0;
    # a series with a NaN gives NaN (fix round: all_dust and conv_t no longer read a missing day as constant or as the variance floor)
    const = all_dust(x); t, vf = conv_t(x.mean(), v, n, const); se = float(np.sqrt(max(v, 0.) / n))     # max(NaN, 0.) is NaN
    if const: return dict(mean=0., se=se, t=t, p_one=1., p_two=1., lag=L, constant=True, var_floor=False)
    return dict(mean=float(x.mean()), se=se, t=t, p_one=float(1 - sst.norm.cdf(t)), p_two=float(2 * (1 - sst.norm.cdf(abs(t)))), lag=L, constant=False, var_floor=vf)

# Kiefer-Vogelsang (2005) fixed-b critical values for the Bartlett kernel: cv(b) = a0 + a1 b + a2 b^2 + a3 b^3 (right tail)
KV_BARTLETT = {.90: (1.2816, 1.3040, .5135, -.3386), .95: (1.6449, 2.1859, .3142, -.3427), .975: (1.9600, 2.9694, .4160, -.5324), .99: (2.3263, 4.1618, .5368, -.9077)}
# (batch L fix round, verifier finding: the 99% row was first written from a wrong recollection as (4.0571, .6551, -.6704); corrected to the
#  Kiefer-Vogelsang (2005) Bartlett row as recalled independently by the verifier and by batch L; the simulated fixed-b limit sits
#  0.02 below the polynomial at 95%, 97.5% and, with this row, 99% alike (test_lib.A4). The paper could not be re-read here: D-L4.)

def kv_cv(b, level=.95):
    a = KV_BARTLETT[level]; return a[0] + a[1] * b + a[2] * b ** 2 + a[3] * b ** 3

# V0.12 fix (L2-13; V0.11 deviation D-L4, R 6.2): the Kiefer-Vogelsang Bartlett polynomial above was written from recollection (its 99%
# row was wrong once) and the paper could not be read, yet V0.11's fixedb_t took its 95% critical value (cv95, reject5) from it. PREREG-2
# 2.8: fixed-b critical values come from simulation and the polynomial is printed beside. The primary table is FB_REPS iid N(0, 1) paths
# of FB_STEPS steps simulated with seed FB_SEED (the PREREG-2 2.8 seed-table seed of batch L2's shared inputs, b = 1, a = 0: the table
# is an input of every later batch), with V0.11's algorithm (Kiefer-Vogelsang partial sums for the Bartlett kernel at integer M = b T);
# it is cached in cache/fixedb_cv.json under a key that names the kernel, b, the repetitions, the steps and the seed, together with the
# batch-means Monte Carlo SE of every quantile and the polynomial's values at its four levels. fixedb_t's cv95 and p_one now come from
# that table, and its cv95_kv prints the polynomial beside. V0.11's own cached tables (seed 7: 200,000 paths of 500 steps; seed 11:
# 400,000 of 1,000) are reproduced bit for bit by fixedb_table at their seeds (tests_l2/test_r2.py, L2-13). The steps are V0.11's A4
# setting (1,000), so A4's stored value is a like-for-like replication of the primary 95% value.
_FB_CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cache', 'fixedb_cv.json')
FB_LEVELS = tuple(np.round(np.r_[np.arange(.5, .99, .005), np.arange(.99, .9995, .0005)], 4))
FB_SEED = 20261222 + 1000 * 1 + 0      # PREREG-2 2.8 seed table: batch L2 (b = 1), a shared input (a = 0)
FB_REPS = 1_000_000                    # paths of the primary table
FB_STEPS = 1000                        # steps per path (V0.11's A4 setting)
FB_BATCHES = 50                        # batches of the batch-means Monte Carlo SE
_FB_MEMO = {}

def _fb_load():
    try:
        with open(_FB_CACHE) as f: return json.load(f)
    except Exception: return {}

def _fb_save(C):
    """add the tables in C to the cache file. V0.12 fix (L2-13; V0.11 deviation D-L4; L2 completion round of R2, the R2 verifier's finding
    8): the first V0.12 version wrote every save through the one name <cache>.tmp and then renamed it (V0.11's fixedb_cv_sim wrote
    straight into the cache file, which two writers cannot share either). Two workers that both found a table missing (cache/ is not
    in the repository, so every worker of a fresh checkout does) wrote through the same file: the second rename raised
    FileNotFoundError, which ends that worker's run, and the cache could be left as broken JSON, which _fb_load reads as an empty
    cache. Now each save writes its own temporary file (process id and a random suffix, so two threads of one process differ too) and
    renames it onto the cache, which replaces the file in one step; just before writing it reads the cache again and keeps every
    table another worker saved meanwhile. A table lost in the short time between that read and the rename is only simulated again
    later (same seed, same values). The temporary file is removed if the save fails."""
    os.makedirs(os.path.dirname(_FB_CACHE), exist_ok=True); tmp = f'{_FB_CACHE}.{os.getpid()}.{os.urandom(6).hex()}.tmp'
    cur = _fb_load(); cur.update(C)
    try:
        with open(tmp, 'w') as f: json.dump(cur, f, indent=1)
        os.replace(tmp, _FB_CACHE)
    finally:
        if os.path.exists(tmp): os.remove(tmp)

def _fb_abs_t(kernel, b, reps, T, seed):
    """|t| of `reps` simulated fixed-b t statistics of a mean: iid N(0, 1) paths of T steps, M = b T, generated in chunks of 4,000 paths
    with V0.11's algorithm unchanged (the Kiefer-Vogelsang partial-sum form of the Bartlett LRV for integer M, else the lag form)"""
    rng = np.random.default_rng(seed); M = b * T; ts = []
    k = np.arange(1, T)
    if kernel == 'bartlett': w = np.clip(1 - k / M, 0, None)
    else:
        z = 6 * np.pi * (k / M) / 5; w = 25 / (12 * np.pi ** 2 * (k / M) ** 2) * (np.sin(z) / z - np.cos(z))
    L = int(np.max(np.flatnonzero(np.abs(w) > 1e-10)) + 1) if np.any(np.abs(w) > 1e-10) else 0
    Mi = int(round(M))
    for s in range(0, reps, 4000):
        X = rng.standard_normal((min(4000, reps - s), T)); m = X.mean(1); Xc = X - m[:, None]
        if kernel == 'bartlett' and abs(M - Mi) < 1e-9:
            # Kiefer-Vogelsang partial-sum form of the Bartlett LRV (exact for integer M)
            S = np.cumsum(Xc, 1); v = 2 / (T * M) * (S[:, :-1] ** 2).sum(1) - 2 / (T * M) * (S[:, :T - Mi - 1] * S[:, Mi:T - 1]).sum(1)
        else:
            v = (Xc * Xc).sum(1) / T
            for j in range(1, L + 1): v += 2 * w[j - 1] * (Xc[:, :-j] * Xc[:, j:]).sum(1) / T
        ts.append(m / np.sqrt(v / T))
    return np.abs(np.concatenate(ts))

def fixedb_table(kernel='bartlett', b=.1, reps=FB_REPS, T=FB_STEPS, seed=FB_SEED, batches=FB_BATCHES, cache=True):
    """the simulated fixed-b table (V0.12 fix, PREREG-2 L2-13; V0.11 deviation D-L4: see the comment above _FB_CACHE): the quantiles at
    FB_LEVELS of the (symmetric) distribution of the fixed-b t of a
    mean, each with its batch-means Monte Carlo SE (`batches` contiguous batches of paths), the seed, repetitions and steps that produced
    it, and for the Bartlett kernel the Kiefer-Vogelsang polynomial at its four levels beside. Cached in cache/fixedb_cv.json under
    '<kernel>|<b>|<reps>|<steps>|<seed>|v012'; cache=False computes without reading or writing the cache. The quantiles are V0.11's
    (np.quantile of the |t| values and their negatives, one call per level), so V0.11's cached tables are reproduced at its seeds.
    PREREG-2 uses the Bartlett kernel at b = 0.1; another b or kernel is simulated on first use with the same settings (the QS lag form
    is slow at these settings). A batch that starts worker processes calls fixedb_table() once before it starts them, so that no
    worker simulates the table (about 30 s each on a fresh checkout); concurrent saves are safe either way (_fb_save)."""
    key = f'{kernel}|{b}|{reps}|{T}|{seed}|v012'
    if cache:
        rec = _FB_MEMO.get((_FB_CACHE, key)) or _fb_load().get(key)
        if isinstance(rec, dict) and rec.get('format') == 'v012': _FB_MEMO[(_FB_CACHE, key)] = rec; return rec
    a = _fb_abs_t(kernel, b, reps, T, seed); t = np.r_[a, -a]
    q = [float(np.quantile(t, lv)) for lv in FB_LEVELS]
    bq = np.array([np.quantile(np.r_[x, -x], FB_LEVELS) for x in np.array_split(a, batches)])
    rec = dict(format='v012', kernel=kernel, b=float(b), reps=int(reps), steps=int(T), seed=int(seed), batches=int(batches),
               levels=[float(v) for v in FB_LEVELS], q=q, se=[float(v) for v in bq.std(0, ddof=1) / np.sqrt(batches)],
               kv_polynomial=({str(lv): float(kv_cv(b, lv)) for lv in sorted(KV_BARTLETT)} if kernel == 'bartlett' else None),
               method='iid N(0, 1) paths; fixed-b t of the mean with M = b x steps; quantiles of |t| and -|t| (V0.11 lib_stats.fixedb_cv_sim)',
               numpy=str(np.__version__))
    if cache:
        C = _fb_load(); C[key] = rec; _fb_save(C); _FB_MEMO[(_FB_CACHE, key)] = rec
    return rec

def fixedb_cv_sim(kernel='bartlett', b=.1, reps=FB_REPS, T=FB_STEPS, seed=FB_SEED):
    """quantiles {level: value} (levels FB_LEVELS) of the simulated fixed-b distribution of the t statistic of a mean (fixedb_table);
    the distribution is symmetric. V0.12 fix (L2-13; V0.11 deviation D-L4): the defaults are the primary table of L2-13 (seed FB_SEED
    from PREREG-2's seed table, FB_REPS paths of FB_STEPS steps); V0.11's defaults were its own seed 7 with 200,000 paths of 500 steps,
    and its fixedb_t took the critical value from the recollected polynomial instead (the comment above _FB_CACHE)"""
    rec = fixedb_table(kernel, b, reps, T, seed)
    return {float(lv): float(v) for lv, v in zip(rec['levels'], rec['q'])}

def fixedb_cv(level=.95, b=.1, kernel='bartlett'):
    """the simulated fixed-b critical value of the t of a mean at a one-sided level (the primary table of L2-13, interpolated on
    FB_LEVELS; level 0.975 gives the two-sided 5% value)"""
    rec = fixedb_table(kernel, b); return float(np.interp(level, rec['levels'], rec['q']))

def fixedb_t(x, b=.1, kernel='bartlett'):
    """t of the mean with the fixed-b HAC variance (M = b T; Kiefer-Vogelsang 2005); the one-sided 95% critical value cv95 and the
    one-sided p from the simulated fixed-b table (V0.12, L2-13: seed FB_SEED, FB_REPS paths of FB_STEPS steps); for the Bartlett kernel
    the Kiefer-Vogelsang polynomial's 95% value is printed beside as cv95_kv (V0.11's critical value)"""
    x = dust(x); n = len(x); M = max(b * n, 1.)                   # V0.12 (L2-11; D-D5-3): dust
    # V0.12 fix (L2-13; V0.11 deviation D-L4): cv95 and reject5 from the simulated table, the polynomial beside (cv95_kv)
    tab = fixedb_table(kernel, b); lv = np.array(tab['levels']); cv = np.array(tab['q'])
    c95 = float(np.interp(.95, lv, cv)); ckv = float(kv_cv(b, .95)) if kernel == 'bartlett' else np.nan
    src = dict(cv95_kv=ckv, cv_source='simulated', cv_seed=tab['seed'], cv_reps=tab['reps'], cv_steps=tab['steps'])
    if n < 2: return dict(mean=float(x[0]) if n else np.nan, se=np.nan, t=np.nan, cv95=c95, p_one=np.nan, reject5=False, b=b, kernel=kernel, constant=False, var_floor=False, **src)   # finding A-6
    # V0.12 (L2-11, D-D5-4: V0.11 divided by 1e-300, so float noise gave t-values from rounding): the convention of conv_t; a series with
    # a NaN gives t and p NaN, as in V0.11 (fix round: the first V0.12 version read the NaN variance as the floor, t = 0 flagged)
    v = lrv(x, M, kernel); se = np.sqrt(max(v, 0.) / n); const = all_dust(x); t, vf = conv_t(x.mean(), v, n, const)
    if const: return dict(mean=0., se=float(se), t=t, cv95=c95, p_one=1., reject5=False, b=b, kernel=kernel, constant=True, var_floor=False, **src)
    def upper(tt):
        if tt <= cv[0]: return .5
        if tt >= cv[-1]: return float(1 - lv[-1])
        return float(1 - np.interp(tt, cv, lv))
    p = upper(t) if t >= 0 else 1 - upper(-t)
    return dict(mean=float(x.mean()), se=float(se), t=t, cv95=c95, p_one=float(p), reject5=bool(t > c95), b=b, kernel=kernel, constant=False, var_floor=vf, **src)

# ------------------------------------------------------------------ forecast comparisons
def dm_hln(d, h=1, lag=None):
    """Diebold-Mariano with the Harvey-Leybourne-Newbold correction; d = loss(ref) - loss(arm); HAC with lag L = max(h - 1, 5) (or
    `lag`) and the rectangular kernel of the original DM test (Bartlett weights if the rectangular estimate is not positive); t with
    T - 1 df. One-sided p: the arm is better. (Batch L found Bartlett weights at lag 6 oversized at h = 7: 7.1% vs 5.5%; acceptance A4.)"""
    d = np.asarray(d, float); d = dust(d[np.isfinite(d)]); T_ = len(d); L = int(lag if lag is not None else max(h - 1, 5))   # V0.12 (L2-11; D-D5-3): dust
    # V0.11 drops non-finite days by design (kept). V0.12 fix round (L2-11; D-D5-3, D-D5-4): fewer than two finite days give NaN (the first V0.12 version
    # called an empty differential `constant`, p = 1; V0.11 divided by zero there)
    if T_ < 2: return dict(stat=np.nan, dm=np.nan, mean=float(d.mean()) if T_ else np.nan, n=T_, lag=L, kernel='rectangular', p_one=np.nan, p_two=np.nan, constant=False, var_floor=False)
    dc = d - d.mean(); g = [float(np.dot(dc, dc) / T_)] + [_acov(dc, k) for k in range(1, L + 1)]
    v = g[0] + 2 * sum(g[1:]); kern = 'rectangular'
    if v <= 0: v = g[0] + 2 * sum((1 - k / (L + 1)) * g[k] for k in range(1, L + 1)); kern = 'bartlett'
    # V0.12 (L2-11, D-D5-3/D-D5-4): identical forecasts (all-dust d) are `constant` (p = 1); a variance <= VAR_MIN gives t = 0, flagged
    const = all_dust(d); dm, vf = conv_t(d.mean(), v, T_, const)
    if const: return dict(stat=np.nan, dm=np.nan, mean=0., n=T_, lag=L, kernel=kern, p_one=1., p_two=1., constant=True, var_floor=False)
    corr = np.sqrt(max((T_ + 1 - 2 * h + h * (h - 1) / T_) / T_, 1e-12)); s = float(dm * corr)
    return dict(stat=s, dm=float(dm), mean=float(d.mean()), n=T_, lag=L, kernel=kern, p_one=float(1 - sst.t.cdf(s, T_ - 1)), p_two=float(2 * (1 - sst.t.cdf(abs(s), T_ - 1))), constant=False, var_floor=vf)

def clark_west(y, f_small, f_big, h=1, lag=None):
    """Clark-West (2007) MSPE-adjusted test for nested models: f_t = e_s^2 - (e_b^2 - (f_s - f_b)^2); one-sided (big model better)"""
    y, fs, fb = (np.asarray(v, float) for v in (y, f_small, f_big))
    f = (y - fs) ** 2 - ((y - fb) ** 2 - (fs - fb) ** 2); r = _newey_west(f, lag if lag is not None else max(h - 1, 5))
    return dict(stat=r['t'], p_one=r['p_one'], mean=r['mean'], n=len(f), constant=r['constant'], var_floor=r['var_floor'])   # V0.12 (L2-11; D-D5-3, D-D5-4): flags

def qlike(rv, f):
    """QLIKE of a variance forecast f for the realized variance rv: rv/f - log(rv/f) - 1"""
    x = np.asarray(rv, float) / np.asarray(f, float); return x - np.log(x) - 1

def pinball(y, q, tau):
    y = np.asarray(y, float)[:, None] if np.ndim(q) == 2 else np.asarray(y, float); u = y - q
    return np.maximum(tau * u, (tau - 1) * u)

TAUS = np.arange(1, 100) / 100.
def crps_quantiles(y, Q, taus=TAUS):
    """CRPS approximated as 2 x the mean pinball loss over the 99 quantiles (Q: (n, 99))"""
    y = np.asarray(y, float); Q = np.asarray(Q, float); u = y[:, None] - Q
    return 2 * np.maximum(taus * u, (taus - 1) * u).mean(1)

def interval_score(y, lo, hi, alpha):
    """Gneiting-Raftery interval score of the central (1 - alpha) interval"""
    y, lo, hi = (np.asarray(v, float) for v in (y, lo, hi))
    return (hi - lo) + 2 / alpha * (lo - y) * (y < lo) + 2 / alpha * (y - hi) * (y > hi)

# ------------------------------------------------------------------ joint bootstrap machinery for StepM / SPA / MCS
def _joint_means(D, idx):
    """D (T, k) with NaN where a member has no day; idx (B, T) resampled rows -> (B, k) nanmeans"""
    out = np.empty((idx.shape[0], D.shape[1]))
    for j in range(D.shape[1]):
        X = D[idx, j]; out[:, j] = np.nanmean(X, 1)
    return out

def stepm(D, B=5000, seed=0, mean_block=None, alpha=.05, floor=10):
    """Romano-Wolf (2005) studentized StepM on members' mean loss differentials (D: (T, k) array or DataFrame on the union of days, NaN
    off a member's span; d > 0 favours the member). Each member: t_k = mean_k / se_k with se_k the SD of its bootstrap means over a
    shared resampling of calendar blocks. Returns t, step-down adjusted p (max-t), rejections at alpha."""
    names = list(D.columns) if isinstance(D, pd.DataFrame) else list(range(np.shape(D)[1])); D = dust(np.asarray(D, float))   # V0.12 (L2-11; D-D5-3): dust
    if np.isinf(D).any(): raise ValueError(f'stepm needs finite differentials (NaN = no observation): {int(np.isinf(D).sum())} infinite value(s) found (finding A-6)')
    # V0.12 (L2-11; V0.11 deviation D-B6-16, the defect L2-4 names): a member whose differential is all dust (the difference of identical
    # series) is `constant`: t undefined, adjusted p = 1, and it leaves every step-down maximum and the block choice (V0.11 gave it the
    # t-value 0/0, its step found no maximum and it inherited the running maximum as its adjusted p). A member whose bootstrap variance
    # per observation is <= VAR_MIN gets t = 0 (flagged) and a degenerate null at 0.
    # V0.12 fix (L2-4; V0.11 deviation D-B6-16): every zero-variance member has adjusted p = 1 and is out of every step-down maximum and
    # out of the block choice, so the other members' t and adjusted p are those of a run without it, bit for bit. Besides the constant
    # members above, a member is flagged `var_floor` (t = 0, L2-11) before the bootstrap when its finite values are all equal (range <
    # DUST, not all dust) or, L2 fix round of R2 (verifier finding on L2-4; D-B6-16), when its sample variance per observation is <=
    # VAR_MIN (_zero_var), and after the bootstrap when its bootstrap variance per observation is <= VAR_MIN (possible with a sample
    # variance above VAR_MIN, e.g. a strongly anti-persistent near-constant series). The first V0.12 version screened the range only and
    # chose the automatic block before the bootstrap had flagged anyone, so a near-constant member (range >= DUST) or a member flagged by
    # the bootstrap took part in the block choice and, when its span differed from the others', moved their t and p (the comment then
    # claimed bit-identity for every zero-variance member). Now, L2 fix round of R2: with the automatic block, a member flagged by the
    # bootstrap sends the run back to choose the block again without it and redraw the bootstrap (same seed), as a run without it would
    # (at most one pass per flagged member; an explicit mean_block needs no second pass). Before the L2-4 fix a zero-variance member stayed
    # in the step-down: its own step's maximum included its zero null column, so it set the running maximum to 1 for every member ranked
    # below it (and V0.11 gave a member with a positive constant differential t = inf and adjusted p = 0).
    k_ = D.shape[1]; n_k = np.sum(np.isfinite(D), 0); few = n_k < 2     # fewer than two observations: no measured variance (finding A-6)
    const = ~few & np.array([all_dust(D[:, j], nan_ok=True) for j in range(k_)], bool)     # NaN = off the member's span (L2-11 fix round; D-D5-3)
    flat = ~few & ~const & np.array([_zero_var(D[:, j]) for j in range(k_)], bool)
    m = np.where(const, 0., np.nanmean(np.where((const | (n_k == 0))[None, :], 0., D), 0)); m = np.where(n_k == 0, np.nan, m)
    auto = mean_block is None; out = const | flat | few
    while True:
        if auto:
            live = np.flatnonzero(~out)
            rm = np.nanmean(D[:, live], 1) if len(live) else np.zeros(D.shape[0]); mean_block = block_of(rm[np.isfinite(rm)], floor)
        idx = sb_indices(D.shape[0], B, mean_block, seed=seed); Mb = _joint_means(D, idx)
        se = np.nanstd(Mb, 0, ddof=1)
        boot = ~out & ~(se * se * np.maximum(n_k, 1) > VAR_MIN); out = out | boot     # zero variance found by the bootstrap
        if not (auto and boot.any()): break             # L2 fix round of R2 (L2-4; D-B6-16): choose the block again without them
    vf = ~const & ~few & out
    ok = ~const & ~vf & ~few; sse = np.where(ok, se, 1.); se = np.where(few, np.nan, se)
    t = np.where(const | few, np.nan, np.where(vf, 0., m / sse)); Z = np.where(ok[None, :], (Mb - m) / sse, 0.)
    step = np.flatnonzero(ok); order = step[np.argsort(-t[step])]; padj = np.ones(k_); run = 0.   # V0.11's ordering when every member is ok
    for r, k in enumerate(order):
        act = order[r:]; mx = np.nanmax(Z[:, act], 1); pk = float(np.mean(mx >= t[k])); run = max(run, pk); padj[k] = run
    return dict(names=names, mean=m, se=se, t=t, p_adj=padj, reject=padj < alpha, block=mean_block, constant=const, var_floor=vf)

def spa(D, B=5000, seed=0, mean_block=None, floor=10):
    """Hansen (2005) SPA test (consistent, studentized) of H0: no member beats the benchmark; D (T, k): benchmark loss - member loss
    (d > 0 favours the member), NaN off a member's span. Returns the consistent p (and the lower and upper p)."""
    D = dust(np.asarray(D, float))                                                         # V0.12 (L2-11; D-D5-3): dust
    if np.isinf(D).any(): raise ValueError(f'spa needs finite differentials (NaN = no observation): {int(np.isinf(D).sum())} infinite value(s) found (finding A-6)')
    n = np.sum(np.isfinite(D), 0); m = np.nanmean(D, 0); few = n < 2                       # few: fewer than two observations, no measured variance (finding A-6)
    # V0.12 (L2-11; V0.11 deviations D-D5-3, D-D5-4): constant members (all dust) and members whose variance per observation is <= VAR_MIN have t = 0 (om = inf) and are
    # flagged; a family of constant members only (identical series) has p = 1 (V0.11 gave p = 0 there). The p-value of a family whose
    # statistic is 0 otherwise is L2-5's fix (V0.11 deviations D-B4-8, D-B8-16), not this one.
    const = ~few & np.array([all_dust(D[:, j], nan_ok=True) for j in range(D.shape[1])], bool)     # NaN = off the member's span (L2-11 fix round; D-D5-3)
    if mean_block is None: mean_block = block_of(np.nanmean(D, 1)[np.isfinite(np.nanmean(D, 1))], floor)
    if const.all(): return dict(T=0., p=1., p_lower=1., p_upper=1., block=mean_block, constant=const, var_floor=np.zeros(len(const), bool))
    idx = sb_indices(D.shape[0], B, mean_block, seed=seed); Mb = _joint_means(D, idx)
    om = np.sqrt(n) * np.nanstd(Mb, 0, ddof=1); vf = ~const & ~few & ~(om * om > VAR_MIN); om = np.where(~const & ~vf & ~few & (om > 0), om, np.inf)
    # V0.12 fix (L2-5; V0.11 deviations D-B4-8 and D-B8-16, corrected locally there by b4_core.spa_p and b8_addons.spa_fixed): Hansen's
    # p-value is P*(T* >= T). V0.11 floored T at 0 and counted T* > T, so when no member beats its benchmark (T = 0) every bootstrap
    # draw with T* = 0 was missed and p could be 0, which reads as a passed gate. Now T <= 0 gives p = p_lower = p_upper = 1, and for
    # T > 0 the weak inequality (equal to V0.11's strict one except on exact ties). A member with zero variance (constant or var_floor:
    # om = inf) contributes exactly 0 to T and to every T*, also when it has no finite day (its mean is set to 0, so no NaN can reach T).
    # L2 fix round of R2 (verifier finding on L2-5; in the code since V0.11, whose deviations D-B4-8 and D-B8-16 named the T <= 0 branch
    # only): a live member with few finite days can have no drawn day in a bootstrap draw; its bootstrap mean is then NaN, np.max made
    # that draw's T* NaN, and NaN >= T counted the draw as T* < T, so p was understated. Such a member is now left out of that draw's
    # maximum (as stepm's nanmax does; with the floor at 0 this equals a contribution of 0), so p is P*(T* >= T) over every draw and adding
    # a member whose t is below T can no longer lower p.
    live_om = np.isfinite(om); m = np.where(const | few, 0., m)
    tk = np.where(live_om, np.sqrt(n) * m / np.where(live_om, om, 1.), 0.)
    Tspa = float(np.max(tk))
    if not Tspa > 0.:
        return dict(T=0., p=1., p_lower=1., p_upper=1., block=mean_block, constant=const, var_floor=vf)
    thr = -np.sqrt(2 * np.log(np.log(np.maximum(n, 3))))
    # recentering (Hansen 2005, with d > 0 favouring the member): consistent = keep the mean only of clearly worse members,
    # conservative (upper p) = 0 for all, liberal (lower p) = min(mean, 0)
    gc = np.where(tk <= thr, m, 0.); gl = np.minimum(m, 0.); gu = np.zeros_like(m)
    def p_of(g):
        Z = np.where(live_om[None, :], np.sqrt(n) * (Mb - m + g) / np.where(live_om, om, 1.)[None, :], 0.)
        Z = np.where(np.isnan(Z), -np.inf, Z)          # no drawn day of a member: out of the draw's maximum (L2 fix round of R2, see above)
        Tb = np.maximum(np.max(Z, 1), 0.); return float(np.mean(Tb >= Tspa))
    return dict(T=Tspa, p=p_of(gc), p_lower=p_of(gl), p_upper=p_of(gu), block=mean_block, constant=const, var_floor=vf)

def mcs(L, alpha=.10, B=5000, seed=0, mean_block=None, floor=10):
    """Hansen-Lunde-Nason (2011) Model Confidence Set with the T_max statistic; L (T, k) losses (no NaN). Returns the included members at
    1 - alpha, the MCS p-values and the elimination order."""
    names = list(L.columns) if isinstance(L, pd.DataFrame) else list(range(np.shape(L)[1])); L = np.asarray(L, float); T_, k = L.shape
    # V0.12 fix round (L2-11; V0.11 deviations D-D5-3, D-D5-4): the losses must be finite (V0.11's documented input); a NaN made every
    # variance degenerate, so the first V0.12 version returned p = 1 for every member and `constant` from a missing day
    if not np.all(np.isfinite(L)): raise ValueError(f'mcs needs finite losses (no NaN or infinite value): {int(np.sum(~np.isfinite(L)))} found')
    if T_ < 2: raise ValueError(f'mcs needs at least two days: {T_} given (finding A-6)')
    if mean_block is None: mean_block = block_of(L.mean(1), floor)
    idx = sb_indices(T_, B, mean_block, seed=seed)
    Lb = np.stack([L[idx, j].mean(1) for j in range(k)], 1); Lm = L.mean(0)
    alive = list(range(k)); pv = np.ones(k); run = 0.; elim = []; flo = False; ident = False
    while len(alive) > 1:
        a = np.array(alive); dbar = dust(Lm[a] - Lm[a].mean()); db = (Lb[:, a] - Lb[:, a].mean(1, keepdims=True)) - dbar
        # V0.12 (L2-11; V0.11 deviations D-D5-3, D-D5-4): a variance per observation <= VAR_MIN gives t = 0 (flagged); when every alive
        # member is so, the elimination stops and they keep p = 1 (V0.11 eliminated one of two identical members with p = 0). V0.12 fix
        # round (verifier finding on mcs): they are `constant` only if their losses are identical (every difference to the first alive
        # member dust); members that differ by a fixed amount every day also have a degenerate variance but are not identical, so they
        # carry only `var_floor` (the first V0.12 version called them `constant`)
        var = np.mean(db ** 2, 0); deg = ~(var * T_ > VAR_MIN)
        if deg.all():
            ident = all(all_dust(L[:, i] - L[:, a[0]]) for i in a[1:]); flo = flo or not ident
            break
        flo = flo or bool(deg.any())
        var = np.where(deg, np.inf, var); tt = dbar / np.sqrt(var)
        Tmax = float(np.max(tt)); Tb = np.max(db / np.sqrt(var), 1); p = float(np.mean(Tb > Tmax))
        run = max(run, p); j = int(a[np.argmax(tt)]); pv[j] = run; elim.append(names[j]); alive.remove(j)
    for i in alive: pv[i] = 1.
    return dict(names=names, p=pv, included=[names[i] for i in range(k) if pv[i] >= alpha], elimination=elim, block=mean_block,
                constant=bool(ident), var_floor=flo)

def holm(p):
    p = np.asarray(p, float); n = len(p); o = np.argsort(p); adj = np.empty(n); run = 0.
    for r, i in enumerate(o): run = max(run, min(1., (n - r) * p[i])); adj[i] = run
    return adj

def bh(p):
    p = np.asarray(p, float); n = len(p); o = np.argsort(p)[::-1]; adj = np.empty(n); run = 1.
    for r, i in enumerate(o): run = min(run, p[i] * n / (n - r)); adj[i] = run
    return adj

# ------------------------------------------------------------------ Sharpe differences (Ledoit-Wolf 2008)
def _sr_diff_se(x, y, M):
    mu1, mu2 = x.mean(), y.mean(); g1, g2 = (x * x).mean(), (y * y).mean()
    s1, s2 = np.sqrt(g1 - mu1 ** 2), np.sqrt(g2 - mu2 ** 2)
    grad = np.array([g1 / s1 ** 3, -g2 / s2 ** 3, -mu1 / (2 * s1 ** 3), mu2 / (2 * s2 ** 3)])
    V = np.c_[x - mu1, y - mu2, x * x - g1, y * y - g2]; n = len(x)
    Psi = V.T @ V / n
    for k in range(1, int(M) + 1):
        w = 1 - k / (M + 1); G = V[k:].T @ V[:-k] / n; Psi += w * (G + G.T)
    return float(np.sqrt(max(grad @ Psi @ grad / n, 1e-300))), mu1 / s1 - mu2 / s2

def ledoit_wolf_sharpe(ra, rb, B=5000, block=None, seed=0):
    """Ledoit-Wolf (2008) studentized circular-block bootstrap test of Sharpe(a) - Sharpe(b) (per-day ratios; HAC Bartlett, lag = block).
    Returns the difference (annualized), its HAC SE, two- and one-sided bootstrap p. The automatic block is max(10, Politis-White of
    a - b) (V0.12, L2-10); an explicit `block` is used as given."""
    x = np.asarray(ra, float); y = np.asarray(rb, float); n = len(x)
    # V0.12 fix (L2-10; V0.11 deviation D-B4-15): V0.11 floored the automatic block at 5 days; PREREG 2.8 (and PREREG-2 2.8) floor the
    # bootstrap's mean block at 10 days, so the automatic block is now max(10, Politis-White)
    b = int(round(block if block is not None else max(10, politis_white(x - y))))
    # V0.12 fix round (L2-11; V0.11 deviations D-D5-3, D-D5-4, D-D12-7): a missing day (NaN) gives a NaN result (V0.11 gave stat NaN with
    # bootstrap p = 1 / (B + 1); the first V0.12 version read the NaN variance as the floor: stat 0, flagged)
    # and one day too (finding A-6: a Sharpe ratio needs two values)
    if _nan_input(x, y) or n < 2: return dict(diff_ann=np.nan, se_ann=np.nan, stat=np.nan, p_two=np.nan, p_one=np.nan, block=b, constant=False, var_floor=False)
    # V0.12 (L2-11; D-D5-3, D-D5-4, D-D12-7): identical series are `constant` (p = 1); a series with variance <= VAR_MIN has Sharpe 0, and
    # the difference then gets t = 0, flagged (the delta-method SE divides by the SD cubed, so V0.11 gave inf or rounding t-values there)
    if all_dust(x - y): return dict(diff_ann=0., se_ann=0., stat=np.nan, p_two=1., p_one=1., block=b, constant=True, var_floor=False)
    if not (x.var() > VAR_MIN and y.var() > VAR_MIN):
        return dict(diff_ann=(sharpe(x) - sharpe(y)), se_ann=np.nan, stat=0., p_two=1., p_one=.5, block=b, constant=False, var_floor=True)
    se, d = _sr_diff_se(x, y, b)
    if abs(d) < DUST: d = 0.
    stat, vf = conv_t(d, se * se * n, n, se=se)    # = d / se (V0.11's formula, bit for bit), unless the variance per observation is <= VAR_MIN
    if vf: return dict(diff_ann=d * np.sqrt(A), se_ann=se * np.sqrt(A), stat=0., p_two=1., p_one=.5, block=b, constant=False, var_floor=True)
    rng = np.random.default_rng(seed); l = int(np.ceil(n / b)); ds = []
    for _ in range(B):
        st = rng.integers(0, n, l); idx = ((st[:, None] + np.arange(b)[None]) % n).ravel()[:n]; xb, yb = x[idx], y[idx]
        # natural block-bootstrap SE: block sums of the influence terms
        mu1, mu2 = xb.mean(), yb.mean(); g1, g2 = (xb * xb).mean(), (yb * yb).mean(); s1, s2 = np.sqrt(g1 - mu1 ** 2), np.sqrt(g2 - mu2 ** 2)
        grad = np.array([g1 / s1 ** 3, -g2 / s2 ** 3, -mu1 / (2 * s1 ** 3), mu2 / (2 * s2 ** 3)])
        V = np.c_[xb - mu1, yb - mu2, xb * xb - g1, yb * yb - g2][:l * b] if l * b <= n else np.c_[xb - mu1, yb - mu2, xb * xb - g1, yb * yb - g2]
        nb = len(V) // b; Z = V[:nb * b].reshape(nb, b, 4).sum(1) / np.sqrt(b); Psi = Z.T @ Z / nb
        seb = np.sqrt(max(grad @ Psi @ grad / n, 1e-300)); ds.append(((mu1 / s1 - mu2 / s2) - d) / seb)
    ds = np.array(ds)
    return dict(diff_ann=d * np.sqrt(A), se_ann=se * np.sqrt(A), stat=stat, p_two=float((np.sum(np.abs(ds) >= abs(stat)) + 1) / (B + 1)),
                p_one=float((np.sum(ds >= stat) + 1) / (B + 1)), block=b, constant=False, var_floor=False)

# ------------------------------------------------------------------ deflated Sharpe, PBO
def var_sr_floor(srs, n):
    """var_sr = the measured variance across the family's arms of their per-day Sharpe ratios, floored at 1/n (methodology-R14a)"""
    v = float(np.var(np.asarray(srs, float), ddof=1)) if len(srs) > 1 else 0.; return max(v, 1. / n)

def dsr(sr, n, N, skew, kurt, var_sr):
    """deflated Sharpe ratio through trials.Trials.dsr with all six arguments (2.8); var_sr is required (never the default)"""
    if var_sr is None: raise ValueError('dsr needs var_sr (PREREG 2.8: never the default)')
    import lib
    return lib.snap('trials').Trials.dsr(sr, n, N, skew=skew, kurt=kurt, var_sr=var_sr)

def sr_moments(x):
    x = np.asarray(x, float); s = x.std(ddof=1) if len(x) > 1 else np.nan; m = x.mean() if len(x) else np.nan
    # V0.12 (L2-11; V0.11 deviation D-D12-7): a near-constant series (variance <= VAR_MIN) has Sharpe 0, as a constant one (V0.11 divided
    # by a rounding-noise SD). V0.12 fix round: a series with a NaN or fewer than two values (SD not finite) has sr NaN (V0.11 gave 0
    # through `s > 0`, which reads a missing day as a zero Sharpe ratio)
    sr = (float(m / s) if s * s > VAR_MIN else 0.) if np.isfinite(s) else np.nan
    return dict(sr=sr, skew=float(sst.skew(x)), kurt=float(sst.kurtosis(x, fisher=False)), n=len(x))

def pbo_cscv(M, S=16, metric=None):
    """probability of backtest overfitting by CSCV (Bailey-Borwein-Lopez de Prado-Zhu): M (T, N) per-period performance of N arms on
    one common span, S contiguous blocks; metric(block rows) -> (N,) (default: mean). Returns PBO and the logits."""
    M = np.asarray(M, float); T_, N = M.shape; edges = np.linspace(0, T_, S + 1).astype(int); blocks = [np.arange(edges[i], edges[i + 1]) for i in range(S)]
    f = metric or (lambda X: X.mean(0)); lam = []
    for C in itertools.combinations(range(S), S // 2):
        ins = np.concatenate([blocks[i] for i in C]); oos = np.concatenate([blocks[i] for i in range(S) if i not in C])
        a = f(M[ins]); b = f(M[oos]); n_star = int(np.argmax(a)); rank = sst.rankdata(b)[n_star]; w = rank / (N + 1.)
        lam.append(np.log(w / (1 - w)))
    lam = np.array(lam); return dict(pbo=float(np.mean(lam <= 0)), logits=lam, n_comb=len(lam))

# ------------------------------------------------------------------ probability scores, calibration, AUC
def log_score(p, y, eps=1e-12):
    p = np.clip(np.asarray(p, float), eps, 1 - eps); y = np.asarray(y, float); return y * np.log(p) + (1 - y) * np.log(1 - p)

def brier(p, y): return (np.asarray(p, float) - np.asarray(y, float)) ** 2

def brier_decomp(p, y, bins=10):
    """Murphy decomposition with equal-width bins: BS ~ reliability - resolution + uncertainty"""
    p = np.asarray(p, float); y = np.asarray(y, float); b = np.minimum((p * bins).astype(int), bins - 1); yb = y.mean()
    rel = res = 0.
    for k in range(bins):
        m = b == k
        if m.any(): nk = m.mean(); rel += nk * (p[m].mean() - y[m].mean()) ** 2; res += nk * (y[m].mean() - yb) ** 2
    return dict(bs=float(brier(p, y).mean()), reliability=rel, resolution=res, uncertainty=float(yb * (1 - yb)))

def pav(y, w=None):
    """pool-adjacent-violators: the isotonic (non-decreasing) fit of y in the given order"""
    y = np.asarray(y, float); w = np.ones(len(y)) if w is None else np.asarray(w, float); vals = []; wts = []; cnt = []
    for yi, wi in zip(y, w):
        vals.append(yi); wts.append(wi); cnt.append(1)
        while len(vals) > 1 and vals[-2] > vals[-1]:
            v = (vals[-2] * wts[-2] + vals[-1] * wts[-1]) / (wts[-2] + wts[-1]); ww = wts[-2] + wts[-1]; c = cnt[-2] + cnt[-1]
            vals[-2:] = [v]; wts[-2:] = [ww]; cnt[-2:] = [c]
    return np.repeat(vals, cnt)

def _pav_groups(inv, cnt, y):
    """PAV on the mean outcome of each distinct forecast value (groups in increasing forecast order; inv maps each case to its group,
    cnt the group sizes as weights), returned per case: tied forecasts pooled (V0.12, L2-8; V0.11 deviation D-B7-3)"""
    return pav(np.bincount(inv, weights=np.asarray(y, float), minlength=len(cnt)) / cnt, cnt)[inv]

def pav_pooled(p, y):
    """the PAV-recalibrated forecast of corp with tied forecasts pooled first, so equal forecasts get equal values (V0.12, L2-8; V0.11
    deviation D-B7-3): a non-decreasing function of p"""
    p = np.asarray(p, float); u, inv = np.unique(p, return_inverse=True)
    return _pav_groups(inv, np.bincount(inv, minlength=len(u)).astype(float), y)

def corp(p, y, score='brier', B=500, seed=0, level=.90):
    """CORP decomposition (Dimitriadis-Gneiting-Jordan 2021): S = MCB - DSC + UNC with the PAV-recalibrated forecast; MCB's consistency
    band from outcomes resampled under calibration (y* ~ Bernoulli(p)); returns MCB, DSC, UNC and the band's upper end at `level`."""
    p = np.asarray(p, float); y = np.asarray(y, float)
    S = (lambda q, yy: brier(q, yy).mean()) if score == 'brier' else (lambda q, yy: -log_score(q, yy).mean())
    # V0.12 fix (L2-8; V0.11 deviation D-B7-3, corrected locally there by b7_forecasts.corp_pooled): V0.11 ran PAV over the outcomes in
    # sorted forecast order without pooling tied forecasts, so equal forecasts could get different recalibrated values (the recalibrated
    # forecast was not a function of p, as the CORP decomposition of Dimitriadis, Gneiting and Jordan 2021 needs). Tied forecasts are now
    # pooled first: PAV runs on each distinct forecast value's mean outcome, weighted by its count, and every member of a tie gets the
    # value of its group (the band resamples outcomes only, so the groups are the same in every draw).
    u, inv = np.unique(p, return_inverse=True); cnt = np.bincount(inv, minlength=len(u)).astype(float)
    def dec(pp, yy):
        r = _pav_groups(inv, cnt, yy); c = np.full(len(pp), yy.mean())
        return S(pp, yy) - S(r, yy), S(c, yy) - S(r, yy), S(c, yy)
    mcb, dsc, unc = dec(p, y); rng = np.random.default_rng(seed)
    band = [dec(p, (rng.random(len(p)) < p).astype(float))[0] for _ in range(B)]
    hi = float(np.quantile(band, level))
    return dict(mcb=float(mcb), dsc=float(dsc), unc=float(unc), mcb_band_hi=hi, mcb_inside=bool(mcb <= hi), n_unique=int(len(u)))

def logit(p, eps=1e-9): p = np.clip(np.asarray(p, float), eps, 1 - eps); return np.log(p / (1 - p))

# V0.12 fix (L2-9; V0.11 deviation D-B7-12, corrected locally there by b7_forecasts.logit_ml): V0.11's logistic_fit was an unguarded
# Newton iteration (b += solve(H, g) until the step is below 1e-10). On a nearly collinear design (B7.6's walk-forward logistic: spread
# against the intercept and the availability flag) it diverged to coefficients of order 1e11 with saturated predictions. The iteration
# is now safeguarded: (1) the step is the minimum-norm solution of H s = g (np.linalg.lstsq, relative rcond LOGIT_RCOND), so it does not
# move along directions the data and the ridge do not identify; (2) a likelihood line search halves the step until the penalized
# log-likelihood does not fall (the change is computed term by term, so a small Newton step near the optimum is judged exactly and not
# by the rounding of two large totals); (3) a cold-start fallback: a warm start b0 that is not finite or is worse than b = 0 is replaced
# by b = 0, and a warm start that does not converge is retried from b = 0 (the better fit is kept). On a well-conditioned design every
# full Newton step is accepted, so the fit equals V0.11's within rounding.
# L2 fix round of R2 (verifier finding on L2-9; V0.11 deviation D-B7-12): the first V0.12 version took the minimum-norm step on the
# unscaled information matrix H and called a step below 1e-10 convergence without looking at the gradient. LOGIT_RCOND is relative to
# H's largest eigenvalue, so on identified designs in large or small units (a raw price level, a second of day, a USD volume, x times 1e6
# or 1e-6) the eigenvalue ratio fell below it because of the units, not collinearity: the intercept or the slope direction was dropped
# from the step, the step became tiny, and a wrong fit was returned with converged=True (V0.11's plain Newton fits these designs
# correctly; the default return carries no flag, so wf_logit used such fits silently). Now: (1') the minimum-norm step is taken in
# reparameterized coordinates (_logit_frame, _logit_step): when the design has a constant column (the intercept), every other column is
# centred on its weighted mean through that column (an invertible reparameterization of the same model, likelihood and ridge; a column
# dominated by its offset, such as epoch seconds over a day or a rate of 1 +- 1e-5, is otherwise numerically collinear with the
# intercept even after scaling), and the information matrix of that design is Jacobi-scaled (D = sqrt(diag)), so the rank decision sees
# correlations, not units or offsets; the step is mapped back to b. A minimum-norm step in these coordinates is still a minimum-norm step
# (L2.1's fix): on an identified design it is the plain Newton step, so the fit equals V0.11's; on an exactly or numerically collinear
# design (scaled eigenvalue ratio below LOGIT_RCOND) it still does not move along the unidentified directions. (4) Convergence is the
# Newton decrement, not the step size: converged when the predicted gain of a full step on the identified subspace (g' H'^+ g' / 2 in
# those coordinates, invariant to units) is at most LOGIT_DTOL per unit of total weight; a small step alone no longer counts; that last
# full step is then taken if it does not lower the likelihood (so the fit is the optimum to rounding, as V0.11's last step). (5) Without
# info=True, an unconverged fit raises a RuntimeWarning (the return value carries no flag); info also reports the decrement, the
# numerical rank of the scaled information and the largest scaled gradient left outside the identified subspace (grad_dropped).
# Last fix round (finding A-2 of the re-check on L2-9; V0.11 deviation D-B7-12): two kinds of identified design still lost a real effect
# with converged=True and no warning, although V0.11 fits them: a full set of dummies without a constant column beside a regressor whose
# offset is large against its spread (the design was centred through an exact constant column only), and two columns that differ by less
# than about 2e-5 of their spread (their difference direction lies below LOGIT_RCOND also when it carries information). grad_dropped does
# not show it: its size says nothing without the direction's information. Now: (6) without a constant column the design is centred
# through a set of columns that adds up to a constant, when there is one (_logit_frame); (7) at the fit, the log-likelihood gain that the
# directions left out would still give is computed (gain_dropped = the sum of c^2 / (2 lambda) over them, c the scaled gradient along an
# eigenvector, lambda its eigenvalue). At most LOGIT_DROP_GAIN (0.05 log-likelihood units, a likelihood-ratio statistic of 0.1) it is
# noise, and the minimum-norm fit stands (L2-9's collinear designs leave 0.006 or less). Above it the directions are identified: the
# iteration goes on from the fit with every direction above rounding (LOGIT_RCOND_FINE), and a fit that still leaves more than
# LOGIT_DROP_GAIN out is not `converged` (a RuntimeWarning without info). Designs of full numerical rank are fitted as before, bit for bit.
LOGIT_RCOND = 1e-10
LOGIT_DTOL = 1e-20
LOGIT_DROP_GAIN = .05
LOGIT_RCOND_FINE = 1e-15
LOGIT_DTOL_FINE = 1e-14                # per unit of total weight: along a direction of eigenvalue 1e-15 the rounding of the gradient alone leaves about this much

def _softplus_change(z, dz):
    """log(1 + e^(z + dz)) - log(1 + e^z), accurate for small dz (log1p(sigmoid(z) expm1(dz))) and for large dz (the direct difference)"""
    from scipy.special import expit
    small = np.abs(dz) < 1.
    with np.errstate(over='ignore', invalid='ignore'):
        a = np.log1p(expit(z) * np.expm1(np.where(small, dz, 0.)))
        b_ = np.logaddexp(0., z + dz) - np.logaddexp(0., z)
    return np.where(small, a, b_)

def _logit_obj(X, y, w, b, l2):
    """the penalized log-likelihood sum w (y z - log(1 + e^z)) - l2 |b|^2 / 2 that the Newton iteration maximizes (z = X b)"""
    z = X @ b; return float(np.sum(w * (y * z - np.logaddexp(0., z))) - .5 * l2 * float(b @ b))

def _logit_gain(X, y, w, b, bn, l2):
    """the change of the penalized log-likelihood from b to bn, summed term by term (accurate for steps far below the totals' rounding)"""
    d = bn - b; dz = X @ d
    return float(np.sum(w * (y * dz - _softplus_change(X @ b, dz))) - .5 * l2 * float(2. * (b @ d) + d @ d))

def _logit_frame(X, w):
    """the reparameterization of the Newton step (L2 fix round of R2 on L2-9; V0.11 deviation D-B7-12): T such that X T is the design with
    every column but the first nonzero constant column (the intercept) centred on its w-weighted mean through that column; b = T b' maps
    the coefficients b' of the centred design back (model, likelihood and ridge on b unchanged). Without a constant column the other
    columns are centred through a set of columns that adds up to a constant (a dummy for every class; _constant_combination; last fix
    round, finding A-2); T = I when there is none."""
    n, k = X.shape; T = np.eye(k)
    if n == 0: return T
    cst = [j for j in range(k) if X[0, j] != 0. and np.ptp(X[:, j]) == 0.]; sw = float(np.sum(w)); m = (w @ X) / sw if sw > 0. else X.mean(0)
    if cst:
        c = cst[0]; T[c, :] = -m / X[0, c]; T[c, c] = 1.
        return T
    a = _constant_combination(X)
    if a is not None:
        for j in np.flatnonzero(a == 0.): T[:, j] -= m[j] * a
    return T

def _constant_combination(X):
    """coefficients a with X a = 1 on every row (to 1e-9) over as few columns as take part, exact zeros elsewhere, or None: the constant
    that a design without an intercept column can still hold (a dummy for every weekday or session). Last fix round, finding A-2 on L2-9
    (V0.11 deviation D-B7-12)."""
    s = np.max(np.abs(X), 0); a = np.zeros(X.shape[1]); use = s > 0.
    if not np.all(np.isfinite(s)): return None
    for _ in range(2):                                  # once over every column, once more over the columns that take part
        if not use.any(): return None
        c = np.linalg.lstsq(X[:, use] / s[use], np.ones(len(X)), rcond=None)[0]; a[:] = 0.; a[use] = c; use = np.abs(a) > 1e-6
    a = np.where(use, a, 0.) / np.where(s > 0., s, 1.)
    return a if float(np.max(np.abs(X @ a - 1.))) <= 1e-9 else None

def _logit_step(X, Xc, T, y, w, b, l2, rcond=LOGIT_RCOND):
    """the Newton step at b (L2 fix round of R2 on L2-9; V0.11 deviation D-B7-12): the minimum-norm solution (relative rcond LOGIT_RCOND)
    of the Newton system of the centred design Xc = X T, Jacobi-scaled (H' / (D D'), D = sqrt(diag H')), mapped back to b. Returns the
    step in b, its size in scaled units, and dict(decrement = g' s' / 2 (the predicted gain of the full step), grad = the largest scaled
    gradient on the identified subspace, grad_dropped = the largest scaled gradient outside it, gain_dropped = the predicted
    log-likelihood gain along the directions left out, 0 at full rank (last fix round, finding A-2), rank = the numerical rank used)"""
    from scipy.special import expit
    pz = expit(X @ b); g = Xc.T @ (w * (y - pz)) - l2 * (T.T @ b)
    H = (Xc * (w * pz * (1 - pz))[:, None]).T @ Xc + l2 * (T.T @ T)
    dH = np.diag(H); d = np.sqrt(np.where(dH > 0., dH, 1.)); Hs = H / np.outer(d, d); gs = g / d
    ss, _, rank, _ = np.linalg.lstsq(Hs, gs, rcond=rcond); pg = Hs @ ss
    mx = lambda v: float(np.max(np.abs(v))) if len(v) else 0.
    gain = 0.
    if rank < len(gs) and np.all(np.isfinite(Hs)):      # the directions left out: the smallest eigenvalues, none taken below their own rounding
        lam, U = np.linalg.eigh(Hs); q = len(gs) - int(rank); c = U[:, :q].T @ gs
        gain = float(np.sum(c * c / (2. * np.maximum(lam[:q], len(gs) * np.finfo(float).eps * lam[-1]))))
    return T @ (ss / d), mx(ss), dict(decrement=.5 * float(gs @ ss), grad=mx(pg), grad_dropped=mx(gs - pg), gain_dropped=gain, rank=int(rank))

def _logit_newton(X, y, w, b, l2, iters, rcond=LOGIT_RCOND, dtol=LOGIT_DTOL):
    """safeguarded Newton from b; returns (b, converged, iterations, the penalized log-likelihood path, the step sizes taken (scaled
    units), the iterates: the start and the coefficients after each accepted step, the last step's dict of _logit_step at the returned b:
    decrement, grad, grad_dropped, gain_dropped, rank, and tol). Converged: the Newton decrement at b is <= dtol x max(1, sum of weights), after
    which the final full step is taken when it does not lower the likelihood and keeps the decrement within tol (L2 fix round of R2 on
    L2-9; V0.11 deviation D-B7-12: the first V0.12 version stopped on a step below 1e-10 without a gradient check)."""
    T = _logit_frame(X, w); Xc = X @ T; tol = dtol * max(1., float(np.sum(w)))
    f = _logit_obj(X, y, w, b, l2); path = [f]; steps = []; bs = [b.copy()]; conv = False; it = 0; st = None
    for it in range(1, iters + 1):
        s, ssz, st = _logit_step(X, Xc, T, y, w, b, l2, rcond)
        if st['decrement'] <= tol:
            conv = True; bn = b + s; dg = _logit_gain(X, y, w, b, bn, l2)
            if ssz > 0. and np.isfinite(dg) and dg >= 0. and np.all(np.isfinite(bn)):
                stn = _logit_step(X, Xc, T, y, w, bn, l2, rcond)[2]      # the final full step: the fit to rounding (as V0.11's last step), kept only
                if stn['decrement'] <= tol:                       # if it does not lower the likelihood and leaves the decrement within tol
                    b = bn; f = f + dg; path.append(f); steps.append(float(ssz)); bs.append(b.copy()); st = stn
            break
        t = 1.; moved = False
        while t >= 1e-10:
            bn = b + t * s; dg = _logit_gain(X, y, w, b, bn, l2)
            if np.isfinite(dg) and dg >= 0. and np.all(np.isfinite(bn)): moved = True; break
            t /= 2.
        if not moved: break                             # no step raises the likelihood while the decrement is above tol: not converged
        b = bn; f = f + dg; path.append(f); steps.append(float(t * ssz)); bs.append(b.copy())
    else:                                               # iterations used up (or iters = 0): judge the returned b
        st = _logit_step(X, Xc, T, y, w, b, l2, rcond)[2]; conv = bool(st['decrement'] <= tol)
    st = dict(st, tol=tol)
    return b, conv, it, path, steps, bs, st

def logistic_fit(X, y, w=None, iters=100, l2=1e-8, b0=None, info=False):
    """logistic regression by safeguarded Newton (V0.12 fix, L2-9; V0.11 deviation D-B7-12, and its L2 fix round of R2: see the comment
    above LOGIT_RCOND; intercept included in X by the caller; ridge l2 as V0.11): returns coefficients and the
    Wald covariance (the inverse of the penalized information at the fit); b0 is an optional warm start; with info=True also a dict with
    `converged` (the Newton decrement at the fit is at most `tol`, and the directions left out of the step would add at most
    LOGIT_DROP_GAIN to the log-likelihood), `iterations`, `loglik_path` (the penalized log-likelihood after each accepted step,
    non-decreasing by construction), `steps` (scaled units), `cold_start` (True if a warm start was replaced by b = 0), `iterates` (the
    coefficients after each accepted step), `decrement`, `tol`, `rank` (numerical rank of the scaled information; below the number of
    columns on a collinear design), `grad` and `grad_dropped` (the largest scaled gradient on and outside the identified subspace),
    `gain_dropped` (the predicted log-likelihood gain along the directions left out) and `fine` (True if the fit went on with every
    direction above rounding, see above LOGIT_RCOND). Without info, an unconverged fit raises a RuntimeWarning."""
    from scipy.special import expit
    X = np.asarray(X, float); y = np.asarray(y, float); w = np.ones(len(y)) if w is None else np.asarray(w, float); k = X.shape[1]
    zero = np.zeros(k); cold = False
    if b0 is None: start = zero
    else:
        start = np.asarray(b0, float).copy(); f0 = _logit_obj(X, y, w, start, l2) if np.all(np.isfinite(start)) else np.nan
        if not (np.isfinite(f0) and f0 >= _logit_obj(X, y, w, zero, l2)): start = zero; cold = True
    b, conv, it, path, steps, bs, st = _logit_newton(X, y, w, start.copy(), l2, iters)
    if not conv and b0 is not None and not cold:        # a warm start that does not converge: retry from b = 0, keep the better fit
        b2, conv2, it2, path2, steps2, bs2, st2 = _logit_newton(X, y, w, zero.copy(), l2, iters)
        if conv2 or path2[-1] > path[-1]: b, conv, it, path, steps, bs, st, cold = b2, conv2, it2, path2, steps2, bs2, st2, True
    fine = bool(conv and st['gain_dropped'] > LOGIT_DROP_GAIN)
    if fine:                                            # last fix round (finding A-2): the directions left out carry information, so the design is identified
        b, conv, it2, path2, steps2, bs2, st = _logit_newton(X, y, w, b, l2, iters, LOGIT_RCOND_FINE, LOGIT_DTOL_FINE)
        it += it2; path = path + path2[1:]; steps = steps + steps2; bs = bs + bs2[1:]; conv = bool(conv and st['gain_dropped'] <= LOGIT_DROP_GAIN)
    pz = expit(X @ b); H = (X * (w * pz * (1 - pz))[:, None]).T @ X + l2 * np.eye(k)
    try: C = np.linalg.inv(H)
    except np.linalg.LinAlgError: C = np.linalg.pinv(H)
    if not info:
        if not conv:                                    # L2 fix round of R2 (L2-9; D-B7-12): the plain return carries no flag
            warnings.warn(f"logistic_fit did not converge in {it} iterations (Newton decrement {st['decrement']:.3g}, limit {st['tol']:.3g}; rank {st['rank']} of {k}, "
                          f"predicted gain of the directions left out {st['gain_dropped']:.3g}): the coefficients are not the penalized ML fit", RuntimeWarning, stacklevel=2)
        return b, C
    return b, C, dict(converged=bool(conv), iterations=int(it), loglik_path=[float(v) for v in path], steps=steps, cold_start=cold,
                      iterates=[v.tolist() for v in bs], decrement=float(st['decrement']), tol=float(st['tol']), rank=int(st['rank']),
                      grad=float(st['grad']), grad_dropped=float(st['grad_dropped']), gain_dropped=float(st['gain_dropped']), fine=fine)

def calib_slope(p, y):
    """logistic recalibration y ~ a + b logit(p): slope b, intercept a, Wald SE and 90% CI of b, calibration-in-the-large (obs/pred)"""
    X = np.c_[np.ones(len(p)), logit(p)]; b, C = logistic_fit(X, y); se = np.sqrt(np.diag(C))
    return dict(slope=float(b[1]), intercept=float(b[0]), se_slope=float(se[1]), ci90=(float(b[1] - 1.645 * se[1]), float(b[1] + 1.645 * se[1])),
                obs_pred=float(np.mean(y) / np.mean(p)) if np.mean(p) > 0 else np.nan)

def _midrank(x):
    return sst.rankdata(x)

def delong(y, p1, p2=None):
    """DeLong (1988) AUC and its variance (fast Sun-Xu 2014 form); with p2, the paired test of AUC1 - AUC2; without, AUC vs 0.5"""
    y = np.asarray(y).astype(bool); P = [np.asarray(p1, float)] + ([np.asarray(p2, float)] if p2 is not None else [])
    m, n = y.sum(), (~y).sum(); aucs = []; V10 = []; V01 = []
    for p in P:
        x, z = p[y], p[~y]; tx, tz, tzz = _midrank(x), _midrank(z), _midrank(np.r_[x, z])
        auc = (tzz[:m].sum() - m * (m + 1) / 2) / (m * n); aucs.append(auc)
        V10.append((tzz[:m] - tx) / n); V01.append(1 - (tzz[m:] - tz) / m)
    S10 = np.cov(np.array(V10)) if len(P) > 1 else np.var(V10[0], ddof=1); S01 = np.cov(np.array(V01)) if len(P) > 1 else np.var(V01[0], ddof=1)
    S = np.atleast_2d(S10) / m + np.atleast_2d(S01) / n
    # V0.12 (L2-11; V0.11 deviations D-D5-3, D-D5-4): identical forecasts are `constant` (p = 1); a variance per observation (the AUC
    # variance x min(m, n)) <= VAR_MIN gives z = 0, flagged (V0.11 divided by a zero SE under perfect separation); otherwise z = diff / se,
    # V0.11's formula bit for bit (fix round: conv_t's se=); a forecast with a NaN gives NaN (fix round: all_dust no longer ignores NaN)
    if p2 is None:
        v = float(S[0, 0]); se = float(np.sqrt(max(v, 0.))); z, vf = conv_t(aucs[0] - .5, v * min(m, n), min(m, n), se=se)
        return dict(auc=float(aucs[0]), se=se, z=float(z), p_one=float(1 - sst.norm.cdf(z)), constant=False, var_floor=vf)
    d = aucs[0] - aucs[1]
    if all_dust(P[0] - P[1]): return dict(auc1=float(aucs[0]), auc2=float(aucs[1]), diff=0., se=0., z=np.nan, p_two=1., constant=True, var_floor=False)
    if abs(d) < DUST: d = 0.
    v = float(S[0, 0] + S[1, 1] - 2 * S[0, 1]); se = float(np.sqrt(max(v, 0.))); z, vf = conv_t(d, v * min(m, n), min(m, n), se=se)
    return dict(auc1=float(aucs[0]), auc2=float(aucs[1]), diff=float(d), se=se, z=float(z), p_two=float(2 * (1 - sst.norm.cdf(abs(z)))), constant=False, var_floor=vf)

# ------------------------------------------------------------------ VaR and ES backtests
def kupiec(hits, p):
    """Kupiec POF likelihood-ratio test of an exceedance rate p"""
    h = np.asarray(hits, bool); n = len(h); x = int(h.sum()); ph = x / n
    l0 = (n - x) * np.log(1 - p) + x * np.log(p); l1 = ((n - x) * np.log(1 - ph) if x < n else 0.) + (x * np.log(ph) if x > 0 else 0.)
    lr = -2 * (l0 - l1); return dict(lr=float(lr), p=float(1 - sst.chi2.cdf(lr, 1)), rate=ph, n=n, x=x)

def christoffersen(hits, p):
    """Christoffersen (1998) independence (LR_ind) and conditional coverage (LR_cc) tests, and P(hit after hit)"""
    h = np.asarray(hits, int); a, b = h[:-1], h[1:]
    n00 = int(((a == 0) & (b == 0)).sum()); n01 = int(((a == 0) & (b == 1)).sum()); n10 = int(((a == 1) & (b == 0)).sum()); n11 = int(((a == 1) & (b == 1)).sum())
    p01 = n01 / max(n00 + n01, 1); p11 = n11 / max(n10 + n11, 1); p1 = (n01 + n11) / max(n00 + n01 + n10 + n11, 1)
    def ll(n0, n1, q): return (n0 * np.log(1 - q) if n0 and q < 1 else 0.) + (n1 * np.log(q) if n1 and q > 0 else 0.)
    lr_ind = -2 * (ll(n00 + n10, n01 + n11, p1) - ll(n00, n01, p01) - ll(n10, n11, p11))
    lr_pof = _kupiec(h.astype(bool), p)['lr']; lr_cc = lr_pof + lr_ind
    return dict(lr_ind=float(lr_ind), p_ind=float(1 - sst.chi2.cdf(lr_ind, 1)), lr_cc=float(lr_cc), p_cc=float(1 - sst.chi2.cdf(lr_cc, 2)), p_hit_after_hit=p11, n11=n11, n10=n10)

def acerbi_szekely_z2(x, var, es, alpha, sampler=None, B=2000, seed=0):
    """Acerbi-Szekely (2014) Z2 test of ES: x returns, var and es the predicted alpha-quantile and expected shortfall (negative numbers);
    Z2 = -sum(x_t I_t / (T alpha es_t)) ... written for losses as Z2 = 1 - sum(x I / es) / (T alpha) with es < 0; H0 E[Z2] = 0,
    reject for Z2 < 0 (ES underestimated). p by simulation with sampler(rng, n) -> standardized draws mapped through (var, es) scale,
    or None for a normal-scale approximation."""
    x, var, es = (np.asarray(v, float) for v in (x, var, es)); I = x < var; T_ = len(x)
    z2 = float(1 - np.sum(x * I / es) / (T_ * alpha))
    if sampler is None: return dict(z2=z2, p=None)
    rng = np.random.default_rng(seed); zs = []
    for _ in range(B):
        xs = sampler(rng, T_); Is = xs < var; zs.append(1 - np.sum(xs * Is / es) / (T_ * alpha))
    return dict(z2=z2, p=float(np.mean(np.array(zs) <= z2)))

def exact_poisson_lower(k, level=.95):
    """exact (Garwood) lower confidence bound for a Poisson count k"""
    return 0. if k == 0 else float(sst.chi2.ppf(1 - level, 2 * k) / 2)

# ------------------------------------------------------------------ survival
def kaplan_meier(times, events):
    """Kaplan-Meier with right censoring: returns the distinct event times, at-risk counts, events and the survival S(t)"""
    t = np.asarray(times, float); e = np.asarray(events, bool); ut = np.unique(t[e]); S = 1.; rows = []
    for u in ut:
        n = int((t >= u).sum()); d = int(((t == u) & e).sum()); S *= 1 - d / n; rows.append((u, n, d, S))
    return pd.DataFrame(rows, columns=['t', 'at_risk', 'events', 'S'])

def km_at(km, t):
    k = km[km.t <= t]; return float(k.S.iloc[-1]) if len(k) else 1.

# ------------------------------------------------------------------ date clusters
def date_clusters(dates, gap_days=30):
    """cluster ids: events within gap_days of the previous one (across assets too) count once (2.8 crash tests)"""
    d = pd.DatetimeIndex(dates); o = np.argsort(d.values); ids = np.empty(len(d), np.int64); c = -1; last = None
    for i in o:
        if last is None or (d[i] - last).days > gap_days: c += 1
        ids[i] = c; last = d[i]
    return ids

def cluster_boot(stat, clusters, B=5000, seed=0):
    """date-cluster bootstrap: resample whole clusters with replacement; stat(index array) -> value. Returns est, se, t, CIs, p (<= 0)"""
    cl = np.asarray(clusters); u = np.unique(cl); members = {c: np.flatnonzero(cl == c) for c in u}; rng = np.random.default_rng(seed)
    est = float(stat(np.arange(len(cl)))); vals = []
    # V0.12 fix round (L2-11; V0.11 deviations D-D5-3, D-D5-4): a statistic that is NaN on the sample (missing data) gives a NaN result
    # (V0.11 returned t NaN with p = 0.0, which reads as a pass)
    if not np.isfinite(est) or len(u) < 2:         # one cluster (finding A-6): every resample is the sample itself, so no variance is measured
        return dict(est=est, se=np.nan, t=np.nan, ci90=(np.nan, np.nan), ci95=(np.nan, np.nan), p=np.nan, clusters=len(u), constant=False, var_floor=False)
    if abs(est) < DUST: est = 0.                   # V0.12 (L2-11; D-D5-3): dust
    for _ in range(B):
        pick = rng.choice(u, size=len(u), replace=True); vals.append(stat(np.concatenate([members[c] for c in pick])))
    v = dust(np.array(vals, float)); v = v[np.isfinite(v)]; se = float(v.std(ddof=1))
    # V0.12 (L2-11; D-D5-3, D-D5-4): a statistic that is dust on the sample and on every resample is `constant` (t undefined, p = 1); a
    # bootstrap variance per cluster <= VAR_MIN gives t = 0, flagged (V0.11 gave NaN); otherwise t = est / se, V0.11's formula bit for bit
    const = est == 0. and all_dust(v); t, vf = conv_t(est, se * se * len(u), len(u), const, se=se)
    p = 1. if const else (.5 if vf else float(np.mean((v - est) >= est)))
    return dict(est=est, se=se, t=t, ci90=(float(np.percentile(v, 5)), float(np.percentile(v, 95))),
                ci95=(float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))), p=p, clusters=len(u), constant=const, var_floor=vf)

# ------------------------------------------------------------------ the river default drift detectors (written from river's documented defaults)
class PageHinkley:
    """river.drift.PageHinkley defaults: min_instances 30, delta 0.005, threshold 50, alpha 1 - 0.0001, mode 'both'"""
    def __init__(self, min_instances=30, delta=.005, threshold=50., alpha=1 - .0001, mode='both'):
        self.mi, self.delta, self.thr, self.alpha, self.mode = min_instances, delta, threshold, alpha, mode; self._reset()
    def _reset(self): self.n = 0; self.mean = 0.; self.sum_up = 0.; self.min_up = float('inf'); self.sum_dn = 0.; self.max_dn = float('-inf')
    def update(self, x):
        self.n += 1; self.mean += (x - self.mean) / self.n
        self.sum_up = self.alpha * self.sum_up + (x - self.mean - self.delta); self.min_up = min(self.min_up, self.sum_up)
        self.sum_dn = self.alpha * self.sum_dn + (x - self.mean + self.delta); self.max_dn = max(self.max_dn, self.sum_dn)
        drift = False
        if self.n >= self.mi:
            if self.mode in ('up', 'both') and self.sum_up - self.min_up > self.thr: drift = True
            if self.mode in ('down', 'both') and self.max_dn - self.sum_dn > self.thr: drift = True
        if drift: self._reset()
        return drift

class ADWIN:
    """ADWIN (Bifet-Gavalda 2007) with river's default delta 0.002, checked every `clock` = 32 updates, min sub-window 5, grace 10;
    exact form (every split of the window is checked; the window is kept as a list, which is adequate for research-sized streams)"""
    def __init__(self, delta=.002, clock=32, min_window_length=5, grace_period=10, max_window=5000):
        self.delta, self.clock, self.mwl, self.grace, self.maxw = delta, clock, min_window_length, grace_period, max_window; self.w = []; self.t = 0
    def update(self, x):
        self.w.append(float(x)); self.t += 1
        if len(self.w) > self.maxw: self.w.pop(0)
        if self.t % self.clock or len(self.w) < self.grace: return False
        drift = False
        while True:
            W = np.asarray(self.w); n = len(W); cs = np.cumsum(W); tot = cs[-1]; var = W.var(); cut = False
            for i in range(self.mwl, n - self.mwl + 1):
                n0, n1 = i, n - i; m0 = cs[i - 1] / n0; m1 = (tot - cs[i - 1]) / n1
                mi = 1. / (1. / n0 + 1. / n1); dd = np.log(2 * np.log(n) / self.delta)
                eps = np.sqrt(2. / mi * var * dd) + 2. / (3 * mi) * dd
                if abs(m0 - m1) > eps: self.w = self.w[i:]; cut = drift = True; break
            if not cut or len(self.w) < 2 * self.mwl: break
        return drift

class KSWIN:
    """river.drift.KSWIN defaults: alpha 0.005, window 100, stat_size 30 (the last 30 against a random 30 of the older 70; seeded)"""
    def __init__(self, alpha=.005, window_size=100, stat_size=30, seed=0):
        self.alpha, self.ws, self.ss = alpha, window_size, stat_size; self.w = []; self.rng = np.random.default_rng(seed)
    def update(self, x):
        self.w.append(float(x))
        if len(self.w) > self.ws: self.w.pop(0)
        if len(self.w) < self.ws: return False
        rnd = self.rng.choice(self.w[:-self.ss], self.ss, replace=False); st = sst.ks_2samp(rnd, self.w[-self.ss:])
        if st.pvalue <= self.alpha and st.statistic > .1: self.w = self.w[-self.ss:]; return True
        return False

class DDM:
    """river.drift.binary.DDM defaults: warm_start 30, warning 2, drift 3 (x = 1 for an error); checks only while n > warm_start, as
    river's source (V0.12, L2-6)"""
    def __init__(self, warm_start=30, warning_threshold=2., drift_threshold=3.):
        self.ws, self.wt, self.dt = warm_start, warning_threshold, drift_threshold; self._reset()
    def _reset(self): self.n = 0; self.p = 0.; self.pmin = float('inf'); self.smin = float('inf'); self.psmin = float('inf')
    def update(self, x):
        self.n += 1; self.p += (x - self.p) / self.n; s = np.sqrt(self.p * (1 - self.p) / self.n)
        # V0.12 fix (L2-6; V0.11 deviation D-D6-8): river's DDM checks only while n > warm_start; V0.11 checked from n >= warm_start, so
        # it recorded p_min and s_min at n = warm_start (one observation early) and could alarm where river does not
        if self.n <= self.ws: return False
        if self.p + s <= self.psmin: self.pmin, self.smin, self.psmin = self.p, s, self.p + s
        if self.p + s > self.pmin + self.dt * self.smin: self._reset(); return True
        return False

class EDDM:
    """river.drift.binary.EDDM defaults: warm_start 30, alpha 0.95 (warning), beta 0.9 (drift): distances between errors"""
    def __init__(self, warm_start=30, alpha=.95, beta=.9):
        self.ws, self.a, self.b = warm_start, alpha, beta; self._reset()
    def _reset(self): self.t = 0; self.last = 0; self.ne = 0; self.m = 0.; self.v = 0.; self.best = 0.
    def update(self, x):
        self.t += 1
        if not x: return False
        d = self.t - self.last; self.last = self.t; self.ne += 1; om = self.m; self.m += (d - self.m) / self.ne; self.v += (d - om) * (d - self.m)
        sd = np.sqrt(self.v / self.ne); m2 = self.m + 2 * sd
        if self.ne < self.ws: return False
        if m2 > self.best: self.best = m2; return False
        if self.best > 0 and m2 / self.best < self.b: self._reset(); return True
        return False

DETECTORS = dict(ADWIN=ADWIN, PageHinkley=PageHinkley, KSWIN=KSWIN, DDM=DDM, EDDM=EDDM)

# ------------------------------------------------------------------ GBM settings of 2.8 (no hyperparameter search anywhere)
GBM = dict(max_iter=300, learning_rate=.05, max_leaf_nodes=15, min_samples_leaf=50, l2_regularization=1.0, early_stopping=False, random_state=0)

# ------------------------------------------------------------------ label-closed walk-forward fits (2.3 rule 2; every fit here calls lib.closed_pairs)
def _closed(origins, H, t_refit):
    import lib
    return lib.closed_pairs(t_refit, origins, H)

def wf_ols(origins, X, y, H, refits, smear=False):
    """walk-forward least squares (log-linear with optional Duan smearing): at each refit time r, fit on pairs closed by r, predict the
    origins in [r, next refit). Returns predictions (and the smearing factor)"""
    o = pd.DatetimeIndex(origins); X = np.asarray(X, float); y = np.asarray(y, float); pred = np.full(len(o), np.nan); fac = np.full(len(o), np.nan)
    refits = list(pd.DatetimeIndex(refits)) + [o.max() + pd.Timedelta(days=1)]
    for a, b in zip(refits[:-1], refits[1:]):
        k = _closed(o, H, a) & np.isfinite(y) & np.all(np.isfinite(X), 1)
        if k.sum() < X.shape[1] + 2: continue
        A_ = np.c_[np.ones(k.sum()), X[k]]; w = np.linalg.lstsq(A_, y[k], rcond=None)[0]; e = y[k] - A_ @ w
        te = (o >= a) & (o < b); pred[te] = np.c_[np.ones(te.sum()), X[te]] @ w; fac[te] = float(np.mean(np.exp(2 * e))) if smear else 1.
    return pred, fac

def wf_logit(origins, X, y, H, refits):
    o = pd.DatetimeIndex(origins); X = np.asarray(X, float); y = np.asarray(y, float); pred = np.full(len(o), np.nan)
    refits = list(pd.DatetimeIndex(refits)) + [o.max() + pd.Timedelta(days=1)]
    for a, b in zip(refits[:-1], refits[1:]):
        k = _closed(o, H, a) & np.isfinite(y) & np.all(np.isfinite(X), 1)
        if k.sum() < 10 or len(np.unique(y[k])) < 2: continue
        w, _ = logistic_fit(np.c_[np.ones(k.sum()), X[k]], y[k]); te = (o >= a) & (o < b)
        pred[te] = 1 / (1 + np.exp(-(np.c_[np.ones(te.sum()), X[te]] @ w)))
    return pred

def wf_platt(origins, p, y, H, refits):
    """expanding Platt recalibration on label-closed pairs"""
    return _wf_logit(origins, logit(p)[:, None], y, H, refits)

def wf_isotonic(origins, p, y, H, refits):
    """expanding isotonic (PAV) recalibration on label-closed pairs: at each refit the fitted values of the distinct training forecasts,
    interpolated linearly between them, applied to the origins up to the next refit"""
    # V0.12 fix (L2-8's defect in a second function; last fix round, finding A-8 of the re-check; V0.11 deviation D-B7-3): V0.11 ran PAV
    # over the outcomes in sorted forecast order without pooling tied forecasts, and np.interp then read the last, highest, fitted value
    # of each tie, so tied forecasts were pushed upward (calibrated forecasts of 0.2, 0.5 and 0.8 became 0.37, 0.68 and 1.00). Ties are
    # pooled first, as in corp: PAV on each distinct forecast's mean outcome, weighted by its count. Without ties the fit is V0.11's.
    o = pd.DatetimeIndex(origins); p = np.asarray(p, float); y = np.asarray(y, float); out = np.full(len(o), np.nan)
    refits = list(pd.DatetimeIndex(refits)) + [o.max() + pd.Timedelta(days=1)]
    for a, b in zip(refits[:-1], refits[1:]):
        k = _closed(o, H, a) & np.isfinite(y) & np.isfinite(p)
        if k.sum() < 10: continue
        u, inv = np.unique(p[k], return_inverse=True); cnt = np.bincount(inv, minlength=len(u)).astype(float)
        fit = pav(np.bincount(inv, weights=y[k], minlength=len(u)) / cnt, cnt); te = (o >= a) & (o < b)
        out[te] = np.interp(p[te], u, fit)
    return out

def wf_base_rate(origins, y, H):
    """expanding base rate counting only events whose horizon had closed (2.7 Layer 0, 2.3)"""
    o = pd.DatetimeIndex(origins); y = np.asarray(y, float); out = np.full(len(o), np.nan)
    for i, t in enumerate(o):
        k = _closed(o, H, t) & np.isfinite(y)
        if k.any(): out[i] = y[k].mean()
    return out

def wf_quantile_pool(origins, z, H, q):
    """expanding empirical quantile of label-closed standardized residuals (filtered historical simulation, Layer 0)"""
    o = pd.DatetimeIndex(origins); z = np.asarray(z, float); out = np.full(len(o), np.nan)
    for i, t in enumerate(o):
        k = _closed(o, H, t) & np.isfinite(z)
        if k.sum() >= 30: out[i] = np.quantile(z[k], q)
    return out

# ------------------------------------------------------------------ the trial wrapper on the evaluation entry points (2.9, methodology-R7, A6)
# PREREG 2.9: "lib.py wraps every backtest and forecast-evaluation entry point; a call without a registered key raises". The backtest entry
# points are lib_engine's (run, run_short, sleeve_crashbuy, sleeve_ladder, harvest_sleeve, rangebid_pair); lib.py guards har_benchmark and
# scored(); here every fit, test and comparison that evaluates a forecast or a return/cost series is guarded (batch L fix round: the first
# version guarded only the backtests). Call them with key=<the arm's registered key>. The unguarded implementations are kept as
# _<name> for lib's own composition, lib_power's synthetic worlds and test_lib's validations only; a batch module that reaches for them
# (or for __wrapped__) is refused by lib.audit_raw_calls(), which lib.check_snapshot() runs on every batch script.
GUARDED_NAMES = ('paired_boot', 'ledoit_wolf_sharpe', 'fixedb_t', 'newey_west', 'dm_hln', 'clark_west', 'stepm', 'spa', 'mcs', 'pbo_cscv', 'corp', 'calib_slope',
                 'delong', 'kupiec', 'christoffersen', 'acerbi_szekely_z2', 'kaplan_meier', 'cluster_boot',
                 'wf_ols', 'wf_logit', 'wf_platt', 'wf_isotonic', 'wf_base_rate', 'wf_quantile_pool')

# V0.12 (L2-11; V0.11 deviations D-D5-3, D-D5-4, D-D12-7): where the zero-variance and dust convention applies among the guarded names, and why it does not elsewhere (each
# statistic below that applies it returns `constant` and `var_floor`; tests_l2 checks both lists cover GUARDED_NAMES exactly)
CONVENTION_APPLIES = ('paired_boot', 'ledoit_wolf_sharpe', 'fixedb_t', 'newey_west', 'dm_hln', 'clark_west', 'stepm', 'spa', 'mcs', 'delong', 'cluster_boot')
CONVENTION_NA = dict(
    pbo_cscv='ranks of arms across splits, no variance or t',
    corp='a score decomposition with a resampled consistency band, no variance or t (its tie pooling is L2-8)',
    calib_slope='a logistic fit and its Wald SE; the fit is L2-9',
    kupiec='a likelihood-ratio test of a hit count, no variance estimate',
    christoffersen='likelihood-ratio tests of hit counts, no variance estimate',
    acerbi_szekely_z2='a simulated distribution of a level statistic, no variance estimate',
    kaplan_meier='a survival curve, no test statistic',
    wf_ols='a walk-forward fit (predictions), no test statistic', wf_logit='a walk-forward fit (predictions), no test statistic',
    wf_platt='a walk-forward fit (predictions), no test statistic', wf_isotonic='a walk-forward fit (predictions), no test statistic',
    wf_base_rate='a walk-forward base rate, no test statistic', wf_quantile_pool='a walk-forward quantile, no test statistic')

def _guard_entry_points():
    import lib
    g = globals()
    for n in GUARDED_NAMES:
        if getattr(g[n], 'guarded', False): continue
        g['_' + n] = g[n]; g[n] = lib.guarded(g[n])

_guard_entry_points()
FIT_FUNCTIONS = dict(wf_ols=wf_ols, wf_logit=wf_logit, wf_platt=wf_platt, wf_isotonic=wf_isotonic, wf_base_rate=wf_base_rate, wf_quantile_pool=wf_quantile_pool)
