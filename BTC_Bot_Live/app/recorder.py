#!/usr/bin/env python3
"""7.6 recorder: second-by-second trades and order-book measures from three exchanges, plus forced liquidations, kept on disk.

Why: history below one minute, CEX.IO's own order book and liquidations are not available for free afterwards, so every day not recorded
is lost for the research of rounds 14 and 15 (sub-minute moves, book imbalance, who leads whom, liquidation bursts).

Streams (each fails on its own and reconnects; a blocked source is marked and the bot goes on without it):
  bitstamp  trades and the top-100 book, fed by the engine's existing WebSocket (no extra connection)
  binance   BTCUSDT aggregated trades + top-20 book every second   wss://stream.binance.com:9443 (fallback data-stream.binance.vision)
  cex       CEX.IO BTC-USD book every 15 s and trades every 30 s, public REST, inside its own 100-points-per-minute budget
  liq       Binance USD-M futures forced liquidations, BTCUSDT          wss://fstream.binance.com/ws/btcusdt@forceOrder

Files (gzip, one file per day and kind, appended every 30 s), under data/record/<stream>/:
  YYYY-MM-DD_trades1s.csv.gz  t (exchange second), o, h, l, c, v (BTC), buy (BTC taken by buyers), sell, n, lag_ms (receive minus exchange time)
  YYYY-MM-DD_book10s.csv.gz   t, bid, ask, spread_bp, bid_d10, ask_d10, bid_d50, ask_d50, bid_d100, ask_d100 (BTC within 0.1/0.5/1%), imb50, b1..b5, bq1..bq5, a1..a5, aq1..aq5
  YYYY-MM-DD_liq.csv.gz       t_ms, side (SELL = a long was closed), price, qty, usd
Every row has the exchange time; the receive delay is kept so that no test can use a value before it was known.
Retention: when data/record is above the budget (config record_budget_gb, default 20), whole oldest days are deleted.
No keys are used and nothing here can place an order."""
import asyncio, gzip, json, os, shutil, threading, time, traceback
from collections import deque


# V0.11 S2D (X5, enforce.collect; the engine sets it): a day is reduced to its permanent rows before the budget deletes it; floor_gb: free disk below which the oldest days go
AGG = dict(first=False, floor_gb=0.)


def _aio_safe():
    """V0.11 stage 1 (FB-4): engine_safety.view_tmp_safe through atomicio (on when atomicio cannot be read)"""
    try:
        import atomicio as AIO; return AIO.safe_on()
    except Exception: return True


def _aio_stat(p):
    try: return os.path.getsize(p)
    except OSError: return None

STREAMS = ('bitstamp', 'binance', 'cex', 'liq')
BIN_WS = os.environ.get('BOT_BIN_WS', 'wss://stream.binance.com:9443/stream?streams=btcusdt@aggTrade/btcusdt@depth20')
BIN_WS2 = os.environ.get('BOT_BIN_WS2', 'wss://data-stream.binance.vision/stream?streams=btcusdt@aggTrade/btcusdt@depth20')
LIQ_WS = os.environ.get('BOT_LIQ_WS', 'wss://fstream.binance.com/ws/btcusdt@forceOrder')
TR_COLS = 't,o,h,l,c,v,buy,sell,n,lag_ms'
BK_COLS = 't,bid,ask,spread_bp,bid_d10,ask_d10,bid_d50,ask_d50,bid_d100,ask_d100,imb50,' + ','.join([f'b{i}' for i in range(1, 6)] + [f'bq{i}' for i in range(1, 6)] + [f'a{i}' for i in range(1, 6)] + [f'aq{i}' for i in range(1, 6)])
LQ_COLS = 't_ms,side,price,qty,usd'
HE = {'bitstamp': 'Bitstamp', 'binance': 'Binance', 'cex': 'CEX.IO', 'liq': 'חיסולים (Binance חוזים)'}


