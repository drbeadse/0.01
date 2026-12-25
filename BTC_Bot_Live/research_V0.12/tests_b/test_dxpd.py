"""Batch DX-PD on synthetic data: the signed paths and the candles against slow versions and the bot's own candles, the exact ranks, the bands, leaks, the wiring.
The size of the readings on driftless worlds is a study of its own (hundreds of worlds); here one full world is run through the parts."""
import sys; sys.dont_write_bytecode = True
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bt import R, lib, check, group, end, raises, folder
import math, re
import numpy as np
from numba import njit
import b_dxpd as B, b_dxpd_core as D, b_dx_core as X
import v12_worlds as VW

C, W = X.C, X.W; TF = lib.snap('tf28'); CX = lib.snap('candlex')

def minutes(n, seed=0, sd=6e-4, tick=.01, gaps=True):
    g = np.random.default_rng(seed); z = g.standard_t(4, n) * sd / math.sqrt(2); j = g.standard_normal(n) * sd * .2 * gaps; c = np.cumsum(z + j); o = c - z; u = np.abs(g.standard_normal((n, 2))) * sd * .4; q = lambda x: np.round(30000. * np.exp(x) / tick) * tick
    o, c, h, l = q(o), q(c), q(np.maximum(o, c) + u[:, 0]), q(np.minimum(o, c) - u[:, 1]); return dict(o=o, h=np.maximum(h, np.maximum(o, c)), l=np.minimum(l, np.minimum(o, c)), c=c)

def logs(P): return {'l' + k: np.log(P[k]) for k in 'ohlc'}

def slow(o, h, l, c, s, L):
    """the minutes of the first and the last print of the high and of the low, and high, low and close less the open, of one candle from its minutes in logs"""
    H, Lw = h[s:s + L], l[s:s + L]; u, d = np.flatnonzero(H >= H.max() - 1e-10), np.flatnonzero(Lw <= Lw.min() + 1e-10); return (u[0], d[0], u[-1], d[-1]), (H.max() - o[s], o[s] - Lw.min(), c[s + L - 1] - o[s])

def slow_legs(p, q, v):
    """open -> first extreme -> second extreme -> close as sizes"""
    x, y, e = v[0], -v[1], v[2]; return (0., x - y, 0.) if p == q else (x, x - y, e - y) if p < q else (-y, x - y, x - e)

def flipped(P, st, sg, bl=5):
    """the signed path minute by minute: every step of bl minutes whole, a mirrored step turned about its open, its gap turned too"""
    n = len(sg) * bl; o, h, l, c = (np.empty(n) for _ in range(4)); p = 0.
    for j, s in enumerate(sg):
        i = slice(j * bl, j * bl + bl); base = P['lo'][st + j * bl]; g = base - P['lc'][st + j * bl - 1]; p += s * g
        for k, m in enumerate(range(j * bl, j * bl + bl)):
            x = [P['l' + q][st + m] - base for q in 'ohlc']; o[m] = p + s * x[0]; c[m] = p + s * x[3]; h[m] = p + (x[1] if s > 0 else -x[2]); l[m] = p + (x[2] if s > 0 else -x[1])
        p = c[j * bl + bl - 1]
    return o, h, l, c


