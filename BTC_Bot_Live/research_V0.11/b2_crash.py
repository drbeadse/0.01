"""research_V0.11 batch B2 (PREREG.md section 5): crash model, crypto flags and the Crypto Carry replication.

Entries (family F-CRASH, 11 counted arms, ids as in out/power.csv): B2.1 crash_tail_model-H4 (B2.1-F7, B2.1-F30), B2.2
derivatives_positioning-H12V (B2.2-BTC-skew1m, -skew3m, -ret1m, -ret3m, B2.2-ETH-skew1m, -skew3m), B2.3 onchain_valuation-H1 (B2.3),
B2.4 sentiment_attention_news-H2 (B2.4-A, B2.4-B). Seeds 20261216 + 21..24 (lib.seed_of(20 + i) for B2.i, the convention of B1 and B7).
One process (the work is light; downloads are sequential).

Everything below was fixed before the registered run (PREREG 2.13: developed on synthetic price series with a throw-away register, one
run on real data, results written once). Choices the PREREG text leaves open are listed here and again in RESULTS_B2.md (D-B2-*).

DATA (inputs; 2.1). BTC: the engine daily close (lib.daily_close('engine'), 2.2) for every BTC price input and outcome, the frozen crash
  registry out/crash_registry.csv (SHA-256 checked against out/crash_registry.sha256 and recomputed with lib.crash_registry(), must be
  identical), the BTC sigma-hat of 2.5 (lib.sigma_hat: EWMA before the switch date 2017-12-31, har5_cal_bc from it on), Binance BTCUSDT
  funding (lib.funding, data/research_cache, 2020-01+), premium-index daily klines (lib.premium, 2020-01+), 5-minute metrics
  (lib.metrics: sum_open_interest in BTC, 2020-09+), Binance spot BTCUSDT daily klines with number of trades (lib.binance_klines, monthly
  zips 2017-08..2026-11), Coin Metrics (lib.cm(lag_days=1): CapMrktCurUSD, CapMVRVCur) and the ext_d1 closes before 2011-08-18 (only to
  seed the all-time high of B2.3). ETH: Binance spot ETHUSDT daily klines (monthly zips 2017-08..2026-11 plus the daily zips
  2026-12-01..08), ETHUSDT funding (data.binance.vision futures/um monthly fundingRate, 2020-01+), ETHUSDT daily metrics
  (futures/um daily metrics, 2021-12-01+). Quarterly futures daily klines, coin-margined (BTCUSD_YYMMDD, ETHUSD_YYMMDD, futures/cm) and
  USDT-margined (BTCUSDT_YYMMDD, ETHUSDT_YYMMDD, futures/um), every contract with expiry from 2020-07 on (lib enumeration rule: expiry the
  last Friday of Mar/Jun/Sep/Dec at 08:00 UTC; quarterly_contracts_coin below generalizes lib.quarterly_contracts to ETH and is asserted
  equal to it for BTC), monthly zips from expiry - 200 days to the expiry month (to 2026-11). All downloads through lib.dl (allowed hosts,
  logged in out/downloads.jsonl, cached under the scratchpad r2data/, parsed and never executed).
CALENDAR. Every daily series sits on the UTC day; a Binance daily kline opened at D 00:00 is day D; a metrics row stamped t belongs to the
  engine day (t - 1 s) floored (rows D 00:05 .. D+1 00:00 are day D), the day's value is its last row; funding of day D is the sum of
  the rates with calc_time on D (lib.funding_daily's convention), NaN on a day without a funding row. Zero open-interest rows are missing
  (as B1, D-B1-17).
POINT IN TIME (2.1, 2.7). Every flag and every regressor is computed from data through day t and then lagged one day (used at origin
  t+1). Each flag is a binary at its own expanding 90th percentile (inclusive of the current value, B1's exp_q), and a flag cannot be
  active before its input has 365 calendar days of history (0 until then; 0 on a day its input does not exist).

ANNUALIZED FRONT-QUARTER BASIS (B2.1 F1, B2.2). On day D the front contract by calendar, rolled 7 days before expiry (lib.front_quarter's
  rule), F = its daily kline close (D 23:59:59.999 UTC), S = the spot close (BTC: the engine close; ETH: Binance ETHUSDT spot close), tau =
  (expiry - (D + 1 day)) in days, basis = (F / S - 1) x 365 / tau. Coin-margined is the primary series (it starts first, 2020-08); the
  USDT-margined basis fills days where the coin-margined front contract has no kline. The correlation of the two on common days and the
  coverage are printed.

B2.1 crash_tail_model-H4 (unified crypto crash model). Sample: BTC and ETH pooled. Events F7 (min_j=1..7 P_t+j/P_t - 1 <= -10%) and F30
  (min_j=1..30 <= -20%): BTC from the frozen registry, ETH from lib.crash_events on the ETHUSDT close (the same fixed thresholds).
  Layer 0 (2.7; B1.3 failed, so without recalibration) = filtered historical simulation exactly as B1's fhs_layer0 (BTC: lib.sigma_hat and
  B1.3's seeds, so the BTC values equal out/B1/btc_layer0_flags.csv, asserted; ETH: EWMA sigma-hat, seeds SEEDS['B2.1'] + 7 / + 30 =
  20261244 / 20261267; the registered docstring said 20261237 / 20261260, corrected in fix round 1, code unchanged).
  Flags: F1 carry extreme = the basis flag (basis > its expanding 90th percentile) on days the basis is usable (a value exists and the
  basis has 365 days of history), else the funding flag (30-day mean of daily funding > its expanding 90th percentile, 365 days after the
  first funding row), else 0. F2 leverage build-up = log(OI_t / OI_t-30) - log(P_t / P_t-30) (OI in coin units, P the coin's close) >
  its expanding 90th percentile, 365 days after the first metrics row. Arm: logit P = logit P0 + 0.4 x (F1 + F2) (beta fixed). Windows
  S1 2020-09-01..2023-06-30, S2 2023-07-01..2025-12-08, S3 2025-12-09..2026-12-08 (origin <= window end - H, 2.3). Scoring: per asset and
  window non-overlapping H-row blocks from the asset's first scored origin (B1's construction); Delta log score = log score(arm) - log
  score(Layer 0); date clusters as B1 (30-day calendar bins merged by the event date clusters, across assets, so co-crashes count once);
  lib cluster_boot, 5,000 draws. Pass (each window S1 and S2): Delta > 0 with the two-sided 95% cluster CI excluding 0; the F-CRASH family
  p (Holm primary, D6.2; below) < 0.05; calibration slope (lib calib_slope on the pooled blocks) point in [0.7, 1.3] and its 90% CI not
  excluding 1 ('established' only if the CI lies inside [0.7, 1.3]); and the pooled S1 + S2 cluster-bootstrap t of Delta >= 3.8 (seen
  hurdle, F1). S3 kill (2.3) on the combined model where any flag is active in S3, and on each flag alone where that flag is active
  (F1's own check is 'S3 kill not applicable' if F1 is never active in S3). Brier decomposition (reliability, resolution) per window is
  reported. The registry's borderline set (F7, F30, +-0.25% of a threshold) is printed beside every BTC result with Delta recomputed with
  the BTC borderline blocks' event flags flipped (L.1 fail branch, D-L19).
B2.2 derivatives_positioning-H12V (Crypto Carry Table 8 replication). Regressor: the standardized basis z_t = (b_t - expanding mean) /
  expanding SD (from the basis's first day, at least 30 values), lagged one day (2.1). Outcomes from origin t: realized skewness of the
  h daily log returns r_t+1..r_t+h (sample skewness g1 = m3 / m2^1.5) and the h-day log return; 1 month = 30 days, 3 months = 90 days.
  Evaluation origins 2022-02-01 .. 2025-12-08 - h, non-overlapping: t_k = 2022-02-01 + k h (46 one-month and 15 three-month periods, the
  power table's samples). OLS slope; HAC: Newey-West (Bartlett) lag 3 periods (the power table's lag) through lib newey_west on the score
  u = (z - mean z) e; t with n - 2 df; plus a stationary block bootstrap of the (z, y) pairs (mean block 3 periods, 5,000 draws, entry
  seed) with the percentile p = 2 min(P*(b <= 0), P*(b >= 0)); the arm's p = max(HAC p, bootstrap p) (both inferences the entry names
  must agree; the stricter reading). Cross-check (reported): all daily overlapping origins, Newey-West lag h days, and the plain OLS t
  divided by sqrt(h) (Hjalmarsson). Pass (each BTC skew arm): slope < 0 (the paper's sign) and Holm-adjusted p < 0.05 over the two BTC
  skew arms (the power table's bar text, D-L10); Holm over the four BTC regressions (skew and return) is printed beside it. Kill-only:
  the ETH skew slope at the same horizon must also be < 0 (ETH basis from the ETH quarterlies, ETHUSDT spot), and the S3 slope
  (non-overlapping origins from 2025-12-09) must be < 0 (2.3; 'contradicted in S3' if > 0 by more than 1 SE). The return arms cannot
  pass (report-only, PREREG B2.2 and power table); the ETH arms are kill-only sign checks (no pass rule). Entry verdict 'replicates' iff
  a BTC skew arm passes.
B2.3 onchain_valuation-H1 (valuation as a tail-risk predictor). Event: peak-to-trough drawdown of the engine-close path P_t .. P_t+90
  (max over t <= i <= j <= t+90 of 1 - P_j / P_i) >= 30%. Inputs (lagged one day; Coin Metrics already lagged one day by lib.cm):
  valuation model = [MVRV-Z, log MVRV], MVRV-Z = (CapMrktCurUSD - RC) / SD of CapMrktCurUSD over the trailing 730 rows (all 730 needed),
  RC = CapMrktCurUSD / CapMVRVCur, log MVRV = log(price / realized price); price-only model = [log Mayer multiple, log(P / all-time
  high)], Mayer = P / SMA200(P), the all-time high over the ext_d1 closes and the engine closes through the day. Both logistic models by
  lib wf_logit: refit quarterly (the first day of each calendar quarter), walk-forward, on the rows whose 90-day outcome had closed by the
  refit date (lib.closed_pairs, embargo 90 days), expanding from the first row where every input of both models exists. Base rate: lib
  wf_base_rate (expanding, label-closed) on the same rows. Scored origins: S1 2014-01-01..2021-10-02, S2 2022-01-01..2025-09-09, S3
  2025-12-09..2026-05-23 (as the entry writes; Coin Metrics ends 2026-05-23), S0 reported (check (b)). Metric: Brier skill score BSS =
  1 - mean Brier(model) / mean Brier(benchmark) against (a) the base rate and (b) the price-only logistic; AUC (DeLong, paired) reported.
  Inference: block bootstrap with 90-day blocks = lib cluster_boot over non-overlapping 90-day blocks of the window's daily origins
  (5,000 draws), one-sided percentile p of BSS <= 0; the arm's p in a window = the larger of its two p (it must beat both); effective N =
  the number of 90-day blocks. Pass: BSS > 0 against both, with the F-CRASH family p (Holm primary) < 0.05, in S1 and S2. S3 kill: both
  S3 BSS > 0 (else killed). The registry has no 30%/90-day event, so its borderline set does not apply; the event's own borderline count
  (origins within +-0.25 percentage points of the 30% threshold) is printed with the BSS recomputed with those flags flipped.
B2.4 sentiment_attention_news-H2 (euphoria with attention). Event: peak-to-trough drawdown of P_t .. P_t+30 >= 15% (the definition B2.3
  writes out; the from-origin drop min_j P_t+j / P_t - 1 <= -15% is printed beside it as a reference only). Flags (lagged one day): HR =
  30-day log return of the engine close > its expanding 90th percentile; AS = abnormal Binance trade count: the residual of log(trades_t)
  on [1, log RV5_t-1 (lib.rv5_daily), log Binance volume_t-1], OLS coefficients from rows <= t-1 (expanding, at least 30 rows), >
  its expanding 90th percentile (365 days after 2017-08-17); C = daily funding (sum of the day's rates) > its expanding 90th percentile
  OR the premium-index daily close > its expanding 90th percentile (each 365 days after its first row). (A) joint flag J_A = HR and AS;
  matched group M = HR and not AS. (B) joint flag J_B = AS and C; single flags AS and C. Base rate (2.5): the expanding past-only,
  label-closed frequency of the event (lib wf_base_rate, H = 30) over every engine-close origin from 2011-08-18 (the convention of B1's
  Layer 0). Ratios: R_base(F) = sum of events on F days / sum of base rates on F days (observed / expected); R_match = event frequency on
  J_A days / on M days; the in-window lift (frequency on J days / frequency on all window origins) is printed as a reference. Windows: (A)
  S1 2018-08-17..2021-12-31, S2 2022-01-01..2025-12-08; (B) S1 2021-01-01..2023-06-30, S2 2023-07-01..2025-12-08; origins <= window end -
  30. Inference: 30-day block bootstrap = lib cluster_boot over non-overlapping 30-day blocks from the window start (5,000 draws), 95%
  percentile CI, two-sided percentile p for 'CI excludes 1'. Pass (A), each window: R_base(J_A) >= 1.5 and R_match >= 1.5, both CIs
  excluding 1 (the entry names the base rate and the matched group as (A)'s benchmarks; the stricter reading). Pass (B), each window:
  R_base(J_B) >= 1.5 with CI excluding 1 and R_base(J_B) > max(R_base(AS), R_base(C)); and the pooled S1 + S2 bootstrap t of log
  R_base(J_B) >= 3.8 (seen hurdle; the t of log(R_base(J_B) / max single) is printed beside it). Each arm's p (the largest over its windows
  and comparisons) enters Holm over the two B2.4 arms (2.8: ratio members enter their family through Holm); adjusted p < 0.05 needed.
  S3 kill: the S3 ratios (R_base and, for (A), R_match) > 1 where the joint flag has S3 days ('S3 kill not applicable' otherwise).

FAMILY TESTS (F-CRASH; B2 shared; D6.2 made Holm primary in every family, out/D6/family_test_primary.json). BTC forecast members (mean
  loss statistics): B1.1-F3F4, B1.1-F4b, B1.2-bottom, B1.2-top (their one-sided p per window from out/B1/B1.json), B2.1-F7, B2.1-F30
  (one-sided cluster p of Delta <= 0) and B2.3 (the larger of its two one-sided p): Holm over these 7 per window S1, S2 (each member on
  its own window, 2.8) is the family p of B2.1 and B2.3; lib StepM on the members' series (B1's out/B1/btc_dlogscore_series.csv; B2.1's
  block Delta averaged per block date; B2.3's daily Brier differentials as 90-day block means, both benchmarks) is the cross-check.
  B2.2 and B2.4 enter by Holm as above. A B2-wide Holm over the 7 arms that can pass (each with its largest p over its windows) is printed
  as a cross-check; a pass that depends on the reading is flagged. Program FDR (D6.4) is printed beside every family verdict and the
  contamination discount (D6.3) beside every S3 number. DSR is not computed (B2's passes feed M* and the weight-0 crash monitor, not a
  money source; D-B1-14's reading).
"""
import os, sys, json, time, math, warnings
import numpy as np, pandas as pd
from scipy import stats as sst

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib
import lib_stats as LS
import b1_crash as B1

