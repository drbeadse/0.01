"""Batch L2, component C2 (l2_c2_*.py; PREREG-2 section 3, L2.P): unit tests of the power worlds, the sign-randomized table, the harvest rules, the
frame statistics, the power gate, the table and the runner.

Run: python3 -I tests_l2/test_c2.py [-k=<id>,<id>] [-x=<id>]   (from research_V0.12; no network, no git). The fixtures are synthetic. The sign-
randomized table (|r| of 2014-01-01..2025-12-08) is compared with the store by counts and one largest difference; no return, score or test
statistic of market data is printed, and nothing reads a row of S3.

Seeds: 2.8's table for the worlds under test, with cells and worlds from 900 on that no unit of the run uses; numpy generators 0-99 for fixtures."""
import sys; sys.dont_write_bytecode = True       # no __pycache__ in the research folder
import os
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ[_v] = '1'
import contextlib, io, json, math, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from l2t import *          # noqa: F401,F403  (lib, np, pd, Results, ...)
import l2t
import lib, lib_engine as E, lib_stats as LS
import scipy.stats as st
import l2_c1_worlds as W, l2_c1_stats as S, l2_c1_harvest as HV, l2_c1_frames as F, l2_c1_gates as G, l2_c1_run as RUN1
import l2_c2_worlds as P, l2_c2_harvest as H, l2_c2_frames as FR, l2_c2_gates as K, l2_c2_tables as T, l2_c2_run as RUN
import l2_k4

g_ = lambda i: np.random.default_rng(i)
close = lambda a, b, tol=1e-9: abs(a - b) <= tol * max(1., abs(b))
BARS = K.bars_table(); quiet = lambda: contextlib.redirect_stdout(io.StringIO())
SMOKE1 = os.path.join(RUN1.DEV, 'smoke', 'out')                                 # L2.C's smoke outputs: they are used for their layout, never as results
def c1_smoke(): return json.load(open(os.path.join(SMOKE1, 'L2C.json'), encoding='utf-8'))

# ===================================================================================================================== worlds
def t_worlds(R):
    def seeds():
        tab = {'HV1': 5001, 'HV2-buy': 5002, 'HV2-soft': 5003, 'MV1': 5004, 'CMQ': 6001, 'CMR': 6003, 'TFR': 7001, 'TFB': 7006, 'TWF': 9003}; bad = [k for k, v in tab.items() for t in (1, 2, 3, 4) if P.seed(k, t) != 20261222 + v + 100 * t]
        hw = [W.table_seed(P.idx('TFR', j), 9) for j in range(5)] == [20261222 + 7001 + j + 900 for j in range(5)]; c1 = {20261222 + 1000 + a + 100 * t for a in (1, 2, 3) for t in range(10)}; mine = [P.seed(k, t) for k in tab for t in (1, 2, 3, 4)]; n = RUN.base_units(RUN.FULL, 100.); ws = {}
        for u in n:
            if u[0] != 'TWF_draws': ws.setdefault(u[1], []).extend(u[2])
        cnt = {k: {c: sum(1 for x in v if x[0] == c) for c in {x[0] for x in v}} for k, v in ws.items()}; full = all(len(set(v)) == len(v) for v in ws.values()) and all(set(c.values()) == {RUN.FULL['worlds'][k.split('|')[0]][k.split('|')[1]]} and len(c) == (12 if k.endswith('PW') else 1) for k, c in cnt.items())
        sets = {k: set(v) for k, v in K.SETS.items()} == {'HV1': {'PW', 'SR'}, 'HV2-buy': {'PW', 'SR'}, 'HV2-soft': {'PW', 'SR'}, 'MV1': {'PW', 'SR'}, 'CMQ': {'PW', 'SR', 'W0'}, 'CMR': {'PW', 'SR', 'W0'}, 'TFR': {'PW', 'HW'}, 'TFB': {'PW', 'W0'}}; big = max(u[3] * RUN.EST_S[u[1]] for u in n) / 60; lo = min(x for v in RUN.FULL['worlds'].values() for x in v.values())
        return not bad and hw and not (set(mine) & c1) and len(set(mine)) == len(mine) and full and sets and big <= 5 and lo >= 400, f"every arm's stream is 20261222 + 1000 b + a + 100 x world type (HW's member noise: type 9) and none is L2.C's; each world in one unit, at least {lo} per cell of the world sets of L2.P; longest unit {big:.1f} minutes of CPU"
    R.run('C2-seeds', "2.8's seed table, the world sets and the world counts", seeds)

    def paths():
        w = 900; H_, L_, C_, ok, dc = P.harvest_path('HV1', 1, 7, w, 31, 200); c = W.CELLS[7]; m = W.pw_bars(P.words('HV1', 1, P.MAIN, 7, w), 231, c['sigma'], c['mu'], W.profile(c['profile']), W.NOTRADE); n = 231 * 288; e = max(np.abs(a[:n] - b).max() for a, b in zip((H_, L_, C_), m[:3])); same = np.array_equal(ok[:n], m[3]); f = C_[n - 1] / 100.; worst = 0.
        for w2, (first, second) in ((900, (0, 1)), (901, (1, 0))):
            x = P.harvest_path('HV1', 1, 7, w2, 31, 200); f = x[2][n - 1] / 100.; q0 = n
            for i in (first, second): k = (P.S3LO, P.S3HI)[i]; b = W.pw_bars(P.words('HV1', 1, k, 7, w2), 365, W.SIGMAS[i], 0., W.profile('cos1.5'), .04); q1 = q0 + 365 * 288; worst = max(worst, np.abs(x[2][q0:q1] / (b[2] * f) - 1).max(), np.abs(x[0][q0:q1] / (b[0] * f) - 1).max()); f = x[2][q1 - 1] / 100.; q0 = q1
            worst = max(worst, abs(q0 - len(x[2])))
        nm = 60; lc, lh, ll, tr = P.minute_path('CMQ', 1, 5, w, nm); c = W.CELLS[5]; a = W.minute_world(P.words('CMQ', 1, P.MAIN, 5, w), nm, 0, c['sigma'], c['mu'], W.profile(c['profile']), W.NOTRADE, 0, .025, W.profile('cos1.5')); k = nm * 1440; e2 = max(np.abs(u[:k] - v).max() for u, v in zip((lc, lh, ll), a[:3])); cont = np.abs(np.minimum(np.r_[0., lc[:-1]], lc) - ll).max(); days = len(lc) == (nm + 730) * 1440
        z = P.minute_path('CMQ', 3, 0, w, nm); b = W.minute_world(P.words('CMQ', 3, P.MAIN, 0, w), nm, 1, 0., 0., W.w0_profile(), W.NOTRADE, 0, .025, W.profile('cos1.5')); e3 = np.abs(z[0][:k] - b[0]).max(); sd = [np.diff(lc[k - 1:][i * 365 * 1440:(i + 1) * 365 * 1440 + 1]).std() * math.sqrt(1440) for i in (0, 1)]
        return e == 0 and same and worst < 1e-12 and e2 == 0 and cont < 1e-12 and days and e3 == 0 and .015 < sd[0] < .045 and .02 < sd[1] < .075, f"the main part of a harvest and of a frame path is C1's world of the same stream (largest error {max(e, e2, e3):.0e}); two S3 segments of 365 PW days with mu 0 follow without a jump, sigma-bar 2.5% first in even worlds and 4.0% first in odd ones (error {worst:.0e})"
    R.run('C2-paths', "the worlds are C1's, followed by the two S3 segments", paths)

    def sr():
        g = g_(1); n = 40; a = np.abs(g.standard_t(4, n * 1440)) * 1e-3; t = g.random(n * 1440) > .2; a[~t] = 0.; wd = P.words('HV1', 2, P.MAIN, 0, 900); s = P.sr_signs(wd, n * 1440); raw = []
        M = (1 << 64) - 1; rot = lambda x, k: ((x << k) | (x >> (64 - k))) & M; q = [int(v) for v in wd]
        for _ in range(8):
            o = (rot((q[0] + q[3]) & M, 23) + q[0]) & M; u = (q[1] << 17) & M; q[2] ^= q[0]; q[3] ^= q[1]; q[1] ^= q[2]; q[0] ^= q[3]; q[2] ^= u; q[3] = rot(q[3], 45); raw += [1 if (o >> i) & 1 else -1 for i in range(64)]
        r = np.where(t, a * s, 0.); lc = np.cumsum(r); k = n * 1440; x = [np.empty(k) for _ in range(3)]; ok = np.empty(k, np.bool_); P.sr_minutes(wd, a, t, 0, 0., *x, ok); o = np.r_[0., lc[:-1]]; e = max(np.abs(x[0] - lc).max(), np.abs(x[1] - np.maximum(o, lc)).max(), np.abs(x[2] - np.minimum(o, lc)).max())
        b = [np.empty(n * 288) for _ in range(3)]; bo = np.empty(n * 288, np.bool_); P.sr_bars(wd, a, t, n, *b, bo, 0, 0.); f = lambda y: np.log(y / 100.); e = max(e, np.abs(f(b[2]) - lc[4::5]).max(), np.abs(f(b[0]) - x[1].reshape(-1, 5).max(1)).max(), np.abs(f(b[1]) - x[2].reshape(-1, 5).min(1)).max()); same = np.array_equal(bo, t.reshape(-1, 5).any(1)) and np.array_equal(ok, t)
        big = P.sr_signs(P.words('HV1', 2, P.MAIN, 0, 901), 6_400_000).astype(float); m = abs(big.mean()) * math.sqrt(len(big)); ac = max(abs((big[l:] * big[:-l]).mean()) * math.sqrt(len(big)) for l in (1, 2, 5, 60, 64, 1440)); no = []
        for fam in ('TFR', 'TFB'):
            try: FR.world(fam, P.W_SR, 0, 900); no.append(False)
            except ValueError: no.append(True)
        return s[:512].tolist() == raw and e < 1e-12 and same and m < 4 and ac < 4 and all(no), f'a sign is one bit of the stream (512 equal a plain integer version); minutes and 5-minute bars keep |r|, a minute without a trade fills nothing (largest error {e:.0e}); 6.4 million signs: mean {m:.1f} SE from 0, largest lag correlation {ac:.1f} SE; TFR and TFB refuse this world {no}'
    R.run('C2-sr', 'SR: fair independent signs on |r|, never for TFR or TFB', sr)

    def table():
        a, t = P.sr_load(); info = json.load(open(P.SR_INFO, encoding='utf-8')); m = lib.minutes('2014-01-01', '2025-12-09'); c = m['close'].to_numpy(float); tr = m['volume'].to_numpy() > 0; i = np.flatnonzero(tr); want = np.zeros(len(c)); want[i[1:]] = np.abs(np.log(c[i[1:]] / c[i[:-1]])); d = float(np.abs(a - want).max()); ok = d < 1e-12 and np.array_equal(t, tr) and len(a) == P.NSR * 1440 == info['minutes'] and int(tr.sum()) == info['traded'] and bool((a >= 0).all())
        last = str(pd.Timestamp(m.index[-1]))[:10]; bars = int(t.reshape(-1, 5).any(1).sum()); return ok and last == '2025-12-08', f'{len(a):,} minutes, the last on {last}; {int(tr.sum()):,} with a trade ({bars:,} five-minute bars); largest difference from a second computation {d:.0e}; no negative value, so no direction is stored'
    R.run('C2-sr-table', 'the table of |r| against the store (counts and one largest difference)', table)

    def index4():
        """sr_build on the same synthetic minutes with an index in s, ms, us and ns"""
        n = P.NSR * 1440; g = g_(2); c = np.exp(np.cumsum(g.standard_normal(n)) * 1e-3); v = (g.random(n) > .1).astype(float); keep = lib.minutes; out = []; d = os.path.join(l2t.TMPD, 'c2sr')
        try:
            for u in UNITS:
                idx = pd.DatetimeIndex((np.arange(n, dtype='int64') + W.D2014 * 1440).astype('datetime64[m]').astype(f'datetime64[{u}]')); lib.minutes = lambda *a, **k: pd.DataFrame(dict(close=c, volume=v), index=idx); shutil.rmtree(d, ignore_errors=True); P.sr_build(d); out.append((RUN.sha(os.path.join(d, 'sr_abs.npy')), RUN.sha(os.path.join(d, 'sr_traded.npy')), idx.dtype.str))
            lib.minutes = lambda *a, **k: pd.DataFrame(dict(close=c[1:], volume=v[1:]), index=idx[1:])
            try: P.sr_build(d); ref = False
            except RuntimeError: ref = True
        finally: lib.minutes = keep; shutil.rmtree(d, ignore_errors=True)
        return len({x[:2] for x in out}) == 1 and len({x[2] for x in out}) == 4 and ref, f'the same table at the four index resolutions {[x[2] for x in out]}; a missing minute is refused {ref}'
    R.run('C2-sr-index', 'the builder of the |r| table at four index resolutions', index4)

    def hw():
        nm = 400; RV, H0, H1 = P.hw_path(902, nm); a = W.hw_world(P.rng('TFR', 4, P.MAIN, 0, 902), P.words('TFR', 4, P.S3LO, 0, 902), nm, W.profile('cos1.5'), 365, W.SIGMAS[0], W.profile('cos1.5')); e = max(np.abs(x[:nm + 365] - y).max() for x, y in zip((RV, H0, H1), a)); s = P.hw_s3(P.words('TFR', 4, P.S3HI, 0, 902), 365, W.SIGMAS[1], W.profile('cos1.5')); e = max(e, *[np.abs(x[nm + 365:] - y).max() for x, y in zip((RV, H0, H1), s)])
        b = W.hw_world(P.rng('TFR', 4, P.MAIN, 0, 902), P.words('TFR', 4, P.S3HI, 0, 902), nm, W.profile('cos1.5'), 365, W.SIGMAS[1], W.profile('cos1.5')); e = max(e, *[np.abs(x[nm:] - y).max() for x, y in zip(b, s)]); return e == 0 and RV.shape == (nm + 730, 24), f"HW is C1's generator with both S3 segments; the second one's lines equal the generator's own (largest error {e:.0e})"
    R.run('C2-hw', 'HW with two S3 segments', hw)

