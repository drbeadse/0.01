"""Batch DX-MD on synthetic data: the kernels against slow versions written from the text and against batch CM's, the benchmarks, the intervals, leaks, the wiring."""
import sys; sys.dont_write_bytecode = True
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bt import R, lib, check, group, end, raises, folder
import math
import numpy as np
import b_dxmd as B, b_dxmd_core as M, b_dx_core as X

C = X.C; TF = lib.snap('tf28')

def minutes(n, seed=0, sd=6e-4, notrade=.05, start=30000., tick=.01):
    """n minutes on a price grid: prices and their logs; a minute without a trade stays at the close before it"""
    g = np.random.default_rng(seed); tr = g.random(n) >= notrade; tr[0] = True; o = np.empty(n); h = np.empty(n); l = np.empty(n); c = np.empty(n); p = start; f = lambda x: round(round(x / tick) * tick, 2); z = g.standard_t(4, (n, 2)) / math.sqrt(2.); u = np.abs(g.standard_normal((n, 2)))
    for i in range(n):
        if not tr[i]: o[i] = h[i] = l[i] = c[i] = p; continue
        o[i] = f(p * math.exp(.2 * sd * z[i, 1])); c[i] = f(o[i] * math.exp(sd * z[i, 0])); h[i] = f(max(o[i], c[i]) * (1 + .3 * sd * u[i, 0])); l[i] = f(min(o[i], c[i]) * (1 - .3 * sd * u[i, 1])); h[i] = max(h[i], o[i], c[i]); l[i] = min(l[i], o[i], c[i]); p = c[i]
    return dict(o=o, h=h, l=l, c=c, tr=tr, lo=np.log(o), lh=np.log(h), ll=np.log(l), lc=np.log(c))

def slow(P, s, L, x, d, tt, live, half, cost):
    """one candle from the text, in prices"""
    o = P['o'][s]; e = 1e-9; up = dn = fill = goal = None
    for m in range(L):
        h, l = P['h'][s + m], P['l'][s + m]
        if up is None and h >= o * (1 + x) * (1 - e): up = m
        if dn is None and l <= o * (1 - x) * (1 + e): dn = m
        if m >= live and P['tr'][s + m]:
            b = o * (1 - d)
            if fill is None:
                if l <= b * (1 - tt) * (1 + e): fill = m
            elif goal is None and h >= b * (1 + x) * (1 + tt) * (1 - e): goal = m
    net = 0. if fill is None else x - cost if goal is not None else P['c'][s + L - 1] * (1 - half) / (o * (1 - d)) - 1 - cost; return up, dn, fill, goal, net

def scan(P, s, L, x=.005, tt=1e-4, live=1, half=2.2e-4, cost=4e-4): return M.scan(P['lo'], P['lh'], P['ll'], P['lc'], P['tr'], np.asarray(s, np.int64), L, x, M.DS, tt, live, np.full(len(s), half), cost)


