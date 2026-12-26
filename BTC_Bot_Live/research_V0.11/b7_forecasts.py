"""research_V0.11 batch B7 (PREREG.md section 10): volatility, distribution and band forecasts.

Entries: B7.1 volatility_regimes-H1 (F-VOL, 11 counted arms: b, c, d, e, g, g2, k, h, i, j1, j2), B7.2 volatility_regimes-H3 (F-DIST, 5),
B7.3 forecast_science-H1 (F-DIST, 6), B7.4 forecast_science-H2 (F-DIST, 11), B7.5 forecast_science-H4 (F-DIST, 4), B7.6 forecast_science-H6
(F-DIST, 2). 39 counted arms. Seeds 20261216 + 71..76 (lib.seed_of). At most 2 worker processes.

Everything below was fixed before the registered run (PREREG 2.13: developed on synthetic series with a throw-away register, one run on
real data, results written once). Choices the PREREG text leaves open are listed here and again in RESULTS_B7.md (interpretations, D-B7-*):

DATA. Bitstamp minutes (lib.minutes, frame=False; 2014-01-01..2026-12-09 04:43, deduplicated). From them, built here and checked against
  lib on real data inside the run (asserts, no outcome printed): RV5 per UTC day by lib.rv5_daily's construction (5-minute grid of minute
  closes, empty bins carried forward, the first return from the previous day's last 5-minute close) together with its parts: realized
  semivariances RS+ / RS-, realized quarticity RQ = (M/3) sum r^4 (M = returns in the day), bipower variation BV = (pi/2) M/(M-1) sum
  |r_i||r_i-1| and tripower quarticity TQ (pairs and triples inside the day), the day's high and low (minute highs and lows of the day's
  bins) and open (the previous day's last 5-minute close) for Garman-Klass; the engine daily close (lib.daily_close('engine')
  convention, 2.2) and engine-day highs and lows (minutes stamped D 00:01..D+1 00:00); hourly and 5-minute bars in the engine's
  right-closed, right-labelled convention (the bar labelled hh:00 holds the minutes stamped hh-1:01..hh:00, close = minute hh:00); rv1 =
  magnitude.daily_rv from the snapshot (lib.rv1_daily). The HAR reference is recomputed here with lib's own walk (lib._walk_lstsq,
  magnitude.features / target from the snapshot) and asserted equal to lib.har_benchmark(h, 'rv5', smear) on real data (max rel. diff
  < 1e-10); sigma-hat before the switch date is lib.ewma_sigma of the engine close (2.5).
  app/allhz.py and app/rangemodel.py are copied once into cache/B7_snapshot/ (SHA-256 in out/B7/B7_snapshot.sha256, with the app/ file's
  hash at run time) and imported from there (2.1: imported bot modules are snapshotted; batch L's snapshot does not hold them).
WINDOWS. S1 = 2018-01-01..2021-12-31 (2016-2017 burn-in), S2 = 2022-01-01..2025-12-08, S3 = 2025-12-09..2026-12-08 kill-only (lib
  WINDOWS['fvol']). An origin t (a day: forecast made at the end of day t) is scored in a window [a, b] iff a <= t <= b - H (2.3 rule 1;
  lib.scored / lib.check_origins); hourly origins T iff T >= a and T + h <= b + 1 day. Exceptions written by the entries: B7.1 j1/j2 from
  2020-09-01 (S1 = 2020-09-01..2021-12-31); B7.3 S1 from its first forecast; B7.2's CQR funding sub-arm on the funding windows of 2.3
  (2020-09-01..2023-06-30 / 2023-07-01..2025-12-08); B7.5's daily halves = S1 / S2.
WALK-FORWARD. Every model is refit on the reference's schedule (rows from 2016-01-01, refit every 90 rows from row 730, fit on rows
  [0, i - h): magnitude.walk's label closure n = i - h) unless it is online (ACI, PID, BOA, combiner weights), which use only pairs whose
  horizon had closed (2.3 rule 2). Tail and quantile models of B7.2 and B7.4 fit on rows from 2014-01-01 with the same 90-row / 730-row
  rule and label closure (2014-2017 burn-in, 2.5: sigma-hat = EWMA before the switch date).
FAMILY TESTS. D6.2 made Holm the primary family test in every family (out/D6/family_test_primary.json); StepM is the cross-check. F-DIST
  is all of B7.2-B7.6 (25 members with a pass rule; B7.4 ii, iv, v have none). F-VOL also holds B8 and B9 (not run): B7.1's family
  condition is decided as "met" if its p passes Bonferroni over the 33 planned F-VOL arms (an upper bound of the final Holm-adjusted p),
  "not met" if it fails Holm among B7.1's 10 passable arms (a lower bound), else "pending B8/B9". An arm's p in its family = the largest
  of its one-sided p-values over the cells its pass names (horizons, tails, levels, benchmarks: intersection-union), per window; it needs
  Holm-adjusted p < 0.05 in S1 and in S2. Program FDR (D6.4) 0.000 is printed beside every family verdict; no tighter gate applies.
B7.1. Target RV5 (variance; h = 1 and the 7-day sum). Reference har5_cal_bc. Log-linear arms are the har5_cal spec (log RV5 vol d/w/m,
  weekend, Monday) with the arm's change and the walk-forward Duan correction: (b) rv1 regressors in place of the RV5 ones; (c) HARQ in
  logs: + q_t x log rv_t with q_t = sqrt(RQ_t)/RV5_t; (d) SHAR: log sqrt(RS+), log sqrt(RS-) in place of the daily term; (e) HAR-CJ:
  Huang-Tauchen ratio statistic with the max(1, TQ/BV^2) adjustment, jump J = max(RV - BV, 0) where Z > 3, C = RV - J; regressors
  log sqrt(C) d/w/m (w, m: means of sqrt C) and log(1 + J [percent^2]) d/w/m; (k) Garman-Klass range estimator (UTC-day open = previous
  5-minute close, minute high/low, close) in place of RV5, d/w/m. (g) GARCH(1,1) and (g2) EGARCH(1,1) (Nelson) with a constant mean,
  Gaussian QML on daily log returns of the RV5 day's last 5-minute close (percent), rows from 2016-01-01 to the refit day, refit every 90
  rows, multi-start (GARCH 9 starts, EGARCH 27 starts with the exact score ported from b_D13.py, invertible ends only); h-step variance =
  the sum of k-step forecasts (GARCH closed form; EGARCH by 2,000 common Gaussian paths, seed 71); scored as they are (fit-window ratio
  mean(RV5)/mean(r^2) reported). (h) equal-weight mean of the corrected variance forecasts of b, c, d, e, g, k. (i) BOA (Wintenberger
  2017, the opera form: gradient trick on QLIKE, per-expert adaptive rates eta = min(1/(2 sqrt B), sqrt(log K / V)), cumulative regret
  and V discounted by 0.99 per update, uniform prior), delayed feedback (an origin's loss enters once its horizon closed). (j1) linear log
  HAR on log RV5 vol d/w/m, 6 weekday dummies of the target day, d log TxCnt and d log AdrActCnt (Coin Metrics, lag 1), d log open
  interest (Binance metrics, last 5-minute row of the day), funding (daily sum) and |funding|, premium (daily kline close) and |premium|;
  inputs that do not exist yet are 0 with an availability dummy (funding/premium, OI); rows and schedule as the reference; scored from
  2020-09-01 to the Coin Metrics end. (j2) GBM (2.8 settings) on log RV5 (h-day sum) with the same inputs (missing = NaN), Duan on the
  log-variance residuals of the fit. QLIKE primary, MSE of log RV5 secondary; DM-HLN one-sided vs the reference; MCS 90% (T_max) over
  {har5_cal_bc, b, c, d, e, g, g2, k, h, i} per window and horizon, and over {har5_cal_bc, j1, j2} on the j windows. Pass at h = 1 and 7
  in S1 and S2 (D-L10's stricter reading): in the MCS while har5_cal_bc is not, relative QLIKE gain >= 3%, family p < 0.05; seen arm (e)
  also DM t >= 3.8; j2 also beats j1 (DM p < 0.05, lower QLIKE); PBO (CSCV, 16 blocks, the 9 full-span arms, S1+S2) < 0.5; S3 same sign;
  survivors: Binance BTCUSDT RV5 (same construction) same sign in S1 (Binance window) and S2.
B7.2. h-day log return of the engine close; sigma-hat = the har5_cal_bc h-day forecast (h = 1, 5, 7; EWMA x sqrt(h) before the switch
  date); z = r / sigma-hat. Arms: t = location-scale Student t on label-closed z (ML); EVT = GPD on the worst 7.5% of label-closed z per
  tail (McNeil-Frey); EVT-HMM = 2-state Gaussian HMM (EM, 200 iterations) on the 1-day z, the predicted stress probability mixes two
  per-state EVT distributions (empirical body + GPD tail on each state's worst 7.5%; states of past windows by the in-sample smoother);
  CQR = linear quantile regressions (HiGHS) on sigma d/w/m (RV5 vols), sqrt RS+, sqrt RS- and the weekend share of the window, at the
  pass rule's own levels 1%, 2.5%, 97.5%, 99% (D-B7-1: the listed 5/10/90/95% cannot be scored by a 99%/97.5% rule; they are fitted
  and their per-side coverage reported), conformalized per side by the label-closed out-of-sample scores (order statistic at
  floor/ceil((n+1) tau), active from 250 scores); funding sub-arm (+ funding, |funding|, availability) on the funding windows, reported
  in the CQR trial; qGBM = quantile GBM (2.8) on the same inputs, not conformalized. Horizons 1 and 5 days (CQR 1 and 7). Benchmarks:
  Gaussian x sigma-hat (unit variance), historical 2-year simulation (label-closed h-day returns of the last 730 days). Pass per tail,
  level, horizon, in S1 and S2: Kupiec, Christoffersen LR_ind and LR_cc p > 0.05 (h > 1: non-overlapping origins every h days from the
  window's first origin, D-B7-2), exceedance-rate 90% CI (fixed-b HAC, b = 0.1, all origins) inside the margin, tick loss below both
  benchmarks, in the tick-loss MCS (90%) with both benchmarks out, family p (DM-HLN vs each benchmark) < 0.05; PBO (CSCV on the 1-day
  tick losses) < 0.5. Acerbi-Szekely Z2 with p by simulation from the arm's own predictive (metric only; n/a for the quantile arms).
B7.3. magnitude.walk on rv1 (snapshot): mag_1d (h 1), mag_7d (h 7), mag_1d_cal (h 1, cal). Climatology = the share of y = 1 among the
  last 60 label-closed outcomes. Recalibration: lib_stats.wf_isotonic / wf_platt, refits every 90 days from the first origin with 180
  closed pairs (embargo h). Corrected CORP (D-B7-3: lib.corp's PAV does not pool tied forecasts; the DGJ decomposition needs the
  recalibrated forecast to be a function of p, so ties are pooled here; lib's numbers are printed beside). Pass per (source, method), S1
  and S2: raw BSS > 0 and recalibrated BSS > 0, each with DM-HLN p < 0.05; recalibrated MCB inside its 90% consistency band (500
  resamples); recalibrated DSC >= 0.95 x raw DSC.
B7.4. h-day log return (h 1, 7), 99 quantiles per origin. (a) allhz FHS (snapshot walk_forward_q: 30-day vol of daily log returns, pool
  of standardized h-day moves that ended, rolling 730 days, min 60); (b) the same with the HAR sigma-hat; (c) rangemodel recipe on daily
  bars (EWMA 0.94, the last 365 days of closed standardized moves); (d) 99 linear quantile regressions on sigma d/w/m, rearranged; (e) (d)
  conformalized per level (expanding label-closed OOS scores, from 250) and rearranged; (f) equal-weight quantile average of a-e; (g) QRS:
  exp(HAR log-vol forecast + the fit's residuals) x label-closed u = r / sqrt(realized h-day RV5), grid 100 x 200; (h) rolling CQR (730-day
  QR window, conformal shift from the last 365 OOS scores). Combiners of a-e: (ii) equal-weight linear pool, (iii) beta-transformed
  linear pool (ML; weights and beta parameters, refit every 90 days from 365 closed pairs), (iv) inverse-CRPS weights (expanding, label-
  closed) shrunk 50% to equal, quantile averaging, (v) the member with the lowest CRPS over the last 90 closed pairs. Member CDFs are
  piecewise linear through the 99 quantiles with linear tails to 0 and 1 one quantile step beyond q1 and q99. CRPS = 2 x mean pinball (99
  levels). Candidate pass (b-h) per window and horizon: in the CRPS MCS (12 members) while (a) is not, DM p < 0.05 vs (a), 80% coverage
  within 78-82% in each tercile of the 1-day HAR sigma-hat (window terciles); family p. Combiner rule ((i) = f and (iii)): S2 one-sided 95%
  upper bound (fixed-b) of mean CRPS (combiner - best S1 member of a-e) <= 1% of that member's mean, and DM p < 0.05 vs the median member
  (S2), both horizons. PBO (CSCV, the 11 counted arms, S1+S2) < 0.5.
B7.5. Hourly engine-labelled closes from 2016. Base R53 (rangemodel.bands recipe, hourly EWMA 0.94, pool = the closed standardized moves of
  the last 365 days, j <= i - h - 2); 1-day band = the same recipe at 24 hours made once a day at 00:00 UTC (D-B7-4). Benchmarks: R53, the
  tercile band (rangemodel.vol_terciles from the snapshot), plain ACI on R53 (gamma 0.005, alpha 0.2, levels alpha_t/2 and 1 - alpha_t/2
  clipped to the pool). PID (Angelopoulos-Candes-Tibshirani 2023): score s = |z - c|, z = the R53 standardized move, c = the R53 pool
  median; q = quantile tracking + integrator + scorecaster; P step eta = 0.005 / (2 phi(1.2816)) = 0.01424 (plain ACI's step at a
  Gaussian score, so PID differs from ACI by the integrator and the scorecaster); integrator K_I tan(E log(n+1) / (C_sat (n+1))), K_I =
  10, C_sat = (2/pi)(ceil(K_I log T) - 1/log T) (T = updates in the run; as recalled from the authors' public code); scorecaster = OLS of
  s on (1, 100 x sigma, the last 3 closed miss flags, weekend), expanding over closed pairs, refit every 24 updates (daily arm: every
  update), active from 1,000 (daily 200) pairs with one re-centring of the tracker. Delayed feedback: a band's miss enters when its
  horizon closed. Evaluation on non-overlapping origins (1 h: every hour; 4 h: 00, 04, ..., 20 UTC; 1 d: 00 UTC). Pass per window:
  P(miss after miss) <= 22% with Clopper-Pearson 90% upper <= 25%, LR_ind p > 0.05, coverage 90% CI (fixed-b HAC) inside [78%, 82%] and
  point in [79%, 81%], one-sided 95% upper bound (fixed-b) of mean IS(arm - R53) <= 1% of R53's mean IS; family p = max(P(m|m) >= 25%
  binomial p, coverage TOST p, IS non-inferiority p); S3 points on the passing side of each bound. Daily-hl arm: next engine day's
  high/low band +-q sigma_HAR around the close, q = the (1 - alpha_t) quantile of the trailing 365 days' closed scores max(log(P/low),
  log(high/P))/sigma-hat (sigma-hat in force on each day), ACI gamma 0.005; benchmarks k x sigma_HAR and k x sigma_EWMA with k = the 80%
  quantile of the 2018-01-01..2019-12-31 scores; pass: IS better than both (DM p < 0.05) in both halves, |coverage - 80%| <= 2 points
  in every year 2018-2025.
B7.6. allhz touch model (snapshot recipe): horizons 60, 120, 240, 360, 720 minutes on 5-minute bars (24-hour vol, every bar a sample) and
  1, 2, 3, 7 days on daily bars (30-day vol); pool rolling 730 days, min 200 / 60. Origins hourly (sub-day) and daily, scored from 2018.
  Levels part (the pass): p = 0.8, 0.5, 0.2 at the allhz down and up levels; dense grid (reported): offsets 0.25..3 sigma_h (12),
  allhz probability = the pool share beyond the offset. Benchmarks for the same events: reflection 2 Phi(-|offset| / sigma_h) (1 where the
  level is on the wrong side), static frequency (expanding, label-closed share of past raw excursions beyond the same % offset), logistic
  (per horizon and side: offset/sigma_h, its square, log sigma_h, CEX.IO spread in bp (4.4 bp and avail = 0 before 2024-09-30), avail,
  sin/cos hour (sub-day); warm-started Newton on the label-closed grid events (embargo = ceil(h / 1 day) days), refit every 90 days).
  Pass (every horizon, S1 and S2): BSS > 0 vs each benchmark with DM p < 0.05 (per-origin mean Brier difference) and MCB inside the band
  (corrected CORP; discrete p: exact). Logistic "wins": Brier below the levels' (DM p < 0.05) and its MCB inside the band (200 resamples)
  at every horizon in S1 and S2. Else the reflection rule (labelled).
FIX ROUND 1 (D-B7-12): the logistic touch fit became a safeguarded ML Newton; B7.6 rerun and counted.
FIX ROUND 2 (adversarial verification; `python3 b7_forecasts.py fix2`): B7.6 rerun and counted after the sub-day logistic label closure was
  corrected (a row trains iff origin time + h <= refit time; D-B7-13); B7.5-1h/4h/1d re-evaluated from the unchanged bands (counted; the
  registered numbers are reproduced and asserted): sr = the S2 DM-HLN t of IS(R53) - IS(PID) (D-B7-16), every 4-hour phase and the pooled
  lag-4 statistic, each band on its own origins, PID diagnostics with one more hour of feedback delay and without the scorecaster (D-B7-14,
  D-B7-15); B7.1 j1/j2 re-scored on PREREG 2.3's funding/premium/OI windows (counted; D-B7-17); dependence-preserving MCB bands printed
  beside the pre-set CORP bands of B7.6 (D-B7-18). No verdict basis is re-chosen; the new numbers are printed beside the registered ones.
"""
import os, sys, json, time, math, pickle, shutil, hashlib, importlib, importlib.util, warnings
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ.setdefault(_v, '1')   # 2 processes, 1 thread each
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np, pandas as pd
from scipy import stats as sst, optimize as sopt, special as ssp
import lib
import lib_stats as LS
from numba import njit

warnings.filterwarnings('ignore', category=RuntimeWarning)
T = lib.T
OUTD = os.path.join(lib.OUT, 'B7')
SNAP7 = os.path.join(lib.CACHE, 'B7_snapshot')
SEEDS = {f'B7.{i}': lib.seed_of(70 + i) for i in range(1, 7)}
WF = lib.WINDOWS['fvol']
S1, S2, S3 = WF['S1'], WF['S2'], WF['S3']
WIN = dict(S1=S1, S2=S2, S3=S3)
J_S1 = (T('2020-09-01'), T('2021-12-31'))
FUND_WIN = dict(S1=(T('2020-09-01'), T('2023-06-30')), S2=(T('2023-07-01'), T('2025-12-08')), S3=S3)
DAILY_HL_K = (T('2018-01-01'), T('2019-12-31'))
REFIT, MINTRAIN = 90, 730
LOGF = None

def log(*a):
    s = time.strftime('%H:%M:%S') + ' ' + ' '.join(str(x) for x in a)
    print(s, flush=True)
    if LOGF:
        with open(LOGF, 'a') as f: f.write(s + '\n')

# ===================================================================================================================== arms and trials
ARMS = ([(f'B7.1-{a}', 'B7.1', 'volatility_regimes-H1', 'F-VOL') for a in ('b', 'c', 'd', 'e', 'g', 'g2', 'k', 'h', 'i', 'j1', 'j2')]
        + [(f'B7.2-{a}', 'B7.2', 'volatility_regimes-H3', 'F-DIST') for a in ('t', 'evt', 'evt_hmm', 'cqr', 'qgbm')]
        + [(f'B7.3-{s}-{m}', 'B7.3', 'forecast_science-H1', 'F-DIST') for s in ('mag_1d', 'mag_7d', 'mag_1d_cal') for m in ('isotonic', 'platt')]
        + [(f'B7.4-{a}', 'B7.4', 'forecast_science-H2', 'F-DIST') for a in ('b', 'c', 'd', 'e', 'f', 'g', 'h', 'ii', 'iii', 'iv', 'v')]
        + [(f'B7.5-{a}', 'B7.5', 'forecast_science-H4', 'F-DIST') for a in ('1h', '4h', '1d', 'daily-hl')]
        + [(f'B7.6-{a}', 'B7.6', 'forecast_science-H6', 'F-DIST') for a in ('allhz', 'logistic')])
B71_PASSABLE = ['b', 'c', 'd', 'e', 'g', 'g2', 'k', 'h', 'i', 'j2']
B71_FULL = ['b', 'c', 'd', 'e', 'g', 'g2', 'k', 'h', 'i']
FVOL_PLANNED = 33

def code_files():
    fs = [os.path.join(HERE, f) for f in ('lib.py', 'lib_stats.py', 'lib_engine.py', 'b7_forecasts.py')]
    fs += [os.path.join(lib.SNAP, m + '.py') for m in ('magnitude', 'histstore', 'trials')]
    fs += [os.path.join(SNAP7, m + '.py') for m in ('allhz', 'rangemodel')]
    return fs

def arm_config(arm):
    a = arm.split('-', 1)[1]; e = arm.split('-')[0]
    return dict(batch='B7', arm=arm, entry=e, seed=SEEDS[e], windows={k: [str(x.date()) for x in v] for k, v in WIN.items()}, spec=a,
                prereg=lib.check_prereg())

def register_all(REG, kind='test', note=None, tag=''):
    K = {}
    for arm, entry, hyp, fam in ARMS:
        K[arm] = REG.register(fam, f'{arm} {hyp}: batch B7 (volatility, distribution and band forecasts){tag}', arm_config(arm),
                              ('2014-01-01', '2026-12-09'), code_files(), kind=kind, note=note)
    return K

# ===================================================================================================================== bot-module snapshot
def snapshot_bot_modules():
    """copy app/allhz.py and app/rangemodel.py once into cache/B7_snapshot (2.1) and import them from there"""
    os.makedirs(SNAP7, exist_ok=True); out = {}; mods = {}
    for m in ('allhz', 'rangemodel'):
        src = os.path.join(lib.ROOT, 'app', m + '.py'); dst = os.path.join(SNAP7, m + '.py')
        if not os.path.exists(dst): shutil.copyfile(src, dst)
        out[m] = dict(snapshot=lib.sha256_file(dst), app_at_run=lib.sha256_file(src) if os.path.exists(src) else None)
        spec = importlib.util.spec_from_file_location(f'{m}_b7snap', dst); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        mods[m] = mod
    os.makedirs(OUTD, exist_ok=True)
    with open(os.path.join(OUTD, 'B7_snapshot.sha256'), 'w') as f:
        for m, h in out.items(): f.write(f"{h['snapshot']}  cache/B7_snapshot/{m}.py\n")
    return mods, out

# ===================================================================================================================== data
def minute_arrays(day0='2014-01-01', day1=None):
    """Bitstamp minutes as arrays (em, o, h, l, c, flag), sorted, duplicates dropped (the last kept)"""
    M = lib.minutes(day0, day1, frame=False)
    em = M['em'].astype(np.int64); o = np.argsort(em, kind='stable'); em = em[o]
    keep = np.r_[em[1:] != em[:-1], True]
    A = dict(em=em[keep])
    for k in ('o', 'h', 'l', 'c'): A[k] = M[k].astype(np.float64)[o][keep]
    A['flag'] = M['flag'].astype(np.int8)[o][keep]
    return A

def binance_arrays(day0='2017-08-17', day1=None):
    A_ = lib.store().alt('binance', lib._day(day0), lib._day(day1))
    em = A_['em'].astype(np.int64); o = np.argsort(em, kind='stable'); em = em[o]; keep = np.r_[em[1:] != em[:-1], True]
    A = dict(em=em[keep])
    for k in ('o', 'h', 'l', 'c'): A[k] = np.asarray(A_[k], np.float64)[o][keep]
    A['flag'] = np.zeros(len(A['em']), np.int8)
    return A

def synthetic_minutes(A, seed, mean_block=10.):
    """development only (2.13): a stationary bootstrap of whole UTC days of demeaned 1-minute log returns (intraday stamps, OHLC offsets
    and flags kept with their day); prices rebuilt from the first close"""
    em = A['em']; c = A['c']; day = em // 1440; d0 = day[0]; nd = int(day[-1] - d0 + 1)
    lr = np.r_[0., np.diff(np.log(c))]; lr = lr - lr.mean()
    st = np.r_[0, np.flatnonzero(np.diff(day)) + 1]; en = np.r_[st[1:], len(em)]; dd = day[st] - d0
    pos = np.full(nd, -1); pos[dd] = np.arange(len(st))
    rng = np.random.default_rng(seed); idx = np.empty(nd, np.int64); t = 0; p = 1. / mean_block
    have = np.flatnonzero(pos >= 0)
    while t < nd:
        s = rng.integers(len(have)); L = min(rng.geometric(p), nd - t)
        idx[t:t + L] = have[(s + np.arange(L)) % len(have)]; t += L
    parts = []
    for j, src in enumerate(idx):
        k = pos[src]; a, b = st[k], en[k]; parts.append((j, a, b))
    sel = np.concatenate([np.arange(a, b) for _, a, b in parts]); newday = np.concatenate([np.full(b - a, j) for j, a, b in parts])
    mod = em[sel] % 1440; em2 = (d0 + newday) * 1440 + mod
    r = lr[sel].copy(); r[0] = 0.; c2 = c[0] * np.exp(np.cumsum(r))
    lo = np.log(A['o'][sel] / c[np.maximum(sel - 1, 0)]); lh = np.log(A['h'][sel] / c[sel]); ll = np.log(A['l'][sel] / c[sel])
    o2 = np.r_[c2[0], c2[:-1]] * np.exp(np.where(np.isfinite(lo), lo, 0.))
    h2 = np.maximum(c2 * np.exp(np.where(np.isfinite(lh), lh, 0.)), np.maximum(o2, c2)); l2 = np.minimum(c2 * np.exp(np.where(np.isfinite(ll), ll, 0.)), np.minimum(o2, c2))
    return dict(em=em2.astype(np.int64), o=o2, h=h2, l=l2, c=c2, flag=A['flag'][sel])

