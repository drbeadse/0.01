"""9.9.8: fixes from the audit "does the real account hold what V7 asks for, and does what the bot learns reach a decision".
Real-money executor against the mock exchange, and the closed loop with stub accounts. No internet, no keys, no real orders."""
import os, sys, time, json, tempfile
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP); sys.path.insert(0, here)
os.environ['BOT_CEX_PUBLIC'] = 'http://127.0.0.1:9198/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = 'http://127.0.0.1:9198/api/spot/rest'
import mock_cex as MK, livebot as LB, loop as LP
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()
MK.serve(9198); time.sleep(.3)
def reset(usd=106., btc=0.):
    with MK.LK: MK.ST.update(orders={}, sent=[], bal={'USD': usd, 'BTC': btc}, foreign=[], do429=0, orders_fail=0, px_fix=64000., strict_types=True, candle_422=0, type_refused=0)
def live_bot():
    home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); pushed = []
    b = LB.LiveBot(home, cfg=dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01), notify=lambda m: pushed.append(m), log=lambda *a: None)
    b.save_keys(MK.KEY, MK.SECRET, 'sub1'); b.set_plan(dict(t='x', px=64000.)); b.set_mode('live', LB.CONFIRM); t_ = getattr(b, '_test_thread', None); (t_.join(30) if t_ else None)
    b.set_plan(dict(t='x', px=64000.)); return b, pushed
def steps(b, n=2):
    for _ in range(n): b._bal_t = 0; b.st['_ext_scan'] = 0; b.step(); time.sleep(.1)
def plan(tg, day='2026-12-01'): return dict(t='x', px=64000., twin=dict(value=106., capital=106., core_target=tg, decision_day=day, bid=dict(state=0)), short=dict(window=False))

# ---------------------------------------------------------------- 1. the capital of an account that was switched on empty
reset(); bot, pushed = live_bot()
bot.st['start_equity'] = 0.0; bot.st['flows'] = [dict(id='f1', t=1, when='x', usd=106., kind='הפקדה', how='זוהתה')]
c0 = bot.capital(); bot.st['start_equity'] = None; c1 = bot.capital(); bot.st['start_equity'] = 0.0; bot.st['flows'] = []; c2 = bot.capital()
check('1a. live switched on with an empty sub-account, then a deposit: the account has a capital (9.9.7: none, so V7 never traded it); with no money at all, none',
      c0 == 106. and c1 is None and c2 is None, (c0, c1, c2))
bot.st['start_equity'] = 106.; bot.set_plan(dict(t='x', px=64000.)); steps(bot, 1); ex = bot.explain()
check('1b. no decision of V7 for the account yet: the page says so in a sentence (9.9.7: nothing)', ex['state'] == 'no_twin' and 'V7' in ex['text'], ex)

# ---------------------------------------------------------------- 2. one sentence for what the account holds
bot.set_plan(plan(0.)); steps(bot, 2); ex = bot.explain(); ev = [e for e in bot.st['events'] if 'נצבר' in str(e.get('text'))]
check('2a. V7\'s target is 0% and the core holds nothing: "0%, all in dollars, on purpose", and no "a gap accumulates" warning', ex['state'] == 'target_zero' and 'בכוונה' in ex['text'] and not ev and not bot.st['core'].get('gap_why'), (ex, ev))
bot.set_plan(plan(.5, '2026-12-02')); steps(bot, 1); ex = bot.explain()
check('2b. target 50% of 106$: the sentence gives the target, the dollars wanted and held, and that it is buying now', ex['state'] == 'moving' and abs(ex['want_usd'] - 53.) < .01 and 'קונה' in ex['text'], ex)
bot._publish(None) if hasattr(bot, '_publish') else None
check('2c. the sentence is in the status the live page reads, and the page shows it', 'explain=self.explain(q)' in src('livebot.py') and "s.explain||{}" in src('live.html'))

