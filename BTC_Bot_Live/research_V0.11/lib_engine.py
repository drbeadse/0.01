"""research_V0.11 engine (batch L, L.4-L.6): the frozen V7 engine through a counted source transformation with hooks that are neutral by
default, the input build, the benchmark series, the sleeve simulators and the short-leg engine.

Provenance (each function names its source): goal_research/vol_core/lib.py, build_inputs.py, common.py, rangebid.py;
goal_research/core_risk_shape/scripts/onchain_build.py (C9b patch); synth/verify_added_direction_notes/code/dep_full.py (deposits);
goal_research/zero_fee_edge/sims.py, rules.py (sleeves); tests/test_v81_harvest.py + app/harvest.py (harvest ladder, from the snapshot);
extra/short_leg_small_venue/code/ilib_r.py (short leg). The scratch files are not imported at run time.
The frozen files are imported read-only (bytecode writing is off, so nothing is written into frozen/)."""
import os, sys, inspect, pickle, time, importlib.util
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
from numba import njit
import lib

# ------------------------------------------------------------------ the frozen engine (vol_core/common.py::load_frozen)
def load_frozen():
    s = importlib.util.spec_from_file_location('v7frozen_rv011', os.path.join(lib.FROZEN, 'reverse_bot_v7.py'))
    W = importlib.util.module_from_spec(s); s.loader.exec_module(W)
    return W

W7 = load_frozen()
EX = W7.EXCHANGES
EX['cex0'] = dict(fm=0., ft=0., slip=.0002); EX['cex10'] = dict(fm=.001, ft=.001, slip=.0002); EX['cex25'] = dict(fm=.0025, ft=.0025, slip=.0002)
COSTS = ('cex0', 'cex10', 'cex25')
MIN_BTC = .00026          # CEX.IO's BTC minimum (2.6)
MIN_USD = 10.

# ------------------------------------------------------------------ the hooked engine (port of goal_research/vol_core/lib.py::_make, + hooks i, ii, iv)
ENGINE_PATTERNS = [
    ('def engine(H, L, C, Vo, Vd, E5, newday, day, s, e, nd, cap0, fm, ft, slip, eps, capd, caps, ws, bL, okb, share, Nb, rh0, dep, yld, SH, shs, fund, pf):',
     'def engine_x(H, L, C, Vo, Vd, E5, newday, day, s, e, nd, cap0, fm, ft, slip, eps, capd, caps, ws, bL, okb, share, Nb, rh0, dep, yld, SH, shs, fund, pf, _band, _minabs, _minfrac, _minbtc, _bm):'),
    ('if q > 0 and n >= 10:', 'if q > 0 and n >= max(_minabs, _minfrac * (cash + (btc + q_) * C[t]), _minbtc * lv_):'),
    ('if abs(d_) >= .02 * Wc and abs(d_) >= 10:', 'if abs(d_) >= _band * Wc and abs(d_) >= max(_minabs, _minfrac * Wc, _minbtc * C[t]):'),
    ('                if abs(d_) >= 10:', '                if abs(d_) >= max(_minabs, _minfrac * Wc, _minbtc * C[t]):'),
    ('            n = min(share * cash, caps * Vd[t] / 6 * C[t])\n', '            n = min(share * _bm[t] * cash, caps * Vd[t] / 6 * C[t])\n'),
    ('            if n >= 10:\n', '            if n >= max(_minabs, _minfrac * (cash + (btc + q_) * C[t]), _minbtc * C[t] * np.exp(-bL[t])):\n'),
]
SIM_PATTERNS = [
    ('def simulate(', 'def simulate_x(_X, '),
    ("SH = (E5 <= p['short_below']) & np.isfinite(E5);", "SH = (E5 <= p['short_below']) & np.isfinite(E5); E5 = _X['f'](E5, I) if _X.get('f') is not None else E5;"),
    ('    R = engine(', "    dep = dep if _X.get('dep') is None else np.asarray(_X['dep'], np.float64).copy()\n    R = _ENG("),
    ("float(p['perp_cost']))", "float(p['perp_cost']), float(_X.get('band', .02)), float(_X.get('minabs', 10.)), float(_X.get('minfrac', 0.)), float(_X.get('minbtc', 0.)), _BM(_X, I, n))"),
]

def _bm_bars(X, I, n):
    """hook (i): bid_mask, a daily 0/1 multiplier on range-bid buys. X['bid_mask'] is a Series indexed by UTC day (or an array aligned with
    I['idx']); the value of day D applies to bids placed during day D (the caller lags it so it is known before D)."""
    m = X.get('bid_mask')
    if m is None: return np.ones(n)
    if isinstance(m, pd.Series): v = m.reindex(I['idx']).fillna(1.).values.astype(np.float64)
    else: v = np.asarray(m, np.float64)
    return np.ascontiguousarray(v[np.asarray(I['day'])])

def _make():
    es = inspect.getsource(W7.engine.py_func)
    for a, b in ENGINE_PATTERNS:
        if es.count(a) != 1: raise RuntimeError(f'engine pattern count {es.count(a)}: {a[:60]}')
        es = es.replace(a, b)
    ns = dict(W7.__dict__); exec(compile(es, 'engine_x', 'exec'), ns); eng = ns['engine_x']
    ss = inspect.getsource(W7.simulate)
    for a, b in SIM_PATTERNS:
        if ss.count(a) != 1: raise RuntimeError(f'simulate pattern count {ss.count(a)}: {a[:60]}')
        ss = ss.replace(a, b)
    ns2 = dict(W7.__dict__); ns2['_ENG'] = eng; ns2['_BM'] = _bm_bars; exec(compile(ss, 'simulate_x', 'exec'), ns2)
    return ns2['simulate_x'], es, ss

