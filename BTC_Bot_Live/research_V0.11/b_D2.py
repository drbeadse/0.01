"""research_V0.11 batch D2 (PREREG.md section 16): tax lots and after-tax comparisons under generic rule types. Deterministic entries
(family 'deterministic', 2.9; section 14). No jurisdiction is assumed anywhere; every rate is a round number for a generic rule type
(gap_after_tax_goal_by_rule_type.md), and any recommendation about lots or tax is a question for the owner's accountant.
  D2.1 gap_after_tax_goal_by_rule_type-H1 (merged: deposits_custody_tax-H4): FIFO vs HIFO vs TAXMIN on identical trades
  D2.2 deposits_custody_tax-H5 (merged: out_of_box-H6, gap_after_tax_goal_by_rule_type-H2): after-tax V7ns vs hold (t*, 5-year windows)
  D2.3 gap_after_tax_goal_by_rule_type-H3: cost of a BID-off, low-turnover core (V7ns vs v7z, with and without D1.3 drift absorption)
  D2.4 gap_after_tax_goal_by_rule_type-H5: conditional 30% never-sold hold sleeve under an X40-type rule (the note's bootstrap kernel)
  D2.5 out_of_box-H7: 0%-fee loss harvesting, present value of deferred tax minus spread cost (an upper bound)
Seeds 20261216 + 201..205 (lib.seed_of(200 + i) for D2.i, the convention of D1 and D13). At most 2 worker threads (numba).

Everything below was fixed before the registered run (2.13). The tax kernels were developed and checked on synthetic ledgers and price
paths only (the source kernels taxlib.py and taxkern.py were compared with these ports on synthetic inputs); on real data only neutral
checks of the engine wrapper were made (differences and run times printed, under a registered development key), and nothing about any
arm or benchmark was printed before the run. Choices PREREG leaves open (D-D2-*):

D-D2-1 ENGINE. Section 14: the engine's deposit hook (L.4 iv) on the full frozen engine with the BID track: V7ns = short 0, no interest,
  range bid on (share 1), cex0 (0% fees + 2 bp), price-dependent minimum at 85 USD, fixed 10 USD at 1,000 USD (2.6). The runs use D1's
  switchable source transformation of lib_engine's hooked engine (b_D1.ENG_D1 / b_D1.SIM_CAP, imported read-only; b_D1.py's hash enters
  every key) with every D1 switch neutral, plus the BID share as a parameter (share 1 = V7ns, share 0 = v7z, 2.5) and D1.3's drift switch
  (D2.3). Each run is cut at its window's last day (the engine loop stops after that day's last bar). Neutral checks inside the run
  (max abs difference of the daily value vs lib_engine.run must be 0): V7ns 85, 85 + 25, 1,000 USD, v7z 85 USD (2014-01-01..2025-12-08)
  and V7ns 85 USD on the window 2016-05-01..2021-04-30. Fills are dated by the engine's own day of the bar (I['day']), not the bar label.
D-D2-2 EXACT-LEDGER TAX KERNEL (D2.1, D2.2, D2.3, D2.5). Port of synth/verify_added_direction_notes/code/taxlib.py::after_tax: lots, annual
  netting by calendar year, the year's tax paid on the first day of the next year out of the account pro rata (its BTC part sold by the
  lot method at the previous daily close, no cost, realized in the new year), liquidation of every lot at the window's last daily close
  (no cost). Extended with: (a) the acquisition day of every lot; a lot held >= 365 days is long-held (taxkern LONG); (b) the generic
  rule types of the note (taxkern._taxdue: short and long rates, exemption of long-held gains and losses, cross-offset of a net loss in
  one bucket, carry-forward of the remaining net loss, no carry-back); (c) no loss offset (NO, nooffset.py: each sell order's net gain
  is taxed when positive, losses are wasted; at liquidation each lot is a disposal); (d) average-cost pooling (AVG: one pool, gains
  against the pool's average cost, annual netting with carry-forward); (e) costs: a buy's basis is the fill price x (1 + cost) and a
  sell's proceeds the fill price x (1 - cost) (core: taker + slippage; BID buys: maker; BID sells: taker + slippage; as D1's
  fifo_realized; taxlib used raw fill prices); (f) tax feedback with deposits. taxlib scales the whole account and every later fill by
  S = 1 - sum(X / W) (exact for a scale-invariant strategy without deposits; with deposits it also scales every later deposit, which
  understates wealth). Here the after-tax account is m x the engine account; m changes only at a tax payment (m <- m - X / W of the
  previous close) and at a deposit (m <- (m W + D) / (W + D), and the after-tax BTC is brought to m x the engine's BTC by a
  reconciliation buy at the previous close plus the core cost); every engine fill is scaled by the m in force. Without deposits this is
  taxlib exactly (checked on synthetic ledgers); with deposits it is exact for a scale-invariant strategy (checked against a synthetic
  fixed-fraction strategy that really pays its taxes). The approximation for the real engine (band, minimum order, caps) is measured in
  the run by an exact engine calibration (D-D2-9).
D-D2-3 D2.1. Ledgers: V7ns at 85 USD (price-dependent minimum), 85 + 25 USD a month (each month start from 2014-02-01, the engine's monthly
  convention) and 1,000 USD (fixed 10 USD), 2014-01-01..2025-12-08, cex0. Rule types F20, F40, X20, X40, RR (the note's RULES). TAXMIN =
  "the specific lot that minimizes tax at each sale" (PREREG): at each sale the lots are sold in order of the tax per unit sold under the
  rule type, rate x (proceeds - basis), rate = the short rate if held < 365 days, else 0 under X (exempt; long-held losses are not
  deductible) or the long rate; ties by higher basis, then older. Under F rules this is HIFO. (The note's rule-agnostic TAXMIN order is
  used only in D2.4, the note's own kernel.) Metric: after-tax terminal wealth (the account after the liquidation tax). Decision: uplift =
  TW(method) / TW(FIFO) - 1 >= +2% at all three account sizes under a rule type -> that rule type is listed as a question for the owner's
  accountant for that method; a rule type meeting it at some sizes only is reported as size-dependent and not listed. Arm status (2.9):
  passed when the method is listed under at least one rule type, else failed.
D-D2-4 D2.2. Part 1 (t*): the full span 2014-01-01..2025-12-08 at 85 and 85 + 25 USD. Flat rate t: V7ns rule rs = rl = t; holding-period
  discount variant rs = t, rl = t / 2 (cross-offset, carry-forward). Hold: 85 USD and each deposit buy BTC at the daily close of their day
  (2.5); "sold at the end" = a liquidation tax under the same rule; "never sold" = no tax. After-tax CAGR = the annualized after-tax
  time-weighted return (tax payments are losses, deposits are flows, the liquidation tax enters on the last day; years = days / 365.25).
  t* = the rate where V7ns's after-tax CAGR equals hold's: a grid scan at t = 0, 0.05, ..., 0.95, 0.999, then bisection (40 steps) in the
  first bracket with a sign change; t* = 0 when hold is ahead pre-tax; reported as ">= 99.9%" when V7ns is still ahead at 99.9%; more
  than one sign change on the grid is flagged. Cells: lot method FIFO, HIFO x flat, discount x hold sold, never sold x 0, 25 USD a month
  (16). Flag for the owner if t* < 50% in any never-sold cell (PREREG; the source note's extra condition, a 10-point forward haircut,
  is not in PREREG and is not applied). Part 2 (windows): 84 five-year windows (starts at each month start 2014-01..2020-12, last day
  start + 60 months - 1 day; the last ends 2025-11-30), 85 USD with and without 25 USD at each month start after the start. Rule types:
  NO20, NO40 (no loss offset, FIFO lots), AVG20, AVG40 (pooling with offset and carry-forward), and for reference F20, F40 (FIFO) and
  B45|F20 (the bot reclassified at 45% flat, hold under F20; out_of_box-H6). Per rule type: P(V7ns after-tax TW > hold after-tax TW,
  hold liquidated under the same rule, F20 for B45), P against hold never sold, the median paired after-tax CAGR gap (points), each over
  all 84 windows and by halves of the start dates (2014-01..2017-06, 2017-07..2020-12; 42 each). Descriptive beside: t* per window (FIFO,
  flat, both hold variants). Output only (status 'ran'); no rule is chosen.
D-D2-5 D2.3. 85 and 85 + 25 USD, 2014-01-01..2025-12-08: V7ns, v7z (share 0), V7ns + D1.3 drift absorption, v7z + drift absorption (the
  low-turnover core). Metrics: sells a year (all, core, BID), buys a year, pre-tax CAGR (time-weighted, deposits as flows) and MaxDD (unit
  NAV), after-tax CAGR under F20 and under B45 (FIFO, the kernel of D-D2-2), the after-tax gap of each variant against V7ns under the same
  rule, and each variant under F20 against V7ns under B45 (the note's classification-hedge number; the note's ">= 2 points" is reported,
  not applied: PREREG makes D2.3 output only). Status 'ran'.
D-D2-6 D2.4. Port of synth/after_tax_goal_by_rule_type/code/taxkern.py::sim (numba) and of the bootstrap of mc_tax.py / goal_feasibility
  mc.py (sb_index, drift_shift, cliff 52 USD and drag 3.5 points a year), with inputs rebuilt from this research's engine: V7ns at 85 USD
  without deposits, cex0, 2014-01-01..2025-12-08 (S1 + S2; the note's source ran to 2026-12-08, inside S3): the engine close's daily BTC
  return, V7ns's daily return, its end-of-day BTC share, its previous-day exposure (drift shift), trade-day and target-cut flags and the
  core and BID sell counts from the ledger. Rows H0 (history) and H1 (central: BTC mean-log 15%/yr drift shift, 50% timing haircut),
  deposits 0 and 25 USD a month (day floor(m x 30.4375)), horizons 365 / 1,096 / 1,826 days. The note's stationary bootstrap (mean
  block 60 days, 10,000 paths) with seed lib.seed_of(204) (one index stream for every configuration, as the note). Rule X40 only (short
  40%, long-held exempt). Configurations: V-TAXMIN (the note's lot order, lotm 2), V-HS30 (a 30% never-sold hold sleeve of the start
  capital and of every deposit, V7ns-FIFO on the rest), V-FIFO and hold beside. Metrics (the note's summ_pair): median after-tax CAGR
  (time-weighted), median MaxDD of the after-tax TWR path, P(beat hold), CVaR5. Decision (strict reading, all cells): in each of the
  four cells (H0, H1 x 0, 25 USD) at 3 y and at 5 y, median CAGR(HS30) >= median CAGR(TAXMIN) + 0.5 point and median MaxDD(HS30) >=
  median MaxDD(TAXMIN) - 3 points -> recorded as an option to raise privately with the accountant (status passed), else failed. The
  note's own pre-set cell (central, no deposits) is reported beside. Calibration (the note's pre-set bar): the kernel in historical order
  (one path) vs the exact-ledger kernel at 85 USD under F20 and F40, FIFO and HIFO: after-tax wealth within 10%, long-held share of
  realized gains within 5 points; a miss is printed beside every D2.4 number. Counted variant (decides nothing): the same runs with the
  mean block set to the Politis-White block of V7ns's daily returns (floor 10).
D-D2-7 D2.5. On the D2.1 ledgers (85, 85 + 25, 1,000 USD), FIFO lots, no tax feedback (the tax stream is computed on the pre-tax ledger):
  at each day's engine close, after that day's fills, every open lot with close / basis - 1 <= -L (L = 10%, 20%) is sold at the bid and
  rebought at the ask at once: the realized loss is lot x (close x (1 - hs) - basis), the new lot's basis is close x (1 + hs) and its
  acquisition day the harvest day (it goes to the back of the FIFO queue); hs = the CEX.IO half-spread of the last quote minute of that
  UTC day (alt_day, from 2024-09-30; read only up to 2025-12-08 23:59), else 2.2 bp (2.6). The spread paid, lot x close x 2 hs, is a cash
  cost (the engine's later fills are unchanged). Tax: flat 20% and 40%, annual netting with carry-forward, paid on 1 January of the next
  year; liquidation on 2025-12-08. Metric: PV at 5% a year (to 2014-01-01, payments at their dates) of the tax without harvesting minus
  the tax with harvesting, minus the PV of the spread; also in % of the PV of the tax without harvesting, and harvests a year. Output
  only, labelled an upper bound (wash-sale-type and same-day matching rules are not modelled; legality is the accountant's question).
D-D2-8 TRIALS. Arms (family deterministic, kind test): D2.1-HIFO, D2.1-TAXMIN, D2.2, D2.3, D2.4-HS30, D2.5-L10, D2.5-L20; counted variant
  D2.4-HS30-pwblock; infrastructure keys for the development checks and for the benchmark runs (FIFO ledgers, hold, bootstrap inputs,
  calibrations). No arm of D2 is on the proposal list of 2.8 (i).
D-D2-9 EXACT ENGINE CALIBRATION of D-D2-2 (decides nothing). F20 and F40, FIFO and HIFO, at 85 and 85 + 25 USD: the tax is paid inside the
  engine as a withdrawal (a negative deposit landing on the first bar of 1 January), iterated year by year (the tax of year y is computed
  on the ledger of the run that already pays the taxes of the earlier years); the engine then sells at its next decision as its target
  asks (a shortfall under the band is carried as negative cash at 0%, as the engine does). After-tax TW of this run (its value minus the
  liquidation tax) vs the kernel's.
D-D2-10 ABORTED FIRST ATTEMPT. The first registered attempt (2026-12-17 11:46 UTC) crashed at the start of D2.2's windows (deps_for passed a
  tz-aware timestamp to lib.T); D2.1 had been computed in memory, but nothing was written, printed or inspected. Its 9 keys (8 arms and the
  infrastructure key) are set to 'archived' in out/trials.jsonl with that note. deps_for now passes dates as strings; the whole of main() was then
  dry-run on a synthetic toy engine (temporary register) before this rerun, which is the registered run (new keys: the code hash changed).
NOT READ. No S3 value is read or printed: every engine run is cut at its window end (by 2025-12-08), the D2.4 bootstrap source ends
  2025-12-08 and CEX.IO quotes are read to 2025-12-08 23:59. The engine set-up (inputs) spans the store; nothing after a window's end
  enters a result. No vault_open is owed (2.9). No download.
"""
import os, sys, json, time, math
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib
import lib_engine as LE
import lib_stats as LS
import b_D1 as D1                                   # read-only reuse of D1's switchable engine (its hash enters every key)

