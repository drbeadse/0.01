"""research_V0.11 batch D4 (PREREG.md section 18): short-leg cost screens and venue data. Deterministic entries (family `deterministic`).

Entries and counted trials (family `deterministic`, 2.9 / section 14):
  D4.1 instruments_venues-H13V (merged -H3): the inverse-ETF short leg ............................ D4.1
  D4.2 instruments_venues-H5: long puts as the short leg (synthetic Black-Scholes screen) ......... D4.2-HAR (IV = HAR x (1 + VRP)), D4.2-DVOL (IV = DVOL)
  D4.3 short_leg_small_venue-H5 (merged instruments_venues-H8): yield on idle quote cash .......... D4.3-a (OKX lending), D4.3-b (Hyperliquid carry)
  D4.4 forward_data_plan-H7: Binance funding as the backtest proxy for the fine-lot venues ......... D4.4
  D4.5 goal_feasibility-H5: the short leg's risk value (goal_feasibility Monte Carlo) .............. D4.5
  plus one infrastructure key (engine checks; V7ns and reference runs per window; D-L7 convention) and one vault_open (S3 outcomes are
  read, kill-only and reported; D4.4's Kraken series exists only inside S3). At most 2 worker processes. Monte Carlo seed 7 (PREREG D4.5);
  no other random draw.

Everything below was fixed before the registered run (PREREG 2.13). The engine hooks were checked only for equivalence (`check`: prints only
the largest differences and accounting residuals, no outcome); the analysis code was developed on synthetic engine paths and synthetic funding
series with a throw-away register (`dev`); one run on real data; results written once (RESULTS_D4.md is rendered from D4.json by
b_D4_report.py). Choices the PREREG text leaves open (D-D4-*; repeated in RESULTS_D4.md):

D-D4-1 ENGINE. The B6 engine (b6_short: the frozen engine, lib_engine.SHORT_PATTERNS, then b6_short.ENG_B6_PATTERNS, all imported, not
  copied: CEX.IO's price-dependent core minimum hook (ii), the short leg with venue lot rules, collateral reserve, basis) plus two D4 hooks,
  each a counted pattern (exactly one match), neutral by default:
  (1) an INSTRUMENT LEG for D4.1 and D4.2: a long position in an instrument with a per-bar mark price IP (ETF NAV, or the Black-Scholes value
      of the put held), opened (1), rolled (2: settle the old unit at ISL, buy the new at IBY) or closed (3) at pre-computed event bars (V7's
      short signal SH is an input, not path-dependent, so the event bars are fixed in advance; the units are sized in the engine at the open:
      0.5 x the account value / IUB (IUB = NAV for the ETF, the BTC price for puts, i.e. the put notional equals V7's short), rounded down to
      the lot (0.01 BTC for lots, none for the ETF), capped at the CEX.IO cash available); bought with CEX.IO cash, marked at IP in the account
      value and in the core's target base, never resized within an episode (as V7's short is sized once at entry); per-unit fees IFB / IFS.
      Order within a bar: an event on a decision bar is processed after the core's decision of that bar (V7 sells core BTC and then buys
      the puts; the core's decision sees the old unit at its sale value), an event on any other bar (the ETF's 16:00 New York bars, a put
      expiring after a data gap) before it; the check mode IA[3] = 1 processes it before the core's decision with no cash cap, the order
      of V7's own perp short.
  (2) an IDLE-CASH CARRY for D4.3 (b) (below).
  Checks (registered run, `check`): with both hooks off the D4 engine equals b6_short.run_b6 (V7ns and the reference; max relative difference of
  the daily value < 1e-9); the instrument leg with IP = 2 x S_open - S (a linear short as a long instrument), zero fees, equals the reference
  perp short with zero perp cost, zero funding and no basis (< 1e-9: this pins the leg's cash, reserve, target-base and valuation arithmetic);
  the carry with no month-start flag equals V7ns exactly; with every carry cost, funding and minimum at 0 the Hyperliquid balance plus cash in
  transit equals the net amount moved on every day (residual < 1e-6 USD).
D-D4-2 WINDOWS (B6 shared, D-B6-2). Every series is a fresh engine run from its window's first day at the stated capital, cut at the window's
  end: stress 2018-01-01..2019-12-31 (the reference perp under funding stress (i) zero and (ii) the short pays 10%/yr; the ETF, the puts and
  V7ns carry no perp funding and run once), S1 2020-01-01..2021-12-31, S2 2022-01-01..2025-12-08, S3 2025-12-09..2026-12-08 (kill-only,
  reported). Reported spans beside them (decide nothing): IS 2018-01-01..2025-12-08 (the span D4.1 names; reference under stress (i)), S12
  2020-01-01..2025-12-08; for the DVOL arm S1d 2021-03-24..2021-12-31 and S12d 2021-03-24..2025-12-08 (DVOL starts 2021-03-24); for D4.3 (b)
  WHL 2023-05-12..2025-12-08 (Hyperliquid funding, no proxy before); for D4.4 HL3 2025-12-09..2026-11-30 and KR3 2025-12-10..2026-11-30 (the
  local Binance funding cache ends 2026-11-30, D-B6-11).
D-D4-3 "S1's GAIN" AND A NON-POSITIVE GAIN. "S1's gain" = CAGR(reference) - CAGR(V7ns) on 2020-2021 (B6 shared), the reference being B6's
  S1-venue reference (D-B6-6): V7ns core at CEX.IO cex0 + V7's 50% short at Hyperliquid (perp 0.045% + 1 bp, step 0.00001 BTC, 10 USD floor,
  Hyperliquid funding with Binance before 2023-05-12, basis, collateral reserved); "gain" of an arm = CAGR(arm) - CAGR(V7ns), same window and
  size (B6.4's convention). B6's registered results (out/B6) show this S1 gain negative at every size; that was known before D4 ran, and the
  convention B6's fix round kept (D-B6-15) is used: the share kept = gain_arm / gain_ref only when gain_ref > 0, otherwise "not decidable on S1
  (no gain to keep)"; a decision rule stated as a share (D4.2) is then not met and nothing is listed (status `ran`). Printed beside it, deciding
  nothing: (b) the ratio of two losses; (c) B6.2's convention, gain_arm >= gain_ref - (1 - bar) |gain_ref|; (d) the S2 share; (e) the S12 share.
D-D4-4 MINIMUM ORDERS (2.6). Core: lib_engine.min_rule_X(capital) (85, 250 USD: max(10 USD, 0.00026 BTC x price); 1,000 USD: the fixed 10).
D-D4-5 D4.1 ETF. NYSE trading days 2017-12-01..2026-12-10: weekdays minus the full-day holidays by rule (b8_addons.nyse_closures_by_rule,
  copied: New Year (observed; not when it falls on a Saturday), MLK, Presidents', Good Friday, Memorial, Juneteenth from 2022, Independence,
  Labor, Thanksgiving, Christmas, observed rules); the unscheduled closures 2018-12-05 and 2025-01-09 are not holidays by rule and stay trading
  days; early 13:00 closes are not modelled. Close time 16:00 America/New_York (zoneinfo, DST-aware) in UTC; the index level S_k = the engine's
  5-minute close C of the bar labelled at that time (its last minute; the last bar at or before it if missing). NAV_0 = 100 at the first close,
  NAV_k = NAV_{k-1} x (1 - (S_k / S_{k-1} - 1) + (rf_{k-1} + c - 1.02%) x days_k / 365), days_k = calendar days between the two closes,
  rf = frozen rf_daily (annual, decimal) on the previous close's UTC date (carried forward after 2025-12-19), c in {-5, 0, +5, +10}%/yr.
  V7's decision (00:05 UTC) is acted on at the first close after it: the position wanted at a close is V7's SH at the latest decision bar
  before it; open / close only when that differs from the position held. Fractional shares (whether a broker offers them is not assumed);
  2 bp per side (the engine's slippage; no commission); no transfer between CEX.IO and the broker is charged or delayed (PREREG charges none;
  B6.5 gives that cost's scale). The core is V7ns (share 1, cex0); the engine's own short is off. Between closes the leg is marked at the last
  NAV (stale over weekends and holidays). Tracking gap per episode = ETF return - (-1 x the index return over the episode).
D-D4-6 D4.2 PUTS. Black-Scholes with r = 0 and forward = spot (the engine's 5-minute close), put on 1 BTC notional; ATM K = S, 10% OTM K =
  0.9 S, 30 calendar days. Bought at V7's decision bar on which its short opens, notional = V7's short quantity (0.5 x account / S) rounded down
  to 0.01 BTC lots (divisible variant: no rounding), held while V7 stays short, settled at intrinsic value at expiry (decision bar 30 days
  later) and, if V7 is still short, replaced at once by a new 30-day put of the same quantity; sold at its Black-Scholes value at the decision
  bar on which V7's short ends. IV: HAR arm sigma_HAR x sqrt(365) x (1 + VRP), VRP in {10, 25, 40}%, sigma_HAR = lib.sigma_hat (EWMA before
  the 2017-12-31 switch date, har5_cal_bc after), the forecast for the bar's day made at the end of the previous day (lib_engine.bar_of_day);
  DVOL arm IV = Deribit DVOL / 100 (no VRP: DVOL already prices it), the close of the last complete hour before the bar, from 2021-03-24.
  Fees (Deribit's published option schedule, not re-verified this session): trade 0.03% of the underlying capped at 12.5% of the option price,
  settlement 0.015% capped at 12.5% of the payoff; no bid-ask beyond the VRP cells. No transfer costs (as D4.1).
D-D4-7 D4.2 SIZE AND DECISION CELL. At 85 and 250 USD a 0.01 BTC lot exceeds V7's short notional at every price since 2018, so the lot arms
  buy nothing there; the rule's own note names about 500-1,000 USD, so the decision cell is 1,000 USD with 0.01 BTC lots, VRP 25%, S1, one
  decision per put type (ATM, 10% OTM): kept >= 0.50 -> that type is listed as a forward item. Reported beside it: lots at 85 and 250 USD,
  divisible at 85 and 1,000 USD, VRP 10% and 40%, the DVOL arm (descriptive: the PREREG sets no decision cell for it). A listed type is still
  killed by a negative kept share under either 2018-19 stress or by a non-positive S3 kept share (2.3, B6 shared).
D-D4-8 D4.3 (a) OKX LENDING. V7ns (cex0) with the OKX USDT lendingRate (daily mean of the hourly history, cache/b6_okx_lending.csv, B6) x 0.9
  as its cash yield, paid on all cash at each day's decision with the previous day's rate (the frozen engine's rf path with haircut 0), against
  V7ns without yield; 2022-01-01..2025-12-08 (S3 reported). Net Delta CAGR = gross Delta CAGR - hazard h x 0.5 x the mean cash share (cash /
  account value over the window), h in {1, 2, 5}%. The -12% one-day mark on cash on 2023-03-11: that day's account value is lowered by 12%
  of its cash (a valuation that recovers the next day: CAGR unchanged; MaxDD and worst day printed with it). Decision at h = 2%: net >= +0.5
  point a year, judged at 85 and at 250 USD (2.6 money sizes; 1,000 USD reported); the row in the venue decision table states the sizes that
  meet it; S3 kill-only: a non-positive S3 net at h = 2% kills.
D-D4-9 D4.3 (b) HYPERLIQUID CARRY. The core is V7ns at CEX.IO; the account's value (and the core's target base) is CEX.IO cash + BTC + the
  Hyperliquid balance + cash in transit. On the first decision bar of each calendar month (from the window's first full month) all CEX.IO cash
  is moved to Hyperliquid ("the month-start idle cash"; V7ns has no other idle cash), paying the transfer fee F in {1, 3.6, 7} USD and the
  conversion c in {0, 0.10, 0.25}% of the amount, arriving at the next decision bar (1-day delay; earns nothing, usable nowhere); a move whose
  net amount would leave a leg under Hyperliquid's 10 USD minimum is not made. On arrival the Hyperliquid balance is re-split into UBTC spot
  worth half and a 1x BTC perp short of the same quantity (collateral the other half), trading only the change (both legs skipped when the
  change is under 10 USD), at spot 0.07% and perp 0.045% per side plus 1 bp slippage on each traded notional. The perp receives Hyperliquid
  funding (daily sums, credited at the next day's decision as the engine does; from 2023-05-12, no proxy before). Cash call: when the core's
  buy at a decision (after its 2% band, liquidity cap and minimum) exceeds the CEX.IO cash, the shortfall (plus F, grossed up for c and the
  unwind fees) is unwound pro rata from both legs, moved with F and c, and lands at the next decision bar; the core buys what CEX.IO cash allows
  now and the rest at the next decision if its target still asks for it (the missed core return is thereby charged). Range bids use CEX.IO cash
  only. Cash released by a target cut stays at CEX.IO until the next month start. UBTC = the Bitstamp price (no basis). Post-hoc deductions in
  points a year: venue hazard h x 0.5 x the mean share of the account at Hyperliquid, h in {1, 2, 5}%; UBTC peg risk as an expected loss
  hp x |m| x the mean UBTC share, m in {0, -5, -20}%, hp in {1, 2}% (the "one-day mark" read as realized when the peg breaks: an unwind at the
  mark). Benchmark V7ns (no carry), same window and size. Decision cell: h 2%, m -5% at hp 2% (hp 1% beside it), F 3.6 USD, c 0.10%: net >=
  +0.5 point a year, judged at 85 and at 250 USD (row states the sizes that meet it); window WHL 2023-05-12..2025-12-08; S3 kill-only.
D-D4-10 D4.4 FUNDING PROXY. Series: Binance BTCUSDT (lib.funding, to 2026-11-30), Hyperliquid (cache/b6_hl_funding.csv from lib.hl_funding;
  8-hourly prints of the 8-hour rate until 2023-06-07, hourly prints of the hourly rate after: daily sums are on one scale), Kraken PF
  (lib.kraken_funding, relativeFundingRate per hour, 2025-12-10 09:00 onward). Positive = longs pay shorts. Annualized carry = daily sum x 365
  (8-hour bucket sum x 1,095), in points. 8-hour buckets end at 00, 08, 16 UTC (an hourly print at hh:00 belongs to the bucket ending at the
  next boundary at or after hh:00). Metrics per venue and window: mean of (venue - Binance) daily, its SD, the 95th percentile of |difference|
  (daily and 8-hourly), the 2.5 / 97.5 percentiles of the signed difference, Pearson and Spearman correlation of daily funding. P&L: the
  reference design (D-D4-3) run with fund = Binance and fund = the venue's series (Binance before the venue's first day), same window, sizes
  85 (decision), 250, 1,000 USD; funding P&L in points a year = sum(daily funding / previous day's value) / years; the short's gain = the
  Binance run's arithmetic short-leg P&L in points a year (B6 split_pts total). Decision (per venue): |mean difference| <= 2 points a year and
  |funding P&L(venue) - funding P&L(Binance)| <= 0.10 x the short's gain (> 0 needed) -> Binance stays the proxy for that venue; otherwise
  venue funding is used where it exists and the gap is reported. Hyperliquid is decided on WHL (2023-05-12..2025-12-08), its S3 part (HL3) is
  kill-only. Kraken's history lies entirely inside S3 (KR3): reported, kill-only; it can contradict the proxy (label "contradicted in S3") but
  cannot support it (2.3). Register status: passed only if Hyperliquid meets the rule on WHL, is not contradicted on HL3 and Kraken is not
  contradicted on KR3; failed otherwise (the verdict states which venue's own funding is then used).
D-D4-11 D4.5 MONTE CARLO (port of goal_feasibility code/mc.py and mc2.py, scratch, read once). Series at 85 USD, fresh per window, hook (ii):
  V7ns; V7short_HL (goal_feasibility build_series: step 0.00001 BTC, 10 USD floor, basis, reserve, perp 0.045% + 2 bp, Hyperliquid funding,
  Binance before 2023-05-12); V7short_KRapp (step and minimum 0.0001 BTC, basis, reserve, 0.25% + 2 bp, Kraken funding from 2025-12-11,
  Binance before); BTC = the engine's daily close. Central scenario (mc2 'H1 central'): BTC forward median CAGR 15% by a drift shift d applied
  through each strategy's previous-day net exposure (long share - short share), timing haircut 50% (timing_k = mean r_k - mean e_k x mean
  r_BTC, subtracted x 0.5 daily); stationary bootstrap of joint days, mean block L = 60, 10,000 paths, 1,096 days (3 years), seed 7, start
  85 USD, no deposits; cliff drag 3.5 points a year while an account is under 52 USD (not for BTC); a fixed 1 USD on each resampled day on
  which the source day opened or closed the short (2 x 1 USD per episode), subtracted from the account. P(cliff) = share of paths whose
  account touches < 52 USD within the 3 years; worst-10% MaxDD = the 10th percentile of the 3-year peak-to-trough drawdown of the account
  value (no deposits; the TWR MaxDD of goal_feasibility, without drag or costs, printed beside it). Sources: each window's own days (the
  drift shift and the haircut computed on that source). Decision per short variant (B6 shared: the windows for any pass are S1 and S2):
  P(cliff) lower by >= 3 points AND worst-10% MaxDD shallower by >= 2 points with the S1 source and with the S2 source; neither improvement
  negative with either 2018-19 stress source (a reversal kills); both improvements > 0 with the S3 source (kill-only). The pooled S12
  source and IS are printed beside it (decide nothing). Pass for a variant -> its risk value is stated in the owner's goal card.
D-D4-12 DATA. Downloads none expected: Hyperliquid funding and OKX lending come from B6's caches (fetched through lib.hl_funding and B6's
  logged client); Kraken (lib.kraken_funding) and DVOL hourly (lib.deribit_dvol, the call B9 made) are in the scratch r2data cache; lib.dl
  logs any new request in out/downloads.jsonl.
D-D4-13 BORDERLINE (coordinator decision on A5). D4 uses no 2.7 registry event and no crash-day definition, so there is no borderline set to
  print (stated in RESULTS_D4.md).
D-D4-14 TRIALS. One registered trial per entry and listed arm: D4.1, D4.2-HAR, D4.2-DVOL, D4.3-a, D4.3-b, D4.4, D4.5 (family deterministic),
  each updated `ran` and then, where a decision rule exists and is decidable, `passed` or `failed`; one infrastructure key; one vault_open.
  sr is empty (no t), n = the number of engine runs of the arm.
D-D4-15 ABORTED ATTEMPT 1 (logged after it happened, 2.14). The first registered run (12:52-12:55 UTC) crashed in the D4.2 put-array
  construction (the array Black-Scholes function was called with scalars; the synthetic development pipeline did not build put arrays).
  100 of 420 engine runs had finished inside the worker processes; nothing was analysed, printed or inspected (the run log holds only
  run counts). Its 7 arm keys and its infrastructure key were marked `archived` with this note (the D5 / D6 precedent), the scalar case
  was fixed (bs_put1), the array builders were exercised on real inputs printing only event counts and NaN checks, and the batch was
  run again under new keys (the code hash changed). Nothing else changed.
"""
import os, sys, json, time, math, inspect, hashlib
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
from numba import njit
from zoneinfo import ZoneInfo
from scipy.special import ndtr
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib, lib_engine as LE, lib_stats as LS
import b6_short as B6