SIMX, ENGINE_SRC, SIM_SRC = _make()

# ------------------------------------------------------------------ inputs (port of goal_research/vol_core/build_inputs.py), cached in cache/
_IN = {}
def _min5(m): return m[['open', 'high', 'low', 'close', 'volume']]

def build_inputs(force=False):
    """I (V.build on the store's minutes and frozen/cm_btc.csv), F (Prep features), trips per cost level and the Binance funding csv"""
    p = {k: os.path.join(lib.CACHE, k + '.pkl') for k in ('I', 'F', 'trips')}; fcsv = os.path.join(lib.CACHE, 'funding_binance.csv')
    if not force and all(os.path.exists(x) for x in p.values()) and os.path.exists(fcsv): return p
    t0 = time.time(); V = W7.V; M = V.M
    m = _min5(lib.minutes()); M.load = lambda a: (m if a.cut is None else m[m.index < pd.Timestamp(a.cut, tz='UTC')])
    I = V.build(None, None, os.path.join(lib.FROZEN, 'cm_btc.csv'), None, tfs=())
    P = W7.Z.Prep(I); F = P.F
    T = {ex: W7.Y6.replay(P, ex) for ex in ('cex0', 'cex10', 'cex25', 'cex')}
    pickle.dump(I, open(p['I'], 'wb'), protocol=5); pickle.dump(F, open(p['F'], 'wb'), protocol=5); pickle.dump(T, open(p['trips'], 'wb'), protocol=5)
    f = lib.funding(); pd.DataFrame({'t': f.t.values, 'rate': f.rate.values}).to_csv(fcsv, index=False)
    print('inputs built', round(time.time() - t0, 1), 's', flush=True)
    return p

def inputs():
    """the cached I, F, trips, Prep, funding and rf (the frozen loaders)"""
    if not _IN:
        build_inputs()
        _IN['I'] = pickle.load(open(os.path.join(lib.CACHE, 'I.pkl'), 'rb')); _IN['F'] = pickle.load(open(os.path.join(lib.CACHE, 'F.pkl'), 'rb'))
        _IN['trips'] = pickle.load(open(os.path.join(lib.CACHE, 'trips.pkl'), 'rb'))
        _IN['P'] = W7.Z.Prep(_IN['I'], _IN['F'])
        _IN['FUND'] = W7.load_funding(collected=os.path.join(lib.CACHE, 'funding_binance.csv')); _IN['RF'] = W7.load_rf()
    return _IN

# ------------------------------------------------------------------ hook (iii): the value-percentile override (port of core_risk_shape/scripts/onchain_build.py)
OC_FEAT = ['mvrv', 'mvrv_30', 'active', 'hash_60', 'tx_30', 'ex_flow']

def reduced_inputs(name='C9b', vp=None, force=False, check_neutral=False):
    """reduced-mode inputs: C9b = trained with on-chain, predicted with the on-chain features blank, value percentile from the Mayer ratio
    (mvrv blank); with `vp` (a daily Series in [0, 1] indexed by UTC day, known at each day's close) the value percentile is overridden
    by vp (B4.4's PL and VWAP arms). check_neutral=True rebuilds with the identity patch and returns max|E0 - E0_base| (must be 0).
    Returns dict(I=..., P=..., trips=...), cached in cache/reduced_<name>.pkl."""
    pth = os.path.join(lib.CACHE, f'reduced_{name}.pkl')
    base = inputs()
    if os.path.exists(pth) and not force and not check_neutral:
        d = pickle.load(open(pth, 'rb')); Iv = dict(base['I']); Iv['E0'] = d['E0']
        return dict(I=Iv, P=W7.Z.Prep(Iv, base['F']), trips=d['trips'], E0=d['E0'])
    V = W7.V; M = V.M
    m = _min5(lib.minutes()); M.load = lambda a: (m if a.cut is None else m[m.index < pd.Timestamp(a.cut, tz='UTC')])
    src = inspect.getsource(M.gal_targets); a = 'p=m.predict_proba(F.values[seg][:,use])[:,1]'
    if src.count(a) != 1: raise RuntimeError('gal_targets pattern count')
    ns = dict(M.__dict__); exec(compile(src.replace(a, 'p=m.predict_proba(_FP(F).values[seg][:,use])[:,1]'), 'gal_x', 'exec'), ns)
    GAL0 = M.gal_targets; VP0 = M.value_percentile
    def blank(F_): G = F_.copy(); G[OC_FEAT] = np.nan; return G
    try:
        if check_neutral:
            ns['_FP'] = lambda F_: F_; M.gal_targets = ns['gal_targets']
            E0 = V.build(None, None, os.path.join(lib.FROZEN, 'cm_btc.csv'), None, tfs=())['E0']
            return float((E0 - base['I']['E0']).abs().max())
        ns['_FP'] = blank; M.gal_targets = ns['gal_targets']
        if vp is None: M.value_percentile = lambda F_: VP0(F_.assign(mvrv=np.nan))
        else: M.value_percentile = lambda F_: pd.Series(vp).reindex(F_.index)
        E0 = V.build(None, None, os.path.join(lib.FROZEN, 'cm_btc.csv'), None, tfs=())['E0']
    finally:
        M.gal_targets = GAL0; M.value_percentile = VP0
    Iv = dict(base['I']); Iv['E0'] = E0; P = W7.Z.Prep(Iv, base['F'])
    trips = {ex: W7.Y6.replay(P, ex) for ex in COSTS}
    pickle.dump(dict(E0=E0, trips=trips), open(pth, 'wb'), protocol=5)
    return dict(I=Iv, P=P, trips=trips, E0=E0)

