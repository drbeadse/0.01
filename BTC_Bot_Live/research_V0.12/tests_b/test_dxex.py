"""Batch DX-EX on synthetic data: the fills against a slow version written from the text and against V0.11's own code, prices, look-ahead, stale and missing minutes, windows, the forms of the cost, the
scatter, the wiring."""
import sys; sys.dont_write_bytecode = True
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bt import R, lib, check, group, end, raises, folder
import ast, math, types
from unittest import mock
import numpy as np, pandas as pd
import b_dxex as B, b_dxex_core as Q, b_dxmd_core as M, b_dx_core as X
import v12_worlds as VW

def real(*a, **k): raise RuntimeError('a test does not open the real store')
lib.store = real                                                   # every group brings its own minutes; a forgotten one stops here and reads no market series

def book(n, seed=0, sd=6e-4, notrade=.1, half=2.2e-4, missing=.0, stale=0.):
    """n minutes of quotes and trades on a price grid, on the axis of the batch (padded with minutes without a quote)"""
    g = np.random.default_rng(seed); N = Q.DAYS * 1440; lp = math.log(6e4) + np.cumsum(sd * g.standard_t(4, n)) / 1.4; c = np.exp(lp); o = np.r_[6e4, c[:-1]] * (1 + 1e-4 * g.standard_normal(n)); hi = np.maximum(o, c) * (1 + 3e-4 * np.abs(g.standard_normal(n))); lo = np.minimum(o, c) * (1 - 3e-4 * np.abs(g.standard_normal(n)))
    D = {k: np.full(N, np.nan) for k in ('bo', 'bh', 'bl', 'bc', 'ao', 'ah', 'al', 'ac', 'hi', 'lo')}; f = lambda x: np.round(x, 1); s = 1 + half * np.exp(.5 * g.standard_normal(n))
    for k, v in zip('ohlc', (o, hi, lo, c)): D['b' + k][:n] = f(v / s); D['a' + k][:n] = f(v * s)
    e = 1 + 2e-4 * g.standard_normal(n); D['hi'][:n] = f(hi * e); D['lo'][:n] = f(lo * e); D['tr'] = np.zeros(N, bool); D['tr'][:n] = g.random(n) >= notrade; D['has'] = np.zeros(N, bool); D['has'][:n] = g.random(n) >= missing; D['on'] = D['has'].copy(); D['on'][:n] &= g.random(n) >= stale; D['tr11'] = D['tr']; return D

def slow(D, t0, LM, side, off, tt, live=1, at=0):
    """one order from the text of b_dxex_core.py: price and, per rule, the fill minute"""
    b, a = D['bo'][t0 + at], D['ao'][t0 + at]
    if off == 0: p = b if side > 0 else a
    else: p = math.floor(round(b * (1 - off) * 10, 6)) / 10 if side > 0 else math.ceil(round(a * (1 + off) * 10, 6)) / 10
    out = [0, 0]
    for m in range(live, LM):
        t = t0 + m
        if t >= len(D['on']) or not D['on'][t]: continue
        if not out[0] and (D['al'][t] < p if side > 0 else D['bh'][t] > p): out[0] = m
        if not out[1] and D['tr'][t]:
            q = p * (1 - side * tt); x = D['lo'][t] if side > 0 else D['hi'][t]
            if tt == 0: hit = x < p if side > 0 else x > p
            else: hit = x <= q * (1 + 1e-12) if side > 0 else x >= q * (1 - 1e-12)
            if hit: out[1] = m
    return p, out

def fills():
    D = book(20000, 1, missing=.01, stale=.05); t0 = np.arange(60, 18000, 60); t0 = t0[D['has'][t0]]; seen = 0
    for tt, live, at in ((1e-4, 1, 0), (5e-4, 1, 0), (0., 1, 0), (1e-4, 2, 0), (1e-4, 1, 1)):
        u = t0[D['has'][t0 + at]]; P, k = Q.orders(D, u, live, tt, 1439, at=at); ok = True
        for i, s in enumerate((1, -1)):
            for j, o in enumerate(Q.OFFS):
                for LM in (5, 60, 1440):
                    for n in range(0, len(u), 11 if LM < 1440 else 37):
                        p, z = slow(D, int(u[n]), LM, s, o, tt, live, at); w = [int(x) if 0 < x < LM else 0 for x in k[i, j, n]]; ok &= abs(p - P[i, j, n]) < 1e-6 and w == z; seen += sum(x > 0 for x in z)
        check(f'prices and fill minutes equal the slow version: trade-through {tt * 1e4:.0f} bp, live from {live}, price of minute {at}', ok)
    check('orders filled and did not', seen > 2000 and (k[..., 0] == 0).any() and (k[..., 1] == 0).any(), seen)

def prices():
    f = lambda s, o, b=60000.0, a=60010.0: float(Q.price(np.array([b]), np.array([a]), s, o)[0]); check('join is the quote', (f(1, 0.), f(-1, 0.)) == (60000., 60010.)); check('2 and 5 bp on the 0.1 step, away from the market', [round(x, 6) for x in (f(1, 2e-4), f(1, 5e-4), f(-1, 2e-4), f(-1, 5e-4))] == [59988., 59970., 60022.1, 60040.1] and f(1, 2e-4, 60000.3) == 59988.200000000004 or round(f(1, 2e-4, 60000.3), 6) == 59988.2)

