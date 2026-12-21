"""research_V0.11 batch D7 (PREREG.md section 21): monitors and simulator calibration. Deterministic entries (family 'deterministic',
2.9; section 14):
  D7.1 continuous_learning-H12V: multi-stream alarm control (per-stream CUSUMs vs e-detectors with e-BH)
  D7.2 goal_feasibility-H3: walk-forward calibration of the simulator
  D7.3 sizing_risk_drawdown-H8V: drawdown-expectation card (output only, one counted run)
  D7.4 gap_verify_added_direction_notes-H2: small-account friction (output only)
Seeds 20261216 + 701..704 (lib.seed_of(700 + i) for D7.i, the convention of D1, D3 and D13). One process (numba kernels; the engine runs
of D7.4 run one after another), so at most one worker.

Everything below was fixed before the registered run (2.13). Development used synthetic data only: synthetic minute prices (a random walk
with a slow volatility process and an intraday pattern), synthetic Binance and CEX.IO quotes laid over them and a synthetic Student-t
tracking series for D7.1; lib.synthetic() series (stationary bootstrap of demeaned returns) for D7.2 and D7.3; D7.4's engine loop was
checked for structure only (asserts, nothing printed). No alarm count, delay, PIT rank, drawdown probability or TWR gap on real data was
computed or printed before the registered run. Choices PREREG leaves open (D-D7-*; RESULTS_D7.md lists them):

D7.1 (D-D7-1) STREAMS. Hourly UTC grid from 2024-09-30 00:00 to the last CEX.IO quote minute (lib.cex_quotes, Bitstamp minutes
  lib.minutes, Binance BTCUSDT minutes lib.binance_minutes, which end 2026-11-30). Five streams, each value summarising the minutes of
  its hour (known at the hour's end):
    vol      x = 0.5 log(sum of squared 1-minute log returns of the Bitstamp closes in the hour), at least 30 finite returns; one-sided
             upward; planted change: volatility doubling (x + log 2).
    spread   x = mean over the hour of log(max(CEX.IO half-spread, 1e-7)) (crossed minutes dropped, at least 30); one-sided upward;
             planted change: 2x spread (x + log 2). (As D3.4.)
    basis    y = hourly median (at least 30 minutes) of g_bs = (CEX.IO mid / Bitstamp close - 1) x 1e4 bp; two-sided; planted change:
             a 20 bp basis jump (y +- 20 bp, sign alternating over the plants). (As D3.4.)
    feed     y = hourly median (at least 30) of (Bitstamp close / adjusted Binance close - 1) x 1e4 bp, Binance adjusted by the trailing
             24-hour median (hours i-24..i-1, at least 6) of the hourly median ratio Bitstamp/Binance (D3's adjustment): the decision
             feed against an independent venue; two-sided; no planted change (false alarms only).
    tracking the daily return difference d_t = r(v7z) - r(V7ns) of batch L's benchmark days (85 USD, cex0; hashes checked against
             out/bench.sha256): the shadow family v7z against its V7ns twin ("family equity"); z_t = d_t / sigma_{t-1}, sigma the
             EWMA (lambda 0.94) tracking-error SD from 2014; placed on the hour that starts at D+1 00:00 (the engine close of day D is
             known then), NaN on the other hours; two-sided; no planted change.
  Hourly streams (vol, spread, basis, feed): e = x - (trailing median of the previous 168 hourly values, at least 84) (D3.4's baseline).
  Tracking: e = z (no baseline; the standardized difference has a null mean near 0). Scale s_k = SD of e_k over the calm hours (days for
  tracking) of the CEX.IO fit window 2024-09-30..2025-06-30 (2.3); z_k = e_k / s_k. Calm hour: the four hourly e defined and no L1
  condition of venue_counterparty_risk Q5 within 24 h before or after (D3.4's definition: L1a a minute with staleness >= 15 min and
  |g_bs| >= 40 bp; L1b hourly median gap beyond 50 bp against Bitstamp and adjusted Binance with the same sign; L1c hourly median spread
  > 25 bp in each of >= 3 consecutive hours). Windows (section 14): every number a decision reads comes from pre-S3 calm hours
  (2024-09-30..2025-12-08); S3 calm hours (2025-12-09..2026-12-09) are reported beside, descriptive and kill-only.
D7.1 (D-D7-2) DETECTORS. Design ARL0 = 1 year per stream: 8,766 observations for the hourly streams, 365.25 for the daily tracking
  stream. Design shift delta_k in SD units: log 2 / s_k (vol, spread), 20 / s_basis (basis), 1 (feed, tracking: no planted change, a
  generic 1-SD design). Benchmark (PREREG's "per-stream CUSUMs, ARL0 = 1 year, at most 6 pages a year"): per stream a Gaussian CUSUM
  C = max(0, C + z - k) with k = delta/2 (capped as in D3.4 when delta/2 admits no 1-year design: k <= isf(2/ARL) one-sided, isf(2/(2 ARL))
  per side), threshold h from the Brook-Evans Markov chain so that the iid N(0, 1) ARL0 is the design (two-sided streams: each side at
  2 x the design, the union about 1 year); 5 streams x 1 a year = 5 design pages a year (<= the 6-page cap). e-detectors
  (Shin-Ramdas-Rinaldo): per stream the mixture e-CUSUM over the design shifts {D/2, D, 2D} (D = 2k, weights 1/3; the recursion
  L <- max(L, 0) + d z - d^2/2 per shift), M = mean of exp(L) over the shifts; two-sided streams M = (M_up + M_down)/2. The tracking
  stream's M is multiplied by 24 (it updates once in 24 hours, so 24 M is an e-detector in hourly time). e-BH (Wang-Ramdas) at every
  hour over the K = 5 current M values at the error-over-patience level alpha = A / 8,766 per hour: the r* streams with the largest M
  alarm, r* = the largest r with M_(r) >= K / (alpha r). PRIMARY A = 5 a year, the benchmark's own design total (sum of 1/ARL0 over the
  streams), so both arms promise the same budget. Every alarm restarts that stream's detector (both arms); a missing value holds the
  state. The algorithm of Dandapanthula-Ramdas (arXiv 2501.04130) could not be read from this machine; this is the reading of "e-detectors
  with e-BH" implemented here. Reported beside (no decision; one counted reference trial, D7.1-ref): e-BH at A = 1 and 6 a year;
  e-Bonferroni (a stream alarms iff its M >= K / alpha) at A = 1, 5, 6; and the benchmark with bootstrap-calibrated thresholds
  (continuous_learning-R6: h per stream set by bisection so that a 1,000-year stationary-bootstrap path of the fit-window calm hours has
  1 alarm a year). An outcome-free check runs every arm on iid N(0, 1) streams (reported).
D7.1 (D-D7-3) EVALUATION. False alarms: 5,000 stationary-bootstrap paths of 8,766 hours (1 year) drawn jointly (one index per hour
  carries all five streams) from the pre-S3 calm hours; mean block = max(Politis-White of each hourly z over the calm hours, 240 h =
  2.8's 10-day floor); seed 20261917. False alarms a year across streams = all stream alarms / 5,000 (alarm events, hours with >= 1
  alarm, reported beside). Delays: 5,000 plants per planted change, each on its own stationary-bootstrap path of 504 calm hours (same
  block; one generator seeded 20261917 + 10 for the three changes in turn, + 20 for S3; the calibration path + 3, the iid check + 4 and
  + 5, the S3 false alarms + 1); the change starts at hour 168 on its stream: z' = z + delta from hour 168 on, minus the drift of
  the trailing-168-hour median that the shift causes (the median of the shifted window minus that of the unshifted one, computed on the
  path), so the baseline absorbs a lasting change as it does on the real series; every detector of both arms starts from zero at hour
  168 on all five streams; delay = the end of the first hour in which the planted stream alarms - the change start, within 336 hours
  (none = not detected, infinite). A plant whose unplanted path (same zero start) alarms on that stream at or before the planted alarm is
  confounded and left out (count reported). Median delay per planted change over the plants (infinite counts). Decision (as written):
  adopt e-BH iff its false alarms a year <= the benchmark's AND, for each of the 3 planted changes, its median delay <= 1.2 x the
  benchmark's. S3 kill-only: the same false alarms and delays on S3 calm hours; a pass that fails there is reported and blocks the
  proposal until reviewed. Also reported: per-stream realized ARL0, the benchmark's realized total against the 6-page cap, both arms'
  alarm counts on the real hourly series (pre-S3 and S3). Consequence of a pass: the e-BH layer as a shadow default and an owner
  proposal (2.12).
D7.2 (D-D7-4). Series: V7ns daily returns from batch L's benchmark days (85 USD, cex0, hash checked), first return 2014-01-02. For
  Y = 2017..2024: a stationary bootstrap (2.8: mean block = Politis-White of the training returns, floor 10 days; 5,000 paths; seed
  20261918 + Y) of the returns 2014-01-02..Y-12-31 only, path length = the number of return days of year Y+1; simulated TWR = prod(1 + r)
  - 1, MaxDD = the deepest drawdown of the path from a start value of 1. Realized: V7ns in year Y+1. PIT = (#sim < real + 0.5 #sim =
  real) / 5,000, for TWR and for MaxDD. 2025 (S3 overlap): its year is cut at 2025-12-08, the end of S2, with a 342-day simulated
  horizon, so no S3 day enters the decision; the full calendar 2025 (to 2025-12-31, 23 S3 days) is reported beside, kill-only.
  Decision (as written, the stricter reading): KS p > 0.10 (exact two-sided KS of the 8 PITs against U(0, 1)) for TWR and for MaxDD,
  AND at most 2 ranks outside [0.025, 0.975] counted over both metrics together (16 ranks) -> "calibrated for goal cards"; the
  per-metric reading (<= 2 of 8 per metric) is reported beside. Otherwise the card's bands are widened by the observed misses: per metric
  the factor by which the simulated 2.5-97.5% band's half-width around the median must grow to cover each miss; the largest is the
  widening. Reported beside (no decision; one counted reference trial, D7.2-ref): the goal_feasibility simulator's own setting (fixed
  mean block 60 days, 10,000 paths, goal_feasibility.md), the 7 ranks 2018-2024 and the 8 ranks with the full calendar 2025.
D7.3 (D-D7-5). V7ns daily returns 2014-01-02..2025-12-08 (85 USD, cex0). Exposure cap c of V7ns (c in 1.0, 0.75, 0.5) = c x V7ns's
  exposure with the rest in cash at 0% (no_rf), daily rebalanced: r_c = c r (Derivation 3's fraction c; B4.1's "fixed 0.75 x V7ns").
  Stationary bootstrap (Politis-White block of r, floor 10; 5,000 paths of 2,192 days = 6 years; seed 20261919; the same paths for
  every cap). Per path: NAV from 1; P(peak-to-trough drawdown >= 30, 50, 65% within 1, 3, 6 years = 365, 1,096, 2,192 days, the start
  value counting as a peak) and P(NAV ever below x of today's value within 1, 3, 6 years), x in 0.70, 0.50, 0.35 (Derivation 3's
  depths). GBM at the stream's measured daily mean and SD (log returns N(mu - s^2/2, s^2), 5,000 paths, seed 20261920) beside, with the
  closed-form first-passage probability (within T and ever). MC 95% Wilson intervals; the same probabilities from S1-only and S2-only
  bootstraps as a history-stability check. Output only; the note's rule (bootstrap P(>= 50% drawdown within 3 years) at cap 1.0 more
  than 10 points from GBM -> the card uses the bootstrap numbers) is reported.
D7.4 (D-D7-6). lib_engine.run (V7ns: short 0, no interest, range bid on, cex0) from each of 32 quarterly starts 2018-01-01..2025-10-01,
  at 85 and at 10,000 USD, both with the price-dependent minimum max(10 USD, 0.00026 BTC x price) (min_rule 'price'); TWR of the 1-year
  window [start, start + 1 year - 1 day] = value at its last day / starting capital - 1; gap = TWR(85) - TWR(10,000) in points. Output:
  mean and 10th percentile (numpy linear) of the gap, with median, p90 and share negative. The windows of the 4 starts in 2025 reach
  S3 (section 14: S3 results are reported as kill-only): the output is given for all 32 starts as stated and for the 28 windows that end
  before S3 (starts 2018-01-01..2024-10-01). Reference (no decision; one counted reference trial, D7.4-ref): the same with the fixed
  10 USD minimum at both sizes (min_rule 'fixed', the source note's Q1 setting: mean -0.55 points over 32 starts).
COMMON (D-D7-7). D7.1, D7.2 (full-2025 rank) and D7.4 (2025 windows) read S3, so one vault_open trial is counted for the batch (2.9).
REGISTER STATUS (D-D7-8). D7.1 passed iff its decision holds; D7.2 passed iff "calibrated"; D7.3 and D7.4 'ran' with note "output only";
  the reference trials 'ran'. Every consequence is a shadow default or an owner proposal (2.12, section 14).
"""
import os, sys, json, time, math, pickle
sys.dont_write_bytecode = True
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ.setdefault(_v, '1')
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import warnings
import numpy as np, pandas as pd
from numba import njit
import lib
import lib_stats as LS

