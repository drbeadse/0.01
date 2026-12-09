#!/usr/bin/env python3
"""9.9.22: a futures venue, TEST NETWORK ONLY. The step between paper and money: real orders, real fills, rejections and minimum
sizes, with the test network's play money. The paper tracks' allocator (multi.py) gives target weights; this module turns them into
market orders on the test network and reads back what really happened.

Hard limits, in code:
  * the only hosts it will talk to are the test networks in TEST_HOSTS. A real-money host is refused before any request is made.
  * off unless futures_test.enabled is true AND a test key is in secrets/futures_test_keys.json (a key made on the test network's site).
  * a cap on the size of one order and on the whole position (in test dollars), and on orders per run.
The key is read from the file each time, never logged, never shown, and stripped from every error text."""
import hashlib, hmac, json, math, os, time, urllib.error, urllib.parse, urllib.request

TEST_HOSTS = ('https://testnet.binancefuture.com', 'https://demo-fapi.binance.com')
P0 = dict(base=TEST_HOSTS[0], max_order_usd=2000., max_gross_usd=20000., max_orders=20, account_usd=None, min_change_usd=20.)


class NotTest(Exception): pass


class Fut:
    def __init__(self, home, P=None, opener=None, log=None, clock=time.time, allow_hosts=TEST_HOSTS):
        self.P = dict(P0, **(P or {})); self.home = home; self.kp = f'{home}/secrets/futures_test_keys.json'; self.sp = f'{home}/state/futx.json'; self.log = log or (lambda *a: None); self.clock = clock
        self.opener = opener or (lambda req, timeout=20: urllib.request.urlopen(req, timeout=timeout)); self.base = str(self.P['base']).rstrip('/'); self.allow = tuple(allow_hosts); self.info = None
        try: self.st = json.load(open(self.sp, encoding='utf-8'))
        except Exception: self.st = {}
        self.st.setdefault('runs', []); self.st.setdefault('orders', [])

    def save(self):
        os.makedirs(os.path.dirname(self.sp), exist_ok=True); json.dump(self.st, open(self.sp + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False); os.replace(self.sp + '.tmp', self.sp)

    def has_key(self): return os.path.exists(self.kp)

    def _keys(self):
        j = json.load(open(self.kp, encoding='utf-8')); return str(j['key']), str(j['secret'])

    def _call(self, method, path, params=None, signed=False):
        if self.base not in self.allow: raise NotTest(f'{self.base} אינה רשת ניסוי מוכרת; הבוט לא שולח לשם פקודות')
        q = dict(params or {}); headers = {'User-Agent': 'btc-paper-bot'}; key = sec = None
        if signed:
            key, sec = self._keys(); q['timestamp'] = int(self.clock() * 1000); q['recvWindow'] = 10000
            qs = urllib.parse.urlencode(q); qs += '&signature=' + hmac.new(sec.encode(), qs.encode(), hashlib.sha256).hexdigest(); headers['X-MBX-APIKEY'] = key
        else: qs = urllib.parse.urlencode(q)
        url = f'{self.base}{path}' + (('?' + qs) if qs and method == 'GET' else ''); data = qs.encode() if method != 'GET' and qs else None
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try: return json.loads(self.opener(req, timeout=20).read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            body = ''
            try: body = e.read().decode('utf-8', 'replace')[:200]
            except Exception: pass
            raise RuntimeError(self._clean(f'HTTP {e.code}: {body}', key, sec))
        except Exception as e: raise RuntimeError(self._clean(f'{type(e).__name__}: {e}', key, sec))

    @staticmethod
    def _clean(s, key, sec):
        for k in (key, sec):
            if k: s = s.replace(k, '***')
        return s[:300]

    def filters(self):
        if self.info is None:
            j = self._call('GET', '/fapi/v1/exchangeInfo'); self.info = {}
            for s in j.get('symbols', []):
                f = {x['filterType']: x for x in s.get('filters', [])}
                self.info[s['symbol']] = dict(step=float((f.get('MARKET_LOT_SIZE') or f.get('LOT_SIZE') or {}).get('stepSize') or 0.001), min_qty=float((f.get('MARKET_LOT_SIZE') or f.get('LOT_SIZE') or {}).get('minQty') or 0.),
                                              min_notional=float((f.get('MIN_NOTIONAL') or {}).get('notional') or 5.))
        return self.info

    def account(self):
        bal = self._call('GET', '/fapi/v2/balance', signed=True); usdt = next((float(b.get('balance') or 0) for b in bal if b.get('asset') == 'USDT'), 0.)
        pos = {p['symbol']: float(p.get('positionAmt') or 0) for p in self._call('GET', '/fapi/v2/positionRisk', signed=True) if abs(float(p.get('positionAmt') or 0)) > 0}
        return usdt, pos

    @staticmethod
    def round_qty(q, step): return math.floor(abs(q) / step + 1e-9) * step if step > 0 else abs(q)

    def plan(self, weights, prices, usdt, pos):
        """target weights (fraction of the account, + long, - short) -> the orders that move the test account there"""
        F = self.filters(); acct = min(float(self.P['account_usd'] or usdt), usdt) if usdt > 0 else 0.; out = []; skipped = []; gross = 0.
        for s in sorted(set(weights) | set(pos)):
            px = float(prices.get(s) or 0); f = F.get(s)
            if not f or px <= 0: skipped.append(dict(sym=s, why='אין מחיר או שהמטבע לא נסחר ברשת הניסוי')); continue
            tgt_usd = float(weights.get(s, 0.)) * acct; tgt_usd = max(-self.P['max_gross_usd'], min(self.P['max_gross_usd'], tgt_usd)); gross += abs(tgt_usd)
            d = tgt_usd / px - pos.get(s, 0.); usd = abs(d) * px
            if usd < max(self.P['min_change_usd'], f['min_notional']): 
                if usd > 1: skipped.append(dict(sym=s, why=f'שינוי של {usd:.0f}$, מתחת למינימום'))
                continue
            usd = min(usd, self.P['max_order_usd']); q = self.round_qty(usd / px, f['step'])
            if q <= 0 or q < f['min_qty']: skipped.append(dict(sym=s, why='הכמות מתעגלת לאפס')); continue
            out.append(dict(sym=s, side='BUY' if d > 0 else 'SELL', qty=round(q, 8), usd=round(q * px, 2)))
        if gross > self.P['max_gross_usd']: return [], [dict(sym='*', why=f'הפוזיציה הכוללת {gross:.0f}$ מעל התקרה {self.P["max_gross_usd"]:.0f}$')]
        return out[:int(self.P['max_orders'])], skipped

    def run(self, weights, prices, enabled=False):
        """one pass. Returns what was sent and what the venue answered. Nothing is sent unless enabled and a test key exists."""
        t = time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())); r = dict(t=t, sent=[], rejected=[], skipped=[])
        if not enabled: r['why'] = 'כבוי (futures_test.enabled)'; return r
        if not self.has_key(): r['why'] = 'אין מפתח ניסוי (secrets/futures_test_keys.json)'; return r
        try:
            usdt, pos = self.account(); orders, r['skipped'] = self.plan(weights, prices, usdt, pos); r['balance'] = round(usdt, 2); r['positions'] = len(pos)
            for o in orders:
                try:
                    a = self._call('POST', '/fapi/v1/order', dict(symbol=o['sym'], side=o['side'], type='MARKET', quantity=o['qty']), signed=True)
                    r['sent'].append(dict(o, id=a.get('orderId'), status=a.get('status')))
                except Exception as e: r['rejected'].append(dict(o, error=str(e)[:200]))
        except NotTest as e: r['why'] = str(e)
        except Exception as e: r['why'] = str(e)[:300]
        self.st['runs'] = (self.st['runs'] + [dict(t=t, sent=len(r['sent']), rejected=len(r['rejected']), skipped=len(r['skipped']), why=r.get('why'), balance=r.get('balance'))])[-200:]
        self.st['orders'] = (self.st['orders'] + r['sent'] + [dict(x, rejected=True) for x in r['rejected']])[-300:]; self.st['last'] = r; self.save(); return r

    def view(self, enabled=False):
        runs = self.st['runs']; return dict(enabled=bool(enabled), has_key=self.has_key(), base=self.base, test_only=self.base in self.allow, last=self.st.get('last'), runs=len(runs), sent=sum(x['sent'] for x in runs), rejected=sum(x['rejected'] for x in runs),
                                           caps=dict(max_order_usd=self.P['max_order_usd'], max_gross_usd=self.P['max_gross_usd'], max_orders=self.P['max_orders']), recent=self.st['orders'][-10:][::-1],
                                           how='מפתח ניסוי יוצרים באתר רשת הניסוי של הבורסה (לא בחשבון האמיתי), ושמים בקובץ secrets/futures_test_keys.json: {"key": "...", "secret": "..."}. אחר כך futures_test.enabled = true.')