# ------------------------------------------------------------------ hook (iv): deposits (port of synth/verify_added_direction_notes/code/dep_full.py)
def deposit_bars(deps):
    """[(timestamp, usd)] -> per-bar deposit array: each lands on the first bar at ts + 5 minutes (the frozen simulate's convention)"""
    BI = inputs()['P'].b.index; dep = np.zeros(len(BI))
    for ts, x in deps:
        t_ = int(np.searchsorted(BI, pd.Timestamp(ts) + pd.Timedelta(minutes=5)))
        if t_ < len(BI): dep[t_] += x
    return dep

def monthly_deposits(start, amount, end=None):
    """deposits on the first bar of each month after start (as the frozen simulate's monthly=)"""
    ts = lib.T(start); end = lib.T(end) if end is not None else inputs()['I']['idx'][-1]
    return [(d, float(amount)) for d in pd.date_range(ts, end + pd.Timedelta(days=32), freq='MS', tz='UTC') if d > ts]

# ------------------------------------------------------------------ the run entry point (port of vol_core/lib.py::run)
def min_rule_X(capital, rule='auto'):
    """hook (ii): the price-dependent minimum max(10 USD, 0.00026 BTC x price) is the default at 85 and 250 USD (capital < 1,000); the
    fixed 10 USD minimum of the frozen engine is the default at 1,000 USD (2.6, A2)"""
    if rule == 'auto': rule = 'price' if capital < 1000 else 'fixed'
    return dict(minabs=MIN_USD, minbtc=MIN_BTC) if rule == 'price' else dict(minabs=MIN_USD, minbtc=0.)

def _run(ex='cex0', X=None, short=None, no_rf=False, capital=1000., start='2014-01-01', frozen=False, min_rule='auto', inp=None, **kw):
    """the frozen engine (frozen=True) or the hooked engine. X keys: f (target hook E5 -> E5), band, minabs, minfrac, minbtc, bid_mask,
    dep. short=None keeps V7's short; no_rf=True drops interest on cash. inp: inputs of reduced_inputs() (hook iii)."""
    B = inputs(); I = B['I'] if inp is None else inp['I']; P = B['P'] if inp is None else inp['P']; TR = B['trips'] if inp is None else inp['trips']
    rf_ = B['RF'] * 0. if no_rf else B['RF']; k = dict(kw)
    if short is not None: k['short'] = short
    if frozen:
        return W7.simulate(I, start=start, capital=capital, F=B['F'], trips=TR[ex], rf=rf_, exchange=ex, funding=B['FUND'], P=P, **k)
    X = dict(X or {})
    for a, b in min_rule_X(capital, min_rule).items(): X.setdefault(a, b)
    return SIMX(X, I, start=start, capital=capital, F=B['F'], trips=TR[ex], rf=rf_, exchange=ex, funding=B['FUND'], P=P, **k)

run = lib.guarded(_run)

def v7ns_kw(): return dict(short=0., no_rf=True)

def bar_of_day(series_by_day, I=None):
    """daily series indexed like I['idx'] (value known at that day's close) -> per 5-min bar array, shifted: bars of day j get day j-1
    (port of vol_core/lib.py::bar_of_day)"""
    I = inputs()['I'] if I is None else I
    v = series_by_day.reindex(I['idx']).values; d = np.clip(np.asarray(I['day']) - 1, 0, len(v) - 1)
    out = v[d].astype(float); out[np.asarray(I['day']) == 0] = np.nan; return out

def scale_fn(m_daily, mode='down'):
    """B4 shared target hook: daily multiplier applied to the 5-minute target, rounded to 0.01 (vol_core/run_is.py::scale_fn)"""
    sb = bar_of_day(m_daily)
    def f(E5, I_):
        s = np.where(np.isfinite(sb), sb, 1.)
        if mode == 'down': s = np.minimum(s, 1.)
        return np.where(np.isfinite(E5), np.clip(np.round(E5 * s, 2), 0., 1.), E5)
    return f

def daily_value(r, end=None):
    """the run's daily account value (r['days'].value), up to `end`"""
    e = r['days'].value
    return e[e.index <= (lib.LAST_FULL if end is None else lib.T(end))]

def engine_close(end=None):
    """the engine's daily close: P.C at the last 5-minute bar of each I['day'] (synth/verify_added_direction_notes/code/eng.py::daily_close),
    up to LAST_FULL (the store's 2026-12-09 is a partial day) unless `end` is given"""
    B = inputs(); day = np.asarray(B['I']['day']); C = np.asarray(B['P'].C, dtype=float)
    last = pd.Series(np.arange(len(day))).groupby(day).max()
    s = pd.Series(C[last.values], index=B['I']['idx'][last.index.values])
    return s[s.index <= (lib.LAST_FULL if end is None else lib.T(end))]

# ------------------------------------------------------------------ 5. benchmark series (2.5, L.5)
BENCH = dict(V7ns=dict(short=0., no_rf=True), v7z=dict(short=0., no_rf=True, share=0.), v7q=dict(short=0., no_rf=True, share=.25), V7=dict(short=None, no_rf=False))
CAPITALS = (85., 250., 1000.)

def bench_path(name, capital, ex, start='2014-01-01'): return os.path.join(lib.CACHE, f'bench_{name}_{int(capital)}_{ex}_{start}.pkl')

