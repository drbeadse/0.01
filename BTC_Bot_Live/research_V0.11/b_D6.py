"""research_V0.11 batch D6 (PREREG.md section 20): forward-test machinery B.

Entries: D6.1 methodology-H4 (+ merged volatility_regimes-H9: variance reduction), D6.2 methodology-H5 (StepM vs Holm), D6.3 methodology-H9
(contamination discount of the old vault), D6.4 methodology-H10 (calibration of this program's own error rates), D6.5
continuous_learning-H10V (+ merged -H1: harm CUSUM, replicated first), D6.6 continuous_learning-H11V (+ merged -H2: detector calibration).

Worlds (section 19 preamble, shared by D5 and D6): stationary bootstrap of the daily candidate-minus-V7ns series published before this
PREREG (v7z, v7q and V7 against V7ns, 85 USD, cex0, as rebuilt by lib in batch L; 2014-01-01..2025-12-08), demeaned on their active
(non-zero) days as D5 did (D-D5 convention; the structural zero days, when family and V7ns hold the same position, stay 0); the 143 loop
rules of goal_research/self_loop (rebuilt here with lib, D6.2); lib.synthetic() series at the pre-set cross-series correlations
{0.3, 0.6, 0.9}. No outcome of any B batch is used, and S3 is not read (every input is cut at 2025-12-08), so no vault_open trial.

Everything below was fixed before the registered run (2.13); every choice the PREREG text leaves open is listed here and in RESULTS_D6.md
under Deviations / interpretations:

D6.1 (variance reduction). The "pass" is D5's promotion test as D5 chose it (out/D5/D5_choices.json): the group-sequential test on the 26
  28-day looks of a 730-day box with Lan-DeMets OBF spending in the t-based form ('tLD', alpha 0.05) on the fixed-b (Bartlett, b = 0.1)
  t statistic, without futility and without the calendar floor (they act on all arms alike and only censor days to pass). Arms:
  raw = the paired difference x_t; (a) x_t / sigma-hat_t with the HAR sigma-hat of 2.5 (lib.sigma_hat: EWMA before the switch date,
  har5_cal_bc after; the forecast for day t made at the end of day t-1); (b) the intercept of x_t on the same-day BTC return R_t (engine
  close), its fixed-b t from the intercept's influence function; (c) the sigma-hat-standardized paired difference of (a) on placebo pairs
  (V7ns reconstructed as exposure x BTC return against the same with each exposure change delayed one day with probability 1/2, as D5's
  A/A): its false-positive rate. Each arm is run on its own null (raw: x demeaned on active days; (a): x / sigma-hat demeaned on active
  days, times sigma-hat; (b): x minus the full-sample OLS intercept on every day) plus the same planted edge: constant-mean (mu on active
  days, scaled by 1/p_active as D5) and constant-Sharpe (mu_t proportional to sigma-hat_t, same mean), at annual IR 1, 2, 3 of the raw
  series (section 19). Equal false pass: each arm's boundaries are scaled by one constant so that its false pass in its own null world
  equals the raw test's false pass in that world. Decision (per arm a, b): (i) as-designed false pass <= 0.0543 (the 5% Monte Carlo band
  of D5) in the three published-pair nulls and on the placebo pairs, and (ii) in each of the 6 primary cells (3 pairs x 2 edge types) at
  IR 2 the median days to pass at equal false pass <= 0.9 x the raw test's (median over all paths, a path without a pass counts as never;
  if the raw median is not reached at IR 2 the cell uses IR 3; a cell where neither is reached fails). Arm (c) has the bar "placebo false
  pass <= 0.0543" and inherits (a)'s days. 10,000 paths per world; common random numbers across arms.
D6.2 (StepM vs Holm). The 143 rules of goal_research/self_loop/scripts/e2_loop.py (candidates, positions, excess_matrix ported below) on
  lib's engine daily close, as a 25% satellite against lib's V7ns (1,000 USD, cex0; the loop used vol_core's V7ns at cex0), 2 bp per unit
  turnover, 2014-01-01..2025-12-08, demeaned on active days. 200 seeds; each seed draws one joint stationary bootstrap of the 143 x T matrix
  (Politis-White block of the cross-sectional mean, floor 10) and a random 10% (14 rules) planted at IR 0.5 and, separately, at IR 1.0
  (same 14 rules; mu = IR x the rule's SD / sqrt(365) on active days, scaled 1/p_active); the unplanted world is run too. StepM =
  lib.stepm's procedure (5,000 draws, its block rule) in a vectorized form checked against lib.stepm; Holm, BH and BY at 5% on the same
  marginal bootstrap p-values. FWER = P(any false rejection), the largest over the null, IR 0.5 and IR 1.0 configurations; power = the
  share of planted rules rejected, pooled over IR 0.5 and 1.0. Decision: StepM FWER <= 5% and power >= 1.2 x Holm's -> StepM stays
  primary; otherwise Holm becomes primary in every family (automatic). D6.4 uses the primary that D6.2 selects.
D6.3 (contamination discount). Openings and test counts as listed in the PREREG: 9.9.24 28, V0.03 2 (the two R3 lot tests whose window
  includes the vault year; its 56 frame cells had 0 proposals alive in the vault), V0.05 30 + 7, V0.06 4 + 7, plus "the three earlier
  uncounted openings at their recorded counts". app/trials.py's docstring and research_V0.06/RESULTS.md identify those three as 9.9.24,
  V0.03 and V0.05 (counted later in BACKFILL); the literal reading (they are added again: K = 145) is primary because it is the larger,
  conservative discount; the de-duplicated reading (K = 78) and K = 300 are printed beside it. Null years: lib.synthetic() of each
  published pair (365 days, the pre-set correlations 0.3/0.6/0.9 across the K tests of a year), 10,000 years each. Statistics per test:
  annualized SR (mean/SD x sqrt 365), iid t and Newey-West (lag 10) t; the best (largest) over the K tests. Output: the null 95th
  percentile of the best annualized SR and t; the primary discount is the largest over the 3 pairs x 3 correlations.
D6.4 (program error rates). The 124 arms of out/power.csv in their 9 families, with their S1/S2 sample sizes and horizons from
  out/L/spans_by_arm.csv (fallbacks for arms not listed there, written in ARM_FALLBACK). Each family's arms are k lib.synthetic() series at
  the world's correlation (0.3/0.6/0.9 in rotation) from a published pair (v7z/v7q/V7 in rotation; the downside-semivariance differential
  d_t for the money families, the return difference x_t for the others), MA(h) for horizons h > 1, an S3 year of 365 days; families are
  independent (the conservative direction for a program FWER). 50 null and 50 planted worlds (worlds 1-25 of the planted set at IR 0.5,
  26-50 at IR 1.0, on 10% of the arms of F-VOL 3, F-DIST 3, F-SLEEVE 2, F-RISK 1, chosen among the arms that can pass). Gate stack per arm:
  in every window its pass names, the family test rejects (StepM over the family's StepM members, or Holm when D6.2 makes Holm primary;
  Holm over the Holm members of 2.8: B1.4, B2.2, B2.4, B5.3, B5.5, B8.4's tail arm; each at the family FWER) with t > 0, the SPA gate for
  F-RISK, F-SLEEVE, F-SHORT, F-MULTI, t >= 3.8 for money claims (F-RISK, F-SLEEVE, F-SHORT, F-MULTI, F-FALLBACK) and seen arms; DSR >= 0.95
  for the money families (S2 series, N of 2.9 as lib_power.DSR_N, var_sr the measured cross-arm variance floored at 1/n); PBO < 0.25 for
  F-SLEEVE and F-RISK on S2 (16 blocks) and PBO < 0.5 for the horse races B7.1, B7.2 and B7.4 (b-h); the S3 kill (S3 mean > 0). Arms
  labelled cannot pass, kill-only, report-only or decision rule are family members that never pass. Tighter gate (D6.4 (i)-(iii)) on the
  same worlds and statistics: t >= 3.8 for every member, family FWER 1% (StepM or Holm, and the Holm members), SPA p < 0.05. Metrics:
  FWER = max(P(any pass | null world), P(any false pass | planted world)); FDR = max(FDR in null worlds (= its FWER), mean V / max(R, 1)
  in planted worlds); power = share of planted arms passing. Decision: FDR <= 10% and FWER <= 5% -> verdicts stand; otherwise the tighter
  gate applies to every family, and if its FDR is still above 10% every pass is labelled descriptive-only.
D6.5 (harm CUSUM). Worlds: the three published pairs, stationary bootstrap with mean block 10 days (as the entry says), demeaned on active
  days; iid N(0, 1) as a reference. PYS replica = cusumActMgr (chindhanai/GSoC2017 R/cusumActMgr.R, read as text from the methodology
  verification download): log excess replaced by the daily difference x_t (the worlds bootstrap the difference); IR_t = x_t / sigma_{t-1};
  muEst (winsorized at 4 sigma, lambda 0.10) and sigmaEst (lambda_in 0.10 when sigma/4 < |x - mu| < 4 sigma, lambda_out 0.20 otherwise);
  initial mean = mean of the first 11, initial sigma = 1.25 x median |x| of the first 6; Lindley recursion with the restart rule; good IR
  0, bad IR -2 (the harm level of continuous_learning-H1), reference at their midpoint (-1 a year); threshold h recalibrated by stationary
  bootstrap (separate calibration draws of the same series) to ARL0 = 5 years (renewal estimate: days / alarms). Note's design: plain
  EWMA sigma (lambda 0.94 of 2.5, the same initial sigma), reference IR -2 itself, threshold from Siegmund's approximation for ARL0 = 1,825
  days on unit-variance increments (the note's own S1 method), restart at 0. sigma floored at 1e-12 (a structural zero day gives IR = 0).
  Harm planted from day 1 at IR -2, -3, -5 (on active days, scaled 1/p_active). ARL0 on 2,000 paths x 7,300 days, delays on 10,000 paths
  x 3,650 days. Decision: both arms' realized ARL0 within [0.7, 1.5] x 1,825 in every published world -> the arm with the lower median
  delay at IR -3 (pooled over the three worlds) is proposed (shadow, owner approval, 2.12). Secondary (reported only): PYS calibrated on
  the S1 part and run on the S2 part.
D6.6 (detector calibration). Streams: V7ns excess over hold, daily and hourly, 2014-01-01..2025-12-08, built as (e - 1) x r with e the
  V7ns exposure in force (end of the previous day) and r the BTC return of the day (engine close) or hour (Bitstamp minute closes); raw
  = x; sigma-hat-standardized = x / (|e - 1| x HAR sigma-hat) (the forecast SD of the excess; hourly: the day's HAR sigma-hat / sqrt 24;
  0 when e = 1). Stationary bootstrap of the (x, z) rows (Politis-White block of x, floor 10); daily 2,000 paths x 7,300 days, hourly
  200 paths x 87,600 hours (the design runs have the same shape). Detectors: ADWIN (delta 0.002, clock 32, min window 5, grace 10) and Page-Hinkley (delta 0.005, lambda 50, alpha 0.9999,
  two-sided, min 30; and alpha = 1 as the H11V variant) in lib_stats' forms (vectorized here and checked against them); DDM (warm start
  30, 2/3 sigma) exactly as river's source (n > warm_start; lib_stats.DDM starts at n >= 30, a one-step difference reported) on the
  binary stream "a large loss": raw x < -SD(x) (a fixed threshold), standardized z < -1. Design ARL0 = the detector's ARL0 on i.i.d.
  N(0, 1) input (the unit scale of the river defaults, as in the note's S2) for ADWIN and PH, on i.i.d. Bernoulli at the stream's own
  error rate for DDM (secondary: i.i.d. Gaussian at each stream's own SD). Realized ARL0 = observations / alarms on the bootstrap paths
  (detectors keep running after an alarm, as river's do). Decision: for the daily and the hourly stream, standardized ratios in [0.7, 1.5]
  for all three detectors and raw ratios outside the band for at least 2 of 3 -> the standardization proposal (shadow, owner, 2.12).
  A ratio with no alarm in both the design and the realized runs is "not estimable" and is not inside the band.

Seeds: SEED0 + 600 + k for D6.k (SeedSequence([seed, world, chunk]) inside). Parallelism: at most 2 worker processes.
Ported code: the D5 helpers (sb_idx, fixed-b statistics; b_D5.py), the loop rules (goal_research/self_loop/scripts/e2_loop.py), the PYS
recursion (cusumActMgr.R), river's DDM (river/drift/binary/ddm.py as downloaded for the methodology verification).

Fix round after the adversarial verification (2026-12-16; the text above is left as it was fixed before the run; RESULTS_D6.md
'Verification log' and D-D6-13 to D-D6-16 list the changes):
(1) D-D6-13. The exposure in force on day t is exposure[t] of the frozen engine (the day's rebalance trades at its first 5-minute bar and
  exposure[t] is written at the day's last bar; D5's A/A used the same, lag 0, corr(exposure_t x R_t, V7ns r_t) = 0.9925). The main run
  and the D-D6-11 rerun used exposure[t-1] ('e_prev', corr 0.966), which mis-specified D6.1's placebo pairs (every D6.1 arm in the
  placebo world) and D6.6's V7ns excess streams. published() now gives 'e_force' (lag EXPO_LAG = 0); every D6.1 and D6.6 arm was rerun
  as a counted variant trial (2.9, 2.14). The pair worlds of D6.1 and the entries D6.2-D6.5 do not use the exposure.
(2) D-D6-16. Arm (c)'s decision is the placebo false-pass bar AND (a)'s days condition, as written above ("inherits (a)'s days"); the
  report code had applied the false-pass part only.
(3) D-D6-14. One convention for "<= 5%" across D6: the Monte Carlo point estimate against the nominal 5% (BAR5), the PREREG's literal text
  and volatility_regimes-H9's "<= the nominal 5%"; D6.1's pre-run band 0.0543 (BAND5) is printed beside it.
(4) D-D6-15. D6.1's "every one of the 6 primary cells" reading is listed as an interpretation; the pooled-cell result is printed beside it,
  for information only."""
