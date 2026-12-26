"""9.9.3 batch C5 (adaptive-intelligence report, proposal G): 'similar states', CONTEXT ONLY. The analog engine of the pre-registered
study (PREREG_analog_engine.md, sha256 1204167c...; audit evidence/analog, scratchpad analog/data/knn.py and X0/build.py, copied here and
adapted to the live minute data) failed every test: H1 calibration 0 of 18, H2 fills 0 of 72, H3 trading 0 of 216, H4 execution timing
0 of 18, H5 surprise failed its gate. So nothing here is a forecast and nothing reads it for money: it is shown as 'how did the market go
on, the 100 times in the past that looked most like now', with the label 'הקשר בלבד: לא עבר מבחן (H1-H5 נכשלו)'.

The state vector (feature set A of the study, 32 numbers), from minute bars labelled <= T-1 minute only:
  z_L    the log return over L in units of its window's volatility, L = 1, 3, 5, 10, 15, 30 minutes, 1, 2, 4, 6, 12 hours, 1, 3, 7, 30,
         90, 180, 365 days (1-15 minutes use the 30-minute volatility);
  lvr_W  log of the window's volatility over the 365-day one, W = 30 minutes .. 180 days;
  ath    the log distance from the all-time high; rpos365 the place in the 365-day range.
The neighbours: a causal index rebuilt every month from the rows whose outcome window ended before the month began (hourly grid: 3
days; daily grid at 00:05: 30 days), z-scored with that pool's own mean and std, Euclidean distance, the k = 100 nearest (ties by row).
The outcomes of the neighbours: the move over 1 h, 4 h, 1 d, 3 d (hourly grid) and 7 d, 30 d (daily grid), MAE and MFE, raw and
volatility-rescaled (each neighbour's move in units of its own volatility, times today's: the neighbours come from calmer or wilder
times, which is one reason H1 failed), the number of separate days among them, and the share of buy limits 0.25%, 0.5%, 1% and 2% under
the price that would have filled within 24 hours (and the median move a day after such a fill: fills come when the price keeps falling).

Cost: the dataset is built in yearly pieces (each with its year of history; about 200 MB at a time) the first time, then only the last
31 days are rebuilt each hour; the query is one row. It runs as a heavy job once an hour, never in the money path. Files: state/analog/."""
import json, math, os, time
import numpy as np, pandas as pd

LABEL = 'הקשר בלבד: לא עבר מבחן (H1-H5 נכשלו)'
PREREG_SHA = '1204167c8047b8a0118f3f25cf9e87528fa09f6ffc0ca6a2b732f4a1f623fd0c'
LBM = [1, 3, 5, 10, 15, 30, 60, 120, 240, 360, 720, 1440, 4320, 10080, 43200, 129600, 259200, 525600]
LBN = ['1m', '3m', '5m', '10m', '15m', '30m', '1h', '2h', '4h', '6h', '12h', '1d', '3d', '7d', '30d', '90d', '180d', '365d']
VW = [30, 60, 120, 240, 360, 720, 1440, 4320, 10080, 43200, 129600, 259200, 525600]
VN = ['30m', '1h', '2h', '4h', '6h', '12h', '1d', '3d', '7d', '30d', '90d', '180d', '365d']
HOR = [60, 240, 1440, 4320, 10080, 43200]; HN = ['1h', '4h', '1d', '3d', '7d', '30d']
OFFS = [0.0025, 0.005, 0.01, 0.02]; ON = ['0.25', '0.5', '1', '2']; FILL_WIN = 1440; THROUGH = 0.0005
VOL_FLOOR = 0.1; GRID_START = '2014-01-01'; K = 100
FSET_A = [f'z_{n}' for n in LBN] + [f'lvr_{n}' for n in VN[:-1]] + ['ath', 'rpos365']
GRIDS = {'hourly': (3600, 0, 3 * 1440), 'daily': (86400, 300, 30 * 1440)}          # step, phase, maturity (minutes)
HIST = 367 * 1440 + 60; FWD = 31 * 1440                                             # minutes of history before a piece, and of future after it