def book_metrics(bids, asks):
    """Top-of-book measures from level lists [[price, qty], ...] (strings or numbers). None if a side is empty."""
    try:
        b = sorted(((float(p), float(q)) for p, q, *_ in bids), key=lambda x: -x[0]); a = sorted(((float(p), float(q)) for p, q, *_ in asks), key=lambda x: x[0])
    except Exception: return None
    b = [x for x in b if x[0] > 0 and x[1] > 0]; a = [x for x in a if x[0] > 0 and x[1] > 0]
    if not b or not a: return None
    bb, ba = b[0][0], a[0][0]; mid = (bb + ba) / 2
    if ba <= bb or mid <= 0: return None
    dep = lambda side, lim, up: sum(q for p, q in side if (p <= mid * (1 + lim) if up else p >= mid * (1 - lim)))
    o = dict(bid=bb, ask=ba, spread_bp=(ba - bb) / mid * 1e4)
    for k, lim in (('10', .001), ('50', .005), ('100', .01)): o['bid_d' + k] = dep(b, lim, False); o['ask_d' + k] = dep(a, lim, True)
    s = o['bid_d50'] + o['ask_d50']; o['imb50'] = (o['bid_d50'] - o['ask_d50']) / s if s > 0 else 0.
    for i in range(5):
        o[f'b{i+1}'], o[f'bq{i+1}'] = (b[i] if i < len(b) else ('', ''))
        o[f'a{i+1}'], o[f'aq{i+1}'] = (a[i] if i < len(a) else ('', ''))
    return o


def _fmt(x):
    if x == '' or x is None: return ''
    if isinstance(x, float): return f'{x:.8g}' if abs(x) < 1e6 else f'{x:.2f}'
    return str(x)


