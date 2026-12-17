"""research_V0.11 batch B4 (PREREG.md section 7): core risk overlays, the sleeve-limit firing audit and the core claim on the V7ns engine.

Entries and counted trials (arm ids as in out/power.csv where they have one):
  B4.1 sizing_risk_drawdown-H1 (F-RISK):   B4.1-A, B4.1-B, B4.1-C
  B4.2 tricks_lore-H7 (F-SLEEVE):          B4.2-b ((b) vs none, decision rule), B4.2-e ((e) vs none), B4.2-off ((off) vs (b));
                                           B4.2-crashbuy-shadow (family 'descriptive', 1 descriptive replay)
  B4.3 trend_momentum-H1 (F-RISK):         B4.3 (the blend) + 4 counted descriptive component runs B4.3-comp-R3, -R5, -ZCombo, -EWMAC
  B4.4 books_crypto-H11V (F-FALLBACK):     B4.4-PL, B4.4-VWAP, B4.4-PL+1y
  B4.5 methodology-H6 (F-CORECLAIM, descriptive, 10 runs): B4.5-1-V7ns, B4.5-1-C9b, B4.5-2, B4.5-3, B4.5-4-V7ns, B4.5-4-C9b,
                                           B4.5-5-V7ns, B4.5-5-C9b, B4.5-6-V7ns, B4.5-6-C9b
  plus an infrastructure key (the frozen inputs: arm A's cap, B/C caps, the B4.2 gate and walk choices, C9a/C10a/C10b inputs, the
  B4.4 percentiles; not a hypothesis test) and one vault_open (S3 is read). Seeds 20261216 + 41..45 (lib.seed_of(40 + i) for B4.i, the
  convention of B3); family tests lib.seed_of(40). One main process; B4.5 (4) uses at most 2 worker processes (OMP_NUM_THREADS=1).

Everything below was fixed before the registered run (PREREG 2.13: the new simulators and statistics were developed on synthetic series
with a throw-away register; on real data only neutral checks were made: the hooked engine with a unit multiplier and the input-build port
reproduce published L.5 values / cached inputs exactly; no arm outcome was computed or printed before the run). Choices the PREREG
leaves open (D-B4-*; repeated in RESULTS_B4.md):

INPUTS FROM EARLIER BATCHES. B5.3: no haircut (out/B5/B5_3_haircut.json), so the harvest's frozen fill rule (a level fills when a bar's
  low trades through it by 5 bp) stays; B5.5 failed, so the engine's flat 2 bp spread stays. D6.2: Holm is primary in every family,
  StepM the cross-check (out/D6/family_test_primary.json). D6.4: program FDR printed beside every family verdict. D6.3: contamination
  discount beside every S3 number. B3: F-RISK member B3.2-M0 and the F-SLEEVE members' cells are rebuilt from out/B3/*.csv and
  out/B3/B3_fix1.json (no rerun of B3); B3.2-Mstar was not run.
GENERAL (D-B4-1). Engine = lib_engine.run (V7ns: short 0, no interest, range bid on), 85 USD primary (2.6), price-dependent minimum at
  85 and 250 USD, fixed 10 USD at 1,000 USD. Every engine path starts on 2014-01-01 unless an entry says otherwise, S1/S2/S3 are cut from
  it (as the L.5 benchmarks; at 85 USD the account has grown by S2, D-L18). The target hook is lib_engine.scale_fn ('down', a daily
  multiplier known at the previous close, product rounded to 0.01) for multipliers and a blend hook (rounded to 0.01) for blends.
  A difference series that equals its benchmark on every day to within 1e-12 is treated as exactly 0 (its Delta-CVaR, t and p are not
  computed: est 0, p 1; B3's D-B3-12 rounding-noise rule made explicit before the run).
  F-RISK's 2.5 rule ('also run on and reported against v7z') is applied in both readings: every F-RISK overlay is compared with v7z
  (the pass's 'CVaR also better than v7z's at CAGR >= v7z - 1' label), and is also run on the v7z engine (share 0) and reported.
B4.1 (D-B4-2). The cap is a daily multiplier on V7ns's target. Arm A: SR_prior = trials.Trials.haircut (Harvey-Liu, Bonferroni) of
  V7ns's S1 t-ratio t = SR_day x sqrt(n) (85 USD cex0, 2014-01-02..2021-12-31 daily returns) with N = F-RISK's DSR N (max(77, register
  + BACKFILL) at the run), SR_prior = t_adj / sqrt(n) x sqrt(365); sigma = SD x sqrt(365) of the same returns; cap_A = max(0, min(1,
  0.5 SR_prior / sigma)), in force from the bars of 2022-01-01. Arms B/C: each 1 January Y from 2017 the expanding V7ns daily simple
  returns from 2014-01-02 to Y-1-12-31: f = mu / sigma^2, S = mu / sigma, T = days, k* = S^2 T / (S^2 T + 1); cap = max(0, min(1, 0.5 k* f))
  (B), max(0, min(1, k* f)) (C), in force from the bars of Y-01-01 (before 2017 the multiplier is 1). Benchmarks: V7ns (cap 1), fixed
  0.5 / 0.75 x V7ns (the same hook with a constant multiplier), hold, v7z. Calmar line: the arm's Calmar must exceed the Calmar of the
  fixed-fraction line interpolated linearly in MaxDD between the points (MaxDD, Calmar) of fractions 0.5, 0.75 and 1.0 (beyond the
  ends: the nearest segment extended). Pass (per window: arm A S2 only; B, C 2018-01-01..2021-12-31 and S2): MaxDD better (point,
  descriptive); Delta-CVaR > 0 with one-sided paired-bootstrap p < 0.05 and t >= 3.8; CAGR >= V7ns - 1; Calmar above the line; F-RISK
  gate (SPA p < 0.10 in every window the pass names; Holm primary); F-RISK PBO < 0.25; DSR >= 0.95; S3 kill (2.3); label 'equivalent to
  removing the range bid' when CVaR is not also better than v7z's at CAGR >= v7z - 1. Turnover (2.6): if the arm has more ledger rows a
  year than V7ns its pass must hold at cex25 too. Diagnostic (in-sample, labelled, decides nothing): g(f) = 365 x mean log(1 + f r) of
  V7ns 2014-01-02..2025-12-08 at f in {0.25, 0.5, 0.75, 1.0} with stationary-bootstrap 90% CIs; f* = SR / sigma and f*/2 under Carver's
  SR 0.24, the Harvey-Liu prior on the whole in-sample span and the backtest SR x 0.75; H9V: per year Y >= 2017 the expanding f_emp =
  argmax_f mean log(1 + f r) (grid 0..5 step 0.01) vs mu / sigma^2, and both after a 25% SR haircut (mean cut by 25%).
  2.11 checks (survivors only): (b) S0 for arm A (its frozen cap on S0, kill if the S0 Delta-CVaR is below -1 SE); (d) cost levels.
B4.2 (D-B4-3). Account = capital C in {85, 250, 1000} USD on 2016-01-01; the harvest sleeve gets C/2 (the frozen D mode's hshare 0.5 and
  the live account, where about half was reserved for the harvest; no entry fixes the share), the V7ns core (engine, from 2016-01-01) C/2.
  (off) = V7ns at capital C (the sleeve's budget stays in the core). The sleeve is the frozen unified() D-mode harvest part (lib_engine.
  harvest_engine arithmetic, ported here with hooks; with every hook neutral it equals lib_engine.harvest_engine, checked on synthetic
  bars): k, m, widen re-chosen each January by the frozen harvest_walk at the sleeve's fee (cash 500, cap 0.1, as app/engine.py::
  harvest_params), the frozen quarterly meta_gate (threshold 0.8, PARAM['gate']), vol = the previous day's 30-day SD, the live lot count
  N = min(20, floor(value / (minimum x 1.02))) (app/harvest.Ladder.n_allowed) with the 2.6 minimum (85/250 USD: max(10, 0.00026 BTC x
  price); 1,000 USD: 10). The route's own R3 test (the strike-day rule (2) and the V0.09 test gate) cannot be recomputed by lib: (2) is
  recorded 'not replayable' and (b) is the loss limits (1) alone; the R3 test gate is absent from every policy. Limits are evaluated once
  a day at the engine-day close (the day resets at 00:00 UTC): sleeve value V = cash + lots at the close; flows to and from the core are
  not profit or loss; day loss = max(0, -(V_d - V_{d-1} - net inflow_d)); time-weighted index with flows taken out, drawdown from its
  peak. (b): breach if the day loss > 5% of the account equity at switch-on (C, PREREG wording; app/authority.py refreshes it daily with
  the current equity: reported beside as a sensitivity, same run, decides nothing) or the drawdown > 20%. (e): breach if the day loss >
  2.5 x sigma-hat_d x max(lots value at d-1's close, at d's close) (sigma-hat = lib.sigma_hat: EWMA before the switch date 2017-12-31,
  har5_cal_bc after, the forecast for day d) or drawdown > 20% (hard); drawdown > 10% = soft (no new lots, cash stays). A breach on day
  d pauses the route on day d + 1 (re-evaluated daily): no new lots; at the first bar of a paused day the sleeve's free cash moves to the
  core (open lots keep their sell orders; cash from lots sold while paused moves at the next paused day's first bar); at the first bar of
  the first unpaused day the released cash comes back. The released cash earns the V7ns core's daily return while it is in the core (an
  approximation: the core path itself is not rerun with deposits; as B3's D-B3-3). Firings = pause onsets (a breach day after a day
  without breach). Sleeve CAGR and MaxDD on the sleeve's time-weighted index (flows out). Account-level P&L forgone per pause episode =
  sleeve P&L forgone (none minus policy, over the paused days) minus the core's return on the released cash. Decision rule as written,
  evaluated at 85 USD (primary) cex0 for (b) and (off), cex0 and cex25 for (e); 250 and 1,000 USD reported. F-SLEEVE family: d_t on the
  account return ((e) vs none, (off) vs (b)); SPA and StepM over B4.2's cells; Holm (lower bound among the run arms: B3's 11 arms with
  their registered p from out/B3/B3_fix1.json plus B4.2's) / Bonferroni over the 16 planned arms (upper bound) as D-B3-5, because B8.2's
  guard has not run; PBO on S2 over the F-SLEEVE cells rebuilt from B3's files plus B4.2's; DSR N = max(27, register + BACKFILL).
  Crash-buy shadow (descriptive, 1 run): the L.6 crash-buy (-4% in 60 minutes, exit +1% or after 240 minutes) on Bitstamp minutes as a
  sleeve of C/2 with the 2.6 minimum, under the same limits (1) evaluated daily (paused day = no new entry), against no pause.
B4.3 (D-B4-4). Components on px = Coin Metrics PriceUSD before the first engine day (V.build's own convention) + the engine close:
  R3 and R5 exactly as competitive/scripts/bench.py (the rows of the internal report); Zarattini Combo: for n in {5, 10, 20, 30, 60, 90,
  150, 250, 360}, enter (flat -> long) when the close equals the n-day high of closes (including the day), stop = the n-day Donchian
  midline at entry, raised to the day's midline after each day it is not hit (never lowered), exit when the close is below the stop in
  force from the previous day; form (a) = share of the 9 models long; form (b) = mean of min(0.25 / sigma90, 2) x position (sigma90 =
  90-day SD of daily log returns x sqrt(365)). Carver EWMAC: (EWMA(span f) - EWMA(span s)) / EWM SD of daily price changes (span 35)
  x the Systematic Trading scalars (4/16 7.5, 8/32 5.3, 16/64 3.75), each capped at +-20, long when their mean > 0. Ensemble = mean of
  the four exposures (R3, R5, Combo (a), EWMAC); blend target = round(0.5 E5 + 0.5 ensemble of the previous close, 2) on V7ns (range bid
  on). Fidelity gate first (no blend result exists then): Combo (b), close to close, gross, 2015-01-01..2025-03-19: Sharpe within 1.58 +-
  0.10 and MaxDD within 19 +- 3 points; if not met, the code is checked against the paper's rule once; if no bug is found the Zarattini
  component is dropped (ensemble of three) and every B4.3 result is labelled. Components alone (4 counted descriptive runs): the engine
  with the component as the whole target, range bid off (share 0). Pass per window (S1, S2) and fee (cex0, cex25) at 85 USD: Delta-
  MaxDD >= 8 points and the 90% paired-bootstrap CI of Delta-MaxDD above 0 (descriptive conditions); Delta-CVaR p < 0.05 and t >= 3.8;
  CAGR >= V7ns - 1; F-RISK gate; F-RISK PBO (2.8) < 0.25 and the blend-family PBO (CSCV, 16 blocks, Calmar, cex0, 85 USD, 2014-01-02..
  2025-12-08) over C0, C1, C2, C3, C4, C5a, C5b, C6, C7, C8, C9a, C9b, C10a, C10b and the blend < 0.25; DSR >= 0.95; v7z label; S3 kill.
  The family as rebuilt by lib: C0 = V7ns, C1 = v7z, C2 = v7q, C3/C4/C5a/C5b = R3 / R5 / R5 x min(1, 0.25 / sigma30) / R5 x min(1, 0.40
  / sigma30) as the whole engine target (share 0, the engine's 2% band; the gate used a daily simulator with a 13% band: a deviation from
  the gate's construction, needed to rebuild them with lib), C6 = 50/50 V7ns + R5 (share 1), C7 = 50/50 v7z + R5, C8 = 50/50 v7z + R3
  (share 0), C9a (no on-chain columns), C9b (lib reduced mode), C10a / C10b (on-chain columns lagged 3 / 7 rows), each built with the
  frozen V.build on a modified copy of frozen/cm_btc.csv written to the scratch folder. 250 and 1,000 USD are reported.
  2.11 checks for a survivor: (b) S0 at cex25; (c) cross-asset on ETH, LTC, XRP, BNB, ADA (Binance daily klines): blend of the asset's
  price-only V7 rule (frozen trend_basket) with the asset's ensemble vs the rule alone, daily close-to-close, 0.25%; (d) specification
  curve (lookbacks x 0.5 / x 1.5, the three cost levels, start 2014/2016/2018; the 24 decision hours are not available in the daily
  engine and are recorded not applicable).
B4.4 (D-B4-5). Prices for the power law: Coin Metrics PriceUSD (frozen/cm_btc.csv, unlagged daily prices) before 2011-08-18, the engine
  close after. PL: OLS of log price on log(days since 2009-01-03) on all closes before the first day of each quarter (first fit when 365
  closes exist), the residual of each day under the fit in force, its expanding percentile (pandas rank pct, min 365 residuals). PL+1y:
  origin 2010-01-03 (days counted from it; closes before it are dropped from the fit). VWAP: engine close / EW VWAP (span 1,461 days,
  pandas ewm adjust=True, Bitstamp daily BTC volume of the engine day) from 2011-08-18, expanding percentile (min 365). MVRV percentile
  = the frozen value_percentile's MVRV part (F['mvrv'] lagged one day, expanding rank, min 365). Gate: Spearman rho over 2014-01-01..
  2026-05-23 >= 0.7 or the arm is 'not run: gate'. Runs: lib_engine.reduced_inputs (C9b, value-percentile override) at 85 USD cex0 from
  2014-01-01, cut at 2026-05-23 (S3 = 2025-12-09..2026-05-23). Pass per window (S1, S2): recovery = (CAGR_arm - CAGR_Mayer) / (CAGR_C0 -
  CAGR_Mayer) >= 0.5 (gap > 0); MaxDD >= MaxDD_Mayer - 2 points; corr(target, C0's) >= corr(Mayer's, C0's) + 0.05; t >= 3.8 of the paired-
  bootstrap mean daily log-return difference vs C9b-Mayer; Holm over PL and VWAP on the one-sided bootstrap p (max over windows) < 0.05;
  DSR >= 0.95 (sr = per-day Sharpe of the daily return difference, N = max(68, register)); PL+1y's mean difference of the same sign as
  PL's in S1 and S2; S3 kill on the mean difference. 'No gap to recover' if C9b-Mayer's CAGR gap to C0 < 1 point in both windows.
B4.5 (D-B4-6). 2014-01-01..2025-12-08 at cex0 and cex25 (85 USD); S3 reported. (1) lib_stats.ledoit_wolf_sharpe (5,000 draws); the claim
  'beats hold' is one-sided (p_one), p_two beside. (2) SPA (consistent p) of every core variant against hold on the daily log-return
  difference. (3) MCS 90% (T_max) on the daily loss -log(1 + r) over V7ns, C9b-Mayer, the B4.3 ensemble alone (engine, share 0), hold,
  C1-C10b and the vol_core specs reproducible with lib (A: HAR-ratio caps from magnitude.walk on rv1 with SPEC start 2012-01-01; B: the
  drawdown brakes on V7ns's equity; C: band / minimum variants; A_ctrl with rv20); V8_bot and V8_spot need app/v8cand.py, outside the
  snapshot, and are not reproducible; exact duplicates are merged. (4) Masters permutation: 1,000 permutations (seed lib.seed_of(45),
  permutation k from default_rng([seed, k])) of the engine days 2014-01-01..2025-12-08 (days before 2014 fixed, later days dropped):
  each day's 5-minute bars keep their intraday path relative to the previous close and their volumes; the frozen inputs are rebuilt
  on the permuted path by an exact port of V.build that trains gal_targets once and predicts with and without the on-chain features
  (C9b), on-chain inputs kept by calendar date; Prep, the cex0 range-bid replay and the engine rerun for V7ns and C9b-Mayer; statistic =
  Sharpe(core) - Sharpe(hold) of daily returns over the window; p = (1 + #{perm >= real}) / 1,001; the real statistic comes from the
  identity permutation of the same pipeline (checked against the engine paths). (5) random timing: 10,000 paths that permute the runs of
  constant core target (days.target) of the core over the window, position = previous day's target, applied to the engine-close
  returns (0.25%: cost on target changes); the core's own target path through the same arithmetic gives the like-for-like Sharpe whose
  percentile is reported (the engine Sharpe's percentile beside). (6) S0 backcast at cex25: engine from 2011-08-19 (A2b), cut at
  2013-12-31; sign of Delta-Sharpe core - hold and core - ensemble (ensemble alone, engine, share 0).
FAMILY TESTS (D-B4-7). d_t = min(r_b, 0)^2 - min(r_a, 0)^2. A cell's p = the one-sided fixed-b HAC p of its mean d_t; an arm's p = the
  largest over the cells and windows its pass names (intersection-union). F-RISK is complete here (B3.2-M0 from B3's files, cell 85|cex0,
  windows 2018-2021 / S2, as B3's own family test; B4.1-A S2; B4.1-B, -C 2018-2021 / S2; B4.3 S1 / S2 at cex0 and cex25): SPA per window
  on the union of days, Holm over the 5 run arms (primary), StepM cross-check, PBO on S2 over the 6 cells, DSR N = max(77, register +
  BACKFILL), var_sr = the variance of the per-day Sharpe ratios of the family's S2 cells (floored at 1/n). F-FALLBACK: Holm over PL and
  VWAP. F-CORECLAIM: descriptive (no alpha).
"""
import os, sys
if __name__ == '__main__': os.environ.setdefault('OMP_NUM_THREADS', '1')        # 2 worker processes at most: one thread each
import json, time, math, warnings, pickle, inspect
import numpy as np, pandas as pd
from numba import njit
from scipy import stats as sst
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib, lib_stats as LS, lib_engine as LE
warnings.filterwarnings('ignore')

