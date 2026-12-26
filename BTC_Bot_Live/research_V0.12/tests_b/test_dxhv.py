"""Batch DX-HV on synthetic data: the ladder against batch HV's, the orders behind the fills against a ladder written here from section 7's text, the clocks and their cuts, Kaplan-Meier, the fills
per day, what the fills were worth, the wiring."""
import sys; sys.dont_write_bytecode = True
import math, os, types
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bt import R, lib, check, group, end, raises, folder
import numpy as np, pandas as pd
import lib_engine as E, b_hv_core as C, b_dxhv as B, b_dxhv_core as H, b_dxmd_core as M, b_dx_core as X
import v12_worlds as VW

def real(*a, **k): raise RuntimeError('a test does not open the real store')
lib.store = C.engine_input = real                                  # every group brings its own bars; a forgotten one stops here and reads no market series
TR = lib.temp_register(); REG = TR.__enter__(); KEY = REG.register('F-SLEEVE', 'test_dxhv', dict(a=1), ('x',), [B.__file__], prereg=lib.prereg_id('HV1'), seen=False); D0 = lib._day('2017-09-01')

def frame(b5): day, days = E.engine_days(b5.index); c = b5.close.groupby(day).last(); c.index = days; return dict(b5=b5, day=day, idx=days, d=pd.DataFrame(dict(close=c)))
def path(days, seed=1, sigma=.04, d0=D0, notrade=.01):
    Mi = VW.minutes('PW', VW.words(seed), d0, d0 + days, sigma=sigma, notrade=notrade); em = pd.to_datetime(Mi['em'].astype('int64') * 60, unit='s', utc=True); return frame(E.W7.V.M.bars(pd.DataFrame(dict(open=Mi['o'], high=Mi['h'], low=Mi['l'], close=Mi['c'], volume=Mi['vs'] / 1e8), index=em), '5min').iloc[1:])
def bars(I, choices=None, meta=None, half=None):
    vol = np.log(I['d'].close).diff().rolling(30, min_periods=30).std().to_numpy(); n = len(vol); m = len(I['b5'])
    with mock.patch.object(C, 'half_spread', lambda idx: (np.full(len(idx), C.HALF) if half is None else half, np.zeros(len(idx), bool))): return C.Bars(I, dict(vol=vol, meta=np.ones(n, bool) if meta is None else meta, choices=choices or {x: [(2017, 1., 2., 1.)] for x in (0., C.FEE25)}))
def thin(I, seed=6, scale=.012): g = np.random.default_rng(seed); v = I['b5'].volume; return dict(I, b5=I['b5'].assign(volume=np.where(v > 0, g.uniform(0, 1, len(v)) ** 3 * scale, 0.)))
I = path(500); BB = bars(I)

def slow(b, cash, k=1., m=2., widen=1., fee=2e-4, floor=.003, n=None, share=None):
    """section 7's ladder from its text, with a list of what it has resting: (orders, waits, buys)"""
    O, Hi, L, C_, V = (b.b5[c].tolist() for c in ('open', 'high', 'low', 'close', 'volume')); vol = b.vol.tolist(); meta = b.meta.tolist(); lots = []; top = C_[0]; order = None; wait = None; A, W, buys = [], [], []; T_ = len(C_); mini = lambda p: max(10., .00026 * p)
    for t in range(T_):
        sold = False
        for x in list(lots):
            if V[t] > 0 and Hi[t] > x['tp'] * 1.0005:
                q = min(x['q'], .1 * V[t]); cash += q * x['tp'] * (1 - fee); x['q'] -= q
                if x['q'] <= 1e-12: lots.remove(x); sold = True
        if not lots: top = max(top, C_[t])
        if sold and wait: W.append((wait[0], wait[1], t, 4)); wait = None                         # sold
        if order and V[t] > 0 and len(lots) < order['N'] and cash > 1e-9 and (order['how'] == 2 or L[t] < order['level'] * .9995):
            px = O[t] * (1 + b.half[t]) if order['how'] == 2 else order['level']; want = min(order['usd'], cash); most = .1 * V[t] * px
            if want >= mini(px) and most >= .2 * want:
                usd = min(want, most); cash -= usd; A.append((order['at'], order['level'], order['how'], order['had'], t, 1)); W += [(wait[0], wait[1], t, 1)] if wait else []; wait = None; lots.append(dict(q=usd / (px * (1 + fee)), entry=px, tp=order['level'] * (1 + max(m * vol[t], floor)))); buys.append(t); order = None
        if t + 1 == T_: break
        value = cash + sum(x['q'] for x in lots) * C_[t]; N = min(20, int(value / (mini(C_[t]) * 1.02))) if n is None else n; v = vol[t + 1]; s = 1. if share is None else share[t + 1]; new = None
        if v == v and len(lots) < N and cash > 1e-9 and meta[t + 1] and s > 0:
            level = (lots[-1]['entry'] if lots else top) * (1 - min(.6, max(k * v, .01) * widen ** len(lots))); full = min(cash, value / N, value - sum(x['q'] for x in lots) * C_[t]); usd = full * s
            if s < 1 and usd < mini(C_[t]) * 1.02: usd = min(full, mini(C_[t]) * 1.02)
            if usd >= mini(level):
                if order and order['how'] == 1 and abs(order['level'] / level - 1) <= .005: new = dict(order, usd=usd, N=N)
                else: new = dict(level=level, usd=usd, N=N, how=2 if level >= C_[t] * (1 + b.half[t]) else 1, at=t, had=len(lots))
        if order and (new is None or new['at'] == t): A.append((order['at'], order['level'], order['how'], order['had'], t, 2 if new else 3))
        if new and not wait: wait = (t, len(lots))
        if new is None and wait: W.append((wait[0], wait[1], t, 3)); wait = None                       # withdrawn
        order = new
    if order: A.append((order['at'], order['level'], order['how'], order['had'], T_ - 1, 0))
    if wait: W.append((wait[0], wait[1], T_ - 1, 0))
    return A, W, buys

