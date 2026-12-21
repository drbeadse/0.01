"""research_V0.11 batch D14 (PREREG section 26): pre-registered diagnostics, on-chain pruning and timing luck (no selection). Deterministic
entries, family `deterministic` (PREREG section 14); one register line per entry and per part of D14.4. No S3 data is read (every input
ends with the engine day 2025-12-08), so no vault_open is counted.

  D14.1 onchain_valuation-H9    redundancy pruning: Spearman rho, outside halving windows, between log Puell and log(P/SMA365); between
                                valuation momentum and V7's trend features; between S2F and time; NUPL vs MVRV (identity). Rule: rho >= 0.9
                                -> the metric is dropped from all future families (no trial spent on it again).
  D14.2 onchain_valuation-H12   is the VWAP155 proxy new information? Agreement rate and rho between "price > Bitstamp 155-day VWAP" and
                                V7's trend sign / trend_100-200 features, 2014-2025-12-08. Rule: agreement < 80% -> books_crypto-H8's
                                return test may be registered in a later PREREG; otherwise both are dropped as redundant.
  D14.3 onchain_valuation-H15V  MVRV-Z thresholds are a family (already run, outcome-free): recorded as a counting rule (every sigma window
                                of an MVRV-Z threshold rule counts as a separate trial in any future on-chain family).
  D14.4 books_systematic-H9V    timing luck and tranching. (a) V7ns with the daily decision at each of 24 hourly clock times (Bitstamp
                                minutes, 2014-2025-12-08, real 0.00026 BTC rounding): cross-hour SD of CAGR and MaxDD (diagnostic). (b) At
                                1,000 USD (250 USD as a feasibility report): 4 tranches deciding 6 hours apart, each holding 1/4 of the
                                target, net of the extra trades and spread. Rule for (b): dispersion -50% with median CAGR not lower ->
                                tranching is listed for accounts >= 1,000 USD.

Every choice the PREREG text leaves open is fixed below, before the registered run; none was made after a D14 outcome was seen. Code was
developed on synthetic series with a throw-away register (`python3 b_D14.py dev`: day-permuted Bitstamp minutes and a synthetic Coin
Metrics frame, PREREG 2.13). On real data, before the run, only the hour-0 input build was checked (b_D14 check_inputs: lib's I['E0'] and
the band-size input are reproduced exactly, max |difference| 0, with the minutes cut at the end of engine day 2025-12-08), and its build
time was measured; no D14 statistic, correlation or engine return was computed on real data before the registered run. Deviations and
readings are numbered D-D14-* and repeated in RESULTS_D14.md.

GENERAL. Window end WEND = 2025-12-08 (S2 end). No input after the end of engine day 2025-12-08 is read: Bitstamp minutes stamped up to
  and including 2025-12-09 00:00 UTC (that minute closes engine day 2025-12-08, 2.2), Coin Metrics rows dated up to 2025-12-08. Primary
  span of D14.1 and D14.2: 2014-01-01..2025-12-08 (S1 + S2, as D14.2 and D14.4 name), the full pre-2014 span reported beside. No
  bootstrap (no entry asks for a CI). At most 2 worker processes with 1 thread each; no download; nothing under app/, frozen/, tests/ or
  state/ is written; lib*.py is imported, not edited.
D14.1 (D-D14-1, D-D14-2). Coin Metrics frozen/cm_btc.csv, own dates (no lag needed: every D14.1 pair is two same-day functions of the same
  rows), reindexed to a contiguous daily index. SMA365 = the 365-row trailing mean with all 365 rows present. Halving windows: the 365 days
  starting on each halving day (2012-11-28, 2016-07-09, 2020-05-11, 2024-04-20; the halving list of the frozen reverse_bot_v2.features),
  i.e. the days on which an SMA365 of issuance straddles the halving step ("post-halving years", onchain_valuation.md); every D14.1 rho is
  computed on the days outside them (all days reported beside). Pairs and the metric each decides:
    Puell (issuance) = IssTotUSD / SMA365(IssTotUSD) vs P / SMA365(P), P = PriceUSD: rho of the logs (Spearman is invariant to the log)
      -> decides Puell. Puell (revenue) = (IssTotUSD + FeeTotNtv P) / its SMA365 is reported beside (the entry names log Puell; the note
      defines Puell as issuance).
    Valuation momentum (D-D14-2): CryptoQuant's P&L index combines MVRV, NUPL and LTH/STH SOPR with unpublished weights, and SOPR is not
      in the frozen file, so the proxy uses MVRV alone (NUPL is a monotone function of MVRV): VM1 = log MVRV - SMA365(log MVRV) (the P&L
      index minus its 365-day mean) and VM2 = log(SMA30(MVRV) / SMA365(MVRV)) (the MVRV 30-vs-365 cross), both on V7's own MVRV input
      F['mvrv'] (log CapMVRVCur of the previous day, reverse_bot_v2.features), on V7's daily rows. V7's trend features = F['trend_L'] for
      L = 10, 20, 50, 100, 200, 400 (vol-scaled log returns, reverse_bot_v2.features) and the trend basket (reverse_bot_v2.trend_basket,
      the price-trend half of V7's target), all computed by the frozen code on the engine daily closes (Coin Metrics PriceUSD before the
      minutes begin), exactly as reverse_bot_v3.build does. Each VM is decided by its largest |rho| over these 7 features; V7's own
      on-chain momentum feature mvrv_30 is reported beside.
    S2F = SplyCur / (365 SMA365(IssTotNtv)) vs time (days since 2009-01-03) -> decides S2F.
    NUPL = 1 - 1/MVRV vs MVRV (MVRV = CapMVRVCur) -> decides NUPL (an identity: rho = 1 by construction).
  Rule (read as |rho| >= 0.9 on the primary span outside halving windows; the signed rho is printed): the metric is dropped from all
  future families. Register status: passed = at least one metric dropped; failed = none.
D14.2 (D-D14-3). VWAP155 of engine day D = sum over days D-154..D of sum(typical price x volume) / sum(volume), typical price = (high +
  low + close) / 3 of each Bitstamp minute, volume in BTC, flag-1 (zero-volume) minutes contribute nothing; a minute stamped in (D 00:00,
  D+1 00:00] belongs to engine day D (2.2); 155 calendar days (a day without traded volume, e.g. an exchange outage, carries no
  weight; the window needs a positive volume sum). Price = the engine daily close of D (V7's px). State s_D = 1 if
  price > VWAP155 else 0, known at D's close, as V7's features of row D. V7's trend sign = sign(F['trend_100']) and sign(F['trend_200'])
  (> 0 = up); agreement = share of days on which s_D equals the trend sign. Rule: the larger of the two agreements < 80% -> new
  information (books_crypto-H8's return test may be registered in a later PREREG; register status passed); otherwise redundant, both
  hypotheses are dropped (failed). Reported beside (decide nothing): agreement with the trend basket's majority (basket > 0.5 up, < 0.5
  down, ties at 0.5 excluded and counted as disagreement), Spearman rho of log(price / VWAP155) and of s_D with trend_100 and trend_200,
  and the agreement per year and in S1 and S2.
D14.3 (D-D14-4). The counting rule is recorded (register line, status ran): every sigma window of an MVRV-Z threshold rule counts as one
  trial in any future on-chain family (at least 3: expanding, 2-year, 1-year). A reproduction check of the note's computation is
  reported and decides nothing: MVRV-Z = (CapMrktCurUSD - RC) / SD(CapMrktCurUSD) over an expanding window (from 365 rows), 730 rows or
  365 rows, RC = CapMrktCurUSD / CapMVRVCur (Coin Metrics own dates, to 2025-12-08). Tops = the day of the highest PriceUSD in each cycle
  window 2013-01-01..2014-06-30, 2017-01-01..2018-12-31, 2021-01-01..2022-12-31, 2024-01-01..2025-12-08. Per top and window: the days
  with Z >= 7 in [top - 365 days, top + 30 days] (first, last, count). Windows "differ" at a top when their first crossing dates are more
  than 30 days apart or only one of them crosses; "family, not rule" holds when windows differ at >= 2 of the 4 tops.
D14.4 (D-D14-5 .. D-D14-9). Decision clock h in 0..23: the whole daily clock of the frozen V7 is moved to hh:00 UTC by relabelling the
  Bitstamp minutes (index - h hours) and rebuilding every input with the frozen code (reverse_bot_v3.build with tfs=(), Prep, the range
  bid's 1-day windows and its quarterly trip replays, lib_engine's port of the engine): the daily bar, the features, the walk-forward
  model, the value percentile, the band size, the 5-day confirmation, the range-bid windows and the target all run on days that end at
  hh:00; hour 0 is V7ns as the live bot runs it. Coin Metrics rows stay on their UTC dates, so a clock-h decision uses the same on-chain
  rows as the 00:00 decision of the same day (no added look-ahead). Every run is lib_engine.run (guarded) with these inputs, short 0,
  no interest (V7ns, 2.5), start 2014-01-01 (on the shifted clock: real 2014-01-01 hh:00), costs cex0 (0% fees + 2 bp a side, primary)
  and cex25 (0.25% + 2 bp, the declared-fee stress of 2.6, required for (b) because tranching trades more). Minimum order: the entry's
  "real 0.00026 BTC rounding" = lib's hook (ii), max(10 USD, 0.00026 BTC x price) per order, at every capital and in every tranche
  (D-D14-6); at 1,000 USD the 2.6 default (the frozen 10 USD minimum, 'fixed') is reported beside. Common clock: every book is marked at
  each real UTC day's engine close (the last 5-minute bar of the day, 2.2): value = cash + BTC held after every fill up to that bar x its
  close, rebuilt from the run's ledger and checked against the engine's own daily values at its own clock (max relative difference
  printed). Daily returns 2014-01-01..2025-12-08 from these marks (the 2013-12-31 mark = the starting cash; 4,360 returns). CAGR =
  exp(365 mean log(1 + r)) - 1, MaxDD on the marks, CVaR 5%, Sharpe (lib_stats); trades a year and costs paid a year (fees + 2 bp
  slippage, % of mean value) from the ledger; the share of decision days on which the minimum blocked the wanted trade (engine reason 4
  over reasons 0, 2, 3, 4) and the mean |end-of-day exposure - target|. Own-clock CAGR and MaxDD (each run's own daily values, pseudo
  days 2014-01-01..2025-12-07) reported beside.
  (a) per capital 85 USD (primary, 2.5), 250, 1,000 (price rule) and 1,000 'fixed', at cex0 (cex25 beside): per-hour metrics and the
  cross-hour SD (ddof 1) of CAGR and MaxDD over the 24 hours, with min, max, median and hour 0's rank. Register status ran (diagnostic).
  (b) Tranched book (D-D14-7): 4 sub-books, each a full V7ns (core and range bid) on 1/4 of the capital, deciding at hours o, o+6, o+12,
  o+18 (o = 0..5: the 6 distinct tranched schedules), each with its own orders, minimum, fees and spread; the account = the sum of the 4
  marks. Accounts: 1,000 USD (sub-books 250 USD, decides), 250 USD (sub-books 62.5 USD, feasibility report) and 1,000 USD 'fixed'
  (reported). Dispersion = the SD (ddof 1) across the 6 tranched schedules vs the SD across the 24 single-hour books of the same capital
  and rule. Rule (D-D14-8: "dispersion" as (a) defines it, CAGR and MaxDD): SD(CAGR) and SD(MaxDD) of the tranched schedules each
  <= 50% of the single-hour ones AND the median tranched CAGR >= the median single-hour CAGR, at cex0 AND at cex25 (2.6) -> tranching is
  listed for accounts >= 1,000 USD (register passed); otherwise not listed, "timing luck accepted" (failed). The CAGR-only reading of
  "dispersion" is printed beside. Listing is a shadow-default/owner item only (2.12); nothing changes the live core.
Register: D14.1, D14.2, D14.3, D14.4 (a), D14.4 (b): one line each (family deterministic, kind test), 'ran' with n; D14.1, D14.2 and D14.4 (b)
  then passed/failed as above."""