def grid5_daily(A):
    """RV5 and its parts per UTC day (lib.rv5_daily's construction) + Garman-Klass inputs. Index: UTC day timestamps."""
    em, c, hi, lo = A['em'], A['c'], A['h'], A['l']
    k = em // 5; st = np.r_[0, np.flatnonzero(k[1:] != k[:-1]) + 1]; kb = k[st]; last = np.r_[st[1:] - 1, len(k) - 1]
    cb = c[last]; hb = np.maximum.reduceat(hi, st); lb = np.minimum.reduceat(lo, st)
    full = np.arange(kb[0], kb[-1] + 1); ix = kb - kb[0]
    cf = np.full(len(full), np.nan); cf[ix] = cb; cf = pd.Series(cf).ffill().values
    hf = np.full(len(full), np.nan); hf[ix] = hb; lf = np.full(len(full), np.nan); lf[ix] = lb
    has = np.zeros(len(full), bool); has[ix] = True
    r = np.r_[np.nan, np.diff(np.log(cf))]; day = full * 5 // 1440
    same = np.r_[False, day[1:] == day[:-1]]; same2 = np.r_[False, False, (day[2:] == day[1:-1]) & (day[1:-1] == day[:-2])]
    ar = np.abs(r); bvp = np.where(same, ar * np.r_[np.nan, ar[:-1]], 0.)
    a43 = ar ** (4. / 3.); tqp = np.where(same2, a43 * np.r_[np.nan, a43[:-1]] * np.r_[np.nan, np.nan, a43[:-2]], 0.)
    r2 = r ** 2
    df = pd.DataFrame(dict(day=day, r2=r2, rp=np.where(r > 0, r2, 0.), rn=np.where(r < 0, r2, 0.), r4=r2 * r2, bv=np.nan_to_num(bvp), tq=np.nan_to_num(tqp),
                           c=cf, h=hf, l=lf, has=has, one=np.isfinite(r)))
    g = df.groupby('day').agg(rv5=('r2', lambda v: np.nansum(v)), rsp=('rp', 'sum'), rsn=('rn', 'sum'), r4=('r4', lambda v: np.nansum(v)),
                              bvs=('bv', 'sum'), tqs=('tq', 'sum'), c=('c', 'last'), hi=('h', 'max'), lo=('l', 'min'), n5=('has', 'sum'), M=('one', 'sum'))
    g['o'] = g.c.shift(1); g = g.iloc[1:]
    M = g.M.astype(float); mu1 = math.sqrt(2 / math.pi); mu43 = 2 ** (2 / 3) * math.gamma(7 / 6) / math.gamma(.5)
    g['rq'] = M / 3 * g.r4
    g['bv'] = mu1 ** -2 * M / (M - 1) * g.bvs
    g['tq'] = M * mu43 ** -3 * M / (M - 2) * g.tqs
    th = (mu1 ** -4 + 2 * mu1 ** -2 - 5)
    g['zj'] = np.sqrt(M) * ((g.rv5 - g.bv) / g.rv5) / np.sqrt(th * np.maximum(1., g.tq / g.bv ** 2))
    g['J'] = np.where(g.zj > 3., np.maximum(g.rv5 - g.bv, 0.), 0.)
    g['C'] = g.rv5 - g.J
    u = np.log(g.hi / g.lo); cc = np.log(g.c / g.o)
    g['gk'] = .5 * u ** 2 - (2 * math.log(2) - 1) * cc ** 2
    g.index = pd.to_datetime(g.index.values * 86400, unit='s', utc=True)
    return g.drop(columns=['r4', 'bvs', 'tqs', 'M'])

def engine_days(A):
    """engine daily close (lib.daily_close('engine') convention) and engine-day high and low (minutes stamped D 00:01..D+1 00:00)"""
    em, c, hi, lo = A['em'], A['c'], A['h'], A['l']
    b = (em + 4) // 5 * 5; d = (b * 60 - 1) // 86400
    st = np.r_[0, np.flatnonzero(d[1:] != d[:-1]) + 1]; last = np.r_[st[1:] - 1, len(d) - 1]
    idx = pd.to_datetime(d[st] * 86400, unit='s', utc=True)
    return pd.DataFrame(dict(close=c[last], high=np.maximum.reduceat(hi, st), low=np.minimum.reduceat(lo, st)), index=idx)

def bars(A, step, t0=None):
    """right-closed, right-labelled bars of `step` minutes (the bar labelled L holds minutes stamped L-step+1..L); regular grid from the
    first label, close carried forward and high = low = close on empty bars. Returns (label minutes, close, high, low, has)."""
    em, c, hi, lo = A['em'], A['c'], A['h'], A['l']
    lab = (em + step - 1) // step * step
    if t0 is not None:
        m = lab >= t0; lab, c, hi, lo = lab[m], c[m], hi[m], lo[m]
    st = np.r_[0, np.flatnonzero(lab[1:] != lab[:-1]) + 1]; last = np.r_[st[1:] - 1, len(lab) - 1]
    L = lab[st]; full = np.arange(L[0], L[-1] + step, step); ix = (L - L[0]) // step
    cf = np.full(len(full), np.nan); cf[ix] = c[last]; cf = pd.Series(cf).ffill().values
    hf = np.full(len(full), np.nan); hf[ix] = np.maximum.reduceat(hi, st); lf = np.full(len(full), np.nan); lf[ix] = np.minimum.reduceat(lo, st)
    has = np.zeros(len(full), bool); has[ix] = True
    hf = np.where(has, hf, cf); lf = np.where(has, lf, cf)
    return full, cf, hf, lf, has

def rv1_from_minutes(A):
    """magnitude.daily_rv on the arrays (development path; the real run uses lib.rv1_daily and checks it)"""
    em = A['em']; lc = np.log(A['c']); day = em // 1440
    r2 = np.r_[0., np.diff(lc)] ** 2
    st = np.r_[0, np.flatnonzero(day[1:] != day[:-1]) + 1]; n = np.diff(np.r_[st, len(day)])
    s2 = np.add.reduceat(r2, st); last = A['c'][st + n - 1]
    d = pd.DataFrame(dict(c=last, rv=np.sqrt(s2)), index=pd.to_datetime(day[st] * 86400, unit='s', utc=True))
    return d[(d.c > 0) & (d.rv > 0)]

class Data:
    pass