def same_ladder():
    s = BB.of_day(pd.Series(np.where(np.arange(len(BB.days)) % 90 < 30, 0., 1.), index=BB.days)); ok = []
    for a in (dict(), dict(size=85.), dict(size=250., fee=C.FEE25), dict(fixed=True), dict(fill='p10'), dict(share=s)): x, y = H.ladder(BB, KEY, **a)[0], C.ladder(BB, KEY, **a); ok.append(x['events'].equals(y['events']) and x['daily'].equals(y['daily']) and len(x['events']) > 20)
    check("the ladder is batch HV's, fill for fill: accounts, fee, fixed k m widen, trade-through, gate", all(ok), ok)
    r = H.ladder(BB, KEY, n=20, budget=1000.)[0]; q = E.harvest_port(BB.b5, BB.vol, gate5=BB.meta, budget=1000., fee_m=C.COST, half5=BB.half, eps=.0005, floor=.003, nrule=0, Nfix=20, start='2014-01-01', key=KEY, k5=BB.k[0.][0], m5=BB.k[0.][1], w5=BB.k[0.][2]); check('and with a fixed number of lots the port with that rule', r['events'].equals(q['events']) and set(r['daily'].N.dropna()) == {20.}); check('a start in 2018 begins empty there', H.ladder(BB, KEY, start='2018-01-01')[0]['events'].t.min() > pd.Timestamp('2018-01-01', tz='UTC'))

def orders():
    cases = [('open gate', BB, 500., {}, {}), ('thin volume', bars(thin(I)), 500., {}, {}), ('other k, m, widen, a meta gate that closes', bars(I, choices={0.: [(2017, 1.5, 1., 1.3)], C.FEE25: []}, meta=np.arange(len(I['idx'])) % 40 > 9), 500., {}, dict(k=1.5, m=1., widen=1.3)), ('3 lots', BB, 150., dict(n=3), dict(n=3)), ('an account of 85 USD', BB, 42.5, {}, {})]
    sh = BB.of_day(pd.Series(np.where(np.arange(len(BB.days)) % 60 < 15, 0., np.where(np.arange(len(BB.days)) % 60 < 25, .25, 1.)), index=BB.days)); cases.append(('gate closed, a quarter lot, open', BB, 500., dict(share=sh), dict(share=sh.tolist()))); seen = np.zeros(4, int); took = 0; ends = np.zeros(5, int); nxt = []
    for name, b, cash, a, h in cases:
        r, _ = H.ladder(b, KEY, budget=cash, **a); A, W, no = H.order_log(b, r, cash, n=a.get('n'), share=a.get('share')); x, y, buys = slow(b, cash, **h); same = len(A) == len(x) and all(np.allclose(A[c].to_numpy(float), [z[i] for z in x], rtol=1e-12) for i, c in enumerate(A.columns)); w = len(W) == len(y) and (len(y) == 0 or np.array_equal(W.to_numpy(np.int64), np.array(y))); seen += np.bincount(A.cause, minlength=4); took += int((A.how == 2).sum()); ends += np.bincount(W.cause, minlength=5)
        end_, got, one = H.next_buy(r, W.placed); hand = [next((q for q in buys if q > z[0]), None) for z in y]; nxt.append(got.tolist() == [q is not None for q in hand] and end_.tolist() == [len(b.b5) - 1 if q is None else q for q in hand] and (end_[W.cause == H.FILLED] == W.ended[W.cause == H.FILLED]).all() and (W.cause != H.FILLED).any() and (end_ >= W.ended).all() and one.tolist() == [q_ == 0 or hand[q_] != hand[q_ - 1] for q_ in range(len(hand))])
        check(f'{name}: orders and waits equal a ladder written from the text', same and w and len(buys) == int((A.cause == H.FILLED).sum()) == int(r['daily'].buys.sum()) and len(buys) > 3, (len(A), len(x), len(W), len(y), no))
    check('orders were filled, moved, withdrawn, cut off, and taken at the market', (seen > 0).all() and took > 0, (seen.tolist(), took))
    check('a wait ends with a purchase, with a sale before it, because no order may rest, or with the data: each is told apart, none is called moved', ends[H.OPEN_] > 0 and ends[H.FILLED] > 0 and ends[H.GONE] > 0 and ends[H.SOLD] > 0 and ends[H.MOVED] == 0, ends.tolist())
    check('the next purchase after each of these starts, whatever was sold or withdrawn in between, is the next buy of the ladder written from the text', all(nxt), nxt)
    r, _ = H.ladder(BB, KEY); ev = r['events']; i = ev.index[ev.side > 0][3]; msg = 'do not explain its fills'
    for name, e2 in (('a fill at another level', ev.assign(level=np.where(ev.index == i, ev.level * 1.001, ev.level))), ('a fill that is missing', ev.drop(index=i)), ('a fill in another bar', ev.assign(bar=np.where(ev.index == i, ev.bar + 1, ev.bar)))): check(f'{name} stops the run', msg in (raises(RuntimeError, H.order_log, BB, dict(r, events=e2), 500.) or ''))
    A, W, _ = H.order_log(BB, r, 500.); cut = frame(I['b5'][I['b5'].index <= I['idx'][300]]); b2 = bars(cut); A2, W2, _ = H.order_log(b2, H.ladder(b2, KEY)[0], 500.); z = len(cut['b5']) - 1; check('no order changes when the days after it are taken away', A[A.ended < z].equals(A2[A2.ended < z]) and len(A2) > 20)

