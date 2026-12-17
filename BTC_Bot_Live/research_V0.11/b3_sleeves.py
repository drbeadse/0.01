"""research_V0.11 batch B3 (PREREG.md section 6): crash gating of short-vol sleeves, sleeve risk controls, the core cut.

Entries and counted arms (ids as in out/power.csv):
  B3.1 crash_tail_model-H6 (F-SLEEVE): B3.1-G1-M0, B3.1-G2-M0, B3.1-G1-Mstar, B3.1-G2-Mstar, B3.1-rangebid-report (report only)
  B3.2 crash_tail_model-H7 (F-RISK):   B3.2-M0, B3.2-Mstar
  B3.3 tricks_lore-H4 (F-SLEEVE):      B3.3-crashbuy-A, B3.3-crashbuy-B, B3.3-ladder-A, B3.3-ladder-B
  B3.4 sizing_risk_drawdown-H6 (F-SLEEVE): B3.4-delayed_stop, B3.4-cooldown, B3.4-dd_stop
  plus the 9 M* composition choices (F-SLEEVE, kind variant, note 'M* composition') and one vault_open (S3 is read).
Seeds 20261216 + 31..34 (lib.seed_of(30 + i) for B3.i, the convention of B1 and B7); family tests seed_of(30). One process.

Everything below was fixed before the registered run (PREREG 2.13: the statistics and simulators were developed on synthetic series
with a throw-away register; the engine plumbing was checked only with neutral hooks, which reproduce the published L.5 benchmarks;
one run on real data; results written once). Choices the PREREG text leaves open (D-B3-*; repeated in RESULTS_B3.md):

INPUTS FROM EARLIER BATCHES. B5.3: no haircut (out/B5/B5_3_haircut.json), so the L.6 minute trade-through fill rule stays; B5.5 failed,
  so the flat 2 bp half-spread stays for every sleeve fill (out/B5/B5_5_cost_model.json). B1 and B2: every arm failed, so no layer or
  flag passed: B1.1 (F3+F4 layer), F4b, the IV bottom and top terms, recalibration (B1.3), F1+F2 (B2.1), the MVRV flag (B2.3), attention
  flag (A) and joint flag (B) (B2.4) are all excluded from M*.
MODELS (frozen before any arm runs; out/B3/m0_daily.csv, out/B3/mstar_daily.csv; hashes in out/m0.sha256, out/mstar.sha256).
  M0 = Layer 0 of 2.7 without recalibration + F3 + F4, beta = +0.4 each: P = expit(logit(P0) + 0.4 (F3 + F4)), for F7 (B3.1) and F30
  (B3.2). P0 = B1's filtered-historical-simulation Layer 0 (b1_crash.fhs_layer0, monthly refits, seed of B1.3 + 7 / + 30) and F3, F4
  = B1's flags (b1_crash.build_panel on the engine close with lib.sigma_hat; EWMA sigma-hat before the switch date 2017-12-31); both
  are recomputed here with B1's own functions and asserted equal to out/B1/btc_layer0_flags.csv (max abs difference < 1e-8).
  M* = Layer 0 alone (nothing passed in B1-B2; B1.3 failed, so no recalibration). M* differs from M0, so the B3.1 M* arms run; M*_S1
  (the inputs that exist on 2014-01-01) = M* itself. B3.2's M* arm is recorded "not run: no crash input passed" (B3.2 Runs).
  Base rate (2.5): the expanding label-closed frequency of the event over the registry's origins from 2011-08-18 (lib_stats.wf_base_rate,
  H = 7 / 30). States (2.7): Amber = P > 1.25 x base rate, Red = P > 2 x base rate; a day without P or base rate is not gated.
  Timing: the state at origin d (known at the close of day d) acts on day d + 1: bid_mask[d + 1] = 0 (B3.1, lagged here; the engine's
  hook applies the value of day D to bids placed during D) and the target hook of B3.2 through lib_engine.scale_fn (bar_of_day shifts).
B3.1 (D-B3-1). Engine V7ns (short 0, no interest, range bid on) with bid_mask = 0 on gated days; G1 pauses on M Amber or Red, G2 on Red
  only, M = M0 or M*. One engine path per configuration from 2014-01-01 (the entry's data line) to 2026-12-08; S1, S2 and S3 are cut
  from it (as the L.5 benchmarks: at 85 USD the account has grown by S2, D-L18). Configurations 85 and 1,000 USD x cex0 and cex25; the
  primary configuration, on which the pass is decided, is 85 USD cex0 (2.6: 85 USD primary, 0% fee measured); the other three are
  reported. The gates only remove range-bid buys, so an arm cannot trade more than V7ns (checked: ledger rows a year); 2.6's
  turnover rule therefore does not add cex25. Pass of an arm (each in S1 and S2): CVaR 5% better than V7ns's with the one-sided
  paired stationary-bootstrap p < 0.05 and t >= 3.8 (lib_stats.paired_boot, 5,000 draws, Politis-White block of the difference,
  floor 10); MaxDD better than V7ns's (point estimate, descriptive); CAGR >= V7ns's - 1 point; CAGR >= v7z's; MaxDD and CVaR no worse
  than v7z's, or Calmar better than v7z's; the F-SLEEVE family gate (below); PBO < 0.25; DSR >= 0.95; S3 kill (2.3) on Delta-CVaR.
  An M* pass is reported as "passed with a data-chosen model" and needs the M0 arm of the same pause rule not to have Delta-CVaR of the
  opposite sign in S2. Metric "sleeve P&L inside crash windows": the daily log-return difference (V7ns - v7z) and (arm - v7z) summed
  over F7 crash-window days (from the day after each declustered F7 episode's onset to its trough within the episode horizon, the crash
  note's break-even definition), per window; descriptive. Range-bid report (venue_decision_integrated-H5, counted, no pass rule): V7ns
  (range bid on) against v7z (off) at cex0, cex10, cex25, 85 and 1,000 USD, per window: CAGR, MaxDD, CVaR, Delta-CVaR and its t.
B3.2 (D-B3-2). Arm M0: target hook E5 -> 0.5 E5 on M0-Red-for-F30 days (lib_engine.scale_fn with a daily multiplier 0.5 / 1, applied on
  the next day; a zero target stays zero, so the cut acts only while V7ns is long). Arm and benchmarks (V7ns, v7z) run from 2018-01-01
  at 85 USD ("walk-forward from 2018"), cex0 and cex25; windows S1' = 2018-01-01..2021-12-31, S2, S3. Precision (i): the share of Red
  origins t (window start <= t <= window end - 30, 2.3) whose next day t + 1 (the day the cut acts) is an F30 crash-window day (the crash
  note's definition, as above, with H = 30, from which p* = 0.48 was computed); the share of Red origins with F30_t = 1 is reported beside
  it. Pass: precision >= 0.48 in S1' and S2; CVaR better with p < 0.05 and t >= 3.8, MaxDD better (descriptive), CAGR >= V7ns - 1 point,
  in S1' and S2; the F-RISK family gate; DSR >= 0.95; PBO (F-RISK); S3 kill. The cut and its restore are extra orders: if the arm has
  more ledger rows a year than V7ns, the pass must also hold at cex25 (2.6). Reported against v7z (2.5: a pass whose CVaR is not also
  better than v7z's at CAGR >= v7z - 1 point is labelled "equivalent to removing the range bid" and creates no shadow family).
B3.3 (D-B3-3). Sleeves: the L.6 crash-buy (-4% in 60 minutes, exit +1% or after 240 minutes) and the no-stop ladder (EMA-1440, g 2%,
  K 5) on Bitstamp minutes, 2014-01-01..2026-12-08, one continuous run per configuration, fills as lib_engine (2 bp half-spread, 1 bp
  trade-through), fee 0 (with the core at cex0) and 0.25% (with the core at cex25). Gate A: no new sleeve entry (crash-buy signal or
  ladder lot) on day d unless V7ns's target on day d (decided at the day's first bar from the previous close; the frozen engine's
  days.target) is > 0; gate B: unless the engine close of day d - 1 is above the mean of the 200 closes ending at d - 1. Open positions
  and resting sells are unaffected by the gate. Account: the sleeve trades the V7ns account's idle cash. Account daily return
  r_acct,t = r_V7ns,t + w_{t-1} r_sleeve,t with w_{t-1} = cash / value of the V7ns path at the end of day t - 1 (the sleeve is re-sized
  daily to the idle cash; it does not compete with the core's orders: an approximation, D-B3-3), at 85 and 1,000 USD; the minimum order
  of 2.6 (85 USD: max(10 USD, 0.00026 BTC x price); 1,000 USD: the fixed 10 USD lot) is checked on each entry against the idle USD of
  the previous day (crash-buy: the whole idle cash; ladder: the lot's share of it). Sleeve excess (zero_fee_edge.md): daily sleeve
  P&L - e x BTC's daily return (UTC-day closes of the minutes), e = the sleeve's average exposure in the window; excess %/yr = 365 x
  mean; excess t = fixed-b HAC t (b = 0.1; Newey-West lag 10 reported). Sleeve max drawdown on the cumulated daily sleeve returns.
  Pass (each window S1, S2, at both fees, at 85 USD, the primary account; 1,000 USD reported): gated excess >= ungated; sleeve MaxDD at
  least 30% smaller (|MDD_g| <= 0.7 |MDD_u|); excess t not lower; account CVaR 5% better (gated account vs the ungated account) with
  p < 0.05 and t >= 3.8; the F-SLEEVE family gate; PBO; DSR; S3 kill on the account Delta-CVaR. Hold is reported beside it.
B3.4 (D-B3-4). The entry says "Bitstamp 5-minute bars ... sleeve rules frozen (L.6)"; the frozen L.6 rules are minute rules (their signal,
  target and fill checks are per minute), so every B3.4 sleeve runs on minutes (as the power worlds of L.11 and the B3.3 sleeves); this
  is a deviation from the letter. Sleeve P&L as a fraction of the sleeve (no account, no minimum order, as the L.11 sleeve worlds;
  the entry names no account size): crash-buy daily P&L = the trade returns booked on their exit day (each trade the whole sleeve);
  ladder = its daily equity return. Each window (S1, S2, S3) is a separate run that starts flat with the full budget, so the
  drawdown stop's "no auto-restart" acts inside a window and S2 does not inherit S1's stop. Arms: (delayed_stop) a position whose loss
  (minute bid close / entry - 1) reaches -2 sigma-hat triggers a 60-minute wait; if after exactly 60 minutes the loss still exceeds
  2 sigma-hat it is sold at that minute's bid close, else the trigger is cleared (it can trigger again); sigma-hat = the BTC daily
  sigma-hat of 2.5 (EWMA before 2017-12-31, har5_cal_bc after) in force at the entry (the previous day's value), as a fraction of the
  position's value; a stopped ladder lot becomes free again, like a timed-out lot in the frozen simulator. (cooldown) after the third
  losing trade (return < 0 after fees) within 7 days, no new entry for 72 hours (a rolling count, no reset); it runs in a sleeve x fee
  cell only if the one-sided Wald-Wolfowitz runs test (fewer runs than independence implies, i.e. clustered losses) on that cell's
  no-stop trade win/loss sequence of S1 + S2 has p < 0.10 (a sequence without a loss cannot show clustering: p = 1); otherwise the arm
  is "not run" in that cell and cannot pass. (dd_stop) when the sleeve's marked equity (budget units: crash-buy 1 + the summed trade
  returns, open position marked at the minute close; ladder cash + lots x close) falls 0.05 below its running peak, everything is sold
  at the bid close and the sleeve stays off for the rest of the window. Benchmarks: no stop; inventory cap (report only): at most 3 of
  the ladder's 5 lots held (the crash-buy holds one position at a time, so its cap is the no-stop rule). Pass of an arm (each window,
  both fees, both sleeves): CVaR 5% of the daily sleeve P&L cut by >= 20% (point estimate) with the one-sided paired-bootstrap p < 0.05
  and t >= 3.8 on Delta-CVaR (as L.11 operationalized it); mean P&L non-inferior: the one-sided 95% fixed-b HAC lower bound of the
  mean daily difference (arm - no stop) >= -0.1 |the no-stop mean|; the F-SLEEVE family gate on the sleeve's own d_t (as L.11, D-L15);
  PBO; DSR; S3 kill on Delta-CVaR. Binance BTCUSDT minutes (2017-08-17 on; windows of 2.3's Binance row) are run the same way and
  reported as the second venue (no pass weight).
FAMILY TESTS (D-B3-5). d_t = min(r_b,t, 0)^2 - min(r_a,t, 0)^2 per cell (account level for B3.1, B3.2, B3.3; sleeve level for B3.4).
  D6.2 made Holm primary (out/D6/family_test_primary.json); StepM is the cross-check. Each cell's p = the one-sided fixed-b HAC p of its
  mean d_t; an arm needs every cell its pass names, so its p is the largest of its cells' p (intersection-union), per window, and the
  arm's family-adjusted p is the largest over S1 and S2. F-SLEEVE has 16 planned arms and B4.2 and B8.2's guard have not run: as B7 did
  for F-VOL (D-B7-7), "met" needs Bonferroni over 16 < 0.05 (an upper bound of the final Holm p) and "not met" follows from Holm among
  B3's own arms >= 0.05 (a lower bound); otherwise "pending B4.2, B8.2". F-RISK: B3.2-M0 is its only member here (Bonferroni over 6 /
  its own p). The SPA gate (lib_stats.spa, consistent p, 5,000 draws) runs per window over every B3 member cell on the union of days
  (pending the later members); StepM over the same cells. PBO (lib_stats.pbo_cscv, 16 contiguous blocks) on S2 over B3's member cells
  (B3.4 sleeve-level cells beside account-level ones: the family's one common loss); F-RISK has one member here (fewer than 4 arms:
  PBO pending B4). DSR (trials.Trials.dsr through lib_stats.dsr): sr = per-day Sharpe of the cell's S2 d_t, skew and kurtosis of that
  series, N = max(the planned count of 2.9 / L.11: F-SLEEVE 27, F-RISK 77, the register's count + BACKFILL lines), var_sr = the variance
  of the per-day Sharpe ratios of all B3 member cells of the family in S2, floored at 1/n; every required cell needs DSR >= 0.95.
  Program FDR (D6.4) beside every family verdict; contamination discount (D6.3) beside every S3 number; the registry's borderline set
  (L.1 fail branch, D-L19) beside every crash result. Placebo, S0 and specification-curve checks (2.11) run only for survivors.
"""
import os, sys, json, time, math, warnings
import numpy as np, pandas as pd
from numba import njit
from scipy import stats as sst
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib, lib_stats as LS, lib_engine as LE
import b1_crash as B1

