"""8.1: the range-harvest sleeve in real money against the mock CEX.IO: resting buy at the ladder level, a lot from the real fill,
its sell resting at the target, the next level, the books (reconcile, the core does not use the sleeve's money), the confirmations,
the loss cap, the gate, pause/off with open lots, sell-all, and the shadow ladder that sends nothing."""
import os, sys, time, json, tempfile
os.environ['BOT_CEX_PUBLIC'] = 'http://127.0.0.1:9183/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = 'http://127.0.0.1:9183/api/spot/rest'
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..', 'app')); sys.path.insert(0, here)
import mock_cex as MK, cexapi as CX, livebot as LB
MK.serve(9183); time.sleep(.3); fails = []; R = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); R.append(dict(name=n, ok=bool(c))); (None if c else fails.append(n))
def reset(usd=200., btc=0., px=70000.):
    with MK.LK: MK.ST.update(orders={}, sent=[], bal={'USD': usd, 'BTC': btc}, foreign=[], do429=0, only_spaced=False, strict_types=True, candle_422=0, type_refused=0, px_fix=px)
BOTS = []; GATE = [True]
def setpx(p):
    with MK.LK: MK.ST['px_fix'] = p
    for b_ in BOTS: b_.set_plan(dict(PLAN, px=p, harvest=dict(PLAN['harvest'], gate=GATE[0])))       # Bitstamp moves with CEX.IO (no price-check pause)
def steps(bot, n=2):
    for _ in range(n): bot._bal_t = 0; bot.step(); time.sleep(.05)
