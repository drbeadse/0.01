"""L2.C, component C1 of batch L2 (PREREG-2 sections 3 and 7): the parametric worlds, their seeds and the calendar. Synthetic only: the one
real-data input of C1 is the table of daily close LEVELS that sets the exchange minimum per day (section 3's list, item (3)); it is
made by levels_build() and read by levels().

  PW   minute log returns r_m = sigma_d x p(h) x eps_m / sqrt(1440) + mu / 525,600; eps iid Student-t(4) at unit variance; ln sigma_d an
       AR(1) around ln sigma-bar (0.98, shock SD 0.08), started from its stationary law; p(h) flat, or 1 + 0.2 cos(2 pi (h - 15) / 24)
       normalized to mean square 1 (most active hour : least active hour = 1.5 : 1; the peak hour is W0's, 15 UTC); 4% of the minutes have
       no trade. The grid sigma-bar {2.5%, 4.0%} x mu {0, +40%, -40%} x the two profiles = 12 cells, 4 of them driftless.
       A minute without a trade carries the price: the observed price stays at the last trade, nothing fills, and the next traded minute
       shows the whole move (the reading of 'the price carried'; the latent return is not dropped, so the day keeps its variance).
       'Driftless' (mu = 0) is L2.P's formula: the drift of the LOG return is zero. L2.C's word 'martingale' describes it loosely; the
       price itself then drifts up by half its variance (owner's session, 2026-12-23: the formula binds).
  W0   design/tf28_power.py's world(): sigma 3% a day, log-volatility AR(1) 0.97 / 0.10 started at 0 and centred as there, cosine profile of
       amplitude 0.35 with its peak at 15:00, t(4) shocks, minute highs and lows 0.3 sigma x |N(0, 1)| outside the open and close, no drift.
  HW   hourly realized variances of a world whose daily log variance follows a HAR cascade (0.35 on the last day, 0.35 on the mean of the
       last 5, 0.20 on the mean of the last 22 daily values, shock SD 0.40; the intraday profile of PW): the 5-minute log variance is
       constant inside an hour, so an hour's RV5 is its variance x chi2(12) / 12 (gamma draws; no price path is needed by TFR).

Seeds (2.8): table_seed(a, wtype) = 20261222 + 1000 x 1 + a + 100 x wtype, a = 1 program calibration (and the contamination discount, whose
own item number the table does not give; it has its own spawn keys), 2 frame-family size studies, 3 matched-twin size. Every world's stream is
SeedSequence(table_seed, spawn_key = (purpose, cell, world)), so it depends on the world's own index and never on the order of work.
The minute streams are xoshiro256++ (Blackman and Vigna 2019) seeded with four 64-bit words of that SeedSequence."""
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np
from numba import njit

SEED0 = 20261222; BATCH = 1
A_PROGRAM, A_FRAMES, A_TWIN = 1, 2, 3
W_PW, W_W0, W_HW = 1, 3, 4                       # 2.8: world types 1 parametric, 2 sign-randomized, 3 W0, 4 HAR, 5 zero-inflated; + 5 for member-level draws

def table_seed(a, wtype=0): return SEED0 + 1000 * BATCH + a + 100 * wtype
def stream(a, wtype, *key): return np.random.SeedSequence(table_seed(a, wtype), spawn_key=tuple(int(k) for k in key))
def rng_of(a, wtype, *key): return np.random.Generator(np.random.PCG64(stream(a, wtype, *key)))
def words_of(a, wtype, *key): return stream(a, wtype, *key).generate_state(4, np.uint64)

SIGMAS = (.025, .04); MUS = (0., .4, -.4); PROFILES = ('flat', 'cos1.5')
CELLS = tuple(dict(cell=i, sigma=s, mu=m, profile=p) for i, (m, s, p) in enumerate((m, s, p) for m in MUS for s in SIGMAS for p in PROFILES))   # cells 0-3 are the driftless ones
DRIFTLESS = tuple(c['cell'] for c in CELLS if c['mu'] == 0.)
NOTRADE = .04

def profile(name):
    """p(h) for the 24 UTC hours, mean square 1"""
    p = np.ones(24) if name == 'flat' else 1. + .2 * np.cos(2 * np.pi * (np.arange(24) - 15) / 24.)
    return p / math.sqrt(float(np.mean(p * p)))