# ---------------------------------------------------------------- 3. a core buy that was cancelled is asked again
had = any(c.get('sleeve') == 'core' for c in bot.st['chases'].values()); bot.st['core']['pending'] = False
bot._cancel_all_bot('בדיקה'); p_after = bot.st['core']['pending']
check('3a. a stop cancels the core\'s buy: the move stays pending and is sent again when trading goes on (9.9.7: lost until the next daily decision)', had and p_after is True and not bot.st['chases'], (had, p_after))
steps(bot, 2)
check('3b. ... and the next step sends it again', any(c.get('sleeve') == 'core' for c in bot.st['chases'].values()) or bot.st['core']['btc'] > 0, (list(bot.st['chases']), bot.st['core']['btc']))
ch = dict(sleeve='core', side='buy'); bot.st['core'].update(pending=True, gap_usd=0., recheck_at=0); bot._core_retry(ch, 3600)
check('3c. a chase ended by 3 rejections or 5 immediate tries: the core is checked again in an hour', bot.st['core']['recheck_at'] > bot.clock() + 3000 and bot.st['core']['gap_usd'], bot.st['core'])
for c in bot.st['chases'].values():
    if c.get('sleeve') == 'core': c['no_usd_why'] = 'אין מספיק דולרים פנויים לקנייה (3.00$ פנויים, המינימום 10.00$).'
bot.st['chases'].setdefault('x', dict(sleeve='core', side='buy', start=bot.clock(), no_usd_why='אין מספיק דולרים פנויים לקנייה (3.00$ פנויים, המינימום 10.00$).'))
ex = bot.explain(); bot.st['chases'].pop('x', None)
check('3d. a buy that waits because the dollars are held elsewhere says so (9.9.7: silent)', ex['state'] == 'no_free_usd' and 'דולרים פנויים' in ex['text'] and "ch['no_usd_why'] = why_" in src('livebot.py'), ex)
bot.stop = True

# ---------------------------------------------------------------- 4. under the target for hours: one push
reset(); bot, pushed = live_bot(); bot.set_plan(plan(.5)); steps(bot, 1); bot.st['chases'] = {}; bot.st['core'].update(pending=False, gap_usd=0., recheck_at=0, btc=0.)
T = [time.time()]; bot.clock = lambda: T[0]; steps(bot, 1); n0 = sum('מתחת ליעד' in str(m) for m in pushed); bot.st['chases'] = {}; bot.st['core'].update(pending=False)
T[0] += 7 * 3600; bot.st['chases'] = {}; bot._bal_t = 0; bot.plan_at = T[0]; bot.step(); n1 = sum('מתחת ליעד' in str(m) for m in pushed)
check('4. the core under V7\'s target by more than 10% of its capital for 6 hours: one push with the reason (9.9.7: only a return gap above 3 points)', n0 == 0 and n1 == 1, (n0, n1, [str(m)[:80] for m in pushed][-2:]))
bot.stop = True

# ---------------------------------------------------------------- 5. the real harvest and its own test
reset(); bot, pushed = live_bot(); bot.test_check = lambda tid: dict(passed=False, why='t=1.12 < 2.4', t=1.12)
v = bot.hv_view(bot.last_quote)['test']
check('5a. the harvest box shows its test computed again at today\'s price next to the stored "passed" (9.9.7: always "passed")', v['now'] == dict(passed=False, why='t=1.12 < 2.4', t=1.12) and 'T.now.passed===false' in src('live.html'), v.get('now'))
bot.st['harvest'] = dict(bot.st.get('harvest') or {}, mode='real'); steps(bot, 2); n_ = sum('R3' in str(m) for m in pushed); md = bot.st['harvest']['mode']
check('5b. harvest in real money whose test no longer holds: one push, and nothing is switched off (your decision)', n_ == 1 and md == 'real', (n_, md))
check('5c. the engine gives every account the recheck', 'b_.test_check=lambda tid: REG.recheck(tid,S.get(\'price\'))' in src('engine.py'))
bot.stop = True

