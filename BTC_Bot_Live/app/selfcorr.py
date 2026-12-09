#!/usr/bin/env python3
"""Self-correcting forecasts. Nothing here changes trades.
1. Range levels with adaptive conformal correction (Gibbs & Candes 2021): after each finished window the level for a stated touch chance is nudged
   up if it was touched too often and down if too rarely. Tested on 2012-2026: since 2022 the worst yearly gap from the stated chance fell
   from 5.2 to 2.6 points for daily windows (gamma 0.01) at a 0.3% cost in pinball loss.
2. Direction: online weighting of six forecasters by their log score, using only outcomes already known. Tested: positive skill at 7 days in every
   period since 2018; at 1 day better than the learning layer alone in every period; at 30 days no method beat the base rate since 2024, so that
   horizon is labelled as having no edge while its live skill is not positive."""
import numpy as np, pandas as pd

GAMMA = .01
PROBS = (20, 30, 50, 70, 80)
CFGQ = {'1h': 8760, '4h': 2190, '1d': 730}


def aci_levels(F, rule, n_last=2000):
    """Self-corrected distance multipliers for the window now open, and the yearly record of touches for the 30% level."""
    G = F.dropna(subset=['Rhat']); q = CFGQ[rule]; out = {}; rec = {}
    if len(G) < 400: return None
    x_all = {'low': (G.dn / G.Rhat).values, 'high': (G.up / G.Rhat).values}; yrs = G.index.year.values; done = np.isfinite(G.dn.values)
    for side, x in x_all.items():
        for p in PROBS:
            pp = p / 100; a = 1 - pp; s = max(q, len(x) - n_last); hits = []; last_k = None
            for i in range(s, len(x)):
                h = x[max(0, i - q):i]; h = h[np.isfinite(h)]
                if len(h) < 100: continue
                k = float(np.quantile(h, float(np.clip(a, .001, .999))))
                if not done[i]: last_k = k; break           # the open window: no outcome yet
                hit = 1. if x[i] >= k else 0.; hits.append((yrs[i], hit)); a += GAMMA * (hit - pp); last_k = None
            if last_k is None:
                h = x[-q:]; h = h[np.isfinite(h)]; last_k = float(np.quantile(h, float(np.clip(a, .001, .999))))
            out[(side, p)] = last_k
            if p == 30 and hits:
                hv = pd.DataFrame(hits, columns=['y', 'h']); rec[side] = {int(y): round(float(v) * 100, 1) for y, v in hv.groupby('y').h.mean().items()}
    x = F.iloc[-1]; ref = float(x.ref); Rh = float(x.Rhat)
    if not np.isfinite(Rh): return None
    lv = {str(p): dict(low=round(ref * np.exp(-out[('low', p)] * Rh), 2), high=round(ref * np.exp(out[('high', p)] * Rh), 2)) for p in PROBS}
    return dict(rule=rule, levels=lv, record30=rec, gamma=GAMMA)


def _logit_clip(p):
    return np.clip(p, .02, .98)


def frame(close, oos, core, h, eta=2.):
    """9.3: the walk-forward frame of one horizon, shared by combined() and the error engine: the six forecasters (the ones with history),
    the combined forecast of each day ('משולב', set before its outcome existed), the outcome (1 = rose, NaN = not known yet) and the last weights.
    Returns None when there are fewer than 300 days."""
    lc = np.log(close)
    y = lc.shift(-h) - lc; yb = (y > 0).astype(float).where(y.notna() & (y != 0))
    Pl = pd.DataFrame.from_dict(oos.get(h, {}), orient='index', columns=['p', 'lo', 'md', 'hi']).sort_index().p.reindex(close.index) if oos and oos.get(h) else pd.Series(np.nan, index=close.index)
    base = yb.shift(h + 1).expanding(min_periods=200).mean(); sg = lambda s: .5 + np.clip(s, -1, 1) * .08
    X = pd.DataFrame({'שיעור בסיס': base, 'שכבה לומדת': Pl, 'שכבה לומדת מכווצת': base + .5 * (Pl - base), 'מומנטום 20': sg(np.sign(lc - lc.shift(20))), 'מומנטום 100': sg(np.sign(lc - lc.shift(100))), 'יעד הליבה': .5 + .16 * (core.reindex(close.index) - .5)}).apply(_logit_clip)
    X = X.loc[:, X.notna().sum() >= 300]                     # a forecaster with no history (learner not run yet) is left out, not the days
    X = X[X.notna().all(axis=1)]
    if len(X) < 300: return None
    Y = yb.reindex(X.index); n = X.shape[1]; L = np.zeros(n); w = np.ones(n) / n; pred = np.full(len(X), np.nan); pend = []; xv = X.values; yv = Y.values
    for i in range(len(X)):
        pred[i] = float(np.dot(w, xv[i]))
        if yv[i] == yv[i]: pend.append((i, -(yv[i] * np.log(xv[i]) + (1 - yv[i]) * np.log(1 - xv[i]))))
        while pend and pend[0][0] <= i - h - 1:
            j, l = pend.pop(0); L += l; w = np.exp(-eta * (L - L.min()) / max(1, j + 1) * 50); w /= w.sum()
    X['משולב'] = pred
    return X, Y, w


