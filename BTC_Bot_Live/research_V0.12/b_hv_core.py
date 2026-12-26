"""research_V0.12 batch HV: the ladders of PREREG.md section 7 on real bars, the reconstructed R3 gate, the daily series that are scored, and the
rules (used by b_hv.py alone).

What is reused and what is new. The ladder is lib_engine.harvest_port; returns, matched excess and the gate are lib's (sleeve_returns, matched_excess,
r3_record, r3_gate_series, r3_size_share); centres, factors and the p-values of the rules are L2's (l2_c2_harvest, l2_c1_stats). New here, each
tested against the L2 function where both apply (tests_b/test_hv.py): the frozen harvest's inputs on real bars (meta gate, yearly k, m, widen), the
measured half-spread per bar, the bar-level twin and the time-weighted exposure from the port's event log, and the verdicts with every outcome
of sections 6 and 7.

Clock. Everything that a bar uses was known at the close of the engine day before. The bar stamped 00:00 closes its engine day, so it still uses the
volatility, the meta gate and the R3 state of the close before (as l2_c1_harvest does; the frozen backtest gives that one bar the new values)."""
import sys; sys.dont_write_bytecode = True
import math, os, pickle

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib, lib_engine as E, lib_stats as LS
import l2_c1_harvest as H1, l2_c1_stats as S, l2_c2_harvest as C2

T = lib.T; PT = C2.PT                                             # a daily mean x PT = points a year at the sleeve
A, SPLIT, Z = lib.S1I[0], lib.S2[0], lib.S2[1]; S3A, S3Z = lib.S3; Y20 = T('2020-01-01'); LADDER0 = '2014-01-01'
FEE25, COST, HALF = C2.FEE25, H1.COST, H1.HALF; STALE_MIN = 15; CEX0 = '2024-09-30'
FILLS = {f[0]: (f[1], f[2]) for f in H1.FILLS[:5]}                # name -> (trade-through, rest memory)
FILL4 = C2.FILL4; DAYS_MIN = 30; HORIZONS = (('1d', 1), ('1w', 7), ('1M', 30))
WINDOWS = {'S1i': (A, SPLIT - pd.Timedelta(days=1)), 'S2': (SPLIT, Z), 'S1i+S2': (A, Z)}
def floor_of(fee): return 2 * fee + .003                          # the stage-0 floor; slippage is no fee


# ------------------------------------------------------------------ inputs
def engine_input():
    """the frozen build's I (5-minute bars of the store's minutes, daily bars, volatility): up to 2026-12-08 where S3 may be read, else cut at the close
    of 2025-12-08 before anything is computed from it. The file is one pickle, so its S3 rows pass through memory on the way; no step is handed one"""
    p = E._input_file('I.pkl')
    with open(p, 'rb') as f: I = pickle.load(f)
    none = pd.DataFrame(dict(t0=np.zeros(0, np.int64), t1=np.zeros(0, np.int64))); I = E.cut_inputs(I, none, {}, lib.LAST_FULL if lib.s3_allowed(p) else Z)[0]
    d = np.diff(np.asarray(lib.epoch_day(I['idx']))); k = np.asarray(I['idx'] >= T(LADDER0))[1:]
    if not (d[k] == 1).all(): raise RuntimeError('a day without a bar since 2014: the gate and the daily series need every engine close')
    return I

