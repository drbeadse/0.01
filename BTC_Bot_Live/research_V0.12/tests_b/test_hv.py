"""Tests of batch HV (python3 -B tests_b/test_hv.py): the daily series against L2's kernel, the volume cap against a ladder written here, the R3 gate, the frozen
inputs, the rules against L2's evaluator and every outcome, L2's numbers and their sources, the arms, S3 that stays closed, the output texts, the refusals.
Synthetic data only."""
import sys; sys.dont_write_bytecode = True
import contextlib, dataclasses, io, json, os, pickle, re, types
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bt
from bt import R, check, group, lib, raises, run
import numpy as np, pandas as pd
import lib_engine as E, l2_c1_harvest as H1, l2_c2_harvest as C2, l2_c1_stats as S
import b_hv as B, b_hv_core as C, b_hv_out as OUT
import v12_worlds as VW

PT = C.PT; D0 = lib._day('2017-09-01'); SEED = 20261222; utc = lambda s: pd.Timestamp(s, tz='UTC')
with open(R.pinned('L2C.json'), encoding='utf-8') as f: J = json.load(f)
BAR = float(pd.read_csv(R.pinned('power.csv'), low_memory=False).query("kind == 'arm' and arm == 'HV1'").seen_bar.iloc[0]); CEN = C2.Centres(J, BAR)
TR = lib.temp_register(); REG = TR.__enter__(); KEY = REG.register('F-SLEEVE', 'test_hv', dict(a=1), ('x',), [B.__file__], prereg=lib.prereg_id('HV1'), seen=False)

def path(days, seed=1, sigma=.04, notrade=.01):
    """(I-like dict, minutes) of a driftless parametric path"""
    M = VW.minutes('PW', VW.words(seed), D0, D0 + days, sigma=sigma, notrade=notrade); em = pd.to_datetime(M['em'].astype('int64') * 60, unit='s', utc=True)
    b5 = E.W7.V.M.bars(pd.DataFrame(dict(open=M['o'], high=M['h'], low=M['l'], close=M['c'], volume=M['vs'] / 1e8), index=em), '5min'); return frame(b5.iloc[1:])                       # the bar 00:00 of the first day belongs to the day before

def frame(b5): day, days = E.engine_days(b5.index); c = b5.close.groupby(day).last(); c.index = days; return dict(b5=b5, day=day, idx=days, d=pd.DataFrame(dict(close=c)))
def bars(I, choices=None, meta=None, half=None):
    vol = np.log(I['d'].close).diff().rolling(30, min_periods=30).std().to_numpy(); n = len(vol); m = len(I['b5'])
    with mock.patch.object(C, 'half_spread', lambda idx: (np.full(len(idx), C.HALF) if half is None else half, np.zeros(len(idx), bool))): return C.Bars(I, dict(vol=vol, meta=np.ones(n, bool) if meta is None else meta, choices=choices or {x: [(2017, 1., 2., 1.)] for x in (0., C.FEE25)}))
I = path(400); BB = bars(I)

def kernel():
    b = I['b5']; nd = len(I['idx']); assert len(b) == nd * 288; a = lambda c: b[c].to_numpy(float); g = np.random.default_rng(3); I2 = dict(I, b5=b.assign(volume=np.where(b.volume > 0, 1e9, 0.))); b2 = bars(I2)
    s = np.ones((3, nd)); s[1:, 60:] = np.where(np.cumsum(g.random(nd - 60) < .05) % 2 == 1, np.array([[0.], [.25]]), 1.); J_ = 15; names = [(f, j) for f in C.FILLS for j in range(3)]; args = [np.array([q(f) for f, _ in names]) for q in (lambda f: C.FILLS[f][0], lambda f: C.FILLS[f][1])]
    R_, X, XB, EE = (np.empty((J_, nd)) for _ in range(4)); NL, TR = (np.empty((J_, nd), np.int64) for _ in range(2)); vol = np.r_[np.nan, b2.hi['vol'][:-1]]
    H1.ladders(a('high'), a('low'), a('close'), a('volume') > 0, 0, nd, vol, np.zeros(nd), np.array([s[j] for _, j in names]), np.full(J_, 5e7), args[0], np.full(J_, .003), np.full(J_, 20), args[1], np.full(J_, C.COST), C.HALF, R_, X, XB, EE, NL, TR); bad = []; n = 0
    for i, (f, j) in enumerate(names):
        t = C.table(b2, C.ladder(b2, KEY, fill=f, size=1e8, fixed=True, share=None if j == 0 else b2.of_day(pd.Series(s[j], index=I['idx']))), 5e7); n += int(t.buys.sum())
        for w, x, y in (('r', t.r, R_[i, 1:]), ('x', t.x, X[i, 1:]), ('xb', t.xb, XB[i, 1:]), ('e', t.e_prev, EE[i, :-1]), ('open', t.open, NL[i, 1:])):
            if np.abs(x.to_numpy(float) - y).max() > 1e-10: bad.append((f, j, w, float(np.abs(x.to_numpy(float) - y).max())))
    check('returns, BTC share, open lots, the daily and the bar-level match equal the kernel of L2.C for 5 fill rules and 3 buying rules', not bad and n > 500, bad[:4] or f'{n} buys')

def by_hand(b, cash=500., fee=2e-4, floor=.003):
    """section 7's ladder for an open gate and k, m, widen of 1, 2, 1, written from the text: (value per day, buys, sells, cut fills, buys refused for a thin bar)"""
    O, H, L, C_, V = (b.b5[c].tolist() for c in ('open', 'high', 'low', 'close', 'volume')); vol = b.vol.tolist(); day = b.day.tolist(); lots = []; top = C_[0]; order = None; val = {}; buys = sells = cut = refused = 0
    for t in range(len(C_)):
        for x in list(lots):                                          # sells first, each lot at its own target, at most 10% of the bar's volume
            if V[t] > 0 and H[t] > x['tp'] * 1.0005:
                q = min(x['q'], .1 * V[t]); cut += int(q < x['q']); cash += q * x['tp'] * (1 - fee); x['q'] -= q
                if x['q'] <= 1e-12: lots.remove(x); sells += 1
        if not lots: top = max(top, C_[t])
        if order and V[t] > 0 and len(lots) < order['N'] and cash > 1e-9 and (order['taker'] or L[t] < order['level'] * .9995):
            px = O[t] * (1 + b.half[t]) if order['taker'] else order['level']; want = min(order['usd'], cash); most = .1 * V[t] * px
            if want >= max(10., .00026 * px):
                if most < .2 * want: refused += 1                      # a buy needs a fifth of its lot
                else: usd = min(want, most); cut += int(usd < want); cash -= usd; buys += 1; lots.append(dict(q=usd / (px * (1 + fee)), entry=px, tp=order['level'] * (1 + max(2 * vol[t], floor)))); order = None
        held = sum(x['q'] for x in lots) * C_[t]; W = cash + held; val[day[t]] = W
        if t + 1 == len(C_): break
        N = min(20, int(W / (max(10., .00026 * C_[t]) * 1.02))); v = vol[t + 1]; new = None
        if v == v and len(lots) < N and cash > 1e-9:
            level = (lots[-1]['entry'] if lots else top) * (1 - min(.6, max(v, .01))); usd = min(cash, W / N, W - held)
            if usd >= max(10., .00026 * level):
                if order and not order['taker'] and abs(order['level'] / level - 1) <= .005: new = dict(order, usd=usd, N=N)
                else: new = dict(level=level, usd=usd, N=N, taker=level >= C_[t] * (1 + b.half[t]))
        order = new
    return pd.Series(val), buys, sells, cut, refused

def volume():
    """element 5: a fill takes at most 10% of the bar's volume, a buy needs a fifth of its lot"""
    J2 = path(300, 6, .045); g = np.random.default_rng(6); v = J2['b5'].volume; J2['b5'] = J2['b5'].assign(volume=np.where(v > 0, g.uniform(0, 1, len(v)) ** 3 * .012, 0.)); b = bars(J2); t = C.table(b, C.ladder(b, KEY), 500.); val, buys, sells, cut, refused = by_hand(b); x = val.to_numpy()[1:]
    check('thin volume: values, buys, sells and cut fills equal a ladder written from the text; the cap cuts fills and refuses buys', np.abs(t.value.to_numpy() / x - 1).max() < 1e-9 and (int(t.buys.sum()), int(t.sells.sum()), int(t.capped.sum())) == (buys, sells, cut) and cut > 50 and refused > 20 and buys > 50, dict(buys=buys, sells=sells, cut=cut, refused=refused, table=(int(t.buys.sum()), int(t.sells.sum()), int(t.capped.sum()))))
    J2['b5'] = J2['b5'].assign(volume=np.where(v > 0, 1e9, 0.)); b = bars(J2); y = C.table(b, C.ladder(b, KEY), 500.); check('with ample volume nothing is cut and the ladder earns something else', y.capped.sum() == 0 and np.abs(y.value.to_numpy() / x - 1).max() > 1e-4)
    n = OUT.lots({'thin': t.set_axis(pd.date_range('2021-12-01', periods=len(t), tz='UTC'))})[-1]; check('the table of the lots counts the cut fills', n['fills_cut_by_the_volume_cap'] == cut)

