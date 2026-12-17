"""research_V0.11 batch B1 (PREREG.md section 4): crash model, price/vol and implied-vol layers.

Entries (family F-CRASH, 9 counted arms, ids as in out/power.csv): B1.1 crash_tail_model-H1 (B1.1-F3F4, B1.1-F4b), B1.2 crash_tail_model-H2
(B1.2-bottom, B1.2-top), B1.3 crash_tail_model-H8 (B1.3), B1.4 crash_tail_model-H5 (B1.4-drop3sd-E7, -E30, B1.4-oiflush-E7, -E30).
Seeds 20261216 + 11..14 (lib.seed_of(10 + i) for B1.i, the convention of B7). One process (the work is light).

Everything below was fixed before the registered run (PREREG 2.13: developed on synthetic series with a throw-away register, one run on
real data, results written once). Choices the PREREG text leaves open are listed here and again in RESULTS_B1.md (D-B1-*):

DATA. Traditional (FRED through lib.fred, US closes): NASDAQCOM, NIKKEI225, DCOILBRENTEU (Brent), SP500 (FRED's window: 2016-12-16 on),
  VIXCLS, VXNCLS, OVXCLS; NaN rows dropped; every traditional series is cut at 2025-12-08 before anything is computed (S3 is never read
  for them). Gold: FRED serves no free gold price series (GOLDAMGBD228NLBM answers 404), so gold is omitted (B1.2). Alts: Binance spot
  daily klines (lib.binance_klines, close of the UTC day) for ETH, LTC, XRP, BNB, ADA, BCH, LINK, TRX USDT, each from its own first
  kline, split into asset ids by the B10 rule (every split printed), cut at 2025-12-08; since fix round 1 the split is
  split_assets_b1 below, a corrected copy of lib.split_assets (D-B1-16). BTC: the engine daily close
  (lib.daily_close('engine'), 2.2) and the frozen crash registry out/crash_registry.csv (SHA-256 checked against out/crash_registry.sha256
  and recomputed with lib.crash_registry(), must be identical); the BTC sigma-hat of 2.5 = lib.sigma_hat (EWMA before the switch date
  2017-12-31, har5_cal_bc from it on). Deribit DVOL daily candles (lib.deribit_dvol('1D'), value of day d = the candle opened at d 00:00,
  closed at d+1 00:00); Binance BVOL index ticks: the daily files lib.bvol downloads (data.binance.vision BVOLIndex), read one file at a
  time with lib's zip parser (the whole tick history is ~77 million rows, too large to concatenate in memory), value of day d = the last
  tick stamped on day d; BVOL only to 2025-12-08 (reported, no pass). Binance BTCUSDT 5-minute metrics (lib.metrics(), sum_open_interest in coin units) and Bitstamp minute closes
  (lib.minutes) for the open-interest flush.
ROWS. Crypto series count calendar days as rows; trading-day series (NASDAQ, Nikkei, Brent, SP500) use the calendar-equivalent row counts
  of 2.7 (x 5/7): horizons 7 -> 5 and 30 -> 21 rows (the registry rule), trailing year 365 / 252 rows (min 255 / 176), and for the
  flags: 1-year return 365 / 252 rows, trailing 2 years 730 / 504 rows, "20 consecutive days" 20 / 14 rows, the 60-day SD 60 / 43 rows.
  Events of every asset come from lib.crash_events with these rows (BTC: the frozen registry). All label closure is done in rows: lib's
  fits (wf_base_rate, wf_platt) and lib.closed_pairs are given a row clock (row i -> 1800-01-01 + i days), so a pair at row o with H
  rows is usable at row r iff o + H <= r, exactly the event's own row arithmetic (BTC rows are calendar days, so this is 2.3 as written).
LAYER 0 (2.7). E-events (E7, E30 and the mirror M30): the expanding base rate of the asset's own event (lib wf_base_rate, label-closed)
  x (sigma-hat_t / sigma_t), sigma_t = the registry's trailing-year SD; sigma-hat = EWMA (lambda 0.94) for every non-BTC asset and
  lib.sigma_hat for BTC. Defined from the origin at which at least 365 / 252 label-closed origins with a defined event exist; clipped to
  [0.001, 0.999] (a numerical floor so that log scores exist; the number of clipped origins is printed). F-events (BTC F7, F30; B1.3):
  filtered historical simulation: residual z_s = r_s / sigma-hat_{s-1} (daily log return of the engine close over the sigma-hat in force
  on day s); at each monthly refit (first day of each month) the pool is every z_s usable then (lib.closed_pairs with origin s-1, H = 1),
  20,000 paths of H iid draws from the pool (seed of the entry), M = min_j cumsum; P_t = share of paths with M <= log(1 + thr) /
  sigma-hat_t (flat 1-day sigma-hat over the horizon); a pool needs 365 residuals.
FLAGS (2.7; lagged one row; 0 where the input does not exist; never active before the input has 365 calendar days of history).
  F3 run-up: 1-year log return > its expanding 90th percentile (inclusive of the current value). F4 calm compression: EWMA sigma-hat <=
  the 10th percentile of its trailing 2 years (rolling, at least 365 / 252 rows) on each of the last 20 / 14 rows. F4b vol-of-vol: the
  60 / 43-row SD of log EWMA sigma-hat > its expanding 90th percentile. F4, F4b use the EWMA sigma-hat for every asset, BTC included.
  VRP (B1.2) = IV / 100 - sigma-hat x sqrt(A), A = 252 for the traditional pairs (EWMA sigma-hat of the underlying) and 365 for BTC
  (lib.sigma_hat; DVOL, BVOL); the IV series is aligned to the underlying's dates by the last value on or before the date (at most 5
  rows old); bottom = VRP < its expanding 10th percentile, top = VRP > its expanding 90th percentile. Model: logit P = logit P0 + 0.4 x
  (number of active flags), beta fixed (B1.1-F3F4: F3 + F4; B1.1-F4b: F4b alone).
SCORING. Non-overlapping H-row blocks (E30: 30 / 21 rows): in each sample the blocks start at its first scored origin; an origin is scored
  in a window [a, b] iff it is >= a, its outcome closes on or before b (the date of row t + H; 2.3 rule 1, exact for trading days; BTC
  windows also go through lib.scored) and Layer 0 and the event exist. Delta log score = log score(arm) - log score(Layer 0) per block
  (lib_stats.log_score). Date clusters (2.8: episodes within 30 days and co-crashes across assets count once): every observation sits
  in the 30-day calendar bin of its origin (bins shared by all assets); the bins of observations whose events fall in one
  lib_stats.date_clusters group (gap 30 days, over the sample's event observations) are merged; a cluster = a merged set of bins.
  Inference: lib_stats.cluster_boot (5,000 draws, entry seed); two-sided percentile p = 2 min(P*(v <= null), P*(v >= null)) with the
  (1 + count) / (B + 1) convention; "CI excludes the null" <=> p < alpha.
FAMILY TESTS. Holm over the batch's pooled tests: the 8 arms of B1.1, B1.2 and B1.4 (the power table's 'Holm 8', the stricter reading;
  the 6 pooled traditional ones, without the two BTC open-interest arms, are printed beside it). D6.2 made Holm primary in every family
  (out/D6/family_test_primary.json); the BTC members of F-CRASH (B1.1, B1.2; mean Delta log score) get Holm on one-sided cluster p per
  window with lib StepM as the cross-check, reported only (no B1 pass uses it); their series are saved for B2's joint test. Program FDR
  (D6.4) is printed beside every family verdict; the contamination discount (D6.3) beside every S3 number.
B1.1. (i) pooled NASDAQ + Nikkei + Brent (full history to 2025-12-08) Delta log score for E30 > 0, Holm-adjusted two-sided p < 0.05;
  (ii) Delta(crash) - Delta(mirror M30, the same flags on M30's Layer 0) > 0 with the 95% cluster CI excluding 0 (clusters from crash
  and mirror events); (iii) BTC Delta > 0 in S1 and S2, and in each window the arm's reliability slope (lib calib_slope on the blocks)
  in [0.7, 1.3] with its 90% CI covering 1 (fewer than 2 events or non-events in a window = not met); "calibration not established"
  unless the 90% CI lies inside [0.7, 1.3]; (iv) pooled alt block Delta > 0; S3 kill on BTC (2.3); checks for survivors: (a) placebo
  (200 draws: the lagged flags of every traditional asset rolled by the same random 30-365 calendar days, rows x 5/7 for trading days;
  the real pooled Delta must exceed the placebo's 95th percentile), (b) BTC S0 Delta reported. Brier skill, pooled reliability slope
  and the mirror Delta are secondary.
B1.2. Pairs: VIX-SP500 (FRED window), VXN-NASDAQ (2001+), OVX-Brent (2007+, cross-benchmark); each pair's sample starts at the IV index's
  first date. Two-sided, no sign assumed, beta magnitude 0.4: Delta+ (logit P0 + 0.4 x flag) and Delta- (logit P0 - 0.4 x flag) on the
  pooled blocks; p = min(1, 2 min(p+, p-)) with p+- = P*(v+- <= 0) (one-sided percentile); the sign found = the one with the smaller
  one-sided p (ties: the larger mean). Pass: Holm-adjusted p < 0.05 with the found model's Delta > 0, and Delta of the found-sign model
  > 0 on BTC with DVOL over the DVOL windows S1 + S2 pooled (the power table's one DVOL sample; S1 and S2 printed); S3 kill on the DVOL
  S3; check (a): the lagged VRP flags rolled as in B1.1 (found sign). AUC (DeLong, paired with Layer 0) and observed / Layer-0 E30 by
  expanding VRP decile are reported; BVOL in the BVOL windows is reported.
B1.3. BTC E7, E30, F7, F30, Layer 0 raw and recalibrated (lib wf_platt: expanding Platt on label-closed daily pairs, refit on the first
  day of each month); eras 2014-01-01..2017-12-31 (EWMA sigma-hat), 2018-01-01..2021-12-31, 2022-01-01..2023-12-31, 2024-01-11..
  2025-12-08 (2024-01-01..01-10 is in no era, as written); each era is its own window (purge H at its end); cells on non-overlapping
  H-row blocks from the era's first scored origin on origins where both versions exist (the power table's construction; the daily-origin
  version is printed as a reference); a cell meets the tolerance iff it has >= 2 events and >= 2 non-events, slope in [0.7, 1.3] and
  |observed / predicted - 1| <= 0.25. Traditional: NASDAQ, Nikkei, Brent, E7 and E30, each asset recalibrated on its own past (row
  clock, refit at the first row of each month), pooled by calendar decade of the origin (1950s .. 2020s to 2025-12-08), blocks per asset
  and decade (purge H rows at the decade end); a decade meets the tolerance iff both of its cells do. Pass: all 16 BTC cells and >= 80%
  of decades (recalibrated). "Layer 0 without recalibration does not" is reported (the pass line does not include it). S3 kill (2.3): a
  pass is killed if the S3 mean over the four events of |log(obs/pred)| raw - |log(obs/pred)| recalibrated is <= 0.
B1.4. Triggers: (drop) r_t = log(c_t / c_t-1) <= -3 sigma-hat_t-1 (the sigma-hat in force on day t; BTC lib.sigma_hat), from 365 days
  after the sigma-hat's first value; (oiflush, BTC) per engine day (5-minute rows stamped D 00:05 .. D+1 00:00, i.e. t - 1 s floored),
  the day's most negative 60-minute log change of sum_open_interest (a 5-minute grid, 12 steps); a flush day iff it is below the
  expanding 5th percentile of that daily series (from 2020-09-01, inclusive) and the Bitstamp price fell over the same 60 minutes (minute
  close at t - 1 min vs t - 61 min), from 365 days after the first metrics row. (The per-row reading, a 5-minute row below the 5th
  percentile of all rows, flags about 5% of rows and so almost every day: 1,730 of ~1,920 days in the synthetic development run, one
  date cluster; it cannot describe a rare flush, and the power table assumed ~12 clustered flushes. Fixed on synthetic data before any
  real outcome; D-B1-3.) Post-trigger origins: rows t .. t + 29
  (crypto) / t .. t + 20 (trading), the union per asset; O = sum of event flags and E = sum of Layer-0 probabilities over them, ratio =
  O / E, for E7 and E30. Pooled drop sample: NASDAQ, Nikkei, Brent (full history to 2025-12-08), BTC 2014-01-01..2025-12-08, the alts;
  oiflush: BTC 2021-09-01..2025-12-08 (after the burn-in). Clusters: lib date_clusters (gap 30) over the pooled trigger dates; an origin
  takes the cluster of the latest trigger covering it. p = max(two-sided cluster-bootstrap p of ratio = 1, exact two-sided Poisson p of
  O given E) (the Poisson part keeps the CI from being tighter than the exact count bound, as the power table did). With Holm (8):
  adjusted p < 0.05 and ratio < 1 -> "CI below 1" (pass: advisory note only, never a guard on any order); ratio > 1 -> "CI above 1"
  (guard rejected; candidate flag for a later PREREG); otherwise "CI contains 1" (no extra risk recorded; non-rejection is not support,
  2.8). S3 kill on BTC S3 triggers (same side of 1).
BORDERLINE SET. Every BTC crash result prints the registry's borderline origins (out/L/registry_borderline.json, +-0.25% of a threshold)
  inside its scored window, how many scored observations are borderline, and the result recomputed with those observations' event
  flags flipped (reference only; L.1's fail branch, coordinator decision D-L19).
FIX ROUND 1 (adversarial verification; `python3 b1_crash.py fix1`; D-B1-16, D-B1-17). lib.split_assets measures the median step of the
  index as median(diff(index.asi8)) / 86400e9, i.e. as if the index were in nanoseconds; under pandas 3 the Binance kline index is in
  milliseconds, so the step comes out as 1e-06 days, 'gap > 1.5 x step' holds on every row and any daily move above 90% starts a new
  asset id without a gap (TRXUSDT on 2024-12-03, +96% on a normal day). split_assets_b1 is the corrected copy (the step is the median
  gap in days from Timedelta seconds, so it does not depend on the index unit); lib.py is batch L's and is not edited. B1.1 (both arms)
  and B1.4 (all four arms) use the alts and are rerun as counted variants (2.9, 2.14) with one more vault_open (S3 read again); B1.2 and
  B1.3 have no alt input and are carried from the registered run. The rerun asserts that every number without an alt input (traditional
  pooled, BTC windows, open-interest arms, the BTC series and panel written for B2 and B3) is identical to the registered run. Zero
  open-interest rows (masked as missing by the registered code) are counted and reported (D-B1-17); B1.3's tolerance reading is
  recorded and the literal alternative is counted from the stored cells (D-B1-8; decides nothing).
"""
import os, sys, json, time, math, warnings
import numpy as np, pandas as pd
from scipy import stats as sst

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib
import lib_stats as LS

