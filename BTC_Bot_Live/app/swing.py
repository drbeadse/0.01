#!/usr/bin/env python3
"""Swing lab: detects and forecasts short swings like 17-21.10.2026 (a 3% move within days) and trades them on paper only if the
method passed rules fixed in advance (PREREG below). Everything is walk-forward: each year's forecasts come from a model trained only
on trades that had already ended before that year began.
Setup = enter at a 4-hour close, exit at the first of +b / -b on the 5-minute path (both in one bar counts as the stop), or after H days.
Features (~40) from data up to the decision time only. Models: gradient boosting and logistic regression, retrained every year."""
import numpy as np, pandas as pd, warnings
from numba import njit
from sklearn.ensemble import HistGradientBoostingClassifier as HGB
from sklearn.linear_model import LogisticRegression as LR
from sklearn.metrics import roc_auc_score
warnings.filterwarnings('ignore')

PREREG = dict(written='2026-11-11', barriers=(.02, .03, .05), holds=(2, 4, 7), thetas=(.50, .55, .60, .65, .70), fee=.001, slip=.0002, short_fund_day=.0003,
              train_from='2014-01-01', test_years=tuple(range(2017, 2027)), choose_years=(2017, 2021), min_trades_choose=100, min_t_choose=2.,
              validate_from='2022-01-01', min_trades_val=50, min_t_val=2., min_pos_years=3)
FEATS = None


def hourly(b5):
    h = pd.DataFrame({'o': b5.open.resample('1h', label='right', closed='right').first(), 'h': b5.high.resample('1h', label='right', closed='right').max(),
                      'l': b5.low.resample('1h', label='right', closed='right').min(), 'c': b5.close.resample('1h', label='right', closed='right').last(),
                      'v': b5.volume.resample('1h', label='right', closed='right').sum()}).dropna(subset=['c'])
    return h