warnings.filterwarnings('ignore', category=RuntimeWarning)
T = lib.T
OUTD = os.path.join(lib.OUT, 'B2')
SEEDS = {f'B2.{i}': lib.seed_of(20 + i) for i in range(1, 5)}
BETA = 0.4
B_BOOT = 5000
LAST = lib.LAST_FULL
DAY = pd.Timedelta(days=1)
WIN21 = dict(S1=(T('2020-09-01'), T('2023-06-30')), S2=(T('2023-07-01'), T('2025-12-08')), S3=lib.S3)
WIN22 = dict(main=(T('2022-02-01'), T('2025-12-08')), S3=lib.S3)
WIN23 = dict(S0=lib.S0, S1=lib.S1, S2=lib.S2, S3=lib.S3)
S3_23_LAST = T('2026-05-23')
WIN24 = dict(A=dict(S1=(T('2018-08-17'), T('2021-12-31')), S2=lib.S2, S3=lib.S3),
             B=dict(S1=(T('2021-01-01'), T('2023-06-30')), S2=(T('2023-07-01'), T('2025-12-08')), S3=lib.S3))
H22 = dict(m1=30, m3=90)
LOGF = None

ARMS = (('B2.1-F7', 'B2.1', 'crash_tail_model-H4'), ('B2.1-F30', 'B2.1', 'crash_tail_model-H4'),
        ('B2.2-BTC-skew1m', 'B2.2', 'derivatives_positioning-H12V'), ('B2.2-BTC-skew3m', 'B2.2', 'derivatives_positioning-H12V'),
        ('B2.2-BTC-ret1m', 'B2.2', 'derivatives_positioning-H12V'), ('B2.2-BTC-ret3m', 'B2.2', 'derivatives_positioning-H12V'),
        ('B2.2-ETH-skew1m', 'B2.2', 'derivatives_positioning-H12V'), ('B2.2-ETH-skew3m', 'B2.2', 'derivatives_positioning-H12V'),
        ('B2.3', 'B2.3', 'onchain_valuation-H1'),
        ('B2.4-A', 'B2.4', 'sentiment_attention_news-H2'), ('B2.4-B', 'B2.4', 'sentiment_attention_news-H2'))
CAN_PASS = ('B2.1-F7', 'B2.1-F30', 'B2.2-BTC-skew1m', 'B2.2-BTC-skew3m', 'B2.3', 'B2.4-A', 'B2.4-B')
B1_MEMBERS = ('B1.1-F3F4', 'B1.1-F4b', 'B1.2-bottom', 'B1.2-top')

def log(*a):
    s = time.strftime('%H:%M:%S') + ' ' + ' '.join(str(x) for x in a)
    print(s, flush=True)
    if LOGF:
        with open(LOGF, 'a') as f: f.write(s + '\n')

def code_files():
    fs = [os.path.join(HERE, f) for f in ('lib.py', 'lib_stats.py', 'lib_engine.py', 'b1_crash.py', 'b2_crash.py')]
    fs += [os.path.join(lib.SNAP, m + '.py') for m in ('magnitude', 'histstore', 'trials')]
    return fs

def arm_config(arm):
    e = arm.split('-')[0]
    return dict(batch='B2', arm=arm, entry=e, seed=SEEDS[e], beta=BETA, boot=B_BOOT,
                windows=dict(B21={k: [str(x.date()) for x in v] for k, v in WIN21.items()}, B22={k: [str(x.date()) for x in v] for k, v in WIN22.items()},
                             B23={k: [str(x.date()) for x in v] for k, v in WIN23.items()}, B23_S3_last=str(S3_23_LAST.date()),
                             B24={g: {k: [str(x.date()) for x in v] for k, v in w.items()} for g, w in WIN24.items()}),
                prereg=lib.check_prereg())

def register_all(REG, kind='test', note=None):
    return {arm: REG.register('F-CRASH', f'{arm} {hyp}: batch B2 (crash model, crypto flags and the Crypto Carry replication)', arm_config(arm),
                              ('2011-08-18', '2026-12-08'), code_files(), kind=kind, note=note) for arm, entry, hyp in ARMS}

# ===================================================================================================================== helpers
def expit(x): return 1. / (1. + np.exp(-x))
def logit(p): p = np.clip(np.asarray(p, float), 1e-12, 1 - 1e-12); return np.log(p / (1 - p))

def exp_q(s, q): return B1.exp_q(s, q)

def first_valid(s):
    v = s.dropna(); return v.index[0] if len(v) else None

def hist_ok(idx, first, days=365):
    if first is None or pd.isna(first): return np.zeros(len(idx), bool)
    return np.asarray(idx >= first + pd.Timedelta(days=days))

def top_decile_flag(x, first=None):
    """binary: x above its expanding 90th percentile, 365 days after the input's first day (2.7); NaN input -> 0; not lagged"""
    x = x.astype(float); q = exp_q(x, .9)
    f0 = first if first is not None else first_valid(x)
    fl = (x > q) & pd.Series(hist_ok(x.index, f0), index=x.index)
    return fl.fillna(False).astype(float)

def lag1(s): return s.shift(1).fillna(0.)

def pct_p_two(v, null):
    v = np.asarray(v, float); v = v[np.isfinite(v)]; nb = len(v)
    if not nb: return None, None, None
    le = (1 + np.sum(v <= null)) / (nb + 1); ge = (1 + np.sum(v >= null)) / (nb + 1)
    return float(le), float(ge), float(min(1., 2 * min(le, ge)))

def cboot_stat(n, cl, stat, seed, key, null=0.):
    """cluster bootstrap of an arbitrary statistic stat(idx) through lib_stats.cluster_boot (guarded): est, se, t, CIs, percentile p"""
    vals = []
    def f(idx):
        v = float(stat(idx)); vals.append(v); return v
    r = LS.cluster_boot(f, np.asarray(cl), B=B_BOOT, seed=seed, key=key)
    v = np.array(vals[1:], float); fin = np.isfinite(v); v = v[fin]
    le, ge, two = pct_p_two(v, null)
    return dict(est=r['est'], se=r['se'], t=((r['est'] - null) / r['se']) if (r['se'] and r['se'] > 0 and np.isfinite(r['est'])) else None,
                ci90=list(r['ci90']), ci95=list(r['ci95']), clusters=int(r['clusters']), n=int(n), p_le=le, p_ge=ge, p_two=two,
                draws=int(len(v)), finite_share=float(fin.mean()) if len(fin) else None)

