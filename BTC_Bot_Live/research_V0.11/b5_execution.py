"""research_V0.11 batch B5 (PREREG.md section 8): execution fidelity on CEX.IO quotes.

Entries (family F-EXEC, 12 counted arms): B5.1 execution_small-H1 (policy arm + 4 D_nf arms of the merged -H9V; patents_formal-H14V's
print bounds), B5.2 execution_small-H2 (+ patents_formal-H5), B5.3 execution_small-H3 (+ oss_bots_architecture-H6), B5.4
microstructure_orderflow-H4, B5.5 microstructure_orderflow-H6 (AR, CS), B5.6 venue_counterparty_risk-H2 (guard, basis window; + patents_formal-H2).

Everything below was fixed before the registered run (PREREG 2.13: developed on synthetic series with a throw-away register, one run on
real data, results written once). Choices the PREREG text leaves open are listed here and again in RESULTS_B5.md (Deviations /
interpretations):

DATA. Bitstamp minutes (lib.minutes; the grid 2015-12-01..2026-12-09 is complete, flag-1 = zero-volume minutes are kept for prices and
  never count as a trade-through, PREREG 2.1); Binance BTCUSDT minutes (lib.binance_minutes) USD-adjusted by the rolling median of the
  Binance/Bitstamp close ratio over the previous 60 minutes (at least 30 present); CEX.IO best bid and ask minute OHLC from alt_day
  (2024-09-30 04:45..2026-12-09 04:44; no internal holes). Composite reference (per minute, from closes) = the median of the Bitstamp
  close, the adjusted Binance close and the CEX.IO mid close, over the sources present (two sources: their mean; before 2017-08-17:
  Bitstamp alone). A decision at the start of minute i uses the reference of minute i-1 (the last one known). CEX.IO tick 0.1 USD.
  CEX.IO public trade prints (trade.cex.io): the download is refused (HTTP 403 from the venue's front end to lib.dl's client; batch L's
  smoke page of 2024-10-01 is the only page cached); PREREG 2.1: "not run: data unavailable", no substitute. This removes B5.1's upper
  print bound, B5.3's (b') arm and H14V's prints-per-hour measure; B5.1's lower print bound needs only quotes and runs.
EVENTS. The V7ns target-change days of the frozen engine = days on which days['target'] (ffilled) changes, taken from batch L's
  benchmark run bench_V7ns_85_cex0_2014-01-01.pkl (hash checked against out/bench.sha256), 2016-01-01..2026-12-08; side = sign of the
  change, size = |change| (fraction of equity). Decision time = the engine's own trade bar of that day: D 00:05 UTC (the engine records
  row D's target at the first 5-minute bar of day D and trades at it; checked on the ledger). The decision minute is the Bitstamp minute
  stamped D 00:05; decision price p0 = its open (execlearn.study's convention). NOTE: app/execlearn.events_from_v7 (and so research
  V0.04) places each order at D + 1 day + 5 minutes, one day after the engine's trade; B5 uses the engine's time (PREREG 2.2) and reports
  the V0.04 timing only as a descriptive reproduction. The 66 events of V0.04 are the frozen engine's target changes 2022-01-05..2026-11-21
  (reproduced exactly); the first 39 are labelled seen. Days on which the engine skipped the core trade at 85 USD (reason 4) stay in the
  event set (target-change events) and are flagged; results without them are printed beside.
WINDOWS (2.3, CEX.IO rows). Event entries: early/fit = events before 2025-07-01 (from 2016 for B5.1, B5.4); held out = 2025-07-01..
  2025-12-08; S3 = 2025-12-09..2026-12-08 (kill-only, descriptive; post-2026-11-21 slice printed). Hourly synthetic orders: fit
  2024-09-30..2025-06-30, held 2025-07-01..2025-12-08, S3 to the data end; an order belongs to a window only if its 4-hour window closes
  inside it (2.3 rule 1). Horizons in minutes are closed inside the window (B5.4: t0 + h <= the window's last minute).
BOOTSTRAP. "Day-block bootstrap" = resampling whole UTC days with replacement (an event day holds one event; an order day holds up to 240
  orders), B = 5,000, seed lib.seed_of(51..56) per entry. B5.5's slopes and rhos use the stationary bootstrap of 2.8 on the daily series
  (Politis-White block of the truth series, floor 10). One-sided p-values are centred bootstrap p-values.
B5.1. Policies. immediate = a limit IOC at the touch collared to the composite +-10 bp: under the Bitstamp fill rules the touch is the
  Bitstamp open +- the event's half-spread; under the lower print bound the CEX.IO ask (bid) open; if the touch is outside the collar the
  IOC is re-sent each minute (touch and reference of that minute) up to 240 minutes, then at once at minute 240's close touch. h4 / h1 =
  execlearn.simulate(side, o, h, l, c, wait_h, maker=0, taker=0, half_spread=hs) from the snapshot (join the touch, 15-minute reprice,
  fallback at once), called literally for the strict rule; a copy (validated equal to it on every event) adds the other rules. Fill rules:
  R1 strict trade-through (Bitstamp low < limit / high > limit); R2 through by >= 5 bp (low <= limit x (1 - 5 bp)); R3 strict
  trade-through x P = 0.25: each through-minute fills with probability 0.25 independently, scored by its exact expectation (no Monte
  Carlo); lower print bound (events from 2024-10-01): the chase posts at the CEX.IO bid (ask) open, reprices to the previous minute's
  close bid (ask) every 15 minutes, fills when the CEX.IO ask low < the posted price (bid high > it), falls back to the CEX.IO ask (bid)
  close of the last minute; upper print bound: not run (prints unavailable). Half-spread per event: CEX.IO (ask - bid)/2/mid at the
  decision minute's open where quotes exist, else 2.2 bp. Shortfall = side x (price / p0 - 1) in bp; legs: fill and non-fill (fallback)
  with shares; tracking error: RMS per-event shortfall and the account-level yearly sum and root-sum-square of |dtarget| x shortfall;
  g* = -mean(immediate - h4) / P_fill(h4) (the fee gap at which h4's taker share makes waiting cheaper; negative = h4 is already cheaper
  at 0/0). Pass as written (>= 2 of R1-R3 with mean <= 0 and 90% CI upper <= +1 bp before 2025-07-01, point <= 0 held out; and the
  held-out point <= 0 under the lower print bound). If B5.3 triggers the haircut, every maker leg is rerun with it before the verdict
  (order-level thinning: realized fill probability = H_join x the simulated one, the rest at the fallback) and the haircut versions decide.
  D_nf (W = 5, 15, 60, 240): a static join-the-touch limit (posted at the decision at the Bitstamp open -+ the event's half-spread, the
  chase's first post, never repriced) under strict trade-through R1 for W minutes (PREREG B5.1; fix round 1, see FIX ROUND 1 below: the
  registered run used the 15-minute repricing chase here); on a non-fill D_nf = side x (close at W / p0 - 1) in bp;
  regressors: log spread (bp, 2 x half-spread), 1-hour RV of Bitstamp 1-minute log returns before the decision, trend-strength dummy =
  1 if |ln(C_{D-1} / C_{D-21})| >= sigma_D x sqrt(20) (engine daily closes; sigma_D the SD of daily log returns over the 365 days
  ending D-1, at least 255); OLS fitted once by lib_stats.wf_ols at 2025-07-01 on the non-fill events before it (closed pairs), applied
  to the held-out (and S3) non-fill events; constant = the fit sample's mean. Test: reduction 1 - MAE_model / MAE_const >= 10% and the
  Holm (over the 4 W) adjusted one-sided day-block bootstrap p of mean(|e_const| - |e_model|) <= 0 below 0.05, for W = 60 and 240.
  Fewer than 5 training or 2 held-out non-fill events: "not testable" (H1 uses the constant).
B5.2. Each hour on the hour (minute hh:00), a buy and a sell at each delta: join (buy at the bid open, sell at the ask open); +1 tick
  inside (bid + 0.1 if the spread >= 2 ticks, else join; mirrored for sells); -2, -5, -10 bp from the touch (rounded away from the touch
  to the 0.1 tick). Filled at the first minute k in 1..240 whose CEX.IO ask low < the buy price (bid high > the sell price); censored at
  240. Discrete-time hazard on 5-minute intervals j = 1..48: sklearn LogisticRegression(penalty='l2', C=1.0, solver='lbfgs',
  max_iter=1000) on person-period rows; features: delta dummies (4), interval-bin dummies (bins {1},{2},{3},{4-6},{7-12},{13-24},{25-48}:
  6), log spread in ticks, log 1-hour Bitstamp RV, sin and cos of the hour, weekend (continuous features standardized on the training
  rows). Refit monthly at 00:00 UTC on the 1st, 2024-11-01..2025-12-01, on orders whose 4-hour window had closed; each fit predicts the
  orders placed until the next refit. S3 (and its post-2026-11-21 slice) is scored with the pre-S3 model (all orders closed by
  2025-12-09 00:00), descriptive. Benchmarks with the same schedule: Kaplan-Meier per delta (lib_stats.kaplan_meier), and the minute
  trade-through rule as a probability = KM per delta of the Bitstamp trade-through fill time (B5.3 (a)). IBS = mean of the Brier score
  over t = 5, 10, ..., 240 minutes; calibration slope (lib_stats.calib_slope) at 5, 15, 60, 240 minutes. Pass: IBS gain over KM >= 10%
  and every slope in [0.8, 1.2], in the fit window (walk-forward, 2024-11-01..2025-06-30) and held out.
B5.3. The B5.2 orders placed 2024-09-30..2025-12-08: fill within 240 minutes under (a) Bitstamp trade-through (flag-1 minutes never
  fill) and (b) CEX.IO strict quote crossing; (b') not run. Ratio (a)/(b) pooled (decision) and per delta, day-block bootstrap 95% CI,
  one-sided p of log ratio <= log 2; 1-hour markout given a fill = side x (composite 60 minutes after the fill minute / fill price - 1).
  Decision rule as written: pooled (a)/(b) > 2 -> haircut H_delta = (b)/(a) fill-rate ratio for every Bitstamp-minute maker simulation
  (written to out/B5/B5_3_haircut.json; lib.py is batch L's only, so a later batch reads it there). oss_bots_architecture-H6: the five
  zero_fee_edge finalists (the sleeves that passed that study's in-sample screen: crash-buy -4%/60 min and -4%/240 min with +1% or 240
  min; ladders EMA-1440 g 2% K 5, EMA-60 g 2% K 5, EMA-60 g 1% K 5, no time stop) rerun on Bitstamp minutes 2014-01-02..2025-12-08 at
  0% + 2 bp with lib_engine's sleeve simulators under (a) touch = fill, (b) trade-through by >= 1 tick (Bitstamp tick 0.01 USD on days
  with cent prices, 1 USD on days without), (c) every execution price moved one minute later (one extra minute of latency: NOT a stricter
  fill rule, because the current simulator already fills on the next bar: entry at the minute after the signal, take-profit checked from
  the minute after entry; fix round 1, D-B5-14); a sleeve survives if its total P&L keeps its sign and >= 50% of the current
  simulator's under (b), the conservative rule ((c) printed beside as a latency sensitivity). The range bid and the
  harvest ladder are not rerun (not sleeves screened in a sleeve study; the range bid's frozen fill rule already needs a 5 bp
  trade-through).
B5.4. Drift(h) = side x (Bitstamp open at the first minute >= t0 + h / p0 - 1) in bp, h = 5, 15, 60, 240, 720, 1440 minutes, events
  2016-01-01..2025-12-08 with t0 + h inside the window; mean and median with day-block bootstrap 95% CIs; benchmark: 1,000 random minutes
  in 2016-01-01..2025-12-07 with sides drawn at the events' buy share (seed of B5.4). Decision: mean drift(1 h) >= 2 bp with the 95% CI
  excluding 0 -> urgent; <= -2 bp with the CI excluding 0 -> waiting pays; the CI including 0 at every h up to 4 h -> windows up to 4 h
  allowed; otherwise no branch applies (recorded as such).
B5.5. Truth = the day's mean of the minute-close CEX.IO half-spread (ask - bid)/2/mid (days with >= 90% of minutes). Estimates (half
  spread, the pair (d-1, d) assigned to day d), from Bitstamp daily OHLC of traded minutes (primary; Binance daily OHLC beside):
  Abdi-Ranaldo s^2 = 4 (c_{d-1} - eta_{d-1})(c_{d-1} - eta_d), eta = (ln H + ln L)/2, negative set to 0; Corwin-Schultz with beta,
  gamma, alpha of the paper, negative spread set to 0, no overnight adjustment (24/7 market). Pass per arm: Spearman rho >= 0.5 in the fit
  and the held-out window and overlapping 95% CIs of the slope of truth on estimate (OLS, stationary bootstrap). Holm p: H0 rho <= 0.5,
  the larger of the two windows' centred bootstrap p. A descriptive sensitivity (never decides): the estimators on Bitstamp minute pairs
  averaged within the day. Pass (AR) -> c_t = a + b AR_t fitted on the fit window (out/B5/B5_5_cost_model.json) and the zero_fee_edge
  finalists re-scored 2014-01-02..2024-09-29 under it vs the flat 2 bp (rank changes printed).
B5.6. Pre-S3 events 2024-10-01..2025-12-08 (buys = risk-adding, sells = exposure-reducing), S3 descriptive. Reference = the Bitstamp close
  of the decision minute. Benchmark = immediate at the CEX.IO quote (ask open for a buy). Guard condition at minute t (data to t-1):
  stale-and-off = the CEX.IO bid and ask unchanged (minute high = low = previous close, both sides) for >= 15 consecutive minutes and
  |CEX.IO mid / composite - 1| >= 40 bp; offset = median |gap| over the last 60 minutes > 50 bp. Guard arm (buys): if the condition holds
  at the decision, wait until it clears (cap 360 minutes), then a limit IOC at composite x (1 + 10 bp) re-sent each minute until the ask
  is inside it (cap 24 h, then at the ask); if it does not hold at the decision the buy executes as the benchmark. Basis window (buys):
  the first minute k in 0..60 with the CEX.IO mid open <= composite x (1 - 2 bp) buys at that minute's ask open, else at minute 60's ask
  open. Sells execute at once in both arms; what each arm would have done to them (mirror rules) is scored, descriptive only.
  Improvement = benchmark cost - arm cost (bp, positive = arm better). Pass as written (mean >= 1 bp with the day-block 95% CI excluding
  0 over the pre-S3 buys, the same sign held out, no calendar month with buys below -5 bp); value in CAGR points = yearly sum of
  |dtarget| x improvement. Guard: "not testable before S3" if no pre-S3 buy meets the condition at its decision. Sensitivity grid
  (stale-gap 25/40/60 x offset 35/50/75 bp), never selects. B5.4 urgent -> a pass of either arm is void.
FAMILY. D6.2 made Holm primary in every family (out/D6/family_test_primary.json). F-EXEC Holm over the arms with a decision test p
  (B5.1-policy: the second-smallest over R1-R3 of the non-inferiority p of H0 mean >= +1 bp; D_nf: their p; B5.3; B5.4; B5.5 AR, CS;
  B5.6 guard (if testable), basis window); B5.2 is a calibration (no p). An arm with a pass rule and a test (B5.1, B5.5, B5.6) passes only
  if its own rule is met and its Holm-adjusted p < 0.05; B5.3 and B5.4 are decision rules applied as written (B5.3: the point ratio,
  as the power table simulated it; B5.4: its drift rule), their Holm-adjusted p printed beside. S3 kill (2.3): a passing arm whose S3
  point estimate has the opposite sign (or zero) is killed. D6.4's program FDR is printed beside every family verdict, D6.3's
  contamination discount beside S3 numbers (2.11 e).
FIX ROUND 1 (adversarial verifier, after the registered run; 'python3 b5_execution.py fix1'). (1) Bug D-B5-13: the D_nf arms simulated
  the maker-first chase (15-minute reprice) instead of the PREREG's static join-the-touch limit with strict trade-through. Fixed in
  b51_events (static_limit; the chase's fill flags are kept beside as dnfchase_fill_W, reported only). PREREG 2.14: every arm of the
  affected entry (B5.1: policy + 4 D_nf) is rerun and the reruns are registered as counted variant trials (2.9); the original B5.1 rows get
  an 'archived' line (superseded). The policy arm's code path is unchanged and its numbers are checked equal to the registered run. B5.2-B5.6
  are not rerun (their code paths and inputs are unchanged); their numbers are carried from out/B5/B5.json. No second vault_open: the rerun
  reads the same batch's S3 events, already counted. (2) D-B5-14: H6's (c) column relabelled as one extra minute of latency; survival
  judged on (b) (report only, no rerun). (3) D-B5-15: B5.2's walk-forward fit scores cover 2024-11-01..2025-06-30 (report only).
"""
import os, sys
os.environ.setdefault('OMP_NUM_THREADS', '1'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1'); os.environ.setdefault('MKL_NUM_THREADS', '1')
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import json, time, pickle, math, warnings
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as swv
from scipy import stats as sst
import lib
import lib_stats as LS

OUTD = os.path.join(lib.OUT, 'B5')
T = lib.T
SEEDS = {e: lib.seed_of(n) for e, n in (('B5.1', 51), ('B5.2', 52), ('B5.3', 53), ('B5.4', 54), ('B5.5', 55), ('B5.6', 56))}
NB = 5000
BP = 1e4
HS0 = .00022                 # 2.2 bp half-spread where no CEX.IO quote exists (2.6, V0.04)
COLLAR = 10e-4               # +-10 bp collar around the composite
TICK = .1                    # CEX.IO BTC-USD tick (USD)
GRID0, GRID1 = T('2015-12-01'), T('2026-12-10')
EV0, FIT0 = T('2016-01-01'), T('2024-09-30')
HELD0, HELD_END = T('2025-07-01'), T('2025-12-08')
S3_0, S3_END = T('2025-12-09'), T('2026-12-08')
SLICE0 = T('2026-11-21')
DAY_END = pd.Timedelta(hours=23, minutes=59)
HZ = (5, 15, 60, 240)        # B5.2 horizons (minutes)
TGRID = np.arange(5, 241, 5)  # IBS grid
DELTAS = ('join', 'in1', 'm2', 'm5', 'm10')
DNF_W = (5, 15, 60, 240)
DRIFT_H = (5, 15, 60, 240, 720, 1440)
ENTRY_NAME = {'B5.1': 'execution_small-H1', 'B5.2': 'execution_small-H2', 'B5.3': 'execution_small-H3', 'B5.4': 'microstructure_orderflow-H4',
              'B5.5': 'microstructure_orderflow-H6', 'B5.6': 'venue_counterparty_risk-H2'}
ARMS = [('B5.1-policy', 'B5.1', 'execution_small-H1'), ('B5.1-Dnf-W5', 'B5.1', 'execution_small-H9V (merged)'),
        ('B5.1-Dnf-W15', 'B5.1', 'execution_small-H9V (merged)'), ('B5.1-Dnf-W60', 'B5.1', 'execution_small-H9V (merged)'),
        ('B5.1-Dnf-W240', 'B5.1', 'execution_small-H9V (merged)'), ('B5.2', 'B5.2', 'execution_small-H2'), ('B5.3', 'B5.3', 'execution_small-H3'),
        ('B5.4', 'B5.4', 'microstructure_orderflow-H4'), ('B5.5-AR', 'B5.5', 'microstructure_orderflow-H6'), ('B5.5-CS', 'B5.5', 'microstructure_orderflow-H6'),
        ('B5.6-guard', 'B5.6', 'venue_counterparty_risk-H2'), ('B5.6-basis_window', 'B5.6', 'venue_counterparty_risk-H2')]
BENCH_FILE = os.path.join(lib.CACHE, 'bench_V7ns_85_cex0_2014-01-01.pkl')
FINALISTS = [dict(id=167, kind='mrf', rule=dict(kind='mrf', N=60, x=.04, y=.01, T=240), label='crash-buy -4% in 60 min, +1% or 240 min'),
             dict(id=190, kind='mrf', rule=dict(kind='mrf', N=240, x=.04, y=.01, T=240), label='crash-buy -4% in 240 min, +1% or 240 min'),
             dict(id=267, kind='lad', rule=dict(kind='lad', anchor='ema1440', g=.02, K=5, tmax=0), label='ladder EMA-1440, g 2%, K 5, no stop'),
             dict(id=243, kind='lad', rule=dict(kind='lad', anchor='ema60', g=.02, K=5, tmax=0), label='ladder EMA-60, g 2%, K 5, no stop'),
             dict(id=239, kind='lad', rule=dict(kind='lad', anchor='ema60', g=.01, K=5, tmax=0), label='ladder EMA-60, g 1%, K 5, no stop')]

def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)