SEEDS = {f'D2.{i}': lib.seed_of(200 + i) for i in range(1, 6)}
OUTD = os.path.join(lib.OUT, 'D2')
START, END = '2014-01-01', '2025-12-08'
LONG = 365
TT = D1.TT
DAY = pd.Timedelta(days=1)

def code_files():
    return [os.path.join(HERE, f) for f in ('b_D2.py', 'b_D1.py', 'lib.py', 'lib_engine.py', 'lib_stats.py')]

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
    os.makedirs(OUTD, exist_ok=True)
    with open(os.path.join(OUTD, 'run_log.txt'), 'a') as f: f.write(msg + '\n')

# ================================================================== engine wrapper (D-D2-1)
_CAPC = {}
def _capture(start, ex, share):
    start = str(TT(start).date()); k = (start, ex, float(share))
    if k not in _CAPC:
        B = LE.inputs()
        _CAPC[k] = D1.SIM_CAP({}, B['I'], start=start, capital=100., F=B['F'], trips=B['trips'][ex], rf=B['RF'] * 0., exchange=ex,
                              funding=B['FUND'], P=B['P'], short=0., share=float(share))
        while len(_CAPC) > 3: _CAPC.pop(next(iter(_CAPC)))
    return _CAPC[k]

def run_eng(key, start, end, capital, deps=(), share=1., drift=False, ex='cex0', min_rule='auto'):
    """one engine run (V7ns: share 1; v7z: share 0), cut at `end`, with deposits [(ts, usd)] (negative = withdrawal) and D1.3's drift
    switch. Needs a registered trial key (2.9). Returns days (value, exposure, cash, btc, target) for start..end, the ledger L (bar t,
    engine day, track, side, price, btc, basis/proceeds per BTC after costs) and the cost levels."""
    lib.register().require(key)
    B = LE.inputs(); I = B['I']; P = B['P']; n = P.n
    a = list(_capture(start, ex, share)); mr = LE.min_rule_X(capital, min_rule)
    a[11] = float(capital); a[24] = LE.deposit_bars(list(deps)) if len(deps) else np.zeros(n)
    a[31] = float(mr['minabs']); a[32] = 0.; a[33] = float(mr['minbtc'])
    a[9] = D1.end_bar(end)
    R = D1.ENG_D1(*a, np.zeros(n), np.full(n, np.nan), 0., 0., 1 if drift else 0)
    eq, xp, lt, lk, ls, lp, lq, lm = R[:8]; cs, bt = R[23], R[24]; dtg = R[28]
    idx = I['idx']; m = (idx >= TT(start)) & (idx <= TT(end))
    D = pd.DataFrame(dict(value=eq, exposure=xp, cash=cs, btc=bt, target=dtg), index=idx)[m]
    fee = LE.EX[ex]; taker = fee['ft'] + fee['slip']
    lt = lt.astype(np.int64); dayi = np.asarray(I['day'])[lt] if len(lt) else np.zeros(0, np.int64)
    side = np.where(ls > 0, 1, -1); core = lk == 0
    eff = np.where(side > 0, lp * (1 + np.where(core, taker, fee['fm'])), lp * (1 - taker))
    L = pd.DataFrame(dict(t=lt, day=idx[dayi] if len(lt) else pd.DatetimeIndex([], tz='UTC'), track=np.select([lk == 0, lk == 1], ['CORE', 'BID'], 'SHORT'),
                          side=side, price=lp, btc=lq, px=eff))
    return dict(days=D, L=L, taker=taker, fee=fee, capital=float(capital), deps=list(deps), start=TT(start), end=TT(end))

def neutral_check(key, start=START, end=END, capital=85., monthly=0., share=1.):
    """run_eng vs lib_engine.run with the same deposits and share: max abs difference of the daily value up to `end` (prints no value)"""
    deps = [(d, x) for d, x in LE.monthly_deposits(start, monthly, end=end) if d <= TT(end)] if monthly else []
    X = dict(dep=LE.deposit_bars(deps)) if deps else None
    r0 = LE.run('cex0', X=X, capital=capital, start=start, key=key, short=0., no_rf=True, share=share)
    r1 = run_eng(key, start, end, capital, deps=deps, share=share)
    v0 = r0['days'].value; v0 = v0[(v0.index >= TT(start)) & (v0.index <= TT(end))]; v1 = r1['days'].value
    same = bool(v0.index.equals(v1.index))
    L0 = r0['L']; L0 = L0[L0.time < TT(end) + DAY + pd.Timedelta(minutes=1)]
    return dict(start=str(start), end=str(end), capital=capital, monthly=monthly, share=share, same_days=same,
                max_abs_diff=float(np.max(np.abs(v0.values - v1.reindex(v0.index).values))) if same else None, ledger_rows_equal=bool(len(L0) == len(r1['L'])))

