"""research_V0.11 batch D13 (PREREG section 26): diagnostics of data integrity and gates. Deterministic entries, family `deterministic`.

  D13.1 volatility_regimes-H11V  return-volatility asymmetry by calendar year (EGARCH asymmetry term, SHAR RS+ vs RS-, corr(r_t, dlogRV_t+1)),
                                 Bitstamp and Binance, 2014-2025 (2026 reported)
  D13.2 volatility_regimes-H12V  Lee-Mykland jump tests with FDR control on 1- and 5-minute returns, Bitstamp and Binance 2018-2025-12-08,
                                 CEX.IO mid quotes where available; two-venue coincidence; the threshold of the R4 jump sentinel
  D13.3 ml_forecasting-H14V      look-ahead audit of every board and magnitude feature that mixes timeframes: strict as-of joins against the
                                 current ones, skill vs base rate (QLIKE for the HAR), 2016-2025-12-08
  D13.4 onchain_valuation-H14V   the Coin Metrics backfill, outcome-free stage: two-sample KS tests of the 7 core columns, 2018-01..2021-01 vs
                                 2021-03..2026-05, split with AssetCompletionTime

Choices the PREREG text leaves open, fixed here before any registered run (none was made after an outcome was seen; RESULTS_D13.md lists them):
  D13.1  daily return r_t = log close-to-close on the RV5 day grid (the last 5-minute close of the UTC day, i.e. the 00:00 UTC close, the
         robustness variant of 2.2): the engine close is one minute later and would let r_t overlap the next RV day by one minute.
         EGARCH(1,1): ln s2_t = w + a(|z_t-1| - sqrt(2/pi)) + g z_t-1 + b ln s2_t-1, constant mean, Gaussian QMLE per calendar year,
         Bollerslev-Wooldridge sandwich SE. SHAR (Patton-Sheppard 2015, levels): RV_t+1 = c + b+ RS+_t + b- RS-_t + bw RVw_t + bm RVm_t on RV5
         (daily variance), OLS per year, the contrast b+ - b- with fixed-b HAC (Bartlett, b = 0.1, 2.8) and the Kiefer-Vogelsang two-sided 5%
         critical value; Newey-West (lag 10) reported beside it. corr(r_t, log RV5_t+1 - log RV5_t): Pearson, stationary-bootstrap 95% CI
         (pairs resampled jointly, Politis-White block on the product of the standardized series, floor 10, 5,000 draws, seed 20261216 + 1301).
         "Inverted" = g > 0, b+ > b-, corr > 0. A year SHOWS the inverted asymmetry on a venue when at least 2 of the 3 estimators are of the
         inverted sign with a two-sided 5% test (95% CI excluding 0): the note behind the entry asks for a significant sign, and the point sign
         alone would show it in some year by chance. Venue reading: Bitstamp (the bot's data, full 2015-2025) decides; in the years Binance
         covers in full (2018-2025) the same estimators must also have the inverted point sign on Binance (the same-sign venue check of B7.1).
         Years after 2014 = 2015-2025; 2026 (to 2026-12-08, Binance to 2026-11-30) is S3, reported only (one vault_open trial).
  D13.2  returns on a regular grid (closes carried over empty minutes; Bitstamp zero-volume minutes keep their price, 2.1); Lee-Mykland (2008)
         statistic z_i = r_i / sqrt(pi/2 * mean of |r_j||r_j-1| over the K-2 pairs strictly before i), K = ceil(sqrt(252 x returns a day))
         (603 for 1 minute, 270 for 5 minutes, the paper's rule); two-sided normal p-values; Benjamini-Hochberg at q = 5% over every tested
         return of a venue and sampling frequency in its window. Jump day = a UTC day with at least one detection. Two-venue coincidence: a
         detection on the other venue within 5 minutes. R4 sentinel (volatility_regimes-R4): z = |r_5min| / (HAR sigma-hat of the day x
         sqrt(intraday share of the 5-minute slot)), the HAR sigma-hat of 2.5 (har5_cal_bc), the slot shares from Bitstamp's trailing 365
         days; the threshold is the smallest value on the grid 3.00, 3.25, ..., 50.00 at which single-venue alarms (z above it on one venue and
         on no other venue in the same or an adjacent 5-minute bar) fire on at most 1% of days for every venue (Bitstamp and Binance against
         each other 2018-01-01..2025-12-08; CEX.IO against both 2024-09-30..2025-12-08); its two-venue alarm-day rate is printed beside the
         measured joint-jump-day rate, with the grid value that matches that rate best (reference). An alarm threshold is a shadow default
         for the V0.11 design (2.12).
  D13.3  strict = the current join with every input delayed until it was published (never newer than the current join): Bitstamp and
         Binance minutes at the minute's close + 1 minute; a Coin Metrics row at its AssetCompletionTime (rows of the February-2021 backfill:
         the row's date + the 99th percentile of the completion lag of the 2021-03..2026-05 rows, because their first publication is not
         known); Binance funding at its calc_time + 1 minute; a Binance daily metrics file from 00:00 two days after its date (the bot's
         collector fetches it only then); the core's daily target at 00:05 the next day (the daily prep). When an input was not yet
         published, the strict join uses the last published value (as-of). Each source is scored on its own target (hit rate of its call
         vs the base rate; QLIKE for the HAR level forecasts); identical strict and current inputs give identical forecasts (deterministic
         models), so those sources are fitted once. Inventory: every source of engine.consensus_sources and of the decision board
         (board.py), read from app/ as text (never imported: 2.1).
  D13.4  30-day changes = 30-day log changes (as the core's mvrv_30 and tx_30 features); the 7-day net-flow/supply feature = the core's
         ex_flow, ((FlowInExNtv - FlowOutExNtv) / SplyCur) summed over 7 days; both ends of a change lie in the same sample; backfilled =
         rows dated 2018-01-01..2021-01-31 whose AssetCompletionTime is in 2021-02, near-first-published = rows dated 2021-03-01..2026-05-23
         completed within 7 days; scipy's two-sample KS (two-sided). The rule reads the plain KS p (as written); the KS p with the effective
         sample size n/30 (n/7 for the 7-day feature) and the share beyond the earlier sample's 1st/99th percentiles are reference only.
Seeds: 20261216 + 1301..1304 (entry D13.1..D13.4). At most 2 worker threads. No git, no network (no download is needed), nothing under app/,
frozen/, tests/ or state/ is written; app/ files are read as text for the inventory only."""
import os, sys, json, time, math, io, zipfile, shutil, hashlib, glob, traceback
sys.dont_write_bytecode = True
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ[_v] = '2'
import numpy as np, pandas as pd
from numba import njit
from scipy import stats as sst, optimize as sopt
import lib
import lib_stats as LS

BATCH = 'D13'
OUTD = os.path.join(lib.OUT, 'D13')
TMP = os.path.join(lib.SCRATCH, 'd13tmp')
APP = os.path.join(lib.ROOT, 'app')
SEED = {e: lib.seed_of(n) for e, n in (('D13.1', 1301), ('D13.2', 1302), ('D13.3', 1303), ('D13.4', 1304))}
WEND = lib.S2[1]                                      # 2025-12-08, the last day of every pre-S3 window
T = lib.T
NAMES = {'D13.1': 'D13.1 volatility_regimes-H11V: return-volatility asymmetry by year',
         'D13.2': 'D13.2 volatility_regimes-H12V: jump frequency and sign on the bot\'s venues',
         'D13.3': 'D13.3 ml_forecasting-H14V: look-ahead audit of feature alignment',
         'D13.4': 'D13.4 onchain_valuation-H14V: the Coin Metrics backfill (outcome-free stage)'}
WINDOWS = {'D13.1': (T('2014-01-01'), T('2026-12-08')), 'D13.2': (T('2018-01-01'), WEND), 'D13.3': (T('2016-01-01'), WEND),
           'D13.4': (T('2018-01-01'), T('2026-05-23'))}
C_ABS = math.sqrt(2 / math.pi)
EPOCH = pd.Timestamp('1970-01-01', tz='UTC')

