#!/usr/bin/env python3
"""CEX.IO clients with no third-party dependencies.

Spot Trading API (trade.cex.io/api/spot): the documented REST API. Signing: HMAC-SHA256 over action + unix seconds + JSON body,
base64 output, headers X-AGGR-KEY / X-AGGR-TIMESTAMP / X-AGGR-SIGNATURE (as in the documentation and in the ccxt implementation).
The documentation text says the secret is base64-decoded first while its sample and ccxt use it as is; the client starts with the
ccxt way and, on a signature rejection, tries the other one once and keeps whichever the exchange accepts.
Orders can only be placed from a Spot Trading sub-account (accountId is mandatory).

Legacy margin (cex.io/api): EXPERIMENTAL. Endpoints open_positions / open_position / close_position from the legacy API.
It is only used when the user enables it, after a read-only check succeeds. Never tested against the live exchange from here.

Nothing in this module logs or returns the key or the secret."""
import base64, hashlib, hmac, json, os, threading, time, urllib.request, urllib.error

PUBLIC = os.environ.get('BOT_CEX_PUBLIC', 'https://trade.cex.io/api/spot/rest-public')
PRIVATE = os.environ.get('BOT_CEX_PRIVATE', 'https://trade.cex.io/api/spot/rest')
LEGACY = os.environ.get('BOT_CEX_LEGACY', 'https://cex.io/api')
MARGIN = os.environ.get('BOT_CEX_MARGIN', 'https://trade.cex.io/api/margin/rest')
MARGIN_PUBLIC = os.environ.get('BOT_CEX_MARGIN_PUBLIC', 'https://trade.cex.io/api/margin/rest-public')
STOP_TYPES = ('StopLimit', 'Stop Limit')
COST = {'get_my_current_fee': 5, 'get_my_volume': 5, 'get_my_account_status_v3': 5, 'get_my_wallet_balance': 5, 'get_my_orders': 5,
        'do_my_new_order': 1, 'do_cancel_my_order': 1, 'do_cancel_all_orders': 5, 'get_processing_info': 10}
# 9.9.3 (audit K10, K11, A3-F4): safety switches of the client, all on by default (False = the 9.9.2 behaviour)
SAFE = dict(resync_on_401=True,       # a 401 re-measures the clock offset (get_server_time) and tries once more; the error names the real cause
            restamp_retry=True,       # a resent request (after a 401 or a 429) carries a fresh body 'timestamp'
            ok_error_definite=True,   # an HTTP 200 answer {"ok": "error"} with a clear refusal text is a definite refusal (no order exists)
            budget_not_sent=True,     # the local rate budget running out before sending is 'not sent' (definite: nothing reached the exchange)
            page_orders=True)         # get_my_orders is read page by page (pageSize / pageNumber), up to max_pages
try:                                  # config.json "cex_safety" (next to app/) can turn a switch off; nothing else is read from it here
    _cf = json.load(open(os.path.join(os.environ.get('BOT_HOME') or os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'config.json'), encoding='utf-8')).get('cex_safety') or {}
    SAFE.update({k: bool(v) for k, v in _cf.items() if k in SAFE})
except Exception: pass
# words that make a refusal text uncertain: the exchange may still be processing the request
UNSURE_W = ('timeout', 'timed out', 'internal', 'try again', 'temporar', 'unavailable', 'unknown', 'processing', 'pending', 'later', 'busy', 'overload', 'gateway', 'server error')


class CexError(Exception):
    def __init__(self, msg, http=None, code=None, action=None, retry=False, refused=False, not_sent=False, cause=None):
        super().__init__(msg); self.http = http; self.code = code; self.action = action; self.retry = retry; self.expire_rejected = False
        self.refused = refused; self.not_sent = not_sent; self.cause = cause

    def definite(self):
        """The exchange answered and refused (4xx): no order was created. Timeouts and 5xx stay uncertain.
        9.9.3 (audit A3-F4): also definite: an HTTP 200 {"ok": "error"} with a clear refusal text (refused), and a request that was never
        sent because the local rate budget ran out (not_sent). 9.9.2 called both 'unknown', so they became 'lost' two minutes later."""
        return bool(self.not_sent or self.refused) or (self.http is not None and 400 <= self.http < 500)