def lookahead():
    D = book(12000, 2); t0 = np.arange(60, 9000, 60); L = 240; P, k = Q.orders(D, t0, last=L - 1); x = Q.results(D, t0, L, P, k); E = {q: v.copy() for q, v in D.items()}
    for q in ('bh', 'bl', 'bc', 'ah', 'al', 'ac', 'hi', 'lo'): E[q][t0] *= 1.05
    k1 = Q.orders(D, t0, last=59)[1]; P2, k2 = Q.orders(E, t0, last=59); check('nothing of the first minute after its open changes a price or a fill of its own order', np.array_equal(P, P2) and np.array_equal(k1, k2) and (k1 > 0).any())
    one = np.array([t0[7]]); E = {q: v.copy() for q, v in D.items()}
    for q in ('bo', 'bh', 'bl', 'bc', 'ao', 'ah', 'al', 'ac', 'hi', 'lo'): E[q][one[0] + 2 * L:] *= .9
    Pa, ka = Q.orders(D, one, last=L - 1); Pb, kb = Q.orders(E, one, last=L - 1); a, b = Q.results(D, one, L, Pa, ka), Q.results(E, one, L, Pb, kb); check('nothing after the next candle changes an outcome', all(np.array_equal(a[q], b[q], equal_nan=True) for q in a) and np.array_equal(ka, kb))
    for q in ('bo', 'bh', 'bl', 'bc', 'ao', 'ah', 'al', 'ac', 'hi', 'lo'): E[q][one[0] + L:] *= .9
    Pb, kb = Q.orders(E, one, last=L - 1); b = Q.results(E, one, L, Pb, kb); check("nothing after the candle's end changes a fill, the markout at the end, the drift or the shortfall; the second markout does change", np.array_equal(ka, kb) and all(np.array_equal(a[q], b[q]) for q in ('F', 'mk', 'dr', 'sf', 'once')) and not np.array_equal(a['mk2'], b['mk2']))
    Pc, kc = Q.orders(D, one, last=1439); check('the life of the longest candle holds the shorter one', np.array_equal(np.where(kc < L, kc, 0), ka))

def by_hand():
    """one buy and one sell on flat quotes with one move, every number worked out by hand"""
    N = Q.DAYS * 1440; D = {k: np.full(N, 50000.) for k in ('bo', 'bh', 'bl', 'bc', 'hi', 'lo')}; D.update({k: np.full(N, 50010.) for k in ('ao', 'ah', 'al', 'ac')}, **{k: np.ones(N, bool) for k in ('has', 'on', 'tr', 'tr11')}); t = np.array([600]); m0 = 50005.
    D['al'][603] = 49999.9; D['bc'][604] = 49900.; D['ac'][604] = 49910.; D['bc'][609] = 50100.; D['ac'][609] = 50110.; D['ao'][601] = 50020.
    P, k = Q.orders(D, t, last=4); x = Q.results(D, t, 5, P, k); bp = lambda a, b: (a / b - 1) * 1e4
    check('no price was passed before the order was live', not x['ps'].any())
    check('the buy at the quote fills in minute 3 by quotes, not by Bitstamp; the sell does not', k[0, 0, 0].tolist() == [3, 0] and k[1, 0, 0].tolist() == [0, 0] and k[0, 1, 0].tolist() == [0, 0])
    check('markouts of the buy', abs(x['mk'][0, 0, 0, 0] - bp(49905, 50000)) < 1e-9 and abs(x['mk2'][0, 0, 0, 0] - bp(50105, 50000)) < 1e-9); check('drift: against a buy when the price rises, against a sell when it falls', abs(x['dr'][0, 0, 0, 0] - bp(49905, m0)) < 1e-9 and abs(x['dr'][1, 0, 0, 0] + bp(49905, m0)) < 1e-9)
    check('shortfall: the filled buy at its price, the unfilled sell at the bid of the end', abs(x['sf'][0, 0, 0, 0] - bp(50000, m0)) < 1e-9 and abs(x['sf'][1, 0, 0, 0] + bp(49900, m0)) < 1e-9 and abs(x['sf'][0, 1, 0, 0] - bp(49910, m0)) < 1e-9); check('at once: the quote of the next minute', abs(x['once'][0, 0] - bp(50020, m0)) < 1e-9 and abs(x['once'][1, 0] + bp(50000, m0)) < 1e-9)
    D['on'][604] = False; y = Q.results(D, t, 5, P, k); check('a stale last minute gives no mark', not y['m1'][0] and y['m2'][0]); D['on'][603] = False; check('a stale minute fills nothing', Q.orders(D, t, last=4)[1][0, 0, 0, 0] == 0); D['al'][601] = 49999.; h, g = Q.passed(D, t, P); check('passed when live: read from the open, not from the low', not h.any()); D['ao'][601] = 49990.; h, g = Q.passed(D, t, P); check('and by how much; the order counts as passed in the results', Q.results(D, t, 5, P, k)['ps'][0, 0, 0, 0] and h[0, 0, 0] and abs(g[0, 0, 0] - 2.) < 1e-9 and not h[1].any())