# =====================================================================================================================================
# 1. data
# =====================================================================================================================================
class DS:
    """all minute arrays on one complete UTC-minute grid (index 0 = grid start), the daily frames and the events"""
    pass

def em_of(ts): return int(pd.Timestamp(ts).value // 60_000_000_000)

def ns(idx): return pd.DatetimeIndex(idx).as_unit('ns').asi8

def build_ds(bs, bn, cq, dclose, events, binance_daily=None):
    """bs: Bitstamp minutes (open, high, low, close, flag) on a complete grid; bn: Binance close (Series, any index); cq: CEX.IO bid/ask
    OHLC frame (bid_o .. ask_c); dclose: engine daily close (Series by day); events: DataFrame from events_frame()"""
    D = DS(); idx = bs.index; D.index = idx; D.n = len(idx); D.em0 = em_of(idx[0])
    if not (np.diff(ns(idx)) == 60_000_000_000).all(): raise RuntimeError('the Bitstamp grid is not complete')
    D.o = bs.open.values.astype(float); D.h = bs.high.values.astype(float); D.l = bs.low.values.astype(float); D.c = bs.close.values.astype(float)
    D.flag = bs.flag.values.astype(int)
    D.lm = np.where(D.flag == 1, np.inf, D.l); D.hm = np.where(D.flag == 1, -np.inf, D.h)        # flag-1 minutes never trade through
    q = cq.reindex(idx)
    for k in ('bid_o', 'bid_h', 'bid_l', 'bid_c', 'ask_o', 'ask_h', 'ask_l', 'ask_c'): setattr(D, k, q[k].values.astype(float))
    D.hasq = np.isfinite(D.bid_c) & np.isfinite(D.ask_c)
    D.mid_c = (D.bid_c + D.ask_c) / 2; D.mid_o = (D.bid_o + D.ask_o) / 2
    bnc = bn.reindex(idx).values.astype(float)
    ratio = pd.Series(bnc / D.c).shift(1).rolling(60, min_periods=30).median().values
    D.bn_adj = bnc / ratio
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', RuntimeWarning)
        D.ref = np.nanmedian(np.c_[D.c, D.bn_adj, D.mid_c], axis=1)
    D.gap = D.mid_c / D.ref - 1
    # stale: bid and ask unchanged inside the minute and versus the previous close (venue_counterparty_risk Q3)
    unch = (D.bid_h == D.bid_l) & (D.ask_h == D.ask_l) & (D.bid_c == np.r_[np.nan, D.bid_c[:-1]]) & (D.ask_c == np.r_[np.nan, D.ask_c[:-1]])
    run = np.zeros(D.n, np.int64); r_ = 0
    for t in range(D.n):
        r_ = r_ + 1 if unch[t] else 0; run[t] = r_
    D.stale_run = run
    D.absgap_med60 = pd.Series(np.abs(D.gap)).rolling(60, min_periods=30).median().values
    r = np.r_[0., np.diff(np.log(D.c))]; cs = np.cumsum(r ** 2)
    rv = np.full(D.n, np.nan); rv[61:] = np.sqrt(np.maximum(cs[60:-1] - cs[:-61], 0.))    # rv[i] = sqrt(sum of r^2 over minutes i-60..i-1)
    D.rv1h = rv
    D.dclose = dclose.astype(float)
    D.events = events
    D.binance_daily = binance_daily
    return D

def idx_of(D, ts): return em_of(ts) - D.em0

def events_frame(days):
    """target-change days of the frozen engine's V7ns run (days frame of batch L's benchmark), 2016-01-01..2026-12-08"""
    t = pd.to_numeric(days['target'], errors='coerce').ffill(); d = t.diff()
    ch = d[(d.abs() > 1e-9) & (d.index >= EV0) & (d.index <= S3_END)]
    E = pd.DataFrame(dict(day=ch.index, side=np.where(ch.values > 0, 1, -1), dtarget=np.abs(ch.values), reason=days.loc[ch.index, 'reason'].values))
    E['time'] = E.day + pd.Timedelta(minutes=5)
    E['win'] = np.where(E.day < HELD0, 'fit', np.where(E.day <= HELD_END, 'held', 'S3'))
    E['traded85'] = E.reason != 4
    v4 = (E.day >= T('2022-01-01')) & (E.day <= T('2026-11-21'))
    E['v004'] = v4; E['v004_seen'] = False
    E.loc[E.index[v4][:39], 'v004_seen'] = True
    return E.reset_index(drop=True)

def load_real():
    """the real inputs (read-only store, frozen engine closes, batch L's benchmark days frame)"""
    want = None
    for ln in open(os.path.join(lib.OUT, 'bench.sha256')):
        h, p = ln.split(None, 1)
        if p.strip().endswith(os.path.basename(BENCH_FILE)): want = h
    have = lib.sha256_file(BENCH_FILE)
    if want != have: raise RuntimeError('benchmark pickle hash differs from out/bench.sha256')
    days = pickle.load(open(BENCH_FILE, 'rb'))['days']
    E = events_frame(days)
    log('events', len(E), dict(E.win.value_counts()))
    bs = lib.minutes(GRID0, GRID1)[['open', 'high', 'low', 'close', 'flag']]
    bn = lib.binance_minutes(GRID0, GRID1).close
    b = lib._alt_frame('cex_bid', FIT0, GRID1); a = lib._alt_frame('cex_ask', FIT0, GRID1)
    cq = pd.concat([b[['open', 'high', 'low', 'close']].add_prefix('bid_').rename(columns=lambda s: s.replace('open', 'o').replace('high', 'h').replace('low', 'l').replace('close', 'c')),
                    a[['open', 'high', 'low', 'close']].add_prefix('ask_').rename(columns=lambda s: s.replace('open', 'o').replace('high', 'h').replace('low', 'l').replace('close', 'c'))], axis=1)
    cq = cq[~cq.index.duplicated(keep='last')].sort_index()
    dclose = lib.daily_close('engine', day1='2026-12-08')
    bnm = lib.binance_minutes(T('2024-09-01'), GRID1)
    bday = bnm.groupby(bnm.index.floor('D')).agg(high=('high', 'max'), low=('low', 'min'), close=('close', 'last'), n=('close', 'size'))
    D = build_ds(bs, bn, cq, dclose, E, binance_daily=bday)
    D.source = 'real'
    return D

# =====================================================================================================================================
# 2. small statistics helpers (day-block bootstrap on per-unit values; validated against lib_stats.cluster_boot in the run)
# =====================================================================================================================================
def day_groups(days):
    d = pd.DatetimeIndex(days).floor('D'); u, inv = np.unique(d.asi8, return_inverse=True)
    return inv, len(u)

def dayboot_draws(values_by_unit, days, stat, B=NB, seed=0):
    """resample whole days with replacement; stat(index array) -> value; returns the array of B draws"""
    inv, nd = day_groups(days); members = [np.flatnonzero(inv == g) for g in range(nd)]
    rng = np.random.default_rng(seed); out = np.empty(B)
    for b in range(B):
        pick = rng.integers(0, nd, nd); ix = np.concatenate([members[g] for g in pick]) if nd else np.array([], int)
        out[b] = stat(ix)
    return out

def mean_boot(x, days, B=NB, seed=0):
    x = np.asarray(x, float); ok = np.isfinite(x); x = x[ok]; dd = pd.DatetimeIndex(days)[ok]
    if len(x) == 0: return dict(n=0, mean=np.nan)
    if len(x) == 1: return dict(n=1, mean=float(x[0]), median=float(x[0]), ci90=(np.nan, np.nan), ci95=(np.nan, np.nan), se=np.nan, draws=None)
    # per-day sums and counts: a resample of days -> mean = sum / count (fast)
    inv, nd = day_groups(dd); s = np.bincount(inv, weights=x, minlength=nd); c = np.bincount(inv, minlength=nd).astype(float)
    rng = np.random.default_rng(seed); P = rng.integers(0, nd, size=(B, nd))
    draws = s[P].sum(1) / c[P].sum(1)
    return dict(n=int(len(x)), mean=float(x.mean()), median=float(np.median(x)), se=float(draws.std(ddof=1)),
                ci90=(float(np.percentile(draws, 5)), float(np.percentile(draws, 95))), ci95=(float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))), draws=draws)