def vol_window_for(L): return max(L, 30) if L < 1440 else L


def minute_arrays(m, prior_max=None):
    """A regular one-minute grid (a hole is filled with the last close and volume 0). prior_max: the highest log close before m (for ath)."""
    ix = m.index if m.index.tz is not None else m.index.tz_localize('UTC')
    ts = (ix.as_unit('s').asi8).astype(np.int64)
    if len(ts) > 1 and not (np.diff(ts) == 60).all():
        full = pd.date_range(ix[0], ix[-1], freq='1min'); r = pd.DataFrame({c: m[c].values for c in ('open', 'high', 'low', 'close', 'volume')}, index=ix).reindex(full)
        c = r.close.ffill(); r['close'] = c
        for col in ('high', 'low'): r[col] = r[col].fillna(c)
        r['volume'] = r.volume.fillna(0.); m = r; ix = full; ts = (ix.as_unit('s').asi8).astype(np.int64)
    c = m.close.values.astype(np.float64)
    return dict(t0=int(ts[0]), N=len(c), c=c, h=m.high.values.astype(np.float64), l=m.low.values.astype(np.float64), v=m.volume.values.astype(np.float64),
                lc=np.log(c), prior_max=-np.inf if prior_max is None else float(prior_max))


def grid_times(t0, N, step, phase, lo=None, hi=None):
    """Decision times T = k*step + phase in [lo, hi] with 1 <= (T - t0)/60 <= N (the last closed bar is labelled T - 1 minute)."""
    last = t0 + N * 60; lo = t0 + 60 if lo is None else max(int(lo), t0 + 60); hi = last if hi is None else min(int(hi), last)
    first = lo + ((phase - lo) % step); T = np.arange(first, hi + 1, step, dtype=np.int64)
    return T, (T - t0) // 60


def features(A, J):
    """The state vector at decision indices J (bars <= J-1 only). X0/build.py features(), with the all-time high carried in."""
    lc, v, c, N = A['lc'], A['v'], A['c'], A['N']
    LP = np.empty(N + 1); LP[0] = np.nan; LP[1:] = lc
    lr1 = np.zeros(N); lr1[1:] = np.diff(lc); M1 = np.cumsum(lr1); M2 = np.cumsum(lr1 * lr1); out = {}; n = len(J); p0 = LP[J]; hs = {}
    for ph in np.unique(J % 60):
        pos = np.arange(ph, N + 1, 60); lp = LP[pos]; rh = np.r_[np.nan, np.diff(lp)]
        bad = ~np.isfinite(rh); rh0 = np.where(bad, 0., rh); hs[int(ph)] = (np.cumsum(rh0), np.cumsum(rh0 * rh0), np.cumsum(bad.astype(np.int64)))

    def hvol(W):
        nh = W // 60; s = np.full(n, np.nan)
        for ph, (C1, C2, CB) in hs.items():
            sel = (J % 60) == ph; mj = (J[sel] - ph) // 60; a = mj - nh; ok = a >= 0; x = np.full(sel.sum(), np.nan); mj_, a_ = mj[ok], a[ok]
            s1 = C1[mj_] - C1[a_]; s2 = C2[mj_] - C2[a_]; nbad = CB[mj_] - CB[a_]
            var = np.maximum((s2 - s1 * s1 / nh) / (nh - 1), 0.); y = np.sqrt(var); y[nbad > 0] = np.nan; x[ok] = y; s[sel] = x
        return s

    def mvol(W):
        e = J - 1; a = e - W; s = np.full(n, np.nan); ok = a >= 0
        s1 = M1[e[ok]] - M1[a[ok]]; s2 = M2[e[ok]] - M2[a[ok]]; s[ok] = np.sqrt(np.maximum((s2 - s1 * s1 / W) / (W - 1), 0.)) * math.sqrt(60.)
        return s
    sig_raw = {nm: (mvol(W) if W < 1440 else hvol(W)) for W, nm in zip(VW, VN)}
    floor = VOL_FLOOR * sig_raw['365d']; sig = {k: np.maximum(x, floor) for k, x in sig_raw.items()}
    for nm in VN: out[f'sig_{nm}'] = sig_raw[nm]
    for L, nm in zip(LBM, LBN):
        r = np.full(n, np.nan); ok = J - L >= 1; r[ok] = p0[ok] - LP[J[ok] - L]; out[f'r_{nm}'] = r
    for L, nm in zip(LBM, LBN): out[f'z_{nm}'] = out[f'r_{nm}'] / (sig[VN[VW.index(vol_window_for(L))]] * math.sqrt(L / 60.))
    for nm in VN[:-1]: out[f'lvr_{nm}'] = np.log(sig[nm] / sig['365d'])
    cm = np.maximum(np.maximum.accumulate(lc), A['prior_max']); out['ath'] = lc[J - 1] - cm[J - 1]
    s_lc = pd.Series(lc); rmax = s_lc.rolling(525600, min_periods=525600).max().values; rmin = s_lc.rolling(525600, min_periods=525600).min().values
    out['rpos365'] = (lc[J - 1] - rmin[J - 1]) / (rmax[J - 1] - rmin[J - 1]); out['p0'] = c[J - 1]
    return out


