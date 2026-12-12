#!/usr/bin/env python3
"""9.9.24: where the full history comes from. The ONLY new module that opens a socket (tests/test_v9924b_store.py holds that).
Public market data only: no key, no account, nothing about the user or the bot is sent (a generic client name).

  fetch_bitstamp   every one-minute BTC/USD candle Bitstamp serves (from 2011-08-18), by its public REST history, 1,000 minutes a
                   page. A page is a fixed window of minutes (start = a multiple of 1,000 minutes), so pages are fetched by a few
                   threads at once and written in order; the place reached is kept in the store, so a run that is cut goes on from there.
                   Bitstamp gives a minute with no trade as a flat candle with volume 0: it is stored as it is, flag 1.
  repair           the minutes missing inside what the store holds, asked for again; what comes back is stored with flag 2.
  fetch_binance    Binance BTCUSDT one-minute candles (monthly files from data.binance.vision, each checked against its published
                   SHA-256), kept BESIDE as 'binance': another market in another currency, for comparing, never mixed in.
  fetch_cex        CEX.IO's own best-bid and best-ask minute candles for BTC-USD (the market the bot trades in), kept beside as
                   'cex_bid' and 'cex_ask', as far back as CEX.IO serves them.
The bot on the user's computer does not need this module to keep its store up to date: the engine feeds the store the minutes it
already has. This is for the first full download, for a store built on a machine with no files, and for repairing holes.

  python app/histfetch.py bitstamp | repair | binance | cex   [--home DIR] [--start YYYY-MM-DD]"""
import hashlib, io, json, os, sys, time, urllib.error, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

UA = 'ohlc-history/1.0'
BITSTAMP = 'https://www.bitstamp.net/api/v2/ohlc/btcusd/'
BITSTAMP_FIRST = 1313625600 // 60 // 1000        # the window that holds Bitstamp's first minute (2011-08-18)
BINANCE = 'https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-{y}-{m:02d}.zip'
BINANCE_DAILY = 'https://data.binance.vision/data/spot/daily/klines/BTCUSDT/1m/BTCUSDT-1m-{y}-{m:02d}-{d:02d}.zip'
CEX = 'https://trade.cex.io/api/spot/rest-public/get_candles'
PAGE = 1000


def _get(url, data=None, timeout=40, tries=6, headers=None):
    """bytes, or None for 404. Waits and tries again on a refused or broken connection and on 429 / 5xx."""
    err = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={'User-Agent': UA, **(headers or {})}, method='POST' if data is not None else 'GET')
            with urllib.request.urlopen(req, timeout=timeout) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            err = e
            if e.code not in (429, 500, 502, 503, 504, 520, 521, 522, 524): raise
        except Exception as e: err = e
        time.sleep(min(30, 1.5 * 2 ** i))
    raise err