OUTD = os.path.join(lib.OUT, 'D4')
T = lib.T
NWORK = 2
LOGF = None
MC_SEED = 7
CAPS = (85., 250., 1000.)
NY = ZoneInfo('America/New_York')

WRUN = {'stress0': ('2018-01-01', '2019-12-31', 'zero'), 'stress10': ('2018-01-01', '2019-12-31', 'pay10'),
        'S1': ('2020-01-01', '2021-12-31', 'real'), 'S2': ('2022-01-01', '2025-12-08', 'real'), 'S3': ('2025-12-09', '2026-12-08', 'real'),
        'S12': ('2020-01-01', '2025-12-08', 'real'), 'IS': ('2018-01-01', '2025-12-08', 'zero'),
        'S1d': ('2021-03-24', '2021-12-31', 'real'), 'S12d': ('2021-03-24', '2025-12-08', 'real'),
        'WHL': ('2023-05-12', '2025-12-08', 'real'), 'HL3': ('2025-12-09', '2026-11-30', 'real'), 'KR3': ('2025-12-10', '2026-11-30', 'real')}
W_MAIN = ('stress0', 'S1', 'S2', 'S3', 'S12', 'IS')          # windows of D4.1 and D4.2-HAR (stress10 only changes the reference)
W_DVOL = ('S1d', 'S2', 'S3', 'S12d')

ARMS = [('D4.1', 'D4.1', 'instruments_venues-H13V'), ('D4.2-HAR', 'D4.2', 'instruments_venues-H5'), ('D4.2-DVOL', 'D4.2', 'instruments_venues-H5'),
        ('D4.3-a', 'D4.3', 'short_leg_small_venue-H5'), ('D4.3-b', 'D4.3', 'short_leg_small_venue-H5'), ('D4.4', 'D4.4', 'forward_data_plan-H7'),
        ('D4.5', 'D4.5', 'goal_feasibility-H5')]

ROLLS = (-.05, 0., .05, .10)
ETF_FEE = .0102
VRPS = (.10, .25, .40)
PUT_SPECS = {'atm': 1.0, 'otm': 0.9}
F_GRID = (1., 3.6, 7.); C_GRID = (0., .001, .0025)
HAZ = (.01, .02, .05); PEG_M = (0., -.05, -.20); PEG_H = (.01, .02)

def log(*a):
    s = time.strftime('%H:%M:%S') + ' ' + ' '.join(str(x) for x in a)
    print(s, flush=True)
    if LOGF:
        with open(LOGF, 'a') as f: f.write(s + '\n')

def code_files():
    fs = [os.path.join(HERE, f) for f in ('lib.py', 'lib_stats.py', 'lib_engine.py', 'b6_short.py', 'b_D4.py')]
    fs += [os.path.join(lib.SNAP, m + '.py') for m in ('magnitude', 'histstore', 'trials')] + [os.path.join(lib.FROZEN, 'reverse_bot_v7.py')]
    return fs

jsonable = B6.jsonable; tidy = B6.tidy