# ================================================================== exact-ledger tax kernel (D-D2-2)
RULES = {  # name: (rs, rl, exempt)  (the note's RULES, gains-tax types only)
    'T0': (0., 0., 0), 'F20': (.2, .2, 0), 'F40': (.4, .4, 0), 'X20': (.2, 0., 1), 'X40': (.4, 0., 1), 'RR': (.4, .2, 0), 'B45': (.45, .45, 0)}

def rule_of(name):
    """'F20' etc. -> dict(kind='net', ...); 'NO20' / 'NO40' no loss offset; 'AVG20' / 'AVG40' average-cost pooling; ('flat', t) and
    ('disc', t) for D2.2's t* search"""
    if isinstance(name, tuple):
        k, t = name
        if k == 'flat': return dict(kind='net', rs=float(t), rl=float(t), ex=0, name=f'flat{t:.4f}')
        if k == 'disc': return dict(kind='net', rs=float(t), rl=float(t) / 2., ex=0, name=f'disc{t:.4f}')
        raise ValueError(name)
    if name.startswith('NO'): r = int(name[2:]) / 100.; return dict(kind='noff', rs=r, rl=r, ex=0, name=name)
    if name.startswith('AVG'): r = int(name[3:]) / 100.; return dict(kind='avg', rs=r, rl=r, ex=0, name=name)
    rs, rl, ex = RULES[name]; return dict(kind='net', rs=rs, rl=rl, ex=ex, name=name)

def taxdue(S, Lg, carry, rs, rl, exempt):
    """taxkern._taxdue: tax on a year's short (S) and long (Lg) net realized gains with the loss carried in; returns (tax, new carry)"""
    s1 = S + carry; l1 = 0. if exempt else Lg
    if s1 < 0 and l1 > 0:
        m = min(-s1, l1); s1 += m; l1 -= m
    if l1 < 0 and s1 > 0:
        m = min(-l1, s1); l1 += m; s1 -= m
    return rs * max(s1, 0.) + rl * max(l1, 0.), min(s1, 0.) + min(l1, 0.)

def ledger_inputs(r, close):
    """arrays of one engine run for the kernel: days, W (value), btc, close, deposits by day, fills (engine day index, signed BTC, price
    after costs) in engine order"""
    D = r['days']; days = D.index; n = len(days)
    c = close.reindex(days).values.astype(float)
    if np.isnan(c).any(): raise RuntimeError('engine close missing on a window day')
    dep = np.zeros(n); pos = {d: i for i, d in enumerate(days)}
    for ts, x in r['deps']:
        d = TT(ts).normalize()
        if d in pos: dep[pos[d]] += x
    L = r['L']; td = np.array([pos[d] for d in L.day], np.int64) if len(L) else np.zeros(0, np.int64)
    return dict(days=days, W=D.value.values.astype(float), btc=D.btc.values.astype(float), close=c, dep=dep, cap0=r['capital'],
                td=td, q=(L.side.values * L.btc.values).astype(float), px=L.px.values.astype(float), track=L.track.values, rec_cost=float(r['taker']))

class Lots:
    """open lots: units, basis per BTC (after costs), acquisition day index; sale orders FIFO, HIFO, TAXMIN (rule-specific, D-D2-3)"""
    def __init__(self):
        self.q = []; self.b = []; self.a = []; self.head = 0
    def buy(self, q, b, a):
        if q > 1e-15: self.q.append(float(q)); self.b.append(float(b)); self.a.append(int(a))
    def total(self): return float(sum(self.q[self.head:]))
    def _order(self, method, P, day, rule):
        while self.head < len(self.q) and self.q[self.head] <= 1e-15: self.head += 1
        if method == 'FIFO': return range(self.head, len(self.q))
        ix = np.arange(self.head, len(self.q)); qq = np.asarray(self.q[self.head:]); ix = ix[qq > 1e-15]
        if not len(ix): return []
        b = np.asarray(self.b)[ix]
        if method == 'HIFO': return ix[np.lexsort((ix, -b))]
        if method == 'TAXMIN':
            age = day - np.asarray(self.a)[ix]; lng = age >= LONG
            rate = np.where(lng, 0. if rule['ex'] else rule['rl'], rule['rs'])
            return ix[np.lexsort((ix, -b, rate * (P - b)))]
        raise ValueError(method)
    def sell(self, qty, P, day, method, rule):
        """sell qty units at proceeds P per BTC: returns (short gain, long gain, units sold)"""
        gS = gL = 0.; rem = qty
        for i in self._order(method, P, day, rule):
            if rem <= 1e-15: break
            x = self.q[i]
            if x <= 1e-15: continue
            a = min(rem, x); g = a * (P - self.b[i])
            if day - self.a[i] >= LONG: gL += g
            else: gS += g
            self.q[i] = x - a; rem -= a
        return gS, gL, qty - rem
    def open_lots(self):
        return [(i, self.q[i], self.b[i], self.a[i]) for i in range(self.head, len(self.q)) if self.q[i] > 1e-15]

class Pool:
    """average-cost pool (AVG rule types)"""
    def __init__(self): self.Q = 0.; self.K = 0.
    def buy(self, q, b, a):
        if q > 1e-15: self.Q += q; self.K += q * b
    def total(self): return self.Q
    def sell(self, qty, P, day, method, rule):
        q = min(qty, self.Q)
        if q <= 1e-15: return 0., 0., 0.
        avg = self.K / self.Q; self.K -= q * avg; self.Q -= q
        if self.Q <= 1e-15: self.Q = 0.; self.K = 0.
        return q * (P - avg), 0., q

def _year_tax(rule, S, Lg, pos, carry):
    if rule['kind'] == 'noff': return rule['rs'] * pos, 0.
    if rule['kind'] == 'avg': return taxdue(S + Lg, 0., carry, rule['rs'], rule['rs'], 0)
    return taxdue(S, Lg, carry, rule['rs'], rule['rl'], rule['ex'])

def tax_kernel(led, rule, method='FIFO', feedback=True, liquidate=True, harvest=None, keep_path=False):
    """after-tax result of one exact ledger under a rule type and lot method (D-D2-2). feedback=True: tax payments come out of the
    account (the m-scaling); False: taxes are computed on the pre-tax ledger and nothing is sold to pay them (D2.5, D-D2-9).
    harvest: dict(L=loss threshold, hs=array of half-spreads by day) for D2.5. Returns the after-tax terminal wealth, the pre-tax value,
    the tax payments [(day index, usd)], the liquidation tax, realized short and long gains, the after-tax TWR CAGR and MaxDD."""
    if isinstance(rule, str) or isinstance(rule, tuple): rule = rule_of(rule)
    days = led['days']; n = len(days); W = led['W']; btc = led['btc']; C = led['close']; dep = led['dep']
    td, q, px = led['td'], led['q'], led['px']; nt = len(td); k = 0
    book = Pool() if rule['kind'] == 'avg' else Lots()
    yrs = days.year.values
    m = 1.; S = Lg = pos = carry = 0.; cumS = cumL = 0.; pays = []; ndisp = 0; nharv = 0; spread = []; A = np.empty(n); check = 0.
    def book_sale(gS, gL):
        nonlocal S, Lg, pos, cumS, cumL, ndisp
        S += gS; Lg += gL; cumS += gS; cumL += gL; ndisp += 1
        if rule['kind'] == 'noff' and gS + gL > 0: pos += gS + gL
    for i in range(n):
        if i > 0 and yrs[i] != yrs[i - 1]:
            tax, carry = _year_tax(rule, S, Lg, pos, carry); S = Lg = pos = 0.
            if tax > 0:
                if feedback:
                    Av = m * W[i - 1]; X = min(tax, max(Av, 0.))
                    if X > 0:
                        f = X / Av; qs = f * book.total()
                        if qs > 1e-15:
                            gS, gL, _ = book.sell(qs, C[i - 1], i, method, rule); book_sale(gS, gL)
                        m -= X / W[i - 1]; pays.append((i, X))
                else:
                    pays.append((i, tax))
        if dep[i] != 0 and i > 0 and feedback and abs(m - 1.) > 1e-15:
            Wp = W[i - 1]; mn = (m * Wp + dep[i]) / (Wp + dep[i]); dq = (mn - m) * btc[i - 1]
            if dq > 1e-15: book.buy(dq, C[i - 1] * (1 + led['rec_cost']), i)
            elif dq < -1e-15:
                gS, gL, _ = book.sell(-dq, C[i - 1] * (1 - led['rec_cost']), i, method, rule); book_sale(gS, gL)
            m = mn
        while k < nt and td[k] == i:
            x = m * q[k]
            if x > 0: book.buy(x, px[k], i)
            elif x < 0:
                gS, gL, _ = book.sell(min(-x, book.total()), px[k], i, method, rule); book_sale(gS, gL)
            k += 1
        if harvest is not None and isinstance(book, Lots):
            hs = harvest['hs'][i]; Pc = C[i]
            for (j, x, b, a) in book.open_lots():
                if Pc / b - 1. <= -harvest['L']:
                    g = x * (Pc * (1 - hs) - b)
                    if i - a >= LONG: book_sale(0., g)
                    else: book_sale(g, 0.)
                    book.q[j] = 0.; book.buy(x, Pc * (1 + hs), i); nharv += 1; spread.append((i, x * Pc * 2 * hs))
        A[i] = m * W[i]
        if feedback: check = max(check, abs(book.total() - m * btc[i]) / max(m * btc[i], 1e-9) if btc[i] > 1e-9 else book.total())
    # liquidation at the last close
    liq = 0.
    if liquidate:
        Pz = C[n - 1]
        if isinstance(book, Pool):
            g = book.Q * Pz - book.K; liq, _ = _year_tax(rule, S + g, 0., 0., carry)
        else:
            uS = uL = upos = 0.
            for (j, x, b, a) in book.open_lots():
                g = x * (Pz - b)
                if (n - 1) - a >= LONG: uL += g
                else: uS += g
                if g > 0: upos += g
            if rule['kind'] == 'noff': liq = rule['rs'] * (pos + upos)
            else: liq, _ = taxdue(S + uS, Lg + uL, carry, rule['rs'], rule['rl'], rule['ex'])
    open_tax = _year_tax(rule, S, Lg, pos, carry)[0]          # the last (open) year's tax on its realized gains alone (D-D2-9)
    pre = W[n - 1]; Aend = A[n - 1]
    tw = (Aend - liq) if feedback else (pre - sum(x for _, x in pays) - liq)
    # after-tax TWR: deposits are flows, tax payments are losses, the liquidation tax enters the last day
    if feedback:
        prev = np.r_[led['cap0'], A[:-1]]; r_ = np.where(prev > 1e-12, (A - dep) / np.where(prev > 1e-12, prev, 1.) - 1., 0.)   # a wiped account stays at 0
        if liquidate and Aend > 0 and prev[-1] > 1e-12: r_[-1] = (Aend - liq - dep[-1]) / prev[-1] - 1.
        nav = np.cumprod(1 + r_); yrs_ = n / 365.25
        cagr = float(np.sign(nav[-1]) * abs(nav[-1]) ** (1 / yrs_) - 1); mdd = float((nav / np.maximum.accumulate(np.r_[1., nav])[1:] - 1).min())
    else:
        cagr = mdd = np.nan
    out = dict(tw=float(tw), pre=float(pre), pays=pays, tax_paid=float(sum(x for _, x in pays)), liq=float(liq), open_tax=float(open_tax), rS=float(cumS), rL=float(cumL),
               cagr=cagr, mdd=mdd, m_end=float(m), n_disposals=int(ndisp), n_harvest=int(nharv), spread=spread, lots_check=float(check))
    if keep_path: out['A'] = A
    return out