def kernel():
    P = minutes(40000); k = lambda v: -1 if v is None else v; seen = np.zeros(4, int)
    for L, x, tt, live in ((5, .001, 1e-4, 1), (60, .005, 1e-4, 1), (240, .005, 5e-4, 1), (240, .003, 1e-4, 2), (1440, .005, 1e-4, 1)):
        s = np.arange(0, 40000 - L, max(L // 7, 3)); tu, td, f, g, net, *_ = scan(P, s, L, x, tt, live); ok = True; w = 0.
        for i in range(0, len(s), max(len(s) // 700, 1)):
            for j, d in enumerate(M.DS): a = slow(P, int(s[i]), L, x, float(d), tt, live, 2.2e-4, 4e-4); ok &= (tu[i], td[i], f[i, j], g[i, j]) == tuple(k(v) for v in a[:4]); w = max(w, abs(a[4] - net[i, j])); seen += [a[0] is not None, a[1] is not None, a[2] is not None, a[3] is not None]
        check(f'reaches, fills, targets and net returns are those of a slow version in prices: {L} minutes, x {x}, trade-through {tt}, live from minute {live}', ok and w < 1e-7, f'largest difference of a return {w:.1e}')
    check('the fixture has every kind of event', seen.min() > 100, str(seen))
    # one candle by hand: 10000 open, minute 1 touches the buy without a trade-through, minute 2 fills it, minute 2's own high does not count, minute 4 without a trade does not count, minute 5 does
    o = np.array([10000., 9999, 9990, 9995, 10060, 10050, 10000]); h = np.array([10001., 10000, 10060, 9999, 10060, 10056, 10010]); l = np.array([9999., 9975.0, 9973, 9990, 10060, 9990, 9990]); c = np.array([9999., 9990, 9995, 10060, 10060, 10000, 10005]); tr = np.array([1, 1, 1, 1, 0, 1, 1], bool); Q = dict(o=o, h=h, l=l, c=c, tr=tr, **{'l' + k: np.log(v) for k, v in dict(o=o, h=h, l=l, c=c).items()})
    tu, td, f, g, net, *_ = scan(Q, [0], 7); check('by hand: the touch does not fill, the fill minute\'s high and a minute without a trade reach nothing', (f[0, 1], g[0, 1]) == (2, 5) and tu[0] == 2 and td[0] == -1, (f[0].tolist(), g[0].tolist(), int(tu[0])))
    check('a filled order that reaches its target earns 0.5% less 4 bp; one that does not is sold at the last close less the half-spread', abs(net[0, 1] - .0046) < 1e-7 and f[0, 0] == 1 and g[0, 0] == 2 and f[0, 2] == -1)

def against_cm():
    """batch CM's kernels for the same event: a resting buy at -0.5% and the counter-move, and its shuffled minutes with the same seed"""
    nd = 36; P = minutes(nd * 1440, 3); hv = np.full(nd, (6e-4 * math.sqrt(1440)) ** 2); cum = np.linspace(0, 2, 2881)[None]; ver = np.zeros(nd, np.int64); last = np.zeros(nd, bool); last[-1] = True; st = np.where(np.arange(nd) % 3 > 0, 1, -1); z = [P[k] for k in ('lo', 'lh', 'll', 'lc', 'tr')]
    for h in (1, 4, 24):
        L, step = C.FRAMES[h]; use, hit, fill, reach, p1, p3 = C.candles(*z, hv, st, cum, ver, L, step, 5, 10, nd, last, C.MOVE, 1e-4); q = 1440 // step; i = np.flatnonzero(use); s = (i // q + 5) * 1440 + i % q * step; day = i // q + 5
        tu, td, f, g, *_ = scan(P, s, L); cm = np.where(use[i] == 1, td >= 0, tu >= 0); check(f'{h}h: events, fills and targets are those of batch CM\'s kernel', np.array_equal(cm, hit[i] > 0) and np.array_equal(f[:, 2] >= 0, fill[i] > 0) and np.array_equal(g[:, 2] >= 0, reach[i] > 0) and g[:, 2].max() > 0, f'{len(i)} candles, {int(fill.sum())} fills, {int(reach.sum())} targets')
        v = np.full(len(s), hv[0] * L / 1440); b = M.barrier(v, math.log(1.005), -math.log(.995)); check(f'{h}h: the one-sided barrier probabilities are CM\'s', np.abs(np.where(use[i] == 1, b[:, 1], b[:, 0]) - p1[i]).max() < 1e-12)
        a = C.shuffled(*z, np.sqrt(hv), st, L, step, 5, 10, nd, last, C.MOVE, 1e-4, 77, 0, 5, False); E, _ = M.shuffled(*z, s, day, np.zeros((len(s), 4), np.int64), L, C.MOVE, M.DS, 1e-4, 77, 0, 5, nd, 10); up = use[i] == 1; e = lambda x, on: np.bincount(day[on], x[i][on] / 5, nd)
        check(f'{h}h: the shuffled minutes are CM\'s, order by order (fills and targets of the buy at -0.5%)', np.allclose(E[:, 7], e(a[1], up | True)) and np.allclose(E[:, 10], e(a[2], up | True)) and E[:, 10].sum() > 0, f'{E[:, 7].sum():.1f} fills')
        k = np.isin(np.arange(nd), np.flatnonzero(st > 0)); check(f'{h}h: and the falls of the up days', np.allclose(E[k, 1], e(a[0], up)[k]))

def shuffling():
    P = minutes(3000, 5); z = [P[k] for k in ('lo', 'lh', 'll', 'lc', 'tr')]; s = np.arange(0, 2900, 60); d = np.zeros(len(s), np.int64); b = np.tile(np.arange(4), (len(s), 1)); f = lambda a, c, L=60: M.shuffled(*z, s, d, b, L, .005, M.DS, 1e-4, 9, a, c, 1, 10)
    x, y, w = f(0, 40), f(0, 10), f(10, 40); check('permutations in parts give the same as together', np.allclose(x[0], .25 * y[0] + .75 * w[0]) and np.allclose(x[1], .25 * y[1] + .75 * w[1])); check('the sums per bin are the sums per day', np.allclose(x[1].sum(1), x[0][0, :4])); check('up first, down first and the same minute add up', x[0][0, 2] + x[0][0, 3] + x[0][0, 4] <= min(x[0][0, 0] + x[0][0, 1], len(s)) + 1e-9)
    # a slow version of the shuffled first passage: other random numbers, so equal only within noise
    g = np.random.default_rng(1); n = 0; up = 0; first = 0
    for t in s:
        a = np.r_[0., P['lo'][t + 1:t + 60] - P['lc'][t:t + 59]]; bd = P['lc'][t:t + 60] - P['lo'][t:t + 60]; u = P['lh'][t:t + 60] - P['lo'][t:t + 60]; v = P['ll'][t:t + 60] - P['lo'][t:t + 60]
        for _ in range(60): o = g.permutation(60); y = np.cumsum(a[o]) + np.r_[0., np.cumsum(bd[o])[:-1]]; hu = np.flatnonzero(y + u[o] >= math.log(1.005)); hd = np.flatnonzero(y + v[o] <= math.log(.995)); n += 1; up += len(hu) > 0; first += len(hu) > 0 and (not len(hd) or hu[0] < hd[0])
    X_ = f(0, 200)[0][0] / len(s); check('the shares of the shuffled minutes agree with a slow version', abs(X_[0] - up / n) < .03 and abs(X_[2] - first / n) < .03 and up / n > .1, (round(X_[0], 3), round(up / n, 3), round(X_[2], 3), round(first / n, 3)))

def barrier():
    a, b = math.log(1.005), -math.log(.995); v = np.array([1e-9, 1e-5, 5e-5, 3e-4, 1e-2, 1.]); p = M.barrier(v, a, b); w = a + b; ex = []
    for x in v:                                                                              # the other classical form, a sine series: P(up by v) = b/w - sum 2/(k pi) ... e^(-k^2 pi^2 v / (2 w^2))
        k = np.arange(1, 4000); ex.append(b / w + np.sum(2 / (k * np.pi) * (-1.) ** k * np.sin(k * np.pi * b / w) * np.exp(-k ** 2 * np.pi ** 2 * x / (2 * w * w))))
    check('up before down is the sine series of the same problem', np.abs(p[1:, 2] - np.array(ex)[1:]).max() < 1e-9, np.abs(p[1:, 2] - np.array(ex)[1:]).max()); check('without time nothing is reached, with much time one side always is', p[0].max() < 1e-12 and abs(p[-1, 2] + p[-1, 3] - 1) < 1e-9 and abs(p[-1, 2] - b / w) < 1e-9)
    check('one side alone is at least that side first', (p[:, 0] >= p[:, 2] - 1e-15).all() and (p[:, 1] >= p[:, 3] - 1e-15).all()); g = np.random.default_rng(2); z = np.cumsum(g.standard_normal((4000, 4000)) * math.sqrt(5e-5 / 4000), 1); hu = np.where((z >= a).any(1), (z >= a).argmax(1), 9999); hd = np.where((z <= -b).any(1), (z <= -b).argmax(1), 9999); check('and a simulated walk', abs((hu < hd).mean() - p[2, 2]) < .03, (round((hu < hd).mean(), 3), round(p[2, 2], 3)))

def proxies():
    P = minutes(30 * 1440, 6); em = np.arange(30 * 1440); x = .005; e = 1e-9
    for name in ('15m', '1h', '4h'):
        L = M.FRAMES[name]; F = TF.resample(em, P['o'], P['h'], P['l'], P['c'], P['tr'].astype(np.int64), name, (~P['tr']).astype(np.uint8)); s = np.asarray(F['t0']); out = scan(P, s, L); fp, nv, fr = out[5:]; ok = bool((F['n'] == L).all()); cnt = np.zeros(4, int)
        for i in range(len(s)):
            o, h, l, ih, il, lb, hb, ru = (F[k][i] for k in ('o', 'h', 'l', 'ih', 'il', 'lbh', 'hbl', 'ru_in')); u, d = h >= o * (1 + x) * (1 - e), l <= o * (1 - x) * (1 + e); want = (1 if lb > o * (1 - x) * (1 + e) else 2 if hb < o * (1 + x) * (1 - e) else 3) if u and d else 1 if u else 2 if d else 0; ok &= fp[i] == want and nv[i] == ((1 if ih < il else 2 if il < ih else 3) if u and d else want); cnt[want] += 1
            for j, dd in enumerate(M.DS):
                b = o * (1 - dd); f = b * (1 - 1e-4) * (1 + e); t = b * (1 + x) * 1.0001 * (1 - e); ok &= fr[i, j] == (0 if l > f else 3 if il == s[i] else 2 if h >= t and ih > il else 1 if h < t or ru < t / f - 1 - 1e-12 else 3)
        check(f'{name}: the proxy uses tf28\'s own fields of the candle', ok, str(cnt)); tu, td, fi, tg = out[:4]; tr = np.where((tu >= 0) & (td >= 0), np.where(tu < td, 1, np.where(td < tu, 2, 3)), np.where(tu >= 0, 1, np.where(td >= 0, 2, 0))); dec = fp != 3; t2 = np.where(tg >= 0, 2, np.where(fi >= 0, 1, 0)); check(f'{name}: what it decides is always right (L7: certain answers only)', (fp[dec] == tr[dec]).all() and (fr[fr != 3] == t2[fr != 3]).all())

def survival():
    g = np.random.default_rng(3); n = 3000; L = 60; day = np.sort(g.integers(0, 90, n)); dur = g.integers(0, L + 1, n); ev = (g.random(n) < .5) & (dur > 0); cu, dr = M.km(dur, ev, day, 10, 80, L, X.draws(70, 10., 1, 400)); k = (day >= 10) & (day < 80); sv = 1.; ok = 0.
    for t in range(1, L + 1): sv *= 1 - ((dur[k] == t) & ev[k]).sum() / max((dur[k] >= t).sum(), 1); ok = max(ok, abs(cu[t - 1] - (1 - sv)))                # the product-limit formula, as in lib_stats.kaplan_meier
    check('the Kaplan-Meier curve is the product-limit formula', ok < 1e-12, ok)
    one, _ = M.km(dur, ev, day, 10, 80, L, np.ones((1, 70), np.float32)); check('a draw that takes every day once gives the curve itself', np.allclose(_[0], cu)); lo, hi = np.quantile(dr[:, 29], (.05, .95)); check('its interval holds the estimate', lo < cu[29] < hi and dr.shape == (400, L))
    c = np.array([0., .2, .5, .5, .7]); check('the time until a share is reached', M.when(c, .5) == 3 and M.when(c, .9) == 0 and np.array_equal(M.when(np.array([c, c * 0]), .2), [2, 0]))

def intervals():
    """phases and rolling weeks overlap: the interval of a rolling week has to be about sqrt(7) times as wide as one that takes its days as independent"""
    n = 1400; g = np.random.default_rng(4); r = []; q = []
    for i in range(60): z = g.standard_normal(n + 6); y = (np.convolve(z, np.ones(7), 'valid') > 0).astype(float); a = X.ratios(y[:, None], np.ones((n, 1)), X.draws(n, 14., i, 400)); r.append(a['est'][0]); q.append(a['se'][0])
    check('rolling weeks: the standard error from day blocks is that of the estimate over 60 worlds', .7 < np.mean(q) / np.std(r) < 1.25, (round(float(np.mean(q)), 4), round(float(np.std(r)), 4))); check('blocks are never shorter than ten days or twice the candle', X.block_days(g.standard_normal(500), 60) >= 10 and X.block_days(g.standard_normal(500), 10080) >= 14)
    x = X.ratios(np.array([[1., 0], [3, 0]]), np.array([[2., 0], [2, 0]]), X.draws(2, 1., 1, 50)); check('a ratio over nothing is undefined, not zero', x['est'][0] == 1. and math.isnan(x['est'][1]) and math.isnan(x['lo'][1]))
    E = np.zeros((40, M.NC)); g = np.random.default_rng(5); t = g.integers(0, 40, 900); d = np.sort(g.integers(0, 40, 900)); tu = np.where(t < 25, t, -1).astype(np.int16); td = np.where(t % 7 < 3, t // 2, -1).astype(np.int16); f = np.full((900, 3), -1, np.int16); E = M.tally(d, np.stack([np.zeros(900, np.int16), 1 + (t % 2).astype(np.int16)], 1), tu, td, f, f, np.zeros((900, 3), np.float32), 40, 3); S = B.stats(E.sum(1)); c = {k: x / max(y, 1) for k, (x, y) in {k: (v[0][0], v[1][0]) for k, v in S.items()}.items()}
    check('up first, down first, same minute and neither are the whole; both = up and down', abs(c['up_first'] + c['down_first'] + c['same_minute'] + c['neither'] - 1) < 1e-12 and abs(c['both'] - ((tu >= 0) & (td >= 0)).mean()) < 1e-12 and np.allclose(E[1] + E[2], E[0]))

def leaks():
    """no candle reads a minute after its end, and a candle that ends after 2025-12-08 or crosses 2022-01-01 is not there"""
    P = minutes(20000, 8); s = np.arange(0, 19000, 60); L = 240; a = scan(P, s, L); Q = {k: v.copy() for k, v in P.items()}; cut = 12000
    for k in ('o', 'h', 'l', 'c'): Q[k][cut:] *= 1.07; Q['l' + k] = np.log(Q[k])
    b = scan(Q, s, L); e = s + L <= cut; check('a change of the later minutes changes no candle that has ended', all(np.array_equal(x[e], y[e]) for x, y in zip(a, b)) and not np.array_equal(a[0][~e], b[0][~e]))
    d = np.array([X.A18, X.A22 - 1, X.A22 - 1, X.A22, X.AE - 1, X.AE - 1, X.A18 - 1]); end_ = d * 1440 + np.array([1440, 1440, 1441, 60, 1440, 1441, 1440]); check('the windows', X.window_of(d, end_).tolist() == [0, 0, -1, 1, 1, -1, -1])
    cum = np.arange(2881)[None] / 1440.; v = np.zeros(5, np.int64); check('the share of the intraday profile: whole days count one', np.allclose(X.share(cum, v, np.array([0, 1]), np.array([0, 600]), 1440), 1.) and np.allclose(X.share(cum, v, np.array([0]), np.array([0]), 10080), 7.) and np.allclose(X.share(cum, v, np.array([0]), np.array([1380]), 120), 120 / 1440.)); check('and of the minutes left after a fill', abs(B.part(cum, v, np.array([0]), np.array([60]), np.array([3000]))[0] - 2940 / 1440.) < 1e-12)

def wiring():
    check("the held-out ratio divides: Bitstamp's trades show more fills than the quotes", B.on_quotes(.535, 1.07) == .535 / 1.07 and B.on_quotes(None, 1.07) is None and B.on_quotes(.5, None) is None)
    src = open(B.__file__, encoding='utf-8').read(); check('and the column uses it', src.count('divided_by_the_ratio=on_quotes(') == 1 and 'times_the_ratio' not in src)
    A = [a for a in B.ARMS if a.kind == 'test']; v = [a for a in B.ARMS if a.kind == 'variant']; check('one more counted key for all other readings together', [a.id for a in v] == [B.OTHER] and v[0].note.startswith('reading') and B.BATCH.planned == {'descriptive': len(A) + 1}); R._check_arms(B.BATCH, B.ARMS); check('15 counted keys in block 11, one per frame, the row in the name', len(A) == 15 and all(a.kind == 'test' and a.block == '11' and a.family == 'descriptive' and a.name.startswith('DX-MD ') for a in A) and [a.config['minutes'] for a in A] == [TF.LEN_MIN[f] for f in M.FRAMES]); check('no S3, after TF0, HV and CM', B.BATCH.s3 is False and B.BATCH.needs == ('TF0', 'HV', 'CM') and B.BATCH.b == 8)
    c = R.Ctx(B.BATCH, None, None, 1); check('the seed of 2.8', c.seed(X.ROW['DX-MD'], X.wtype(c)) == 20269223); c.gates = B.WORLDS['TF0-failed'].gates; check('without TF0 nothing runs', B.BATCH.blocked(c) == 'not run: data defect')
    h = folder('home'); code = R.main(B.BATCH, [], home=h); check('the real path is refused without a permission file', code == 2 and not os.path.exists(os.path.join(h, 'trials.jsonl'))); check('no raw call of a guarded function', not any(lib.audit_raw_calls(os.path.join(R.HERE, x), force=True) for x in ('b_dxmd.py', 'b_dxmd_core.py', 'b_dx_core.py')))
    f = folder('needs'); import bt; bt.run_ok(B.BATCH, f); code, t = bt.run(B.BATCH, home=f); check('with a permission but without the batches before it the run is refused', code == 2 and 'TF0' in t, t.strip()[-160:])
    check('every frame has its phases from 2.2', [len(a.config['phases']) for a in A] == [5, 2, 3, 6, 12, 2, 3, 4, 6, 10, 12, 24, 2, 3, 7]); check('words for times', [B.hm(x) for x in (None, 0, 90, 150, 4320, math.inf)] == ['never', '0 min', '90 min', '2.5 h', '3.0 d', 'never'])


if __name__ == '__main__':
    GROUPS = (kernel, against_cm, shuffling, barrier, proxies, survival, intervals, leaks, wiring); want = sys.argv[1:]
    for g in GROUPS:
        if not want or g.__name__ in want: group(g)
    end()
