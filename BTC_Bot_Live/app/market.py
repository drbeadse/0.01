#!/usr/bin/env python3
"""Market understanding layer (v6.9): market states, volatility forecast (HAR) and triggers, all from data up to the moment only.
Nothing here trades by itself; each part is graded on history the same way the live bot would have seen it."""
import numpy as np, pandas as pd

STATES = ['בהלה', 'אופוריה', 'מגמת עלייה', 'מגמת ירידה', 'דשדוש סוער', 'דשדוש רגוע', 'אחר']
STATE_HELP = {'בהלה': 'ירידה של 15% ומעלה מהשיא של 30 יום, בתנודתיות גבוהה מאוד', 'אופוריה': 'עלייה חריגה ב-30 יום בתנודתיות גבוהה',
              'מגמת עלייה': 'עלייה ברורה ב-30 יום בתנועה יעילה', 'מגמת ירידה': 'ירידה ברורה ב-30 יום בתנועה יעילה',
              'דשדוש סוער': 'בלי כיוון ברור, אבל תנודות גדולות', 'דשדוש רגוע': 'בלי כיוון ברור ובתנודות קטנות', 'אחר': 'מצב ביניים'}


def daily(b5):
    """Daily bars and daily realized volatility from 5-minute returns (UTC days; b5 index = bar end)."""
    d0 = (b5.index - pd.Timedelta(minutes=5)).floor('D'); r = np.log(b5.close).diff()
    D = pd.DataFrame({'open': b5.open.groupby(d0).first(), 'high': b5.high.groupby(d0).max(), 'low': b5.low.groupby(d0).min(), 'close': b5.close.groupby(d0).last(),
                      'rv': (r ** 2).groupby(d0).sum(), 'n': r.groupby(d0).count()})
    D = D[D.n >= 200]; D['rvol'] = np.sqrt(D.rv)
    return D


def features(D):
    lc = np.log(D.close); r1 = lc.diff(); vol = r1.rolling(20, min_periods=15).std()
    X = pd.DataFrame(index=D.index)
    X['z30'] = (lc - lc.shift(30)) / (vol * np.sqrt(30)); X['er10'] = (lc - lc.shift(10)).abs() / r1.abs().rolling(10).sum()
    X['volpct'] = vol.rolling(730, min_periods=250).rank(pct=True); X['dd30'] = D.close / D.high.rolling(30, min_periods=20).max() - 1
    X['vol20'] = vol
    return X


def states(D):
    X = features(D); s = pd.Series('אחר', index=X.index, dtype=object)
    rng = X.z30.abs() < 1
    s[rng & (X.volpct < .5)] = 'דשדוש רגוע'; s[rng & (X.volpct >= .5)] = 'דשדוש סוער'
    s[(X.z30 < -1) & (X.er10 > .3)] = 'מגמת ירידה'; s[(X.z30 > 1) & (X.er10 > .3)] = 'מגמת עלייה'
    s[(X.z30 > 2) & (X.volpct > .7)] = 'אופוריה'; s[(X.dd30 < -.15) & (X.volpct > .8)] = 'בהלה'
    s[X.volpct.isna() | X.z30.isna()] = None
    return s, X


def state_table(D, s, since=None, until=None):
    """What happened after each state: next 7-day return, chance of a rise, next 7-day volatility, and chance of a 3% swing within 4 days."""
    lc = np.log(D.close); f7 = lc.shift(-7) - lc
    v7 = np.sqrt(D.rv.shift(-1).rolling(7).sum().shift(-6) / 7) * np.sqrt(365)
    hi4 = D.high[::-1].rolling(4, min_periods=4).max()[::-1].shift(-1) / D.close - 1; lo4 = D.low[::-1].rolling(4, min_periods=4).min()[::-1].shift(-1) / D.close - 1
    T = pd.DataFrame({'s': s, 'f7': f7, 'v7': v7, 'up3': (hi4 >= .03).astype(float).where(hi4.notna()), 'dn3': (lo4 <= -.03).astype(float).where(lo4.notna())}).dropna()
    if since: T = T[T.index >= pd.Timestamp(since, tz=T.index.tz)]
    if until: T = T[T.index < pd.Timestamp(until, tz=T.index.tz)]
    out = {}
    for k, g in T.groupby('s'):
        out[k] = dict(days=int(len(g)), share=round(len(g) / len(T) * 100, 1), ret7=round(float(g.f7.mean()) * 100, 2), up7=round(float((g.f7 > 0).mean()) * 100, 1),
                      vol7=round(float(g.v7.mean()) * 100, 1), up3=round(float(g.up3.mean()) * 100, 1), dn3=round(float(g.dn3.mean()) * 100, 1))
    return out


