"""research_V0.12 engine: a byte copy of research_V0.11/lib_engine.py at the start of batch L2 (hash in out/lib_provenance.csv); every
change carries a comment naming the V0.11 deviation that found it. V0.11's description follows.

research_V0.11 engine (batch L, L.4-L.6): the frozen V7 engine through a counted source transformation with hooks that are neutral by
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
# V0.12 (L2-15; V0.11 deviation D-L18 and R 2.26's flag: the 85 and 250 USD benchmark paths started in 2014, so in S2 they described a
# grown account on which the price-dependent minimum never bound): two more hooks, neutral by default (A1 stays exact):
#   (v)  the capped account: at a reset bar (_capv[t] > 0, the first bar at a reset date + 5 minutes, the deposit convention) an account
#        worth more than _capv[t] at the previous bar's close is scaled down to _capv[t] (cash, core BTC, the range bid's lot and resting
#        notional, the short: all by the same factor); the excess is set aside (_aside, per engine day) and leaves the account as a
#        withdrawal. An account at or below the cap is not touched, so the capped account equals the uncapped one while it is below it;
#   (vi) the end hook (SIM_PATTERNS): the engine loop stops after the last bar of a given engine day, so a window path (bench_run with an
#        end, the L2 checks) never steps through later bars.
ENGINE_PATTERNS = [
    ('def engine(H, L, C, Vo, Vd, E5, newday, day, s, e, nd, cap0, fm, ft, slip, eps, capd, caps, ws, bL, okb, share, Nb, rh0, dep, yld, SH, shs, fund, pf):',
     'def engine_x(H, L, C, Vo, Vd, E5, newday, day, s, e, nd, cap0, fm, ft, slip, eps, capd, caps, ws, bL, okb, share, Nb, rh0, dep, yld, SH, shs, fund, pf, _band, _minabs, _minfrac, _minbtc, _bm, _capv, _aside):'),
    ('        if dep[t] != 0: cash += dep[t]; added += dep[t]\n',
     '        if dep[t] != 0: cash += dep[t]; added += dep[t]\n'
     '        if _capv[t] > 0. and t > s:\n'
     '            v_ = cash + (btc + q_) * C[t - 1] + sq * (sent - C[t - 1])\n'
     '            if v_ > _capv[t]:\n'
     '                f_ = _capv[t] / v_; _aside[day[t]] += v_ - _capv[t]; added -= v_ - _capv[t]\n'
     '                cash *= f_; btc *= f_; q_ *= f_; n_ *= f_; sq *= f_\n'),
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
    ("float(p['perp_cost']))", "float(p['perp_cost']), float(_X.get('band', .02)), float(_X.get('minabs', 10.)), float(_X.get('minfrac', 0.)), float(_X.get('minbtc', 0.)), _BM(_X, I, n), _CAPV(_X, b, n), _ASIDE(_X, len(idx)))"),
    ("I['day'], s, n, len(idx)", "I['day'], s, _END(_X, b, n), len(idx)"),     # V0.12 (L2-15): hook (vi), the end bar (neutral: n)
]

def _end_bar(X, b, n):
    """hook (vi), V0.12 (L2-15): the engine loop's end bar. X['end'] = the last engine day of the path (inclusive): the loop stops after
    the bar stamped that day + 1 day 00:00 (bars are right-labelled; the bar stamped D+1 00:00 closes engine day D). Neutral: n."""
    e = X.get('end')
    if e is None: return n
    return int(min(n, np.searchsorted(b.index, lib.T(e).normalize() + pd.Timedelta(days=1), side='right')))

def _capv_bars(X, b, n):
    """hook (v), V0.12 (L2-15): the per-bar cap array of the capped account. X['cap_resets'] = [(time stamp, cap in USD)]; each reset lands
    on the first bar at or after ts + 5 minutes (the frozen simulate's deposit convention). Neutral (no resets): zeros."""
    v = np.zeros(n)
    for ts, c in (X.get('cap_resets') or ()):
        t_ = int(np.searchsorted(b.index, lib.T(ts) + pd.Timedelta(minutes=5)))
        if t_ < n: v[t_] = float(c)
    return v

def _aside_arr(X, nd):
    """hook (v): the per-engine-day amounts set aside by the capped account (filled by the engine in place; _run returns it)"""
    a = np.zeros(nd); X['_aside'] = a; return a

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
    ns2 = dict(W7.__dict__); ns2['_ENG'] = eng; ns2['_BM'] = _bm_bars
    ns2['_CAPV'] = _capv_bars; ns2['_ASIDE'] = _aside_arr; ns2['_END'] = _end_bar      # V0.12 (L2-15): hooks (v) and (vi)
    exec(compile(ss, 'simulate_x', 'exec'), ns2)
    return ns2['simulate_x'], es, ss

SIMX, ENGINE_SRC, SIM_SRC = _make()

# ------------------------------------------------------------------ inputs (port of goal_research/vol_core/build_inputs.py), cached in cache/
# V0.12, the S3 guard on the engine inputs (L2 fix round of R3; owner-session decision D-V12-L2-1 items 3, 4 and 5, L2_OWNER_SESSION.md.
# V0.11's inputs() handed the engine every stored bar and its batches cut the results by hand; on 2026-12-22 09:34 l2_engine_inputs.py
# rebuilt the cache from every stored minute, S3 included, before a vault_open line existed, D-V12-L2-1's table):
#  * the engine-input cache is not rebuilt. build_inputs() checks the four files against their pinned SHA-256 (ENGINE_INPUT_SHA: the
#    files of the 09:34 build, byte-identical to research_V0.11/cache) and copies a missing one byte for byte from V0.11's cache. V0.11's
#    build from the store runs only with force=True under an open vault, and its result must match the pins again;
#  * inputs() cuts what it loads at the end of S2 on the engine's clock (cut_inputs: the bar stamped 2025-12-09 00:00 closes engine day
#    2025-12-08 and is the last bar kept) BEFORE Prep or anything else is computed from it, unless a vault is open (lib.s3_open). The
#    engine then never steps through, and nothing is derived from, a bar of S3, whatever a caller passes; the end hook (vi) stays for
#    shorter windows. The funding and risk-free series are cut the same way before the frozen loaders' arithmetic.
#  * a synthetic opening (lib.s3_open_synthetic: tests, dry runs) never opens them (last fix round, 2026-12-23: the re-check's serious
#    finding B-1 and the owner's session's third sitting, 'no loader of real files accepts it'). The engine inputs are real data wherever
#    lib.CACHE points: _input_file accepts only the pinned files and copies them from V0.11's cache into an empty folder, and the frozen
#    risk-free loader reads its own file. The first version asked only whether lib.CACHE was the real folder, so a test that pointed it
#    at a fixture folder under a throw-away vault line would have got every S3 bar.
def _vault():
    """the batch whose vault opening (its line in the real register) allows S3 reads of the engine inputs and of the benchmark paths
    computed from them, or None; a synthetic opening does not count"""
    return lib.s3_batch(real=True)

def _real_end(end, what):
    """lib.s3_end for a series computed from the engine inputs, which are real data: 2025-12-08 without an end, and an end inside S3
    refused, unless a batch's line is in the real register and open (a synthetic opening does not count)"""
    return lib.s3_end(end, what, src=(W7.__file__,))

ENGINE_INPUT_SHA = {
    'I.pkl': '4d6c836e1d59dd8c914783a64816f8e85033200ad10a7205d61af0cade2bc848',
    'F.pkl': '1e524b736b2b240ff0c6d9002204aea5fdbf8852d67234cd7f1d1a91b43b8004',
    'trips.pkl': '96bae43e3731026f6a6e48adb1b439b33133ac1ec8467761233cea92872610dd',
    'funding_binance.csv': 'b52addac773abb056ee0f41fcb72d6391eb6c01a0f93541a589efef60ef9aff3',
}
V011_CACHE = os.path.join(lib.ROOT, 'research_V0.11', 'cache')
_IN = {}
def _min5(m): return m[['open', 'high', 'low', 'close', 'volume']]

def _input_file(name):
    """the path of an engine-input cache file after its check: its SHA-256 equals ENGINE_INPUT_SHA[name]. A missing file is first
    copied byte for byte from research_V0.11/cache (never rebuilt: D-V12-L2-1 item 5), after the same check of the source. A pickle
    is never loaded before this check."""
    p = os.path.join(lib.CACHE, name); want = ENGINE_INPUT_SHA[name]
    if not os.path.exists(p):
        src = os.path.join(V011_CACHE, name)
        if not os.path.exists(src) or lib.sha256_file(src) != want:
            raise RuntimeError(f'cache/{name} is missing and research_V0.11/cache/{name} is absent or does not match the pinned SHA-256: the engine-input cache is not rebuilt (D-V12-L2-1 item 5)')
        import shutil
        os.makedirs(lib.CACHE, exist_ok=True); shutil.copyfile(src, p + '.tmp'); os.replace(p + '.tmp', p)
    if lib.sha256_file(p) != want: raise RuntimeError(f'cache/{name} does not match its pinned SHA-256 (ENGINE_INPUT_SHA): not loaded')
    return p

def build_inputs(force=False):
    """the checked paths of the cached I (V.build on the store's minutes and frozen/cm_btc.csv), F (Prep features), trips per cost level
    and the Binance funding csv (_input_file: pinned hashes; a missing file is copied from V0.11's cache). V0.12 (D-V12-L2-1 item 5):
    V0.11's build from the store, which reads every stored minute, S3 included, runs only with force=True under an open vault."""
    p = {k: os.path.join(lib.CACHE, k + '.pkl') for k in ('I', 'F', 'trips')}; fcsv = os.path.join(lib.CACHE, 'funding_binance.csv'); p['funding'] = fcsv
    if not force:
        for name in ENGINE_INPUT_SHA: _input_file(name)
        return p
    if _vault() is None:
        raise lib.S3Refused("build_inputs(force=True) rebuilds the engine inputs from every stored minute, S3 included: only under an open vault (lib.s3_open), "
                            "and the owner's session decided that the cache is not rebuilt (D-V12-L2-1 item 5)")
    t0 = time.time(); V = W7.V; M = V.M
    m = _min5(lib.minutes()); M.load = lambda a: (m if a.cut is None else m[m.index < lib.T(a.cut)])     # V0.12: lib.T (L2-12, D-D2-10)
    I = V.build(None, None, os.path.join(lib.FROZEN, 'cm_btc.csv'), None, tfs=())
    P = W7.Z.Prep(I); F = P.F
    T = {ex: W7.Y6.replay(P, ex) for ex in ('cex0', 'cex10', 'cex25', 'cex')}
    pickle.dump(I, open(p['I'], 'wb'), protocol=5); pickle.dump(F, open(p['F'], 'wb'), protocol=5); pickle.dump(T, open(p['trips'], 'wb'), protocol=5)
    f = lib.funding(); pd.DataFrame({'t': f.t.values, 'rate': f.rate.values}).to_csv(fcsv, index=False)
    print('inputs built', round(time.time() - t0, 1), 's', flush=True)
    return p

def cut_inputs(I, F, trips, end):
    """the engine inputs cut at the close of engine day `end` (the S3 guard: end = 2025-12-08), before anything is computed from them.
    Bars: those stamped up to end + 1 day 00:00, the bar that closes engine day `end` (bars are right-labelled; P 2.2). Days (idx, dt, the
    daily frame, E0, size, vol): up to `end`. F, the daily range windows: those that start inside the cut; the last one is still open
    at the cut (the frozen windows() takes a window's high and low through the first bar of the next window), so its outcome columns
    are blanked and its t1 set to the last bar, exactly as windows() writes its own forming last row; its forecast columns (Rhat, kd,
    ku) use finished windows only and are kept. Trips: those closed by the last bar. Nothing is recomputed: every kept value is the
    stored one, so a run on the cut inputs equals a run on the full inputs stopped at `end`. Returns (I, F, trips), the same objects
    when nothing lies after `end`."""
    b5 = I['b5']; idx = I['idx']; e = lib.T(end).normalize()
    n = int(np.searchsorted(b5.index, e + pd.Timedelta(days=1), side='right')); nd = int(np.searchsorted(idx, e, side='right'))
    if n == len(b5) and nd == len(idx): return I, F, trips
    day = np.asarray(I['day'])
    if n == 0 or nd == 0 or int(day[n - 1]) != nd - 1 or (n < len(day) and int(day[n]) != nd):
        raise RuntimeError('cut_inputs: the bars and the days of the engine inputs do not meet at the cut')
    Ic = dict(I)
    for k in ('d', 'E0', 'size', 'vol'): Ic[k] = I[k].iloc[:nd]
    for k in ('idx', 'dt'): Ic[k] = I[k][:nd]
    Ic['b5'] = b5.iloc[:n]
    for k in ('day', 'Vd', 'quarter', 'newday'): Ic[k] = np.ascontiguousarray(np.asarray(I[k])[:n])
    Fc = F[np.asarray(F.t0.values) < n].copy()
    if len(Fc) and int(Fc.t1.iloc[-1]) >= n:
        for c in ('hi', 'lo', 'up', 'dn', 'R', 'rc'): Fc.iloc[-1, Fc.columns.get_loc(c)] = np.nan
        Fc.iloc[-1, Fc.columns.get_loc('t1')] = n - 1
    tc = b5.index[n - 1]
    Tc = {ex: {g: x[np.asarray(x.t <= tc)].reset_index(drop=True) for g, x in tt.items()} for ex, tt in trips.items()}
    return Ic, Fc, Tc

def _funding_daily(fcsv):
    """the frozen load_funding on the cached funding csv; without an open vault on its rows before S3 only (S3 guard: the rows from
    2025-12-09 are cut before the frozen loader's daily sums, through a temporary file under cache/tmp that is removed again)"""
    if _vault() is not None: return W7.load_funding(collected=fcsv)
    import tempfile
    d = pd.read_csv(fcsv); d = d[d.t < lib.epoch_ms(lib.S3[0])]
    os.makedirs(lib.TMP, exist_ok=True); fd, tmp = tempfile.mkstemp(prefix='funding_s2_', suffix='.csv', dir=lib.TMP); os.close(fd)
    try:
        d.to_csv(tmp, index=False); return W7.load_funding(collected=tmp)
    finally:
        try: os.remove(tmp)
        except OSError: pass

def inputs():
    """the cached I, F, trips, Prep, funding and rf (the frozen loaders). V0.12 (S3 guard, D-V12-L2-1): the cache files are checked
    against their pinned hashes before they are loaded; without an open vault everything loaded is cut at the end of S2 on the engine's
    clock (cut_inputs, lib.s3_cut) before Prep or anything else is computed from it; a change of the vault state loads again."""
    st = _vault()
    if _IN and _IN.get('s3_state', st) != st: _IN.clear()
    if not _IN:
        p = build_inputs()
        I = pickle.load(open(p['I'], 'rb')); F = pickle.load(open(p['F'], 'rb')); trips = pickle.load(open(p['trips'], 'rb'))
        if st is None: I, F, trips = cut_inputs(I, F, trips, lib.S2[1])
        _IN['I'] = I; _IN['F'] = F; _IN['trips'] = trips
        _IN['P'] = W7.Z.Prep(I, F)
        _IN['FUND'] = _funding_daily(p['funding']); _IN['RF'] = lib.s3_cut(W7.load_rf(), 'rf', src=(W7.__file__,))
        _IN['s3_state'] = st
    return _IN

# ------------------------------------------------------------------ hook (iii): the value-percentile override (port of core_risk_shape/scripts/onchain_build.py)
OC_FEAT = ['mvrv', 'mvrv_30', 'active', 'hash_60', 'tx_30', 'ex_flow']

def vp_align(vp, index):
    """the value-percentile override of reduced_inputs aligned to the frozen build's feature index (by time value, whatever the two
    indexes' resolutions). V0.12 (L2-19; V0.11's A10 passed with every time stamp wrong because no test looked at time stamps,
    test_lib.A10, out/D9 D-D9-10): the alignment that was inline in reduced_inputs, unchanged, as its own function so that it has a
    test at four index resolutions; reduced_inputs' vp reaches nothing else."""
    return pd.Series(vp).reindex(index)

def reduced_inputs(name='C9b', vp=None, force=False, check_neutral=False):
    """reduced-mode inputs: C9b = trained with on-chain, predicted with the on-chain features blank, value percentile from the Mayer ratio
    (mvrv blank); with `vp` (a daily Series in [0, 1] indexed by UTC day, known at each day's close) the value percentile is overridden
    by vp (B4.4's PL and VWAP arms). check_neutral=True rebuilds with the identity patch and returns max|E0 - E0_base| (must be 0).
    Returns dict(I=..., P=..., trips=...), cached in cache/reduced_<name>.pkl."""
    pth = os.path.join(lib.CACHE, f'reduced_{name}.pkl')
    base = inputs()
    if os.path.exists(pth) and not force and not check_neutral:
        d = pickle.load(open(pth, 'rb')); Iv = dict(base['I']); E0 = d['E0']; trips = d['trips']
        if _vault() is None:                     # S3 guard: a stored whole-span file is cut like the inputs, before Prep
            idx = Iv['idx']; tc = Iv['b5'].index[-1]
            if len(E0) < len(idx) or not E0.index[:len(idx)].equals(idx): raise RuntimeError(f'cache/reduced_{name}.pkl does not cover the days of the engine inputs')
            E0 = E0.iloc[:len(idx)]; trips = {ex: {g: x[np.asarray(x.t <= tc)].reset_index(drop=True) for g, x in tt.items()} for ex, tt in trips.items()}
        Iv['E0'] = E0
        return dict(I=Iv, P=W7.Z.Prep(Iv, base['F']), trips=trips, E0=E0)
    if _vault() is None:
        raise lib.S3Refused(f'reduced_inputs({name!r}): the build reads every stored minute, S3 included (the frozen V.build): only under an open vault '
                            "(lib.s3_open); without one, copy V0.11's cache/reduced_<name>.pkl byte for byte: it is cut at the end of S2 on load (D-V12-L2-1)")
    V = W7.V; M = V.M
    m = _min5(lib.minutes()); M.load = lambda a: (m if a.cut is None else m[m.index < lib.T(a.cut)])     # V0.12: lib.T (L2-12, D-D2-10)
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
        else: M.value_percentile = lambda F_: vp_align(vp, F_.index)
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
    """deposits on the first bar of each month after start (as the frozen simulate's monthly=). V0.12 fix (V0.11 deviation D-D10-15:
    a tz-aware end date raised): start and end are normalized to UTC by lib.T (tz-naive = UTC, tz-aware converted), so tz-naive and
    tz-aware inputs give the same deposit dates; the range is built from the two UTC stamps (no second tz argument)."""
    ts = lib.T(start); end = lib.T(end) if end is not None else lib.T(inputs()['I']['idx'][-1])
    return [(d, float(amount)) for d in pd.date_range(ts, end + pd.Timedelta(days=32), freq='MS') if d > ts]

# ------------------------------------------------------------------ the run entry point (port of vol_core/lib.py::run)
# V0.12 fix (L2-14; V0.11 deviation D-B10-24: two minimum-order rules under one name: P 2.6's "fixed 0.00026 BTC lot with a 10 USD
# floor" and lib_engine's 'fixed' rule, a flat 10 USD minimum, were read differently by batches L and B10): two named rules (PREREG-2
# 2.6). V0.11's names stay as aliases, so V0.11's acceptance checks (A1, A2, rerun under the repaired library, K2) run unchanged.
MIN_RULES = dict(
    min10=dict(minabs=MIN_USD, minbtc=0.),          # the frozen engine's flat 10 USD minimum (V0.11's 'fixed'; acceptance A2 at 1,000 USD)
    cexmin=dict(minabs=MIN_USD, minbtc=MIN_BTC),    # CEX.IO's real minimum max(10 USD, 0.00026 BTC x price) (V0.11's 'price')
)
MIN_RULE_ALIASES = dict(fixed='min10', price='cexmin')

def min_rule_name(capital, rule='auto'):
    """the named minimum-order rule (L2-14, PREREG-2 2.6): 'auto' is cexmin at 85 and 250 USD (capital < 1,000) and min10 at 1,000 USD,
    the fixed rule of P 2.6 that A2 uses (an entry that needs cexmin at 1,000 USD, the harvest arms, names it); 'fixed' and 'price' are
    V0.11's names for min10 and cexmin; any other name raises"""
    if rule == 'auto': return 'cexmin' if capital < 1000 else 'min10'
    r = MIN_RULE_ALIASES.get(rule, rule)
    if r not in MIN_RULES: raise ValueError(f'unknown minimum-order rule {rule!r}: use one of {sorted(MIN_RULES)} (L2-14)')
    return r

def min_rule_X(capital, rule='auto'):
    """hook (ii): the minimum-order rule's engine keys (minabs, minbtc) for an account size and a named rule (min_rule_name)"""
    return dict(MIN_RULES[min_rule_name(capital, rule)])

def _engine_start(start):
    """the start argument as the frozen engine reads it. frozen/reverse_bot_v7.simulate (and reverse_bot_v5.Prep.E5) convert it with
    pd.Timestamp(start, tz='UTC'), which raises on a tz-aware Timestamp at any resolution. V0.12 fix (L2 fix round of R1, verifier finding
    on L2-19; the class of V0.11 deviations D-D2-10 and D-D10-15 that L2-12 fixed in lib.T and monthly_deposits): any start (a date
    string, a tz-naive or tz-aware Timestamp of any resolution, a datetime, a datetime64) is normalized by lib.T to its UTC instant and
    handed over as a tz-naive ISO string, so the engine reads the same instant whatever the input's zone and resolution. For V0.11's date
    strings the engine's own Timestamp is unchanged (same instant, same resolution: tests_l2/test_l2_19.py), so A1-A10 are unaffected."""
    return lib.T(start).tz_localize(None).isoformat()

def _end_guard(X):
    """the S3 guard on an engine path's explicit end (X['end'], hook vi). V0.12 (L2 fix round of R4; owner-session decision D-V12-L2-1
    item 4: every real-data access refuses rows after 2025-12-08 before it queries, or names a batch whose vault_open line is
    registered. V0.11's _run took no end at all: every path ran to the data end, and each batch cut it and counted its S3 reads by hand,
    R 1.6's 29 vault openings): an end inside S3 is refused without an open vault, as bench_run and engine_close refuse it. Without the
    refusal the run would stop on 2025-12-08 anyway (inputs() cuts the inputs there) and would read no S3 bar, but under an end the
    caller did not ask for."""
    e = X.get('end')
    if e is not None and _vault() is None and lib.T(e) >= lib.S3[0]:
        raise lib.S3Refused(f"lib_engine._run: the end {lib.T(e)} lies in S3 (from 2025-12-09): register the batch's vault opening and call lib.s3_open('<batch>') (PREREG-2 2.9, D-V12-L2-1)")

def _run(ex='cex0', X=None, short=None, no_rf=False, capital=1000., start='2014-01-01', frozen=False, min_rule='auto', inp=None, **kw):
    """the frozen engine (frozen=True) or the hooked engine. X keys: f (target hook E5 -> E5), band, minabs, minfrac, minbtc, bid_mask,
    dep; V0.12 (L2-15): end (the last engine day of the path; hook vi) and cap_resets ([(time stamp, cap USD)]; hook v, the capped
    account; the result then carries set_aside, the amount set aside per engine day). short=None keeps V7's short; no_rf=True drops
    interest on cash. inp: inputs of reduced_inputs() (hook iii). V0.12 (L2-14): min_rule is a named rule (min_rule_name) and the
    result records it (r['min_rule']). V0.12 (L2 fix round of R1; the tz-aware class of V0.11 deviations D-D2-10, D-D10-15): start is
    normalized by _engine_start (a tz-aware Timestamp raised in the frozen engine)."""
    start = _engine_start(start)
    B = inputs(); I = B['I'] if inp is None else inp['I']; P = B['P'] if inp is None else inp['P']; TR = B['trips'] if inp is None else inp['trips']
    rf_ = B['RF'] * 0. if no_rf else B['RF']; k = dict(kw)
    if short is not None: k['short'] = short
    if frozen:
        return W7.simulate(I, start=start, capital=capital, F=B['F'], trips=TR[ex], rf=rf_, exchange=ex, funding=B['FUND'], P=P, **k)
    X = dict(X or {}); rule = min_rule_name(capital, min_rule)
    _end_guard(X)                                    # V0.12 (L2 fix round of R4, D-V12-L2-1 item 4): an end inside S3 is refused without an open vault
    if X.get('dep') is not None and np.shape(X['dep']) != (P.n,):      # last fix round (the class of finding B-6): the compiled engine reads one deposit per bar, unchecked
        raise ValueError(f"X['dep'] has the shape {np.shape(X['dep'])} for {P.n} bars (one value per bar: deposit_bars)")
    for a, b in MIN_RULES[rule].items(): X.setdefault(a, b)
    r = SIMX(X, I, start=start, capital=capital, F=B['F'], trips=TR[ex], rf=rf_, exchange=ex, funding=B['FUND'], P=P, **k)
    r['min_rule'] = rule if (X['minabs'], X['minbtc']) == (MIN_RULES[rule]['minabs'], MIN_RULES[rule]['minbtc']) else 'custom'
    if X.get('cap_resets'): r['set_aside'] = pd.Series(X['_aside'], index=I['idx'])
    return r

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
    return e[e.index <= _real_end(end, 'daily_value')]       # S3 guard: 2025-12-08 without an end (LAST_FULL with an open vault)

def engine_close(end=None):
    """the engine's daily close: P.C at the last 5-minute bar of each I['day'] (synth/verify_added_direction_notes/code/eng.py::daily_close),
    up to `end`; without it up to 2025-12-08 (S3 guard: the inputs are cut there), or up to LAST_FULL with an open vault (the store's
    2026-12-09 is a partial day); an end inside S3 is refused without one"""
    B = inputs(); day = np.asarray(B['I']['day']); C = np.asarray(B['P'].C, dtype=float)
    last = pd.Series(np.arange(len(day))).groupby(day).max()
    s = pd.Series(C[last.values], index=B['I']['idx'][last.index.values])
    return s[s.index <= _real_end(end, 'engine_close')]

# ------------------------------------------------------------------ 5. benchmark series (2.5, L.5)
BENCH = dict(V7ns=dict(short=0., no_rf=True), v7z=dict(short=0., no_rf=True, share=0.), v7q=dict(short=0., no_rf=True, share=.25), V7=dict(short=None, no_rf=False))
CAPITALS = (85., 250., 1000.)

def _start_key(start):
    """the start date as it appears in a benchmark file name: 'YYYY-MM-DD' for a start at 00:00 UTC (V0.11's names, e.g.
    bench_V7_85_cex0_2014-01-01.pkl), 'YYYY-MM-DDTHHMMSS' otherwise. V0.12 fix (L2 fix round of R1, verifier finding on L2-19; the time-stamp
    class of V0.11 deviations D-D2-10, D-D10-15 and of L2-19's A10 finding, D-D9-10): V0.11
    wrote the argument's str() into the name, so a Timestamp start ('2014-01-01 00:00:00+00:00') gave another cache key than the date
    string for the same day; the key now depends only on the UTC instant (lib.T: tz-naive = UTC, tz-aware converted)."""
    t = lib.T(start)
    return str(t.date()) if t == t.normalize() else t.strftime('%Y-%m-%dT%H%M%S')

def _capital_key(capital):
    """the capital as it appears in a benchmark file name: '85' for 85 USD (V0.11's names), '42.5' for 42.5 USD. V0.12 fix (last fix
    round, finding B-12 of the re-check on L2-15; the class of _start_key, no V0.11 deviation: V0.11 ran whole-dollar sizes only): the
    name held int(capital), so the paths of 42 and 42.5 USD shared one file and the later one replaced the earlier."""
    c = float(capital); return str(int(c)) if c == int(c) else repr(c)

def bench_path(name, capital, ex, start='2014-01-01'): return os.path.join(lib.CACHE, f'bench_{name}_{_capital_key(capital)}_{ex}_{_start_key(start)}.pkl')

def _bench_file(name, capital, ex, start):
    """the benchmark file of the current vault state (S3 guard): V0.11's name (bench_path) with an open vault, where the path runs to
    the data end; the same name with _s2 before .pkl without one, where it ends on 2025-12-08. A process never writes a path cut for
    its own state under the other state's name."""
    p = bench_path(name, capital, ex, start)
    return p if _vault() is not None else p[:-4] + '_s2.pkl'

def _cut_bench(d):
    """a stored benchmark path cut at the end of S2 before anything is computed from it (S3 guard): the daily rows up to 2025-12-08
    and the ledger rows up to the bar stamped 2025-12-09 00:00, which closes that engine day"""
    d = dict(d); d['days'] = d['days'][d['days'].index <= lib.S2[1]]
    L = d.get('L')
    if L is not None and len(L) and 'time' in L: d['L'] = L[np.asarray(L.time <= lib.S3[0])]
    return d

def build_benchmarks(key, start='2014-01-01', capitals=CAPITALS, costs=COSTS):
    """V7ns, v7z, v7q, V7 (frozen, with short and interest) and hold at each capital and cost; saved with their SHA-256"""
    out = {}
    for cap in capitals:
        for ex in costs:
            for nm, kw in BENCH.items():
                if nm == 'V7': r = run(ex, frozen=True, capital=cap, start=start, key=key, **{k: v for k, v in kw.items() if v is not None})
                else: r = run(ex, capital=cap, start=start, key=key, **kw)
                # V0.12 (L2 fix round of R1; D-D2-10, D-D10-15 class): the stored start is the file name's date key (V0.11 stored the argument as given)
                d = dict(days=r['days'], L=r['L'], name=nm, capital=cap, ex=ex, start=_start_key(start), min_rule=min_rule_X(cap) if nm != 'V7' else 'frozen engine (10 USD)')
                p = _bench_file(nm, cap, ex, start); pickle.dump(d, open(p, 'wb'), protocol=5); out[(nm, cap, ex)] = p
    c = engine_close(); c = c[c.index >= lib.T(start)]
    for cap in capitals:
        d = dict(days=pd.DataFrame(dict(value=cap * c / c.iloc[0])), name='hold', capital=cap, ex='none', start=_start_key(start))
        p = _bench_file('hold', cap, 'none', start); pickle.dump(d, open(p, 'wb'), protocol=5); out[('hold', cap, 'none')] = p
    return out

def bench(name, capital=85., ex='cex0', start='2014-01-01'):
    """a stored benchmark path (build_benchmarks). S3 guard: without an open vault the file written for that state (_bench_file), or a
    whole-span file (V0.11's name) cut at the end of S2 on load; with one, the whole-span file"""
    if _vault() is not None: return pickle.load(open(bench_path(name, capital, ex, start), 'rb'))
    p = _bench_file(name, capital, ex, start)
    if os.path.exists(p): return pickle.load(open(p, 'rb'))
    return _cut_bench(pickle.load(open(bench_path(name, capital, ex, start), 'rb')))

# ---- window-start benchmarks and the capped account (V0.12: L2-15, PREREG-2 2.5)
# V0.12 fix (L2-15; V0.11 deviation D-L18 and R 2.26's flag: V0.11's 85 and 250 USD benchmark paths all started on 2014-01-01, so in S2
# they described an account grown far above its stated size, on which the price-dependent minimum never bound; D14.4 (b)'s books
# compounded from 2014 the same way): bench_run(name, capital, start=<a window's first day>, end=<its last day>) runs each benchmark path
# fresh from the window's first day (a fresh engine run, so the minimum binds on the stated size as it does today), and with resets the
# capped account: the capital reset to the stated size at each reset date (each year start or window start), the excess set aside
# (engine hook v; an account at or below its size is not touched, so the capped path equals the uncapped one while it is below the cap).
# The capped path's daily return is the flow-neutral return of L2-21 with the set-aside amount as an outflow (bench_returns).
WINDOW_BOUNDS = dict(S1=('2014-01-01', '2021-12-31'), S1i=('2018-01-01', '2021-12-31'), S2=('2022-01-01', '2025-12-08'))   # PREREG-2 2.3

def reset_dates(start, end=None, resets='year'):
    """the reset dates of the capped account strictly after `start` and not after `end`: 'year' = every 1 January; 'window' = the first
    day of each window of WINDOW_BOUNDS; a list = those dates; None = no reset (the uncapped path)"""
    if resets is None: return []
    a = lib.T(start).normalize(); z = lib.T(end).normalize() if end is not None else _real_end(None, 'reset_dates')   # S3 guard: 2025-12-08 unless a vault is open
    if resets == 'year': ds = list(pd.date_range(pd.Timestamp(a.year + 1, 1, 1, tz='UTC'), z, freq='YS'))
    elif resets == 'window': ds = sorted({lib.T(w[0]) for w in WINDOW_BOUNDS.values()})
    else: ds = sorted(lib.T(x).normalize() for x in resets)
    return [d for d in ds if a < d <= z]

def bench_key(name, capital, ex, start, end=None, resets=None, min_rule='auto'):
    """the file name stem of a window or capped benchmark path. V0.12 fix (last fix round, finding B-12 of the re-check on L2-15): the
    start by its date key (_start_key: a start inside a day keeps its time) and the capital with its fraction (_capital_key); the
    first version kept the start's date and the whole dollars only, so two different paths could share one file."""
    rs = 'none' if not resets else (resets if isinstance(resets, str) else 'list' + lib.sha256_bytes(','.join(str(d.date()) for d in reset_dates(start, end, resets)).encode())[:8])
    return f'benchw_{name}_{_capital_key(capital)}_{ex}_{_start_key(start)}_{"open" if end is None else lib.T(end).date()}_{rs}_{min_rule_name(capital, min_rule)}'

def bench_run(name, capital=85., ex='cex0', start='2014-01-01', end=None, resets=None, min_rule='auto', key=None, save=True):
    """one benchmark path run fresh from `start` (a window's first day) to `end` (its last day; None = the data end), uncapped
    (resets=None) or capped at `capital` on the reset dates (reset_dates). V7ns, v7z, v7q through the hooked engine; V7 (short and
    interest on cash) through the hooked engine with the frozen engine's flat 10 USD minimum (min10), which A1 shows equals the frozen
    engine; hold = capital x close / first close (capping a holding sets aside the excess and leaves its return unchanged). An engine
    path's first row is the engine's start-day row: the engine day before `start`, at the stated capital (the bar stamped `start` 00:00
    closes the previous engine day, where a fresh engine run starts; V0.11's D-B4-16), so the window's first day carries a return on the
    stated capital. Hold is P 2.5's, unchanged (PREREG-2 2.5): 'BTC bought at the first daily close of the window', so its first row is
    the window's first day at the stated capital and its first return falls on the window's second day (V0.11's build_benchmarks).
    Returns and caches dict(days, L, set_aside, name, capital, ex, start, end, resets, min_rule). Needs a registered key (the engine
    runs are guarded)."""
    # S3 guard (D-V12-L2-1): without an open vault a path 'to the data end' ends on 2025-12-08 (the inputs are cut there) and its file
    # name says so; an end inside S3 is refused. With an open vault end=None is V0.11's 'open' path to the data end.
    if end is None and _vault() is None: end = str(lib.S2[1].date())
    elif end is not None: _real_end(end, 'bench_run')
    rd = reset_dates(start, end, resets); caps = [(d, float(capital)) for d in rd]
    if name == 'hold':
        lib.register().require(key)
        # V0.12 fix (L2 fix round of R4, verifier finding on L2-15; the rule is V0.11's P 2.5, which PREREG-2 2.5 keeps 'as P 2.5,
        # unchanged': 'Hold: BTC bought at the first daily close of the window', V0.11's build_benchmarks with c.index >= start):
        # sub-batch R4's first version bought at the close of the engine day before the window (the engine paths' start-day row), which
        # gave the window's first day a hold return that P 2.5's hold does not have. The first row is now the window's first day.
        c = engine_close(end); c = c[c.index >= lib.T(start).normalize()]
        raw = capital * c / c.iloc[0]                             # the uncapped holding, bought at the first daily close of the window
        fac = pd.Series(1., index=c.index); aside = pd.Series(0., index=c.index); f = 1.
        for d, cap in caps:                                       # the excess over the cap at the close before the reset day is set aside
            prev = raw[raw.index < d]
            if d in fac.index and len(prev) and prev.iloc[-1] * f > cap:
                aside[d] = prev.iloc[-1] * f - cap; f = cap / prev.iloc[-1]
            fac.loc[fac.index >= d] = f
        v = raw * fac
        d_ = dict(days=pd.DataFrame(dict(value=v)), L=None, set_aside=aside, name='hold', capital=capital, ex='none', start=_start_key(start),
                  end=None if end is None else str(lib.T(end).date()), resets=[str(x.date()) for x in rd], min_rule='none')
    else:
        kw = dict(BENCH[name]); rule = 'min10' if name == 'V7' else min_rule
        X = dict(end=end) if end is not None else {}
        if caps: X['cap_resets'] = caps
        r = run(ex, X=X, capital=capital, start=start, min_rule=rule, key=key, **{k_: v_ for k_, v_ in kw.items() if v_ is not None})
        aside0 = r.get('set_aside', pd.Series(0., index=r['days'].index)); aside = aside0.reindex(r['days'].index).fillna(0.)
        if not aside0.index[np.asarray(aside0 != 0.)].isin(r['days'].index).all():     # L2 fix round of R4 (the unaligned-flow finding on L2-21): never dropped silently
            raise RuntimeError('bench_run: an amount was set aside on a day that the path does not hold')
        d_ = dict(days=r['days'], L=r['L'], set_aside=aside, name=name, capital=capital, ex=ex, start=_start_key(start),
                  end=None if end is None else str(lib.T(end).date()), resets=[str(x.date()) for x in rd], min_rule=r['min_rule'])
    if save:
        p = os.path.join(lib.CACHE, bench_key(name, capital, ex, start, end, resets, 'min10' if name == 'V7' else min_rule) + '.pkl')
        pickle.dump(d_, open(p, 'wb'), protocol=5); d_['path'] = p
    return d_

def bench_window(name, capital=85., ex='cex0', window='S2', resets=None, min_rule='auto'):
    """a cached window-start benchmark path (bench_run with the window's first and last day), loaded; run bench_run first"""
    a, z = WINDOW_BOUNDS[window]
    return pickle.load(open(os.path.join(lib.CACHE, bench_key(name, capital, ex, a, z, resets, 'min10' if name == 'V7' else min_rule) + '.pkl'), 'rb'))

def bench_returns(d):
    """the daily return of a benchmark path (window-start or capped): the flow-neutral return of L2-21, r_d = (V_d - V_{d-1} - F_d) /
    (V_{d-1} + F_d), with F_d = - the amount set aside at the start of day d (a capped path's reset); the path's first day has no return"""
    v = d['days'].value; a = d.get('set_aside')
    # L2 fix round of R4 (verifier finding on L2-21): the set-aside series goes to flow_neutral_returns as it is; an amount set aside on
    # a day that the path does not hold raises there (the first version reindexed it here, which would have dropped it silently)
    return lib.flow_neutral_returns(v, None if a is None else -a)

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
    # V0.12 (time-unit helper: the systemic fix after V0.11 deviations D-B1-16, D-B10-3, D-D3-9, D-D9-10, D-D10-12; V0.11's Timestamp.value arithmetic here was right, so a refactor for the lint)
    def idx(self, ts): return int(np.searchsorted(self.em, lib.epoch_min(lib.T(ts))))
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

# V0.12 fix (L2-23; last fix round, finding B-6 of the re-check; V0.11's harvest sleeve had the same gap, out/B4 D-B4-3's port copied it):
# the compiled kernels have no bounds check, so a per-bar input shorter than the bars was read past its end and the ladder was wrong
# without an error. It matters more since the S3 guard: the engine inputs have two lengths, cut without an open vault and whole with one.
# Every per-bar input now goes through _per_bar: one value per bar, on the bars' own stamps when it is dated, and nothing missing except a
# volatility (NaN: no buy). A missing gate value is refused too: numpy reads NaN as True, which would open the gate.
def _per_bar(x, n, idx, what, dflt=None, dt=np.float64, nan_ok=False):
    """a per-bar input of the harvest kernels as an array with exactly one value for each of the n bars (idx: their UTC stamps): None
    gives dflt and a scalar its value on every bar; anything else must hold n values, a dated Series on the same stamps (UTC instants),
    and, unless nan_ok, no missing one. ValueError otherwise."""
    if x is None: x = dflt
    if np.ndim(x) == 0: a = np.full(n, x)
    else:
        if isinstance(x, (pd.Series, pd.DataFrame)) and isinstance(x.index, pd.DatetimeIndex) and not (len(x) == n and bool(np.all(np.asarray(utc_index(x.index) == idx)))):
            raise ValueError(f'{what}: its {len(x)} time stamps are not those of the {n} bars')
        a = np.asarray(x)
        if a.shape != (n,): raise ValueError(f'{what}: {a.shape} values for {n} bars (one value per bar)')
    if not nan_ok and bool(np.any(pd.isna(a))): raise ValueError(f'{what}: {int(np.sum(pd.isna(a)))} missing value(s)')
    return np.ascontiguousarray(a.astype(dt))

def _harvest_sleeve(b5, vol5, gate, budget, fee=.0025, params=None, minabs=MIN_USD, minbtc=0., N=20, eps=.0005, cap=.1, s=0, e=None):
    """the harvest sleeve on 5-minute bars b5 (high, low, close, volume), vol5 = the previous day's 30-day SD of daily log returns per bar,
    gate per bar (bool), each with one value per bar (_per_bar); s, e: the bars run, 0 <= s < e <= len(b5). Returns daily equity (by b5
    day) and the lot log."""
    p = dict(k=1., m=2., widen=1.); p.update(params or {})
    n = len(b5); e = n if e is None else e; idx = utc_index(b5.index)
    if not 0 <= int(s) < int(e) <= n: raise ValueError(f'harvest_sleeve: bars {s}..{e} of {n}')
    # V0.12 fix (L2 fix round of R4; the tz class of V0.11 deviations D-D2-10 and D-D10-15, L2-12): the engine day of each bar through
    # engine_days, which takes the index to UTC first. V0.11 floored the index in its own zone here, the defect the R4 verifier found in
    # engine_days; for a UTC or tz-naive index the day numbers are unchanged.
    day, _ = engine_days(b5.index)
    nd = int(day[-1]) + 1
    k = np.full(n, float(p['k'])); m = np.full(n, float(p['m'])); w = np.full(n, float(p['widen']))
    r = harvest_engine(b5.high.values.astype(float), b5.low.values.astype(float), b5.close.values.astype(float), b5.volume.values.astype(float),
                       _per_bar(vol5, n, idx, 'vol5', nan_ok=True), _per_bar(gate, n, idx, 'gate', dt=np.bool_), k, m, w, int(N), float(fee), float(eps), float(cap), float(budget), int(s), int(e), day, nd, float(minabs), float(minbtc))
    return dict(eq=r[0], pnl=r[1], open=r[2], ent=r[3], qty=r[4], ev=pd.DataFrame(dict(t=r[5], side=r[6], px=r[7], q=r[8])), day=day)

harvest_sleeve = lib.guarded(_harvest_sleeve)

# ---- the harvest port with rest memory (V0.12: L2-23, PREREG-2 section 7's shared construction, elements 1-6 and 9)
# V0.12 fix (L2-23; V0.11's harvest port, lib_engine.harvest_engine and b4_core.hv_sim (out/B4 D-B4-3), fills in the same bar at a
# level whose anchor already includes that bar's close, a look-ahead against PREREG-2 2.7 L1 and L12; hvgate.step with rest=None has
# the same defect): harvest_port_kernel with rest=True is section 7's construction:
#   element 3 (rest memory): the buy level, its 0.5% re-price check, the lot size W / N (W = cash + lots at the close) and N are set at
#     the close of bar b-1 from the state known then (anchor, lots, the per-day vol, gate, k, m, widen and size share of bar b, each
#     known at the previous engine close) and rest; the level fills from bar b on, when bar b's low trades below level x (1 - through).
#     A level that moved by more than 0.5% between two closes is re-priced and rests anew from the next bar (hvgate.step's rest rule).
#     Within a bar the order is the frozen one: the sells, then the anchor update, then at most one buy at the level, size and N set at
#     the close of b-1; bar b's close and its sells enter the state at the close of bar b, so they act from bar b+1;
#   element 4: the trade-through eps for buys and sells (0.05% primary; 0.10%, 0.15%, 1 bp readings);
#   element 5: a fill takes at most cap (10%) of the bar's volume and a buy needs at least 20% of its lot fillable (harvest_engine's
#     arithmetic); a bar with zero volume never fills;
#   element 6 (taker branch): a level at or above the market when it is placed, i.e. level >= close x (1 + half-spread) at the close of
#     b-1 (the ask analogue of hvgate's 'level >= ask'), buys at bar b's open x (1 + half-spread) at the taker fee; the lot's target is
#     taken from its level and its entry (the next level's reference) is the fill price, as hvgate.step books a taker lot;
#   element 9: N = Nfix (nrule 0) or min(nmax, floor(value / (minimum at the close x 1.02))) (nrule 1, harvest.Ladder.n_allowed with
#     the minimum max(minabs, minbtc x price)); a buy needs its lot >= max(minabs, minbtc x fill price) (harvest_engine's minimum);
#   the 'soft' share (hvgate.size_for / step, H61-3): a lot of size share < 1 is raised to the minimum x 1.02 and never above the full lot.
# rest=False is harvest_engine's same-bar arithmetic exactly (the frozen same-bar fill reading, counted, G8): with nrule 0, size share 1,
# fee_m = the frozen fee and floor = 2 fee + 0.3% it equals lib_engine.harvest_engine lot for lot (L2-23's acceptance test), as
# b4_core.hv_sim's port did with every hook neutral.
@njit(cache=False)
def harvest_port_kernel(O, H, L, C, V, half, vol, gate, size, k, m, widen, day, nd, s, e, cash0, fee_m, fee_t, eps, cap, floor,
                        minabs, minbtc, nrule, Nfix, nmax, rest):
    """one harvest ladder on bars s..e-1 (see the comment above). Returns the daily arrays (value, lots value, cash, N, open lots, buys,
    sells, taker buys, volume-capped fills), the event log in harvest_engine's order (bar, side +1 buy / -1 sell, price, qty) with the
    lot id, how (1 maker, 2 taker, 0 sell), the dollars (spent for a buy, received for a sell), the lot's level and target and the
    volume-cap flag, the closed lots (id, pnl = target x (1 - maker fee) / (entry x (1 + entry fee)) - 1, harvest_engine's per-unit
    formula, the entry fee being the maker or the taker fee) and the open lots at the end."""
    cash = cash0; qty = np.zeros(nmax + 1); ent = np.zeros(nmax + 1); lvl = np.zeros(nmax + 1); tp = np.zeros(nmax + 1)
    spent = np.zeros(nmax + 1); got = np.zeros(nmax + 1); efee = np.zeros(nmax + 1); lid = np.zeros(nmax + 1, np.int64); nl = 0; seq = 0; anchor = C[s]
    okind = 0; R = 0.; Z = 0.; ON = 0                     # the order set at the last close: 0 none, 1 resting at R, 2 taker at the next open
    eq = np.full(nd, np.nan); lvd = np.full(nd, np.nan); cad = np.full(nd, np.nan); Nd = np.full(nd, np.nan); nld = np.full(nd, np.nan)
    nbuy = np.zeros(nd); nsell = np.zeros(nd); ntak = np.zeros(nd); ncap = np.zeros(nd)
    et = [0][:0]; es = [0][:0]; ep = [0.0][:0]; eqq = [0.0][:0]; eid = [0][:0]; ehow = [0][:0]; eusd = [0.0][:0]; elv = [0.0][:0]; etp = [0.0][:0]; ecap = [0][:0]
    pnl = [0.0][:0]; pid = [0][:0]
    for t in range(s, e):
        d = day[t]
        i = 0                                             # 1. the sells (frozen order, harvest_engine's arithmetic and volume cap)
        while i < nl:
            if H[t] > tp[i] * (1 + eps) and V[t] > 0:
                q = min(qty[i], cap * V[t]); capped = 1 if q < qty[i] else 0; g = q * tp[i] * (1 - fee_m); cash += g; got[i] += g; qty[i] -= q
                et.append(t); es.append(-1); ep.append(tp[i]); eqq.append(q); eid.append(lid[i]); ehow.append(0); eusd.append(g); elv.append(lvl[i]); etp.append(tp[i]); ecap.append(capped)
                ncap[d] += capped
                if qty[i] <= 1e-12:
                    pnl.append(tp[i] * (1 - fee_m) / (ent[i] * (1 + efee[i])) - 1); pid.append(lid[i]); nsell[d] += 1     # harvest_engine's per-unit formula
                    for j in range(i, nl - 1):
                        qty[j] = qty[j + 1]; ent[j] = ent[j + 1]; lvl[j] = lvl[j + 1]; tp[j] = tp[j + 1]; spent[j] = spent[j + 1]; got[j] = got[j + 1]; efee[j] = efee[j + 1]; lid[j] = lid[j + 1]
                    nl -= 1; continue
            i += 1
        LV = 0.
        for j in range(nl): LV += qty[j] * C[t]
        if nl == 0: anchor = max(anchor, C[t])            # 2. the anchor update (frozen order)
        if rest:                                          # 3. at most one buy: the order set at the close of t-1
            if okind > 0 and V[t] > 0 and nl < ON and cash > 1e-9:
                fill = False; px = R; fee = fee_m; how = 1
                if okind == 2:
                    fill = True; px = O[t] * (1 + half[t]); fee = fee_t; how = 2
                elif L[t] < R * (1 - eps):
                    fill = True
                if fill:
                    target = min(Z, cash); mx = cap * V[t] * px
                    if target >= max(minabs, minbtc * px) and mx >= .2 * target:
                        amt = min(target, mx); q = amt / (px * (1 + fee)); seq += 1
                        qty[nl] = q; ent[nl] = px; lvl[nl] = R; tp[nl] = R * (1 + max(m[t] * vol[t], floor)); spent[nl] = amt; got[nl] = 0.; efee[nl] = fee; lid[nl] = seq; nl += 1; cash -= amt
                        capped = 1 if amt < target else 0
                        et.append(t); es.append(1); ep.append(px); eqq.append(q); eid.append(seq); ehow.append(how); eusd.append(amt); elv.append(R); etp.append(tp[nl - 1]); ecap.append(capped)
                        nbuy[d] += 1; ncap[d] += capped
                        if how == 2: ntak[d] += 1
                        okind = 0
        else:                                             # harvest_engine's same-bar arithmetic (the frozen same-bar reading)
            v = vol[t]; W = cash + LV; mn = max(minabs, minbtc * C[t])
            N = Nfix
            if nrule == 1: N = max(0, min(nmax, int(W / (mn * 1.02)))) if mn > 0 else nmax
            Nd[d] = N
            if v == v and nl < N and cash > 1e-9 and gate[t] and size[t] > 0:
                s0 = max(k[t] * v, .01); ref = anchor if nl == 0 else ent[nl - 1]; lv = ref * (1 - min(.6, s0 * widen[t] ** nl))
                if L[t] < lv * (1 - eps) and V[t] > 0:
                    full = min(cash, W / N, W - LV); target = full * size[t]
                    if size[t] < 1 and mn > 0 and target < mn * 1.02: target = min(full, mn * 1.02)
                    mx = cap * V[t] * lv
                    if target >= max(minabs, minbtc * lv) and mx >= .2 * target:
                        amt = min(target, mx); q = amt / (lv * (1 + fee_m)); seq += 1
                        qty[nl] = q; ent[nl] = lv; lvl[nl] = lv; tp[nl] = lv * (1 + max(m[t] * v, floor)); spent[nl] = amt; got[nl] = 0.; efee[nl] = fee_m; lid[nl] = seq; nl += 1; cash -= amt
                        capped = 1 if amt < target else 0
                        et.append(t); es.append(1); ep.append(lv); eqq.append(q); eid.append(seq); ehow.append(1); eusd.append(amt); elv.append(lv); etp.append(tp[nl - 1]); ecap.append(capped)
                        nbuy[d] += 1; ncap[d] += capped
        LVc = 0.                                          # 4. the close of bar t: the day's value, and (rest) the order for bar t+1
        for j in range(nl): LVc += qty[j] * C[t]
        eq[d] = cash + LVc; lvd[d] = LVc; cad[d] = cash; nld[d] = nl
        if rest:
            okind_new = 0
            if t + 1 < e:
                b = t + 1; W = cash + LVc; mn = max(minabs, minbtc * C[t])
                N = Nfix
                if nrule == 1: N = max(0, min(nmax, int(W / (mn * 1.02)))) if mn > 0 else nmax
                Nd[d] = N
                v = vol[b]
                if v == v and nl < N and cash > 1e-9 and gate[b] and size[b] > 0:
                    s0 = max(k[b] * v, .01); ref = anchor if nl == 0 else ent[nl - 1]; lv = ref * (1 - min(.6, s0 * widen[b] ** nl))
                    full = min(cash, W / N, W - LVc); amt = full * size[b]
                    if size[b] < 1 and mn > 0 and amt < mn * 1.02: amt = min(full, mn * 1.02)
                    if amt > 1e-9 and amt >= max(minabs, minbtc * lv):   # a lot under the minimum is no order (hvgate cancels it);
                        # hvgate.step's order of checks: the re-price check of the resting level first,
                        if okind == 1 and abs(R / lv - 1) <= .005:
                            okind_new = 1                 # it moved by 0.5% or less: it keeps resting (size and N refreshed)
                        elif lv >= C[t] * (1 + half[t]):
                            okind_new = 2; R = lv         # a level placed at or above the market: a taker buy at the next bar's open
                        else:
                            okind_new = 1; R = lv         # placed or re-priced: it rests from the next bar
                        Z = amt; ON = N
            okind = okind_new
    return (eq, lvd, cad, Nd, nld, nbuy, nsell, ntak, ncap, np.array(et), np.array(es), np.array(ep), np.array(eqq), np.array(eid), np.array(ehow),
            np.array(eusd), np.array(elv), np.array(etp), np.array(ecap), np.array(pnl), np.array(pid), nl, ent[:nl].copy(), qty[:nl].copy(), lid[:nl].copy(),
            spent[:nl].copy(), lvl[:nl].copy(), tp[:nl].copy())

def utc_index(index):
    """a time index as a UTC DatetimeIndex, at its own resolution: tz-naive stamps are taken as UTC, tz-aware ones converted (lib.T's
    convention for an index; L2-12, V0.11 deviations D-D2-10 and D-D10-15)"""
    i = pd.DatetimeIndex(index)
    return i.tz_localize('UTC') if i.tz is None else i.tz_convert('UTC')

def engine_days(index):
    """the engine day of each right-labelled bar stamp (the bar stamped D+1 00:00 UTC closes engine day D) as day numbers from the first
    bar's day, and the days as a UTC DatetimeIndex; resolution-independent (Timedelta arithmetic; L2-19). V0.12 fix (L2 fix round of R4,
    verifier finding on L2-23; the tz class of V0.11 deviations D-D2-10 and D-D10-15 that L2-12 fixed in lib.T): the index is taken to
    UTC before the day is floored. Sub-batch R4's first version floored a tz-aware index in its own zone and converted afterwards, so
    bars indexed in another zone (the same instants) got engine days that began at local midnight, and the daily table of the harvest
    port closed on the wrong bars."""
    i = utc_index(index); lab = (i - pd.Timedelta(seconds=1)).floor('D'); d0 = lab[0]
    day = ((lab - d0).days).values.astype(np.int64)
    days = pd.DatetimeIndex(d0 + pd.to_timedelta(np.arange(int(day[-1]) + 1), unit='D'))
    return day, days

def _harvest_port(b5, vol5, gate5=None, budget=500., fee_m=0., fee_t=None, half5=2.2e-4, size5=None, params=None, k5=None, m5=None, w5=None,
                  eps=.0005, cap=.1, floor=None, min_rule='cexmin', nrule=1, Nfix=20, nmax=20, rest=True, start=None, end=None):
    """the harvest ladder of PREREG-2 section 7 on 5-minute bars b5 (open, high, low, close, volume; right-labelled, UTC, any index
    resolution): rest=True is the construction with rest memory (primary), rest=False the frozen same-bar arithmetic (counted reading).
    vol5: per bar, the previous engine close's 30-day SD of daily log returns; gate5: per bar, the meta_gate (default open); size5: per bar,
    the R3 share of the lot (1 full, 0.25 soft, 0 none; default 1); params or k5 / m5 / w5: k, m, widen (default 1, 2, 1); half5: the
    half-spread per bar or a scalar (2.2 bp); fee_m: the maker fee (resting buys and target sells), fee_t: the taker fee (default fee_m);
    floor: the target floor (default 2 x fee_m + 0.3%, the stage-0 floor); min_rule: 'cexmin' (the harvest arms at every size, 2.6) or
    'min10'; start / end: the first bar at or after start and the last engine day included. Every per-bar input holds one value for each
    bar of b5, also when start or end leaves bars out (_per_bar: a wrong length, other stamps or a missing value, a NaN volatility
    apart, raises ValueError). Returns dict(daily (by engine day), events, lots, open_end, pnl)."""
    # L2 fix round of R4 (verifier finding on L2-23, the tz class of L2-12): the bar index in UTC (utc_index) for the engine days, the
    # start and end searches and every stamp written to the event log and the lots table, whatever zone the bars came in
    n = len(b5); idx = utc_index(b5.index); day, days = engine_days(idx); nd = len(days)
    if fee_t is None: fee_t = fee_m
    if floor is None: floor = 2 * fee_m + .003
    p = dict(k=1., m=2., widen=1.); p.update(params or {})
    arr = lambda x, dflt, what, **k: _per_bar(x, n, idx, 'harvest_port: ' + what, dflt, **k)
    O = b5['open'].values.astype(np.float64) if 'open' in b5 else b5['close'].shift(1).fillna(b5['close'].iloc[0]).values.astype(np.float64)
    s = 0 if start is None else int(np.searchsorted(idx, lib.T(start)))
    e = n if end is None else int(np.searchsorted(idx, lib.T(end).normalize() + pd.Timedelta(days=1), side='right'))
    if not s < e: raise ValueError(f'harvest_port: no bar between start {start} and end {end}')
    if min_rule == 'auto': raise ValueError("the harvest port takes a named minimum-order rule ('cexmin' for the harvest arms at every size, 2.6; or 'min10')")
    mr = MIN_RULES[min_rule_name(1000., min_rule)]
    r = harvest_port_kernel(np.ascontiguousarray(O), b5.high.values.astype(np.float64), b5.low.values.astype(np.float64), b5.close.values.astype(np.float64),
                            b5.volume.values.astype(np.float64), arr(half5, 2.2e-4, 'half5'), arr(vol5, np.nan, 'vol5', nan_ok=True), arr(gate5, True, 'gate5', dt=np.bool_), arr(size5, 1., 'size5'),
                            arr(k5, float(p['k']), 'k5'), arr(m5, float(p['m']), 'm5'), arr(w5, float(p['widen']), 'w5'), day, nd, s, e, float(budget), float(fee_m),
                            float(fee_t), float(eps), float(cap), float(floor), float(mr['minabs']), float(mr['minbtc']), int(nrule), int(Nfix), int(nmax), bool(rest))
    daily = pd.DataFrame(dict(value=r[0], lots_value=r[1], cash=r[2], N=r[3], open=r[4], buys=r[5], sells=r[6], taker=r[7], capped=r[8]), index=days)
    daily = daily[daily.value.notna()]
    ev = pd.DataFrame(dict(bar=r[9].astype(np.int64), side=r[10].astype(np.int64), px=r[11], q=r[12], id=r[13].astype(np.int64), how=r[14].astype(np.int64),
                           usd=r[15], level=r[16], tp=r[17], capped=r[18].astype(np.int64)))
    ev.insert(0, 't', idx[ev.bar.values] if len(ev) else pd.DatetimeIndex([], tz='UTC'))
    ev['day'] = days[day[ev.bar.values]] if len(ev) else pd.DatetimeIndex([], tz='UTC')
    buys = ev[ev.side > 0].set_index('id'); sells = ev[ev.side < 0]
    lots = pd.DataFrame(dict(t0=buys.t, day0=buys.day, bar0=buys.bar, level=buys.level, ent=buys.px, q=buys.q, spent=buys.usd, tp=buys.tp, how=buys.how))
    closed = pd.Series(r[19], index=pd.Index(r[20].astype(np.int64), name='id'))
    g = sells.groupby('id'); lots['got'] = g.usd.sum().reindex(lots.index).fillna(0.); lots['parts'] = g.usd.size().reindex(lots.index).fillna(0).astype(np.int64)
    bar1 = g.bar.max().reindex(lots.index); lots['closed'] = lots.index.isin(closed.index); lots['pnl'] = closed.reindex(lots.index)
    cl = lots.closed.values; b1 = bar1.values
    lots['bar1'] = np.where(cl, np.nan_to_num(b1, nan=-1.), -1.).astype(np.int64)
    lots['t1'] = pd.DatetimeIndex([idx[int(x)] if x >= 0 else pd.NaT for x in lots.bar1.values], tz='UTC') if len(lots) else pd.DatetimeIndex([], tz='UTC')
    lots['day1'] = pd.DatetimeIndex([days[day[int(x)]] if x >= 0 else pd.NaT for x in lots.bar1.values], tz='UTC') if len(lots) else pd.DatetimeIndex([], tz='UTC')
    return dict(daily=daily, events=ev, lots=lots, pnl=r[19], open_end=dict(n=int(r[21]), ent=r[22], q=r[23], id=r[24], spent=r[25], level=r[26], tp=r[27]),
                days=days, day=day, s=s, e=e, rest=bool(rest))

harvest_port = lib.guarded(_harvest_port)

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
    st = _vault()
    if _SB and _SB.get('s3_state', st) != st: _SB.clear()          # S3 guard: built from inputs() and lib.premium(), both cut unless a vault is open
    if not _SB:
        B = inputs(); I = B['I']; pr = lib.premium(); pr.index = pr.index.floor('D'); _SB['s3_state'] = st
        idx = I['idx']; day = np.asarray(I['day']); nb = np.asarray(I['newday'])
        po = pr.open.reindex(idx).fillna(0.).values; pc = pr.close.reindex(idx).fillna(0.).values
        _SB['PO'] = po[day].astype(np.float64); _SB['PV'] = np.where(nb, po[day], pc[day]).astype(np.float64)
        Hh = np.asarray(B['P'].H, dtype=np.float64); _SB['DH'] = pd.Series(Hh).groupby(day).transform('max').values.astype(np.float64)
        _SB['ZERO'] = np.zeros(len(Hh))
    return _SB

def _run_short(X, ex='cex0', start='2018-01-01', capital=85., basis=False, rf=None, fund=None, **kw):
    """the short-leg engine (ilib_r.run_i): kw to simulate (short, short_below, perp_cost, haircut, share...). rf None = no interest.
    V0.12 (L2 fix round of R1, verifier finding on L2-19; the tz-aware class of V0.11 deviations D-D2-10, D-D10-15): start is normalized by
    _engine_start (a tz-aware Timestamp raised in the
    frozen simulate's pd.Timestamp(start, tz='UTC'))"""
    start = _engine_start(start)
    B = inputs(); SB = short_bars(); rf_ = B['RF'] * 0. if rf is None else rf
    pO = SB['PO'] if basis else SB['ZERO']; pV = SB['PV'] if basis else SB['ZERO']
    return SIMI(np.asarray(X, dtype=np.float64), pO, pV, SB['DH'], B['I'], start=start, capital=capital, F=B['F'], trips=B['trips'][ex], rf=rf_, exchange=ex,
                funding=(B['FUND'] if fund is None else fund), P=B['P'], **kw)

run_short = lib.guarded(_run_short)