def series():
    r = C.ladder(BB, KEY); t = C.table(BB, r, 500.); ev = r['events']; d = 200; day = t.index[d]; c = BB.C; k = np.flatnonzero(BB.day == list(BB.days).index(day)); q0 = cash = None; q = {}; cash = 500.
    for x in ev[ev.bar < k[0]].itertuples(): q[x.id] = q.get(x.id, 0.) + x.side * x.q; cash -= x.side * x.usd
    hold = sum(q.values()); tw = 0.
    for j in k:                                                       # each bar's five minutes at the share of the close of the bar before
        p = c[j - 1]; tw += hold * p / (cash + hold * p) / len(k)
        for x in ev[ev.bar == j].itertuples(): hold += x.side * x.q; cash -= x.side * x.usd
    check('the time-weighted share of a day equals a count by hand', abs(tw - t.e_tw.iloc[d]) < 1e-9 and len(k) == 288, (tw, t.e_tw.iloc[d]))
    r8 = C.ladder(BB, KEY, size=100); n8 = C.table(BB, r8, 50.); check('N at the first decision of a day is the one set at the close before', (n8.N_first.to_numpy()[1:] == n8.N.to_numpy()[:-1]).all() and n8.N_first.iloc[0] == r8['daily'].N.iloc[0] and n8.N.nunique() > 2, sorted(n8.N.unique()))
    x = dict(r, events=ev.assign(usd=ev.usd * np.where(ev.index == 5, 1.01, 1.))); check('an event log that does not give the daily values is refused', 'event log' in (raises(RuntimeError, C.table, BB, x, 500.) or ''))
    g = C.table(BB, C.ladder(BB, KEY, share=BB.of_day(pd.Series(np.where(np.arange(len(BB.days)) % 90 < 30, 0., 1.), index=BB.days))), 500.); m = (t.r - g.r) - (t.e_prev - g.e_prev) * t.r_btc
    check("HV2's series is the excess less the exposure difference times BTC's return, HV1's the return less exposure times BTC's", np.allclose(C.difference('hv2', t, g), m, atol=1e-11) and np.allclose(C.difference('hv1', t), t.r - t.e_prev * t.r_btc, atol=1e-11) and np.abs(m).max() > 1e-5)
    check('the raw, bar, time and hold readings', np.allclose(C.difference('mv1', t, g, 'raw'), t.r - g.r) and np.allclose(C.difference('hv2', t, g, 'bar'), t.xb - g.xb) and np.allclose(C.difference('hv1', t, how='time'), t.r - t.e_tw * t.r_btc) and np.allclose(C.difference('hv1', t, how='hold'), t.r - t.r_btc))
    P = t.r[:0]; y = pd.Series(np.random.default_rng(1).normal(1e-4, 1e-3, 3000), index=pd.date_range('2017-12-01', periods=3000, tz='UTC')); s = C.stat(y, KEY, (2020,), y, C.A); z = y['2018-01-01':'2025-12-08']; z = z[z.index.year != 2020]
    check('the scored days: 2018-01-01 to 2025-12-08 without a year that TF0 removed; windows, years and S3 apart', s['days'] == len(z) and abs(s['mean'] - z.mean()) < 1e-15 and abs(s['S1i'] - z[:'2021-12-31'].mean()) < 1e-15 and abs(s['S2'] - z['2022-01-01':].mean()) < 1e-15 and set(s['by_year']) == {2018, 2019, 2021, 2022, 2023, 2024, 2025} and s['days_S3'] == len(y['2025-12-09':]) and abs(s['from_2020'] - z['2020-01-01':].mean()) < 1e-15)
    check('its standard error is the fixed-b HAC one of L2.C, days that matter are at least 2e-5', abs(s['se'] - np.sqrt(S.hac(z.to_numpy()) / len(z))) < 1e-12 and s['matter_S1i'] == int((z[:'2021-12-31'].abs() >= 2e-5).sum()))
    check('a series without movement has no test', C.stat(y * 0, KEY)['se'] == 0. and C.stat(y * 0 + 1e-4, KEY)['se'] == 0.)

def clock():
    n = len(BB.days); v = np.arange(n, dtype=float); b = bars(I, choices={0.: [(2018, 2., 3., 1.15)], C.FEE25: []}, meta=np.arange(n) % 2 == 0); i = {str(x): j for j, x in enumerate(BB.idx)}; a, z = i['2018-01-10 00:00:00+00:00'], i['2018-01-10 00:05:00+00:00']; d = list(BB.days).index(utc('2018-01-09'))
    lag = b.lag(v, np.nan); check('a value of the close of day d acts from the bar 00:05 of d + 1; the bar 00:00 still uses the close before (C1 does so too)', lag[a] == d - 1 and lag[z] == d and b.meta[z] == ((d % 2) == 0) and b.meta[a] == ((d - 1) % 2 == 0))
    st = pd.Series(np.arange(n - 5, dtype=float) + 5, index=BB.days[5:]); o = BB.of_day(st); check('a state per day acts on the bars of that engine day; before the series starts the lot is full', o[a] == d and o[z] == d + 1 and (o[BB.day < 5] == 1).all())
    c = i['2018-01-01 00:00:00+00:00']; k, m, w = b.k[0.]; check('k, m and widen change on the first bar of January, and only at their own fee', (k[c], m[c], w[c]) == (2., 3., 1.15) and (k[c - 1], m[c - 1], w[c - 1]) == (2., 1., 1.15) and all(set(x) == {y} for x, y in zip(b.k[C.FEE25], (2., 1., 1.15))))
    f = b.k[0.]; r = {}
    with mock.patch.object(E, 'harvest_port', lambda *a, **k: r.update(k)): C.ladder(b, KEY, fill='p10', size=250, fee=C.FEE25); x = dict(r); C.ladder(b, KEY, fixed=True); y = dict(r); C.ladder(b, KEY, fill='same_bar', floor=.005); q = dict(r)
    check('the port gets the account, cost, floor and fill rule of section 7', x['budget'] == 125 and abs(x['fee_m'] - .0027) < 1e-15 and abs(x['floor'] - .008) < 1e-15 and x['eps'] == .001 and x['rest'] and x['start'] == '2014-01-01' and y['fee_m'] == 2e-4 and y['floor'] == .003 and y['budget'] == 500 and y['m5'] == 2. and q['floor'] == .005 and not q['rest'] and q['eps'] == .0005 and not any('nrule' in z or 'cap' in z for z in (x, y, q)))

def quotes():
    d = lib._day('2024-10-01'); em = np.arange(d * 1440, (d + 1) * 1440); q = pd.DataFrame(dict(half_spread=np.full(1440, 1e-4), stale_min=0.), index=pd.to_datetime(em * 60, unit='s', utc=True)); q.iloc[100:200, 1] = 15.; q.iloc[300:330] = np.nan; q.iloc[400, 0] = -1e-4; q.iloc[500:, 0] = 3e-4
    idx = pd.date_range('2024-09-29 23:00', '2024-10-01 23:55', freq='5min', tz='UTC').append(pd.DatetimeIndex([utc('2024-10-02')])); seen = []
    with mock.patch.object(lib, 'cex_quotes', lambda a, z: seen.append((a, z)) or q): h, m = C.half_spread(idx)
    at = lambda t: h[idx.get_loc(utc(f'2024-10-01 {t}'))]
    check('the half-spread is the one of the close before (the bar 08:25 opens at 08:20), and only from 2024-09-30 on', at('08:20') == 1e-4 and at('08:25') == 3e-4 and h[0] == C.HALF and seen == [(lib._day('2024-09-30'), d + 1)], (at('08:20'), at('08:25'), seen))
    check('a quote that has not moved for 15 minutes, a missing and a crossed one: the last good one under 15 minutes old, else 2.2 bp', at('01:45') == 1e-4 and at('02:00') == C.HALF and not m[idx.get_loc(utc('2024-10-01 02:00'))] and at('05:10') == 1e-4 and at('05:20') == C.HALF and at('06:45') == 1e-4)
    with mock.patch.object(lib, 'cex_quotes', lambda a, z: q.iloc[:0]): h, m = C.half_spread(idx)
    check('without quotes: 2.2 bp everywhere, nothing measured', set(h) == {C.HALF} and not m.any())