# ===================================================================================================================== harvest arms
def cen(tight=False, **kw):
    """centres and factors by hand (points a year)"""
    c = H.Centres(c1_smoke(), 5., tight); c.z = {k: dict(centre_most_negative=-.5, centre_least_negative=-.1) for k in c.z}
    for k in c.z:
        if k.startswith('hv1|p10'): c.z[k]['centre_most_negative'] = -.8
        if k.startswith('mv1'): c.z[k] = dict(centre_most_negative=0., centre_least_negative=0.)
    q = dict(kappa_low=1.1, kappa_high=1.3, kappa=1.3); c.m = {k: dict(q, readings_not_registered={H.DAYS.format(n): dict(kappa_low=1.05, kappa_high=1.05, kappa=1.05) for n in (30, 60)}) for k in c.m}; return c

def fake(arm, n, seed):
    """statistics of n invented worlds with means, SEs and signs around the thresholds, some without variance, some with a gate that never closes"""
    g = g_(seed); k = len(H.plan(arm)[1]); se = np.exp(g.normal(math.log(1.2), .7, (n, k))) / H.PT; X = np.empty((n, k, 14)); b = g.normal(-.3, .8, (n, k)) / H.PT; X[..., 0] = b; X[..., 1] = se
    for j in (2, 3, 6): X[..., j] = b + g.normal(0, .8, (n, k)) / H.PT
    for j in (4, 5): X[..., j] = b + g.normal(0, 1.2, (n, k)) / H.PT
    X[..., 7] = se * 40; X[..., 8:12] = g.integers(0, 80, (n, k, 4)); X[..., 12:14] = np.minimum(X[..., 8:10], g_(seed + 5000).integers(0, 80, (n, k, 2))); z = g.random((n, k)) < .05; X[z] = 0.; return X, g.integers(0, 40, (n, H.NG, 4)) * (g.random((n, H.NG, 4)) > .03)

def pu(t): return float(S.p_upper(t))
def holm1(p, i=0):
    """Holm at 5%, written as the step-down on sorted p-values: is hypothesis i rejected?"""
    o = sorted(range(len(p)), key=lambda j: p[j]); r = set()
    for k, j in enumerate(o):
        if p[j] <= .05 / (len(p) - k): r.add(j)
        else: break
    return i in r

def slow_pass(arm, x, cl, ix, c, d, sign, gate, fam, larger=False):
    """one world through the arm's rule, written plainly from sections 2.8, 6 and 7: (S3 at 2.5%, S3 at 4.0%). larger: HV2 with the larger kappa on both sides (a reading)"""
    pt = 36500.; L, U = -.5 / pt, -.1 / pt; s = sign * d / pt; get = lambda *k: x[ix[k]]
    def p_hv1(shift=0.): v = get('hv1', 'p05', 1000, -1, 'day', False); return pu(-((v[0] + shift - L) / v[1]) / 1.1) if v[1] > 0 else 1.
    def t_hv2(v, shift=0.):
        if v[1] <= 0 or cl[gate, 0] == 0 or cl[gate, 1] == 0: return 0.
        m = v[0] + shift; return (m - U) / v[1] if m > U else ((m - L) / v[1] if m < L else 0.)
    def p_hv2(t): return min(1., 2 * pu(abs(t) / (1.1 if t < 0 and not larger else 1.3))) if t else 1.
    def p_mv1(shift=0.): v = get('mv1', 'p05', 1000, -1, 'raw', False); return min(1., 2 * min(pu((v[0] + shift - 1 / pt) / v[1]), pu(-(v[0] + shift + 1 / pt) / v[1]))) if v[1] > 0 else 1.
    nm = {'HV2-buy': 'hv2_buy', 'HV2-soft': 'hv2_soft'}; hv = lambda a, fee=False: get(nm[a], 'p05', 1000, gate, 'day', fee); others = {'HV1': p_hv1(), 'HV2-buy': p_hv2(t_hv2(hv('HV2-buy'))), 'HV2-soft': p_hv2(t_hv2(hv('HV2-soft'))), 'MV1': p_mv1()}; rest = [a for a in fam if a != arm]
    if arm == 'HV1':
        v = get('hv1', 'p05', 1000, -1, 'day', False)
        if v[1] <= 0: return False, False
        p = p_hv1(s); good = (v[0] + s - L) / v[1] <= -c.bar * 1.1 and holm1([p] + [others[a] for a in rest]) and (holm1([p, others['MV1']]) if 'MV1' in fam else p <= .05) and v[2] + s < L and v[3] + s < L; n = 0
        for f, m in (('p05', L), ('p10', -.8 / pt), ('p15', L), ('bp1', L)): y = get('hv1', f, 1000, -1, 'day', False); n += int(y[0] + s < m) + int(y[6] + s < m)      # int: the sum of two numpy booleans is a logical or
        return good and n >= 6 and v[4] + s < L, good and n >= 6 and v[5] + s < L
    if arm == 'MV1':
        v = get('mv1', 'p05', 1000, -1, 'raw', False)
        if v[1] <= 0: return False, False
        p = p_mv1(s); m = v[0] + s; side = 1 if pu((m - 1 / pt) / v[1]) <= pu(-(m + 1 / pt) / v[1]) else -1; good = side == sign and holm1([p] + [others[a] for a in rest]) and holm1([p, others['HV1']]) and sign * (v[2] + s) > 0 and sign * (v[3] + s) > 0; return good and sign * (v[4] + s) > 0, good and sign * (v[5] + s) > 0
    ctr = U if sign > 0 else L
    def crit(v, others):
        t = t_hv2(v, s); g = t * sign > 0 and holm1([p_hv2(t)] + [others[a] for a in rest]) and sign * (v[2] + s - ctr) > 0 and sign * (v[3] + s - ctr) > 0; return [g and (sign * (v[j] + s - ctr) > 0 or v[j + 6] == 0) for j in (4, 5)]
    a = crit(hv(arm), others); o = 'HV2-soft' if arm == 'HV2-buy' else 'HV2-buy'; b = crit(hv(arm, True), dict(others, **{o: p_hv2(t_hv2(hv(o, True)))})); return a[0] and b[0], a[1] and b[1]

def slow_ladder(O, H, L, C, ok, vol, mn, share, cash, eps, floor, half, fee, nmax=20, nday=None):
    """section 7's resting ladder with a minimum per day and a cost on the notional of every fill, written plainly from
    lib_engine.harvest_port_kernel's rule; nday: the day's N instead of the lot rule, and no minimum; returns daily value, share, lots, and the bar-level twin's daily return"""
    lots = []; anchor = C[0]; kind = 0; R_ = Z = 0.; ON = 0; out = []; wp = cash; ep = 0.; tw = 1.
    for t in range(len(C)):
        d = t // 288; m = mn[d] if nday is None else 0.; v = vol[d]
        if ok[t]:
            for l in [x for x in lots if H[t] > x[2] * (1 + eps)]: cash += l[0] * l[2] * (1 - fee); lots.remove(l)
        if not lots: anchor = max(anchor, C[t])
        if kind and ok[t] and len(lots) < ON and cash > 1e-9:
            px = O[t] * (1 + half) if kind == 2 else R_
            if kind == 2 or L[t] < R_ * (1 - eps):
                a = min(Z, cash)
                if a >= m: lots.append([a / px / (1 + fee), px, R_ * (1 + max(2 * v, floor))]); cash -= a; kind = 0
        q = sum(l[0] for l in lots); val = cash + q * C[t]
        if t: tw *= 1 + ep * (C[t] / C[t - 1] - 1)
        ep = q * C[t] / val
        if (t + 1) % 288 == 0: out.append((val, ep, len(lots), tw - 1)); tw = 1.
        if t + 1 == len(C): break
        d1 = (t + 1) // 288; m = mn[d1] if nday is None else 0.; v = vol[d1]; s = share[d1]; good = False
        if s > 0 and v == v:
            N = min(nmax, int(val / (m * 1.02))) if nday is None else int(nday[d1])
            if len(lots) < N and cash > 1e-9:
                lv = (lots[-1][1] if lots else anchor) * (1 - min(.6, max(v, .01))); full = min(cash, val / N); amt = full * s
                if s < 1 and amt < m * 1.02: amt = min(full, m * 1.02)
                if amt > 1e-9 and amt >= m:
                    good = True; Z = amt; ON = N
                    if not (kind == 1 and abs(R_ / lv - 1) <= .005): kind = 2 if lv >= C[t] * (1 + half) else 1; R_ = lv
        if not good: kind = 0
    return np.array(out)

