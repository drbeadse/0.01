"""research_V0.11 batch D1 (PREREG.md section 15): deposit policy. Deterministic entries (family 'deterministic', 2.9; section 14):
  D1.1 deposits_custody_tax-H1 (merged: tricks_lore-H5, out_of_box-H2, out_of_box-H3, volatility_regimes-H10): deposit-deployment horse race,
       11 policy cells (b, c20, c40, c'5/10/15 x D10/20, d, e) against (a) invest at once at the V7ns target (today's rule)
  D1.2 deposits_custody_tax-H2: a 1,000 USD one-off deposit, lump vs 12-month DCA, and the pre-registered conditional arm
  D1.3 deposits_custody_tax-H3 (merged: out_of_box-H1): deposit-funded drift absorption vs the current band rule
  D1.4 out_of_box-H5 (merged: sizing_risk_drawdown-H7): deposit-aware glide path (dial capped at 1.0)
Seeds 20261216 + 101..104 (lib.seed_of(100 + i) for D1.i, the convention of D13). One main process (the engine runs are light).

Everything below was fixed before the registered run (2.13). Development used synthetic price paths for the release schedules and the
statistics; on real data only neutral checks were made (the D1 engine with every D1 feature off reproduces lib_engine.run exactly, with
and without the run cut at the window end) and nothing about any arm or benchmark was printed. Choices PREREG leaves open (D-D1-*):

ENGINE (D-D1-1). Section 14: the engine's deposit hook (L.4 iv) on the full frozen engine with the BID track: V7ns = short 0, no interest,
  range bid on (share 1), cex0, price-dependent minimum at 85 and 250 USD, fixed 10 USD at 1,000 USD (2.6). Three policies need the
  engine's own state at the moment of a decision, which no lib hook gives: value averaging (the contribution depends on the account value),
  the glide dial (it depends on the current equity) and drift absorption (a sell rule). They run in a source transformation of lib_engine's
  hooked engine (ENGINE_SRC) made here, with three switches that are neutral by default; with every switch off it reproduces lib_engine.run
  exactly (checked before the run, and again inside the run: max abs difference 0). The run is cut at the window's last day (the engine
  loop stops after that day's last bar; the engine is causal, so every day up to it is unchanged), so no day after the window, and no S3
  day, is ever computed. Every D1 run requires a registered trial key (lib.register().require; 2.9).
  Each deposit lands on the first 5-minute bar at its timestamp + 5 minutes (lib_engine.deposit_bars, the frozen simulate's convention):
  a deposit at day d 00:00 UTC lands on the first bar of day d, before that day's core decision, so it is invested at that decision.
D1.1 (D-D1-2). Account: 85 USD at the window start (the existing account: invested by V7ns from the start in every policy; only the 25 USD
  deposits follow the policy), 25 USD at each month start after the start, 4-year windows: start S = the first of each month 2014-01 ..
  2021-11 (95 windows), deposits at S + 1 .. S + 47 months, terminal day = S + 48 months - 1 day (the last window ends 2025-10-31, before
  S3). A deposit not yet released waits as cash outside the engine (0% interest) and counts at face value in every metric. Releases go into
  the engine at the start of a UTC day (00:00, so the first bar of that day), decided on data up to the previous day's close.
  (a) release at once (benchmark). (b) DCA4: 4 equal parts at the deposit day and 7, 14, 21 days later. (c) X in {20, 40}%: all pending
  deposits are released at the start of the first day d whose previous close is >= X% below the 52-week high (max of the 365 daily closes
  ending d - 1), no deadline. (c') X in {5, 10, 15}%, D in {10, 20}: each deposit is released at the start of the first day d in
  [M, M + D) whose previous close is >= X% below the 30-day high (max of the 30 closes ending d - 1), else at the start of day M + D.
  Closes: lib.daily_close('engine') (2.2). (d) value averaging, no-sell form with a reserve: deposits go to a reserve (cash, 0%); the
  target path is V*_0 = 85, V*_m = V*_(m-1) x (1 + g) + 25 at each deposit month m; at the deposit bar the reserve pays the engine
  min(reserve, max(0, V*_m - account value at the previous bar's close)); nothing is ever sold to the reserve. "Same expected
  contributions" fixes g: the expected monthly growth of the V7ns account under the published planning basis, 25%/yr (goal_feasibility
  central row, about 25%/yr at 3-5 years, goal_feasibility-R1: "plan on the central row"), g = 1.25^(1/12) - 1; with that growth the
  expected contribution each month is the deposit. g = 0 (the target rises by the deposit only) is reported beside as a sensitivity
  that decides nothing. (e) sigma-tranching: at the deposit day M, if sigma-hat(M) (lib.sigma_hat: the forecast for day M made at the
  close of M - 1; EWMA before the switch date, har5_cal_bc after, 2.5) is at or above the 2/3 quantile of every sigma-hat origin up to
  M - 1 (expanding, its own history from the first value), the deposit is released in 4 equal parts at the starts of days M .. M + 3,
  else at once.
  Metrics per window: terminal wealth (engine value + cash outside, primary), TWR (unit NAV with the deposits taken out as flows on their
  arrival day; annualized), unit-NAV MaxDD, BTC held at the end. Per cell vs (a): ratio TW/TW_a, win = ratio > 1, the share of wins in
  each half of the start dates (first half 2014-01..2017-12, 48 windows; second 2018-01..2021-11, 47), the 10th percentile of the ratio
  over all 95 windows, and the one-sided p of H0: mean log(TW/TW_a) <= 0 from lib_stats.paired_boot (stationary bootstrap over the start
  months in start order, Politis-White block floor 10, 5,000 draws, seed seed_of(101)); Holm over the 11 cells. Decision (as written):
  a cell replaces (a) only if wins >= 60% in both halves, p10 ratio >= 0.98 and Holm p < 0.05; a passing cell must also survive Holm at
  5% across the proposal-producing arms of 2.8 (i) after the L.11 cut (out/L/proposal_list.csv: B7.5-1h, B7.5-4h, D1.1's 11 cells,
  D11.4's 5 arms): D11.4 has not run, so the bounds are Holm over the arms with a known p and Bonferroni over all 18; and if it trades
  more core orders a year than (a), the pass must also hold at cex25 (2.6), run only in that case. The fixed 10 USD minimum is reported
  beside for every cell (2.6 variant; decides nothing).
D1.2 (D-D1-3). Account = the deposit alone: 1,000 USD. Starts S = the first of each month 2014-01 .. 2021-12 (96). Lump: engine capital
  1,000 at S. DCA12: 12 parts of 1,000/12 at S, S + 1 .. S + 11 months (the rest waits as cash outside). Terminal day S + 24 months - 1
  day (12 months after the 12-month DCA period ends). Minimum: fixed 10 USD (2.6 default at 1,000 USD); the price-dependent minimum is
  reported beside. Ratio lump/DCA12; halves 2014-01..2017-12 and 2018-01..2021-12 (48 each). Keep lump if lump > DCA12 in >= 65% of the
  windows of each half and the 10th percentile of the ratio (all 96) >= 0.80. Block bootstrap over start months (stationary, Politis-
  White block floor 10, 5,000 draws, seed seed_of(102)): 90% CIs of the win share and the 10th percentile (reported; the rule reads the
  point values). Conditional arm C: DCA12 when the drawdown from the all-time high of the daily close at S - 1 is in [20%, 70%], lump
  otherwise. "Replaces lump only if it beats lump on both": C must meet both of lump's bars against lump itself, on the windows where
  C differs from lump (the in-bucket starts): C > lump in >= 65% of them in each half, and the 10th percentile of C/lump over them
  >= 0.80. (Its statistics against DCA12 are printed beside lump's; with C = DCA12 in the bucket they are ties there, so that reading
  is degenerate and decides nothing.)
D1.3 (D-D1-4). One run per size from 2014-01-01 to 2025-12-08: 85 + 25, 250 + 25, 1,000 + 50 USD a month (deposits at each month start
  from 2014-02-01, invested at once). Rule: at a core decision, a sell is skipped when the target is not below the previous decision's
  target and the overweight |target x W - BTC value| is below 2 x the band (4% of W); a target cut, or an overweight of 4% or more, sells
  as today (to the target). Metrics: core sell count (primary; the rule acts on core sells), all sells, FIFO realized gains (one lot
  pool for core and BID, lot cost incl. the buy cost, proceeds net of the sell cost), mean |exposure - target| in points (end-of-day
  engine exposure vs the target in force), terminal wealth. Pass at every size: core sells <= 0.70 x the band rule's, TW >= 0.995 x, and
  mean |exposure - target| <= the band rule's + 2 points. Variant at 85 and 250 USD: the fixed 10 USD minimum (reported).
D1.4 (D-D1-5). The D1.1 windows and deposit paths of 10, 25 and 50 USD a month from 85 USD (deposits invested at once). Policies: fixed
  dial 0.5 and 0.75 (the target hook: target x dial rounded to 0.01, as B4's fixed fractions), dial 1.0 (= V7ns), and the glide dial
  min(1, 0.75 x (1 + H/W)), H = 36 x the monthly deposit (the next 36 months of the continuing deposit plan, undiscounted), W = the
  account equity at the decision (in the engine); target x dial rounded to 0.01 when the dial is below 1. Metrics: median and 10th
  percentile terminal wealth across windows; worst dollar drawdown as a share of cumulative deposits = max over days of (running peak
  of the account value - value) / deposits so far (incl. the 85 USD), per window, then the median and the worst over windows. Rule:
  glide median TW > fixed 0.75's and glide p10 TW >= fixed 0.75's -> reported to the owner as an option; applied at each deposit level
  and stated overall only if it holds at all three (the stricter reading). Fixed 10 USD minimum variant reported.
NOT RUN / NOT READ. No S3 day is computed (every run ends by 2025-12-08), so no vault_open is counted. No download.
"""
import os, sys, json, time, math, hashlib
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib
import lib_engine as LE
import lib_stats as LS