def places():
    D = book(5000, 3); D['on'][120] = False; D['on'][179] = False; left = np.ones(Q.DAYS, bool); left[2] = False; t = Q.placements(D, left); check('an order needs fresh quotes in its minute and in the one before; a day that TF0 left out has none', 120 not in t and 180 not in t and 0 not in t and 60 in t and 240 in t and not ((t >= 2880) & (t < 4320)).any() and (t % 60 == 0).all() and t.max() < 5000)
    D['has'][:] = True; e = Q.WINDOWS['fit'][1] * 1440; z = np.array([0, e - 480, e - 479, e - 240, e, Q.DAYS * 1440 - 480, Q.DAYS * 1440 - 479]); check('windows: the candle and the next one end inside (L11)', Q.member(D, z, 240).tolist() == [0, 0, -1, -1, 1, 1, -1]); D['has'][100] = False; check('a missing minute inside the candle takes the order out, one after it does not', Q.member(D, np.array([0, 96, 101]), 5).tolist() == [0, -1, 0]); check('the held window begins 2025-07-01 and the axis ends 2025-12-08', Q.WINDOWS == {'fit': (0, 274), 'held': (274, 435)} and Q.DAY1 <= lib.S3_DAY)

def sums():
    D = book(60000, 4, stale=.02); t0 = Q.placements(D, np.ones(Q.DAYS, bool)); t0 = t0[t0 < 58000]; L = 240; P, k = Q.orders(D, t0); x = Q.results(D, t0, L, P, k); names, G = B.strata('4h', t0); use = Q.member(D, t0, L) == 0; day = t0 // 1440; E = Q.day_sums(x, day, use, G, len(names), Q.DAYS); S = Q.stats(E.sum(3))
    check('strata: both sides, two sides, the four phases of the hourly grid', names == [('all', 'both sides'), ('side', 'buy'), ('side', 'sell')] + [("phase, hours after the frame's own grid", str(h)) for h in range(4)] and [len(B.strata(f, t0)[0]) for f in B.FR] == [3, 3, 3, 7, 27]); check('both sides = buys + sells = all phases', np.allclose(E[0], E[1] + E[2]) and np.allclose(E[0], E[3:].sum(0)))
    ok = True
    for g, sel in ((0, [(0, use), (1, use)]), (2, [(1, use)]), (4, [(0, use & (t0 // 60 % 4 == 1)), (1, use & (t0 // 60 % 4 == 1))])):
        for j in range(3):
            for r in range(2):
                q = lambda v: np.concatenate([np.broadcast_to(v, x['F'].shape)[i, j][u, r] for i, u in sel]); m = np.concatenate([x['m1'][u] for _, u in sel]); m2 = np.concatenate([x['m2'][u] for _, u in sel]); F = q(x['F']); w = [F.mean(), q(x['mk'])[F & m].mean(), q(x['mk2'])[F & m2].mean(), (~F & m).sum() / m.sum(), q(x['dr'])[~F & m].mean()]
                w += [w[3] * w[4] - w[1], w[3] * w[4] - (1 - w[3]) * w[1], q(x['sf'])[m].mean()]; ok &= np.allclose(S[g, j, r, :8], w, rtol=1e-10)
    check('every statistic equals the means taken by hand', ok); e = E[:1].copy(); e[..., Q.I_['mf']] = 0; e[..., Q.I_['mk']] = 0; w = Q.stats(e.sum(3))[0, 0, 0]; check('without a filled order there is no markout and no cost as written, and the cost per order is the drift alone', np.isnan(w[[1, 5]]).all() and abs(w[6] - w[3] * w[4]) < 1e-9)
    q = np.concatenate([k[i, 0][use, 0] for i in (0, 1)]); hit = (q > 0) & (q < L); wt = X.draws(274, 10., [1], 50); cu, de = M.km(np.where(hit, q + 1, L), hit, np.r_[day[use], day[use]], 0, 274, L, wt); check('the fill curve ends at the share filled and counts the fill minute as the time by which it happened', abs(cu[-1] - S[0, 0, 0, 0]) < 1e-12 and cu[0] == 0 and abs(cu[1] - ((q == 1)).mean()) < 1e-12)

def scatters():
    g = np.random.default_rng(6); d = np.sort(np.r_[g.integers(0, 40, 300), g.integers(45, 90, 300)]); a, b = g.standard_normal((2, 600)); a[::17] = np.nan; o = Q.scatter(a, b, d); s = pd.Series(a - b).groupby(d).mean().dropna(); p = s.reindex(range(90)); z = pd.DataFrame(dict(x=p, y=p.shift(-1))).dropna()
    check('the scatter from day to day equals pandas', abs(o['sd_of_days_bp'] - s.std()) < 1e-12 and abs(o['lag1'] - z.x.corr(z.y)) < 1e-12 and o['days'] == len(s) and o['orders'] == np.isfinite(a).sum()); check('days that do not follow each other are no pair', Q.scatter(np.arange(6.), np.zeros(6), np.array([0, 2, 4, 6, 8, 10]))['lag1'] is None); check('no order, no number', Q.scatter(np.full(3, np.nan), np.zeros(3), np.arange(3)) == dict(orders=0, days=0, mean_of_days_bp=None, sd_of_days_bp=None, lag1=None))

def v011():
    """V0.11's order builder, taken from its file and run on the same minutes"""
    src = open(os.path.join(R.BOT if hasattr(R, 'BOT') else os.path.dirname(R.HERE), 'research_V0.11', 'b5_execution.py'), encoding='utf-8').read(); tree = ast.parse(src); want = {'order_prices', 'first_hit', 'build_orders'}; T = lambda s: pd.Timestamp(s, tz='UTC')
    ns = dict(np=np, pd=pd, swv=np.lib.stride_tricks.sliding_window_view, TICK=.1, BP=1e4, DELTAS=('join', 'm2', 'm5'), DAY_END=pd.Timedelta(hours=23, minutes=59), FIT0=T('2024-09-30'), HELD0=T('2025-07-01'), HELD_END=T('2025-12-08'), S3_0=T('2025-12-09'), T=T)
    exec(compile(ast.Module([f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name in want], []), 'b5_execution', 'exec'), ns)
    D = book(Q.DAYS * 1440, 7, sd=4e-4, missing=0., stale=.03); D['has'][50000:50007] = False; D['on'] &= D['has']; n = len(D['has']); idx = pd.date_range('2024-09-30', periods=n, freq='min', tz='UTC'); O = types.SimpleNamespace(index=idx, n=n, em0=Q.DAY0 * 1440, hasq=D['has'], rv1h=np.zeros(n), bid_o=np.where(D['has'], D['bo'], np.nan), ask_o=np.where(D['has'], D['ao'], np.nan), ask_l=D['al'], bid_h=D['bh'], lm=np.where(D['tr'], D['lo'], np.inf), hm=np.where(D['tr'], D['hi'], -np.inf), ref=(D['bc'] + D['ac']) / 2, mid_c=(D['bc'] + D['ac']) / 2)
    F = ns['build_orders'](O); ctx = types.SimpleNamespace(); names = dict(join='join', m2='2 bp', m5='5 bp'); ok, tot = True, 0
    with mock.patch.object(B, 'data', lambda c: (D, None, None)): mine = B.again(ctx)
    for x in mine:
        z = F[(F.win == x['window']) & (F.delta.map(names) == x['order'])]; tot += len(z); ok &= len(z) == x['orders'] and abs((z.ta > 0).mean() - x['bitstamp']) < 1e-12 and abs((z.tb > 0).mean() - x['quotes']) < 1e-12 and z.ta[z.ta > 0].median() == x['median_minutes_bitstamp'] and z.tb[z.tb > 0].median() == x['median_minutes_quotes']
    check("B5.3 made again: orders, shares and medians equal V0.11's own code on the same minutes", ok and tot > 50000 and len(mine) == 6, tot)
    check("the published numbers that stand beside it are V0.11's: held ratio 1.070, fit 1.003", all(abs(sum(B.B53[w, o][1] for o in Q.ORDERS) / sum(B.B53[w, o][2] for o in Q.ORDERS) - r) < 2e-3 for w, r in (('fit', 1.003), ('held', 1.068))))

def steps():
    """the steps on one book: the table, the curves, the pairs of policies, the settings and the text"""
    D = book(Q.DAYS * 1440, 8, sd=3e-4, missing=0., stale=.004); D['has'][70000:70003] = False; D['on'] &= D['has']; left = np.ones(Q.DAYS, bool); left[40] = False; t0 = Q.placements(D, left); ctx = R.Ctx(B.BATCH, 'PW-lag', None, 1); ctx.gates = X.gates(bad=('15m',)); B._KEEP.clear()
    with mock.patch.object(B, 'data', lambda c: (D, t0, left)):
        F = B.frame(ctx, '4h'); V = B.frame(ctx, '4h', 1); G = B.frame(ctx, '15m'); P, k = B.placed(ctx, 1e-4)[2:]; _, tv, Pv, kv = B.placed(ctx, 1e-4, at=1); pol = B.policies(ctx); se = B.settings(ctx); cn = B.counts(ctx); all_ = [B.frame(ctx, f) for f in B.FR], [B.frame(ctx, f, 1) for f in B.FR]; ag = B.again(ctx)
    text = lambda c: B.finish(types.SimpleNamespace(gates=ctx.gates), dict(frames=dict(counts=c, frames=all_[0], live=all_[1]), policies=pol, settings=se, again=ag)); res = text(cn)
    A = {(x['window'], x['rule'], x['order'], x['value']): x for x in F['rows']}; C_ = {(x['window'], x['rule'], x['order'], x['side']): x for x in F['curves']}; w = Q.member(D, t0, 240); u = w == 1; hit = (k > 0) & (k < 240); a = A['held', 'bitstamp', '2 bp', 'sell']
    check('a cell of the table equals a count by hand; the held-out ratio divides', len(A) == 2 * 2 * 3 * 7 and a['orders'] == u.sum() and abs(a['fill_rate'] - hit[1, 1, u, 1].mean()) < 1e-12 and abs(a['fill_rate_divided_by_the_ratio'] - a['fill_rate'] / 1.07) < 1e-12 and A['fit', 'bitstamp', '2 bp', 'sell'].get('fill_rate_divided_by_the_ratio') is None and a['median_minutes_of_the_filled'] == np.median(k[1, 1, u, 1][hit[1, 1, u, 1]]) + 1)
    check('the ratio of the rules, every estimate inside its interval, the curve ends at the share filled', all(abs(A[w_, 'bitstamp', o, 'both sides']['fill_rate_over_that_of_the_quotes'] - A[w_, 'bitstamp', o, 'both sides']['fill_rate'] / A[w_, 'quotes', o, 'both sides']['fill_rate']) < 1e-12 for w_ in Q.WINDOWS for o in Q.ORDERS) and all(x[s + '_low'] <= x[s] <= x[s + '_high'] for x in F['rows'] if x['value'] == 'both sides' for s in Q.STATS) and all(abs(C_[q]['by_240'] - A[q]['fill_rate']) < 2e-6 for q in C_))
    h = Q.passed(D, t0, P)[0][1, 0, u]; q = A['held', 'quotes', 'join', 'sell']; check('passed before live, and the share filled when those orders are refused', abs(q['passed_before_live'] - h.mean()) < 1e-12 and h.any() and abs(q['fill_rate_if_passed_are_refused'] - (hit[1, 0, u, 0] & ~h).mean()) < 1e-12)
    L_ = {(x['window'], x['rule'], x['order'], x['value']): x for x in V['rows']}; uv = Q.member(D, tv, 240) == 1; hv = (kv[0, 0, uv, 0] > 0) & (kv[0, 0, uv, 0] < 240); y = L_['held', 'quotes', 'join', 'buy']; cv = [x for x in V['curves'] if (x['window'], x['rule'], x['order'], x['side']) == ('held', 'quotes', 'join', 'buy')][0]
    check('the row beside it: priced from the open of the first live minute, nothing passed, minutes counted from there', V['rows'][0]['price'] == 'live' and V['rows'][0]['arm'] == B.OTHER and F['rows'][0]['price'] == 'hour' and np.array_equal(Pv[0, 0], D['bo'][tv + 1]) and all(x['passed_before_live'] == 0 for x in V['rows']) and abs(y['fill_rate'] - hv.mean()) < 1e-12 and y['median_minutes_of_the_filled'] == np.median(kv[0, 0, uv, 0][hv]) and abs(cv['by_1'] - (kv[0, 0, uv, 0] == 1).mean()) < 1e-6 and abs(cv['by_240'] - hv.mean()) < 1e-6 and y['fill_rate'] != A['held', 'quotes', 'join', 'buy']['fill_rate'])
    check('a frame whose proxy is not validated uses 5 bp', (G['tt_bp'], G['validated'], F['tt_bp'], F['validated']) == (5., False, 1., True) and len(pol) == 1920)
    x4, x1 = (Q.results(D, t0, L, P, k) for L in (240, 1440)); v = (w == 0) & (Q.member(D, t0, 1440) == 0) & x4['m1'] & x1['m1']; y = pd.Series((x4['sf'][0, 0, :, 0] - x1['sf'][0, 2, :, 0])[v]).groupby(t0[v] // 1440).mean(); z = [q for q in pol if q['price'] == 'hour' and (q['policy'], q['against'], q['window'], q['side'], q['rule']) == ('join for 4h', '5 bp for 1d', 'fit', 'buy', 'quotes')]
    check('a pair of policies by hand: the hours in which both exist, the day means, their scatter', len(z) == 1 and z[0]['orders'] == v.sum() and abs(z[0]['mean_of_days_bp'] - y.mean()) < 1e-9 and abs(z[0]['sd_of_days_bp'] - y.std()) < 1e-9); o = [q for q in pol if (q['policy'], q['against'], q['window'], q['side'], q['rule']) == ('join for 4h', 'at once', 'held', 'sell', 'bitstamp')]; lo = o[1]; o = o[0]; xv = Q.results(D, tv, 240, Pv, kv); w_ = uv & xv['m1'] & xv['once_ok']; yv = pd.Series((xv['sf'][1, 0, :, 1] - xv['once'][1])[w_]).groupby(tv[w_] // 1440).mean()
    check('the same pair for orders priced when they go live', (o['price'], lo['price']) == ('hour', 'live') and lo['orders'] == w_.sum() and abs(lo['mean_of_days_bp'] - yv.mean()) < 1e-9 and abs(lo['sd_of_days_bp'] - yv.std()) < 1e-9 and lo['mean_of_days_bp'] != o['mean_of_days_bp']); v = u & x4['m1'] & x4['once_ok']; y = pd.Series((x4['sf'][1, 0, :, 1] - x4['once'][1])[v]).groupby(t0[v] // 1440).mean(); check('and against a trade at once', abs(o['mean_of_days_bp'] - y.mean()) < 1e-9)
    S = {(x['setting'], x['frame'], x['window'], x['rule'], x['order']): x for x in se}; r0 = S['registered', '4h', 'held', 'bitstamp', '2 bp']; r5 = S['Bitstamp trade-through 5 bp', '4h', 'held', 'bitstamp', '2 bp']; check("the settings: the registered one is the table's; 5 bp fills less, any amount more; the frame that already uses 5 bp has no such row", abs(r0['fill_rate'] - A['held', 'bitstamp', '2 bp', 'both sides']['fill_rate']) < 1e-12 and r5['fill_rate'] < r0['fill_rate'] < S["Bitstamp beyond the price by any amount (B5.3's rule)", '4h', 'held', 'bitstamp', '2 bp']['fill_rate'] and ('Bitstamp trade-through 5 bp', '15m', 'held', 'bitstamp', '2 bp') not in S and S['live one minute later', '4h', 'held', 'quotes', 'join']['fill_rate'] < S['registered', '4h', 'held', 'quotes', 'join']['fill_rate'])
    check('what was left out is counted', cn['fit']['without_a_quote'] == 3 and cn['fit']['stale'] == int((D['has'] & ~D['on'])[:274 * 1440].sum()) and cn['fit']['hours_with_an_order'] == int((t0 < 274 * 1440).sum()) and cn['held']['4h']['hour']['hours_with_an_order'] - cn['held']['4h']['hour']['left_out_for_a_missing_minute'] == u.sum() and cn['fit']['1d']['hour']['left_out_for_a_missing_minute'] == int(((t0 > 70000 - 1440) & (t0 <= 70000)).sum()) and cn['fit']['5m']['hour']['left_out_for_a_missing_minute'] == 0 and cn['held']['4h']['hour']['without_a_mark'] == int((~D['on'][t0[u] + 239]).sum()) and 0 < cn['fit']['passed_when_live']['join']['share'] < 1); T = res.files['DX-EX_RESULTS.txt']; check('files: statistics only, at most 5,000 rows each; the text opens with what it is and that it decides nothing', all(len(v) <= 5000 for n, v in res.files.items() if n.endswith('.csv')) and 'decides nothing' in T.split('\n')[0] and '15m' in T.split('Proxy not validated')[1][:120] and 'NOT TO BE ADOPTED' in T.split('\n')[2] and 'no mean per order' in T and 'A twin copies this one' in T and res.gate['may_be_adopted'] is False and not any(q in T for q in ('nan', 'None', 'inf ')) and res.gate['decides'] is False and set(res.outcomes) == {a.id for a in B.ARMS}, [q for q in ('nan', 'None', 'inf ') if q in T])
    c = cn['held']['4h']['live']; x = Q.results(D, tv, 240, Pv, kv); check("... for the rows 'live' too, and the mark one candle later beside the first", c['hours_with_an_order'] - c['left_out_for_a_missing_minute'] == uv.sum() and c['without_a_mark'] == (uv & ~x['m1']).sum() and c['without_a_mark_one_candle_later'] == int((~D['on'][tv[uv] + 479]).sum()) and cn['held']['4h']['hour']['without_a_mark_one_candle_later'] == int((~D['on'][t0[u] + 479]).sum()) and c != cn['held']['4h']['hour'] and c['share_without_a_mark_one_candle_later'] == c['without_a_mark_one_candle_later'] / uv.sum()
          and cn['held']['hours_with_an_order'] - cn['held']['hours_with_an_order_live'] == int((~D['on'][t0[t0 >= 274 * 1440] + 1]).sum()) > 0)
    z_ = int(tv[uv][-1]); on = D['on'].copy(); on[z_ + 479] = False; a0, a1 = (B.lost(dict(D, on=o_), tv, 240, 1) for o_ in (D['on'], on)); check('a stale minute at the end of the next candle of the last order takes the later mark and not the first', D['on'][z_ + 479] and a1['without_a_mark_one_candle_later'] == a0['without_a_mark_one_candle_later'] + 1 and a1['without_a_mark'] == a0['without_a_mark'] and a0 == c)
    words(D, t0, tv, Pv, kv, cn, pol, res, lambda c: text(c).files['DX-EX_RESULTS.txt'])
    B._KEEP.clear()

def words(D, t0, tv, Pv, kv, cn, pol, res, again):
    """what the independent check of the code asked the text to say, each beside the number that it speaks about"""
    T = res.files['DX-EX_RESULTS.txt']; L = T.split('\n'); mid = lambda t, c='o': (D['b' + c][t] + D['a' + c][t]) / 2; x = Q.results(D, tv, 240, Pv, kv); hit = (kv[0, 0, :, 0] > 0) & (kv[0, 0, :, 0] < 240); m0, m1 = mid(tv), mid(tv + 1); i = np.flatnonzero(x['m1']); move = (m1 - m0) / m0 * 1e4
    a = (D['bo'][tv + 1] - m0) / m0 * 1e4; one, both = x['sf'][0, 0, :, 0] - move, (x['sf'][0, 0, :, 0] - move + x['sf'][1, 0, :, 0] + move) / 2; check("shortfall and drift of a 'live' order start from the mid at the open of the hour: one minute of movement is in them, and cancels between the two sides of an hour",
        np.allclose(x['sf'][0, 0, hit, 0], a[hit]) and np.allclose(x['dr'][0, 0, i, 0], (mid(tv[i] + 239, 'c') - m0[i]) / m0[i] * 1e4) and np.abs(move).max() > 1 and np.nanmax(np.abs(one - x['sf'][0, 0, :, 0])) > 1 and np.allclose(both, x['sf'][:, 0, :, 0].mean(0), equal_nan=True))
    w = [y for y in L if 'one minute of market movement' in y]; check('the text says so, in both windows, for the drift, the shortfall and the cost as written, and names the reference', len(w) == 4 and sum('The drift starts from the mid at the open of the hour, for both prices' in y for y in w) == 2 and sum("For the row 'live', and for a trade at once" in y for y in w) == 2 and T.count("'shortfall' = price against the mid at the decision (the open of the hour, for both prices and for a trade at once)") == 2 and T.count("The drift in it starts from the mid at the open of the hour for 'live' too") == 2 and 'mid of the opens at the hour' in res.files['DX-EX.json']['fields']['drift_and_shortfall_from'])
    d = {y['id']: y['what'] for y in res.deviations}['D-V12-DX-EX-3']; n = [sum(y['price'] == q for y in pol) for q in ('hour', 'live')]; check('the deviation names both sets of 960 pairs of policies and the file that holds them', n == [960, 960] and d.count('960') == 2 and f'{sum(n):,}' in d and 'first live minute' in d and 'column price of DX-EX_policy_scatter.csv' in d and len(res.files['DX-EX_policy_scatter.csv']) == sum(n))
    E = {q: v.copy() for q, v in D.items()}
    for q in ('bh', 'bl', 'bc', 'ah', 'al', 'ac', 'hi', 'lo'): E[q][tv] *= 1.05
    P1, k1 = Q.orders(E, tv, last=59, at=1)
    for q in ('bh', 'bl', 'bc', 'ah', 'al', 'ac', 'hi', 'lo'): E[q][tv + 1] *= 1.05
    P2, k2 = Q.orders(E, tv, last=59, at=1); kk = np.where(kv < 60, kv, 0); check("an order 'live' knows its own first open and nothing after it: minute t0 changes neither price nor fill, the rest of minute t0 + 1 changes the fill alone; the text says that the fill may come in that minute, where 'hour' waits one", np.array_equal(P1, Pv) and np.array_equal(k1, kk) and np.array_equal(P2, Pv) and not np.array_equal(k2, kk) and (kv == 1).any()
          and "'live': the price is the open of that next minute, and the fill may come in that same minute." in T and 'the minute of latency that L12 asks for is not there' in T and "'hour': the price is the open of bid or ask at the hour" in T)
    q_ = lambda k, w_: ', '.join(f"{f} {X.pct(cn[w_][f]['hour'][k], 2)} and {X.pct(cn[w_][f]['live'][k], 2)}" for f in B.FR); check('the lines under the tables give both kinds of rows and both marks', all(T.count(f"Orders 'hour' and 'live'. Left out because a minute of the candle has no quote: {q_('share_left_out', w_)}.") == 3 and T.count(f"(stale quote), so not in the numbers in bp: {q_('share_without_a_mark', w_)}; without a mark one candle later, so not in that column: {q_('share_without_a_mark_one_candle_later', w_)}.") == 3 for w_ in Q.WINDOWS))
    check('the size of the rounding in the price step stands under the table of the fills', T.count(B.ROUNDING.strip()) == 2 and '0.07 percentage points' in B.ROUNDING and '0.14 of its buys' in B.ROUNDING and B.ROUNDING.strip().startswith('Buys 2 or 5 bp away only') and all('median of the filled' in ''.join(L[i - 34:i]) and 'markout at the end' not in ''.join(L[i - 34:i]) for i, y in enumerate(L) if y == B.ROUNDING))
    check('the text says how often such intervals hold the truth', T.count('in simulations with windows this short these intervals covered 77% to 88%') == 1)
    c = {k: dict(v, passed_when_live=dict(v['passed_when_live'])) for k, v in cn.items()}; c['fit']['passed_when_live']['join'] = dict(share=0., by_bp=None); c['held']['passed_when_live']['join'] = dict(share=None, by_bp=None); t = again(c); check('a window without orders and one in which no order was passed read apart', '(none of the orders in fit; no order in held)' in t and 'no case in' not in t + T and f"({X.pct(cn['fit']['passed_when_live']['join']['share'])} of the orders in fit, by " in T)

def rounding():
    """the price step against whole numbers: how far the known rounding goes, and on which side"""
    n = np.arange(100_000, 1_300_000, 7, dtype=np.int64); q = n / 10.; g = 10_000; up = {}
    for o in (2, 5):
        b, a = Q.price(q, q, 1, o * 1e-4), Q.price(q, q, -1, o * 1e-4); down, high = n * (g - o) // g, -(-n * (g + o) // g); up[o] = int((b > down / 10.).sum()); check(f'{o} bp: a buy lies on its step or one rounding error above it, a sell never below its own, so only an ask exactly at the price of a buy counts too early', np.array_equal(np.rint(b * 10), down) and np.array_equal(np.rint(a * 10), high) and (b >= down / 10.).all() and (b <= np.nextafter(down / 10., np.inf)).all() and (a >= high / 10.).all() and 0 < up[o] < len(n), up)
    check('orders at the quote are the quote', np.array_equal(Q.price(q, q, 1, 0.), q) and np.array_equal(Q.price(q, q, -1, 0.), q))

def coverage():
    """90% intervals of a daily share in the held window, 161 days, when one day is much like the day before: too narrow, as the text says"""
    g = np.random.default_rng(5); lam = lambda v: 1 / (1 + np.exp(-v)); truth = 48 * lam(2 + .8 * np.random.default_rng(1).standard_normal(400_000)).mean(); hit = 0
    for i in range(200):
        v = np.zeros(261); e = g.standard_normal(261)
        for j in range(1, 261): v[j] = .8 * v[j - 1] + .6 * e[j]
        y = g.binomial(48, lam(2 + .8 * v[100:])).astype(float); w = np.asarray(X.draws(161, X.block_days(y, 5), [i, 2], 500), float); lo, hi = np.quantile(w @ y / w.sum(1), (.05, .95)); hit += lo <= truth <= hi
    check('the intervals cover less than 90%', .68 < hit / 200 < .87, hit / 200)

def loading():
    """the fields of the store arrive where the rules read them"""
    f = folder('store'); d0 = lib._day('2024-09-29'); Mi = VW.minutes('PW', VW.words(9), d0, lib._day('2025-12-20'), sigma=.03, start=6e4); fl = np.flatnonzero(Mi['flag'] == 0); Mi['flag'][fl[5000::97]] = 2; Mi['flag'][fl[5040::97]] = 3; q = VW.quotes(Mi, np.random.default_rng(1), stale=[(5000, 60)], drop_day=lib._day('2025-02-01')); VW.store(f, Mi, dict(cex_bid=q[0], cex_ask=q[1]), derive=False); st = lib.histstore_store(f) if hasattr(lib, 'histstore_store') else lib.snap('histstore').Store(os.path.join(f, 'btc.sqlite'))
    import b_tf0
    def quotes(a=None, b=None): g = lambda s: pd.DataFrame({'close': (x := st.alt(s, a, b))['c']}, index=pd.to_datetime(np.asarray(x['em'], np.int64) * 60, unit='s', utc=True)); return lib.quotes_frame(g('cex_bid'), g('cex_ask'))
    with mock.patch.object(lib, 'store', lambda *a, **k: st), mock.patch.object(lib, 'cex_quotes', quotes): D = Q.load(15)
    i = np.asarray(q[0]['em']) - Q.DAY0 * 1440; u = i < Q.DAYS * 1440; same = all(np.allclose(D[s + c][i[u]], np.round(x[c][u], 2), atol=.011) for s, x in (('b', q[0]), ('a', q[1])) for c in 'ohlc'); check('bid and ask: open, high, low, close', same and D['has'].sum() == u.sum() and not D['has'][(lib._day('2025-02-01') - Q.DAY0) * 1440 + 5]); j = np.asarray(Mi['em']) - Q.DAY0 * 1440; v = (j >= 0) & (j < Q.DAYS * 1440); check("Bitstamp's high, low and minutes with a trade", np.allclose(D['hi'][j[v]], Mi['h'][v], atol=.011) and np.allclose(D['lo'][j[v]], Mi['l'][v], atol=.011) and np.array_equal(D['tr'][j[v]], Mi['flag'][v] == 0)); check("a repaired or a live minute is no trade here, as in batch CM; V0.11's B5 took every minute that is not marked as empty", {0, 1, 2, 3} == set(np.unique(Mi['flag'][v])) and np.array_equal(D['tr11'][j[v]], Mi['flag'][v] != 1))
    a = 5000; check('a stretch of 60 minutes without a change is stale from its 15th minute on', D['on'][a - 1:a + 13].all() and not D['on'][a + 15:a + 59].any() and D['on'][a + 61:a + 200].all())

def wiring():
    A = [a for a in B.ARMS if a.kind == 'test']; v = [a for a in B.ARMS if a.kind == 'variant']; R._check_arms(B.BATCH, B.ARMS); check('5 counted keys of F-EXEC in block 11 and one more for all other readings', [a.config['minutes'] for a in A] == [5, 15, 60, 240, 1440] and all(a.family == 'F-EXEC' and a.block == '11' and a.name.startswith('DX-EX ') for a in B.ARMS) and [a.id for a in v] == [B.OTHER] and v[0].note.startswith('reading') and B.BATCH.planned == {'F-EXEC': 6})
    check('marked as a re-test of B5.3 and B5.4 that has seen its windows', all(a.retest_of == 'B5.3' and a.seen and 'B5.4' in a.note for a in A)); check('no S3, after TF0, HV and CM', not B.BATCH.s3 and B.BATCH.needs == ('TF0', 'HV', 'CM')); c = R.Ctx(B.BATCH, None, None, 1); check('the seed of 2.8', c.seed(X.ROW['DX-EX'], X.wtype(c)) == 20269226); c.gates = B.WORLDS['TF0-failed'].gates; check('without TF0 nothing runs', B.BATCH.blocked(c) == 'not run: data defect')
    h = folder('home'); code = R.main(B.BATCH, [], home=h); check('the real path is refused without a permission file', code == 2 and not os.path.exists(os.path.join(h, 'trials.jsonl'))); import bt; f = folder('needs'); bt.run_ok(B.BATCH, f); code, t = bt.run(B.BATCH, home=f); check('with a permission but without the batches before it the run is refused', code == 2 and 'TF0' in t, t.strip()[-160:])
    check('no raw call of a guarded function', not any(lib.audit_raw_calls(os.path.join(R.HERE, x), force=True) for x in ('b_dxex.py', 'b_dxex_core.py'))); check('a year that TF0 removed has no day left', X.days_left(types.SimpleNamespace(gates=X.gates(years_removed_intraday=[2025])))[Q.DAY0 - X.C.D0:Q.DAY1 - X.C.D0].sum() == 93)
    B._KEEP.clear(); c.gates = X.gates(); check('a test that forgets to bring its own minutes stops and reads none', all('real store' in (raises(RuntimeError, f, *x) or '') for f, x in ((lib.store, ()), (Q.load, (15,)), (B.frame, (c, '4h')))))
    check('words for times', [B.mins(x) for x in (None, math.inf, 1, 90, 240)] == ['never', 'never', '1 min', '90 min', '4.0 h'])


if __name__ == '__main__':
    GROUPS = (prices, rounding, coverage, fills, lookahead, by_hand, places, sums, scatters, v011, steps, loading, wiring); want = sys.argv[1:]
    for g in GROUPS:
        if not want or g.__name__ in want: group(g)
    end()
