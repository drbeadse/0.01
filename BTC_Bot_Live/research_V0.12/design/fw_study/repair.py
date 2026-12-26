"""FW (F), the repair of the study after its check. Synthetic worlds only; reads research_V0.12 as study.py does; writes only into this folder; registers nothing.

  nice -n 15 python3 -B repair.py run      all stages; every unit is a file in ckpt/, so a restart goes on where it stopped and gives the same result
Then `python3 -B study.py evaluate` puts repair.json and the new rows into results.json and results.csv.

What the check found and what is measured here:
  size    the size of the test alone on 200,000 null worlds per type, with the t of the study (T) and with a t that is corrected for skew (J), for the world types
          that can set the factor and for null types that are skewed to the left; the boundary factors of the rules in RULES
  judge   the statistic J on the judging worlds of study.py (same seeds; the stored T is reproduced), and new judging worlds with skewed days, autocorrelation and episodes
  own     the factor that a record's own in-sample differences ask for (drawn in blocks of 10 days, or of 10 and 90), and the size that is left when it is used
  offs    the factor for a record whose first look is not 28 days after its start
  late    records made at different dates: the levels a rule can hand out (arithmetic) and any false promotion, with a promotion at the earliest and at the worst look
  twf     a two-valued difference per order (TWF)
  thr     the planned-IR thresholds by power.md 5.2's method

J. Johnson (1978), Hall (1992): for a mean 0 and skewness g the t of n days is too high by about g (2 t^2 + 1) / (6 sqrt(n)) on the side away from the tail.
J = min(t, t + g (2 t^2 + 1) / (6 sqrt(n))), g the sample skewness of the days up to the look. J is never above t, so it can only take promotions away.

L. J sees only the skewness of single days. If losses raise the volatility of the days after them, sums of days are skewed although single days are not. h = the third moment about the mean, plus 3 x the
sum over the lags l < 0.1 n of (1 - l / (0.1 n)) x the mean of p q (p + q) for days p, q that are l apart (terms of three different days are left out), over the long-run SD of the t cubed.
L = min(J, t + h (2 t^2 + 1) / (6 sqrt(n))). Stages sizel, tl, xl, ev_l; added after the judged results of 3e, when a further null (LEV) broke 5%.

Rule 3e: 2.25% to HV1-M and 0.75% to each of TFR, CMQ and TFB (0.5% kept for later files, TWF without a share); a promoted record's share passes to the open records of a set that is
closed before the first possible promotion; the statistic is J; the boundaries hold their level on the fourteen types of L2.N and on three skewed ones.
Rule 3i: 3e with the statistic L, its boundaries hold their level on LEV9-3 and LEV97-3 too.

Seeds: 24361222 + k + 100 x class as in study.py, k = 6 size, 7 judging worlds of the new types, 8 own, 9 late, 10 twf, 11 offsets; stream key (20 + law, 0, series)."""
import csv, itertools, json, math, multiprocessing as mp, os, sys, time
import study as Z
import numpy as np
from numba import njit
from scipy import stats as sst
S, W, N = Z.S, Z.W, Z.N; CK = Z.CK; HERE = Z.HERE; LOOKS = S.LOOKS; T_ = S.T_DAYS; Z.WORKERS = 2
K_SIZE, K_XJ, K_OWN, K_LATE, K_TWF, K_OFF = 6, 7, 8, 9, 10, 11; N_SIZE, N_X, CHUNK = 200000, 20000, 5000

# ------------------------------------------------------------------ the t, the skewness of the days (g) and the long-run skewness (h) at the looks, one path at a time
@njit(cache=False)
def _path3(x, looks, t, g, h):
    n_ = looks[-1]; K = len(looks); cs = np.zeros(n_ + 1); c2 = np.zeros(n_ + 1); c3 = np.zeros(n_ + 1); v = np.zeros(K); m = np.zeros(K); v0 = np.zeros(K); q = np.zeros(K)
    for i in range(n_): a = x[i]; cs[i + 1] = cs[i] + a; c2[i + 1] = c2[i] + a * a; c3[i + 1] = c3[i] + a * a * a
    for k in range(K): n = looks[k]; m[k] = cs[n] / n; v0[k] = c2[n] / n - m[k] ** 2; v[k] = v0[k]; q[k] = c3[n] / n - 3 * m[k] * c2[n] / n + 2 * m[k] ** 3
    for k in range(K): g[k] = q[k] / v0[k] ** 1.5 if v0[k] > 1e-18 else 0.
    for l in range(1, int(math.ceil(.1 * n_))):
        A = 0.; B = 0.; pos = l
        for k in range(K):
            n = looks[k]
            if n <= l: continue
            for i in range(pos, n): p = x[i] * x[i - l]; B += p; A += p * (x[i] + x[i - l])
            pos = max(pos, n)
            if l < .1 * n:
                w = 1 - l / (.1 * n); D = (cs[n] - cs[l]) + cs[n - l]; C = (c2[n] - c2[l]) + c2[n - l]; mk = m[k]
                v[k] += 2 * w * (B - mk * D + (n - l) * mk ** 2) / n; q[k] += 3 * w * (A - 4 * mk * B - mk * C + 3 * mk ** 2 * D - 2 * mk ** 3 * (n - l)) / n
    for k in range(K): t[k] = m[k] / math.sqrt(v[k] / looks[k]) if v[k] > 1e-18 else 0.; h[k] = q[k] / v[k] ** 1.5 if v[k] > 1e-18 else 0.
@njit(cache=False)
def _many3(X, looks):
    T = np.empty((len(X), len(looks))); G = np.empty_like(T); H = np.empty_like(T)
    for i in range(len(X)): _path3(X[i], looks, T[i], G[i], H[i])
    return T, G, H
def _many(X, looks): return _many3(X, looks)[:2]
def fix_(T, G, looks): return T + G * (2 * T * T + 1) / (6 * np.sqrt(looks))
def tj(X, looks=LOOKS): T, G = _many(np.ascontiguousarray(X, float), looks); return T, np.minimum(T, fix_(T, G, looks))
def tl(X, looks=LOOKS): T, G, H = _many3(np.ascontiguousarray(X, float), looks); return np.minimum(np.minimum(T, fix_(T, G, looks)), fix_(T, H, looks))

