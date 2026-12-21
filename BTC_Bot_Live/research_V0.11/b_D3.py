"""research_V0.11 batch D3 (PREREG.md section 17): custody, venue-loss math, venue alarms. Deterministic entries (family 'deterministic',
2.9; section 14):
  D3.1 deposits_custody_tax-H6 (merged: out_of_box-H15V): venue cap and sweep rule
  D3.2 venue_counterparty_risk-H1 (merged: books_crypto-H7, out_of_box-H12): slow solvency-signature alarm L2a
  D3.3 venue_counterparty_risk-H3: venue diversification at size
  D3.4 continuous_learning-H8: change detector on venue quality (two arms: CUSUM and e-CUSUM; PREREG names both)
Seeds 20261216 + 301..304 (lib.seed_of(300 + i) for D3.i, the convention of D1 and D13). One main process (numba kernels, no pool).

Everything below was fixed before the registered run (2.13). Development used synthetic data only: synthetic CEX.IO quotes laid over
Bitstamp and Binance minutes taken 801 days earlier (2022-07-21 onward) and moved onto the quote grid, synthetic balance paths and
synthetic return series (lib.synthetic). No alarm count, ARL, delay, sweep or venue-split number on real CEX.IO quotes or on the real
engine paths was computed or printed before the registered run. Choices PREREG leaves open (D-D3-*; RESULTS_D3.md lists them):

COMMON (D-D3-1). Quote grid: every UTC minute from 2024-09-30 00:00 to the last CEX.IO quote minute (2026-12-09 04:44), lib.cex_quotes()
  (bid and ask minute closes; mid; half-spread; staleness = minutes since the last change of either side), Bitstamp minute closes
  (lib.minutes; zero-volume minutes keep their carried price, 2.1) and Binance BTCUSDT minute closes (lib.binance_minutes; they end
  2026-11-30). Windows (2.3, section 14): pre-S3 = 2024-09-30..2025-12-08 (every number a decision rule reads); S3 = 2025-12-09..
  2026-12-09 (descriptive, kill-only: a rule that fails there is reported and blocks the proposal until reviewed); the post-2026-11-21
  slice is reported on its own. D3.2 and D3.4 read S3 quotes by design, so one vault_open trial is counted for the batch (2.9).
  Gap definitions are the source note's (venue_counterparty_risk.md Q3/Q5; its scratch scripts a2_alarms.py and a4_tiers.py were read as
  text, never imported): g_bs = (CEX.IO mid / Bitstamp close - 1) x 1e4 bp; Binance is USD-adjusted by the trailing 24-hour median
  (hours i-24..i-1, at least 6 with data) of the hourly median ratio Bitstamp/Binance, and g_bn = (mid / adjusted Binance - 1) x 1e4.
  "Against the composite, same sign on both" (Q5): a level beyond +T (or -T) counts only if it holds against Bitstamp AND against
  adjusted Binance with the same sign; where Binance has no value (it ends 2026-11-30; S3 only) Bitstamp alone is used.
D3.2 (D-D3-2). L2a = (a) daily branch: the UTC day's median of g_bs and of g_bn (each over at least 720 minutes with data) both above
  +20 bp or both below -20 bp, evaluated at the day's end; or (b) hourly branch: hourly medians (at least 30 minutes with data) both
  above +50 bp (or both below -50 bp, the same sign through the run) in 6 consecutive UTC hours, evaluated at the 6th hour's end (the
  note's 6-hour computation). Alarm times closer than 24 h are one episode. False alarms a year = pre-S3 episodes / pre-S3 years (from
  the first quote minute to 2025-12-09 00:00). Injected episodes: the CEX.IO mid (bid and ask) multiplied by (1 + a) for D hours from a
  start minute drawn uniformly over the whole quote span (any day, S3 included, section 14; at least 24 h after the first quote day), a in
  {+-30, +-60, +-100} bp, D in {6, 12, 18, 24, 36, 48, 72} h (the "6 to 72 hours"), 300 starts per (a, D), seed 20261518. Detected = an
  L2a alarm at an evaluation time after the start and no later than the end of the UTC day in which the episode ends, at a time when the
  uninjected series has no alarm (so a real episode never counts as a detection); delay = that time - start. Decision (as written): pre-S3
  false alarms <= 0.5 a year AND every injection with |a| >= 60 bp and D >= 12 h detected -> the alarm runs in shadow (alert only).
  Sensitivity grid (reported, never selects): daily 15/20/30 bp x 6-hour 40/50/75 bp. S3 false alarms and S3-placed detection: reported.
D3.4 (D-D3-3). Hourly series (UTC hours): spread x = mean over the hour's minutes of log(max(half-spread, 1e-7)) (crossed minutes
  dropped; at least 30 minutes); basis y = median over the hour of g_bs (the CEX.IO - Bitstamp mid basis, bp; at least 30 minutes).
  Baseline m = median of the previous 168 hourly values (at least 84); e = x - m (y - m). Scale s = SD of e over the calm hours of the fit
  window 2024-09-30..2025-06-30 (2.3's CEX.IO fit window); z = e / s. Calm hour = x and y defined and no L1 condition of the note's Q5 within
  24 h before or after (L1a: a minute with staleness >= 15 min and |g_bs| >= 40 bp; L1b: hourly median gap beyond 50 bp against the
  composite, same sign; L1c: hourly median spread > 25 bp in each of >= 3 consecutive hours). Design ARL0 = 1 year = 8,766 hours.
  CUSUM: spread one-sided upward (widening), k = delta/2 with delta = log(2)/s (the planted 2x widening), threshold h set so that the
  Gaussian iid ARL0 is 8,766 hours by the Brook-Evans Markov chain (600 states; exact up to discretization); Siegmund's approximation
  ARL0 = (exp(2kb) - 2kb - 1)/(2k^2), b = h + 1.166 (the source note's S1 formula) is reported beside: it is inaccurate at the large k of
  the basis stream (found on synthetic iid paths during development, before any real run); basis two-sided, delta = 20 bp / s, each side
  at 17,532 hours (the union about 8,766). If the planted change is so large against the noise that k = delta/2 admits no threshold
  with a 1-year Gaussian design (a one-hour exceedance of k alone would already be rarer than once a year), k is capped at the value
  whose one-hour exceedance has a Gaussian ARL of half the design (isf(2/8,766) one-sided; isf(2/17,532) per basis side) and h set as
  above; the e-CUSUM uses the same design shift 2k. An outcome-free Monte Carlo on iid N(0, 1) paths checks every design (reported). e-CUSUM (Shin-Ramdas-Rinaldo): per side and per delta_j in {delta/2,
  delta, 2 delta}, L_j <- max(L_j, 0) + delta_j z - delta_j^2/2; alarm when log(sum_j exp(L_j)/3) >= log c with c = the side's design ARL
  (8,766 spread; 17,532 per basis side), the finite-sample bound ARL >= c. Both restart from zero after an alarm; a missing hour holds
  the state. Realized ARL0 = total hours / alarms on 5,000 stationary-bootstrap paths of 8,766 hours each drawn jointly from the pre-S3
  calm hours of (z_spread, z_basis) (mean block = max(Politis-White of either stream, 240 hours = 2.8's 10-day floor), seed 20261520).
  Delays: 1,000 planted changes per type at hours drawn uniformly over the whole series (any day; at least 168 h of baseline before and
  336 h of data after): spread x + log 2 (a 2x half-spread) and basis +20 bp / -20 bp (mid x (1 +- 0.002)) from the planted hour on,
  for 336 hours (14 days), the baseline recomputed on the planted series; each detector starts from zero at the planted hour; delay = the
  first alarm hour's end - the planted hour (none in 14 days = not detected, counted as infinite). A plant whose unplanted series
  (same zero start) alarms at or before the planted alarm is "confounded" and left out of the delay statistics (count reported), so a
  real episode never counts as a detection. Decision per detector arm (as written): realized ARL0 of the spread stream and of the
  basis stream each within [0.7, 1.5] x 1 year, and the median delay for the planted 2x spread <= 24 hours -> a venue-health alarm in
  shadow. S3 (calm-path ARL0, S3-placed delays) reported as the kill-only check. The note's fixed-threshold alert (L1c, spread > 25 bp
  for >= 3 h) is reported beside (descriptive). Historical alarms: both detectors on the real series from its first defined hour
  (zero start, restart after each alarm), merged into 24-hour episodes, listed with the S3 ones (2026-10-29/30, 2026-11-21) reviewed
  descriptively (never evidence for the design).
D3.1 (D-D3-4). Balance paths: lib_engine.run (V7ns: short 0, no interest, range bid on, cex0; price-dependent minimum at 85 USD, fixed
  10 USD at 1,000 USD, 2.6) from 2014-01-01 with 25 USD (from 85) or 50 USD (from 1,000) at each month start (lib_engine.monthly_deposits /
  deposit_bars), read to 2025-12-08. Daily: account value, cash, BTC (core + range bid), the engine close P. Cap K_t = the money put in
  so far (the initial capital + the deposits to date): the owner's own cap is unknown, and the source notes frame the cap as profits
  above the money put in. Model (out_of_box-H15V): swept BTC stays part of the core's position (the engine path is unchanged) but sits
  off the venue. Check dates: the close of the last day of each month (monthly) or of March, June, September and December (quarterly).
  On-venue value W_on = cash + (BTC - S) x P (S = BTC off the venue); excess E = W_on - K; sweepable x = min(max(E, 0)/P, BTC - S) (only
  BTC is swept at 0.000075 BTC); the rule alerts and sweeps x iff x > B* = 0.000075 / (p x LGD) BTC (= fee / (p (1 - R)) in USD at the
  day's price). Re-deposit: on a day whose end-of-day engine BTC is below S (the core sold BTC that is off the venue), the owner re-deposits
  all of S; the deficit S - BTC is sold `delay` days later (delay cost = deficit x (P_t - P_t+delay), realized on the path) and a
  re-deposit costs another 0.000075 BTC (the network-fee proxy); S = 0 from the request on. Expected loss avoided = sum over days of
  S_held x P x p x LGD / 365.25 (p = the annual hazard as in the break-even formula). EV = loss avoided - sweep fees - re-deposit fees -
  delay costs. Grid: p in {0.5, 1, 2, 5}%, LGD in {50, 100}%, monthly/quarterly, delay in {1, 3} days (the re-deposit delay is an input
  PREREG names without a value: 1 day = the owner's response, 3 days = a slow response). Decision per cell (as written; "on both balance
  paths"): (i) the rule never alerts below break-even (every alert's sweepable amount > B*; checked; beside it, the alerts that an
  E-only rule would have raised with x <= B*, and the ex-post share of sweeps whose own loss avoided did not cover their own costs,
  both reported, deciding nothing); (ii) alerts <= 4 a year: the owner actions the rule creates (sweeps + re-deposit requests) in every
  calendar year <= 4 (sweeps alone reported); (iii) EV > 0. A cell that meets all three on both paths puts its B* row in the owner table.
D3.3 (D-D3-5). Daily returns of V7ns (cex0, 2014-01-01..2025-12-08): single venue = CEX.IO with the whole capital; split = half on
  CEX.IO (0% fees + 2 bp) and half on a second venue at 0.10% or 0.26% taker (charged on maker and taker fills alike, + 2 bp, as the
  engine's cex10/cex25 levels) with a 0.00006 BTC minimum order and no USD floor. Minimum on the CEX.IO legs: CEX.IO's real minimum
  max(10 USD, 0.00026 BTC x price) at every size, the single venue included (the entry compares venues by their lot rules; 2.6's
  fixed-lot default at 1,000 USD is reported beside as a variant). Stationary bootstrap (joint indices over the series of one capital,
  Politis-White block of the single-venue returns, floor 10 days, 5,000 paths of 3,650 days, seed 20261519); per path 20 independent
  failure draws per venue: failure counts N ~ Poisson(10 p) (failures at rate p a year, independent across venues, common random numbers
  across cells); a failure multiplies that venue's balance by 1 - LGD and the rest carries on at the same costs (no rebalancing between
  venues, no deposits, so only the counts matter). TW_single = W0 G_S (1-LGD)^N_A; TW_split = W0/2 G_A (1-LGD)^N_A + W0/2 G_B (1-LGD)^N_B
  (the single venue is venue A). Metrics: median TW, 5% CVaR (mean of the lowest 5% of TW), P(TW < 0.5 W0), CAGR = (median TW / W0)^(1/10)
  - 1. Decision per (capital, fee, p, LGD) (as written): the split "pays" iff CVaR5_split >= 1.10 x CVaR5_single and CAGR_single -
  CAGR_split <= 0.5 points -> a row in the venue decision table. Reported beside (deciding nothing): the no-failure friction, the
  full-sample historical CAGR of single vs split, a one-off transfer of the second half at 0.000075 BTC (2025-12-08 engine close), the
  2.6-default minimum at 1,000 USD, and the same bootstrap from runs started 2022-01-01 (the minimum binds on a small account at today's
  prices; L minor 9).
REGISTER STATUS. D3.1 passed iff at least one cell meets the rule on both paths; D3.2 passed iff the decision holds; D3.3 passed iff the
  split pays in at least one (capital, fee, p, LGD) cell; D3.4-cusum and D3.4-ecusum each passed iff its own decision holds. The per-cell
  tables are the result; the status is bookkeeping. Every consequence is a shadow default or an owner proposal (2.12, section 14).
"""
import os, sys, json, time, math
sys.dont_write_bytecode = True
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ.setdefault(_v, '1')
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import warnings
import numpy as np, pandas as pd
from numba import njit
import lib
import lib_stats as LS