warnings.filterwarnings('ignore', category=RuntimeWarning)
T = lib.T
OUTD = os.path.join(lib.OUT, 'B1')
SEEDS = {f'B1.{i}': lib.seed_of(10 + i) for i in range(1, 5)}
BETA = 0.4
B_BOOT = 5000
N_PLACEBO = 200
CUT_TRAD = T('2025-12-08')
WIN_STD = dict(S0=lib.S0, S1=lib.S1, S2=lib.S2, S3=lib.S3)
WIN_DVOL = lib.WINDOWS['dvol']
WIN_BVOL = lib.WINDOWS['bvol']
ERAS = dict(E1=(T('2014-01-01'), T('2017-12-31')), E2=(T('2018-01-01'), T('2021-12-31')), E3=(T('2022-01-01'), T('2023-12-31')), E4=(T('2024-01-11'), T('2025-12-08')))
B14_BTC = (T('2014-01-01'), T('2025-12-08'))
EPOCH = pd.Timestamp('1900-01-01', tz='UTC')
ROW0 = pd.Timestamp('1800-01-01')
P_FLOOR = 1e-3
KIND = dict(crypto=dict(y=365, ymin=255, H={7: 7, 30: 30}, y2=730, run=20, sd60=60, hist=365, ann=365., w=30),
            trading=dict(y=252, ymin=176, H={7: 5, 30: 21}, y2=504, run=14, sd60=43, hist=252, ann=252., w=21))
TRAD = ('NASDAQ', 'NIKKEI', 'BRENT')
FRED_IDS = dict(NASDAQ='NASDAQCOM', NIKKEI='NIKKEI225', BRENT='DCOILBRENTEU', SP500='SP500', VIX='VIXCLS', VXN='VXNCLS', OVX='OVXCLS')
PAIRS = (('VIX', 'SP500'), ('VXN', 'NASDAQ'), ('OVX', 'BRENT'))
ALTS = ('ETHUSDT', 'LTCUSDT', 'XRPUSDT', 'BNBUSDT', 'ADAUSDT', 'BCHUSDT', 'LINKUSDT', 'TRXUSDT')
EV_H = dict(E7=7, E30=30, M30=30, F7=7, F30=30)
LOGF = None

ARMS = (('B1.1-F3F4', 'B1.1', 'crash_tail_model-H1'), ('B1.1-F4b', 'B1.1', 'crash_tail_model-H1'),
        ('B1.2-bottom', 'B1.2', 'crash_tail_model-H2'), ('B1.2-top', 'B1.2', 'crash_tail_model-H2'),
        ('B1.3', 'B1.3', 'crash_tail_model-H8'),
        ('B1.4-drop3sd-E7', 'B1.4', 'crash_tail_model-H5'), ('B1.4-drop3sd-E30', 'B1.4', 'crash_tail_model-H5'),
        ('B1.4-oiflush-E7', 'B1.4', 'crash_tail_model-H5'), ('B1.4-oiflush-E30', 'B1.4', 'crash_tail_model-H5'))
HOLM8 = ('B1.1-F3F4', 'B1.1-F4b', 'B1.2-bottom', 'B1.2-top', 'B1.4-drop3sd-E7', 'B1.4-drop3sd-E30', 'B1.4-oiflush-E7', 'B1.4-oiflush-E30')
HOLM6 = HOLM8[:6]

def log(*a):
    s = time.strftime('%H:%M:%S') + ' ' + ' '.join(str(x) for x in a)
    print(s, flush=True)
    if LOGF:
        with open(LOGF, 'a') as f: f.write(s + '\n')

def code_files():
    fs = [os.path.join(HERE, f) for f in ('lib.py', 'lib_stats.py', 'lib_engine.py', 'b1_crash.py')]
    fs += [os.path.join(lib.SNAP, m + '.py') for m in ('magnitude', 'histstore', 'trials')]
    return fs

def arm_config(arm):
    e = arm.split('-')[0]
    return dict(batch='B1', arm=arm, entry=e, seed=SEEDS[e], beta=BETA, boot=B_BOOT, placebo=N_PLACEBO, cut_trad=str(CUT_TRAD.date()),
                windows={k: [str(x.date()) for x in v] for k, v in WIN_STD.items()}, prereg=lib.check_prereg())

def register_all(REG, kind='test', note=None):
    return {arm: REG.register('F-CRASH', f'{arm} {hyp}: batch B1 (crash model, price/vol and implied-vol layers)', arm_config(arm),
                              ('1949-05-16', '2026-12-08'), code_files(), kind=kind, note=note) for arm, entry, hyp in ARMS}

# ===================================================================================================================== small helpers
def expit(x): return 1. / (1. + np.exp(-x))

def logit(p): p = np.clip(np.asarray(p, float), 1e-12, 1 - 1e-12); return np.log(p / (1 - p))

def exp_q(s, q):
    """expanding quantile over the non-NaN values up to and including each row"""
    v = s.dropna()
    if not len(v): return pd.Series(np.nan, index=s.index)
    return v.expanding().quantile(q).reindex(s.index)

def after_days(idx, first, days=365):
    """True on rows at least `days` calendar days after `first` (the 365-day input-history rule of 2.7)"""
    if first is None or pd.isna(first): return np.zeros(len(idx), bool)
    return np.asarray(idx >= first + pd.Timedelta(days=days))

def first_valid(s):
    v = s.dropna(); return v.index[0] if len(v) else None

def rowclock(n): return pd.DatetimeIndex(ROW0 + pd.to_timedelta(np.arange(n), 'D'))

def pois_p_two(O, E):
    if E <= 0: return 1.
    lo = sst.poisson.cdf(O, E); hi = sst.poisson.sf(O - 1, E)
    return float(min(1., 2 * min(lo, hi)))

def cboot(x, cl, seed, key, null=0., stat=None, B=B_BOOT):
    """date-cluster bootstrap through lib_stats.cluster_boot (guarded); returns est, se, CIs and the two-sided percentile p vs `null`"""
    x = np.asarray(x, float); vals = []
    def f(idx):
        v = float(np.mean(x[idx])) if stat is None else float(stat(idx)); vals.append(v); return v
    r = LS.cluster_boot(f, np.asarray(cl), B=B, seed=seed, key=key)
    v = np.array(vals[1:], float); v = v[np.isfinite(v)]; nb = len(v)
    le = (1 + np.sum(v <= null)) / (nb + 1); ge = (1 + np.sum(v >= null)) / (nb + 1)
    return dict(est=r['est'], se=r['se'], t=(r['est'] - null) / r['se'] if r['se'] and r['se'] > 0 else None, ci90=list(r['ci90']), ci95=list(r['ci95']),
                clusters=int(r['clusters']), n=int(len(x)), p_le=float(le), p_ge=float(ge), p_two=float(min(1., 2 * min(le, ge))), draws=nb)

