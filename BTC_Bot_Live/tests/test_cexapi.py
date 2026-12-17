"""The CEX.IO client and the executor in live mode against the mock exchange (signature, endpoints, test order, a real fill)."""
import os, sys, time, json, tempfile, shutil
os.environ['BOT_CEX_PUBLIC'] = 'http://127.0.0.1:9103/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = 'http://127.0.0.1:9103/api/spot/rest'
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..', 'app')); sys.path.insert(0, here)
import mock_cex as MK, cexapi as CX, livebot as LB
MK.serve(9103); time.sleep(.3); fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
api = CX.CexSpot(MK.KEY, MK.SECRET)
check('server time', abs(api.sync_time()) < 2)
check('pairs', 'BTC-USD' in api.pairs()); t = api.ticker('BTC-USD'); check('ticker', float(t['bestBid']) > 0, t)
check('fee', abs(api.fee('BTC-USD') - .0025) < 1e-9); check('balances', float(api.balances('sub1')['USD']['balance']) == 100.)
bad = CX.CexSpot(MK.KEY, 'wrong')
try: bad.balances('sub1'); check('wrong secret rejected', False)
except CX.CexError as e: check('wrong secret rejected', e.http == 401, e)
o = api.new_order('sub1', 'x1', 'BUY', 'Limit', amount_base='0.00030000', price='35000.0', tif='GTC'); check('limit order NEW', o.get('status') == 'NEW', o)
check('open orders', any(x['clientOrderId'] == 'x1' for x in api.orders('sub1')))
api.cancel('x1'); check('cancelled', LB.RealVenue(api, 'sub1').order('x1')['status'] == 'cancelled')
o = api.new_order('sub1', 'x2', 'BUY', 'Limit', amount_base='0.00500000', price='35000.0', tif='GTC'); check('insufficient funds rejected', o.get('status') == 'REJECTED', o.get('rejectReason'))
# the executor in live mode
home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); msgs = []
bot = LB.LiveBot(home, cfg=dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01), notify=msgs.append, log=lambda *a: None)
check('live refused without keys', not bot.set_mode('live', LB.CONFIRM).get('ok'))
bot.save_keys(MK.KEY, MK.SECRET, 'sub1')
MK.ST['pub429'] = True   # the public API answers 'too many requests' all the time (7.0 failure)
r = bot.test_connection(trade=True); check('connection test passes with the public API limited', r['ok'], [(s['step'][:12], s['ok'], str(s['detail'])[:50]) for s in r['steps']][3:])
check('test order left nothing open', not [o for o in MK.ST['orders'].values() if o['status'] in ('NEW', 'PARTIALLY_FILLED')])
check('live refused without phrase', not bot.set_mode('live', 'yes').get('ok'))
bot.st['test'] = None
r = bot.set_mode('live', LB.CONFIRM); check('live mode on without a prior test', r.get('ok'), r)
p0 = MK.px(); plan = dict(t='2027-01-01 00:00', px=p0, twin=dict(value=100., capital=100., core_target=.5, decision_day='2027-01-01', bid=dict(state=0)), swing=None, short=dict(window=False))
bot.set_plan(plan); t0 = time.time()
while time.time() - t0 < 70:
    plan['px'] = MK.px(); bot.set_plan(plan); bot.step(); time.sleep(.5)
    if bot.st['core']['btc'] > 0 and not bot._chase_of('core'): break

check('core bought on the mock exchange', bot.st['core']['btc'] > 0, bot.st['core'])
bal = MK.ST['bal']; check('exchange BTC equals books', abs(bal['BTC'] - bot.st['core']['btc']) < 1e-8, (bal, bot.st['core']))
r = bot.manual_order('buy', 'market', usd=15); bot.step(); check('manual market buy', r.get('ok') and bot.st['manual']['lot'] > 0, (r, bot.st['manual']))
lot1 = bot.st['manual']['lot']; MK.external_fill('web1', 'BUY', .0002); bot.st['_ext_scan'] = 0; bot.step(); bot.step()
check('order made on the website is taken into the books (9.9.18: by the core, which manages bitcoin the bot did not buy; before: the manual lot)', abs(bot.st['manual']['lot'] - lot1 - .0002) < 1e-8 or any(abs(x['btc'] - .0002) < 1e-8 for x in bot.st.get('adopted') or []) or abs(bot.st['manual']['lot'] + bot.st['core']['btc'] - lot1 - .0002) < 1e-8, (bot.st['manual'], bot.st.get('adopted')))
r = bot.manual_order('sell', 'market', btc=.0002); bot.step(); bot.step();  check('manual sell (takes the manual lot first; 9.9.18: the website order is already with the core)', r.get('ok') and (abs(bot.st['manual']['lot'] - lot1) < 1e-8 or abs(bot.st['manual']['lot'] - max(lot1 - .0002, 0.)) < 1e-8), (r, bot.st['manual']))
bot.st['_eq_t'] = 0; bot.step(); s_ = bot.stats(); check('real stats from live fills', s_['parts'].get('manual', {}).get('buys') == 2 and s_['parts'].get('core', {}).get('buys', 0) >= 1 and s_['total']['equity'] and len(s_['equity_hist']) >= 1, {k: (v.get('buys'), v.get('sells'), v.get('realized')) for k, v in s_['parts'].items()})
check('exchange order list shows the website order', any(x['cid'] == 'web1' and not x['mine'] for x in (bot.st.get('exchange_orders') or [])))
bot.step(); check('reconcile ok', bot.st['reconcile']['ok'], bot.st['reconcile'])
MK.ST['fail'] = 10000
for _ in range(10): bot.step()
check('api failures pause', 'api' in bot.st['pauses'], bot.st['pauses'])
MK.ST['fail'] = 0; MK.ST['pub429'] = False; bot.step(); bot.step(); check('api resumes', 'api' not in bot.st['pauses'], bot.st['pauses'])
with MK.LK: MK.ST['orders']['manual1'] = dict(clientOrderId='manual1', side='BUY', amountCcy1='0.0002', price='30000', status='NEW', currency1='BTC', currency2='USD', orderType='Limit')
bot.step(); check('open order from the website adopted, no halt', 'manual1' in bot.st['orders'] and not bot.st['halts'], bot.st['halts'])
r = bot.cancel_order('manual1'); bot.step(); check('cancel from the page', r.get('ok') and bot.st['orders']['manual1']['final'], bot.st['orders']['manual1']['status'])
bot.step(); check('reconcile ok at the end', bot.st['reconcile']['ok'], bot.st['reconcile'])
r = bot.set_mode('off'); check('mode off', r.get('ok'))
st = json.dumps(bot.st) + open(f'{home}/state/live/journal.csv').read()
check('secret never stored in state or journal', MK.SECRET not in st and MK.KEY not in st)
check('keys file holds the secret only', MK.SECRET in open(f'{home}/secrets/cex_keys.json').read())
print('calls:', len(MK.ST['calls'])); print('RESULT', 'ALL PASS' if not fails else f'{len(fails)} FAIL: {fails}'); shutil.rmtree(home)