def build_data(real=True, A=None, seed=0):
    """all B7 inputs. real=True: Bitstamp minutes; else A (synthetic minutes)."""
    D = Data(); D.real = real
    if A is None: A = minute_arrays('2014-01-01')
    D.A = A
    D.G = grid5_daily(A)
    D.G = D.G[D.G.index <= lib.LAST_FULL]
    E = engine_days(A); D.E = E[E.index <= lib.LAST_FULL]
    D.P = D.E.close
    D.rv1 = lib.rv1_daily() if real else rv1_from_minutes(A)
    D.rv1 = D.rv1[(D.rv1.index >= T('2014-01-01')) & (D.rv1.index <= lib.LAST_FULL)]
    t0h = int(T('2016-01-01').value // 60_000_000_000)
    D.H = bars(A, 60, t0h); D.B5 = bars(A, 5, t0h)
    if real:
        R = lib.rv5_daily(); R = R[(R.index >= D.G.index[0]) & (R.index <= lib.LAST_FULL)]
        j = D.G.index.intersection(R.index)
        dmax = float(np.nanmax(np.abs(D.G.rv5.reindex(j).values / R.rv5.reindex(j).values - 1)))
        if dmax > 1e-10: raise RuntimeError(f'RV5 here differs from lib.rv5_daily: {dmax}')
        pe = lib.daily_close('engine'); jj = D.P.index.intersection(pe.index)
        if float(np.max(np.abs(D.P.reindex(jj).values / pe.reindex(jj).values - 1))) > 1e-12: raise RuntimeError('engine close differs from lib.daily_close')
        D.checks = dict(rv5_vs_lib_max_rel=dmax, rv5_days=len(j), engine_close_days=len(jj))
    return D

def covariates(D):
    """j1 / j2 inputs and the funding series (point in time: values known at the end of day t)"""
    cmf = lib.cm(lag_days=1)
    X = pd.DataFrame(index=D.G.index)
    for col, nm in (('TxCnt', 'dl_tx'), ('AdrActCnt', 'dl_adr')):
        s = pd.to_numeric(cmf[col], errors='coerce') if col in cmf else pd.Series(np.nan, index=cmf.index)
        s = s.reindex(X.index); X[nm] = np.log(s).diff()
    mt = lib.metrics(); oi_col = 'sum_open_interest' if 'sum_open_interest' in mt else mt.columns[0]
    oi = pd.to_numeric(mt[oi_col], errors='coerce'); oi = oi[oi > 0]
    oid = oi.groupby(oi.index.floor('D')).last(); X['dl_oi'] = np.log(oid).diff().reindex(X.index)
    fd = lib.funding_daily(); fd = fd[fd.index >= T('2020-01-01')]
    X['fund'] = fd.reindex(X.index); X['afund'] = X.fund.abs()
    pr = lib.premium(); prd = pr.close.groupby(pr.index.floor('D')).last()
    X['prem'] = prd.reindex(X.index); X['aprem'] = X.prem.abs()
    cm_end = cmf['TxCnt'].dropna().index.max() if 'TxCnt' in cmf else None
    return X, cm_end

# ===================================================================================================================== evaluation helpers
def wmask(idx, win, H, unit='D'):
    """origins scored in window [a, b] (2.3 rule 1): a <= t <= b - H (days) or, for sub-day origins (unit 'h' / 'min'), t + H <= b + 1 day"""
    idx = pd.DatetimeIndex(idx); a, b = win
    if unit == 'D':
        m = np.asarray((idx >= a) & (idx <= b - pd.Timedelta(int(H), 'D')))
        if m.any(): lib.check_origins(idx[m], H, b)
    else:
        end = b + pd.Timedelta(days=1); m = np.asarray((idx >= a) & (idx + pd.Timedelta(int(H), unit) <= end))
        if m.any(): lib.check_origins(idx[m], H, end, unit)
    return m

def fb_ci(x, key, level=.90):
    """mean of a dependent series with its fixed-b HAC (b = 0.1) two-sided CI (the KV critical value at (1+level)/2), 2.8"""
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    if len(x) < 10: return dict(mean=float(np.mean(x)) if len(x) else None, lo=None, hi=None, se=None, n=len(x))
    r = LS.fixedb_t(x, key=key); cv = LS.kv_cv(.1, (1 + level) / 2)
    return dict(mean=r['mean'], lo=r['mean'] - cv * r['se'], hi=r['mean'] + cv * r['se'], se=r['se'], n=len(x), cv=cv)

def fb_upper_p(x, margin, key):
    """non-inferiority: H0 mean(x) >= margin vs mean(x) < margin (fixed-b HAC, b = 0.1); p from the simulated fixed-b limit and the one-sided
    95% upper bound of the mean (KV critical value)"""
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    r = LS.fixedb_t(margin - x, key=key)
    ub = float(np.mean(x) + LS.kv_cv(.1, .95) * r['se'])
    return dict(p=float(r['p_one']), ub=ub, mean=float(np.mean(x)), t=float(r['t']), n=len(x))

def p_less(x, margin, key):
    """p of H0: mean(x) >= margin (one-sided, small p = mean below margin): fixed-b t of (margin - x)"""
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    r = LS.fixedb_t(margin - x, key=key)
    return float(r['p_one'])

def jsafe(o):
    if isinstance(o, dict): return {str(k): jsafe(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [jsafe(v) for v in o]
    if isinstance(o, (np.floating, float)):
        v = float(o); return v if np.isfinite(v) else None
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.bool_,)): return bool(o)
    if isinstance(o, np.ndarray): return jsafe(o.tolist())
    if isinstance(o, (pd.Timestamp,)): return str(o)
    return o

# ===================================================================================================================== B7.1 volatility forecasters
def har_frame(D, rvs, h, cal=True, start='2016-01-01'):
    """magnitude.features / target on a (c, rv) frame: rows as lib._har_benchmark (X complete, thr known, from 2016-01-01)"""
    MG = lib.snap('magnitude')
    Dd = pd.DataFrame(dict(c=D.G.c, rv=rvs)).dropna(); Dd = Dd[(Dd.c > 0) & (Dd.rv > 0)]
    X = MG.features(Dd, cal); y, thr, now = MG.target(Dd, h)
    ok = X.notna().all(1) & thr.notna() & (X.index >= T(start))
    return X[ok], now[ok]

def walk_ols(Xv, yv, h, refit=REFIT, min_train=MINTRAIN, smear=True, resid=False):
    """lib._walk_lstsq's arithmetic (fit on rows [0, i-h), refit every 90 rows from 730) with the fit's residuals kept (QRS needs them)"""
    N = len(Xv); pred = np.full(N, np.nan); fac = np.full(N, np.nan); fit_at = np.full(N, -1, np.int64); R = {}
    i = min_train
    while i < N:
        n = i - h; A = np.c_[np.ones(n), Xv[:n]]; kl = np.isfinite(yv[:n]) & np.all(np.isfinite(A), 1)
        wl = np.linalg.lstsq(A[kl], yv[:n][kl], rcond=None)[0]; e = yv[:n][kl] - A[kl] @ wl
        te = slice(i, min(i + refit, N)); B = np.c_[np.ones(te.stop - te.start), Xv[te]]
        pred[te] = B @ wl; fac[te] = float(np.mean(np.exp(2 * e))) if smear else 1.; fit_at[te] = i
        if resid: R[i] = e
        i += refit
    return pred, fac, fit_at, R

def ref_har(D, h, smear=True):
    X, now = har_frame(D, np.sqrt(D.G.rv5), h)
    ly = np.log(now.shift(-h)).values
    pred, fac, s_, fit_at, lg = lib._walk_lstsq(X.values, ly, None, h, REFIT, MINTRAIN, smear)
    out = pd.DataFrame(dict(logvol=pred, var_unc=np.exp(2 * pred), smear=fac, s=s_, fit_row=fit_at), index=X.index)
    out['var_bc'] = out.var_unc * out.smear; out['realized'] = (now.shift(-h) ** 2).values; out['ly'] = ly
    out.attrs['refits'] = lg
    return out, X, now

def sigma_hat_h(D, h, ref=None):
    """2.5: the h-day sigma-hat: sqrt(har5_cal_bc h-day variance) from the switch date, EWMA sigma x sqrt(h) before (per day of D.P)"""
    if ref is None: ref = ref_har(D, h)[0]
    e = lib.ewma_sigma(D.P) * math.sqrt(h)
    hv = np.sqrt(ref.var_bc.dropna()); sw = hv.index[0]
    s = e.copy(); m = s.index >= sw; s[m] = hv.reindex(s.index[m]).values
    return s, sw

def rolling_vol_mean(v, w): return v.rolling(w).mean()

def b71_features(D, rows, cov=None):
    """per-arm regressors on the reference's rows (log-vol scale, as magnitude.features): dict arm -> DataFrame"""
    G = D.G; dw = pd.Series(G.index.dayofweek, index=G.index)
    wk = ((dw + 1) % 7 >= 5).astype(float); mo = (dw == 6).astype(float)
    def har3(v):  # v: a volatility-type series (sqrt of a variance)
        return pd.DataFrame(dict(d=np.log(v), w=np.log(v.rolling(5).mean()), m=np.log(v.rolling(22).mean())))
    F = {}
    rv1 = D.rv1.rv.reindex(G.index)
    F['b'] = pd.concat([har3(rv1), pd.DataFrame(dict(wknd=wk, mon=mo))], axis=1)
    sv = np.sqrt(G.rv5); base = pd.concat([har3(sv), pd.DataFrame(dict(wknd=wk, mon=mo))], axis=1)
    q = np.sqrt(G.rq) / G.rv5
    F['c'] = base.assign(hq=q * np.log(sv))
    F['d'] = pd.DataFrame(dict(dp=np.log(np.sqrt(np.maximum(G.rsp, 1e-14))), dn=np.log(np.sqrt(np.maximum(G.rsn, 1e-14))), w=base.w, m=base.m, wknd=wk, mon=mo))
    sc = np.sqrt(np.maximum(G.C, 1e-14)); Jp = G.J * 1e4
    F['e'] = pd.DataFrame(dict(cd=np.log(sc), cw=np.log(sc.rolling(5).mean()), cm=np.log(sc.rolling(22).mean()),
                               jd=np.log1p(Jp), jw=np.log1p(Jp.rolling(5).mean()), jm=np.log1p(Jp.rolling(22).mean()), wknd=wk, mon=mo))
    gk = np.sqrt(np.maximum(G.gk, 1e-14))
    F['k'] = pd.concat([har3(gk), pd.DataFrame(dict(wknd=wk, mon=mo))], axis=1)
    if cov is not None:
        tgt = (dw + 1) % 7; wd = pd.DataFrame({f'wd{j}': (tgt == j).astype(float) for j in range(6)})
        Z = pd.concat([har3(sv), wd, cov[['dl_tx', 'dl_adr', 'dl_oi', 'fund', 'afund', 'prem', 'aprem']]], axis=1)
        F['j2'] = Z.copy()
        Z1 = Z.copy(); af = Z1.fund.notna().astype(float); ao = Z1.dl_oi.notna().astype(float)
        for c_ in ('fund', 'afund', 'prem', 'aprem'): Z1[c_] = Z1[c_].fillna(0.)
        Z1['dl_oi'] = Z1.dl_oi.fillna(0.); Z1['av_fund'] = af; Z1['av_oi'] = ao
        F['j1'] = Z1
    return {k: v.reindex(rows) for k, v in F.items()}

# ---------------------------------------------------------------- GARCH(1,1) and EGARCH(1,1) (Gaussian QML, returns in percent)
@njit(cache=False)
def _garch_ll(x, r, s0):
    mu = x[0]; om = x[1]; al = x[2]; be = x[3]; v = s0; ll = 0.
    for t in range(len(r)):
        e = r[t] - mu
        if v <= 1e-12: v = 1e-12
        ll += -0.5 * (math.log(2. * math.pi) + math.log(v) + e * e / v)
        v = om + al * e * e + be * v
    return ll

@njit(cache=False)
def _garch_filter(x, r, s0):
    """v[t] = the conditional variance of r[t] given r[:t]; returns v (len n+1: the last is the one-step forecast after r[n-1])"""
    mu = x[0]; om = x[1]; al = x[2]; be = x[3]; n = len(r); v = np.empty(n + 1); v[0] = s0
    for t in range(n):
        e = r[t] - mu; v[t + 1] = om + al * e * e + be * v[t]
    return v

def garch_fit(r):
    r = np.asarray(r, float); s0 = float(r.var()); m = float(r.mean())
    def f(x):
        if x[2] + x[3] >= .9999: return 1e10
        v = -_garch_ll(np.asarray(x), r, s0); return v if np.isfinite(v) else 1e10
    bnds = [(-2., 2.), (1e-6, 10 * s0), (0., .5), (0., .9999)]; best = None
    for al in (.03, .08, .15):
        for be in (.80, .90, .95):
            if al + be >= .999: continue
            x0 = np.array([m, max(s0 * (1 - al - be), 1e-4), al, be])
            try: res = sopt.minimize(f, x0, method='L-BFGS-B', bounds=bnds, options=dict(maxiter=2000))
            except Exception: continue
            if best is None or res.fun < best.fun: best = res
    x = best.x
    return dict(x=x, ll=-float(best.fun), s0=s0, persistence=float(x[2] + x[3]))

# EGARCH likelihood, exact score and invertibility check: ported from b_D13.py (_eg_ll_score, _eg_filter_check; batch D13 fix round)
@njit(cache=False)
def _eg_ll_score(x, r, s0):
    mu = x[0]; om = x[1]; al = x[2]; ga = x[3]; be = x[4]; n = len(r); ll = np.empty(n); G = np.zeros((n, 5)); lv = s0; c = math.sqrt(2. / math.pi)
    D = np.zeros(5); dz = np.zeros(5)
    for t in range(n):
        if lv > 50.:
            lv = 50.; D[:] = 0.
        if lv < -50.:
            lv = -50.; D[:] = 0.
        e = math.exp(-lv / 2.); z = (r[t] - mu) * e; ll[t] = -0.5 * (math.log(2. * math.pi) + lv + z * z)
        for i in range(5): dz[i] = -0.5 * z * D[i]
        dz[0] -= e
        for i in range(5): G[t, i] = -0.5 * D[i] - z * dz[i]
        sg = 1. if z > 0 else (-1. if z < 0 else 0.); k = al * sg + ga
        Dn0 = k * dz[0] + be * D[0]; Dn1 = 1. + k * dz[1] + be * D[1]; Dn2 = (abs(z) - c) + k * dz[2] + be * D[2]
        Dn3 = z + k * dz[3] + be * D[3]; Dn4 = lv + k * dz[4] + be * D[4]
        D[0] = Dn0; D[1] = Dn1; D[2] = Dn2; D[3] = Dn3; D[4] = Dn4
        lv = om + al * (abs(z) - c) + ga * z + be * lv
    return ll, G

@njit(cache=False)
def _eg_filter_check(x, r, s0):
    mu = x[0]; om = x[1]; al = x[2]; ga = x[3]; be = x[4]; n = len(r); lv = s0; c = math.sqrt(2. / math.pi); acc = 0.; hit = 0
    for t in range(n):
        if lv > 50.:
            lv = 50.; hit = 1
        if lv < -50.:
            lv = -50.; hit = 1
        z = (r[t] - mu) / math.exp(lv / 2.); d = abs(be - .5 * (al * abs(z) + ga * z))
        acc += math.log(d if d > 1e-300 else 1e-300)
        lv = om + al * (abs(z) - c) + ga * z + be * lv
    return acc / n, hit

@njit(cache=False)
def _eg_filter(x, r, s0):
    """lv[t] = log conditional variance of r[t]; len n+1 (the last = the one-step forecast)"""
    mu = x[0]; om = x[1]; al = x[2]; ga = x[3]; be = x[4]; n = len(r); lv = np.empty(n + 1); lv[0] = s0; c = math.sqrt(2. / math.pi)
    for t in range(n):
        l = lv[t]
        if l > 50.: l = 50.
        if l < -50.: l = -50.
        z = (r[t] - mu) / math.exp(l / 2.); lv[t + 1] = om + al * (abs(z) - c) + ga * z + be * l
    return lv

EG_BOUNDS = [(-5., 5.), (-5., 5.), (-1., 2.), (-1., 1.), (-.999, .999)]

def egarch_fit(r):
    r = np.asarray(r, float); s0 = math.log(r.var()); m = float(r.mean())
    def fg(x):
        ll, G = _eg_ll_score(np.asarray(x, float), r, s0); v = -ll.sum()
        return (v, -G.sum(0)) if np.isfinite(v) else (1e12, np.zeros(5))
    best = None; n_adm = 0
    for al in (.05, .15, .3):
        for ga in (-.1, 0., .1):
            for be in (.85, .95, .99):
                x0 = np.clip(np.array([m, (1 - be) * s0, al, ga, be]), [b[0] for b in EG_BOUNDS], [b[1] for b in EG_BOUNDS])
                try: res = sopt.minimize(fg, x0, jac=True, method='L-BFGS-B', bounds=EG_BOUNDS, options=dict(maxiter=3000))
                except Exception: continue
                if not np.isfinite(res.fun) or res.fun >= 1e12 or np.max(np.abs(res.x - x0)) < 1e-7: continue
                ly, hit = _eg_filter_check(res.x, r, s0)
                if ly >= 0 or hit: continue
                n_adm += 1
                if best is None or res.fun < best.fun: best = res
    if best is None: return dict(ok=False, s0=s0)
    return dict(ok=True, x=best.x, ll=-float(best.fun), s0=s0, n_admissible=n_adm)

def garch_forecasts(D, rows, h, kind, seed):
    """walk-forward GARCH / EGARCH h-day variance forecasts (fraction^2) on the reference rows; refit at rows 730, 820, ... on returns
    from 2016-01-01 to the refit row's day"""
    c = D.G.c; r_all = np.log(c).diff() * 100.
    r_all = r_all[r_all.index >= T('2016-01-01')].dropna()
    N = len(rows); out = np.full(N, np.nan); fits = []; rng = np.random.default_rng(seed); Z = rng.standard_normal((2000, max(h - 1, 1)))
    pos = r_all.index.get_indexer(rows)
    i = MINTRAIN
    while i < N:
        te = np.arange(i, min(i + REFIT, N)); d_fit = rows[i]
        rf = r_all[r_all.index <= d_fit].values
        last = rows[te[-1]]; rr = r_all[r_all.index <= last].values
        if kind == 'g':
            fit = garch_fit(rf); x = fit['x']; v = _garch_filter(x, rr, fit['s0'])
            # v[k] = variance of r_all[k] given the past; the forecast made at the end of day t (index p) for day t+1 is v[p+1]
            vb = v[pos[te] + 1]; pers = x[2] + x[3]; ubar = x[1] / max(1 - pers, 1e-6)
            tot = np.zeros(len(te))
            for k in range(1, h + 1): tot += ubar + pers ** (k - 1) * (vb - ubar)
            out[te] = tot / 1e4
            fits.append(dict(row=int(i), day=str(d_fit.date()), mu=x[0], omega=x[1], alpha=x[2], beta=x[3], persistence=pers, ll=fit['ll'],
                             ratio_rv5_r2=float(D.G.rv5[(D.G.index >= T('2016-01-01')) & (D.G.index <= d_fit)].mean() / np.mean((rf / 100) ** 2))))
        else:
            fit = egarch_fit(rf)
            carried = False
            if not fit['ok']:
                prev = next((q for q in reversed(fits) if q.get('ok')), None)
                if prev is None:
                    fits.append(dict(row=int(i), day=str(d_fit.date()), ok=False)); i += REFIT; continue
                fit = dict(ok=True, x=np.array([prev['mu'], prev['omega'], prev['alpha'], prev['gamma'], prev['beta']]), s0=math.log(rf.var()), ll=None, n_admissible=0); carried = True
            x = fit['x']; lv = _eg_filter(x, rr, fit['s0']); l1 = lv[pos[te] + 1]
            tot = np.exp(l1)
            if h > 1:
                cst = math.sqrt(2 / math.pi); L = np.repeat(l1[:, None], Z.shape[0], 1)
                for k in range(1, h):
                    z = Z[:, k - 1][None, :]; L = x[1] + x[2] * (np.abs(z) - cst) + x[3] * z + x[4] * np.clip(L, -50, 50)
                    tot = tot + np.exp(L).mean(1)
            out[te] = tot / 1e4
            fits.append(dict(row=int(i), day=str(d_fit.date()), ok=True, carried=carried, mu=x[0], omega=x[1], alpha=x[2], gamma=x[3], beta=x[4], ll=fit['ll'], n_admissible=fit['n_admissible'],
                             ratio_rv5_r2=float(D.G.rv5[(D.G.index >= T('2016-01-01')) & (D.G.index <= d_fit)].mean() / np.mean((rf / 100) ** 2))))
        i += REFIT
    return out, fits

# ---------------------------------------------------------------- BOA (Wintenberger 2017, multiple learning rates), delayed feedback
def boa(F, rv, h, disc=.99):
    """F (n, K) variance forecasts on consecutive rows, rv (n,) the realized h-day variance; the loss of row s enters at row s + h.
    Gradient trick on QLIKE: expert loss g * f_j with g = dQLIKE/df at the combined forecast. Returns the combined forecast and weights."""
    n, K = F.shape; pi = np.full(K, 1. / K); Lc = np.zeros(K); V = np.zeros(K); E = 0.; eta = None
    pred = np.full(n, np.nan); W = np.full((n, K), np.nan)
    for t in range(n):
        s = t - h
        if s >= 0 and np.isfinite(pred[s]) and np.isfinite(rv[s]) and np.all(np.isfinite(F[s])):
            g = (1. / pred[s]) * (1. - rv[s] / pred[s]); r = g * (pred[s] - F[s])          # regret of each expert (linearized)
            E = max(E, float(np.max(np.abs(r))))
            V = disc * V + r * r
            et0 = eta if eta is not None else np.minimum(1. / (2 * E), np.sqrt(np.log(K) / np.maximum(V, 1e-300)))
            Lc = disc * Lc + (-r + et0 * r * r)
            eta = np.minimum(1. / (2 * E), np.sqrt(np.log(K) / np.maximum(V, 1e-300)))
        if not np.all(np.isfinite(F[t])): continue
        if eta is None: w = pi.copy()
        else:
            lw = np.log(pi) + np.log(eta) - eta * Lc; lw -= lw.max(); w = np.exp(lw); w /= w.sum()
        W[t] = w; pred[t] = float(w @ F[t])
    return pred, W

# ---------------------------------------------------------------- GBM (2.8 settings) on log RV5
def walk_gbm(X, ylogvar, h):
    from sklearn.ensemble import HistGradientBoostingRegressor as HGB
    Xv = np.asarray(X, float); N = len(Xv); pred = np.full(N, np.nan); fac = np.full(N, np.nan)
    i = MINTRAIN
    while i < N:
        n = i - h; k = np.isfinite(ylogvar[:n])
        # an input that does not exist in the training rows yet (all missing or constant) is left out of this fit
        cols = [j for j in range(Xv.shape[1]) if len(np.unique(Xv[:n][k][:, j][np.isfinite(Xv[:n][k][:, j])])) >= 2]
        m = HGB(**LS.GBM).fit(Xv[:n][k][:, cols], ylogvar[:n][k]); e = ylogvar[:n][k] - m.predict(Xv[:n][k][:, cols])
        te = slice(i, min(i + REFIT, N)); pred[te] = m.predict(Xv[te][:, cols]); fac[te] = float(np.mean(np.exp(e)))
        i += REFIT
    return pred, fac

def b71_forecasts(D, h, cov=None, seed=0, arms=None):
    """all B7.1 variance forecasts at horizon h on the reference rows: dict name -> array; plus the frame of the reference"""
    ref, X, now = ref_har(D, h, True)
    rows = ref.index; ly = ref.ly.values
    F = b71_features(D, rows, cov)
    f = dict(ref=ref.var_bc.values, har5_cal=ref.var_unc.values); info = dict(refits=ref.attrs['refits'])
    want = set(arms or ['b', 'c', 'd', 'e', 'g', 'g2', 'k', 'h', 'i', 'j1', 'j2'])
    need = set(want)
    if want & {'h', 'i'}: need |= {'b', 'c', 'd', 'e', 'g', 'k'}
    for a in ('b', 'c', 'd', 'e', 'k', 'j1'):
        if a in need and a in F:
            pred, fac, fit_at, _ = walk_ols(F[a].values, ly, h); f[a] = np.exp(2 * pred) * fac
            info[f'smear_{a}'] = [float(x) for x in pd.Series(fac).dropna().unique()]
    if 'g' in need: f['g'], info['fits_g'] = garch_forecasts(D, rows, h, 'g', seed)
    if 'g2' in need: f['g2'], info['fits_g2'] = garch_forecasts(D, rows, h, 'eg', seed)
    if want & {'h', 'i'}:
        M = np.c_[f['b'], f['c'], f['d'], f['e'], f['g'], f['k']]
        f['h'] = M.mean(1)
        f['i'], Wb = boa(M, ref.realized.values, h)
        info['boa_weights_last'] = dict(zip(['b', 'c', 'd', 'e', 'g', 'k'], [float(x) for x in Wb[np.flatnonzero(np.all(np.isfinite(Wb), 1))[-1]]]))
        info['boa_weights_mean'] = dict(zip(['b', 'c', 'd', 'e', 'g', 'k'], [float(x) for x in np.nanmean(Wb, 0)]))
    if 'j2' in need and 'j2' in F:
        pj, fj = walk_gbm(F['j2'].values, 2 * ly, h); f['j2'] = np.exp(pj) * fj
        info['smear_j2'] = [float(x) for x in pd.Series(fj).dropna().unique()]
    return f, ref, info

def mag1dcal_var(D, rows):
    """the bot's mag_1d_cal HAR level on rv1 (walk().pred, no correction), squared, as a 1-day variance (level mismatch: reported only)"""
    MG = lib.snap('magnitude'); W = MG.walk(D.rv1, 1, cal=True)
    return (W.pred ** 2).reindex(rows).values

def eval_race(f, realized, rows, names, win, h, key_of, seed, ref='ref', mcs_names=None, mcs_key=None):
    """QLIKE / MSE log, relative gain, DM-HLN vs the reference and the MCS on the common scored origins of a window"""
    m = wmask(rows, win, h) & np.isfinite(realized) & np.isfinite(f[ref])
    for a in names: m &= np.isfinite(f[a])
    out = dict(n=int(m.sum()), window=[str(win[0].date()), str(win[1].date())], arms={})
    if m.sum() < 30: out['note'] = 'too few origins'; return out
    rv = realized[m]; ql = {a: LS.qlike(rv, f[a][m]) for a in [ref] + list(names)}
    ms = {a: (np.log(rv) - np.log(f[a][m])) ** 2 for a in [ref] + list(names)}
    out['ref_qlike'] = float(ql[ref].mean()); out['ref_mse_log'] = float(ms[ref].mean())
    for a in names:
        d = ql[ref] - ql[a]; dm = LS.dm_hln(d, h=h, key=key_of(a))
        out['arms'][a] = dict(qlike=float(ql[a].mean()), gain=float(1 - ql[a].mean() / ql[ref].mean()), mse_log=float(ms[a].mean()),
                              mse_gain=float(1 - ms[a].mean() / ms[ref].mean()), dm_stat=dm['stat'], dm_p=dm['p_one'], d_mean=float(d.mean()))
    mn = mcs_names if mcs_names is not None else [ref] + list(names)
    L = np.c_[[ql[a] for a in mn]].T
    mc = LS.mcs(L, alpha=.10, B=5000, seed=seed, key=mcs_key)
    out['mcs'] = dict(included=[mn[i] for i in range(len(mn)) if mc['p'][i] >= .10], p=dict(zip(mn, [float(x) for x in mc['p']])), block=mc['block'])
    out['_d'] = {a: pd.Series(ql[ref] - ql[a], index=rows[m]) for a in names}
    out['_ql'] = {a: pd.Series(ql[a], index=rows[m]) for a in [ref] + list(names)}
    return out

def run_b71(D, K, cov, cm_end, seed, binance_fn=None):
    log('B7.1: forecasts')
    R = dict(h={}, info={})
    key_of = lambda a: K[f'B7.1-{a}']
    for h in (1, 7):
        f, ref, info = b71_forecasts(D, h, cov, seed)
        rows = ref.index; rv = ref.realized.values
        if cm_end is not None:
            for a in ('j1', 'j2'): f[a] = np.where(rows <= cm_end + pd.Timedelta(days=1), f[a], np.nan)
        if h == 1: f['mag_1d_cal_rv1'] = mag1dcal_var(D, rows)
        res = dict(windows={}, j_windows={}, n_rows=len(rows), first_forecast=str(rows[np.flatnonzero(np.isfinite(f['ref']))[0]].date()))
        main = B71_FULL
        for w, win in WIN.items():
            e = eval_race(f, rv, rows, main, win, h, key_of, seed + h, mcs_key=K['B7.1-b'])
            # reported beside: har5_cal (uncorrected) and the bot's mag_1d_cal on rv1, vs the reference, on the same origins
            m = wmask(rows, win, h) & np.isfinite(rv) & np.isfinite(f['ref'])
            for a in main: m &= np.isfinite(f[a])
            for extra in ('har5_cal', 'mag_1d_cal_rv1'):
                if extra in f and m.sum() > 30 and np.all(np.isfinite(f[extra][m])):
                    q = LS.qlike(rv[m], f[extra][m]); e.setdefault('reported', {})[extra] = dict(qlike=float(q.mean()), gain=float(1 - q.mean() / LS.qlike(rv[m], f['ref'][m]).mean()))
            sm = ref.smear.values[m]; s_ = ref.s.values[m]
            e['ref_smear_mean'] = float(np.nanmean(sm)) if m.any() else None; e['ref_s_mean'] = float(np.nanmean(s_)) if m.any() else None
            res['windows'][w] = e
        jw = dict(S1=J_S1, S2=S2, S3=(S3[0], min(S3[1], cm_end) if cm_end is not None else S3[1]))
        for w, win in jw.items():
            e = eval_race(f, rv, rows, ['j1', 'j2'], win, h, key_of, seed + 10 + h, mcs_key=K['B7.1-j2'])
            if e.get('n', 0) >= 30:
                m = wmask(rows, win, h) & np.isfinite(rv) & np.isfinite(f['ref']) & np.isfinite(f['j1']) & np.isfinite(f['j2'])
                d = LS.qlike(rv[m], f['j1'][m]) - LS.qlike(rv[m], f['j2'][m]); dm = LS.dm_hln(d, h=h, key=K['B7.1-j2'])
                e['j2_vs_j1'] = dict(d_mean=float(d.mean()), dm_stat=dm['stat'], dm_p=dm['p_one'], gain=float(d.mean() / LS.qlike(rv[m], f['j1'][m]).mean()))
            res['j_windows'][w] = e
        # PBO over the 9 full-span arms on S1 + S2 (CSCV, 16 blocks; performance = -QLIKE)
        m = (wmask(rows, S1, h) | wmask(rows, S2, h)) & np.isfinite(rv)
        for a in main: m &= np.isfinite(f[a])
        Mx = np.c_[[-LS.qlike(rv[m], f[a][m]) for a in main]].T
        res['pbo'] = dict(pbo=LS.pbo_cscv(Mx, 16, key=K['B7.1-b'])['pbo'], n=int(m.sum()), arms=main)
        res['info'] = info; res['_f'] = f; res['_rows'] = rows; res['_rv'] = rv
        R['h'][h] = res
    R['cm_end'] = str(cm_end) if cm_end is not None else None
    # mag_1d hit rate vs its base rate (secondary metric): magnitude.grade on the windows (the binary source on rv1)
    MG = lib.snap('magnitude'); W1 = MG.walk(D.rv1, 1)
    R['mag_1d_hit'] = {w: MG.grade(W1[wmask(W1.index, win, 1)], 1) for w, win in WIN.items()}
    return R

# ===================================================================================================================== B7.2 tail models (VaR, ES)
TAUS2 = (.01, .025, .975, .99)
TAUS2_LIT = (.05, .10, .90, .95)
CELLS2 = [('L', .01), ('L', .025), ('R', .99), ('R', .975)]

def wf_schedule(N, h, refit=REFIT, min_train=MINTRAIN):
    """(fit row i, training rows [0, i - h), block [i, i + refit)) on consecutive daily rows"""
    out = []; i = min_train
    while i < N: out.append((i, i - h, slice(i, min(i + refit, N)))); i += refit
    return out

def t_quant_es(df, loc, sc, tau):
    x = sst.t.ppf(tau, df); f = sst.t.pdf(x, df)
    if tau < .5: es = -(df + x * x) / (df - 1) * f / tau
    else: es = (df + x * x) / (df - 1) * f / (1 - tau)
    return loc + sc * x, loc + sc * es

def gpd_fit(exc):
    """GPD (xi, beta) by ML (scipy, loc 0); xi capped at 0.95 so that the ES exists"""
    try:
        xi, _, be = sst.genpareto.fit(exc, floc=0.)
        if not (np.isfinite(xi) and np.isfinite(be) and be > 0): raise ValueError
    except Exception:
        m = exc.mean(); v = exc.var(); xi = .5 * (1 - m * m / v); be = .5 * m * (m * m / v + 1)
    return float(min(xi, .95)), float(be)

def evt_tail(L, p_tail=.075):
    """McNeil-Frey on losses L (larger = worse): threshold u = the 92.5% quantile, GPD on the excesses"""
    L = np.asarray(L, float); L = L[np.isfinite(L)]; n = len(L); u = float(np.quantile(L, 1 - p_tail)); exc = L[L > u] - u; k = len(exc)
    xi, be = gpd_fit(exc)
    return dict(u=u, xi=xi, beta=be, k=k, n=n)

def evt_var_es(t, p):
    """VaR and ES of the losses at tail probability p (< k/n)"""
    u, xi, be, k, n = t['u'], t['xi'], t['beta'], t['k'], t['n']; a = n / k * p
    var = u - be * math.log(a) if abs(xi) < 1e-8 else u + be / xi * (a ** (-xi) - 1)
    es = var / (1 - xi) + (be - xi * u) / (1 - xi)
    return var, es

def evt_cdf_loss(t, Lsorted, x):
    """P(L <= x) for a component: empirical below the threshold, GPD above (vectorized over x)"""
    x = np.asarray(x, float); n = t['n']; k = t['k']; u = t['u']; xi = t['xi']; be = t['beta']
    emp = np.searchsorted(Lsorted, x, side='right') / n
    y = np.maximum(x - u, 0.)
    tail = 1 - k / n * (np.maximum(1 + xi * y / be, 1e-300) ** (-1 / xi) if abs(xi) > 1e-8 else np.exp(-y / be))
    return np.where(x > u, tail, emp)

def hmm2_fit(x, iters=200, tol=1e-8):
    """2-state Gaussian HMM by EM (scaled forward-backward); returns params and the smoothed state probabilities"""
    x = np.asarray(x, float); n = len(x); v = x.var(); mu = np.array([0., 0.]); var = np.array([.5 * v, 2. * v])
    A = np.array([[.95, .05], [.10, .90]]); p0 = np.array([.8, .2]); llp = -np.inf
    for it in range(iters):
        B = np.exp(-.5 * (x[:, None] - mu) ** 2 / var) / np.sqrt(2 * np.pi * var) + 1e-300
        al = np.empty((n, 2)); c = np.empty(n); a = p0 * B[0]; c[0] = a.sum(); al[0] = a / c[0]
        for t in range(1, n):
            a = (al[t - 1] @ A) * B[t]; c[t] = a.sum(); al[t] = a / c[t]
        be = np.empty((n, 2)); be[-1] = 1.
        for t in range(n - 2, -1, -1):
            be[t] = (A @ (B[t + 1] * be[t + 1])) / c[t + 1]
        g = al * be; g /= g.sum(1, keepdims=True)
        xi_ = (al[:-1, :, None] * A[None] * (B[1:] * be[1:])[:, None, :]) / c[1:, None, None]
        A = xi_.sum(0) / g[:-1].sum(0)[:, None]; A /= A.sum(1, keepdims=True); p0 = g[0]
        w = g.sum(0); mu = (g * x[:, None]).sum(0) / w; var = np.maximum((g * (x[:, None] - mu) ** 2).sum(0) / w, 1e-6)
        ll = np.log(c).sum()
        if abs(ll - llp) < tol: break
        llp = ll
    s = int(np.argmax(var))
    return dict(mu=mu, var=var, A=A, p0=p0, stress=s, ll=float(ll), iters=it + 1), g

def hmm2_filter(x, P):
    """filtered state probabilities with fixed parameters (NaN observations skipped: the prediction step only)"""
    mu, var, A = P['mu'], P['var'], P['A']; n = len(x); al = np.empty((n, 2)); a = P['p0'].copy()
    for t in range(n):
        if np.isfinite(x[t]):
            b = np.exp(-.5 * (x[t] - mu) ** 2 / var) / np.sqrt(2 * np.pi * var) + 1e-300; a = a * b; a /= a.sum()
        al[t] = a; a = a @ A
    return al

def mix_quantile(comps, w_s, tau, lo=-60., hi=60.):
    """quantile at tau of the mixture w_s F_stress + (1 - w_s) F_calm of z; comps = (stress, calm), each a dict with the two EVT tails and
    the sorted pool; vectorized over w_s"""
    w_s = np.asarray(w_s, float); a = np.full(len(w_s), lo); b = np.full(len(w_s), hi)
    def F(cp, x):
        # P(z <= x): left tail by the loss L = -z, right tail by z, the (posterior-weighted) empirical CDF in between
        zs = cp['z']; k = np.searchsorted(zs, x, side='right'); emp = np.where(k > 0, cp['cw'][np.maximum(k - 1, 0)], 0.)
        tl, tr = cp['L'], cp['R']
        def g(y, t): return np.maximum(1 + t['xi'] * y / t['beta'], 1e-300) ** (-1 / t['xi']) if abs(t['xi']) > 1e-8 else np.exp(-y / t['beta'])
        Fl = tl['share'] * g(np.maximum(-x - tl['u'], 0.), tl); Fr = 1 - tr['share'] * g(np.maximum(x - tr['u'], 0.), tr)
        return np.where(-x > tl['u'], Fl, np.where(x > tr['u'], Fr, emp))
    for _ in range(60):
        m = (a + b) / 2; v = w_s * F(comps[0], m) + (1 - w_s) * F(comps[1], m)
        le = v < tau; a = np.where(le, m, a); b = np.where(le, b, m)
    return (a + b) / 2

def evt_comp(z):
    zs = np.sort(z[np.isfinite(z)]); return dict(z=zs, L=evt_tail(-zs), R=evt_tail(zs), n=len(zs))

def wquantile(x, w, q):
    o = np.argsort(x); xs = x[o]; cw = np.cumsum(w[o]); cw = cw / cw[-1]
    return float(xs[min(np.searchsorted(cw, q), len(xs) - 1)])

def gpd_fit_w(y, w):
    """GPD (xi, beta) on excesses y by weighted ML (loc 0); xi in [-0.5, 0.95]"""
    xi0, be0 = gpd_fit(y)
    def nll(th):
        xi, lb = th; be = math.exp(lb); t = 1 + xi * y / be
        if np.any(t <= 0): return 1e12
        return -np.sum(w * (-lb - (1 + 1 / xi) * np.log(t))) if abs(xi) > 1e-8 else -np.sum(w * (-lb - y / be))
    r_ = sopt.minimize(nll, [min(max(xi0, -.4), .9), math.log(be0)], method='L-BFGS-B', bounds=[(-.5, .95), (math.log(be0) - 5, math.log(be0) + 5)])
    return float(r_.x[0]), float(math.exp(r_.x[1]))

def evt_tail_w(L, w, p_tail=.075):
    """posterior-weighted McNeil-Frey tail: u = the weighted 92.5% quantile of the losses, weighted GPD on the excesses; k/n = the weight share"""
    u = wquantile(L, w, 1 - p_tail); m = L > u; xi, be = gpd_fit_w(L[m] - u, w[m])
    return dict(u=u, xi=xi, beta=be, share=float(w[m].sum() / w.sum()))

def evt_comp_w(z, w):
    ok = np.isfinite(z) & (w > 0); z = z[ok]; w = w[ok]; o = np.argsort(z); zs = z[o]; ws = w[o]; cw = np.cumsum(ws) / ws.sum()
    return dict(z=zs, cw=cw, L=evt_tail_w(-z, w), R=evt_tail_w(z, w), n=len(zs), weight=float(w.sum()))

def b72_inputs(D):
    """daily rows from 2014: engine-close h-day returns, sigma-hat (h = 1, 5, 7), CQR features"""
    P = D.P[D.P.index >= T('2014-01-01')]; idx = P.index; lp = np.log(P.values)
    Gd = D.G.reindex(idx)
    sv = np.sqrt(Gd.rv5)
    dw = pd.Series(idx.dayofweek, index=idx)
    out = dict(idx=idx, r={}, sig={}, sw={}, refs={}, Xq={})
    base = pd.DataFrame(dict(sd=sv, sw_=sv.rolling(5).mean(), sm=sv.rolling(22).mean(), sp=np.sqrt(Gd.rsp), sn=np.sqrt(Gd.rsn)), index=idx)
    for h in (1, 5, 7):
        r = np.full(len(idx), np.nan); r[:-h] = lp[h:] - lp[:-h]; out['r'][h] = r
        ref = ref_har(D, h)[0]; out['refs'][h] = ref
        s, sw = sigma_hat_h(D, h, ref); out['sig'][h] = s.reindex(idx).values; out['sw'][h] = str(sw.date())
        wk = sum(((dw + j) % 7 >= 5).astype(float) for j in range(1, h + 1)) / h
        out['Xq'][h] = base.assign(wk=wk.values)
    return out

def b72_models(D, I, seed, cov=None, horizons=((1, 'all'), (5, 'nocqr'), (7, 'cqr'))):
    """walk-forward quantiles and ES of the h-day return per arm and benchmark. Returns {h: {model: dict(q=(n,4), es=(n,4), qz=...)}}"""
    from sklearn.ensemble import HistGradientBoostingRegressor as HGB
    idx = I['idx']; N = len(idx); res = {}; diag = {}
    for h, which in horizons:
        r = I['r'][h]; sg = I['sig'][h]; z = r / sg; Xq = I['Xq'][h]
        M = {}; dg = dict(fits=[])
        sched = wf_schedule(N, h)
        def new(): return dict(q=np.full((N, 4), np.nan), es=np.full((N, 4), np.nan))
        # benchmarks: Gaussian x sigma-hat and historical 2-year simulation (every row)
        g = new(); zq = sst.norm.ppf(TAUS2)
        g['q'] = sg[:, None] * zq[None]; esz = np.array([-sst.norm.pdf(zq[0]) / .01, -sst.norm.pdf(zq[1]) / .025, sst.norm.pdf(zq[2]) / .025, sst.norm.pdf(zq[3]) / .01])
        g['es'] = sg[:, None] * esz[None]; M['gauss'] = g
        hs = new()
        for t in range(N):
            a = max(0, t - 730); b = t - h + 1       # origins s in [t - 730, t - h]: closed by the end of day t
            if b - a < 250: continue
            x = r[a:b]; x = x[np.isfinite(x)]
            if len(x) < 250: continue
            q = np.quantile(x, TAUS2); hs['q'][t] = q
            hs['es'][t] = [x[x <= q[0]].mean(), x[x <= q[1]].mean(), x[x >= q[2]].mean(), x[x >= q[3]].mean()]
        M['hist'] = hs
        if which in ('all', 'nocqr'):
            mt, me, mh = new(), new(), new(); hmm_log = []
            z1 = I['r'][1] / I['sig'][1]                       # 1-day residuals: obs of day t+1 = z1[t]
            obs = np.r_[np.nan, z1[:-1]]                        # obs[t] = the standardized return observed on day t
            for i, n_tr, blk in sched:
                zp = z[:n_tr]; zp = zp[np.isfinite(zp)]
                if len(zp) < 250: continue
                # Student t (location-scale, ML)
                df, loc, sc = sst.t.fit(zp); df = max(df, 2.05)
                qs, es = zip(*[t_quant_es(df, loc, sc, tau) for tau in TAUS2])
                mt['q'][blk] = sg[blk, None] * np.array(qs)[None]; mt['es'][blk] = sg[blk, None] * np.array(es)[None]
                # EVT (McNeil-Frey) per tail
                tl = evt_tail(-zp); tr = evt_tail(zp)
                vl1, el1 = evt_var_es(tl, .01); vl2, el2 = evt_var_es(tl, .025); vr2, er2 = evt_var_es(tr, .025); vr1, er1 = evt_var_es(tr, .01)
                me['q'][blk] = sg[blk, None] * np.array([-vl1, -vl2, vr2, vr1])[None]; me['es'][blk] = sg[blk, None] * np.array([-el1, -el2, er2, er1])[None]
                # EVT with a 2-state HMM stress probability
                ob = obs[1:i]; okb = np.isfinite(ob)              # 1-day obs of days 1..i-1 (label-closed at the refit, n = i - h)
                P_, gam = hmm2_fit(ob[okb])
                gday = np.full((N, 2), np.nan); dd = np.arange(1, i)[okb]; gday[dd] = gam      # smoothed state probabilities by day
                first = np.minimum(np.arange(n_tr) + 1, N - 1)                               # the first day of the window of origin s
                gs = gday[first]; zz = z[:n_tr]; ok = np.isfinite(zz) & np.all(np.isfinite(gs), 1)
                # components weighted by the posterior state probability of each window's first day (soft, as EM: the mixture of the
                # two components with the mean predicted probability reproduces the pooled distribution)
                comps = [evt_comp_w(zz[ok], gs[ok, s_]) for s_ in (P_['stress'], 1 - P_['stress'])]
                al = hmm2_filter(obs, P_)                         # al[t] uses obs through day t
                pred = al @ P_['A']                               # state probabilities for day t + 1
                ws = pred[blk, P_['stress']]
                qv = np.c_[[mix_quantile(comps, ws, tau) for tau in TAUS2]].T
                mh['q'][blk] = sg[blk, None] * qv
                esv = np.zeros((len(ws), 4))
                for j, tau in enumerate(TAUS2):
                    if tau < .5: us = tau * (np.arange(20) + .5) / 20
                    else: us = 1 - (1 - tau) * (np.arange(20) + .5) / 20
                    esv[:, j] = np.mean(np.c_[[mix_quantile(comps, ws, u) for u in us]], 0)
                mh['es'][blk] = sg[blk, None] * esv
                hmm_log.append(dict(row=int(i), day=str(idx[i].date()), stress_var=float(P_['var'][P_['stress']]), calm_var=float(P_['var'][1 - P_['stress']]),
                                    p_stay_stress=float(P_['A'][P_['stress'], P_['stress']]), stress_weight=float(gs[ok, P_['stress']].sum()), n=int(ok.sum()), iters=P_['iters'],
                                    mean_pred_stress=float(np.mean(ws)), stress_xi_L=comps[0]['L']['xi'], calm_xi_L=comps[1]['L']['xi']))
                dg['fits'].append(dict(row=int(i), day=str(idx[i].date()), t_df=float(df), t_loc=float(loc), t_scale=float(sc), evt_L=dict(xi=tl['xi'], beta=tl['beta'], u=tl['u'], k=tl['k']),
                                       evt_R=dict(xi=tr['xi'], beta=tr['beta'], u=tr['u'], k=tr['k'])))
            M['t'], M['evt'], M['evt_hmm'] = mt, me, mh; dg['hmm'] = hmm_log
            # quantile GBM on the CQR inputs (not conformalized)
            mq = new(); Xv = Xq.values
            for i, n_tr, blk in sched:
                k = np.isfinite(r[:n_tr]) & np.all(np.isfinite(Xv[:n_tr]), 1)
                if k.sum() < 500: continue
                okp = np.all(np.isfinite(Xv[blk]), 1)
                for j, tau in enumerate(TAUS2):
                    mdl = HGB(loss='quantile', quantile=tau, **LS.GBM).fit(Xv[:n_tr][k], r[:n_tr][k])
                    qq = np.full(blk.stop - blk.start, np.nan); qq[okp] = mdl.predict(Xv[blk][okp]); mq['q'][blk, j] = qq
            M['qgbm'] = mq
        if which in ('all', 'cqr'):
            for nm, Xc in (('cqr', Xq), ('cqr_fund', Xq.assign(fund=cov['fund'].reindex(idx).fillna(0.).values if cov is not None else 0.,
                                                                 afund=cov['afund'].reindex(idx).fillna(0.).values if cov is not None else 0.,
                                                                 av=(cov['fund'].reindex(idx).notna().astype(float).values if cov is not None else 0.)))):
                if nm == 'cqr_fund' and cov is None: continue
                Xv = Xc.values; levs = TAUS2 + TAUS2_LIT
                raw = np.full((N, len(levs)), np.nan)
                for i, n_tr, blk in sched:
                    k = np.isfinite(r[:n_tr]) & np.all(np.isfinite(Xv[:n_tr]), 1)
                    if k.sum() < 500: continue
                    okp = np.all(np.isfinite(Xv[blk]), 1)
                    for j, tau in enumerate(levs):
                        b_ = qr_fit(Xv[:n_tr][k], r[:n_tr][k], tau)
                        qq = np.full(blk.stop - blk.start, np.nan); qq[okp] = qr_predict(b_, Xv[blk][okp]); raw[blk, j] = qq
                adj = conformal_shift(raw, r, h, levs)
                mc = new(); mc['q'] = adj[:, :4]; mc['q_lit'] = adj[:, 4:]; mc['q_raw'] = raw
                M[nm] = mc
        res[h] = M; diag[h] = dg
    return res, diag

def conformal_shift(raw, y, h, levs, min_n=250, window=None):
    """per-level conformal shift: at origin t, the label-closed out-of-sample scores e_s = y_s - q_s (s <= t - h); lower levels add the
    floor((n+1) tau)-th smallest score, upper levels the ceil((n+1) tau)-th (window: only the last `window` scores)"""
    import bisect
    N, m = raw.shape; out = np.full((N, m), np.nan); lists = [[] for _ in range(m)]; fifo = [[] for _ in range(m)]
    for t in range(N):
        s = t - h
        if s >= 0 and np.isfinite(y[s]):
            for j in range(m):
                if np.isfinite(raw[s, j]):
                    e = y[s] - raw[s, j]; bisect.insort(lists[j], e); fifo[j].append(e)
                    if window and len(fifo[j]) > window:
                        old = fifo[j].pop(0); del lists[j][bisect.bisect_left(lists[j], old)]
        for j in range(m):
            if not np.isfinite(raw[t, j]): continue
            L = lists[j]; n = len(L)
            if n < min_n: continue
            tau = levs[j]
            k = int(math.floor((n + 1) * tau)) if tau < .5 else int(math.ceil((n + 1) * tau))
            k = min(max(k, 1), n); out[t, j] = raw[t, j] + L[k - 1]
    return out

def b72_eval(I, MOD, K, seed):
    """per horizon, model and window: coverage, independence, rate CI, tick loss, DM vs both benchmarks, MCS, ES test"""
    idx = I['idx']; out = {}
    names_h = {1: ['t', 'evt', 'evt_hmm', 'cqr', 'qgbm'], 5: ['t', 'evt', 'evt_hmm', 'qgbm'], 7: ['cqr']}
    for h, names in names_h.items():
        r = I['r'][h]; M = MOD[h]; oh = {}
        for w, win in list(WIN.items()) + [('F1', FUND_WIN['S1']), ('F2', FUND_WIN['S2'])]:
            if w in ('F1', 'F2') and h not in (1, 7): continue
            nm = names + (['cqr_fund'] if (w in ('F1', 'F2') and 'cqr' in names and 'cqr_fund' in M) else [])
            m = wmask(idx, win, h) & np.isfinite(r)
            for a in nm + ['gauss', 'hist']: m &= np.all(np.isfinite(M[a]['q']), 1)
            n = int(m.sum()); ow = dict(n=n, window=[str(win[0].date()), str(win[1].date())], cells={})
            if n < 100: ow['note'] = 'too few origins'; oh[w] = ow; continue
            rr = r[m]; pos = np.flatnonzero(m); nov = np.arange(0, n, h)        # non-overlapping subsample for h > 1
            for ci, (side, tau) in enumerate(CELLS2):
                j = TAUS2.index(tau); cell = dict(); L = {}
                for a in nm + ['gauss', 'hist']:
                    q = M[a]['q'][m, j]; hit = (rr < q) if side == 'L' else (rr > q)
                    pnom = tau if side == 'L' else 1 - tau
                    sub = hit if h == 1 else hit[nov]
                    ku = LS.kupiec(sub, pnom, key=K['B7.2-t']); ch = LS.christoffersen(sub.astype(int), pnom, key=K['B7.2-t'])
                    ci_ = fb_ci(hit.astype(float), K['B7.2-t'])
                    tick = LS.pinball(rr, q, tau); L[a] = tick
                    c = dict(rate=float(hit.mean()), n_hits=int(hit.sum()), rate_ci90=[ci_['lo'], ci_['hi']], kupiec_p=ku['p'], lr_ind_p=ch['p_ind'], lr_cc_p=ch['p_cc'],
                             n_test=int(len(sub)), hits_test=int(sub.sum()), tick=float(tick.mean()))
                    if 'es' in M[a] and np.all(np.isfinite(M[a]['es'][m, j])):
                        es = M[a]['es'][m, j]
                        if side == 'L': z2 = 1 - np.sum(rr * hit / es) / (n * pnom)
                        else: z2 = 1 - np.sum((-rr) * hit / (-es)) / (n * pnom)
                        c['es_z2'] = float(z2)
                    cell[a] = c
                for a in nm:
                    for b in ('gauss', 'hist'):
                        d = L[b] - L[a]; dm = LS.dm_hln(d, h=h, key=K.get(f'B7.2-{a}', K['B7.2-cqr']))
                        cell[a][f'dm_vs_{b}'] = dict(stat=dm['stat'], p=dm['p_one'], d_mean=float(d.mean()), gain=float(d.mean() / L[b].mean()))
                mn = nm + ['gauss', 'hist']
                mc = LS.mcs(np.c_[[L[a] for a in mn]].T, alpha=.10, B=5000, seed=seed + 7 * h + ci, key=K['B7.2-t'])
                cell['_mcs'] = dict(included=[mn[i] for i in range(len(mn)) if mc['p'][i] >= .10], p=dict(zip(mn, [float(x) for x in mc['p']])))
                ow['cells'][f'{side}{tau}'] = cell
            ow['_tick'] = {a: sum(LS.pinball(rr, M[a]['q'][m, TAUS2.index(tau)], tau) for _, tau in CELLS2) for a in nm + ['gauss', 'hist']}; ow['_idx'] = idx[m]
            # literal CQR levels 5/10/90/95: per-side coverage (reported)
            if 'cqr' in nm and 'q_lit' in M['cqr']:
                ql = M['cqr']['q_lit'][m]; ow['cqr_literal_coverage'] = {str(tau): float(np.mean(rr < ql[:, j]) if tau < .5 else np.mean(rr > ql[:, j])) for j, tau in enumerate(TAUS2_LIT)}
            oh[w] = ow
        out[h] = oh
    return out

def b72_es_tests(I, MOD, K, seed, B=2000):
    """Acerbi-Szekely Z2 with p by simulation from each arm's own predictive tail (non-overlapping origins for h > 1), S1 and S2"""
    idx = I['idx']; out = {}; rng0 = np.random.default_rng(seed)
    for h, names in {1: ['gauss', 't', 'evt', 'evt_hmm', 'hist'], 5: ['gauss', 't', 'evt', 'evt_hmm', 'hist']}.items():
        r = I['r'][h]; M = MOD[h]; oh = {}
        for w, win in (('S1', S1), ('S2', S2)):
            m = wmask(idx, win, h) & np.isfinite(r)
            for a in names: m &= np.all(np.isfinite(M[a]['q']), 1) & np.all(np.isfinite(M[a]['es']), 1)
            pos = np.flatnonzero(m)[::h]; rr = r[pos]; ow = {}
            for (side, tau) in CELLS2:
                j = TAUS2.index(tau); pnom = tau if side == 'L' else 1 - tau
                for a in names:
                    q = M[a]['q'][pos, j]; es = M[a]['es'][pos, j]
                    x = rr if side == 'L' else -rr; v = q if side == 'L' else -q; e_ = es if side == 'L' else -es
                    # the arm's predictive tail beyond VaR as an exponential-type tail matched to (VaR, ES): x = v - (v - e) * Exp(1) mean-matched
                    def sampler(rng, n, v=v, e_=e_, pnom=pnom):
                        u = rng.random(n); tail = u < pnom
                        out_ = v + 1.0 * np.abs(v) + 1.
                        return np.where(tail, v + (e_ - v) * rng.exponential(1., n), out_)
                    zt = LS.acerbi_szekely_z2(x, v, e_, pnom, sampler=sampler, B=B, seed=int(rng0.integers(1 << 30)), key=K['B7.2-t'])
                    ow.setdefault(f'{side}{tau}', {})[a] = dict(z2=zt['z2'], p=zt['p'], n=len(pos))
            oh[w] = ow
        out[h] = oh
    return out

# ===================================================================================================================== corrected CORP (ties pooled)
def corp_pooled(p, y, B=500, seed=0, level=.90, key=None):
    """CORP Brier decomposition (Dimitriadis-Gneiting-Jordan 2021) with the PAV recalibration as a function of p (tied forecasts pooled):
    S = MCB - DSC + UNC; MCB's consistency band from outcomes resampled under calibration (y* ~ Bernoulli(p)), `level` quantile.
    Corrects lib_stats.corp, whose PAV runs over the sorted sequence without pooling ties (D-B7-3)."""
    lib.register().require(key)
    from sklearn.isotonic import isotonic_regression
    p = np.asarray(p, float); y = np.asarray(y, float); u, inv = np.unique(p, return_inverse=True); cnt = np.bincount(inv).astype(float)
    def dec(yy):
        sy = np.bincount(inv, weights=yy); fit = isotonic_regression(sy / cnt, sample_weight=cnt, increasing=True)
        r = fit[inv]; yb = yy.mean()
        Sp = np.mean((p - yy) ** 2); Sr = np.mean((r - yy) ** 2); Sc = np.mean((yb - yy) ** 2)
        return Sp - Sr, Sc - Sr, Sc
    mcb, dsc, unc = dec(y); rng = np.random.default_rng(seed)
    if B <= 0: return dict(mcb=float(mcb), dsc=float(dsc), unc=float(unc), mcb_band_hi=None, mcb_inside=None, B=0, n=len(p), n_unique=len(u))
    band = [dec((rng.random(len(p)) < p).astype(float))[0] for _ in range(B)]
    hi = float(np.quantile(band, level))
    return dict(mcb=float(mcb), dsc=float(dsc), unc=float(unc), mcb_band_hi=hi, mcb_inside=bool(mcb <= hi), B=B, n=len(p), n_unique=len(u))

def corp_block_band(P, Y, block, B=200, seed=0, level=.90, key=None):
    """dependence-preserving consistency band for the pooled-CORP MCB (fix round 2, D-B7-18; a diagnostic printed beside the pre-set band,
    which still decides). P, Y: (origins, events per origin), rows in time order. Each event gets a randomized PIT under the in-sample
    PAV-recalibrated forecast r (U ~ U(0, r) if y = 1, U ~ U(r, 1) if y = 0: uniform when r is calibrated); whole origins are resampled in
    circular blocks of `block` consecutive origins (block 1 = origins independent, events of an origin kept together) and y* = 1{U* < p}
    with p kept in place, so y* is Bernoulli(p) per event (calibration holds) with the data's cross-event and serial dependence.
    Returns the `level` quantile of MCB(p, y*)."""
    lib.register().require(key)
    from sklearn.isotonic import isotonic_regression
    P = np.asarray(P, float); Y = np.asarray(Y, float); n, k = P.shape; p = P.ravel(); y = Y.ravel()
    u, inv = np.unique(p, return_inverse=True); cnt = np.bincount(inv).astype(float)
    def mcb_r(yy):
        sy = np.bincount(inv, weights=yy, minlength=len(u)); r = isotonic_regression(sy / cnt, sample_weight=cnt, increasing=True)[inv]
        return float(np.mean((p - yy) ** 2) - np.mean((r - yy) ** 2)), r
    m0, r = mcb_r(y); rng = np.random.default_rng(seed)
    V = rng.random(len(y)); U = np.where(y > .5, V * r, r + V * (1 - r)).reshape(n, k)
    nb = int(math.ceil(n / block)); band = []
    for _ in range(B):
        st = rng.integers(0, n, nb); idx = ((st[:, None] + np.arange(block)[None, :]).ravel()[:n]) % n
        band.append(mcb_r((U[idx].ravel() < p).astype(float))[0])
    hi = float(np.quantile(band, level))
    return dict(mcb=m0, mcb_band_hi=hi, mcb_inside=bool(m0 <= hi), block=int(block), B=int(B), n_origins=int(n), events_per_origin=int(k))

# ===================================================================================================================== B7.3 magnitude sources
B73_SRC = dict(mag_1d=(1, False), mag_7d=(7, False), mag_1d_cal=(1, True))

def run_b73(D, K, seed):
    log('B7.3: magnitude sources')
    MG = lib.snap('magnitude'); out = {}
    for s, (h, cal) in B73_SRC.items():
        W = MG.walk(D.rv1, h, cal); idx = W.index; p = W.p.values; y = W.y.values
        clim = W.y.shift(h).rolling(60, min_periods=60).mean().values
        ok = np.isfinite(p) & np.isfinite(y)
        closed_n = pd.Series(ok.astype(int), index=idx).shift(h).fillna(0).cumsum().values   # pairs closed by the end of day t (s <= t - h)
        first = idx[np.flatnonzero(closed_n >= 180)[0]]
        refits = pd.date_range(first, idx[-1], freq='90D')
        oo = idx[ok]
        iso = np.full(len(idx), np.nan); pl = np.full(len(idx), np.nan)
        iso[ok] = LS.wf_isotonic(oo, p[ok], y[ok], h, refits, key=K[f'B7.3-{s}-isotonic'])
        pl[ok] = LS.wf_platt(oo, p[ok], y[ok], h, refits, key=K[f'B7.3-{s}-platt'])
        F = dict(raw=p, isotonic=iso, platt=pl, clim=clim); res = dict(h=h, cal=cal, first_recal=str(first.date()), windows={})
        for w, win in WIN.items():
            m = wmask(idx, win, h) & np.isfinite(y)
            for v in F.values(): m &= np.isfinite(v)
            n = int(m.sum()); ow = dict(n=n)
            if n < 100: ow['note'] = 'too few origins'; res['windows'][w] = ow; continue
            yy = y[m]; bs = {k: (v[m] - yy) ** 2 for k, v in F.items()}; lsc = {k: -LS.log_score(v[m], yy) for k, v in F.items()}
            ow['base_rate'] = float(yy.mean()); ow['bs'] = {k: float(v.mean()) for k, v in bs.items()}
            for k in ('raw', 'isotonic', 'platt'):
                kk = K[f'B7.3-{s}-isotonic'] if k != 'platt' else K[f'B7.3-{s}-platt']
                d = bs['clim'] - bs[k]; dm = LS.dm_hln(d, h=h, key=kk)
                dl = lsc['clim'] - lsc[k]; dml = LS.dm_hln(dl, h=h, key=kk)
                cp = corp_pooled(F[k][m], yy, B=500, seed=seed + h, key=kk)
                cl = LS.corp(F[k][m], yy, 'brier', B=500, seed=seed + h, key=kk)
                ow[k] = dict(bss=float(1 - bs[k].mean() / bs['clim'].mean()), dm_stat=dm['stat'], dm_p=dm['p_one'], lss=float(1 - lsc[k].mean() / lsc['clim'].mean()),
                             dm_log_stat=dml['stat'], dm_log_p=dml['p_one'], corp=cp, corp_lib=dict(mcb=cl['mcb'], dsc=cl['dsc'], unc=cl['unc'], mcb_band_hi=cl['mcb_band_hi'], mcb_inside=cl['mcb_inside']))
            ow['_d'] = {k: pd.Series(bs['clim'] - bs[k], index=idx[m]) for k in ('isotonic', 'platt')}
            res['windows'][w] = ow
        out[s] = res
    return out

# ===================================================================================================================== quantile regression (dual LP, HiGHS dual simplex)
def qr_fit(X, y, tau):
    """linear quantile regression with intercept: the dual LP (Koenker) min -y'a s.t. X'a = (1 - tau) X'1, 0 <= a <= 1; beta = -the
    equality marginals (checked equal to the primal on development data)"""
    Xc = np.c_[np.ones(len(X)), X]
    r = sopt.linprog(-y, A_eq=Xc.T, b_eq=(1 - tau) * Xc.sum(0), bounds=(0, 1), method='highs-ds')
    if r.status != 0: raise RuntimeError(f'QR LP status {r.status}')
    return -r.eqlin.marginals

def qr_predict(beta, X): return beta[0] + np.asarray(X) @ beta[1:]

# ===================================================================================================================== B7.4 distributional horse race
GRID = np.round(np.arange(1, 100) / 100., 2)
B74_MEMBERS = ['a', 'b', 'c', 'd', 'e']
B74_RACE = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'ii', 'iii', 'iv', 'v']
B74_COUNTED = ['b', 'c', 'd', 'e', 'f', 'g', 'h', 'ii', 'iii', 'iv', 'v']

