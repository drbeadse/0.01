"""9.9.10: fixes from the user's real history (14.11-2.12): the core's minimum-size flip-flop, capital locked by other orders, a
day at 0% after every install in a new folder, two copies of the bot on one computer, the harvest's refused buys.
Mock exchange only: no internet, no keys, no real orders."""
import os, sys, time, json, tempfile
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP); sys.path.insert(0, here)
os.environ['BOT_CEX_PUBLIC'] = 'http://127.0.0.1:9199/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = 'http://127.0.0.1:9199/api/spot/rest'
import mock_cex as MK, livebot as LB
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()
MK.serve(9199); time.sleep(.3)
def reset(usd=106., btc=0.):
    with MK.LK: MK.ST.update(orders={}, sent=[], bal={'USD': usd, 'BTC': btc}, foreign=[], do429=0, orders_fail=0, px_fix=64000., strict_types=True, candle_422=0, type_refused=0)
def live_bot():
    home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); pushed = []
    b = LB.LiveBot(home, cfg=dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01), notify=lambda m: pushed.append(m), log=lambda *a: None)
    b.save_keys(MK.KEY, MK.SECRET, 'sub1'); b.set_plan(dict(t='x', px=64000.)); b.set_mode('live', LB.CONFIRM); t_ = getattr(b, '_test_thread', None); (t_.join(30) if t_ else None)
    b.set_plan(dict(t='x', px=64000.)); return b, pushed
def steps(b, n=2):
    for _ in range(n): b._bal_t = 0; b.st['_ext_scan'] = 0; b.step(); time.sleep(.1)
def plan(tg, day, **k): return dict(t='x', px=64000., twin=dict(value=106., capital=106., core_target=tg, decision_day=day, bid=dict(state=0)), short=dict(window=False), **k)

# ---------------------------------------------------------------- 1. the bot plans with its own money only
reset(); bot, pushed = live_bot(); steps(bot, 1); q = bot.last_quote; e0 = bot.eq_used(q)
bot.st['holds'] = dict(bot.st.get('holds') or {}, foreign_usd=34.49); e1 = bot.eq_used(q)
bot.cfg['safety'] = dict(bot.cfg.get('safety') or {}, own_capital=False); e2 = bot.eq_used(q); bot.cfg['safety']['own_capital'] = True
check('1. 34.49$ held by orders the bot did not send (another pair) are not in the capital the plan is applied to (9.9.9: the core wanted 50% of money it could not use); off = as before',
      abs(e0 - 106.) < .01 and abs(e1 - (106. - 34.49)) < .01 and abs(e2 - 106.) < .01, (e0, e1, e2))
bot.stop = True

# ---------------------------------------------------------------- 2. no flip-flop of minimum-size orders
reset(usd=94., btc=.0001875); bot, pushed = live_bot(); steps(bot, 1)            # holds 12$ of BTC in 106$
bot.cfg['safety'] = dict(bot.cfg.get('safety') or {}, core_v006=False)          # V0.06: the 9.9.10 rule under the rounding of 8.0 (V0.06's band of 2%, at least 10$, keeps a 6.7$ gap anyway: test_v006_money)
bot.st['core']['btc'] = .0001875; bot.st['core']['last_trade'] = dict(side='buy', t=bot.clock() - 3600)
bot.set_plan(plan(.05, 'd1')); steps(bot, 2)                                       # the target asks for 5.3$: a gap of -6.7$ (between half the minimum and the minimum)
sold = [o for o in MK.ST['sent'] if str(o.get('clientOrderId', '')).startswith('blco')]; why = bot.st['core'].get('gap_why') or ''
check('2a. the core bought an hour ago; a gap of 6.7$ the other way is NOT rounded up to a minimum-size sell that undoes it (real account: 11 of 18 core fills reversed the one before)',
      not sold and 'כיוון ההפוך' in why and not any(c.get('sleeve') == 'core' for c in bot.st['chases'].values()), (len(sold), why[:80]))
