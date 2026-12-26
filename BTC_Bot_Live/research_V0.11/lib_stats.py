"""research_V0.11 statistics (batch L, L.7; PREREG 2.8). Packages arch/statsmodels/lifelines/river are not installed, so everything is
implemented here and validated in batch L (test_lib.py, acceptance A4). Ported pieces: the stationary bootstrap and the metric helpers of
goal_research/vol_core/stats_lib.py (rewritten, vectorized); everything else is written from the cited papers.

Trial wrapper (2.9, methodology-R7; batch L fix round): every fit, test and comparison named in GUARDED_NAMES (end of file) refuses a call
without a registered key (call it with key=...); the unguarded implementations _<name> are for lib's own composition, lib_power's
synthetic worlds and test_lib only (lib.audit_raw_calls refuses a batch script that uses them).

Conventions: daily simple returns; CVaR 5% = the mean of the worst ceil(5% n) daily returns (a negative number; "better" = higher);
loss differentials d_t = loss(benchmark) - loss(arm), so d > 0 favours the arm; one-sided tests are for the arm being better."""
import math, json, os, itertools
import numpy as np, pandas as pd
from scipy import stats as sst

A = 365.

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

def sharpe(r): r = np.asarray(r, float); s = r.std(ddof=1); return float(r.mean() / s * np.sqrt(A)) if s > 0 else np.nan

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
def _v_sharpe(R): return R.mean(-1) / R.std(-1, ddof=1) * np.sqrt(A)
def _v_mean(R): return R.mean(-1)
VSTAT = dict(cagr=_v_cagr, maxdd=_v_mdd, cvar=_v_cvar, sharpe=_v_sharpe, mean=_v_mean)

def paired_boot(ra, rb, stat='cvar', B=5000, seed=0, mean_block=None, floor=10, chunk=500):
    """paired stationary bootstrap of stat(ra) - stat(rb) on the same resampled days. Returns est, se, t = est/se, the one-sided p of
    H0: delta <= 0 (centred: P*(delta* - est >= est)), 90% and 95% percentile CIs and the block. stat in cagr, maxdd, cvar, sharpe, mean."""
    a = np.asarray(ra, float); b = np.asarray(rb, float); f = VSTAT[stat] if isinstance(stat, str) else stat
    if mean_block is None: mean_block = block_of(a - b, floor)
    est = float(f(a[None])[0] - f(b[None])[0]); rng = np.random.default_rng(seed); D = []
    for s in range(0, B, chunk):
        idx = sb_indices(len(a), min(chunk, B - s), mean_block, rng=rng); D.append(f(a[idx]) - f(b[idx]))
    D = np.concatenate(D); se = float(D.std(ddof=1))
    return dict(est=est, se=se, t=est / se if se > 0 else np.nan, p=float(np.mean((D - est) >= est)), ci90=(float(np.percentile(D, 5)), float(np.percentile(D, 95))),
                ci95=(float(np.percentile(D, 2.5)), float(np.percentile(D, 97.5))), block=float(mean_block), B=int(B))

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
    x = np.asarray(x, float); n = len(x); L = int(lag if lag is not None else np.floor(4 * (n / 100) ** (2 / 9)))
    xc = x - x.mean(); v = float(np.dot(xc, xc) / n)
    for k in range(1, L + 1): v += 2 * (1 - k / (L + 1)) * _acov(xc, k)
    se = np.sqrt(max(v, 1e-300) / n); t = float(x.mean() / se)
    return dict(mean=float(x.mean()), se=float(se), t=t, p_one=float(1 - sst.norm.cdf(t)), p_two=float(2 * (1 - sst.norm.cdf(abs(t)))), lag=L)