BATCH = 'D7'
OUTD = os.path.join(lib.OUT, 'D7')
SEEDS = {f'D7.{i}': lib.seed_of(700 + i) for i in range(1, 5)}
DAY = pd.Timedelta(days=1)
HOUR = pd.Timedelta(hours=1)
GRID0 = lib.T('2024-09-30')
FIT_END_X = lib.T('2025-07-01')                 # exclusive end of the CEX.IO fit window (2.3)
PRE_END_X = lib.T('2025-12-09')                 # exclusive end of pre-S3 (2.3)
S2_END = lib.T('2025-12-08')
HOURS_YEAR = 8766.
DAYS_YEAR = 365.25

def code_files():
    return [os.path.join(HERE, f) for f in ('b_D7.py', 'lib.py', 'lib_engine.py', 'lib_stats.py')]

def jsonable(x):
    if isinstance(x, dict): return {str(k): jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [jsonable(v) for v in x]
    if isinstance(x, (np.integer,)): return int(x)
    if isinstance(x, (np.floating, float)):
        x = float(x)
        if np.isnan(x): return None
        return x if np.isfinite(x) else ('inf' if x > 0 else '-inf')
    if isinstance(x, (np.bool_,)): return bool(x)
    if isinstance(x, (pd.Timestamp,)): return str(x)
    if isinstance(x, np.ndarray): return jsonable(x.tolist())
    return x

_LOG = [None]
def log(*a):
    msg = time.strftime('%H:%M:%S ') + ' '.join(str(x) for x in a); print(msg, flush=True)
    if _LOG[0]:
        with open(_LOG[0], 'a') as f: f.write(msg + '\n')

def nanmed(a, axis, need):
    """median along axis where at least `need` values are finite, else NaN"""
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        m = np.nanmedian(a, axis=axis)
    m[np.isfinite(a).sum(axis=axis) < need] = np.nan
    return m

def nanmean(a, axis, need):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        m = np.nanmean(a, axis=axis)
    m[np.isfinite(a).sum(axis=axis) < need] = np.nan
    return m

def trailing_median(x, w=168, need=84):
    return pd.Series(x).shift(1).rolling(w, min_periods=need).median().values

def sb_paths(n_src, B, L, mean_block, rng):
    """stationary bootstrap (Politis-Romano) index matrix (B, L) into a source of length n_src: geometric blocks with mean
    `mean_block`, circular wrap"""
    p = 1. / max(float(mean_block), 1.)
    idx = np.empty((B, L), np.int64); idx[:, 0] = rng.integers(0, n_src, size=B)
    new = rng.random((B, L)) < p; jump = rng.integers(0, n_src, size=(B, L))
    for t in range(1, L):
        idx[:, t] = np.where(new[:, t], jump[:, t], (idx[:, t - 1] + 1) % n_src)
    return idx

def bench_days(name, cap=85., ex='cex0'):
    """batch L's benchmark days frame, hash-checked against out/bench.sha256, cut at LAST_FULL (2026-12-08)"""
    import lib_engine as LE
    p = LE.bench_path(name, cap, ex)
    want = None
    for ln in open(os.path.join(lib.OUT, 'bench.sha256')):
        h, q = ln.split(None, 1)
        if q.strip().endswith(os.path.basename(p)): want = h
    if want is None or lib.sha256_file(p) != want: raise RuntimeError(f'benchmark pickle hash differs from out/bench.sha256: {p}')
    d = pickle.load(open(p, 'rb'))
    return LE.daily_value(d)

def wilson(k, n, z=1.959964):
    if n == 0: return (np.nan, np.nan)
    ph = k / n; den = 1 + z * z / n; c = (ph + z * z / (2 * n)) / den; w = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / den
    return (c - w, c + w)

# ====================================================================== D7.1 multi-stream alarm control
STREAMS = ('vol', 'spread', 'basis', 'tracking', 'feed')
K_STREAMS = 5
TWO = np.array([0, 0, 1, 1, 1], np.int64)            # one-sided upward: vol, spread; two-sided: basis, tracking, feed
OBS_PER_HOUR = np.array([1., 1., 1., 1. / 24., 1.])  # tracking updates once a day
A_LIST = (5., 1., 6.)                                # e-BH / e-Bonferroni design false alarms a year; the first is the primary
PLANTS = (('vol_x2', 0), ('spread_x2', 1), ('basis_20bp', 2))
N_FA = 5000; N_PLANT = 5000; W_BASE = 168; H_DELAY = 336; N_CAL_YEARS = 1000

def _synthetic_minutes(grid, seed):
    """development data only: a random-walk minute price with a slow volatility process and an intraday pattern (Bitstamp), a Binance
    series with its own noise and a slowly drifting ratio, and CEX.IO quotes (AR(1) basis, spread regimes with rare blow-outs)"""
    rng = np.random.default_rng(seed); n = len(grid)
    lv = np.zeros(n); e = rng.standard_normal(n) * .002
    for i in range(1, n): lv[i] = .9995 * lv[i - 1] + e[i]
    hod = (np.arange(n) // 60) % 24; season = .25 * np.sin(2 * np.pi * (hod - 15) / 24)
    sig = 6e-4 * np.exp(lv * 10 + season)
    r = rng.standard_t(4, n) / math.sqrt(2.) * sig
    bs = 60000. * np.exp(np.cumsum(r))
    bs[rng.random(n) < .002] = np.nan
    drift = 1.0005 + .0003 * np.sin(np.arange(n) / (1440 * 40.))
    bn = bs / drift * (1 + rng.standard_normal(n) * 1.5e-4)
    ar = np.zeros(n); ee = rng.standard_normal(n) * 1.5
    for i in range(1, n): ar[i] = .97 * ar[i - 1] + ee[i]
    mid = pd.Series(bs).ffill().bfill().values * (1 + ar * 1e-4)
    reg = (np.arange(n) // (1440 * 60)) % 3
    sp = np.where(reg == 0, 0.1 / mid, np.where(reg == 1, 3e-4, 7e-4) * np.exp(rng.standard_normal(n) * .3))
    ev = rng.random(n) < 2e-5; sp = np.where(ev, sp * 8, sp)
    bid = mid * (1 - sp / 2); ask = mid * (1 + sp / 2)
    ch = np.r_[True, (np.diff(bid) != 0) | (np.diff(ask) != 0)]
    em = np.arange(n, dtype=float); last = pd.Series(np.where(ch, em, np.nan)).ffill().values; stale = em - last
    return bs, bn, bid, ask, stale

class Streams:
    """the five hourly streams of D-D7-1 on the UTC hour grid from 2024-09-30 (synthetic=True: development data only)"""
    def __init__(self, synthetic=False, seed=0):
        q = lib.cex_quotes()
        t0 = GRID0; tl = q.index[-1]
        nday = int((tl.normalize() - t0) / DAY) + 1
        grid = pd.date_range(t0, periods=nday * 1440, freq='min', tz='UTC')
        self.t0 = t0; self.nday = nday; self.nh = nh = nday * 24; self.last_quote = tl; self.synthetic = synthetic
        if not synthetic:
            q = q.reindex(grid)
            bs = lib.minutes(t0, tl.normalize() + DAY).close.reindex(grid).values.astype(float)
            bn = lib.binance_minutes(t0, tl.normalize() + DAY).close.reindex(grid).values.astype(float)
            bid = q.bid.values.astype(float); ask = q.ask.values.astype(float); stale = q.stale_min.values.astype(float)
        else:
            bs, bn, bid, ask, stale = _synthetic_minutes(grid, seed)
            ok = grid <= tl; bid[~ok] = np.nan; ask[~ok] = np.nan
        mid = (bid + ask) / 2
        with np.errstate(invalid='ignore', divide='ignore'):
            hs = (ask - bid) / 2 / mid
            hs[ask < bid] = np.nan
            lbs = np.log(bs)
        # vol
        r = np.r_[np.nan, np.diff(lbs)]; R2 = (r ** 2).reshape(nh, 60)
        cnt = np.isfinite(R2).sum(1); rv = np.nansum(R2, 1); rv[(cnt < 30) | ~(rv > 0)] = np.nan
        x_vol = .5 * np.log(rv)
        # spread
        with np.errstate(invalid='ignore', divide='ignore'):
            lhs = np.log(np.maximum(hs, 1e-7))
        lhs[~np.isfinite(hs)] = np.nan
        x_spread = nanmean(lhs.reshape(nh, 60), 1, 30)
        # basis and the Binance adjustment (D3)
        with np.errstate(invalid='ignore', divide='ignore'):
            g_bs = (mid / bs - 1) * 1e4
            ratio = bs / bn
        rh = nanmed(ratio.reshape(nh, 60), 1, 1)
        rr = np.full(nh, np.nan)
        for i in range(nh):
            w = rh[max(0, i - 24):i]; w = w[np.isfinite(w)]
            if len(w) >= 6: rr[i] = np.median(w)
        bn_adj = bn * np.repeat(rr, 60)
        with np.errstate(invalid='ignore', divide='ignore'):
            g_bn = (mid / bn_adj - 1) * 1e4
            g_feed = (bs / bn_adj - 1) * 1e4
            spread_bp = (ask - bid) / mid * 1e4
        y_basis = nanmed(g_bs.reshape(nh, 60), 1, 30)
        y_feed = nanmed(g_feed.reshape(nh, 60), 1, 30)
        hbn = nanmed(g_bn.reshape(nh, 60), 1, 30)
        sp_h = nanmed(spread_bp.reshape(nh, 60), 1, 30)
        # baselines (hourly streams)
        X = dict(vol=x_vol, spread=x_spread, basis=y_basis, feed=y_feed)
        self.level = X
        self.e = {k: v - trailing_median(v) for k, v in X.items()}
        # L1 conditions and calm hours (D3.4's definition)
        stale_h = stale.reshape(nh, 60); gb = g_bs.reshape(nh, 60)
        with np.errstate(invalid='ignore'):
            l1a = ((stale_h >= 15) & (np.abs(gb) >= 40)).any(1)
            up = (y_basis > 50) & ((hbn > 50) | np.isnan(hbn)); dn = (y_basis < -50) & ((hbn < -50) | np.isnan(hbn))
        l1b = up | dn
        hot = np.nan_to_num(sp_h, nan=0.) > 25
        c3 = np.convolve(hot.astype(np.int64), np.ones(3, np.int64), 'full')[:nh] >= 3
        l1c = np.zeros(nh, bool)
        for h in np.flatnonzero(c3): l1c[max(0, h - 2):h + 1] = True
        l1 = l1a | l1b | l1c
        near = np.convolve(l1.astype(np.int64), np.ones(49, np.int64), 'same') > 0
        self.l1 = dict(l1a=int(l1a.sum()), l1b=int(l1b.sum()), l1c=int(l1c.sum()), hours_near_l1=int(near.sum()))
        hourly_ok = np.all([np.isfinite(self.e[k]) for k in ('vol', 'spread', 'basis', 'feed')], axis=0)
        self.calm = hourly_ok & ~near
        ht = pd.date_range(t0, periods=nh, freq='h', tz='UTC'); self.hour_t = ht
        self.fit = np.asarray(ht < FIT_END_X); self.pre = np.asarray(ht < PRE_END_X); self.s3 = ~self.pre
        # tracking (family equity): v7z - V7ns daily returns, EWMA tracking-error standardized, on the hour that starts at D+1 00:00
        if not synthetic:
            vz = bench_days('v7z'); vn = bench_days('V7ns')
            d = (vz.pct_change() - vn.pct_change()).dropna()
        else:
            idx = pd.date_range(lib.T('2014-01-02'), lib.LAST_FULL, freq='D'); rng = np.random.default_rng(seed + 1)
            d = pd.Series(rng.standard_t(3, len(idx)) * 1e-3 * (rng.random(len(idx)) < .6), index=idx)
        lam = .94; s2 = np.full(len(d), np.nan); v = 0.; started = False; dv = d.values
        for i in range(len(dv)):
            if not started:
                if dv[i] != 0: v = dv[i] ** 2; started = True
            else: v = lam * v + (1 - lam) * dv[i] ** 2
            s2[i] = v if started else np.nan
        sig_prev = np.r_[np.nan, np.sqrt(s2[:-1])]
        with np.errstate(invalid='ignore', divide='ignore'):
            ztr = np.where(sig_prev > 0, dv / sig_prev, np.nan)
        hz = ((d.index + DAY - t0) / HOUR).values.astype(np.int64)
        keep = (hz >= 0) & (hz < nh) & np.isfinite(ztr)
        e_tr = np.full(nh, np.nan); e_tr[hz[keep]] = ztr[keep]
        self.e['tracking'] = e_tr
        self.tracking_days = dict(first=str(d.index[0].date()), last=str(d.index[-1].date()), share_zero=float((dv == 0).mean()))
        # scales and z
        self.scale = {}
        for k in STREAMS:
            m = self.calm & self.fit & np.isfinite(self.e[k])
            self.scale[k] = float(np.std(self.e[k][m], ddof=1))
        self.Z = np.column_stack([self.e[k] / self.scale[k] for k in STREAMS])
        self.n_calm = dict(pre=int((self.calm & self.pre).sum()), fit=int((self.calm & self.fit).sum()), S3=int((self.calm & self.s3).sum()))

# ---------------------------------------------------------------------- designs
def brook_evans_arl(k, h, m=600):
    """ARL of the one-sided CUSUM C = max(0, C + Z - k), alarm at C >= h, Z ~ N(0, 1) iid, from C = 0 (Brook-Evans 1972 Markov chain,
    as in b_D3.py)"""
    from scipy.stats import norm
    w = 2 * h / (2 * m - 1); x = np.arange(m) * w
    up = (np.arange(m) + .5) * w; lo = (np.arange(m) - .5) * w
    A = norm.cdf(up[None, :] - x[:, None] + k); Bm = norm.cdf(lo[None, :] - x[:, None] + k); R = A - Bm
    R[:, 0] = norm.cdf(.5 * w - x + k)
    return float(np.linalg.solve(np.eye(m) - R, np.ones(m))[0])

def cusum_h(k, arl0):
    lo, hi = 0., 1.
    while brook_evans_arl(k, hi) < arl0: hi *= 2
    for _ in range(60):
        mid = (lo + hi) / 2
        if brook_evans_arl(k, mid) < arl0: lo = mid
        else: hi = mid
    return (lo + hi) / 2

def d71_design(S):
    from scipy.stats import norm
    delta = np.array([math.log(2.) / S.scale['vol'], math.log(2.) / S.scale['spread'], 20. / S.scale['basis'], 1., 1.])
    arl_obs = np.array([HOURS_YEAR, HOURS_YEAR, HOURS_YEAR, DAYS_YEAR, HOURS_YEAR])
    kk = np.zeros(5); hh = np.zeros(5); cap = np.zeros(5); DD = np.zeros((5, 3))
    for s in range(5):
        side_arl = arl_obs[s] * (2. if TWO[s] else 1.)
        cap[s] = float(norm.isf(2. / side_arl))
        kk[s] = min(delta[s] / 2., cap[s])
        hh[s] = cusum_h(kk[s], side_arl)
        D = 2 * kk[s]; DD[s] = (D / 2., D, 2 * D)
    logw = np.log(np.where(OBS_PER_HOUR < 1, 1. / OBS_PER_HOUR, 1.))
    logthr = np.array([math.log(K_STREAMS / (A / HOURS_YEAR)) for A in A_LIST])
    return dict(delta=delta, arl_obs=arl_obs, k=kk, h=hh, k_cap=cap, capped=delta / 2. > cap, DD=DD, logw=logw, logthr=logthr,
                A_list=np.array(A_LIST))

# ---------------------------------------------------------------------- numba kernels
LOG2 = math.log(2.); LOG3 = math.log(3.)

@njit(cache=False)
def _lse3(a, b, c):
    m = max(a, max(b, c))
    return m + math.log(math.exp(a - m) + math.exp(b - m) + math.exp(c - m))

@njit(cache=False)
def c_step(C, z, k, h, two):
    C[0] = max(0., C[0] + z - k)
    if two: C[1] = max(0., C[1] - z - k)
    if C[0] >= h or (two and C[1] >= h):
        C[0] = 0.; C[1] = 0.
        return 1
    return 0

@njit(cache=False)
def e_update(L, z, D, two):
    for j in range(3):
        L[j] = max(L[j], 0.) + D[j] * z - D[j] * D[j] / 2.
    if two:
        for j in range(3):
            L[3 + j] = max(L[3 + j], 0.) - D[j] * z - D[j] * D[j] / 2.

@njit(cache=False)
def e_logM(L, two, logw):
    up = _lse3(L[0], L[1], L[2]) - math.log(3.)
    if two:
        dn = _lse3(L[3], L[4], L[5]) - math.log(3.)
        m = max(up, dn)
        return m + math.log(math.exp(up - m) + math.exp(dn - m)) - math.log(2.) + logw
    return up + logw

@njit(cache=False)
def sys_step(z, two, kk, hh, hc, DD, logw, logthr, C, Cc, LB, LF, F, lm, order):
    """one hour of every arm. Arms: 0 CUSUM (Gaussian design), 1 CUSUM (bootstrap-calibrated h), 2..2+nA-1 e-BH at logthr[a],
    2+nA..2+2nA-1 e-Bonferroni at logthr[a]. F[arm, stream] = 1 where the stream alarms this hour (its detector restarts).
    lm (K floats) and order (K ints) are workspaces."""
    K = z.shape[0]; nA = logthr.shape[0]
    for a in range(F.shape[0]):
        for s in range(K): F[a, s] = 0
    for s in range(K):
        v = z[s]
        if v != v: continue
        F[0, s] = c_step(C[s], v, kk[s], hh[s], two[s] == 1)
        F[1, s] = c_step(Cc[s], v, kk[s], hc[s], two[s] == 1)
        for a in range(nA):
            e_update(LB[a, s], v, DD[s], two[s] == 1)
            e_update(LF[a, s], v, DD[s], two[s] == 1)
    for a in range(nA):
        # e-BH: order the K values (insertion sort, descending), r* = the largest r with M_(r) >= K / (alpha r)
        for s in range(K):
            lm[s] = e_logM(LB[a, s], two[s] == 1, logw[s]); order[s] = s
        for i in range(1, K):
            j = i
            while j > 0 and lm[order[j]] > lm[order[j - 1]]:
                tmp = order[j]; order[j] = order[j - 1]; order[j - 1] = tmp; j -= 1
        rstar = 0
        for r in range(1, K + 1):
            if lm[order[r - 1]] >= logthr[a] - math.log(r): rstar = r
        for i in range(rstar):
            s = order[i]; F[2 + a, s] = 1
            for j in range(6): LB[a, s, j] = 0.
        # e-Bonferroni
        for s in range(K):
            if e_logM(LF[a, s], two[s] == 1, logw[s]) >= logthr[a]:
                F[2 + nA + a, s] = 1
                for j in range(6): LF[a, s, j] = 0.

@njit(cache=False)
def fa_boot(Zc, B, T, pblock, seed, two, kk, hh, hc, DD, logw, logthr):
    """false alarms on B stationary-bootstrap paths of T hours drawn jointly from the rows of Zc (restart after each alarm).
    Returns counts (B, n_arms, K) and alarm events (B, n_arms) and the first alarm hour per (path, arm, stream)."""
    np.random.seed(seed)
    n = Zc.shape[0]; K = Zc.shape[1]; nA = logthr.shape[0]; NA = 2 + 2 * nA
    cnt = np.zeros((B, NA, K), np.int64); ev = np.zeros((B, NA), np.int64); first = np.full((B, NA, K), -1, np.int64)
    F = np.zeros((NA, K), np.int64); lm = np.empty(K); order = np.empty(K, np.int64)
    for b in range(B):
        C = np.zeros((K, 2)); Cc = np.zeros((K, 2)); LB = np.zeros((nA, K, 6)); LF = np.zeros((nA, K, 6))
        i = np.random.randint(0, n)
        for t in range(T):
            if t > 0:
                if np.random.random() < pblock: i = np.random.randint(0, n)
                else: i = (i + 1) % n
            sys_step(Zc[i], two, kk, hh, hc, DD, logw, logthr, C, Cc, LB, LF, F, lm, order)
            for a in range(NA):
                any_ = 0
                for s in range(K):
                    if F[a, s] == 1:
                        cnt[b, a, s] += 1; any_ = 1
                        if first[b, a, s] < 0: first[b, a, s] = t
                ev[b, a] += any_
    return cnt, ev, first

@njit(cache=False)
def run_series(Z, two, kk, hh, hc, DD, logw, logthr):
    """every arm over a fixed hourly series from a zero start (restart after each alarm): alarm flags (T, n_arms, K)"""
    T = Z.shape[0]; K = Z.shape[1]; nA = logthr.shape[0]; NA = 2 + 2 * nA
    out = np.zeros((T, NA, K), np.int8); F = np.zeros((NA, K), np.int64); lm = np.empty(K); order = np.empty(K, np.int64)
    C = np.zeros((K, 2)); Cc = np.zeros((K, 2)); LB = np.zeros((nA, K, 6)); LF = np.zeros((nA, K, 6))
    for t in range(T):
        sys_step(Z[t], two, kk, hh, hc, DD, logw, logthr, C, Cc, LB, LF, F, lm, order)
        for a in range(NA):
            for s in range(K): out[t, a, s] = F[a, s]
    return out

@njit(cache=False)
def first_flags(Zs, tau, target, two, kk, hh, hc, DD, logw, logthr):
    """per path (P, L, K): every detector from zero at hour tau; the first hour (>= tau, relative to tau) in which the target stream
    alarms, per arm (-1 = none)"""
    P = Zs.shape[0]; L = Zs.shape[1]; K = Zs.shape[2]; nA = logthr.shape[0]; NA = 2 + 2 * nA
    out = np.full((P, NA), -1, np.int64); F = np.zeros((NA, K), np.int64); lm = np.empty(K); order = np.empty(K, np.int64)
    for p in range(P):
        C = np.zeros((K, 2)); Cc = np.zeros((K, 2)); LB = np.zeros((nA, K, 6)); LF = np.zeros((nA, K, 6))
        for t in range(tau, L):
            sys_step(Zs[p, t], two, kk, hh, hc, DD, logw, logthr, C, Cc, LB, LF, F, lm, order)
            for a in range(NA):
                if F[a, target] == 1 and out[p, a] < 0: out[p, a] = t - tau
    return out

@njit(cache=False)
def plant_shift(Zs, tau, target, delta_signed, W):
    """add a lasting shift from hour tau on the target stream, minus the drift of the trailing W-hour median that the shift causes
    (the median of the shifted window minus that of the unshifted one), in place"""
    P = Zs.shape[0]; L = Zs.shape[1]
    for p in range(P):
        z = Zs[p, :, target].copy(); zp = z.copy()
        for t in range(tau, L): zp[t] = z[t] + delta_signed[p]
        for t in range(tau, L):
            m0 = np.median(z[t - W:t]); m1 = np.median(zp[t - W:t])
            Zs[p, t, target] = zp[t] - (m1 - m0)

@njit(cache=False)
def sb_long(n_src, L, pblock, seed):
    """one stationary-bootstrap index path of length L into a source of length n_src (circular)"""
    np.random.seed(seed)
    idx = np.empty(L, np.int64); i = np.random.randint(0, n_src)
    for t in range(L):
        if t > 0:
            if np.random.random() < pblock: i = np.random.randint(0, n_src)
            else: i = (i + 1) % n_src
        idx[t] = i
    return idx

@njit(cache=False)
def cusum_count(zz, k, h, two):
    C = np.zeros(2); c = 0
    for v in zz:
        if v == v: c += c_step(C, v, k, h, two)
    return c

def calibrate_h(zz, k, two, target_alarms, h0):
    hi = max(2. * h0, 1.)
    while cusum_count(zz, k, hi, two) > target_alarms: hi *= 2.
    lo = 0.
    for _ in range(50):
        mid = (lo + hi) / 2.
        if cusum_count(zz, k, mid, two) > target_alarms: lo = mid
        else: hi = mid
    return hi

ARM_NAMES = None
def arm_names():
    names = ['cusum', 'cusum_cal'] + [f'ebh_A{A:g}' for A in A_LIST] + [f'ebonf_A{A:g}' for A in A_LIST]
    return names

def _kern_args(Dz, hc):
    return (TWO, Dz['k'], Dz['h'], hc, Dz['DD'], Dz['logw'], Dz['logthr'])

def fa_summary(cnt, ev, B, years_per_path=1.):
    names = arm_names(); out = {}
    for a, nm in enumerate(names):
        tot = cnt[:, a, :].sum(); per_s = cnt[:, a, :].sum(0)
        out[nm] = dict(false_alarms_per_year=float(tot / (B * years_per_path)), alarm_events_per_year=float(ev[:, a].sum() / (B * years_per_path)),
                       per_stream_per_year={STREAMS[s]: float(per_s[s] / (B * years_per_path)) for s in range(K_STREAMS)},
                       per_stream_arl0_years={STREAMS[s]: (float(B * years_per_path / per_s[s]) if per_s[s] else np.inf) for s in range(K_STREAMS)},
                       p_any_alarm_within_year=float((cnt[:, a, :].sum(1) > 0).mean()))
    return out

def d71_iid_check(Dz, hc, B=1000, seed=0):
    """outcome-free check of every arm on iid N(0, 1) streams (the tracking stream observed once in 24 hours)"""
    rng = np.random.default_rng(seed); n = 24 * 20000
    Z = rng.standard_normal((n, K_STREAMS)); Z[np.arange(n) % 24 != 0, 3] = np.nan
    cnt, ev, _ = fa_boot(np.ascontiguousarray(Z), B, int(HOURS_YEAR), 1. / 240., seed + 1, *_kern_args(Dz, hc))
    return fa_summary(cnt, ev, B)

def d71_calibrated_h(S, Dz, mb, seed, n_years=N_CAL_YEARS):
    """continuous_learning-R6 reference: h per stream such that an n_years-year stationary-bootstrap path of the fit-window calm hours
    has one alarm a year (the Gaussian k kept)"""
    m = S.calm & S.fit; Zf = S.Z[m]
    idx = sb_long(len(Zf), int(n_years * HOURS_YEAR), 1. / mb, seed)
    hc = np.zeros(K_STREAMS)
    for s in range(K_STREAMS):
        zz = np.ascontiguousarray(Zf[idx, s])
        hc[s] = calibrate_h(zz, Dz['k'][s], TWO[s] == 1, n_years, Dz['h'][s])
    return hc

def d71_plants(Zc, Dz, hc, mb, seed, n=N_PLANT, chunk=1000):
    """delays per planted change on bootstrap paths of calm hours (D-D7-3)"""
    rng = np.random.default_rng(seed); L = W_BASE + H_DELAY; names = arm_names(); res = {}
    for kind, target in PLANTS:
        delta = Dz['delta'][target]
        F1 = []; F0 = []; SG = []
        for c0 in range(0, n, chunk):
            m = min(chunk, n - c0)
            idx = sb_paths(len(Zc), m, L, mb, rng)
            Z0 = np.ascontiguousarray(Zc[idx])
            sg = np.ones(m) if kind != 'basis_20bp' else np.where((np.arange(c0, c0 + m) % 2) == 0, 1., -1.)
            Zp = Z0.copy(); plant_shift(Zp, W_BASE, target, sg * delta, W_BASE)
            F1.append(first_flags(Zp, W_BASE, target, *_kern_args(Dz, hc)))
            F0.append(first_flags(Z0, W_BASE, target, *_kern_args(Dz, hc)))
            SG.append(sg)
        F1 = np.vstack(F1); F0 = np.vstack(F0); SG = np.concatenate(SG)
        per = {}
        for a, nm in enumerate(names):
            f1 = F1[:, a]; f0 = F0[:, a]
            conf = (f0 >= 0) & ((f1 < 0) | (f0 <= f1))
            dl = np.where(f1 >= 0, f1 + 1., np.inf)
            use = dl[~conf]
            def summ(d):
                if not len(d): return dict(n=0)
                return dict(n=int(len(d)), median_delay_h=float(np.median(d)), share_within_24h=float((d <= 24).mean()),
                            share_within_72h=float((d <= 72).mean()), share_detected=float(np.isfinite(d).mean()),
                            p90_delay_h=float(np.sort(d)[int(math.ceil(.9 * len(d))) - 1]))
            row = dict(n_plants=int(len(dl)), n_confounded=int(conf.sum()), **summ(use))
            if kind == 'basis_20bp':
                row['plus_20bp'] = summ(dl[(~conf) & (SG > 0)]); row['minus_20bp'] = summ(dl[(~conf) & (SG < 0)])
            per[nm] = row
        res[kind] = per
    return res

def d71_decide(fa, pl):
    b = fa['cusum']['false_alarms_per_year']; e = fa['ebh_A5']['false_alarms_per_year']
    rows = {}
    ok = e <= b
    for kind, _ in PLANTS:
        mc = pl[kind]['cusum'].get('median_delay_h', np.inf); me = pl[kind]['ebh_A5'].get('median_delay_h', np.inf)
        cond = (me <= 1.2 * mc) if np.isfinite(mc) else True
        if not np.isfinite(mc) and not np.isfinite(me): cond = True
        rows[kind] = dict(median_delay_cusum_h=mc, median_delay_ebh_h=me, ratio=(me / mc if np.isfinite(mc) and mc > 0 else None), cond=bool(cond))
        ok = ok and cond
    return dict(false_alarms_cusum=b, false_alarms_ebh=e, cond_false_alarms=bool(e <= b), delays=rows, met=bool(ok),
                benchmark_within_6_page_cap=bool(b <= 6.))

def d71(key, key_ref, synthetic=False, seed_dev=0, n_fa=N_FA, n_plant=N_PLANT, n_cal_years=None):
    for k in (key, key_ref): lib.register().require(k)
    S = Streams(synthetic=synthetic, seed=seed_dev)
    Dz = d71_design(S)
    res = dict(scale=S.scale, n_calm_hours=S.n_calm, l1=S.l1, tracking_days=S.tracking_days, first_hour=str(S.hour_t[0]), last_quote=str(S.last_quote),
               design={k: v for k, v in Dz.items()})
    pre = S.calm & S.pre; s3 = S.calm & S.s3
    Zpre = np.ascontiguousarray(S.Z[pre]); Zs3 = np.ascontiguousarray(S.Z[s3])
    def block(Zc):
        return max(max(LS.politis_white(Zc[:, s]) for s in (0, 1, 2, 4)), 240.)
    mb_pre = block(Zpre); mb_s3 = block(Zs3) if len(Zs3) > 1000 else np.nan
    mb_fit = block(np.ascontiguousarray(S.Z[S.calm & S.fit]))
    res['mean_block_h'] = dict(pre=mb_pre, S3=mb_s3, fit=mb_fit)
    hc = d71_calibrated_h(S, Dz, mb_fit, SEEDS['D7.1'] + 3, n_years=n_cal_years or N_CAL_YEARS)
    res['calibrated_h'] = hc
    res['iid_check'] = d71_iid_check(Dz, hc, B=min(1000, n_fa), seed=SEEDS['D7.1'] + 4)
    cnt, ev, first = fa_boot(Zpre, n_fa, int(HOURS_YEAR), 1. / mb_pre, SEEDS['D7.1'], *_kern_args(Dz, hc))
    res['fa_pre'] = fa_summary(cnt, ev, n_fa)
    res['plants_pre'] = d71_plants(Zpre, Dz, hc, mb_pre, SEEDS['D7.1'] + 10, n=n_plant)
    res['decision'] = d71_decide(res['fa_pre'], res['plants_pre'])
    if np.isfinite(mb_s3):
        cnt3, ev3, _ = fa_boot(Zs3, n_fa, int(HOURS_YEAR), 1. / mb_s3, SEEDS['D7.1'] + 1, *_kern_args(Dz, hc))
        res['fa_S3'] = fa_summary(cnt3, ev3, n_fa)
        res['plants_S3'] = d71_plants(Zs3, Dz, hc, mb_s3, SEEDS['D7.1'] + 20, n=n_plant)
        d3 = d71_decide(res['fa_S3'], res['plants_S3'])
        res['decision']['S3'] = d3
        res['decision']['S3_kill'] = bool(res['decision']['met'] and not d3['met'])
    # the real hourly series (descriptive): alarm counts per arm and stream, pre-S3 and S3
    fl = run_series(np.ascontiguousarray(S.Z), *_kern_args(Dz, hc))
    yrs_pre = float(S.pre.sum()) / HOURS_YEAR; yrs_s3 = float(S.s3.sum()) / HOURS_YEAR
    real = {}
    for a, nm in enumerate(arm_names()):
        real[nm] = dict(pre={STREAMS[s]: int(fl[S.pre, a, s].sum()) for s in range(K_STREAMS)}, S3={STREAMS[s]: int(fl[S.s3, a, s].sum()) for s in range(K_STREAMS)},
                        per_year_pre=float(fl[S.pre, a, :].sum()) / yrs_pre, per_year_S3=float(fl[S.s3, a, :].sum()) / yrs_s3 if yrs_s3 else None)
    res['real_series'] = dict(years_pre=yrs_pre, years_S3=yrs_s3, arms=real)
    res['arm_names'] = arm_names()
    return res

# ====================================================================== D7.2 walk-forward calibration of the simulator
def path_stats(R):
    """R (B, n) daily returns -> TWR and MaxDD per path (start value 1 counts as a peak)"""
    V = np.cumprod(1. + R, axis=1)
    pk = np.maximum(np.maximum.accumulate(V, axis=1), 1.)
    return V[:, -1] - 1., (V / pk - 1.).min(axis=1)

def pit(sim, real):
    sim = np.asarray(sim); return float(((sim < real).sum() + .5 * (sim == real).sum()) / len(sim))

def year_sim(train, n, B, mb, rng, chunk=1000):
    tw = []; md = []
    for c0 in range(0, B, chunk):
        m = min(chunk, B - c0); idx = sb_paths(len(train), m, n, mb, rng)
        a, b = path_stats(train[idx]); tw.append(a); md.append(b)
    return np.concatenate(tw), np.concatenate(md)

def widening(sim, real):
    q025, q50, q975 = np.quantile(sim, [.025, .5, .975])
    if real < q025: return float((q50 - real) / (q50 - q025)) if q50 > q025 else np.inf
    if real > q975: return float((real - q50) / (q975 - q50)) if q975 > q50 else np.inf
    return 1.

def d72_run(r, years, B, block_rule, seed0, cut2025=True):
    rows = []
    for Y in years:
        train = r[r.index <= lib.T(f'{Y}-12-31')].values
        test = r[(r.index >= lib.T(f'{Y + 1}-01-01')) & (r.index <= lib.T(f'{Y + 1}-12-31'))]
        if Y + 1 == 2025 and cut2025: test = test[test.index <= S2_END]
        n = len(test)
        mb = max(10., LS.politis_white(train)) if block_rule == 'pw' else float(block_rule)
        rng = np.random.default_rng(seed0 + Y)
        tw, md = year_sim(train, n, B, mb, rng)
        a, b = path_stats(test.values[None, :])
        real_tw, real_md = float(a[0]), float(b[0])
        row = dict(Y=Y, test_year=Y + 1, n_train=len(train), n_test=n, test_last=str(test.index[-1].date()), mean_block=mb,
                   real_twr=real_tw, real_maxdd=real_md, pit_twr=pit(tw, real_tw), pit_maxdd=pit(md, real_md),
                   sim_twr_q=dict(zip(('q025', 'q05', 'q50', 'q95', 'q975'), np.quantile(tw, [.025, .05, .5, .95, .975]).tolist())),
                   sim_maxdd_q=dict(zip(('q025', 'q05', 'q50', 'q95', 'q975'), np.quantile(md, [.025, .05, .5, .95, .975]).tolist())),
                   widen_twr=widening(tw, real_tw), widen_maxdd=widening(md, real_md))
        rows.append(row)
    return rows

def d72_judge(rows):
    from scipy.stats import kstest
    u_t = np.array([x['pit_twr'] for x in rows]); u_m = np.array([x['pit_maxdd'] for x in rows])
    p_t = float(kstest(u_t, 'uniform', method='exact').pvalue); p_m = float(kstest(u_m, 'uniform', method='exact').pvalue)
    out_t = int(((u_t < .025) | (u_t > .975)).sum()); out_m = int(((u_m < .025) | (u_m > .975)).sum())
    pooled = bool(p_t > .10 and p_m > .10 and out_t + out_m <= 2)
    per_metric = bool(p_t > .10 and p_m > .10 and out_t <= 2 and out_m <= 2)
    wt = [x['widen_twr'] for x in rows if x['widen_twr'] > 1]; wm = [x['widen_maxdd'] for x in rows if x['widen_maxdd'] > 1]
    return dict(n_ranks=len(rows), ks_p_twr=p_t, ks_p_maxdd=p_m, outside_twr=out_t, outside_maxdd=out_m, calibrated=pooled,
                calibrated_per_metric_reading=per_metric, misses_twr=[x['test_year'] for x in rows if not .025 <= x['pit_twr'] <= .975],
                misses_maxdd=[x['test_year'] for x in rows if not .025 <= x['pit_maxdd'] <= .975],
                widening_twr=float(max(wt)) if wt else 1., widening_maxdd=float(max(wm)) if wm else 1.)

def v7ns_returns(synthetic=False, seed=0):
    v = bench_days('V7ns'); r = v.pct_change().dropna()
    r = r[r.index >= lib.T('2014-01-02')]
    if synthetic:
        r = pd.Series(lib.synthetic(r.values, seed=seed), index=r.index)
    return r

def d72(key, key_ref, synthetic=False, seed_dev=0, B=5000, B_ref=10000):
    for k in (key, key_ref): lib.register().require(k)
    r = v7ns_returns(synthetic, seed_dev)
    years = list(range(2017, 2025))
    res = dict(first_return=str(r.index[0].date()))
    prim = d72_run(r, years, B, 'pw', SEEDS['D7.2'])
    res['primary_rows'] = prim; res['primary'] = d72_judge(prim)
    res['ranks_2018_2024'] = d72_judge(prim[:-1])
    full = d72_run(r, [2024], B, 'pw', SEEDS['D7.2'], cut2025=False)
    res['full_2025_row'] = full[0]; res['with_full_2025'] = d72_judge(prim[:-1] + full)
    ref = d72_run(r, years, B_ref, 60., SEEDS['D7.2'] + 10000)
    res['ref_L60_rows'] = ref; res['ref_L60'] = d72_judge(ref)
    return res

# ====================================================================== D7.3 drawdown-expectation card
CAPS = (1.0, .75, .5)
DD_LEVELS = (.30, .50, .65)
X_LEVELS = (.70, .50, .35)
HORIZONS = ((1, 365), (3, 1096), (6, 2192))

def card_counts(Rpaths):
    """Rpaths (B, T) daily returns -> counts of paths with a peak-to-trough drawdown >= d within y years and with NAV ever below x of
    the start within y years (start value 1, counted as a peak)"""
    V = np.cumprod(1. + Rpaths, axis=1)
    pk = np.maximum(np.maximum.accumulate(V, axis=1), 1.); dd = V / pk - 1.
    mdd_run = np.minimum.accumulate(dd, axis=1); vmin_run = np.minimum.accumulate(V, axis=1)
    out = {}
    for y, T in HORIZONS:
        for d in DD_LEVELS: out[f'dd{int(round(d * 100))}_{y}y'] = int((mdd_run[:, T - 1] <= -d).sum())
        for x in X_LEVELS: out[f'below{int(round(x * 100))}_{y}y'] = int((vmin_run[:, T - 1] < x).sum())
    return out

def counts_to_card(cnt, B):
    return {k: dict(p=v / B, ci95=wilson(v, B)) for k, v in cnt.items()}

def add_counts(acc, c):
    for k, v in c.items(): acc[k] = acc.get(k, 0) + v

def gbm_closed(mu, sd, x, T):
    """continuous GBM first passage: P(min over [0, T] of log NAV <= log x) with log drift nu = mu - sd^2/2 per day; T in days (inf = ever)"""
    from scipy.stats import norm
    a = math.log(x); nu = mu - sd * sd / 2.
    if not np.isfinite(T): return float(min(1., math.exp(2 * nu * a / (sd * sd)))) if nu > 0 else 1.
    s = sd * math.sqrt(T)
    return float(norm.cdf((a - nu * T) / s) + math.exp(2 * nu * a / (sd * sd)) * norm.cdf((a + nu * T) / s))

def boot_card(r, B, seed, caps=CAPS, chunk=1000):
    """the same stationary-bootstrap paths (Politis-White block of r, floor 10) for every cap"""
    mb = max(10., LS.politis_white(r)); rng = np.random.default_rng(seed); Tm = HORIZONS[-1][1]
    acc = {c: {} for c in caps}
    for c0 in range(0, B, chunk):
        m = min(chunk, B - c0); idx = sb_paths(len(r), m, Tm, mb, rng); R = r[idx]
        for c in caps: add_counts(acc[c], card_counts(c * R))
    return {f'{c:g}': counts_to_card(acc[c], B) for c in caps}, mb

def d73(key, synthetic=False, seed_dev=0, B=5000, chunk=1000):
    lib.register().require(key)
    r = v7ns_returns(synthetic, seed_dev); r = r[r.index <= S2_END]
    rv = r.values
    res = dict(first=str(r.index[0].date()), last=str(r.index[-1].date()), n=len(rv))
    card, mb = boot_card(rv, B, SEEDS['D7.3']); res['bootstrap'] = card; res['mean_block'] = mb
    gb = {}; gc = {}; stream = {}; Tm = HORIZONS[-1][1]
    for c in CAPS:
        x = c * rv; mu = float(x.mean()); sd = float(x.std(ddof=1))
        stream[f'{c:g}'] = dict(mu_daily=mu, sd_daily=sd, ann_mean=mu * 365, ann_sd=sd * math.sqrt(365), sr=mu / sd * math.sqrt(365),
                                log_drift_ann=(mu - sd * sd / 2) * 365)
        rng = np.random.default_rng(SEEDS['D7.3'] + 1); acc = {}            # the same normal draws for every cap
        for c0 in range(0, B, chunk):
            m = min(chunk, B - c0); Zn = rng.standard_normal((m, Tm))
            add_counts(acc, card_counts(np.expm1((mu - sd * sd / 2.) + sd * Zn)))
        gb[f'{c:g}'] = counts_to_card(acc, B)
        gc[f'{c:g}'] = {f'below{int(round(xx * 100))}_{y}y': gbm_closed(mu, sd, xx, T) for y, T in HORIZONS for xx in X_LEVELS}
        gc[f'{c:g}'].update({f'below{int(round(xx * 100))}_ever': gbm_closed(mu, sd, xx, np.inf) for xx in X_LEVELS})
    res['stream'] = stream; res['gbm_sim'] = gb; res['gbm_closed'] = gc
    s1 = rv[(r.index <= lib.T('2021-12-31'))]; s2 = rv[(r.index >= lib.T('2022-01-01'))]
    res['S1_only'], res['S1_block'] = boot_card(s1, B, SEEDS['D7.3'] + 2)
    res['S2_only'], res['S2_block'] = boot_card(s2, B, SEEDS['D7.3'] + 3)
    pb = card['1']['dd50_3y']['p']; pg = gb['1']['dd50_3y']['p']
    res['note_rule'] = dict(boot_p_dd50_3y_cap1=pb, gbm_p_dd50_3y_cap1=pg, diff_points=100 * (pb - pg), use_bootstrap=bool(abs(pb - pg) > .10))
    return res

# ====================================================================== D7.4 small-account friction
STARTS74 = tuple(lib.T(f'{y}-{m:02d}-01') for y in range(2018, 2026) for m in (1, 4, 7, 10))
CAPS74 = (85., 10000.)

def d74_window(key, s, cap, min_rule):
    import lib_engine as LE
    r = LE.run('cex0', capital=cap, start=str(s.date()), key=key, short=0., no_rf=True, min_rule=min_rule)
    v = LE.daily_value(r)
    e = s + pd.DateOffset(years=1) - DAY
    w = v[(v.index >= s) & (v.index <= e)]
    if not (len(w) and w.index[0] == s and w.index[-1] == e and np.all(np.isfinite(w.values))):
        raise RuntimeError(f'D7.4 window incomplete: start {s.date()} capital {cap}')
    L = r['L']; Lw = L[(L.time >= s) & (L.time < e + DAY + pd.Timedelta(minutes=1))]
    return dict(twr=float(w.iloc[-1] / cap - 1.), days=int(len(w)), end=str(e.date()), orders=int(len(Lw)),
                core_orders=int((Lw.track == 'CORE').sum()), bid_orders=int((Lw.track == 'BID').sum()))

def gap_summary(g):
    g = np.asarray(g, float)
    return dict(n=int(len(g)), mean=float(g.mean()), p10=float(np.percentile(g, 10)), median=float(np.median(g)), p90=float(np.percentile(g, 90)),
                share_negative=float((g < 0).mean()), min=float(g.min()), max=float(g.max()))

def d74(key, key_ref, starts=STARTS74):
    for k in (key, key_ref): lib.register().require(k)
    rows = []
    for s in starts:
        row = dict(start=str(s.date()), reaches_S3=bool(s + pd.DateOffset(years=1) - DAY >= PRE_END_X))
        for mr, kk in (('price', key), ('fixed', key_ref)):
            a = d74_window(kk, s, 85., mr); b = d74_window(kk, s, 10000., mr)
            row[mr] = dict(twr_85=a['twr'], twr_10000=b['twr'], gap_pts=100 * (a['twr'] - b['twr']), orders_85=a['orders'], orders_10000=b['orders'],
                           core_orders_85=a['core_orders'], bid_orders_85=a['bid_orders'], core_orders_10000=b['core_orders'], bid_orders_10000=b['bid_orders'],
                           end=a['end'])
        rows.append(row)
        log('D7.4 window', row['start'], 'done')
    res = dict(rows=rows)
    for mr in ('price', 'fixed'):
        g_all = [x[mr]['gap_pts'] for x in rows]; g_pre = [x[mr]['gap_pts'] for x in rows if not x['reaches_S3']]
        res[mr] = dict(all_32=gap_summary(g_all), pre_S3_28=gap_summary(g_pre))
    res['note_q1_reference'] = dict(mean=-.55, median=-.42, p10=-1.57, p90=.37, share_worse=.72, setting='10 USD minimum, 32 quarterly starts 2018-2025 (gap_verify_added_direction_notes.md Q1)')
    res['note_rule_mean_below_minus1'] = dict(all_32=bool(res['price']['all_32']['mean'] < -1.), pre_S3_28=bool(res['price']['pre_S3_28']['mean'] < -1.))
    return res

# ====================================================================== registration and the run
ARMS = (('D7.1', 'continuous_learning-H12V', 'multi-stream alarm control: e-detectors with e-BH vs per-stream CUSUMs', 'test'),
        ('D7.1-ref', 'continuous_learning-H12V', 'reference arms: e-BH at 1 and 6 a year, e-Bonferroni, bootstrap-calibrated CUSUM (reported, no decision)', 'variant'),
        ('D7.2', 'goal_feasibility-H3', 'walk-forward calibration of the simulator', 'test'),
        ('D7.2-ref', 'goal_feasibility-H3', "reference: the goal_feasibility simulator's own block 60 days, 10,000 paths (reported, no decision)", 'variant'),
        ('D7.3', 'sizing_risk_drawdown-H8V', 'drawdown-expectation card (output only)', 'test'),
        ('D7.4', 'gap_verify_added_direction_notes-H2', 'small-account friction (output only)', 'test'),
        ('D7.4-ref', 'gap_verify_added_direction_notes-H2', 'reference: fixed 10 USD minimum at both sizes (reported, no decision)', 'variant'))

WINDOW = {'D7.1': ('2024-09-30', '2026-12-09'), 'D7.1-ref': ('2024-09-30', '2026-12-09'), 'D7.2': ('2014-01-01', '2025-12-31'),
          'D7.2-ref': ('2014-01-01', '2025-12-31'), 'D7.3': ('2014-01-01', '2025-12-08'), 'D7.4': ('2018-01-01', '2026-09-30'),
          'D7.4-ref': ('2018-01-01', '2026-09-30')}

def arm_config(arm, prereg):
    base = dict(batch=BATCH, arm=arm, prereg=prereg, seeds=SEEDS)
    if arm.startswith('D7.1'): base.update(streams=STREAMS, two=TWO.tolist(), A_list=A_LIST, n_fa=N_FA, n_plant=N_PLANT, w_base=W_BASE, h_delay=H_DELAY,
                                           n_cal_years=N_CAL_YEARS, plants=PLANTS)
    if arm.startswith('D7.2'): base.update(years=list(range(2017, 2025)), B=5000, B_ref=10000, ref_block=60)
    if arm == 'D7.3': base.update(caps=CAPS, dd=DD_LEVELS, x=X_LEVELS, horizons=HORIZONS, B=5000)
    if arm.startswith('D7.4'): base.update(starts=[str(s.date()) for s in STARTS74], caps=CAPS74, min_rule='fixed' if arm.endswith('ref') else 'price')
    return base

def register_all(prereg):
    REG = lib.register(); K = {}
    for arm, hyp, what, kind in ARMS:
        K[arm] = REG.register('deterministic', f'{arm} {hyp}: {what} (batch D7)', arm_config(arm, prereg), WINDOW[arm], code_files(), kind=kind,
                              note='reference arm, reported, no decision' if kind == 'variant' else None)
    return K

def main():
    os.makedirs(OUTD, exist_ok=True); _LOG[0] = os.path.join(OUTD, 'run_log.txt')
    prereg = lib.check_prereg(); lib.check_snapshot(); t0 = time.time()
    log('D7 run start; PREREG', prereg[:16])
    K = register_all(prereg); log('registered', {k: v[:16] for k, v in K.items()})
    REG = lib.register()
    REG.vault_open(BATCH); log('vault_open counted (D7.1 S3 quotes, D7.2 full-2025 rank and D7.4 2025 windows read S3; kill-only and descriptive)')
    res = dict(prereg_sha256=prereg, keys=K, seeds=SEEDS, code_sha256={os.path.basename(p): lib.sha256_file(p) for p in code_files()},
               t_start=time.strftime('%Y-%m-%d %H:%M:%S'))
    A73 = d73(K['D7.3']); log('D7.3 done', round(time.time() - t0), 's'); res['D73'] = A73
    A72 = d72(K['D7.2'], K['D7.2-ref']); log('D7.2 done', round(time.time() - t0), 's'); res['D72'] = A72
    A71 = d71(K['D7.1'], K['D7.1-ref']); log('D7.1 done', round(time.time() - t0), 's'); res['D71'] = A71
    json.dump(jsonable(res), open(os.path.join(OUTD, 'D7_partial.json'), 'w'), indent=1)
    A74 = d74(K['D7.4'], K['D7.4-ref']); log('D7.4 done', round(time.time() - t0), 's'); res['D74'] = A74
    res['elapsed_s'] = time.time() - t0
    # outcomes into the register (2.9)
    d = A71['decision']
    REG.update(K['D7.1'], 'ran', n=N_FA); REG.update(K['D7.1'], 'passed' if d['met'] else 'failed', n=N_FA,
               note=f"false alarms a year: e-BH {d['false_alarms_ebh']:.3f} vs CUSUM {d['false_alarms_cusum']:.3f}; median delays (h) e-BH/CUSUM "
                    + '; '.join(f"{k} {v['median_delay_ebh_h']}/{v['median_delay_cusum_h']}" for k, v in d['delays'].items()))
    REG.update(K['D7.1-ref'], 'ran', n=N_FA, note='reference arms, reported, no decision')
    p = A72['primary']
    REG.update(K['D7.2'], 'ran', n=p['n_ranks']); REG.update(K['D7.2'], 'passed' if p['calibrated'] else 'failed', n=p['n_ranks'],
               note=f"KS p TWR {p['ks_p_twr']:.3f}, MaxDD {p['ks_p_maxdd']:.3f}; ranks outside [0.025, 0.975]: TWR {p['outside_twr']}, MaxDD {p['outside_maxdd']}")
    REG.update(K['D7.2-ref'], 'ran', n=A72['ref_L60']['n_ranks'], note='reference (block 60 days, 10,000 paths), reported, no decision')
    REG.update(K['D7.3'], 'ran', n=A73['n'], note='output only (one counted run): the drawdown-expectation card')
    g = A74['price']
    REG.update(K['D7.4'], 'ran', n=len(A74['rows']), note=f"output only: TWR gap 85 vs 10,000 USD mean {g['all_32']['mean']:.3f} pts, p10 {g['all_32']['p10']:.3f} (32 starts; "
               f"pre-S3 28: mean {g['pre_S3_28']['mean']:.3f}, p10 {g['pre_S3_28']['p10']:.3f})")
    REG.update(K['D7.4-ref'], 'ran', n=len(A74['rows']), note='reference (fixed 10 USD minimum), reported, no decision')
    res['prereg_after'] = lib.check_prereg()
    json.dump(jsonable(res), open(os.path.join(OUTD, 'D7.json'), 'w'), indent=1)
    try: os.remove(os.path.join(OUTD, 'D7_partial.json'))
    except OSError: pass
    log('D7 done', round(time.time() - t0), 's')
    return res

if __name__ == '__main__':
    main()