def hold_kernel(days, close, cap0, dep, rule, sold=True):
    """hold (2.5): cap0 and each deposit buy BTC at the daily close of their day; no sale before the end; sold=True: liquidation tax
    under the rule; False: never sold (no tax). Returns the after-tax TW, the after-tax TWR CAGR and MaxDD."""
    if isinstance(rule, str) or isinstance(rule, tuple): rule = rule_of(rule)
    n = len(days); u = np.zeros(n); lots = []
    units = cap0 / close[0]; lots.append((units, close[0], 0))
    for i in range(1, n):
        if dep[i] > 0: lots.append((dep[i] / close[i], close[i], i))
    cum = np.zeros(n); cum[0] = units
    for x, b, a in lots[1:]: cum[a] += x
    u = np.cumsum(cum); A = u * close
    Pz = close[-1]; liq = 0.
    if sold:
        if rule['kind'] == 'avg':
            Q = sum(x for x, _, _ in lots); K = sum(x * b for x, b, _ in lots); liq, _ = taxdue(Q * Pz - K, 0., 0., rule['rs'], rule['rs'], 0)
        elif rule['kind'] == 'noff':
            liq = rule['rs'] * sum(max(x * (Pz - b), 0.) for x, b, _ in lots)
        else:
            uS = sum(x * (Pz - b) for x, b, a in lots if (n - 1) - a < LONG); uL = sum(x * (Pz - b) for x, b, a in lots if (n - 1) - a >= LONG)
            liq, _ = taxdue(uS, uL, 0., rule['rs'], rule['rl'], rule['ex'])
    prev = np.r_[cap0, A[:-1]]; r_ = (A - np.r_[0., dep[1:]]) / prev - 1.
    if sold and A[-1] > 0: r_[-1] = (A[-1] - liq - dep[-1]) / prev[-1] - 1.
    nav = np.cumprod(1 + r_); yrs_ = n / 365.25
    return dict(tw=float(A[-1] - liq), pre=float(A[-1]), liq=float(liq), cagr=float(nav[-1] ** (1 / yrs_) - 1),
                mdd=float((nav / np.maximum.accumulate(np.r_[1., nav])[1:] - 1).min()))

def pretax_path(led):
    """pre-tax TWR CAGR and unit-NAV MaxDD of an engine run (deposits as flows on their day)"""
    W = led['W']; dep = led['dep']; prev = np.r_[led['cap0'], W[:-1]]; r_ = (W - dep) / prev - 1.; nav = np.cumprod(1 + r_)
    return dict(cagr=float(nav[-1] ** (365.25 / len(W)) - 1), mdd=float((nav / np.maximum.accumulate(np.r_[1., nav])[1:] - 1).min()))

# ================================================================== D2.4: port of taxkern.py::sim and the goal_feasibility bootstrap (D-D2-6)
import numba as nb
nb.set_num_threads(min(2, nb.config.NUMBA_NUM_THREADS))
CLIFF, DRAG = 52., 0.035                            # goal_feasibility mc.py
HORS = np.array([365, 1096, 1826], np.int64); HMAX = 1826
TK_RULES = {'T0': (0., 0., 0, 0, 0.), 'F20': (.2, .2, 0, 0, 0.), 'F40': (.4, .4, 0, 0, 0.), 'X20': (.2, 0., 1, 0, 0.), 'X40': (.4, 0., 1, 0, 0.),
            'RR': (.4, .2, 0, 0, 0.), 'B45': (.45, .45, 0, 0, 0.)}   # (rs, rl, exempt, mtm, levy): mc_tax.RULES

def sb_index(n_src, N, H, L, rng):
    """goal_feasibility mc.py::sb_index: stationary bootstrap indices, circular, mean block L"""
    out = np.empty((N, H), dtype=np.int32); cur = rng.integers(0, n_src, N); out[:, 0] = cur
    newb = rng.random((N, H)) < 1. / L; starts = rng.integers(0, n_src, (N, H))
    for t in range(1, H):
        cur = np.where(newb[:, t], starts[:, t], (cur + 1) % n_src); out[:, t] = cur
    return out

def drift_shift(rb, g):
    """goal_feasibility mc.py::drift_shift: d such that mean(log1p(rb - d)) = log1p(g) / 365"""
    tgt = np.log1p(g) / 365.; lo, hi = -0.05, 0.05
    for _ in range(80):
        mid = (lo + hi) / 2
        if np.mean(np.log1p(rb - mid)) > tgt: lo = mid
        else: hi = mid
    return (lo + hi) / 2

@nb.njit(cache=False)
def _tk_order(la, lu, lb, ln, P, t, lotm, prot_lo, prot_hi, use_prot):
    idx = np.empty(ln, np.int64); key = np.empty(ln); m = 0
    for i in range(ln):
        if lu[i] <= 1e-15:
            continue
        age = t - la[i]
        if use_prot and lb[i] < P and age >= prot_lo and age <= prot_hi:
            continue
        idx[m] = i
        if lotm == 0:
            key[m] = la[i]
        elif lotm == 1:
            key[m] = -lb[i]
        else:
            if lb[i] > P:
                key[m] = -1e9 - lb[i]
            elif age >= 365:
                key[m] = -1e6 - lb[i]
            else:
                key[m] = -lb[i]
        m += 1
    o = np.argsort(key[:m], kind='mergesort')
    return idx[:m][o]

@nb.njit(cache=False)
def _tk_sell(la, lu, lb, ln, q, P, t, lotm, prot, out):
    od = _tk_order(la, lu, lb, ln, P, t, lotm, 275, 364, prot)
    rem = q
    for k in range(len(od)):
        if rem <= 1e-15:
            break
        i = od[k]; a = min(rem, lu[i]); g = a * (P - lb[i])
        if t - la[i] >= 365:
            out[1] += g
        else:
            out[0] += g
        lu[i] -= a; rem -= a
    return q - rem

@nb.njit(cache=False)
def _tk_taxdue(S, Lg, carry, rs, rl, exempt):
    s1 = S + carry
    if exempt:
        l1 = 0.
    else:
        l1 = Lg
    if s1 < 0 and l1 > 0:
        m = min(-s1, l1); s1 += m; l1 -= m
    if l1 < 0 and s1 > 0:
        m = min(-l1, s1); l1 += m; s1 -= m
    tax = rs * max(s1, 0.) + rl * max(l1, 0.)
    return tax, min(s1, 0.) + min(l1, 0.)

@nb.njit(cache=False)
def _tk_unreal(la, lu, lb, ln, P, t, outS, outL):
    for i in range(ln):
        if lu[i] > 1e-15:
            g = lu[i] * (P - lb[i])
            if t - la[i] >= 365:
                outL[0] += g
            else:
                outS[0] += g