def gate():
    J2 = path(760, 4, .05); b = bars(J2, meta=np.arange(760) % 17 != 0); g, info = C.gates(b, KEY); r, budget, fits = C.reference(b, KEY); L = r['lots']; c = b.close; P = g['primary']; D = r['daily']; ok = []; m30 = 0; f = C.FEE25
    for d in P.index[P.n >= 30][::37]:
        e = d - pd.Timedelta(days=1); cl = L[L.closed & (L.day1 <= e)]; op = L[(L.day0 <= e) & ~(L.closed & (L.day1 <= e))]; x = np.r_[cl.pnl.to_numpy(), c[e] * (1 - f) / (op.spent / op.q).to_numpy() - 1]; t = x.mean() / x.std(ddof=1) * np.sqrt(len(x)); yr = [D.value[(D.index.year == y) & (D.index <= e)] for y in range(e.year - 4, e.year + 1)]; pos = sum(len(v) > 5 and v.iloc[-1] > v.iloc[0] for v in yr); w = bool(x.mean() > 0 and t >= 2.4 and pos >= 3); ok.append(w == P.passed[d] and abs(t - P.t[d]) < .02); m30 += 1
    check('the state of a day by hand: the mean of the closed lots and the marked open ones at the close before, its t, the positive years', all(ok) and m30 > 5, (sum(ok), m30)); check('fewer than 30 lots: no state, the gate is open', all(v is None for v in P.passed[P.n < 30]) and (P.gated[P.n < 30] == 1).all() and (P.n < 30).any())
    shut = np.array([v is False for v in P.passed]); check('closed only when the test fails', (P.gated.to_numpy() == np.where(shut, 0., 1.)).all() and shut.any()); s = P.soft.to_numpy(); t = P.t.to_numpy(float); check("'soft': a quarter lot while it fails with t above -1.96, none at or below", (s[~shut] == 1).all() and (s[shut & (t > -1.96)] == .25).all() and (s[shut & (t <= -1.96)] == 0).all())
    check('the reference: 20 lots, the 0.25% fee alone, always buying but for the frozen meta gate', set(D.N.dropna()) <= {20.} and np.allclose(L.pnl[L.closed], L.tp[L.closed] * (1 - f) / (L.ent[L.closed] * np.where(L.how[L.closed] == 1, 1 + f, 1 + f)) - 1) and budget >= 1000 and fits)
    n = 600; cut = frame(J2['b5'][J2['b5'].index <= J2['idx'][n]]); g2, i2 = C.gates(bars(cut, meta=np.arange(n) % 17 != 0), KEY, info['budget_usd']); check('no state changes when the days after it are taken away', g2['primary'].drop(columns='branch2').equals(P.iloc[:n].drop(columns='branch2')) and g2['expanding'].equals(g['expanding'].iloc[:n]) and i2['budget_usd'] == info['budget_usd'])
    big = bars(dict(J2, b5=J2['b5'].assign(**{k: J2['b5'][k] * 40 for k in ('open', 'high', 'low', 'close')}), d=J2['d'] * 40)); check('a budget that is too small for 20 lots is doubled, and S3 cannot choose it', C.reference(big, KEY)[1] > 1000 and C.reference(big, KEY, 1000.)[1:] == (1000., False) and set(C.reference(big, KEY, 1000.)[0]['daily'].N.dropna()) == {20.}, C.reference(big, KEY)[1:])
    w = lib.r3_gate_flags(P, dict(all=(P.index[0], P.index[-1])))['all']; check('the flags count the closed days', w['days_closed'] == int(shut.sum()))
    z = np.random.default_rng(1).normal(size=100); z = (z - z.mean()) / z.std(ddof=1); d = pd.date_range('2014-01-01', '2018-02-02', tz='UTC'); one = pd.Series(1., index=d); fake = types.SimpleNamespace(close=one, days=d[-2:]); got = {}
    for x in (2.397, 2.4003, -1.9562, -1.9548):                       # the t of 100 closed lots, exactly
        lots = pd.DataFrame(dict(day0=d[1400], day1=d[1410], closed=True, pnl=x * .01 + .1 * z, q=1., spent=1.)); y = dict(lots=lots, daily=pd.DataFrame(dict(value=1. + np.arange(len(d)) / 1e3), index=d))
        with mock.patch.object(C, 'reference', lambda *a: (y, 1000., True)): q = C.gates(fake, KEY)[0]['primary'].iloc[-1]; got[x] = (bool(q.passed), float(q.t), float(q.soft))
    check("the live arithmetic: 2.4 meets the unrounded t, only the returned t, which meets -1.96, is rounded to two decimals", got == {2.397: (False, 2.4, .25), 2.4003: (True, 2.4, 1.), -1.9562: (False, -1.96, 0.), -1.9548: (False, -1.95, .25)}, got)

def closed_gate():
    i = pd.date_range('2018-01-01', periods=40, tz='UTC'); g = np.random.default_rng(5); T = lambda s: pd.DataFrame(dict(r=g.normal(0, .01, 40), e_prev=g.random(40), r_btc=np.arange(40) / 1e3, buys=np.arange(40) % 3), index=i); a, b = T(1), T(2); s = np.ones(40); s[3:7] = 0; s[20:21] = 0; s[38:] = 0; m = ((a.r - b.r) - (a.e_prev - b.e_prev) * a.r_btc).to_numpy()
    x = C.episodes(pd.DataFrame(dict(gated=s), index=i), a, b); check('the episodes: days, returns, buys and the matched excess inside and until the next one', [y['days'] for y in x] == [4, 1, 2] and abs(x[0]['matched_excess_points'] - m[3:7].sum() * 100) < 1e-9 and abs(x[0]['matched_excess_to_the_next_episode_points'] - m[3:20].sum() * 100) < 1e-9 and abs(x[2]['matched_excess_to_the_next_episode_points'] - m[38:].sum() * 100) < 1e-9 and x[0]['buys'] == int(a.buys[3:7].sum()) and abs(x[0]['variant_pct'] - ((1 + a.r[3:7]).prod() - 1) * 100) < 1e-9)
    check("a row of an episode holds its dates and the ladders' P&L, no return of the market", set(x[0]) == {'first_day', 'last_day', 'days', 'window', 'buys', 'variant_pct', 'gated_pct', 'matched_excess_points', 'matched_excess_to_the_next_episode_points'}, sorted(x[0]))
    r = C.ladder(BB, KEY); st = pd.DataFrame(dict(gated=np.where(np.arange(len(BB.days)) % 60 < 25, 0., 1.)), index=BB.days); L = r['lots']; k = (L.day0 >= C.A) & (st.gated.reindex(L.day0).to_numpy() == 0); L = L[k]; o = {(y['horizon'], y['window']): y for y in C.skipped(BB, r, st)}; px = pd.Series(BB.C, index=BB.idx); ok = len(L) > 10
    for h, n in (('1d', 1), ('1w', 7), ('1M', 30)):
        v = [px.asof(t + pd.Timedelta(days=n)) / (s_ / q) - 1 for t, s_, q in zip(L.t0, L.spent, L.q) if t + pd.Timedelta(days=n) <= BB.idx[-1]]; y = o[h, 'S1i+S2']; ok &= y['known'] == len(v) and y['buys'] == len(L) and abs(y['mean_pct'] - np.mean(v) * 100) < 1e-9 and abs(y['share_positive'] - np.mean(np.array(v) > 0)) < 1e-12
    y = o['lot close', 'S1i+S2']; z = L[L.closed]; ok2 = y['known'] == len(z) and abs(y['mean_pct'] - (z.got / z.spent - 1).mean() * 100) < 1e-9 and y['still_open'] == int((~L.closed).sum()) and y['still_open'] > 0; check('the skipped buys at 1 day, 1 week, 1 month and at lot close', ok and ok2, (len(L), y['still_open']))
    check('risk: CAGR, the largest fall from the start or a peak, the worst 5% of days', all(abs(C.risk(np.array([-.1, .2, -.05]))[k] - v) < 1e-9 for k, v in dict(cagr_pct=((.9 * 1.2 * .95) ** (365 / 3) - 1) * 100, max_drawdown_pct=-10., cvar5_day_pct=-10.).items()))

