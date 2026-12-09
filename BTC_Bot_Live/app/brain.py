#!/usr/bin/env python3
"""Market brain (6.9): market states, volatility forecast, four defined swing setups with volatility-scaled exits and a learned
filter, a portfolio of sleeves, and honest scoring (deflated Sharpe). Everything is walk-forward: each year uses only data and
trades that ended before it began. Rules were written in PREREG_v69 before results were seen."""
import numpy as np, pandas as pd, warnings
from numba import njit
from scipy.stats import norm, kruskal
from sklearn.cluster import KMeans
from sklearn.linear_model import LogisticRegression as LR
import swing as SW
warnings.filterwarnings('ignore')
NOW_Y = lambda: pd.Timestamp.now(tz='UTC').year
STATE_NAMES = ['ירידה חדה', 'ירידה', 'דשדוש', 'עלייה', 'עלייה חזקה']


# ---------- A. market states
def state_features(close):
    lc = np.log(close); r1 = lc.diff()
    return pd.DataFrame({'r30': lc - lc.shift(30), 'er30': (lc - lc.shift(30)).abs() / r1.abs().rolling(30).sum(),
                         'vol30': r1.rolling(30).std() * np.sqrt(365), 'dd365': close / close.rolling(365, min_periods=120).max() - 1}, index=close.index)


def states(close, k=5, first_year=2017, train_from='2014-01-01'):
    """Daily state 0..4, ordered by the state's typical 30-day return (0 = sharp fall ... 4 = strong rise). Refit every January."""
    X = state_features(close); tz = X.index.tz; st = pd.Series(np.nan, index=X.index); cent = {}
    for Y in range(first_year, NOW_Y() + 1):
        a = pd.Timestamp(f'{Y}-01-01', tz=tz); b = pd.Timestamp(f'{Y + 1}-01-01', tz=tz)
        tr = X[(X.index >= pd.Timestamp(train_from, tz=tz)) & (X.index < a)].dropna(); te = X[(X.index >= a) & (X.index < b)].dropna()
        if len(tr) < 500 or not len(te): continue
        mu, sd = tr.mean(), tr.std(); km = KMeans(k, n_init=10, random_state=0).fit(((tr - mu) / sd).values)
        C = km.cluster_centers_ * sd.values + mu.values; order = np.argsort(C[:, 0]); rank = np.empty(k, int); rank[order] = np.arange(k)
        st[te.index] = rank[km.predict(((te - mu) / sd).values)]; cent[Y] = {int(rank[i]): dict(zip(X.columns, np.round(C[i], 3))) for i in range(k)}
    return st, cent


def state_report(close, st, since='2022-01-01'):
    """What followed each state: next 7 and 30 days, out of sample from `since`, plus the share of days with a 3% move within 4 days."""
    lc = np.log(close); f7 = lc.shift(-7) - lc; f30 = lc.shift(-30) - lc; v30 = lc.diff()[::-1].rolling(30).std()[::-1].shift(-1) * np.sqrt(365)
    mx = pd.concat([close.shift(-i) for i in range(1, 5)], axis=1); up3 = (mx.max(axis=1) / close - 1 >= .03); dn3 = (mx.min(axis=1) / close - 1 <= -.03)
    D = pd.DataFrame({'s': st, 'f7': f7, 'f30': f30, 'v30': v30, 'up3': up3, 'dn3': dn3}); D = D[D.index >= pd.Timestamp(since, tz=D.index.tz)].dropna(subset=['s'])
    rows = []
    for s, g in D.groupby('s'):
        g7 = g.f7.dropna(); g30 = g.f30.dropna()
        rows.append(dict(state=int(s), name=STATE_NAMES[int(s)], days=int(len(g)), share=round(len(g) / len(D) * 100, 1), next7=round(float(np.expm1(g7.mean())) * 100, 2) if len(g7) else None,
                         up7=round(float((g7 > 0).mean()) * 100, 1) if len(g7) else None, next30=round(float(np.expm1(g30.mean())) * 100, 2) if len(g30) else None,
                         up30=round(float((g30 > 0).mean()) * 100, 1) if len(g30) else None, vol30=round(float(g.v30.mean()) * 100, 1), up3_4d=round(float(g.up3.mean()) * 100, 1), dn3_4d=round(float(g.dn3.mean()) * 100, 1)))
    s_ = D.s.values; runs = []; c = 1
    for i in range(1, len(s_)):
        if s_[i] == s_[i - 1]: c += 1
        else: runs.append(c); c = 1
    runs.append(c); g = [x.f30.dropna().values for _, x in D.groupby('s') if x.f30.notna().sum() > 20]; gv = [x.v30.dropna().values for _, x in D.groupby('s') if x.v30.notna().sum() > 20]
    p_ret = float(kruskal(*g).pvalue) if len(g) > 1 else None; p_vol = float(kruskal(*gv).pvalue) if len(gv) > 1 else None
    return dict(since=since, rows=rows, mean_stay_days=round(float(np.mean(runs)), 1), p_ret=p_ret, p_vol=p_vol,
                kept=bool(p_ret is not None and p_ret < .01 and p_vol < .01 and np.mean(runs) >= 10))


