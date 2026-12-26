"""9.9.15 (the user's decision): nothing the bot finds by itself stops trading. An automatic halt is a warning that can be dismissed;
every halt is lifted by the button alone; every pause and entry block can be overridden. 'stop' mode is the behaviour of 9.9.14.
Mock exchange only: no internet, no keys, no real orders."""
import os, sys, time, json, tempfile
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP); sys.path.insert(0, here)
os.environ['BOT_CEX_PUBLIC'] = 'http://127.0.0.1:9215/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = 'http://127.0.0.1:9215/api/spot/rest'
os.environ.pop('BOT_HALT_MODE', None)
import mock_cex as MK, livebot as LB
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()
MK.serve(9215); time.sleep(.3)
def reset(usd=106., btc=0.):
    with MK.LK: MK.ST.update(orders={}, sent=[], bal={'USD': usd, 'BTC': btc}, foreign=[], do429=0, orders_fail=0, px_fix=64000., strict_types=True, candle_422=0, type_refused=0)
def live_bot(**cfg):
    home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); pushed = []
    b = LB.LiveBot(home, cfg=dict(dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01), **cfg), notify=lambda m: pushed.append(m), log=lambda *a: None)
    b.save_keys(MK.KEY, MK.SECRET, 'sub1'); b.set_plan(dict(t='x', px=64000.)); b.set_mode('live', LB.CONFIRM); t_ = getattr(b, '_test_thread', None); (t_.join(30) if t_ else None)
    b.set_plan(dict(t='x', px=64000.)); return b, pushed
def steps(b, n=2):
    for _ in range(n): b._bal_t = 0; b.st['_ext_scan'] = 0; b.step(); time.sleep(.1)
def plan(tg, day, **k): return dict(t='x', px=64000., twin=dict(value=106., capital=106., core_target=tg, decision_day=day, bid=dict(state=0)), short=dict(window=False), **k)
def core_orders(): return [o for o in MK.ST['sent'] if str(o.get('clientOrderId', '')).startswith('blco')]

# ---------------------------------------------------------------- 1. an automatic halt is a warning
reset(); bot, pushed = live_bot(); steps(bot, 1)
check('1a. the default is warn (the user\'s decision); the page and the settings can choose stop', bot.halt_mode() == 'warn' and bot.set_halt_mode('x')['ok'] is False)
for k in LB.HALT_AUTO: bot.halt(k, f'בדיקה {k}')
W = bot.st.get('warnings') or {}; n_push = sum(1 for m in pushed if 'אזהרה (המסחר ממשיך)' in m)
# V0.11 (S0-11, live.safety.twin_entry_always): another copy of the bot on the account is the one finding that blocks new buys in warn mode too
# (two bots sizing their buys on one balance buy twice); sells and exits go on, and "המשך מסחר" lifts it with no phrase
check('1b. the four things the bot finds by itself (balance, an order it did not send, another copy, the expectation floor) raise a warning each, with the risk of going on; '
      'balance, unknown and expect raise NO halt, and another copy (V0.11) only an entry-only block: nothing stops, new buys wait',
      set(W) == set(LB.HALT_AUTO) and [(h['kind'], bool(h.get('entry_only'))) for h in bot.st['halts']] == [('twin', True)] and n_push == 4 and not bot.blocked() and bot.blocked(entry=True)
      and all(LB.WARN_RISK[k] in ' '.join(pushed) for k in LB.HALT_AUTO), (list(W), bot.st['halts'], n_push))
bot.halt('twin', 'שוב'); check('1c. the same warning is not sent again while it stands', sum(1 for m in pushed if 'אזהרה (המסחר ממשיך)' in m) == 4)
rt_ = bot.resume(kind='twin'); bot.set_plan(plan(.5, 'd1')); steps(bot, 2)
check('1d. trading goes on under the warnings: the core sends its order (once "המשך מסחר" lifted the twin block, with no phrase)', rt_['ok'] and not bot.st['halts'] and len(core_orders()) >= 1, (rt_, len(core_orders())))
r = bot.dismiss_warning('twin'); bot.halt('twin', 'מיד אחרי'); w2 = 'twin' in (bot.st.get('warnings') or {})
check('1e. a warning is dismissed with one press, and the same kind is quiet for a day', r['ok'] and not w2 and set(bot.st['warnings']) == {'balance', 'unknown', 'expect'})
bot.st['warn_snooze']['twin'] = bot.clock() - 1; bot.halt('twin', 'אחרי יום'); check('1f. ... and after that day a new finding warns again', 'twin' in bot.st['warnings'])
bot.dismiss_warning(); check('1g. all warnings can be dismissed at once', not bot.st['warnings'])
bot.halt('manual', 'עצירה ידנית מהדף'); m_ = bool(bot.st['halts']) and bot.blocked(); r = bot.resume()
check('1h. a stop the USER pressed is still a stop, and "המשך מסחר" lifts it', m_ and r['ok'] and not bot.st['halts'])
bot.stop = True