def bars_differ(b5):
    """(bars of b5 that differ from the 5-minute bars of the store's minutes, bars compared): element 1 of section 7, up to 2025-12-08 23:55, in parts of a year"""
    M = E.W7.V.M; end = lib.S3_DAY; a = int(lib.epoch_day(b5.index[0])); bad = n = 0; stamp = lambda d: pd.Timestamp(int(d) * 86400, unit='s', tz='UTC')
    while a < end:
        z = min(a + 365, end); m = lib.minutes(a, min(z + 1, end)); x = M.bars(m[['open', 'high', 'low', 'close', 'volume']], '5min')
        w = lambda i: (i > stamp(a)) & (i <= stamp(z) if z < end else i < stamp(z)); x, y = x[w(x.index)], b5[w(b5.index)]; n += len(y); a = z
        if not x.index.equals(y.index): bad += abs(len(x) - len(y)) + 1; continue
        same = np.isclose(x.volume, y.volume, rtol=1e-9, atol=1e-12)
        for c in ('open', 'high', 'low', 'close'): same &= x[c].to_numpy() == y[c].to_numpy()
        bad += int((~same).sum())
    return bad, n

def harvest_inputs(I, fees):
    """what the frozen rule knows at each engine close: the volatility and the meta gate (threshold 0.8, refitted each quarter) by day, and k, m, widen that
    harvest_walk chose each January from the years before, per fee (cash 500, cap 0.1), as app/engine.py's harvest_params calls them. The walk
    itself runs on the frozen per-bar convention, so its choices are the live ones"""
    M = E.W7.V.M; d, idx, b5 = I['d'], I['idx'], I['b5']; dt = idx + pd.Timedelta(days=1); p = os.path.join(lib.FROZEN, 'cm_btc.csv')
    cm = pd.read_csv(p, parse_dates=['time']).set_index('time'); cm.index = cm.index.tz_localize('UTC'); cm = lib.s3_cut(cm, 'Coin Metrics', src=(p,))
    pre = cm.PriceUSD.dropna(); pre = pre[pre.index < idx[0]]; F = M.features(pd.concat([pre, d.close]), pd.concat([pd.Series(np.nan, index=pre.index), d.volume]), cm)
    g = M.meta_gate(d, F, idx[0].strftime('%Y-%m-%d'), .8); vol = np.log(d.close).diff().rolling(30, min_periods=30).std(); may = d.close / d.close.rolling(200, min_periods=200).mean()
    ff = lambda x: pd.Series(np.asarray(x), index=dt).reindex(b5.index, method='ffill').values; ch = {}
    for fee in fees: ch[fee] = [(int(y), float(k), float(m), float(w)) for y, k, m, _, w in M.harvest_walk(b5, ff(vol), ff(may), np.asarray(I['day']), len(idx), 500., fee, .1, b5.index[-1])[1]]
    return dict(vol=vol.to_numpy(float), meta=g.to_numpy(bool), choices=ch)

def half_spread(idx):
    """the half-spread per bar for the taker branch (element 6): CEX.IO's, measured at the last minute stamped at or before the close of the bar before,
    where that quote is under 15 minutes old and moved within 15 minutes (TF0.5); else 2.2 bp. Returns (values, measured?)"""
    out = np.full(len(idx), HALF); hit = np.zeros(len(idx), bool); a = max(int(lib.epoch_day(idx[0])), lib._day(CEX0)); z = int(lib.epoch_day(idx[-1] - pd.Timedelta(minutes=5))) + 1
    if z <= a: return out, hit
    q = lib.cex_quotes(a, z); q = q[(q.stale_min < STALE_MIN) & (q.half_spread >= 0)]
    if not len(q): return out, hit
    t = lib.epoch_min(idx) - 5; e = lib.epoch_min(q.index); j = np.searchsorted(e, t, side='right') - 1; hit = (j >= 0) & (t - e[np.maximum(j, 0)] < STALE_MIN); out[hit] = q.half_spread.to_numpy()[j[hit]]
    return out, hit

