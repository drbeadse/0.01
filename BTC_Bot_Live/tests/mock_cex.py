"""Mock CEX.IO Spot Trading REST API for tests: checks the signature like the exchange (raw secret, action + seconds + body),
keeps one sub-account, matches orders against a scripted price that moves with time."""
import base64, calendar, hashlib, hmac, json, math, re, threading, time, sys
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
KEY, SECRET, ACC = 'testkey123456', 'testsecret987654', 'sub1'
ST = dict(bal={'USD': 100., 'BTC': 0.}, orders={}, n=0, calls=[], fail=0, cancel_all_next=False, expire=os.environ.get('MOCK_EXPIRE', 'fix'), sent=[])
# expireTime like the real server (seen on 2026-11-12): 'fix' = only the text form YYYYMMDD-HH:mm:ss.SSS (UTC) is accepted, a number gets HTTP 422;
# 'ms' = only a number (what the documentation says); 'none' = GTD refused in any form
EXP_FIX = re.compile(r'^\d{8}-\d{2}:\d{2}:\d{2}\.\d{3}$')
def parse_exp(v):
    if ST['expire'] == 'none': return None, 'parameter expireTime is not supported'
    if ST['expire'] == 'ms': return (int(v), None) if isinstance(v, (int, float)) else (None, 'parameter expireTime should be a number')
    if isinstance(v, str) and EXP_FIX.match(v):
        return int(calendar.timegm(time.strptime(v[:17], '%Y%m%d-%H:%M:%S')) * 1000 + int(v[18:21])), None
    return None, 'parameter expireTime should be in format YYYYMMDD-HH:mm:ss.SSS'
LK = threading.Lock(); T0 = time.time()
def px():
    if ST.get('px_fix') is not None: return float(ST['px_fix'])          # 8.1 tests: a price set by the test
    if os.environ.get('MOCK_CEX_LIKE_BITSTAMP'): ts = time.time(); return 75000 + 800 * math.sin(ts / 3000) + 150 * math.sin(ts / 200)
    t = time.time() - T0; return 70000 + 300 * math.sin(t / 20) + 40 * math.sin(t / 3)
def book():
    p = px(); return p - 5, p + 5
def fill(o, q, p, fee=.0025):
    ST.setdefault('fills', []).append((o.get('clientOrderId'), o['side'], q, round(p, 1)))
    if o['side'] == 'BUY': ST['bal']['USD'] -= q * p * (1 + fee); ST['bal']['BTC'] += q
    else: ST['bal']['BTC'] -= q; ST['bal']['USD'] += q * p * (1 - fee)
    o['executedAmountCcy1'] = o.get('executedAmountCcy1', 0) + q; o['executedAmountCcy2'] = o.get('executedAmountCcy2', 0) + q * p; o['feeAmount'] = o.get('feeAmount', 0) + q * p * fee
    o['averagePrice'] = o['executedAmountCcy2'] / o['executedAmountCcy1']; o['status'] = 'FILLED' if o['executedAmountCcy1'] >= float(o['amountCcy1']) - 1e-12 else 'PARTIALLY_FILLED'
def match():
    b, a = book()
    for o in ST['orders'].values():
        if o['status'] not in ('NEW', 'PARTIALLY_FILLED'): continue
        if o.get('_exp') and time.time() * 1000 > o['_exp']: o['status'] = 'EXPIRED'; continue
        if o.get('orderType') in ('Stop Limit', 'StopLimit') and not o.get('_trig'):
            sp = float(o['stopPrice'])
            if (o['side'] == 'BUY' and a >= sp) or (o['side'] == 'SELL' and b <= sp): o['_trig'] = True
            else: continue
        left = float(o['amountCcy1']) - o.get('executedAmountCcy1', 0); p = float(o['price'])
        if o['side'] == 'BUY' and a <= p: fill(o, left, p)
        if o['side'] == 'SELL' and b >= p: fill(o, left, p)
