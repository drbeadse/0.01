"""7.6: the recorder — per-second aggregation, book measures, gzip files per day, retention, CEX.IO polling, and the Binance
streams over a real local WebSocket server (the message formats of the Binance documentation)."""
import asyncio, gzip, json, os, shutil, sys, tempfile, threading, time
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..', 'app'))
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))

home = tempfile.mkdtemp(prefix='rec_'); T = [1767225600.]          # 2026-01-01 00:00:00 UTC
import recorder as R
r = R.Recorder(home, cfg=dict(record_budget_gb=20), clock=lambda: T[0], start_threads=False)

# ---- per-second aggregation
for ts, p, a, s in [(T[0] + .1, 100., 1., 1), (T[0] + .5, 102., .5, -1), (T[0] + .9, 99., .25, 1), (T[0] + 1.2, 101., 2., -1)]:
    r.on_trade('bitstamp', ts, p, a, s, now=ts + .05)
c0 = r.buf['bitstamp']['trades1s']
check('second 0 closed when second 1 starts', len(c0) == 1, c0)
row = c0[0]
check('o,h,l,c of second 0', row[1:5] == [100., 102., 99., 99.], row)
check('volume, buy and sell of second 0', abs(row[5] - 1.75) < 1e-12 and abs(row[6] - 1.25) < 1e-12 and abs(row[7] - .5) < 1e-12 and row[8] == 3, row)
check('receive delay kept (50 ms)', row[9] == 50, row)
r.on_trade('bitstamp', T[0] + .3, 105., 1., 1, now=T[0] + 1.3)
check('a late trade for an older second is dropped, the open second is untouched', r.sec['bitstamp']['n'] == 1 and r.sec['bitstamp']['h'] == 101., r.sec['bitstamp'])

# ---- book measures
bids = [['100', '1'], ['99.95', '2'], ['99.6', '3'], ['99.2', '4'], ['98.0', '5'], ['97', '9']]
asks = [['100.1', '0.5'], ['100.2', '1'], ['100.5', '2'], ['101', '3'], ['102', '4']]
m = R.book_metrics(bids, asks); mid = 100.05
check('best bid / ask / spread', m['bid'] == 100. and m['ask'] == 100.1 and abs(m['spread_bp'] - .1 / mid * 1e4) < 1e-9, m)
check('depth within 0.1% (bid >= 99.95, ask <= 100.15)', m['bid_d10'] == 3. and m['ask_d10'] == .5, (m['bid_d10'], m['ask_d10']))
check('depth within 0.5% (bid >= 99.55, ask <= 100.55)', m['bid_d50'] == 6. and m['ask_d50'] == 3.5, (m['bid_d50'], m['ask_d50']))
check('depth within 1% (bid >= 99.05, ask <= 101.05)', m['bid_d100'] == 10. and m['ask_d100'] == 6.5, (m['bid_d100'], m['ask_d100']))
check('imbalance = (6 - 3.5) / 9.5', abs(m['imb50'] - 2.5 / 9.5) < 1e-12, m['imb50'])
check('top five levels sorted', m['b1'] == 100. and m['b5'] == 98. and m['a1'] == 100.1 and m['aq5'] == 4., [m[f'b{i}'] for i in range(1, 6)])
check('crossed or empty book refused', R.book_metrics([['101', '1']], [['100', '1']]) is None and R.book_metrics([], asks) is None)
r.on_book('bitstamp', bids, asks, ts=T[0] + 2, now=T[0] + 2)
r.on_book('bitstamp', bids, asks, ts=T[0] + 5, now=T[0] + 5)
r.on_book('bitstamp', bids, asks, ts=T[0] + 11, now=T[0] + 11)
check('one book row per 10 seconds', len(r.buf['bitstamp']['book10s']) == 2, len(r.buf['bitstamp']['book10s']))

# ---- liquidations
r.on_liq(int((T[0] + 3) * 1000), 'SELL', 90000., .5, now=T[0] + 3.2)
check('liquidation row with dollar size', r.buf['liq']['liq'][0][1:] == ['SELL', 90000., .5, 45000.], r.buf['liq']['liq'])

