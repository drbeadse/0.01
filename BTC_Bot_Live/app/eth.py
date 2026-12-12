#!/usr/bin/env python3
"""ETH replication on this computer: downloads Bitstamp ETH/USD 5-minute candles (resumable), then runs the frozen V7 rules unchanged on ETH.
Rules fixed before any result (same as the 2016-2019 Bitfinex test done in the cloud):
 range bid passes if its closed round trips since 2022 have a positive mean, a t-statistic of at least 2, and the bid-only account ends above its cash;
 short passes if core + short ends above core alone since 2022 with a max drawdown no worse by more than 5 points.
The ETH core is the frozen price-only trend-rule basket (no on-chain data for ETH), confirmed 5 days. No interest and no funding."""
import json, os, time, urllib.request, importlib.util
import numpy as np, pandas as pd

URL = os.environ.get('BOT_ETH_URL', 'https://www.bitstamp.net/api/v2/ohlc/ethusd/')
START = 1503014400   # 2017-08-18


def fetch(home, max_req=400):
    p = f'{home}/data/eth/ethusd_5m.csv'; os.makedirs(os.path.dirname(p), exist_ok=True)
    last = START
    if os.path.exists(p):
        with open(p, 'rb') as f:
            f.seek(0, 2); n = f.tell(); f.seek(max(0, n - 300)); t = f.read().decode().strip().splitlines()
        try: last = int(t[-1].split(',')[0]) + 300
        except Exception: pass
    now = int(time.time()) - 600; got = 0
    for _ in range(max_req):
        if last >= now: break
        u = f'{URL}?step=300&limit=1000&start={last}&exclude_current_candle=true'
        j = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'btc-paper-bot'}), timeout=30).read())
        rows = (j.get('data') or {}).get('ohlc') or []
        if not rows: last += 300 * 1000; continue
        new = not os.path.exists(p)
        with open(p, 'a', encoding='utf-8') as f:
            if new: f.write('t,open,high,low,close,volume\n')
            for r in rows:
                t = int(r['timestamp'])
                if t >= last: f.write(f"{t},{r['open']},{r['high']},{r['low']},{r['close']},{r['volume']}\n")
        got += len(rows); last = int(rows[-1]['timestamp']) + 300; time.sleep(.25)
    return got, last >= now