# Kiefer-Vogelsang (2005) fixed-b critical values for the Bartlett kernel: cv(b) = a0 + a1 b + a2 b^2 + a3 b^3 (right tail)
KV_BARTLETT = {.90: (1.2816, 1.3040, .5135, -.3386), .95: (1.6449, 2.1859, .3142, -.3427), .975: (1.9600, 2.9694, .4160, -.5324), .99: (2.3263, 4.1618, .5368, -.9077)}
# (batch L fix round, verifier finding: the 99% row was first written from a wrong recollection as (4.0571, .6551, -.6704); corrected to the
#  Kiefer-Vogelsang (2005) Bartlett row as recalled independently by the verifier and by batch L; the simulated fixed-b limit sits
#  0.02 below the polynomial at 95%, 97.5% and, with this row, 99% alike (test_lib.A4). The paper could not be re-read here: D-L4.)

def kv_cv(b, level=.95):
    a = KV_BARTLETT[level]; return a[0] + a[1] * b + a[2] * b ** 2 + a[3] * b ** 3

_FB_CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cache', 'fixedb_cv.json')
FB_LEVELS = tuple(np.round(np.r_[np.arange(.5, .99, .005), np.arange(.99, .9995, .0005)], 4))

def fixedb_cv_sim(kernel='bartlett', b=.1, reps=200000, T=500, seed=7):
    """quantiles (levels FB_LEVELS) of the fixed-b limit of the t statistic of a mean, by simulation (iid normal, T steps), cached in
    cache/fixedb_cv.json; the distribution is symmetric"""
    key = f'{kernel}|{b}|{reps}|{T}|{seed}'
    try: C = json.load(open(_FB_CACHE))
    except Exception: C = {}
    if key in C: return {float(k): v for k, v in C[key].items()}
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
    t = np.abs(np.concatenate(ts)); t = np.r_[t, -t]
    out = {float(lv): float(np.quantile(t, lv)) for lv in FB_LEVELS}
    C[key] = {str(k_): v_ for k_, v_ in out.items()}
    os.makedirs(os.path.dirname(_FB_CACHE), exist_ok=True); json.dump(C, open(_FB_CACHE, 'w'), indent=1)
    return out

def fixedb_t(x, b=.1, kernel='bartlett'):
    """t of the mean with the fixed-b HAC variance (M = b T; Kiefer-Vogelsang 2005); the 95% one-sided critical value from the KV
    polynomial (Bartlett) or the simulated limit (QS); the one-sided p from the simulated limit"""
    x = np.asarray(x, float); n = len(x); M = max(b * n, 1.)
    v = lrv(x, M, kernel); se = np.sqrt(max(v, 1e-300) / n); t = float(x.mean() / se)
    c = fixedb_cv_sim(kernel, b); lv = np.array(sorted(c)); cv = np.array([c[l] for l in lv])
    def upper(tt):
        if tt <= cv[0]: return .5
        if tt >= cv[-1]: return float(1 - lv[-1])
        return float(1 - np.interp(tt, cv, lv))
    p = upper(t) if t >= 0 else 1 - upper(-t)
    c95 = kv_cv(b, .95) if kernel == 'bartlett' else float(np.interp(.95, lv, cv))
    return dict(mean=float(x.mean()), se=float(se), t=t, cv95=float(c95), p_one=float(p), reject5=bool(t > c95), b=b, kernel=kernel)