# ------------------------------------------------------------------ the calendar (day numbers = days since 1970-01-01, UTC)
def day_no(s): return int(np.datetime64(s, 'D').astype(np.int64))
D2013, D2016, D2017, D2018, D2022 = (day_no(f'{y}-01-01') for y in (2013, 2016, 2017, 2018, 2022))
D2014 = day_no('2014-01-01'); DEND = day_no('2025-12-08') + 1                  # DEND: the first day that L2 may not read (2025-12-09)
N1, N2 = D2022 - D2018, DEND - D2022; NS = N1 + N2; N3 = 365                      # S1i 1,461 days, S2 1,438 days, the synthetic S3 segment
assert (N1, N2, NS) == (1461, 1438, 2899)

# ------------------------------------------------------------------ xoshiro256++ and the Student-t(4) draw
@njit(inline='always')
def _next(s):
    a = s[0] + s[3]; r = ((a << np.uint64(23)) | (a >> np.uint64(41))) + s[0]; t = s[1] << np.uint64(17)
    s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3]; s[2] ^= t; s[3] = (s[3] << np.uint64(45)) | (s[3] >> np.uint64(19))
    return r

@njit(inline='always')
def _u01(s): return np.float64(_next(s) >> np.uint64(11)) * 2. ** -53             # [0, 1)

@njit(inline='always')
def _sym(s): return np.float64(np.int64(_next(s)) >> 11) * 2. ** -52             # [-1, 1)

@njit(inline='always')
def _t4(s):
    """Student-t(4) at unit variance (Bailey 1994's polar method: t = u sqrt(4 (w^(-1/2) - 1) / w), divided by sqrt 2)"""
    while True:
        u = _sym(s); v = _sym(s); w = u * u + v * v
        if 0. < w < 1.: return u * math.sqrt(2. * (1. / math.sqrt(w) - 1.) / w)

@njit(inline='always')
def _norm(s):
    while True:
        u = _sym(s); v = _sym(s); w = u * u + v * v
        if 0. < w < 1.: return u * math.sqrt(-2. * math.log(w) / w)

@njit(cache=False)
def draws(words, n, kind):
    """n raw draws of a stream, for the tests: kind 0 the raw 64-bit words, 1 uniforms, 2 Student-t(4), 3 normals"""
    s = words.copy(); out = np.empty(n); raw = np.empty(n, np.uint64)
    for i in range(n):
        if kind == 0: raw[i] = _next(s)
        elif kind == 1: out[i] = _u01(s)
        elif kind == 2: out[i] = _t4(s)
        else: out[i] = _norm(s)
    return raw, out

@njit(cache=False)
def _ln_sigma(s, nd, lbar, phi, eta):
    h = np.empty(nd); x = eta / math.sqrt(1. - phi * phi) * _norm(s)
    for d in range(nd):
        if d > 0: x = phi * x + eta * _norm(s)
        h[d] = lbar + x
    return h

@njit(cache=False)
def pw_bars(words, nd, sbar, mu, prof, notrade):
    """a PW path as 5-minute bars: high, low, close (prices, start 100), traded (any traded minute in the bar), the daily closes and
    sigma_d. A bar without a traded minute has high = low = close = the carried price."""
    s = words.copy(); lsd = _ln_sigma(s, nd, math.log(sbar), .98, .08); nb = nd * 288
    H = np.empty(nb); L = np.empty(nb); C = np.empty(nb); ok = np.empty(nb, np.bool_); dc = np.empty(nd)
    x = 0.; p = 0.; drift = mu / 525600.; q = math.log(1. - notrade) if notrade > 0. else 0.; skip = int(math.log(1. - _u01(s)) / q) if notrade > 0. else 1 << 60; b = 0
    for d in range(nd):
        sd = math.exp(lsd[d]) / math.sqrt(1440.)
        for h in range(24):
            sh = sd * prof[h]
            for k in range(12):
                hi = p; lo = p; tr = False
                for m in range(5):
                    x += sh * _t4(s) + drift
                    if skip == 0: skip = int(math.log(1. - _u01(s)) / q)            # a minute without a trade: the price is carried
                    else:
                        skip -= 1; p = x; tr = True
                        if p > hi: hi = p
                        if p < lo: lo = p
                H[b] = 100. * math.exp(hi); L[b] = 100. * math.exp(lo); C[b] = 100. * math.exp(p); ok[b] = tr; b += 1
        dc[d] = C[b - 1]
    return H, L, C, ok, dc, np.exp(lsd)