def combined(close, oos, core, eta=2.):
    """close: daily closes (index = day). oos: learner walk-forward forecasts {h: {day: (p,lo,md,hi)}}. core: confirmed core target by day.
    Returns per horizon: combined chance of a rise, weights, trailing-365-day skill of each forecaster and of the combination, and a label."""
    out = []
    for h in (1, 7, 30):
        r_ = frame(close, oos, core, h, eta)
        if r_ is None: continue
        X, Y, w = r_; pred = X['משולב'].values; sk = {}
        m = Y.notna().values & (np.arange(len(X)) >= len(X) - 365 - h)
        yy = Y.values[m]; bb = X['שיעור בסיס'].values[m]
        for c in X.columns:
            p = X[c].values[m]; sk[c] = None if len(yy) < 60 else round(float(1 - ((p - yy) ** 2).mean() / ((bb - yy) ** 2).mean()) * 100, 2)
        hit = None if len(yy) < 60 else round(float(((X['משולב'].values[m] > .5) == (yy > .5)).mean()) * 100, 1)
        pc = float(pred[-1]); sc = sk.get('משולב') or 0; lab = 'יש יתרון קטן' if sc > 2 and (hit or 0) > 52 else ('יתרון זניח, לא מובהק' if sc > 0 else 'אין יתרון מוכח: לסמוך על הטווח, לא על הכיוון')
        # walk-forward record of the combined forecast over all history (each day's chance was set before its outcome existed)
        hm = Y.notna().values; yy_ = Y.values[hm]; pp_ = X['משולב'].values[hm]; bb_ = X['שיעור בסיס'].values[hm]; yr_ = X.index[hm].year
        def _rec(sel):
            y_, p_, b_ = yy_[sel], pp_[sel], bb_[sel]
            if len(y_) < 30: return None
            br = float(((p_ - y_) ** 2).mean())
            return dict(n=int(len(y_)), hit=round(float(((p_ > .5) == (y_ > .5)).mean()) * 100, 1), rose=round(float(y_.mean()) * 100, 1), brier=round(br, 4),
                        skill_vs_base=round((1 - br / float(((b_ - y_) ** 2).mean())) * 100, 2), skill_vs_coin=round((1 - br / .25) * 100, 2))
        hist = dict(since=str(X.index[hm][0].date()) if hm.any() else None, all=_rec(np.ones(len(yy_), bool)), by_year={int(y): _rec(yr_ == y) for y in sorted(set(yr_))})
        out.append(dict(h=h, p_up=round(pc * 100, 1), weights={c: round(float(v) * 100, 1) for c, v in zip(X.columns[:-1], w)}, skill365=sk, hit365=hit, label=lab, n=int(m.sum()), history=hist))
    return out


def range_record(F, rule, since='2022-01-01', probs=PROBS):
    """Walk-forward record of every finished window since `since`: how often the frozen level and the self-corrected level of each
    probability were really touched. The self-corrected level of each window is set from earlier windows only."""
    G = F.dropna(subset=['Rhat']); q = CFGQ[rule]
    if len(G) < 400: return None
    t0 = pd.Timestamp(since, tz='UTC') if G.index.tz is not None else pd.Timestamp(since)
    done = np.isfinite(G.dn.values) & np.isfinite(G.up.values); sel = (G.index >= t0) & done; yrs = G.index.year.values; out = []
    for side, col, kc in (('low', 'dn', 'kd'), ('high', 'up', 'ku')):
        x = (G[col] / G.Rhat).values
        for p in probs:
            pp = p / 100; a = 1 - pp; hits = np.full(len(x), np.nan)
            for i in range(q, len(x)):
                if not done[i]: continue
                h = x[i - q:i]; h = h[np.isfinite(h)]
                if len(h) < 100: continue
                k = float(np.quantile(h, float(np.clip(a, .001, .999)))); hit = 1. if x[i] >= k else 0.; hits[i] = hit; a += GAMMA * (hit - pp)
            fz = (G[col].values >= G[f'{kc}_{p}'].values * G.Rhat.values).astype(float) if f'{kc}_{p}' in G else np.full(len(x), np.nan)
            for st, hv in (('frozen', fz), ('aci', hits)):
                m = sel & np.isfinite(hv)
                if m.sum() < 30: continue
                last = np.where(m)[0][-365:]
                out.append(dict(set=st, side=side, prob=int(p), n=int(m.sum()), observed=round(float(hv[m].mean()) * 100, 1), last365=round(float(hv[last].mean()) * 100, 1),
                                by_year={int(y): round(float(hv[m & (yrs == y)].mean()) * 100, 1) for y in sorted(set(yrs[m]))}))
    return dict(rule=rule, since=since, rows=out)