BATCH = 'D3'
OUTD = os.path.join(lib.OUT, 'D3')
SEEDS = {f'D3.{i}': lib.seed_of(300 + i) for i in range(1, 5)}
FEE_BTC = 0.000075
DAY = pd.Timedelta(days=1)
PRE_END_X = lib.T('2025-12-09')                 # exclusive end of pre-S3 (2.3)
S3_0 = lib.T('2025-12-09'); SLICE0 = lib.T('2026-11-21')
FIT_END_X = lib.T('2025-07-01')                 # exclusive end of the CEX.IO fit window (2.3)
HOURS_YEAR = 8766.

def code_files():
    return [os.path.join(HERE, f) for f in ('b_D3.py', 'lib.py', 'lib_engine.py', 'lib_stats.py')]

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

# ====================================================================== quotes on the minute grid (D3.2, D3.4)
class Quotes:
    """aligned minute arrays on the UTC grid from 2024-09-30 00:00 to the last quote minute (padded to whole days with NaN).
    synthetic=True (development only): synthetic CEX.IO quotes over Bitstamp/Binance minutes from 801 days earlier, moved onto the grid."""
    def __init__(self, synthetic=False, seed=0):
        q = lib.cex_quotes()
        t0 = lib.T('2024-09-30'); tl = q.index[-1]
        nday = int((tl.normalize() - t0) / DAY) + 1
        grid = pd.date_range(t0, periods=nday * 1440, freq='min', tz='UTC')
        self.t0 = t0; self.grid = grid; self.nday = nday; self.nhour = nday * 24; self.n = len(grid)
        self.last_quote = tl
        if not synthetic:
            q = q.reindex(grid)
            bs = lib.minutes(t0, tl.normalize() + DAY).close.reindex(grid)
            bn = lib.binance_minutes(t0, tl.normalize() + DAY).close.reindex(grid)
            bid = q.bid.values.astype(float); ask = q.ask.values.astype(float); stale = q.stale_min.values.astype(float)
        else:
            shift = pd.Timedelta(days=801)
            bs0 = lib.minutes(t0 - shift, tl.normalize() + DAY - shift).close; bs0.index = bs0.index + shift
            bn0 = lib.binance_minutes(t0 - shift, tl.normalize() + DAY - shift).close; bn0.index = bn0.index + shift
            bs = bs0.reindex(grid); bn = bn0.reindex(grid)
            rng = np.random.default_rng(seed); n = len(grid)
            ar = np.zeros(n); e = rng.standard_normal(n) * 1.5
            for i in range(1, n): ar[i] = .97 * ar[i - 1] + e[i]
            mid = bs.ffill().values * (1 + ar * 1e-4)
            reg = (np.arange(n) // (1440 * 60)) % 3                      # 60-day spread regimes: one tick, 3 bp, 7 bp
            sp = np.where(reg == 0, 0.1 / mid, np.where(reg == 1, 3e-4, 7e-4) * np.exp(rng.standard_normal(n) * .3))
            ev = rng.random(n) < 2e-5; sp = np.where(ev, sp * 8, sp)
            bid = mid * (1 - sp / 2); ask = mid * (1 + sp / 2)
            ok = grid >= t0 + pd.Timedelta(minutes=285); ok &= grid <= tl
            bid[~ok] = np.nan; ask[~ok] = np.nan
            ch = np.r_[True, (np.diff(bid) != 0) | (np.diff(ask) != 0)]
            em = np.arange(n, dtype=float); last = pd.Series(np.where(ch, em, np.nan)).ffill().values; stale = em - last
        self.bid = bid; self.ask = ask; self.stale = stale
        self.mid = (bid + ask) / 2
        with np.errstate(invalid='ignore', divide='ignore'):
            hs = (ask - bid) / 2 / self.mid
        hs[ask < bid] = np.nan                                            # crossed minutes dropped
        self.hs = hs
        self.bs = bs.values.astype(float); self.bn = bn.values.astype(float)
        with np.errstate(invalid='ignore', divide='ignore'):
            ratio = self.bs / self.bn
        rh = nanmed(ratio.reshape(self.nhour, 60), 1, 1)
        rr = np.full(self.nhour, np.nan)
        for i in range(self.nhour):
            w = rh[max(0, i - 24):i]; w = w[np.isfinite(w)]
            if len(w) >= 6: rr[i] = np.median(w)
        self.bn_adj = self.bn * np.repeat(rr, 60)
        with np.errstate(invalid='ignore', divide='ignore'):
            self.g_bs = (self.mid / self.bs - 1) * 1e4
            self.g_bn = (self.mid / self.bn_adj - 1) * 1e4
            self.spread_bp = (ask - bid) / self.mid * 1e4
        self.hour_t = grid[::60]; self.day_t = grid[::1440]

    def hour_of(self, ts): return int((pd.Timestamp(ts) - self.t0) / pd.Timedelta(hours=1))

# ====================================================================== D3.2 L2a slow solvency-signature alarm
def l2a_daily_fire(dbs, dbn, Td):
    up = (dbs > Td) & ((dbn > Td) | np.isnan(dbn)); dn = (dbs < -Td) & ((dbn < -Td) | np.isnan(dbn))
    return up | dn

def l2a_hot(hbs, hbn, Th):
    up = (hbs > Th) & ((hbn > Th) | np.isnan(hbn)); dn = (hbs < -Th) & ((hbn < -Th) | np.isnan(hbn))
    return up, dn

def run_fire(up, dn, k=6):
    """fire at hour h iff hours h-k+1..h are all up (or all down)"""
    def full(b):
        c = np.convolve(b.astype(np.int64), np.ones(k, np.int64), 'full')[:len(b)]; return c >= k
    return full(up) | full(dn)

def episodes(times_h, merge_h=24.):
    t = np.sort(np.unique(np.asarray(times_h, float)))
    if not len(t): return []
    out = [[t[0], t[0]]]
    for x in t[1:]:
        if x - out[-1][1] < merge_h: out[-1][1] = x
        else: out.append([x, x])
    return out

class L2a:
    """daily and hourly composite medians of the natural series and the alarm times (hours since the grid start) per threshold pair"""
    def __init__(self, Q):
        self.Q = Q
        self.Gbs_d = Q.g_bs.reshape(Q.nday, 1440); self.Gbn_d = Q.g_bn.reshape(Q.nday, 1440)
        self.dbs = nanmed(self.Gbs_d, 1, 720); self.dbn = nanmed(self.Gbn_d, 1, 720)
        self.Gbs_h = Q.g_bs.reshape(Q.nhour, 60); self.Gbn_h = Q.g_bn.reshape(Q.nhour, 60)
        self.hbs = nanmed(self.Gbs_h, 1, 30); self.hbn = nanmed(self.Gbn_h, 1, 30)

    def alarm_times(self, Td, Th, dbs=None, dbn=None, hbs=None, hbn=None):
        dbs = self.dbs if dbs is None else dbs; dbn = self.dbn if dbn is None else dbn
        hbs = self.hbs if hbs is None else hbs; hbn = self.hbn if hbn is None else hbn
        fd = l2a_daily_fire(dbs, dbn, Td); up, dn = l2a_hot(hbs, hbn, Th); fh = run_fire(up, dn, 6)
        td = 24. * (np.flatnonzero(fd) + 1); th = np.flatnonzero(fh) + 1.
        return np.sort(np.r_[td, th]), td, th

def inj_factor(g, a_bp):
    return ((1 + g * 1e-4) * (1 + a_bp * 1e-4) - 1) * 1e4

def d32_inject(L, nat_sets, tau, dur_h, a_bp, grid):
    """one injection: returns {(Td, Th): (detected, delay_h)}"""
    Q = L.Q; a0 = tau; b0 = tau + int(dur_h * 60)
    da, db = a0 // 1440, (b0 - 1) // 1440; ha, hb = a0 // 60, (b0 - 1) // 60
    # modified daily medians of the touched days (vectorized over the days)
    dd_ = np.arange(da, db + 1); mins = dd_[:, None] * 1440 + np.arange(1440)[None, :]; msk = (mins >= a0) & (mins < b0)
    Xs = L.Gbs_d[da:db + 1].copy(); Xn = L.Gbn_d[da:db + 1].copy()
    Xs[msk] = inj_factor(Xs[msk], a_bp); Xn[msk] = inj_factor(Xn[msk], a_bp)
    dbs = nanmed(Xs, 1, 720); dbn = nanmed(Xn, 1, 720)
    # modified hourly medians of the touched hours, with 5 hours of context before and after
    h0 = max(ha - 5, 0); h1 = min(hb + 5, Q.nhour - 1)
    hbs = L.hbs[h0:h1 + 1].copy(); hbn = L.hbn[h0:h1 + 1].copy()
    hh_ = np.arange(ha, hb + 1); mins = hh_[:, None] * 60 + np.arange(60)[None, :]; msk = (mins >= a0) & (mins < b0)
    Xs = L.Gbs_h[ha:hb + 1].copy(); Xn = L.Gbn_h[ha:hb + 1].copy()
    Xs[msk] = inj_factor(Xs[msk], a_bp); Xn[msk] = inj_factor(Xn[msk], a_bp)
    hbs[ha - h0:hb - h0 + 1] = nanmed(Xs, 1, 30); hbn[ha - h0:hb - h0 + 1] = nanmed(Xn, 1, 30)
    t_lo = tau / 60.; t_hi = 24. * (db + 1)
    out = {}
    for Td, Th in grid:
        fd = l2a_daily_fire(dbs, dbn, Td); td = 24. * (np.arange(da, db + 1)[fd] + 1)
        up, dn = l2a_hot(hbs, hbn, Th); fh = run_fire(up, dn, 6)
        hh = np.arange(h0, h1 + 1); th = hh[fh & (hh >= ha)] + 1.
        cand = np.sort(np.r_[td, th]); cand = cand[(cand > t_lo) & (cand <= t_hi)]
        nat = nat_sets[(Td, Th)]
        cand = np.array([t for t in cand if t not in nat])
        out[(Td, Th)] = (True, float(cand[0] - t_lo)) if len(cand) else (False, np.nan)
    return out

D32_AMPS = (30., 60., 100.)
D32_DURS = (6, 12, 18, 24, 36, 48, 72)
D32_N = 300
D32_GRID = [(Td, Th) for Td in (15., 20., 30.) for Th in (40., 50., 75.)]

def d32(Q, key, n_per=D32_N):
    lib.register().require(key)
    L = L2a(Q)
    pre_end_h = (PRE_END_X - Q.t0) / pd.Timedelta(hours=1); slice_h = (SLICE0 - Q.t0) / pd.Timedelta(hours=1)
    first_q = Q.grid[np.flatnonzero(np.isfinite(Q.mid))[0]]; last_q = Q.last_quote
    yrs_pre = (PRE_END_X - first_q) / DAY / 365.25; yrs_s3 = (last_q + pd.Timedelta(minutes=1) - S3_0) / DAY / 365.25
    yrs_slice = (last_q + pd.Timedelta(minutes=1) - SLICE0) / DAY / 365.25
    res = dict(years=dict(pre=yrs_pre, S3=yrs_s3, slice=yrs_slice), first_quote=str(first_q), last_quote=str(last_q))
    # descriptive: the daily and hourly composite levels
    def q_(x):
        x = x[np.isfinite(x)]
        return dict(n=len(x), max_abs=float(np.abs(x).max()) if len(x) else None, p1=float(np.percentile(x, 1)) if len(x) else None,
                    p99=float(np.percentile(x, 99)) if len(x) else None)
    dpre = L.Q.day_t < PRE_END_X; hpre = L.Q.hour_t < PRE_END_X
    res['levels'] = dict(daily_bs_pre=q_(L.dbs[dpre]), daily_bn_pre=q_(L.dbn[dpre]), daily_bs_S3=q_(L.dbs[~dpre]), daily_bn_S3=q_(L.dbn[~dpre]),
                         hourly_bs_pre=q_(L.hbs[hpre]), hourly_bs_S3=q_(L.hbs[~hpre]))
    # false alarms per threshold pair
    nat_sets = {}; fa = {}
    for Td, Th in D32_GRID:
        t_all, td, th = L.alarm_times(Td, Th); nat_sets[(Td, Th)] = set(t_all.tolist())
        ep = episodes(t_all, 24.)
        def cnt(lo, hi): return [e for e in ep if lo < e[0] <= hi]
        e_pre = cnt(-1, pre_end_h); e_s3 = cnt(pre_end_h, 1e18); e_sl = cnt(slice_h, 1e18)
        fmt = lambda e: [str(Q.t0 + pd.Timedelta(hours=float(e[0]))), str(Q.t0 + pd.Timedelta(hours=float(e[1])))]
        fa[f'{Td:g}/{Th:g}'] = dict(Td=Td, Th=Th, episodes_pre=len(e_pre), per_year_pre=len(e_pre) / yrs_pre, episodes_S3=len(e_s3),
                                   per_year_S3=len(e_s3) / yrs_s3, episodes_slice=len(e_sl), daily_fires_pre=int((td <= pre_end_h).sum()),
                                   hourly_fires_pre=int((th <= pre_end_h).sum()), daily_fires_S3=int((td > pre_end_h).sum()),
                                   hourly_fires_S3=int((th > pre_end_h).sum()), list_pre=[fmt(e) for e in e_pre], list_S3=[fmt(e) for e in e_s3])
    res['false_alarms'] = fa
    # injections
    rng = np.random.default_rng(SEEDS['D3.2'])
    lo = 1440; first_min = int(np.flatnonzero(np.isfinite(Q.mid))[0]); lo = max(lo, first_min + 1440)
    hi_end = int(np.flatnonzero(np.isfinite(Q.mid))[-1]) + 1
    s3_min = int((S3_0 - Q.t0) / pd.Timedelta(minutes=1))
    rows = []
    for a in D32_AMPS:
        for sg in (1, -1):
            for D in D32_DURS:
                taus = rng.integers(lo, hi_end - D * 60 + 1, size=n_per)
                for tau in taus:
                    o = d32_inject(L, nat_sets, int(tau), D, sg * a, D32_GRID)
                    for (Td, Th), (det, dl) in o.items():
                        rows.append((sg * a, D, int(tau), int(tau) < s3_min, Td, Th, det, dl))
    R = pd.DataFrame(rows, columns=['amp', 'dur_h', 'tau', 'pre_s3', 'Td', 'Th', 'detected', 'delay_h'])
    res['n_injections'] = int(len(R) / len(D32_GRID))
    def table(Rs):
        g = Rs.groupby(['Td', 'Th', 'amp', 'dur_h'])
        T_ = g.agg(n=('detected', 'size'), det_rate=('detected', 'mean'), med_delay_h=('delay_h', 'median'), max_delay_h=('delay_h', 'max')).reset_index()
        return T_
    res['inj_all'] = table(R).to_dict('records'); res['inj_pre'] = table(R[R.pre_s3]).to_dict('records'); res['inj_S3'] = table(R[~R.pre_s3]).to_dict('records')
    def big(Rs, Td, Th):
        x = Rs[(Rs.Td == Td) & (Rs.Th == Th) & (Rs.amp.abs() >= 60) & (Rs.dur_h >= 12)]
        return dict(n=int(len(x)), detected=int(x.detected.sum()), rate=float(x.detected.mean()) if len(x) else None,
                    missed=x[~x.detected][['amp', 'dur_h', 'tau']].assign(start=lambda d: [str(Q.t0 + pd.Timedelta(minutes=int(t))) for t in d.tau]).drop(columns='tau').to_dict('records')[:50])
    res['big_detection'] = {f'{Td:g}/{Th:g}': dict(all=big(R, Td, Th), pre=big(R[R.pre_s3], Td, Th), S3=big(R[~R.pre_s3], Td, Th)) for Td, Th in D32_GRID}
    pr = fa['20/50']; bd = res['big_detection']['20/50']
    c1 = pr['per_year_pre'] <= .5; c2 = bd['all']['n'] > 0 and bd['all']['detected'] == bd['all']['n']
    res['decision'] = dict(false_alarms_per_year_pre=pr['per_year_pre'], cond_false_alarms=bool(c1), big_detection_rate=bd['all']['rate'],
                           cond_detection=bool(c2), met=bool(c1 and c2),
                           s3_false_alarms_per_year=pr['per_year_S3'], s3_ok=bool(pr['per_year_S3'] <= .5),
                           s3_placed_big_detection_rate=bd['S3']['rate'], s3_placed_ok=bool(bd['S3']['n'] == 0 or bd['S3']['detected'] == bd['S3']['n']))
    return res, R

# ====================================================================== D3.4 change detector on venue quality
def siegmund_arl(k, h):
    b = h + 1.166; x = 2 * k * b
    return (np.exp(x) - x - 1) / (2 * k * k)

def siegmund_h(k, arl0):
    lo, hi = 0., 1.
    while siegmund_arl(k, hi) < arl0: hi *= 2
    for _ in range(200):
        mid = (lo + hi) / 2
        if siegmund_arl(k, mid) < arl0: lo = mid
        else: hi = mid
    return (lo + hi) / 2

def brook_evans_arl(k, h, m=600):
    """ARL of the one-sided CUSUM C = max(0, C + Z - k), alarm at C >= h, Z ~ N(0, 1) iid, from C = 0: the Brook-Evans (1972) Markov
    chain with m states of width w = 2h / (2m - 1) (state j holds the values around j w; state 0 includes the atom at 0)"""
    from scipy.stats import norm
    w = 2 * h / (2 * m - 1); x = np.arange(m) * w
    up = (np.arange(m) + .5) * w; lo = (np.arange(m) - .5) * w
    A = norm.cdf(up[None, :] - x[:, None] + k); Bm = norm.cdf(lo[None, :] - x[:, None] + k); R = A - Bm
    R[:, 0] = norm.cdf(.5 * w - x + k)
    arl = np.linalg.solve(np.eye(m) - R, np.ones(m))
    return float(arl[0])

def cusum_h(k, arl0):
    lo, hi = 0., 1.
    while brook_evans_arl(k, hi) < arl0: hi *= 2
    for _ in range(60):
        mid = (lo + hi) / 2
        if brook_evans_arl(k, mid) < arl0: lo = mid
        else: hi = mid
    return (lo + hi) / 2

@njit(cache=False)
def det_step(det, st, v, prm):
    """one step of a detector on value v. det: 0 CUSUM up, 1 CUSUM two-sided, 2 e-CUSUM up, 3 e-CUSUM two-sided.
    st: state array (CUSUM: st[0]=C+, st[1]=C-; e-CUSUM: st[0:3]=L+ per delta, st[3:6]=L- per delta). prm: (k, h, ., ., .) or
    (d1, d2, d3, log c, log w). Returns 1 on an alarm (the state is reset), 0 otherwise; a NaN value holds the state."""
    if v != v: return 0
    if det == 0 or det == 1:
        k = prm[0]; h = prm[1]
        st[0] = max(0., st[0] + v - k)
        if det == 1: st[1] = max(0., st[1] - v - k)
        if st[0] >= h or (det == 1 and st[1] >= h):
            st[0] = 0.; st[1] = 0.; return 1
        return 0
    lc = prm[3]; lw = prm[4]
    for j in range(3):
        d = prm[j]; st[j] = max(st[j], 0.) + d * v - d * d / 2.
    m = max(st[0], max(st[1], st[2]))
    al = m + np.log(np.exp(st[0] - m) + np.exp(st[1] - m) + np.exp(st[2] - m)) + lw >= lc
    if det == 3:
        for j in range(3):
            d = prm[j]; st[3 + j] = max(st[3 + j], 0.) - d * v - d * d / 2.
        m = max(st[3], max(st[4], st[5]))
        if m + np.log(np.exp(st[3] - m) + np.exp(st[4] - m) + np.exp(st[5] - m)) + lw >= lc: al = True
    if al:
        for j in range(6): st[j] = 0.
        return 1
    return 0

@njit(cache=False)
def det_alarms(det, z, prm):
    st = np.zeros(6); out = np.zeros(len(z), np.int8)
    for t in range(len(z)): out[t] = det_step(det, st, z[t], prm)
    return out

@njit(cache=False)
def det_first(det, z, prm):
    st = np.zeros(6)
    for t in range(len(z)):
        if det_step(det, st, z[t], prm) == 1: return t
    return -1

@njit(cache=False)
def arl_boot(zs, zb, B, T, pblock, seed, dets, streams, P):
    """stationary bootstrap of the calm hours (joint indices); for each detector d (dets[d], on stream streams[d], params P[d]) the alarm
    counts per path (restart after each alarm) and the first alarm hour"""
    np.random.seed(seed)
    n = len(zs); nd = len(dets)
    cnt = np.zeros((B, nd), np.int64); first = np.full((B, nd), -1, np.int64)
    for b in range(B):
        st = np.zeros((nd, 6)); i = np.random.randint(0, n)
        for t in range(T):
            if t > 0:
                if np.random.random() < pblock: i = np.random.randint(0, n)
                else: i = (i + 1) % n
            for d in range(nd):
                v = zs[i] if streams[d] == 0 else zb[i]
                if det_step(dets[d], st[d], v, P[d]) == 1:
                    cnt[b, d] += 1
                    if first[b, d] < 0: first[b, d] = t
    return cnt, first

@njit(cache=False)
def iid_arl(B, T, seed, det, prm, shift):
    """implementation check (outcome-free): alarm counts of one detector on iid N(shift, 1) paths with restart, and the first alarm hour"""
    np.random.seed(seed)
    cnt = 0; firsts = np.full(B, -1, np.int64)
    for b in range(B):
        st = np.zeros(6)
        for t in range(T):
            if det_step(det, st, np.random.standard_normal() + shift, prm) == 1:
                cnt += 1
                if firsts[b] < 0: firsts[b] = t
    return cnt, firsts

def d34_validate(D, B=2000, seed=20261520):
    """outcome-free check of the designs on iid N(0, 1): the CUSUM thresholds (Brook-Evans) give ARL0 close to the design; the e-CUSUM
    gives ARL0 >= c; and the zero-state delay at the planted shift (first alarm on N(delta, 1) paths) beside Siegmund's delay formula"""
    out = {}
    for j, nm in enumerate(D34_NAMES):
        det, strm, prm = D['P'][nm]
        cnt, f = iid_arl(B, int(HOURS_YEAR), seed + j, det, prm, 0.)
        arl = B * HOURS_YEAR / cnt if cnt else np.inf
        dl = D['delta_spread'] if strm == 0 else D['delta_basis']
        _, f1 = iid_arl(400, 2000, seed + 10 + j, det, prm, dl)
        out[nm] = dict(arl0_years_iid=arl / HOURS_YEAR, alarms=int(cnt), median_delay_h_at_delta=float(np.median(np.where(f1 >= 0, f1 + 1., np.inf))))
    k = D['k_spread']; h = D['h_spread']; b = h + 1.166; dlt = D['delta_spread'] - k   # drift after the change: delta - k
    out['siegmund_delay_spread_h'] = (np.exp(-2 * dlt * b) + 2 * dlt * b - 1) / (2 * dlt * dlt)
    k = D['k_basis']; h = D['h_basis']; b = h + 1.166; dlt = D['delta_basis'] - k
    out['siegmund_delay_basis_h'] = (np.exp(-2 * dlt * b) + 2 * dlt * b - 1) / (2 * dlt * dlt)
    return out

def trailing_median(x, w=168, need=84):
    return pd.Series(x).shift(1).rolling(w, min_periods=need).median().values

def baseline_window(xp, h_from, h_to, w=168, need=84):
    """trailing medians at hours h_from..h_to of the (planted) series xp"""
    from numpy.lib.stride_tricks import sliding_window_view
    seg = xp[h_from - w:h_to]
    W = sliding_window_view(seg, w)[:h_to - h_from + 1]
    return nanmed(W.copy(), 1, need)

class Hourly:
    def __init__(self, Q):
        self.Q = Q; nh = Q.nhour
        with np.errstate(divide='ignore', invalid='ignore'):
            lhs = np.log(np.maximum(Q.hs, 1e-7))
        lhs[~np.isfinite(Q.hs)] = np.nan
        self.x = nanmean(lhs.reshape(nh, 60), 1, 30)
        self.y = nanmed(Q.g_bs.reshape(nh, 60), 1, 30)
        self.sp = nanmed(Q.spread_bp.reshape(nh, 60), 1, 30)
        self.mx = trailing_median(self.x); self.my = trailing_median(self.y)
        self.ex = self.x - self.mx; self.ey = self.y - self.my
        # L1 conditions (calm definition)
        stale = Q.stale.reshape(nh, 60); gb = Q.g_bs.reshape(nh, 60)
        with np.errstate(invalid='ignore'):
            l1a = ((stale >= 15) & (np.abs(gb) >= 40)).any(1)
        L = L2a(Q); up, dn = l2a_hot(L.hbs, L.hbn, 50.); l1b = up | dn
        hot = np.nan_to_num(self.sp, nan=0.) > 25
        run3 = run_fire(hot, np.zeros_like(hot), 3); l1c = np.zeros(nh, bool)
        for h in np.flatnonzero(run3): l1c[max(0, h - 2):h + 1] = True
        l1 = l1a | l1b | l1c
        near = np.convolve(l1.astype(np.int64), np.ones(49, np.int64), 'same') > 0          # within 24 h before or after
        self.l1 = dict(l1a=int(l1a.sum()), l1b=int(l1b.sum()), l1c=int(l1c.sum()))
        self.calm = np.isfinite(self.ex) & np.isfinite(self.ey) & ~near
        ht = Q.hour_t
        self.pre = np.asarray(ht < PRE_END_X); self.fit = np.asarray(ht < FIT_END_X); self.s3 = np.asarray(ht >= S3_0)
        self.s_x = float(np.std(self.ex[self.calm & self.fit], ddof=1)); self.s_y = float(np.std(self.ey[self.calm & self.fit], ddof=1))
        self.zx = self.ex / self.s_x; self.zy = self.ey / self.s_y

def d34_design(H):
    from scipy.stats import norm
    dx = math.log(2.) / H.s_x; dy = 20. / H.s_y                                # the planted changes in SD units
    cap_x = float(norm.isf(2. / HOURS_YEAR)); cap_y = float(norm.isf(2. / (2 * HOURS_YEAR)))   # largest k with a 1-year design (D-D3-3)
    kx, ky = min(dx / 2, cap_x), min(dy / 2, cap_y)
    ex_, ey_ = 2 * kx, 2 * ky                                                  # the design shift (= the planted one unless capped)
    hx = cusum_h(kx, HOURS_YEAR); hy = cusum_h(ky, 2 * HOURS_YEAR)             # exact Gaussian design (Brook-Evans); Siegmund beside
    lw = math.log(1 / 3.)
    P = dict(cusum_spread=(0, 0, np.array([kx, hx, 0., 0., 0.])), cusum_basis=(1, 1, np.array([ky, hy, 0., 0., 0.])),
             ecusum_spread=(2, 0, np.array([ex_ / 2, ex_, 2 * ex_, math.log(HOURS_YEAR), lw])),
             ecusum_basis=(3, 1, np.array([ey_ / 2, ey_, 2 * ey_, math.log(2 * HOURS_YEAR), lw])))
    return dict(delta_spread=dx, delta_basis=dy, k_cap_spread=cap_x, k_cap_basis=cap_y, capped_spread=bool(dx / 2 > cap_x), capped_basis=bool(dy / 2 > cap_y),
                design_shift_spread=ex_, design_shift_basis=ey_, k_spread=kx, h_spread=hx, k_basis=ky, h_basis=hy,
                brook_evans_arl_spread=brook_evans_arl(kx, hx), brook_evans_arl_basis_side=brook_evans_arl(ky, hy),
                siegmund_h_spread=siegmund_h(kx, HOURS_YEAR), siegmund_h_basis_side=siegmund_h(ky, 2 * HOURS_YEAR),
                siegmund_arl_at_h_spread=siegmund_arl(kx, hx), siegmund_arl_at_h_basis_side=siegmund_arl(ky, hy), P=P)

D34_NAMES = ('cusum_spread', 'cusum_basis', 'ecusum_spread', 'ecusum_basis')

def d34_arl(H, D, mask, B, T, seed):
    zs = np.ascontiguousarray(H.zx[mask]); zb = np.ascontiguousarray(H.zy[mask])
    blk = max(LS.politis_white(zs), LS.politis_white(zb), 240.)
    dets = np.array([D['P'][n][0] for n in D34_NAMES], np.int64); strm = np.array([D['P'][n][1] for n in D34_NAMES], np.int64)
    Pm = np.vstack([D['P'][n][2] for n in D34_NAMES])
    cnt, first = arl_boot(zs, zb, B, T, 1. / blk, seed, dets, strm, Pm)
    out = dict(n_calm_hours=int(len(zs)), mean_block_h=blk, B=B, T=T)
    for j, n in enumerate(D34_NAMES):
        tot = int(cnt[:, j].sum()); arl_h = B * T / tot if tot else np.inf
        out[n] = dict(alarms=tot, arl0_hours=arl_h, arl0_years=arl_h / HOURS_YEAR, p_alarm_within_1y=float((first[:, j] >= 0).mean()),
                      median_first_alarm_h=float(np.median(np.where(first[:, j] >= 0, first[:, j], np.inf))))
    return out

D34_N_PLANT = 1000
D34_HZ = 336

def d34_plants(H, D, seed, n=D34_N_PLANT, hz=D34_HZ):
    """planted changes on the real hourly series; zero-state detectors from the planted hour"""
    rng = np.random.default_rng(seed); nh = len(H.x)
    ok = np.flatnonzero(np.isfinite(H.mx) & np.isfinite(H.my)); lo = max(int(ok[0]), 168); hi = nh - hz
    rows = []
    kinds = (('spread_x2', 0), ('basis_+20', 1), ('basis_-20', -1))
    for kind, sg in kinds:
        taus = rng.integers(lo, hi, size=n)
        for tau in taus:
            tau = int(tau)
            if kind == 'spread_x2':
                xp = H.x.copy(); xp[tau:tau + hz] = xp[tau:tau + hz] + math.log(2.)
                m = baseline_window(xp, tau, tau + hz - 1); zp = (xp[tau:tau + hz] - m) / H.s_x
                z0 = H.zx[tau:tau + hz]; names = ('cusum_spread', 'ecusum_spread')
                spp = H.sp.copy(); spp[tau:tau + hz] *= 2.
            else:
                yp = H.y.copy(); yp[tau:tau + hz] = ((1 + yp[tau:tau + hz] * 1e-4) * (1 + sg * .002) - 1) * 1e4
                m = baseline_window(yp, tau, tau + hz - 1); zp = (yp[tau:tau + hz] - m) / H.s_y
                z0 = H.zy[tau:tau + hz]; names = ('cusum_basis', 'ecusum_basis'); spp = None
            rec = dict(kind=kind, tau=tau, pre_s3=bool(H.pre[tau]))
            for nm in names:
                det, _, prm = D['P'][nm]
                f1 = det_first(det, np.ascontiguousarray(zp), prm); f0 = det_first(det, np.ascontiguousarray(z0), prm)
                conf = f0 >= 0 and (f1 < 0 or f0 <= f1)
                rec[nm.split('_')[0]] = dict(delay_h=(f1 + 1.) if f1 >= 0 else np.inf, confounded=bool(conf))
            if spp is not None:                                            # the fixed-threshold alert (L1c), descriptive
                def first3(s):
                    hot = np.nan_to_num(s, nan=0.) > 25
                    c = 0
                    for t in range(len(hot)):
                        c = c + 1 if hot[t] else 0
                        if c >= 3: return t
                    return -1
                f1 = first3(spp[tau - 2:tau + hz]) - 2; f0 = first3(H.sp[tau - 2:tau + hz]) - 2
                f1 = f1 if f1 >= 0 else -1; f0 = f0 if f0 >= 0 else -1
                conf = f0 >= 0 and (f1 < 0 or f0 <= f1)
                rec['fixed_l1c'] = dict(delay_h=(f1 + 1.) if f1 >= 0 else np.inf, confounded=bool(conf))
            rows.append(rec)
    return rows

def plant_summary(rows, kind, det, sel=None):
    xs = [r for r in rows if r['kind'] == kind and det in r and (sel is None or r['pre_s3'] == sel)]
    use = [r[det]['delay_h'] for r in xs if not r[det]['confounded']]
    d = np.array(use, float)
    return dict(n=len(xs), n_confounded=len(xs) - len(use), median_delay_h=float(np.median(d)) if len(d) else None,
                share_within_24h=float((d <= 24).mean()) if len(d) else None, share_within_72h=float((d <= 72).mean()) if len(d) else None,
                share_detected_14d=float(np.isfinite(d).mean()) if len(d) else None,
                p90_delay_h=float(np.sort(d)[int(math.ceil(.9 * len(d))) - 1]) if len(d) else None)

def d34_history(H, D):
    Q = H.Q; out = {}
    pre_end_h = (PRE_END_X - Q.t0) / pd.Timedelta(hours=1); slice_h = (SLICE0 - Q.t0) / pd.Timedelta(hours=1)
    yrs_pre = float(H.pre[np.isfinite(H.zx)].sum()) / HOURS_YEAR; yrs_s3 = float(H.s3[np.isfinite(H.zx)].sum()) / HOURS_YEAR
    for nm in D34_NAMES:
        det, strm, prm = D['P'][nm]; z = H.zx if strm == 0 else H.zy
        al = det_alarms(det, np.ascontiguousarray(z), prm); t = np.flatnonzero(al) + 1.
        sgn = np.sign(z[np.flatnonzero(al)])
        ep = episodes(t, 24.)
        fmt = lambda e: [str(Q.t0 + pd.Timedelta(hours=float(e[0]))), str(Q.t0 + pd.Timedelta(hours=float(e[1])))]
        e_pre = [e for e in ep if e[0] <= pre_end_h]; e_s3 = [e for e in ep if e[0] > pre_end_h]; e_sl = [e for e in ep if e[0] > slice_h]
        out[nm] = dict(alarms_pre=int((t <= pre_end_h).sum()), alarms_S3=int((t > pre_end_h).sum()), episodes_pre=len(e_pre), episodes_S3=len(e_s3),
                       episodes_slice=len(e_sl), alarms_per_year_pre=float((t <= pre_end_h).sum()) / yrs_pre if yrs_pre else None,
                       alarms_per_year_S3=float((t > pre_end_h).sum()) / yrs_s3 if yrs_s3 else None,
                       up_alarms=int((sgn > 0).sum()), down_alarms=int((sgn < 0).sum()),
                       list_pre=[fmt(e) for e in e_pre], list_S3=[fmt(e) for e in e_s3])
    hot = np.nan_to_num(H.sp, nan=0.) > 25; f = run_fire(hot, np.zeros_like(hot), 3); t = np.flatnonzero(f) + 1.
    ep = episodes(t, 24.)
    out['fixed_l1c'] = dict(episodes_pre=len([e for e in ep if e[0] <= pre_end_h]), episodes_S3=len([e for e in ep if e[0] > pre_end_h]),
                            list_S3=[[str(Q.t0 + pd.Timedelta(hours=float(e[0])))] for e in ep if e[0] > pre_end_h])
    out['years'] = dict(pre=yrs_pre, S3=yrs_s3)
    return out

def d34(Q, keys, B=5000):
    for k in keys.values(): lib.register().require(k)
    H = Hourly(Q); D = d34_design(H)
    res = dict(scale_spread=H.s_x, scale_basis=H.s_y, l1_hours=H.l1, calm_hours=dict(pre=int((H.calm & H.pre).sum()), fit=int((H.calm & H.fit).sum()),
               S3=int((H.calm & H.s3).sum())), design={k: v for k, v in D.items() if k != 'P'})
    res['implementation_check_iid'] = d34_validate(D)
    res['arl_pre'] = d34_arl(H, D, H.calm & H.pre, B, int(HOURS_YEAR), SEEDS['D3.4'])
    res['arl_S3'] = d34_arl(H, D, H.calm & H.s3, B, int(HOURS_YEAR), SEEDS['D3.4'] + 1)
    rows = d34_plants(H, D, SEEDS['D3.4'] + 2)
    PS = {}
    for kind in ('spread_x2', 'basis_+20', 'basis_-20'):
        for det in ('cusum', 'ecusum', 'fixed_l1c'):
            if det == 'fixed_l1c' and kind != 'spread_x2': continue
            PS[f'{kind}/{det}'] = dict(all=plant_summary(rows, kind, det), pre=plant_summary(rows, kind, det, True), S3=plant_summary(rows, kind, det, False))
    res['plants'] = PS
    res['history'] = d34_history(H, D)
    dec = {}
    for arm in ('cusum', 'ecusum'):
        a_s = res['arl_pre'][f'{arm}_spread']['arl0_years']; a_b = res['arl_pre'][f'{arm}_basis']['arl0_years']
        md = PS[f'spread_x2/{arm}']['all']['median_delay_h']
        c1 = .7 <= a_s <= 1.5; c2 = .7 <= a_b <= 1.5; c3 = md is not None and md <= 24
        s_s = res['arl_S3'][f'{arm}_spread']['arl0_years']; s_b = res['arl_S3'][f'{arm}_basis']['arl0_years']
        md3 = PS[f'spread_x2/{arm}']['S3']['median_delay_h']
        dec[arm] = dict(arl0_spread_years=a_s, arl0_basis_years=a_b, median_delay_spread_h=md, cond_arl_spread=bool(c1), cond_arl_basis=bool(c2),
                        cond_delay=bool(c3), met=bool(c1 and c2 and c3),
                        s3_arl0_spread_years=s_s, s3_arl0_basis_years=s_b, s3_median_delay_spread_h=md3,
                        s3_ok=bool(.7 <= s_s <= 1.5 and .7 <= s_b <= 1.5 and md3 is not None and md3 <= 24))
    res['decision'] = dec
    return res, rows

# ====================================================================== D3.1 venue cap and sweep rule
D31_P = (.005, .01, .02, .05)
D31_LGD = (.5, 1.)
D31_FREQ = ('monthly', 'quarterly')
D31_DELAY = (1, 3)
D31_PATHS = (('85+25', 85., 25.), ('1000+50', 1000., 50.))

def d31_path(capital, monthly, key, start='2014-01-01', end='2025-12-08'):
    import lib_engine as LE
    deps = LE.monthly_deposits(start, monthly)
    r = LE.run('cex0', X=dict(dep=LE.deposit_bars(deps)), capital=capital, start=start, key=key, short=0., no_rf=True)
    d = r['days']; d = d[(d.index >= lib.T(start)) & (d.index <= lib.T(end))]
    P = LE.engine_close(end).reindex(d.index)
    contrib = pd.Series(capital, index=d.index)
    for ts, x in deps:
        contrib[contrib.index >= pd.Timestamp(ts).normalize()] += x
    df = pd.DataFrame(dict(value=d.value, cash=d.cash, btc=d.btc, P=P, contrib=contrib))
    chk = float(np.nanmax(np.abs(df.cash + df.btc * df.P - df.value) / df.value))
    return df, chk

def check_days(idx, freq):
    m = idx.month.values; last = np.r_[m[1:] != m[:-1], False]                  # the window's own last day is not a month end
    if freq == 'quarterly': last &= np.isin(m, (3, 6, 9, 12))
    return last

def sweep_replay(df, p, lgd, freq, delay, fee_btc=FEE_BTC):
    idx = df.index; P = df.P.values; cash = df.cash.values; btc = df.btc.values; K = df.contrib.values; n = len(df)
    chk = check_days(idx, freq); bstar = fee_btc / (p * lgd); rate = p * lgd / 365.25
    S = 0.; lots = []; closed = []
    el = 0.; f_sw = 0.; f_rd = 0.; dcost = 0.
    yrs = idx.year.values; sweeps_y = {}; red_y = {}
    naive_below = 0; n_alert_below = 0; off_max = 0.
    for i in range(n):
        if S > 0:                                                            # loss avoided for the BTC held off the venue during day i
            el += S * P[i] * rate
            for L_ in lots: L_['el'] += L_['x'] * P[i] * rate
        if S > 0 and btc[i] < S - 1e-12:                                     # the core sold BTC that is off the venue: re-deposit all of S
            Dd = S - btc[i]; j = min(i + delay, n - 1); dc = Dd * (P[i] - P[j]); f = fee_btc * P[i]
            for L_ in lots:
                sh = L_['x'] / S; L_['cost'] += sh * (f + dc); L_['end'] = i; closed.append(L_)
            lots = []; S = 0.; f_rd += f; dcost += dc; red_y[yrs[i]] = red_y.get(yrs[i], 0) + 1
        if chk[i]:
            W_on = cash[i] + (btc[i] - S) * P[i]; E = W_on - K[i]
            x = min(max(E, 0.) / P[i], max(btc[i] - S, 0.))
            if E / P[i] > bstar and not x > bstar: naive_below += 1          # an E-only rule would alert below break-even here
            if x > bstar:
                if not x * P[i] > fee_btc * P[i] / (p * lgd): n_alert_below += 1      # the alert checked again in USD (fee / (p (1 - R)))
                S += x; f = fee_btc * P[i]; f_sw += f; lots.append(dict(x=x, start=i, el=0., cost=f, end=None))
                sweeps_y[yrs[i]] = sweeps_y.get(yrs[i], 0) + 1
        off_max = max(off_max, S * P[i])
    ev = el - f_sw - f_rd - dcost
    years = sorted(set(yrs.tolist()))
    act = {y: sweeps_y.get(y, 0) + red_y.get(y, 0) for y in years}
    exp_below = sum(1 for L_ in closed if L_['el'] < L_['cost'])
    return dict(n_sweeps=sum(sweeps_y.values()), n_redeposits=sum(red_y.values()), max_actions_year=max(act.values()), max_sweeps_year=max([sweeps_y.get(y, 0) for y in years]),
                mean_actions_year=sum(act.values()) / (n / 365.25), actions_by_year={int(y): int(v) for y, v in act.items()},
                loss_avoided=el, fees_sweep=f_sw, fees_redeposit=f_rd, delay_cost=dcost, ev=ev, ev_ex_delay=el - f_sw - f_rd,
                alerts_below_breakeven=n_alert_below, naive_e_only_below=naive_below, closed_lots=len(closed), closed_lots_below_ex_post=exp_below,
                censored_lots=len(lots), off_venue_end_usd=S * P[-1], off_venue_max_usd=off_max,
                cond_never_below=n_alert_below == 0, cond_actions=max(act.values()) <= 4, cond_ev=ev > 0)

def d31(key):
    lib.register().require(key)
    res = dict(paths={}, cells=[])
    dfs = {}
    for nm, cap, mo in D31_PATHS:
        df, chk = d31_path(cap, mo, key); dfs[nm] = df
        res['paths'][nm] = dict(days=len(df), first=str(df.index[0].date()), last=str(df.index[-1].date()), value_identity_max_rel=chk,
                                terminal_value=float(df.value.iloc[-1]), contributions=float(df.contrib.iloc[-1]))
    p_ref = float(dfs['85+25'].P.iloc[-1]); res['price_ref'] = dict(date=str(dfs['85+25'].index[-1].date()), close=p_ref)
    res['bstar'] = [dict(p=p, lgd=l, bstar_btc=FEE_BTC / (p * l), bstar_usd_ref=FEE_BTC * p_ref / (p * l), fee_usd_ref=FEE_BTC * p_ref,
                         el_year_85=85 * p * l, el_year_250=250 * p * l, el_year_1000=1000 * p * l) for p in D31_P for l in D31_LGD]
    for p in D31_P:
        for l in D31_LGD:
            for fq in D31_FREQ:
                for dl in D31_DELAY:
                    c = dict(p=p, lgd=l, freq=fq, delay=dl, paths={})
                    for nm in dfs: c['paths'][nm] = sweep_replay(dfs[nm], p, l, fq, dl)
                    c['met'] = all(v['cond_never_below'] and v['cond_actions'] and v['cond_ev'] for v in c['paths'].values())
                    res['cells'].append(c)
    res['n_cells_met'] = sum(c['met'] for c in res['cells']); res['n_cells'] = len(res['cells'])
    return res

# ====================================================================== D3.3 venue diversification at size
D33_P = (.01, .02, .05)
D33_LGD = (.5, 1.)
D33_FEES = (('0.10%', 'cex10'), ('0.26%', 'v26'))
D33_B = 5000; D33_T = 3650; D33_K = 20

def d33_inputs():
    import lib_engine as LE
    LE.EX['v26'] = dict(fm=.0026, ft=.0026, slip=.0002)
    B = LE.inputs()
    T26 = LE.W7.Y6.replay(B['P'], 'v26')
    return dict(I=B['I'], P=B['P'], trips=dict(B['trips'], v26=T26))

def d33_runs(key, inp, start, end='2025-12-08'):
    import lib_engine as LE
    cex = dict(minabs=10., minbtc=.00026); v2 = dict(minabs=0., minbtc=.00006)
    spec = {}
    for cap in (85., 1000.):
        spec[('S', cap)] = ('cex0', cap, cex); spec[('A', cap)] = ('cex0', cap / 2, cex)
        for fl, ex in D33_FEES: spec[('B' + fl, cap)] = (ex, cap / 2, v2)
    spec[('Sfixed', 1000.)] = ('cex0', 1000., dict(minabs=10., minbtc=0.))
    out = {}
    for k, (ex, c, X) in spec.items():
        r = LE.run(ex, X=dict(X), capital=c, start=start, key=key, short=0., no_rf=True, inp=inp)
        v = r['days'].value; v = v[(v.index >= lib.T(start)) & (v.index <= lib.T(end))]
        out[k] = v
    return out

def poisson_inv(U, mu):
    N = np.zeros(U.shape, np.int64); pk = np.exp(-mu); cdf = pk
    for k in range(1, 30):
        N += (U > cdf); pk = pk * mu / k; cdf = cdf + pk
    return N

def d33_boot(V, cap, seed, fee_transfer_usd):
    """V: dict of daily values for this capital (keys S, A, B0.10%, B0.26% [, Sfixed]); returns per-cell metrics"""
    keys = [k for k in V]
    Rdf = pd.DataFrame({k: V[k] for k in keys}).pct_change().dropna(how='any')
    R = Rdf.values.T.copy()                                                    # (series, T_src), common days
    rs = R[keys.index('S')]; blk = max(10., LS.politis_white(rs))
    rng = np.random.default_rng(seed); Tsrc = R.shape[1]
    lg = np.log1p(R)
    G = np.empty((len(keys), D33_B))
    pb = 1. / blk; ch = 250
    for b0 in range(0, D33_B, ch):
        nb = min(ch, D33_B - b0)
        idx = np.empty((nb, D33_T), np.int64); idx[:, 0] = rng.integers(0, Tsrc, nb)
        new = rng.random((nb, D33_T)) < pb; jump = rng.integers(0, Tsrc, (nb, D33_T))
        for t in range(1, D33_T): idx[:, t] = np.where(new[:, t], jump[:, t], (idx[:, t - 1] + 1) % Tsrc)
        for j in range(len(keys)): G[j, b0:b0 + nb] = np.exp(lg[j][idx].sum(1))
    UA = rng.random((D33_B, D33_K)); UB = rng.random((D33_B, D33_K))
    W0 = cap; g = {k: G[keys.index(k)] for k in keys}
    def met(TW):
        TW = np.sort(TW.ravel()); k = int(math.ceil(.05 * len(TW)))
        med = float(np.median(TW))
        return dict(median=med, cvar5=float(TW[:k].mean()), p_loss50=float((TW < .5 * W0).mean()), cagr_median=(med / W0) ** .1 - 1 if med > 0 else -1.)
    out = dict(mean_block=blk, T_src=Tsrc, first_day=str(Rdf.index[0].date()), last_day=str(Rdf.index[-1].date()), no_failure={}, cells=[])
    out['no_failure']['S'] = dict(cagr_median=float(np.median(g['S']) ** .1 - 1))
    for fl, _ in D33_FEES:
        sp = .5 * g['A'] + .5 * g['B' + fl]
        out['no_failure']['split' + fl] = dict(cagr_median=float(np.median(sp) ** .1 - 1))
    for p in D33_P:
        NA = poisson_inv(UA, 10 * p); NB = poisson_inv(UB, 10 * p)
        for l in D33_LGD:
            fA = (1 - l) ** NA; fB = (1 - l) ** NB
            single = met(W0 * g['S'][:, None] * fA)
            row = dict(p=p, lgd=l, single=single, split={})
            if 'Sfixed' in g: row['single_fixed'] = met(W0 * g['Sfixed'][:, None] * fA)
            for fl, _ in D33_FEES:
                TWs = W0 / 2 * g['A'][:, None] * fA + W0 / 2 * g['B' + fl][:, None] * fB
                TWt = W0 / 2 * g['A'][:, None] * fA + (W0 / 2 - fee_transfer_usd) * g['B' + fl][:, None] * fB
                ms = met(TWs); mt = met(TWt)
                def verdict(m_sp, m_si):
                    if m_si['cvar5'] > 0: imp = m_sp['cvar5'] / m_si['cvar5'] - 1
                    else: imp = np.inf if m_sp['cvar5'] > 0 else np.nan
                    cost = m_si['cagr_median'] - m_sp['cagr_median']
                    pays = bool(np.isfinite(imp) and imp >= .10 or (imp == np.inf)) and cost <= .005
                    return dict(cvar_improvement=imp, cagr_cost=cost, pays=bool(pays))
                v = verdict(ms, single); vt = verdict(mt, single)
                row['split'][fl] = dict(metrics=ms, **v, with_transfer=dict(metrics=mt, **vt))
                if 'Sfixed' in g: row['split'][fl]['vs_single_fixed'] = verdict(ms, row['single_fixed'])
            out['cells'].append(row)
    return out

def d33(key):
    lib.register().require(key)
    import lib_engine as LE
    inp = d33_inputs()
    res = dict(starts={})
    p_ref = float(LE.engine_close('2025-12-08').iloc[-1]); fee_t = FEE_BTC * p_ref
    res['transfer_fee_usd'] = fee_t; res['price_ref'] = p_ref
    for si, start in enumerate(('2014-01-01', '2022-01-01')):
        V = d33_runs(key, inp, start)
        st = dict(historical={}, boot={})
        for cap in (85., 1000.):
            Vc = {k[0]: v for k, v in V.items() if k[1] == cap}
            def hcagr(v): v = v.dropna(); return (v.iloc[-1] / v.iloc[0]) ** (365.25 / ((v.index[-1] - v.index[0]) / DAY)) - 1
            hist = dict(single=hcagr(Vc['S']))
            for fl, _ in D33_FEES: hist['split' + fl] = hcagr(Vc['A'] + Vc['B' + fl])
            if 'Sfixed' in Vc: hist['single_fixed'] = hcagr(Vc['Sfixed'])
            st['historical'][f'{cap:g}'] = hist
            st['boot'][f'{cap:g}'] = d33_boot(Vc, cap, SEEDS['D3.3'] + 10 * si + (0 if cap < 500 else 1), fee_t)
        res['starts'][start] = st
    prim = res['starts']['2014-01-01']['boot']
    res['pays'] = [dict(capital=c, fee=fl, p=row['p'], lgd=row['lgd'], pays=row['split'][fl]['pays'],
                        cvar_improvement=row['split'][fl]['cvar_improvement'], cagr_cost=row['split'][fl]['cagr_cost'])
                   for c, B_ in prim.items() for row in B_['cells'] for fl, _ in D33_FEES]
    res['n_pays'] = sum(x['pays'] for x in res['pays']); res['n_rows'] = len(res['pays'])
    return res

# ====================================================================== registration and the run
ARMS = (('D3.1', 'deposits_custody_tax-H6', 'venue cap and sweep rule'),
        ('D3.2', 'venue_counterparty_risk-H1', 'slow solvency-signature alarm L2a'),
        ('D3.3', 'venue_counterparty_risk-H3', 'venue diversification at size'),
        ('D3.4-cusum', 'continuous_learning-H8', 'change detector on venue quality (CUSUM)'),
        ('D3.4-ecusum', 'continuous_learning-H8', 'change detector on venue quality (e-CUSUM)'))

def arm_config(arm, prereg):
    base = dict(batch=BATCH, arm=arm, prereg=prereg, seeds=SEEDS, fee_btc=FEE_BTC)
    if arm == 'D3.1': base.update(p=D31_P, lgd=D31_LGD, freq=D31_FREQ, delay=D31_DELAY, paths=D31_PATHS)
    if arm == 'D3.2': base.update(amps=D32_AMPS, durs=D32_DURS, n=D32_N, grid=D32_GRID)
    if arm == 'D3.3': base.update(p=D33_P, lgd=D33_LGD, fees=D33_FEES, B=D33_B, T=D33_T, K=D33_K)
    if arm.startswith('D3.4'): base.update(n_plant=D34_N_PLANT, horizon_h=D34_HZ, design_arl_h=HOURS_YEAR)
    return base

WINDOW = {'D3.1': ('2014-01-01', '2025-12-08'), 'D3.2': ('2024-09-30', '2026-12-09'), 'D3.3': ('2014-01-01', '2025-12-08'),
          'D3.4-cusum': ('2024-09-30', '2026-12-09'), 'D3.4-ecusum': ('2024-09-30', '2026-12-09')}

def register_all(prereg):
    REG = lib.register(); K = {}
    for arm, hyp, what in ARMS:
        K[arm] = REG.register('deterministic', f'{arm} {hyp}: {what} (batch D3)', arm_config(arm, prereg), WINDOW[arm], code_files(), kind='test')
    return K

def main():
    os.makedirs(OUTD, exist_ok=True); _LOG[0] = os.path.join(OUTD, 'run_log.txt')
    prereg = lib.check_prereg(); lib.check_snapshot(); t0 = time.time()
    log('D3 run start; PREREG', prereg[:16])
    K = register_all(prereg); log('registered', {k: v[:16] for k, v in K.items()})
    REG = lib.register()
    # money-path entries first (engine runs; no S3 day is read: every path is cut at 2025-12-08)
    A31 = d31(K['D3.1']); log('D3.1 done', round(time.time() - t0), 's')
    A33 = d33(K['D3.3']); log('D3.3 done', round(time.time() - t0), 's')
    REG.vault_open(BATCH); log('vault_open counted (D3.2 and D3.4 read S3 quotes, descriptive and kill-only)')
    Q = Quotes(); log('quotes aligned', Q.n, 'minutes')
    A32, R32 = d32(Q, K['D3.2']); log('D3.2 done', round(time.time() - t0), 's')
    R32.to_csv(os.path.join(OUTD, 'D3_2_injections.csv.gz'), index=False)
    A34, R34 = d34(Q, {k: K[k] for k in ('D3.4-cusum', 'D3.4-ecusum')}); log('D3.4 done', round(time.time() - t0), 's')
    pd.DataFrame([dict(kind=r['kind'], tau=r['tau'], pre_s3=r['pre_s3'], **{f'{d}_{f}': r[d][f] for d in ('cusum', 'ecusum', 'fixed_l1c') if d in r for f in ('delay_h', 'confounded')}) for r in R34]).to_csv(
        os.path.join(OUTD, 'D3_4_plants.csv.gz'), index=False)
    res = dict(prereg_sha256=prereg, keys=K, seeds=SEEDS, D31=A31, D32=A32, D33=A33, D34=A34, elapsed_s=time.time() - t0)
    # outcomes into the register (2.9)
    REG.update(K['D3.1'], 'ran', n=A31['n_cells']); REG.update(K['D3.1'], 'passed' if A31['n_cells_met'] else 'failed', n=A31['n_cells'],
               note=f"{A31['n_cells_met']} of {A31['n_cells']} (p, LGD, frequency, delay) cells meet the rule on both balance paths")
    d = A32['decision']
    REG.update(K['D3.2'], 'ran', n=A32['n_injections']); REG.update(K['D3.2'], 'passed' if d['met'] else 'failed', n=A32['n_injections'],
               note=f"pre-S3 false alarms {d['false_alarms_per_year_pre']:.2f}/yr; detection of >= 60 bp, >= 12 h injections {d['big_detection_rate']:.4f}; S3 false alarms {d['s3_false_alarms_per_year']:.2f}/yr")
    REG.update(K['D3.3'], 'ran', n=A33['n_rows']); REG.update(K['D3.3'], 'passed' if A33['n_pays'] else 'failed', n=A33['n_rows'],
               note=f"the split pays in {A33['n_pays']} of {A33['n_rows']} (capital, fee, p, LGD) rows")
    for arm in ('cusum', 'ecusum'):
        dd = A34['decision'][arm]; k = K[f'D3.4-{arm}']
        REG.update(k, 'ran', n=D34_N_PLANT * 3); REG.update(k, 'passed' if dd['met'] else 'failed', n=D34_N_PLANT * 3,
                   note=f"ARL0 spread {dd['arl0_spread_years']:.3f} y, basis {dd['arl0_basis_years']:.3f} y; median delay 2x spread {dd['median_delay_spread_h']} h")
    res['prereg_after'] = lib.check_prereg()
    json.dump(jsonable(res), open(os.path.join(OUTD, 'D3.json'), 'w'), indent=1)
    log('D3 done', round(time.time() - t0), 's')
    return res

if __name__ == '__main__':
    main()
