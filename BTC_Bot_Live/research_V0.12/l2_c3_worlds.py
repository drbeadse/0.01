"""L2.N, component C3 of batch L2 (PREREG-2 sections 2.10 and 3): the null worlds of a zero-inflated paired difference, their seeds, their plants, and
the two input files that `prepare` builds once.

World types (one row of WORLDS each). The first ten are the zero-inflated ones that decide the boundaries:
  SF-v7z, SF-v7q, SF-V7   the block sign-flip null on the paired days of D5's three published pairs: the stationary bootstrap of the pair's demeaned
                          daily difference (mean block: the pair's Politis-White length, at least 10 days), and one random sign per drawn block.
                          Zero days stay 0, every |x|, the clustering and the dependence inside a block stay; the mean is 0 by the signs, not by a
                          shift or a rescaling, so no choice of a demeaning is left in it
  SYN-0.3, -0.6, -0.9     D5's synthetic correlated worlds: one member of a pair of lib.synthetic series at that correlation
  ZI-57-10, -57-42, -70-10, -70-42   parametric: active episodes of mean length 10 or 42 days with 57% or 70% zero days between them (the ends of
                          D5's measured ranges); on an active day x = sigma_d x t(4) at unit variance, ln sigma_d^2 the HAR cascade of
                          L2.P's world HW (0.35 on the last day, 0.35 on the mean of 5, 0.20 on the mean of 22, shock SD 0.40)
  iid, t3, garch, ar02    D5's worlds without zero days: the decision worlds that D5.5 and D5.6 name, never the boundaries' ones
The mean of every world is 0 at effect 0. Plants (carry.md 3.3 item 1 (c)): in a zero-inflated world x + c |x| with c = mu / mean|x| < 1, in the others
x + mu; mu = IR x SD / sqrt(365) with the world type's own SD, or with its own long-run SD where an IR on the long-run scale is planted.
Volatility day of the calendar floor: the first day whose sigma_d is in the top decile of its stationary law; the ZI worlds use their own sigma_d, the
others an independent path of the same cascade (no real volatility series is read: it is not on section 3's list of L2's real-data inputs).

Seeds (2.8): 20261222 + 1000 + a + 100 x type, a = 4 (L2.N) and 5 (L2.F); type 1 parametric (iid, t3, garch, ar02), 2 sign-randomized (SF), 5 zero-
inflated (SYN, ZI). The stream of a world is SeedSequence(seed, spawn_key = (purpose, cell, world)): it never depends on the order of work.

Real data: the demeaned daily differences of D5 (section 3's input (2)) from V0.11's stored benchmark paths, cut at 2025-12-08 on load. No minute, no
row of S3, no price, no volatility series; the raw means are not stored."""
import json, math, os, pickle, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np
from numba import njit
import l2_c3_stats as S

SEED0 = 20261222; BATCH = 1; A_NULL, A_PLAN = 4, 5; W_PAR, W_SF, W_ZI = 1, 2, 5; MAIN, POOL, ORDERS = 0, 1, 2     # purposes
T = S.T_DAYS; HAR = (.35, .35, .20, .40); BURN = 400
PAIRS = ('v7z', 'v7q', 'V7'); RHOS = (.3, .6, .9)
def _w(name, wtype, cell, **k): return dict(name=name, wtype=wtype, cell=cell, **k)
WORLDS = [_w(f'SF-{p}', W_SF, i, pair=p) for i, p in enumerate(PAIRS)] + [_w(f'SYN-{r}', W_ZI, i, rho=r) for i, r in enumerate(RHOS)]
WORLDS += [_w(f'ZI-{round(100 * z)}-{e}', W_ZI, 3 + i, zero=z, episode=e) for i, (z, e) in enumerate((z, e) for z in (.57, .70) for e in (10, 42))]
WORLDS += [_w(d, W_PAR, i, dist=d) for i, d in enumerate(('iid', 't3', 'garch', 'ar02'))]
BY = {w['name']: w for w in WORLDS}; ZERO_INFLATED = tuple(w['name'] for w in WORLDS if w['wtype'] != W_PAR); DENSE = tuple(w['name'] for w in WORLDS if w['wtype'] == W_PAR)
SF = tuple(n for n in ZERO_INFLATED if n.startswith('SF')); SYN = tuple(n for n in ZERO_INFLATED if n.startswith('SYN'))

def table_seed(a, wtype):
    """2.8's seed of arm index a and a world type; a = (batch, arm) names another batch (FW's plans: (9, the record's row))"""
    b, a = a if isinstance(a, tuple) else (BATCH, a); return SEED0 + 1000 * b + a + 100 * wtype