# ---------------------------------------------------------------- 2. a halt kept from an earlier version
reset(); bot, pushed = live_bot(); steps(bot, 1)
bot.st['halts'] = [dict(kind='twin', reason='עותק נוסף של הבוט שולח פקודות לאותו חשבון', t=bot.clock() - 3600), dict(kind='balance', reason='הביטקוין בבורסה לא תואם', t=bot.clock() - 60)]
b0 = bot.blocked(); bot.set_plan(plan(.5, 'd1')); steps(bot, 2)
check('2a. a twin or balance halt stored by 9.9.14 (the user\'s case: it stayed after a new key and a new sub-account) stops nothing at the next step, with no phrase: the balance halt '
      'becomes a warning, the twin halt an entry-only block (V0.11, live.safety.twin_entry_always), so no new buy goes out yet',
      b0 and [(h['kind'], bool(h.get('entry_only'))) for h in bot.st['halts']] == [('twin', True)] and set(bot.st['warnings']) == {'balance'} and bot.st['warnings']['balance'].get('was_halt')
      and not bot.blocked() and bot.blocked(entry=True) and len(core_orders()) == 0, (bot.st['halts'], list(bot.st.get('warnings') or {}), len(core_orders())))
r2b = bot.resume(); steps(bot, 2)
check('2b. ...and "המשך מסחר" lifts the twin block with no phrase, and the account trades', r2b['ok'] and not bot.st['halts'] and not bot.blocked() and len(core_orders()) >= 1, (r2b, bot.st['halts'], len(core_orders())))
reset(); bot, pushed = live_bot(safety=dict(twin_entry_always=False)); steps(bot, 1)
bot.st['halts'] = [dict(kind='twin', reason='עותק נוסף של הבוט שולח פקודות לאותו חשבון', t=bot.clock() - 3600), dict(kind='balance', reason='הביטקוין בבורסה לא תואם', t=bot.clock() - 60)]
bot.set_plan(plan(.5, 'd1')); steps(bot, 2)
check('2c. switch live.safety.twin_entry_always off: as 9.9.15 (both become warnings, and the account trades)',
      not bot.st['halts'] and set(bot.st['warnings']) == {'twin', 'balance'} and bot.st['warnings']['twin'].get('was_halt') and not bot.blocked() and len(core_orders()) >= 1, (bot.st['halts'], list(bot.st.get('warnings') or {})))
bot.stop = True

# ---------------------------------------------------------------- 3. stop mode = 9.9.14, and every halt is lifted by the button
reset(); bot, pushed = live_bot(auto_halt='stop'); steps(bot, 1); bot.halt('twin', 'עותק'); h1 = [h['kind'] for h in bot.st['halts']]; r0 = bot.resume(); r1 = bot.resume(confirm=LB.TWIN_CONFIRM)
check('3a. live.auto_halt = stop: the halt holds, blocks, and needs its phrase, as in 9.9.14', h1 == ['twin'] and not r0['ok'] and r0.get('need_confirm') == LB.TWIN_CONFIRM and r1['ok'], (h1, r0, r1))
bot.cfg['safety'] = dict(bot.cfg.get('safety') or {}, halt_phrases=False); bot.halt('balance', 'יתרה'); r2 = bot.resume()
check('3b. ... and with safety.halt_phrases off even there the button alone lifts it', r2['ok'] and not bot.st['halts'])
r3 = bot.set_halt_mode('warn'); bot.halt('unknown', 'פקודה'); check('3c. the mode is switched from the page and kept in the account\'s state', r3['ok'] and bot.st['halt_mode'] == 'warn' and not bot.st['halts'] and 'unknown' in bot.st['warnings'])
os.environ['BOT_HALT_MODE'] = 'stop'; bot.st.pop('halt_mode', None); e1 = bot.halt_mode(); os.environ.pop('BOT_HALT_MODE'); check('3d. BOT_HALT_MODE=stop is how the tests written before 9.9.15 keep checking the stop behaviour', e1 == 'stop' and "os.environ.setdefault('BOT_HALT_MODE', 'stop')" in open(os.path.join(here, 'run_all.py')).read())
bot.stop = True

