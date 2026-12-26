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
check('V0.10: the check the 24-hour governance makes first says the account is not live (nothing changed)', 'כסף אמיתי' in (bot.hv_real_check(60.) or '') and bot.st['harvest']['mode'] != 'real', bot.hv_real_check(60.))
r = bot.set_mode('live', LB.CONFIRM); t_ = getattr(bot, '_test_thread', None); (t_.join(30) if t_ else None); check('account live on the mock', r.get('ok'), r)
bot.set_plan(dict(PLAN)); steps(bot, 1)
r = bot.set_harvest(mode='real', budget=60.); check('real needs the typed phrase', not r['ok'] and r.get('need_confirm') == LB.HV_CONFIRM, r)
r = bot.set_harvest(mode='real', budget=500., confirm=LB.HV_CONFIRM); check('a budget above the free dollars is refused', not r['ok'], r)
# V0.10: the governance path asks this before it queues "real" for 24 hours (the refusals of set_harvest, said at the click, nothing changed)
check('V0.10: hv_real_check: no budget, a budget above the free dollars, and a budget that fits', 'קבע יתרה' in (bot.hv_real_check(0.) or '') and 'גדולה מהדולרים הפנויים' in (bot.hv_real_check(500.) or '')
      and bot.hv_real_check(60.) is None and bot.st['harvest']['mode'] != 'real', (bot.hv_real_check(0.), bot.hv_real_check(500.), bot.hv_real_check(60.)))
r = bot.set_harvest(budget=60.)
check('V0.10: a saved harvest setting is published at once (the page read the status of the 10-second step and showed the old value for 8-13 s)', r['ok'] and (bot.status.get('harvest') or {}).get('budget') == 60., (bot.status.get('harvest') or {}).get('budget'))
# V0.10: a request that waits its 24 hours sets its budget aside (V0.09: the core spent the dollars a minute after the request, and it failed when due)
q_ = bot.last_quote; eq0 = bot.eq_used(q_); f0 = bot.free_usd(); fh0 = bot.free_usd(exclude='harvest'); bot.st['core']['pending'] = False
bot.hv_set_reserve(True); rv = bot.hv_reserve()
check('V0.10: a waiting request sets its budget aside: out of the core\'s capital and of what other sleeves spend, not of the harvest\'s own; the core is sized again',
      abs(rv - 60 * (1 + 2 * bot._hv_fee())) < 1e-6 and abs(bot.eq_used(q_) - (eq0 - rv)) < .01 and abs(bot.free_usd() - max(f0 - rv, 0)) < .01 and abs(bot.free_usd(exclude='harvest') - fh0) < .01
      and bot.st['core']['pending'] is True and (bot.status.get('harvest') or {}).get('reserve') == round(rv, 2), (rv, eq0, bot.eq_used(q_), f0, bot.free_usd(), fh0, bot.free_usd(exclude='harvest')))
r = bot.set_harvest(budget=5000.)
check('V0.10: while it waits, a budget above the free dollars and the core\'s BTC together is refused, and the answer says how much can be asked', not r['ok'] and 'אפשר לבקש עד' in r['error'] and bot.st['harvest']['budget'] == 60., r)
bot.st['core']['btc'] = 0.001; e1 = bot.hv_real_check(250.); bot.st['core']['btc'] = 0.; e2 = bot.hv_real_check(250.)
check('V0.10: the check before a request counts the core\'s BTC (the core frees it while the request waits); without it the same budget is refused with where the dollars are',
      e1 is None and e2 and 'גדולה מהדולרים הפנויים' in e2 and 'הליבה' in e2, (e1, e2))
bot.st['core']['pending'] = False; bot.set_risk(max_equity_usd=150.); p1 = bot.st['core']['pending']; bot.st['core']['pending'] = False; bot.set_risk(max_equity_usd=0.); p2 = bot.st['core']['pending']
check('V0.10: a lower capital cap sizes the core again now (the refusal points to it); removing the cap waits for the next decision as before', p1 is True and p2 is False, (p1, p2))
r = bot.set_harvest(mode='real', confirm=LB.HV_CONFIRM); check('real with a 60$ budget and the phrase', r['ok'] and r['harvest']['mode'] == 'real', r.get('error'))
check('V0.10: when it applies, the dollars set aside become the ladder\'s cash (nothing is set aside twice)', 'reserve' not in bot.st['harvest'] and bot.hv_reserve() == 0. and not bot.hv_set_reserve(False), bot.st['harvest'].get('reserve'))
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
# V0.10 (the verifier, round 3): a waiting request whose missing dollars are under the core's V7 band (max(2% of the value, 10$)): the core
# at 70% holds 28$ of BTC and 12$ free; a 13$ request sets 13.07$ aside, the core's gap is 9.15$ (< 10$), so it did not sell and the request
# failed when due ("bigger than the free dollars"). Now the core sells the missing dollars (a minimum-size sell), once the switch allows it.
reset(usd=12., btc=28. / 70000., px=70000.); home3 = tempfile.mkdtemp(); os.makedirs(f'{home3}/state')
b3 = LB.LiveBot(home3, cfg=dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01), notify=lambda m: None, log=lambda *a: None); b3.save_keys(MK.KEY, MK.SECRET, 'sub1'); BOTS[:] = [b3]
r = b3.set_mode('live', LB.CONFIRM); t_ = getattr(b3, '_test_thread', None); (t_.join(30) if t_ else None)
P3 = dict(PLAN, twin=dict(value=40., capital=40., core_target=.7, decision_day='2027-01-15', bid=dict(state=0))); b3.set_plan(dict(P3)); steps(b3, 3)
sells = lambda: [x for x in MK.ST['orders'].values() if x['side'] == 'SELL' and not x['clientOrderId'].startswith('blha')]
s0 = len(sells()); e3 = b3.hv_real_check(13.)
b3.cfg.setdefault('safety', {})['hv_reserve_band'] = False; b3.set_harvest(budget=13.); b3.hv_set_reserve(True); steps(b3, 3); s1 = len(sells()); sh1 = b3.hv_reserve_short()
check('V0.10: the case: the request fits (the core\'s BTC counts), the core is on its 70% target and the missing dollars are under its band; with the switch off the core does not sell',
      r.get('ok') and e3 is None and s1 == s0 and 0 < sh1 < 10 and abs(b3.st['core'].get('gap_usd') or 0) < 10, (r, e3, s0, s1, sh1, b3.st['core'].get('gap_usd'), b3.st['core'].get('gap_why')))