# ------------------------------------------------------------------ forecast comparisons
def dm_hln(d, h=1, lag=None):
    """Diebold-Mariano with the Harvey-Leybourne-Newbold correction; d = loss(ref) - loss(arm); HAC with lag L = max(h - 1, 5) (or
    `lag`) and the rectangular kernel of the original DM test (Bartlett weights if the rectangular estimate is not positive); t with
    T - 1 df. One-sided p: the arm is better. (Batch L found Bartlett weights at lag 6 oversized at h = 7: 7.1% vs 5.5%; acceptance A4.)"""
    d = np.asarray(d, float); d = d[np.isfinite(d)]; T_ = len(d); L = int(lag if lag is not None else max(h - 1, 5))
    dc = d - d.mean(); g = [float(np.dot(dc, dc) / T_)] + [_acov(dc, k) for k in range(1, L + 1)]
    v = g[0] + 2 * sum(g[1:]); kern = 'rectangular'
    if v <= 0: v = g[0] + 2 * sum((1 - k / (L + 1)) * g[k] for k in range(1, L + 1)); kern = 'bartlett'
    dm = d.mean() / np.sqrt(max(v, 1e-300) / T_)
    corr = np.sqrt(max((T_ + 1 - 2 * h + h * (h - 1) / T_) / T_, 1e-12)); s = float(dm * corr)
    return dict(stat=s, dm=float(dm), mean=float(d.mean()), n=T_, lag=L, kernel=kern, p_one=float(1 - sst.t.cdf(s, T_ - 1)), p_two=float(2 * (1 - sst.t.cdf(abs(s), T_ - 1))))

def clark_west(y, f_small, f_big, h=1, lag=None):
    """Clark-West (2007) MSPE-adjusted test for nested models: f_t = e_s^2 - (e_b^2 - (f_s - f_b)^2); one-sided (big model better)"""
    y, fs, fb = (np.asarray(v, float) for v in (y, f_small, f_big))
    f = (y - fs) ** 2 - ((y - fb) ** 2 - (fs - fb) ** 2); r = _newey_west(f, lag if lag is not None else max(h - 1, 5))
    return dict(stat=r['t'], p_one=r['p_one'], mean=r['mean'], n=len(f))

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
    names = list(D.columns) if isinstance(D, pd.DataFrame) else list(range(np.shape(D)[1])); D = np.asarray(D, float)
    m = np.nanmean(D, 0)
    if mean_block is None: mean_block = block_of(np.nanmean(D, 1)[np.isfinite(np.nanmean(D, 1))], floor)
    idx = sb_indices(D.shape[0], B, mean_block, seed=seed); Mb = _joint_means(D, idx)
    se = np.nanstd(Mb, 0, ddof=1); t = m / se; Z = (Mb - m) / se
    order = np.argsort(-t); padj = np.empty(len(t)); run = 0.
    for r, k in enumerate(order):
        act = order[r:]; mx = np.nanmax(Z[:, act], 1); pk = float(np.mean(mx >= t[k])); run = max(run, pk); padj[k] = run
    return dict(names=names, mean=m, se=se, t=t, p_adj=padj, reject=padj < alpha, block=mean_block)

def spa(D, B=5000, seed=0, mean_block=None, floor=10):
    """Hansen (2005) SPA test (consistent, studentized) of H0: no member beats the benchmark; D (T, k): benchmark loss - member loss
    (d > 0 favours the member), NaN off a member's span. Returns the consistent p (and the lower and upper p)."""
    D = np.asarray(D, float); n = np.sum(np.isfinite(D), 0); m = np.nanmean(D, 0)
    if mean_block is None: mean_block = block_of(np.nanmean(D, 1)[np.isfinite(np.nanmean(D, 1))], floor)
    idx = sb_indices(D.shape[0], B, mean_block, seed=seed); Mb = _joint_means(D, idx)
    om = np.sqrt(n) * np.nanstd(Mb, 0, ddof=1); om = np.where(om > 0, om, np.inf)
    Tspa = max(float(np.max(np.sqrt(n) * m / om)), 0.)
    thr = -np.sqrt(2 * np.log(np.log(np.maximum(n, 3))))
    # recentering (Hansen 2005, with d > 0 favouring the member): consistent = keep the mean only of clearly worse members,
    # conservative (upper p) = 0 for all, liberal (lower p) = min(mean, 0)
    gc = np.where(np.sqrt(n) * m / om <= thr, m, 0.); gl = np.minimum(m, 0.); gu = np.zeros_like(m)
    def p_of(g):
        Z = np.sqrt(n) * (Mb - m + g) / om; Tb = np.maximum(np.max(Z, 1), 0.); return float(np.mean(Tb > Tspa))
    return dict(T=Tspa, p=p_of(gc), p_lower=p_of(gl), p_upper=p_of(gu), block=mean_block)