def qcdf(Q, x):
    """CDF of the distribution with quantiles Q at GRID (piecewise linear) and exponential tails of mass 1% each; vectorized over x"""
    sL = max(Q[1] - Q[0], 1e-12); sR = max(Q[98] - Q[97], 1e-12)
    x = np.asarray(x, float)
    mid = np.interp(x, Q, GRID)
    return np.where(x < Q[0], .01 * np.exp((x - Q[0]) / sL), np.where(x > Q[98], 1 - .01 * np.exp(-(x - Q[98]) / sR), mid))

def qpdf(Q, x):
    sL = max(Q[1] - Q[0], 1e-12); sR = max(Q[98] - Q[97], 1e-12); x = np.asarray(x, float)
    k = np.clip(np.searchsorted(Q, x, side='right') - 1, 0, 97); dq = np.maximum(Q[k + 1] - Q[k], 1e-12)
    return np.where(x < Q[0], .01 / sL * np.exp((x - Q[0]) / sL), np.where(x > Q[98], .01 / sR * np.exp(-(x - Q[98]) / sR), .01 / dq))

def strict(Q):
    Q = np.sort(np.asarray(Q, float)); return Q + 1e-10 * np.arange(len(Q))

def pool_quantiles(Qs, w, taus=GRID, beta_ab=None):
    """quantiles of the linear pool sum_j w_j F_j (optionally beta-transformed: G = B_ab(H)) at levels taus"""
    xs = np.unique(np.concatenate([np.r_[Q[0] - 8 * max(Q[1] - Q[0], 1e-9), Q, Q[98] + 8 * max(Q[98] - Q[97], 1e-9)] for Q in Qs]))
    H = sum(wj * qcdf(Q, xs) for wj, Q in zip(w, Qs)); H = np.maximum.accumulate(H) + 1e-13 * np.arange(len(H))
    lev = taus if beta_ab is None else sst.beta.ppf(taus, beta_ab[0], beta_ab[1])
    return np.interp(lev, H, xs)

def b74_inputs(D):
    P = D.P[D.P.index >= T('2014-01-01')]; idx = P.index; lp = np.log(P.values); lr = np.r_[np.nan, np.diff(lp)]
    Gd = D.G.reindex(idx); sv = np.sqrt(Gd.rv5)
    I = dict(idx=idx, lr=lr, y={}, sig={}, rvh={}, Xd=pd.DataFrame(dict(sd=sv, sw=sv.rolling(5).mean(), sm=sv.rolling(22).mean()), index=idx).values)
    I['v30'] = pd.Series(lr).rolling(30, min_periods=15).std().values           # allhz _vol on daily bars (the bar included)
    I['ewma'] = lib.ewma_sigma(P).values
    rv5 = Gd.rv5.values
    for h in (1, 7):
        y = np.full(len(idx), np.nan); y[:-h] = lp[h:] - lp[:-h]; I['y'][h] = y
        I['sig'][h] = sigma_hat_h(D, h)[0].reindex(idx).values
        cs = np.r_[0., np.cumsum(np.nan_to_num(rv5))]; rvh = np.full(len(idx), np.nan); rvh[:-h] = cs[h + 1:] - cs[1:-h] if h > 0 else np.nan
        I['rvh'][h] = rvh
    I['sig1'] = I['sig'][1]
    return I

def fhs_member(AH, vals_scale, y, h, win, min_n, end_shift=0):
    """allhz FHS: standardized h-day moves z_s = y_s / scale_s; at origin J the quantiles (GRID) of the samples that ended (end = s + h +
    end_shift <= J) within the last `win` rows (allhz.walk_forward_q, the snapshot), times scale_J"""
    N = len(y); ok = np.isfinite(y) & np.isfinite(vals_scale) & (vals_scale > 0); s = np.flatnonzero(ok)
    z = y[s] / vals_scale[s]; end = s + h + end_shift
    J = np.arange(N)
    Qz = AH.walk_forward_q(z.astype(np.float64), end.astype(np.int64), J.astype(np.int64), GRID, min_n, win)
    return Qz * vals_scale[:, None]

def qr_member(I, h, levels=GRID, rolling=None):
    """99 linear quantile regressions of the h-day return on sigma d/w/m; walk-forward (rows from 2014, refit every 90 from 730, rows
    [0, i - h) or the last `rolling` of them); predictions sorted (rearrangement, Chernozhukov et al. 2010)"""
    y = I['y'][h]; X = I['Xd']; N = len(y); out = np.full((N, len(levels)), np.nan)
    for i, n_tr, blk in wf_schedule(N, h):
        a = 0 if rolling is None else max(0, n_tr - rolling)
        k = np.isfinite(y[a:n_tr]) & np.all(np.isfinite(X[a:n_tr]), 1)
        if k.sum() < 300: continue
        Xt = X[a:n_tr][k]; yt = y[a:n_tr][k]; okp = np.all(np.isfinite(X[blk]), 1)
        for j, tau in enumerate(levels):
            b = qr_fit(Xt, yt, tau); qq = np.full(blk.stop - blk.start, np.nan); qq[okp] = qr_predict(b, X[blk][okp]); out[blk, j] = qq
    return out

def b74_members(D, I, AH, h):
    y = I['y'][h]; N = len(y); M = {}
    M['a'] = fhs_member(AH, I['v30'], y, h, 730, 60)
    M['b'] = fhs_member(AH, I['sig'][h], y, h, 730, 60)
    M['c'] = fhs_member(AH, I['ewma'] * math.sqrt(h), y, h, 365, 250, end_shift=1)
    raw = qr_member(I, h); M['d'] = np.sort(raw, 1)
    M['e'] = np.sort(conformal_shift(raw, y, h, list(GRID)), 1)
    rawr = qr_member(I, h, rolling=730); M['h'] = np.sort(conformal_shift(rawr, y, h, list(GRID), window=365), 1)
    # (g) QRS: exp(HAR log-vol forecast + the current fit's log-vol residuals) x u, u = r / sqrt(realized h-day RV5) (label-closed pool)
    ref, X, now = ref_har(D, h, smear=False); ly = ref.ly.values
    pred, fac, fit_at, Rs = walk_ols(X.values, ly, h, smear=False, resid=True)
    if np.nanmax(np.abs(pred - ref.logvol.values)) > 1e-9: raise RuntimeError('QRS log-vol forecast differs from the reference walk')
    yhat = pd.Series(pred, index=ref.index).reindex(I['idx']).values; fa = pd.Series(fit_at, index=ref.index).reindex(I['idx']).values
    u = y / np.sqrt(I['rvh'][h]); g = np.full((N, 99), np.nan); ue = (np.arange(200) + .5) / 200; ee = (np.arange(100) + .5) / 100
    import bisect
    pool = []
    for t in range(N):
        s = t - h
        if s >= 0 and np.isfinite(u[s]): bisect.insort(pool, float(u[s]))
        if not np.isfinite(yhat[t]) or len(pool) < 250 or fa[t] < 0: continue
        uq = np.quantile(np.asarray(pool), ue); eq = np.quantile(Rs[int(fa[t])], ee)
        prod = (np.exp(yhat[t] + eq)[:, None] * uq[None, :]).ravel()
        g[t] = np.quantile(prod, GRID)
    M['g'] = g
    return M

def b74_combiners(M, y, h):
    """f = (i) equal-weight quantile average; (ii) linear pool; (iii) BLP (ML, refit every 90 days from 365 closed pairs); (iv) inverse-CRPS
    weights shrunk 50% (expanding, label-closed, from 30 pairs); (v) last-90-day winner. All over members a-e."""
    N = len(y); mem = B74_MEMBERS; ok = np.all([np.all(np.isfinite(M[m]), 1) for m in mem], 0)
    Qm = {m: np.where(ok[:, None], M[m], np.nan) for m in mem}
    out = {k: np.full((N, 99), np.nan) for k in ('f', 'ii', 'iii', 'iv', 'v')}
    out['f'][ok] = np.mean([Qm[m][ok] for m in mem], 0)
    for t in np.flatnonzero(ok):
        out['ii'][t] = pool_quantiles([strict(Qm[m][t]) for m in mem], [.2] * 5)
    C = np.c_[[np.where(ok, LS.crps_quantiles(np.nan_to_num(y), np.nan_to_num(Qm[m])), np.nan) for m in mem]].T     # (N, 5)
    C[~np.isfinite(y)] = np.nan
    # (iv) and (v): label-closed CRPS of the members (an origin s enters at t = s + h)
    cs = np.zeros(5); cn = 0; hist = []; wlog = []
    for t in range(N):
        s = t - h
        if s >= 0 and ok[s] and np.all(np.isfinite(C[s])): cs += C[s]; cn += 1; hist.append(C[s])
        if not ok[t]: continue
        if cn >= 30:
            w = 1. / (cs / cn); w = w / w.sum(); w = .5 * w + .5 / 5
            out['iv'][t] = np.sum([w[j] * Qm[m][t] for j, m in enumerate(mem)], 0)
        if len(hist) >= 90:
            j = int(np.argmin(np.mean(hist[-90:], 0))); out['v'][t] = Qm[mem[j]][t]
    # (iii) beta-transformed linear pool (Ranjan-Gneiting 2010), ML on the label-closed pairs
    Fy = np.full((N, 5), np.nan); fy = np.full((N, 5), np.nan)
    for t in np.flatnonzero(ok & np.isfinite(y)):
        for j, m in enumerate(mem):
            Q = strict(Qm[m][t]); Fy[t, j] = qcdf(Q, y[t]); fy[t, j] = qpdf(Q, y[t])
    closed = pd.Series((ok & np.isfinite(y)).astype(int)).shift(h).fillna(0).cumsum().values
    first = np.flatnonzero(closed >= 365); params = []
    if len(first):
        i = first[0]; th = np.r_[0., 0., np.zeros(4)]
        while i < N:
            tr = np.flatnonzero(ok[:i - h] & np.isfinite(y[:i - h]))
            Fa, fa_ = np.clip(Fy[tr], 1e-9, 1 - 1e-9), np.maximum(fy[tr], 1e-300)
            def nll(th):
                a, b = np.exp(th[0]), np.exp(th[1]); lw = np.r_[th[2:], 0.]; w = np.exp(lw - lw.max()); w /= w.sum()
                H = np.clip(Fa @ w, 1e-12, 1 - 1e-12); hh = fa_ @ w
                return -np.sum(sst.beta.logpdf(H, a, b) + np.log(hh))
            r_ = sopt.minimize(nll, th, method='L-BFGS-B', bounds=[(-3, 3), (-3, 3)] + [(-8, 8)] * 4)
            th = r_.x; a, b = np.exp(th[0]), np.exp(th[1]); lw = np.r_[th[2:], 0.]; w = np.exp(lw - lw.max()); w /= w.sum()
            params.append(dict(row=int(i), a=float(a), b=float(b), w=[float(x) for x in w], n=len(tr)))
            for t in range(i, min(i + REFIT, N)):
                if ok[t]: out['iii'][t] = pool_quantiles([strict(Qm[m][t]) for m in mem], w, beta_ab=(a, b))
            i += REFIT
    return out, dict(blp=params)

def berkowitz(pit):
    z = sst.norm.ppf(np.clip(pit, 1e-6, 1 - 1e-6)); z0, z1 = z[:-1], z[1:]
    Xr = np.c_[np.ones(len(z0)), z0]; b = np.linalg.lstsq(Xr, z1, rcond=None)[0]; e = z1 - Xr @ b; s2 = e.var()
    ll_u = -.5 * len(z1) * (np.log(2 * np.pi * s2) + 1); ll_r = -.5 * np.sum(np.log(2 * np.pi) + z1 ** 2)
    lr = 2 * (ll_u - ll_r); return dict(lr=float(lr), p=float(1 - sst.chi2.cdf(lr, 3)), rho=float(b[1]), mean=float(b[0]), var=float(s2))

