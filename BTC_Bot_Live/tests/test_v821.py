"""8.2.1: the user's halt of 14.11 22:41 UTC, replayed on the mock exchange. The account held bitcoin of its own and one harvest lot whose sell
rested above the market (the sizes and prices here are invented). After a restore and a new activation 8.1-8.2 gave the whole exchange
balance to the core AND kept the lot (the books showed more than there was), took the lot's own sell as 'manual', and 'align the books' repeated the same sum, so every resume
halted again. Here: the activation, the re-link of the sell, the self-repair of the books already wrong, the rebase, and a stale order."""
import os, sys, time, json, tempfile
os.environ['BOT_CEX_PUBLIC'] = 'http://127.0.0.1:9187/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = 'http://127.0.0.1:9187/api/spot/rest'
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..', 'app')); sys.path.insert(0, here)
import mock_cex as MK, livebot as LB, harvest as HV
MK.serve(9187); time.sleep(.3); fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
OWN, LOT, TP = .00025, .00024, 67000.
def order(cid, side, q, p):
    return dict(clientOrderId=cid, symbol='BTC-USD', side=side, orderType='Limit', amountCcy1=f'{q:.8f}', price=f'{p:.1f}', timeInForce='GTC', orderId=str(900 + len(MK.ST['orders'])),
                status='NEW', executedAmountCcy1=0., executedAmountCcy2=0., feeAmount=0., feeCurrency='USD', _exp=None, expireTime=None)
def reset(extra=()):
    with MK.LK:
        MK.ST.update(orders={}, sent=[], bal={'USD': 70., 'BTC': OWN + LOT}, foreign=[], do429=0, only_spaced=False, strict_types=True, candle_422=0, type_refused=0, px_fix=64000.)
        MK.ST['orders']['blha179469000000050'] = order('blha179469000000050', 'SELL', LOT, TP)
        for o in extra: MK.ST['orders'][o['clientOrderId']] = o
def bot_with_lot(home):
    # V0.08: these checks are of the stale cancel itself, so the 15-minute hold of an unknown order (on by default) is off here; the hold is tested in test_v008_safety
    b = LB.LiveBot(home, cfg=dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01, safety=dict(stale_hold_s=0)), notify=lambda m: None, log=lambda *a: None); b.save_keys(MK.KEY, MK.SECRET, 'sub1')
    L = HV.Ladder(cash=.04, fee=.0025); lot = L.open_lot('2026-11-14 20:13', 64300., LOT * 64300. * 1.0025, .02, 2.)
    lot.update(q=LOT, ent=64300., tp=TP, sell_cid='blha179469000000050'); L.cash = .04
    b.st['harvest'] = dict(LB.HV_DEF, mode='real', budget=15., confirmed=True, real=dict(L.dump(), budget_in=15.), shadow=None)
    b.save(); return b
PLAN = dict(t='x', px=64000., harvest=dict(vol=.02, gate=True, k=1., m=2., widen=1.))
def steps(b, n=4):
    for _ in range(n): points(b, 10.); b._bal_t = 0; b.step(); time.sleep(.1)
def points(b, sec):
    """the key's points of `sec` seconds (200 a minute): a step here stands for ten seconds and takes a tenth of one, and what needs a read of the orders (balance_confirm, books_first) would find none left"""
    k = b.venue.api.prv_bucket; k.tokens = min(k.cap, k.tokens + sec * k.cap / 60.)