T = lib.T
OUTD = os.path.join(lib.OUT, 'B4')
SCR = os.path.join(lib.SCRATCH, 'b4run')                  # scratch: modified Coin Metrics copies, permutation checkpoints
PERM_DIR = os.path.join(SCR, 'perm')
SEEDS = {f'B4.{i}': lib.seed_of(40 + i) for i in range(1, 6)}
SEED_FAM = lib.seed_of(40)
B_BOOT = 5000
N_PERM = 1000
N_RT = 10000
W3 = dict(S1=lib.S1, S2=lib.S2, S3=lib.S3)
W41 = dict(S1=(T('2018-01-01'), T('2021-12-31')), S2=lib.S2, S3=lib.S3)          # B4.1 B, C (2018-2021) and the F-RISK window of B3.2
W42 = dict(S1=(T('2016-01-01'), T('2021-12-31')), S2=lib.S2, S3=lib.S3)
W44 = dict(S1=lib.S1, S2=lib.S2, S3=(T('2025-12-09'), T('2026-05-23')))
W45 = dict(S12=(lib.S1[0], lib.S2[1]), S3=lib.S3)
S0B = (T('2011-08-19'), T('2013-12-31'))
N_PLANNED = {'F-SLEEVE': 27, 'F-RISK': 77, 'F-FALLBACK': 68}
FAM_SIZE = {'F-SLEEVE': 16, 'F-RISK': 6, 'F-FALLBACK': 3}
LOGF = None
EPS0 = 1e-12
DEV_FORCE_GATE44 = False                                    # development only (synthetic): run the B4.4 arm code even if the gate fails

ARMS = [('B4.1-A', 'B4.1', 'sizing_risk_drawdown-H1', 'F-RISK', 'test'), ('B4.1-B', 'B4.1', 'sizing_risk_drawdown-H1', 'F-RISK', 'test'),
        ('B4.1-C', 'B4.1', 'sizing_risk_drawdown-H1', 'F-RISK', 'test'),
        ('B4.2-b', 'B4.2', 'tricks_lore-H7', 'F-SLEEVE', 'test'), ('B4.2-e', 'B4.2', 'tricks_lore-H7', 'F-SLEEVE', 'test'),
        ('B4.2-off', 'B4.2', 'tricks_lore-H7 (harvest on/off arm)', 'F-SLEEVE', 'test'),
        ('B4.2-crashbuy-shadow', 'B4.2', 'tricks_lore-H7 (descriptive crash-buy replay)', 'descriptive', 'test'),
        ('B4.3', 'B4.3', 'trend_momentum-H1', 'F-RISK', 'test'),
        ('B4.3-comp-R3', 'B4.3', 'trend_momentum-H1 (descriptive component run)', 'F-RISK', 'variant'),
        ('B4.3-comp-R5', 'B4.3', 'trend_momentum-H1 (descriptive component run)', 'F-RISK', 'variant'),
        ('B4.3-comp-ZCombo', 'B4.3', 'trend_momentum-H1V (descriptive component run)', 'F-RISK', 'variant'),
        ('B4.3-comp-EWMAC', 'B4.3', 'trend_momentum-H1 (descriptive component run)', 'F-RISK', 'variant'),
        ('B4.4-PL', 'B4.4', 'books_crypto-H11V', 'F-FALLBACK', 'test'), ('B4.4-VWAP', 'B4.4', 'books_crypto-H11V (H1 variant b)', 'F-FALLBACK', 'test'),
        ('B4.4-PL+1y', 'B4.4', 'books_crypto-H11V (robustness)', 'F-FALLBACK', 'test')] + \
       [(f'B4.5-{p}-{c}', 'B4.5', 'methodology-H6', 'F-CORECLAIM', 'test') for p in ('1', '4', '5', '6') for c in ('V7ns', 'C9b')] + \
       [('B4.5-2', 'B4.5', 'methodology-H6', 'F-CORECLAIM', 'test'), ('B4.5-3', 'B4.5', 'methodology-H6', 'F-CORECLAIM', 'test')]

def log(*a):
    s = time.strftime('%H:%M:%S') + ' ' + ' '.join(str(x) for x in a)
    print(s, flush=True)
    if LOGF:
        with open(LOGF, 'a') as f: f.write(s + '\n')

def code_files():
    fs = [os.path.join(HERE, f) for f in ('lib.py', 'lib_stats.py', 'lib_engine.py', 'b4_core.py')]
    fs += [os.path.join(lib.SNAP, m + '.py') for m in ('magnitude', 'histstore', 'trials')] + [os.path.join(lib.FROZEN, f'reverse_bot_v{i}.py') for i in range(2, 8)]
    return fs

def jsonable(x):
    if isinstance(x, dict): return {str(k): jsonable(v) for k, v in x.items() if not str(k).startswith('_')}
    if isinstance(x, (list, tuple)): return [jsonable(v) for v in x]
    if isinstance(x, (np.floating,)): return None if not np.isfinite(x) else float(x)
    if isinstance(x, (np.integer,)): return int(x)
    if isinstance(x, (np.bool_,)): return bool(x)
    if isinstance(x, float): return None if not math.isfinite(x) else x
    if isinstance(x, (pd.Timestamp,)): return str(x)
    if isinstance(x, (np.ndarray, pd.Series, pd.DataFrame)): return None
    return x

def tidy(x):
    if isinstance(x, dict):
        o = {}
        for k, v in x.items():
            if isinstance(k, str) and k.startswith('_'): continue
            kk = '|'.join(str(int(i)) if isinstance(i, float) and float(i).is_integer() else str(i) for i in k) if isinstance(k, tuple) else str(k)
            o[kk] = tidy(v)
        return o
    if isinstance(x, (list, tuple)): return [tidy(v) for v in x]
    return jsonable(x)

# ===================================================================================================================== metrics and comparisons
def wcut(s, w):
    a, b = w; return s[(s.index >= a) & (s.index <= b)]

def dser(ra, rb): return np.minimum(rb, 0) ** 2 - np.minimum(ra, 0) ** 2

def mets(r):
    r = np.asarray(r, float)
    if len(r) < 2: return dict(cagr=None, maxdd=None, cvar5=None, calmar=None, sharpe=None, logg=None, mean=None, sd=None, n=int(len(r)), uw_share=None, uw_longest=None)
    uw = LS.under_water(r)
    return dict(cagr=LS.cagr(r) * 100, maxdd=LS.maxdd(r) * 100, cvar5=LS.cvar(r) * 100, calmar=LS.calmar(r), sharpe=LS.sharpe(r), logg=float(np.log1p(r).mean() * 365),
                mean=float(r.mean()), sd=float(r.std(ddof=1)), n=int(len(r)), uw_share=uw[0] * 100, uw_longest=uw[1])

def monthly_cvar(r):
    s = pd.Series(np.asarray(r, float), index=r.index) if isinstance(r, pd.Series) else None
    if s is None or len(s) < 60: return None
    m = (1 + s).groupby(s.index.tz_localize(None).to_period('M')).prod() - 1
    return float(LS.cvar(m.values) * 100)

def same(a, b): return bool(len(a) and np.max(np.abs(np.asarray(a, float) - np.asarray(b, float))) < EPS0)

def compare(ra, rb, key, seed, boot=True, extra_stats=()):
    """an arm's daily return series against its benchmark's on common days: metrics, paired-bootstrap Delta-CVaR (and extra stats), d_t"""
    j = pd.concat([ra.rename('a'), rb.rename('b')], axis=1).dropna(); a = j.a.values; b = j.b.values
    o = dict(a=mets(a), b=mets(b), n=int(len(a)), first=str(j.index[0].date()) if len(j) else None, last=str(j.index[-1].date()) if len(j) else None,
             a_mcvar=monthly_cvar(j.a), b_mcvar=monthly_cvar(j.b), identical=same(a, b))
    stats_ = ('cvar',) + tuple(extra_stats)
    for st in stats_:
        nm = 'dcvar' if st == 'cvar' else 'd' + st
        if o['identical']: o[nm] = dict(est=0., se=0., t=0., p=1., ci90=(0., 0.), ci95=(0., 0.), block=None, note='identical to the benchmark (|diff| < 1e-12 every day)')
        elif boot and len(a) > 30:
            pb = LS.paired_boot(a, b, st, B=B_BOOT, seed=seed, key=key)
            o[nm] = dict(est=pb['est'], se=pb['se'], t=pb['t'], p=pb['p'], ci90=pb['ci90'], ci95=pb['ci95'], block=pb['block'])
    d = dser(a, b); o['d_mean'] = float(d.mean()) if len(d) else 0.
    if len(d) > 30 and np.std(d) > 0 and not o['identical']:
        fb = LS.fixedb_t(d, key=key); o['d_t'] = fb['t']; o['d_p'] = fb['p_one']; o['d_nw'] = LS.newey_west(d, 10, key=key)['t']
    else: o['d_t'] = 0. if o['identical'] else None; o['d_p'] = 1.; o['d_nw'] = None
    o['_d'] = pd.Series(d, index=j.index); o['_ra'] = j.a; o['_rb'] = j.b
    return o

def boot_meanlog(ra, rb, key, seed):
    """paired stationary bootstrap of the mean daily log-return difference (a return claim's primary statistic, 2.8)"""
    j = pd.concat([ra.rename('a'), rb.rename('b')], axis=1).dropna()
    if same(j.a.values, j.b.values): return dict(est=0., se=0., t=0., p=1., ci95=(0., 0.), n=int(len(j)), note='identical')
    pb = LS.paired_boot(np.log1p(j.a.values), np.log1p(j.b.values), 'mean', B=B_BOOT, seed=seed, key=key)
    return dict(est=pb['est'], se=pb['se'], t=pb['t'], p=pb['p'], ci95=pb['ci95'], n=int(len(j)), ann_pts=pb['est'] * 365 * 100)

def s3_kill(est, se, applicable=True):
    """2.3: an S3 estimate of the same sign (> 0) survives; zero or opposite kills; 'contradicted' if opposite by more than 1 SE"""
    if not applicable or est is None: return dict(applicable=False, note='S3 kill not applicable')
    return dict(applicable=True, est=est, se=se, killed=bool(est <= 0), contradicted=bool(est < 0 and se and -est > se))

# ===================================================================================================================== family tests
def fam_matrix(cols):
    cols = {n: s for n, s in cols.items() if s is not None and len(s)}
    return pd.concat(cols, axis=1).sort_index() if cols else None

def spa_p(Dv, key, seed):
    """lib_stats.spa with one correction made before the run (not an edit of lib): Hansen's p = P*(T* >= T); lib compares with '>', which
    gives a p near 0 when the observed statistic T is 0 (every member worse than its benchmark). With T = 0 the p-values are set to 1."""
    sp = LS.spa(Dv, B=B_BOOT, seed=seed, key=key)
    o = dict(p=sp['p'], p_lower=sp['p_lower'], p_upper=sp['p_upper'], T=sp['T'], block=sp['block'], lib_p=sp['p'])
    if sp['T'] <= 0: o.update(p=1., p_lower=1., p_upper=1., corrected='T = 0: p set to 1 (lib gave %.4f)' % sp['p'])
    return o

def spa_stepm(cols, key):
    D = fam_matrix(cols)
    if D is None or D.shape[1] == 0: return None
    r = dict(cells=list(D.columns), days=int(D.shape[0]), first=str(D.index[0].date()), last=str(D.index[-1].date()))
    sp = spa_p(D.values, key, SEED_FAM); r['spa'] = sp
    sm = LS.stepm(D, B=B_BOOT, seed=SEED_FAM, key=key); r['stepm'] = {n: dict(t=float(t), p_adj=float(p)) for n, t, p in zip(sm['names'], sm['t'], sm['p_adj'])}
    return r

def pbo_of(cols, key, metric=None):
    D = fam_matrix(cols)
    if D is None: return dict(pbo=None, note='no cells')
    D = D.dropna()
    if D.shape[1] < 4: return dict(pbo=None, cells=int(D.shape[1]), note='fewer than 4 compared cells: PBO not computed (2.8)')
    pb = LS.pbo_cscv(D.values, S=16, metric=metric, key=key)
    return dict(pbo=pb['pbo'], n_comb=pb['n_comb'], cells=int(D.shape[1]), days=int(D.shape[0]), first=str(D.index[0].date()), last=str(D.index[-1].date()), names=list(D.columns))

def dsr_cells(cells_s2, N):
    """cells_s2: {name: d_t Series in S2}. DSR per cell with var_sr = the variance of the cells' per-day Sharpe ratios (floored at 1/n)"""
    mm = {n: LS.sr_moments(s.values) for n, s in cells_s2.items() if s is not None and len(s) > 30}
    srs = [m['sr'] for m in mm.values()]; out = {}
    for n, m in mm.items():
        vs = LS.var_sr_floor(srs, m['n']); out[n] = dict(dsr=LS.dsr(m['sr'], m['n'], N, m['skew'], m['kurt'], vs), sr=m['sr'], n=m['n'], skew=m['skew'], kurt=m['kurt'], var_sr=vs)
    return out

def dsr_N(fam):
    REG = lib.register(); bf = {'F-RISK': 2, 'F-SLEEVE': 1, 'F-FALLBACK': 0}.get(fam, 0)
    cnt = REG.T.count(fam) + bf
    return max(N_PLANNED.get(fam, 0), cnt), cnt

def arm_p(cells_by_window, windows):
    """intersection-union p of an arm: the largest one-sided fixed-b p over the cells and windows its pass names"""
    ps = [c.get('d_p', 1.) if c.get('d_p') is not None else 1. for w in windows for c in cells_by_window.get(w, {}).values()]
    return max(ps) if ps else 1.

# ===================================================================================================================== engine helpers
class Real:
    synthetic = False
    def __init__(self):
        self.I = LE.inputs()['I']; self.close = LE.engine_close()
    def engine(self, key, ex, cap, start, X=None, inp=None, **kw):
        r = LE.run(ex, X=X, capital=cap, start=start, key=key, inp=inp, **kw)
        v = LE.daily_value(r); d = r['days']; d = d[d.index <= lib.LAST_FULL]
        L = r['L']; L = L[L.time <= lib.LAST_FULL + pd.Timedelta(days=1)]
        yrs = max((v.index[-1] - v.index[0]).days / 365., 1e-9)
        return dict(value=v, ret=v.pct_change().dropna(), days=d, orders=int(len(L)), orders_yr=float(len(L) / yrs), orders_core=int((L.track == 'CORE').sum()), orders_bid=int((L.track == 'BID').sum()))
    def minutes(self): return LE.MinuteData('2016-01-01', '2026-12-09')
    def reduced(self, name, vp=None, force=False): return LE.reduced_inputs(name, vp=vp, force=force)
    def cm_variant(self, name): return build_cm_variant(name)

def mult_hook(m_daily, idx):
    """scale_fn('down') with a daily multiplier (known at that day's close, applied to the next day's bars)"""
    return LE.scale_fn(pd.Series(m_daily).reindex(idx).fillna(1.), mode='down')

def blend_hook(rule_daily, idx, w=.5):
    """core target = round((1 - w) E5 + w x rule of the previous close, 2) (core_risk_shape lib2.blend_fn, rounded to 0.01 as B4's hook)"""
    rb = LE.bar_of_day(pd.Series(rule_daily).reindex(idx))
    def f(E5, I_):
        r = np.where(np.isfinite(rb), rb, 0.)
        return np.where(np.isfinite(E5), np.clip(np.round((1 - w) * E5 + w * r, 2), 0., 1.), E5)
    return f

def replace_hook(rule_daily, idx):
    """the rule as the whole target (rounded to 0.01), where V7 has a target (E5 finite keeps the engine's own start)"""
    rb = LE.bar_of_day(pd.Series(rule_daily).reindex(idx))
    def f(E5, I_):
        r = np.where(np.isfinite(rb), rb, 0.)
        return np.where(np.isfinite(E5), np.clip(np.round(r, 2), 0., 1.), E5)
    return f

def px_series(close):
    """V.build's price convention: Coin Metrics PriceUSD (unlagged) before the first engine day, then the engine close"""
    cm = pd.read_csv(os.path.join(lib.FROZEN, 'cm_btc.csv'), parse_dates=['time']).set_index('time'); cm.index = cm.index.tz_localize('UTC')
    pre = cm.PriceUSD.dropna(); pre = pre[pre.index < close.index[0]]
    return pd.concat([pre, close]).astype(float)

# ===================================================================================================================== B4.1 caps
def cap_A(rv7, N):
    """Harvey-Liu (Bonferroni, trials.Trials.haircut) prior on S1 only; cap = max(0, min(1, 0.5 SR_prior / sigma))"""
    TR = lib.snap('trials').Trials
    x = wcut(rv7, (lib.S1[0], lib.S1[1])).values; n = len(x); mu = x.mean(); sd = x.std(ddof=1)
    t = mu / sd * np.sqrt(n); hc = TR.haircut(t, N); t_adj = hc['t_adj']
    sr_ann = mu / sd * np.sqrt(365); sr_prior = t_adj / np.sqrt(n) * np.sqrt(365); sig = sd * np.sqrt(365)
    cap = float(max(0., min(1., .5 * sr_prior / sig)))
    return dict(cap=cap, n=n, first=str(wcut(rv7, lib.S1).index[0].date()), sr_ann=sr_ann, t=t, N=N, haircut=hc, sr_prior=sr_prior, sigma_ann=sig, kelly_prior=sr_prior / sig)

def caps_BC(rv7, idx, years=range(2017, 2027)):
    """each 1 January from 2017: expanding mu, sigma of V7ns daily returns (from 2014-01-02, at least 3 years); B: 0.5 k* f, C: k* f"""
    rows = []; mB = pd.Series(1., index=idx); mC = pd.Series(1., index=idx)
    for y in years:
        x = rv7[(rv7.index >= T('2014-01-01')) & (rv7.index <= T(f'{y - 1}-12-31'))].values; n = len(x)
        if n < 3 * 365: continue
        mu = x.mean(); sd = x.std(ddof=1); f = mu / sd ** 2; S = mu / sd; k = S * S * n / (S * S * n + 1)
        cb = float(max(0., min(1., .5 * k * f))); cc = float(max(0., min(1., k * f)))
        rows.append(dict(year=y, n=n, mu=mu, sd=sd, f=f, S_day=S, kstar=k, cap_B=cb, cap_C=cc))
        sel = idx >= T(f'{y - 1}-12-31')                    # the value of day Y-1-12-31 applies to the bars of Y-01-01 on (bar_of_day)
        mB[sel] = cb; mC[sel] = cc
    return mB, mC, rows

def calmar_line(arm_mdd, pts):
    """the Calmar of the fixed-fraction line at the arm's MaxDD: linear in MaxDD through (MaxDD, Calmar) of fractions 0.5, 0.75, 1.0"""
    P = sorted(pts, key=lambda z: z[0])                     # MaxDD ascending (more negative first)
    xs = np.array([p[0] for p in P]); ys = np.array([p[1] for p in P])
    if arm_mdd <= xs[0]: i = 0
    elif arm_mdd >= xs[-1]: i = len(xs) - 2
    else: i = int(np.searchsorted(xs, arm_mdd) - 1)
    x0, x1, y0, y1 = xs[i], xs[i + 1], ys[i], ys[i + 1]
    return float(y0 + (y1 - y0) * (arm_mdd - x0) / (x1 - x0)) if x1 != x0 else float(y0)