import os, sys, json, time, math, traceback, shutil
sys.dont_write_bytecode = True
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ[_v] = '1'
import warnings, multiprocessing as mp
import numpy as np, pandas as pd
from scipy import stats as sst
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib
import lib_stats as LS
import lib_engine as LE
warnings.filterwarnings('ignore')

BATCH = 'D14'
OUTD = os.path.join(lib.OUT, 'D14')
TMP = os.path.join(lib.SCRATCH, 'd14tmp')
T = lib.T
WEND = lib.S2[1]                                   # 2025-12-08
CUT = T('2025-12-09 00:00')                        # last minute read (inclusive): it closes engine day 2025-12-08
START = T('2014-01-01')
OWN_END = T('2025-12-07')                          # own-clock reference window end (complete pseudo days at every hour)
HALVINGS = [T(x) for x in ('2012-11-28', '2016-07-09', '2020-05-11', '2024-04-20')]
HALV_DAYS = 365
GENESIS = T('2009-01-03')
TREND_L = (10, 20, 50, 100, 200, 400)
COSTS = ('cex0', 'cex25')
HOURS = tuple(range(24))
# single-hour books: name -> (capital, minimum rule); the D14.4 key that registers them
CFGS = {'85p': (85., 'price'), '250p': (250., 'price'), '1000p': (1000., 'price'), '62.5p': (62.5, 'price'), '1000f': (1000., 'fixed'), '250f': (250., 'fixed')}
CFG_KEY = {'85p': 'D14.4a', '250p': 'D14.4a', '1000p': 'D14.4a', '1000f': 'D14.4a', '62.5p': 'D14.4b', '250f': 'D14.4b'}
A_CFGS = ('85p', '250p', '1000p', '1000f')
ACCOUNTS = {'1000': dict(single='1000p', sub='250p', role='decides'), '250': dict(single='250p', sub='62.5p', role='feasibility report'),
            '1000-fixed': dict(single='1000f', sub='250f', role='reported (2.6 default minimum at 1,000 USD)')}
OFFSETS = tuple(range(6))
CYCLES = {'2013': (T('2013-01-01'), T('2014-06-30')), '2017': (T('2017-01-01'), T('2018-12-31')), '2021': (T('2021-01-01'), T('2022-12-31')),
          '2025': (T('2024-01-01'), WEND)}
Z_LEVEL = 7.
NAMES = {'D14.1': 'D14.1 onchain_valuation-H9: redundancy pruning of on-chain metrics',
         'D14.2': 'D14.2 onchain_valuation-H12 (merged books_crypto-H8): is the VWAP155 proxy new information',
         'D14.3': 'D14.3 onchain_valuation-H15V: MVRV-Z thresholds are a family (counting rule)',
         'D14.4a': 'D14.4 (a) books_systematic-H9V: timing luck of V7ns across 24 decision hours',
         'D14.4b': 'D14.4 (b) books_systematic-H9V: 4 tranches 6 hours apart at 1,000 USD (250 USD feasibility)'}