def mcs(L, alpha=.10, B=5000, seed=0, mean_block=None, floor=10):
    """Hansen-Lunde-Nason (2011) Model Confidence Set with the T_max statistic; L (T, k) losses (no NaN). Returns the included members at
    1 - alpha, the MCS p-values and the elimination order."""
    names = list(L.columns) if isinstance(L, pd.DataFrame) else list(range(np.shape(L)[1])); L = np.asarray(L, float); T_, k = L.shape
    if mean_block is None: mean_block = block_of(L.mean(1), floor)
    idx = sb_indices(T_, B, mean_block, seed=seed)
    Lb = np.stack([L[idx, j].mean(1) for j in range(k)], 1); Lm = L.mean(0)
    alive = list(range(k)); pv = np.ones(k); run = 0.; elim = []
    while len(alive) > 1:
        a = np.array(alive); dbar = Lm[a] - Lm[a].mean(); db = (Lb[:, a] - Lb[:, a].mean(1, keepdims=True)) - dbar
        var = np.mean(db ** 2, 0); var = np.where(var > 0, var, np.inf); tt = dbar / np.sqrt(var)
        Tmax = float(np.max(tt)); Tb = np.max(db / np.sqrt(var), 1); p = float(np.mean(Tb > Tmax))
        run = max(run, p); j = int(a[np.argmax(tt)]); pv[j] = run; elim.append(names[j]); alive.remove(j)
    pv[alive[0]] = 1.
    return dict(names=names, p=pv, included=[names[i] for i in range(k) if pv[i] >= alpha], elimination=elim, block=mean_block)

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
    Returns the difference (annualized), its HAC SE, two- and one-sided bootstrap p."""
    x = np.asarray(ra, float); y = np.asarray(rb, float); n = len(x)
    b = int(round(block if block is not None else max(5, politis_white(x - y))))
    se, d = _sr_diff_se(x, y, b); stat = d / se; rng = np.random.default_rng(seed); l = int(np.ceil(n / b)); ds = []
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
                p_one=float((np.sum(ds >= stat) + 1) / (B + 1)), block=b)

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
    x = np.asarray(x, float); s = x.std(ddof=1); m = x.mean()
    return dict(sr=float(m / s) if s > 0 else 0., skew=float(sst.skew(x)), kurt=float(sst.kurtosis(x, fisher=False)), n=len(x))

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

def corp(p, y, score='brier', B=500, seed=0, level=.90):
    """CORP decomposition (Dimitriadis-Gneiting-Jordan 2021): S = MCB - DSC + UNC with the PAV-recalibrated forecast; MCB's consistency
    band from outcomes resampled under calibration (y* ~ Bernoulli(p)); returns MCB, DSC, UNC and the band's upper end at `level`."""
    p = np.asarray(p, float); y = np.asarray(y, float); o = np.argsort(p, kind='mergesort')
    S = (lambda q, yy: brier(q, yy).mean()) if score == 'brier' else (lambda q, yy: -log_score(q, yy).mean())
    def dec(pp, yy):
        oo = np.argsort(pp, kind='mergesort'); r = np.empty(len(pp)); r[oo] = pav(yy[oo]); c = np.full(len(pp), yy.mean())
        return S(pp, yy) - S(r, yy), S(c, yy) - S(r, yy), S(c, yy)
    mcb, dsc, unc = dec(p, y); rng = np.random.default_rng(seed)
    band = [dec(p, (rng.random(len(p)) < p).astype(float))[0] for _ in range(B)]
    hi = float(np.quantile(band, level))
    return dict(mcb=float(mcb), dsc=float(dsc), unc=float(unc), mcb_band_hi=hi, mcb_inside=bool(mcb <= hi))