# ------------------------------------------------------------------ null laws outside the fourteen types; mean 0 and SD 1
LAWS = ('QL6', 'QL8', 'EXP', 'LOSS10', 'LOSS5', 'ZIQL', 'QL6AR', 'AR4', 'AR6', 'EP5', 'EP10', 'EP20', 'EP30', 'EP90', 'LOSS2', 'LEV9-3', 'LEV9-7', 'LEV97-3', 'LEV97-7')
LEV = {'LEV9-3': (.9, -.3), 'LEV9-7': (.9, -.7), 'LEV97-3': (.97, -.3), 'LEV97-7': (.97, -.7)}
WHAT = dict(QL6='1 - xi, xi lognormal with mean 1 and log-SD 0.6 (skew -2.3): the QLIKE of a benchmark that forecasts high minus that of a source that forecasts low, at equal expected loss; log-SD = that of the realized variance around its forecast', QL8='the same at log-SD 0.8 (skew -3.7)', EXP='1 - Exp(1) (skew -2)',
            LOSS10='a small gain on 90% of the days, a loss nine times as large on 10% (skew -2.7)', LOSS5='the same with a loss on 5% (skew -4.1)', LOSS2='the same with a loss on 2% (skew -6.9)', ZIQL='ZI-57-10 with the shock of QL6: 57% zero days, active episodes of 10 days, changing volatility, left skew', QL6AR='AR(1) at 0.2 with the shocks of QL6',
            AR4='AR(1) at 0.4', AR6='AR(1) at 0.6', EP5='a mean of +0.15 or -0.15 SD a day in episodes of mean length 5 days, 0 on average', EP10='the same, 10 days', EP20='the same, 20 days', EP30='the same, 30 days', EP90='the same, 90 days', **{n: f'normal shocks, ln(variance) an AR(1) with SD 1 and persistence {p}, whose shock has correlation {r} with the shock of the day before: losses raise the volatility of the days after them (added after the judged results)' for n, (p, r) in LEV.items()})
def ql(z, s): return -(np.exp(s * z - s * s / 2) - 1) / math.sqrt(math.exp(s * s) - 1)
@njit(cache=False)
def _ar1(u, phi):
    x = u.copy(); s = math.sqrt(1 - phi * phi)
    for t in range(1, len(u)): x[t] = phi * x[t - 1] + s * u[t]
    return x
@njit(cache=False)
def _lev(e, u, phi, rho):
    h = 0.; x = np.zeros(len(e)); s = math.sqrt(1 - phi * phi)
    for t in range(len(e)): x[t] = math.exp(h / 2 - .25) * e[t]; h = phi * h + s * (rho * e[t] + math.sqrt(1 - rho * rho) * u[t])
    return x[200:]
def law(n, g):
    if n in LEV: return _lev(g.standard_normal(T_ + 200), g.standard_normal(T_ + 200), *LEV[n])
    if n in ('QL6', 'QL8'): return ql(g.standard_normal(T_), int(n[2]) / 10)
    if n == 'EXP': return 1 - g.exponential(1., T_)
    if n.startswith('LOSS'): p = int(n[4:]) / 100; return np.where(g.random(T_) < p, -(1 - p), p) * (1 + .2 * g.standard_normal(T_)) / math.sqrt(p * (1 - p))
    if n == 'ZIQL': act = W._active(g.random(T_), .57, 10); return np.where(act, np.exp(W.ln_var(g) / 2) * ql(g.standard_normal(T_), .6), 0.)
    if n == 'QL6AR': return _ar1(ql(g.standard_normal(T_), .6), .2)
    if n in ('AR4', 'AR6'): return _ar1(g.standard_normal(T_), int(n[2]) / 10)
    L = int(n[2:]); new = g.random(T_) < 1 / L; new[0] = True; return g.standard_normal(T_) + .15 * (2. * g.integers(0, 2, T_) - 1)[np.cumsum(new) - 1]
def series(n, i, k): return W.world(n, i, a=Z.seed(k))[0] if n in W.BY else law(n, W.rng_of(Z.seed(k), W.W_PAR, 20 + LAWS.index(n), 0, i))

# ------------------------------------------------------------------ units
SIZE_T = ('iid', 't3', 'garch', 'ar02', 'ZI-57-10', 'ZI-70-10', 'QL6', 'QL8', 'EXP', 'LOSS10', 'LOSS5', 'ZIQL', 'QL6AR', 'LOSS2', 'EP30', 'EP90')
XF = {n: (n, n, 0.) for n in ('QL6', 'QL8', 'EXP', 'LOSS10', 'LOSS5', 'LOSS2', 'QL6AR', 'AR4', 'AR6', 'EP5', 'EP10', 'EP20', 'EP30', 'EP90')}; XF.update({n: (n, n, 0.) for n in LEV}); XF.update({'ZIQL, sources QL6': ('ZIQL', 'QL6', 0.), 'iid, sources QL6': ('iid', 'QL6', 0.), 'QL6, corr 0.5': ('QL6', 'QL6', .5)})
XPOWER = ('QL6', 'iid, sources QL6')
LTYPES = ('LEV9-3', 'LEV97-3'); SIZE_L = ('iid', 't3', 'garch', 'ar02', 'ZI-57-10', 'ZI-70-10', 'QL6', 'QL8', 'EXP', *LEV); XL = ('QL6', 'iid, sources QL6', 'LOSS2', 'AR4', 'EP10', 'EP30', *LEV)
def u_sizel(n, a, b): return dict(L=tl(S.dust(np.array([series(n, i, K_SIZE) for i in range(a, b)]))).astype(np.float32))
def u_tl(f, k, lv, a, b):
    """L on the worlds of a judging unit of study.py"""
    X = S.dust(np.array([Z.paths(f, w, k)[0] for w in range(a, b)])); L = np.full((b - a, 5, lv, S.K), np.nan, np.float32)
    for i in range(lv):
        Y = Z.planted(f, X, i)
        for j in range(5): L[:, j, i] = tl(Y[:, j])
    return dict(L=L)
def u_size(n, a, b): T, J = tj(S.dust(np.array([series(n, i, K_SIZE) for i in range(a, b)]))); return dict(T=T.astype(np.float32), J=J.astype(np.float32))
def u_tj(f, k, lv, a, b):
    """J on the worlds of a judging unit of study.py; `diff` the largest difference from the stored T"""
    X = S.dust(np.array([Z.paths(f, w, k)[0] for w in range(a, b)])); J = np.full((b - a, 5, lv, S.K), np.nan, np.float32); T = J.copy()
    for i in range(lv):
        Y = Z.planted(f, X, i)
        for j in range(5):
            if not np.isnan(Y[0, j]).any(): T[:, j, i], J[:, j, i] = tj(Y[:, j])
    old = np.load(Z.path((f"{'j' if k == Z.K_JUDGE else 'm'}_{Z.safe(f)}_{a:05d}",)))['T']; assert (np.isnan(old) == np.isnan(T)).all(); return dict(J=J, diff=np.nanmax(np.abs(old - T)))