def secs(ix): return ((pd.DatetimeIndex(ix) - pd.Timestamp(0, tz='UTC')) // pd.Timedelta(seconds=1)).to_numpy().astype(np.int64)

# ===================================================================================================================== the D4 engine (D-D4-1)
D4_ENG_PATTERNS = [
    ('def engine_b6(H, L, C, Vo, Vd, E5, newday, day, s, e, nd, cap0, fm, ft, slip, eps, capd, caps, ws, bL, okb, share, Nb, rh0, dep, yld, SH, shs, fund, pf, X, pO, pV, DH, SM, YX, _minabs, _minbtc):',
     'def engine_d4(H, L, C, Vo, Vd, E5, newday, day, s, e, nd, cap0, fm, ft, slip, eps, capd, caps, ws, bL, okb, share, Nb, rh0, dep, yld, SH, shs, fund, pf, X, pO, pV, DH, SM, YX, _minabs, _minbtc, IA, IP, IEV, IBY, ISL, IUB, IFB, IFS, CA, CMS, CFH):'),
    # state
    ('    a_rpx = np.zeros(nd); a_upx = np.zeros(nd); a_rbs = np.zeros(nd); a_ubs = np.zeros(nd); a_fb = np.zeros(nd); a_fee = np.zeros(nd); a_cv = np.zeros(nd); a_lq = np.zeros(nd); a_ev = np.zeros(nd)\n',
     '    a_rpx = np.zeros(nd); a_upx = np.zeros(nd); a_rbs = np.zeros(nd); a_ubs = np.zeros(nd); a_fb = np.zeros(nd); a_fee = np.zeros(nd); a_cv = np.zeros(nd); a_lq = np.zeros(nd); a_ev = np.zeros(nd)\n'
     '    iu = 0.; hb_c = 0.; hb_u = 0.; hb_p = 0.; hb_pe = 0.; tr_h = 0.; tr_x = 0.; VH = 0.\n'
     '    d_iv = np.zeros(nd); d_ipx = np.zeros(nd); d_ifee = np.zeros(nd); d_iev = np.zeros(nd); d_hv = np.zeros(nd); d_hu = np.zeros(nd); d_tr = np.zeros(nd); d_tf = np.zeros(nd)\n'
     '    d_cvx = np.zeros(nd); d_hf = np.zeros(nd); d_hfund = np.zeros(nd); d_call = np.zeros(nd); d_mv = np.zeros(nd); d_mvh = np.zeros(nd); d_mvx = np.zeros(nd)\n'),
    # (2) carry: Hyperliquid funding at the day's first bar
    ('            if sq > 0:\n                fg = sq * C[t] * fund[t] * X[1] - sq * C[t] * X[0]; cash += fg; fdd[day[t]] += fg; a_fb[day[t]] += fg\n',
     '            if sq > 0:\n                fg = sq * C[t] * fund[t] * X[1] - sq * C[t] * X[0]; cash += fg; fdd[day[t]] += fg; a_fb[day[t]] += fg\n'
     '            if CA[0] > 0 and hb_p > 0:\n'
     '                fh_ = hb_p * C[t] * CFH[t]; hb_c += fh_; d_hfund[day[t]] += fh_\n'),
    # (2) carry: arrivals at the decision, re-split of the Hyperliquid balance
    ('        if newday[t] and E5[t] == E5[t]:\n            if not SH[t] and permh == 0: halt = 0\n',
     '        if IA[0] > 0 and IEV[t] > 0 and (IA[3] > 0 or not (newday[t] and E5[t] == E5[t])):\n'
     '            cash, iu = _INSEV(t, cash, iu, btc, q_, C, IA, IEV, IBY, ISL, IUB, IFB, IFS, d_ipx, d_ifee, d_iev, day[t])\n'
     '        if newday[t] and E5[t] == E5[t]:\n'
     '            if CA[0] > 0:\n'
     '                if tr_x > 0:\n'
     '                    cash += tr_x; d_mvx[day[t]] += tr_x; tr_x = 0.\n'
     '                if tr_h > 0:\n'
     '                    hb_c += tr_h; tr_h = 0.\n'
     '                    hb_c += hb_p * (hb_pe - C[t]); hb_pe = C[t]\n'
     '                    VH = hb_c + hb_u * C[t]; qt_ = VH / 2. / C[t]; du_ = qt_ - hb_u; dp_ = qt_ - hb_p\n'
     '                    if abs(du_) * C[t] >= CA[6] and abs(dp_) * C[t] >= CA[6]:\n'
     '                        if du_ > 0:\n'
     '                            fu_ = du_ * C[t] * (CA[3] + CA[5]); hb_c -= du_ * C[t] + fu_\n'
     '                        else:\n'
     '                            fu_ = -du_ * C[t] * (CA[3] + CA[5]); hb_c += -du_ * C[t] - fu_\n'
     '                        fp_ = abs(dp_) * C[t] * (CA[4] + CA[5]); hb_c -= fp_\n'
     '                        hb_u = qt_; hb_p = qt_; d_hf[day[t]] -= fu_ + fp_\n'
     '            if not SH[t] and permh == 0: halt = 0\n'),
    # target base includes the instrument leg and the carry
    ('            Wc = cash + (btc + q_) * C[t] + sq * (sent - C[t]) + (sq * (sent * po_ - C[t] * pO[t]) if X[15] > 0 else 0.); d_ = E5[t] * Wc',
     '            Wc = cash + (btc + q_) * C[t] + sq * (sent - C[t]) + (sq * (sent * po_ - C[t] * pO[t]) if X[15] > 0 else 0.) + iu * IP[t] + ((hb_c + hb_u * C[t] + hb_p * (hb_pe - C[t]) + tr_h + tr_x) if CA[0] > 0 else 0.); d_ = E5[t] * Wc'),
    # (2) carry: cash call when the core's buy exceeds the CEX.IO cash
    ('                if d_ > 0:\n                    d2 = min(d_, (cash - (M_ if X[2] > 0 else 0.)) / (1 + taker))\n                    if d2 < d_ - 1e-9: rs_ = 3\n                    d_ = d2\n',
     '                if d_ > 0:\n                    d2 = min(d_, (cash - (M_ if X[2] > 0 else 0.)) / (1 + taker))\n                    if d2 < d_ - 1e-9: rs_ = 3\n'
     '                    if CA[0] > 0 and d2 < d_ - 1e-9 and tr_x == 0.:\n'
     '                        hb_c += hb_p * (hb_pe - C[t]); hb_pe = C[t]; VH = hb_c + hb_u * C[t]\n'
     '                        if VH > 1e-9:\n'
     '                            s_ = (d_ - max(d2, 0.)) * (1 + taker); kf_ = (CA[3] + CA[4] + 2. * CA[5]) / 2.\n'
     '                            G_ = (s_ + CA[1]) / (1. - CA[2]) / (1. - kf_)\n'
     '                            if G_ >= VH - 2. * CA[6]: G_ = VH\n'
     '                            f_ = G_ / VH; du_ = f_ * hb_u; dp_ = f_ * hb_p\n'
     '                            fu_ = du_ * C[t] * (CA[3] + CA[5]); fp_ = dp_ * C[t] * (CA[4] + CA[5])\n'
     '                            hb_c += du_ * C[t] - fu_ - fp_; hb_u -= du_; hb_p -= dp_; d_hf[day[t]] -= fu_ + fp_\n'
     '                            M2_ = max(hb_c - hb_p * C[t], 0.)\n'
     '                            if f_ >= 1.: M2_ = max(hb_c, 0.); hb_u = 0.; hb_p = 0.\n'
     '                            hb_c -= M2_; cv_ = M2_ * CA[2]; ar_ = M2_ - cv_ - CA[1]\n'
     '                            d_cvx[day[t]] -= cv_; d_tf[day[t]] -= min(CA[1], M2_ - cv_); d_call[day[t]] += 1.; d_mv[day[t]] += 1.\n'
     '                            if ar_ > 0: tr_x = ar_\n'
     '                    d_ = d2\n'),
    # (2) carry: month-start move of the CEX.IO idle cash to Hyperliquid, after the core's decision
    ('                else:\n                    drs[dd] = 4\n',
     '                else:\n                    drs[dd] = 4\n'
     '            if IA[0] > 0 and IEV[t] > 0 and IA[3] <= 0:\n'
     '                cash, iu = _INSEV(t, cash, iu, btc, q_, C, IA, IEV, IBY, ISL, IUB, IFB, IFS, d_ipx, d_ifee, d_iev, day[t])\n'
     '            if CA[0] > 0 and CMS[t] > 0 and tr_h == 0.:\n'
     '                M3_ = cash - (M_ if X[2] > 0 else 0.)\n'
     '                if M3_ * (1. - CA[2]) - CA[1] >= 2. * CA[6]:\n'
     '                    cash -= M3_; cv_ = M3_ * CA[2]; tr_h = M3_ - cv_ - CA[1]\n'
     '                    d_cvx[day[t]] -= cv_; d_tf[day[t]] -= CA[1]; d_mv[day[t]] += 1.; d_mvh[day[t]] += M3_\n'),
    # the day-end value includes the instrument leg, the Hyperliquid balance and the cash in transit
    ('        v = cash + (btc + q_) * C[t] + sq * (sent - C[t]) + (bsm if X[15] > 0 else 0.); eq[day[t]] = v;',
     '        VH = hb_c + hb_u * C[t] + hb_p * (hb_pe - C[t])\n'
     '        d_iv[day[t]] = iu * IP[t]; d_hv[day[t]] = VH; d_hu[day[t]] = hb_u * C[t]; d_tr[day[t]] = tr_h + tr_x\n'
     '        v = cash + (btc + q_) * C[t] + sq * (sent - C[t]) + (bsm if X[15] > 0 else 0.) + iu * IP[t] + VH + tr_h + tr_x; eq[day[t]] = v;'),
    ('np.array(oe), np.array(oq), a_rpx, a_upx, a_rbs, a_ubs, a_fb, a_fee, a_cv, a_lq, a_ev)',
     'np.array(oe), np.array(oq), a_rpx, a_upx, a_rbs, a_ubs, a_fb, a_fee, a_cv, a_lq, a_ev, d_iv, d_ipx, d_ifee, d_iev, d_hv, d_hu, d_tr, d_tf, d_cvx, d_hf, d_hfund, d_call, d_mv, d_mvh, d_mvx)'),
]
D4_SIM_PATTERNS = [
    ('def simulate(', 'def simulate_d4(_X, _pO, _pV, _DH, _SM, _YX, _O, _IA, _IP, _IEV, _IBY, _ISL, _IUB, _IFB, _IFS, _CA, _CMS, _CFH, '),
    ("SH = (E5 <= p['short_below']) & np.isfinite(E5);",
     "SH = (E5 <= p['short_below']) & np.isfinite(E5); SH = SH if _O.get('SH') is None else _O['SH'](SH, I); E5 = E5 if _O.get('f') is None else _O['f'](E5, I);"),
    ('R = engine(', 'R = _ENG('),
    ("float(p['perp_cost']))", "float(p['perp_cost']), _X, _pO, _pV, _DH, _SM, _YX, float(_O.get('minabs', 10.)), float(_O.get('minbtc', 0.)), _IA, _IP, _IEV, _IBY, _ISL, _IUB, _IFB, _IFS, _CA, _CMS, _CFH)"),
    ('    (eq, xp, lt, lk, ls, lp, lq, lm, rr, rt, cash,', '    _XA = R[38:]; R = R[:38]\n    (eq, xp, lt, lk, ls, lp, lq, lm, rr, rt, cash,'),
    ('funding_total=float(fdd.sum()))', 'funding_total=float(fdd.sum()), XA=_XA)'),
]

@njit(cache=False)
def _insev(t, cash, iu, btc, q_, C, IA, IEV, IBY, ISL, IUB, IFB, IFS, d_ipx, d_ifee, d_iev, di_):
    """one instrument event at bar t (D-D-D4-1): 2 roll / 3 close settle the unit held at ISL; 1 open sizes iu = IA[1] x account / IUB, rounded
    down to the lot IA[2], capped at the cash (unless IA[3] > 0, the check mode); 1 / 2 buy at IBY. Fees IFB / IFS per unit."""
    ie_ = IEV[t]
    if (ie_ == 2. or ie_ == 3.) and iu > 0:
        cash += iu * ISL[t] - iu * IFS[t]; d_ipx[di_] += iu * ISL[t]; d_ifee[di_] -= iu * IFS[t]; d_iev[di_] = ie_
    if ie_ == 3.:
        iu = 0.
    if ie_ == 1.:
        Wd = cash + (btc + q_) * C[t]; iu = IA[1] * Wd / IUB[t]
        if IA[2] > 0:
            iu = np.floor(iu / IA[2] + 1e-9) * IA[2]
        if IA[3] <= 0 and iu * (IBY[t] + IFB[t]) > cash:
            iu = max(cash, 0.) / (IBY[t] + IFB[t])
            if IA[2] > 0:
                iu = np.floor(iu / IA[2] + 1e-9) * IA[2]
        if iu <= 0:
            iu = 0.; d_iev[di_] = 9.
    if (ie_ == 1. or ie_ == 2.) and iu > 0:
        cash -= iu * IBY[t] + iu * IFB[t]; d_ipx[di_] -= iu * IBY[t]; d_ifee[di_] -= iu * IFB[t]; d_iev[di_] = ie_
    return cash, iu

def _make_d4():
    es = inspect.getsource(LE.W7.engine.py_func)
    for group, pats in (('lib short', LE.SHORT_PATTERNS), ('B6', B6.ENG_B6_PATTERNS), ('D4', D4_ENG_PATTERNS)):
        for a, b in pats:
            if es.count(a) != 1: raise RuntimeError(f'{group} engine pattern count {es.count(a)}: {a[:90]!r}')
            es = es.replace(a, b)
    ns = dict(LE.W7.__dict__); ns['_INSEV'] = _insev; exec(compile(es, 'engine_d4', 'exec'), ns); eng = ns['engine_d4']
    ss = inspect.getsource(LE.W7.simulate)
    for a, b in D4_SIM_PATTERNS:
        if ss.count(a) != 1: raise RuntimeError(f'D4 simulate pattern count {ss.count(a)}: {a[:90]!r}')
        ss = ss.replace(a, b)
    ns2 = dict(LE.W7.__dict__); ns2['_ENG'] = eng; exec(compile(ss, 'simulate_d4', 'exec'), ns2)
    return ns2['simulate_d4'], es

SIMD4, ENGINE_D4_SRC = _make_d4()
XA_D4 = ['iv', 'ipx', 'ifee', 'iev', 'hv', 'hu', 'tr', 'tf', 'cvx', 'hf', 'hfund', 'call', 'mv', 'mvh', 'mvx']
XA_ALL = list(B6.XA_NAMES) + XA_D4

def _run_d4(Xv, ex='cex0', start='2018-01-01', capital=85., basis=False, rf=None, fund=None, SM=None, YX=None, O=None, INS=None, CAR=None, **kw):
    """the D4 engine. Xv: length-20 X (b6_short.X20); INS: dict IA, IP, IEV, IBY, ISL, IUB, IFB, IFS (instrument leg); CAR: dict CA, CMS, CFH"""
    B = LE.inputs(); SB = LE.short_bars(); n = len(SB['DH']); Z = SB['ZERO']
    pO = SB['PO'] if basis else Z; pV = SB['PV'] if basis else Z
    sm = np.ones(n) if SM is None else np.ascontiguousarray(SM, dtype=np.float64)
    yx = Z if YX is None else np.ascontiguousarray(YX, dtype=np.float64)
    rf_ = B['RF'] * 0. if rf is None else rf
    if INS is None: ia = np.zeros(4); ip = iev = iby = isl = ifb = ifs = Z; iub = _ONES()
    else: ia = INS['IA']; ip = INS['IP']; iev = INS['IEV']; iby = INS['IBY']; isl = INS['ISL']; iub = INS['IUB']; ifb = INS['IFB']; ifs = INS['IFS']
    if CAR is None: ca = np.zeros(8); cms = cfh = Z
    else: ca = CAR['CA']; cms = CAR['CMS']; cfh = CAR['CFH']
    return SIMD4(np.asarray(Xv, dtype=np.float64), pO, pV, SB['DH'], sm, yx, dict(O or {}), ia, ip, iev, iby, isl, iub, ifb, ifs, ca, cms, cfh, B['I'],
                 start=start, capital=capital, F=B['F'], trips=B['trips'][B6.TRIPS_OF[ex]], rf=rf_, exchange=ex,
                 funding=(B['FUND'] if fund is None else fund), P=B['P'], **kw)

run_d4 = lib.guarded(_run_d4)
_ONE = {}
def _ONES():
    if 'x' not in _ONE: _ONE['x'] = np.ones(len(LE.short_bars()['DH']))
    return _ONE['x']

# ===================================================================================================================== inputs (built in the parent before the pool forks)
G = {}

def nyse_closures_by_rule(y0=2014, y1=2027):
    """copy of b8_addons.nyse_closures_by_rule: NYSE full-day holidays by rule (weekdays)"""
    def nth(y, m, wd, n):
        d = pd.Timestamp(year=y, month=m, day=1); d += pd.Timedelta(days=(wd - d.weekday()) % 7); return d + pd.Timedelta(weeks=n - 1)
    def last(y, m, wd):
        d = pd.Timestamp(year=y, month=m, day=1) + pd.offsets.MonthEnd(0)
        while d.weekday() != wd: d -= pd.Timedelta(days=1)
        return d
    def easter(y):
        a = y % 19; b, c = divmod(y, 100); d, e = divmod(b, 4); f = (b + 8) // 25; g = (b - f + 1) // 3; h = (19 * a + b - d - g + 15) % 30
        i, k = divmod(c, 4); l = (32 + 2 * e + 2 * i - h - k) % 7; m = (a + 11 * h + 22 * l) // 451; mo, da = divmod(h + l - 7 * m + 114, 31)
        return pd.Timestamp(year=y, month=mo, day=da + 1)
    def obs(d, newyear=False):
        if d.weekday() == 5: return None if newyear else d - pd.Timedelta(days=1)
        if d.weekday() == 6: return d + pd.Timedelta(days=1)
        return d
    out = set()
    for y in range(y0, y1 + 1):
        for d in (obs(pd.Timestamp(year=y, month=1, day=1), True), nth(y, 1, 0, 3), nth(y, 2, 0, 3), easter(y) - pd.Timedelta(days=2), last(y, 5, 0),
                  obs(pd.Timestamp(year=y, month=6, day=19)) if y >= 2022 else None, obs(pd.Timestamp(year=y, month=7, day=4)), nth(y, 9, 0, 1), nth(y, 11, 3, 4),
                  obs(pd.Timestamp(year=y, month=12, day=25))):
            if d is not None: out.add(d.strftime('%Y-%m-%d'))
    return sorted(out)

def nyse_close_times(d0='2017-12-01', d1='2026-12-10'):
    hol = set(nyse_closures_by_rule(2017, 2027)); out = []
    for d in pd.date_range(d0, d1, freq='D'):
        if d.weekday() >= 5 or d.strftime('%Y-%m-%d') in hol: continue
        out.append(pd.Timestamp(year=d.year, month=d.month, day=d.day, hour=16, tz=NY).tz_convert('UTC'))
    return pd.DatetimeIndex(out)

def fund_daily_from_hourly(s): return s.resample('1D').sum()

def build_inputs(key_infra, synthetic_funding=False):
    B = LE.inputs(); I = B['I']; P = B['P']; idx = I['idx']; C = np.asarray(P.C, float); n = len(C)
    G['bt'] = secs(P.b.index); G['C'] = C; G['n'] = n
    FBN = B['FUND'].copy()
    st = pd.Series(-.10 / 365., index=pd.date_range('2017-12-31', '2019-12-30', freq='D', tz='UTC'))
    def stress(F): return pd.concat([st, F[F.index > st.index[-1]]]).sort_index()
    def filled(F, start): F = F[F.index >= T(start)]; return pd.concat([FBN[FBN.index < F.index[0]], F]).sort_index()
    h = pd.read_csv(B6.HL_CSV); hs = pd.Series(h.rate.values, index=pd.to_datetime(h.t, unit='ms', utc=True)).sort_index(); hs = hs[~hs.index.duplicated(keep='last')]
    kr = lib.kraken_funding(); kr = kr[~kr.index.duplicated(keep='last')].sort_index()
    if synthetic_funding:      # development only: synthetic stand-ins with the real time stamps
        rng = np.random.default_rng(3)
        hs = pd.Series(np.r_[np.full((hs.index < T('2023-06-08')).sum(), 1e-4), np.full((hs.index >= T('2023-06-08')).sum(), 1.25e-5)] * (1 + rng.standard_normal(len(hs))), index=hs.index)
        kr = pd.Series(1.25e-5 * (1 + rng.standard_normal(len(kr))), index=kr.index)
    hld = fund_daily_from_hourly(hs); hld = hld[hld.index >= T('2023-05-12')]
    krd = fund_daily_from_hourly(kr); krd = krd[krd.index >= T('2025-12-11')]
    FHL = filled(hld, '2023-05-12'); FKR = filled(krd, '2025-12-11')
    G['fund'] = {'bn|zero': FBN, 'bn|real': FBN, 'bn|pay10': stress(FBN), 'hl|zero': FHL, 'hl|real': FHL, 'hl|pay10': stress(FHL),
                 'kr|zero': FKR, 'kr|real': FKR, 'kr|pay10': stress(FKR)}
    G['hl_hourly'] = hs; G['kr_hourly'] = kr; G['hl_daily'] = hld
    bnr = lib.funding(); G['bn_raw'] = pd.Series(bnr.rate.values, index=bnr.index)
    if synthetic_funding:
        rng = np.random.default_rng(4); G['bn_raw'] = pd.Series(1e-4 * (1 + rng.standard_normal(len(bnr))), index=bnr.index)
    G['info_funding'] = dict(hl_first=str(hs.index[0]), hl_last=str(hs.index[-1]), hl_prints=int(len(hs)), kr_first=str(kr.index[0]), kr_last=str(kr.index[-1]),
                             kr_prints=int(len(kr)), bn_first=str(G['bn_raw'].index[0]), bn_last=str(G['bn_raw'].index[-1]), bn_prints=int(len(G['bn_raw'])))
    # carry funding per bar (Hyperliquid daily sums from 2023-05-12, zero before; credited at the next day's first bar, as simulate does)
    nd_ = np.flatnonzero(np.asarray(I['newday'])); dayb = np.asarray(I['day'])
    fv = hld.reindex(idx - pd.Timedelta(days=1)).fillna(0.).values; cfh = np.zeros(n); cfh[nd_] = fv[dayb[nd_]]; G['CFH'] = cfh
    # OKX lending x 0.9 (B6's construction)
    o = pd.read_csv(B6.OKX_CSV); os_ = pd.Series(o.lendingRate.values, index=pd.to_datetime(o.ts, unit='ms', utc=True)).sort_index()
    od = os_.resample('1D').mean().dropna(); G['rf_okx'] = od.reindex(idx).ffill().fillna(0.) * .9
    G['okx_info'] = dict(first=str(os_.index[0]), last=str(os_.index[-1]), rows=int(len(os_)))
    # ETF NAV per roll cell (D-D4-5)
    ct = nyse_close_times(); cb = np.searchsorted(G['bt'], secs(ct), side='right') - 1
    ok = cb >= 0; ct = ct[ok]; cb = cb[ok]
    uq = np.r_[True, np.diff(cb) > 0]; n_dup = int((~uq).sum()); ct = ct[uq]; cb = cb[uq]          # a close whose bar repeats the previous one (data gap) is dropped
    S = C[cb]; rf = lib.rf(); rf.index = rf.index.normalize()
    rfk = rf.reindex(pd.DatetimeIndex(ct).normalize(), method='ffill').ffill().fillna(0.).values
    days = np.r_[0., np.diff(secs(ct)) / 86400.]
    G['etf'] = dict(ct=ct, cb=cb, S=S, nav={})
    for c in ROLLS:
        g = np.ones(len(S)); g[1:] = 1. - (S[1:] / S[:-1] - 1.) + (rfk[:-1] + c - ETF_FEE) * days[1:] / 365.
        G['etf']['nav'][c] = 100. * np.cumprod(g)
    G['etf_info'] = dict(closes=int(len(ct)), first=str(ct[0]), last=str(ct[-1]), rf_last=str(rf.index[-1].date()), missing_exact=int((G['bt'][cb] != secs(ct)).sum()), dropped_repeat_bar=n_dup)
    # IV inputs per bar (D-D4-6)
    s, sw = lib.sigma_hat(key=key_infra); G['switch_date'] = str(pd.Timestamp(sw).date())
    G['iv_har'] = np.nan_to_num(LE.bar_of_day(s.reindex(idx)), nan=np.nan) * np.sqrt(365.)
    dv = lib.deribit_dvol('3600', '2021-03-24', '2026-12-08').close.astype(float).dropna()
    avail = secs(dv.index) + 3600; j = np.searchsorted(avail, G['bt'], side='right') - 1
    ivd = np.where(j >= 0, dv.values[np.clip(j, 0, None)] / 100., np.nan); G['iv_dvol'] = ivd
    G['dvol_info'] = dict(first=str(dv.index[0]), last=str(dv.index[-1]), rows=int(len(dv)))
    return G

# ===================================================================================================================== instrument arrays (D-D4-5, D-D4-6)
def decision_bars(start):
    B = LE.inputs(); P = B['P']; I = B['I']
    E5, s = P.E5(start); SH = (E5 <= LE.W7.CONFIG['short_below']) & np.isfinite(E5)
    dec = np.flatnonzero(np.asarray(I['newday']) & np.isfinite(E5)); dec = dec[dec >= s]
    return dec, SH[dec], s

def etf_arrays(start, c):
    n = G['n']; dec, shd, s = decision_bars(start); E = G['etf']; cb = E['cb']; nav = E['nav'][c]
    IP = np.zeros(n); IEV = np.zeros(n); IBY = np.zeros(n); ISL = np.zeros(n)
    k0 = np.searchsorted(cb, s, side='left')
    last = np.searchsorted(cb, np.arange(n), side='right') - 1
    IP[:] = np.where(last >= 0, nav[np.clip(last, 0, None)], 0.)
    held = False; ep = []
    for k in range(k0, len(cb)):
        j = np.searchsorted(dec, cb[k], side='left') - 1          # the latest decision bar strictly before the close bar
        want = bool(shd[j]) if j >= 0 else False
        if want and not held:
            IEV[cb[k]] = 1.; IBY[cb[k]] = nav[k]; held = True; ep.append([k, None])
        elif held and not want:
            IEV[cb[k]] = 3.; ISL[cb[k]] = nav[k]; held = False; ep[-1][1] = k
    IP[:s] = 0.
    IUB = np.where(IP > 0, IP, 1.); fee = 2e-4 * IUB
    return dict(IA=np.array([1., .5, 0., 0.]), IP=IP, IEV=IEV, IBY=IBY, ISL=ISL, IUB=IUB, IFB=fee, IFS=fee), ep

def bs_put(S, K, T_, sig):
    S = np.asarray(S, float); K = np.asarray(K, float) * np.ones_like(S); T_ = np.asarray(T_, float) * np.ones_like(S); sig = np.asarray(sig, float) * np.ones_like(S)
    out = np.maximum(K - S, 0.)
    m = (T_ > 0) & (sig > 0) & np.isfinite(sig)
    v = sig[m] * np.sqrt(T_[m]); d1 = (np.log(S[m] / K[m]) + .5 * v * v) / v; d2 = d1 - v
    out[m] = K[m] * ndtr(-d2) - S[m] * ndtr(-d1)
    return out

def bs_put1(S, K, T_, sig):
    """scalar Black-Scholes put (the aborted attempt 1 called the array version with scalars, D-D4-15)"""
    return float(bs_put(np.array([float(S)]), K, T_, sig)[0])

def opt_fee(S, px, rate): return float(min(rate * float(S), .125 * float(px)))

def put_arrays(start, spec, ivk, lot):
    """ivk: ('har', vrp) or ('dvol', None); lot: 0.01 or 0 (divisible). Marks: IP at a pure open bar = the price paid; between events the
    Black-Scholes value; at a sale / settlement / roll bar = the old unit's value (ISL), which the core's decision at that bar sees before the
    after-decision event slot sells it; a rolled unit is marked from the next bar."""
    n = G['n']; C = G['C']; bt = G['bt']; dec, shd, s = decision_bars(start); mny = PUT_SPECS[spec]
    iv = G['iv_har'] * (1. + ivk[1]) if ivk[0] == 'har' else G['iv_dvol']
    IP = np.zeros(n); IEV = np.zeros(n); IBY = np.zeros(n); ISL = np.zeros(n); IFB = np.zeros(n); IFS = np.zeros(n)
    TEN = 30 * 86400; YR = 365. * 86400; st = dict(held=False, K=0., texp=0, te=-1, tb=-1); segs = []; stats = dict(buys=0, rolls=0, sells=0, expiries=0, no_iv=0)
    def buy(t):
        st['K'] = mny * C[t]; st['texp'] = bt[t] + TEN; st['te'] = int(np.searchsorted(bt, st['texp'], side='left')); st['tb'] = t
        pr = bs_put1(C[t], st['K'], TEN / YR, iv[t]); IBY[t] = pr; IFB[t] = float(opt_fee(C[t], pr, 3e-4)); stats['buys'] += 1
    def end(t, pr, rate):
        segs.append((st['tb'], t, st['K'], st['texp'])); ISL[t] = pr; IFS[t] = float(opt_fee(C[t], pr, rate)); IP[t] = pr
    for t, on in zip(dec, shd):
        if st['held'] and st['te'] < t:                               # expired at a bar before this decision (data gap)
            te = st['te']; IEV[te] = 3.; end(te, max(st['K'] - C[te], 0.), 1.5e-4); st['held'] = False; stats['expiries'] += 1
        if st['held'] and st['te'] == t:                              # expiry at this decision: settle, then roll if V7 is still short
            end(t, max(st['K'] - C[t], 0.), 1.5e-4); stats['expiries'] += 1
            if on and np.isfinite(iv[t]): IEV[t] = 2.; buy(t); stats['rolls'] += 1
            else: IEV[t] = 3.; st['held'] = False
            continue
        if st['held'] and not on:
            pr = bs_put1(C[t], st['K'], (st['texp'] - bt[t]) / YR, iv[t]) if np.isfinite(iv[t]) else max(st['K'] - C[t], 0.)
            IEV[t] = 3.; end(t, pr, 3e-4); st['held'] = False; stats['sells'] += 1
        elif not st['held'] and on:
            if np.isfinite(iv[t]): IEV[t] = 1.; buy(t); IP[t] = IBY[t]; st['held'] = True
            else: stats['no_iv'] += 1
    if st['held']:
        if st['te'] < n:
            te = st['te']; IEV[te] = 3.; end(te, max(st['K'] - C[te], 0.), 1.5e-4); stats['expiries'] += 1
        else: segs.append((st['tb'], n, st['K'], st['texp']))
    for a_, b_, K_, tx in segs:
        r = np.arange(a_ + 1, b_)
        if not len(r): continue
        ivr = pd.Series(iv[r]).ffill().bfill().values
        IP[r] = bs_put(C[r], K_, (tx - bt[r]) / YR, ivr)
    return dict(IA=np.array([1., .5, float(lot), 0.]), IP=IP, IEV=IEV, IBY=IBY, ISL=ISL, IUB=C.copy(), IFB=IFB, IFS=IFS), stats

def short_as_instrument(start):
    """check of D-D4-1: a linear short as a long instrument (IP = 2 S_open - S), opened and closed at V7's decision bars before the core's
    decision (IA[3] = 1: the perp's own order, no cash cap), lot 0.00001 BTC, no fees"""
    n = G['n']; C = G['C']; dec, shd, s = decision_bars(start)
    IP = np.zeros(n); IEV = np.zeros(n); IBY = np.zeros(n); ISL = np.zeros(n); held = False; t0 = -1
    for t, on in zip(dec, shd):
        if held and not on:
            IEV[t] = 3.; ISL[t] = 2 * C[t0] - C[t]; IP[t0:t] = 2 * C[t0] - C[t0:t]; held = False
        elif not held and on:
            t0 = t; IEV[t] = 1.; IBY[t] = C[t]; held = True
    if held: IP[t0:] = 2 * C[t0] - C[t0:]
    Z = np.zeros(n)
    return dict(IA=np.array([1., .5, 1e-5, 1.]), IP=IP, IEV=IEV, IBY=IBY, ISL=ISL, IUB=C.copy(), IFB=Z, IFS=Z)

def carry_arrays(start, F, c, costs=True):
    n = G['n']; dec, shd, s = decision_bars(start); bt = G['bt']
    d = pd.DatetimeIndex(pd.to_datetime(bt[dec], unit='s', utc=True)); mk = d.year * 12 + d.month
    first = np.r_[True, mk[1:] != mk[:-1]]; first[0] = d[0].day == 1     # the window's first month counts only if it starts on its 1st
    cms = np.zeros(n); cms[dec[first]] = 1.
    CA = np.array([1., F, c, .0007, .00045, .0001, 10., 0.]) if costs else np.array([1., 0., 0., 0., 0., 0., 0., 0.])
    return dict(CA=CA, CMS=cms, CFH=(G['CFH'] if costs else np.zeros(n)))

# ===================================================================================================================== designs
def min_core(cap): return LE.min_rule_X(cap)
X20 = B6.X20
X_HL = dict(LOT=.00001, MINBTC=0., MINUSD=10., BASIS=1., RESERVE=1.)

def design(name, wm, cap):
    """name -> run arguments; wm = funding mode of the window (zero, pay10, real)"""
    if name == 'v7ns': return dict(X=X20(), kw=dict(short=0.), O=min_core(cap))
    if name in ('ref', 'ref_bn', 'ref_kr'):
        v = {'ref': 'hl', 'ref_bn': 'bn', 'ref_kr': 'kr'}[name]
        return dict(X=X20(**X_HL), kw=dict(perp_cost=.00045 + .0001), fund=f'{v}|{wm}', O=min_core(cap), basis=True)
    if name == 'gf_hl': return dict(X=X20(**X_HL), kw=dict(perp_cost=.00045 + .0002), fund=f'hl|{wm}', O=min_core(cap), basis=True)
    if name == 'gf_kr': return dict(X=X20(LOT=.0001, MINBTC=.0001, MINUSD=0., BASIS=1., RESERVE=1.), kw=dict(perp_cost=.0025 + .0002), fund=f'kr|{wm}', O=min_core(cap), basis=True)
    if name.startswith('etf|'): return dict(X=X20(), kw=dict(short=0.), O=min_core(cap), INS=('etf', float(name.split('|')[1])))
    if name.startswith('put|'):
        _, spec, ivn, lot = name.split('|'); ivk = ('dvol', None) if ivn == 'dvol' else ('har', float(ivn))
        return dict(X=X20(), kw=dict(short=0.), O=min_core(cap), INS=('put', spec, ivk, .01 if lot == 'lot' else 0.))
    if name == 'okx': return dict(X=X20(), kw=dict(short=0., haircut=0.), O=min_core(cap), rf='okx')
    if name.startswith('carry|'):
        _, F, c = name.split('|'); return dict(X=X20(), kw=dict(short=0.), O=min_core(cap), CAR=(float(F), float(c)))
    raise KeyError(name)

def resolve(d, start):
    k = dict(ex='cex0', basis=d.get('basis', False), O=dict(d.get('O', {})), **d['kw'])
    if d.get('fund'): k['fund'] = G['fund'][d['fund']]
    if d.get('rf') == 'okx': k['rf'] = G['rf_okx']
    info = None
    if d.get('INS'):
        x = d['INS']
        if x[0] == 'etf': k['INS'], info = etf_arrays(start, x[1])
        else: k['INS'], info = put_arrays(start, x[1], x[2], x[3])
    if d.get('CAR'): k['CAR'] = carry_arrays(start, *d['CAR'])
    return k, info

# ===================================================================================================================== compact results
def compact(r, a, b):
    I = LE.inputs()['I']; idx = I['idx']; D = r['days']
    A = pd.DataFrame({nm: r['XA'][i] for i, nm in enumerate(XA_ALL)}, index=idx).reindex(D.index)
    price = A.rpx + A.upx - A.upx.shift(1).fillna(0.); basis = A.rbs + A.ubs - A.ubs.shift(1).fillna(0.)
    ipnl = A.ipx + A.ifee + A.iv - A.iv.shift(1).fillna(0.)
    m = (D.index >= a) & (D.index <= b)
    sl = pd.DataFrame(dict(price=price, fund_borrow=A.fb, fees=A.fee, conversion=A.cv, basis=basis, liq_fee=A.lq))[m]
    ins = pd.DataFrame(dict(pnl=ipnl, mark=A.iv, flow=A.ipx, fee=A.ifee, ev=A.iev))[m]
    car = A[['hv', 'hu', 'tr', 'tf', 'cvx', 'hf', 'hfund', 'call', 'mv', 'mvh', 'mvx']][m]
    L = r['L']; L = L[(L.time >= a) & (L.time < b + pd.Timedelta(days=1))]
    return dict(value=D.value[m].astype(float), short_btc=D.short_btc[m].astype(float), cash=D.cash[m].astype(float), btc=D.btc[m].astype(float),
                sl=sl, ev=A.ev[m].astype(int), ins=ins, car=car, interest=float(D.interest[m].sum()),
                orders=dict(core=int((L.track == 'CORE').sum()), bid=int((L.track == 'BID').sum()), short=int((L.track == 'SHORT').sum())))

# ===================================================================================================================== providers
def _worker_run(task):
    key, name, w, cap = task
    a, b, wm = WRUN[w]; d = design(name, wm, cap); k, info = resolve(d, a)
    r = run_d4(d['X'], start=a, capital=cap, key=key, **k)
    c = compact(r, T(a), T(b)); c['info'] = info if not isinstance(info, list) else dict(etf_episodes=len(info))
    return (name, w, cap), c

class Real:
    synthetic = False
    def run_all(self, tasks):
        out = {}
        if NWORK > 1 and len(tasks) > 4:
            import multiprocessing as mp
            with mp.get_context('fork').Pool(NWORK) as pool:
                for i, (k, v) in enumerate(pool.imap_unordered(_worker_run, tasks, chunksize=2)):
                    out[k] = v
                    if (i + 1) % 50 == 0: log(f'  runs {i + 1}/{len(tasks)}')
        else:
            for t in tasks: k, v = _worker_run(t); out[k] = v
        return out

class Synthetic:
    """development only (2.13): synthetic engine paths (stationary bootstrap of demeaned V7ns returns), synthetic short, instrument and carry
    accumulators with the right shapes; prints only synthetic numbers"""
    synthetic = True
    def __init__(self, seed=7):
        I = LE.inputs()['I']; self.idx = I['idx']; self.seed = seed
        bv = LE.daily_value(LE.bench('V7ns', 85., 'cex0')).pct_change().dropna()
        self.core = pd.Series(lib.synthetic(bv.values, n=len(self.idx), seed=seed, mean_block=20), index=self.idx)
        rng = np.random.default_rng(seed); sh = np.zeros(len(self.idx), bool); st = False
        for i in range(len(sh)):
            if st and rng.random() < 1 / 25: st = False
            elif not st and rng.random() < 1 / 75: st = True
            sh[i] = st
        self.sh = sh
        bt = lib.synthetic(np.log(LE.engine_close()).diff().dropna().values, n=len(self.idx), seed=seed + 1, mean_block=20)
        self.px = pd.Series(10000. * np.exp(np.cumsum(bt)), index=self.idx)
    def run_all(self, tasks):
        out = {}
        for key, name, w, cap in tasks:
            lib.register().require(key); out[(name, w, cap)] = self.one(name, w, cap)
        return out
    def one(self, name, w, cap):
        a, b, wm = WRUN[w]; m = (self.idx >= T(a)) & (self.idx <= T(b)); ix = self.idx[m]; nd = int(m.sum())
        rng = np.random.default_rng(int(hashlib.sha256(f'{name}|{w}|{cap}'.encode()).hexdigest()[:8], 16))
        core = self.core[m].values + rng.standard_normal(nd) * 3e-4; sh = self.sh[m]; px = self.px[m].values
        has_short = name in ('ref', 'ref_bn', 'ref_kr', 'gf_hl', 'gf_kr'); has_ins = name.startswith(('etf', 'put')); has_car = name.startswith('carry')
        v = np.empty(nd); val = cap; q = 0.; ev = np.zeros(nd, int); sp = np.zeros(nd); fb = np.zeros(nd); fe = np.zeros(nd)
        iev = np.zeros(nd); ipnl = np.zeros(nd); mark = np.zeros(nd)
        for i in range(nd):
            dp = (px[i] / px[i - 1] - 1) if i else 0.
            r_ = core[i]
            if (has_short or has_ins) and q > 0:
                pl = -q * px[i - 1] * dp * (0.6 if has_ins else 1.); sp[i] = pl if has_short else 0.; ipnl[i] = pl if has_ins else 0.
                fb[i] = q * px[i] * rng.normal(1e-4, 1e-4) if has_short else 0.
                val += pl + fb[i]
            val *= (1 + r_)
            if q > 0 and not sh[i]: ev[i] = 5; iev[i] = 3.; fe[i] = -q * px[i] * 5e-4; val += fe[i]; q = 0.
            elif q == 0 and sh[i] and (has_short or has_ins): q = .5 * val / px[i]; ev[i] = 4; iev[i] = 1.; fe[i] = -q * px[i] * 5e-4; val += fe[i]
            if has_car: val -= 0.002 if i % 30 == 0 else 0.
            v[i] = val; mark[i] = q * px[i] * .05 if has_ins else 0.
        sl = pd.DataFrame(dict(price=sp, fund_borrow=fb, fees=fe if has_short else 0. * fe, conversion=0. * sp, basis=0. * sp, liq_fee=0. * sp), index=ix)
        ins = pd.DataFrame(dict(pnl=ipnl + (fe if has_ins else 0.), mark=mark, flow=-np.abs(fe) * 50 if has_ins else 0. * fe, fee=fe if has_ins else 0. * fe, ev=iev if has_ins else 0. * iev), index=ix)
        hv = np.where(has_car, .4 * v, 0.); car = pd.DataFrame(dict(hv=hv, hu=hv / 2, tr=0. * v, tf=np.where(has_car & (np.arange(nd) % 30 == 0), -3.6, 0.), cvx=0. * v,
                                                                   hf=0. * v, hfund=hv * 1e-4, call=0. * v, mv=np.where(np.arange(nd) % 30 == 0, 1., 0.) if has_car else 0. * v,
                                                                   mvh=0. * v, mvx=0. * v), index=ix)
        return dict(value=pd.Series(v, index=ix), short_btc=pd.Series(np.where(has_short, .01, 0.) * sh, index=ix), cash=pd.Series(v * .5, index=ix),
                    btc=pd.Series(v * .5 / px, index=ix), sl=sl, ev=pd.Series(ev if has_short else 0 * ev, index=ix), ins=ins, car=car, interest=0.,
                    orders=dict(core=100, bid=50, short=int((ev > 0).sum())), info=None)

# ===================================================================================================================== task lists
def tasks_all(K, Kinfra):
    t = []
    def add(key, name, ws, caps):
        for w in ws:
            for c in caps: t.append((key, name, w, c))
    add(Kinfra, 'v7ns', ('stress0', 'S1', 'S2', 'S3', 'S12', 'IS', 'S1d', 'S12d', 'WHL'), CAPS)
    add(Kinfra, 'ref', ('stress0', 'stress10', 'S1', 'S2', 'S3', 'S12', 'IS', 'S1d', 'S12d'), CAPS)
    for c in ROLLS: add(K['D4.1'], f'etf|{c}', W_MAIN, CAPS)
    for spec in PUT_SPECS:
        for vrp in VRPS:
            add(K['D4.2-HAR'], f'put|{spec}|{vrp}|lot', W_MAIN, CAPS); add(K['D4.2-HAR'], f'put|{spec}|{vrp}|div', W_MAIN, (85., 1000.))
        add(K['D4.2-DVOL'], f'put|{spec}|dvol|lot', W_DVOL, CAPS); add(K['D4.2-DVOL'], f'put|{spec}|dvol|div', W_DVOL, (85., 1000.))
    add(K['D4.3-a'], 'okx', ('S2', 'S3'), CAPS)
    for F in F_GRID:
        for c in C_GRID: add(K['D4.3-b'], f'carry|{F}|{c}', ('WHL', 'S3'), (85., 250.))
    add(K['D4.4'], 'ref_bn', ('WHL', 'HL3', 'KR3'), CAPS); add(K['D4.4'], 'ref', ('WHL', 'HL3'), CAPS); add(K['D4.4'], 'ref_kr', ('KR3',), CAPS)
    add(K['D4.5'], 'v7ns', ('stress0', 'S1', 'S2', 'S3', 'S12', 'IS'), (85.,))
    for nm in ('gf_hl', 'gf_kr'): add(K['D4.5'], nm, ('stress0', 'stress10', 'S1', 'S2', 'S3', 'S12', 'IS'), (85.,))
    seen = set(); out = []
    for x in t:
        if x[1:] in seen: continue
        seen.add(x[1:]); out.append(x)
    return out

# ===================================================================================================================== shared measures
rets = B6.rets; mets = B6.mets; gain_pts = B6.gain_pts; split_pts = B6.split_pts; worst_episode = B6.worst_episode

def ref_w(w): return 'stress0' if w in ('stress0', 'stress10') else w
def arm_w(w): return 'stress0' if w in ('stress0', 'stress10') else w

def kept(g, gr):
    return (g / gr) if (gr is not None and np.isfinite(gr) and gr > 0 and np.isfinite(g)) else None

def readings(g, gr, bar):
    """D-D-D4-3 readings of a share bar when the reference gain is not positive (decide nothing)"""
    out = dict(ratio=(g / gr if gr and np.isfinite(gr) and gr != 0 else None))
    out['b62_convention'] = bool(np.isfinite(g) and np.isfinite(gr) and g >= gr - (1 - bar) * abs(gr))
    return out

def ins_episodes(c):
    """instrument-leg episodes from its event codes: open (1) .. close (3); P&L incl. rolls, % of the value before the open"""
    ev = c['ins'].ev.values; pnl = c['ins'].pnl.values; val = c['value'].values; out = []; op = None
    for i, e in enumerate(ev):
        if e == 1 and op is None: op = i
        elif e == 3 and op is not None:
            v0 = val[op - 1] if op > 0 else val[0]; p = float(pnl[op:i + 1].sum()); out.append(dict(open=str(c['value'].index[op].date()), close=str(c['value'].index[i].date()), pnl=p, pct=p / v0 * 100)); op = None
    if op is not None:
        v0 = val[op - 1] if op > 0 else val[0]; p = float(pnl[op:].sum()); out.append(dict(open=str(c['value'].index[op].date()), close=None, pnl=p, pct=p / v0 * 100))
    return out

def ins_pts(c):
    prev = c['value'].shift(1); prev.iloc[0] = c['value'].iloc[0]; yrs = max(len(c['value']) - 1, 1) / 365.
    return float((c['ins'].pnl / prev).sum() / yrs * 100)

# ===================================================================================================================== D4.1
def run_d41(R):
    out = dict(cells={}, tracking={})
    for c in ROLLS:
        for w in W_MAIN + ('stress10',):
            for cap in CAPS:
                ca = R[(f'etf|{c}', arm_w(w), cap)]; cv = R[('v7ns', arm_w(w), cap)]; cr = R[('ref', w, cap)]
                g, gr = gain_pts(ca, cv), gain_pts(cr, cv); eps = ins_episodes(ca)
                out['cells'][f'{c}|{w}|{int(cap)}'] = dict(gain=g, gain_ref=gr, kept=kept(g, gr), readings=readings(g, gr, .7),
                                                         worst_episode=(min(e['pct'] for e in eps) if eps else 0.), episodes=len(eps), leg_pts=ins_pts(ca),
                                                         maxdd=mets(rets(ca).values)['maxdd'], maxdd_v7ns=mets(rets(cv).values)['maxdd'], maxdd_ref=mets(rets(cr).values)['maxdd'],
                                                         cagr=mets(rets(ca).values)['cagr'], cagr_v7ns=mets(rets(cv).values)['cagr'], cagr_ref=mets(rets(cr).values)['cagr'],
                                                         ref_worst_episode=worst_episode(cr)[0], ref_leg_pts=split_pts(cr)['total'])
    # tracking gap vs a constant -1x, per episode (NAV vs index between the open and the close of each ETF episode), per roll cell, 85 USD S12 path
    E = G.get('etf')
    if E is not None and not G.get('synthetic'):
        for c in ROLLS:
            _, ep = etf_arrays(WRUN['IS'][0], c); nav = E['nav'][c]; S = E['S']; gaps = []
            for k0, k1 in ep:
                if k1 is None: continue
                gaps.append((nav[k1] / nav[k0] - 1) - (-(S[k1] / S[k0] - 1)))
            gaps = np.array(gaps) * 100
            out['tracking'][str(c)] = dict(episodes=int(len(gaps)), mean=float(gaps.mean()) if len(gaps) else None, median=float(np.median(gaps)) if len(gaps) else None,
                                           p05=float(np.percentile(gaps, 5)) if len(gaps) else None, p95=float(np.percentile(gaps, 95)) if len(gaps) else None)
    return out

# ===================================================================================================================== D4.2
def run_d42(R):
    out = dict(cells={}, decision={})
    def cell(nm, w, cap):
        ca = R[(nm, arm_w(w), cap)]; cv = R[('v7ns', arm_w(w), cap)]; cr = R[('ref', w, cap)]
        g, gr = gain_pts(ca, cv), gain_pts(cr, cv); eps = ins_episodes(ca); yrs = max(len(ca['value']) - 1, 1) / 365.
        flow = ca['ins'].flow; prem = float(-flow[flow < 0].sum()); recv = float(flow[flow > 0].sum()); fee = float(-ca['ins'].fee.sum())
        ev = ca['ins'].ev
        return dict(gain=g, gain_ref=gr, kept=kept(g, gr), readings=readings(g, gr, .5), worst_episode=(min(e['pct'] for e in eps) if eps else 0.),
                    episodes=len(eps), skipped_lot=int((ev == 9).sum()), premium_usd_yr=prem / yrs, premium_pct_yr=prem / yrs / float(ca['value'].mean()) * 100,
                    received_usd_yr=recv / yrs, fees_usd_yr=fee / yrs, leg_pts=ins_pts(ca), cagr=mets(rets(ca).values)['cagr'], maxdd=mets(rets(ca).values)['maxdd'],
                    cagr_v7ns=mets(rets(cv).values)['cagr'], maxdd_v7ns=mets(rets(cv).values)['maxdd'], info=ca.get('info'))
    for spec in PUT_SPECS:
        for vrp in VRPS:
            for lot, caps in (('lot', CAPS), ('div', (85., 1000.))):
                for w in W_MAIN + ('stress10',):
                    for cap in caps: out['cells'][f'{spec}|{vrp}|{lot}|{w}|{int(cap)}'] = cell(f'put|{spec}|{vrp}|{lot}', w, cap)
        for lot, caps in (('lot', CAPS), ('div', (85., 1000.))):
            for w in W_DVOL:
                for cap in caps: out['cells'][f'{spec}|dvol|{lot}|{w}|{int(cap)}'] = cell(f'put|{spec}|dvol|{lot}', w, cap)
    for spec in PUT_SPECS:
        c1 = out['cells'][f'{spec}|0.25|lot|S1|1000']
        st = [out['cells'][f'{spec}|0.25|lot|{w}|1000'] for w in ('stress0', 'stress10')]; s3 = out['cells'][f'{spec}|0.25|lot|S3|1000']
        s2 = out['cells'][f'{spec}|0.25|lot|S2|1000']; s12 = out['cells'][f'{spec}|0.25|lot|S12|1000']
        if c1['kept'] is None:
            d = dict(status='not decidable', listed=False, note='not decidable on S1 (no gain to keep): the S1 reference gain is %.2f CAGR points' % c1['gain_ref'])
        else:
            met = c1['kept'] >= .5
            st_kill = any(x['kept'] is not None and x['kept'] < 0 for x in st)
            s3_kill = (s3['kept'] is None and s3['gain'] <= 0) or (s3['kept'] is not None and s3['kept'] <= 0)
            d = dict(status='met' if met and not st_kill and not s3_kill else 'not met', listed=bool(met and not st_kill and not s3_kill), kept=c1['kept'],
                     stress_killed=st_kill, s3_killed=s3_kill)
        d.update(S1=dict(gain=c1['gain'], gain_ref=c1['gain_ref'], readings=c1['readings']), S2_kept=s2['kept'], S12_kept=s12['kept'],
                 stress_kept=[x['kept'] for x in st], S3_kept=s3['kept'])
        out['decision'][spec] = d
    return out

# ===================================================================================================================== D4.3
def mark_day(c, day='2023-03-11', mark=-.12):
    v = c['value'].copy(); dd = T(day)
    if dd in v.index: v.loc[dd] = v.loc[dd] + mark * float(c['cash'].loc[dd])
    return v

def run_d43a(R):
    out = dict(cells={})
    for w in ('S2', 'S3'):
        for cap in CAPS:
            ca = R[('okx', w, cap)]; cv = R[('v7ns', w, cap)]
            g = gain_pts(ca, cv); cs = float((ca['cash'] / ca['value']).mean())
            vm = mark_day(ca); rm = vm.pct_change().dropna()
            cell = dict(gross=g, cash_share=cs, interest_usd=ca['interest'], net={str(h): g - h * .5 * cs * 100 for h in HAZ},
                        maxdd=mets(rets(ca).values)['maxdd'], maxdd_marked=mets(rm.values)['maxdd'], worst_day_marked=float(rm.min() * 100), worst_day=float(rets(ca).min() * 100),
                        maxdd_v7ns=mets(rets(cv).values)['maxdd'], cagr=mets(rets(ca).values)['cagr'], cagr_v7ns=mets(rets(cv).values)['cagr'])
            out['cells'][f'{w}|{int(cap)}'] = cell
    dec = {}
    for cap in (85., 250.):
        n2 = out['cells'][f'S2|{int(cap)}']['net']['0.02']; n3 = out['cells'][f'S3|{int(cap)}']['net']['0.02']
        dec[int(cap)] = dict(net_h2=n2, met=bool(n2 >= .5), s3_net_h2=n3, s3_killed=bool(n2 >= .5 and n3 <= 0), holds=bool(n2 >= .5 and n3 > 0))
    out['decision'] = dict(by_size=dec, status='passed' if any(v['holds'] for v in dec.values()) else 'failed',
                           sizes=[k for k, v in dec.items() if v['holds']])
    return out

def run_d43b(R):
    out = dict(cells={})
    for w in ('WHL', 'S3'):
        for cap in (85., 250.):
            cv = R[('v7ns', 'WHL' if w == 'WHL' else 'S3', cap)]
            for F in F_GRID:
                for c in C_GRID:
                    ca = R[(f'carry|{F}|{c}', w, cap)]; g = gain_pts(ca, cv); car = ca['car']; val = ca['value']; yrs = max(len(val) - 1, 1) / 365.
                    hs = float((car.hv / val).mean()); us = float((car.hu / val).mean()); ts = float((car.tr / val).mean())
                    prev = val.shift(1); prev.iloc[0] = val.iloc[0]
                    cell = dict(gross=g, hl_share=hs, ubtc_share=us, transit_share=ts, moves_yr=float(car.mv.sum() / yrs), calls_yr=float(car.call.sum() / yrs),
                                transfer_usd_yr=float(-car.tf.sum() / yrs), conversion_usd_yr=float(-car.cvx.sum() / yrs), hl_fees_usd_yr=float(-car.hf.sum() / yrs),
                                funding_usd_yr=float(car.hfund.sum() / yrs), funding_pts=float((car.hfund / prev).sum() / yrs * 100),
                                cost_pts=float(((car.tf + car.cvx + car.hf) / prev).sum() / yrs * 100), cagr=mets(rets(ca).values)['cagr'], cagr_v7ns=mets(rets(cv).values)['cagr'],
                                maxdd=mets(rets(ca).values)['maxdd'], maxdd_v7ns=mets(rets(cv).values)['maxdd'], net={})
                    for h in HAZ:
                        for hp in PEG_H:
                            for m in PEG_M:
                                cell['net'][f'{h}|{hp}|{m}'] = g - h * .5 * hs * 100 - hp * abs(m) * us * 100
                    out['cells'][f'{F}|{c}|{w}|{int(cap)}'] = cell
    dec = {}
    for cap in (85., 250.):
        cc = out['cells'][f'3.6|0.001|WHL|{int(cap)}']; c3 = out['cells'][f'3.6|0.001|S3|{int(cap)}']
        n2 = cc['net']['0.02|0.02|-0.05']; n2b = cc['net']['0.02|0.01|-0.05']; n3 = c3['net']['0.02|0.02|-0.05']
        dec[int(cap)] = dict(net=n2, net_peg_h1=n2b, met=bool(n2 >= .5), s3_net=n3, s3_killed=bool(n2 >= .5 and n3 <= 0), holds=bool(n2 >= .5 and n3 > 0))
    out['decision'] = dict(by_size=dec, status='passed' if any(v['holds'] for v in dec.values()) else 'failed', sizes=[k for k, v in dec.items() if v['holds']])
    return out

# ===================================================================================================================== D4.4
def bucket8(s):
    hb = pd.DatetimeIndex(s.index).floor('h'); return s.groupby(hb.ceil('8h')).sum()

def series_compare(ven, bn, a, b):
    """venue vs Binance on [a, b]: daily sums and 8-hour buckets, annualized points"""
    vd = ven.resample('1D').sum(); bd = bn.resample('1D').sum()
    j = pd.concat([vd.rename('v'), bd.rename('b')], axis=1).dropna(); j = j[(j.index >= T(a)) & (j.index <= T(b))]
    first_full = ven.index[0].normalize() + (pd.Timedelta(days=1) if ven.index[0] > ven.index[0].normalize() + pd.Timedelta(hours=1) else pd.Timedelta(0))
    j = j[j.index >= first_full]
    dd = (j.v - j.b) * 365 * 100
    v8 = bucket8(ven); b8 = bucket8(bn); k = pd.concat([v8.rename('v'), b8.rename('b')], axis=1).dropna()
    k = k[(k.index > T(a)) & (k.index <= T(b) + pd.Timedelta(days=1)) & (k.index > first_full)]; d8 = (k.v - k.b) * 1095 * 100
    return dict(days=int(len(dd)), first=str(j.index[0].date()) if len(j) else None, last=str(j.index[-1].date()) if len(j) else None,
                mean_venue=float(j.v.mean() * 365 * 100), mean_binance=float(j.b.mean() * 365 * 100), mean_diff=float(dd.mean()), sd_diff=float(dd.std()),
                p95_abs_daily=float(np.percentile(np.abs(dd), 95)), p025_daily=float(np.percentile(dd, 2.5)), p975_daily=float(np.percentile(dd, 97.5)),
                buckets8=int(len(d8)), mean_diff_8h=float(d8.mean()), p95_abs_8h=float(np.percentile(np.abs(d8), 95)),
                corr_daily=float(np.corrcoef(j.v, j.b)[0, 1]), spearman_daily=float(j.v.rank().corr(j.b.rank())), corr_8h=float(np.corrcoef(k.v, k.b)[0, 1]))

def fund_pts(c):
    prev = c['value'].shift(1); prev.iloc[0] = c['value'].iloc[0]; yrs = max(len(c['value']) - 1, 1) / 365.
    return float((c['sl'].fund_borrow / prev).sum() / yrs * 100)

def run_d44(R):
    out = dict(series={}, pnl={}, decision={})
    bn = G['bn_raw']
    out['series']['HL|WHL'] = series_compare(G['hl_hourly'], bn, *WRUN['WHL'][:2])
    out['series']['HL|HL3'] = series_compare(G['hl_hourly'], bn, *WRUN['HL3'][:2])
    out['series']['KR|KR3'] = series_compare(G['kr_hourly'], bn, *WRUN['KR3'][:2])
    for ven, nm, ws in (('HL', 'ref', ('WHL', 'HL3')), ('KR', 'ref_kr', ('KR3',))):
        for w in ws:
            for cap in CAPS:
                cb = R[('ref_bn', w, cap)]; cvv = R[(nm, w, cap)]; sp = split_pts(cb)
                fb, fv = fund_pts(cb), fund_pts(cvv)
                out['pnl'][f'{ven}|{w}|{int(cap)}'] = dict(fund_pts_binance=fb, fund_pts_venue=fv, diff=fv - fb, short_gain_arith=sp['total'],
                                                          ratio=((fv - fb) / sp['total'] if sp['total'] > 0 else None), funding_in_split_binance=sp['fund_borrow'])
    for ven, w in (('HL', 'WHL'), ('HL', 'HL3'), ('KR', 'KR3')):
        s = out['series'][f'{ven}|{w}']; p = out['pnl'][f'{ven}|{w}|85']
        mean_ok = abs(s['mean_diff']) <= 2.
        pnl_ok = (p['short_gain_arith'] > 0) and abs(p['diff']) <= .10 * p['short_gain_arith']
        out['decision'][f'{ven}|{w}'] = dict(mean_ok=bool(mean_ok), pnl_ok=bool(pnl_ok), gain_positive=bool(p['short_gain_arith'] > 0), met=bool(mean_ok and pnl_ok))
    dH = out['decision']['HL|WHL']; dH3 = out['decision']['HL|HL3']; dK = out['decision']['KR|KR3']
    out['verdict'] = dict(HL=('Binance stays the backtest proxy for Hyperliquid' if dH['met'] else 'Hyperliquid funding is used where it exists (from 2023-05-12) and the gap is reported'),
                          HL_S3=('not contradicted in S3' if dH3['met'] else 'contradicted in S3 (kill-only)'),
                          KR=('not contradicted in S3 (S3-only evidence cannot support the proxy, 2.3)' if dK['met'] else 'contradicted in S3: Kraken funding is used where it exists (S3 and forward) and the gap is reported'),
                          status='passed' if dH['met'] and dH3['met'] and dK['met'] else 'failed')
    return out

# ===================================================================================================================== D4.5 (port of goal_feasibility mc.py / mc2.py)
CLIFF, DRAG, H3Y = 52., .035, 1096

def sb_index(n_src, N, H, L, rng):
    out = np.empty((N, H), dtype=np.int32); cur = rng.integers(0, n_src, N); out[:, 0] = cur
    newb = rng.random((N, H)) < 1. / L; starts = rng.integers(0, n_src, (N, H))
    for t in range(1, H):
        cur = np.where(newb[:, t], starts[:, t], (cur + 1) % n_src); out[:, t] = cur
    return out

def drift_shift(rb, g):
    tgt = np.log1p(g) / 365.; lo, hi = -0.05, 0.05
    for _ in range(80):
        mid = (lo + hi) / 2
        if np.mean(np.log1p(rb - mid)) > tgt: lo = mid
        else: hi = mid
    return (lo + hi) / 2

MC_KEYS = ['BTC', 'V7ns', 'V7short_HL', 'V7short_KRapp']

def mc_source(R, w):
    btc = G['synthetic_close'] if G.get('synthetic') else LE.engine_close()
    cols = {'V7ns': R[('v7ns', arm_w(w), 85.)], 'V7short_HL': R[('gf_hl', w, 85.)], 'V7short_KRapp': R[('gf_kr', w, 85.)]}
    ix = cols['V7ns']['value'].index
    px = btc.reindex(ix)
    Rr = pd.DataFrame({'BTC': px.pct_change()}); E = pd.DataFrame({'BTC': 1.}, index=ix); EV = pd.DataFrame({'BTC': 0.}, index=ix)
    for k, c in cols.items():
        v = c['value']; Rr[k] = v.pct_change()
        net = (c['btc'] * px - c['short_btc'] * px) / v
        E[k] = net.shift(1); ev = c['ev'].reindex(ix).fillna(0).astype(int)
        EV[k] = (ev.isin([4]) | ev.isin([1, 2, 3, 5])).astype(float) if k != 'V7ns' else 0.
    ok = Rr.notna().all(1) & E.notna().all(1)
    return Rr[ok][MC_KEYS].values, E[ok][MC_KEYS].values, EV[ok][MC_KEYS].values, int(ok.sum())

def run_mc(Rv, Ev, EVv, g=.15, h=.5, L=60, N=10000, seed=MC_SEED, H=H3Y, W0=85., cost=1.):
    R = Rv.copy(); E = Ev.copy(); n = len(R); K = R.shape[1]
    timing = R.mean(0) - E.mean(0) * R[:, 0].mean(); timing[0] = 0.
    d = drift_shift(R[:, 0], g); R = R - E * d - h * timing[None, :]
    rng = np.random.default_rng(seed); ix = sb_index(n, N, H, L, rng)
    W = np.full((N, K), W0); Wmin = W.copy(); Wpk = W.copy(); MDD = np.zeros((N, K)); TW = np.ones((N, K)); TWpk = np.ones((N, K)); MDDtw = np.zeros((N, K))
    for t in range(H):
        rb = R[ix[:, t]]; evc = EVv[ix[:, t]] * cost
        drag = (W < CLIFF) * (DRAG / 365.); drag[:, 0] = 0.
        W = np.maximum(W * (1. + rb - drag) - evc, 0.)
        Wmin = np.minimum(Wmin, W); Wpk = np.maximum(Wpk, W); MDD = np.minimum(MDD, np.where(Wpk > 0, W / Wpk - 1., -1.))
        TW = TW * (1. + rb); TWpk = np.maximum(TWpk, TW); MDDtw = np.minimum(MDDtw, TW / TWpk - 1.)
    res = {}
    for k, key in enumerate(MC_KEYS):
        res[key] = dict(p_cliff=float(np.mean(Wmin[:, k] < CLIFF)), mdd_p10=float(np.percentile(MDD[:, k], 10)) * 100, mdd_p50=float(np.percentile(MDD[:, k], 50)) * 100,
                        mdd_tw_p10=float(np.percentile(MDDtw[:, k], 10)) * 100, end_p50=float(np.percentile(W[:, k], 50)), end_p10=float(np.percentile(W[:, k], 10)),
                        p_loss=float(np.mean(W[:, k] < W0)), episodes_per_yr_src=float(EVv[:, k].sum() / 2 / (n / 365.)))
    for key in ('V7short_HL', 'V7short_KRapp'):
        res[key]['d_cliff_pts'] = (res['V7ns']['p_cliff'] - res[key]['p_cliff']) * 100       # improvement (> 0 = lower cliff probability)
        res[key]['d_mdd10_pts'] = res[key]['mdd_p10'] - res['V7ns']['mdd_p10']              # improvement (> 0 = shallower worst-10% MaxDD)
        res[key]['d_mdd10_tw_pts'] = res[key]['mdd_tw_p10'] - res['V7ns']['mdd_tw_p10']
    info = dict(n_src=n, drift_shift_bp_day=d * 1e4, timing_ann_pts={MC_KEYS[k]: float(timing[k] * 365 * 100) for k in range(K)},
                src_btc_cagr=float(np.exp(np.mean(np.log1p(Rv[:, 0])) * 365) - 1) * 100)
    return dict(info=info, res=res)

def run_d45(R):
    out = dict(sources={}, decision={})
    for w in ('stress0', 'stress10', 'S1', 'S2', 'S3', 'S12', 'IS'):
        Rv, Ev, EVv, n = mc_source(R, w); out['sources'][w] = run_mc(Rv, Ev, EVv)
    for v in ('V7short_HL', 'V7short_KRapp'):
        x = {w: out['sources'][w]['res'][v] for w in out['sources']}
        main = all(x[w]['d_cliff_pts'] >= 3. and x[w]['d_mdd10_pts'] >= 2. for w in ('S1', 'S2'))
        rev = any(x[w]['d_cliff_pts'] < 0 or x[w]['d_mdd10_pts'] < 0 for w in ('stress0', 'stress10'))
        s3 = x['S3']['d_cliff_pts'] > 0 and x['S3']['d_mdd10_pts'] > 0
        out['decision'][v] = dict(S1=dict(d_cliff=x['S1']['d_cliff_pts'], d_mdd10=x['S1']['d_mdd10_pts']), S2=dict(d_cliff=x['S2']['d_cliff_pts'], d_mdd10=x['S2']['d_mdd10_pts']),
                                  main_met=bool(main), stress_reversed=bool(rev), s3_same_sign=bool(s3), passed=bool(main and not rev and s3),
                                  pooled_S12=dict(d_cliff=x['S12']['d_cliff_pts'], d_mdd10=x['S12']['d_mdd10_pts'], met=bool(x['S12']['d_cliff_pts'] >= 3 and x['S12']['d_mdd10_pts'] >= 2)))
    out['status'] = 'passed' if any(d['passed'] for d in out['decision'].values()) else 'failed'
    return out

# ===================================================================================================================== checks (D-D4-1): differences and residuals only
def checks(key):
    out = {}
    def rel(a, b):
        j = pd.concat([a.rename('a'), b.rename('b')], axis=1).dropna(); return float((j.a / j.b - 1).abs().max()) if len(j) else np.nan
    for cap in (85., 1000.):
        for nm in ('v7ns', 'ref'):
            d = design(nm, 'real', cap); k, _ = resolve(d, '2018-01-01')
            r1 = run_d4(d['X'], start='2018-01-01', capital=cap, key=key, **k)
            k2 = {kk: vv for kk, vv in k.items() if kk not in ('INS', 'CAR')}
            r2 = B6.run_b6(d['X'], start='2018-01-01', capital=cap, key=key, **k2)
            out[f'neutral_{nm}_{int(cap)}_vs_run_b6'] = rel(r1['days'].value, r2['days'].value)
    # instrument leg as a linear short vs the perp short (zero cost, zero funding, no basis)
    X0 = X20(**dict(X_HL, BASIS=0.)); zf = G['fund']['bn|real'] * 0.
    for cap in (85., 250.):
        r_perp = run_d4(X0, start='2018-01-01', capital=cap, fund=zf, perp_cost=0., O=min_core(cap), key=key)
        r_ins = run_d4(X20(), start='2018-01-01', capital=cap, fund=zf, short=0., O=min_core(cap), INS=short_as_instrument('2018-01-01'), key=key)
        out[f'instrument_as_short_{int(cap)}'] = rel(r_ins['days'].value, r_perp['days'].value)
    # carry: no month-start flag -> V7ns exactly; zero costs -> Hyperliquid balance + transit = net moved
    d = design('v7ns', 'real', 85.); k, _ = resolve(d, '2023-05-12')
    rv = run_d4(d['X'], start='2023-05-12', capital=85., key=key, **k)
    ca = carry_arrays('2023-05-12', 3.6, .001); ca['CMS'] = np.zeros(G['n'])
    rc = run_d4(d['X'], start='2023-05-12', capital=85., key=key, CAR=ca, **k)
    out['carry_off_vs_v7ns'] = rel(rc['days'].value, rv['days'].value)
    c0 = carry_arrays('2023-05-12', 0., 0., costs=False)
    r0 = run_d4(d['X'], start='2023-05-12', capital=85., key=key, CAR=c0, **k)
    A = pd.DataFrame({nm: r0['XA'][i] for i, nm in enumerate(XA_ALL)}, index=LE.inputs()['I']['idx']).reindex(r0['days'].index)
    resid = (A.hv + A.tr) - (A.mvh.cumsum() - A.mvx.cumsum())
    out['carry_conservation_resid_usd'] = float(resid.abs().max()); out['carry_zero_cost_moves'] = int(A.mv.sum()); out['carry_zero_cost_calls'] = int(A.call.sum())
    out['ok'] = bool(all(v < 1e-9 for k_, v in out.items() if k_.startswith(('neutral', 'instrument', 'carry_off'))) and out['carry_conservation_resid_usd'] < 1e-6
                     and out['carry_zero_cost_moves'] > 0)
    return out

# ===================================================================================================================== registration
def arm_config(arm, entry):
    return dict(batch='D4', arm=arm, entry=entry, mc_seed=MC_SEED, windows={k: list(v) for k, v in WRUN.items()}, prereg=lib.check_prereg())

def register_all(REG):
    K = {}
    for arm, entry, hyp in ARMS:
        K[arm] = REG.register('deterministic', f'{arm} {hyp}: batch D4 (short-leg cost screens and venue data)', arm_config(arm, entry), ('2018-01-01', '2026-12-08'), code_files())
    return K

def register_infra(REG):
    return REG.register('infrastructure', 'batch D4: engine checks (neutral hooks, instrument-as-short, carry conservation), V7ns and S1-venue reference runs per window (not a hypothesis test)',
                        dict(batch='D4', stage='infra'), ('2018-01-01', '2026-12-08'), code_files(), kind='research', note='infrastructure of batch D4 (D-L7 convention)')

def update_register(REG, K, res, n_runs):
    out = {}
    st = {'D4.1': ('ran', 'output only (no decision rule)'),
          'D4.2-HAR': None, 'D4.2-DVOL': ('ran', 'descriptive arm: no decision cell'),
          'D4.3-a': (res['D43a']['decision']['status'], 'sizes meeting the rule: %s' % res['D43a']['decision']['sizes']),
          'D4.3-b': (res['D43b']['decision']['status'], 'sizes meeting the rule: %s' % res['D43b']['decision']['sizes']),
          'D4.4': (res['D44']['verdict']['status'], res['D44']['verdict']['HL'] + '; Kraken: ' + res['D44']['verdict']['KR']),
          'D4.5': (res['D45']['status'], '; '.join(f"{k}: {'passed' if v['passed'] else 'failed'}" for k, v in res['D45']['decision'].items()))}
    dd = res['D42']['decision']
    if all(v['status'] == 'not decidable' for v in dd.values()): st['D4.2-HAR'] = ('ran', 'not decidable on S1 (no gain to keep); nothing listed')
    else: st['D4.2-HAR'] = ('passed' if any(v.get('listed') for v in dd.values()) else 'failed', '; '.join(f"{k}: {v['status']}" for k, v in dd.items()))
    for arm, entry, hyp in ARMS:
        k = K[arm]; s, note = st[arm]; nr = n_runs.get(arm, None)
        if s != 'ran': REG.update(k, 'ran', n=nr); REG.update(k, s, n=nr, note=note)
        else: REG.update(k, 'ran', n=nr, note=note)
        out[arm] = dict(status=s, note=note, key=k, n=nr)
    return out

# ===================================================================================================================== compute, save
def compute(P, K, Kinfra):
    t0 = time.time(); res = {}
    tasks = tasks_all(K, Kinfra); log('engine runs', len(tasks))
    R = P.run_all(tasks); log('runs done', round(time.time() - t0), 's')
    res['n_runs'] = len(R)
    inv = {v: k for k, v in K.items()}; nr = {}
    for t in tasks: nr[inv.get(t[0], 'infra')] = nr.get(inv.get(t[0], 'infra'), 0) + 1
    res['n_runs_by_arm'] = nr
    res['D41'] = run_d41(R); log('D4.1 done')
    res['D42'] = run_d42(R); log('D4.2 done')
    res['D43a'] = run_d43a(R); res['D43b'] = run_d43b(R); log('D4.3 done')
    res['D44'] = run_d44(R); log('D4.4 done')
    res['D45'] = run_d45(R); log('D4.5 done')
    res['inputs'] = dict(funding=G.get('info_funding'), okx=G.get('okx_info'), etf=G.get('etf_info'), dvol=G.get('dvol_info'), switch_date=G.get('switch_date'))
    res['_R'] = R; res['elapsed'] = time.time() - t0
    return res

def save_series(res):
    R = res['_R']; rows = []
    for (nm, w, cap), c in sorted(R.items()):
        if cap != 85.: continue
        if nm in ('v7ns', 'ref', 'gf_hl', 'gf_kr', 'etf|0.0', 'put|atm|0.25|div', 'put|otm|0.25|div', 'okx', 'carry|3.6|0.001') and w in ('stress0', 'stress10', 'S1', 'S2', 'S3', 'WHL'):
            rows.append(c['value'].rename(f'{nm}|{w}|value'))
    pd.concat(rows, axis=1).to_csv(os.path.join(OUTD, 'd4_daily_85usd.csv'), float_format='%.10g')

def main():
    global LOGF
    t0 = time.time(); os.makedirs(OUTD, exist_ok=True); LOGF = os.path.join(OUTD, 'run_log.txt')
    prereg = lib.check_prereg(); lib.check_snapshot(); log('run start; PREREG', prereg[:16])
    REG = lib.register()
    last = {}
    for r in REG.T.rows():
        if 'batch D4 (short-leg cost screens' in r.get('name', '') or 'batch D4: engine checks' in r.get('name', ''): last[r.get('key', '').split('|rerun')[0]] = r.get('status')
    if any(v not in ('archived',) for v in last.values()): raise SystemExit(f'D4 trials already registered and not archived: {last}')
    Kinfra = register_infra(REG)
    build_inputs(Kinfra); log('inputs built; switch date', G['switch_date'])
    ck = checks(Kinfra); log('engine checks', ck)
    if not ck['ok']: raise SystemExit(f'engine checks failed: {ck}')
    K = register_all(REG); log('registered', len(K), 'trials')
    res = compute(Real(), K, Kinfra)
    res['checks'] = ck
    REG.vault_open('D4'); res['vault_open'] = 'counted (S3 outcomes read, kill-only and reported; Kraken funding lies inside S3)'
    REG.update(Kinfra, 'ran', note='engine checks and reference runs of batch D4')
    res['trial_status'] = update_register(REG, K, res, res['n_runs_by_arm'])
    res['prereg_after'] = lib.check_prereg(); res['code_sha'] = {os.path.basename(p): lib.sha256_file(p)[:12] for p in code_files()}
    res['run_utc'] = dict(start=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t0)), end=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
    save_series(res)
    out = tidy({k: v for k, v in res.items() if not k.startswith('_')})
    with open(os.path.join(OUTD, 'D4.json'), 'w') as f: json.dump(out, f, indent=1, default=str)
    log('done', round(time.time() - t0), 's')
    return res