def make_clusters(dates, ev):
    """30-day calendar bins (shared across assets) merged by the date clusters of the event observations (gap 30 days)"""
    dates = pd.DatetimeIndex(dates); ev = np.asarray(ev, bool)
    bins = np.asarray((dates - EPOCH).days // 30)
    ub = np.unique(bins); par = {b: b for b in ub}
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    if ev.any():
        ec = LS.date_clusters(dates[ev], gap_days=30); eb = bins[ev]
        for c in np.unique(ec):
            bs = np.unique(eb[ec == c]); r0 = find(bs[0])
            for b in bs[1:]: par[find(b)] = r0
    root = np.array([find(b) for b in bins]); _, ids = np.unique(root, return_inverse=True)
    return ids

def episodes(dates, ev):
    """independent episodes in a sample (date clusters of its event observations, gap 30 days)"""
    ev = np.asarray(ev, bool)
    if not ev.any(): return 0
    return int(len(np.unique(LS.date_clusters(pd.DatetimeIndex(dates)[ev], gap_days=30))))

# ===================================================================================================================== data
class Data: pass

def split_assets_b1(x, symbol):
    """corrected copy of lib.split_assets (fix round 1, D-B1-16): the B10 rule 'a gap of 30 days or more, or a > 90% price move across
    a gap, starts a new asset id'. lib's copy takes the median step as median(diff(index.asi8)) / 86400e9, which assumes a nanosecond
    index; under pandas 3 the kline index is in milliseconds, the step is 1e-06 days and every row counts as a gap. Here the step is the
    median gap in days from Timedelta seconds (unit-independent); everything else is lib's code."""
    if not len(x): x = x.copy(); x['asset_id'] = []; return x
    gap = x.index.to_series().diff().dt.total_seconds().fillna(0) / 86400
    jump = (x.close / x.close.shift(1) - 1).abs().fillna(0)
    step = float(np.median(gap.values[1:])) if len(x) > 2 else 1.
    new = (gap >= 30) | ((gap > 1.5 * step) & (jump > .9))
    x = x.copy(); x['asset_id'] = [f'{symbol}#{k}' for k in new.cumsum().values]; return x

def alt_klines(s):
    """Binance spot daily klines of one alt (lib.binance_klines, cached downloads), re-split by split_assets_b1; returns the frame and lib's
    own split (printed beside the corrected one)"""
    x = lib.binance_klines(s, '1d', 'spot', '2017-08-01', '2025-12-31')
    x = x[x.index <= CUT_TRAD]
    lib_ids = {aid: [str(g.index[0].date()), str(g.index[-1].date()), int(len(g))] for aid, g in x.groupby('asset_id')}
    return split_assets_b1(x.drop(columns='asset_id'), s), lib_ids

def load_real():
    D = Data(); D.notes = {}
    D.trad = {}
    for k, sid in FRED_IDS.items():
        s = lib.fred(sid).dropna(); s = s[(s > 0) & (s.index <= CUT_TRAD)]; s.index = s.index.normalize(); D.trad[k] = s[~s.index.duplicated(keep='last')]
    try:
        g = lib.fred('GOLDAMGBD228NLBM'); D.notes['gold'] = f'FRED gold series returned {len(g.dropna())} rows'
    except Exception as e:
        D.notes['gold'] = f'omitted: FRED serves no free gold price series (GOLDAMGBD228NLBM: {type(e).__name__})'
    D.alts = {}; D.alt_ids = {}; D.alt_ids_lib = {}
    for s in ALTS:
        x, D.alt_ids_lib[s] = alt_klines(s); D.alt_ids[s] = {}
        for aid, g in x.groupby('asset_id'):
            c = g.close.astype(float); c = c[c > 0]; c.index = c.index.normalize(); c = c[~c.index.duplicated(keep='last')].sort_index()
            D.alts[aid] = c; D.alt_ids[s][aid] = [str(c.index[0].date()), str(c.index[-1].date()), int(len(c))]
    D.btc_close = lib.daily_close('engine')
    D.dvol = lib.deribit_dvol('1D', '2021-03-24', '2026-12-08').close.astype(float); D.dvol.index = D.dvol.index.normalize()
    D.bvol = bvol_daily('2023-06-20', '2025-12-08')
    M = lib.metrics(); D.oi = M['sum_open_interest'].astype(float)
    D.synthetic = False
    return D

def bvol_daily(start, end, symbol='BTCBVOLUSDT'):
    """the last BVOL tick of each UTC day, from the same daily files and URLs as lib.bvol (file by file: memory)"""
    out = {}
    for d in pd.date_range(pd.Timestamp(start), pd.Timestamp(end), freq='D'):
        ds = d.strftime('%Y-%m-%d'); url = f'https://data.binance.vision/data/option/daily/BVOLIndex/{symbol}/{symbol}-BVOLIndex-{ds}.zip'
        try: p = lib.dl(url, name=f'bvol_{symbol}_{ds}.zip')
        except FileNotFoundError: continue
        x = lib._zip_rows(p); tc = [c for c in x.columns if 'time' in c.lower()][0]; vc = [c for c in x.columns if 'index_value' in c.lower()][0]
        t = pd.to_datetime(pd.to_numeric(x[tc]), unit='ms', utc=True); v = pd.to_numeric(x[vc], errors='coerce')
        k = (t.dt.normalize() == T(ds)) & v.notna()
        if k.any(): out[T(ds)] = float(v[k].iloc[int(np.argmax(t[k].values))])
    return pd.Series(out, dtype=float).sort_index()

def synth_close(c, seed):
    r = np.log(c).diff().dropna(); z = lib.synthetic(r.values, seed=seed)
    return pd.Series(float(c.iloc[0]) * np.exp(np.r_[0., np.cumsum(z)]), index=c.index)

def synth_iv(close, ann, seed, scale=1.15):
    es = lib.ewma_sigma(close).bfill() * np.sqrt(ann) * 100.; rng = np.random.default_rng(seed); n = len(es); u = np.zeros(n)
    for i in range(1, n): u[i] = .97 * u[i - 1] + .03 * rng.standard_normal() * 6
    return pd.Series(es.values * scale * np.exp(.1 * u), index=close.index)

def load_synthetic(R):
    """development data (2.13): every price series replaced by a stationary bootstrap of its demeaned log returns; IV, DVOL, BVOL and
    open interest synthetic; no real outcome is computed"""
    D = Data(); D.notes = dict(gold='omitted (synthetic development)'); k = 100
    D.trad = {}
    for name in ('NASDAQ', 'NIKKEI', 'BRENT', 'SP500'):
        D.trad[name] = synth_close(R.trad[name], k); k += 1
    for iv, und in PAIRS: D.trad[iv] = synth_iv(D.trad[und], 252., k).reindex(R.trad[iv].index).dropna() if und in D.trad else None; k += 1
    D.alts = {a: synth_close(c, k + i) for i, (a, c) in enumerate(R.alts.items())}; D.alt_ids = R.alt_ids; k += 50
    D.btc_close = synth_close(R.btc_close, k); k += 1
    D.dvol = synth_iv(D.btc_close, 365., k).reindex(R.dvol.index).dropna(); k += 1
    D.bvol = synth_iv(D.btc_close, 365., k, 1.1).reindex(R.bvol.index).dropna(); k += 1
    rng = np.random.default_rng(k); oi = R.oi.copy()
    oi[:] = 50000 * np.exp(np.cumsum(rng.standard_normal(len(oi)) * .004)); D.oi = oi
    D.synthetic = True
    return D

# ===================================================================================================================== per-asset panel
class Panel: pass

def build_panel(name, close, kind, key, sig_hat=None, registry=None):
    """events, Layer 0 (E7, E30, M30), flags F3 / F4 / F4b; rows = the asset's own trading rows"""
    P = KIND[kind]; close = close[close > 0].astype(float).sort_index(); idx = close.index; n = len(close)
    A = Panel(); A.name, A.kind, A.idx, A.close, A.n = name, kind, idx, close, n
    if registry is not None:
        R = registry.reindex(idx)
    else:
        hr = None if kind == 'crypto' else {7: P['H'][7], 30: P['H'][30]}
        R = lib.crash_events(close, rows=P['y'], min_rows=P['ymin'], horizon_rows=hr)
    A.R = R; A.sigma = R['sigma'].values.astype(float)
    es = lib.ewma_sigma(close); A.es = es
    sh = es if sig_hat is None else sig_hat.reindex(idx).astype(float); A.sh = sh
    A.Hrows = {e: (P['H'][EV_H[e]] if kind == 'trading' else EV_H[e]) for e in EV_H}
    rc = rowclock(n); A.rc = rc
    ratio = sh.values / A.sigma
    A.y = {}; A.p0 = {}; A.clipped = {}; A.close_date = {}
    for e in ('E7', 'E30', 'M30') + (('F7', 'F30') if registry is not None else ()):
        y = R[e].values.astype(float); A.y[e] = y; H = A.Hrows[e]
        cd = np.full(n, np.datetime64('NaT'), 'datetime64[ns]'); cd[:n - H] = idx.values[H:]; A.close_date[e] = pd.DatetimeIndex(cd).tz_localize('UTC')
        if e in ('F7', 'F30'): continue
        base = LS.wf_base_rate(rc, y, H, key=key)
        dfd = np.isfinite(y).astype(float); cum = np.cumsum(dfd); cnt = np.zeros(n)
        cnt[H:] = cum[:n - H]                                    # label-closed origins with a defined event at row i: rows j <= i - H
        chk = np.full(n, np.nan); ysum = np.cumsum(np.nan_to_num(y)); ok = cnt > 0; chk[H:][ok[H:]] = (ysum[:n - H] / np.maximum(cum[:n - H], 1))[ok[H:]]
        if np.nanmax(np.abs(np.where(np.isfinite(base) & np.isfinite(chk), base - chk, 0))) > 1e-12: raise RuntimeError(f'{name} {e}: wf_base_rate differs from the cumulative base rate')
        p = base * ratio; p[cnt < P['hist']] = np.nan
        A.clipped[e] = int(np.sum(np.isfinite(p) & ((p < P_FLOOR) | (p > 1 - P_FLOOR))))
        A.p0[e] = np.clip(p, P_FLOOR, 1 - P_FLOOR)
    # flags (2.7): computed from data through the row, then lagged one row
    lc = np.log(close)
    r1y = lc.diff(P['y']); q = exp_q(r1y, .9); f3 = (r1y > q) & after_days(idx, first_valid(r1y))
    q10 = es.rolling(P['y2'], min_periods=P['hist']).quantile(.1); low = (es <= q10).astype(float).where(q10.notna(), 0.)
    f4 = (low.rolling(P['run'], min_periods=P['run']).sum() >= P['run']) & after_days(idx, first_valid(es))
    lv = np.log(es.where(es > 0)); sd = lv.rolling(P['sd60'], min_periods=P['sd60']).std(); q90 = exp_q(sd, .9)
    f4b = (sd > q90) & after_days(idx, first_valid(sd))
    A.flags = {k: pd.Series(v.astype(float).values, index=idx).shift(1).fillna(0.).values for k, v in (('F3', f3), ('F4', f4), ('F4b', f4b))}
    A.inputs = dict(r1y=r1y, sd60=sd)
    return A

def vrp_flags(A, iv, ann):
    """VRP flags (B1.2) for panel A with IV series iv (percent, annualized): bottom / top expanding deciles, lagged one row"""
    ivr = iv.reindex(A.idx, method='ffill', limit=5) if len(iv) else pd.Series(np.nan, index=A.idx)
    ivr = ivr.where(A.idx >= iv.index[0]) if len(iv) else ivr
    vrp = ivr / 100. - A.sh * np.sqrt(ann)
    ok = after_days(A.idx, first_valid(vrp))
    q10, q90 = exp_q(vrp, .1), exp_q(vrp, .9)
    bot = ((vrp < q10) & ok).astype(float); top = ((vrp > q90) & ok).astype(float)
    rank = pd.Series(np.nan, index=A.idx); v = vrp.dropna()
    if len(v):
        rk = v.expanding().rank(pct=True); rank = rk.reindex(A.idx)
    dec = np.ceil(rank.shift(1) * 10).clip(1, 10)
    return dict(vrp=vrp, bottom=bot.shift(1).fillna(0.).values, top=top.shift(1).fillna(0.).values, decile=dec.values, start=first_valid(ivr))

def fhs_layer0(A, thr, H, seed, refit_days, key_closed=None):
    """F-event Layer 0 by filtered historical simulation (BTC): monthly pool of label-closed standardized residuals"""
    r = np.log(A.close).diff().values; shp = np.r_[np.nan, A.sh.values[:-1]]; z = r / shp
    org = A.idx - pd.Timedelta(days=1)                         # the residual of day s is the outcome of origin s-1 (H = 1)
    ok = np.isfinite(z); rng = np.random.default_rng(seed); out = np.full(A.n, np.nan); c = math.log(1 + thr)
    rf = list(refit_days) + [A.idx[-1] + pd.Timedelta(days=1)]
    for a, b in zip(rf[:-1], rf[1:]):
        m = lib.closed_pairs(a, org, 1) & ok
        if m.sum() < 365: continue
        pool = z[m]; M = np.sort(np.cumsum(rng.choice(pool, size=(20000, H)), 1).min(1))
        te = np.flatnonzero((A.idx >= a) & (A.idx < b)); s = A.sh.values[te]; g = np.isfinite(s) & (s > 0)
        out[te[g]] = np.searchsorted(M, c / s[g], side='right') / len(M)
    return np.clip(out, P_FLOOR, 1 - P_FLOOR)

def scored_mask(A, e, a, b, p=None):
    """origins scored in [a, b]: >= a, outcome closes <= b, Layer 0 and the event exist"""
    p = A.p0[e] if p is None else p
    cd = A.close_date[e]
    m = np.asarray(A.idx >= a) & np.asarray(cd <= b) & ~pd.isna(cd) & np.isfinite(p) & np.isfinite(A.y[e])
    if m.any():
        sel = A.idx[m]
        if A.kind == 'crypto': lib.check_origins(sel, A.Hrows[e], b)
    return m

def block_rows(m, H):
    i = np.flatnonzero(m)
    if not len(i): return i
    r = np.arange(i[0], i[-1] + 1, H); return r[m[r]]

def blocks(A, e, a, b, p=None):
    return block_rows(scored_mask(A, e, a, b, p), A.Hrows[e])

def arm_prob(p0, nfl, beta=BETA): return expit(logit(p0) + beta * nfl)

def dls(p_arm, p0, y): return LS.log_score(p_arm, y) - LS.log_score(p0, y)

# ===================================================================================================================== B1.1
def b11_flags(A, arm):
    return (A.flags['F3'] + A.flags['F4']) if arm == 'B1.1-F3F4' else A.flags['F4b']

def b11_sample(panels, arm, e, wins, flag_shift=None):
    """concatenate blocks of event e over panels within their windows; returns dict of arrays"""
    out = dict(d=[], dm=[], y=[], ym=[], p0=[], pa=[], dates=[], asset=[], nfl=[], row=[])
    for A in panels:
        a, b = wins[A.name] if isinstance(wins, dict) else wins
        r = blocks(A, e, a, b)
        if not len(r): continue
        fl = b11_flags(A, arm)
        if flag_shift is not None: fl = np.roll(fl, flag_shift(A))
        p0 = A.p0[e][r]; pa = arm_prob(p0, fl[r]); y = A.y[e][r]
        out['d'].append(dls(pa, p0, y)); out['y'].append(y); out['p0'].append(p0); out['pa'].append(pa); out['nfl'].append(fl[r])
        out['dates'].append(A.idx[r].tz_convert('UTC').tz_localize(None).values); out['asset'] += [A.name] * len(r); out['row'].append(r)
        if 'M30' in A.p0:
            pm0 = A.p0['M30'][r]; ym = A.y['M30'][r]; ok = np.isfinite(pm0) & np.isfinite(ym)
            dm = np.where(ok, dls(arm_prob(np.where(ok, pm0, .5), fl[r]), np.where(ok, pm0, .5), np.where(ok, ym, 0.)), np.nan)
            out['dm'].append(dm); out['ym'].append(np.where(ok, ym, np.nan))
    if not out['d']: return None
    S = {k: np.concatenate(v) for k, v in out.items() if k not in ('dates', 'asset') and v}
    S['dates'] = pd.DatetimeIndex(np.concatenate(out['dates'])).tz_localize('UTC')
    S['asset'] = np.array(out['asset'])
    return S

def brier_skill(pa, p0, y):
    b0 = np.mean(LS.brier(p0, y)); return float(1 - np.mean(LS.brier(pa, y)) / b0) if b0 > 0 else None

def calib(pa, y, key):
    y = np.asarray(y, float); n1 = int(y.sum()); n = len(y)
    out = dict(n=n, events=n1)
    if n1 < 2 or n1 > n - 2: out.update(ok=False, reason='fewer than 2 events or non-events'); return out
    try: c = LS.calib_slope(np.asarray(pa, float), y, key=key)
    except Exception as ex: out.update(ok=False, reason=f'fit failed: {type(ex).__name__}'); return out
    out.update(slope=c['slope'], intercept=c['intercept'], ci90=list(c['ci90']), obs_pred=c['obs_pred'], ok=True)
    out['point_ok'] = bool(.7 <= c['slope'] <= 1.3); out['ci_covers_1'] = bool(c['ci90'][0] <= 1 <= c['ci90'][1])
    out['established'] = bool(.7 <= c['ci90'][0] and c['ci90'][1] <= 1.3)
    return out

def summarize_sample(S, key, seed, with_mirror=False, calib_key=None):
    if S is None or not len(S['d']): return dict(n=0)
    cl = make_clusters(S['dates'], S['y'] > 0)
    r = cboot(S['d'], cl, seed, key)
    out = dict(delta=r, n_blocks=int(len(S['d'])), events=int(np.nansum(S['y'])), episodes=episodes(S['dates'], S['y'] > 0),
               active_share=float(np.mean(S['nfl'] > 0)), brier_skill=brier_skill(S['pa'], S['p0'], S['y']),
               assets=sorted(set(S['asset'].tolist())), span=[str(S['dates'].min().date()), str(S['dates'].max().date())])
    if calib_key is not None: out['calib'] = calib(S['pa'], S['y'], calib_key)
    if with_mirror and 'dm' in S:
        ok = np.isfinite(S['dm'])
        cl2 = make_clusters(S['dates'][ok], (S['y'][ok] > 0) | (S['ym'][ok] > 0))
        out['mirror_delta'] = float(np.mean(S['dm'][ok])); out['mirror_events'] = int(np.nansum(S['ym'][ok]))
        out['crash_minus_mirror'] = cboot(S['d'][ok] - S['dm'][ok], cl2, seed + 1, key)
    return out

def placebo_shift_fn(rng):
    s_days = int(rng.integers(30, 366))
    return lambda A: (s_days if A.kind == 'crypto' else int(round(s_days * 5 / 7))), s_days

def run_b11(PN, K, seed):
    log('B1.1: fragility layer (F3 + F4; F4b)')
    res = {}
    trad = [PN[k] for k in TRAD]; alts = [PN[k] for k in PN['_alts']]; btc = PN['BTC']
    for arm in ('B1.1-F3F4', 'B1.1-F4b'):
        key = K[arm]; o = {}
        S = b11_sample(trad, arm, 'E30', (T('1900-01-01'), CUT_TRAD))
        o['pooled'] = summarize_sample(S, key, seed, with_mirror=True, calib_key=key)
        o['pooled']['by_asset'] = {a: dict(n=int(np.sum(S['asset'] == a)), delta=float(np.mean(S['d'][S['asset'] == a])), events=int(np.sum(S['y'][S['asset'] == a])))
                                   for a in TRAD if np.any(S['asset'] == a)}
        Sa = b11_sample(alts, arm, 'E30', (T('1900-01-01'), CUT_TRAD))
        o['alts'] = summarize_sample(Sa, key, seed + 2)
        if Sa is not None: o['alts']['by_asset'] = {a: dict(n=int(np.sum(Sa['asset'] == a)), delta=float(np.mean(Sa['d'][Sa['asset'] == a]))) for a in sorted(set(Sa['asset']))}
        o['btc'] = {}; o['btc_series'] = {}
        for w in ('S0', 'S1', 'S2', 'S3'):
            Sb = b11_sample([btc], arm, 'E30', WIN_STD[w])
            o['btc'][w] = summarize_sample(Sb, key, seed + 3 + ord(w[1]), calib_key=key if w in ('S1', 'S2') else None)
            if Sb is not None:
                o['btc'][w]['borderline'] = borderline_effect(btc, 'E30', Sb, lambda y, S=Sb: float(np.mean(dls(S['pa'], S['p0'], y))))
                o['btc_series'][w] = pd.Series(Sb['d'], index=Sb['dates'])
        # placebo (2.11 a): lagged flags of every traditional asset rolled by the same random 30-365 days
        rng = np.random.default_rng(seed + 50); pl = []
        for _ in range(N_PLACEBO):
            fn, s = placebo_shift_fn(rng); Sp = b11_sample(trad, arm, 'E30', (T('1900-01-01'), CUT_TRAD), flag_shift=fn); pl.append(float(np.mean(Sp['d'])))
        o['placebo'] = dict(q95=float(np.quantile(pl, .95)), mean=float(np.mean(pl)), real=o['pooled']['delta']['est'], exceeds=bool(o['pooled']['delta']['est'] > np.quantile(pl, .95)), draws=N_PLACEBO)
        res[arm] = o
    return res

# ===================================================================================================================== B1.2
def b12_sample(pairs, tail, sign, win=None, flag_shift=None):
    out = dict(d=[], y=[], p0=[], pa=[], dates=[], asset=[], nfl=[], dec=[])
    for (A, V, label) in pairs:
        if V['start'] is None: continue
        a, b = (max(V['start'], win[0]) if win else V['start']), (win[1] if win else CUT_TRAD)
        r = blocks(A, 'E30', a, b)
        if not len(r): continue
        fl = V[tail]
        if flag_shift is not None: fl = np.roll(fl, flag_shift(A))
        p0 = A.p0['E30'][r]; pa = arm_prob(p0, fl[r], sign * BETA); y = A.y['E30'][r]
        out['d'].append(dls(pa, p0, y)); out['y'].append(y); out['p0'].append(p0); out['pa'].append(pa); out['nfl'].append(fl[r])
        out['dates'].append(A.idx[r].tz_convert('UTC').tz_localize(None).values); out['asset'] += [label] * len(r); out['dec'].append(V['decile'][r])
    if not out['d']: return None
    S = {k: np.concatenate(v) for k, v in out.items() if k not in ('dates', 'asset')}
    S['dates'] = pd.DatetimeIndex(np.concatenate(out['dates'])).tz_localize('UTC'); S['asset'] = np.array(out['asset'])
    return S

def run_b12(PN, VR, K, seed):
    log('B1.2: implied-vol / VRP layer (two-sided)')
    res = {}
    pairs = [(PN['_pair_' + und], VR[iv], f'{iv}-{und}') for iv, und in PAIRS if iv in VR]
    btc = PN['BTC']
    for tail in ('bottom', 'top'):
        arm = f'B1.2-{tail}'; key = K[arm]; o = {}
        Sp = b12_sample(pairs, tail, +1); Sm = b12_sample(pairs, tail, -1)
        clp = make_clusters(Sp['dates'], Sp['y'] > 0)
        rp = cboot(Sp['d'], clp, seed, key); rm = cboot(Sm['d'], clp, seed, key)
        p_plus, p_minus = rp['p_le'], rm['p_le']
        sign = +1 if (p_plus < p_minus or (p_plus == p_minus and rp['est'] >= rm['est'])) else -1
        found = rp if sign > 0 else rm; Sf = Sp if sign > 0 else Sm
        o['pooled'] = dict(plus=rp, minus=rm, p_two=float(min(1., 2 * min(p_plus, p_minus))), sign=sign, found_delta=found['est'],
                           n_blocks=int(len(Sp['d'])), events=int(Sp['y'].sum()), episodes=episodes(Sp['dates'], Sp['y'] > 0), active_share=float(np.mean(Sp['nfl'] > 0)),
                           brier_skill=brier_skill(Sf['pa'], Sf['p0'], Sf['y']),
                           by_pair={lab: dict(n=int(np.sum(Sf['asset'] == lab)), delta=float(np.mean(Sf['d'][Sf['asset'] == lab])), events=int(np.sum(Sf['y'][Sf['asset'] == lab])),
                                              active=int(np.sum(Sf['nfl'][Sf['asset'] == lab] > 0)), span=[str(Sf['dates'][Sf['asset'] == lab].min().date()), str(Sf['dates'][Sf['asset'] == lab].max().date())])
                                    for lab in sorted(set(Sf['asset']))})
        try:
            dl_ = LS.delong(Sf['y'], Sf['pa'], Sf['p0'], key=key); o['pooled']['auc'] = dict(arm=dl_['auc1'], layer0=dl_['auc2'], diff=dl_['diff'], p_two=dl_['p_two'])
        except Exception as ex: o['pooled']['auc'] = dict(error=type(ex).__name__)
        dt = []
        for dcl in range(1, 11):
            m = Sp['dec'] == dcl
            if m.any(): dt.append(dict(decile=dcl, n=int(m.sum()), O=int(Sp['y'][m].sum()), E=float(Sp['p0'][m].sum()), ratio=float(Sp['y'][m].sum() / Sp['p0'][m].sum()) if Sp['p0'][m].sum() > 0 else None))
        o['pooled']['by_decile'] = dt
        # crypto confirmation with the found sign: BTC with DVOL (S1 + S2 pooled; S1, S2, S3 printed); BVOL reported
        o['dvol'] = {}; o['btc_series'] = {}
        for w, win in (('S1+S2', (WIN_DVOL['S1'][0], WIN_DVOL['S2'][1])), ('S1', WIN_DVOL['S1']), ('S2', WIN_DVOL['S2']), ('S3', WIN_DVOL['S3'])):
            Sb = b12_sample([(btc, VR['DVOL'], 'DVOL-BTC')], tail, sign, win)
            if Sb is None: o['dvol'][w] = dict(n=0); continue
            cl = make_clusters(Sb['dates'], Sb['y'] > 0)
            o['dvol'][w] = dict(delta=cboot(Sb['d'], cl, seed + 7, key), n_blocks=int(len(Sb['d'])), events=int(Sb['y'].sum()), episodes=episodes(Sb['dates'], Sb['y'] > 0),
                                active=int(np.sum(Sb['nfl'] > 0)), span=[str(Sb['dates'].min().date()), str(Sb['dates'].max().date())],
                                borderline=borderline_effect(btc, 'E30', Sb, lambda y, S=Sb: float(np.mean(dls(S['pa'], S['p0'], y)))))
            if w in ('S1', 'S2'): o['btc_series'][w] = pd.Series(Sb['d'], index=Sb['dates'])
        o['bvol'] = {}
        if 'BVOL' in VR:
            for w in ('S1', 'S2'):
                Sb = b12_sample([(btc, VR['BVOL'], 'BVOL-BTC')], tail, sign, WIN_BVOL[w])
                if Sb is None: o['bvol'][w] = dict(n=0); continue
                cl = make_clusters(Sb['dates'], Sb['y'] > 0)
                o['bvol'][w] = dict(delta=cboot(Sb['d'], cl, seed + 8, key), n_blocks=int(len(Sb['d'])), events=int(Sb['y'].sum()), active=int(np.sum(Sb['nfl'] > 0)))
        rng = np.random.default_rng(seed + 60); pl = []
        for _ in range(N_PLACEBO):
            fn, s = placebo_shift_fn(rng); Sx = b12_sample(pairs, tail, sign, flag_shift=fn); pl.append(float(np.mean(Sx['d'])))
        o['placebo'] = dict(q95=float(np.quantile(pl, .95)), mean=float(np.mean(pl)), real=found['est'], exceeds=bool(found['est'] > np.quantile(pl, .95)), draws=N_PLACEBO)
        res[arm] = o
    return res

# ===================================================================================================================== B1.3
def era_cells(A, ev_list, wins, praw, prec, key, daily_ref=False):
    out = {}
    for w, (a, b) in wins.items():
        for e in ev_list:
            both = np.isfinite(praw[e]) & np.isfinite(prec[e])
            m = scored_mask(A, e, a, b, np.where(both, praw[e], np.nan))
            r = np.flatnonzero(m) if daily_ref else block_rows(m, A.Hrows[e])
            y = A.y[e][r]; c = {}
            for nm, P_ in (('raw', praw[e]), ('recal', prec[e])):
                cc = calib(P_[r], y, key)
                cc['meets'] = bool(cc.get('ok') and cc['point_ok'] and abs(cc['obs_pred'] - 1) <= .25)
                c[nm] = cc
            c['n'] = int(len(r)); c['events'] = int(np.sum(y)); c['episodes'] = episodes(A.idx[r], y > 0)
            c['pred_mean_raw'] = float(np.mean(praw[e][r])) if len(r) else None; c['pred_mean_recal'] = float(np.mean(prec[e][r])) if len(r) else None
            c['obs_rate'] = float(np.mean(y)) if len(r) else None
            if not daily_ref and A.name == 'BTC': c['borderline'] = borderline_list(A, e, r)
            out[f'{w}|{e}'] = c
    return out

def monthly_refits(idx):
    s = pd.Series(np.arange(len(idx)), index=idx); g = s.groupby([idx.year, idx.month]).first()
    return g.values

def recal(A, e, p, key):
    """expanding Platt (lib wf_platt), refit at the first row of each month, on the row clock"""
    rows = monthly_refits(A.idx); rc = A.rc
    q = np.where(np.isfinite(p), p, np.nan)
    m = np.isfinite(q)
    out = np.full(A.n, np.nan)
    sel = np.flatnonzero(m)
    if not len(sel): return out
    rf = rc[[r for r in rows if r >= sel[0]]]
    pr = LS.wf_platt(rc[sel], q[sel], A.y[e][sel], A.Hrows[e], rf, key=key)
    out[sel] = pr
    return np.clip(out, P_FLOOR, 1 - P_FLOOR)

def run_b13(PN, K, seed):
    log('B1.3: calibration under regime shift')
    key = K['B1.3']; btc = PN['BTC']; o = {}
    praw = {e: btc.p0[e] for e in ('E7', 'E30')}
    refit_days = pd.DatetimeIndex(sorted(set(btc.idx[monthly_refits(btc.idx)])))
    for e, thr in (('F7', -.10), ('F30', -.20)):
        praw[e] = fhs_layer0(btc, thr, EV_H[e], seed + (7 if e == 'F7' else 30), refit_days)
    prec = {}
    for e in ('E7', 'E30', 'F7', 'F30'):
        sel = np.flatnonzero(np.isfinite(praw[e]))
        pr = np.full(btc.n, np.nan)
        if len(sel):
            rf = btc.idx[[r for r in monthly_refits(btc.idx) if r >= sel[0]]]
            pr[sel] = LS.wf_platt(btc.idx[sel], praw[e][sel], btc.y[e][sel], btc.Hrows[e], rf, key=key)
        prec[e] = np.clip(pr, P_FLOOR, 1 - P_FLOOR)
    o['btc'] = era_cells(btc, ('E7', 'E30', 'F7', 'F30'), ERAS, praw, prec, key)
    o['btc_daily_ref'] = era_cells(btc, ('E7', 'E30', 'F7', 'F30'), ERAS, praw, prec, key, daily_ref=True)
    o['btc_s3'] = era_cells(btc, ('E7', 'E30', 'F7', 'F30'), dict(S3=lib.S3), praw, prec, key)
    o['fhs_first'] = {e: str(btc.idx[np.flatnonzero(np.isfinite(praw[e]))[0]].date()) for e in ('F7', 'F30')}
    # traditional decades (pooled over NASDAQ, Nikkei, Brent; each asset recalibrated on its own past)
    cells = {}
    for k in TRAD:
        A = PN[k]; pr = {e: A.p0[e] for e in ('E7', 'E30')}; pc = {e: recal(A, e, A.p0[e], key) for e in ('E7', 'E30')}
        for dec in range(1940, 2030, 10):
            a, b = T(f'{dec}-01-01'), min(T(f'{dec + 9}-12-31'), CUT_TRAD)
            for e in ('E7', 'E30'):
                both = np.isfinite(pr[e]) & np.isfinite(pc[e])
                m = scored_mask(A, e, a, b, np.where(both, pr[e], np.nan)); r = block_rows(m, A.Hrows[e])
                if not len(r): continue
                c = cells.setdefault((dec, e), dict(raw=[], recal=[], y=[], asset=[]))
                c['raw'].append(pr[e][r]); c['recal'].append(pc[e][r]); c['y'].append(A.y[e][r]); c['asset'] += [k] * len(r)
    dec_out = {}
    for (dec, e), c in sorted(cells.items()):
        y = np.concatenate(c['y']); d = {}
        for nm in ('raw', 'recal'):
            cc = calib(np.concatenate(c[nm]), y, key); cc['meets'] = bool(cc.get('ok') and cc['point_ok'] and abs(cc['obs_pred'] - 1) <= .25); d[nm] = cc
        d['n'] = int(len(y)); d['events'] = int(y.sum()); d['assets'] = sorted(set(c['asset']))
        dec_out[f'{dec}s|{e}'] = d
    o['trad'] = dec_out
    decs = sorted({k.split('|')[0] for k in dec_out})
    dm = {d: all(dec_out.get(f'{d}|{e}', {}).get('recal', {}).get('meets', False) for e in ('E7', 'E30')) for d in decs}
    dm_raw = {d: all(dec_out.get(f'{d}|{e}', {}).get('raw', {}).get('meets', False) for e in ('E7', 'E30')) for d in decs}
    o['decades_meet'] = dm; o['decades_meet_raw'] = dm_raw
    o['decade_share'] = float(np.mean(list(dm.values()))) if dm else 0.; o['decade_share_raw'] = float(np.mean(list(dm_raw.values()))) if dm_raw else 0.
    o['cell_share_trad'] = float(np.mean([v['recal']['meets'] for v in dec_out.values()])) if dec_out else 0.
    o['btc_all_meet'] = all(v['recal']['meets'] for v in o['btc'].values()); o['btc_all_meet_raw'] = all(v['raw']['meets'] for v in o['btc'].values())
    o['btc_cells_meet'] = int(sum(v['recal']['meets'] for v in o['btc'].values())); o['btc_cells_meet_raw'] = int(sum(v['raw']['meets'] for v in o['btc'].values()))
    s3 = []
    for e in ('E7', 'E30', 'F7', 'F30'):
        c = o['btc_s3'].get(f'S3|{e}', {})
        a_, b_ = c.get('raw', {}).get('obs_pred'), c.get('recal', {}).get('obs_pred')
        if a_ and b_ and a_ > 0 and b_ > 0: s3.append(abs(math.log(a_)) - abs(math.log(b_)))
    o['s3_effect'] = float(np.mean(s3)) if s3 else None
    o['_p'] = dict(raw=praw, recal=prec)
    return o

# ===================================================================================================================== B1.4
def drop_triggers(A, first_sigma=None):
    r = np.log(A.close).diff().values; shp = np.r_[np.nan, A.sh.values[:-1]]
    ok = after_days(A.idx, first_valid(A.sh) if first_sigma is None else first_sigma)
    return np.flatnonzero((r <= -3 * shp) & np.isfinite(shp) & ok)

def oi_flush_days(oi, minutes_close, mask_zero=True):
    """BTC open-interest flush days (B1.4): the day's most negative 60-minute log OI change below the expanding 5th percentile of that daily
    series, with the price down over the same 60 minutes. Rows with sum_open_interest <= 0 are missing (mask_zero, the registered rule;
    mask_zero=False is the fix-round-1 detection diagnostic of D-B1-17 only, log(0) = -inf, and never feeds an arm)"""
    oi = oi[~oi.index.duplicated(keep='last')].sort_index()
    grid = pd.date_range(oi.index[0].floor('5min'), oi.index[-1].ceil('5min'), freq='5min', tz='UTC')
    g = oi.reindex(grid)
    with np.errstate(divide='ignore', invalid='ignore'): lo = np.log(g.where(g > 0)) if mask_zero else np.log(g)
    d60 = (lo - lo.shift(12)).values
    px = minutes_close.reindex(grid - pd.Timedelta(minutes=1), method='ffill').values
    dp = np.log(px) - np.log(np.r_[np.full(12, np.nan), px[:-12]])
    day = pd.DatetimeIndex((grid - pd.Timedelta(seconds=1)).floor('D'))
    X = pd.DataFrame(dict(d60=d60, dp=dp, day=day)).dropna(subset=['d60'])
    i_min = X.groupby('day')['d60'].idxmin()
    mday = pd.Series(X.loc[i_min.values, 'd60'].values, index=pd.DatetimeIndex(i_min.index))
    dpday = pd.Series(X.loc[i_min.values, 'dp'].values, index=mday.index)
    q05 = exp_q(mday, .05)
    burn = mday.index >= (oi.index[0] + pd.Timedelta(days=365)).normalize()
    fl = (mday < q05) & (dpday < 0) & burn
    days = pd.DatetimeIndex(mday.index[fl.values])
    return days, dict(days=int(len(days)), candidate_days=int(np.sum((mday < q05) & burn)), days_scored=int(np.sum(burn)), first_row=str(grid[0]),
                      burn_in_end=str((oi.index[0] + pd.Timedelta(days=365)).normalize()), q05_last=float(q05.dropna().iloc[-1]) if q05.notna().any() else None)

def post_trigger(A, trig_rows, e, a, b):
    """post-trigger scored origins (union of rows t .. t + w - 1) and the trigger row covering each"""
    w = KIND[A.kind]['w']; m = scored_mask(A, e, a, b); cover = np.full(A.n, -1)
    for t in sorted(trig_rows):
        cover[t:min(t + w, A.n)] = t
    rows = np.flatnonzero(m & (cover >= 0))
    return rows, cover[rows]

def b14_sample(items, e):
    """items: list of (panel, trigger rows, window); returns pooled O, E, dates of origins, trigger dates per origin"""
    O, E, td, od, asset, trig_dates = [], [], [], [], [], []
    for A, tr, (a, b) in items:
        tr = [t for t in tr if a <= A.idx[t] <= b]
        trig_dates += [A.idx[t] for t in tr]
        if not tr: continue
        rows, cov = post_trigger(A, tr, e, a, b)
        if not len(rows): continue
        O.append(A.y[e][rows]); E.append(A.p0[e][rows]); od.append(A.idx[rows].tz_convert('UTC').tz_localize(None).values)
        td.append(A.idx[cov].tz_convert('UTC').tz_localize(None).values); asset += [A.name] * len(rows)
    if not O: return None, trig_dates
    S = dict(O=np.concatenate(O), E=np.concatenate(E), odates=pd.DatetimeIndex(np.concatenate(od)).tz_localize('UTC'),
             tdates=pd.DatetimeIndex(np.concatenate(td)).tz_localize('UTC'), asset=np.array(asset))
    return S, trig_dates

def l0_all(items, e):
    """descriptive context: observed / Layer-0-predicted over every scored origin of the same assets and windows (not only post-trigger)"""
    O = E = 0.; n = 0
    for A, tr, (a, b) in items:
        m = scored_mask(A, e, a, b); O += float(np.nansum(A.y[e][m])); E += float(np.nansum(A.p0[e][m])); n += int(m.sum())
    return dict(O=O, E=E, n=n, ratio=O / E if E > 0 else None)

def b14_stats(S, trig_dates, key, seed):
    if S is None: return dict(n=0, triggers=len(trig_dates))
    td = pd.DatetimeIndex(sorted(set(trig_dates)))
    tc = LS.date_clusters(td, gap_days=30); cmap = dict(zip(td, tc))
    cl = np.array([cmap[t] for t in S['tdates']])
    Osum, Esum = float(S['O'].sum()), float(S['E'].sum())
    r = cboot(np.zeros(len(S['O'])), cl, seed, key, null=1., stat=lambda idx: S['O'][idx].sum() / S['E'][idx].sum() if S['E'][idx].sum() > 0 else np.nan)
    pp = pois_p_two(int(round(Osum)), Esum)
    return dict(ratio=r, O=Osum, E=Esum, p_boot=r['p_two'], p_pois=pp, p_two=float(max(r['p_two'], pp)), n_origins=int(len(S['O'])),
                triggers=int(len(td)), trigger_clusters=int(len(np.unique(tc))),
                by_asset={a: dict(O=float(S['O'][S['asset'] == a].sum()), E=float(S['E'][S['asset'] == a].sum()), n=int(np.sum(S['asset'] == a))) for a in sorted(set(S['asset']))})

def run_b14(PN, D, K, seed):
    log('B1.4: post-crash and post-flush state')
    res = {}; btc = PN['BTC']
    trad = [PN[k] for k in TRAD]; alts = [PN[k] for k in PN['_alts']]
    trig = {A.name: drop_triggers(A) for A in trad + alts + [btc]}
    items = [(A, trig[A.name], (T('1900-01-01'), CUT_TRAD)) for A in trad + alts] + [(btc, trig['BTC'], B14_BTC)]
    m = lib.minutes('2020-08-25', '2026-12-10'); mc = m.close[~m.index.duplicated(keep='last')].sort_index()
    fdays, finfo = oi_flush_days(D.oi, mc)
    frows = [btc.idx.get_loc(d) for d in fdays if d in btc.idx]
    fwin = (T(finfo['burn_in_end']).normalize(), T('2025-12-08'))
    for e in ('E7', 'E30'):
        arm = f'B1.4-drop3sd-{e}'; key = K[arm]
        S, td = b14_sample(items, e); o = dict(pooled=b14_stats(S, td, key, seed + (7 if e == 'E7' else 30)), layer0_all=l0_all(items, e))
        parts = {}
        for lab, it in (('traditional', [x for x in items if x[0].name in TRAD]), ('alts', [x for x in items if x[0].name in PN['_alts']]),
                        ('BTC S1', [(btc, trig['BTC'], lib.S1)]), ('BTC S2', [(btc, trig['BTC'], lib.S2)])):
            Sx, tdx = b14_sample(it, e); st = b14_stats(Sx, tdx, key, seed + 3)
            parts[lab] = {k: st.get(k) for k in ('O', 'E', 'n_origins', 'triggers', 'trigger_clusters')}
            parts[lab]['ratio'] = st['ratio']['est'] if 'ratio' in st else None
        o['parts'] = parts
        S3s, td3 = b14_sample([(btc, trig['BTC'], lib.S3)], e); o['s3'] = b14_stats(S3s, td3, key, seed + 4)
        Sb, tdb = b14_sample([(btc, trig['BTC'], B14_BTC)], e)
        if Sb is not None:
            o['btc_borderline'] = borderline_ratio(btc, e, Sb, B14_BTC)
        res[arm] = o
        arm = f'B1.4-oiflush-{e}'; key = K[arm]
        S, td = b14_sample([(btc, frows, fwin)], e); o = dict(pooled=b14_stats(S, td, key, seed + 11 + (7 if e == 'E7' else 30)), window=[str(fwin[0].date()), str(fwin[1].date())], detect=finfo,
                                                       layer0_all=l0_all([(btc, frows, fwin)], e))
        S3s, td3 = b14_sample([(btc, frows, lib.S3)], e); o['s3'] = b14_stats(S3s, td3, key, seed + 12)
        if S is not None: o['btc_borderline'] = borderline_ratio(btc, e, S, fwin)
        res[arm] = o
    res['_trigger_counts'] = {k: int(len(v)) for k, v in trig.items()}
    res['_flush_days'] = [str(d.date()) for d in fdays]
    return res

# ===================================================================================================================== borderline set (L.1 fail branch)
_BORDER = None
def border_set():
    global _BORDER
    if _BORDER is None:
        _BORDER = {k: set(pd.DatetimeIndex(pd.to_datetime(v)).tz_localize('UTC')) for k, v in json.load(open(os.path.join(lib.OUT, 'L', 'registry_borderline.json'))).items()}
    return _BORDER

def borderline_list(A, e, rows):
    if e not in border_set(): return dict(n=0, dates=[])
    bs = border_set()[e]; d = [A.idx[r] for r in rows if A.idx[r] in bs]
    return dict(n=len(d), dates=[str(x.date()) for x in d])

def borderline_effect(A, e, S, fn):
    """Delta recomputed with the event flags of borderline-origin blocks flipped (reference)"""
    if e not in border_set(): return dict(n=0)
    bs = border_set()[e]; mask = np.array([d in bs for d in S['dates']])
    y = S['y'].copy(); y[mask] = 1 - y[mask]
    win_dates = sorted(str(d.date()) for d in bs if S['dates'].min() <= d <= S['dates'].max())
    return dict(n=int(mask.sum()), dates=[str(d.date()) for d in S['dates'][mask]], window_set=win_dates, delta_flipped=fn(y) if mask.any() else None)

def borderline_ratio(A, e, S, win):
    if e not in border_set(): return dict(n=0)
    bs = border_set()[e]; mask = np.array([d in bs for d in S['odates']])
    O = S['O'].copy(); O[mask] = 1 - O[mask]
    return dict(n=int(mask.sum()), dates=[str(d.date()) for d in S['odates'][mask]], window_set=sorted(str(d.date()) for d in bs if win[0] <= d <= win[1]),
                ratio_flipped=float(O.sum() / S['E'].sum()) if mask.any() and S['E'].sum() > 0 else None)

# ===================================================================================================================== verdicts and family tests
def verdicts(R11, R12, R13, R14, power):
    V = {}
    P = {}
    for arm in ('B1.1-F3F4', 'B1.1-F4b'): P[arm] = R11[arm]['pooled']['delta']['p_two']
    for arm in ('B1.2-bottom', 'B1.2-top'): P[arm] = R12[arm]['pooled']['p_two']
    for arm in HOLM8[4:]: P[arm] = R14[arm]['pooled'].get('p_two', 1.)
    h8 = dict(zip(HOLM8, LS.holm([P[a] for a in HOLM8]))); h6 = dict(zip(HOLM6, LS.holm([P[a] for a in HOLM6])))
    for arm in ('B1.1-F3F4', 'B1.1-F4b'):
        o = R11[arm]; c = {}
        c['i_pooled'] = bool(o['pooled']['delta']['est'] > 0 and h8[arm] < .05)
        cm = o['pooled'].get('crash_minus_mirror', {})
        c['ii_mirror'] = bool(cm and cm['est'] > 0 and cm['ci95'][0] > 0)
        s1, s2 = o['btc']['S1'], o['btc']['S2']
        def win_ok(w): return bool(w.get('n_blocks') and w['delta']['est'] > 0 and w.get('calib', {}).get('ok') and w['calib']['point_ok'] and w['calib']['ci_covers_1'])
        c['iii_btc'] = bool(win_ok(s1) and win_ok(s2))
        c['iii_btc_sign_only'] = bool(s1.get('n_blocks') and s2.get('n_blocks') and s1['delta']['est'] > 0 and s2['delta']['est'] > 0)
        c['iv_alts'] = bool(o['alts'].get('n_blocks') and o['alts']['delta']['est'] > 0)
        s3 = o['btc']['S3']; s3d = s3.get('delta', {})
        if not s3.get('n_blocks') or s3.get('active_share', 0) == 0: s3v = 'S3 kill not applicable'; s3ok = True
        else:
            s3ok = s3d['est'] > 0; s3v = 'same sign' if s3ok else ('contradicted in S3' if s3d['est'] < 0 and s3d['se'] and abs(s3d['est']) > s3d['se'] else 'opposite or zero sign')
        rule = c['i_pooled'] and c['ii_mirror'] and c['iii_btc'] and c['iv_alts']
        passed = bool(rule and s3ok and o['placebo']['exceeds'])
        est = bool(s1.get('calib', {}).get('established') and s2.get('calib', {}).get('established'))
        V[arm] = dict(conditions=c, holm8_p=h8[arm], holm6_p=h6[arm], raw_p=P[arm], s3=s3v, placebo_exceeds=o['placebo']['exceeds'], rule_met=bool(rule), passed=passed,
                      calibration='established' if est else 'calibration not established', label=power.get(arm, {}).get('label'),
                      status='passed' if passed else 'failed')
    for arm in ('B1.2-bottom', 'B1.2-top'):
        o = R12[arm]; c = {}
        c['pooled'] = bool(o['pooled']['found_delta'] > 0 and h8[arm] < .05)
        dv = o['dvol'].get('S1+S2', {}); c['dvol_same_sign'] = bool(dv.get('n_blocks') and dv['delta']['est'] > 0)
        s3 = o['dvol'].get('S3', {})
        if not s3.get('n_blocks') or not s3.get('active'): s3v = 'S3 kill not applicable'; s3ok = True
        else:
            d3 = s3['delta']; s3ok = d3['est'] > 0; s3v = 'same sign' if s3ok else ('contradicted in S3' if d3['est'] < 0 and d3['se'] and abs(d3['est']) > d3['se'] else 'opposite or zero sign')
        rule = c['pooled'] and c['dvol_same_sign']; passed = bool(rule and s3ok and o['placebo']['exceeds'])
        V[arm] = dict(conditions=c, holm8_p=h8[arm], holm6_p=h6[arm], raw_p=P[arm], sign=o['pooled']['sign'], s3=s3v, placebo_exceeds=o['placebo']['exceeds'],
                      rule_met=bool(rule), passed=passed, label=power.get(arm, {}).get('label'), status='passed' if passed else 'failed')
    rule13 = bool(R13['btc_all_meet'] and R13['decade_share'] >= .8)
    s3e = R13.get('s3_effect')
    s3ok13 = True if s3e is None else s3e > 0
    V['B1.3'] = dict(conditions=dict(btc_all_16=R13['btc_all_meet'], btc_cells_meet=R13['btc_cells_meet'], decade_share=R13['decade_share']),
                     raw_meets=dict(btc_all_16=R13['btc_all_meet_raw'], btc_cells_meet=R13['btc_cells_meet_raw'], decade_share=R13['decade_share_raw']),
                     s3=('S3 effect ' + ('n/a' if s3e is None else f'{s3e:+.3f}')), rule_met=rule13, passed=bool(rule13 and s3ok13),
                     label=power.get('B1.3', {}).get('label'), status='passed' if (rule13 and s3ok13) else 'failed')
    for arm in HOLM8[4:]:
        o = R14[arm]; st = o['pooled']
        if not st.get('n_origins'): cat = 'not testable: no post-trigger origins'; ratio = None
        else:
            ratio = st['ratio']['est']
            cat = ('CI below 1' if ratio < 1 else 'CI above 1') if h8[arm] < .05 else 'CI contains 1'
        s3 = o.get('s3', {})
        if cat == 'CI below 1':
            if not s3.get('n_origins'): s3v = 'S3 kill not applicable'; s3ok = True
            else:
                r3 = s3['ratio']['est']; s3ok = r3 < 1
                s3v = 'same side' if s3ok else ('contradicted in S3' if s3['ratio']['se'] and (r3 - 1) > s3['ratio']['se'] else 'opposite side or equal')
        else: s3v = ('S3 ratio ' + (f"{s3['ratio']['est']:.3f}" if s3.get('n_origins') else 'n/a') + ' (reported)'); s3ok = True
        passed = bool(cat == 'CI below 1' and s3ok)
        V[arm] = dict(category=cat, ratio=ratio, holm8_p=h8[arm], holm6_p=h6.get(arm), raw_p=P[arm], s3=s3v, rule_met=cat == 'CI below 1', passed=passed,
                      label=power.get(arm, {}).get('label'), status='passed' if passed else 'failed')
    return V, dict(raw_p=P, holm8=h8, holm6=h6)

def btc_family(R11, R12, K, seed):
    """Holm (primary, D6.2) on the one-sided cluster p of the BTC members' Delta log score per window, StepM cross-check (reported)"""
    out = {}
    for w in ('S1', 'S2'):
        ser = {}
        for arm in ('B1.1-F3F4', 'B1.1-F4b'):
            if w in R11[arm]['btc_series']: ser[arm] = R11[arm]['btc_series'][w]
        for arm in ('B1.2-bottom', 'B1.2-top'):
            if w in R12[arm]['btc_series']: ser[arm] = R12[arm]['btc_series'][w]
        p = {}
        for arm in ser:
            src = R11[arm]['btc'][w]['delta'] if arm.startswith('B1.1') else R12[arm]['dvol'][w]['delta']
            p[arm] = src['p_le']
        names = list(ser); adj = dict(zip(names, LS.holm([p[a] for a in names]))) if names else {}
        Dm = pd.concat(ser, axis=1).sort_index() if ser else None
        sm = None
        if Dm is not None and len(Dm) >= 10:
            r = LS.stepm(Dm, B=B_BOOT, seed=seed + 90, key=K['B1.1-F3F4']); sm = dict(zip(r['names'], [dict(t=float(t), p_adj=float(q)) for t, q in zip(r['t'], r['p_adj'])]))
        out[w] = dict(p_one=p, holm=adj, stepm=sm, members=names, window_note='B1.1 on the standard windows, B1.2 on the DVOL windows')
    return out

# ===================================================================================================================== build and run
def build_all(D, K):
    key = K['B1.1-F3F4']; PN = {}
    log('panels: traditional')
    for k in TRAD + ('SP500',): PN[k] = build_panel(k, D.trad[k], 'trading', key)
    PN['_pair_SP500'] = PN['SP500']; PN['_pair_NASDAQ'] = PN['NASDAQ']; PN['_pair_BRENT'] = PN['BRENT']
    log('panels: alts'); PN['_alts'] = []
    for aid, c in D.alts.items():
        if len(c) < 2: continue                                 # every asset id enters; a short id simply has no Layer 0 and no block
        PN[aid] = build_panel(aid, c, 'crypto', key); PN['_alts'].append(aid)
    log('panel: BTC')
    if D.synthetic:
        reg = lib.crash_registry(D.btc_close); sh = lib.ewma_sigma(D.btc_close); sw = None
    else:
        reg = pd.read_csv(os.path.join(lib.OUT, 'crash_registry.csv'), index_col=0, parse_dates=True, float_precision='round_trip')
        want = open(os.path.join(lib.OUT, 'crash_registry.sha256')).read().split()[0]
        if lib.sha256_file(os.path.join(lib.OUT, 'crash_registry.csv')) != want: raise RuntimeError('crash registry hash differs from out/crash_registry.sha256')
        reg.index = pd.DatetimeIndex(reg.index).tz_convert('UTC') if pd.DatetimeIndex(reg.index).tz is not None else pd.DatetimeIndex(reg.index).tz_localize('UTC')
        reg2 = lib.crash_registry(D.btc_close)
        for c in ('E7', 'E30', 'F7', 'F30', 'M30', 'sigma'):
            a_, b_ = reg[c].values, reg2[c].reindex(reg.index).values
            if not np.array_equal(np.isnan(a_), np.isnan(b_)) or np.nanmax(np.abs(a_ - b_)) > 1e-9: raise RuntimeError(f'registry column {c} differs from lib.crash_registry()')
        if not np.allclose(reg.close.values, D.btc_close.reindex(reg.index).values): raise RuntimeError('registry close differs from the engine close')
        sh, sw = lib.sigma_hat(D.btc_close, key=key)
    PN['BTC'] = build_panel('BTC', D.btc_close, 'crypto', key, sig_hat=sh, registry=reg)
    PN['_switch'] = str(sw.date()) if sw is not None else None
    VR = {}
    for iv, und in PAIRS:
        if D.trad.get(iv) is not None and len(D.trad[iv]): VR[iv] = vrp_flags(PN[und], D.trad[iv], 252.)
    VR['DVOL'] = vrp_flags(PN['BTC'], D.dvol, 365.)
    if len(D.bvol): VR['BVOL'] = vrp_flags(PN['BTC'], D.bvol, 365.)
    return PN, VR

def panel_info(PN, VR):
    info = {}
    for k, A in PN.items():
        if k.startswith('_') or not isinstance(A, Panel): continue
        fv = lambda m: str(A.idx[np.flatnonzero(m)[0]].date()) if np.any(m) else None
        info[k] = dict(kind=A.kind, first=str(A.idx[0].date()), last=str(A.idx[-1].date()), rows=A.n,
                       layer0_first={e: fv(np.isfinite(A.p0[e])) for e in A.p0}, clipped=A.clipped,
                       flag_first_active={f: fv(v > 0) for f, v in A.flags.items()}, flag_share={f: float(np.mean(v > 0)) for f, v in A.flags.items()})
    for k, V in VR.items():
        info['VRP_' + k] = dict(start=str(V['start'].date()) if V['start'] is not None else None, bottom_share=float(np.mean(V['bottom'] > 0)), top_share=float(np.mean(V['top'] > 0)))
    return info

def load_power():
    p = pd.read_csv(os.path.join(lib.OUT, 'power.csv')); p = p[p.kind == 'arm']
    want = open(os.path.join(lib.OUT, 'power.sha256')).read().split()[0]
    if lib.sha256_file(os.path.join(lib.OUT, 'power.csv')) != want: raise RuntimeError('power.csv hash differs from out/power.sha256')
    return {r.arm: dict(label=r.label, power=r.power_at_delta, delta=r.delta_star, mc_se=r.mc_se) for r in p.itertuples() if str(r.entry).startswith('B1.')}

def compute(D, K):
    t0 = time.time()
    PN, VR = build_all(D, K)
    R11 = run_b11(PN, K, SEEDS['B1.1'])
    R12 = run_b12(PN, VR, K, SEEDS['B1.2'])
    R13 = run_b13(PN, K, SEEDS['B1.3'])
    R14 = run_b14(PN, D, K, SEEDS['B1.4'])
    power = load_power()
    V, H = verdicts(R11, R12, R13, R14, power)
    fam = btc_family(R11, R12, K, SEEDS['B1.1'])
    return dict(PN=PN, VR=VR, R11=R11, R12=R12, R13=R13, R14=R14, V=V, H=H, fam=fam, power=power, info=panel_info(PN, VR), elapsed=time.time() - t0, notes=D.notes,
                alt_ids=D.alt_ids, switch=PN.get('_switch'))

def jsonable(x):
    if isinstance(x, dict): return {str(k): jsonable(v) for k, v in x.items() if not str(k).startswith('_') or k in ('_trigger_counts', '_flush_days')}
    if isinstance(x, (list, tuple)): return [jsonable(v) for v in x]
    if isinstance(x, (np.bool_,)): return bool(x)
    if isinstance(x, (np.integer,)): return int(x)
    if isinstance(x, (np.floating, float)): return None if not np.isfinite(x) else float(x)
    if isinstance(x, pd.Series): return None
    if isinstance(x, (pd.Timestamp,)): return str(x)
    if isinstance(x, np.ndarray): return None
    return x

def save_series(res):
    """BTC Delta log-score series (for B2's joint family test) and the BTC Layer 0 / flag panel (for B2 and B3)"""
    os.makedirs(OUTD, exist_ok=True); rows = []
    for arm, o in list(res['R11'].items()) + list(res['R12'].items()):
        for w, s in o['btc_series'].items():
            for d, v in s.items(): rows.append(dict(arm=arm, window=w, origin=str(d.date()), dlogscore=float(v)))
    pd.DataFrame(rows).to_csv(os.path.join(OUTD, 'btc_dlogscore_series.csv'), index=False)
    A = res['PN']['BTC']; VR = res['VR']
    P = pd.DataFrame(dict(date=[str(d.date()) for d in A.idx], close=A.close.values, sigma_hat=A.sh.values, ewma_sigma=A.es.values, sigma_trailing=A.sigma,
                          L0_E7=A.p0['E7'], L0_E30=A.p0['E30'], L0_M30=A.p0['M30'], L0_F7=res['R13']['_p']['raw']['F7'], L0_F30=res['R13']['_p']['raw']['F30'],
                          L0R_E7=res['R13']['_p']['recal']['E7'], L0R_E30=res['R13']['_p']['recal']['E30'], L0R_F7=res['R13']['_p']['recal']['F7'], L0R_F30=res['R13']['_p']['recal']['F30'],
                          F3=A.flags['F3'], F4=A.flags['F4'], F4b=A.flags['F4b'], VRP_DVOL_bottom=VR['DVOL']['bottom'], VRP_DVOL_top=VR['DVOL']['top']))
    P.to_csv(os.path.join(OUTD, 'btc_layer0_flags.csv'), index=False, float_format='%.10g')

def update_register(res, REG, K):
    V = res['V']; out = {}
    for arm, entry, hyp in ARMS:
        v = V[arm]; k = K[arm]
        if entry == 'B1.1': d = res['R11'][arm]['pooled']['delta']; sr, n = d['t'], d['n']
        elif entry == 'B1.2':
            o = res['R12'][arm]['pooled']; d = o['plus'] if o['sign'] > 0 else o['minus']; sr, n = d['t'], d['n']
        elif entry == 'B1.3': sr, n = None, int(sum(c['n'] for c in res['R13']['btc'].values()))
        else:
            st = res['R14'][arm]['pooled']; sr = st['ratio']['t'] if st.get('n_origins') else None; n = st.get('n_origins', 0)
        sr = float(sr) if sr is not None and np.isfinite(sr) else None
        note = (v.get('category') + '; ' if 'category' in v else '') + ('rule met' if v['rule_met'] else 'rule not met') + f"; label {v.get('label')}"
        REG.update(k, 'ran', sr=sr, n=n); REG.update(k, v['status'], sr=sr, n=n, note=note)
        out[arm] = dict(status=v['status'], sr=sr, n=n, note=note, key=k)
    return out

def main():
    global LOGF
    t0 = time.time(); os.makedirs(OUTD, exist_ok=True); LOGF = os.path.join(OUTD, 'run_log.txt')
    prereg = lib.check_prereg(); lib.check_snapshot()
    REG = lib.register()
    if any('batch B1 (crash model' in r.get('name', '') for r in REG.T.rows()): raise SystemExit('B1 trials already registered: a rerun must be registered as a counted variant')
    K = register_all(REG); log('registered', len(K), 'trials')
    D = load_real(); log('data loaded')
    res = compute(D, K)
    REG.vault_open('B1')
    res['trial_status'] = update_register(res, REG, K)
    res['keys'] = K; res['prereg_sha256'] = prereg; res['elapsed_s'] = time.time() - t0
    res['code_sha256'] = {os.path.basename(p): lib.sha256_file(p) for p in code_files() if os.path.exists(p)}
    save_series(res)
    out = jsonable({k: v for k, v in res.items() if k not in ('PN', 'VR')})
    out['R13'] = jsonable({k: v for k, v in res['R13'].items() if k != '_p'})
    with open(os.path.join(OUTD, 'B1.json'), 'w') as f: json.dump(out, f, indent=1, default=str)
    import pickle
    with open(os.path.join(lib.SCRATCH, 'b1_raw.pkl'), 'wb') as f: pickle.dump(dict(out=out), f)
    log('done', round(time.time() - t0), 's')
    return res

def dev(seed=7):
    """development run on synthetic series with a throw-away register (2.13); prints only synthetic numbers"""
    global LOGF
    LOGF = None
    with lib.temp_register() as REG:
        K = register_all(REG)
        R = load_real_inputs_for_dev()
        D = load_synthetic(R)
        res = compute(D, K)
        res['trial_status'] = update_register(res, REG, K)
    return res

def load_real_inputs_for_dev():
    """price inputs only (no event, flag or outcome is computed on them here): their dates and returns seed the synthetic series"""
    D = Data(); D.trad = {}
    for k, sid in FRED_IDS.items():
        s = lib.fred(sid).dropna(); s = s[(s > 0) & (s.index <= CUT_TRAD)]; s.index = s.index.normalize(); D.trad[k] = s[~s.index.duplicated(keep='last')]
    D.alts = {}; D.alt_ids = {}; D.alt_ids_lib = {}
    for s in ALTS:
        x, D.alt_ids_lib[s] = alt_klines(s); D.alt_ids[s] = {}
        for aid, g in x.groupby('asset_id'):
            c = g.close.astype(float); c = c[c > 0]; c.index = c.index.normalize(); c = c[~c.index.duplicated(keep='last')].sort_index(); D.alts[aid] = c
            D.alt_ids[s][aid] = [str(c.index[0].date()), str(c.index[-1].date()), int(len(c))]
    D.btc_close = lib.daily_close('engine')
    D.dvol = lib.deribit_dvol('1D', '2021-03-24', '2026-12-08').close.astype(float); D.dvol.index = D.dvol.index.normalize()
    D.bvol = bvol_daily('2023-06-20', '2025-12-08')
    M = lib.metrics(); D.oi = M['sum_open_interest'].astype(float)
    return D

# ===================================================================================================================== fix round 1
FIX1_ENTRIES = ('B1.1', 'B1.4')
FIX1_NOTE = ('fix round 1 (verifier, D-B1-16): rerun with split_assets_b1, the corrected copy of lib.split_assets, which split TRXUSDT at '
             '2024-12-03 without a gap (ns step on a ms index); every arm of B1.1 and B1.4 rerun and counted (2.14); B1.2, B1.3 carried')

def _js(x): return json.loads(json.dumps(jsonable(x), default=str))

def _cmp(a, b, path='', out=None):
    """paths where two JSON trees differ (numbers compared exactly)"""
    if out is None: out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b: out.append(f'{path}/{k} (missing on one side)'); continue
            _cmp(a[k], b[k], f'{path}/{k}', out)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b): out.append(f'{path} (length {len(a)} vs {len(b)})')
        else:
            for i, (x, y) in enumerate(zip(a, b)): _cmp(x, y, f'{path}[{i}]', out)
    elif a != b: out.append(f'{path} ({a!r} vs {b!r})')
    return out