def t_harvest(R):
    def rules():
        bad = 0; n = 0; hits = {}; c = cen()
        for i, arm in enumerate(H.ARMS):
            X, cl = fake(arm, 400, 10 + i); ev = H.Evaluator(arm, X, cl, c); ix = ev.ix
            for d in (0., 2., 6., 20.):
                for sign in H.SIGNS[arm]:
                    for gate in (0, 5):
                        for fam in (H.ARMS, H.ARMS[:3]):
                            if arm == 'MV1' and len(fam) == 3: continue
                            a = ev.passes(arm, d, sign, gate, fam); b = np.array([slow_pass(arm, X[w], cl[w], ix, c, d, sign, gate, fam) for w in range(len(X))]); bad += int((a != b).sum()); n += a.size; hits[arm] = hits.get(arm, 0) + int(a.sum())
        more = 0; X, cl = fake('HV2-soft', 400, 15); ev = H.Evaluator('HV2-soft', X, cl, c)
        for d in (2., 6.):
            for sign in (1, -1): a = ev.passes('HV2-soft', d, sign, 3, H.ARMS, larger=True); b = np.array([slow_pass('HV2-soft', X[w], cl[w], ev.ix, c, d, sign, 3, H.ARMS, True) for w in range(len(X))]); reg = ev.passes('HV2-soft', d, sign, 3, H.ARMS); bad += int((a != b).sum()); n += a.size; more += int((reg & ~a).sum()); bad += int((a & ~reg).sum())
        return bad == 0 and more > 0 and all(200 < v for v in hits.values()), f"{n:,} decisions on invented statistics against a plain version of the rules of 2.8, 6 and 7 written per world: {bad} differ; passes {hits}; HV2 uses the kappa of the estimate's side; the reading with the larger one on both sides equals its plain version and only removes passes ({more})"
    R.run('C2-hv-rules', 'the rules of HV1, HV2 and MV1 against a plain version', rules)

    def tight():
        X, cl = fake('HV2-buy', 3000, 20); a = H.Evaluator('HV2-buy', X, cl, cen()); b = H.Evaluator('HV2-buy', X, cl, cen(True)); p, q = a.passes('HV2-buy', 4., 1, 0, H.ARMS), b.passes('HV2-buy', 4., 1, 0, H.ARMS); x = a.g('hv2_buy', gate=0); y = a.g('hv2_buy', gate=0, fee=True); t = lambda v: (v[:, 0] + 4. / H.PT + .1 / H.PT) / np.where(v[:, 1] > 0, v[:, 1], 1.); want = p & (np.minimum(t(x), t(y)) >= 3 * 1.3)[:, None]
        r = a.passes('HV2-buy', 4., 1, 0, H.ARMS, days=30); few = np.minimum(x[:, 12:14].min(1), y[:, 12:14].min(1)) < 30; h = np.array_equal(q, want) and q.sum() < p.sum()
        # the reading is the registered rule on the worlds with 30 such days, with the reading's kappa for both HV2 arms
        X2 = X.copy(); hv = [i for i, z in enumerate(a.st) if z[0].startswith('hv2')]; bad = X2[:, hv][:, :, 12:14].min(2) < 30; k = X2[:, hv]; k[bad] = 0.; X2[:, hv] = k; c2 = cen(); c2.m = {z: dict(v, kappa_high=1.05, kappa_low=1.05 if z.startswith('hv2') else v['kappa_low']) for z, v in c2.m.items()}; same = np.array_equal(r, H.Evaluator('HV2-buy', X2, cl, c2).passes('HV2-buy', 4., 1, 0, H.ARMS)); return h and not r[few].any() and r[~few].any() and same, f"the tighter screen adds |t| >= 3.0 x kappa at both fees ({int(p.sum())} passes become {int(q.sum())}); the reading with 30 days that matter never passes a world with fewer and is the registered rule with that floor and its kappa for both HV2 arms {same}"
    R.run('C2-hv-tight', 'the tighter screen and the reading with a floor on the days that matter', tight)

    def world():
        """one world by the library's kernel: x_d and m_d of the open, gated and soft ladders"""
        nm = 900; ns = 700; mn = np.full(nm, 12.); arm = 'HV2-buy'; w = 903; worst = 0.; out, cl = H.world(arm, 1, 6, w, mn, ns); H_, L_, C_, ok, dc = P.harvest_path(arm, 1, 6, w, H.PRE, nm); nd = H.PRE + nm + 730; lad, stt = H.plan(arm); closed = HV.gate_states(P.rng(arm, 1, P.GATE, 6, w), nm + 730); vol = HV.vol30(dc); r = np.r_[0., np.diff(np.log(dc))]; rs = np.r_[0., dc[1:] / dc[:-1] - 1]; X = {}
        O = np.r_[C_[0], C_[:-1]]
        for j in (0, 1, 2, 13, 14, 15, 16):
            f, size, role, g, hi = lad[j]; share = np.ones(nd)
            if g >= 0: share[H.PRE:] = np.where(closed[g], .25 if role == 'soft' else 0., 1.)
            z = slow_ladder(O, H_, L_, C_, ok, vol, np.full(nd, 12.), share, size / 2., .0005, dict(open=.003, gated=.003, soft=.003, floor05=.005)[role] + (.005 if hi else 0.), HV.HALF, 2e-4 + (.0025 if hi else 0.)); v = np.r_[size / 2., z[:, 0]]; R_ = v[1:] / v[:-1] - 1; X[j] = (R_, R_ - np.r_[0., z[:-1, 1]] * rs)
        e = H.PRE + nm; a = e - ns; n1 = ns // 2; s3 = [slice(e + 365, e + 730), slice(e, e + 365)]               # an odd world: 4.0% first
        for i, (k, f, size, g, m, hi, p, q) in enumerate(stt):
            if p not in X or (q >= 0 and q not in X) or m == 'bar': continue
            u = 0 if m == 'raw' else 1; y = X[p][u] - (X[q][u] if q >= 0 else 0.); y = np.where(np.abs(y) < 1e-12, 0., y); z = y[a:e]; want = [z.mean(), math.sqrt(LS.lrv(z, .1 * ns) / ns) if z.std() > 1e-9 else 0., z[:n1].mean(), z[n1:].mean(), y[s3[0]].mean(), y[s3[1]].mean(), y[a + ns // 4:e].mean(), z.std(ddof=1), (z[:n1] != 0).sum(), (z[n1:] != 0).sum(), (y[s3[0]] != 0).sum(), (y[s3[1]] != 0).sum(), (np.abs(z[:n1]) >= 2e-5).sum(), (np.abs(z[n1:]) >= 2e-5).sum()]; worst = max(worst, float(np.abs(out[i] - want).max()))
        w2 = np.array([[closed[g, nm - ns:nm - ns + n1].sum(), closed[g, nm - ns + n1:nm].sum(), closed[g, nm + 365:].sum(), closed[g, nm:nm + 365].sum()] for g in range(6)]); return worst < 1e-9 and np.array_equal(cl, w2), f"means, standard errors, window and S3 means, SDs and differing days of 10 statistics equal those of plain ladders at 0% and at 0.25% (largest error {worst:.0e}); closed days per state equal {np.array_equal(cl, w2)}"
    R.run('C2-hv-world', "a harvest world's statistics against plain ladders", world)

    def lots():
        mn = np.r_[np.full(1461, 12.), np.full(W.NS, 20.)]; mn[-5:] = 30.; t = {(x['size_usd'], x['window']): x for x in H.lot_table(mn)}; a = t[(1000, 'both')]; b = t[(85, 'S2')]; soft = lambda v, m: min(v / min(20, int(v / (m * 1.02))), max(v / min(20, int(v / (m * 1.02))) * .25, m * 1.02)) / (v / min(20, int(v / (m * 1.02))))
        ok = (a['lots_min'], a['lots_max']) == (16, 20) and b['lots_max'] == 2 and b['lots_min'] == 1 and close(a['share_days_soft_lot_90pct'], 5 / W.NS if soft(500., 30.) >= .9 and soft(500., 20.) < .9 else -1) and b['share_days_without_a_lot'] == 0.; real = [x for x in H.lot_table(W.levels()) if x['size_usd'] == 1000 and x['window'] == 'both'][0]
        return ok and real['lots_min'] >= 14, f"N = min(20, value / (1.02 x minimum)); 'soft' takes the larger of a quarter lot and 1.02 x minimum, at most the full lot; on the price levels every scored day has at least {real['lots_min']} lots at 1,000 USD"
    R.run('C2-lots', 'the lot counts and the merge rule of HV2-soft', lots)

# ===================================================================================================================== frame arms
def fam_arrays(fam, types=(1,), n=6, base=904):
    """real worlds of a frame family with few worlds, stacked as the runner stacks them (cached for the tests)"""
    k = (fam, types, n)
    if k not in _FA: r = [(c, w, FR.world(fam, t, c, w, .08)) for t in types for c, w in ([(0, base + i) for i in range(n)] if t != 1 else [((0, 7)[i % 2], base + i) for i in range(n)])]; _FA[k] = dict({q: np.array([x[2][q] for x in r]) for q in r[0][2]}, cells=np.array([x[0] for x in r]), worlds=np.array([x[1] for x in r]))
    return _FA[k]
_FA = {}

def grow(A, fam, n, seed=0):
    """n worlds around the given ones: means and resampled means get extra noise at the size of their standard errors (a fixture for the gates)"""
    g = g_(seed); i = g.integers(0, len(A['cells']), n); B = {k: v[i].copy() for k, v in A.items()}; m = B[f'{fam}_m']; J = len(G.SPEC[fam]['labels'])
    s = np.sqrt(B[f'{fam}_v'])[:, :, None] if fam == 'CMR' else np.sqrt(B[f'{fam}_v'][:, :, 0])[:, :, None]; e = g.standard_normal((n, J, 1)) * s; q = m if fam == 'CMR' else m[:, :, 0]; q += e + g.standard_normal(q.shape) * s * .5; q3 = B[f'{fam}_s3'] if fam == 'CMR' else B[f'{fam}_s3'][:, :, 0]; q3 += e; B[f'{fam}_ph'][..., 0] += e; return B

def full_store(per=10):
    """a finished store with every arm and every cell of L2.P's world sets, `per` worlds a cell: invented harvest statistics, real frame worlds with extra noise. SR's |r| comes from the table of 2014-01-01..2025-12-08"""
    st_ = {}; j = 0
    for arm in H.ARMS:
        for ty in K.SETS[arm]: nc = len(K.cells_of(ty)); j += 1; X, cl = fake(arm, nc * per, 400 + j); st_[(arm, ty)] = dict(X=X, cl=np.maximum(cl, 1), cells=np.repeat(np.arange(nc), per), worlds=np.tile(np.arange(per), nc))
    for fam in T.FAMS:
        for ty in K.SETS[fam]: nc = len(K.cells_of(ty)); j += 1; A = grow(fam_arrays('TFR', (4,), 4, 908) if ty == 'HW' else fam_arrays(fam) if ty == 'PW' else fam_arrays(fam, (K.TY[ty],), 3), fam, nc * per, 500 + j); A['cells'] = np.repeat(np.arange(nc), per); A['worlds'] = np.tile(np.arange(per), nc); st_[(fam, ty)] = A
    return st_
def full_table(store, inp, per=10, mu0=None):
    """analyse(), readings(), rows() and K9 on such a store: (K9's checks, the rows, the analysis)"""
    import csv
    c1 = inp.c1; mu0 = mu0 or list(csv.DictReader(open(os.path.join(SMOKE1, 'L2C_harvest_mu0.csv'), encoding='utf-8'))); need = {k: {t: per for t in K.SETS[k]} for k in RUN.KEYS}; o = T.analyse(store, inp, need, K.twf_power(200), H.lot_table(W.levels()), True, cap=per); ex = [dict(kind='input', statistic='out/L2C.json', sha256='0' * 64), dict(kind='count', arm='x', worlds=per), dict(kind='runtime', statistic='together')]
    s = RUN.table(T.rows(o, store, c1, mu0, T.readings(store, inp, o), ex)); return T.k9(s, mu0, c1, BARS)[1], list(csv.DictReader(io.StringIO(s))), o

def t_frames(R):
    def same_tests():
        """with one resample per world the family tests and the gate are C1's"""
        bad = []; cnt = 0
        for fam in ('CMQ', 'CMR', 'TFB', 'TFR'):
            A = grow(fam_arrays(fam), fam, 300, 5); B = dict(A); B[f'{fam}_zk'] = A[f'{fam}_z'][:, None, :]
            for proc in ('maxt', 'holm', 'pooled'):
                f = K.FramePower(fam, 'PW', B, B['cells'], proc); ctr = fam != 'CMR'                  # as registered: section 3 centres CMQ, TFR and TFB, not CMR
                for i in (0, 1):
                    q = G.Family(fam, K.with_s3(B, fam, i), B['cells'], np.full(300, i), ctr)
                    for k in (0., 1., 3.):
                        s = q.at(k * G.SPEC[fam]['unit']); rej, _, Tt, _ = q.tests(s); c, t = q.conditions(s); full = rej[proc].copy()
                        for nme, x in c.items():
                            if not (nme == 'b75_conditions' and k > 0): full &= x
                        a, p = f.at(k, True); cnt += 1; bad.append(int((a[:, :, i] != full).sum()) + int((p['test'] != rej[proc]).sum()) * (i == 1))
        return sum(bad) == 0, f'{cnt} comparisons (four families, three procedures, both S3 segments, three effects): the same decisions as l2_c1_gates.Family with one resample per world, CMR not centred, the others centred'
    R.run('C2-fam-c1', "the family tests and gates equal C1's", same_tests)

    def cmr_centre():
        """CMR's registered cells, binding powers, hurdle and phases come from the statistic as it is; the centred form is the reading only"""
        A = grow(fam_arrays('CMR'), 'CMR', 1200, 12); A['cells'] = np.arange(1200) % 12; A['worlds'] = np.arange(1200); shift = np.linspace(.03, .09, 12)[A['cells']][:, None] * F.CMR_SIDE        # a lean towards the predicted side that differs between the cells, as consequence (c) of D-V12-L2-18 describes
        A['CMR_m'] = A['CMR_m'] + shift[:, :, None]; A['CMR_ph'] = A['CMR_ph'].copy(); A['CMR_ph'][..., 0] += shift[:, :, None]; A['CMR_s3'] = A['CMR_s3'] + shift[:, :, None]; A['CMR_x'] = A['CMR_x'].copy(); A['CMR_x'][:, :, 0] += shift * A['CMR_x'][:, :, 1] * 1e4
        bars = {**BARS, 'CMR': dict(BARS['CMR'], seen_bar=2.)}; inp = T.Inputs(c1_smoke(), bars); inp.proc = dict(inp.proc, CMR='holm'); store = {('CMR', 'PW'): A}; need = dict(CMR=dict(PW=100)); keep = K.SETS['CMR']; K.SETS['CMR'] = ('PW',)
        def plain(ctr, k):
            out = np.zeros((1200, 4, 2), bool)
            for i in (0, 1): f = G.Family('CMR', K.with_s3(A, 'CMR', i), A['cells'], np.full(1200, i), ctr); q = f.at(k * .15); z = A['CMR_zk'] * F.CMR_SIDE / q['sb'][:, None, :]; Tt = q['M'][:, :, 0] / q['sb']; pool = np.sort(z.reshape(-1, 4), 0); N = len(pool); p = np.column_stack([(1 + N - np.searchsorted(pool[:, j], Tt[:, j], 'left')) / (N + 1.) for j in range(4)]); c, t = f.conditions(q); out[:, :, i] = (S.holm_rows(p) <= .05) & np.all(list(c.values()), 0) & (t >= 2.)
            return np.array([out[A['cells'] == c].mean(0) for c in range(12)])
        try:
            o = T.analyse(store, inp, need); rd = [r for r in T.readings(store, inp, o) if r['reading'] == 'daily average, centred']; want, ctr = plain(False, 1.), plain(True, 1.); lab = G.SPEC['CMR']['labels']; got = np.array([[r['at']['s3'] for r in o.cells[a]] for a in lab]).transpose(1, 0, 2); zero = np.array([[r['low'][0.] for r in o.cells[a]] for a in lab]).T; z2 = plain(False, 0.).min(2)
            more = T.more(T.analyse(store, inp, need, full=False), None); near = {('PW', c, 100, 500) for j in range(4) for c in range(12) if abs(want[:, j].min() - .5) <= 2 * K.se(want[:, j].min(), 100) and abs(want[c, j].min() - .5) <= 2 * K.se(want[c, j].min(), 100)}; mean = [abs(o.cells[a][c]['mean_at_0'] - A['CMR_m'][A['cells'] == c, j, 0].mean() * F.CMR_SIDE[j]) for j, a in enumerate(lab) for c in range(12)]
        finally: K.SETS['CMR'] = keep
        cells = np.array_equal(got, want); bind = all(o.arm[a]['b']['at']['power'] == want[:, j].min() for j, a in enumerate(lab)); read = len(rd) == 4 and all(r['power_at_delta_star'] == ctr[:, j].min() for j, r in enumerate(rd)); diff = float(np.abs(want - ctr).max()); add = set(more.get('CMR', ())) == near
        return cells and bind and read and diff > .05 and np.array_equal(zero, z2) and max(mean) < 1e-12 and add and not K.CENTRED['CMR'] and all(K.CENTRED[f] for f in ('CMQ', 'TFR', 'TFB')), f"the registered cells equal a plain evaluation without centring {cells}, so do the binding powers {bind}, the rates at effect 0 and the added worlds {add}; the reading 'daily average, centred' equals the centred one {read}; the two differ by up to {diff:.2f}; the mean at effect 0 is printed per cell"
    R.run('C2-cmr-centre', "CMR is evaluated without centring (L2.P), the centred form is a reading", cmr_centre)

    def no_test():
        """a world with a variance of 0 or a phase without an event: no pass, counted, named, and no influence on the others; NaN elsewhere stops"""
        out = []; names = []
        for fam, breaks in (('CMR', (('CMR_v', (3, 1), 0.), ('CMR_ph', (7, 2, 1, 0), math.nan))), ('TFB', (('TFB_v', (3, 1, 0), 0.),)), ('TFR', (('TFR_ph', (3, 0, 5, 2), 0.),)), ('CMQ', (('CMQ_v', (3, 0, 2), 0.),))):
            A = grow(fam_arrays(fam), fam, 300, 21); A['worlds'] = np.arange(300); B = {k: v.copy() for k, v in A.items()}; bad = sorted({i[0] for _, i, _ in breaks}); ok = np.setdiff1d(np.arange(300), bad)
            for k, i, v in breaks: B[k][i] = v
            f = K.FramePower(fam, 'PW', B, B['cells'], 'holm', bar=1. if fam in ('CMR', 'TFB') else None); C = {k: v[ok] for k, v in A.items()}; h = K.FramePower(fam, 'PW', C, C['cells'], 'holm', bar=1. if fam in ('CMR', 'TFB') else None); x, y = f.at(2.), h.at(2.)
            out.append(not x[bad].any() and np.array_equal(x[ok], y) and y.any() and K.by_cell(x, B['cells'])[int(B['cells'][3])][1] == int((B['cells'] == B['cells'][3]).sum())); K.check_unit(fam, 'PW', {**B, **{k.replace('CMR_', 'CME_'): v for k, v in B.items() if fam == 'CMR' and k.startswith('CMR_')}})
            inp = T.Inputs(c1_smoke(), BARS); lab = G.SPEC[fam]['labels']; fc = T.frame_cells(fam, {(fam, 'PW'): B}, inp, (1.,)); hole = [(K.NO_EVENT if v != v else K.NO_VAR, i[1], i[0]) for _, i, v in breaks]
            names.append(all({(w, z) for q in fc[l] for w, u in q['no_test_worlds'].items() for z in u} == {(w if lab[m] == l else f'{w} in {lab[m]}', z) for w, m, z in hole} for l in lab))      # each such world stands in the row of every member, with the member that has no test
        stop = []
        for fam, k, i in (('CMQ', 'CMQ_m', (3, 0, 0, 0)), ('CMR', 'CMR_zk', (3, 0, 0)), ('TFB', 'TFB_cond', (3, 0, 0, 0))):
            B = {q: v.copy() for q, v in grow(fam_arrays(fam), fam, 300, 21).items()}; B[k][i] = math.nan; B['CMR_z' if k == 'CMR_zk' else k][i[:1] + i[2:] if k == 'CMR_zk' else i] = math.nan
            try: K.FramePower(fam, 'PW', B, B['cells'], 'holm').at(1.); stop.append(False)
            except ValueError: stop.append(True)
        gone = {k: v.copy() for k, v in grow(fam_arrays('CMR'), 'CMR', 20, 3).items()}; gone['CMR_v'][:] = 0.; none = not K.FramePower('CMR', 'PW', gone, gone['cells'], 'holm').at(4.).any()
        return all(out) and all(stop) and all(names) and none, f'four families: such a world is no pass, stays in the count, is named for every member {names} and leaves the decisions of the others as without it {out}; a value that is not finite elsewhere stops the evaluation {stop}; no world with a test at all: no pass and no error {none}'
    R.run('C2-no-test', 'a frame world without a test is no pass, counted and named', no_test)

    def no_test_k9():
        """a finished store in which one member alone has no test in some worlds: the table names them for the whole family and K9 accepts it"""
        inp = T.Inputs(c1_smoke(), BARS); S0 = full_store(); ch0, _, _ = full_table(S0, inp); S1 = {k: {q: v.copy() for q, v in A.items()} for k, A in S0.items()}
        for fam, ty, k, i, v in (('CMR', 'PW', 'CMR_ph', (34, 0, 3, 0), math.nan), ('CMR', 'W0', 'CMR_v', (2, 3), 0.), ('CMR', 'SR', 'CMR_ph', (5, 1, 2, 0), math.nan), ('CMQ', 'SR', 'CMQ_v', (4, 1, 0), 0.), ('TFR', 'HW', 'TFN_v', (6, 2, 0), 0.), ('TFR', 'PW', 'TFR_v', (115, 4, 2), 0.), ('TFB', 'PW', 'TFB_v', (0, 0, 0), 0.)): S1[(fam, ty)][k][i] = v
        S1[('CMR', 'PW')]['CMR_s3'][61, 2, 0] = math.nan; ch, rw, _ = full_table(S1, inp); got = {}
        for r in rw:
            if r['kind'] == 'world_without_a_test' and r['arm'] not in H.ARMS: got.setdefault((r['arm'], r['world_type'], r['cell']), []).append((r['reason'], r['note'].split('world numbers ')[1]))
        L_ = lambda f: G.SPEC[f]['labels']; want = {}
        for f, ty, c, w, m, z in (('CMR', 'PW', 3, K.NO_EVENT, 0, 4), ('CMR', 'W0', 0, K.NO_VAR, 3, 2), ('CMR', 'SR', 0, K.NO_EVENT, 1, 5), ('CMQ', 'SR', 0, K.NO_VAR, 1, 4), ('TFR', 'HW', 0, "HW's noise construction: " + K.NO_VAR, 2, 6), ('TFR', 'PW', 11, K.NO_VAR, 4, 5), ('TFB', 'PW', 0, K.NO_VAR, 0, 0)):
            for l in L_(f): want.setdefault((l, ty, str(c)), []).append((w if l == L_(f)[m] else f'{w} in {L_(f)[m]}', str(z)))
        want.setdefault((L_('CMR')[2], 'PW', '6'), []).append((K.NO_WINDOW, '1')); line = {r['arm']: r['worlds_without_a_test'] for r in rw if r['kind'] == 'arm'}; said = all('more than 1%' in line[a] and f"{t} cell {c} 10.0%" in line[a] if t == 'PW' else f'{t} 10.0%' in line[a] for a, t, c in want); keep = T.frame_no_test
        try: T.frame_no_test = lambda no, m, j, lab, worlds: {w: worlds[m & x[:, j]].tolist() for w, x in no.items() if (m & x[:, j]).any()}; old = [k for k, v in full_table(S1, inp)[0].items() if not v]
        finally: T.frame_no_test = keep
        return all(ch0.values()) and all(ch.values()) and got == want and said and old == ["worlds without a test named, and over 1% of a cell in the arm's row", 'every world without a test named by its number'], f"K9 on an invented store with every arm and cell: {all(ch0.values())}; with seven worlds in which one member alone has a variance of 0 or a phase without an event, and one with an empty S3 segment: {all(ch.values())}; the {len(got)} cells name the world for every member of the family, with the member that has none (the empty segment for its own member) {got == want}, and so do the arms' rows {said}; naming it for that member alone would fail K9 {old}"
    R.run('C2-no-test-k9', 'one member without a test: the table and K9', no_test_k9)

    def sr_delta():
        """SR's frame units and rules are evaluated at delta* and at no other effect, and no cell of SR holds a mean at effect 0 (C1's Family forms cell means in memory and does not use them there)"""
        seen = {}; keep = K.FramePower.at; S0 = full_store(); inp = T.Inputs(c1_smoke(), BARS); stop = []
        def at(self, k, parts=False): seen.setdefault((step, self.ty == 'SR'), set()).add(k); return keep(self, k, parts)
        try:
            K.FramePower.at = at; step = 'unit'
            for (f, ty), A in S0.items():
                if f in T.FAMS: K.check_unit(f, ty, A)
            step = 'table'; need = {k: {t: 10 for t in K.SETS[k]} for k in RUN.KEYS}; o = T.analyse(S0, inp, need, None, H.lot_table(W.levels()), True); hv = []
            for a in H.ARMS:
                for r in o.cells[a]:
                    if r['ty'] == 'SR': p = r['ev'].passes; r['ev'].passes = lambda arm, d, *x, _p=p, **k: (hv.append(d), _p(arm, d, *x, **k))[1]
            T.readings(S0, inp, o)
        finally: K.FramePower.at = keep
        for k, i in (('CMQ_m', (3, 0, 0, 0)), ('CMQ_s3', (3, 1, 0, 1))):
            B = {q: v.copy() for q, v in S0[('CMQ', 'SR')].items()}; B[k][i] = math.nan
            try: K.check_unit('CMQ', 'SR', B); stop.append(False)
            except ValueError: stop.append(True)
        sr = [r for v in o.cells.values() for r in v if r['ty'] == 'SR']; rest = [r for f in T.FAMS for l in G.SPEC[f]['labels'] for r in o.cells[l] if r['ty'] != 'SR']; none = not any(k in r for r in sr for k in ('mean_at_0', 'ceiling')) and all('mean_at_0' in r for r in rest); one = {k: v for k, v in seen.items() if k[1]}
        return one == {('unit', True): {1.}, ('table', True): {1.}} and seen[('unit', False)] == {0., 1.} and 0. in seen[('table', False)] and set(hv) == {H.DELTA} and none and all(stop), f"the effects (in delta*) at which SR's units and rules are evaluated: {sorted(one.values(), key=str)}, those of the other world types at the unit {sorted(seen[('unit', False)])}; the harvest arms' readings on SR at {sorted(set(hv))} points a year alone; none of the {len(sr)} cells of SR holds a mean at effect 0 or a ceiling {none}; a value of an SR unit that is not finite still stops it {stop}"
    R.run('C2-sr-delta', 'SR is evaluated at delta* and at no other effect', sr_delta)

    def windows():
        """a window without an event (CMR): that member does not pass, for an S3 segment at its sigma-bar only; the others are untouched; harvest worlds without a test are named; the line above 1%"""
        A = grow(fam_arrays('CMR'), 'CMR', 300, 21); A['worlds'] = np.arange(300) + 7000; B = {k: v.copy() for k, v in A.items()}; x0 = K.FramePower('CMR', 'PW', A, A['cells'], 'holm', bar=1.).at(6.); w = int(np.flatnonzero(x0[:, 0].all(1))[0]); u = int(np.flatnonzero(x0[:, 1].all(1) & (np.arange(300) != w))[0])
        B['CMR_m'][w, 0, 1] = math.nan; B['CMR_s3'][u, 1, 1] = math.nan; x1 = K.FramePower('CMR', 'PW', B, B['cells'], 'holm', bar=1.).at(6.); want = x0.copy(); want[w, 0] = False; want[u, 1, 1] = False; gate = np.array_equal(x1, want) and x1[u, 1, 0]; stop = []
        for f, k, i in (('CMQ', 'CMQ_m', (3, 0, 0, 1)), ('TFR', 'TFR_s3', (3, 0, 0, 1))):
            C = {q: v.copy() for q, v in grow(fam_arrays(f), f, 300, 21).items()}; C[k][i] = math.nan
            try: K.check_unit(f, 'PW', C); stop.append(False)
            except ValueError: stop.append(True)
        inp = T.Inputs(c1_smoke(), BARS); c = T.frame_cells('CMR', {('CMR', 'PW'): B}, inp, (1.,)); lab = G.SPEC['CMR']['labels']; nm = [sorted(i for r in c[a] for i in r['no_test_worlds'].get(K.NO_WINDOW, [])) for a in lab]; name = nm == [[7000 + w], [7000 + u], [], []]; line = [T.no_test_text(c[a]) for a in lab]; few = line[2] == 'none' and all('at most 1%' in x or 'more than 1%' in x for x in line[:2])
        D = {k: v.copy() for k, v in A.items()}; i0 = np.flatnonzero(D['cells'] == 0); D['CMR_v'][i0[:len(i0) // 20 + 1], 2] = 0.; big = T.no_test_text(T.frame_cells('CMR', {('CMR', 'PW'): D}, inp, (1.,))[lab[0]]); sh = (len(i0) // 20 + 1) / len(i0); big_ok = big.startswith('more than 1%') and big.endswith(f'PW cell 0 {sh:.1%}'); hv = []
        for arm, k in (('HV1', 'hv1'), ('HV2-buy', 'hv2_buy'), ('HV2-soft', 'hv2_soft'), ('MV1', 'mv1')):
            X, cl = fake(arm, 240, 61); st = dict(X=X, cl=cl, cells=np.zeros(240, int), worlds=np.arange(240) + 500); r = T.harvest_arm(arm, {(arm, 'PW'): st}, inp, (H.DELTA,))[0]; ev = H.Evaluator(arm, X, cl, inp.cen); hv2 = arm.startswith('HV2'); none = [np.flatnonzero(~ev.valid(k, g, ev.g(k, gate=g))) + 500 for g in range(H.NG)] if hv2 else [np.flatnonzero(ev.g(k, match='raw' if arm == 'MV1' else 'day')[:, 1] <= 0) + 500]
            got = [sorted(i for q, z in r['no_test_worlds'].items() if not hv2 or q.endswith(f', gate closed {g[0]:.0%} in episodes of {g[1]} days') for i in z) for g in (HV.GATES if hv2 else (None,))]; hv.append(got == [z.tolist() for z in none] and abs(r['no_test_max'] - max(map(len, none)) / 240) < 1e-12 and 'more than 1%' in T.no_test_text([r]))
        return gate and all(stop) and name and few and big_ok and all(hv), f"no event in S1i: that member never passes; none in one S3 segment: it passes at the other sigma-bar only; all other decisions equal {gate}; named by world number {name}; in a family with a value every day such a window stops the unit {stop}; the arm's row says '{big}'; HV1, HV2 and MV1: the named worlds are those without a variance or with a gate that never closes, per gate state {hv}"
    R.run('C2-no-window', 'windows without an event, harvest worlds without a test, the line above 1%', windows)

    def dispersion():
        """CMQ's reading at a planning dispersion: the statistics of a differential multiplied by f, recomputed from the series"""
        import l2_c2_frames as F2
        n = F.A3 * 24; g = g_(77); worst = 0.; xs, bs = [], []
        for h in F.CMQ_L: k = np.exp(g.normal(0., .5, n)) * 2.; xs.append(g.normal(.002, .05, n) * k); bs.append(k)
        stat = lambda f: F2.forecast_stats([f * x for x in xs], bs, F.CMQ_L, F.CMQ_L, 12., g_(5), 0); one = {f'CMQ_{k}': np.asarray(v, float)[None] for k, v in stat(1.).items()}; one['cells'] = np.zeros(1, int); own = one['CMQ_disp'][0, :, 3]
        for f in (.3, 4.):
            two = {f'CMQ_{k}': np.asarray(v, float)[None] for k, v in stat(f).items()}
            for j in range(2):
                B = K.with_dispersion(one, 'CMQ', f * own[j])
                for k in ('m', 's3', 'v', 'ph'): x, y = B[f'CMQ_{k}'][0, j], two[f'CMQ_{k}'][0, j]; ok = np.isfinite(y); worst = max(worst, float((np.abs(x - y)[ok] / (np.abs(y)[ok].max() + 1e-300)).max())) if (np.isfinite(x) == ok).all() else math.inf
                for k in ('z', 'zk'): x, y = B[f'CMQ_{k}'][0], two[f'CMQ_{k}'][0]; worst = max(worst, float(np.abs(x[..., [j, j + 2]] - y[..., [j, j + 2]]).max() / np.abs(y).max()))
                x, y = B['CMQ_C'][0], two['CMQ_C'][0]; q = np.ix_([j, j + 2], [j, j + 2]); worst = max(worst, float(np.abs(x[q] - y[q]).max() / np.abs(y[q]).max()))
        A = grow(fam_arrays('CMQ'), 'CMQ', 1200, 33); A['cells'] = np.arange(1200) % 12; A['worlds'] = np.arange(1200); keep = {k: v.copy() for k, v in A.items()}; B = K.with_dispersion(A, 'CMQ', .55); same = all(np.array_equal(A[k], keep[k], equal_nan=True) for k in A); at0 = np.array_equal(K.FramePower('CMQ', 'PW', B, B['cells'], 'holm').at(0., True)[1]['test'], K.FramePower('CMQ', 'PW', A, A['cells'], 'holm').at(0., True)[1]['test']); f = .55 / np.array([[A['CMQ_disp'][A['cells'] == c, j, 3].mean() for j in (0, 1)] for c in range(12)])[A['cells']]; avg = np.allclose(B['CMQ_m'][:, :, 0], A['CMQ_m'][:, :, 0] * f[:, :, None], rtol=1e-12, equal_nan=True)
        inp = T.Inputs(c1_smoke(), BARS); keys = K.SETS['CMQ']; W0 = {k: v[:100].copy() for k, v in A.items()}; W0['cells'][:] = 0; st = {('CMQ', 'PW'): A, ('CMQ', 'W0'): W0}; d = T.cmq_dispersion(st, inp, 100); part = T.cmq_dispersion(st, inp, 101); reads = True; proc = inp.proc['CMQ']
        for j, l in enumerate(G.SPEC['CMQ']['labels']):
            p, half, o = d[l]; ys = [p[x][0] for x in T.DISP]; pl = [min(K.FramePower('CMQ', ty, Q, Q['cells'], proc, tight=inp.tight).at(1.)[Q['cells'] == c, j].mean(0).min() for ty, S_ in st.items() for Q in (K.with_dispersion(S_, 'CMQ', x),) for c in np.unique(Q['cells'])) for x in T.PLAN_DISP]; reads &= [p[x][0] for x in T.PLAN_DISP] == pl and (half is None and min(ys) >= .5 or half is not None and abs(np.interp(half, T.DISP, ys) - .5) < 1e-9) and all(q[2].startswith('PW') for q in part[l][0].values())
        return worst < 1e-9 and same and at0 and avg and reads, f"every statistic of a differential times 0.3 and times 4 recomputed from the series equals the scaled one (largest relative difference {worst:.0e}); a cell's mean dispersion is the target {avg}; the decisions at effect 0 do not change {at0}; the stored worlds are untouched {same}; the readings are the smallest power over PW and W0, PW alone when W0 is short, and the dispersion with power 0.5 is read on their line {reads}"
    R.run('C2-dispersion', "CMQ's power at the planning dispersions (a reading)", dispersion)

    def stats():
        """the stored statistics of the main span are C1's on the same arrays; the second S3 segment is averaged as the first"""
        w = 0.; g = g_(6)
        for L in (1, 2, 4, 12, 24):
            x = g.standard_normal(FR.ND2 * 24); x[g.random(len(x)) < .01] = np.nan; d = F.daily(x, L, 1)[0]; y = x.copy(); y[F.AE * 24:F.A3 * 24] = x[F.ND * 24:FR.ND2 * 24]; d2 = F.daily(y, L, 1)[0]; w = max(w, abs(FR.second(x, L) - np.nanmean(d2[F.AE:F.A3])))
        for wd in (905, 906): a, b = FR.order(wd, 'first', 'second'); w += 0. if (a, b) == (('first', 'second') if wd % 2 == 0 else ('second', 'first')) else 1.
        p = P.minute_path('CMQ', 1, 7, 905, F.NDW); rv = W.hourly_rv5(p[0], FR.ND2); hv, s = F.daily_inputs(rv, p[0][1439::1440]); o = FR.cmq(*p[:3], hv, s, g_(7), 905); n = F.ND * 1440; rv1 = W.hourly_rv5(p[0][:n], F.ND); hv1, s1 = F.daily_inputs(rv1, p[0][:n][1439::1440]); c = F.cm_families(p[0][:n], p[1][:n], p[2][:n], hv1, s1, 1, 7, 905); r = FR.cmr(*p[:3], hv, s, g_(7), 905); e = 0.
        for k in ('m', 'v', 'C', 'ph'): e = max(e, float(np.nanmax(np.abs(o[f'CMQ_{k}'] - c[f'CMQ_{k}']))), float(np.nanmax(np.abs(r[f'CMR_{k}'] - c[f'CMR_{k}']))))
        first = 1 if 905 % 2 else 0; e = max(e, float(np.abs(o['CMQ_s3'][:, 0, first] - c['CMQ_m'][:, 0, 3]).max()), float(np.abs(r['CMR_s3'][:, first] - c['CMR_m'][:, 3]).max()), float(np.abs(r['CME_m'][:, 0] - c['CMR_mev']).max())); return w < 1e-12 and e < 1e-10, f'the second segment is averaged as the first (error {w:.0e}); with both segments present the screen statistics, phases, variances and the first S3 mean of CMQ and CMR equal the statistics C1 computes on the same path cut after the first one (largest error {e:.0e})'
    R.run('C2-fam-stats', "the screen statistics are C1's, the S3 means are those of both segments", stats)

    def cmr():
        """the event-weighted estimate, its variance and the per-event SD against plain sums"""
        p = P.minute_path('CMR', 1, 7, 907, F.NDW); rv = W.hourly_rv5(p[0], FR.ND2); hv, s = F.daily_inputs(rv, p[0][1439::1440]); o = FR.cmr(*p[:3], hv, s, g_(8), 907); sig = np.sqrt(hv); e = 0.; lc, lh, ll = p[:3]
        for j, (h, side) in enumerate(F.CMR_ARMS):
            Y, B, Sr, N, _ = F.cmr_events(lc, lh, ll, sig, s, h * 60, 5 if h == 1 else 60, F.A17, F.A18, FR.ND2, FR.LAST2, F.MOVE); u = 1 if side > 0 else 0; y = Y[u].sum(1)[F.A18:F.AE]; k = N[u].sum(1)[F.A18:F.AE]; th = y.sum() / k.sum(); q = (y - th * k) / k.mean(); e = max(e, abs(o['CME_m'][j, 0] - th), abs(o['CME_v'][j] / (LS.lrv(q, .1 * len(q)) / len(q)) - 1), abs(o['CME_x'][j, 0] - B[u].sum(1)[F.A18:F.AE].sum() / k.sum()))
            sel = N[u][F.A18:F.AE]; e = max(e, abs(o['CME_ph'][j, 0, 0] - Y[u][F.A18:F.AE][:, 0].sum() / sel[:, 0].sum())); D = []                      # per-event values by a plain loop over the first 250 scored days
            for d in range(F.A18, F.A18 + 250):
                up = s[d] > 0
                if up != (u == 0): continue
                step = 5 if h == 1 else 60
                for q0 in range(1440 // step):
                    t0 = d * 1440 + q0 * step; t1 = t0 + h * 60; op = lc[t0 - 1]; hit = np.flatnonzero(ll[t0:t1] <= op + math.log(1 - F.MOVE)) if up else np.flatnonzero(lh[t0:t1] >= op + math.log(1 + F.MOVE))
                    if len(hit) and hit[0] <= h * 60 - 3: m = hit[0]; D.append((lc[t1 - 1] - lc[t0 + m + 1]) / math.sqrt((h * 60 - m - 2) / 1440.) / sig[d])
            z = FR.event_sd(lc, lh, ll, sig, s, h * 60, 5 if h == 1 else 60, F.A18, F.A18 + 250, FR.LAST2, F.MOVE)[u]; e = max(e, abs(z[0] - sum(D)), abs(z[1] - sum(x * x for x in D)), abs(z[2] - len(D)))
        return e < 1e-8, f'the ratio of the day sums with the variance of its influence values on the fixed-b estimator, phases and basis points; sum, sum of squares and number of the events over 250 days by a plain loop (largest error {e:.0e})'
    R.run('C2-cmr-events', "CMR's event-weighted estimate and per-event SD against plain sums", cmr)

    def planted():
        """a planted improvement moves the mean and the variance of the daily series as registered; power grows with it"""
        A = grow(fam_arrays('TFB'), 'TFB', 400, 9); f = K.FramePower('TFB', 'PW', A, A['cells'], 'holm', bar=3.); ok0 = f.at(0.).mean((0, 2)); up = [f.at(k).mean((0, 2)) for k in (1., 4., 16.)]; mono = bool((np.diff(np.array(up), axis=0) >= -1e-12).all() and up[-1].min() > .9); _, q = f.at(0., True); _, q1 = f.at(1., True); cond = 'b75_conditions' in q and bool(q1['b75_conditions'].all()); d = .01; q = f.f[0]; s = q.at(d); m = (1 - d) * q.md[:, :, 0] + d * q.mL[:, :, 0]; e = float(np.abs(s['M'][:, :, 0] - m).max())
        cz = [float(np.abs(np.array([q.md[A['cells'] == c, j, 0].mean() for c in np.unique(A['cells'])])).max()) for j in (0, 1)]; bar = f.at(1.) & ~(f.at(1., True)[1]['t'][:, :, None] >= 3.); return mono and cond and e < 1e-15 and max(cz) < 1e-15 and not bar.any() and ok0.max() < .2, f"power at 1, 4 and 16 x delta*: {[round(float(x.min()), 2) for x in up]} (invented noise), at 0: {ok0.max():.3f}; every cell's null mean is 0 after centring; B7.5's conditions are met under a plant; no pass below the seen bar"
    R.run('C2-plant', 'centring, planting and the seen bar', planted)

    def hwn():
        A = fam_arrays('TFR', (4,), 4, 908); z = A['TFN_m'][:, :, 0, 0] - A['TFR_m'][:, :, 0, 0]; f = K.FramePower('TFR', 'HW', A, A['cells'], 'holm', src='TFN'); a = f.f[0].md[:, :, 0]; e = float(np.abs(a - (A['TFN_m'][:, :, 0, 0] - A['TFR_m'][:, :, 0, 0].mean(0))).max()); g = float((z.mean(0) / A['TFR_m'][:, :, 1, 0].mean(0)).mean()); lab = G.SPEC['TFR']['labels']; inp = T.Inputs(c1_smoke(), BARS); B = {k: v.copy() for k, v in A.items()}; B['TFN_v'][1, 3, 0] = 0.; got = {l: r[0] for l, r in T.frame_cells('TFR', {('TFR', 'HW'): B}, inp, (1.,)).items()}; ok = [0, 2, 3]
        gain = [sum(z[w, j] for w in ok) / sum(A['TFR_m'][w, j, 1, 0] for w in ok) for j in range(5)]; al = sum(z[w, j] for w in ok for j in range(5)) / sum(A['TFR_m'][w, j, 1, 0] for w in ok for j in range(5)); printed = all(close(got[l]['gain'], gain[j]) and close(got[l]['gain_all'], al) and f'{gain[j]:.4f}' in T.tfr_note(got[l]) for j, l in enumerate(lab)); less = max(gain) < .045
        return e < 1e-15 and (z > 0).all() and .01 < g < .12 and printed and less, f"the noise construction at delta*: its gain over the null arm is positive in every world and member and it is centred on the null's mean (error {e:.0e}); the realised gain per frame and over the five frames, as a share of benchmark (a)'s loss, is what the table prints {printed}, and it is below delta* in every frame {less} (consequence (i))"
    R.run('C2-hw-noise', "HW's noise construction at delta*", hwn)

# ===================================================================================================================== TWF, the gate, the table
def t_gate(R):
    def twf():
        b = K.ld_bounds(np.arange(1, 27) / 26, .05); v = np.abs(b[-3:] - [1.931, 1.890, 1.853]).max() < 1.5e-3; r = K.twf_power(20000); null = [x for x in r if x['effect'] == 0. and x['law'] == 'normal']; size = max(x['power'] for x in null); x = next(q for q in r if q['effect'] == .15 and q['dispersion'] == 1.5 and q['law'] == 'normal'); from_ = float(st.norm.sf(st.norm.isf(.0125) - .15 / 1.5 * math.sqrt(x['fills_mean']))); mono = all(np.all(np.diff([q['power'] for q in r if q['law'] == l and q['dispersion'] == d]) >= 0) for l in ('normal', 'Student-t(4)') for d in (1., 1.25, 1.5))
        t = np.arange(196, 731, 28); return v and size < .0125 + 3 * math.sqrt(.0125 / 20000) and abs(x['power_single_look'] - from_) < .015 and x['power'] <= x['power_single_look'] + .01 and abs(x['fills_mean'] - .28 * t[-1]) < 1 and mono, f'the last three boundaries at alpha 0.05 with 26 looks {np.round(b[-3:], 3).tolist()} (D5: 1.931, 1.890, 1.853); false passes {size:.4f} at alpha 0.0125; a single look has power {x["power_single_look"]:.3f} at dispersion 1.5 (normal formula {from_:.3f}); power grows with the effect {mono}'
    R.run('C2-twf', "TWF: the group-sequential boundaries, size and power", twf)

    def gate():
        arm = {a['arm']: a for a in K.ARMS}; mk = lambda ty, c, n, p, **k: dict(ty=ty, cell=c, n=n, at=dict(power=p, s3=[p, p], s3i=0, gate=None, sign=None), low={0.: 0., 1.: p, 2.: 1.}, differs=True, **k); need = dict(PW=400, SR=400); pw = lambda n, p: [mk('PW', c, n, p + .01 * c) for c in range(12)]; T_ = ('PW', 'SR')
        inp = T.Inputs.__new__(T.Inputs); inp.cal_h = True; inp.desc = False; f = lambda cells, need=need: T.binding(cells, need, T_); a = f(pw(400, .6) + [mk('SR', 0, 400, .3)]); b = f(pw(400, .6) + [mk('SR', 0, 200, .3)]); c = f(pw(300, .52)); lab = lambda x, comp, name='HV1', **k: T.label(arm[name], x, comp, inp, **k)[0]
        r = dict(binds_on_SR=a[0]['ty'] == 'SR' and a[2] and lab(a[0], True).startswith('estimate'), rule_b_PW_alone=b[0]['ty'] == 'PW' and b[1] == ['PW'] and not b[2] and lab(b[0], b[2]) == 'test', rule_b_near=lab(c[0], c[2]).startswith('estimate') and lab(c[0], True) == 'test', capped=lab(c[0], True, capped=True).startswith('estimate'), below=lab(mk('PW', 0, 400, .499), True).startswith('estimate'), at_half=lab(mk('PW', 0, 400, .5), True) == 'test', merged=lab(mk('PW', 0, 400, .9), True, 'HV2-soft', soft_merged=True).startswith('not run') and lab(mk('PW', 0, 400, .9), True, 'HV2-buy', soft_merged=True) == 'test')
        few = lambda p, n, **k: T.label(arm['HV1'], mk('PW', 0, n, p), False, inp, **k); r['few_worlds'] = few(1., 4)[0].startswith('estimate') and few(1., 5)[0] == 'test' and K.se(1., 4) == 0. and few(.2, 4)[0].startswith('estimate')      # 4 worlds that all pass are within 2 SE of 0.5, with the SE of a rate of 0.5
        r['a_cell_without_a_world'] = T.pw_gaps(pw(300, .9)[:7], T_) == [7, 8, 9, 10, 11] and few(.9, 300, gaps=[7])[0].startswith('estimate') and few(.9, 300)[0] == 'test'; r['arm_without_a_world'] = T.label(arm['CMR-4h R-up'], None, False, inp, lost=True)[0].startswith('estimate') and T.label(arm['TWF'], None, False, inp, lost=True)[0] == 'forward-descriptive'
        inp.cal_h = False; r['rule_d'] = lab(mk('PW', 0, 400, .9), True).startswith('estimate') and lab(mk('PW', 0, 400, .9), True, 'CMQ-4h') == 'test'; inp.cal_h = True; inp.desc = True; r['descriptive_only'] = lab(mk('PW', 0, 400, .9), True) == 'test, every pass descriptive-only'; r['twf'] = lab(mk('d', 0, 20000, .79), True, 'TWF') == 'forward-descriptive' and lab(mk('d', 0, 20000, .8), True, 'TWF') == 'promotable'; r['no_difference'] = T.label(arm['MV1'], None, True, inp)[0].startswith('estimate')
        e = K.mde([0, 1, 2, 4], [0., .4, .8, 1.]); r['mde'] = e == 2. and K.mde([0, 1], [0., .5]) is None and close(K.mde([0, 1, 2], [0., .6, 1.]), 1.5); return all(r.values()), f'{r}'
    R.run('C2-gate', 'binding power, the power gate and the cut rules (b) and (d)', gate)

    def more():
        o = T.Result(); mk = lambda ty, c, n, p: dict(ty=ty, cell=c, n=n, at=dict(power=p)); o.cells = {'HV1': [mk('PW', 0, 400, .46), mk('PW', 1, 400, .54), mk('PW', 2, 400, .56), mk('SR', 0, 2000, .5)], 'HV2-buy': [mk('PW', 0, 400, .3), mk('PW', 1, 400, .5)], 'TFR-1h': [mk('HW', 0, 1000, .49)], 'TFR-2h': [mk('HW', 0, 1000, .2)]}; o.arm = {k: dict(b=min(v, key=lambda r: r['at']['power']), complete=True) for k, v in o.cells.items()}; p = T.more(o, None); o.arm['HV1']['complete'] = False; q = T.more(o, None)
        hv = next(a for a in K.ARMS if a['arm'] == 'HV1'); o.cut = False; o.arm['HV1']['complete'] = True; end = [T.ended(o, hv, c, k) for c, k in ((2000, ()), (2000, ('HV1',)), (400, ()), (400, ('HV1',)))]; o.arm['HV1']['b'] = mk('PW', 5, 400, .2); end.append(T.ended(o, hv, 2000, ('HV1',))); o.cut = True; end.append(T.ended(o, hv, 2000, ())); end.append(T.ended(o, next(a for a in K.ARMS if a['arm'] == 'TWF'), 2000, ())); says = end == [T.ADD_OPEN, T.ADD_BUDGET, T.add_cap(400), T.add_cap(400), T.ADD_NONE, T.ADD_MIN, T.ADD_TWF]
        u = RUN.round_units(1, p, 120.); w = {x[1]: sorted(x[2]) for x in u}; return p == {'HV1': [('PW', 0, 400, 800), ('PW', 1, 400, 800)], 'TFR': [('HW', 0, 1000, 1400)]} and q == {'TFR': [('HW', 0, 1000, 1400)]} and sum(x[3] for x in u) == 1200 and w['TFR|HW'][-1][0] == 0 and all('_more1_' in x[0] for x in u) and says, f'400 more worlds for the cells within 2 SE of 0.5 of an arm whose binding power is, never beyond 2,000, never for an arm short of its minimum: {p}; the row says what ended them (no cell asks, the cap, the budget, a cut minimum pass) {says}'
    R.run('C2-more', 'the added worlds of L2.B', more)

    def whole():
        """analyse() on an invented store in which HV2-soft fails the gate: every binding power, and the powers in the family that stays, by the plain rules"""
        inp = T.Inputs(c1_smoke(), BARS); inp.cen = cen(); store = {}; n = 10
        for i, arm in enumerate(H.ARMS):
            for ty, nc in (('PW', 12), ('SR', 1)): X, cl = fake(arm, nc * n, 70 + 2 * i + nc); X[..., :7] *= .12 if arm != 'HV2-soft' else 1.5; store[(arm, ty)] = dict(X=X, cl=np.maximum(cl, 1), cells=np.repeat(np.arange(nc), n), worlds=np.tile(np.arange(n), nc))
        inp.cen.bar = 1.; o = T.analyse(store, inp, n, None, H.lot_table(W.levels()), True); kept = o.kept(H.ARMS); c = cen(); c.bar = 1.; worst = 0.
        def plain(arm, fams):
            ix = {x[:6]: i for i, x in enumerate(H.plan(arm)[1])}; out = []
            for ty in ('PW', 'SR'):
                A = store[(arm, ty)]; m = [int(np.sum(A['cells'] == q)) for q in np.unique(A['cells'])]; assert set(m) == {n}
                for fam in fams:
                    for sign in H.SIGNS[arm]:
                        for g in range(6): r = np.array([slow_pass(arm, x, k, ix, c, 2., sign, g, fam) for x, k in zip(A['X'], A['cl'])]).reshape(-1, n, 2).mean(1); out.append(r.min())
            return min(out)
        for a in H.ARMS: worst = max(worst, abs(o.arm[a]['b']['at']['power'] - plain(a, (H.ARMS,) if a == 'MV1' else (H.ARMS, H.ARMS[:3]))))
        aft = {a: plain(a, (tuple(kept),)) for a in kept}; e2 = max([abs(o.after[a] - aft[a]) for a in kept] or [1.]); sr0 = [r for v in o.cells.values() for r in v if r['ty'] == 'SR' and set(r['low']) != {2.}]; only = all(p == min(r['low'][k] for r in o.cells[a] if r['ty'] == 'PW') for a in H.ARMS for k, p in o.arm[a]['curve']); spec = {a['arm']: a for a in K.ARMS}; irs = []
        for a in ('HV2-buy', 'HV2-soft'):
            b = o.arm[a]['b']; j = [i for i, x in enumerate(H.plan(a)[1]) if x[0] == a.lower().replace('-', '_') and x[3] == b['at']['gate'] and x[4] == 'day' and not x[5]]; A = store[(a, b['ty'])]; Y = A['X'][A['cells'] == b['cell']][:, j[0]]; te = Y[Y[:, 1] > 0, 7].mean() * math.sqrt(365) * 100; irs.append(len(j) == 1 and close(T.ir(spec[a], b, 2., b['at']['gate']), 2. / te) and abs(2. / te - 2. / b['te']) > 1e-6 and close(T.te_of(b, b['at']['gate'], True), Y[:, 7].mean() * math.sqrt(365) * 100))
        q = dict(curve={1.: np.zeros((1, 6, 2, 2)) + .5, 3.: np.ones((1, 6, 2, 2))}); q['curve'][1.][0, 4] = .4; q['curve'][3.][0, 2] = .6; at = [T.gate_at(q, e) for e in (1., 1.2, 2.9, 3.)]; irs.append(at == [4, 4, 2, 2])
        return worst < 1e-12 and e2 < 1e-12 and 'MV1' in kept and len(kept) < 4 and o.after['MV1'] != o.arm['MV1']['b']['at']['power'] and not sr0 and only and all(irs), f"binding powers {({a: round(o.arm[a]['b']['at']['power'], 2) for a in H.ARMS})}: equal to the plain rules' minimum over cells, gate states, signs, family sizes and S3 segments (error {worst:.0e}); {kept} stay, and their powers in that family {({a: round(v, 2) for a, v in o.after.items()})} equal the plain rules too (error {e2:.0e}); SR enters at delta* only {not sr0}, the grid and the MDE80 come from PW {only}; HV2's IR uses the tracking error of the gate state that binds {all(irs)}"
    R.run('C2-analyse', 'the binding power and the family after the gate, end to end on an invented store', whole)

    def tracking():
        """the tracking error of a harvest cell, and the IR built on it, over the worlds that have a test; the mean over all worlds beside it"""
        inp = T.Inputs(c1_smoke(), BARS); inp.cen = cen(); ok = []; pt = math.sqrt(365.) * 100
        for i, (arm, nm) in enumerate((('HV1', 'hv1'), ('HV2-buy', 'hv2_buy'), ('HV2-soft', 'hv2_soft'))):
            X, cl = fake(arm, 80, 600 + i); ix = {s[:6]: k for k, s in enumerate(H.plan(arm)[1])}; X[:50, [k for s, k in ix.items() if s[0] == nm]] = 0.; cl[50:55, :, 0] = 0; r = T.harvest_arm(arm, {(arm, 'PW'): dict(X=X, cl=cl, cells=np.zeros(80, int), worlds=np.arange(80))}, inp, (H.DELTA,))[0]
            for g in range(H.NG) if arm != 'HV1' else (None,):
                y = X[:, ix[(nm, 'p05', 1000, -1 if g is None else g, 'day', False)]]; w = [k for k in range(80) if y[k, 1] > 0 and (g is None or cl[k, g, 0] > 0 and cl[k, g, 1] > 0)]; a = sum(y[k, 7] for k in w) / len(w) * pt; b = sum(y[:, 7]) / 80 * pt; ok.append(close(T.te_of(r, g), a) and close(T.te_of(r, g, True), b) and b < .5 * a and close(T.ir(dict(family_key=arm), r, 2., g), 2. / a))
            if arm == 'HV1': z = X[:, ix[('hv1', 'p05', 85, -1, 'day', False)]]; ok.append(close(r['te_85'], z[z[:, 1] > 0, 7].mean() * pt) and close(r['te_85_all'], z[:, 7].mean() * pt))
        X, cl = fake('HV1', 20, 610); X[:, :, 1] = 0.; r = T.harvest_arm('HV1', {('HV1', 'PW'): dict(X=X, cl=cl, cells=np.zeros(20, int), worlds=np.arange(20))}, inp, (H.DELTA,))[0]; none = T.ir(dict(family_key='HV1'), r, 2.) is None and RUN.table([dict(te=T.te_of(r))]) == 'te\n""\n'
        return all(ok) and none, f'{len(ok)} comparisons of HV1 and of HV2 in six gate states with 62% to 70% of the worlds without a test: the tracking error is the mean over the others {all(ok)}, the IR divides by it, the mean over all worlds is kept beside it; a cell without any test has neither {none}'
    R.run('C2-te', 'the tracking error and the IR over the worlds that have a test', tracking)

    def cut_table():
        """the end of a run whose budget cut the minimum pass: labels, rows and K9 on an invented store in which most arms have no world"""
        import csv
        c1 = c1_smoke(); mu0 = list(csv.DictReader(open(os.path.join(SMOKE1, 'L2C_harvest_mu0.csv'), encoding='utf-8'))); inp = T.Inputs(c1, BARS); inp.cen = cen(); inp.cen.bar = 1.; store = {}
        for arm, ty, cells in (('HV1', 'PW', 12), ('HV1', 'SR', 1), ('HV2-buy', 'PW', 5), ('HV2-soft', 'SR', 1)): X, cl = fake(arm, cells * 10, 300 + cells); X[..., :7] *= .12; store[(arm, ty)] = dict(X=X, cl=np.maximum(cl, 1), cells=np.repeat(np.arange(cells), 10), worlds=np.tile(np.arange(10), cells))
        need = {k: {t: 10 for t in K.SETS[k]} for k in RUN.KEYS}; o = T.analyse(store, inp, need, None, H.lot_table(W.levels()), True, (), True); ex = [dict(kind='input', statistic='out/L2C.json', sha256='0' * 64), dict(kind='count', arm='HV1', worlds=120), dict(kind='runtime', statistic='together')]; rec = dict(kind='cut', statistic='minimum', reason='L2.B rule (b)', note='x'); mk = lambda extra: T.k9(RUN.table(T.rows(o, store, c1, mu0, T.readings(store, inp, o), extra)), mu0, c1, BARS); ok, ch = mk(ex + [rec]); no, ch2 = mk(ex); R_ = [r for r in csv.DictReader(io.StringIO(RUN.table(T.rows(o, store, c1, mu0, [], ex + [rec]))))]; A = {r['arm']: r for r in R_ if r['kind'] == 'arm'}; C = [r for r in R_ if r['kind'] == 'cell']
        est = [a for a in A if a not in ('HV1', 'HV2-buy')]; sr = 'parametric grid' in A['HV2-soft']['reason']; lab = all(A[a]['power_at_delta_star'] == T.CUT and A[a]['label'] == ('forward-descriptive' if a == 'TWF' else T.ESTIMATE) and 'cut rule (b)' in A[a]['reason'] for a in est); gap = A['HV2-buy']['label'] == T.ESTIMATE and ('7 of the 12' in A['HV2-buy']['reason'] or 'below 0.5' in A['HV2-buy']['reason']) and A['HV2-buy']['world_set_used'] == 'PW'; full = A['HV1']['world_set_complete'] == 'True'; miss = sum(r['worlds'] == '0' and 'cut rule (b)' in r['note'] for r in C); want = sum(len(K.cells_of(t)) for a in K.ARMS if a['arm'] != 'TWF' for t in K.SETS[a['family_key']]); fails = sorted(k for k, v in ch2.items() if not v)
        return ok and not no and lab and gap and full and miss == want - 19 and sr and len(C) == want and fails == sorted(["every arm's row says what ended its added worlds", 'every arm has a power and a label', 'every cell at its minimum number of worlds, or a recorded cut', 'every cell of the world sets printed', "worlds without a test named, and over 1% of a cell in the arm's row"]) and not T.analyse(store, inp, need, None, H.lot_table(W.levels()), True).arm.get('TFR-1h'), f'{len(est)} arms without a world, or without one of PW {sr}, are estimates (TWF forward-descriptive) and say why {lab}; an arm with 5 of 12 cells is an estimate {gap}; {miss} of {want} cells have a row that says the cut left them out; K9 accepts this with the recorded cut {ok} and refuses it without {fails}'
    R.run('C2-cut-table', "L2.B's cut rule (b) through labels, table and K9", cut_table)

    def cut_first():
        """a budget that ends before the first world of every harvest and frame arm (without and with TWF's draws), or after the first arms: the table and K9 stand"""
        import csv
        c1 = c1_smoke(); mu0 = list(csv.DictReader(open(os.path.join(SMOKE1, 'L2C_harvest_mu0.csv'), encoding='utf-8'))); inp = T.Inputs(c1, BARS); S0 = full_store(); need = {k: {t: 10 for t in K.SETS[k]} for k in RUN.KEYS}; lots = H.lot_table(W.levels()); order = [(k, t) for k in RUN.KEYS for t in T.pw_first(K.SETS[k])]; out = {}; lack = {}
        ex = [dict(kind='input', statistic='out/L2C.json', sha256='0' * 64), dict(kind='count', arm='x', worlds=0), dict(kind='runtime', statistic='together')]; rec = [dict(kind='cut', statistic='minimum', reason='L2.B rule (b)', note='x')]
        for what, k, twf in (('no unit at all', 0, False), ("TWF's draws alone", 0, True), ('HV1 on PW', 1, True), ('HV1 to HV2-buy on PW', 3, True), ('all but TFR on HW', len(order) - 1, True)):
            st_ = {q: S0[q] for q in order[:k]}; o = T.analyse(st_, inp, need, K.twf_power(200) if twf else None, lots, True, (), True); rows = T.rows(o, st_, c1, mu0, T.readings(st_, inp, o), ex); s = RUN.table(rows + rec); q = [r for r in csv.DictReader(io.StringIO(s)) if r['kind'] == 'arm']; have = {a for a, _ in order[:k]}
            none = [r for r in q if (r['arm'] == 'TWF' and not twf) or (r['arm'] != 'TWF' and next(a for a in K.ARMS if a['arm'] == r['arm'])['family_key'] not in have)]; out[what] = T.k9(s, mu0, c1, BARS)[0] and not T.k9(RUN.table(rows), mu0, c1, BARS)[0] and len(q) == 18 and all(r['label'] == ('forward-descriptive' if r['arm'] == 'TWF' else T.ESTIMATE) and r['power_at_delta_star'] == T.CUT for r in none); lack[what] = sorted(set(T.Row.MAYBE) - set(s.split('\n', 1)[0].split(',')))
        r = T.Row(a=1); empty = all(r[x] == '' for x in T.Row.MAYBE)
        try: r['share_of_worlds_without_a_tset']; strict = False
        except KeyError: strict = True
        return all(out.values()) and lack['no unit at all'] == sorted(T.Row.MAYBE) and not lack['all but TFR on HW'] and empty and strict, f"the table passes K9 with the recorded cut and fails it without, and every arm without a world is an estimate (TWF forward-descriptive): {out}; columns that no row fills then, which K9 reads as empty: {lack}; any other missing column still stops it {strict}"
    R.run('C2-cut-first', 'a budget that ends before the first world of an arm', cut_first)

    def many():
        """a cell in which most worlds have no test: the table names every one of them by its number, and K9 holds the list against the share"""
        import csv
        g = g_(33); ok = []
        for i in range(200): x = sorted(g.choice(2000, int(g.integers(1, 2001)), replace=False).tolist()); ok.append(T.numbers('x; world numbers ' + T.spans(x)) == x)
        ok += [T.spans([7]) == '7', T.spans([0, 1, 2, 5, 9, 10]) == '0-2, 5, 9-10', T.numbers('world numbers 1, 2 and more') == [], T.numbers('nothing') == [], T.spans(range(2000)) == '0-1999']
        c1 = c1_smoke(); mu0 = list(csv.DictReader(open(os.path.join(SMOKE1, 'L2C_harvest_mu0.csv'), encoding='utf-8'))); inp = T.Inputs(c1, BARS); store = {}; n = 120; want = {}
        for arm, nm in (('HV1', 'hv1'), ('HV2-buy', 'hv2_buy')):
            X, cl = fake(arm, 12 * n, 620 + len(store)); cl = np.maximum(cl, 1); z = X[..., 1] <= 0; X[z] = X[~z][0]; ix = {s_[:6]: k for k, s_ in enumerate(H.plan(arm)[1])}
            for c, state, m, what in ((9, 2, 85, 'var'), (9, 4, 60, 'open'), (3, 1, 71, 'var')):
                w = np.sort(g.choice(n, m, replace=False)); j = c * n + w
                if arm == 'HV1' and what == 'open': continue
                if what == 'open': cl[j, state, 1] = 0
                else: X[j, ix[(nm, 'p05', 1000, -1 if arm == 'HV1' else state, 'day', False)], 1] = 0.
                h = '' if arm == 'HV1' else f', gate closed {HV.GATES[state][0]:.0%} in episodes of {HV.GATES[state][1]} days'; want[(arm, str(c), (T.OPEN if what == 'open' else K.NO_VAR) + h)] = w.tolist()
            store[(arm, 'PW')] = dict(X=X, cl=cl, cells=np.repeat(np.arange(12), n), worlds=np.tile(np.arange(n), 12))
        need = {k: {t: n for t in K.SETS[k]} for k in RUN.KEYS}; o = T.analyse(store, inp, need, None, H.lot_table(W.levels()), True, (), True); ex = [dict(kind='input', statistic='out/L2C.json', sha256='0' * 64), dict(kind='count', arm='x', worlds=n), dict(kind='runtime', statistic='together'), dict(kind='cut', statistic='minimum', reason='L2.B rule (b)', note='x')]
        rows = T.rows(o, store, c1, mu0, [], ex); s = RUN.table(rows); good = T.k9(s, mu0, c1, BARS); got = {(r['arm'], r['cell'], r['reason']): T.numbers(r['note']) for r in csv.DictReader(io.StringIO(s)) if r['kind'] == 'world_without_a_test'}; caught = []
        cut = lambda x: {**x, 'note': x['note'].split('world numbers ')[0] + 'world numbers ' + ', '.join(map(str, T.numbers(x['note'])[:50])) + ' and more'}; one = lambda x: {**x, 'worlds': x['worlds'] - 1, 'note': x['note'].split('world numbers ')[0] + 'world numbers ' + T.spans(T.numbers(x['note'])[1:])}; k = next(i for i, r in enumerate(rows) if r['kind'] == 'world_without_a_test')
        for f in (cut, one): t = RUN.table([f(r) if i == k else r for i, r in enumerate(rows)]); caught.append([q for q, v in T.k9(t, mu0, c1, BARS)[1].items() if not v] == ['every world without a test named by its number'])
        return all(ok) and good[0] and got == want and all(caught), f'{len(ok)} lists of up to 2,000 numbers are written and read back {all(ok)}; cells with {sorted({len(x) for x in want.values()})} of {n} worlds without a test: the rows name every one of them by its number {got == want} and K9 holds {good[0]}; a list cut off after 50 numbers and one with a number missing fail that check alone {caught}'
    R.run('C2-all-named', 'every world without a test is named, whatever their number', many)

    def tab():
        """the finished smoke table: K9, and what the checks catch"""
        p = os.path.join(RUN.DEV, 'smoke', 'out', 'power.csv')
        if not os.path.exists(p): return False, 'cache/dev/C2/smoke/out/power.csv is missing: run the smoke run'
        c1 = c1_smoke(); import csv
        mu0 = list(csv.DictReader(open(os.path.join(SMOKE1, 'L2C_harvest_mu0.csv'), encoding='utf-8'))); s = open(p, encoding='utf-8').read(); ok, ch = T.k9(s, mu0, c1, BARS); rows = list(csv.DictReader(io.StringIO(s))); h = open(p[:-3] + 'sha256', encoding='utf-8').read().split()[0] == RUN.sha(p); caught = []
        for old, new in (('arm,TWF', 'arm,TWG'), (f"{RUN1.clean(BARS['CMR']['t_dsr'])}", '9.9'), (T.NOT_SR, '0.01'), ('zero_skill_mean', 'zero_skill_maen'), (T.ONLY_SR, '1.5'), ('\ncell,CMQ-4h,', '\ncall,CMQ-4h,'), ('\nworld_without_a_test,HV1', '\nworld_with_a_test,HV1'), ('more than 1% of the worlds', 'some of the worlds')): t = s.replace(old, new, 1); caught.append(t != s and not T.k9(t, mu0, c1, BARS)[0])
        hw = next(r for r in rows if r['kind'] == 'cell' and r['arm'] == 'TFR-2h' and r['world_type'] == 'HW'); t = s.replace(hw['realised_gain_on_hw'], ''); caught.append(t != s and [k for k, v in T.k9(t, mu0, c1, BARS)[1].items() if not v] == ["TFR's realised gain on HW beside its power"])
        for new in (T.ADD_OPEN, T.ADD_BUDGET, T.add_cap(2000)): t = s.replace(T.ADD_NONE, f'"{new}"', 1); caught.append(t != s and [k for k, v in T.k9(t, mu0, c1, BARS)[1].items() if not v] == ["every arm's row says what ended its added worlds"])
        sr = [r for r in rows if r['world_type'] == 'SR' and (r['rate_at_effect_0'] not in ('', T.NOT_SR))]; z = [r for r in rows if r['kind'] == 'grid' and float(r['effect']) == 0. and 'SR' in K.SETS.get(next((a['family_key'] for a in K.ARMS if a['arm'] == r['arm']), ''), ()) and r['reading'] == '' and 'without SR' not in r['note']]; bias = [r for r in rows if r['kind'] == 'cell' and r['arm'].startswith('CMR') and r['world_type'] != 'SR' and (r['mean_at_effect_0_uncentred'] == '' or r['rate_at_effect_0'] == '')]
        return ok and h and all(caught) and not bias and not sr and not [r for r in z if 'SR' in next(q for q in rows if q['kind'] == 'arm' and q['arm'] == r['arm'])['world_set_used']], f'K9 holds on the smoke table ({len(rows)} rows, 18 arms) {ok}, its hash {h}; a missing arm, a changed t_DSR, a printed SR rate at effect 0, a missing zero-skill mean, an MDE80 from SR, a missing cell, a world without a test that is not named, a missing line above 1%, a missing realised gain of TFR on HW and an arm whose row names a wrong end of its added worlds are caught {caught}; SR rows at effect 0: {len(sr)}'
    R.run('C2-table', 'power.csv: K9 and no statistic at effect 0 from SR', tab)

# ===================================================================================================================== the runner
def t_runner(R):
    mine = [os.path.join(l2t.R12, f) for f in sorted(os.listdir(l2t.R12)) if f.startswith('l2_c2_') and f.endswith('.py')]
    def scan():
        hits = l2_k4.spawn_calls(mine + [os.path.abspath(__file__)]); raw = [x for f in mine for x in lib.audit_raw_calls(f)]; src = {os.path.basename(f): open(f, encoding='utf-8').read() for f in mine}; reads = sorted((f, w) for f, s in src.items() for w in ('histstore', 's3_open', 's3_reads', '.m1(', 'store()', 'vault_open(', 'lib.minutes(') if w in s and not (w == 'lib.minutes(' and f == 'l2_c2_worlds.py')); one = src['l2_c2_worlds.py'].count('= lib.minutes(') == 1 and "lib.minutes('2014-01-01', '2025-12-09')" in src['l2_c2_worlds.py']
        return not hits and not raw and not reads and one, f'{len(mine)} files: no call that starts another program {not hits}; no raw name of a guarded function {not raw} {raw}; one data call, lib.minutes of 2014-01-01..2025-12-08 in sr_build {one}, no other {reads}'
    R.run('C2-scan', 'the C2 files start no other program and read market data in one place', scan)

    def rec():
        p = os.path.join(RUN.DEV, 'restart_test.json')
        if not os.path.exists(p): return False, 'cache/dev/C2/restart_test.json is missing: run cache/dev/C2/restart_test.sh'
        r = json.load(open(p, encoding='utf-8')); now = {f: RUN.sha(os.path.join(l2t.R12, f)) for f in RUN.CODE}; same = r['code'] == now; rd = json.load(open(os.path.join(RUN.DEV, 'READY.json'), encoding='utf-8')); match = all(rd['files'][f] == h for f, h in now.items()) and rd['mode'] == 'full' and rd['counts'] == json.loads(RUN.jdump(RUN.FULL))
        return same and match and r['ok'], f"run_full.sh at tiny counts in throw-away folders, on the present code {same}: a budget that ends inside the minimum pass reaches DONE.json {r['cut_of_the_minimum_pass']['exit'] == 0} with {r['cut_of_the_minimum_pass']['units_not_started']} units cut, one that ends inside the added worlds too {r['cut_of_the_added_worlds']['exit'] == 0}, and one that ends inside the second round of them {r['cut_of_a_later_round']['exit'] == 0}, with the same table after a restart {r['cut_of_a_later_round']['restarted_after_the_cut']['equal']}; one that ends before the first unit, or after TWF's draws, reaches it too, with {[x['estimates'] for x in r['cut_before_the_first_world'].values()]} arms as estimates; killed at {r['killed_at_units']} units and started again, power.csv equal to an uninterrupted run's but for the run times {r['equal']}, one registration in each register {r['one_registration']}; a second start while it runs: exit {r['second_start']} (3); a changed file: exit {r['changed_file']} (4); C1 not finished: exit {r['c1_not_finished']} (5); C1's output changed: exit {r['c1_output_changed']} (4); READY.json holds the present code and the full counts {match}"
    R.run('C2-restart', 'run_full.sh: lock, hash checks, kill and restart, one registration', rec)

    def err():
        d = os.path.join(l2t.TMPD, 'c2err'); out = []
        for txt in (None, '{"mode": '):
            shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
            if txt: open(os.path.join(d, 'READY.json'), 'w').write(txt)
            with quiet(): x = RUN.run(d)
            e = os.path.join(d, 'ERROR.txt'); out.append((x, os.path.exists(e) and 'Traceback' in open(e, encoding='utf-8').read()))
        shutil.rmtree(d, ignore_errors=True); return out == [(1, True), (1, True)], f'READY.json missing, then cut off in the middle: exit 1 and the traceback in ERROR.txt {out}'
    R.run('C2-error', 'an error before the run starts is written to ERROR.txt', err)

    def bare(d, **kw):
        """a Run without a READY.json"""
        o = RUN.Run.__new__(RUN.Run); o.d = o.ck = d; o.cuts = []; o.secs = {}; o.own = 0.; o.live = []; o.before = {}; o.nw = 2; o.sid = 'test'; o.c1 = dict(hw_noise=dict(sd=.1)); o.cfg = dict(est_cpu_secs_per_world=RUN.EST_S); o.budget = 1e-9; o.__dict__.update(kw); return o

    def cut():
        d = os.path.join(l2t.TMPD, 'c2cut'); r = []; two = [('HV1_PW_00000', 'HV1|PW', ((0, 0),), 1), ('TFR_HW_00000', 'TFR|HW', ((0, 0),), 1)]
        for tag in ('minimum', 'more'):
            shutil.rmtree(d, ignore_errors=True); os.makedirs(d); o = bare(d)
            with quiet(): o.run_units(two, tag); o.run_units(two, tag)
            r.append([(c['rule'], c['tag'], c['units'], c['what'].split('. ')[-1]) for c in o.cuts])
        none = not any(f.endswith('.npz') for f in os.listdir(d)); want = [[('b', t, ['HV1_PW_00000', 'TFR_HW_00000'], 'Not started: HV1 on PW 1 units (1 worlds), TFR on HW 1 units (1 worlds)')] for t in ('minimum', 'more')]
        # a unit that had started before the cut and was lost by a kill runs at the next start, whatever the budget; the units of the cut do not
        shutil.rmtree(d, ignore_errors=True); os.makedirs(d); o = bare(d, cuts=[dict(tag='minimum', units=['TFR_HW_00000'])]); t = [('TWF_draws', 'TWF|draws', (50,), 50), two[1]]
        with quiet(): o.run_units(t, 'minimum')
        lost = sorted(f for f in os.listdir(d) if f.endswith('.npz')) == ['TWF_draws.npz'] and len(o.cuts) == 1; line = open(os.path.join(d, 'progress.txt'), encoding='utf-8').read(); shutil.rmtree(d, ignore_errors=True)
        return r == want and none and lost and '1 of 2 units' in line, f'with no budget left nothing runs {none} and the cut is written once, with the units it left out {r == want}; after a kill a unit that had started before the cut is computed again and a cut unit is not {lost}, and the progress line counts finished units only'
    R.run('C2-cuts', "L2.B's cut rule (b) in the scheduler", cut)

    def rounds():
        """the rounds of added worlds by the runner's own loop and T.more at the full counts: a cell that comes near 0.5 late still gets 2,000 worlds; a cut in a later round, and a restart after it"""
        d = os.path.join(l2t.TMPD, 'c2rounds'); mk = lambda c, n, p: dict(ty='PW', cell=c, n=n, at=dict(power=p))
        def go(cut_in=None):
            o = bare(d, cn=RUN.FULL, us=100.); o.cfg = dict(o.cfg, mode='full'); p = os.path.join(d, 'cuts.json'); o.cuts = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else []; ran = []; asked = []; size = lambda us: {c: 400 + sum(1 for u in us for x in u[2] if x[0] == c) for c in (0, 1)}
            def analyse(us, full, capped=()): asked.append(full); n = size(us); q = T.Result(); q.cells = {'HV1': [mk(0, n[0], .5), mk(1, n[1], .5 if n[0] >= 1200 else .7)]}; q.arm = {'HV1': dict(b=q.cells['HV1'][0], complete=True)}; return q, None
            def run_units(q, tag, earlier=()):
                ran.append(len(ran) + 1)
                if len(ran) == cut_in and not o.cuts: o.cuts = [dict(tag='more', units=[u[0] for u in q[1:]])]; json.dump(o.cuts, open(p, 'w'))
            o.analyse, o.run_units = analyse, run_units
            with quiet(): us = o.added([])
            return size(us), [u[0] for u in us], len(o.rounds), len(asked)
        shutil.rmtree(d, ignore_errors=True); os.makedirs(d); a = go(); b = go(); shutil.rmtree(d); os.makedirs(d); c = go(3); e = go(); shutil.rmtree(d); full = a[0] == {0: 2000, 1: 2000} and a[2] == 7 and a[3] == 7; again = b[:3] == a[:3] and b[3] == 0; cut3 = c[2] == 3 and any('_more3_' in x for x in c[1]) and e[:3] == c[:3] and e[3] == 0
        return full and again and cut3, f'a cell near 0.5 from the start and one that comes near it in the third round both end at {a[0]} worlds, after {a[2] - 1} rounds and one that asks for nothing {full}; a restart repeats the same units from the stored rounds {again}; a budget that ends in the third round ends the loop there, and a restart after it keeps all three rounds {cut3}'
    R.run('C2-rounds', 'rounds of added worlds go on until no cell asks for more', rounds)

    def early():
        """a value that L2.C's result lacks stops the run before its registration and before its first world"""
        d = os.path.join(l2t.TMPD, 'c2early'); out = []
        for what, edit in (('a missing statistic', lambda q: q['matched_statistics'].pop('hv2_soft|bar')), ('a missing key', lambda q: q['matched_statistics']['hv2_buy|day'].pop('kappa_high')), ('an undefined centre', lambda q: q['zero_skill_extremes_pts_yr']['hv1|p10|1000|day'].update(centre_most_negative=None))):
            shutil.rmtree(d, ignore_errors=True); shutil.copytree(os.path.join(RUN1.DEV, 'smoke', 'out'), os.path.join(d, 'c1', 'out')); p = os.path.join(d, 'c1', 'out', 'L2C.json'); q = json.load(open(p, encoding='utf-8')); edit(q); open(p, 'w', encoding='utf-8').write(json.dumps(q)); n = json.load(open(os.path.join(RUN1.DEV, 'smoke', 'DONE.json'), encoding='utf-8')); n['outputs'] = {f: RUN.sha(p) if f.endswith('L2C.json') else h for f, h in n['outputs'].items()}; json.dump(n, open(os.path.join(d, 'c1', 'DONE.json'), 'w'))
            with quiet(): RUN.ready(d, 'test'); r = json.load(open(os.path.join(d, 'READY.json'), encoding='utf-8')); r['c1_dir'] = os.path.join(d, 'c1'); json.dump(r, open(os.path.join(d, 'READY.json'), 'w')); x = RUN.run(d)
            out.append((what, x == 1 and os.path.exists(os.path.join(d, 'ERROR.txt')) and not os.path.exists(os.path.join(d, 'trials.jsonl')) and not [f for _, _, fs in os.walk(d) for f in fs if f.endswith('.npz')]))
        shutil.rmtree(d, ignore_errors=True); inp = T.Inputs(c1_smoke(), BARS); import csv; n = inp.check(list(csv.DictReader(open(os.path.join(SMOKE1, 'L2C_harvest_mu0.csv'), encoding='utf-8')))); return all(x for _, x in out), f"exit 1 with ERROR.txt, nothing registered and no world: {out}; the {n[0]} values and {n[1]} table rows of L2.C's smoke outputs are all there"
    R.run('C2-early', "L2.C's result is read before the first world", early)

    def budget():
        """the ledger of CPU time: earlier starts with their lost units, and the processes that are running now"""
        d = os.path.join(l2t.TMPD, 'c2spent'); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); o = bare(d, before={'a': 3600., 'b': 1800.}); base = lambda: o.used() * 3600 - 5400.; u0 = base()
        def burn(c):
            t = RUN.time.process_time()
            while RUN.time.process_time() - t < 1.5: math.sqrt(2.)
            c.send(1); c.recv()
        x, y = RUN.mp.Pipe(); p = RUN.mp.get_context('fork').Process(target=burn, args=(y,), daemon=True); p.start(); o.live = [p.pid]; x.recv(); u1 = base() - u0; x.send(1); p.join(); o.live.remove(p.pid); u2 = base() - u0; o.note_spent(); led = json.load(open(os.path.join(d, 'spent.json'), encoding='utf-8'))
        n = bare(d, before=led, sid='later'); more = n.used() * 3600 >= sum(led.values()) >= 5401.4; o.secs = {'HV1|PW': [1e5, 1]}; low = o.used() * 3600 == 1e5; shutil.rmtree(d, ignore_errors=True); return 1.4 < u1 < 3. and abs(u2 - u1) < .5 and set(led) == {'a', 'b', 'test'} and more and low, f"a running process counts while it runs ({u1:.1f} s for 1.5 s of work) and once after its end ({u2:.1f} s); the next start begins with what all earlier ones spent {more}; never less than the finished units took {low}"
    R.run('C2-budget', 'the budget counts every start, lost units included', budget)

    def missing():
        """a unit that is missing, cut off, or of other worlds stops the evaluation; a cut covers the units it names only"""
        d = os.path.join(l2t.TMPD, 'c2miss'); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); o = bare(d); us = [('HV1_PW_00000', 'HV1|PW', ((0, 0), (1, 0)), 2), ('TFB_PW_more1_00000', 'TFB|PW', ((0, 400),), 1)]; wr = lambda u, w: np.savez(o.path(u[0]), cells=np.array([c for c, _ in w]), worlds=np.array([x for _, x in w]), cpu_secs=1.)
        def ask():
            try: return len(o.arrays(us))
            except RuntimeError as e: return str(e).split(': ', 1)[1].split(';')[0].split(' (')[0]
        wr(us[0], us[0][2]); a = ask(); o.cuts = [dict(tag='minimum', units=['TFR_HW_00000'])]; b = ask(); o.cuts = [dict(tag='more', units=['TFB_PW_more1_00000'])]; c = ask(); wr(us[1], ((0, 401),)); e = ask(); wr(us[1], us[1][2]); f = ask(); open(o.path(us[0][0]), 'r+b').truncate(100); g = ask()
        try: o.count(us); h = False
        except RuntimeError: h = True
        shutil.rmtree(d, ignore_errors=True); return a == b == 'TFB_PW_more1_00000 is missing' and c == 1 and 'does not hold its 1 worlds' in str(e) and f == 2 and g == 'HV1_PW_00000 cannot be read' and h, f'missing: "{a}"; not covered by a cut that does not name it: "{b}"; covered by the one that does: {c} unit read; other worlds: "{e}"; cut off: "{g}", also at a restart {h}'
    R.run('C2-missing', 'a missing or unreadable unit stops the evaluation', missing)


def main(argv=()):
    only = [x for a in argv if a.startswith('-k=') for x in a[3:].split(',') if x]; skip = [x for a in argv if a.startswith('-x=') for x in a[3:].split(',') if x]
    R = Results('C2', only=only, skip=skip); os.makedirs(l2t.TMPD, exist_ok=True); t_worlds(R); t_harvest(R); t_frames(R); t_gate(R); t_runner(R)
    R.save('test_c2' if not (only or skip) else 'test_c2_partial'); return R.exit_code()

if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
