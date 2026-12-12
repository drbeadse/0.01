#!/usr/bin/env python3
"""Multi-timeframe direction model. One non-linear model reads the price position, range, return, volume flow and volatility of six time frames at once
(1 hour, 4 hours, 1 day, 3 days, 1 week, 1 month) plus the core target, and estimates the chance that the price is higher in 4 hours and in 1 day.
Tested walk-forward 2018-2026: hit 52-54% against 51-52% for 'always up', positive skill in every period, but the edge is smaller than normal trading fees.
So it is shown as a forecast and graded live; it does not change trades."""
import os
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier as HG

TF = ((12, '1h'), (48, '4h'), (288, '1d'), (864, '3d'), (2016, '1w'), (8640, '1m'))
HOR = {'4h': 48, '1d': 288}
NAME = {'4h': '4 שעות', '1d': 'יום'}


def feats(b5, core):
    C = pd.Series(b5.close.values); H = pd.Series(b5.high.values); L = pd.Series(b5.low.values); Vo = pd.Series(b5.volume.values); lc = np.log(C); r5 = lc.diff(); s = r5.rolling(2016, min_periods=288).std(); F = {}
    for N, nm in TF:
        hh = H.rolling(N, min_periods=N // 2).max(); ll = L.rolling(N, min_periods=N // 2).min(); rg = np.log((hh / ll).replace(0, np.nan))
        F['ret' + nm] = ((lc - lc.shift(N)) / (s * np.sqrt(N))).clip(-5, 5); F['pos' + nm] = (C - ll) / (hh - ll).replace(0, np.nan); F['rng' + nm] = rg / (s * np.sqrt(N)); F['op' + nm] = ((lc - lc.shift(N)) / rg.replace(0, np.nan)).clip(-1, 1)
        if N <= 2016:
            buy = (r5 / s).clip(-3, 3); F['flow' + nm] = (Vo * buy).rolling(N, min_periods=N // 2).sum() / Vo.rolling(N, min_periods=N // 2).sum().replace(0, np.nan); F['vol' + nm] = np.log(r5.rolling(N, min_periods=N // 2).std() / s)
    F['core'] = pd.Series(np.asarray(core, float))
    return pd.DataFrame(F).replace([np.inf, -np.inf], np.nan), lc


def _fit(X, y):
    return HG(max_depth=3, learning_rate=.03, max_iter=200, min_samples_leaf=200, l2_regularization=1.).fit(X, (y > 0).astype(int))


def train(b5, core, years=5):
    """Fits on the last years. The last 365 days are first held out to measure the model honestly; the final model then uses everything."""
    nb = int(years * 365.25 * 288) + 8640 * 2; b = b5.iloc[-nb:]; core = np.asarray(core)[-nb:]; X, lc = feats(b, core); ts = b.index; grid = np.where((ts.hour % 4 == 0) & (ts.minute == 0))[0]; grid = grid[grid >= 8640 * 2]
    Xg = X.values[grid]; tg = ts[grid]; end = ts[-1]; out = {}
    for h, Hn in HOR.items():
        y = (lc.shift(-Hn) - lc).values[grid]; ok = np.isfinite(y) & (y != 0); cut = end - pd.Timedelta(days=365); tr = ok & (tg < cut - pd.Timedelta(minutes=5 * Hn + 10)); te = ok & (tg >= cut)
        if tr.sum() < 3000 or te.sum() < 300: continue
        p = _fit(Xg[tr], y[tr]).predict_proba(Xg[te])[:, 1]; yy = (y[te] > 0).astype(float); br = float((y[tr] > 0).mean()); ps = br + .5 * (p - br); top = p >= np.quantile(p, .9)
        test = dict(n=int(te.sum()), hit=round(float(((p > .5) == (yy > .5)).mean()) * 100, 1), always_up=round(float(yy.mean()) * 100, 1), skill=round(float(1 - ((ps - yy) ** 2).mean() / ((br - yy) ** 2).mean()) * 100, 2), top10_up=round(float(yy[top].mean()) * 100, 1), top10_move_bp=round(float(y[te][top].mean()) * 1e4, 1))
        out[h] = dict(model=_fit(Xg[ok], y[ok]), base=float((y[ok] > 0).mean()), hi=float(np.quantile(p, .9)), lo=float(np.quantile(p, .1)), test=test)
    return out


def predict(models, b5, core):
    b = b5.iloc[-12000:]; X, _ = feats(b, np.asarray(core)[-12000:]); x = X.values[-1:]; out = []
    for h, m in models.items():
        raw = float(m['model'].predict_proba(x)[0, 1]); p = m['base'] + .5 * (raw - m['base']); lab = 'נטייה לעלייה' if raw >= m['hi'] else ('נטייה לירידה' if raw <= m['lo'] else 'ללא נטייה')
        out.append(dict(h=h, name=NAME[h], p_up=round(p * 100, 1), raw=round(raw * 100, 1), label=lab, test=m['test']))
    return out


def log_and_score(path, b5, preds):
    """Writes one line at every 4-hour boundary and grades matured lines against closes that arrived later."""
    ts = b5.index[-1]
    if ts.hour % 4 == 0 and ts.minute == 0 and preds:
        new = not os.path.exists(path)
        with open(path, 'a', encoding='utf-8') as f:
            if new: f.write('t,h,p,price\n')
            for x in preds: f.write(f"{ts.isoformat()},{x['h']},{x['raw']},{float(b5.close.iloc[-1])}\n")
    live = {}
    if os.path.exists(path):
        try:
            d = pd.read_csv(path).drop_duplicates(['t', 'h']); d['t'] = pd.to_datetime(d.t, utc=True); c = b5.close
            for h, Hn in HOR.items():
                x = d[d.h == h]; due = x.t + pd.Timedelta(minutes=5 * Hn); m = due.isin(c.index); x = x[m.values]
                if not len(x): live[h] = dict(n=0, hit=None); continue
                fut = c.reindex(due[m.values]).values; yy = fut > x.price.values; k = fut != x.price.values
                live[h] = dict(n=int(k.sum()), hit=None if not k.sum() else round(float(((x.p.values > 50) == yy)[k].mean()) * 100, 1))
        except Exception:
            pass
    return live