def oi_zero_info(oi, mc, fdays):
    """D-B1-17: zero (and missing) sum_open_interest rows of the Binance metrics cache, and what detection would give if zeros were read as
    log(0) instead of missing (detection only; no outcome is computed and nothing feeds an arm)"""
    oi = oi[~oi.index.duplicated(keep='last')].sort_index()
    z = oi.index[(oi <= 0).values]; nn = int(oi.isna().sum())
    zd = pd.DatetimeIndex((z - pd.Timedelta(seconds=1)).floor('D')).unique().sort_values()
    burn = (oi.index[0] + pd.Timedelta(days=365)).normalize()
    u_days, u_info = oi_flush_days(oi, mc, mask_zero=False)
    fset, uset, zset = set(fdays), set(u_days), set(zd)
    by_year = pd.Series(1, index=z).groupby(z.year).sum() if len(z) else pd.Series(dtype=int)
    return dict(rows=int(len(z)), nan_rows=nn, rows_total=int(len(oi)), first=str(z.min()) if len(z) else None, last=str(z.max()) if len(z) else None,
                by_year={int(k): int(v) for k, v in by_year.items()}, engine_days=int(len(zd)), engine_days_after_burn_in=int(np.sum(zd >= burn)),
                days=[str(d.date()) for d in zd], flush_days_on_a_zero_day=[str(d.date()) for d in fdays if d in zset],
                unmasked=dict(flush_days=int(len(u_days)), candidate_days=u_info['candidate_days'], added=[str(d.date()) for d in sorted(uset - fset)],
                              removed=[str(d.date()) for d in sorted(fset - uset)], added_on_a_zero_day=int(sum(1 for d in uset - fset if d in zset))))