class Bars:
    """the per-bar inputs of the ladders. A daily value v[d] (known at the close of d) acts on the bars of engine day d + 1"""
    def __init__(self, I, hi):
        self.b5 = I['b5']; self.idx = E.utc_index(self.b5.index); self.day = np.asarray(I['day']); self.days = pd.DatetimeIndex(I['idx']); self.close = I['d'].close; self.hi = hi
        self.C = self.b5.close.to_numpy(float); self.half, self.measured = half_spread(self.idx); self.vol = self.lag(hi['vol'], np.nan); self.meta = self.lag(hi['meta'], True); self.k = {}
        for fee, ch in hi['choices'].items():
            v = [np.full(len(self.C), float(E.W7.V.M.DEFAULT[j])) for j in (0, 1, 3)]
            for y, *x in ch:
                c = int(np.searchsorted(self.idx, T(f'{y}-01-01')))
                for a, b in zip(v, x): a[c:] = b
            self.k[fee] = v
    def lag(self, v, first): v = np.asarray(v); return np.where(self.day > 0, v[np.maximum(self.day - 1, 0)], first)
    def of_day(self, s):
        """a value per calendar day (a Series by day: the state in force on that day) on its bars; 1 before the series starts"""
        x = s.reindex(self.days).to_numpy(float); return np.where(np.isfinite(x), x, 1.)[self.day]

def ladder(B, key, fill='p05', size=1000, fee=0., share=None, fixed=False, floor=None):
    """one ladder of the shared construction from 2014-01-01: budget size / 2, N by the lot rule, 2 bp a side on every fill on top of the fee"""
    eps, rest = FILLS[fill]; kw = dict(k5=1., m5=2., w5=1.) if fixed else dict(zip(('k5', 'm5', 'w5'), B.k[fee]))
    return E.harvest_port(B.b5, B.vol, gate5=B.meta, budget=size / 2., fee_m=fee + COST, half5=B.half, size5=share, eps=eps, floor=floor_of(fee) if floor is None else floor, rest=rest, start=LADDER0, key=key, **kw)


# ------------------------------------------------------------------ the R3 gate
def reference(B, key, budget=None):
    """the always-buying reference ladder with N fixed at 20 and the 0.25% fee alone (HV-B); its budget is R3's own 1,000 USD, doubled until a twentieth
    of its value holds the exchange minimum at every close. S3 may not choose it (the volume cap makes a record depend on the budget): the S3 step hands over the
    budget found without S3. Returns (the ladder, the budget, whether 20 lots fit at every close)"""
    b = budget or 1000.
    while True:
        r = E.harvest_port(B.b5, B.vol, gate5=B.meta, budget=b, fee_m=FEE25, half5=B.half, eps=FILLS['p05'][0], floor=floor_of(FEE25), nrule=0, Nfix=20, start=LADDER0, key=key, k5=B.k[FEE25][0], m5=B.k[FEE25][1], w5=B.k[FEE25][2])
        d = r['daily']; c = B.close.reindex(d.index).to_numpy(float); fits = bool((d.value.to_numpy() / 20 >= np.maximum(10., .00026 * c) * 1.02).all())
        if fits or budget: return r, b, fits
        b *= 2
        if b > 1e9: raise RuntimeError('the reference ladder never holds 20 lots of the minimum')

def gates(B, key, budget=None):
    """the gate's state for every day from 2014-01-01 under both record windows (primary: the last 1,773 days; reading: expanding), with the lot share of
    'gated' and 'soft' on that day, and the budget and lot counts of the reference ladder"""
    r, budget, fits = reference(B, key, budget); rec = lib.r3_record(r['lots'], r['daily'].value, B.close, fee=FEE25, start=LADDER0); days = B.days[B.days >= T(LADDER0)]; out = {}
    for name, x in (('primary', False), ('expanding', True)):
        g = lib.r3_gate_series(rec, days, expanding=x)
        for v in ('gated', 'soft'): g[v] = [lib.r3_size_share(v, None if p is None else bool(p), None if t is None or t != t else float(t)) for p, t in zip(g.passed, g.t)]
        out[name] = g[['passed', 't', 'n', 'branch2', 'gated', 'soft']]
    return out, dict(budget_usd=budget, twenty_lots_fit=fits, lots=len(r['lots']), lots_closed=int(r['lots'].closed.sum()))