T = lib.T
OUTD = os.path.join(lib.OUT, 'B3')
SEEDS = {f'B3.{i}': lib.seed_of(30 + i) for i in range(1, 5)}
SEED_FAM = lib.seed_of(30)
BETA = 0.4
B_BOOT = 5000
W3 = dict(S1=lib.S1, S2=lib.S2, S3=lib.S3)
W32 = dict(S1=(T('2018-01-01'), T('2021-12-31')), S2=lib.S2, S3=lib.S3)
WBIN = dict(S1=(T('2017-08-17'), T('2021-12-31')), S2=lib.S2, S3=(T('2025-12-09'), T('2026-11-30')))
CAPS = (85., 1000.)
CORE_EX = {0.: 'cex0', .0025: 'cex25'}
FEES = {'f0': 0., 'f25': .0025}
N_PLANNED = {'F-SLEEVE': 27, 'F-RISK': 77}
FAM_SIZE = {'F-SLEEVE': 16, 'F-RISK': 6}
LOGF = None

ARMS = [('B3.1-G1-M0', 'B3.1', 'crash_tail_model-H6', 'F-SLEEVE'), ('B3.1-G2-M0', 'B3.1', 'crash_tail_model-H6', 'F-SLEEVE'),
        ('B3.1-G1-Mstar', 'B3.1', 'crash_tail_model-H6', 'F-SLEEVE'), ('B3.1-G2-Mstar', 'B3.1', 'crash_tail_model-H6', 'F-SLEEVE'),
        ('B3.1-rangebid-report', 'B3.1', 'venue_decision_integrated-H5 (merged)', 'F-SLEEVE'),
        ('B3.2-M0', 'B3.2', 'crash_tail_model-H7', 'F-RISK'), ('B3.2-Mstar', 'B3.2', 'crash_tail_model-H7', 'F-RISK'),
        ('B3.3-crashbuy-A', 'B3.3', 'tricks_lore-H4', 'F-SLEEVE'), ('B3.3-crashbuy-B', 'B3.3', 'tricks_lore-H4', 'F-SLEEVE'),
        ('B3.3-ladder-A', 'B3.3', 'tricks_lore-H4', 'F-SLEEVE'), ('B3.3-ladder-B', 'B3.3', 'tricks_lore-H4', 'F-SLEEVE'),
        ('B3.4-delayed_stop', 'B3.4', 'sizing_risk_drawdown-H6', 'F-SLEEVE'), ('B3.4-cooldown', 'B3.4', 'sizing_risk_drawdown-H6', 'F-SLEEVE'),
        ('B3.4-dd_stop', 'B3.4', 'sizing_risk_drawdown-H6', 'F-SLEEVE')]
MSTAR_CHOICES = [('B1.1 F3+F4 layer', 'B1.1-F3F4'), ('F4b', 'B1.1-F4b'), ('IV bottom-tail term', 'B1.2-bottom'), ('IV top-tail term', 'B1.2-top'),
                 ('recalibration', 'B1.3'), ('F1+F2', 'B2.1-F7/F30'), ('MVRV flag', 'B2.3'), ('attention flag (A)', 'B2.4-A'), ('joint flag (B)', 'B2.4-B')]

def log(*a):
    s = time.strftime('%H:%M:%S') + ' ' + ' '.join(str(x) for x in a)
    print(s, flush=True)
    if LOGF:
        with open(LOGF, 'a') as f: f.write(s + '\n')

def code_files():
    fs = [os.path.join(HERE, f) for f in ('lib.py', 'lib_stats.py', 'lib_engine.py', 'b1_crash.py', 'b3_sleeves.py')]
    fs += [os.path.join(lib.SNAP, m + '.py') for m in ('magnitude', 'histstore', 'trials')] + [os.path.join(lib.FROZEN, 'reverse_bot_v7.py')]
    return fs

def expit(x): return 1. / (1. + np.exp(-x))
def logit(p): p = np.clip(np.asarray(p, float), 1e-12, 1 - 1e-12); return np.log(p / (1 - p))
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

# ===================================================================================================================== crash models M0, M*
def crash_windows(reg, ev, H):
    """crash-window days of the crash note's break-even (extra/crash_tail_model/code/breakeven.py): for each declustered episode with
    onset a and last event day z, the days after a through the trough of the close over [a, z + H]. Returns a boolean Series by day."""
    c = reg['close']; f = reg[ev].fillna(0.).values > 0; win = pd.Series(False, index=reg.index)
    _, eps = lib.decluster(f.astype(float), H)
    for a_i, z_i in eps:
        a, z = reg.index[a_i], reg.index[z_i]
        w = c[(c.index >= a) & (c.index <= z + pd.Timedelta(days=H))]; tr = w.idxmin()
        win[(win.index > a) & (win.index <= tr)] = True
    return win

def build_models(key, synthetic_close=None):
    """M0 and M* daily panels (F7 and F30): Layer 0 and flags with B1's own functions, base rates, states"""
    if synthetic_close is None:
        close = lib.daily_close('engine')
        reg = pd.read_csv(os.path.join(lib.OUT, 'crash_registry.csv'), index_col=0, parse_dates=True, float_precision='round_trip')
        want = open(os.path.join(lib.OUT, 'crash_registry.sha256')).read().split()[0]
        if lib.sha256_file(os.path.join(lib.OUT, 'crash_registry.csv')) != want: raise RuntimeError('crash registry hash differs')
        ix = pd.DatetimeIndex(reg.index); reg.index = ix.tz_convert('UTC') if ix.tz is not None else ix.tz_localize('UTC')
        sh, sw = lib.sigma_hat(close, key=key)
    else:
        close = synthetic_close; reg = lib.crash_registry(close); sh = lib.ewma_sigma(close); sw = None
    A = B1.build_panel('BTC', close, 'crypto', key, sig_hat=sh, registry=reg)
    refit_days = pd.DatetimeIndex(sorted(set(A.idx[B1.monthly_refits(A.idx)])))
    s13 = B1.SEEDS['B1.3']
    p0 = {'F7': B1.fhs_layer0(A, -.10, 7, s13 + 7, refit_days), 'F30': B1.fhs_layer0(A, -.20, 30, s13 + 30, refit_days)}
    M = pd.DataFrame(index=A.idx); M['close'] = A.close.values; M['sigma_hat'] = A.sh.values
    M['F3'] = A.flags['F3']; M['F4'] = A.flags['F4']
    check = None
    if synthetic_close is None:
        P = pd.read_csv(os.path.join(lib.OUT, 'B1', 'btc_layer0_flags.csv')); P.index = pd.DatetimeIndex(pd.to_datetime(P.date)).tz_localize('UTC')
        check = {}
        for c_, v in (('L0_F7', p0['F7']), ('L0_F30', p0['F30']), ('F3', M.F3.values), ('F4', M.F4.values)):
            ref = P[c_].reindex(M.index).values.astype(float); both = np.isfinite(ref) & np.isfinite(v)
            dif = float(np.max(np.abs(ref[both] - v[both]))) if both.any() else 0.
            if not np.array_equal(np.isfinite(ref), np.isfinite(v)) or dif > 1e-8: raise RuntimeError(f'{c_} differs from out/B1/btc_layer0_flags.csv ({dif})')
            check[c_] = dict(max_abs_diff=dif, n=int(both.sum()))
        check['b1_csv_sha256'] = lib.sha256_file(os.path.join(lib.OUT, 'B1', 'btc_layer0_flags.csv'))
    out = {}
    for ev, H in (('F7', 7), ('F30', 30)):
        y = reg[ev].reindex(A.idx).values.astype(float)
        base = LS.wf_base_rate(A.idx, y, H, key=key)
        M[f'y_{ev}'] = y; M[f'base_{ev}'] = base; M[f'L0_{ev}'] = p0[ev]
        M[f'M0_{ev}'] = expit(logit(p0[ev]) + BETA * (M.F3.values + M.F4.values)); M.loc[~np.isfinite(p0[ev]), f'M0_{ev}'] = np.nan
        M[f'Mstar_{ev}'] = p0[ev]
        for m in ('M0', 'Mstar'):
            p = M[f'{m}_{ev}'].values; ok = np.isfinite(p) & np.isfinite(base)
            st = np.zeros(len(p)); st[ok & (p > 1.25 * base)] = 1; st[ok & (p > 2. * base)] = 2; st[~ok] = np.nan
            M[f'{m}_{ev}_state'] = st
        M[f'win_{ev}'] = crash_windows(reg.reindex(A.idx), ev, H).values
    if synthetic_close is None:
        bs = {k: set(pd.DatetimeIndex(pd.to_datetime(v)).tz_localize('UTC')) for k, v in json.load(open(os.path.join(lib.OUT, 'L', 'registry_borderline.json'))).items()}
    else: bs = {'F7': set(), 'F30': set()}
    for ev in ('F7', 'F30'): M[f'border_{ev}'] = [d in bs.get(ev, set()) for d in M.index]
    return M, dict(check=check, switch=str(sw.date()) if sw is not None else None)

def freeze_models(M, write=True):
    """write M0 and M* (their daily probabilities, base rates and states) and their hashes before any arm runs"""
    os.makedirs(OUTD, exist_ok=True)
    cols = {'M0': ['close', 'F3', 'F4', 'L0_F7', 'L0_F30', 'base_F7', 'base_F30', 'M0_F7', 'M0_F30', 'M0_F7_state', 'M0_F30_state'],
            'Mstar': ['close', 'L0_F7', 'L0_F30', 'base_F7', 'base_F30', 'Mstar_F7', 'Mstar_F30', 'Mstar_F7_state', 'Mstar_F30_state']}
    out = {}
    for m, cc in cols.items():
        nm = 'm0' if m == 'M0' else 'mstar'
        df = M[cc].copy(); df.index = [str(d.date()) for d in df.index]; df.index.name = 'date'
        if not write: out[m] = None; continue
        p = os.path.join(OUTD, f'{nm}_daily.csv'); df.to_csv(p, float_format='%.12g')
        h = lib.sha256_file(p); hp = os.path.join(lib.OUT, f'{nm}.sha256')
        if os.path.exists(hp):
            old = open(hp).read().split()[0]
            if old != h: raise RuntimeError(f'{nm} differs from the frozen hash in {hp}')
        else:
            with open(hp, 'w') as f: f.write(f'{h}  research_V0.11/out/B3/{nm}_daily.csv\n')
        out[m] = h
    return out