def clocks():
    em = np.asarray(lib.epoch_min(BB.idx)); at = lambda s: int(np.searchsorted(em, lib._day(s) * 1440)); a, z = pd.Timestamp('2018-01-01', tz='UTC'), pd.Timestamp('2018-03-31', tz='UTC'); s = np.array([at('2017-12-31') + 5, at('2018-01-01'), at('2018-01-01') + 1, at('2018-03-31') + 200, at('2018-03-31') + 200, at('2018-04-01') - 1, at('2018-04-01')]); e = s + np.array([1, 3, 12, 10, 300, 9, 5]); k, d, v, day, left = H.spans(BB, s, e, np.ones(7, bool), (a, z))
    check('what starts in the window counts; the close at midnight belongs to the day it opens', k.tolist() == [False, True, True, True, True, True, False] and day.tolist() == [0, 0, 89, 89, 89]); check('minutes from close to close; what goes on after the window is cut off at its end', d.tolist() == [15, 60, 50, 440, 5] and v.tolist() == [True, True, True, False, False] and left.tolist() == [129600, 129595, 440, 440, 5], (d, v, left))
    w = (pd.Timestamp('2018-01-01', tz='UTC'), pd.Timestamp('2021-12-31', tz='UTC')); f = lambda *x: H.cut_at(np.array([lib._day(y) for y in x]), (2020,), lib._day('2022-01-01')).tolist(); check('a year that TF0 removed cuts what runs into it', f('2018-05-01', '2019-12-31', '2021-01-01') == [lib._day('2020-01-01')] * 2 + [lib._day('2022-01-01')] and H.cut_at(np.array([1]), (2020,), 5).tolist() == [5])
    k = H.spans(BB, s, e, np.ones(7, bool), w, (2018,))[0]; check('and nothing starts in it', not k.any()); r, _ = H.ladder(BB, KEY, n=4, budget=200.); L = r['lots']; hand = [int(((L.bar0 < x) & (~L.closed | (L.bar1 > x))).sum()) for x in L.bar0]; check('the lots open when each was bought', B.rung(L).tolist() == hand and max(hand) == 3)

def next_purchase():
    """five purchases and three sales written by hand: what the two clocks say"""
    ev = pd.DataFrame(dict(bar=[10, 20, 25, 40, 41, 60, 70, 90], side=[1, 1, -1, 1, -1, -1, 1, 1])); r = dict(events=ev, e=100); s = [5, 10, 20, 25, 40, 41, 60, 69, 70, 90, 95]; e, got, one = H.next_buy(r, s)
    check('by hand: strictly after the start, over the sales; nothing after the last one', e.tolist() == [10, 20, 40, 40, 70, 70, 70, 70, 90, 99, 99] and got.tolist() == [True] * 9 + [False] * 2); check('one start per purchase: the first that waits for it', np.array(s)[one].tolist() == [5, 10, 20, 40, 70, 90]); e, got, _ = H.next_buy(dict(events=ev[ev.side < 0], e=100), [3]); check('a ladder that never buys', e.tolist() == [99] and got.tolist() == [False])