# ---------- B. volatility forecast
def rv_daily(b5):
    r = np.log(b5.close).diff(); d = (b5.index - pd.Timedelta(minutes=5)).floor('D')
    return (r ** 2).groupby(d).sum().replace(0, np.nan).dropna()


def har(rv, h, first_year=2017):
    """Forecast of log realized variance over the next h days; refit every January (Corsi 2009)."""
    l1 = np.log(rv); X = pd.DataFrame({'d': l1, 'w': np.log(rv.rolling(5).mean()), 'm': np.log(rv.rolling(22).mean())})
    y = np.log(rv[::-1].rolling(h).sum()[::-1].shift(-1)); p = pd.Series(np.nan, index=rv.index); tz = rv.index.tz
    for Y in range(first_year, NOW_Y() + 1):
        a = pd.Timestamp(f'{Y}-01-01', tz=tz); b = pd.Timestamp(f'{Y + 1}-01-01', tz=tz)
        tr = X.index < a - pd.Timedelta(days=h + 1); m = tr & X.notna().all(axis=1) & y.notna(); te = (X.index >= a) & (X.index < b) & X.notna().all(axis=1)
        if m.sum() < 500: continue
        A = np.c_[np.ones(m.sum()), X[m].values]; beta = np.linalg.lstsq(A, y[m].values, rcond=None)[0]; p[te] = np.c_[np.ones(te.sum()), X[te].values] @ beta
    r2 = rv.ewm(alpha=.06, adjust=False).mean(); base_ew = np.log(r2 * h); base_20 = np.log(rv.rolling(20).mean() * h)
    return p, y, base_ew, base_20


# ---------- C. defined setups with volatility-scaled exits and a learned filter
@njit
def _tb2(H, L, C, pos, bb, n, side):
    m = len(pos); ret = np.full(m, np.nan); ex = np.full(m, -1); kind = np.zeros(m)
    for k in range(m):
        i = pos[k]; b = bb[k]
        if i < 0 or i >= len(C) - 1 or not (b > 0): continue
        e = C[i]; tp = e * (1 + b) if side > 0 else e * (1 - b); sl = e * (1 - b) if side > 0 else e * (1 + b); done = False; last = min(i + n, len(C) - 1)
        for j in range(i + 1, last + 1):
            if side > 0:
                if L[j] <= sl: ret[k] = sl / e - 1; ex[k] = j; kind[k] = -1; done = True; break
                if H[j] >= tp: ret[k] = tp / e - 1; ex[k] = j; kind[k] = 1; done = True; break
            else:
                if H[j] >= sl: ret[k] = (e - sl) / e; ex[k] = j; kind[k] = -1; done = True; break
                if L[j] <= tp: ret[k] = (e - tp) / e; ex[k] = j; kind[k] = 1; done = True; break
        if not done:
            if i + n < len(C): j = i + n; ret[k] = (C[j] / e - 1) if side > 0 else (e - C[j]) / e; ex[k] = j
            else: ex[k] = -2
    return ret, ex, kind