def x_paths(f, a, b):
    m, s, rho = XF[f]; n = b - a; X = np.empty((n, 5, T_)); vd = np.empty(n, int)
    for i, w in enumerate(range(a, b)):
        for j in range(5): X[i, j] = series(m if j == 0 else s, 6 * w + j, K_XJ)
        g = W.rng_of(Z.seed(K_XJ), W.W_PAR, 40, 0, w); vd[i] = W.vol_day(W.ln_var(g))
        if rho: X[i] = math.sqrt(rho) * series(s, 6 * w + 5, K_XJ)[None] + math.sqrt(1 - rho) * X[i]
    return S.dust(X), vd
def u_xl(f, lv, a, b): X, vd = x_paths(f, a, b); return dict(L=np.array([[tl(X[:, j] + Z.MULT[i] * Z.THR[j] / math.sqrt(365.)) for i in range(lv)] for j in range(5)]).transpose(2, 0, 1, 3).astype(np.float32))
def u_x(f, lv, a, b):
    n = b - a; X, vd = x_paths(f, a, b); o = {k: np.full((n, 5, lv, S.K), np.nan, np.float32) for k in 'TJQ'}; kd = np.full((n, 5, lv), S.NO_DAY, np.int16)
    for i in range(lv):
        for j in range(5): Y = X[:, j] + Z.MULT[i] * Z.THR[j] / math.sqrt(365.); o['T'][:, j, i], o['J'][:, j, i] = tj(Y); s_ = np.cumsum(Y, 1)[:, LOOKS - 1]; v = np.cumsum(Y * Y, 1)[:, LOOKS - 1]; o['Q'][:, j, i] = np.where(v > 0, s_ / np.sqrt(np.maximum(v, 1e-300)), 0.); kd[:, j, i] = S.kill_day(-Y)
    return dict(o, kill=kd, vd=vd)
Z.KIND.update(size=u_size, tj=u_tj, x=u_x, sizel=u_sizel, tl=u_tl, xl=u_xl)
def units(stage):
    if stage == 'size': return [(f'size_{n}_{a:06d}', 'size', (n, a, b)) for n in SIZE_T for a, b in Z.ch(N_SIZE, CHUNK)]
    if stage == 'tj': return [(u[0].replace('j_', 'tj_j_', 1) if u[0][0] == 'j' else 'tj_' + u[0], 'tj', u[2]) for u in Z.units('judge')]
    if stage == 'sizel': return [(f'sizel_{n}_{a:06d}', 'sizel', (n, a, b)) for n in SIZE_L for a, b in Z.ch(N_SIZE, CHUNK)]
    if stage == 'tl': return [('tl_' + u[0], 'tl', u[2]) for u in Z.units('judge') if u[2][0] in Z.POWER_FAM and u[2][1] == Z.K_JUDGE]
    if stage == 'xl': return [('xl' + u[0][1:], 'xl', u[2]) for u in units('x') if u[2][0] in XL]
    return [(f"x_{f.replace(', ', '-').replace(' ', '_')}_{a:05d}", 'x', (f, 3 if f in XPOWER else 1, a, b)) for f in XF for a, b in Z.ch(N_X, 500)]
def run_units(stage):
    us = units(stage); todo = [u for u in us if not os.path.exists(Z.path(u))]; Z.say(f'repair {stage}: {len(us)} units, {len(todo)} to do'); c = 0.
    if todo:
        W.series(); tj(np.random.default_rng(0).standard_normal((2, T_))); law('AR4', np.random.default_rng(0)); law('LEV9-3', np.random.default_rng(0)); W.world('garch', 0); W.world('ar02', 0); W.world('ZI-57-10', 0)
        if stage in ('tj', 'tl'): [Z.mean_abs(f, 1) for f in Z.FAM if f not in Z.STRESS]
        with mp.get_context('fork').Pool(Z.WORKERS, maxtasksperchild=400) as pool:
            for i, (n, s) in enumerate(pool.imap_unordered(Z.work, todo)):
                c += s
                if i % 300 == 299: Z.say(f'  repair {stage} {i + 1} of {len(todo)}, {c / 3600:.3f} core-hours of this stage')
        ledger(stage, c)
def ledger(stage, c, once=False):
    p = os.path.join(HERE, 'fix', 'ledger.json'); d = json.load(open(p)) if os.path.exists(p) else {}; d[stage] = (0. if once else d.get(stage, 0.)) + c / 3600; json.dump(d, open(p, 'w'), indent=1); Z.say(f"repair {stage}: {c / 3600:.3f} core-hours, {sum(d.values()):.3f} in the repair")

# ------------------------------------------------------------------ shares, levels and boundaries
SH_OLD = Z.A0; SH_E = np.array([.0225, 0., .0075, .0075, .0075]); ALL = [tuple((m >> j) & 1 for j in range(5)) for m in range(1, 32)]
SKEW3 = ('QL6', 'QL8', 'EXP'); FOURTEEN = tuple(W.BY)
def need(share):
    """every level that point 3 can produce with these shares: every set of made records, every set of promoted ones; and the levels when the shares are given to the made records alone"""
    L = set()
    for made in ALL:
        if (np.array(made, bool) & (share > 0)).any():
            for rel in (False, True): L |= Z.levels_of(Z.split_levels(made, share=share, release=rel))
    return L
_S = {}
def sized(n, stat):
    """the statistic at the 26 looks on the null worlds of a type: 200,000 of the size stage, or study.py's 40,000 (T only) for the eight types that stay far below their level"""
    if (n, stat) not in _S and stat == 'L' and n in SIZE_L: _S[n, stat] = Z.load([u for u in units('sizel') if u[2][0] == n], ('L',))['L']
    if (n, stat) not in _S: _S[n, stat] = Z.load([u for u in units('size') if u[2][0] == n], (stat,))[stat] if n in SIZE_T else Z.null_T(n, ('T',))['T']
    return _S[n, stat]
def least(m, a): k = int(math.floor(a * len(m) + 1e-9)); return max(1., (math.floor(float(np.partition(m, len(m) - k - 1)[len(m) - k - 1]) * 1e6) + 1) / 1e6) if (m >= 1).mean() > a else 1.
def calibrate(stat, types, levels):
    """study.py's rule at any number of worlds: per level the smallest factor >= 1 at which the test alone passes in at most `level` of the null worlds of every type; a smaller level never gets a
    lower boundary. To pass: the statistic is at or above the boundary at a look from day 196 on (no volatility day, no stop); no earlier look can promote. For these types the factor over all 26 looks
    is the same number (`factor_all_looks`), as L2.N counts it. For the eight types without a size stage the T is used, which is never below J"""
    out = {}; prev = None
    for a in sorted(levels, reverse=True):
        b = Z.nominal(a); fac = {}; rate = {}; whole = {}
        for n in types: r_ = sized(n, stat) / b[None].astype(np.float32); m = r_[:, Z.KF:].max(1); rate[n] = float((m >= 1).mean()); fac[n] = least(m, a); whole[n] = least(r_.max(1), a)
        f = max(fac.values()); w = max(fac, key=fac.get)
        if prev is not None and (f * b < prev).any(): f = float(np.ceil((prev / b).max() * 1e6) / 1e6)
        prev = f * b; out[f'{a:.10f}'] = dict(level=a, factor=f, factor_all_looks=max(whole.values()), worst=w, factor_per_type=fac, size_over_level_at_factor_1={n: r / a for n, r in rate.items()})
    return out