def har(D, start_year=2016):
    """HAR forecasts of log realized volatility for the next day and the next 7 days, OLS refit every January on the past only."""
    l = np.log(D.rvol.clip(lower=1e-5)); X = pd.DataFrame({'d': l, 'w': np.log(D.rvol.rolling(7).mean()), 'm': np.log(D.rvol.rolling(30).mean())})
    y1 = l.shift(-1); y7 = np.log(D.rvol.shift(-1).rolling(7).mean().shift(-6))
    P = pd.DataFrame(index=D.index, columns=['h1', 'h7', 'rw1', 'rw7', 'ew', 'y1', 'y7'], dtype=float); P['y1'] = y1; P['y7'] = y7
    P['rw1'] = l; P['rw7'] = np.log(D.rvol.rolling(7).mean())
    P['ew'] = np.log(np.sqrt(D.rv.ewm(alpha=.06, adjust=False).mean()))
    for Y in range(start_year, pd.Timestamp.now(tz='UTC').year + 1):
        t0 = pd.Timestamp(f'{Y}-01-01', tz=D.index.tz)
        for h, y in (('h1', y1), ('h7', y7)):
            tr = (X.index < t0 - pd.Timedelta(days=8)) & X.notna().all(axis=1) & y.notna()
            if tr.sum() < 400: continue
            A = np.c_[np.ones(tr.sum()), X[tr].values]; b = np.linalg.lstsq(A, y[tr].values, rcond=None)[0]
            te = (X.index >= t0) & (X.index < pd.Timestamp(f'{Y + 1}-01-01', tz=D.index.tz)) & X.notna().all(axis=1)
            P.loc[te, h] = np.c_[np.ones(te.sum()), X[te].values] @ b
    return P


def har_score(P, since='2022-01-01'):
    m = P.index >= pd.Timestamp(since, tz=P.index.tz); out = {}
    for h, rw in (('1', 'rw1'), ('7', 'rw7')):
        q = P[m][[f'h{h}', rw, 'ew', f'y{h}']].dropna(); y = q[f'y{h}']
        out[h] = dict(n=int(len(q)), har=round(float(((q[f'h{h}'] - y) ** 2).mean()), 4), last=round(float(((q[rw] - y) ** 2).mean()), 4), ewma=round(float(((q.ew - y) ** 2).mean()), 4))
        out[h]['gain_vs_best'] = round((1 - out[h]['har'] / min(out[h]['last'], out[h]['ewma'])) * 100, 1)
    return out


def last_friday(y, m):
    d = pd.Timestamp(y, m, 1) + pd.offsets.MonthEnd(0)
    while d.dayofweek != 4: d -= pd.Timedelta(days=1)
    return d


def triggers_now(b5, D, funding=None):
    """Triggers the bot watches right now: next options expiry, weekend, CME gap, funding extreme, latest liquidation candle."""
    now = b5.index[-1]; out = []
    ex = last_friday(now.year, now.month).tz_localize('UTC') + pd.Timedelta(hours=8)
    if ex < now: n2 = now + pd.offsets.MonthBegin(1); ex = last_friday(n2.year, n2.month).tz_localize('UTC') + pd.Timedelta(hours=8)
    out.append(dict(name='פקיעת אופציות חודשית (Deribit)', when=str(ex)[:16], note=f'בעוד {round((ex - now).total_seconds() / 86400, 1)} ימים'))
    out.append(dict(name='סוף שבוע', when='עכשיו' if now.dayofweek >= 5 else f'בעוד {5 - now.dayofweek} ימים', note='בסוף שבוע הטווח היומי קטן יותר בממוצע'))
    if funding is not None and len(funding) > 400:
        f = funding.dropna(); p = float((f.iloc[-400:] <= f.iloc[-1]).mean() * 100); out.append(dict(name='מימון', when=str(f.index[-1])[:10], note=f'אחוזון {p:.0f} מ-400 הימים האחרונים'))
    L = liquidations(b5.iloc[-288 * 7:])
    if len(L): x = L.iloc[-1]; out.append(dict(name='נר חיסולים אחרון (7 ימים)', when=str(L.index[-1])[:16], note=('זנב ארוך למטה' if x.side > 0 else 'זנב ארוך למעלה') + f', טווח פי {x.mult:.1f} מהרגיל'))
    return out


def liquidations(b5, mult=8., vmult=5.):
    """5-minute candles with a range at least `mult` times the median of the last day and volume `vmult` times the median, with a long wick."""
    rg = (b5.high - b5.low) / b5.close; mr = rg.rolling(288, min_periods=200).median().shift(1); mv = b5.volume.rolling(288, min_periods=200).median().shift(1)
    pos = (b5.close - b5.low) / (b5.high - b5.low).replace(0, np.nan)
    hit = (rg >= mult * mr) & (b5.volume >= vmult * mv)
    side = np.where(pos > .6, 1, np.where(pos < .4, -1, 0))
    L = pd.DataFrame({'side': side, 'mult': rg / mr}, index=b5.index)[hit.values & (side != 0)]
    return L