def run(home, test_from='2022-01-01'):
    p = f'{home}/data/eth/ethusd_5m.csv'
    if not os.path.exists(p): return dict(status='ממתין להורדה')
    s_ = importlib.util.spec_from_file_location('v7e', f'{home}/frozen/reverse_bot_v7.py'); W7 = importlib.util.module_from_spec(s_); s_.loader.exec_module(W7); Z = W7.Z; M = W7.V.M; W4 = W7.W
    x = pd.read_csv(p).drop_duplicates('t').sort_values('t'); x.index = pd.to_datetime(x.t, unit='s', utc=True) + pd.Timedelta(minutes=5); b5 = x[['open', 'high', 'low', 'close', 'volume']].astype(float)
    full = pd.date_range(b5.index[0], b5.index[-1], freq='5min'); b5 = b5.reindex(full); c = b5.close.ffill(); b5['close'] = c
    for k in ('open', 'high', 'low'): b5[k] = b5[k].fillna(c)
    b5['volume'] = b5.volume.fillna(0.)
    m = b5.copy(); m.index = m.index - pd.Timedelta(minutes=5)
    d = M.bars(m, '1D'); d.index = d.index - pd.Timedelta(days=1); idx = d.index; dt_ = idx + pd.Timedelta(days=1); bb = M.bars(m, '5min')
    day = np.clip(np.searchsorted(idx.values, (bb.index - pd.Timedelta(seconds=1)).floor('D').values), 0, len(idx) - 1); Vd = pd.Series(d.volume.values, index=dt_).reindex(bb.index, method='ffill').fillna(0).values
    E0 = ((M.trend_basket(d.close) * 4).round() / 4).reindex(idx)
    I = dict(idx=idx, dt=dt_, b5=bb, E0=E0, Vd=Vd, newday=np.r_[True, day[1:] != day[:-1]], quarter=np.zeros(len(bb), bool), day=day, P={}, size=None)
    F = W4.forecast(bb, '1d'); P = Z.Prep(I, F); T = Z.replay(P, {**Z.CONFIG, **W7.EXCHANGES['binance']}); rf = pd.Series([0.], index=[pd.Timestamp('2010-01-01', tz='UTC')])
    def sim(I_, start, **kw):
        return W7.simulate(I_, start=start, F=F, trips=T, rf=rf, funding=pd.Series(dtype=float), exchange='binance', P=Z.Prep(I_, F), **kw)
    out = dict(data=dict(first=str(bb.index[0])[:10], last=str(bb.index[-1])[:16], bars=int(len(bb))), rules=f'כללים קבועים מראש. בדיקה מ-{test_from[:4]}.')
    Iz = dict(I, E0=pd.Series(0., index=idx)); r = sim(Iz, '2018-01-01', short=0.); rt = r['RT'].copy(); rt['t'] = bb.index[rt.t.values] if len(rt) else rt.t
    x_ = rt[rt.t >= pd.Timestamp(test_from, tz='UTC')].ret if len(rt) else pd.Series(dtype=float); t = float(x_.mean() / x_.std() * np.sqrt(len(x_))) if len(x_) > 2 and x_.std() > 0 else float('nan')
    if bb.index[-1] < pd.Timestamp(test_from, tz='UTC') + pd.Timedelta(days=180): return dict(out, status=f'מעט מדי נתונים מ-{test_from[:4]}')
    q = sim(Iz, test_from, short=0.)['eq']
    out['bid'] = dict(trips=int(len(x_)), mean_pct=None if not len(x_) else round(float(x_.mean()) * 100, 2), win_pct=None if not len(x_) else round(float((x_ > 0).mean()) * 100, 1), t=None if t != t else round(t, 2), end_value=round(float(q.iloc[-1]), 2))
    out['bid']['verdict'] = 'עבר' if len(x_) > 2 and x_.mean() > 0 and t >= 2 and q.iloc[-1] > 1000 else 'לא עבר'
    res = {}
    for nm, kw in (('core', dict(short=0., share=0.)), ('core+short', dict(share=0.)), ('core+bid', dict(short=0.)), ('V7 rules', {})):
        q = sim(I, test_from, **kw)['eq']; res[nm] = dict(final=round(float(q.iloc[-1]), 2), dd=round(float((q / q.cummax() - 1).min() * 100), 1))
    h0 = d.close[d.index >= pd.Timestamp(test_from, tz='UTC')]; res['hold'] = dict(final=round(float(1000 * h0.iloc[-1] / h0.iloc[0]), 2), dd=round(float((h0 / h0.cummax() - 1).min() * 100), 1))
    out['accounts'] = res; out['short_verdict'] = 'עבר' if res['core+short']['final'] > res['core']['final'] and res['core+short']['dd'] >= res['core']['dd'] - 5 else 'לא עבר'
    out['status'] = 'נבדק'; out['t'] = time.strftime('%Y-%m-%d %H:%M')
    return out


if __name__ == '__main__':
    import sys
    home = sys.argv[1]; st = f'{home}/state/eth.json'
    try:
        try: f = fetch(home, max_req=int(sys.argv[2]) if len(sys.argv) > 2 else 1200)
        except Exception as e: f = f'הורדה נעצרה ({type(e).__name__}), ממשיך בשבוע הבא מאותה נקודה'
        o = run(home); o['download'] = f
    except Exception as e:
        o = dict(status='שגיאה', detail=type(e).__name__, t=time.strftime('%Y-%m-%d %H:%M'))
    tmp = st + '.tmp'; json.dump(o, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, default=str); os.replace(tmp, st); print('eth', o.get('status'))