_OUTC = [None]


def _outcomes_fn():
    if _OUTC[0] is None:
        import numba as nb

        @nb.njit(cache=False)
        def f(J, c, lc, lo, hi, v, N, HOR, OFFS, FW, TH):
            n = len(J); nh = len(HOR); no = len(OFFS)
            fwd = np.full((n, nh), np.nan); mae = np.full((n, nh), np.nan); mfe = np.full((n, nh), np.nan)
            fill = np.full((n, no), np.nan); post = np.full((n, no, nh), np.nan)
            for a in range(n):
                j = J[a]; p0l = lc[j - 1]; p0 = c[j - 1]; mn = np.inf; mx = -np.inf; k = j
                for b in range(nh):
                    H = HOR[b]
                    if j + H > N: break
                    while k < j + H:
                        if lo[k] < mn: mn = lo[k]
                        if hi[k] > mx: mx = hi[k]
                        k += 1
                    fwd[a, b] = lc[j + H - 1] - p0l; mae[a, b] = math.log(mn) - p0l; mfe[a, b] = math.log(mx) - p0l
                if j + FW > N: continue
                for o in range(no):
                    level = p0 * (1. - OFFS[o]); trig = level * (1. - TH); first = -1
                    for k2 in range(j, j + FW):
                        if lo[k2] <= trig:
                            first = k2; break
                    if first < 0: fill[a, o] = 0.
                    else:
                        fill[a, o] = 1.; ll = math.log(level)
                        for b in range(nh):
                            H = HOR[b]
                            if j + H <= N and first < j + H: post[a, o, b] = lc[j + H - 1] - ll
            return fwd, mae, mfe, fill, post
        _OUTC[0] = f
    return _OUTC[0]


OUT_COLS = [f'{k}_{h}' for h in HN for k in ('fwd', 'mae', 'mfe')] + [f'fill_{o}' for o in ON] + [f'post_{o}_{h}' for o in ON for h in HN]
FEAT_COLS = [f'sig_{n}' for n in VN] + [f'r_{n}' for n in LBN] + [f'z_{n}' for n in LBN] + [f'lvr_{n}' for n in VN[:-1]] + ['ath', 'rpos365', 'p0']


def outcomes(A, J):
    fwd, mae, mfe, fill, post = _outcomes_fn()(J.astype(np.int64), A['c'], A['lc'], A['l'], A['h'], A['v'], A['N'], np.array(HOR, np.int64), np.array(OFFS), FILL_WIN, THROUGH)
    out = {}
    for b, hn in enumerate(HN): out[f'fwd_{hn}'] = fwd[:, b]; out[f'mae_{hn}'] = mae[:, b]; out[f'mfe_{hn}'] = mfe[:, b]
    for o, on in enumerate(ON):
        out[f'fill_{on}'] = fill[:, o]
        for b, hn in enumerate(HN): out[f'post_{on}_{hn}'] = post[:, o, b]
    return out