def bitstamp_window(w):
    """window w = the minutes [w*1000, (w+1)*1000): arrays em, o, h, l, c, v (only the minutes of that window)"""
    b = _get(f'{BITSTAMP}?step=60&limit={PAGE}&start={w * PAGE * 60}&exclude_current_candle=true'); rows = (json.loads(b).get('data') or {}).get('ohlc') or []
    em = np.fromiter((int(r['timestamp']) // 60 for r in rows), np.int64, len(rows)); f = lambda k: np.fromiter((float(r[k]) for r in rows), np.float64, len(rows))
    o, h, l, c, v = f('open'), f('high'), f('low'), f('close'), f('volume'); m = (em >= w * PAGE) & (em < (w + 1) * PAGE) & (np.fromiter((int(r['timestamp']) % 60 == 0 for r in rows), bool, len(rows)))
    return em[m], o[m], h[m], l[m], c[m], v[m]


def fetch_bitstamp(S, start=None, end=None, workers=5, batch=40, log=None, max_windows=None, stop=None):
    """start/end: epoch seconds or 'YYYY-MM-DD' (default: where the last run stopped, else Bitstamp's first minute; until now).
    The minute still forming is never stored. Returns what was added."""
    log = log or (lambda *a: None); now_w = (int(time.time()) // 60 - 1) // PAGE
    s = _sec(start); e = _sec(end); w0 = BITSTAMP_FIRST if s is None else max(BITSTAMP_FIRST, s // 60 // PAGE); w1 = now_w if e is None else min(now_w, e // 60 // PAGE)
    if s is None:
        done = S.meta('fetch_bitstamp_to')
        if done is not None: w0 = max(w0, int(done))                         # the last window is asked for again: it was not full then
    tot = dict(source='bitstamp', windows=0, rows=0, added=0, replaced=0, skipped=0, from_window=w0, to_window=w1); t0 = time.time(); w = w0
    with ThreadPoolExecutor(max_workers=max(1, int(workers))) as ex:
        while w <= w1 and (max_windows is None or tot['windows'] < max_windows) and not (stop and stop()):
            ws = list(range(w, min(w + batch, w1 + 1))); parts = list(ex.map(bitstamp_window, ws)); cat = [np.concatenate([p[i] for p in parts]) for i in range(6)]
            r = S.ingest(*cat, 'bitstamp') if len(cat[0]) else dict(rows=0, added=0, replaced=0, skipped=0)
            for k in ('rows', 'added', 'replaced', 'skipped'): tot[k] += r[k]
            tot['windows'] += len(ws); w = ws[-1] + 1
            if s is None:                                                   # only the default walk moves the place a later run goes on from
                with _lock(S): S._set(S.con(), 'fetch_bitstamp_to', ws[-1]); S.con().commit()
            if tot['windows'] % (batch * 5) == 0 or w > w1:
                log(f'bitstamp: חלון {w - w0:,} מתוך {w1 - w0 + 1:,}, {tot["added"]:,} דקות חדשות, {time.time() - t0:.0f} שניות')
    tot['secs'] = round(time.time() - t0, 1); return tot


def repair(S, max_windows=400, log=None):
    """asks Bitstamp again for every window that holds a missing minute; a minute that comes back is stored with flag 2"""
    log = log or (lambda *a: None); gaps = missing(S); ws = sorted({w for a, b in gaps for w in range(a // PAGE, (b - 1) // PAGE + 1)})[:max_windows]; added = 0
    miss = np.concatenate([np.arange(a, b, dtype=np.int64) for a, b in gaps]) if gaps else np.empty(0, np.int64)
    for w in ws:
        em, o, h, l, c, v = bitstamp_window(w); m = np.isin(em, miss)
        if m.any(): added += S.ingest(em[m], o[m], h[m], l[m], c[m], v[m], 'bitstamp_repair', flag=2)['added']
    log(f'תיקון חורים: {len(gaps):,} חורים, {len(ws):,} חלונות נשאלו, {added:,} דקות נוספו'); return dict(gaps=len(gaps), missing=int(len(miss)), windows=len(ws), added=added)


def missing(S, cap=5000):
    """[(first missing minute, the minute after the last missing one)] inside the stored span, the oldest first"""
    out = []; prev = None
    for d, n, sha, z in S.con().execute('SELECT day, n, sha, z FROM m1day ORDER BY day'):
        import histstore as HS
        em = HS._unpack(z, n)[0].astype(np.int64) + int(d) * 1440
        if prev is not None and em[0] != prev + 1: out.append((prev + 1, int(em[0])))
        j = np.flatnonzero(np.diff(em) != 1)
        for i in j.tolist(): out.append((int(em[i]) + 1, int(em[i + 1])))
        prev = int(em[-1])
        if len(out) >= cap: break
    return out


def _lock(S):
    import histstore as HS
    return HS._WLOCK


def _sec(x):
    if x is None: return None
    if isinstance(x, (int, float)): return int(x)
    x = str(x).strip()
    if x.isdigit(): return int(x)
    return int(np.datetime64(x[:10], 's').astype(np.int64))


# ---------------------------------------------------------------- Binance (kept beside)
def parse_klines(b):
    """a Binance kline zip -> em, o, h, l, c, v. The open time is milliseconds, or microseconds in the spot files since 2025."""
    z = zipfile.ZipFile(io.BytesIO(b)); raw = z.read(z.namelist()[0]).decode('ascii', 'replace').splitlines(); rows = [x.split(',') for x in raw if x and x[0].isdigit()]
    t = np.fromiter((int(r[0]) for r in rows), np.int64, len(rows)); t = np.where(t > 10 ** 14, t // 10 ** 6, np.where(t > 10 ** 11, t // 1000, t))
    f = lambda i: np.fromiter((float(r[i]) for r in rows), np.float64, len(rows)); return t // 60, f(1), f(2), f(3), f(4), f(5)


def _binance_file(url):
    b = _get(url)
    if b is None: return None
    ck = _get(url + '.CHECKSUM')
    if ck is not None and ck.split()[0].decode('ascii', 'replace').lower() != hashlib.sha256(b).hexdigest(): raise ValueError(f'checksum mismatch: {url.rsplit("/", 1)[-1]}')
    return parse_klines(b), ck is not None


def fetch_binance(S, start='2017-08', log=None, workers=3):
    """every monthly file from `start` (where the last run stopped, when there was one) to the last whole month"""
    log = log or (lambda *a: None); done = S.meta('fetch_binance_to'); y, m = (int(x) for x in str(done or start)[:7].split('-')); now = time.gmtime(); months = []
    while (y, m) < (now.tm_year, now.tm_mon): months.append((y, m)); y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    tot = dict(source='binance', files=0, rows=0, missing=[], unchecked=0); t0 = time.time()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for (yy, mm), res in zip(months, ex.map(lambda ym: _binance_file(BINANCE.format(y=ym[0], m=ym[1])), months)):
            if res is None: tot['missing'].append(f'{yy}-{mm:02d}'); continue
            (em, o, h, l, c, v), checked = res; r = S.ingest_alt('binance', em, o, h, l, c, v); tot['files'] += 1; tot['rows'] += r['rows']; tot['unchecked'] += 0 if checked else 1
            nx = (yy + 1, 1) if mm == 12 else (yy, mm + 1)
            with _lock(S): S._set(S.con(), 'fetch_binance_to', f'{nx[0]}-{nx[1]:02d}'); S.con().commit()
            if tot['files'] % 12 == 0: log(f'binance: {yy}-{mm:02d}, {tot["rows"]:,} דקות, {time.time() - t0:.0f} שניות')
    tot['secs'] = round(time.time() - t0, 1); return tot


# ---------------------------------------------------------------- CEX.IO best bid and best ask (kept beside)
def cex_candles(data_type, from_ms, limit=1000, pair='BTC-USD'):
    b = _get(CEX, data=json.dumps({'pair': pair, 'resolution': '1m', 'dataType': data_type, 'fromISO': int(from_ms), 'limit': int(limit)}).encode(), headers={'Content-Type': 'application/json'})
    d = json.loads(b) if b else {}; d = d.get('data', d) if isinstance(d, dict) else d
    if isinstance(d, dict): d = d.get('candles') or []
    out = []
    for x in d or []:
        try:
            if x.get('isClosed') is False: continue
            t = float(x['timestamp']); out.append((int(t / 1000 if t > 1e11 else t) // 60, float(x['open']), float(x['high']), float(x['low']), float(x['close'])))
        except Exception: continue
    return out


def fetch_cex(S, days=400, log=None, max_pages=1500):
    """walks forward from `days` ago (or from where the last run stopped) for the bid and for the ask"""
    log = log or (lambda *a: None); tot = dict(source='cex', rows={}, first={}, pages=0); now_m = int(time.time()) // 60
    for dt, src in (('bestBid', 'cex_bid'), ('bestAsk', 'cex_ask')):
        at = S.meta(f'fetch_{src}_to'); em0 = int(at) if at is not None else now_m - int(days) * 1440; n = 0; first = None; pages = 0; empty = 0
        while em0 < now_m - 1 and pages < max_pages:
            rows = cex_candles(dt, em0 * 60000); pages += 1
            rows = [r for r in rows if r[0] >= em0 and r[1] > 0 and r[3] > 0]
            if not rows:
                empty += 1; em0 += PAGE                                         # nothing in this window: the history has not begun yet, or a hole
                if empty > 800: break
                continue
            a = np.array(rows, np.float64); S.ingest_alt(src, a[:, 0].astype(np.int64), a[:, 1], a[:, 2], a[:, 3], a[:, 4]); n += len(rows); first = first if first is not None else int(a[0, 0]); em0 = int(a[-1, 0]) + 1
            with _lock(S): S._set(S.con(), f'fetch_{src}_to', em0); S.con().commit()
            if pages % 50 == 0: log(f'cex {dt}: {n:,} דקות')
            time.sleep(.15)
        tot['rows'][src] = n; tot['first'][src] = first; tot['pages'] += pages
    return tot


def main(argv=None):
    import argparse, histstore as HS
    ap = argparse.ArgumentParser(description='download public one-minute history into the store'); ap.add_argument('cmd', choices=('bitstamp', 'repair', 'binance', 'cex'))
    ap.add_argument('--home', default=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); ap.add_argument('--start', default=None); ap.add_argument('--end', default=None); ap.add_argument('--days', type=int, default=400)
    ap.add_argument('--workers', type=int, default=5)
    a = ap.parse_args(argv); S = HS.Store(HS.path_of(os.path.abspath(a.home))); log = lambda *x: print(*x, flush=True)
    if a.cmd == 'bitstamp': r = fetch_bitstamp(S, start=a.start, end=a.end, workers=a.workers, log=log)
    elif a.cmd == 'repair': r = repair(S, log=log)
    elif a.cmd == 'binance': r = fetch_binance(S, start=a.start or '2017-08', log=log)
    else: r = fetch_cex(S, days=a.days, log=log)
    log(json.dumps(r, ensure_ascii=False)); return 0


if __name__ == '__main__':
    sys.exit(main())