def survival():
    g = np.random.default_rng(3); n = 400; d = g.integers(1, 60, n) * 5; v = g.random(n) < .6; day = g.integers(0, 90, n); wt = X.draws(90, 10., [4], 300); t = H.times(d, v, day, wt); LM = 300; cu, de = M.km(d, v, day, 0, 90, LM, wt)
    check("the curve equals batch DX-MD's", all(abs(t[f'by_{p}'] - cu[p - 1]) < 1e-9 for p in (5, 60, 240)) and all(t[f'q{int(100 * q)}_min'] == int(M.when(cu, q)) for q in (.25, .5)) and all(abs(t['by_60' + s] - np.quantile(de[:, 59], q, method='nearest')) < 1e-6 for s, q in (('_low', .05), ('_high', .95))))
    f = lambda d, v, w=None: H._km(np.array(d), np.array(v, float), np.ones(len(d)) if w is None else np.array(w, float), np.array([1, 2, 3, 5, 9]), np.array([.25, .5, .9])); P, Q = f([1, 2, 2, 3, 5], [1, 1, 0, 0, 1]); check('by hand: 1/5, then 1/4 of the rest, then everything', np.allclose(P, [.2, .4, .4, 1., 1.]) and Q.tolist() == [2, 5, 5], (P, Q)); P, Q = f([1, 3], [1, 0]); check('after the longest time watched the curve is unknown, not flat; a quantile that is not reached is no number', np.allclose(P[:3], .5) and np.isnan(P[3:]).all() and Q.tolist() == [1, 1, np.inf]); check('a day drawn twice counts twice', np.allclose(f([1, 2, 5], [1, 1, 1], [2, 1, 1])[0][:2], [.5, .75])); check('nothing at all', H.times(np.zeros(0), np.zeros(0, bool), np.zeros(0, int), wt) == dict(n=0, events=0))

def fills():
    r, b = H.ladder(BB, KEY, n=5, budget=250.); T = C.table(BB, r, b); wt = X.draws(len(T), 10., [1], 400); q = B.rates(T, wt, 5); L, ev = r['lots'], r['events']; day = pd.DatetimeIndex(L.day0); d1 = pd.DatetimeIndex(L.day1[L.closed]); n = (day >= T.index[0]).sum() + (d1 >= T.index[0]).sum()
    check('a fill is a buy or a lot sold: the count equals the list of lots', q['fills'] == n and abs(q['fills_a_day'] - n / len(T)) < 1e-7 and q['fills_a_day_low'] <= q['fills_a_day'] <= q['fills_a_day_high'] and abs(q['fills_in_730_days'] - 730 * n / len(T)) < 1e-3); days = set(day[day >= T.index[0]]) | set(d1[d1 >= T.index[0]]); check('days with at least one fill, days with all lots bought', q['days_with_a_fill'] == len(days) and abs(q['share_of_days_with_all_lots_bought'] - (T.open >= 5).mean()) < 1e-12 and 0 < q['share_of_days_with_all_lots_bought'] < 1)
    k = [int(H.with_lots(BB, KEY, n)[0]['daily'][['buys', 'sells']].sum().sum()) for n in (1, 3, 20)]; check('more lots, more fills', k[0] < k[1] < k[2], k); J = dict(I, b5=I['b5'].assign(**{c: I['b5'][c] * 30 for c in ('open', 'high', 'low', 'close')}), d=I['d'] * 30); big = bars(J); r2, b2 = H.with_lots(big, KEY, 2); D = r2['daily']; check('the money is doubled until the lots of the exchange minimum fit at every close', b2 > 100 and math.log2(b2 / 100) % 1 == 0 and (D.value / 2 >= .00026 * big.close.reindex(D.index) * 1.02).all() and H.with_lots(BB, KEY, 2)[1] == 100.); D = H.ladder(big, KEY, n=2, budget=b2 / 2)[0]['daily']; check('and not further than that', not (D.value / 2 >= .00026 * big.close.reindex(D.index) * 1.02).all())
    f = B.floors(BB, H.ladder(BB, KEY)[0], ()); x = [y for y in f if y['window'] == 'S1i']; vol = BB.hi['vol']; ix = pd.DatetimeIndex(BB.days); use = np.flatnonzero((ix >= C.A)); w = np.mean([2 * vol[i - 1] <= .003 for i in use]); check('a floor binds where m times the volatility of the close before is not above it', x[0]['share_of_days'] == w and x[0]['share_of_days'] <= x[1]['share_of_days'] <= x[2]['share_of_days'])

