"""7.6: the new collector sources, the first-run verification, the order-type check and the read-only margin check,
against local mock servers (web sources, CEX.IO spot and margin, Bitstamp and Binance WebSockets)."""
import os, sys, time, json, tempfile, shutil, threading, asyncio, gzip
P = 9131; os.environ['BOT_TEST_BASE'] = f'http://127.0.0.1:{P}'
os.environ['BOT_CEX_PUBLIC'] = 'http://127.0.0.1:9132/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = 'http://127.0.0.1:9132/api/spot/rest'
os.environ['BOT_CEX_MARGIN'] = 'http://127.0.0.1:9132/api/margin/rest'; os.environ['BOT_CEX_MARGIN_PUBLIC'] = 'http://127.0.0.1:9132/api/margin/rest-public'
os.environ['BOT_WS_URL'] = 'ws://127.0.0.1:9133'; os.environ['BOT_BIN_WS'] = 'ws://127.0.0.1:9134/stream?streams=btcusdt@aggTrade/btcusdt@depth20'; os.environ['BOT_LIQ_WS'] = 'ws://127.0.0.1:9135/ws/btcusdt@forceOrder'
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..', 'app')); sys.path.insert(0, here)
import mock_web as MW, mock_cex as MK
MW.serve(P); MK.serve(9132)
import websockets
async def bitstamp(ws):
    await ws.recv(); await ws.send(json.dumps({'event': 'bts:subscription_succeeded', 'channel': 'live_trades_btcusd', 'data': {}}))
    await ws.send(json.dumps({'event': 'trade', 'channel': 'live_trades_btcusd', 'data': {'price': 70000, 'amount': .01, 'type': 0, 'timestamp': str(int(time.time())), 'microtimestamp': str(int(time.time() * 1e6))}})); await asyncio.sleep(2)
async def binance(ws):
    await ws.send(json.dumps({'stream': 'btcusdt@aggTrade', 'data': {'e': 'aggTrade', 'E': 1, 's': 'BTCUSDT', 'a': 1, 'p': '70000', 'q': '0.1', 'f': 1, 'l': 1, 'T': int(time.time() * 1000), 'm': False}})); await asyncio.sleep(2)
async def liq(ws): await asyncio.sleep(2)
async def boot():
    await websockets.serve(bitstamp, '127.0.0.1', 9133); await websockets.serve(binance, '127.0.0.1', 9134); await websockets.serve(liq, '127.0.0.1', 9135); await asyncio.Future()
threading.Thread(target=lambda: asyncio.run(boot()), daemon=True).start(); time.sleep(.5)
import collector as CO, verify as VF, livebot as LB, cexapi as CX
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
home = tempfile.mkdtemp(prefix='ver_'); os.makedirs(f'{home}/state')
# ---------------- collector sources
c = CO.Collector(home)
n = c.j_fng(); check('Fear & Greed saved, latest first value', n == 10 and c.live['fear_greed']['value'] == 20, c.live.get('fear_greed'))
n = c.j_onchain_now(); r = c.live['onchain_now']
check('on-chain now: mempool fees, size, difficulty, hash rate in EH/s; blockchain.info second source', r['fee_fast'] == 12 and r['mempool_tx'] == 12345 and r['mempool_vmb'] == 5.2 and r['diff_change_pct'] == 1.234 and r['hash_ehs'] == 950. and r['bc_hash_ehs'] == 940., r)
c.j_onchain_now(); rows = open(f'{home}/data/collect/onchain_now.csv').read().splitlines()
check('on-chain rows appended under one header', len(rows) == 3 and rows[0].startswith('t,fee_fast'), rows[:2])
MW.ST['down'].add('mempool'); c.j_onchain_now(); MW.ST['down'].discard('mempool')
check('mempool down: blockchain.info row still saved, error listed', c.live['onchain_now']['bc_hash_ehs'] == 940. and 'mempool' in str(c.live['onchain_now']['errors']), c.live['onchain_now'])
n = c.j_cm(); cm = c.live['coinmetrics']
check('Coin Metrics: the refused metric dropped and listed, the rest saved over two pages (6 days)', n == 6 and cm['refused'] == ['FeeTotNtv'] and 'CapMVRVCur' in cm['metrics'] and 'FeeTotNtv' not in cm['metrics'], cm)
check('Coin Metrics: age in days of the last full row', cm['age_days'] in (0, 1, 2), cm)
n2 = c.j_cm(); check('Coin Metrics: second run fetches from 3 days before the last row and keeps one row per day', n2 == 6, n2)
n = c.j_macro(); md = c.live['macro_dates']; ex = json.load(open(f'{home}/data/collect/macro_extra.json'))
import macro as _MAC
if '2027-01-27' in _MAC.FOMC:   # 9.9: the built-in calendar (the one list events.py also reads) has 2027, so the fetched meeting is already known
    check('macro dates: the fetched 2027 meeting is already built in (9.9), so nothing is added and nothing duplicated', md['new'] == 0 and ex['FOMC'] == [] and ex['CPI'] == [], (md, ex))