def p_upper(est, draws, h0):
    """one-sided centred bootstrap p of H0: theta <= h0 (alternative theta > h0)"""
    if draws is None or not np.isfinite(est): return np.nan
    return float(np.mean((draws - est) >= (est - h0)))

def p_lower(est, draws, h0):
    """one-sided centred bootstrap p of H0: theta >= h0 (alternative theta < h0)"""
    if draws is None or not np.isfinite(est): return np.nan
    return float(np.mean((draws - est) <= (est - h0)))

def clean(o):
    """JSON-safe copy (drops bootstrap draw arrays)"""
    if isinstance(o, dict): return {str(k): clean(v) for k, v in o.items() if k != 'draws'}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, (np.floating, float)): return None if not np.isfinite(o) else float(o)
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.bool_,)): return bool(o)
    if isinstance(o, pd.Timestamp): return str(o)
    if isinstance(o, np.ndarray): return clean(o.tolist())
    return o

# =====================================================================================================================================
# 3. B5.1 execution simulations
# =====================================================================================================================================
def chase(side, o, h, l, c, wait_min, hs, rule='R1', p_acc=1.):
    """execlearn.simulate's maker-first chase (join the touch, reprice to the previous close every 15 minutes, fallback at once at the
    close of the last minute), with fill rules R1 (strict trade-through), R2 (through by >= 5 bp), R3 (strict x P per through-minute,
    exact expectation). Returns expected cost (bp), fill probability, the fill and fallback legs, expected minutes and the fallback cost."""
    p0 = float(o[0]); n = len(c); end = int(min(n - 1, wait_min)); lim = p0 * (1 - side * hs)
    surv = 1.; ef = 0.; em_ = 0.
    for i in range(1, end + 1):
        if (i - 1) % 15 == 0 and i > 1: lim = float(c[i - 1]) * (1 - side * hs)
        if rule == 'R2': thr = (l[i] <= lim * (1 - 5e-4)) if side > 0 else (h[i] >= lim * (1 + 5e-4))
        else: thr = (l[i] < lim) if side > 0 else (h[i] > lim)
        if thr:
            pf = surv * (p_acc if rule == 'R3' else 1.)
            ef += pf * side * (lim / p0 - 1) * BP; em_ += pf * i; surv -= pf
            if surv <= 1e-15: surv = 0.; break
    fb = side * (float(c[end]) * (1 + side * hs) / p0 - 1) * BP
    pfill = 1. - surv
    return dict(cost=ef + surv * fb, p_fill=pfill, cost_fill=(ef / pfill if pfill > 0 else np.nan), cost_nf=fb, minutes=em_ + surv * end, fallback=fb, fill_part=ef)

def static_limit(side, o, h, l, wait_min, hs):
    """the D_nf limit of PREREG B5.1 (execution_small-H9V): join the touch at the decision (Bitstamp open -+ the event's half-spread, the
    chase's first post), never repriced, strict trade-through (low < limit for a buy, high > limit for a sell; the caller passes the
    flag-masked lows / highs, so flag-1 minutes never trade through), minutes 1..wait_min. Returns (filled, minute of the fill or None).
    Fix round 1 (D-B5-13): the registered run used chase() here."""
    lim = float(o[0]) * (1 - side * hs); end = int(min(len(o) - 1, wait_min))
    for i in range(1, end + 1):
        if (side > 0 and l[i] < lim) or (side < 0 and h[i] > lim): return True, i
    return False, None

def chase_cex(D, i, side, wait_min):
    """the chase on CEX.IO quotes (lower print bound): post at the bid (ask) open of the decision minute, reprice to the previous minute's
    close bid (ask) every 15 minutes, filled when the ask low < the posted buy price (bid high > the posted sell price), fallback at the
    ask (bid) close of the last minute"""
    p0 = D.o[i]; P = D.bid_o[i] if side > 0 else D.ask_o[i]
    for k in range(1, wait_min + 1):
        if (k - 1) % 15 == 0 and k > 1: P = D.bid_c[i + k - 1] if side > 0 else D.ask_c[i + k - 1]
        if (side > 0 and D.ask_l[i + k] < P) or (side < 0 and D.bid_h[i + k] > P):
            return dict(cost=side * (P / p0 - 1) * BP, p_fill=1., minutes=k, fallback=side * (((D.ask_c if side > 0 else D.bid_c)[i + wait_min]) / p0 - 1) * BP)
    fb = side * (((D.ask_c if side > 0 else D.bid_c)[i + wait_min]) / p0 - 1) * BP
    return dict(cost=fb, p_fill=0., minutes=wait_min, fallback=fb)

def immediate_bs(D, i, side, hs, cap=240):
    """collared IOC at the Bitstamp-based touch (open +- hs) vs the composite of the previous minute +- 10 bp, re-sent each minute"""
    p0 = D.o[i]
    for k in range(0, cap + 1):
        tch = D.o[i + k] * (1 + side * hs); r = D.ref[i + k - 1]
        if not np.isfinite(r) or (side > 0 and tch <= r * (1 + COLLAR)) or (side < 0 and tch >= r * (1 - COLLAR)):
            return dict(cost=side * (tch / p0 - 1) * BP, minutes=k, collar_bound=k > 0)
    px = D.c[i + cap] * (1 + side * hs)
    return dict(cost=side * (px / p0 - 1) * BP, minutes=cap, collar_bound=True)

def immediate_cex(D, i, side, cap=240, collar=COLLAR, ref_px=None):
    """collared IOC at the CEX.IO touch (ask open for a buy, bid open for a sell) vs the composite +- collar, re-sent each minute;
    cost vs ref_px (default the Bitstamp open of the decision minute)"""
    p0 = D.o[i] if ref_px is None else ref_px
    for k in range(0, cap + 1):
        tch = D.ask_o[i + k] if side > 0 else D.bid_o[i + k]; r = D.ref[i + k - 1]
        if not np.isfinite(tch): continue
        if (side > 0 and tch <= r * (1 + collar)) or (side < 0 and tch >= r * (1 - collar)):
            return dict(cost=side * (tch / p0 - 1) * BP, minutes=k, collar_bound=k > 0)
    px = D.ask_c[i + cap] if side > 0 else D.bid_c[i + cap]
    return dict(cost=side * (px / p0 - 1) * BP, minutes=cap, collar_bound=True)

def event_half_spread(D, i):
    if D.hasq[i] and np.isfinite(D.bid_o[i]) and np.isfinite(D.ask_o[i]) and D.ask_o[i] > 0:
        m = (D.bid_o[i] + D.ask_o[i]) / 2; return float((D.ask_o[i] - D.bid_o[i]) / 2 / m), True
    return HS0, False

def trend_dummy(D, day):
    c = D.dclose; c = c[c.index < day]
    if len(c) < 280: return np.nan
    lr = np.log(c).diff().iloc[-365:]
    if lr.notna().sum() < 255: return np.nan
    sig = float(lr.std()); mv = abs(math.log(c.iloc[-1] / c.iloc[-21]))
    return float(mv >= sig * math.sqrt(20))

def b51_events(D, XL):
    """per-event simulations of B5.1 (all windows) and the validation of the chase copy against execlearn.simulate"""
    rows = []; val_max = 0.; val_n = 0
    for e in D.events.itertuples():
        i = idx_of(D, e.time)
        if i < 70 or i + 1442 >= D.n: continue
        side = int(e.side); hs, q = event_half_spread(D, i)
        o, h, l, c = D.o[i:i + 4322], D.hm[i:i + 4322], D.lm[i:i + 4322], D.c[i:i + 4322]
        r = dict(day=e.day, side=side, dtarget=e.dtarget, win=e.win, v004=e.v004, v004_seen=e.v004_seen, traded85=e.traded85, hs_bp=hs * BP, quote=q, i=i)
        im = immediate_bs(D, i, side, hs); r['imm'] = im['cost']; r['imm_min'] = im['minutes']; r['imm_collar'] = im['collar_bound']
        for w, nm in ((240, 'h4'), (60, 'h1')):
            lit = XL.simulate(side, o, h, l, c, wait_h=w / 60, maker=0., taker=0., half_spread=hs)
            for rule in ('R1', 'R2', 'R3'):
                s = chase(side, o, h, l, c, w, hs, rule, .25)
                if rule == 'R1':
                    val_max = max(val_max, abs(s['cost'] - lit['cost_bp'])); val_n += 1
                for k_ in ('cost', 'p_fill', 'cost_fill', 'cost_nf', 'minutes', 'fallback', 'fill_part'): r[f'{nm}_{rule}_{k_}'] = s[k_]
            r[f'{nm}_lit'] = lit['cost_bp']; r[f'{nm}_lit_how'] = lit['how']
        # lower print bound on CEX.IO quotes (events from 2024-10-01 with quotes over the whole window)
        if e.day >= T('2024-10-01') and D.hasq[i:i + 242].all():
            ic = immediate_cex(D, i, side); r['imm_lpb'] = ic['cost']; r['imm_lpb_collar'] = ic['collar_bound']; r['imm_lpb_min'] = ic['minutes']
            for w, nm in ((240, 'h4'), (60, 'h1')):
                s = chase_cex(D, i, side, w); r[f'{nm}_lpb_cost'] = s['cost']; r[f'{nm}_lpb_p_fill'] = s['p_fill']; r[f'{nm}_lpb_fallback'] = s['fallback']; r[f'{nm}_lpb_minutes'] = s['minutes']
        # D_nf: the static join-the-touch limit under strict trade-through (PREREG B5.1; fix round 1, D-B5-13); non-fill drift.
        # The registered run used the 15-minute repricing chase here: its fill flags are kept beside (reported only, never decide).
        for W in DNF_W:
            filled, kf = static_limit(side, o, h, l, W, hs)
            r[f'dnf_fill_{W}'] = bool(filled); r[f'dnf_fillmin_{W}'] = kf if filled else np.nan
            r[f'dnf_{W}'] = np.nan if filled else side * (c[W] / o[0] - 1) * BP
            r[f'dnfchase_fill_{W}'] = chase(side, o, h, l, c, W, hs, 'R1')['p_fill'] > 0
        r['x_logspread'] = math.log(2 * hs * BP); r['x_rv1h'] = D.rv1h[i]; r['x_trend'] = trend_dummy(D, e.day)
        # V0.04 timing (descriptive): the same event at D + 1 day + 5 min, R1 h4 vs immediate at 0/0
        j = idx_of(D, e.time + pd.Timedelta(days=1))
        if j + 300 < D.n:
            hs2, _ = event_half_spread(D, j)
            r['v004t_h4'] = chase(side, D.o[j:j + 300], D.hm[j:j + 300], D.lm[j:j + 300], D.c[j:j + 300], 240, hs2, 'R1')['cost']
            r['v004t_imm'] = immediate_bs(D, j, side, hs2)['cost']
        rows.append(r)
    return pd.DataFrame(rows), dict(max_abs_diff_bp=val_max, n=val_n)

def apply_haircut(R, H):
    """order-level thinning of every maker leg: realized fill probability = H x simulated; the rest at the fallback"""
    out = R.copy()
    for nm in ('h4', 'h1'):
        for rule in ('R1', 'R2', 'R3'):
            pf = R[f'{nm}_{rule}_p_fill'].values; fp = R[f'{nm}_{rule}_fill_part'].values; fb = R[f'{nm}_{rule}_fallback'].values
            out[f'{nm}_{rule}_cost'] = H * fp + (1 - H * pf) * fb; out[f'{nm}_{rule}_p_fill'] = H * pf
        if f'{nm}_lpb_cost' in R:
            pf = R[f'{nm}_lpb_p_fill'].values; fb = R[f'{nm}_lpb_fallback'].values; cst = R[f'{nm}_lpb_cost'].values
            fp = np.where(pf > 0, cst, 0.)
            out[f'{nm}_lpb_cost'] = np.where(np.isfinite(cst), H * fp + (1 - H * pf) * fb, np.nan); out[f'{nm}_lpb_p_fill'] = H * pf
    return out