def run_b74(D, K, AH, seed, I=None):
    log('B7.4: distributional race')
    I = I or b74_inputs(D); idx = I['idx']; out = dict(h={})
    for h in (1, 7):
        log(f'B7.4: members h={h}')
        M = b74_members(D, I, AH, h); y = I['y'][h]
        Cb, cinfo = b74_combiners(M, y, h); M.update(Cb)
        res = dict(windows={}, combiners=cinfo)
        crps = {a: np.where(np.all(np.isfinite(M[a]), 1) & np.isfinite(y), LS.crps_quantiles(np.nan_to_num(y), np.nan_to_num(M[a])), np.nan) for a in B74_RACE}
        for w, win in WIN.items():
            m = wmask(idx, win, h) & np.isfinite(y) & np.isfinite(I['sig1'])
            for a in B74_RACE: m &= np.isfinite(crps[a])
            n = int(m.sum()); ow = dict(n=n, arms={})
            if n < 100: ow['note'] = 'too few origins'; res['windows'][w] = ow; continue
            yy = y[m]; sg = I['sig1'][m]; t1, t2 = np.quantile(sg, [1 / 3, 2 / 3]); terc = np.digitize(sg, [t1, t2])
            nov = np.arange(0, n, h)
            for a in B74_RACE:
                Q = M[a][m]; c = crps[a][m]
                cov80 = (yy >= Q[:, 9]) & (yy <= Q[:, 89]); cov50 = (yy >= Q[:, 24]) & (yy <= Q[:, 74])
                is80 = LS.interval_score(yy, Q[:, 9], Q[:, 89], .2); is50 = LS.interval_score(yy, Q[:, 24], Q[:, 74], .5)
                pit = np.array([qcdf(strict(Q[i]), yy[i]) for i in range(n)])
                bk = berkowitz(pit[nov])
                ow['arms'][a] = dict(crps=float(c.mean()), is80=float(is80.mean()), is50=float(is50.mean()), cov80=float(cov80.mean()), cov50=float(cov50.mean()),
                                     cov80_terc=[float(cov80[terc == k].mean()) for k in range(3)], pit_var=float(pit.var()), pit_mean=float(pit.mean()), berkowitz=bk)
                if a != 'a':
                    d = crps['a'][m] - c; dm = LS.dm_hln(d, h=h, key=K.get(f'B7.4-{a}', K['B7.4-b']))
                    ow['arms'][a].update(gain_vs_a=float(d.mean() / crps['a'][m].mean()), dm_stat=dm['stat'], dm_p=dm['p_one'])
            L = np.c_[[crps[a][m] for a in B74_RACE]].T
            mc = LS.mcs(L, alpha=.10, B=5000, seed=seed + h, key=K['B7.4-b'])
            ow['mcs'] = dict(included=[B74_RACE[i] for i in range(len(B74_RACE)) if mc['p'][i] >= .10], p=dict(zip(B74_RACE, [float(x) for x in mc['p']])))
            ow['_crps'] = {a: pd.Series(crps[a][m], index=idx[m]) for a in B74_RACE}
            res['windows'][w] = ow
        # combiner rule: best single member (a-e) by S1 mean CRPS; S2 non-inferiority and better than the median member
        s1 = res['windows']['S1']; s2 = res['windows']['S2']; cr = {}
        if 'arms' in s1 and s1['arms'] and 'arms' in s2 and s2['arms']:
            best = min(B74_MEMBERS, key=lambda a: s1['arms'][a]['crps'])
            med_val = np.median([s2['arms'][a]['crps'] for a in B74_MEMBERS]); med = min(B74_MEMBERS, key=lambda a: abs(s2['arms'][a]['crps'] - med_val))
            m2 = wmask(idx, S2, h) & np.isfinite(y)
            for a in B74_RACE: m2 &= np.isfinite(crps[a])
            for cmb in ('f', 'iii'):
                kk = K[f'B7.4-{cmb}']
                dif = crps[cmb][m2] - crps[best][m2]; ni = fb_upper_p(dif, .01 * crps[best][m2].mean(), kk)
                dmm = LS.dm_hln(crps[med][m2] - crps[cmb][m2], h=h, key=kk)
                cr[cmb] = dict(best_member=best, median_member=med, ni_ub=ni['ub'], ni_margin=.01 * float(crps[best][m2].mean()), ni_p=ni['p'], ni_met=bool(ni['ub'] <= .01 * crps[best][m2].mean()),
                               vs_median_dm_stat=dmm['stat'], vs_median_dm_p=dmm['p_one'], vs_median_gain=float(1 - crps[cmb][m2].mean() / crps[med][m2].mean()))
        res['combiner_rule'] = cr
        # PBO over the 11 counted arms, S1 + S2
        m = (wmask(idx, S1, h) | wmask(idx, S2, h)) & np.isfinite(y)
        for a in B74_RACE: m &= np.isfinite(crps[a])
        res['pbo'] = dict(pbo=LS.pbo_cscv(np.c_[[-crps[a][m] for a in B74_COUNTED]].T, 16, key=K['B7.4-b'])['pbo'], n=int(m.sum()))
        res['_M'] = {a: M[a] for a in B74_RACE}; res['_y'] = y
        out['h'][h] = res
    out['_idx'] = idx
    return out

# ===================================================================================================================== B7.5 bands: R53, tercile, ACI, PID
@njit(cache=False)
def _fw_add(tree, i, d):
    n = len(tree) - 1
    while i <= n:
        tree[i] += d; i += i & (-i)

@njit(cache=False)
def _fw_kth(tree, k, top):
    n = len(tree) - 1; idx = 0; step = top
    while step > 0:
        if idx + step <= n and tree[idx + step] < k:
            idx += step; k -= tree[idx]
        step //= 2
    return idx

@njit(cache=False)
def _fw_q(tree, srt, m, p, top):
    pos = p * (m - 1); lo = int(math.floor(pos)); fr = pos - lo
    v0 = srt[_fw_kth(tree, lo + 1, top)]
    if fr == 0. or lo + 2 > m: return v0
    v1 = srt[_fw_kth(tree, lo + 2, top)]
    return v0 + fr * (v1 - v0)

@njit(cache=False)
def _r53_static(rank, srt, end, terc_s, J, terc_J, win, min_n, min_pool):
    """per origin J: R53 q10, q50, q90 of the pool (samples with end in (J - win, J]), and the tercile band q10, q90 (pool of samples whose
    origin had the same vol tercile as J; NaN with fewer than min_pool)"""
    n = len(rank); tree = np.zeros(n + 1, np.int64); tt = np.zeros((3, n + 1), np.int64); cnt = np.zeros(3, np.int64)
    top = 1
    while top * 2 <= n: top *= 2
    out = np.full((len(J), 5), np.nan); p = 0; q = 0; m = 0
    for c in range(len(J)):
        while p < n and end[p] <= J[c]:
            _fw_add(tree, rank[p] + 1, 1); m += 1
            if terc_s[p] >= 0:
                _fw_add(tt[terc_s[p]], rank[p] + 1, 1); cnt[terc_s[p]] += 1
            p += 1
        while q < p and end[q] <= J[c] - win:
            _fw_add(tree, rank[q] + 1, -1); m -= 1
            if terc_s[q] >= 0:
                _fw_add(tt[terc_s[q]], rank[q] + 1, -1); cnt[terc_s[q]] -= 1
            q += 1
        if m >= min_n:
            out[c, 0] = _fw_q(tree, srt, m, .1, top); out[c, 1] = _fw_q(tree, srt, m, .5, top); out[c, 2] = _fw_q(tree, srt, m, .9, top)
            k = terc_J[c]
            if k >= 0 and cnt[k] >= min_pool:
                out[c, 3] = _fw_q(tt[k], srt, cnt[k], .1, top); out[c, 4] = _fw_q(tt[k], srt, cnt[k], .9, top)
    return out

@njit(cache=False)
def _aci(rank, srt, end, J, zJ, h_steps, win, min_n, alpha, gamma):
    """plain ACI (Gibbs-Candes 2021) on the R53 pool: band levels alpha_t/2 and 1 - alpha_t/2 (clipped to [0, 1]); the miss of origin c enters
    the update once its horizon closed (J[c] + h_steps <= J[now])"""
    n = len(rank); tree = np.zeros(n + 1, np.int64); top = 1
    while top * 2 <= n: top *= 2
    nJ = len(J); lo = np.full(nJ, np.nan); hi = np.full(nJ, np.nan); miss = np.zeros(nJ, np.int8); at = np.full(nJ, np.nan)
    p = 0; q = 0; m = 0; a = alpha; nxt = 0
    for c in range(nJ):
        while nxt < c and J[nxt] + h_steps <= J[c]:
            if np.isfinite(lo[nxt]): a = a + gamma * (alpha - miss[nxt])
            nxt += 1
        while p < n and end[p] <= J[c]:
            _fw_add(tree, rank[p] + 1, 1); m += 1; p += 1
        while q < p and end[q] <= J[c] - win:
            _fw_add(tree, rank[q] + 1, -1); m -= 1; q += 1
        if m < min_n or not np.isfinite(zJ[c]): continue
        pl = min(max(a / 2., 0.), 1.); ph = min(max(1. - a / 2., 0.), 1.)
        if ph < pl: ph = pl
        lo[c] = _fw_q(tree, srt, m, pl, top); hi[c] = _fw_q(tree, srt, m, ph, top); at[c] = a
        miss[c] = 1 if (zJ[c] < lo[c] or zJ[c] > hi[c]) else 0
    return lo, hi, miss, at

@njit(cache=False)
def _pid(J, zJ, cJ, q0, sigJ, wkJ, h_steps, alpha, eta, KI, Csat, every, min_pairs, use_sc):
    """conformal PID (Angelopoulos-Candes-Tibshirani 2023) on the score s = |z - c|: q = qt + integrator + scorecast; delayed feedback"""
    nJ = len(J); q = np.full(nJ, np.nan); miss = np.zeros(nJ, np.int8); sc = np.zeros(nJ); s = np.abs(zJ - cJ)
    XtX = np.zeros((6, 6)); Xty = np.zeros(6); beta = np.zeros(6); active = False; npairs = 0
    qt = q0; E = 0.; nup = 0; integ = 0.; nxt = 0; m1 = 0.; m2 = 0.; m3 = 0.
    X = np.zeros((nJ, 6))
    for c in range(nJ):
        while nxt < c and J[nxt] + h_steps <= J[c]:
            if np.isfinite(q[nxt]):
                err = float(miss[nxt]); qt += eta * (err - alpha); E += err - alpha; nup += 1
                arg = E * math.log(nup + 1.) / (Csat * (nup + 1.))
                lim = math.pi / 2 * .999
                if arg > lim: arg = lim
                if arg < -lim: arg = -lim
                integ = KI * math.tan(arg)
                m3 = m2; m2 = m1; m1 = err
                if use_sc and np.isfinite(s[nxt]):
                    x = X[nxt]
                    for i in range(6):
                        Xty[i] += x[i] * s[nxt]
                        for j in range(6): XtX[i, j] += x[i] * x[j]
                    npairs += 1
                    if npairs >= min_pairs and (npairs % every == 0 or not active):
                        A = XtX + 1e-8 * np.eye(6); beta = np.linalg.solve(A, Xty)
                        if not active:
                            mean_sc = 0.
                            for i in range(6): mean_sc += XtX[0, i] * beta[i]
                            qt -= mean_sc / npairs; active = True
            nxt += 1
        X[c, 0] = 1.; X[c, 1] = 100. * sigJ[c]; X[c, 2] = m1; X[c, 3] = m2; X[c, 4] = m3; X[c, 5] = wkJ[c]
        if not np.isfinite(zJ[c]) or not np.isfinite(cJ[c]): continue
        sh = 0.
        if active:
            for i in range(6): sh += X[c, i] * beta[i]
        sc[c] = sh; qq = qt + integ + sh
        if qq < 0.: qq = 0.
        q[c] = qq; miss[c] = 1 if s[c] > qq else 0
    return q, miss, sc, beta

def hourly_series(D):
    lab, c, hi, lo, has = D.H
    r = np.r_[0., np.diff(np.log(c))]
    s2 = float(np.var(r[:500])); sg = np.empty(len(r))
    for i, x in enumerate(r): s2 = .94 * s2 + .06 * x * x; sg[i] = math.sqrt(s2)
    ts = pd.to_datetime(lab * 60, unit='s', utc=True)
    return dict(lab=lab, c=c, r=r, sg=sg, ts=ts)

def band_metrics(y_lo_hi, miss, sig, key, alpha=.2, ref_is=None):
    lo, hi, yv = y_lo_hi
    isc = LS.interval_score(yv, lo, hi, alpha); cov = 1 - miss.astype(float)
    ch = LS.christoffersen(miss.astype(int), alpha, key=key); n11, n10 = ch['n11'], ch['n10']; n1 = n11 + n10
    pmm = n11 / n1 if n1 else np.nan
    cp_hi = float(sst.beta.ppf(.95, n11 + 1, n10)) if n1 else np.nan; cp_lo = float(sst.beta.ppf(.05, n11, n10 + 1)) if n11 > 0 else 0.
    p_pmm = float(sst.binom.cdf(n11, n1, .25)) if n1 else 1.
    ci = fb_ci(cov, key)
    p_tost = max(float(LS.fixedb_t(cov - .78, key=key)['p_one']), p_less(cov, .82, key))
    t1, t2 = np.quantile(sig, [1 / 3, 2 / 3]); terc = np.digitize(sig, [t1, t2])
    out = dict(n=len(miss), coverage=float(cov.mean()), cov_ci90=[ci['lo'], ci['hi']], p_miss_after_miss=pmm, pmm_ci90=[cp_lo, cp_hi], n11=n11, n10=n10,
               p_pmm_below25=p_pmm, lr_ind_p=ch['p_ind'], lr_cc_p=ch['p_cc'], p_cov_tost=p_tost, is_mean=float(isc.mean()),
               cov_terc=[float(cov[terc == k].mean()) for k in range(3)], miss_lo=float(np.mean(yv < lo)), miss_hi=float(np.mean(yv > hi)))
    if ref_is is not None:
        ni = fb_upper_p(isc - ref_is, .01 * ref_is.mean(), key)
        out.update(is_vs_r53=float(isc.mean() / ref_is.mean() - 1), is_ni_ub=ni['ub'], is_ni_margin=float(.01 * ref_is.mean()), is_ni_p=ni['p'], is_ni_met=bool(ni['ub'] <= .01 * ref_is.mean()))
    return out, isc

def run_b75_band(HS, RM, h, daily, K, key, pid_variants=()):
    """one horizon: R53, tercile, ACI and PID bands on the hourly series; evaluation origins non-overlapping. pid_variants (fix round 2
    diagnostics, D-B7-14): (name, feedback delay in hours, use the scorecaster) runs of the same PID, returned in B['pid_var']"""
    lab, r, sg, ts = HS['lab'], HS['r'], HS['sg'], HS['ts']; N = len(r)
    cs = np.r_[0., np.cumsum(r)]; fut = np.full(N, np.nan); fut[:N - h] = cs[h + 1:N + 1] - cs[1:N - h + 1]
    z = fut / (sg * math.sqrt(h))
    terc = RM.vol_terciles(sg, 1)
    s_idx = np.flatnonzero(np.isfinite(z)); vals = z[s_idx]; end = s_idx + h + 2
    order = np.argsort(vals, kind='stable'); rank = np.empty(len(vals), np.int64); rank[order] = np.arange(len(vals)); srt = vals[order]
    if daily: Jo = np.flatnonzero((lab % 1440) == 0)
    else: Jo = np.arange(N)
    Jo = Jo[Jo >= 24 * 120]
    st = _r53_static(rank, srt, end.astype(np.int64), terc[s_idx].astype(np.int64), Jo.astype(np.int64), terc[Jo].astype(np.int64), 24 * 365, 2000, 500)
    zJ = z[Jo]
    lo_a, hi_a, miss_a, at = _aci(rank, srt, end.astype(np.int64), Jo.astype(np.int64), zJ, h, 24 * 365, 2000, .2, .005)
    wk = (ts[Jo].dayofweek >= 5).astype(float)
    Tn = len(Jo); KI = 10.; Csat = 2 / math.pi * (math.ceil(math.log(Tn) * KI) - 1 / math.log(Tn))
    eta = .005 / (2 * sst.norm.pdf(sst.norm.ppf(.9)))
    q0 = np.nanmedian((st[:, 2] - st[:, 0]) / 2)
    first_ok = np.flatnonzero(np.isfinite(st[:, 0]))[0]; q0 = float((st[first_ok, 2] - st[first_ok, 0]) / 2)
    qp, miss_p, scst, beta = _pid(Jo.astype(np.int64), zJ, st[:, 1], q0, sg[Jo], wk, h, .2, eta, KI, Csat, 1 if daily else 24, 200 if daily else 1000, True)
    B = dict(J=Jo, ts=ts[Jo], z=zJ, sig=sg[Jo] * math.sqrt(h), r53=(st[:, 0], st[:, 2]), terc=(st[:, 3], st[:, 4]), aci=(lo_a, hi_a), aci_alpha=at,
             pid=(st[:, 1] - qp, st[:, 1] + qp), pid_q=qp, pid_sc=scst, pid_beta=beta, params=dict(eta=eta, KI=KI, Csat=Csat, T=Tn, q0=q0), pid_var={})
    for nm, delay, use_sc in pid_variants:
        qv, _, _, bv = _pid(Jo.astype(np.int64), zJ, st[:, 1], q0, sg[Jo], wk, int(delay), .2, eta, KI, Csat, 1 if daily else 24, 200 if daily else 1000, bool(use_sc))
        B['pid_var'][nm] = (st[:, 1] - qv, st[:, 1] + qv)
    return B

def run_b75(D, K, RM, seed):
    log('B7.5: bands')
    HS = hourly_series(D); out = dict(params={})
    for arm, h, daily, sub in (('1h', 1, False, 1), ('4h', 4, False, 4), ('1d', 24, True, 1)):
        key = K[f'B7.5-{arm}']; B = run_b75_band(HS, RM, h, daily, K, key)
        ok = np.all(np.isfinite(np.c_[B['r53'][0], B['r53'][1], B['terc'][0], B['terc'][1], B['aci'][0], B['aci'][1], B['pid'][0], B['z']]), 1)
        sel = ok.copy()
        if sub > 1: sel &= (B['J'] % sub) == 0                       # 4 h: origins at 00, 04, ..., 20 UTC (lab in hours from midnight)
        res = dict(params=B['params'], pid_beta=[float(x) for x in B['pid_beta']], windows={})
        for w, win in WIN.items():
            m = sel & wmask(B['ts'], win, h, unit='h')
            if m.sum() < 100: res['windows'][w] = dict(n=int(m.sum()), note='too few origins'); continue
            sgm = B['sig'][m]; yv = B['z'][m] * sgm
            bands = {nm: (B[nm][0][m] * sgm, B[nm][1][m] * sgm) for nm in ('r53', 'terc', 'aci', 'pid')}
            ow = {}; ref_is = None; iscs = {}
            for nm in ('r53', 'terc', 'aci', 'pid'):
                lo, hi = bands[nm]; miss = ((yv < lo) | (yv > hi)).astype(np.int8)
                mt, isc = band_metrics((lo, hi, yv), miss, sgm, key, ref_is=ref_is if nm != 'r53' else None)
                if nm == 'r53': ref_is = isc
                ow[nm] = mt; iscs[nm] = isc
            ow['_dis'] = pd.Series(iscs['r53'] - iscs['pid'], index=B['ts'][m])
            ow['_miss'] = pd.DataFrame({nm: ((yv < bands[nm][0]) | (yv > bands[nm][1])).astype(np.int8) for nm in bands}, index=B['ts'][m])
            ow['n'] = int(m.sum()); res['windows'][w] = ow
        out[arm] = res
    out['daily-hl'] = run_b75_daily(D, K['B7.5-daily-hl'])
    return out

def run_b75_daily(D, key):
    """next-day high-low band by ACI (gamma 0.005) around the close with the HAR sigma-hat; benchmarks k x sigma_HAR, k x sigma_EWMA"""
    E = D.E[D.E.index >= T('2014-01-01')]; idx = E.index; P = E.close.values
    hi1 = np.r_[E.high.values[1:], np.nan]; lo1 = np.r_[E.low.values[1:], np.nan]
    sh = sigma_hat_h(D, 1)[0].reindex(idx).values; se = lib.ewma_sigma(D.P).reindex(idx).values
    exc = np.maximum(np.log(P / lo1), np.log(hi1 / P))
    s_h = exc / sh; s_e = exc / se; N = len(idx)
    q = np.full(N, np.nan); miss = np.zeros(N, np.int8); a = .2; alog = np.full(N, np.nan)
    for t in range(N):
        if t >= 1 and np.isfinite(q[t - 1]): a = a + .005 * (.2 - miss[t - 1])      # origin t-1 closed at the end of day t
        pool = s_h[max(0, t - 365):t]; pool = pool[np.isfinite(pool)]          # origins t-365..t-1 (closed by the end of day t)
        if len(pool) < 250 or not np.isfinite(sh[t]): continue
        lev = min(max(1 - a, 0.), 1.); q[t] = np.quantile(pool, lev); alog[t] = a
        if np.isfinite(s_h[t]): miss[t] = 1 if s_h[t] > q[t] else 0
    km = (idx >= DAILY_HL_K[0]) & (idx <= DAILY_HL_K[1]) & np.isfinite(s_h) & np.isfinite(s_e)
    kH = float(np.quantile(s_h[km], .8)); kE = float(np.quantile(s_e[km], .8))
    ly = np.log(lo1 / P); hy = np.log(hi1 / P)
    def isc(width_half, m):
        return 2 * width_half + 10 * np.maximum(-width_half - ly[m], 0.) + 10 * np.maximum(hy[m] - width_half, 0.)
    arms = dict(aci=q * sh, kHAR=kH * sh, kEWMA=kE * se)
    res = dict(kHAR=kH, kEWMA=kE, windows={}, years={})
    base = np.isfinite(ly) & np.isfinite(hy) & np.isfinite(q) & np.isfinite(sh) & np.isfinite(se)
    for w, win in WIN.items():
        m = base & wmask(idx, win, 1)
        if m.sum() < 100: res['windows'][w] = dict(n=int(m.sum())); continue
        ow = dict(n=int(m.sum()))
        IS = {k: isc(v[m], m) for k, v in arms.items()}
        for k, v in arms.items():
            mi_lo = ly[m] < -v[m]; mi_hi = hy[m] > v[m]; mi = mi_lo | mi_hi
            ow[k] = dict(is_mean=float(IS[k].mean()), coverage=float(1 - mi.mean()), miss_lo=float(mi_lo.mean()), miss_hi=float(mi_hi.mean()),
                         lr_ind_p=LS.christoffersen(mi.astype(int), .2, key=key)['p_ind'])
        for b in ('kHAR', 'kEWMA'):
            dm = LS.dm_hln(IS[b] - IS['aci'], h=1, key=key); ow['aci'][f'dm_vs_{b}'] = dict(stat=dm['stat'], p=dm['p_one'], gain=float(1 - IS['aci'].mean() / IS[b].mean()))
        ow['_dis'] = pd.Series(IS['kHAR'] - IS['aci'], index=idx[m])
        res['windows'][w] = ow
    for yr in range(2018, 2027):
        m = base & (idx.year == yr) & (idx <= (S2[1] - pd.Timedelta(days=1) if yr <= 2025 else S3[1] - pd.Timedelta(days=1)))
        if m.sum() < 30: continue
        res['years'][yr] = {k: float(1 - np.mean((ly[m] < -v[m]) | (hy[m] > v[m]))) for k, v in arms.items()}
        res['years'][yr]['n'] = int(m.sum())
    return res

# ===================================================================================================================== fix round 2: B7.5 re-evaluation
B75_SPEC = (('1h', 1, False, 1), ('4h', 4, False, 4), ('1d', 24, True, 1))
B75_BANDS = ('r53', 'terc', 'aci', 'pid')

def b75_rule(x):
    """the B7.5 pass conditions of one window (as b75_verdicts) and the arm's family p in that window"""
    c = dict(pmm_le_22=bool(x['p_miss_after_miss'] <= .22), pmm_ci_hi_le_25=bool(x['pmm_ci90'][1] <= .25), lr_ind_p_gt_05=bool(x['lr_ind_p'] > .05),
             cov_ci_in_78_82=bool(x['cov_ci90'][0] is not None and x['cov_ci90'][0] >= .78 and x['cov_ci90'][1] <= .82),
             cov_point_79_81=bool(.79 <= x['coverage'] <= .81), is_noninferior_1pct=bool(x.get('is_ni_met')))
    fp = float(max(x['p_pmm_below25'], x['p_cov_tost'], x['is_ni_p'])) if 'is_ni_p' in x else None
    return c, fp

def markov_counts(m):
    """transition counts (n00, n01, n10, n11) of one 0/1 chain, consecutive elements as consecutive steps (as lib_stats.christoffersen)"""
    m = np.asarray(m, int); a, b = m[:-1], m[1:]
    return np.array([np.sum((a == 0) & (b == 0)), np.sum((a == 0) & (b == 1)), np.sum((a == 1) & (b == 0)), np.sum((a == 1) & (b == 1))], np.int64)

def lr_ind_counts(c):
    """Christoffersen LR_ind and its chi2(1) p from transition counts, lib_stats.christoffersen's formula"""
    n00, n01, n10, n11 = (int(x) for x in c)
    p01 = n01 / max(n00 + n01, 1); p11 = n11 / max(n10 + n11, 1); p1 = (n01 + n11) / max(n00 + n01 + n10 + n11, 1)
    def ll(n0, n1, q): return (n0 * np.log(1 - q) if n0 and q < 1 else 0.) + (n1 * np.log(q) if n1 and q > 0 else 0.)
    lr = -2 * (ll(n00 + n10, n01 + n11, p1) - ll(n00, n01, p01) - ll(n10, n11, p11))
    return float(lr), float(1 - sst.chi2.cdf(lr, 1))

def b75_eval_sel(B, sel, w, h, key, bands):
    """band metrics on the origins sel within window w, the same origins for every band; IS vs R53 on them; rule per band"""
    m = sel & wmask(B['ts'], WIN[w], h, unit='h'); out = dict(n=int(m.sum()))
    if m.sum() < 100: out['note'] = 'too few origins'; return out
    sgm = B['sig'][m]; yv = B['z'][m] * sgm
    lo, hi = B['r53'][0][m] * sgm, B['r53'][1][m] * sgm
    mt, ref = band_metrics((lo, hi, yv), ((yv < lo) | (yv > hi)).astype(np.int8), sgm, key); out['r53'] = mt; isc = {'r53': ref}
    for nm, (l0, h0) in bands.items():
        if nm == 'r53': continue
        lo, hi = l0[m] * sgm, h0[m] * sgm
        mt, isc[nm] = band_metrics((lo, hi, yv), ((yv < lo) | (yv > hi)).astype(np.int8), sgm, key, ref_is=ref)
        mt['rule'], mt['family_p'] = b75_rule(mt); mt['rule_met'] = bool(all(mt['rule'].values())); out[nm] = mt
    out['_isc'] = isc; out['_ts'] = B['ts'][m]
    return out

def b75_pooled(B, sel, w, h, key, bands, n_phase):
    """the band scored on every hourly origin (h > 1 hour: overlapping): Markov counts summed over the n_phase phase chains (each chain = the
    origins of one phase in time order, lag h, treated as the pre-set evaluation treats its phase), P(miss after miss) and LR_ind from the
    pooled counts (the chains overlap, so these p are approximate); coverage and IS vs R53 over all origins with the fixed-b HAC"""
    lib.register().require(key)
    m = sel & wmask(B['ts'], WIN[w], h, unit='h'); out = dict(n=int(m.sum()))
    if m.sum() < 100: out['note'] = 'too few origins'; return out
    sgm = B['sig'][m]; yv = B['z'][m] * sgm; ph = B['ts'][m].hour.values % n_phase
    lo, hi = B['r53'][0][m] * sgm, B['r53'][1][m] * sgm; isc_r = LS.interval_score(yv, lo, hi, .2)
    for nm, (l0, h0) in bands.items():
        lo, hi = l0[m] * sgm, h0[m] * sgm; miss = ((yv < lo) | (yv > hi)).astype(int)
        cs = [markov_counts(miss[ph == k]) for k in range(n_phase)]; c = np.sum(cs, 0); lr, p = lr_ind_counts(c)
        n11, n10 = int(c[3]), int(c[2]); n1 = n11 + n10
        ci = fb_ci(1 - miss, key); isc = LS.interval_score(yv, lo, hi, .2)
        x = dict(coverage=float(1 - miss.mean()), cov_ci90=[ci['lo'], ci['hi']], p_miss_after_miss=n11 / n1 if n1 else np.nan,
                 pmm_ci90=[float(sst.beta.ppf(.05, n11, n10 + 1)) if n11 > 0 else 0., float(sst.beta.ppf(.95, n11 + 1, n10)) if n1 else np.nan],
                 n11=n11, n10=n10, counts=[int(v) for v in c], per_phase_pmm=[float(q[3] / max(q[2] + q[3], 1)) for q in cs], lr_ind=lr, lr_ind_p=p,
                 p_pmm_below25=float(sst.binom.cdf(n11, n1, .25)) if n1 else 1., is_mean=float(isc.mean()),
                 p_cov_tost=max(float(LS.fixedb_t((1 - miss) - .78, key=key)['p_one']), p_less(1 - miss, .82, key)))
        if nm != 'r53':
            ni = fb_upper_p(isc - isc_r, .01 * isc_r.mean(), key)
            x.update(is_vs_r53=float(isc.mean() / isc_r.mean() - 1), is_ni_ub=ni['ub'], is_ni_margin=float(.01 * isc_r.mean()), is_ni_p=ni['p'], is_ni_met=bool(ni['ub'] <= .01 * isc_r.mean()))
            x['rule'], x['family_p'] = b75_rule(x); x['rule_met'] = bool(all(x['rule'].values()))
        out[nm] = x
    return out