def paths():
    P = logs(minutes(1440 * 9 + 5, tick=5.)); st = 5; n = 1440 * 9 // 5; s = D.steps(P['lo'], P['lh'], P['ll'], P['lc'], st, st + n * 5, 5); g = np.random.default_rng(1)
    for name, sg, bl in (('the real path (all signs +1)', np.ones(n, np.int8), 5), ('steps of an hour with random signs', D.signs(g, n // 12), 60), ('a path with random signs', D.signs(g, n), 5)):
        o, h, l, c = flipped(P, st, sg, bl); m5 = D.walk(D.steps(P['lo'], P['lh'], P['ll'], P['lc'], st, st + n * 5, bl), sg, bl); h1 = m5 if bl == 60 else D.merge(*m5, 12); w = 0.; ok = True; again = 0; N = 0
        check(f'{name}: opens, highs, lows and closes of the steps are those of the path made minute by minute', max(np.abs(m5[0] - o[::bl]).max(), np.abs(m5[3] - c[bl - 1::bl]).max(), np.abs(m5[1] - h.reshape(-1, bl).max(1)).max(), np.abs(m5[2] - l.reshape(-1, bl).min(1)).max()) < 1e-10)
        for L, step in zip(D.LEN, D.STEP):
            if step < bl: continue
            t = np.arange(0, 1440 * 9 - L + 1, step); win = np.zeros(1440 * 9 // step, np.int64) - 1; win[t // step] = 0; M, V = D.candles(*(m5 if step == 5 else h1), int(step), int(L), win)
            for i in range(0, len(t), max(len(t) // 80, 1)): x = slow(o, h, l, c, t[i], L); ok &= tuple(M[i]) == x[0]; w = max(w, np.abs(np.array(x[1]) - V[i]).max()); again += M[i, 0] != M[i, 2] or M[i, 1] != M[i, 3]; N += 1
            ok &= (M[len(t):] == -1).all()
        check(f'{name}: first and last minutes of the high and the low, and the sizes of candles from every phase are those of a slow version', ok and w < 1e-10 and again > 5, f'{N} candles, {again} with an extreme printed again, {w:.1e}')
    v = np.random.default_rng(2).random((50, 3)) - [0, 0, .5]; check('the legs of a candle: high first, low first, both in one minute', all(np.allclose(D.legs(p, q, x), slow_legs(p, q, x)) for x in v for p, q in ((3, 9), (9, 3), (4, 4))))
    win = np.zeros(1440 * 9 // 60 - 3, np.int64); M1, V1 = D.candles(*h1, 60, 240, win); M2, V2 = D.candles(*D.merge(*D.walk(s, -np.array(sg), 5), 12), 60, 240, win); check('all signs turned: the high becomes the low', np.array_equal(M1, M2[:, [1, 0, 3, 2]]) and np.allclose(V1, V2[:, [1, 0, 2]] * [1, 1, -1]))
    x = D.signs(np.random.default_rng(3), 100001); check('fair signs', len(x) == 100001 and set(np.unique(x)) == {-1, 1} and abs(x.mean()) < .02)

def candles_of_the_bot():
    """the real path against tf28's candles and candlex.arrays, which know first prints only"""
    n = 1440 * 12; P = minutes(n + 5, 4, tick=5.); em = np.arange(n) + 1440 * 20000; L = logs(P); s = D.steps(L['lo'], L['lh'], L['ll'], L['lc'], 5, n + 5, 5); m5 = D.walk(s, np.ones(n // 5, np.int8), 5); h1 = D.merge(*m5, 12)
    for f, LM, step in zip(D.FRAMES, D.LEN, D.STEP):
        F = TF.resample(em, *(P[k][5:] for k in 'ohlc'), np.ones(n, np.int64), f); A = CX.arrays(F); win = np.full(n // step, -1, np.int64); win[::LM // step] = 0; M, V = (x[::LM // step] for x in D.candles(*(m5 if step == 5 else h1), int(step), int(LM), win)); k = A['first'] != 0; lg = np.abs(np.log1p(np.stack([A['leg1'], A['leg2'], A['leg3']], 1))); g = np.array([D.legs(a[0], a[1], v) for a, v in zip(M, V)])
        check(f'{f}: first extremes, their minutes and the legs are those of tf28 and candlex.arrays', np.array_equal(M[:, 0], F['ih'] - F['t0']) and np.array_equal(M[:, 1], F['il'] - F['t0']) and np.abs(lg[k] - g[k]).max() < 1e-9, f'{len(M)} candles, {int((~k).sum())} ties')
        check(f'{f}: the children nest and are the first two steps of tf28.ladder', D.LADDER[f] == TF.ladder(f)[:2] and int(D.KIDS[D.FRAMES.index(f)]) == LM // TF.LEN_MIN[D.LADDER[f][1]] and TF.nests(f, D.LADDER[f][0]) and '1m' not in D.LADDER[f])

def counting():
    g = np.random.default_rng(5); n = 4000; LM = 240; kids = 16; M = np.sort(g.integers(0, LM, (n, 2, 2)), -1).transpose(0, 2, 1).reshape(n, 4).astype(np.int32); one = g.random(n) < .8; M[one, 2:] = M[one, :2]; t = g.random(n) < .05; M[t, 1] = M[t, 0]; M[t, 3] = np.maximum(M[t, 3], M[t, 1]); V = np.abs(g.standard_normal((n, 3))) * .02
    win = g.integers(-1, 2, n); day = np.sort(g.integers(0, 50, n)); z = np.full(n, .02) * (1 + g.random(n)); E = np.zeros((50, D.NC)); T = np.zeros((2, D.NC)); D.tally(M, V, win, day, z, LM, kids, D.LEGS, E, T); q = D.points(T); ok = True
    for w in range(2):
        A, B_, G, Z = [], [], [], []
        for v in range(2): k = win == w; a, b = M[k, 2 * v], M[k, 2 * v + 1]; A.append(a); B_.append(b); G.append([slow_legs(p, r, x) for p, r, x in zip(a, b, V[k])]); Z.append(z[k])
        a, b, G, Z = np.concatenate(A), np.concatenate(B_), np.concatenate(G), np.concatenate(Z); r = a != b                                       # every candle twice, by its first and by its last prints
        x = [(a < b)[r].mean()] + [(a < LM * i / 10).mean() for i in range(1, 10)] + [(b < LM * i / 10).mean() for i in range(1, 10)] + [(G[r, j] / Z[r] <= v).mean() for j in range(3) for v in D.LEGS[j]] + [(np.maximum(a, b) < LM * i / kids).mean() for i in range(1, 16)]; ok &= np.allclose(q[w], x)
    check('the 61 points of a frame, one by one from the candles', ok and len(x) == D.NP == len(D.NAMES) == len(D.KIND)); check('day sums add up to the window sums', np.allclose(E.sum(0), T.sum(0)) and T[:, D.N].sum() == (win >= 0).sum()); check('shares are numerators over denominators', np.allclose(D.numerators(T) / D.denominators(T), q))
    A = D.arcsine_sums(E[:, None]); p = A[:, 0].sum(0); check('the arcsine law: a fifth of the highs in the first tenth, symmetric', abs(p[D.TH0] / p[D.N] - 2 / math.pi * math.asin(math.sqrt(.1))) < 1e-12 and np.allclose(p[D.TH0:D.TH0 + 10], p[D.TH0:D.TH0 + 10][::-1]) and np.allclose(p[D.TH0:D.TH0 + 10].sum(), p[D.N]))

def ranks():
    g = np.random.default_rng(6); n = 400; hit = np.zeros(4)
    for _ in range(n):
        M, z, nl, sd = D.exact(g.standard_t(3, (40, 2, 6, 12))); r = D.rules(M); hit += [r['any_p'] <= .05, r['both_p'] <= .05, r['window_p'][0] <= .05, len(r['each_frames']) > 0]
    hit /= n; check('rows of one law: 5% of the first rows fall beyond the 95% limit, in every reading', (np.abs(hit[:3] - .05) < .035).all() and hit[3] < .02, np.round(hit, 3).tolist())
    q = g.standard_normal((300, 2, 6, 12)); q[0, :, 2, 5] += 9; q[0, 0, 4, 1] += 9; M, z, nl, sd = D.exact(q); r = D.rules(M); check('a shift in both windows of a frame is found there, a shift in one window is not enough', r['each_frames'] == [2] and r['any_p'] == 1 / 300 and r['window_frame_p'][0][4] == 1 / 300 and r['window_frame_p'][1][4] > .05 and abs(z[0, 2, 5] - 9) < 3)
    o = np.delete(q, 7, 0); check('the distance of a row is measured from the other rows', np.allclose((np.abs(q[7] - o.mean(0)) / o.std(0, ddof=1)).max(-1), M[7]) and np.allclose(np.abs(z).max(-1), M[0]))
    u = np.ones((6, 12), bool); u[2, 5] = False; q[:, :, :, 3] = .5; M2, z2, _, sd2 = D.exact(q, u); check('points that do not count and points without any spread give no distance', z2[0, 2, 5] == 0 and (z2[..., 3] == 0).all() and np.isinf(sd2[:, 2, 5]).all() and 2 not in D.rules(M2)['each_frames'] and np.isfinite(M2).all())

_K = {}
def whole():
    """a driftless world over the real span: the parts together"""
    pr = W.profile('cos1.5'); lc, lh, ll, tr = W.minute_world(VW.words(20261222), X.AE, 0, .03, 0., pr, .04, 0, .03, pr); P = dict(lo=np.r_[0., lc[:-1]], lh=lh, ll=ll, lc=lc); hv, _ = X.F.daily_inputs(W.hourly_rv5(lc, X.AE), lc[1439::1440]); ok = np.ones(X.AE, bool); ok[X.A22 + 365:X.A22 + 730] = False
    p = D.Paths(P, hv); E = np.zeros((p.nd, 6, D.NC)); T = p.add(np.ones(p.n, np.int8), E); g = np.random.default_rng(7); E0 = np.zeros_like(E); Q = np.array([T] + [p.add(D.signs(g, p.n), E0) for _ in range(30)]); E0 /= 30; q = D.points(Q); M, z, nl, sd = D.exact(q); _K.update(p=p, P=P, hv=hv)
    n = [[(b - a) * 1440 // s - L // s + 1 for L, s in zip(D.LEN, D.STEP)] for a, b in X.WINDOWS.values()]; check('every candle that closes inside its window is there, all phases', np.array_equal(T[:, :, D.N], n), T[:, :, D.N].astype(int).tolist()); check('a signed path has the same candles and the same number of days', (Q[:, :, :, D.N] == T[None, :, :, D.N]).all())
    check('the random walk: half of the highs come first', np.abs(nl[:, :, 0] - .5).max() < .01, np.round(nl[:, :, 0], 3).tolist()); arc = 2 / np.pi * np.arcsin(np.sqrt(np.arange(1, 10) / 10)); check('its extremes follow the arcsine law up to the minute grid', np.abs(nl[:, 5, 1:10] - arc).max() < .012 and np.abs(nl[:, 0, 1:10] - arc).max() < .03, round(float(np.abs(nl[:, 5, 1:10] - arc).max()), 4))
    check('sigma_f is of the size of the legs: the second leg (the range) of a random walk is 1.4 to 1.8 sigma_f in the middle', all(1.35 <= D.LEGS[1][np.argmin(np.abs(nl[w, 5, 28:37] - .5))] <= 1.8 for w in range(2)))
    b = D.day_band(E, E0, [[1, 0], [1, 1]], sd, B=400); check('the day-block band: a limit above 2 SD, a block of at least 10 days, distances like the exact ones', all(2. < x['limit'] < 6 and x['block'] >= 10 for x in b) and np.allclose(b[0]['t'], np.where(np.isfinite(sd[0]), np.abs(q[0, 0] - D.points(E0[:X.A22 - X.A18].sum(0))) / sd[0], 0)), [round(x['limit'], 2) for x in b])
    sg = D.signs(g, p.n); x, y = (D.points(p.add(k * sg, np.zeros_like(E))) for k in (1, -1)); fx, u = D.folded(x, np.arange(D.NP) != 3); check('a path and its mirror image: other curves, the same folded ones', np.abs(x - y).max() > 1e-3 and np.allclose(fx, D.folded(y)[0]) and fx.shape[-1] == 51 == len(D.FOLDED) and np.flatnonzero(~u).tolist() == [2] and np.allclose(fx[..., 0], (x[..., 1] + x[..., 10]) / 2) and np.allclose(fx[..., 9:], x[..., 19:]))
    ph = D.Paths(P, hv, bl=D.HOUR); th = ph.add(np.ones(ph.n, np.int8)); check('steps of an hour: the real path has the same candles, 1h stays empty', np.allclose(th[:, 1:], T[:, 1:]) and not th[:, 0].any() and ph.n * 12 == p.n)
    p2 = D.Paths(P, hv, ok); t2 = p2.add(np.ones(p2.n, np.int8), np.zeros_like(E)); d = p2.f[5]['day'][p2.f[5]['win'] >= 0]; check('a year that TF0 removed is not counted, nor a candle that reaches into it', not ((d >= X.A22 + 365 - X.A18) & (d < X.A22 + 730 - X.A18)).any() and t2[1, 5, D.N] < T[1, 5, D.N] - 365 * 24 and np.array_equal(t2[0], T[0]))

def leaks():
    p, P, hv = _K['p'], _K['P'], _K['hv']; cut = (X.A22 + 100) * 1440; Q = {k: v.copy() for k, v in P.items()}; g = np.random.default_rng(8); m = len(Q['lc']) - cut; s = np.repeat(g.random(m // 5) < .5, 5)
    for k in Q: Q[k][cut:] += np.cumsum(g.standard_normal(m) * 1e-3)
    Q['lh'][cut:] = np.maximum(Q['lh'][cut:], np.maximum(Q['lo'][cut:], Q['lc'][cut:])); Q['ll'][cut:] = np.minimum(Q['ll'][cut:], np.minimum(Q['lo'][cut:], Q['lc'][cut:])); q = D.Paths(Q, hv); one = np.ones(p.n, np.int8); A, B_ = p.candles(one), q.candles(one); ok = True
    for f, a, b in zip(p.f, A, B_): t = np.arange(len(f['win'])) * f['step'] + X.A18 * 1440 + f['LM'] <= cut; k = t & (f['win'] >= 0); ok &= all(np.allclose(x[k], y[k], atol=1e-9) for x, y in zip(a, b)) and np.array_equal(f['z'][k], q.f[p.f.index(f)]['z'][k])
    check('a change of the later minutes changes no candle that has ended', ok); check('no candle ends after 2025-12-08 or crosses 2022-01-01', all(((np.arange(len(f['win'])) * f['step'] + f['LM'])[f['win'] == w] <= e).all() for f in p.f for w, e in ((0, (X.A22 - X.A18) * 1440), (1, (X.AE - X.A18) * 1440))))

@njit
def falls_world(seed, nd, rho, phi=.995, eta=.05):
    """log closes of a driftless path whose volatility rises after falls within the day, the process of the independent check (its cells 'levmin', 'lm4', 'lm5'): each minute's shock of the log volatility
    has the correlation rho with minus the minute's shock, and the log volatility keeps the share phi of it a minute (.995: a half-life of 2.3 hours); besides volatility clusters within and across days, fat tails, a profile of the day and minutes without a trade"""
    np.random.seed(seed); lc = np.empty(nd * 1440); x = .12 / math.sqrt(1 - .97 ** 2) * np.random.normal(); sy = eta / math.sqrt(1 - phi ** 2); y = sy * np.random.normal(); lat = 0.; p = 0.; i = 0
    for d in range(nd):
        if d > 0: x = .97 * x + .12 * np.random.normal()
        sd = .032 * math.exp(x - .12 ** 2 / (1 - .97 ** 2)) / math.sqrt(1440.)
        for m in range(1440):
            h = math.cos(2 * math.pi * (m / 60. - 15.) / 24.); e = np.random.normal() / math.sqrt(np.random.gamma(2., 2.) / 4.) / math.sqrt(2.); lat += sd * (1 + .35 * h) / math.sqrt(1 + .35 ** 2 / 2) * math.exp(y - sy * sy) * e; y = phi * y + eta * (-rho * max(min(e, 4.), -4.) + math.sqrt(1 - rho * rho) * np.random.normal())
            if np.random.random() >= .05 * (1 - .8 * h): p = lat
            lc[i] = p; i += 1
    return lc

def yardstick():
    """the two numbers beside Roll's for a volatility that rises after falls, on the worlds of their table; what is left out; no look ahead"""
    a = X.A18 - 1; nd = X.AE - a; ok = np.ones(X.AE, bool); held = np.ones(nd * 1440, bool); got = {}
    for rho, want in ((0., 0.), (.3, -.07), (.4, -.10), (.5, -.13)): _K['falls'] = falls_world(3 + int(10 * rho), X.AE, rho); lc = _K['falls'][a * 1440:]; got[rho] = X.after_falls(lc, a, ok, held); check(f'a correlation of {rho} between the shocks reads {want:.2f} within 0.03, in both windows', all(abs(v['r'] - want) < .03 for v in got[rho].values()), {k: round(v['r'], 3) for k, v in got[rho].items()})
    check('the level reads what its table says for 0.5 within 0.02, and near zero without such a rise', all(-.18 < v['level'] < -.11 for v in got[.5].values()) and all(abs(v['level']) < .02 for v in got[0.].values()), {k: [round(v['level'], 3) for v in x.values()] for k, x in got.items()})
    for hl, (c0, c1), (l0, l1) in ((35, (-.05, .01), (-.18, -.09)), (10, (.1, .17), (-.07, -.01))): phi = .5 ** (1 / hl); q = X.after_falls(falls_world(40 + hl, X.AE, .5, phi, .5 * math.sqrt(1 - phi ** 2))[a * 1440:], a, ok, held); check(f'a rise that fades with a half-life of {hl} minutes: the change reads {"near zero" if hl == 35 else "above zero"}, the level stays below', all(c0 < v['r'] < c1 and l0 < v['level'] < l1 for v in q.values()), {k: (round(v['r'], 3), round(v['level'], 3)) for k, v in q.items()})
    check('the number of pairs is that of the hours of the window less one', all(v['pairs'] == (e - s) * 24 - 1 and v['hours_left_out'] == 0 for v, (s, e) in zip(got[.5].values(), X.WINDOWS.values()))); X_ = {}
    for k, (s, e) in X.WINDOWS.items(): r = np.diff(lc[(s - a) * 1440 - 1::5][:(e - s) * 288 + 1]); h = r.reshape(-1, 12); hr = h.sum(1); hv = np.log((h ** 2).sum(1) + 1e-14); X_[k] = np.corrcoef(np.sign(hr[:-1]) * np.sqrt(np.abs(hr[:-1])), np.c_[hv[1:] - hv[:-1], hv[1:]].T)[0, 1:]          # the check's own lines (yard2.py, draws3.py)
    check("both numbers are those of the independent checks' formulas", all(np.abs(X_[k] - [got[.5][k]['r'], got[.5][k]['level']]).max() < 1e-12 for k in X_)); check('a rise turned into a fall turns their sign', all(abs(v['r'] + got[.5][k]['r']) < 1e-9 and abs(v['level'] + got[.5][k]['level']) < 1e-9 for k, v in X.after_falls(-lc, a, ok, held).items()))
    h2 = held.copy(); h2[1440 + 5 * 60 + 17] = False; h2[1440 + 90 * 60:1440 + 93 * 60] = False; flat = lc.copy(); j = 1440 + 200 * 60; flat[j - 1:j + 60] = flat[j - 1]; o2 = ok.copy(); o2[X.A18 + 10] = False; q = X.after_falls(flat, a, o2, h2)['S1i']; n = (X.A22 - X.A18) * 24
    y = np.diff(flat[1440 - 1:(X.A22 - a) * 1440:5]).reshape(-1, 12); on = np.ones(n, bool); on[[5, 90, 91, 92, 200]] = False; day = np.ones(n, bool); day[240:264] = False; on &= day; U, V, L = [], [], []
    for i in range(n - 1):
        if on[i] and on[i + 1]: r = y[i].sum(); U.append(math.copysign(math.sqrt(abs(r)), r)); L.append(math.log((y[i + 1] ** 2).sum() + 1e-14)); V.append(L[-1] - math.log((y[i] ** 2).sum() + 1e-14))
    check('hours with a missing minute, without any move or on a day that TF0 removed are left out with both their pairs', q['pairs'] == len(U) == n - 1 - 2 - 4 - 2 - 25 and q['hours_left_out'] == 5 and abs(np.corrcoef(U, V)[0, 1] - q['r']) < 1e-9 and abs(np.corrcoef(U, L)[0, 1] - q['level']) < 1e-9, q)
    late = lc.copy(); c = (X.A22 - a) * 1440; late[c:] += np.cumsum(np.random.default_rng(1).standard_normal(len(late) - c)) * 1e-3; q = X.after_falls(late, a, ok, held); check('a change after 2021 changes nothing in S1i', q['S1i'] == got[.5]['S1i'] and q['S2'] != got[.5]['S2']); check('a series without any move has no estimate', X.after_falls(np.zeros(nd * 1440), a, ok, held)['S1i'] == dict(r=None, level=None, pairs=0, hours_left_out=n))
    class Store:
        def m1(self, d0, d1): em = np.arange(d0 * 1440, d1 * 1440); return dict(em=em[~np.isin(em, gone)])
    gone = (C.D0 + X.A18) * 1440 + np.array([0, 77, 1440 * 800 + 3]); old = lib.store; lib.store = Store
    try: w = X.whole_minutes(a, X.AE, 3); none = X.whole_minutes(a, X.AE, 0)
    finally: lib.store = old
    check('the minutes that the store does not hold are found where they are', len(w) == nd * 1440 and np.array_equal(np.flatnonzero(~w) + a * 1440 + C.D0 * 1440, gone) and none.all() and len(none) == len(w))

def real_step():
    """the step `real` of the run on a small store with holes: both yardsticks, their pairs, the hours left out and Roll's estimate against a count from the stored minutes themselves"""
    f = folder('small'); g = np.random.default_rng(12); day = lib._day; em = np.concatenate([np.arange(day(d) * 1440, (day(d) + n) * 1440) for d, n in (('2016-01-01', 12), ('2017-12-28', 40), ('2021-12-10', 45), ('2025-11-20', 19))]); n = len(em); v = 0.; x = np.empty(n); z = g.standard_normal((n, 2))
    for i in range(n): x[i] = 5e-4 * math.exp(v) * z[i, 0]; v = .98 * v + .1 * (-.5 * z[i, 0] + .8 * z[i, 1])
    c = np.cumsum(x) + 3e-4 * (g.integers(0, 2, n) * 2 - 1); at = lambda d, m: int(np.searchsorted(em, day(d) * 1440 + m)); i = at('2018-01-20', 300); c[i - 1:i + 60] = c[i - 1]; c = np.round(30000. * np.exp(c), 2); o = np.r_[c[0], c[:-1]]; keep = np.ones(n, bool)
    for d, m, k in (('2017-12-31', 1439, 1), ('2018-01-03', 100, 1), ('2018-01-11', 650, 95), ('2021-12-31', 1430, 20), ('2025-12-08', 1439, 1)): i = at(d, m); keep[i:i + k] = False
    M = dict(em=em, o=o, h=np.maximum(o, c), l=np.minimum(o, c), c=c, vs=np.full(n, 10 ** 7), flag=np.zeros(n, np.uint8)); M = {k: q[keep] for k, q in M.items()}
    with R.synthetic_only(f) as s: VW.store(f, M, {}, derive=False); s.reopen(); t = R.Ctx(B.BATCH, None, 'small', 1); t.folder = f; t.gates = X.gates(); t.r = dict(sigma=dict(hv=np.full(X.AE, 9e-4))); y = B.real(t)
    P = dict(zip(M['em'].tolist(), np.log(M['c']).tolist())); T = np.array(sorted(P)); last = lambda m: P[int(T[np.searchsorted(T, m, 'right') - 1])]; ok = True; seen = {}
    for w, (a, b) in X.WINDOWS.items():
        a, b = (C.D0 + a) * 24, (C.D0 + b) * 24; H = {}
        for h in range(a, b):
            if all(m in P for m in range(h * 60, h * 60 + 60)):
                p = [last(h * 60 - 1)] + [P[m] for m in range(h * 60 + 4, h * 60 + 60, 5)]; rv = sum((v - u) ** 2 for u, v in zip(p, p[1:]))
                if rv > 0: H[h] = (math.copysign(math.sqrt(abs(p[-1] - p[0])), p[-1] - p[0]), math.log(rv + 1e-14))
        q = [(H[h][0], H[h + 1][1] - H[h][1], H[h + 1][1]) for h in H if h + 1 in H]; U, V, L = np.array(q).T; e = y['falls'][w]; dense = np.array([last(m) for m in range(a * 60 - 1, b * 60)]); r = np.diff(dense); cv = np.mean((r[1:] - r[1:].mean()) * (r[:-1] - r[:-1].mean()))
        ok &= abs(np.corrcoef(U, V)[0, 1] - e['r']) < 1e-9 and abs(np.corrcoef(U, L)[0, 1] - e['level']) < 1e-9 and e['pairs'] == len(q) and e['hours_left_out'] == b - a - len(H) and abs(1e4 * math.sqrt(-cv) - y['roll'][w]) < 1e-6; seen[w] = dict(count=(round(float(np.corrcoef(U, V)[0, 1]), 4), round(float(np.corrcoef(U, L)[0, 1]), 4), len(q)), step=(round(e['r'], 4), round(e['level'], 4), e['pairs']))
    check('the step of the run gives the yardsticks, the pairs, the hours left out and the bounce of the minutes that the store holds, hour by hour', ok and all(q['count'][2] > 800 and abs(q['count'][1]) > .02 for q in seen.values()), seen)

def strong_falls():
    """the reason for the second cause: in a driftless world whose volatility rises strongly after falls (0.5) both parts of the rule depart, and folding does not cancel it"""
    lc = _K['falls'] if 'falls' in _K else falls_world(8, X.AE, .5); lo = np.r_[0., lc[:-1]]; P = dict(lo=lo, lh=np.maximum(lo, lc), ll=np.minimum(lo, lc), lc=lc); hv, _ = X.F.daily_inputs(W.hourly_rv5(lc, X.AE), lc[1439::1440]); g = np.random.default_rng(9); out = {}
    for bl in (D.BL, D.HOUR): p = D.Paths(P, hv, bl=bl); u = np.ones((6, D.NP), bool); u[0] = bl == D.BL; r = D.rules(D.exact(*D.folded(D.points(np.array([p.add(np.ones(p.n, np.int8))] + [p.add(D.signs(g, p.n)) for _ in range(19)])), u))[0]); out[bl] = [D.FRAMES[f] for f in r['each_frames']]
    check('a volatility that rises strongly after falls makes the rule depart without any structure: the text has to name it', bool(B.rule(out[D.BL], out[D.HOUR])), out)

def results(five=(), hours=(), roll=None, falls=None):
    """what finish() writes for given frames beyond the limits, from sums made up by hand: (Result, text)"""
    g = np.random.default_rng(11); c = R.Ctx(B.BATCH, None, None, 1); c.gates = X.gates(); u = B.use(c); nf = len(B.FR)
    def sums(n):
        T = np.zeros((n, 2, nf, D.NC)); T[..., D.N] = 1000; T[..., D.NT] = 990; T[..., D.HF] = 495 + g.integers(-9, 9, (n, 2, nf))
        for s, k in [(D.TH0, 10), (D.TL0, 10)] + [(D.LG0 + 10 * i, 10) for i in range(3)] + [(D.MB0, 16), (D.MH0, 16), (D.ML0, 16)]: T[..., s:s + k] = g.multinomial(990 if D.LG0 <= s < D.MB0 else 1000, np.ones(k) / k, (n, 2, nf))
        return T
    T, N = sums(1)[0], sums(40); q = D.points(np.concatenate([T[None], N])); M, z, nl, sd = D.exact(q, u); ru = D.rules(M); qf, uf = D.folded(q, u); Mf, zf, nlf, _ = D.exact(qf, uf); rf = D.rules(Mf); w = {B.FIVE: list(five), B.HOURS: list(hours), B.BOTH: B.rule(list(five), list(hours))}; band = [dict(limit=3.5, t=np.abs(z[i]), p=.5, block=10.) for i in range(2)]; law = [dict(limit=3., largest=np.ones(nf), d=nl[i] - .5, p=.5) for i in range(2)]
    J = dict(M=M[0], z=z, share=q[0], null=nl, sd=sd, use=u, rules=ru, folded=dict(rules=rf, M=Mf[0], z=zf, share=qf[0], null=nlf), hours=dict(rules=rf, M=Mf[0]), readings={k: dict(rule=v, departs=bool(w.get(k)), where=w.get(k, []), p=None) for k, v in B.READINGS.items()}, band=band, laws={'arcsine law': law, 'Gaussian walk with sigma-hat': law}, gauss=nl, high_first=[dict(est=.5 + .001 * np.arange(nf) + .02 * i, lo=.49 + .001 * np.arange(nf) + .02 * i, hi=.513 + .001 * np.arange(nf) + .02 * i) for i in range(2)], high=B.both(T, D.MH0), low=B.both(T, D.ML0), high0=B.both(N, D.MH0).mean(0), low0=B.both(N, D.ML0).mean(0))
    real = dict(T=T, phases=[], first={(f, k): dict(high_first_by_first_prints=.5, extreme_printed_again=.01) for f in B.FR for k in B.WN}, steps=800000, roll=roll or dict(S1i=2.4, S2=2.4), falls=falls or dict(S1i=dict(r=-.03, level=-.02, pairs=35000, hours_left_out=0), S2=dict(r=-.13, level=-.15, pairs=34000, hours_left_out=2)))
    r = B.finish(c, dict(judge=J, real=real, null=dict(T=N), sigma=dict(switch='2015-01-01'))); return r, r.files['DX-PD_RESULTS.txt']

def words():
    """the sentences beside the label: the rule, the two causes without structure, the size of the study"""
    r, t = results(('1h', '2h'), ('12h',)); r0, t0 = results(('4h',), ()); same = 'the frame need not be the same'; dev = {x['id']: x for x in r.deviations}
    check('the rule: a frame with steps of 5 minutes and a frame with steps of an hour, not necessarily the same', B.rule(['1h'], ['12h']) == ['1h'] and B.rule([], ['12h']) == [] == B.rule(['1h'], []) and r.gate['departs'] and not r0.gate['departs'] and r.gate['frames'] == ['1h', '2h'] and r.gate['frames_steps_of_an_hour'] == ['12h'])
    check('and its text says so, in the label, the table of the readings and the deviation', same in B.READINGS[B.RULE] and t.count(same) == 2 == t0.count(same) and same in dev['D-V12-DX-PD-2']['what'] and '1h, 2h with steps of 5 minutes, 12h with steps of an hour' in t.split('\n')[3]); check('a frame of the register says which part it meets', 'steps of 5 minutes: yes, of an hour: not computed' in r.outcomes['DX-PD 1h'].note and 'steps of 5 minutes: no, of an hour: yes' in r.outcomes['DX-PD 12h'].note and all(len(o.note) <= R.MAX_NOTE for o in r.outcomes.values()))
    num = f'{X.YARD}: S1i -0.030, S2 -0.130; {X.LEVEL}: S1i -0.020, S2 -0.150 (pairs of hours: S1i 35000, S2 34000); {X.NEAR_ZERO}'; k = [x for x in r.summary if x.startswith(('  a bounce between', '  a volatility that', '    What these two', '    Synthetic worlds'))]; check('it departs: both causes without structure, each with its numbers per window and its tables', len(k) == 4 and 'could do this without any structure;' in k[0] and 'S1i 2.40 bp, S2 2.40 bp, read from the prices; too low when the side' in k[0] and X.BOUNCES + '; which kind of volatility the prices read here have is not measured)' in k[0] and 'could do this without any structure as well' in k[1] and num in k[1] and X.READ in k[2] and X.FALLS in k[3])
    k = [x for x in r0.summary if 'no label.' in x]; check('it does not: the numbers without a cause', len(k) == 2 and 'S1i 2.40 bp' in k[0] and num in k[1] and not any('could do this' in x for x in r0.summary)); a = next(x for x in t0.split('\n') if x.startswith('LIMIT OF THE LABEL')); check('the limit of the label names both causes with their tables, whether it departs or not', 'a bounce between bid and ask and a volatility that rises after falls within the day' in a and X.BOUNCES in a and X.FALLS in a and a in t)
    check('no sentence rules a cause out or calls the folded curves blind', not any(x in y for x in ('too small', 'upper reading', 'ruled out', 'rules out', 'nearly blind') for y in (t, t0, str(r.deviations)))); check('the shares without structure cover weak leverage only; worlds and draws of the study stand beside them', all('0 of 480 without structure' in x and 'covers weak leverage only' in x and '20 to 200 worlds of a kind' in x and 'each world with at most 39 signed paths' in x and 'in worlds whose volatility does not cluster within the day; ' + X.CLUSTERED in x for x in (r.summary[5], r0.summary[5])), r.summary[5][:120])
    d = dev['D-V12-DX-PD-5']; check('the yardstick is a declared deviation with its form, under the counted key of the other readings', '5-minute log returns' in d['what'] and 'They decide nothing' in d['what'] and 'D-V12-DX-PD-5' in dev['D-V12-DX-PD-4']['what'] and 'log RV' in B.ARMS[-1].config['volatility_after_falls'] and r.gate['volatility_after_falls']['S2'] == dict(r=-.13, level=-.15, pairs=34000, hours_left_out=2) and X.FALLS in dev['D-V12-DX-PD-2']['why'] and 'the level' in d['what'] and 'the change alone is not enough' in d['why'].lower() and '04:23 UTC' in d['why'] and 'level of log RV' in B.ARMS[-1].config['volatility_after_falls'])
    check('the texts of the rule name what a bounce of 3 bp does where the volatility clusters within the day', '3 bp: 8 of 8' in dev['D-V12-DX-PD-2']['why'] and '0 of 119 with such a volatility (41 of them from day to day only)' in t and X.ST_BOUNCE + ' where the volatility clusters within the day' in t)
    for name, y in (('departs', r), ('does not depart', r0)):
        x = next(x for x in y.summary if 'The largest difference of any share' in x); q = max((q for q in y.files['DX-PD_curves.csv']), key=lambda q: abs(q['difference'])); lim = next(z['limit'] for z in y.files['DX-PD_frames.csv'] if (z['frame'], z['window']) == (q['frame'], q['window'])); check(f'{name}: beside the largest difference its distance in SDs and the limit of its window', f"{100 * abs(q['difference']):.2f} percentage points ({q['frame']}, {q['window']}, {q['point']}); that is {abs(q['z']):.2f} SDs of the random walk, and the 95% limit over all points and frames of this window is {lim:.2f}." in x and 'in the 1h frame a difference of a few tenths' in x, x[:230])
    check('the lines of the high carry the 90% interval of each window', '  4h: the high came first in 50.20% (S1i; 90% interval 49.20% to 51.50%) and 52.20% (S2; 90% interval 51.20% to 53.50%) of the candles; a random walk gives 50%.' in r.summary and sum('90% interval' in x for x in r.summary) == 6)
    check('right under them: a share away from 50% is no direction, with what the synthetic worlds read', all((i := y.summary.index(B.NOT_A_DIRECTION)) and y.summary[i - 1].startswith('  1d: the high came first') for y in (r, r0)) and all(x in B.NOT_A_DIRECTION for x in ('no direction to trade on', '47.2% to 48.9% of the 1h candles at 0.3', '45.1% to 47.2% at 0.5', '49.5% to 50.6% without such a rise')))
    import b_dxst as ST; c = R.Ctx(ST.BATCH, None, None, 1); check('DX-ST finds in the gate what it reads from it', {'departs', 'five_minutes_per_window', 'volatility_after_falls'} <= set(r.gate) and X.causes(r.gate['roll_bounce_bp_to_each_side'], r.gate['volatility_after_falls'])[1] in t)

def wiring():
    A = [a for a in B.ARMS if a.kind == 'test']; v = [a for a in B.ARMS if a.kind == 'variant']; check('one more counted key for all other readings together', [a.id for a in v] == [B.OTHER] and v[0].note.startswith('reading') and B.BATCH.planned == {'descriptive': len(A) + 1}); R._check_arms(B.BATCH, B.ARMS); check('6 counted keys in block 11, the row in the name', len(A) == 6 and all(a.kind == 'test' and a.block == '11' and a.family == 'descriptive' and a.name.startswith('DX-PD ') for a in A) and [a.config['minutes'] for a in A] == [TF.LEN_MIN[f] for f in D.FRAMES] and [lib.phase_offsets(f)[1] for f in D.FRAMES] == D.STEP.tolist())
    check('no S3, after TF0, HV and CM', B.BATCH.s3 is False and B.BATCH.needs == ('TF0', 'HV', 'CM')); c = R.Ctx(B.BATCH, None, None, 1); check('the seed of 2.8', c.seed(X.ROW['DX-PD'], X.wtype(c)) == 20269224); c.gates = B.WORLDS['TF0-failed'].gates; check('without TF0 nothing runs', B.BATCH.blocked(c) == 'not run: data defect'); c.gates = B.WORLDS['PW-gates'].gates; u = B.use(c); check('a frame excluded for ties keeps the times of its extremes only', u[0].tolist() == [k in ('time of the high', 'time of the low', 'both made') and not (i >= D.NP - 4) for i, k in enumerate(D.KIND)] and u[2].all() and u[1].sum() == 57 and u[2].sum() == D.NP == 61)
    h = folder('home'); code = R.main(B.BATCH, [], home=h); check('the real path is refused without a permission file', code == 2 and not os.path.exists(os.path.join(h, 'trials.jsonl'))); check('no raw call of a guarded function', not any(lib.audit_raw_calls(os.path.join(R.HERE, x), force=True) for x in ('b_dxpd.py', 'b_dxpd_core.py'))); check('the label is the first reading, the one with high and low apart is printed', B.RULE == list(B.READINGS)[0] and {B.FIVE, B.HOURS, B.APART} < set(B.READINGS) and FLIPS_OK())
    f = folder('needs'); import bt; bt.run_ok(B.BATCH, f); code, t = bt.run(B.BATCH, home=f); check('with a permission but without the batches before it the run is refused', code == 2 and 'TF0' in t, t.strip()[-160:])

def FLIPS_OK(): return B.FLIPS % B.PARTS == 0 and B.FEW % B.PARTS == 0


if __name__ == '__main__':
    GROUPS = (paths, candles_of_the_bot, counting, ranks, whole, leaks, yardstick, real_step, strong_falls, words, wiring); want = sys.argv[1:]
    for g in GROUPS:
        if not want or g.__name__ in want: group(g)
    end()
