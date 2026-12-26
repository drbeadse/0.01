#!/usr/bin/env python3
"""Automatic tests on derivatives and option data collected on this computer. The rules below were fixed in advance and do not change with the results.
A passing result is only reported as a candidate. It does not change any trade."""
import json, os, warnings
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression as LR
warnings.filterwarnings('ignore')


def _z(s, w=90):
    return ((s - s.rolling(w, min_periods=w // 2).mean()) / s.rolling(w, min_periods=w // 2).std()).clip(-4, 4)


def _load(p, col='v'):
    try:
        d = pd.read_csv(p); d.index = pd.to_datetime(d.iloc[:, 0], unit='ms', utc=True).dt.floor('D'); return d[~d.index.duplicated(keep='last')].sort_index()
    except Exception:
        return None


def features(home, idx):
    """Every collected series is lagged one extra day, as in the tests made before release."""
    c = f'{home}/data/collect'; f = pd.DataFrame(index=idx); info = {}; L1 = lambda s: s.reindex(idx).ffill(limit=2).shift(1)
    m = _load(f'{c}/metrics_daily.csv')
    if m is not None and len(m) > 60:
        info['binance_metrics'] = dict(days=len(m), first=str(m.index[0].date()), last=str(m.index[-1].date())); f['oi7'] = _z(np.log(L1(m.oi)).diff(7)); f['oi1'] = _z(np.log(L1(m.oi)).diff()); f['taker'] = _z(L1(m.taker)); f['taker7'] = _z(L1(m.taker).rolling(7).mean()); f['top'] = _z(L1(m.top))
    d = _load(f'{c}/dvol.csv')
    if d is not None and len(d) > 60:
        info['dvol'] = dict(days=len(d), first=str(d.index[0].date()), last=str(d.index[-1].date())); f['dv'] = _z(L1(d.close)); f['dvchg'] = _z(L1(d.close).diff(3))
    fr = None
    try:
        x = pd.read_csv(f'{c}/funding_binance.csv'); s = pd.Series(x.rate.values, index=pd.to_datetime(x.t, unit='ms', utc=True)); fr = s.resample('1D').sum(); info['funding'] = dict(days=len(fr), first=str(fr.index[0].date()), last=str(fr.index[-1].date())); f['fund'] = _z(L1(fr))
    except Exception:
        pass
    return f, info, d


def direction(F, close, h):
    lg = np.log(close); y = lg.shift(-h) - lg; r1 = lg.diff(); b = pd.DataFrame({'r7': lg.diff(7) / (r1.rolling(60).std() * np.sqrt(7)), 'r30': lg.diff(30) / (r1.rolling(60).std() * np.sqrt(30))}).clip(-4, 4); full = pd.concat([b, F], axis=1); ok = full.notna().all(axis=1).values; idx = close.index
    Q = pd.date_range(idx[0].normalize(), idx[-1] + pd.Timedelta(days=92), freq='QS'); P = pd.Series(np.nan, index=idx); Br = P.copy(); t_ = (y > 0).astype(float)
    for a, z in zip(Q[:-1], Q[1:]):
        cut = a - pd.Timedelta(days=h + 1); seg = (idx >= a) & (idx < z) & ok; tr = (idx < cut) & ok & y.notna().values
        if seg.sum() == 0 or tr.sum() < 300: continue
        P[seg] = LR(C=.02, max_iter=500).fit(full.values[tr], t_.values[tr]).predict_proba(full.values[seg])[:, 1]; Br[seg] = t_.values[tr].mean()
    e = pd.DataFrame({'p': P, 'br': Br, 'y': y}).dropna()
    if len(e) < 100: return None
    yb = (e.y > 0).astype(float); s = e.br + .5 * (e.p - e.br); sk = float(1 - ((s - yb) ** 2).mean() / ((e.br - yb) ** 2).mean()) * 100
    return dict(h=h, n=len(e), hit=round(float(((s > .5) == (yb > .5)).mean()) * 100, 1), base=round(float(max(yb.mean(), 1 - yb.mean())) * 100, 1), skill=round(sk, 2), verdict='מועמד' if sk > 0 and len(e) >= 500 else 'לא עבר' if len(e) >= 500 else 'מדגם קטן')


def range_dvol(Fw, Xb, dvol):
    if dvol is None: return None
    yv = np.log(Fw.R.clip(lower=1e-5)); day = (Fw.index - pd.Timedelta(minutes=5)).floor('D'); dv = pd.Series(dvol.close.reindex(day - pd.Timedelta(days=2), method='ffill').values, index=Fw.index); Xp = Xb.assign(dv=np.log(dv / 100 / np.sqrt(365)))
    def fp(X):
        A = np.column_stack([np.ones(len(X)), X.values]); v = np.isfinite(A).all(1); out = np.full(len(X), np.nan); y = yv.values
        for a in range(0, len(X), 30):
            z = min(a + 30, len(X)); use = np.arange(max(0, a - 1095), a); use = use[v[use] & np.isfinite(y[use])]
            if len(use) < 250: continue
            c = np.linalg.lstsq(A[use], y[use], rcond=None)[0]; s = np.arange(a, z); s = s[v[s]]; out[s] = A[s] @ c
        return pd.Series(out, index=X.index)
    a, b = fp(Xb), fp(Xp); g = (a.notna() & b.notna() & Fw.R.notna()).values
    if g.sum() < 100: return dict(n=int(g.sum()), verdict='מדגם קטן')
    y = yv[g]; r = lambda p: round(float(1 - ((y - p[g]) ** 2).sum() / ((y - y.mean()) ** 2).sum()) * 100, 1); ra, rb = r(a), r(b)
    return dict(n=int(g.sum()), r2_without=ra, r2_with=rb, verdict='משפר את חיזוי הטווח' if rb > ra else 'לא משפר')


def bid_filters(F, trips):
    if trips is None or len(trips) == 0: return []
    T = trips.copy(); T['day'] = (T.t - pd.Timedelta(days=2)).dt.floor('D'); out = []
    for c in F.columns:
        x = pd.DataFrame({'r': T.ret.values, 'v': F[c].reindex(T.day).values}).dropna()
        if len(x) < 25: continue
        m = x.v.median(); hi = x.r[x.v >= m]; lo = x.r[x.v < m]; t = float((hi.mean() - lo.mean()) / np.sqrt(hi.var() / len(hi) + lo.var() / len(lo)))
        out.append(dict(feature=c, n=len(x), high_pct=round(float(hi.mean()) * 100, 2), low_pct=round(float(lo.mean()) * 100, 2), t=round(t, 2), verdict='מועמד' if abs(t) >= 3 and len(x) >= 80 else 'לא מובהק'))
    return sorted(out, key=lambda r: -abs(r['t']))


def run(home, close, Fw, Xb, trips):
    F, info, dvol = features(home, close.index); o = dict(updated=str(pd.Timestamp.now(tz='UTC'))[:16], data=info, rules='סף קבוע מראש: ציון חיובי על 500 תצפיות לפחות, או t של 3 על 80 סבבים לפחות')
    if F.shape[1] == 0: o['status'] = 'ממתין לנתונים'; o['micro'] = micro(home); return o
    o['micro'] = micro(home)
    o['direction'] = [x for x in (direction(F.dropna(axis=1, how='all'), close, h) for h in (1, 7, 30)) if x]; o['range_dvol'] = range_dvol(Fw, Xb, dvol); o['bid_filters'] = bid_filters(F, trips); o['status'] = 'רץ'
    return o


def micro(home, close5=None):
    """Pre-registered test of the live order flow and order book collected on this computer.
    Question: does the last hour's buy/sell imbalance or book imbalance tell where price goes next (1 and 4 hours), well enough to pay a trading fee?
    Rules fixed before any data exists: needs 30 days; first 2/3 of the days to fit, last 1/3 to test; passes only if the test skill is positive,
    the extreme-imbalance move is larger than 30 bp (a round trip at 0.15% per side) and its t-statistic is at least 3."""
    p = f'{home}/data/collect/micro_1min.csv'
    if not os.path.exists(p): return dict(status='ממתין לנתונים', days=0, need=30)
    try:
        d = pd.read_csv(p, header=None, names=['t', 'p', 'buy', 'sell', 'n', 'bi', 'spr'], on_bad_lines='skip')
    except Exception as e:
        return dict(status=f'שגיאת קריאה: {type(e).__name__}', days=0, need=30)
    d = d.dropna(subset=['t', 'p']); d['t'] = pd.to_datetime(d.t.astype('int64'), unit='s', utc=True); d = d.drop_duplicates('t').set_index('t').sort_index(); d = d.asfreq('1min')
    days = round(float((d.index[-1] - d.index[0]).total_seconds() / 86400), 1) if len(d) > 1 else 0.; cover = round(float(d.p.notna().mean()) * 100, 1) if len(d) else 0.
    o = dict(days=days, need=30, coverage_pct=cover, rows=int(d.p.notna().sum()))
    if days < 30: o['status'] = f'אוסף נתונים ({days:.0f}/30 ימים)'; return o
    p_ = d.p.ffill(limit=5); v = (d.buy + d.sell).fillna(0.); imb = (d.buy - d.sell).fillna(0.); bi = pd.to_numeric(d.bi, errors='coerce')
    X = pd.DataFrame({'flow60': imb.rolling(60, min_periods=40).sum() / v.rolling(60, min_periods=40).sum().replace(0, np.nan), 'flow15': imb.rolling(15, min_periods=10).sum() / v.rolling(15, min_periods=10).sum().replace(0, np.nan),
                      'book60': bi.rolling(60, min_periods=30).mean(), 'ret60': np.log(p_ / p_.shift(60))})
    out = []
    for h in (60, 240):
        y = np.log(p_.shift(-h) / p_); g = X.join(y.rename('y')).iloc[::15].dropna(); g = g[g.y != 0]
        if len(g) < 500: continue
        cut = g.index[0] + (g.index[-1] - g.index[0]) * 2 / 3; tr = g[g.index < cut - pd.Timedelta(minutes=h)]; te = g[g.index >= cut]
        cols = ['flow60', 'flow15', 'book60', 'ret60']; mu = tr[cols].mean(); sd = tr[cols].std().replace(0, 1)
        m = LR(C=.1, max_iter=500).fit(((tr[cols] - mu) / sd).values, (tr.y > 0).astype(int)); pt = m.predict_proba(((te[cols] - mu) / sd).values)[:, 1]; yb = (te.y > 0).astype(float).values; br = float((tr.y > 0).mean()); ps = br + .5 * (pt - br)
        sk = float(1 - ((ps - yb) ** 2).mean() / ((br - yb) ** 2).mean()) * 100
        for c in ('flow60', 'book60'):
            hi = tr[c].quantile(.9); lo = tr[c].quantile(.1); a = te.y[te[c] >= hi]; b = te.y[te[c] <= lo]
            if len(a) < 20 or len(b) < 20: continue
            diff = float(a.mean() - b.mean()); t = diff / np.sqrt(a.var() / len(a) + b.var() / len(b))
            ok = sk > 0 and abs(diff) * 1e4 > 30 and abs(t) >= 3
            out.append(dict(h='שעה' if h == 60 else '4 שעות', feature='זרימת קונים/מוכרים' if c == 'flow60' else 'ספר פקודות', n_test=int(len(te)), skill=round(sk, 2), extreme_high_bp=round(float(a.mean()) * 1e4, 1), extreme_low_bp=round(float(b.mean()) * 1e4, 1), t=round(t, 2), verdict='עבר: מועמד לבדיקה במסחר' if ok else 'לא עבר'))
    o['tests'] = out; o['status'] = 'נבדק'; o['rule'] = 'עובר רק אם: ציון חיובי בשליש האחרון, הפרש מעל 30 נ"ב, ו-t של 3 לפחות'
    return o


def micro_hist(home):
    """The same pre-registered order-flow rules as micro(), run now on ~13 months of Binance minute candles (taker-buy volume gives the
    buy/sell flow). The order-book part has no free history and stays live-only. Exchange differs from Bitstamp; the question is the same."""
    p = f'{home}/data/collect/vision_klines_1m.csv.gz'
    if not os.path.exists(p): return dict(status='ממתין להורדה מ-Binance', days=0)
    d = pd.read_csv(p); d['t'] = pd.to_datetime(d.t.astype('int64'), unit='s', utc=True); d = d.drop_duplicates('t').set_index('t').sort_index().asfreq('1min')
    days = round(float((d.index[-1] - d.index[0]).total_seconds() / 86400), 1) if len(d) > 1 else 0.
    o = dict(days=days, source='Binance BTCUSDT, נרות דקה', rows=int(d.c.notna().sum()))
    if days < 30: o['status'] = f'מוריד היסטוריה ({days:.0f} ימים עד עכשיו)'; return o
    p_ = d.c.ffill(limit=5); v = d.v.fillna(0.); imb = (2 * d.tb - d.v).fillna(0.)
    X = pd.DataFrame({'flow60': imb.rolling(60, min_periods=40).sum() / v.rolling(60, min_periods=40).sum().replace(0, np.nan),
                      'flow15': imb.rolling(15, min_periods=10).sum() / v.rolling(15, min_periods=10).sum().replace(0, np.nan), 'ret60': np.log(p_ / p_.shift(60))})
    out = []
    for h in (60, 240):
        y = np.log(p_.shift(-h) / p_); g = X.join(y.rename('y')).iloc[::15].dropna(); g = g[g.y != 0]
        if len(g) < 500: continue
        cut = g.index[0] + (g.index[-1] - g.index[0]) * 2 / 3; tr = g[g.index < cut - pd.Timedelta(minutes=h)]; te = g[g.index >= cut]
        cols = ['flow60', 'flow15', 'ret60']; mu = tr[cols].mean(); sd = tr[cols].std().replace(0, 1)
        m = LR(C=.1, max_iter=500).fit(((tr[cols] - mu) / sd).values, (tr.y > 0).astype(int)); pt = m.predict_proba(((te[cols] - mu) / sd).values)[:, 1]
        yb = (te.y > 0).astype(float).values; br = float((tr.y > 0).mean()); ps = br + .5 * (pt - br); sk = float(1 - ((ps - yb) ** 2).mean() / ((br - yb) ** 2).mean()) * 100
        hi = tr.flow60.quantile(.9); lo = tr.flow60.quantile(.1); a = te.y[te.flow60 >= hi]; b = te.y[te.flow60 <= lo]
        if len(a) < 20 or len(b) < 20: continue
        diff = float(a.mean() - b.mean()); t = diff / np.sqrt(a.var() / len(a) + b.var() / len(b)); ok = sk > 0 and abs(diff) * 1e4 > 30 and abs(t) >= 3
        out.append(dict(h='שעה' if h == 60 else '4 שעות', feature='זרימת קונים/מוכרים', n_test=int(len(te)), skill=round(sk, 2), diff_bp=round(diff * 1e4, 1), t=round(float(t), 2), passed=bool(ok)))
    o.update(tests=out, status='נבדק', test_from=str(cut.date()) if out else None, rule='אותם כללים שנקבעו מראש: ציון חיובי בשליש האחרון, הפרש מעל 30 נ"ב, ו-t של 3 לפחות',
             verdict=('עבר' if any(x['passed'] for x in out) else 'לא עבר') if out else 'אין מספיק נתונים')
    return o


def dvol_test(home, close):
    """Pre-registered here, before any result was seen (2026-11-11). Question: does a jump in the options fear index (Deribit DVOL)
    warn of a fall? Signal day: DVOL's 5-day change is in the top 10% of the first two thirds of the history. Outcome: within the next 30 days
    the price touches 10% or more below that day's close. Test on the last third only. Passes only with at least 15 signal days in the test,
    a fall rate at least twice that of other days, and a two-proportion z of 2 or more. DVOL history is daily from 2021."""
    p = f'{home}/data/collect/dvol.csv'
    if not os.path.exists(p): return dict(status='ממתין להורדת DVOL')
    v = pd.read_csv(p); v.index = pd.DatetimeIndex(pd.to_datetime(v.t.astype('int64'), unit='ms', utc=True)).normalize(); v = v[~v.index.duplicated(keep='last')].close.astype(float).sort_index()
    if len(v) < 300: return dict(status=f'מעט נתונים ({len(v)} ימים)')
    c = close.copy(); c.index = pd.to_datetime(c.index, utc=True).normalize(); fut = c[::-1].rolling(30, min_periods=30).min()[::-1].shift(-1) / c - 1
    D = pd.DataFrame({'ch5': np.log(v / v.shift(5)), 'fall': (fut <= -.10).astype(float).where(fut.notna())}).dropna()
    if len(D) < 300: return dict(status='מעט נתונים חופפים')
    cut = D.index[int(len(D) * 2 / 3)]; tr = D[D.index < cut]; te = D[D.index >= cut]; th = float(tr.ch5.quantile(.9))
    a = te.fall[te.ch5 >= th]; b = te.fall[te.ch5 < th]; pa, pb = float(a.mean()) if len(a) else np.nan, float(b.mean()) if len(b) else np.nan
    pp = float(te.fall.mean()); z = (pa - pb) / np.sqrt(pp * (1 - pp) * (1 / max(len(a), 1) + 1 / max(len(b), 1))) if 0 < pp < 1 and len(a) and len(b) else np.nan
    ok = len(a) >= 15 and pb > 0 and pa >= 2 * pb and z >= 2
    aa = D.fall[D.ch5 >= th]; bb = D.fall[D.ch5 < th]
    return dict(status='נבדק', days=int(len(D)), since=str(D.index[0].date()), test_from=str(cut.date()), signal_days_test=int(len(a)), fall_rate_signal=round(pa * 100, 1), fall_rate_other=round(pb * 100, 1),
                z=None if z != z else round(float(z), 2), all_period=dict(signal_days=int(len(aa)), fall_rate_signal=round(float(aa.mean()) * 100, 1), fall_rate_other=round(float(bb.mean()) * 100, 1)),
                verdict='עבר: מועמד לאזהרה' if ok else 'לא עבר', rule='ימי אות: קפיצה של 5 ימים ב-DVOL בעשירון העליון. עובר רק עם 15 ימי אות לפחות בשליש האחרון, שיעור ירידות של 10% פי 2 לפחות, ו-z של 2 לפחות. נקבע לפני שהתוצאה נראתה.',
                note='ימים חופפים: ימי אות סמוכים הם כמעט אותו אירוע, ולכן ה-z אופטימי.')
