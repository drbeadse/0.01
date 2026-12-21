"""research_V0.11 batch D12 (PREREG section 26): pre-registered diagnostics of the core and trend (no selection). Deterministic entries,
family `deterministic` (PREREG section 14); one register line each, one vault_open (S3 is read and reported, kill-only).

  D12.1 trend_momentum-H3V (merged H3)  fast vs slow decay of Zarattini's nine Donchian lookbacks: Delta-Sharpe vs hold before and after
                                        2021-11 per lookback, fees 0% and 0.25%, Bitstamp daily 2015-01-01..2025-12-08 (2014 separately,
                                        S3 kill-only). Rule: fast (<= 20 days) lose >= 0.3 more Delta-Sharpe than slow with a bootstrap CI
                                        excluding 0 -> a slow tilt is proposed for the forward ensemble by amendment; otherwise equal weights.
  D12.2 trend_momentum-H7               episode attribution of trend crash costs: whipsaw in pre-listed choppy windows vs return foregone in
                                        the 60 days after each major trough, for V7ns and each B4.3 component. Output only.
  D12.3 trend_momentum-H9V              drift attribution: rolling 2-year SR of V7ns, R3, R5 and the Combo regressed on hold's (non-
                                        overlapping and overlapping blocks with HAC). Output: slope, intercept, R^2.
  D12.4 ml_forecasting-H9               beta vs timing of every timing source (sleeves, board forecasters, V7ns): Jensen alpha, Treynor-Mazuy
                                        timing coefficient, excess over a constant-exposure benchmark at the source's average exposure.
                                        Rule: "edge" only if that excess is > 0 with a bootstrap CI excluding 0, else "average exposure".
  D12.5 books_systematic-H12V           skew of every module at daily, weekly, monthly and annual horizons with 90% bootstrap CIs and the
                                        outlier-trimmed skew. Rule: a skew-based risk budget (books_systematic-R13) applies to a module only
                                        if its monthly and annual skew CIs both lie entirely below 0.

Every choice the PREREG text leaves open is fixed below, before the registered run; none was made after a D12 outcome was seen (code was
developed on synthetic series with a throw-away register, `python3 b_D12.py dev`, PREREG 2.13; on real data only reproduction checks of
earlier batches' published series were made, inside the registered run). Deviations are numbered D-D12-* and repeated in RESULTS_D12.md.

GENERAL. Windows (2.3): pre-S3 end WEND = 2025-12-08; S1 2014-01-01..2021-12-31, S2 2022-01-01..2025-12-08, S3 2025-12-09..2026-12-08
  (reported, kill-only; one vault_open). Daily returns are dated by the day they end. BTC daily return R = the engine close (2.2,
  lib_engine.engine_close) pct change. Bootstrap (2.8): stationary bootstrap (lib_stats.sb_indices), mean block Politis-White on the
  series under test, floor 10 days, 5,000 draws; seeds 20261216 + 1201..1205 (D12.1..D12.5). At most 2 threads; no download; nothing under
  app/, frozen/, tests/ or state/ is written; lib.py is not edited.
D12.1 (D-D12-4). Price = B4.3's px_series (Coin Metrics PriceUSD before the first engine day, then the engine close); each lookback n in
  {5, 10, 20, 30, 60, 90, 150, 250, 360} is B4.3's fidelity-gated zar_model (entry when the close equals the n-day high, ratcheting
  Donchian-midline trailing stop), a binary position pos_t in {0, 1} known at close t (cap 1). Model return r_t = pos_{t-1} R_t - c |pos_{t-1}
  - pos_{t-2}| with c = fee + 0.0002 per unit of exposure change (fee 0 or 0.0025; 0.0002 = the engine's 2 bp slippage, 2.6). Hold = R.
  Windows: PRE 2015-01-01..2021-10-31, POST 2021-11-01..2025-12-08, Y2014 2014-01-01..2014-12-31, S3. SR = mean/SD x sqrt(365) of daily
  simple returns; dSR(n, w) = SR(model n) - SR(hold) in window w. Loss(n) = dSR(n, PRE) - dSR(n, POST) (> 0: lost Delta-Sharpe after
  2021-11). FAST = {5, 10, 20}, SLOW = {30, 60, 90, 150, 250, 360}. G = mean Loss over FAST - mean Loss over SLOW. CI: stationary bootstrap
  drawn independently in PRE and POST, one index matrix per window for all ten series (paired), mean block = max(10, Politis-White of the
  window's daily spread mean_FAST r - mean_SLOW r at fee 0), 5,000 draws, the same draws at both fees; the prior is two-sided
  (trend_momentum-H3V), so the CI is the two-sided 95% percentile interval (90% printed beside). Rule per fee: G >= 0.3 and the 95% CI's lower
  bound > 0. The slow tilt is proposed only if the rule holds at both fees (0% and 0.25%) and survives the S3 kill (2.3): G_S3 = the same
  statistic with S3 in place of POST must be > 0 (a zero or opposite sign kills; < -1 bootstrap SE also labels it 'contradicted in S3').
  A G <= -0.3 with the CI below 0 (slow lost more) is reported but triggers nothing (the entry names only fast decay).
D12.2 (D-D12-1, D-D12-2). Strategies: V7ns (the L.5 benchmark, 85 USD cex0) and B4.3's four components R3, R5, ZCombo (form a), EWMAC,
  each as the whole engine target with the range bid off (share 0), 85 USD cex0 from 2014-01-01, exactly as B4.3's counted component runs
  (rerun here to get the engine's daily exposure; the returns must reproduce out/B4/b43_daily_returns.csv); the B4.3 ensemble (share 0)
  and blend (V7ns + ensemble, share 1) are reference rows. Exposure e_t = the engine's end-of-day exposure of day t, taken as the exposure
  in force during day t (the daily target is set at the day's first bars from the previous close; the end of day t is after its trades).
  Major troughs (the entry: "defined ex post as the largest drawdown troughs"; PREREG gives no number, fixed here from BTC prices only):
  a zigzag on the engine close from 2011-08-18 with a 30% reversal (a swing low is confirmed when the close rises 30% above it, a swing
  high when it falls 30% below it); a major trough = a swing low dated 2014-01-01..WEND whose decline from the preceding swing high is
  >= 50%. Reference definition printed beside: the troughs of BTC's all-time-high drawdown episodes (one all-time high to the next) of
  depth >= 50%. Return foregone after trough tau: F = sum over t = tau+1..tau+60 of [log(1 + R_t) - log(1 + r_t)] (log points; > 0: the
  strategy captured less of the rebound than hold), with the strategy's mean exposure over the 60 days and the first day its exposure
  reached 0.5. A trough whose 60 days run past WEND is reported in an S3 row only. Choppy windows (the entry: "pre-listed"; PREREG lists
  none, so the list is fixed here from BTC prices only, before any strategy number): the calendar quarters 2014Q1..2025Q4 (2025Q4 ends on
  WEND) whose Kaufman efficiency ratio ER = |log P_end - log P_start| / sum |daily log returns| (P_start = the previous quarter's last
  close) is in the lowest third of the 48 quarters (16 quarters; ties by date). Whipsaw in window w: W = sum log(1 + r_t) - sum log(1 +
  ebar_w R_t), ebar_w = the mean of e_t over w (< 0: timing lost against a constant exposure at the strategy's own average exposure in
  the window); also the strategy's and hold's log returns and the number of exposure changes (|de| >= 0.01). Totals per strategy: the sum
  of W over the choppy quarters and of F over the major troughs. No rule.
D12.3. Series: V7ns, R3, R5, ZCombo (the Combo), with EWMAC and the ensemble as reference rows, and hold; cex0 (the D12.2 runs) primary,
  cex25 reported (B4.3's published cex25 component returns, out/B4/b43_daily_returns.csv, and the V7ns 85 USD cex25 benchmark). SR =
  annualized Sharpe of daily simple returns in a window. Non-overlapping 2-year blocks 2014-2015, 2016-2017, 2018-2019, 2020-2021,
  2022-2023, 2024-01-01..WEND (6 points): OLS SR_s = a + b SR_hold, classical SE. Overlapping: 730-day windows ending on every month end
  2015-12-31..2025-11-30 and on WEND (121 windows): OLS with Newey-West HAC SE (Bartlett, lag 24 = the overlap in months; lag 36 beside).
  Output slope, intercept (trend SR at zero drift) and R^2. No rule.
D12.4 (D-D12-5, D-D12-6). Sources, each on its own span inside 2014-01-01..WEND (S1 and S2 parts and S3 reported):
  V7ns (85 USD cex0 benchmark; e = the day's end exposure, as in D12.2); the range-bid sleeve (V7ns - v7z at 85 USD cex0: r = the daily
  return difference, e = the exposure difference); the crash-buy and the no-stop ladder (the L.6 sleeves on Bitstamp minutes, 0% fee +
  2 bp half-spread, sleeve-level fractions with the minimum check off, as B3.4's sleeve-level runs; one path 2014-01-01..2026-12-08; r =
  the crash-buy's daily P&L / the ladder's equity change; e = the day's share of minutes in position / the day's mean position value over
  equity); the harvest sleeve (B4.2's 'none' policy at 85 USD, sleeve 42.5 USD from 2016-01-01 with the live lot count and the 2.6 minimum,
  rerun with b4_core.hv_run and checked against out/B4/b42_daily_fix1.csv; e = lots value / sleeve value at the previous day's close;
  1,000 USD reported); and the board forecasters that D13.3 recomputed (b_D13's code; the current join, except the two crowd sources,
  which read the Binance metrics row of day t-2 on day t, D13.3's strict join, because the live collector fetches a day's file only two
  days later and D13.3 re-graded top_vs_crowd on that record): p9_dir0 and p9_dir0e (4 hours,
  hourly calls), gbm28 and analog2 (1 day), crowd_contra and top_vs_crowd (7 days, daily calls), swing (setup long 5% / 7 days, 4-hour
  calls), each extended to 2026-12-08 for S3 (walk-forward: the pre-S3 forecasts do not depend on the extension). Long-only mapping: a
  call that leans long (p >= 0.5, the board's call_grade_ge; lean = +1 for the crowd sources) holds a long position, any other call
  holds cash; each call holds 1/H of the source's book over its own horizon H (4 hourly calls, 1 daily call, 7 daily calls, 42 four-
  hour calls), so the exposure at a time is the share of long calls in force; returns on the source's own grid (Bitstamp hourly closes for
  p9, the tf28 1d closes for gbm28/analog2, the engine close for the crowd sources, the swing's 4-hour closes), compounded to UTC days,
  no costs. Reference variant: each call held only until the source's next call. magnitude sources (mag_*) are not directional and the
  AI / arena sources are not reproducible (D13.3): not timing sources here. Statistics on the daily rows of each sample: Jensen OLS
  r = a + b R (alpha = 365 a), Treynor-Mazuy r = a + b R + g R^2, both with Newey-West SE (Bartlett, lag max(10, H in days)); the
  constant-exposure benchmark ebar R (ebar = the source's mean daily exposure in the sample), excess x_t = r_t - ebar R_t, mean x x 365
  with the stationary-bootstrap 95% two-sided percentile CI (fixed-b HAC t and Newey-West t beside). Rule: "edge" iff mean x > 0 and
  the CI's lower bound > 0 on the pre-S3 span; S3 kill (2.3): an "edge" whose S3 mean x (S3's own ebar) is <= 0 is withdrawn ('edge
  killed in S3'; < -1 SE also 'contradicted in S3'); otherwise "average exposure". Reference rows (harvest-1000 and the next-call
  variants) get labels too but do not decide the register status.
D12.5 (D-D12-3). Modules: V7ns, the range-bid sleeve (V7ns - v7z, a difference: summed over a block), the crash-buy and ladder sleeves,
  the harvest sleeve (85 USD; 1,000 USD and v7z reported), as in D12.4, each on its own span to WEND (S3 reported). Horizons h = 1, 7, 30,
  365 days: non-overlapping blocks of h days anchored at the span's end (a first incomplete block is dropped), block returns compounded
  (summed for the difference series). Skew = the adjusted Fisher-Pearson G1 (scipy bias=False). 90% CI: stationary bootstrap of the block
  series, mean block = max(Politis-White, ceil(10 / h)) blocks, 5,000 draws, 5%-95% percentiles. Outlier-trimmed skew: G1 after dropping
  the k = max(1, floor(1% n)) largest and k smallest block returns. Bowley quartile skew and the overlapping-window skew (h = 7, 30, 365)
  are printed for reference. Rule: the R13 skew budget applies to a module only if the 90% CIs of its h = 30 and h = 365 skew both lie
  entirely below 0 (a shadow default and owner proposal only, 2.12). Reference modules (harvest-1000, v7z) do not decide the status.
Register: one line per entry (family deterministic, kind test), 'ran' with n; then D12.1 'passed' = slow tilt proposed / 'failed' = equal
  weights stay; D12.4 'passed' = at least one source keeps an "edge" label / 'failed' = none; D12.5 'passed' = the budget applies to at
  least one module / 'failed' = none; D12.2 and D12.3 are output only ('ran')."""