@nb.njit(cache=False)
def _tk_rebal(la, lu, lb, ln, P, t, target, qv, Wv, lotm, prot, sj, acc):
    dq = target - qv; sold = 0.; moved = 0.
    if dq > 1e-12:
        k = ln[0]; la[0, k] = t; lu[0, k] = dq; lb[0, k] = P; ln[0] = k + 1; qv = target
    elif dq < -1e-12:
        need = -dq
        sold = _tk_sell(la[0], lu[0], lb[0], ln[0], need, P, t, lotm, prot, acc)
        short = need - sold
        if short > 1e-12 and prot:
            mv = short / (1. - sj) if sj < 0.999 else short
            od = _tk_order(la[0], lu[0], lb[0], ln[0], P, t, 0, 0, 0, False)
            for kk in range(len(od)):
                if mv - moved <= 1e-15:
                    break
                i = od[kk]
                a = min(mv - moved, lu[0, i])
                k2 = ln[2]; la[2, k2] = la[0, i]; lu[2, k2] = a; lb[2, k2] = lb[0, i]; ln[2] = k2 + 1
                lu[0, i] -= a; moved += a
            Wv -= moved * P
        qv = qv - sold - moved
        if qv < 0:
            qv = 0.
    return qv, Wv, sold, moved

@nb.njit(parallel=True, cache=False)
def tk_sim(ix, rB, rV, s_eod, trade, cut, nsc, nsb, W0, dep, depday, hors, xhold, lotm, defer, rs, rl, exempt, mtm, levy, cliff, drag):
    """taxkern.py::sim, ported unchanged (lot reconstruction of the V7ns sleeve, a passive hold sleeve, an optional deferred sleeve)"""
    N, H = ix.shape; nh = hors.shape[0]; n = rB.shape[0]
    o_liq = np.zeros((N, nh)); o_pre = np.zeros((N, nh)); o_twr = np.zeros((N, nh)); o_mdd = np.zeros((N, nh))
    o_sell = np.zeros((N, nh)); o_ledg = np.zeros((N, nh)); o_tax = np.zeros((N, nh)); o_rS = np.zeros((N, nh)); o_rL = np.zeros((N, nh))
    o_dep = np.zeros((N, nh))
    MAXL = 2 * H + 64
    for p in nb.prange(N):
        la = np.zeros((3, MAXL), np.int64); lu = np.zeros((3, MAXL)); lb = np.zeros((3, MAXL)); ln = np.zeros(3, np.int64)
        P = 1.0; Wv = W0 * (1. - xhold); qv = 0.
        if xhold > 0:
            la[1, 0] = 0; lu[1, 0] = W0 * xhold / P; lb[1, 0] = P; ln[1] = 1
        S_y = 0.; L_y = 0.; carry = 0.; taxpaid = 0.; cumS = 0.; cumL = 0.; nsell = 0.; nled = 0.; deps = W0
        tot_prev = W0; twr = 1.; pk = 1.; mdd = 0.
        acc = np.zeros(2)
        hi = 0
        for t in range(H):
            j = ix[p, t]
            forced = False
            junction = t > 0 and j != (ix[p, t - 1] + 1) % n
            if t > 0 and t % 365 == 0:
                tot = Wv + (np.sum(lu[1, :ln[1]]) + np.sum(lu[2, :ln[2]])) * P
                tax = 0.
                if levy > 0:
                    tax = levy * tot
                elif mtm:
                    uS = np.zeros(1); uL = np.zeros(1)
                    for k in range(3):
                        _tk_unreal(la[k], lu[k], lb[k], ln[k], P, t, uS, uL)
                    g = S_y + L_y + uS[0] + uL[0] + carry
                    tax = rs * max(g, 0.); carry = min(g, 0.)
                    for k in range(3):
                        for i in range(ln[k]):
                            lb[k, i] = P
                else:
                    tax, carry = _tk_taxdue(S_y, L_y, carry, rs, rl, exempt)
                S_y = 0.; L_y = 0.
                if tax > 0:
                    taxpaid += tax
                    pay = min(tax, Wv); Wv -= pay; rem = tax - pay
                    if pay > 0:
                        forced = True
                    for k in (2, 1):
                        if rem > 1e-12 and ln[k] > 0:
                            acc[0] = 0.; acc[1] = 0.
                            sold = _tk_sell(la[k], lu[k], lb[k], ln[k], rem / P, P, t, lotm if k == 1 and xhold >= 1. else 0, False, acc)
                            S_y += acc[0]; L_y += acc[1]; rem -= sold * P
            dtoday = 0.
            if depday[t] and dep > 0:
                dtoday = dep; deps += dep
                if xhold < 1.:
                    Wv += dep * (1. - xhold); forced = True
                if xhold > 0:
                    k = ln[1]; la[1, k] = t; lu[1, k] = dep * xhold / P; lb[1, k] = P; ln[1] = k + 1
            if xhold < 1. and Wv > 0 and (junction or forced or t == 0):
                acc[0] = 0.; acc[1] = 0.
                qv, Wv, sold, moved = _tk_rebal(la, lu, lb, ln, P, t, s_eod[(j - 1) % n] * Wv / P, qv, Wv, lotm, False, s_eod[(j - 1) % n], acc)
                S_y += acc[0]; L_y += acc[1]; cumS += acc[0]; cumL += acc[1]
                if sold > 1e-12:
                    nsell += 1.
            forced = False
            Pn = P * (1. + rB[j])
            if Wv > 0:
                tot0 = Wv + (np.sum(lu[1, :ln[1]]) + np.sum(lu[2, :ln[2]])) * P
                dr = drag / 365. if tot0 < cliff else 0.
                Wn = Wv * (1. + rV[j] - dr)
                res = (Wn - Wv) - qv * (Pn - P)
                S_y += res; cumS += res
                Wv = Wn
            P = Pn
            nled += nsc[j] + nsb[j]
            if defer and ln[2] > 0:
                for i in range(ln[2]):
                    if lu[2, i] > 1e-15 and (t - la[2, i] >= 365 or cut[j]):
                        g = lu[2, i] * (P - lb[2, i])
                        if t - la[2, i] >= 365:
                            L_y += g; cumL += g
                        else:
                            S_y += g; cumS += g
                        Wv += lu[2, i] * P; lu[2, i] = 0.; forced = True
            if xhold < 1. and (trade[j] or forced):
                acc[0] = 0.; acc[1] = 0.
                prot = defer == 1 and not cut[j]
                qv, Wv, sold, moved = _tk_rebal(la, lu, lb, ln, P, t, s_eod[j] * Wv / P, qv, Wv, lotm, prot, s_eod[j], acc)
                S_y += acc[0]; L_y += acc[1]; cumS += acc[0]; cumL += acc[1]
                if sold > 1e-12:
                    nsell += 1.
            tot = Wv + (np.sum(lu[1, :ln[1]]) + np.sum(lu[2, :ln[2]])) * P
            if tot_prev > 0:
                twr *= (tot - dtoday) / tot_prev
            tot_prev = tot
            if twr > pk:
                pk = twr
            dd = twr / pk - 1.
            if dd < mdd:
                mdd = dd
            if hi < nh and t + 1 == hors[hi]:
                if levy > 0:
                    liq = levy * tot
                elif mtm:
                    uS = np.zeros(1); uL = np.zeros(1)
                    for k in range(3):
                        _tk_unreal(la[k], lu[k], lb[k], ln[k], P, t + 1, uS, uL)
                    liq = rs * max(S_y + L_y + uS[0] + uL[0] + carry, 0.)
                else:
                    uS = np.zeros(1); uL = np.zeros(1)
                    for k in range(3):
                        _tk_unreal(la[k], lu[k], lb[k], ln[k], P, t + 1, uS, uL)
                    liq, _c = _tk_taxdue(S_y + uS[0], L_y + uL[0], carry, rs, rl, exempt)
                o_liq[p, hi] = tot - liq; o_pre[p, hi] = tot
                o_twr[p, hi] = twr * (tot - liq) / tot if tot > 0 else 0.
                o_mdd[p, hi] = mdd; o_sell[p, hi] = nsell; o_ledg[p, hi] = nled; o_tax[p, hi] = taxpaid + liq
                o_rS[p, hi] = cumS; o_rL[p, hi] = cumL; o_dep[p, hi] = deps
                hi += 1
            if t % 64 == 63:
                for k in range(3):
                    m = 0
                    for i in range(ln[k]):
                        if lu[k, i] > 1e-15:
                            la[k, m] = la[k, i]; lu[k, m] = lu[k, i]; lb[k, m] = lb[k, i]; m += 1
                    ln[k] = m
    return o_liq, o_pre, o_twr, o_mdd, o_sell, o_ledg, o_tax, o_rS, o_rL, o_dep

def tk_inputs(r, close):
    """the bootstrap source (D-D2-6) from one engine run (V7ns, 85 USD, no deposits): rows with a return and a previous-day exposure"""
    D = r['days']; c = close.reindex(D.index)
    rB = c.pct_change(); rV = D.value.pct_change(); E0 = D.exposure.shift(1); seod = D.exposure
    L = r['L']; byday = lambda m: L[m].groupby('day').size().reindex(D.index).fillna(0).values.astype(float)
    nsc = byday((L.track == 'CORE') & (L.side < 0)); nsb = byday((L.track == 'BID') & (L.side < 0)); nall = byday(L.track.isin(['CORE', 'BID']))
    tg = D.target.values.astype(float); cut = np.zeros(len(tg), bool); cut[1:] = tg[1:] < tg[:-1] - 1e-9
    ok = rB.notna().values & rV.notna().values & E0.notna().values
    src = dict(days=D.index[ok], rB0=rB.values[ok].astype(float), rV0=rV.values[ok].astype(float), E0=E0.values[ok].astype(float),
               S_EOD=seod.values[ok].astype(float), TRADE=(nall > 0)[ok], CUT=cut[ok], NSC=nsc[ok], NSB=nsb[ok])
    src['TIMING'] = float(src['rV0'].mean() - src['E0'].mean() * src['rB0'].mean())
    return src

