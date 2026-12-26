"""research_V0.12: a byte copy of research_V0.11/lib_power.py at the start of batch L2 (hash in out/lib_provenance.csv); every change
carries a comment naming the V0.11 deviation that found it. V0.11's description follows.

research_V0.11 power table (batch L, L.11; PREREG 2.8 "Power", methodology-R5). For every statistical arm of sections 4-13: its effect
of interest delta* with the rule (a, b or c of 2.8) and source that fixed it, and the probability that its full pass rule is met when the
effect equals delta*, on synthetic worlds with the arm's own sample sizes and horizons (1,000 worlds; 200 for engine-based money arms),
the power at the bar (reference only) and the MDE80. Also the power of each non-rejection test at its named misspecification.
Written before any B batch runs; labels never change after an outcome is seen.

World construction (fixed here, before any outcome; written beside every arm in out/power.csv):
  * every world draws its noise with lib.synthetic() (stationary bootstrap of a demeaned template; Politis-White block, floor 10);
  * forecast loss differentials (F-VOL, F-DIST mean-loss arms): d_t = delta + sigma_rel * MA_h(e)/sqrt(h), e = standardized synthetic draws
    of the template "QLIKE(har5_cal) - QLIKE(har5_cal_bc)" on RV5 (a benchmark-only series, 2018-01-01..2025-12-08); delta and sigma_rel
    are in units of the reference's mean loss. sigma_rel is calibrated from the published V0.06 test 6 add-on results (research_V0.06/
    out/t6_har.json: per-day SD of the QLIKE differential ~0.077 absolute for 6 HAR add-ons) over the reference QLIKE level 0.25 implied
    by 2.5 (log-vol residual SD s ~0.33-0.38, QLIKE ~2s^2): sigma_rel = 0.31 for an add-on to the HAR, 0.62 (twice) for a distinct
    forecaster or combination; for the other loss metrics (tick loss, interval score, CRPS) sigma_rel is carried over by the ratio of
    that metric's relative differential noise to QLIKE's on the same benchmark-only pair (har5_cal vs har5_cal_bc on daily returns with
    Gaussian quantiles, bands and CRPS from each sigma-hat), computed by b_L.py and written beside every arm;
  * probability arms: a logistic world p_t = expit(a + b x_t), x AR(1) 0.9, y ~ Bernoulli(p_t); b set so that the arm's skill equals delta*;
  * crash arms: non-overlapping H-day blocks, events Bernoulli with the registry's base rate, each flag active on 10% of blocks (top
    decile), log-odds +beta on active blocks (rule a: beta = 0.4); the arm's model is the true model, Layer 0 the base rate;
  * money arms (risk claims): benchmark returns and tracking noise drawn jointly by one stationary bootstrap from the benchmark series of
    L.5 (V7ns 85 USD cex0, 2014-01-01..2025-12-08) and a published candidate-minus-V7ns difference (v7z - V7ns for gates, sleeves and
    overlays; (V7 - V7ns)/2 for the short leg; V7 - V7ns for multi-coin); the arm = benchmark + noise with its lower tail scaled about the
    5% quantile so that its CVaR 5% is delta* better than the benchmark's, mean restored (2.8 rule c); ΔCVaR's t uses the influence-
    function HAC SE (asymptotically the paired-bootstrap t; batch L compares the two on 20 worlds and reports the ratio);
    The tracking noise is batch L's a-priori addition to 2.8 rule c (which names only the scaled tail): its size decides the labels of the
    money arms, so out/power.csv prints beside each the power with the noise at half and at zero size (reference only; D-L14);
  * sleeve arms (B3.4, B8.2's guard; batch L fix round): the benchmark is the arm's own sleeve (the no-stop crash-buy and ladder at both fee
    levels, the ungated harvest sleeve) from benchmark-only runs of the L.6 simulators in S1 + S2; tracking noise only on the sleeve's
    active days, scaled to the B3.1 world's relative size; the rest as the money arms (sim_sleeve);
  * family gates: StepM / SPA by the critical value of the max of m equicorrelated (rho 0.5) normal statistics (the arm is the strongest
    member, so its step-down adjusted p is the first step's); Holm by p * m; DSR through trials.Trials.dsr with N of 2.9 and var_sr = 1/n
    (the floor; the measured cross-arm variance exists only after the runs); PBO by CSCV (16 blocks) with the other members null. DSR and
    PBO use the same S2 world that met the window conditions (fix round; the first version drew fresh worlds for them).
  * every power is printed with its Monte Carlo SE sqrt(p (1 - p) / worlds) (out/power.csv, mc_se).
Arms whose simulated world and pass rule are identical (for example the isotonic and Platt arms of one source) share their random
numbers (seed = a hash of the spec), so their labels cannot differ by Monte Carlo noise alone.
Every 'better' condition is planted at delta*, non-inferiority margins at no change, coverage, calibration and independence at their
correct value. MaxDD bars (descriptive) and other sized descriptive bars are evaluated on the point estimate in the planted world and are
not planted separately: this can only lower the power (more arms descriptive-shadow), the conservative direction."""
import os, json, math, time, hashlib
import numpy as np, pandas as pd
from scipy import stats as sst
import lib, lib_stats as LS

N_FAM = dict(F_CRASH=21, F_SLEEVE=16, F_RISK=6, F_FALLBACK=3, F_EXEC=12, F_SHORT=2, F_VOL=33, F_DIST=28, F_MULTI=3)
# DSR N of 2.9 (family arms + mapped BACKFILL lines + earlier trials), without double counting
DSR_N = dict(F_SLEEVE=16 + 1 + 9 + 1, F_SLEEVE_M=16 + 1 + 9 + 1, F_RISK=6 + 4 + 2 + 21 + 44, F_RISK_M=6 + 4 + 2 + 21 + 44 + 9, F_FALLBACK=3 + 21 + 44, F_SHORT=2 + 1, F_MULTI=3)

def days(a, b): return int((lib.T(b) - lib.T(a)).days) + 1

W_S1, W_S2, W_S3 = days('2014-01-01', '2021-12-31'), days('2022-01-01', '2025-12-08'), 365
W_F1 = days('2018-01-01', '2021-12-31')

# ------------------------------------------------------------------ critical values of the max of m equicorrelated normals
_CM = {}
def c_max(m, alpha=.05, rho=.5, n=200000, seed=lib.SEED0 + 11):
    k = (m, alpha, rho)
    if k not in _CM:
        if m <= 1: _CM[k] = float(sst.norm.ppf(1 - alpha))
        else:
            rng = np.random.default_rng(seed); z0 = rng.standard_normal(n)
            Z = np.sqrt(rho) * z0[:, None] + np.sqrt(1 - rho) * rng.standard_normal((n, m)); _CM[k] = float(np.quantile(Z.max(1), 1 - alpha))
    return _CM[k]

# ------------------------------------------------------------------ templates (set by b_L.py from benchmark-only series)
TPL = {}
def set_templates(**kw):
    """qlike_diff (Series), bench (V7ns daily returns), gate_noise (v7z - V7ns), short_noise ((V7 - V7ns)/2), multi_noise (V7 - V7ns),
    rates (dict of event base rates)"""
    TPL.update(kw)
    for k in ('qlike_diff', 'gate_noise', 'short_noise', 'multi_noise'):
        if k in TPL: TPL[k + '_block'] = max(10., LS.politis_white(np.asarray(TPL[k], float)))

def _std_draw(name, n, rng):
    x = np.asarray(TPL[name], float); x = (x - x.mean()) / x.std()
    return lib.synthetic(x, n=n, seed=int(rng.integers(2 ** 31)), mean_block=TPL[name + '_block'])

def _ma(e, h):
    if h <= 1: return e
    c = np.cumsum(np.r_[0., e]); return (c[h:] - c[:-h]) / np.sqrt(h)

# ------------------------------------------------------------------ the zero-variance and dust convention in the power worlds
# V0.12 fix (PREREG-2 L2-11, "one convention", and section 3's systemic fix; V0.11 deviations D-D5-3, D-D5-4 and D-D12-7; L2 completion
# round of R1, the R1 verifier's finding 11): the power worlds' own t statistics had kept V0.11's handling. _lrv_t and _dcvar_t floored
# the variance at 1e-300, so a near-constant difference got a t of 1e14 or more and float noise a t from rounding (the defect D-D5-4
# names in fixedb_t); sim_crash's t, sim_ratio's log-ratio t and sim_mae's t used `SD > 0 else 0`, which also read a missing value as
# t = 0. They now follow lib_stats' convention through lib_stats' own functions (dust, all_dust, loss_diff, conv_t):
#   * abs(d) < 1e-12 is 0 in the series a statistic tests;
#   * identical series (every value dust) are `constant`: t undefined (NaN), p = 1;
#   * a variance per observation <= 1e-18 gives t = 0 (lib_stats flags it `var_floor`; here the 0 is the flag);
#   * missing data (a NaN, fewer than two values) give NaN, never 0 (lib_stats' rule since the L2 fix round of R1).
# On an ordinary series each statistic keeps V0.11's own formula, so its value is V0.11's bit for bit, unless the series holds a
# nonzero value below 1e-12, which the convention sets to 0 first (as fixedb_t does on the other branch of money_conditions).
# The pass rules: a rule of this file on a t statistic is `t >= c`, and one on a p-value is `p < c`. An undefined statistic (NaN:
# `constant`, whose p is 1, or missing data) must never meet one, and V0.11's tests `t < c` and `p >= c` are both False for NaN, so
# each such rule is written through _below and _not_below, which read NaN as "rule not met". lib_stats' own statistics return NaN
# for `constant` since L2-11 (dm_hln's stat and fixedb_t's t reach the rules of sim_mean, sim_prob, sim_cov, money_conditions and
# sim_fallback). V0.11's lib_stats gave such a series t = 0, which failed `t < c`; with L2-11's NaN the unchanged `t < c` let a world
# of identical forecasts pass a t hurdle in the first V0.12 version (tests_l2/test_r1.py, L2-11-power, shows the three versions).
# For a finite statistic both forms decide exactly as V0.11's comparisons did.
def _below(t, c):
    """True if the statistic t does not meet the pass rule t >= c: t is below c, or undefined (NaN)"""
    return not (t >= c)

def _not_below(p, c):
    """True if the p-value p does not meet the pass rule p < c: p is at least c, or undefined (NaN)"""
    return not (p < c)

def _conv_t(var, v011, const=False):
    """the t of a power-world statistic under lib_stats' convention (LS.conv_t decides): NaN if the tested series is `constant`
    (const) or the variance per observation var is NaN, 0.0 if var <= LS.VAR_MIN, else v011(), V0.11's own formula for that statistic"""
    t, floored = LS.conv_t(1., var, 1., const)
    return t if (floored or t != t) else v011()

def _iid_t(x):
    """t of the mean of a series with its sample SD (ddof 1): sim_crash's statistic (V0.11: x.mean() / s * sqrt(n) if s > 0 else 0)"""
    x = LS.dust(x); n = len(x); s = x.std(ddof=1) if n > 1 else np.nan
    return _conv_t(s * s, lambda: x.mean() / s * np.sqrt(n), LS.all_dust(x))

# ------------------------------------------------------------------ simulators
def dm_t(d, h):
    r = LS._dm_hln(d, h); return r['stat'], r['p_one']

def sim_mean(A, delta, rng):
    """forecast mean-loss arms. Returns True if the arm's full pass rule is met in this world."""
    ok = True
    cm = c_max(A.get('stepm_m', 1)) if A.get('stepm_m', 1) > 1 else None
    for W in A['windows']:
        n, h = W['n'], W.get('h', 1)
        for hz in [x for x in (A.get('horizons') or [h]) for _ in range(2 if A.get('two_bench') else 1)]:
            e = _std_draw('qlike_diff', n + hz - 1, rng); d = delta + A['sigma_rel'] * _ma(e, hz)
            t, p = dm_t(d, hz); g = d.mean()
            if A.get('gain_bar') is not None and g < A['gain_bar']: ok = False
            # V0.12 (L2-11; D-D5-3, D-D5-4): the rules through _below / _not_below, so an undefined t or p (NaN) never passes
            if A.get('p_bar') is not None and _not_below(p, A['p_bar'] / A.get('holm_m', 1)): ok = False
            if A.get('t_min') is not None and _below(t, A['t_min']): ok = False
            if A.get('hurdle') and _below(t, A['hurdle']): ok = False
            if cm is not None and W.get('stepm', True) and _below(t, cm): ok = False
            if not ok: return False
    for k in ('s3', 'second_venue'):
        if A.get(k):
            n = A[k]; e = _std_draw('qlike_diff', n, rng)
            if (delta + A['sigma_rel'] * e).mean() <= 0: return False
    return ok

