"""research_V0.11 batch D11 (PREREG.md section 25): execution and rounding simulations. Deterministic entries (family 'deterministic', 2.9;
section 14):
  D11.1 execution_small-H4: exchange-side expiry (GTD) as a dead-man's switch
  D11.2 patents_formal-H8: V7ns on a blended Bitstamp + Binance feed
  D11.3 tricks_lore-H10: risk-at-stop gate for sleeve orders by account size (1% and the 2% Elder variant)
  D11.4 tricks_lore-H11V (merged: books_systematic-H5, patents_formal-H4): lot-rounding buffer for the single-instrument core
  D11.5 books_systematic-H6V: cost speed limit for the intraday sleeves
  D11.6 sizing_risk_drawdown-H4 (merged: -H5): conditional on B4.3 passing; B4.3 failed (out/B4/RESULTS_B4.md), so D11.6 is not run
Seeds 20261216 + 1101..1106 (lib.seed_of(1100 + i) for D11.i, the convention of D1-D3 and D13). One process (numba kernels; sklearn's
OpenMP pool limited to 2 threads, so at most 2 cores).

Everything below was fixed before the registered run (2.13). Development used synthetic minute paths (lib.synthetic) for the simulators
and statistics; on real data only neutral checks were made (each D11 kernel with its switches off reproduces the lib / earlier-batch
kernel or lib_engine.run exactly; the blended build with the Binance weight at 0 reproduces batch L's targets) and nothing about any arm
or benchmark was printed. Inputs from earlier batches: B5.3 no haircut (the minute trade-through rule stays), B5.5 failed (flat 2 bp for
pre-2024-09 sleeve fills; the CEX.IO measured half-spread is the D11.5 cost input as the entry names it), B4.3 failed (D11.6 not run),
B4.2's sleeve account design (core C/2 + sleeve C/2 from 2016-01-01) and harvest inputs, B5's composite reference. Choices the PREREG
leaves open (D-D11-*; repeated in RESULTS_D11.md):

COMMON (D-D11-1). Windows: decisions on data up to 2025-12-08 (2.3); S3 is read only where the entry names it (D11.1 quotes 2025-12-09..
  2026-12-08 with the post-2026-11-21 slice; D11.2's kill-only window 2025-12-09..2026-11-30), descriptive and kill-only; one vault_open
  trial is counted for the batch. Minimum order: CEX.IO's real minimum max(10 USD, 0.00026 BTC x price) at every account size in D11.3
  and D11.4 (both entries are about the 0.00026 BTC lot at 85, 250 and 1,000 USD; at 1,000 USD 2.6's fixed 10 USD default would make the
  lot irrelevant, so the entries' own wording is followed, as D3's D-D3-6). Engine runs are cut at the window end (no later day computed).
D11.1 (D-D11-2). Quotes: CEX.IO best bid/ask minute OHLC (alt_day). Reference = B5's composite: per minute the median of the Bitstamp
  close, the Binance close USD-adjusted by the rolling median of the Binance/Bitstamp close ratio over the previous 60 minutes (>= 30) and
  the CEX.IO mid close, over the sources present. Outage starts: 1,000 minutes drawn uniformly (seed_of(1101)) among the minutes of
  2024-09-30..2025-12-08 whose next 1,440 minutes all have quotes and end by 2025-12-08 23:59 (2.3 rule 1); 1,000 more the same way in S3
  (2025-12-09..2026-12-08). Outage length D (the PREREG gives none): log-uniform on [10 min, 24 h] (rounded to whole minutes), drawn
  per outage with the same stream; fixed D of 30 min, 2 h and 8 h on the same starts are a sensitivity that decides nothing. At the start
  minute s the bot has just (re)placed a minimum-size buy at the bid open and a sell at the ask open of minute s (B5.2's join), each with
  GTD = s + T, T in {20 min, 2 h}; then the bot is down. An order can fill in minutes s+1 .. s+min(T, D) (it expires at T; the bot
  returns at the end of minute s + D and cancels it): the buy fills at the first minute whose CEX.IO ask low < its price, the sell when
  the bid high > its price (strict quote crossing, B5.2), at its own price. Loss (PREREG): the signed reference move after the fill until
  the bot returns, in bp of the order's price: buy (ref[k] - ref[s+D]) / p, sell (ref[s+D] - ref[k]) / p; 0 if not filled. Expected loss
  per outage = the mean over outages of the mean of the two orders' losses (bp of one order's notional; USD at the minimum size beside).
  Beside it (descriptive): the markout from the fill price (buy (p - ref[s+D]) / p), P(loss > 20 bp) (the source note's metric) and an
  outage bootstrap CI of the reduction. Extra actions an hour: normal running on the same pre-S3 starts (both sides, 240 minutes or until
  filled): the V0.10 chase (join at the touch; reprice when the order is >= I minutes old and no longer at the best, I = 15, 60 after 6
  reprices; a reprice = cancel + place = 2 actions) with GTD T: an order still resting at age T expires and is re-placed at the best (1
  action, age reset, not a reprice). Extra actions an hour = (actions with T = 20 min - actions with T = 2 h) / resting hours with T = 20
  min. The proposal's GTD = I + 5 (20, then 65 min) is reported beside. Decision (as written): met if the expected loss at T = 2 h is > 0,
  T = 20 min cuts it by >= 50%, and the extra actions are <= 3 an hour; S3 is reported (a rule that fails in S3 blocks the proposal until
  reviewed, section 14).
D11.2 (D-D11-3). Blended minutes on Bitstamp's minute grid: OHLC = the mean (the median of two) of Bitstamp and Binance USD-adjusted as in
  D11.1 (each of O, H, L, C divided by the same ratio), where both exist; Bitstamp alone elsewhere (before 2017-08-17, after 2026-11-30,
  Binance gaps, ratio warm-up); volume = Bitstamp's (the venue the backtest trades). The frozen pipeline V.build (as lib_engine
  .build_inputs, M.load patched) on the blend gives E0_blend; the engine runs V7ns with E0 replaced by E0_blend and everything else
  (execution prices, features, volumes) Bitstamp's (lib_engine.reduced_inputs' convention: Prep on the new E0 and trips replayed at the
  cost level). The same pipeline with the Binance weight 0 must reproduce batch L's E0 exactly (neutral check). Window for the rule:
  2017-08-17..2025-12-08; kill-only 2025-12-09..2026-11-30. Target = the engine's recorded daily target (days.target, the 5-day confirmed
  level in force at the decision); share of days with a different target; flip rate = target changes a year per feed and the share of
  change days that are not common to both; Delta CAGR and Delta Sharpe (blend - Bitstamp) of the daily returns in the window, at 85 USD
  cex0 (primary) and 1,000 USD cex0 (reported); paired stationary-bootstrap 90% CI of Delta CAGR beside (decides nothing). Decision as
  written: different-target share < 2% and |Delta CAGR| < 1 point -> the single-venue feed is acceptable; else the blended feed is
  proposed (shadow decision feed, owner approval and the 24-hour wait, 2.12). Kill window: the same two conditions; a violation is
  reported as a kill of "acceptable" (it cannot make the blend pass).
D11.3 (D-D11-4). Sleeves replayed (the V0.10 sleeve set the earlier batches replay; all are no-stop sleeves, so the worst case is the
  -20% gap): (R) the range bid inside V7ns at capital C (engine, share 1); (H) the live harvest ladder (B4.2's kernel: live lot count
  N = min(20, floor(W / (minimum x 1.02))), k, m, widen from the frozen harvest walk at the fee, the frozen meta_gate) and (CB) the L.6
  crash-buy (-4% in 60 minutes, exit +1% or after 240 minutes; all-in per trade, B4.2's crash-buy shadow) and (LD) the L.6 no-stop ladder
  (EMA-1440, g 2%, K 5; lot = 1/5 of the starting budget), each as a sleeve of C/2 USD beside a V7ns core of C/2 (B4.2's account, from
  2016-01-01); C in {85, 250, 1,000} USD, cex0 (fills as the lib kernels: 2 bp half-spread, 1 bp trade-through; maker fee 0). Every
  sleeve order is rounded down to whole lots of 0.00026 BTC at its price and needs the minimum (else skipped), with and without the gate
  (the benchmark is the same replay without the gate). Gate (k in {1%, 2%}): an order is blocked if 0.20 x its notional > k x the
  account equity at that moment ((R): the engine's cash + BTC at the bar; (H, CB, LD): the core's value at the previous engine-day close
  + the sleeve's current value). Only sleeve buys are gated (no exposure-reducing order is ever blocked, 2.12). Metrics over
  2016-01-01..2025-12-08: share of trades blocked = 1 - sleeve entries with the gate / without (blocked decision-days beside), sleeve P&L
  (USD and sleeve CAGR), account CVaR 5% of daily returns, worst calendar month, CAGR. Decision per sleeve x size x k: CVaR 5% of the
  account improves by >= 10% (CVaR_gate - CVaR_none >= 0.10 x |CVaR_none|) at a CAGR cost <= 0.5 point, and (2.8: "the inferential
  test of every risk claim") the one-sided paired stationary-bootstrap p of Delta CVaR, Holm-adjusted over the 24 cells, < 0.05. "A
  candidate money rule ... at the account sizes where it passes": stated per sleeve and size.
D11.4 (D-D11-5). The single-instrument core = the V7ns core track alone (share 0: no range bid, which is a sleeve with its own orders)
  on the frozen engine's own targets and decision bars, 2014-01-01..2025-12-08, C in {85, 250, 1,000}, cex0 (0% + 2 bp) and cex25.
  Lot L = 0.00026 BTC; the minimum order m = max(10 USD, L x price) ("1 lot" = the smallest order the venue takes; equal to L from 2021,
  when the price passed 38,462 USD). Gap g = target x equity - BTC value at the decision. Arms: U (unrounded reference): trade g every
  decision (no band, no minimum); (a) nearest lot: the position goes to L x round(target BTC / L) when that trade is >= m (buys capped by
  cash are floored to whole lots); (b) today's rule: trade g when |g| >= m; (c) 0.5-lot buffer: when |g| > 0.5 m, trade max(|g|, m) in
  g's direction; (d) partial adjustment: x = g / 3; trade x if |x| >= m, m in x's direction if 0.5 m <= |x| < m (minimum-order rounding),
  else nothing; (e) band: trade g when |g| >= max(b x equity, m), b in {2%, 5%} (b = 2% is the engine's own rule). Arms (c) and (d) never
  send a sell below the minimum (dust stays). Metrics: RMS tracking error of daily returns vs U (and annualized), CAGR and Delta CAGR =
  CAGR_X - CAGR_U (points), trades a year = core orders a year (one order per executed trade in this model, so the two are one number),
  turnover, mean |exposure - target|. p of each arm: "CAGR within 0.3 point of unrounded" read literally as the equivalence |Delta CAGR|
  < 0.3 (2.8: a margin needs its CI inside it): the TOST p = max of the two one-sided centred paired stationary-bootstrap p-values
  (Politis-White block of the daily difference, floor 10, 5,000 draws, seed_of(1104)); the one-sided non-inferiority reading (Delta CAGR
  > -0.3) is reported beside and decides nothing. An arm's p at a size = the largest over the cost levels its pass names (a, c: cex0;
  d, e2, e5: cex0 and cex25); Holm over the 5 arms (a, c, d, e2, e5) at each size. Eligible at a size: |Delta CAGR| <= 0.3 and orders a
  year <= (b)'s at every cost level its pass names, and Holm p < 0.05. Shadow default at a size = the lowest cex0 tracking error among
  the eligible arms and (b) (when (b)'s own |Delta CAGR| <= 0.3); (b) stays when it is that arm or when no arm qualifies. Cross-family p
  (2.8 (i)) of each arm = the largest of its Holm-adjusted p over the three sizes (one p per arm, as the list fixes 5 entries); the final
  Holm at 5% over the 18 proposal arms (B7.5-1h, B7.5-4h, D1.1's 11 cells and these 5) is computed here, the list being complete. The
  TE improvement over (b) (one-sided paired bootstrap of the mean squared tracking difference) is printed beside, decides nothing.
D11.5 (D-D11-6). Sleeves: the four of D11.3 (the "5-minute sleeves" of the note are the range bid and the harvest on 5-minute bars;
  the crash-buy and ladder run on minutes and are included as the other intraday sleeves), no gate, lot rounding and minimum as D11.3,
  at each size. Return series: (H, CB, LD) the sleeve's own daily returns; (R) the daily difference r(V7ns) - r(v7z) (the range bid's
  contribution to the account). Pre-cost: half-spread 0 and fee 0 ((R): fm = ft = slip = 0, its trips replayed at that cost). Cost SR a
  year = turnover x (half-spread + fee) / sigma, turnover = traded notional (buys + sells) a year / the mean sleeve value ((R): BID
  notional / mean account value), sigma = the annualized SD of the pre-cost daily returns; half-spread = the time-weighted mean CEX.IO
  half-spread (alt_day minute closes, 2024-09-30..2025-12-08) - B5.5 failed, so no model; fees 0% and 0.25%. Net SR = the annualized
  Sharpe of the sleeve rerun at that half-spread and fee ((R): slip = half-spread, fm = ft = fee, trips replayed), with a 90% stationary
  bootstrap CI (Politis-White block, floor 10, 5,000 draws, seed_of(1105)). Eligible iff cost <= min(0.08, pre-cost SR / 3) and the CI's
  lower end > 0 (one-sided 5%); both thresholds and the 0.13 ceiling are printed; the flat 2 bp and the CEX.IO p90 half-spread are
  printed beside (decide nothing). Primary: the measured fee 0%; 0.25% = the declared-fee stress (a sleeve eligible only at 0% is
  flagged "eligible only while the fee is 0%"). Sleeves that fail are proposed for shadow (owner decision, 2.12).
D11.6 (D-D11-7). Not run: its condition (B4.3 passes) is not met; registered and archived with that reason (B3.2-Mstar's convention).
REGISTER (D-D11-8). Status lines (2.9): D11.1 'passed' = its decision rule met on pre-S3 data (the S3 reading in the note); D11.2
  'passed' = the single-venue feed is acceptable (the robustness rule met in 2017-08-17..2025-12-08; kill window in the note); D11.3-k
  'passed' = the rule met in at least one sleeve x size cell (named); D11.4-x 'passed' = the arm is the shadow default at one size or
  more; D11.5-s 'passed' = eligible at 85 USD (the primary account) at the measured 0% fee (other sizes and 0.25% in the note).
"""
import os, sys, json, time, math, pickle, warnings
os.environ.setdefault('OMP_NUM_THREADS', '2'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1'); os.environ.setdefault('MKL_NUM_THREADS', '1')
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np, pandas as pd
from numba import njit
import lib
import lib_engine as LE
import lib_stats as LS

T = lib.T
OUTD = os.path.join(lib.OUT, 'D11')
SEEDS = {f'D11.{i}': lib.seed_of(1100 + i) for i in range(1, 7)}
B_BOOT = 5000
BP = 1e4
LOT = .00026
SIZES = (85., 250., 1000.)
W_END = T('2025-12-08')
DAY = pd.Timedelta(days=1)

def TT(x):
    x = pd.Timestamp(x); return x.tz_localize('UTC') if x.tzinfo is None else x.tz_convert('UTC')

def ns(idx): return pd.DatetimeIndex(idx).as_unit('ns').asi8

LOGF = [None]
def log(*a):
    msg = time.strftime('%H:%M:%S ') + ' '.join(str(x) for x in a); print(msg, flush=True)
    if LOGF[0]:
        with open(LOGF[0], 'a') as f: f.write(msg + '\n')

def kstr(k):
    def one(x): return str(int(x)) if isinstance(x, (float, np.floating)) and float(x).is_integer() else str(x)
    return '|'.join(one(x) for x in k) if isinstance(k, tuple) else one(k)

def jsonable(x):
    if isinstance(x, dict): return {kstr(k): jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [jsonable(v) for v in x]
    if isinstance(x, np.integer): return int(x)
    if isinstance(x, (np.floating, float)): return None if not np.isfinite(x) else float(x)
    if isinstance(x, np.bool_): return bool(x)
    if isinstance(x, pd.Timestamp): return str(x)
    if isinstance(x, np.ndarray): return jsonable(x.tolist())
    return x

def code_files():
    return [os.path.join(HERE, f) for f in ('b_D11.py', 'lib.py', 'lib_engine.py', 'lib_stats.py')]

# =====================================================================================================================================
# statistics used here (guarded: each needs a registered trial key, 2.9)
# =====================================================================================================================================
def _equiv_boot(ra, rb, margin_pts, B=B_BOOT, seed=0, floor=10):
    """paired stationary bootstrap of Delta CAGR = 100 x (CAGR(ra) - CAGR(rb)) in points. Returns est, se, the centred one-sided p of
    H0 Delta <= -margin (p_lo, the non-inferiority p), of H0 Delta >= +margin (p_hi), TOST p = max(p_lo, p_hi), 90% percentile CI."""
    a = np.asarray(ra, float); b = np.asarray(rb, float); n = len(a)
    blk = LS.block_of(a - b, floor); rng = np.random.default_rng(seed)
    est = float(100 * (LS._v_cagr(a[None])[0] - LS._v_cagr(b[None])[0])); D = []
    for s0 in range(0, B, 500):
        idx = LS.sb_indices(n, min(500, B - s0), blk, rng=rng); D.append(100 * (LS._v_cagr(a[idx]) - LS._v_cagr(b[idx])))
    D = np.concatenate(D); c = D - est
    p_lo = float(np.mean(c >= est + margin_pts)); p_hi = float(np.mean(c <= est - margin_pts))
    return dict(est=est, se=float(D.std(ddof=1)), p_lo=p_lo, p_hi=p_hi, p_tost=max(p_lo, p_hi), ci90=(float(np.percentile(D, 5)), float(np.percentile(D, 95))), block=float(blk), B=int(B))

def _sr_boot(r, B=B_BOOT, seed=0, floor=10):
    """annualized Sharpe of a daily series and its 90% stationary-bootstrap percentile CI"""
    x = np.asarray(r, float); n = len(x); blk = LS.block_of(x, floor); rng = np.random.default_rng(seed)
    sd = x.std(ddof=1); est = float(x.mean() / sd * np.sqrt(365.)) if sd > 0 else np.nan; S = []
    for s0 in range(0, B, 500):
        idx = LS.sb_indices(n, min(500, B - s0), blk, rng=rng); X = x[idx]; s_ = X.std(-1, ddof=1)
        S.append(np.where(s_ > 0, X.mean(-1) / np.where(s_ > 0, s_, 1.) * np.sqrt(365.), np.nan))
    S = np.concatenate(S); S = S[np.isfinite(S)]
    if not len(S): return dict(est=est, ci90=(np.nan, np.nan), block=float(blk), B=int(B))
    return dict(est=est, ci90=(float(np.percentile(S, 5)), float(np.percentile(S, 95))), se=float(S.std(ddof=1)), block=float(blk), B=int(B))

equiv_boot = lib.guarded(_equiv_boot)
sr_boot = lib.guarded(_sr_boot)

def holm(p):
    p = np.asarray(p, float); m = len(p); o = np.argsort(p); adj = np.empty(m); run = 0.
    for i, j in enumerate(o):
        run = max(run, min(1., (m - i) * p[j])); adj[j] = run
    return adj

def worst_month(r):
    s = pd.Series(np.asarray(r, float), index=r.index if hasattr(r, 'index') else None)
    m = (1 + s).groupby(s.index.to_period('M')).prod() - 1
    return float(m.min()), str(m.idxmin())

# =====================================================================================================================================
# the D11 engine: lib_engine's hooked engine + the D11.4 core arms + the D11.3 range-bid lot rounding and gate (all neutral at 0)
# =====================================================================================================================================
D11_ENGINE_PATTERNS = [
    ('def engine_x(H, L, C, Vo, Vd, E5, newday, day, s, e, nd, cap0, fm, ft, slip, eps, capd, caps, ws, bL, okb, share, Nb, rh0, dep, yld, SH, shs, fund, pf, _band, _minabs, _minfrac, _minbtc, _bm):',
     'def engine_d11(H, L, C, Vo, Vd, E5, newday, day, s, e, nd, cap0, fm, ft, slip, eps, capd, caps, ws, bL, okb, share, Nb, rh0, dep, yld, SH, shs, fund, pf, _band, _minabs, _minfrac, _minbtc, _bm, _arm, _lot, _lam, _glot, _gk, _cnt):'),
    # range-bid fill: lot rounding of the filled quantity (D11.3)
    ('            n = min(n_, cash / (1 + fm)); q = n / lv_\n',
     '            n = min(n_, cash / (1 + fm)); q = n / lv_\n'
     '            if _glot > 0.:\n'
     '                q = np.floor(q / _glot + 1e-9) * _glot; n = q * lv_\n'),
    # core decision: the D11.4 arms
    ('            Wc = cash + (btc + q_) * C[t] + sq * (sent - C[t]); d_ = E5[t] * Wc - btc * C[t]; dd = day[t]; dtg[dd] = E5[t]; dwant[dd] = d_; drs[dd] = 1\n'
     '            if abs(d_) >= _band * Wc and abs(d_) >= max(_minabs, _minfrac * Wc, _minbtc * C[t]):\n',
     '            Wc = cash + (btc + q_) * C[t] + sq * (sent - C[t]); d_ = E5[t] * Wc - btc * C[t]; dd = day[t]; dtg[dd] = E5[t]; dwant[dd] = d_; drs[dd] = 1\n'
     '            mo_ = max(_minabs, _minfrac * Wc, _minbtc * C[t])\n'
     '            if _arm == 1:\n'
     '                d_ = (np.round(E5[t] * Wc / C[t] / _lot) - np.round(btc / _lot)) * _lot * C[t]\n'
     '            elif _arm == 2:\n'
     '                if abs(d_) > .5 * mo_:\n'
     '                    d_ = max(abs(d_), mo_) * (1.0 if d_ > 0 else -1.0)\n'
     '                else:\n'
     '                    d_ = 0.\n'
     '            elif _arm == 3:\n'
     '                x_ = _lam * d_\n'
     '                if abs(x_) >= mo_:\n'
     '                    d_ = x_\n'
     '                elif abs(x_) >= .5 * mo_:\n'
     '                    d_ = mo_ * (1.0 if x_ > 0 else -1.0)\n'
     '                else:\n'
     '                    d_ = 0.\n'
     '            if abs(d_) >= _band * Wc and abs(d_) >= mo_ and (_arm == 0 or abs(d_) > 0.):\n'),
    ('                if abs(d_) >= max(_minabs, _minfrac * Wc, _minbtc * C[t]):\n',
     '                if _arm == 1:\n'
     '                    d_ = np.floor(abs(d_) / C[t] / _lot + 1e-9) * _lot * C[t] * (1.0 if d_ > 0 else -1.0)\n'
     '                if _arm != 0 and d_ < 0. and min(-d_ / C[t], btc) * C[t] < mo_ - 1e-9:\n'
     '                    d_ = 0.\n'
     '                if abs(d_) >= mo_ and (_arm == 0 or abs(d_) > 0.):\n'),
    # range-bid placement: lot rounding and the risk-at-stop gate (D11.3)
    ('            n = min(share * _bm[t] * cash, caps * Vd[t] / 6 * C[t])\n'
     '            if n >= max(_minabs, _minfrac * (cash + (btc + q_) * C[t]), _minbtc * C[t] * np.exp(-bL[t])):\n',
     '            n = min(share * _bm[t] * cash, caps * Vd[t] / 6 * C[t])\n'
     '            if _glot > 0. and n > 0.:\n'
     '                lvg = C[t] * np.exp(-bL[t]); n = np.floor(n / (_glot * lvg) + 1e-9) * _glot * lvg\n'
     '            okn = n >= max(_minabs, _minfrac * (cash + (btc + q_) * C[t]), _minbtc * C[t] * np.exp(-bL[t]))\n'
     '            if okn and _gk > 0.:\n'
     '                _cnt[0] += 1\n'
     '                if .2 * n > _gk * (cash + (btc + q_) * C[t] + sq * (sent - C[t])):\n'
     '                    okn = False; _cnt[1] += 1\n'
     '            if okn:\n'),
]
CAP_PATTERNS = [('def simulate_x(_X, ', 'def simulate_cap(_X, '), ('    R = _ENG(', '    return _CAP(')]

def _make_engine():
    es = LE.ENGINE_SRC
    for a, b in D11_ENGINE_PATTERNS:
        if es.count(a) != 1: raise RuntimeError(f'D11 engine pattern count {es.count(a)}: {a[:70]}')
        es = es.replace(a, b)
    ns_ = dict(LE.W7.__dict__); exec(compile(es, 'engine_d11', 'exec'), ns_)
    ss = LE.SIM_SRC
    for a, b in CAP_PATTERNS:
        if ss.count(a) != 1: raise RuntimeError(f'D11 capture pattern count {ss.count(a)}: {a[:60]}')
        ss = ss.replace(a, b)
    ns2 = dict(LE.W7.__dict__); ns2['_CAP'] = lambda *a: a; ns2['_BM'] = LE._bm_bars; exec(compile(ss, 'simulate_cap', 'exec'), ns2)
    return ns_['engine_d11'], ns2['simulate_cap'], es

ENG_D11, SIM_CAP, ENGINE_D11_SRC = _make_engine()
ARM_CODE = dict(U=0, b=0, e2=0, e5=0, a=1, c=2, d=3)

# extra cost levels (in memory only; the frozen dict is lib_engine's EX, extended as lib_engine itself does)
_TRIPS = {}
def add_cost(name, fm, ft, slip):
    LE.EX[name] = dict(fm=float(fm), ft=float(ft), slip=float(slip))

def trips_for(ex, inp=None):
    """trips (range-bid round trips per candidate setting) at a cost level, replayed on the inputs (lib_engine's cache for its levels)"""
    if inp is None and ex in LE.COSTS + ('cex',): return LE.inputs()['trips'][ex]
    k = (ex, id(inp))
    if k not in _TRIPS:
        P = LE.inputs()['P'] if inp is None else inp['P']; _TRIPS[k] = LE.W7.Y6.replay(P, ex)
    return _TRIPS[k]

_CAPC = {}
def capture(start, ex, share, inp=None):
    """the engine arguments of lib_engine.run (V7ns family: short 0, no interest) for a start, cost level, range-bid share and inputs"""
    k = (str(TT(start).date()), ex, float(share), id(inp))
    if k not in _CAPC:
        B = LE.inputs(); I = B['I'] if inp is None else inp['I']; P = B['P'] if inp is None else inp['P']
        _CAPC[k] = SIM_CAP({}, I, start=str(TT(start).date()), capital=100., F=B['F'], trips=trips_for(ex, inp), rf=B['RF'] * 0., exchange=ex,
                           funding=B['FUND'], P=P, short=0., share=float(share))
        while len(_CAPC) > 6: _CAPC.pop(next(iter(_CAPC)))
    return _CAPC[k]

def end_bar(end, inp=None):
    """one past the last 5-minute bar of engine day `end` (the engine is causal, so cutting the loop there changes no earlier day)"""
    I = LE.inputs()['I'] if inp is None else inp['I']; d = int(np.searchsorted(I['idx'], TT(end)))
    if d >= len(I['idx']) or I['idx'][d] != TT(end): raise ValueError(f'{end} is not an engine day')
    return int(np.searchsorted(np.asarray(I['day']), d, side='right'))

def run_eng(key, start, end, capital, ex='cex0', share=1., arm='e2', band=None, minabs=10., minbtc=LOT, lam=1 / 3., glot=0., gk=0., inp=None):
    """one D11 engine run (needs a registered key, 2.9): V7ns family (short 0, no interest), cut at `end`. Returns the daily frame up to
    `end`, the ledger and the range-bid gate counters."""
    lib.register().require(key)
    B = LE.inputs(); I = B['I'] if inp is None else inp['I']; P = B['P'] if inp is None else inp['P']
    a = list(capture(start, ex, share, inp))
    if band is None: band = dict(U=0., b=0., e2=.02, e5=.05, a=0., c=0., d=0.)[arm]
    if arm == 'U': minabs, minbtc = 0., 0.
    a[9] = end_bar(end, inp); a[11] = float(capital); a[30] = float(band); a[31] = float(minabs); a[32] = 0.; a[33] = float(minbtc)
    cnt = np.zeros(4, np.int64)
    R = ENG_D11(*a, int(ARM_CODE[arm]), float(LOT), float(lam), float(glot), float(gk), cnt)
    eq, xp, lt, lk, ls, lp, lq, lm = R[:8]; cs, bt = R[23], R[24]; dtg, drs = R[28], R[31]
    idx = I['idx']; m = (idx >= TT(start)) & (idx <= TT(end))
    D = pd.DataFrame(dict(value=eq, exposure=xp, cash=cs, btc=bt, target=dtg, reason=drs), index=idx)[m]
    Lg = pd.DataFrame(dict(time=P.b.index[lt.astype(int)] if len(lt) else pd.DatetimeIndex([], tz='UTC'), track=lk.astype(int), side=ls.astype(int), price=lp, btc=lq, maker=lm))
    fee = LE.EX[ex]
    return dict(days=D, L=Lg, cnt=cnt, fee=fee)

def equivalence_checks(key):
    """the D11 engine with every switch off vs lib_engine.run (share 1 and share 0, two sizes and costs), cut at the window end; the
    range-bid hooks off at share 1. Prints only differences."""
    out = {}
    for nm, start, cap, ex, share in (('v7ns_85_cex0_2014', '2014-01-01', 85., 'cex0', 1.), ('v7z_85_cex0_2014', '2014-01-01', 85., 'cex0', 0.),
                                      ('v7z_1000_cex25_2014', '2014-01-01', 1000., 'cex25', 0.), ('v7ns_250_cex0_2016', '2016-01-01', 250., 'cex0', 1.)):
        mr = LE.min_rule_X(cap)
        r0 = LE.run(ex, capital=cap, start=start, key=key, short=0., no_rf=True, share=share)
        r1 = run_eng(key, start, W_END, cap, ex=ex, share=share, arm='e2', minabs=mr['minabs'], minbtc=mr['minbtc'])
        v0 = r0['days'].value; v0 = v0[(v0.index >= TT(start)) & (v0.index <= W_END)]; v1 = r1['days'].value.dropna()
        L0 = r0['L']; L0 = L0[L0.time < W_END + pd.Timedelta(days=1, minutes=1)]
        out[nm] = dict(same_days=bool(v0.index.equals(v1.index)), max_abs_diff=float(np.max(np.abs(v0.values - v1.reindex(v0.index).values))) if v0.index.equals(v1.index) else None,
                       ledger_rows_equal=bool(len(L0) == len(r1['L'])))
    out['ok'] = bool(all(v['same_days'] and v['max_abs_diff'] == 0. and v['ledger_rows_equal'] for v in out.values()))
    return out

# =====================================================================================================================================
# sleeve kernels (D11.3, D11.5): copies of B4.2's harvest and crash-buy kernels and lib_engine's ladder, with lot rounding, the gate,
# counters and turnover; every hook neutral at 0 (checked against the originals on synthetic bars before the run)
# =====================================================================================================================================
@njit(cache=False)
def hv_d11(H, L, C, V, vol, gate, k, m, widen, day, nd, fee, eps, cap, cash0, s, e, minabs, minbtc, lot, gk, Kprev):
    """b4_core.hv_sim with policy 0 and nrule 1 (live N), plus lot rounding (lot > 0) and the gate (gk > 0) on lot buys"""
    cash = cash0; qty = np.zeros(21); ent = np.zeros(21); tp = np.zeros(21); nl = 0; anchor = C[s]
    Vd = np.full(nd, np.nan); LVd = np.full(nd, np.nan); NBUY = np.zeros(nd); NSELL = np.zeros(nd); ATT = np.zeros(nd); BLK = np.zeros(nd)
    bus = 0.; sus = 0.
    for t in range(s, e):
        d = day[t]
        i = 0
        while i < nl:
            if H[t] > tp[i] * (1 + eps) and V[t] > 0:
                q = min(qty[i], cap * V[t]); cash += q * tp[i] * (1 - fee); qty[i] -= q; sus += q * tp[i]
                if qty[i] <= 1e-12:
                    NSELL[d] += 1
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
        N = min(20, int(W / (mn_px * 1.02))) if mn_px > 0 else 20
        if v == v and nl < N and N > 0 and cash > 1e-9 and gate[t]:
            s0 = max(k[t] * v, .01); ref = anchor if nl == 0 else ent[nl - 1]; lv = ref * (1 - min(.6, s0 * widen[t] ** nl))
            if L[t] < lv * (1 - eps) and V[t] > 0:
                target = min(cash, W / N, W - LV); mx = cap * V[t] * lv
                if target >= max(minabs, minbtc * lv) and mx >= .2 * target:
                    amt = min(target, mx); ok = True
                    if lot > 0.:
                        amt = np.floor(amt / (lv * (1 + fee)) / lot + 1e-9) * lot * lv * (1 + fee)
                        ok = amt >= max(minabs, minbtc * lv) and amt > 0.
                    if ok and gk > 0.:
                        ATT[d] = 1.
                        kp = Kprev[d] if Kprev[d] == Kprev[d] else 0.
                        if .2 * amt > gk * (kp + W):
                            ok = False; BLK[d] = 1.
                    if ok:
                        q = amt / (lv * (1 + fee)); qty[nl] = q; ent[nl] = lv; tp[nl] = lv * (1 + max(m[t] * v, 2 * fee + .003)); nl += 1; cash -= amt
                        NBUY[d] += 1; bus += q * lv
        if (t == e - 1) or (day[t + 1] != d):
            LVc = 0.
            for j in range(nl): LVc += qty[j] * C[t]
            Vd[d] = cash + LVc; LVd[d] = LVc
    return Vd, LVd, NBUY, NSELL, ATT, BLK, bus, sus

@njit(cache=False)
def cb_d11(sig, eo, xh, xc, c, day, nd, i0, i1, T_, tp, tt, fee, cash0, minabs, minbtc, lot, gk, Kprev):
    """b4_core.cb_lim with policy 0 (no pause), plus lot rounding of the all-in entry and the gate; the rest of the cash waits"""
    cash = cash0; pos = False; e_ = 0.; q = 0.; ei = 0; xi_end = 0; tg = 0.; amt = 0.
    Vd = np.full(nd, np.nan); NT = np.zeros(nd); NE = np.zeros(nd); ATT = np.zeros(nd); BLK = np.zeros(nd); bus = 0.; sus = 0.
    t = i0
    while t < i1:
        d = day[t]
        if pos:
            if t > ei:
                hit = xh[t] > tg * (1. + tt)
                if hit or t >= xi_end:
                    px = tg if hit else xc[t]; cash += q * px * (1. - fee); sus += q * px; pos = False; NT[d] += 1
        elif sig[t] and t + T_ < i1:
            ei_ = t + 1; e2 = eo[ei_]; a_ = cash
            if lot > 0.: a_ = np.floor(cash / (e2 * (1. + fee)) / lot + 1e-9) * lot * e2 * (1. + fee)
            ok = a_ >= max(minabs, minbtc * e2) and a_ > 0.
            if ok and gk > 0.:
                ATT[d] = 1.
                kp = Kprev[d] if Kprev[d] == Kprev[d] else 0.
                if .2 * a_ > gk * (kp + cash):
                    ok = False; BLK[d] = 1.
            if ok:
                pos = True; ei = ei_; e_ = e2; xi_end = ei_ + T_ - 1; tg = e_ * (1. + tp); q = a_ / (e_ * (1. + fee)); amt = a_; cash -= a_; NE[d] += 1; bus += q * e_
        if (t == i1 - 1) or (day[t + 1] != d):
            Vd[d] = cash + (q * c[t] if (pos and t >= ei) else (amt if pos else 0.))
        t += 1
    return Vd, NT, NE, ATT, BLK, bus, sus

@njit(cache=False)
def lad_d11(alpha, g, K, c, eo, xl, xh, xc, day, i0, i1, tt, fee, budget, minabs, minbtc, lot, gk, Kprev, nd):
    """lib_engine.sim_ladder (mode 0: EMA anchor, no time stop) in USD with the minimum, lot rounding and the gate on lot buys"""
    d0 = day[i0]; EQ = np.full(nd, np.nan)
    held = np.zeros(K, np.bool_); fpx = np.zeros(K); ft = np.zeros(K, np.int64); q = np.zeros(K); cash = budget; lotv = budget / K
    A = c[i0]; NB = np.zeros(nd); NS = np.zeros(nd); ATT = np.zeros(nd); BLK = np.zeros(nd); bus = 0.; sus = 0.
    for t in range(i0 + 1, i1):
        k = day[t] - d0
        sold = np.zeros(K, np.bool_)
        for i in range(K):
            if held[i] and ft[i] < t:
                tg = fpx[i] * (1. + g)
                if xh[t] > tg * (1. + tt):
                    cash += q[i] * tg * (1. - fee); sus += q[i] * tg; held[i] = False; sold[i] = True; NS[k] += 1
        for i in range(K):
            if not held[i] and not sold[i]:
                Lv = A * (1. - (i + 1) * g); px = -1.
                if eo[t] < Lv: px = eo[t]
                elif xl[t] < Lv * (1. - tt): px = Lv
                spend = min(lotv, cash)
                if px > 0 and spend > 1e-9:
                    if lot > 0.: spend = np.floor(spend / (px * (1. + fee)) / lot + 1e-9) * lot * px * (1. + fee)
                    ok = spend > 1e-9 and spend >= max(minabs, minbtc * px)
                    if ok and gk > 0.:
                        ATT[k] = 1.
                        inv = 0.
                        for j in range(K):
                            if held[j]: inv += q[j]
                        kp = Kprev[k] if Kprev[k] == Kprev[k] else 0.
                        if .2 * spend > gk * (kp + cash + inv * c[t - 1]):
                            ok = False; BLK[k] = 1.
                    if ok:
                        held[i] = True; fpx[i] = px; ft[i] = t; q[i] = spend / (px * (1. + fee)); cash -= spend; NB[k] += 1; bus += q[i] * px
        inv = 0.
        for i in range(K):
            if held[i]: inv += q[i]
        A = A + alpha * (c[t] - A)
        EQ[k] = cash + inv * c[t]
    return EQ, NB, NS, ATT, BLK, bus, sus

def _hv_run(*a): return hv_d11(*a)
def _cb_run(*a): return cb_d11(*a)
def _lad_run(*a): return lad_d11(*a)
hv_run = lib.guarded(_hv_run)
cb_run = lib.guarded(_cb_run)
lad_run = lib.guarded(_lad_run)

# ------------------------------------------------------------------ inputs of the sleeves
def harvest_inputs(I, fees):
    """copy of b4_core.harvest_inputs_live (B4.2): vol5 (previous day's 30-day SD), the frozen meta_gate (0.8) and the yearly k, m, widen
    of the frozen harvest_walk at each fee (cash 500, cap 0.1)"""
    M = LE.W7.V.M; d = I['d']; idx = I['idx']; dt = idx + pd.Timedelta(days=1); b5 = I['b5']
    cm = pd.read_csv(os.path.join(lib.FROZEN, 'cm_btc.csv'), parse_dates=['time']).set_index('time'); cm.index = cm.index.tz_localize('UTC')
    pre = cm.PriceUSD.dropna(); pre = pre[pre.index < idx[0]]; px = pd.concat([pre, d.close])
    F = M.features(px, pd.concat([pd.Series(np.nan, index=pre.index), d.volume]), cm)
    g = M.meta_gate(d, F, idx[0].strftime('%Y-%m-%d'), .8)
    gate5 = pd.Series(g.values, index=dt).reindex(b5.index, method='ffill').fillna(True).values.astype(bool)
    lr = np.log(d.close).diff(); vol = lr.rolling(30, min_periods=30).std(); may = d.close / d.close.rolling(200, min_periods=200).mean()
    vol5 = pd.Series(vol.values, index=dt).reindex(b5.index, method='ffill').values; may5 = pd.Series(may.values, index=dt).reindex(b5.index, method='ffill').values
    day = np.clip(np.searchsorted(idx.values, (b5.index - pd.Timedelta(seconds=1)).floor('D').values), 0, len(idx) - 1)
    prm = {}; ch = {}
    for fk, fee in fees.items():
        _, choices = M.harvest_walk(b5, vol5, may5, day, len(idx), 500., fee, .1, b5.index[-1])
        ch[fk] = [tuple(float(v) for v in x) for x in choices]
        n = len(b5); ks, ms, ws = [np.full(n, x) for x in (M.DEFAULT[0], M.DEFAULT[1], M.DEFAULT[3])]
        for y, kk, mm, vv, ww in choices:
            cu = int(np.searchsorted(b5.index, T(f'{int(y)}-01-01'))); ks[cu:], ms[cu:], ws[cu:] = kk, mm, ww
        prm[fk] = (ks, ms, ws)
    return dict(vol5=vol5, gate5=gate5, prm=prm, choices=ch)

class Sleeves:
    """the sleeve replays of D11.3 / D11.5 on one set of inputs (window 2016-01-01..2025-12-08)"""
    S0 = T('2016-01-01')
    def __init__(self, key):
        B = LE.inputs(); I = B['I']; b5 = I['b5']
        sel = (b5.index > self.S0) & (b5.index <= W_END + DAY)                 # engine days 2016-01-01 .. 2025-12-08 (last bar = 12-09 00:00)
        self.b5 = b5[sel]; self.sel = sel
        lab = (self.b5.index - pd.Timedelta(seconds=1)).floor('D'); d0 = lab[0]
        self.hday = np.asarray((lab - d0).days, np.int64); self.hnd = int(self.hday[-1]) + 1
        self.hdays = pd.DatetimeIndex([d0 + pd.Timedelta(days=i) for i in range(self.hnd)])
        self.HI = harvest_inputs(I, {'f0': 0., 'f25': .0025})
        self.M = LE.MinuteData('2015-12-01', '2025-12-09')
        self.i0 = self.M.idx(str(self.S0.date())); self.i1 = self.M.idx(str((W_END + DAY).date()))
        d0m = self.M.day[self.i0]; self.mday = (self.M.day - d0m).astype(np.int64); self.mnd = int(self.mday[self.i1 - 1]) + 1
        self.mdays = pd.to_datetime((np.arange(self.mnd) + d0m) * 86400, unit='s', utc=True)
        c = self.M.c; N = LE.CRASHBUY['N']; rN = np.full(len(c), np.nan); rN[N:] = c[N:] / c[:-N] - 1
        with np.errstate(invalid='ignore'): self.sig = np.ascontiguousarray((rN <= -LE.CRASHBUY['x']) & np.isfinite(self.M.sig1))
        self.key = key

    def kprev(self, core_value, days):
        """core value at the previous engine-day close, aligned to the sleeve's day index (the core's first value before it exists)"""
        v = core_value.reindex(days - DAY).values.astype(float); return np.ascontiguousarray(np.where(np.isfinite(v), v, float(core_value.dropna().iloc[0])))

    def harvest(self, key, budget, fee, minabs, minbtc, lot, gk, core_value=None, fk='f0'):
        ks, ms, ws = (a[self.sel] for a in self.HI['prm'][fk]); vol5 = self.HI['vol5'][self.sel]; gate5 = self.HI['gate5'][self.sel]
        Kp = self.kprev(core_value, self.hdays) if core_value is not None else np.zeros(self.hnd)
        b = self.b5
        r = hv_run(b.high.values.astype(float), b.low.values.astype(float), b.close.values.astype(float), b.volume.values.astype(float), np.asarray(vol5, float),
                   np.asarray(gate5, np.bool_), np.asarray(ks, float), np.asarray(ms, float), np.asarray(ws, float), self.hday, self.hnd, float(fee), .0005, .1, float(budget),
                   0, len(b), float(minabs), float(minbtc), float(lot), float(gk), Kp, key=key)
        D = pd.DataFrame(dict(V=r[0], LV=r[1], buys=r[2], sells=r[3], att=r[4], blk=r[5]), index=self.hdays)
        return dict(D=D, buy_usd=float(r[6]), sell_usd=float(r[7]), entries=int(r[2].sum()))

    def crashbuy(self, key, budget, fee, half, minabs, minbtc, lot, gk, core_value=None):
        M = self.M; X = M.exe_bitstamp(half=half); Kp = self.kprev(core_value, self.mdays) if core_value is not None else np.zeros(self.mnd)
        r = cb_run(self.sig, np.ascontiguousarray(X['eo']), np.ascontiguousarray(X['xh']), np.ascontiguousarray(X['xc']), M.c, self.mday, self.mnd, self.i0, self.i1,
                   LE.CRASHBUY['T'], LE.CRASHBUY['y'], X['tt'], float(fee), float(budget), float(minabs), float(minbtc), float(lot), float(gk), Kp, key=key)
        D = pd.DataFrame(dict(V=r[0], exits=r[1], buys=r[2], att=r[3], blk=r[4]), index=self.mdays)
        return dict(D=D, buy_usd=float(r[5]), sell_usd=float(r[6]), entries=int(r[2].sum()))

    def ladder(self, key, budget, fee, half, minabs, minbtc, lot, gk, core_value=None):
        M = self.M; X = M.exe_bitstamp(half=half); Kp = self.kprev(core_value, self.mdays) if core_value is not None else np.zeros(self.mnd)
        rule = LE.LADDER; alpha = 2. / (int(rule['anchor'][3:]) + 1)
        r = lad_run(alpha, rule['g'], rule['K'], M.c, np.ascontiguousarray(X['eo']), np.ascontiguousarray(X['xl']), np.ascontiguousarray(X['xh']), np.ascontiguousarray(X['xc']),
                    M.day, self.i0, self.i1, X['tt'], float(fee), float(budget), float(minabs), float(minbtc), float(lot), float(gk), Kp, self.mnd, key=key)
        EQ = pd.Series(r[0]).ffill().fillna(float(budget)).values
        D = pd.DataFrame(dict(V=EQ, buys=r[1], sells=r[2], att=r[3], blk=r[4]), index=self.mdays)
        return dict(D=D, buy_usd=float(r[5]), sell_usd=float(r[6]), entries=int(r[1].sum()))

def sleeve_checks(key):
    """synthetic-bar checks (no real outcome): each D11 sleeve kernel with lot 0 and gate 0 equals its original (b4_core.hv_sim policy 0
    nrule 1, b4_core.cb_lim policy 0, lib_engine.sim_ladder mode 0) on a stationary-bootstrap path of demeaned Bitstamp daily returns
    turned into minutes; and the engine-day / UTC-day alignment of the core value"""
    import b4_core as B4
    rng = np.random.default_rng(7); n = 200_000
    r = rng.standard_t(4, n) * .0012; c = 20000 * np.exp(np.cumsum(r)); o = np.r_[c[0], c[:-1]]; h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, .0004, n))); l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, .0004, n)))
    em = np.arange(n, dtype=np.int64) + 27_000_000; day = em // 1440; dd = (day - day[0]).astype(np.int64); nd = int(dd[-1]) + 1
    out = {}
    # ladder vs lib_engine.sim_ladder (fraction units x budget)
    eo = o * 1.0002; xl = l; xh = h; xc = c * .9998
    EQ0, EXP0, b0, s0, so0, _, _ = LE.sim_ladder(0, 2 / 1441., .02, 5, 0, c, eo, xl, xh, xc, day, 0, n, 1e-4, 0., 0., 10., 0.)
    EQ1 = lad_d11(2 / 1441., .02, 5, c, eo, xl, xh, xc, day, 0, n, 1e-4, 0., 1000., 0., 0., 0., 0., np.zeros(nd), nd)
    out['ladder_vs_lib'] = float(np.nanmax(np.abs(EQ0 * 1000. - EQ1[0])))
    out['ladder_buys_equal'] = bool(int(EQ1[1].sum()) == int(b0))
    # crash-buy vs b4_core.cb_lim policy 0
    N = 60; rN = np.full(n, np.nan); rN[N:] = c[N:] / c[:-N] - 1; sig = np.ascontiguousarray(rN <= -.02)
    A = B4.cb_lim(sig, eo, xh, xc, c, dd, nd, 0, n, 240, .01, 1e-4, 0., 100., 10., 0., 0, 100., .05, .2)
    Bv = cb_d11(sig, eo, xh, xc, c, dd, nd, 0, n, 240, .01, 1e-4, 0., 100., 10., 0., 0., 0., np.zeros(nd))
    out['crashbuy_vs_b4'] = float(np.nanmax(np.abs(A[0] - Bv[0]))); out['crashbuy_exits_equal'] = bool(np.array_equal(A[3], Bv[1]))
    # harvest vs b4_core.hv_sim (policy 0, nrule 1) on 5-minute bars of the same path
    k5 = n // 5; H5 = h[:k5 * 5].reshape(k5, 5).max(1); L5 = l[:k5 * 5].reshape(k5, 5).min(1); C5 = c[4:k5 * 5:5]; V5 = np.full(k5, 50.)
    d5 = (np.arange(k5) // 288).astype(np.int64); nd5 = int(d5[-1]) + 1; vol = np.full(k5, .03); gate = np.ones(k5, np.bool_)
    kk = np.full(k5, 1.); mm = np.full(k5, 2.); ww = np.full(k5, 1.)
    Ah = B4.hv_sim(H5, L5, C5, V5, vol, gate, kk, mm, ww, d5, nd5, 0., .0005, .1, 500., 0, k5, 10., 0., 1, 20, 0, 0., .05, 0, np.full(nd5, np.nan), np.full(nd5, np.nan), .2, .1, 2.5)
    Bh = hv_d11(H5, L5, C5, V5, vol, gate, kk, mm, ww, d5, nd5, 0., .0005, .1, 500., 0, k5, 10., 0., 0., 0., np.zeros(nd5))
    out['harvest_vs_b4'] = float(np.nanmax(np.abs(Ah[0] - Bh[0]))); out['harvest_buys_equal'] = bool(np.array_equal(Ah[11], Bh[2]))
    out['ok'] = bool(out['ladder_vs_lib'] < 1e-7 and out['ladder_buys_equal'] and out['crashbuy_vs_b4'] < 1e-9 and out['crashbuy_exits_equal'] and out['harvest_vs_b4'] < 1e-9 and out['harvest_buys_equal'])
    return out

# =====================================================================================================================================
# D11.1 execution_small-H4: exchange-side expiry as a dead-man's switch
# =====================================================================================================================================
Q0, Q1 = T('2024-09-29'), T('2026-12-10')
D1_WIN = dict(pre=(T('2024-09-30'), W_END), S3=(T('2025-12-09'), T('2026-12-08')))
SLICE0 = T('2026-11-21')
DMIN, DMAX = 10, 1440
T_ARMS = (20, 120)

class QD:
    pass

def d111_data():
    """complete minute grid with Bitstamp OHLC, the composite reference (B5) and the CEX.IO bid/ask minute OHLC"""
    bs = lib.minutes(Q0, Q1)[['open', 'high', 'low', 'close']]
    grid = pd.date_range(bs.index[0], bs.index[-1], freq='min')
    if len(grid) != len(bs): raise RuntimeError('the Bitstamp minute grid is not complete over the quote span')
    bn = lib.binance_minutes(Q0, Q1).close
    b = lib._alt_frame('cex_bid', Q0, Q1); a = lib._alt_frame('cex_ask', Q0, Q1)
    b = b[~b.index.duplicated(keep='last')].reindex(bs.index); a = a[~a.index.duplicated(keep='last')].reindex(bs.index)
    D = QD(); D.index = bs.index; D.n = len(bs)
    D.c = bs.close.values.astype(float)
    for nm, f in (('bid', b), ('ask', a)):
        for col in ('open', 'high', 'low', 'close'): setattr(D, f'{nm}_{col[0]}', f[col].values.astype(float))
    D.hasq = np.isfinite(D.bid_c) & np.isfinite(D.ask_c) & np.isfinite(D.bid_o) & np.isfinite(D.ask_o) & np.isfinite(D.ask_l) & np.isfinite(D.bid_h)
    bnc = bn.reindex(bs.index).values.astype(float)
    ratio = pd.Series(bnc / D.c).shift(1).rolling(60, min_periods=30).median().values
    mid = (D.bid_c + D.ask_c) / 2
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', RuntimeWarning)
        D.ref = np.nanmedian(np.c_[D.c, bnc / ratio, mid], axis=1)
    D.ref_bs = D.c.copy()
    return D

def d111_starts(D, win, n, rng):
    """n start minutes uniformly among those whose next DMAX minutes all have quotes and end inside the window (2.3 rule 1)"""
    a, z = win; idx = D.index
    lo = int(np.searchsorted(idx, a)); hi = int(np.searchsorted(idx, z + pd.Timedelta(hours=23, minutes=59), side='right')) - 1 - DMAX
    cq = np.r_[0, np.cumsum(D.hasq.astype(np.int64))]
    cand = np.arange(max(lo, 61), hi + 1)
    cand = cand[(cq[cand + DMAX + 1] - cq[cand]) == DMAX + 1]
    s = np.sort(rng.choice(cand, size=n, replace=False))
    Dm = np.rint(np.exp(rng.uniform(np.log(DMIN), np.log(DMAX), size=n))).astype(np.int64)
    return s.astype(np.int64), Dm, int(len(cand))

@njit(cache=False)
def outage_sim(s_arr, D_arr, Tm, bid_o, ask_o, bid_h, ask_l, ref):
    n = len(s_arr); kb = np.zeros(n, np.int64); ks = np.zeros(n, np.int64)
    lb = np.zeros(n); lsl = np.zeros(n); mb = np.zeros(n); msl = np.zeros(n); pb_ = np.zeros(n); ps_ = np.zeros(n)
    for i in range(n):
        s = s_arr[i]; D = D_arr[i]; life = min(Tm, D); pb = bid_o[s]; ps = ask_o[s]; r = ref[s + D]; pb_[i] = pb; ps_[i] = ps
        for k in range(1, life + 1):
            if ask_l[s + k] < pb:
                kb[i] = k; break
        for k in range(1, life + 1):
            if bid_h[s + k] > ps:
                ks[i] = k; break
        if kb[i] > 0:
            lb[i] = (ref[s + kb[i]] - r) / pb * 1e4; mb[i] = (pb - r) / pb * 1e4
        if ks[i] > 0:
            lsl[i] = (r - ref[s + ks[i]]) / ps * 1e4; msl[i] = (r - ps) / ps * 1e4
    return kb, ks, lb, lsl, mb, msl, pb_, ps_

@njit(cache=False)
def chase_actions(s_arr, side, px_o, best_c, opp_x, mode, Tfix, cap):
    """normal running: the V0.10 chase from each start (join at the open), reprice when >= I minutes old and not at the best (I = 15, 60
    after 6 reprices; 2 actions), expiry at age >= GTD (mode 0: Tfix; mode 1: I + 5) re-placed at the best (1 action); fill when the
    opposite quote crosses strictly (opp_x: ask low for a buy, bid high for a sell); cap minutes at most"""
    acts = 0; mins = 0; nexp = 0; nrep_t = 0; nfill = 0
    for i in range(len(s_arr)):
        s = s_arr[i]; p = px_o[s]; age = 0; nrep = 0; a = 1
        for k in range(1, cap + 1):
            j = s + k; mins += 1
            fill = (opp_x[j] < p) if side > 0 else (opp_x[j] > p)
            if fill:
                nfill += 1; break
            age += 1
            I_ = 15 if nrep < 6 else 60
            Tl = Tfix if mode == 0 else I_ + 5
            best = best_c[j]
            if age >= Tl:
                p = best; age = 0; a += 1; nexp += 1
            elif age >= I_ and abs(p - best) > 1e-9:
                p = best; age = 0; nrep += 1; nrep_t += 1; a += 2
        acts += a
    return acts, mins, nexp, nrep_t, nfill

def d111_outages(D, s, Dm, Tm):
    kb, ks, lb, lsl, mb, msl, pb, ps = outage_sim(s, Dm, int(Tm), D.bid_o, D.ask_o, D.bid_h, D.ask_l, D.ref)
    return pd.DataFrame(dict(start=D.index[s], D=Dm, T=Tm, kb=kb, ks=ks, loss_buy=lb, loss_sell=lsl, mk_buy=mb, mk_sell=msl, pb=pb, ps=ps,
                             loss=(lb + lsl) / 2, markout=(mb + msl) / 2, usd=(lb * pb + lsl * ps) * LOT / BP))

def d111_summary(X20, X120, seed, sel=None):
    if sel is not None: X20 = X20[sel]; X120 = X120[sel]
    e20, e120 = float(X20.loss.mean()), float(X120.loss.mean())
    o = dict(n=int(len(X20)), E20_bp=e20, E120_bp=e120, reduction=(1 - e20 / e120) if e120 > 0 else None,
             usd20=float(X20.usd.mean()), usd120=float(X120.usd.mean()),
             markout20_bp=float(X20.markout.mean()), markout120_bp=float(X120.markout.mean()),
             markout_reduction=(1 - X20.markout.mean() / X120.markout.mean()) if X120.markout.mean() > 0 else None,
             fills20=float(((X20.kb > 0).sum() + (X20.ks > 0).sum()) / (2 * len(X20))), fills120=float(((X120.kb > 0).sum() + (X120.ks > 0).sum()) / (2 * len(X120))),
             p_gt20_20=float(np.mean(np.r_[X20.loss_buy.values, X20.loss_sell.values] > 20)), p_gt20_120=float(np.mean(np.r_[X120.loss_buy.values, X120.loss_sell.values] > 20)))
    rng = np.random.default_rng(seed); n = len(X20); a20 = X20.loss.values; a120 = X120.loss.values; red = []
    for _ in range(B_BOOT):
        i = rng.integers(0, n, n); d = a120[i].mean()
        red.append(1 - a20[i].mean() / d if d > 0 else np.nan)
    red = np.asarray(red); o['reduction_ci90'] = (float(np.nanpercentile(red, 5)), float(np.nanpercentile(red, 95))) if np.isfinite(red).any() else (None, None)
    o['share_boot_e120_pos'] = float(np.mean([a120[rng.integers(0, n, n)].mean() > 0 for _ in range(1000)]))
    return o

def d111_actions(D, s):
    out = {}
    for nm, mode, Tf in (('T20', 0, 20), ('T120', 0, 120), ('Tprop', 1, 0)):
        A = [chase_actions(s, 1, D.bid_o, D.bid_c, D.ask_l, mode, Tf, 240), chase_actions(s, -1, D.ask_o, D.ask_c, D.bid_h, mode, Tf, 240)]
        out[nm] = dict(actions=int(A[0][0] + A[1][0]), minutes=int(A[0][1] + A[1][1]), expiries=int(A[0][2] + A[1][2]), reprices=int(A[0][3] + A[1][3]), fills=int(A[0][4] + A[1][4]))
    h20 = out['T20']['minutes'] / 60.; hp = out['Tprop']['minutes'] / 60.
    out['extra_per_hour_T20'] = (out['T20']['actions'] - out['T120']['actions']) / h20
    out['extra_per_hour_prop'] = (out['Tprop']['actions'] - out['T120']['actions']) / hp
    out['per_hour'] = {k: out[k]['actions'] / (out[k]['minutes'] / 60.) for k in ('T20', 'T120', 'Tprop')}
    return out

def run_d111(key, D):
    lib.register().require(key)
    rng = np.random.default_rng(SEEDS['D11.1']); res = dict(windows={})
    for w in ('pre', 'S3'):
        s, Dm, ncand = d111_starts(D, D1_WIN[w], 1000, rng)
        X = {Tm: d111_outages(D, s, Dm, Tm) for Tm in T_ARMS}
        o = dict(candidates=ncand, starts=[str(D.index[s[0]]), str(D.index[s[-1]])], D_median=float(np.median(Dm)), D_quartiles=[float(x) for x in np.percentile(Dm, [25, 75])],
                 main=d111_summary(X[20], X[120], SEEDS['D11.1'] + (0 if w == 'pre' else 7)))
        sens = {}
        for Df in (30, 120, 480):
            Dx = np.full(len(s), Df, np.int64); Y = {Tm: d111_outages(D, s, Dx, Tm) for Tm in T_ARMS}
            sens[f'D{Df}'] = d111_summary(Y[20], Y[120], SEEDS['D11.1'] + Df)
        o['fixed_D'] = sens
        # reference = Bitstamp alone (descriptive)
        ref0 = D.ref; D.ref = D.ref_bs
        Xb = {Tm: d111_outages(D, s, Dm, Tm) for Tm in T_ARMS}; D.ref = ref0
        o['ref_bitstamp'] = d111_summary(Xb[20], Xb[120], SEEDS['D11.1'] + 3)
        if w == 'S3':
            sl = (X[20].start >= SLICE0).values
            o['slice_post_2026_11_21'] = d111_summary(X[20], X[120], SEEDS['D11.1'] + 5, sel=sl) if sl.sum() >= 5 else dict(n=int(sl.sum()))
        o['actions'] = d111_actions(D, s)
        res['windows'][w] = o
        res[f'_X_{w}'] = pd.concat([X[20], X[120]], ignore_index=True)
    m = res['windows']['pre']
    e120 = m['main']['E120_bp']; red = m['main']['reduction']; act = m['actions']['extra_per_hour_T20']
    res['decision'] = dict(e120_positive=bool(e120 > 0), reduction_ge_50=bool(red is not None and red >= .5), actions_le_3=bool(act <= 3.))
    res['decision']['met'] = bool(all(res['decision'].values()))
    s3 = res['windows']['S3']; r3 = s3['main']['reduction']
    res['decision']['S3_same'] = bool(s3['main']['E120_bp'] > 0 and r3 is not None and r3 >= .5 and s3['actions']['extra_per_hour_T20'] <= 3.)
    return res

# =====================================================================================================================================
# D11.2 patents_formal-H8: V7ns on a blended Bitstamp + Binance feed
# =====================================================================================================================================
D2_WIN = (T('2017-08-17'), W_END)
D2_KILL = (T('2025-12-09'), T('2026-11-30'))

def blend_minutes(w_binance=1.):
    """Bitstamp minutes (open, high, low, close, volume) with O, H, L, C replaced by the mean of Bitstamp and Binance USD-adjusted (the
    rolling median of the Binance/Bitstamp close ratio over the previous 60 minutes, at least 30) where both exist; w_binance = 0 gives
    Bitstamp unchanged (the neutral check)"""
    m = lib.minutes()[['open', 'high', 'low', 'close', 'volume']]
    if w_binance == 0: return m, 0
    bn = lib.binance_minutes()
    bn = bn[~bn.index.duplicated(keep='last')].reindex(m.index)
    ratio = (bn.close / m.close).shift(1).rolling(60, min_periods=30).median()
    adj = bn[['open', 'high', 'low', 'close']].div(ratio, axis=0)
    ok = adj.notna().all(axis=1).values & np.isfinite(ratio.values)
    out = m.copy()
    for col in ('open', 'high', 'low', 'close'):
        v = out[col].values.copy(); v[ok] = (m[col].values[ok] + adj[col].values[ok]) / 2.; out[col] = v
    return out, int(ok.sum())

def build_E0(mframe):
    """the frozen pipeline V.build on a minute frame (lib_engine.build_inputs' convention: M.load patched; restored afterwards)"""
    V = LE.W7.V; M = V.M; load0 = M.load
    M.load = lambda a: (mframe if a.cut is None else mframe[mframe.index < pd.Timestamp(a.cut, tz='UTC')])
    try:
        I = V.build(None, None, os.path.join(lib.FROZEN, 'cm_btc.csv'), None, tfs=())
    finally:
        M.load = load0
    return I['E0'], I['idx']

def same_series(a, b):
    a = pd.Series(a); b = pd.Series(b)
    if not a.index.equals(b.index): return False, None
    x = a.values.astype(float); y = b.values.astype(float); nan_same = bool(np.array_equal(np.isnan(x), np.isnan(y)))
    m = ~np.isnan(x) & ~np.isnan(y)
    return bool(nan_same and np.array_equal(x[m], y[m])), float(np.max(np.abs(x[m] - y[m]))) if m.any() else 0.

def d112_inputs(E0):
    B = LE.inputs(); Iv = dict(B['I']); Iv['E0'] = E0.reindex(B['I']['idx'])
    return dict(I=Iv, P=LE.W7.Z.Prep(Iv, B['F']), trips={})

def d112_compare(rb, rx, win, key, seed):
    a, z = win
    db = rb['days']; dx = rx['days']; db = db[(db.index >= a) & (db.index <= z)]; dx = dx[(dx.index >= a) & (dx.index <= z)]
    tb = db.target; tx = dx.target; both = tb.notna() & tx.notna()
    diff = (np.abs(tb[both] - tx[both]) > 1e-9)
    cb = tb.ffill().diff().fillna(0.).abs() > 1e-9; cx = tx.ffill().diff().fillna(0.).abs() > 1e-9
    yrs = len(db) / 365.
    rB = db.value.pct_change().dropna(); rX = dx.value.pct_change().dropna()
    eq = equiv_boot(rX.values, rB.values, 1., seed=seed, key=key)
    o = dict(days=int(len(db)), days_with_target=int(both.sum()), diff_days=int(diff.sum()), diff_share=float(diff.mean()) if both.any() else None,
             changes_per_year_bitstamp=float(cb.sum() / yrs), changes_per_year_blend=float(cx.sum() / yrs),
             change_days_not_common=int((cb ^ cx).sum()), change_days_any=int((cb | cx).sum()),
             cagr_bitstamp=LS.cagr(rB.values) * 100, cagr_blend=LS.cagr(rX.values) * 100, d_cagr=eq['est'], d_cagr_ci90=eq['ci90'],
             sharpe_bitstamp=LS.sharpe(rB.values), sharpe_blend=LS.sharpe(rX.values), d_sharpe=LS.sharpe(rX.values) - LS.sharpe(rB.values),
             maxdd_bitstamp=LS.maxdd(rB.values) * 100, maxdd_blend=LS.maxdd(rX.values) * 100,
             trades_bitstamp=int(((rb['L'].track == 0) & (rb['L'].time >= a) & (rb['L'].time <= z + DAY)).sum()),
             trades_blend=int(((rx['L'].track == 0) & (rx['L'].time >= a) & (rx['L'].time <= z + DAY)).sum()))
    o['rule'] = dict(diff_lt_2pct=bool(o['diff_share'] is not None and o['diff_share'] < .02), abs_dcagr_lt_1=bool(abs(o['d_cagr']) < 1.))
    o['rule']['met'] = bool(o['rule']['diff_lt_2pct'] and o['rule']['abs_dcagr_lt_1'])
    return o

def run_d112(key, neutral_key):
    lib.register().require(key)
    B = LE.inputs(); E0_L = B['I']['E0']
    m0, _ = blend_minutes(0.); E0_n, idx_n = build_E0(m0); del m0
    ok_n, dmax_n = same_series(E0_n.reindex(B['I']['idx']), E0_L)
    log('D11.2 neutral rebuild (Binance weight 0) equals batch L E0:', ok_n, dmax_n)
    if not ok_n: raise RuntimeError('D11.2: the neutral rebuild does not reproduce batch L E0')
    mb, nblend = blend_minutes(1.); E0_b, idx_b = build_E0(mb); del mb
    inp = d112_inputs(E0_b)
    Ec_L = LE.W7.V.confirm(E0_L, 5); Ec_b = LE.W7.V.confirm(E0_b.reindex(B['I']['idx']), 5)
    out = dict(neutral=dict(equal=ok_n, max_abs_diff=dmax_n), blended_minutes=nblend)
    def tshare(a, b, win):
        a = a[(a.index >= win[0]) & (a.index <= win[1])]; b = b.reindex(a.index); m = a.notna() & b.notna()
        return dict(days=int(m.sum()), diff=int((np.abs(a[m] - b[m]) > 1e-9).sum()), share=float((np.abs(a[m] - b[m]) > 1e-9).mean()) if m.any() else None)
    out['E0_raw'] = dict(win=tshare(E0_L, E0_b.reindex(B['I']['idx']), D2_WIN), kill=tshare(E0_L, E0_b.reindex(B['I']['idx']), D2_KILL),
                         before_binance=tshare(E0_L, E0_b.reindex(B['I']['idx']), (T('2014-01-01'), T('2017-08-16'))))
    out['Ec_confirmed'] = dict(win=tshare(Ec_L, Ec_b, D2_WIN), kill=tshare(Ec_L, Ec_b, D2_KILL))
    runs = {}
    for C in (85., 1000.):
        mr = LE.min_rule_X(C)
        rb = run_eng(neutral_key, '2014-01-01', D2_KILL[1], C, 'cex0', share=1., arm='e2', minabs=mr['minabs'], minbtc=mr['minbtc'])
        rx = run_eng(key, '2014-01-01', D2_KILL[1], C, 'cex0', share=1., arm='e2', minabs=mr['minabs'], minbtc=mr['minbtc'], inp=inp)
        pre = (rb['days'].index < D2_WIN[0])
        same_before = float(np.max(np.abs(rb['days'].value[pre].values - rx['days'].value[pre].values)))
        out[str(int(C))] = dict(win=d112_compare(rb, rx, D2_WIN, key, SEEDS['D11.2']), kill=d112_compare(rb, rx, D2_KILL, key, SEEDS['D11.2'] + 1),
                                max_abs_value_diff_before_2017_08_17=same_before)
        runs[C] = (rb['days'][['value', 'target']].rename(columns=lambda c: c + '_bitstamp'), rx['days'][['value', 'target']].rename(columns=lambda c: c + '_blend'))
    w = out['85']['win']; k = out['85']['kill']
    out['decision'] = dict(acceptable=w['rule']['met'], kill_window_violation=bool(not k['rule']['met']))
    out['decision']['verdict'] = ('single-venue feed acceptable' if (w['rule']['met'] and k['rule']['met']) else
                                  ('single-venue feed acceptable in 2017-08..2025-12-08 but killed in the kill window (review)' if w['rule']['met'] else
                                   'decisions differ: the blended feed is proposed as a shadow decision feed (owner approval and the 24-hour wait)'))
    out['_daily'] = pd.concat([runs[85.][0], runs[85.][1]], axis=1)
    return out

# =====================================================================================================================================
# D11.3 tricks_lore-H10: risk-at-stop gate for sleeve orders
# =====================================================================================================================================
GATES = (('none', 0.), ('k1', .01), ('k2', .02))
SLEEVES = ('R', 'H', 'CB', 'LD')
SLEEVE_NAME = dict(R='range bid (inside V7ns)', H='harvest ladder (live N)', CB='crash-buy (-4%/60 min, +1% or 240 min)', LD='no-stop ladder (EMA-1440, g 2%, K 5)')
GAP = .20

def bid_pnl(L, end_value_btc=0., px_end=np.nan):
    """range-bid P&L from the engine ledger: sells minus buy costs (maker fee in the price paid at the fill), open lots marked at px_end"""
    b = L[L.track == 1]
    buys = b[b.side > 0]; sells = b[b.side < 0]
    return float((sells.price * sells.btc).sum() - (buys.price * buys.btc).sum())

def acct_series(core_value, sleeve_V):
    v = core_value.reindex(sleeve_V.index)
    return (v + sleeve_V).dropna()

def d113_cell(r_none, r_gate, key, seed):
    ra = r_gate.values; rb = r_none.reindex(r_gate.index).values
    pb = LS.paired_boot(ra, rb, 'cvar', B=B_BOOT, seed=seed, key=key)
    cn, cg = LS.cvar(rb), LS.cvar(ra)
    return dict(cvar_none=cn * 100, cvar_gate=cg * 100, cvar_improvement=(cg - cn) / abs(cn) if cn < 0 else None, dcvar=pb['est'] * 100, dcvar_t=pb['t'], p=pb['p'],
                cagr_none=LS.cagr(rb) * 100, cagr_gate=LS.cagr(ra) * 100, cagr_cost=(LS.cagr(rb) - LS.cagr(ra)) * 100,
                maxdd_none=LS.maxdd(rb) * 100, maxdd_gate=LS.maxdd(ra) * 100, block=pb['block'])

def run_d113(K, Kinf, SL):
    out = dict(cells={}, runs={}); accts = {}
    for C in SIZES:
        core = run_eng(Kinf, '2016-01-01', W_END, C / 2., 'cex0', share=1., arm='e2', minabs=10., minbtc=LOT)['days'].value
        for g, gk in GATES:
            key = Kinf if g == 'none' else K[f'D11.3-{g}']
            r = run_eng(key, '2016-01-01', W_END, C, 'cex0', share=1., arm='e2', minabs=10., minbtc=LOT, glot=LOT, gk=gk)
            L = r['L']; Lw = L[L.time <= W_END + DAY]
            accts[('R', C, g)] = r['days'].value
            out['runs'][('R', C, g)] = dict(entries=int(((Lw.track == 1) & (Lw.side > 0)).sum()), attempts=int(r['cnt'][0]), blocked=int(r['cnt'][1]),
                                            sleeve_pnl_usd=bid_pnl(Lw), sleeve_cagr=None)
            h = SL.harvest(key, C / 2., 0., 10., LOT, LOT, gk, core_value=core, fk='f0')
            cb = SL.crashbuy(key, C / 2., 0., LE.HALF, 10., LOT, LOT, gk, core_value=core)
            ld = SL.ladder(key, C / 2., 0., LE.HALF, 10., LOT, LOT, gk, core_value=core)
            for nm, x in (('H', h), ('CB', cb), ('LD', ld)):
                V = x['D'].V; accts[(nm, C, g)] = acct_series(core, V)
                rv = V.pct_change().dropna()
                out['runs'][(nm, C, g)] = dict(entries=x['entries'], attempt_days=int(x['D'].att.sum()), blocked_days=int(x['D'].blk.sum()),
                                               sleeve_pnl_usd=float(V.iloc[-1] - C / 2.), sleeve_cagr=LS.cagr(rv.values) * 100, sleeve_maxdd=LS.maxdd(rv.values) * 100)
        log(f'D11.3 size {int(C)} done')
    pl = []
    for sl in SLEEVES:
        for C in SIZES:
            rn = accts[(sl, C, 'none')].pct_change().dropna()
            for g, gk in GATES[1:]:
                rg = accts[(sl, C, g)].pct_change().dropna()
                st = d113_cell(rn, rg, K[f'D11.3-{g}'], SEEDS['D11.3'] + len(pl))
                n0 = out['runs'][(sl, C, 'none')]['entries']; n1 = out['runs'][(sl, C, g)]['entries']
                st['blocked_share'] = (1 - n1 / n0) if n0 > 0 else None
                st['entries_none'] = n0; st['entries_gate'] = n1
                st['worst_month_none'], st['worst_month_none_at'] = worst_month(rn); st['worst_month_gate'], st['worst_month_gate_at'] = worst_month(rg)
                st['sleeve_pnl_none'] = out['runs'][(sl, C, 'none')]['sleeve_pnl_usd']; st['sleeve_pnl_gate'] = out['runs'][(sl, C, g)]['sleeve_pnl_usd']
                out['cells'][(sl, C, g)] = st; pl.append((sl, C, g))
    hp = holm([out['cells'][c]['p'] for c in pl])
    for c, h in zip(pl, hp):
        st = out['cells'][c]; st['holm_p'] = float(h)
        st['cond'] = dict(cvar_10pct=bool(st['cvar_improvement'] is not None and st['cvar_improvement'] >= .10), cagr_cost_le_05=bool(st['cagr_cost'] <= .5), holm_p_lt_05=bool(h < .05))
        st['met'] = bool(all(st['cond'].values()))
    out['passes'] = [c for c in pl if out['cells'][c]['met']]
    out['_accts'] = accts
    return out

# =====================================================================================================================================
# D11.4 tricks_lore-H11V: lot-rounding buffer for the single-instrument core
# =====================================================================================================================================
D4_ARMS = ('a', 'c', 'd', 'e2', 'e5')
D4_ALL = ('U', 'a', 'b', 'c', 'd', 'e2', 'e5')
D4_COSTS = dict(a=('cex0',), c=('cex0',), d=('cex0', 'cex25'), e2=('cex0', 'cex25'), e5=('cex0', 'cex25'))
ARM_NAME = dict(U='unrounded (target every decision)', a='(a) nearest lot of the target', b="(b) trade when |gap| >= 1 lot (today's rule)", c='(c) 0.5-lot buffer',
                d='(d) partial adjustment 1/3 a day', e2='(e) no-trade band 2% of equity', e5='(e) no-trade band 5% of equity')
MARGIN = .3

def run_d114(K, Kinf):
    out = dict(runs={}, cells={}, sizes={}); rets = {}
    for C in SIZES:
        for ex in ('cex0', 'cex25'):
            for arm in D4_ALL:
                key = Kinf if arm in ('U', 'b') else K[f'D11.4-{arm}']
                r = run_eng(key, '2014-01-01', W_END, C, ex, share=0., arm=arm, minabs=10., minbtc=LOT)
                d = r['days']; v = d.value; ret = v.pct_change().dropna(); rets[(C, ex, arm)] = ret
                L = r['L']; core = L[(L.track == 0) & (L.btc > 1e-12) & (L.time <= W_END + DAY)]
                yrs = len(v) / 365.
                tg = d.target; m = tg.notna()
                out['runs'][(C, ex, arm)] = dict(days=int(len(v)), trades=int(len(core)), trades_yr=len(core) / yrs, orders_yr=len(core) / yrs,
                                                 sells_yr=int((core.side < 0).sum()) / yrs, turnover_yr=float((core.price * core.btc).sum() / v.mean() / yrs),
                                                 mean_abs_exp_gap_pts=float((np.abs(d.exposure[m] - tg[m])).mean() * 100), end_value=float(v.iloc[-1]),
                                                 cagr=LS.cagr(ret.values) * 100, maxdd=LS.maxdd(ret.values) * 100, sharpe=LS.sharpe(ret.values))
        log(f'D11.4 size {int(C)} runs done')
    for C in SIZES:
        for ex in ('cex0', 'cex25'):
            rU = rets[(C, ex, 'U')]; rb = rets[(C, ex, 'b')]
            for arm in ('b',) + D4_ARMS:
                key = Kinf if arm == 'b' else K[f'D11.4-{arm}']
                rx = rets[(C, ex, arm)]; dd = (rx - rU.reindex(rx.index)).values
                eq = equiv_boot(rx.values, rU.reindex(rx.index).values, MARGIN, seed=SEEDS['D11.4'], key=key)
                c = dict(te_daily=float(np.sqrt(np.mean(dd ** 2))), te_ann=float(np.sqrt(np.mean(dd ** 2)) * np.sqrt(365.)) * 100, d_cagr=eq['est'], d_cagr_ci90=eq['ci90'],
                         p_tost=eq['p_tost'], p_ni=eq['p_lo'], p_hi=eq['p_hi'], block=eq['block'],
                         orders_yr=out['runs'][(C, ex, arm)]['orders_yr'], orders_yr_b=out['runs'][(C, ex, 'b')]['orders_yr'])
                if arm != 'b':
                    tb = LS.paired_boot(-(rx.values - rU.reindex(rx.index).values) ** 2, -(rb.reindex(rx.index).values - rU.reindex(rx.index).values) ** 2, 'mean', B=B_BOOT,
                                        seed=SEEDS['D11.4'] + 1, key=key)
                    c['te_vs_b'] = dict(est=tb['est'], t=tb['t'], p=tb['p'])
                out['cells'][(C, ex, arm)] = c
        # Holm over the 5 arms at this size; the arm's p = the largest over the cost levels its pass names
        p_arm = {a: max(out['cells'][(C, ex, a)]['p_tost'] for ex in D4_COSTS[a]) for a in D4_ARMS}
        p_ni = {a: max(out['cells'][(C, ex, a)]['p_ni'] for ex in D4_COSTS[a]) for a in D4_ARMS}
        hp = dict(zip(D4_ARMS, holm([p_arm[a] for a in D4_ARMS]))); hn = dict(zip(D4_ARMS, holm([p_ni[a] for a in D4_ARMS])))
        S = dict(p=p_arm, holm=hp, p_ni=p_ni, holm_ni=hn, arms={})
        for a in D4_ARMS:
            pts = {ex: dict(within=bool(abs(out['cells'][(C, ex, a)]['d_cagr']) <= MARGIN), ni=bool(out['cells'][(C, ex, a)]['d_cagr'] >= -MARGIN),
                            orders_ok=bool(out['cells'][(C, ex, a)]['orders_yr'] <= out['cells'][(C, ex, a)]['orders_yr_b'] + 1e-9)) for ex in D4_COSTS[a]}
            S['arms'][a] = dict(points=pts, eligible=bool(all(x['within'] and x['orders_ok'] for x in pts.values()) and hp[a] < .05),
                                eligible_ni_reading=bool(all(x['ni'] and x['orders_ok'] for x in pts.values()) and hn[a] < .05))
        b_ok = abs(out['cells'][(C, 'cex0', 'b')]['d_cagr']) <= MARGIN; b_ok_ni = out['cells'][(C, 'cex0', 'b')]['d_cagr'] >= -MARGIN
        def choose(elig_key, bok):
            cand = [a for a in D4_ARMS if S['arms'][a][elig_key]] + (['b'] if bok else [])
            if not cand: return None
            return min(cand, key=lambda a: out['cells'][(C, 'cex0', a)]['te_daily'])
        S['b_within'] = bool(b_ok); S['b_ni'] = bool(b_ok_ni)
        S['chosen'] = choose('eligible', b_ok); S['chosen_ni_reading'] = choose('eligible_ni_reading', b_ok_ni)
        S['shadow_default'] = S['chosen'] if S['chosen'] not in (None, 'b') else "(b) stays (today's rule)"
        out['sizes'][C] = S
    out['cross_family_p'] = {a: max(out['sizes'][C]['holm'][a] for C in SIZES) for a in D4_ARMS}
    out['cross_family_p_ni_reading'] = {a: max(out['sizes'][C]['holm_ni'][a] for C in SIZES) for a in D4_ARMS}
    out['_rets'] = rets
    return out

def cross_family(d114):
    """2.8 (i): Holm at 5% over the 18 proposal arms after L.11 (B7.5-1h, B7.5-4h: their F-DIST family-adjusted p, the largest over S1 and
    S2; D1.1's 11 cells: their within-entry Holm p; D11.4's 5 arms: as above), now complete"""
    J = json.load(open(os.path.join(lib.OUT, 'B7', 'B7.json')))['family']['fdist_holm']
    D1 = json.load(open(os.path.join(lib.OUT, 'D1', 'D1.json')))['D11']['cells']
    P = {a: max(float(J['S1'][a]), float(J['S2'][a])) for a in ('B7.5-1h', 'B7.5-4h')}
    for c, v in D1.items():
        if c == 'd-g0': continue
        P[f'D1.1-{c}'] = float(v['holm_p'])
    out = {}
    for reading, src in (('primary', d114['cross_family_p']), ('ni_reading', d114['cross_family_p_ni_reading'])):
        Q = dict(P); Q.update({f'D11.4-{a}': float(p) for a, p in src.items()})
        names = list(Q); hp = holm([Q[n] for n in names])
        out[reading] = dict(n=len(names), p={n: Q[n] for n in names}, holm={n: float(h) for n, h in zip(names, hp)}, met=[n for n, h in zip(names, hp) if h < .05])
    return out

# =====================================================================================================================================
# D11.5 books_systematic-H6V: cost speed limit for the intraday sleeves
# =====================================================================================================================================
def cex_half_spread():
    """time-weighted CEX.IO half-spread (fraction) over the pre-S3 quote minutes 2024-09-30..2025-12-08 (alt_day minute closes)"""
    b = lib._alt_frame('cex_bid', T('2024-09-30'), W_END + DAY).close; a = lib._alt_frame('cex_ask', T('2024-09-30'), W_END + DAY).close
    j = pd.concat([b.rename('bid'), a.rename('ask')], axis=1).dropna(); j = j[~j.index.duplicated(keep='last')]
    hs = ((j.ask - j.bid) / 2 / ((j.ask + j.bid) / 2)).values
    return dict(mean=float(hs.mean()), p50=float(np.median(hs)), p90=float(np.percentile(hs, 90)), minutes=int(len(hs)))

def sleeve_series(SL, key, sl, C, half, fee, fk):
    if sl == 'H':
        x = SL.harvest(key, C / 2., fee, 10., LOT, LOT, 0., fk=fk); V = x['D'].V
        return V.pct_change().dropna(), (x['buy_usd'] + x['sell_usd']) / V.mean() / (len(V) / 365.), x['entries']
    if sl == 'CB':
        x = SL.crashbuy(key, C / 2., fee, half, 10., LOT, LOT, 0.); V = x['D'].V
        return V.pct_change().dropna(), (x['buy_usd'] + x['sell_usd']) / V.mean() / (len(V) / 365.), x['entries']
    if sl == 'LD':
        x = SL.ladder(key, C / 2., fee, half, 10., LOT, LOT, 0.); V = x['D'].V
        return V.pct_change().dropna(), (x['buy_usd'] + x['sell_usd']) / V.mean() / (len(V) / 365.), x['entries']
    raise ValueError(sl)

def range_bid_series(key, C, ex):
    r1 = run_eng(key, '2016-01-01', W_END, C, ex, share=1., arm='e2', minabs=10., minbtc=LOT, glot=LOT)
    r0 = run_eng(key, '2016-01-01', W_END, C, ex, share=0., arm='e2', minabs=10., minbtc=LOT, glot=LOT)
    v1 = r1['days'].value; v0 = r0['days'].value
    d = (v1.pct_change() - v0.pct_change()).dropna()
    L = r1['L']; b = L[(L.track == 1) & (L.time <= W_END + DAY)]
    return d, float((b.price * b.btc).sum() / v1.mean() / (len(v1) / 365.)), int((b.side > 0).sum())

def run_d115(K, Kinf, SL, HS):
    hs = HS['mean']
    add_cost('d11z', 0., 0., 0.); add_cost('d11h0', 0., 0., hs); add_cost('d11h25', .0025, .0025, hs)
    out = dict(half_spread=HS, cells={})
    for sl in SLEEVES:
        key = K[f'D11.5-{sl}']
        for C in SIZES:
            if sl == 'R':
                pre, to, ne = range_bid_series(key, C, 'd11z')
                nets = {f: range_bid_series(key, C, ex)[0] for f, ex in (('f0', 'd11h0'), ('f25', 'd11h25'))}
            else:
                pre, to, ne = sleeve_series(SL, key, sl, C, 0., 0., 'f0')
                nets = {'f0': sleeve_series(SL, key, sl, C, hs, 0., 'f0')[0], 'f25': sleeve_series(SL, key, sl, C, hs, .0025, 'f25')[0]}
            sd = pre.std(ddof=1); sig = float(sd * np.sqrt(365.)); pre_sr = float(pre.mean() / sd * np.sqrt(365.)) if sd > 0 else np.nan
            o = dict(entries=ne, turnover_yr=to, sigma_ann=sig, pre_sr=pre_sr, days=int(len(pre)))
            for fk, fee in (('f0', 0.), ('f25', .0025)):
                cost = to * (hs + fee) / sig if sig > 0 else np.inf
                sb = sr_boot(nets[fk].values, seed=SEEDS['D11.5'] + len(out['cells']), key=key)
                lim = min(.08, pre_sr / 3.) if np.isfinite(pre_sr) else -np.inf
                c = dict(cost_sr=cost, limit=lim, limit_carver_008=.08, limit_sr3=pre_sr / 3. if np.isfinite(pre_sr) else None, ceiling_013=bool(cost <= .13),
                         net_sr=sb['est'], net_sr_ci90=sb['ci90'], cost_ok=bool(cost <= lim), net_ci_above_0=bool(np.isfinite(sb['ci90'][0]) and sb['ci90'][0] > 0),
                         cost_sr_2bp=to * (2e-4 + fee) / sig if sig > 0 else np.inf, cost_sr_p90=to * (HS['p90'] + fee) / sig if sig > 0 else np.inf)
                c['eligible'] = bool(c['cost_ok'] and c['net_ci_above_0'])
                o[fk] = c
            o['verdict'] = ('eligible' if o['f0']['eligible'] and o['f25']['eligible'] else ('eligible only while the fee is 0%' if o['f0']['eligible'] else 'not eligible: proposed for shadow'))
            out['cells'][(sl, C)] = o
        log(f'D11.5 sleeve {sl} done')
    return out

# =====================================================================================================================================
# registration and the run
# =====================================================================================================================================
ARMS = ([('D11.1', 'D11.1', 'execution_small-H4', 'exchange-side expiry (GTD 20 min vs 2 h) as a dead-man\'s switch'),
         ('D11.2', 'D11.2', 'patents_formal-H8', 'V7ns signals on a blended Bitstamp + Binance feed'),
         ('D11.3-k1', 'D11.3', 'tricks_lore-H10', 'risk-at-stop gate for sleeve orders at 1% of equity'),
         ('D11.3-k2', 'D11.3', 'tricks_lore-H10', 'risk-at-stop gate for sleeve orders at 2% of equity (Elder)')] +
        [(f'D11.4-{a}', 'D11.4', 'tricks_lore-H11V', ARM_NAME[a]) for a in D4_ARMS] +
        [(f'D11.5-{s}', 'D11.5', 'books_systematic-H6V', f'cost speed limit: {SLEEVE_NAME[s]}') for s in SLEEVES])

def arm_config(arm, entry, prereg):
    base = dict(batch='D11', arm=arm, entry=entry, seed=SEEDS[entry], boot=B_BOOT, prereg=prereg, lot=LOT, sizes=list(SIZES))
    if entry == 'D11.1': base.update(windows=dict(pre=['2024-09-30', '2025-12-08'], S3=['2025-12-09', '2026-12-08']), n=1000, D=[DMIN, DMAX], T=list(T_ARMS))
    if entry == 'D11.2': base.update(windows=dict(rule=['2017-08-17', '2025-12-08'], kill=['2025-12-09', '2026-11-30']))
    if entry == 'D11.3': base.update(window=['2016-01-01', '2025-12-08'], gap=GAP, sleeves=list(SLEEVES))
    if entry == 'D11.4': base.update(window=['2014-01-01', '2025-12-08'], margin=MARGIN, costs=list(D4_COSTS.get(arm.split('-')[-1], ())))
    if entry == 'D11.5': base.update(window=['2016-01-01', '2025-12-08'], fees=[0., .0025])
    return base

def register_all(prereg):
    REG = lib.register(); K = {}
    for arm, entry, hyp, what in ARMS:
        K[arm] = REG.register('deterministic', f'{arm} {hyp}: {what}', arm_config(arm, entry, prereg), ('2014-01-01', '2026-12-08'), code_files(), kind='test')
    K['D11.6'] = REG.register('deterministic', 'D11.6 sizing_risk_drawdown-H4: lot-rounding policy for a continuous target (conditional on B4.3)',
                              arm_config('D11.6', 'D11.6', prereg), ('2014-01-01', '2025-12-08'), code_files(), kind='test')
    Kinf = REG.register('infrastructure', 'batch D11: reference runs (unrounded core, today\'s rule, ungated sleeves, Bitstamp-feed V7ns, sleeve cores) and equivalence checks; not a hypothesis test',
                        dict(batch='D11', purpose='references and checks', prereg=prereg), ('2014-01-01', '2026-12-08'), code_files(), kind='research')
    return K, Kinf

def strip(o):
    """drop the private (underscore) entries before json"""
    if isinstance(o, dict): return {k: strip(v) for k, v in o.items() if not (isinstance(k, str) and k.startswith('_'))}
    return o

def main():
    os.makedirs(OUTD, exist_ok=True); LOGF[0] = os.path.join(OUTD, 'run_log.txt')
    prereg = lib.check_prereg(); lib.check_snapshot(); t0 = time.time()
    log('D11 run start; PREREG', prereg[:16], 'OMP', os.environ.get('OMP_NUM_THREADS'))
    K, Kinf = register_all(prereg); REG = lib.register()
    log('registered', len(K), 'trials + infrastructure', Kinf[:16])
    REG.vault_open('D11')                                    # D11.1 and D11.2 read S3 (kill-only, descriptive)
    REG.update(K['D11.6'], 'archived', note='not run: its condition is not met (B4.3 failed: blend-family PBO 0.643, out/B4/RESULTS_B4.md); PREREG D11.6 runs only if B4.3 passes')
    chk = equivalence_checks(Kinf); log('engine equivalence checks', 'ok' if chk['ok'] else 'FAILED', {k: v for k, v in chk.items() if k != 'ok'})
    if not chk['ok']: raise RuntimeError('D11 engine equivalence checks failed')
    sck = sleeve_checks(Kinf); log('sleeve kernel checks', 'ok' if sck['ok'] else 'FAILED', sck)
    if not sck['ok']: raise RuntimeError('D11 sleeve kernel checks failed')
    res = dict(prereg_sha256=prereg, keys=K, key_infra=Kinf, seeds=SEEDS, checks=dict(engine=chk, sleeves=sck))
    # D11.4
    A4 = run_d114(K, Kinf); res['D11.4'] = A4; log('D11.4 done', round(time.time() - t0), 's')
    res['cross_family'] = cross_family(A4)
    # D11.3 and D11.5 (shared sleeve inputs)
    SL = Sleeves(Kinf); log('sleeve inputs built (harvest walk at 0% and 0.25%, minute data)', round(time.time() - t0), 's')
    res['harvest_walk_choices'] = SL.HI['choices']
    A3 = run_d113(K, Kinf, SL); res['D11.3'] = A3; log('D11.3 done', round(time.time() - t0), 's')
    HS = cex_half_spread()
    A5 = run_d115(K, Kinf, SL, HS); res['D11.5'] = A5; log('D11.5 done', round(time.time() - t0), 's')
    del SL
    # D11.2
    A2 = run_d112(K['D11.2'], Kinf); res['D11.2'] = A2; log('D11.2 done', round(time.time() - t0), 's')
    # D11.1
    QDATA = d111_data(); A1 = run_d111(K['D11.1'], QDATA); res['D11.1'] = A1; del QDATA; log('D11.1 done', round(time.time() - t0), 's')
    res['elapsed_s'] = time.time() - t0
    # ---------------------------------------------------------------- outcomes in the register (2.9)
    d1 = A1['decision']; w1 = A1['windows']['pre']['main']
    REG.update(K['D11.1'], 'ran', n=w1['n'])
    REG.update(K['D11.1'], 'passed' if d1['met'] else 'failed', n=w1['n'],
               note=f"E(loss) 2h {w1['E120_bp']:.3f} bp, 20 min {w1['E20_bp']:.3f} bp, reduction {w1['reduction'] if w1['reduction'] is None else round(w1['reduction'], 3)}; extra actions/h {A1['windows']['pre']['actions']['extra_per_hour_T20']:.2f}; S3 same: {d1['S3_same']}")
    w2 = A2['85']['win']
    REG.update(K['D11.2'], 'ran', n=w2['days'])
    REG.update(K['D11.2'], 'passed' if A2['decision']['acceptable'] else 'failed', n=w2['days'],
               note=f"rule {'met' if A2['decision']['acceptable'] else 'not met'} (single-venue feed acceptable = passed): different-target share {w2['diff_share']:.4f}, dCAGR {w2['d_cagr']:.3f} pts; kill window violation: {A2['decision']['kill_window_violation']}")
    for g in ('k1', 'k2'):
        cells = {c: v for c, v in A3['cells'].items() if c[2] == g}; met = [c for c, v in cells.items() if v['met']]
        REG.update(K[f'D11.3-{g}'], 'ran', n=len(cells))
        REG.update(K[f'D11.3-{g}'], 'passed' if met else 'failed', n=len(cells),
                   note=('rule met for ' + ', '.join(f'{c[0]} at {int(c[1])} USD' for c in met)) if met else 'rule not met in any sleeve x size cell')
    for a in D4_ARMS:
        ch = [int(C) for C in SIZES if A4['sizes'][C]['chosen'] == a]
        el = [int(C) for C in SIZES if A4['sizes'][C]['arms'][a]['eligible']]
        c85 = A4['cells'][(85., 'cex0', a)]
        REG.update(K[f'D11.4-{a}'], 'ran', n=A4['runs'][(85., 'cex0', a)]['days'])
        REG.update(K[f'D11.4-{a}'], 'passed' if ch else 'failed', n=A4['runs'][(85., 'cex0', a)]['days'],
                   note=f"shadow default at {ch if ch else 'no size'}; eligible at {el if el else 'no size'}; cross-family p {A4['cross_family_p'][a]:.4f}; 85 USD cex0: TE {c85['te_ann']:.2f}%/yr, dCAGR {c85['d_cagr']:.3f}")
    for s in SLEEVES:
        o = A5['cells'][(s, 85.)]
        REG.update(K[f'D11.5-{s}'], 'ran', n=o['days'])
        REG.update(K[f'D11.5-{s}'], 'passed' if o['f0']['eligible'] else 'failed', n=o['days'],
                   note='85 USD: ' + o['verdict'] + '; ' + '; '.join(f"{int(C)} USD: {A5['cells'][(s, C)]['verdict']}" for C in SIZES[1:]))
    res['prereg_after'] = lib.check_prereg()
    # ---------------------------------------------------------------- files
    A1['_X_pre'].to_csv(os.path.join(OUTD, 'D11_1_outages_pre.csv.gz'), index=False); A1['_X_S3'].to_csv(os.path.join(OUTD, 'D11_1_outages_S3.csv.gz'), index=False)
    A2['_daily'].to_csv(os.path.join(OUTD, 'D11_2_daily_85.csv.gz'))
    pd.DataFrame({f'{a}|{int(C)}|{ex}': r for (C, ex, a), r in A4['_rets'].items()}).to_csv(os.path.join(OUTD, 'D11_4_daily_returns.csv.gz'))
    pd.DataFrame({f'{s}|{int(C)}|{g}': v for (s, C, g), v in A3['_accts'].items()}).to_csv(os.path.join(OUTD, 'D11_3_account_values.csv.gz'))
    json.dump(jsonable(strip(res)), open(os.path.join(OUTD, 'D11.json'), 'w'), indent=1)
    log('D11 done', round(time.time() - t0), 's')
    return res

if __name__ == '__main__':
    main()
