"""research_V0.11 batch D10, engine part: D10.1 (one bad bar and the daily decision; the cross-venue data-quality monitor) and D10.6
(warm-up invariance). Imported by b_D10.py; nothing here runs on import. The frozen engine is imported read-only through lib_engine
(its source is never edited); the V3 core target is rebuilt here by a fast path whose exactness against the frozen V.build is checked
in the run (D-D10-3)."""
import os, sys, time, argparse
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib
import lib_engine as LE
from sklearn.ensemble import HistGradientBoostingClassifier as HGB

W7 = LE.W7; V = W7.V; M = V.M
CM_FEAT = ('CapMVRVCur', 'AdrActCnt', 'HashRate', 'TxTfrCnt', 'FlowInExNtv', 'FlowOutExNtv', 'SplyCur')    # what the frozen features read
CMP = os.path.join(lib.FROZEN, 'cm_btc.csv')
DAY = pd.Timedelta(days=1)


# ====================================================================================== the V3 core target, fast path (D-D10-3)
def read_cm():
    cm = pd.read_csv(CMP, parse_dates=['time']).set_index('time'); cm.index = cm.index.tz_localize('UTC')
    return cm


def gal_targets_reuse(px, F, th, start, cache=None, first_aff=None, store=None):
    """copy of the frozen reverse_bot_v2.gal_targets with one change: a quarter whose refit date a is on or before first_aff (the first
    row whose features or price differ from the clean run) reuses the clean fit, which is identical because the training rows (px and F
    before a) are unchanged and the fit is deterministic (random_state 0, no early stopping). store: dict to keep each quarter's fit."""
    tgt = pd.Series(np.nan, index=px.index)
    refits = pd.date_range(pd.Timestamp(start, tz='UTC'), px.index[-1] + pd.Timedelta(days=92), freq='QS')
    for a, b in zip(refits[:-1], refits[1:]):
        if cache is not None and first_aff is not None and a <= first_aff and a in cache:
            fit = cache[a]
        else:
            hist = px[px.index < a]; fit = None
            if len(hist) >= 400:
                y = M.labels(hist.values, th); ok = ~np.isnan(y)
                if ok.sum() >= 300 and len(set(y[ok])) >= 2:
                    Xt = F.loc[hist.index].values[ok]; use = ~np.all(np.isnan(Xt), axis=0); Xt = Xt[:, use]
                    m = HGB(max_iter=100, learning_rate=.05, max_depth=3, min_samples_leaf=30, l2_regularization=1, early_stopping=False, random_state=0).fit(Xt, y[ok].astype(int))
                    fit = (m, use)
        if store is not None: store[a] = fit
        if fit is None: continue
        m, use = fit; seg = (px.index >= a) & (px.index < b)
        if seg.any():
            p = m.predict_proba(F.values[seg][:, use])[:, 1]; tgt[seg] = np.round(np.clip((p - .3) / .4, 0, 1) * 4) / 4
    return tgt


def core_E(d, cm, start, cache=None, first_aff=None, store=None):
    """the frozen V3 build's E (reverse_bot_v3.build: px, features, gal_targets, trend_basket, value_percentile) on daily bars d"""
    idx = d.index; pre = cm.PriceUSD.dropna(); pre = pre[pre.index < idx[0]]; px = pd.concat([pre, d.close])
    F = M.features(px, pd.concat([pd.Series(np.nan, index=pre.index), d.volume]), cm)
    ml = gal_targets_reuse(px, F, .2, start, cache, first_aff, store).reindex(idx); rule = M.trend_basket(px).reindex(idx)
    E = ((rule + ml.fillna(rule)) / 2 * 4).round() / 4; q = M.value_percentile(F).reindex(idx)
    E = E.where(~(q < .10), np.maximum(E, .75)); E = E.where(~(q > .90), np.minimum(E, .5))
    return E


def daily_bars(m):
    m = m[m.index <= m.index[-1].floor('5min')]; d = M.bars(m, '1D'); d.index = d.index - DAY
    return d


class Clean:
    """the clean inputs and the clean E / Ec, built once (b_D10 forks its workers after this)"""
    def __init__(self):
        m = lib.minutes()
        self.flag = m['flag'].values.astype(np.int8)
        self.m = m[['open', 'high', 'low', 'close', 'volume']]
        self.d = daily_bars(self.m); self.cm = read_cm(); self.start = self.d.index[0].strftime('%Y-%m-%d')
        self.cache = {}
        self.E = core_E(self.d, self.cm, self.start, store=self.cache); self.Ec = V.confirm(self.E, 5)
        ts = self.m.index
        # the daily bin of each minute: (D 00:00, D+1 00:00] -> label D (resample label/closed right, index shifted one day back)
        self.mi = ts
        self.bin_lab = (ts - pd.Timedelta(seconds=1)).floor('D')

    def bin_rows(self, D):
        """row positions of the minutes in day D's bin (D 00:00, D+1 00:00]"""
        a = int(self.mi.searchsorted(D, side='right')); b = int(self.mi.searchsorted(D + DAY, side='right'))
        return a, b


