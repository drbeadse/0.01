"""9.0 shared code: hourly features, path / direction / plan labels (numba), the six plans. Used by the research (r11_12.py) and copied
into the bot as app/pathmodel.py so the live engine and the research are the same code."""
import numpy as np, pandas as pd
from numba import njit

PLANS = [(.005, .01, .015), (.005, .02, .02), (.01, .01, .02), (.01, .02, .02), (.02, .02, .03), (.02, .03, .03)]
TF, TH = 12, 48
PATHS = [(.01, 24), (.02, 48)]
DIRS = [4, 24]


def hourly(m):
    return m.resample('1h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'volume': 'sum'}).dropna()


def features(h):
    c = h.close; lr = np.log(c).diff(); f = pd.DataFrame(index=h.index)
    for k in (1, 4, 24, 72, 168): f[f'r{k}'] = np.log(c / c.shift(k))
    f['v24'] = lr.rolling(24).std(); f['v168'] = lr.rolling(168).std(); f['vr'] = f.v24 / f.v168
    for k in (24, 168):
        mx = h.high.rolling(k).max(); mn = h.low.rolling(k).min(); f[f'pos{k}'] = (c - mn) / (mx - mn); f[f'ma{k}'] = c / c.rolling(k).mean() - 1
    f['vol'] = np.log((h.volume.rolling(24).mean() + 1e-9) / (h.volume.rolling(168).mean() + 1e-9))
    f = f.shift(1)                                                     # known at the open of the hour
    f['hs'] = np.sin(2 * np.pi * h.index.hour / 24); f['hc'] = np.cos(2 * np.pi * h.index.hour / 24)
    f['ws'] = np.sin(2 * np.pi * h.index.dayofweek / 7); f['wc'] = np.cos(2 * np.pi * h.index.dayofweek / 7)
    return f.replace([np.inf, -np.inf], np.nan)


@njit(cache=True)
def path_label(O, H, L, b, T):
    n = len(O); y = np.full(n, -1.)
    for i in range(n - T):
        up = O[i] * (1 + b); dn = O[i] * (1 - b)
        for j in range(i, i + T):
            hu = H[j] >= up; hd = L[j] <= dn
            if hu and hd: break                                        # both in one hour: unknown order, left out
            if hu: y[i] = 1.; break
            if hd: y[i] = 0.; break
    return y


@njit(cache=True)
def plan_label(O, H, L, C, off, tp, sl, Tf, Th, fee, slip):
    """Class (0 no fill, 1 target, 2 stop, 3 timeout), net result, and the hour index when the plan ends."""
    n = len(O); cls = np.full(n, -1); pnl = np.zeros(n); end = np.zeros(n, np.int64)
    for i in range(n - Tf - Th - 1):
        e = O[i] * (1 - off); fi = -1
        for j in range(i, i + Tf):
            if L[j] <= e: fi = j; break
        if fi < 0: cls[i] = 0; pnl[i] = 0.; end[i] = i + Tf; continue
        t_ = e * (1 + tp); s_ = e * (1 - sl); done = False
        for j in range(fi, fi + Th):
            if L[j] <= s_: cls[i] = 2; pnl[i] = (1 - sl) * (1 - slip) * (1 - fee) / (1 + fee) - 1; end[i] = j; done = True; break
            if j > fi and H[j] >= t_: cls[i] = 1; pnl[i] = (1 + tp) * (1 - fee) / (1 + fee) - 1; end[i] = j; done = True; break
        if not done:
            k = fi + Th - 1; cls[i] = 3; pnl[i] = C[k] / e * (1 - fee) / (1 + fee) - 1; end[i] = k
    return cls, pnl, end


def dir_label(O, C, h):
    n = len(O); y = np.full(n, np.nan); y[:n - h + 1] = (C[h - 1:] > O[:n - h + 1]).astype(float); return y


def hgb(multi=False):
    from sklearn.ensemble import HistGradientBoostingClassifier
    return HistGradientBoostingClassifier(max_iter=150, learning_rate=.05, max_leaf_nodes=15, l2_regularization=1., min_samples_leaf=200, random_state=0)