def _logit_b(skill, kind='bss', base=.5, rho=.9):
    """the logistic slope b with expected Brier skill (or log-score gain) = skill vs the base rate (by simulation, cached)"""
    key = ('b', round(skill, 6), kind, base)
    if key in _CM: return _CM[key]
    rng = np.random.default_rng(7); x = rng.standard_normal(400000); a0 = np.log(base / (1 - base))
    def f(b):
        p = 1 / (1 + np.exp(-(a0 + b * x))); y = rng.random(len(x)) < p; c = y.mean()
        if kind == 'bss': return 1 - np.mean((p - y) ** 2) / np.mean((c - y) ** 2) - skill
        return (np.mean(LS.log_score(p, y)) - np.mean(LS.log_score(np.full(len(p), c), y))) / abs(np.mean(LS.log_score(np.full(len(p), c), y))) - skill
    lo, hi = 0., 5.
    for _ in range(40):
        mid = (lo + hi) / 2
        if f(mid) > 0: hi = mid
        else: lo = mid
    _CM[key] = (lo + hi) / 2; return _CM[key]

def sim_prob(A, delta, rng):
    """probability arms (Brier / log-score skill against climatology or a benchmark at the arm's own sample sizes, non-overlapping
    horizon blocks). delta = Brier skill (or log-loss gain)."""
    base = A.get('base', .5); b = _logit_b(max(delta, 1e-6), A.get('score', 'bss'), base) if delta > 0 else 0.
    a0 = np.log(base / (1 - base)); cm = c_max(A.get('stepm_m', 1)) if A.get('stepm_m', 1) > 1 else None
    for W in A['windows']:
        n = max(8, int(W['n'] / W.get('h', 1)))
        x = np.empty(n); x[0] = rng.standard_normal()
        for i in range(1, n): x[i] = .9 * x[i - 1] + np.sqrt(1 - .81) * rng.standard_normal()
        p = 1 / (1 + np.exp(-(a0 + b * x))); y = (rng.random(n) < p).astype(float); c = np.full(n, base)
        if A.get('score', 'bss') == 'bss': d = (c - y) ** 2 - (p - y) ** 2; ref = np.mean((c - y) ** 2)
        else: d = LS.log_score(p, y) - LS.log_score(c, y); ref = np.mean(-LS.log_score(c, y))
        t, pv = dm_t(d, 1)
        # V0.12 (L2-11; D-D5-3, D-D5-4): the rules through _below / _not_below, so an undefined t or p (NaN) never passes
        if A.get('p_bar') is not None and _not_below(pv, A['p_bar'] / A.get('holm_m', 1)): return False
        if A.get('gain_bar') is not None and d.mean() / ref < A['gain_bar']: return False
        if A.get('hurdle') and _below(t, A['hurdle']): return False
        if cm is not None and _below(t, cm): return False
    if A.get('extra_prob'): return rng.random() < A['extra_prob']
    return True

def sim_crash(A, delta, rng):
    """crash / flag arms on non-overlapping H-day blocks; delta = beta (log-odds shift per active flag)"""
    beta = delta; nfl = A.get('flags', 1); act = A.get('active', .10)
    def sample(n, p0, mirror=False):
        F = (rng.random((n, nfl)) < act).sum(1)
        lp0 = np.log(p0 / (1 - p0)); p_true = 1 / (1 + np.exp(-(lp0 + (0. if mirror else beta) * F))); y = (rng.random(n) < p_true).astype(float)
        p_arm = 1 / (1 + np.exp(-(lp0 + beta * F))); base = np.full(n, p0)
        return LS.log_score(p_arm, y) - LS.log_score(base, y), p_arm, y
    tstat = _iid_t                 # V0.12 (L2-11; D-D5-3, D-D5-4): the convention (V0.11: `s > 0 else 0`); the rules below through _below
    ok = True
    if A.get('pooled'):           # B1.1 (i), B1.2: pooled traditional Delta log-score, CI excluding 0 (Holm over the batch's pooled tests)
        n, p0 = A['pooled']; d, _, _ = sample(n, p0); t = tstat(d)
        zc = sst.norm.ppf(1 - .025 / A.get('holm_m', 1))
        if _below(t, zc): return False
        if A.get('mirror'):
            dm_, _, _ = sample(n, A.get('mirror_rate', p0), mirror=True); dd = d - dm_
            if _below(tstat(dd), 1.96): return False
    for (n, p0) in A.get('btc', []):   # BTC windows
        d, pa, y = sample(n, p0)
        if A.get('btc_ci'):
            if _below(tstat(d), 1.96): return False
        elif d.mean() <= 0: return False
        if A.get('calib'):
            try: cs = LS._calib_slope(pa, y)
            except Exception: return False
            if not (.7 <= cs['slope'] <= 1.3) or cs['ci90'][1] < 1 or cs['ci90'][0] > 1: return False
    if A.get('pooled_hurdle'):
        n = sum(x[0] for x in A['btc']); p0 = np.mean([x[1] for x in A['btc']]); d, _, _ = sample(n, p0)
        if _below(tstat(d), A['pooled_hurdle']): return False
    for (n, p0) in A.get('same_sign', []):
        d, _, _ = sample(n, p0)
        if d.mean() <= 0: return False
    return ok

def sim_calib2(A, delta, rng):
    def cell(n, p0):
        z = rng.standard_normal(n); p = np.clip(p0 * np.exp(.5 * z - .125), 1e-4, .95); y = (rng.random(n) < p).astype(float)
        if y.sum() < 2 or y.sum() > n - 2: return False
        try: cs = LS._calib_slope(p, y)
        except Exception: return False
        return bool(.7 <= cs['slope'] <= 1.3 and abs(cs['obs_pred'] - 1) <= .25)
    if not all(cell(n, p0) for n, p0 in A['btc_cells']): return False
    tr = [cell(n, p0) for n, p0 in A['trad_cells']]
    return np.mean(tr) >= .8

def sim_ratio(A, delta, rng):
    """count ratios (observed / predicted, or conditional / base rate) over clustered triggers; delta = the true ratio"""
    for W in A['windows']:
        ncl, per, p0 = W['clusters'], W['per_cluster'], W['p0']
        pc = np.clip(p0 * delta, 0, .99)
        y = (rng.random((ncl, per)) < pc).astype(float); pred = np.full((ncl, per), p0)
        r = y.sum() / pred.sum()
        cl_y = y.sum(1); cl_p = pred.sum(1); bs = []
        for _ in range(200):
            k = rng.integers(0, ncl, ncl); s = cl_p[k].sum(); bs.append(cl_y[k].sum() / s if s > 0 else np.nan)
        bs = np.array(bs); lo, hi = np.nanpercentile(bs, 2.5), np.nanpercentile(bs, 97.5)
        k = int(y.sum()); hi = max(hi, sst.chi2.ppf(.975, 2 * k + 2) / 2 / pred.sum())     # never tighter than the exact Poisson bound (0 events)
        if A['side'] == 'below':
            if not hi < 1: return False
        else:
            if r < A['bar'] or not lo > 1: return False
            if A.get('min_events') and y.sum() < A['min_events']: return False
            if A.get('poisson') and y.sum() < 20 and LS.exact_poisson_lower(int(y.sum())) / pred.sum() <= 1: return False
            if A.get('hurdle'):
                # V0.12 (L2-11; D-D5-3, D-D5-4): the log-ratio t under the convention (V0.11: `lr.std() > 0 else 0`), the rule through _below
                lr = np.log(np.maximum(bs, 1e-9)); sd = lr.std(); t = _conv_t(sd * sd, lambda: np.log(max(r, 1e-9)) / sd)
                if _below(t, A['hurdle']): return False
    return True

def sim_slope(A, delta, rng):
    """B2.2: regression slope of next-period realized skewness on the standardized basis, non-overlapping periods; delta = slope (<0)"""
    n = A['n']; x = np.empty(n); x[0] = rng.standard_normal()
    for i in range(1, n): x[i] = .5 * x[i - 1] + np.sqrt(.75) * rng.standard_normal()
    y = delta * x + A['sd'] * rng.standard_normal(n)
    X = np.c_[np.ones(n), x]; b = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ b
    xc = x - x.mean(); u = xc * e; L = max(1, int(A.get('lag', 3)))
    v = np.dot(u, u) + 2 * sum((1 - k / (L + 1)) * np.dot(u[k:], u[:-k]) for k in range(1, L + 1))
    se = np.sqrt(v) / np.dot(xc, xc); t = b[1] / se; p = 2 * (1 - sst.t.cdf(abs(t), n - 2))
    return bool(np.sign(b[1]) == np.sign(delta) and p * A.get('holm_m', 1) < .05)

def sim_spearman(A, delta, rng):
    """B5.5: Spearman rho >= bar in the fit and held-out windows, overlapping slope CIs; delta = the true Spearman rho"""
    r = 2 * np.sin(np.pi * delta / 6); cis = []
    for n in A['ns']:
        z = rng.multivariate_normal([0, 0], [[1, r], [r, 1]], size=n)
        if sst.spearmanr(z[:, 0], z[:, 1])[0] < A['bar']: return False
        b = np.polyfit(z[:, 1], z[:, 0], 1)[0]; e = z[:, 0] - np.polyval(np.polyfit(z[:, 1], z[:, 0], 1), z[:, 1]); se = e.std() / (z[:, 1].std() * np.sqrt(n)); cis.append((b - 1.96 * se, b + 1.96 * se))
    return cis[0][0] <= cis[1][1] and cis[1][0] <= cis[0][1]

