#!/usr/bin/env python3
"""Daily decline plan: the chance of a fall of 3%, 5% and 10% below today's close within 4 and 7 days, given how volatile the
market is now, and how often such a forecast came true. Built only from days before the forecast day (no look-ahead).
Method: the 20-day realized volatility at each close is put in one of five bins (bin edges from the past only); the chance is
the share of past days in the same bin whose lowest low over the next k days fell x% or more below that close."""
import numpy as np, pandas as pd

LEVELS = (.03, .05, .10); HORIZONS = (4, 7)


def plan(daily, since='2016-01-01'):
    d = daily[['close', 'low']].astype(float).dropna(); d = d[d.index >= pd.Timestamp(since, tz=d.index.tz)]
    if len(d) < 400: return None
    vol = np.log(d.close).diff().rolling(20, min_periods=15).std() * np.sqrt(365)
    out = dict(made=str(d.index[-1].date()), close=float(d.close.iloc[-1]), vol_now_pct=None if vol.iloc[-1] != vol.iloc[-1] else round(float(vol.iloc[-1]) * 100, 1), rows=[], method='התנודתיות של 20 הימים האחרונים מסווגת לאחת מחמש רמות (גבולות רק מהעבר). הסיכוי הוא חלק הימים בעבר באותה רמה שבהם השפל ב-k הימים הבאים ירד x% ויותר מתחת לסגירה.')
    fut = {k: d.low[::-1].rolling(k, min_periods=k).min()[::-1].shift(-1) / d.close - 1 for k in HORIZONS}
    edges = vol.expanding(min_periods=250).quantile(.2), vol.expanding(min_periods=250).quantile(.4), vol.expanding(min_periods=250).quantile(.6), vol.expanding(min_periods=250).quantile(.8)
    b = sum((vol > e).astype(float) for e in edges).where(vol.notna() & edges[0].notna())
    now_bin = b.iloc[-1]
    for k in HORIZONS:
        for x in LEVELS:
            y = (fut[k] <= -x).astype(float).where(fut[k].notna())
            same = (b == now_bin) & y.notna(); base = y.dropna()
            p = float(y[same].mean()) if same.sum() >= 30 else None; p_all = float(base.mean()) if len(base) else None
            # calibration: forecast each past day from its own bin's history up to then, and compare with what happened
            prob = pd.Series(np.nan, index=d.index)
            for bb in range(5):
                m_ = (b == bb); hit = y.where(m_); prob[m_] = hit.shift(k + 1).expanding(min_periods=30).mean()[m_]
            ok = prob.notna() & y.notna() & (d.index >= pd.Timestamp('2022-01-01', tz=d.index.tz)); cal = None
            if ok.sum() > 50: cal = dict(said=round(float(prob[ok].mean()) * 100, 1), happened=round(float(y[ok].mean()) * 100, 1), n=int(ok.sum()))
            out['rows'].append(dict(days=k, fall_pct=int(x * 100), level=round(out['close'] * (1 - x), 0), chance_pct=None if p is None else round(p * 100, 1), chance_any_day_pct=None if p_all is None else round(p_all * 100, 1), since_2022=cal))
    return out