# A. activation after a restore (the books come from the backup; the lot's sell rests on the exchange)
reset(extra=[order('blco179469600000055', 'BUY', .0002, 30000.)]); home = tempfile.mkdtemp(); os.makedirs(f'{home}/state')
bot = bot_with_lot(home); bot.set_plan(dict(PLAN))
r = bot.set_mode('live', LB.CONFIRM); t_ = getattr(bot, '_test_thread', None); (t_.join(30) if t_ else None)
check('activation: the core gets only the BTC that is not the harvest lot\'s (not the whole balance)', abs(bot.st['core']['btc'] - OWN) < 1e-9, bot.st['core'])
rec = bot.st['orders'].get('blha179469000000050') or {}
check('the lot\'s own sell on the exchange is linked back to lot 1, not taken as manual', rec.get('sleeve') == 'harvest' and rec.get('hv_lot') == 1, {k: rec.get(k) for k in ('sleeve', 'hv_lot', 'note')})
with MK.LK: st_co = MK.ST['orders']['blco179469600000055']['status']
check('an old order of the bot that nothing points to is cancelled at the exchange', st_co == 'CANCELLED' and bot.st['orders']['blco179469600000055']['sleeve'] == 'stale', st_co)
bot.set_plan(dict(PLAN)); steps(bot)
rc = bot.st.get('reconcile') or {}
check('books = exchange (the core\'s bitcoin and the lot), no halt', rc.get('ok') and not any(h['kind'] == 'balance' for h in bot.st['halts']) and abs(rc.get('books_btc', 0) - (OWN + LOT)) < 1e-9, rc)
with MK.LK: sells = [o for o in MK.ST['orders'].values() if o['side'] == 'SELL' and o['status'] == 'NEW']
check('one sell for the lot, at its target (no second sell, no "manual")', len(sells) == 1 and float(sells[0]['price']) == TP, [(o['clientOrderId'], o['price']) for o in sells])
bot.stop = True

# B. the core books already wrong (the whole balance) with the lot: repaired by itself, no halt
reset(); home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); bot = bot_with_lot(home); bot.set_plan(dict(PLAN))
bot.set_mode('live', LB.CONFIRM); t_ = getattr(bot, '_test_thread', None); (t_.join(30) if t_ else None); bot.set_plan(dict(PLAN))
bot.st['core']['btc'] = OWN + LOT; steps(bot, 6)
ev = [e['text'] for e in bot.st['events'] if e.get('kind') == 'fix']
check('the known double count is found and fixed on the spot, with an event', abs(bot.st['core']['btc'] - OWN) < 1e-9 and ev, (bot.st['core']['btc'], ev[-1:] if ev else None))
check('and trading continues: no balance halt, nothing cancelled', not any(h['kind'] == 'balance' for h in bot.st['halts']) and (bot.st.get('reconcile') or {}).get('ok'), bot.st['halts'])

# C. "align the books" (rebase) with the same wrong books
bot.st['core']['btc'] = OWN + LOT; points(bot, 60.); r = bot.rebase()
check('rebase keeps the harvest lot and gives the core only the rest', r['ok'] and abs(bot.st['core']['btc'] - OWN) < 1e-9 and abs(bot.hv_btc() - LOT) < 1e-12, bot.st['core'])
with MK.LK: MK.ST['bal']['BTC'] = LOT * .5
bot._bal_t = 0; points(bot, 60.); bot.rebase()
check('when BTC really left (only half the lot remains), the core goes to zero first and then the lot is cut, with an event', bot.st['core']['btc'] == 0. and abs(bot.hv_btc() - LOT * .5) < 1e-9 and any('הוקטנה' in str(e.get('text')) for e in bot.st['harvest'].get('events') or []),
      (bot.st['core']['btc'], bot.hv_btc()))
bot.stop = True

# D. an unknown mismatch still halts (safety)
reset(); home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); bot = bot_with_lot(home); bot.set_plan(dict(PLAN))
bot.set_mode('live', LB.CONFIRM); t_ = getattr(bot, '_test_thread', None); (t_.join(30) if t_ else None); bot.set_plan(dict(PLAN))
with MK.LK: MK.ST['bal']['BTC'] += .0003
bk_ = bot.venue.api.prv_bucket; bk_.tokens = bk_.cap          # (a minute's points: before the halt the orders and the balance are read once more, live.safety.balance_confirm; the steps above, a tenth of a second apart, used them all)
steps(bot, 6)
check('an unexplained difference still halts the account (the repair is only for the known cause)', any(h['kind'] == 'balance' for h in bot.st['halts']), bot.st['halts'])
bot.stop = True
src = open(os.path.join(here, '..', 'app', 'livebot.py'), encoding='utf-8').read()
check('the misleading "smaller than the minimum" now says when the BTC is held by another order', 'מוחזק בפקודה אחרת' in src)
print('ALL PASSED' if not fails else 'SOME FAILED'); sys.exit(1 if fails else 0)