def b13_tolerance_readings(R13):
    """D-B1-8 (fix round 1): B1.3's 'calibration-in-the-large within +-25% of the observed rate', coded |obs/pred - 1| <= 0.25, beside the
    literal alternative |pred/obs - 1| <= 0.25, recounted from the stored cells (slope and event conditions unchanged); decides nothing"""
    def m_reg(c): r = c.get('obs_pred'); return bool(c.get('ok') and c.get('point_ok') and r is not None and abs(r - 1) <= .25)
    def m_alt(c): r = c.get('obs_pred'); return bool(c.get('ok') and c.get('point_ok') and r is not None and r > 0 and abs(1 / r - 1) <= .25)
    out = {}
    decs = sorted({k.split('|')[0] for k in R13['trad']})
    for nm in ('raw', 'recal'):
        sfx = '' if nm == 'recal' else '_raw'
        b_reg = sum(m_reg(c[nm]) for c in R13['btc'].values()); b_alt = sum(m_alt(c[nm]) for c in R13['btc'].values())
        if b_reg != R13['btc_cells_meet' + sfx]: raise RuntimeError(f'B1.3 recount differs from the stored count ({nm})')
        d_reg = {d: all(m_reg(R13['trad'].get(f'{d}|{e}', {}).get(nm, {})) for e in ('E7', 'E30')) for d in decs}
        d_alt = {d: all(m_alt(R13['trad'].get(f'{d}|{e}', {}).get(nm, {})) for e in ('E7', 'E30')) for d in decs}
        if d_reg != R13['decades_meet' + sfx]: raise RuntimeError(f'B1.3 decade recount differs from the stored one ({nm})')
        out[nm] = dict(btc_cells=int(b_reg), btc_cells_alt=int(b_alt), btc_cells_differ=[k for k, c in R13['btc'].items() if m_reg(c[nm]) != m_alt(c[nm])],
                       s3_cells_differ=[k for k, c in R13['btc_s3'].items() if m_reg(c[nm]) != m_alt(c[nm])],
                       decade_share=float(np.mean(list(d_reg.values()))), decade_share_alt=float(np.mean(list(d_alt.values()))),
                       trad_cells_differ=[k for k, c in R13['trad'].items() if m_reg(c[nm]) != m_alt(c[nm])],
                       daily_ref=int(sum(m_reg(c[nm]) for c in R13['btc_daily_ref'].values())), daily_ref_alt=int(sum(m_alt(c[nm]) for c in R13['btc_daily_ref'].values())))
    out['rule_met'] = bool(out['recal']['btc_cells'] == 16 and out['recal']['decade_share'] >= .8)
    out['rule_met_alt'] = bool(out['recal']['btc_cells_alt'] == 16 and out['recal']['decade_share_alt'] >= .8)
    return out