def kelly_diagnostic(rv7, key, seed, N):
    """in-sample diagnostic (labelled; decides nothing): g(f) with bootstrap CIs, f* per prior, H9V per year"""
    TR = lib.snap('trials').Trials
    x = wcut(rv7, (lib.S1[0], lib.S2[1])).values; n = len(x); mu = x.mean(); sd = x.std(ddof=1); sig = sd * np.sqrt(365)
    block = LS.block_of(x); rng = np.random.default_rng(seed); idx = LS.sb_indices(n, B_BOOT, block, rng=rng)
    g = {}
    for f in (.25, .5, .75, 1.):
        est = float(np.log1p(f * x).mean() * 365); bs = np.log1p(f * x[idx]).mean(1) * 365
        g[f] = dict(g=est, lo90=float(np.percentile(bs, 5)), hi90=float(np.percentile(bs, 95)))
    sr_bt = mu / sd * np.sqrt(365); t = mu / sd * np.sqrt(n); hc = TR.haircut(t, N); sr_hl = hc['t_adj'] / np.sqrt(n) * np.sqrt(365)
    pri = {'Carver planning SR 0.24': .24, f'Harvey-Liu (N={N}, 2014-2025 in-sample)': sr_hl, 'backtest SR x 0.75': .75 * sr_bt}
    fs = {k: dict(sr=v, f_star=v / sig, half=.5 * v / sig) for k, v in pri.items()}
    h9 = []
    grid = np.arange(0., 5.0001, .01)
    for y in range(2017, 2027):
        z = rv7[(rv7.index >= T('2014-01-01')) & (rv7.index <= T(f'{y - 1}-12-31'))].values
        if len(z) < 3 * 365: continue
        m_, s_ = z.mean(), z.std(ddof=1); fl = m_ / s_ ** 2
        lg = np.array([np.log1p(np.maximum(f * z, -.999999)).mean() for f in grid]); fe = float(grid[int(np.argmax(lg))])
        z2 = z - .25 * m_; lg2 = np.array([np.log1p(np.maximum(f * z2, -.999999)).mean() for f in grid]); fe2 = float(grid[int(np.argmax(lg2))])
        h9.append(dict(year=y, f_lognormal=fl, f_emp=fe, ratio=fe / fl if fl > 0 else None, f_lognormal_hc25=.75 * fl, f_emp_hc25=fe2))
    return dict(label='in-sample diagnostic (2014-01-02..2025-12-08), decides nothing', n=n, sr_backtest=sr_bt, sigma_ann=sig, g=g, priors=fs, h9v=h9,
                h9v_share_emp_below_0_8=float(np.mean([r['f_emp'] < .8 * r['f_lognormal'] for r in h9])) if h9 else None, block=block)

def run_b41(P, K, Kinf, N_A):
    log('B4.1: walk-forward shrunk-Kelly cap on the core')
    seed = SEEDS['B4.1']; idx = P.I['idx']; out = dict(arms={})
    runs = {}
    for ex in ('cex0', 'cex25'):
        runs[('V7ns', ex)] = P.engine(Kinf, ex, 85., '2014-01-01', **LE.v7ns_kw())
        runs[('v7z', ex)] = P.engine(Kinf, ex, 85., '2014-01-01', share=0., **LE.v7ns_kw())
    rv7 = runs[('V7ns', 'cex0')]['ret']
    A = cap_A(rv7, N_A); mA = pd.Series(1., index=idx); mA[idx >= T('2021-12-31')] = A['cap']
    mB, mC, rowsBC = caps_BC(rv7, idx)
    out['cap_A'] = A; out['caps_BC'] = rowsBC; out['_m'] = dict(A=mA, B=mB, C=mC)
    for f in (.5, .75):
        runs[(f'fixed{f}', 'cex0')] = P.engine(Kinf, 'cex0', 85., '2014-01-01', X=dict(f=mult_hook(pd.Series(f, index=idx), idx)), **LE.v7ns_kw())
    runs[('fixed1.0', 'cex0')] = runs[('V7ns', 'cex0')]
    for a, m in (('A', mA), ('B', mB), ('C', mC)):
        arm = f'B4.1-{a}'
        runs[(arm, 'cex0')] = P.engine(K[arm], 'cex0', 85., '2014-01-01', X=dict(f=mult_hook(m, idx)), **LE.v7ns_kw())
        runs[(arm + '|v7z-engine', 'cex0')] = P.engine(K[arm], 'cex0', 85., '2014-01-01', X=dict(f=mult_hook(m, idx)), share=0., **LE.v7ns_kw())
    hold = P.close.pct_change().dropna()
    out['diagnostic'] = kelly_diagnostic(rv7, Kinf, seed + 7, N_A)
    for a in ('A', 'B', 'C'):
        arm = f'B4.1-{a}'; key = K[arm]; ra = runs[(arm, 'cex0')]['ret']; rn = rv7; rz = runs[('v7z', 'cex0')]['ret']; cell = {}
        wins = ('S2', 'S3') if a == 'A' else ('S1', 'S2', 'S3')
        for w in wins:
            ww = W41[w]; c = compare(wcut(ra, ww), wcut(rn, ww), key, seed)
            zz = mets(wcut(rz, ww).reindex(wcut(ra, ww).index).dropna().values)
            ff = {f: mets(wcut(runs[(f'fixed{f}', 'cex0')]['ret'], ww).reindex(wcut(ra, ww).index).dropna().values) for f in (.5, .75, 1.0)}
            line = calmar_line(c['a']['maxdd'], [(ff[f]['maxdd'], ff[f]['calmar']) for f in (.5, .75, 1.0)])
            hz = mets(wcut(hold, ww).reindex(wcut(ra, ww).index).dropna().values)
            ze = runs[(arm + '|v7z-engine', 'cex0')]['ret']; cz = compare(wcut(ze, ww), wcut(rz, ww), key, seed + 3)
            c.update(v7z=zz, fixed=ff, hold=hz, calmar_line=line, on_v7z_engine={k_: v_ for k_, v_ in cz.items() if not k_.startswith('_')})
            cond = dict(maxdd_better=bool(c['a']['maxdd'] > c['b']['maxdd']), cvar_better=bool(c['dcvar']['est'] > 0), cvar_p=bool(c['dcvar']['p'] < .05),
                        cvar_t=bool(c['dcvar']['t'] >= 3.8), cagr_ni=bool(c['a']['cagr'] >= c['b']['cagr'] - 1.),
                        calmar_above_line=bool(c['a']['calmar'] is not None and np.isfinite(c['a']['calmar']) and c['a']['calmar'] > line))
            c['cond'] = cond; c['own_ok'] = all(cond.values())
            c['equiv_remove_rangebid'] = not bool(c['a']['cvar5'] > zz['cvar5'] and c['a']['cagr'] >= zz['cagr'] - 1.)
            cell[w] = c
        cell['orders'] = dict(arm_yr=runs[(arm, 'cex0')]['orders_yr'], v7ns_yr=runs[('V7ns', 'cex0')]['orders_yr'])
        out['arms'][arm] = cell
    out['_runs'] = runs
    return out

def b41_checks(P, K, R41, arm):
    """2.11 checks for a B4.1 survivor: (d) the three cost levels (Delta-CVaR of the same sign at cex0, cex10, cex25 in its windows);
    (b) S0 for arm A: its frozen cap on S0 (engine from 2011-08-19 at cex25), killed if the S0 Delta-CVaR is below -1 SE"""
    key = K[arm]; idx = P.I['idx']; m = R41['_m'][arm[-1]]; out = {}
    wins = ('S2',) if arm.endswith('A') else ('S1', 'S2'); sg = {}
    for ex in ('cex0', 'cex10', 'cex25'):
        ra = P.engine(key, ex, 85., '2014-01-01', X=dict(f=mult_hook(m, idx)), **LE.v7ns_kw())['ret']; rb = P.engine(key, ex, 85., '2014-01-01', **LE.v7ns_kw())['ret']
        sg[ex] = {w: float(LS.cvar(wcut(ra, W41[w]).values) - LS.cvar(wcut(rb, W41[w]).reindex(wcut(ra, W41[w]).index).values)) for w in wins}
    share = float(np.mean([v > 0 for e in sg.values() for v in e.values()])); out['cost_levels'] = dict(dcvar=sg, share_same_sign=share, ok=share >= .7)
    if arm.endswith('A'):
        cap = R41['cap_A']['cap']; m0 = pd.Series(cap, index=idx)
        ra = P.engine(key, 'cex25', 85., str(S0B[0].date()), X=dict(f=mult_hook(m0, idx)), **LE.v7ns_kw())['ret']; rb = P.engine(key, 'cex25', 85., str(S0B[0].date()), **LE.v7ns_kw())['ret']
        c = compare(wcut(ra, S0B), wcut(rb, S0B), key, SEEDS['B4.1'] + 11)
        out['s0'] = dict(dcvar=c['dcvar'], killed=bool(c['dcvar']['est'] < -c['dcvar']['se']), n=c['n'])
    out['ok'] = bool(out['cost_levels']['ok'] and not out.get('s0', {}).get('killed', False))
    return out

# ===================================================================================================================== B4.2 harvest sleeve with limits
@njit(cache=False)
def hv_sim(H, L, C, V, vol, gate, k, m, widen, day, nd, fee, eps, cap, cash0, s, e, minabs, minbtc, nrule, Nfix,
           policy, E0, dl_frac, dl_mode, sig_d, K_d, dd_hard, dd_soft, vk):
    """the harvest part of the frozen unified() (lib_engine.harvest_engine arithmetic) with hooks: nrule 0 = fixed N (Nfix), 1 = the live
    N = min(20, floor(W / (minimum x 1.02))); policy 0 none, 1 coded limits (1), 2 vol-scaled limits (e); per-day evaluation at the day's
    last bar; a breach on day d pauses day d + 1 (no new lots; free cash to the core pool at the day's first bar; it comes back at the first
    unpaused day); the pool earns the core's daily return K_d[d] / K_d[d-1] - 1. With policy 0 and nrule 0 it equals harvest_engine."""
    cash = cash0; qty = np.zeros(21); ent = np.zeros(21); tp = np.zeros(21); nl = 0; anchor = C[s]
    Vd = np.full(nd, np.nan); Xd = np.full(nd, np.nan); Id = np.full(nd, np.nan); DDd = np.full(nd, np.nan); LOSS = np.full(nd, np.nan); BR = np.zeros(nd)
    PZ = np.zeros(nd); SO = np.zeros(nd); LVd = np.full(nd, np.nan); IN = np.zeros(nd); OUT = np.zeros(nd); NBUY = np.zeros(nd); NSELL = np.zeros(nd)
    pnl = [0.0][:0]
    X = 0.; Vprev = cash0; LVprev = 0.; idx_ = 1.; peak = 1.; paused = False; soft = False; was_paused = False; in_d = 0.; out_d = 0.; Kprev = np.nan; acct_prev = E0
    for t in range(s, e):
        d = day[t]
        if t == s or day[t] != day[t - 1]:
            if paused:
                if cash > 0: X += cash; out_d += cash; cash = 0.
            elif was_paused and X > 0:
                cash += X; in_d += X; X = 0.
        i = 0
        while i < nl:
            if H[t] > tp[i] * (1 + eps) and V[t] > 0:
                q = min(qty[i], cap * V[t]); cash += q * tp[i] * (1 - fee); qty[i] -= q
                if qty[i] <= 1e-12:
                    pnl.append(tp[i] * (1 - fee) / (ent[i] * (1 + fee)) - 1); NSELL[d] += 1
                    for j in range(i, nl - 1):
                        qty[j] = qty[j + 1]; ent[j] = ent[j + 1]; tp[j] = tp[j + 1]
                    nl -= 1; continue
            i += 1
        LV = 0.
        for j in range(nl): LV += qty[j] * C[t]
        if nl == 0: anchor = max(anchor, C[t])
        v = vol[t]
        W = cash + LV
        mn_px = max(minabs, minbtc * C[t])
        N = Nfix if nrule == 0 else min(20, int(W / (mn_px * 1.02))) if mn_px > 0 else 20
        if (not paused) and (not soft) and v == v and nl < N and N > 0 and cash > 1e-9 and gate[t]:
            s0 = max(k[t] * v, .01); ref = anchor if nl == 0 else ent[nl - 1]; lv = ref * (1 - min(.6, s0 * widen[t] ** nl))
            if L[t] < lv * (1 - eps) and V[t] > 0:
                target = min(cash, W / N, W - LV); mx = cap * V[t] * lv
                if target >= max(minabs, minbtc * lv) and mx >= .2 * target:
                    amt = min(target, mx); q = amt / (lv * (1 + fee)); qty[nl] = q; ent[nl] = lv; tp[nl] = lv * (1 + max(m[t] * v, 2 * fee + .003)); nl += 1; cash -= amt
                    NBUY[d] += 1
        last = (t == e - 1) or (day[t + 1] != d)
        if last:
            LVc = 0.
            for j in range(nl): LVc += qty[j] * C[t]
            Vn = cash + LVc
            if Kprev == Kprev and K_d[d] == K_d[d] and Kprev > 0: X = X * (K_d[d] / Kprev)
            if K_d[d] == K_d[d]: Kprev = K_d[d]
            base = Vprev + in_d - out_d; pn = Vn - base; loss = max(0., -pn)
            if base > 1e-9: idx_ = idx_ * (Vn / base)
            if idx_ > peak: peak = idx_
            dd = 1. - idx_ / peak
            br = False; so = False
            if policy == 1:
                lim = dl_frac * (E0 if dl_mode == 0 else acct_prev)
                br = (loss > lim) or (dd > dd_hard)
            elif policy == 2:
                lim = vk * sig_d[d] * max(LVprev, LVc) if sig_d[d] == sig_d[d] else 1e300
                br = (loss > lim and loss > 1e-12) or (dd > dd_hard); so = dd > dd_soft
            Vd[d] = Vn; Xd[d] = X; Id[d] = idx_; DDd[d] = dd; LOSS[d] = loss; BR[d] = 1. if br else 0.; PZ[d] = 1. if paused else 0.; SO[d] = 1. if soft else 0.
            LVd[d] = LVc; IN[d] = in_d; OUT[d] = out_d
            acct_prev = (K_d[d] if K_d[d] == K_d[d] else 0.) + Vn + X
            was_paused = paused; paused = br; soft = so and not br
            in_d = 0.; out_d = 0.; Vprev = Vn; LVprev = LVc
    return Vd, Xd, Id, DDd, LOSS, BR, PZ, SO, LVd, IN, OUT, NBUY, NSELL, np.array(pnl), nl

def _hv_raw(b5, vol5, gate5, k5, m5, w5, budget, fee, minabs, minbtc, nrule=1, Nfix=20, policy=0, E0=0., dl_frac=.05, dl_mode=0, sig_day=None, K_day=None,
            dd_hard=.20, dd_soft=.10, vk=2.5, eps=.0005, cap=.1):
    """run hv_sim on the 5-minute bars b5 (right-labelled; engine days); sig_day / K_day: daily Series by engine day"""
    day_lab = (b5.index - pd.Timedelta(seconds=1)).floor('D'); d0 = day_lab[0]
    day = ((day_lab - d0).days).values.astype(np.int64); nd = int(day[-1]) + 1
    days = pd.DatetimeIndex([d0 + pd.Timedelta(days=i) for i in range(nd)])
    sig = np.full(nd, np.nan) if sig_day is None else pd.Series(sig_day).reindex(days - pd.Timedelta(days=1)).values.astype(float)
    Kd = np.full(nd, np.nan) if K_day is None else pd.Series(K_day).reindex(days).values.astype(float)
    r = hv_sim(b5.high.values.astype(float), b5.low.values.astype(float), b5.close.values.astype(float), b5.volume.values.astype(float), np.asarray(vol5, float),
               np.asarray(gate5, np.bool_), np.asarray(k5, float), np.asarray(m5, float), np.asarray(w5, float), day, nd, float(fee), float(eps), float(cap), float(budget),
               0, len(b5), float(minabs), float(minbtc), int(nrule), int(Nfix), int(policy), float(E0), float(dl_frac), int(dl_mode), sig, Kd, float(dd_hard), float(dd_soft), float(vk))
    cols = ['V', 'X', 'idx', 'dd', 'loss', 'breach', 'paused', 'soft', 'LV', 'inflow', 'outflow', 'buys', 'sells']
    D = pd.DataFrame({c: r[i] for i, c in enumerate(cols)}, index=days)
    return dict(D=D.dropna(subset=['V']), pnl=r[13], open=int(r[14]))

hv_run = lib.guarded(_hv_raw)

@njit(cache=False)
def cb_lim(sig, eo, xh, xc, c, day, nd, i0, i1, T_, tp, tt, fee, cash0, minabs, minbtc, policy, E0, dl_frac, dd_hard):
    """the L.6 crash-buy (one position; entry at the ask open of the minute after the signal; exit at entry x (1 + tp) when a later minute's
    high > target x (1 + tt), else at the bid close of the T-th minute; lib_engine.sim_tp) as a sleeve of cash0 USD with the 2.6 minimum,
    under the coded limits (1) evaluated at each day's last minute (a breach day pauses new entries the next day). policy 0 = no pause."""
    cash = cash0; pos = False; e_ = 0.; q = 0.; ei = 0; xi_end = 0; tg = 0.
    Vd = np.full(nd, np.nan); BR = np.zeros(nd); PZ = np.zeros(nd); NT = np.zeros(nd)
    R = [0.0][:0]; Vprev = cash0; idx_ = 1.; peak = 1.; paused = False
    t = i0
    while t < i1:
        d = day[t]
        if pos:
            if t > ei:
                hit = xh[t] > tg * (1. + tt)
                if hit or t >= xi_end:
                    px = tg if hit else xc[t]; rr = px * (1. - fee) / (e_ * (1. + fee)) - 1.; cash = cash * (1. + rr); R.append(rr); pos = False; NT[d] += 1
        elif (not paused) and sig[t] and t + T_ < i1:
            ei_ = t + 1; e2 = eo[ei_]
            if cash >= max(minabs, minbtc * e2):
                pos = True; ei = ei_; e_ = e2; xi_end = ei_ + T_ - 1; tg = e_ * (1. + tp); q = cash / (e_ * (1. + fee))
        last = (t == i1 - 1) or (day[t + 1] != d)
        if last:
            Vn = q * c[t] if (pos and t >= ei) else cash
            if Vprev > 1e-9: idx_ = idx_ * Vn / Vprev
            if idx_ > peak: peak = idx_
            dd = 1. - idx_ / peak; loss = max(0., Vprev - Vn)
            br = policy == 1 and ((loss > dl_frac * E0) or (dd > dd_hard))
            Vd[d] = Vn; BR[d] = 1. if br else 0.; PZ[d] = 1. if paused else 0.; paused = br; Vprev = Vn
        t += 1
    return Vd, BR, PZ, NT, np.array(R)

def _cb_raw(D, i0, i1, fee, cash0, minabs, minbtc, policy, E0, dl_frac=.05, dd_hard=.20):
    rule = LE.CRASHBUY; N = rule['N']; c = D.c; X = D.exe_bitstamp()
    rN = np.full(len(c), np.nan); rN[N:] = c[N:] / c[:-N] - 1
    with np.errstate(invalid='ignore'): sig = np.ascontiguousarray((rN <= -rule['x']) & np.isfinite(D.sig1))
    d0 = D.day[i0]; day = (D.day - d0).astype(np.int64); nd = int(day[i1 - 1]) + 1
    r = cb_lim(sig, np.ascontiguousarray(X['eo']), np.ascontiguousarray(X['xh']), np.ascontiguousarray(X['xc']), c, day, nd, i0, i1, rule['T'], rule['y'], X['tt'], float(fee), float(cash0),
               float(minabs), float(minbtc), int(policy), float(E0), float(dl_frac), float(dd_hard))
    days = pd.to_datetime((np.arange(nd) + d0) * 86400, unit='s', utc=True)
    return dict(D=pd.DataFrame(dict(V=r[0], breach=r[1], paused=r[2], trades=r[3]), index=days).dropna(subset=['V']), R=r[4])