def stream(a, wtype, *key): return np.random.SeedSequence(table_seed(a, wtype), spawn_key=tuple(int(k) for k in key))
def rng_of(a, wtype, *key): return np.random.Generator(np.random.PCG64(stream(a, wtype, *key)))

# ------------------------------------------------------------------ the demeaned daily series of D5 (built once by prepare)
SERIES = os.path.join(HERE, 'cache', 'c3', 'd5_series.npy'); SERIES_META = os.path.join(HERE, 'cache', 'c3', 'd5_series.json')
V011 = os.path.join(os.path.dirname(HERE), 'research_V0.11'); D5_JSON = os.path.join(V011, 'out', 'D5', 'D5.json'); D5_CHOICES = os.path.join(V011, 'out', 'D5', 'D5_choices.json')
S_START, S_END = '2014-01-01', '2025-12-08'; EQ_TOL = 1e-9

def prop_demean(x): m = np.abs(x).mean(); return x - x.mean() * np.abs(x) / m if m > 0 else x.copy()             # D5's registered construction (P): no day changes sign
def active_demean(x):                                                             # D5's run 1 (A): the mean taken off the non-zero days
    v = x.copy(); a = v != 0; v[a] -= v.sum() / a.sum(); return v

def pair_differences(paths):
    """{pair: daily return difference against V7ns} from {name: daily values}: b_D5.published(), a day equal to 1e-9 is a zero day"""
    import lib
    r = {n: v.pct_change().loc[lib.T(S_START):lib.T(S_END)] for n, v in paths.items()}; idx = r['V7ns'].index; out = {}
    for n in PAIRS: x = r[n].reindex(idx).to_numpy(float) - r['V7ns'].to_numpy(float); x[np.abs(x) < EQ_TOL] = 0.; out[n] = x
    return out, idx

def series_build(path=SERIES, meta=SERIES_META):
    """the demeaned daily differences of D5's three pairs, by D5's construction (rows 0-2) and by its run 1's (rows 3-5: the null's reading 'the demeaning
    does not matter'), from V0.11's stored paths, whose hashes must be the ones V0.11 wrote; every row after 2025-12-08 is cut on load, before any
    computation. Compared with the inputs that D5 logged: booleans and one largest difference are printed, no return and no mean"""
    import lib, lib_engine as E, lib_stats as LS
    if lib.s3_batch() is not None: raise RuntimeError('S3 is open in this process: L2.N reads no S3 row')
    want = lib.read_hash_file(os.path.join(V011, 'out', 'bench.sha256')); want = {os.path.basename(k): v for k, v in want.items()}; paths = {}; src = {}
    for n in ('V7ns',) + PAIRS:
        f = f'bench_{n}_85_cex0_2014-01-01.pkl'; p = os.path.join(V011, 'cache', f); src[f] = lib.sha256_file(p)
        if src[f] != want.get(f): raise RuntimeError(f'{f} is not the file whose hash V0.11 wrote')
        with open(p, 'rb') as g: d = E._cut_bench(pickle.load(g))                  # rows after 2025-12-08 are dropped here
        paths[n] = d['days'].value
    x, idx = pair_differences(paths)
    if lib.epoch_day(idx).max() > lib.epoch_day([lib.T(S_END)])[0]: raise RuntimeError('a day after 2025-12-08 was read')
    log = json.load(open(D5_JSON, encoding='utf-8'))['log']['inputs']; pr = log['pairs']; worst = 0.; A = np.empty((6, len(idx))); info = {}
    for i, n in enumerate(PAIRS):
        P = prop_demean(x[n]); A[i] = P; A[3 + i] = active_demean(x[n]); b = max(10., LS.politis_white(x[n])); have = dict(block=b, sd=float(np.std(x[n])), sd_w=float(np.std(P)), mabs=float(np.abs(P).mean()), zero_share=float((x[n] == 0).mean()))
        worst = max(worst, max(abs(have[k] / pr[n][k] - 1) for k in have)); info[n] = dict(block=b, sd=have['sd_w'], mabs=have['mabs'], zero_share=have['zero_share'])
    if worst > 1e-9 or len(idx) != log['n_days']: raise RuntimeError(f"D5's inputs are not reproduced (largest relative difference {worst:.2e}, {len(idx)} days)")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'wb') as f: np.save(f, A)
    os.replace(path + '.tmp', path)
    with open(meta + '.tmp', 'w', encoding='utf-8') as f: json.dump(dict(rows=[f'{n} P' for n in PAIRS] + [f'{n} A' for n in PAIRS], days=len(idx), first=S_START, last=S_END, pairs=info, sources=src), f, indent=1)
    os.replace(meta + '.tmp', meta); print(f"[C3] D5's three demeaned daily series: {len(idx)} days, hashes of the four stored paths ok, D5's logged inputs reproduced (largest relative difference {worst:.1e})"); return A