def frozen():
    f = bt.folder('frozen'); [os.makedirs(os.path.join(f, x), exist_ok=True) for x in ('cache', 'frozen')]; M = VW.minutes('PW', VW.words(9), lib._day('2015-12-01'), lib._day('2018-04-01'), sigma=.035, mu=-.002); B.engine_files(None, f, M, 7)
    with mock.patch.object(lib, 'FROZEN', os.path.join(f, 'frozen')), mock.patch.object(E, '_input_file', lambda n: os.path.join(f, 'cache', n)):
        import pickle
        I3 = pickle.load(open(os.path.join(f, 'cache', 'I.pkl'), 'rb')); walk = E.W7.V.M.harvest_walk; asked = []
        with mock.patch.object(E.W7.V.M, 'harvest_walk', lambda *a: (asked.append(a[5:8]), walk(*a))[1]): h = C.harvest_inputs(I3, (0., C.FEE25))
        check('the frozen walk is asked with 500 USD, the exchange fee alone and the cap of 10%, once per fee', asked == [(500., 0., .1), (500., .0025, .1)], asked); n = len(I3['idx']); k = n - 60; none = pd.DataFrame(dict(t0=np.zeros(0, np.int64), t1=np.zeros(0, np.int64))); I4 = E.cut_inputs(I3, none, {}, I3['idx'][k - 1])[0]; h4 = C.harvest_inputs(I4, (0., C.FEE25))
        check('volatility, meta gate and the yearly choice do not change when the later bars are taken away', len(I4['idx']) == k and np.array_equal(h['vol'][:k], h4['vol'], equal_nan=True) and np.array_equal(h['meta'][:k], h4['meta']) and all(h['choices'][x] == h4['choices'][x] for x in h['choices']) and [c[0] for c in h['choices'][0.]] == [2016, 2017, 2018], h['choices'])
        with open(os.path.join(os.path.dirname(bt.R12), 'research_8.1', 'r3.py'), encoding='utf-8') as q: src = q.read().split('\n')
        x = pd.DataFrame(dict(open=M['o'], high=M['h'], low=M['l'], close=M['c'], volume=M['vs'] / 1e8), index=pd.to_datetime(M['em'].astype('int64') * 60, unit='s', utc=True)); cm = pd.read_csv(os.path.join(f, 'frozen', 'cm_btc.csv'), parse_dates=['time']).set_index('time'); cm.index = cm.index.tz_localize('UTC')
        v = dict(M=E.W7.V.M, m=x, cm=cm, np=np, pd=pd); exec('\n'.join([src[5], *src[7:10], src[19].strip().split(';')[0]]), v); own = pd.Series(h['meta'], index=I3['idx'])
        check("the meta gate is that of R3's own script on the same minutes, and it does close", own.equals(v['g'].reindex(own.index)) and (~own).sum() > 20 and np.allclose(h['vol'][40:-1], v['vol'].reindex(own.index)[40:-1]), int((~own).sum()))
        check('the volatility is the frozen one of the engine', np.allclose(h['vol'][40:], np.asarray(I3['vol'])[40:], atol=1e-12))
        ff = lambda v: pd.Series(v, index=I3['idx'] + pd.Timedelta(days=1)).reindex(I3['b5'].index, method='ffill').values; cl = I3['d'].close; ch = E.W7.V.M.harvest_walk(I3['b5'], ff(h['vol']), ff((cl / cl.rolling(200, min_periods=200).mean()).values), np.asarray(I3['day']), n, 500., .0025, .1, I3['b5'].index[-1])[1]; check('k, m and widen are those that the bot\'s call of the frozen walk chooses at the 0.25% fee', [(int(y), k_, m, w) for y, k_, m, _, w in ch] == h['choices'][C.FEE25])
    b5 = I3['b5']; m = pd.DataFrame(dict(open=M['o'], high=M['h'], low=M['l'], close=M['c'], volume=M['vs'] / 1e8), index=pd.to_datetime(M['em'].astype('int64') * 60, unit='s', utc=True)); a = lib._day('2015-12-01')
    mins = lambda x, z: m[(m.index >= pd.Timestamp(x * 86400, unit='s', tz='UTC')) & (m.index < pd.Timestamp(z * 86400, unit='s', tz='UTC'))]
    with mock.patch.object(lib, 'minutes', mins), mock.patch.object(lib, 'S3_DAY', lib._day('2018-04-01')):
        ok = C.bars_differ(b5); x = b5.copy(); x.iloc[1000, x.columns.get_loc('low')] -= .01; x.iloc[200000, x.columns.get_loc('volume')] *= 1.001; two = C.bars_differ(x); gone = C.bars_differ(b5.drop(b5.index[5000]))
    check('the bars of the engine are compared with those of the store: none differs, two changed ones are found, a missing one too', ok == (0, len(b5) - 1) and two[0] == 2 and gone[0] >= 1, (ok, two, gone))

def rules():
    g = np.random.default_rng(11); n = 4000; P = dict(HV1='hv1', **{'HV2-buy': 'hv2_buy', 'HV2-soft': 'hv2_soft'}, MV1='mv1'); seen = {}; bad = []; i0 = {c: j for j, c in enumerate(C2.COLS)}
    def world(arm):
        st = C2.plan(arm)[1]; X = np.empty((n, len(st), len(C2.COLS)))
        for i, s in enumerate(st): sd = g.uniform(.05, .5, n) / PT; mu = np.where(g.random(n) < .5, g.choice((-1., 1.), n) * g.uniform(0, 25, n) * sd, g.normal(0, 2, n) / PT); X[:, i, 0] = mu; X[:, i, 1] = np.where(g.random(n) < .03, 0., sd); X[:, i, 2:7] = mu[:, None] + g.normal(0, .4, (n, 5)) * np.abs(mu)[:, None]; X[:, i, 7] = 1.; X[:, i, 8:14] = g.integers(0, 400, (n, 6)) * (g.random((n, 6)) > .05)
        return X, g.integers(0, 300, (n, 6, 4)) * (g.random((n, 6, 4)) > .05)
    row = lambda e, nm, w, fee=False, days='day': (lambda x: dict(mean=x[0], se=x[1], S1i=x[2], S2=x[3], S3=x[4], differ_S1i=x[8], differ_S2=x[9], differ_S3=x[10], matter_S1i=x[12], matter_S2=x[13]))(e.X[w, e.ix[(nm, 'p05', 1000, -1 if nm in ('hv1', 'mv1') else 2, 'raw' if nm == 'mv1' else 'day', fee)]])
    for fam in (C2.ARMS[:3], C2.ARMS):
        for arm in fam:
            X, cl = world(arm); e = C2.Evaluator(arm, X, cl, CEN); dy = 0 if arm in ('HV1', 'MV1') else 30; want = dict(Drag=e.hv1(0., 2, fam)[:, 0]) if arm == 'HV1' else {'Different, policy ahead': e.mv1(0., 1, 2, fam)[:, 0], 'Different, stage 0 ahead': e.mv1(0., -1, 2, fam)[:, 0], 'Equivalent': e.mv1_equivalent(0., 1)} if arm == 'MV1' else dict(Costs=e.hv2(arm, 0., 1, 2, fam, days=30)[:, 0], Saves=e.hv2(arm, 0., -1, 2, fam, days=30)[:, 0])
            for w in range(n):
                c = cl[w, 2, :2]; s = {a: row(e, P[a], w) for a in fam}; p = {a: C.p_hv1(s[a], CEN) if a == 'HV1' else C.p_mv1(s[a], CEN)[0] if a == 'MV1' else C.p_hv2(s[a], P[a], CEN, c, dy)[1] for a in fam}
                if arm == 'HV1': cells = [e.g('hv1', f)[w, j] - CEN.mu('hv1', f)[0] for f in C.FILL4 for j in (0, 6)]; o = C.rule_hv1(s[arm], cells, CEN, p, fam, [a for a in ('HV1', 'MV1') if a in fam], None)
                elif arm == 'MV1': o = C.rule_mv1(s[arm], CEN, p, fam)
                else: f = {a: row(e, P[a], w, True) for a in ('HV2-buy', 'HV2-soft')}; p25 = {a: C.p_hv2(f[a], P[a], CEN, c, dy)[1] if a in f else p[a] for a in fam}; o = C.rule_hv2(arm, s[arm], f[arm], CEN, p, p25, fam, c)
                seen[arm, o[0]] = seen.get((arm, o[0]), 0) + 1; exp = [k for k, v in want.items() if v[w]]; exp = ['Equivalent'] if 'Equivalent' in exp else exp
                if (exp[0] if exp else None) != (o[0] if o[0] in want else None): bad.append((arm, len(fam), w, o, exp))
    check(f'the rules give the verdicts of the evaluator of L2.C on {2 * n} random sets of statistics per arm, with and without MV1', not bad, bad[:2]); need = {('HV1', x) for x in ('Drag', 'Positive', 'No evidence', 'Inconclusive')} | {(a, x) for a in ('HV2-buy', 'HV2-soft') for x in ('Costs', 'Saves', 'Neither', 'Not applicable', 'Not tested')} | {('MV1', x) for x in ('Equivalent', 'Different, policy ahead', 'Different, stage 0 ahead', 'Inconclusive')}
    check('every outcome of sections 6 and 7 came up', need <= set(seen), sorted(need - set(seen))); lo, hi = CEN.mu('hv1'); kl, kh = J['matched_statistics']['hv1|day']['kappa_low'], J['matched_statistics']['hv1|day']['kappa_high']
    def hv1(t, against='lo', **k): se = .2 / PT; m = (lo if against == 'lo' else hi) + t * se; s = dict(dict(mean=m, se=se, S1i=m, S2=m, S3=m), **k); return C.rule_hv1(s, [m - lo] * 8, CEN, dict(HV1=C.p_hv1(s, CEN)), ['HV1'], ['HV1'], k.get('dead'))[0]
    check('HV1 at its bar: 8.223 times 1.562 for a drag, 8.223 times 5.719 for positive', (hv1(-BAR * kl * 1.0001), hv1(-BAR * kl * .9999), hv1(BAR * kh * 1.0001, 'hi'), hv1(BAR * kh * .9999, 'hi')) == ('Drag', 'No evidence', 'Positive', 'No evidence'), (BAR * kl, BAR * kh))
    m = lo - 40 * .2 / PT; check('HV1: a window, S3 or the curve on the other side stops a drag; a window without a lot is not applicable', hv1(-40., S1i=0.) == 'Inconclusive' and hv1(-40., S3=0.) == 'No evidence' and hv1(-40., S2=(lo + hi) / 2) == 'No evidence' and hv1(-40., dead='S2') == 'Not applicable' and [C.rule_hv1(dict(mean=m, se=.2 / PT, S1i=m, S2=m, S3=m), [-1.] * j + [1.] * (8 - j), CEN, dict(HV1=0.), ['HV1'], ['HV1'], None)[0] for j in (5, 6)] == ['No evidence', 'Drag'])
    c = CEN.kappa('hv2_buy', days=30); mu = CEN.mu('hv2_buy'); crit = S.cv(.975)
    def hv2(side, x, days=30, n30=30, **k): se = .1 / PT; m = (mu[1] if side > 0 else mu[0]) + side * x * se; s = dict(dict(mean=m, se=se, S1i=m, S2=m, S3=m, differ_S3=9, matter_S1i=n30, matter_S2=400), **k); p = {'HV2-buy': C.p_hv2(s, 'hv2_buy', CEN, (9, 9), days)[1]}; return C.rule_hv2('HV2-buy', s, s, CEN, p, p, ['HV2-buy'], (9, 9), days)[0]
    check("HV2 meets the factor of its estimate's side (HV-a): 1.473 above, 1.541 below", (hv2(1, c[1] * crit * 1.01), hv2(1, c[1] * crit * .99), hv2(-1, c[0] * crit * 1.01), hv2(-1, c[0] * crit * .99)) == ('Costs', 'Neither', 'Saves', 'Neither') and abs(c[1] - 1.473077907) < 1e-8 and abs(c[0] - 1.540565329) < 1e-8, c)
    check('HV2: 30 days that matter in each window are enough, 29 are not; S3 without a differing day does not stop it', (hv2(1, 9.), hv2(1, 9., n30=29), hv2(1, 9., S3=-1., differ_S3=0), hv2(1, 9., S3=-1.)) == ('Costs', 'Not tested', 'Costs', 'Neither'))