SEEDS = {f'D1.{i}': lib.seed_of(100 + i) for i in range(1, 5)}

def TT(x):
    """a UTC timestamp from a string or a (naive or aware) timestamp"""
    x = pd.Timestamp(x); return x.tz_localize('UTC') if x.tzinfo is None else x.tz_convert('UTC')
OUTD = os.path.join(lib.OUT, 'D1')
B_BOOT = 5000

# ------------------------------------------------------------------ the D1 engine: lib_engine's hooked engine + three neutral switches
D1_ENGINE_PATTERNS = [
    ('def engine_x(H, L, C, Vo, Vd, E5, newday, day, s, e, nd, cap0, fm, ft, slip, eps, capd, caps, ws, bL, okb, share, Nb, rh0, dep, yld, SH, shs, fund, pf, _band, _minabs, _minfrac, _minbtc, _bm):',
     'def engine_d1(H, L, C, Vo, Vd, E5, newday, day, s, e, nd, cap0, fm, ft, slip, eps, capd, caps, ws, bL, okb, share, Nb, rh0, dep, yld, SH, shs, fund, pf, _band, _minabs, _minfrac, _minbtc, _bm, _rdep, _vtg, _gc, _gH, _drift):'),
    # state of the switches
    ("    dtg = np.full(nd, np.nan); dwant = np.zeros(nd); dexe = np.zeros(nd); drs = np.full(nd, 5, np.int64)\n",
     "    dtg = np.full(nd, np.nan); dwant = np.zeros(nd); dexe = np.zeros(nd); drs = np.full(nd, 5, np.int64)\n"
     "    res = 0.; rsv = np.zeros(nd); vac = np.zeros(nd); e5p = np.nan; nabs = 0\n"),
    # (d) value averaging: reserve inflow and the contribution at a target bar (value at the previous bar's close)
    ("        if dep[t] != 0: cash += dep[t]; added += dep[t]\n",
     "        if dep[t] != 0: cash += dep[t]; added += dep[t]\n"
     "        if _rdep[t] != 0: res += _rdep[t]\n"
     "        if _vtg[t] == _vtg[t]:\n"
     "            pv = cash + (btc + q_) * C[t - 1] + sq * (sent - C[t - 1]); x_ = min(res, max(0., _vtg[t] - pv))\n"
     "            if x_ > 0.: res -= x_; cash += x_; added += x_; vac[day[t]] += x_\n"),
    # glide dial and drift absorption at the core decision
    ("            Wc = cash + (btc + q_) * C[t] + sq * (sent - C[t]); d_ = E5[t] * Wc - btc * C[t]; dd = day[t]; dtg[dd] = E5[t]; dwant[dd] = d_; drs[dd] = 1\n"
     "            if abs(d_) >= _band * Wc and abs(d_) >= max(_minabs, _minfrac * Wc, _minbtc * C[t]):\n",
     "            Wc = cash + (btc + q_) * C[t] + sq * (sent - C[t]); e5 = E5[t]\n"
     "            if _gc > 0. and Wc > 0.:\n"
     "                dial = min(1., _gc * (1. + _gH / Wc))\n"
     "                if dial < 1.: e5 = min(1., max(0., np.round(E5[t] * dial, 2)))\n"
     "            d_ = e5 * Wc - btc * C[t]; dd = day[t]; dtg[dd] = e5; dwant[dd] = d_; drs[dd] = 1\n"
     "            absorb = _drift > 0 and d_ < 0. and not (e5 < e5p) and abs(d_) < 2. * _band * Wc\n"
     "            e5p = e5\n"
     "            if absorb and abs(d_) >= _band * Wc and abs(d_) >= max(_minabs, _minfrac * Wc, _minbtc * C[t]): drs[dd] = 6; nabs += 1\n"
     "            if (not absorb) and abs(d_) >= _band * Wc and abs(d_) >= max(_minabs, _minfrac * Wc, _minbtc * C[t]):\n"),
    # end of bar: reserve
    ("        v = cash + (btc + q_) * C[t] + sq * (sent - C[t]); eq[day[t]] = v;",
     "        rsv[day[t]] = res; v = cash + (btc + q_) * C[t] + sq * (sent - C[t]); eq[day[t]] = v;"),
    ("            cs, bt, shv, intd, fdd, dtg, dwant, dexe, drs, np.array(ot), np.array(ol), np.array(on_), np.array(oo), np.array(oe), np.array(oq))",
     "            cs, bt, shv, intd, fdd, dtg, dwant, dexe, drs, np.array(ot), np.array(ol), np.array(on_), np.array(oo), np.array(oe), np.array(oq), rsv, vac, nabs)"),
]
CAP_PATTERNS = [('def simulate_x(_X, ', 'def simulate_cap(_X, '), ('    R = _ENG(', '    return _CAP(')]