# ---- flush to disk, day split, header once
T[0] += 20; n = r.flush(); f = f'{home}/data/record/bitstamp/2026-01-01_trades1s.csv.gz'
rows = gzip.open(f, 'rt').read().splitlines()
check('flush writes the closed seconds (2) with a header', n >= 2 and rows[0] == R.TR_COLS and len(rows) == 3, rows)
bk = gzip.open(f'{home}/data/record/bitstamp/2026-01-01_book10s.csv.gz', 'rt').read().splitlines()
check('book file has the full column list', bk[0] == R.BK_COLS and len(bk[1].split(',')) == len(R.BK_COLS.split(',')), bk[:2])
check('liquidation file written', os.path.exists(f'{home}/data/record/liq/2026-01-01_liq.csv.gz'))
r.on_trade('bitstamp', T[0] + 86400 - 25, 100., 1., 1, now=T[0] + 86400 - 25)       # 23:59:55 next day... the same day's last seconds
r.on_trade('bitstamp', T[0] + 86400 - 18, 101., 1., 1, now=T[0] + 86400 - 18)       # next calendar day (00:00:02)
T[0] += 86400; r.flush(close_open=True)
rows = gzip.open(f, 'rt').read().splitlines()
check('second flush appends without a second header', rows.count(R.TR_COLS) == 1 and len(rows) == 4, rows)
check('a second after midnight goes to the next day file', os.path.exists(f'{home}/data/record/bitstamp/2026-01-02_trades1s.csv.gz'))

# ---- retention: budget tiny, keeps today
for d in ('2025-12-29', '2025-12-30', '2025-12-31'):
    with gzip.open(f'{home}/data/record/binance/{d}_trades1s.csv.gz', 'wt') as g: g.write('x' * 10 + os.urandom(200000).hex())
r.cfg['record_budget_gb'] = 0.0004
gone = r.retention(now=T[0])
left = sorted(os.listdir(f'{home}/data/record/binance'))
check('retention deletes the oldest whole days first', gone[:1] == ['2025-12-29'] and '2025-12-29_trades1s.csv.gz' not in left, (gone, left))
r.cfg['record_budget_gb'] = 0.
gone = r.retention(now=T[0]); today = time.strftime('%Y-%m-%d', time.gmtime(T[0]))
check('retention never deletes today', any(x.startswith(today) for x in os.listdir(f'{home}/data/record/bitstamp')), (gone, os.listdir(f'{home}/data/record/bitstamp')))
r.cfg['record_budget_gb'] = 20

# ---- CEX.IO polling with a fake public client
class FakeCex:
    def __init__(self): self.calls = []; self.k = 0
    def pub(self, action, params=None):
        self.calls.append((action, dict(params or {})))
        if action == 'get_order_book': return {'timestamp': int(T[0] * 1000), 'bids': [['100', '1']], 'asks': [['100.2', '1']]}
        if action == 'get_trade_history':
            self.k += 1; base = time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(T[0]))
            t1 = dict(tradeId='a1', dateISO=base + '.100Z', side='BUY', price='100.1', amount='0.1'); t2 = dict(tradeId='a2', dateISO=base + '.400Z', side='SELL', price='100.0', amount='0.2')
            return {'pageSize': 1000, 'trades': [t2, t1] if self.k == 1 else [t2, t1, dict(tradeId='a3', dateISO=base + '.700Z', side='BUY', price='100.2', amount='0.3')]}
        return {}
fc = FakeCex(); r2 = R.Recorder(tempfile.mkdtemp(prefix='rec2_'), clock=lambda: T[0], cex_public=fc, start_threads=False)
r2.cex_once(now=T[0]); r2.cex_once(now=T[0] + 1)
c = r2.sec['cex']
check('CEX.IO trades counted once each (a1,a2 then only a3)', c['n'] == 3 and abs(c['v'] - .6) < 1e-12 and abs(c['buy'] - .4) < 1e-12 and abs(c['sell'] - .2) < 1e-12, c)
check('second poll asks from the last seen time', fc.calls[-1][1].get('fromDateISO', '').startswith(time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(T[0]))), fc.calls[-1])
check('CEX.IO book measured', r2.book_now.get('cex', {}).get('bid') == 100.0, r2.book_now)
check('CEX.IO marked connected', r2.st['cex'].view(T[0])['state'] == 'מחובר')

# ---- Binance streams over a real local WebSocket server
import websockets
async def serve_binance(ws):
    now = int(time.time() * 1000)
    for i in range(30):
        await ws.send(json.dumps({'stream': 'btcusdt@aggTrade', 'data': {'e': 'aggTrade', 'E': now + i * 50, 's': 'BTCUSDT', 'a': 100 + i, 'p': f'{90000 + i:.2f}', 'q': '0.01', 'f': 1, 'l': 1, 'T': now - 2000 + i * 100, 'm': i % 2 == 0}}))
    await ws.send(json.dumps({'stream': 'btcusdt@depth20', 'data': {'lastUpdateId': 1, 'bids': [['90000.00', '1.5'], ['89990.00', '2']], 'asks': [['90001.00', '1'], ['90010.00', '3']]}}))
    await asyncio.sleep(3)