@njit(cache=False)
def _pw_minutes(s, lsd, mu, prof, notrade, i, x, p, lc, lh, ll, tr):
    """PW minutes from index i on, one day per element of lsd; returns (i, latent, observed)"""
    drift = mu / 525600.; q = math.log(1. - notrade) if notrade > 0. else 0.; skip = int(math.log(1. - _u01(s)) / q) if notrade > 0. else 1 << 60
    for d in range(len(lsd)):
        sd = math.exp(lsd[d]) / math.sqrt(1440.)
        for h in range(24):
            sh = sd * prof[h]
            for m in range(60):
                x += sh * _t4(s) + drift
                if skip == 0:
                    skip = int(math.log(1. - _u01(s)) / q); tr[i] = False; lc[i] = p; lh[i] = p; ll[i] = p
                else:
                    skip -= 1
                    if x > p: lh[i] = x; ll[i] = p
                    else: lh[i] = p; ll[i] = x
                    p = x; lc[i] = p
                i += 1
    return i, x, p

@njit(cache=False)
def minute_world(words, nd, kind, sbar, mu, prof, notrade, nd3, sbar3, prof3):
    """a minute world in log prices (start 0): the observed close lc, high lh and low ll of every minute and whether it traded: nd days of
    the world itself, then nd3 days of the synthetic S3 segment, which is a PW path at mu 0 (L2.P). kind 0: PW (a minute's open is the last
    observed price, its high and low the larger and smaller of open and close); kind 1: W0 (prof = its 1,440 minute multipliers; sbar and
    mu unused: tf28_power.world's constants)."""
    s = words.copy(); n = (nd + nd3) * 1440; lc = np.empty(n); lh = np.empty(n); ll = np.empty(n); tr = np.ones(n, np.bool_); x = 0.; p = 0.; i = 0
    if kind == 0: i, x, p = _pw_minutes(s, _ln_sigma(s, nd, math.log(sbar), .98, .08), mu, prof, notrade, 0, 0., 0., lc, lh, ll, tr)
    else:
        hh = np.empty(nd); hh[0] = 0.
        for d in range(1, nd): hh[d] = .97 * hh[d - 1] + .10 * _norm(s)
        sds = .03 * np.exp(hh - np.var(hh) / 2.)
        for d in range(nd):
            sd = sds[d] / math.sqrt(1440.)
            for m in range(1440):
                sm = sd * prof[m]; x += sm * _t4(s); hi = x if x > p else p; lo = p if x > p else x
                lh[i] = hi + .3 * sm * abs(_norm(s)); ll[i] = lo - .3 * sm * abs(_norm(s)); lc[i] = x; p = x; i += 1
    if nd3 > 0: _pw_minutes(s, _ln_sigma(s, nd3, math.log(sbar3), .98, .08), 0., prof3, notrade, i, x, p, lc, lh, ll, tr)
    return lc, lh, ll, tr

def w0_profile():
    m = np.arange(1440); p = 1. + .35 * np.cos(2 * np.pi * (m - 15 * 60) / 1440.); return p / math.sqrt(float((p ** 2).mean()))

HW = dict(b=(.35, .35, .20), sd=.40, sigma=.03)

def hw_world(rng, words, nd, prof, nd3, sbar3, prof3, burn=400):
    """HW: (hourly RV5 (nd + nd3, 24); the hourly variance forecasts that are optimal given the latent variance path: H0[d, h] for the hours
    of day d itself as known at d 00:00, H1[d, h] the same hours once day d has begun (its variance known)). ln V_d = m + 0.35 lRV_{d-1} +
    0.35 mean5(lRV) + 0.20 mean22(lRV) + 0.40 u, lRV the log of the day's RV5 less m; the 5-minute variance is V_d p(h)^2 / 288, so an
    hour's RV5 is V_d p(h)^2 / 24 x chi2(12) / 12. m = ln(3%^2), W0's level (PREREG-2 gives none; QLIKE does not depend on it). The S3
    segment is a PW path at mu 0 (L2.P), whose optimal forecast from sigma_{d-1} is exp(2 (ln s-bar + 0.98 (ln sigma_{d-1} - ln s-bar)) + 2 x 0.08^2)."""
    share = prof ** 2 / 24.; chi = rng.chisquare(12, (nd + burn, 24)) / 12.; y, e = _hw_path(rng.standard_normal(nd + burn), chi @ share, *HW['b'], HW['sd'])
    m = math.log(HW['sigma'] ** 2); V = np.exp(m + y[burn:]); EV = np.exp(m + e[burn:] + HW['sd'] ** 2 / 2); RV = V[:, None] * share * chi[burn:]
    s3 = _pw_rv5(words, nd3, sbar3, prof3); sh3 = prof3 ** 2 / 24.; lb = math.log(sbar3); prev = np.r_[lb, s3[1][:-1]]
    E3 = np.exp(2 * (lb + .98 * (prev - lb)) + 2 * .08 ** 2); E3[0] = math.exp(2 * lb + 2 * .08 ** 2 / (1 - .98 ** 2)) if nd3 else 0.
    V3 = np.exp(2 * s3[1])
    return np.r_[RV, s3[0]], np.r_[EV[:, None] * share, E3[:, None] * sh3], np.r_[V[:, None] * share, V3[:, None] * sh3]