def ctx_of(mv0, dry='x'): return types.SimpleNamespace(gates=B.gates(mv0), dry=dry, folder=bt.folder('none'), pinned=R.pinned)
def off(name, *arms):
    """a dry world of that name that lets these arms through the power gate"""
    return mock.patch.dict(B.WORLDS, {name: R.World(B.world(None, arms))})
def arms():
    a, o = B.arms(ctx_of(B.SHUT)), B.arms(ctx_of(B.OPEN)); n = lambda x, b: sum(y.block == b for y in x); R._check_arms(B.BATCH, o)
    check('the keys of 2.9: HV1 18, HV2 29, and MV1 5 only when MV0 opened it', (n(a, 'HV1'), n(a, 'HV2'), n(a, 'MV1'), len(a)) == (18, 29, 0, 47) and (n(o, 'HV1'), n(o, 'HV2'), n(o, 'MV1'), len(o)) == (18, 29, 5, 52)); check('one test per arm, the rest variants; HV1 is seen and re-tests B4.2-off, HV2 is not', [x.id for x in o if x.kind == 'test'] == ['HV1', 'HV2-buy', 'HV2-soft', 'MV1'] and all((x.retest_of, x.seen) == ('B4.2-off', True) for x in o if x.block == 'HV1') and all((x.retest_of, x.seen) == (None, False) for x in o if x.block == 'HV2'))
    c = ctx_of(dict(B.SHUT, mv1_runs=True)); check("MV0's file must name HV when it opens MV1", 'names another batch' in (raises(R.Refused, B.arms, c) or '')); x = B.ladders_of(True, True); B.arms(ctx_of(B.OPEN)); need = {y for r in B.ROWS.values() if r for y in r[1:3] if y}; est = set(B.ladders_of(True, True, False)); check("every series has its ladders, and no ladder is run for nothing: HV2's at the 0.25% fee only for its cost rule", need == est and set(x) == need | {'gated fee25', 'soft fee25'}, sorted(need ^ est))
    with off('x', 'HV2-buy'): w = B.arms(ctx_of(B.OPEN))
    end = lambda z: {i.id for i in z if i.window[-1] > '2025-12-08'}; check('the data window of a key reaches into S3 only for an arm that the power gate lets in', end(a) == end(o) == set() and end(w) == {'HV2-buy'} and all(i.window[0] >= '2018-01-01' for i in w), end(w))
    zero = J['zero_skill_extremes_pts_yr']; check("every zero-skill mean that an arm names exists in L2.C's file", all(r[5] in zero for r in B.ROWS.values() if r and r[5])); bare = {i for i, r in B.ROWS.items() if r and not r[5]}; check('the series without one are those that the output names', bare == {'HV1 time-weighted', 'HV1 gated', 'HV1 fee 0.25%', 'HV1 hold', 'HV2-buy raw', 'HV2-soft raw', 'MV1-fee25'}, bare)

def sources():
    l2 = OUT.L2(ctx_of(B.SHUT), CEN); B.arms(ctx_of(B.OPEN)); m = l2.mu0; bad = []
    for i, r in B.ROWS.items():
        if not r or not r[5]: continue
        name, fill, size, match = r[5].split('|'); q = m[(m.statistic == name) & (m.match == match) & (m.fill_rule == fill) & (m.n_rule == 'value') & (m.size_usd == int(size))]; v = q[[f'mu0_cell{j}_pts_yr' for j in range(4)]].apply(pd.to_numeric, errors='coerce').to_numpy(float)
        if name != 'mv1' and (np.nanmin(v), np.nanmax(v)) != l2.centre(i, r[5]): bad.append((i, np.nanmin(v), np.nanmax(v), l2.centre(i, r[5])))
        l2.centre(i, r[5]); l2.kappa(i, r[5])
    check("HV1 has the registered factors alone", set(l2.kappa('HV1', 'hv1|p05|1000|day')) == {'registered'} and len(l2.kappa('HV2-buy', 'hv2_buy|p05|1000|day')) == 2); check('each centre is the extreme of the four driftless cells (over the gate states for HV2) in the table of L2.C', not bad, bad[:2]); rows = list(l2.rows.values()); check('every number has a file, a reading, a cell and a side', len(rows) > 60 and all(all(str(x[k]) for k in ('used_for', 'file', 'entry', 'reading', 'cell', 'side')) for x in rows) and not any('not found' in x['cell'] for x in rows), [x for x in rows if 'not found' in x['cell']][:2])
    g = lambda e, s, r: next(x['value'] for x in rows if x['number'] == 'factor kappa' and x['entry'] == e and x['side'] == s and x['reading'].startswith(r)); k = J['matched_statistics']; check('the factors: HV1 registered, HV2 with both readings, each side its own', g('hv1|1000|day', 'low side', 'reg') == k['hv1|day']['kappa_low'] and g('hv1|1000|day', 'high side', 'reg') == k['hv1|day']['kappa_high'] and all(g(f'hv2_{v}|1000|day', f'{s} side', 'worlds with at least 30') == CEN.kappa(f'hv2_{v}', days=30)[j] for v in ('buy', 'soft') for j, s in enumerate(('low', 'high'))))
    p = B.powers(ctx_of(B.SHUT)); check("L2's power gate lets none of the four in", not any(x['tested'] for x in p.values()) and set(p) == {'HV1', 'HV2-buy', 'HV2-soft', 'MV1'}); 
    with off('x', 'HV1'), off(None, 'HV1'): a, b, c = (B.powers(ctx_of(B.SHUT, y)) for y in ('x', 'W0', None))
    check('only a dry world that says so switches it off, for its arms alone; a real run never', [q['HV1']['tested'] for q in (a, b, c)] == [True, False, False] and not a['HV2-buy']['tested'])
    t = OUT.power_line(ctx_of(B.SHUT), 'HV2-soft', p['HV2-soft'], l2.put); q = pd.read_csv(R.pinned('power.csv'), low_memory=False); q = q[(q.kind == 'cell') & (q.arm == 'HV2-soft')]; h = 1 - q.share_of_worlds_without_a_test; check('the sentence on the worlds without a test', f'{h.min():.0%} to {h.max():.0%}' in t and '30 days that matter' in t and '0.005' in t, t)

def money():
    """the account: 500 USD of each, no rebalancing, against 1,000 USD in the core; the capped path sets the surplus aside on 1 January"""
    days = pd.date_range('2017-12-31', '2025-12-08', tz='UTC'); g = np.random.default_rng(2); rc = pd.Series(g.normal(5e-4, .02, len(days)), index=days); rs = pd.Series(g.normal(2e-4, .01, len(days)), index=days); calls = []
    def bench(name, cap, ex, start, end, resets, min_rule, key, save):
        calls.append((name, cap, ex, start, end, resets, min_rule, save)); i = days[(days >= pd.Timestamp(start, tz='UTC') - pd.Timedelta(days=1)) & (days <= pd.Timestamp(end, tz='UTC'))]; v = [float(cap)]; aside = [0.]
        for d in i[1:]: b = v[-1]; x = max(b - cap, 0.) if resets == 'year' and d.month == 1 and d.day == 1 and d > i[1] else 0.; aside.append(x); v.append((b - x) * (1 + rc[d]))
        return dict(days=pd.DataFrame(dict(value=v), index=i), set_aside=pd.Series(aside, index=i))
    ret = lambda x: ((x['days'].value / (x['days'].value.shift(1) - x['set_aside'])) - 1).iloc[1:]
    T = {'open': pd.DataFrame(dict(r=rs, r_btc=rc), index=days)}; ctx = types.SimpleNamespace(keys={'HV1 account': KEY}, r=dict(ladders=dict(T=T)))
    with mock.patch.object(E, 'bench_run', bench), mock.patch.object(E, 'bench_returns', ret): o = B.account(ctx)
    a, z = '2018-01-01', '2021-12-31'; v = 500 * (1 + rc[a:z]).cumprod() + 500 * (1 + rs[a:z]).cumprod(); x = next(r for r in o['rows'] if r['window'] == 'S1i' and r['path'] == 'V7ns 500 + sleeve 500' and 'first day' in r['capital']); fall = (v / np.maximum(v.cummax(), 1000) - 1).min() * 100
    check('uncapped: two buy-and-forget halves', abs(x['cagr_pct'] - ((v.iloc[-1] / 1000) ** (365 / len(v)) - 1) * 100) < 1e-6 and abs(x['max_drawdown_pct'] - fall) < 1e-6, (x['cagr_pct'], ((v.iloc[-1] / 1000) ** (365 / len(v)) - 1) * 100))
    y = v / v.shift(1).fillna(1000) - 1 - rc[a:z]; check('its difference to the core alone, by day', abs(x['less_V7ns_points_a_year'] - y.mean() * PT) < 1e-6 and o['days'] == 2899); check('both cores: hour 0, the real minimum order, nothing saved, uncapped and capped, each window from its first day', len(calls) == 8 and {c[1] for c in calls} == {500., 1000.} and all(c[0] == 'V7ns' and c[2] == 'cex0' and c[6] == 'cexmin' and c[7] is False for c in calls) and {c[3:6] for c in calls} == {('2018-01-01', '2021-12-31', r) for r in (None, 'year')} | {('2022-01-01', '2025-12-08', r) for r in (None, 'year')})
    c = s = 500.; w = []
    for d in rc[a:z].index:
        if d.month == 1 and d.day == 1 and d.year > 2018: c, s = min(c, 500.), min(s, 500.)
        w.append((c * rc[d] + s * rs[d]) / (c + s)); c *= 1 + rc[d]; s *= 1 + rs[d]
    x = next(r for r in o['rows'] if r['window'] == 'S1i' and r['path'] == 'V7ns 500 + sleeve 500' and 'capped' in r['capital']); check('capped: each half starts a year with at most 500 USD', abs(x['cagr_pct'] - C.risk(np.array(w))['cagr_pct']) < 1e-6, (x['cagr_pct'], C.risk(np.array(w))['cagr_pct']))