CF = os.path.join(HERE, 'fix', 'boundaries.json')
def boundaries():
    if os.path.exists(CF): return json.load(open(CF, encoding='utf-8'))
    c = time.process_time(); L = need(SH_OLD) | need(SH_E); d = dict(e=calibrate('J', FOURTEEN + SKEW3, L), text=calibrate('T', FOURTEEN, need(SH_OLD)), skew=calibrate('T', FOURTEEN + ('QL6', 'EXP'), need(SH_OLD)), J_fourteen_types=calibrate('J', FOURTEEN, L)); _S.clear()
    json.dump(d, open(CF + '.tmp', 'w', encoding='utf-8'), indent=1); os.replace(CF + '.tmp', CF); ledger('boundaries', time.process_time() - c); return d
def boundaries_l():
    p = CF.replace('.json', '_l.json')
    if os.path.exists(p): return json.load(open(p, encoding='utf-8'))
    c = time.process_time(); d = calibrate('L', FOURTEEN + SKEW3 + LTYPES, need(SH_OLD) | need(SH_E)); _S.clear(); json.dump(d, open(p + '.tmp', 'w', encoding='utf-8'), indent=1); os.replace(p + '.tmp', p); ledger('boundaries_l', time.process_time() - c, True); return d
def bound(cal, which='factor_all_looks'):
    """the boundaries of a table; the rules below were run with the factors over all 26 looks, which are at most 0.00001 (3e, 3f) above the ones from day 196 on"""
    d = {round(v['level'], 10): v[which] * Z.nominal(v['level']) for v in cal.values()}; return lambda a: d[round(float(a), 10)]

NEW = dict(e='3e split without TWF, set of records closed, t corrected for skew', f='3f as 3e, TWF keeps its share', nofut='3e without the futility stop', text='3g 3c with the boundaries its text ordered (200,000 worlds, fourteen types)', skew='3h 3c with the boundaries raised for skewed days (t not corrected)', rel='3e shared over the records that exist',
           l='3i 3e with the skew between days as well', lnofut='3i without the futility stop', lrel='3i shared over the records that exist', lf='3k 3i, TWF keeps its share')
def rules_new(cal, made=Z.EVERY, reduced=False):
    J = bound(cal['e']); r = {NEW['rel']: dict(BT=Z.table(Z.split_levels(made, share=SH_E, release=True), J), now=True, stat='J')}
    if reduced: return r
    e = Z.table(Z.split_levels(made, share=SH_E), J)
    return {NEW['e']: dict(BT=e, now=True, stat='J'), NEW['f']: dict(BT=Z.table(Z.split_levels(made), J), now=True, stat='J'), NEW['nofut']: dict(BT=e, now=True, nofut=True, stat='J'), NEW['text']: dict(BT=Z.table(Z.split_levels(made), bound(cal['text'])), now=True, stat='T'), NEW['skew']: dict(BT=Z.table(Z.split_levels(made), bound(cal['skew'])), now=True, stat='T')}

def rules_l(cal, made=Z.EVERY, reduced=False):
    B = bound(cal, 'factor'); r = {NEW['lrel']: dict(BT=Z.table(Z.split_levels(made, share=SH_E, release=True), B), now=True, stat='L')}
    if reduced: return r
    e = Z.table(Z.split_levels(made, share=SH_E), B); return {NEW['l']: dict(BT=e, now=True, stat='L'), NEW['lnofut']: dict(BT=e, now=True, nofut=True, stat='L'), NEW['lf']: dict(BT=Z.table(Z.split_levels(made), B), now=True, stat='L')}

# ------------------------------------------------------------------ the rules on the judging worlds, scored by study.py's own functions
def rows_of(f, d, R, mk, made, scen, mult=(1, 2)):
    out = []; on = np.array(made, bool)
    for rn, r in R.items():
        Y = d[r.get('stat', 'T')]
        for sn, s in scen.items():
            s = np.array(s); eff = s.astype(bool)
            if (eff & ~on).any(): continue
            for i in ((0,) if sn == 'none' else mult):
                ix = s * i; q = slice(None) if sn == 'none' else slice(0, d['n']); T = Y[q][:, np.arange(5), ix].astype(float); kl = d['kill'][q][:, np.arange(5), ix]; vd = d['vd'][q]; E = Z.loge(d['Q'][q][:, np.arange(5), ix], r['spec']) if r.get('spec') is not None else None
                for full in (False, True): dn, at = Z.programme(T, vd, r, made, E, kl if full else None); out.append(dict(family=f, made=mk, rule=rn, real=sn, effect=Z.MULT[i], stops=full, worlds=len(T), **Z.score(dn, at, eff)))
    return out
def merged(f):
    """the judging worlds of study.py with J beside; the further null worlds stand after the first d['n'], at effect 0 only"""
    us = [u for u in Z.units('judge') if u[2][0] == f]; a = [u for u in us if u[2][1] == Z.K_JUDGE]; b = [u for u in us if u[2][1] == Z.K_MORE]; o = Z.load(a, ('T', 'kill', 'vd')); o['J'] = np.concatenate([np.load(Z.path(('tj_' + u[0],)))['J'] for u in a]); o['n'] = len(o['T'])
    if b:
        m = Z.load(b, ('T', 'kill', 'vd')); m['J'] = np.concatenate([np.load(Z.path(('tj_' + u[0],)))['J'] for u in b])
        for k in ('T', 'J', 'kill'): e = np.repeat(m[k][:, :, :1], o[k].shape[2], 2); o[k] = np.concatenate([o[k], e])
        o['vd'] = np.concatenate([o['vd'], m['vd']])
    return o