_SER = {}
def series():
    """({pair: demeaned series}, {pair: the run-1 construction}, {pair: block, sd, mabs})"""
    if not _SER:
        A = np.load(SERIES); A.flags.writeable = False; m = json.load(open(SERIES_META, encoding='utf-8'))
        if A.shape != (6, m['days']) or m['last'] != S_END: raise RuntimeError('cache/c3/d5_series.npy is not the table of 2014-01-01..2025-12-08')
        _SER.update(P={n: A[i] for i, n in enumerate(PAIRS)}, A={n: A[3 + i] for i, n in enumerate(PAIRS)}, info=m['pairs'])
    return _SER['P'], _SER['A'], _SER['info']

# ------------------------------------------------------------------ one path of each kind
def sb_signed(rng, N, block, T_=T):
    """(source days, sign) of one path: the stationary bootstrap with geometric blocks (circular), one random sign per block"""
    new = rng.random(T_) < 1. / max(block, 1.); new[0] = True; at = np.maximum.accumulate(np.where(new, np.arange(T_), 0)); start = rng.integers(0, N, T_); sg = 2. * rng.integers(0, 2, T_) - 1.
    return (start[at] + np.arange(T_) - at) % N, sg[at]

@njit(cache=False)
def _har(u, b1, b5, b22, sd):
    """ln sigma_d^2 around its mean: the HAR cascade of L2.P's world HW on the latent daily variance"""
    y = np.zeros(len(u))
    for t in range(len(u)):
        s5 = 0.; s22 = 0.
        for k in range(1, min(t, 22) + 1):
            if k <= 5: s5 += y[t - k]
            s22 += y[t - k]
        y[t] = (b1 * y[t - 1] if t > 0 else 0.) + b5 * s5 / 5. + b22 * s22 / 22. + sd * u[t]
    return y

def _har_sd():
    """the SD of the stationary law, from the impulse response"""
    e = np.zeros(4000); e[0] = 1.; return float(np.sqrt((_har(e, *HAR) ** 2).sum()))
SD_LNV = _har_sd(); Q90 = 1.2815515655446004 * SD_LNV                                # the top decile of ln sigma_d^2
def ln_var(g): return _har(g.standard_normal(T + BURN), *HAR)[BURN:]

@njit(cache=False)
def _active(u, zero, episode):
    """the on / off days: stationary share of zero days `zero`, active episodes geometric with mean `episode` days"""
    off = 1. / episode; on = off * (1. - zero) / zero; a = np.empty(len(u), np.bool_); s = u[0] >= zero
    for d in range(len(u)):
        if d > 0: s = (u[d] >= off) if s else (u[d] < on)
        a[d] = s
    return a

@njit(cache=False)
def _garch(u):
    e = np.empty(len(u)); h = 1.
    for t in range(len(u)): e[t] = math.sqrt(h) * u[t]; h = .05 + .10 * e[t] ** 2 + .85 * h
    return e

@njit(cache=False)
def _ar(u):
    e = np.empty(len(u)); e[0] = u[0]
    for t in range(1, len(u)): e[t] = .2 * e[t - 1] + math.sqrt(.96) * u[t]
    return e

def vol_day(h): b = h > Q90; return int(b.argmax()) + 1 if b.any() else S.NO_DAY

def world(name, w, a=A_NULL, alt=False):
    """(the 730 daily differences of world w of a type at effect 0, the first day of a top-decile volatility[, the same signs and days on the source
    of D5's run 1]); each world has its own stream, so its series is the same in every unit"""
    c = BY[name]; g = rng_of(a, c['wtype'], MAIN, c['cell'], w)
    if 'zero' in c: act = _active(g.random(T), c['zero'], c['episode']); h = ln_var(g); return np.where(act, np.exp(h / 2) * g.standard_t(4, T) / math.sqrt(2.), 0.), vol_day(h)
    vd = vol_day(ln_var(g))
    if 'pair' in c:
        P, A, info = series(); i, s = sb_signed(g, len(P[c['pair']]), info[c['pair']]['block']); x = P[c['pair']][i] * s; return (x, vd, A[c['pair']][i] * s) if alt else (x, vd)
    if 'rho' in c: return synthetic(1 + g.integers(1 << 62), 2, c['rho'])[1], vd
    d = c['dist']
    if d == 'iid': return g.standard_normal(T), vd
    if d == 't3': return g.standard_t(3, T) / math.sqrt(3.), vd
    if d == 'garch': return _garch(g.standard_normal(T + 500))[500:], vd
    return _ar(g.standard_normal(T)), vd