def corrupt_minutes(C, kind, D):
    """the corruption applied to the minute frame: returns (rows a..b of the corrupted window, new OHLCV array, new daily close or None
    for a dropped day). kind: spike_up / spike_dn (the day's closing minute x 1.10 / x 0.90, OHLC), stale2h (the 120 minutes ending at
    the closing minute are copies of the minute before them, OHLC and volume: the last bar served again), missing (the day's minutes absent)"""
    a, b = C.bin_rows(D)
    if b <= a: return None
    X = C.m.values
    if kind in ('spike_up', 'spike_dn'):
        f = 1.10 if kind == 'spike_up' else .90; new = X[b - 1:b].copy(); new[:, :4] *= f
        return dict(r0=b - 1, r1=b, new=new, close=float(new[-1, 3]))
    if kind == 'stale2h':
        tc = C.mi[b - 1]; r0 = int(C.mi.searchsorted(tc - pd.Timedelta(minutes=119)))   # minutes in (tc - 120 min, tc]
        r0 = max(r0, 1); src = X[r0 - 1].copy(); new = np.repeat(src[None, :], b - r0, axis=0)
        return dict(r0=r0, r1=b, new=new, close=float(src[3]), src_row=r0 - 1)
    if kind == 'missing':
        return dict(r0=a, r1=b, new=None, close=None)
    raise KeyError(kind)


def d_with(C, kind, D, cor):
    d = C.d
    if kind == 'missing': return d.drop(index=D)
    d2 = d.copy(); d2.loc[D, 'close'] = cor['close']
    return d2


def cm_with(C, kind, D, col=None):
    cm = C.cm.copy()
    if kind == 'oc_x10':
        if D not in cm.index: return cm, False
        v = cm.loc[D, col]
        if not np.isfinite(v): return cm, False
        cm.loc[D, col] = v * 10.; return cm, True
    if kind == 'oc_stale4':
        prev = D - DAY
        if prev not in cm.index: return cm, False
        for k in range(4):
            dk = D + k * DAY
            if dk in cm.index: cm.loc[dk, :] = cm.loc[prev, :].values
        return cm, True
    raise KeyError(kind)


def variant_E(C, kind, D, col=None):
    """E and Ec of one injected run, on the corrupted daily index"""
    if kind in ('oc_x10', 'oc_stale4'):
        cm, ok = cm_with(C, kind, D, col)
        E = core_E(C.d, cm, C.start, C.cache, D + DAY) if ok else C.E           # a Coin Metrics row of day D is first used at D + 1
        return E, V.confirm(E, 5), ok
    cor = corrupt_minutes(C, kind, D)
    if cor is None: return C.E, C.Ec, False
    d2 = d_with(C, kind, D, cor)
    E = core_E(d2, C.cm, C.start, C.cache, D)
    return E, V.confirm(E, 5), True


def compare(C, E, Ec, kind, D, end):
    """readings of 'the target changes': on the clean daily index, the corrupted run's target in force (ffill over a dropped day)"""
    idx = C.Ec.index; sel = (idx >= D) & (idx <= end)
    a = C.Ec[sel]; b = Ec.reindex(idx).ffill()[sel]
    a0 = C.E[sel]; b0 = E.reindex(idx).ffill()[sel]
    diff = ~((a == b) | (a.isna() & b.isna())); diff0 = ~((a0 == b0) | (a0.isna() & b0.isna()))
    last_direct = D + (4 * DAY if kind == 'oc_stale4' else (DAY if kind == 'oc_x10' else 0 * DAY))
    imm = diff[(diff.index >= D) & (diff.index <= last_direct + DAY)]
    w30 = diff[diff.index <= D + 30 * DAY]
    days = diff.index[diff.values]
    return dict(any_end=bool(diff.any()), any_imm=bool(imm.any()), any_30=bool(w30.any()), n_days=int(diff.sum()), n_eval=int(sel.sum()),
                n_days_E0=int(diff0.sum()), any_E0=bool(diff0.any()), first=str(days[0].date()) if len(days) else None,
                last=str(days[-1].date()) if len(days) else None, flips=int(((b.diff() != 0) & b.notna()).sum() - ((a.diff() != 0) & a.notna()).sum()))