def tk_scen(src, g, h):
    d = drift_shift(src['rB0'], g) if g is not None else 0.
    return src['rB0'] - d, src['rV0'] - src['E0'] * d - h * src['TIMING'], d

def tk_depday(H=HMAX):
    dd = np.zeros(H, np.bool_)
    for mm in range(1, 61):
        if int(np.floor(mm * 30.4375)) < H: dd[int(np.floor(mm * 30.4375))] = True
    return dd

def tk_run(src, ix, rB, rV, rule, dep=0., xhold=0., lotm=0, defer=0, W0=85., hors=HORS, depday=None):
    rs, rl, ex, mtm, lev = TK_RULES[rule]
    depday = tk_depday(ix.shape[1]) if depday is None else depday
    o = tk_sim(ix, rB, rV, src['S_EOD'], src['TRADE'], src['CUT'], src['NSC'], src['NSB'], float(W0), float(dep), depday, hors, float(xhold), int(lotm), int(defer),
               float(rs), float(rl), int(ex), int(mtm), float(lev), CLIFF, DRAG)
    return dict(zip(['liq', 'pre', 'twr', 'mdd', 'sell', 'ledg', 'tax', 'rS', 'rL', 'dep'], o))

def tk_cagr(x, hi, hors=HORS):
    return np.sign(x) * np.abs(x) ** (1. / (hors[hi] / 365.)) - 1.

def tk_summ(v, hd, hi):
    """mc_tax.summ_pair (the note's metrics) for one horizon"""
    cv = tk_cagr(v['twr'][:, hi], hi); ch = tk_cagr(hd['twr'][:, hi], hi); w = np.sort(cv); k = max(1, int(0.05 * len(w)))
    rs_, rl_ = v['rS'][:, hi].sum(), v['rL'][:, hi].sum()
    return dict(p_beat=float(np.mean(v['liq'][:, hi] > hd['liq'][:, hi])), p_beat_hold_unsold=float(np.mean(v['liq'][:, hi] > hd['pre'][:, hi])),
                gap_med=float(np.median(cv - ch)), cagr_v=float(np.median(cv)), cagr_h=float(np.median(ch)), cagr_v_p5=float(np.percentile(cv, 5)), cvar5_v=float(w[:k].mean()),
                mdd_v_p50=float(np.median(v['mdd'][:, hi])), mdd_v_p10=float(np.percentile(v['mdd'][:, hi], 10)), mdd_h_p50=float(np.median(hd['mdd'][:, hi])),
                sells_per_yr=float(np.median(v['sell'][:, hi]) / (HORS[hi] / 365.)), long_share_realized=float(rl_ / (rs_ + rl_)) if (rs_ + rl_) != 0 else None,
                end_med_v=float(np.median(v['liq'][:, hi])), end_med_h=float(np.median(hd['liq'][:, hi])))

# ================================================================== the entries
SIZES = {'85': (85., 0.), '85+25': (85., 25.), '1000': (1000., 0.)}
D21_RULES = ('F20', 'F40', 'X20', 'X40', 'RR')

def deps_for(start, end, monthly):
    s, e = str(TT(start).date()), str(TT(end).date())          # lib.T takes no tz-aware timestamp (crash of the first attempt, D-D2-10)
    return [(d, x) for d, x in LE.monthly_deposits(s, monthly, end=e) if d <= TT(e)] if monthly else []

def full_runs(Kinf, close):
    """V7ns ledgers of D2.1 (and D2.2 part 1, D2.3, D2.4, D2.5), 2014-01-01..2025-12-08"""
    R = {}
    for nm, (cap, mo) in SIZES.items():
        r = run_eng(Kinf, START, END, cap, deps=deps_for(START, END, mo)); R[nm] = dict(run=r, led=ledger_inputs(r, close))
    return R

def run_d21(R):
    out = {}
    for nm, x in R.items():
        led = x['led']; o = {}
        for rule in D21_RULES:
            res = {m: tax_kernel(led, rule, m) for m in ('FIFO', 'HIFO', 'TAXMIN')}
            o[rule] = {m: dict(tw=v['tw'], cagr=v['cagr'], tax_paid=v['tax_paid'], liq=v['liq'], rS=v['rS'], rL=v['rL'], lots_check=v['lots_check'],
                               uplift=v['tw'] / res['FIFO']['tw'] - 1.) for m, v in res.items()}
        o['T0'] = dict(tw=tax_kernel(led, 'T0', 'FIFO')['tw'], pre=float(led['W'][-1]), **pretax_path(led))
        out[nm] = o
    dec = {}
    for m in ('HIFO', 'TAXMIN'):
        per = {}
        for rule in D21_RULES:
            ups = {nm: out[nm][rule][m]['uplift'] for nm in R}; at = [nm for nm, u in ups.items() if u >= .02]
            per[rule] = dict(uplift=ups, sizes_met=at, listed=len(at) == len(R), size_dependent=0 < len(at) < len(R))
        dec[m] = dict(per_rule=per, listed_rules=[r for r in D21_RULES if per[r]['listed']], met=any(per[r]['listed'] for r in D21_RULES))
    return dict(cells=out, decision=dec)

def _gap(led, close_days, rule, method, sold):
    """V7ns after-tax CAGR minus hold's for a rule (t* search)"""
    v = tax_kernel(led, rule, method)['cagr']
    h = hold_kernel(close_days[0], close_days[1], led['cap0'], led['dep'], rule, sold=sold)['cagr']
    return v - h

def tstar(led, cd, kind, method, sold, steps=30):
    """D-D2-4: the flat (or discount) rate t where V7ns's after-tax CAGR equals hold's"""
    grid = [round(x, 3) for x in np.arange(0., .951, .05)] + [.999]
    f = [_gap(led, cd, (kind, t), method, sold) for t in grid]
    sgn = [x > 0 for x in f]; changes = sum(1 for a, b in zip(sgn[:-1], sgn[1:]) if a != b)
    res = dict(grid=grid, gap=f, sign_changes=changes, multiple_crossings=changes > 1)
    if not sgn[0]: res.update(tstar=0., label='hold ahead pre-tax'); return res
    if all(sgn): res.update(tstar=None, label='>= 99.9%'); return res
    j = next(i for i in range(len(sgn) - 1) if sgn[i] and not sgn[i + 1]); lo, hi = grid[j], grid[j + 1]
    for _ in range(steps):
        mid = (lo + hi) / 2
        if _gap(led, cd, (kind, mid), method, sold) > 0: lo = mid
        else: hi = mid
    res.update(tstar=(lo + hi) / 2, label='crossing'); return res

def close_days(led): return (led['days'], led['close'])

D22_RULES = ('NO20', 'NO40', 'AVG20', 'AVG40', 'F20', 'F40', 'B45')
D22_HOLD_RULE = {'B45': 'F20'}
D22_STARTS = pd.date_range('2014-01-01', '2020-12-01', freq='MS', tz='UTC')

def run_d22(R, K, Kinf, close):
    # part 1: t* on the full span
    p1 = {}
    for nm in ('85', '85+25'):
        led = R[nm]['led']; cd = close_days(led)
        for m in ('FIFO', 'HIFO'):
            for kind in ('flat', 'disc'):
                for sold in (True, False):
                    p1[f'{nm}|{m}|{kind}|{"sold" if sold else "never_sold"}'] = tstar(led, cd, kind, m, sold)
    never = {k: v for k, v in p1.items() if k.endswith('never_sold')}
    flag = any(v['tstar'] is not None and v['tstar'] < .5 for v in never.values())
    # part 2: 5-year windows
    rows = []; t0 = time.time()
    for i, s in enumerate(D22_STARTS):
        e = s + pd.DateOffset(months=60) - DAY
        for mo in (0., 25.):
            r = run_eng(Kinf, s, e, 85., deps=deps_for(s, e, mo)); led = ledger_inputs(r, close); cd = close_days(led)
            row = dict(start=s, end=e, monthly=mo, half=1 if s < TT('2017-07-01') else 2, pre_v=float(led['W'][-1]), **{f'pre_{k}': v for k, v in pretax_path(led).items()})
            hn = hold_kernel(cd[0], cd[1], 85., led['dep'], 'T0', sold=False); row.update(hold_never_tw=hn['tw'], hold_never_cagr=hn['cagr'])
            for rule in D22_RULES:
                v = tax_kernel(led, rule, 'FIFO'); h = hold_kernel(cd[0], cd[1], 85., led['dep'], D22_HOLD_RULE.get(rule, rule), sold=True)
                row.update({f'{rule}_v_tw': v['tw'], f'{rule}_v_cagr': v['cagr'], f'{rule}_h_tw': h['tw'], f'{rule}_h_cagr': h['cagr']})
            for sold in (True, False):
                ts = tstar(led, cd, 'flat', 'FIFO', sold, steps=20); row[f'tstar_{"sold" if sold else "never"}'] = ts['tstar'] if ts['tstar'] is not None else np.inf
                row[f'tstar_{"sold" if sold else "never"}_label'] = ts['label']
            rows.append(row)
        if i % 12 == 0: log(f'D2.2 windows {i + 1}/{len(D22_STARTS)}, {time.time() - t0:.0f} s')
    Wn = pd.DataFrame(rows); summ = {}
    for mo in (0., 25.):
        X = Wn[Wn.monthly == mo]; s_ = {}
        for rule in D22_RULES:
            beat = X[f'{rule}_v_tw'] > X[f'{rule}_h_tw']; beat_n = X[f'{rule}_v_tw'] > X.hold_never_tw; gap = (X[f'{rule}_v_cagr'] - X[f'{rule}_h_cagr']) * 100
            s_[rule] = dict(p_beat=float(beat.mean()), p_beat_h1=float(beat[X.half == 1].mean()), p_beat_h2=float(beat[X.half == 2].mean()),
                            p_beat_never_sold=float(beat_n.mean()), gap_med_pts=float(gap.median()), gap_p10_pts=float(gap.quantile(.1)), gap_p90_pts=float(gap.quantile(.9)),
                            gap_med_h1=float(gap[X.half == 1].median()), gap_med_h2=float(gap[X.half == 2].median()),
                            v_cagr_med=float(X[f'{rule}_v_cagr'].median()), h_cagr_med=float(X[f'{rule}_h_cagr'].median()), hold_rule=D22_HOLD_RULE.get(rule, rule))
        s_['pre_tax'] = dict(p_beat=float((X.pre_v > X.hold_never_tw).mean()), gap_med_pts=float(((X.pre_cagr - X.hold_never_cagr) * 100).median()))
        for v in ('sold', 'never'):
            ts = X[f'tstar_{v}']; s_[f'tstar_{v}'] = dict(median=float(ts.median()), p10=float(ts.quantile(.1)), share_below_50=float((ts < .5).mean()),
                                                         share_zero=float((ts == 0).mean()), share_ge_999=float(np.isinf(ts).mean()))
        summ[str(int(mo))] = s_
    return dict(part1=p1, flag_tstar_below_50_never_sold=flag, windows=summ, n_windows=len(D22_STARTS)), Wn