def synthetic(seed, k, rho):
    """k series at pairwise correlation rho by lib.synthetic on D5's base (the demeaned v7z difference, its block); its float dust is set to 0"""
    import lib
    P, _, info = series(); x = lib.synthetic(P['v7z'], n=T, seed=int(seed), k=k, rho=rho, mean_block=info['v7z']['block']); return np.where(np.abs(x) < 1e-12 * info['v7z']['sd'], 0., x)

def signed_family(g, k, rho):
    """k series at pairwise correlation rho in lib.synthetic's form, each part a sign-flip path of the v7z pair: sqrt(rho) common + sqrt(1 - rho) own"""
    P, _, info = series(); x = P['v7z']; b = info['v7z']['block']; part = lambda: (lambda i, s: x[i] * s)(*sb_signed(g, len(x), b)); z = part(); return np.array([math.sqrt(rho) * z + math.sqrt(1 - rho) * part() for _ in range(k)])

# ------------------------------------------------------------------ each world type's own SD and mean |x|, and the plant
_MOM = {}
def moments(name):
    """(SD, mean |x|) of the type at effect 0: exact for SF, SYN (a double sum over the base) and ZI (closed form); 1 and None for the dense worlds"""
    if name in _MOM: return _MOM[name]
    c = BY[name]
    if 'pair' in c: x = series()[0][c['pair']]; r = math.sqrt(float((x * x).mean())), float(np.abs(x).mean())
    elif 'rho' in c:
        x = series()[0]['v7z']; v, n = np.unique(x - x.mean(), return_counts=True); p = n / n.sum(); u, q = math.sqrt(c['rho']) * v, math.sqrt(1 - c['rho']) * v
        m = float(sum(p[i] * (np.abs(u[i] + q) @ p) for i in range(len(v)))); r = float(x.std()), m
    elif 'zero' in c: s2 = SD_LNV ** 2; r = math.sqrt((1 - c['zero']) * math.exp(s2 / 2)), (1 - c['zero']) * math.exp(s2 / 8) / math.sqrt(2.)      # E|t(4)| = 1, SD sqrt(2)
    else: r = 1., None
    _MOM[name] = r; return r

def level(name, ir, sd=None):
    """the plant that gives the annual IR `ir` on the SD `sd` (None: the type's own marginal SD): c = mu / mean|x| for a zero-inflated world, mu for a dense one"""
    s, m = moments(name); mu = ir * (s if sd is None else sd) / math.sqrt(365.); return mu if m is None else mu / m

def plant(name, X, lev):
    """x + c |x|, c < 1 (beyond it no day stays negative and the world is degenerate), or x + mu"""
    if lev == 0: return X
    if moments(name)[1] is None: return X + lev
    if not abs(lev) < 1: raise ValueError(f'{name}: the proportional plant c = {lev:.3f} is not below 1 (carry.md 3.3 item 1 (c))')
    return X + lev * np.abs(X)

def long_run(mx, ma, days=728):
    """(A, B, C) of a type from its worlds' path means of x and |x| over `days`: Var(sqrt(days) x mean of x + c |x|) = A + 2 B c + C c^2"""
    v = np.cov(np.vstack([mx, ma])) * days; return float(v[0, 0]), float(v[0, 1]), float(v[1, 1])

def long_run_ir(name, lev, abc):
    """the annual IR of a plant on the long-run scale: mean / long-run SD x sqrt(365), what an in-sample fixed-b t x sqrt(365 / days) estimates"""
    m = moments(name)[1]; A, B, C = abc
    if m is None: return lev * math.sqrt(365. / A)
    return lev * m * math.sqrt(365.) / np.sqrt(A + 2 * B * lev + C * lev * lev)

def solve_level(name, ir, abc):
    """the plant with the long-run-scale IR `ir` (either sign); None when no plant below c = 1 in size reaches it"""
    if ir == 0: return 0.
    if moments(name)[1] is None: return ir * math.sqrt(abc[0] / 365.)
    s = 1. if ir > 0 else -1.; f = lambda v: s * long_run_ir(name, s * v, abc); c = np.linspace(0., .999, 1000); y = f(c); k = int(y.argmax()) + 1
    if y[k - 1] < abs(ir): return None
    lo, hi = 0., float(c[k - 1])
    for _ in range(100): mid = .5 * (lo + hi); lo, hi = (mid, hi) if f(mid) < abs(ir) else (lo, mid)
    return s * .5 * (lo + hi)

if __name__ == '__main__': print(__doc__)
