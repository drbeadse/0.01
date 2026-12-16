"""research_V0.11 batch D5 (PREREG.md section 19): forward-test machinery A (sequential tests, variance, boundaries).

Entries: D5.1 methodology-H1 (promotion test), D5.2 methodology-H2 (+ merged -H16V, variance validity), D5.3 methodology-H3 (betting
e-process for harm and kill), D5.4 methodology-H14V (fixed-b HAC), D5.5 methodology-H15V (group-sequential boundaries with estimated
variance), D5.6 methodology-H17V (mSPRT mixing scale), and the operating characteristics of both promotion rules of 2.10 (risk families:
(i) and (ii) jointly with futility, calendar floor and return harm bound; return families: the mean-difference test). D5b (post-B, per
family) is written here as d5b_plan() but is NOT run by this batch (its inputs, the B batches' in-sample family effects, do not exist yet).

Worlds (section 19 preamble): stationary bootstrap (Politis-White block, floor 10) of the daily candidate-minus-V7ns series published before
this PREREG (v7z, v7q and V7 against V7ns, 85 USD, cex0, as rebuilt by lib in batch L), 2014-01-01..2025-12-08 (S1 + S2; S3 is not read, so
no vault_open), demeaned; lib.synthetic() series at the pre-set cross-series correlations {0.3, 0.6, 0.9} (the joint (d_t, x_t) worlds of
the risk rule and the cross-family alpha split of 2.10); iid normal, t(3), GARCH(0.05, 0.10, 0.85) and AR(1) 0.2 where an entry names them.
Planted worlds add a drift at annual IR 1, 2, 3 (harm: -1, -2, -3). 10,000 runs per world; seeds fixed (SeedSequence([SEED, world, chunk])).

No outcome of any B batch is used. The statistics are re-implemented here in vectorized form for 10,000 x 730-day paths (the object of
study is the test procedure itself); they are checked against lib's guarded fixedb_t / newey_west (called with this batch's registered
key) and the shipped seqtest.judge (snapshotted read-only into cache/D5_snapshot) before the run. Ported pieces: the boundary recursion
from the methodology verification script gsd.py (scratchpad verify/vsm/scripts, Armitage-McPherson-Rowe as in Jennison-Turnbull ch. 19);
the C1/C2/C4 designs from scratchpad methodology/seqdesign.py, msprt_cal.py, betting.py (re-written, vectorized).

Fix round (verification round 2, `python3 b_D5.py fix`): (F2, D-D5-18) the joint published-pair worlds planted the IR on d_t with the SD
of the raw d instead of the SD of the world's own (demeaned) d, about 61x too large for v7z and v7q; fixed in joint_world (sd_d_w) and
every arm rerun as a counted variant (2.14). (F1, D-D5-20) a null-construction sensitivity, registered as counted variants and post hoc
(it selects nothing): the published-series worlds rebuilt with section 19's literal construction (constant demeaning after snapping
dust-level days, constant drift) on the same bootstrap indices, and a tails table (two-sided sizes) for the sign-preserving, run-1
active-shift and constant constructions.
"""
import os, sys
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'): os.environ.setdefault(_v, '1')
sys.dont_write_bytecode = True
import json, time, math, shutil, hashlib, importlib.util, multiprocessing as mp
import numpy as np, pandas as pd
from scipy import stats as sst
from scipy.special import logsumexp
from scipy.optimize import brentq
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib
import lib_stats as LS

OUTD = os.path.join(lib.OUT, 'D5')
SNAPD5 = os.path.join(lib.CACHE, 'D5_snapshot')
SEED = lib.SEED0 + 5                       # batch D5; per-world streams SeedSequence([SEED, world_id, chunk])
R_RUNS = 10_000                             # section 19: 10,000 runs unless stated
CHUNK = 2_500
T_DAYS = 730
ALPHA = 0.05
ALPHAS = (0.05, 0.025, 0.0125)              # alpha / m for m = 1, 2, 4 families (2.10 split), reported for the full rule
S_START, S_END = lib.T('2014-01-01'), lib.T('2025-12-08')
EQ_TOL = 1e-9                               # |r_a - r_b| below this = identical day (engine float noise), x = d = 0
VFLOOR = 1e-18                              # a look whose variance estimate is <= this is uninformative (t = 0)
LOOKS26 = np.arange(28, 729, 28)            # vault grid, 730-day box, family start on a grid date: days 28..728 (26 looks)
LOOKS13 = LOOKS26[:13]                      # 365-day design: days 28..364
LOOKSOFF = 14 + 28 * np.arange(26)          # sensitivity: start 14 days before a grid date: 14..714
FLOOR_LOOK = 7                              # day 196 = look 7 (2.10 calendar floor; 2027-06-27 is implied for any start on/after 2026-12-13)
KV95_B1 = LS.kv_cv(.1, .95)                 # 1.866, the 95% fixed-b value lib uses (2.8)
FIXEDB_KINDS = ('fbB1', 'fbB2', 'fbQ1', 'fbQ2')
FFT_KINDS = ('nw10',) + FIXEDB_KINDS
KIND_B = dict(fbB1=('bartlett', .1), fbB2=('bartlett', .2), fbQ1=('qs', .1), fbQ2=('qs', .2))
CANDS = ('zLD', 'tLD', 'tLD56', 'zCal')    # D5.5 boundary methods on the fixed-b statistic
TAU_PRIOR = 0.1                             # prior effect scale per day, sd units (annual IR ~1.9), the note's choice for r*
ENTRY = {'D5.1': 'methodology-H1', 'D5.2': 'methodology-H2', 'D5.3': 'methodology-H3', 'D5.4': 'methodology-H14V',
         'D5.5': 'methodology-H15V', 'D5.6': 'methodology-H17V', 'D5-OC': 'methodology-H1, -H15V (2.10 power statement)'}

# =====================================================================================================================================
# 1. published series (section 19 preamble) and the inputs derived from them
# =====================================================================================================================================
def published():
    import lib_engine as E
    def ret(nm, ex='cex0'):
        v = E.bench(nm, 85., ex)['days'].value
        return v.pct_change().loc[S_START:S_END]
    r = {nm: ret(nm) for nm in ('V7ns', 'v7z', 'v7q', 'V7')}
    idx = r['V7ns'].index
    out = dict(index=idx, pairs={})
    for nm in ('v7z', 'v7q', 'V7'):
        ra, rb = r[nm].reindex(idx).values, r['V7ns'].values
        x = ra - rb; eq = np.abs(x) < EQ_TOL; x[eq] = 0.
        d = np.minimum(rb, 0) ** 2 - np.minimum(ra, 0) ** 2; d[eq] = 0.
        out['pairs'][nm] = dict(x=x, d=d)
    b = E.bench('V7ns', 85., 'cex0')['days']; h = E.bench('hold', 85., 'none')['days'].value
    df = pd.DataFrame(dict(r=b.value.pct_change(), R=h.pct_change(), e=b.exposure)).loc[S_START:S_END].fillna(0.)
    out['aa'] = dict(r=df.r.values, R=df.R.values, e=df.e.values)
    rv = lib.rv5_daily(); s = np.sqrt(rv.rv5).loc[S_START:S_END]
    out['rv'] = s.reindex(idx).ffill().bfill().values
    out['rv_q90'] = float(np.quantile(s.values, .9))
    return out

def prop_demean(x):
    """sign-preserving zero-mean version of a difference series: x - mean(x) |x| / mean(|x|). Zero days stay 0, dust-level days stay
    dust and no day changes sign, but up-days and down-days are rescaled by different factors (1 -+ mean/mean|x|), so the SHAPE of the
    distribution changes: it does NOT keep every structural feature (the run-2 docstring said it did; corrected in the fix round, F1).
    Skewness raw -> demeaned: x of v7z 1.71 -> 3.30, v7q 1.43 -> 3.05, V7 0.17 -> -1.01 (sign flipped); for a nearly one-signed series
    (d_t of v7z and v7q, |mean|/mean|d| = 0.986) the dominant sign shrinks by 98.6% and the SD falls to 1.6% of the raw SD. The skew
    it adds makes one-sided t tests conservative in one tail and liberal in the other (RESULTS_D5.md, construction sensitivity).
    (Run 1 subtracted the mean from the active days only; that moved dust-level and interest-only days by the same constant and made
    artificial same-sign runs: D-D5-17. This construction was chosen after run 1's results had been read: D-D5-17, D-D5-20.)"""
    x = np.asarray(x, float); m = np.abs(x).mean()
    return x - x.mean() * np.abs(x) / m if m > 0 else x.copy()

DUST = 1e-5                                 # |x| below this on an active day: float residue or V7's interest-only days (D-D5-17)

def const_demean(x, dust):
    """section 19's literal construction (fix-round sensitivity, F1): dust-level days (mask `dust`, from x) set to 0, then the same constant
    subtracted from every day (zero days become -mean; an all-zero window becomes a constant window)"""
    v = np.asarray(x, float).copy(); v[dust] = 0.
    return v - v.mean()

def active_demean(x):
    """run 1's construction (D-D5-17), rebuilt for the fix-round tails table only: the mean subtracted from the active (non-zero) days"""
    v = np.asarray(x, float).copy(); act = v != 0
    if act.any(): v[act] -= v.sum() / act.sum()
    return v