def sim_bp(A, delta, rng):
    """execution arms in bp: per-event values (cost improvement or drift) with SD sd_bp; conditions per arm"""
    ok = True
    for W in A['windows']:
        n = W['n']; x = delta + A['sd_bp'] * rng.standard_t(5, n) / np.sqrt(5 / 3)
        m, se = x.mean(), x.std(ddof=1) / np.sqrt(n)
        cond = W['cond']
        if cond == 'mean_ge_ci':
            if not (m >= A['bar'] and m - 1.96 * se > 0): return False
        elif cond == 'ni_upper':        # improvement (immediate cheaper) with 90% CI upper bound of (immediate - h4) <= +1 bp
            if not (-m + 1.645 * se <= A['margin'] and -m <= 0): return False
        elif cond == 'point_le0':
            if not (-m <= 0): return False
        elif cond == 'sign':
            if m <= 0: return False
        elif cond == 'months':
            mm = x.reshape(-1)[: (n // A.get('per_month', 3)) * A.get('per_month', 3)].reshape(-1, A.get('per_month', 3)).mean(1) if n >= A.get('per_month', 3) else x
            if np.any(mm < -5): return False
    return ok

def sim_mae(A, delta, rng):
    """B5.1 D_nf: out-of-sample MAE of the drift model >= 10% lower than the constant's on the held-out events (Holm over 4); delta = the
    true MAE reduction; absolute errors t(4), the model's errors (1 - delta) x the constant's times a lognormal factor (SD 0.3)"""
    n = A['n']; e0 = np.abs(rng.standard_t(4, n)); e1 = (1 - delta) * e0 * np.exp(.3 * rng.standard_normal(n) - .045)
    # V0.12 (L2-11; D-D5-3, D-D5-4): the differential through LS.loss_diff (dust) and its t under the convention (V0.11: `sd > 0 else 0`);
    # an undefined t gives an undefined p, which fails the rule
    g = 1 - e1.mean() / e0.mean(); d = LS.loss_diff(e0, e1); sd = d.std(ddof=1); t = _conv_t(sd * sd, lambda: d.mean() / (sd / np.sqrt(n)), LS.all_dust(d))
    return bool(g >= A['bar'] and (1 - sst.t.cdf(t, n - 1)) * A.get('holm_m', 1) < .05)

def sim_ibs(A, delta, rng):
    """B5.2: IBS >= 10% better than KM (point) and calibration slope in [0.8, 1.2] (point) in the fit and held-out windows; per-day
    relative noise sd_rel of the IBS gain; calibration correct"""
    for n in A['ns']:
        g = delta + A['sd_rel'] * rng.standard_normal(n).mean() * 1.
        if g < A['bar']: return False
        sl = 1 + A['slope_sd'] / np.sqrt(n / 30) * rng.standard_normal()
        if not (.8 <= sl <= 1.2): return False
    return True

def sim_fillratio(A, delta, rng):
    """B5.3: the decision 'haircut needed' (ratio (a)/(b) > 2) when the true ratio is delta; day-clustered fills"""
    nd, per, pb = A['days'], A['per_day'], A['pb']
    lam = np.exp(rng.normal(0, .5, nd)); pbd = np.clip(pb * lam, 0, .45); pad = np.clip(pbd * delta, 0, 1)
    fa = rng.binomial(per, pad).sum(); fb = rng.binomial(per, pbd).sum()
    return fb > 0 and fa / fb > A['bar']

def sim_cov(A, delta, rng):
    """coverage / independence / tick- or interval-score arms (B7.2, B7.4 candidates, B7.5)"""
    cm = c_max(A.get('stepm_m', 1)) if A.get('stepm_m', 1) > 1 else None
    for W in A['windows']:
        n = W['n']
        for (rate, lo, hi, nb) in A.get('exceed', []):     # exceedance rate at its nominal; nb non-overlapping blocks per window (horizon)
            m = max(10, int(n / nb)); h = (rng.random(m) < rate).astype(int)
            if LS._kupiec(h, rate)['p'] <= .05: return False
            c = LS._christoffersen(h, rate)
            if c['p_ind'] <= .05: return False
            x = h.sum(); a_, b_ = sst.beta.ppf(.05, x, m - x + 1) if x > 0 else 0., sst.beta.ppf(.95, x + 1, m - x)
            if not (a_ >= lo and b_ <= hi): return False
        for (cov, tol, k) in A.get('tercile_cov', []):     # coverage within +-tol in each of k terciles
            m = n // k
            for _ in range(k):
                c = (rng.random(m) < cov).mean()
                if abs(c - cov) > tol: return False
        if A.get('band'):                                   # B7.5: P(miss after miss) <= 22% with 90% upper <= 25%; LR_ind p > .05; coverage CI in [78, 82]
            miss = (rng.random(n) < .2).astype(int); c = LS._christoffersen(miss, .2)
            n1 = c['n11'] + c['n10']; q = c['p_hit_after_hit']; up = q + 1.645 * np.sqrt(max(q * (1 - q), 1e-9) / max(n1, 1))
            if not (q <= .22 and up <= .25 and c['p_ind'] > .05): return False
            cv = 1 - miss.mean(); se = np.sqrt(cv * (1 - cv) / n)
            if not (cv - 1.645 * se >= .78 and cv + 1.645 * se <= .82 and .79 <= cv <= .81): return False
        if A.get('loss_delta') is not None:                 # loss gain (tick loss, CRPS, interval score) vs benchmark(s)
            for _ in range(A.get('n_bench', 1)):
                e = _std_draw('qlike_diff', n, rng); d = delta + A['sigma_rel'] * e
                t, p = dm_t(d, 1)
                if A.get('ni_margin') is not None:
                    if not (-(d.mean()) + 1.645 * d.std(ddof=1) / np.sqrt(n) <= A['ni_margin']): return False
                else:
                    if _not_below(p, .05): return False        # V0.12 (L2-11; D-D5-3, D-D5-4): an undefined p or t (NaN) never passes
                    if cm is not None and _below(t, cm): return False
        if A.get('yearly_cov'):                             # daily arm: coverage error <= 2 points every year
            for _ in range(int(round(n / 365))):
                if abs((rng.random(365) < .8).mean() - .8) > .02: return False
    return True

# ---- money worlds
def _cvar_if(r, a=.05):
    q = np.quantile(r, a); I = r <= q
    k = int(np.ceil(a * len(r)))
    if I.sum() > k + 1:        # ties at the quantile (sparse sleeve P&L, mostly zero days; fix round): the exact-count tail of LS.cvar
        o = np.argsort(r, kind='mergesort'); I = np.zeros(len(r), bool); I[o[:k]] = True; q = r[o[k - 1]]
    es = r[I].mean()
    return (r * I - q * (I - a)) / a - es, es

def _dcvar_t(ra, rb, lag=10):
    """t of CVaR_a - CVaR_b with the influence-function HAC SE (Bartlett, lag 10). V0.12 (L2-11; V0.11 deviations D-D5-3, D-D5-4): the
    convention (V0.11 floored the variance of the influence-function difference at 1e-300): identical arms (every ra - rb dust) are
    `constant`, t NaN; a variance per observation <= 1e-18 (for example arms that differ by a fixed amount every day, whose
    influence functions are equal) gives t = 0; otherwise V0.11's t"""
    if len(ra) < 2: return np.nan, np.nan, np.nan     # one value has no measured variance (last fix round, finding A-6 on L2-11)
    ia, ea = _cvar_if(ra); ib, eb = _cvar_if(rb); x = LS.dust(ia - ib); n = len(x); xc = x - x.mean(); v = np.dot(xc, xc) / n
    for k in range(1, lag + 1): v += 2 * (1 - k / (lag + 1)) * np.dot(xc[k:], xc[:-k]) / n
    return _conv_t(v, lambda: (ea - eb) / np.sqrt(v / n), LS.all_dust(np.asarray(ra, float) - np.asarray(rb, float))), ea, eb

def _lrv_t(x, lag=10):
    """t of the mean with the Bartlett HAC variance (lag 10). V0.12 (L2-11; V0.11 deviations D-D5-3, D-D5-4): the convention (V0.11
    floored the variance at 1e-300): an all-dust series is `constant`, t NaN; a variance per observation <= 1e-18 gives t = 0;
    otherwise V0.11's t"""
    if len(x) < 2: return np.nan                      # one value has no measured variance (last fix round, finding A-6 on L2-11)
    x = LS.dust(x); n = len(x); xc = x - x.mean(); v = np.dot(xc, xc) / n
    for k in range(1, lag + 1): v += 2 * (1 - k / (lag + 1)) * np.dot(xc[k:], xc[:-k]) / n
    return _conv_t(v, lambda: x.mean() / np.sqrt(v / n), LS.all_dust(x))

def _money_draw(n, rng, noise='gate', scale=1.):
    """benchmark returns and tracking noise drawn jointly (same bootstrap blocks)"""
    b = np.asarray(TPL['bench'], float); e = np.asarray(TPL[noise + '_noise'], float); e = e - e.mean()
    blk = TPL[noise + '_noise_block']; idx = np.empty(n, np.int64); t = 0; p = 1 / blk
    while t < n:
        s = rng.integers(len(b)); L = min(rng.geometric(p), n - t); idx[t:t + L] = (s + np.arange(L)) % len(b); t += L
    return b[idx], e[idx] * scale

def _plant(rb, eps, imp):
    """arm = benchmark + noise with its lower tail scaled about the 5% quantile so that CVaR_a = (1 - imp) CVaR_b, mean restored"""
    r0 = rb + eps; target = (1 - imp) * LS.cvar(rb); ra = r0.copy()
    for _ in range(4):
        q = np.quantile(ra, .05); cv = LS.cvar(ra)
        lam = np.clip((target - q) / (cv - q), 0., 1.) if cv < q else 1.
        tail = ra <= q; ra = np.where(tail, q + lam * (ra - q), ra); ra += rb.mean() - ra.mean()
    return ra

def _money_window(A, n, delta, rng, ra_rb=None):
    rb, eps = _money_draw(n, rng, A.get('noise', 'gate'), A.get('noise_scale', 1.)) if ra_rb is None else ra_rb
    ra = _plant(rb, eps, delta) if delta > 0 else rb + eps - eps.mean()
    return ra, rb

def money_conditions(A, ra, rb, rng, delta):
    t, ea, eb = _dcvar_t(ra, rb)
    if not (t >= 1.645 and t >= A.get('hurdle', 3.8)): return False
    if A.get('cvar_cut') and (ea - eb) / abs(eb) < A['cvar_cut']: return False
    if A.get('cagr_ni', True) and (LS.cagr(ra) - LS.cagr(rb)) * 100 < -1: return False
    if A.get('maxdd_better', True) and LS.maxdd(ra) < LS.maxdd(rb): return False
    if A.get('maxdd_cut') and (LS.maxdd(ra) - LS.maxdd(rb)) / abs(LS.maxdd(rb)) < A['maxdd_cut']: return False
    if A.get('maxdd_pts') and (LS.maxdd(ra) - LS.maxdd(rb)) * 100 < A['maxdd_pts']: return False
    if A.get('gain_kept') and (LS.cagr(ra) - LS.cagr(rb)) * 100 < -(1 - A['gain_kept']) * A.get('short_gain', 8.3): return False
    if A.get('pnl_ni'):            # sleeve mean P&L non-inferior: lower 95% bound of the mean difference >= -10% |mean of the benchmark|
        d = ra - rb; lb = d.mean() - 1.645 * d.std(ddof=1) / np.sqrt(len(d))
        if lb < -.1 * abs(rb.mean()): return False
    d = np.minimum(rb, 0) ** 2 - np.minimum(ra, 0) ** 2; td = LS._fixedb_t(d)['t'] if len(d) < 6000 else _lrv_t(d)
    m = A.get('fam_m', 1)
    # V0.12 (L2-11; D-D5-3, D-D5-4): through _below: fixedb_t's t is NaN for a `constant` differential, which must not pass
    if m > 1 and A.get('spa', True) and _below(td, c_max(m, .10)): return False
    if m > 1 and _below(td, c_max(m, .05)): return False
    return True

def sim_money(A, delta, rng):
    last = None
    for W in A['windows']:
        n = W['n']; ra, rb = _money_window(A, n, delta, rng)
        if not money_conditions(A, ra, rb, rng, delta): return False
        if A.get('fees2'):              # the second fee level: the same benchmark draw, noise correlated 0.9 with the first level's
            rb2, eps2 = _money_draw(n, rng, A.get('noise', 'gate'), A.get('noise_scale', 1.))
            ra2 = _plant(rb, .9 * (ra - rb - (ra - rb).mean()) + np.sqrt(1 - .81) * (eps2 - eps2.mean()), delta) if delta > 0 else rb + eps2
            if not money_conditions(A, ra2, rb, rng, delta): return False
        if A.get('v7z'):                # B3.1: CAGR >= v7z's (planted +2 points), and risk no worse than v7z's or Calmar better
            _, epz = _money_draw(n, rng, 'gate', A.get('noise_scale', 1.)); z = ra + (epz - epz.mean()); z = z - z.mean() + ra.mean() - .02 / 365
            if LS.cagr(ra) < LS.cagr(z): return False
            if not ((LS.maxdd(ra) >= LS.maxdd(z) and LS.cvar(ra) >= LS.cvar(z)) or LS.calmar(ra) > LS.calmar(z)): return False
        if A.get('calmar_line'):        # B4.1: Calmar better than the fixed-fraction line at equal MaxDD (planted +2 CAGR points)
            fr = {f: (LS.maxdd(f * rb), LS.cagr(f * rb)) for f in (.5, .75, 1.)}
            md = LS.maxdd(ra); xs = np.array([fr[f][0] for f in (.5, .75, 1.)]); ys = np.array([fr[f][1] for f in (.5, .75, 1.)])
            o = np.argsort(xs); line = np.interp(md, xs[o], ys[o])
            if LS.cagr(ra) < line: return False
        if A.get('precision'):          # B3.2: Red-day precision >= 0.48 (planted 0.52 = expit(logit(0.33) + 2 x 0.4))
            nr = max(1, int(n * A['precision'][1])); k = rng.binomial(nr, A['precision'][0])
            if k / nr < .48: return False
        last = (ra, rb)
    # DSR and PBO on the same draws as the last window (S2) that met the window conditions (batch L fix round; the first version drew
    # fresh, independent worlds for them, which understated the joint power)
    if A.get('dsr'):
        ra, rb = last
        d = np.minimum(rb, 0) ** 2 - np.minimum(ra, 0) ** 2; m = LS.sr_moments(d)
        if LS.dsr(m['sr'], m['n'], A['dsr'], m['skew'], m['kurt'], 1. / m['n']) < .95: return False
    if A.get('pbo'):
        k, n = A['pbo']; ra, rb = last if len(last[1]) == n else _money_window(A, n, delta, rng)
        M = [np.minimum(rb, 0) ** 2 - np.minimum(ra, 0) ** 2]
        for _ in range(k - 1):
            _, e2 = _money_draw(n, rng, A.get('noise', 'gate'), A.get('noise_scale', 1.)); r2 = rb + e2 - e2.mean(); M.append(np.minimum(rb, 0) ** 2 - np.minimum(r2, 0) ** 2)
        if _pbo_fast(np.array(M).T) >= .25: return False
    if A.get('s3'):
        ra, rb = _money_window(A, A['s3'], delta, rng)
        if LS.cvar(ra) - LS.cvar(rb) <= 0: return False
    if A.get('stress'):                 # B6.2: 2018-2019 under funding stresses not reversed
        ra, rb = _money_window(A, A['stress'], delta, rng)
        if LS.cvar(ra) - LS.cvar(rb) <= 0: return False
    return True

# ---- sleeve worlds (B3.4, B8.2's guard; batch L fix round, verifier finding 1): the benchmark is the arm's own sleeve, not the V7ns account.
# TPL['sleeve'][name] holds the no-stop / ungated sleeve's daily P&L per fee level ('f0' = 0% + the 2 bp spread, 'f25' = 0.25%), its active
# days (a position held or a trade closed), the standardized (v7z - V7ns) tracking noise on the same calendar days ('g') and kappa_<fee>, the
# scale that gives the arm's tracking noise (on active days only) the same size relative to its benchmark as in B3.1's world
# (SD(v7z - V7ns) / SD(V7ns)). Sleeves of one group share their days (crash-buy and ladder 2014-2025; harvest 2018-2025).
def _sleeve_idx(T, n, rng):
    L_ = len(T['g']); p = 1 / T['block']; idx = np.empty(n, np.int64); t = 0
    while t < n:
        s0 = rng.integers(L_); L = min(rng.geometric(p), n - t); idx[t:t + L] = (s0 + np.arange(L)) % L_; t += L
    return idx

def _sleeve_world(A, s, fee, idx, delta, rng, idx2=None):
    T = TPL['sleeve'][s]; rb = np.asarray(T[fee], float)[idx]; g = np.asarray(T['g'], float)
    gg = g[idx] if idx2 is None else .9 * g[idx] + np.sqrt(1 - .81) * g[idx2]
    eps = A.get('noise_scale', 1.) * T['kappa_' + fee] * np.asarray(T['act'], float)[idx] * gg
    ra = _plant(rb, eps, delta) if delta > 0 else rb + eps - eps.mean()
    return ra, rb

def sim_sleeve(A, delta, rng):
    """sleeve-level money arms: every sleeve in A['sleeves'] must pass (the stricter reading, D-L10) at every fee level in A['fees'], in
    every window; conditions as money_conditions (CVaR t >= 3.8 and its cut, P&L non-inferiority, MaxDD where the entry names it, the
    F-SLEEVE gate on the sleeve's own d_t); DSR and PBO on the S2 world of each sleeve; S3 sign on a fresh 365-day world"""
    S = A['sleeves']; last = {}
    for W in A['windows']:
        n = W['n']; idx = _sleeve_idx(TPL['sleeve'][S[0]], n, rng); idx2 = _sleeve_idx(TPL['sleeve'][S[0]], n, rng)
        for s in S:
            for j, fee in enumerate(A['fees']):
                ra, rb = _sleeve_world(A, s, fee, idx, delta, rng, None if j == 0 else idx2)
                if not money_conditions(A, ra, rb, rng, delta): return False
                if j == 0: last[s] = (ra, rb, idx)
    for s in S:
        ra, rb, idx = last[s]
        if A.get('dsr'):
            d = np.minimum(rb, 0) ** 2 - np.minimum(ra, 0) ** 2; m = LS.sr_moments(d)
            if LS.dsr(m['sr'], m['n'], A['dsr'], m['skew'], m['kurt'], 1. / m['n']) < .95: return False
        if A.get('pbo'):
            k, n = A['pbo']; M = [np.minimum(rb, 0) ** 2 - np.minimum(ra, 0) ** 2]
            T = TPL['sleeve'][s]; act = np.asarray(T['act'], float)[idx]; g = np.asarray(T['g'], float); kap = A.get('noise_scale', 1.) * T['kappa_' + A['fees'][0]]
            for _ in range(k - 1):     # the other members null: the same benchmark days, independent tracking noise on its active days
                e2 = kap * act * g[_sleeve_idx(T, len(rb), rng)]; r2 = rb + e2 - e2.mean()
                M.append(np.minimum(rb, 0) ** 2 - np.minimum(r2, 0) ** 2)
            if _pbo_fast(np.array(M).T) >= .25: return False
    if A.get('s3'):
        idx = _sleeve_idx(TPL['sleeve'][S[0]], A['s3'], rng)
        for s in S:
            ra, rb = _sleeve_world(A, s, A['fees'][0], idx, delta, rng)
            if LS.cvar(ra) - LS.cvar(rb) <= 0: return False
    return True

_COMB = {}
def _pbo_fast(M, S=16):
    T_, N = M.shape; e = np.linspace(0, T_, S + 1).astype(int); bm = np.array([M[e[i]:e[i + 1]].mean(0) for i in range(S)])
    if S not in _COMB:
        import itertools
        C = np.array(list(itertools.combinations(range(S), S // 2))); Z = np.zeros((len(C), S)); Z[np.arange(len(C))[:, None], C] = 1; _COMB[S] = Z
    Z = _COMB[S]; ins = Z @ bm / (S // 2); oos = (1 - Z) @ bm / (S // 2)
    best = ins.argmax(1); r = sst.rankdata(oos, axis=1)[np.arange(len(Z)), best]; w = r / (N + 1)
    return float(np.mean(np.log(w / (1 - w)) <= 0))

def sim_fallback(A, delta, rng):
    """B4.4: return claim. delta = the CAGR points recovered a year over C9b-Mayer (75% of the 2.7-point gap); the daily log-return
    difference has the tracking noise of the gate template; t >= 3.8 on its mean in S1 and S2, recovers >= 50% of the gap (point),
    DSR >= 0.95 with F-FALLBACK's N"""
    for W in A['windows']:
        n = W['n']; _, eps = _money_draw(n, rng, 'gate', A.get('noise_scale', 1.)); d = delta / 100 / 365 + (eps - eps.mean())
        t = LS._fixedb_t(d)['t']
        if _below(t, 3.8) or d.mean() * 365 * 100 < .5 * A['gap']: return False          # V0.12 (L2-11; D-D5-3, D-D5-4): an undefined t never passes
        if A.get('holm_m', 1) > 1 and (1 - sst.norm.cdf(t)) * A['holm_m'] >= .05: return False
        m = LS.sr_moments(d)
        if LS.dsr(m['sr'], m['n'], DSR_N['F_FALLBACK'], m['skew'], m['kurt'], 1. / m['n']) < .95: return False
    return True

SIM = dict(mean=sim_mean, prob=sim_prob, crash=sim_crash, calib=sim_calib2, ratio=sim_ratio, slope=sim_slope, spearman=sim_spearman, bp=sim_bp,
           mae=sim_mae, ibs=sim_ibs, fillratio=sim_fillratio, cov=sim_cov, money=sim_money, fallback=sim_fallback, sleeve=sim_sleeve)
MONEY_SIMS = ('money', 'fallback', 'sleeve')      # the worlds with a tracking-noise scale (noise sensitivity columns of out/power.csv)

# ------------------------------------------------------------------ the arms (124) of sections 4-13
def _win(*ns, h=1): return [dict(n=n, h=h) for n in ns]
ARMS = []
def arm(**k): ARMS.append(k)

def build_arms(rates, mratio=None):
    """rates: event base rates and episode counts from the crash registry (S1, S2 blocks), set by b_L.py before any outcome"""
    ARMS.clear()
    S1n, S2n = W_S1, W_S2
    MR = mratio or dict(tick0_01=1., IS80=1., crps=1.)
    MR = {k.replace('.', '_'): v for k, v in MR.items()}
    q_tick, q_is, q_crps = MR['tick0_01'], MR['IS80'], MR['crps']
    # ---------------- B1 (F-CRASH)
    e30 = rates['E30']; e7 = rates['E7']; f7 = rates['F7']; f30 = rates['F30']
    common = dict(family='F-CRASH', sim='crash', rule='a', source='2.7: beta = +0.4 per active flag, fixed a priori', delta=.4, unit='log-odds per active flag')
    arm(arm='B1.1-F3F4', entry='B1.1', hyp='crash_tail_model-H1', flags=2, pooled=(1990, .10), holm_m=8, mirror=True, mirror_rate=.10, btc=[(e30['S1_blocks'], e30['S1']), (e30['S2_blocks'], e30['S2'])],
        calib=True, same_sign=[(480, .12)], bar='pooled CI excl 0 (Holm 8) + crash lift > mirror lift + BTC same sign and slope [0.7,1.3] + alts same sign', **common,
        world='pooled NASDAQ+Nikkei+Brent: ~1,990 non-overlapping 21-row blocks, E30 rate 10% (a priori: ~0.75 x the reflection value 2 Phi(-1.5)); BTC E30 blocks S1/S2 at the registry rate; alts ~480 blocks')
    arm(arm='B1.1-F4b', entry='B1.1', hyp='crash_tail_model-H1', flags=1, pooled=(1990, .10), holm_m=8, mirror=True, mirror_rate=.10, btc=[(e30['S1_blocks'], e30['S1']), (e30['S2_blocks'], e30['S2'])],
        calib=True, same_sign=[(480, .12)], bar='as B1.1 (secondary arm, one flag)', **common, world='as B1.1-F3F4 with one flag (F4b)')
    for tail in ('bottom', 'top'):
        arm(arm=f'B1.2-{tail}', entry='B1.2', hyp='crash_tail_model-H2', flags=1, pooled=(640, .10), holm_m=8, btc=[], same_sign=[(57, e30['S2'])], bar='pooled two-sided p<0.05 (Holm 8) + same sign in the DVOL sample', **common,
            world='pooled VIX/SP500 (FRED 10y), VXN/NASDAQ 2001+, OVX/Brent 2007+: ~640 monthly blocks at 10%; DVOL era 57 blocks at the BTC E30 rate')
    btc_cells = [(int(rates[ev][f'era{i}_blocks']), rates[ev][f'era{i}']) for ev in ('E7', 'E30', 'F7', 'F30') for i in range(4)]
    arm(arm='B1.3', entry='B1.3', hyp='crash_tail_model-H8', family='F-CRASH', sim='calib', rule='c (coverage/calibration planted at the correct value)', source='2.8: calibration at its correct value',
        delta=0., unit='(calibrated)', btc_cells=btc_cells, trad_cells=[(120, .10)] * 16 + [(520, .25)] * 16, bar='slope [0.7,1.3] and obs/pred within +-25% in every BTC era x event (16 cells) and >= 80% of traditional decades',
        world='BTC eras 2014-17, 2018-21, 2022-23, 2024-01-11.. for E7/E30/F7/F30 as non-overlapping blocks at registry rates; 16 traditional decade cells x 2 events; predicted p lognormal (CV 0.5) and correct')
    for trig, ncl, per in (('drop3sd', 250, 1), ('oiflush', 12, 1)):
        for ev, p0 in (('E7', .06), ('E30', .12)):
            arm(arm=f'B1.4-{trig}-{ev}', entry='B1.4', hyp='crash_tail_model-H5', family='F-CRASH', sim='ratio', rule='c (two-sided ratio claim: 1/1.5)', source='2.8 rule c: ratio claim, 1/1.5 where the bar is a CI excluding 1',
                delta=1 / 1.5, unit='observed / Layer-0-predicted frequency', side='below', windows=[dict(clusters=ncl, per_cluster=per, p0=p0 * 1.5)], bar='ratio CI entirely below 1 (guard supported)',
                world=f'{ncl} date-clustered triggers ({"pooled traditional + BTC + alts 3-sigma drops" if trig == "drop3sd" else "BTC OI flushes 2020-09+"}), Layer-0 p = {p0} x 1.5 (sigma ratio after a drop), cluster bootstrap 200')
    # ---------------- B2 (F-CRASH)
    s1b = days('2020-09-01', '2023-06-30'); s2b = days('2023-07-01', '2025-12-08')
    for ev, H in (('F7', 7), ('F30', 30)):
        arm(arm=f'B2.1-{ev}', entry='B2.1', hyp='crash_tail_model-H4', flags=2, btc=[(int(s1b * .75 / H), rates[ev]['S2']), (int(s2b / H), rates[ev]['S2'])], btc_ci=True, calib=True, pooled_hurdle=3.8,
            bar='Delta log-score CI excl 0 and slope [0.7,1.3] in S1 and S2, pooled t >= 3.8 (seen)', seen=True, **common,
            world=f'S1 2020-09..2023-06 (flags inactive in the first year: 75% of its blocks), S2 2023-07..2025-12-08, {H}-day blocks, two flags (F1, F2), rate = registry S2 rate')
    for nm, d, sd, n in (('skew1m', -.105, .9, 46), ('skew3m', -.07, .7, 15)):
        arm(arm=f'B2.2-BTC-{nm}', entry='B2.2', hyp='derivatives_positioning-H12V', family='F-CRASH', sim='slope', rule='b', source='BIS WP 1087 Table 8 (OKEx): skew -0.21 (1m), -0.14 (3m); half',
            delta=d, unit='slope per SD of the standardized basis', n=n, sd=sd, holm_m=2, bar='same sign as the paper and p < 0.05 after Holm (2 skew arms)',
            world=f'{n} non-overlapping periods, basis AR(1) 0.5 standardized, realized skewness noise SD {sd} (a priori), Newey-West lag 3')
    for nm, d in (('ret1m', -.025), ('ret3m', -.07)):
        arm(arm=f'B2.2-BTC-{nm}', entry='B2.2', hyp='derivatives_positioning-H12V', family='F-CRASH', sim=None, rule='b', source='BIS WP 1087 Table 8 (OKEx): returns -0.05 (1m), -0.14 (3m); half', delta=d,
            unit='slope', bar='none: the return regressions cannot pass on their own (reported, counted in Holm with the failed filter)', label='cannot pass (report-only)', world='-')
    for nm in ('skew1m', 'skew3m'):
        arm(arm=f'B2.2-ETH-{nm}', entry='B2.2', hyp='derivatives_positioning-H12V', family='F-CRASH', sim=None, rule='b', source='note: ETH OKEx 1-month skew -0.14 (3m not given)', delta=-.07 if nm == 'skew1m' else None,
            unit='slope', bar='none: ETH is a kill-only sign check', label='kill-only check (no pass rule)', world='-')
    arm(arm='B2.3', entry='B2.3', hyp='onchain_valuation-H1', family='F-CRASH', sim='prob', rule='c', source='2.8 rule c: BSS 0.03 where the bar is only better', delta=.03, unit='Brier skill score',
        base=rates['DD30_90'], windows=[dict(n=S1n - 90, h=90), dict(n=S2n - 90, h=90)], p_bar=.05, stepm_m=21, bar='BSS > 0 vs base rate and price-only model, p < 0.05 after StepM/Holm, S1 and S2',
        world='non-overlapping 90-day windows (S1 32, S2 15), logistic world at the registry base rate of a 30% drawdown within 90 days')
    s1a = days('2018-08-17', '2021-12-31') - 30; s1b2 = days('2021-01-01', '2023-06-30') - 30; s2b2 = days('2023-07-01', '2025-12-08') - 30
    arm(arm='B2.4-A', entry='B2.4', hyp='sentiment_attention_news-H2', family='F-CRASH', sim='ratio', rule='c', source='2.8 rule c: ratio bar 1.5 -> 1 + 1.5 x 0.5', delta=1.75, unit='conditional probability ratio',
        side='above', bar=1.5, windows=[dict(clusters=5, per_cluster=6, p0=rates['DD15_30']), dict(clusters=4, per_cluster=6, p0=rates['DD15_30'])],
        bar_text='ratio >= 1.5 with CI excl 1 in S1 and S2', world='joint top-decile return and attention days (~2-3% of origins) in ~4-5 thirty-day clusters per window; 30-day block bootstrap')
    arm(arm='B2.4-B', entry='B2.4', hyp='sentiment_attention_news-H2', family='F-CRASH', sim='ratio', rule='c', source='2.8 rule c: ratio bar 1.5 -> 1.75', delta=1.75, unit='conditional probability ratio', side='above', bar=1.5,
        hurdle=3.8, seen=True, windows=[dict(clusters=4, per_cluster=6, p0=rates['DD15_30']), dict(clusters=4, per_cluster=6, p0=rates['DD15_30'])],
        bar_text='ratio >= 1.5 with CI excl 1 in S1 and S2, above the single-flag ratio, pooled log-ratio t >= 3.8 (seen)', world='as B2.4-A (S1 2021-01..2023-06, S2 2023-07..2025-12-08)')
    # ---------------- B8.4 tail (F-CRASH)
    arm(arm='B8.4-tail', entry='B8.4', hyp='books_crypto-H13V', family='F-CRASH', sim='ratio', rule='c', source='2.8 rule c: ratio bar 2 -> 2.5', delta=2.5, unit='tail ratio', side='above', bar=2., min_events=5, poisson=True,
        windows=[dict(clusters=4, per_cluster=4, p0=.05)], bar_text='ratio >= 2 with >= 5 events, cluster CI excl 1, exact Poisson bound when < 20 events',
        world='USDT discount > 1% days: ~16 days in ~4 clusters 2017-08..2025-12-08; base rate of a 7-day return < -15%: 5% (a priori)')
    # ---------------- B3 (F-SLEEVE, F-RISK)
    money = dict(sim='money', rule='c', source='2.8 rule c: risk claim, CVaR 5% 15% lower, mean restored', delta=.15, unit='CVaR 5% improvement (fraction)', engine=True)
    for g in ('G1', 'G2'):
        for mdl, dsrN in (('M0', DSR_N['F_SLEEVE']), ('Mstar', DSR_N['F_SLEEVE_M'])):
            arm(arm=f'B3.1-{g}-{mdl}', entry='B3.1', hyp='crash_tail_model-H6', family='F-SLEEVE', windows=_win(S1n, S2n), fam_m=16, v7z=True, dsr=dsrN, pbo=(16, S2n), s3=365, proposal=True,
                bar='CVaR p<0.05 & t>=3.8, MaxDD better, CAGR >= V7ns-1 and >= v7z, risk no worse than v7z or Calmar better, S1 and S2; SPA/StepM; PBO<0.25; DSR>=0.95; S3 sign', noise='gate',
                world='V7ns 85 USD cex0 returns + (v7z - V7ns) tracking noise, tail-scaled arm; v7z world = arm - 2 points/yr with independent noise', **money)
    arm(arm='B3.1-rangebid-report', entry='B3.1', hyp='venue_decision_integrated-H5 (merged)', family='F-SLEEVE', sim=None, rule='-', source='-', delta=None, unit='-', bar='none: reported (counted)', label='report-only (no pass rule)', world='-')
    for mdl, dsrN in (('M0', DSR_N['F_RISK']), ('Mstar', DSR_N['F_RISK_M'])):
        arm(arm=f'B3.2-{mdl}', entry='B3.2', hyp='crash_tail_model-H7', family='F-RISK', windows=_win(W_F1, S2n), fam_m=6, dsr=dsrN, pbo=(6, S2n), s3=365, precision=(.52, .05),
            bar='precision >= 0.48, CVaR p<0.05 & t>=3.8, MaxDD better, CAGR >= V7ns-1 in 2018-21 and S2; SPA/StepM F-RISK; PBO; DSR', noise='gate',
            world='as B3.1; Red days 5% of days with F30 precision 0.52 = expit(logit(0.33) + 2 x 0.4) (rule a)', **money)
    for sl in ('crashbuy', 'ladder'):
        for gt in ('A', 'B'):
            arm(arm=f'B3.3-{sl}-{gt}', entry='B3.3', hyp='tricks_lore-H4', family='F-SLEEVE', windows=_win(S1n, S2n), fam_m=16, fees2=True, maxdd_cut=.30, dsr=DSR_N['F_SLEEVE'], pbo=(16, S2n), s3=365, proposal=True,
                bar='excess >= ungated, MaxDD >= 30% smaller, account CVaR t>=3.8, at 0%+2bp and 0.25%, S1 and S2; SPA/StepM', noise='gate', world='as B3.1 (account level); the second fee level a rho-0.9 correlated world', **money)
    sw = ("the no-stop sleeve's own daily P&L (fraction of the sleeve; L.6 sims on Bitstamp minutes, 2014-01-02..2025-12-08, no minimum order, no B5.3 haircut), "
          "crash-buy and ladder (both must pass), at 0% + 2 bp and 0.25% on the same days; tracking noise = (v7z - V7ns) noise on the sleeve's active days, "
          "scaled to the B3.1 world's relative size SD(v7z - V7ns)/SD(V7ns), rho 0.9 across fee levels; lower tail scaled, mean restored; family gate, DSR and PBO on the sleeve's own d_t")
    for st in ('delayed_stop', 'cooldown', 'dd_stop'):
        arm(arm=f'B3.4-{st}', entry='B3.4', hyp='sizing_risk_drawdown-H6', family='F-SLEEVE', sim='sleeve', rule='c', source='2.8 rule c: 1.5 x the sized CVaR bar (20%) = 30%', delta=.30, unit='CVaR 5% cut (fraction)', engine=True,
            sleeves=['crashbuy', 'ladder'], fees=['f0', 'f25'], windows=_win(S1n, S2n), fam_m=16, cvar_cut=.20, pnl_ni=True, maxdd_better=False, cagr_ni=False, dsr=DSR_N['F_SLEEVE'], pbo=(16, S2n), s3=365, proposal=True,
            extra_gate=.10 if st == 'cooldown' else None, noise='gate',
            bar='CVaR cut >= 20% (p<0.05, t>=3.8), mean P&L non-inferior (one-sided 95% lower bound >= -10% |no-stop mean|), S1 and S2, both fees, crash-buy and ladder; SPA/StepM' + ('; runs only if the runs test p<0.10 (independence planted: 10%)' if st == 'cooldown' else ''),
            world=sw)
    # ---------------- B4 (F-RISK, F-SLEEVE, F-FALLBACK)
    arm(arm='B4.1-A', entry='B4.1', hyp='sizing_risk_drawdown-H1', family='F-RISK', windows=_win(S2n), fam_m=6, calmar_line=True, dsr=DSR_N['F_RISK'], pbo=(6, S2n), s3=365, label_apriori='descriptive-shadow (a priori, 2.12)',
        bar='S2 only: MaxDD & CVaR better at CAGR >= V7ns-1, Calmar above the fixed-fraction line; CVaR t>=3.8; SPA/StepM; DSR', noise='gate', world='as B3.1', **money)
    for a_ in ('B', 'C'):
        arm(arm=f'B4.1-{a_}', entry='B4.1', hyp='sizing_risk_drawdown-H1', family='F-RISK', windows=_win(W_F1, S2n), fam_m=6, calmar_line=True, dsr=DSR_N['F_RISK'], pbo=(6, S2n), s3=365,
            bar='2018-21 and S2: MaxDD & CVaR better at CAGR >= V7ns-1, Calmar above the fixed-fraction line; CVaR t>=3.8; SPA/StepM; DSR; PBO', noise='gate', world='as B3.1', **money)
    s1_42 = days('2016-01-01', '2021-12-31')
    arm(arm='B4.2-b', entry='B4.2', hyp='tricks_lore-H7', family='F-SLEEVE', sim=None, rule='-', source='-', delta=None, unit='-', bar='decision rule (firings and cost), no statistical test', label='decision rule (no test)', world='-')
    arm(arm='B4.2-e', entry='B4.2', hyp='tricks_lore-H7', family='F-SLEEVE', windows=_win(s1_42, S2n), fam_m=16, fees2=True, dsr=DSR_N['F_SLEEVE'], pbo=(16, S2n), s3=365, proposal=True, noise='gate',
        bar='the keep criterion (planted), SPA/StepM, account CVaR t>=3.8, both fees, S1 2016-21 and S2', world='as B3.1', **money)
    arm(arm='B4.2-off', entry='B4.2', hyp='tricks_lore-H7', family='F-SLEEVE', windows=_win(s1_42, S2n), fam_m=16, dsr=DSR_N['F_SLEEVE'], pbo=(16, S2n), s3=365, proposal=True, noise='gate',
        bar='account CVaR better without the sleeve (p<0.05, t>=3.8), MaxDD no worse, CAGR >= (b)-1, S1 and S2; F-SLEEVE gate', world='as B3.1', **money)
    arm(arm='B4.3', entry='B4.3', hyp='trend_momentum-H1', family='F-RISK', windows=_win(S1n, S2n), fam_m=6, fees2=True, maxdd_pts=8, dsr=DSR_N['F_RISK'], pbo=(15, S1n + S2n), s3=365, noise='gate',
        bar='MaxDD >= 8 points better (descriptive), CVaR p<0.05 & t>=3.8, CAGR >= V7ns-1, both fees, S1 and S2; SPA/StepM; blend-family PBO (15) < 0.25; DSR', world='as B3.1; blend-family PBO over 15 members on 2014-2025', **money)
    for a_ in ('PL', 'VWAP', 'PL+1y'):
        arm(arm=f'B4.4-{a_}', entry='B4.4', hyp='books_crypto-H11V', family='F-FALLBACK', sim='fallback', rule='c', source="2.8 rule c: 75% of C9b-Mayer's CAGR gap to C0 (2.7 points, core-shape gate) = 2.0 points/yr",
            delta=.75 * 2.7, unit='CAGR points a year over C9b-Mayer', gap=2.7, windows=_win(S1n, S2n), holm_m=2 if a_ != 'PL+1y' else 1, engine=True,
            bar='recovers >= 50% of the gap, t >= 3.8 on the mean daily log-return difference, Holm (PL, VWAP), DSR >= 0.95 (N 68), S1 and S2', world='daily return difference = delta/365 + (v7z - V7ns) tracking noise')
    # ---------------- B5 (F-EXEC)
    ev_fit, ev_held = 120, 12
    arm(arm='B5.1-policy', entry='B5.1', hyp='execution_small-H1', family='F-EXEC', sim='bp', rule='c', source='2.8 rule c: execution cost, 2 bp a trade', delta=2., unit='bp per trade (immediate cheaper)', sd_bp=60., margin=1.,
        windows=[dict(n=ev_fit, cond='ni_upper'), dict(n=ev_held, cond='point_le0')], label_apriori='descriptive-shadow (a priori, 2.12)',
        bar='immediate - h4 <= 0 with 90% CI upper <= +1 bp on pre-2025-07 events, point <= 0 held out', world='~120 pre-July-2025 and ~12 held-out core events; per-event shortfall difference SD 60 bp (a priori: half of 4-h BTC volatility for the non-fill leg), t(5) tails')
    for W in (5, 15, 60, 240):
        arm(arm=f'B5.1-Dnf-W{W}', entry='B5.1', hyp='execution_small-H9V (merged)', family='F-EXEC', sim='mae', rule='c', source='2.8 rule c: 1.5 x the 10% MAE bar', delta=.15, unit='MAE reduction', n=12, bar=.10, holm_m=4,
            label_apriori='descriptive-shadow (a priori, 2.12)', bar_text='MAE >= 10% lower on held-out events (Holm over 4)', world='~12 held-out non-fill events, abs errors t(4)')
    arm(arm='B5.2', entry='B5.2', hyp='execution_small-H2', family='F-EXEC', sim='ibs', rule='c', source='2.8 rule c: 1.5 x the 10% IBS bar', delta=.15, unit='IBS improvement over KM', ns=[273, 161], sd_rel=1., slope_sd=.3, bar=.10,
        bar_text='IBS >= 10% better (point) and slope in [0.8, 1.2] (point) in the fit and held-out windows', world='per-day relative IBS-gain noise SD 1.0, calibration slope noise 0.3 per 30 days (a priori)')
    arm(arm='B5.3', entry='B5.3', hyp='execution_small-H3', family='F-EXEC', sim='fillratio', rule='c', source='2.8 rule c: ratio bar 2 -> 2.5', delta=2.5, unit='fill-rate ratio (a)/(b)', days=434, per_day=240, pb=.15, bar=2.,
        bar_text='decision rule: (a)/(b) > 2 -> haircut', world='434 days x 240 synthetic orders, CEX.IO fill rate 15% with day effects')
    arm(arm='B5.4', entry='B5.4', hyp='microstructure_orderflow-H4', family='F-EXEC', sim='bp', rule='c', source='2.8 rule c: 1.5 x the 2 bp bar', delta=3., unit='bp signed drift at 1 h', sd_bp=60., bar=2.,
        windows=[dict(n=137, cond='mean_ge_ci')], bar_text='drift(1 h) >= 2 bp with CI excl 0 (decision rule of a descriptive entry)', world='~137 target-change events 2016-2025-12-08, 1-hour drift SD 60 bp (a priori), t(5)')
    for i, nm in enumerate(('fit', 'held')):
        pass
    for est in ('AR', 'CS'):
        arm(arm=f'B5.5-{est}', entry='B5.5', hyp='microstructure_orderflow-H6', family='F-EXEC', sim='spearman', rule='c', source='2.8 rule c: correlation bar 0.5 -> 0.75', delta=.75, unit='Spearman rho', ns=[273, 161], bar=.5,
            bar_text='rho >= 0.5 in the fit and held-out windows, overlapping slope CIs', world='bivariate normal at Spearman 0.75; equal slopes (planted)')
    for nm in ('guard', 'basis_window'):
        arm(arm=f'B5.6-{nm}', entry='B5.6', hyp='venue_counterparty_risk-H2', family='F-EXEC', sim='bp', rule='c', source='2.8 rule c: 1.5 x the 1 bp bar', delta=1.5, unit='bp per risk-adding trade', sd_bp=15., bar=1.,
            windows=[dict(n=30, cond='mean_ge_ci'), dict(n=8, cond='sign'), dict(n=30, cond='months')], per_month=3, label_apriori='descriptive-shadow (a priori, 2.12)',
            bar_text='mean >= 1 bp with CI excl 0, held-out same sign, no month worse than -5 bp', world='~30 pre-S3 risk-adding buys (8 held out), per-trade SD 15 bp (a priori)')
    # ---------------- B6 (F-SHORT)
    for a_ in ('S', 'Q'):
        arm(arm=f'B6.2-{a_}', entry='B6.2', hyp='volatility_regimes-H4', family='F-SHORT', windows=_win(days('2020-01-01', '2021-12-31'), S2n), fam_m=2, fees2=True, gain_kept=.9, maxdd_better=False, cagr_ni=False,
            dsr=None, s3=365, stress=730, noise='short', bar='worst 3-day loss >= 30% smaller (descriptive), >= 90% of the gain kept, account CVaR p<0.05 & t>=3.8, both costs, S1 2020-21 and S2, S3 sign, 2018-19 stress not reversed; SPA/StepM',
            world='V7ns returns + (V7 - V7ns)/2 tracking noise, tail-scaled arm', **money)
    # ---------------- B7 (F-VOL, F-DIST)
    fv = dict(family='F-VOL', sim='mean', rule='c', stepm_m=33, s3=365)
    for a_, seen in (('b', False), ('c', False), ('d', False), ('e', True), ('g', False), ('g2', False), ('k', False), ('h', False), ('i', False)):
        arm(arm=f'B7.1-{a_}', entry='B7.1', hyp='volatility_regimes-H1', delta=.045, unit='relative QLIKE gain vs har5_cal_bc', source='2.8 rule c: 1.5 x the 3% bar', sigma_rel=.62, gain_bar=.03, p_bar=.05,
            windows=_win(W_F1 - 7, S2n - 7), horizons=[1, 7], hurdle=3.8 if seen else None, second_venue=2900, seen=seen, proposal=True,
            bar='in the MCS while har5_cal_bc is not (approximated by DM p<0.05), QLIKE >= 3% better in S1 and S2 at 1 and 7 days, DM p<0.05 after StepM (33)' + ('; seen: DM t >= 3.8' if seen else '') + '; S3 sign; Binance same sign',
            world='distinct forecaster: sigma_rel 0.62', **fv)
    arm(arm='B7.1-j1', entry='B7.1', hyp='volatility_regimes-H1', family='F-VOL', sim=None, rule='c', source='-', delta=.045, unit='-', bar='none: j2 baseline only, cannot pass', label='cannot pass (report-only)', world='-')
    arm(arm='B7.1-j2', entry='B7.1', hyp='volatility_regimes-H1', delta=.045, unit='relative QLIKE gain', source='2.8 rule c: 1.5 x the 3% bar', sigma_rel=.62, gain_bar=.03, p_bar=.05,
        windows=_win(days('2020-09-01', '2021-12-31') - 7, S2n - 7), horizons=[1, 7], second_venue=2000, proposal=True,
        bar='as B7.1 from 2020-09, and beats j1 (planted at the reference)', world='GBM vs reference: sigma_rel 0.62', **fv)
    fd = dict(family='F-DIST', stepm_m=28)
    for a_ in ('t', 'evt', 'evt_hmm', 'cqr', 'qgbm'):
        arm(arm=f'B7.2-{a_}', entry='B7.2', hyp='volatility_regimes-H3', sim='cov', rule='c (coverage planted correct; tick loss: 3% lower where the bar is only lower)', source='2.8 rule c', delta=.03, unit='relative tick-loss gain',
            windows=_win(W_F1, S2n), exceed=[(.01, .005, .02, 1), (.01, .005, .02, 1), (.025, .0125, .0375, 1), (.025, .0125, .0375, 1), (.01, .005, .02, 5), (.01, .005, .02, 5), (.025, .0125, .0375, 5), (.025, .0125, .0375, 5)],
            loss_delta=True, sigma_rel=.62 * q_tick, n_bench=2, proposal=True, bar='Kupiec & Christoffersen p>0.05 both tails, 99% and 97.5%, 1 and 5 days, exceedance-rate 90% CI inside the margins, lower tick loss than both benchmarks (StepM), S1 and S2',
            world=f'exceedances Bernoulli at nominal; tick-loss differential sigma_rel 0.62 x {q_tick:.3f} (the 1%-tick / QLIKE noise ratio of the benchmark pair)', **fd)
    for src in ('mag_1d', 'mag_7d', 'mag_1d_cal'):
        for m in ('isotonic', 'platt'):
            h = 7 if src == 'mag_7d' else 1
            arm(arm=f'B7.3-{src}-{m}', entry='B7.3', hyp='forecast_science-H1', sim='prob', rule='c', source='2.8 rule c: BSS 0.03 where the bar is only better', delta=.03, unit='Brier skill vs climatology', base=.5,
                windows=[dict(n=days('2016-01-01', '2021-12-31') - 730, h=h), dict(n=S2n, h=h)], p_bar=.05, extra_prob=.9, proposal=True,
                bar='BSS > 0 with DM p<0.05 in S1 and S2; recalibrated MCB inside the 90% band (P = 0.9 under calibration) and DSC not lower by > 5%', world='logistic world, base 0.5, non-overlapping h-day blocks', **fd)
    for a_ in ('b', 'c', 'd', 'e', 'f', 'g', 'h'):
        arm(arm=f'B7.4-{a_}', entry='B7.4', hyp='forecast_science-H2', sim='cov', rule='c', source='2.8 rule c: 3% lower CRPS where the bar is only better', delta=.03, unit='relative CRPS gain vs (a)',
            windows=_win(W_F1, S2n), tercile_cov=[(.8, .02, 3), (.8, .02, 3)], loss_delta=True, sigma_rel=.62 * q_crps, n_bench=1,
            bar='in the MCS while (a) is not, DM p<0.05 vs (a) in S1 and S2, 80% coverage within +-2 points in each tercile (1 and 7 days), StepM', world=f'coverage Bernoulli at 80%; CRPS differential sigma_rel 0.62 x {q_crps:.3f} (CRPS / QLIKE noise ratio)', **fd)
    arm(arm='B7.4-iii', entry='B7.4', hyp='forecast_science-H3 (merged)', sim='cov', rule='c (non-inferiority at no change; better than the median member at 3%)', source='2.8', delta=.03, unit='relative CRPS gain vs the median member',
        windows=_win(S2n), loss_delta=True, sigma_rel=.62 * q_crps, n_bench=1, ni_extra=.31 * q_crps,
        bar='non-inferior to the best member (95% upper bound <= 1%, planted at no change) and better than the median member (DM p<0.05) in S2', world=f'CRPS differential vs the median member sigma_rel 0.62 x {q_crps:.3f}; vs the best member 0.31 x {q_crps:.3f} at no change', **fd)
    for a_ in ('ii', 'iv', 'v'):
        arm(arm=f'B7.4-{a_}', entry='B7.4', hyp='forecast_science-H3 (merged)', family='F-DIST', sim=None, rule='-', source='-', delta=None, unit='-', bar='none: graded prediction / no pass rule of its own',
            label='report-only (no pass rule)', world='-')
    for hz, n_ in (('1h', 35000), ('4h', 8760)):
        arm(arm=f'B7.5-{hz}', entry='B7.5', hyp='forecast_science-H4', sim='cov', rule='c (independence and coverage planted correct; IS non-inferior at no change)', source='2.8', delta=0., unit='(correct)',
            windows=[dict(n=n_), dict(n=n_)], band=True, loss_delta=True, sigma_rel=.62 * q_is, ni_margin=.01, n_bench=1, proposal=True,
            bar='P(miss|miss) <= 22% (90% upper <= 25%), LR_ind p>0.05, coverage 90% CI in [78%, 82%], IS not worse than R53 by > 1%, both windows', world=f'misses Bernoulli 20%; IS differential sigma_rel 0.62 x {q_is:.3f} (IS / QLIKE noise ratio) at no change', **fd)
    arm(arm='B7.5-1d', entry='B7.5', hyp='forecast_science-H4', sim='cov', rule='c (independence and coverage planted correct; IS non-inferior at no change)', source='2.8', delta=0., unit='(correct)',
        windows=_win(W_F1, S2n), band=True, loss_delta=True, sigma_rel=.62 * q_is, ni_margin=.01, n_bench=1, proposal=True,
        bar='as the 1-h band, daily', world='as above, daily', **fd)
    arm(arm='B7.5-daily-hl', entry='B7.5', hyp='ml_forecasting-H5/H11V (merged)', sim='cov', rule='c', source='2.8 rule c: 3% lower interval score', delta=.03, unit='relative IS gain',
        windows=_win(W_F1, S2n), loss_delta=True, sigma_rel=.62 * q_is, n_bench=2, yearly_cov=True, proposal=True,
        bar='IS better than both benchmarks (DM p<0.05) in both halves, coverage error <= 2 points every year', world=f'IS differential sigma_rel 0.62 x {q_is:.3f}; yearly coverage Bernoulli at 80%', **fd)
    for a_ in ('allhz', 'logistic'):
        arm(arm=f'B7.6-{a_}', entry='B7.6', hyp='forecast_science-H6', sim='prob', rule='c', source='2.8 rule c: BSS 0.03 where the bar is only better', delta=.03, unit='Brier skill', base=.5,
            windows=[dict(n=W_F1 * 2, h=1), dict(n=S2n * 2, h=1)], p_bar=.05, extra_prob=.9 * (.9 if a_ == 'allhz' else 1.), holm_m=3 if a_ == 'allhz' else 1,
            bar='BSS > 0 vs all three benchmarks (DM p<0.05) in S1 and S2, MCB inside the band' if a_ == 'allhz' else 'Brier lower than the allhz levels (DM p<0.05), MCB inside the band, S1 and S2',
            world='logistic world; touch outcomes ~2 independent per day across offsets and horizons', **fd)
    # ---------------- B8 (F-VOL)
    ad = dict(family='F-VOL', sim='mean', rule='c', stepm_m=33, sigma_rel=.31)
    w81 = [dict(n=days('2018-01-01', '2022-09-30')), dict(n=days('2022-10-01', '2025-12-08') - 1), dict(n=days('2021-03-01', '2025-12-08') - 1, stepm=False)]
    for a_, seen in (('txtfr', True), ('exflow', False), ('adract', False), ('hash', False), ('fee', False)):
        arm(arm=f'B8.1-{a_}', entry='B8.1', hyp='onchain_valuation-H13V', delta=.03, unit='relative QLIKE gain', source='2.8 rule c: 3% lower loss where the bar is only DM p<0.05', p_bar=.05, holm_m=5, windows=w81,
            hurdle=3.8 if seen else None, seen=seen, s3=166, bar='DM p<0.05 at 1 day after Holm (5) in 2016-2022-09, 2022-10..2025-12-08 and 2021-03..2025-12-08; StepM' + ('; seen: DM t>=3.8' if seen else ''),
            world='add-on: sigma_rel 0.31', **ad)
    for a_ in ('cpi', 'fomc', 'fomc_next'):
        arm(arm=f'B8.2-{a_}', entry='B8.2', hyp='seasonality_calendar-H4', delta=.03, unit='relative QLIKE gain', source='2.8 rule c: 3% lower loss', p_bar=.05, holm_m=3, windows=_win(W_F1 - 1, S2n - 1), s3=365,
            bar='p < 0.05/3 with the same sign in S1 and S2 (must hold in S2); StepM', world='add-on: sigma_rel 0.31', **ad)
    arm(arm='B8.2-guard', entry='B8.2', hyp='seasonality_calendar-H4', family='F-SLEEVE', sim='sleeve', rule='c', source='2.8 rule c: risk claim, CVaR 5% 15% lower, mean restored', delta=.15, unit='CVaR 5% improvement (fraction)', engine=True,
        sleeves=['harvest'], fees=['f0'], windows=_win(W_F1, S2n), fam_m=16, pnl_ni=True, maxdd_better=True, cagr_ni=False, dsr=DSR_N['F_SLEEVE'], pbo=(16, S2n), s3=365, proposal=True, noise='gate',
        gated_by=['B8.2-cpi', 'B8.2-fomc', 'B8.2-fomc_next'], bar='runs only if a dummy passes; sleeve CVaR lower (p<0.05, t>=3.8), MaxDD lower, P&L lost <= 10% (one-sided 95% lower bound, 2.8 margins); F-SLEEVE gate',
        world=("the ungated range-harvest sleeve's own daily return (frozen harvest arithmetic on the engine's 5-minute bars, 1,000 USD budget, fixed 10 USD minimum, 0% fee, "
               "2018-01-01..2025-12-08); tracking noise = (v7z - V7ns) noise on its active days at the B3.1 world's relative size; lower tail scaled, mean restored"))
    arm(arm='B8.3-holiday', entry='B8.3', hyp='seasonality_calendar-H16V', delta=.03, unit='relative QLIKE gain', source='2.8 rule c', p_bar=.05, holm_m=2,
        windows=[dict(n=days('2021-11-01', '2025-12-08') - 1), dict(n=days('2018-01-01', '2021-10-31'), stepm=False)], t_min=1.645, bar='beats 95% of 1,000 pseudo-holidays (~ one-sided 5%), DM p<0.05/2 post-2021-11 and same sign before; StepM', world='add-on', **ad)
    arm(arm='B8.3-dst', entry='B8.3', hyp='seasonality_calendar-H16V', delta=.03, unit='relative QLIKE gain (hourly)', source='2.8 rule c', p_bar=.05, holm_m=2,
        windows=[dict(n=days('2021-11-01', '2025-12-08') * 24 // 24), dict(n=days('2018-01-01', '2021-10-31'), stepm=False)], t_min=1.645, bar='as holiday, hourly clock', world='add-on, hourly (effective daily blocks)', **ad)
    for a_ in ('premium', 'discount'):
        arm(arm=f'B8.4-{a_}', entry='B8.4', hyp='books_crypto-H13V', delta=.03, unit='relative QLIKE gain', source='2.8 rule c: 1.5 x the 2% bar', gain_bar=.02, p_bar=.05, holm_m=2,
            windows=_win(730, 1096, days('2023-01-01', '2025-12-08') - 1), two_of_three=True, bar='QLIKE gain >= 2% with p<0.05 after Holm in >= 2 of 3 sub-periods; StepM', world='add-on', **ad)
    for hz in ('1h', '6h'):
        arm(arm=f'B8.4-intraday-{hz}', entry='B8.4', hyp='books_crypto-H13V', delta=.03, unit='relative QLIKE gain', source='2.8 rule c: 3% lower loss', p_bar=.05, holm_m=2,
            windows=[dict(n=days('2017-08-17', '2021-12-31')), dict(n=S2n, stepm=False)], bar='p<0.05 after Holm (2 horizons), same sign 2017-21 and 2022-25, not explained by the 2024-01-11 placebo', world='add-on, daily-equivalent effective sample', **ad)
    # ---------------- B9 (F-VOL)
    arm(arm='B9.1-s1-logloss', entry='B9.1', hyp='microstructure_orderflow-H11V', delta=.015, unit='relative log-loss gain', source='2.8 rule c: 1.5 x the 1% bar', gain_bar=.01, p_bar=.05, holm_m=2,
        windows=[dict(n=730), dict(n=days('2020-01-01', '2025-12-08'))], proposal=True, bar='log-loss gain >= 1% and DM p<0.05 (Holm 2), same sign in both halves; StepM', world='add-on', **ad)
    arm(arm='B9.1-s1-qlike', entry='B9.1', hyp='microstructure_orderflow-H11V', delta=.03, unit='relative QLIKE gain', source='2.8 rule c: 1.5 x the 2% bar', gain_bar=.02, p_bar=.05, holm_m=2,
        windows=[dict(n=730), dict(n=days('2020-01-01', '2025-12-08'))], proposal=True, bar='QLIKE gain >= 2% and DM p<0.05 (Holm 2), same sign in both halves; StepM', world='add-on', **ad)
    arm(arm='B9.1-s2', entry='B9.1', hyp='microstructure_orderflow-H11V', delta=.03, unit='relative loss gain', source='2.8 rule c: 3% lower loss', p_bar=.05, windows=[dict(n=730), dict(n=days('2020-01-01', '2025-12-08'))],
        after=['B9.1-s1-logloss', 'B9.1-s1-qlike'], proposal=True, bar='only after a stage-1 pass: one block test DM p<0.05; StepM', world='add-on', **ad)
    arm(arm='B9.2-linear', entry='B9.2', hyp='sentiment_attention_news-H1', delta=.03, unit='relative QLIKE gain', source='2.8 rule c: 1.5 x the 2% bar', gain_bar=.02, t_min=2., windows=_win(W_F1 - 7, S2n - 7), horizons=[1, 7],
        bar='DM t >= 2 in S1 and S2 with QLIKE gain >= 2%; StepM', world='add-on', **ad)
    arm(arm='B9.2-gbm', entry='B9.2', hyp='sentiment_attention_news-H12V (merged)', delta=.03, unit='relative QLIKE gain (vs GBM without and vs HAR)', source='2.8 rule c: 3% lower loss', t_min=2.,
        windows=_win(W_F1 - 7, S2n - 7, W_F1 - 7, S2n - 7), horizons=[1, 7], bar='DM t >= 2 against both the GBM without attention and the HAR in S1 and S2 (1 and 7 days); StepM', world='GBM add-on (sigma_rel 0.31) against two benchmarks', **ad)
    arm(arm='B9.3-1', entry='B9.3', hyp='forward_data_plan-H2', delta=.045, unit='relative QLIKE (and IS) gain', source='2.8 rule c: 1.5 x the 3% bar', gain_bar=.03, hurdle=3.8, seen=True,
        windows=[dict(n=days('2021-03-24', '2023-12-31')), dict(n=days('2024-01-01', '2025-12-08') - 1), dict(n=days('2021-03-24', '2023-12-31'), stepm=False), dict(n=days('2024-01-01', '2025-12-08') - 1, stepm=False)],
        bar='QLIKE gain >= 3% with HLN DM t >= 3.8 (seen) in both DVOL windows, and interval-score gain >= 3%', world='add-on; QLIKE and IS as two draws per window', **ad)
    arm(arm='B9.3-2', entry='B9.3', hyp='forward_data_plan-H2', delta=.03, unit='relative QLIKE gain', source='2.8 rule c: 1.5 x the 2% bar', gain_bar=.02, p_bar=.05, windows=[dict(n=120), dict(n=433)],
        label_apriori='descriptive-shadow (a priori, 2.12)', bar='QLIKE gain >= 2% with DM p<0.05 (BVOL from 2024-06)', world='add-on', **ad)
    arm(arm='B9.3-3', entry='B9.3', hyp='forward_data_plan-H2', delta=.03, unit='relative CRPS / IS gain (7-day blocks)', source='2.8 rule c: 3% lower loss', p_bar=.05, sigma_rel=.62 * max(q_is, q_crps),
        windows=[dict(n=(days('2021-03-24', '2023-12-31') // 7) * 7, h=7), dict(n=(days('2024-01-01', '2025-12-08') // 7) * 7, h=7)], two_bench=True,
        bar='beats HAR-FHS and DVOL-FHS (DM p<0.05) over non-overlapping 7-day blocks', world=f'distinct forecaster sigma_rel 0.62 x {max(q_is, q_crps):.3f} (the larger of the IS and CRPS ratios)', **{k: v for k, v in ad.items() if k != 'sigma_rel'})
    # ---------------- B10 (F-MULTI)
    for a_, bm in (('D', 'BTC R5'), ('V', 'V7ns')):
        arm(arm=f'B10.2-{a_}', entry='B10.2', hyp='multi_asset-H1V', family='F-MULTI', windows=_win(days('2018-07-01', '2021-12-31'), S2n), fam_m=3, fees2=True, maxdd_pts=3, dsr=DSR_N['F_MULTI'], s3=365, noise='multi',
            bar=f'MaxDD >= 3 points better (descriptive), CVaR p<0.05 & t>=3.8, CAGR >= {bm}-1, both fees, S1 2018-07..2021-12 and S2; SPA/StepM F-MULTI', world='V7ns returns + (V7 - V7ns) tracking noise', **money)
    arm(arm='B10.3', entry='B10.3', hyp='multi_asset-H2V', family='F-MULTI', windows=_win(days('2019-01-01', '2021-12-31'), S2n, days('2019-01-01', '2021-12-31'), S2n), fam_m=3, fees2=True, dsr=DSR_N['F_MULTI'], s3=365, noise='multi',
        sub_nonneg=2, bar='both universes: Calmar >= V7ns+0.2 and MaxDD no worse (descriptive), CVaR p<0.05 & t>=3.8, S1 and S2, both fees, not negative in the 2022 and 2025 subperiods; SPA/StepM',
        world='two universes as two correlated windows each; subperiods planted at no change', **money)
    return ARMS

# small fixes for arms with special logic
def _arm_power(A, delta, worlds, seed):
    f = SIM[A['sim']]; rng = np.random.default_rng(seed); ok = 0
    for w in range(worlds):
        if A.get('two_of_three'):
            k = 0
            for W in A['windows']:
                B = dict(A, windows=[W]); k += f(B, delta, rng)
            r = k >= 2
        else:
            r = f(A, delta, rng)
            if r and A.get('extra_gate') is not None: r = rng.random() < A['extra_gate']
            if r and A.get('sub_nonneg'): r = all(rng.random() < .5 for _ in range(A['sub_nonneg']))
            if r and A.get('ni_extra'):     # B7.4 (iii): non-inferiority to the best member at no change, margin 1%, S2
                n = A['windows'][0]['n']; e = _std_draw('qlike_diff', n, rng); d = A['ni_extra'] * e
                r = (-(d.mean()) + 1.645 * d.std(ddof=1) / np.sqrt(n)) <= .01
        ok += bool(r)
    return ok / worlds

def nonrejection_rows(seed=lib.SEED0 + 1100, worlds=2000):
    rng = np.random.default_rng(seed); rows = []
    # B7.2: Kupiec and Christoffersen against a doubled exceedance rate (2% at 99%, 5% at 97.5%), 1-day, S2 length
    for lv, p0, p1 in (('99%', .01, .02), ('97.5%', .025, .05)):
        for test in ('kupiec', 'christoffersen_cc'):
            rej = 0
            for _ in range(worlds):
                h = (rng.random(W_S2) < p1).astype(int)
                rej += (LS._kupiec(h, p0)['p'] < .05) if test == 'kupiec' else (LS._christoffersen(h, p0)['p_cc'] < .05)
            rows.append(dict(kind='nonrejection', arm=f'B7.2-{test}-{lv}', entry='B7.2', family='F-DIST', misspecification=f'exceedance rate {p1:.1%} instead of {p0:.1%} (S2, 1 day)', power_at_misspec=rej / worlds))
    # B7.5: LR_ind against P(miss after miss) = 30% (80% bands: unconditional miss 20%)
    for hz, n in (('1h', 35000), ('4h', 8760), ('1d', W_S2)):
        rej = 0
        for _ in range(worlds if n < 20000 else 300):
            m = np.zeros(n, int); m[0] = rng.random() < .2; p01 = (.2 - .2 * .3) / .8
            u = rng.random(n)
            for t in range(1, n): m[t] = u[t] < (.3 if m[t - 1] else p01)
            rej += LS._christoffersen(m, .2)['p_ind'] < .05
        rows.append(dict(kind='nonrejection', arm=f'B7.5-LRind-{hz}', entry='B7.5', family='F-DIST', misspecification='P(miss after miss) = 30% (80% band)', power_at_misspec=rej / (worlds if n < 20000 else 300)))
    return rows

def run_power(worlds=1000, engine_worlds=200, mde_grid=(.25, .5, .75, 1., 1.5, 2., 3., 5.), mde_worlds=150, mde_worlds_engine=60, log=print):
    rows = []; P = {}
    for i, A in enumerate(ARMS):
        t0 = time.time(); base = dict(kind='arm', arm=A['arm'], entry=A['entry'], hyp=A.get('hyp'), family=A['family'], rule=A.get('rule'), source=A.get('source'), delta_star=A.get('delta'),
                                     unit=A.get('unit'), bar=A.get('bar_text') or A.get('bar'), world=A.get('world'), seen=bool(A.get('seen')), proposal=bool(A.get('proposal')))
        if A.get('sim') is None:
            base.update(power_at_delta=np.nan, power_at_bar=np.nan, mde80=np.nan, worlds=0, label=A.get('label'))
            rows.append(base); continue
        W = engine_worlds if A.get('engine') else worlds; seed = _spec_seed(A)
        def _dep(q):
            if A.get('after'): q *= float(np.prod([P.get(a, 0.) for a in A['after']]))
            if A.get('gated_by'): q *= 1 - np.prod([1 - P.get(a, 0.) for a in A['gated_by']])
            return q
        p = _dep(_arm_power(A, A['delta'], W, seed))
        P[A['arm']] = p
        extra = dict(mc_se=round(float(np.sqrt(max(p * (1 - p), 0.) / W)), 4))
        if A['sim'] in MONEY_SIMS:      # reference only (D-L14): the same worlds with the tracking noise at half and at zero size
            extra['power_noise_half'] = round(_dep(_arm_power(dict(A, noise_scale=.5), A['delta'], W, seed)), 4)
            extra['power_noise_zero'] = round(_dep(_arm_power(dict(A, noise_scale=0.), A['delta'], W, seed)), 4)
        if A['sim'] == 'sleeve' and len(A['sleeves']) > 1:     # reference only: each sleeve alone
            extra['power_detail'] = json.dumps({s_: round(_dep(_arm_power(dict(A, sleeves=[s_]), A['delta'], W, seed)), 4) for s_ in A['sleeves']})
        # power at the bar (reference only)
        bar_eff = A.get('bar_effect', _bar_effect(A))
        pb = _arm_power(A, bar_eff, max(100, W // 4), seed + 7) if bar_eff is not None else np.nan
        # MDE80
        mw = mde_worlds_engine if A.get('engine') else mde_worlds; grid = []
        below = A.get('sim') == 'ratio' and A.get('side') == 'below'
        for g in ((.95, .9, .85, .8, 2 / 3, .6, .5, .4, .3) if below else (mde_grid if A.get('delta') else ())):
            grid.append((g, _arm_power(A, g if below else A['delta'] * g, mw, seed + 13 + int(g * 100))))
            if not below and grid[-1][1] >= .8 and g >= 1.: break
        mde = np.nan
        if below:
            for (g0, p0), (g1, p1) in zip(grid[:-1], grid[1:]):
                if p0 < .8 <= p1: mde = g0 + (g1 - g0) * (.8 - p0) / max(p1 - p0, 1e-9); break
            grid = []
        for (g0, p0), (g1, p1) in zip(grid[:-1], grid[1:]):
            if p0 < .8 <= p1: mde = (g0 + (g1 - g0) * (.8 - p0) / max(p1 - p0, 1e-9)) * A['delta']; break
        if np.isnan(mde) and grid and grid[0][1] >= .8: mde = grid[0][0] * A['delta']
        lab = A.get('label_apriori')
        if lab is None: lab = 'powered' if p >= .5 else 'descriptive-shadow'
        if A.get('delta') is not None and bar_eff is not None and A['delta'] is not None and abs(A['delta']) <= abs(bar_eff) and A['rule'] == 'b': lab = 'descriptive-shadow (delta* not above the bar)'
        base.update(power_at_delta=round(p, 4), power_at_bar=round(pb, 4) if pb == pb else np.nan, mde80=mde, mde_grid=json.dumps([(g, round(q, 3)) for g, q in grid]), worlds=W, label=lab, **extra)
        rows.append(base); log(f"{A['arm']:28s} power {p:.3f} (se {extra['mc_se']:.3f}) bar {pb if pb == pb else float('nan'):.3f} mde80 {mde:.4g} [{lab}] {extra.get('power_noise_half', '')} {extra.get('power_noise_zero', '')} {extra.get('power_detail', '')} {time.time() - t0:.1f}s")
    rows += nonrejection_rows()
    return pd.DataFrame(rows)

_DESCR = ('arm', 'entry', 'hyp', 'rule', 'source', 'unit', 'bar', 'bar_text', 'world', 'seen', 'proposal', 'label', 'label_apriori', 'after', 'gated_by')
def _spec_seed(A):
    """common random numbers: arms whose simulated worlds and pass rules are identical get the same draws (and the same power)"""
    spec = json.dumps({k: v for k, v in A.items() if k not in _DESCR}, sort_keys=True, default=str)
    return lib.SEED0 + int(hashlib.sha256(spec.encode()).hexdigest()[:8], 16) % 10 ** 6

def _bar_effect(A):
    """the effect size at the arm's own pass bar (power there is for reference only)"""
    s = A['sim']
    if s == 'mean': return A.get('gain_bar') if A.get('gain_bar') is not None else 0.
    if s in ('money', 'sleeve'): return A.get('cvar_cut') or 0.
    if s == 'fallback': return .5 * A['gap']
    if s == 'crash': return 0.
    if s == 'prob': return 1e-9
    if s == 'ratio': return A['bar'] if A['side'] == 'above' else 1.
    if s == 'slope': return 0.
    if s == 'spearman': return A['bar']
    if s == 'bp': return A.get('bar', 0.) if A['windows'][0]['cond'] == 'mean_ge_ci' else 0.
    if s in ('mae', 'ibs', 'fillratio'): return A['bar']
    if s == 'cov': return 0.
    if s == 'calib': return None
    return None