def mdd_forward(close, H):
    """peak-to-trough drawdown of the path P_t .. P_t+H (max over t <= i <= j <= t+H of 1 - P_j / P_i); NaN where t+H is past the end"""
    c = close.values.astype(float); n = len(c); out = np.full(n, np.nan)
    if n <= H: return pd.Series(out, index=close.index)
    from numpy.lib.stride_tricks import sliding_window_view as swv
    W = swv(c, H + 1)                                   # W[t] = c[t .. t+H]
    run = np.maximum.accumulate(W, axis=1); dd = 1 - W / run
    out[:n - H] = dd.max(1)
    return pd.Series(out, index=close.index)

def min_forward(close, H):
    """min over j = 1..H of P_t+j / P_t - 1 (the from-origin drop; B2.4 reference only)"""
    c = np.log(close.values.astype(float)); n = len(c); out = np.full(n, np.nan)
    from numpy.lib.stride_tricks import sliding_window_view as swv
    if n > H:
        W = swv(c[1:], H); out[:n - H] = np.expm1(W.min(1) - c[:n - H])
    return pd.Series(out, index=close.index)

def block_ids(dates, a, days):
    return np.asarray((pd.DatetimeIndex(dates) - a).days // days)

# ===================================================================================================================== data
class Data: pass

def _daily_index(x):
    x = x.copy(); x.index = x.index.normalize(); return x[~x.index.duplicated(keep='last')].sort_index()

def spot_daily(symbol, end_month='2026-11', daily_days=()):
    """Binance spot daily klines (monthly zips through end_month, plus the daily zips of daily_days); lib.binance_klines' asset split is
    dropped after checking that the symbol has no gap of 30 days or more (no reuse)"""
    x = lib.binance_klines(symbol, '1d', 'spot', '2017-08-01', end_month + '-01').drop(columns='asset_id')
    parts = [x]
    for d in daily_days:
        url = f'https://data.binance.vision/data/spot/daily/klines/{symbol}/1d/{symbol}-1d-{d}.zip'
        try: p = lib.dl(url, name=f'spot_daily_{symbol}_1d_{d}.zip')
        except FileNotFoundError: continue
        parts.append(lib._klines_frame(lib._zip_rows(p, header=False)))
    x = pd.concat(parts); x = _daily_index(x)
    gaps = x.index.to_series().diff().dt.days.dropna()
    if len(gaps) and gaps.max() >= 30: raise RuntimeError(f'{symbol}: a gap of {gaps.max()} days (asset reuse?)')
    return x

def quarterly_contracts_coin(coin, kind, start='2020-06-01', end='2027-06-30'):
    """lib.quarterly_contracts generalized to ETH: coin-margined <COIN>USD_YYMMDD ('cm') or USDT-margined <COIN>USDT_YYMMDD ('um'); expiry the
    last Friday of Mar/Jun/Sep/Dec at 08:00 UTC"""
    out = []
    for y in range(pd.Timestamp(start).year, pd.Timestamp(end).year + 1):
        for mth in (3, 6, 9, 12):
            d = pd.Timestamp(year=y, month=mth, day=1) + pd.offsets.MonthEnd(0)
            while d.weekday() != 4: d -= pd.Timedelta(days=1)
            exp = T(d.strftime('%Y-%m-%d')) + pd.Timedelta(hours=8)
            if T(start) <= exp <= T(end) + pd.Timedelta(days=200):
                out.append(((coin + ('USD_' if kind == 'cm' else 'USDT_')) + d.strftime('%y%m%d'), exp))
    return out

def front_of(day, contracts, roll_days=7):
    for s, e in contracts:
        if day < e - pd.Timedelta(days=roll_days): return s, e
    return None, None

def quarterly_klines_coin(coin, kind, first_exp=T('2020-07-01'), end=T('2026-11-30')):
    out = {}
    for s, e in quarterly_contracts_coin(coin, kind):
        if e < first_exp: continue
        a = e - pd.Timedelta(days=200)
        if a > end: continue
        x = lib.binance_klines(s, '1d', 'futures/cm' if kind == 'cm' else 'futures/um', a.strftime('%Y-%m-%d'), min(e, end).strftime('%Y-%m-%d'))
        if len(x): out[s] = (e, _daily_index(x.drop(columns='asset_id')))
    return out

def basis_series(spot, fut, contracts, roll_days=7):
    """annualized front-quarter basis on the spot's daily index: (F / S - 1) x 365 / tau, tau = (expiry - (D + 1 day)) in days"""
    out = pd.Series(np.nan, index=spot.index); fs = pd.Series(np.nan, index=spot.index, dtype=object)
    first = min((x.index[0] for e, x in fut.values()), default=None)
    if first is None: return out, fs
    for D in spot.index[spot.index >= first]:
        s, e = front_of(D, contracts, roll_days)
        if s is None or s not in fut: continue
        x = fut[s][1]
        if D not in x.index: continue
        F = float(x.at[D, 'close']); S = float(spot.at[D]); tau = (e - (D + DAY)) / DAY
        if F > 0 and S > 0 and tau > 0: out[D] = (F / S - 1) * 365. / tau; fs[D] = s
    return out, fs

def combined_basis(spot, fq_cm, fq_um, coin):
    ccm = quarterly_contracts_coin(coin, 'cm'); cum = quarterly_contracts_coin(coin, 'um')
    bcm, scm = basis_series(spot, fq_cm, ccm); bum, sum_ = basis_series(spot, fq_um, cum)
    b = bcm.copy(); fill = b.isna() & bum.notna(); b[fill] = bum[fill]
    common = bcm.notna() & bum.notna()
    info = dict(cm_days=int(bcm.notna().sum()), um_days=int(bum.notna().sum()), filled_from_um=int(fill.sum()), common=int(common.sum()),
                corr_cm_um=float(np.corrcoef(bcm[common], bum[common])[0, 1]) if common.sum() > 10 else None,
                first=str(first_valid(b).date()) if first_valid(b) is not None else None, last=str(b.dropna().index[-1].date()) if b.notna().any() else None,
                cm_first=str(first_valid(bcm).date()) if first_valid(bcm) is not None else None, um_first=str(first_valid(bum).date()) if first_valid(bum) is not None else None,
                contracts_cm=sorted(fq_cm), contracts_um=sorted(fq_um))
    return b, bcm, bum, info

def funding_daily_of(f):
    """daily sum of the funding rates by UTC date of calc_time (lib.funding_daily's convention); NaN on a day with no row"""
    g = f.rate.groupby(f.index.normalize()); s = g.sum(); c = g.count()
    s = s.where(c > 0); s.index = pd.DatetimeIndex(s.index); return s

def eth_funding():
    parts = []
    for m in lib._months('2020-01-01', '2026-11-30'):
        url = f'https://data.binance.vision/data/futures/um/monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-{m}.zip'
        try: p = lib.dl(url, name=f'futures_um_ETHUSDT_fundingRate_{m}.zip')
        except FileNotFoundError: continue
        x = lib._zip_rows(p); parts.append(pd.DataFrame({'t': x.calc_time.astype('int64'), 'rate': x.last_funding_rate.astype(float)}))
    x = pd.concat(parts).drop_duplicates('t').sort_values('t'); x.index = pd.to_datetime(x.t, unit='ms', utc=True); return x

def eth_metrics(start='2021-12-01', end='2026-12-09'):
    parts = []
    for d in pd.date_range(pd.Timestamp(start), pd.Timestamp(end), freq='D'):
        ds = d.strftime('%Y-%m-%d'); url = f'https://data.binance.vision/data/futures/um/daily/metrics/ETHUSDT/ETHUSDT-metrics-{ds}.zip'
        try: p = lib.dl(url, name=f'futures_um_ETHUSDT_metrics_{ds}.zip')
        except FileNotFoundError: continue
        try: parts.append(lib._zip_rows(p)[['create_time', 'sum_open_interest']])
        except Exception: continue
    x = pd.concat(parts, ignore_index=True); x['t'] = pd.to_datetime(x.create_time, utc=True)
    return x.drop_duplicates('t').sort_values('t').set_index('t')['sum_open_interest'].astype(float)

def oi_daily(oi):
    """end-of-day open interest on the engine day (rows D 00:05 .. D+1 00:00 belong to D; the day's last row); zero rows are missing"""
    oi = oi[~oi.index.duplicated(keep='last')].sort_index(); oi = oi.where(oi > 0)
    day = pd.DatetimeIndex((oi.index - pd.Timedelta(seconds=1)).floor('D'))
    s = oi.groupby(day).last(); s.index = pd.DatetimeIndex(s.index); return s

def load_inputs():
    """the inputs that are not outcomes (real in both the run and the synthetic development): basis, funding, premium, open interest,
    trade counts, Coin Metrics, RV5, the ext closes; plus the real price series (used as inputs of the basis only)"""
    I = Data(); I.notes = {}
    I.btc_close_real = lib.daily_close('engine')
    log('loading ETHUSDT and BTCUSDT spot daily klines')
    dd = [f'2026-12-{d:02d}' for d in range(1, 9)]
    I.eth_k = spot_daily('ETHUSDT', daily_days=dd); I.btc_k = spot_daily('BTCUSDT')
    I.eth_close_real = I.eth_k.close.astype(float); I.eth_close_real = I.eth_close_real[(I.eth_close_real > 0) & (I.eth_close_real.index <= LAST)]
    log('loading quarterly futures klines')
    fq = {(c, k): quarterly_klines_coin(c, k) for c in ('BTC', 'ETH') for k in ('cm', 'um')}
    # the generalized enumeration equals lib's for BTC
    for k in ('cm', 'um'):
        if quarterly_contracts_coin('BTC', k, '2020-01-01', '2026-12-31') != lib.quarterly_contracts(k, '2020-01-01', '2026-12-31'): raise RuntimeError(f'BTC {k} enumeration differs from lib')
    for d in pd.date_range('2020-09-01', '2026-11-30', freq='7D', tz='UTC'):
        if front_of(d, quarterly_contracts_coin('BTC', 'cm'))[0] != lib.front_quarter(d, 'cm')[0]: raise RuntimeError(f'front contract differs from lib on {d}')
    I.basis = {}; I.basis_cm = {}; I.basis_um = {}; I.basis_info = {}
    I.basis['BTC'], I.basis_cm['BTC'], I.basis_um['BTC'], I.basis_info['BTC'] = combined_basis(I.btc_close_real, fq[('BTC', 'cm')], fq[('BTC', 'um')], 'BTC')
    I.basis['ETH'], I.basis_cm['ETH'], I.basis_um['ETH'], I.basis_info['ETH'] = combined_basis(I.eth_close_real, fq[('ETH', 'cm')], fq[('ETH', 'um')], 'ETH')
    log('loading funding, premium, open interest')
    fb = lib.funding(); fe = eth_funding()
    I.fund_first = {'BTC': fb.index[0].normalize(), 'ETH': fe.index[0].normalize()}
    I.fund = {'BTC': funding_daily_of(fb), 'ETH': funding_daily_of(fe)}
    pr = lib.premium(); I.premium = _daily_index(pr).close.astype(float)
    mb = lib.metrics()['sum_open_interest'].astype(float); me = eth_metrics()
    I.oi_first = {'BTC': mb.index[0].normalize(), 'ETH': me.index[0].normalize()}
    I.oi_zero = {'BTC': int((mb <= 0).sum()), 'ETH': int((me <= 0).sum())}
    I.oi = {'BTC': oi_daily(mb), 'ETH': oi_daily(me)}
    I.cm = lib.cm(lag_days=1)
    I.rv5 = lib.rv5_daily()
    I.ext = lib.daily_closes_ext()
    I.trades = I.btc_k.trades.astype(float); I.bvolume = I.btc_k.volume.astype(float)
    I.trades = I.trades[I.trades.index <= LAST]; I.bvolume = I.bvolume[I.bvolume.index <= LAST]
    return I

def load_prices_real(I):
    D = Data(); D.btc_close = I.btc_close_real; D.eth_close = I.eth_close_real; D.synthetic = False; return D

def load_prices_synth(I, seed=7):
    """development (2.13): every outcome price series is a stationary bootstrap of its demeaned log returns; no real outcome is computed"""
    D = Data(); D.btc_close = B1.synth_close(I.btc_close_real, seed); D.eth_close = B1.synth_close(I.eth_close_real, seed + 1); D.synthetic = True
    return D

# ===================================================================================================================== flags
def flags_for(coin, close, I):
    """F1 (carry extreme: basis flag where the basis is usable, else the 30-day-mean funding flag) and F2 (leverage build-up) on the coin's
    daily index, lagged one day; plus the raw inputs"""
    idx = close.index
    b = I.basis[coin].reindex(idx); bfirst = first_valid(b)
    bflag = top_decile_flag(b, bfirst); b_usable = b.notna() & pd.Series(hist_ok(idx, bfirst), index=idx)
    f = I.fund[coin].reindex(idx); f30 = f.rolling(30, min_periods=30).mean()
    fflag = top_decile_flag(f30, I.fund_first[coin])
    F1raw = pd.Series(np.where(b_usable, bflag, fflag), index=idx).astype(float)
    src = pd.Series(np.where(b_usable, 'basis', np.where(f30.notna() & pd.Series(hist_ok(idx, I.fund_first[coin]), index=idx), 'funding', 'none')), index=idx)
    oi = I.oi[coin].reindex(idx)
    x2 = np.log(oi / oi.shift(30)) - np.log(close / close.shift(30))
    F2raw = top_decile_flag(x2, I.oi_first[coin])
    return dict(F1=lag1(F1raw), F2=lag1(F2raw), F1_basis=lag1(bflag.where(b_usable, 0.)), F1_funding=lag1(fflag.where(~b_usable, 0.)),
                src=src.shift(1), basis=b, f30=f30, x2=x2, b_first=bfirst, f_first=I.fund_first[coin], oi_first=I.oi_first[coin])

# ===================================================================================================================== B2.1
def build_btc_panel(D, key):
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
    A = B1.build_panel('BTC', D.btc_close, 'crypto', key, sig_hat=sh, registry=reg)
    A.switch = str(sw.date()) if sw is not None else None
    rd = pd.DatetimeIndex(sorted(set(A.idx[B1.monthly_refits(A.idx)])))
    A.L0F = {e: B1.fhs_layer0(A, thr, B1.EV_H[e], B1.SEEDS['B1.3'] + (7 if e == 'F7' else 30), rd) for e, thr in (('F7', -.10), ('F30', -.20))}
    A.l0_check = None
    if not D.synthetic:                                     # the BTC Layer 0 equals B1's saved panel (same construction and seeds)
        P = pd.read_csv(os.path.join(lib.OUT, 'B1', 'btc_layer0_flags.csv'), float_precision='round_trip')
        bad = []
        if list(P.date) != [str(d.date()) for d in A.idx]: bad.append('dates')
        for e in ('F7', 'F30'):
            a_ = P['L0_' + e].values.astype(float); b_ = A.L0F[e]
            if not (np.array_equal(np.isnan(a_), np.isnan(b_)) and np.allclose(a_[~np.isnan(a_)], b_[~np.isnan(b_)], rtol=1e-8, atol=1e-12)): bad.append(e)
        if bad: raise RuntimeError(f'BTC Layer 0 differs from out/B1/btc_layer0_flags.csv: {bad}')
        A.l0_check = 'identical to out/B1/btc_layer0_flags.csv (L0_F7, L0_F30)'
    return A

def build_eth_panel(D, key):
    c = D.eth_close; reg = lib.crash_events(c)
    A = B1.build_panel('ETH', c, 'crypto', key, sig_hat=None, registry=reg)
    rd = pd.DatetimeIndex(sorted(set(A.idx[B1.monthly_refits(A.idx)])))
    A.L0F = {e: B1.fhs_layer0(A, thr, B1.EV_H[e], SEEDS['B2.1'] + (7 if e == 'F7' else 30), rd) for e, thr in (('F7', -.10), ('F30', -.20))}
    return A

def b21_sample(panels, FL, e, win, which='both'):
    out = dict(d=[], y=[], p0=[], pa=[], nfl=[], f1=[], f2=[], dates=[], asset=[])
    a, b = win
    for A in panels:
        p0all = A.L0F[e]; r = B1.blocks(A, e, a, b, p0all)
        if not len(r): continue
        F = FL[A.name]; f1 = F['F1'].reindex(A.idx).fillna(0.).values[r]; f2 = F['F2'].reindex(A.idx).fillna(0.).values[r]
        nfl = (f1 + f2) if which == 'both' else (f1 if which == 'F1' else f2)
        p0 = p0all[r]; pa = B1.arm_prob(p0, nfl, BETA); y = A.y[e][r]
        out['d'].append(B1.dls(pa, p0, y)); out['y'].append(y); out['p0'].append(p0); out['pa'].append(pa); out['nfl'].append(nfl)
        out['f1'].append(f1); out['f2'].append(f2)
        out['dates'].append(A.idx[r].tz_convert('UTC').tz_localize(None).values); out['asset'] += [A.name] * len(r)
    if not out['d']: return None
    S = {k: np.concatenate(v) for k, v in out.items() if k not in ('dates', 'asset')}
    S['dates'] = pd.DatetimeIndex(np.concatenate(out['dates'])).tz_localize('UTC'); S['asset'] = np.array(out['asset'])
    return S

def concat_samples(*Ss):
    Ss = [S for S in Ss if S is not None]
    if not Ss: return None
    out = {k: np.concatenate([S[k] for S in Ss]) for k in Ss[0] if k != 'dates'}
    out['dates'] = pd.DatetimeIndex(np.concatenate([S['dates'].tz_convert('UTC').tz_localize(None).values for S in Ss])).tz_localize('UTC')
    return out

def b21_summary(S, key, seed, calib=True):
    if S is None or not len(S['d']): return dict(n_blocks=0)
    cl = B1.make_clusters(S['dates'], S['y'] > 0)
    r = B1.cboot(S['d'], cl, seed, key)
    out = dict(delta=r, n_blocks=int(len(S['d'])), events=int(np.nansum(S['y'])), episodes=B1.episodes(S['dates'], S['y'] > 0),
               active_share=float(np.mean(S['nfl'] > 0)), f1_share=float(np.mean(S['f1'] > 0)), f2_share=float(np.mean(S['f2'] > 0)),
               brier_skill=B1.brier_skill(S['pa'], S['p0'], S['y']), span=[str(S['dates'].min().date()), str(S['dates'].max().date())],
               by_asset={a: dict(n=int(np.sum(S['asset'] == a)), events=int(np.sum(S['y'][S['asset'] == a])), delta=float(np.mean(S['d'][S['asset'] == a])),
                                 active=int(np.sum(S['nfl'][S['asset'] == a] > 0))) for a in sorted(set(S['asset']))},
               mean_p0=float(np.mean(S['p0'])), mean_pa=float(np.mean(S['pa'])), obs_rate=float(np.mean(S['y'])))
    if calib: out['calib'] = B1.calib(S['pa'], S['y'], key)
    try:
        out['brier_arm'] = LS.brier_decomp(S['pa'], S['y']); out['brier_l0'] = LS.brier_decomp(S['p0'], S['y'])
    except Exception as ex: out['brier_arm'] = dict(error=type(ex).__name__)
    return out

def b21_borderline(btc, e, S):
    """Delta recomputed with the event flags of the BTC blocks whose origin is in the registry's borderline set flipped (reference)"""
    bs = B1.border_set().get(e, set())
    mask = np.array([(a == 'BTC') and (d in bs) for a, d in zip(S['asset'], S['dates'])])
    y = S['y'].copy(); y[mask] = 1 - y[mask]
    win = sorted(str(d.date()) for d in bs if S['dates'].min() <= d <= S['dates'].max())
    return dict(n=int(mask.sum()), dates=[str(d.date()) for d in S['dates'][mask]], window_set_n=len(win), window_set=win,
                delta_flipped=float(np.mean(B1.dls(S['pa'], S['p0'], y))) if mask.any() else None)

def run_b21(PN, FL, K, seed):
    log('B2.1: unified crypto crash model (F1 + F2), BTC and ETH pooled')
    res = {}; panels = [PN['BTC'], PN['ETH']]
    for e in ('F7', 'F30'):
        arm = f'B2.1-{e}'; key = K[arm]; o = dict(win={}, series={}); Sw = {}
        for w in ('S1', 'S2', 'S3'):
            S = b21_sample(panels, FL, e, WIN21[w]); Sw[w] = S
            o['win'][w] = b21_summary(S, key, seed + (7 if e == 'F7' else 30) + ord(w[1]), calib=(w != 'S3'))
            if S is not None:
                o['win'][w]['borderline'] = b21_borderline(PN['BTC'], e, S)
                if w in ('S1', 'S2'): o['series'][w] = pd.DataFrame(dict(d=S['d'], asset=S['asset']), index=S['dates'])
        Sp = concat_samples(Sw['S1'], Sw['S2'])
        o['pooled'] = b21_summary(Sp, key, seed + 3 + (7 if e == 'F7' else 30), calib=False)
        o['s3_single'] = {}
        for which in ('F1', 'F2'):
            S3 = b21_sample(panels, FL, e, WIN21['S3'], which=which)
            o['s3_single'][which] = b21_summary(S3, key, seed + 9 + (7 if e == 'F7' else 30), calib=False) if S3 is not None else dict(n_blocks=0)
        res[arm] = o
    return res

# ===================================================================================================================== B2.2
def b22_outcomes(close, h):
    """per origin t: sample skewness g1 of r_t+1..r_t+h and the h-day log return (NaN past the end)"""
    lc = np.log(close.values.astype(float)); r = np.diff(lc); n = len(lc)
    sk = np.full(n, np.nan); rt = np.full(n, np.nan)
    if n > h:
        from numpy.lib.stride_tricks import sliding_window_view as swv
        W = swv(r, h)                                         # W[t] = r[t .. t+h-1] = returns t+1 .. t+h
        m = W.mean(1, keepdims=True); m2 = ((W - m) ** 2).mean(1); m3 = ((W - m) ** 3).mean(1)
        with np.errstate(invalid='ignore', divide='ignore'): g1 = m3 / m2 ** 1.5
        sk[:len(g1)] = g1; rt[:n - h] = lc[h:] - lc[:n - h]
    return pd.Series(sk, index=close.index), pd.Series(rt, index=close.index)

def std_basis(b):
    """the basis standardized on an expanding window (through t), at least 30 values; then lagged one day (2.1)"""
    m = b.expanding(30).mean(); s = b.expanding(30).std()
    return ((b - m) / s).shift(1)

def ols_hac(x, y, key, lag=3, seed=0, boot=True, mean_block=3.):
    x = np.asarray(x, float); y = np.asarray(y, float); n = len(x)
    out = dict(n=int(n))
    if n < 3: out['error'] = 'fewer than 3 observations'; return out
    X = np.c_[np.ones(n), x]; bcoef = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ bcoef
    xc = x - x.mean(); sxx = float(np.dot(xc, xc)); u = xc * e
    if n < 5:                                               # too few for HAC or a bootstrap: the point estimate and the OLS SE only (S3)
        se_ols = float(np.sqrt(np.dot(e, e) / max(n - 2, 1) / sxx)) if sxx > 0 else None
        out.update(slope=float(bcoef[1]), intercept=float(bcoef[0]), se_ols=se_ols, note='fewer than 5 observations: point estimate and OLS SE only')
        return out
    L = int(min(lag, max(n - 3, 0)))
    nw = LS.newey_west(u, lag=L, key=key); se_hac = nw['se'] * n / sxx
    se_ols = float(np.sqrt(np.dot(e, e) / max(n - 2, 1) / sxx))
    t = bcoef[1] / se_hac if se_hac > 0 else np.nan
    p_hac = float(2 * (1 - sst.t.cdf(abs(t), max(n - 2, 1)))) if np.isfinite(t) else None
    out.update(slope=float(bcoef[1]), intercept=float(bcoef[0]), se_hac=float(se_hac), se_ols=se_ols, t_hac=float(t), p_hac=p_hac, lag=L,
               t_ols=float(bcoef[1] / se_ols) if se_ols > 0 else None, r2=float(1 - np.dot(e, e) / np.dot(y - y.mean(), y - y.mean())) if np.dot(y - y.mean(), y - y.mean()) > 0 else None)
    if boot:
        idx = LS.sb_indices(n, B_BOOT, mean_block, seed=seed); bs = np.full(B_BOOT, np.nan)
        for i in range(B_BOOT):
            xi, yi = x[idx[i]], y[idx[i]]; xci = xi - xi.mean(); s = np.dot(xci, xci)
            if s > 0: bs[i] = np.dot(xci, yi - yi.mean()) / s
        le, ge, two = pct_p_two(bs, 0.)
        out.update(p_boot=two, boot_le=le, boot_ge=ge, boot_ci95=[float(np.nanpercentile(bs, 2.5)), float(np.nanpercentile(bs, 97.5))], boot_draws=int(np.isfinite(bs).sum()))
        out['p'] = float(max(p_hac if p_hac is not None else 1., two if two is not None else 1.))
    return out

def b22_one(close, z, h, win, key, seed, daily=True):
    sk, rt = b22_outcomes(close, h)
    a, b = win; last = b - pd.Timedelta(days=h)
    org = pd.date_range(a, last, freq=f'{h}D') if last >= a else pd.DatetimeIndex([])
    res = {}
    for nm, yv in (('skew', sk), ('ret', rt)):
        x = z.reindex(org); y = yv.reindex(org); ok = x.notna() & y.notna()
        if ok.any(): lib.check_origins(org[ok.values], h, b)
        o = ols_hac(x[ok].values, y[ok].values, key, lag=3, seed=seed + (1 if nm == 'skew' else 2))
        o['origins'] = [str(org[ok.values][0].date()), str(org[ok.values][-1].date())] if ok.any() else None
        if daily:
            dd = z.index[(z.index >= a) & (z.index <= last)]
            xd = z.reindex(dd); yd = yv.reindex(dd); okd = xd.notna() & yd.notna()
            od = ols_hac(xd[okd].values, yd[okd].values, key, lag=h, boot=False) if okd.sum() > 10 else dict(n=int(okd.sum()))
            if 't_ols' in od and od.get('t_ols') is not None: od['t_hjalmarsson'] = float(od['t_ols'] / math.sqrt(h))
            o['daily_overlapping'] = od
        res[nm] = o
    return res

def run_b22(D, I, K, seed):
    log('B2.2: Crypto Carry Table 8 replication')
    res = {}
    zb = std_basis(I.basis['BTC'].reindex(D.btc_close.index)); ze = std_basis(I.basis['ETH'].reindex(D.eth_close.index))
    for hn, h in H22.items():
        kb = K[f'B2.2-BTC-skew{hn[1]}m']; ke = K[f'B2.2-ETH-skew{hn[1]}m']; kr = K[f'B2.2-BTC-ret{hn[1]}m']
        btc = b22_one(D.btc_close, zb, h, WIN22['main'], kb, seed + h)
        btc['ret'] = b22_one(D.btc_close, zb, h, WIN22['main'], kr, seed + h)['ret']
        eth = b22_one(D.eth_close, ze, h, WIN22['main'], ke, seed + 100 + h)
        s3 = b22_one(D.btc_close, zb, h, WIN22['S3'], kb, seed + 200 + h)
        res[hn] = dict(btc=btc, eth=eth, s3=s3, h=h)
    res['z_info'] = dict(btc_first=str(first_valid(zb).date()) if first_valid(zb) is not None else None, eth_first=str(first_valid(ze).date()) if first_valid(ze) is not None else None)
    return res

# ===================================================================================================================== B2.3
def b23_inputs(D, I):
    c = D.btc_close; idx = c.index
    cm = I.cm[['CapMrktCurUSD', 'CapMVRVCur']].astype(float).dropna()          # on Coin Metrics' own daily index (already lagged one day)
    full = pd.date_range(cm.index[0], cm.index[-1], freq='D'); cm = cm.reindex(full)
    MC = cm['CapMrktCurUSD']; MV = cm['CapMVRVCur']; RC = MC / MV
    sd730 = MC.rolling(730, min_periods=730).std()
    mvrvz = ((MC - RC) / sd730).reindex(idx)
    lmvrv = np.log(MV.where(MV > 0)).reindex(idx)
    ath_src = pd.concat([I.ext[I.ext.index < idx[0]], c]).cummax().reindex(idx)
    mayer = c / c.rolling(200, min_periods=200).mean()
    X = pd.DataFrame(dict(mvrvz=mvrvz, lmvrv=lmvrv, lmayer=np.log(mayer).shift(1), ldd_ath=np.log(c / ath_src).shift(1)), index=idx)
    return X

def b23_run(D, I, K, seed):
    log('B2.3: valuation as a tail-risk predictor')
    key = K['B2.3']; c = D.btc_close; X = b23_inputs(D, I)
    dd90 = mdd_forward(c, 90); y = (dd90 >= .30).astype(float).where(dd90.notna())
    rows = X.notna().all(axis=1)
    o_idx = X.index[rows.values]
    Xv = X.loc[o_idx, ['mvrvz', 'lmvrv']].values; Xp = X.loc[o_idx, ['lmayer', 'ldd_ath']].values; yv = y.reindex(o_idx).values
    q0 = o_idx[0]; refits = pd.date_range(pd.Timestamp(q0.year, ((q0.month - 1) // 3) * 3 + 1, 1, tz='UTC'), o_idx[-1], freq='QS')
    refits = refits[refits >= q0]
    pv = LS.wf_logit(o_idx, Xv, yv, 90, refits, key=key)
    pp = LS.wf_logit(o_idx, Xp, yv, 90, refits, key=key)
    pb = LS.wf_base_rate(o_idx, yv, 90, key=key)
    P = pd.DataFrame(dict(y=yv, dd90=dd90.reindex(o_idx).values, p_val=pv, p_price=pp, p_base=pb), index=o_idx)
    P = pd.concat([P, X.loc[o_idx]], axis=1)
    res = dict(first_row=str(q0.date()), first_refit=str(refits[0].date()) if len(refits) else None, n_refits=int(len(refits)), win={})
    for w, (a, b) in WIN23.items():
        last = min(b - pd.Timedelta(days=90), S3_23_LAST) if w == 'S3' else b - pd.Timedelta(days=90)
        m = (P.index >= a) & (P.index <= last) & P[['y', 'p_val', 'p_price', 'p_base']].notna().all(axis=1).values
        Q = P[m]
        if not len(Q): res['win'][w] = dict(n=0); continue
        lib.check_origins(Q.index, 90, b)
        res['win'][w] = b23_score(Q, a, key, seed + ord(w[1]))
    res['_P'] = P
    return res

def b23_score(Q, a, key, seed):
    y = Q.y.values; bm = LS.brier(Q.p_val.values, y); bb = LS.brier(Q.p_base.values, y); bp = LS.brier(Q.p_price.values, y)
    cl = block_ids(Q.index, a, 90)
    def bss(bref):
        return lambda idx: (1 - bm[idx].sum() / bref[idx].sum()) if bref[idx].sum() > 0 else np.nan
    out = dict(n=int(len(Q)), events=int(y.sum()), event_rate=float(y.mean()), blocks90=int(len(np.unique(cl))), span=[str(Q.index[0].date()), str(Q.index[-1].date())],
               brier_model=float(bm.mean()), brier_base=float(bb.mean()), brier_price=float(bp.mean()),
               mean_p=dict(val=float(Q.p_val.mean()), price=float(Q.p_price.mean()), base=float(Q.p_base.mean())))
    out['vs_base'] = cboot_stat(len(Q), cl, bss(bb), seed, key)
    out['vs_price'] = cboot_stat(len(Q), cl, bss(bp), seed + 1, key)
    out['p_arm'] = float(max(out['vs_base']['p_le'] or 1., out['vs_price']['p_le'] or 1.))
    for nm, pr in (('base', Q.p_base.values), ('price', Q.p_price.values)):
        try:
            dl_ = LS.delong(y, Q.p_val.values, pr, key=key); out[f'auc_vs_{nm}'] = dict(model=dl_['auc1'], bench=dl_['auc2'], diff=dl_['diff'], p_two=dl_['p_two'])
        except Exception as ex: out[f'auc_vs_{nm}'] = dict(error=type(ex).__name__)
    # the event's own borderline origins (+-0.25 percentage points of the 30% threshold), flags flipped (reference)
    bmask = np.abs(Q.dd90.values - .30) <= .0025
    if bmask.any():
        y2 = y.copy(); y2[bmask] = 1 - y2[bmask]; bm2 = LS.brier(Q.p_val.values, y2)
        out['own_borderline'] = dict(n=int(bmask.sum()), bss_base_flipped=float(1 - bm2.sum() / LS.brier(Q.p_base.values, y2).sum()),
                                     bss_price_flipped=float(1 - bm2.sum() / LS.brier(Q.p_price.values, y2).sum()))
    else: out['own_borderline'] = dict(n=0)
    out['_d'] = pd.DataFrame(dict(d_base=bb - bm, d_price=bp - bm), index=Q.index)
    return out

# ===================================================================================================================== B2.4
def abnormal_trades(I, idx):
    """residual of log trades_t on [1, log RV5_t-1, log volume_t-1]; coefficients from rows <= t-1 (expanding, >= 30 rows)"""
    lt = np.log(I.trades.where(I.trades > 0)); lv = np.log(I.bvolume.where(I.bvolume > 0))
    rv = I.rv5.rv5.astype(float); lrv = np.log(rv.where(rv > 0))
    F = pd.DataFrame(dict(lt=lt, lrv1=lrv.shift(1, freq='D').reindex(lt.index), lv1=lv.shift(1, freq='D').reindex(lt.index))).dropna()   # calendar-day lags
    Xa = np.c_[np.ones(len(F)), F['lrv1'].values, F['lv1'].values]; yv = F['lt'].values; n = len(F)
    XtX = np.cumsum(np.einsum('ni,nj->nij', Xa, Xa), 0); Xty = np.cumsum(Xa * yv[:, None], 0)
    res = np.full(n, np.nan)
    for t in range(30, n):
        try: w = np.linalg.solve(XtX[t - 1], Xty[t - 1])
        except np.linalg.LinAlgError: continue
        res[t] = yv[t] - Xa[t] @ w
    return pd.Series(res, index=F.index).reindex(idx), dict(rows=int(n), first=str(F.index[0].date()), trades_first=str(I.trades.index[0].date()))

def b24_flags(D, I):
    c = D.btc_close; idx = c.index
    r30 = np.log(c / c.shift(30)); HRraw = top_decile_flag(r30)
    ab, abinfo = abnormal_trades(I, idx)
    ASraw = top_decile_flag(ab, I.trades.index[0].normalize())
    fd = I.fund['BTC'].reindex(idx); pr = I.premium.reindex(idx)
    Craw = ((top_decile_flag(fd, I.fund_first['BTC']) > 0) | (top_decile_flag(pr, first_valid(I.premium)) > 0)).astype(float)
    F = pd.DataFrame(dict(HR=lag1(HRraw), AS=lag1(ASraw), C=lag1(Craw)), index=idx)
    F['JA'] = F.HR * F.AS; F['M'] = F.HR * (1 - F.AS); F['JB'] = F.AS * F.C
    return F, dict(abnormal=abinfo, r30=r30, ab=ab, fund=fd, prem=pr)

def ratio_stats(E, base, sets, cl, key, seed):
    """ratios over index sets (boolean arrays): R_base(F) and the matched ratio when sets has 'J' and 'M'"""
    out = {}
    def rb(F):
        return lambda idx: (E[idx][F[idx]].sum() / base[idx][F[idx]].sum()) if base[idx][F[idx]].sum() > 0 else np.nan
    for nm, F in sets.items():
        if nm == 'M': continue
        if F.sum() == 0: out[f'Rbase_{nm}'] = dict(days=0); continue
        r = cboot_stat(len(E), cl, rb(F), seed + len(out), key, null=1.)
        r.update(days=int(F.sum()), events=int(E[F].sum()), expected=float(base[F].sum()), freq=float(E[F].mean()))
        out[f'Rbase_{nm}'] = r
    if 'J' in sets and 'M' in sets:
        J, M = sets['J'], sets['M']
        def rm(idx):
            j, m = J[idx], M[idx]
            if j.sum() == 0 or m.sum() == 0: return np.nan
            fm = E[idx][m].mean()
            return (E[idx][j].mean() / fm) if fm > 0 else np.nan
        if J.sum() and M.sum():
            r = cboot_stat(len(E), cl, rm, seed + 50, key, null=1.); r.update(days_J=int(J.sum()), days_M=int(M.sum()), freq_J=float(E[J].mean()), freq_M=float(E[M].mean()))
            out['Rmatch'] = r
        else: out['Rmatch'] = dict(days_J=int(J.sum()), days_M=int(M.sum()))
    return out

def b24_window(F, E, Eref, base, grp, a, b, key, seed):
    last = b - pd.Timedelta(days=30)
    m = (F.index >= a) & (F.index <= last) & np.isfinite(E.values) & np.isfinite(base.values)
    idx = F.index[m]
    if not len(idx): return dict(n=0)
    lib.check_origins(idx, 30, b)
    Ev = E.values[m]; bv = base.values[m]; cl = block_ids(idx, a, 30)
    if grp == 'A': sets = dict(J=F.JA.values[m] > 0, M=F.M.values[m] > 0)
    else: sets = dict(J=F.JB.values[m] > 0, AS=F.AS.values[m] > 0, C=F.C.values[m] > 0)
    out = ratio_stats(Ev, bv, sets, cl, key, seed)
    out.update(n=int(len(idx)), events=int(Ev.sum()), event_rate=float(Ev.mean()), mean_base=float(bv.mean()), blocks30=int(len(np.unique(cl))),
               span=[str(idx[0].date()), str(idx[-1].date())], j_clusters=int(len(np.unique(cl[sets['J']]))) if sets['J'].any() else 0)
    J = sets['J']
    out['lift_in_window'] = float(Ev[J].mean() / Ev.mean()) if J.any() and Ev.mean() > 0 else None
    Er = Eref.values[m]; okr = np.isfinite(Er)
    out['ref_from_origin'] = dict(event_rate=float(np.nanmean(Er)), freq_J=float(np.nanmean(Er[J & okr])) if (J & okr).any() else None,
                                  Rbase_J=float(np.nansum(Er[J & okr]) / bv[J & okr].sum()) if (J & okr).any() and bv[J & okr].sum() > 0 else None)
    out['_m'] = m
    return out

def run_b24(D, I, K, seed):
    log('B2.4: euphoria with attention (A) and attention x carry (B)')
    c = D.btc_close; F, info = b24_flags(D, I)
    dd30 = mdd_forward(c, 30); E = (dd30 >= .15).astype(float).where(dd30.notna())
    mn30 = min_forward(c, 30); Eref = (mn30 <= -.15).astype(float).where(mn30.notna())
    ok = E.notna(); oi = E.index[ok.values]
    base = pd.Series(np.nan, index=E.index)
    base[oi] = LS.wf_base_rate(oi, E[oi].values, 30, key=K['B2.4-A'])
    res = dict(flag_info=dict(abnormal=info['abnormal'], HR_first=str(F.index[(F.HR > 0).values][0].date()) if (F.HR > 0).any() else None,
                              AS_first=str(F.index[(F.AS > 0).values][0].date()) if (F.AS > 0).any() else None,
                              C_first=str(F.index[(F.C > 0).values][0].date()) if (F.C > 0).any() else None))
    for grp in ('A', 'B'):
        arm = f'B2.4-{grp}'; key = K[arm]; o = dict(win={})
        for w, (a, b) in WIN24[grp].items():
            o['win'][w] = b24_window(F, E, Eref, base, grp, a, b, key, seed + (0 if grp == 'A' else 100) + 10 * int(w[1]))
        # pooled S1 + S2 bootstrap t of the log ratio (seen hurdle of (B)); printed for (A) too
        m = o['win']['S1'].get('_m', np.zeros(len(F), bool)) | o['win']['S2'].get('_m', np.zeros(len(F), bool))
        idx = F.index[m]; Ev = E.values[m]; bv = base.values[m]
        a1, a2 = WIN24[grp]['S1'][0], WIN24[grp]['S2'][0]
        cl = np.where(idx < a2, block_ids(idx, a1, 30), 100000 + block_ids(idx, a2, 30))
        J = (F.JA.values[m] if grp == 'A' else F.JB.values[m]) > 0
        def lr(idx_):
            s = bv[idx_][J[idx_]].sum(); return float(np.log(Ev[idx_][J[idx_]].sum() / s)) if s > 0 and Ev[idx_][J[idx_]].sum() > 0 else np.nan
        o['pooled_logratio'] = cboot_stat(len(Ev), cl, lr, seed + 500 + (0 if grp == 'A' else 1), key) if J.any() else dict(days=0)
        if grp == 'B':
            AS = F.AS.values[m] > 0; C = F.C.values[m] > 0
            def lr2(idx_):
                def rr(Fm):
                    s = bv[idx_][Fm[idx_]].sum(); return Ev[idx_][Fm[idx_]].sum() / s if s > 0 else np.nan
                rj, ra, rc = rr(J), rr(AS), rr(C); mx = np.nanmax([ra, rc]) if np.isfinite([ra, rc]).any() else np.nan
                return float(np.log(rj / mx)) if (np.isfinite(rj) and np.isfinite(mx) and rj > 0 and mx > 0) else np.nan
            o['pooled_log_joint_over_single'] = cboot_stat(len(Ev), cl, lr2, seed + 600, key) if J.any() else dict(days=0)
        res[arm] = o
    res['_F'] = F; res['_E'] = E; res['_base'] = base; res['_Eref'] = Eref
    return res

# ===================================================================================================================== family tests and verdicts
def s3_sign(est, se, positive_is_effect=True, null=0.):
    if est is None or not np.isfinite(est): return 'S3 kill not applicable', True
    ok = (est > null) if positive_is_effect else (est < null)
    if ok: return 'same sign', True
    opp = (est < null) if positive_is_effect else (est > null)
    if opp and se and np.isfinite(se) and abs(est - null) > se: return 'contradicted in S3', False
    return 'opposite or zero sign', False

def family_btc(R21, R23, K, seed):
    """Holm (primary, D6.2) over the BTC forecast members of F-CRASH in B1 and B2 per window; StepM cross-check"""
    J1 = json.load(open(os.path.join(lib.OUT, 'B1', 'B1.json')))
    ser1 = pd.read_csv(os.path.join(lib.OUT, 'B1', 'btc_dlogscore_series.csv'))
    out = {}
    for w in ('S1', 'S2'):
        p = {m: float(J1['fam'][w]['p_one'][m]) for m in B1_MEMBERS}
        for e in ('F7', 'F30'):
            p[f'B2.1-{e}'] = R21[f'B2.1-{e}']['win'][w]['delta']['p_le'] if R21[f'B2.1-{e}']['win'][w].get('n_blocks') else 1.
        p['B2.3'] = R23['win'][w]['p_arm'] if R23['win'][w].get('n') else 1.
        names = list(p); adj = dict(zip(names, LS.holm([p[a] for a in names])))
        cols = {}
        for m in B1_MEMBERS:
            s = ser1[(ser1.arm == m) & (ser1.window == w)]
            if len(s): cols[m] = pd.Series(s.dlogscore.values, index=pd.DatetimeIndex(pd.to_datetime(s.origin)).tz_localize('UTC'))
        for e in ('F7', 'F30'):
            S = R21[f'B2.1-{e}']['series'].get(w)
            if S is not None: cols[f'B2.1-{e}'] = S.groupby(level=0)['d'].mean()
        dq = R23['win'][w].get('_d')
        if dq is not None:
            a = WIN23[w][0]; bid = block_ids(dq.index, a, 90)
            first = pd.DatetimeIndex(dq.index.to_series().groupby(bid).first().tolist())
            for nm in ('d_base', 'd_price'):
                g = dq[nm].groupby(bid).mean()
                cols[f'B2.3:{nm}'] = pd.Series(g.values, index=first)
        Dm = pd.concat(cols, axis=1).sort_index()
        sm = None
        if len(Dm) >= 10:
            r = LS.stepm(Dm, B=B_BOOT, seed=seed + 90 + int(w[1]), key=K['B2.1-F7'])
            sm = {n: dict(t=float(t), p_adj=float(q)) for n, t, q in zip(r['names'], r['t'], r['p_adj'])}
            sm['B2.3'] = dict(t=min(sm['B2.3:d_base']['t'], sm['B2.3:d_price']['t']), p_adj=max(sm['B2.3:d_base']['p_adj'], sm['B2.3:d_price']['p_adj'])) if 'B2.3:d_base' in sm else None
        out[w] = dict(p_one=p, holm=adj, stepm=sm, members=names, rows=int(len(Dm)))
    return out

def verdicts(R21, R22, R23, R24, FAM, power):
    V = {}
    # ---- B2.1
    for e in ('F7', 'F30'):
        arm = f'B2.1-{e}'; o = R21[arm]; c = {}
        for w in ('S1', 'S2'):
            x = o['win'][w]
            if not x.get('n_blocks'): c[w] = dict(ci_excl_0=False, family=False, calib=False); continue
            d = x['delta']; cal = x.get('calib', {})
            c[w] = dict(ci_excl_0=bool(d['est'] > 0 and d['p_two'] < .05), family=bool(FAM[w]['holm'][arm] < .05),
                        calib=bool(cal.get('ok') and cal.get('point_ok') and cal.get('ci_covers_1')), established=bool(cal.get('established')))
        pt = o['pooled'].get('delta', {}); c['hurdle_t'] = pt.get('t'); c['hurdle'] = bool(pt.get('t') is not None and pt['t'] >= 3.8)
        rule = all(c[w]['ci_excl_0'] and c[w]['family'] and c[w]['calib'] for w in ('S1', 'S2')) and c['hurdle']
        x3 = o['win']['S3']; s3s = []
        if not x3.get('n_blocks') or x3.get('active_share', 0) == 0: s3c = ('S3 kill not applicable', True)
        else: s3c = s3_sign(x3['delta']['est'], x3['delta']['se'])
        s3s.append(('combined', s3c))
        for which in ('F1', 'F2'):
            y3 = o['s3_single'][which]
            if not y3.get('n_blocks') or y3.get('active_share', 0) == 0: s3s.append((which, ('S3 kill not applicable', True)))
            else: s3s.append((which, s3_sign(y3['delta']['est'], y3['delta']['se'])))
        s3ok = all(v[1] for _, v in s3s)
        passed = bool(rule and s3ok)
        est = all(c[w].get('established') for w in ('S1', 'S2'))
        V[arm] = dict(conditions=c, rule_met=bool(rule), s3={k: v[0] for k, v in s3s}, s3_ok=s3ok, passed=passed,
                      calibration='established' if est else 'calibration not established', label=power.get(arm, {}).get('label'),
                      family_p={w: FAM[w]['holm'][arm] for w in ('S1', 'S2')}, status='passed' if passed else 'failed')
    # ---- B2.2
    pk = {}
    for hn in ('m1', 'm3'):
        for nm in ('skew', 'ret'): pk[f'B2.2-BTC-{nm}{hn[1]}m'] = R22[hn]['btc'][nm].get('p', 1.)
    sk = ('B2.2-BTC-skew1m', 'B2.2-BTC-skew3m'); h2 = dict(zip(sk, LS.holm([pk[a] for a in sk])))
    a4 = tuple(pk); h4 = dict(zip(a4, LS.holm([pk[a] for a in a4])))
    for hn in ('m1', 'm3'):
        arm = f'B2.2-BTC-skew{hn[1]}m'; o = R22[hn]['btc']['skew']
        neg = bool(o.get('slope') is not None and o['slope'] < 0)
        rule = bool(neg and h2[arm] < .05)
        eth = R22[hn]['eth']['skew']; eth_ok = bool(eth.get('slope') is not None and eth['slope'] < 0)
        s3 = R22[hn]['s3']['skew']; s3v, s3ok = s3_sign(s3.get('slope'), s3.get('se_hac') if s3.get('se_hac') else s3.get('se_ols'), positive_is_effect=False)
        passed = bool(rule and eth_ok and s3ok)
        V[arm] = dict(rule_met=rule, slope=o.get('slope'), p=pk[arm], holm2_p=h2[arm], holm4_p=h4[arm], eth_sign='negative' if eth_ok else 'not negative',
                      eth_kill=bool(rule and not eth_ok), s3=s3v, s3_ok=s3ok, passed=passed, label=power.get(arm, {}).get('label'),
                      status='passed' if passed else 'failed', holm4_differs=bool((h4[arm] < .05) != (h2[arm] < .05) and neg))
        arm = f'B2.2-BTC-ret{hn[1]}m'; o = R22[hn]['btc']['ret']
        V[arm] = dict(rule_met=False, slope=o.get('slope'), p=pk[arm], holm4_p=h4[arm], passed=False, label=power.get(arm, {}).get('label'),
                      status='failed', note='report-only: the return regressions cannot pass on their own (PREREG B2.2)')
        arm = f'B2.2-ETH-skew{hn[1]}m'; o = R22[hn]['eth']['skew']
        V[arm] = dict(rule_met=False, slope=o.get('slope'), p=o.get('p'), passed=False, label=power.get(arm, {}).get('label'), status='failed',
                      sign='negative' if (o.get('slope') is not None and o['slope'] < 0) else 'not negative',
                      note='kill-only sign check (no pass rule): ' + ('negative, kills nothing' if (o.get('slope') is not None and o['slope'] < 0) else 'not negative, kills a BTC skew pass at this horizon'))
    rep = any(V[a]['passed'] for a in sk)
    # ---- B2.3
    c = {}
    for w in ('S1', 'S2'):
        x = R23['win'][w]
        if not x.get('n'): c[w] = dict(bss_base_pos=False, bss_price_pos=False, family=False); continue
        c[w] = dict(bss_base_pos=bool(x['vs_base']['est'] > 0), bss_price_pos=bool(x['vs_price']['est'] > 0), family=bool(FAM[w]['holm']['B2.3'] < .05), p_arm=x['p_arm'])
    rule = all(c[w]['bss_base_pos'] and c[w]['bss_price_pos'] and c[w]['family'] for w in ('S1', 'S2'))
    x3 = R23['win']['S3']
    if not x3.get('n'): s3v, s3ok = 'S3 kill not applicable', True
    else:
        v1 = s3_sign(x3['vs_base']['est'], x3['vs_base']['se']); v2 = s3_sign(x3['vs_price']['est'], x3['vs_price']['se'])
        s3ok = v1[1] and v2[1]; s3v = f'vs base: {v1[0]}; vs price-only: {v2[0]}'
    V['B2.3'] = dict(conditions=c, rule_met=bool(rule), s3=s3v, s3_ok=s3ok, passed=bool(rule and s3ok), label=power.get('B2.3', {}).get('label'),
                     family_p={w: FAM[w]['holm']['B2.3'] for w in ('S1', 'S2')}, status='passed' if (rule and s3ok) else 'failed')
    # ---- B2.4
    p24 = {}; cond24 = {}
    for grp in ('A', 'B'):
        arm = f'B2.4-{grp}'; o = R24[arm]; c = {}; ps = []
        for w in ('S1', 'S2'):
            x = o['win'][w]; rb = x.get('Rbase_J', {})
            okb = bool(rb.get('days') and rb['est'] >= 1.5 and rb['ci95'][0] > 1); ps.append(rb.get('p_two') or 1.)
            cw = dict(Rbase=rb.get('est'), Rbase_ok=okb)
            if grp == 'A':
                rm = x.get('Rmatch', {}); okm = bool(rm.get('est') is not None and np.isfinite(rm['est']) and rm['est'] >= 1.5 and rm['ci95'][0] > 1); ps.append(rm.get('p_two') or 1.)
                cw.update(Rmatch=rm.get('est'), Rmatch_ok=okm, ok=bool(okb and okm))
            else:
                ra = x.get('Rbase_AS', {}).get('est'); rc = x.get('Rbase_C', {}).get('est')
                mx = np.nanmax([v for v in (ra, rc) if v is not None]) if any(v is not None for v in (ra, rc)) else None
                ab = bool(rb.get('est') is not None and mx is not None and rb['est'] > mx)
                cw.update(max_single=mx, above_single=ab, ok=bool(okb and ab))
            c[w] = cw
        if grp == 'B':
            pt = o['pooled_logratio']; c['hurdle_t'] = pt.get('t'); c['hurdle'] = bool(pt.get('t') is not None and pt['t'] >= 3.8)
        p24[arm] = float(max(ps)); cond24[arm] = c
    h24 = dict(zip(p24, LS.holm([p24[a] for a in p24])))
    for grp in ('A', 'B'):
        arm = f'B2.4-{grp}'; o = R24[arm]; c = cond24[arm]
        rule = all(c[w]['ok'] for w in ('S1', 'S2')) and h24[arm] < .05 and (grp == 'A' or c['hurdle'])
        x3 = o['win']['S3']; rb3 = x3.get('Rbase_J', {})
        if not rb3.get('days'): s3v, s3ok = 'S3 kill not applicable (no joint-flag day in S3)', True
        else:
            v1 = s3_sign(rb3['est'], rb3.get('se'), null=1.); s3ok = v1[1]; s3v = f'R_base: {v1[0]}'
            if grp == 'A':
                rm3 = x3.get('Rmatch', {})
                if rm3.get('est') is not None and np.isfinite(rm3['est']):
                    v2 = s3_sign(rm3['est'], rm3.get('se'), null=1.); s3ok = s3ok and v2[1]; s3v += f'; R_match: {v2[0]}'
                else: s3v += '; R_match: not applicable (no matched day or no event in S3)'
        V[arm] = dict(conditions=c, p=p24[arm], holm2_p=h24[arm], rule_met=bool(rule), s3=s3v, s3_ok=s3ok, passed=bool(rule and s3ok),
                      label=power.get(arm, {}).get('label'), status='passed' if (rule and s3ok) else 'failed')
    # ---- B2-wide Holm cross-check (each arm's largest p over its windows)
    pw = {}
    for e in ('F7', 'F30'):
        arm = f'B2.1-{e}'; pw[arm] = max((R21[arm]['win'][w]['delta']['p_le'] if R21[arm]['win'][w].get('n_blocks') else 1.) for w in ('S1', 'S2'))
    for a in sk: pw[a] = pk[a]
    pw['B2.3'] = max((R23['win'][w]['p_arm'] if R23['win'][w].get('n') else 1.) for w in ('S1', 'S2'))
    for a in p24: pw[a] = p24[a]
    hw = dict(zip(CAN_PASS, LS.holm([pw[a] for a in CAN_PASS])))
    for a in CAN_PASS: V[a]['b2wide_holm_p'] = hw[a]; V[a]['depends_on_reading'] = bool(V[a]['passed'] and hw[a] >= .05)
    return V, dict(holm_b22_2=h2, holm_b22_4=h4, holm_b24_2=h24, b2wide_p=pw, b2wide_holm=hw, replicates=rep)

def load_power():
    p = pd.read_csv(os.path.join(lib.OUT, 'power.csv')); p = p[p.kind == 'arm']
    want = open(os.path.join(lib.OUT, 'power.sha256')).read().split()[0]
    if lib.sha256_file(os.path.join(lib.OUT, 'power.csv')) != want: raise RuntimeError('power.csv hash differs from out/power.sha256')
    return {r.arm: dict(label=r.label, power=r.power_at_delta, delta=r.delta_star, mc_se=r.mc_se, bar=r.bar) for r in p.itertuples() if str(r.entry).startswith('B2.')}

# ===================================================================================================================== build and run
def compute(D, I, K):
    t0 = time.time()
    log('panels: BTC, ETH (Layer 0 of the F-events)')
    PN = dict(BTC=build_btc_panel(D, K['B2.1-F7']), ETH=build_eth_panel(D, K['B2.1-F7']))
    FL = dict(BTC=flags_for('BTC', D.btc_close, I), ETH=flags_for('ETH', D.eth_close, I))
    R21 = run_b21(PN, FL, K, SEEDS['B2.1'])
    R22 = run_b22(D, I, K, SEEDS['B2.2'])
    R23 = b23_run(D, I, K, SEEDS['B2.3'])
    R24 = run_b24(D, I, K, SEEDS['B2.4'])
    FAM = family_btc(R21, R23, K, SEEDS['B2.1'])
    power = load_power()
    V, H = verdicts(R21, R22, R23, R24, FAM, power)
    info = dict(basis=I.basis_info, fund_first={k: str(v.date()) for k, v in I.fund_first.items()}, oi_first={k: str(v.date()) for k, v in I.oi_first.items()},
                oi_zero_rows=I.oi_zero, switch=PN['BTC'].switch, l0_check=PN['BTC'].l0_check,
                eth=dict(first=str(D.eth_close.index[0].date()), last=str(D.eth_close.index[-1].date()), rows=int(len(D.eth_close))),
                flags={coin: dict(F1_first_active=str(FL[coin]['F1'].index[(FL[coin]['F1'] > 0).values][0].date()) if (FL[coin]['F1'] > 0).any() else None,
                                  F2_first_active=str(FL[coin]['F2'].index[(FL[coin]['F2'] > 0).values][0].date()) if (FL[coin]['F2'] > 0).any() else None,
                                  F1_basis_days=int((FL[coin]['src'] == 'basis').sum()), F1_funding_days=int((FL[coin]['src'] == 'funding').sum()),
                                  basis_first=str(FL[coin]['b_first'].date()) if FL[coin]['b_first'] is not None else None,
                                  F1_basis_eligible_from=str((FL[coin]['b_first'] + pd.Timedelta(days=365)).date()) if FL[coin]['b_first'] is not None else None,
                                  F1_funding_eligible_from=str((FL[coin]['f_first'] + pd.Timedelta(days=365)).date()),
                                  F2_eligible_from=str((FL[coin]['oi_first'] + pd.Timedelta(days=365)).date())) for coin in ('BTC', 'ETH')},
                eth_l0_first={e: str(PN['ETH'].idx[np.flatnonzero(np.isfinite(PN['ETH'].L0F[e]))[0]].date()) for e in ('F7', 'F30')})
    return dict(PN=PN, FL=FL, R21=R21, R22=R22, R23=R23, R24=R24, FAM=FAM, V=V, H=H, power=power, info=info, elapsed=time.time() - t0, synthetic=D.synthetic)

def jsonable(x):
    if isinstance(x, dict): return {str(k): jsonable(v) for k, v in x.items() if not str(k).startswith('_') and k not in ('series',)}
    if isinstance(x, (list, tuple)): return [jsonable(v) for v in x]
    if isinstance(x, (np.bool_,)): return bool(x)
    if isinstance(x, (np.integer,)): return int(x)
    if isinstance(x, (np.floating, float)): return None if not np.isfinite(x) else float(x)
    if isinstance(x, (pd.Series, pd.DataFrame, np.ndarray)): return None
    if isinstance(x, (pd.Timestamp,)): return str(x)
    return x

def save_series(res):
    """per-block B2.1 Delta (for B3 and D5b), the B2.3 daily Brier differentials, and the daily BTC panel of B2's flags and model
    probabilities (for M* in B3)"""
    os.makedirs(OUTD, exist_ok=True); rows = []
    for arm in ('B2.1-F7', 'B2.1-F30'):
        for w, S in res['R21'][arm]['series'].items():
            for d, r in S.iterrows(): rows.append(dict(arm=arm, window=w, origin=str(d.date()), asset=r['asset'], dlogscore=float(r['d'])))
    for w, x in res['R23']['win'].items():
        if x.get('_d') is not None:
            for d, r in x['_d'].iterrows(): rows.append(dict(arm='B2.3', window=w, origin=str(d.date()), asset='BTC', d_brier_base=float(r['d_base']), d_brier_price=float(r['d_price'])))
    pd.DataFrame(rows).to_csv(os.path.join(OUTD, 'b2_series.csv'), index=False, float_format='%.10g')
    A = res['PN']['BTC']; F = res['FL']['BTC']; F24 = res['R24']['_F']; P = res['R23']['_P']
    pv = P.p_val.reindex(A.idx); mv_flag = lag1((pv > exp_q(pv, .9)).astype(float).where(pv.notna(), 0.))
    Pn = pd.DataFrame(dict(date=[str(d.date()) for d in A.idx], close=A.close.values, L0_F7=A.L0F['F7'], L0_F30=A.L0F['F30'],
                           F1=F['F1'].values, F2=F['F2'].values, F1_source=F['src'].values, basis=F['basis'].values, funding30=F['f30'].values, oi_minus_px30=F['x2'].values,
                           B23_p_val=pv.values, B23_p_price=P.p_price.reindex(A.idx).values, B23_p_base=P.p_base.reindex(A.idx).values, MVRV_flag=mv_flag.values,
                           HR=F24.HR.reindex(A.idx).values, AS=F24.AS.reindex(A.idx).values, C=F24.C.reindex(A.idx).values, JA=F24.JA.reindex(A.idx).values,
                           JB=F24.JB.reindex(A.idx).values))
    Pn.to_csv(os.path.join(OUTD, 'b2_btc_flags_daily.csv'), index=False, float_format='%.10g')

def update_register(res, REG, K):
    V = res['V']; out = {}
    for arm, entry, hyp in ARMS:
        v = V[arm]; k = K[arm]
        if entry == 'B2.1': d = res['R21'][arm]['pooled'].get('delta', {}); sr, n = d.get('t'), d.get('n')
        elif entry == 'B2.2':
            hn = 'm1' if arm.endswith('1m') else 'm3'; coin = 'btc' if '-BTC-' in arm else 'eth'; nm = 'skew' if 'skew' in arm else 'ret'
            o = res['R22'][hn][coin][nm]; sr, n = o.get('t_hac'), o.get('n')
        elif entry == 'B2.3':
            x = res['R23']['win']
            sr = min([(x[w][b]['t'] if x[w][b]['t'] is not None else np.nan) for w in ('S1', 'S2') if x[w].get('n') for b in ('vs_base', 'vs_price')], default=None)
            n = int(sum(x[w].get('n', 0) for w in ('S1', 'S2')))
        else:
            o = res['R24'][arm]['pooled_logratio']; sr, n = o.get('t'), o.get('n')
        sr = float(sr) if sr is not None and np.isfinite(sr) else None
        note = v.get('note') or (('rule met' if v['rule_met'] else 'rule not met') + (f"; killed in S3 ({v['s3'] if isinstance(v['s3'], str) else '; '.join(f'{a}: {b}' for a, b in v['s3'].items())})" if (v['rule_met'] and not v['passed']) else '') + f"; label {v.get('label')}")
        REG.update(k, 'ran', sr=sr, n=n); REG.update(k, v['status'], sr=sr, n=n, note=note)
        out[arm] = dict(status=v['status'], sr=sr, n=n, note=note, key=k)
    return out

def main():
    global LOGF
    t0 = time.time(); os.makedirs(OUTD, exist_ok=True); LOGF = os.path.join(OUTD, 'run_log.txt')
    prereg = lib.check_prereg(); lib.check_snapshot()
    REG = lib.register()
    if any('batch B2 (crash model' in r.get('name', '') for r in REG.T.rows()): raise SystemExit('B2 trials already registered: a rerun must be registered as a counted variant')
    log('run start; PREREG', prereg[:16])
    I = load_inputs(); log('inputs loaded')
    K = register_all(REG); log('registered', len(K), 'trials')
    D = load_prices_real(I)
    started = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    res = compute(D, I, K)
    REG.vault_open('B2')
    res['trial_status'] = update_register(res, REG, K)
    res['keys'] = K; res['prereg_sha256'] = prereg; res['prereg_sha256_after'] = lib.check_prereg(); res['elapsed_s'] = time.time() - t0
    res['run_started'] = started; res['run_ended'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    res['code_sha256'] = {os.path.basename(p): lib.sha256_file(p) for p in code_files() if os.path.exists(p)}
    save_series(res)
    out = jsonable({k: v for k, v in res.items() if k not in ('PN', 'FL')})
    with open(os.path.join(OUTD, 'B2.json'), 'w') as f: json.dump(out, f, indent=1, default=str)
    log('done', round(time.time() - t0), 's')
    return res

def dev(seed=7):
    """development run on synthetic outcome prices with a throw-away register (2.13); prints only synthetic numbers"""
    global LOGF
    LOGF = None
    I = load_inputs()
    with lib.temp_register() as REG:
        K = register_all(REG)
        D = load_prices_synth(I, seed)
        res = compute(D, I, K)
        res['trial_status'] = update_register(res, REG, K)
        json.dumps(jsonable({k: v for k, v in res.items() if k not in ('PN', 'FL')}), default=str)
    return res

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'run': main()
    elif len(sys.argv) > 1 and sys.argv[1] == 'dev':
        r = dev()
        print('DEV (synthetic prices) statuses:', {a: v['status'] for a, v in r['V'].items()})