def _arm_sr_n(arm, R11, R14):
    if arm.startswith('B1.1'): d = R11[arm]['pooled']['delta']; sr, n = d['t'], d['n']
    else:
        st = R14[arm]['pooled']; sr = st['ratio']['t'] if st.get('n_origins') else None; n = st.get('n_origins', 0)
    return (float(sr) if sr is not None and np.isfinite(sr) else None), n

def fix1_core(J0, D, REG, ref_series=None, ref_panel=None):
    """the counted fix-round-1 rerun of B1.1 and B1.4 (see the module docstring); returns the new B1.json content"""
    t0 = time.time(); prereg = lib.check_prereg()
    K0 = dict(J0['keys']); K1 = {}
    for arm, entry, hyp in ARMS:
        if entry in FIX1_ENTRIES:
            K1[arm] = REG.register('F-CRASH', f'{arm} {hyp}: batch B1 (crash model, price/vol and implied-vol layers)', dict(arm_config(arm), fix_round=1),
                                   ('1949-05-16', '2026-12-08'), code_files(), kind='variant', note=FIX1_NOTE)
    log('fix round 1: registered', len(K1), 'counted variant trials (B1.1, B1.4)')
    K = dict(K0); K.update(K1)
    PN, VR = build_all(D, K)
    R11 = run_b11(PN, K, SEEDS['B1.1'])
    R14 = run_b14(PN, D, K, SEEDS['B1.4'])
    REG.vault_open('B1 fix round 1')                       # BTC S3 (B1.1 kill check, B1.4 S3 rows) read again (2.9)
    btc = PN['BTC']; frows = [btc.idx.get_loc(T(d)) for d in R14['_flush_days'] if T(d) in btc.idx]
    for e in ('E7', 'E30'):                                 # which S3 trigger days have scored post-trigger origins (descriptive)
        S3s, td3 = b14_sample([(btc, frows, lib.S3)], e)
        R14[f'B1.4-oiflush-{e}']['s3']['trigger_days'] = [str(d.date()) for d in sorted(set(td3))]
        R14[f'B1.4-oiflush-{e}']['s3']['scored_trigger_days'] = [str(d.date()) for d in sorted(set(S3s['tdates']))] if S3s is not None else []
    power = load_power()
    V, H = verdicts(R11, J0['R12'], J0['R13'], R14, power)
    n11, n14, nV, nH = _js(R11), _js(R14), _js(V), _js(H)
    # ---- numbers without an alt input must equal the registered run
    same = {}
    for arm in ('B1.1-F3F4', 'B1.1-F4b'):
        for part in ('pooled', 'btc', 'placebo'): same[f'R11/{arm}/{part}'] = _cmp(n11[arm][part], J0['R11'][arm][part])
    for arm in ('B1.4-oiflush-E7', 'B1.4-oiflush-E30'):
        a = {k: v for k, v in n14[arm].items()}; a['s3'] = {k: v for k, v in a['s3'].items() if k not in ('trigger_days', 'scored_trigger_days')}
        same[f'R14/{arm}'] = _cmp(a, J0['R14'][arm])
    for arm in ('B1.4-drop3sd-E7', 'B1.4-drop3sd-E30'):
        for part in ('s3', 'btc_borderline'): same[f'R14/{arm}/{part}'] = _cmp(n14[arm].get(part), J0['R14'][arm].get(part))
        for lab in ('traditional', 'BTC S1', 'BTC S2'): same[f'R14/{arm}/parts/{lab}'] = _cmp(n14[arm]['parts'][lab], J0['R14'][arm]['parts'][lab])
    same['R14/_flush_days'] = _cmp(n14['_flush_days'], J0['R14']['_flush_days'])
    ni = _js(panel_info(PN, VR))
    for k in ni:
        if not k.startswith('TRXUSDT'): same[f'info/{k}'] = _cmp(ni[k], J0['info'].get(k))
    for arm in ('B1.2-bottom', 'B1.2-top', 'B1.3'):
        same[f'V/{arm}/status'] = _cmp(nV[arm]['status'], J0['V'][arm]['status'])
    if ref_series is not None:                              # the BTC dLS series written for B2 (out/B1/btc_dlogscore_series.csv)
        bad = []
        for arm in ('B1.1-F3F4', 'B1.1-F4b'):
            for w, s in R11[arm]['btc_series'].items():
                r = ref_series[(ref_series.arm == arm) & (ref_series.window == w)]
                if len(r) != len(s) or list(r.origin) != [str(d.date()) for d in s.index] or not np.allclose(r.dlogscore.values, s.values, rtol=1e-12, atol=0): bad.append(f'{arm}/{w}')
        same['btc_dlogscore_series.csv (B1.1)'] = bad
    if ref_panel is not None:                               # the BTC panel written for B2 and B3 (out/B1/btc_layer0_flags.csv)
        bad = []
        if list(ref_panel.date) != [str(d.date()) for d in btc.idx]: bad.append('dates')
        for col, v in (('L0_E7', btc.p0['E7']), ('L0_E30', btc.p0['E30']), ('L0_M30', btc.p0['M30']), ('F3', btc.flags['F3']), ('F4', btc.flags['F4']), ('F4b', btc.flags['F4b'])):
            a_ = ref_panel[col].values.astype(float); b_ = np.asarray(v, float)
            if not (np.array_equal(np.isnan(a_), np.isnan(b_)) and np.allclose(a_[~np.isnan(a_)], b_[~np.isnan(b_)], rtol=1e-9, atol=0)): bad.append(col)
        same['btc_layer0_flags.csv (BTC panel)'] = bad
    n_bad = sum(len(v) for v in same.values())
    log('fix round 1: identity checks', 'all identical' if not n_bad else f'{n_bad} differences: ' + '; '.join(f'{k}: {v[:3]}' for k, v in same.items() if v))
    # ---- register: the counted reruns, the superseded registered-run lines archived
    tr = dict(J0['trial_status'])
    for arm in K1:
        v = V[arm]; sr, n = _arm_sr_n(arm, R11, R14)
        note = (v.get('category') + '; ' if 'category' in v else '') + ('rule met' if v['rule_met'] else 'rule not met') + f"; label {v.get('label')}"
        REG.update(K1[arm], 'ran', sr=sr, n=n); REG.update(K1[arm], v['status'], sr=sr, n=n, note=note + ' (fix round 1 rerun)')
        REG.update(K0[arm], 'archived', note='superseded by the counted fix-round-1 rerun (D-B1-16) under key ' + K1[arm][:16])
        tr[arm] = dict(status=v['status'], sr=sr, n=n, note=note + ' (fix round 1 rerun)', key=K1[arm])
    corrected = {}
    for arm in ('B1.2-bottom', 'B1.2-top', 'B1.3'):
        a0, a1 = J0['V'][arm]['status'], V[arm]['status']
        if a0 != a1:
            REG.update(K0[arm], a1, note=f'corrected after the F-CRASH Holm recompute of fix round 1 (D-B1-16): {a0} -> {a1}')
            corrected[arm] = (a0, a1); tr[arm] = dict(tr[arm], status=a1, note=tr[arm]['note'] + f'; fix round 1: {a0} -> {a1}')
    # ---- what changed (first run -> rerun)
    ch = {}
    for arm in ('B1.1-F3F4', 'B1.1-F4b'):
        ch[arm] = dict(alts_first=J0['R11'][arm]['alts'], alts=n11[arm]['alts'])
    for arm in ('B1.4-drop3sd-E7', 'B1.4-drop3sd-E30'):
        ch[arm] = dict(pooled_first={k: v for k, v in J0['R14'][arm]['pooled'].items() if k != 'by_asset'}, pooled={k: v for k, v in n14[arm]['pooled'].items() if k != 'by_asset'},
                       alts_first=J0['R14'][arm]['parts']['alts'], alts=n14[arm]['parts']['alts'], layer0_all_first=J0['R14'][arm]['layer0_all'], layer0_all=n14[arm]['layer0_all'])
    ch['holm'] = dict(first=J0['H'], fix=nH)
    ch['status'] = {a: dict(first=J0['V'][a]['status'], fix=nV[a]['status'], rule_met_first=J0['V'][a]['rule_met'], rule_met_fix=nV[a]['rule_met']) for a in nV}
    ch['trigger_counts'] = dict(first=J0['R14']['_trigger_counts'], fix=n14['_trigger_counts'])
    mc = lib.minutes('2020-08-25', '2026-12-10'); mc = mc.close[~mc.index.duplicated(keep='last')].sort_index()
    oz = oi_zero_info(D.oi, mc, [T(d) for d in R14['_flush_days']])
    b13 = b13_tolerance_readings(J0['R13'])
    out = dict(J0)
    out.update(R11=n11, R14=n14, V=nV, H=nH, info=ni, alt_ids=D.alt_ids, alt_ids_lib=getattr(D, 'alt_ids_lib', {}), trial_status=tr, keys_fix1=K1)
    out['fix_round_1'] = dict(when=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), note=FIX1_NOTE, entries=list(FIX1_ENTRIES), keys=K1, archived=[K0[a] for a in K1],
                              corrected_status=corrected, identity_checks=same, identity_differences=n_bad, changes=ch, oi_zero=_js(oz), b13_tolerance=_js(b13),
                              elapsed_s=time.time() - t0, prereg_sha256=prereg, prereg_sha256_after=lib.check_prereg(),
                              code_sha256={os.path.basename(p): lib.sha256_file(p) for p in code_files() if os.path.exists(p)})
    return out