PLAN = dict(t='x', px=70000., harvest=dict(vol=.02, gate=True, k=1., m=2., widen=1.))
reset(); home = tempfile.mkdtemp(); os.makedirs(f'{home}/state')
bot = LB.LiveBot(home, cfg=dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01), notify=lambda m: None, log=lambda *a: None); bot.save_keys(MK.KEY, MK.SECRET, 'sub1'); BOTS.append(bot)
r = bot.set_harvest(mode='real', budget=60., confirm=LB.HV_CONFIRM); check('real needs the account in live mode first', not r['ok'] and 'כסף אמיתי' in r['error'], r)
r = bot.set_mode('live', LB.CONFIRM); t_ = getattr(bot, '_test_thread', None); (t_.join(30) if t_ else None); check('account live on the mock', r.get('ok'), r)
bot.set_plan(dict(PLAN)); steps(bot, 1)
r = bot.set_harvest(mode='real', budget=60.); check('real needs the typed phrase', not r['ok'] and r.get('need_confirm') == LB.HV_CONFIRM, r)
r = bot.set_harvest(mode='real', budget=500., confirm=LB.HV_CONFIRM); check('a budget above the free dollars is refused', not r['ok'], r)
r = bot.set_harvest(budget=60.); r = bot.set_harvest(mode='real', confirm=LB.HV_CONFIRM); check('real with a 60$ budget and the phrase', r['ok'] and r['harvest']['mode'] == 'real', r.get('error'))
steps(bot, 2); h = bot.status['harvest']; o = [x for x in MK.ST['orders'].values() if x['clientOrderId'].startswith('blha')]
check('a resting buy at the first level (2% under the anchor 70000)', len(o) == 1 and o[0]['side'] == 'BUY' and abs(float(o[0]['price']) - 68600.) < .2, [(x['side'], x['price'], x['amountCcy1']) for x in o])
N = h['real']['n_allowed']; check('lots: 60$ with a 10$ minimum allows 5 lots of 12$', N == 5 and abs(h['real']['next_size'] - 12.) < .01, (N, h['real']['next_size']))
check('the core does not count the sleeve money', abs(bot.eq_used(bot.last_quote) - (bot.equity(bot.last_quote) - 60.)) < .05, (bot.eq_used(bot.last_quote), bot.equity(bot.last_quote)))
check('other sleeves do not see its unspent cash', bot.free_usd() < bot.free_usd(exclude='harvest') + 1e-9 and bot.free_usd() <= 200 - 60 + .01, (bot.free_usd(), bot.free_usd(exclude='harvest')))
setpx(68500.); steps(bot, 3); h = bot.status['harvest']; lots = h['real']['lots']
check('price trades through the level: one lot from the real fill', len(lots) == 1 and abs(lots[0]['ent'] - 68600.) < .2, lots)
so = [x for x in MK.ST['orders'].values() if x['clientOrderId'].startswith('blha') and x['side'] == 'SELL' and x['status'] == 'NEW']
check('its sell rests at the target +4% (2 x vol)', len(so) == 1 and abs(float(so[0]['price']) - 68600 * 1.04) < 1, [(x['price'], x['amountCcy1']) for x in so])
bo = [x for x in MK.ST['orders'].values() if x['clientOrderId'].startswith('blha') and x['side'] == 'BUY' and x['status'] == 'NEW']
check('the next buy rests 2% under the lot', len(bo) == 1 and abs(float(bo[0]['price']) - 68600 * .98) < 1, [(x['price']) for x in bo])
check('books match the exchange (no balance halt)', bot.st['reconcile']['ok'] and not bot.st['halts'], bot.st['reconcile'])
setpx(71400.); steps(bot, 3); h = bot.status['harvest']
check('target reached: the lot is sold, profit after both fees', len(h['real']['lots']) == 0 and h['real']['closed'] and h['real']['closed'][0]['pnl'] > 3.4, h['real']['closed'][:1])
check('the sleeve cash grew', h['real']['cash'] > 60., h['real']['cash'])
setpx(71400.); steps(bot, 2); bo = [x for x in MK.ST['orders'].values() if x['clientOrderId'].startswith('blha') and x['side'] == 'BUY' and x['status'] == 'NEW']
check('flat again: the anchor follows the high, a new resting buy 2% under 71400', len(bo) == 1 and abs(float(bo[0]['price']) - 71400 * .98) < 1, [x['price'] for x in bo])
bot.st['pauses']['test'] = 'בדיקה'; steps(bot, 2); bo2 = [x for x in MK.ST['orders'].values() if x['clientOrderId'].startswith('blha') and x['side'] == 'BUY' and x['status'] == 'NEW']
check('a pause keeps the resting buy (8.0 guard pauses must not cancel the ladder in a fast fall)', len(bo2) == 1 and 'השהיה' in (bot.status['harvest']['no_buy'] or ''), (len(bo2), bot.status['harvest']['no_buy']))
bot.st['pauses'].pop('test', None); steps(bot, 1)
GATE[0] = False; setpx(71400.); steps(bot, 3)
bo = [x for x in MK.ST['orders'].values() if x['clientOrderId'].startswith('blha') and x['side'] == 'BUY' and x['status'] == 'NEW']
check('gate closed: the resting buy is cancelled, reason shown', not bo and bot.status['harvest']['no_buy'] == 'השער היומי סגור', bot.status['harvest']['no_buy'])
GATE[0] = True; setpx(71400.); steps(bot, 2); setpx(69900.); steps(bot, 3)
check('a second lot after the gate opens', len(bot.status['harvest']['real']['lots']) == 1, bot.status['harvest']['real']['lots'])
r = bot.set_harvest(mode='off'); check('off with an open lot becomes paused (the lot keeps its sell)', r['ok'] and r['harvest']['mode'] == 'paused', r['harvest']['mode'])
steps(bot, 2); so = [x for x in MK.ST['orders'].values() if x['clientOrderId'].startswith('blha') and x['side'] == 'SELL' and x['status'] == 'NEW']; bo = [x for x in MK.ST['orders'].values() if x['clientOrderId'].startswith('blha') and x['side'] == 'BUY' and x['status'] == 'NEW']
check('paused: sell stays, no buy', len(so) == 1 and not bo, (len(so), len(bo)))
r = bot.hv_sell_all('x'); check('sell-all needs the word', not r['ok'])
r = bot.hv_sell_all('מכור'); steps(bot, 4); check('sell-all: the lot is sold at the market', r['ok'] and not bot.status['harvest']['real']['lots'], bot.status['harvest']['real']['lots'])
# loss cap
bot.curves = None; r = bot.set_harvest(mode='real', max_loss_pct=5.); steps(bot, 2); setpx(68000.); steps(bot, 3); setpx(67000.); steps(bot, 3); setpx(66000.); steps(bot, 3); setpx(65000.); steps(bot, 3); setpx(64000.); steps(bot, 3); setpx(58000.); steps(bot, 3)
check('loss cap: below the floor no new buys, with the reason', bool(bot.status['harvest']['stop_buys']) and bot.status['harvest']['no_buy'] == 'תקרת ההפסד', (bot.status['harvest']['stop_buys'], bot.status['harvest']['no_buy']))
# shadow: paper lots, nothing sent
reset(px=70000.); home2 = tempfile.mkdtemp(); os.makedirs(f'{home2}/state')
b2 = LB.LiveBot(home2, cfg=dict(poll_sec=1), notify=lambda m: None, log=lambda *a: None); b2.save_keys(MK.KEY, MK.SECRET, 'sub1'); BOTS[:] = [b2]
r = b2.set_mode('live', LB.CONFIRM); t_ = getattr(b2, '_test_thread', None); (t_.join(30) if t_ else None); b2.set_plan(dict(PLAN))
n0 = len(MK.ST['orders']); r = b2.set_harvest(mode='shadow', shadow_budget=100.); steps(b2, 2); setpx(68500.); steps(b2, 2)
sh = b2.status['harvest']['shadow']
check('shadow: a paper lot at the level, no order sent', len(sh['lots']) == 1 and abs(sh['lots'][0]['ent'] - 68600.) < .2 and len(MK.ST['orders']) == n0, (sh['lots'], len(MK.ST['orders']) - n0))
setpx(71400.); steps(b2, 2); sh = b2.status['harvest']['shadow']
check('shadow: the paper lot is sold at its target', not sh['lots'] and sh['closed'] and sh['closed'][0]['pnl'] > 3.4, sh['closed'][:1])
json.dump(R, open(os.path.join(here, 'last_v81_live_harvest.json'), 'w'), ensure_ascii=False, indent=1)
print('passed', len(R) - len(fails), 'of', len(R)); sys.exit(1 if fails else 0)