def outcomes_dyn(b5, times, barrier, H, side, P=SW.PREREG):
    pos = b5.index.get_indexer(times); n = int(H * 288)
    r, ex, kind = _tb2(b5.high.values.astype(float), b5.low.values.astype(float), b5.close.values.astype(float), pos.astype(np.int64), np.asarray(barrier, float), n, int(side))
    held = np.where(ex >= 0, (ex - pos) / 288., np.nan); net = r - 2 * (P['fee'] + P['slip']) - (P['short_fund_day'] * held if side < 0 else 0.)
    return pd.DataFrame({'net': net, 'exit': pd.DatetimeIndex([b5.index[j] if j >= 0 else pd.NaT for j in ex]), 'kind': kind, 'open': (ex == -2) | (pos == len(b5) - 1),
                         'entry': b5.close.values[np.clip(pos, 0, None)], 'barrier': barrier}, index=times)


SETUPS = {'P1': ('קנייה בתיקון בתוך מגמת עלייה', 1), 'P2': ('קנייה אחרי בהלה', 1), 'P3L': ('פריצה למעלה אחרי דשדוש צר', 1), 'P3S': ('שבירה למטה אחרי דשדוש צר', -1), 'P4': ('שורט אחרי אופוריה', -1)}


def signals(b5, F):
    """Boolean signal per setup at each 4-hour close, from data up to that close."""
    h = SW.hourly(b5); hi96 = h.h.shift(1).rolling(96).max().reindex(F.index); lo96 = h.l.shift(1).rolling(96).min().reindex(F.index); c = h.c.reindex(F.index)
    s24 = F.vol24 * np.sqrt(24); core = F['core'] if 'core' in F else pd.Series(np.nan, index=F.index)
    return {'P1': (core >= .75) & (F.z96 <= -1.5), 'P2': (F.r24 <= -2.5 * s24) & (F.volz > 1), 'P3L': (F.volpct <= .2) & (c > hi96), 'P3S': (F.volpct <= .2) & (c < lo96),
            'P4': (F.r24 >= 2.5 * s24) & (F.pos720 >= .9)}


def meta_wf(X, O, sig, first_year=2017, min_train=80):
    """Learned filter: chance that this setup's trade ends in profit, trained each January on its own earlier, ended trades."""
    p = pd.Series(np.nan, index=X.index); y = (O.net > 0).astype(float).where(O.net.notna()); tz = X.index.tz
    for Y in range(first_year, NOW_Y() + 1):
        a = pd.Timestamp(f'{Y}-01-01', tz=tz); b = pd.Timestamp(f'{Y + 1}-01-01', tz=tz)
        tr = sig & (O.exit < a) & y.notna(); te = sig & (X.index >= a) & (X.index < b)
        if tr.sum() < min_train or te.sum() == 0: continue
        cols = [c for c in X.columns if X.loc[tr, c].notna().sum() > .8 * tr.sum() and X.loc[tr, c].nunique() > 1]
        Xt = X.loc[tr, cols]; med = Xt.median(); mu = Xt.fillna(med).mean(); sd = Xt.fillna(med).std().replace(0, 1)
        f = lambda Z: ((Z.fillna(med) - mu) / sd).clip(-6, 6).values
        if y[tr].nunique() < 2: continue
        m = LR(C=.1, max_iter=1000).fit(f(Xt), y[tr].values); p[te] = m.predict_proba(f(X.loc[te, cols]))[:, 1]
    return p


def take(sig, O, p, theta, start=None, end=None):
    ok = sig & O.net.notna() & ((p >= theta) if theta > 0 else True)
    idx = O.index[ok.values]; tz = O.index.tz
    if start: idx = idx[idx >= pd.Timestamp(start, tz=tz)]
    if end: idx = idx[idx < pd.Timestamp(end, tz=tz)]
    out = []; free = None
    for t in idx:
        if free is not None and t < free: continue
        out.append((t, O.net[t], O.kind[t], O.exit[t])); free = O.exit[t]
    return pd.DataFrame(out, columns=['t', 'net', 'kind', 'exit']).set_index('t') if out else pd.DataFrame(columns=['net', 'kind', 'exit'])


# ---------- D/E. portfolio of sleeves and honest scoring
def daily_from_trades(T, index):
    """Daily returns of a sleeve that puts all its money in each trade; the trade's result is booked on its exit day."""
    r = pd.Series(0., index=index)
    if len(T):
        d = pd.DatetimeIndex(pd.to_datetime(T.exit, utc=True)).floor('D')
        d = d.tz_convert(index.tz) if index.tz is not None else d.tz_localize(None)
        g = np.log1p(T.net.astype(float).values)
        s = pd.Series(g, index=d).groupby(level=0).sum(); s = s[s.index.isin(index)]; r[s.index] = np.expm1(s.values)
    return r