import os, sys
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'): os.environ.setdefault(_v, '1')
sys.dont_write_bytecode = True
import json, time, math, itertools, multiprocessing as mp
import numpy as np, pandas as pd
from scipy import stats as sst
from scipy.optimize import brentq
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib
import lib_stats as LS

OUTD = os.path.join(lib.OUT, 'D6')
SEEDS = {k: lib.SEED0 + 600 + i for i, k in enumerate(('D6.0', 'D6.1', 'D6.2', 'D6.3', 'D6.4', 'D6.5', 'D6.6'))}
S_START, S_END = lib.T('2014-01-01'), lib.T('2025-12-08')
EQ_TOL = 1e-9
R_RUNS = 10_000
CHUNK = 2_500
T_BOX = 730
LOOKS26 = np.arange(28, 729, 28)
BAND5 = 0.05 + 1.96 * np.sqrt(.05 * .95 / R_RUNS)          # 0.0543, the upper Monte Carlo band of 5% (D5)
BAR5 = 0.05                                                 # D-D6-14: one convention across D6, the point estimate against the nominal 5%
EXPO_LAG = 0                                                # D-D6-13: exposure[t] is the exposure in force on day t (the first runs used 1)
ENTRY = {'D6.1': 'methodology-H4', 'D6.2': 'methodology-H5', 'D6.3': 'methodology-H9', 'D6.4': 'methodology-H10',
         'D6.5': 'continuous_learning-H10V', 'D6.6': 'continuous_learning-H11V'}
# counted arms (2.9: deterministic entries are registered one per entry, more where arms are listed)
ARMS = {'D6.1': ('a vol-scaled', 'b beta-adjusted', 'c sigma-standardized placebo'), 'D6.2': ('StepM vs Holm',), 'D6.3': ('discount',),
        'D6.4': ('gate as written', 'tighter gate'), 'D6.5': ('PYS replica', 'note design'),
        'D6.6': ('ADWIN raw', 'ADWIN std', 'PH raw', 'PH std', 'DDM raw', 'DDM std', 'PH no-forgetting raw', 'PH no-forgetting std')}

# =====================================================================================================================================
# 0. shared helpers (ported from b_D5.py)
# =====================================================================================================================================
def active_demean(x):
    x = np.asarray(x, float).copy(); a = x != 0
    if a.any(): x[a] -= x.sum() / a.sum()
    return x

def sb_idx(n_paths, T, N, mean_block, rng):
    """stationary bootstrap (Politis-Romano) index matrix (n_paths, T) into a source of length N, geometric blocks, circular wrap"""
    p = 1. / max(mean_block, 1.)
    start = rng.integers(0, N, size=(n_paths, T)); new = rng.random((n_paths, T)) < p; new[:, 0] = True
    pos = np.arange(T)[None, :]
    last = np.maximum.accumulate(np.where(new, pos, 0), axis=1)
    return (np.take_along_axis(start, last, 1) + pos - last) % N

def first_true(B, none):
    a = B.any(1); return np.where(a, B.argmax(1), none)

_W = {}
def w_fb(n, b=.1):
    k = (n, b)
    if k not in _W:
        M = max(b * n, 1.); kk = np.arange(1, n, dtype=float); _W[k] = np.clip(1 - kk / M, 0, None)
    return _W[k]

def acov(xc):
    n = xc.shape[1]; nfft = 1 << int(np.ceil(np.log2(2 * n)))
    F = np.fft.rfft(xc, nfft, axis=1)
    return np.fft.irfft(F * np.conj(F), nfft, axis=1)[:, :n] / n

def lrv_fb(xc):
    """fixed-b (Bartlett, b = 0.1) long-run variance of already-centred rows (lib_stats.lrv's formula)"""
    n = xc.shape[1]; g0 = (xc * xc).sum(1) / n
    if n < 2: return g0
    return g0 + 2 * acov(xc)[:, 1:n] @ w_fb(n)

REL_V = 1e-12          # D-D6-11: a window whose long-run variance is below 1e-12 x its mean square is degenerate (e.g. a constant
                       # series): its t is 0, not a ratio of floating-point dust (the first D6.1 run gave arm (b) t values near 1e15 there)

def t_mean_fb(X, n):
    xn = X[:, :n]; m = xn.mean(1); v = lrv_fb(xn - m[:, None]); ms = (xn * xn).mean(1)
    with np.errstate(divide='ignore', invalid='ignore'):
        t = np.where((v > 1e-300) & (v > REL_V * ms), m / np.sqrt(np.maximum(v, 1e-300) / n), 0.)
    return t

def t_icept_fb(X, R, n):
    """fixed-b t of the OLS intercept of x on [1, R] over the first n days (influence function e_t (E R^2 - Rbar R_t) / var R)"""
    x = X[:, :n]; r = R[:, :n]
    mx = x.mean(1); mr = r.mean(1); mr2 = (r * r).mean(1); vr = mr2 - mr * mr
    cxr = (x * r).mean(1) - mx * mr
    with np.errstate(divide='ignore', invalid='ignore'):
        beta = np.where(vr > 0, cxr / vr, 0.)
    alpha = mx - beta * mr
    e = x - alpha[:, None] - beta[:, None] * r
    with np.errstate(divide='ignore', invalid='ignore'):
        psi = e * (mr2[:, None] - mr[:, None] * r) / np.where(vr > 0, vr, np.inf)[:, None]
    psi = psi - psi.mean(1)[:, None]
    v = lrv_fb(psi); ms = (x * x).mean(1)
    with np.errstate(divide='ignore', invalid='ignore'):
        t = np.where((v > 1e-300) & (v > REL_V * ms), alpha / np.sqrt(np.maximum(v, 1e-300) / n), 0.)
    return t

def d5_bounds():
    d = json.load(open(os.path.join(lib.OUT, 'D5', 'D5_choices.json')))
    b = np.array(d['boundaries_t_scale']['0.05'], float); looks = np.array(d['looks_days'])
    assert d['boundary_method'] == 'tLD' and np.array_equal(looks, LOOKS26)
    return b, d

# =====================================================================================================================================
# 1. published series and the inputs derived from them
# =====================================================================================================================================
def published(key):
    import lib_engine as E
    def ret(nm, cap=85.): return E.bench(nm, cap, 'cex0')['days'].value.pct_change().loc[S_START:S_END]
    r = {nm: ret(nm) for nm in ('V7ns', 'v7z', 'v7q', 'V7')}
    idx = r['V7ns'].index
    out = dict(index=idx, pairs={})
    for nm in ('v7z', 'v7q', 'V7'):
        ra, rb = r[nm].reindex(idx).values, r['V7ns'].values
        x = ra - rb; eq = np.abs(x) < EQ_TOL; x[eq] = 0.
        d = np.minimum(rb, 0) ** 2 - np.minimum(ra, 0) ** 2; d[eq] = 0.
        out['pairs'][nm] = dict(x=x, d=d)
    close = lib.daily_close('engine')
    out['R'] = close.pct_change().reindex(idx).values
    sig, sw = lib.sigma_hat(close=close, key=key)
    out['sig'] = sig.shift(1).reindex(idx).values                # sigma-hat for day t, made at the end of day t-1
    out['switch'] = str(sw.date())
    b = E.bench('V7ns', 85., 'cex0')['days']
    e = b.exposure.loc[:S_END]
    out['e_force'] = e.shift(EXPO_LAG).reindex(idx).values       # exposure in force on day t (D-D6-13: lag 0, as D5)
    out['e_prev'] = e.shift(1).reindex(idx).values               # the first runs' mis-aligned exposure (exposure[t-1]); kept for the record
    out['v7ns_r'] = r['V7ns'].values                             # engine V7ns daily return (the alignment check of D-D6-13)
    out['close'] = close.loc[:S_END]
    return out

def alignment_check(pub):
    """corr(exposure x R, engine V7ns return) at the alignment in use and at lag 1 (D-D6-13); inputs only, no outcome"""
    out = {}
    for nm in ('e_force', 'e_prev'):
        e = pub[nm]; m = np.isfinite(e) & np.isfinite(pub['R']) & np.isfinite(pub['v7ns_r'])
        out[nm] = float(np.corrcoef(e[m] * pub['R'][m], pub['v7ns_r'][m])[0, 1])
    return out

def placebo_pairs(e_force, R, n_draws, seed):
    """A/A placebo of D5 (methodology-H16V): V7ns reconstructed as exposure x BTC return against the same with each exposure change delayed
    by one day with probability 1/2; returns (n_draws, T) placebo differences, each demeaned on its active days. e_force = the exposure in
    force on day t (D-D6-13)"""
    rng = np.random.default_rng(seed); e = np.nan_to_num(e_force); R = np.nan_to_num(R)
    chg = np.r_[False, np.abs(np.diff(e)) > 1e-9]; out = np.empty((n_draws, len(e)))
    for i in range(n_draws):
        dl = chg & (rng.random(len(e)) < .5); e2 = np.where(dl, np.r_[e[0], e[:-1]], e)
        x = e2 * R - e * R; x[np.abs(x) < EQ_TOL] = 0.; out[i] = active_demean(x)
    return out, float(chg.mean())

# =====================================================================================================================================
# 2. D6.1 variance reduction
# =====================================================================================================================================
def d61_bases(x, sig, R):
    """per arm: its own centred null base (see the module docstring)"""
    act = x != 0
    base_raw = active_demean(x)
    y = np.where(act, x / sig, 0.); base_a = active_demean(y) * sig
    A = np.c_[np.ones(len(x)), R]; coef = np.linalg.lstsq(A, x, rcond=None)[0]
    base_b = x - coef[0]
    return dict(raw=base_raw, a=base_a, b=base_b), act, dict(alpha_full=float(coef[0]), beta_full=float(coef[1]))