def em_of(ts): return int((pd.Timestamp(ts) - EPOCH) // pd.Timedelta(minutes=1))
def day_of(ts): return int((pd.Timestamp(ts) - EPOCH) // pd.Timedelta(days=1))
def ts_of_em(em): return pd.to_datetime(np.asarray(em, np.int64) * 60, unit='s', utc=True)
def r6(x):
    try: return None if x is None or not np.isfinite(x) else round(float(x), 6)
    except Exception: return x

# ====================================================================================================================== data builders
def raw_minutes(venue, d0, d1):
    """em (epoch minute of the minute's open) and close for [d0, d1): 'bitstamp' (Store.m1, with flag), 'binance' (alt_day), 'cex' (mid of
    alt_day cex_bid / cex_ask minute closes, inner join)"""
    a, b = day_of(d0), day_of(d1)
    if venue == 'bitstamp':
        M = lib.store().m1(a, b); return np.asarray(M['em'], np.int64), np.asarray(M['c'], float), np.asarray(M['flag'], np.int8)
    if venue == 'binance':
        A = lib.store().alt('binance', a, b); return np.asarray(A['em'], np.int64), np.asarray(A['c'], float), None
    if venue == 'cex':
        Bq = lib.store().alt('cex_bid', a, b); Aq = lib.store().alt('cex_ask', a, b)
        bi = pd.Series(np.asarray(Bq['c'], float), index=np.asarray(Bq['em'], np.int64)); ai = pd.Series(np.asarray(Aq['c'], float), index=np.asarray(Aq['em'], np.int64))
        bi = bi[~bi.index.duplicated(keep='last')]; ai = ai[~ai.index.duplicated(keep='last')]
        j = pd.concat([bi.rename('b'), ai.rename('a')], axis=1, join='inner').sort_index(); j = j[(j.a > 0) & (j.b > 0) & (j.a >= j.b)]
        return j.index.values.astype(np.int64), ((j.a + j.b) / 2).values, None
    raise ValueError(venue)

def dedup_sorted(em, c, flag=None):
    o = np.argsort(em, kind='stable'); em = em[o]; c = c[o]; flag = None if flag is None else flag[o]
    keep = np.r_[em[1:] != em[:-1], True]; return em[keep], c[keep], (None if flag is None else flag[keep])

def grid(em, c, step, k0, k1):
    """closes on the regular grid of `step` minutes, bins k0..k1 (bin k = minutes [k step, (k+1) step)): the close of the last minute in
    the bin, carried forward over empty bins; has = the bin holds at least one real minute"""
    k = em // step; last = np.r_[k[1:] != k[:-1], True]; kb = k[last]; cb = c[last]
    s = pd.Series(cb, index=kb); s = s[(s.index >= k0 - 100000) & (s.index <= k1)]
    full = np.arange(k0, k1 + 1); cf = s.reindex(np.union1d(s.index.values, full)).ffill().reindex(full).values
    has = np.isin(full, kb); return full, cf, has

def rv5_parts(em, c):
    """per UTC day: RV5 (sum of squared 5-minute log returns, the first from the previous day's last 5-minute close; the lib.rv5_daily
    construction), its positive and negative semivariances, the last 5-minute close and the number of 5-minute bins with a minute"""
    k = em // 5; last = np.r_[k[1:] != k[:-1], True]; kb = k[last]; cb = c[last]
    full = np.arange(kb[0], kb[-1] + 1); cf = pd.Series(cb, index=kb).reindex(full).ffill().values; has = np.isin(full, kb)
    r = np.r_[np.nan, np.diff(np.log(cf))]; day = full * 5 // 1440; r2 = r ** 2
    df = pd.DataFrame(dict(day=day, r2=r2, rp=np.where(r > 0, r2, 0.), rn=np.where(r < 0, r2, 0.), c=cf, has=has))
    g = df.groupby('day').agg(rv5=('r2', lambda v: np.nansum(v)), rsp=('rp', 'sum'), rsn=('rn', 'sum'), c=('c', 'last'), n5=('has', 'sum')).iloc[1:]
    g.index = pd.to_datetime(g.index.values * 86400, unit='s', utc=True); return g

# ====================================================================================================================== D13.1 estimators
@njit(cache=False)
def _eg_ll(x, r, s0):
    mu = x[0]; om = x[1]; al = x[2]; ga = x[3]; be = x[4]; n = len(r); ll = np.empty(n); lv = s0; c = math.sqrt(2. / math.pi)
    for t in range(n):
        if lv > 50.: lv = 50.
        if lv < -50.: lv = -50.
        z = (r[t] - mu) / math.exp(lv / 2.); ll[t] = -0.5 * (math.log(2. * math.pi) + lv + z * z)
        lv = om + al * (abs(z) - c) + ga * z + be * lv
    return ll

EG_BOUNDS = [(-5., 5.), (-5., 5.), (-1., 2.), (-1., 1.), (-.999, .999)]

@njit(cache=False)
def _eg_ll_score(x, r, s0):
    """the log-likelihood terms of _eg_ll and their exact derivatives (n x 5) by the recursion D_t+1 = d lv_t+1 / d theta (fix round,
    D-D13-11): dz_t = -exp(-lv_t/2) e_mu - z_t D_t / 2; dll_t = -D_t / 2 - z_t dz_t; D_t+1 = e_omega + (|z_t| - c) e_alpha + z_t e_gamma
    + lv_t e_beta + (a sign(z_t) + g) dz_t + b D_t; D_0 = 0 (the start log variance is fixed); a step where the guard clips lv has D = 0"""
    mu = x[0]; om = x[1]; al = x[2]; ga = x[3]; be = x[4]; n = len(r); ll = np.empty(n); G = np.zeros((n, 5)); lv = s0; c = math.sqrt(2. / math.pi)
    D = np.zeros(5); dz = np.zeros(5)
    for t in range(n):
        if lv > 50.:
            lv = 50.; D[:] = 0.
        if lv < -50.:
            lv = -50.; D[:] = 0.
        e = math.exp(-lv / 2.); z = (r[t] - mu) * e; ll[t] = -0.5 * (math.log(2. * math.pi) + lv + z * z)
        for i in range(5): dz[i] = -0.5 * z * D[i]
        dz[0] -= e
        for i in range(5): G[t, i] = -0.5 * D[i] - z * dz[i]
        sg = 1. if z > 0 else (-1. if z < 0 else 0.); k = al * sg + ga
        Dn0 = k * dz[0] + be * D[0]; Dn1 = 1. + k * dz[1] + be * D[1]; Dn2 = (abs(z) - c) + k * dz[2] + be * D[2]
        Dn3 = z + k * dz[3] + be * D[3]; Dn4 = lv + k * dz[4] + be * D[4]
        D[0] = Dn0; D[1] = Dn1; D[2] = Dn2; D[3] = Dn3; D[4] = Dn4
        lv = om + al * (abs(z) - c) + ga * z + be * lv
    return ll, G
EG_LO = np.array([b[0] for b in EG_BOUNDS]); EG_HI = np.array([b[1] for b in EG_BOUNDS])
EG_SEED = lib.seed_of(1391)                           # random EGARCH starts (fix round, D-D13-11); separate from the bootstrap stream

@njit(cache=False)
def _eg_filter_check(x, r, s0):
    """the volatility filter's empirical Lyapunov exponent, mean_t log|d lv_t+1 / d lv_t| = mean_t log|b - (a|z_t| + g z_t)/2| along the
    fitted path (the filter is invertible, i.e. forgets its start and is stable in the parameters, when this is < 0; Wintenberger 2013,
    Straumann-Mikosch 2006), and whether the path reached the +-50 numerical guard of _eg_ll"""
    mu = x[0]; om = x[1]; al = x[2]; ga = x[3]; be = x[4]; n = len(r); lv = s0; c = math.sqrt(2. / math.pi); acc = 0.; hit = 0
    for t in range(n):
        if lv > 50.: lv = 50.; hit = 1
        if lv < -50.: lv = -50.; hit = 1
        z = (r[t] - mu) / math.exp(lv / 2.); d = abs(be - .5 * (al * abs(z) + ga * z))
        acc += math.log(d if d > 1e-300 else 1e-300)
        lv = om + al * (abs(z) - c) + ga * z + be * lv
    return acc / n, hit

def _eg_starts(m, sd, s0, rng, n_rand=120):
    """starting vectors: a grid of persistence / size / sign with omega set so that the unconditional log variance is the sample's
    (omega = (1 - b) s0), the four starts of the first run, and n_rand seeded random draws inside the bounds"""
    S = [(m, (1 - be) * s0, al, ga, be) for al in (.05, .1, .2, .35) for ga in (-.15, -.05, 0., .05, .15) for be in (.6, .85, .95, .99)]
    S += [(m, .05 * s0, .1, 0., .95), (m, .1 * s0, .2, .05, .9), (m, .02 * s0, .05, -.05, .98), (m, .3 * s0, .15, 0., .7)]
    for _ in range(n_rand):
        be = rng.uniform(-.3, .995)
        S.append((m + rng.normal(0., .2 * sd), (1 - be) * s0 + rng.normal(0., .3), rng.uniform(-.2, 1.2), rng.uniform(-.4, .4), be))
    return [np.clip(np.array(x, float), EG_LO, EG_HI) for x in S]

def _eg_derivs(x, r, s0):
    """Hessian (5 x 5, central differences of the exact score, h = 1e-6 max(1, |x|), symmetrized) and the exact per-observation scores (n x 5)"""
    x = np.asarray(x, float); k = len(x); h = 1e-6 * np.maximum(1., np.abs(x)); Hm = np.zeros((k, k))
    for i in range(k):
        e = np.zeros(k); e[i] = h[i]
        Hm[:, i] = (_eg_ll_score(x + e, r, s0)[1].sum(0) - _eg_ll_score(x - e, r, s0)[1].sum(0)) / (2 * h[i])
    Hm = (Hm + Hm.T) / 2; G = _eg_ll_score(x, r, s0)[1]
    return Hm, G

EG_NEWTON_TOL = .01     # a regular maximum: the Newton step to the stationary point is <= 0.01 Hessian standard errors in every free parameter

def egarch_fit(r):
    """EGARCH(1,1) with a constant mean, Gaussian QMLE on returns in percent; returns g (asymmetry), its robust SE, z, p (two-sided) and the fit.
    Fix round (D-D13-11). The first run used 4 L-BFGS-B starts with finite-difference gradients and kept the lowest res.fun; in 3 Bitstamp
    years that was not the maximum (one 'fit' was an unmoved start). Now: the exact score (_eg_ll_score) is the gradient; 204 starts (a grid
    of 80, the 4 earlier ones, 120 seeded random ones); an end equal to its own start is rejected. An end is admissible only if the volatility
    filter is invertible along the fitted path (empirical Lyapunov exponent < 0) and never reaches the +-50 guard: the QMLE is defined and
    consistent only on the invertible region (Straumann-Mikosch 2006, Wintenberger 2013), and on synthetic EGARCH years (2.13) the
    likelihood outside it has spurious maxima above every invertible one. The 5 best distinct admissible ends are polished (L-BFGS-B with
    tight tolerances, then safeguarded Newton steps on the exact score, each kept only if the likelihood rises and the filter stays
    invertible); the best polished point is the estimate. It is used only if it is a REGULAR maximum: the Hessian of the free parameters is
    negative definite and the Newton step to the stationary point is at most EG_NEWTON_TOL Hessian standard errors. Otherwise the year's
    EGARCH is 'not estimable' (ok = False; counted as not significant): on synthetic years such points sit near the edge of the invertible
    region (Lyapunov exponent about -0.02..0), where the likelihood is rough and a sandwich SE has no meaning, and the regular maxima below
    them can be remote local maxima; the best regular one among the polished points is reported as a reference only. Reported beside the
    estimate: the starts whose end lies within 0.01 of it, the largest absolute score, the Lyapunov exponent, and the best non-admissible
    end (reference only)."""
    r = np.asarray(r, float) * 100.; r = r[np.isfinite(r)]; n = len(r)
    if n < 100: return dict(ok=False, why='fewer than 100 returns', n=n)
    s0 = math.log(r.var()); m = r.mean()
    def fg(x):
        ll, G = _eg_ll_score(np.asarray(x, float), r, s0); v = -ll.sum()
        return (v, -G.sum(0)) if np.isfinite(v) else (1e12, np.zeros(5))
    f = lambda x: fg(x)[0]
    def inv_ok(x):
        ly, hit = _eg_filter_check(np.asarray(x, float), r, s0); return bool(ly < 0. and hit == 0), float(ly)
    def free_of(x): return [i for i in range(5) if not (abs(x[i] - EG_LO[i]) < 1e-6 or abs(x[i] - EG_HI[i]) < 1e-6)]
    def newton_info(x):
        Hm, G = _eg_derivs(x, r, s0); fr = free_of(x); S = G.sum(0)
        if not fr: return True, np.zeros(5), Hm, G, 0.
        Hf = Hm[np.ix_(fr, fr)]
        try:
            ev = np.linalg.eigvalsh(Hf); nd = bool(np.all(ev < 0))
            if not nd: return False, None, Hm, G, np.inf
            Ai = np.linalg.inv(-Hf); stp = np.zeros(5); stp[fr] = Ai @ S[fr]; seH = np.sqrt(np.diag(Ai))
            return True, stp, Hm, G, float(np.max(np.abs(stp[fr]) / seH))
        except np.linalg.LinAlgError: return False, None, Hm, G, np.inf
    def polish(x):
        try:
            lb = sopt.minimize(fg, x, jac=True, method='L-BFGS-B', bounds=EG_BOUNDS, options=dict(maxiter=10000, ftol=1e-15, gtol=1e-10))
            if np.isfinite(lb.fun) and lb.fun <= f(x) and inv_ok(lb.x)[0]: x = lb.x.copy()
        except Exception: pass
        for _ in range(25):
            nd, stp, _, _, ratio = newton_info(x)
            if not nd or ratio <= 1e-4: break
            t = 1.; moved = False
            while t > 1e-6:
                y = np.clip(x + t * stp, EG_LO, EG_HI)
                if f(y) < f(x) and inv_ok(y)[0]: x = y; moved = True; break
                t /= 2
            if not moved: break
        return x
    rng = np.random.default_rng(EG_SEED); starts = _eg_starts(m, float(r.std()), s0, rng)
    found = []; n_unmoved = 0; non_adm = []
    for x0 in starts:
        try: res = sopt.minimize(fg, x0, jac=True, method='L-BFGS-B', bounds=EG_BOUNDS, options=dict(maxiter=5000))
        except Exception: continue
        if not np.isfinite(res.fun) or res.fun >= 1e12: continue
        if np.max(np.abs(res.x - x0)) < 1e-7: n_unmoved += 1; continue          # unmoved: not an optimum, rejected
        if inv_ok(res.x)[0]: found.append((float(res.fun), res.x.copy(), bool(res.success)))
        else: non_adm.append((float(res.fun), res.x.copy()))
    if not found: return dict(ok=False, why='no start reached an invertible end', n=n, n_starts=len(starts), n_unmoved=n_unmoved, n_admissible=0)
    found.sort(key=lambda q: q[0]); tried = []; pol = []
    for q in found:                                     # the 5 best distinct invertible ends, each polished
        if len(tried) >= 5: break
        if any(np.max(np.abs(q[1] - p0)) < 1e-3 for p0 in tried): continue
        tried.append(q[1]); y = polish(q[1].copy()); nd, _, _, _, ratio = newton_info(y); pol.append((f(y), y, q[2], bool(nd and ratio <= EG_NEWTON_TOL)))
    best = min(pol, key=lambda q: q[0])
    x = best[1].copy(); k = len(x)
    nd, stp, Hm, G, ratio = newton_info(x); regular = bool(nd and ratio <= EG_NEWTON_TOL)
    regs = [q for q in pol if q[3]]; rb = min(regs, key=lambda q: q[0]) if (regs and not regular) else None
    if rb is not None:                                  # reference only: the best regular maximum among the polished ends (not used)
        Hr, Gr = _eg_derivs(rb[1], r, s0)
        try: Hri = np.linalg.inv(-Hr); Vr = Hri @ (Gr.T @ Gr) @ Hri; rb_z = float(rb[1][3] / np.sqrt(Vr[3, 3])) if Vr[3, 3] > 0 else None
        except np.linalg.LinAlgError: rb_z = None
    L0 = float(_eg_ll(x, r, s0).sum())
    try:
        Hi = np.linalg.inv(-Hm); V = Hi @ (G.T @ G) @ Hi; se = float(np.sqrt(V[3, 3])) if V[3, 3] > 0 else np.nan
    except np.linalg.LinAlgError: se = np.nan
    at_bound = [EG_BOUNDS[i] for i in range(k) if abs(x[i] - EG_BOUNDS[i][0]) < 1e-6 or abs(x[i] - EG_BOUNDS[i][1]) < 1e-6]
    zz = x[3] / se if se and np.isfinite(se) and se > 0 else np.nan
    is_start = any(np.max(np.abs(x - x0)) < 1e-7 for x0 in starts)
    fr = free_of(x); score_max = float(np.max(np.abs(G.sum(0)[fr]))) if fr else 0.; ly = inv_ok(x)[1]
    n_reach = int(sum(1 for q in found if q[0] <= best[0] + .01))
    nb = min(non_adm, key=lambda q: q[0], default=None)
    return dict(ok=bool(np.isfinite(zz) and not is_start and regular), why=None if regular else 'not estimable: the best invertible point is not a regular maximum',
                n=n, mu=x[0], omega=x[1], alpha=x[2], gamma=x[3], beta=x[4], se=se, z=zz,
                p=float(2 * sst.norm.sf(abs(zz))) if np.isfinite(zz) else np.nan, ll=L0, converged=bool(best[2]), regular=regular, newton_ratio=ratio,
                at_bound=len(at_bound) > 0, equals_start=bool(is_start), n_starts=len(starts), n_unmoved=n_unmoved, n_admissible=len(found),
                n_reach_best=n_reach, score_max=score_max, lyapunov=ly, n_polished_regular=len(regs),
                ref_regular_ll=(None if rb is None else -rb[0]), ref_regular_gamma=(None if rb is None else float(rb[1][3])), ref_regular_z=(None if rb is None else rb_z),
                nonadmissible_best_ll=(None if nb is None else -nb[0]), nonadmissible_best_gamma=(None if nb is None else float(nb[1][3])),
                nonadmissible_best_beta=(None if nb is None else float(nb[1][4])), nonadmissible_best_lyapunov=(None if nb is None else inv_ok(nb[1])[1]))

def lrv_mat(Vm, M, kind):
    """long-run covariance of the rows of Vm (T x k, mean zero by construction): Bartlett weights 1 - j/M ('fb', fixed-b M = bT) or
    1 - j/(L+1) ('nw', lag L = M)"""
    Tn = len(Vm); S = Vm.T @ Vm / Tn
    for j in range(1, Tn):
        w = (1 - j / M) if kind == 'fb' else (1 - j / (M + 1))
        if w <= 0: break
        G = Vm[j:].T @ Vm[:-j] / Tn; S = S + w * (G + G.T)
    return S

def ols_contrast(y, X, cvec, b=.1, nw_lag=10):
    """OLS of y on X; the contrast c'beta with the fixed-b HAC (Bartlett, M = bT; Kiefer-Vogelsang) and Newey-West (lag 10) SEs"""
    y = np.asarray(y, float); X = np.asarray(X, float); ok = np.isfinite(y) & np.all(np.isfinite(X), 1); y = y[ok]; X = X[ok]; Tn = len(y)
    beta = np.linalg.solve(X.T @ X, X.T @ y); u = y - X @ beta; Vm = X * u[:, None]; Qi = np.linalg.inv(X.T @ X / Tn); c = np.asarray(cvec, float)
    out = dict(n=Tn, beta=[float(v) for v in beta], est=float(c @ beta))
    for kind, M in (('fb', b * Tn), ('nw', nw_lag)):
        Om = lrv_mat(Vm, M, kind); V = Qi @ Om @ Qi / Tn; se = float(np.sqrt(max(c @ V @ c, 1e-300))); out[f'se_{kind}'] = se; out[f't_{kind}'] = out['est'] / se
    out['cv_fb'] = float(LS.kv_cv(b, .975)); out['p_nw'] = float(2 * sst.norm.sf(abs(out['t_nw'])))
    out['cv_fb_one'] = float(LS.kv_cv(b, .95))                       # one-sided 5% (reference reading only, fix round D-D13-3)
    return out

def corr_boot(a, b, rng, B=5000, floor=10):
    a = np.asarray(a, float); b = np.asarray(b, float); ok = np.isfinite(a) & np.isfinite(b); a = a[ok]; b = b[ok]; n = len(a)
    za = (a - a.mean()) / a.std(); zb = (b - b.mean()) / b.std(); blk = max(float(floor), float(LS.politis_white(za * zb)))
    idx = LS.sb_indices(n, B, blk, rng=rng); A = a[idx]; Bm = b[idx]
    A = A - A.mean(1, keepdims=True); Bm = Bm - Bm.mean(1, keepdims=True)
    cs = (A * Bm).sum(1) / np.sqrt((A * A).sum(1) * (Bm * Bm).sum(1))
    est = float(np.corrcoef(a, b)[0, 1])
    return dict(n=n, est=est, lo=float(np.percentile(cs, 2.5)), hi=float(np.percentile(cs, 97.5)), block=blk, B=B,
                lo_one=float(np.percentile(cs, 5.)), hi_one=float(np.percentile(cs, 95.)))   # one-sided 5% bounds (reference only)

def year_asym(day_df, year, rng, start=None, end=None):
    """the three estimators on the days of `year` (origins whose next day is inside the year, 2.3 rule 1)"""
    g = day_df.copy(); a = T(f'{year}-01-01') if start is None else max(T(f'{year}-01-01'), start); e = T(f'{year}-12-31') if end is None else min(T(f'{year}-12-31'), end)
    g['r'] = np.log(g.c).diff(); g.loc[g.index.to_series().diff() != pd.Timedelta(days=1), 'r'] = np.nan
    g['rvw'] = g.rv5.rolling(5).mean(); g['rvm'] = g.rv5.rolling(22).mean()
    g['rv_next'] = g.rv5.shift(-1); g['dlrv_next'] = np.log(g.rv5.shift(-1)) - np.log(g.rv5)
    nxt_ok = g.index.to_series().shift(-1) - g.index.to_series() == pd.Timedelta(days=1); g.loc[~nxt_ok, ['rv_next', 'dlrv_next']] = np.nan
    yr = g[(g.index >= a) & (g.index <= e)]
    ret = yr.r.dropna().values
    out = dict(year=int(year), start=str(a.date()), end=str(e.date()), n_days=int(len(yr)))
    eg = egarch_fit(ret); out['egarch'] = {k: (r6(v) if isinstance(v, float) else v) for k, v in eg.items()}
    sc = 1e4                                                          # variance in squared basis points
    orig = yr[yr.index <= e - pd.Timedelta(days=1)]
    X = np.c_[np.ones(len(orig)), orig.rsp.values * sc, orig.rsn.values * sc, orig.rvw.values * sc, orig.rvm.values * sc]
    sh = ols_contrast(orig.rv_next.values * sc, X, [0, 1, -1, 0, 0]); out['shar'] = {k: (r6(v) if isinstance(v, float) else ([r6(z) for z in v] if isinstance(v, list) else v)) for k, v in sh.items()}
    cb = corr_boot(orig.r.values, orig.dlrv_next.values, rng); out['corr'] = {k: r6(v) if isinstance(v, float) else v for k, v in cb.items()}
    eg_inv = bool(eg.get('ok') and eg['gamma'] > 0 and eg['p'] < .05)
    sh_inv = bool(np.isfinite(sh['t_fb']) and sh['t_fb'] > sh['cv_fb'])
    co_inv = bool(cb['lo'] > 0)
    out['sign'] = dict(egarch=int(np.sign(eg['gamma'])) if eg.get('ok') else 0, shar=int(np.sign(sh['est'])), corr=int(np.sign(cb['est'])))
    out['inverted_sig'] = dict(egarch=eg_inv, shar=sh_inv, corr=co_inv)
    out['leverage_sig'] = dict(egarch=bool(eg.get('ok') and eg['gamma'] < 0 and eg['p'] < .05), shar=bool(np.isfinite(sh['t_fb']) and sh['t_fb'] < -sh['cv_fb']), corr=bool(cb['hi'] < 0))
    out['n_inverted_sig'] = int(eg_inv + sh_inv + co_inv); out['n_inverted_sign'] = int(sum(v > 0 for v in out['sign'].values()))
    out['shows'] = out['n_inverted_sig'] >= 2
    # reference only (not the rule; fix round, D-D13-3): the same reading with one-sided 5% tests in the inverted direction
    out['inverted_sig_one_sided_ref'] = dict(egarch=bool(eg.get('ok') and eg['gamma'] > 0 and sst.norm.sf(eg['z']) < .05),
                                             shar=bool(np.isfinite(sh['t_fb']) and sh['t_fb'] > sh['cv_fb_one']), corr=bool(cb['lo_one'] > 0))
    out['n_inverted_sig_one_sided_ref'] = int(sum(out['inverted_sig_one_sided_ref'].values()))
    return out

# ====================================================================================================================== D13.2 estimators
def lm_stat(r, K):
    """Lee-Mykland z: r_i over sqrt(pi/2 x the mean of |r_j||r_j-1| over the K-2 pairs strictly before i); NaN where not computable"""
    r = np.asarray(r, float); n = len(r); a = np.abs(np.nan_to_num(r)); p = a[1:] * a[:-1]; cs = np.r_[0., np.cumsum(p)]
    z = np.full(n, np.nan); i = np.arange(K - 1, n)
    S = cs[i - 1] - cs[i - K + 1]; v = (math.pi / 2) * S / (K - 2)
    ok = v > 0; z[i[ok]] = r[i[ok]] / np.sqrt(v[ok]); return z

def bh_reject(p, q=.05):
    p = np.asarray(p, float); m = int(np.isfinite(p).sum()); rej = np.zeros(len(p), bool)
    if m == 0: return rej, np.nan
    ps = np.sort(p[np.isfinite(p)]); k = np.flatnonzero(ps <= q * np.arange(1, m + 1) / m)
    if not len(k): return rej, np.nan
    thr = ps[k[-1]]; rej = np.isfinite(p) & (p <= thr); return rej, float(thr)

def coincident(ta, tb, tol=5):
    """for each time in ta (minutes, sorted), whether tb has a time within tol minutes"""
    ta = np.asarray(ta, np.int64); tb = np.sort(np.asarray(tb, np.int64))
    if not len(tb) or not len(ta): return np.zeros(len(ta), bool)
    j = np.searchsorted(tb, ta); lo = np.abs(ta - tb[np.clip(j - 1, 0, len(tb) - 1)]); hi = np.abs(tb[np.clip(j, 0, len(tb) - 1)] - ta)
    return np.minimum(lo, hi) <= tol

def jump_summary(t_min, r, days_obs):
    """per-year table of detected jumps: t_min = end-minute stamps of the jump returns, r = the returns, days_obs = Series of observed days per year"""
    out = {}
    d = pd.DataFrame(dict(t=t_min, r=r)); d['day'] = d.t // 1440; d['year'] = pd.to_datetime(d.day * 86400, unit='s', utc=True).dt.year
    for yr, nd in days_obs.items():
        x = d[d.year == yr]; a = np.abs(x.r.values); neg = x.r.values < 0
        out[int(yr)] = dict(days=int(nd), jump_days=int(x.day.nunique()), share_days=r6(x.day.nunique() / nd if nd else np.nan), jumps=int(len(x)),
                            neg_share_count=r6(neg.mean() if len(x) else np.nan), neg_share_size=r6(a[neg].sum() / a.sum() if len(x) and a.sum() > 0 else np.nan),
                            skew_signed=r6(float(sst.skew(x.r.values)) if len(x) > 2 else np.nan), median_abs_bp=r6(float(np.median(a)) * 1e4 if len(x) else np.nan))
    return out

# ====================================================================================================================== D13.3 ports (read from app/ as text; ported here, never imported)
# --- consensus.py: lean and need_move (the board's grading)
MOVE = .005; MOVE_VOL = .25; GRADE_H = dict(short=24, week=168, long=720); MARGIN = .03
def need_move(group, vol_pct):
    return np.maximum(MOVE, MOVE_VOL * np.asarray(vol_pct, float) / 100. * (GRADE_H[group] / 24.) ** .5)
def lean_exposure(x): x = np.asarray(x, float); return np.where(x >= .5 - 1e-9, 1, np.where(x <= 1e-9, -1, 0))
def lean_prob(p, base): p = np.asarray(p, float); b = np.asarray(base, float); return np.where(p >= b + MARGIN, 1, np.where(p <= b - MARGIN, -1, 0))

def board_grade(lean, ret, mv):
    """consensus.alive's scoring for one source: outcome +1 / -1 / 0 by the needed move; hit = outcome == lean on leaned days; base rate of
    a side = its share among all graded days; skill = mean(hit - base[side])"""
    lean = np.asarray(lean); ret = np.asarray(ret, float); mv = np.asarray(mv, float); g = np.isfinite(ret) & np.isfinite(mv)
    out_ = np.where(ret > mv, 1, np.where(ret < -mv, -1, 0)); base = {1: float((out_[g] == 1).mean()), -1: float((out_[g] == -1).mean())}
    k = g & (lean != 0); hit = (out_[k] == lean[k]).astype(float); bs = np.array([base[int(s)] for s in lean[k]])
    return dict(graded_days=int(g.sum()), leans=int(k.sum()), hit=r6(hit.mean() if len(hit) else np.nan), base=r6(bs.mean() if len(bs) else np.nan),
                skill=r6((hit - bs).mean() if len(hit) else np.nan), base_up=r6(base[1]), base_down=r6(base[-1]))

def call_grade(p, y):
    """hit rate of the call p > 0.5 against the base rate max(mean y, 1 - mean y) of the same rows (magnitude.grade)"""
    p = np.asarray(p, float); y = np.asarray(y, float); k = np.isfinite(p) & np.isfinite(y); p = p[k]; y = y[k]
    if not len(y): return dict(n=0)
    hit = float(((p > .5).astype(float) == y).mean())
    base = float(max(y.mean(), 1 - y.mean())); bb = float(((y.mean() - y) ** 2).mean()); bm = float(((p - y) ** 2).mean())
    return dict(n=int(len(y)), hit=r6(hit), base=r6(base), skill_pts=r6((hit - base) * 100), brier=r6(bm), brier_skill=r6(1 - bm / bb if bb > 0 else np.nan))

def call_grade_ge(p, y):
    """as call_grade with the call p >= 0.5 (gbm28._score and swing use >=; magnitude.grade uses >)"""
    p = np.asarray(p, float); y = np.asarray(y, float); k = np.isfinite(p) & np.isfinite(y); p = p[k]; y = y[k]
    if not len(y): return dict(n=0)
    hit = float(((p >= .5) == (y == 1)).mean()); base = float(max(y.mean(), 1 - y.mean())); bb = float(((y.mean() - y) ** 2).mean()); bm = float(((p - y) ** 2).mean())
    return dict(n=int(len(y)), hit=r6(hit), base=r6(base), skill_pts=r6((hit - base) * 100), brier=r6(bm), brier_skill=r6(1 - bm / bb if bb > 0 else np.nan))

# --- pathmodel.py (the 4-hour engine P9): features, features_rich, onchain_frame, dir_label, fit2 / predict2, hgb
def pm_hourly(m): return m.resample('1h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'volume': 'sum'}).dropna()

def pm_features(h):
    c = h.close; lr = np.log(c).diff(); f = pd.DataFrame(index=h.index)
    for k in (1, 4, 24, 72, 168): f[f'r{k}'] = np.log(c / c.shift(k))
    f['v24'] = lr.rolling(24).std(); f['v168'] = lr.rolling(168).std(); f['vr'] = f.v24 / f.v168
    for k in (24, 168):
        mx = h.high.rolling(k).max(); mn = h.low.rolling(k).min(); f[f'pos{k}'] = (c - mn) / (mx - mn); f[f'ma{k}'] = c / c.rolling(k).mean() - 1
    f['vol'] = np.log((h.volume.rolling(24).mean() + 1e-9) / (h.volume.rolling(168).mean() + 1e-9))
    f = f.shift(1)
    f['hs'] = np.sin(2 * np.pi * h.index.hour / 24); f['hc'] = np.cos(2 * np.pi * h.index.hour / 24)
    f['ws'] = np.sin(2 * np.pi * h.index.dayofweek / 7); f['wc'] = np.cos(2 * np.pi * h.index.dayofweek / 7)
    return f.replace([np.inf, -np.inf], np.nan)

PM_RICH_ON = ('mvrv', 'adr', 'hash')
def pm_onchain_rows(cm):
    """onchain_frame without its +2-day shift: the three features by Coin Metrics row date (each from rows up to that date)"""
    a = cm.AdrActCnt.astype(float); hs = cm.HashRate.astype(float)
    oc = pd.DataFrame(dict(mvrv=cm.CapMVRVCur.astype(float), adr=np.log(a.rolling(7).mean() / a.rolling(30).mean()), hash=np.log(hs.rolling(7).mean() / hs.rolling(30).mean())), index=cm.index)
    return oc.replace([np.inf, -np.inf], np.nan)

def pm_features_rich(h, oc_hourly, ath0=0.):
    import math as _m
    F = pm_features(h); c = h.close; lr = np.log(c).diff()
    F['r336'] = np.log(c / c.shift(336)).shift(1); F['r720'] = np.log(c / c.shift(720)).shift(1)
    F['pk24'] = np.sqrt((np.log(h.high / h.low) ** 2).rolling(24).mean() / (4 * _m.log(2))).shift(1); F['vov'] = F.v24.rolling(168).std() / F.v24.rolling(168).mean()
    F['volz'] = ((h.volume - h.volume.rolling(168).mean()) / h.volume.rolling(168).std()).shift(1)
    mx = h.high.rolling(720).max(); mn = h.low.rolling(720).min(); F['pos720'] = ((c - mn) / (mx - mn)).shift(1); F['hi30'] = (c / mx - 1).shift(1); F['lo30'] = (c / mn - 1).shift(1)
    F['ath'] = (c / np.maximum(c.cummax(), ath0) - 1).shift(1); F['up24'] = (lr > 0).rolling(24).sum().shift(1); F['dom'] = h.index.day
    for k in PM_RICH_ON: F[k] = oc_hourly[k].values
    return F.replace([np.inf, -np.inf], np.nan)

def pm_dir_label(O, C, h):
    n = len(O); y = np.full(n, np.nan); y[:n - h + 1] = (C[h - 1:] > O[:n - h + 1]).astype(float); return y

def pm_hgb():
    from sklearn.ensemble import HistGradientBoostingClassifier
    return HistGradientBoostingClassifier(max_iter=150, learning_rate=.05, max_leaf_nodes=15, l2_regularization=1., min_samples_leaf=200, random_state=0)

def pm_fit2(X, y):
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.impute import SimpleImputer
    keep = ~np.all(np.isnan(X), 0)
    g1 = HistGradientBoostingClassifier(max_iter=150, learning_rate=.05, max_leaf_nodes=15, l2_regularization=1., min_samples_leaf=200, random_state=0).fit(X[:, keep], y)
    g2 = make_pipeline(SimpleImputer(strategy='median'), StandardScaler(), LogisticRegression(C=.1, max_iter=300)).fit(X[:, keep], y)
    return dict(hgb=g1, lr=g2, keep=keep)

def pm_predict2(M2, X): X = X[:, M2['keep']]; return (M2['hgb'].predict_proba(X)[:, 1] + M2['lr'].predict_proba(X)[:, 1]) / 2

# --- gbm28.py / analog2.py
def g28_features(d, extra=None):
    c = d.c; lr = np.log(c).diff(); X = pd.DataFrame(index=d.index)
    for k in (1, 3, 7, 14, 30): X[f'r{k}'] = np.log(c / c.shift(k))
    X['range1'] = d.h / d.l - 1; X['body1'] = d.c / d.o - 1
    X['high_first'] = (d.ih < d.il).astype(float) if 'ih' in d else np.nan
    X['dip_in'] = d.dd_in if 'dd_in' in d else np.nan
    for w in (7, 30):
        hi = d.h.rolling(w).max(); lo = d.l.rolling(w).min(); X[f'pos{w}'] = (c - lo) / (hi - lo).replace(0, np.nan)
    X['vol7'] = lr.rolling(7).std(); X['vol30'] = lr.rolling(30).std(); X['volr'] = X.vol7 / X.vol30
    X['ma50'] = c / c.rolling(50).mean() - 1; X['ma200'] = c / c.rolling(200).mean() - 1; X['wd'] = d.index.weekday.astype(float)
    for k, s in (extra or {}).items():
        s = pd.Series(s).astype(float); s.index = pd.to_datetime(s.index, utc=True).normalize(); s = s[~s.index.duplicated(keep='last')].sort_index()
        X[k] = s.reindex(d.index.normalize(), method='ffill').shift(1).values
    y = (c.shift(-1) > c).astype(float); y[c.shift(-1).isna()] = np.nan
    return X, y

def g28_model():
    from sklearn.ensemble import HistGradientBoostingClassifier as H
    return H(max_depth=3, learning_rate=.05, max_iter=200, l2_regularization=1.0, min_samples_leaf=40, random_state=7)

def a2_knn_p(Xtr, ytr, Xte, k=100):
    from sklearn.neighbors import KNeighborsClassifier as K
    mu = np.nanmean(Xtr, 0); sd = np.nanstd(Xtr, 0); sd[sd == 0] = 1.
    A = np.nan_to_num((Xtr - mu) / sd); B = np.nan_to_num((Xte - mu) / sd)
    m = K(n_neighbors=int(min(k, len(A))), weights='uniform').fit(A, ytr.astype(int))
    pr = m.predict_proba(B); return pr[:, list(m.classes_).index(1)] if 1 in m.classes_ else np.zeros(len(B))

def g28_walk(X, y, kind, end):
    """gbm28.run / analog2.run's walk-forward by year (a year's model from the years before it, at least 3), all out-of-sample rows up to end"""
    X = X[[c for c in X.columns if (kind != 'analog2' or c != 'wd') and X[c].notna().mean() > .5]]; ok = X.notna().sum(axis=1) >= len(X.columns) - 3
    y0 = X.index[0].year + 3; rec = []
    for Y in sorted({t.year for t in X.index}):
        if Y < y0: continue
        tr = (X.index.year < Y) & ok & y.notna() & (X.index <= end); te = (X.index.year == Y) & ok & y.notna() & (X.index <= end)
        if tr.sum() < 500 or te.sum() < 30: continue
        if kind == 'gbm28': p = g28_model().fit(X[tr].values, y[tr].values).predict_proba(X[te].values)[:, 1]
        else: p = a2_knn_p(X[tr].values, y[tr].values, X[te].values, 100)
        rec.append(pd.DataFrame(dict(p=p, b=float(y[tr].mean()), y=y[te].values), index=X.index[te]))
    return pd.concat(rec), list(X.columns)

# --- crowd.py
CR_Z_DAYS = 180; CR_Z_MIN = 90; CR_CUT = 1.
def cr_z(s): return (s - s.rolling(CR_Z_DAYS, min_periods=CR_Z_MIN).mean()) / s.rolling(CR_Z_DAYS, min_periods=CR_Z_MIN).std()

# --- swing.py (the selected setup SEL: long 5% 7 days, logistic regression)
SW_P = dict(fee=.001, slip=.0002, short_fund_day=.0003, train_from='2014-01-01')
def sw_hourly(b5):
    return pd.DataFrame({'o': b5.open.resample('1h', label='right', closed='right').first(), 'h': b5.high.resample('1h', label='right', closed='right').max(),
                         'l': b5.low.resample('1h', label='right', closed='right').min(), 'c': b5.close.resample('1h', label='right', closed='right').last(),
                         'v': b5.volume.resample('1h', label='right', closed='right').sum()}).dropna(subset=['c'])

def sw_features(b5, funding=None, core=None, core_day_shift=None):
    """swing.features; core_day_shift (strict): a Series of extra day offsets per row (0 or 1) applied to the core's day"""
    h = sw_hourly(b5); c = h.c; lc = np.log(c); r1 = lc.diff(); F = pd.DataFrame(index=h.index)
    for k in (1, 4, 12, 24, 96, 168, 720): F[f'r{k}'] = lc - lc.shift(k)
    for k in (24, 168, 720): F[f'vol{k}'] = r1.rolling(k, min_periods=k // 2).std()
    F['vr1'] = F.vol24 / F.vol168; F['vr2'] = F.vol168 / F.vol720
    F['volpct'] = F.vol24.rolling(2160, min_periods=500).rank(pct=True)
    for k in (96, 168, 720):
        lo = h.l.rolling(k, min_periods=k // 2).min(); hi = h.h.rolling(k, min_periods=k // 2).max(); F[f'pos{k}'] = (c - lo) / (hi - lo)
        F[f'dlo{k}'] = np.log(c / lo) / (F.vol24 * np.sqrt(24)); F[f'dhi{k}'] = np.log(hi / c) / (F.vol24 * np.sqrt(24))
    for k in (720, 2160): F[f'dd{k}'] = c / h.h.rolling(k, min_periods=k // 2).max() - 1
    for k in (96, 168): F[f'er{k}'] = (lc - lc.shift(k)).abs() / r1.abs().rolling(k).sum()
    F['z96'] = (lc - lc.rolling(96).mean()) / lc.rolling(96).std()
    lv = np.log(h.v.rolling(24).sum() + 1); F['volz'] = (lv - lv.rolling(720).mean()) / lv.rolling(720).std()
    o24 = c.shift(24); h24 = h.h.rolling(24).max(); l24 = h.l.rolling(24).min(); rg = (h24 - l24).replace(0, np.nan)
    F['uwick'] = (h24 - np.maximum(o24, c)) / rg; F['lwick'] = (np.minimum(o24, c) - l24) / rg; F['body'] = (c - o24) / rg
    r4 = lc - lc.shift(4); s = np.sign(r4).fillna(0).values; st = np.zeros(len(s))
    for i in range(4, len(s)): st[i] = (st[i - 4] + s[i]) if np.sign(st[i - 4]) == s[i] and s[i] != 0 else s[i]
    F['streak'] = st; F['hour'] = h.index.hour; F['dow'] = h.index.dayofweek
    day = h.index.floor('D') - pd.Timedelta(days=1)
    if funding is not None:
        fu = funding.copy(); fu.index = pd.DatetimeIndex(fu.index).normalize(); fu = fu[~fu.index.duplicated(keep='last')]
        F['fund'] = fu.reindex(day).values; F['fund7'] = fu.rolling(7, min_periods=3).mean().reindex(day).values
    if core is not None:
        co = core.copy(); co.index = pd.DatetimeIndex(co.index).normalize(); co = co[~co.index.duplicated(keep='last')]
        cday = day if core_day_shift is None else day - pd.to_timedelta(np.asarray(core_day_shift, int), unit='D')
        F['core'] = co.reindex(cday).values
    F = F[(F.index.hour % 4) == 0]
    return F.replace([np.inf, -np.inf], np.nan)

@njit(cache=False)
def _sw_tb(H, L, C, pos, b, n, side):
    m = len(pos); ret = np.full(m, np.nan); ex = np.full(m, -1); kind = np.zeros(m)
    for k in range(m):
        i = pos[k]
        if i < 0 or i >= len(C) - 1: continue
        e = C[i]; tp = e * (1 + b) if side > 0 else e * (1 - b); sl = e * (1 - b) if side > 0 else e * (1 + b); done = False; last = min(i + n, len(C) - 1)
        for j in range(i + 1, last + 1):
            if side > 0:
                if L[j] <= sl: ret[k] = sl / e - 1; ex[k] = j; kind[k] = -1; done = True; break
                if H[j] >= tp: ret[k] = tp / e - 1; ex[k] = j; kind[k] = 1; done = True; break
            else:
                if H[j] >= sl: ret[k] = (e - sl) / e; ex[k] = j; kind[k] = -1; done = True; break
                if L[j] <= tp: ret[k] = (e - tp) / e; ex[k] = j; kind[k] = 1; done = True; break
        if not done:
            if i + n < len(C):
                j = i + n; ret[k] = (C[j] / e - 1) if side > 0 else (e - C[j]) / e; ex[k] = j
            else: ex[k] = -2
    return ret, ex, kind

def sw_outcomes(b5, times, b, Hd, side):
    pos = b5.index.get_indexer(times); n = int(Hd * 288)
    r, ex, kind = _sw_tb(b5.high.values.astype(float), b5.low.values.astype(float), b5.close.values.astype(float), pos.astype(np.int64), float(b), n, int(side))
    held = np.where(ex >= 0, (ex - pos) / 288., np.nan)
    net = r - 2 * (SW_P['fee'] + SW_P['slip']) - (SW_P['short_fund_day'] * held if side < 0 else 0.)
    ext = pd.DatetimeIndex([b5.index[j] if j >= 0 else pd.NaT for j in ex])
    return pd.DataFrame({'net': net, 'exit': ext, 'kind': kind}, index=times)

def sw_walk_lr(F, O, last_year):
    from sklearn.linear_model import LogisticRegression as LR
    X = F.copy(); y = (O.net > 0).astype(float).where(O.net.notna()); p = pd.Series(np.nan, index=F.index); t0 = T(SW_P['train_from'])
    for Y in range(2017, last_year + 1):
        ys = T(f'{Y}-01-01'); ye = T(f'{Y + 1}-01-01')
        tr = (X.index >= t0) & (O.exit < ys) & y.notna(); te = (X.index >= ys) & (X.index < ye)
        if tr.sum() < 2000 or te.sum() == 0: continue
        cols = [c for c in X.columns if X.loc[tr, c].notna().sum() > 500 and X.loc[tr, c].nunique() > 1]
        Xt = X.loc[tr, cols]; Xs = X.loc[te, cols]; med = Xt.median()
        mu = Xt.fillna(med).mean(); sd = Xt.fillna(med).std().replace(0, 1); f = lambda Z: ((Z.fillna(med) - mu) / sd).clip(-6, 6).values
        m = LR(C=.1, max_iter=1000).fit(f(Xt), y[tr].values); p[te] = m.predict_proba(f(Xs))[:, 1]
    return p, y

# ====================================================================================================================== the entries
def cm_frame():
    d = pd.read_csv(os.path.join(lib.FROZEN, 'cm_btc.csv'), low_memory=False); d['time'] = pd.to_datetime(d['time'], utc=True); d = d.set_index('time').sort_index()
    d['_ct'] = pd.to_datetime(pd.to_numeric(d['AssetCompletionTime'], errors='coerce'), unit='s', utc=True)
    return d

def cm_avail(cm):
    """publication time of every Coin Metrics row: AssetCompletionTime where it is a first publication (completed within 10 days of the
    row's date); otherwise (the February-2021 backfill) the row's date + the 99th percentile of the measured lag of 2021-03-01..2026-05-23"""
    lag = (cm._ct - cm.index.to_series()).dt.total_seconds() / 86400
    near = (cm.index >= T('2021-03-01')) & (cm.index <= T('2026-05-23')) & (lag <= 10)
    # the backfill batch: every row completed before 2021-02-27 00:00 (rows dated up to 2021-02-25, completed together on 2021-02-26);
    # (first rerun fix, D-D13-9: an earlier "completed within 10 days" test counted the batch's last ten rows as late first publications)
    q99 = float(np.nanpercentile(lag[near], 99)); real = (lag <= 10) & (cm._ct >= T('2021-02-27'))
    av = pd.Series(np.where(real, cm._ct, cm.index + pd.to_timedelta(q99, unit='D')), index=cm.index)
    av = pd.to_datetime(av, utc=True)
    return av, dict(q99_lag_days=r6(q99), median_lag_days=r6(float(np.nanmedian(lag[near]))), max_lag_days=r6(float(np.nanmax(lag[near]))),
                    n_first_published=int(real.sum()), n_backfilled=int((~real & cm._ct.notna()).sum()),
                    late_rows=[str(x.date()) for x in cm.index[near & (lag > 2.)]])

def run_D134(key):
    cm = cm_frame(); cols = ['CapMVRVCur', 'AdrActCnt', 'HashRate', 'TxTfrCnt', 'FlowInExNtv', 'FlowOutExNtv', 'SplyCur']
    lag = (cm._ct - cm.index.to_series()).dt.total_seconds() / 86400
    A = (cm.index >= T('2018-01-01')) & (cm.index <= T('2021-01-31')) & (cm._ct >= T('2021-02-01')) & (cm._ct < T('2021-03-01'))
    Bm = (cm.index >= T('2021-03-01')) & (cm.index <= T('2026-05-23')) & (lag <= 7)
    smp = pd.Series(np.where(A, 'backfilled', np.where(Bm, 'first', '')), index=cm.index)
    res = dict(samples=dict(backfilled=dict(rows=int(A.sum()), first=str(cm.index[A][0].date()), last=str(cm.index[A][-1].date())),
                            first=dict(rows=int(Bm.sum()), first=str(cm.index[Bm][0].date()), last=str(cm.index[Bm][-1].date()))),
               completion=dict(backfilled_completion_months=sorted({str(x)[:7] for x in cm._ct[A]}), first_lag_days_max=r6(float(lag[Bm].max())),
                               first_lag_days_median=r6(float(lag[Bm].median()))), tests=[])
    def same(width):
        s = smp.values; ok = np.zeros(len(s), bool)
        for i in range(width, len(s)): ok[i] = s[i] != '' and all(s[i - j] == s[i] for j in range(1, width + 1))
        return ok
    ok30 = same(30); ok7 = same(6)
    def test(name, kind, x, okmask, neff_div):
        a = x[(smp == 'backfilled') & okmask].dropna().values; b = x[(smp == 'first') & okmask].dropna().values
        if len(a) < 20 or len(b) < 20: return dict(name=name, kind=kind, n_backfilled=len(a), n_first=len(b), ks=None, p=None)
        ks = sst.ks_2samp(a, b); ne_a = max(2, int(len(a) / neff_div)); ne_b = max(2, int(len(b) / neff_div)); en = ne_a * ne_b / (ne_a + ne_b)
        p_eff = float(sst.kstwo.sf(ks.statistic, max(1, int(round(en))))) if en >= 1 else None
        q1, q99 = np.percentile(a, [1, 99]); beyond = float(((b < q1) | (b > q99)).mean())
        return dict(name=name, kind=kind, n_backfilled=int(len(a)), n_first=int(len(b)), ks=r6(float(ks.statistic)), p=float(ks.pvalue), p_eff_ref=p_eff,
                    share_beyond_1_99_ref=r6(beyond), median_backfilled=r6(float(np.median(a))), median_first=r6(float(np.median(b))))
    allrows = pd.Series(True, index=cm.index).values
    for c in cols:
        x = pd.to_numeric(cm[c], errors='coerce')
        res['tests'].append(test(c, 'level', x, allrows, 1))
        lx = np.log(x.where(x > 0)); res['tests'].append(test(c, 'change30_log', lx - lx.shift(30), ok30, 30))
    exf = ((pd.to_numeric(cm.FlowInExNtv, errors='coerce') - pd.to_numeric(cm.FlowOutExNtv, errors='coerce')) / pd.to_numeric(cm.SplyCur, errors='coerce')).rolling(7).sum()
    res['tests'].append(test('ex_flow (7-day net flow / supply)', 'feature7', exf, ok7, 7))
    flagged = [t['name'] for t in res['tests'] if t['kind'] in ('change30_log', 'feature7') and t['p'] is not None and t['p'] < .01]
    res['flagged'] = flagged
    res['rule'] = 'a column with KS p < 0.01 on its 30-day changes (or the 7-day net-flow feature) is flagged; B8.1 and any V7ns ex_flow analysis report the 2021-03+ subsample beside the full one'
    return res

def run_D131(key):
    rng = np.random.default_rng(SEED['D13.1']); out = dict(venues={})
    spans = dict(bitstamp=(T('2013-11-01'), T('2026-12-09')), binance=(T('2017-08-17'), T('2026-12-01')))
    check = {}
    for v, (d0, d1) in spans.items():
        em, c, _ = raw_minutes(v, d0, d1); em, c, _ = dedup_sorted(em, c); g = rv5_parts(em, c)
        last_full = lib.LAST_FULL if v == 'bitstamp' else T('2026-11-30')
        g = g[(g.index <= last_full) & (g.rv5 > 0) & (g.c > 0)]
        if v == 'bitstamp':
            ref = lib.rv5_daily(); j = g.index.intersection(ref.index)
            check['rv5_vs_lib_max_rel'] = r6(float((np.abs(g.rv5[j] - ref.rv5[j]) / ref.rv5[j]).max()))
            check['rv5_vs_lib_days'] = int(len(j))
        yrs = range(2014, 2027) if v == 'bitstamp' else range(2017, 2027)
        rows = []
        for Y in yrs:
            st = T('2017-08-18') if (v == 'binance' and Y == 2017) else None
            en = last_full if Y == 2026 else None
            rows.append(year_asym(g, Y, rng, st, en))
        out['venues'][v] = rows
    bs = {r['year']: r for r in out['venues']['bitstamp']}; bn = {r['year']: r for r in out['venues']['binance']}
    years = {}
    for Y in range(2015, 2026):
        b = bs[Y]; est_sig = [k for k, s in b['inverted_sig'].items() if s]
        shows_b = len(est_sig) >= 2; conf = None
        if Y >= 2018 and shows_b:
            conf = sum(1 for k in est_sig if bn[Y]['sign'][k] > 0) >= 2
        years[Y] = dict(bitstamp_sig=est_sig, bitstamp_shows=shows_b, binance_same_sign=conf, shows=bool(shows_b and (conf is None or conf)),
                        binance_shows_alone=bn[Y]['shows'] if Y in bn else None)
    out['years'] = years
    shown = [Y for Y, x in years.items() if x['shows']]
    out['shown_years'] = shown; out['rationale'] = 'present' if shown else 'absent'
    # reference readings (not the rule; fix round, D-D13-3): one-sided 5% tests, and point signs only, each with the same Binance check
    ref = {}
    for lab, fn in (('one_sided_5pct', lambda r: [k for k, s_ in r['inverted_sig_one_sided_ref'].items() if s_]),
                    ('point_sign', lambda r: [k for k, s_ in r['sign'].items() if s_ > 0])):
        yrs_ = []
        for Y in range(2015, 2026):
            ks = fn(bs[Y])
            if len(ks) >= 2 and (Y < 2018 or sum(1 for k in ks if bn[Y]['sign'][k] > 0) >= 2): yrs_.append(Y)
        ref[lab] = dict(shown_years=yrs_, rationale='present' if yrs_ else 'absent')
    out['reference_readings'] = ref
    out['s3_2026'] = dict(bitstamp=dict(n_inverted_sig=bs[2026]['n_inverted_sig'], shows=bs[2026]['shows']), binance=dict(n_inverted_sig=bn[2026]['n_inverted_sig'], shows=bn[2026]['shows']))
    out['checks'] = check
    return out

def run_D132(key_har):
    out = dict(params=dict(K1=603, K5=270, q=.05, window=['2018-01-01', '2025-12-08'], cex_window=['2024-09-30', '2025-12-08'], tol_min=5))
    w0, w1 = T('2018-01-01'), WEND; c0, c1 = T('2024-09-30'), WEND
    load = dict(bitstamp=(T('2016-12-01'), w1 + pd.Timedelta(days=1)), binance=(T('2017-11-01'), w1 + pd.Timedelta(days=1)), cex=(T('2024-09-30'), c1 + pd.Timedelta(days=1)))
    span = dict(bitstamp=(w0, w1), binance=(w0, w1), cex=(T('2024-10-01'), c1))       # CEX: its first day is warm-up for the local window
    J = {}; G5 = {}; data_q = {}
    for v in ('bitstamp', 'binance', 'cex'):
        em, c, fl = raw_minutes(v, *load[v]); em, c, fl = dedup_sorted(em, c, fl)
        a_em, b_em = em_of(span[v][0]), em_of(span[v][1] + pd.Timedelta(days=1)) - 1
        for step, K in ((1, 603), (5, 270)):
            k0 = em[0] // step; k1 = b_em // step
            full, cf, has = grid(em, c, step, k0, k1)
            r = np.r_[np.nan, np.diff(np.log(cf))]; z = lm_stat(r, K)
            tmin = full * step + (step - 1)                              # the minute stamp of the bin's last minute (return end)
            sel = (tmin >= a_em) & (tmin <= b_em) & np.isfinite(z)
            p = np.full(len(z), np.nan); p[sel] = 2 * sst.norm.sf(np.abs(z[sel]))
            rej, thr = bh_reject(p, .05)
            days = pd.Series(tmin[sel] // 1440); obs_days = days[has[sel]].unique()
            yrs = pd.Series(pd.to_datetime(obs_days * 86400, unit='s', utc=True).year).value_counts().sort_index()
            jt = tmin[rej]; jr = r[rej]
            J[(v, step)] = dict(t=jt, r=jr, days=set(np.unique(jt // 1440).tolist()), obs_days=set(obs_days.tolist()))
            rs = r[sel]; hs = has[sel]
            by_year_zero = pd.Series((rs == 0)).groupby(pd.to_datetime(tmin[sel] // 1440 * 86400, unit='s', utc=True).year).mean()
            by_year_gap = pd.Series(~hs).groupby(pd.to_datetime(tmin[sel] // 1440 * 86400, unit='s', utc=True).year).mean()
            out.setdefault('jumps', {})[f'{v}_{step}m'] = dict(tested=int(sel.sum()), bh_threshold_p=thr, detections=int(rej.sum()),
                    by_year=jump_summary(jt, jr, yrs), total=dict(days=int(len(obs_days)), jump_days=int(len(np.unique(jt // 1440))),
                    share_days=r6(len(np.unique(jt // 1440)) / max(1, len(obs_days))), neg_share_count=r6(float((jr < 0).mean()) if len(jr) else np.nan),
                    neg_share_size=r6(float(np.abs(jr[jr < 0]).sum() / np.abs(jr).sum()) if len(jr) else np.nan), skew_signed=r6(float(sst.skew(jr)) if len(jr) > 2 else np.nan)),
                    zero_return_share_by_year={int(k): r6(float(x)) for k, x in by_year_zero.items()}, empty_bin_share_by_year={int(k): r6(float(x)) for k, x in by_year_gap.items()})
            if step == 5: G5[v] = dict(full=full, r=r, has=has)
        if v == 'bitstamp' and fl is not None:
            m = (em >= a_em) & (em <= b_em); data_q['bitstamp_zero_volume_minute_share'] = r6(float((fl[m] == 1).mean()))
    out['data_quality'] = data_q
    # two-venue coincidence within 5 minutes
    co = {}
    pairs = [('bitstamp', 'binance', w0, w1), ('cex', 'bitstamp', T('2024-10-01'), c1), ('cex', 'binance', T('2024-10-01'), c1)]
    for step in (1, 5):
        for a, b, d0, d1 in pairs:
            A = J[(a, step)]; Bj = J[(b, step)]; lo, hi = em_of(d0), em_of(d1 + pd.Timedelta(days=1)) - 1
            ma = (A['t'] >= lo) & (A['t'] <= hi); mb = (Bj['t'] >= lo) & (Bj['t'] <= hi)
            ta = A['t'][ma]; tb = Bj['t'][mb]; ca = coincident(ta, tb, 5); cb = coincident(tb, ta, 5)
            both_days = sorted((A['obs_days'] & Bj['obs_days']) & set(range(day_of(d0), day_of(d1) + 1)))
            jd = set(np.unique(ta[ca] // 1440).tolist()) & set(both_days)
            co[f'{a}_vs_{b}_{step}m'] = dict(window=[str(d0.date()), str(d1.date())], jumps_a=int(len(ta)), jumps_b=int(len(tb)),
                                              share_a_seen_on_b=r6(float(ca.mean()) if len(ca) else np.nan), share_b_seen_on_a=r6(float(cb.mean()) if len(cb) else np.nan),
                                              days_both=len(both_days), joint_jump_days=len(jd), joint_jump_day_rate=r6(len(jd) / max(1, len(both_days))))
    out['coincidence'] = co
    # R4 sentinel
    har = lib.har_benchmark(1, 'rv5', True, key=key_har)
    sig_day = np.sqrt(har.var_bc.dropna()); sig_day.index = sig_day.index + pd.Timedelta(days=1)        # the forecast for day t+1 made at the end of t
    bst = G5['bitstamp']; k_all = bst['full']; day_k = k_all * 5 // 1440; slot = (k_all * 5 % 1440) // 5
    d_first, d_last = day_of(T('2016-12-01')), day_of(w1)
    days = np.arange(d_first, d_last + 1); nd = len(days)
    Rm = np.full((nd, 288), np.nan); sel = (day_k >= d_first) & (day_k <= d_last)
    Rm[day_k[sel] - d_first, slot[sel]] = bst['r'][sel] ** 2
    rvd = np.nansum(Rm, 1); share = Rm / np.where(rvd > 0, rvd, np.nan)[:, None]
    okm = np.isfinite(share); cs = np.vstack([np.zeros(288), np.cumsum(np.where(okm, share, 0.), 0)]); cn = np.vstack([np.zeros(288), np.cumsum(okm, 0)])
    f = np.full((nd, 288), np.nan)
    for i in range(365, nd):
        s = (cs[i] - cs[i - 365]) / np.maximum(cn[i] - cn[i - 365], 1); f[i] = s / s.sum()
    fday = {int(d): f[i] for i, d in enumerate(days)}
    def zmat(v, d0, d1):
        Gv = G5[v]; kk = Gv['full']; dk = kk * 5 // 1440; sl = (kk * 5 % 1440) // 5
        D = np.arange(day_of(d0), day_of(d1) + 1); Z = np.full((len(D), 288), np.nan)
        m = (dk >= D[0]) & (dk <= D[-1]) & Gv['has']
        sd = np.array([sig_day.get(pd.Timestamp(int(d) * 86400, unit='s', tz='UTC'), np.nan) for d in D])
        F_ = np.vstack([fday.get(int(d), np.full(288, np.nan)) for d in D])
        den = sd[:, None] * np.sqrt(F_); Z[dk[m] - D[0], sl[m]] = np.abs(Gv['r'][m])
        return D, Z / den
    grid_th = np.round(np.arange(3., 50.0001, .25), 2)
    def nb_max(Z): # max over the same and adjacent 5-minute bars (flattened day x slot, so it crosses midnight)
        x = Z.ravel(); m = np.fmax(np.fmax(x, np.r_[np.nan, x[:-1]]), np.r_[x[1:], np.nan]); return m.reshape(Z.shape)
    def rates(Zv, others):
        Mo = None; avail = None
        for Zo in others:
            nb = nb_max(Zo); Mo = nb if Mo is None else np.fmax(Mo, nb)
            av = np.isfinite(Zo); avail = av if avail is None else (avail & av)
        a = Zv; single_days = []; two_days = []
        okb = np.isfinite(a) & avail; m = np.where(np.isfinite(Mo), Mo, -np.inf)
        bmin = np.where(np.isfinite(a) & np.isfinite(Mo), np.fmin(a, Mo), -np.inf); bmax_day = np.max(bmin, 1)
        dn = Zv.shape[0]
        for th in grid_th:
            s = okb & (a > th) & (m <= th); single_days.append(float(np.any(s, 1).sum() / dn)); two_days.append(float((bmax_day > th).sum() / dn))
        return np.array(single_days), np.array(two_days)
    Dp, Zb = zmat('bitstamp', w0, w1); _, Zn = zmat('binance', w0, w1)
    s_b, two_bn = rates(Zb, [Zn]); s_n, _ = rates(Zn, [Zb])
    Dc, Zc = zmat('cex', T('2024-10-01'), c1); _, Zb2 = zmat('bitstamp', T('2024-10-01'), c1); _, Zn2 = zmat('binance', T('2024-10-01'), c1)
    s_c, two_c = rates(Zc, [Zb2, Zn2])
    meets = (s_b <= .01) & (s_n <= .01) & (s_c <= .01)
    th_star = float(grid_th[np.argmax(meets)]) if meets.any() else None
    jj = co['bitstamp_vs_binance_5m']['joint_jump_day_rate']
    i_match = int(np.argmin(np.abs(two_bn - jj))) if jj is not None else None
    tab = [dict(theta=float(t), single_bitstamp=r6(s_b[i]), single_binance=r6(s_n[i]), single_cex=r6(s_c[i]), two_venue_bitstamp_binance=r6(two_bn[i]), two_venue_cex=r6(two_c[i]))
           for i, t in enumerate(grid_th) if (t <= 12 and (t * 4) % 2 == 0) or t in (15., 20., 25., 30., 40., 50.) or (th_star is not None and abs(t - th_star) < 1e-9)]
    out['sentinel'] = dict(theta_star=th_star, rule='smallest grid value with single-venue alarm days <= 1% for Bitstamp (vs Binance), Binance (vs Bitstamp) and CEX.IO (vs both)',
                           at_theta_star=None if th_star is None else dict(single_bitstamp=r6(s_b[np.argmax(meets)]), single_binance=r6(s_n[np.argmax(meets)]),
                               single_cex=r6(s_c[np.argmax(meets)]), two_venue_day_rate=r6(two_bn[np.argmax(meets)]), joint_jump_day_rate_5m=jj),
                           theta_match_joint_rate=None if i_match is None else dict(theta=float(grid_th[i_match]), two_venue_day_rate=r6(two_bn[i_match])),
                           days_bitstamp_binance=int(len(Dp)), days_cex=int(len(Dc)), table=tab,
                           sigma_source='har5_cal_bc 1-day (2.5), first forecast for 2018-01-01; slot shares: Bitstamp trailing 365 days')
    return out

# ---------------------------------------------------------------------------------------------------------------------- D13.3
INVENTORY = [
    # src, where, kind / horizon, cross-timeframe inputs, current join (code), strict assessment, recompute
    ('v7 (core target)', 'engine.consensus_sources; frozen reverse_bot_v2.features, v3.build', 'exposure, 30 days',
     'Coin Metrics daily rows into the daily decision', 'a = cm.reindex(px.index).shift(1): day D reads row D-1; traded at D+1 00:05', 'row D-1 completes about D 02:00-06:00 UTC (AssetCompletionTime); late rows violate', 'recomputed'),
    ('comb1 / comb7 / comb30 (combined direction)', 'engine.combined_refresh, app/learner.py, selfcorr.combined', 'prob, 1/7/30 days',
     'Coin Metrics daily rows (learner uses M.features, the core\'s join)', 'same join as the core (row D-1 at the close of D)', 'same as the core', 'not run: the learning layer (learner.py, data/updates, learn/oos.pkl) is outside the batch-L snapshot and its inputs are owner-PC files'),
    ('p9_dir0 (4-hour engine)', 'pathmodel.features, Engine (P9)', 'prob, 4 hours',
     'minutes into hourly bars', 'features(h).shift(1): an hour reads bars that closed before it opens', 'strict by construction (no daily input)', 'recomputed'),
    ('p9_dir0e (4-hour engine, rich model)', 'pathmodel.features_rich, onchain_frame', 'prob, 4 hours',
     'Coin Metrics daily rows into hourly decisions', 'onchain_frame: row D usable from D+2 00:00 (index + 2 days, ffill to hours)', 'row D completes about D+1 03:00; late rows violate', 'recomputed'),
    ('ai, ai_local (AI and local brain)', 'aibrain.AIBrain', 'exposure, 1 day',
     'everything the bot shows (LLM context)', 'not a feature join', 'not assessable', 'not run: no reproducible history (model calls, owner key)'),
    ('brain (continuous brain)', 'brainshadow.features', 'plan, 4 hours', 'hourly bars only', 'f.shift(1)', 'no daily or on-chain input', 'out of scope (no cross-timeframe daily input)'),
    ('planner', 'pathmodel plans (P9)', 'plan, 4 hours', 'hourly bars only', 'features(h).shift(1)', 'no daily or on-chain input', 'out of scope (no cross-timeframe daily input)'),
    ('scen4 / scen24 (scenario engine)', 'scenlive / scen', 'prob, 4 and 24 hours', 'minutes only', 'minute windows', 'no daily or on-chain input', 'out of scope (no cross-timeframe daily input)'),
    ('analog_1d / 7d / 30d', 'analog.py', 'prob, 1-30 days', 'minute bars into hourly and daily grids', 'bars labelled <= T - 1 minute only', 'strict by construction', 'out of scope (explicit as-of cut on minutes)'),
    ('arena_meta', 'arena.py, arenadata.hourly_z', 'exposure, 1 day', '11 daily series into hourly decisions',
     'value of day D used from D+1 00:00 (2 days for FRED series)', 'Coin Metrics rows (mvrv, exflow) complete about D+1 02:00-06:00: the first hours of every day read a row not yet published; the Binance daily metrics (oi, taker, top from metrics_daily.csv) take the default 1-day lag (LAG.get(name, 1)) while the collector (j_vision) fetches a day\'s file only two days later, so the history reads row D-1 on day D where the live bot has row D-2 (the join that failed for top_vs_crowd)', 'not run: inputs include the fear-and-greed index (alternative.me, not reachable, 2.1) and the account population is state-dependent'),
    ('tf28_<frame> (28-frame learner)', 'learn28.py, tf28.py', 'prob, next candle', 'minutes into the frame\'s own candles', 'closed candles of the same frame', 'no cross-frame join', 'out of scope (no cross-timeframe join)'),
    ('gbm28', 'gbm28.features / run', 'prob, 1 day', 'daily candles; funding and fear-and-greed daily series', 'extra.reindex(day, ffill).shift(1): day D reads D-1', 'funding of D-1 is published by D-1 16:00; strict = current', 'recomputed (without fear-and-greed: not reachable, 2.1)'),
    ('analog2', 'analog2.run (gbm28 features)', 'prob, 1 day', 'as gbm28', 'as gbm28', 'as gbm28', 'recomputed (without fear-and-greed)'),
    ('crowd_contra, top_vs_crowd', 'crowd.py, collector.metrics_daily', 'prob, 7 days', 'Binance daily metrics files into daily decisions',
     'docstring and history: day D reads row D-1', 'the collector fetches a day\'s file only from two days later (row D-2 at day D)', 'recomputed'),
    ('mag_1d, mag_7d, mag_1d_cal (+ HAR level)', 'magnitude.py (snapshot)', 'prob, 1 and 7 days; HAR level', '1-minute returns into daily RV', 'rv of the complete UTC day t, forecast for t+1 (daily prep)', 'strict by construction', 'recomputed'),
    ('swing (selected setup, board row "swing")', 'swing.features', 'prob, setup long 5% / 7 days', 'funding daily sum and the core\'s daily target into 4-hour decisions',
     'day = floor(hour) - 1 day for every 4-hour close', 'the 00:00 close reads the core target of the day that just closed, published at 00:05', 'recomputed'),
    ('direction / cost_gate (aware horizons)', 'aware.py', 'prob, 1 minute to 4 hours', 'live trades and book', 'live only', 'no daily input', 'out of scope (live inputs, owner PC)'),
    ('ranges (calibrated ranges)', 'rangemodel.py, selfcorr', 'coverage band', 'returns', 'future window from t+1', 'coverage forecast, no base rate', 'out of scope (no hit-rate source; bands are B7.5\'s)'),
    ('bid (range bid funding gate)', 'engine.funding_gate', 'rule', 'funding daily into the day\'s bids', 'day D reads D-1 (shift(1, freq=D))', 'strict (events of D-1 are known by D-1 16:00)', 'static check only (a rule, no forecast)'),
]

def run_D133(key, key_har):
    import lib_engine as LE
    out = dict(inventory=[dict(zip(('source', 'where', 'kind', 'inputs', 'current_join', 'strict', 'status'), x)) for x in INVENTORY], sources={})
    w0, w1 = WINDOWS['D13.3']; cm = cm_frame(); av, avinfo = cm_avail(cm); out['cm_publication'] = avinfo
    # ---------- magnitude (mag_1d, mag_7d, mag_1d_cal) and the HAR level forecasts
    MG = lib.snap('magnitude'); D = lib.rv1_daily()
    em, c, _ = raw_minutes('bitstamp', T('2011-08-18'), lib.LAST_FULL + pd.Timedelta(days=1)); em, c, _ = dedup_sorted(em, c)
    # strict daily rv1: the minutes of day t whose close + 1 minute <= the daily prep at t+1 00:05 (every minute of t), first return from the
    # previous day's last close
    lc = np.log(c); r = np.r_[np.nan, np.diff(lc)]; day = em // 1440; close_t = (em + 1) * 60 + 60
    prep = ((day + 1) * 86400) + 300; okm = close_t <= prep
    inwin = (day >= day_of(w0) - 60) & (day <= day_of(w1))
    dd = pd.DataFrame(dict(day=day, r2=r ** 2, c=c, ok=okm)); dd = dd[dd.ok]
    gs = dd.groupby('day').agg(rv=('r2', lambda v: np.sqrt(np.nansum(v))), c=('c', 'last'))
    gs.index = pd.to_datetime(gs.index.values * 86400, unit='s', utc=True); Ds = gs[(gs.c > 0) & (gs.rv > 0)]
    j = D.index.intersection(Ds.index); j = j[j >= Ds.index[1]]
    out['magnitude_inputs'] = dict(minutes_excluded_by_strict_cut=int((~okm[inwin]).sum()), days_common=int(len(j)),
                                   max_rel_diff_rv_float=r6(float((np.abs(D.rv[j] - Ds.rv[j]) / D.rv[j]).max())),
                                   note='strict daily rv uses every minute whose close + 1 minute is before the daily prep at t+1 00:05; when no minute is '
                                        'excluded the strict inputs are the current ones (float rounding of a second summation is not a difference)')
    Ds = D if out['magnitude_inputs']['minutes_excluded_by_strict_cut'] == 0 else Ds
    for name, h, cal in (('mag_1d', 1, False), ('mag_7d', 7, False), ('mag_1d_cal', 1, True)):
        res = {}
        for lab, DD in (('current', D), ('strict', Ds)):
            Wf = MG.walk(DD[DD.index <= w1], h, cal); Wf['real'] = Wf.now.shift(-h) ** 2
            Wk = Wf[(Wf.index >= w0) & (Wf.index <= w1 - pd.Timedelta(days=h))]
            g = call_grade(Wk.p.values, Wk.y.values)
            q = Wk.dropna(subset=['pred', 'real']); q = q[q.real > 0]
            g['qlike_har_level'] = r6(float(np.mean(LS.qlike(q.real.values, q.pred.values ** 2)))) if len(q) else None
            g['span'] = [str(Wk.p.dropna().index[0].date()), str(Wk.p.dropna().index[-1].date())]; res[lab] = g
        res['delta_hit_pts'] = r6((res['strict']['hit'] - res['current']['hit']) * 100)
        res['delta_qlike_pct'] = r6((res['strict']['qlike_har_level'] / res['current']['qlike_har_level'] - 1) * 100) if res['current'].get('qlike_har_level') else None
        out['sources'][name] = res
    hb = lib.har_benchmark(1, 'rv5', True, key=key_har); hb = hb[(hb.index >= w0) & (hb.index <= w1 - pd.Timedelta(days=1))].dropna(subset=['var_bc', 'realized'])
    ql = float(np.mean(LS.qlike(hb.realized.values, hb.var_bc.values)))
    out['sources']['har5_cal_bc (RV5 reference)'] = dict(current=dict(qlike=r6(ql), n=int(len(hb))), strict=dict(qlike=r6(ql), n=int(len(hb)), note='same RV5 days (A3c identity; strict = current)'),
                                                      delta_qlike_pct=0.)
    # ---------- the core (v7): strict E0 on decision days whose Coin Metrics rows were not yet published at D+1 00:05
    B = LE.inputs(); I = B['I']; V = LE.W7.V; Mm = V.M
    E0 = I['E0'].copy(); idx = I['idx']
    tau = idx + pd.Timedelta(days=1, minutes=5)
    rows = cm.index; avs = av.reindex(rows)
    affected = []
    for D_, t_ in zip(idx, tau):
        if D_ < w0 or D_ > w1: continue
        lo = D_ - pd.Timedelta(days=400); win = avs[(rows >= lo) & (rows <= D_ - pd.Timedelta(days=1))]
        if len(win) and (win > t_).any(): affected.append((D_, tuple(sorted(win.index[win > t_]))))
    out['v7_affected_days'] = [str(a[0].date()) for a in affected]
    E0s = E0.copy(); builds = []
    if affected:
        m = LE._min5(lib.minutes()); L0 = Mm.load; os.makedirs(TMP, exist_ok=True)
        try:
            Mm.load = lambda a: (m if a.cut is None else m[m.index < pd.Timestamp(a.cut, tz='UTC')])
            raw = pd.read_csv(os.path.join(lib.FROZEN, 'cm_btc.csv'), low_memory=False)
            # neutral check: the same build on the unmodified file reproduces the cached E0
            p0 = os.path.join(TMP, 'cm_neutral.csv'); raw.to_csv(p0, index=False)
            En = V.build(None, None, p0, None, tfs=())['E0']; jn = En.index.intersection(E0.index)
            out['v7_neutral_build_max_abs_diff'] = r6(float((En[jn] - E0[jn]).abs().max()))
            if out['v7_neutral_build_max_abs_diff'] != 0:                 # compare like with like: the current value of an affected day from the same build path
                for D_, _ in affected: E0[D_] = En[D_]
            # one build per late batch: rows completed together; for a decision day D the batch rows dated >= D do not enter its features
            groups = []
            for D_, miss in affected:
                s = set(miss); hit = [g_ for g_ in groups if g_['rows'] & s]
                if hit: hit[0]['rows'] |= s; hit[0]['days'].append(D_)
                else: groups.append(dict(rows=s, days=[D_]))
            groups = {tuple(sorted(g_['rows'])): g_['days'] for g_ in groups}
            for miss, Ds_ in groups.items():
                x = raw.copy(); tt = pd.to_datetime(x['time'], utc=True); miss_set = set(miss)
                bad = tt.isin(list(miss_set)).values; last_ok = np.flatnonzero((~bad) & (tt < min(miss_set)).values)[-1]
                cols_ = [c_ for c_ in x.columns if c_ not in ('time',)]
                x.loc[bad, cols_] = x.loc[last_ok, cols_].values             # as-of: the last published row carried over the unpublished ones
                pth = os.path.join(TMP, f'cm_strict_{len(builds)}.csv'); x.to_csv(pth, index=False)
                Eb = V.build(None, None, pth, None, tfs=())['E0']
                for D_ in Ds_: E0s[D_] = Eb[D_]
                builds.append(dict(unpublished_rows=[str(t.date()) for t in miss], decision_days=[str(t.date()) for t in Ds_],
                                   e0_current=[r6(float(E0[t])) for t in Ds_], e0_strict=[r6(float(Eb[t])) for t in Ds_]))
                os.remove(pth)
            os.remove(p0)
        finally:
            Mm.load = L0
    out['v7_builds'] = builds
    Ec = V.confirm(E0, 5); Ecs = V.confirm(E0s, 5)
    close = I['d'].close.copy(); close.index = idx
    vol_pct = (I['vol'] * 100.).reindex(idx)
    ret30 = np.log(close.shift(-30) / close)
    sel = (idx >= w0) & (idx <= w1 - pd.Timedelta(days=30))
    mv = need_move('long', vol_pct.values)
    res = {}
    for lab, E in (('current', Ec), ('strict', Ecs)):
        res[lab] = board_grade(lean_exposure(E.values)[sel], ret30.values[sel], mv[sel])
    res['days_target_differs'] = int((Ec[sel] != Ecs[sel]).sum())
    res['delta_hit_pts'] = r6((res['strict']['hit'] - res['current']['hit']) * 100)
    out['sources']['v7 (core target)'] = res
    # ---------- p9 dir0 and dir0e (hourly, refit every quarter, train to 72 hours before the refit)
    out['sources'].update(run_p9(cm, av, w0, w1))
    # ---------- gbm28 and analog2
    out['sources'].update(run_g28(w0, w1))
    # ---------- crowd
    out['sources'].update(run_crowd(w0, w1, close, vol_pct))
    # ---------- swing
    out['sources'].update(run_swing(I, Ec, w0, w1))
    out['verdict'] = d133_verdict(out['sources'])
    out['no_leak_all_run'] = all(v['no_leak'] for v in out['verdict'].values())
    return out

def d133_verdict(sources):
    """the rule of D13.3: |d hit rate| < 0.5 point and |d QLIKE| < 1% = no leak; a drop under strict alignment (hit lower by 0.5 point or
    more, QLIKE higher by 1% or more) is a data fault (the current join used information too early) and the source is re-graded"""
    verdict = {}
    for s, x in sources.items():
        dh = x.get('delta_hit_pts'); dq = x.get('delta_qlike_pct')
        leak = (dh is not None and abs(dh) >= .5) or (dq is not None and abs(dq) >= 1.)
        drop = (dh is not None and dh <= -.5) or (dq is not None and dq >= 1.)
        verdict[s] = dict(abs_delta_hit_pts=r6(abs(dh)) if dh is not None else None, abs_delta_qlike_pct=r6(abs(dq)) if dq is not None else None,
                          no_leak=not leak, data_fault=bool(drop))
    return verdict

def run_p9(cm, av, w0, w1):
    m = lib.minutes(T('2014-01-01'), w1 + pd.Timedelta(days=2)); h = pm_hourly(m[['open', 'high', 'low', 'close', 'volume']])
    h = h[h.index <= w1 + pd.Timedelta(hours=23)]
    oc_rows = pm_onchain_rows(cm[['CapMVRVCur', 'AdrActCnt', 'HashRate']].apply(pd.to_numeric, errors='coerce'))
    H = h.index; jc = (H.floor('D') - pd.Timedelta(days=2))                                         # current: row D from D+2 00:00
    oc_cur = oc_rows.reindex(jc).set_axis(H)
    # strict: the latest row <= the current row whose publication time is <= the hour
    avs = av.reindex(oc_rows.index); late_h = np.flatnonzero(avs.reindex(jc).values > H.values)
    js = pd.Series(jc, index=H)
    for i in late_h:
        j = jc[i]
        while j in avs.index and avs[j] > H[i]: j = j - pd.Timedelta(days=1)
        js.iloc[i] = j
    oc_str = oc_rows.reindex(pd.DatetimeIndex(js)).set_axis(H)          # (D-D13-9: DatetimeIndex(js.values) dropped the time zone and gave all-NaN rows)
    F0 = pm_features(h); Fc = pm_features_rich(h, oc_cur); Fs = pm_features_rich(h, oc_str)
    dif = ~np.all((Fc.values == Fs.values) | (np.isnan(Fc.values) & np.isnan(Fs.values)), 1)
    outside = int((dif & ~np.isin(np.arange(len(H)), late_h)).sum())
    if outside: raise RuntimeError(f'strict and current on-chain features differ on {outside} hours whose row was published: the strict join is wrong')
    O = h.open.values.astype(float); C = h.close.values.astype(float); y = pm_dir_label(O, C, 4)
    ok = np.all(np.isfinite(F0.values[:, :15]), 1)
    refits = pd.date_range(w0, w1, freq='QS', tz='UTC')
    P = {k: np.full(len(H), np.nan) for k in ('dir0', 'dir0e_cur', 'dir0e_str')}; base_tr = {k: np.full(len(H), np.nan) for k in P}
    nfit = dict(dir0=0, dir0e_cur=0, dir0e_str=0, dir0e_str_reused=0)
    Xc = Fc.values; Xs = Fs.values; X0 = F0.values
    for q, t_ in enumerate(refits):
        t1 = refits[q + 1] if q + 1 < len(refits) else w1 + pd.Timedelta(days=1)
        tr = ok & (H < t_ - pd.Timedelta(hours=72)) & (H >= T('2014-01-01')) & np.isfinite(y); te = (H >= t_) & (H < t1)
        if tr.sum() < 1000 or not te.any(): continue
        m0 = pm_hgb().fit(X0[tr], y[tr]); P['dir0'][te] = m0.predict_proba(X0[te])[:, 1]; base_tr['dir0'][te] = y[tr].mean(); nfit['dir0'] += 1
        M2 = pm_fit2(Xc[tr], y[tr]); P['dir0e_cur'][te] = pm_predict2(M2, Xc[te]); base_tr['dir0e_cur'][te] = y[tr].mean(); nfit['dir0e_cur'] += 1
        same = np.array_equal(Xc[tr], Xs[tr], equal_nan=True) and np.array_equal(Xc[te], Xs[te], equal_nan=True)
        if same: P['dir0e_str'][te] = P['dir0e_cur'][te]; nfit['dir0e_str_reused'] += 1
        else: M2s = pm_fit2(Xs[tr], y[tr]); P['dir0e_str'][te] = pm_predict2(M2s, Xs[te]); nfit['dir0e_str'] += 1
        base_tr['dir0e_str'][te] = y[tr].mean()
    sc = (H >= w0) & (H <= w1 + pd.Timedelta(hours=20))              # origins end 4 hours before the window's end (2.3)
    res = {}
    g0 = call_grade_ge(P['dir0'][sc], y[sc])
    res['p9_dir0 (4-hour engine)'] = dict(current=g0, strict=dict(g0, note='identical inputs (no daily input): strict = current'), delta_hit_pts=0., fits=nfit['dir0'])
    gc = call_grade_ge(P['dir0e_cur'][sc], y[sc]); gs = call_grade_ge(P['dir0e_str'][sc], y[sc])
    res['p9_dir0e (4-hour engine, rich model)'] = dict(current=gc, strict=gs, delta_hit_pts=r6((gs['hit'] - gc['hit']) * 100),
                                                       hours_with_unpublished_row=int(len(late_h)), hours_differing_features=int(dif.sum()),
                                                       late_hours_by_month={str(k): int(v) for k, v in pd.Series(H[late_h].strftime('%Y-%m')).value_counts().sort_index().items()},
                                                       fits=nfit, protocol='quarterly expanding refits from 2016-01-01, training rows from 2014-01-01 to 72 hours before the refit')
    return res

def run_g28(w0, w1):
    f = lib.frame('1d', None, day_of(w1) + 1)
    d = pd.DataFrame(dict(o=f['o'], h=f['h'], l=f['l'], c=f['c'], ih=f['ih'], il=f['il'], dd_in=f['dd_in']), index=pd.to_datetime(np.asarray(f['t0'], np.int64) * 60, unit='s', utc=True))
    d = d[(d.c > 0) & (d.index <= w1)]
    fu = lib.funding(); fd = fu.rate.resample('1D').mean()
    Xc, y = g28_features(d, dict(funding=fd))
    # strict: the funding value of day D enters the row of day D+1 only if its last event (16:00) + 1 minute is before D+1's close; the
    # current join (row D+1 reads D) already meets it, so strict = current (never newer); built explicitly to check
    Xs = Xc.copy(); pub = fd.index + pd.Timedelta(hours=16, minutes=1); dec = d.index + pd.Timedelta(days=1)
    used = pd.Series(fd.reindex(d.index.normalize(), method='ffill').shift(1).values, index=d.index)
    src_day = pd.Series(pd.Series(fd.index, index=fd.index).reindex(d.index.normalize(), method='ffill').shift(1).values, index=d.index)
    late = (pd.to_datetime(src_day, utc=True) + pd.Timedelta(hours=16, minutes=1) > pd.Series(dec, index=d.index)) & src_day.notna()
    res = {}
    for kind in ('gbm28', 'analog2'):
        R, cols = g28_walk(Xc, y, kind, w1)
        R = R[(R.index >= w0) & (R.index <= w1 - pd.Timedelta(days=1))]
        g = call_grade_ge(R.p.values, R.y.values)
        res[kind] = dict(current=g, strict=dict(g, note='identical inputs: strict = current'), delta_hit_pts=0., features=cols,
                         funding_dropped=('funding' not in cols), rows_with_unpublished_input=int(late.sum()))
    return res

def run_crowd(w0, w1, close, vol_pct):
    dd = os.path.join(lib.ROOT, 'data/research_cache/metrics'); rows = []
    for fn in sorted(os.listdir(dd)):
        try: dt_ = T(fn.split('metrics-')[1][:10])
        except Exception: continue
        if dt_ > w1: continue
        try:
            z = zipfile.ZipFile(os.path.join(dd, fn)); m = pd.read_csv(z.open(z.namelist()[0]))
            rows.append((dt_, float(m.sum_toptrader_long_short_ratio.mean()), float(m.count_long_short_ratio.mean()) if 'count_long_short_ratio' in m else np.nan))
        except Exception: continue
    x = pd.DataFrame(rows, columns=['t', 'top', 'crowd']).set_index('t').sort_index(); x = x[(x.crowd > 0) & (x.top > 0)]
    zc = cr_z(x.crowd); zt = cr_z(np.log(x.top) - np.log(x.crowd))
    days = pd.date_range(w0, w1 - pd.Timedelta(days=7), freq='D', tz='UTC')
    px_prev = close.reindex(days - pd.Timedelta(days=1)).values; px_end = close.reindex(days + pd.Timedelta(days=6)).values
    ret = np.log(px_end / px_prev); mv = need_move('week', vol_pct.reindex(days - pd.Timedelta(days=1)).values)
    res = {}
    for name, zz, sgn in (('crowd_contra', zc, -1), ('top_vs_crowd', zt, 1)):
        part = {}
        for lab, lagd in (('current', 1), ('strict', 2)):
            zv = zz.reindex(days - pd.Timedelta(days=lagd)).values
            lean = np.where(zv >= CR_CUT, sgn, np.where(zv <= -CR_CUT, -sgn, 0)); lean = np.where(np.isfinite(zv), lean, 0)
            g = board_grade(lean, ret, mv); g['days_with_value'] = int(np.isfinite(zv).sum()); part[lab] = g
        part['delta_hit_pts'] = r6((part['strict']['hit'] - part['current']['hit']) * 100) if part['current']['hit'] is not None and part['strict']['hit'] is not None else None
        res[name] = part
    return res

def run_swing(I, Ec, w0, w1):
    b5 = I['b5']; b5 = b5[b5.index <= w1 + pd.Timedelta(days=1)]            # outcomes of scored rows close by the window's end (2.3)
    fu = lib.funding().rate.resample('1D').sum()
    core = pd.Series(Ec.values, index=I['idx'])
    Fc = sw_features(b5, fu, core)
    h_idx = sw_hourly(b5).index
    shift = (h_idx.hour == 0).astype(int)                            # the 00:00 close: the core target of the day that just closed is published at 00:05
    Fs = sw_features(b5, fu, core, core_day_shift=shift)
    Fc = Fc[Fc.index >= T('2013-01-01')]; Fs = Fs[Fs.index >= T('2013-01-01')]
    O = sw_outcomes(b5, Fc.index, .05, 7, 1)
    pc, yc = sw_walk_lr(Fc, O, w1.year); ps, ys = sw_walk_lr(Fs, O, w1.year)
    sc = (Fc.index >= w0) & (Fc.index <= w1 - pd.Timedelta(days=7))
    gc = call_grade_ge(pc[sc].values, yc[sc].values); gs = call_grade_ge(ps[sc].values, ys[sc].values)
    diff_rows = int((~((Fc['core'] == Fs['core']) | (Fc['core'].isna() & Fs['core'].isna())))[sc].sum())
    return {'swing (selected setup long 5% / 7 d, LR)': dict(current=gc, strict=gs, delta_hit_pts=r6((gs['hit'] - gc['hit']) * 100),
                                                          rows_core_differs=diff_rows, rows_scored=int(sc.sum()),
                                                          protocol='swing.walk_forward (LR, yearly from 2017, trained on trades that ended before the year), setup SEL long 5% / 7 days')}

# ====================================================================================================================== register, run, write
def code_files():
    return [os.path.abspath(__file__), os.path.join(lib.HERE, 'lib.py'), os.path.join(lib.HERE, 'lib_engine.py'), os.path.join(lib.HERE, 'lib_stats.py'),
            os.path.join(lib.SNAP, 'magnitude.py'), os.path.join(lib.SNAP, 'histstore.py'), os.path.join(lib.SNAP, 'trials.py')]

CONFIG = {
    'D13.1': dict(estimators=['EGARCH(1,1) gamma, Gaussian QMLE on the invertible region (204 starts, unmoved rejected, Nelder-Mead polish; fix round D-D13-11), sandwich SE', 'SHAR levels on RV5, b+ - b-, fixed-b HAC b=0.1', 'corr(r_t, dlogRV5_t+1), stationary bootstrap 5000'],
                  shows='>=2 of 3 significantly inverted (two-sided 5%) on Bitstamp; Binance same point sign 2018-2025', years='2015-2025 (2014 and 2026 reported)', seed=SEED['D13.1']),
    'D13.2': dict(test='Lee-Mykland, K=603 (1m) / 270 (5m), BH q=0.05 per venue x frequency', venues=['bitstamp', 'binance', 'cex mid'], coincidence_min=5,
                  sentinel='z=|r5|/(har5_cal_bc sigma x sqrt(slot share)), grid 3..50 step 0.25, single-venue alarm days <= 1% every venue', seed=SEED['D13.2']),
    'D13.3': dict(strict='inputs delayed to publication (minutes +1 min, CM AssetCompletionTime or date + q99 lag, funding +1 min, Binance daily metrics D+2, core target D+1 00:05), as-of',
                  sources=['mag_1d', 'mag_7d', 'mag_1d_cal', 'har level', 'v7', 'p9_dir0', 'p9_dir0e', 'gbm28', 'analog2', 'crowd_contra', 'top_vs_crowd', 'swing'],
                  rule='|d hit| < 0.5 pt and |d QLIKE| < 1% for every source = no leak', seed=SEED['D13.3']),
    'D13.4': dict(columns=['CapMVRVCur', 'AdrActCnt', 'HashRate', 'TxTfrCnt', 'FlowInExNtv', 'FlowOutExNtv', 'SplyCur'], tests='two-sample KS of levels, 30-day log changes, ex_flow',
                  samples='2018-01..2021-01 (completed 2021-02) vs 2021-03..2026-05 (completed within 7 days)', rule='KS p < 0.01 on changes = flagged', seed=SEED['D13.4']),
}

def register_all():
    R = lib.register(); keys = {}
    for e in ('D13.1', 'D13.2', 'D13.3', 'D13.4'):
        a, b = WINDOWS[e]; keys[e] = R.register('deterministic', NAMES[e], CONFIG[e], (str(a.date()), str(b.date())), code_files())
    return R, keys

def n_obs(e, x):
    """n for the register's status lines (2.9; fix round, D-D13-12): D13.1 the Bitstamp days of 2015-2025 scored; D13.2 the Bitstamp-Binance days
    of the sentinel; D13.3 the leans / calls scored over every recomputed source (current join); D13.4 the near-first-published rows"""
    try:
        if e == 'D13.1': return int(sum(r['n_days'] for r in x['venues']['bitstamp'] if 2015 <= r['year'] <= 2025))
        if e == 'D13.2': return int(x['sentinel']['days_bitstamp_binance'])
        if e == 'D13.3': return int(sum(int(v.get('current', {}).get('n', v.get('current', {}).get('leans', 0)) or 0) for v in x['sources'].values()))
        if e == 'D13.4': return int(x['samples']['first']['rows'])
    except Exception: return None

def main(only=None, rerun_note=None):
    """only=None: the registered run of all four entries. only=[...]: a counted rerun of those entries after a bug fix (2.14, 2.9): each is
    registered again (kind variant, with the note) and its result replaces the crashed one in out/D13/D13.json; the other entries stay."""
    t0 = time.time(); lib.check_prereg(); lib.check_snapshot()
    os.makedirs(OUTD, exist_ok=True); os.makedirs(TMP, exist_ok=True)
    if only is None:
        R, keys = register_all()
        R.vault_open(BATCH)                                          # D13.1 reports 2026 (S3) and D13.4 reads Coin Metrics rows of S3
        res = dict(batch=BATCH, prereg_sha256=lib.check_prereg(), keys=keys, started=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()), entries={}, errors={})
    else:
        res = json.load(open(os.path.join(OUTD, 'D13.json'))); R = lib.register(); keys = dict(res['keys'])
        for e in only:
            if e in res['entries'] and e not in res['errors']:          # keep the superseded result beside the new one (fix round, D-D13-11)
                res.setdefault('superseded', {})[f'{e}|{res["keys"][e][:16]}'] = res['entries'][e]
            a, b = WINDOWS[e]; keys[e] = R.register('deterministic', NAMES[e], CONFIG[e], (str(a.date()), str(b.date())), code_files(), kind='variant', note=rerun_note)
            res.setdefault('reruns', []).append(dict(entry=e, key=keys[e], first_key=res['keys'][e], note=rerun_note, crash=(res['errors'].pop(e, '') or '')[-600:],
                                                    t=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime())))
        res['keys'] = keys
    plan = (('D13.4', lambda: run_D134(keys['D13.4'])), ('D13.1', lambda: run_D131(keys['D13.1'])), ('D13.2', lambda: run_D132(keys['D13.2'])),
            ('D13.3', lambda: run_D133(keys['D13.3'], keys['D13.3'])))
    for e, fn in plan:
        if only is not None and e not in only: continue
        t1 = time.time()
        try:
            res['entries'][e] = fn(); res['entries'][e]['secs'] = round(time.time() - t1, 1); R.update(keys[e], 'ran', n=n_obs(e, res['entries'][e]), note='D13 run')
        except Exception:
            res['errors'][e] = traceback.format_exc()[-3000:]; R.update(keys[e], 'ran', note='D13 run: error, see out/D13/D13.json')
        print(e, 'done', round(time.time() - t1, 1), 's', flush=True)
    st = {}
    x = res['entries'].get('D13.1')
    if x and (only is None or 'D13.1' in only) and 'D13.1' not in res['errors']: st['D13.1'] = 'passed' if x['rationale'] == 'present' else 'failed'
    x = res['entries'].get('D13.3')
    if x and (only is None or 'D13.3' in only) and 'D13.3' not in res['errors']: st['D13.3'] = 'passed' if x['no_leak_all_run'] else 'failed'
    for e, s in st.items(): R.update(keys[e], s, n=n_obs(e, res['entries'][e]), note={'D13.1': 'passed = inverted asymmetry shown in some year 2015-2025; failed = rationale absent',
                                                    'D13.3': 'passed = no leak in every source run; failed = a leak in at least one'}[e])
    res.setdefault('final_status', {}).update(st); res['secs' if only is None else f'secs_rerun_{len(res.get("reruns", []))}'] = round(time.time() - t0, 1)
    json.dump(res, open(os.path.join(OUTD, 'D13.json'), 'w'), indent=1, default=str)
    shutil.rmtree(TMP, ignore_errors=True)
    print('D13 finished', res['secs'], 's; errors:', list(res['errors']), flush=True)
    return res

if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == 'rerun':
        main(only=[a for a in sys.argv[2:] if a.startswith('D13.')], rerun_note=os.environ.get('D13_RERUN_NOTE', 'rerun after a bug fix (2.14)'))
    else:
        main()