# ------------------------------------------------------------------ the daily series
def table(B, r, budget):
    """per engine day of a ladder: value, lots value, N, counts, the flow-neutral return r, the BTC share e_prev of the close before, x (the daily match), xb
    (the bar-level match: the twin holds the share of the close of the bar before) and e_tw (the time-weighted mean share of the day)"""
    s, e = r['s'], r['e']; ev, lots = r['events'], r['lots']; n = e - s; i = ev.bar.to_numpy(np.int64) - s; sd = ev.side.to_numpy(float); at = lambda j, w: np.cumsum(np.bincount(j, weights=w, minlength=n))
    qty = at(i, sd * ev.q.to_numpy()); cash = budget + at(i, -sd * ev.usd.to_numpy()); cl = lots[lots.closed]; held = at(lots.bar0.to_numpy(np.int64) - s, np.ones(len(lots))) - at(cl.bar1.to_numpy(np.int64) - s, np.ones(len(cl)))
    C = B.C[s:e]; lv = np.where(held > 0, qty * C, 0.); w = lv / (cash + lv); f = np.r_[1., 1. + w[:-1] * (C[1:] / C[:-1] - 1.)]; dt = np.r_[5., np.diff(lib.epoch_min(B.idx[s:e]))]
    day = r['day'][s:e]; st = np.flatnonzero(np.r_[True, day[1:] != day[:-1]]); twin = np.multiply.reduceat(f, st); tw = np.add.reduceat(np.r_[0., w[:-1]] * dt, st) / np.add.reduceat(dt, st)
    D = r['daily']; q = lib.sleeve_returns(D.value, D.lots_value, B.close.reindex(D.index)); a = 1. + q.r.to_numpy(); xb = np.where((D.buys + D.sells + D.capped).to_numpy()[1:] > 0, a - twin[1:], 0.); xb[np.abs(xb) < C2.DUST] = 0.
    if len(twin) != len(D) or not np.allclose(cash[np.r_[st[1:], n] - 1] + lv[np.r_[st[1:], n] - 1], D.value, rtol=1e-9): raise RuntimeError('the event log does not give the daily values of the ladder')
    return D.iloc[1:][['value', 'lots_value', 'N', 'open', 'buys', 'sells', 'taker', 'capped']].join(q[['r', 'e_prev', 'r_btc', 'x']]).assign(xb=xb, e_tw=tw[1:], N_first=D.N.to_numpy()[:-1])

def difference(kind, a, b=None, how='day'):
    """a scored daily series: hv1 = the ladder less its twin; hv2 = a variant less 'gated', both less their twins; mv1 = the difference of the returns"""
    if kind == 'hv1': y = {'day': a.x, 'bar': a.xb, 'time': a.r - a.e_tw * a.r_btc, 'hold': a.r - a.r_btc}[how]
    elif how == 'day': y = lib.matched_excess(a, b)
    else: y = a.xb - b.xb if how == 'bar' else a.r - b.r
    return y.where(~(y.abs() < C2.DUST), 0.)


# ------------------------------------------------------------------ statistics
def scored(index, removed=()): return np.asarray((index >= A) & (index <= Z) & ~index.year.isin([int(y) for y in removed]))