def b75_diag(D, K, RM, R75_old):
    """fix round 2 (D-B7-14..16): re-evaluation of the B7.5 bands, which are recomputed unchanged (asserted against the registered numbers):
    (a) the registered evaluation (common origins: every band defined; 4 h at 00, 04, ..., 20 UTC) reproduced; (b) the primary statistic
    for the register (sr): the S2 DM-HLN t of the per-origin interval-score differential R53 - PID at the registered origins; (c) each band
    on its own origins (R53, ACI, PID where those three exist; the tercile band where it and R53 exist); (d) 4 h: every phase (origins at
    k, k+4, ..., k+20 UTC for k = 0..3) and the pooled lag-4 statistic over all hourly origins; (e) diagnostics of the PID with one more
    hour of feedback delay and without the scorecaster (registered phase and pooled). Nothing here changes a verdict basis."""
    log('B7.5 fix round 2: re-evaluation')
    HS = hourly_series(D); out = {}
    for arm, h, daily, sub in B75_SPEC:
        key = K[f'B7.5-{arm}']
        var = (('pid_delay+1h', h + 1, True), ('pid_no_scorecaster', h, False), ('pid_no_sc_delay+1h', h + 1, False))
        B = run_b75_band(HS, RM, h, daily, K, key, pid_variants=var)
        fin = {nm: np.isfinite(B[nm][0]) & np.isfinite(B[nm][1]) & np.isfinite(B['z']) for nm in B75_BANDS}
        ok = fin['r53'] & fin['terc'] & fin['aci'] & fin['pid']
        hr = B['ts'].hour.values
        if sub > 1:
            if not np.array_equal((B['J'] % sub) == 0, (hr % sub) == 0): raise RuntimeError('B7.5 phase check: J % 4 and the UTC hour disagree')
        ph0 = ((hr % sub) == 0) if sub > 1 else np.ones(len(hr), bool)
        bands = {nm: B[nm] for nm in B75_BANDS}
        res = dict(registered={}, own={}, own_terc={}, phases={}, pooled={}, variants={}, n_dropped_common={}, dropped_span={})
        # (a) registered evaluation, asserted equal to the stored numbers
        for w in WIN:
            e = b75_eval_sel(B, ok & ph0, w, h, key, bands); res['registered'][w] = e
            o = R75_old[arm]['windows'][w]
            if e['n'] != o['n']: raise RuntimeError(f'B7.5 {arm} {w}: n {e["n"]} != registered {o["n"]}')
            for nm in B75_BANDS:
                for fld in ('coverage', 'p_miss_after_miss', 'lr_ind_p', 'is_mean'):
                    a_, b_ = e[nm][fld], o[nm][fld]
                    if not (abs(a_ - b_) <= 1e-12 * max(1., abs(b_))): raise RuntimeError(f'B7.5 {arm} {w} {nm} {fld}: {a_} != registered {b_}')
        # (b) sr: S2 DM-HLN t of IS(R53) - IS(PID) at the registered origins (h = 1 step: the origins do not overlap)
        e2 = res['registered']['S2']; dm = LS.dm_hln(e2['_isc']['r53'] - e2['_isc']['pid'], h=1, key=key)
        res['sr_s2'] = dict(stat=float(dm['stat']), p=float(dm['p_one']), n=int(e2['n']), what='S2 DM-HLN t of the per-origin interval-score differential R53 - PID (registered origins)')
        # (c) own origins
        own = fin['r53'] & fin['aci'] & fin['pid']
        for w in WIN:
            res['own'][w] = b75_eval_sel(B, own & ph0, w, h, key, {nm: B[nm] for nm in ('r53', 'aci', 'pid')})
            res['own_terc'][w] = b75_eval_sel(B, fin['terc'] & fin['r53'] & ph0, w, h, key, {'terc': B['terc']})
            mm = wmask(B['ts'], WIN[w], h, unit='h') & ph0; dr = mm & own & ~ok
            res['n_dropped_common'][w] = int(dr.sum())
            res['dropped_span'][w] = [str(B['ts'][dr].min()), str(B['ts'][dr].max())] if dr.any() else None
        # (d) phases and pooled (4 h)
        allb = dict(bands, **B['pid_var'])
        if sub > 1:
            for w in WIN:
                res['phases'][w] = {k: b75_eval_sel(B, ok & ((hr % sub) == k), w, h, key, bands) for k in range(sub)}
                res['pooled'][w] = b75_pooled(B, ok, w, h, key, allb, sub)
        # (e) PID variants at the registered phase
        for w in WIN:
            okv = ok & ph0
            for nm in B['pid_var']: okv = okv & np.isfinite(B['pid_var'][nm][0])
            res['variants'][w] = b75_eval_sel(B, okv, w, h, key, dict(pid=B['pid'], **B['pid_var']))
        # per-origin misses of every band and variant on every hourly origin (4 h: all phases), for the vault spec and for checking
        if sub > 1:
            mm = np.zeros(len(hr), bool)
            for w in WIN: mm |= wmask(B['ts'], WIN[w], h, unit='h')
            mm &= ok; sgm = B['sig'][mm]; yv = B['z'][mm] * sgm
            df = pd.DataFrame({nm: ((yv < l0[mm] * sgm) | (yv > h0[mm] * sgm)).astype(np.int8) for nm, (l0, h0) in allb.items()}, index=B['ts'][mm])
            df['phase'] = hr[mm] % sub
            df['window'] = np.select([np.asarray(wmask(B['ts'], WIN[w], h, unit='h'))[mm] for w in WIN], list(WIN), default='')
            res['_all_origins'] = df
        res['params'] = B['params']
        out[arm] = res
    return out

# ===================================================================================================================== B7.6 touch probabilities
H_SUB = (60, 120, 240, 360, 720)
H_DAY = (1, 2, 3, 7)
LEVELS = (.8, .5, .2)
OFFS = np.round(np.arange(1, 13) * .25, 2)

@njit(cache=False)
def _touch_query(rank, srt, end, J, win, min_n, probs, thr_c, thr_v):
    """pool = samples with end <= J (and end > J - win when win > 0); per J: quantiles at probs, counts of pool values <= each constant
    threshold thr_c and <= each per-origin threshold thr_v[c, :], and the pool size"""
    n = len(rank); tree = np.zeros(n + 1, np.int64); top = 1
    while top * 2 <= n: top *= 2
    nJ = len(J); Q = np.full((nJ, len(probs)), np.nan); Cc = np.full((nJ, len(thr_c)), np.nan); Cv = np.full((nJ, thr_v.shape[1]), np.nan); M = np.zeros(nJ, np.int64)
    p = 0; q = 0; m = 0
    pc = np.searchsorted(srt, thr_c, side='right')
    for c in range(nJ):
        while p < n and end[p] <= J[c]:
            _fw_add(tree, rank[p] + 1, 1); m += 1; p += 1
        if win > 0:
            while q < p and end[q] <= J[c] - win:
                _fw_add(tree, rank[q] + 1, -1); m -= 1; q += 1
        M[c] = m
        if m < min_n: continue
        for k in range(len(probs)): Q[c, k] = _fw_q(tree, srt, m, probs[k], top)
        for k in range(len(thr_c)):
            i = pc[k]; s = 0
            while i > 0:
                s += tree[i]; i -= i & (-i)
            Cc[c, k] = s
        for k in range(thr_v.shape[1]):
            x = thr_v[c, k]
            if not np.isfinite(x): continue
            i = np.searchsorted(srt, x, side='right'); s = 0
            while i > 0:
                s += tree[i]; i -= i & (-i)
            Cv[c, k] = s
    return Q, Cc, Cv, M

def ranked(vals):
    o = np.argsort(vals, kind='stable'); rk = np.empty(len(vals), np.int64); rk[o] = np.arange(len(vals)); return rk, vals[o].astype(np.float64)

def logit_ml(X, y, b0, iters=50):
    """logistic ML by safeguarded Newton (fix round 1, D-B7-12): the step is the minimum-norm solution of H s = g (no movement along
    directions the data do not identify) and is halved until the negative log-likelihood does not rise; a non-finite or worse start
    falls back to zeros. Returns (beta, converged, iterations)."""
    def nll(b):
        z = X @ b; return float(np.sum(np.logaddexp(0., z) - y * z))
    b = np.asarray(b0, float).copy(); f = nll(b); z0 = np.zeros(X.shape[1]); f0 = nll(z0)
    if not np.isfinite(f) or f > f0: b, f = z0, f0
    conv = False
    for it in range(iters):
        pz = 1 / (1 + np.exp(-np.clip(X @ b, -30, 30))); g = X.T @ (y - pz); H = (X * (pz * (1 - pz))[:, None]).T @ X
        st = np.linalg.lstsq(H, g, rcond=1e-10)[0]; t = 1.; moved = False
        while t > 1e-10:
            bn = b + t * st; fn = nll(bn)
            if np.isfinite(fn) and fn <= f + 1e-9 * max(1., abs(f)): moved = True; break
            t /= 2
        if not moved: conv = bool(np.max(np.abs(g)) < 1e-6 * max(1., len(y))); break
        b, f = bn, fn
        if np.max(np.abs(t * st)) < 1e-9: conv = True; break
    return b, conv, it + 1

def wf_logit_warm(o_day, X, y, H_days, refits, key, iters=50, o_time=None, h_min=None):
    """walk-forward logistic regression (ML by safeguarded Newton, warm-started from the previous fit) on label-closed rows; predicts the
    rows whose origin falls in [refit, next refit). Closure: daily origins (o_time None): lib.closed_pairs on the origin day, origin day +
    H_days <= refit day (an engine day's forecast is made at the next 00:00, so its outcome closes by the first prediction of the block).
    Sub-day origins (fix round 2, D-B7-13): o_time = the origin timestamps and h_min the horizon in minutes; a row trains iff
    o_time + h_min <= the refit timestamp (lib.closed_pairs, unit 'min'). The day-floored rule with H_days = ceil(h / 1 day) let a refit at
    00:00 of day a train on day a-1 origins whose outcome closed up to h hours after a. Each fit records how many rows the day-floored rule
    would have added (n_dropped_vs_day_rule) and their latest close after the refit (hours)."""
    lib.register().require(key)
    X = np.c_[np.ones(len(X)), np.asarray(X, float)]; y = np.asarray(y, float); pred = np.full(len(y), np.nan); b = np.zeros(X.shape[1]); fits = []
    od = pd.DatetimeIndex(o_day); rf = list(pd.DatetimeIndex(refits)) + [od.max() + pd.Timedelta(days=1)]
    okr = np.isfinite(y) & np.all(np.isfinite(X), 1)
    ot = None if o_time is None else pd.DatetimeIndex(o_time)
    for a, bb in zip(rf[:-1], rf[1:]):
        kd = lib.closed_pairs(a, od, H_days) & okr
        if ot is None: k = kd; extra = {}
        else:
            k = lib.closed_pairs(a, ot, int(h_min), unit='min') & okr; dr = kd & ~k
            late = (ot[dr] + pd.Timedelta(int(h_min), 'min') - a) / pd.Timedelta(hours=1) if dr.any() else []
            extra = dict(n_dropped_vs_day_rule=int(dr.sum()), max_close_after_refit_h=float(np.max(late)) if len(late) else 0., n_added_vs_day_rule=int((k & ~kd).sum()))
        if k.sum() < 200 or len(np.unique(y[k])) < 2: continue
        b, conv, nit = logit_ml(X[k], y[k], b, iters)
        te = np.asarray((od >= a) & (od < bb)) & np.all(np.isfinite(X), 1)
        pred[te] = 1 / (1 + np.exp(-np.clip(X[te] @ b, -30, 30))); fits.append(dict(refit=str(a.date()), n=int(k.sum()), beta=[float(x) for x in b], converged=conv, iterations=nit, **extra))
    return pred, fits

def b76_horizon(AH, h_min, sub, c, hi, lo, ts, spread_bp, avail, K, seed, fit_every='90D', subday_closure='time'):
    """one horizon: allhz touch levels and dense grid, the three benchmarks, outcomes; per side. Returns per-origin frames.
    subday_closure 'time' (fix round 2, D-B7-13): the sub-day logistic trains on rows with origin time + h <= refit time; 'day' = the
    registered run's day-floored rule (kept only to document the change)."""
    if sub:
        k = h_min // 5; w = 288; min_n = 200; win = 730 * 288
        J = np.flatnonzero((ts.hour.values * 60 + ts.minute.values) % 60 == 0)
        h_steps = h_min // 60; Hd = int(math.ceil(h_min / 1440))
    else:
        k = h_min; w = 30; min_n = 60; win = 730; J = np.arange(len(c)); h_steps = k; Hd = k
    v = AH._vol(c, w); r, dn, up = AH._fwd(c, hi, lo, k)
    ok = np.isfinite(dn) & np.isfinite(up) & np.isfinite(v) & (v > 0); s = np.flatnonzero(ok); end = (s + k).astype(np.int64)
    ydn = dn / v; yup = up / v; sk = math.sqrt(k)
    J = J[np.isfinite(v[J]) & (v[J] > 0)]
    out = {}
    for side in ('dn', 'up'):
        sgn = 1. if side == 'dn' else -1.
        vals = (ydn[s] if side == 'dn' else -yup[s]).astype(np.float64)        # 'up' negated: everything is a lower-tail query
        rk, srt = ranked(vals)
        Q, Cc, _, M = _touch_query(rk, srt, end, J.astype(np.int64), win, min_n, np.array(LEVELS, np.float64), (-OFFS * sk).astype(np.float64), np.zeros((len(J), 0)))
        # level offsets in v units, signed so that a down level below the price is negative (up: the quantile of -yup at p = -(1-p) quantile of yup)
        o = Q                                              # (nJ, 3): dn: Q_p(ydn); up: Q_p(-yup) = -Q_{1-p}(yup)
        # static benchmark: expanding pool of raw excursions (log moves), same orientation
        raw = (dn[s] if side == 'dn' else -up[s]).astype(np.float64); rk2, srt2 = ranked(raw)
        thr_raw = o * v[J][:, None]
        _, _, Cv2, M2 = _touch_query(rk2, srt2, end, J.astype(np.int64), 0, min_n, np.array([.5]), np.zeros(0), thr_raw)
        yJ = (ydn[J] if side == 'dn' else -yup[J])
        fin = np.isfinite(yJ) & (J + k < len(c))
        hit_lv = (yJ[:, None] <= o).astype(float); hit_lv[~fin] = np.nan
        p_all = np.broadcast_to(np.array(LEVELS), o.shape).astype(float)
        refl = np.where(o >= 0, 1., np.minimum(1., 2 * sst.norm.cdf(-np.abs(o) / sk)))
        stat = Cv2 / np.maximum(M2[:, None], 1)
        grid_p = Cc / np.maximum(M[:, None], 1); hit_gr = (yJ[:, None] <= (-OFFS * sk)[None, :]).astype(float); hit_gr[~fin] = np.nan
        # logistic (state-dependent): rows = the grid events of every origin; features: offset in sigma_h units, its square, log sigma_h,
        # spread (bp), availability, sin/cos of the hour (sub-day)
        nJ = len(J); lsig = np.log(v[J] * sk)
        hr = ts[J].hour.values + ts[J].minute.values / 60.
        def feats(ostd):
            cols = [ostd, ostd ** 2, np.repeat(lsig[:, None], ostd.shape[1], 1), np.repeat(spread_bp[J][:, None], ostd.shape[1], 1), np.repeat(avail[J][:, None], ostd.shape[1], 1)]
            if sub: cols += [np.repeat(np.sin(2 * np.pi * hr / 24)[:, None], ostd.shape[1], 1), np.repeat(np.cos(2 * np.pi * hr / 24)[:, None], ostd.shape[1], 1)]
            return np.stack([x.ravel() for x in cols], 1)
        og = np.repeat(OFFS[None, :], nJ, 0); Xg = feats(og); yg = hit_gr.ravel()
        od = pd.DatetimeIndex(np.repeat(ts[J].floor('D').values, len(OFFS))).tz_localize('UTC')
        refits = pd.date_range(T('2017-01-01'), ts[J][-1], freq=fit_every)
        ot = pd.DatetimeIndex(np.repeat(ts[J].values, len(OFFS))).tz_localize('UTC') if (sub and subday_closure == 'time') else None
        pg, fits = wf_logit_warm(od, Xg, yg, Hd, refits, K['B7.6-logistic'], o_time=ot, h_min=h_min if sub else None)
        # predict the level events with the model active for each origin (the same coefficients by block)
        ol = -o / sk                                       # positive when the level lies beyond the price on its side
        Xl = feats(ol); pl = np.full(Xl.shape[0], np.nan); odl = pd.DatetimeIndex(np.repeat(ts[J].floor('D').values, 3)).tz_localize('UTC')
        rf = list(refits) + [odl.max() + pd.Timedelta(days=1)]; fi = {f['refit']: f for f in fits}
        for a, bb in zip(rf[:-1], rf[1:]):
            f = fi.get(str(a.date()))
            if f is None: continue
            te = np.asarray((odl >= a) & (odl < bb)); bvec = np.array(f['beta'])
            Xa = np.c_[np.ones(te.sum()), Xl[te]]; pl[te] = 1 / (1 + np.exp(-np.clip(Xa @ bvec, -30, 30)))
        out[side] = dict(J=J, p_allhz=p_all, hit_lv=hit_lv, refl=refl, static=stat, logit=pl.reshape(nJ, 3), grid_p=grid_p, grid_hit=hit_gr,
                         grid_refl=np.broadcast_to(np.minimum(1., 2 * sst.norm.cdf(-OFFS)), grid_p.shape), grid_logit=pg.reshape(nJ, len(OFFS)), fits=fits[-3:], n_fits=len(fits),
                         n_converged=int(sum(1 for f_ in fits if f_.get('converged'))), max_abs_beta=float(max((max(abs(v) for v in f_['beta']) for f_ in fits), default=0.)),
                         closure=dict(rule=('origin time + h <= refit time' if (sub and subday_closure == 'time') else 'origin day + ceil(h / 1 day) <= refit day'),
                                      n_dropped_vs_day_rule=int(sum(f_.get('n_dropped_vs_day_rule', 0) for f_ in fits)),
                                      n_added_vs_day_rule=int(sum(f_.get('n_added_vs_day_rule', 0) for f_ in fits)),
                                      max_close_after_refit_h=float(max((f_.get('max_close_after_refit_h', 0.) for f_ in fits), default=0.)),
                                      n_train_rows_total=int(sum(f_['n'] for f_ in fits))),
                         ts=ts[J], h_steps=h_steps)
    return out