def portfolio(R, win=60):
    """Weights inverse to each sleeve's 60-day volatility, set on the first day of each month from past days only, no leverage."""
    vol = R.rolling(win, min_periods=30).std().shift(1); inv = 1 / vol.replace(0, np.nan); w = inv.div(inv.sum(axis=1), axis=0)
    first = R.index.to_series().dt.to_period('M') != R.index.to_series().shift(1).dt.to_period('M'); w = w.where(np.repeat(first.values[:, None], w.shape[1], axis=1)).ffill().fillna(1 / R.shape[1])
    return (w * R).sum(axis=1), w


def metrics(r):
    r = r.dropna(); q = (1 + r).cumprod()
    return dict(final=round(float(q.iloc[-1]) * 1000, 0), max_dd=round(float((q / q.cummax() - 1).min()) * 100, 1), sharpe=round(float(r.mean() / r.std() * np.sqrt(365)), 2) if r.std() > 0 else None)


def deflated_sharpe(r, n_trials):
    """Probability that the true Sharpe is above zero after accounting for n_trials variants tried (Bailey and Lopez de Prado 2014)."""
    r = np.asarray(pd.Series(r).dropna(), float); T = len(r); sr = r.mean() / r.std(); sk = float(pd.Series(r).skew()); ku = float(pd.Series(r).kurt()) + 3
    g = .5772156649; v = 1 / T
    sr0 = np.sqrt(v) * ((1 - g) * norm.ppf(1 - 1 / n_trials) + g * norm.ppf(1 - 1 / (n_trials * np.e)))
    z = (sr - sr0) * np.sqrt(T - 1) / np.sqrt(max(1e-12, 1 - sk * sr + (ku - 1) / 4 * sr ** 2))
    return dict(sharpe_daily=round(float(sr), 4), threshold=round(float(sr0), 4), dsr=round(float(norm.cdf(z)), 3), trials=n_trials, days=T)


# ---------- triggers (descriptive: what usually followed; no trading)
def triggers(b5, F, funding=None, since='2022-01-01'):
    h = SW.hourly(b5); idx = F.index; c = h.c.reindex(idx); tz = idx.tz
    rng = ((h.h - h.l) / h.c); medr = rng.rolling(720, min_periods=200).median(); lv = np.log(h.v + 1); vz = (lv - lv.rolling(720).mean()) / lv.rolling(720).std()
    wick = ((rng > 3 * medr) & (vz > 2)).rolling(24).max().reindex(idx).astype(bool)
    fu = None
    if funding is not None and len(funding):
        f_ = funding.copy(); f_.index = pd.DatetimeIndex(f_.index).tz_convert('UTC').normalize() if f_.index.tz is not None else pd.DatetimeIndex(f_.index).tz_localize('UTC').normalize()
        f_ = f_[~f_.index.duplicated(keep='last')]; q90 = f_.rolling(365, min_periods=90).quantile(.9); q10 = f_.rolling(365, min_periods=90).quantile(.1)
        day = idx.floor('D') - pd.Timedelta(days=1); fv = f_.reindex(day).values; fu = (pd.Series(fv >= q90.reindex(day).values, index=idx), pd.Series(fv <= q10.reindex(day).values, index=idx))
    d = idx.to_series(); lastfri = (d.dt.dayofweek == 4) & ((d + pd.Timedelta(days=7)).dt.month != d.dt.month)
    fri = h.c[(h.index.dayofweek == 4) & (h.index.hour == 22)]; sun = h.c[(h.index.dayofweek == 6) & (h.index.hour == 23)]
    gap = pd.Series(np.nan, index=idx)
    if len(fri) and len(sun):
        fr = fri.reindex(idx, method='ffill'); su = sun.reindex(idx, method='ffill'); g = su / fr - 1; mon_tue = d.dt.dayofweek.isin([0, 1]).values; gap = g.where(mon_tue)
    s24 = F.vol24 * np.sqrt(24)
    T = {'סוף שבוע': pd.Series(d.dt.dayofweek.values >= 5, index=idx), 'יום פקיעת אופציות חודשית': lastfri,
         'פער CME מעל 1% (שני-שלישי)': gap.abs() > .01, 'הלם תנודתיות (פי 2 מהרגיל)': F.vol24 > 2 * F.vol720,
         'נר חיסולים ב-24 שעות': wick, 'תנועה חריגה ב-24 שעות': F.r24.abs() > 2.5 * s24}
    if fu: T['מימון גבוה (עשירון עליון)'] = fu[0]; T['מימון נמוך (עשירון תחתון)'] = fu[1]
    f1 = np.log(c.shift(-6) / c); f4 = np.log(c.shift(-24) / c); r1 = (h.h.rolling(24).max().shift(-24) / h.l.rolling(24).min().shift(-24) - 1).reindex(idx)
    m = (idx >= pd.Timestamp(since, tz=tz)); base = dict(next1=float(np.expm1(f1[m].mean())) * 100, up1=float((f1[m] > 0).mean()) * 100, range1=float(r1[m].median()) * 100)
    out = []
    for name, s in T.items():
        s = s.fillna(False).astype(bool); k = m & s.values
        if k.sum() < 10: continue
        out.append(dict(name=name, active=bool(s.iloc[-1]), count=int(k.sum()), next1=round(float(np.expm1(f1[k].mean())) * 100, 2), up1=round(float((f1[k] > 0).mean()) * 100, 1),
                        next4=round(float(np.expm1(f4[k].mean())) * 100, 2), up4=round(float((f4[k] > 0).mean()) * 100, 1), range1=round(float(r1[k].median()) * 100, 2)))
    return dict(since=since, base={k: round(v, 2) for k, v in base.items()}, rows=out)