def _make_d1():
    from numba import njit
    es = LE.ENGINE_SRC
    for a, b in D1_ENGINE_PATTERNS:
        if es.count(a) != 1: raise RuntimeError(f'D1 engine pattern count {es.count(a)}: {a[:70]}')
        es = es.replace(a, b)
    ns = dict(LE.W7.__dict__); exec(compile(es, 'engine_d1', 'exec'), ns)
    ss = LE.SIM_SRC
    for a, b in CAP_PATTERNS:
        if ss.count(a) != 1: raise RuntimeError(f'D1 capture pattern count {ss.count(a)}: {a[:60]}')
        ss = ss.replace(a, b)
    ns2 = dict(LE.W7.__dict__); ns2['_CAP'] = lambda *a: a; ns2['_BM'] = LE._bm_bars; exec(compile(ss, 'simulate_cap', 'exec'), ns2)
    return ns['engine_d1'], ns2['simulate_cap'], es

ENG_D1, SIM_CAP, ENGINE_D1_SRC = _make_d1()

_CAPC = {}
def _capture(start, ex, f_name, f):
    """the engine arguments of lib_engine.run (V7ns: short 0, no interest) for a start, cost and target hook; capital, deposits and the
    minimum are substituted per run (positions 11, 24, 31-34), so one capture serves every policy of a start"""
    start = str(TT(start).date()); k = (start, ex, f_name)
    if k not in _CAPC:
        B = LE.inputs(); X = {} if f is None else dict(f=f)
        _CAPC[k] = SIM_CAP(X, B['I'], start=start, capital=100., F=B['F'], trips=B['trips'][ex], rf=B['RF'] * 0., exchange=ex,
                           funding=B['FUND'], P=B['P'], short=0.)
        while len(_CAPC) > 4: _CAPC.pop(next(iter(_CAPC)))      # about 100 MB per capture (E5, bL, okb, ... per bar)
    return _CAPC[k]

def end_bar(end):
    """the engine's loop end: one past the last bar of UTC day `end`"""
    I = LE.inputs()['I']; d = int(np.searchsorted(I['idx'], TT(end)))
    if d >= len(I['idx']) or I['idx'][d] != TT(end): raise ValueError(f'{end} is not an engine day')
    return int(np.searchsorted(np.asarray(I['day']), d, side='right'))

def run_d1(key, start, end, capital, ex='cex0', min_rule='auto', deps=(), f=None, f_name=None, va=None, glide=None, drift=False):
    """one D1 engine run (needs a registered trial key, 2.9). deps: [(ts, usd)] released into the engine; va: dict(rdeps=[(ts, usd)],
    targets=[(ts, V*)]) for value averaging; glide: dict(c=0.75, H=...); drift: the D1.3 sell rule. Returns per-day frame (value,
    exposure, btc, target, reason, reserve, va_paid) for start..end, the ledger and counters."""
    lib.register().require(key)
    B = LE.inputs(); I = B['I']; P = B['P']; n = P.n
    a = list(_capture(start, ex, f_name, f)); mr = LE.min_rule_X(capital, min_rule)
    a[11] = float(capital); a[24] = LE.deposit_bars(deps) if deps else np.zeros(n)
    a[31] = float(mr['minabs']); a[32] = 0.; a[33] = float(mr['minbtc'])
    e = end_bar(end); a[9] = e
    rdep = np.zeros(n); vtg = np.full(n, np.nan)
    if va is not None:
        rdep = LE.deposit_bars(va['rdeps'])
        for ts, v in va['targets']:
            t_ = int(np.searchsorted(P.b.index, TT(ts) + pd.Timedelta(minutes=5)))
            if t_ < n: vtg[t_] = float(v)
    gc = float(glide['c']) if glide else 0.; gH = float(glide['H']) if glide else 0.
    R = ENG_D1(*a, rdep, vtg, gc, gH, 1 if drift else 0)
    eq, xp, lt, lk, ls, lp, lq, lm = R[:8]; cs, bt = R[23], R[24]; dtg, drs = R[28], R[31]; rsv, vac, nabs = R[-3], R[-2], R[-1]
    idx = I['idx']; m = (idx >= TT(start)) & (idx <= TT(end))
    D = pd.DataFrame(dict(value=eq, exposure=xp, cash=cs, btc=bt, target=dtg, reason=drs, reserve=rsv, va_paid=vac), index=idx)[m]
    L = pd.DataFrame(dict(time=P.b.index[lt.astype(int)] if len(lt) else pd.DatetimeIndex([], tz='UTC'), track=np.select([lk == 0, lk == 1], ['CORE', 'BID'], 'SHORT'),
                          side=np.where(ls > 0, 'BUY', 'SELL'), price=lp, btc=lq, maker=lm))
    return dict(days=D, L=L, absorbed=int(nabs), fee=LE.EX[ex])

def neutral_check(key, start='2014-01-01', end='2025-12-08', capital=85., monthly=25., ex='cex0'):
    """the D1 engine with every switch off vs lib_engine.run (same deposits): max abs difference of the daily value up to `end`, with
    the D1 run cut at `end` and lib_engine's run to the data end. Prints nothing about the values."""
    deps = LE.monthly_deposits(start, monthly, end=end) if monthly else []
    deps = [(d, x) for d, x in deps if d <= TT(end)]
    r0 = LE.run(ex, X=dict(dep=LE.deposit_bars(deps)), capital=capital, start=start, key=key, short=0., no_rf=True)
    r1 = run_d1(key, start, end, capital, ex=ex, deps=deps)
    v0 = r0['days'].value; v0 = v0[(v0.index >= TT(start)) & (v0.index <= TT(end))]; v1 = r1['days'].value.dropna()
    same_days = bool(v0.index.equals(v1.index))
    L0 = r0['L']; L0 = L0[L0.time < TT(end) + pd.Timedelta(days=1, minutes=1)]
    return dict(start=str(start), end=str(end), capital=capital, monthly=monthly, ex=ex, same_days=same_days,
                max_abs_diff=float(np.max(np.abs(v0.values - v1.reindex(v0.index).values))) if same_days else None,
                ledger_rows_equal=bool(len(L0) == len(r1['L'])), exposure_max_abs_diff=float(np.nanmax(np.abs(r0['days'].exposure.reindex(v1.index).values - r1['days'].exposure.reindex(v1.index).values))))

# ------------------------------------------------------------------ helpers
def months(start, k): return TT(start) + pd.DateOffset(months=int(k))
def day_(x): return TT(x).normalize()
DAY = pd.Timedelta(days=1)

def f_dial(c):
    """B4's fixed-fraction target hook: target x c rounded to 0.01 (D1.4 fixed dials)"""
    return lambda E5, I: np.where(np.isfinite(E5), np.clip(np.round(E5 * c, 2), 0., 1.), E5)

def code_files():
    return [os.path.join(HERE, f) for f in ('b_D1.py', 'lib.py', 'lib_engine.py', 'lib_stats.py')]