# ---------------------------------------------------------------- 4. every pause and entry block can be overridden
reset(); bot, pushed = live_bot(); steps(bot, 1); bot.st['pauses']['price'] = 'מחיר CEX.IO רחוק 3.0% מ-Bitstamp'; b1 = bot.blocked(); S1 = bot.stops()
r = bot.override('pause_price'); b2 = bot.blocked(); S2 = bot.stops(); r_off = bot.override('pause_price', off=True); b3 = bot.blocked()
check('4a. a pause blocks; the user cancels it for 24 hours and it does not block; taking the override back blocks again; the page lists it with its cancel button',
      b1 and r['ok'] and not b2 and b3 and any(x['key'] == 'pause_price' and x['stops'] for x in S1) and any(x['key'] == 'pause_price' and x['overridden'] for x in S2) and bot.override('nope')['ok'] is False, (b1, b2, b3))
bot.st['pauses'].clear(); bot.set_plan(plan(.5, 'd1', risk=dict(block_entries=True, why=['בדיקה']))); e1 = bot.blocked(entry=True); bot.override('risk'); e2 = bot.blocked(entry=True)
bot.st['dq_entry'] = 'שעון המחשב סוטה ב-40 שניות'; e3 = bot.blocked(entry=True); bot.override('dq_entry'); e4 = bot.blocked(entry=True)
check('4b. the Risk Authority\'s entry block and the clock block: each one can be cancelled', e1 and not e2 and e3 and not e4, (e1, e2, e3, e4))
bot.st['overrides']['risk'] = bot.clock() - 1; check('4c. an override ends by itself after its hours', bot.blocked(entry=True))
h = bot._hv(); h['stop_buys'] = 'ירד מתחת לתקרת ההפסד'; r = bot.override('hv_stop')
check('4d. the harvest sleeve\'s loss cap: cancelled, buys are allowed again and the cap is not set again while the override holds', r['ok'] and h.get('stop_buys') is None and "not self._ov('hv_stop')" in src('livebot.py'))
ks = {x for x in LB.OVERRIDES}; lb = src('livebot.py'); pz = set(__import__('re').findall(r"st\['pauses'\]\['(\w+)'\] = ", lb))
check('4e. every pause the executor can set has an override (none can stop the account with no way to cancel it)', pz and all('pause_' + k in ks for k in pz), (sorted(pz), sorted(ks)))
st = bot.status if bot.status else {}; steps(bot, 1); st = bot.status
check('4f. the status carries the mode, the list of stops and the warnings; the page has the table and the buttons; the engine has the three actions', 'stops' in st and st.get('halt_mode') == 'warn' and 'warnings' in st and 'stops15b' in src('live.html')
      and all(a in src('engine.py') for a in ("a=='dismiss_warning'", "a=='override'", "a=='halt_mode'")))
bot.stop = True
eng = src('engine.py')
check('6a. the combined forecast is computed again right after the learner of the day finishes (until 9.9.14 it always read yesterday\'s output); with the learner stopped for more than 3 days it leaves the board',
      "JOBS.thread('learner',learner_then_combined,pr['day'],wait=3600)" in eng and 'combined_refresh()' in eng and 'oa_>3' in eng and '[] if stale_ else' in eng)
check('6b. what failed is on the learning page, not only in the log: the parts of the bar and the jobs with their cause', "ex['fails']=dict(bar=" in eng and 'fltb' in src('learning.html') and 'learner_age_days' in src('learning.html'))
cx = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8'))
check('5. the setting is in config.example.json and explained, with what it gives up', cx['live'].get('auto_halt') == 'warn' and 'live.auto_halt' in cx.get('_doc_9.9.15', {}))
print('ALL PASS' if not fails else f'FAILED: {len(fails)}: ' + ' | '.join(fails))
sys.exit(1 if fails else 0)
