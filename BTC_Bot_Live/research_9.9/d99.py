"""Shared data for the 9.9 research (PREREG_b part n)."""
import json, numpy as np, pandas as pd
R = '/home/claude/research'
def v7days():
    d = pd.read_pickle(f'{R}/v21/v7days.pkl'); d.index = pd.DatetimeIndex(d.index); d.index = d.index.tz_localize('UTC') if d.index.tz is None else d.index
    d['x'] = d.target.astype(float).ffill().fillna(0) / 100; return d
def minutes(start='2016-12-01'):
    m = pd.read_pickle(f'{R}/out/m1.pkl'); return m[m.index >= start][['open', 'high', 'low', 'close']].dropna()
def daily_bitstamp():
    d = v7days(); return d[['o', 'h', 'l', 'c']].rename(columns=dict(o='open', h='high', l='low', c='close'))
def funding_daily():
    b = pd.read_csv(f'{R}/ext/historical-funding-rates-fetcher/data/BTC-USDT/BTC-USDT_binance_2020-01-01_2024-01-01_funding_history.csv'); b['Date'] = pd.to_datetime(b['Date'], utc=True)
    s1 = b.set_index('Date')['Funding Rate'].resample('D').sum()
    j = json.load(open(f'{R}/ext2/crypto-market-data/data/daily/btc_funding_rates.json'))['data']
    s2 = pd.Series({pd.Timestamp(x['timestamp'], unit='ms', tz='UTC').floor('D'): x['value'] / 100 * 3 for x in j})
    s = pd.concat([s1[s1.index < s2.index.min()], s2]).sort_index(); return s[~s.index.duplicated()]
def cmd(name):
    j = json.load(open(f'{R}/ext2/crypto-market-data/data/daily/{name}.json'))['data']
    return pd.Series({pd.Timestamp(x['timestamp'], unit='ms', tz='UTC').floor('D'): x['value'] for x in j}).sort_index()
def coinmetrics(coin):
    f = f'{R}/ext2/cm/eth.csv' if coin == 'eth' else f'{R}/ext12/cm_btc.csv'
    c = pd.read_csv(f, usecols=['time', 'PriceUSD']).dropna(); s = pd.Series(c.PriceUSD.values.astype(float), index=pd.to_datetime(c.time, utc=True)); return s
PER = (('2018-2021', '2018-01-01', '2022-01-01'), ('2022+', '2022-01-01', '2026-11-09'))
def dd(v): v = np.asarray(v, float); return round(float((v / np.maximum.accumulate(v) - 1).min() * 100), 1)
def years_better(v, b, years=range(2022, 2027)):
    n = 0
    for y in years:
        a, c = v[v.index.year == y], b[b.index.year == y]
        if len(a) > 5 and len(c) > 5 and a.iloc[-1] / a.iloc[0] > c.iloc[-1] / c.iloc[0]: n += 1
    return n
def daily_engine(x, o, cost=.003, start=1000.):
    """x: exposure for each day (applied at that day's open), o: daily opens. Value at each open; open-to-next-open returns."""
    x = x.reindex(o.index).ffill().fillna(0).values; o = o.values; v = np.empty(len(o)); val = start; prev = 0.
    for i in range(len(o)):
        if i > 0: val *= 1 + prev * (o[i] / o[i - 1] - 1)
        val -= abs(x[i] - prev) * val * cost; prev = x[i]; v[i] = val
    return v
def judge(row, base, nb=None, keys=None):
    """usual pass: both periods above, 3 of 5 years, dd not worse by 2; luck guard from nb (dict key -> neighbours)."""
    A, B = row['2018-2021'], row['2022+']; ok = {}
    for k in keys:
        ok[k] = bool(A[k]['final'] > A[base]['final'] and B[k]['final'] > B[base]['final'] and B[k].get('years_better', 0) >= 3 and A[k]['dd'] >= A[base]['dd'] - 2 and B[k]['dd'] >= B[base]['dd'] - 2)
    both = {k: bool(A[k]['final'] > A[base]['final'] and B[k]['final'] > B[base]['final']) for k in keys}
    return ok, {k: bool(ok[k] and (nb is None or any(both.get(n, False) for n in nb.get(k, [])))) for k in keys}