def stat(y, key, removed=(), s3=None, start=A):
    """the numbers that the rules and the tables use, as daily means: the fixed-b HAC mean over S1i and S2 pooled, the windows' means, the days that differ and the days that
    matter (at least 2e-5 of the sleeve). s3: the same series over S3"""
    k = scored(y.index, removed) & np.asarray(y.index >= start); z = y[k]; f = LS.fixedb_t(z.to_numpy(), key=key); late = np.asarray(z.index >= SPLIT); ok = f['se'] > 0 and not f['constant'] and not f['var_floor']; o = dict(days=len(z), mean=f['mean'], se=f['se'] if ok else 0., sd=float(z.std(ddof=1)))
    for w, m in (('S1i', ~late), ('S2', late)): x = z[m]; o.update({w: float(x.mean()) if len(x) else math.nan, f'days_{w}': len(x), f'differ_{w}': int((x != 0).sum()), f'matter_{w}': int((x.abs() >= H1.MATTER).sum())})
    x = z[np.asarray(z.index >= Y20)]; o['from_2020'] = float(x.mean()); o['by_year'] = {int(j): (float(g.mean()), len(g)) for j, g in z.groupby(z.index.year)}
    if s3 is not None: x = s3[(s3.index >= S3A) & (s3.index <= S3Z)]; g = LS.fixedb_t(x.to_numpy(), key=key); o.update(S3=float(x.mean()), S3_se=g['se'] if g['se'] > 0 and not g['constant'] and not g['var_floor'] else 0., days_S3=len(x), differ_S3=int((x != 0).sum()))
    return o

def nearest(mean, lo, hi):
    """a mean less the nearer end of the zero-skill range; 0 inside it"""
    return mean - hi if mean > hi else mean - lo if mean < lo else 0.

def t_of(mean, se): return mean / se if se > 0 else math.nan

def no_test(s, days=0):
    """why a series has no test, in words; '' when it has one. days: the least number of days that matter in each window (HV-a, HV2 only)"""
    if min(s['matter_S1i'], s['matter_S2']) < days: return f'fewer than {days} days that matter'
    return '' if s['se'] > 0 else 'the two series do not differ' if s['differ_S1i'] + s['differ_S2'] == 0 else 'the difference does not vary'


# ------------------------------------------------------------------ the rules (used only when L2's power gate lets an arm in)
def holm(p, fam, arm): return float(S.holm_rows(np.array([[p[a] for a in fam]]))[0, list(fam).index(arm)])
def pu(t): return float(S.p_upper(t))

def p_hv1(s, c): lo = c.mu('hv1')[0]; return pu(-(s['mean'] - lo) / s['se'] / c.kappa('hv1')) if s['se'] > 0 else 1.
def hv2_valid(s, closed, days): return s['se'] > 0 and min(closed) > 0 and min(s['matter_S1i'], s['matter_S2']) >= days
def p_hv2(s, name, c, closed, days): t, p, side = C2.two_sided(s['mean'], s['se'], *c.mu(name), c.kappa(name, days=days), hv2_valid(s, closed, days)); return float(t), float(p), int(side)
def p_mv1(s, c): p, side = C2.beyond_margin(np.float64(s['mean']), np.float64(s['se']), *c.mu('mv1', match='raw')); return float(p), int(side)

def sides(s, lo, hi): return [int(np.sign(nearest(s[w], lo, hi))) for w in ('S1i', 'S2')]

def rule_hv1(s, curve, c, p, fam, sp, dead):
    """HV1's outcome (section 7). curve: mean less its own most negative centre for the 8 cells of the specification curve; p: the family's p-values; sp: S-P's list; dead: the
    window whose days with N = 0 are more than half, or None"""
    lo, hi = c.mu('hv1'); k = c.kappa('hv1'); kh = float(c.m['hv1|day']['kappa_high'])
    if dead: return 'Not applicable', f'no lot can be placed on more than half of the days of {dead}', {}
    if not s['se'] > 0: return 'No evidence', 'not tested: ' + no_test(s), {}
    t, u = (s['mean'] - lo) / s['se'], (s['mean'] - hi) / s['se']; share = float(np.mean([x < 0 for x in curve]))
    q = dict(t=t, needs=-c.bar * k, bar=t <= -c.bar * k, holm=holm(p, fam, 'HV1') <= C2.ALPHA, s_p=holm(p, sp, 'HV1') <= C2.ALPHA, windows=s['S1i'] < lo and s['S2'] < lo, s3=s['S3'] < lo, curve=share >= .70)
    if all(q[x] for x in ('bar', 'holm', 's_p', 'windows', 's3', 'curve')): return 'Drag', 'every part of the rule holds', q
    if u >= c.bar * kh and s['S1i'] > hi and s['S2'] > hi and s['S3'] > hi: return 'Positive', 'reported only; any raise waits for the forward vault', dict(q, t_positive=u)
    a = sides(s, lo, hi); why = 'the rule fails on: ' + ', '.join(x for x in ('bar', 'holm', 's_p', 'windows', 's3', 'curve') if not q[x])
    return ('Inconclusive', 'S1i and S2 lie on opposite sides of the zero-skill mean; ' + why, q) if a[0] * a[1] < 0 else ('No evidence', "not distinguishable from 0 at this design's resolution; " + why, q)