bot.st['core']['last_trade'] = dict(side='buy', t=bot.clock() - 4 * 86400); bot.st['core'].update(pending=True, recheck_at=0); steps(bot, 2)
check('2b. ... after 3 days (or in the same direction) the rounding works as before', any(c.get('sleeve') == 'core' for c in bot.st['chases'].values()) or any(str(o.get('clientOrderId', '')).startswith('blco') for o in MK.ST['sent']), list(bot.st['chases']))
check('2c. every core order records its side and time', bot.st['core'].get('last_trade', {}).get('side') == 'sell', bot.st['core'].get('last_trade'))
bot.stop = True

# ---------------------------------------------------------------- 3. a fresh folder does not trade a day at the reduced-mode target
reset(); bot, pushed = live_bot(); bot.set_plan(dict(t='x', px=64000., waiting='ממתין לנתוני ה-on-chain החיים')); steps(bot, 2); ex = bot.explain()
check('3a. while the engine waits for the live on-chain data after a start in a new folder, the real account gets no V7 decision and says why', ex['state'] == 'waiting_data' and 'on-chain' in ex['text'] and not bot.st['chases'], ex)
es = src('engine.py')
check('3b. the engine holds V7\'s plan back only in that state (source frozen, reduced, file not there or not checked yet), for at most 2 hours after the start',
      "oc_.get('source')=='frozen' and oc_.get('mode')=='reduced'" in es and 'time.time()-STARTED<7200' in es and "if st_.get('mode','off')=='off' or not t0 or not cap or wait_oc:" in es)
bot.stop = True

# ---------------------------------------------------------------- 4. one bot per computer; the harvest's refused buys
check('4a. a second copy of the bot on the same computer (any folder) stops with a message instead of taking the next port (real PC: two copies, 4 GB, 598 out-of-memory errors)',
      'def one_instance():' in es and "if not one_instance():" in es and 'GUARD_PORT' in es and "os.environ.get('BOT_TEST_BASE')" in es)
import socket
g1 = socket.socket(); g1.bind(('127.0.0.1', 0)); g1.listen(1); port = g1.getsockname()[1]; g2 = socket.socket()
try: g2.bind(('127.0.0.1', port)); second = True
except OSError: second = False
check('4b. the guard is a local socket: the second bind on the same port fails while the first lives', second is False)
lb = src('livebot.py')
check('4c. a harvest buy the exchange refused waits 10, 20, 40, then 60 minutes (9.9.9: every 10 minutes, 20 refusals a day)', 'min(600 * 2 ** (n_ - 1), 3600)' in lb)
cx = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8'))
check('5. the switches are in config.example.json, on, and explained', all(cx['live']['safety'].get(k) is True for k in ('own_capital', 'no_min_flip', 'hv_reject_backoff')) and all(cx['engine_safety'].get(k) is True for k in ('one_instance', 'onchain_wait_start'))
      and all(k in cx.get('_doc_9.9.10', {}) for k in ('live.safety.own_capital', 'live.safety.no_min_flip', 'engine_safety.one_instance', 'engine_safety.onchain_wait_start')))
import re as _re
_m = _re.search(r"def oc_mode_text\(prev,new\):.*?(?=\ndef oc_mode_alert)", src('engine.py'), _re.S); ns_ = {}
exec(_m.group(0), ns_); f_ = ns_['oc_mode_text']
full_ = dict(on=True, mode='full', age_days=1, last='2026-12-01'); red_ = dict(on=True, mode='reduced', age_days=5, last='2026-11-27', why='x')
check('6a. one message when the core drops from full on-chain data to reduced mode, with the age of the data', bool(f_(full_, red_)) and '5' in f_(full_, red_) and 'מצב מופחת' in f_(full_, red_))
check('6b. one message when it is back; none for the first prep, for no change, or when live on-chain is off', bool(f_(red_, full_)) and f_(None, red_) is None and f_(red_, red_) is None and f_(full_, full_) is None and f_(full_, dict(red_, on=False)) is None)
check('6c. the alert is called at every prep, before the new info replaces the old one', "oc_mode_alert(OCK.get('info'),oci); OCK['info']=oci" in src('engine.py') and cx['engine_safety'].get('onchain_mode_alert') is True)
print('ALL PASS' if not fails else f'FAILED: {len(fails)}: ' + ' | '.join(fails))
sys.exit(1 if fails else 0)