def invented(ctx, soft90=.1, dead=False, still=False):
    """what the steps would return, on invented daily tables up to 2026-12-08: (inputs, ladders and account as the steps give them, that is up to 2025-12-08; the same with S3)"""
    d = pd.date_range('2014-01-02', '2026-12-08', tz='UTC'); n = len(d); cut = d <= C.Z; g = np.random.default_rng(8); shut = np.arange(n) % 50 < 20; btc = g.normal(0, .02, n); T = {}
    G = pd.DataFrame(dict(passed=[False if x else True for x in shut], t=1., n=99, branch2=False, gated=np.where(shut, 0., 1.), soft=np.where(shut, .25, 1.)), index=d)
    for k in B.ladders_of('MV1' in ctx.keys, soft90 <= .5):
        r_ = g.normal(0, .004, n) * (0 if still else 1); q = pd.DataFrame(dict(value=500., lots_value=100., N=20., open=3, buys=1, sells=1, taker=0, capped=0, r=r_, e_prev=.2, r_btc=btc), index=d); q['x'] = q.r * .5; q['xb'] = q.r * .4; q['e_tw'] = .21; q['N_first'] = 0. if dead else 20.; T[k] = q
    T1 = {k: x[cut] for k, x in T.items()}; var = ['open'] + (['soft'] if 'soft' in T else []); sk = [dict(horizon=h, window=w, buys=5, known=5, spent_usd=9., mean_pct=1., median_pct=1., share_positive=.6, sum_usd=1., **(dict(still_open=1, open_mark_mean_pct=-2., open_mark_usd=-1.) if h == 'lot close' else {})) for h in ('1d', '1w', '1M', 'lot close') for w in C.WINDOWS]
    hi = lambda k, y: dict(vol=np.arange(k.sum()) / 1e5, meta=np.ones(k.sum(), bool), choices={f: [(j, 1., 2., 1.) for j in range(2014, y)] for f in (0., C.FEE25)}); own = B.ladders_of('MV1' in ctx.keys, soft90 <= .5, any(a in B.ARM2 for a in B.tested(types.SimpleNamespace(keys=ctx.keys, dry=ctx.dry, pinned=ctx.pinned, r=dict(inputs=dict(soft90=soft90))))))
    return dict(inputs=dict(hi=hi(cut, 2026), gates={k: G[cut] for k in ('primary', 'expanding')}, ref=dict(budget_usd=1000., twenty_lots_fit=True, lots=50, lots_closed=40), last_day='2025-12-08', last_bar='2025-12-09 00:00:00+00:00', soft90=soft90, bars=7, measured_half_spread=.9),
        ladders=dict(T={k: T1[k] for k in own}, episodes={v: C.episodes(G[cut], T1[v], T1['gated']) for v in var}, skipped={v: sk for v in var}), account=dict(rows=[dict(window='S1i', capital='x', path='y', days=3, cagr_pct=1., max_drawdown_pct=-1., cvar5_day_pct=-1.)], mean=1e-5, se=1e-5, t=1., days=2899)), dict(T=T, hi=hi(d == d, 2027), gates={k: G for k in ('primary', 'expanding')})

@contextlib.contextmanager
def ladders_with_s3(full, fit=True):
    """step s3 as it stands, on the invented tables: every ladder that it asks for is looked up by its arguments. Yields the list of the ladders asked for"""
    asked = []; L = B.ladders_of(True, True)
    def ladder(b, key, share=None, **a): k = next(k for k, v in L.items() if v.get('gate') == share and {x: y for x, y in v.items() if x != 'gate'} == a); asked.append(k); return k
    with mock.patch.object(C, 'engine_input', dict), mock.patch.object(C, 'harvest_inputs', lambda I, fees: full['hi']), mock.patch.object(C, 'Bars', lambda I, hi: None), mock.patch.object(C, 'gates', lambda b, key, budget: (full['gates'], dict(twenty_lots_fit=fit))), mock.patch.object(B, 'share', lambda b, r, gate: gate), mock.patch.object(C, 'ladder', ladder), mock.patch.object(C, 'table', lambda b, k, budget: full['T'][k]): yield asked

def closed(*a, **k): raise AssertionError('an input was opened though S3 is not read')
def vault():
    """S3 stays closed unless the power gate lets an arm in (decision of 2026-12-24)"""
    def step(*arms, soft90=.1, look=False):
        n = []; ctx = ctx_of(B.OPEN, 'step')
        @contextlib.contextmanager
        def opening(what): n.append(what); yield
        with off('step', *arms):
            ctx.s3 = opening; ctx.keys = {a.id: KEY for a in B.arms(ctx)}; ctx.r, full = invented(ctx, soft90)
            if look: full['T']['open'].iloc[1000, 0] += 1
            with ladders_with_s3(full) as asked, contextlib.redirect_stdout(io.StringIO()), (contextlib.nullcontext() if arms else mock.patch.object(C, 'engine_input', closed)): return B.s3(ctx), n, asked
    r, n, asked = step(); check('no arm is tested: the vault is not opened, no input is read, nothing is returned', r == dict(T={}, arms=[]) and not n and not asked, (r, n, asked))
    r, n, asked = step('HV2-soft', soft90=.6); check("a merged 'soft' is not tested either", r['arms'] == [] and not n)
    r, n, asked = step('HV1'); check('one tested arm: one opening, for its own ladder alone', r['arms'] == ['HV1'] and n == ['primary series of HV1'] and set(r['T']) == set(asked) == {'open'} and str(r['T']['open'].index[0].date()) == '2025-12-09' and len(r['T']['open']) == 365, (n, asked))
    r, n, asked = step(*B.ALL); check('all arms tested: their primary series and the cost rule at the 0.25% fee, no reading', n == ['primary series of HV1, HV2-buy, HV2-soft, MV1'] and sorted(asked) == sorted(['open', 'gated', 'soft', 'policy', 'open fee25', 'gated fee25', 'soft fee25']), asked)
    def made(*arms):
        ctx = ctx_of(B.OPEN, 'made')
        with off('made', *arms):
            ctx.keys = {a.id: KEY for a in B.arms(ctx)}; ctx.r, full = invented(ctx)
            with ladders_with_s3(full), mock.patch.object(B, 'bars', lambda ctx, hi: None), mock.patch.object(C, 'skipped', lambda *a: []), mock.patch.object(C, 'episodes', lambda *a: []): return set(B.ladders(ctx)['T'])
    x = made(); check("step 'ladders' makes HV2's ladders at the 0.25% fee for a tested arm of HV2 only", x == set(B.ladders_of(True, True, False)) == made('HV1') and made('HV2-buy') - x == {'gated fee25', 'soft fee25'}, sorted(x))
    check('a value before S3 that changes with the bars of S3 stops the step', 'look-ahead' in (raises(RuntimeError, step, 'HV1', look=True) or ''))
    i = pd.date_range('2025-11-20 00:05', '2026-01-10', freq='5min', tz='UTC'); day, days = E.engine_days(i); m = len(i); b5 = pd.DataFrame({c: np.ones(m) for c in ('open', 'high', 'low', 'close', 'volume')}, index=i); d = pd.DataFrame(dict(close=np.ones(len(days))), index=days); p = os.path.join(bt.folder('cut'), 'I.pkl')
    with open(p, 'wb') as f: pickle.dump(dict(b5=b5, day=day, idx=days, dt=days + pd.Timedelta(days=1), d=d, E0=d.close, size=d.close, vol=d.close, Vd=np.ones(m), quarter=np.ones(m), newday=np.ones(m)), f)
    with mock.patch.object(E, '_input_file', lambda n: p):
        a = C.engine_input(); REG.vault_open('test_hv')
        with lib.s3_reads('test_hv', synthetic_reg=REG): b = C.engine_input()
    end = lambda I: (str(I['b5'].index[-1]), str(I['idx'][-1].date()), len(I['d']) == len(I['idx']) == I['day'][-1] + 1, len(I['b5']) == len(I['day'])); check('the engine input ends with the bar that closes 2025-12-08; only an open vault gives more', end(a) == ('2025-12-09 00:00:00+00:00', '2025-12-08', True, True) and end(b)[1] == '2026-01-09', (end(a), end(b)))
    # the whole program from the register to the files, with the steps before S3 invented: an estimate leaves no trace of S3, a tested arm one line
    def whole(name, *arms):
        kept = {}; fake = lambda k: lambda ctx: (kept.update(zip(('r', 'full'), invented(ctx))), kept['r'][k])[1]
        def nothing(ctx, folder): pass
        nothing.gate_off = arms; W = {name: R.World(nothing, gates=B.gates(B.OPEN))}; b = dataclasses.replace(B.BATCH, steps=[(k, dict(s3=B.s3, tests=B.tests).get(k) or fake(k)) for k, _ in B.BATCH.steps], worlds=W)
        def s3(ctx):
            kept.update(zip(('r', 'full'), invented(ctx)))
            with ladders_with_s3(kept['full']): return B.s3(ctx)
        if arms: b = dataclasses.replace(b, steps=[(k, s3 if k == 's3' else f) for k, f in b.steps])
        with mock.patch.dict(B.WORLDS, W), (contextlib.nullcontext() if arms else mock.patch.object(C, 'engine_input', closed)): c, log = run(b, '--dry', name, '--to', bt.folder('whole'))
        if c: raise RuntimeError(log)
        o = os.path.join(bt.TMP, 'whole', name); q = os.path.join(o, 'state', 'HV', 's3_reads.jsonl'); return c, log, bt.lines(os.path.join(o, 'trials.jsonl')), os.path.exists(q), bt.load(o, 'out', 'HV', 'runtime.json'), bt.load(o, 'out', 'HV', 'gate.json'), pd.read_csv(os.path.join(o, 'out', 'HV', 'HV_estimates.csv')).set_index('arm')
    c, log, L, q, t, g, e = whole('on'); check("the whole run with estimates: no vault_open line, no S3 read in the log of the run, the sentence in the printed log, empty S3 columns", c == 0 and not any('vault' in json.dumps(x) for x in L) and not q and t['s3_reads'] == [] and t['vault_line'] is None and OUT.NO_S3 in log and g['s3_read_for'] == [] and set(OUT.S3_COLUMNS) <= set(e) and e[list(OUT.S3_COLUMNS)].isna().all().all(), log[-600:])
    c, log, L, q, t, g, e = whole('off', *B.ALL); check('and with the power gate off: one vault_open line and one read, and the S3 numbers stand', c == 0 and sum(x.get('kind') == 'vault_open' and x['status'] == 'ran' for x in L) == 1 and [x['step'] for x in t['s3_reads']] == ['s3'] and OUT.NO_S3 not in log and set(e.index[e.S3.notna()]) == set(B.ALL) == set(g['s3_read_for']), log[-600:])