WINDOWS = {'D14.1': (T('2009-01-03'), WEND), 'D14.2': (T('2013-07-01'), WEND), 'D14.3': (T('2010-07-18'), WEND), 'D14.4a': (T('2011-08-18'), WEND),
           'D14.4b': (T('2011-08-18'), WEND)}
LOGF = None
_G = {}                                            # inherited by the forked workers: minutes, Coin Metrics path

def log(*a):
    s = time.strftime('%H:%M:%S') + ' ' + ' '.join(str(x) for x in a)
    print(s, flush=True)
    if LOGF:
        with open(LOGF, 'a') as f: f.write(s + '\n')

def r6(x):
    try:
        x = float(x); return None if not math.isfinite(x) else round(x, 6)
    except Exception: return None

def jsonable(x):
    if isinstance(x, dict): return {str(k): jsonable(v) for k, v in x.items() if not str(k).startswith('_')}
    if isinstance(x, (list, tuple)): return [jsonable(v) for v in x]
    if isinstance(x, (np.floating, float)): return None if not np.isfinite(x) else float(x)
    if isinstance(x, (np.integer,)): return int(x)
    if isinstance(x, (np.bool_,)): return bool(x)
    if isinstance(x, pd.Timestamp): return str(x.date()) if x == x.normalize() else str(x)
    if isinstance(x, (np.ndarray, pd.Series, pd.DataFrame)): return None
    return x