def fix1():
    """fix round 1 on real data (one counted run): B1.1 and B1.4 rerun, B1.2 and B1.3 carried, out/B1/B1.json rewritten (the registered
    run's file kept as out/B1/B1_registered_run.json)"""
    global LOGF
    import shutil
    LOGF = os.path.join(OUTD, 'run_log.txt'); t0 = time.time()
    lib.check_prereg(); lib.check_snapshot()
    pj = os.path.join(OUTD, 'B1.json'); J0 = json.load(open(pj))
    if J0.get('fix_round_1'): raise SystemExit('fix round 1 already ran (B1.json has fix_round_1)')
    first = os.path.join(OUTD, 'B1_registered_run.json')
    if not os.path.exists(first): shutil.copyfile(pj, first)
    ref_series = pd.read_csv(os.path.join(OUTD, 'btc_dlogscore_series.csv'), float_precision='round_trip')
    ref_panel = pd.read_csv(os.path.join(OUTD, 'btc_layer0_flags.csv'), float_precision='round_trip')
    log('fix round 1: start')
    D = load_real(); log('data loaded (alt ids by split_assets_b1)')
    out = fix1_core(J0, D, lib.register(), ref_series=ref_series, ref_panel=ref_panel)
    with open(pj, 'w') as f: json.dump(out, f, indent=1, default=str)
    log('fix round 1 done', round(time.time() - t0), 's')
    return out

def fix1_dev(seed=7):
    """the fix-round-1 code path on synthetic series with a throw-away register (2.13): prints only synthetic numbers and the check counts"""
    global LOGF
    LOGF = None
    with lib.temp_register() as REG:
        K0 = register_all(REG); R = load_real_inputs_for_dev(); D = load_synthetic(R)
        res = compute(D, K0); res['trial_status'] = update_register(res, REG, K0)
        J0 = _js({k: v for k, v in res.items() if k not in ('PN', 'VR', 'R13')}); J0['R13'] = _js({k: v for k, v in res['R13'].items() if k != '_p'}); J0['keys'] = K0
        out = fix1_core(J0, D, REG)
        rows = REG.T.rows()
    print('dev: identity differences', out['fix_round_1']['identity_differences'], '; register lines', len(rows), '; kinds',
          sorted({(r['kind'], r['status']) for r in rows}))
    return out

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'run': main()
    elif len(sys.argv) > 1 and sys.argv[1] == 'fix1': fix1()