def value():
    for name, b, a in (('open ladder', BB, dict(n=20, budget=1000.)), ('thin volume', bars(thin(I)), {})):
        r, bud = H.ladder(b, KEY, **a); T = C.table(b, r, bud); V = H.worth(b, r, bud, {'own': C.COST, '25': C.COST + C.FEE25}); check(f"{name}: at the ladder's own cost the fills' worth is the day's return less that of its coins", np.allclose(V.own, T.x, atol=1e-10) and (T.x != 0).sum() > 50)
    ev, D = r['events'], r['daily']; d = ev.day.iloc[10]; c = b.close[d]; e = ev[ev.day == d]; v0 = D.value.shift(1)[d]; f = C.COST + .0025; hand = sum(x.q * (c - x.px * (1 + f)) if x.side > 0 else x.q * (x.px * (1 - f) - c) for x in e.itertuples()) / v0; check('one day by hand at the 0.25% fee', abs(V['25'][d] - hand) < 1e-12 and (V['25'] <= V.own + 1e-15).all())

def steps():
    """the steps on one path that ends in 2019 (S2 is empty) and the text"""
    ctx = R.Ctx(B.BATCH, 'PW-small', None, 1); ctx.gates = X.gates(years_removed_intraday=[2019]); ctx.keys = {'DX-HV': KEY, B.OTHER: KEY}; g = pd.Series(np.where(np.arange(len(I['idx'])) % 90 < 30, 0., 1.), index=I['idx']); BB = bars(I, choices={0.: [(2017, 1.2, 1.5, 1.)], C.FEE25: [(2017, 1., 2.5, 1.1)]}); q0, b0, _ = C.reference(BB, KEY); ctx.r = dict(inputs=dict(gated=g, ref=dict(lots=1, **B.thin(BB, q0, b0, 20, B.C_REF, fee=C.FEE25)), bars=len(I['b5']), hi=BB.hi))
    with mock.patch.object(B, 'HELD0', '2018-07-01'), mock.patch.object(B, 'bars', lambda c, h: BB), mock.patch.object(B, 'weights', lambda c, w, n, bl: X.draws(n, bl, [1, n], 250)): ctx.r['main'] = m = B.main(ctx); ctx.r['by_lots'] = n = B.by_lots(ctx); ctx.r['settings'] = s = B.settings(ctx); res = B.finish(ctx, ctx.r); none = B.finish(ctx, dict(ctx.r, main=dict(m, late=dict(days=0, fills=0))))
    r, b = H.ladder(BB, KEY); D = r['daily']['2018-01-01':'2018-12-31']; L = r['lots']; q = {x['window']: x for x in m['rates']}; check('the window without the removed year, against the port', q['S1i']['days'] == 365 == len(D) and q['S1i']['buys'] == D.buys.sum() and q['S1i']['lots_sold'] == D.sells.sum() and q['S2']['days'] == 0 and q['S1i+S2']['fills'] == q['S1i']['fills'] and [y['year'] for y in m['years']] == [2018] and m['years'][0]['fills'] == q['S1i']['fills'])
    c = {(x['window'], x['time'], x['lot']): x for x in m['clocks']}; t0 = lib.epoch_min(pd.DatetimeIndex(L.t0)); a, z = lib._day('2018-01-01') * 1440, lib._day('2019-01-01') * 1440; k = (t0 >= a) & (t0 < z); t1 = np.where(L.closed, lib.epoch_min(pd.DatetimeIndex(L.t1.where(L.closed, L.t0))), 10 ** 12); w = c['S1i', 'holding', 'all']; j = k & (t0 + 10080 <= z)
    check('lots held: how many, how many reached the target before the removed year, the share within a week among those that could be watched so long', w['n'] == k.sum() and w['events'] == (k & (t1 <= z)).sum() and w['n_1w'] == j.sum() and abs(w['within_1w'] - (t1 - t0 <= 10080)[j].mean()) < 1e-7); check('the lots by rung are all lots; the units are the same time', sum(c['S1i', 'holding', x]['n'] for x, *_ in B.GROUPS[1:]) == w['n'] and abs(w['q50_in_1d'] * 24 - w['q50_in_1h']) < 1e-9 and w['q50_in_1h'] == w['q50_min'] / 60)
    o = c['S1i', 'order', 'all']; A = H.order_log(BB, r, b)[0]; e = np.asarray(lib.epoch_min(BB.idx)); u = ((A.how == 1) & (e[A.placed] >= a) & (e[A.placed] < z)).to_numpy(); check('orders at one price: placed, filled, moved, withdrawn', o['n'] == u.sum() and o['events'] == (u & (A.cause == H.FILLED) & (e[A.ended] <= z)).sum() and o['moved'] == (u & (A.cause == H.MOVED) & (e[A.ended] <= z)).sum())
    said(BB, ctx, m, n, c, res)
    N = {(x['lots'], x['r3_gate'], x['window']): x for x in n['rows']}; f = [N[i, False, 'S1i']['fills'] for i in B.NS]; r20 = H.ladder(BB, KEY, n=20, budget=1000.)[0]['daily']['2018-01-01':'2018-12-31']; check('20 lot counts, with and without the gate; the row of 20 against the port; a closed gate buys less', len(n['rows']) == 120 and f[-1] == (r20.buys + r20.sells).sum() and f[0] < f[4] < f[-1] and N[20, True, 'S1i']['buys'] < N[20, False, 'S1i']['buys'])
    p = {x['window']: x for x in n['plan']}; check('the plan of the next programme: the same fills and days, less at the higher fee', p['S1i']['fills'] == f[-1] and p['S1i']['days_with_a_fill'] == ((r20.buys + r20.sells) > 0).sum() and p['S1i']['days'] == 365 and p['S1i']['worth_points_a_year_at_0_25_fee'] < p['S1i']['worth_points_a_year_at_0_fee'] and p['S2']['days'] == 0)
    x = {(y['setting'], y['window']): y for y in s}; check('the settings: the registered row is the registered ladder; the others are other ladders', x['registered', 'S1i']['fills'] == q['S1i']['fills'] and x['registered', 'S1i']['holding_median_min'] == w['q50_min'] and len({(x[y, 'S1i']['fills_a_day'], x[y, 'S1i']['holding_median_min'], x[y, 'S1i']['order_n']) for y in B.SETTINGS}) == len(B.SETTINGS) and len(s) == 3 * len(B.SETTINGS), [(y, x[y, 'S1i']['fills'], x[y, 'S1i']['holding_median_min'], x[y, 'S1i']['order_n']) for y in B.SETTINGS])
    T = res.files['DX-HV_RESULTS.txt']; J = res.files['DX-HV.json']; check('files: at most 5,000 rows; the text opens with what it is and that it decides nothing; what TWF reads stands in the JSON file by lot count', all(len(v) <= 5000 for k_, v in res.files.items() if k_.endswith('.csv')) and 'decides nothing' in T.split('\n')[0] and not any(q_ in T for q_ in ('nan', 'None', 'inf ')) and list(J['fills_a_day_by_lots']) == [str(i) for i in B.NS] and J['fills_a_day_by_lots']['20']['S1i'][0] == N[20, False, 'S1i']['fills_a_day'] and J['fills_a_day_by_lots']['20']['S2'] is None and 'how long the owner waits' in T and 'An account of 85 USD' in T and set(res.outcomes) == {a_.id for a_ in B.ARMS}, [q_ for q_ in ('nan', 'None', 'inf ') if q_ in T])
    y, g_, v = J['from_2025_07_01'], ctx.gates['TF0']['fill_ratio_held_out']['ratio'], r20[r20.index >= '2018-07-01']; v = (v.buys + v.sells).sum() / len(v); check("the sensitivity from the held-out date on: the port's fills a day, divided by the ratio; without a day it is left out", g_ > 1 and abs(y['20 lots']['fills_a_day'] - v) < 1e-9 and abs(y['20 lots']['divided_by_the_ratio'] - v / g_) < 1e-9 and list(y) == ['the 1,000 USD account', '1 lot', '4 lots', '20 lots'] and y['the 1,000 USD account']['fills'] == (D[D.index >= '2018-07-01'].buys + D[D.index >= '2018-07-01'].sells).sum() and 'divided by it' in T and none.files['DX-HV.json']['from_2025_07_01'] == {} and 'Sensitivity (TF0.4)' not in none.files['DX-HV_RESULTS.txt'])