# the files below bear the day of their records, and the mock's trades are two seconds old: a run that would write them around midnight (UTC) goes on just after it
_left = 86400 - (time.time() - 5) % 86400
if _left < 50: time.sleep(_left)
LIQ_T = int(time.time() * 1000) + 2000
async def serve_liq(ws):
    now = LIQ_T                                       # the same event again after a reconnect must be kept once
    await ws.send(json.dumps({'e': 'forceOrder', 'E': now, 'o': {'s': 'BTCUSDT', 'S': 'SELL', 'o': 'LIMIT', 'f': 'IOC', 'q': '0.014', 'p': '89000', 'ap': '89100', 'X': 'FILLED', 'l': '0.014', 'z': '0.014', 'T': now}}))
    await asyncio.sleep(3)
async def boot(port_box):
    s1 = await websockets.serve(serve_binance, '127.0.0.1', 0); s2 = await websockets.serve(serve_liq, '127.0.0.1', 0)
    port_box += [list(s1.sockets)[0].getsockname()[1], list(s2.sockets)[0].getsockname()[1]]
    await asyncio.sleep(8)
pb = []; th = threading.Thread(target=lambda: asyncio.run(boot(pb)), daemon=True); th.start()
while len(pb) < 2: time.sleep(.05)
R.BIN_WS = R.BIN_WS2 = f'ws://127.0.0.1:{pb[0]}/stream?streams=btcusdt@aggTrade/btcusdt@depth20'; R.LIQ_WS = f'ws://127.0.0.1:{pb[1]}/ws/btcusdt@forceOrder'
h3 = tempfile.mkdtemp(prefix='rec3_'); r3 = R.Recorder(h3, cfg=dict(record_cex=False), start_threads=True)
time.sleep(4.5); r3.flush(close_open=True)
v = r3.view(); sb = {x['name']: x for x in v['streams']}
day = time.strftime('%Y-%m-%d', time.gmtime())
tr = gzip.open(f'{h3}/data/record/binance/{day}_trades1s.csv.gz', 'rt').read().splitlines()
tot = sum(float(x.split(',')[5]) for x in tr[1:]); buy = sum(float(x.split(',')[6]) for x in tr[1:]); sell = sum(float(x.split(',')[7]) for x in tr[1:])
check('Binance aggTrade: all 30 trades recorded by second (0.30 BTC)', abs(tot - .30) < 1e-9, (len(tr), tot))
check('Binance side: m=true is a seller taking the bid (15 sells, 15 buys)', abs(buy - .15) < 1e-9 and abs(sell - .15) < 1e-9, (buy, sell))
check('Binance receive delay about 2 s at the first trade', 1000 <= float(tr[1].split(',')[9]) <= 6000, tr[1])
check('Binance top-20 book measured', abs((r3.book_now.get('binance') or {}).get('bid', 0) - 90000.) < 1e-9 and (r3.book_now['binance']['bid_d50']) == 3.5, r3.book_now.get('binance'))
lq = gzip.open(f'{h3}/data/record/liq/{day}_liq.csv.gz', 'rt').read().splitlines()
check('Binance futures liquidation recorded (SELL 0.014 at the average 89100)', len(lq) == 2 and lq[1].split(',')[1:4] == ['SELL', '89100', '0.014'], lq)
check('health view lists the four streams with state', set(sb) == set(R.STREAMS) and sb['binance']['state'] == 'מחובר' and sb['cex']['state'] == 'כבוי' and sb['liq']['total'] == 1, sb)
check('view has storage, days and per-day size', v['days_kept'] >= 1 and v['budget_gb'] == 20 and isinstance(v['size_gb'], float), {k: v[k] for k in ('days_kept', 'size_gb', 'mb_per_day')})
r3.stop = True

# ---- a dead endpoint: reconnect counting and backoff, no crash
R.BIN_WS = R.BIN_WS2 = 'ws://127.0.0.1:9/stream'; R.LIQ_WS = 'ws://127.0.0.1:9/ws'
h4 = tempfile.mkdtemp(prefix='rec4_'); r4 = R.Recorder(h4, cfg=dict(record_cex=False), start_threads=True); time.sleep(3.5)
s4 = {x['name']: x for x in r4.view()['streams']}
check('unreachable stream marked disconnected with retries, the program goes on', s4['binance']['state'] == 'מנותק' and s4['binance']['reconnects'] >= 1 and s4['binance']['error'], s4['binance'])
r4.stop = True
check('record off: nothing is kept', (lambda q: (q.on_trade('bitstamp', T[0], 1., 1., 1), q.sec == {})[1])(R.Recorder(tempfile.mkdtemp(), cfg=dict(record=False), start_threads=False)))
for d in (home, r2.home, h3, h4): shutil.rmtree(d, ignore_errors=True)
print('\nFAILED:' if fails else '\nALL PASSED', fails or '')
sys.exit(1 if fails else 0)