@njit(cache=False)
def _hw_path(u, noise, b1, b5, b22, sd):
    n = len(u); y = np.zeros(n); e = np.zeros(n); r = np.zeros(n)
    for t in range(n):
        s5 = 0.; s22 = 0.
        for k in range(1, 23):
            if t - k >= 0:
                if k <= 5: s5 += r[t - k]
                s22 += r[t - k]
        e[t] = (b1 * r[t - 1] if t > 0 else 0.) + b5 * s5 / 5. + b22 * s22 / 22.; y[t] = e[t] + sd * u[t]; r[t] = y[t] + math.log(noise[t])
    return y, e

@njit(cache=False)
def _pw_rv5(words, nd, sbar, prof):
    """hourly RV5 of a driftless PW path (observed prices, 4% of the minutes without a trade) and ln sigma_d"""
    s = words.copy(); lsd = _ln_sigma(s, nd, math.log(sbar), .98, .08); n = nd * 1440; lc = np.empty(n); lh = np.empty(n); ll = np.empty(n); tr = np.ones(n, np.bool_)
    _pw_minutes(s, lsd, 0., prof, NOTRADE, 0, 0., 0., lc, lh, ll, tr); return hourly_rv5(lc, nd), lsd

@njit(cache=False)
def hourly_rv5(lc, nd):
    """RV5 per UTC hour: squared 5-minute log returns of the observed closes (P 2.2)"""
    out = np.zeros((nd, 24)); p = 0.
    for d in range(nd):
        for h in range(24):
            a = 0.
            for k in range(12):
                c = lc[(d * 24 + h) * 60 + k * 5 + 4]; a += (c - p) * (c - p); p = c
            out[d, h] = a
    return out

# ------------------------------------------------------------------ the exchange minimum per day (real daily close levels only)
LEVELS = os.path.join(HERE, 'cache', 'c1', 'levels.json')

def levels_build(path=LEVELS):
    """the exchange minimum in USD for every day 2014-01-01..2025-12-08: max(10, 0.00026 x the engine close of the day before) (`cexmin`,
    2.6), from lib.daily_close('engine') (levels only; the loader refuses rows after 2025-12-08 before it queries). Written under cache/
    (never out/: the file is a function of price levels per day)."""
    import lib
    c = lib.daily_close('engine'); d = np.asarray(lib.epoch_day(c.index)); v = c.to_numpy(float); want = np.arange(D2014 - 1, DEND - 1); pos = np.searchsorted(d, want)
    if int(d[-1]) >= DEND: raise RuntimeError('a close after 2025-12-08 was read')
    if not (pos.max() < len(d) and np.array_equal(d[pos], want)): raise RuntimeError('a day without an engine close')
    mn = np.maximum(10., .00026 * v[pos]); os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8') as f: json.dump(dict(first_day='2014-01-01', last_day='2025-12-08', rule='max(10, 0.00026 x previous engine close) USD', min_usd=[float(f'{x:.10g}') for x in mn]), f)
    os.replace(path + '.tmp', path); return mn

def levels(path=LEVELS):
    with open(path, encoding='utf-8') as f: x = json.load(f)
    m = np.array(x['min_usd'], float)
    if (x['first_day'], x['last_day'], len(m)) != ('2014-01-01', '2025-12-08', DEND - D2014) or not (m >= 10.).all(): raise RuntimeError('cache/c1/levels.json is not the table of 2014-01-01..2025-12-08')
    return m

def n_lots(value, mn): return np.minimum(20, np.floor(value / (np.asarray(mn) * 1.02))).astype(int)      # harvest.Ladder.n_allowed at a given value


if __name__ == '__main__':
    print(__doc__)
