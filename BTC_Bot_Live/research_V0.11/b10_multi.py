"""research_V0.11 batch B10 (PREREG.md section 13): multi-asset trend at matched risk.

Entries and counted trials (arm ids as in out/power.csv):
  B10.1 multi_asset-H8 (deterministic): the correlation gate (B10.1)
  B10.2 multi_asset-H1V (F-MULTI, 2 arms): B10.2-D (R5-BTC + R5-ETH vs R5-BTC), B10.2-V (V7ns-BTC + R5-ETH vs V7ns); registered and run
        only if the B10.1 gate is open ("not run: gate" saves both trials)
  B10.3 multi_asset-H2V (F-MULTI, 1 arm): the survivorship-free top-10 Combo basket vs V7ns, in U1 and U2
  B10.4 books_systematic-H8 (deterministic, conditional): registered and run only if B10.2 or B10.3 passes
  plus one infrastructure key (data build, splits and joins, universes, the V7ns benchmark engine runs; D-L7 convention) and, only if S3
  is read, one vault_open. Seeds 20261216 + 101..104 (lib.seed_of(100 + i) for B10.i, the convention of B6's 60 + i), family tests
  lib.seed_of(100). One process (the engine runs take 2-4 s each); downloads use I/O threads (b10_data.py).

Everything below was fixed before the registered run (PREREG 2.13): the pipeline was developed on synthetic klines and synthetic engine
paths with a throw-away register (`dev`); on real data only the downloads, the split / join list and a neutral engine check were made;
no arm outcome was computed or printed before the run; results written once. Choices the PREREG leaves open (D-B10-*; repeated in
RESULTS_B10.md; D-B10-1 to -3 are in b10_universe.py and b10_data.py):

D-B10-4 PRICES. BTC sleeves are the engine (lib_engine.run on the Bitstamp 5-minute bars, the bot's own execution): V7ns (short 0, no
  interest, range bid on) and price-only R5 as the whole engine target (B4.3's C4 construction: the rule of the previous close rounded
  to 0.01 replaces the target where V7 has one, share 0, the engine's 2% band), R5 computed on the engine's daily close. ETH sleeves
  are the daily book simulator on Binance ETHUSDT 1d closes (B10.2's data line). The B10.3 basket is the simulator on Binance USDT 1d
  klines for every coin, BTC included. Bitstamp ETH/USD (first non-empty bar printed) is a cross-check only (B10.1 and the B10.2 cells at
  1,000 USD, 0% fee), deciding nothing.
D-B10-5 TWO-COIN BOOK. "50/50 risk budget (cash otherwise)" is read as equal capital: two halves of C/2 each (the BTC half = the engine at
  C/2 with its own minimum; the ETH half = the simulator at C/2), rebalanced daily to 50/50: r_arm = 0.5 r_BTC-half + 0.5 r_ETH-half
  (transfers between the halves are bookkeeping on one exchange account and are not costed). The benchmark is the BTC sleeve alone at
  C. The sum of two never-rebalanced halves is reported beside (descriptive).
D-B10-6 SIMULATOR (sim_book). Signal at the close of day t from closes <= t, rounded to 0.01; trade at that close at close x (1 +- half
  spread) with the fee on the notional; half spread 2 bp (B10.2, the engine's slip) or 20 bp (B10.3's stress); fee 0% or 0.25% per side
  (engine cex0 / cex25 for the BTC sleeves); a trade only when |target - holding| >= 2% of the slot's value (the engine's band) and >=
  the coin's minimum; a sell below the minimum is not possible (dust stays); buys are capped by the slot's cash. Minimums (B10 shared:
  real per-coin minimums): BTC max(10 USD, 0.00026 BTC x price), ETH max(10 USD, 0.008 ETH x price), every other coin 10 USD.
D-B10-7 MINIMUMS IN THE ENGINE. B10 shared names the real per-coin minimums, so the engine runs use CEX.IO's price-dependent minimum
  (min_rule 'price') at every capital, arm and benchmark alike (2.6's fixed 10 USD default at 1,000 USD is replaced by the entry's rule).
D-B10-8 RUNS PER WINDOW. Each series is a fresh run at the stated capital, started 60 days before its window so that the trailing 60-day
  sigma-hat of B10 shared exists on the window's first day (D-L18: the 2014-start L.5 paths describe a grown account), cut at the window's
  end: B10.2 S2 and B10.3 S1 / S2 / S3. B10.2 S1 cannot have the warm-up (ETH's R5 needs 320 days of ETHUSDT from 2017-08-17): its runs
  start on the first day ETH's R5 is defined and its returns count from the next day; its sigma-hat is the trailing SD over the available
  days (at least 20; scale 1 before that).
D-B10-9 MATCHED VOLATILITY (B10 shared) on the net daily returns: k_X,t = min(1, sigma_target,t / sigma-hat_X,t), sigma-hat = SD of the
  side's unscaled returns over days t-60..t-1, sigma_target = the smaller sigma-hat; a side with sigma-hat 0 is not scaled and sets
  sigma_target = 0 (the literal rule). The scaling is a transformation of the return series (holding k of the account, the rest in
  cash, rebalanced daily); its rebalancing is not costed. Every metric, bootstrap and d_t below is on the scaled series.
D-B10-10 SIZES. B10.2's pass names no size; its data line names 250 and 1,000 USD, so the pass must hold at both (the stricter reading,
  as batch L's D-L10); 85 USD is a feasibility report. B10.3 at 1,000 USD; 85 and 250 USD feasibility reports.
D-B10-11 BOOTSTRAPS. lib_stats.paired_boot (stationary, Politis-White block on the difference, floor 10, 5,000 draws, seed of the entry);
  Delta-CVaR 5% = CVaR(arm) - CVaR(benchmark) (> 0 = less tail loss), one-sided p, t = estimate / bootstrap SE; Delta-MaxDD likewise,
  "CI excluding 0" = the 95% percentile CI above 0.
D-B10-12 B10.3 UNIVERSE. Rebalance at each month's last close (weekly in the specification curve: each Sunday's close) and at the run's
  first close. Eligible at a rebalance: the asset id listed >= 365 days (from its own first kline), a kline that day, 30-day median quote
  volume (USDT) >= 2M, 30-day median absolute daily move >= 0.5% (the exit floor applied at entry too), not excluded; top N by the 30-day
  median volume, no incumbent preference. Between rebalances a member exits (sold at that close; its slot stays in cash until the next
  rebalance) when its 30-day median volume < 1M or its median absolute move < 0.5%, or at its last kline (a delisting or an asset split:
  sold at that close at the stressed spread; the delisting is announced in advance). Rolling medians over 30 calendar days with at least
  15 kline days (fewer: no exit signal, no entry). Equal capital: at a rebalance each of the N slots gets 1/N of the book (holdings of a
  continuing member are kept and topped up or cut); a slot's coin exposure = Combo x slot value; slots float between rebalances; fewer
  than N eligible coins leave the empty slots in cash. Per-coin rule: b4_core's Zarattini Combo, binary-average form (form a).
D-B10-13 U2. CEX.IO pairs with quote USD or USDT from trade.cex.io get_pairs_info on the run date (file and hash logged); an asset is in U2
  if any of its names (rename joins) is a CEX.IO base. U2 applies the same rules to that restricted pool (top N among its eligible coins).
D-B10-14 STRESS SUBPERIODS (B10.3). "Not negative against V7ns" is read as both the subperiod Delta-CVaR 5% and the subperiod cumulative
  return difference (arm - V7ns, matched-vol series cut from the S2 run) >= 0 (the stricter reading), in both universes and both fees.
D-B10-15 F-MULTI. d_t = min(r_b, 0)^2 - min(r_a, 0)^2 on the matched-vol series. Per window (S1, S2): SPA (consistent p) over every run
  member cell (B10.2: 2 sizes x 2 fees per arm; B10.3: 2 universes x 2 fees) on the union of days; an arm's p = the largest over its
  cells of the one-sided fixed-b HAC p of mean d_t; Holm over the run arms (primary, D6.2) and StepM reported; the gate needs SPA p <
  0.10 in S1 and S2 and the arm's Holm p < 0.05 in both. PBO not computed (3 arms < 4, 2.8; B10.3 is one configuration). DSR >= 0.95 on
  every S2 cell for arms whose pass creates a shadow family ((V) v7e, B10.3 v7m; (D) creates none: reported), N = the register's F-MULTI
  count, var_sr = the variance of the per-day Sharpe of d_t across the family's S2 cells, floored at 1/n.
D-B10-16 S3 (2.3) is computed only for an arm that meets every S1 / S2 condition and the family gate (the kill rule's domain); then one
  vault_open is counted. Kill unless the S3 Delta-CVaR point estimate is > 0 in every cell; "contradicted in S3" if < 0 by more than 1 SE.
D-B10-17 B10.1 on gross close-to-close rule returns (R5 at close t-1 x the return of day t): BTC on the engine close, ETH on Binance,
  from the first day both exist to 2025-12-08. Co-exceedance: P(ETH in its 5% tail | BTC in its 5% tail) (and 95% upper), quantiles over
  the whole span, also within BTC-down and BTC-up calendar months (the sign of BTC's monthly close-to-close price change). Sharpe
  annualized by sqrt(365). Predicted gain: the two-asset optimum sqrt((S1^2 + S2^2 - 2 rho S1 S2) / (1 - rho^2)) - S_BTC and the 50/50
  capital mix from the measured means, SDs and rho. Gate as written: rho >= 0.85 or S_ETH < rho x S_BTC -> B10.2 not run.
D-B10-18 SPECIFICATION CURVE (B10.3, 2.11 d replacing PBO; it never selects): N in {5, 10, 20} x monthly / weekly; a survivor needs at
  least 70% of the 6 specifications with the same sign of Delta-CVaR (matched vol) as the main one in every universe x fee x window.
D-B10-19 TURNOVER (2.6): orders a year of arm and benchmark printed per cell; the pass already needs both fee levels.
D-B10-20 B10.4 (only if a pass): the passing book's daily target weights at 250 and 1,000 USD, 0% fee + 2 bp: naive rounding (each
  coin's target units rounded to the nearest multiple of its minimum: 0.00026 BTC, 0.008 ETH, 10 USD of the coin) vs Carver's greedy
  (add one minimum lot at a time to the coin that most reduces the tracking error (w - w*)' Sigma (w - w*), Sigma the trailing 60-day
  covariance, until no lot reduces it or cash runs out); tracking error = annualized SD of the daily return difference to the unrounded
  book; rule: TE_greedy <= 0.7 TE_naive and |Sharpe_greedy - Sharpe_naive| <= 0.05.
D-B10-21 U2's CEX.IO pair list is requested only through lib.dl; a refusal is recorded and U2 is then not run (2.1), so B10.3 cannot pass.
D-B10-22 Bitstamp ETH/USD is non-empty from 2017-08-16 in the downloaded bars (B10 shared's parenthesis says 2018-07-02); the cross-check
  uses the data's first non-empty bar.
"""
import os, sys, json, time, math
if __name__ == '__main__': os.environ.setdefault('OMP_NUM_THREADS', '1')
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
from numba import njit
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib, lib_engine as LE, lib_stats as LS
import b10_data as BD, b10_universe as U