def clear_refusal(err):
    """9.9.3: an error text from an answered request that says plainly that it was refused (not 'try later', 'timeout', 'processing'...)."""
    t = str(err or '').strip().lower()
    return bool(t) and t != 'rejected' and not any(w in t for w in UNSURE_W)


# 7.2: the live server rejects expireTime as a number (HTTP 422 "parameter expireTime should be in format YYYYMMDD-HH:mm:ss.SSS"),
# although the Spot documentation lists it as a UTC millisecond number. That text form is the FIX UTCTimestamp, which CEX.IO's
# own FIX documentation describes as UTC. The client sends the text form first and, if the exchange refuses it, the number once.
EXPIRE_MODES = ('fix', 'ms')


def fmt_expire(ms, mode='fix'):
    ms = int(ms)
    if mode == 'ms': return ms
    return time.strftime('%Y%m%d-%H:%M:%S', time.gmtime(ms // 1000)) + f'.{ms % 1000:03d}'


def parse_expire(v):
    """expireTime as the exchange returns it (number of ms, numeric string or the text form) -> unix seconds, or None."""
    if v in (None, '', 0): return None
    try:
        x = float(v); return x / 1000. if x > 1e11 else x
    except (TypeError, ValueError): pass
    try:
        import calendar; s = str(v); return calendar.timegm(time.strptime(s[:17], '%Y%m%d-%H:%M:%S')) + (int(s[18:21]) / 1000. if len(s) >= 21 else 0.)
    except Exception: return None


class Bucket:
    """Points per minute, shared by REST calls of one key. Blocks briefly instead of hitting HTTP 429."""
    def __init__(self, per_min):
        self.cap = float(per_min); self.tokens = float(per_min); self.t = time.time(); self.lock = threading.Lock(); self.used = []

    def take(self, n, wait=20.):
        end = time.time() + wait
        while True:
            with self.lock:
                now = time.time(); self.tokens = min(self.cap, self.tokens + (now - self.t) * self.cap / 60.); self.t = now
                if self.tokens >= n:
                    self.tokens -= n; self.used.append((now, n)); self.used = [x for x in self.used if now - x[0] < 60]; return True
            if time.time() > end: raise CexError('rate budget exhausted (the request was not sent)', retry=True, not_sent=bool(SAFE['budget_not_sent']))
            time.sleep(.25)

    def last_minute(self):
        now = time.time(); return sum(n for t, n in self.used if now - t < 60)

    def left(self):
        """V0.11 S2C second fix round: the points there are now, with what the clock has given back since the last call (nothing is taken)"""
        with self.lock: return min(self.cap, self.tokens + max(time.time() - self.t, 0.) * self.cap / 60.)


def _post(url, body, headers, timeout):
    req = urllib.request.Request(url, data=body.encode(), headers={**headers, 'User-Agent': 'btc-bot-live'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r: return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        try: txt = e.read().decode()
        except Exception: txt = ''
        return e.code, txt


# 7.6: one public budget per computer (the exchange counts public calls per IP: the recorder, the collector and every account share it),
# one private budget per API key (200 points a minute each; two accounts with two keys get two budgets)
PUB_BUCKET = Bucket(95); PRV_BUCKETS = {}; _BL = threading.Lock()


def prv_bucket_for(key):
    with _BL:
        if key not in PRV_BUCKETS: PRV_BUCKETS[key] = Bucket(200)
        return PRV_BUCKETS[key]


class CexSpot:
    def __init__(self, key='', secret='', public=PUBLIC, private=PRIVATE, timeout=15., post=None):
        self._key = key or ''; self._secret = secret or ''; self.public = public.rstrip('/'); self.private = private.rstrip('/'); self.timeout = timeout
        self._post = post or _post; self.pub_bucket = PUB_BUCKET; self.prv_bucket = prv_bucket_for(self._key) if self._key else Bucket(200); self.offset = 0.; self.secret_mode = 'raw'
        self.calls = 0; self.fails = 0; self.consecutive_fails = 0; self.last_ok = None; self.last_error = None; self.lock = threading.Lock(); self.cool_until = 0.; self.limited = 0
        self.expire_mode = 'fix'; self.stop_type = 'StopLimit'; self.candle_from_limit = False
        self.synced_at = 0.; self.resyncs = 0; self.page_size = 100; self.max_pages = 10; self.page_mode = None; self.page_truncated = False

    def _cool(self):
        w = self.cool_until - time.time()
        if w > 0: time.sleep(min(w, 15.))

    def _limited(self, n):
        # 7.1: on "too many requests" wait and slow down instead of failing at once (2, 5, 10 seconds)
        self.limited += 1; self.cool_until = max(self.cool_until, time.time() + (2, 5, 10)[min(n, 2)]); self._cool()

    # ---------- plumbing
    def has_keys(self): return bool(self._key and self._secret)

    def _sig(self, action, ts, body, mode):
        k = base64.b64decode(self._secret) if mode == 'b64' else self._secret.encode()
        return base64.b64encode(hmac.new(k, (action + ts + body).encode(), hashlib.sha256).digest()).decode()

    def _parse(self, action, code, txt):
        # 9.9.7: 429 (too many requests) is recognized before the body is read as JSON: CEX.IO answers it with a page that is not JSON,
        # and the call was reported as "not JSON (HTTP 429)", not retryable
        if code == 429: raise CexError(f'{action}: too many requests (HTTP 429)', http=429, action=action, retry=True)
        try: j = json.loads(txt) if txt else {}
        except Exception: raise CexError(f'{action}: not JSON (HTTP {code})', http=code, action=action, retry=code >= 500)
        if code >= 500: raise CexError(f'{action}: server error {code}', http=code, action=action, retry=True)
        if code == 401: raise CexError(f'{action}: unauthorized ({(j.get("error") if isinstance(j, dict) else "")})', http=401, action=action)
        if code >= 400: raise CexError(f'{action}: HTTP {code} {(j.get("error") if isinstance(j, dict) else txt[:120])}', http=code, action=action)
        if isinstance(j, dict) and j.get('ok') != 'ok':
            d_ = j.get('data'); err = j.get('error') or (d_.get('error') if isinstance(d_, dict) else None)
            raise CexError(f'{action}: {err or "rejected"}', http=code, action=action, refused=bool(SAFE['ok_error_definite'] and j.get('ok') == 'error' and clear_refusal(err)))
        return j.get('data') if isinstance(j, dict) else j

    def _done(self, ok, err=None):
        with self.lock:
            self.calls += 1
            if ok: self.consecutive_fails = 0; self.last_ok = time.time()
            else: self.fails += 1; self.consecutive_fails += 1; self.last_error = str(err)[:200]

    def pub(self, action, params=None, tries=2):
        body = json.dumps(params or {}, separators=(',', ':'))
        for n in range(tries):
            self._cool(); self.pub_bucket.take(1)
            try:
                code, txt = self._post(f'{self.public}/{action}', body, {'Content-Type': 'application/json'}, self.timeout); d = self._parse(action, code, txt); self._done(True); return d
            except CexError as e:
                if e.http == 429 and n < tries - 1: self._limited(n); continue
                self._done(False, e); raise
            except Exception as e:
                if n < tries - 1: time.sleep(1.); continue
                self._done(False, e); raise CexError(f'{action}: {type(e).__name__}', action=action, retry=True)

    def prv(self, action, params=None):
        if not self.has_keys(): raise CexError('no API key', action=action)
        params = dict(params or {}); body = json.dumps(params, separators=(',', ':'))
        for n in range(3):
            self._cool(); self.prv_bucket.take(COST.get(action, 1))
            if n and SAFE['restamp_retry'] and isinstance(params.get('timestamp'), int):      # 9.9.3: a resent body is not older than the waits
                params['timestamp'] = int((time.time() + self.offset) * 1000); body = json.dumps(params, separators=(',', ':'))
            try: return self._prv_once(action, body, params) if SAFE['resync_on_401'] else self._prv_once_992(action, body)
            except CexError as e:
                if e.http == 429 and n < 2: self._limited(n); continue     # 7.2: also for orders: 429 is refused before anything is created; same clientOrderId
                raise

    @staticmethod
    def cause_401(txt):
        """9.9.3 (audit K10): what a 401 answer says: 'timestamp' (the clock), 'signature', or 'unknown' (no text, or another one)."""
        t = str(txt or '').lower()
        if any(w in t for w in ('timestamp', 'time window', 'expired', 'nonce', 'clock', 'too old', 'in the future', 'time ')): return 'timestamp'
        if 'signature' in t or 'sign' in t: return 'signature'
        return 'unknown'

    def _prv_once(self, action, body, params=None):
        """9.9.3 (audit K10): a 401 that names the timestamp (or names nothing) re-measures the clock offset with get_server_time and
        tries once more (with a fresh body timestamp); a 401 about the signature tries the other secret encoding once; when that fails too
        and the clock was not measured in the last 30 s, the clock is measured and the request tried once more. At most three sends.
        9.9.2 only tried the other encoding, so a clock that drifted after the start gave 401 on every call until a restart, and the message
        showed the second answer ('Incorrect signature') instead of the real cause. 401 is a refusal before anything is done, so the same
        request (same clientOrderId) can be sent again."""
        mode = self.secret_mode; alt_tried = False; synced = False; first = None; last = None; off0 = self.offset; params = dict(params or {})
        for _ in range(3):
            ts = str(int(time.time() + self.offset))
            try: sig = self._sig(action, ts, body, mode)
            except Exception: sig = None
            if sig is None:                  # the secret is not base64: that encoding cannot be the one; measure the clock instead, once
                mode = self.secret_mode
                if not synced and time.time() - self.synced_at > 30:
                    synced = True; self._resync()
                    if isinstance(params.get('timestamp'), int) and SAFE['restamp_retry']: params['timestamp'] = int((time.time() + self.offset) * 1000); body = json.dumps(params, separators=(',', ':'))
                    continue
                break
            h = {'Content-Type': 'application/json', 'X-AGGR-KEY': self._key, 'X-AGGR-TIMESTAMP': ts, 'X-AGGR-SIGNATURE': sig}
            try:
                code, txt = self._post(f'{self.private}/{action}', body, h, self.timeout)
            except Exception as e:
                self._done(False, e); raise CexError(f'{action}: {type(e).__name__}', action=action, retry=True)
            if code == 401:
                try: j = json.loads(txt) if txt else {}
                except Exception: j = {}
                msg = (j.get('error') if isinstance(j, dict) else None) or (txt or '')[:120]; cause = self.cause_401(msg); last = (cause, msg)
                if first is None: first = (cause, msg)
                can_sync = not synced and time.time() - self.synced_at > 30
                if cause == 'timestamp' and can_sync or (cause == 'unknown' and can_sync and not alt_tried):
                    synced = True; self._resync()
                elif not alt_tried and cause != 'timestamp': alt_tried = True; mode = 'b64' if mode == 'raw' else 'raw'
                elif can_sync: synced = True; self._resync(); mode = self.secret_mode
                else: break
                if synced and isinstance(params.get('timestamp'), int) and SAFE['restamp_retry']:
                    params['timestamp'] = int((time.time() + self.offset) * 1000); body = json.dumps(params, separators=(',', ':'))
                continue
            try:
                d = self._parse(action, code, txt)
            except CexError as e:
                self._done(False, e); raise
            if mode != self.secret_mode: self.secret_mode = mode
            self._done(True); return d
        c0, m0 = first or ('unknown', ''); c1, m1 = last or (c0, m0)
        cause = 'timestamp' if 'timestamp' in (c0, c1) else ('signature' if 'signature' in (c0, c1) else 'unknown')
        clk = f'clock offset {off0:+.1f}s' + (f' -> {self.offset:+.1f}s after re-measuring' if synced else '')
        if cause == 'timestamp':
            text = f"{action}: unauthorized: the exchange refused the request time ('{m0}'; {clk}). Check the computer's clock"
        elif cause == 'signature':
            text = f"{action}: unauthorized: signature refused ('{m0}'" + (f"; then '{m1}'" if m1 != m0 else '') + f"; both secret encodings tried; {clk}). Check key, secret and permissions"
        else:
            text = f"{action}: unauthorized ('{m0}'; {clk}). Check key, secret, permissions and the computer's clock"
        self._done(False, text); raise CexError(text, http=401, action=action, cause=cause)

    def _resync(self):
        self.resyncs += 1
        try: self.sync_time()
        except Exception: self.synced_at = time.time()          # do not try again at once; the error says the clock was not measured

    def _prv_once_992(self, action, body):
        for attempt in (0, 1):
            ts = str(int(time.time() + self.offset)); mode = self.secret_mode
            if attempt == 1: mode = 'b64' if mode == 'raw' else 'raw'
            try: sig = self._sig(action, ts, body, mode)
            except Exception: sig = None
            if sig is None: continue
            h = {'Content-Type': 'application/json', 'X-AGGR-KEY': self._key, 'X-AGGR-TIMESTAMP': ts, 'X-AGGR-SIGNATURE': sig}
            try:
                code, txt = self._post(f'{self.private}/{action}', body, h, self.timeout)
            except Exception as e:
                self._done(False, e); raise CexError(f'{action}: {type(e).__name__}', action=action, retry=True)
            if code == 401 and attempt == 0: continue           # try the other secret encoding once
            try:
                d = self._parse(action, code, txt)
            except CexError as e:
                self._done(False, e); raise
            if attempt == 1: self.secret_mode = mode
            self._done(True); return d
        self._done(False, 'unauthorized'); raise CexError(f'{action}: unauthorized (check key, secret and permissions)', http=401, action=action)

    # ---------- public
    def sync_time(self):
        d = self.pub('get_server_time'); st = float(d.get('timestamp') or d.get('serverTime') or 0) / 1000. if isinstance(d, dict) else 0.
        if st > 1e9: self.offset = st - time.time()
        self.synced_at = time.time(); return self.offset

    def pairs(self):
        return {f"{x['base']}-{x['quote']}": x for x in (self.pub('get_pairs_info') or [])}

    def ticker(self, pair):
        if self.has_keys():
            try:
                d = self.prv('get_ticker', {'pairs': [pair]}) or {}
                if d.get(pair): return d[pair]
            except CexError as e:
                if e.http == 401: raise
        d = self.pub('get_ticker', {'pairs': [pair]}) or {}; return d.get(pair) or {}

    def book(self, pair):
        if self.has_keys():
            try: return self.prv('get_order_book', {'pair': pair}) or {}
            except CexError as e:
                if e.http == 401: raise
        return self.pub('get_order_book', {'pair': pair}) or {}

    def candles(self, pair, data_type, from_ms, to_ms=None, limit=None, resolution='1m'):
        """7.6: CEX.IO's own quote candles (dataType bestBid or bestAsk; the volume field is 0 there). Returns [(t_sec, o, h, l, c)], closed candles only.
        8.0: the documented rule (trade.cex.io/docs, Candles): "limit" is mandatory when only one of fromISO / toISO is sent and must be ABSENT
        when both are sent; the times are milliseconds. 7.6-7.9 sent all three, which CEX.IO refuses with HTTP 422. With both ends the window
        is asked for without a limit; if that is refused, the same window is read from its start with a limit (one fallback, remembered)."""
        p = {'pair': pair, 'resolution': resolution, 'dataType': data_type}
        if from_ms is not None and to_ms is not None and not self.candle_from_limit:
            p.update(fromISO=int(from_ms), toISO=int(to_ms))
            try: d = self.pub('get_candles', p) or []
            except CexError as e:
                if e.http not in (400, 422): raise
                self.candle_from_limit = True; return self.candles(pair, data_type, from_ms, to_ms, limit, resolution)
        else:
            n = int(limit or (min(1000, max(1, int((to_ms - from_ms) // 60000) + 1)) if (from_ms is not None and to_ms is not None) else 1000))
            p.update(fromISO=int(from_ms), limit=n) if from_ms is not None else p.update(toISO=int(to_ms), limit=n)
            d = self.pub('get_candles', p) or []
        if isinstance(d, dict): d = d.get('candles') or d.get('data') or []
        out = []
        for x in d:
            try:
                if isinstance(x, dict):
                    if x.get('isClosed') is False: continue
                    t = float(x.get('timestamp')); out.append((int(t / 1000 if t > 1e11 else t), float(x['open']), float(x['high']), float(x['low']), float(x['close'])))
                else: t = float(x[0]); out.append((int(t / 1000 if t > 1e11 else t), float(x[1]), float(x[2]), float(x[3]), float(x[4])))
            except Exception: continue
        if to_ms is not None: out = [r for r in out if r[0] * 1000 <= to_ms]
        return sorted(set(out))

    # ---------- private
    def fee(self, pair):
        d = self.prv('get_my_current_fee', {'pairs': [pair]}) or {}; x = ((d.get('tradingFee') or {}).get(pair) or {}).get('percent')
        return None if x is None else float(x) / 100.

    def balances(self, account):
        d = self.prv('get_my_account_status_v3', {'accountIds': [account]}) or {}; return ((d.get('balancesPerAccounts') or {}).get(account)) or {}

    def all_balances(self):
        """V0.11 S2D (X7 S3): the balances of every sub-account this key can see (the same read-only question, without naming one): {sub-account: {CUR: ...}}"""
        d = self.prv('get_my_account_status_v3', {}) or {}; return dict(d.get('balancesPerAccounts') or {})

    def orders(self, account, archived=False, pair=None, client_id=None, since_ms=None):
        p = {'accountIds': [account]}
        if client_id: p = {'clientOrderId': client_id}
        else:
            if archived: p['archived'] = True; p['serverCreateTimestampFrom'] = int(since_ms or (time.time() - 7 * 86400) * 1000)
            if pair: p['pair'] = pair
        if client_id or not SAFE['page_orders'] or self.page_mode == 'off': return self.prv('get_my_orders', p) or []
        return self._orders_paged(p)

    def _orders_paged(self, p):
        """9.9.3 (audit K11): get_my_orders page by page. 9.9.2 read one answer, so with more finished orders than one page either the bot's
        own long-resting order or the website's fills fell off it, depending on the exchange's sort order. Unknown here and made robust to
        each case: whether pageNumber counts from 0 or 1 (the first page is asked without pageNumber, and page 1 is checked against it),
        an exchange that ignores the paging (a page with nothing new ends the reading), one that refuses pageSize (HTTP 400/422 naming it:
        the request goes without paging from then on), and the sort order (every page up to max_pages is read). Rows are merged by orderId.
        When pageNumber brings nothing new and the query has a time filter, the window start is moved to the newest create time read
        (an exchange that ignores pageNumber and sorts oldest first). page_truncated says when max_pages was reached with more to read."""
        ps = int(self.page_size); out = []; seen = set(); self.page_truncated = False
        key = lambda x: (x.get('orderId') or x.get('clientOrderId') or json.dumps(x, sort_keys=True, default=str)) if isinstance(x, dict) else json.dumps(x, default=str)
        def get(n):
            q = dict(p, pageSize=ps)
            if n is not None: q['pageNumber'] = n
            return self.prv('get_my_orders', q) or []
        try: d = get(None)
        except CexError as e:
            if e.http in (400, 422) and 'page' in str(e).lower(): self.page_mode = 'off'; return self.prv('get_my_orders', p) or []
            raise
        if not isinstance(d, list): return d
        for x in d: seen.add(key(x)); out.append(x)
        if len(d) < ps: return out
        mode = self.page_mode; n = 2 if mode == 'one' else 1; pages = 1
        while pages < int(self.max_pages):
            d = get(n); pages += 1
            if not isinstance(d, list) or not d: break                         # an empty page: the end (it tells nothing about the numbering)
            new = [x for x in d if key(x) not in seen]
            if not new:
                if n == 1 and mode is None: mode = 'one'; n = 2; pages -= 1; continue       # page 1 is the first page again: pages count from 1
                # nothing new: the end, or an exchange that ignores pageNumber. With a time filter in the query, the window is moved to the
                # newest create time read so far (helps an exchange that sorts oldest first and ignores pageNumber)
                if 'serverCreateTimestampFrom' in p: self._cursor(p, ps, seen, out, key, int(self.max_pages) - pages)
                break
            if n == 1 and mode is None: mode = 'zero'
            for x in new: seen.add(key(x)); out.append(x)
            if len(d) < ps: break
            n += 1
        else: self.page_truncated = True
        if mode in ('zero', 'one'): self.page_mode = mode
        return out

    def _cursor(self, p, ps, seen, out, key, left):
        def ct(x):
            try: v = float(x.get('serverCreateTimestamp')); return v if v > 1e11 else v * 1000.
            except Exception: return None
        frm = float(p.get('serverCreateTimestampFrom') or 0)
        while left > 0:
            ts = max((t for t in (ct(x) for x in out if isinstance(x, dict)) if t is not None), default=None)
            if ts is None or ts <= frm: return
            frm = ts; d = self.prv('get_my_orders', dict(p, pageSize=ps, serverCreateTimestampFrom=int(ts))) or []; left -= 1
            if not isinstance(d, list) or not d: return
            new = [x for x in d if key(x) not in seen]
            if not new: return
            for x in new: seen.add(key(x)); out.append(x)
            if len(d) < ps: return
        self.page_truncated = True

    def new_order(self, account, cid, side, otype, amount_base=None, amount_quote=None, price=None, tif=None, expire_ms=None, comment=None, pair='BTC-USD', extra=None):
        c1, c2 = pair.split('-')
        if otype in STOP_TYPES:                          # 8.0: the API reference spells it StopLimit; 7.6-7.9 sent 'Stop Limit' (the web page's label)
            types = [self.stop_type] + [t for t in STOP_TYPES if t != self.stop_type]
            for i, t in enumerate(types):
                try:
                    d = self.new_order(account, cid, side, '_' + t, amount_base, amount_quote, price, tif, expire_ms, comment, pair, extra); self.stop_type = t; return d
                except CexError as e:
                    if e.http in (400, 422) and 'type' in str(e).lower() and i < len(types) - 1: continue   # refused before any order exists: same clientOrderId is safe
                    raise
        if otype.startswith('_'): otype = otype[1:]
        p = {'clientOrderId': cid, 'accountId': account, 'currency1': c1, 'currency2': c2, 'side': side, 'orderType': otype, 'timestamp': int((time.time() + self.offset) * 1000)}
        if amount_base is not None: p['amountCcy1'] = amount_base
        if amount_quote is not None: p['amountCcy2'] = amount_quote
        if price is not None: p['price'] = price
        if tif: p['timeInForce'] = tif
        if comment: p['comment'] = comment[:255]
        if extra: p.update(extra)                       # 7.6: stopPrice for Stop Limit, or a post-only flag being probed
        if not expire_ms: return self.prv('do_my_new_order', p) or {}
        modes = [self.expire_mode] + [m for m in EXPIRE_MODES if m != self.expire_mode]
        for i, m in enumerate(modes):
            p['expireTime'] = fmt_expire(expire_ms, m); p['timestamp'] = int((time.time() + self.offset) * 1000)
            try:
                d = self.prv('do_my_new_order', p) or {}; self.expire_mode = m; return d
            except CexError as e:
                if e.http == 422 and 'expire' in str(e).lower():
                    if i < len(modes) - 1: continue        # a format refusal happens before any order exists, so the same clientOrderId is safe
                    e.expire_rejected = True
                raise

    def cancel(self, cid, oid=None):
        # 8.0: an order made on the website may be known only by the exchange's orderId
        p = {'cancelRequestId': f'c_{cid or oid}_{int(time.time()*1000)}'[:60], 'timestamp': int((time.time() + self.offset) * 1000)}
        if cid: p['clientOrderId'] = cid
        if oid and not cid: p['orderId'] = oid
        return self.prv('do_cancel_my_order', p)

    def cancel_all(self, account):
        return self.prv('do_cancel_all_orders', {'accountIds': [account]})


class LegacyMargin:
    """EXPERIMENTAL legacy margin API. Signature: HMAC-SHA256(nonce + user id + key) with the secret, upper-case hex, sent in the body."""
    def __init__(self, uid='', key='', secret='', base=LEGACY, timeout=15., post=None):
        self._uid = uid or ''; self._key = key or ''; self._secret = secret or ''; self.base = base.rstrip('/'); self.timeout = timeout; self._post = post or _post; self.n = 0

    def has_keys(self): return bool(self._uid and self._key and self._secret)

    def _call(self, path, params=None):
        if not self.has_keys(): raise CexError('no legacy margin key', action=path)
        self.n = max(self.n + 1, int(time.time() * 1000)); nonce = str(self.n)
        sig = hmac.new(self._secret.encode(), (nonce + self._uid + self._key).encode(), hashlib.sha256).hexdigest().upper()
        body = json.dumps({'key': self._key, 'signature': sig, 'nonce': nonce, **(params or {})}, separators=(',', ':'))
        code, txt = self._post(f'{self.base}/{path}', body, {'Content-Type': 'application/json'}, self.timeout)
        try: j = json.loads(txt)
        except Exception: raise CexError(f'{path}: not JSON (HTTP {code})', http=code, action=path)
        if code >= 400 or (isinstance(j, dict) and (j.get('error') or j.get('ok') not in (None, 'ok'))): raise CexError(f'{path}: {j.get("error") if isinstance(j, dict) else code}', http=code, action=path)
        return j

    def positions(self, pair='BTC/USD'): return self._call(f'open_positions/{pair}/')

    def open_short(self, amount_btc, est_price, stop_loss, leverage=2, pair='BTC/USD'):
        return self._call(f'open_position/{pair}/', {'amount': f'{amount_btc:.8f}', 'symbol': 'BTC', 'leverage': str(int(leverage)), 'ptype': 'short', 'anySlippage': 'true',
                                                      'eoprice': f'{est_price:.1f}', 'stopLossPrice': f'{stop_loss:.1f}'})

    def close(self, pid, pair='BTC/USD'): return self._call(f'close_position/{pair}/', {'id': int(pid)})


class CexMargin(CexSpot):
    """7.6: CEX.IO margin trading API (trade.cex.io/api/margin/rest/<action>, same X-AGGR signing as spot, separate keys made for margin).
    Only the read action documented in CEX.IO's own margin client is used here: getPositions. Everything that would open or change a
    position is added in 7.8 behind its own locks and is refused until the action names are verified on the user's account."""
    def __init__(self, key='', secret='', public=MARGIN_PUBLIC, private=MARGIN, timeout=15., post=None):
        super().__init__(key, secret, public=public, private=private, timeout=timeout, post=post)

    def _parse(self, action, code, txt):
        # the margin API answers {"status": "success", "data": ...} instead of {"ok": "ok", ...}
        try: j = json.loads(txt) if txt else {}
        except Exception: raise CexError(f'{action}: not JSON (HTTP {code})', http=code, action=action, retry=code >= 500)
        if isinstance(j, dict) and j.get('status') == 'success' and code < 400: return j.get('data')
        if isinstance(j, dict) and 'status' in j and j.get('status') != 'success' and code < 400:
            raise CexError(f"{action}: {j.get('error') or j.get('status')}", http=code, action=action,
                           refused=bool(SAFE['ok_error_definite'] and str(j.get('status')).lower() in ('error', 'fail', 'failed', 'rejected') and clear_refusal(j.get('error'))))
        return CexSpot._parse(self, action, code, txt)

    def positions(self, pair=None):
        return self.prv('getPositions', {'pair': pair} if pair else {})