def run_b76(D, K, AH, seed, subday_closure='time'):
    log('B7.6: touch probabilities')
    q = lib.cex_quotes() if D.real else None
    out = dict(h={})
    lab5, c5, h5, l5, _ = D.B5; ts5 = pd.to_datetime(lab5 * 60, unit='s', utc=True)
    E = D.E[D.E.index >= T('2015-06-01')]; tsd = E.index + pd.Timedelta(days=1)          # the engine close of day D is the minute D+1 00:00
    def spread_at(ts):
        sp = np.full(len(ts), 4.4); av = np.zeros(len(ts))
        if q is not None and len(q):
            hs = q.half_spread; mi = pd.DatetimeIndex(ts); j = hs.reindex(mi).values      # quote minute stamped at the origin minute
            okq = np.isfinite(j); sp[okq] = 2e4 * j[okq]; av[okq] = 1.
        return sp, av
    sp5, av5 = spread_at(ts5); spd, avd = spread_at(tsd)
    for h in H_SUB + tuple(x * 1440 for x in H_DAY):
        sub = h < 1440
        if sub: R = b76_horizon(AH, h, True, c5, h5, l5, ts5, sp5, av5, K, seed, subday_closure=subday_closure)
        else: R = b76_horizon(AH, h // 1440, False, E.close.values, E.high.values, E.low.values, E.index, spd, avd, K, seed)
        out['h'][h] = b76_eval(R, h, K, seed)
    return out

def b76_eval(R, h, K, seed):
    """per window: levels part (allhz p vs reflection, static, logistic), MCB bands; logistic vs allhz; dense grid reported"""
    res = dict(windows={})
    ts = R['dn']['ts']; hs = R['dn']['h_steps']; unit = 'min' if h < 1440 else 'D'; Hq = h if h < 1440 else h // 1440
    for w, win in WIN.items():
        m = wmask(ts, win, Hq, unit=unit)
        A = {k: np.c_[R['dn'][k][m], R['up'][k][m]] for k in ('p_allhz', 'hit_lv', 'refl', 'static', 'logit')}
        Gd = {k: np.c_[R['dn'][k][m], R['up'][k][m]] for k in ('grid_p', 'grid_hit', 'grid_refl', 'grid_logit')}
        okr = np.all(np.isfinite(np.c_[A['p_allhz'], A['hit_lv'], A['refl'], A['static'], A['logit']]), 1)
        n = int(okr.sum()); ow = dict(n_origins=n)
        if n < 100: ow['note'] = 'too few origins'; res['windows'][w] = ow; continue
        y = A['hit_lv'][okr]; bs = {k: ((A[k][okr] - y) ** 2) for k in ('p_allhz', 'refl', 'static', 'logit')}
        ow['touch_rate_by_level'] = {f'{s}{lv}': float(np.mean(y[:, j + 3 * si])) for si, s in enumerate(('dn', 'up')) for j, lv in enumerate(LEVELS)}
        ow['bs'] = {k: float(v.mean()) for k, v in bs.items()}
        for b in ('refl', 'static', 'logit'):
            d = (bs[b] - bs['p_allhz']).mean(1); dm = LS.dm_hln(d, h=hs, key=K['B7.6-allhz'])
            ow[f'allhz_vs_{b}'] = dict(bss=float(1 - bs['p_allhz'].mean() / bs[b].mean()), dm_stat=dm['stat'], dm_p=dm['p_one'])
        d = (bs['p_allhz'] - bs['logit']).mean(1); dm = LS.dm_hln(d, h=hs, key=K['B7.6-logistic'])
        ow['logit_vs_allhz'] = dict(bss=float(1 - bs['logit'].mean() / bs['p_allhz'].mean()), dm_stat=dm['stat'], dm_p=dm['p_one'])
        ow['corp_allhz'] = corp_pooled(A['p_allhz'][okr].ravel(), y.ravel(), B=500, seed=seed, key=K['B7.6-allhz'])
        ow['corp_logit'] = corp_pooled(A['logit'][okr].ravel(), y.ravel(), B=200, seed=seed, key=K['B7.6-logistic'])
        # dependence-preserving bands (fix round 2, D-B7-18; diagnostic, the pre-set band above decides): origins independent (block 1)
        # and circular blocks of max(horizon in origin steps, n^(1/3)) origins
        Lb = int(max(hs, math.ceil(n ** (1 / 3))))
        ow['corp_dep'] = dict(block_len=Lb,
                              allhz=dict(origin_iid=corp_block_band(A['p_allhz'][okr], y, 1, B=200, seed=seed + 7, key=K['B7.6-allhz']),
                                         block=corp_block_band(A['p_allhz'][okr], y, Lb, B=200, seed=seed + 8, key=K['B7.6-allhz'])),
                              logit=dict(origin_iid=corp_block_band(A['logit'][okr], y, 1, B=200, seed=seed + 9, key=K['B7.6-logistic']),
                                         block=corp_block_band(A['logit'][okr], y, Lb, B=200, seed=seed + 10, key=K['B7.6-logistic'])))
        okg = np.all(np.isfinite(np.c_[Gd['grid_p'], Gd['grid_hit'], Gd['grid_logit']]), 1)
        if okg.sum() >= 100:
            yg = Gd['grid_hit'][okg]; bg = {k: ((Gd[k][okg] - yg) ** 2) for k in ('grid_p', 'grid_refl', 'grid_logit')}
            gr = dict(n_origins=int(okg.sum()), bs={k: float(v.mean()) for k, v in bg.items()})
            for b in ('grid_refl', 'grid_logit'):
                dd = (bg[b] - bg['grid_p']).mean(1); dmg = LS.dm_hln(dd, h=hs, key=K['B7.6-allhz'])
                gr[f'vs_{b}'] = dict(bss=float(1 - bg['grid_p'].mean() / bg[b].mean()), dm_stat=dmg['stat'], dm_p=dmg['p_one'])
            cg = corp_pooled(Gd['grid_p'][okg].ravel(), yg.ravel(), B=0, seed=seed, key=K['B7.6-allhz'])
            gr['corp'] = cg; ow['grid'] = gr
        ow['_d_allhz'] = {b: pd.Series((bs[b] - bs['p_allhz']).mean(1), index=ts[m][okr]) for b in ('refl', 'static', 'logit')}
        ow['_d_logit'] = pd.Series((bs['p_allhz'] - bs['logit']).mean(1), index=ts[m][okr])
        res['windows'][w] = ow
    res['logit_fits_last'] = dict(dn=R['dn']['fits'], up=R['up']['fits'], n_fits=R['dn']['n_fits'], n_converged=dict(dn=R['dn'].get('n_converged'), up=R['up'].get('n_converged')),
                                  max_abs_beta=dict(dn=R['dn'].get('max_abs_beta'), up=R['up'].get('max_abs_beta')),
                                  closure=dict(dn=R['dn'].get('closure'), up=R['up'].get('closure')))
    return res

# ===================================================================================================================== verdicts, family tests
MARG = {.01: (.005, .02), .025: (.0125, .0375), .99: (.005, .02), .975: (.0125, .0375)}

def power_labels():
    P = pd.read_csv(os.path.join(lib.OUT, 'power.csv'))
    P = P[P.kind == 'arm']
    return {r.arm: r.label for r in P.itertuples()}

def b71_verdicts(R, binance_check=None):
    V = {}; p = {'S1': {}, 'S2': {}}
    def src(a, h, w):
        e = R['h'][h]['j_windows' if a in ('j1', 'j2') else 'windows'][w]; return e, e.get('arms', {}).get(a)
    for w in ('S1', 'S2'):
        for a in B71_PASSABLE:
            ps = [(src(a, h, w)[1] or {}).get('dm_p', 1.) for h in (1, 7)]; p[w][a] = float(max(ps))
    holm10 = {w: dict(zip(B71_PASSABLE, LS.holm([p[w][a] for a in B71_PASSABLE]))) for w in p}
    bonf33 = {w: {a: min(1., FVOL_PLANNED * p[w][a]) for a in B71_PASSABLE} for w in p}
    for a in B71_PASSABLE + ['j1']:
        c = {}
        for w in ('S1', 'S2'):
            for h in (1, 7):
                e, x = src(a, h, w); x = x or {}
                inc = e.get('mcs', {}).get('included', [])
                c[f'{w}_h{h}_mcs_in_ref_out'] = bool(a in inc and 'ref' not in inc)
                c[f'{w}_h{h}_gain_ge_3pct'] = bool(x.get('gain', -9) >= .03)
                if a == 'e': c[f'{w}_h{h}_seen_dm_t_ge_3.8'] = bool(x.get('dm_stat', 0) >= 3.8)
                if a == 'j2':
                    jj = e.get('j2_vs_j1', {}); c[f'{w}_h{h}_j2_beats_j1'] = bool(jj.get('dm_p', 1) < .05 and jj.get('d_mean', 0) > 0)
        for h in (1, 7): c[f'pbo_h{h}_lt_0.5'] = bool(R['h'][h]['pbo']['pbo'] < .5)
        v = dict(conditions=c)
        if a == 'j1':
            v.update(status='failed', verdict='cannot pass (j2 baseline only, PREREG B7.1)', rule_met=False); V[a] = v; continue
        fam = 'met' if all(bonf33[w][a] < .05 for w in p) else ('not met' if any(holm10[w][a] >= .05 for w in p) else 'pending B8/B9')
        v.update(family_p=dict(S1=p['S1'][a], S2=p['S2'][a]), holm_within_b71=dict(S1=holm10['S1'][a], S2=holm10['S2'][a]),
                 bonferroni33=dict(S1=bonf33['S1'][a], S2=bonf33['S2'][a]), family=fam)
        s3 = [(src(a, h, 'S3')[1] or {}).get('gain') for h in (1, 7)]
        v['s3_gain'] = s3; rule = all(c.values())
        v['rule_met'] = rule
        if rule and fam != 'not met':
            if any(g is None for g in s3): v['s3'] = 'S3 kill not applicable'
            else: v['s3'] = 'survived S3 (same sign)' if all(g > 0 for g in s3) else 'killed in S3 (opposite sign or zero)'
            if binance_check is not None: v['binance'] = binance_check(a)
        ok = rule and fam == 'met' and v.get('s3', '').startswith('survived') and (v.get('binance', {}).get('same_sign', False))
        pend = rule and fam == 'pending B8/B9' and v.get('s3', '').startswith('survived') and v.get('binance', {}).get('same_sign', False)
        v['status'] = 'passed' if ok else ('pending' if pend else 'failed')
        v['verdict'] = ('pass' if ok else ('rule met; family Holm pending B8/B9' if pend else ('fail: ' + ', '.join(k for k, x in c.items() if not x)[:400] if not rule
                        else f"fail: family {fam}" if fam == 'not met' else f"fail: {v.get('s3')} / Binance {v.get('binance')}")))
        V[a] = v
    return V, p

def b72_verdicts(R72, pbo):
    V = {}; p = {'S1': {}, 'S2': {}}
    arms_h = dict(t=(1, 5), evt=(1, 5), evt_hmm=(1, 5), qgbm=(1, 5), cqr=(1, 7))
    for a, hs in arms_h.items():
        c = {}; pw = {}
        for w in ('S1', 'S2'):
            pm = []
            for h in hs:
                ow = R72[h].get(w, {})
                for cell, cv in ow.get('cells', {}).items():
                    x = cv[a]; tau = float(cell[1:]); lo, hi = MARG[tau]
                    pre = f'{w}_h{h}_{cell}'
                    c[pre + '_kupiec'] = x['kupiec_p'] > .05; c[pre + '_lr_ind'] = x['lr_ind_p'] > .05; c[pre + '_lr_cc'] = x['lr_cc_p'] > .05
                    c[pre + '_rate_ci_in_margin'] = bool(x['rate_ci90'][0] is not None and x['rate_ci90'][0] >= lo and x['rate_ci90'][1] <= hi)
                    c[pre + '_tick_below_both'] = bool(x['tick'] < cv['gauss']['tick'] and x['tick'] < cv['hist']['tick'])
                    inc = cv['_mcs']['included']; c[pre + '_mcs_in_bench_out'] = bool(a in inc and 'gauss' not in inc and 'hist' not in inc)
                    pm += [x['dm_vs_gauss']['p'], x['dm_vs_hist']['p']]
                if not ow.get('cells'): c[f'{w}_h{h}_evaluated'] = False
            p[w][a] = float(max(pm)) if pm else 1.
        c['pbo_lt_0.5'] = bool(pbo < .5)
        s3 = []
        for h in hs:
            for cell, cv in R72[h].get('S3', {}).get('cells', {}).items():
                s3 += [cv[a]['dm_vs_gauss']['gain'], cv[a]['dm_vs_hist']['gain']]
        V[a] = dict(conditions=c, rule_met=bool(all(c.values())), s3_tick_gains=s3)
    return V, p

def b73_verdicts(R73):
    V = {}; p = {'S1': {}, 'S2': {}}
    for s in B73_SRC:
        for mth in ('isotonic', 'platt'):
            a = f'{s}-{mth}'; c = {}
            for w in ('S1', 'S2'):
                ow = R73[s]['windows'].get(w, {})
                if 'raw' not in ow: c[f'{w}_evaluated'] = False; p[w][a] = 1.; continue
                rw, rc = ow['raw'], ow[mth]
                c[f'{w}_raw_bss_pos_dm'] = bool(rw['bss'] > 0 and rw['dm_p'] < .05)
                c[f'{w}_recal_bss_pos_dm'] = bool(rc['bss'] > 0 and rc['dm_p'] < .05)
                c[f'{w}_recal_mcb_in_band'] = bool(rc['corp']['mcb_inside'])
                c[f'{w}_dsc_not_lower_5pct'] = bool(rc['corp']['dsc'] >= .95 * rw['corp']['dsc'])
                p[w][a] = float(max(rw['dm_p'], rc['dm_p']))
            s3 = R73[s]['windows'].get('S3', {}).get(mth, {}).get('bss')
            V[a] = dict(conditions=c, rule_met=bool(all(c.values())), s3_bss=s3)
    return V, p

def b74_verdicts(R74):
    V = {}; p = {'S1': {}, 'S2': {}}
    for a in ('b', 'c', 'd', 'e', 'f', 'g', 'h'):
        c = {}
        for w in ('S1', 'S2'):
            pm = []
            for h in (1, 7):
                ow = R74['h'][h]['windows'].get(w, {}); x = ow.get('arms', {}).get(a)
                if not x: c[f'{w}_h{h}_evaluated'] = False; continue
                inc = ow['mcs']['included']
                c[f'{w}_h{h}_mcs_in_a_out'] = bool(a in inc and 'a' not in inc)
                c[f'{w}_h{h}_dm_vs_a_p_lt_.05'] = bool(x['dm_p'] < .05)
                c[f'{w}_h{h}_cov80_terciles_78_82'] = bool(all(.78 <= q <= .82 for q in x['cov80_terc']))
                pm.append(x['dm_p'])
            p[w][a] = float(max(pm)) if pm else 1.
        for h in (1, 7): c[f'pbo_h{h}_lt_0.5'] = bool(R74['h'][h]['pbo']['pbo'] < .5)
        s3 = [R74['h'][h]['windows'].get('S3', {}).get('arms', {}).get(a, {}).get('gain_vs_a') for h in (1, 7)]
        V[a] = dict(conditions=c, rule_met=bool(all(c.values())), s3_gain_vs_a=s3)
    for a in ('f', 'iii'):
        c = {}; pm = []
        for h in (1, 7):
            cr = R74['h'][h].get('combiner_rule', {}).get(a)
            if not cr: c[f'h{h}_evaluated'] = False; continue
            c[f'S2_h{h}_noninferior_1pct'] = bool(cr['ni_met']); c[f'S2_h{h}_better_than_median_member'] = bool(cr['vs_median_dm_p'] < .05)
            pm += [cr['ni_p'], cr['vs_median_dm_p']]
        for h in (1, 7): c[f'pbo_h{h}_lt_0.5'] = bool(R74['h'][h]['pbo']['pbo'] < .5)
        V[a + '|comb'] = dict(conditions=c, rule_met=bool(all(c.values())))
        p['S2'][a + '|comb'] = float(max(pm)) if pm else 1.
    for a in ('ii', 'iv', 'v'):
        V[a] = dict(conditions={}, rule_met=False, note='report-only (no pass rule of its own)')
    return V, p

def b75_verdicts(R75):
    V = {}; p = {'S1': {}, 'S2': {}}
    for a in ('1h', '4h', '1d'):
        c = {}
        for w in ('S1', 'S2'):
            ow = R75[a]['windows'].get(w, {}); x = ow.get('pid')
            if not x: c[f'{w}_evaluated'] = False; p[w][a] = 1.; continue
            c[f'{w}_pmm_le_22'] = bool(x['p_miss_after_miss'] <= .22); c[f'{w}_pmm_ci_hi_le_25'] = bool(x['pmm_ci90'][1] <= .25)
            c[f'{w}_lr_ind_p_gt_.05'] = bool(x['lr_ind_p'] > .05)
            c[f'{w}_cov_ci_in_78_82'] = bool(x['cov_ci90'][0] is not None and x['cov_ci90'][0] >= .78 and x['cov_ci90'][1] <= .82)
            c[f'{w}_cov_point_79_81'] = bool(.79 <= x['coverage'] <= .81)
            c[f'{w}_is_noninferior_1pct'] = bool(x['is_ni_met'])
            p[w][a] = float(max(x['p_pmm_below25'], x['p_cov_tost'], x['is_ni_p']))
        x3 = R75[a]['windows'].get('S3', {}).get('pid')
        s3 = None if not x3 else dict(pmm=x3['p_miss_after_miss'], coverage=x3['coverage'], is_vs_r53=x3.get('is_vs_r53'),
                                       same_side=bool(x3['p_miss_after_miss'] <= .25 and .78 <= x3['coverage'] <= .82 and x3.get('is_vs_r53', 1) <= .01))
        V[a] = dict(conditions=c, rule_met=bool(all(c.values())), s3=s3)
    d = R75['daily-hl']; c = {}
    for w in ('S1', 'S2'):
        ow = d['windows'].get(w, {}); x = ow.get('aci')
        if not x: c[f'{w}_evaluated'] = False; p[w]['daily-hl'] = 1.; continue
        c[f'{w}_is_better_than_kHAR'] = bool(x['dm_vs_kHAR']['p'] < .05 and x['dm_vs_kHAR']['gain'] > 0)
        c[f'{w}_is_better_than_kEWMA'] = bool(x['dm_vs_kEWMA']['p'] < .05 and x['dm_vs_kEWMA']['gain'] > 0)
        p[w]['daily-hl'] = float(max(x['dm_vs_kHAR']['p'], x['dm_vs_kEWMA']['p']))
    for yr in range(2018, 2026):
        cy = d['years'].get(yr, {}).get('aci'); c[f'year{yr}_cov_err_le_2pts'] = bool(cy is not None and abs(cy - .8) <= .02)
    x3 = d['windows'].get('S3', {}).get('aci')
    V['daily-hl'] = dict(conditions=c, rule_met=bool(all(c.values())), s3_gains=None if not x3 else [x3['dm_vs_kHAR']['gain'], x3['dm_vs_kEWMA']['gain']])
    return V, p

def b76_verdicts(R76):
    V = {}; p = {'S1': {}, 'S2': {}}
    ca, cl = {}, {}; pa = {'S1': [], 'S2': []}; pl = {'S1': [], 'S2': []}; s3a = []; s3l = []
    for h, Rh in R76['h'].items():
        for w in ('S1', 'S2'):
            ow = Rh['windows'].get(w, {})
            if 'bs' not in ow: ca[f'{w}_h{h}_evaluated'] = False; cl[f'{w}_h{h}_evaluated'] = False; continue
            for b in ('refl', 'static', 'logit'):
                x = ow[f'allhz_vs_{b}']; ca[f'{w}_h{h}_bss_vs_{b}_pos_dm'] = bool(x['bss'] > 0 and x['dm_p'] < .05); pa[w].append(x['dm_p'])
            ca[f'{w}_h{h}_mcb_in_band'] = bool(ow['corp_allhz']['mcb_inside'])
            x = ow['logit_vs_allhz']; cl[f'{w}_h{h}_brier_below_allhz_dm'] = bool(x['bss'] > 0 and x['dm_p'] < .05); pl[w].append(x['dm_p'])
            cl[f'{w}_h{h}_mcb_in_band'] = bool(ow['corp_logit']['mcb_inside'])
        o3 = Rh['windows'].get('S3', {})
        if 'bs' in o3:
            s3a += [o3[f'allhz_vs_{b}']['bss'] for b in ('refl', 'static', 'logit')]; s3l.append(o3['logit_vs_allhz']['bss'])
    for w in ('S1', 'S2'):
        p[w]['allhz'] = float(max(pa[w])) if pa[w] else 1.; p[w]['logistic'] = float(max(pl[w])) if pl[w] else 1.
    V['allhz'] = dict(conditions=ca, rule_met=bool(all(ca.values())), s3_bss=s3a)
    V['logistic'] = dict(conditions=cl, rule_met=bool(all(cl.values())), s3_bss=s3l)
    return V, p

def s3_status(rule_met, fam_ok, vals, kind='gain'):
    if not (rule_met and fam_ok): return None
    vals = [v for v in (vals or []) if v is not None]
    if not vals: return 'S3 kill not applicable'
    return 'survived S3 (same sign)' if all(v > 0 for v in vals) else 'killed in S3 (opposite sign or zero)'

def fdist_family(V2, V3, V4, V5, V6, P2, P3, P4, P5, P6):
    """Holm (primary, D6.2) over the F-DIST members with a pass rule, per window; f enters twice (candidate rule and combiner (i) rule)"""
    names = ([f'B7.2-{a}' for a in V2] + [f'B7.3-{a}' for a in V3] + [f'B7.4-{a}' for a in ('b', 'c', 'd', 'e', 'f', 'g', 'h')] + ['B7.4-f|comb', 'B7.4-iii|comb']
             + [f'B7.5-{a}' for a in ('1h', '4h', '1d', 'daily-hl')] + ['B7.6-allhz', 'B7.6-logistic'])
    def pv(n, w):
        e, a = n.split('-', 1)
        d = {'B7.2': P2, 'B7.3': P3, 'B7.4': P4, 'B7.5': P5, 'B7.6': P6}[e]
        return d[w].get(a, 1.)
    out = {}
    for w in ('S1', 'S2'):
        nw = [n for n in names if not (w == 'S1' and n.endswith('|comb'))]          # the combiner rule names S2 only
        ps = [pv(n, w) for n in nw]; adj = LS.holm(ps); out[w] = dict(zip(nw, [float(x) for x in adj])); out[w + '_raw'] = dict(zip(nw, ps))
    return out, names

# ===================================================================================================================== assembly
def binance_check_fn(cov, seed, cache):
    """B7.1 survivors only (2.11): the arm vs har5_cal_bc on Binance BTCUSDT RV5 (same construction), QLIKE gain sign in S1 (from the
    Binance start, 2017-08-17) and S2 at h = 1 and 7"""
    def f(a):
        if 'D' not in cache:
            BA = binance_arrays('2017-08-17'); DB = Data(); DB.G = grid5_daily(BA); DB.G = DB.G[DB.G.index <= T('2026-11-30')]
            DB.rv1 = rv1_from_minutes(BA); DB.rv1 = DB.rv1[DB.rv1.index <= T('2026-11-30')]; cache['D'] = DB
        DB = cache['D']; out = {}
        for h in (1, 7):
            fb, ref, _ = b71_forecasts(DB, h, cov, seed, arms=[a]); rows = ref.index; rv = ref.realized.values
            for w, win in (('S1', (T('2017-08-17'), S1[1])), ('S2', S2)):
                m = wmask(rows, win, h) & np.isfinite(rv) & np.isfinite(fb['ref']) & np.isfinite(fb[a])
                if m.sum() < 30: out[f'{w}_h{h}'] = None; continue
                out[f'{w}_h{h}'] = float(1 - LS.qlike(rv[m], fb[a][m]).mean() / LS.qlike(rv[m], fb['ref'][m]).mean())
        vals = [v for v in out.values() if v is not None]
        return dict(gains=out, same_sign=bool(vals and all(v > 0 for v in vals)))
    return f

def daily_mean(s):
    s = pd.Series(s); return s.groupby(pd.DatetimeIndex(s.index).floor('D')).mean()

def stepm_cross(series_by_member, key, seed, B=2000):
    names = list(series_by_member); Df = pd.concat([daily_mean(series_by_member[n]).rename(n) for n in names], axis=1).sort_index()
    if Df.shape[1] == 0 or len(Df) < 50: return None
    r = LS.stepm(Df, B=B, seed=seed, key=key)
    return dict(names=names, t=dict(zip(names, [float(x) for x in r['t']])), p_adj=dict(zip(names, [float(x) for x in r['p_adj']])), n_days=len(Df))

def assemble(res, K, cov, seed):
    lab = power_labels(); fdr = json.load(open(os.path.join(lib.OUT, 'D6', 'program_fdr.json')))
    disc = json.load(open(os.path.join(lib.OUT, 'D6', 'contamination_discount.json')))
    R71, R72, R73, R74, R75, R76 = (res[k] for k in ('B7.1', 'B7.2', 'B7.3', 'B7.4', 'B7.5', 'B7.6'))
    cache = {}; V1, P1 = b71_verdicts(R71, binance_check_fn(cov, seed, cache))
    V2, P2 = b72_verdicts(R72['eval'], R72['pbo']['pbo']); V3, P3 = b73_verdicts(R73); V4, P4 = b74_verdicts(R74); V5, P5 = b75_verdicts(R75); V6, P6 = b76_verdicts(R76)
    fam, names = fdist_family(V2, V3, V4, V5, V6, P2, P3, P4, P5, P6)
    def famok(n, wins=('S1', 'S2')): return all(fam[w].get(n, 1.) < .05 for w in wins if n in fam[w])
    out = {}
    for a, v in V1.items(): out[f'B7.1-{a}'] = v
    for a, v in V2.items():
        fo = famok(f'B7.2-{a}'); v['family_holm'] = {w: fam[w].get(f'B7.2-{a}') for w in ('S1', 'S2')}
        v['s3'] = s3_status(v['rule_met'], fo, v['s3_tick_gains']); v['status'] = 'passed' if (v['rule_met'] and fo and v['s3'] and v['s3'].startswith('survived')) else 'failed'
        out[f'B7.2-{a}'] = v
    for a, v in V3.items():
        fo = famok(f'B7.3-{a}'); v['family_holm'] = {w: fam[w].get(f'B7.3-{a}') for w in ('S1', 'S2')}
        v['s3'] = s3_status(v['rule_met'], fo, [v['s3_bss']]); v['status'] = 'passed' if (v['rule_met'] and fo and v['s3'] and v['s3'].startswith('survived')) else 'failed'
        out[f'B7.3-{a}'] = v
    for a in ('b', 'c', 'd', 'e', 'f', 'g', 'h'):
        v = V4[a]; fo = famok(f'B7.4-{a}'); v['family_holm'] = {w: fam[w].get(f'B7.4-{a}') for w in ('S1', 'S2')}
        v['s3'] = s3_status(v['rule_met'], fo, v['s3_gain_vs_a']); cand = bool(v['rule_met'] and fo and v['s3'] and v['s3'].startswith('survived'))
        v['candidate_rule_passed'] = cand
        if a == 'f':
            vc = V4['f|comb']; foc = famok('B7.4-f|comb', ('S2',)); vc['family_holm'] = dict(S2=fam['S2'].get('B7.4-f|comb'))
            s3c = [R74['h'][h]['windows'].get('S3', {}).get('arms', {}).get('f', {}).get('gain_vs_a') for h in (1, 7)]
            vc['passed'] = bool(vc['rule_met'] and foc); v['combiner_i'] = vc; cand = cand or vc['passed']
        v['status'] = 'passed' if cand else 'failed'; out[f'B7.4-{a}'] = v
    vc = V4['iii|comb']; foc = famok('B7.4-iii|comb', ('S2',)); vc['family_holm'] = dict(S2=fam['S2'].get('B7.4-iii|comb'))
    vc['status'] = 'passed' if (vc['rule_met'] and foc) else 'failed'; out['B7.4-iii'] = vc
    for a in ('ii', 'iv', 'v'): out[f'B7.4-{a}'] = dict(V4[a], status='failed')
    for a, v in V5.items():
        fo = famok(f'B7.5-{a}'); v['family_holm'] = {w: fam[w].get(f'B7.5-{a}') for w in ('S1', 'S2')}
        if a == 'daily-hl': v['s3'] = s3_status(v['rule_met'], fo, v['s3_gains'])
        else:
            v['s3'] = None if not (v['rule_met'] and fo) else ('S3 kill not applicable' if v['s3'] is None else ('survived S3 (same side of every bound)' if v['s3']['same_side'] else 'killed in S3'))
        v['status'] = 'passed' if (v['rule_met'] and fo and v['s3'] and v['s3'].startswith('survived')) else 'failed'
        out[f'B7.5-{a}'] = v
    for a, v in V6.items():
        fo = famok(f'B7.6-{a}'); v['family_holm'] = {w: fam[w].get(f'B7.6-{a}') for w in ('S1', 'S2')}
        v['s3'] = s3_status(v['rule_met'], fo, v['s3_bss']); v['status'] = 'passed' if (v['rule_met'] and fo and v['s3'] and v['s3'].startswith('survived')) else 'failed'
        out[f'B7.6-{a}'] = v
    for arm in out: out[arm]['power_label'] = lab.get(arm)
    touch_rule = 'logistic model' if out['B7.6-logistic']['status'] == 'passed' else ('allhz FHS touch levels' if out['B7.6-allhz']['status'] == 'passed' else 'reflection rule (labelled)')
    # cross-family Holm on proposals (2.8 (i)): only B7.5-1h and B7.5-4h of B7 remain on the list (L.11); D1.1 (11) and D11.4 (5) not run
    prop = {}
    for a in ('B7.5-1h', 'B7.5-4h'):
        pa = max(fam['S1'].get(a, 1.), fam['S2'].get(a, 1.)); prop[a] = dict(family_adjusted_p=pa, bonferroni18=min(1., 18 * pa), passed_arm=out[a]['status'] == 'passed')
    hp = LS.holm([prop[a]['family_adjusted_p'] for a in prop])
    for a, x in zip(prop, hp): prop[a]['holm_within_b7'] = float(x); prop[a]['cross_family'] = ('met' if prop[a]['bonferroni18'] < .05 else ('not met' if x >= .05 else 'pending D1, D11'))
    # StepM cross-checks (Holm is primary, D6.2)
    sx = {}
    for w in ('S1', 'S2'):
        ser = {}
        for h in (1, 7):
            ev = R71['h'][h]['windows'][w]
            for a in B71_FULL:
                if a in ev.get('_d', {}): ser[f'{a}_h{h}'] = ev['_d'][a]
            ej = R71['h'][h]['j_windows'][w]
            if 'j2' in ej.get('_d', {}): ser[f'j2_h{h}'] = ej['_d']['j2']
        sx[f'F-VOL_{w}'] = stepm_cross(ser, K['B7.1-b'], seed + 101)
        ser = {}
        e2 = R72['eval'][1].get(w, {})
        if '_tick' in e2:
            for a in ('t', 'evt', 'evt_hmm', 'cqr', 'qgbm'): ser[f'B7.2-{a}'] = pd.Series(e2['_tick']['gauss'] - e2['_tick'][a], index=e2['_idx'])
        for s in B73_SRC:
            for mth in ('isotonic', 'platt'):
                o3 = R73[s]['windows'].get(w, {})
                if '_d' in o3: ser[f'B7.3-{s}-{mth}'] = o3['_d'][mth]
        o4 = R74['h'][1]['windows'].get(w, {})
        if '_crps' in o4:
            for a in B74_COUNTED: ser[f'B7.4-{a}'] = o4['_crps']['a'] - o4['_crps'][a]
        for a in ('1h', '4h', '1d'):
            o5 = R75[a]['windows'].get(w, {})
            if '_dis' in o5: ser[f'B7.5-{a}'] = o5['_dis']
        o5 = R75['daily-hl']['windows'].get(w, {})
        if '_dis' in o5: ser['B7.5-daily-hl'] = o5['_dis']
        o6 = R76['h'].get(1440, {}).get('windows', {}).get(w, {})
        if '_d_allhz' in o6: ser['B7.6-allhz'] = o6['_d_allhz']['refl']; ser['B7.6-logistic'] = o6['_d_logit']
        sx[f'F-DIST_{w}'] = stepm_cross(ser, K['B7.2-t'], seed + 102)
    # DSR (reported; forecast arms' bars do not include it): B7.1 h = 1 and B7.4 h = 1 in S2
    REG = lib.register(); TRr = REG.T.rows()
    def fam_count(f): return len({r['key'].split('|rerun')[0] for r in TRr if r.get('family') == f and r.get('status') != 'proposed'})
    dsr = {}
    for fname, items, extra in (('F-VOL', [(a, R71['h'][1]['windows']['S2'].get('_d', {}).get(a)) for a in B71_FULL], 9),
                                ('F-DIST', [(a, R74['h'][1]['windows']['S2'].get('_crps', {}).get('a') - R74['h'][1]['windows']['S2']['_crps'][a]) for a in B74_COUNTED] if '_crps' in R74['h'][1]['windows']['S2'] else [], 2)):
        items = [(a, np.asarray(d, float)) for a, d in items if d is not None]
        if not items: continue
        srs = [x.mean() / x.std(ddof=1) for _, x in items]; n = min(len(x) for _, x in items); vs = LS.var_sr_floor(srs, n); N = fam_count(fname) + extra
        for (a, x), sr in zip(items, srs):
            mo = LS.sr_moments(x); dsr[f'{fname}:{a}'] = dict(sr=float(sr), n=len(x), N=N, var_sr=vs, dsr=LS.dsr(sr, len(x), N, mo['skew'], mo['kurt'], vs))
    return dict(verdicts=out, fdist_holm=fam, fdist_names=names, fvol_p=P1, proposal_holm=prop, stepm_cross=sx, dsr=dsr, program_fdr=fdr,
                contamination_discount=dict(best_annualized_sr_null_q95=disc['best_annualized_sr_null_q95'], best_t_null_q95=disc['best_t_null_q95'], K=disc['K']),
                touch_rule=touch_rule, binance_cache=bool(cache))

def arm_stat(res, arm):
    """(sr = its t, n = observations) for the register (2.9)"""
    e, a = arm.split('-', 1)
    try:
        if e == 'B7.1':
            src = res['B7.1']['h'][1]['j_windows' if a in ('j1', 'j2') else 'windows']['S2']; x = src['arms'][a]; return x['dm_stat'], src['n']
        if e == 'B7.2':
            h = 7 if a == 'cqr' else 1; ow = res['B7.2']['eval'][h]['S2']; return ow['cells']['L0.01'][a]['dm_vs_gauss']['stat'], ow['n']
        if e == 'B7.3':
            s, m = a.rsplit('-', 1); ow = res['B7.3'][s]['windows']['S2']; return ow[m]['dm_stat'], ow['n']
        if e == 'B7.4':
            ow = res['B7.4']['h'][1]['windows']['S2']; return ow['arms'][a]['dm_stat'], ow['n']
        if e == 'B7.5':
            if a == 'daily-hl':
                ow = res['B7.5']['daily-hl']['windows']['S2']; return ow['aci']['dm_vs_kHAR']['stat'], ow['n']
            ow = res['B7.5'][a]['windows']['S2']; s_ = res.get('B7.5_fix2', {}).get(a, {}).get('sr_s2')   # fix round 2 (D-B7-16)
            return (s_['stat'] if s_ else None), ow['n']
        if e == 'B7.6':
            ow = res['B7.6']['h'][1440]['windows']['S2']
            return (ow['allhz_vs_refl']['dm_stat'] if a == 'allhz' else ow['logit_vs_allhz']['dm_stat']), ow['n_origins']
    except Exception: return None, None
    return None, None

def update_register(res, REG, K):
    V = res['family']['verdicts']; out = {}
    for arm, entry, hyp, fam in ARMS:
        v = V[arm]; k = K[arm]; sr, n = arm_stat(res, arm)
        sr = sr if (sr is not None and np.isfinite(sr)) else None
        st = v.get('status', 'failed')
        note = v.get('verdict') or ('rule met' if v.get('rule_met') else 'rule not met')
        if v.get('rule_met') and st != 'passed': note += '; family Holm or S3 kill not met' if st == 'failed' else '; family Holm pending B8/B9'
        if arm == 'B7.4-f' and v.get('combiner_i', {}).get('passed'): note += '; combiner (i) rule met'
        REG.update(k, 'ran', sr=sr, n=n, note=(note if st == 'pending' else None))
        if st in ('passed', 'failed'): REG.update(k, st, sr=sr, n=n, note=note)
        out[arm] = dict(status=st if st != 'pending' else 'ran (pending)', sr=sr, n=n, note=note, key=k)
    return out

def run_b72(D, K, seed, cov):
    log('B7.2: tail models')
    I = b72_inputs(D)
    MOD, diag = b72_models(D, I, seed, cov)
    ev = b72_eval(I, MOD, K, seed)
    es = b72_es_tests(I, MOD, K, seed)
    idx = I['idx']; r = I['r'][1]; names = ['t', 'evt', 'evt_hmm', 'cqr', 'qgbm']
    m = (wmask(idx, S1, 1) | wmask(idx, S2, 1)) & np.isfinite(r)
    for a in names: m &= np.all(np.isfinite(MOD[1][a]['q']), 1)
    Mx = np.c_[[-sum(LS.pinball(r[m], MOD[1][a]['q'][m, TAUS2.index(tau)], tau) for _, tau in CELLS2) for a in names]].T
    pbo = dict(pbo=LS.pbo_cscv(Mx, 16, key=K['B7.2-t'])['pbo'], n=int(m.sum()), arms=names)
    return dict(eval=ev, es=es, pbo=pbo, diag=diag, switch=I['sw'], _I=I, _MOD=MOD)

# ===================================================================================================================== outputs
def strip(o):
    if isinstance(o, dict): return {k: strip(v) for k, v in o.items() if not (isinstance(k, str) and k.startswith('_') and k != '_mcs')}
    if isinstance(o, list): return [strip(v) for v in o]
    return o

def write_files(res):
    os.makedirs(OUTD, exist_ok=True)
    R71 = res['B7.1']
    for h in (1, 7):
        f = R71['h'][h]['_f']; rows = R71['h'][h]['_rows']
        df = pd.DataFrame({k: v for k, v in f.items()}, index=rows); df['realized'] = R71['h'][h]['_rv']
        df.index.name = 'origin'; df.to_csv(os.path.join(OUTD, f'B7_1_forecasts_h{h}.csv.gz'), float_format='%.8g')
    I = res['B7.2']['_I']; MOD = res['B7.2']['_MOD']; rows = []
    for h in (1, 5, 7):
        for a, M in MOD[h].items():
            d = pd.DataFrame(M['q'], index=I['idx'], columns=[f'q{t}' for t in TAUS2]); d['model'] = a; d['h'] = h; d['r'] = I['r'][h]; d['sigma_hat'] = I['sig'][h]
            rows.append(d.dropna(subset=[f'q{TAUS2[0]}']))
    pd.concat(rows).rename_axis('origin').to_csv(os.path.join(OUTD, 'B7_2_var.csv.gz'), float_format='%.7g')
    R74 = res['B7.4']; parts = []
    for h in (1, 7):
        y = R74['h'][h]['_y']; M = R74['h'][h]['_M']
        d = pd.DataFrame({a: np.where(np.all(np.isfinite(M[a]), 1) & np.isfinite(y), LS.crps_quantiles(np.nan_to_num(y), np.nan_to_num(M[a])), np.nan) for a in B74_RACE}, index=R74['_idx'])
        d['y'] = y; d['h'] = h; parts.append(d)
    pd.concat(parts).rename_axis('origin').to_csv(os.path.join(OUTD, 'B7_4_crps.csv.gz'), float_format='%.7g')
    parts = []
    for a in ('1h', '4h', '1d'):
        for w, ow in res['B7.5'][a]['windows'].items():
            if '_miss' in ow: d = ow['_miss'].copy(); d['arm'] = a; d['window'] = w; parts.append(d)
    if parts: pd.concat(parts).rename_axis('origin').to_csv(os.path.join(OUTD, 'B7_5_misses.csv.gz'))
    ao = res.get('B7.5_fix2', {}).get('4h', {}).get('_all_origins')
    if ao is not None: ao.rename_axis('origin').to_csv(os.path.join(OUTD, 'B7_5_4h_all_origins.csv.gz'))
    with open(os.path.join(OUTD, 'B7.json'), 'w') as fh: json.dump(jsafe(strip(res)), fh, indent=1)

# ===================================================================================================================== main
def compute_heavy(D, K, AH, seed74, seed76, path):
    """worker: B7.4 and B7.6 (written to a scratch pickle)"""
    out = {'B7.4': run_b74(D, K, AH, seed74), 'B7.6': run_b76(D, K, AH, seed76)}
    with open(path, 'wb') as f: pickle.dump(out, f, protocol=5)
    return path

_HEAVY = {}

def _heavy_entry(path):
    """forked worker (fork start method: D, K and the snapshot modules are inherited, never pickled)"""
    compute_heavy(_HEAVY['D'], _HEAVY['K'], _HEAVY['AH'], SEEDS['B7.4'], SEEDS['B7.6'], path)

def compute(D, K, mods, cov, cm_end, workers=2):
    AH, RM = mods['allhz'], mods['rangemodel']
    res = {}
    path = os.path.join(lib.SCRATCH, 'b7_heavy_%d.pkl' % os.getpid())
    proc = None
    if workers >= 2:
        import multiprocessing as mp
        _HEAVY.update(D=D, K=K, AH=AH)
        proc = mp.get_context('fork').Process(target=_heavy_entry, args=(path,)); proc.start()
    else: compute_heavy(D, K, AH, SEEDS['B7.4'], SEEDS['B7.6'], path)
    res['B7.1'] = run_b71(D, K, cov, cm_end, SEEDS['B7.1'])
    res['B7.3'] = run_b73(D, K, SEEDS['B7.3'])
    res['B7.5'] = run_b75(D, K, RM, SEEDS['B7.5'])
    res['B7.2'] = run_b72(D, K, SEEDS['B7.2'], cov)
    if proc is not None:
        proc.join()
        if proc.exitcode != 0: raise RuntimeError(f'the B7.4/B7.6 worker failed (exit code {proc.exitcode})')
    with open(path, 'rb') as f: res.update(pickle.load(f))
    os.remove(path)
    return res

RELAUNCH_NOTE = ('rerun after the first launch failed before any result (D-B7-11: the B7.4/B7.6 worker task could not be sent to a process pool, '
                 'a module object cannot be pickled; the launcher now forks a process; no outcome was printed or written)')

def first_launch_keys(REG):
    rows = [r for r in REG.T.rows() if 'batch B7 (volatility, distribution and band forecasts)' in r.get('name', '') and r.get('kind') == 'test' and r.get('status') == 'registered']
    return {r['name'].split(' ')[0]: r['key'] for r in rows}

def main():
    global LOGF
    t0 = time.time(); os.makedirs(OUTD, exist_ok=True); LOGF = os.path.join(OUTD, 'run_log.txt')
    prereg = lib.check_prereg(); lib.check_snapshot()
    mods, snaph = snapshot_bot_modules()
    REG = lib.register(); K0 = first_launch_keys(REG)
    if K0:      # the first launch registered the 39 arms and failed before any result: archive those lines, register the rerun (2.9)
        for arm, k in K0.items(): REG.update(k, 'archived', note=RELAUNCH_NOTE)
        K = register_all(REG, kind='variant', note=RELAUNCH_NOTE)
    else: K = register_all(REG)
    log('registered', len(K), 'trials', '(rerun of a failed launch; first-launch keys archived)' if K0 else '')
    D = build_data(True); cov, cm_end = covariates(D)
    # the reference recomputed here must equal lib.har_benchmark exactly (h = 1, 7; smear and not)
    chk = {}
    for h in (1, 7):
        for sm in (True, False):
            a = ref_har(D, h, sm)[0]; b = lib.har_benchmark(h, 'rv5', sm, key=K['B7.1-b'])
            j = a.index.intersection(b.index); x = a.var_bc.reindex(j).values; y = b.var_bc.reindex(j).values; ok = np.isfinite(x) & np.isfinite(y)
            d = float(np.max(np.abs(x[ok] / y[ok] - 1))); chk[f'h{h}_smear{sm}'] = d
            if d > 1e-10 or ok.sum() < 2000: raise RuntimeError(f'reference differs from lib.har_benchmark: {h} {sm} {d}')
    D.checks['har_vs_lib'] = chk
    res = compute(D, K, mods, cov, cm_end, workers=2)
    REG.vault_open('B7')
    res['family'] = assemble(res, K, cov, SEEDS['B7.1'])
    res['keys'] = K; res['first_launch_keys'] = K0; res['prereg_sha256'] = prereg; res['snapshot_B7'] = snaph; res['checks'] = D.checks; res['cm_end'] = str(cm_end)
    res['code_sha256'] = {os.path.basename(p): lib.sha256_file(p) for p in code_files() if os.path.exists(p)}
    res['elapsed_s'] = time.time() - t0
    res['trial_status'] = update_register(res, REG, K)
    with open(os.path.join(lib.SCRATCH, 'b7_raw.pkl'), 'wb') as f: pickle.dump(res, f, protocol=5)
    write_files(res)
    log('done', round(time.time() - t0), 's')
    return res

def dev(seed=7, quick=False):
    """development run on synthetic minutes with a throw-away register (2.13); prints only synthetic numbers"""
    global LOGF
    LOGF = None
    mods, _ = snapshot_bot_modules()
    with lib.temp_register() as REG:
        K = register_all(REG)
        A = minute_arrays('2014-01-01'); As = synthetic_minutes(A, seed); del A
        D = build_data(False, As); cov, cm_end = covariates(D)
        res = compute(D, K, mods, cov, cm_end, workers=2)
        res['family'] = assemble(res, K, cov, SEEDS['B7.1'])
        with open(os.path.join(lib.SCRATCH, 'b7dev', 'dev_res.pkl'), 'wb') as f: pickle.dump(res, f, protocol=5)
    return res

FIX1_NOTE = ('fix round 1 (D-B7-12): B7.6 rerun after the logistic touch fit diverged at the 1, 2 and 3 day horizons (unsafeguarded Newton on '
             'a nearly collinear design); the fitter is now a safeguarded ML Newton; every B7.6 arm rerun and counted; B7.1-B7.5 carried (code paths unchanged)')

def fix1():
    """fix round 1: rerun B7.6 (both arms, counted variants) after the logistic-fit bug fix; carry B7.1-B7.5; recompute the family tests"""
    global LOGF
    t0 = time.time(); LOGF = os.path.join(OUTD, 'run_log.txt')
    prereg = lib.check_prereg(); lib.check_snapshot()
    raw = os.path.join(lib.SCRATCH, 'b7_raw.pkl'); res = pickle.load(open(raw, 'rb'))
    if res.get('fix_round_1'): raise SystemExit('fix round 1 already ran (b7_raw.pkl has fix_round_1)')
    mods, snaph = snapshot_bot_modules()
    REG = lib.register(); K = dict(res['keys']); K1 = {}
    for arm, entry, hyp, fam in ARMS:
        if entry == 'B7.6':
            K1[arm] = REG.register(fam, f'{arm} {hyp}: batch B7 (volatility, distribution and band forecasts)', dict(arm_config(arm), fix_round=1),
                                   ('2014-01-01', '2026-12-09'), code_files(), kind='variant', note=FIX1_NOTE)
    log('fix round 1: registered', len(K1), 'counted variant trials (B7.6)')
    D = build_data(True); cov, cm_end = covariates(D)
    K.update(K1)
    old76 = res['B7.6']; old_fam = res['family']
    res['B7.6'] = run_b76(D, K, mods['allhz'], SEEDS['B7.6'])
    REG.vault_open('B7 fix round 1')                      # S3 outcomes of B7.6 were read again (2.9)
    res['family'] = assemble(res, K, cov, SEEDS['B7.1'])
    V = res['family']['verdicts']; tr = dict(res['trial_status']); corrected = {}
    for arm in K1:
        v = V[arm]; sr, n = arm_stat(res, arm); sr = sr if (sr is not None and np.isfinite(sr)) else None
        st = v.get('status', 'failed'); note = ('rule met' if v.get('rule_met') else 'rule not met') + ('; family Holm or S3 kill not met' if v.get('rule_met') and st != 'passed' else '')
        REG.update(K1[arm], 'ran', sr=sr, n=n); REG.update(K1[arm], st, sr=sr, n=n, note=note)
        REG.update(res['keys'][arm], 'archived', note='superseded by the counted fix-round-1 rerun (D-B7-12) under key ' + K1[arm][:16])
        tr[arm] = dict(status=st, sr=sr, n=n, note=note + ' (fix round 1 rerun)', key=K1[arm])
    for arm, entry, hyp, fam in ARMS:
        if entry == 'B7.6': continue
        a0, a1 = old_fam['verdicts'][arm].get('status'), V[arm].get('status')
        if a0 != a1:
            st = a1 if a1 in ('passed', 'failed') else 'ran'
            REG.update(res['keys'][arm], st, note=f'corrected after the F-DIST family recompute of fix round 1 (D-B7-12): {a0} -> {a1}')
            corrected[arm] = (a0, a1); tr[arm] = dict(tr[arm], status=st, note=tr[arm]['note'] + f'; fix round 1: {a0} -> {a1}')
    res['trial_status'] = tr
    res['B7.6_first_run'] = strip(old76)
    res['family_first_run'] = dict(verdicts={a: dict(status=v.get('status'), rule_met=v.get('rule_met')) for a, v in old_fam['verdicts'].items()},
                                   fdist_holm=old_fam['fdist_holm'], proposal_holm=old_fam['proposal_holm'], touch_rule=old_fam['touch_rule'])
    res['fix_round_1'] = dict(when=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()), keys=K1, archived=[res['keys'][a] for a in K1], corrected_status=corrected,
                              elapsed_s=time.time() - t0, prereg_sha256=prereg, code_sha256={os.path.basename(p): lib.sha256_file(p) for p in code_files() if os.path.exists(p)})
    res['keys_fix1'] = K1
    with open(raw, 'wb') as f: pickle.dump(res, f, protocol=5)
    write_files(res)
    log('fix round 1 done', round(time.time() - t0), 's; corrected statuses:', corrected)
    return res