def texts():
    """the whole output on invented daily tables: what a reader sees for estimates, for a merged 'soft', without a lot, and with the power gate off"""
    def world(mv0, soft90=.1, dead=False, arms=(), fit=True, still=False):
        ctx = ctx_of(mv0, 'texts'); ctx.gates = B.gates(mv0, years_removed_intraday=[]); ctx.s3 = lambda what: contextlib.nullcontext()
        with off('texts', *arms):
            ctx.arms = B.arms(ctx); ctx.keys = {a.id: KEY for a in ctx.arms}; ctx.r, full = invented(ctx, soft90, dead, still)
            with ladders_with_s3(full, fit), contextlib.redirect_stdout(io.StringIO()): ctx.r['s3'] = B.s3(ctx)
            ctx.r['tests'] = B.tests(ctx); return ctx, B.finish(ctx, ctx.r)
    def fine(ctx, r): [R.to_bytes(k, x) for k, x in r.files.items()]; [R._outcome_lines(a, r.outcomes[a.id]) for a in ctx.arms]; return set(r.outcomes) == set(ctx.keys) and all(o.status in R.STATUSES for o in r.outcomes.values()) and all(d_['id'].startswith('D-V12-HV-') for d_ in r.deviations)
    c, r = world(B.SHUT); s = r.summary; t = '\n'.join(s); check('estimates: the first line says that they decide nothing, and so does each arm', fine(c, r) and s[0].startswith('ESTIMATES THAT DECIDE NOTHING: HV1, HV2-buy, HV2-soft.') and r.files['HV_RESULTS.txt'].startswith(s[0]) and r.files['HV.json']['read_this_first'] == s[0] and all(any(x.startswith(f'{a}: ESTIMATE ONLY, no power') for x in s) for a in ('HV1', 'HV2-buy', 'HV2-soft')) and 'RULE' not in t and r.gate['decides'] is False and r.gate['proposals'] == [] and r.gate['estimates'] == ['HV1', 'HV2-buy', 'HV2-soft'], s[:3])
    e = pd.DataFrame(r.files['HV_estimates.csv']).set_index('arm'); a = c.r['tests']['st']['HV1']; check('mean and 90% interval at the fixed-b value 1.842, in points a year', abs(e.loc['HV1', 'mean'] - a['mean'] * 36500) < 1e-9 and abs((e.loc['HV1', 'ci90_high'] - e.loc['HV1', 'ci90_low']) / 2 / e.loc['HV1', 'se'] - 1.8419) < 1e-3 and 'fixed-b' in str(r.files['HV_provenance.csv']) and all(o.status == 'ran' for i, o in r.outcomes.items() if i in ('HV1', 'HV2-buy', 'HV2-soft')) and list(e.status[:1]) == ['estimates that decide nothing'])
    f2, line = OUT.f2, lambda i: next(x for x in s if x.startswith(i + ':') or x.startswith(i + ' (')); w = lambda i, h: f"nominal 90% interval {f2(e.loc[i, 'ci90_low'])} to {f2(e.loc[i, 'ci90_high'])}, size-corrected {'95' if h else '90'}% interval {f2(e.loc[i, 'size_corrected_low' + h])} to {f2(e.loc[i, 'size_corrected_high' + h])}"
    check("the first line of every estimate carries both intervals, the nominal one by that name; so do the readings that have a factor and the register's notes", w('HV1', '') in line('HV1') and all(w(i, '_hv_a') in line(i) for i in ('HV2-buy', 'HV2-soft', 'HV2-buy fill 0.10%', 'HV2-soft 85 USD')) and w('HV1 bar twin', '') in line('HV1 bar twin') and all(', no size-corrected one; not centred' in line(i) for i in ('HV1 gated', 'HV2-buy raw')) and all(w(i, h).replace(' interval', '') in r.outcomes[i].note for i, h in (('HV1', ''), ('HV2-buy', '_hv_a'), ('HV2-soft bar twin', '_hv_a'))), line('HV2-buy'))
    bare = [x for x in [*s, *(o.note for o in r.outcomes.values())] if re.search(r'(?<!nominal )(?<!size-corrected )9[05]%( interval)? [+-]\d', x)]; check('no interval stands anywhere without its name', not bare and 'quote this one first' in t, bare[:2])
    k = c.r['inputs']['gates']['primary']; k = (k.gated == 0)[C.scored(k.index)]; n = [int(k[:'2021'].sum()), int(k['2022':].sum())]; q = [x for x in s if x.startswith('  size-corrected interval from out/L2C.json')]
    check("the line that names the factors' source shows the closed days of the gate beside L2's grid", len(q) == 3 and all(f"closed on {n[0] / 1461:.0%} of the days of S1i ({n[0]} of 1461) and {n[1] / 1438:.0%} of the days of S2 ({n[1]} of 1438); L2's worlds: 10%, 25%, 50%; inside their range" in x and 'kappa 1.4' in x for x in q[1:]) and 'low side kappa 1.562 (PW cell' in q[0] and 'high side kappa 5.719 (PW cell' in q[0] and 'gate was closed' not in q[0] and abs(e.loc['HV2-buy expanding', 'gate_closed_share_S2'] - n[1] / 1438) < 1e-12, q)
    l2 = OUT.L2(ctx_of(B.SHUT), CEN); z = lambda *v: l2.closed(dict(closed=v, days_S1i=1461, days_S2=1438)); check('and says so when the real share lies outside of it', z(0, 480).endswith('outside their range in S1i') and z(1079, 1113).endswith('outside their range in S1i and S2') and '74% of the days of S1i' in z(1079, 1113) and z(292, 719).endswith('inside their range in both windows'), z(1079, 1113))
    check('days that matter are printed for HV1 and for HV2', all(f"days that matter S1i {c.r['tests']['st'][i]['matter_S1i']}, S2 {c.r['tests']['st'][i]['matter_S2']}" in s[s.index(line(i)) + 1] for i in ('HV1', 'HV2-buy', 'HV2-soft')))
    check('S3 is not read for estimates: one sentence, empty columns, no number, no discount, no choice of 2026 in the walk', [x for x in s if 'S3' in x] == [OUT.NO_S3 + '. The last engine day of every step is 2025-12-08, the last bar closes 2025-12-09 00:00 UTC'] and set(OUT.S3_COLUMNS) <= set(e) and e[list(OUT.S3_COLUMNS)].isna().all().all() and 'discount' not in str(r.files['HV_provenance.csv']) + json.dumps(R.clean(r.files['HV.json'])) and {x['january'] for x in r.files['HV_walk.csv']} == set(range(2014, 2026)) and r.files['HV.json']['s3'] == dict(read_for=[], note=OUT.NO_S3))
    check('an estimate has no series at the 0.25% fee, for which 2.9 has no key', 'HV2 at the 0.25% fee: not computed' in t and '  at the 0.25% fee' not in t and r.files['HV.json']['hv2_at_the_0_25_fee'] == {} and not {'gated fee25', 'soft fee25'} & {x['ladder'] for x in r.files['HV_lots.csv']} and 'fee25' not in c.r['tests']['st']['HV2-buy'])
    dv = {x['id']: x['what'] + '. ' + x['why'] for x in r.deviations}; check('the deviations name the series without a mean of their own; k121 is not one of them, and the primary ladder borrows its mean', set(dv) == {'D-V12-HV-1', 'D-V12-HV-2'} and 'k121' not in ''.join(dv.values()) and 'expanding record are centred' in dv['D-V12-HV-2'] and 'the primary ladder too, comes from worlds' in dv['D-V12-HV-2'] and 'cost rule' not in dv['D-V12-HV-2'] and 'HV1 k121 has the k, m, widen of those worlds' in t and 'D-V12-HV-2' in e.loc['HV2-buy expanding', 'centre'] and 'D-V12-HV-2' not in e.loc['HV1 k121', 'centre'])
    check('MV1 is named as not run; the lot counts of the small accounts, the floors, the fixed-fraction line and the missing 24-hour band', t.count('; N S1i 20 to 20 lots, median 20; N S2 20 to 20 lots, median 20') == 6 and 'MV1 is not run' in t and '0.3% at the 0% fee, 0.8% at the 0.25% fee' in t and '1.4 CAGR points' in t and 'no 24-hour band' in t and 'worlds of a cell have a test' in t and 'proxy validated' in t)
    x = e.loc['HV2-buy']; k = J['matched_statistics']['hv2_buy|day']['readings_not_registered'][C2.DAYS.format(30)]; check('the size-corrected interval turns the critical values round: the upper one gives the lower end', abs(x.size_corrected_low_hv_a - (x['mean'] - k['corrected_high'] * x.se)) < 1e-9 and abs(x.size_corrected_high_hv_a - (x['mean'] - k['corrected_low'] * x.se)) < 1e-9)
    check('no order and no minute is in a file, and all of it is plain English', max(len(v) for v in r.files.values() if isinstance(v, list)) < 400 and all(R.to_bytes(k, v).isascii() for k, v in r.files.items()))
    c, r = world(B.SHUT, soft90=.6); o = r.outcomes; soft = [v for i, v in o.items() if i.startswith('HV2-soft')]; check("'soft' merged: its 14 keys are archived with the registered sentence, the others run", fine(c, r) and len(soft) == 14 and all(v.status == 'archived' and v.note == 'not run: identical to buy at this size' for v in soft) and o['HV2-buy'].status == 'ran' and r.gate['outcomes']['HV2-soft'] == 'Not run' and 'identical to' in '\n'.join(r.summary))
    check('a merged arm is no estimate, neither in the first line nor in gate.json', r.summary[0].startswith('ESTIMATES THAT DECIDE NOTHING: HV1, HV2-buy. ') and r.gate['estimates'] == ['HV1', 'HV2-buy'], (r.summary[0], r.gate['estimates']))
    c, r = world(B.OPEN, dead=True); check('no lot on more than half of the days: not applicable; MV1 opened gives its five lines', fine(c, r) and r.outcomes['HV1'].status == 'not applicable' and any(x.startswith('MV1: ESTIMATE ONLY') and ', no size-corrected one at the sleeve' in x for x in r.summary) and len(r.outcomes) == 52 and 'MV1 is not run' not in '\n'.join(r.summary) and r.summary[0].startswith('ESTIMATES THAT DECIDE NOTHING: HV1, HV2-buy, HV2-soft, MV1.'))
    c, r = world(B.SHUT, still=True); t = '\n'.join(r.summary); e = pd.DataFrame(r.files['HV_estimates.csv']).set_index('arm'); check('series that do not move: no t, no interval, no test, no side', fine(c, r) and 'HV1: ESTIMATE ONLY, no power (L2 power gate); not tested: the two series do not differ.' in t and r.outcomes['HV1'].t is None and pd.isna(e.loc['HV1', 'ci90_low']) and 'no interval (no variation)' in t and 'the estimate lies on no side: the two series do not differ' in t)
    y = pd.Series(1e-4, index=pd.date_range('2018-01-01', '2025-12-08', tz='UTC')); s = C.stat(y, KEY); check('a series that differs by the same amount every day has no test either, and the words say which case it is', s['se'] == 0 and [C.no_test(s), C.no_test(s, 30), C.no_test(C.stat(0 * y, KEY)), C.no_test(C.stat(0 * y, KEY), 30)] == ['the difference does not vary'] * 2 + ['the two series do not differ', 'fewer than 30 days that matter'] and OUT.interval(1e-4, 0., 2.) == 'no interval (no variation)' and OUT.interval(0., 1e-4, 2.) == 'nominal 90% interval -7.30 to +7.30')
    c, r = world(B.OPEN, arms=B.ALL); t = '\n'.join(r.summary); e = pd.DataFrame(r.files['HV_estimates.csv']).set_index('arm'); check('the power gate off is named as a dry world and never as an estimate or a result', fine(c, r) and r.summary[0].startswith('DRY WORLD WITH THE POWER GATE OFF') and 'ESTIMATE ONLY' not in t and r.gate['decides'] is True and set(r.gate['outcomes']) == set(B.ALL) and r.gate['estimates'] == [])
    check('every S3 number stands beside the discount and is called harvest-informed; S3 only for the primary series; the cost rule at 0.25% is printed and named as a borrowed centre', t.count('beside the discount 3.680 (3.864 with Newey-West); S3 is harvest-informed') == 4 and t.count('t of what lies beyond the zero-skill range') == 4 and set(e.index[e.S3.notna()]) == set(B.ALL) and list(e.S3_discount_t.dropna().round(3).unique()) == [3.68] and t.count('  at the 0.25% fee') == 2 and set(r.files['HV.json']['hv2_at_the_0_25_fee']) == {'HV2-buy', 'HV2-soft'} and "cost rule at 0.25%" in r.deviations[1]['what'] and OUT.NO_S3 not in t and 'HV2 at the 0.25% fee: not computed' not in t and 'discount' in str(r.files['HV_provenance.csv']))
    c, r = world(B.SHUT, soft90=.6, fit=False, arms=('HV1',)); t = '\n'.join(r.summary); e = pd.DataFrame(r.files['HV_estimates.csv']).set_index('arm'); check('one tested arm beside an estimate: S3 for the tested one alone; the reference that does not fit in S3 is named', fine(c, r) and list(e.index[e.S3.notna()]) == ['HV1'] and 'S3 was read for the primary series of HV1 alone' in t and 'HV2-buy: ESTIMATE ONLY' in t and 'no longer holds the exchange minimum' in t and '  at the 0.25% fee' not in t and r.gate['estimates'] == ['HV2-buy'] and r.gate['s3_read_for'] == ['HV1'])