def policy_stats(R, sel, rule, seed, haircut=None):
    """immediate - h4 (and h1) under one fill rule on the selected events: means, legs, CIs, non-inferiority p, g*, tracking error"""
    X = R[sel]
    if rule == 'LPB':
        X = X[X['imm_lpb'].notna()] if 'imm_lpb' in X else X.iloc[:0]
        imm = X['imm_lpb'].values if len(X) else np.array([]); h4 = X['h4_lpb_cost'].values if len(X) else np.array([]); h1 = X['h1_lpb_cost'].values if len(X) else np.array([])
        pf4 = X['h4_lpb_p_fill'].values if len(X) else np.array([])
    else:
        imm = X['imm'].values; h4 = X[f'h4_{rule}_cost'].values; h1 = X[f'h1_{rule}_cost'].values; pf4 = X[f'h4_{rule}_p_fill'].values
    days = X['day'].values; n = len(imm)
    out = dict(rule=rule, n=int(n))
    if n == 0: return out
    d = imm - h4
    mb = mean_boot(d, days, seed=seed)
    out.update(mean_imm=float(imm.mean()), mean_h4=float(h4.mean()), mean_h1=float(h1.mean()), diff=mb, diff_h1=mean_boot(imm - h1, days, seed=seed + 1))
    out['p_ni'] = p_lower(mb['mean'], mb.get('draws'), 1.)          # H0: mean(imm - h4) >= +1 bp
    out['p_le0'] = p_lower(mb['mean'], mb.get('draws'), 0.)
    out['p_fill_h4'] = float(pf4.mean())
    if rule != 'LPB':
        cf = X[f'h4_{rule}_cost_fill'].values; cn = X[f'h4_{rule}_cost_nf'].values
        out['leg_fill_mean'] = float(np.nansum(np.where(pf4 > 0, X[f'h4_{rule}_fill_part'].values, 0.)) / max(pf4.sum(), 1e-12))
        out['leg_nf_mean'] = float(np.sum((1 - pf4) * cn) / (1 - pf4).sum()) if (1 - pf4).sum() > 1e-6 else np.nan
        out['leg_fill_contrib'] = float(np.nansum(X[f'h4_{rule}_fill_part'].values) / n); out['leg_nf_contrib'] = float(np.sum((1 - pf4) * cn) / n)
        out['h4_minutes'] = float(X[f'h4_{rule}_minutes'].mean())
    # g* = -mean(d) / P_fill, with a day-block CI
    pf = out['p_fill_h4']; out['g_star_bp'] = float(-d.mean() / pf) if pf > 0 else np.nan
    if n > 1:
        inv, nd = day_groups(days); s_d = np.bincount(inv, weights=d, minlength=nd); s_p = np.bincount(inv, weights=pf4, minlength=nd)
        rng = np.random.default_rng(seed + 7); P = rng.integers(0, nd, size=(NB, nd)); gd = -s_d[P].sum(1) / np.maximum(s_p[P].sum(1), 1e-12)
        out['g_star_ci90'] = (float(np.percentile(gd, 5)), float(np.percentile(gd, 95)))
    # tracking error vs paper V7ns (zero-cost fill at the decision)
    dt = X['dtarget'].values; yr = pd.DatetimeIndex(days).year
    te = {}
    for nm, v in (('immediate', imm), ('h4', h4), ('h1', h1)):
        a_ = dt * v; g = pd.Series(a_).groupby(yr)
        te[nm] = dict(rms_bp=float(np.sqrt(np.mean(v ** 2))), sd_bp=float(np.std(v, ddof=1)) if n > 1 else np.nan,
                      account_bp_per_year_mean=float(g.sum().mean()), account_te_bp_per_year=float(np.sqrt((pd.Series(a_ ** 2).groupby(yr).sum())).mean()))
    out['tracking'] = te
    return out

def b51_policy(R, seed, haircut=None):
    """the B5.1 policy arm on its windows; with haircut (H_join) the maker legs are thinned and the haircut version decides"""
    Rh = apply_haircut(R, haircut) if haircut is not None else R
    res = {}
    for tag, RR in (('raw', R), ('haircut', Rh)) if haircut is not None else (('raw', R),):
        w = {}
        for wn, sel in (('fit', RR.win == 'fit'), ('held', RR.win == 'held'), ('S3', RR.win == 'S3'), ('slice', RR.day >= SLICE0),
                        ('fit_unseen', (RR.win == 'fit') & ~RR.v004_seen), ('fit_traded85', (RR.win == 'fit') & RR.traded85),
                        ('held_traded85', (RR.win == 'held') & RR.traded85), ('v004_all66', RR.v004), ('v004_unseen27', RR.v004 & ~RR.v004_seen)):
            w[wn] = {rule: policy_stats(RR, sel.values, rule, seed + 11 * k) for k, rule in enumerate(('R1', 'R2', 'R3', 'LPB'))}
        res[tag] = w
    dec = res['haircut' if haircut is not None else 'raw']
    met = {}
    for rule in ('R1', 'R2', 'R3'):
        f = dec['fit'][rule]; h = dec['held'][rule]
        cf = f['n'] > 1 and f['diff']['mean'] <= 0 and f['diff']['ci90'][1] <= 1.
        ch = h['n'] > 0 and h['diff']['mean'] <= 0
        met[rule] = dict(fit_mean=f['diff']['mean'], fit_ci90_upper=f['diff']['ci90'][1], held_mean=h['diff']['mean'] if h['n'] else None, fit_ok=bool(cf), held_ok=bool(ch), met=bool(cf and ch))
    lpb = dec['held']['LPB']
    lpb_ok = bool(lpb['n'] > 0 and lpb['diff']['mean'] <= 0)
    lpb_fit = dec['fit']['LPB']
    n_met = sum(m['met'] for m in met.values())
    ps = sorted(dec['fit'][r]['p_ni'] for r in ('R1', 'R2', 'R3'))
    rule_met = bool(n_met >= 2 and lpb_ok)
    s3 = dec['S3']
    s3_sign = {r: (s3[r]['diff']['mean'] if s3[r]['n'] else None) for r in ('R1', 'R2', 'R3', 'LPB')}
    return dict(windows=res, decided_on='haircut' if haircut is not None else 'raw', per_rule=met, n_rules_met=int(n_met), lpb_held_ok=lpb_ok,
                lpb_held_mean=lpb['diff']['mean'] if lpb['n'] else None, lpb_fit_mean=lpb_fit['diff']['mean'] if lpb_fit['n'] else None,
                rule_met=rule_met, p_family=float(ps[1]), s3_means=s3_sign,
                g_star={wn: {r: dec[wn][r].get('g_star_bp') for r in ('R1', 'R2', 'R3', 'LPB')} for wn in ('fit', 'held', 'S3')})

def b51_dnf(R, keyW, seed):
    """the four D_nf arms: OLS on the non-fill events before 2025-07-01 (wf_ols, one refit at 2025-07-01), MAE vs the constant held out"""
    out = {}
    origins = pd.DatetimeIndex(R.day)
    for W in DNF_W:
        y = R[f'dnf_{W}'].values.astype(float)
        X = np.c_[R.x_logspread.values, np.log(np.maximum(R.x_rv1h.values.astype(float), 1e-7)), R.x_trend.values.astype(float)]
        fitm = (R.win == 'fit').values & np.isfinite(y) & np.all(np.isfinite(X), 1)
        heldm = (R.win == 'held').values & np.isfinite(y) & np.all(np.isfinite(X), 1)
        s3m = (R.win == 'S3').values & np.isfinite(y) & np.all(np.isfinite(X), 1)
        o = dict(W=W, n_fit_nonfill=int(fitm.sum()), n_held_nonfill=int(heldm.sum()), n_s3_nonfill=int(s3m.sum()),
                 nonfill_share_fit=float(np.mean(~R.loc[R.win == 'fit', f'dnf_fill_{W}'].values.astype(bool))) if (R.win == 'fit').any() else None,
                 nonfill_share_held=float(np.mean(~R.loc[R.win == 'held', f'dnf_fill_{W}'].values.astype(bool))) if (R.win == 'held').any() else None,
                 limit='static join-the-touch, strict trade-through, no reprice (PREREG B5.1; fix round 1, D-B5-13)')
        if f'dnfchase_fill_{W}' in R:      # the registered run's (superseded) chase policy, same counting rule (finite regressors); reported only
            nf_c = ~R[f'dnfchase_fill_{W}'].values.astype(bool); okx = np.all(np.isfinite(X), 1)
            o['chase_sensitivity'] = dict(policy='maker-first chase, 15-minute reprice (the registered run; superseded)',
                                          **{f'n_{w_.lower()}_nonfill': int(((R.win == w_).values & nf_c & okx).sum()) for w_ in ('fit', 'held', 'S3')})
        if fitm.sum() < 5 or heldm.sum() < 2:
            o.update(testable=False, why=f'non-fill events: {int(fitm.sum())} before 2025-07-01 (need >= 5), {int(heldm.sum())} held out (need >= 2)', p=np.nan)
            out[W] = o; continue
        yy = np.where(fitm | heldm | s3m, y, np.nan)
        pred, _ = LS.wf_ols(origins, X, yy, 1, [HELD0], key=keyW[W])
        const = float(y[fitm].mean())
        ec = np.abs(y - const); emod = np.abs(y - pred)
        def score(m):
            if m.sum() == 0: return None
            mae_c = float(ec[m].mean()); mae_m = float(emod[m].mean())
            d_ = ec[m] - emod[m]; mb = mean_boot(d_, R.day.values[m], seed=seed + W)
            tt = d_.mean() / (d_.std(ddof=1) / np.sqrt(len(d_))) if len(d_) > 1 and d_.std(ddof=1) > 0 else np.nan
            return dict(n=int(m.sum()), mae_const=mae_c, mae_model=mae_m, reduction=1 - mae_m / mae_c if mae_c > 0 else np.nan,
                        p_boot=p_upper(mb['mean'], mb.get('draws'), 0.) if mb.get('draws') is not None else np.nan,
                        p_t=float(1 - sst.t.cdf(tt, len(d_) - 1)) if np.isfinite(tt) else np.nan, t=float(tt) if np.isfinite(tt) else np.nan)
        hs_ = score(heldm)
        if not np.isfinite(pred[heldm]).all():
            o.update(testable=False, why='the OLS could not be fitted (wf_ols returned no prediction)', p=np.nan); out[W] = o; continue
        # coefficients of the one fit (for the record)
        A_ = np.c_[np.ones(fitm.sum()), X[fitm]]; coef = np.linalg.lstsq(A_, y[fitm], rcond=None)[0]
        o.update(testable=True, const=const, coef=dict(zip(['intercept', 'log_spread', 'log_rv1h', 'trend'], coef.tolist())), held=hs_, S3=score(s3m),
                 fit_insample=score(fitm), p=hs_['p_boot'] if hs_ else np.nan)
        out[W] = o
    return out

# =====================================================================================================================================
# 4. B5.2 / B5.3 synthetic orders
# =====================================================================================================================================
def order_prices(bid, ask, side, dl):
    """the synthetic limit price for side and delta, on the 0.1 tick (rounded away from the touch)"""
    if dl == 'join': return bid if side > 0 else ask
    if dl == 'in1':
        wide = (ask - bid) >= 2 * TICK - 1e-9
        return np.where(wide, bid + TICK, bid) if side > 0 else np.where(wide, ask - TICK, ask)
    k = dict(m2=2e-4, m5=5e-4, m10=10e-4)[dl]
    if side > 0: return np.floor(bid * (1 - k) / TICK + 1e-9) * TICK
    return np.ceil(ask * (1 + k) / TICK - 1e-9) * TICK

def first_hit(arr, start_idx, price, side, horizon=240):
    """first k in 1..horizon with arr[start+k] < price (buy) / > price (sell); 0 if none"""
    W = swv(arr[1:], horizon)[start_idx]            # W[j] = arr[start + 1 .. start + horizon]
    hit = (W < price[:, None]) if side > 0 else (W > price[:, None])
    k = np.argmax(hit, axis=1) + 1; k[~hit.any(1)] = 0
    return k, hit

def build_orders(D):
    """hourly synthetic buy and sell limits at the five deltas, their fill times under CEX.IO quote crossing (b) and Bitstamp
    trade-through (a), covariates and window labels"""
    qi = np.flatnonzero(D.hasq)
    first, last = qi[0], qi[-1]
    cand = np.arange(first, last - 240); cand = cand[((D.em0 + cand) % 60 == 0) & D.hasq[cand]]
    cq_ = np.r_[0, np.cumsum(D.hasq.astype(np.int64))]
    taus = cand[(cq_[cand + 241] - cq_[cand + 1]) == 240].astype(np.int64)
    rows = []
    for side in (1, -1):
        for dl in DELTAS:
            bid = D.bid_o[taus]; ask = D.ask_o[taus]
            P = np.asarray(order_prices(bid, ask, side, dl), float)
            kb, _ = first_hit(D.ask_l if side > 0 else D.bid_h, taus, P, side)
            ka, _ = first_hit(D.lm if side > 0 else D.hm, taus, P, side)
            rows.append(pd.DataFrame(dict(tau=taus, side=side, delta=dl, price=P, tb=kb, ta=ka, bid=bid, ask=ask)))
    O = pd.concat(rows, ignore_index=True)
    O['time'] = D.index[O.tau.values]
    O['day'] = O.time.dt.floor('D')
    O['spread_ticks'] = np.maximum(np.round((O.ask - O.bid) / TICK), 1.)
    O['rv1h'] = D.rv1h[O.tau.values]
    O['hour'] = O.time.dt.hour; O['weekend'] = (O.time.dt.dayofweek >= 5).astype(float)
    close = O.time + pd.Timedelta(minutes=240)
    O['close_time'] = close
    def inwin(a, b): return (O.time >= a) & (close <= b + DAY_END)
    O['win'] = np.select([inwin(FIT0, T('2025-06-30')), inwin(HELD0, HELD_END), inwin(S3_0, T('2026-12-09'))], ['fit', 'held', 'S3'], 'none')
    # markouts (1 hour after the fill minute, composite reference)
    for arm, col in (('b', 'tb'), ('a', 'ta')):
        k = O[col].values; m = k > 0; mk = np.full(len(O), np.nan)
        j = O.tau.values[m] + k[m] + 60; ok = j < D.n
        jj = np.where(ok, j, 0); mk_ = O.side.values[m] * (D.ref[jj] / O.price.values[m] - 1) * BP; mk_[~ok] = np.nan
        mk[m] = mk_; O[f'markout_{arm}'] = mk
    return O