def rule_hv2(arm, s, f, c, p, p25, fam, closed, days=DAYS_MIN):
    """an HV2 arm's outcome: s at the primary cost, f at the 0.25% fee; p, p25 the family's p-values with both HV2 arms at the primary cost and at 0.25%"""
    name = 'hv2_buy' if arm == 'HV2-buy' else 'hv2_soft'; lo, hi = c.mu(name)
    if min(closed) == 0: return 'Not applicable', 'the reconstructed gate never closes in ' + ' or '.join(w for w, n in zip(('S1i', 'S2'), closed) if n == 0), {}
    if not hv2_valid(s, closed, days): return 'Not tested', no_test(s, days), {}
    def part(s, p):
        t, _, side = p_hv2(s, name, c, closed, days); ctr = hi if side > 0 else lo
        return side, dict(t=t, needs=side * C2.of_side(c.kappa(name, days=days), side) * S.cv(.975), holm=side != 0 and holm(p, fam, arm) <= C2.ALPHA, windows=side != 0 and all(side * (s[w] - ctr) > 0 for w in ('S1i', 'S2')), s3=side != 0 and (s['differ_S3'] == 0 or side * (s['S3'] - ctr) > 0))
    side, q = part(s, p); side25, q25 = part(f, p25); cost = side25 == side and q25['holm'] and q25['windows'] and q25['s3']; q = dict(q, side=side, cost_rule=cost, at_0_25=q25)
    bad = [x for x in ('holm', 'windows', 's3', 'cost_rule') if not q[x]]
    return ('Neither', 'the rule fails on: ' + ', '.join(bad), q) if bad else ('Costs' if side > 0 else 'Saves', 'every part of the rule holds', q)

def rule_mv1(s, c, p, fam):
    """MV1's outcome (section 6): equivalence outside Holm, 'different' inside the family's and S-P's Holm"""
    lo, hi = c.mu('mv1', match='raw'); cv = S.cv(.95); same = s['mean'] - lo + C2.MARGIN - cv * s['se'] >= 0 and s['mean'] - hi - C2.MARGIN + cv * s['se'] <= 0; pv, side = p_mv1(s, c); ctr = hi if side > 0 else lo
    q = dict(p_different=pv, side=side, equivalent=same, holm=holm(p, fam, 'MV1') <= C2.ALPHA, s_p=holm(p, ('HV1', 'MV1'), 'MV1') <= C2.ALPHA if 'HV1' in fam else pv <= C2.ALPHA, windows=side != 0 and all(side * (s[w] - ctr) > 0 for w in ('S1i', 'S2')), s3=side != 0 and side * (s['S3'] - ctr) > 0)
    if same: return 'Equivalent', 'the choice changes nothing measurable: the 90% interval lies inside 1 point a year', q
    if all(q[x] for x in ('holm', 's_p', 'windows', 's3')): return ('Different, policy ahead' if side > 0 else 'Different, stage 0 ahead'), 'every part of the rule holds', q
    return 'Inconclusive', 'neither equivalent nor different; the rule fails on: ' + ', '.join(x for x in ('holm', 's_p', 'windows', 's3') if not q[x]), q


# ------------------------------------------------------------------ descriptive: the closed gate
def runs(x):
    """[(first, last)] positions of the runs of True"""
    d = np.diff(np.r_[0, np.asarray(x, np.int8), 0]); return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1) - 1))