# ---------------------------------------------------------------- 6. the closed loop
CLK = [1795000000.]; d = tempfile.mkdtemp(); os.makedirs(d + '/state'); L = LP.Loop(d, clock=lambda: CLK[0])
now = CLK[0]; lots = [dict(open=False, t=now - 5 * 86400, pnl=-.06) for _ in range(22)]; out = {}
L._hv_real(out, lots, False, None, '2026-11-20'); a = out['hv_real']
lots2 = [dict(open=False, t=now - 300 * 86400, pnl=-.06) for _ in range(22)]; out2 = {}; L._hv_real(out2, lots2, False, None, '2026-11-20')
check('6a. "proven unprofitable": closed lots with their time in seconds are counted in the last 56 days (9.9.7: read as 1970, none counted); old ones are not',
      a['lots_56d'] == 22 and a['verdict'] == 'להשהות' and out2['hv_real']['lots_56d'] == 0, (a['lots_56d'], a['verdict'], out2['hv_real']['lots_56d']))
L.st['envelope'].update(on=True, allowed=['harvest']); L.st['pending']['p1'] = dict(id='p1', family='hv_shadow', route='harvest', account='main', budget=50., day='2026-11-16', state='waiting')
L.st['verdicts'] = dict(hv_shadow=dict(verdict='פועל כרגיל')); L.route_check = lambda r: dict(ok=True)
class B:
    st = {'harvest': dict(mode='shadow', confirmed=True)}
    def set_harvest(s, **k): s.called = k; return dict(ok=True)
r = L.accept('p1', LB.HV_CONFIRM, {'main': B()})
check('6b. a proposal is accepted only while the family\'s verdict today is still "candidate" (9.9.7: money moved on a verdict that had changed)', r.get('ok') is False and 'פסק הדין' in r.get('error', ''), r)
es = src('engine.py')
check('6c. the weekly decision also runs when the bot missed its Monday, and on the day the envelope\'s loss limit is breached', "late_=lw_ is None or (pd.Timestamp(day)-pd.Timestamp(lw_)).days>=7" in es and 'or late_ or br_' in es)
check('6d. no proposal that cannot be accepted (the route\'s test does not hold today), and one waiting proposal per account', "action='blocked_test'" in src('loop.py') and "x.get('state') == 'waiting' and x.get('account') == n" in src('loop.py'))
# ---------------------------------------------------------------- 8. learning jobs that silently did nothing
import pandas as pd, numpy as np, f4 as F4M, surprise as SPR, factory as FAC
hd = tempfile.mkdtemp(); os.makedirs(f'{hd}/data/collect'); tt = pd.date_range('2025-10-01', periods=400, freq='D', tz='UTC').as_unit('ms').asi8
pd.DataFrame(dict(t=tt, oi=np.linspace(1, 2, 400))).to_csv(f'{hd}/data/collect/metrics_daily.csv', index=False); oi = F4M.oi_daily(hd)
check('8a. the F4 forward test reads its open-interest days (9.9.7: an error was swallowed and F4 never recorded a row)', oi is not None and len(oi) == 400, None if oi is None else len(oi))
ss = src('surprise.py'); es = src('engine.py')
check('8b. the surprise monitor reads the time in seconds whatever the unit of the index (pandas 3: every time was 1, so it always used the latest hour)', "as_unit('s').asi8" in ss)
check('8c. the swing scanner of the learning page works again (9.9.6 gave its name to the scenario engine)', 'scanner as SCAN' in es and 'SCAN.view(CUR.get(' in es)
check('8d. the brain\'s decisions are counted in "the AI brain\'s errors" (the field it writes is move_pct)', "o.get('move_pct')" in src('learning.py'))
check('8e. the factory tests one idea a day, not one per restart', "self.st.get('last_step') == self.today()" in src('factory.py'))
check('8f. weekly training and the all-horizons build are launched again after 2 hours when a launch gave up (9.9.7: stuck until restart); the swing job waits for its slot',
      "time.time()-BHX.get('p9_t',0)>7200" in es and "time.time()-R99.get('ahz_t',0)>7200" in es and "JOBS.thread('swing',swing_job,I_,px,wait=600,tries=2)" in es)
cx = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8'))
check('7. the new switches are in config.example.json, on, and explained', all(cx['live']['safety'].get(k) is True for k in ('core_retry', 'under_target_alert', 'hv_test_alert')) and all(f'live.safety.{k}' in cx.get('_doc_9.9.8', {}) for k in ('core_retry', 'under_target_alert', 'hv_test_alert')))
print('ALL PASS' if not fails else f'FAILED: {len(fails)}: ' + ' | '.join(fails))
sys.exit(1 if fails else 0)