DCODE = {d: i for i, d in enumerate(DELTAS)}
IBINS = np.array([0, 1, 2] + [3] * 3 + [4] * 6 + [5] * 12 + [6] * 24)       # interval j = 1..48 -> bin 0..6

def order_features(O):
    dc = O.delta.map(DCODE).values
    F = np.zeros((len(O), 9))
    for k in range(1, 5): F[:, k - 1] = (dc == k)
    F[:, 4] = np.log(O.spread_ticks.values); F[:, 5] = np.log(np.maximum(O.rv1h.values, 1e-6))
    F[:, 6] = np.sin(2 * np.pi * O.hour.values / 24); F[:, 7] = np.cos(2 * np.pi * O.hour.values / 24); F[:, 8] = O.weekend.values
    return F

def person_period(F, tb):
    """rows (order features + interval-bin dummies) and labels for the discrete-time hazard; tb = fill minute (0 = none by 240)"""
    J = np.where(tb > 0, np.ceil(tb / 5).astype(int), 48)
    ev = tb > 0
    rep = np.repeat(np.arange(len(F)), J)
    j = np.concatenate([np.arange(1, n + 1) for n in J]) if len(J) else np.array([], int)
    y = np.zeros(len(rep)); last = np.cumsum(J) - 1; y[last[ev]] = 1.
    B = np.zeros((len(rep), 6)); b = IBINS[j - 1]
    for k in range(1, 7): B[:, k - 1] = (b == k)
    return np.c_[F[rep], B], y

def hazard_predict(model, mu, sd, F):
    """P(fill <= t) on the 48-interval grid for each order"""
    n = len(F); X = np.repeat(F, 48, axis=0); B = np.zeros((n * 48, 6)); b = np.tile(IBINS, n)
    for k in range(1, 7): B[:, k - 1] = (b == k)
    Z = np.c_[X, B]; Z[:, [4, 5]] = (Z[:, [4, 5]] - mu) / sd
    h = model.predict_proba(Z)[:, 1].reshape(n, 48)
    return 1 - np.cumprod(1 - h, axis=1)

def fit_hazard(F, tb):
    from sklearn.linear_model import LogisticRegression
    Xr, y = person_period(F, tb)
    mu = Xr[:, [4, 5]].mean(0); sd = Xr[:, [4, 5]].std(0); sd[sd == 0] = 1.
    Xr[:, [4, 5]] = (Xr[:, [4, 5]] - mu) / sd
    with warnings.catch_warnings(record=True) as wl:
        warnings.simplefilter('always')
        m = LogisticRegression(penalty='l2', C=1.0, solver='lbfgs', max_iter=1000).fit(Xr, y)
    conv = not any('converge' in str(w_.message).lower() for w_ in wl)
    return m, mu, sd, dict(rows=int(len(y)), events=int(y.sum()), converged=bool(conv), n_iter=int(np.max(m.n_iter_)))

def km_curve(times, events, key):
    km = LS.kaplan_meier(times, events, key=key)
    S = np.ones(len(TGRID))
    for j, t in enumerate(TGRID):
        k = km[km.t <= t]; S[j] = float(k.S.iloc[-1]) if len(k) else 1.
    return 1 - S

def _refit_task(args):
    """one walk-forward refit of the hazard and the KM benchmarks (worker process)"""
    r0, r1, key = args
    O = SHARED['O']; F = SHARED['F']
    tr = (O.close_time <= r0).values
    te = ((O.time >= r0) & (O.time < r1)).values
    if tr.sum() == 0 or te.sum() == 0: return r0, None
    m, mu, sd, info = fit_hazard(F[tr], O.tb.values[tr])
    P = hazard_predict(m, mu, sd, F[te])
    KM = np.zeros((te.sum(), len(TGRID))); TT = np.zeros((te.sum(), len(TGRID)))
    dte = O.delta.values[te]
    for dl in DELTAS:
        a = tr & (O.delta.values == dl); b_ = dte == dl
        if a.sum() == 0: continue
        tb = O.tb.values[a]; ta = O.ta.values[a]
        KM[b_] = km_curve(np.where(tb > 0, tb, 240), tb > 0, key); TT[b_] = km_curve(np.where(ta > 0, ta, 240), ta > 0, key)
    return r0, dict(idx=np.flatnonzero(te), P=P, KM=KM, TT=TT, info=info, coef=m.coef_.ravel().tolist(), intercept=float(m.intercept_[0]), mu=mu.tolist(), sd=sd.tolist(), n_train=int(tr.sum()))

SHARED = {}

def b52_walk(O, F, key, workers=2):
    """monthly walk-forward refits 2024-11-01..2025-12-01 and the pre-S3 model at 2025-12-09"""
    import multiprocessing as mp
    refits = list(pd.date_range('2024-11-01', '2025-12-01', freq='MS', tz='UTC'))
    edges = refits + [S3_0]
    tasks = [(a, b, key) for a, b in zip(edges[:-1], edges[1:])] + [(S3_0, T('2026-12-10'), key)]
    SHARED['O'] = O; SHARED['F'] = F
    res = {}
    if workers > 1:
        with mp.get_context('fork').Pool(workers) as pool:
            for r0, v in pool.imap_unordered(_refit_task, tasks): res[r0] = v; log('  refit', r0.date(), 'done', None if v is None else v['info'])
    else:
        for t in tasks:
            r0, v = _refit_task(t); res[r0] = v; log('  refit', r0.date(), 'done', None if v is None else v['info'])
    n = len(O); P = np.full((n, len(TGRID)), np.nan); KM = P.copy(); TT = P.copy()
    fits = {}
    for r0, v in res.items():
        if v is None: continue
        P[v['idx']] = v['P']; KM[v['idx']] = v['KM']; TT[v['idx']] = v['TT']
        fits[str(r0.date())] = dict(info=v['info'], n_train=v['n_train'], coef=v['coef'], intercept=v['intercept'], mu=v['mu'], sd=v['sd'])
    return P, KM, TT, fits

def b52_scores(O, P, KM, TT, sel, key, seed):
    """IBS, Brier at the horizons and calibration slopes on the selected orders (with a day-block CI for the IBS gain)"""
    m = sel & np.isfinite(P).all(1) & np.isfinite(KM).all(1)
    if m.sum() == 0: return dict(n=0)
    tb = O.tb.values[m]; Y = ((tb[:, None] > 0) & (tb[:, None] <= TGRID[None, :])).astype(float)
    e_m = ((Y - P[m]) ** 2).mean(1); e_k = ((Y - KM[m]) ** 2).mean(1); e_t = ((Y - TT[m]) ** 2).mean(1)
    out = dict(n=int(m.sum()), days=int(O.day[m].nunique()), fill_rate_240=float((tb > 0).mean()),
               ibs_model=float(e_m.mean()), ibs_km=float(e_k.mean()), ibs_tradethrough=float(e_t.mean()))
    out['gain'] = 1 - out['ibs_model'] / out['ibs_km']; out['gain_tradethrough_vs_km'] = 1 - out['ibs_tradethrough'] / out['ibs_km']
    inv, nd = day_groups(O.day.values[m]); sm = np.bincount(inv, weights=e_m, minlength=nd); sk = np.bincount(inv, weights=e_k, minlength=nd)
    rng = np.random.default_rng(seed); Pp = rng.integers(0, nd, size=(NB, nd)); g = 1 - sm[Pp].sum(1) / sk[Pp].sum(1)
    out['gain_ci95'] = (float(np.percentile(g, 2.5)), float(np.percentile(g, 97.5)))
    hz = {}
    for h in HZ:
        j = int(np.flatnonzero(TGRID == h)[0]); y = Y[:, j]; p = np.clip(P[m][:, j], 1e-6, 1 - 1e-6)
        r = dict(events=int(y.sum()), brier_model=float(((y - P[m][:, j]) ** 2).mean()), brier_km=float(((y - KM[m][:, j]) ** 2).mean()), mean_p=float(p.mean()), obs=float(y.mean()))
        if 0 < y.sum() < len(y):
            try:
                cs = LS.calib_slope(p, y, key=key); r.update(slope=cs['slope'], slope_ci90=cs['ci90'], intercept=cs['intercept'], obs_pred=cs['obs_pred'])
            except Exception as ex: r.update(slope=np.nan, why=str(ex)[:80])
        else: r.update(slope=np.nan, why='no variation in the outcome')
        hz[h] = r
    out['horizons'] = hz
    out['slopes_ok'] = bool(all(np.isfinite(hz[h].get('slope', np.nan)) and .8 <= hz[h]['slope'] <= 1.2 for h in HZ))
    out['per_delta'] = {dl: dict(n=int((O.delta.values[m] == dl).sum()), fill_rate=float((tb[O.delta.values[m] == dl] > 0).mean()) if (O.delta.values[m] == dl).any() else None,
                                 ibs_model=float(e_m[O.delta.values[m] == dl].mean()) if (O.delta.values[m] == dl).any() else None,
                                 ibs_km=float(e_k[O.delta.values[m] == dl].mean()) if (O.delta.values[m] == dl).any() else None) for dl in DELTAS}
    return out

def b53_ratio(O, sel, seed):
    """fill-rate ratios (a)/(b) pooled and per delta, day-block CI, one-sided p of ratio <= 2 (log scale); markouts given a fill"""
    X = O[sel]
    if len(X) == 0: return dict(n=0)
    def one(Z, sd):
        fa = (Z.ta.values > 0).astype(float); fb = (Z.tb.values > 0).astype(float)
        inv, nd = day_groups(Z.day.values); sa = np.bincount(inv, weights=fa, minlength=nd); sb = np.bincount(inv, weights=fb, minlength=nd)
        r = fa.sum() / fb.sum() if fb.sum() > 0 else np.nan
        rng = np.random.default_rng(sd); P = rng.integers(0, nd, size=(NB, nd)); rb = sa[P].sum(1) / np.maximum(sb[P].sum(1), 1e-12)
        lr = np.log(np.maximum(rb, 1e-12)); lr0 = math.log(r) if r > 0 and np.isfinite(r) else np.nan
        return dict(n=int(len(Z)), fill_a=float(fa.mean()), fill_b=float(fb.mean()), ratio=float(r), ci95=(float(np.percentile(rb, 2.5)), float(np.percentile(rb, 97.5))),
                    p_gt2=float(np.mean((lr - lr0) >= (lr0 - math.log(2)))) if np.isfinite(lr0) else np.nan,
                    markout_a=float(np.nanmean(Z.markout_a.values)) if (Z.ta.values > 0).any() else None,
                    markout_b=float(np.nanmean(Z.markout_b.values)) if (Z.tb.values > 0).any() else None,
                    median_minutes_a=float(np.median(Z.ta.values[Z.ta.values > 0])) if (Z.ta.values > 0).any() else None,
                    median_minutes_b=float(np.median(Z.tb.values[Z.tb.values > 0])) if (Z.tb.values > 0).any() else None)
    out = dict(pooled=one(X, seed))
    out['per_delta'] = {dl: one(X[X.delta == dl], seed + 1 + k) for k, dl in enumerate(DELTAS)}
    out['per_side'] = {('buy' if s > 0 else 'sell'): one(X[X.side == s], seed + 20 + k) for k, s in enumerate((1, -1))}
    return out

# ---- oss_bots_architecture-H6: the zero_fee_edge finalists under conservative fill rules
def sleeve_audit(key, day0='2014-01-01', day1='2025-12-09', half_fn=None, Dm=None):
    """reruns of the five finalists with lib_engine's simulators. half_fn: optional per-minute half-spread array builder (B5.5 re-score)"""
    import lib_engine as E
    Dm = E.MinuteData(day0, day1) if Dm is None else Dm
    i0 = int(np.searchsorted(Dm.em, em_of(T('2014-01-02')))); i1 = len(Dm.c)
    base = Dm.exe_bitstamp()
    # Bitstamp tick by day: 0.01 USD on days with any cent price, 1 USD otherwise
    frac = np.abs(Dm.c - np.round(Dm.c)) > 1e-9
    dfrac = pd.Series(frac).groupby(Dm.day).transform('any').values
    tick = np.where(dfrac, .01, 1.)
    def shift(a): return np.r_[a[1:], a[-1:]]
    variants = dict(current=base,
                    touch=dict(base, tt=-1e-12),
                    tick=dict(base, xh=base['xh'] - tick, xl=base['xl'] + tick, tt=-1e-12),
                    nextbar=dict(base, eo=shift(base['eo']), xob=shift(base['xob']), xh=shift(base['xh']), xl=shift(base['xl']), xc=shift(base['xc'])))
    if half_fn is not None:
        hfm = half_fn(Dm)
        variants = dict(flat2bp=base, costmodel=dict(base, eo=Dm.o * (1 + hfm), xob=Dm.o * (1 - hfm), xc=Dm.c * (1 - hfm)))
    out = {}
    for f in FINALISTS:
        rr = {}
        for vn, X in variants.items():
            if f['kind'] == 'mrf': r = E.sleeve_crashbuy(Dm, i0, i1, 0., X, f['rule'], key=key); pnl = r['pnl']; ntr = int(len(r['trades']))
            else: r = E.sleeve_ladder(Dm, i0, i1, 0., X, f['rule'], key=key); pnl = r['pnl']; ntr = int(r['buys'])
            days = r['days']
            s1 = (days <= lib.S1[1]); s2 = (days >= lib.S2[0]) & (days <= lib.S2[1])
            rr[vn] = dict(total=float(np.sum(pnl)), S1=float(np.sum(pnl[s1])), S2=float(np.sum(pnl[s2])), mean_daily=float(np.mean(pnl)), trades=ntr, n_days=int(len(pnl)))
        if half_fn is None:
            cur = rr['current']['total']
            for vn in ('touch', 'tick', 'nextbar'):
                v = rr[vn]['total']; rr[vn]['share_of_current'] = float(v / cur) if cur != 0 else None
                rr[vn]['survives'] = bool(np.sign(v) == np.sign(cur) and cur != 0 and v / cur >= .5)
            rr['survives_b_and_c'] = bool(rr['tick']['survives'] and rr['nextbar']['survives'])
        out[f['id']] = dict(label=f['label'], **rr)
    return out