# ====================================================================================== D10.1 the cross-venue data-quality monitor
MON = dict(xv_k=8., xv_floor=.03, xv_win=1440, xv_max_lag_min=5, rep_n=10, stale_min=30, stale_move=.005, day_min_frac=.95, cm_jump=5., cm_med=7, cm_stale_cols=5,
           merge_min=60)
MON_GRID = dict(xv_floor=(.01, .02, .03, .05), xv_k=(6., 8., 12.), cm_jump=(3., 5., 8.))


def binance_aligned(C):
    """the Binance BTCUSDT close at each Bitstamp minute (the last Binance minute at or before it, within 5 minutes), NaN before 2017-08-17"""
    bn = lib.binance_minutes()[['close']]
    bn = bn[~bn.index.duplicated(keep='last')].sort_index()
    bt = bn.index.as_unit('s').asi8; bc = bn.close.values.astype(float)
    mt = C.mi.as_unit('s').asi8
    j = np.searchsorted(bt, mt, side='right') - 1
    ok = (j >= 0) & ((mt - bt[np.clip(j, 0, len(bt) - 1)]) <= MON['xv_max_lag_min'] * 60)
    out = np.full(len(mt), np.nan); out[ok] = bc[j[ok]]
    return out


def xv_stats(lr, win):
    """rolling median (prior minutes only) and robust sigma of the Bitstamp/Binance log ratio"""
    s = pd.Series(lr)
    med = s.rolling(win, min_periods=win // 2).median().shift(1).values
    dev = np.abs(lr - med)
    sig = 1.4826 * pd.Series(dev).rolling(win, min_periods=win // 2).median().shift(1).values
    return med, sig


def xv_alarm(lr, med, sig, k, floor):
    z = np.abs(lr - med)
    with np.errstate(invalid='ignore'):
        return np.isfinite(z) & np.isfinite(sig) & (z > np.maximum(k * sig, floor))


def rep_runs(X, flag_vol_pos):
    """length of the run of identical OHLCV minutes ending at each minute (consecutive rows), counted only for volume > 0"""
    same = np.r_[False, np.all(X[1:] == X[:-1], axis=1)] & flag_vol_pos
    i = np.arange(len(X)); last_reset = np.maximum.accumulate(np.where(~same, i, 0))
    return i - last_reset


def stale_xv(close_bs, close_bn, n, move):
    """Bitstamp close unchanged over the last n minutes while Binance moved by more than `move` over the same n minutes"""
    s = pd.Series(close_bs); b = pd.Series(close_bn)
    flat = (s.rolling(n + 1).max() == s.rolling(n + 1).min()).values
    with np.errstate(invalid='ignore', divide='ignore'):
        mv = np.abs(np.log(b / b.shift(n))).values
    return flat & np.isfinite(mv) & (mv > move)


def episodes(times_s, alarm, merge_s):
    """number of alarm episodes (alarms closer than merge_s seconds belong to one episode) and their start times"""
    t = times_s[alarm]
    if not len(t): return 0, []
    br = np.r_[True, np.diff(t) > merge_s]
    return int(br.sum()), t[br]


def cm_checks(cm, jump, med_n, stale_cols, cols=CM_FEAT):
    """per Coin Metrics row: jump (|log(v / median of the previous med_n rows)| > log(jump) in any column) and stale (>= stale_cols of the
    columns exactly equal to the previous row); the row of day D is checked when it arrives, before the decision of D + 1 uses it"""
    X = cm[list(cols)]
    lv = np.log(X.where(X > 0))
    mdn = lv.rolling(med_n, min_periods=3).median().shift(1)
    jmp = ((lv - mdn).abs() > np.log(jump))
    eq = (X == X.shift(1)) & X.notna()
    stale = eq.sum(axis=1) >= stale_cols
    return jmp.any(axis=1), stale, jmp


# ====================================================================================== D10.6 warm-up builds
def build_truncated(day0, costs=('cex0',)):
    """the frozen V.build on the store's minutes from day0 on (the history a process that loads only those minutes would see), its Prep
    (the V4 range forecast on those bars) and the range-bid trips from the frozen history start, as lib_engine.build_inputs does"""
    m = LE._min5(lib.minutes(day0, None))
    old = M.load; M.load = lambda a: (m if a.cut is None else m[m.index < pd.Timestamp(a.cut, tz='UTC')])
    try:
        I = V.build(None, None, CMP, None, tfs=())
    finally:
        M.load = old
    P = W7.Z.Prep(I)
    trips = {ex: W7.Y6.replay(P, ex) for ex in costs}
    return dict(I=I, P=P, trips=trips)