# ===================================================================================================================== fix round 2
def b71_j23(res, K, seed):
    """fix round 2 (D-B7-17): j1 and j2 re-evaluated on PREREG 2.3's windows for Binance funding, premium and open interest (S1 2020-09-01..
    2023-06-30, S2 2023-07-01..2025-12-08) from the stored walk-forward forecasts (unchanged), with b71_verdicts' conditions"""
    R = res['B7.1']; key_of = lambda a: K[f'B7.1-{a}']
    out = dict(h={}, windows={w: [str(x.date()) for x in FUND_WIN[w]] for w in ('S1', 'S2')})
    for h in (1, 7):
        Rh = R['h'][h]; f = Rh['_f']; rows = Rh['_rows']; rv = Rh['_rv']; eh = {}
        for w in ('S1', 'S2'):
            win = FUND_WIN[w]
            e = eval_race(f, rv, rows, ['j1', 'j2'], win, h, key_of, seed + 10 + h, mcs_key=K['B7.1-j2'])
            if e.get('n', 0) >= 30:
                m = wmask(rows, win, h) & np.isfinite(rv) & np.isfinite(f['ref']) & np.isfinite(f['j1']) & np.isfinite(f['j2'])
                d = LS.qlike(rv[m], f['j1'][m]) - LS.qlike(rv[m], f['j2'][m]); dm = LS.dm_hln(d, h=h, key=K['B7.1-j2'])
                e['j2_vs_j1'] = dict(d_mean=float(d.mean()), dm_stat=dm['stat'], dm_p=dm['p_one'], gain=float(d.mean() / LS.qlike(rv[m], f['j1'][m]).mean()))
            eh[w] = e
        out['h'][h] = eh
    V = {}
    for a in ('j1', 'j2'):
        c = {}
        for w in ('S1', 'S2'):
            for h in (1, 7):
                e = out['h'][h][w]; x = e.get('arms', {}).get(a, {}); inc = e.get('mcs', {}).get('included', [])
                c[f'{w}_h{h}_mcs_in_ref_out'] = bool(a in inc and 'ref' not in inc)
                c[f'{w}_h{h}_gain_ge_3pct'] = bool(x.get('gain', -9) >= .03)
                if a == 'j2':
                    jj = e.get('j2_vs_j1', {}); c[f'{w}_h{h}_j2_beats_j1'] = bool(jj.get('dm_p', 1) < .05 and jj.get('d_mean', 0) > 0)
        for h in (1, 7): c[f'pbo_h{h}_lt_0.5'] = bool(R['h'][h]['pbo']['pbo'] < .5)
        pw = {w: float(max(out['h'][h][w].get('arms', {}).get(a, {}).get('dm_p', 1.) for h in (1, 7))) for w in ('S1', 'S2')}
        rule = bool(all(c.values()))
        V[a] = dict(conditions=c, rule_met=rule, family_p=pw, bonferroni33={w: min(1., FVOL_PLANNED * pw[w]) for w in pw},
                    status='failed', verdict=('cannot pass (j2 baseline only, PREREG B7.1)' if a == 'j1' else ('rule met; family and S3 not evaluated here' if rule else 'fail')))
    out['verdicts'] = V
    return out

FIX2_ARMS = ('B7.1-j1', 'B7.1-j2', 'B7.5-1h', 'B7.5-4h', 'B7.5-1d', 'B7.6-allhz', 'B7.6-logistic')
FIX2_NOTES = {
    'B7.6': 'fix round 2 (D-B7-13): B7.6 rerun after the sub-day logistic label closure was corrected (a row trains iff origin time + h <= refit time); counted (2.9, 2.14)',
    'B7.5': ('fix round 2 (D-B7-14..16): re-evaluation of the unchanged B7.5 bands: sr recorded, every 4-hour phase and the pooled lag-4 statistic, '
             'each band on its own origins, feedback-delay and no-scorecaster diagnostics; verdict basis unchanged; counted'),
    'B7.1': 'fix round 2 (D-B7-17): j1 / j2 re-evaluated on the PREREG 2.3 funding/premium/OI windows (S1 2020-09-01..2023-06-30, S2 2023-07-01..2025-12-08); counted'}
PHASE_HOURS = {0: '00, 04, ..., 20', 1: '01, 05, ..., 21', 2: '02, 06, ..., 22', 3: '03, 07, ..., 23'}

def b75_4h_robustness(R75d, status):
    """the B7.5-4h label after fix round 2 (D-B7-14): the verdict basis stays the pre-set 00 UTC phase (nothing is re-chosen); the label
    says at which phases and whether pooled the same rule is met"""
    r4 = R75d['4h']
    met = {k: all(r4['phases'][w][k]['pid']['rule_met'] for w in ('S1', 'S2')) for k in range(4)}
    pooled = all(r4['pooled'][w]['pid']['rule_met'] for w in ('S1', 'S2'))
    ok_ph = [k for k in range(4) if met[k]]; bad = [k for k in range(4) if not met[k]]
    robust = (not bad) and pooled
    if status == 'passed' and not robust:
        nm = lambda ks: ', '.join('%02d' % k for k in ks) + (' UTC phase' if len(ks) == 1 else ' UTC phases')
        lab = ("rule met only at the pre-set 00 UTC phase" if ok_ph == [0] else f"rule met at the pre-set 00 UTC phase and at the {nm([k for k in ok_ph if k])}") \
              + (f"; fails at the {nm(bad)}" if bad else '') + ('' if pooled else (' and pooled over the four phases' if bad else '; fails pooled over the four phases')) + ' (not robust)'
    elif status == 'passed': lab = 'rule met at every phase and pooled'
    else: lab = 'rule not met at the pre-set phase'
    return dict(phase_rule_met=met, phases_passing=ok_ph, pooled_rule_met=pooled, robust=robust, label=lab)

def fix2(raw=None, D=None):
    """fix round 2 (adversarial verification): B7.6 rerun with the corrected sub-day label closure (counted); B7.5 re-evaluated (sr, phases,
    pooled, own origins, diagnostics; counted, verdict basis unchanged); B7.1 j1/j2 re-evaluated on the 2.3 windows (counted); family
    tests recomputed; one vault_open (S3 read again). raw / D are given only by the synthetic development harness (temp register)."""
    global LOGF
    t0 = time.time(); LOGF = os.path.join(OUTD, 'run_log.txt')
    prereg = lib.check_prereg(); lib.check_snapshot()
    raw = raw or os.path.join(lib.SCRATCH, 'b7_raw.pkl'); res = pickle.load(open(raw, 'rb'))
    if res.get('fix_round_2'): raise SystemExit('fix round 2 already ran (b7_raw.pkl has fix_round_2)')
    if not res.get('fix_round_1'): raise SystemExit('fix round 1 is missing from b7_raw.pkl')
    mods, snaph = snapshot_bot_modules()
    REG = lib.register(); K = dict(res['keys']); K.update(res['keys_fix1']); K2 = {}
    for arm, entry, hyp, fam in ARMS:
        if arm in FIX2_ARMS:
            K2[arm] = REG.register(fam, f'{arm} {hyp}: batch B7 (volatility, distribution and band forecasts)', dict(arm_config(arm), fix_round=2),
                                   ('2014-01-01', '2026-12-09'), code_files(), kind='variant', note=FIX2_NOTES[entry])
    log('fix round 2: registered', len(K2), 'counted variant trials (B7.1 j1/j2 on the 2.3 windows, B7.5 1h/4h/1d re-evaluation, B7.6 rerun)')
    if D is None: D = build_data(True)
    cov, cm_end = covariates(D)
    Kx = dict(K); Kx.update(K2)
    log('B7.1 fix round 2: j1/j2 on the 2.3 windows')
    J23 = b71_j23(res, Kx, SEEDS['B7.1'])
    R75d = b75_diag(D, Kx, mods['rangemodel'], res['B7.5'])
    old76 = res['B7.6']; old_fam = res['family']
    res['B7.6'] = run_b76(D, Kx, mods['allhz'], SEEDS['B7.6'], subday_closure='time')
    REG.vault_open('B7 fix round 2')                      # S3 outcomes of B7.5 (phases) and B7.6 were read again (2.9)
    res['B7.1_j23'] = J23; res['B7.5_fix2'] = R75d
    res['family'] = assemble(res, Kx, cov, SEEDS['B7.1'])
    V = res['family']['verdicts']
    V['B7.5-4h']['robustness'] = b75_4h_robustness(R75d, V['B7.5-4h'].get('status'))
    res['family']['j23_verdicts'] = J23['verdicts']
    tr = dict(res['trial_status']); corrected = {}; archived = []
    for arm in K2:
        e = arm.split('-')[0]
        if e == 'B7.1':
            a = arm.split('-', 1)[1]; x = J23['h'][1]['S2'].get('arms', {}).get(a, {}); sr = x.get('dm_stat'); n = J23['h'][1]['S2'].get('n')
            sr = sr if (sr is not None and np.isfinite(sr)) else None; v = J23['verdicts'][a]
            note = (v['verdict'] + ' on the 2.3 windows; ' + ('rule met' if v['rule_met'] else 'rule not met'))
            REG.update(K2[arm], 'ran', sr=sr, n=n); REG.update(K2[arm], 'failed', sr=sr, n=n, note=note)
            tr[arm + ' (2.3 windows)'] = dict(status='failed', sr=sr, n=n, note=note + ' (fix round 2 re-evaluation; the registered-window record stays)', key=K2[arm])
            continue
        v = V[arm]; sr, n = arm_stat(res, arm); sr = sr if (sr is not None and np.isfinite(sr)) else None; st = v.get('status', 'failed')
        if e == 'B7.5':
            note = ('rule met' if v.get('rule_met') else 'rule not met') + ('; ' + v['robustness']['label'] if arm == 'B7.5-4h' else '')
            old_key = res['keys'][arm]; why = 'superseded by the counted fix-round-2 record (same forecasts and verdict basis; sr recorded) under key '
        else:
            note = ('rule met' if v.get('rule_met') else 'rule not met') + ('; family Holm or S3 kill not met' if v.get('rule_met') and st != 'passed' else '')
            old_key = res['keys_fix1'][arm]; why = 'superseded by the counted fix-round-2 rerun (D-B7-13) under key '
        REG.update(K2[arm], 'ran', sr=sr, n=n); REG.update(K2[arm], st, sr=sr, n=n, note=note[:300])
        REG.update(old_key, 'archived', note=why + K2[arm][:16]); archived.append(old_key)
        tr[arm] = dict(status=st, sr=sr, n=n, note=note + ' (fix round 2 ' + ('re-evaluation' if e == 'B7.5' else 'rerun') + ')', key=K2[arm])
    for arm, entry, hyp, fam in ARMS:
        if arm in K2: continue
        a0, a1 = old_fam['verdicts'][arm].get('status'), V[arm].get('status')
        if a0 != a1:
            st = a1 if a1 in ('passed', 'failed') else 'ran'
            kk = res['keys_fix1'].get(arm, res['keys'][arm])
            REG.update(kk, st, note=f'corrected after the F-DIST family recompute of fix round 2: {a0} -> {a1}')
            corrected[arm] = (a0, a1); tr[arm] = dict(tr[arm], status=st, note=tr[arm]['note'] + f'; fix round 2: {a0} -> {a1}')
    res['trial_status'] = tr
    res['B7.6_fix1'] = strip(old76)
    res['family_fix1'] = dict(verdicts={a: dict(status=v.get('status'), rule_met=v.get('rule_met')) for a, v in old_fam['verdicts'].items()},
                              fdist_holm=old_fam['fdist_holm'], proposal_holm=old_fam['proposal_holm'], touch_rule=old_fam['touch_rule'])
    res['fix_round_2'] = dict(when=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()), keys=K2, archived=archived, corrected_status=corrected,
                              elapsed_s=time.time() - t0, prereg_sha256=prereg, code_sha256={os.path.basename(p): lib.sha256_file(p) for p in code_files() if os.path.exists(p)})
    res['keys_fix2'] = K2
    with open(raw, 'wb') as f: pickle.dump(res, f, protocol=5)
    write_files(res)
    log('fix round 2 done', round(time.time() - t0), 's; corrected statuses:', corrected)
    return res

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'fix2':
        res = fix2(); import b7_report; b7_report.report(res); raise SystemExit(0)
    if len(sys.argv) > 1 and sys.argv[1] == 'fix1':
        res = fix1(); import b7_report; b7_report.report(res); raise SystemExit(0)
    if len(sys.argv) > 1 and sys.argv[1] == 'dev':
        raise SystemExit('development runs use scratch/b7dev/dev_b7.py (temp register, synthetic minutes only)')
    if len(sys.argv) > 1 and sys.argv[1] == 'report':
        lib.check_prereg(); lib.check_snapshot()
        import b7_report
        res = pickle.load(open(os.path.join(lib.SCRATCH, 'b7_raw.pkl'), 'rb')); b7_report.report(res); raise SystemExit(0)
    res = main()
    import b7_report
    b7_report.report(res)