# =====================================================================================================================================
# 5. B5.4 delay-cost curve
# =====================================================================================================================================
def drift_at(D, i, side, hmin):
    j = i + hmin
    if j >= D.n: return np.nan
    return side * (D.o[j] / D.o[i] - 1) * BP

def b54(D, seed):
    E = D.events[(D.events.day >= EV0) & (D.events.day <= HELD_END)].copy()
    rows = []
    for e in E.itertuples():
        i = idx_of(D, e.time); r = dict(day=e.day, side=e.side, v004_seen=e.v004_seen, win=e.win)
        for h in DRIFT_H:
            ok = e.time + pd.Timedelta(minutes=h) <= HELD_END + DAY_END
            r[h] = drift_at(D, i, e.side, h) if ok else np.nan
        rows.append(r)
    R = pd.DataFrame(rows)
    rng = np.random.default_rng(seed + 1000)
    buy_share = float((E.side > 0).mean())
    lo, hi = max(idx_of(D, EV0), 70), idx_of(D, T('2025-12-07') + DAY_END)
    ri = rng.integers(lo, hi + 1, 1000); rs = np.where(rng.random(1000) < buy_share, 1, -1)
    RND = pd.DataFrame({h: [drift_at(D, i, s, h) for i, s in zip(ri, rs)] for h in DRIFT_H}); RND['day'] = D.index[ri].floor('D')
    out = dict(n_events=int(len(R)), buy_share=buy_share, events={}, random={}, events_unseen={})
    for h in DRIFT_H:
        out['events'][h] = mean_boot(R[h].values, R.day.values, seed=seed + h)
        out['random'][h] = mean_boot(RND[h].values, RND.day.values, seed=seed + 5000 + h)
        mu = ~R.v004_seen.values
        out['events_unseen'][h] = mean_boot(R[h].values[mu], R.day.values[mu], seed=seed + 9000 + h)
        # bootstrap CI of the median
        x = R[h].values; ok = np.isfinite(x)
        if ok.sum() > 1:
            md = dayboot_draws(x[ok], R.day.values[ok], lambda ix: np.median(x[ok][ix]) if len(ix) else np.nan, B=NB, seed=seed + 300 + h)
            out['events'][h]['median_ci95'] = (float(np.nanpercentile(md, 2.5)), float(np.nanpercentile(md, 97.5)))
    e1 = out['events'][60]
    ex0 = lambda r: r['ci95'][0] > 0 or r['ci95'][1] < 0
    urgent = bool(e1['mean'] >= 2 and e1['ci95'][0] > 0)
    waiting = bool(e1['mean'] <= -2 and e1['ci95'][1] < 0)
    allow4h = bool(all(not ex0(out['events'][h]) for h in (5, 15, 60, 240)))
    cls = 'urgent' if urgent else ('waiting pays' if waiting else ('windows up to 4 h allowed' if allow4h else 'no pre-set branch applies'))
    out.update(classification=cls, urgent=urgent, waiting_pays=waiting, windows_4h_allowed=allow4h,
               p_two_1h=float(2 * min(p_upper(e1['mean'], e1['draws'], 0.), p_lower(e1['mean'], e1['draws'], 0.))))
    return out, R

# =====================================================================================================================================
# 6. B5.5 candle spread estimators
# =====================================================================================================================================
def ar_cs(h_prev, l_prev, c_prev, h, l):
    """Abdi-Ranaldo and Corwin-Schultz (full spread, fraction) for the pair (prev, current)"""
    eta_p = (np.log(h_prev) + np.log(l_prev)) / 2; eta = (np.log(h) + np.log(l)) / 2; cp = np.log(c_prev)
    s2 = 4 * (cp - eta_p) * (cp - eta); ar = np.sqrt(np.maximum(s2, 0.))
    beta = np.log(h_prev / l_prev) ** 2 + np.log(h / l) ** 2
    gamma = np.log(np.maximum(h_prev, h) / np.minimum(l_prev, l)) ** 2
    k = 3 - 2 * np.sqrt(2)
    alpha = (np.sqrt(2 * beta) - np.sqrt(beta)) / k - np.sqrt(gamma / k)
    S = 2 * (np.exp(alpha) - 1) / (1 + np.exp(alpha)); cs = np.maximum(S, 0.)
    return ar, cs