def aa_kappa(aa, draws=200, seed=SEED + 900, q=28):
    """A/A placebo (methodology-H16V, merged in D5.2): V7ns reconstructed as exposure_t x BTC return_t vs V7ns with each exposure change
    delayed by one day with probability 1/2; kappa(q) = Var(q-day sums) / (q Var(daily)) of the demeaned placebo difference, pooled over
    `draws` placebo pairs and the non-overlapping q-day blocks of 2014-01-01..2025-12-08."""
    rng = np.random.default_rng(seed); e, R = aa['e'], aa['R']
    chg = np.r_[False, np.abs(np.diff(e)) > 1e-9]
    out = {}
    num = {k: 0. for k in (7, 28, 91)}; den = {k: 0. for k in (7, 28, 91)}
    r_rec = e * R; corr = float(np.corrcoef(r_rec, aa['r'])[0, 1])
    for _ in range(draws):
        dl = chg & (rng.random(len(e)) < .5)
        e2 = np.where(dl, np.r_[e[0], e[:-1]], e)
        xa = e2 * R - r_rec; xa = xa - xa.mean(); v = xa.var()
        for k in num:
            nb = len(xa) // k; S = xa[:nb * k].reshape(nb, k).sum(1)
            num[k] += (S ** 2).mean(); den[k] += k * v
    for k in num: out[f'VR{k}'] = num[k] / den[k]
    out['kappa'] = out[f'VR{q}']; out['corr_reconstruction'] = corr; out['change_day_share'] = float(chg.mean()); out['draws'] = draws
    return out

# =====================================================================================================================================
# 2. worlds
# =====================================================================================================================================
def sb_idx(n_paths, T, N, mean_block, rng):
    """stationary bootstrap (Politis-Romano) index matrix (n_paths, T) into a source of length N, geometric blocks, circular wrap"""
    p = 1. / max(mean_block, 1.)
    start = rng.integers(0, N, size=(n_paths, T)); new = rng.random((n_paths, T)) < p; new[:, 0] = True
    pos = np.arange(T)[None, :]
    last = np.maximum.accumulate(np.where(new, pos, 0), axis=1)
    return (np.take_along_axis(start, last, 1) + pos - last) % N

def gen_synth(kind, n, T, rng):
    if kind == 'iid': return rng.standard_normal((n, T))
    if kind == 't3': return rng.standard_t(3, (n, T)) / np.sqrt(3.)
    if kind == 'garch':
        burn = 500; u = rng.standard_normal((n, T + burn)); e = np.empty_like(u); h = np.ones(n)
        for t in range(T + burn):
            e[:, t] = np.sqrt(h) * u[:, t]; h = .05 + .10 * e[:, t] ** 2 + .85 * h
        return e[:, burn:]
    if kind == 'ar02':
        u = rng.standard_normal((n, T)); e = np.empty_like(u); e[:, 0] = u[:, 0]
        for t in range(1, T): e[:, t] = .2 * e[:, t - 1] + np.sqrt(.96) * u[:, t]
        return e
    raise ValueError(kind)

def lib_synth_paths(base, n, T, k, rho, mean_block, seeds, snap):
    """k series per path from lib.synthetic(base, n=T, seed, k, rho, mean_block) (the D5/D6 correlated synthetic worlds); values below
    `snap` in absolute value are floating-point dust of the demeaned zeros and are set to 0"""
    out = np.empty((k, n, T))
    for i in range(n):
        y = lib.synthetic(base, n=T, seed=int(seeds[i]), k=k, rho=rho, mean_block=mean_block)
        out[:, i, :] = y if k > 1 else y[None, :]
    out[np.abs(out) < snap] = 0.
    return out

def plant(X, mu, mabs):
    """add a drift whose expected daily value is mu: on every day (mabs None: the synthetic worlds, as section 19 writes) or, where the
    world keeps the structure of a published difference series (zero and dust days), in proportion to each day's magnitude,
    mu |x| / mean|x| (D-D5-2, D-D5-17: a family can only differ from its twin on days its positions differ, and by as much as they differ).
    The proportional form is x (1 + c sign(x)) with c = mu / mean|x|: up-days grow by c, down-days shrink by c; with c >= 1 no day stays
    negative and the planted world is degenerate (saturated). This is an effect that scales with each day's magnitude, not the constant
    drift section 19 names (D-D5-2); c per world and IR is printed beside the power tables."""
    if mu == 0: return X
    if mabs is None: return X + mu
    return X + (mu / mabs) * np.abs(X)

# =====================================================================================================================================
# 3. vectorized statistics (checked against lib's guarded fixedb_t and newey_west before the run)
# =====================================================================================================================================
def kernel_w(kind, n):
    k = np.arange(1, n, dtype=float)
    if kind == 'nw10': return np.where(k <= 10, 1 - k / 11., 0.)
    kern, b = KIND_B[kind]; M = max(b * n, 1.)
    if kern == 'bartlett': return np.clip(1 - k / M, 0, None)
    z = 6 * np.pi * (k / M) / 5
    return 25 / (12 * np.pi ** 2 * (k / M) ** 2) * (np.sin(z) / z - np.cos(z))

_W = {}
def W(kind, n):
    key = (kind, n)
    if key not in _W: _W[key] = kernel_w(kind, n)
    return _W[key]

def acov(xc):
    n = xc.shape[1]; nfft = 1 << int(np.ceil(np.log2(2 * n)))
    F = np.fft.rfft(xc, nfft, axis=1)
    return np.fft.irfft(F * np.conj(F), nfft, axis=1)[:, :n] / n

def stats_at(X, n, kinds, kappa=1.):
    """mean and standard error of the mean of the first n days, per variance kind (iid, nw10, fixed-b, weekly sums, A/A)"""
    xn = X[:, :n]; m = xn.mean(1); xc = xn - m[:, None]; g0 = (xc * xc).sum(1) / n
    se = {}
    if 'iid' in kinds or 'aa' in kinds:
        v = g0 * n / (n - 1)
        if 'iid' in kinds: se['iid'] = np.where(v > VFLOOR, np.sqrt(v / n), np.inf)
        if 'aa' in kinds: se['aa'] = np.where(v > VFLOOR, np.sqrt(kappa * v / n), np.inf)
    fk = [k for k in kinds if k in FFT_KINDS]
    if fk:
        ac = acov(xc)[:, 1:n]
        for k in fk:
            v = g0 + 2 * ac @ W(k, n)
            se[k] = np.where(v > VFLOOR, np.sqrt(np.maximum(v, 1e-300) / n), np.inf)
    if 'weekly' in kinds:
        # t on the complete weeks (n = 365 uses 52 weeks); stored as an effective se so that m / se = the weekly-sums t
        nw = n // 7; S = xn[:, :nw * 7].reshape(len(xn), nw, 7).sum(2); vs = S.var(1, ddof=1)
        with np.errstate(divide='ignore', invalid='ignore'):
            tw = np.where(vs > 49 * VFLOOR, S.mean(1) / np.sqrt(vs / nw), 0.)
            se['weekly'] = np.where(tw != 0, m / tw, np.inf)
    return m, se

def look_stats(X, looks, kinds, kappa=1.):
    K = len(looks); M = np.empty((len(X), K)); SE = {k: np.empty((len(X), K)) for k in kinds}
    for j, n in enumerate(looks):
        m, se = stats_at(X, int(n), kinds, kappa)
        M[:, j] = m
        for k in kinds: SE[k][:, j] = se[k]
    return M, SE

def tstat(M, SE):
    with np.errstate(divide='ignore', invalid='ignore'):
        t = M / SE
    return np.where(np.isfinite(t), t, 0.)

def first_true(B, none):
    a = B.any(1); return np.where(a, B.argmax(1), none)

# ---------------------------------------------------------------- mSPRT (app/seqtest.py, vectorized) and the e-processes
def running(X):
    n = np.arange(1, X.shape[1] + 1, dtype=float); cs = np.cumsum(X, 1); cs2 = np.cumsum(X * X, 1)
    m = cs / n
    with np.errstate(invalid='ignore', divide='ignore'):
        v = np.where(n > 1, (cs2 - n * m * m) / np.maximum(n - 1, 1), np.nan)
    v = np.maximum(np.nan_to_num(v, nan=1e-10), 1e-10)          # seqtest.stats: max(v, 1e-10)
    return n, m, v, cs, cs2

def nw_daily(X, cs, L=10):
    """the Newey-West (lag 10) long-run variance of x_1..x_n around its running mean, for every n (lib.newey_west's formula)"""
    R_, T = X.shape; n = np.arange(1, T + 1, dtype=float); m = cs / n
    lrv = None
    for j in range(L + 1):
        P = np.zeros((R_, T))
        if j < T: P[:, j:] = np.cumsum(X[:, j:] * X[:, :T - j], 1)
        csj = np.zeros((R_, T)); csj[:, j:] = cs[:, j:] - (cs[:, j - 1:j] if j > 0 else 0.)            # sum_{t=j+1..n} x_t
        csl = np.zeros((R_, T))
        if j < T: csl[:, j:] = cs[:, :T - j]                                                          # sum_{t=1..n-j} x_t
        g = (P - m * (csj + csl) + np.maximum(n - j, 0) * m * m) / n
        g = np.where(n > j, g, 0.)
        lrv = g if j == 0 else lrv + 2 * (1 - j / (L + 1)) * g
    return np.maximum(lrv, 1e-10)