import os, sys, json, time, math, traceback, shutil
sys.dont_write_bytecode = True
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ[_v] = '2'
import warnings
import numpy as np, pandas as pd
from scipy import stats as sst
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib
import lib_stats as LS
import lib_engine as LE
import b4_core as B4
import b_D13 as D13
warnings.filterwarnings('ignore')

BATCH = 'D12'
OUTD = os.path.join(lib.OUT, 'D12')
TMP = os.path.join(lib.SCRATCH, 'd12tmp')
T = lib.T
SEED = {e: lib.seed_of(n) for e, n in (('D12.1', 1201), ('D12.2', 1202), ('D12.3', 1203), ('D12.4', 1204), ('D12.5', 1205))}
WEND = lib.S2[1]
S3W = lib.S3
S3END = lib.S3[1]
NB = 5000
NAMES = {'D12.1': 'D12.1 trend_momentum-H3V (merged trend_momentum-H3): fast vs slow decay of the Zarattini lookbacks',
         'D12.2': 'D12.2 trend_momentum-H7: episode attribution of trend crash costs',
         'D12.3': 'D12.3 trend_momentum-H9V: drift attribution of trend Sharpe',
         'D12.4': 'D12.4 ml_forecasting-H9: beta vs timing of every timing source',
         'D12.5': 'D12.5 books_systematic-H12V: skew of every module at matched horizons'}
WINDOWS = {'D12.1': (T('2014-01-01'), S3END), 'D12.2': (T('2011-08-18'), S3END), 'D12.3': (T('2014-01-01'), WEND),
           'D12.4': (T('2014-01-01'), S3END), 'D12.5': (T('2014-01-01'), S3END)}
ZN = (5, 10, 20, 30, 60, 90, 150, 250, 360)
FAST = (5, 10, 20); SLOW = (30, 60, 90, 150, 250, 360)
W121 = dict(PRE=(T('2015-01-01'), T('2021-10-31')), POST=(T('2021-11-01'), WEND), Y2014=(T('2014-01-01'), T('2014-12-31')), S3=S3W,
            FULL=(T('2015-01-01'), WEND))
FEES = {'f0': 0., 'f25': .0025}
SLIP = .0002
LOGF = None

def log(*a):
    s = time.strftime('%H:%M:%S') + ' ' + ' '.join(str(x) for x in a)
    print(s, flush=True)
    if LOGF:
        with open(LOGF, 'a') as f: f.write(s + '\n')

def r6(x):
    try:
        x = float(x)
        return None if not math.isfinite(x) else round(x, 6)
    except Exception: return None

def wcut(s, w):
    a, b = w; return s[(s.index >= a) & (s.index <= b)]

def jsonable(x):
    if isinstance(x, dict): return {str(k): jsonable(v) for k, v in x.items() if not str(k).startswith('_')}
    if isinstance(x, (list, tuple)): return [jsonable(v) for v in x]
    if isinstance(x, (np.floating, float)): return None if not np.isfinite(x) else float(x)
    if isinstance(x, (np.integer,)): return int(x)
    if isinstance(x, (np.bool_,)): return bool(x)
    if isinstance(x, pd.Timestamp): return str(x.date()) if x == x.normalize() else str(x)
    if isinstance(x, (np.ndarray, pd.Series, pd.DataFrame)): return None
    return x

def sharpe(r):
    r = np.asarray(r, float); s = r.std(ddof=1) if len(r) > 1 else np.nan
    return float(r.mean() / s * np.sqrt(365.)) if s and s > 0 else np.nan

def sharpe_rows(R):
    """annualized Sharpe of each row of R (B, T)"""
    m = R.mean(-1); s = R.std(-1, ddof=1)
    with np.errstate(invalid='ignore', divide='ignore'): return np.where(s > 0, m / s * np.sqrt(365.), np.nan)

def boot_idx(n, B, block, rng, chunk=500):
    for s in range(0, B, chunk):
        yield LS.sb_indices(n, min(chunk, B - s), block, rng=rng)

def pw_block(x, floor=10.):
    return max(float(floor), float(LS.politis_white(np.asarray(x, float))))

# ====================================================================================================================== OLS with HAC
def ols_hac(y, X, lag):
    """OLS of y on [1, X]: coefficients, classical SE, Newey-West (Bartlett, `lag`) SE, R^2, n"""
    y = np.asarray(y, float); X = np.asarray(X, float)
    if X.ndim == 1: X = X[:, None]
    k = np.isfinite(y) & np.all(np.isfinite(X), 1); y = y[k]; X = X[k]
    A = np.c_[np.ones(len(y)), X]; n, p = A.shape
    if n <= p + 1: return dict(n=int(n))
    XtX = A.T @ A; iX = np.linalg.pinv(XtX); b = iX @ A.T @ y; e = y - A @ b
    s2 = float(e @ e / (n - p)); se_c = np.sqrt(np.diag(iX) * s2)
    U = A * e[:, None]; S = U.T @ U
    L = int(min(lag, n - 1))
    for l in range(1, L + 1):
        w = 1 - l / (L + 1.); G = U[l:].T @ U[:-l]; S += w * (G + G.T)
    V = iX @ S @ iX; se_h = np.sqrt(np.maximum(np.diag(V), 0))
    tss = float(((y - y.mean()) ** 2).sum()); r2 = 1 - float(e @ e) / tss if tss > 0 else np.nan
    return dict(coef=b.tolist(), se=se_c.tolist(), se_hac=se_h.tolist(), t_hac=(b / np.where(se_h > 0, se_h, np.nan)).tolist(),
                t=(b / np.where(se_c > 0, se_c, np.nan)).tolist(), r2=float(r2), n=int(n), lag=L)

# ====================================================================================================================== providers
class Real:
    synthetic = False
    def __init__(self):
        self.B4 = B4.Real(); self.I = self.B4.I; self.close = self.B4.close
    def bench(self, name, ex='cex0', cap=85.):
        d = LE.bench(name, cap, ex)['days']; return d[d.index <= lib.LAST_FULL]
    def engine(self, key, ex, cap, start, X=None, inp=None, **kw): return self.B4.engine(key, ex, cap, start, X=X, inp=inp, **kw)
    def minutes(self, day0, day1): return LE.MinuteData(day0, day1)
    def harvest_inputs(self): return B4.harvest_inputs_live(self.I, {'f0': 0.})
    def board(self, w0, w1): return board_real(w0, w1, self.I)
    def b43_file(self): return read_csv(os.path.join(lib.OUT, 'B4', 'b43_daily_returns.csv'))
    def b42_file(self): return read_csv(os.path.join(lib.OUT, 'B4', 'b42_daily_fix1.csv'))