def gate_mask(state, rule):
    """bid_mask by engine day: 0 on day d + 1 when the state of day d is paused by the rule (G1: Amber or Red; G2: Red)"""
    s = pd.Series(state).fillna(0.)
    pause = (s >= 1) if rule == 'G1' else (s >= 2)
    return (1. - pause.astype(float)).shift(1).fillna(1.)

def state_summary(M, m, ev, wins):
    out = {}
    for w, (a, b) in wins.items():
        s = M[f'{m}_{ev}_state'][(M.index >= a) & (M.index <= b)]
        out[w] = dict(days=int(len(s)), amber_or_red=float((s >= 1).mean()), red=float((s >= 2).mean()), undefined=int(s.isna().sum()))
    return out

# ===================================================================================================================== sleeve simulators (generalized L.6)
@njit(cache=False)
def cb_sim(sig, allow, tpf, eo, xh, xc, c, i0, i1, T_, tt, fee, delay, capu, minabs, minbtc, stop_k, ssig, sdelay, cd_n, cd_win, cd_pause, dd_lim):
    """the crash-buy of lib_engine.sim_tp (one position at a time; entry at the ask open of the minute after the signal; a limit at
    entry x (1 + tpf) filled when a later minute's high > target x (1 + tt), else the bid close of the T-th minute) with optional:
    allow[t] (gate), capu[t] (idle USD for the minimum order; 0 = no check), a delayed stop (stop_k > 0: trigger at a loss of
    stop_k x ssig[t] on the bid close, sell at the bid close sdelay minutes later if the loss still exceeds it), a loss-streak cooldown
    (cd_n losing trades within cd_win minutes -> no entry for cd_pause minutes) and a drawdown stop (dd_lim > 0: marked equity in budget
    units dd_lim below its peak -> sell and stop). With every option neutral it equals sim_tp. kind: 0 target, 1 time, 2 stop, 3 dd."""
    cap = 1 << 16; E = np.empty(cap, np.int64); X = np.empty(cap, np.int64); R = np.empty(cap); K = np.empty(cap, np.int64); g = 0
    lossx = np.empty(cap, np.int64); nl = 0; pause = -1; cum = 0.; peak = 0.; dead = False; dd_at = -1
    t = i0
    while t < i1:
        if dead: break
        if sig[t] and allow[t] and t >= pause:
            ei = t + 1 + delay; xi = ei + T_ - 1
            if xi >= i1: break
            e = eo[ei]
            if capu[ei] > 0 and capu[ei] < max(minabs, minbtc * e):
                t += 1; continue
            tg = e * (1. + tpf[t]); px = xc[xi]; kind = 1
            thr = stop_k * ssig[t]; pend = -1
            for m in range(ei + 1, ei + T_):
                if np.isfinite(tg) and xh[m] > tg * (1. + tt): xi = m; px = tg; kind = 0; break
                if dd_lim > 0:
                    mk = cum + c[m] / (e * (1. + fee)) - 1.
                    if mk > peak: peak = mk
                    if mk <= peak - dd_lim: xi = m; px = xc[m]; kind = 3; dead = True; dd_at = m; break
                if stop_k > 0 and thr > 0:
                    r_ = xc[m] / e - 1.
                    if pend < 0:
                        if r_ <= -thr: pend = m
                    elif m >= pend + sdelay:
                        if r_ <= -thr: xi = m; px = xc[m]; kind = 2; break
                        pend = -1
            if g == cap:
                cap *= 2; E2 = np.empty(cap, np.int64); X2 = np.empty(cap, np.int64); R2 = np.empty(cap); K2 = np.empty(cap, np.int64); L2 = np.empty(cap, np.int64)
                E2[:g] = E[:g]; X2[:g] = X[:g]; R2[:g] = R[:g]; K2[:g] = K[:g]; L2[:nl] = lossx[:nl]; E = E2; X = X2; R = R2; K = K2; lossx = L2
            rr = px * (1. - fee) / (e * (1. + fee)) - 1.
            E[g] = ei; X[g] = xi; R[g] = rr; K[g] = kind; g += 1
            cum += rr
            if cum > peak: peak = cum
            if dd_lim > 0 and not dead and cum <= peak - dd_lim: dead = True; dd_at = xi
            if cd_n > 0 and rr < 0:
                lossx[nl] = xi; nl += 1; k = 0
                for j in range(nl):
                    if lossx[j] > xi - cd_win: k += 1
                if k >= cd_n: pause = xi + cd_pause
            t = xi + 1; continue
        t += 1
    return E[:g], X[:g], R[:g], K[:g], dd_at

@njit(cache=False)
def ld_sim(mode, alpha, g, K, tmax, c, eo, xl, xh, xc, day, i0, i1, tt, fee, capu, minabs, minbtc, allow, maxheld, stop_k, ssig, sdelay, cd_n, cd_win, cd_pause, dd_lim):
    """the long-only ladder of lib_engine.sim_ladder (lots of 1/K of the starting capital 1.0 resting at A (1 - i g); a filled lot sells at
    fill x (1 + g)) with optional: allow[t] (no new lot when False), capu[t] (idle USD: a lot needs spend x capu >= the minimum), maxheld
    (inventory cap), a delayed stop per lot (as cb_sim), a loss-streak cooldown and a drawdown stop (marked equity dd_lim below its peak ->
    sell all, no more buys). With every option neutral it equals sim_ladder. Trade kinds: 0 target, 1 time, 2 stop, 3 dd."""
    d0 = day[i0]; nd = day[i1 - 1] - d0 + 1; EQ = np.full(nd, np.nan); EXP = np.zeros(nd); CNT = np.zeros(nd)
    held = np.zeros(K, np.bool_); fpx = np.zeros(K); ft = np.zeros(K, np.int64); q = np.zeros(K); thr = np.zeros(K); pend = np.full(K, -1, np.int64)
    cash = 1.; lot = 1. / K; A = c[i0]; buys = 0; n_tp = 0; n_to = 0; n_st = 0
    cap = 1 << 14; TE = np.empty(cap, np.int64); TX = np.empty(cap, np.int64); TR = np.empty(cap); TK = np.empty(cap, np.int64); nt = 0
    lossx = np.empty(cap, np.int64); nl = 0; pause = -1; peak = 1.; dead = False; dd_at = -1; skipped = 0
    for t in range(i0 + 1, i1):
        sold = np.zeros(K, np.bool_)
        if not dead:
            for i in range(K):
                if held[i] and ft[i] < t:
                    tg = fpx[i] * (1. + g); px = -1.; kd = -1
                    if xh[t] > tg * (1. + tt): px = tg; kd = 0
                    elif tmax > 0 and t - ft[i] >= tmax: px = xc[t]; kd = 1
                    elif stop_k > 0 and thr[i] > 0:
                        r_ = xc[t] / fpx[i] - 1.
                        if pend[i] < 0:
                            if r_ <= -thr[i]: pend[i] = t
                        elif t >= pend[i] + sdelay:
                            if r_ <= -thr[i]: px = xc[t]; kd = 2
                            else: pend[i] = -1
                    if kd >= 0:
                        cash += q[i] * px * (1. - fee); held[i] = False; sold[i] = True; pend[i] = -1
                        rr = px * (1. - fee) / (fpx[i] * (1. + fee)) - 1.
                        if kd == 0: n_tp += 1
                        elif kd == 1: n_to += 1
                        else: n_st += 1
                        if nt == cap:
                            cap *= 2; a1 = np.empty(cap, np.int64); a2 = np.empty(cap, np.int64); a3 = np.empty(cap); a4 = np.empty(cap, np.int64); a5 = np.empty(cap, np.int64)
                            a1[:nt] = TE[:nt]; a2[:nt] = TX[:nt]; a3[:nt] = TR[:nt]; a4[:nt] = TK[:nt]; a5[:nl] = lossx[:nl]; TE = a1; TX = a2; TR = a3; TK = a4; lossx = a5
                        TE[nt] = ft[i]; TX[nt] = t; TR[nt] = rr; TK[nt] = kd; nt += 1
                        if cd_n > 0 and rr < 0:
                            lossx[nl] = t; nl += 1; k = 0
                            for j in range(nl):
                                if lossx[j] > t - cd_win: k += 1
                            if k >= cd_n: pause = t + cd_pause
            if dd_lim > 0:
                inv0 = 0.
                for i in range(K):
                    if held[i]: inv0 += q[i]
                eqm = cash + inv0 * c[t]
                if eqm > peak: peak = eqm
                if eqm <= peak - dd_lim:
                    for i in range(K):
                        if held[i]:
                            cash += q[i] * xc[t] * (1. - fee); rr = xc[t] * (1. - fee) / (fpx[i] * (1. + fee)) - 1.
                            if nt == cap:
                                cap *= 2; a1 = np.empty(cap, np.int64); a2 = np.empty(cap, np.int64); a3 = np.empty(cap); a4 = np.empty(cap, np.int64); a5 = np.empty(cap, np.int64)
                                a1[:nt] = TE[:nt]; a2[:nt] = TX[:nt]; a3[:nt] = TR[:nt]; a4[:nt] = TK[:nt]; a5[:nl] = lossx[:nl]; TE = a1; TX = a2; TR = a3; TK = a4; lossx = a5
                            TE[nt] = ft[i]; TX[nt] = t; TR[nt] = rr; TK[nt] = 3; nt += 1; held[i] = False; sold[i] = True
                    dead = True; dd_at = t
            if not dead and allow[t] and t >= pause:
                nh = 0
                for i in range(K):
                    if held[i]: nh += 1
                for i in range(K):
                    if not held[i] and not sold[i]:
                        L = A * (1. - (i + 1) * g); px = -1.
                        if eo[t] < L: px = eo[t]
                        elif xl[t] < L * (1. - tt): px = L
                        spend = min(lot, cash)
                        if px > 0 and spend > 1e-9:
                            if nh >= maxheld: continue
                            if capu[t] > 0 and spend * capu[t] < max(minabs, minbtc * px):
                                skipped += 1; continue
                            held[i] = True; fpx[i] = px; ft[i] = t; q[i] = spend / (px * (1. + fee)); cash -= spend; buys += 1; nh += 1
                            thr[i] = stop_k * ssig[t]; pend[i] = -1
        inv = 0.
        for i in range(K):
            if held[i]: inv += q[i]
        if mode == 0: A = A + alpha * (c[t] - A)
        else:
            if inv == 0.: A = c[t]
        k = day[t] - d0; eq = cash + inv * c[t]; EQ[k] = eq; EXP[k] += inv * c[t] / eq; CNT[k] += 1.
    for k in range(nd):
        if CNT[k] > 0: EXP[k] /= CNT[k]
    return EQ, EXP, buys, n_tp, n_to, n_st, TE[:nt], TX[:nt], TR[:nt], TK[:nt], dd_at, skipped