def said(BB, ctx, m, n, c, res):
    """how long the owner waits, how the waits end, and the money of the ladders: the numbers against a count by hand, and what the text says of them"""
    r, b = H.ladder(BB, KEY); W = H.order_log(BB, r, b)[1]; em = np.asarray(lib.epoch_min(BB.idx)); a, z = lib._day('2018-01-01') * 1440, lib._day('2019-01-01') * 1440; T = res.files['DX-HV_RESULTS.txt']; L = T.split('\n'); nl, nx, n1, od = (c['S1i', q, 'all'] for q in ('next lot', 'next purchase', 'once', 'order'))
    buys = em[np.sort(r['events'].bar[r['events'].side > 0].to_numpy())]; s, e = em[W.placed], em[W.ended]; k = (s >= a) & (s < z); by = [int((k & (W.cause == q) & (e <= z)).sum()) for q in (H.FILLED, H.SOLD, H.GONE)]; w = np.array([min([q for q in buys if q > x], default=10 ** 12) for x in s[k]]); d = np.sort(np.minimum(w, z) - s[k]); q50 = d[math.ceil(len(d) / 2) - 1]
    check('how the waits for the next lot end, counted by hand; with those cut by the end of the window they are all waits', (nl['n'], nl['events'], nl['cut_by_a_sale'], nl['withdrawn'], nl['cut_by_the_end_of_the_window']) == (k.sum(), *by, k.sum() - sum(by)) and min(by[:2]) > 5 and nl['moved'] is None, (int(k.sum()), by))
    check('the next purchase: the same starts, cut by the end of the window alone; its median is that of the plain waiting times and shorter than the one that takes a sale for a matter of chance', nx['n'] == nl['n'] and nx['events'] == (w <= z).sum() > nl['events'] and nx['events'] + nx['cut_by_the_end_of_the_window'] == nx['n'] and nx['moved'] is nx['withdrawn'] is nx['cut_by_a_sale'] is None and abs(nx['q50_min'] - q50) < 1e-6 and nx['q50_min'] < nl['q50_min'], (nx['q50_min'], nl['q50_min']))
    f1 = np.r_[True, np.diff(w) != 0]; d1 = np.sort((np.minimum(w, z) - s[k])[f1]); check('the same wait counted once per purchase: every purchase of the window once, by hand; it stands under the extra key', n1['n'] == f1.sum() < nx['n'] and n1['events'] == len(set(w[w <= z])) and abs(n1['q50_min'] - d1[math.ceil(len(d1) / 2) - 1]) < 1e-6 and n1['q50_min'] != nx['q50_min'] and (n1['arm'], nx['arm']) == (B.OTHER, 'DX-HV'), (n1['n'], n1['q50_min']))
    check('orders at one price: every end is counted', od['n'] == od['events'] + od['moved'] + od['withdrawn'] + od['cut_by_the_end_of_the_window'] and od['cut_by_a_sale'] is None and all(x['n'] == x['events'] + sum(x[q] or 0 for q in ('moved', 'cut_by_a_sale', 'withdrawn')) + x['cut_by_the_end_of_the_window'] for x in m['clocks']))
    h = next(x for x in L if x.startswith('S1i: ')); check("the first lines answer how long the owner waits, with the clock 'next lot' and its counts beside it", L.index(h) < 6 and f"the next purchase comes within {B.span(nx['q50_min'])} in half of the cases, whatever is sold in between; counted once per purchase, within {B.span(n1['q50_min'])} (the clock 'next lot' reads {B.span(nl['q50_min'])}; of its {nl['n']} waits {by[0]} ended with a purchase, {by[1]} with a sale before it, {by[2]} because no order may rest, and {nl['cut_by_the_end_of_the_window']} went on past the window's end)" in h, h)
    t2 = {x['id']: x['what'] + ' ' + x['why'] for x in res.deviations}['D-V12-DX-HV-2']; check('text and deviation: both clocks are cut by something that has to do with the price, and a sale cuts the second one', 'It is cut off when a lot is sold first' in T and 'The cuts of the first two clocks are not a matter of chance' in T and 'one fill moves a curve to 100%' in T and 'the time before it, in which all lots are bought or no order may rest, is in no clock' in T and 'a lot is sold because the price rose' in T and 'cut off when a lot is sold first or no order may rest' in t2 and 'to the next purchase, whatever is sold or withdrawn in between' in t2 and 'Neither cut is a random one' in t2 and 'every sale and every stretch without an order' in t2)
    R_ = [x for x in n['rows'] if x['window'] == 'S1i']; r5, b5 = H.with_lots(BB, KEY, 5); x5 = next(x for x in R_ if x['lots'] == 5 and not x['r3_gate']); check('each ladder with its money and with what thin bars did to it over the whole run', (x5['budget_usd'], x5['budget_doubled'], x5['fills_cut_since_2014'], x5['refusals_since_2014']) == (b5, 0, int(r5['daily'].capped.sum()), H.order_log(BB, r5, b5, n=5)[2]))
    ref = ctx.r['inputs']['ref']; one = B.money(n['rows'], ref); late = 'The money was chosen with the prices of the whole period'; check('the text gives the money and the fills cut, and speaks of later prices only when a fill was cut or refused', all(x in L for x in one) and all(f"{w_}: {next(x for x in R_ if x['lots'] == 20 and x['r3_gate'] == g_)['budget_usd']:,.0f} USD at 20 lots" in one[0] for w_, g_ in (('Open ladder (the last three columns)', False), ('With the R3 gate', True))) and f"Reference ladder of that gate: {ref['budget_usd']:,.0f} USD" in one[0] and (late in T) == (sum(x['fills_cut_since_2014'] + x['refusals_since_2014'] for x in R_) + ref['fills_cut_since_2014'] + ref['refusals_since_2014'] > 0), one)
    z0 = lambda x, **k_: dict(x, fills_cut_since_2014=0, refusals_since_2014=0, **k_); none = [z0(x) for x in n['rows']]; more = [dict(x, budget_usd=x['budget_usd'] * 4, budget_doubled=2) if x['lots'] > 18 and x['r3_gate'] else x for x in none]; check('no cut, no sentence; a cut in the reference ladder alone is enough; doubled money is named with its gate and its N', late not in ''.join(B.money(none, z0(ref))) and late not in ''.join(B.money(more, z0(ref))) and late in ''.join(B.money(none, dict(z0(ref), fills_cut_since_2014=1))) and 'Open ladder (the last three columns): 1,000 USD at 20 lots, never doubled. With the R3 gate: 4,000 USD at 20 lots, doubled for N = 19, 20. Reference' in B.money(more, ref)[0] and B.money(none, ref)[0].count('never doubled') == 3)
    check('the text says how often such intervals hold the truth', T.count('these intervals covered 77% to 88%') == 1 and '70% to 89% for the fills a day and 60% to 82% for the lots open' in T)