def ev(f):
    p = os.path.join(CK, f"fx_{Z.safe(f).replace(', ', '-').replace(' ', '_')}.json")
    if os.path.exists(p): return json.load(open(p, encoding='utf-8'))
    t = time.process_time(); cal = boundaries()
    if f in XF:
        d = Z.load([u for u in units('x') if u[2][0] == f], ('T', 'J', 'Q', 'kill', 'vd')); d['n'] = 8000; tn = json.load(open(Z.TF, encoding='utf-8')); keep = lambda k: k.split(' ')[0] in ('0', '1a', '1c', '1d', '2a', '2b', '3a', '3c', '4', '6b')
        R = {k: v for k, v in Z.rules(tn).items() if keep(k)}; R.update(rules_new(cal)); o = rows_of(f, d, R, 'every slot', Z.EVERY, {k: Z.SCEN[k] for k in (('none', 'HV1-M', 'one source') if f in XPOWER else ('none',))})
    else:
        d = merged(f); o = rows_of(f, d, rules_new(cal), 'every slot', Z.EVERY, {'none': Z.SCEN['none']} if f in Z.STRESS else Z.SCEN)
        if f in Z.POWER_FAM: o += rows_of(f, d, rules_new(cal, (1, 0, 0, 0, 0), True), 'HV1-M alone', (1, 0, 0, 0, 0), {k: Z.SCEN[k] for k in ('none', 'HV1-M')}) + rows_of(f, d, rules_new(cal, (0, 0, 1, 0, 0), True), 'one source alone', (0, 0, 1, 0, 0), {k: Z.SCEN[k] for k in ('none', 'one source')})
    json.dump(dict(cpu=time.process_time() - t, rows=o), open(p + '.tmp', 'w', encoding='utf-8')); os.replace(p + '.tmp', p); return json.load(open(p, encoding='utf-8'))

def merged_l(f):
    if f in XF: d = Z.load([u for u in units('x') if u[2][0] == f], ('kill', 'vd')); d['L'] = Z.load([u for u in units('xl') if u[2][0] == f], ('L',))['L']; d['n'] = 8000; return d
    d = Z.load([u for u in Z.units('judge') if u[2][0] == f and u[2][1] == Z.K_JUDGE], ('kill', 'vd')); d['L'] = Z.load([u for u in units('tl') if u[2][0] == f], ('L',))['L']; d['n'] = len(d['L']); return d
def ev_l(f):
    """rule 3i where its power or a new null is asked for; everywhere else its false promotions are among those of 3e, because L <= J and its boundaries are not lower"""
    p = os.path.join(CK, f"lx_{Z.safe(f).replace(', ', '-').replace(' ', '_')}.json")
    if os.path.exists(p): return json.load(open(p, encoding='utf-8'))
    t = time.process_time(); cal = boundaries_l(); d = merged_l(f); ks = ('none', 'HV1-M', 'one source') if f in XPOWER else ('none',) if f in XF else tuple(Z.SCEN); o = rows_of(f, d, rules_l(cal), 'every slot', Z.EVERY, {k: Z.SCEN[k] for k in ks})
    if f in Z.POWER_FAM: o += rows_of(f, d, rules_l(cal, (1, 0, 0, 0, 0), True), 'HV1-M alone', (1, 0, 0, 0, 0), {k: Z.SCEN[k] for k in ('none', 'HV1-M')}) + rows_of(f, d, rules_l(cal, (0, 0, 1, 0, 0), True), 'one source alone', (0, 0, 1, 0, 0), {k: Z.SCEN[k] for k in ('none', 'one source')})
    q = d['L'][:, :, 0].reshape(-1, S.K); size = {f'{a:g}': dict(size_over_level=float(z / a), se=float(math.sqrt(z * (1 - z) / len(q)) / a)) for a in (.0225, .0075) for z in [(q[:, Z.KF:] >= bound(cal, 'factor')(a)[Z.KF:]).any(1).mean()]}
    json.dump(dict(cpu=time.process_time() - t, rows=o, size=size), open(p + '.tmp', 'w', encoding='utf-8')); os.replace(p + '.tmp', p); return json.load(open(p, encoding='utf-8'))

def slow_e(T, vd, kill, C, full):
    """one world of rule 3e or 3i from the words of the text alone (no level function of study.py, no table)"""
    share = {'HV1-M': 2.25, 'TFR': .75, 'CMQ': .75, 'TFB': .75}; name = ['HV1-M', 'TWF', 'TFR', 'CMQ', 'TFB']; promoted = {}; stopped = set()
    lev = lambda r: share[r] * sum(share.values()) / sum(v for q, v in share.items() if q not in promoted) / 100
    for k in range(6, 26):
        while LOOKS[k] >= vd:
            new = [r for r in share if r not in promoted and r not in stopped and not (full and kill[name.index(r)] <= LOOKS[k]) and T[name.index(r), k] >= C(lev(r))[k]]
            if not new: break
            promoted.update({r: k for r in new})
        if full and 12 <= k < 25:
            I = LOOKS[k] / 728; gone = {r for r in share if r not in promoted and T[name.index(r), k] < C(lev(r))[k] and 1 - sst.norm.cdf((C(lev(r))[25] - T[name.index(r), k] / math.sqrt(I)) / math.sqrt(1 - I)) < .10}; stopped |= gone
    return {name.index(r): k for r, k in promoted.items()}
def check(stat='J'):
    J = stat == 'J'; C = bound(boundaries()['e']) if J else bound(boundaries_l(), 'factor'); R = rules_new(boundaries())[NEW['e']] if J else rules_l(boundaries_l())[NEW['l']]; n = bad = prom = 0
    for f in ('iid|0', 'ZI-57-10|0', 'ar02|mirror' if J else 'ar02|0'):
        d = merged(f) if J else merged_l(f)
        for sc in ((0, 0, 0, 0, 0), (1, 0, 1, 1, 0), (2, 2, 2, 2, 2)):
            q = slice(0, 400); T = d[stat][q][:, np.arange(5), np.array(sc)].astype(float); kl = d['kill'][q][:, np.arange(5), np.array(sc)]; vd = d['vd'][q]
            for full in (False, True):
                dn, at = Z.programme(T, vd, R, Z.EVERY, None, kl if full else None)
                for w in range(len(T)): s = slow_e(T[w], vd[w], kl[w], C, full); n += 1; prom += len(s); bad += {int(j): int(at[w, j]) for j in np.flatnonzero(dn[w])} != s
    return dict(worlds=n, promotions=prom, differ=bad)

# ------------------------------------------------------------------ a record's own in-sample differences as a null
@njit(cache=False)
def _boot(x, new, start):
    n, T = new.shape; N = len(x); out = np.empty((n, T))
    for i in range(n):
        p = 0
        for t in range(T): p = start[i, t] if t == 0 or new[i, t] else (p + 1) % N; out[i, t] = x[p]
    return out