def build_benchmarks(key, start='2014-01-01', capitals=CAPITALS, costs=COSTS):
    """V7ns, v7z, v7q, V7 (frozen, with short and interest) and hold at each capital and cost; saved with their SHA-256"""
    out = {}
    for cap in capitals:
        for ex in costs:
            for nm, kw in BENCH.items():
                if nm == 'V7': r = run(ex, frozen=True, capital=cap, start=start, key=key, **{k: v for k, v in kw.items() if v is not None})
                else: r = run(ex, capital=cap, start=start, key=key, **kw)
                d = dict(days=r['days'], L=r['L'], name=nm, capital=cap, ex=ex, start=start, min_rule=min_rule_X(cap) if nm != 'V7' else 'frozen engine (10 USD)')
                p = bench_path(nm, cap, ex, start); pickle.dump(d, open(p, 'wb'), protocol=5); out[(nm, cap, ex)] = p
    c = engine_close(); c = c[c.index >= lib.T(start)]
    for cap in capitals:
        d = dict(days=pd.DataFrame(dict(value=cap * c / c.iloc[0])), name='hold', capital=cap, ex='none', start=start)
        p = bench_path('hold', cap, 'none', start); pickle.dump(d, open(p, 'wb'), protocol=5); out[('hold', cap, 'none')] = p
    return out

def bench(name, capital=85., ex='cex0', start='2014-01-01'):
    return pickle.load(open(bench_path(name, capital, ex, start), 'rb'))

# ------------------------------------------------------------------ 6. sleeve simulators (port of goal_research/zero_fee_edge/sims.py and rules.py)
@njit(cache=False)
def roll_std(r, w):
    n = len(r); out = np.full(n, np.nan); s = 0.; s2 = 0.
    for i in range(n):
        s += r[i]; s2 += r[i] * r[i]
        if i >= w: s -= r[i - w]; s2 -= r[i - w] * r[i - w]
        if i >= w - 1:
            v = (s2 - s * s / w) / (w - 1); out[i] = np.sqrt(v) if v > 0 else 0.
    return out

@njit(cache=False)
def sim_tp(sig, tpf, eo, xh, xc, i0, i1, T, tt, fee, delay, cap_usd, minabs, minbtc):
    """one position at a time (zero_fee_edge/sims.py::sim_tp). sig[t]: buy signal at the close of t; entry at eo[t+1+delay] (ask open);
    exit: a limit at entry*(1+tpf[t]) filled in a later minute whose xh > target*(1+tt), else at xc of the T-th minute (bid close).
    New (hook ii): with cap_usd > 0 an entry needs cap_usd >= max(minabs, minbtc * entry price), else it is skipped (neutral at 0)."""
    cap = 1 << 16; E = np.empty(cap, np.int64); X = np.empty(cap, np.int64); R = np.empty(cap); Hh = np.empty(cap, np.bool_); g = 0
    t = i0
    while t < i1:
        if sig[t]:
            ei = t + 1 + delay; xi = ei + T - 1
            if xi >= i1: break
            e = eo[ei]
            if cap_usd > 0 and cap_usd < max(minabs, minbtc * e):
                t += 1; continue
            tg = e * (1. + tpf[t]); px = xc[xi]; hit = False
            if np.isfinite(tg):
                for m in range(ei + 1, ei + T):
                    if xh[m] > tg * (1. + tt): xi = m; px = tg; hit = True; break
            if g == cap:
                cap *= 2; E2 = np.empty(cap, np.int64); X2 = np.empty(cap, np.int64); R2 = np.empty(cap); H2 = np.empty(cap, np.bool_)
                E2[:g] = E[:g]; X2[:g] = X[:g]; R2[:g] = R[:g]; H2[:g] = Hh[:g]; E = E2; X = X2; R = R2; Hh = H2
            E[g] = ei; X[g] = xi; R[g] = px * (1. - fee) / (e * (1. + fee)) - 1.; Hh[g] = hit; g += 1
            t = xi + 1; continue
        t += 1
    return E[:g], X[:g], R[:g], Hh[:g]

@njit(cache=False)
def sim_ladder(mode, alpha, g, K, tmax, c, eo, xl, xh, xc, day, i0, i1, tt, fee, cap_usd, minabs, minbtc):
    """long-only ladder (zero_fee_edge/sims.py::sim_ladder). mode 0: EMA anchor (alpha), mode 1: last-flat anchor. Lots of 1/K of the
    starting capital (1.0). New (hook ii): with cap_usd > 0 a lot is bought only if spend * cap_usd >= max(minabs, minbtc * price)."""
    d0 = day[i0]; nd = day[i1 - 1] - d0 + 1; EQ = np.full(nd, np.nan); EXP = np.zeros(nd); CNT = np.zeros(nd)
    held = np.zeros(K, np.bool_); fpx = np.zeros(K); ft = np.zeros(K, np.int64); q = np.zeros(K); cash = 1.; lot = 1. / K
    A = c[i0]; buys = 0; sells_tp = 0; sells_to = 0; tp_ret = 0.; to_ret = 0.
    for t in range(i0 + 1, i1):
        sold = np.zeros(K, np.bool_)
        for i in range(K):
            if held[i] and ft[i] < t:
                tg = fpx[i] * (1. + g)
                if xh[t] > tg * (1. + tt):
                    cash += q[i] * tg * (1. - fee); held[i] = False; sold[i] = True; sells_tp += 1; tp_ret += tg * (1. - fee) / (fpx[i] * (1. + fee)) - 1.
                elif tmax > 0 and t - ft[i] >= tmax:
                    cash += q[i] * xc[t] * (1. - fee); held[i] = False; sold[i] = True; sells_to += 1; to_ret += xc[t] * (1. - fee) / (fpx[i] * (1. + fee)) - 1.
        for i in range(K):
            if not held[i] and not sold[i]:
                L = A * (1. - (i + 1) * g); px = -1.
                if eo[t] < L: px = eo[t]
                elif xl[t] < L * (1. - tt): px = L
                spend = min(lot, cash)
                if px > 0 and spend > 1e-9 and (cap_usd <= 0 or spend * cap_usd >= max(minabs, minbtc * px)):
                    held[i] = True; fpx[i] = px; ft[i] = t; q[i] = spend / (px * (1. + fee)); cash -= spend; buys += 1
        inv = 0.
        for i in range(K):
            if held[i]: inv += q[i]
        if mode == 0: A = A + alpha * (c[t] - A)
        else:
            if inv == 0.: A = c[t]
        k = day[t] - d0; eq = cash + inv * c[t]; EQ[k] = eq; EXP[k] += inv * c[t] / eq; CNT[k] += 1.
    for k in range(nd):
        if CNT[k] > 0: EXP[k] /= CNT[k]
    return EQ, EXP, buys, sells_tp, sells_to, tp_ret, to_ret