def b55_inputs(D):
    """daily truth and estimates (half-spreads in bp)"""
    q = pd.DataFrame(dict(hs=(D.ask_c - D.bid_c) / 2 / D.mid_c), index=D.index)[D.hasq]
    g = q.groupby(q.index.floor('D')); truth = g.hs.mean() * BP; cnt = g.hs.size()
    truth = truth[cnt >= 1296]
    m = pd.DataFrame(dict(h=D.h, l=D.l, c=D.c, flag=D.flag), index=D.index)
    m = m[(m.index >= T('2024-09-01')) & (m.flag == 0)]
    d = m.groupby(m.index.floor('D')).agg(high=('h', 'max'), low=('l', 'min'), close=('c', 'last'))
    est = pd.DataFrame(index=d.index)
    ar, cs = ar_cs(d.high.shift(1).values, d.low.shift(1).values, d.close.shift(1).values, d.high.values, d.low.values)
    est['AR'] = ar / 2 * BP; est['CS'] = cs / 2 * BP
    if D.binance_daily is not None:
        b = D.binance_daily
        ar2, cs2 = ar_cs(b.high.shift(1).values, b.low.shift(1).values, b.close.shift(1).values, b.high.values, b.low.values)
        bb = pd.DataFrame(dict(AR_binance=ar2 / 2 * BP, CS_binance=cs2 / 2 * BP), index=b.index)
        est = est.join(bb, how='left')
    # sensitivity: minute pairs averaged within the day (traded minutes, consecutive)
    mm = m.copy(); em = (ns(mm.index) // 60_000_000_000)
    consec = np.r_[False, np.diff(em) == 1]
    ar_m, cs_m = ar_cs(np.r_[np.nan, mm.h.values[:-1]], np.r_[np.nan, mm.l.values[:-1]], np.r_[np.nan, mm.c.values[:-1]], mm.h.values, mm.l.values)
    ar_m[~consec] = np.nan; cs_m[~consec] = np.nan
    mm['ARm'] = ar_m / 2 * BP; mm['CSm'] = cs_m / 2 * BP
    gm = mm.groupby(mm.index.floor('D'))[['ARm', 'CSm']].mean()
    est = est.join(gm, how='left')
    return truth, est

def cost_model_half(a_bp, b):
    """per-minute half-spread (fraction) from the B5.5 cost model: day d's AR (Bitstamp daily OHLC of traded minutes, pair d-1, d)"""
    def f(Dm):
        tr = np.asarray(Dm.flag) == 0
        d = pd.DataFrame(dict(day=Dm.day[tr], h=Dm.h[tr], l=Dm.l[tr], c=Dm.c[tr])).groupby('day').agg(h=('h', 'max'), l=('l', 'min'), c=('c', 'last'))
        ar, _ = ar_cs(d.h.shift(1).values, d.l.shift(1).values, d.c.shift(1).values, d.h.values, d.l.values)
        hs = np.maximum(a_bp + b * (ar / 2 * BP), 0.) / BP
        s = pd.Series(hs, index=d.index).ffill().fillna(2e-4)
        return s.reindex(Dm.day).ffill().fillna(2e-4).values
    return f

def slope_rho(y, x, seed, block=None):
    """Spearman rho and the OLS slope of y on x with stationary-bootstrap 95% CIs, and the centred p of H0 rho <= 0.5"""
    ok = np.isfinite(y) & np.isfinite(x); y = np.asarray(y)[ok]; x = np.asarray(x)[ok]; n = len(y)
    if n < 10: return dict(n=int(n))
    rho = float(sst.spearmanr(x, y)[0]); b = float(np.polyfit(x, y, 1)[0]); a = float(np.polyfit(x, y, 1)[1])
    blk = block or max(10., LS.politis_white(y))
    I = LS.sb_indices(n, NB, blk, seed=seed)
    rb = np.empty(NB); bb = np.empty(NB)
    for k in range(NB):
        ii = I[k]; xx, yy = x[ii], y[ii]
        rb[k] = sst.spearmanr(xx, yy)[0]
        xc = xx - xx.mean(); den = np.dot(xc, xc); bb[k] = np.dot(xc, yy - yy.mean()) / den if den > 0 else np.nan
    return dict(n=int(n), rho=rho, rho_ci95=(float(np.nanpercentile(rb, 2.5)), float(np.nanpercentile(rb, 97.5))), slope=b, intercept=a,
                slope_ci95=(float(np.nanpercentile(bb, 2.5)), float(np.nanpercentile(bb, 97.5))), p_rho_gt_half=float(np.nanmean((rb - rho) >= (rho - .5))),
                block=float(blk), mean_truth=float(y.mean()), mean_est=float(x.mean()))

COLS55 = ('AR', 'CS', 'AR_binance', 'CS_binance', 'ARm', 'CSm')
WINS55 = ('fit', 'held', 'S3', 'slice')

def b55(D, seed):
    truth, est = b55_inputs(D)
    J = est.join(truth.rename('truth'), how='inner')
    wins = dict(fit=(FIT0, T('2025-06-30')), held=(HELD0, HELD_END), S3=(S3_0, T('2026-12-09')), slice=(SLICE0, T('2026-12-09')))
    out = dict(n_days=int(len(J)), arms={}, sensitivity={}, binance={})
    for col in COLS55:
        if col not in J: continue
        r = {}
        for wn, (a, b) in wins.items():
            Z = J[(J.index >= a) & (J.index <= b)]
            r[wn] = slope_rho(Z.truth.values, Z[col].values, seed + 10 * COLS55.index(col) + WINS55.index(wn))
        if col in ('AR', 'CS'):
            f, h = r['fit'], r['held']
            ok_rho = f.get('rho', -1) >= .5 and h.get('rho', -1) >= .5
            ov = f.get('n', 0) >= 10 and h.get('n', 0) >= 10 and f['slope_ci95'][0] <= h['slope_ci95'][1] and h['slope_ci95'][0] <= f['slope_ci95'][1]
            r['rule_met'] = bool(ok_rho and ov); r['rho_ok'] = bool(ok_rho); r['slopes_overlap'] = bool(ov)
            r['p_family'] = float(max(f.get('p_rho_gt_half', 1.), h.get('p_rho_gt_half', 1.)))
            out['arms'][col] = r
        elif col.endswith('binance'): out['binance'][col] = r
        else: out['sensitivity'][col] = r
    # the measured CEX.IO half-spread distribution (the stress if the model fails)
    tq = truth[(truth.index >= FIT0) & (truth.index <= HELD_END)]
    q = pd.Series((D.ask_c - D.bid_c) / 2 / D.mid_c * BP, index=D.index)[D.hasq]
    qq = q[(q.index >= FIT0) & (q.index <= HELD_END + DAY_END)]
    out['cex_distribution_pre_s3'] = dict(daily_mean_bp=dict(zip(['p10', 'p50', 'p90', 'mean'], [float(tq.quantile(.1)), float(tq.median()), float(tq.quantile(.9)), float(tq.mean())])),
                                          minute_bp=dict(zip(['p50', 'p90', 'p99', 'mean'], [float(qq.median()), float(qq.quantile(.9)), float(qq.quantile(.99)), float(qq.mean())])))
    return out, J

# =====================================================================================================================================
# 7. B5.6 stale/offset guard and the basis window
# =====================================================================================================================================
def guard_on(D, t, gstale=40e-4, goff=50e-4):
    """the guard condition at the start of minute t, from data through t-1"""
    s = D.stale_run[t - 1] >= 15 and np.isfinite(D.gap[t - 1]) and abs(D.gap[t - 1]) >= gstale
    o = np.isfinite(D.absgap_med60[t - 1]) and D.absgap_med60[t - 1] > goff
    return bool(s or o)

def guard_exec(D, i, side, ref_px, gstale=40e-4, goff=50e-4):
    """guard arm: wait while the condition holds (cap 360 minutes), then a collared IOC at the composite +- 10 bp re-sent each minute
    (cap 24 h from the decision, then at the touch). Returns cost (bp vs ref_px), minutes waited, fired flag."""
    if not guard_on(D, i, gstale, goff):
        tch = D.ask_o[i] if side > 0 else D.bid_o[i]; return dict(cost=side * (tch / ref_px - 1) * BP, minutes=0, fired=False)
    k = 0
    while k < 360 and guard_on(D, i + k, gstale, goff): k += 1
    for kk in range(k, 1440):
        t = i + kk; tch = D.ask_o[t] if side > 0 else D.bid_o[t]; r = D.ref[t - 1]
        if not np.isfinite(tch): continue
        if (side > 0 and tch <= r * (1 + COLLAR)) or (side < 0 and tch >= r * (1 - COLLAR)):
            return dict(cost=side * (tch / ref_px - 1) * BP, minutes=kk, fired=True, cleared_at=k)
    tch = D.ask_o[i + 1440] if side > 0 else D.bid_o[i + 1440]
    return dict(cost=side * (tch / ref_px - 1) * BP, minutes=1440, fired=True, cleared_at=k, capped=True)

def basis_exec(D, i, side, ref_px):
    for k in range(0, 61):
        t = i + k; m = D.mid_o[t]; r = D.ref[t - 1]
        if np.isfinite(m) and np.isfinite(r) and ((side > 0 and m <= r * (1 - 2e-4)) or (side < 0 and m >= r * (1 + 2e-4))):
            tch = D.ask_o[t] if side > 0 else D.bid_o[t]; return dict(cost=side * (tch / ref_px - 1) * BP, minutes=k)
    t = i + 60; tch = D.ask_o[t] if side > 0 else D.bid_o[t]
    return dict(cost=side * (tch / ref_px - 1) * BP, minutes=60)

def b56(D, seed):
    E = D.events[(D.events.day >= T('2024-10-01')) & (D.events.day <= S3_END)]
    rows = []
    for e in E.itertuples():
        i = idx_of(D, e.time)
        if i + 1442 >= D.n or not D.hasq[i]: continue
        ref_px = D.c[i]; side = int(e.side)
        tch = D.ask_o[i] if side > 0 else D.bid_o[i]
        r = dict(day=e.day, side=side, dtarget=e.dtarget, win=e.win, bench=side * (tch / ref_px - 1) * BP, gap_bp=D.gap[i - 1] * BP, stale_run=int(D.stale_run[i - 1]),
                 med60_bp=D.absgap_med60[i - 1] * BP)
        g = guard_exec(D, i, side, ref_px); r['guard'] = g['cost']; r['guard_fired'] = g['fired']; r['guard_minutes'] = g['minutes']
        b = basis_exec(D, i, side, ref_px); r['basis'] = b['cost']; r['basis_minutes'] = b['minutes']
        for gs in (25, 40, 60):
            for go in (35, 50, 75):
                gg = guard_exec(D, i, side, ref_px, gs * 1e-4, go * 1e-4); r[f'grid_{gs}_{go}'] = gg['cost']; r[f'grid_{gs}_{go}_fired'] = gg['fired']
        rows.append(r)
    R = pd.DataFrame(rows)
    out = {}
    for arm, col in (('guard', 'guard'), ('basis_window', 'basis')):
        R[f'imp_{arm}'] = R.bench - R[col]
        res = {}
        for wn, sel in (('pre', R.win.isin(['fit', 'held'])), ('fit', R.win == 'fit'), ('held', R.win == 'held'), ('S3', R.win == 'S3'), ('slice', R.day >= SLICE0)):
            for sd, sm in (('buys', R.side > 0), ('sells', R.side < 0)):
                X = R[sel & sm]
                mb = mean_boot(X[f'imp_{arm}'].values, X.day.values, seed=seed + len(res))
                mb['p_gt0'] = p_upper(mb['mean'], mb.get('draws'), 0.) if mb.get('n', 0) > 1 else np.nan
                if arm == 'guard': mb['n_fired'] = int(X.guard_fired.sum())
                mb['mean_bench'] = float(X.bench.mean()) if len(X) else None; mb['mean_arm'] = float(X[col].mean()) if len(X) else None
                if len(X):
                    mm = X.groupby(X.day.dt.tz_localize(None).dt.to_period('M'))[f'imp_{arm}'].mean(); mb['months'] = {str(k): float(v) for k, v in mm.items()}; mb['worst_month'] = float(mm.min())
                    yrs = (X.day.max() - X.day.min()).days / 365.25 if len(X) > 1 else np.nan
                    mb['cagr_points'] = float((X.dtarget * X[f'imp_{arm}']).sum() / BP * 100 / max((T('2025-12-08') - T('2024-10-01')).days / 365.25, 1e-9)) if wn == 'pre' else None
                res[f'{wn}_{sd}'] = mb
        pre = res['pre_buys']; held = res['held_buys']
        testable = True
        if arm == 'guard' and pre.get('n_fired', 0) == 0: testable = False
        rule = bool(pre.get('n', 0) > 1 and pre['mean'] >= 1 and pre['ci95'][0] > 0 and held.get('n', 0) > 0 and held['mean'] > 0 and pre.get('worst_month', -99) >= -5)
        out[arm] = dict(windows=res, testable=testable, rule_met=bool(rule and testable), p_family=pre.get('p_gt0', np.nan) if testable else np.nan,
                        s3_mean=res['S3_buys'].get('mean'))
    grid = {}
    pre = R.win.isin(['fit', 'held']) & (R.side > 0)
    for gs in (25, 40, 60):
        for go in (35, 50, 75):
            imp = (R.bench - R[f'grid_{gs}_{go}'])[pre]
            grid[f'{gs}/{go}'] = dict(n=int(pre.sum()), fired=int(R.loc[pre, f'grid_{gs}_{go}_fired'].sum()), mean_improvement=float(imp.mean()) if len(imp) else None,
                                      fired_S3_buys=int(R.loc[(R.win == 'S3') & (R.side > 0), f'grid_{gs}_{go}_fired'].sum()))
    out['grid'] = grid
    out['fired_pre_any_side'] = int(R.loc[R.win.isin(['fit', 'held']), 'guard_fired'].sum())
    out['n'] = dict(pre_buys=int(pre.sum()), pre_sells=int((R.win.isin(['fit', 'held']) & (R.side < 0)).sum()), S3_buys=int(((R.win == 'S3') & (R.side > 0)).sum()))
    return out, R

# =====================================================================================================================================
# 8. registration, run, family
# =====================================================================================================================================
def code_files():
    return [os.path.abspath(__file__), os.path.join(HERE, 'b5_report.py'), os.path.join(HERE, 'lib.py'), os.path.join(HERE, 'lib_stats.py'),
            os.path.join(HERE, 'lib_engine.py'), os.path.join(HERE, 'lib_power.py')]

def arm_config(arm):
    base = dict(arm=arm, batch='B5', boot=NB, seeds=SEEDS, collar_bp=10, hs_default_bp=2.2, events='bench_V7ns_85_cex0 target changes, decision D 00:05',
                windows=dict(fit='<2025-07-01 (events) / 2024-09-30..2025-06-30 (quotes)', held='2025-07-01..2025-12-08', S3='2025-12-09..2026-12-08/09'),
                prints='not run: trade.cex.io refused (403)')
    if arm.startswith('B5.1'): base.update(rules=['R1', 'R2', 'R3 P=0.25', 'LPB'], dnf_W=list(DNF_W), dnf_regressors=['log spread bp', 'log rv1h', 'trend dummy 20d >= 1 sigma'],
                                           dnf_limit='static join-the-touch, strict trade-through, no reprice (fix round 1, D-B5-13)')
    if arm == 'B5.2': base.update(deltas=list(DELTAS), hazard='LogisticRegression l2 C=1 lbfgs max_iter=1000', ibins=[1, 2, 3, '4-6', '7-12', '13-24', '25-48'], refits='monthly 2024-11..2025-12, pre-S3 model for S3')
    if arm == 'B5.3': base.update(arms=['a bitstamp trade-through', 'b cex strict quote crossing'], finalists=[f['id'] for f in FINALISTS], h6_rules=['touch', 'tick', 'nextbar'])
    if arm == 'B5.4': base.update(horizons=list(DRIFT_H), random_times=1000)
    if arm.startswith('B5.5'): base.update(estimator=arm.split('-')[1], source='bitstamp daily OHLC (traded minutes)', truth='daily mean minute half-spread, >=90% minutes')
    if arm.startswith('B5.6'): base.update(stale_min=15, stale_gap_bp=40, offset_bp=50, cap_min=360, basis_bp=2, basis_window_min=60, grid=[[25, 40, 60], [35, 50, 75]])
    return base

def register_all(REG):
    keys = {}
    window = ('2016-01-01', '2026-12-09')
    for arm, entry, hyp in ARMS:
        keys[arm] = REG.register('F-EXEC', f'{arm} {hyp}: batch B5 (execution fidelity on CEX.IO quotes)', arm_config(arm), window, code_files())
    return keys

def compute(D, K, workers=2):
    """every arm of B5 in one pass (no interim printing of outcomes); returns the raw results"""
    import importlib
    XL = lib.snap('execlearn')
    v4 = D.events[D.events.v004]
    res = dict(meta=dict(source=getattr(D, 'source', 'synthetic'), n_events=int(len(D.events)), events_by_window={k: int(v) for k, v in D.events.win.value_counts().items()},
                         v004_reproduced=bool(len(v4) == 66 and len(v4) and str(v4.day.min())[:10] == '2022-01-05' and str(v4.day.max())[:10] == '2026-11-21'),
                         v004_events=int(D.events.v004.sum()), v004_first=str(D.events[D.events.v004].day.min()) if D.events.v004.any() else None,
                         v004_last=str(D.events[D.events.v004].day.max()) if D.events.v004.any() else None))
    # ---- B5.3 first (its decision governs B5.1's maker legs) and B5.2 (same orders)
    log('B5.2/B5.3: orders')
    O = build_orders(D); F = order_features(O)
    res['orders'] = dict(n=int(len(O)), by_window={k: int(v) for k, v in O.win.value_counts().items()})
    dec_sel = ((O.time >= FIT0) & (O.close_time <= HELD_END + DAY_END)).values
    r53 = dict(decision=b53_ratio(O, dec_sel, SEEDS['B5.3']), S3=b53_ratio(O, (O.win == 'S3').values, SEEDS['B5.3'] + 100),
               slice=b53_ratio(O, ((O.time >= SLICE0) & (O.win == 'S3')).values, SEEDS['B5.3'] + 200),
               fit=b53_ratio(O, (O.win == 'fit').values, SEEDS['B5.3'] + 300), held=b53_ratio(O, (O.win == 'held').values, SEEDS['B5.3'] + 400))
    pr = r53['decision']['pooled']
    r53['haircut_triggered'] = bool(np.isfinite(pr['ratio']) and pr['ratio'] > 2)
    r53['haircut'] = {dl: (r53['decision']['per_delta'][dl]['fill_b'] / r53['decision']['per_delta'][dl]['fill_a'] if r53['decision']['per_delta'][dl]['fill_a'] > 0 else None) for dl in DELTAS}
    r53['haircut']['pooled'] = pr['fill_b'] / pr['fill_a'] if pr['fill_a'] > 0 else None
    r53['p_family'] = pr['p_gt2']
    log('B5.3 sleeves (oss_bots_architecture-H6)')
    r53['sleeves'] = sleeve_audit(K['B5.3']) if getattr(D, 'source', '') == 'real' else 'skipped on synthetic data'
    res['B5.3'] = r53
    log('B5.2: walk-forward hazard')
    P, KM, TT, fits = b52_walk(O, F, K['B5.2'], workers)
    r52 = dict(fits=fits)
    for wn, sel in (('fit', ((O.win == 'fit') & (O.time >= T('2024-11-01'))).values), ('held', (O.win == 'held').values), ('S3', (O.win == 'S3').values),
                    ('slice', ((O.win == 'S3') & (O.time >= SLICE0)).values)):
        r52[wn] = b52_scores(O, P, KM, TT, sel, K['B5.2'], SEEDS['B5.2'] + len(r52))
    f_, h_ = r52['fit'], r52['held']
    r52['rule_met'] = bool(f_.get('n', 0) > 0 and h_.get('n', 0) > 0 and f_['gain'] >= .10 and h_['gain'] >= .10 and f_['slopes_ok'] and h_['slopes_ok'])
    res['B5.2'] = r52
    # ---- B5.1
    log('B5.1: events')
    R1, val = b51_events(D, XL)
    res['B5.1'] = dict(validation_chase_vs_execlearn=val)
    H = r53['haircut']['join'] if r53['haircut_triggered'] else None
    res['B5.1']['policy'] = b51_policy(R1, SEEDS['B5.1'], haircut=H)
    keyW = {W: K[f'B5.1-Dnf-W{W}'] for W in DNF_W}
    res['B5.1']['dnf'] = b51_dnf(R1, keyW, SEEDS['B5.1'] + 500)
    # validation of the day-block bootstrap helper against lib_stats.cluster_boot (same resampling scheme)
    x = R1.imm.values - R1['h4_R1_cost'].values; m = np.isfinite(x)
    cb = LS.cluster_boot(lambda ix: float(np.mean(x[m][ix])), pd.DatetimeIndex(R1.day.values[m]).asi8, B=2000, seed=1, key=K['B5.1-policy'])
    mb = mean_boot(x[m], R1.day.values[m], B=2000, seed=2)
    res['B5.1']['validation_boot'] = dict(cluster_boot_se=cb['se'], mean_boot_se=mb.get('se'), rel_diff=abs(cb['se'] - mb['se']) / cb['se'] if cb['se'] else None)
    # ---- B5.4
    log('B5.4: delay-cost curve')
    r54, R4 = b54(D, SEEDS['B5.4']); res['B5.4'] = r54
    # ---- B5.5
    log('B5.5: spread estimators')
    r55, J55 = b55(D, SEEDS['B5.5'])
    if r55['arms'].get('AR', {}).get('rule_met'):
        Z = J55[(J55.index >= FIT0) & (J55.index <= T('2025-06-30'))].dropna(subset=['AR', 'truth'])
        b_, a_ = np.polyfit(Z.AR.values, Z.truth.values, 1)
        r55['cost_model'] = dict(a_bp=float(a_), b=float(b_), fit_days=int(len(Z)), formula='half-spread_t (bp) = a + b x AR_t (bp), AR from Bitstamp daily OHLC (pair t-1, t)')
    if r55.get('cost_model') and getattr(D, 'source', '') == 'real':
        cm = r55['cost_model']; r55['rescore'] = sleeve_audit(K['B5.5-AR'], day1='2024-09-30', half_fn=cost_model_half(cm['a_bp'], cm['b']))
        rk = {v: sorted(r55['rescore'], key=lambda k: -r55['rescore'][k][v]['total']) for v in ('flat2bp', 'costmodel')}
        r55['rescore_ranks'] = rk
    res['B5.5'] = r55
    # ---- B5.6
    log('B5.6: guard and basis window')
    r56, R6 = b56(D, SEEDS['B5.6']); res['B5.6'] = r56
    res['frames'] = dict(R1=R1, R4=R4, R6=R6, J55=J55)
    res['orders_frame'] = O[['time', 'side', 'delta', 'price', 'tb', 'ta', 'win', 'spread_ticks']].copy()
    return res

def family(res):
    """F-EXEC Holm over the arms with a decision-test p, verdict per arm, S3 kill, and the consequences"""
    r51, r52, r53, r54, r55, r56 = (res[k] for k in ('B5.1', 'B5.2', 'B5.3', 'B5.4', 'B5.5', 'B5.6'))
    P = {'B5.1-policy': r51['policy']['p_family']}
    for W in DNF_W: P[f'B5.1-Dnf-W{W}'] = r51['dnf'][W].get('p', np.nan)
    P['B5.3'] = r53['p_family']; P['B5.4'] = r54['p_two_1h']
    for a in ('AR', 'CS'): P[f'B5.5-{a}'] = r55['arms'][a]['p_family'] if a in r55['arms'] else np.nan
    P['B5.6-guard'] = r56['guard']['p_family']; P['B5.6-basis_window'] = r56['basis_window']['p_family']
    names = [k for k, v in P.items() if v is not None and np.isfinite(v)]
    adj = dict(zip(names, LS.holm([P[k] for k in names]))) if names else {}
    # D_nf's own Holm over its 4 W (the entry's rule)
    dn = [f'B5.1-Dnf-W{W}' for W in DNF_W if np.isfinite(P[f'B5.1-Dnf-W{W}'])]
    dnf_adj = dict(zip(dn, LS.holm([P[k] for k in dn]))) if dn else {}
    V = {}
    def s3k(passed, s3val, sign):
        if not passed: return None
        if s3val is None or not np.isfinite(s3val): return 'S3 kill not applicable'
        return 'survives S3 (same sign)' if np.sign(s3val) == sign and s3val != 0 else 'killed in S3 (opposite sign or zero)'
    # B5.1 policy
    pol = r51['policy']; ok = pol['rule_met'] and adj.get('B5.1-policy', 1) < .05
    s3v = [pol['s3_means'].get(r) for r, x in pol['per_rule'].items() if x['met'] and pol['s3_means'].get(r) is not None]
    s3 = -max(s3v) if s3v else None             # every met rule must keep immediate - h4 < 0 in S3
    V['B5.1-policy'] = dict(rule_met=pol['rule_met'], holm_adj_p=adj.get('B5.1-policy'), passed=bool(ok), s3=s3k(ok, s3, 1))
    for W in DNF_W:
        d = r51['dnf'][W]; arm = f'B5.1-Dnf-W{W}'
        if not d.get('testable'):
            V[arm] = dict(rule_met=False, testable=False, why=d.get('why'), holm_adj_p=None, passed=False); continue
        red = d['held']['reduction']; own = dnf_adj.get(arm, 1.)
        rm = bool(red >= .10 and own < .05)
        V[arm] = dict(rule_met=rm, reduction=red, holm4_adj_p=own, holm_adj_p=adj.get(arm), passed=bool(rm and adj.get(arm, 1) < .05),
                      s3=s3k(rm and adj.get(arm, 1) < .05, (d['S3'] or {}).get('reduction'), 1))
    dnf_pass = all(V[f'B5.1-Dnf-W{W}']['passed'] for W in (60, 240))
    V['B5.2'] = dict(rule_met=r52['rule_met'], holm_adj_p=None, passed=bool(r52['rule_met']), s3=s3k(r52['rule_met'], r52['S3'].get('gain'), 1))
    V['B5.3'] = dict(decision='haircut needed' if r53['haircut_triggered'] else 'no haircut needed', ratio=r53['decision']['pooled']['ratio'], holm_adj_p=adj.get('B5.3'),
                     significant_gt2=bool(adj.get('B5.3', 1) < .05), passed=bool(r53['haircut_triggered']))
    V['B5.4'] = dict(classification=r54['classification'], holm_adj_p=adj.get('B5.4'), passed=None)
    for a in ('AR', 'CS'):
        arm = f'B5.5-{a}'; x = r55['arms'].get(a, {}); ok = bool(x.get('rule_met') and adj.get(arm, 1) < .05)
        V[arm] = dict(rule_met=bool(x.get('rule_met')), holm_adj_p=adj.get(arm), passed=ok, s3=s3k(ok, x.get('S3', {}).get('rho'), 1))
    urgent = bool(r54['urgent'])
    for a in ('guard', 'basis_window'):
        arm = f'B5.6-{a}'; x = r56[a]
        ok = bool(x['rule_met'] and adj.get(arm, 1) < .05)
        V[arm] = dict(rule_met=bool(x['rule_met']), testable=bool(x['testable']), holm_adj_p=adj.get(arm), passed=bool(ok and not urgent),
                      void_by_B54=bool(ok and urgent), s3=s3k(ok and not urgent, x.get('s3_mean'), 1))
        if not x['testable']: V[arm]['note'] = 'not testable before S3: no pre-S3 risk-adding buy met the guard condition at its decision'
    for k, v in V.items():
        if v.get('s3') == 'killed in S3 (opposite sign or zero)': v['passed'] = False
    return dict(p_raw=P, holm_adj=adj, dnf_holm4=dnf_adj, verdicts=V, dnf_passes_60_240=bool(dnf_pass))

def main():
    t0 = time.time(); os.makedirs(OUTD, exist_ok=True)
    prereg = lib.check_prereg(); lib.check_snapshot()
    REG = lib.register()
    K = register_all(REG)
    log('registered', len(K), 'trials')
    D = load_real()
    res = compute(D, K, workers=2)
    REG.vault_open('B5')                       # S3 outcomes were read (2.9)
    res['family'] = family(res)
    res['keys'] = K; res['prereg_sha256'] = prereg; res['elapsed_s'] = time.time() - t0
    res['code_sha256'] = {os.path.basename(p): lib.sha256_file(p) for p in code_files() if os.path.exists(p)}
    return res, REG

FIX1_NOTE = ('fix round 1 (verifier): B5.1 rerun after the D_nf limit-policy bug fix D-B5-13 (2.14: every arm of the affected entry rerun, counted); '
             'D_nf = the static join-the-touch limit of the PREREG (the registered run used the 15-minute repricing chase); policy code path unchanged')

def intkeys(o):
    """a JSON-loaded result with the integer keys of the run restored (W, horizons, delays, finalist ids are ints in memory)"""
    if isinstance(o, dict): return {(int(k) if isinstance(k, str) and k.isdigit() else k): intkeys(v) for k, v in o.items()}
    if isinstance(o, list): return [intkeys(v) for v in o]
    return o

def _same(a, b, tol=1e-9, path=''):
    """recursive equality of two JSON-safe results (floats to a relative tolerance); returns the first differing paths"""
    out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in a or k not in b: out.append(f'{path}/{k} (missing)'); continue
            out += _same(a[k], b[k], tol, f'{path}/{k}')
    elif isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        if len(a) != len(b): out.append(f'{path} (length)')
        else:
            for i, (x, y) in enumerate(zip(a, b)): out += _same(x, y, tol, f'{path}[{i}]')
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        if not (abs(a - b) <= tol * max(1., abs(a), abs(b))): out.append(f'{path} ({a} vs {b})')
    elif a != b: out.append(f'{path} ({a!r} vs {b!r})')
    return out

def fix1():
    """fix round 1: rerun B5.1 (all five arms, counted variants) after the D_nf limit-policy fix; carry B5.2-B5.6 from out/B5/B5.json"""
    import b5_report
    t0 = time.time()
    prereg = lib.check_prereg(); lib.check_snapshot()
    prior = json.load(open(os.path.join(OUTD, 'B5.json')))
    if prior.get('fix_round_1'): raise SystemExit('fix round 1 already ran (out/B5/B5.json has fix_round_1); re-render with: python3 b5_execution.py fix1-report')
    if prior['B5.3']['haircut_triggered']: raise RuntimeError('B5.3 triggered the haircut: B5.1 would be decided on the haircut legs; not this fix path')
    REG = lib.register()
    K1 = {}
    for arm, entry, hyp in ARMS:
        if entry == 'B5.1':
            K1[arm] = REG.register('F-EXEC', f'{arm} {hyp}: batch B5 (execution fidelity on CEX.IO quotes)', dict(arm_config(arm), fix_round=1),
                                   ('2016-01-01', '2026-12-09'), code_files(), kind='variant', note=FIX1_NOTE)
    log('fix round 1: registered', len(K1), 'counted variant trials (B5.1)')
    D = load_real()
    XL = lib.snap('execlearn')
    log('B5.1: events (fix round 1)')
    R1, val = b51_events(D, XL)
    r51 = dict(validation_chase_vs_execlearn=val)
    r51['policy'] = b51_policy(R1, SEEDS['B5.1'], haircut=None)
    r51['dnf'] = b51_dnf(R1, {W: K1[f'B5.1-Dnf-W{W}'] for W in DNF_W}, SEEDS['B5.1'] + 500)
    x = R1.imm.values - R1['h4_R1_cost'].values; m = np.isfinite(x)
    cb = LS.cluster_boot(lambda ix: float(np.mean(x[m][ix])), pd.DatetimeIndex(R1.day.values[m]).asi8, B=2000, seed=1, key=K1['B5.1-policy'])
    mb = mean_boot(x[m], R1.day.values[m], B=2000, seed=2)
    r51['validation_boot'] = dict(cluster_boot_se=cb['se'], mean_boot_se=mb.get('se'), rel_diff=abs(cb['se'] - mb['se']) / cb['se'] if cb['se'] else None)
    # regression checks: the policy arm, both validations and every carried entry must equal the registered run
    reg = dict(policy=_same(clean(r51['policy']), prior['B5.1']['policy']), validation_chase=_same(clean(val), prior['B5.1']['validation_chase_vs_execlearn']),
               validation_boot=_same(clean(r51['validation_boot']), prior['B5.1']['validation_boot']))
    res = intkeys({k: v for k, v in prior.items() if k != 'trial_status'})
    res['trial_status'] = prior['trial_status']
    res['B5.1'] = r51
    res['family'] = family(res)
    fam_old = prior['family']; fam_new = clean(res['family'])
    reg['family_non_dnf'] = _same({k: v for k, v in fam_new['verdicts'].items() if 'Dnf' not in k}, {k: v for k, v in fam_old['verdicts'].items() if 'Dnf' not in k})
    reg['holm_adj'] = _same(fam_new['holm_adj'], fam_old['holm_adj'])
    reg['verdicts_dnf_passed'] = {k: (fam_old['verdicts'][k]['passed'], fam_new['verdicts'][k]['passed']) for k in fam_new['verdicts'] if 'Dnf' in k}
    log('fix round 1 regression checks:', {k: (len(v) if isinstance(v, list) else v) for k, v in reg.items()})
    # status lines of the reruns (ran, then passed / failed) and 'archived' lines on the superseded original B5.1 rows (2.9)
    tr1 = b5_report.update_register(res, REG, keys=K1, arms=list(K1))
    for arm in K1:
        REG.update(prior['keys'][arm], 'archived', note=f'superseded by the counted fix-round-1 rerun (D-B5-13) under key {K1[arm][:16]}'
                   + ('; the registered run simulated D_nf with the 15-minute repricing chase' if 'Dnf' in arm else '; numbers unchanged (policy code path unchanged)'))
    res['frames'] = dict(R1=R1)
    res['fix_round_1'] = dict(when=time.strftime('%Y-%m-%d %H:%M:%S'), what='B5.1 rerun after the D_nf limit-policy fix (D-B5-13); B5.2-B5.6 carried from the registered run',
                              keys=K1, trial_status=tr1, archived=[prior['keys'][a] for a in K1], regression=reg, elapsed_s=time.time() - t0, prereg_sha256=prereg,
                              code_sha256={os.path.basename(p): lib.sha256_file(p) for p in code_files() if os.path.exists(p)},
                              dnf_nonfill={W: dict(static={w_: r51['dnf'][W][f'n_{w_}_nonfill'] for w_ in ('fit', 'held', 's3')},
                                                   chase=r51['dnf'][W].get('chase_sensitivity')) for W in DNF_W})
    pickle.dump(res, open(os.path.join(lib.SCRATCH, 'b5_fix1_raw.pkl'), 'wb'), protocol=5)
    b5_report.write_fix1(res)
    return res

if __name__ == '__main__':
    import b5_report
    if len(sys.argv) > 1 and sys.argv[1] == 'fix1':
        fix1(); raise SystemExit(0)
    if len(sys.argv) > 1 and sys.argv[1] == 'fix1-report':
        lib.check_prereg(); lib.check_snapshot()
        res = pickle.load(open(os.path.join(lib.SCRATCH, 'b5_fix1_raw.pkl'), 'rb'))
        res['fix_round_1']['report_rerendered'] = dict(when=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()), why=(sys.argv[2] if len(sys.argv) > 2 else 'report text only'),
                                                       b5_report_sha256=lib.sha256_file(os.path.join(HERE, 'b5_report.py')), b5_execution_sha256=lib.sha256_file(os.path.abspath(__file__)))
        pickle.dump(res, open(os.path.join(lib.SCRATCH, 'b5_fix1_raw.pkl'), 'wb'), protocol=5)
        b5_report.write_fix1(res); raise SystemExit(0)
    if len(sys.argv) > 1 and sys.argv[1] == 'dev':
        raise SystemExit('development runs use the scratch dev script (temp register, synthetic inputs only)')
    if len(sys.argv) > 1 and sys.argv[1] == 'report':
        lib.check_prereg(); lib.check_snapshot()
        res = pickle.load(open(os.path.join(lib.SCRATCH, 'b5_raw.pkl'), 'rb'))
        b5_report.report(res, lib.register()); raise SystemExit(0)
    res, REG = main()
    raw = os.path.join(lib.SCRATCH, 'b5_raw.pkl')
    pickle.dump(res, open(raw, 'wb'), protocol=5)
    b5_report.report(res, REG)