def dev(seed=7):
    """development on synthetic engine paths and synthetic funding series with a throw-away register (2.13); prints only synthetic numbers"""
    global LOGF
    LOGF = None
    with lib.temp_register() as REG:
        Kinfra = register_infra(REG); build_inputs(Kinfra, synthetic_funding=True); K = register_all(REG)
        P = Synthetic(seed); G['synthetic'] = True; G['synthetic_close'] = P.px
        res = compute(P, K, Kinfra)
        res['trial_status'] = update_register(REG, K, res, res['n_runs_by_arm'])
        out = tidy({k: v for k, v in res.items() if not k.startswith('_')})
        json.dumps(out, default=str)
    return res, out

ABORT1 = ('aborted attempt 1 (2026-12-17 12:52-12:55 UTC): the worker pool crashed in the D4.2 put-array construction (bs_put called with '
          'scalars, TypeError) after 100 of 420 engine runs had finished inside the workers; nothing was analysed, printed or inspected (the run log '
          'holds only run counts); superseded by the rerun (D-D4-15)')

def archive_aborted():
    REG = lib.register(); n = 0
    keys = {}
    for r in REG.T.rows():
        if 'batch D4 (short-leg cost screens' in r.get('name', '') or 'batch D4: engine checks' in r.get('name', ''):
            keys.setdefault(r['key'], []).append(r.get('status'))
    for k, sts in keys.items():
        if sts == ['registered']: REG.update(k, 'archived', note=ABORT1); n += 1
    return n

def check():
    """the engine checks alone, in a throw-away register: prints only differences and residuals (no outcome)"""
    with lib.temp_register() as REG:
        k = register_infra(REG); build_inputs(k); print(json.dumps(checks(k), indent=1))

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'run': main()
    elif len(sys.argv) > 1 and sys.argv[1] == 'dev':
        r, o = dev(); print(json.dumps({k: o[k] for k in ('trial_status', 'n_runs')}, indent=1, default=str)[:3000])
    elif len(sys.argv) > 1 and sys.argv[1] == 'check': check()
    elif len(sys.argv) > 1 and sys.argv[1] == 'archive': print('archived', archive_aborted())
    else: print('usage: b_D4.py run | dev | check')