def logit(p, eps=1e-9): p = np.clip(np.asarray(p, float), eps, 1 - eps); return np.log(p / (1 - p))

def logistic_fit(X, y, w=None, iters=100, l2=1e-8):
    """Newton-Raphson logistic regression (intercept included in X by the caller); returns coefficients and the Wald covariance"""
    X = np.asarray(X, float); y = np.asarray(y, float); w = np.ones(len(y)) if w is None else np.asarray(w, float); b = np.zeros(X.shape[1])
    for _ in range(iters):
        z = 1 / (1 + np.exp(-X @ b)); g = X.T @ (w * (y - z)) - l2 * b; H = (X * (w * z * (1 - z))[:, None]).T @ X + l2 * np.eye(len(b))
        st = np.linalg.solve(H, g); b += st
        if np.abs(st).max() < 1e-10: break
    return b, np.linalg.inv(H)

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
    if p2 is None:
        se = float(np.sqrt(S[0, 0])); z = (aucs[0] - .5) / se; return dict(auc=float(aucs[0]), se=se, z=float(z), p_one=float(1 - sst.norm.cdf(z)))
    d = aucs[0] - aucs[1]; se = float(np.sqrt(S[0, 0] + S[1, 1] - 2 * S[0, 1])); z = d / se
    return dict(auc1=float(aucs[0]), auc2=float(aucs[1]), diff=float(d), se=se, z=float(z), p_two=float(2 * (1 - sst.norm.cdf(abs(z)))))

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
    for _ in range(B):
        pick = rng.choice(u, size=len(u), replace=True); vals.append(stat(np.concatenate([members[c] for c in pick])))
    v = np.array(vals, float); v = v[np.isfinite(v)]; se = float(v.std(ddof=1))
    return dict(est=est, se=se, t=est / se if se > 0 else np.nan, ci90=(float(np.percentile(v, 5)), float(np.percentile(v, 95))),
                ci95=(float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))), p=float(np.mean((v - est) >= est)), clusters=len(u))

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
    """river.drift.binary.DDM defaults: warm_start 30, warning 2, drift 3 (x = 1 for an error)"""
    def __init__(self, warm_start=30, warning_threshold=2., drift_threshold=3.):
        self.ws, self.wt, self.dt = warm_start, warning_threshold, drift_threshold; self._reset()
    def _reset(self): self.n = 0; self.p = 0.; self.pmin = float('inf'); self.smin = float('inf'); self.psmin = float('inf')
    def update(self, x):
        self.n += 1; self.p += (x - self.p) / self.n; s = np.sqrt(self.p * (1 - self.p) / self.n)
        if self.n < self.ws: return False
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
    o = pd.DatetimeIndex(origins); p = np.asarray(p, float); y = np.asarray(y, float); out = np.full(len(o), np.nan)
    refits = list(pd.DatetimeIndex(refits)) + [o.max() + pd.Timedelta(days=1)]
    for a, b in zip(refits[:-1], refits[1:]):
        k = _closed(o, H, a) & np.isfinite(y) & np.isfinite(p)
        if k.sum() < 10: continue
        oo = np.argsort(p[k], kind='mergesort'); xs = p[k][oo]; fit = pav(y[k][oo]); te = (o >= a) & (o < b)
        out[te] = np.interp(p[te], xs, fit)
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

def _guard_entry_points():
    import lib
    g = globals()
    for n in GUARDED_NAMES:
        if getattr(g[n], 'guarded', False): continue
        g['_' + n] = g[n]; g[n] = lib.guarded(g[n])

_guard_entry_points()
FIT_FUNCTIONS = dict(wf_ols=wf_ols, wf_logit=wf_logit, wf_platt=wf_platt, wf_isotonic=wf_isotonic, wf_base_rate=wf_base_rate, wf_quantile_pool=wf_quantile_pool)