OUTD = os.path.join(lib.OUT, 'B10')
def T(x):
    """lib.T that also accepts tz-aware timestamps"""
    x = pd.Timestamp(x); return x.tz_convert('UTC') if x.tzinfo is not None else x.tz_localize('UTC')
DAY = pd.Timedelta(days=1)
B_BOOT = 5000
SEEDS = {'B10.1': lib.seed_of(101), 'B10.2': lib.seed_of(102), 'B10.3': lib.seed_of(103), 'B10.4': lib.seed_of(104), 'family': lib.seed_of(100)}
LOGF = None

END_IS = T('2025-12-08')
S2W = (T('2022-01-01'), END_IS)
S3W = (T('2025-12-09'), lib.LAST_FULL)
W103 = {'S1': (T('2019-01-01'), T('2021-12-31')), 'S2': S2W}
SUB103 = {'Y2022': (T('2022-01-01'), T('2022-12-31')), 'Y2025': (T('2025-01-01'), END_IS)}
WARM = 60
FEES = {'f0': dict(ex='cex0', fee=0.), 'f25': dict(ex='cex25', fee=.0025)}
SLIP = 2e-4
HS_STRESS = 20e-4
CAPS102 = (250., 1000.); FEAS102 = (85.,)
CAPS103 = (1000.,); FEAS103 = (85., 250.)
MIN_USD = 10.
MIN_UNITS = {'BTC': .00026, 'ETH': .008}
BAND = .02
SPECS = [(n, rb) for n in (5, 10, 20) for rb in ('monthly', 'weekly')]
MAIN_SPEC = (10, 'monthly')

ARMS = [('B10.1', 'B10.1', 'multi_asset-H8', 'deterministic'), ('B10.2-D', 'B10.2', 'multi_asset-H1V', 'F-MULTI'),
        ('B10.2-V', 'B10.2', 'multi_asset-H1V', 'F-MULTI'), ('B10.3', 'B10.3', 'multi_asset-H2V', 'F-MULTI'),
        ('B10.4', 'B10.4', 'books_systematic-H8', 'deterministic')]
ARM_INFO = {a: dict(entry=e, hyp=h, family=f) for a, e, h, f in ARMS}

def log(*a):
    s = time.strftime('%H:%M:%S') + ' ' + ' '.join(str(x) for x in a)
    print(s, flush=True)
    if LOGF:
        with open(LOGF, 'a') as f: f.write(s + '\n')

def code_files():
    fs = [os.path.join(HERE, f) for f in ('lib.py', 'lib_stats.py', 'lib_engine.py', 'b10_multi.py', 'b10_data.py', 'b10_universe.py')]
    fs += [os.path.join(lib.SNAP, m + '.py') for m in ('magnitude', 'histstore', 'trials')] + [os.path.join(lib.FROZEN, 'reverse_bot_v7.py')]
    return fs

def jsonable(x):
    if isinstance(x, dict): return {str(k): jsonable(v) for k, v in x.items() if not str(k).startswith('_')}
    if isinstance(x, (list, tuple)): return [jsonable(v) for v in x]
    if isinstance(x, (np.floating,)): return None if not np.isfinite(x) else float(x)
    if isinstance(x, (np.integer,)): return int(x)
    if isinstance(x, (np.bool_,)): return bool(x)
    if isinstance(x, float): return None if not math.isfinite(x) else x
    if isinstance(x, (pd.Timestamp,)): return str(x.date()) if x == x.normalize() else str(x)
    if isinstance(x, np.ndarray): return [jsonable(v) for v in x.tolist()]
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

# ===================================================================================================================== trend rules
def donch(C, N, X):
    """b4_core.donch (competitive/scripts/bench.py): long when the close > the previous N closes' max, flat when it < the previous X
    closes' min"""
    hi = C.shift(1).rolling(N).max(); lo = C.shift(1).rolling(X).min()
    st = np.zeros(len(C)); s = 0.; c = C.values; h = hi.values; l = lo.values
    for i in range(len(C)):
        if np.isnan(h[i]) or np.isnan(l[i]): st[i] = np.nan; continue
        if s == 0 and c[i] > h[i]: s = 1.
        elif s == 1 and c[i] < l[i]: s = 0.
        st[i] = s
    return pd.Series(st, index=C.index)