def run_d23(R, Kinf, close):
    out = {}
    for nm in ('85', '85+25'):
        cap, mo = SIZES[nm]; deps = deps_for(START, END, mo); o = {}
        for var, share, drift in (('V7ns', 1., False), ('v7z', 0., False), ('V7ns+absorb', 1., True), ('v7z+absorb', 0., True)):
            if var == 'V7ns': led = R[nm]['led']; L = R[nm]['run']['L']
            else:
                r = run_eng(Kinf, START, END, cap, deps=deps, share=share, drift=drift); led = ledger_inputs(r, close); L = r['L']
            yrs = len(led['days']) / 365.25; pp = pretax_path(led)
            f20 = tax_kernel(led, 'F20', 'FIFO'); b45 = tax_kernel(led, 'B45', 'FIFO')
            o[var] = dict(sells_yr=float((L.side < 0).sum() / yrs), core_sells_yr=float(((L.side < 0) & (L.track == 'CORE')).sum() / yrs),
                          bid_sells_yr=float(((L.side < 0) & (L.track == 'BID')).sum() / yrs), buys_yr=float((L.side > 0).sum() / yrs),
                          pre_cagr=pp['cagr'], pre_mdd=pp['mdd'], tw_pre=float(led['W'][-1]), cagr_F20=f20['cagr'], cagr_B45=b45['cagr'], tw_F20=f20['tw'], tw_B45=b45['tw'],
                          mdd_F20=f20['mdd'])
        for var in o:
            o[var]['gap_F20_vs_V7ns_F20_pts'] = (o[var]['cagr_F20'] - o['V7ns']['cagr_F20']) * 100
            o[var]['gap_B45_vs_V7ns_B45_pts'] = (o[var]['cagr_B45'] - o['V7ns']['cagr_B45']) * 100
            o[var]['gap_F20_vs_V7ns_B45_pts'] = (o[var]['cagr_F20'] - o['V7ns']['cagr_B45']) * 100
            o[var]['pre_gap_vs_V7ns_pts'] = (o[var]['pre_cagr'] - o['V7ns']['pre_cagr']) * 100
        out[nm] = o
    return out

def run_d24(R, K, Kv, close):
    src = tk_inputs(R['85']['run'], close); n = len(src['rB0'])
    rng = np.random.default_rng(SEEDS['D2.4']); ix = sb_index(n, 10000, HMAX, 60, rng)
    pw = float(LS.politis_white(src['rV0'], floor=10)) if hasattr(LS, 'politis_white') else None
    cfgs = dict(hold=dict(xhold=1., lotm=0), V_FIFO=dict(xhold=0., lotm=0), V_TAXMIN=dict(xhold=0., lotm=2), V_HS30=dict(xhold=.3, lotm=0))
    def cell_runs(ix_):
        out = {}
        for row, (g, h) in (('H0', (None, 0.)), ('H1', (.15, .5))):
            rB, rV, d = tk_scen(src, g, h)
            for dep in (0., 25.):
                runs = {c: tk_run(src, ix_, rB, rV, 'X40', dep=dep, **kw) for c, kw in cfgs.items()}
                cell = {}
                for c in ('V_FIFO', 'V_TAXMIN', 'V_HS30'):
                    cell[c] = [tk_summ(runs[c], runs['hold'], hi) for hi in range(3)]
                cell['hold'] = [dict(cagr=float(np.median(tk_cagr(runs['hold']['twr'][:, hi], hi))), mdd=float(np.median(runs['hold']['mdd'][:, hi]))) for hi in range(3)]
                dec = {}
                for hi, hn in ((1, '3y'), (2, '5y')):
                    a = cell['V_HS30'][hi]; b = cell['V_TAXMIN'][hi]
                    dec[hn] = dict(cagr_diff_pts=(a['cagr_v'] - b['cagr_v']) * 100, mdd_diff_pts=(a['mdd_v_p50'] - b['mdd_v_p50']) * 100,
                                   cagr_ok=bool(a['cagr_v'] >= b['cagr_v'] + .005), mdd_ok=bool(a['mdd_v_p50'] >= b['mdd_v_p50'] - .03))
                    dec[hn]['met'] = bool(dec[hn]['cagr_ok'] and dec[hn]['mdd_ok'])
                cell['decision'] = dict(per_horizon=dec, met=bool(dec['3y']['met'] and dec['5y']['met']))
                out[f'{row}|dep{int(dep)}'] = cell
        return out
    t0 = time.time(); main_ = cell_runs(ix); log('D2.4 main runs', round(time.time() - t0), 's')
    met_all = all(main_[c]['decision']['met'] for c in main_); met_note_cell = main_['H1|dep0']['decision']['met']
    # calibration: the kernel in historical order vs the exact-ledger kernel (85 USD, no deposits)
    cal = {}; ixh = np.arange(n, dtype=np.int32)[None, :]; hh = np.array([n], np.int64); ddz = np.zeros(n, np.bool_)
    led = R['85']['led']
    for rule in ('F20', 'F40'):
        for lotm, m in ((0, 'FIFO'), (1, 'HIFO')):
            o = tk_run(src, ixh, src['rB0'], src['rV0'], rule, lotm=lotm, hors=hh, depday=ddz)
            ex_ = tax_kernel(led, rule, m)
            rec_liq = float(o['liq'][0, 0]); rec_ls = float(o['rL'][0, 0] / (o['rS'][0, 0] + o['rL'][0, 0])) if (o['rS'][0, 0] + o['rL'][0, 0]) else None
            ex_ls = ex_['rL'] / (ex_['rS'] + ex_['rL']) if (ex_['rS'] + ex_['rL']) else None
            cal[f'{rule}|{m}'] = dict(recon_after_tax=rec_liq, exact_after_tax=ex_['tw'], rel_diff=rec_liq / ex_['tw'] - 1., recon_long_share=rec_ls, exact_long_share=ex_ls,
                                      long_share_diff_pts=(rec_ls - ex_ls) * 100 if rec_ls is not None and ex_ls is not None else None)
    cal_ok = all(abs(v['rel_diff']) <= .10 and (v['long_share_diff_pts'] is None or abs(v['long_share_diff_pts']) <= 5.) for v in cal.values())
    # counted variant: mean block = Politis-White of V7ns's daily returns (floor 10); decides nothing
    var = None
    if pw is not None:
        rng2 = np.random.default_rng(SEEDS['D2.4']); ix2 = sb_index(n, 10000, HMAX, pw, rng2); t0 = time.time(); var = dict(block=pw, cells=cell_runs(ix2))
        log('D2.4 pw-block variant', round(time.time() - t0), 's')
    return dict(src=dict(n_days=n, first=src['days'][0], last=src['days'][-1], timing_pts_yr=src['TIMING'] * 365 * 100, trade_days=int(src['TRADE'].sum()),
                         cut_days=int(src['CUT'].sum()), drift_shift_bp_day_H1=drift_shift(src['rB0'], .15) * 1e4),
                cells=main_, met_all_cells=bool(met_all), met_note_cell=bool(met_note_cell), calibration=dict(cells=cal, ok=bool(cal_ok)), pw_variant=var)

def half_spreads(days):
    """D-D2-7: per UTC day the CEX.IO half-spread of the day's last quote minute (2024-09-30..2025-12-08), else 2.2 bp"""
    q = lib.cex_quotes('2024-09-30', '2025-12-09'); q = q[q.index <= TT('2025-12-08') + pd.Timedelta(hours=23, minutes=59)]
    last = q.half_spread.groupby(q.index.floor('D')).last()
    hs = pd.Series(2.2e-4, index=days); common = last.index.intersection(days); hs[common] = last[common].values
    return hs.values, dict(days_quoted=int(len(common)), median_quoted_bp=float(last[common].median() * 1e4) if len(common) else None)