def budget():
    """what a later price can do to earlier fills through the money: nothing without a thin bar, something with one"""
    out = []
    for b in (BB, bars(thin(I))):
        x, y = (H.ladder(b, KEY, n=5, budget=q)[0]['events'] for q in (250., 2000.)); t = B.thin(b, H.ladder(b, KEY, n=5, budget=2000.)[0], 2000., 5, 250.); out.append((t['fills_cut_since_2014'], t['refusals_since_2014'], t['budget_doubled'], len(x) == len(y) and x.bar.equals(y.bar) and np.allclose(x.px, y.px)))
    check('more money leaves every fill where it was as long as no bar is too thin, and only then', out[0][:3] == (0, 0, 3) and out[0][3] and sum(out[1][:2]) > 0 and not out[1][3], out)

def cuts():
    """bars thin enough to cut a fill and not only to refuse it"""
    b = bars(thin(I, scale=.4)); r, q = H.ladder(b, KEY, n=5, budget=2000.); t = B.thin(b, r, q, 5, 250.); D = r['daily']; ev = r['events']; vol = b.b5.volume.to_numpy()[ev.bar.to_numpy(np.int64)]; full = np.isclose(ev.q, .1 * vol, rtol=1e-3).sum(); check('fills cut to 10% of the volume of their bar are counted as the port counts them', t['fills_cut_since_2014'] == int(D.capped.sum()) > 5 and 5 < full <= t['fills_cut_since_2014'] + 5 and t['refusals_since_2014'] == H.order_log(b, r, q, n=5)[2] and t['budget_usd'] == 2000., (t, int(full)))