def minute_number(idx):
    """minutes since the epoch of a tz-aware DatetimeIndex (robust to the index's time unit)"""
    return np.asarray((idx - pd.Timestamp(0, tz='UTC')) // pd.Timedelta(minutes=1), dtype=np.int64)

def engine_day(idx):
    """the engine day (2.2) of minutes stamped idx: (D 00:00, D+1 00:00] -> D, as the day of reverse_bot_v3.build"""
    return (minute_number(idx) - 1) // 1440

def daily_index(s):
    s = s.sort_index(); return s.reindex(pd.date_range(s.index.min(), s.index.max(), freq='D'))

# ====================================================================================================================== providers
class Real:
    synthetic = False
    def __init__(self):
        self.cm_path = os.path.join(lib.FROZEN, 'cm_btc.csv')
    def minutes(self):
        m = lib.minutes(None, CUT + pd.Timedelta(days=1)); return m[m.index <= CUT]
    def cm(self):
        c = lib.cm(lag_days=0, path=self.cm_path); return c[c.index <= WEND]

class Synthetic:
    """development only (2.13): Bitstamp minutes with their days permuted from 2012-01-01 (the intraday shape kept, the real path
    destroyed) and a Coin Metrics frame whose price, MVRV and issuance value follow the synthetic path; prints only synthetic numbers"""
    synthetic = True
    def __init__(self, seed=7):
        self.seed = seed; os.makedirs(TMP, exist_ok=True)
        m = lib.minutes(None, CUT + pd.Timedelta(days=1)); m = m[m.index <= CUT]
        self.m = perm_minutes(m, seed)
        cm = lib.cm(lag_days=0); cm = cm[cm.index <= WEND].copy()
        day = engine_day(self.m.index); last = np.r_[day[1:] != day[:-1], True]
        px = pd.Series(self.m.close.values[last], index=pd.to_datetime(day[last] * 86400, unit='s', utc=True))
        rng = np.random.default_rng(seed + 1)
        p = cm.PriceUSD.copy(); p.loc[px.index.intersection(p.index)] = px.reindex(px.index.intersection(p.index)).values
        mv = np.exp(.6 * np.log(p / p.rolling(365, min_periods=30).mean()).fillna(0.) + pd.Series(np.cumsum(rng.standard_normal(len(p)) * .01), index=p.index) * .2 + .3)
        cm['PriceUSD'] = p; cm['CapMVRVCur'] = mv; cm['IssTotUSD'] = cm.IssTotNtv * p; cm['CapMrktCurUSD'] = p * cm.SplyCur
        self.cmf = cm
        out = cm.drop(columns=[c for c in cm.columns if c.endswith('_raw')]).copy(); out.index = out.index.strftime('%Y-%m-%d'); out.index.name = 'time'
        self.cm_path = os.path.join(TMP, f'cm_syn_{seed}.csv'); out.to_csv(self.cm_path)
    def minutes(self): return self.m
    def cm(self): return self.cmf

def perm_minutes(m, seed, d0=T('2012-01-01')):
    """day-permuted minutes (development only): each engine day from d0 keeps its minutes relative to the previous day's last close"""
    m = m[['open', 'high', 'low', 'close', 'volume']]
    day = engine_day(m.index); k0 = (d0 - pd.Timestamp(0, tz='UTC')).days
    fx = day < k0; fixed = m[fx]; win = m[~fx]; wd = day[~fx]; em = minute_number(win.index)
    starts = np.r_[0, np.flatnonzero(wd[1:] != wd[:-1]) + 1]; ends = np.r_[starts[1:], len(wd)]; days = wd[starts]
    last_close = win.close.values[ends - 1]; prev = np.r_[fixed.close.values[-1], last_close[:-1]]
    di = np.repeat(np.arange(len(starts)), ends - starts)
    rel = win[['open', 'high', 'low', 'close']].values / prev[di][:, None]; offs = em - days[di] * 1440
    perm = np.random.default_rng(seed).permutation(len(starts)); st, en = starts[perm], ends[perm]
    rows = np.concatenate([np.arange(a, b) for a, b in zip(st, en)]); tgt = np.repeat(np.arange(len(perm)), en - st)
    g = np.log(last_close / prev); lev = fixed.close.values[-1] * np.exp(np.r_[0., np.cumsum(g[perm])[:-1]])
    px = rel[rows] * lev[tgt][:, None]; ts = (days[tgt] * 1440 + offs[rows]) * 60
    w = pd.DataFrame(dict(open=px[:, 0], high=px[:, 1], low=px[:, 2], close=px[:, 3], volume=win.volume.values[rows], flag=np.zeros(len(rows), np.int8)),
                     index=pd.to_datetime(ts, unit='s', utc=True))
    f2 = fixed.copy(); f2['flag'] = np.int8(0)
    return pd.concat([f2, w]).sort_index()

# ====================================================================================================================== V7's daily features
def v7_features(m, cm_path):
    """the first lines of reverse_bot_v3.build on minutes m: daily bars, px (Coin Metrics PriceUSD before the minutes), F = the frozen
    reverse_bot_v2.features and the trend basket, exactly as V7 computes them"""
    M = LE.W7.V.M
    mm = m[['open', 'high', 'low', 'close', 'volume']]; mm = mm[mm.index <= mm.index[-1].floor('5min')]
    d = M.bars(mm, '1D'); d.index = d.index - pd.Timedelta(days=1); idx = d.index
    cm = pd.read_csv(cm_path, parse_dates=['time']).set_index('time'); cm.index = cm.index.tz_localize('UTC')
    pre = cm.PriceUSD.dropna(); pre = pre[pre.index < idx[0]]; px = pd.concat([pre, d.close])
    F = M.features(px, pd.concat([pd.Series(np.nan, index=pre.index), d.volume]), cm)
    basket = M.trend_basket(px)
    return px, F, basket, d

# ====================================================================================================================== D14.1
def spear(x, y):
    k = np.isfinite(x) & np.isfinite(y); n = int(k.sum())
    if n < 30: return dict(rho=None, n=n)
    r = sst.spearmanr(x[k], y[k]).correlation; return dict(rho=r6(r), n=n)

def outside_halving(idx):
    out = np.ones(len(idx), bool)
    for h in HALVINGS: out &= ~((idx >= h) & (idx < h + pd.Timedelta(days=HALV_DAYS)))
    return out

def rho_block(x, y, idx):
    """rho on the primary span and the full span, outside halving windows and on all days"""
    x = np.asarray(x, float); y = np.asarray(y, float); oh = outside_halving(idx); prim = (idx >= START) & (idx <= WEND); full = idx <= WEND
    return dict(primary_outside=spear(np.where(prim & oh, x, np.nan), y), primary_all=spear(np.where(prim, x, np.nan), y),
                full_outside=spear(np.where(full & oh, x, np.nan), y), full_all=spear(np.where(full, x, np.nan), y))

def run_D141(cm, F, basket):
    c = cm[['PriceUSD', 'IssTotUSD', 'IssTotNtv', 'SplyCur', 'CapMVRVCur', 'FeeTotNtv']].astype(float)
    c = c.reindex(pd.date_range(c.index.min(), WEND, freq='D', tz='UTC'))
    P = c.PriceUSD.where(c.PriceUSD > 0); iss_usd = c.IssTotUSD.where(c.IssTotUSD > 0); sma = lambda s, w: s.rolling(w, min_periods=w).mean()
    puell = iss_usd / sma(iss_usd, 365); rev = iss_usd + c.FeeTotNtv * P; puell_rev = rev / sma(rev, 365); may365 = P / sma(P, 365)
    s2f = c.SplyCur / (365. * sma(c.IssTotNtv, 365)); tdays = pd.Series((c.index - GENESIS).days.astype(float), index=c.index)
    mvrv = c.CapMVRVCur.where(c.CapMVRVCur > 0); nupl = 1. - 1. / mvrv
    out = dict(pairs={}, decisions={}); idx = c.index
    out['pairs']['puell_vs_price_sma365'] = rho_block(np.log(puell), np.log(may365), idx)
    out['pairs']['puell_revenue_vs_price_sma365 (reported)'] = rho_block(np.log(puell_rev), np.log(may365), idx)
    out['pairs']['s2f_vs_time'] = rho_block(s2f, tdays, idx)
    out['pairs']['nupl_vs_mvrv'] = rho_block(nupl, mvrv, idx)
    # valuation momentum on V7's own rows
    Fi = F[F.index <= WEND]; lm = Fi['mvrv']; mv = np.exp(lm)
    vm = {'VM1 (log MVRV - SMA365)': lm - sma(lm, 365), 'VM2 (log SMA30/SMA365 of MVRV)': np.log(sma(mv, 30) / sma(mv, 365))}
    feats = {f'trend_{L}': Fi[f'trend_{L}'] for L in TREND_L}; feats['trend_basket'] = basket.reindex(Fi.index)
    for vn, v in vm.items():
        rows = {fn: rho_block(v.values, f.values, Fi.index) for fn, f in feats.items()}
        rows['mvrv_30 (V7 on-chain momentum, reported)'] = rho_block(v.values, Fi['mvrv_30'].values, Fi.index)
        best = max(((fn, abs(r['primary_outside']['rho'])) for fn, r in rows.items() if not fn.startswith('mvrv_30') and r['primary_outside']['rho'] is not None), key=lambda t: t[1], default=(None, None))
        out['pairs'][vn] = dict(features=rows, max_abs_rho=r6(best[1]), max_feature=best[0])
    def dec(name, r):
        a = None if r is None else abs(r)
        return dict(metric=name, abs_rho=r6(a), dropped=bool(a is not None and a >= .9))
    pp = out['pairs']
    out['decisions'] = {
        'Puell (issuance)': dec('Puell (issuance)', pp['puell_vs_price_sma365']['primary_outside']['rho']),
        'valuation momentum VM1': dec('VM1', pp['VM1 (log MVRV - SMA365)']['max_abs_rho']),
        'valuation momentum VM2': dec('VM2', pp['VM2 (log SMA30/SMA365 of MVRV)']['max_abs_rho']),
        'S2F': dec('S2F', pp['s2f_vs_time']['primary_outside']['rho']),
        'NUPL': dec('NUPL', pp['nupl_vs_mvrv']['primary_outside']['rho'])}
    out['dropped'] = [k for k, v in out['decisions'].items() if v['dropped']]
    out['kept'] = [k for k, v in out['decisions'].items() if not v['dropped']]
    out['n'] = int(pp['puell_vs_price_sma365']['primary_outside']['n'])
    out['halving_windows'] = [[str(h.date()), str((h + pd.Timedelta(days=HALV_DAYS - 1)).date())] for h in HALVINGS]
    return out

# ====================================================================================================================== D14.2
def vwap155(m):
    vol = m.volume.values.astype(float); vol = np.where(m['flag'].values == 1, 0., vol) if 'flag' in m.columns else vol
    tp = (m.high.values + m.low.values + m.close.values) / 3.; day = engine_day(m.index)
    g = pd.DataFrame(dict(day=day, dv=tp * vol, v=vol)).groupby('day').sum()
    g.index = pd.to_datetime(g.index.values * 86400, unit='s', utc=True); g = g.reindex(pd.date_range(g.index.min(), g.index.max(), freq='D'), fill_value=0.)
    num = g.dv.rolling(155, min_periods=155).sum(); den = g.v.rolling(155, min_periods=155).sum()
    return (num / den).where(den > 0)

def agree_stats(s, sign):
    k = np.isfinite(s) & np.isfinite(sign); return dict(agreement=r6(float((s[k] == sign[k]).mean())) if k.any() else None, n=int(k.sum()))

def run_D142(m, px, F, basket):
    vw = vwap155(m); c = px.reindex(vw.index)
    df = pd.DataFrame(dict(close=c, vwap=vw, t100=F['trend_100'].reindex(vw.index), t200=F['trend_200'].reindex(vw.index), basket=basket.reindex(vw.index)))
    df = df[(df.index >= START) & (df.index <= WEND)].dropna(subset=['close', 'vwap', 't100', 't200'])
    s = (df.close > df.vwap).astype(float).values; lr = np.log(df.close / df.vwap).values
    up100 = (df.t100 > 0).astype(float).values; up200 = (df.t200 > 0).astype(float).values
    b = df.basket.values; bup = np.where(b > .5, 1., np.where(b < .5, 0., np.nan))
    out = dict(n=int(len(df)), first=df.index[0], last=df.index[-1], share_above=r6(s.mean()))
    out['agree_trend_100'] = agree_stats(s, up100); out['agree_trend_200'] = agree_stats(s, up200)
    out['agree_basket_excl_ties (reported)'] = agree_stats(s, bup)
    kb = np.isfinite(b); out['agree_basket_ties_as_disagree (reported)'] = dict(agreement=r6(float(np.mean(np.where(np.isfinite(bup), s == bup, False)[kb]))), n=int(kb.sum()))
    out['rho'] = {'log(P/VWAP155) vs trend_100': spear(lr, df.t100.values), 'log(P/VWAP155) vs trend_200': spear(lr, df.t200.values),
                  'state vs trend_100': spear(s, df.t100.values), 'state vs trend_200': spear(s, df.t200.values),
                  'log(P/VWAP155) vs trend_basket (reported)': spear(lr, df.basket.values)}
    yrs = {}
    for y in range(2014, 2026):
        k = (df.index.year == y)
        if k.sum() < 30: continue
        yrs[str(y)] = dict(n=int(k.sum()), agree_100=r6((s[k] == up100[k]).mean()), agree_200=r6((s[k] == up200[k]).mean()), share_above=r6(s[k].mean()))
    out['by_year'] = yrs
    for wn, (a, z) in (('S1', lib.S1), ('S2', lib.S2)):
        k = (df.index >= a) & (df.index <= z)
        out[wn] = dict(n=int(k.sum()), agree_100=r6((s[k] == up100[k]).mean()), agree_200=r6((s[k] == up200[k]).mean()))
    a100, a200 = out['agree_trend_100']['agreement'], out['agree_trend_200']['agreement']
    out['max_agreement'] = r6(max(a100, a200)); out['new_information'] = bool(max(a100, a200) < .80)
    out['decision'] = ('new information: books_crypto-H8 return test may be registered in a later PREREG' if out['new_information']
                       else 'redundant: onchain_valuation-H12 and books_crypto-H8 dropped')
    out['_daily'] = pd.DataFrame(dict(close=df.close, vwap155=df.vwap, state=s, trend_100=df.t100, trend_200=df.t200, basket=df.basket), index=df.index)
    return out

# ====================================================================================================================== D14.3
def run_D143(cm):
    c = cm[['CapMrktCurUSD', 'CapMVRVCur', 'PriceUSD']].astype(float); c = c.reindex(pd.date_range(c.index.min(), WEND, freq='D', tz='UTC'))
    MC = c.CapMrktCurUSD.where(c.CapMrktCurUSD > 0); RC = MC / c.CapMVRVCur.where(c.CapMVRVCur > 0); first = MC.first_valid_index(); MCv = MC[MC.index >= first]
    sig = {'expanding': MCv.expanding(min_periods=365).std(), '2y (730 rows)': MCv.rolling(730, min_periods=730).std(), '1y (365 rows)': MCv.rolling(365, min_periods=365).std()}
    Z = {k: ((MC - RC) / v.reindex(MC.index)) for k, v in sig.items()}
    tops = {}
    for cy, (a, b) in CYCLES.items():
        p = c.PriceUSD[(c.index >= a) & (c.index <= b)].dropna(); t = p.idxmax(); w0, w1 = t - pd.Timedelta(days=365), min(t + pd.Timedelta(days=30), WEND)
        row = dict(top=t, top_price=r6(p.max()), window=[w0, w1], sigma={})
        for k, z in Z.items():
            zz = z[(z.index >= w0) & (z.index <= w1)]; hit = zz[zz >= Z_LEVEL]
            row['sigma'][k] = dict(first=hit.index[0] if len(hit) else None, last=hit.index[-1] if len(hit) else None, days=int(len(hit)), max_z=r6(zz.max()))
        fs = [v['first'] for v in row['sigma'].values()]; differ = False
        for i in range(len(fs)):
            for j in range(i + 1, len(fs)):
                if (fs[i] is None) != (fs[j] is None): differ = True
                elif fs[i] is not None and abs((fs[i] - fs[j]).days) > 30: differ = True
        row['windows_differ'] = differ; tops[cy] = row
    nd = sum(v['windows_differ'] for v in tops.values())
    return dict(tops=tops, tops_with_differing_windows=int(nd), family_not_rule=bool(nd >= 2), sigma_windows=list(Z), trials_per_mvrvz_rule=len(Z),
                counting_rule='every sigma window of an MVRV-Z threshold rule counts as a separate trial in any future on-chain family (at least 3: expanding, 2-year, 1-year)',
                note_result='onchain_valuation.md (H15V): expanding sigma reaches 7 before the 2013, 2017 (2017-12-06..12-19) and 2021 tops (2021-02-19..02-21) and not in 2025; 2-year and 1-year windows reach 7 only in 2013; criterion met',
                n=int(Z['expanding'].notna().sum()))

# ====================================================================================================================== D14.4: one hour's books
def build_hour(h, m, cm_path):
    """the frozen V7 inputs on the clock that ends each day at hh:00 UTC (minutes relabelled by -h hours)"""
    W7 = LE.W7; V = W7.V; M = V.M
    mh = m[['open', 'high', 'low', 'close', 'volume']].set_axis(m.index - pd.Timedelta(hours=h))
    L0 = M.load
    try:
        M.load = lambda a: mh
        I = V.build(None, None, cm_path, None, tfs=())
    finally:
        M.load = L0
    P = W7.Z.Prep(I); trips = {ex: W7.Y6.replay(P, ex) for ex in COSTS}
    return dict(I=I, P=P, trips=trips)

def mark_grid():
    days = pd.date_range(START - pd.Timedelta(days=1), WEND, freq='D', tz='UTC'); return days, days + pd.Timedelta(days=1)

def book(inp, h, ex, cap, rule, key, real_lab, real_C, labels):
    """one V7ns run on the clock-h inputs; marks at each real day's engine close rebuilt from the ledger, checked against the engine"""
    r = LE.run(ex, capital=cap, start='2014-01-01', inp=inp, key=key, short=0., no_rf=True, min_rule=rule)
    L = r['L']; D = r['days']; fee = LE.EX[ex]; taker = fee['ft'] + fee['slip']; fm = fee['fm']
    if (L.track == 'SHORT').any(): raise RuntimeError('short trades in a V7ns run')
    core = (L.track == 'CORE').values; bid = (L.track == 'BID').values; buy = (L.side == 'BUY').values; usd = L.usd.values.astype(float)
    dcash = np.where(buy & core, -usd * (1 + taker), np.where(buy & bid, -usd * (1 + fm), usd * (1 - taker)))
    dbtc = np.where(buy, 1., -1.) * L.btc.values.astype(float); cost = np.where(buy & bid, usd * fm, usd * taker)
    tr = minute_number(pd.DatetimeIndex(L.time) + pd.Timedelta(hours=h)) if len(L) else np.zeros(0, np.int64)
    o = np.argsort(tr, kind='stable'); tr = tr[o]; ccash = cap + np.cumsum(dcash[o]); cbtc = np.cumsum(dbtc[o]); tv = tr
    if not len(tr): tv = np.array([-1], np.int64); ccash = np.array([cap]); cbtc = np.array([0.])     # no fill at all: cash only
    def value_at(lab_min, px):
        j = np.searchsorted(tv, lab_min, side='right') - 1
        return np.where(j >= 0, ccash[np.maximum(j, 0)], cap) + np.where(j >= 0, cbtc[np.maximum(j, 0)], 0.) * px
    lab_min = minute_number(labels); jb = np.searchsorted(real_lab, lab_min, side='right') - 1
    marks = value_at(lab_min, real_C[jb])
    # check: the engine's own daily values (last bar of each own day)
    I = inp['I']; b = inp['P'].b; dayv = np.asarray(I['day']); lastbar = pd.Series(np.arange(len(dayv))).groupby(dayv).max()
    pos = I['idx'].get_indexer(D.index); lb = lastbar.reindex(pos).values
    ok = np.isfinite(lb); lb = lb[ok].astype(int)
    rec = value_at(minute_number(b.index[lb] + pd.Timedelta(hours=h)), b.close.values[lb]); eng = D.value.values[ok]
    recon = float(np.max(np.abs(rec / eng - 1))) if len(eng) else None
    # own-clock values, trades, costs, minimum blocks, tracking
    own = D.value[(D.index >= START - pd.Timedelta(days=1)) & (D.index <= OWN_END)]
    w = (tr >= minute_number(pd.DatetimeIndex([START]))[0]) & (tr <= minute_number(pd.DatetimeIndex([CUT]))[0]); cs = core[o]; bs = bid[o]; bu = buy[o]
    Dw = D[(D.index >= START) & (D.index <= OWN_END)]; rs = Dw.reason.values
    wanted = np.isin(rs, (0, 2, 3, 4)); tgt = Dw.target.values; ex_ = Dw.exposure.values; kt = np.isfinite(tgt) & np.isfinite(ex_)
    return dict(marks=marks, own=own.values, own_first=str(own.index[0].date()), recon=recon,
                trades=dict(core=int((w & cs).sum()), bid_buy=int((w & bs & bu).sum()), bid_sell=int((w & bs & ~bu).sum())),
                cost_usd=float(cost[o][w].sum()), traded_usd=float(usd[o][w].sum()),
                min_blocked_share=r6(float((rs == 4).sum() / wanted.sum())) if wanted.sum() else None, min_blocked_days=int((rs == 4).sum()),
                wanted_days=int(wanted.sum()), track_err=r6(float(np.mean(np.abs(ex_[kt] - tgt[kt])))) if kt.any() else None)

def hour_worker(args):
    h, keys = args
    t0 = time.time(); m = _G['m']
    inp = build_hour(h, m, _G['cm_path']); tb = time.time() - t0
    b5 = _G['b5']; real_lab = b5['lab']; real_C = b5['C']; days, labels = mark_grid()
    res = {}
    for cfg, (cap, rule) in CFGS.items():
        for ex in COSTS:
            res[(cfg, ex)] = book(inp, h, ex, cap, rule, keys[CFG_KEY[cfg]], real_lab, real_C, labels)
    return h, res, dict(build_s=round(tb, 1), total_s=round(time.time() - t0, 1), e0_days=int(inp['I']['E0'].notna().sum()))

def real_bars(m):
    """the real 5-minute bars' labels (minutes) and closes, as the engine's bars (reverse_bot_v2.bars, right-closed, right-labelled)"""
    M = LE.W7.V.M; mm = m[['open', 'high', 'low', 'close', 'volume']]; mm = mm[mm.index <= mm.index[-1].floor('5min')]
    b = M.bars(mm, '5min'); return dict(lab=minute_number(b.index), C=b.close.values.astype(float))

# ====================================================================================================================== D14.4: assemble
def metrics_of(v):
    v = np.asarray(v, float); r = v[1:] / v[:-1] - 1; mt = LS.metrics(r)
    return dict(cagr=r6(mt['cagr']), maxdd=r6(mt['maxdd']), cvar5=r6(mt['cvar5']), sharpe=r6(mt['sharpe']), vol=r6(mt['vol']), final=r6(v[-1]), n=int(len(r)))

def window_cagr(v, days, a, b):
    s = pd.Series(np.asarray(v, float), index=days); x = s[(s.index >= a - pd.Timedelta(days=1)) & (s.index <= b)].values
    r = x[1:] / x[:-1] - 1; return r6(LS.cagr(r) * 100)

def disp(vals):
    x = np.asarray([v for v in vals if v is not None], float)
    return dict(sd=r6(np.std(x, ddof=1)), mean=r6(x.mean()), median=r6(np.median(x)), min=r6(x.min()), max=r6(x.max()), range=r6(x.max() - x.min()), n=int(len(x)))

def years_of(n): return n / 365.

def assemble_D144(H, days):
    """H[(h, cfg, ex)] = the book dict of one hour; returns (a) and (b)"""
    hours = sorted({k[0] for k in H}); out = dict(hours=hours, a={}, b={}, checks={})
    rec = [H[k]['recon'] for k in H if H[k]['recon'] is not None]; out['checks']['max_recon_rel_diff'] = float(max(rec)) if rec else None
    for ex in COSTS:
        out['a'][ex] = {}
        for cfg in CFGS:
            cap = CFGS[cfg][0]; rows = {}
            for h in hours:
                bk = H[(h, cfg, ex)]; v = bk['marks']; mt = metrics_of(v); yrs = years_of(mt['n'])
                own = np.r_[bk['own']]; om = metrics_of(own)
                rows[h] = dict(mt, trades_yr=r6(sum(bk['trades'].values()) / yrs), core_trades_yr=r6(bk['trades']['core'] / yrs),
                               cost_pct_yr=r6(bk['cost_usd'] / float(np.mean(v[1:])) / yrs * 100), turnover_yr=r6(bk['traded_usd'] / float(np.mean(v[1:])) / yrs),
                               min_blocked_share=bk['min_blocked_share'], track_err=bk['track_err'], own_cagr=om['cagr'], own_maxdd=om['maxdd'],
                               cagr_S1=window_cagr(v, days, *lib.S1), cagr_S2=window_cagr(v, days, lib.S2[0], WEND))
            cg = [rows[h]['cagr'] for h in hours]; dd = [rows[h]['maxdd'] for h in hours]
            rank0 = int(1 + sum(c > rows[0]['cagr'] for c in cg)) if 0 in rows else None
            out['a'][ex][cfg] = dict(capital=cap, rule=CFGS[cfg][1], hours=rows, cagr=disp(cg), maxdd=disp(dd), cvar5=disp([rows[h]['cvar5'] for h in hours]),
                                     sharpe=disp([rows[h]['sharpe'] for h in hours]), own_cagr=disp([rows[h]['own_cagr'] for h in hours]),
                                     own_maxdd=disp([rows[h]['own_maxdd'] for h in hours]), cagr_S1=disp([rows[h]['cagr_S1'] for h in hours]),
                                     cagr_S2=disp([rows[h]['cagr_S2'] for h in hours]), hour0_cagr_rank=rank0,
                                     best_hour=int(hours[int(np.argmax(cg))]), worst_hour=int(hours[int(np.argmin(cg))]))
    # (b) tranched books
    for ex in COSTS:
        out['b'][ex] = {}
        for acc, spec in ACCOUNTS.items():
            sub = spec['sub']; single = out['a'][ex][spec['single']]; rows = {}
            for o_ in OFFSETS:
                hs = [o_ + 6 * k for k in range(4)]
                if not all((h, sub, ex) in H for h in hs): continue
                v = sum(H[(h, sub, ex)]['marks'] for h in hs); mt = metrics_of(v); yrs = years_of(mt['n'])
                tr = sum(sum(H[(h, sub, ex)]['trades'].values()) for h in hs); cost = sum(H[(h, sub, ex)]['cost_usd'] for h in hs)
                blk = sum(H[(h, sub, ex)]['min_blocked_days'] for h in hs); wnt = sum(H[(h, sub, ex)]['wanted_days'] for h in hs)
                rows[o_] = dict(mt, hours=hs, trades_yr=r6(tr / yrs), cost_pct_yr=r6(cost / float(np.mean(v[1:])) / yrs * 100),
                                min_blocked_share=r6(blk / wnt) if wnt else None, track_err_mean=r6(np.mean([H[(h, sub, ex)]['track_err'] for h in hs])),
                                cagr_S1=window_cagr(v, days, *lib.S1), cagr_S2=window_cagr(v, days, lib.S2[0], WEND))
            if len(rows) < 2: out['b'][ex][acc] = dict(error='fewer than 2 tranched schedules'); continue
            cg = disp([r['cagr'] for r in rows.values()]); dd = disp([r['maxdd'] for r in rows.values()])
            sc, sd_ = single['cagr'], single['maxdd']
            ratio_c = cg['sd'] / sc['sd'] if sc['sd'] else None; ratio_d = dd['sd'] / sd_['sd'] if sd_['sd'] else None
            med_ok = cg['median'] >= sc['median']
            met = bool(ratio_c is not None and ratio_d is not None and ratio_c <= .5 and ratio_d <= .5 and med_ok)
            met_c = bool(ratio_c is not None and ratio_c <= .5 and med_ok)
            st_tr = np.median([single['hours'][h]['trades_yr'] for h in single['hours']])
            out['b'][ex][acc] = dict(role=spec['role'], sub_capital=CFGS[sub][0], schedules=rows, cagr=cg, maxdd=dd, cvar5=disp([r['cvar5'] for r in rows.values()]),
                                     single_cagr=sc, single_maxdd=sd_, sd_ratio_cagr=r6(ratio_c), sd_ratio_maxdd=r6(ratio_d), median_cagr_gap=r6(cg['median'] - sc['median']),
                                     median_not_lower=bool(med_ok), rule_met=met, rule_met_cagr_only_reading=met_c,
                                     trades_yr_median=r6(np.median([r['trades_yr'] for r in rows.values()])), single_trades_yr_median=r6(st_tr),
                                     cost_pct_yr_median=r6(np.median([r['cost_pct_yr'] for r in rows.values()])),
                                     single_cost_pct_yr_median=r6(np.median([single['hours'][h]['cost_pct_yr'] for h in single['hours']])))
    acc = '1000'; okx = [out['b'][ex].get(acc, {}).get('rule_met') for ex in COSTS]; okc = [out['b'][ex].get(acc, {}).get('rule_met_cagr_only_reading') for ex in COSTS]
    out['b']['listed'] = bool(all(x is True for x in okx)); out['b']['listed_cagr_only_reading'] = bool(all(x is True for x in okc))
    out['b']['decision'] = 'tranching listed for accounts >= 1,000 USD (shadow default and owner item, 2.12)' if out['b']['listed'] else 'not listed: timing luck accepted'
    return out

def bench_check(H, days):
    """hour 0 at the cut reproduces lib's L.5 V7ns benchmark series (85 and 250 USD price rule, 1,000 USD the frozen 10 USD minimum)"""
    out = {}
    for cfg, cap in (('85p', 85.), ('250p', 250.), ('1000f', 1000.)):
        for ex in COSTS:
            if (0, cfg, ex) not in H: continue
            bv = LE.bench('V7ns', cap, ex)['days'].value; bv = bv.reindex(days)
            mk = H[(0, cfg, ex)]['marks']; k = np.isfinite(bv.values)
            out[f'{cfg}|{ex}'] = dict(max_rel_diff=r6(float(np.max(np.abs(mk[k] / bv.values[k] - 1)))), n=int(k.sum()))
    out['ok'] = bool(out) and all(v['max_rel_diff'] is not None and v['max_rel_diff'] < 1e-8 for k, v in out.items() if k != 'ok')
    return out

# ====================================================================================================================== register, run, write
def code_files():
    fs = [os.path.abspath(__file__)] + [os.path.join(HERE, f) for f in ('lib.py', 'lib_engine.py', 'lib_stats.py')]
    fs += [os.path.join(lib.SNAP, m + '.py') for m in ('histstore', 'trials')] + [os.path.join(lib.FROZEN, f'reverse_bot_v{i}.py') for i in range(2, 8)]
    return fs

CONFIG = {
    'D14.1': dict(data='frozen/cm_btc.csv own dates, contiguous daily', span=['2014-01-01', '2025-12-08'], halving_windows='365 days from each halving',
                  pairs=['log Puell(issuance) vs log P/SMA365', 'VM1, VM2 vs V7 trend_10..400 + basket (max |rho|)', 'S2F vs time', 'NUPL vs MVRV'],
                  rule='|rho| >= 0.9 outside halving windows -> dropped'),
    'D14.2': dict(vwap='155 engine days, typical price, BTC volume, flag-1 excluded', state='engine close > VWAP155', trend='sign of F trend_100 and trend_200',
                  span=['2014-01-01', '2025-12-08'], rule='max agreement < 0.80 -> new information'),
    'D14.3': dict(rule='every sigma window of an MVRV-Z threshold rule = one trial', reproduction='Z >= 7 within [top-365, top+30], windows expanding/730/365',
                  tops='max PriceUSD per cycle window'),
    'D14.4a': dict(hours=list(HOURS), costs=list(COSTS), capitals={k: CFGS[k] for k in A_CFGS}, start='2014-01-01', marks='real UTC engine close',
                   minimum='hook (ii) price rule; 1000 fixed reported', stat='cross-hour SD (ddof 1) of CAGR and MaxDD'),
    'D14.4b': dict(tranches=4, spacing_h=6, schedules=list(OFFSETS), accounts={k: v['sub'] for k, v in ACCOUNTS.items()}, costs=list(COSTS),
                   rule='SD(CAGR) and SD(MaxDD) of the 6 tranched schedules <= 0.5 x those of the 24 single hours and median CAGR not lower, at cex0 and cex25 (1,000 USD)'),
}
ENTRIES = ('D14.1', 'D14.2', 'D14.3', 'D14.4a', 'D14.4b')

def register_all(R):
    keys = {}
    for e in ENTRIES:
        a, b = WINDOWS[e]; keys[e] = R.register('deterministic', NAMES[e] + ' (batch D14)', CONFIG[e], (str(a.date()), str(b.date())), code_files())
    return keys

def compute(P, keys, hours=HOURS, workers=2):
    res = dict(entries={}, errors={}, checks={})
    m = P.minutes(); log('minutes loaded', len(m))
    days, labels = mark_grid()
    # D14.4 first (forked workers before any OpenMP use in this process)
    t1 = time.time(); H = {}; info = {}
    try:
        _G.update(m=m, cm_path=P.cm_path, b5=real_bars(m))
        ctx = mp.get_context('fork')
        with ctx.Pool(workers) as pool:
            for h, rr, inf in pool.imap_unordered(hour_worker, [(h, keys) for h in hours]):
                for (cfg, ex), bk in rr.items(): H[(h, cfg, ex)] = bk
                info[h] = inf; log('hour', h, 'done', inf['total_s'], 's')
        res['checks']['hours'] = info
        A = assemble_D144(H, days)
        if not P.synthetic: res['checks']['bench_hour0'] = bench_check(H, days)
        res['entries']['D14.4a'] = dict(a=A['a'], n=int(len(days) - 1), hours=A['hours'], checks=A['checks'])
        res['entries']['D14.4b'] = dict(b=A['b'], n=int(len(days) - 1))
        res['_H'] = H; log('D14.4 done', round(time.time() - t1, 1), 's')
    except Exception: res['errors']['D14.4'] = traceback.format_exc()[-3000:]; log('D14.4 error')
    finally: _G.pop('m', None)
    cm = P.cm()
    try:
        px, F, basket, d = v7_features(m, P.cm_path); log('V7 features built')
    except Exception: res['errors']['features'] = traceback.format_exc()[-3000:]; px = F = basket = None; log('features error')
    for e, fn in (('D14.1', lambda: run_D141(cm, F, basket)), ('D14.2', lambda: run_D142(m, px, F, basket)), ('D14.3', lambda: run_D143(cm))):
        t1 = time.time()
        try:
            res['entries'][e] = fn(); res['entries'][e]['secs'] = round(time.time() - t1, 1); log(e, 'done')
        except Exception: res['errors'][e] = traceback.format_exc()[-3000:]; log(e, 'error')
    return res

def write_outputs(res, outd, days=None):
    os.makedirs(outd, exist_ok=True); e = res['entries']
    days = mark_grid()[0] if days is None else days
    if 'D14.4a' in e:
        rows = []
        for ex, cf in e['D14.4a']['a'].items():
            for cfg, o in cf.items():
                for h, r in o['hours'].items(): rows.append(dict(cost=ex, book=cfg, capital=o['capital'], rule=o['rule'], hour=h, **{k: v for k, v in r.items() if k != 'n'}))
        pd.DataFrame(rows).to_csv(os.path.join(outd, 'D14_4a_hours.csv'), index=False, float_format='%.6g')
    if 'D14.4b' in e:
        rows = []
        for ex, ac in e['D14.4b']['b'].items():
            if not isinstance(ac, dict): continue
            for acc, o in ac.items():
                if not isinstance(o, dict) or 'schedules' not in o: continue
                for s, r in o['schedules'].items(): rows.append(dict(cost=ex, account=acc, offset=s, **{k: (','.join(map(str, v)) if isinstance(v, list) else v) for k, v in r.items() if k != 'n'}))
        pd.DataFrame(rows).to_csv(os.path.join(outd, 'D14_4b_tranches.csv'), index=False, float_format='%.6g')
    H = res.get('_H')
    if H:
        cols = {f'{cfg}|{ex}|h{h:02d}': bk['marks'] for (h, cfg, ex), bk in sorted(H.items())}
        pd.DataFrame(cols, index=days).to_csv(os.path.join(outd, 'D14_4_marks.csv.gz'), float_format='%.8g')
    if 'D14.2' in e and '_daily' in e['D14.2']: e['D14.2']['_daily'].to_csv(os.path.join(outd, 'D14_2_daily.csv'), float_format='%.8g')
    if 'D14.1' in e:
        rows = []
        for pn, p in e['D14.1']['pairs'].items():
            if 'features' in p:
                for fn, r in p['features'].items(): rows.append(dict(pair=pn, feature=fn, **{f'{k}_rho': v['rho'] for k, v in r.items()}, **{f'{k}_n': v['n'] for k, v in r.items()}))
            else: rows.append(dict(pair=pn, feature='', **{f'{k}_rho': v['rho'] for k, v in p.items()}, **{f'{k}_n': v['n'] for k, v in p.items()}))
        pd.DataFrame(rows).to_csv(os.path.join(outd, 'D14_1_rho.csv'), index=False, float_format='%.6g')
    out = {k: v for k, v in res.items() if not k.startswith('_')}
    out['entries'] = {k: {kk: vv for kk, vv in v.items() if not kk.startswith('_')} for k, v in res['entries'].items()}
    json.dump(jsonable(out), open(os.path.join(outd, 'D14.json'), 'w'), indent=1, default=str)

def statuses(res):
    st = {}; e = res['entries']
    if 'D14.1' in e: st['D14.1'] = 'passed' if e['D14.1']['dropped'] else 'failed'
    if 'D14.2' in e: st['D14.2'] = 'passed' if e['D14.2']['new_information'] else 'failed'
    if 'D14.4b' in e: st['D14.4b'] = 'passed' if e['D14.4b']['b']['listed'] else 'failed'
    return st

NOTES = {'D14.1': 'passed = at least one metric dropped from all future families; failed = none', 'D14.2': 'passed = new information (agreement < 80%); failed = redundant, both dropped',
         'D14.4b': 'passed = tranching listed for accounts >= 1,000 USD; failed = not listed (timing luck accepted)'}
N_OF = {'D14.1': lambda x: x.get('n'), 'D14.2': lambda x: x.get('n'), 'D14.3': lambda x: x.get('n'), 'D14.4a': lambda x: x.get('n'), 'D14.4b': lambda x: x.get('n')}

def main():
    global LOGF
    t0 = time.time(); os.makedirs(OUTD, exist_ok=True); os.makedirs(TMP, exist_ok=True); LOGF = os.path.join(OUTD, 'run_log.txt')
    pre = lib.check_prereg(); lib.check_snapshot(); log('D14 run start; PREREG', pre[:16])
    if os.path.exists(os.path.join(OUTD, 'D14.json')): raise SystemExit('out/D14/D14.json exists: the registered run was already made')
    R = lib.register(); keys = register_all(R); log('registered', len(keys), 'entries (no vault_open: no S3 data is read)')
    res = compute(Real(), keys)
    res.update(batch=BATCH, prereg_sha256=pre, keys=keys, started=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(t0)), secs=round(time.time() - t0, 1))
    for e, k in keys.items():
        x = res['entries'].get(e)
        R.update(k, 'ran', n=N_OF[e](x) if x else None, note='D14 run' if x else 'D14 run: error, see out/D14/D14.json errors')
    st = statuses(res)
    for e, s in st.items(): R.update(keys[e], s, n=N_OF[e](res['entries'][e]), note=NOTES[e])
    res['final_status'] = st; res['prereg_sha256_after'] = lib.check_prereg()
    write_outputs(res, OUTD)
    shutil.rmtree(TMP, ignore_errors=True)
    log('D14 finished', res['secs'], 's; errors:', list(res['errors']))
    return res

