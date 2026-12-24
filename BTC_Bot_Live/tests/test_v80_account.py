"""8.0: the real-account fixes against the mock CEX.IO (which now enforces the documented candle and order-type rules):
candles without the refused limit, StopLimit spelling (and the fallback), deposits and withdrawals (live detection and the
reconstruction of an old deposit from a 7.6 value log), money held by orders on other pairs, cancelling such an
order only with a confirmation, the core gap below the 10$ minimum, the reason shown when "resume" cannot trade, the fee model."""
import os, sys, time, json, tempfile, shutil, csv
os.environ['BOT_CEX_PUBLIC'] = 'http://127.0.0.1:9181/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = 'http://127.0.0.1:9181/api/spot/rest'
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..', 'app')); sys.path.insert(0, here)
import mock_cex as MK, cexapi as CX, livebot as LB
MK.serve(9181); time.sleep(.3); fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
def reset(usd=100., btc=0.):
    with MK.LK: MK.ST.update(orders={}, sent=[], bal={'USD': usd, 'BTC': btc}, foreign=[], do429=0, only_spaced=False, strict_types=True, candle_422=0, type_refused=0)
def newbot():
    home = tempfile.mkdtemp(); os.makedirs(f'{home}/state')
    b = LB.LiveBot(home, cfg=dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01), notify=lambda m: None, log=lambda *a: None)
    return b, home

