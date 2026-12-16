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
"""
import os, sys, json, time, math, pickle, shutil, hashlib, importlib, importlib.util, warnings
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