def msprt_loge(n, m, v, r):
    a = 1 + n * r * r
    return 0.5 * np.log(1 / a) + n * n * r * r * m * m / (2 * v * a)

def msprt_first(loge, m, n, thr, sign=1, min_n=28, horizon=None):
    """first day (1-based) with n >= min_n, sign*m > 0 and e >= thr (seqtest.judge: passed); T+1 if none"""
    ok = (n >= min_n) & (sign * m > 0) & (loge >= np.log(thr))
    if horizon is not None: ok = ok[:, :horizon]
    f = first_true(ok, ok.shape[1]); return np.where(f < ok.shape[1], f + 1, T_DAYS + 1)

def msprt_maxloge(loge, m, n, h, sign=1, min_n=28):
    z = np.where((n >= min_n) & (sign * m > 0), loge, -np.inf)[:, :h]
    return z.max(1)

def wr_first(Y, c=100., thr=20., min_n=28):
    """Wang-Ramdas / Lai scale-invariant normal-mixture t e-process for H0: E[y] = 0 against y > 0 (kill when M >= thr and S > 0):
    log M_n = 0.5 log(c/(n+c)) - n/2 log(1 - S_n^2 / ((n+c) V_n)), prior delta ~ N(0, 1/c), c = 1/r^2 with r = 0.1"""
    n = np.arange(1, Y.shape[1] + 1, dtype=float); S = np.cumsum(Y, 1); V = np.cumsum(Y * Y, 1)
    with np.errstate(invalid='ignore', divide='ignore'):
        q = np.where(V > 0, S * S / ((n + c) * V), 0.)
    logM = 0.5 * np.log(c / (n + c)) - n / 2 * np.log1p(-q)
    ok = (n >= min_n) & (S > 0) & (logM >= np.log(thr))
    f = first_true(ok, Y.shape[1]); return np.where(f < Y.shape[1], f + 1, T_DAYS + 1)

@njit(cache=False)
def bet_first(Y, thr_log, burn, Bmult, min_n, oracle_sd):
    """betting e-process for H0: E[y_t | past] <= 0 (C4's aGRAPA-style predictable bet, written for the vault): y clipped to [-B_t, B_t]
    with B_t = Bmult x the running SD of the past raw y (or Bmult x oracle_sd), lambda_t = clip(m/(v + m^2), 0, 0.5/B_t) from the past
    clipped y; wealth K_t = prod(1 + lambda_t y_t) >= 0.5^t > 0; kill at log K >= thr_log from day min_n. Returns the first day or T+1."""
    R_, T = Y.shape; out = np.full(R_, T + 1, np.int64)
    for i in range(R_):
        logK = 0.; s1 = 0.; s2 = 0.; r1 = 0.; r2 = 0.
        for t in range(T):
            nn = t
            B = 0.
            if oracle_sd > 0: B = Bmult * oracle_sd
            elif nn >= burn:
                mr = r1 / nn; vr = r2 / nn - mr * mr
                if vr > 1e-300: B = Bmult * math.sqrt(vr)
            yt = Y[i, t]
            if B > 0:
                yc = min(max(yt, -B), B)
                lam = 0.
                if nn >= 5:
                    m = s1 / nn; v = s2 / nn - m * m
                    vfl = 1e-6 * (B / Bmult) ** 2
                    if v < vfl: v = vfl
                    lam = m / (v + m * m)
                    if lam < 0.: lam = 0.
                    cap = 0.5 / B
                    if lam > cap: lam = cap
                logK += math.log(1. + lam * yc)
                s1 += yc; s2 += yc * yc
            r1 += yt; r2 += yt * yt
            if t + 1 >= min_n and logK >= thr_log:
                out[i] = t + 1; break
    return out

# =====================================================================================================================================
# 4. group-sequential boundaries: exact recursion (known variance), the fixed-b and Student mappings, the simulation-calibrated OBF
# =====================================================================================================================================
GRID = np.linspace(-12, 18, 12001); DX = GRID[1] - GRID[0]

def ld_spend(t, alpha):
    return 2 * sst.norm.sf(sst.norm.isf(alpha / 2) / np.sqrt(t))         # = 2 - 2 Phi(z_{1-alpha/2} / sqrt(t)), in tail precision

def ld_bounds(info, alpha):
    """one-sided Lan-DeMets O'Brien-Fleming-type boundaries (z scale) at information fractions `info` (cumulative spending at the k-th
    look = alpha*(info_k)); recursive numerical integration of the score process (port of gsd.py: Armitage-McPherson-Rowe)"""
    x = GRID; dens = None; prevI = 0.; spent = 0.; out = []
    for I in info:
        dI = I - prevI
        if dens is None: dens = sst.norm.pdf(x, 0., np.sqrt(dI))
        else:
            h = int(8 * np.sqrt(dI) / DX) + 1; kx = np.arange(-h, h + 1) * DX
            dens = np.convolve(dens, sst.norm.pdf(kx, 0., np.sqrt(dI)) * DX, mode='same')
        target = ld_spend(I, alpha) - spent
        tail = np.cumsum(dens[::-1])[::-1] * DX - dens * DX / 2    # trapezoid: the mass above each grid point (the rectangle sum
                                                                   # placed every cut half a cell too high: overall 0.0494, D-D5-16)
        if target <= 0 or target < tail[-1]: c = x[-1]; b = np.inf
        else:
            i = np.searchsorted(-tail, -target)                   # first grid index with tail <= target
            i = min(max(i, 1), len(x) - 1)
            t0, t1 = tail[i - 1], tail[i]
            c = x[i - 1] + (t0 - target) / max(t0 - t1, 1e-300) * DX
            b = c / np.sqrt(I)
        out.append(b)
        spent = float(ld_spend(I, alpha))
        dens = np.where(x >= c, 0., dens); prevI = I
    return np.array(out)

def q_draws(looks, kinds, Rq, seed):
    """null draws of the fixed-b variance factor Q_n = LRV(x - xbar) for iid N(0, 1) paths: under normality xbar is independent of the
    deviations, so the fixed-b t at n days is Z / sqrt(Q_n) with Z ~ N(0, 1) independent of Q_n, and P(t > c) = E[1 - Phi(c sqrt(Q_n))]"""
    rng = np.random.default_rng(seed); out = {k: {int(n): [] for n in looks} for k in kinds}
    nmax = int(max(looks))
    for s in range(0, Rq, 2000):
        X = rng.standard_normal((min(2000, Rq - s), nmax))
        for n in looks:
            n = int(n); xn = X[:, :n]; xc = xn - xn.mean(1)[:, None]; g0 = (xc * xc).sum(1) / n; ac = acov(xc)[:, 1:n]
            for k in kinds: out[k][n].append(np.maximum(g0 + 2 * ac @ W(k, n), 1e-300))
    return {k: {n: np.concatenate(v) for n, v in d.items()} for k, d in out.items()}

def fb_sf(c, Q):
    return float(np.exp(logsumexp(sst.norm.logsf(c * np.sqrt(Q))) - np.log(len(Q))))

def fb_map(cz, Q):
    """the t-based boundary: the c at which the fixed-b t at this look has the same marginal tail as the z boundary cz"""
    if not np.isfinite(cz): return np.inf
    target = sst.norm.logsf(cz)
    f = lambda c: np.log(fb_sf(c, Q)) - target
    lo, hi = max(cz * .5, 1e-3), cz * 2 + 5
    while f(hi) > 0: hi *= 2
    return brentq(f, lo, hi, xtol=1e-6)

def fb_quantile(Q, level):
    f = lambda c: fb_sf(c, Q) - (1 - level)
    return brentq(f, 0., 20., xtol=1e-7)

def student_map(cz, df):
    return np.inf if not np.isfinite(cz) else float(sst.t.isf(sst.norm.sf(cz), df))

def calib_obf(T_, alpha, K=None):
    """OBF-shape constant c (boundary c sqrt(K/k)) calibrated by simulation so that P(any look crosses) = alpha on the calibration paths"""
    K = T_.shape[1]; shape = np.sqrt(K / np.arange(1, K + 1))
    mx = (T_ / shape[None, :]).max(1)
    return float(np.quantile(mx, 1 - alpha))

def cp_current(t, info, cK):
    """conditional power under the current trend (Lan-Wittes B-value): 1 - Phi((cK - Z/sqrt(t)) / sqrt(1 - t))"""
    with np.errstate(divide='ignore', invalid='ignore'):
        return sst.norm.sf((cK - t / np.sqrt(info)) / np.sqrt(1 - info))