def jsonable(x):
    if isinstance(x, dict): return {str(k): jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [jsonable(v) for v in x]
    if isinstance(x, (np.integer,)): return int(x)
    if isinstance(x, (np.floating, float)): return None if not np.isfinite(x) else float(x)
    if isinstance(x, (np.bool_,)): return bool(x)
    if isinstance(x, (pd.Timestamp,)): return str(x.date()) if x == x.normalize() else str(x)
    if isinstance(x, np.ndarray): return jsonable(x.tolist())
    return x

def log(*a):
    msg = time.strftime('%H:%M:%S ') + ' '.join(str(x) for x in a); print(msg, flush=True)
    with open(os.path.join(OUTD, 'run_log.txt'), 'a') as f: f.write(msg + '\n')

# ------------------------------------------------------------------ inputs known before each decision (2.1 point in time)
class Inputs:
    """daily closes (2.2), their 52-week / 30-day highs and all-time high, and sigma-hat with its expanding 2/3 quantile. A value at
    day d is known at the end of d; a release at the start of day d reads day d - 1."""
    def __init__(self, key):
        c = lib.daily_close('engine'); full = pd.date_range(c.index[0], c.index[-1], freq='D', tz='UTC'); c = c.reindex(full).ffill()
        self.close = c
        self.dd365 = c / c.rolling('365D').max() - 1.
        self.dd30 = c / c.rolling('30D').max() - 1.
        self.ddath = c / c.cummax() - 1.
        s, sw = lib.sigma_hat(close=lib.daily_close('engine'), key=key); s = s.dropna()
        self.sig = s; self.switch = sw
        self.sig_q = s.expanding().quantile(2 / 3.)
    def prev(self, ser, d):
        """the value of day d - 1 (known at the start of d)"""
        return float(ser.get(day_(d) - DAY, np.nan))

# ------------------------------------------------------------------ D1.1 release schedules (deposits [(day, usd)] -> releases [(day, usd)])
def rel_now(deps, *_): return list(deps)

def rel_dca4(deps, *_):
    return [(d + pd.Timedelta(days=7 * k), x / 4.) for d, x in deps for k in range(4)]

def rel_dip52(deps, end, INP, X):
    """(c): all pending deposits released at the start of the first day whose previous close is >= X below the 52-week high"""
    if not deps: return []
    out = []; pend = 0.; dep = {day_(d): x for d, x in deps}
    for d in pd.date_range(day_(deps[0][0]), day_(end), freq='D', tz='UTC'):
        pend += dep.get(d, 0.)
        if pend > 0 and INP.prev(INP.dd365, d) <= -X: out.append((d, pend)); pend = 0.
    return out

def rel_dip30(deps, end, INP, X, D):
    """(c'): each deposit at the start of the first day in [M, M + D) whose previous close is >= X below the 30-day high, else day M + D"""
    out = []
    for d0, x in deps:
        d0 = day_(d0); rel = d0 + pd.Timedelta(days=D)
        for k in range(D):
            d = d0 + pd.Timedelta(days=k)
            if INP.prev(INP.dd30, d) <= -X: rel = d; break
        out.append((rel, x))
    return out

def rel_sigma(deps, end, INP):
    """(e): 4 daily tranches when sigma-hat for the deposit day is in the top tercile of its own past, else at once"""
    out = []
    for d0, x in deps:
        d0 = day_(d0); s = INP.prev(INP.sig, d0); q = INP.prev(INP.sig_q, d0)
        if np.isfinite(s) and np.isfinite(q) and s >= q: out += [(d0 + pd.Timedelta(days=k), x / 4.) for k in range(4)]
        else: out.append((d0, x))
    return out

VA_G = 1.25 ** (1 / 12.) - 1.            # 25%/yr: the planning basis (goal_feasibility central row; D-D1-2)
def va_plan(start, deps, cap0, g):
    tg = []; v = float(cap0)
    for d, x in deps: v = v * (1. + g) + x; tg.append((d, v))
    return dict(rdeps=list(deps), targets=tg)

D11_CELLS = (['b', 'c20', 'c40'] + [f"c'{x}-{D}" for x in (5, 10, 15) for D in (10, 20)] + ['d', 'e'])

def d11_policy(cell, deps, end, INP):
    """-> (releases into the engine, va plan or None)"""
    if cell == 'a': return rel_now(deps), None
    if cell == 'b': return rel_dca4(deps), None
    if cell in ('c20', 'c40'): return rel_dip52(deps, end, INP, int(cell[1:]) / 100.), None
    if cell.startswith("c'"):
        x, D = cell[2:].split('-'); return rel_dip30(deps, end, INP, int(x) / 100., int(D)), None
    if cell == 'd': return [], 'va'
    if cell == 'e': return rel_sigma(deps, end, INP), None
    raise ValueError(cell)

# ------------------------------------------------------------------ account metrics (engine value + cash outside the engine)
def account(r, deps, rels, cap0, start, end, va=False):
    """per-day account value A (engine value + cash outside), flows F (deposits on their arrival day) and cumulative deposits"""
    D = r['days']; days = D.index; v = D.value.reindex(days).ffill()
    arr = pd.Series(0., index=days); rel = pd.Series(0., index=days)
    for d, x in deps:
        if day_(d) <= day_(end): arr[day_(d)] += x
    for d, x in rels:
        if day_(d) <= day_(end): rel[day_(d)] += x
    out = D.reserve if va else (arr.cumsum() - rel.cumsum())
    A = v + out
    return A, arr, cap0 + arr.cumsum()

def twr(A, F, cap0):
    prev = A.shift(1); prev.iloc[0] = cap0
    r = (A - F) / prev - 1.
    return r

def wmetrics(r, deps, rels, cap0, start, end, va=False):
    A, F, cum = account(r, deps, rels, cap0, start, end, va)
    rt = twr(A, F, cap0); nav = (1 + rt).cumprod(); pk = nav.cummax()
    yrs = len(rt) / 365.
    dpk = A.cummax(); dds = ((dpk - A) / cum).max()
    L = r['L']; Lw = L[(L.time >= TT(start)) & (L.time < day_(end) + DAY + pd.Timedelta(minutes=1))]
    return dict(tw=float(A.iloc[-1]), twr=float(nav.iloc[-1] ** (1 / yrs) - 1), mdd=float((nav / pk - 1).min()), btc=float(r['days'].btc.iloc[-1]),
                dep_total=float(cum.iloc[-1]), outside_end=float(A.iloc[-1] - r['days'].value.iloc[-1]), dollar_dd_share=float(dds),
                core_orders=int((Lw.track == 'CORE').sum()), core_sells=int(((Lw.track == 'CORE') & (Lw.side == 'SELL')).sum()), years=yrs)

def fifo_realized(L, fee):
    """FIFO realized gains (USD) over one lot pool (core and BID): lot cost incl. the buy cost, proceeds net of the sell cost"""
    taker = fee['ft'] + fee['slip']; lots = []; g = 0.
    for _, x in L.sort_values('time', kind='mergesort').iterrows():
        if x.side == 'BUY':
            c = x.price * (1 + (taker if x.track == 'CORE' else fee['fm'])); lots.append([x.btc, c])
        else:
            q = x.btc; p = x.price * (1 - taker)
            while q > 1e-15 and lots:
                take = min(q, lots[0][0]); g += take * (p - lots[0][1]); lots[0][0] -= take; q -= take
                if lots[0][0] <= 1e-15: lots.pop(0)
    return float(g)

# ------------------------------------------------------------------ statistics
def pctl(x, q): return float(np.percentile(np.asarray(x, float), q))

def d11_cell_stats(tw_p, tw_a, half, key, seed):
    tw_p = np.asarray(tw_p, float); tw_a = np.asarray(tw_a, float); ratio = tw_p / tw_a; win = ratio > 1.
    h1 = np.asarray(half) == 1; h2 = ~h1
    pb = LS.paired_boot(np.log(tw_p), np.log(tw_a), stat='mean', B=B_BOOT, seed=seed, key=key)
    return dict(win_all=float(win.mean()), win_h1=float(win[h1].mean()), win_h2=float(win[h2].mean()), n_h1=int(h1.sum()), n_h2=int(h2.sum()),
                p10_ratio=pctl(ratio, 10), median_ratio=float(np.median(ratio)), mean_log_ratio=float(np.mean(np.log(ratio))),
                min_ratio=float(ratio.min()), max_ratio=float(ratio.max()), boot=pb)

def d11_decide(st, holm_p):
    c1 = st['win_h1'] >= .60 and st['win_h2'] >= .60; c2 = st['p10_ratio'] >= .98; c3 = holm_p < .05
    return dict(wins_both_halves_ge_60=bool(c1), p10_ge_098=bool(c2), holm_p_lt_005=bool(c3), met=bool(c1 and c2 and c3))

def boot_ci(a, stat, key, seed):
    """stationary bootstrap over start months of a statistic of one series (paired_boot against zeros)"""
    a = np.asarray(a, float); pb = LS.paired_boot(a, np.zeros_like(a), stat=stat, B=B_BOOT, seed=seed, key=key)
    return dict(est=pb['est'], ci90=pb['ci90'], block=pb['block'])

P10 = lambda R: np.percentile(R, 10, axis=-1)

# ------------------------------------------------------------------ equivalence checks of the D1 switches (implementation, not outcomes)
def equivalence_checks(key):
    out = {}
    out['neutral_full'] = neutral_check(key)
    out['neutral_window'] = neutral_check(key, start='2018-03-01', end='2022-02-28')
    out['neutral_1000_nodep'] = neutral_check(key, start='2016-05-01', end='2018-04-30', capital=1000., monthly=0.)
    s, e = '2017-06-01', '2021-05-31'; deps = [(months(s, k), 25.) for k in range(1, 48)]
    r_a = run_d1(key, s, e, 85., deps=deps)
    r_va = run_d1(key, s, e, 85., va=dict(rdeps=deps, targets=[(d, np.inf) for d, _ in deps]))
    out['va_inf_target_eq_now'] = float(np.max(np.abs(r_a['days'].value.values - (r_va['days'].value + r_va['days'].reserve).values)))
    r_g0 = run_d1(key, s, e, 85., deps=deps, glide=dict(c=.75, H=0.)); r_f = run_d1(key, s, e, 85., deps=deps, f=f_dial(.75), f_name='dial0.75')
    out['glide_H0_eq_fixed075'] = float(np.max(np.abs(r_g0['days'].value.values - r_f['days'].value.values)))
    r_gi = run_d1(key, s, e, 85., deps=deps, glide=dict(c=.75, H=1e15))
    out['glide_Hinf_eq_v7ns'] = float(np.max(np.abs(r_gi['days'].value.values - r_a['days'].value.values)))
    r_dr = run_d1(key, s, e, 85., deps=deps, drift=False)
    out['drift_off_eq_v7ns'] = float(np.max(np.abs(r_dr['days'].value.values - r_a['days'].value.values)))
    ok = (all(out[k]['max_abs_diff'] == 0. and out[k]['same_days'] and out[k]['ledger_rows_equal'] for k in ('neutral_full', 'neutral_window', 'neutral_1000_nodep'))
          and out['va_inf_target_eq_now'] < 1e-9 and out['glide_H0_eq_fixed075'] < 1e-9 and out['glide_Hinf_eq_v7ns'] == 0. and out['drift_off_eq_v7ns'] == 0.)
    out['ok'] = bool(ok); return out

# ------------------------------------------------------------------ registration
ARMS = ([(f'D1.1-{c}', 'D1.1', 'deposits_custody_tax-H1') for c in D11_CELLS] +
        [('D1.2-lump', 'D1.2', 'deposits_custody_tax-H2'), ('D1.2-cond', 'D1.2', 'deposits_custody_tax-H2'),
         ('D1.3-absorb', 'D1.3', 'deposits_custody_tax-H3'), ('D1.4-glide', 'D1.4', 'out_of_box-H5')])
D11_STARTS = pd.date_range('2014-01-01', '2021-11-01', freq='MS', tz='UTC')
D12_STARTS = pd.date_range('2014-01-01', '2021-12-01', freq='MS', tz='UTC')

def arm_config(arm, entry, prereg):
    return dict(batch='D1', arm=arm, entry=entry, seed=SEEDS[entry], boot=B_BOOT, prereg=prereg, va_g=VA_G,
                windows=dict(D11=[str(D11_STARTS[0].date()), str(D11_STARTS[-1].date()), '48 months'], D12=[str(D12_STARTS[0].date()), str(D12_STARTS[-1].date()), '24 months'],
                             D13=['2014-01-01', '2025-12-08']))

def register_all(prereg):
    REG = lib.register(); K = {}
    for arm, entry, hyp in ARMS:
        K[arm] = REG.register('deterministic', f'{arm} {hyp}: batch D1 (deposit policy)', arm_config(arm, entry, prereg), ('2014-01-01', '2025-12-08'), code_files(), kind='test')
    K['D1.1-d-g0'] = REG.register('deterministic', 'D1.1-d-g0 deposits_custody_tax-H1: value averaging with target growth 0 (sensitivity beside cell d; decides nothing)',
                                  arm_config('D1.1-d-g0', 'D1.1', prereg), ('2014-01-01', '2025-12-08'), code_files(), kind='variant', note='sensitivity, decides nothing')
    Kinf = REG.register('infrastructure', 'batch D1: benchmark runs (policy (a), lump, DCA12, band rule, fixed dials, V7ns) and inputs (closes, sigma-hat); not a hypothesis test',
                        dict(batch='D1', purpose='benchmarks and inputs', prereg=prereg), ('2014-01-01', '2025-12-08'), code_files(), kind='research')
    return K, Kinf

# ------------------------------------------------------------------ the entries
def d11_deps(s, amt=25.): return [(months(s, k), float(amt)) for k in range(1, 48)]
def d11_end(s): return months(s, 48) - DAY

def run_d11_d14(K, Kinf, INP):
    """D1.1 (every cell + (a), cex0, price minimum and the fixed 10 USD variant) and D1.4 (dials at 10, 25, 50 USD a month), start by start"""
    rows = []; rows4 = []; t0 = time.time()
    for i, s in enumerate(D11_STARTS):
        e = d11_end(s); deps = d11_deps(s)
        for mr in ('auto', 'fixed'):
            for cell in ['a'] + D11_CELLS + ['d-g0']:
                key = Kinf if cell == 'a' else K[f'D1.1-{cell}']
                if cell in ('d', 'd-g0'):
                    va = va_plan(s, deps, 85., VA_G if cell == 'd' else 0.); r = run_d1(key, s, e, 85., min_rule=mr, va=va); rels = []; isva = True
                else:
                    rels, _ = d11_policy(cell, deps, e, INP); r = run_d1(key, s, e, 85., min_rule=mr, deps=[(d, x) for d, x in rels if day_(d) <= day_(e)]); isva = False
                m = wmetrics(r, deps, rels, 85., s, e, va=isva)
                if isva: m['va_paid'] = float(r['days'].va_paid.sum())
                rows.append(dict(start=s, half=1 if s < TT('2018-01-01') else 2, cell=cell, min_rule='price' if mr == 'auto' else 'fixed10', **m))
        for amt in (10., 25., 50.):
            dps = d11_deps(s, amt)
            for mr in ('auto', 'fixed'):
                for pol in ('dial0.5', 'dial0.75', 'dial1.0', 'glide'):
                    key = K['D1.4-glide'] if pol == 'glide' else Kinf
                    if pol == 'glide': r = run_d1(key, s, e, 85., min_rule=mr, deps=dps, glide=dict(c=.75, H=36. * amt))
                    elif pol == 'dial1.0': r = run_d1(key, s, e, 85., min_rule=mr, deps=dps)
                    else:
                        c = float(pol[4:]); r = run_d1(key, s, e, 85., min_rule=mr, deps=dps, f=f_dial(c), f_name=pol)
                    m = wmetrics(r, dps, dps, 85., s, e)
                    if pol == 'glide':
                        m['glide_days_below_1'] = int((r['days'].value > 3 * 36. * amt).sum())     # dial < 1 iff W > 3H (end-of-day value; descriptive)
                    rows4.append(dict(start=s, half=1 if s < TT('2018-01-01') else 2, monthly=amt, policy=pol, min_rule='price' if mr == 'auto' else 'fixed10', **m))
        if i % 10 == 0: log(f'D1.1/D1.4 start {i + 1}/{len(D11_STARTS)} done, {time.time() - t0:.0f} s')
    return pd.DataFrame(rows), pd.DataFrame(rows4)

def analyse_d11(W, K, p_b75):
    P = W[W.min_rule == 'price'].pivot(index='start', columns='cell', values='tw'); half = W[(W.min_rule == 'price') & (W.cell == 'a')].set_index('start').half.reindex(P.index).values
    out = {}; ps = []
    for c in D11_CELLS + ['d-g0']:
        st = d11_cell_stats(P[c].values, P['a'].values, half, K[f'D1.1-{c}'], SEEDS['D1.1']); out[c] = st
        if c != 'd-g0': ps.append(st['boot']['p'])
    hp = LS.holm(ps)
    for c, h in zip(D11_CELLS, hp): out[c]['holm_p'] = float(h); out[c]['decision'] = d11_decide(out[c], h)
    out['d-g0']['note'] = 'sensitivity (target growth 0); not in Holm; decides nothing'
    # fixed 10 USD variant (descriptive)
    F = W[W.min_rule == 'fixed10'].pivot(index='start', columns='cell', values='tw')
    for c in D11_CELLS + ['d-g0']:
        rr = F[c] / F['a']; out[c]['fixed10'] = dict(win_h1=float((rr.values[half == 1] > 1).mean()), win_h2=float((rr.values[half == 2] > 1).mean()),
                                                     p10_ratio=pctl(rr, 10), median_ratio=float(rr.median()))
    # descriptive metrics by policy (medians across windows)
    Wp = W[W.min_rule == 'price']
    desc = {c: dict(median_tw=float(g.tw.median()), median_twr=float(g.twr.median()), median_mdd=float(g.mdd.median()), worst_mdd=float(g.mdd.min()),
                    median_btc=float(g.btc.median()), median_outside_end=float(g.outside_end.median()), core_orders_per_year=float((g.core_orders / g.years).mean()))
            for c, g in Wp.groupby('cell')}
    for c in D11_CELLS + ['d-g0']:
        a = Wp[Wp.cell == 'a'].set_index('start'); b = Wp[Wp.cell == c].set_index('start')
        out[c]['median_btc_ratio'] = float((b.btc / a.btc).median()); out[c]['median_twr_diff_pts'] = float(((b.twr - a.twr) * 100).median())
        out[c]['median_mdd_diff_pts'] = float(((b.mdd - a.mdd) * 100).median())
        out[c]['more_core_orders_than_a'] = bool((b.core_orders / b.years).mean() > (a.core_orders / a.years).mean())
    # cross-family Holm on the proposal list (2.8 (i)): B7.5-1h, B7.5-4h (registered own p), D1.1's 11 cells, D11.4 (5, not run)
    passing = [c for c in D11_CELLS if out[c]['decision']['met']]
    known = dict(p_b75); known.update({f'D1.1-{c}': out[c]['holm_p'] for c in D11_CELLS})
    names = list(known); hk = LS.holm([known[n] for n in names])
    xf = dict(arms_known=len(names), arms_total=18, pending='D11.4 (5 arms, not run)',
              holm_known={n: float(h) for n, h in zip(names, hk)}, bonferroni_18={n: float(min(1., 18 * known[n])) for n in names})
    for c in D11_CELLS:
        out[c]['cross_family'] = dict(holm_lower=xf['holm_known'][f'D1.1-{c}'], bonferroni_upper=xf['bonferroni_18'][f'D1.1-{c}'],
                                      met_for_sure=bool(xf['bonferroni_18'][f'D1.1-{c}'] < .05), excluded_for_sure=bool(xf['holm_known'][f'D1.1-{c}'] >= .05))
    return dict(cells=out, desc=desc, passing_within_entry=passing, cross_family=xf)

def run_d12(K, Kinf, INP):
    rows = []; t0 = time.time()
    for i, s in enumerate(D12_STARTS):
        e = months(s, 24) - DAY; part = 1000. / 12.; deps = [(months(s, k), part) for k in range(1, 12)]
        dd = INP.prev(INP.ddath, s)
        for mr in ('fixed', 'price'):
            rl = run_d1(Kinf, s, e, 1000., min_rule=mr)
            rd = run_d1(Kinf, s, e, part, min_rule=mr, deps=deps)
            ml = wmetrics(rl, [], [], 1000., s, e)
            # the DCA arm's account holds the undeployed parts as cash: add them (they are not deposits into the account)
            und = pd.Series(0., index=rd['days'].index)
            for d, x in deps: und[und.index < day_(d)] += x
            tw_d = float(rd['days'].value.iloc[-1] + und.iloc[-1])
            A_d = rd['days'].value + und; nav_d = A_d / 1000.
            rows.append(dict(start=s, half=1 if s < TT('2018-01-01') else 2, min_rule='fixed10' if mr == 'fixed' else 'price', dd_ath=dd,
                             in_bucket=bool(.20 <= -dd <= .70), tw_lump=ml['tw'], tw_dca=tw_d, mdd_lump=ml['mdd'], mdd_dca=float((nav_d / nav_d.cummax() - 1).min()),
                             btc_lump=ml['btc'], btc_dca=float(rd['days'].btc.iloc[-1])))
        if i % 24 == 0: log(f'D1.2 start {i + 1}/{len(D12_STARTS)}, {time.time() - t0:.0f} s')
    return pd.DataFrame(rows)

def analyse_d12(W, K):
    out = {}
    for mr in ('fixed10', 'price'):
        X = W[W.min_rule == mr].set_index('start'); ratio = X.tw_lump / X.tw_dca; win = ratio > 1; h1 = X.half == 1; h2 = X.half == 2
        o = dict(win_all=float(win.mean()), win_h1=float(win[h1].mean()), win_h2=float(win[h2].mean()), p10_ratio=pctl(ratio, 10), median_ratio=float(ratio.median()),
                 min_ratio=float(ratio.min()), max_ratio=float(ratio.max()), median_mdd_lump=float(X.mdd_lump.median()), median_mdd_dca=float(X.mdd_dca.median()))
        o['keep_lump'] = dict(wins_both_halves_ge_65=bool(o['win_h1'] >= .65 and o['win_h2'] >= .65), p10_ge_080=bool(o['p10_ratio'] >= .80))
        o['keep_lump']['met'] = bool(o['keep_lump']['wins_both_halves_ge_65'] and o['keep_lump']['p10_ge_080'])
        # buckets of the start's drawdown from the all-time high (descriptive)
        b = pd.cut(-X.dd_ath, [-1e-9, .2, .5, .7, 1.], right=False, labels=['<20%', '20-50%', '50-70%', '>=70%'])
        o['by_bucket'] = {str(k): dict(n=int(len(g)), lump_wins=float((g.tw_lump / g.tw_dca > 1).mean()) if len(g) else None) for k, g in X.groupby(b, observed=False)}
        # conditional arm C (DCA12 in [20%, 70%] below the ATH, lump otherwise)
        tw_c = np.where(X.in_bucket, X.tw_dca, X.tw_lump); cr = tw_c / X.tw_lump; ib = X.in_bucket.values
        c_h1 = (cr.values[ib & h1.values] > 1); c_h2 = (cr.values[ib & h2.values] > 1)
        cnd = dict(n_bucket_h1=int((ib & h1.values).sum()), n_bucket_h2=int((ib & h2.values).sum()),
                   win_vs_lump_h1=float(c_h1.mean()) if len(c_h1) else None, win_vs_lump_h2=float(c_h2.mean()) if len(c_h2) else None,
                   p10_c_over_lump_bucket=pctl(cr.values[ib], 10) if ib.any() else None, median_c_over_lump_bucket=float(np.median(cr.values[ib])) if ib.any() else None)
        cnd['met'] = bool(cnd['win_vs_lump_h1'] is not None and cnd['win_vs_lump_h2'] is not None and cnd['win_vs_lump_h1'] >= .65 and cnd['win_vs_lump_h2'] >= .65
                          and cnd['p10_c_over_lump_bucket'] is not None and cnd['p10_c_over_lump_bucket'] >= .80)
        cdr = tw_c / X.tw_dca
        cnd['vs_dca12_reference'] = dict(win_h1=float((cdr[h1] > 1).mean()), win_h2=float((cdr[h2] > 1).mean()), p10=pctl(cdr, 10), note='degenerate reading (ties in the bucket); decides nothing')
        o['conditional'] = cnd
        if mr == 'fixed10':
            o['boot'] = dict(win=boot_ci(win.astype(float).values, 'mean', K['D1.2-lump'], SEEDS['D1.2']), p10=boot_ci(ratio.values, P10, K['D1.2-lump'], SEEDS['D1.2']),
                             win_h1=boot_ci(win[h1].astype(float).values, 'mean', K['D1.2-lump'], SEEDS['D1.2']), win_h2=boot_ci(win[h2].astype(float).values, 'mean', K['D1.2-lump'], SEEDS['D1.2']))
            if ib.sum() >= 20:
                o['conditional']['boot'] = dict(win=boot_ci((cr.values[ib] > 1).astype(float), 'mean', K['D1.2-cond'], SEEDS['D1.2']),
                                                p10=boot_ci(cr.values[ib], P10, K['D1.2-cond'], SEEDS['D1.2']))
        out[mr] = o
    return out

def run_d13(K, Kinf):
    out = {}; s, e = '2014-01-01', '2025-12-08'
    for cap, amt in ((85., 25.), (250., 25.), (1000., 50.)):
        deps = [(d, x) for d, x in LE.monthly_deposits(s, amt, end=e) if d <= TT(e)]
        for mr in (('auto', 'fixed') if cap < 1000 else ('auto',)):
            res = {}
            for nm, key, dr in (('band', Kinf, False), ('absorb', K['D1.3-absorb'], True)):
                r = run_d1(key, s, e, cap, min_rule=mr, deps=deps, drift=dr); D = r['days']; L = r['L']
                L = L[L.time < TT(e) + DAY + pd.Timedelta(minutes=1)]
                tgt = D.target.ffill(); te = (D.exposure - tgt).abs().dropna() * 100
                res[nm] = dict(tw=float(D.value.iloc[-1]), core_sells=int(((L.track == 'CORE') & (L.side == 'SELL')).sum()), all_sells=int((L.side == 'SELL').sum()),
                               core_buys=int(((L.track == 'CORE') & (L.side == 'BUY')).sum()), realized_fifo=fifo_realized(L, r['fee']), mean_abs_te_pts=float(te.mean()),
                               absorbed=r['absorbed'], dep_total=float(cap + sum(x for _, x in deps)))
            b, a = res['band'], res['absorb']
            dec = dict(sells_cut_ge_30=bool(a['core_sells'] <= .70 * b['core_sells']), tw_ge_m05=bool(a['tw'] >= .995 * b['tw']), te_le_p2=bool(a['mean_abs_te_pts'] <= b['mean_abs_te_pts'] + 2.))
            dec['met'] = bool(all(dec.values()))
            out[f"{int(cap)}+{int(amt)}|{'price' if (mr == 'auto' and cap < 1000) else 'fixed10'}"] = dict(band=b, absorb=a, decision=dec,
                     sells_change=float(a['core_sells'] / b['core_sells'] - 1) if b['core_sells'] else None, tw_change=float(a['tw'] / b['tw'] - 1),
                     te_change_pts=float(a['mean_abs_te_pts'] - b['mean_abs_te_pts']), realized_change=float(a['realized_fifo'] / b['realized_fifo'] - 1) if b['realized_fifo'] else None)
    prim = [k for k in out if k.endswith('|price') or k.startswith('1000+')]
    return dict(sizes=out, primary=prim, met_all_sizes=bool(all(out[k]['decision']['met'] for k in prim)))

def analyse_d14(W4):
    out = {}
    for mr in ('price', 'fixed10'):
        o = {}
        for amt in (10., 25., 50.):
            X = W4[(W4.min_rule == mr) & (W4.monthly == amt)]
            st = {p: dict(median_tw=float(g.tw.median()), p10_tw=pctl(g.tw, 10), median_dd_share=float(g.dollar_dd_share.median()), worst_dd_share=float(g.dollar_dd_share.max()),
                          median_mdd=float(g.mdd.median())) for p, g in X.groupby('policy')}
            G = X[X.policy == 'glide'].set_index('start'); F = X[X.policy == 'dial0.75'].set_index('start')
            st['glide']['median_ratio_vs_075'] = float((G.tw / F.tw).median()); st['glide']['windows_dial_bound'] = int((G.glide_days_below_1 > 0).sum())
            dec = dict(median_beats_075=bool(st['glide']['median_tw'] > st['dial0.75']['median_tw']), p10_not_worse=bool(st['glide']['p10_tw'] >= st['dial0.75']['p10_tw']))
            dec['met'] = bool(dec['median_beats_075'] and dec['p10_not_worse'])
            o[str(int(amt))] = dict(stats=st, decision=dec)
        o['met_all_levels'] = bool(all(o[str(int(a))]['decision']['met'] for a in (10., 25., 50.)))
        out[mr] = o
    return out

def b75_p():
    """the own family-adjusted p of the two B7.5 arms on the proposal list, as b7_forecasts.py computes it for 2.8 (i): the largest of its
    F-DIST Holm-adjusted p over S1 and S2 (out/B7/B7.json, family/fdist_holm)"""
    J = json.load(open(os.path.join(lib.OUT, 'B7', 'B7.json')))['family']['fdist_holm']
    return {a: dict(S1=float(J['S1'][a]), S2=float(J['S2'][a]), p=max(float(J['S1'][a]), float(J['S2'][a]))) for a in ('B7.5-1h', 'B7.5-4h')}

def run_cex25(c, K, Kinf, INP):
    """2.6: a passing cell that trades more core orders a year than (a) must also pass at cex25 (0.25% taker); run only in that case"""
    rows = []
    for s in D11_STARTS:
        e = d11_end(s); deps = d11_deps(s)
        for cell in ('a', c):
            key = Kinf if cell == 'a' else K[f'D1.1-{cell}']
            if cell == 'd':
                r = run_d1(key, s, e, 85., ex='cex25', va=va_plan(s, deps, 85., VA_G)); m = wmetrics(r, deps, [], 85., s, e, va=True)
            else:
                rels, _ = d11_policy(cell, deps, e, INP); r = run_d1(key, s, e, 85., ex='cex25', deps=[(d, x) for d, x in rels if day_(d) <= day_(e)]); m = wmetrics(r, deps, rels, 85., s, e)
            rows.append(dict(start=s, cell=cell, tw=m['tw']))
    X = pd.DataFrame(rows).pivot(index='start', columns='cell', values='tw'); half = np.where(X.index < TT('2018-01-01'), 1, 2)
    st = d11_cell_stats(X[c].values, X['a'].values, half, K[f'D1.1-{c}'], SEEDS['D1.1'])
    return dict(stats=st, decision=d11_decide(st, min(1., st['boot']['p'] * 11)), note='Holm at cex25 bounded by Bonferroni over the 11 cells')

# ------------------------------------------------------------------ main
def main():
    os.makedirs(OUTD, exist_ok=True)
    prereg = lib.check_prereg(); lib.check_snapshot(); t0 = time.time()
    log('D1 run start; PREREG', prereg[:16])
    K, Kinf = register_all(prereg); log('registered', len(K), 'trials + infrastructure', Kinf[:16])
    chk = equivalence_checks(Kinf); log('equivalence checks ok' if chk['ok'] else 'EQUIVALENCE CHECKS FAILED', {k: (v if not isinstance(v, dict) else v.get('max_abs_diff')) for k, v in chk.items()})
    if not chk['ok']: raise RuntimeError('D1 engine equivalence checks failed')
    INP = Inputs(Kinf); log('inputs: sigma-hat switch', INP.switch.date())
    W11, W14 = run_d11_d14(K, Kinf, INP)
    W11.to_csv(os.path.join(OUTD, 'D1_1_windows.csv'), index=False); W14.to_csv(os.path.join(OUTD, 'D1_4_windows.csv'), index=False)
    pb = b75_p(); A11 = analyse_d11(W11, K, {a: v['p'] for a, v in pb.items()}); A11['b75_p_source'] = pb
    # turnover rule (2.6): a passing cell with more core orders than (a) must also pass at cex25 (run only then)
    A11['cex25'] = {c: run_cex25(c, K, Kinf, INP) for c in A11['passing_within_entry'] if A11['cells'][c]['more_core_orders_than_a']}
    W12 = run_d12(K, Kinf, INP); W12.to_csv(os.path.join(OUTD, 'D1_2_windows.csv'), index=False); A12 = analyse_d12(W12, K)
    A13 = run_d13(K, Kinf)
    A14 = analyse_d14(W14)
    res = dict(prereg_sha256=prereg, keys=K, key_infra=Kinf, seeds=SEEDS, checks=chk, va_g=VA_G, sigma_switch=str(INP.switch.date()),
               D11=A11, D12=A12, D13=A13, D14=A14, elapsed_s=time.time() - t0)
    # register outcomes (2.9)
    REG = lib.register()
    for c in D11_CELLS:
        st = A11['cells'][c]; ok = st['decision']['met'] and (c not in A11['cex25'] or A11['cex25'][c]['decision']['met'])
        REG.update(K[f'D1.1-{c}'], 'ran', sr=st['boot']['t'], n=len(D11_STARTS))
        REG.update(K[f'D1.1-{c}'], 'passed' if ok else 'failed', sr=st['boot']['t'], n=len(D11_STARTS),
                   note=f"wins {st['win_h1']:.3f}/{st['win_h2']:.3f}, p10 {st['p10_ratio']:.4f}, Holm p {st['holm_p']:.4f}; within-entry rule {'met' if st['decision']['met'] else 'not met'}")
    REG.update(K['D1.1-d-g0'], 'ran', sr=A11['cells']['d-g0']['boot']['t'], n=len(D11_STARTS), note='sensitivity, decides nothing')
    f = A12['fixed10']
    REG.update(K['D1.2-lump'], 'ran', n=len(D12_STARTS)); REG.update(K['D1.2-lump'], 'passed' if f['keep_lump']['met'] else 'failed', n=len(D12_STARTS),
               note=f"keep-lump rule {'met' if f['keep_lump']['met'] else 'not met'}: wins {f['win_h1']:.3f}/{f['win_h2']:.3f}, p10 {f['p10_ratio']:.4f}")
    REG.update(K['D1.2-cond'], 'ran', n=len(D12_STARTS)); REG.update(K['D1.2-cond'], 'passed' if f['conditional']['met'] else 'failed', n=len(D12_STARTS),
               note=f"conditional arm {'replaces' if f['conditional']['met'] else 'does not replace'} lump")
    REG.update(K['D1.3-absorb'], 'ran', n=3); REG.update(K['D1.3-absorb'], 'passed' if A13['met_all_sizes'] else 'failed', n=3,
               note=f"rule {'met' if A13['met_all_sizes'] else 'not met'} at all three sizes")
    REG.update(K['D1.4-glide'], 'ran', n=len(D11_STARTS) * 3); REG.update(K['D1.4-glide'], 'passed' if A14['price']['met_all_levels'] else 'failed', n=len(D11_STARTS) * 3,
               note=f"glide {'beats' if A14['price']['met_all_levels'] else 'does not beat'} fixed 0.75 at all three deposit levels (median TW and p10)")
    res['prereg_after'] = lib.check_prereg()
    json.dump(jsonable(res), open(os.path.join(OUTD, 'D1.json'), 'w'), indent=1)
    log('D1 done', round(time.time() - t0), 's')
    return res

if __name__ == '__main__':
    os.environ.setdefault('OMP_NUM_THREADS', '1')
    main()