def read_csv(p):
    x = pd.read_csv(p, index_col=0); x.index = pd.to_datetime(x.index, utc=True); return x

class Synthetic:
    """development only (2.13): B4's synthetic provider (synthetic 5-minute bars, closes, minutes and engine paths) plus synthetic board
    calls; prints only synthetic numbers"""
    synthetic = True
    def __init__(self, seed=7):
        self.S = B4.Synthetic(seed); self.I = self.S.I; self.close = self.S.close; self.seed = seed
    def bench(self, name, ex='cex0', cap=85.):
        h = abs(hash((name, ex, cap))) % 1000
        r = self.S.engine(lib.register().T.rows()[0]['key'], ex, cap, '2014-01-01', share=0. if name == 'v7z' else None)
        d = r['days'].copy(); d.loc[:, 'exposure'] = d['exposure'] * (1. if name == 'V7ns' else .9); return d
    def engine(self, key, ex, cap, start, X=None, inp=None, **kw): return self.S.engine(key, ex, cap, start, X=X, inp=inp, **kw)
    def minutes(self, day0, day1):
        a, b = T(day0), T(day1); em = np.arange(int(a.value // 60_000_000_000), int(b.value // 60_000_000_000), dtype=np.int64)
        rng = np.random.default_rng(self.seed); z = rng.standard_normal(len(em) - 1) * 2.2e-3
        c = 500. * np.exp(np.r_[0., np.cumsum(z)]); o = np.r_[c[0], c[:-1]]; w = np.abs(rng.standard_normal(len(c))) * 4e-4
        D = B4._SynMinutes(em, o, np.maximum(o, c) * (1 + w), np.minimum(o, c) * (1 - w), c)
        D.idx = lambda ts: int(np.searchsorted(D.em, int(T(ts).value // 60_000_000_000)))
        return D
    def harvest_inputs(self): return B4.harvest_inputs_live(self.I, {'f0': 0.})
    def board(self, w0, w1):
        rng = np.random.default_rng(self.seed + 1); c = self.close; out = {}
        hrs = pd.date_range(w0, w1 + pd.Timedelta(hours=23), freq='1h', tz='UTC')
        ch = pd.Series(np.exp(np.cumsum(rng.standard_normal(len(hrs)) * .006)) * 1000., index=hrs)
        for nm in ('p9_dir0', 'p9_dir0e'):
            out[nm] = dict(grid=ch, call=pd.Series((rng.random(len(hrs)) > .45).astype(float), index=hrs), H=4, shift=0, label='left', horizon_days=4 / 24.)
        cd = c[(c.index >= w0) & (c.index <= w1)]
        for nm in ('gbm28', 'analog2'):
            out[nm] = dict(grid=cd, call=pd.Series((rng.random(len(cd)) > .48).astype(float), index=cd.index), H=1, shift=1, label='day', horizon_days=1.)
        for nm in ('crowd_contra', 'top_vs_crowd'):
            cc = cd[cd.index >= T('2020-12-01')]
            out[nm] = dict(grid=cc, call=pd.Series((rng.random(len(cc)) > .8).astype(float), index=cc.index), H=7, shift=0, label='day', horizon_days=7.)
        h4 = ch[ch.index.hour % 4 == 0]; h4 = h4[h4.index >= T('2017-01-01')]
        out['swing'] = dict(grid=h4, call=pd.Series((rng.random(len(h4)) > .5).astype(float), index=h4.index), H=42, shift=1, label='right', horizon_days=7.)
        return out, dict(note='synthetic calls')
    def b43_file(self): return None
    def b42_file(self): return None

# ====================================================================================================================== D12.1
def d121_returns(px, fee):
    """per lookback n: the binary Zarattini model's daily return net of fee + 2 bp per unit of exposure change; hold = R"""
    R = px.pct_change(); out = {}; pos = {}
    for n in ZN:
        p = B4.zar_model(px, n).fillna(0.); pos[n] = p
        pl = p.shift(1).fillna(0.); dp = (pl - pl.shift(1).fillna(0.)).abs()
        out[n] = pl * R - (fee + SLIP) * dp
    out['hold'] = R
    return pd.DataFrame(out).iloc[1:], pd.DataFrame(pos)

def run_D121(P, key):
    px = B4.px_series(P.close); seed = SEED['D12.1']
    res = dict(lookbacks=list(ZN), fast=list(FAST), slow=list(SLOW), windows={k: [str(a.date()), str(b.date())] for k, (a, b) in W121.items()}, fees={})
    rets = {}; pos = None
    for fk, fee in FEES.items():
        rets[fk], pos = d121_returns(px, fee)
    # point estimates
    def dsr_table(Rw):
        h = sharpe(Rw['hold'].values); return {n: sharpe(Rw[n].values) - h for n in ZN}, h
    for fk in FEES:
        tab = {}; raw = {}
        for w in W121:
            Rw = wcut(rets[fk], W121[w]); d, h = dsr_table(Rw); raw[w] = d
            tab[w] = dict(dsr={str(n): r6(v) for n, v in d.items()}, sr={str(n): r6(sharpe(Rw[n].values)) for n in ZN}, sr_hold=r6(h), days=int(len(Rw)),
                          mean_exposure={str(n): r6(float(wcut(pos[n].shift(1), W121[w]).mean())) for n in ZN},
                          changes_yr={str(n): r6(float((wcut(pos[n].shift(1).fillna(0.).diff().abs(), W121[w]) > 0).sum() / max(len(Rw), 1) * 365.)) for n in ZN})
        loss = {n: raw['PRE'][n] - raw['POST'][n] for n in ZN}
        G = float(np.mean([loss[n] for n in FAST]) - np.mean([loss[n] for n in SLOW]))
        loss3 = {n: raw['PRE'][n] - raw['S3'][n] for n in ZN}
        G3 = float(np.mean([loss3[n] for n in FAST]) - np.mean([loss3[n] for n in SLOW]))
        res['fees'][fk] = dict(table=tab, loss={str(n): r6(v) for n, v in loss.items()}, G=r6(G), loss_S3={str(n): r6(v) for n, v in loss3.items()}, G_S3=r6(G3))
    # bootstrap: independent stationary-bootstrap draws in PRE, POST and S3; the same draws for both fees and all ten series
    cols = list(ZN) + ['hold']; rng = np.random.default_rng(seed); draws = {fk: dict(G=[], G3=[], loss=[]) for fk in FEES}
    blocks = {}
    M = {fk: {w: wcut(rets[fk], W121[w])[cols].values for w in ('PRE', 'POST', 'S3')} for fk in FEES}
    for w in ('PRE', 'POST', 'S3'):
        x = M['f0'][w]; spread = x[:, :3].mean(1) - x[:, 3:9].mean(1); blocks[w] = pw_block(spread)
    IDX = {w: np.concatenate(list(boot_idx(M['f0'][w].shape[0], NB, blocks[w], rng)), 0) for w in ('PRE', 'POST', 'S3')}
    for fk in FEES:
        dS = {}
        for w in ('PRE', 'POST', 'S3'):
            X = M[fk][w]; out = np.empty((NB, len(ZN)))
            for s in range(0, NB, 500):
                ix = IDX[w][s:s + 500]; Rb = X[ix]                        # (b, T, 10)
                sr = sharpe_rows(np.moveaxis(Rb, 2, 1))                  # (b, 10)
                out[s:s + 500] = sr[:, :9] - sr[:, 9:10]
            dS[w] = out
        Lb = dS['PRE'] - dS['POST']; L3 = dS['PRE'] - dS['S3']
        fi = [ZN.index(n) for n in FAST]; si = [ZN.index(n) for n in SLOW]
        Gb = Lb[:, fi].mean(1) - Lb[:, si].mean(1); G3b = L3[:, fi].mean(1) - L3[:, si].mean(1)
        f = res['fees'][fk]; G = f['G']; G3 = f['G_S3']
        f['boot'] = dict(B=NB, blocks={w: r6(b) for w, b in blocks.items()}, G_se=r6(Gb.std(ddof=1)), G_ci95=[r6(np.percentile(Gb, 2.5)), r6(np.percentile(Gb, 97.5))],
                         G_ci90=[r6(np.percentile(Gb, 5)), r6(np.percentile(Gb, 95))], G_S3_se=r6(G3b.std(ddof=1)),
                         G_S3_ci95=[r6(np.percentile(G3b, 2.5)), r6(np.percentile(G3b, 97.5))],
                         loss_ci95={str(n): [r6(np.percentile(Lb[:, i], 2.5)), r6(np.percentile(Lb[:, i], 97.5))] for i, n in enumerate(ZN)},
                         loss_se={str(n): r6(Lb[:, i].std(ddof=1)) for i, n in enumerate(ZN)})
        lo = f['boot']['G_ci95'][0]; hi = f['boot']['G_ci95'][1]
        f['rule_met'] = bool(G is not None and G >= .3 and lo is not None and lo > 0)
        f['opposite_met'] = bool(G is not None and G <= -.3 and hi is not None and hi < 0)
    both = all(res['fees'][fk]['rule_met'] for fk in FEES)
    s3 = {}
    for fk in FEES:
        f = res['fees'][fk]; g3 = f['G_S3']; se3 = f['boot']['G_S3_se']
        s3[fk] = dict(G_S3=g3, se=se3, same_sign=bool(g3 is not None and g3 > 0), contradicted=bool(g3 is not None and se3 is not None and g3 < -se3))
    killed = both and not all(s3[fk]['same_sign'] for fk in FEES)
    res['s3_kill'] = dict(applies=bool(both), by_fee=s3, killed=bool(killed), contradicted=bool(both and any(s3[fk]['contradicted'] for fk in FEES)))
    res['rule_met_both_fees'] = bool(both)
    res['decision'] = 'slow tilt proposed for the forward ensemble (by amendment; shadow and owner proposal only, 2.12)' if (both and not killed) else \
        ('equal weights stay (rule met at both fees but killed in S3)' if killed else 'equal weights stay')
    res['n'] = int(len(wcut(rets['f0'], W121['FULL'])))
    rows = []
    for fk in FEES:
        for w, t in res['fees'][fk]['table'].items():
            for n in ZN: rows.append(dict(fee=fk, window=w, lookback=n, dsr=t['dsr'][str(n)], sr=t['sr'][str(n)], sr_hold=t['sr_hold'], mean_exposure=t['mean_exposure'][str(n)], changes_yr=t['changes_yr'][str(n)]))
    res['_rows'] = rows
    return res

# ====================================================================================================================== D12.2 / D12.3 inputs: the engine runs
def component_runs(P, key):
    """B4.3's component runs (85 USD cex0, share 0, the component as the whole target), the ensemble (share 0) and the blend (share 1)"""
    idx = P.I['idx']; px = B4.px_series(P.close); comps = B4.components(px)
    ens = sum(comps[n] for n in ('R3', 'R5', 'ZCombo', 'EWMAC')) / 4.
    runs = {}
    for n in ('R3', 'R5', 'ZCombo', 'EWMAC'):
        runs[n] = P.engine(key, 'cex0', 85., '2014-01-01', X=dict(f=B4.replace_hook(comps[n].reindex(idx), idx)), share=0., **LE.v7ns_kw())
    runs['ensemble'] = P.engine(key, 'cex0', 85., '2014-01-01', X=dict(f=B4.replace_hook(ens.reindex(idx), idx)), share=0., **LE.v7ns_kw())
    runs['blend'] = P.engine(key, 'cex0', 85., '2014-01-01', X=dict(f=B4.blend_hook(ens.reindex(idx), idx)), **LE.v7ns_kw())
    return runs

def strat_frame(days):
    """daily return r (value change), exposure at the end of the day e and the exposure in force during the day e_in"""
    v = days['value']; v = v[v.index <= lib.LAST_FULL]
    d = pd.DataFrame(dict(r=v.pct_change(), e=days['exposure'].reindex(v.index)))
    d['e_in'] = d.e; return d.iloc[1:]                       # the day's end exposure is the one in force during the day (docstring)

def reproduce_b43(P, runs):
    f = P.b43_file()
    if f is None: return dict(note='synthetic: no file')
    out = {}
    for n, col in (('R3', 'comp-R3|85|cex0'), ('R5', 'comp-R5|85|cex0'), ('ZCombo', 'comp-ZCombo|85|cex0'), ('EWMAC', 'comp-EWMAC|85|cex0'), ('ensemble', 'ensemble|85|cex0'),
                   ('blend', 'blend|85|cex0')):
        r = runs[n]['ret']; j = pd.concat([r.rename('a'), f[col].rename('b')], axis=1).dropna(); j = j[j.index >= T('2014-01-02')]
        out[n] = dict(days=int(len(j)), max_abs_diff=float((j.a - j.b).abs().max()))
    out['ok'] = all(v['max_abs_diff'] < 5e-9 for v in out.values() if isinstance(v, dict))
    return out

# ====================================================================================================================== D12.2
def zigzag(close, thr=.30):
    c = close.values; piv = []; mode = None; hi = lo = 0
    for i in range(1, len(c)):
        if mode is None:
            if c[i] > c[hi]: hi = i
            if c[i] < c[lo]: lo = i
            if c[i] >= c[lo] * (1 + thr) and lo < i: piv.append(('L', lo)); mode = 'up'; hi = i
            elif c[i] <= c[hi] * (1 - thr) and hi < i: piv.append(('H', hi)); mode = 'down'; lo = i
        elif mode == 'up':
            if c[i] > c[hi]: hi = i
            elif c[i] <= c[hi] * (1 - thr): piv.append(('H', hi)); mode = 'down'; lo = i
        else:
            if c[i] < c[lo]: lo = i
            elif c[i] >= c[lo] * (1 + thr): piv.append(('L', lo)); mode = 'up'; hi = i
    return [(k, close.index[i], float(c[i])) for k, i in piv]

def major_troughs(close, thr=.30, depth=.50):
    pv = zigzag(close, thr); out = []
    for j, (k, d, p) in enumerate(pv):
        if k != 'L' or j == 0 or pv[j - 1][0] != 'H': continue
        dec = p / pv[j - 1][2] - 1
        if dec <= -depth: out.append(dict(trough=d, price=p, peak=pv[j - 1][1], peak_price=pv[j - 1][2], decline=dec))
    return out, pv

def ath_troughs(close, depth=.50):
    c = close.values; peak = np.maximum.accumulate(c); out = []; i = 0; n = len(c)
    while i < n:
        if c[i] >= peak[i]: i += 1; continue
        j = i
        while j < n and c[j] < peak[i]: j += 1
        seg = slice(i, j); k = i + int(np.argmin(c[seg])); dd = c[k] / peak[i] - 1
        if dd <= -depth: out.append(dict(trough=close.index[k], price=float(c[k]), peak=close.index[i - 1], peak_price=float(peak[i]), decline=float(dd),
                                         recovered=str(close.index[j].date()) if j < n else None))
        i = j
    return out

def choppy_quarters(close, a=T('2014-01-01'), b=WEND):
    lr = np.log(close).diff(); qs = []
    for q in pd.period_range(a.tz_localize(None), b.tz_localize(None), freq='Q'):
        q0 = T(q.start_time.strftime('%Y-%m-%d')); q1 = min(T(q.end_time.strftime('%Y-%m-%d')), b)
        seg = lr[(lr.index >= q0) & (lr.index <= q1)].dropna()
        prev = close[close.index < q0]
        if not len(seg) or not len(prev): continue
        p0 = float(prev.iloc[-1]); p1 = float(close[close.index <= q1].iloc[-1])
        er = abs(math.log(p1 / p0)) / float(seg.abs().sum()) if seg.abs().sum() > 0 else np.nan
        qs.append(dict(quarter=str(q), start=q0, end=q1, er=er, btc_log_return=math.log(p1 / p0), days=int(len(seg))))
    k = len(qs) // 3
    order = sorted(range(len(qs)), key=lambda i: (qs[i]['er'], qs[i]['start']))
    for r, i in enumerate(order): qs[i]['rank'] = r + 1; qs[i]['choppy'] = r < k
    return qs

def run_D122(P, runs, V7, close):
    R = close.pct_change().iloc[1:]
    strats = {'V7ns': V7}
    for n in ('R3', 'R5', 'ZCombo', 'EWMAC', 'ensemble', 'blend'): strats[n] = strat_frame(runs[n]['days'])
    ref = ('ensemble', 'blend')
    mt, piv = major_troughs(close); at = ath_troughs(close); qs = choppy_quarters(close)
    def foregone(df, t0, H=60):
        d = df[(df.index > t0)].iloc[:H]; h = R.reindex(d.index)
        if len(d) < H: return None
        F = float(np.log1p(h).sum() - np.log1p(d.r).sum()); ex = d.e_in.values
        first = next((i + 1 for i, v in enumerate(ex) if v >= .5), None)
        return dict(F=F, hold=float(np.log1p(h).sum()), strat=float(np.log1p(d.r).sum()), mean_exposure=float(np.nanmean(ex)), first_day_exp_ge_half=first,
                    last_day=str(d.index[-1].date()), reaches_s3=bool(d.index[-1] > WEND))
    def whipsaw(df, q0, q1):
        d = wcut(df, (q0, q1)); h = R.reindex(d.index); eb = float(d.e_in.mean())
        W = float(np.log1p(d.r).sum() - np.log1p(eb * h).sum())
        ch = int((d.e.diff().abs() >= .01).sum())
        return dict(W=W, strat=float(np.log1p(d.r).sum()), hold=float(np.log1p(h).sum()), ebar=eb, changes=ch)
    def in_win(t): return (t >= T('2014-01-01')) and (t <= WEND)
    out = dict(troughs_zigzag=[dict(t, trough=str(t['trough'].date()), peak=str(t['peak'].date())) for t in mt if in_win(t['trough'])],
               troughs_ath=[dict(t, trough=str(t['trough'].date()), peak=str(t['peak'].date())) for t in at if in_win(t['trough'])],
               zigzag_pivots=[(k, str(d.date()), p) for k, d, p in piv],
               quarters=[dict(q, start=str(q['start'].date()), end=str(q['end'].date())) for q in qs], strategies={}, reference_rows=list(ref))
    for nm, df in strats.items():
        o = dict(troughs={}, troughs_ath={}, choppy={})
        for t in mt:
            if in_win(t['trough']): o['troughs'][str(t['trough'].date())] = foregone(df, t['trough'])
        for t in at:
            if in_win(t['trough']): o['troughs_ath'][str(t['trough'].date())] = foregone(df, t['trough'])
        for q in qs:
            if q['choppy']: o['choppy'][q['quarter']] = whipsaw(df, q['start'], q['end'])
        pre = [v for v in o['troughs'].values() if v and not v['reaches_s3']]; s3r = [v for v in o['troughs'].values() if v and v['reaches_s3']]
        prea = [v for v in o['troughs_ath'].values() if v and not v['reaches_s3']]
        o['total_foregone'] = float(sum(v['F'] for v in pre)); o['n_troughs'] = len(pre); o['total_foregone_s3_rows'] = float(sum(v['F'] for v in s3r)); o['n_troughs_s3'] = len(s3r)
        o['total_foregone_ath'] = float(sum(v['F'] for v in prea)); o['n_troughs_ath'] = len(prea)
        o['total_whipsaw'] = float(sum(v['W'] for v in o['choppy'].values())); o['n_choppy'] = len(o['choppy'])
        o['mean_whipsaw_per_quarter'] = o['total_whipsaw'] / max(o['n_choppy'], 1); o['mean_foregone_per_trough'] = o['total_foregone'] / max(o['n_troughs'], 1)
        o['whipsaw_share'] = abs(min(o['total_whipsaw'], 0.)) / (abs(min(o['total_whipsaw'], 0.)) + max(o['total_foregone'], 0.)) if (abs(min(o['total_whipsaw'], 0.)) + max(o['total_foregone'], 0.)) > 0 else None
        out['strategies'][nm] = o
    out['n'] = int(sum(1 for t in mt if in_win(t['trough'])))
    return out

# ====================================================================================================================== D12.3
def run_D123(P, runs, V7, close, B43=None, V7_25=None):
    R = close.pct_change().iloc[1:]
    ser = {'V7ns': V7.r, 'R3': strat_frame(runs['R3']['days']).r, 'R5': strat_frame(runs['R5']['days']).r, 'ZCombo': strat_frame(runs['ZCombo']['days']).r,
           'EWMAC': strat_frame(runs['EWMAC']['days']).r, 'ensemble': strat_frame(runs['ensemble']['days']).r}
    fees = {'cex0': ser}
    if B43 is not None and V7_25 is not None:
        fees['cex25'] = {'V7ns': V7_25.r, 'R3': B43['comp-R3|85|cex25'], 'R5': B43['comp-R5|85|cex25'], 'ZCombo': B43['comp-ZCombo|85|cex25'],
                         'EWMAC': B43['comp-EWMAC|85|cex25'], 'ensemble': B43['ensemble|85|cex25']}
    blocks = [(T('2014-01-01'), T('2015-12-31')), (T('2016-01-01'), T('2017-12-31')), (T('2018-01-01'), T('2019-12-31')), (T('2020-01-01'), T('2021-12-31')),
              (T('2022-01-01'), T('2023-12-31')), (T('2024-01-01'), WEND)]
    ends = [T(d.strftime('%Y-%m-%d')) for d in pd.date_range('2015-12-31', '2025-11-30', freq='ME')] + [WEND]
    out = dict(blocks=[[str(a.date()), str(b.date())] for a, b in blocks], overlapping_ends=[str(e.date()) for e in ends], fees={})
    rows = []
    for fk, S in fees.items():
        o = {}
        srh_b = [sharpe(wcut(R, w).values) for w in blocks]
        srh_o = [sharpe(wcut(R, (e - pd.Timedelta(days=729), e)).values) for e in ends]
        for nm, s in S.items():
            s = s[(s.index >= T('2014-01-02'))]
            sb = [sharpe(wcut(s, w).values) for w in blocks]; so = [sharpe(wcut(s, (e - pd.Timedelta(days=729), e)).values) for e in ends]
            nb = ols_hac(sb, srh_b, 0); no = ols_hac(so, srh_o, 24); no36 = ols_hac(so, srh_o, 36)
            o[nm] = dict(nonoverlap=dict(slope=nb.get('coef', [None, None])[1], intercept=nb.get('coef', [None])[0], se_slope=nb.get('se', [None, None])[1],
                                         se_intercept=nb.get('se', [None])[0], r2=nb.get('r2'), n=nb['n'], sr=[r6(x) for x in sb], sr_hold=[r6(x) for x in srh_b]),
                         overlap=dict(slope=no['coef'][1], intercept=no['coef'][0], se_slope_nw24=no['se_hac'][1], se_intercept_nw24=no['se_hac'][0],
                                      se_slope_nw36=no36['se_hac'][1], se_intercept_nw36=no36['se_hac'][0], r2=no['r2'], n=no['n']),
                         full_sr=r6(sharpe(wcut(s, (T('2014-01-01'), WEND)).values)))
            for e, x, h in zip(ends, so, srh_o): rows.append(dict(fee=fk, series=nm, window_end=str(e.date()), sr=r6(x), sr_hold=r6(h)))
        o['hold_full_sr'] = r6(sharpe(wcut(R, (T('2014-01-01'), WEND)).values))
        out['fees'][fk] = o
    out['_rows'] = rows; out['n'] = len(ends)
    return out

# ====================================================================================================================== D12.4 / D12.5 sources and modules
def sleeves(P, key):
    D = P.minutes('2013-12-01', '2026-12-09'); i0 = D.idx('2014-01-01'); i1 = D.idx('2026-12-09'); X = D.exe_bitstamp()
    cb = LE.sleeve_crashbuy(D, i0, i1, fee=0., X=X, cap_usd=0., key=key)
    ld = LE.sleeve_ladder(D, i0, i1, fee=0., X=X, cap_usd=0., key=key)
    cbf = pd.DataFrame(dict(r=cb['pnl'], e=cb['exposure']), index=cb['days']); cbf['e_in'] = cbf.e
    eq = pd.Series(ld['equity'], index=ld['days']); r = eq / eq.shift(1).fillna(1.) - 1
    ldf = pd.DataFrame(dict(r=r.values, e=ld['exposure']), index=ld['days']); ldf['e_in'] = ldf.e
    info = dict(crashbuy_trades=int(len(cb['trades'])), ladder_buys=ld['buys'], ladder_tp=ld['tp'])
    del D
    return cbf[cbf.index <= S3END], ldf[ldf.index <= S3END], info

def harvest(P, key, HI, C):
    I = P.I; b5 = I['b5']; sel = (b5.index > T('2016-01-01')) & (b5.index <= T('2026-12-09'))
    bs = b5[sel]; vol5 = HI['vol5'][sel]; gate5 = HI['gate5'][sel]; ks, ms, ws = (a[sel] for a in HI['prm']['f0']); mn = LE.min_rule_X(C)
    s = B4.hv_run(bs, vol5, gate5, ks, ms, ws, C / 2., 0., mn['minabs'], mn['minbtc'], nrule=1, policy=0, E0=C, dl_mode=0, sig_day=None, K_day=None, key=key)
    Dd = s['D']; V = Dd.V; df = pd.DataFrame(dict(r=V / V.shift(1) - 1, e=Dd.LV / Dd.V), index=Dd.index); df['e_in'] = df.e.shift(1)
    return df.iloc[1:][lambda x: x.index <= S3END], Dd

def reproduce_b42(P, Dd):
    f = P.b42_file()
    if f is None: return dict(note='synthetic: no file')
    j = pd.concat([Dd.V.rename('a'), f['85|f0|none|sleeve_money'].rename('b')], axis=1).dropna()
    rel = ((j.a - j.b).abs() / j.b.abs()).max()
    return dict(days=int(len(j)), max_rel_diff=float(rel), ok=bool(rel < 1e-8))

def map_board(src, Hn=None):
    """a board source's calls -> daily (r, R, e): each call holds 1/H of the book over its horizon (Hn=1: until the next call)"""
    g = src['grid'].astype(float); call = src['call'].reindex(g.index)
    H = src['H'] if Hn is None else Hn
    e = call.rolling(H, min_periods=1).mean()
    if src['shift']: e = e.shift(1)
    rg = g.pct_change()
    df = pd.DataFrame(dict(x=e * rg, r=rg, e=e)).dropna()
    if src['label'] == 'left': day = df.index.floor('D')
    elif src['label'] == 'right': day = (df.index - pd.Timedelta(seconds=1)).floor('D')
    else: day = df.index
    gb = df.groupby(day)
    out = pd.DataFrame(dict(r=gb.x.apply(lambda v: float(np.prod(1 + v.values) - 1)), R=gb.r.apply(lambda v: float(np.prod(1 + v.values) - 1)), e=gb.e.mean()))
    out['e_in'] = out.e
    first = call.dropna().index.min()
    return out[(out.index >= (first.floor('D') if first is not None and first == first else out.index.min())) & (out.index <= S3END)]

def board_real(w0, w1, I):
    """the board forecasters D13.3 recomputed (b_D13's code, the current join only), extended to w1; returns per source its price grid, its
    long calls (1 long, 0 cash, NaN none) on its decision grid, H, the shift of the call to the interval it covers and the day label"""
    out = {}; info = {}
    # ---- p9 dir0 / dir0e (hourly calls, 4-hour horizon); row H's features read bars closed before H opens; its call covers hours H..H+3
    cm = D13.cm_frame()
    m = lib.minutes(T('2014-01-01'), w1 + pd.Timedelta(days=2)); h = D13.pm_hourly(m[['open', 'high', 'low', 'close', 'volume']]); del m
    h = h[h.index <= w1 + pd.Timedelta(hours=23)]
    oc_rows = D13.pm_onchain_rows(cm[['CapMVRVCur', 'AdrActCnt', 'HashRate']].apply(pd.to_numeric, errors='coerce'))
    Hx = h.index; jc = (Hx.floor('D') - pd.Timedelta(days=2)); oc_cur = oc_rows.reindex(jc).set_axis(Hx)
    F0 = D13.pm_features(h); Fc = D13.pm_features_rich(h, oc_cur)
    O = h.open.values.astype(float); C = h.close.values.astype(float); y = D13.pm_dir_label(O, C, 4)
    ok = np.all(np.isfinite(F0.values[:, :15]), 1)
    refits = pd.date_range(w0, w1, freq='QS', tz='UTC'); P0 = np.full(len(Hx), np.nan); P1 = np.full(len(Hx), np.nan); nfit = 0
    X0 = F0.values; Xc = Fc.values
    for q, t_ in enumerate(refits):
        t1 = refits[q + 1] if q + 1 < len(refits) else w1 + pd.Timedelta(days=1)
        tr = ok & (Hx < t_ - pd.Timedelta(hours=72)) & (Hx >= T('2014-01-01')) & np.isfinite(y); te = (Hx >= t_) & (Hx < t1)
        if tr.sum() < 1000 or not te.any(): continue
        m0 = D13.pm_hgb().fit(X0[tr], y[tr]); P0[te] = m0.predict_proba(X0[te])[:, 1]
        M2 = D13.pm_fit2(Xc[tr], y[tr]); P1[te] = D13.pm_predict2(M2, Xc[te]); nfit += 1
    hc = h.close.astype(float)
    for nm, p in (('p9_dir0', P0), ('p9_dir0e', P1)):
        ps = pd.Series(p, index=Hx); call = (ps >= .5).astype(float).where(ps.notna())
        out[nm] = dict(grid=hc, call=call, H=4, shift=0, label='left', horizon_days=4 / 24.)
    info['p9'] = dict(fits=nfit, first_call=str(pd.Series(P0, index=Hx).dropna().index.min()))
    del F0, Fc, X0, Xc
    # ---- gbm28 / analog2 (daily calls on the tf28 1d candles; the call at day D covers D+1)
    f = lib.frame('1d', None, D13.day_of(w1) + 1)
    d = pd.DataFrame(dict(o=f['o'], h=f['h'], l=f['l'], c=f['c'], ih=f['ih'], il=f['il'], dd_in=f['dd_in']), index=pd.to_datetime(np.asarray(f['t0'], np.int64) * 60, unit='s', utc=True))
    d = d[(d.c > 0) & (d.index <= w1)]
    fu = lib.funding(); fd = fu.rate.resample('1D').mean()
    Xg, yg = D13.g28_features(d, dict(funding=fd))
    for kind in ('gbm28', 'analog2'):
        Rr, cols = D13.g28_walk(Xg, yg, kind, w1)
        call = (Rr.p >= .5).astype(float).reindex(d.index)
        out[kind] = dict(grid=d.c.astype(float), call=call, H=1, shift=1, label='day', horizon_days=1.)
        info[kind] = dict(features=cols, first_call=str(Rr.index.min().date()))
    # ---- crowd_contra / top_vs_crowd (daily calls; the call of day t reads row t-1 and covers days t..t+6)
    dd = os.path.join(lib.ROOT, 'data/research_cache/metrics'); rows = []
    for fn in sorted(os.listdir(dd)):
        try: dt_ = T(fn.split('metrics-')[1][:10])
        except Exception: continue
        if dt_ > w1: continue
        try:
            import zipfile
            z = zipfile.ZipFile(os.path.join(dd, fn)); mm = pd.read_csv(z.open(z.namelist()[0]))
            rows.append((dt_, float(mm.sum_toptrader_long_short_ratio.mean()), float(mm.count_long_short_ratio.mean()) if 'count_long_short_ratio' in mm else np.nan))
        except Exception: continue
    x = pd.DataFrame(rows, columns=['t', 'top', 'crowd']).set_index('t').sort_index(); x = x[(x.crowd > 0) & (x.top > 0)]
    zc = D13.cr_z(x.crowd); zt = D13.cr_z(np.log(x.top) - np.log(x.crowd))
    close = I['d'].close.copy(); close.index = I['idx']; close = close[close.index <= w1]
    days = close.index[close.index >= T('2020-09-01')]
    for nm, zz, sgn in (('crowd_contra', zc, -1), ('top_vs_crowd', zt, 1)):
        zv = zz.reindex(days - pd.Timedelta(days=2))                  # D13.3's strict join: row t-2 on day t (the live collector's lag)
        lean = np.where(zv.values >= D13.CR_CUT, sgn, np.where(zv.values <= -D13.CR_CUT, -sgn, 0))
        call = pd.Series(np.where(np.isfinite(zv.values), (lean == 1).astype(float), np.nan), index=days)
        out[nm] = dict(grid=close.astype(float), call=call, H=7, shift=0, label='day', horizon_days=7.)
        info[nm] = dict(first_call=str(call.dropna().index.min().date()), long_share=r6(float(call.mean())))
    # ---- swing (4-hour calls at the right-labelled 4-hour closes; the call at tau covers (tau, tau + 4h], horizon 7 days)
    b5 = I['b5']; b5 = b5[b5.index <= w1 + pd.Timedelta(days=1)]
    fu = lib.funding().rate.resample('1D').sum(); Ec = LE.W7.V.confirm(I['E0'], 5); core = pd.Series(Ec.values, index=I['idx'])
    Fs = D13.sw_features(b5, fu, core); Fs = Fs[Fs.index >= T('2013-01-01')]
    Os = D13.sw_outcomes(b5, Fs.index, .05, 7, 1); ps, ys = D13.sw_walk_lr(Fs, Os, w1.year)
    hh = D13.sw_hourly(b5).c.astype(float); g4 = hh.reindex(Fs.index)
    call = (ps >= .5).astype(float).where(ps.notna())
    out['swing'] = dict(grid=g4, call=call, H=42, shift=1, label='right', horizon_days=7.)
    info['swing'] = dict(first_call=str(ps.dropna().index.min()))
    return out, info

def window_stats(df, key, H_days, seed, w):
    """Jensen, Treynor-Mazuy and the constant-exposure excess of one source on the rows of window w"""
    d = wcut(df, w).dropna(subset=['r', 'R', 'e_in'])
    if len(d) < 60: return dict(n=int(len(d)))
    r = d.r.values; R = d.R.values; eb = float(d.e_in.mean()); x = r - eb * R
    lag = int(max(10, math.ceil(H_days)))
    J = ols_hac(r, R, lag); TM = ols_hac(r, np.c_[R, R ** 2], lag)
    o = dict(n=int(len(d)), first=str(d.index[0].date()), last=str(d.index[-1].date()), ebar=eb, mean_r_yr=float(r.mean() * 365 * 100),
             avg_exposure_part_yr=float(eb * R.mean() * 365 * 100), excess_yr=float(x.mean() * 365 * 100),
             jensen=dict(alpha_yr=J['coef'][0] * 365 * 100, alpha_t_nw=J['t_hac'][0], beta=J['coef'][1], beta_se_nw=J['se_hac'][1], r2=J['r2'], lag=lag),
             tm=dict(alpha_yr=TM['coef'][0] * 365 * 100, alpha_t_nw=TM['t_hac'][0], beta=TM['coef'][1], gamma=TM['coef'][2], gamma_t_nw=TM['t_hac'][2], r2=TM['r2']))
    if np.std(x) > 0:
        rng = np.random.default_rng(seed); blk = pw_block(x); mb = np.concatenate([x[ix].mean(1) for ix in boot_idx(len(x), NB, blk, rng)])
        o['boot'] = dict(block=blk, se_yr=float(mb.std(ddof=1) * 365 * 100), ci95_yr=[float(np.percentile(mb, 2.5) * 365 * 100), float(np.percentile(mb, 97.5) * 365 * 100)],
                         ci90_yr=[float(np.percentile(mb, 5) * 365 * 100), float(np.percentile(mb, 95) * 365 * 100)])
        fb = LS.fixedb_t(x, key=key); nw = LS.newey_west(x, lag, key=key)
        o['excess_t_fixedb'] = fb['t']; o['excess_t_nw'] = nw['t']
    return o

def run_D124(P, key, sources, board_info):
    seed = SEED['D12.4']; res = dict(sources={}, board_info=board_info)
    for i, (nm, (df, Hd, kind, span0)) in enumerate(sources.items()):
        o = dict(kind=kind, horizon_days=Hd)
        w_span = (max(span0, df.dropna(subset=['r', 'R', 'e_in']).index.min()), WEND)
        for wn, w in (('span', w_span), ('S1', (max(lib.S1[0], w_span[0]), lib.S1[1])), ('S2', lib.S2), ('S3', S3W)):
            o[wn] = window_stats(df, key, Hd, seed + 7 * i + {'span': 0, 'S1': 1, 'S2': 2, 'S3': 3}[wn], w)
        sp = o['span']; ci = (sp.get('boot') or {}).get('ci95_yr')
        edge = bool(sp.get('excess_yr') is not None and sp['excess_yr'] > 0 and ci is not None and ci[0] > 0)
        s3 = o['S3']; killed = contradicted = False
        if edge:
            if s3.get('excess_yr') is None: o['s3_note'] = 'S3 kill not applicable (no S3 rows)'
            else:
                killed = not (s3['excess_yr'] > 0); se3 = (s3.get('boot') or {}).get('se_yr')
                contradicted = bool(killed and se3 is not None and s3['excess_yr'] < -se3)
        o['label'] = 'edge' if (edge and not killed) else ('edge killed in S3' if edge else 'average exposure')
        o['contradicted_in_S3'] = contradicted; o['edge_pre_s3'] = edge; o['reference'] = bool('(ref)' in nm or 'variant' in nm)
        res['sources'][nm] = o
    res['n'] = int(sum(v['span'].get('n', 0) for v in res['sources'].values()))
    res['edge_sources'] = [k for k, v in res['sources'].items() if v['label'] == 'edge' and not v['reference']]
    res['edge_reference_rows'] = [k for k, v in res['sources'].items() if v['label'] == 'edge' and v['reference']]
    return res

def block_returns(r, h, how='compound'):
    r = r.dropna(); n = len(r) // h
    if n < 1: return pd.Series(dtype=float)
    x = r.iloc[len(r) - n * h:]; g = np.repeat(np.arange(n), h)
    v = x.values.reshape(n, h)
    vals = (np.prod(1 + v, 1) - 1) if how == 'compound' else v.sum(1)
    return pd.Series(vals, index=x.index[h - 1::h])

def skew_g1(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    if len(x) < 3 or np.std(x) == 0: return np.nan
    return float(sst.skew(x, bias=False))

def skew_rows(X):
    n = X.shape[1]; m = X.mean(1, keepdims=True); d = X - m; m2 = (d ** 2).mean(1); m3 = (d ** 3).mean(1)
    with np.errstate(invalid='ignore', divide='ignore'):
        g = m3 / m2 ** 1.5
        return g * np.sqrt(n * (n - 1)) / (n - 2)

def trimmed_skew(x):
    x = np.sort(np.asarray(x, float)); n = len(x); k = max(1, int(math.floor(.01 * n)))
    return skew_g1(x[k:n - k]) if n - 2 * k >= 3 else np.nan

def bowley(x):
    q1, q2, q3 = np.percentile(x, [25, 50, 75]); return float((q3 + q1 - 2 * q2) / (q3 - q1)) if q3 > q1 else np.nan

def run_D125(modules, seed0):
    res = dict(modules={}); rows = []
    for i, (nm, (r, how, span0)) in enumerate(modules.items()):
        o = dict(how=how)
        for wn, w in (('span', (span0, WEND)), ('S3', S3W)):
            rr = wcut(r, w).dropna(); oo = dict(first=str(rr.index[0].date()) if len(rr) else None, last=str(rr.index[-1].date()) if len(rr) else None, days=int(len(rr)))
            for h in (1, 7, 30, 365):
                y = block_returns(rr, h, how); n = len(y)
                c = dict(n=int(n), skew=r6(skew_g1(y.values)) if n >= 3 else None)
                if n >= 3 and wn == 'span' or (wn == 'S3' and h <= 30 and n >= 3):
                    c['trimmed'] = r6(trimmed_skew(y.values)); c['bowley'] = r6(bowley(y.values)) if n >= 4 else None
                    if np.std(y.values) > 0:
                        blk = max(float(LS.politis_white(y.values)), float(math.ceil(10 / h)))
                        rng = np.random.default_rng(seed0 + 31 * i + h + (0 if wn == 'span' else 7))
                        sk = np.concatenate([skew_rows(y.values[ix]) for ix in boot_idx(n, NB, blk, rng)])
                        sk = sk[np.isfinite(sk)]
                        c['ci90'] = [r6(np.percentile(sk, 5)), r6(np.percentile(sk, 95))]; c['block'] = r6(blk); c['boot_valid'] = int(len(sk))
                        c['below0'] = bool(c['ci90'][1] is not None and c['ci90'][1] < 0)
                if wn == 'span' and h > 1 and len(rr) > h:
                    ov = (np.exp(np.log1p(rr).rolling(h).sum()) - 1).dropna() if how == 'compound' else rr.rolling(h).sum().dropna()
                    c['overlap_skew'] = r6(skew_g1(ov.values))
                oo[f'h{h}'] = c
                rows.append(dict(module=nm, window=wn, horizon=h, n=c['n'], skew=c.get('skew'), ci90_lo=(c.get('ci90') or [None, None])[0], ci90_hi=(c.get('ci90') or [None, None])[1],
                                 trimmed=c.get('trimmed'), bowley=c.get('bowley'), overlap_skew=c.get('overlap_skew')))
            o[wn] = oo
        sp = o['span']; o['budget_applies'] = bool(sp['h30'].get('below0') and sp['h365'].get('below0')); o['reference'] = '(ref)' in nm
        res['modules'][nm] = o
    res['_rows'] = rows; res['n'] = int(sum(v['span']['days'] for v in res['modules'].values()))
    res['budget_modules'] = [k for k, v in res['modules'].items() if v['budget_applies'] and not v['reference']]
    res['budget_reference_rows'] = [k for k, v in res['modules'].items() if v['budget_applies'] and v['reference']]
    return res

# ====================================================================================================================== register, run, write
def code_files():
    fs = [os.path.abspath(__file__)] + [os.path.join(HERE, f) for f in ('lib.py', 'lib_engine.py', 'lib_stats.py', 'b4_core.py', 'b_D13.py')]
    fs += [os.path.join(lib.SNAP, m + '.py') for m in ('magnitude', 'histstore', 'trials')] + [os.path.join(lib.FROZEN, f'reverse_bot_v{i}.py') for i in range(2, 8)]
    return fs

CONFIG = {
    'D12.1': dict(models='B4.3 zar_model n in 5..360, binary, cap 1', cost='fee + 2 bp per unit exposure change', fees=[0, .0025], windows={k: [str(a.date()), str(b.date())] for k, (a, b) in W121.items()},
                  stat='G = mean loss FAST(5,10,20) - mean loss SLOW(30..360), loss = dSR(PRE) - dSR(POST)', rule='G >= 0.3 and 95% CI lower > 0 at both fees; S3 kill', boot='stationary, paired, PRE/POST/S3 independent, 5000', seed=SEED['D12.1']),
    'D12.2': dict(strategies=['V7ns', 'R3', 'R5', 'ZCombo', 'EWMAC', 'ensemble (ref)', 'blend (ref)'], capital=85, ex='cex0', troughs='zigzag 30%, decline >= 50% (ATH drawdown >= 50% as reference)',
                  foregone='60 days, log points vs hold', choppy='quarters 2014Q1..2025Q4, Kaufman ER lowest third', whipsaw='log return - log(1 + ebar R), ebar own window mean', seed=SEED['D12.2']),
    'D12.3': dict(series=['V7ns', 'R3', 'R5', 'ZCombo', 'EWMAC (ref)', 'ensemble (ref)'], blocks='2-year non-overlapping x6', overlapping='730 days at month ends, NW lag 24 (36 beside)', fees=['cex0', 'cex25 (B4.3 files)'], seed=SEED['D12.3']),
    'D12.4': dict(sources=['V7ns', 'range-bid', 'crash-buy', 'ladder', 'harvest-85', 'harvest-1000 (ref)', 'p9_dir0', 'p9_dir0e', 'gbm28', 'analog2', 'crowd_contra', 'top_vs_crowd', 'swing'],
                  mapping='long when the call leans long, 1/H of the book per call over its horizon; variant next-call', stats='Jensen, Treynor-Mazuy (NW lag max(10, H)), excess over ebar R, stationary bootstrap 95%',
                  rule='edge iff excess > 0 and 95% CI lower > 0 on the pre-S3 span; S3 kill', seed=SEED['D12.4']),
    'D12.5': dict(modules=['V7ns', 'range-bid', 'crash-buy', 'ladder', 'harvest-85', 'harvest-1000 (ref)', 'v7z (ref)'], horizons=[1, 7, 30, 365], blocks='non-overlapping, anchored at the span end',
                  ci='90% stationary bootstrap of the block series, block max(PW, ceil(10/h))', trimmed='drop k = max(1, floor(1% n)) per tail', rule='h30 and h365 CIs both below 0', seed=SEED['D12.5']),
}

def register_all(R):
    keys = {}
    for e in ('D12.1', 'D12.2', 'D12.3', 'D12.4', 'D12.5'):
        a, b = WINDOWS[e]; keys[e] = R.register('deterministic', NAMES[e] + ' (batch D12)', CONFIG[e], (str(a.date()), str(b.date())), code_files())
    return keys

def compute(P, keys):
    res = dict(entries={}, errors={}, checks={})
    t1 = time.time()
    try:
        res['entries']['D12.1'] = run_D121(P, keys['D12.1']); res['entries']['D12.1']['secs'] = round(time.time() - t1, 1); log('D12.1 done')
    except Exception: res['errors']['D12.1'] = traceback.format_exc()[-3000:]; log('D12.1 error')
    close = P.close; close = close[close.index <= lib.LAST_FULL]
    V7 = strat_frame(P.bench('V7ns', 'cex0')); V7z = strat_frame(P.bench('v7z', 'cex0')); V7_25 = strat_frame(P.bench('V7ns', 'cex25'))
    R = close.pct_change().iloc[1:]
    for df in (V7, V7z, V7_25): df['R'] = R.reindex(df.index)
    runs = None
    t1 = time.time()
    try:
        runs = component_runs(P, keys['D12.2']); res['checks']['b43_reproduction'] = reproduce_b43(P, runs); log('component runs done', res['checks']['b43_reproduction'].get('ok'))
        res['entries']['D12.2'] = run_D122(P, runs, V7, close); res['entries']['D12.2']['secs'] = round(time.time() - t1, 1); log('D12.2 done')
    except Exception: res['errors']['D12.2'] = traceback.format_exc()[-3000:]; log('D12.2 error')
    t1 = time.time()
    try:
        if runs is None: raise RuntimeError('component runs missing')
        res['entries']['D12.3'] = run_D123(P, runs, V7, close, P.b43_file(), V7_25); res['entries']['D12.3']['secs'] = round(time.time() - t1, 1); log('D12.3 done')
    except Exception: res['errors']['D12.3'] = traceback.format_exc()[-3000:]; log('D12.3 error')
    # sources and modules for D12.4 and D12.5
    src = {}; mods = {}; t1 = time.time()
    try:
        rb = pd.DataFrame(dict(r=V7.r - V7z.r, e_in=V7.e_in - V7z.e_in, e=V7.e - V7z.e)); rb['R'] = R.reindex(rb.index)
        src['V7ns'] = (V7, 1., 'core', T('2014-01-01')); src['range-bid'] = (rb, 1., 'sleeve (incremental, V7ns - v7z)', T('2014-01-01'))
        cbf, ldf, sinfo = sleeves(P, keys['D12.4']); res['checks']['sleeves'] = sinfo
        for df in (cbf, ldf): df['R'] = R.reindex(df.index)
        src['crash-buy'] = (cbf, 1., 'sleeve', T('2014-01-01')); src['ladder'] = (ldf, 1., 'sleeve', T('2014-01-01'))
        HI = P.harvest_inputs()
        hv85, D85 = harvest(P, keys['D12.4'], HI, 85.); hv1k, _ = harvest(P, keys['D12.4'], HI, 1000.)
        res['checks']['b42_reproduction'] = reproduce_b42(P, D85); log('sleeves done; b42 reproduction', res['checks']['b42_reproduction'].get('ok'))
        for df in (hv85, hv1k): df['R'] = R.reindex(df.index)
        src['harvest-85'] = (hv85, 1., 'sleeve', T('2016-01-01')); src['harvest-1000 (ref)'] = (hv1k, 1., 'sleeve (reference size)', T('2016-01-01'))
        mods = {'V7ns': (V7.r, 'compound', T('2014-01-01')), 'range-bid': (V7.r - V7z.r, 'sum', T('2014-01-01')), 'crash-buy': (cbf.r, 'compound', T('2014-01-01')),
                'ladder': (ldf.r, 'compound', T('2014-01-01')), 'harvest-85': (hv85.r, 'compound', T('2016-01-01')), 'harvest-1000 (ref)': (hv1k.r, 'compound', T('2016-01-01')),
                'v7z (ref)': (V7z.r, 'compound', T('2014-01-01'))}
    except Exception: res['errors']['sources'] = traceback.format_exc()[-3000:]; log('sources error')
    binfo = {}
    try:
        bd, binfo = P.board(T('2016-01-01'), S3END); log('board forecasts done')
        for nm, s in bd.items():
            df = map_board(s); src[nm] = (df, s['horizon_days'], 'board forecaster', df.index.min())
            dv = map_board(s, 1); src[nm + ' (next-call variant)'] = (dv, max(s['horizon_days'] / s['H'], 1 / 24.), 'board forecaster (reference mapping)', dv.index.min())
    except Exception: res['errors']['board'] = traceback.format_exc()[-3000:]; log('board error')
    t1 = time.time()
    try:
        if 'sources' in res['errors']: raise RuntimeError('sources missing')
        res['entries']['D12.4'] = run_D124(P, keys['D12.4'], src, binfo); res['entries']['D12.4']['secs'] = round(time.time() - t1, 1)
        if 'board' in res['errors']: res['entries']['D12.4']['board_error'] = 'board sources not run: see errors.board'
        log('D12.4 done')
    except Exception: res['errors']['D12.4'] = traceback.format_exc()[-3000:]; log('D12.4 error')
    t1 = time.time()
    try:
        if not mods: raise RuntimeError('modules missing')
        res['entries']['D12.5'] = run_D125(mods, SEED['D12.5']); res['entries']['D12.5']['secs'] = round(time.time() - t1, 1); log('D12.5 done')
    except Exception: res['errors']['D12.5'] = traceback.format_exc()[-3000:]; log('D12.5 error')
    res['_src'] = src
    return res

def write_outputs(res, outd):
    os.makedirs(outd, exist_ok=True)
    e = res['entries']
    if 'D12.1' in e: pd.DataFrame(e['D12.1']['_rows']).to_csv(os.path.join(outd, 'D12_1_lookbacks.csv'), index=False, float_format='%.6g')
    if 'D12.3' in e: pd.DataFrame(e['D12.3']['_rows']).to_csv(os.path.join(outd, 'D12_3_rolling_sr.csv'), index=False, float_format='%.6g')
    if 'D12.5' in e: pd.DataFrame(e['D12.5']['_rows']).to_csv(os.path.join(outd, 'D12_5_skew.csv'), index=False, float_format='%.6g')
    if 'D12.2' in e:
        rows = []
        for nm, o in e['D12.2']['strategies'].items():
            for t, v in o['troughs'].items():
                if v: rows.append(dict(strategy=nm, kind='trough_zigzag', id=t, **{k: v[k] for k in ('F', 'hold', 'strat', 'mean_exposure', 'first_day_exp_ge_half', 'reaches_s3')}))
            for t, v in o['troughs_ath'].items():
                if v: rows.append(dict(strategy=nm, kind='trough_ath', id=t, **{k: v[k] for k in ('F', 'hold', 'strat', 'mean_exposure', 'first_day_exp_ge_half', 'reaches_s3')}))
            for q, v in o['choppy'].items(): rows.append(dict(strategy=nm, kind='choppy_quarter', id=q, W=v['W'], hold=v['hold'], strat=v['strat'], mean_exposure=v['ebar'], changes=v['changes']))
        pd.DataFrame(rows).to_csv(os.path.join(outd, 'D12_2_episodes.csv'), index=False, float_format='%.6g')
    if 'D12.4' in e:
        rows = []
        for nm, o in e['D12.4']['sources'].items():
            for wn in ('span', 'S1', 'S2', 'S3'):
                s = o.get(wn, {})
                if s.get('n', 0) < 60: continue
                rows.append(dict(source=nm, window=wn, n=s['n'], first=s['first'], last=s['last'], ebar=s['ebar'], mean_r_yr=s['mean_r_yr'], avg_exposure_part_yr=s['avg_exposure_part_yr'],
                                 excess_yr=s['excess_yr'], ci95_lo=(s.get('boot') or {}).get('ci95_yr', [None, None])[0], ci95_hi=(s.get('boot') or {}).get('ci95_yr', [None, None])[1],
                                 jensen_alpha_yr=s['jensen']['alpha_yr'], jensen_t=s['jensen']['alpha_t_nw'], beta=s['jensen']['beta'], tm_gamma=s['tm']['gamma'], tm_gamma_t=s['tm']['gamma_t_nw'],
                                 label=o['label'] if wn == 'span' else None))
        pd.DataFrame(rows).to_csv(os.path.join(outd, 'D12_4_sources.csv'), index=False, float_format='%.6g')
        daily = {}
        for nm, (df, *_r) in res.get('_src', {}).items():
            for c in ('r', 'R', 'e_in'): daily[f'{nm}|{c}'] = df[c]
        if daily: pd.DataFrame(daily).to_csv(os.path.join(outd, 'D12_4_daily.csv.gz'), float_format='%.8g')
    out = {k: v for k, v in res.items() if not k.startswith('_')}
    out['entries'] = {k: {kk: vv for kk, vv in v.items() if not kk.startswith('_')} for k, v in res['entries'].items()}
    json.dump(jsonable(out), open(os.path.join(outd, 'D12.json'), 'w'), indent=1, default=str)

def statuses(res):
    st = {}; e = res['entries']
    if 'D12.1' in e: st['D12.1'] = 'passed' if e['D12.1']['decision'].startswith('slow tilt proposed') else 'failed'
    if 'D12.4' in e: st['D12.4'] = 'passed' if e['D12.4']['edge_sources'] else 'failed'
    if 'D12.5' in e: st['D12.5'] = 'passed' if e['D12.5']['budget_modules'] else 'failed'
    return st

NOTES = {'D12.1': 'passed = slow tilt proposed; failed = equal weights stay', 'D12.4': 'passed = at least one source keeps an edge label; failed = none',
         'D12.5': 'passed = the R13 skew budget applies to at least one module; failed = none'}

def main():
    global LOGF
    t0 = time.time(); os.makedirs(OUTD, exist_ok=True); os.makedirs(TMP, exist_ok=True); LOGF = os.path.join(OUTD, 'run_log.txt')
    pre = lib.check_prereg(); lib.check_snapshot(); log('D12 run start; PREREG', pre[:16])
    if os.path.exists(os.path.join(OUTD, 'D12.json')): raise SystemExit('out/D12/D12.json exists: the registered run was already made')
    R = lib.register(); keys = register_all(R); R.vault_open(BATCH); log('registered', len(keys), 'entries + vault_open')
    P = Real()
    res = compute(P, keys)
    res.update(batch=BATCH, prereg_sha256=pre, keys=keys, started=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(t0)), secs=round(time.time() - t0, 1))
    for e, k in keys.items():
        x = res['entries'].get(e)
        R.update(k, 'ran', n=(x or {}).get('n'), note='D12 run' if x else 'D12 run: error, see out/D12/D12.json errors')
    st = statuses(res)
    for e, s in st.items(): R.update(keys[e], s, n=res['entries'][e].get('n'), note=NOTES[e])
    res['final_status'] = st; res['prereg_sha256_after'] = lib.check_prereg()
    write_outputs(res, OUTD)
    shutil.rmtree(TMP, ignore_errors=True)
    log('D12 finished', res['secs'], 's; errors:', list(res['errors']))
    return res

def dev(seed=7):
    """development on synthetic data with a throw-away register (2.13); writes to the scratch folder; prints only synthetic numbers"""
    with lib.temp_register() as REG:
        keys = register_all(REG); P = Synthetic(seed)
        res = compute(P, keys); st = statuses(res)
        d = os.path.join(lib.SCRATCH, 'd12dev'); write_outputs(res, d)
        log('dev statuses', st, 'errors', {k: v[-800:] for k, v in res['errors'].items()})
    return res

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'run': main()
    elif len(sys.argv) > 1 and sys.argv[1] == 'dev': dev()
    else: print('usage: b_D12.py run | dev')