OWN = ('iid', 'QL6', 'ZIQL', 'LOSS10', 'LOSS2', 'EP30', 'EP90'); OWN_LEVELS = (.0225, .0075); BLOCKS = (10, 90); N_IN, N_BOOT, DAYS_IN = 24, 20000, 2899
def own_unit(a):
    """the factor that one simulated in-sample record of 2,899 days asks for: its centred differences drawn in blocks (stationary bootstrap, mean block 10 and 90 days), 20,000 paths each"""
    n, i = a; p = os.path.join(CK, f'own2_{n}_{i:02d}.json')
    if os.path.exists(p): return json.load(open(p))
    c = time.process_time(); x = np.concatenate([series(n, 4 * i + q, K_OWN) for q in range(4)])[:DAYS_IN]; x = x - x.mean() * np.abs(x) / np.abs(x).mean() if n == 'ZIQL' else x - x.mean(); g = W.rng_of(Z.seed(K_OWN), W.W_SF, 20 + LAWS.index(n) if n in LAWS else 19, i); f = {}
    for bl in BLOCKS:
        m = {lv: [] for lv in OWN_LEVELS}
        for _ in range(N_BOOT // 2000):
            J = tj(_boot(x, g.random((2000, T_)) < 1 / bl, g.integers(0, len(x), (2000, T_))))[1][:, Z.KF:]
            for lv in OWN_LEVELS: m[lv].append((J / Z.nominal(lv)[Z.KF:]).max(1))
        f.update({f'{bl}|{lv:g}': least(np.concatenate(m[lv]), lv) for lv in OWN_LEVELS})
    o = dict(law=n, i=i, factor=f, cpu=time.process_time() - c); json.dump(o, open(p, 'w')); return o
def own():
    cal = boundaries()['e']; [Z.nominal(a) for a in OWN_LEVELS]; tj(np.zeros((2, T_)) + np.arange(T_)); _boot(np.arange(5.), np.zeros((1, 9), bool), np.zeros((1, 9), int)); W.world('iid', 0); todo = [(n, i) for n in OWN for i in range(N_IN) if not os.path.exists(os.path.join(CK, f'own2_{n}_{i:02d}.json'))]
    with mp.get_context('fork').Pool(Z.WORKERS) as pool: pool.map(own_unit, todo, chunksize=1)
    r = [own_unit((n, i)) for n in OWN for i in range(N_IN)]; out = {}
    for n in OWN:
        for lv in OWN_LEVELS:
            f0 = cal[f'{lv:.10f}']['factor']; m = (sized(n, 'J')[:, Z.KF:] / Z.nominal(lv)[None, Z.KF:].astype(np.float32)).max(1); o = out[f'{n}|{lv:g}'] = dict(factor_of_the_types=f0, size_over_level_without_own=float((m >= f0).mean() / lv))
            for lab, bs in (('block 10', (10,)), ('blocks 10 and 90', BLOCKS)):
                F = np.array([max([f0] + [x['factor'][f'{b}|{lv:g}'] for b in bs]) for x in r if x['law'] == n]); s = np.array([(m >= f).mean() for f in F]) / lv; o[lab] = dict(factor_mean=float(F.mean()), factor_highest=float(F.max()), size_over_level_mean=float(s.mean()), size_over_level_lowest=float(s.min()), size_over_level_highest=float(s.max()))
    _S.clear(); ledger('own2', sum(x['cpu'] for x in r), True); return out

def ownl_unit(a):
    """as own_unit, for L with blocks of 10 days"""
    n, i = a; p = os.path.join(CK, f'ownl_{n}_{i:02d}.json')
    if os.path.exists(p): return json.load(open(p))
    c = time.process_time(); x = np.concatenate([series(n, 4 * i + q, K_OWN) for q in range(4)])[:DAYS_IN]; x = x - x.mean(); g = W.rng_of(Z.seed(K_OWN), W.W_SF, 20 + LAWS.index(n) if n in LAWS else 19, i); m = {lv: [] for lv in OWN_LEVELS}
    for _ in range(N_BOOT // 2000):
        L = tl(_boot(x, g.random((2000, T_)) < .1, g.integers(0, len(x), (2000, T_))))[:, Z.KF:]
        for lv in OWN_LEVELS: m[lv].append((L / Z.nominal(lv)[Z.KF:]).max(1))
    o = dict(law=n, i=i, factor={f'{lv:g}': least(np.concatenate(m[lv]), lv) for lv in OWN_LEVELS}, cpu=time.process_time() - c); json.dump(o, open(p, 'w')); return o
def ownl(laws=('iid', 'LOSS2', 'LEV97-7')):
    cal = boundaries_l(); [Z.nominal(a) for a in OWN_LEVELS]; todo = [(n, i) for n in laws for i in range(N_IN)]; out = {}
    with mp.get_context('fork').Pool(Z.WORKERS) as pool: r = pool.map(ownl_unit, todo, chunksize=1)
    for n in laws:
        Y = sized(n, 'L') if n in SIZE_L else merged_l(n)['L'][:, :, 0].reshape(-1, S.K)
        for lv in OWN_LEVELS: f0 = cal[f'{lv:.10f}']['factor']; m = (Y[:, Z.KF:] / Z.nominal(lv)[None, Z.KF:].astype(np.float32)).max(1); F = np.array([max(f0, x['factor'][f'{lv:g}']) for x in r if x['law'] == n]); s = np.array([(m >= f).mean() for f in F]) / lv; out[f'{n}|{lv:g}'] = dict(factor_of_the_types=f0, size_over_level_without_own=float((m >= f0).mean() / lv), factor_mean=float(F.mean()), factor_highest=float(F.max()), size_over_level_mean=float(s.mean()), size_over_level_highest=float(s.max()))
    _S.clear(); ledger('ownl', sum(x['cpu'] for x in r), True); return out
def subset():
    """the promotions of 3i that 3e does not make, on the same worlds (the argument: L <= J, boundaries not lower, a level never falls when a promotion is added)"""
    a, b = rules_new(boundaries())[NEW['e']], rules_l(boundaries_l())[NEW['l']]; n = more = 0
    for f in Z.POWER_FAM:
        d = merged_l(f); J = merged(f)['J'][:d['n']]
        for sc in ((0, 0, 0, 0, 0), (1, 0, 1, 0, 0), (2, 2, 2, 2, 2)):
            ix = (slice(None), np.arange(5), np.array(sc)); kl = d['kill'][ix]
            for full in (False, True): p, q = (Z.programme(Y[ix].astype(float), d['vd'], r, Z.EVERY, None, kl if full else None)[0] for Y, r in ((J, a), (d['L'], b))); n += int(q.sum()); more += int((q & ~p).sum())
    return dict(promotions_of_3i=n, not_among_those_of_3e=more)

# ------------------------------------------------------------------ a record whose first look is not 28 days after its start
def off_unit(a):
    n, d0, i, B = a; days = np.arange(d0, T_ + 1, 28); days = days[days >= 14]; J = tj(S.dust(np.array([series(n, q, K_SIZE) for q in range(i, i + CHUNK)])), days)[1]; return n, d0, [(J / b).max(1) for b in B]
def offs(n_=100000):
    p = os.path.join(CK, 'offs.json')
    if os.path.exists(p): return json.load(open(p))
    c = time.process_time(); cal = boundaries()['e']; out = {}; lv = (.0225, .0075, .045, .01125); B = {d: [np.where(np.isfinite(b), b, 1e9) for b in (Z.P.record_boundaries(d, a, 1.)[1] for a in lv)] for d in (1, 14, 21)}; N._Q.clear(); c = time.process_time() - c; tj(np.zeros((2, T_)) + np.arange(T_)); t0 = os.times()
    with mp.get_context('fork').Pool(Z.WORKERS) as pool: r = pool.map(off_unit, [(n, d, i, B[d]) for d in B for n in ('iid', 'ar02', 'QL8', 'EXP') for i in range(0, n_, CHUNK)], chunksize=1)
    t1 = os.times(); ledger('offs', c + t1.children_user - t0.children_user + t1.children_system - t0.children_system)
    for d in B:
        for j, a in enumerate(lv):
            o = out[f'first look on day {d}|{a:g}'] = dict(factor_of_a_start_28_days_before=cal[f'{a:.10f}']['factor'])
            for n in ('iid', 'ar02', 'QL8', 'EXP'): m = np.concatenate([x[2][j] for x in r if x[0] == n and x[1] == d]); o[n] = dict(factor_needed=max(1., float(np.sort(m)[::-1][int(a * len(m))])), size_over_level=float((m >= o['factor_of_a_start_28_days_before']).mean() / a))
    json.dump(out, open(p, 'w'), indent=1); return out

# ------------------------------------------------------------------ records made at different dates
def level(rule, a, j, made_now, made_then, closed, h):
    """the level of the open null record j after the real record h was promoted: 'literal' the shares of all made records count at any time; 'made before the promotion' the share of h goes to
    the records that existed then; 'closed set' it goes to the records that existed on the closing date. a: shares; the sets are tuples of record numbers"""
    to = {'literal': made_now, 'made before the promotion': made_then, 'closed set': closed}[rule]; to = [q for q in to if q != h]; return a[j] + (a[h] * a[j] / sum(a[q] for q in to) if j in to else 0.)
def late_arithmetic():
    """the most that the levels of the null records can add up to, when one real record is promoted at the date that is worst for each of them (this bounds the chance of a false promotion under any dependence)"""
    out = {}
    for lab, a in (('3c shares (TWF, TFR, CMQ, TFB 0.5625% each)', [2.25, .5625, .5625, .5625, .5625]), ('3e shares (TFR, CMQ, TFB 0.75% each)', [2.25, .75, .75, .75])):
        n = len(a); src = range(1, n)
        for rule in ('literal', 'made before the promotion', 'closed set'):
            worst = {}
            for K0 in range(1, n):                                                 # records 1 .. K0 exist when the set is closed, the others are made one after another later
                mx = [0.] * n; one = 0.
                for th in range(K0, n):                                            # h promoted when records 1 .. th exist
                    seq = [max(level(rule, a, j, [0, *range(1, u + 1)], [0, *range(1, th + 1)], [0, *range(1, K0 + 1)], 0) for u in range(max(j, th), n)) for j in src]; one = max(one, sum(seq)); mx[1:] = [max(x, y) for x, y in zip(mx[1:], seq)]
                worst[f'{K0} source(s) made first'] = dict(sum_when_the_promotion_date_is_the_same_for_all=round(one, 4), sum_at_the_worst_date_for_each=round(sum(mx), 4))
            out[f'{lab}|{rule}'] = worst
    return out
@njit(cache=False)
def _late(TT, start, th, B, lev):
    """any false promotion of the open nulls when h is promoted on day th: lev[j, made count] the boundary row of null j when `made` nulls exist; B rows x looks; row 0 the own share"""
    n = len(start)
    for j in range(n):
        for k in range(6, 26):
            day = start[j] + 28 * (k + 1); made = 0
            for q in range(n): made += start[q] < day
            r = lev[j, made] if day >= th else 0
            if TT[j, k] >= B[r, k]: return True
    return False
def late_unit(a):
    b, cases, B = a; g = W.rng_of(Z.seed(K_LATE), W.W_PAR, 0, 0, b); X = g.standard_normal((1000, 4, T_)); T = np.array([tj(x)[0] for x in X]); R = np.zeros((len(cases), 2))
    for i, (start, rule, lev_of) in enumerate(cases):
        ths = [28 * (k + 1) for k in range(6, 26)]
        for w in range(1000): f = [_late(T[w, :len(start)], start, th, B, lev_of[th]) for th in ths]; R[i, 0] += f[0]; R[i, 1] += any(f)
    return R
def late(n_=40):
    p = os.path.join(CK, 'late.json')
    if os.path.exists(p): return json.load(open(p))
    c = time.process_time(); rows = [None]; ix = {}; cases = []; names = []; Lv = set(); spec = []
    for lab, a in (('3c shares', [2.25, .5625, .5625, .5625, .5625]), ('3e shares', [2.25, .75, .75, .75])):
        n = len(a) - 1
        for st in ((0,) * n, (0, 196, 364, 532)[:n], (0, 728, 728, 728)[:n], (0, 728, 1456, 2184)[:n]):      # the second: the real record can be promoted before, between and after the later starts
            for rule in ('literal', 'made before the promotion', 'closed set'):
                lv = {}
                for th in [28 * (k + 1) for k in range(6, 26)]:
                    M = np.zeros((n, n + 1))
                    for j in range(n):
                        for made in range(1, n + 1):
                            order = np.argsort(st, kind='stable') + 1; now = [0] + list(order[:made]); then = [0] + [q for q in range(1, n + 1) if st[q - 1] < th]; cl = [0] + [q for q in range(1, n + 1) if st[q - 1] < 196]
                            if j + 1 in now: M[j, made] = level(rule, a, j + 1, now, then, cl, 0) / 100
                    lv[th] = M; Lv |= {round(float(x), 10) for x in M.ravel() if x > 0}
                spec.append((lab, a[1] / 100, st, rule, lv)); Lv.add(round(a[1] / 100, 10))
    T0 = sized('iid', 'T'); f = {}; prev = None                                     # the boundaries that make the test exact on iid days
    for a in sorted(Lv, reverse=True): b = Z.nominal(a); m = (T0 / b[None].astype(np.float32)).max(1); b = b * max(1., float(np.sort(m)[::-1][int(a * len(m))])); b = b if prev is None else np.maximum(b, prev); prev = b; f[a] = b
    _S.clear(); out = {}; L = sorted(f); B = np.array([f[a] for a in L]); row = {a: i for i, a in enumerate(L)}
    for own_ in sorted({s[1] for s in spec}):
        sp = [s for s in spec if s[1] == own_]; BB = np.vstack([f[round(own_, 10)][None], B]); cs = [(np.array(s[2]), s[3], {th: np.array([[row.get(round(float(x), 10), -1) + 1 for x in r] for r in M]) for th, M in s[4].items()}) for s in sp]; _late(np.zeros((1, 26)), np.zeros(1, int), 196, BB, np.zeros((1, 2), int)); t0 = os.times()
        with mp.get_context('fork').Pool(Z.WORKERS) as pool: R = sum(pool.map(late_unit, [(b, cs, BB) for b in range(n_)], chunksize=1))
        t1 = os.times(); c -= t1.children_user - t0.children_user
        for s, x in zip(sp, R): q = x / (1000 * n_); out[f'{s[0]}|starts {s[2]}|{s[3]}'] = dict(any_false_promotion_on_day_196=q[0], se_196=math.sqrt(q[0] * (1 - q[0]) / (1000 * n_)), any_false_promotion_at_the_worst_look=q[1], se_worst=math.sqrt(q[1] * (1 - q[1]) / (1000 * n_)))
    ledger('late', time.process_time() - c); json.dump(out, open(p, 'w'), indent=1); return out

# ------------------------------------------------------------------ TWF: a two-valued difference per order
def twf(n_=40000, rate=.28):
    p = os.path.join(CK, 'twf.json')
    if os.path.exists(p): return json.load(open(p))
    c = time.process_time(); bT = bound(boundaries()['text'])(.005625); bJ = bound(boundaries()['e'])(.005625); out = {}
    for li, law_ in enumerate(('normal', 'fill 0.7', 'fill 0.8', 'fill 0.9', 'fill 0.9, the other way')):
        g = W.rng_of(Z.seed(K_TWF), W.W_PAR, li, 0, 0); h = np.zeros(2)
        for _ in range(n_):
            cnt = np.searchsorted(np.cumsum(g.exponential(1 / rate, 420)), LOOKS, side='right'); n = cnt[-1]
            if law_ == 'normal': x = g.standard_normal(n)
            else: q = float(law_[5:8]); x = ((g.random(n) < q) - q) * (-1. if law_.endswith('way') else 1.)
            ok = cnt >= 20; T, G = _many(x[None], cnt[ok].astype(np.int64)); T, G = T[0], G[0]; J = np.minimum(T, T + G * (2 * T * T + 1) / (6 * np.sqrt(cnt[ok]))); h += (T >= bT[ok]).any(), (J >= bJ[ok]).any()
        out[law_] = dict(size_over_level_t=h[0] / n_ / .005625, size_over_level_corrected=h[1] / n_ / .005625, se=math.sqrt(.005625 / n_) / .005625)
    ledger('twf', time.process_time() - c); json.dump(out, open(p, 'w'), indent=1); return out

def thresholds(cal):
    """the planned IR with 80% power by power.md 5.2's method (known variance, 26 looks, a straight line between the annual IRs 0, 0.5, 1, 1.5, 2, 3); `exact` without the straight line"""
    def one(a, f=1.):
        b = S.ld_bounds(S.INFO, a) * f; g = (0, .5, 1, 1.5, 2, 3); p = [S.known_power(i, b)[-1] for i in g]; i = next(i for i in range(1, 6) if p[i] >= .8); return dict(level=a, factor=f, power_md=round(g[i - 1] + (g[i] - g[i - 1]) * (.8 - p[i - 1]) / (p[i] - p[i - 1]), 3), exact=round(S.brentq(lambda ir: S.known_power(ir, b)[-1] - .8, .1, 8., xtol=1e-4), 3))
    f = lambda a: cal['e'][f'{a:.10f}']['factor']; return dict(registered=[one(a) for a in (.05, .025, .0125)], rule_3e=[one(a, f(a)) for a in (.0225, .0075)], rule_3f_source=one(.005625, f(.005625)), rule_3i=[one(a, boundaries_l()[f'{a:.10f}']['factor']) for a in (.0225, .0075)], uncalibrated=[one(a) for a in (.0225, .0075, .005625)])

def fresh_size(cal):
    """the calibrated test alone on the judging null worlds of each type with 40,000 worlds (five independent series a world): worlds that did not set the factor"""
    out = {}
    for f in Z.MORE:
        if f.startswith('mix'): continue
        J = merged(f)['J'][:, :, 0]; J = J.reshape(-1, S.K)
        for a in (.0225, .0075, .045, .0045):
            if f'{a:.10f}' in cal['e']: p = (J >= bound(cal['e'])(a)[None]).any(1).mean(); out[f"{f.split('|')[0]}|{a:g}"] = dict(size_over_level=float(p / a), se=float(math.sqrt(p * (1 - p) / len(J)) / a))
    return out

def run():
    for s in ('size', 'x', 'tj', 'sizel', 'xl', 'tl'): run_units(s)
    cal = boundaries(); call = boundaries_l(); assert all(v['factor'] >= cal['e'][k]['factor_all_looks'] for k, v in call.items()); Z.say('repair: the rules on the judging worlds'); W.series()
    with mp.get_context('fork').Pool(Z.WORKERS) as pool: res = pool.map(ev, list(XF) + list(Z.FAM), chunksize=1); resl = pool.map(ev_l, list(XL) + list(Z.POWER_FAM), chunksize=1)
    ledger('evaluate', sum(x['cpu'] for x in res), True); ledger('evaluate_l', sum(x['cpu'] for x in resl), True); rows = [r for x in res + resl for r in x['rows']]; Z.say(f'repair: {len(rows)} rows'); diff = max(float(np.load(Z.path(u))['diff']) for u in units('tj'))
    out = dict(what='FW (F), the repair of the study after its check; synthetic worlds only; not part of L2, nothing registered', stored_t_reproduced_largest_difference=diff, laws=WHAT, shares=dict(rule_3c=SH_OLD.tolist(), rule_3e=SH_E.tolist()), boundaries=cal, late_arithmetic=late_arithmetic(), late=late(), offsets=offs(), own_null=own(), twf=twf(), thresholds=thresholds(cal), fresh_size=fresh_size(cal), engine_check=check(), rule_3i=dict(boundaries=call, fresh_size=dict(zip([*XL, *Z.POWER_FAM], [x['size'] for x in resl])), engine_check=check('L'), subset=subset(), own_null=ownl(), size_over_level_on_LEV97_7={f'{a:g}': float((sized('LEV97-7', 'L')[:, Z.KF:] >= bound(call, 'factor')(a)[Z.KF:]).any(1).mean() / a) for a in (.0225, .0075)}), rows=rows)
    json.dump(out, open(os.path.join(HERE, 'repair.json.tmp'), 'w', encoding='utf-8'), indent=1); os.replace(os.path.join(HERE, 'repair.json.tmp'), os.path.join(HERE, 'repair.json')); Z.say('repair done')
if __name__ == '__main__':
    os.nice(max(0, 15 - os.nice(0)))
    if sys.argv[1:] == ['run']: run()
    else: print(__doc__)