def wiring():
    A = B.ARMS; R._check_arms(B.BATCH, A); check('1 counted key of block 11 in the descriptive family and one more for all other readings', [(a.id, a.kind, a.family, a.block) for a in A] == [('DX-HV', 'test', 'descriptive', '11'), (B.OTHER, 'variant', 'descriptive', '11')] and A[0].name.startswith('DX-HV') and A[1].note.startswith('reading') and B.BATCH.planned == {'descriptive': 2}); check('no S3, after TF0, HV and CM', not B.BATCH.s3 and B.BATCH.needs == ('TF0', 'HV', 'CM') and max(z for _, z in B.WIN.values()) == pd.Timestamp('2025-12-08', tz='UTC'))
    c = R.Ctx(B.BATCH, None, None, 1); check('the seed of 2.8', c.seed(X.ROW['DX-HV'], X.wtype(c)) == 20269227); c.gates = B.WORLDS['TF0-failed'].gates; check('without TF0 nothing runs', B.BATCH.blocked(c) == 'not run: data defect')
    h = folder('home'); code = R.main(B.BATCH, [], home=h); check('the real path is refused without a permission file', code == 2 and not os.path.exists(os.path.join(h, 'trials.jsonl'))); import bt; f = folder('needs'); bt.run_ok(B.BATCH, f); code, t = bt.run(B.BATCH, home=f); check('with a permission but without the batches before it the run is refused', code == 2 and 'TF0' in t, t.strip()[-160:])
    check('no raw call of a guarded function', not any(lib.audit_raw_calls(os.path.join(R.HERE, x), force=True) for x in ('b_dxhv.py', 'b_dxhv_core.py'))); check('words for times', [B.span(x) for x in (None, math.nan, math.inf, 45., 600., 14400.)] == ['undefined', 'undefined', 'not reached', '45 min', '10.0 h', '10.0 d'])
    B._KEEP.clear(); check('a test that forgets to bring its own bars stops and reads none', all('real store' in (raises(RuntimeError, f, *x) or '') for f, x in ((lib.store, ()), (B.bars, (c, None)))))
    c.gates = X.gates(); late = dict(I, idx=pd.date_range('2025-12-01', periods=9, tz='UTC'))
    with mock.patch.object(C, 'engine_input', lambda: late), mock.patch.object(C, 'bars_differ', lambda b: (0, 1)): check('bars that hold a day of S3 stop the run before anything is computed', 'S3' in (raises(RuntimeError, B.inputs, c) or ''))
    with mock.patch.object(C, 'engine_input', lambda: I), mock.patch.object(C, 'bars_differ', lambda b: (2, 9)): check('so do bars that are not those of the store', '2 of 9' in (raises(RuntimeError, B.inputs, c) or ''))


if __name__ == '__main__':
    GROUPS = (same_ladder, orders, clocks, next_purchase, survival, fills, budget, cuts, value, steps, wiring); want = sys.argv[1:]
    for g in GROUPS:
        if not want or g.__name__ in want: group(g)
    TR.__exit__(None, None, None); end()