def gst_eval(t, bounds, info=None, fut_from=None):
    """first crossing look (0-based; K = none) and the first futility look (conditional power < 10% from look index fut_from, not at
    the final look; K = none)"""
    K = t.shape[1]; fc = first_true(t >= bounds[None, :], K)
    if fut_from is None: return fc, np.full(len(t), K)
    cK = bounds[-1]; cp = cp_current(t[:, :K - 1], info[None, :K - 1], cK)
    fut = (cp < .10) & (np.arange(K - 1)[None, :] >= fut_from) & (t[:, :K - 1] < bounds[None, :K - 1])
    return fc, first_true(fut, K)

# =====================================================================================================================================
# 5. the world task (run in a worker process)
# =====================================================================================================================================
def _seeds(world_id, chunk, n):
    return np.random.SeedSequence([SEED, world_id, chunk]).generate_state(n, dtype=np.uint32)

def single_world(spec, P):
    """all single-series quantities of one world: GST variants, fixed-horizon tests, mSPRT variants (promotion and harm), the harm
    e-processes, and the return-rule (2.10 b) full rule. Returns per-path arrays (concatenated over chunks)."""
    wid, kind = spec['id'], spec['kind']; res = {}
    for ch in range(R_RUNS // CHUNK):
        rng = np.random.default_rng(np.random.SeedSequence([SEED, wid, ch]))
        if kind == 'synth':
            X0 = gen_synth(spec['dist'], CHUNK, T_DAYS, rng); sd = 1.; mabs = None
            ridx = sb_idx(CHUNK, T_DAYS, len(P['rv']), P['rv_block'], rng); RV = P['rv'][ridx]
        else:
            src = P[spec.get('src', 'xsrc')][spec['pair']]; idx = sb_idx(CHUNK, T_DAYS, len(src), spec['block'], rng)
            X0 = src[idx]; RV = P['rv'][idx]; sd = spec['sd']; mabs = spec['mabs']
        volday = first_true(RV > P['rv_q90'], T_DAYS) + 1                           # first day of a top-decile RV day (T+1: none)
        volok = (LOOKS26[None, :] >= volday[:, None])
        part = {}
        for L in spec['levels']:
            mu = L * sd / np.sqrt(365.) if not isinstance(L, str) else float(L[1:]) / 100. / 365.   # 'p-5' = -5 points a year
            X = plant(X0, mu, mabs); tag = f'{L}'
            promo = (not isinstance(L, str)) and L >= 0
            if promo:
                M26, SE26 = look_stats(X, LOOKS26, ('iid', 'aa', 'weekly') + FFT_KINDS, P['kappa'])
                T26 = {k: tstat(M26, SE26[k]) for k in SE26}
                for (sk, design, cand), bnd in P['bounds'].items():
                    if design == 'L26': tt = T26[sk]; info = LOOKS26 / 728.; ff = 12
                    elif design == 'L13': tt = T26[sk][:, :13]; info = LOOKS13 / 364.; ff = 6
                    else: continue
                    for a, bb in bnd.items():
                        fc, fu = gst_eval(tt, bb, info, ff)
                        part[f'gst|{sk}|{design}|{cand}|{a}|{tag}'] = np.stack([fc, fu]).astype(np.int8)
                        if sk == 'fbB1' and design == 'L26':
                            # return rule of 2.10 (b): crossing at a look >= 7 with a top-decile RV day by then, futility from look 13
                            ok = (tt >= bb[None, :]) & volok & (np.arange(26)[None, :] >= FLOOR_LOOK - 1)
                            part[f'ret|{cand}|{a}|{tag}'] = np.stack([first_true(ok, 26), fu]).astype(np.int8)
                # offset schedule (sensitivity, fbB1, tLD only)
                Mo, SEo = look_stats(X, LOOKSOFF, ('fbB1',))
                bo = P['bounds_off']; fc, fu = gst_eval(tstat(Mo, SEo['fbB1']), bo, LOOKSOFF / 714., 12)
                part[f'gstoff|{tag}'] = np.stack([fc, fu]).astype(np.int8)
                # fixed-horizon tests at 365 and 730 days
                for n in (365, 730):
                    m, se = stats_at(X, n, ('iid', 'aa', 'weekly') + FFT_KINDS, P['kappa'])
                    for k, cv in P['fixed_cv'][n].items():
                        part[f'fix|{k}|{n}|{tag}'] = (tstat(m, se[k]) >= cv)
                # mSPRT promotion direction
                n_, m_, v_, cs, cs2 = running(X)
                for r in (0.1, P['rstar'][365], P['rstar'][730]):
                    le = msprt_loge(n_, m_, v_, r)
                    part[f'mx|iid|{r:.4f}|365|{tag}'] = msprt_maxloge(le, m_, n_, 365)
                    part[f'mx|iid|{r:.4f}|730|{tag}'] = msprt_maxloge(le, m_, n_, 730)
                    for thr in P['msprt_thr'][f'{r:.4f}']:
                        part[f'ms|iid|{r:.4f}|{thr:.4f}|{tag}'] = msprt_first(le, m_, n_, thr).astype(np.int16)
                vh = nw_daily(X, cs); le = msprt_loge(n_, m_, vh, .1)
                vaa = v_ * P['kappa']; lea = msprt_loge(n_, m_, vaa, .1)
                for thr in P['msprt_thr']['0.1000']:
                    part[f'ms|nw10|0.1000|{thr:.4f}|{tag}'] = msprt_first(le, m_, n_, thr).astype(np.int16)
                    part[f'ms|aa|0.1000|{thr:.4f}|{tag}'] = msprt_first(lea, m_, n_, thr).astype(np.int16)
                Wk = X[:, :T_DAYS // 7 * 7].reshape(len(X), -1, 7).sum(2)
                nw_, mw, vw, _, _ = running(Wk); lew = msprt_loge(nw_, mw, vw, .1)
                for thr in P['msprt_thr']['0.1000']:
                    fw = msprt_first(lew, mw, nw_, thr, min_n=4)
                    part[f'ms|weekly|0.1000|{thr:.4f}|{tag}'] = np.where(fw <= Wk.shape[1], fw * 7, T_DAYS + 1).astype(np.int16)
            # harm direction (every level): y = -x
            Y = -X
            n_, m_, v_, cs, cs2 = running(Y)
            for r in (0.1, P['rstar'][365], P['rstar'][730]):
                le = msprt_loge(n_, m_, v_, r)
                part[f'hm|{r:.4f}|20|{tag}'] = msprt_first(le, m_, n_, 20.).astype(np.int16)
                part[f'hmx|{r:.4f}|365|{tag}'] = msprt_maxloge(le, m_, n_, 365)
                part[f'hmx|{r:.4f}|730|{tag}'] = msprt_maxloge(le, m_, n_, 730)
                for thr in P['msprt_thr'][f'{r:.4f}']:
                    if thr != 20.: part[f'hm|{r:.4f}|{thr:.4f}|{tag}'] = msprt_first(le, m_, n_, thr).astype(np.int16)
            part[f'bet|{tag}'] = bet_first(np.ascontiguousarray(Y), np.log(20.), 10, 6., 28, 0.).astype(np.int16)
            if kind == 'synth': part[f'betor|{tag}'] = bet_first(np.ascontiguousarray(Y), np.log(20.), 10, 6., 28, 1.).astype(np.int16)
            part[f'wr|{tag}'] = wr_first(Y).astype(np.int16)
        part['volday'] = volday.astype(np.int16)
        part['zero28'] = (np.abs(X0[:, :28]).sum(1) == 0)
        for k, v in part.items(): res.setdefault(k, []).append(v)
    return {k: np.concatenate(v, axis=-1) for k, v in res.items()}

def joint_world(spec, P):
    """the risk rule of 2.10 (a) on joint (d_t, x_t) worlds: d planted at IR 0, 1, 2, 3, the return difference at 0 or -1 point a year.
    The IR on d is scaled by the SD of the world's own d (spec['sd_d_w']): for the published pairs the SD of the demeaned d the bootstrap
    draws from (run 2 used the raw d's SD, about 61x the sign-preserving world's for v7z and v7q: bug F2, D-D5-18); for the lib.synthetic
    worlds the base SD x dscale, as before (it equals the synthetic d's SD within 0.5%)."""
    wid = spec['id']; res = {}
    for ch in range(R_RUNS // CHUNK):
        rng = np.random.default_rng(np.random.SeedSequence([SEED, wid, ch]))
        if spec['kind'] == 'pair':
            pr = P[spec.get('src', 'pairs')][spec['pair']]; idx = sb_idx(CHUNK, T_DAYS, len(pr['x']), spec['block'], rng)
            X0, D0, RV = pr['x'][idx], pr['d'][idx], P['rv'][idx]
        else:
            seeds = _seeds(wid, ch, CHUNK)
            Z = lib_synth_paths(P['pairs']['v7z']['x'], CHUNK, T_DAYS, 2, spec['rho'], P['pairs']['v7z']['block'], seeds, P['pairs']['v7z']['snap'])
            X0 = Z[0]; D0 = Z[1] * spec['dscale']
            ridx = sb_idx(CHUNK, T_DAYS, len(P['rv']), P['rv_block'], rng); RV = P['rv'][ridx]
        mx = spec['mabs_x'] if spec['kind'] == 'pair' else float(np.abs(X0).mean())       # synthetic: the world's mean |x| (2,500 x 730 values)
        md = spec['mabs_d'] if spec['kind'] == 'pair' else float(np.abs(D0).mean())
        volday = first_true(RV > P['rv_q90'], T_DAYS) + 1
        volok = (LOOKS26[None, :] >= volday[:, None]); lookok = np.arange(26)[None, :] >= FLOOR_LOOK - 1
        part = {}
        for dx in (0., -0.01):
            X = plant(X0, dx / 365., mx)
            Mx, SEx = look_stats(X, LOOKS26, ('fbB1',)); ann = 365 * Mx
            ucb = 365 * (Mx + KV95_B1 * np.where(np.isfinite(SEx['fbB1']), SEx['fbB1'], 0.))
            harm_look = first_true(ucb < -0.01, 26)
            iiok = ann >= -0.01
            Y = -X
            kill = dict(bet=bet_first(np.ascontiguousarray(Y), np.log(20.), 10, 6., 28, 0.), wr=wr_first(Y))
            n_, m_, v_, _, _ = running(Y); kill['msprt'] = msprt_first(msprt_loge(n_, m_, v_, .1), m_, n_, 20.)
            for IR in (0, 1, 2, 3):
                D = plant(D0, IR * spec['sd_d_w'] / np.sqrt(365.), md)
                Md, SEd = look_stats(D, LOOKS26, ('fbB1',)); td = tstat(Md, SEd['fbB1'])
                tag = f'{IR}|{dx}'
                for (sk, design, cand), bnd in P['bounds'].items():
                    if sk != 'fbB1' or design != 'L26': continue
                    for a, bb in bnd.items():
                        cr = td >= bb[None, :]
                        icross = first_true(cr, 26)
                        promo = first_true(cr & iiok & volok & lookok, 26)
                        _, fut = gst_eval(td, bb, LOOKS26 / 728., 12)
                        part[f'risk|{cand}|{a}|{tag}'] = np.stack([icross, promo, fut, harm_look]).astype(np.int8)
                for k, v in kill.items(): part[f'kill|{k}|{tag}'] = v.astype(np.int16)
        part['volday'] = volday.astype(np.int16)
        part['mabs_xd'] = np.array([[np.nan if mx is None else mx], [np.nan if md is None else md]])   # per chunk (for c = mu / mean|.|)
        for k, v in part.items(): res.setdefault(k, []).append(v)
    return {k: np.concatenate(v, axis=-1) for k, v in res.items()}

def multi_world(spec, P):
    """2.10's alpha split across m families sharing the vault: m lib.synthetic() series at pairwise correlation rho; each family runs the
    fixed-b GST (26 looks, LD-OBF, each candidate boundary method) at alpha/m; a promoted family's share passes in equal parts to the
    families still running (Maurer-Bretz, equal weights). No futility and no floor (both only remove passes), so the FWER is an upper
    bound for the full rule. Family 0 is planted at IR 0, 1, 2, 3; the others are null."""
    wid, m, rho = spec['id'], spec['m'], spec['rho']; acc = {}
    pr = P['pairs']['v7z']
    for ch in range(R_RUNS // CHUNK):
        seeds = _seeds(wid, ch, CHUNK)
        Z = lib_synth_paths(pr['x'], CHUNK, T_DAYS, m, rho, pr['block'], seeds, pr['snap'])
        mabs0 = float(np.abs(Z[0]).mean())                              # the world's mean |x| (2,500 x 730 values)
        Tn = []
        for j in range(m):
            M_, SE_ = look_stats(Z[j], LOOKS26, ('fbB1',)); Tn.append(tstat(M_, SE_['fbB1']))
        for IR in (0, 1, 2, 3):
            mu = IR * pr['sd'] / np.sqrt(365.)
            if IR == 0: T0 = Tn[0]
            else:
                M_, SE_ = look_stats(plant(Z[0], mu, mabs0), LOOKS26, ('fbB1',)); T0 = tstat(M_, SE_['fbB1'])
            TT = [T0] + Tn[1:]
            for cand in ('tLD', 'tLD56', 'zCal'):
                Btab = P['bounds_multi'][cand]                          # Btab[i] = bounds at alpha / i, i = 1..m
                passed = np.zeros((CHUNK, m), bool); plook = np.full((CHUNK, m), 26)
                for k in range(26):
                    while True:
                        rem = m - passed.sum(1)
                        new = np.zeros((CHUNK, m), bool)
                        for j in range(m):
                            bnd = np.array([Btab[i][k] if i >= 1 else np.inf for i in range(m + 1)])[np.maximum(rem, 1)]
                            new[:, j] = (~passed[:, j]) & (TT[j][:, k] >= bnd)
                        if not new.any(): break
                        passed |= new; plook[new] = k
                a = acc.setdefault(f'{cand}|{IR}', dict(any_all=0, any_nullfam=0, fam0=0, n=0))
                a['any_all'] += int(passed.any(1).sum())                 # FWER when IR = 0 (global null)
                a['any_nullfam'] += int(passed[:, 1:].any(1).sum())      # a null family promoted (partial null when IR > 0)
                a['fam0'] += int(passed[:, 0].sum()); a['n'] += CHUNK
    return acc

TAIL_KINDS = ('iid', 'weekly', 'nw10', 'fbB1')

def tails_world(spec, P):
    """null-construction sensitivity (fix round, F1, D-D5-20): the stationary-bootstrap indices of the bs_<pair> world (same seeds, so the
    same resampled days), applied to each construction of the demeaned source (P['tails_src'][pair]). Per construction: both tails of the
    fixed tests (iid, weekly sums, NW lag 10, fixed-b b = 0.1) at 365 and 730 days, the fixed-b GST (tLD, 26 looks, no futility) crossing
    upward and its mirror downward, look-1 crossings, the return harm bound of 2.10 at a zero return difference (365 x (mean + 1.866 SE)
    < -1 point at any look), and the fixed-b t at the last look (quantiles). Null worlds only."""
    wid = spec['id']; srcs = P['tails_src'][spec['pair']]; res = {}
    bb = P['bounds'][('fbB1', 'L26', 'tLD')][ALPHA]
    N = len(next(iter(srcs.values())))
    for ch in range(R_RUNS // CHUNK):
        rng = np.random.default_rng(np.random.SeedSequence([SEED, wid, ch]))
        idx = sb_idx(CHUNK, T_DAYS, N, spec['block'], rng)
        part = {}
        for cname, src in srcs.items():
            X0 = src[idx]
            for n in (365, 730):
                m, se = stats_at(X0, n, TAIL_KINDS)
                for k in TAIL_KINDS:
                    t = tstat(m, se[k]); cv = P['fixed_cv'][n][k]
                    part[f'{cname}|fix|{k}|{n}|up'] = t >= cv; part[f'{cname}|fix|{k}|{n}|lo'] = t <= -cv
            M26, SE26 = look_stats(X0, LOOKS26, ('fbB1',)); T26 = tstat(M26, SE26['fbB1'])
            part[f'{cname}|gst_up'] = (T26 >= bb[None, :]).any(1); part[f'{cname}|gst_lo'] = (T26 <= -bb[None, :]).any(1)
            part[f'{cname}|gst_look1_up'] = T26[:, 0] >= bb[0]; part[f'{cname}|gst_look1_lo'] = T26[:, 0] <= -bb[0]
            ucb = 365 * (M26 + KV95_B1 * np.where(np.isfinite(SE26['fbB1']), SE26['fbB1'], 0.))
            part[f'{cname}|harm_bound'] = (ucb < -0.01).any(1)
            part[f'{cname}|t_last'] = T26[:, -1].astype(np.float32)
        for k, v in part.items(): res.setdefault(k, []).append(v)
    return {k: np.concatenate(v, axis=-1) for k, v in res.items()}

def run_task(args):
    kind, spec, P = args
    t0 = time.time()
    if kind == 'single': out = single_world(spec, P)
    elif kind == 'joint': out = joint_world(spec, P)
    elif kind == 'tails': out = tails_world(spec, P)
    else: out = multi_world(spec, P)
    return spec['name'], out, time.time() - t0

# =====================================================================================================================================
# 6. D5b (post-B, per family; NOT run by this batch)
# =====================================================================================================================================
def d5b_plan(family, P, choices, worlds=None, runs=R_RUNS):
    """D5b (section 19): the power of a family's full promotion rule over its 730-day box at half its in-sample effect, its MDE at 80%
    power, its probability of a false harm stop at a zero return difference, and its forward-descriptive label. `family` = dict(name,
    claim='risk'|'return', mean_d (S1+S2 in-sample mean of d_t), ann_x (annualized mean daily return difference), alpha_share). It
    must run after the B batches that create families and before any family's vault record is hashed; it reads no forward data. The
    planted effect follows 2.10: risk: d at half its in-sample mean, x at its in-sample value if <= 0 else 0; return: x at half. The
    worlds are D5's (noise as in D5's worlds). Uses `choices` (out/D5/D5_choices.json) for the boundary method and the harm e-process.
    Not called in this batch (no family exists).
    Fix round: `worlds` has no default any more (run 2 defaulted to the published-pair joint worlds J_v7z/J_v7q/J_V7, which are
    degenerate for d_t under the sign-preserving construction, A1/A2): which worlds and which null construction D5b uses is an owner or
    architect decision (D5_choices.json, review). Any planted effect must be scaled by the SD of the world's own (demeaned) series,
    not the raw series' SD (bug F2, D-D5-18), and a proportional plant saturates when c = mu / mean|.| >= 1."""
    if worlds is None:
        raise ValueError('D5b worlds must be named explicitly (open point A2 of RESULTS_D5.md; owner or architect decision)')
    raise NotImplementedError('D5b runs after the B batches that create shadow families (PREREG 2.10, section 19); this batch only '
                              'records the D5 choices it will use (out/D5/D5_choices.json).')

# =====================================================================================================================================
# 7. setup, validation, registration, summaries
# =====================================================================================================================================
def rstar(tau, alpha, M):
    """Johari et al. eq. (12) as read in methodology.md (verification addendum): gamma*^2 = tau^2 Phi(-b) / (phi(b)/b - Phi(-b)),
    b = sqrt(2 log(1/alpha) / (M tau^2)); r* = gamma* (sd units)"""
    b = np.sqrt(2 * np.log(1 / alpha) / (M * tau * tau))
    g2 = tau * tau * sst.norm.cdf(-b) / (sst.norm.pdf(b) / b - sst.norm.cdf(-b))
    return float(np.sqrt(g2)), float(b)

def snapshot_seqtest():
    os.makedirs(SNAPD5, exist_ok=True)
    src = os.path.join(lib.ROOT, 'app', 'seqtest.py'); dst = os.path.join(SNAPD5, 'seqtest.py')
    if not os.path.exists(dst): shutil.copyfile(src, dst)
    h = lib.sha256_file(dst)
    with open(os.path.join(SNAPD5, 'seqtest.sha256'), 'w') as f: f.write(f'{h}  cache/D5_snapshot/seqtest.py\n')
    spec = importlib.util.spec_from_file_location('seqtest_d5snap', dst); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod, h, lib.sha256_file(src)

def mc_se(p, n): return float(np.sqrt(max(p * (1 - p), 1e-12) / n))
BAND = lambda p0, n=R_RUNS: p0 + 1.96 * np.sqrt(p0 * (1 - p0) / n)      # the MC band of a nominal rate (upper end)

FIX_NOTE = ('fix round (verification round 2): every arm rerun after the joint-world planting-scale bug fix F2 (D-D5-18, 2.14); '
            'D5.1-D5.6 code paths unchanged; run 2 kept in out/D5/run2')
SENS_NOTE = ('null-construction sensitivity (fix round F1, D-D5-20): post hoc, reported only, selects nothing; section 19 literal '
             'construction (constant demeaning after snapping dust days, constant drift) on the bs/J bootstrap indices, and a tails table')

def main(dev=False, fix_round=False):
    t_start = time.time()
    os.makedirs(OUTD, exist_ok=True)
    prereg = lib.check_prereg(); lib.check_snapshot()
    st_mod, st_hash, st_app_hash = snapshot_seqtest()
    code_files = [os.path.abspath(__file__), os.path.join(HERE, 'b_D5_report.py'), os.path.join(HERE, 'lib.py'), os.path.join(HERE, 'lib_stats.py'),
                  os.path.join(HERE, 'lib_engine.py'), os.path.join(SNAPD5, 'seqtest.py')]
    REG = lib.register()
    # an earlier attempt of this batch that was stopped before completion leaves keys with only a 'registered' line: close them as
    # archived (they stay counted, 2.9) before the new registration (D-D5-16)
    rows = REG.T.rows(); aborted = []
    for r0 in rows:
        if r0.get('status') == 'registered' and 'batch D5 (forward-test machinery A)' in r0.get('name', ''):
            k0 = r0['key']
            if not any(r1.get('key') == k0 and r1.get('status') != 'registered' for r1 in rows):
                REG.update(k0, 'archived', note=('aborted attempt of the fix round: stopped before completion; no result printed or inspected; superseded by the next attempt'
                                                 if fix_round else 'aborted attempt: stopped by batch D5 after 2 of 19 worlds (iid, t3) to fix the boundary recursion (D-D5-16); no result printed or inspected; superseded by the rerun'))
                aborted.append(k0)
    window = (str(S_START.date()), str(S_END.date()))
    cfg_common = dict(runs=R_RUNS, days=T_DAYS, seed=SEED, looks=LOOKS26.tolist(), worlds='published v7z/v7q/V7 - V7ns (85 USD, cex0) bootstrap; lib.synthetic rho 0.3/0.6/0.9; iid, t3, GARCH, AR(0.2)')
    keys = {}
    prior = sorted({r0['key'] for r0 in REG.T.rows() if 'batch D5 (forward-test machinery A)' in r0.get('name', '') and r0.get('status') in ('passed', 'failed')})
    skeys = {}
    for e, h in ENTRY.items():
        if fix_round:   # the fix round: every arm rerun after bug fix F2 (2.14), plus the construction sensitivity; all counted variants (2.9)
            keys[e] = REG.register('deterministic', f'{e} {h}: batch D5 (forward-test machinery A)', dict(cfg_common, entry=e, fix_round='F2 joint-world sd_d_w'),
                                   window, code_files, kind='variant', note=FIX_NOTE)
            skeys[e] = REG.register('deterministic', f'{e} {h}: batch D5 (forward-test machinery A), null-construction sensitivity',
                                    dict(cfg_common, entry=e, sensitivity='constant demeaning (dust |x| < 1e-5 snapped), constant drift; tails: P, A, C, C0'),
                                    window, code_files, kind='variant', note=SENS_NOTE)
        elif prior:   # a complete earlier run exists: this one is a bug-fix rerun (2.14), registered as a counted variant (2.9)
            keys[e] = REG.register('deterministic', f'{e} {h}: batch D5 (forward-test machinery A)', dict(cfg_common, entry=e), window, code_files,
                                   kind='variant', note='rerun after the world-construction bug fix D-D5-17 (2.14); run 1 kept in out/D5/run1')
        else:
            keys[e] = REG.register('deterministic', f'{e} {h}: batch D5 (forward-test machinery A)', dict(cfg_common, entry=e), window, code_files)
    K = keys['D5.4']
    log = dict(prereg_sha256=prereg, seqtest_snapshot_sha256=st_hash, seqtest_app_sha256_at_run=st_app_hash, keys=keys, sens_keys=skeys, aborted_keys=aborted,
               fix_round=bool(fix_round),
               code_sha256={os.path.basename(p): lib.sha256_file(p) for p in code_files}, t_start=time.strftime('%Y-%m-%d %H:%M:%S'))
    print('registered', {k: v[:12] for k, v in keys.items()}, {k: v[:12] for k, v in skeys.items()}, flush=True)

    # ---------------------------------------------------------------- inputs from the published series
    pub = published()
    pairs = {}
    for nm, pr in pub['pairs'].items():
        x = prop_demean(pr['x']); d = prop_demean(pr['d'])
        bx = max(10., LS.politis_white(pr['x'])); bd = max(10., LS.politis_white(pr['d']))
        pairs[nm] = dict(x=x, d=d, block=bx, block_joint=max(bx, bd), sd=float(np.std(pr['x'])), sd_d=float(np.std(pr['d'])),
                         pact=float((pr['x'] != 0).mean()), pact_d=float((pr['d'] != 0).mean()), snap=1e-12 * float(np.std(pr['x'])),
                         mabs=float(np.abs(x).mean()), mabs_d=float(np.abs(d).mean()), demean_ratio=float(abs(pr['x'].mean()) / np.abs(pr['x']).mean()),
                         raw_mean_x=float(pr['x'].mean()), raw_mean_d=float(pr['d'].mean()), zero_share=float((pr['x'] == 0).mean()))
        pairs[nm]['sd_w'] = float(np.std(x)); pairs[nm]['sd_d_w'] = float(np.std(d))        # the world's own SD (F2: the IR scale for d)
    # null-construction sensitivity (fix round F1): section 19's literal construction C (dust snapped, constant demeaning), its unsnapped
    # form C0 (tails only), run 1's active shift A (tails only) and the registered sign-preserving P; descriptive moments of each
    pairsC, xsrcC, tails_src, constr = {}, {}, {}, {}
    for nm, pr in pub['pairs'].items():
        dust = np.abs(pr['x']) < DUST
        cx, cd = const_demean(pr['x'], dust), const_demean(pr['d'], dust)
        pairsC[nm] = dict(x=cx, d=cd); xsrcC[nm] = cx
        tails_src[nm] = dict(P=pairs[nm]['x'], A=active_demean(pr['x']), C=cx, C0=pr['x'] - pr['x'].mean())
        def mom(v): return dict(sd=float(np.std(v)), skew=float(sst.skew(v)), mean_abs=float(np.abs(v).mean()), zero_share=float((v == 0).mean()))
        constr[nm] = dict(dust_share_of_active=float((dust & (pr['x'] != 0)).sum() / max((pr['x'] != 0).sum(), 1)),
                          x=dict(raw=mom(pr['x']), P=mom(pairs[nm]['x']), A=mom(tails_src[nm]['A']), C=mom(cx), C0=mom(tails_src[nm]['C0'])),
                          d=dict(raw=mom(pr['d']), P=mom(pairs[nm]['d']), A=mom(active_demean(pr['d'])), C=mom(cd)),
                          c_x_P={IR: IR * pairs[nm]['sd'] / np.sqrt(365.) / pairs[nm]['mabs'] for IR in (1, 2, 3)},
                          c_d_P_fixed={IR: IR * pairs[nm]['sd_d_w'] / np.sqrt(365.) / pairs[nm]['mabs_d'] for IR in (1, 2, 3)},
                          c_d_P_run2={IR: IR * pairs[nm]['sd_d'] / np.sqrt(365.) / pairs[nm]['mabs_d'] for IR in (1, 2, 3)})
    aa = aa_kappa(pub['aa'])
    rv_block = float(min(max(10., LS.politis_white(pub['rv'])), 200.))
    rs = {365: rstar(TAU_PRIOR, ALPHA, 365), 730: rstar(TAU_PRIOR, ALPHA, 730)}
    log['inputs'] = dict(pairs={k: {kk: vv for kk, vv in v.items() if kk not in ('x', 'd')} for k, v in pairs.items()}, aa=aa, rv_q90=pub['rv_q90'],
                         rv_block=rv_block, rstar={h: dict(r=v[0], b=v[1]) for h, v in rs.items()}, n_days=len(pub['index']), constructions=constr)
    print('inputs', json.dumps(log['inputs'], default=float)[:1500], flush=True)

    # ---------------------------------------------------------------- boundaries
    info26 = LOOKS26 / 728.; info13 = LOOKS13 / 364.; infooff = LOOKSOFF / 714.
    zb = {}
    for a in sorted(set(ALPHAS) | {ALPHA / 3, ALPHA / 4}):
        zb[('L26', a)] = ld_bounds(info26, a); zb[('L13', a)] = ld_bounds(info13, a)
        b56 = ld_bounds(info26[1:], a); zb[('L26_56', a)] = np.r_[np.inf, b56]
    zb[('OFF', ALPHA)] = ld_bounds(infooff, ALPHA)
    t0 = time.time()
    Qd = q_draws(np.r_[LOOKS26, LOOKSOFF, [365, 730]], FIXEDB_KINDS, 40_000 if not dev else 4_000, SEED + 700)
    print(f'Q draws {time.time() - t0:.0f}s', flush=True)
    def tmap(kind, zbnd, looks): return np.array([fb_map(c, Qd[kind][int(n)]) for c, n in zip(zbnd, looks)])
    # calibration sample (iid normal, independent of every evaluation world) for the simulation-calibrated OBF boundaries and the
    # horizon-calibrated mSPRT thresholds
    rngc = np.random.default_rng(np.random.SeedSequence([SEED, 999]))
    Rc = 20_000 if not dev else 2_000
    Tc26 = []; mxc = {}
    for s in range(0, Rc, CHUNK):
        Xc = rngc.standard_normal((min(CHUNK, Rc - s), T_DAYS))
        Mc, SEc = look_stats(Xc, LOOKS26, ('fbB1',)); Tc26.append(tstat(Mc, SEc['fbB1']))
        n_, m_, v_, _, _ = running(Xc)
        for r in (0.1, rs[365][0], rs[730][0]):
            le = msprt_loge(n_, m_, v_, r)
            for h in (365, 730): mxc.setdefault((r, h), []).append(msprt_maxloge(le, m_, n_, h))
    Tc26 = np.concatenate(Tc26); mxc = {k: np.concatenate(v) for k, v in mxc.items()}
    zcal = {}
    for a in sorted(set(ALPHAS) | {ALPHA / 3, ALPHA / 4}):
        zcal[('L26', a)] = calib_obf(Tc26, a); zcal[('L13', a)] = calib_obf(Tc26[:, :13], a)
    cal_thr = {(r, h): float(np.exp(np.quantile(v, .95))) for (r, h), v in mxc.items()}
    bounds = {}
    def put(sk, design, cand, a, b): bounds.setdefault((sk, design, cand), {})[a] = np.asarray(b, float)
    for a in ALPHAS:
        for design, looks in (('L26', LOOKS26), ('L13', LOOKS13)):
            K_ = len(looks); put('fbB1', design, 'zLD', a, zb[(design, a)]); put('fbB1', design, 'tLD', a, tmap('fbB1', zb[(design, a)], looks))
            z56 = zb[('L26_56', a)] if design == 'L26' else np.r_[np.inf, ld_bounds(info13[1:], a)]
            put('fbB1', design, 'tLD56', a, tmap('fbB1', z56, looks))
            put('fbB1', design, 'zCal', a, zcal[(design, a)] * np.sqrt(K_ / np.arange(1, K_ + 1)))
    for sk in ('fbB2', 'fbQ1', 'fbQ2'): put(sk, 'L26', 'tLD', ALPHA, tmap(sk, zb[('L26', ALPHA)], LOOKS26))
    for sk in ('iid', 'nw10', 'aa'): put(sk, 'L26', 'zLD', ALPHA, zb[('L26', ALPHA)])
    put('iid', 'L13', 'zLD', ALPHA, zb[('L13', ALPHA)])
    put('iid', 'L26', 'tStud', ALPHA, [student_map(c, n - 1) for c, n in zip(zb[('L26', ALPHA)], LOOKS26)])
    put('weekly', 'L26', 'tStud', ALPHA, [student_map(c, n // 7 - 1) for c, n in zip(zb[('L26', ALPHA)], LOOKS26)])
    bounds_off = tmap('fbB1', zb[('OFF', ALPHA)], LOOKSOFF)
    bounds_multi = {}
    for cand in ('tLD', 'tLD56', 'zCal'):
        tab = {}
        for i in (1, 2, 3, 4):
            a = ALPHA / i
            if cand == 'tLD': tab[i] = tmap('fbB1', zb[('L26', a)], LOOKS26)
            elif cand == 'tLD56': tab[i] = tmap('fbB1', zb[('L26_56', a)], LOOKS26)
            else: tab[i] = zcal[('L26', a)] * np.sqrt(26 / np.arange(1, 27))
        bounds_multi[cand] = tab
    # fixed-horizon critical values (one-sided 95%)
    qs_lim = {}
    Qlim = q_draws([1000], ('fbQ1', 'fbQ2'), 40_000 if not dev else 4_000, SEED + 701)
    for k in ('fbQ1', 'fbQ2'): qs_lim[k] = fb_quantile(Qlim[k][1000], .95)
    fixed_cv = {}
    for n in (365, 730):
        fixed_cv[n] = dict(iid=1.6449, nw10=1.6449, aa=1.6449, weekly=float(sst.t.ppf(.95, n // 7 - 1)), fbB1=LS.kv_cv(.1, .95), fbB2=LS.kv_cv(.2, .95),
                           fbQ1=qs_lim['fbQ1'], fbQ2=qs_lim['fbQ2'])
    fixed_cv_exact = {n: {k: fb_quantile(Qd[k][n], .95) for k in FIXEDB_KINDS} for n in (365, 730)}
    msprt_thr = {'0.1000': (20., 4.0, 5.0, cal_thr[(0.1, 365)], cal_thr[(0.1, 730)])}
    for h in (365, 730):
        r = rs[h][0]; msprt_thr[f'{r:.4f}'] = (20., cal_thr[(r, h)])
    log['boundaries'] = dict(z={f'{k[0]}|{k[1]}': v.tolist() for k, v in zb.items()},
                             t={f'{k[0]}|{k[1]}|{k[2]}|{a}': v.tolist() for k, d in bounds.items() for a, v in d.items()},
                             off_tLD=bounds_off.tolist(), zcal={f'{k[0]}|{k[1]}': v for k, v in zcal.items()},
                             fixed_cv=fixed_cv, fixed_cv_exact_finite_n=fixed_cv_exact, msprt_cal_thr={f'{r:.4f}|{h}': v for (r, h), v in cal_thr.items()},
                             spend26=ld_spend(info26, ALPHA).tolist())

    # ---------------------------------------------------------------- validation before the run (no evaluation world is touched)
    val = {}
    rngv = np.random.default_rng(SEED + 800)
    Xv = np.vstack([rngv.standard_normal((5, T_DAYS)), plant(pairs['v7z']['x'][sb_idx(5, T_DAYS, len(pairs['v7z']['x']), pairs['v7z']['block'], rngv)], 1e-4, pairs['v7z']['mabs'])])
    dmax = 0.; nskip = 0
    for n in (28, 364, 728):
        m, se = stats_at(Xv, n, FFT_KINDS)
        for i in range(len(Xv)):
            # Bartlett b = 0.1 through lib's guarded fixedb_t (its critical values are cached); the other kernels through lib_stats.lrv,
            # the function fixedb_t uses (calling fixedb_t with them would write new simulated tables into batch L's cache)
            if not np.isfinite(se['fbB1'][i]): nskip += 1; continue          # a zero-variance window: lib divides by 1e-300, D5 calls it uninformative
            r_ = lib.fixedb_t(Xv[i, :n], b=.1, kernel='bartlett', key=K); dmax = max(dmax, abs(r_['t'] - m[i] / se['fbB1'][i]))
            for k in ('fbB2', 'fbQ1', 'fbQ2'):
                kern, b = KIND_B[k]; v = LS.lrv(Xv[i, :n], max(b * n, 1.), kern); t_ = Xv[i, :n].mean() / np.sqrt(max(v, 1e-300) / n)
                dmax = max(dmax, abs(t_ - m[i] / se[k][i]))
            r_ = lib.newey_west(Xv[i, :n], lag=10, key=K); dmax = max(dmax, abs(r_['t'] - m[i] / se['nw10'][i]))
    val['vectorized_t_vs_lib_max_abs_diff'] = dmax; val['vectorized_t_skipped_zero_variance_windows'] = nskip
    n_, m_, v_, cs, _ = running(Xv); le = msprt_loge(n_, m_, v_, .1); dd = 0.; agree = True
    for i in range(len(Xv)):
        for n in (2, 28, 100, 365, 730):
            j = st_mod.judge(list(Xv[i, :n]))
            e_mine = float(np.exp(min(le[i, n - 1], 700.)))
            if j.get('e') is not None: dd = max(dd, abs(j['e'] - round(e_mine, 3)) / max(1., abs(j['e'])))
            agree &= bool(j['passed']) == bool(n >= 28 and m_[i, n - 1] > 0 and le[i, n - 1] >= np.log(20.))
    val['msprt_vs_seqtest_judge'] = dict(max_rel_diff_e=dd, pass_agree=agree)
    nwd = nw_daily(Xv, cs); dn = 0.
    for i in range(len(Xv)):
        for n in (30, 200, 730):
            r_ = lib.newey_west(Xv[i, :n], lag=10, key=K); v_lib = (r_['se'] ** 2) * n
            if v_lib <= 1e-10: continue                                      # below seqtest's floor, which nw_daily applies
            dn = max(dn, abs(v_lib - nwd[i, n - 1]) / max(v_lib, 1e-30))
    val['nw_daily_vs_lib_max_rel_diff'] = dn
    # LD boundaries: Monte Carlo with known-variance z statistics (200,000 Brownian paths at the looks)
    rngb = np.random.default_rng(SEED + 801); Rb = 200_000 if not dev else 20_000
    for design, looks in (('L26', LOOKS26), ('L13', LOOKS13)):
        inc = rngb.standard_normal((Rb, len(looks))) * np.sqrt(np.diff(np.r_[0, looks]))
        S = np.cumsum(inc, 1); Zs = S / np.sqrt(looks)
        b = zb[(design, ALPHA)]; fc = first_true(Zs >= b[None, :], len(looks))
        cum = [float((fc <= k).mean()) for k in range(len(looks))]
        h = 1 if design == 'L13' else 2; pw = {}
        for IR in (1, 2, 3):
            mu = IR / np.sqrt(365.); Zp = (S + mu * looks[None, :]) / np.sqrt(looks)
            pw[IR] = float((Zp >= b[None, :]).any(1).mean())
        val[f'LD_{design}_known_variance'] = dict(overall=cum[-1], cum_vs_spend_maxabs=float(np.max(np.abs(np.array(cum) - ld_spend(looks / looks[-1], ALPHA)))), power=pw, runs=Rb,
                                                    reference='gsd.py (methodology verification): LD-OBF power 0.249/0.618/0.900 (365 d), 0.390/0.865/0.994 (730 d)')
    val['fixedb_b01_q95_n728_exact'] = fb_quantile(Qd['fbB1'][728], .95); val['fixedb_b01_kv'] = KV95_B1
    val['rstar_formula'] = {h: dict(r=v[0], b=v[1]) for h, v in rs.items()}
    log['validation'] = val
    print('validation', json.dumps(val, default=float), flush=True)
    if dmax > 1e-6 or dn > 1e-6 or not agree: raise RuntimeError('vectorized statistics do not reproduce lib / seqtest')

    # ---------------------------------------------------------------- tasks
    P = dict(xsrc={k: v['x'] for k, v in pairs.items()}, pairs=pairs, rv=pub['rv'], rv_q90=pub['rv_q90'], rv_block=rv_block, kappa=aa['kappa'],
             bounds=bounds, bounds_off=bounds_off, bounds_multi=bounds_multi, fixed_cv=fixed_cv, rstar={h: rs[h][0] for h in rs}, msprt_thr=msprt_thr,
             xsrcC=xsrcC, pairsC=pairsC, tails_src=tails_src)
    tasks = []
    promo, harm = [0, 1, 2, 3], [-1, -2, -3]
    wid = 0
    for dist in ('iid', 't3', 'garch', 'ar02'):
        wid += 1; tasks.append(('single', dict(id=wid, name=dist, kind='synth', dist=dist, levels=promo + harm), P))
    for nm in ('v7z', 'v7q', 'V7'):
        wid += 1; pr = pairs[nm]
        tasks.append(('single', dict(id=wid, name=f'bs_{nm}', kind='boot', pair=nm, block=pr['block'], sd=pr['sd'], mabs=pr['mabs'],
                                     levels=promo + harm + ['p-1', 'p-5', 'p-20']), P))
    for nm in ('v7z', 'v7q', 'V7'):
        wid += 1; pr = pairs[nm]
        tasks.append(('joint', dict(id=wid, name=f'J_{nm}', kind='pair', pair=nm, block=pr['block_joint'], sd_d=pr['sd_d'], sd_d_w=pr['sd_d_w'],
                                    mabs_d=pr['mabs_d'], mabs_x=pr['mabs']), P))
    for rho in (0.3, 0.6, 0.9):
        wid += 1; pr = pairs['v7z']
        tasks.append(('joint', dict(id=wid, name=f'J_syn_{rho}', kind='syn', rho=rho, dscale=pr['sd_d'] / pr['sd'], sd_d=pr['sd_d'], sd_d_w=pr['sd_d']), P))
    for m in (2, 4):
        for rho in (0.3, 0.6, 0.9):
            wid += 1; tasks.append(('multi', dict(id=wid, name=f'M_{m}_{rho}', m=m, rho=rho), P))
    if fix_round:
        # construction sensitivity (F1): the same world ids as bs_* and J_* (same bootstrap indices: paired with the registered worlds);
        # constant drift (mabs None) scaled by the SD of the constructed series
        wid0 = {t[1]['name']: t[1]['id'] for t in tasks}
        for nm in ('v7z', 'v7q', 'V7'):
            pr = pairs[nm]
            tasks.append(('single', dict(id=wid0[f'bs_{nm}'], name=f'bsC_{nm}', kind='boot', src='xsrcC', pair=nm, block=pr['block'],
                                         sd=float(np.std(xsrcC[nm])), mabs=None, levels=promo + harm + ['p-1', 'p-5', 'p-20']), P))
            tasks.append(('joint', dict(id=wid0[f'J_{nm}'], name=f'JC_{nm}', kind='pair', src='pairsC', pair=nm, block=pr['block_joint'],
                                        sd_d=float(np.std(pairsC[nm]['d'])), sd_d_w=float(np.std(pairsC[nm]['d'])), mabs_d=None, mabs_x=None), P))
            tasks.append(('tails', dict(id=wid0[f'bs_{nm}'], name=f'tails_{nm}', pair=nm, block=pr['block']), P))
    if dev: tasks = [t for t in tasks if t[1]['name'] in dev]
    results = {}; timing = {}
    with mp.get_context('fork').Pool(2) as pool:
        for name, out, dt in pool.imap_unordered(run_task, tasks):
            results[name] = out; timing[name] = dt
            print(f'  done {name} {dt:.0f}s', flush=True)
    log['timing_s'] = timing
    return dict(log=log, results=results, P=P, keys=keys, skeys=skeys, REG=REG, pairs=pairs, aa=aa, rs=rs, t_start=t_start, pub_index=pub['index'])

if __name__ == '__main__':
    import b_D5_report
    if len(sys.argv) > 1 and sys.argv[1] == 'dev':
        raise SystemExit('development runs use b_D5_dev.py (temp register, synthetic worlds only)')
    import pickle
    if len(sys.argv) > 1 and sys.argv[1] in ('fix', 'fix-report'):
        # fix round (verification round 2): every arm rerun after F2 plus the construction sensitivity F1; 'fix-report' re-renders from the
        # scratch pickle of a completed fix run (no new registration, no rerun)
        raw = os.path.join(lib.SCRATCH, 'd5_fix_raw.pkl')
        if sys.argv[1] == 'fix':
            out = main(fix_round=True)
            pickle.dump({k: v for k, v in out.items() if k != 'REG'}, open(raw, 'wb'), protocol=5)
        else:
            out = pickle.load(open(raw, 'rb'))
        out['REG'] = lib.register()
        b_D5_report.report_fix(out)
        os.remove(raw)
        raise SystemExit(0)
    out = main()
    raw = os.path.join(lib.SCRATCH, 'd5_raw.pkl')                     # scratch copy so that a reporting error never forces a rerun
    pickle.dump({k: v for k, v in out.items() if k != 'REG'}, open(raw, 'wb'), protocol=5)
    b_D5_report.report(out)
    os.remove(raw)