else:
    check('macro dates: the 2027 meeting added from fedratecalc, the built-in December dates not duplicated', md['new'] == 1 and ex['FOMC'] == ['2027-01-27'] and ex['CPI'] == [], (md, ex))
MK.ST['candle_days'] = 3
n = c.j_cex_quotes(max_calls=24, chunk=1000); q = c.live['cex_quotes']
check('CEX.IO quotes: forward then backward until empty, depth found (3 days in the mock)', q.get('floor') and 2.8 <= q['days'] <= 3.01, q)
d = __import__('pandas').read_csv(f'{home}/data/collect/cex_quotes_1m.csv.gz')
check('CEX.IO quotes: bid and ask joined by minute, spread 10 (mock: +-5)', len(d) > 4000 and abs(float((d.ask_c - d.bid_c).median()) - 10.) < 1e-9 and d.t.is_monotonic_increasing and d.t.diff().dropna().eq(60).mean() > .99, (len(d), float((d.ask_c - d.bid_c).median())))
check('CEX.IO quotes: spread in basis points shown', abs(q['spread_bp_median_7d'] - 10 / 70000 * 1e4) < .05, q['spread_bp_median_7d'])
n2 = c.j_cex_quotes(); check('CEX.IO quotes: a second run only adds new minutes (nothing older once the floor is found)', n2 >= len(d) and n2 - len(d) <= 3, (len(d), n2))
check('shared public budget: every CEX.IO public client uses the same bucket', c.cex.pub_bucket is CX.PUB_BUCKET and CX.CexSpot().pub_bucket is CX.PUB_BUCKET)
check('separate private budget per key', CX.CexSpot('a', 'x').prv_bucket is not CX.CexSpot('b', 'x').prv_bucket and CX.CexSpot('a', 'y').prv_bucket is CX.CexSpot('a', 'z').prv_bucket)
# ---------------- live bot with keys: order types and margin
with MK.LK: MK.ST.update(orders={}, bal={'USD': 100., 'BTC': 0.})
bot = LB.LiveBot(home, cfg=dict(poll_sec=1), notify=lambda m: None, log=lambda *a: None); bot.save_keys(MK.KEY, MK.SECRET, 'sub1')
r = bot.test_order_types()
check('order types: Stop Limit accepted and cancelled', r['stop_limit'] is True, r['steps'])
check('order types: post-only flag accepted but marked not proven', r['post_only'] == 'accepted_unproven', r['steps'])
openo = [o for o in MK.ST['orders'].values() if o['status'] in ('NEW', 'PARTIALLY_FILLED')]
check('order types: nothing left open, nothing filled, balance unchanged', not openo and not MK.ST.get('fills') and abs(MK.ST['bal']['USD'] - 100.) < 1e-9, (openo, MK.ST.get('fills')))
check('order types: the Stop Limit carried stopPrice at twice the price, sent as StopLimit (8.0: the API spelling)', any(o.get('orderType') == 'StopLimit' and float(o['stopPrice']) > 120000 for o in MK.ST['orders'].values()))
MK.ST['post_only'] = 'reject'; r = bot.test_order_types(); MK.ST['post_only'] = None
check('order types: a refused post-only flag is reported as not supported', r['post_only'] is False and 'לא מקבלת' in [x for x in r['steps'] if x['step'].startswith('Post')][0]['detail'], r['steps'])
with MK.LK: MK.ST['bal']['USD'] = 5.
r = bot.test_order_types(); check('order types: not enough free dollars, skipped (not failed)', r['stop_limit'] is None and all(x['ok'] is None for x in r['steps']), r['steps'])
with MK.LK: MK.ST['bal']['USD'] = 100.
r = bot.test_margin_api(); check('margin API without a margin key: not checked, with the reason', r['ok'] is None and 'מפתח' in r['detail'], r)
bot.save_keys(margin_key=MK.KEY, margin_secret=MK.SECRET); MK.ST['positions'] = [{'positionId': 'p1', 'pair': 'BTC-USDT', 'side': 'short'}]
r = bot.test_margin_api(); check('margin API read-only: getPositions signed and answered (status success)', r['ok'] is True and '1' in r['detail'] and 'getPositions' in MK.ST['calls'], r)
bot.save_keys(margin_key='wrongkey000000', margin_secret='bad'); r = bot.test_margin_api()
check('margin API with a wrong key: refused, reported', r['ok'] is False, r)
bot.save_keys(margin_key=MK.KEY, margin_secret=MK.SECRET)
check('key info shows the margin key masked, never the secret', bot.key_info()['margin'].startswith(MK.KEY[:4]) and MK.SECRET not in json.dumps(bot.key_info()) and bot.key_info()['margin_secret'] is True, bot.key_info())
# ---------------- verification
n_orders = MK.ST['calls'].count('do_my_new_order'); res = VF.run(home, live=bot, ws_timeout=4, http_timeout=5)
L = {(x['group'], x['name']): x for x in res['lines']}
g = lambda grp: [x for x in res['lines'] if x['group'] == grp]
check('verify: clock lines against CEX.IO and Binance pass', L[('clock', 'שעון מול CEX.IO')]['ok'] and L[('clock', 'שעון מול Binance')]['ok'], [(x['name'], x['ok'], x['detail']) for x in g('clock')])
check('verify: every HTTP source reachable through the mock (Telegram 404 counts as reachable)', all(x['ok'] for x in g('sources') if 'WebSocket' not in x['name']), [(x['name'], x['ok'], x['detail']) for x in g('sources') if not x['ok']])
check('verify: the three WebSockets connect; Bitstamp and Binance send a first message', all(L[('sources', k)]['ok'] for k in ('Bitstamp WebSocket', 'Binance ספוט WebSocket', 'Binance חיסולים WebSocket')) and 'הודעה ראשונה' in L[('sources', 'Bitstamp WebSocket')]['detail'], [(x['name'], x['detail']) for x in g('sources') if 'WebSocket' in x['name']])
check('verify: CEX.IO public calls pass and the candle depth is measured (1 day: 7 days back is empty in the mock)', all(x['ok'] for x in g('cex')) and res['cex_candle_depth_days'] == 1, [(x['name'], x['ok'], x['detail']) for x in g('cex')])
check('verify: fee tier read from the account (0.25%)', L[('account', 'דרגת עמלה בחשבון')]['ok'] and abs(L[('account', 'דרגת עמלה בחשבון')]['fee'] - .0025) < 1e-12, L[('account', 'דרגת עמלה בחשבון')])
check('verify: the order-type results of the live page are shown', L[('account', 'Stop Limit')]['ok'] is None or L[('account', 'Stop Limit')]['ok'] is True, L[('account', 'Stop Limit')])
check('verify: margin read-only line', L[('margin', "ממשק המרג'ין החדש (getPositions, קריאה בלבד)")]['ok'] is True, g('margin'))
check('verify: saved to state/verify.json with a summary', json.load(open(f'{home}/state/verify.json'))['summary']['fail'] == res['summary']['fail'], res['summary'])
check('verify: no order was sent by the verification', MK.ST['calls'].count('do_my_new_order') == n_orders, (n_orders, MK.ST['calls'].count('do_my_new_order')))
MW.ST['down'].add('api.binance.com'); res2 = VF.run(home, live=bot, ws_timeout=3, http_timeout=4, quick=True); MW.ST['down'].discard('api.binance.com')
check('verify: a source that is down is a failed line, the rest goes on', any(x['ok'] is False for x in res2['lines'] if x['group'] == 'sources') or any(x['ok'] is None and 'Binance' in x['name'] for x in res2['lines']), [(x['name'], x['ok']) for x in res2['lines']][:6])
check('verify: never prints a key or secret', MK.SECRET not in json.dumps(res) and MK.KEY not in json.dumps(res))
shutil.rmtree(home, ignore_errors=True)
print('\nFAILED:' if fails else '\nALL PASSED', fails or ''); sys.exit(1 if fails else 0)