# ---- 1. candles: the documented rule
reset(); cx = CX.CexSpot()
now = int(time.time() // 60 * 60) - 3600
r = cx.candles('BTC-USD', 'bestBid', now * 1000, (now + 600) * 1000, limit=10)
check('candles: both ends, no limit sent, 11 closed minutes returned', len(r) == 11 and MK.ST['candle_422'] == 0, (len(r), MK.ST['candle_422']))
try: cx.pub('get_candles', {'pair': 'BTC-USD', 'resolution': '1m', 'dataType': 'bestBid', 'fromISO': now * 1000, 'toISO': (now + 600) * 1000, 'limit': 10}); bad = None
except CX.CexError as e: bad = e
check('candles: the 7.9 request (fromISO + toISO + limit) is what the server refuses with 422', bad is not None and bad.http == 422, bad)
r1 = cx.candles('BTC-USD', 'bestAsk', now * 1000, None, limit=5)
check('candles: one end + limit works (the other documented form)', len(r1) == 5, len(r1))

# ---- 2. StopLimit spelling
reset(); bot, home = newbot(); bot.save_keys(MK.KEY, MK.SECRET, 'sub1')
api = CX.CexSpot(MK.KEY, MK.SECRET)
d = api.new_order('sub1', 'blsl1', 'BUY', 'Stop Limit', amount_base='0.00020000', price='150000.0', extra={'stopPrice': '150000.0'})
check('StopLimit: sent as the API spells it, accepted', MK.ST['orders']['blsl1']['orderType'] == 'StopLimit' and MK.ST['type_refused'] == 0, MK.ST['orders']['blsl1'].get('orderType'))
reset(); MK.ST.update(only_spaced=True, strict_types=False); api2 = CX.CexSpot(MK.KEY, MK.SECRET)
d = api2.new_order('sub1', 'blsl2', 'BUY', 'Stop Limit', amount_base='0.00020000', price='150000.0', extra={'stopPrice': '150000.0'})
check('StopLimit: a server that wants "Stop Limit" gets it after one refusal, and it is remembered', MK.ST['orders']['blsl2']['orderType'] == 'Stop Limit' and api2.stop_type == 'Stop Limit' and MK.ST['type_refused'] == 1, (api2.stop_type, MK.ST['type_refused']))
api2.new_order('sub1', 'blsl3', 'BUY', 'Stop Limit', amount_base='0.00020000', price='150000.0', extra={'stopPrice': '150000.0'})
check('StopLimit: the next order goes straight with the remembered spelling', MK.ST['type_refused'] == 1)
MK.ST.update(only_spaced=False, strict_types=True); r = bot.test_order_types()
check('order-type test on the live page still passes', r.get('stop_limit') is True, r.get('steps'))

# ---- 3. flows: the rule, and an old deposit from a 7.6 value log
check('flow rule: a fill (USD down, BTC up by the same value less the fee) is not a flow', LB.LiveBot.flow_of(100., 0., 89.975, 10. / 70000, 70000., 100.) == 0.)
check('flow rule: +25$ with no fill is a deposit of 25.00', LB.LiveBot.flow_of(40., .0003, 65., .0003, 70000., 86.) == 25.)
check('flow rule: 0.30$ noise is not a flow', LB.LiveBot.flow_of(40., 0., 40.3, 0., 70000., 60.) == 0.)
eq_rows = [('t', 'equity', 'usd', 'btc', 'price', 'start_equity')]
src = '/tmp/ux/z/files/state/live/equity.csv'
def deposit_of(rows):
    """what the file itself says: the largest rise of the dollars between two rows while the bitcoin stayed, and its time (UTC)"""
    B_ = [(float(r[0]), float(r[2]), float(r[3])) for r in rows[1:]]; D_ = [(b[1] - a[1], b[0]) for a, b in zip(B_, B_[1:]) if a[2] == b[2]]; d_, t_ = max(D_)
    return round(d_, 2), time.strftime('%Y-%m-%d %H:%M', time.gmtime(t_))
if os.path.exists(src):
    rows = list(csv.reader(open(src))); DEP, DEP_T = deposit_of(rows)
    home2 = tempfile.mkdtemp(); os.makedirs(f'{home2}/state/live')
    shutil.copy(src, f'{home2}/state/live/equity.csv')
    st76 = json.load(open('/tmp/ux/z/files/state/live/state.json'))
    st76['mode'] = 'off'; json.dump(st76, open(f'{home2}/state/live/state.json', 'w'))
    b2 = LB.LiveBot(home2, notify=lambda m: None, log=lambda *a: None)
    found = b2.st['flows']; again = b2.reconstruct_flows()          # 8.0: done at load already; a second pass adds nothing
    check('7.6 log: a second reconstruction adds nothing (no double count)', again == [] and len(b2.st['flows']) == 1)
    check('7.6 log: exactly one flow found at load, the deposit the log shows, at its time', len(found) == 1 and abs(found[0]['usd'] - DEP) < .011 and found[0]['when'] == DEP_T and found[0]['kind'] == 'הפקדה', found)
    last = rows[-1]; b2.last_bal = {'USD': dict(total=float(last[2]), hold=0.), 'BTC': dict(total=float(last[3]), hold=0.)}; b2.last_quote = dict(bid=float(last[4]), ask=float(last[4]), mid=float(last[4]))
    tot = b2.stats()['total']
    check('7.6 log: profit without the deposit is about 0% (7.6 showed the deposit as profit)', abs(tot['pnl_pct']) < .5 and abs(tot['net_flows'] - DEP) < .011, tot)
    check('7.6 log: the twin capital = start + deposit', abs(b2.capital() - (st76['start_equity'] + DEP)) < .02, b2.capital())
    shutil.rmtree(home2, ignore_errors=True)
else: print('SKIP 7.6 reconstruction: the 7.6 value log is a file of the developer\'s computer (/tmp/ux), not part of the package')   # 9.9.2: was a FAIL on every other computer

# live detection on the mock
reset(100.); bot, home = newbot(); bot.save_keys(MK.KEY, MK.SECRET, 'sub1')
r = bot.set_mode('live', LB.CONFIRM); t_ = getattr(bot, '_test_thread', None); (t_.join(30) if t_ else None)
check('live mode on the mock', r.get('ok'), r)
bot.step(); n0 = len(bot.st['flows'])
with MK.LK: MK.ST['bal']['USD'] += 25.
bot._bal_t = 0; bot.step(); bot._bal_t = 0; bot.step()      # 9.9.3 (safety.flow_known_fills): a flow is recorded when a second balance read agrees
check('live: a 25$ transfer into the sub-account is recorded as a deposit', len(bot.st['flows']) == n0 + 1 and bot.st['flows'][-1]['usd'] == 25. and bot.st['flows'][-1]['how'] == 'זוהתה מהיתרה', bot.st['flows'][-1:])
st_ = bot.status; check('live: the page shows profit without the deposit', st_.get('net_flows') == 25. and abs(st_.get('pnl_pct') or 0) < .5, (st_.get('net_flows'), st_.get('pnl_pct')))
with MK.LK: MK.ST['bal']['USD'] -= 10.
bot._bal_t = 0; bot.step(); bot._bal_t = 0; bot.step()
check('live: a 10$ withdrawal is recorded as a withdrawal', bot.st['flows'][-1]['usd'] == -10. and bot.st['flows'][-1]['kind'] == 'משיכה', bot.st['flows'][-1:])
r = bot.add_flow(-3.5, '2026-11-14 08:00', 'עמלת העברה'); check('manual flow entry', r['ok'] and bot.net_flows() == 11.5, (r, bot.net_flows()))
r = bot.remove_flow(r['flow']['id']); check('manual flow removal', r['ok'] and bot.net_flows() == 15.)

# ---- 4. held money: an order on another pair
with MK.LK: MK.ST['foreign'] = [dict(clientOrderId='web_xrp_1', orderId='9001', pair='XRP-USD', currency1='XRP', currency2='USD', side='BUY', orderType='Limit', status='NEW', amountCcy1='80', requestedAmountCcy1='80', price='0.5', executedAmountCcy1='0')]
bot._bal_t = 0; bot.st['holds'] = None; bot.step()
h = bot.st['holds'] or {}
check('holds: the XRP-USD order is listed with the 40$ it holds (7.x asked only for BTC-USD)', any(x['pair'] == 'XRP-USD' and abs(x['held_usd'] - 40.) < .01 and not x['mine'] for x in h.get('orders', [])), h)
check('holds: the held dollars are explained (nothing unexplained) and the free dollars exclude them', h.get('unexplained_usd', 9) < .5 and abs(h.get('free_usd', 0) - (MK.ST['bal']['USD'] - h['usd_hold'])) < .01, h)
check('holds: a warning event names the other pair', any('XRP-USD' in e['text'] for e in bot.st['events']), [e['text'] for e in bot.st['events'][-3:]])
r = bot.cancel_foreign('9001', confirm=False); check('cancel of a foreign order without confirmation is refused', not r['ok'])
r = bot.cancel_foreign('web_xrp_1', confirm=True); check('cancel with confirmation reaches the exchange', r['ok'] and MK.ST['foreign'][0]['status'] == 'CANCELLED', (r, MK.ST['foreign'][0]['status']))

# ---- 5. the core gap below the minimum (paper venue, scripted)
T = [1_800_000_000.]; P = [70000.]
def clock(): return T[0]
def quote(): p = P[0]; return dict(bid=p - 5, ask=p + 5, last=p, t=T[0])
h3 = tempfile.mkdtemp(); os.makedirs(f'{h3}/state')
b3 = LB.LiveBot(h3, cfg=dict(poll_sec=1, safety=dict(core_v006=False)), notify=lambda m: None, clock=clock, sim_quote=quote, log=lambda *a: None)      # V0.06: the rounding to one minimum order of 8.0 (the band of V0.06 is tested in test_v006_money)
b3.set_mode('shadow', usd=60.)
iso = lambda t: time.strftime('%Y-%m-%d %H:%M:%S+00:00', time.gmtime(t))
plan = dict(t=iso(T[0]), px=P[0], twin=dict(value=60., capital=60., core_target=.05, decision_day='2027-01-15', bid=dict(state=0)), swing=None, short=dict(window=False))
b3.set_plan(plan); T[0] += 10; b3.step()
c = b3.st['core']
check('core gap 3$ (5% of 60$): no order, the gap is kept with its reason', b3._chase_of('core') is None and abs((c.get('gap_usd') or 0) - 3.) < .2 and 'נצבר' in (c.get('gap_why') or ''), c)
plan['twin'].update(core_target=.12, decision_day='2027-01-16'); b3.set_plan(plan); T[0] += 10; b3.step()
ch = b3._chase_of('core')
check('core gap 7.2$ (above half the minimum): one minimum-size buy is sent', ch is not None and abs(ch['qty'] * P[0] - 10.2) < .6, ch)

# ---- 6. resume tells why, the fee model
reset(); b4, h4 = newbot()
r = b4.resume(); check('resume with no keys: refused with the reason (7.9 said "resumed" five times)', not r['ok'] and 'אין מפתחות' in r['error'], r)
b4.save_keys(MK.KEY, MK.SECRET, 'sub1'); r = b4.resume(); check('resume with keys but mode off: says the mode is off', not r['ok'] and 'כבוי' in r['error'], r)
check('the page gets the same reason', 'כבוי' in (b4.not_trading_reason() or ''))
st = dict(fees=[.0025, .0025], costs=[dict(mode='live', fee_rate=.0015), dict(mode='live', fee_rate=.0016), dict(mode='live', fee_rate=.0015), dict(mode='shadow', fee_rate=.0001)])
fm = LB.fee_model_from(st); check('fee model: the median of real fills wins over the declared fee', fm['rate'] == .0015 and fm['fills'] == 3 and fm['source'] == 'מילויים אמיתיים', fm)
check('fee model: with no fills, the declared fee; with nothing, 0.25%', LB.fee_model_from(dict(fees=[.002, .003]))['rate'] == .002 and LB.fee_model_from({})['rate'] == .0025)
# ---- 7. after an upgrade or a move: the deposit is reconstructed at load, and the account can continue from its old start
import upgrade as U
if os.path.exists('/tmp/ux/z/files/state/live/equity.csv'):
    reset(100.); h5 = tempfile.mkdtemp(); os.makedirs(f'{h5}/state/live'); shutil.copy('/tmp/ux/z/files/state/live/equity.csv', f'{h5}/state/live/equity.csv')
    json.dump(json.load(open('/tmp/ux/z/files/state/live/state.json')), open(f'{h5}/state/live/state.json', 'w')); U.turn_live_off(f'{h5}/state')
    b5 = LB.LiveBot(h5, notify=lambda m: None, log=lambda *a: None)
    ST76 = json.load(open('/tmp/ux/z/files/state/live/state.json')); DEP = deposit_of(list(csv.reader(open('/tmp/ux/z/files/state/live/equity.csv'))))[0]
    check('after a move: trading off, the old deposit already listed, "continue" offered', b5.st['mode'] == 'off' and len(b5.st['flows']) == 1 and abs(b5.st['flows'][0]['usd'] - DEP) < .011 and b5.st.get('resume_live'), (b5.st['mode'], b5.st['flows']))
    b5.save_keys(MK.KEY, MK.SECRET, 'sub1'); r = b5.set_mode('live', LB.CONFIRM, keep_history=True); t_ = getattr(b5, '_test_thread', None); (t_.join(30) if t_ else None)
    check('continue: same start value and date as 7.6', r['ok'] and abs(b5.st['start_equity'] - ST76['start_equity']) < .01 and int(b5.st['started_at']) == int(ST76['started_at']), b5.st.get('start_equity'))
    check('continue: money that moved while trading was off is recorded as a flow', len(b5.st['flows']) == 2 and b5.st['flows'][-1]['how'] == 'נמצאה בהמשך אחרי הפסקה', b5.st['flows'])
    shutil.rmtree(h5, ignore_errors=True)
for hh in (home, h3, h4): shutil.rmtree(hh, ignore_errors=True)
print('\nALL PASSED' if not fails else f'\nFAILED {len(fails)}: {fails}'); sys.exit(1 if fails else 0)