def r5_donch_ens(C, Ns=(10, 20, 40, 80, 160, 320)):
    """b4_core.r5_donch_ens: R5 = the mean of six Donchian(N, N/2) state machines (gap_core_risk_shape_gate.md C4)"""
    return sum(donch(C, N, N // 2) for N in Ns) / float(len(Ns))

@njit(cache=False)
def _zar(c, hi, mid):
    st = np.full(len(c), np.nan); pos = 0.; stop = np.nan
    for i in range(len(c)):
        if np.isnan(hi[i]): continue
        if pos == 1.:
            if c[i] < stop: pos = 0.; stop = np.nan
            else: stop = max(stop, mid[i])
        elif c[i] >= hi[i]:
            pos = 1.; stop = mid[i]
        st[i] = pos
    return st

ZN = (5, 10, 20, 30, 60, 90, 150, 250, 360)
def zar_combo_a(C, ns=ZN):
    """b4_core.zar_combo form (a) (the binary average of the nine Zarattini models; B4.3's rule, same code with the inner loop compiled):
    enter when the close equals the n-day high of closes (including the day), trailing stop = the n-day Donchian midline at entry, raised
    to the day's midline after each day it is not hit, exit when the close is below the stop in force from the previous day"""
    c = C.values.astype(np.float64); out = np.zeros(len(c))
    for n in ns:
        hi = C.rolling(n, min_periods=n).max().values.astype(np.float64); lo = C.rolling(n, min_periods=n).min().values.astype(np.float64)
        out = out + _zar(c, hi, (hi + lo) / 2)
    return pd.Series(out / float(len(ns)), index=C.index)

def replace_hook(rule_daily, idx):
    """b4_core.replace_hook: the rule as the whole engine target (rounded to 0.01) where V7 has a target"""
    rb = LE.bar_of_day(pd.Series(rule_daily).reindex(idx))
    def f(E5, I_):
        r = np.where(np.isfinite(rb), rb, 0.)
        return np.where(np.isfinite(E5), np.clip(np.round(r, 2), 0., 1.), E5)
    return f

# ===================================================================================================================== the book simulator
def sim_book(days, P, S, schedule, N, capital, fee, hs, min_units, min_usd=MIN_USD, band=BAND, exitm=None, lastday=None):
    """D-B10-6 / -12. days: DatetimeIndex (D); P, S: (D, A) arrays of closes (NaN = no kline) and target exposures in [0, 1] (NaN = 0);
    schedule: {day index: [asset column indices]} (member lists, applied at that close); N slots; exitm: (D, A) bool exit signals or
    None; lastday: (A,) day index of each asset's last kline (exit at that close when the calendar goes on). min_units: (A,) minimum
    units (0 = 10 USD only). Returns a frame (value, cash, members, invested) and counters."""
    D, A = P.shape
    units = np.zeros(A); scash = np.zeros(A); active = np.zeros(A, bool); lastpx = np.full(A, np.nan)
    G = float(capital); V = np.empty(D); nm = np.zeros(D, np.int64); inv = np.empty(D); cashv = np.empty(D)
    cnt = dict(orders=0, buys=0, sells=0, skipped_min=0, exits=0, delist_exits=0, fees=0., spread=0., turnover=0.)
    sched = {int(k): list(v) for k, v in schedule.items()}
    def mn(a, px): return max(min_usd, min_units[a] * px)
    def sell(a, u, px):
        nonlocal G
        pr = u * px * (1 - hs); f_ = pr * fee; G += pr - f_; units[a] -= u
        if units[a] < 1e-15: units[a] = 0.
        if active[a]: scash[a] += pr - f_
        cnt['orders'] += 1; cnt['sells'] += 1; cnt['fees'] += f_; cnt['spread'] += u * px * hs; cnt['turnover'] += u * px
    def buy(a, q, px):
        nonlocal G
        f_ = q * fee; units[a] += q / (px * (1 + hs)); G -= q + f_; scash[a] -= q + f_
        cnt['orders'] += 1; cnt['buys'] += 1; cnt['fees'] += f_; cnt['spread'] += q * hs / (1 + hs); cnt['turnover'] += q
    for t in range(D):
        p = P[t]; ok = np.isfinite(p); lastpx[ok] = p[ok]
        if t in sched:
            M = [int(a) for a in sched[t]][:N]; Ms = set(M)
            for a in np.nonzero(units > 0)[0]:
                if a in Ms: continue
                if ok[a] and units[a] * p[a] >= mn(a, p[a]): sell(a, units[a], p[a])
                active[a] = False; scash[a] = 0.
            for a in np.nonzero(active)[0]:
                if a not in Ms: active[a] = False; scash[a] = 0.
            hold = units * np.where(np.isfinite(lastpx), lastpx, 0.)
            orphan = float(sum(hold[a] for a in np.nonzero(units > 0)[0] if a not in Ms))
            E = G + float(hold.sum()); sv = (E - orphan) / N
            active[:] = False; scash[:] = 0.
            for a in M:
                if not np.isfinite(lastpx[a]): continue
                active[a] = True; scash[a] = sv - hold[a]
        # active slots: exits and sells first, then buys
        acts = list(np.nonzero(active)[0]); buys = []
        for a in acts:
            ex_rule = exitm is not None and bool(exitm[t, a])
            ex_list = lastday is not None and int(lastday[a]) == t and t < D - 1
            if ex_rule or ex_list:
                if units[a] > 0 and ok[a] and units[a] * p[a] >= mn(a, p[a]): sell(a, units[a], p[a])
                active[a] = False; scash[a] = 0.; cnt['exits'] += 1; cnt['delist_exits'] += int(ex_list and not ex_rule)
                continue
            if not ok[a]: continue
            s = S[t, a]; s = 0. if not np.isfinite(s) else min(max(s, 0.), 1.)
            h = units[a] * p[a]; sv_a = scash[a] + h; tgt = s * sv_a; d = tgt - h
            if abs(d) < band * max(sv_a, 0.) or abs(d) <= 1e-12: continue
            if d < 0:
                u = min(units[a], -d / p[a])
                if u * p[a] >= mn(a, p[a]): sell(a, u, p[a])
                else: cnt['skipped_min'] += 1
            else: buys.append((a, d))
        for a, d in buys:
            q = min(d, max(scash[a], 0.) / (1 + fee), max(G, 0.) / (1 + fee))
            if q >= mn(a, p[a]): buy(a, q, p[a])
            else: cnt['skipped_min'] += 1
        for a in np.nonzero((units > 0) & ~active)[0]:           # orphans (dust of a removed member): sold once they reach the minimum
            if ok[a] and units[a] * p[a] >= mn(a, p[a]): sell(a, units[a], p[a])
        hold = units * np.where(np.isfinite(lastpx), lastpx, 0.)
        V[t] = G + float(hold.sum()); nm[t] = int(active.sum()); inv[t] = float(hold.sum()) / V[t] if V[t] > 0 else 0.; cashv[t] = G
    return pd.DataFrame(dict(value=V, cash=cashv, members=nm, invested=inv), index=days), cnt

def with_initial(df, capital):
    """prepend the initial row (the day before the run's first close, value = capital), as the engine's days frame does"""
    d0 = df.index[0] - DAY
    return pd.concat([pd.DataFrame(dict(value=[capital]), index=[d0]), df[['value']]]).value

def single_sleeve(close, signal, start, end, capital, fee, hs, min_units_coin):
    """one coin traded toward signal x equity (N = 1, never rebalanced; the ETH sleeves of B10.2)"""
    days = drange(start, end)
    P = close.reindex(days).values.reshape(-1, 1).astype(float)
    S = np.round(signal.reindex(days).values.reshape(-1, 1).astype(float), 2)
    df, cnt = sim_book(days, P, S, {0: [0]}, 1, capital, fee, hs, np.array([min_units_coin]))
    return dict(value=with_initial(df, capital), invested=df.invested, cnt=cnt)

# ===================================================================================================================== matched volatility, comparisons
def ret_of(v): return v.pct_change().dropna()

def drange(a, b): return pd.date_range(T(a), T(b), freq='D')

def matched(ra, rb, w0, w1, minp=20):
    """B10 shared (D-B10-9): both sides scaled daily by min(1, sigma_target / sigma-hat_X), sigma-hat = trailing 60-day SD known at t-1"""
    j = pd.concat([ra.rename('a'), rb.rename('b')], axis=1, join='inner').sort_index()
    sa = j.a.rolling(60, min_periods=minp).std().shift(1); sb = j.b.rolling(60, min_periods=minp).std().shift(1)
    tg = np.minimum(sa, sb)
    ka = np.where(np.isfinite(sa) & np.isfinite(sb), np.where(sa > 0, np.minimum(1., tg / np.where(sa > 0, sa, 1.)), 1.), 1.)
    kb = np.where(np.isfinite(sa) & np.isfinite(sb), np.where(sb > 0, np.minimum(1., tg / np.where(sb > 0, sb, 1.)), 1.), 1.)
    out = pd.DataFrame(dict(a=j.a * ka, b=j.b * kb, ka=ka, kb=kb, ua=j.a, ub=j.b), index=j.index)
    return out[(out.index >= w0) & (out.index <= w1)]

def mets(r):
    r = np.asarray(r, float)
    if len(r) < 2: return dict(n=int(len(r)))
    return LS.metrics(r)

def dser(ra, rb): return np.minimum(rb, 0) ** 2 - np.minimum(ra, 0) ** 2

def cmp_cell(M, key, seed, boot=True):
    """metrics, paired bootstraps of Delta-CVaR and Delta-MaxDD, d_t and its fixed-b p for one matched-vol pair M (columns a, b)"""
    a = M.a.values; b = M.b.values
    out = dict(n=int(len(M)), first=str(M.index[0].date()), last=str(M.index[-1].date()), arm=mets(a), bench=mets(b), arm_unscaled=mets(M.ua.values), bench_unscaled=mets(M.ub.values),
               k_arm_mean=float(M.ka.mean()), k_bench_mean=float(M.kb.mean()), k_arm_lt1=float((M.ka < 1).mean()), k_bench_lt1=float((M.kb < 1).mean()))
    out['d_maxdd_pt'] = float(LS.maxdd(a) - LS.maxdd(b)); out['d_cvar_pt'] = float(LS.cvar(a) - LS.cvar(b)); out['d_cagr_pt'] = float(LS.cagr(a) - LS.cagr(b))
    ca, cb = LS.calmar(a), LS.calmar(b); out['d_calmar_pt'] = float(ca - cb) if np.isfinite(ca) and np.isfinite(cb) else None
    out['d_sharpe_pt'] = float(LS.sharpe(a) - LS.sharpe(b)) if np.std(a) > 0 and np.std(b) > 0 else None
    out['cumret_diff'] = float(np.prod(1 + a) - np.prod(1 + b))
    d = dser(a, b); out['_d'] = pd.Series(d, index=M.index)
    identical = float(np.abs(a - b).max()) == 0.
    out['identical'] = bool(identical)
    if identical:
        z = dict(est=0., se=0., t=None, p=1., ci90=(0., 0.), ci95=(0., 0.), block=None)
        out['dcvar'] = dict(z); out['dmaxdd'] = dict(z); out['d'] = dict(mean=0., t=None, p_one=1.)
        return out
    if boot:
        for nm, st in (('dcvar', 'cvar'), ('dmaxdd', 'maxdd')):
            pb = LS.paired_boot(a, b, st, B=B_BOOT, seed=seed, key=key)
            out[nm] = dict(est=pb['est'], se=pb['se'], t=pb['t'], p=pb['p'], ci90=pb['ci90'], ci95=pb['ci95'], block=pb['block'])
    if np.std(d) > 0:
        fb = LS.fixedb_t(d, key=key); out['d'] = dict(mean=fb['mean'], se=fb['se'], t=fb['t'], p_one=fb['p_one'], cv95=fb['cv95'])
    else: out['d'] = dict(mean=float(np.mean(d)), t=None, p_one=1.)
    return out

def orders_in(times, w0, w1):
    t = pd.DatetimeIndex(times)
    n = int(((t >= w0) & (t < w1 + DAY)).sum()); yrs = max(((w1 - w0).days + 1) / 365., 1e-9)
    return dict(orders=n, orders_yr=n / yrs)

# ===================================================================================================================== data providers
class Real:
    """real data: Binance klines (b10_data, cached), the engine, CEX.IO pairs, Bitstamp ETH/USD"""
    synthetic = False
    def __init__(self):
        self.eng = {}
    def load(self, end=END_IS, december=None):
        files = json.load(open(os.path.join(BD.CACHED, 'files.json')))
        fm = {b: {m: os.path.join(lib.DLCACHE, 'data.binance.vision', BD.month_name(b + 'USDT', m)) for m in ms} for b, ms in files.items()}
        raw = BD.load_raw(fm, end=end, december=december)
        return BD.assets_from_raw(raw, log=log)
    def december(self, bases): return BD.fetch_december(bases)
    def btc_close(self): return LE.engine_close()
    def idx(self): return LE.inputs()['I']['idx']
    def cex(self):
        try: return BD.cex_pairs()
        except Exception as e:                       # 2.1: a failed named download is recorded, no other source is substituted
            return dict(day=time.strftime('%Y-%m-%d', time.gmtime()), error=repr(e), file=None, sha256=None, n_pairs=0, usd_usdt_bases=None)
    def bitstamp_eth(self): return BD.bitstamp_ethusd()
    def engine(self, key, kind, ex, cap, start, r5=None):
        k = (kind, ex, float(cap), str(T(start).date()))
        if k in self.eng: lib.register().require(key); return self.eng[k]
        X = dict(minabs=MIN_USD, minbtc=MIN_UNITS['BTC']); kw = dict(short=0., no_rf=True)
        if kind == 'R5': X['f'] = replace_hook(r5, self.idx()); kw['share'] = 0.
        elif kind != 'V7ns': raise ValueError(kind)
        r = LE.run(ex, X=X, capital=cap, start=str(T(start).date()), key=key, min_rule='price', **kw)
        d = r['days']; d = d[d.index <= lib.LAST_FULL]; L = r['L']
        out = dict(value=d.value.astype(float), exposure=d.exposure.astype(float), order_times=pd.DatetimeIndex(L.time))
        self.eng[k] = out; return out

class Synth:
    """synthetic klines, engine paths, pair list and Bitstamp series for development (2.13): no real outcome is read"""
    synthetic = True
    def __init__(self, seed=7):
        self.seed = seed; self.rng = np.random.default_rng(seed); self.eng = {}
        self.days = drange('2011-08-18', '2026-12-08')
        z = self.rng.standard_t(3, len(self.days)) * .025; self.base = z
        self.btc = pd.Series(300 * np.exp(np.cumsum(lib.synthetic(z, n=len(self.days), seed=seed, mean_block=20) + .0012)), index=self.days)
    def _path(self, n, seed, drift, vol):
        x = lib.synthetic(self.base, n=n, seed=seed, mean_block=20) * vol / .025 + drift
        return np.exp(np.cumsum(x))
    def load(self, end=END_IS, december=None):
        rng = np.random.default_rng(self.seed + 1); raw = {}
        bdays = drange('2017-08-17', '2026-12-08')
        def tt(x): return x if isinstance(x, pd.Timestamp) and x.tzinfo is not None else T(x)
        def mk(b, d0, d1, lvl, vol, drift, seed, p0=10.):
            ix = bdays[(bdays >= tt(d0)) & (bdays <= tt(d1))]
            c = p0 * self._path(len(ix), seed, drift, vol)
            qv = np.exp(lvl + np.cumsum(rng.normal(0, .05, len(ix))) + rng.normal(0, .3, len(ix)))
            raw[b] = pd.DataFrame(dict(open=c, high=c * 1.02, low=c * .98, close=c, volume=qv / c, quote_volume=qv, trades=100), index=ix)
        mk('BTC', '2017-08-17', '2026-12-08', 20.5, .035, .001, 11, 4000.)
        mk('ETH', '2017-08-17', '2026-12-08', 19.8, .045, .001, 12, 300.)
        for i in range(48):
            d0 = bdays[rng.integers(0, 2400)]; dur = int(rng.integers(200, 3300)); d1 = min(d0 + pd.Timedelta(days=dur), bdays[-1])
            mk(f'C{i:02d}', d0, d1, rng.uniform(13., 19.5), rng.uniform(.04, .09), rng.normal(0., .001), 100 + i, float(rng.uniform(.1, 50)))
        # a split (60-day gap) and a rename (continuous) and a stablecoin-like coin
        x = raw['C03']; raw['C03'] = x[(x.index < T('2020-05-01')) | (x.index > T('2020-07-01'))]
        mk('MATIC', '2019-05-01', '2024-09-10', 19., .06, .001, 201, .02); mk('POL', '2024-09-13', '2026-12-08', 19., .06, .0, 202, float(raw['MATIC'].close.iloc[-1]))
        mk('STBL', '2019-01-01', '2026-12-08', 19.5, .001, 0., 203, 1.)
        for b in list(raw):
            if end is not None: raw[b] = raw[b][raw[b].index <= T(end)]
            if not len(raw[b]): del raw[b]
        return BD.assets_from_raw(raw, log=log)
    def december(self, bases): return {}
    def btc_close(self): return self.btc[self.btc.index <= lib.LAST_FULL]
    def idx(self): return self.days
    def cex(self):
        return dict(day='synthetic', file=None, sha256=None, n_pairs=20, usd_usdt_bases=['BTC', 'ETH', 'POL', 'C01', 'C02', 'C05', 'C07', 'C11', 'C13', 'C17', 'C19', 'C23', 'C29', 'C31'])
    def bitstamp_eth(self):
        return None
    def engine(self, key, kind, ex, cap, start, r5=None):
        lib.register().require(key)
        k = (kind, ex, float(cap), str(T(start).date()))
        if k in self.eng: return self.eng[k]
        h = abs(hash(k)) % (2 ** 31)
        ix = self.days[(self.days >= T(start) - DAY) & (self.days <= lib.LAST_FULL)]
        r = lib.synthetic(self.base, n=len(ix), seed=self.seed + (3 if kind == 'R5' else 0), mean_block=20) * .8 + lib.synthetic(self.base, n=len(ix), seed=h, mean_block=20) * .15
        r = r + .0008 - (.0025 if ex == 'cex25' else 0.) / 30; r[0] = 0.
        v = pd.Series(cap * np.cumprod(1 + r), index=ix)
        rng = np.random.default_rng(h); ot = ix[rng.random(len(ix)) < .15]
        out = dict(value=v, exposure=pd.Series(np.clip(rng.random(len(ix)), 0, 1), index=ix), order_times=pd.DatetimeIndex(ot))
        self.eng[k] = out; return out

# ===================================================================================================================== B10.1
def b101(btc_c, eth_c, end=END_IS):
    """D-B10-17: rho, tail co-exceedance by BTC-down / BTC-up months, Sharpe, the rho-formula gain; gross close-to-close rule returns"""
    rb5 = r5_donch_ens(btc_c); re5 = r5_donch_ens(eth_c)
    days = drange(max(rb5.first_valid_index(), re5.first_valid_index()) + DAY, end)
    def rule_ret(c, s):
        c2 = c.reindex(drange(c.index[0], end)).ffill(); s2 = s.reindex(c2.index).ffill()
        return (s2.shift(1) * c2.pct_change()).reindex(days)
    xb = rule_ret(btc_c, rb5); xe = rule_ret(eth_c, re5)
    j = pd.concat([xb.rename('btc'), xe.rename('eth')], axis=1).dropna()
    rho = float(j.btc.corr(j.eth)); A = 365.
    sb = float(j.btc.mean() / j.btc.std() * np.sqrt(A)); se = float(j.eth.mean() / j.eth.std() * np.sqrt(A))
    qb_lo, qe_lo = j.btc.quantile(.05), j.eth.quantile(.05); qb_hi, qe_hi = j.btc.quantile(.95), j.eth.quantile(.95)
    bclose = btc_c.reindex(drange(btc_c.index[0], end)).ffill()
    mret = bclose.resample('ME').last().pct_change()
    mon = pd.Series(j.index.to_period('M'), index=j.index)
    mr = {p: v for p, v in zip(mret.index.to_period('M'), mret.values)}
    down = mon.map(lambda p: mr.get(p, np.nan) < 0); up = mon.map(lambda p: mr.get(p, np.nan) > 0)
    def coex(mask):
        jj = j[mask.values]
        lo = jj[jj.btc <= qb_lo]; hi = jj[jj.btc >= qb_hi]
        return dict(days=int(len(jj)), rho=float(jj.btc.corr(jj.eth)) if len(jj) > 5 else None,
                    lower_btc_tail_days=int(len(lo)), lower_coexceed=float((lo.eth <= qe_lo).mean()) if len(lo) else None,
                    upper_btc_tail_days=int(len(hi)), upper_coexceed=float((hi.eth >= qe_hi).mean()) if len(hi) else None)
    both_in = j[(j.btc != 0) & (j.eth != 0)]
    opt = math.sqrt(max((sb ** 2 + se ** 2 - 2 * rho * sb * se) / (1 - rho ** 2), 0.)) if abs(rho) < 1 else None
    mu = np.array([j.btc.mean(), j.eth.mean()]); sd = np.array([j.btc.std(), j.eth.std()]); w = np.array([.5, .5])
    mix = float(w @ mu / math.sqrt(w[0] ** 2 * sd[0] ** 2 + w[1] ** 2 * sd[1] ** 2 + 2 * w[0] * w[1] * rho * sd[0] * sd[1]) * np.sqrt(A))
    gate_rho = rho >= .85; gate_s = se < rho * sb
    return dict(first=str(j.index[0].date()), last=str(j.index[-1].date()), n=int(len(j)), rho=rho, rho_both_invested=float(both_in.btc.corr(both_in.eth)) if len(both_in) > 5 else None,
                days_both_invested=int(len(both_in)), sharpe_btc=sb, sharpe_eth=se, exposure_btc=float(rb5.reindex(j.index).mean()), exposure_eth=float(re5.reindex(j.index).mean()),
                q05=dict(btc=float(qb_lo), eth=float(qe_lo)), q95=dict(btc=float(qb_hi), eth=float(qe_hi)),
                all=coex(pd.Series(True, index=j.index)), btc_down_months=coex(down), btc_up_months=coex(up),
                predicted=dict(opt_sharpe=opt, opt_gain_vs_btc=(opt - sb) if opt is not None else None, mix5050_sharpe=mix, mix5050_gain_vs_btc=mix - sb,
                               equal_sharpe_factor=math.sqrt(2 / (1 + rho))),
                gate=dict(rho_ge_085=bool(gate_rho), s_eth_lt_rho_s_btc=bool(gate_s), rho_x_s_btc=rho * sb, open=not (gate_rho or gate_s)),
                r5_first=dict(btc=str(rb5.first_valid_index().date()), eth=str(re5.first_valid_index().date())))

# ===================================================================================================================== B10.2
def b102_windows(eth_r5):
    d0 = eth_r5.first_valid_index()
    return {'S1': dict(run=d0, w0=d0 + DAY, w1=T('2021-12-31')), 'S2': dict(run=S2W[0] - pd.Timedelta(days=WARM), w0=S2W[0], w1=S2W[1])}

def b102(P, K, btc_c, eth_c, eth_bs=None, windows_extra=None):
    """the two arms at 250 / 1,000 USD (pass) and 85 USD (feasibility), both fees, S1 and S2 (and S3 when called with windows_extra)"""
    rb5 = r5_donch_ens(btc_c); re5 = r5_donch_ens(eth_c)
    W = b102_windows(re5) if windows_extra is None else windows_extra
    res = dict(windows={w: {k: str(v.date()) for k, v in d.items()} for w, d in W.items()}, cells={}, sens={}, cross={})
    for w, d in W.items():
        for cap in CAPS102 + FEAS102:
            for fk, fd in FEES.items():
                eh = single_sleeve(eth_c, re5, d['run'], d['w1'], cap / 2., fd['fee'], SLIP, MIN_UNITS['ETH'])
                r_e = ret_of(eh['value'])
                for arm, kind in (('B10.2-D', 'R5'), ('B10.2-V', 'V7ns')):
                    key = K[arm]
                    half = P.engine(key, kind, fd['ex'], cap / 2., d['run'], r5=rb5); full = P.engine(key, kind, fd['ex'], cap, d['run'], r5=rb5)
                    vh = half['value']; vh = vh[vh.index <= d['w1']]; vf = full['value']; vf = vf[vf.index <= d['w1']]
                    r_h = ret_of(vh); r_f = ret_of(vf)
                    j = pd.concat([r_h.rename('h'), r_e.rename('e')], axis=1, join='inner')
                    r_arm = .5 * j.h + .5 * j.e
                    M = matched(r_arm, r_f, d['w0'], d['w1'])
                    c = cmp_cell(M, key, SEEDS['B10.2'], boot=cap in CAPS102)
                    c['turnover'] = dict(arm_btc_half=orders_in(half['order_times'], d['w0'], d['w1']), arm_eth_half=dict(orders=int(eh['cnt']['orders']), skipped_min=int(eh['cnt']['skipped_min'])),
                                         bench=orders_in(full['order_times'], d['w0'], d['w1']))
                    c['eth_half_exposure_mean'] = float(eh['invested'][(eh['invested'].index >= d['w0'])].mean())
                    c['feasibility_only'] = cap not in CAPS102
                    res['cells'][(arm, cap, fk, w)] = c
                    if cap == 1000. and fk == 'f0':
                        # D-B10-5 sensitivity: two never-rebalanced halves (sum of values), descriptive
                        ve = eh['value']; vs = pd.concat([vh.rename('h'), ve.rename('e')], axis=1, join='inner').sum(1)
                        Ms = matched(ret_of(vs), r_f, d['w0'], d['w1']); a, b = Ms.a.values, Ms.b.values
                        res['sens'][(arm, w)] = dict(d_cvar_pt=float(LS.cvar(a) - LS.cvar(b)), d_maxdd_pt=float(LS.maxdd(a) - LS.maxdd(b)), d_cagr_pt=float(LS.cagr(a) - LS.cagr(b)))
                        if eth_bs is not None and windows_extra is None:
                            rbs = r5_donch_ens(eth_bs)
                            if rbs.first_valid_index() is not None and rbs.first_valid_index() <= d['run']:
                                eb = single_sleeve(eth_bs, rbs, d['run'], d['w1'], cap / 2., fd['fee'], SLIP, MIN_UNITS['ETH'])
                                jb = pd.concat([r_h.rename('h'), ret_of(eb['value']).rename('e')], axis=1, join='inner')
                                Mb = matched(.5 * jb.h + .5 * jb.e, r_f, d['w0'], d['w1']); a, b = Mb.a.values, Mb.b.values
                                res['cross'][(arm, w)] = dict(d_cvar_pt=float(LS.cvar(a) - LS.cvar(b)), d_maxdd_pt=float(LS.maxdd(a) - LS.maxdd(b)), d_cagr_pt=float(LS.cagr(a) - LS.cagr(b)), n=int(len(Mb)))
                            else: res['cross'][(arm, w)] = dict(note='Bitstamp ETH R5 not defined at the run start')
    return res

def own_102(c):
    dm, dc = c['dmaxdd'], c['dcvar']
    cond = dict(maxdd_3pts=bool(c['d_maxdd_pt'] >= .03), maxdd_ci=bool(dm['ci95'][0] > 0),
                cvar_better=bool(dc['est'] > 0), cvar_p=bool(dc['p'] < .05), cvar_t=bool(dc['t'] is not None and np.isfinite(dc['t']) and dc['t'] >= 3.8),
                cagr_ni=bool(c['d_cagr_pt'] >= -.01))
    return cond, all(cond.values())

# ===================================================================================================================== B10.3: universe and basket
class Universe:
    """panels of closes and quote volumes over every asset id; eligibility, schedules and exit masks (D-B10-12, -13)"""
    def __init__(self, assets, names, cex_bases, end):
        self.ids = sorted(assets); self.names = names
        self.days = drange('2017-08-17', end)
        self.C = pd.DataFrame({a: assets[a].close for a in self.ids}).reindex(self.days)
        self.QV = pd.DataFrame({a: assets[a].quote_volume for a in self.ids}).reindex(self.days)
        self.med = self.QV.rolling(30, min_periods=15).median()
        self.mv = self.C.pct_change(fill_method=None).abs().rolling(30, min_periods=15).median()
        self.first = pd.Series({a: assets[a].index[0] for a in self.ids}); self.last = pd.Series({a: assets[a].index[-1] for a in self.ids})
        self.cex = set(cex_bases or ()); self.in_u2 = pd.Series({a: any(n in self.cex for n in names[a]) for a in self.ids})
        self.col = {a: i for i, a in enumerate(self.ids)}
        listed = (self.days.values[:, None] - self.first.values[None, :]) >= np.timedelta64(365, 'D')
        self.elig_base = pd.DataFrame(listed, index=self.days, columns=self.ids) & self.C.notna() & (self.med >= 2e6) & (self.mv >= .005)
        self.exitm = ((self.med < 1e6) | (self.mv < .005)).fillna(False)
        self.minu = np.array([MIN_UNITS.get(names[a][0], 0.) if names[a][0] in MIN_UNITS else 0. for a in self.ids])
        self._sig = {}
    def members(self, t, N, universe):
        e = self.elig_base.loc[t]
        if universe == 'U2': e = e & self.in_u2
        cand = self.med.loc[t][e[e].index]
        return list(cand.sort_values(ascending=False, kind='mergesort').index[:N])
    def rebal_days(self, run, w1, freq):
        ds = self.days[(self.days >= run) & (self.days <= w1)]
        if freq == 'monthly': r = ds[ds.is_month_end]
        elif freq == 'weekly': r = ds[ds.dayofweek == 6]
        else: raise ValueError(freq)
        return sorted(set([ds[0]] + list(r)))
    def schedule(self, run, w1, N, universe, freq):
        return {t: self.members(t, N, universe) for t in self.rebal_days(run, w1, freq)}
    def signal(self, a):
        if a not in self._sig:
            c = self.C[a].dropna(); self._sig[a] = zar_combo_a(c).reindex(self.days)
        return self._sig[a]

def basket(Uv, run, w1, N, universe, freq, capital, fee, hs=HS_STRESS):
    sch = Uv.schedule(run, w1, N, universe, freq)
    used = sorted(set(a for m in sch.values() for a in m))
    days = Uv.days[(Uv.days >= run) & (Uv.days <= w1)]
    if not used:
        df = pd.DataFrame(dict(value=capital, cash=capital, members=0, invested=0.), index=days)
        return dict(value=with_initial(df, capital), df=df, cnt=dict(orders=0, skipped_min=0), schedule={str(k.date()): v for k, v in sch.items()}, used=[])
    cols = {a: i for i, a in enumerate(used)}
    P = Uv.C.loc[days, used].values.astype(float)
    S = np.round(np.column_stack([Uv.signal(a).reindex(days).values for a in used]).astype(float), 2)
    X = Uv.exitm.loc[days, used].values
    lastd = np.array([int(np.searchsorted(days, Uv.last[a])) if Uv.last[a] <= days[-1] else len(days) + 10 for a in used])
    lastd = np.where(np.array([Uv.last[a] < days[-1] for a in used]), lastd, len(days) + 10)
    di = {t: i for i, t in enumerate(days)}
    sched = {di[t]: [cols[a] for a in m] for t, m in sch.items()}
    minu = np.array([MIN_UNITS.get(Uv.names[a][0], 0.) for a in used])
    df, cnt = sim_book(days, P, S, sched, N, capital, fee, hs, minu, exitm=X, lastday=lastd)
    return dict(value=with_initial(df, capital), df=df, cnt=cnt, schedule={str(k.date()): v for k, v in sch.items()}, used=used)

def b103_windows():
    return {w: dict(run=a - pd.Timedelta(days=WARM), w0=a, w1=b) for w, (a, b) in W103.items()}

def b103(P, K, Uv, W=None, specs=True, feas=True, unis=('U1', 'U2')):
    key = K['B10.3']; W = W or b103_windows()
    res = dict(windows={w: {k: str(v.date()) for k, v in d.items()} for w, d in W.items()}, cells={}, sub={}, spec={}, feas={}, membership={})
    for w, d in W.items():
        for fk, fd in FEES.items():
            for cap in CAPS103 + (FEAS103 if feas else ()):
                bench = P.engine(K['infra'], 'V7ns', fd['ex'], cap, d['run'])
                vb = bench['value']; vb = vb[vb.index <= d['w1']]; r_b = ret_of(vb)
                for uni in unis:
                    bk = basket(Uv, d['run'], d['w1'], MAIN_SPEC[0], uni, MAIN_SPEC[1], cap, fd['fee'])
                    M = matched(ret_of(bk['value']), r_b, d['w0'], d['w1'])
                    main = cap in CAPS103
                    c = cmp_cell(M, key, SEEDS['B10.3'], boot=main)
                    inw = bk['df'][bk['df'].index >= d['w0']]
                    c['basket'] = dict(members_mean=float(inw.members.mean()), invested_mean=float(inw.invested.mean()), orders=int(bk['cnt']['orders']), skipped_min=int(bk['cnt']['skipped_min']),
                                       exits=int(bk['cnt'].get('exits', 0)), delist_exits=int(bk['cnt'].get('delist_exits', 0)), fees=float(bk['cnt'].get('fees', 0.)), spread=float(bk['cnt'].get('spread', 0.)),
                                       used=len(bk['used']))
                    c['turnover'] = dict(bench=orders_in(bench['order_times'], d['w0'], d['w1']), arm_orders=int(bk['cnt']['orders']))
                    c['feasibility_only'] = not main
                    if main:
                        res['cells'][(uni, fk, w)] = c
                        if fk == 'f0': res['membership'][(uni, w)] = bk['schedule']
                        if w == 'S2':
                            for sp, (a, b) in SUB103.items():
                                Ms = M[(M.index >= a) & (M.index <= b)]; x, y = Ms.a.values, Ms.b.values
                                res['sub'][(uni, fk, sp)] = dict(n=int(len(Ms)), d_cvar_pt=float(LS.cvar(x) - LS.cvar(y)), cumret_diff=float(np.prod(1 + x) - np.prod(1 + y)),
                                                                 arm=mets(x), bench=mets(y))
                    else:
                        c.pop('_d', None); res['feas'][(uni, cap, fk, w)] = c
                    if main and specs:
                        for sp in SPECS:
                            if sp == MAIN_SPEC: res['spec'][(uni, fk, w, f'N{sp[0]}-{sp[1]}')] = dict(d_cvar_pt=c['d_cvar_pt'], d_calmar_pt=c['d_calmar_pt'], main=True); continue
                            bs = basket(Uv, d['run'], d['w1'], sp[0], uni, sp[1], cap, fd['fee'])
                            Mp = matched(ret_of(bs['value']), r_b, d['w0'], d['w1']); x, y = Mp.a.values, Mp.b.values
                            ca, cb = LS.calmar(x), LS.calmar(y)
                            res['spec'][(uni, fk, w, f'N{sp[0]}-{sp[1]}')] = dict(d_cvar_pt=float(LS.cvar(x) - LS.cvar(y)), d_calmar_pt=float(ca - cb) if np.isfinite(ca) and np.isfinite(cb) else None, main=False)
    return res

def own_103(c):
    dc = c['dcvar']
    cond = dict(calmar_02=bool(c['d_calmar_pt'] is not None and c['d_calmar_pt'] >= .2), maxdd_no_worse=bool(c['d_maxdd_pt'] >= 0),
                cvar_better=bool(dc['est'] > 0), cvar_p=bool(dc['p'] < .05), cvar_t=bool(dc['t'] is not None and np.isfinite(dc['t']) and dc['t'] >= 3.8))
    return cond, all(cond.values())

def sub_check(R103):
    """D-B10-14: not negative against V7ns in both stress subperiods (Delta-CVaR and cumulative return difference >= 0), every cell"""
    return all(v['d_cvar_pt'] >= 0 and v['cumret_diff'] >= 0 for v in R103['sub'].values())

def spec_check(R103):
    return all(v['ok'] for v in R103['spec_curve'].values())

def spec_curve(R103):
    out = {}
    for uni in ('U1', 'U2'):
        for fk in FEES:
            for w in W103:
                rows = {k[3]: v for k, v in R103['spec'].items() if k[:3] == (uni, fk, w)}
                main = rows.get(f'N{MAIN_SPEC[0]}-{MAIN_SPEC[1]}', {}).get('d_cvar_pt')
                if main is None or not rows: continue
                sg = np.sign(main); same = [np.sign(v['d_cvar_pt']) == sg and sg != 0 for v in rows.values()]
                out[(uni, fk, w)] = dict(n=len(rows), same_sign=int(sum(same)), share=float(np.mean(same)), ok=bool(np.mean(same) >= .7), main_sign=int(sg))
    return out

# ===================================================================================================================== family F-MULTI
def family(cellsets, K, power):
    """cellsets: {arm: {(cell id): cell}} with cell id ending in the window; D-B10-15"""
    arms = sorted(cellsets); fam = dict(windows={}, arms={a: {} for a in arms})
    key = K['B10.3']
    for w in ('S1', 'S2'):
        cols = {}
        for a in arms:
            for cid, c in cellsets[a].items():
                if cid[-1] == w: cols[f'{a}|' + '|'.join(str(int(x)) if isinstance(x, float) else str(x) for x in cid[:-1])] = c['_d']
        D = pd.concat(cols, axis=1).sort_index()
        r = dict(cells=list(D.columns), days=int(D.shape[0]), first=str(D.index[0].date()), last=str(D.index[-1].date()))
        if np.nanstd(D.values) > 0:
            sp = LS.spa(D.values, B=B_BOOT, seed=SEEDS['family'], key=key); r['spa'] = dict(p=sp['p'], p_lower=sp['p_lower'], p_upper=sp['p_upper'], T=sp['T'], block=sp['block'])
            sm = LS.stepm(D, B=B_BOOT, seed=SEEDS['family'], key=key); r['stepm'] = {n: dict(t=float(t), p_adj=float(p)) for n, t, p in zip(sm['names'], sm['t'], sm['p_adj'])}
        else: r['spa'] = dict(p=1., note='all d_t identically zero'); r['stepm'] = {}
        pw = []
        for a in arms:
            ps = [c['d']['p_one'] for cid, c in cellsets[a].items() if cid[-1] == w]
            pw.append(max(ps) if ps else 1.)
        hp = LS.holm(pw)
        for a, p_, h in zip(arms, pw, hp): fam['arms'][a][w] = dict(p_iut=float(p_), holm=float(h))
        fam['windows'][w] = r
    for a in arms:
        o = fam['arms'][a]; spa_ok = all(fam['windows'][w]['spa']['p'] < .10 for w in ('S1', 'S2')); hb = max(o[w]['holm'] for w in ('S1', 'S2'))
        sm = [v['p_adj'] for w in ('S1', 'S2') for n, v in fam['windows'][w]['stepm'].items() if n.startswith(a + '|')]
        o.update(spa_ok=bool(spa_ok), holm_max=float(hb), stepm_max=float(max(sm)) if sm else 1., met=bool(spa_ok and hb < .05))
    REG = lib.register(); N = REG.T.count('F-MULTI'); fam['dsr_N'] = int(N)
    mm = {}; srs = []
    for a in arms:
        for cid, c in cellsets[a].items():
            if cid[-1] != 'S2': continue
            d = c['_d'].values; m_ = LS.sr_moments(d) if np.std(d) > 0 else dict(sr=0., skew=0., kurt=3., n=len(d)); mm[(a, cid)] = m_; srs.append(m_['sr'])
    for (a, cid), m_ in mm.items():
        vs = LS.var_sr_floor(srs, m_['n']); dv = LS.dsr(m_['sr'], m_['n'], N, m_['skew'], m_['kurt'], vs)
        fam['arms'][a].setdefault('dsr', {})['|'.join(str(int(x)) if isinstance(x, float) else str(x) for x in cid)] = dict(dsr=dv, sr=m_['sr'], n=m_['n'], skew=m_['skew'], kurt=m_['kurt'], var_sr=vs)
    for a in arms:
        ds = fam['arms'][a].get('dsr', {}); fam['arms'][a]['dsr_ok'] = bool(ds) and all((v['dsr'] or 0) >= .95 for v in ds.values())
        fam['arms'][a]['label'] = power.get(a, {}).get('label'); fam['arms'][a]['power'] = power.get(a, {}).get('power_at_delta')
    return fam

# ===================================================================================================================== B10.4 (conditional)
def lots_value(coin, px):
    return MIN_UNITS[coin] * px if coin in MIN_UNITS else MIN_USD

def b104(weights, prices, coins, capitals=(250., 1000.), hs=SLIP):
    """D-B10-20: weights (D, k) unrounded target fractions of equity known at each close; prices (D, k); returns TE and Sharpe of the naive
    and greedy integer books against the unrounded book, per capital"""
    days = weights.index; W = weights.values; Pm = prices.reindex(days).ffill().values
    R = np.vstack([np.zeros(Pm.shape[1]), Pm[1:] / Pm[:-1] - 1]); R = np.nan_to_num(R)
    ideal = np.r_[0., np.nansum(W[:-1] * R[1:], 1)]
    out = {}
    for cap in capitals:
        res = {}
        for mode in ('naive', 'greedy'):
            cash = cap; units = np.zeros(len(coins)); V = np.empty(len(days))
            for t in range(len(days)):
                px = Pm[t]; val = cash + np.nansum(units * px)
                lotv = np.array([lots_value(c, px[i]) for i, c in enumerate(coins)])
                tgt_val = np.nan_to_num(W[t]) * val
                if mode == 'naive':
                    n_lots = np.round(tgt_val / lotv)
                else:
                    lo = max(0, t - 60); C_ = np.cov(R[lo + 1:t + 1].T) if t - lo >= 20 else np.diag(np.full(len(coins), 1e-3))
                    C_ = np.atleast_2d(C_); n_lots = np.zeros(len(coins)); wt = np.nan_to_num(W[t]); dl = lotv / val
                    x = -wt.copy(); spent = 0.
                    while True:
                        g = 2 * dl * (C_ @ x) + dl ** 2 * np.diag(C_)       # change of (w - w*)' C (w - w*) when one lot of coin i is added
                        g = np.where(spent + lotv <= val, g, np.inf)
                        i = int(np.argmin(g))
                        if not g[i] < -1e-18: break
                        n_lots[i] += 1; x[i] += dl[i]; spent += lotv[i]
                want = n_lots * lotv / np.where(px > 0, px, np.nan)
                want = np.nan_to_num(want)
                d = want - units
                for i in range(len(coins)):
                    if abs(d[i]) * px[i] < lotv[i] * .5: continue
                    if d[i] > 0:
                        q = min(d[i] * px[i], max(cash, 0.)); units[i] += q / (px[i] * (1 + hs)); cash -= q
                    else:
                        pr = -d[i] * px[i] * (1 - hs); units[i] += d[i]; cash += pr
                V[t] = cash + np.nansum(units * px)
            r = pd.Series(V, index=days).pct_change().fillna(0.).values
            diff = r - ideal
            res[mode] = dict(te_ann=float(np.std(diff[1:], ddof=1) * np.sqrt(365)), sharpe=float(LS.sharpe(r[1:])) if np.std(r[1:]) > 0 else None)
        g, n = res['greedy'], res['naive']
        res['rule'] = dict(te_cut=bool(g['te_ann'] <= .7 * n['te_ann']), sharpe_within=bool(g['sharpe'] is not None and n['sharpe'] is not None and abs(g['sharpe'] - n['sharpe']) <= .05))
        res['rule']['greedy_adopted'] = bool(res['rule']['te_cut'] and res['rule']['sharpe_within'])
        out[cap] = res
    return out

# ===================================================================================================================== registration
def arm_config(arm):
    i = ARM_INFO[arm]
    return dict(batch='B10', arm=arm, entry=i['entry'], hyp=i['hyp'], seed=SEEDS[i['entry']], boot=B_BOOT, caps102=CAPS102, caps103=CAPS103, fees=FEES, slip=SLIP,
                hs_stress=HS_STRESS, band=BAND, min_usd=MIN_USD, min_units=MIN_UNITS, warm=WARM, specs=SPECS, prereg=lib.check_prereg())

def register_arm(REG, arm):
    i = ARM_INFO[arm]
    return REG.register(i['family'], f'{arm} {i["hyp"]}: batch B10 (multi-asset trend at matched risk)', arm_config(arm), ('2017-08-17', '2026-12-08'), code_files())

def register_infra(REG):
    return REG.register('infrastructure', 'batch B10: data build (Binance klines, splits and joins, universes, CEX.IO pairs) and the V7ns benchmark engine runs per window (not a hypothesis test)',
                        dict(batch='B10', stage='infra', prereg=lib.check_prereg()), ('2017-08-17', '2026-12-08'), code_files(), kind='research', note='infrastructure of batch B10 (D-L7 convention)')

def load_power():
    p = pd.read_csv(os.path.join(lib.OUT, 'power.csv')); p = p[p.kind == 'arm']
    return {r.arm: dict(label=r.label, power_at_delta=float(r.power_at_delta), delta=float(r.delta_star), power_noise_half=float(r.power_noise_half) if pd.notna(r.power_noise_half) else None,
                        power_noise_zero=float(r.power_noise_zero) if pd.notna(r.power_noise_zero) else None) for r in p.itertuples() if str(r.arm).startswith('B10')}

# ===================================================================================================================== compute
def compute(P, REG, K):
    t0 = time.time(); res = dict(synthetic=P.synthetic)
    # data (splits and joins printed before any result)
    assets, names, splits, joins = P.load(end=END_IS)
    res['data'] = dict(n_assets=len(assets), n_symbols=len(set(n for v in names.values() for n in v)), splits=splits, joins=joins,
                       candidates=len(U.candidates()[0]), excluded={k: v for k, v in U.EXCLUDED.items()})
    for s in splits: log('split', s['symbol'], s['prev_id'], '->', s['asset_id'], s['prev_last'], s['first'], s['reason'])
    for j in joins: log('join' if j.get('joined') else 'no join', j['old'], '->', j['new'], j.get('reason'))
    cexi = P.cex(); res['cex'] = {k: v for k, v in cexi.items()}
    btc_c = P.btc_close(); btc_is = btc_c[btc_c.index <= END_IS]
    eth_id = max((a for a in assets if a.startswith('ETHUSDT#')), key=lambda a: len(assets[a]))
    eth_c = assets[eth_id].close; res['data']['eth_id'] = eth_id; res['data']['eth_first'] = str(eth_c.index[0].date())
    eth_bs = P.bitstamp_eth()
    if eth_bs is not None:
        eth_bs = eth_bs.close[eth_bs.index <= END_IS]; res['data']['bitstamp_eth_first'] = str(eth_bs.index[0].date())
        jj = pd.concat([eth_c.pct_change().rename('bn'), eth_bs.pct_change().rename('bs')], axis=1).dropna(); res['data']['eth_binance_bitstamp_corr'] = float(jj.bn.corr(jj.bs))
    log('data ready', len(assets), 'assets', round(time.time() - t0), 's')
    # B10.1
    res['B101'] = b101(btc_is, eth_c)
    if eth_bs is not None:
        try: res['B101_bitstamp'] = b101(btc_is, eth_bs)
        except Exception as e: res['B101_bitstamp'] = dict(error=str(e))
    gate_open = res['B101']['gate']['open']
    REG.update(K['B10.1'], 'ran', n=res['B101']['n'], note=f"rho {res['B101']['rho']:.3f}; S_BTC {res['B101']['sharpe_btc']:.2f}; S_ETH {res['B101']['sharpe_eth']:.2f}")
    REG.update(K['B10.1'], 'passed' if gate_open else 'failed', n=res['B101']['n'], note='gate open: B10.2 runs' if gate_open else 'gate closed: B10.2 not run (both trials saved)')
    log('B10.1 done; gate', 'open' if gate_open else 'closed')
    power = load_power(); res['power'] = power
    cellsets = {}
    if gate_open:
        for a in ('B10.2-D', 'B10.2-V'): K[a] = register_arm(REG, a)
        res['B102'] = b102(P, K, btc_is, eth_c, eth_bs)
        for a in ('B10.2-D', 'B10.2-V'):
            cs = {k[1:]: v for k, v in res['B102']['cells'].items() if k[0] == a and k[1] in CAPS102}
            for v in cs.values(): v['own'], v['own_ok'] = own_102(v)
            cellsets[a] = cs
        log('B10.2 done', round(time.time() - t0), 's')
    else:
        res['B102'] = dict(status='not run: gate', note='B10.1: rho >= 0.85 or S_ETH < rho x S_BTC; both trials saved (not registered)')
    Uv = Universe(assets, names, cexi['usd_usdt_bases'], END_IS); res['_Uv'] = Uv
    res['universe'] = dict(n_ids=len(Uv.ids), n_u2=int(Uv.in_u2.sum()), u2_ids=sorted(a for a in Uv.ids if Uv.in_u2[a]))
    unis = ('U1', 'U2') if cexi.get('usd_usdt_bases') else ('U1',)
    res['B103'] = b103(P, K, Uv, unis=unis); res['B103']['universes'] = list(unis)
    cs = dict(res['B103']['cells'])
    for v in cs.values(): v['own'], v['own_ok'] = own_103(v)
    cellsets['B10.3'] = cs
    res['B103']['spec_curve'] = spec_curve(res['B103'])
    log('B10.3 done', round(time.time() - t0), 's')
    FAM = family(cellsets, K, power); res['FAM'] = FAM
    # verdicts on S1 / S2
    V = {}
    for a, cs in cellsets.items():
        own = {'|'.join(str(int(x)) if isinstance(x, float) else str(x) for x in cid): c['own_ok'] for cid, c in cs.items()}
        own_ok = all(own.values()); fo = FAM['arms'][a]; fam_ok = fo['met']
        dsr_need = a in ('B10.2-V', 'B10.3'); dsr_ok = fo['dsr_ok'] or not dsr_need
        sub_ok = True; spec_ok = True
        u2_missing = False
        if a == 'B10.3':
            sub_ok = sub_check(res['B103']); spec_ok = spec_check(res['B103']); u2_missing = 'U2' not in res['B103']['universes']
        V[a] = dict(own=own, own_ok=own_ok, family_ok=fam_ok, dsr_needed=dsr_need, dsr_ok=dsr_ok, sub_ok=sub_ok, spec_ok=spec_ok, u2_missing=u2_missing,
                    s1s2_ok=bool(own_ok and fam_ok and dsr_ok and sub_ok and not u2_missing), label=power.get(a, {}).get('label'), power=power.get(a, {}).get('power_at_delta'))
    # S3 only for an arm that meets every S1 / S2 condition (D-B10-16)
    s3_arms = [a for a, v in V.items() if v['s1s2_ok']]
    res['S3'] = dict(read=bool(s3_arms), arms=s3_arms)
    if s3_arms:
        REG.vault_open('B10'); log('S3 read for', s3_arms)
        w3 = dict(run=S3W[0] - pd.Timedelta(days=WARM), w0=S3W[0], w1=S3W[1])
        dec = None
        if any(a.startswith('B10.2') for a in s3_arms) or 'B10.3' in s3_arms:
            bases = sorted(set(n for v in names.values() for n in v)); dec = P.december(bases)
        assets3, names3, _, _ = P.load(end=lib.LAST_FULL, december=dec)
        eth3 = assets3[max((x for x in assets3 if x.startswith('ETHUSDT#')), key=lambda x: len(assets3[x]))].close
        if any(a.startswith('B10.2') for a in s3_arms):
            R3 = b102(P, K, btc_c, eth3, None, windows_extra={'S3': w3})
            for a in s3_arms:
                if a.startswith('B10.2'):
                    cells = {k[1:]: v for k, v in R3['cells'].items() if k[0] == a and k[1] in CAPS102}
                    res['S3'][a] = s3_verdict(cells)
        if 'B10.3' in s3_arms:
            U3 = Universe(assets3, names3, cexi['usd_usdt_bases'], lib.LAST_FULL)
            R3 = b103(P, K, U3, W={'S3': w3}, specs=False, feas=False, unis=tuple(res['B103']['universes']))
            res['S3']['B10.3'] = s3_verdict(R3['cells'])
    for a, v in V.items():
        s3 = res['S3'].get(a)
        s3_ok = (s3 is not None) and not s3['killed']
        passed = v['s1s2_ok'] and s3_ok and v['spec_ok']
        notes = []
        if not v['own_ok']: notes.append('own rule not met in ' + ', '.join(k for k, x in v['own'].items() if not x))
        if not v['family_ok']: notes.append('F-MULTI gate not met (SPA p < 0.10 in S1 and S2: %s; Holm max %.3f)' % (FAM['arms'][a]['spa_ok'], FAM['arms'][a]['holm_max']))
        if not v['dsr_ok']: notes.append('DSR < 0.95')
        if not v['sub_ok']: notes.append('negative against V7ns in a stress subperiod')
        if v.get('u2_missing'): notes.append('not testable in U2: the CEX.IO pair list could not be downloaded (2.1: recorded, no other source substituted); a pass needs both universes')
        if v['s1s2_ok'] and not s3_ok: notes.append('killed by S3 (2.3)')
        if v['s1s2_ok'] and not v['spec_ok']: notes.append('specification curve below 70% same sign (2.11 d)')
        v.update(s3=s3, s3_ok=s3_ok if v['s1s2_ok'] else None, status='passed' if passed else 'failed', notes=notes)
    res['V'] = V
    # B10.4 (conditional)
    passed = [a for a, v in V.items() if v['status'] == 'passed']
    if passed:
        K['B10.4'] = register_arm(REG, 'B10.4'); res['B104'] = run_b104(P, K, passed, res, btc_is, eth_c, Uv)
    else:
        res['B104'] = dict(status='not run (conditional)', note='runs only if B10.2 or B10.3 passes; neither passed, so no trial is registered')
    res['elapsed'] = time.time() - t0
    return res

def s3_verdict(cells):
    out = dict(cells={}, killed=False, contradicted=False)
    for cid, c in cells.items():
        e = c['d_cvar_pt']; se = (c.get('dcvar') or {}).get('se') or 0.
        out['cells']['|'.join(str(int(x)) if isinstance(x, float) else str(x) for x in cid)] = dict(d_cvar_pt=e, se=se, d_maxdd_pt=c['d_maxdd_pt'], d_cagr_pt=c['d_cagr_pt'], n=c['n'])
        if not e > 0: out['killed'] = True
        if e < 0 and se > 0 and -e > se: out['contradicted'] = True
    return out

def run_b104(P, K, passed, res, btc_c, eth_c, Uv):
    """B10.4 on every passing arm's book (S2, the window closest to today), the shadow-creating books first (B10.3, B10.2-V, B10.2-D);
    one deterministic trial; the greedy rule is adopted for a book only if met at both sizes"""
    order = [a for a in ('B10.3', 'B10.2-V', 'B10.2-D') if a in passed]; out = dict(books={})
    for a in order: out['books'][a] = b104_book(P, K, a, btc_c, eth_c, Uv)
    dec = {a: v.get('decision') for a, v in out['books'].items()}
    adopted = [a for a, v in out['books'].items() if v.get('adopted')]
    out['decision'] = dec
    REG = lib.register(); REG.update(K['B10.4'], 'ran')
    REG.update(K['B10.4'], 'passed' if adopted and len(adopted) == len(order) else 'failed', note='; '.join(f'{a}: {d}' for a, d in dec.items()))
    return out

def b104_book(P, K, a, btc_c, eth_c, Uv):
    out = dict(arm=a)
    try:
        if a.startswith('B10.2'):
            w0, w1 = S2W
            days = drange(w0, w1)
            if a == 'B10.2-V':
                ex = P.engine(K[a], 'V7ns', 'cex0', 1000., S2W[0] - pd.Timedelta(days=WARM))['exposure'].reindex(days).ffill().fillna(0.)
            else:
                ex = np.round(r5_donch_ens(btc_c).reindex(days).ffill().fillna(0.), 2)
            we = np.round(r5_donch_ens(eth_c).reindex(days).ffill().fillna(0.), 2)
            Wt = pd.DataFrame(dict(BTC=.5 * ex, ETH=.5 * we), index=days)
            Pr = pd.DataFrame(dict(BTC=btc_c.reindex(days).ffill(), ETH=eth_c.reindex(days).ffill()))
            out['result'] = b104(Wt, Pr, ['BTC', 'ETH'])
        else:
            w0, w1 = S2W; days = Uv.days[(Uv.days >= w0) & (Uv.days <= w1)]
            sch = Uv.schedule(w0, w1, MAIN_SPEC[0], 'U1', MAIN_SPEC[1]); used = sorted(set(x for m in sch.values() for x in m))
            Wt = pd.DataFrame(0., index=days, columns=used); cur = []
            for t in days:
                if t in sch: cur = sch[t]
                for x in cur: Wt.loc[t, x] = round(float(np.nan_to_num(Uv.signal(x).get(t, 0.))), 2) / MAIN_SPEC[0]
            Pr = Uv.C.loc[days, used]
            out['result'] = b104(Wt, Pr, [Uv.names[x][0] for x in used])
        adopted = all(v['rule']['greedy_adopted'] for v in out['result'].values())
        out['adopted'] = bool(adopted)
        out['decision'] = 'greedy is the rounding rule of the multi-coin shadow' if adopted else 'naive rounding stays (the greedy rule not met at every size)'
    except Exception as e:
        out['error'] = repr(e); out['adopted'] = False; out['decision'] = f'error: {e!r}'
    return out

def update_register(REG, K, res):
    out = {}
    for a, v in res['V'].items():
        cs = {k: c for k, c in (res['B102']['cells'].items() if a.startswith('B10.2') else res['B103']['cells'].items())}
        prim = None
        for k, c in cs.items():
            if (a.startswith('B10.2') and k[0] == a and k[1] == 1000. and k[2] == 'f0' and k[3] == 'S2') or (a == 'B10.3' and k == ('U1', 'f0', 'S2')): prim = c
        sr = None if prim is None else prim['dcvar'].get('t'); sr = float(sr) if sr is not None and np.isfinite(sr) else None
        n = None if prim is None else prim['n']
        REG.update(K[a], 'ran', sr=sr, n=n)
        REG.update(K[a], v['status'], sr=sr, n=n, note='; '.join(v['notes']) or 'all conditions met')
        out[a] = dict(status=v['status'], sr=sr, n=n, key=K[a])
    out['B10.1'] = dict(status='passed' if res['B101']['gate']['open'] else 'failed', key=K['B10.1'], note='gate ' + ('open' if res['B101']['gate']['open'] else 'closed'))
    if 'B10.4' in K: out['B10.4'] = dict(key=K['B10.4'], decision=res['B104'].get('decision'))
    return out

# ===================================================================================================================== save
def save_series(res):
    rows = []
    b2 = res.get('B102', {})
    for (arm, cap, fk, w), c in (b2.get('cells', {}) if isinstance(b2, dict) else {}).items():
        if '_d' in c and cap in CAPS102: rows.append(c['_d'].rename(f'{arm}|{int(cap)}|{fk}|{w}|d_t'))
    for (uni, fk, w), c in res['B103']['cells'].items():
        if '_d' in c: rows.append(c['_d'].rename(f'B10.3|{uni}|{fk}|{w}|d_t'))
    if rows: pd.concat(rows, axis=1).to_csv(os.path.join(OUTD, 'b10_dt_daily.csv'), float_format='%.10g')
    mem = []; Uv = res['_Uv']
    for (uni, w), sch in res['B103']['membership'].items():
        for d, m in sch.items(): mem.append(dict(universe=uni, window=w, rebalance=d, members=' '.join(x for x in m)))
    pd.DataFrame(mem).to_csv(os.path.join(OUTD, 'b10_3_membership.csv'), index=False)

def main():
    global LOGF
    t0 = time.time(); os.makedirs(OUTD, exist_ok=True); LOGF = os.path.join(OUTD, 'run_log.txt')
    prereg = lib.check_prereg(); lib.check_snapshot(); log('run start; PREREG', prereg[:16])
    REG = lib.register()
    if any('batch B10 (multi-asset' in r.get('name', '') for r in REG.T.rows()): raise SystemExit('B10 trials already registered: a rerun must be registered as a counted variant')
    K = dict(infra=register_infra(REG))
    K['B10.1'] = register_arm(REG, 'B10.1'); K['B10.3'] = register_arm(REG, 'B10.3')
    P = Real()
    res = compute(P, REG, K)
    res['trial_status'] = update_register(REG, K, res)
    res['keys'] = K; res['prereg_sha256'] = prereg; res['prereg_after'] = lib.check_prereg(); res['elapsed_s'] = time.time() - t0
    res['code_sha256'] = {os.path.basename(p): lib.sha256_file(p) for p in code_files() if os.path.exists(p)}
    save_series(res)
    out = tidy({k: v for k, v in res.items() if not k.startswith('_')})
    with open(os.path.join(OUTD, 'B10.json'), 'w') as f: json.dump(out, f, indent=1, default=str)
    log('done', round(time.time() - t0), 's')
    return res

def dev(seed=7, force_gate=None, force_pass=False):
    """development on synthetic klines and engine paths with a throw-away register (2.13); prints only synthetic numbers. force_gate /
    force_pass exercise the code paths of a closed or open gate and of a pass (S3, B10.4) on synthetic data"""
    global LOGF, b101, own_102, own_103, family, sub_check, spec_check, s3_verdict
    LOGF = None
    o1, o2, o3, of, o5, o6, o7 = b101, own_102, own_103, family, sub_check, spec_check, s3_verdict
    if force_gate is not None:
        def b101(*a, **k):
            r = o1(*a, **k); r['gate']['open'] = bool(force_gate); return r
    if force_pass:
        own_102 = lambda c: ({'forced': True}, True); own_103 = lambda c: ({'forced': True}, True)
        def family(*a, **k):
            f = of(*a, **k)
            for v in f['arms'].values(): v['met'] = True; v['dsr_ok'] = True
            return f
        sub_check = lambda R: True; spec_check = lambda R: True
        def s3_verdict(cells):
            r = o7(cells); r['killed'] = False; r['forced'] = True; return r
    try:
        with lib.temp_register() as REG:
            K = dict(infra=register_infra(REG)); K['B10.1'] = register_arm(REG, 'B10.1'); K['B10.3'] = register_arm(REG, 'B10.3')
            P = Synth(seed)
            res = compute(P, REG, K)
            res['trial_status'] = update_register(REG, K, res)
            out = tidy({k: v for k, v in res.items() if not k.startswith('_')})
            json.dumps(out, default=str)
            rows = REG.T.rows()
    finally:
        b101, own_102, own_103, family, sub_check, spec_check, s3_verdict = o1, o2, o3, of, o5, o6, o7
    return res, out, rows

def check():
    """neutral checks on real data in a throw-away register: the engine at 1,000 USD with the fixed minimum reproduces the L.5 V7ns
    benchmark (prints only the largest difference), the R5 replace-hook run completes (prints only its length)"""
    with lib.temp_register() as REG:
        k = register_infra(REG); P = Real()
        r = LE.run('cex0', capital=1000., start='2014-01-01', key=k, min_rule='fixed', short=0., no_rf=True)
        b = LE.bench('V7ns', 1000., 'cex0')['days'].value; v = r['days'].value
        j = pd.concat([v.rename('a'), b.rename('b')], axis=1).dropna()
        print('engine vs L.5 V7ns (1,000 USD cex0): max rel diff', float((j.a / j.b - 1).abs().max()), 'days', len(j))
        rb5 = r5_donch_ens(P.btc_close())
        x = P.engine(k, 'R5', 'cex0', 250., '2021-11-02', r5=rb5)
        print('R5 replace-hook run: days', len(x['value']), 'orders', len(x['order_times']))

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'run': main()
    elif len(sys.argv) > 1 and sys.argv[1] == 'dev':
        r, o, rows = dev(force_gate=(None if len(sys.argv) < 3 else sys.argv[2] == 'open'), force_pass=len(sys.argv) > 3 and sys.argv[3] == 'pass')
        print(json.dumps({k: o.get(k) for k in ('V', 'trial_status', 'S3', 'B104')}, indent=1, default=str)[:6000])
        print('register rows', len(rows))
    elif len(sys.argv) > 1 and sys.argv[1] == 'check': check()
    else: print('usage: b10_multi.py run | dev [open|closed] [pass] | check')
