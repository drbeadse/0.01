#!/usr/bin/env python3
"""9.9.20: the history of several coins, for the paper tracks (multi.py). Public files only, no keys, no orders.
Hourly candles of the perpetual contracts and their funding payments, from data.binance.vision (monthly files, then daily files for the
running month). Resumable; a month that does not exist (the coin was not listed yet) is remembered and not asked again."""
import io, json, os, time, urllib.error, zipfile
import numpy as np, pandas as pd

UNIVERSE = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'XRPUSDT', 'DOGEUSDT', 'ADAUSDT', 'AVAXUSDT', 'LINKUSDT', 'LTCUSDT', 'DOTUSDT', 'BCHUSDT', 'TRXUSDT', 'ATOMUSDT', 'UNIUSDT']
START = '2020-01'


def _secs(t):
    t = pd.to_numeric(t).astype('int64').values
    return np.where(t > 10 ** 14, t // 10 ** 6, np.where(t > 10 ** 11, t // 1000, t))      # microseconds (spot files since 2025), milliseconds, seconds


def _csv(b):
    z = zipfile.ZipFile(io.BytesIO(b)); m = pd.read_csv(z.open(z.namelist()[0]), header=None, dtype=str)
    if len(m) and not str(m.iloc[0, 0]).strip().lstrip('-').isdigit(): m = m.iloc[1:]      # the futures files carry a header line, the spot files do not
    return m


def parse_klines(b):
    m = _csv(b)
    if not len(m): return pd.DataFrame(columns=['t', 'o', 'h', 'l', 'c', 'v'])
    d = pd.DataFrame({'t': _secs(m[0]), 'o': pd.to_numeric(m[1]).values, 'h': pd.to_numeric(m[2]).values, 'l': pd.to_numeric(m[3]).values, 'c': pd.to_numeric(m[4]).values, 'v': pd.to_numeric(m[5]).values})
    return d[(d.c > 0) & np.isfinite(d.c)]


def parse_funding(b):
    """calc_time, funding_interval_hours, last_funding_rate"""
    m = _csv(b)
    if not len(m): return pd.DataFrame(columns=['t', 'rate'])
    d = pd.DataFrame({'t': _secs(m[0]), 'rate': pd.to_numeric(m[m.columns[-1]]).values})
    d['t'] = (d.t + 1800) // 3600 * 3600                                                    # the payment is stamped a few milliseconds after the hour
    return d[np.isfinite(d.rate) & (d.rate.abs() < .05)]


class Coins:
    def __init__(self, home, fetch=None, fetch_json=None, base=None, fapi=None, log=None, universe=None, clock=None):
        self.dir = f'{home}/data/coins'; os.makedirs(self.dir, exist_ok=True); self.log = log or (lambda *a: None); self.clock = clock or time.time
        self.universe = list(universe or UNIVERSE); self.sp = f'{self.dir}/status.json'; self._panel = None
        if fetch is None or base is None:
            import collector as CL
            fetch = fetch or CL.get_bytes; fetch_json = fetch_json or CL.get; base = base or CL.U['vision']; fapi = fapi or CL.U['binance']
        self.fetch = fetch; self.fetch_json = fetch_json; self.base = base; self.fapi = fapi
        try: self.st = json.load(open(self.sp, encoding='utf-8'))
        except Exception: self.st = {}
        self.st.setdefault('done', {}); self.st.setdefault('miss', {}); self.st.setdefault('errors', {})

    def _save(self):
        json.dump(self.st, open(self.sp + '.tmp', 'w', encoding='utf-8')); os.replace(self.sp + '.tmp', self.sp)

    def _path(self, sym, kind): return f'{self.dir}/{sym}_{kind}.csv.gz'

    def _read(self, sym, kind):
        p = self._path(sym, kind)
        try: return pd.read_csv(p)
        except Exception: return pd.DataFrame(columns=['t', 'o', 'h', 'l', 'c', 'v'] if kind == '1h' else ['t', 'rate'])

    def _write(self, sym, kind, d):
        p = self._path(sym, kind); d = d.drop_duplicates('t', keep='last').sort_values('t'); d.to_csv(p + '.tmp', index=False, compression='gzip'); os.replace(p + '.tmp', p); self._panel = None

    def _get(self, url, key):
        """bytes, or None when the file does not exist (remembered) - any other failure is raised to the caller"""
        try: return self.fetch(url)
        except urllib.error.HTTPError as e:
            if e.code != 404: raise
            self.st['miss'][key] = int(self.clock()); return None

    def wanted(self, now=None):
        """the files still to fetch, oldest first: (sym, kind, period, url, key)"""
        now = pd.Timestamp(now or self.clock(), unit='s'); out = []
        months = [str(m) for m in pd.period_range(START, (now - pd.Timedelta(days=now.day + 1)).strftime('%Y-%m'), freq='M')]
        days = [f'{x:%Y-%m-%d}' for x in pd.date_range(now.floor('D').replace(day=1), now.floor('D') - pd.Timedelta(days=2))] if now.day > 2 else []
        for sym in self.universe:
            first = self.st.get('first', {}).get(sym)
            for kind, folder in (('1h', f'klines/{sym}/1h/{sym}-1h-'), ('fund', f'fundingRate/{sym}/{sym}-fundingRate-')):
                for mo in months:
                    k = f'{sym}/{kind}/{mo}'
                    if k in self.st['done']: continue
                    if k in self.st['miss'] and (mo < months[-1] or self.clock() - self.st['miss'][k] < 6 * 3600): continue      # an old month that is missing: before the listing. The last month: asked again, it is published a few days late
                    if first and mo < first: continue
                    out.append((sym, kind, mo, f'{self.base}/data/futures/um/monthly/{folder}{mo}.zip', k))
                if kind == '1h':
                    for dy in days:
                        k = f'{sym}/{kind}/{dy}'
                        if k in self.st['done'] or (k in self.st['miss'] and self.clock() - self.st['miss'][k] < 6 * 3600): continue
                        out.append((sym, kind, dy, f'{self.base}/data/futures/um/daily/{folder}{dy}.zip', k))
        return out

    def step(self, max_files=120, now=None):
        """fetch up to max_files files; one bad file never stops the others. Returns what was done and what is left."""
        W = self.wanted(now); got = 0; n = 0; buf = {}
        self._first_listing(W)
        for sym, kind, per, url, key in self.wanted(now)[:max_files]:
            n += 1
            try:
                b = self._get(url, key)
                if b is None: continue
                d = parse_klines(b) if kind == '1h' else parse_funding(b)
                buf.setdefault((sym, kind), []).append(d); self.st['done'][key] = len(d); got += 1; self.st['errors'].pop(sym, None)
            except Exception as e:
                self.st['errors'][sym] = f'{type(e).__name__}: {str(e)[:120]}'; self.log('coins', sym, kind, per, self.st['errors'][sym])
        for (sym, kind), L in buf.items(): self._write(sym, kind, pd.concat([self._read(sym, kind)] + L))
        fr = self._recent_funding(now) if not self.wanted(now) or n < max_files else 0
        self._save()
        return dict(asked=n, got=got, left=max(0, len(W) - n), recent_funding=fr)

    def _first_listing(self, W):
        """a coin listed after START: find its first month by halving, so a hundred missing months are not asked one by one"""
        self.st.setdefault('first', {})
        for sym in self.universe:
            if sym in self.st['first'] or any(k.startswith(f'{sym}/1h/') for k in self.st['done']): continue
            ms = [w for w in W if w[0] == sym and w[1] == '1h' and len(w[2]) == 7]
            if not ms: continue
            try:
                if self._get(ms[0][3], ms[0][4]) is not None: self.st['first'][sym] = ms[0][2]; self.st['miss'].pop(ms[0][4], None); continue
                lo, hi = 0, len(ms) - 1                                       # ms[lo] is missing; find the first that exists
                if self._get(ms[hi][3], ms[hi][4]) is None: continue           # not listed at all (yet)
                while hi - lo > 1:
                    mid = (lo + hi) // 2
                    if self._get(ms[mid][3], ms[mid][4]) is None: lo = mid
                    else: hi = mid
                self.st['first'][sym] = ms[hi][2]
                for w in ms[:hi]: self.st['miss'][w[4]] = int(self.clock())
            except Exception as e: self.st['errors'][sym] = f'{type(e).__name__}: {str(e)[:120]}'

    def _recent_funding(self, now=None):
        """the funding of the running month is not in the monthly files; asked from the public API. Fails softly."""
        if not self.fetch_json: return 0
        n = 0
        for sym in self.universe:
            try:
                d = self._read(sym, 'fund')
                if not len(d): continue
                if (now or self.clock()) - float(d.t.max()) < 9 * 3600: continue
                j = self.fetch_json(f'{self.fapi}/fapi/v1/fundingRate?symbol={sym}&startTime={int(d.t.max()) * 1000 + 1}&limit=1000')
                r = pd.DataFrame({'t': [(int(x['fundingTime']) // 1000 + 1800) // 3600 * 3600 for x in j], 'rate': [float(x['fundingRate']) for x in j]})
                if len(r): self._write(sym, 'fund', pd.concat([d, r])); n += len(r)
            except Exception as e: self.st['errors'][sym + ':fund'] = f'{type(e).__name__}: {str(e)[:120]}'
        return n

    def panel(self):
        """(closes, funding): two hourly tables, one column a coin. Funding is the rate paid at that hour, 0 at the other hours."""
        sig = tuple(sorted((f, os.path.getmtime(f'{self.dir}/{f}')) for f in os.listdir(self.dir) if f.endswith('.csv.gz')))
        if self._panel and self._panel[0] == sig: return self._panel[1], self._panel[2]
        C = {}; F = {}
        for sym in self.universe:
            k = self._read(sym, '1h')
            if len(k) < 24 * 30: continue
            k = k.drop_duplicates('t', keep='last'); C[sym] = pd.Series(k.c.values, index=pd.to_datetime(k.t.values, unit='s'))
            f = self._read(sym, 'fund').drop_duplicates('t', keep='last'); F[sym] = pd.Series(f.rate.values, index=pd.to_datetime(f.t.values, unit='s')) if len(f) else pd.Series(dtype=float)
        if not C: return pd.DataFrame(), pd.DataFrame()
        C = pd.DataFrame(C).sort_index(); idx = pd.date_range(C.index[0], C.index[-1], freq='h'); C = C.reindex(idx).ffill(limit=6)
        F = pd.DataFrame(F).reindex(idx).fillna(0.).reindex(columns=C.columns).fillna(0.)
        self._panel = (sig, C, F); return C, F

    def view(self, now=None):
        rows = []
        for sym in self.universe:
            n = sum(1 for k in self.st['done'] if k.startswith(f'{sym}/1h/')); f = sum(1 for k in self.st['done'] if k.startswith(f'{sym}/fund/'))
            rows.append(dict(sym=sym, candle_files=n, funding_files=f, first=self.st.get('first', {}).get(sym), error=self.st['errors'].get(sym) or self.st['errors'].get(sym + ':fund')))
        return dict(coins=rows, left=len(self.wanted(now)), source='data.binance.vision: חוזים רציפים, נרות שעה ודמי מימון')