def holds():
    hu0 = sum(float(o['amountCcy1']) * float(o['price']) for o in ST.get('foreign', []) if o['status'] == 'NEW' and o['side'] == 'BUY')   # 8.0: orders on another pair hold dollars too
    hu = hu0 + sum((float(o['amountCcy1']) - o.get('executedAmountCcy1', 0)) * float(o['price']) * 1.0025 for o in ST['orders'].values() if o['status'] in ('NEW', 'PARTIALLY_FILLED') and o['side'] == 'BUY')
    hb = sum(float(o['amountCcy1']) - o.get('executedAmountCcy1', 0) for o in ST['orders'].values() if o['status'] in ('NEW', 'PARTIALLY_FILLED') and o['side'] == 'SELL'); return hu, hb
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, code, o):
        b = json.dumps(o).encode(); self.send_response(code); self.send_header('Content-Type', 'application/json'); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        n = int(self.headers.get('Content-Length') or 0); body = self.rfile.read(n).decode() if n else ''; p = json.loads(body or '{}'); path = self.path.strip('/').split('/')
        act = path[-1]; private = 'rest-public' not in self.path
        with LK:
            ST['calls'].append(act); match()
            if ST['fail'] > 0: ST['fail'] -= 1; return self.out(500, {'error': 'Internal error'})
            if not private and ST.get('pub429'): return self.out(429, {'error': 'Too many requests'})
            if private:
                ts = self.headers.get('X-AGGR-TIMESTAMP', ''); sig = base64.b64encode(hmac.new(SECRET.encode(), (act + ts + body).encode(), hashlib.sha256).digest()).decode()
                if self.headers.get('X-AGGR-KEY') != KEY or self.headers.get('X-AGGR-SIGNATURE') != sig: return self.out(401, {'error': 'Incorrect signature'})
                if abs(time.time() - float(ts)) > 30: return self.out(401, {'error': 'timestamp'})
            b, a = book()
            if act == 'get_server_time': return self.out(200, {'ok': 'ok', 'data': {'timestamp': str(int(time.time() * 1000))}})
            if act == 'get_pairs_info': return self.out(200, {'ok': 'ok', 'data': [{'base': 'BTC', 'quote': 'USD', 'baseMin': '0.0001', 'baseMax': '100', 'baseLotSize': '0.00000001', 'quoteMin': '10', 'quoteMax': '1000000', 'quoteLotSize': '0.01', 'basePrecision': '8', 'quotePrecision': '2', 'pricePrecision': '1', 'minPrice': '1', 'maxPrice': '1000000'}]})
            if act == 'get_ticker' and private: return self.out(200, {'ok': 'ok', 'data': {'BTC-USD': {'bestBid': f'{b:.1f}', 'bestAsk': f'{a:.1f}', 'last': f'{px():.1f}'}}})
            if act == 'get_ticker': return self.out(200, {'ok': 'ok', 'data': {'BTC-USD': {'bestBid': f'{b:.1f}', 'bestAsk': f'{a:.1f}', 'last': f'{px():.1f}'}}})
            if act == 'get_order_book': return self.out(200, {'ok': 'ok', 'data': {'bids': [[f'{b:.1f}', '1']], 'asks': [[f'{a:.1f}', '1']]}})
            if act == 'get_candles':
                # 8.0: the documented rule: limit must be absent when both fromISO and toISO are sent (CEX.IO answers 422 otherwise)
                if p.get('fromISO') is not None and p.get('toISO') is not None and p.get('limit') is not None:
                    ST['candle_422'] = ST.get('candle_422', 0) + 1
                    return self.out(422, {'ok': 'error', 'error': 'limit should be absent if both fromISO and toISO are specified'})
                ts_ = lambda v: (int(v) // 1000 if str(v).isdigit() else int(calendar.timegm(time.strptime(str(v)[:19], '%Y-%m-%dT%H:%M:%S'))))
                fr = ts_(p['fromISO']) if p.get('fromISO') is not None else ts_(p['toISO']) - 60 * int(p.get('limit') or 1000)
                to = ts_(p['toISO']) if p.get('toISO') is not None else fr + 60 * int(p.get('limit') or 1000)
                floor = int(time.time()) - int(ST.get('candle_days', 3) * 86400); fr = max(fr - fr % 60, floor - floor % 60); out = []
                off = -5 if p.get('dataType') == 'bestBid' else 5
                for t in range(fr, min(to, int(time.time()) - 60) + 1, 60):
                    if len(out) >= int(p.get('limit') or 1000): break
                    c = 70000 + 300 * math.sin(t / 1200) + off; out.append({'timestamp': t * 1000, 'open': c, 'high': c + 2, 'low': c - 2, 'close': c, 'volume': 0, 'resolution': '1m', 'isClosed': True})
                return self.out(200, {'ok': 'ok', 'data': out})
            if act == 'get_trade_history' and ST.get('trades429', 0) > 0:
                # 9.9.7 tests: CEX.IO's rate limit answers with a page that is not JSON
                ST['trades429'] -= 1; t_ = b'<html><body>429 Too Many Requests</body></html>'
                self.send_response(429); self.send_header('Content-Type', 'text/html'); self.end_headers(); self.wfile.write(t_); return
            if act == 'get_trade_history':
                now = time.time(); tr = [{'tradeId': f'm{int(now) - i}', 'dateISO': time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(now - i)) + '.000Z', 'side': 'BUY' if i % 2 else 'SELL', 'price': f'{px():.1f}', 'amount': '0.001'} for i in range(5)]
                return self.out(200, {'ok': 'ok', 'data': {'pageSize': 1000, 'trades': tr}})
            if act == 'getPositions':
                return self.out(200, {'status': 'success', 'data': ST.get('positions', [])})
            # invented action names, only for the tests of the margin locks (the real names come from CEX.IO's documentation)
            if act == 'testOpenPosition':
                if ST.get('margin_fail'): return self.out(200, {'status': 'error', 'error': 'refused'})
                pid = f"p{len(ST.setdefault('positions', [])) + 1}"; ST['positions'].append(dict(positionId=pid, pair=p.get('pair'), side=p.get('side'), amount=p.get('amount'), leverage=p.get('leverage')))
                ST.setdefault('margin_calls', []).append((act, p)); return self.out(200, {'status': 'success', 'data': {'positionId': pid}})
            if act == 'testClosePosition':
                ST.setdefault('margin_calls', []).append((act, p)); ST['positions'] = ST.get('positions', [])[:-1]; return self.out(200, {'status': 'success', 'data': {}})
            if act == 'get_my_current_fee': return self.out(200, {'ok': 'ok', 'data': {'tradingFee': {'BTC-USD': {'percent': '0.25'}}}})
            if act == 'get_my_account_status_v3':
                hu, hb = holds(); return self.out(200, {'ok': 'ok', 'data': {'convertedCurrency': 'USD', 'balancesPerAccounts': {ACC: {'USD': {'balance': f"{ST['bal']['USD']:.8f}", 'balanceOnHold': f'{hu:.8f}'}, 'BTC': {'balance': f"{ST['bal']['BTC']:.8f}", 'balanceOnHold': f'{hb:.8f}'}}}}})
            if act == 'get_my_orders':
                if ST.get('orders_fail', 0) > 0: ST['orders_fail'] -= 1; return self.out(503, {'error': 'Service unavailable'})     # 9.9.6 tests: the order read fails
                if p.get('clientOrderId'): r = [o for o in ST['orders'].values() if o['clientOrderId'] == p['clientOrderId'] and (o['status'] in ('NEW', 'PARTIALLY_FILLED') or not os.environ.get('MOCK_CID_OPEN_ONLY'))]
                elif p.get('archived'): r = [o for o in ST['orders'].values() if o['status'] not in ('NEW', 'PARTIALLY_FILLED')]
                else:
                    r = [o for o in ST['orders'].values() if o['status'] in ('NEW', 'PARTIALLY_FILLED')]
                    if p.get('pair') in (None, ''): r = r + [o for o in ST.get('foreign', []) if o['status'] == 'NEW']   # 8.0: without a pair: every pair
                return self.out(200, {'ok': 'ok', 'data': [{**{k: v for k, v in o.items() if k != '_exp'}, 'executedAmountCcy1': str(o.get('executedAmountCcy1', 0)), 'averagePrice': None if not o.get('averagePrice') else str(o['averagePrice'])} for o in r]})
            if act == 'do_my_new_order':
                if p.get('accountId') != ACC: return self.out(200, {'ok': 'ok', 'data': {'status': 'REJECTED', 'rejectCode': 400, 'rejectReason': 'Account not found', 'orderId': 'NONE', 'clientOrderId': p.get('clientOrderId')}})
                if abs(time.time() * 1000 - p['timestamp']) > 30000: return self.out(200, {'ok': 'ok', 'data': {'status': 'REJECTED', 'rejectReason': 'timestamp'}})
                ST['sent'].append({k: p.get(k) for k in ('clientOrderId', 'timeInForce', 'expireTime')})
                if ST.get('do429', 0) > 0: ST['do429'] -= 1; return self.out(429, {'error': 'Too many requests'})
                exp = None
                if 'expireTime' in p:
                    exp, err = parse_exp(p['expireTime'])
                    if err: return self.out(422, {'error': err, 'statusCode': 422})
                    if exp is not None: exp += int(ST.get('exp_shift', 0) * 1000)
                ot = p.get('orderType')                         # 8.0: the documented spellings (Market, Limit, StopLimit); a mock flag can make it insist on one
                if ot not in ('Market', 'Limit', 'StopLimit', 'Stop Limit') or (ot == 'Stop Limit' and ST.get('strict_types', True)) or (ot == 'StopLimit' and ST.get('only_spaced')):
                    ST['type_refused'] = ST.get('type_refused', 0) + 1
                    return self.out(422, {'error': f'Unsupported orderType {ot}', 'statusCode': 422})
                if p.get('timeInForce') == 'GTD' and exp is None: return self.out(422, {'error': 'parameter expireTime is required for GTD', 'statusCode': 422})
                if exp is not None and exp <= time.time() * 1000: return self.out(200, {'ok': 'ok', 'data': {'status': 'REJECTED', 'rejectReason': 'Expire time is in the past', 'clientOrderId': p.get('clientOrderId')}})
                cid = p['clientOrderId']
                if cid in ST['orders']: return self.out(200, {'ok': 'ok', 'data': ST['orders'][cid]})
                q = float(p['amountCcy1']); pr_ = float(p.get('price') or (a if p['side'] == 'BUY' else b)); hu, hb = holds()
                o = dict(p, orderId=str(len(ST['orders']) + 1), status='NEW', executedAmountCcy1=0., executedAmountCcy2=0., feeAmount=0., feeCurrency='USD', _exp=exp, expireTime=exp)
                if q < float(ST.get('real_base_min') or 0): o.update(status='REJECTED', rejectReason=f"minOrderAmountCcy1 check failed. amountCcy1 {q:.8f} is less than minOrderAmountCcy1 {float(ST['real_base_min']):.8f}")     # 9.9.23 tests: the enforced minimum is above the published one
                elif q < .0001 or q * pr_ < 10: o.update(status='REJECTED', rejectReason='minOrderAmount')
                elif p['side'] == 'BUY' and q * pr_ * 1.0025 > ST['bal']['USD'] - hu: o.update(status='REJECTED', rejectCode=403, rejectReason='Insufficient funds')
                elif p['side'] == 'SELL' and q > ST['bal']['BTC'] - hb + 1e-12: o.update(status='REJECTED', rejectCode=403, rejectReason='Insufficient funds')
                if 'postOnly' in p and ST.get('post_only') == 'reject': return self.out(422, {'error': 'parameter postOnly is not supported', 'statusCode': 422})
                if p.get('orderType') in ('Stop Limit', 'StopLimit') and not p.get('stopPrice'): return self.out(422, {'error': 'parameter stopPrice is required', 'statusCode': 422})
                ST['orders'][cid] = o
                if o['status'] == 'NEW' and p.get('orderType') in ('Stop Limit', 'StopLimit'): return self.out(200, {'ok': 'ok', 'data': {k: v for k, v in o.items() if k != '_exp'}})
                if o['status'] == 'NEW':
                    if (p['side'] == 'BUY' and pr_ >= a) or (p['side'] == 'SELL' and pr_ <= b): fill(o, q, a if p['side'] == 'BUY' else b)
                    elif p.get('timeInForce') == 'IOC': o['status'] = 'CANCELLED'
                return self.out(200, {'ok': 'ok', 'data': {k: v for k, v in o.items() if k != '_exp'}})
            if act == 'do_cancel_my_order':
                o = ST['orders'].get(p.get('clientOrderId'))
                if o is None: o = next((x for x in ST.get('foreign', []) if (p.get('orderId') and x.get('orderId') == p.get('orderId')) or (p.get('clientOrderId') and x.get('clientOrderId') == p.get('clientOrderId'))), None)
                if o and o['status'] in ('NEW', 'PARTIALLY_FILLED'): o['status'] = 'CANCELLED'
                return self.out(200, {'ok': 'ok', 'data': {}})
            if act == 'do_cancel_all_orders':
                for o in ST['orders'].values():
                    if o['status'] in ('NEW', 'PARTIALLY_FILLED'): o['status'] = 'CANCELLED'
                return self.out(200, {'ok': 'ok', 'data': {}})
            return self.out(404, {'error': 'unknown action'})
def external_fill(cid, side, qty):
    """An order made on the website that fills at once (never seen open by the bot)."""
    with LK:
        b, a = book(); o = dict(clientOrderId=cid, accountId=ACC, currency1='BTC', currency2='USD', side=side, orderType='Market', amountCcy1=str(qty), price=None, status='NEW', orderId=str(len(ST['orders']) + 1),
                                executedAmountCcy1=0., executedAmountCcy2=0., feeAmount=0., feeCurrency='USD', serverCreateTimestamp=str(int(time.time() * 1000)))
        ST['orders'][cid] = o; fill(o, qty, a if side == 'BUY' else b)
def serve(port=9103):
    s = ThreadingHTTPServer(('127.0.0.1', port), H); threading.Thread(target=s.serve_forever, daemon=True).start(); return s
if __name__ == '__main__':
    ST['pub429'] = bool(os.environ.get('MOCK_PUB429')); serve(int(sys.argv[1]) if len(sys.argv) > 1 else 9103); print('mock cex up', flush=True)
    while True: time.sleep(3600)