def run_d25(R):
    out = {}; t_ref = TT(START)
    for nm, x in R.items():
        led = x['led']; hs, hinfo = half_spreads(led['days']); disc = 1.05 ** (-((led['days'] - t_ref).days.values / 365.25))
        o = dict(half_spread=hinfo)
        for rate in (.2, .4):
            base = tax_kernel(led, ('flat', rate), 'FIFO', feedback=False)
            pv = lambda res: sum(x_ * disc[i] for i, x_ in res['pays']) + res['liq'] * disc[-1]
            pv0 = pv(base)
            for L in (.10, .20):
                h = tax_kernel(led, ('flat', rate), 'FIFO', feedback=False, harvest=dict(L=L, hs=hs))
                pvh = pv(h); pvs = sum(c * disc[i] for i, c in h['spread'])
                o[f'r{int(rate * 100)}|L{int(L * 100)}'] = dict(pv_tax_no_harvest=pv0, pv_tax_harvest=pvh, pv_spread=pvs, net_value=pv0 - pvh - pvs,
                                                               net_pct_of_pv_tax=(pv0 - pvh - pvs) / pv0 if pv0 else None, total_tax_no_harvest=base['tax_paid'] + base['liq'],
                                                               total_tax_harvest=h['tax_paid'] + h['liq'], harvests_yr=h['n_harvest'] / (len(led['days']) / 365.25),
                                                               spread_total=float(sum(c for _, c in h['spread'])), tw_pre=float(led['W'][-1]))
        out[nm] = o
    return out

def exact_calibration(Kinf, close, R):
    """D-D2-9: the tax paid inside the engine (negative deposits), iterated year by year, vs the scaling kernel"""
    out = {}
    for nm in ('85', '85+25'):
        cap, mo = SIZES[nm]; base = deps_for(START, END, mo)
        for rule in ('F20', 'F40'):
            for m in ('FIFO', 'HIFO'):
                wd = []; cons = 0.
                for y in range(2014, 2025):
                    end_y = f'{y}-12-31'; r = run_eng(Kinf, START, end_y, cap, deps=[(d, x) for d, x in base if d <= TT(end_y)] + wd)
                    o = tax_kernel(ledger_inputs(r, close), rule, m, feedback=False, liquidate=False)
                    for (i, x), (_, w) in zip(o['pays'], wd): cons = max(cons, abs(x + w))
                    if o['open_tax'] > 0: wd.append((TT(f'{y + 1}-01-01'), -o['open_tax']))
                r = run_eng(Kinf, START, END, cap, deps=base + wd); led = ledger_inputs(r, close); o = tax_kernel(led, rule, m, feedback=False, liquidate=True)
                ex_tw = float(led['W'][-1] - o['liq']); kr = tax_kernel(R[nm]['led'], rule, m)
                out[f'{nm}|{rule}|{m}'] = dict(exact_tw=ex_tw, kernel_tw=kr['tw'], rel_diff=kr['tw'] / ex_tw - 1., exact_taxes=float(-sum(w for _, w in wd)) + o['liq'],
                                               kernel_taxes=kr['tax_paid'] + kr['liq'], consistency=cons, min_cash=float(r['days'].cash.min()))
    for nm in ('85', '85+25'):
        for rule in ('F20', 'F40'):
            a = out[f'{nm}|{rule}|HIFO']; b = out[f'{nm}|{rule}|FIFO']
            out[f'{nm}|{rule}|HIFO_uplift'] = dict(exact=a['exact_tw'] / b['exact_tw'] - 1., kernel=a['kernel_tw'] / b['kernel_tw'] - 1.)
    return out

# ================================================================== registration and main
ARMS = [('D2.1-HIFO', 'D2.1', 'gap_after_tax_goal_by_rule_type-H1'), ('D2.1-TAXMIN', 'D2.1', 'gap_after_tax_goal_by_rule_type-H1'),
        ('D2.2', 'D2.2', 'deposits_custody_tax-H5'), ('D2.3', 'D2.3', 'gap_after_tax_goal_by_rule_type-H3'),
        ('D2.4-HS30', 'D2.4', 'gap_after_tax_goal_by_rule_type-H5'), ('D2.5-L10', 'D2.5', 'out_of_box-H7'), ('D2.5-L20', 'D2.5', 'out_of_box-H7')]

def arm_config(arm, entry, prereg):
    return dict(batch='D2', arm=arm, entry=entry, seed=SEEDS[entry], prereg=prereg, window=[START, END], sizes=SIZES,
                d22_starts=[str(D22_STARTS[0].date()), str(D22_STARTS[-1].date()), '60 months'], d24=dict(paths=10000, block=60, horizons=HORS.tolist()))

def register_all(prereg):
    REG = lib.register(); K = {}
    for arm, entry, hyp in ARMS:
        K[arm] = REG.register('deterministic', f'{arm} {hyp}: batch D2 (tax lots and after-tax comparisons, generic rule types)', arm_config(arm, entry, prereg),
                              (START, END), code_files(), kind='test')
    K['D2.4-HS30-pwblock'] = REG.register('deterministic', 'D2.4-HS30-pwblock gap_after_tax_goal_by_rule_type-H5: the D2.4 runs with the Politis-White mean block (sensitivity; decides nothing)',
                                          arm_config('D2.4-HS30-pwblock', 'D2.4', prereg), (START, END), code_files(), kind='variant', note='sensitivity, decides nothing')
    Kinf = REG.register('infrastructure', 'batch D2: benchmark runs (V7ns, v7z and drift-absorption ledgers, 5-year windows, hold, bootstrap inputs, exact-engine tax calibration); not a hypothesis test',
                        dict(batch='D2', purpose='benchmarks, ledgers and calibrations', prereg=prereg), (START, END), code_files(), kind='research')
    return K, Kinf

def main():
    os.makedirs(OUTD, exist_ok=True)
    prereg = lib.check_prereg(); lib.check_snapshot(); t0 = time.time()
    log('D2 run start; PREREG', prereg[:16])
    K, Kinf = register_all(prereg); log('registered', len(K), 'trials + infrastructure', Kinf[:16])
    chk = dict(v7ns_85=neutral_check(Kinf), v7ns_85_25=neutral_check(Kinf, monthly=25.), v7ns_1000=neutral_check(Kinf, capital=1000.),
               v7z_85=neutral_check(Kinf, share=0.), v7ns_window=neutral_check(Kinf, start='2016-05-01', end='2021-04-30'))
    ok = all(v['same_days'] and v['max_abs_diff'] == 0. and v['ledger_rows_equal'] for v in chk.values()); chk['ok'] = bool(ok)
    log('neutral checks', 'ok' if ok else 'FAILED', {k: v['max_abs_diff'] for k, v in chk.items() if isinstance(v, dict)})
    if not ok: raise RuntimeError('D2 engine neutral checks failed')
    close = LE.engine_close(end=END)
    R = full_runs(Kinf, close); log('full-span ledgers built', round(time.time() - t0), 's')
    lots_ok = max(tax_kernel(R[nm]['led'], 'F40', m)['lots_check'] for nm in R for m in ('FIFO', 'HIFO'))
    A21 = run_d21(R); log('D2.1 done', round(time.time() - t0), 's')
    A22, W22 = run_d22(R, K, Kinf, close); W22.to_csv(os.path.join(OUTD, 'D2_2_windows.csv'), index=False); log('D2.2 done', round(time.time() - t0), 's')
    A23 = run_d23(R, Kinf, close); log('D2.3 done', round(time.time() - t0), 's')
    A24 = run_d24(R, K, K['D2.4-HS30-pwblock'], close); log('D2.4 done', round(time.time() - t0), 's')
    A25 = run_d25(R); log('D2.5 done', round(time.time() - t0), 's')
    CAL = exact_calibration(Kinf, close, R); log('exact calibration done', round(time.time() - t0), 's')
    res = dict(prereg_sha256=prereg, keys=K, key_infra=Kinf, seeds=SEEDS, checks=chk, lots_check_max_rel=lots_ok, D21=A21, D22=A22, D23=A23, D24=A24, D25=A25,
               exact_calibration=CAL, elapsed_s=time.time() - t0)
    REG = lib.register()
    for m in ('HIFO', 'TAXMIN'):
        d = A21['decision'][m]; k = K[f'D2.1-{m}']
        REG.update(k, 'ran', n=3); REG.update(k, 'passed' if d['met'] else 'failed', n=3,
                   note=f"listed for the accountant under {','.join(d['listed_rules']) or 'no rule type'} (>= +2% vs FIFO at all three sizes)")
    REG.update(K['D2.2'], 'ran', n=len(D22_STARTS) * 2, note=f"output only; flag t* < 50% (never sold): {'raised' if A22['flag_tstar_below_50_never_sold'] else 'not raised'}")
    REG.update(K['D2.3'], 'ran', n=8, note='output only (screening)')
    REG.update(K['D2.4-HS30'], 'ran', n=10000); REG.update(K['D2.4-HS30'], 'passed' if A24['met_all_cells'] else 'failed', n=10000,
               note=f"rule {'met' if A24['met_all_cells'] else 'not met'} in all four cells at 3 and 5 y (central no-deposit cell: {'met' if A24['met_note_cell'] else 'not met'})")
    if A24['pw_variant'] is not None: REG.update(K['D2.4-HS30-pwblock'], 'ran', n=10000, note='sensitivity, decides nothing')
    for L in (10, 20): REG.update(K[f'D2.5-L{L}'], 'ran', n=3, note='output only; upper bound (wash-sale-type rules not modelled)')
    res['prereg_after'] = lib.check_prereg()
    json.dump(jsonable(res), open(os.path.join(OUTD, 'D2.json'), 'w'), indent=1)
    log('D2 done', round(time.time() - t0), 's')
    return res

if __name__ == '__main__':
    os.environ.setdefault('OMP_NUM_THREADS', '1')
    main()