def band_scale(close, oos, hs=(7, 30), gamma=.05, target=.2):
    """Self-correcting width of the learning layer's 80% price bands (passed 2026-11-11: 7-day band 2022+ 86.2% -> 80.1%, 15% narrower;
    30-day 83.2% -> 79.6%). The scale grows after a miss and shrinks after a hit, using only outcomes already known."""
    lc = np.log(close); out = []
    for h in hs:
        if not oos or not oos.get(h): continue
        o = pd.DataFrame.from_dict(oos[h], orient='index', columns=['p', 'lo', 'md', 'hi']).sort_index()
        o['y'] = (lc.shift(-h) - lc).reindex(o.index).values; s = 1.; pend = []; i0 = []; i1 = []; dates = []
        for i, r in enumerate(o.itertuples()):
            while pend and pend[0][0] <= i - h: j, ok = pend.pop(0); s *= np.exp(gamma * ((0. if ok else 1.) - target))
            if r.y == r.y:
                lo1 = r.md - s * (r.md - r.lo); hi1 = r.md + s * (r.hi - r.md); ins = lo1 <= r.y <= hi1; pend.append((i, ins)); i0.append(r.lo <= r.y <= r.hi); i1.append(ins); dates.append(o.index[i])
        last = o.iloc[-1]; ref = float(close.iloc[-1]) if len(close) else None
        if ref is None or last.md != last.md: continue
        dd = pd.DatetimeIndex(dates); m = dd >= pd.Timestamp('2022-01-01', tz=dd.tz) if len(dd) else np.zeros(0, bool)
        out.append(dict(h=h, scale=round(s, 3), made=str(o.index[-1])[:10], raw=dict(low=round(ref * np.exp(last.lo), 0), high=round(ref * np.exp(last.hi), 0)),
                        corrected=dict(low=round(ref * np.exp(last.md - s * (last.md - last.lo)), 0), high=round(ref * np.exp(last.md + s * (last.hi - last.md)), 0)),
                        cov_raw=round(float(np.mean(np.array(i0)[m])) * 100, 1) if m.any() else None, cov_corrected=round(float(np.mean(np.array(i1)[m])) * 100, 1) if m.any() else None))
    return out


def ctx_levels(F, rule='4h', probs=(20, 30, 50, 70, 80), step=4 * GAMMA):
    """Self-correction kept separately for each kind of window: start hour and weekend or weekday (passed 2026-11-11 for 4-hour windows:
    mean gap per kind 3-5 points frozen, 0.4-0.6 corrected, worst 14 vs 1.8). Run once a day; returns a distance multiplier for every
    kind of window, applied to whichever window is open (ctx_apply)."""
    G = F.dropna(subset=['Rhat']); q = CFGQ[rule]
    if len(G) < q + 400: return None
    ctx = G.index.hour.astype(str) + np.where(G.index.dayofweek >= 5, 'w', 'd'); done = np.isfinite(G.dn.values) & np.isfinite(G.up.values); K = {}; gaps = {}
    for side, col in (('low', 'dn'), ('high', 'up')):
        x = (G[col] / G.Rhat).values; hq = x[-q:]; hq = hq[np.isfinite(hq)]
        for p in probs:
            pp = p / 100; A = {}; H = {}
            for i in range(q, len(x)):
                if not done[i]: continue
                h = x[i - q:i]; h = h[np.isfinite(h)]; c = ctx[i]; a = A.get(c, 1 - pp); k = np.quantile(h, np.clip(a, .001, .999)); hit = float(x[i] >= k)
                A[c] = a + step * (hit - pp); H.setdefault(c, []).append(hit)
            for c, a in A.items(): K.setdefault(c, {}).setdefault(str(p), {})[side] = float(np.quantile(hq, np.clip(a, .001, .999)))
            if p in (30, 70): gaps[f'{side}{p}'] = round(float(np.mean([abs(np.mean(v[-365:]) * 100 - p) for v in H.values() if len(v) >= 50])), 2)
    return dict(rule=rule, K=K, gap_last_year=gaps)


def ctx_apply(C, start, ref, range_pct):
    """Levels for the window that starts at `start`, from the daily ctx_levels result."""
    if not C or ref is None or range_pct is None: return None
    t = pd.Timestamp(start); c = f"{t.hour}{'w' if t.dayofweek >= 5 else 'd'}"; K = C['K'].get(c)
    if not K: return None
    Rh = float(np.log1p(range_pct / 100))
    return dict(context=('סוף שבוע' if c.endswith('w') else 'יום חול') + f', חלון שמתחיל ב-{t.hour}:00 UTC', gap_last_year=C.get('gap_last_year'),
                levels={p: dict(low=round(ref * np.exp(-v['low'] * Rh), 2), high=round(ref * np.exp(v['high'] * Rh), 2)) for p, v in K.items()})