cb_run = lib.guarded(_cb_raw)

def harvest_inputs_live(I, fees, key=None):
    """the live harvest's inputs on the engine's 5-minute bars: vol5 (previous day's 30-day SD), the frozen meta_gate (threshold 0.8) and
    the yearly k, m, widen of the frozen harvest_walk at each fee (cash 500, cap 0.1; app/engine.py::harvest_params, prep)"""
    M = LE.W7.V.M; d = I['d']; idx = I['idx']; dt = idx + pd.Timedelta(days=1); b5 = I['b5']
    cm = pd.read_csv(os.path.join(lib.FROZEN, 'cm_btc.csv'), parse_dates=['time']).set_index('time'); cm.index = cm.index.tz_localize('UTC')
    pre = cm.PriceUSD.dropna(); pre = pre[pre.index < idx[0]]; px = pd.concat([pre, d.close])
    F = M.features(px, pd.concat([pd.Series(np.nan, index=pre.index), d.volume]), cm)
    g = M.meta_gate(d, F, idx[0].strftime('%Y-%m-%d'), .8)
    gate5 = pd.Series(g.values, index=dt).reindex(b5.index, method='ffill').fillna(True).values.astype(bool)
    lr = np.log(d.close).diff(); vol = lr.rolling(30, min_periods=30).std(); may = d.close / d.close.rolling(200, min_periods=200).mean()
    vol5 = pd.Series(vol.values, index=dt).reindex(b5.index, method='ffill').values; may5 = pd.Series(may.values, index=dt).reindex(b5.index, method='ffill').values
    day = np.clip(np.searchsorted(idx.values, (b5.index - pd.Timedelta(seconds=1)).floor('D').values), 0, len(idx) - 1)
    ch = {}; prm = {}
    for fk, fee in fees.items():
        _, choices = M.harvest_walk(b5, vol5, may5, day, len(idx), 500., fee, .1, b5.index[-1])
        ch[fk] = [tuple(float(v) for v in x) for x in choices]
        n = len(b5); ks, ms, ws = [np.full(n, x) for x in (M.DEFAULT[0], M.DEFAULT[1], M.DEFAULT[3])]
        for y, kk, mm, vv, ww in choices:
            cu = int(np.searchsorted(b5.index, T(f'{int(y)}-01-01'))); ks[cu:], ms[cu:], ws[cu:] = kk, mm, ww
        prm[fk] = (ks, ms, ws)
    gd = pd.Series(g.values, index=idx)
    return dict(vol5=vol5, gate5=gate5, prm=prm, choices=ch, gate_share={str(y): float(gd[gd.index.year == y].mean()) for y in range(2016, 2027)})

def pause_episodes(D):
    p = D.paused.values > 0; ep = []; i = 0
    while i < len(p):
        if p[i]:
            j = i
            while j + 1 < len(p) and p[j + 1]: j += 1
            ep.append((D.index[i], D.index[j])); i = j + 1
        else: i += 1
    return ep

def run_b42(P, K, Kinf, HI, sig_hat):
    log('B4.2: firing audit of the coded sleeve limits')
    seed = SEEDS['B4.2']; I = P.I; b5 = I['b5']; sel = (b5.index > T('2016-01-01')) & (b5.index <= T('2026-12-09'))
    bs = b5[sel]; vol5 = HI['vol5'][sel]; gate5 = HI['gate5'][sel]
    out = dict(cells={}, decision={}, strike_rule='not replayable: lib cannot recompute the route\'s own R3 test walk-forward; (b) = the loss limits (1) alone',
               walk_choices=HI['choices'], gate_share=HI['gate_share'])
    sims = {}; acct = {}; cores = {}
    for C in (85., 250., 1000.):
        mn = LE.min_rule_X(C)
        for fk, fee, ex in (('f0', 0., 'cex0'), ('f25', .0025, 'cex25')):
            ks, ms, ws = (a[sel] for a in HI['prm'][fk])
            kc = K['B4.2-b']
            core = P.engine(kc, ex, C / 2., '2016-01-01', **LE.v7ns_kw()); off = P.engine(K['B4.2-off'], ex, C, '2016-01-01', **LE.v7ns_kw())
            cores[(C, fk)] = (core, off); Kv = core['value']
            for pol, nm, arm in ((0, 'none', 'B4.2-b'), (1, 'b', 'B4.2-b'), (2, 'e', 'B4.2-e')):
                sims[(C, fk, nm)] = hv_run(bs, vol5, gate5, ks, ms, ws, C / 2., fee, mn['minabs'], mn['minbtc'], nrule=1, policy=pol, E0=C, dl_mode=0, sig_day=sig_hat, K_day=Kv, key=K[arm])
            sims[(C, fk, 'b_refresh')] = hv_run(bs, vol5, gate5, ks, ms, ws, C / 2., fee, mn['minabs'], mn['minbtc'], nrule=1, policy=1, E0=C, dl_mode=1, sig_day=sig_hat, K_day=Kv, key=K['B4.2-b'])
            for nm in ('none', 'b', 'e', 'b_refresh'):
                Dd = sims[(C, fk, nm)]['D']; A_ = (Kv.reindex(Dd.index) + Dd.V + Dd.X.fillna(0.)).dropna()
                acct[(C, fk, nm)] = A_
            acct[(C, fk, 'off')] = off['value']
    def sleeve_ret(Dd):
        return (Dd.idx / Dd.idx.shift(1)).dropna() - 1
    def window_stats(C, fk, nm, w):
        ww = W42[w]; Dd = sims[(C, fk, nm)]['D']; Dw = wcut(Dd, ww); yrs = max(len(Dw) / 365., 1e-9)
        on = ((Dw.breach > 0) & (Dw.breach.shift(1).fillna(0.) == 0)).sum()
        r = wcut(sleeve_ret(Dd), ww)
        return dict(firings=int(on), firings_yr=float(on / yrs), paused_days=int((Dw.paused > 0).sum()), soft_days=int((Dw.soft > 0).sum()), days=int(len(Dw)),
                    sleeve=mets(r.values), buys=int(Dw.buys.sum()), sells=int(Dw.sells.sum()), mean_lots_value=float(Dw.LV.mean()), mean_pool=float(Dw.X.fillna(0.).mean()))
    for C in (85., 250., 1000.):
        for fk in ('f0', 'f25'):
            cell = {}
            for w in ('S1', 'S2', 'S3'):
                ww = W42[w]; st = {nm: window_stats(C, fk, nm, w) for nm in ('none', 'b', 'e', 'b_refresh')}
                ra = {nm: acct[(C, fk, nm)].pct_change().dropna() for nm in ('none', 'b', 'e', 'off', 'b_refresh')}
                cmp_ = {}
                cmp_['b_vs_none'] = compare(wcut(ra['b'], ww), wcut(ra['none'], ww), K['B4.2-b'], seed)
                cmp_['e_vs_none'] = compare(wcut(ra['e'], ww), wcut(ra['none'], ww), K['B4.2-e'], seed + 1)
                cmp_['off_vs_b'] = compare(wcut(ra['off'], ww), wcut(ra['b'], ww), K['B4.2-off'], seed + 2)
                eps_ = {}
                for nm in ('b', 'e'):
                    Dp = sims[(C, fk, nm)]['D']; Dn = sims[(C, fk, 'none')]['D']; tot = 0.; neps = 0
                    for a, z in pause_episodes(wcut(Dp, ww)):
                        prev = Dp.index[Dp.index < a]
                        if not len(prev): continue
                        p0 = prev[-1]
                        sl_none = float(Dn.V.get(z, np.nan) - Dn.V.get(p0, np.nan)); sl_pol = float((Dp.V.get(z) - Dp.V.get(p0)) - (Dp.inflow.loc[a:z].sum() - Dp.outflow.loc[a:z].sum()))
                        pool_gain = float(Dp.X.get(z, 0.) - Dp.X.get(p0, 0.) - (Dp.outflow.loc[a:z].sum() - Dp.inflow.loc[a:z].sum()))
                        tot += (sl_none - sl_pol) - pool_gain; neps += 1
                    eps_[nm] = dict(episodes=neps, account_pnl_forgone_usd=tot, per_episode_usd=tot / neps if neps else None)
                cell[w] = dict(stats=st, cmp=cmp_, forgone=eps_, acct={nm: mets(wcut(ra[nm], ww).values) for nm in ra})
            out['cells'][(C, fk)] = cell
    # decision rule (85 USD primary)
    def keep_criterion(C, fk, nm, w):
        s = out['cells'][(C, fk)][w]['stats']; sn = s['none']['sleeve']; sp = s[nm]['sleeve']
        cost = (sn['cagr'] - sp['cagr']) if sn['cagr'] is not None and sp['cagr'] is not None else None
        cut = (1 - abs(sp['maxdd']) / abs(sn['maxdd'])) if sn['maxdd'] not in (None, 0) and sp['maxdd'] is not None else None
        rare = s[nm]['firings_yr'] <= 3 and cost is not None and cost <= 1.
        return dict(firings_yr=s[nm]['firings_yr'], cagr_cost_pts=cost, maxdd_cut=cut, rare_and_cheap=bool(rare), maxdd_cut_25=bool(cut is not None and cut >= .25), ok=bool(rare or (cut is not None and cut >= .25)))
    dec = {}
    for C in (85., 250., 1000.):
        for fk in ('f0', 'f25'):
            dec[(C, fk)] = {nm: {w: keep_criterion(C, fk, nm, w) for w in ('S1', 'S2')} for nm in ('b', 'e', 'b_refresh')}
    out['decision'] = dec
    for C in (85., 250., 1000.):
        for fk in ('f0', 'f25'):
            for w in ('S1', 'S2', 'S3'):
                cm_ = out['cells'][(C, fk)][w]['cmp']
                ce = cm_['e_vs_none']; co = cm_['off_vs_b']
                ce['cond'] = dict(keep_criterion=bool(dec[(C, fk)]['e'][w]['ok']) if w != 'S3' else None, cvar_better=bool(ce['dcvar']['est'] > 0), cvar_p=bool(ce['dcvar']['p'] < .05), cvar_t=bool(ce['dcvar']['t'] >= 3.8))
                co['cond'] = dict(cvar_better=bool(co['dcvar']['est'] > 0), cvar_p=bool(co['dcvar']['p'] < .05), cvar_t=bool(co['dcvar']['t'] >= 3.8),
                                  maxdd_no_worse=bool(co['a']['maxdd'] >= co['b']['maxdd']), cagr_ni=bool(co['a']['cagr'] >= co['b']['cagr'] - 1.))
                co['sleeve_earns_risk'] = bool(co['b']['cagr'] - co['a']['cagr'] >= 1. and co['b']['cvar5'] >= co['a']['cvar5'])
                for c_ in (ce, co): c_['own_ok'] = all(v for v in c_['cond'].values() if v is not None)
    out['_sims'] = sims; out['_acct'] = acct; out['_cores'] = cores
    # crash-buy shadow (descriptive): no pause vs the coded limits (1)
    D = P.minutes(); i0, i1 = 0, len(D.c); cbs = {}
    for C in (85., 250., 1000.):
        mn = LE.min_rule_X(C)
        for fk, fee in (('f0', 0.), ('f25', .0025)):
            for pol, nm in ((0, 'none'), (1, 'b')):
                cbs[(C, fk, nm)] = cb_run(D, i0, i1, fee, C / 2., mn['minabs'], mn['minbtc'], pol, C, key=K['B4.2-crashbuy-shadow'])
    cbo = {}
    for (C, fk, nm), r in cbs.items():
        if nm != 'b': continue
        o = {}
        for w in ('S1', 'S2', 'S3'):
            ww = W42[w]; Db = wcut(r['D'], ww); Dn = wcut(cbs[(C, fk, 'none')]['D'], ww); yrs = max(len(Db) / 365., 1e-9)
            on = ((Db.breach > 0) & (Db.breach.shift(1).fillna(0.) == 0)).sum()
            rb = Db.V.pct_change().dropna(); rn = Dn.V.pct_change().dropna()
            o[w] = dict(firings_yr=float(on / yrs), paused_days=int((Db.paused > 0).sum()), trades_b=int(Db.trades.sum()), trades_none=int(Dn.trades.sum()), sleeve_b=mets(rb.values), sleeve_none=mets(rn.values))
        cbo[(C, fk)] = o
    out['crashbuy_shadow'] = cbo; out['_cbs'] = cbs
    del D
    return out

# ===================================================================================================================== B4.3 components and the blend
def r3_tsmom(C, Ls=(7, 14, 28, 56, 112, 224)):
    """competitive/scripts/bench.py R3_tsmom"""
    return sum((C > C.shift(l)).astype(float) for l in Ls).where(C.shift(max(Ls)).notna()) / len(Ls)

def donch(C, N, X):
    """bench.py donch: long when the close > the previous N closes' max, flat when it < the previous X closes' min"""
    hi = C.shift(1).rolling(N).max(); lo = C.shift(1).rolling(X).min()
    st = np.zeros(len(C)); s = 0.; c = C.values; h = hi.values; l = lo.values
    for i in range(len(C)):
        if np.isnan(h[i]) or np.isnan(l[i]): st[i] = np.nan; continue
        if s == 0 and c[i] > h[i]: s = 1.
        elif s == 1 and c[i] < l[i]: s = 0.
        st[i] = s
    return pd.Series(st, index=C.index)