def episodes(g, a, b):
    """per closed-gate episode with a scored day: its days, the returns of the variant and of 'gated' over its scored days, the matched excess and what it adds up to until the
    next episode starts (points of the sleeve). No return of BTC: for an episode of one day it would be a market return on a named day"""
    d = a.index[scored(a.index)]; c = g.gated.reindex(d).to_numpy() == 0; a, b = a.loc[d], b.loc[d]; m = lib.matched_excess(a, b).to_numpy(); R = runs(c); out = []; tot = lambda x: float(np.prod(1. + x) - 1.) * 100
    for j, (i, k) in enumerate(R):
        s = slice(i, k + 1); z = R[j + 1][0] if j + 1 < len(R) else len(d)
        out.append(dict(first_day=str(d[i].date()), last_day=str(d[k].date()), days=k - i + 1, window='S1i' if d[i] < SPLIT else 'S2', buys=int(a.buys.to_numpy()[s].sum()), variant_pct=tot(a.r.to_numpy()[s]), gated_pct=tot(b.r.to_numpy()[s]),
                        matched_excess_points=float(m[s].sum() * 100), matched_excess_to_the_next_episode_points=float(m[i:z].sum() * 100)))
    return out

def skipped(B, r, g):
    """the buys that a variant made on closed days (the buys that the gate skips), by window: count and money, their mark 1d, 1w and 1M later, and the result at the lot's own target.
    A mark carries the buying cost only. A date behind the last bar is unknown, not a loss"""
    L = r['lots']; c = g.gated.reindex(pd.DatetimeIndex(L.day0)).to_numpy() == 0; L = L[c & scored(pd.DatetimeIndex(L.day0))]; out = []; idx = B.idx; ret = {}
    t0 = pd.DatetimeIndex(L.t0); cost = (L.spent / L.q).to_numpy(float)
    for h, n in HORIZONS: t = t0 + pd.Timedelta(days=n); j = np.searchsorted(idx, t, side='right') - 1; ret[h] = np.where(np.asarray(t <= idx[-1]), B.C[j] / cost - 1., np.nan)
    shut = L.closed.to_numpy(bool); ret['lot close'] = np.where(shut, (L.got / L.spent).to_numpy(float) - 1., np.nan); mark = B.C[-1] / cost - 1.
    for w, (a, z) in WINDOWS.items():
        k = np.asarray((pd.DatetimeIndex(L.day0) >= a) & (pd.DatetimeIndex(L.day0) <= z)); usd = L.spent.to_numpy(float)[k]
        for h, x in ret.items():
            x = x[k]; f = np.isfinite(x); o = dict(horizon=h, window=w, buys=int(k.sum()), known=int(f.sum()), spent_usd=float(usd.sum()), mean_pct=float(x[f].mean() * 100) if f.any() else None, median_pct=float(np.median(x[f]) * 100) if f.any() else None, share_positive=float((x[f] > 0).mean()) if f.any() else None, sum_usd=float((x[f] * usd[f]).sum()))
            if h == 'lot close': u = k & ~shut; o.update(still_open=int(u.sum()), open_mark_mean_pct=float(mark[u].mean() * 100) if u.any() else None, open_mark_usd=float((mark[u] * L.spent.to_numpy(float)[u]).sum()))
            out.append(o)
    return out

def risk(r):
    """CAGR, largest fall and the mean of the worst 5% of days of a daily return series, in percent"""
    v = np.cumprod(1. + r); k = max(1, int(math.ceil(.05 * len(r)))); return dict(cagr_pct=float(v[-1] ** (365. / len(r)) - 1) * 100, max_drawdown_pct=float((v / np.maximum.accumulate(np.r_[1., v])[1:] - 1).min()) * 100, cvar5_day_pct=float(np.sort(r)[:k].mean()) * 100)
