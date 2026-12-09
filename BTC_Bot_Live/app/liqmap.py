"""9.9.1: the liquidation map from the collected data (the map's "positioning: open interest, funding and liquidations are collected;
there is no liquidation map").

An ESTIMATE from a model, not exchange data (no exchange publishes where its users' liquidations sit). From the bot's daily metrics
(data/collect/metrics_daily.csv: Binance BTCUSDT open interest 'oi' in BTC and the top traders' long/short ratio 'top', backfilled from
data.binance.vision and collected forward) and the daily highs and lows:
  - each day's rise in open interest is new positions opened near that day's close, split into longs and shorts by the top traders'
    long share that day (top / (1 + top));
  - they are spread over leverage 10x, 25x, 50x and 100x (weights 0.4, 0.3, 0.2, 0.1: an assumption, shown on the page), each with its
    liquidation price (long: close x (1 - 1/L + 0.5%), short: close x (1 + 1/L - 0.5%));
  - a fall in open interest closes positions of every bucket in proportion; a level the price has since crossed (the day's low for
    longs, the high for shorts) is gone.
What is left is binned around the current price. It is shown, never traded: no pre-registered test has used it.
"""
import os
import numpy as np, pandas as pd

LEV = ((10, .4), (25, .3), (50, .2), (100, .1)); MM = .005

def load(home):
    p = os.path.join(home, 'data', 'collect', 'metrics_daily.csv')
    if not os.path.exists(p): return None
    try:
        d = pd.read_csv(p, usecols=['t', 'oi', 'top']).dropna(subset=['oi'])
        d.index = pd.to_datetime(d.t.astype('int64'), unit='ms', utc=True).floor('D'); d = d[~d.index.duplicated(keep='last')].sort_index()
        return d[['oi', 'top']].astype(float)
    except Exception: return None

def build(metrics, daily, px, days=365, band=.3, bins=30):
    """metrics: oi (BTC) and top by day; daily: the daily bars (high, low, close). Returns the estimated BTC to be liquidated per price bin."""
    if metrics is None or not len(metrics) or daily is None or not len(daily) or not px: return dict(ok=False, why='אין עדיין נתוני פוזיציות פתוחות')
    d = daily.copy(); d.index = pd.DatetimeIndex(d.index).floor('D'); d = d[~d.index.duplicated(keep='last')]
    m = metrics.join(d[['high', 'low', 'close']], how='inner'); m = m[m.index >= m.index[-1] - pd.Timedelta(days=days)]
    if len(m) < 10: return dict(ok=False, why=f'רק {len(m)} ימים של פוזיציות פתוחות עם מחיר')
    pos = []                                                               # [side, liq_price, btc]
    prev = None
    for t, r in m.iterrows():
        if pos:                                                            # crossed levels are gone
            pos = [p for p in pos if not ((p[0] > 0 and r.low <= p[1]) or (p[0] < 0 and r.high >= p[1]))]
        if prev is not None:
            dlt = r.oi - prev
            if dlt > 0:
                ls = r.top / (1 + r.top) if r.top == r.top and r.top > 0 else .5
                for L, w in LEV:
                    pos.append([1, r.close * (1 - 1 / L + MM), dlt * ls * w]); pos.append([-1, r.close * (1 + 1 / L - MM), dlt * (1 - ls) * w])
            elif dlt < 0 and pos:
                tot = sum(p[2] for p in pos); f = max(0., 1 + dlt / tot) if tot > 0 else 0.
                for p in pos: p[2] *= f
        prev = r.oi
    edges = np.linspace(px * (1 - band), px * (1 + band), bins + 1); rows = []
    for a, b in zip(edges[:-1], edges[1:]):
        lo_ = sum(p[2] for p in pos if p[0] > 0 and a <= p[1] < b); sh_ = sum(p[2] for p in pos if p[0] < 0 and a <= p[1] < b)
        rows.append(dict(lo=round(a, 0), hi=round(b, 0), mid_pct=round(((a + b) / 2 / px - 1) * 100, 1), longs_btc=round(lo_, 1), shorts_btc=round(sh_, 1)))
    below = [r for r in rows if r['mid_pct'] < 0]; above = [r for r in rows if r['mid_pct'] > 0]
    top_l = max(below, key=lambda r: r['longs_btc']) if below else None; top_s = max(above, key=lambda r: r['shorts_btc']) if above else None
    return dict(ok=True, px=px, days=int(len(m)), rows=rows, biggest_long_zone=top_l, biggest_short_zone=top_s,
                longs_within_10pct=round(sum(r['longs_btc'] for r in below if r['mid_pct'] >= -10), 1), shorts_within_10pct=round(sum(r['shorts_btc'] for r in above if r['mid_pct'] <= 10), 1),
                leverage=[dict(x=L, weight=w) for L, w in LEV], source='Binance BTCUSDT: פוזיציות פתוחות ויחס הסוחרים הגדולים (data.binance.vision ואיסוף יומי)',
                note='הערכה ממודל, לא נתון של הבורסה: כל עלייה בפוזיציות הפתוחות נפתחה ליד הסגירה של אותו יום, מתחלקת לפי יחס הסוחרים הגדולים ומפוזרת על מינוף 10 עד 100. רמה שהמחיר כבר חצה נמחקת. מוצג בלבד, לא נבדק כאות.')