b3.cfg['safety']['hv_reserve_band'] = True; b3.st['core']['pending'] = True; steps(b3, 2); s2 = len(sells())
with MK.LK: MK.ST['px_fix'] = 70300.
b3.set_plan(dict(P3, px=70300.)); steps(b3, 4)         # the price rises through the core's resting sell: it fills
check('V0.10: with the switch on (the default) the core sells to free the missing dollars (the gap rounded up to one minimum-size sell), and the request has its dollars when it comes due',
      s2 > s1 and b3.hv_reserve_short() < .01 and b3.hv_real_check(13., wait=False) is None, (s1, s2, b3.hv_reserve_short(), b3.free_usd(exclude='harvest'), b3.hv_real_check(13., wait=False), b3.st['core'].get('gap_why')))
r = b3.set_harvest(mode='real', confirm=LB.HV_CONFIRM)
check('V0.10: ...and it applies (V0.09 and the first fix: "bigger than the free dollars")', r.get('ok') and r['harvest']['mode'] == 'real', r.get('error'))
# V0.10 (the final verifier): the refusals carry a code (the governance retries by it, not by the Hebrew text), and a core buy chase between two
# orders when a waiting request comes due: counted at ask x 1.01 for its whole size it ate the 0.5% cushion of the dollars set aside, and
# set_harvest refused "bigger than the free dollars" while the exchange showed them free. Its next order is sized without them (free_usd of the
# chase), so it no longer counts against them (live.safety.hv_reserve_chase; off = V0.09's count).
reset(usd=100., btc=0., px=70000.); home4 = tempfile.mkdtemp(); os.makedirs(f'{home4}/state')
b4 = LB.LiveBot(home4, cfg=dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01), notify=lambda m: None, log=lambda *a: None); b4.save_keys(MK.KEY, MK.SECRET, 'sub1'); BOTS[:] = [b4]
w0 = b4.hv_real_why(30.); r = b4.set_mode('live', LB.CONFIRM); t_ = getattr(b4, '_test_thread', None); (t_.join(30) if t_ else None); b4.set_plan(dict(PLAN)); steps(b4, 1)
w1, w2, w3 = b4.hv_real_why(0.), b4.hv_real_why(5000.), b4.hv_real_why(5.); w4 = b4.set_harvest(mode='real')
check('V0.10: the refusals carry their code: not live, no budget, no room for the budget, under one exchange minimum; set_harvest answers with the same codes',
      (w0 or {}).get('code') == 'not_live' and (w1 or {}).get('code') == 'no_budget' and (w2 or {}).get('code') == 'no_room' and (w3 or {}).get('code') == 'below_min' and b4.hv_real_why(30.) is None
      and w4.get('code') in ('need_confirm', 'no_budget') and set(('no_room', 'no_free', 'below_min')) == set(LB.HV_CLEARS) and not (LB.HV_CLEARS & {'not_live', 'need_confirm', 'no_budget'}), (w0, w1, w2, w3, w4))
b4.set_harvest(budget=30.); b4.hv_set_reserve(True); rv4 = b4.hv_reserve(); q4 = b4.eq_used(b4.last_quote) / b4.last_quote['mid']
b4.st['chases']['c1'] = dict(id='c1', sleeve='core', side='buy', qty=q4, filled=0., cid=None, start=b4.clock(), urgent=False, market=False)       # between two orders: none on the exchange
b4.cfg.setdefault('safety', {})['hv_reserve_chase'] = False; fo = b4.free_usd(exclude='harvest'); ro = b4.set_harvest(mode='real', confirm=LB.HV_CONFIRM)
check('V0.10: the case, with the switch off (V0.09\'s count): the chase between orders takes part of the dollars set aside, and the due request is refused with code no_room',
      fo < 30. and not ro['ok'] and ro.get('code') == 'no_room' and 'גדולה מהדולרים הפנויים' in ro['error'] and b4.st['harvest']['mode'] != 'real', (fo, rv4, ro))
b4.cfg['safety']['hv_reserve_chase'] = True; fn = b4.free_usd(exclude='harvest'); fc = b4.free_usd(exclude='c1'); rn = b4.set_harvest(mode='real', confirm=LB.HV_CONFIRM)
check('V0.10: with the switch on (default) the chase does not count against the dollars set aside (its own next order is sized without them), and the request applies',
      abs(fn - rv4) < .01 and fc <= 100. - rv4 + .01 and rn['ok'] and rn['harvest']['mode'] == 'real' and b4.free_usd(exclude='c1') <= 100. - 30. + .01, (fn, rv4, fc, rn.get('error'), b4.free_usd(exclude='c1')))
json.dump(R, open(os.path.join(here, 'last_v81_live_harvest.json'), 'w'), ensure_ascii=False, indent=1)
print('passed', len(R) - len(fails), 'of', len(R)); sys.exit(1 if fails else 0)