class Minutes:
    """minute arrays (as lib_engine.MinuteData) from Bitstamp (lib.minutes) or Binance BTCUSDT (lib.binance_minutes)"""
    def __init__(self, venue='bitstamp', day0=None, day1=None, arrays=None):
        if arrays is not None:
            em, o, h, l, c = arrays
        elif venue == 'bitstamp':
            M = lib.minutes(day0, day1, frame=False); em, o, h, l, c = M['em'], M['o'], M['h'], M['l'], M['c']
        else:
            f = lib.binance_minutes(day0, day1); f = f[~f.index.duplicated(keep='last')].sort_index()
            em = ((f.index - pd.Timestamp('1970-01-01', tz='UTC')) // pd.Timedelta(minutes=1)).values.astype(np.int64)   # unit-safe (pandas 3 indexes are not ns)
            o, h, l, c = f.open.values, f.high.values, f.low.values, f.close.values
        self.venue = venue
        self.em = np.ascontiguousarray(np.asarray(em, np.int64)); self.o = np.ascontiguousarray(np.asarray(o, np.float64)); self.h = np.ascontiguousarray(np.asarray(h, np.float64))
        self.l = np.ascontiguousarray(np.asarray(l, np.float64)); self.c = np.ascontiguousarray(np.asarray(c, np.float64)); self.day = self.em // 1440
        r = np.r_[0., np.diff(np.log(self.c))]; self.sig1 = LE.roll_std(r, 1440)
        last = np.r_[self.day[1:] != self.day[:-1], True]; self.dday = self.day[last]; self.dclose = self.c[last]
        self._ud, self._inv = np.unique(self.day, return_inverse=True)
    def idx(self, ts):
        t = pd.Timestamp(ts); t = t.tz_localize('UTC') if t.tzinfo is None else t.tz_convert('UTC')
        return int(np.searchsorted(self.em, int(t.value // 60_000_000_000)))
    def exe(self, half=LE.HALF, tt=LE.TT):
        return dict(eo=np.ascontiguousarray(self.o * (1 + half)), xh=self.h, xl=self.l, xc=np.ascontiguousarray(self.c * (1 - half)), tt=tt)
    def per_minute(self, daily, fill):
        """a daily Series (UTC dates) -> per-minute array by the minute's UTC day"""
        if daily is None: return None
        ud, inv = self._ud, self._inv
        v = pd.Series(daily).reindex(pd.to_datetime(ud * 86400, unit='s', utc=True)).values.astype(float)
        v = np.where(np.isfinite(v), v, fill)
        return np.ascontiguousarray(v[inv])
    def btc_daily_returns(self):
        s = pd.Series(self.dclose, index=pd.to_datetime(self.dday * 86400, unit='s', utc=True)); return s.pct_change()

def _sleeve_cb_raw(D, i0, i1, fee=0., allow_day=None, capu_day=None, minabs=LE.MIN_USD, minbtc=LE.MIN_BTC, stop_k=0., ssig_day=None, cooldown=False, dd=0.):
    """crash-buy sleeve: daily P&L (fraction of the sleeve, trade returns on their exit day), exposure, trades"""
    X = D.exe(); rule = LE.CRASHBUY; N = rule['N']; c = D.c
    rN = np.full(len(c), np.nan); rN[N:] = c[N:] / c[:-N] - 1
    with np.errstate(invalid='ignore'):
        sig = np.ascontiguousarray((rN <= -rule['x']) & np.isfinite(D.sig1))
    tpf = np.full(len(c), rule['y'])
    allow = np.ones(len(c), np.bool_) if allow_day is None else np.ascontiguousarray(D.per_minute(allow_day, 0.) > .5)
    capu = np.zeros(len(c)) if capu_day is None else D.per_minute(capu_day, 0.)
    ssig = np.zeros(len(c)) if ssig_day is None else D.per_minute(ssig_day, np.nan)
    E, Xx, R, K, dd_at = cb_sim(sig, allow, tpf, X['eo'], X['xh'], X['xc'], c, i0, i1, rule['T'], X['tt'], fee, 0, capu, float(minabs), float(minbtc),
                                float(stop_k), ssig, 60, 3 if cooldown else 0, 7 * 1440, 72 * 60, float(dd))
    days = np.arange(D.day[i0], D.day[i1 - 1] + 1); d0 = days[0]; nd = len(days)
    pnl = np.bincount(D.day[Xx] - d0, weights=R, minlength=nd)[:nd] if len(R) else np.zeros(nd)
    inm = np.zeros(i1 - i0 + 1)
    if len(E): np.add.at(inm, E - i0, 1.); np.add.at(inm, Xx - i0 + 1, -1.)
    inm = np.cumsum(inm)[:-1]; dd_ = D.day[i0:i1] - d0
    exp = np.bincount(dd_, weights=inm, minlength=nd)[:nd] / np.maximum(1, np.bincount(dd_, minlength=nd)[:nd])
    di = pd.to_datetime(days * 86400, unit='s', utc=True)
    tr = pd.DataFrame(dict(entry=E, exit=Xx, ret=R, kind=K)); tr['exit_day'] = pd.to_datetime(D.day[Xx] * 86400, unit='s', utc=True) if len(Xx) else pd.DatetimeIndex([], tz='UTC')
    return dict(r=pd.Series(pnl, index=di), exposure=pd.Series(exp, index=di), trades=tr, dd_at=int(dd_at), entries=int(len(E)))

def _sleeve_ld_raw(D, i0, i1, fee=0., allow_day=None, capu_day=None, minabs=LE.MIN_USD, minbtc=LE.MIN_BTC, maxheld=5, stop_k=0., ssig_day=None, cooldown=False, dd=0.):
    """no-stop ladder sleeve (EMA-1440, g 2%, K 5): daily equity return, equity, exposure, trades (closed lots)"""
    X = D.exe(); rule = LE.LADDER; alpha = 2. / (int(rule['anchor'][3:]) + 1)
    allow = np.ones(len(D.c), np.bool_) if allow_day is None else np.ascontiguousarray(D.per_minute(allow_day, 0.) > .5)
    capu = np.zeros(len(D.c)) if capu_day is None else D.per_minute(capu_day, 0.)
    ssig = np.zeros(len(D.c)) if ssig_day is None else D.per_minute(ssig_day, np.nan)
    EQ, EXP, buys, ntp, nto, nst, TE, TX, TR, TK, dd_at, skipped = ld_sim(0, alpha, rule['g'], rule['K'], rule['tmax'], D.c, X['eo'], X['xl'], X['xh'], X['xc'], D.day, i0, i1, X['tt'], fee,
                                                                     capu, float(minabs), float(minbtc), allow, int(maxheld), float(stop_k), ssig, 60, 3 if cooldown else 0, 7 * 1440, 72 * 60, float(dd))
    EQ = pd.Series(EQ).ffill().fillna(1.).values
    days = np.arange(D.day[i0], D.day[i1 - 1] + 1); di = pd.to_datetime(days * 86400, unit='s', utc=True)
    r = EQ / np.r_[1., EQ[:-1]] - 1
    tr = pd.DataFrame(dict(entry=TE, exit=TX, ret=TR, kind=TK)); tr = tr.sort_values('exit', kind='mergesort').reset_index(drop=True)
    return dict(r=pd.Series(r, index=di), equity=pd.Series(EQ, index=di), exposure=pd.Series(EXP, index=di), trades=tr, buys=int(buys), tp=int(ntp), timeouts=int(nto), stops=int(nst),
                dd_at=int(dd_at), skipped_min=int(skipped), entries=int(buys))

sleeve_cb = lib.guarded(_sleeve_cb_raw)
sleeve_ld = lib.guarded(_sleeve_ld_raw)

def runs_test(ret):
    """Wald-Wolfowitz runs test on the win (ret >= 0) / loss sequence; one-sided p of too few runs (clustering); lag-1 autocorrelation"""
    x = (np.asarray(ret, float) < 0).astype(int); n = len(x); n2 = int(x.sum()); n1 = n - n2
    if n < 2 or n1 == 0 or n2 == 0: return dict(n=n, losses=n2, wins=n1, runs=None, z=None, p_one=1., p_two=1., ac1=None, note='no loss or no win: clustering cannot be shown')
    runs = int(1 + np.sum(x[1:] != x[:-1])); mu = 2. * n1 * n2 / n + 1; var = 2. * n1 * n2 * (2. * n1 * n2 - n) / (n * n * (n - 1.))
    z = (runs - mu) / math.sqrt(var) if var > 0 else 0.
    ac = float(np.corrcoef(x[1:], x[:-1])[0, 1]) if n > 2 and x[1:].std() > 0 and x[:-1].std() > 0 else None
    return dict(n=n, losses=n2, wins=n1, runs=runs, expected=mu, z=z, p_one=float(sst.norm.cdf(z)), p_two=float(2 * sst.norm.cdf(-abs(z))), ac1=ac)

# ===================================================================================================================== statistics per cell
def wcut(s, w):
    a, b = w; return s[(s.index >= a) & (s.index <= b)]

def dser(ra, rb): return np.minimum(rb, 0) ** 2 - np.minimum(ra, 0) ** 2

def mets(r):
    r = np.asarray(r, float); return dict(cagr=LS.cagr(r) * 100, maxdd=LS.maxdd(r) * 100, cvar5=LS.cvar(r) * 100, calmar=LS.calmar(r), mean=float(r.mean()), sd=float(r.std(ddof=1)), n=int(len(r)))

def compare(ra, rb, key, seed, boot=True):
    """an arm's daily return (or P&L) series against its benchmark's on the same days: metrics, paired-bootstrap Delta-CVaR, d_t"""
    j = pd.concat([ra.rename('a'), rb.rename('b')], axis=1).dropna(); a = j.a.values; b = j.b.values
    o = dict(a=mets(a), b=mets(b), n=int(len(a)), first=str(j.index[0].date()) if len(j) else None, last=str(j.index[-1].date()) if len(j) else None)
    if boot and len(a) > 30:
        pb = LS.paired_boot(a, b, 'cvar', B=B_BOOT, seed=seed, key=key)
        o['dcvar'] = dict(est=pb['est'], se=pb['se'], t=pb['t'], p=pb['p'], ci95=pb['ci95'], block=pb['block'])
    d = dser(a, b); o['d_mean'] = float(d.mean())
    if len(d) > 30 and np.std(d) > 0:
        fb = LS.fixedb_t(d, key=key); o['d_t'] = fb['t']; o['d_p'] = fb['p_one']; o['d_nw'] = LS.newey_west(d, 10, key=key)['t']
    else: o['d_t'] = None; o['d_p'] = 1.; o['d_nw'] = None
    o['_d'] = pd.Series(d, index=j.index); o['_ra'] = j.a; o['_rb'] = j.b
    return o

def ni_bound(ra, rb, key):
    """one-sided 95% fixed-b HAC lower bound of mean(ra - rb) and the 10% margin of |mean(rb)|"""
    j = pd.concat([ra.rename('a'), rb.rename('b')], axis=1).dropna(); x = (j.a - j.b).values
    if len(x) < 30 or np.std(x) == 0: return dict(mean=float(x.mean()) if len(x) else 0., lb=float(x.mean()) if len(x) else 0., margin=-.1 * abs(float(j.b.mean())) if len(j) else 0., ok=True, se=0.)
    fb = LS.fixedb_t(x, key=key); lb = fb['mean'] - fb['cv95'] * fb['se']; mg = -.1 * abs(float(j.b.mean()))
    return dict(mean=fb['mean'], se=fb['se'], cv95=fb['cv95'], lb=lb, margin=mg, ok=bool(lb >= mg))

def s3_kill(c3):
    """2.3 S3 kill on Delta-CVaR: same sign as the S1/S2 effect (> 0) survives; 'contradicted' if opposite by more than 1 SE"""
    if c3 is None or 'dcvar' not in c3: return dict(applicable=False, note='S3 kill not applicable (no S3 sample)')
    e = c3['dcvar']['est']; se = c3['dcvar']['se']
    return dict(applicable=True, est=e, se=se, killed=bool(e <= 0), contradicted=bool(e < 0 and se > 0 and -e > se))

# ===================================================================================================================== data providers (real / synthetic)
class Real:
    synthetic = False
    def __init__(self):
        self.I = LE.inputs()['I']; self.close = lib.daily_close('engine')
    def engine(self, key, ex, cap, start, X=None, **kw):
        r = LE.run(ex, X=X, capital=cap, start=start, key=key, **kw)
        v = LE.daily_value(r); d = r['days']; d = d[d.index <= lib.LAST_FULL]
        L = r['L']; L = L[L.time <= lib.LAST_FULL + pd.Timedelta(days=1)]
        return dict(value=v, ret=v.pct_change().dropna(), days=d, orders=int(len(L)), orders_core=int((L.track == 'CORE').sum()), orders_bid=int((L.track == 'BID').sum()))
    def minutes(self, venue):
        if venue == 'bitstamp': return Minutes('bitstamp', '2013-12-30', '2026-12-09')
        return Minutes('binance', '2017-08-10', '2026-12-01')
    def sigma_hat(self, key):
        s, sw = lib.sigma_hat(self.close, key=key); return s

class Synthetic:
    """development only (2.13): synthetic minutes and synthetic engine paths; prints only synthetic numbers"""
    synthetic = True
    def __init__(self, seed=7):
        self.seed = seed; self.rng = np.random.default_rng(seed)
        self.I = LE.inputs()['I']
        rc = lib.daily_close('engine'); r = np.log(rc).diff().dropna()
        z = lib.synthetic(r.values, n=len(r), seed=seed, mean_block=20)
        self.close = pd.Series(np.exp(np.r_[np.log(rc.iloc[0]), np.log(rc.iloc[0]) + np.cumsum(z)]), index=rc.index)
        b = LE.bench('V7ns', 85., 'cex0'); self.vb = LE.daily_value(b).pct_change().dropna(); self.days_ref = b['days'][b['days'].index <= lib.LAST_FULL]
    def engine(self, key, ex, cap, start, X=None, **kw):
        lib.register().require(key)
        h = abs(hash((ex, cap, start, str(sorted((X or {}).keys())), str(sorted(kw.items()))))) % (2 ** 31)
        base = lib.synthetic(self.vb.values, n=len(self.vb), seed=self.seed, mean_block=20)
        eps = lib.synthetic(self.vb.values * .3, n=len(self.vb), seed=h, mean_block=20)
        r = pd.Series(base + (eps if (X or kw.get('share') == 0.) else 0.) - (.0025 if ex == 'cex25' else 0.) / 365, index=self.vb.index)
        r = r[r.index >= T(start)]; v = cap * (1 + r).cumprod()
        d = self.days_ref.reindex(v.index).copy(); d['value'] = v.values
        return dict(value=v, ret=r, days=d, orders=int(1000 + h % 50), orders_core=500, orders_bid=500)
    def minutes(self, venue):
        a, b = ('2013-12-30', '2026-12-09') if venue == 'bitstamp' else ('2017-08-10', '2026-12-01')
        em = np.arange(int(T(a).value // 60_000_000_000), int(T(b).value // 60_000_000_000), dtype=np.int64)
        base = np.log(lib.minutes('2024-01-01', '2024-03-01', frame=False)['c'].astype(float)); r0 = np.diff(base); r0 = r0[np.isfinite(r0)]
        z = lib.synthetic(r0 * 1.6, n=len(em) - 1, seed=self.seed + (0 if venue == 'bitstamp' else 1), mean_block=30)
        c = 500. * np.exp(np.r_[0., np.cumsum(z)]); o = np.r_[c[0], c[:-1]]
        w = np.abs(self.rng.standard_normal(len(c))) * 4e-4; h = np.maximum(o, c) * (1 + w); l = np.minimum(o, c) * (1 - w)
        return Minutes(venue, arrays=(em, o, h, l, c))
    def sigma_hat(self, key): return lib.ewma_sigma(self.close)

# ===================================================================================================================== B3.1
def run_b31(P, M, K):
    log('B3.1: Amber/Red gate on range-bid buys')
    seed = SEEDS['B3.1']; out = dict(configs={}, arms={}); runs = {}
    for cap in CAPS:
        for ex in ('cex0', 'cex10', 'cex25'):
            runs[('V7ns', cap, ex)] = P.engine(K['B3.1-rangebid-report'], ex, cap, '2014-01-01', **LE.v7ns_kw())
            runs[('v7z', cap, ex)] = P.engine(K['B3.1-rangebid-report'], ex, cap, '2014-01-01', share=0., **LE.v7ns_kw())
            if not P.synthetic:
                for nm in ('V7ns', 'v7z'):
                    bv = LE.daily_value(LE.bench(nm, cap, ex)); dv = runs[(nm, cap, ex)]['value']
                    if float((dv / bv.reindex(dv.index) - 1).abs().max()) > 1e-9: raise RuntimeError(f'{nm} {cap} {ex} differs from the L.5 benchmark')
    masks = {}
    for g in ('G1', 'G2'):
        for m in ('M0', 'Mstar'):
            arm = f'B3.1-{g}-{m}'; mk = gate_mask(M[f'{m}_F7_state'], g); masks[arm] = mk
            for cap in CAPS:
                for ex in ('cex0', 'cex25'):
                    runs[(arm, cap, ex)] = P.engine(K[arm], ex, cap, '2014-01-01', X=dict(bid_mask=mk.reindex(P.I['idx']).fillna(1.)), **LE.v7ns_kw())
    out['mask_share_paused'] = {a: {w: float(1 - wcut(mk, W3[w]).mean()) for w in W3} for a, mk in masks.items()}
    win7 = M['win_F7']
    # cells: arm vs V7ns (bootstrap), vs v7z (points), per window
    for g in ('G1', 'G2'):
        for m in ('M0', 'Mstar'):
            arm = f'B3.1-{g}-{m}'; key = K[arm]; A = {}
            for cap in CAPS:
                for ex in ('cex0', 'cex25'):
                    ra = runs[(arm, cap, ex)]['ret']; rn = runs[('V7ns', cap, ex)]['ret']; rz = runs[('v7z', cap, ex)]['ret']; cell = {}
                    for w, ww in W3.items():
                        c = compare(wcut(ra, ww), wcut(rn, ww), key, seed)
                        z = mets(wcut(rz, ww).reindex(wcut(ra, ww).index).dropna().values)
                        c['v7z'] = z
                        la = np.log1p(wcut(ra, ww)); lz = np.log1p(wcut(rz, ww)); ln = np.log1p(wcut(rn, ww)); wd = win7.reindex(la.index).fillna(False).values.astype(bool)
                        c['crash_window'] = dict(days=int(wd.sum()), arm_minus_v7z=float((la - lz).values[wd].sum()), v7ns_minus_v7z=float((ln - lz).values[wd].sum()))
                        cond = dict(cvar_better=bool(c['dcvar']['est'] > 0), cvar_p=bool(c['dcvar']['p'] < .05), cvar_t=bool(c['dcvar']['t'] >= 3.8),
                                    maxdd_better=bool(c['a']['maxdd'] > c['b']['maxdd']), cagr_ni=bool(c['a']['cagr'] >= c['b']['cagr'] - 1.),
                                    cagr_ge_v7z=bool(c['a']['cagr'] >= z['cagr']),
                                    risk_vs_v7z=bool((c['a']['maxdd'] >= z['maxdd'] and c['a']['cvar5'] >= z['cvar5']) or (np.isfinite(c['a']['calmar']) and np.isfinite(z['calmar']) and c['a']['calmar'] > z['calmar'])))
                        c['cond'] = cond; c['own_ok'] = all(cond.values()); cell[w] = c
                    A[(cap, ex)] = cell
                    A[(cap, ex)]['orders'] = dict(arm=runs[(arm, cap, ex)]['orders'], v7ns=runs[('V7ns', cap, ex)]['orders'], arm_bid=runs[(arm, cap, ex)]['orders_bid'], v7ns_bid=runs[('V7ns', cap, ex)]['orders_bid'])
            out['arms'][arm] = A
    # range-bid report: V7ns (on) vs v7z (off)
    rep = {}
    for cap in CAPS:
        for ex in ('cex0', 'cex10', 'cex25'):
            rn = runs[('V7ns', cap, ex)]['ret']; rz = runs[('v7z', cap, ex)]['ret']
            rep[f'{int(cap)}|{ex}'] = {w: compare(wcut(rn, ww), wcut(rz, ww), K['B3.1-rangebid-report'], seed) for w, ww in W3.items()}
    out['rangebid'] = rep
    out['_runs'] = runs; out['_masks'] = masks
    return out

# ===================================================================================================================== B3.2
def run_b32(P, M, K):
    log('B3.2: core partial cut on Red')
    seed = SEEDS['B3.2']; out = dict(arms={})
    red = (M['M0_F30_state'] >= 2).astype(float); red[M['M0_F30_state'].isna()] = 0.
    mult = pd.Series(np.where(red.values > 0, .5, 1.), index=M.index)
    runs = {}
    for ex in ('cex0', 'cex25'):
        runs[('V7ns', ex)] = P.engine(K['B3.2-M0'], ex, 85., '2018-01-01', **LE.v7ns_kw())
        runs[('v7z', ex)] = P.engine(K['B3.2-M0'], ex, 85., '2018-01-01', share=0., **LE.v7ns_kw())
        runs[('M0', ex)] = P.engine(K['B3.2-M0'], ex, 85., '2018-01-01', X=dict(f=LE.scale_fn(mult.reindex(P.I['idx']).fillna(1.), mode='down')), **LE.v7ns_kw())
    win30 = M['win_F30'].astype(bool); nxt = win30.shift(-1).fillna(False).astype(bool)
    prec = {}
    for w, (a, b) in W32.items():
        o = M.index[(M.index >= a) & (M.index <= b - pd.Timedelta(days=30))]
        rr = red.reindex(o) > 0; n = int(rr.sum())
        pr = float(nxt.reindex(o)[rr].mean()) if n else None
        ev = float(M['y_F30'].reindex(o)[rr].mean()) if n else None
        bmask = M['border_F30'].reindex(o)[rr]
        yb = M['y_F30'].reindex(o)[rr].copy(); yb[bmask.values] = 1 - yb[bmask.values]
        lng = (runs[('V7ns', 'cex0')]['days'].target.reindex(o + pd.Timedelta(days=1)).fillna(0.).values > 0)
        prl = float(nxt.reindex(o)[rr.values & lng].mean()) if (rr.values & lng).any() else None
        prec[w] = dict(red_origins=n, share_red=float(rr.mean()) if len(rr) else None, precision_window_days=pr, share_F30_event=ev, precision_when_long=prl, red_when_long=int((rr.values & lng).sum()),
                       borderline_red_origins=int(bmask.sum()), share_F30_event_borderline_flipped=float(yb.mean()) if n else None, origins=int(len(o)), last_origin=str(o[-1].date()) if len(o) else None)
    out['precision'] = prec
    A = {}
    for ex in ('cex0', 'cex25'):
        ra = runs[('M0', ex)]['ret']; rn = runs[('V7ns', ex)]['ret']; rz = runs[('v7z', ex)]['ret']; cell = {}
        for w, ww in W32.items():
            c = compare(wcut(ra, ww), wcut(rn, ww), K['B3.2-M0'], seed)
            cz = compare(wcut(ra, ww), wcut(rz, ww), K['B3.2-M0'], seed + 1)
            c['vs_v7z'] = {k_: v_ for k_, v_ in cz.items() if not k_.startswith('_')}
            p_ok = prec[w]['precision_window_days'] is not None and prec[w]['precision_window_days'] >= .48
            cond = dict(precision=bool(p_ok), cvar_better=bool(c['dcvar']['est'] > 0), cvar_p=bool(c['dcvar']['p'] < .05), cvar_t=bool(c['dcvar']['t'] >= 3.8),
                        maxdd_better=bool(c['a']['maxdd'] > c['b']['maxdd']), cagr_ni=bool(c['a']['cagr'] >= c['b']['cagr'] - 1.))
            c['cond'] = cond; c['own_ok'] = all(cond.values())
            c['equiv_remove_rangebid'] = not bool(cz['dcvar']['est'] > 0 and cz['a']['cagr'] >= cz['b']['cagr'] - 1.)
            cell[w] = c
        cell['orders'] = dict(arm=runs[('M0', ex)]['orders'], v7ns=runs[('V7ns', ex)]['orders'])
        A[ex] = cell
    out['arms']['B3.2-M0'] = A
    out['arms']['B3.2-Mstar'] = dict(status='not run: no crash input passed (B3.2 Runs; M* = Layer 0 differs from M0 but contains no layer or flag that passed in B1-B2)')
    out['_runs'] = runs
    return out

# ===================================================================================================================== B3.3
def run_b33(P, M, K, D, runs31):
    log('B3.3: buy the dip only in an uptrend')
    seed = SEEDS['B3.3']; out = dict(arms={}, cells={})
    v7 = runs31[('V7ns', 85., 'cex0')]['days']
    gA = (v7.target > 0).astype(float)                                   # V7ns long on day d (target decided at the day's first bar)
    cl = P.close; sma = cl.rolling(200, min_periods=200).mean(); gB = (cl > sma).astype(float).where(sma.notna(), 0.).shift(1).fillna(0.)
    gates = {'none': None, 'A': gA, 'B': gB}
    out['gate_open_share'] = {g: {w: float(wcut(v, W3[w]).mean()) for w in W3} for g, v in (('A', gA), ('B', gB))}
    i0, i1 = D.idx('2014-01-01'), D.idx('2026-12-09')
    rbtc = D.btc_daily_returns()
    sims = {}
    for cap in CAPS:
        mn = LE.min_rule_X(cap); minbtc = mn['minbtc']
        for fk, fee in FEES.items():
            core = runs31[('V7ns', cap, CORE_EX[fee])]; cash_prev = core['days'].cash.shift(1)
            for sl in ('crashbuy', 'ladder'):
                for g, gd in gates.items():
                    key = K[f'B3.3-{sl}-{g}'] if g != 'none' else K[f'B3.3-{sl}-A']
                    f = sleeve_cb if sl == 'crashbuy' else sleeve_ld
                    sims[(cap, fk, sl, g)] = f(D, i0, i1, fee=fee, allow_day=gd, capu_day=cash_prev, minabs=LE.MIN_USD, minbtc=minbtc, key=key)
    for sl in ('crashbuy', 'ladder'):
        for g in ('A', 'B'):
            arm = f'B3.3-{sl}-{g}'; key = K[arm]; A = {}
            for cap in CAPS:
                for fk, fee in FEES.items():
                    core = runs31[('V7ns', cap, CORE_EX[fee])]; rc = core['ret']; w_ = (core['days'].cash / core['days'].value).shift(1)
                    su = sims[(cap, fk, sl, 'none')]; sg = sims[(cap, fk, sl, g)]
                    acct = {}
                    for nm, s in (('u', su), ('g', sg)):
                        rs = s['r'].reindex(rc.index).fillna(0.); acct[nm] = (rc + w_.reindex(rc.index).fillna(0.) * rs).dropna()
                    cell = {}
                    for w, ww in W3.items():
                        c = compare(wcut(acct['g'], ww), wcut(acct['u'], ww), key, seed)
                        sl_ = {}
                        for nm, s in (('u', su), ('g', sg)):
                            r_ = wcut(s['r'], ww); e_ = float(wcut(s['exposure'], ww).mean()); rb_ = rbtc.reindex(r_.index).fillna(0.)
                            ex_ = (r_ - e_ * rb_).values
                            fb = LS.fixedb_t(ex_, key=key) if np.std(ex_) > 0 else dict(t=0., mean=0.)
                            nw = LS.newey_west(ex_, 10, key=key)['t'] if np.std(ex_) > 0 else 0.
                            sl_[nm] = dict(excess_pct_yr=float(ex_.mean() * 365 * 100), excess_t=float(fb['t']), excess_nw=float(nw), exposure=e_, mean_pnl=float(r_.mean()),
                                           maxdd=float(LS.maxdd(r_.values) * 100), cvar5=float(LS.cvar(r_.values) * 100), days=int(len(r_)))
                        hold = wcut(rbtc.dropna(), ww)
                        sl_['hold'] = dict(cagr=float(LS.cagr(hold.values) * 100), maxdd=float(LS.maxdd(hold.values) * 100))
                        c['sleeve'] = sl_
                        cond = dict(excess_ge=bool(sl_['g']['excess_pct_yr'] >= sl_['u']['excess_pct_yr']), maxdd_30=bool(abs(sl_['g']['maxdd']) <= .7 * abs(sl_['u']['maxdd'])),
                                    excess_t_ge=bool(sl_['g']['excess_t'] >= sl_['u']['excess_t']), cvar_better=bool(c['dcvar']['est'] > 0), cvar_p=bool(c['dcvar']['p'] < .05), cvar_t=bool(c['dcvar']['t'] >= 3.8))
                        c['cond'] = cond; c['own_ok'] = all(cond.values()); cell[w] = c
                    cell['entries'] = dict(gated=sg['entries'], ungated=su['entries'])
                    A[(cap, fk)] = cell
            out['arms'][arm] = A
    out['entries'] = {f'{int(k[0])}|{k[1]}|{k[2]}|{k[3]}': v['entries'] for k, v in sims.items()}
    out['_sims'] = sims
    return out

# ===================================================================================================================== B3.4
def run_b34(P, K, venues, ssig):
    log('B3.4: sleeve risk controls')
    seed = SEEDS['B3.4']; out = dict(venues={}, runs_test={})
    for vn, D in venues.items():
        WW = W3 if vn == 'bitstamp' else WBIN; res = {}
        for w, (a, b) in WW.items():
            i0 = D.idx(a); i1 = D.idx(b + pd.Timedelta(days=1))
            if i1 - i0 < 1440 * 30: continue
            for fk, fee in FEES.items():
                for sl in ('crashbuy', 'ladder'):
                    f = sleeve_cb if sl == 'crashbuy' else sleeve_ld; base = dict(fee=fee, minabs=0., minbtc=0.)
                    kb = K['B3.4-delayed_stop']
                    res[(w, fk, sl, 'nostop')] = f(D, i0, i1, key=kb, **base)
                    if sl == 'ladder': res[(w, fk, sl, 'invcap')] = f(D, i0, i1, maxheld=3, key=kb, **base)
                    res[(w, fk, sl, 'delayed_stop')] = f(D, i0, i1, stop_k=2., ssig_day=ssig, key=K['B3.4-delayed_stop'], **base)
                    res[(w, fk, sl, 'dd_stop')] = f(D, i0, i1, dd=.05, key=K['B3.4-dd_stop'], **base)
        # runs test per sleeve x fee on the no-stop trades of S1 + S2 (pre-S3)
        rt = {}
        for fk in FEES:
            for sl in ('crashbuy', 'ladder'):
                trs = [res[(w, fk, sl, 'nostop')]['trades'].ret.values for w in ('S1', 'S2') if (w, fk, sl, 'nostop') in res]
                rt[(fk, sl)] = runs_test(np.concatenate(trs) if trs else np.array([]))
                rt[(fk, sl)]['by_window'] = {w: runs_test(res[(w, fk, sl, 'nostop')]['trades'].ret.values) for w in WW if (w, fk, sl, 'nostop') in res}
        out['runs_test'][vn] = {f'{k[0]}|{k[1]}': v for k, v in rt.items()}
        for (fk, sl), r_ in rt.items():
            if r_['p_one'] < .10:
                for w, (a, b) in WW.items():
                    if (w, fk, sl, 'nostop') not in res: continue
                    i0 = D.idx(a); i1 = D.idx(b + pd.Timedelta(days=1)); f = sleeve_cb if sl == 'crashbuy' else sleeve_ld
                    res[(w, fk, sl, 'cooldown')] = f(D, i0, i1, fee=FEES[fk], minabs=0., minbtc=0., cooldown=True, key=K['B3.4-cooldown'])
        cells = {}
        for (w, fk, sl, arm), r_ in res.items():
            if arm == 'nostop': continue
            ns = res[(w, fk, sl, 'nostop')]; key = K['B3.4-' + arm] if arm != 'invcap' else K['B3.4-delayed_stop']
            c = compare(r_['r'], ns['r'], key, seed)
            c['ni'] = ni_bound(r_['r'], ns['r'], key)
            c['trades'] = dict(arm=int(len(r_['trades'])), nostop=int(len(ns['trades'])), arm_stops=int((r_['trades'].kind == 2).sum()) if len(r_['trades']) else 0,
                               arm_dd_exits=int((r_['trades'].kind == 3).sum()) if len(r_['trades']) else 0, dd_triggered=r_['dd_at'] >= 0,
                               dd_day=str(pd.Timestamp(D.em[r_['dd_at']] * 60, unit='s', tz='UTC').date()) if r_['dd_at'] >= 0 else None, entries_arm=r_['entries'], entries_nostop=ns['entries'])
            c['worst_dd'] = dict(arm=float(LS.maxdd(c['_ra'].values) * 100), nostop=float(LS.maxdd(c['_rb'].values) * 100))
            cut = (c['dcvar']['est'] / abs(c['b']['cvar5'] / 100.)) if c['b']['cvar5'] != 0 else 0.
            c['cvar_cut'] = float(cut)
            c['cond'] = dict(cut_20=bool(cut >= .20), cvar_p=bool(c['dcvar']['p'] < .05), cvar_t=bool(c['dcvar']['t'] >= 3.8), pnl_ni=bool(c['ni']['ok']))
            c['own_ok'] = all(c['cond'].values())
            cells[(w, fk, sl, arm)] = c
        out['venues'][vn] = dict(cells=cells, _res=res)
    return out

# ===================================================================================================================== family tests, verdicts
def fam_matrix(cells, w):
    """columns = member cells (name -> d_t Series) restricted to window w; union of days"""
    cols = {n: s for n, s in cells.items() if s is not None and len(s)}
    if not cols: return None
    return pd.concat(cols, axis=1).sort_index()

def family_tests(members, fam, wins, key, power_lab):
    """members: {arm: {window: {cell_name: compare-dict}}} for the arms with a pass rule. Returns per-window SPA/StepM, per-arm IUT p,
    Holm (lower bound) / Bonferroni over the planned family size (upper bound), PBO on S2, DSR per required cell (S2)"""
    out = dict(windows={}, arms={})
    for w in ('S1', 'S2'):
        cols = {f'{a}|{cn}': c['_d'] for a, wd in members.items() for cn, c in wd.get(w, {}).items()}
        D = fam_matrix(cols, w)
        if D is None or D.shape[1] == 0: continue
        r = dict(cells=list(D.columns), days=int(D.shape[0]), first=str(D.index[0].date()), last=str(D.index[-1].date()))
        if D.shape[1] >= 1:
            sp = LS.spa(D.values, B=B_BOOT, seed=SEED_FAM, key=key); r['spa'] = dict(p=sp['p'], p_lower=sp['p_lower'], p_upper=sp['p_upper'], T=sp['T'], block=sp['block'])
            sm = LS.stepm(D, B=B_BOOT, seed=SEED_FAM, key=key); r['stepm'] = {n: dict(t=float(t), p_adj=float(p)) for n, t, p in zip(sm['names'], sm['t'], sm['p_adj'])}
        out['windows'][w] = r
    arms = list(members)
    pw = {}
    for a in arms:
        pw[a] = {}
        for w in ('S1', 'S2'):
            ps = [c['d_p'] if c.get('d_p') is not None else 1. for c in members[a].get(w, {}).values()]
            pw[a][w] = max(ps) if ps else 1.
    m_in = len(arms); m_plan = FAM_SIZE[fam]
    for w in ('S1', 'S2'):
        hp = LS.holm([pw[a][w] for a in arms]) if arms else []
        for a, h in zip(arms, hp):
            out['arms'].setdefault(a, {})[w] = dict(p_iut=pw[a][w], holm_in_batch=float(h), bonf_planned=float(min(1., pw[a][w] * m_plan)))
    for a in arms:
        o = out['arms'][a]; hb = max(o[w]['holm_in_batch'] for w in ('S1', 'S2')); bp = max(o[w]['bonf_planned'] for w in ('S1', 'S2'))
        spa_ok = all(out['windows'].get(w, {}).get('spa', {}).get('p', 1.) < .10 for w in ('S1', 'S2'))
        if bp < .05 and spa_ok: st = 'met'
        elif hb >= .05: st = 'not met'
        elif not spa_ok: st = 'not met (SPA gate)'
        else: st = 'pending later members'
        o['family_p_lower'] = hb; o['family_p_upper'] = bp; o['spa_ok_B3_members'] = spa_ok; o['status'] = st
    # PBO on S2 over the member cells
    cols = {f'{a}|{cn}': c['_d'] for a, wd in members.items() for cn, c in wd.get('S2', {}).items()}
    D2 = fam_matrix(cols, 'S2')
    if D2 is not None and D2.shape[1] >= 4:
        D2 = D2.dropna(); pb = LS.pbo_cscv(D2.values, S=16, key=key); out['pbo'] = dict(pbo=pb['pbo'], n_comb=pb['n_comb'], cells=int(D2.shape[1]), days=int(D2.shape[0]))
    else: out['pbo'] = dict(pbo=None, note=f'fewer than 4 compared cells in B3 ({0 if D2 is None else D2.shape[1]}): PBO pending the later members (2.8)')
    # DSR per cell (S2)
    srs = []; mm = {}
    for a, wd in members.items():
        for cn, c in wd.get('S2', {}).items():
            m_ = LS.sr_moments(c['_d'].values); mm[(a, cn)] = m_; srs.append(m_['sr'])
    REG = lib.register(); cnt = REG.T.count(fam) + (1 if fam == 'F-SLEEVE' else 2)
    N = max(N_PLANNED[fam], cnt); out['dsr_N'] = dict(N=N, planned=N_PLANNED[fam], register_plus_backfill=cnt)
    for (a, cn), m_ in mm.items():
        vs = LS.var_sr_floor(srs, m_['n']); d_ = LS.dsr(m_['sr'], m_['n'], N, m_['skew'], m_['kurt'], vs)
        out['arms'][a].setdefault('dsr', {})[cn] = dict(dsr=d_, sr=m_['sr'], n=m_['n'], skew=m_['skew'], kurt=m_['kurt'], var_sr=vs)
    for a in arms:
        ds = out['arms'][a].get('dsr', {}); out['arms'][a]['dsr_ok'] = bool(ds) and all((v['dsr'] or 0) >= .95 for v in ds.values())
    return out

def b31_members(R31):
    mem = {}
    for arm, A in R31['arms'].items():
        mem[arm] = {w: {'85|cex0': A[(85., 'cex0')][w]} for w in ('S1', 'S2')}
    return mem

def b33_members(R33):
    mem = {}
    for arm, A in R33['arms'].items():
        mem[arm] = {w: {f'85|{fk}': A[(85., fk)][w] for fk in FEES} for w in ('S1', 'S2')}
    return mem

def b34_members(R34):
    cells = R34['venues']['bitstamp']['cells']; mem = {}
    for arm in ('delayed_stop', 'cooldown', 'dd_stop'):
        mem[f'B3.4-{arm}'] = {w: {f'{sl}|{fk}': cells[(w, fk, sl, arm)] for sl in ('crashbuy', 'ladder') for fk in FEES if (w, fk, sl, arm) in cells} for w in ('S1', 'S2')}
    return mem

def load_power():
    p = pd.read_csv(os.path.join(lib.OUT, 'power.csv')); p = p[p.kind == 'arm']
    want = open(os.path.join(lib.OUT, 'power.sha256')).read().split()[0]
    if lib.sha256_file(os.path.join(lib.OUT, 'power.csv')) != want: raise RuntimeError('power.csv hash differs from out/power.sha256')
    return {r.arm: dict(label=r.label, power=r.power_at_delta, mc_se=r.mc_se) for r in p.itertuples() if str(r.entry).startswith('B3.')}

def decide(own, fam_status, dsr_ok, pbo_val, extra_ok=True):
    """passed only if every condition is met; failed if any is not met; 'pending' when only a family condition that needs the later
    members (B4.2, B8.2's guard; B4 for F-RISK) is open"""
    if not own or not extra_ok or str(fam_status).startswith('not met') or not dsr_ok: return 'failed'
    if pbo_val is not None and pbo_val >= .25: return 'failed'
    if fam_status == 'met' and pbo_val is not None: return 'passed'
    return 'pending'

def verdicts(R31, R32, R33, R34, FS, FR, power):
    V = {}
    def fam_of(a): return FS['arms'].get(a) if a in FS['arms'] else FR['arms'].get(a)
    def pbo_ok(F): return (F['pbo'].get('pbo') is not None and F['pbo']['pbo'] < .25), F['pbo'].get('pbo')
    # B3.1
    for arm, A in R31['arms'].items():
        c1, c2 = A[(85., 'cex0')]['S1'], A[(85., 'cex0')]['S2']; own = c1['own_ok'] and c2['own_ok']
        fo = fam_of(arm); pk, pv = pbo_ok(FS)
        extra_ok = True; notes = []
        od = A[(85., 'cex0')]['orders']
        if od['arm'] > od['v7ns']:
            own = own and A[(85., 'cex25')]['S1']['own_ok'] and A[(85., 'cex25')]['S2']['own_ok']
            notes.append(f"turnover: {od['arm']} ledger rows vs V7ns {od['v7ns']}: the pass must also hold at cex25 (2.6)")
        if 'Mstar' in arm:
            m0 = R31['arms'][arm.replace('Mstar', 'M0')][(85., 'cex0')]['S2']['dcvar']['est']; s_ = c2['dcvar']['est']
            if np.sign(m0) == -np.sign(s_) and s_ != 0: extra_ok = False; notes.append('M0 arm of the same pause rule has Delta-CVaR of the opposite sign in S2')
        st = decide(own, fo['status'], fo['dsr_ok'], pv, extra_ok)
        s3 = s3_kill(A[(85., 'cex0')]['S3']) if st != 'failed' else dict(applicable=False, note='not reached (rule not met)')
        if st != 'failed' and s3['killed']: st = 'failed'; notes.append('killed by the S3 rule of 2.3')
        if st == 'passed' and 'Mstar' in arm: notes.append('passed with a data-chosen model')
        V[arm] = dict(own_ok=own, family=fo['status'], dsr_ok=fo['dsr_ok'], pbo_ok=pk, pbo=pv, s3=s3, status=st, notes=notes,
                      failed_conditions={w: [k for k, v in A[(85., 'cex0')][w]['cond'].items() if not v] for w in ('S1', 'S2')})
    V['B3.1-rangebid-report'] = dict(status='ran', note='report only (no pass rule)')
    # B3.2
    A = R32['arms']['B3.2-M0']; more_orders = A['cex0']['orders']['arm'] > A['cex0']['orders']['v7ns']
    exs = ('cex0', 'cex25') if more_orders else ('cex0',)
    own = all(A[ex][w]['own_ok'] for ex in exs for w in ('S1', 'S2')); fo = FR['arms']['B3.2-M0']
    st = decide(own, fo['status'], fo['dsr_ok'], FR['pbo'].get('pbo'))
    notes = [f"turnover: arm {A['cex0']['orders']['arm']} vs V7ns {A['cex0']['orders']['v7ns']} ledger rows (cex0, 2018-01-01..2026-12-08)" + ('; the pass must also hold at cex25 (2.6)' if more_orders else '')]
    s3 = s3_kill(A['cex0']['S3']) if st != 'failed' else dict(applicable=False, note='not reached (rule not met)')
    if st != 'failed' and s3['killed']: st = 'failed'; notes.append('killed by the S3 rule of 2.3')
    if st != 'failed' and A['cex0']['S2'].get('equiv_remove_rangebid'): notes.append('equivalent to removing the range bid (2.5): no shadow family')
    V['B3.2-M0'] = dict(own_ok=own, family=fo['status'], dsr_ok=fo['dsr_ok'], s3=s3, status=st, notes=notes, fees_required=list(exs),
                        failed_conditions={f'{ex}|{w}': [k for k, v in A[ex][w]['cond'].items() if not v] for ex in exs for w in ('S1', 'S2')})
    V['B3.2-Mstar'] = dict(status='not run', note=R32['arms']['B3.2-Mstar']['status'])
    # B3.3
    for arm, A in R33['arms'].items():
        own = all(A[(85., fk)][w]['own_ok'] for fk in FEES for w in ('S1', 'S2')); fo = fam_of(arm); pk, pv = pbo_ok(FS)
        st = decide(own, fo['status'], fo['dsr_ok'], pv); notes = []
        if st != 'failed':
            s3 = {fk: s3_kill(A[(85., fk)]['S3']) for fk in FEES}
            if any(v['killed'] for v in s3.values()): st = 'failed'; notes.append('killed by the S3 rule of 2.3')
        else: s3 = dict(applicable=False, note='not reached (rule not met)')
        V[arm] = dict(own_ok=own, family=fo['status'], dsr_ok=fo['dsr_ok'], pbo_ok=pk, pbo=pv, s3=s3, status=st, notes=notes,
                      failed_conditions={f'85|{fk}|{w}': [k for k, v in A[(85., fk)][w]['cond'].items() if not v] for fk in FEES for w in ('S1', 'S2')})
    # B3.4
    cells = R34['venues']['bitstamp']['cells']
    for arm in ('delayed_stop', 'cooldown', 'dd_stop'):
        name = f'B3.4-{arm}'; req = [(w, fk, sl) for w in ('S1', 'S2') for fk in FEES for sl in ('crashbuy', 'ladder')]
        missing = [r for r in req if (r[0], r[1], r[2], arm) not in cells]
        own = not missing and all(cells[(w, fk, sl, arm)]['own_ok'] for w, fk, sl in req)
        fo = fam_of(name); pk, pv = pbo_ok(FS)
        st = decide(own, fo['status'], fo['dsr_ok'], pv); notes = []
        if missing: notes.append('not run in ' + ', '.join(sorted({f'{sl}|{fk}' for w, fk, sl in missing})) + ' (runs test p >= 0.10): the arm cannot pass')
        if st != 'failed':
            s3 = {f'{sl}|{fk}': s3_kill(cells.get(('S3', fk, sl, arm))) for fk in FEES for sl in ('crashbuy', 'ladder')}
            if any(v.get('killed') for v in s3.values()): st = 'failed'; notes.append('killed by the S3 rule of 2.3')
        else: s3 = dict(applicable=False, note='not reached (rule not met)')
        V[name] = dict(own_ok=own, family=fo['status'], dsr_ok=fo['dsr_ok'], pbo_ok=pk, pbo=pv, s3=s3, status=st, notes=notes, missing_cells=[f'{w}|{fk}|{sl}' for w, fk, sl in missing],
                       failed_conditions={f'{w}|{fk}|{sl}': [k for k, v in cells[(w, fk, sl, arm)]['cond'].items() if not v] for w, fk, sl in req if (w, fk, sl, arm) in cells})
    for a, v in V.items():
        pw_ = power.get(a, {}); v['label'] = pw_.get('label'); v['power'] = pw_.get('power')
    return V

def b31_checks(P, M, K, arm, R31, n_draws=200):
    """2.11 checks for a B3.1 survivor (kill-only): (a) placebo: the model's state series rolled by a random 30-365 days (200 draws), the
    real Delta-CVaR (85 USD cex0) must exceed the placebo's 95th percentile in S1 and in S2; (d) the three cost levels: Delta-CVaR of the
    same sign at cex0, cex10 and cex25 (85 USD, S1 + S2 pooled) in at least 70% of them (3 of 3)"""
    g, m = arm.split('-')[1], arm.split('-')[2]; key = K[arm]; rng = np.random.default_rng(SEEDS['B3.1'] + 500)
    st = M[f'{m}_F7_state'].values; runs = R31['_runs']; real = {w: R31['arms'][arm][(85., 'cex0')][w]['dcvar']['est'] for w in ('S1', 'S2')}
    rn = runs[('V7ns', 85., 'cex0')]['ret']; pl = {w: [] for w in ('S1', 'S2')}; ks = []
    for i in range(n_draws):
        k_ = int(rng.integers(30, 366)); ks.append(k_)
        mk = gate_mask(pd.Series(np.roll(st, k_), index=M.index), g)
        r = P.engine(key, 'cex0', 85., '2014-01-01', X=dict(bid_mask=mk.reindex(P.I['idx']).fillna(1.)), **LE.v7ns_kw())['ret']
        for w in ('S1', 'S2'):
            a_, b_ = wcut(r, W3[w]), wcut(rn, W3[w]); j = pd.concat([a_, b_], axis=1).dropna()
            pl[w].append(LS.cvar(j.iloc[:, 0].values) - LS.cvar(j.iloc[:, 1].values))
    q95 = {w: float(np.quantile(pl[w], .95)) for w in pl}
    placebo_ok = all(real[w] > q95[w] for w in pl)
    mk = gate_mask(M[f'{m}_F7_state'], g); sg = {}
    for ex in ('cex0', 'cex10', 'cex25'):
        ra = runs[(arm, 85., ex)]['ret'] if (arm, 85., ex) in runs else P.engine(key, ex, 85., '2014-01-01', X=dict(bid_mask=mk.reindex(P.I['idx']).fillna(1.)), **LE.v7ns_kw())['ret']
        rb = runs[('V7ns', 85., ex)]['ret']; w12 = (lib.S1[0], lib.S2[1])
        j = pd.concat([wcut(ra, w12), wcut(rb, w12)], axis=1).dropna(); sg[ex] = float(LS.cvar(j.iloc[:, 0].values) - LS.cvar(j.iloc[:, 1].values))
    share = float(np.mean([v > 0 for v in sg.values()])); cost_ok = share >= .7
    return dict(placebo=dict(draws=n_draws, real=real, q95=q95, ok=placebo_ok, shifts_min=min(ks), shifts_max=max(ks)), cost_levels=dict(dcvar=sg, share_same_sign=share, ok=cost_ok), ok=bool(placebo_ok and cost_ok))

# ===================================================================================================================== registration
def arm_config(arm, entry):
    return dict(batch='B3', arm=arm, entry=entry, seed=SEEDS[entry], boot=B_BOOT, beta=BETA, windows={k: [str(x.date()) for x in v] for k, v in W3.items()},
                windows_b32={k: [str(x.date()) for x in v] for k, v in W32.items()}, prereg=lib.check_prereg())

def register_all(REG):
    K = {}
    for arm, entry, hyp, fam in ARMS:
        K[arm] = REG.register(fam, f'{arm} {hyp}: batch B3 (crash gating of sleeves, sleeve risk controls, core cut)', arm_config(arm, entry), ('2014-01-01', '2026-12-08'), code_files())
    return K

def register_mstar(REG):
    for i, (choice, src) in enumerate(MSTAR_CHOICES):
        REG.T.add('variant', 'F-SLEEVE', f'M* composition choice {i + 1} of 9: {choice} ({src}) (B3; earlier/choice trial, 2.9)', 'research', status='ran',
                  key=f'earlier|Mstar|{i}', note=f'M* composition: excluded ({src} failed in its batch); enters the DSR N of every M* arm (2.9)')

def register_infra(REG):
    return REG.register('infrastructure', 'batch B3: frozen crash models M0 and M* (Layer 0, flags, base rates, states; not a hypothesis test)',
                        dict(batch='B3', stage='models', beta=BETA), ('2011-08-18', '2026-12-08'), code_files(), kind='research', note='infrastructure of batch B3 (D-L7 convention)')

def arm_sr_n(arm, R31, R32, R33, R34):
    if arm.startswith('B3.1') and arm != 'B3.1-rangebid-report':
        c = R31['arms'][arm][(85., 'cex0')]['S2']; return c['dcvar']['t'], c['n']
    if arm == 'B3.1-rangebid-report':
        c = R31['rangebid']['85|cex0']['S2']; return c['dcvar']['t'], c['n']
    if arm == 'B3.2-M0':
        c = R32['arms']['B3.2-M0']['cex0']['S2']; return c['dcvar']['t'], c['n']
    if arm.startswith('B3.3'):
        c = R33['arms'][arm][(85., 'f0')]['S2']; return c['dcvar']['t'], c['n']
    if arm.startswith('B3.4'):
        cs = [v for k, v in R34['venues']['bitstamp']['cells'].items() if k[0] == 'S2' and k[3] == arm[5:]]
        if not cs: return None, 0
        c = min(cs, key=lambda x: x['dcvar']['t']); return c['dcvar']['t'], c['n']
    return None, 0

def update_register(REG, K, V, R31, R32, R33, R34):
    out = {}
    for arm, entry, hyp, fam in ARMS:
        v = V[arm]; k = K[arm]
        if v['status'] == 'not run':
            REG.update(k, 'archived', note=v['note']); out[arm] = dict(status='archived (not run)', key=k); continue
        sr, n = arm_sr_n(arm, R31, R32, R33, R34); sr = float(sr) if sr is not None and np.isfinite(sr) else None
        note = ('report only' if v['status'] == 'ran' else ('own rule met' if v.get('own_ok') else 'own rule not met') + f"; family {v.get('family')}") + f"; label {v.get('label')}"
        REG.update(k, 'ran', sr=sr, n=n)
        if v['status'] in ('passed', 'failed'): REG.update(k, v['status'], sr=sr, n=n, note=note)
        elif v['status'] == 'pending': REG.update(k, 'ran', sr=sr, n=n, note='pending: ' + note)
        out[arm] = dict(status=v['status'], sr=sr, n=n, note=note, key=k)
    return out

# ===================================================================================================================== compute, save
def compute(P, K, Kinfra, write_models, M=None, minfo=None):
    t0 = time.time(); res = {}
    if M is None: M, minfo = build_models(Kinfra, synthetic_close=P.close if P.synthetic else None); log('models built')
    res['model_hashes'] = freeze_models(M, write=write_models); res['model_info'] = minfo
    res['states'] = {f'{m}|{ev}': state_summary(M, m, ev, W3) for m in ('M0', 'Mstar') for ev in ('F7', 'F30')}
    res['borderline'] = {ev: {w: int(wcut(M[f'border_{ev}'], W3[w]).sum()) for w in W3} for ev in ('F7', 'F30')}
    # borderline effect on the B3.1 states (reference only): base rate of F7 with borderline events flipped
    yb = M['y_F7'].copy(); bm = M['border_F7'].values & np.isfinite(yb.values); yb[bm] = 1 - yb[bm]
    bf = LS.wf_base_rate(M.index, yb.values, 7, key=Kinfra); chg = {}
    for m in ('M0', 'Mstar'):
        p = M[f'{m}_F7'].values; ok = np.isfinite(p) & np.isfinite(bf); st = np.zeros(len(p)); st[ok & (p > 1.25 * bf)] = 1; st[ok & (p > 2 * bf)] = 2
        s0 = M[f'{m}_F7_state'].fillna(0.).values
        chg[m] = {w: dict(g1=int(((st >= 1) != (s0 >= 1))[(M.index >= W3[w][0]) & (M.index <= W3[w][1])].sum()), g2=int(((st >= 2) != (s0 >= 2))[(M.index >= W3[w][0]) & (M.index <= W3[w][1])].sum())) for w in W3}
    res['borderline_state_changes_F7'] = chg
    ssig = P.sigma_hat(Kinfra).shift(0)                               # value at day d = forecast for d + 1; used for minutes of day d + 1 below
    ssig_next = ssig.copy(); ssig_next.index = ssig_next.index + pd.Timedelta(days=1)
    R31 = run_b31(P, M, K); log('B3.1 done')
    R32 = run_b32(P, M, K); log('B3.2 done')
    Db = P.minutes('bitstamp'); log('Bitstamp minutes', len(Db.c))
    R33 = run_b33(P, M, K, Db, R31['_runs']); log('B3.3 done')
    venues = {'bitstamp': Db}
    Dn = P.minutes('binance'); venues['binance'] = Dn; log('Binance minutes', len(Dn.c))
    R34 = run_b34(P, K, venues, ssig_next); log('B3.4 done')
    power = load_power()
    memS = {**b31_members(R31), **b33_members(R33), **b34_members(R34)}
    FS = family_tests(memS, 'F-SLEEVE', W3, K['B3.1-G1-M0'], power); log('F-SLEEVE family tests done')
    memR = {'B3.2-M0': {w: {'85|cex0': R32['arms']['B3.2-M0']['cex0'][w]} for w in ('S1', 'S2')}}
    FR = family_tests(memR, 'F-RISK', W32, K['B3.2-M0'], power); log('F-RISK family tests done')
    V = verdicts(R31, R32, R33, R34, FS, FR, power)
    res['checks'] = {}
    for arm in [a for a in V if a.startswith('B3.1-G') and V[a]['status'] in ('passed', 'pending')]:
        ck = b31_checks(P, M, K, arm, R31, n_draws=8 if P.synthetic else 200); res['checks'][arm] = ck
        if not ck['ok']:
            V[arm]['status'] = 'failed'; V[arm]['notes'].append('killed by the 2.11 checks: ' + ('placebo (a)' if not ck['placebo']['ok'] else '') + (' cost levels (d)' if not ck['cost_levels']['ok'] else ''))
        log('2.11 checks', arm, ck['ok'])
    res.update(R31=R31, R32=R32, R33=R33, R34=R34, FS=FS, FR=FR, V=V, power=power, elapsed=time.time() - t0, _M=M)
    return res

def tidy(x):
    """JSON form: tuple keys joined by '|', private (_*) entries dropped"""
    if isinstance(x, dict):
        o = {}
        for k, v in x.items():
            if isinstance(k, str) and k.startswith('_'): continue
            kk = '|'.join(str(int(i)) if isinstance(i, float) and float(i).is_integer() else str(i) for i in k) if isinstance(k, tuple) else str(k)
            o[kk] = tidy(v)
        return o
    if isinstance(x, (list, tuple)): return [tidy(v) for v in x]
    return jsonable(x)

def save_series(res):
    os.makedirs(OUTD, exist_ok=True); rows = []
    R31 = res['R31']
    for (nm, cap, ex), r in R31['_runs'].items():
        rows.append(r['ret'].rename(f'{nm}|{int(cap)}|{ex}'))
    pd.concat(rows, axis=1).to_csv(os.path.join(OUTD, 'b31_daily_returns.csv'), float_format='%.10g')
    rows = [r['ret'].rename(f'{nm}|85|{ex}') for (nm, ex), r in res['R32']['_runs'].items()]
    pd.concat(rows, axis=1).to_csv(os.path.join(OUTD, 'b32_daily_returns.csv'), float_format='%.10g')
    rows = []
    for (cap, fk, sl, g), s in res['R33']['_sims'].items(): rows.append(s['r'].rename(f'{int(cap)}|{fk}|{sl}|{g}'))
    pd.concat(rows, axis=1).to_csv(os.path.join(OUTD, 'b33_sleeve_daily.csv'), float_format='%.10g')
    rows = []
    for vn, V in res['R34']['venues'].items():
        for (w, fk, sl, arm), s in V['_res'].items(): rows.append(s['r'].rename(f'{vn}|{w}|{fk}|{sl}|{arm}'))
    pd.concat(rows, axis=1).to_csv(os.path.join(OUTD, 'b34_sleeve_daily.csv'), float_format='%.10g')

def main():
    global LOGF
    t0 = time.time(); os.makedirs(OUTD, exist_ok=True); LOGF = os.path.join(OUTD, 'run_log.txt')
    prereg = lib.check_prereg(); lib.check_snapshot(); log('run start; PREREG', prereg[:16])
    REG = lib.register()
    if any('batch B3 (crash gating' in r.get('name', '') for r in REG.T.rows()): raise SystemExit('B3 trials already registered: a rerun must be registered as a counted variant')
    Kinfra = register_infra(REG)
    P = Real()
    # the models are built and frozen (hashed) before any arm is registered or run
    M, minfo = build_models(Kinfra); h = freeze_models(M, write=True); log('models frozen', {k: v[:16] for k, v in h.items()})
    register_mstar(REG); K = register_all(REG); log('registered', len(K), 'arms + 9 M* composition trials')
    res = compute(P, K, Kinfra, write_models=True, M=M, minfo=minfo)
    REG.vault_open('B3')
    res['trial_status'] = update_register(REG, K, res['V'], res['R31'], res['R32'], res['R33'], res['R34'])
    res['keys'] = K; res['key_infra'] = Kinfra; res['prereg_sha256'] = prereg; res['prereg_after'] = lib.check_prereg(); res['elapsed_s'] = time.time() - t0
    res['code_sha256'] = {os.path.basename(p): lib.sha256_file(p) for p in code_files() if os.path.exists(p)}
    save_series(res)
    out = tidy({k: v for k, v in res.items() if not k.startswith('_')})
    with open(os.path.join(OUTD, 'B3.json'), 'w') as f: json.dump(out, f, indent=1, default=str)
    log('done', round(time.time() - t0), 's')
    return res

def dev(seed=7):
    """development on synthetic minutes and synthetic engine paths with a throw-away register (2.13); prints only synthetic numbers"""
    global LOGF
    LOGF = None
    with lib.temp_register() as REG:
        Kinfra = register_infra(REG); register_mstar(REG); K = register_all(REG)
        P = Synthetic(seed)
        res = compute(P, K, Kinfra, write_models=False)
        res['trial_status'] = update_register(REG, K, res['V'], res['R31'], res['R32'], res['R33'], res['R34'])
        out = tidy({k: v for k, v in res.items() if not k.startswith('_')})
        json.dumps(out, default=str)
    return res, out

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'run': main()
    elif len(sys.argv) > 1 and sys.argv[1] == 'dev':
        r, o = dev(); print(json.dumps(o['V'], indent=1, default=str)[:4000])
    else: print('usage: b3_sleeves.py run | dev')