def dev(seed=7, hours=(0, 1, 6, 7, 12, 13, 18, 19)):
    """development on synthetic data with a throw-away register (2.13); writes to the scratch folder; prints only synthetic numbers"""
    global LOGF
    with lib.temp_register() as REG:
        keys = register_all(REG); P = Synthetic(seed)
        res = compute(P, keys, hours=hours); st = statuses(res)
        d = os.path.join(lib.SCRATCH, 'd14dev', 'out'); write_outputs(res, d)
        log('dev statuses', st, 'errors', {k: v[-1500:] for k, v in res['errors'].items()})
        log('dev recon max', res['entries'].get('D14.4a', {}).get('checks'))
    shutil.rmtree(TMP, ignore_errors=True)
    return res

def check_inputs():
    """pre-run input check on real data (no outcome): the hour-0 build at the cut reproduces lib's I['E0'] and I['size'] on 2011-08-18..
    2025-12-08; prints only the differences and the build time"""
    m = Real().minutes(); B = LE.inputs()['I']; t0 = time.time(); inp = build_hour(0, m, Real().cm_path); tb = time.time() - t0
    out = {}
    for c in ('E0', 'size'):
        a = inp['I'][c]; b = B[c]; k = a.index.intersection(b.index); k = k[k <= WEND]
        out[c] = dict(max_abs_diff=float((a.reindex(k) - b.reindex(k)).abs().max()), nan_mismatch=int((a.reindex(k).isna() != b.reindex(k).isna()).sum()), n=int(len(k)))
    log('check_inputs', out, 'build+replay s', round(tb, 1))
    return out

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'run': main()
    elif len(sys.argv) > 1 and sys.argv[1] == 'dev': dev()
    elif len(sys.argv) > 1 and sys.argv[1] == 'check': check_inputs()
    else: print('usage: b_D14.py run | dev | check')