def r5_donch_ens(C, Ns=(10, 20, 40, 80, 160, 320)):
    return sum(donch(C, N, N // 2) for N in Ns) / float(len(Ns))

def zar_model(C, n):
    """Zarattini-Pagani-Barbon: enter when the close equals the n-day high of closes (including the day); trailing stop = the n-day Donchian
    midline at entry, raised to the day's midline after each day it is not hit (never lowered); exit when the close is below the stop in
    force from the previous day. Returns the binary position known at each close."""
    c = C.values; hi = C.rolling(n, min_periods=n).max().values; lo = C.rolling(n, min_periods=n).min().values; mid = (hi + lo) / 2
    st = np.full(len(c), np.nan); pos = 0.; stop = np.nan
    for i in range(len(c)):
        if np.isnan(hi[i]): continue
        if pos == 1.:
            if c[i] < stop: pos = 0.; stop = np.nan
            else: stop = max(stop, mid[i])
        elif c[i] >= hi[i]:
            pos = 1.; stop = mid[i]
        st[i] = pos
    return pd.Series(st, index=C.index)

ZN = (5, 10, 20, 30, 60, 90, 150, 250, 360)
def zar_combo(C, form='a', ns=ZN):
    P = {n: zar_model(C, n) for n in ns}
    if form == 'a': return sum(P.values()) / float(len(ns))
    s90 = np.log(C).diff().rolling(90, min_periods=90).std() * np.sqrt(365)
    w = np.minimum(.25 / s90, 2.)
    return sum(P[n] * w for n in ns) / float(len(ns))

EWMAC = ((4, 16, 7.5), (8, 32, 5.3), (16, 64, 3.75))
def ewmac_long(C, specs=EWMAC, vol_span=35):
    sd = C.diff().ewm(span=vol_span, min_periods=10).std()
    fc = []
    for f, s, sc in specs:
        raw = C.ewm(span=f, min_periods=1).mean() - C.ewm(span=s, min_periods=1).mean()
        fc.append((raw / sd * sc).clip(-20, 20))
    comb = sum(fc) / float(len(fc))
    return (comb > 0).astype(float).where(comb.notna())

def components(px, scale=1.0):
    """the four exposures (lookbacks multiplied by `scale` for the specification curve)"""
    sc = lambda L: max(2, int(round(L * scale)))
    R3 = r3_tsmom(px, tuple(sc(l) for l in (7, 14, 28, 56, 112, 224)))
    R5 = r5_donch_ens(px, tuple(sc(n) for n in (10, 20, 40, 80, 160, 320)))
    Z = zar_combo(px, 'a', tuple(sc(n) for n in ZN))
    E = ewmac_long(px, tuple((sc(f), sc(s), k) for f, s, k in EWMAC))
    return dict(R3=R3, R5=R5, ZCombo=Z, EWMAC=E)

def fidelity_gate(px):
    """Combo (b), close to close, gross, 2015-01-01..2025-03-19 vs the paper's Table 1 (Sharpe 1.58, MaxDD 19%)"""
    w = zar_combo(px, 'b'); r = px.pct_change(); pr = (w.shift(1) * r)
    pr = pr[(pr.index >= T('2015-01-01')) & (pr.index <= T('2025-03-19'))].fillna(0.)
    m = mets(pr.values)
    ok = abs(m['sharpe'] - 1.58) <= .10 and abs(abs(m['maxdd']) - 19.) <= 3.
    return dict(sharpe=m['sharpe'], maxdd=m['maxdd'], cagr=m['cagr'], mean_exposure=float(w[(w.index >= T('2015-01-01')) & (w.index <= T('2025-03-19'))].mean()),
                paper=dict(sharpe=1.58, maxdd=-19.), ok=bool(ok), n=m['n'])

def build_cm_variant(name):
    """C9a (no on-chain columns), C10a / C10b (on-chain columns lagged 3 / 7 rows): a modified copy of frozen/cm_btc.csv in the scratch
    folder, the frozen V.build on the engine's 5-minute bars (they reproduce I['E0'] exactly), Prep, the cex0 and cex25 replays"""
    W7 = LE.W7; V = W7.V; M = V.M; B = LE.inputs(); I = B['I']
    os.makedirs(SCR, exist_ok=True); p = os.path.join(SCR, f'cm_{name}.pkl')
    if os.path.exists(p):
        dd = pickle.load(open(p, 'rb')); Ix = dict(I); Ix['E0'] = dd['E0']
        return dict(I=Ix, P=W7.Z.Prep(Ix, B['F']), trips=dd['trips'], E0=dd['E0'])
    cm = pd.read_csv(os.path.join(lib.FROZEN, 'cm_btc.csv'))
    oc = [c for c in cm.columns if c not in ('time', 'PriceUSD')]
    if name == 'C9a': cm[oc] = np.nan
    elif name == 'C10a': cm[oc] = cm[oc].shift(3)
    elif name == 'C10b': cm[oc] = cm[oc].shift(7)
    path = os.path.join(SCR, f'cm_{name}.csv'); cm.to_csv(path, index=False)
    b5 = I['b5'][['open', 'high', 'low', 'close', 'volume']]; L0 = M.load
    try:
        M.load = lambda a: b5
        Iv = V.build(None, None, path, None, tfs=())
    finally: M.load = L0
    Ix = dict(I); Ix['E0'] = Iv['E0']; P = W7.Z.Prep(Ix, B['F'])
    trips = {ex: W7.Y6.replay(P, ex) for ex in ('cex0', 'cex25')}
    out = dict(I=Ix, P=P, trips=trips, E0=Iv['E0'])
    pickle.dump(dict(E0=Iv['E0'], trips=trips), open(p, 'wb'), protocol=5); os.remove(path)
    return out

def run_b43(P, K, Kinf, fid):
    log('B4.3: 50/50 blend of V7ns with the trend ensemble')
    seed = SEEDS['B4.3']; idx = P.I['idx']; out = dict(fidelity=fid)
    px = px_series(P.close); comps = components(px)
    names = ['R3', 'R5', 'ZCombo', 'EWMAC'] if fid['ok'] else ['R3', 'R5', 'EWMAC']
    ens = sum(comps[n] for n in names) / float(len(names)); out['ensemble_members'] = names
    out['_ens'] = ens; out['_comps'] = comps
    cd = {n: comps[n].reindex(idx) for n in comps}; ed = ens.reindex(idx)
    out['exposure'] = {n: {w: float(wcut(cd[n], W3[w]).mean()) for w in W3} for n in cd}
    out['exposure']['ensemble'] = {w: float(wcut(ed, W3[w]).mean()) for w in W3}
    runs = {}
    for cap in (85., 250., 1000.):
        for ex in ('cex0', 'cex25'):
            runs[('V7ns', cap, ex)] = P.engine(Kinf, ex, cap, '2014-01-01', **LE.v7ns_kw())
            runs[('blend', cap, ex)] = P.engine(K['B4.3'], ex, cap, '2014-01-01', X=dict(f=blend_hook(ed, idx)), **LE.v7ns_kw())
    for ex in ('cex0', 'cex25'):
        runs[('v7z', 85., ex)] = P.engine(Kinf, ex, 85., '2014-01-01', share=0., **LE.v7ns_kw())
        runs[('blend|v7z-engine', 85., ex)] = P.engine(K['B4.3'], ex, 85., '2014-01-01', X=dict(f=blend_hook(ed, idx)), share=0., **LE.v7ns_kw())
        for n in ('R3', 'R5', 'ZCombo', 'EWMAC'):
            runs[(f'comp-{n}', 85., ex)] = P.engine(K[f'B4.3-comp-{n}'], ex, 85., '2014-01-01', X=dict(f=replace_hook(cd[n], idx)), share=0., **LE.v7ns_kw())
        runs[('ensemble', 85., ex)] = P.engine(Kinf, ex, 85., '2014-01-01', X=dict(f=replace_hook(ed, idx)), share=0., **LE.v7ns_kw())
    hold = P.close.pct_change().dropna()
    cells = {}
    for cap in (85., 250., 1000.):
        for ex in ('cex0', 'cex25'):
            ra = runs[('blend', cap, ex)]['ret']; rn = runs[('V7ns', cap, ex)]['ret']; rz = runs[('v7z', 85., ex)]['ret']; cell = {}
            for w in ('S1', 'S2', 'S3'):
                ww = W3[w]; c = compare(wcut(ra, ww), wcut(rn, ww), K['B4.3'], seed, extra_stats=('maxdd',))
                zz = mets(wcut(rz, ww).reindex(wcut(ra, ww).index).dropna().values)
                c['v7z'] = zz; c['hold'] = mets(wcut(hold, ww).reindex(wcut(ra, ww).index).dropna().values)
                dmdd = c['a']['maxdd'] - c['b']['maxdd']
                cond = dict(dmaxdd_8=bool(dmdd >= 8.), dmaxdd_ci=bool(c['dmaxdd']['ci90'][0] > 0), cvar_better=bool(c['dcvar']['est'] > 0), cvar_p=bool(c['dcvar']['p'] < .05),
                            cvar_t=bool(c['dcvar']['t'] >= 3.8), cagr_ni=bool(c['a']['cagr'] >= c['b']['cagr'] - 1.))
                c['cond'] = cond; c['own_ok'] = all(cond.values())
                c['equiv_remove_rangebid'] = not bool(c['a']['cvar5'] > zz['cvar5'] and c['a']['cagr'] >= zz['cagr'] - 1.)
                if cap == 85.:
                    ze = runs[('blend|v7z-engine', 85., ex)]['ret']; cz = compare(wcut(ze, ww), wcut(rz, ww), K['B4.3'], seed + 3)
                    c['on_v7z_engine'] = {k_: v_ for k_, v_ in cz.items() if not k_.startswith('_')}
                    c['components'] = {n: {k_: v_ for k_, v_ in compare(wcut(runs[(f'comp-{n}', 85., ex)]['ret'], ww), wcut(rn, ww), K[f'B4.3-comp-{n}'], seed + 5 + i).items() if not k_.startswith('_')}
                                       for i, n in enumerate(('R3', 'R5', 'ZCombo', 'EWMAC'))}
                cell[w] = c
            cell['orders'] = dict(blend_yr=runs[('blend', cap, ex)]['orders_yr'], v7ns_yr=runs[('V7ns', cap, ex)]['orders_yr'])
            cells[(cap, ex)] = cell
    out['cells'] = cells; out['_runs'] = runs
    return out

def family_members_core(P, K, Kinf, R43, ex='cex0'):
    """C1-C10b as rebuilt by lib (85 USD, from 2014-01-01) for the blend-family PBO and B4.5"""
    idx = P.I['idx']; px = px_series(P.close); comps = R43['_comps']
    R3, R5 = comps['R3'].reindex(idx), comps['R5'].reindex(idx)
    s30 = np.log(px).diff().rolling(30).std() * np.sqrt(365); s30 = s30.reindex(idx)
    C5a = (R5 * np.minimum(1., .25 / s30)); C5b = (R5 * np.minimum(1., .40 / s30))
    ru = {}
    ru['C0'] = R43['_runs'][('V7ns', 85., ex)]
    ru['C1'] = P.engine(Kinf, ex, 85., '2014-01-01', share=0., **LE.v7ns_kw())
    ru['C2'] = P.engine(Kinf, ex, 85., '2014-01-01', share=.25, **LE.v7ns_kw())
    for nm, rl in (('C3', R3), ('C4', R5), ('C5a', C5a), ('C5b', C5b)):
        ru[nm] = P.engine(Kinf, ex, 85., '2014-01-01', X=dict(f=replace_hook(rl, idx)), share=0., **LE.v7ns_kw())
    ru['C6'] = P.engine(Kinf, ex, 85., '2014-01-01', X=dict(f=blend_hook(R5, idx)), **LE.v7ns_kw())
    ru['C7'] = P.engine(Kinf, ex, 85., '2014-01-01', X=dict(f=blend_hook(R5, idx)), share=0., **LE.v7ns_kw())
    ru['C8'] = P.engine(Kinf, ex, 85., '2014-01-01', X=dict(f=blend_hook(R3, idx)), share=0., **LE.v7ns_kw())
    ru['C9b'] = P.engine(Kinf, ex, 85., '2014-01-01', inp=P.reduced('C9b'), **LE.v7ns_kw())
    for nm in ('C9a', 'C10a', 'C10b'):
        ru[nm] = P.engine(Kinf, ex, 85., '2014-01-01', inp=P.cm_variant(nm), **LE.v7ns_kw())
    return ru

def calmar_metric(X):
    """CSCV metric: Calmar of each column's daily returns on the selected rows"""
    c = np.cumprod(1 + X, axis=0); pk = np.maximum.accumulate(np.vstack([np.ones((1, X.shape[1])), c]), axis=0)[1:]; mdd = (c / pk - 1).min(0)
    cg = np.exp(np.log1p(X).sum(0) * 365. / X.shape[0]) - 1
    return np.where(mdd < 0, cg / np.abs(np.where(mdd < 0, mdd, -1.)), cg * 1e6)

def b43_checks(P, K, R43):
    """2.11 checks for a B4.3 survivor (kill-only): (b) S0 at cex25; (c) cross-asset sign test; (d) specification curve"""
    key = K['B4.3']; idx = P.I['idx']; ed = R43['_ens'].reindex(idx); out = {}
    ra = P.engine(key, 'cex25', 85., str(S0B[0].date()), X=dict(f=blend_hook(ed, idx)), **LE.v7ns_kw())['ret']; rb = P.engine(key, 'cex25', 85., str(S0B[0].date()), **LE.v7ns_kw())['ret']
    c = compare(wcut(ra, S0B), wcut(rb, S0B), key, SEEDS['B4.3'] + 21); out['s0'] = dict(dcvar=c['dcvar'], killed=bool(c['dcvar']['est'] < -c['dcvar']['se']), n=c['n'])
    M = LE.W7.V.M; eff = {}; rets = {}
    for sym in ('ETH', 'LTC', 'XRP', 'BNB', 'ADA'):
        try: kx = lib.binance_klines(sym + 'USDT', '1d', 'spot', '2017-07-01', '2025-12-08')
        except Exception as e: eff[sym] = dict(note=f'not run: data unavailable ({type(e).__name__})'); continue
        if not len(kx): eff[sym] = dict(note='not run: data unavailable'); continue
        kx = kx[kx.asset_id == kx.asset_id.iloc[0]]; cl = kx.close.astype(float); cl.index = cl.index.normalize(); cl = cl[cl.index <= T('2025-12-08')]
        base = M.trend_basket(cl); cp = components(cl, 1.0); en = sum(cp[n] for n in R43['ensemble_members']) / float(len(R43['ensemble_members']))
        bl = .5 * base + .5 * en; r = cl.pct_change()
        def path(x):
            x = x.shift(1); cost = .0025 * x.diff().abs().fillna(0.); return (x * r - cost)
        pa, pb = path(bl), path(base); j = pd.concat([pa.rename('a'), pb.rename('b')], axis=1).dropna(); j = j[j.index >= cl.index[0] + pd.Timedelta(days=365)]
        eff[sym] = dict(dcvar=float(LS.cvar(j.a.values) - LS.cvar(j.b.values)), n=int(len(j)), first=str(j.index[0].date())); rets[sym] = r
    ok_ = [s for s in eff if 'dcvar' in eff[s]]
    if ok_:
        R = pd.concat({s: rets[s] for s in ok_}, axis=1).dropna(); cc = R.corr().values; n = len(ok_)
        rho = float((cc.sum() - n) / (n * (n - 1))) if n > 1 else 1.; neff = n / (1 + (n - 1) * max(rho, 0.)); pos = float(np.mean([eff[s]['dcvar'] > 0 for s in ok_]))
        k_ = int(round(pos * neff)); p = float(sst.binom.sf(k_ - 1, max(int(round(neff)), 1), .5)) if neff >= 1 else 1.
        out['cross_asset'] = dict(assets=eff, mean_corr=rho, n_eff=neff, share_positive=pos, sign_p=p, killed=bool(pos < .5))
    else: out['cross_asset'] = dict(assets=eff, killed=False, note='not run: data unavailable')
    sc = {}
    px = px_series(P.close)
    for scale in (.5, 1., 1.5):
        cp = components(px, scale); en = (sum(cp[n] for n in R43['ensemble_members']) / float(len(R43['ensemble_members']))).reindex(idx)
        for ex in ('cex0', 'cex10', 'cex25'):
            for st in ('2014-01-01', '2016-01-01', '2018-01-01'):
                a_ = P.engine(key, ex, 85., st, X=dict(f=blend_hook(en, idx)), **LE.v7ns_kw())['ret']; b_ = P.engine(key, ex, 85., st, **LE.v7ns_kw())['ret']
                w = (T(st), lib.S2[1]); j = pd.concat([wcut(a_, w).rename('a'), wcut(b_, w).rename('b')], axis=1).dropna()
                sc[f'x{scale}|{ex}|{st[:4]}'] = float(LS.cvar(j.a.values) - LS.cvar(j.b.values))
    share = float(np.mean([v > 0 for v in sc.values()])); out['spec_curve'] = dict(dcvar=sc, share_same_sign=share, ok=share >= .7, decision_hours='not applicable (daily engine)')
    out['ok'] = bool(not out['s0']['killed'] and not out['cross_asset'].get('killed') and out['spec_curve']['ok'])
    return out

# ===================================================================================================================== B4.4 price-only value inputs
def pl_percentile(px, origin='2009-01-03', min_fit=365):
    """quarterly-refit power law on all closes before each quarter start; residual of each day under the fit in force; expanding percentile"""
    o = T(origin); p = px[px.index > o].dropna(); lx = np.log((p.index - o).days.values.astype(float)); ly = np.log(p.values)
    qs = pd.date_range(p.index[0].normalize() + pd.offsets.QuarterBegin(startingMonth=1), p.index[-1] + pd.Timedelta(days=92), freq='QS', tz='UTC')
    res = pd.Series(np.nan, index=p.index); path = []
    for a, b in zip(qs[:-1], qs[1:]):
        m = p.index < a
        if m.sum() < min_fit: continue
        bb, aa = np.polyfit(lx[m], ly[m], 1); seg = (p.index >= a) & (p.index < b)
        res[seg] = ly[seg] - (aa + bb * lx[seg]); path.append(dict(quarter=str(a.date()), exponent=float(bb), intercept=float(aa), n=int(m.sum())))
    pct = res.dropna().expanding(min_periods=365).rank(pct=True)
    return pct, res, path

def vwap_percentile(close, vol_btc, span=1461):
    pv = (close * vol_btc).ewm(span=span, adjust=True).mean(); vv = vol_btc.ewm(span=span, adjust=True).mean()
    ratio = close / (pv / vv)
    return ratio.expanding(min_periods=365).rank(pct=True), ratio

def mvrv_percentile(idx):
    M = LE.W7.V.M; I = LE.inputs()['I']; d = I['d']
    cm = pd.read_csv(os.path.join(lib.FROZEN, 'cm_btc.csv'), parse_dates=['time']).set_index('time'); cm.index = cm.index.tz_localize('UTC')
    pre = cm.PriceUSD.dropna(); pre = pre[pre.index < d.index[0]]; px = pd.concat([pre, d.close])
    F = M.features(px, pd.concat([pd.Series(np.nan, index=pre.index), d.volume]), cm)
    return F['mvrv'].expanding(min_periods=365).rank(pct=True)

def b44_inputs(P):
    """the outcome-free part of B4.4: percentiles, the quarterly exponent path 2014-2026 and the Spearman gate (2014-01-01..2026-05-23)"""
    I = P.I; d = I['d']; close = d.close.astype(float)
    cmp_ = pd.read_csv(os.path.join(lib.FROZEN, 'cm_btc.csv'), parse_dates=['time']).set_index('time'); cmp_.index = cmp_.index.tz_localize('UTC')
    pre = cmp_.PriceUSD.dropna(); pre = pre[pre.index < close.index[0]]; px = pd.concat([pre, close])
    out = {}; vps = {}
    for nm, org in (('PL', '2009-01-03'), ('PL+1y', '2010-01-03')):
        pct, res, path = pl_percentile(px, org); vps[nm] = pct; out[nm] = dict(path=[r for r in path if r['quarter'] >= '2014-01-01'])
    vw, ratio = vwap_percentile(close, d.volume.astype(float)); vps['VWAP'] = vw; out['VWAP'] = {}
    mv = mvrv_percentile(I['idx']); g0, g1 = T('2014-01-01'), T('2026-05-23')
    for nm, v in vps.items():
        j = pd.concat([v.rename('a'), mv.rename('m')], axis=1).dropna(); j = j[(j.index >= g0) & (j.index <= g1)]
        rho = float(sst.spearmanr(j.a.values, j.m.values)[0]); out[nm].update(spearman_rho=rho, n=int(len(j)), gate_ok=bool(rho >= .7))
    return out, vps

def run_b44(P, K, Kinf, G44, vps):
    log('B4.4: price-only value input for the reduced mode')
    seed = SEEDS['B4.4']; out = dict(gate=G44, arms={}); runs = {}
    end = W44['S3'][1]
    def cut(r): v = r['value']; v = v[v.index <= end]; return dict(value=v, ret=v.pct_change().dropna(), days=r['days'][r['days'].index <= end], orders_yr=r['orders_yr'])
    runs['C0'] = cut(P.engine(Kinf, 'cex0', 85., '2014-01-01', **LE.v7ns_kw()))
    runs['Mayer'] = cut(P.engine(Kinf, 'cex0', 85., '2014-01-01', inp=P.reduced('C9b'), **LE.v7ns_kw()))
    for nm in ('PL', 'VWAP', 'PL+1y'):
        if not G44[nm]['gate_ok'] and not DEV_FORCE_GATE44: continue
        vp = vps[nm].copy(); vp.index = pd.DatetimeIndex(vp.index)
        inp = P.reduced('C9b_' + nm.replace('+', 'p'), vp=vp, force=True)
        runs[nm] = cut(P.engine(K[f'B4.4-{nm}'], 'cex0', 85., '2014-01-01', inp=inp, **LE.v7ns_kw()))
    def tgt(r): return r['days'].target
    gaps = {}
    for w in ('S1', 'S2', 'S3'):
        ww = W44[w]; c0 = mets(wcut(runs['C0']['ret'], ww).values); my = mets(wcut(runs['Mayer']['ret'], ww).values)
        cm_ = float(wcut(tgt(runs['Mayer']), ww).corr(wcut(tgt(runs['C0']), ww)))
        gaps[w] = dict(C0=c0, Mayer=my, gap_cagr=c0['cagr'] - my['cagr'], gap_sharpe=c0['sharpe'] - my['sharpe'], gap_maxdd=c0['maxdd'] - my['maxdd'], corr_target_mayer=cm_)
    out['gaps'] = gaps; out['no_gap'] = bool(all(gaps[w]['gap_cagr'] < 1. for w in ('S1', 'S2')))
    for nm in ('PL', 'VWAP', 'PL+1y'):
        arm = f'B4.4-{nm}'
        if nm not in runs: out['arms'][arm] = dict(status='not run: gate (Spearman rho < 0.7)', rho=G44[nm]['spearman_rho']); continue
        cell = {}
        for w in ('S1', 'S2', 'S3'):
            ww = W44[w]; ra = wcut(runs[nm]['ret'], ww); rm = wcut(runs['Mayer']['ret'], ww); a = mets(ra.values); g = gaps[w]
            rec = (a['cagr'] - g['Mayer']['cagr']) / g['gap_cagr'] if g['gap_cagr'] > 0 else None
            corr = float(wcut(tgt(runs[nm]), ww).corr(wcut(tgt(runs['C0']), ww)))
            bm = boot_meanlog(ra, rm, K[arm], seed)
            dd = (ra - rm.reindex(ra.index)).dropna()
            cond = dict(recover_50=bool(rec is not None and rec >= .5), maxdd_ok=bool(a['maxdd'] >= g['Mayer']['maxdd'] - 2.), corr_plus_05=bool(corr >= g['corr_target_mayer'] + .05), t_38=bool(bm['t'] >= 3.8))
            cell[w] = dict(arm=a, recovery=rec, corr_target_c0=corr, meanlog=bm, cond=cond, own_ok=all(cond.values()), _d=dd, gap_to_c0=dict(cagr=g['C0']['cagr'] - a['cagr'], sharpe=g['C0']['sharpe'] - a['sharpe'], maxdd=g['C0']['maxdd'] - a['maxdd']))
        out['arms'][arm] = cell
    out['_runs'] = runs
    return out

# ===================================================================================================================== B4.5 the core claim
def volcore_runs(P, Kinf, ex='cex0'):
    """the vol_core specs reproducible with lib (goal_research/vol_core/run_is.py, run_ctrl.py, har.py), 85 USD, from 2014-01-01"""
    idx = P.I['idx']; MG = lib.snap('magnitude'); D = lib.rv1_daily()[['c', 'rv']]; D = D[(D.c > 0) & (D.rv > 0)]
    st0 = MG.SPEC['start']; MG.SPEC['start'] = '2012-01-01'
    try: Wk = MG.walk(D, 1)
    finally: MG.SPEC['start'] = st0
    har = (Wk.pred * np.sqrt(365)).reindex(idx); rv20 = (np.sqrt((D.rv ** 2).rolling(20).mean()) * np.sqrt(365)).reindex(idx)
    def mult(m_daily):
        mb = LE.bar_of_day(pd.Series(m_daily).reindex(idx))
        def f(E5, I_):
            mm = np.where(np.isfinite(mb), mb, 1.); return np.where(np.isfinite(E5), np.round(E5 * mm, 2), E5)
        return f
    specs = {}
    for sg in (.35, .50, .65, .80):
        for mode in ('down', 'two'): specs[f'A_fix{int(round(sg * 100))}_{mode}'] = ('A', sg / har, mode)
    med = har.rolling(365, min_periods=180).median()
    for k in (.8, 1., 1.25):
        for mode in ('down', 'two'): specs[f'A_rel{int(round(k * 100))}_{mode}'] = ('A', k * med / har, mode)
    for dd in (.10, .20, .30):
        for fm in (.5, 0.): specs[f'B_dd{int(round(dd * 100))}_f{int(round(fm * 10))}'] = ('B', dd, fm)
    for band in (0., .02, .05, .10, .20):
        specs[f'CL_b{int(round(band * 100))}'] = ('C', band, 10., 0.); specs[f'CS_b{int(round(band * 100))}'] = ('C', band, 0., .13)
    specs['Actrl_rv20_fix80_down'] = ('A', .80 / rv20, 'down')
    v7 = P.engine(Kinf, ex, 85., '2014-01-01', **LE.v7ns_kw())['days'].value
    out = {}
    for nm, sp in specs.items():
        if sp[0] == 'A': X = dict(f=LE.scale_fn(pd.Series(sp[1]).reindex(idx), mode=sp[2]))
        elif sp[0] == 'B':
            e = v7.reindex(idx); pk = e.rolling(365, min_periods=1).max(); dd_ = 1 - e / pk
            X = dict(f=mult(pd.Series(np.where(dd_ >= sp[1], sp[2], 1.), index=idx).where(e.notna(), 1.)))
        else: X = dict(band=sp[1], minabs=sp[2], minfrac=sp[3])
        out[nm] = P.engine(Kinf, ex, 85., '2014-01-01', X=X, **LE.v7ns_kw())
    return out

def random_timing(tgt, r_btc, cost, n, seed):
    """n paths that permute the runs of constant target; position on day t = the target in force on day t; Sharpe of each path"""
    j = pd.concat([tgt.rename('x'), r_btc.rename('r')], axis=1).dropna(); x = j.x.values; r = j.r.values
    ch = np.r_[True, x[1:] != x[:-1]]; starts = np.flatnonzero(ch); lens = np.diff(np.r_[starts, len(x)]); lev = x[starts]
    def sr(path):
        dx = np.abs(np.diff(np.r_[path[:1], path])) if cost else 0.
        pr = path * r - cost * dx; s = pr.std(ddof=1); return pr.mean() / s * np.sqrt(365) if s > 0 else 0.
    real = sr(x); rng = np.random.default_rng(seed); sims = np.empty(n)
    for i in range(n):
        p = rng.permutation(len(lev)); sims[i] = sr(np.repeat(lev[p], lens[p]))
    return dict(real_sharpe=float(real), pct=float(np.mean(sims < real) * 100), runs=int(len(lev)), mean_exposure=float(x.mean()), sims_mean=float(sims.mean()), sims_p975=float(np.percentile(sims, 97.5)),
                above_975=bool(np.mean(sims < real) > .975), n=n, days=int(len(x)))

# ---- B4.5 (4): the Masters permutation pipeline (an exact port of V.build, sharing the gal_targets fits between V7ns and C9b)
OC_FEAT = ['mvrv', 'mvrv_30', 'active', 'hash_60', 'tx_30', 'ex_flow']
_PB = {}

def gal_two(px, F, th, start):
    """reverse_bot_v2.gal_targets with one fit per quarter and two predictions: on F (V7ns) and on F with the on-chain features blank (C9b,
    lib_engine.reduced_inputs' patch); identical arithmetic"""
    M = LE.W7.V.M; Fb = F.copy(); Fb[OC_FEAT] = np.nan
    tgt = pd.Series(np.nan, index=px.index); tgb = pd.Series(np.nan, index=px.index)
    refits = pd.date_range(pd.Timestamp(start, tz='UTC'), px.index[-1] + pd.Timedelta(days=92), freq='QS')
    for a, b in zip(refits[:-1], refits[1:]):
        hist = px[px.index < a]
        if len(hist) < 400: continue
        y = M.labels(hist.values, th); ok = ~np.isnan(y)
        if ok.sum() < 300 or len(set(y[ok])) < 2: continue
        Xt = F.loc[hist.index].values[ok]; use = ~np.all(np.isnan(Xt), axis=0); Xt = Xt[:, use]
        m = M.HGB(max_iter=100, learning_rate=.05, max_depth=3, min_samples_leaf=30, l2_regularization=1, early_stopping=False, random_state=0).fit(Xt, y[ok].astype(int))
        seg = (px.index >= a) & (px.index < b)
        if seg.any():
            p = m.predict_proba(F.values[seg][:, use])[:, 1]; tgt[seg] = np.round(np.clip((p - .3) / .4, 0, 1) * 4) / 4
            pb = m.predict_proba(Fb.values[seg][:, use])[:, 1]; tgb[seg] = np.round(np.clip((pb - .3) / .4, 0, 1) * 4) / 4
    return tgt, tgb

def build_port(m, cm):
    """reverse_bot_v3.build(tfs=()) on 5-minute bars m with Coin Metrics frame cm (tz-aware): returns the V7ns inputs I and C9b's E0"""
    W7 = LE.W7; V3 = W7.V; M = V3.M
    m = m[m.index <= m.index[-1].floor('5min')]
    d = M.bars(m, '1D'); d.index = d.index - pd.Timedelta(days=1); idx = d.index; dt = idx + pd.Timedelta(days=1)
    pre = cm.PriceUSD.dropna(); pre = pre[pre.index < idx[0]]; px = pd.concat([pre, d.close])
    F = M.features(px, pd.concat([pd.Series(np.nan, index=pre.index), d.volume]), cm)
    ml, mlb = gal_two(px, F, .2, idx[0].strftime('%Y-%m-%d')); ml = ml.reindex(idx); mlb = mlb.reindex(idx); rule = M.trend_basket(px).reindex(idx)
    def E_of(ml_, q):
        E = ((rule + ml_.fillna(rule)) / 2 * 4).round() / 4; E = E.where(~(q < .10), np.maximum(E, .75)); return E.where(~(q > .90), np.minimum(E, .5))
    E = E_of(ml, M.value_percentile(F).reindex(idx)); Eb = E_of(mlb, M.value_percentile(F.assign(mvrv=np.nan)).reindex(idx))
    lr = np.log(d.close).diff(); vol = lr.rolling(30, min_periods=30).std(); size = V3.band_width(px, F, idx, vol)
    b5 = M.bars(m, '5min'); day = np.clip(np.searchsorted(idx.values, (b5.index - pd.Timedelta(seconds=1)).floor('D').values), 0, len(idx) - 1)
    Vd = pd.Series(d.volume.values, index=dt).reindex(b5.index, method='ffill').fillna(0).values
    yq = b5.index.year.values * 4 + (b5.index.month.values - 1) // 3; quarter = np.r_[False, yq[1:] != yq[:-1]]
    I = dict(d=d, idx=idx, dt=dt, E0=E, size=size, b5=b5, day=day, Vd=Vd, P={}, bars={}, quarter=quarter, newday=np.r_[True, day[1:] != day[:-1]], vol=vol)
    return I, Eb

def perm_setup(b5_src=None):
    """the window's engine days and each day's 5-minute bars relative to the previous close (data cut after 2025-12-08)"""
    b5 = (LE.inputs()['I']['b5'] if b5_src is None else b5_src)[['open', 'high', 'low', 'close', 'volume']]
    lab = (b5.index - pd.Timedelta(seconds=1)).floor('D'); keep = lab <= lib.S2[1]; b5 = b5[keep]; lab = lab[keep]
    fx = lab < lib.S1[0]; fixed = b5[fx]; win = b5[~fx]; wl = lab[~fx]
    days = pd.DatetimeIndex(np.unique(wl.values)).tz_localize('UTC') if wl.tz is None else pd.DatetimeIndex(pd.unique(wl))
    di = np.searchsorted(days.values, wl.values)
    last_close = win.close.groupby(di).last().values; prev = np.r_[fixed.close.values[-1], last_close[:-1]]
    rel = win[['open', 'high', 'low', 'close']].values / prev[di][:, None]
    offs = (win.index - wl).values
    starts = np.r_[0, np.flatnonzero(di[1:] != di[:-1]) + 1]; ends = np.r_[starts[1:], len(di)]
    cm = pd.read_csv(os.path.join(lib.FROZEN, 'cm_btc.csv'), parse_dates=['time']).set_index('time'); cm.index = cm.index.tz_localize('UTC')
    _PB.update(fixed=fixed, rel=rel, offs=offs, vol=win.volume.values, days=days, starts=starts, ends=ends, g=np.log(last_close / prev), c0=float(fixed.close.values[-1]), cm=cm, b5_true=b5)
    return len(days)

def perm_path(perm):
    S = _PB; st, en = S['starts'][perm], S['ends'][perm]
    rows = np.concatenate([np.arange(a, b) for a, b in zip(st, en)]); nb = en - st
    tgt_day = np.repeat(np.arange(len(perm)), nb)
    lev = S['c0'] * np.exp(np.r_[0., np.cumsum(S['g'][perm])[:-1]])
    px = S['rel'][rows] * lev[tgt_day][:, None]
    ts = S['days'].values[tgt_day] + S['offs'][rows]
    w = pd.DataFrame(dict(open=px[:, 0], high=px[:, 1], low=px[:, 2], close=px[:, 3], volume=S['vol'][rows]), index=pd.DatetimeIndex(ts).tz_localize('UTC') if pd.DatetimeIndex(ts).tz is None else pd.DatetimeIndex(ts))
    return pd.concat([S['fixed'], w])

def perm_stats(m, key):
    """rebuild the inputs on path m, rerun V7ns and C9b-Mayer at 85 USD cex0 from 2014-01-01; Sharpe(core) - Sharpe(hold) over the window"""
    W7 = LE.W7; I, Eb = build_port(m, _PB['cm']); P = W7.Z.Prep(I); Ib = dict(I); Ib['E0'] = Eb; Pb = W7.Z.Prep(Ib, P.F)
    out = {}
    for nm, inp in (('V7ns', dict(I=I, P=P, trips={'cex0': W7.Y6.replay(P, 'cex0')})), ('C9b', dict(I=Ib, P=Pb, trips={'cex0': W7.Y6.replay(Pb, 'cex0')}))):
        r = LE.run('cex0', capital=85., start='2014-01-01', inp=inp, key=key, short=0., no_rf=True)
        v = r['days'].value; v = v[(v.index >= lib.S1[0]) & (v.index <= lib.S2[1])]; out[nm] = v
    c = I['d'].close; c = c[(c.index >= lib.S1[0]) & (c.index <= lib.S2[1])]
    rh = c.pct_change().dropna(); res = dict(sr_hold=LS.sharpe(rh.values))
    for nm, v in out.items():
        rr = v.pct_change().dropna(); res[f'sr_{nm}'] = LS.sharpe(rr.values); res[f'dsr_{nm}'] = res[f'sr_{nm}'] - res['sr_hold']; res[f'cagr_{nm}'] = LS.cagr(rr.values) * 100
    return res, out

def perm_worker(args):
    k, seed, key, outdir = args
    p = os.path.join(outdir, f'perm_{k:04d}.json')
    if os.path.exists(p): return k
    rng = np.random.default_rng([seed, k]); perm = rng.permutation(len(_PB['days']))
    res, _ = perm_stats(perm_path(perm), key); res['k'] = k
    with open(p + '.tmp', 'w') as f: json.dump(res, f)
    os.replace(p + '.tmp', p)
    return k

def run_perms(key, seed, n=N_PERM, workers=2):
    outdir = PERM_DIR; os.makedirs(outdir, exist_ok=True)
    todo = [k for k in range(n) if not os.path.exists(os.path.join(outdir, f'perm_{k:04d}.json'))]
    log('B4.5 (4): permutations to run', len(todo), 'of', n)
    if todo:
        import multiprocessing as mp
        ctx = mp.get_context('fork'); t0 = time.time(); done = 0
        with ctx.Pool(workers) as pool:
            for k in pool.imap_unordered(perm_worker, [(k, seed, key, outdir) for k in todo]):
                done += 1
                if done % 20 == 0 or done == len(todo): log(f'  permutations {done}/{len(todo)} ({(time.time() - t0) / done:.1f} s each)')
    R = [json.load(open(os.path.join(outdir, f'perm_{k:04d}.json'))) for k in range(n)]
    return pd.DataFrame(R).set_index('k').sort_index()

def run_b45(P, K, Kinf, R43, FAMR, perms_n=N_PERM, workers=2):
    log('B4.5: the core claim with dependence-robust tests')
    seed = SEEDS['B4.5']; idx = P.I['idx']; out = {}
    red = P.reduced('C9b')
    runs = {}
    for ex in ('cex0', 'cex25'):
        runs[('V7ns', ex)] = R43['_runs'][('V7ns', 85., ex)]
        runs[('C9b', ex)] = P.engine(K['B4.5-1-C9b'], ex, 85., '2014-01-01', inp=red, **LE.v7ns_kw())
        runs[('ensemble', ex)] = R43['_runs'][('ensemble', 85., ex)]
    hold = P.close.pct_change().dropna()
    # (1) Ledoit-Wolf
    o1 = {}
    for c in ('V7ns', 'C9b'):
        for ex in ('cex0', 'cex25'):
            for w, ww in W45.items():
                a = wcut(runs[(c, ex)]['ret'], ww); j = pd.concat([a.rename('a'), hold.rename('h')], axis=1).dropna()
                lw = LS.ledoit_wolf_sharpe(j.a.values, j.h.values, B=B_BOOT, seed=seed, key=K[f'B4.5-1-{c}'])
                o1[(c, ex, w)] = dict(lw, sharpe_core=LS.sharpe(j.a.values), sharpe_hold=LS.sharpe(j.h.values), n=int(len(j)), survives_5pct=bool(lw['p_one'] <= .05))
    out['p1'] = o1
    # members for (2) and (3): cex0, 85 USD, S1 + S2
    mem = {'V7ns': runs[('V7ns', 'cex0')]['ret'], 'C9b-Mayer': runs[('C9b', 'cex0')]['ret'], 'ensemble (B4.3)': runs[('ensemble', 'cex0')]['ret']}
    for nm, r in FAMR.items():
        if nm not in ('C0', 'C9b'): mem[nm] = r['ret']
    vc = volcore_runs(P, Kinf); out['volcore_reproducible'] = sorted(vc); out['volcore_not_reproducible'] = ['V8_bot', 'V8_spot (app/v8cand.py is outside the snapshot)']
    for nm, r in vc.items(): mem['vc:' + nm] = r['ret']
    w12 = W45['S12']; R = pd.concat({k: wcut(v, w12) for k, v in mem.items()}, axis=1).dropna()
    dup = {}; keepc = []
    for c in R.columns:
        twin = next((k for k in keepc if np.max(np.abs(R[c].values - R[k].values)) < EPS0), None)
        if twin is None: keepc.append(c)
        else: dup[c] = twin
    R = R[keepc]; out['merged_duplicates'] = dup
    H = hold.reindex(R.index)
    Dd = np.log1p(R.values) - np.log1p(H.values)[:, None]
    sp = spa_p(Dd, K['B4.5-2'], seed); out['p2'] = dict(spa_p=sp['p'], p_lower=sp['p_lower'], p_upper=sp['p_upper'], T=sp['T'], lib_p=sp['lib_p'], members=list(R.columns), n=int(len(R)),
                                                                           mean_logdiff_ann={c: float(Dd[:, i].mean() * 365) for i, c in enumerate(R.columns)})
    Lm = pd.concat([R, H.rename('hold')], axis=1)
    mc = LS.mcs(-np.log1p(Lm), alpha=.10, B=B_BOOT, seed=seed, key=K['B4.5-3'])
    out['p3'] = dict(included=mc['included'], p={n_: float(p_) for n_, p_ in zip(mc['names'], mc['p'])}, elimination=mc['elimination'], members=list(Lm.columns),
                     excludes_hold='hold' not in mc['included'], contains=dict(V7ns='V7ns' in mc['included'], C9b='C9b-Mayer' in mc['included'], ensemble='ensemble (B4.3)' in mc['included']))
    # (5) random timing
    o5 = {}
    for c in ('V7ns', 'C9b'):
        for ex, cost in (('cex0', 0.), ('cex25', .0025)):
            tg = wcut(runs[(c, ex)]['days'].target, w12); rt = random_timing(tg, wcut(hold, w12), cost, N_RT, seed + (0 if c == 'V7ns' else 1))
            sr_eng = LS.sharpe(wcut(runs[(c, ex)]['ret'], w12).values)
            rt['engine_sharpe'] = sr_eng; o5[(c, ex)] = rt
    out['p5'] = o5
    # (6) S0 backcast at cex25
    o6 = {}
    st = str(S0B[0].date())
    r6 = {'V7ns': P.engine(K['B4.5-6-V7ns'], 'cex25', 85., st, **LE.v7ns_kw()), 'C9b': P.engine(K['B4.5-6-C9b'], 'cex25', 85., st, inp=P.reduced('C9b'), **LE.v7ns_kw()),
          'ensemble': P.engine(K['B4.5-6-V7ns'], 'cex25', 85., st, X=dict(f=replace_hook(R43['_ens'].reindex(idx), idx)), share=0., **LE.v7ns_kw())}
    h0 = wcut(hold, S0B)
    for c in ('V7ns', 'C9b'):
        a = wcut(r6[c]['ret'], S0B); e = wcut(r6['ensemble']['ret'], S0B)
        j = pd.concat([a.rename('a'), h0.rename('h'), e.rename('e')], axis=1).dropna()
        o6[c] = dict(n=int(len(j)), first=str(j.index[0].date()), last=str(j.index[-1].date()), sharpe_core=LS.sharpe(j.a.values), sharpe_hold=LS.sharpe(j.h.values), sharpe_ensemble=LS.sharpe(j.e.values),
                     d_vs_hold=LS.sharpe(j.a.values) - LS.sharpe(j.h.values), d_vs_ensemble=LS.sharpe(j.a.values) - LS.sharpe(j.e.values))
    out['p6'] = o6
    # S3 reported (descriptive)
    out['s3'] = {c: dict(sharpe_core=LS.sharpe(wcut(runs[(c, 'cex0')]['ret'], lib.S3).values), sharpe_hold=LS.sharpe(wcut(hold, lib.S3).values)) for c in ('V7ns', 'C9b')}
    # (4) Masters permutation (last: the long part; checkpointed)
    perm_setup(P.I['b5'])
    real, paths = perm_stats(_PB['b5_true'], K['B4.5-4-V7ns'])
    chk = {}
    for c, (ex, rr) in (('V7ns', ('cex0', runs[('V7ns', 'cex0')])), ('C9b', ('cex0', runs[('C9b', 'cex0')]))):
        v = rr['value']; v = v[(v.index >= lib.S1[0]) & (v.index <= lib.S2[1])]; chk[c] = float(np.max(np.abs(paths[c].reindex(v.index).values / v.values - 1)))
    out['p4_identity_check_max_rel_diff'] = chk; out['p4_real'] = real
    PR = run_perms(K['B4.5-4-V7ns'], seed, perms_n, workers)
    o4 = {}
    for c in ('V7ns', 'C9b'):
        x = PR[f'dsr_{c}'].values; o4[c] = dict(real=real[f'dsr_{c}'], p=float((1 + np.sum(x >= real[f'dsr_{c}'])) / (1 + len(x))), n=int(len(x)), perm_mean=float(np.mean(x)), perm_p95=float(np.percentile(x, 95)),
                                              perm_sd=float(np.std(x, ddof=1)), real_cagr=real[f'cagr_{c}'], perm_cagr_mean=float(PR[f'cagr_{c}'].mean()))
    out['p4'] = o4; out['_perms'] = PR; out['_runs'] = runs
    return out

# ===================================================================================================================== family tests (F-RISK complete; F-SLEEVE partial; F-FALLBACK)
def b32_cells(key, seed):
    """F-RISK member B3.2-M0 from B3's published daily returns (cell 85|cex0, windows 2018-2021 / S2, as B3's own family test)"""
    x = pd.read_csv(os.path.join(lib.OUT, 'B3', 'b32_daily_returns.csv'), index_col=0); x.index = pd.to_datetime(x.index, utc=True)
    return {w: {'85|cex0': compare(wcut(x['M0|85|cex0'], W41[w]), wcut(x['V7ns|85|cex0'], W41[w]), key, seed, boot=False)} for w in ('S1', 'S2')}

def b3_sleeve_cells_s2():
    """the 22 F-SLEEVE member cells of B3 (B3.1 85|cex0; B3.3 fix-round accounts at 85 USD f0/f25; B3.4 sleeve level), S2 d_t, rebuilt
    from out/B3/*.csv exactly as b3_sleeves.compare / run_b33 build them"""
    D = {}; w = lib.S2
    x = pd.read_csv(os.path.join(lib.OUT, 'B3', 'b31_daily_returns.csv'), index_col=0); x.index = pd.to_datetime(x.index, utc=True)
    for a in ('B3.1-G1-M0', 'B3.1-G2-M0', 'B3.1-G1-Mstar', 'B3.1-G2-Mstar'):
        j = pd.concat([wcut(x[f'{a}|85|cex0'], w).rename('a'), wcut(x['V7ns|85|cex0'], w).rename('b')], axis=1).dropna(); D[f'{a}|85|cex0'] = pd.Series(dser(j.a.values, j.b.values), index=j.index)
    s = pd.read_csv(os.path.join(lib.OUT, 'B3', 'b33_sleeve_daily_fix1.csv'), index_col=0); s.index = pd.to_datetime(s.index, utc=True)
    for fk, ex in (('f0', 'cex0'), ('f25', 'cex25')):
        bd = LE.bench('V7ns', 85., ex)['days']; bd = bd[bd.index <= lib.LAST_FULL]; rc = bd.value.pct_change().dropna(); w_ = (bd.cash / bd.value).shift(1)
        acct = {}
        for g in ('none', 'A', 'B'):
            for sl in ('crashbuy', 'ladder'):
                rs = s[f'85|{fk}|{sl}|{g}'].reindex(rc.index).fillna(0.); acct[(sl, g)] = (rc + w_.reindex(rc.index).fillna(0.) * rs).dropna()
        for sl in ('crashbuy', 'ladder'):
            for g in ('A', 'B'):
                j = pd.concat([wcut(acct[(sl, g)], w).rename('a'), wcut(acct[(sl, 'none')], w).rename('b')], axis=1).dropna()
                D[f'B3.3-{sl}-{g}|85|{fk}'] = pd.Series(dser(j.a.values, j.b.values), index=j.index)
    z = pd.read_csv(os.path.join(lib.OUT, 'B3', 'b34_sleeve_daily.csv'), index_col=0); z.index = pd.to_datetime(z.index, utc=True)
    for arm in ('delayed_stop', 'cooldown', 'dd_stop'):
        for sl in ('crashbuy', 'ladder'):
            for fk in ('f0', 'f25'):
                c = f'bitstamp|S2|{fk}|{sl}|{arm}'
                if c not in z.columns: continue
                j = pd.concat([z[c].rename('a'), z[f'bitstamp|S2|{fk}|{sl}|nostop'].rename('b')], axis=1).dropna(); j = wcut(j, w)
                D[f'B3.4-{arm}|{sl}|{fk}'] = pd.Series(dser(j.a.values, j.b.values), index=j.index)
    return D

def family_risk(R41, R43, key, seed):
    mem = {'B3.2-M0': b32_cells(key, seed)}
    mem['B4.1-A'] = {'S2': {'85|cex0': R41['arms']['B4.1-A']['S2']}}
    for a in ('B', 'C'): mem[f'B4.1-{a}'] = {w: {'85|cex0': R41['arms'][f'B4.1-{a}'][w]} for w in ('S1', 'S2')}
    mem['B4.3'] = {w: {f'85|{ex}': R43['cells'][(85., ex)][w] for ex in ('cex0', 'cex25')} for w in ('S1', 'S2')}
    wins = {'B3.2-M0': ('S1', 'S2'), 'B4.1-A': ('S2',), 'B4.1-B': ('S1', 'S2'), 'B4.1-C': ('S1', 'S2'), 'B4.3': ('S1', 'S2')}
    out = dict(windows={}, arms={})
    for w in ('S1', 'S2'):
        cols = {f'{a}|{cn}': c['_d'] for a, wd in mem.items() for cn, c in wd.get(w, {}).items()}
        out['windows'][w] = spa_stepm(cols, key)
    arms = list(mem); ps = {a: arm_p(mem[a], wins[a]) for a in arms}; hp = LS.holm([ps[a] for a in arms])
    for a, h in zip(arms, hp):
        spa_ok = all(out['windows'][w]['spa']['p'] < .10 for w in wins[a])
        out['arms'][a] = dict(p_iut={w: arm_p(mem[a], (w,)) for w in wins[a]}, p=ps[a], holm=float(h), spa_ok=spa_ok, status='met' if (h < .05 and spa_ok) else ('not met (SPA gate)' if h < .05 else 'not met'))
    cols2 = {f'{a}|{cn}': c['_d'] for a, wd in mem.items() for cn, c in wd.get('S2', {}).items()}
    out['pbo'] = pbo_of(cols2, key)
    N, cnt = dsr_N('F-RISK'); out['dsr_N'] = dict(N=N, planned=N_PLANNED['F-RISK'], register_plus_backfill=cnt)
    ds = dsr_cells({k: wcut(v, lib.S2) for k, v in cols2.items()}, N); out['dsr'] = ds
    for a in arms:
        dd = {k: v for k, v in ds.items() if k.startswith(a + '|')}; out['arms'][a]['dsr'] = dd; out['arms'][a]['dsr_ok'] = bool(dd) and all((v['dsr'] or 0) >= .95 for v in dd.values())
    out['members_note'] = 'B3.2-Mstar was not run (B3); Holm over the 5 run arms'
    return out

def family_sleeve(R42, key):
    B3p = json.load(open(os.path.join(lib.OUT, 'B3', 'B3_fix1.json')))['FS']['arms']
    mem = {'B4.2-e': {w: {f'85|{fk}': R42['cells'][(85., fk)][w]['cmp']['e_vs_none'] for fk in ('f0', 'f25')} for w in ('S1', 'S2')},
           'B4.2-off': {w: {'85|f0': R42['cells'][(85., 'f0')][w]['cmp']['off_vs_b']} for w in ('S1', 'S2')}}
    out = dict(windows={}, arms={})
    for w in ('S1', 'S2'):
        cols = {f'{a}|{cn}': c['_d'] for a, wd in mem.items() for cn, c in wd.get(w, {}).items()}
        out['windows'][w] = spa_stepm(cols, key)
    p = {}
    for w in ('S1', 'S2'):
        p[w] = {a: float(v[w]['p_iut']) for a, v in B3p.items()}
        for a in mem: p[w][a] = arm_p(mem[a], (w,))
    hb = {w: dict(zip(list(p[w]), LS.holm(list(p[w].values())))) for w in ('S1', 'S2')}
    for a in mem:
        lo = max(hb[w][a] for w in ('S1', 'S2')); up = max(min(1., p[w][a] * FAM_SIZE['F-SLEEVE']) for w in ('S1', 'S2'))
        spa_ok = all(out['windows'][w]['spa']['p'] < .10 for w in ('S1', 'S2'))
        st = 'met' if (up < .05 and spa_ok) else ('not met' if lo >= .05 else ('not met (SPA gate)' if not spa_ok else 'pending B8.2 guard'))
        out['arms'][a] = dict(p_iut={w: p[w][a] for w in ('S1', 'S2')}, holm_lower=lo, bonf_upper=up, spa_ok=spa_ok, status=st)
    out['holm_members'] = {w: sorted(p[w]) for w in p}
    cols2 = dict(b3_sleeve_cells_s2()); cols2.update({f'{a}|{cn}': wcut(c['_d'], lib.S2) for a, wd in mem.items() for cn, c in wd.get('S2', {}).items()})
    out['pbo'] = pbo_of(cols2, key)
    N, cnt = dsr_N('F-SLEEVE'); out['dsr_N'] = dict(N=N, planned=N_PLANNED['F-SLEEVE'], register_plus_backfill=cnt)
    ds = dsr_cells(cols2, N); out['dsr_b42'] = {k: v for k, v in ds.items() if k.startswith('B4.2')}
    for a in mem:
        dd = {k: v for k, v in ds.items() if k.startswith(a + '|')}; out['arms'][a]['dsr'] = dd; out['arms'][a]['dsr_ok'] = bool(dd) and all((v['dsr'] or 0) >= .95 for v in dd.values())
    out['note'] = 'B8.2\'s guard has not run: Holm among the run arms (B3 + B4.2) is a lower bound, Bonferroni over the 16 planned arms an upper bound (D-B3-5)'
    return out

def family_fallback(R44, key):
    out = dict(arms={})
    arms = [a for a in ('B4.4-PL', 'B4.4-VWAP') if 'S1' in R44['arms'].get(a, {})]
    ps = {a: max(R44['arms'][a][w]['meanlog']['p'] for w in ('S1', 'S2')) for a in arms}
    hp = LS.holm([ps[a] for a in arms]) if arms else []
    N, cnt = dsr_N('F-FALLBACK'); out['dsr_N'] = dict(N=N, planned=N_PLANNED['F-FALLBACK'], register_plus_backfill=cnt)
    cells = {a: wcut(R44['arms'][a]['S2']['_d'], lib.S2) for a in ('B4.4-PL', 'B4.4-VWAP', 'B4.4-PL+1y') if 'S2' in R44['arms'].get(a, {})}
    ds = dsr_cells(cells, N); out['dsr'] = ds
    for a, h in zip(arms, hp): out['arms'][a] = dict(p=ps[a], holm=float(h), met=bool(h < .05), dsr=ds.get(a), dsr_ok=bool(ds.get(a) and (ds[a]['dsr'] or 0) >= .95))
    return out

# ===================================================================================================================== verdicts
def load_power():
    p = pd.read_csv(os.path.join(lib.OUT, 'power.csv')); p = p[p.kind == 'arm']
    want = open(os.path.join(lib.OUT, 'power.sha256')).read().split()[0]
    if lib.sha256_file(os.path.join(lib.OUT, 'power.csv')) != want: raise RuntimeError('power.csv hash differs from out/power.sha256')
    return {r.arm: dict(label=r.label, power=r.power_at_delta, mc_se=r.mc_se) for r in p.itertuples() if str(r.entry).startswith('B4.')}

def verdicts(R41, R42, R43, R44, R45, FR, FS, FF, power, checks):
    V = {}
    pr = FR['pbo'].get('pbo'); pbo_ok = pr is not None and pr < .25
    for a in ('A', 'B', 'C'):
        arm = f'B4.1-{a}'; A = R41['arms'][arm]; wins = ('S2',) if a == 'A' else ('S1', 'S2'); notes = []
        own = all(A[w]['own_ok'] for w in wins)
        if A['orders']['arm_yr'] > A['orders']['v7ns_yr']: notes.append(f"turnover: {A['orders']['arm_yr']:.1f} vs V7ns {A['orders']['v7ns_yr']:.1f} ledger rows a year: the pass must also hold at cex25 (2.6; checked in the cost-level check)")
        fo = FR['arms'][arm]; st = 'passed' if (own and fo['status'] == 'met' and fo['dsr_ok'] and pbo_ok) else 'failed'
        s3 = s3_kill(A['S3']['dcvar']['est'], A['S3']['dcvar']['se']) if st == 'passed' else dict(applicable=False, note='not reached (rule not met)')
        if st == 'passed' and s3['killed']: st = 'failed'; notes.append('killed by the S3 rule of 2.3')
        if st == 'passed' and arm in checks and not checks[arm]['ok']: st = 'failed'; notes.append('killed by the 2.11 checks')
        if st == 'passed' and any(A[w]['equiv_remove_rangebid'] for w in wins): notes.append('equivalent to removing the range bid (2.5): no shadow family')
        V[arm] = dict(own_ok=own, family=fo['status'], dsr_ok=fo['dsr_ok'], pbo=pr, pbo_ok=pbo_ok, s3=s3, status=st, notes=notes,
                      failed_conditions={w: [k for k, v in A[w]['cond'].items() if not v] for w in wins})
    # B4.2
    d85 = R42['decision'][(85., 'f0')]
    keep_b = all(d85['b'][w]['ok'] for w in ('S1', 'S2'))
    V['B4.2-b'] = dict(status='keep the coded limits' if keep_b else 'coded limits do not meet the keep criterion', keep=keep_b, decision=d85['b'],
                       strike_rule=R42['strike_rule'], note='decision rule (no statistical test); evaluated at 85 USD cex0')
    ce = {fk: R42['cells'][(85., fk)] for fk in ('f0', 'f25')}
    own_e = all(ce[fk][w]['cmp']['e_vs_none']['own_ok'] for fk in ('f0', 'f25') for w in ('S1', 'S2'))
    fo = FS['arms']['B4.2-e']; pbs = FS['pbo'].get('pbo'); pbs_ok = pbs is not None and pbs < .25
    st = 'failed' if (not own_e or str(fo['status']).startswith('not met') or not fo['dsr_ok'] or (pbs is not None and not pbs_ok)) else ('passed' if fo['status'] == 'met' else 'pending')
    notes = []
    if st == 'passed':
        s3 = {fk: s3_kill(ce[fk]['S3']['cmp']['e_vs_none']['dcvar']['est'], ce[fk]['S3']['cmp']['e_vs_none']['dcvar']['se']) for fk in ('f0', 'f25')}
        if any(v['killed'] for v in s3.values()): st = 'failed'; notes.append('killed by the S3 rule of 2.3')
    else: s3 = dict(applicable=False, note='not reached (rule not met)')
    V['B4.2-e'] = dict(own_ok=own_e, family=fo['status'], dsr_ok=fo['dsr_ok'], pbo=pbs, s3=s3, status=st, notes=notes, keep_b=keep_b,
                       failed_conditions={f'85|{fk}|{w}': [k for k, v in ce[fk][w]['cmp']['e_vs_none']['cond'].items() if v is False] for fk in ('f0', 'f25') for w in ('S1', 'S2')})
    co = R42['cells'][(85., 'f0')]
    own_o = all(co[w]['cmp']['off_vs_b']['own_ok'] for w in ('S1', 'S2')); fo = FS['arms']['B4.2-off']
    st = 'failed' if (not own_o or str(fo['status']).startswith('not met') or not fo['dsr_ok'] or (pbs is not None and not pbs_ok)) else ('passed' if fo['status'] == 'met' else 'pending')
    notes = []
    earns = all(co[w]['cmp']['off_vs_b']['sleeve_earns_risk'] for w in ('S1', 'S2'))
    if earns: notes.append('(b) beats (off) on CAGR by >= 1 point at no worse CVaR in S1 and S2: the sleeve earns its risk; nothing changes')
    if st == 'passed':
        s3 = s3_kill(co['S3']['cmp']['off_vs_b']['dcvar']['est'], co['S3']['cmp']['off_vs_b']['dcvar']['se'])
        if s3['killed']: st = 'failed'; notes.append('killed by the S3 rule of 2.3')
    else: s3 = dict(applicable=False, note='not reached (rule not met)')
    V['B4.2-off'] = dict(own_ok=own_o, family=fo['status'], dsr_ok=fo['dsr_ok'], pbo=pbs, s3=s3, status=st, notes=notes, sleeve_earns_risk=earns,
                         failed_conditions={w: [k for k, v in co[w]['cmp']['off_vs_b']['cond'].items() if not v] for w in ('S1', 'S2')})
    V['B4.2-crashbuy-shadow'] = dict(status='ran', note='descriptive replay (no pass rule)')
    # B4.3
    c3 = R43['cells']; own3 = all(c3[(85., ex)][w]['own_ok'] for ex in ('cex0', 'cex25') for w in ('S1', 'S2'))
    fo = FR['arms']['B4.3']; bp = R43.get('family_pbo', {}).get('pbo'); notes = []
    if not R43['fidelity']['ok']: notes.append('fidelity gate not met: the Zarattini component was dropped (ensemble of R3, R5, EWMAC)')
    st = 'passed' if (own3 and fo['status'] == 'met' and fo['dsr_ok'] and pbo_ok and bp is not None and bp < .25) else 'failed'
    s3 = {ex: s3_kill(c3[(85., ex)]['S3']['dcvar']['est'], c3[(85., ex)]['S3']['dcvar']['se']) for ex in ('cex0', 'cex25')} if st == 'passed' else dict(applicable=False, note='not reached (rule not met)')
    if st == 'passed' and any(v['killed'] for v in s3.values()): st = 'failed'; notes.append('killed by the S3 rule of 2.3')
    if st == 'passed' and 'B4.3' in checks and not checks['B4.3']['ok']: st = 'failed'; notes.append('killed by the 2.11 checks')
    if bp is not None and bp >= .25: notes.append(f'blend-family PBO {bp:.3f} >= 0.25: recorded as an observation record of the blend family beside C8 (no shadow family, no route to money)')
    V['B4.3'] = dict(own_ok=own3, family=fo['status'], dsr_ok=fo['dsr_ok'], pbo_frisk=pr, pbo_family=bp, s3=s3, status=st, notes=notes,
                     failed_conditions={f'85|{ex}|{w}': [k for k, v in c3[(85., ex)][w]['cond'].items() if not v] for ex in ('cex0', 'cex25') for w in ('S1', 'S2')})
    for n in ('R3', 'R5', 'ZCombo', 'EWMAC'): V[f'B4.3-comp-{n}'] = dict(status='ran', note='descriptive component run (counted)')
    # B4.4
    for nm in ('PL', 'VWAP', 'PL+1y'):
        arm = f'B4.4-{nm}'; A = R44['arms'][arm]
        if 'status' in A: V[arm] = dict(status='not run', note=A['status']); continue
        own = all(A[w]['own_ok'] for w in ('S1', 'S2')); notes = []
        if R44['no_gap']: V[arm] = dict(status='failed', own_ok=own, notes=['no gap to recover: C9b-Mayer\'s CAGR gap to C0 is below 1 point in both windows; nothing changes'], failed_conditions={w: [k for k, v in A[w]['cond'].items() if not v] for w in ('S1', 'S2')}); continue
        if nm == 'PL+1y':
            pl = R44['arms'].get('B4.4-PL', {}); same_sign = all(np.sign(A[w]['meanlog']['est']) == np.sign(pl[w]['meanlog']['est']) for w in ('S1', 'S2')) if 'S1' in pl else None
            V[arm] = dict(status='ran (robustness arm)', own_ok=own, same_sign_as_PL=same_sign, failed_conditions={w: [k for k, v in A[w]['cond'].items() if not v] for w in ('S1', 'S2')}); continue
        fo = FF['arms'].get(arm, {}); rob = R44['arms'].get('B4.4-PL+1y', {})
        rob_ok = True
        if nm == 'PL': rob_ok = ('S1' in rob) and all(np.sign(rob[w]['meanlog']['est']) == np.sign(A[w]['meanlog']['est']) for w in ('S1', 'S2'))
        st = 'passed' if (own and fo.get('met') and fo.get('dsr_ok') and rob_ok) else 'failed'
        if st == 'passed':
            s3 = s3_kill(A['S3']['meanlog']['est'], A['S3']['meanlog']['se'])
            if s3['killed']: st = 'failed'; notes.append('killed by the S3 rule of 2.3')
        else: s3 = dict(applicable=False, note='not reached (rule not met)')
        V[arm] = dict(own_ok=own, family_holm=fo.get('holm'), dsr_ok=fo.get('dsr_ok'), robustness_same_sign=rob_ok, s3=s3, status=st, notes=notes,
                      failed_conditions={w: [k for k, v in A[w]['cond'].items() if not v] for w in ('S1', 'S2')})
    # B4.5 (descriptive)
    for a, entry, hyp, fam, kind in ARMS:
        if a.startswith('B4.5'): V[a] = dict(status='ran', note='descriptive (no pass bar, no alpha)')
    for a, v in V.items():
        pw_ = power.get(a, {}); v['label'] = pw_.get('label'); v['power'] = pw_.get('power')
    return V

# ===================================================================================================================== registration, compute, save
def arm_config(arm, entry):
    return dict(batch='B4', arm=arm, entry=entry, seed=SEEDS[entry], boot=B_BOOT, n_perm=N_PERM, n_rt=N_RT, prereg=lib.check_prereg())

def register_all(REG):
    K = {}
    for arm, entry, hyp, fam, kind in ARMS:
        K[arm] = REG.register(fam, f'{arm} {hyp}: batch B4 (core risk overlays, sleeve limits, core claim)', arm_config(arm, entry), ('2011-08-19', '2026-12-08'), code_files(), kind=kind,
                              note='descriptive component run (2.9: +4 descriptive)' if kind == 'variant' else None)
    return K

def register_infra(REG):
    return REG.register('infrastructure', 'batch B4: frozen inputs (B4.1 caps, B4.2 gate and walk choices, C9a/C10a/C10b inputs, B4.4 percentiles, benchmark runs; not a hypothesis test)',
                        dict(batch='B4', stage='inputs'), ('2011-08-18', '2026-12-08'), code_files(), kind='research', note='infrastructure of batch B4 (D-L7 convention)')

def arm_sr_n(arm, R41, R42, R43, R44, R45):
    try:
        if arm.startswith('B4.1'):
            c = R41['arms'][arm]['S2']; return c['dcvar']['t'], c['n']
        if arm == 'B4.2-e': c = R42['cells'][(85., 'f0')]['S2']['cmp']['e_vs_none']; return c['dcvar']['t'], c['n']
        if arm == 'B4.2-off': c = R42['cells'][(85., 'f0')]['S2']['cmp']['off_vs_b']; return c['dcvar']['t'], c['n']
        if arm == 'B4.2-b': c = R42['cells'][(85., 'f0')]['S2']['cmp']['b_vs_none']; return c['dcvar']['t'], c['n']
        if arm == 'B4.3': c = R43['cells'][(85., 'cex0')]['S2']; return c['dcvar']['t'], c['n']
        if arm.startswith('B4.3-comp'):
            c = R43['cells'][(85., 'cex0')]['S2']['components'][arm.split('-')[-1]]; return c['dcvar']['t'], c['n']
        if arm.startswith('B4.4'):
            c = R44['arms'][arm]['S2']['meanlog']; return c['t'], c['n']
        if arm.startswith('B4.5-1'):
            c = R45['p1'][(arm.split('-')[-1], 'cex0', 'S12')]; return c['stat'], c['n']
        if arm.startswith('B4.5-4'):
            c = R45['p4'][arm.split('-')[-1]]; return c['real'], c['n']
    except Exception: return None, 0
    return None, 0

def update_register(REG, K, V, R41, R42, R43, R44, R45):
    out = {}
    for arm, entry, hyp, fam, kind in ARMS:
        v = V[arm]; k = K[arm]
        if v['status'] == 'not run':
            REG.update(k, 'archived', note=v['note']); out[arm] = dict(status='archived (not run)', key=k); continue
        sr, n = arm_sr_n(arm, R41, R42, R43, R44, R45); sr = float(sr) if sr is not None and np.isfinite(sr) else None
        REG.update(k, 'ran', sr=sr, n=n)
        st = v['status']
        if st in ('passed', 'failed'): REG.update(k, st, sr=sr, n=n, note=f"label {v.get('label')}; family {v.get('family')}")
        elif st == 'pending': REG.update(k, 'ran', sr=sr, n=n, note='pending the full family')
        out[arm] = dict(status=st, sr=sr, n=n, key=k)
    return out

def compute(P, K, Kinf, perms_n=N_PERM, workers=2):
    t0 = time.time(); res = {}
    N_A, _ = dsr_N('F-RISK'); res['N_A'] = N_A
    sig_hat, sw = lib.sigma_hat(P.close, key=Kinf); res['switch_date'] = str(sw.date())
    # outcome-free stages first: the B4.3 fidelity gate and the B4.4 gate (no blend or arm result exists yet)
    fid = fidelity_gate(px_series(P.close)); res['fidelity'] = fid; log('B4.3 fidelity gate computed')
    G44, vps = b44_inputs(P); res['gate44'] = G44; log('B4.4 gate computed')
    HI = harvest_inputs_live(P.I, {'f0': 0., 'f25': .0025}); log('B4.2 inputs built (meta_gate, walk choices)')
    R41 = run_b41(P, K, Kinf, N_A); log('B4.1 done')
    R42 = run_b42(P, K, Kinf, HI, sig_hat); log('B4.2 done')
    R43 = run_b43(P, K, Kinf, fid); log('B4.3 blend done')
    FAMR = family_members_core(P, K, Kinf, R43); log('core-shape family rebuilt')
    blend = R43['_runs'][('blend', 85., 'cex0')]['ret']; w = (lib.S1[0], lib.S2[1])
    cols = {nm: wcut(r['ret'], w) for nm, r in FAMR.items()}; cols['B4.3 blend'] = wcut(blend, w)
    R43['family_pbo'] = pbo_of(cols, K['B4.3'], metric=calmar_metric); R43['family_metrics'] = {nm: mets(s.dropna().values) for nm, s in cols.items()}
    R44 = run_b44(P, K, Kinf, G44, vps); log('B4.4 done')
    FR = family_risk(R41, R43, K['B4.1-A'], SEED_FAM); log('F-RISK family tests done')
    FS = family_sleeve(R42, K['B4.2-e']); log('F-SLEEVE family tests done')
    FF = family_fallback(R44, K['B4.4-PL']); log('F-FALLBACK done')
    power = load_power(); checks = {}
    V = verdicts(R41, R42, R43, R44, None, FR, FS, FF, power, checks)
    for arm in [a for a in ('B4.1-A', 'B4.1-B', 'B4.1-C') if V[a]['status'] == 'passed']:
        checks[arm] = b41_checks(P, K, R41, arm); log('2.11 checks computed', arm)
    if V['B4.3']['status'] == 'passed': checks['B4.3'] = b43_checks(P, K, R43); log('2.11 checks computed B4.3')
    R45 = run_b45(P, K, Kinf, R43, FAMR, perms_n, workers); log('B4.5 done')
    V = verdicts(R41, R42, R43, R44, R45, FR, FS, FF, power, checks)
    res.update(R41=R41, R42=R42, R43=R43, R44=R44, R45=R45, FR=FR, FS=FS, FF=FF, V=V, checks=checks, power=power, elapsed=time.time() - t0, _FAMR=FAMR)
    return res

def save_series(res):
    os.makedirs(OUTD, exist_ok=True)
    R41 = res['R41']; pd.concat({f'{k[0]}|{k[1]}': r['ret'] for k, r in R41['_runs'].items()}, axis=1).to_csv(os.path.join(OUTD, 'b41_daily_returns.csv'), float_format='%.10g')
    pd.DataFrame({k: v for k, v in R41['_m'].items()}).to_csv(os.path.join(OUTD, 'b41_multipliers.csv'), float_format='%.6g')
    rows = {}
    for (C, fk, nm), s in res['R42']['_sims'].items():
        for col in ('V', 'X', 'idx', 'paused', 'breach', 'LV'): rows[f'{int(C)}|{fk}|{nm}|{col}'] = s['D'][col]
    for (C, fk, nm), a in res['R42']['_acct'].items(): rows[f'{int(C)}|{fk}|{nm}|account'] = a
    pd.concat(rows, axis=1).to_csv(os.path.join(OUTD, 'b42_daily.csv'), float_format='%.10g')
    pd.concat({f'{k[0]}|{int(k[1])}|{k[2]}': r['ret'] for k, r in res['R43']['_runs'].items()}, axis=1).to_csv(os.path.join(OUTD, 'b43_daily_returns.csv'), float_format='%.10g')
    pd.concat({nm: r['ret'] for nm, r in res['_FAMR'].items()}, axis=1).to_csv(os.path.join(OUTD, 'b43_family_daily_returns.csv'), float_format='%.10g')
    E = pd.concat({**{f'comp|{n}': s for n, s in res['R43']['_comps'].items()}, 'ensemble': res['R43']['_ens']}, axis=1); E[E.index >= T('2011-08-01')].to_csv(os.path.join(OUTD, 'b43_exposures.csv'), float_format='%.6g')
    pd.concat({k: r['ret'] for k, r in res['R44']['_runs'].items()}, axis=1).to_csv(os.path.join(OUTD, 'b44_daily_returns.csv'), float_format='%.10g')
    res['R45']['_perms'].to_csv(os.path.join(OUTD, 'b45_permutations.csv'), float_format='%.8g')

def main(perms_n=N_PERM, workers=2):
    global LOGF
    t0 = time.time(); os.makedirs(OUTD, exist_ok=True); os.makedirs(SCR, exist_ok=True); LOGF = os.path.join(OUTD, 'run_log.txt')
    prereg = lib.check_prereg(); lib.check_snapshot(); log('run start; PREREG', prereg[:16], 'OMP_NUM_THREADS', os.environ.get('OMP_NUM_THREADS'))
    REG = lib.register(); ck = os.path.join(SCR, 'keys.json')
    if os.path.exists(ck):                                        # resume after an interruption: the registered keys are reused (nothing registered twice)
        kk = json.load(open(ck)); K, Kinf = kk['K'], kk['Kinf']; log('resume with the registered keys')
        for k in list(K.values()) + [Kinf]: REG.require(k)
    else:
        if any('batch B4 (core risk overlays' in r.get('name', '') for r in REG.T.rows()): raise SystemExit('B4 trials already registered: a rerun must be registered as a counted variant')
        Kinf = register_infra(REG); K = register_all(REG); json.dump(dict(K=K, Kinf=Kinf, t=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())), open(ck, 'w'))
        log('registered', len(K), 'trials + infrastructure')
    P = Real()
    res = compute(P, K, Kinf, perms_n, workers)
    REG.vault_open('B4')
    res['trial_status'] = update_register(REG, K, res['V'], res['R41'], res['R42'], res['R43'], res['R44'], res['R45'])
    res['keys'] = K; res['key_infra'] = Kinf; res['prereg_sha256'] = prereg; res['prereg_after'] = lib.check_prereg(); res['elapsed_s'] = time.time() - t0
    res['code_sha256'] = {os.path.basename(p): lib.sha256_file(p) for p in code_files() if os.path.exists(p)}
    res['run_utc'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    save_series(res)
    out = tidy({k: v for k, v in res.items() if not k.startswith('_')})
    with open(os.path.join(OUTD, 'B4.json'), 'w') as f: json.dump(out, f, indent=1, default=str)
    log('done', round(time.time() - t0), 's')
    return res

# ===================================================================================================================== development (synthetic only, 2.13)
class _SynMinutes:
    def __init__(self, em, o, h, l, c):
        self.em = em; self.o = o; self.h = h; self.l = l; self.c = c; self.day = em // 1440
        self.sig1 = LE.roll_std(np.r_[0., np.diff(np.log(c))], 1440)
    def exe_bitstamp(self, half=LE.HALF, tt=LE.TT):
        return dict(eo=self.o * (1 + half), xob=self.o * (1 - half), xh=self.h, xl=self.l, xc=self.c * (1 - half), tt=tt)

class Synthetic:
    """development only (2.13): synthetic 5-minute bars, daily closes, minutes and engine paths; prints only synthetic numbers"""
    synthetic = True
    def __init__(self, seed=7):
        self.seed = seed; self.rng = np.random.default_rng(seed); M = LE.W7.V.M
        I0 = LE.inputs()['I']; b5r = I0['b5']
        lr = np.diff(np.log(b5r.close.values[-288 * 400:])); lr = lr[np.isfinite(lr)]
        z = lib.synthetic(lr, n=len(b5r) - 1, seed=seed, mean_block=50)
        c = float(b5r.close.values[0]) * np.exp(np.r_[0., np.cumsum(z)]); o = np.r_[c[0], c[:-1]]; w = np.abs(self.rng.standard_normal(len(c))) * 6e-4
        b5 = pd.DataFrame(dict(open=o, high=np.maximum(o, c) * (1 + w), low=np.minimum(o, c) * (1 - w), close=c, volume=b5r.volume.values), index=b5r.index)
        d = M.bars(b5, '1D'); d.index = d.index - pd.Timedelta(days=1)
        self.I = dict(I0); self.I['b5'] = b5; self.I['d'] = d
        self.close = d.close[d.index <= lib.LAST_FULL]
        bb = LE.bench('V7ns', 85., 'cex0'); self.vb = LE.daily_value(bb).pct_change().dropna(); self.days_ref = bb['days'][bb['days'].index <= lib.LAST_FULL]
    def engine(self, key, ex, cap, start, X=None, inp=None, **kw):
        lib.register().require(key)
        h = abs(hash((ex, cap, start, str(sorted((X or {}).keys())), str(sorted((k, str(v)) for k, v in kw.items())), id(inp) % 7))) % (2 ** 31)
        idx = self.I['idx']; idx = idx[idx <= lib.LAST_FULL]
        base = lib.synthetic(self.vb.values, n=len(idx), seed=self.seed, mean_block=20)
        eps = lib.synthetic(self.vb.values * .3, n=len(idx), seed=h, mean_block=20)
        r = pd.Series(base + (eps if (X or kw.get('share') == 0. or inp is not None) else 0.) - (.0025 if ex == 'cex25' else 0.) / 365, index=idx)
        r = r[r.index >= T(start)]; v = cap * (1 + r).cumprod()
        rng = np.random.default_rng(h); tg = pd.Series(np.round(np.clip(np.cumsum(rng.choice([-.25, 0, 0, 0, 0, 0, 0, 0, .25], len(v))), 0, 4)) / 4, index=v.index).clip(0, 1)
        d = pd.DataFrame(dict(value=v.values, cash=v.values * (1 - tg.values) * .9, target=tg.values, exposure=tg.values), index=v.index)
        return dict(value=v, ret=v.pct_change().dropna(), days=d, orders=1000 + h % 50, orders_yr=float(100 + h % 7), orders_core=500, orders_bid=500)
    def minutes(self):
        a, b = T('2016-01-01'), T('2026-12-09'); em = np.arange(int(a.value // 60_000_000_000), int(b.value // 60_000_000_000), dtype=np.int64)
        base = np.log(lib.minutes('2024-01-01', '2024-03-01', frame=False)['c'].astype(float)); r0 = np.diff(base); r0 = r0[np.isfinite(r0)]
        z = lib.synthetic(r0 * 1.6, n=len(em) - 1, seed=self.seed, mean_block=30)
        c = 500. * np.exp(np.r_[0., np.cumsum(z)]); o = np.r_[c[0], c[:-1]]; w = np.abs(self.rng.standard_normal(len(c))) * 4e-4
        return _SynMinutes(em, o, np.maximum(o, c) * (1 + w), np.minimum(o, c) * (1 - w), c)
    def reduced(self, name, vp=None, force=False): return None
    def cm_variant(self, name): return None

def dev(seed=7, perms_n=2, workers=2):
    """development on synthetic data with a throw-away register (2.13); prints only synthetic numbers"""
    global LOGF, PERM_DIR
    LOGF = None; PERM_DIR = os.path.join(lib.SCRATCH, 'b4dev', 'perm_dev')
    import shutil; shutil.rmtree(PERM_DIR, ignore_errors=True)
    with lib.temp_register() as REG:
        Kinf = register_infra(REG); K = register_all(REG)
        P = Synthetic(seed); log('synthetic provider ready')
        res = compute(P, K, Kinf, perms_n, workers)
        res['trial_status'] = update_register(REG, K, res['V'], res['R41'], res['R42'], res['R43'], res['R44'], res['R45'])
        out = tidy({k: v for k, v in res.items() if not k.startswith('_')})
        json.dumps(out, default=str)
    return res, out

def dev_checks(seed=7):
    """development: the 2.11 check code of B4.1 and B4.3 on synthetic data (Binance klines replaced by synthetic klines)"""
    with lib.temp_register() as REG:
        Kinf = register_infra(REG); K = register_all(REG); P = Synthetic(seed)
        R41 = run_b41(P, K, Kinf, 77); c41 = b41_checks(P, K, R41, 'B4.1-A'); log('b41 checks', c41['ok'], c41['cost_levels']['share_same_sign'], c41.get('s0', {}).get('killed'))
        fid = fidelity_gate(px_series(P.close)); fid['ok'] = True
        R43 = run_b43(P, K, Kinf, fid)
        rng = np.random.default_rng(1); kl0 = lib.binance_klines
        def fake(sym, interval='1d', market='spot', start=None, end=None, allow_missing=True):
            ix = pd.date_range('2018-01-01', '2025-12-08', freq='D', tz='UTC'); c = 100 * np.exp(np.cumsum(rng.standard_normal(len(ix)) * .04))
            return pd.DataFrame(dict(close=c, asset_id=sym + '#0'), index=ix)
        lib.binance_klines = fake
        try: c43 = b43_checks(P, K, R43)
        finally: lib.binance_klines = kl0
        log('b43 checks', c43['ok'], c43['s0']['killed'], c43['cross_asset'].get('share_positive'), c43['spec_curve']['share_same_sign'], len(c43['spec_curve']['dcvar']))
        json.dumps(tidy(dict(c41=c41, c43=c43)), default=str)
    return c41, c43

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'run': main()
    elif len(sys.argv) > 1 and sys.argv[1] == 'devchecks': dev_checks()
    elif len(sys.argv) > 1 and sys.argv[1] == 'dev':
        DEV_FORCE_GATE44 = True
        r, o = dev(); json.dump(o, open(os.path.join(lib.SCRATCH, 'b4dev', 'dev_out.json'), 'w'), indent=1, default=str); print('dev ok')
    else: print('usage: b4_core.py run | dev')