def build_piece(m, lo, hi, grid, prior_max=None):
    """Rows of `grid` with decision time in [lo, hi] from the minute frame m (which must hold HIST minutes before lo and, for complete
    outcomes, FWD after hi). Returns (T, feat float32 (n x FEAT_COLS), out float32 (n x OUT_COLS))."""
    step, phase, _ = GRIDS[grid]; A = minute_arrays(m, prior_max); T, J = grid_times(A['t0'], A['N'], step, phase, lo, hi)
    if not len(T): return T, np.empty((0, len(FEAT_COLS)), np.float32), np.empty((0, len(OUT_COLS)), np.float32)
    F = features(A, J); O = outcomes(A, J)
    return T, np.stack([F[k] for k in FEAT_COLS], 1).astype(np.float32), np.stack([O[k] for k in OUT_COLS], 1).astype(np.float32)


class Store:
    """The live dataset of both grids in state/analog/ (t, feat, out per grid), built in pieces and kept up to date."""
    def __init__(self, home, log=None):
        self.dir = os.path.join(home, 'state', 'analog'); os.makedirs(self.dir, exist_ok=True); self.log = log or (lambda *a: None); self.mem = {}; self.pool = {}

    def _p(self, g, k): return os.path.join(self.dir, f'{g}_{k}.npy')

    def load(self, g):
        if g in self.mem: return self.mem[g]
        try:
            d = dict(t=np.load(self._p(g, 't')), feat=np.load(self._p(g, 'feat')), out=np.load(self._p(g, 'out')))
            meta = json.load(open(os.path.join(self.dir, 'meta.json'), encoding='utf-8'))
            if meta.get('feat_cols') != FEAT_COLS or meta.get('out_cols') != OUT_COLS: return None
            self.mem[g] = d; return d
        except Exception: return None

    def save(self, g, d):
        for k in ('t', 'feat', 'out'): tmp = self._p(g, k) + '.tmp.npy'; np.save(tmp, d[k]); os.replace(tmp, self._p(g, k))
        json.dump(dict(feat_cols=FEAT_COLS, out_cols=OUT_COLS, prereg_sha256=PREREG_SHA, updated=time.strftime('%Y-%m-%d %H:%M')), open(os.path.join(self.dir, 'meta.json'), 'w', encoding='utf-8'))
        self.mem[g] = d; self.pool = {k: v for k, v in self.pool.items() if k[0] != g}

    def update(self, m, grid, piece_days=365):
        """Build what is missing: from GRID_START (first time, piece by piece) or from 31 days before the newest row (outcomes mature)."""
        ix = m.index if m.index.tz is not None else m.index.tz_localize('UTC'); ts = ix.as_unit('s').asi8
        t_first = int(ts[0]); t_last = int(ts[-1]) + 60; old = self.load(grid)
        g0 = int(pd.Timestamp(GRID_START, tz='UTC').value // 10 ** 9)
        start = g0 if old is None or not len(old['t']) else int(old['t'][-1]) - FWD * 60
        keep = None if old is None else old['t'] < start; Ts, Fs, Os = ([old['t'][keep]], [old['feat'][keep]], [old['out'][keep]]) if old is not None else ([], [], [])
        lc_all = None; lo = max(start, t_first + HIST * 60)
        while lo <= t_last:
            hi = min(lo + piece_days * 86400 - 1, t_last)
            a = int(np.searchsorted(ts, lo - HIST * 60)); b = int(np.searchsorted(ts, hi + FWD * 60, side='right'))
            if lc_all is None: lc_all = np.log(m.close.values.astype(np.float64))
            pm = float(np.max(lc_all[:a])) if a > 0 else None
            T, Fm, Om = build_piece(m.iloc[a:b], lo, hi, grid, pm); Ts.append(T); Fs.append(Fm); Os.append(Om); lo = hi + 1
        d = dict(t=np.concatenate(Ts) if Ts else np.empty(0, np.int64), feat=np.concatenate(Fs) if Fs else np.empty((0, len(FEAT_COLS)), np.float32),
                 out=np.concatenate(Os) if Os else np.empty((0, len(OUT_COLS)), np.float32))
        self.save(grid, d); return d

    def _month_pool(self, g, d, month_start):
        key = (g, month_start)
        if key in self.pool: return self.pool[key]
        fi = [FEAT_COLS.index(c) for c in FSET_A]; X = d['feat'][:, fi].astype(np.float64); ok = np.isfinite(X).all(1)
        pool = np.where(ok & (d['t'] + GRIDS[g][2] * 60 <= month_start))[0]
        if len(pool) < K: self.pool[key] = None; return None
        Pm = X[pool]; mu = Pm.mean(0); sd = Pm.std(0); sd[~(sd > 0)] = 1.
        r = dict(pool=pool, Xp=((Pm - mu) / sd).astype(np.float32), mu=mu, sd=sd, fi=fi); self.pool = {k: v for k, v in self.pool.items() if k[0] != g}; self.pool[key] = r
        return r


def knn_query(Xp, Xq, k=K):
    """The k nearest rows of Xp (n_pool x d) for each row of Xq, by (distance, row), float32 as in the study's knn.py."""
    Xp = np.ascontiguousarray(Xp, dtype=np.float32); Xq = np.ascontiguousarray(Xq, dtype=np.float32); n_p = Xp.shape[0]; kk = min(k, n_p)
    pn = np.einsum('ij,ij->i', Xp, Xp); qn = np.einsum('ij,ij->i', Xq, Xq)
    d2 = Xq @ Xp.T; d2 *= np.float32(-2.); d2 += qn[:, None]; d2 += pn[None, :]; np.maximum(d2, np.float32(0.), out=d2)
    part = np.argpartition(d2, kk - 1, axis=1)[:, :kk] if kk < n_p else np.broadcast_to(np.arange(n_p), (Xq.shape[0], n_p)).copy()
    ds = np.take_along_axis(d2, part, 1); o = np.lexsort((part, ds), axis=1)
    return np.take_along_axis(part, o, 1), np.sqrt(np.take_along_axis(ds, o, 1))


def neighbours(store, g, d, row):
    """The K causal neighbours of grid row `row` (its month's pool): (rows, distances) or (None, None)."""
    T = int(d['t'][row]); ms = pd.Timestamp(T, unit='s', tz='UTC').tz_localize(None).to_period('M').to_timestamp().tz_localize('UTC')
    P = store._month_pool(g, d, int(ms.value // 10 ** 9))
    if P is None: return None, None
    x = d['feat'][row, P['fi']].astype(np.float64)
    if not np.isfinite(x).all(): return None, None
    q = ((x - P['mu']) / P['sd']).astype(np.float32)[None, :]; pos, dist = knn_query(P['Xp'], q)
    rows = P['pool'][pos[0]]; assert d['t'][rows].max() + GRIDS[g][2] * 60 <= ms.value // 10 ** 9 <= T      # causality, checked on every query
    return rows, dist[0]


def summarize(d, rows, now_row, horizons):
    """Outcome ranges of the neighbours: raw (%), volatility-rescaled (%), and in units of volatility; MAE/MFE; fills."""
    oc = {c: i for i, c in enumerate(OUT_COLS)}; fc = {c: i for i, c in enumerate(FEAT_COLS)}; O = d['out'][rows].astype(np.float64); F = d['feat'][rows].astype(np.float64)
    fnow = d['feat'][now_row].astype(np.float64); res = {}
    for h in horizons:
        H = HOR[HN.index(h)] / 60.; vw = 'sig_1d' if H <= 24 else 'sig_30d'
        y = O[:, oc[f'fwd_{h}']]; ok = np.isfinite(y)
        if ok.sum() < 20: res[h] = dict(n=int(ok.sum()), note='פחות מ-20 מקרים'); continue
        s_n = np.maximum(F[:, fc[vw]], 1e-9); s_now = max(float(fnow[fc[vw]]), 1e-9); z = y / (s_n * math.sqrt(H)); yr = z * s_now * math.sqrt(H)
        qs = (10, 25, 50, 75, 90); pct = lambda a: [round((math.exp(v) - 1) * 100, 2) for v in np.nanpercentile(a, qs)]
        res[h] = dict(n=int(ok.sum()), raw_pct=pct(y[ok]), rescaled_pct=pct(yr[ok]), z=[round(float(v), 2) for v in np.nanpercentile(z[ok], qs)],
                      mae_med_pct=round((math.exp(float(np.nanmedian(O[ok, oc[f'mae_{h}']]))) - 1) * 100, 2), mfe_med_pct=round((math.exp(float(np.nanmedian(O[ok, oc[f'mfe_{h}']]))) - 1) * 100, 2),
                      up_share=round(float(np.mean(y[ok] > 0)) * 100, 1), sigma_now_pct=round(s_now * math.sqrt(H) * 100, 3))
    return res


def fills(d, rows):
    oc = {c: i for i, c in enumerate(OUT_COLS)}; O = d['out'][rows].astype(np.float64); out = {}
    for o in ON:
        f = O[:, oc[f'fill_{o}']]; ok = np.isfinite(f)
        if ok.sum() < 20: continue
        pf = O[:, oc[f'post_{o}_1d']]; pf = pf[ok & (f == 1) & np.isfinite(pf)]
        out[o] = dict(n=int(ok.sum()), filled_pct=round(float(np.mean(f[ok])) * 100, 1), after_fill_1d_med_pct=None if len(pf) < 5 else round((math.exp(float(np.median(pf))) - 1) * 100, 2))
    return out


def run(store, m, log=None):
    """The hourly job: update both grids, query the newest hourly row (1h..3d) and the newest daily row (7d, 30d). Returns the page dict."""
    t0 = time.time(); out = dict(label=LABEL, prereg_sha256=PREREG_SHA, k=K, fset='A', made=time.strftime('%Y-%m-%d %H:%M', time.gmtime()), grids={})
    for g, hz in (('hourly', ['1h', '4h', '1d', '3d']), ('daily', ['7d', '30d'])):
        _rcheck()                                                # V0.11 F3 fix round (FB-13): one grid at a time, never beside the money step
        d = store.update(m, g); r = len(d['t']) - 1
        if r < 0: out['grids'][g] = dict(error='אין נתונים'); continue
        rows, dist = neighbours(store, g, d, r)
        if rows is None: out['grids'][g] = dict(error='אין מספיק היסטוריה'); continue
        T = d['t'][rows]; days = sorted(set(pd.to_datetime(T, unit='s', utc=True).strftime('%Y-%m-%d')))
        near = [dict(t=pd.Timestamp(int(T[i]), unit='s', tz='UTC').strftime('%Y-%m-%d %H:%M'), dist=round(float(dist[i]), 3),
                     px=round(float(d['feat'][rows[i], FEAT_COLS.index('p0')]), 0)) for i in range(min(20, len(rows)))]
        out['grids'][g] = dict(at=pd.Timestamp(int(d['t'][r]), unit='s', tz='UTC').strftime('%Y-%m-%d %H:%M'), n=len(rows), distinct_days=len(days), outcomes=summarize(d, rows, r, hz),
                               fills=fills(d, rows) if g == 'hourly' else None, nearest=near, dist_median=round(float(np.median(dist)), 3), rows_in_dataset=int(len(d['t'])),
                               years=pd.Series(pd.to_datetime(T, unit='s', utc=True).year).value_counts().sort_index().to_dict())
    out['secs'] = round(time.time() - t0, 1); return out


def _rcheck():
    """V0.11 F3 fix round (FB-13): between two units of this research work, wait while the engine's money step runs, and while the executors
    apply its plans (health.research_checkpoint: only in a research job's thread; elsewhere, and outside the engine, it returns at once)."""
    try:
        import health as _H
        _H.research_checkpoint()
    except Exception: pass