HALF = 2e-4; TT = 1e-4                                   # zero_fee_edge/common.py: 2 bp half-spread, 1 bp trade-through
CRASHBUY = dict(kind='mrf', N=60, x=.04, y=.01, T=240)   # zero_fee_edge.md: -4% in 60 minutes, exit at +1% or after 240 minutes
LADDER = dict(kind='lad', anchor='ema1440', g=.02, K=5, tmax=0)   # the no-stop ladder, EMA-1440, g 2%, K 5

class MinuteData:
    """minute arrays for the sleeves (zero_fee_edge/rules.py::Data); Bitstamp execution = prices +- the 2 bp half-spread, 1 bp trade-through"""
    def __init__(self, day0=None, day1=None):
        M = lib.minutes(day0, day1, frame=False)
        self.em = M['em'].astype(np.int64); self.o = M['o'].astype(np.float64); self.h = M['h'].astype(np.float64); self.l = M['l'].astype(np.float64); self.c = M['c'].astype(np.float64)
        self.flag = M['flag']; self.day = self.em // 1440
        r = np.r_[0., np.diff(np.log(self.c))]; self.sig1 = roll_std(r, 1440)
        last = np.r_[self.day[1:] != self.day[:-1], True]; self.dday = self.day[last]; self.dclose = self.c[last]
    def idx(self, ts): return int(np.searchsorted(self.em, int(lib.T(ts).value // 60_000_000_000)))
    def exe_bitstamp(self, half=HALF, tt=TT):
        return dict(eo=self.o * (1 + half), xob=self.o * (1 - half), xh=self.h, xl=self.l, xc=self.c * (1 - half), tt=tt)

def _sleeve_crashbuy(D, i0, i1, fee=0., X=None, rule=CRASHBUY, cap_usd=0., minabs=MIN_USD, minbtc=MIN_BTC, delay=0):
    """the crash-buy sleeve (zero_fee_edge/rules.py::signals 'mrf' + run): per-day P&L (fraction of the sleeve), exposure, day ids"""
    X = X or D.exe_bitstamp(); N = rule['N']; c = D.c
    rN = np.full(len(c), np.nan); rN[N:] = c[N:] / c[:-N] - 1
    with np.errstate(invalid='ignore'):
        sig = np.ascontiguousarray((rN <= -rule['x']) & np.isfinite(D.sig1)); tpf = np.full(len(c), rule['y'])
    E, Xx, R, Hh = sim_tp(sig, tpf, X['eo'], X['xh'], X['xc'], i0, i1, rule['T'], X['tt'], fee, delay, cap_usd, minabs, minbtc)
    days = np.arange(D.day[i0], D.day[i1 - 1] + 1); d0 = days[0]; nd = len(days)
    pnl = np.bincount(D.day[Xx] - d0, weights=R, minlength=nd)[:nd] if len(R) else np.zeros(nd)
    inm = np.zeros(i1 - i0 + 1)
    if len(E): np.add.at(inm, E - i0, 1.); np.add.at(inm, Xx - i0 + 1, -1.)
    inm = np.cumsum(inm)[:-1]; dd = D.day[i0:i1] - d0
    exp = np.bincount(dd, weights=inm, minlength=nd)[:nd] / np.maximum(1, np.bincount(dd, minlength=nd)[:nd])
    return dict(pnl=pnl, exposure=exp, days=pd.to_datetime(days * 86400, unit='s', utc=True), trades=pd.DataFrame(dict(entry=E, exit=Xx, ret=R, hit=Hh)))

def _sleeve_ladder(D, i0, i1, fee=0., X=None, rule=LADDER, cap_usd=0., minabs=MIN_USD, minbtc=MIN_BTC):
    """the no-stop ladder sleeve (zero_fee_edge/rules.py::run 'lad'): equity (start 1.0), per-day P&L, exposure"""
    X = X or D.exe_bitstamp(); mode = 0 if rule['anchor'].startswith('ema') else 1; alpha = 2. / (int(rule['anchor'][3:]) + 1) if mode == 0 else 0.
    EQ, EXP, buys, stp, sto, tpr, tor = sim_ladder(mode, alpha, rule['g'], rule['K'], rule['tmax'], D.c, X['eo'], X['xl'], X['xh'], X['xc'], D.day, i0, i1, X['tt'], fee, cap_usd, minabs, minbtc)
    EQ = pd.Series(EQ).ffill().fillna(1.).values
    days = np.arange(D.day[i0], D.day[i1 - 1] + 1)
    return dict(equity=EQ, pnl=np.diff(np.r_[1., EQ]), exposure=EXP, days=pd.to_datetime(days * 86400, unit='s', utc=True), buys=int(buys), tp=int(stp), timeouts=int(sto))

sleeve_crashbuy = lib.guarded(_sleeve_crashbuy)
sleeve_ladder = lib.guarded(_sleeve_ladder)

def _rangebid_pair(ex='cex0', capital=85., start='2014-01-01'):
    """the range bid on (V7ns) and off (v7z) at one cost level (port of goal_research/vol_core/rangebid.py)"""
    return _run(ex, short=0., no_rf=True, capital=capital, start=start), _run(ex, short=0., no_rf=True, capital=capital, start=start, share=0.)

rangebid_pair = lib.guarded(_rangebid_pair)

# ---- the harvest ladder (the arithmetic of tests/test_v81_harvest.py: frozen reverse_bot_v2.unified with E = 0, hshare = 1; app/harvest.Ladder)
@njit(cache=False)
def harvest_engine(H, L, C, V, vol, gate, k, m, widen, N, fee, eps, cap, cash0, s, e, day, nd, minabs, minbtc):
    """the harvest part of the frozen unified() run alone (core target 0, the whole budget for lots), bar for bar; with hook (ii) the
    lot minimum is max(minabs, minbtc * level) instead of 10 USD (neutral: minabs = 10, minbtc = 0). Returns daily equity and the lot log."""
    cash = cash0; qty = np.zeros(N + 1); ent = np.zeros(N + 1); tp = np.zeros(N + 1); t0 = np.zeros(N + 1, np.int64); nl = 0
    eq = np.full(nd, np.nan); anchor = C[s]; pnl = [0.0][:0]; et = [0][:0]; es = [0][:0]; ep = [0.0][:0]; eqq = [0.0][:0]
    for t in range(s, e):
        i = 0
        while i < nl:
            if H[t] > tp[i] * (1 + eps) and V[t] > 0:
                q = min(qty[i], cap * V[t]); cash += q * tp[i] * (1 - fee); qty[i] -= q
                et.append(t); es.append(-1); ep.append(tp[i]); eqq.append(q)
                if qty[i] <= 1e-12:
                    pnl.append(tp[i] * (1 - fee) / (ent[i] * (1 + fee)) - 1)
                    for j in range(i, nl - 1):
                        qty[j] = qty[j + 1]; ent[j] = ent[j + 1]; tp[j] = tp[j + 1]; t0[j] = t0[j + 1]
                    nl -= 1; continue
            i += 1
        LV = (qty[:nl] * C[t]).sum()
        if nl == 0: anchor = max(anchor, C[t])
        v = vol[t]
        if v == v and nl < N and cash > 1e-9 and gate[t]:
            s0 = max(k[t] * v, .01); ref = anchor if nl == 0 else ent[nl - 1]; lv = ref * (1 - min(.6, s0 * widen[t] ** nl))
            if L[t] < lv * (1 - eps) and V[t] > 0:
                W = cash + LV; target = min(cash, W / N, W - LV); mx = cap * V[t] * lv
                if target >= max(minabs, minbtc * lv) and mx >= .2 * target:
                    amt = min(target, mx); q = amt / (lv * (1 + fee)); qty[nl] = q; ent[nl] = lv; t0[nl] = t; tp[nl] = lv * (1 + max(m[t] * v, 2 * fee + .003)); nl += 1; cash -= amt
                    et.append(t); es.append(1); ep.append(lv); eqq.append(q)
        eq[day[t]] = cash + (qty[:nl] * C[t]).sum()
    return eq, np.array(pnl), nl, ent[:nl].copy(), qty[:nl].copy(), np.array(et), np.array(es), np.array(ep), np.array(eqq)

def _harvest_sleeve(b5, vol5, gate, budget, fee=.0025, params=None, minabs=MIN_USD, minbtc=0., N=20, eps=.0005, cap=.1, s=0, e=None):
    """the harvest sleeve on 5-minute bars b5 (high, low, close, volume), vol5 = the previous day's 30-day SD of daily log returns per bar,
    gate per bar (bool). Returns daily equity (by b5 day) and the lot log."""
    p = dict(k=1., m=2., widen=1.); p.update(params or {})
    n = len(b5); e = n if e is None else e
    day = ((b5.index - pd.Timedelta(seconds=1)).floor('D') - (b5.index[0] - pd.Timedelta(seconds=1)).floor('D')).days.values.astype(np.int64)
    nd = int(day[-1]) + 1
    k = np.full(n, float(p['k'])); m = np.full(n, float(p['m'])); w = np.full(n, float(p['widen']))
    r = harvest_engine(b5.high.values.astype(float), b5.low.values.astype(float), b5.close.values.astype(float), b5.volume.values.astype(float),
                       np.asarray(vol5, float), np.asarray(gate, np.bool_), k, m, w, int(N), float(fee), float(eps), float(cap), float(budget), int(s), int(e), day, nd, float(minabs), float(minbtc))
    return dict(eq=r[0], pnl=r[1], open=r[2], ent=r[3], qty=r[4], ev=pd.DataFrame(dict(t=r[5], side=r[6], px=r[7], q=r[8])), day=day)

harvest_sleeve = lib.guarded(_harvest_sleeve)

# ------------------------------------------------------------------ the short-leg engine (port of extra/short_leg_small_venue/code/ilib_r.py)
NX = 18
B_DAY, F_ON, RESERVE, LEV, CONV, STOPS, DCAP, TCAP, LIQ, MM, LIQFEE, MINBTC, MINUSD, STOPSLIP, STOPFEE, BASIS, PERM, LOT = range(NX)

def neutral_X():
    X = np.zeros(NX); X[F_ON] = 1.; X[LEV] = 1.; return X

SHORT_PATTERNS = [
    ('def engine(H, L, C, Vo, Vd, E5, newday, day, s, e, nd, cap0, fm, ft, slip, eps, capd, caps, ws, bL, okb, share, Nb, rh0, dep, yld, SH, shs, fund, pf):',
     'def engine_i(H, L, C, Vo, Vd, E5, newday, day, s, e, nd, cap0, fm, ft, slip, eps, capd, caps, ws, bL, okb, share, Nb, rh0, dep, yld, SH, shs, fund, pf, X, pO, pV, DH):'),
    ('sq = 0.; sent = 0.; cur = -1\n',
     'sq = 0.; sent = 0.; cur = -1\n'
     '    M_ = 0.; halt = 0; permh = 0; topen = -1; Pds = 0.; Eds = 0.; po_ = 0.\n'
     '    a_rpx = np.zeros(nd); a_upx = np.zeros(nd); a_rbs = np.zeros(nd); a_ubs = np.zeros(nd); a_fb = np.zeros(nd); a_fee = np.zeros(nd); a_cv = np.zeros(nd); a_lq = np.zeros(nd); a_ev = np.zeros(nd)\n'),
    ('        if dep[t] != 0: cash += dep[t]; added += dep[t]\n',
     '        if dep[t] != 0: cash += dep[t]; added += dep[t]\n'
     '        if sq > 0 and t > topen and (X[5] > 0 or X[8] > 0):\n'
     '            why = 0; fx = 0.\n'
     '            Pl = sent * (1. + 1. / X[3]) / (1. + X[9]) if X[8] > 0 else 1e300\n'
     '            Pd = Pds + X[6] * Eds / sq if X[5] > 0 else 1e300\n'
     '            Pt = sent + X[7] * M_ / sq if X[5] > 0 else 1e300\n'
     '            trig = min(Pd, Pt)\n'
     '            if H[t] >= trig and trig < Pl:\n'
     '                fx = max(trig, C[t - 1]) * (1. + X[13]); why = 1 if Pd <= Pt else 2\n'
     '            elif H[t] >= Pl:\n'
     '                fx = DH[t]; why = 3\n'
     '            if why > 0:\n'
     '                dd_ = day[t]; pr = sq * (sent - fx); fe_ = sq * fx * X[14]; lf = sq * fx * X[10] if why == 3 else 0.\n'
     '                bs_ = sq * (sent * po_ - fx * pO[t]) if X[15] > 0 else 0.\n'
     '                cash += pr + bs_ - fe_ - lf; a_rpx[dd_] += pr; a_rbs[dd_] += bs_; a_fee[dd_] -= fe_; a_lq[dd_] -= lf\n'
     '                if X[4] > 0:\n'
     '                    cv = max(M_ + pr, 0.) * X[4]; cash -= cv; a_cv[dd_] -= cv\n'
     '                a_ev[dd_] = why; lt.append(t); lk.append(2); ls.append(1); lp.append(fx); lq.append(sq); lm.append(0)\n'
     '                sq = 0.; M_ = 0.; halt = 1\n'
     '                if why == 2 and X[16] > 0: permh = 1\n'),
    ('            n = min(n_, cash / (1 + fm)); q = n / lv_\n',
     '            n = min(n_, (cash - (M_ if X[2] > 0 else 0.)) / (1 + fm)); q = n / lv_\n'),
    ('                fg = sq * C[t] * fund[t]; cash += fg; fdd[day[t]] += fg\n',
     '                fg = sq * C[t] * fund[t] * X[1] - sq * C[t] * X[0]; cash += fg; fdd[day[t]] += fg; a_fb[day[t]] += fg\n'
     '        if newday[t] and sq > 0:\n'
     '            Pds = C[t]; Eds = M_ + sq * (sent - C[t])\n'),
    ('            if sq > 0 and not SH[t]:\n'
     '                cash += sq * (sent - C[t]) - sq * C[t] * pf; lt.append(t); lk.append(2); ls.append(1); lp.append(C[t]); lq.append(sq); lm.append(0); sq = 0.\n'
     '            elif sq == 0. and SH[t] and shs > 0:\n'
     '                Wd = cash + (btc + q_) * C[t]; sq = shs * Wd / C[t]; sent = C[t]; cash -= sq * C[t] * pf; lt.append(t); lk.append(2); ls.append(-1); lp.append(C[t]); lq.append(sq); lm.append(0)\n',
     '            if not SH[t] and permh == 0: halt = 0\n'
     '            if sq > 0 and not SH[t]:\n'
     '                cash += sq * (sent - C[t]) - sq * C[t] * pf; lt.append(t); lk.append(2); ls.append(1); lp.append(C[t]); lq.append(sq); lm.append(0)\n'
     '                dd_ = day[t]; a_rpx[dd_] += sq * (sent - C[t]); a_fee[dd_] -= sq * C[t] * pf; a_ev[dd_] = 5\n'
     '                if X[15] > 0:\n'
     '                    bs_ = sq * (sent * po_ - C[t] * pO[t]); cash += bs_; a_rbs[dd_] += bs_\n'
     '                if X[4] > 0:\n'
     '                    cv = max(M_ + sq * (sent - C[t]), 0.) * X[4]; cash -= cv; a_cv[dd_] -= cv\n'
     '                sq = 0.; M_ = 0.\n'
     '            elif sq == 0. and SH[t] and shs > 0 and halt == 0:\n'
     '                Wd = cash + (btc + q_) * C[t]; sq = shs * Wd / C[t]\n'
     '                if X[17] > 0: sq = np.floor(sq / X[17] + 1e-9) * X[17]\n'
     '                if sq < X[11] or sq * C[t] < X[12]:\n'
     '                    sq = 0.; a_ev[day[t]] = 6\n'
     '                else:\n'
     '                    sent = C[t]; cash -= sq * C[t] * pf; lt.append(t); lk.append(2); ls.append(-1); lp.append(C[t]); lq.append(sq); lm.append(0)\n'
     '                    dd_ = day[t]; a_fee[dd_] -= sq * C[t] * pf; a_ev[dd_] = 4; po_ = pO[t]; topen = t; Pds = C[t]\n'
     '                    M_ = sq * C[t] / X[3] if (X[2] > 0 or X[5] > 0 or X[8] > 0) else 0.; Eds = M_\n'
     '                    if X[4] > 0:\n'
     '                        cv = M_ * X[4]; cash -= cv; a_cv[dd_] -= cv\n'
     '            elif sq == 0. and SH[t] and shs > 0 and halt == 1:\n'
     '                a_ev[day[t]] = 7\n'),
    ('            Wc = cash + (btc + q_) * C[t] + sq * (sent - C[t]);',
     '            Wc = cash + (btc + q_) * C[t] + sq * (sent - C[t]) + (sq * (sent * po_ - C[t] * pO[t]) if X[15] > 0 else 0.);'),
    ('                    d2 = min(d_, cash / (1 + taker))\n',
     '                    d2 = min(d_, (cash - (M_ if X[2] > 0 else 0.)) / (1 + taker))\n'),
    ('            n = min(share * cash, caps * Vd[t] / 6 * C[t])\n',
     '            n = min(share * (cash - (M_ if X[2] > 0 else 0.)), caps * Vd[t] / 6 * C[t])\n'),
    ('        v = cash + (btc + q_) * C[t] + sq * (sent - C[t]);',
     '        bsm = sq * (sent * po_ - C[t] * pV[t]) if X[15] > 0 else 0.\n'
     '        a_upx[day[t]] = sq * (sent - C[t]); a_ubs[day[t]] = bsm\n'
     '        v = cash + (btc + q_) * C[t] + sq * (sent - C[t]) + (bsm if X[15] > 0 else 0.);'),
    ('np.array(oe), np.array(oq))', 'np.array(oe), np.array(oq), a_rpx, a_upx, a_rbs, a_ubs, a_fb, a_fee, a_cv, a_lq, a_ev)'),
]

def _make_short():
    es = inspect.getsource(W7.engine.py_func)
    for a, b in SHORT_PATTERNS:
        if es.count(a) != 1: raise RuntimeError(f'short engine pattern count {es.count(a)}: {a[:80]!r}')
        es = es.replace(a, b)
    ns = dict(W7.__dict__); exec(compile(es, 'engine_i', 'exec'), ns); eng = ns['engine_i']
    ss = inspect.getsource(W7.simulate)
    rep2 = [('def simulate(', 'def simulate_i(_X, _pO, _pV, _DH, '), ('R = engine(', 'R = _ENG('), ("float(p['perp_cost']))", "float(p['perp_cost']), _X, _pO, _pV, _DH)"),
            ('    (eq, xp, lt, lk, ls, lp, lq, lm, rr, rt, cash,', '    _XA = R[38:]; R = R[:38]\n    (eq, xp, lt, lk, ls, lp, lq, lm, rr, rt, cash,'),
            ('funding_total=float(fdd.sum()))', 'funding_total=float(fdd.sum()), XA=_XA)')]
    for a, b in rep2:
        if ss.count(a) != 1: raise RuntimeError(f'short simulate pattern count {ss.count(a)}: {a[:80]!r}')
        ss = ss.replace(a, b)
    ns2 = dict(W7.__dict__); ns2['_ENG'] = eng; exec(compile(ss, 'simulate_i', 'exec'), ns2)
    return ns2['simulate_i']

SIMI = _make_short()
_SB = {}
def short_bars():
    """per-bar arrays for the short engine: Binance premium index (open of the day, open-or-close for marking) and the day high"""
    if not _SB:
        B = inputs(); I = B['I']; pr = lib.premium(); pr.index = pr.index.floor('D')
        idx = I['idx']; day = np.asarray(I['day']); nb = np.asarray(I['newday'])
        po = pr.open.reindex(idx).fillna(0.).values; pc = pr.close.reindex(idx).fillna(0.).values
        _SB['PO'] = po[day].astype(np.float64); _SB['PV'] = np.where(nb, po[day], pc[day]).astype(np.float64)
        Hh = np.asarray(B['P'].H, dtype=np.float64); _SB['DH'] = pd.Series(Hh).groupby(day).transform('max').values.astype(np.float64)
        _SB['ZERO'] = np.zeros(len(Hh))
    return _SB

def _run_short(X, ex='cex0', start='2018-01-01', capital=85., basis=False, rf=None, fund=None, **kw):
    """the short-leg engine (ilib_r.run_i): kw to simulate (short, short_below, perp_cost, haircut, share...). rf None = no interest."""
    B = inputs(); SB = short_bars(); rf_ = B['RF'] * 0. if rf is None else rf
    pO = SB['PO'] if basis else SB['ZERO']; pV = SB['PV'] if basis else SB['ZERO']
    return SIMI(np.asarray(X, dtype=np.float64), pO, pV, SB['DH'], B['I'], start=start, capital=capital, F=B['F'], trips=B['trips'][ex], rf=rf_, exchange=ex,
                funding=(B['FUND'] if fund is None else fund), P=B['P'], **kw)

run_short = lib.guarded(_run_short)