def refusals():
    TR.__exit__(); c, s = run(B.BATCH, '--dry', 'TF0-failed', '--to', bt.folder('dry')); o = os.path.join(bt.TMP, 'dry', 'TF0-failed'); L = bt.lines(os.path.join(o, 'trials.jsonl')); check('TF0 failed: all keys registered and archived, nothing computed', c == 0 and 'data defect' in s and len({r['key'] for r in L}) == 47 and sum(r['status'] == 'archived' for r in L) == 47, s[-200:])
    h = bt.folder('home'); c, s = run(B.BATCH, home=h); check('a real run without its permission file is refused', c == 2 and 'run_ok_HV.json' in s, s[-300:]); bt.run_ok(B.BATCH, h); c, s = run(B.BATCH, home=h); check('and without a complete TF0 and MV0 too; nothing was registered', c == 2 and 'HV runs after TF0' in s and not os.path.exists(os.path.join(h, 'trials.jsonl')) and not os.path.exists(os.path.join(h, 'out', 'trials.jsonl')), s[-300:])
    f = set(R.code_hashes(B.__file__)); check('the permission file has to name all the code of the batch', {'b_hv.py', 'b_hv_core.py', 'b_hv_out.py', 'b_mv0.py', 'l2_c1_harvest.py', 'l2_c2_harvest.py', 'v12_worlds.py', 'lib_engine.py'} <= f, sorted(f)); [lib.audit_raw_calls(os.path.join(bt.R12, x), force=True) for x in ('b_hv.py', 'b_hv_core.py', 'b_hv_out.py')]
    check('S3 may be read in one step only', B.BATCH.s3 == ('s3',) and [k for k, _ in B.BATCH.steps] == ['inputs', 'ladders', 'account', 's3', 'tests'] and B.BATCH.needs == ('TF0', 'MV0'))

for g in (kernel, volume, series, clock, quotes, gate, closed_gate, frozen, rules, arms, sources, money, vault, texts, refusals):
    if not sys.argv[1:] or g.__name__ in sys.argv[1:]: group(g)                       # a group's name runs that group alone
bt.end()
