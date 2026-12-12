# R41: does learning from its own errors make the bot's combined direction forecast more accurate? (PREREG_b part k)
import json, numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
d1 = pd.read_pickle('/home/claude/research/out/b_1d.pkl'); close = d1.close.copy(); close.index = close.index.tz_localize(None) if close.index.tz is not None else close.index
D7 = pd.read_pickle('/home/claude/research/v21/v7days.pkl'); core = (D7.target.astype(float).ffill().fillna(0) / 100); core.index = pd.DatetimeIndex(core.index).tz_localize(None) if getattr(core.index, 'tz', None) is not None else pd.DatetimeIndex(core.index)
clip = lambda p: np.clip(p, .02, .98)
def combined_series(close, core, h, eta=2.):           # the same arithmetic as app/selfcorr.combined, kept per day (no learner layer here)
    lc = np.log(close); y = lc.shift(-h) - lc; yb = (y > 0).astype(float).where(y.notna() & (y != 0))
    base = yb.shift(h + 1).expanding(min_periods=200).mean(); sg = lambda s: .5 + np.clip(s, -1, 1) * .08
    X = pd.DataFrame({'base': base, 'm20': sg(np.sign(lc - lc.shift(20))), 'm100': sg(np.sign(lc - lc.shift(100))), 'core': .5 + .16 * (core.reindex(close.index) - .5)}).apply(clip)
    X = X[X.notna().all(axis=1)]; Y = yb.reindex(X.index); n = X.shape[1]; Lc = np.zeros(n); w = np.ones(n) / n; pred = np.full(len(X), np.nan); pend = []; xv = X.values; yv = Y.values
    for i in range(len(X)):
        pred[i] = float(np.dot(w, xv[i]))
        if yv[i] == yv[i]: pend.append((i, -(yv[i] * np.log(xv[i]) + (1 - yv[i]) * np.log(1 - xv[i]))))
        while pend and pend[0][0] <= i - h - 1:
            j, l = pend.pop(0); Lc += l; w = np.exp(-eta * (Lc - Lc.min()) / max(1, j + 1) * 50); w /= w.sum()
    return pd.DataFrame(dict(p=pred, y=Y.values, b=X['base'].values), index=X.index)
def contexts(close, idx):
    r = np.log(close).diff(); vol = r.rolling(20).std(); tr = (close > close.shift(100)).astype(int)
    q1 = vol.rolling(730, min_periods=200).quantile(1 / 3); q2 = vol.rolling(730, min_periods=200).quantile(2 / 3)        # thresholds from the past only
    vt = np.where(vol <= q1, 0, np.where(vol <= q2, 1, 2)); c = pd.Series(vt * 2 + tr.values, index=close.index).where(q1.notna())
    return c.reindex(idx)
lg = lambda p: np.log(p / (1 - p))
def c1(df, h):
    p = df.p.values; y = df.y.values; out = p.copy(); a, b = 0., 1.; last = -10 ** 9
    for i in range(len(df)):
        if i - last >= 30:
            j1 = i - h; j0 = max(0, j1 - 730); m = ~np.isnan(y[j0:j1])
            if m.sum() >= 300:
                X = lg(clip(p[j0:j1][m])).reshape(-1, 1); lr = LogisticRegression(C=1e6).fit(X, y[j0:j1][m].astype(int)); a, b = float(lr.intercept_[0]), float(lr.coef_[0][0])
            last = i
        out[i] = 1 / (1 + np.exp(-(a + b * lg(clip(p[i])))))
    return out
def c2(df, h, p_in, ctx):
    p = p_in; y = df.y.values; bb = df.b.values; cv = ctx.values; out = p.copy(); lam = {}; lam_g = 1.; last = -10 ** 9
    for i in range(len(df)):
        if i - last >= 30:
            j1 = i - h; m = ~np.isnan(y[:max(j1, 0)])
            if m.sum() >= 300:
                dp = (p[:j1] - bb[:j1])[m]; dy = (y[:j1] - bb[:j1])[m]; lam_g = float(np.clip((dp * dy).sum() / max((dp * dp).sum(), 1e-12), 0, 1)); cc = cv[:j1][m]; lam = {}
                for c in range(6):
                    s = cc == c
                    if s.sum() >= 100: lam[c] = float(np.clip((dp[s] * dy[s]).sum() / max((dp[s] * dp[s]).sum(), 1e-12), 0, 1))
            last = i
        c = cv[i]; l_ = lam.get(int(c), lam_g) if c == c else lam_g; out[i] = bb[i] + l_ * (p[i] - bb[i])
    return out
def ece(p, y, bins=10):
    e = np.clip((p * bins).astype(int), 0, bins - 1); return float(sum(abs(p[e == k].mean() - y[e == k].mean()) * (e == k).sum() for k in range(bins) if (e == k).any()) / len(p))
res = dict(prereg='PREREG_b part k (R41)', horizons={})
for h in (1, 7, 30):
    df = combined_series(close, core, h); ctx = contexts(close, df.index)
    P = dict(raw=df.p.values, C1=c1(df, h)); P['C2'] = c2(df, h, df.p.values, ctx); P['C12'] = c2(df, h, P['C1'], ctx)
    row = {}
    for per, a, b in (('2018-2021', '2018-01-01', '2022-01-01'), ('2022+', '2022-01-01', '2026-12-01')):
        s = (df.index >= a) & (df.index < b) & ~np.isnan(df.y.values); y = df.y.values[s]; bb = df.b.values[s]
        row[per] = {k: dict(brier=round(float(((v[s] - y) ** 2).mean()), 5), skill_vs_base_pct=round((1 - float(((v[s] - y) ** 2).mean()) / float(((bb - y) ** 2).mean())) * 100, 2),
                            calib_err_pts=round(ece(v[s], y) * 100, 2), mean_p=round(float(v[s].mean()) * 100, 1), n=int(s.sum())) for k, v in P.items()}
        row[per]['rose_pct'] = round(float(y.mean()) * 100, 1)
    row['passed'] = {k: bool(all(row[per][k]['brier'] < row[per]['raw']['brier'] and row[per][k]['calib_err_pts'] <= row[per]['raw']['calib_err_pts'] for per in ('2018-2021', '2022+'))) for k in ('C1', 'C2', 'C12')}
    res['horizons'][f'{h}d'] = row; print(h, json.dumps(row), flush=True)
res['R41_passed'] = {f'{hh}|{k}': v for hh, r in res['horizons'].items() for k, v in r['passed'].items()}
print('R41', res['R41_passed']); json.dump(res, open('r9n.json', 'w'), indent=1)