def features(b5, funding=None, core=None):
    """Feature table at every 4-hour close. funding: daily funding by UTC day (sum); core: confirmed core target by day. Both are used from the previous day."""
    h = hourly(b5); c = h.c; lc = np.log(c); r1 = lc.diff(); F = pd.DataFrame(index=h.index)
    for k in (1, 4, 12, 24, 96, 168, 720): F[f'r{k}'] = lc - lc.shift(k)
    for k in (24, 168, 720): F[f'vol{k}'] = r1.rolling(k, min_periods=k // 2).std()
    F['vr1'] = F.vol24 / F.vol168; F['vr2'] = F.vol168 / F.vol720
    F['volpct'] = F.vol24.rolling(2160, min_periods=500).rank(pct=True)
    for k in (96, 168, 720):
        lo = h.l.rolling(k, min_periods=k // 2).min(); hi = h.h.rolling(k, min_periods=k // 2).max(); F[f'pos{k}'] = (c - lo) / (hi - lo)
        F[f'dlo{k}'] = np.log(c / lo) / (F.vol24 * np.sqrt(24)); F[f'dhi{k}'] = np.log(hi / c) / (F.vol24 * np.sqrt(24))
    for k in (720, 2160): F[f'dd{k}'] = c / h.h.rolling(k, min_periods=k // 2).max() - 1
    for k in (96, 168): F[f'er{k}'] = (lc - lc.shift(k)).abs() / r1.abs().rolling(k).sum()
    F['z96'] = (lc - lc.rolling(96).mean()) / lc.rolling(96).std()
    lv = np.log(h.v.rolling(24).sum() + 1); F['volz'] = (lv - lv.rolling(720).mean()) / lv.rolling(720).std()
    o24 = c.shift(24); h24 = h.h.rolling(24).max(); l24 = h.l.rolling(24).min(); rg = (h24 - l24).replace(0, np.nan)
    F['uwick'] = (h24 - np.maximum(o24, c)) / rg; F['lwick'] = (np.minimum(o24, c) - l24) / rg; F['body'] = (c - o24) / rg
    r4 = lc - lc.shift(4); s = np.sign(r4).fillna(0).values; st = np.zeros(len(s))
    for i in range(4, len(s)): st[i] = (st[i - 4] + s[i]) if np.sign(st[i - 4]) == s[i] and s[i] != 0 else s[i]
    F['streak'] = st; F['hour'] = h.index.hour; F['dow'] = h.index.dayofweek
    day = h.index.floor('D') - pd.Timedelta(days=1)
    if funding is not None:
        if not isinstance(funding.index, pd.DatetimeIndex): funding = pd.Series(dtype=float, index=pd.DatetimeIndex([], tz='UTC'))   # 8.0: no funding file yet
        fu = funding.copy(); fu.index = pd.DatetimeIndex(fu.index).tz_convert('UTC').normalize() if fu.index.tz is not None else pd.DatetimeIndex(fu.index).tz_localize('UTC').normalize()
        fu = fu[~fu.index.duplicated(keep='last')]; F['fund'] = fu.reindex(day).values; F['fund7'] = fu.rolling(7, min_periods=3).mean().reindex(day).values
    if core is not None:
        co = core.copy(); co.index = pd.DatetimeIndex(co.index).tz_convert('UTC').normalize() if co.index.tz is not None else pd.DatetimeIndex(co.index).tz_localize('UTC').normalize()
        F['core'] = co[~co.index.duplicated(keep='last')].reindex(day).values
    F = F[(F.index.hour % 4) == 0]
    return F.replace([np.inf, -np.inf], np.nan)


@njit
def _tb(H, L, C, pos, b, n, side):
    m = len(pos); ret = np.full(m, np.nan); ex = np.full(m, -1); kind = np.zeros(m)
    for k in range(m):
        i = pos[k]
        if i < 0 or i >= len(C) - 1: continue
        e = C[i]; tp = e * (1 + b) if side > 0 else e * (1 - b); sl = e * (1 - b) if side > 0 else e * (1 + b); done = False; last = min(i + n, len(C) - 1)
        for j in range(i + 1, last + 1):
            if side > 0:
                if L[j] <= sl: ret[k] = sl / e - 1; ex[k] = j; kind[k] = -1; done = True; break
                if H[j] >= tp: ret[k] = tp / e - 1; ex[k] = j; kind[k] = 1; done = True; break
            else:
                if H[j] >= sl: ret[k] = (e - sl) / e; ex[k] = j; kind[k] = -1; done = True; break
                if L[j] <= tp: ret[k] = (e - tp) / e; ex[k] = j; kind[k] = 1; done = True; break
        if not done:
            if i + n < len(C):
                j = i + n; ret[k] = (C[j] / e - 1) if side > 0 else (e - C[j]) / e; ex[k] = j
            else: ex[k] = -2                                   # still open: neither barrier touched and time not up
    return ret, ex, kind


def outcomes(b5, times, b, H, side, P=PREREG):
    """Net return of the setup entered at each decision time (5-minute path), the exit time, and how it ended (1 target, -1 stop, 0 time)."""
    pos = b5.index.get_indexer(times); n = int(H * 288)
    r, ex, kind = _tb(b5.high.values.astype(float), b5.low.values.astype(float), b5.close.values.astype(float), pos.astype(np.int64), float(b), n, int(side))
    held = np.where(ex >= 0, (ex - pos) / 288., np.nan)
    net = r - 2 * (P['fee'] + P['slip']) - (P['short_fund_day'] * held if side < 0 else 0.)
    ext = pd.DatetimeIndex([b5.index[j] if j >= 0 else pd.NaT for j in ex])
    return pd.DataFrame({'net': net, 'exit': ext, 'kind': kind, 'held': held, 'open': (ex == -2) | (pos == len(b5) - 1), 'entry': b5.close.values[np.clip(pos, 0, None)]}, index=times)


def _model(kind):
    if kind == 'hgb': return HGB(max_depth=3, learning_rate=.05, max_iter=300, min_samples_leaf=200, l2_regularization=1.)
    return LR(C=.1, max_iter=1000)


def walk_forward(F, O, kind, P=PREREG):
    """Yearly expanding walk-forward. Train only on trades that ended before the test year began."""
    X = F.copy(); y = (O.net > 0).astype(float).where(O.net.notna()); p = pd.Series(np.nan, index=F.index)
    t0 = pd.Timestamp(P['train_from'], tz='UTC')
    for Y in range(P['test_years'][0], max(P['test_years'][-1], pd.Timestamp.now(tz='UTC').year) + 1):   # a new model each January, trained only on trades already ended
        ys = pd.Timestamp(f'{Y}-01-01', tz='UTC'); ye = pd.Timestamp(f'{Y + 1}-01-01', tz='UTC')
        tr = (X.index >= t0) & (O.exit < ys) & y.notna(); te = (X.index >= ys) & (X.index < ye)
        if tr.sum() < 2000 or te.sum() == 0: continue
        cols = [c for c in X.columns if X.loc[tr, c].notna().sum() > 500 and X.loc[tr, c].nunique() > 1]   # only signals that existed in the training years
        Xt = X.loc[tr, cols]; Xs = X.loc[te, cols]; med = Xt.median()
        if kind == 'lr':
            mu = Xt.fillna(med).mean(); sd = Xt.fillna(med).std().replace(0, 1); f = lambda Z: ((Z.fillna(med) - mu) / sd).clip(-6, 6).values
        else: f = lambda Z: Z.values
        m = _model(kind).fit(f(Xt), y[tr].values); p[te] = m.predict_proba(f(Xs))[:, 1]
    return p


def trade(p, O, theta, start=None, end=None):
    """Take the setup when the probability is at least theta, one position at a time."""
    idx = p.index[(p >= theta) & O.net.notna().values]
    if start is not None: idx = idx[idx >= pd.Timestamp(start, tz='UTC')]
    if end is not None: idx = idx[idx < pd.Timestamp(end, tz='UTC')]
    out = []; free = None
    for t in idx:
        if free is not None and t < free: continue
        out.append((t, O.net[t], O.kind[t])); free = O.exit[t]
    return pd.DataFrame(out, columns=['t', 'net', 'kind']).set_index('t') if out else pd.DataFrame(columns=['net', 'kind'])


def stats(T):
    if not len(T): return dict(n=0)
    r = T.net.astype(float); n = len(r); t = float(r.mean() / (r.std(ddof=1) / np.sqrt(n))) if n > 2 and r.std() > 0 else 0.
    yr = r.groupby(r.index.year).sum()
    return dict(n=n, mean_pct=round(float(r.mean()) * 100, 3), t=round(t, 2), hit=round(float((r > 0).mean()) * 100, 1), target_hit=round(float((T.kind == 1).mean()) * 100, 1),
                total_pct=round(float(np.expm1(np.log1p(r).sum())) * 100, 1), years={int(k): round(float(v) * 100, 2) for k, v in yr.items()})


def accuracy(p, O, start):
    m = (p.index >= pd.Timestamp(start, tz='UTC')) & p.notna().values & O.net.notna().values
    if m.sum() < 200: return None
    y = (O.net[m] > 0).astype(float).values; q = p[m].values; base = float(y.mean())
    return dict(n=int(m.sum()), auc=round(float(roc_auc_score(y, q)), 3), brier_skill=round(float(1 - ((q - y) ** 2).mean() / ((base - y) ** 2).mean()) * 100, 2), base_win=round(base * 100, 1))


def run_lab(b5, funding=None, core=None, P=PREREG, log=print):
    F = features(b5, funding, core); F = F[F.index >= pd.Timestamp('2013-01-01', tz='UTC')]; res = []; probs = {}
    for side in (1, -1):
        for b in P['barriers']:
            for H in P['holds']:
                O = outcomes(b5, F.index, b, H, side); name = f"{'long' if side > 0 else 'short'}_{int(b * 100)}pct_{H}d"
                base_all = stats(trade(pd.Series(1., index=F.index), O, .5, P['validate_from']))
                for kind in ('hgb', 'lr'):
                    p = walk_forward(F, O, kind, P); probs[(name, kind)] = (p, O)
                    acc = accuracy(p, O, P['validate_from'])
                    for th in P['thetas']:
                        ch = stats(trade(p, O, th, f"{P['choose_years'][0]}-01-01", f"{P['choose_years'][1] + 1}-01-01"))
                        res.append(dict(setup=name, side=side, b=b, H=H, model=kind, theta=th, choose=ch, acc=acc, always_val=base_all))
                log(f'{name} done')
    ok = [r for r in res if r['choose'].get('n', 0) >= P['min_trades_choose'] and r['choose'].get('t', 0) >= P['min_t_choose']]
    sel = max(ok, key=lambda r: r['choose']['mean_pct']) if ok else None; val = None; passed = False
    if sel:
        p, O = probs[(sel['setup'], sel['model'])]; T = trade(p, O, sel['theta'], P['validate_from']); val = stats(T)
        yrs = [v for k, v in (val.get('years') or {}).items() if 2022 <= k <= 2026]
        passed = val.get('n', 0) >= P['min_trades_val'] and val.get('mean_pct', 0) > 0 and val.get('t', 0) >= P['min_t_val'] and sum(v > 0 for v in yrs) >= P['min_pos_years'] \
            and val.get('mean_pct', 0) > (sel['always_val'].get('mean_pct') or -9)
    return dict(F=F, res=res, sel=sel, val=val, passed=bool(passed), probs=probs)


SEL = dict(setup='long_5pct_7d', side=1, b=.05, H=7, model='lr', theta=.65, chosen='2026-11-11',
           choose=dict(n=164, mean_pct=.864, t=2.33), validation=dict(n=109, mean_pct=.851, t=2.06, bootstrap_p=.021, years={2022: -9.16, 2023: 62.38, 2024: 44.51, 2025: -6.2, 2026: 1.25}),
           fragile='שביר: באותה שיטה עם סף 60% t של 1.3, עם סף 70% t של 1.07, ובמודל העצים לא עובר. ההבחנה הכללית חלשה (AUC ‏0.517 מ-2022).')
NAMES = {1: 'קנייה', -1: 'מכירה בחסר'}


def trade_live(p, O, theta, start):
    """Like trade(), from `start`, plus the position still open now (if any)."""
    idx = p.index[(p >= theta) & (p.index >= pd.Timestamp(start, tz='UTC'))]; closed = []; free = None; opn = None
    for t in idx:
        if free is not None and t < free: continue
        if O.open[t]: opn = dict(t=str(t)[:16], entry=float(O.entry[t]), p=round(float(p[t]) * 100, 1)); break
        if O.net[t] != O.net[t]: continue
        closed.append(dict(t=str(t)[:16], exit=str(O.exit[t])[:16], entry=float(O.entry[t]), net_pct=round(float(O.net[t]) * 100, 2), kind=int(O.kind[t]), p=round(float(p[t]) * 100, 1))); free = O.exit[t]
    return closed, opn


def live(b5, funding=None, core=None, start_live=None, P=PREREG):
    """Everything the bot shows about short swings: the chance of every setup now with its walk-forward accuracy,
    and the paper account of the one method that passed (history since 2022 and live since start_live)."""
    F = features(b5, funding, core); F = F[F.index >= pd.Timestamp('2013-01-01', tz='UTC')]; rows = []; sel = None
    for side in (1, -1):
        for b in P['barriers']:
            for H in P['holds']:
                O = outcomes(b5, F.index, b, H, side); p = walk_forward(F, O, 'lr', P); name = f"{'long' if side > 0 else 'short'}_{int(b * 100)}pct_{H}d"
                acc = accuracy(p, O, P['validate_from']); pn = p.dropna()
                rows.append(dict(setup=name, side=NAMES[side], b=int(b * 100), H=H, p_now=None if not len(pn) else round(float(pn.iloc[-1]) * 100, 1), at=None if not len(pn) else str(pn.index[-1])[:16], acc=acc,
                                 verdict=None if not acc else ('מזהה מעט טוב מניחוש' if acc['auc'] >= .53 and acc['brier_skill'] > -.5 else 'כמעט כמו ניחוש')))
                if name == SEL['setup']: sel = (p, O)
    out = dict(rows=rows, sel=SEL, made=pd.Timestamp.now(tz='UTC').strftime('%Y-%m-%d %H:%M'), prereg=P['written'])
    if sel:
        p, O = sel; T = trade(p, O, SEL['theta'], P['validate_from']); st = stats(T); eq = (1 + T.net.astype(float)).cumprod() * 1000 if len(T) else pd.Series(dtype=float)
        out['hist'] = dict(stats=st, final=round(float(eq.iloc[-1]), 2) if len(eq) else 1000., max_dd=round(float((eq / eq.cummax() - 1).min() * 100), 1) if len(eq) else 0.,
                           trades=[dict(t=str(t)[:16], net_pct=round(float(r.net) * 100, 2), kind=int(r.kind)) for t, r in T.tail(40).iterrows()])
        Ta = trade(p, O, SEL['theta'], '2017-01-01'); out['hist_exits'] = [dict(exit=str(O.exit[t])[:10], net=float(r.net)) for t, r in Ta.iterrows()]
        rec = p[p.index >= p.index[-1] - pd.Timedelta(days=30)].dropna(); out['recent'] = [dict(t=str(t)[:16], p=round(float(v) * 100, 1)) for t, v in rec.items()]
        if start_live:
            closed, opn = trade_live(p, O, SEL['theta'], start_live); v = 1000.
            for x in closed: v *= 1 + x['net_pct'] / 100
            if opn:
                tp = opn['entry'] * (1 + SEL['b']); sl = opn['entry'] * (1 - SEL['b']); opn.update(tp=round(tp, 2), sl=round(sl, 2), until=str(pd.Timestamp(opn['t'], tz='UTC') + pd.Timedelta(days=SEL['H']))[:16])
            out['live'] = dict(start=str(start_live)[:16], closed=closed, open=opn, value_closed=round(v, 2))
    return out