def live(b5, close, funding=None, core=None, research=None):
    """Everything the 'market brain' tab shows. close: finished daily closes (UTC day index)."""
    st, cent = states(close); rep = state_report(close, st); cur = st.dropna()
    now = None if not len(cur) else dict(state=int(cur.iloc[-1]), name=STATE_NAMES[int(cur.iloc[-1])], since=str(cur[cur != cur.iloc[-1]].index[-1].date()) if (cur != cur.iloc[-1]).any() else str(cur.index[0].date()),
                                          features={k: round(float(v), 3) for k, v in state_features(close).iloc[-1].items()})
    last90 = [dict(d=str(t.date()), s=int(v)) for t, v in cur.iloc[-90:].items()]
    rv = rv_daily(b5); H = {}
    for h in (1, 7):
        p, y, e, a = har(rv, h); mm = (p.index >= pd.Timestamp('2022-01-01', tz=p.index.tz)) & p.notna() & y.notna() & e.notna() & a.notna()
        pn = p.dropna(); ann = lambda lv: float(np.sqrt(np.exp(lv) / h * 365)) * 100
        H[h] = dict(vol_ann_pct=round(ann(pn.iloc[-1]), 1) if len(pn) else None, move_pct=round(float(np.sqrt(np.exp(pn.iloc[-1]))) * 100, 2) if len(pn) else None,
                    ewma_ann_pct=round(ann(e.dropna().iloc[-1]), 1) if e.notna().any() else None, mse=dict(har=round(float(((p - y)[mm] ** 2).mean()), 3), ewma=round(float(((e - y)[mm] ** 2).mean()), 3), avg20=round(float(((a - y)[mm] ** 2).mean()), 3)))
    F = SW.features(b5, funding, core); F = F[F.index >= pd.Timestamp('2016-01-01', tz='UTC')]
    S = signals(b5, F); act = {k: bool(v.fillna(False).iloc[-1]) for k, v in S.items()}
    tr = triggers(b5, F, funding)
    return dict(made=pd.Timestamp.now(tz='UTC').strftime('%Y-%m-%d %H:%M'), now=now, states=rep, last90=last90, centroids=cent.get(max(cent)) if cent else None, har=H, triggers=tr,
                setups=[dict(key=k, title=v[0], side='קנייה' if v[1] > 0 else 'מכירה בחסר', active_now=act.get(k), record=(research or {}).get(k)) for k, v in SETUPS.items()])


def pf_value(pf, vals):
    """Portfolio of sleeves: value now from this month's weights and each sleeve's value at the month's start."""
    if not pf or not pf.get('months'): return None
    m = pf['months'][max(pf['months'])]; tot = 0.
    for k, w in m['weights'].items():
        v0 = m['start_values'].get(k); v = vals.get(k)
        if not v0 or v is None: return None
        tot += w * v / v0
    return m['value'] * tot