def d61_world(task):
    """one D6.1 world: all arms x configurations on common bootstrap paths; returns per arm and config the (paths, 26) t at the looks"""
    name, P = task['name'], task['P']; wid = task['wid']
    bases, act, sig, R = P['bases'], P['act'], P['sig'], P['R']
    N = len(sig); res = {}
    sd = P['sd']
    if task['planted']:
        pact = max(act.mean(), 1e-12)
        shp = np.where(act, sig / sig[act].mean(), 0.)                                 # constant-Sharpe profile (mean 1 on active days)
    configs = [('null', None, 0)] + [(f'{ed}{ir}', ed, ir) for ed in ('CM', 'CS') for ir in (1, 2, 3)] if task['planted'] else [('null', None, 0)]
    for ch in range(R_RUNS // CHUNK):
        rng = np.random.default_rng(np.random.SeedSequence([SEEDS['D6.1'], wid, ch]))
        if task['kind'] == 'placebo':
            pl = P['placebo']; which = rng.integers(0, len(pl), CHUNK); idx = sb_idx(CHUNK, T_BOX, N, P['block'], rng)
        else:
            idx = sb_idx(CHUNK, T_BOX, N, P['block'], rng)
        S = sig[idx]; RR = R[idx]; A = act[idx] if task['kind'] != 'placebo' else None
        for arm in ('raw', 'a', 'b'):
            if task['kind'] == 'placebo':
                X0 = P['placebo_bases'][arm][which[:, None], idx]
            else:
                X0 = bases[arm][idx]
            for cfg, ed, ir in configs:
                if ed is None: X = X0
                else:
                    mu = ir * sd / np.sqrt(365.)
                    X = X0 + (mu / pact) * (A if ed == 'CM' else shp[idx])
                if arm == 'a': Y = X / S
                T26 = np.empty((CHUNK, len(LOOKS26)), np.float32)
                for j, n in enumerate(LOOKS26):
                    if arm == 'b': T26[:, j] = t_icept_fb(X, RR, int(n))
                    else: T26[:, j] = t_mean_fb(Y if arm == 'a' else X, int(n))
                res.setdefault((arm, cfg), []).append(T26)
    return name, {k: np.concatenate(v) for k, v in res.items()}

def days_to_pass(T26, bnd, c=1.):
    k = first_true(T26 >= (c * bnd)[None, :], len(LOOKS26))
    return np.where(k < len(LOOKS26), LOOKS26[np.minimum(k, len(LOOKS26) - 1)], np.inf)

def med_days(d): return float(np.median(d))            # inf if fewer than half pass

def calib_c(T26_null, bnd, fp_target):
    """the constant c so that P(any look with t >= c b) on the null paths equals fp_target (empirical quantile of max t/b)"""
    mr = np.max(T26_null / bnd[None, :], 1)
    if fp_target <= 0: return float(mr.max() + 1e-9)
    return float(np.quantile(mr, 1 - fp_target))

# =====================================================================================================================================
# 3. D6.2 StepM vs Holm on the 143 loop rules
# =====================================================================================================================================
W_SAT = .25; LOOP_COST = .0002

def loop_candidates():
    """port of goal_research/self_loop/scripts/e2_loop.py::candidates (143 long-only daily rules)"""
    C = []
    for n in (10, 20, 30, 50, 75, 100, 150, 200, 250, 300): C.append(('sma', (n,)))
    for n in (5, 10, 20, 30, 60, 90, 120, 180, 250, 365): C.append(('tsmom', (n,)))
    for f in (5, 10, 20, 30, 50):
        for s in (50, 100, 150, 200, 300):
            if f < s: C.append(('dual', (f, s)))
    for ne in (10, 20, 40, 55, 100):
        for nx in (5, 10, 20, 40):
            if nx < ne: C.append(('donch', (ne, nx)))
    for tg in (.3, .5, .7, .9):
        for n in (10, 20, 40, 60): C.append(('vol', (tg, n)))
    for d in (5, 10, 15, 20, 30):
        for k in (5, 10, 20):
            for h in (5, 10, 20, 40): C.append(('dip', (d, k, h)))
    for n in (50, 100, 200):
        for tg in (.5, .7, .9): C.append(('trendvol', (n, tg)))
    return C

def loop_positions(px_full, tpl, p):
    """port of e2_loop.py::positions (position decided at the close of day t)"""
    c = px_full.astype(float); lr = np.log(c).diff()
    if tpl == 'sma': pos = (c > c.rolling(p[0]).mean()).astype(float)
    elif tpl == 'tsmom': pos = (c > c.shift(p[0])).astype(float)
    elif tpl == 'dual': pos = (c.rolling(p[0]).mean() > c.rolling(p[1]).mean()).astype(float)
    elif tpl == 'donch':
        hi = c.shift(1).rolling(p[0]).max(); lo = c.shift(1).rolling(p[1]).min(); st = 0.; out = []
        for a, h_, l_ in zip(c.values, hi.values, lo.values):
            if st == 0 and h_ == h_ and a > h_: st = 1.
            elif st == 1 and l_ == l_ and a < l_: st = 0.
            out.append(st)
        pos = pd.Series(out, index=c.index)
    elif tpl == 'vol':
        rv = lr.rolling(p[1]).std() * math.sqrt(365); pos = (p[0] / rv).clip(upper=1.)
    elif tpl == 'dip':
        d, k, h = p; ent = (c <= (1 - d / 100.) * c.rolling(k).max()).astype(float)
        pos = (ent.rolling(h, min_periods=1).max() > 0).astype(float)
    elif tpl == 'trendvol':
        rv = lr.rolling(20).std() * math.sqrt(365); pos = (c > c.rolling(p[0]).mean()).astype(float) * (p[1] / rv).clip(upper=1.)
    return pos.fillna(0.)

def loop_excess(close, v7ns_r, idx):
    """port of e2_loop.py::excess_matrix at cost Z (2 bp per unit turnover): E[t, i] = 0.25 x (rule return - V7ns return)"""
    C = loop_candidates(); r = close.pct_change().reindex(idx).fillna(0.).values
    E = np.zeros((len(idx), len(C)))
    for i, (tpl, p) in enumerate(C):
        pos = loop_positions(close, tpl, p).reindex(idx).values
        pp = np.concatenate([[0.], pos[:-1]]); turn = np.abs(np.diff(np.concatenate([[0.], pp])))
        rr = pp * r - LOOP_COST * turn
        E[:, i] = W_SAT * (rr - v7ns_r)
    return E, C

def counts_matrix(idx, T):
    B = idx.shape[0]; flat = (np.arange(B)[:, None] * T + idx).ravel()
    return np.bincount(flat, minlength=B * T).reshape(B, T).astype(np.float64)

def fast_joint(D, block, B, seed):
    """lib_stats.stepm / spa's joint bootstrap of member means (NaN off a member's span), vectorized: same indices (sb_indices with the
    same seed), means of the resampled rows by count-matrix products"""
    idx = LS.sb_indices(D.shape[0], B, block, seed=seed)
    C = counts_matrix(idx, D.shape[0]); fin = np.isfinite(D)
    if fin.all():
        return (C @ D) / D.shape[0]
    sums = C @ np.where(fin, D, 0.); cnt = C @ fin.astype(np.float64)
    with np.errstate(invalid='ignore', divide='ignore'):
        Mb = sums / cnt
    Mb[cnt == 0] = np.nan
    return Mb

def block_rowmean(D, floor=10):
    rm = np.nanmean(D, 1); rm = rm[np.isfinite(rm)]
    return LS.block_of(rm, floor)

def fast_stepm(D, B=5000, seed=0, mean_block=None, Mb=None):
    """lib_stats.stepm (Romano-Wolf studentized step-down) with the vectorized joint bootstrap; also the marginal bootstrap p-values"""
    D = np.asarray(D, float)
    with np.errstate(invalid='ignore'):
        m = np.nanmean(D, 0)
    if mean_block is None: mean_block = block_rowmean(D)
    if Mb is None: Mb = fast_joint(D, mean_block, B, seed)
    with np.errstate(invalid='ignore', divide='ignore'):
        se = np.nanstd(Mb, 0, ddof=1); t = m / se; Z = (Mb - m) / se
    order = np.argsort(-t)
    Zs = Z[:, order]
    with np.errstate(invalid='ignore'):
        suf = np.fmax.accumulate(Zs[:, ::-1], axis=1)[:, ::-1]           # suffix nanmax (NaN only if the whole suffix is NaN)
    padj = np.empty(len(t)); run = 0.
    for r, k in enumerate(order):
        with np.errstate(invalid='ignore'):
            pk = float(np.mean(suf[:, r] >= t[k]))
        run = max(run, pk); padj[k] = run
    with np.errstate(invalid='ignore'):
        pmarg = np.array([float(np.mean(Z[:, k] >= t[k])) for k in range(len(t))])
    return dict(mean=m, se=se, t=t, p_adj=padj, p_marg=pmarg, block=mean_block, Mb=Mb)

def fast_spa(D, B=5000, seed=0, mean_block=None, Mb=None):
    """lib_stats.spa (Hansen consistent p) with the vectorized joint bootstrap"""
    D = np.asarray(D, float); n = np.sum(np.isfinite(D), 0)
    with np.errstate(invalid='ignore'):
        m = np.nanmean(D, 0)
    if mean_block is None: mean_block = block_rowmean(D)
    if Mb is None: Mb = fast_joint(D, mean_block, B, seed)
    om = np.sqrt(n) * np.nanstd(Mb, 0, ddof=1); om = np.where(om > 0, om, np.inf)
    Tspa = max(float(np.nanmax(np.sqrt(n) * m / om)) if np.isfinite(np.sqrt(n) * m / om).any() else 0., 0.)
    thr = -np.sqrt(2 * np.log(np.log(np.maximum(n, 3))))
    gc = np.where(np.sqrt(n) * m / om <= thr, m, 0.)
    Zc = np.sqrt(n) * (Mb - m + gc) / om
    Tb = np.maximum(np.max(Zc, 1), 0.)
    with np.errstate(invalid='ignore'):
        p = float(np.mean(Tb > Tspa))
    return dict(T=Tspa, p=p, block=mean_block)

def holm_adj(p): return LS.holm(p) if len(p) else np.array([])
def bh_adj(p): return LS.bh(p) if len(p) else np.array([])
def by_adj(p):
    if not len(p): return np.array([])
    c = float(np.sum(1. / np.arange(1, len(p) + 1))); return np.minimum(LS.bh(p) * c, 1.)

SHARED = {}                # large read-only inputs set before the worker pool forks (not pickled into every task)

def d62_seed(task):
    """one seed of D6.2: one world draw, three configurations (null, IR 0.5, IR 1.0), StepM / Holm / BH / BY at 5%"""
    s, P = task['seed'], (task.get('P') or SHARED['P62'])
    E0, act, sd, pact = P['E0'], P['act'], P['sd'], P['pact']
    T, K = E0.shape
    rng = np.random.default_rng(np.random.SeedSequence([SEEDS['D6.2'], s]))
    idx = sb_idx(1, T, T, P['block_world'], rng)[0]
    Wd = E0[idx]; A = act[idx]
    plant = np.sort(rng.choice(K, P['n_plant'], replace=False))
    out = dict(seed=s, plant=plant.tolist())
    for ir in (0., .5, 1.):
        D = Wd.copy()
        if ir > 0:
            mu = ir * sd[plant] / np.sqrt(365.) / pact[plant]
            D[:, plant] += A[:, plant] * mu[None, :]
        r = fast_stepm(D, B=5000, seed=int(SEEDS['D6.2'] * 10 + s))
        true = np.zeros(K, bool)
        if ir > 0: true[plant] = True
        rej = dict(stepm=r['p_adj'] < .05, holm=holm_adj(r['p_marg']) < .05, bh=bh_adj(r['p_marg']) < .05, by=by_adj(r['p_marg']) < .05,
                   naive=r['p_marg'] < .05)
        out[ir] = {k: dict(V=int((v & ~true).sum()), S=int((v & true).sum()), R=int(v.sum())) for k, v in rej.items()}
        out[ir]['block'] = float(r['block'])
    return out

# =====================================================================================================================================
# 4. D6.3 contamination discount of the old vault
# =====================================================================================================================================
OPENINGS_PRIMARY = [('9.9.24', 28), ('V0.03', 2), ('V0.05', 37), ('V0.06', 11), ('9.9.24 (uncounted, as recorded)', 28),
                    ('V0.03 (uncounted, as recorded)', 2), ('V0.05 (uncounted, as recorded)', 37)]
K_PRIMARY = sum(k for _, k in OPENINGS_PRIMARY)          # 145
K_DEDUP = 28 + 2 + 37 + 11                                # 78
K_LIST = (K_DEDUP, K_PRIMARY, 300)
K_MAX = max(K_LIST)

def synth_fast(base, n, k, rho, block, rng):
    """lib.synthetic's construction (standardized base, stationary bootstrap with geometric blocks of mean `block`, circular wrap, k series
    sqrt(rho) z_common + sqrt(1 - rho) z_i, rescaled to the base SD, demeaned base) with the draws vectorized (sb_idx); the same
    distribution as lib.synthetic, a different random stream (D-D6-9)"""
    x = np.asarray(base, float); sd = x.std(); z = (x - x.mean()) / sd
    I = sb_idx(k + 1, n, len(z), block, rng); Z = z[I]
    return (np.sqrt(rho) * Z[0][None, :] + np.sqrt(1 - rho) * Z[1:]) * sd

def d63_world(task):
    base, block, rho, wid = task['base'], task['block'], task['rho'], task['wid']
    n_runs = task['runs']; out = {K: dict(sr=np.empty(n_runs), t=np.empty(n_runs), tnw=np.empty(n_runs)) for K in K_LIST}
    seeds = np.random.SeedSequence([SEEDS['D6.3'], wid]).generate_state(n_runs, dtype=np.uint32)
    L = 10; wts = 1 - np.arange(1, L + 1) / (L + 1)
    for i in range(n_runs):
        Y = synth_fast(base, 365, K_MAX, rho, block, np.random.default_rng(int(seeds[i])))
        m = Y.mean(1); sd = Y.std(1, ddof=1); n = Y.shape[1]
        with np.errstate(divide='ignore', invalid='ignore'):
            sr = np.where(sd > 0, m / sd * np.sqrt(365.), 0.); t = np.where(sd > 0, m / (sd / np.sqrt(n)), 0.)
        Yc = Y - m[:, None]; g0 = (Yc * Yc).sum(1) / n; v = g0.copy()
        for k in range(1, L + 1): v += 2 * wts[k - 1] * (Yc[:, :-k] * Yc[:, k:]).sum(1) / n
        with np.errstate(divide='ignore', invalid='ignore'):
            tnw = np.where(v > 0, m / np.sqrt(v / n), 0.)
        for K in K_LIST:
            out[K]['sr'][i] = sr[:K].max(); out[K]['t'][i] = t[:K].max(); out[K]['tnw'][i] = tnw[:K].max()
    return task['name'], out

# =====================================================================================================================================
# 5. D6.4 program error rates
# =====================================================================================================================================
MONEY = ('F-RISK', 'F-SLEEVE', 'F-SHORT', 'F-MULTI', 'F-FALLBACK')
SPA_FAM = ('F-RISK', 'F-SLEEVE', 'F-SHORT', 'F-MULTI')
HOLM_ENTRIES = ('B1.4', 'B2.2', 'B2.4', 'B5.3', 'B5.5')
NOPASS_LABELS = ('cannot pass (report-only)', 'kill-only check (no pass rule)', 'report-only (no pass rule)', 'decision rule (no test)')
PLANT_FAM = {'F-VOL': 3, 'F-DIST': 3, 'F-SLEEVE': 2, 'F-RISK': 1}
RACES = {'B7.1': lambda a: a.startswith('B7.1-'), 'B7.2': lambda a: a.startswith('B7.2-'),
         'B7.4': lambda a: a in ('B7.4-b', 'B7.4-c', 'B7.4-d', 'B7.4-e', 'B7.4-f', 'B7.4-g', 'B7.4-h')}
# spans for arms that out/L/spans_by_arm.csv does not list: (window, n, h); a single window means the pass names that window only
ARM_FALLBACK = {
    'B1.1-F3F4': [(0, 2922, 30), (1, 1438, 30)], 'B1.1-F4b': [(0, 2922, 30), (1, 1438, 30)], 'B1.2-bottom': [(0, 2922, 30), (1, 1438, 30)],
    'B1.2-top': [(0, 2922, 30), (1, 1438, 30)], 'B1.3': [(0, 2922, 30), (1, 1438, 30)],
    'B2.1-F7': [(0, 1033, 7), (1, 892, 7)], 'B2.1-F30': [(0, 1033, 30), (1, 892, 30)],
    'B2.2-BTC-skew1m': [(1, 46, 1)], 'B2.2-BTC-skew3m': [(1, 15, 1)], 'B2.2-BTC-ret1m': [(1, 46, 1)], 'B2.2-BTC-ret3m': [(1, 15, 1)],
    'B2.2-ETH-skew1m': [(1, 46, 1)], 'B2.2-ETH-skew3m': [(1, 15, 1)],
    'B3.1-rangebid-report': [(0, 2922, 1), (1, 1438, 1)], 'B4.2-b': [(0, 2192, 1), (1, 1438, 1)],
    'B5.1-Dnf-W5': [(0, 120, 1), (1, 12, 1)], 'B5.1-Dnf-W15': [(0, 120, 1), (1, 12, 1)], 'B5.1-Dnf-W60': [(0, 120, 1), (1, 12, 1)],
    'B5.1-Dnf-W240': [(0, 120, 1), (1, 12, 1)], 'B5.2': [(0, 120, 1), (1, 12, 1)], 'B5.3': [(0, 120, 1), (1, 12, 1)],
    'B5.5-AR': [(0, 274, 1), (1, 161, 1)], 'B5.5-CS': [(0, 274, 1), (1, 161, 1)],
    'B7.1-j1': [(0, 1454, 1), (1, 1431, 1)], 'B7.4-ii': [(0, 1461, 1), (1, 1438, 1)], 'B7.4-iv': [(0, 1461, 1), (1, 1438, 1)],
    'B7.4-v': [(0, 1461, 1), (1, 1438, 1)]}
EVENT_N = 200          # an arm with fewer observations in a window is an event sample: its n observations are spread over the window
NCAP = 2922            # sub-daily arms (B7.5 1 h and 4 h, n up to 35,000) are capped at the daily S1 length: the joint bootstrap is on days

def d64_arms():
    import lib_power as LP
    p = pd.read_csv(os.path.join(lib.OUT, 'power.csv')); p = p[p.kind == 'arm']
    sp = pd.read_csv(os.path.join(lib.OUT, 'L', 'spans_by_arm.csv'))
    arms = []
    for _, a in p.iterrows():
        s = sp[(sp.arm == a.arm) & (sp.window.isin([0, 1]))]
        wins = [(int(r.window), int(r.n), int(r.h)) for _, r in s.iterrows()] if len(s) else ARM_FALLBACK.get(a.arm)
        if wins is None: raise RuntimeError(f'no span for {a.arm}')
        wins = [(w, min(n, NCAP), h) for (w, n, h) in wins]
        fam = a.family
        dsrN = None
        if fam in MONEY:
            key = fam.replace('-', '_') + ('_M' if a.arm.endswith('Mstar') and fam in ('F-RISK', 'F-SLEEVE') else '')
            dsrN = int(LP.DSR_N.get(key, LP.DSR_N.get(fam.replace('-', '_'))))
        race = next((r for r, f in RACES.items() if f(a.arm)), None)
        arms.append(dict(arm=a.arm, entry=a.entry, family=fam, passable=a.label not in NOPASS_LABELS, holm=(a.entry in HOLM_ENTRIES or a.arm == 'B8.4-tail'),
                         seen=bool(a.seen), money=fam in MONEY, wins=wins, dsrN=dsrN, race=race, label=a.label))
    return arms

def ma_h(y, h):
    if h <= 1: return y
    c = np.cumsum(np.r_[0., y]); return (c[h:] - c[:-h]) / h

def d64_family_world(fam, arms, base, block, rho, seed, plant_ix, ir):
    """the family's member series in one world: per window an (L_w, k) matrix with NaN off a member's span, and each member's S3 series"""
    k = len(arms)
    L = {w: max([n for a in arms for (ww, n, h) in a['wins'] if ww == w] or [0]) for w in (0, 1)}
    hmax = max(h for a in arms for (_, _, h) in a['wins'])
    Ttot = L[0] + L[1] + 365 + hmax
    Y = lib.synthetic(base, n=Ttot, seed=int(seed), k=k, rho=rho, mean_block=block) if k > 1 else lib.synthetic(base, n=Ttot, seed=int(seed))[None, :]
    D = {w: np.full((max(L[w], 1), k), np.nan) for w in (0, 1)}; S3 = []
    for j, a in enumerate(arms):
        h = max(h for (_, _, h) in a['wins'])
        y = ma_h(Y[j], h)[:L[0] + L[1] + 365]
        if j in plant_ix: y = y + ir * y.std() / np.sqrt(365.)
        seg = {0: y[:L[0]], 1: y[L[0]:L[0] + L[1]]}; S3.append(y[L[0] + L[1]:])
        for (w, n, _) in a['wins']:
            Lw = L[w]
            if n >= EVENT_N:
                rows = np.arange(Lw - n, Lw) if w == 0 else np.arange(0, n)
            else:
                rows = np.unique(np.linspace(0, Lw - 1, n).round().astype(int))
            D[w][rows, j] = seg[w][rows]
    return D, S3, L

def pbo_fast(M, S=16):
    """lib_stats.pbo_cscv (CSCV, S contiguous blocks, mean metric) vectorized over the S-choose-S/2 combinations"""
    M = np.asarray(M, float); T_, N = M.shape; edges = np.linspace(0, T_, S + 1).astype(int)
    bs = np.array([M[edges[i]:edges[i + 1]].sum(0) for i in range(S)]); bl = np.diff(edges).astype(float)
    combs = np.array(list(itertools.combinations(range(S), S // 2)))
    I = np.zeros((len(combs), S)); I[np.arange(len(combs))[:, None], combs] = 1.
    a = (I @ bs) / (I @ bl)[:, None]; b = ((1 - I) @ bs) / ((1 - I) @ bl)[:, None]
    ns = np.argmax(a, 1); bstar = b[np.arange(len(b)), ns]
    rank = (b < bstar[:, None]).sum(1) + ((b == bstar[:, None]).sum(1) + 1) / 2.
    w = rank / (N + 1.); lam = np.log(w / (1 - w))
    return float(np.mean(lam <= 0))

def own_boot_p(x, B, seed):
    """a Holm member's marginal bootstrap p (stationary bootstrap of its own series, Politis-White block floor 10; an event sample of fewer
    than EVENT_N observations, spread over its window, is resampled event by event, as the date-cluster bootstrap of 2.8 resamples
    clusters): t and P(Z* >= t)"""
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    if len(x) < 3 or x.std() == 0: return 0., 1.
    blk = 1. if len(x) < EVENT_N else LS.block_of(x, 10)          # an event sample (spread over its window) is resampled by event
    Mb = fast_joint(x[:, None], blk, B, seed)[:, 0]
    m = x.mean(); se = np.nanstd(Mb, ddof=1)
    if not se > 0: return 0., 1.
    t = m / se; Z = (Mb - m) / se
    return float(t), float(np.mean(Z >= t))

def d64_world(task):
    """one D6.4 world: every family's statistics, then the pass flags of every arm under the four gate variants
    (as written / tighter) x (StepM primary / Holm primary)"""
    import lib_power as LP
    wid, planted, ir, P = task['wid'], task['planted'], task['ir'], task['P']
    arms = P['arms']; fams = sorted(set(a['family'] for a in arms))
    rng = np.random.default_rng(np.random.SeedSequence([SEEDS['D6.4'], wid]))
    pair = ('v7z', 'v7q', 'V7')[wid % 3]; rho = (.3, .6, .9)[(wid // 3) % 3]
    plant_arms = set()
    if planted:
        for f, n in PLANT_FAM.items():
            cand = [a['arm'] for a in arms if a['family'] == f and a['passable']]
            plant_arms |= set(rng.choice(cand, n, replace=False).tolist())
    res = dict(wid=wid, planted=planted, ir=ir, pair=pair, rho=rho, plant=sorted(plant_arms), arms={})
    for fi, f in enumerate(fams):
        A = [a for a in arms if a['family'] == f]
        kind = 'd' if f in MONEY else 'x'
        base = P['bases'][pair][kind]; block = P['blocks'][pair][kind]
        plant_ix = [j for j, a in enumerate(A) if a['arm'] in plant_arms]
        seed = int(np.random.SeedSequence([SEEDS['D6.4'], wid, fi]).generate_state(1)[0])
        D, S3, L = d64_family_world(f, A, base, block, rho, seed, plant_ix, ir)
        win = {}
        for w in (0, 1):
            cols = [j for j, a in enumerate(A) if any(ww == w for (ww, _, _) in a['wins'])]
            if not cols: continue
            st = [j for j in cols if not A[j]['holm']]; ho = [j for j in cols if A[j]['holm']]
            out_w = {}
            bseed = int(np.random.SeedSequence([SEEDS['D6.4'], wid, fi, w]).generate_state(1)[0] % (2 ** 31))
            if st:
                Dw = D[w][:, st]; keep = np.isfinite(Dw).any(1); Dw = Dw[keep]
                blk = block_rowmean(Dw); Mb = fast_joint(Dw, blk, 5000, bseed)
                r = fast_stepm(Dw, mean_block=blk, Mb=Mb)
                padj_h = holm_adj(r['p_marg'])
                for i, j in enumerate(st): out_w[j] = dict(t=float(r['t'][i]), p_stepm=float(r['p_adj'][i]), p_holm=float(padj_h[i]))
            if ho:
                tp = [own_boot_p(D[w][:, j], 5000, bseed + 17 + j) for j in ho]
                padj = holm_adj(np.array([p for _, p in tp]))
                for i, j in enumerate(ho): out_w[j] = dict(t=tp[i][0], p_stepm=float(padj[i]), p_holm=float(padj[i]))
            if f in SPA_FAM:
                Dw = D[w][:, cols]; keep = np.isfinite(Dw).any(1); Dw = Dw[keep]
                sp = fast_spa(Dw, mean_block=block_rowmean(Dw), B=5000, seed=bseed + 3)
                spa_p = sp['p']
            else: spa_p = None
            win[w] = dict(arms=out_w, spa=spa_p)
        # DSR (money families, S2 series), PBO (money families with >= 4 arms on S2; horse races)
        dsr = {}
        if f in MONEY:
            mom = {j: LS.sr_moments(D[1][:, j][np.isfinite(D[1][:, j])]) for j in range(len(A)) if np.isfinite(D[1][:, j]).sum() > 10}
            if mom:
                n2 = int(np.median([m['n'] for m in mom.values()])); vsr = LS.var_sr_floor([m['sr'] for m in mom.values()], n2)
                for j, m in mom.items(): dsr[j] = float(LS.dsr(m['sr'], m['n'], A[j]['dsrN'], m['skew'], m['kurt'], vsr))
        pbo = {}
        if f in ('F-SLEEVE', 'F-RISK'):
            M = D[1]; ok = np.isfinite(M).all(0)
            pbo['family'] = pbo_fast(M[:, ok][np.isfinite(M[:, ok]).all(1)]) if ok.sum() >= 4 else None
        for rc in set(a['race'] for a in A if a['race']):
            js = [j for j, a in enumerate(A) if a['race'] == rc]
            M = D[1][:, js]; M = M[np.isfinite(M).all(1)]
            pbo[rc] = pbo_fast(M) if M.shape[1] >= 4 and len(M) >= 32 else None
        for j, a in enumerate(A):
            ws = sorted(set(w for (w, _, _) in a['wins']))
            rec = dict(family=f, planted=a['arm'] in plant_arms, passable=a['passable'], s3=float(np.mean(S3[j])), dsr=dsr.get(j),
                       pbo_fam=pbo.get('family') if f in ('F-SLEEVE', 'F-RISK') else None, pbo_race=pbo.get(a['race']) if a['race'] else None,
                       win={w: dict(win[w]['arms'][j], spa=win[w]['spa']) for w in ws if w in win and j in win[w]['arms']}, wins=ws)
            res['arms'][a['arm']] = rec
    return res

def d64_pass(rec, arm, gate, primary):
    """the pass flag of one arm under gate 'written' or 'tight' and family test 'stepm' or 'holm'"""
    if not rec['passable']: return False
    alpha = .05 if gate == 'written' else .01
    spa_thr = .10 if gate == 'written' else .05
    for w in rec['wins']:
        s = rec['win'].get(w)
        if s is None: return False
        p = s['p_holm'] if (primary == 'holm' or arm['holm']) else s['p_stepm']
        if not (s['t'] > 0 and p < alpha): return False
        if arm['family'] in SPA_FAM and not (s['spa'] is not None and s['spa'] < spa_thr): return False
        if (gate == 'tight' or arm['money'] or arm['seen']) and s['t'] < 3.8: return False
    if arm['money']:
        if rec['dsr'] is None or rec['dsr'] < .95: return False
    if arm['family'] in ('F-SLEEVE', 'F-RISK') and (rec['pbo_fam'] is None or rec['pbo_fam'] >= .25): return False
    if arm['race'] and rec['pbo_race'] is not None and rec['pbo_race'] >= .5: return False
    if not rec['s3'] > 0: return False
    return True

def d64_summary(worlds, arms):
    A = {a['arm']: a for a in arms}; out = {}
    for gate in ('written', 'tight'):
        for prim in ('stepm', 'holm'):
            null_any, pl_fdp, pl_anyfalse, pw = [], [], [], {0.5: [], 1.0: []}
            fam_null = {}
            for w in worlds:
                passes = {k: d64_pass(r, A[k], gate, prim) for k, r in w['arms'].items()}
                V = sum(1 for k, p in passes.items() if p and not w['arms'][k]['planted'])
                S = sum(1 for k, p in passes.items() if p and w['arms'][k]['planted'])
                R = V + S
                if not w['planted']:
                    null_any.append(R > 0)
                    for k, p in passes.items(): fam_null.setdefault(w['arms'][k]['family'], []).append(p)
                else:
                    pl_fdp.append(V / max(R, 1)); pl_anyfalse.append(V > 0)
                    npl = len(w['plant']); pw[w['ir']].append(S / max(npl, 1))
            fwer_null = float(np.mean(null_any)) if null_any else np.nan
            fwer_pl = float(np.mean(pl_anyfalse)) if pl_anyfalse else np.nan
            fdr_pl = float(np.mean(pl_fdp)) if pl_fdp else np.nan
            out[f'{gate}|{prim}'] = dict(fwer_null=fwer_null, fwer_planted=fwer_pl, fdr_null=fwer_null, fdr_planted=fdr_pl,
                                         FWER=float(np.nanmax([fwer_null, fwer_pl])), FDR=float(np.nanmax([fwer_null, fdr_pl])),
                                         power_ir05=float(np.mean(pw[0.5])) if pw[0.5] else np.nan, power_ir10=float(np.mean(pw[1.0])) if pw[1.0] else np.nan,
                                         power=float(np.mean(pw[0.5] + pw[1.0])) if (pw[0.5] or pw[1.0]) else np.nan,
                                         n_null=len(null_any), n_planted=len(pl_fdp),
                                         null_worlds_with_pass=int(np.sum(null_any)), planted_worlds_with_false_pass=int(np.sum(pl_anyfalse)),
                                         fam_null_pass_rate={f: float(np.mean(v)) for f, v in fam_null.items()})
    return out

# =====================================================================================================================================
# 6. D6.5 harm CUSUM (numba)
# =====================================================================================================================================
SIG_FLOOR = 1e-12

@njit(cache=False)
def _pys_init(x):
    n = x.shape[0]
    mu = 0.
    k = 11 if n >= 11 else n
    for i in range(k): mu += x[i]
    mu /= k
    k6 = 6 if n >= 6 else n
    a = np.empty(k6)
    for i in range(k6): a[i] = abs(x[i])
    return mu, 1.25 * np.median(a)

@njit(cache=False)
def pys_run(X, a, h, lam_in, lam_out, win, first_only):
    """cusumActMgr's recursion on each row of X (daily differences); returns alarm counts and the first alarm day (1-based; 0 = none)"""
    P, T = X.shape; cnt = np.zeros(P, np.int64); first = np.zeros(P, np.int64)
    for p in range(P):
        x = X[p]; mu, sig = _pys_init(x); LR = 0.
        for t in range(T):
            r = x[t]; s0 = sig if sig > SIG_FLOOR else SIG_FLOOR
            IR = 0. if r == 0. else r / s0
            if LR - IR + a < 0: LRn = 0.
            elif LR > h:
                LRn = a - IR
                if LRn < 0: LRn = 0.
            else: LRn = LR - IR + a
            LR = LRn
            if LR > h:
                cnt[p] += 1
                if first[p] == 0: first[p] = t + 1
                if first_only: break
            # muEst then sigmaEst (R: Means[i+1] = muEst(r_i, Means[i], Stds[i]); Stds[i+1] = sigmaEst(r_i, Means[i+1], Stds[i]))
            rr = r; dv = r - mu
            if abs(dv) > win * sig:
                rr = mu + (win * sig if dv > 0 else -win * sig)
            mu1 = lam_in * rr + (1 - lam_in) * mu
            d1 = abs(r - mu1)
            lam = lam_in if (sig < win * d1 and d1 < win * sig) else lam_out
            sig = math.sqrt(lam * (r - mu1) ** 2 + (1 - lam) * sig * sig)
            mu = mu1
    return cnt, first

@njit(cache=False)
def ewma_cusum_run(X, a, h, lam, first_only):
    """the note's design: z_t = x_t / sigma_{t-1}, sigma^2 = lam sigma^2 + (1 - lam) x^2 (EWMA, lambda 0.94), S = max(0, S + a - z),
    alarm S > h then S = 0; initial sigma as PYS (1.25 x median |x| of the first 6)"""
    P, T = X.shape; cnt = np.zeros(P, np.int64); first = np.zeros(P, np.int64)
    for p in range(P):
        x = X[p]; mu, sig = _pys_init(x); v = sig * sig; S = 0.
        for t in range(T):
            r = x[t]; s0 = math.sqrt(v); s0 = s0 if s0 > SIG_FLOOR else SIG_FLOOR
            z = 0. if r == 0. else r / s0
            S = S + a - z
            if S < 0: S = 0.
            if S > h:
                cnt[p] += 1
                if first[p] == 0: first[p] = t + 1
                if first_only: break
                S = 0.
            v = lam * v + (1 - lam) * r * r
    return cnt, first

def siegmund_h(mu0, arl0):
    """threshold of a CUSUM with unit-variance increments of mean mu0 < 0 under the null for a given ARL0 (Siegmund: ARL =
    (exp(-2 mu b) - 1 + 2 mu b) / (2 mu^2), b = h + 1.166)"""
    f = lambda h: (np.exp(-2 * mu0 * (h + 1.166)) - 1 + 2 * mu0 * (h + 1.166)) / (2 * mu0 * mu0) - arl0
    return brentq(f, 0., 200.)

def arl_renewal(cnt, T): return float(cnt.size * T / max(cnt.sum(), 1)) if cnt.sum() > 0 else np.inf

def calibrate_pys(Xc, a, target, lam_in=.1, lam_out=.2, win=4.):
    """h with renewal ARL0 = target days on the calibration paths (bisection on log h)"""
    T = Xc.shape[1]
    def arl(h): c, _ = pys_run(Xc, a, h, lam_in, lam_out, win, False); return arl_renewal(c, T)
    lo, hi = np.log(.01), np.log(1e12)
    if arl(np.exp(hi)) < target: return float(np.exp(hi)), arl(np.exp(hi))
    for _ in range(60):
        mid = .5 * (lo + hi)
        if arl(np.exp(mid)) < target: lo = mid
        else: hi = mid
    return float(np.exp(hi)), arl(np.exp(hi))

def d65_paths(src, n, T, block, rng, mu=0., pact=None, act=None):
    idx = sb_idx(n, T, len(src), block, rng); X = src[idx]
    if mu != 0:
        if pact is None: X = X + mu
        else: X = X + (mu / pact) * act[idx]
    return np.ascontiguousarray(X)

def d65_world(task):
    """one D6.5 world: PYS calibration, ARL0 of both arms, first-alarm delays at IR -2, -3, -5"""
    name, P = task['name'], task['P']; wid = task['wid']
    rngc = np.random.default_rng(np.random.SeedSequence([SEEDS['D6.5'], wid, 1]))
    rnge = np.random.default_rng(np.random.SeedSequence([SEEDS['D6.5'], wid, 2]))
    a_pys = -1. / np.sqrt(365.); a_note = -2. / np.sqrt(365.); target = 5 * 365.
    out = dict(name=name)
    if task['kind'] == 'iid':
        gen = lambda n, T, rng, mu=0.: np.ascontiguousarray(rng.standard_normal((n, T)) + mu); sd = 1.
    else:
        src, act, sd, pact = P['x'], P['act'], P['sd'], P['pact']
        gen = lambda n, T, rng, mu=0.: d65_paths(src, n, T, 10., rng, mu, pact, act)
    Xc = gen(1000, 7300, rngc)
    h_pys, arl_cal = calibrate_pys(Xc, a_pys, target)
    out['h_pys'] = h_pys; out['arl_pys_calibration'] = arl_cal; out['h_note'] = P['h_note']
    del Xc
    Xe = gen(2000, 7300, rnge)
    c1, _ = pys_run(Xe, a_pys, h_pys, .1, .2, 4., False); c2, _ = ewma_cusum_run(Xe, a_note, P['h_note'], .94, False)
    out['arl_pys'] = arl_renewal(c1, 7300); out['arl_note'] = arl_renewal(c2, 7300)
    out['alarms_pys'] = int(c1.sum()); out['alarms_note'] = int(c2.sum())
    del Xe
    delays = {}
    for ir in (-2, -3, -5):
        mu = ir * sd / np.sqrt(365.)
        f1, f2 = [], []
        for ch in range(4):
            rngd = np.random.default_rng(np.random.SeedSequence([SEEDS['D6.5'], wid, 3, abs(ir), ch]))
            Xd = gen(2500, 3650, rngd, mu)
            f1.append(pys_run(Xd, a_pys, h_pys, .1, .2, 4., True)[1]); f2.append(ewma_cusum_run(Xd, a_note, P['h_note'], .94, True)[1])
        delays[ir] = dict(pys=np.concatenate(f1), note=np.concatenate(f2))
    out['delays'] = delays
    if task['kind'] != 'iid' and P.get('x_s1') is not None:
        # secondary: PYS calibrated on the S1 part, ARL0 on the S2 part
        Xc1 = d65_paths(P['x_s1'], 1000, 7300, 10., np.random.default_rng(np.random.SeedSequence([SEEDS['D6.5'], wid, 4])))
        h1, _ = calibrate_pys(Xc1, a_pys, target); del Xc1
        Xe2 = d65_paths(P['x_s2'], 2000, 7300, 10., np.random.default_rng(np.random.SeedSequence([SEEDS['D6.5'], wid, 5])))
        c, _ = pys_run(Xe2, a_pys, h1, .1, .2, 4., False); out['oos'] = dict(h_s1=h1, arl_s2=arl_renewal(c, 7300))
        c, _ = ewma_cusum_run(Xe2, a_note, P['h_note'], .94, False); out['oos']['arl_note_s2'] = arl_renewal(c, 7300)
    return name, out

def med_first(f, T):
    v = np.where(f > 0, f, np.inf).astype(float); return float(np.median(v)), float((f > 0).mean())

# =====================================================================================================================================
# 7. D6.6 detectors (numba forms of lib_stats.ADWIN / PageHinkley, river's DDM)
# =====================================================================================================================================
@njit(cache=False)
def ph_run(X, delta, thr, alpha, mi):
    P, T = X.shape; cnt = np.zeros(P, np.int64)
    for p in range(P):
        n = 0; mean = 0.; su = 0.; mu_ = np.inf; sd = 0.; md = -np.inf
        for t in range(T):
            x = X[p, t]; n += 1; mean += (x - mean) / n
            su = alpha * su + (x - mean - delta)
            if su < mu_: mu_ = su
            sd = alpha * sd + (x - mean + delta)
            if sd > md: md = sd
            drift = False
            if n >= mi:
                if su - mu_ > thr: drift = True
                if md - sd > thr: drift = True
            if drift:
                cnt[p] += 1; n = 0; mean = 0.; su = 0.; mu_ = np.inf; sd = 0.; md = -np.inf
    return cnt

@njit(cache=False)
def adwin_run(X, delta, clock, mwl, grace, maxw):
    P, T = X.shape; cnt = np.zeros(P, np.int64); buf = np.empty(T + 1)
    for p in range(P):
        s = 0; e = 0; tick = 0
        for i in range(T):
            buf[e] = X[p, i]; e += 1; tick += 1
            if e - s > maxw: s += 1
            if tick % clock != 0 or (e - s) < grace: continue
            drift = False
            while True:
                n = e - s
                tot = 0.
                for k in range(s, e): tot += buf[k]
                m = tot / n; var = 0.
                for k in range(s, e): var += (buf[k] - m) ** 2
                var /= n
                dd = math.log(2 * math.log(n) / delta)
                cut = False; c = 0.
                for j in range(1, n - mwl + 1):
                    c += buf[s + j - 1]
                    if j < mwl: continue
                    n0 = j; n1 = n - j; m0 = c / n0; m1 = (tot - c) / n1
                    mi = 1. / (1. / n0 + 1. / n1)
                    eps = math.sqrt(2. / mi * var * dd) + 2. / (3 * mi) * dd
                    if abs(m0 - m1) > eps:
                        s = s + j; cut = True; drift = True; break
                if (not cut) or (e - s) < 2 * mwl: break
            if drift: cnt[p] += 1
    return cnt

@njit(cache=False)
def ddm_run(B, warm, wt, dt):
    """river.drift.binary.DDM (source read as text): change when p + s > p_min + 3 s_min, checked only for n > warm_start; reset after"""
    P, T = B.shape; cnt = np.zeros(P, np.int64)
    for p in range(P):
        n = 0; pm = 0.; pmin = np.inf; smin = np.inf; psmin = np.inf
        for t in range(T):
            x = B[p, t]; n += 1; pm += (x - pm) / n; s = math.sqrt(pm * (1 - pm) / n)
            if n > warm:
                if pm + s <= psmin:
                    pmin = pm; smin = s; psmin = pm + s
                if pm + s > pmin + dt * smin:
                    cnt[p] += 1; n = 0; pm = 0.; pmin = np.inf; smin = np.inf; psmin = np.inf
    return cnt

def ddm_river_ref(stream, warm=30, wt=2., dt=3.):
    """a plain-Python transcription of river's DDM.update (for the validation of ddm_run)"""
    alarms = []; n = 0; pm = 0.; pmin = smin = psmin = float('inf'); drift = False
    for i, x in enumerate(stream):
        if drift: n = 0; pm = 0.; pmin = smin = psmin = float('inf'); drift = False
        n += 1; pm += (x - pm) / n; s = math.sqrt(pm * (1 - pm) / n)
        if n > warm:
            if pm + s <= psmin: pmin, smin, psmin = pm, s, pm + s
            if pm + s > pmin + dt * smin: drift = True; alarms.append(i)
    return alarms

DET = dict(ADWIN=lambda X: adwin_run(X, .002, 32, 5, 10, 5000), PH=lambda X: ph_run(X, .005, 50., 1 - .0001, 30),
           PH0=lambda X: ph_run(X, .005, 50., 1., 30))

def d66_streams(pub, key):
    """daily and hourly V7ns excess over hold, raw and sigma-hat-standardized, with the exposure in force (D-D6-13: exposure[t] on day t and
    on every hour of day t)"""
    idx = pub['index']; e = pub['e_force']; R = pub['R']; sig = pub['sig']
    ok = np.isfinite(e) & np.isfinite(R) & np.isfinite(sig)
    xd = np.where(ok, (np.nan_to_num(e) - 1) * np.nan_to_num(R), 0.); xd[np.abs(xd) < 1e-15] = 0.
    ad = np.abs(np.nan_to_num(e) - 1) > 1e-9
    zd = np.where(ad & ok, xd / (np.abs(np.nan_to_num(e) - 1) * np.where(ok, sig, 1.)), 0.)
    # hourly: Bitstamp minute closes -> last close of each UTC hour
    M = lib.minutes(frame=False); em = M['em'].astype(np.int64); c = M['c'].astype(np.float64)
    hr = em // 60; last = np.r_[hr[1:] != hr[:-1], True]
    hc = pd.Series(c[last], index=hr[last])
    h0 = int(S_START.timestamp()) // 3600 - 1; h1 = int((S_END + pd.Timedelta(days=1)).timestamp()) // 3600 - 1
    full = np.arange(h0, h1 + 1); hcf = hc.reindex(full).ffill().values
    rh = np.r_[np.nan, hcf[1:] / hcf[:-1] - 1][1:]; hours = full[1:]
    day = hours // 24
    dser = pd.Series(np.arange(len(idx)), index=np.asarray((idx - pd.Timestamp('1970-01-01', tz='UTC')).days))   # epoch days (any resolution)
    di = dser.reindex(day).values
    okh = np.isfinite(di) & np.isfinite(rh)
    di = np.where(okh, di, 0).astype(int)
    eh = np.where(okh, np.nan_to_num(e)[di], 1.); sh = np.where(okh, np.nan_to_num(sig)[di] / np.sqrt(24.), 1.)
    okh &= np.isfinite(e[di]) & np.isfinite(sig[di])
    xh = np.where(okh, (eh - 1) * np.nan_to_num(rh), 0.); xh[np.abs(xh) < 1e-15] = 0.
    ah = (np.abs(eh - 1) > 1e-9) & okh
    zh = np.where(ah, xh / (np.abs(eh - 1) * sh), 0.)
    return dict(daily=dict(x=xd, z=zd, n=int(ok.sum())), hourly=dict(x=xh, z=zh, n=int(okh.sum())))

def d66_task(task):
    """realized ARL0 of every detector on the bootstrap paths of one stream (raw and standardized), or the design runs"""
    name, P = task['name'], task.get('P')
    rng = np.random.default_rng(np.random.SeedSequence([SEEDS['D6.6'], task['wid']]))
    nP, T = task['paths'], task['T']
    out = dict(name=name, n_obs=nP * T)
    if task['kind'] == 'design':
        X = np.ascontiguousarray(rng.standard_normal((nP, T)) * task.get('scale', 1.))
        for d, f in DET.items(): out[d] = int(f(X).sum())
        for pname, p0 in task.get('ddm_p', {}).items():
            Bm = np.ascontiguousarray((rng.random((nP, T)) < p0).astype(np.float64)); out[f'DDM|{pname}'] = int(ddm_run(Bm, 30, 2., 3.).sum())
        return name, out
    x, z = P['x'], P['z']
    idx = sb_idx(nP, T, len(x), P['block'], rng)
    for arm, src in (('raw', x), ('std', z)):
        X = np.ascontiguousarray(src[idx])
        for d, f in DET.items(): out[f'{d}|{arm}'] = int(f(X).sum())
        thr = -P['sd_x'] if arm == 'raw' else -1.
        Bm = np.ascontiguousarray((X < thr).astype(np.float64)); out[f'DDM|{arm}'] = int(ddm_run(Bm, 30, 2., 3.).sum())
        out[f'err_rate|{arm}'] = float(Bm.mean()); out[f'sd|{arm}'] = float(X.std())
        del X, Bm
    return name, out

# =====================================================================================================================================
# 8. worker dispatch
# =====================================================================================================================================
def d66_tasks(pub, key, dev=False):
    """the D6.6 tasks (bootstrap and design runs, daily and hourly) as main() built them; used by main() and the D-D6-13 rerun"""
    st = d66_streams(pub, key); d66_meta = {}; tasks = []
    for fq, (nP, T) in (('daily', (2000, 7300)), ('hourly', (200, 87_600))):
        s = st[fq]; x, z = s['x'], s['z']
        sd_x = float(x.std()); p_raw = float((x < -sd_x).mean()); p_std = float((z < -1).mean())
        blk = max(10., LS.politis_white(x)); d66_meta[fq] = dict(n=len(x), sd_x=sd_x, sd_z=float(z.std()), zero_share=float((x == 0).mean()), block=blk,
                                                                     err_rate_raw=p_raw, err_rate_std=p_std)
        if dev: nP, T = 4, min(T, 20_000)
        tasks.append(dict(entry='D6.6', name=f'{fq}|boot', wid=(1 if fq == 'daily' else 2), kind='boot', paths=nP, T=T, P=dict(x=x, z=z, block=blk, sd_x=sd_x)))
        tasks.append(dict(entry='D6.6', name=f'{fq}|design', wid=(3 if fq == 'daily' else 4), kind='design', paths=nP, T=T, scale=1., ddm_p=dict(raw=p_raw, std=p_std)))
        tasks.append(dict(entry='D6.6', name=f'{fq}|design_own_raw', wid=(5 if fq == 'daily' else 6), kind='design', paths=nP, T=T, scale=sd_x))
        tasks.append(dict(entry='D6.6', name=f'{fq}|design_own_std', wid=(7 if fq == 'daily' else 8), kind='design', paths=nP, T=T, scale=float(z.std())))
    return tasks, d66_meta

def d61_inputs(key):
    """the D6.1 tasks exactly as main() builds them (same inputs and seeds), for the counted rerun of D-D6-11"""
    pub = published(key); sig, R = pub['sig'], np.nan_to_num(pub['R']); tasks = []; meta = {}
    pl, chg = placebo_pairs(pub['e_force'], R, 20, SEEDS['D6.1'] + 99)
    meta['placebo'] = dict(draws=len(pl), exposure_change_share=chg, sd=float(pl.std()), zero_share=float((pl == 0).mean()),
                           block=float(max(10., LS.politis_white(pl[0]))))
    meta['alignment'] = alignment_check(pub)
    pl_bases = {arm: np.empty_like(pl) for arm in ('raw', 'a', 'b')}
    for i in range(len(pl)):
        bb, _, _ = d61_bases(pl[i], sig, R)
        for arm in bb: pl_bases[arm][i] = bb[arm]
    for wi, nm in enumerate(('v7z', 'v7q', 'V7')):
        x = pub['pairs'][nm]['x']; bases, act, m = d61_bases(x, sig, R); meta[nm] = m
        tasks.append(dict(entry='D6.1', name=nm, wid=wi + 1, kind='pair', planted=True,
                          P=dict(bases=bases, act=act, sig=sig, R=R, sd=float(np.std(x)), block=max(10., LS.politis_white(x)))))
    tasks.append(dict(entry='D6.1', name='placebo', wid=9, kind='placebo', planted=False,
                      P=dict(placebo_bases=pl_bases, placebo=pl, act=None, sig=sig, R=R, sd=float(pl.std()), block=max(10., LS.politis_white(pl[0])), bases=None)))
    return tasks, meta

def run_task(task):
    t0 = time.time(); kind = task['entry']
    if kind == 'D6.1': r = d61_world(task)
    elif kind == 'D6.2': r = (task['seed'], d62_seed(task))
    elif kind == 'D6.3': r = d63_world(task)
    elif kind == 'D6.4': r = (task['wid'], d64_world(task))
    elif kind == 'D6.5': r = d65_world(task)
    elif kind == 'D6.6': r = d66_task(task)
    else: raise ValueError(kind)
    return kind, r, time.time() - t0

# =====================================================================================================================================
# 9. validation of the vectorized / numba forms against lib (guarded calls with this batch's keys) before the run
# =====================================================================================================================================
def pys_ref(x, a, h, lam_in=.1, lam_out=.2, win=4.):
    """plain-Python transcription of cusumActMgr.R (muEst, sigmaEst, the Lindley recursion with restart) for the validation of pys_run"""
    n = len(x); Means = np.zeros(n + 1); Stds = np.zeros(n + 1)
    Means[0] = np.mean(x[:11]) if n >= 11 else np.mean(x); Stds[0] = 1.25 * np.median(np.abs(x[:6])) if n >= 6 else 1.25 * np.median(np.abs(x))
    for i in range(n):
        r = x[i]; mu0, s0 = Means[i], Stds[i]
        rr = mu0 + np.sign(r - mu0) * win * s0 if abs(r - mu0) > win * s0 else r
        Means[i + 1] = lam_in * rr + (1 - lam_in) * mu0
        d = abs(r - Means[i + 1]); lam = lam_in if (s0 < win * d and d < win * s0) else lam_out
        Stds[i + 1] = math.sqrt(lam * (r - Means[i + 1]) ** 2 + (1 - lam) * s0 * s0)
    IR = np.array([0. if x[i] == 0 else x[i] / max(Stds[i], SIG_FLOOR) for i in range(n)])
    LR = np.zeros(n + 1); alarms = []
    for i in range(n):
        if LR[i] - IR[i] + a < 0: LR[i + 1] = 0.
        elif LR[i] > h: LR[i + 1] = max(0., a - IR[i])
        else: LR[i + 1] = LR[i] - IR[i] + a
        if LR[i + 1] > h: alarms.append(i)
    return alarms

def validate(K):
    rng = np.random.default_rng(SEEDS['D6.0'] + 1); val = {}
    # joint bootstrap tests (StepM, SPA) with NaN spans, PBO
    D = rng.standard_normal((600, 7)) * np.array([1, 2, .5, 1, 1, 3, 1.])[None, :] + .05
    D[:100, 2] = np.nan; D[400:, 5] = np.nan; D[::7, 6] = np.nan
    rl = lib.stepm(D, B=2000, seed=11, key=K); rf = fast_stepm(D, B=2000, seed=11)
    val['stepm_max_abs_diff'] = float(max(np.nanmax(np.abs(rl['t'] - rf['t'])), np.max(np.abs(rl['p_adj'] - rf['p_adj']))))
    sl = lib.spa(D, B=2000, seed=12, key=K); sf = fast_spa(D, B=2000, seed=12)
    val['spa_abs_diff'] = float(abs(sl['p'] - sf['p']) + abs(sl['T'] - sf['T']))
    M = rng.standard_normal((480, 6)) + np.array([0, 0, 0, .05, 0, 0])[None, :]
    val['pbo_abs_diff'] = float(abs(lib.pbo_cscv(M, key=K)['pbo'] - pbo_fast(M)))
    # fixed-b t of the mean and of the OLS intercept
    X = rng.standard_normal((4, 400)) + .05; Rr = rng.standard_normal((4, 400)) * .03
    dm = 0.; di = 0.
    for n in (28, 200, 400):
        tf = t_mean_fb(X, n); ti = t_icept_fb(X * 1. + 2 * Rr, Rr, n)
        for i in range(4):
            dm = max(dm, abs(lib.fixedb_t(X[i, :n], b=.1, key=K)['t'] - tf[i]))
            x = X[i, :n] + 2 * Rr[i, :n]; r = Rr[i, :n]; A_ = np.c_[np.ones(n), r]; cf = np.linalg.lstsq(A_, x, rcond=None)[0]
            e = x - A_ @ cf; Q = A_.T @ A_ / n; psi = e * (np.linalg.inv(Q)[0] @ A_.T)
            v = LS.lrv(psi, max(.1 * n, 1.), 'bartlett'); di = max(di, abs(cf[0] / np.sqrt(v / n) - ti[i]))
    val['fixedb_mean_t_max_abs_diff'] = float(dm); val['fixedb_icept_t_max_abs_diff'] = float(di)
    # detectors
    ad = []; ph = []; dd = []; ddl = []
    for i in range(6):
        s = rng.standard_normal(3000) * (1 + (i % 3)); s[1500:] += (.8 if i % 2 else 0.)
        a = LS.ADWIN(); ca = sum(a.update(v) for v in s); ad.append((int(ca), int(adwin_run(s[None, :], .002, 32, 5, 10, 5000)[0])))
        p_ = LS.PageHinkley(); cp = sum(p_.update(v) for v in s); ph.append((int(cp), int(ph_run(s[None, :], .005, 50., 1 - .0001, 30)[0])))
        b = (rng.random(3000) < (.16 if i < 3 else .1)).astype(float); b[2000:] = (rng.random(1000) < .3)
        dd.append((len(ddm_river_ref(b)), int(ddm_run(b[None, :], 30, 2., 3.)[0])))
        d_ = LS.DDM(); ddl.append(int(sum(d_.update(v) for v in b)))
    val['adwin_lib_vs_numba'] = ad; val['ph_lib_vs_numba'] = ph; val['ddm_river_vs_numba'] = dd; val['ddm_lib_counts'] = ddl
    # PYS recursion vs the plain transcription of the R code
    pa = []
    for i in range(4):
        x = rng.standard_normal(2000) * .01 * (1 + i); x[rng.random(2000) < .5 * (i % 2)] = 0.; x[1000:] -= .002
        ref = pys_ref(x, -1 / np.sqrt(365), 4.); c, f = pys_run(x[None, :], -1 / np.sqrt(365), 4., .1, .2, 4., False)
        pa.append((len(ref), int(c[0]), (ref[0] + 1) if ref else 0, int(f[0])))
    val['pys_ref_vs_numba'] = pa
    ok = (val['stepm_max_abs_diff'] < 1e-9 and val['spa_abs_diff'] < 1e-9 and val['pbo_abs_diff'] < 1e-12 and dm < 1e-6 and di < 1e-6
          and all(a == b for a, b in ad) and all(a == b for a, b in ph) and all(a == b for a, b in dd) and all(r[0] == r[1] and r[2] == r[3] for r in pa))
    val['ok'] = bool(ok)
    return val

# =====================================================================================================================================
# 10. main
# =====================================================================================================================================
def code_files():
    return [os.path.abspath(__file__), os.path.join(HERE, 'b_D6_report.py'), os.path.join(HERE, 'lib.py'), os.path.join(HERE, 'lib_stats.py'),
            os.path.join(HERE, 'lib_engine.py'), os.path.join(HERE, 'lib_power.py')]

def register_all(REG):
    window = (str(S_START.date()), str(S_END.date()))
    keys = {}
    for e, arms in ARMS.items():
        for a in arms:
            cfg = dict(entry=e, hyp=ENTRY[e], arm=a, runs=R_RUNS, seed=SEEDS[e], worlds='published v7z/v7q/V7 - V7ns (85 USD, cex0) bootstrap; lib.synthetic rho 0.3/0.6/0.9; see b_D6.py docstring')
            keys[(e, a)] = REG.register('deterministic', f'{e} {ENTRY[e]} [{a}]: batch D6 (forward-test machinery B)', cfg, window, code_files())
    return keys

def main(dev=False):
    t_start = time.time(); os.makedirs(OUTD, exist_ok=True)
    prereg = lib.check_prereg(); lib.check_snapshot()
    REG = lib.register()
    # an earlier attempt that stopped before any world ran leaves keys with only a 'registered' line: close them as archived (they stay
    # counted, 2.9) before the new registration (D-D6-10)
    rows = REG.T.rows(); aborted = []
    for r0 in rows:
        if r0.get('status') == 'registered' and 'batch D6 (forward-test machinery B)' in r0.get('name', ''):
            k0 = r0['key']
            if not any(r1.get('key') == k0 and r1.get('status') != 'registered' for r1 in rows):
                REG.update(k0, 'archived', note='aborted attempt: stopped while building the D6.6 inputs (pandas 3 index resolution in d66_streams), before any world ran; no result computed or printed (D-D6-10)')
                aborted.append(k0)
    keys = register_all(REG)
    K = {e: keys[(e, ARMS[e][0])] for e in ARMS}
    log = dict(prereg_sha256=prereg, keys={f'{e}|{a}': k for (e, a), k in keys.items()}, aborted_keys=aborted, t_start=time.strftime('%Y-%m-%d %H:%M:%S'),
               code_sha256={os.path.basename(p): lib.sha256_file(p) for p in code_files()})
    print('registered', len(keys), 'trials', flush=True)

    # ---------------------------------------------------------------- validation (synthetic data only)
    val = validate(K['D6.4']); log['validation'] = val
    print('validation ok' if val['ok'] else 'VALIDATION FAILED', flush=True)
    if not val['ok']: raise RuntimeError(f'validation failed: {val}')

    # ---------------------------------------------------------------- inputs
    pub = published(K['D6.1'])
    pairs = {}
    for nm, pr in pub['pairs'].items():
        x = active_demean(pr['x']); d = active_demean(pr['d'])
        pairs[nm] = dict(x=x, d=d, act=pr['x'] != 0, sd=float(np.std(pr['x'])), pact=float((pr['x'] != 0).mean()),
                         block_x=max(10., LS.politis_white(pr['x'])), block_d=max(10., LS.politis_white(pr['d'])), raw_x=pr['x'])
    sig, R = pub['sig'], np.nan_to_num(pub['R'])
    assert np.isfinite(sig).all(), 'sigma-hat missing inside 2014-01-01..2025-12-08'
    log['inputs'] = dict(n_days=len(pub['index']), switch_date=pub['switch'],
                         pairs={k: dict(sd=v['sd'], pact=v['pact'], block_x=v['block_x'], block_d=v['block_d']) for k, v in pairs.items()})

    tasks = []
    # D6.1 worlds
    b5, d5c = d5_bounds(); log['d61_bounds'] = b5.tolist()
    pl, chg_share = placebo_pairs(pub['e_force'], R, 20, SEEDS['D6.1'] + 99)
    pl_bases = {arm: np.empty_like(pl) for arm in ('raw', 'a', 'b')}
    for i in range(len(pl)):
        bb, _, _ = d61_bases(pl[i], sig, R)
        for arm in bb: pl_bases[arm][i] = bb[arm]
    log['inputs']['placebo'] = dict(draws=len(pl), exposure_change_share=chg_share, sd=float(pl.std()), zero_share=float((pl == 0).mean()))
    d61_meta = {}
    for wi, nm in enumerate(('v7z', 'v7q', 'V7')):
        pr = pairs[nm]; bases, act, meta = d61_bases(pr['raw_x'], sig, R); d61_meta[nm] = meta
        tasks.append(dict(entry='D6.1', name=nm, wid=wi + 1, kind='pair', planted=True,
                          P=dict(bases=bases, act=act, sig=sig, R=R, sd=pr['sd'], block=pr['block_x'])))
    tasks.append(dict(entry='D6.1', name='placebo', wid=9, kind='placebo', planted=False,
                      P=dict(placebo_bases=pl_bases, placebo=pl, act=None, sig=sig, R=R, sd=float(pl.std()), block=max(10., LS.politis_white(pl[0])), bases=None)))
    log['d61_meta'] = d61_meta
    # D6.2 seeds
    import lib_engine as E
    close_full = lib.daily_close('engine').loc[:S_END]
    v7 = E.bench('V7ns', 1000., 'cex0')['days'].value.pct_change().reindex(pub['index']).fillna(0.).values
    Eraw, C = loop_excess(close_full, v7, pub['index'])
    actE = Eraw != 0; E0 = np.column_stack([active_demean(Eraw[:, j]) for j in range(Eraw.shape[1])])
    ann = Eraw.mean(0) * 365 * 100 / W_SAT               # annualized excess of each rule over V7ns (points a year, rule alone)
    ann_sat = Eraw.mean(0) * 365 * 100                   # the same as a 25% satellite (account points a year)
    log['d62_inputs'] = dict(n_rules=len(C), T=int(Eraw.shape[0]), zero_share=float((~actE).mean()),
                             reproduction=dict(mean_excess_pts_a_year=float(ann.mean()), mean_satellite_pts_a_year=float(ann_sat.mean()), n_negative=int((ann < 0).sum()),
                                               best=str(C[int(np.argmax(ann))]), best_pts=float(ann.max()),
                                               published='self_improving_loop E2: mean -6.8%/yr, 142 of 143 negative, best TSMOM(250) +0.06%/yr'),
                             block_world=float(max(10., LS.politis_white(E0.mean(1)))), median_corr=float(np.median(np.corrcoef(E0.T)[np.triu_indices(len(C), 1)])))
    P62 = dict(E0=E0, act=actE, sd=Eraw.std(0), pact=np.maximum(actE.mean(0), 1e-12), block_world=log['d62_inputs']['block_world'], n_plant=int(round(.1 * len(C))))
    n62 = 200 if not dev else 4
    SHARED['P62'] = P62
    for s in range(n62): tasks.append(dict(entry='D6.2', seed=s, P=None))
    # D6.3 worlds
    n63 = 10_000 if not dev else 50; wid = 0
    for nm in ('v7z', 'v7q', 'V7'):
        for rho in (.3, .6, .9):
            wid += 1; tasks.append(dict(entry='D6.3', name=f'{nm}|{rho}', wid=wid, base=pairs[nm]['x'], block=pairs[nm]['block_x'], rho=rho, runs=n63))
    # D6.4 worlds
    arms64 = d64_arms()
    P64 = dict(arms=arms64, bases={nm: dict(x=pairs[nm]['x'], d=pairs[nm]['d']) for nm in pairs}, blocks={nm: dict(x=pairs[nm]['block_x'], d=pairs[nm]['block_d']) for nm in pairs})
    n64 = 50 if not dev else 2
    for w in range(n64): tasks.append(dict(entry='D6.4', wid=w, planted=False, ir=0., P=P64))
    for w in range(n64): tasks.append(dict(entry='D6.4', wid=1000 + w, planted=True, ir=(.5 if w < n64 // 2 else 1.), P=P64))
    log['d64_arms'] = [{k: v for k, v in a.items()} for a in arms64]
    # D6.5 worlds
    h_note = siegmund_h(-2. / np.sqrt(365.), 5 * 365.); log['d65_h_note'] = h_note
    n_s1 = int((pub['index'] <= lib.T('2021-12-31')).sum())
    for wi, nm in enumerate(('v7z', 'v7q', 'V7')):
        pr = pairs[nm]
        x1 = active_demean(pr['raw_x'][:n_s1]); x2 = active_demean(pr['raw_x'][n_s1:])
        tasks.append(dict(entry='D6.5', name=nm, wid=wi + 1, kind='pair', P=dict(x=pr['x'], act=pr['act'], sd=pr['sd'], pact=pr['pact'], h_note=h_note, x_s1=x1, x_s2=x2)))
    tasks.append(dict(entry='D6.5', name='iid', wid=9, kind='iid', P=dict(h_note=h_note)))
    # D6.6 streams
    t66, d66_meta = d66_tasks(pub, K['D6.6'], dev); tasks += t66
    log['d66_meta'] = d66_meta
    print(f'{len(tasks)} tasks', flush=True)

    # ---------------------------------------------------------------- run (2 worker processes)
    results = {e: {} for e in ENTRY}; timing = {e: 0. for e in ENTRY}
    order = sorted(range(len(tasks)), key=lambda i: {'D6.1': 0, 'D6.5': 1, 'D6.6': 2, 'D6.4': 3, 'D6.2': 4, 'D6.3': 5}[tasks[i]['entry']])
    done = 0
    with mp.get_context('fork').Pool(2) as pool:
        for kind, r, dt in pool.imap_unordered(run_task, [tasks[i] for i in order]):
            k_, v_ = r; results[kind][k_] = v_; timing[kind] += dt; done += 1
            if done % 20 == 0 or kind in ('D6.1', 'D6.5', 'D6.6'): print(f'  done {done}/{len(tasks)} ({kind} {k_}) {dt:.0f}s', flush=True)
    log['timing_s'] = timing; log['t_end'] = time.strftime('%Y-%m-%d %H:%M:%S'); log['elapsed_s'] = time.time() - t_start
    return dict(log=log, results=results, keys=keys, REG=REG, bounds=b5, arms64=arms64, pairs_meta=log['inputs'])

if __name__ == '__main__':
    import b_D6_report
    if len(sys.argv) > 1 and sys.argv[1] == 'dev':
        raise SystemExit('development runs use the scratch dev script (temp register, synthetic inputs only)')
    if len(sys.argv) > 1 and sys.argv[1] == 'report':
        # resume after a reporting error: the worlds are not run again; the raw results come from the scratch pickle of the run
        import pickle
        lib.check_prereg(); lib.check_snapshot()
        out = pickle.load(open(os.path.join(lib.SCRATCH, 'd6_raw.pkl'), 'rb')); out['REG'] = lib.register()
        b_D6_report.report(out); os.remove(os.path.join(lib.SCRATCH, 'd6_raw.pkl')); raise SystemExit(0)
    if len(sys.argv) > 1 and sys.argv[1] == 'rerun61':
        b_D6_report.rerun61(); raise SystemExit(0)
    if len(sys.argv) > 1 and sys.argv[1] == 'rerun13':
        b_D6_report.rerun13(); raise SystemExit(0)
    if len(sys.argv) > 1 and sys.argv[1] == 'report13':
        b_D6_report.report13(); raise SystemExit(0)
    if len(sys.argv) > 1 and sys.argv[1] == 'render':
        b_D6_report.render(); raise SystemExit(0)
    out = main()
    import pickle
    raw = os.path.join(lib.SCRATCH, 'd6_raw.pkl')                     # scratch copy so that a reporting error never forces a rerun
    pickle.dump({k: v for k, v in out.items() if k != 'REG'}, open(raw, 'wb'), protocol=5)
    b_D6_report.report(out)
    os.remove(raw)