class Stream:
    """Health of one stream: last message, messages in the last minutes, reconnects, errors, seconds without data."""
    def __init__(self, name):
        self.name = name; self.last = None; self.n = 0; self.mins = deque(maxlen=60); self.cur_min = None; self.reconnects = 0; self.err = None; self.state = 'ממתין'
        self.gap_s = 0.; self.gaps = 0; self.lag = deque(maxlen=600); self.enabled = True

    def hit(self, now, lag_ms=None):
        m = int(now // 60)
        if self.cur_min != m: self.mins.append([m, 0]); self.cur_min = m
        self.mins[-1][1] += 1
        if self.last is not None and now - self.last > 60: self.gaps += 1; self.gap_s += now - self.last
        self.last = now; self.n += 1; self.state = 'מחובר'
        if lag_ms is not None: self.lag.append(lag_ms)

    def view(self, now):
        per = [c for m, c in self.mins if m < int(now // 60)][-10:]
        lag = sorted(self.lag)
        return dict(name=self.name, label=HE.get(self.name, self.name), enabled=self.enabled, state=self.state if self.enabled else 'כבוי', last_age_s=None if self.last is None else round(now - self.last, 1),
                    msgs_per_min=round(sum(per) / len(per), 1) if per else None, total=self.n, reconnects=self.reconnects, gaps=self.gaps, gap_minutes=round(self.gap_s / 60, 1),
                    lag_ms_median=None if not lag else round(lag[len(lag) // 2]), error=self.err,
                    # 8.0: a stream that has been connected an hour with no message at all: either nothing happened or the subscription is wrong
                    silent_note=('מחובר יותר משעה בלי אף הודעה: אולי אין חיסולים, ואולי הרישום לזרם לא עובד' if self.enabled and self.state == 'מחובר' and getattr(self, 'connected_at', None)
                                 and now - max(self.last or 0, self.connected_at) > 3600 else None))


class Recorder:
    def __init__(self, home, cfg=None, log=None, clock=time.time, cex_public=None, start_threads=True):
        self.home = home; self.cfg = dict(record=True, record_budget_gb=20., record_binance=True, record_cex=True, record_liq=True, cex_book_sec=15, cex_trades_sec=30, book_every_s=10)
        self.cfg.update({k: v for k, v in (cfg or {}).items() if k in self.cfg})
        self.log = log or (lambda *a: None); self.clock = clock; self.dir = f'{home}/data/record'; self.lock = threading.Lock()
        for s in STREAMS: os.makedirs(f'{self.dir}/{s}', exist_ok=True)
        self.st = {s: Stream(s) for s in STREAMS}
        self.st['binance'].enabled = bool(self.cfg['record_binance']); self.st['cex'].enabled = bool(self.cfg['record_cex']); self.st['liq'].enabled = bool(self.cfg['record_liq'])
        self.sec = {}; self.buf = {s: {'trades1s': [], 'book10s': [], 'liq': []} for s in STREAMS}; self.last_book = {}; self.book_now = {}
        self.written = {s: 0 for s in STREAMS}; self.deleted_days = []; self.cex = cex_public; self.cex_last_trade = None; self.stop = False
        self.size_cache = (0., 0.); self.bin_last_a = 0; self.liq_seen = deque(maxlen=500); self.t0 = self.clock(); self.size0 = None
        self.recent = {s: deque(maxlen=6 * 3600) for s in STREAMS}; self.recent_book = {s: deque(maxlen=6 * 360) for s in STREAMS}   # 7.7: the last 6 hours in memory
        if start_threads and self.cfg['record']:
            threading.Thread(target=self._flush_loop, name='rec-flush', daemon=True).start()
            if self.st['binance'].enabled: threading.Thread(target=lambda: asyncio.run(self._ws_binance()), name='rec-binance', daemon=True).start()
            if self.st['liq'].enabled: threading.Thread(target=lambda: asyncio.run(self._ws_liq()), name='rec-liq', daemon=True).start()
            if self.st['cex'].enabled and self.cex is not None: threading.Thread(target=self._cex_loop, name='rec-cex', daemon=True).start()

    # ---------- inputs
    def on_trade(self, ex, ts, price, amount, side, now=None):
        """ts = exchange time in seconds (float). side +1 = buyer took the offer, -1 = seller hit the bid, 0 unknown."""
        if not self.cfg['record']: return
        now = self.clock() if now is None else now; sec = int(ts); lag = (now - ts) * 1000.
        with self.lock:
            self.st[ex].hit(now, lag)
            c = self.sec.get(ex)
            if c is None or c['t'] != sec:
                if c is not None and sec > c['t']: self._close_sec(ex, c)
                if c is not None and sec < c['t']: return                                  # late trade for an older second: dropped (rare)
                c = dict(t=sec, o=price, h=price, l=price, c=price, v=0., buy=0., sell=0., n=0, lag=[]); self.sec[ex] = c
            c['h'] = max(c['h'], price); c['l'] = min(c['l'], price); c['c'] = price; c['v'] += amount; c['n'] += 1; c['lag'].append(lag)
            if side > 0: c['buy'] += amount
            elif side < 0: c['sell'] += amount

    def _close_sec(self, ex, c):
        lag = sorted(c['lag']); self.buf[ex]['trades1s'].append([c['t'], c['o'], c['h'], c['l'], c['c'], c['v'], c['buy'], c['sell'], c['n'], round(lag[len(lag) // 2]) if lag else ''])
        self.recent[ex].append((c['t'], c['c'], c['v'], c['buy'], c['sell'], c['n']))

    def on_book(self, ex, bids, asks, ts=None, now=None):
        if not self.cfg['record']: return
        now = self.clock() if now is None else now; ts = now if ts is None else ts
        with self.lock:
            self.st[ex].hit(now, (now - ts) * 1000. if ts != now else None)
            k = int(ts) // self.cfg['book_every_s']
            if self.last_book.get(ex) == k: return
            m = book_metrics(bids, asks)
            if m is None: return
            self.last_book[ex] = k; self.book_now[ex] = dict(m, t=int(ts))
            self.buf[ex]['book10s'].append([int(ts)] + [m[c] for c in BK_COLS.split(',')[1:]])
            self.recent_book[ex].append((int(ts), m['spread_bp'], m['imb50'], m['bid_d50'] + m['ask_d50']))

    def on_liq(self, t_ms, side, price, qty, now=None):
        if not self.cfg['record']: return
        now = self.clock() if now is None else now
        with self.lock: self.st['liq'].hit(now, now * 1000 - t_ms); self.buf['liq']['liq'].append([int(t_ms), side, price, qty, round(price * qty, 2)])

    # ---------- disk
    def flush(self, now=None, close_open=False):
        now = self.clock() if now is None else now
        with self.lock:
            for ex, c in list(self.sec.items()):
                if close_open or now - c['t'] >= 2: self._close_sec(ex, c); del self.sec[ex]
            bufs = {ex: {k: v for k, v in d.items() if v} for ex, d in self.buf.items()}
            self.buf = {s: {'trades1s': [], 'book10s': [], 'liq': []} for s in STREAMS}
        n = 0
        for ex, d in bufs.items():
            for kind, rows in d.items():
                hdr = {'trades1s': TR_COLS, 'book10s': BK_COLS, 'liq': LQ_COLS}[kind]; byday = {}
                for r in rows:
                    t = r[0] / 1000. if kind == 'liq' else r[0]
                    byday.setdefault(time.strftime('%Y-%m-%d', time.gmtime(t)), []).append(r)
                for day, rr in byday.items():
                    p = f'{self.dir}/{ex}/{day}_{kind}.csv.gz'; new = not os.path.exists(p)
                    with gzip.open(p, 'at', encoding='utf-8') as f:
                        if new: f.write(hdr + '\n')
                        f.write(''.join(','.join(_fmt(x) for x in r) + '\n' for r in rr))
                    n += len(rr); self.written[ex] += len(rr)
        return n

    def size_gb(self, now=None):
        now = self.clock() if now is None else now
        if now - self.size_cache[0] < 300: return self.size_cache[1]
        tot = 0
        for root, _, fs in os.walk(self.dir):
            for f in fs:
                try: tot += os.path.getsize(os.path.join(root, f))
                except OSError: pass
        self.size_cache = (now, tot / 1e9); return tot / 1e9

    def disk_low(self):
        """V0.11 S2D (X5): the disk itself is under its floor (AGG['floor_gb']): the oldest recordings go, also under the folder's own budget"""
        if not AGG['first'] or not AGG['floor_gb']: return False
        try: return shutil.disk_usage(self.dir).free / 1e9 < float(AGG['floor_gb'])
        except OSError: return False

    def kept_small(self, day, today):
        """V0.11 S2D (X5): the day's one-minute and daily rows exist (they are made now when they do not); False keeps the raw day"""
        import venueagg as VAG
        try:
            if not VAG.done(self.home, day): VAG.aggregate(self.home, today); VAG.daily(self.home, today)
            ok = VAG.done(self.home, day)
        except Exception: ok = False; self.log('recording: the small form failed, the day is kept', day, traceback.format_exc()[-200:])
        if not ok: self.agg_failed = day
        return ok

    def retention(self, now=None):
        """Delete whole oldest days (all streams of that day) until the folder is under the budget. Today is never deleted."""
        budget = float(self.cfg['record_budget_gb']); self.size_cache = (0., 0.); low = self.disk_low()
        if self.size_gb(now) <= budget and not low: return []
        days = sorted({f[:10] for s in STREAMS for f in os.listdir(f'{self.dir}/{s}') if f[:4].isdigit()}); today = time.strftime('%Y-%m-%d', time.gmtime(self.clock() if now is None else now)); out = []
        for d in days:
            if d >= today: break
            if self.size_gb(now) <= budget and d >= time.strftime('%Y-%m-%d', time.gmtime((self.clock() if now is None else now) - 7 * 86400)): break      # the disk floor alone never takes the last week
            if AGG['first'] and not self.kept_small(d, today): continue       # V0.11 S2D (X5): never deleted before its permanent one-minute and daily rows are written
            for s in STREAMS:
                for f in os.listdir(f'{self.dir}/{s}'):
                    if f.startswith(d):
                        try: os.remove(f'{self.dir}/{s}/{f}')
                        except OSError: pass
            out.append(d); self.size_cache = (0., 0.)
            if self.size_gb(now) <= budget and not self.disk_low(): break
        if out: self.deleted_days = (self.deleted_days + out)[-30:]; self.log('recording: deleted old days for the storage budget', out)
        return out

    def _flush_loop(self):
        k = 0
        while not self.stop:
            time.sleep(30)
            try:
                self.flush(); k += 1
                if k % 20 == 0: self.retention()
            except Exception: self.log('recording flush', traceback.format_exc()[-300:])

    # ---------- network
    async def _ws_binance(self):
        import websockets
        backoff = 1; urls = [BIN_WS, BIN_WS2]; ui = 0; s = self.st['binance']
        while not self.stop:
            try:
                async with websockets.connect(urls[ui], ping_interval=20, ping_timeout=20, open_timeout=20, max_size=2 ** 22) as w:
                    s.state = 'מחובר'; s.err = None; backoff = 1; t_open = time.time(); s.connected_at = t_open
                    async for raw in w:
                        m = json.loads(raw); d = m.get('data') or m; st_ = m.get('stream', '')
                        if d.get('e') == 'aggTrade':
                            a_id = int(d.get('a') or 0)
                            if a_id and a_id <= self.bin_last_a: continue                    # the same aggregate trade again (after a reconnect)
                            self.bin_last_a = max(self.bin_last_a, a_id); self.on_trade('binance', d['T'] / 1000., float(d['p']), float(d['q']), -1 if d.get('m') else 1)
                        elif 'depth' in st_ or ('bids' in d and 'asks' in d): self.on_book('binance', d.get('bids') or [], d.get('asks') or [])
                        if time.time() - t_open > 23 * 3600: break                     # a connection is valid for 24 hours
            except asyncio.CancelledError: raise
            except Exception as e:
                s.err = type(e).__name__; s.state = 'מנותק'; s.reconnects += 1
                if s.reconnects % 3 == 0: ui = 1 - ui                                    # try the market-data-only endpoint too
                await asyncio.sleep(backoff); backoff = min(300, backoff * 2)

    async def _ws_liq(self):
        import websockets
        backoff = 1; s = self.st['liq']
        while not self.stop:
            try:
                async with websockets.connect(LIQ_WS, ping_interval=20, ping_timeout=20, open_timeout=20) as w:
                    s.state = 'מחובר'; s.err = None; backoff = 1; t_open = time.time(); s.connected_at = t_open
                    async for raw in w:
                        m = json.loads(raw); d = m.get('data') or m; o = d.get('o') or {}
                        if d.get('e') == 'forceOrder' and o:
                            k_ = (o.get('T'), o.get('S'), o.get('ap'), o.get('z') or o.get('q'))
                            if k_ in self.liq_seen: continue
                            self.liq_seen.append(k_); self.on_liq(int(o.get('T') or d.get('E')), o.get('S'), float(o.get('ap') or o.get('p')), float(o.get('z') or o.get('q')))
                        if time.time() - t_open > 23 * 3600: break
            except asyncio.CancelledError: raise
            except Exception as e:
                s.err = type(e).__name__; s.state = 'מנותק'; s.reconnects += 1; await asyncio.sleep(backoff); backoff = min(300, backoff * 2)

    def cex_once(self, now=None, book=True, trades=True):
        """One CEX.IO public poll: the book (get_order_book) and new trades since the last seen (get_trade_history)."""
        s = self.st['cex']; now = self.clock() if now is None else now
        if book:
            d = self.cex.pub('get_order_book', {'pair': 'BTC-USD'}) or {}
            ts = float(d.get('timestamp') or now * 1000) / 1000.; self.on_book('cex', d.get('bids') or [], d.get('asks') or [], ts=ts, now=now)
        if trades:
            p = {'pair': 'BTC-USD', 'pageSize': 1000}
            if self.cex_last_trade: p['fromDateISO'] = self.cex_last_trade[0]
            d = self.cex.pub('get_trade_history', p) or {}; tr = d.get('trades') or []; seen = self.cex_last_trade[1] if self.cex_last_trade else set(); new = []
            for x in tr:
                if x.get('tradeId') in seen: continue
                new.append(x)
            import calendar
            def tsec(iso):
                return calendar.timegm(time.strptime(iso[:19], '%Y-%m-%dT%H:%M:%S')) + (float('0' + iso[19:23]) if len(iso) > 20 and iso[19] == '.' else 0.)
            for x in sorted(new, key=lambda x: x.get('dateISO', '')):
                try: self.on_trade('cex', tsec(x['dateISO']), float(x['price']), float(x['amount']), 1 if str(x.get('side')).upper() == 'BUY' else -1, now=now)
                except Exception: continue
            if tr:
                last = max(x.get('dateISO', '') for x in tr); self.cex_last_trade = (last, {x.get('tradeId') for x in tr if x.get('dateISO', '') >= last[:19]})
            s.state = 'מחובר'; s.err = None
        return True

    def _cex_loop(self):
        s = self.st['cex']; nb = 0; nt = 0
        while not self.stop:
            now = time.time()
            try:
                if now >= nb or now >= nt:
                    self.cex_once(book=now >= nb, trades=now >= nt)
                    if now >= nb: nb = now + self.cfg['cex_book_sec']
                    if now >= nt: nt = now + self.cfg['cex_trades_sec']
            except Exception as e:
                s.err = str(e)[:120]; s.state = 'כשל'; nb = now + 60; nt = now + 60
            time.sleep(1)

    def window(self, ex, t0, t1):
        """7.7: what the last 6 hours in memory say about [t0, t1) on one exchange: volume, buyers' share, trades, price move,
        mean book imbalance and spread. None when the window is not in memory."""
        with self.lock: rows = [r for r in self.recent[ex] if t0 <= r[0] < t1]; bk = [b for b in self.recent_book[ex] if t0 <= b[0] < t1]
        if not rows and not bk: return None
        v = sum(r[2] for r in rows); b = sum(r[3] for r in rows); s_ = sum(r[4] for r in rows)
        return dict(seconds=len(rows), btc=round(v, 4), buy_share=round(b / (b + s_), 3) if b + s_ > 0 else None, trades=int(sum(r[5] for r in rows)),
                    move_pct=round((rows[-1][1] / rows[0][1] - 1) * 100, 3) if len(rows) > 1 else None, book_imb=round(sum(x[2] for x in bk) / len(bk), 3) if bk else None,
                    spread_bp=round(sum(x[1] for x in bk) / len(bk), 2) if bk else None)

    # ---------- view
    def clock_check(self):
        """Receive delay per stream (median ms). A large constant delay usually means this computer's clock is off."""
        return {k: v.view(self.clock())['lag_ms_median'] for k, v in self.st.items()}

    def days(self):
        out = {}
        for s in STREAMS:
            for f in os.listdir(f'{self.dir}/{s}'):
                if f[:4].isdigit():
                    if _aio_safe():        # V0.11 stage 1 (FB-4): the retention below deletes old days while the data page lists them
                        st_ = _aio_stat(f'{self.dir}/{s}/{f}')
                        if st_ is None: continue
                        d = f[:10]; out.setdefault(d, {}).setdefault(s, 0); out[d][s] += st_; continue
                    d = f[:10]; out.setdefault(d, {}).setdefault(s, 0); out[d][s] += os.path.getsize(f'{self.dir}/{s}/{f}')
        return [dict(day=d, mb={k: round(v / 1e6, 2) for k, v in x.items()}, total_mb=round(sum(x.values()) / 1e6, 2)) for d, x in sorted(out.items())[::-1][:60]]

    def view(self):
        now = self.clock(); dd = self.days(); full = [x for x in dd[1:8]]; sz = self.size_gb()
        if self.size0 is None: self.size0 = sz
        # full days when there are any; before that, the rate since this start (after 10 minutes), so the page does not show a tiny partial day
        per_day = round(sum(x['total_mb'] for x in full) / len(full), 1) if full else (round((sz - self.size0) * 1000 / (now - self.t0) * 86400, 1) if now - self.t0 > 600 else None)
        return dict(on=bool(self.cfg['record']), streams=[self.st[s].view(now) for s in STREAMS], rows_written=dict(self.written), budget_gb=self.cfg['record_budget_gb'],
                    size_gb=round(sz, 3), mb_per_day=per_day, mb_per_day_basis='ימים מלאים' if full else 'קצב מאז ההפעלה', days_kept=len(dd), days=dd[:14], deleted_days=self.deleted_days, folder='data/record',
                    book_now={k: {kk: (round(vv, 4) if isinstance(vv, float) else vv) for kk, vv in v.items() if kk in ('t', 'bid', 'ask', 'spread_bp', 'imb50', 'bid_d50', 'ask_d50')} for k, v in self.book_now.items()})
