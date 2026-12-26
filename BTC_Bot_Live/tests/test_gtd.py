"""7.2: expiry (GTD) against a mock that behaves like the live CEX.IO server of 2026-11-12, plus the documented and the refusing variants."""
import os, sys, time, json, tempfile, shutil, re
os.environ['BOT_CEX_PUBLIC'] = 'http://127.0.0.1:9104/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = 'http://127.0.0.1:9104/api/spot/rest'
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..', 'app')); sys.path.insert(0, here)
import mock_cex as MK, cexapi as CX, livebot as LB
MK.serve(9104); time.sleep(.3); fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
FIX = re.compile(r'^\d{8}-\d{2}:\d{2}:\d{2}\.\d{3}$')
def open_orders(): return [o for o in MK.ST['orders'].values() if o['status'] in ('NEW', 'PARTIALLY_FILLED')]
def reset(mode, usd=100.):
    with MK.LK:
        MK.ST.update(expire=mode, orders={}, sent=[], bal={'USD': usd, 'BTC': 0.}, exp_shift=0, do429=0)
def newbot(off=None):
    home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); clk = off if off is not None else [0.]
    b = LB.LiveBot(home, cfg=dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01), notify=lambda m: None, log=lambda *a: None, clock=lambda: time.time() + clk[0])
    b.save_keys(MK.KEY, MK.SECRET, 'sub1'); return b, home, clk
def live_on(bot):
    r = bot.set_mode('live', LB.CONFIRM); t = getattr(bot, '_test_thread', None)
    if t: t.join(30)           # the automatic connection test that starts with live mode
    return r
def step_of(r, name): return next((x for x in r['steps'] if x['step'].startswith(name)), None)

# a range buy ends at 23:58 UTC of its day and is not placed after that, so a run that starts in the last minutes of a day waits for the next one (a CI run at 23:59 failed here)
if 86400 - time.time() % 86400 < 420: time.sleep(86400 - time.time() % 86400 + 1)
# 1. the exact failure from the user's diagnostics, now fixed: the text form is sent and accepted
reset('fix'); bot, home, clk = newbot()
r = bot.test_connection(trade=True); g = step_of(r, 'פקודה עם תפוגה')
check('fix: connection test passes', r['ok'], [(x['step'][:14], x['ok'], str(x['detail'])[:60]) for x in r['steps']][4:])
check('fix: expireTime sent as YYYYMMDD-HH:mm:ss.SSS', any(isinstance(x['expireTime'], str) and FIX.match(x['expireTime']) for x in MK.ST['sent']), MK.ST['sent'][-2:])
check('fix: GTD step ok, text format', g and g['ok'] is True and 'טקסט' in g['detail'], g)
check('fix: nothing left open', not open_orders())
# the text form is UTC: the expiry the mock parsed equals the one requested (within 1 s)
cid = 'u1'; ms = int((time.time() + 600) * 1000); api = CX.CexSpot(MK.KEY, MK.SECRET)
d = api.new_order('sub1', cid, 'BUY', 'Limit', amount_base='0.00030000', price='35000.0', tif='GTD', expire_ms=ms)
check('fix: the expiry is read as UTC', abs(MK.ST['orders'][cid]['_exp'] - ms) <= 1, (MK.ST['orders'][cid]['_exp'], ms)); api.cancel(cid)

# 2. the bot in live mode places a real panic-buy bid as GTD
r = live_on(bot); check('fix: live on', r.get('ok'), r)
p0 = MK.px(); w = time.strftime('%Y-%m-%d 00:00', time.gmtime())
plan = dict(t=w, px=p0, twin=dict(value=100., capital=100., core_target=0., decision_day=w[:10], bid=dict(state=1, placed=w, notional=40., level=round(p0 * .9, 1), hold_days=2)), swing=None, short=dict(window=False))
bot.set_plan(plan); bot.step(); bot.step()
b = bot.st['bid']; rec = bot.st['orders'].get(b.get('cid') or '')
check('fix: bid resting on the exchange as GTD', b['state'] == 'resting' and rec and rec['tif'] == 'GTD' and rec['status'] == 'open', (b.get('state'), rec and {k: rec.get(k) for k in ('tif', 'status', 'note')}))
eo = MK.ST['orders'].get(b.get('cid'))
check('fix: exchange holds the bid with the window expiry', eo and abs(eo['_exp'] / 1000 - b['expire']) < 2, (eo and eo['_exp'], b.get('expire')))
check('fix: GTD remembered', bot.st.get('gtd') == dict(mode='fix', ok=True), bot.st.get('gtd'))
bot.set_mode('off'); shutil.rmtree(home)

# 3. an exchange that wants the number (as the documentation says): one refusal, then the number, remembered
reset('ms'); bot, home, clk = newbot()
r = bot.test_connection(trade=True); g = step_of(r, 'פקודה עם תפוגה')
check('ms: connection test passes after one format retry', r['ok'] and g and g['ok'] is True and 'מילישניות' in g['detail'], g)
check('ms: format learned', bot.st.get('gtd', {}).get('mode') == 'ms', bot.st.get('gtd'))
live_on(bot); n0 = len(MK.ST['sent']); bot.set_plan(dict(plan, px=MK.px())); bot.step(); bot.step()
sent = MK.ST['sent'][n0:]
check('ms: the live bid went straight with the number (no extra refusal)', sent and all(isinstance(x['expireTime'], int) for x in sent if x['timeInForce'] == 'GTD'), sent)
check('ms: bid resting', bot.st['bid']['state'] == 'resting', bot.st['bid'].get('state'))
bot.set_mode('off'); shutil.rmtree(home)

# 4. an exchange that refuses GTD entirely: GTC, and the bot cancels at the expiry itself
reset('none'); bot, home, clk = newbot()
r = bot.test_connection(trade=True); g = step_of(r, 'פקודה עם תפוגה')
check('none: connection test still passes (trade works)', r['ok'], [(x['step'][:14], x['ok'], str(x['detail'])[:60]) for x in r['steps']][4:])
check('none: GTD step explains the fallback', g and g['ok'] is None and 'GTC' in g['detail'], g)
check('none: test order cancelled', not open_orders())
live_on(bot); bot.set_plan(dict(plan, px=MK.px())); bot.step(); bot.step()
b = bot.st['bid']; rec = bot.st['orders'].get(b.get('cid') or ''); eo = MK.ST['orders'].get(b.get('cid'))
check('none: bid placed as GTC with the expiry kept by the bot', rec and rec['tif'] == 'GTC' and rec.get('expire_at') and eo and eo.get('timeInForce') == 'GTC' and not eo.get('expireTime'), rec and {k: rec.get(k) for k in ('tif', 'expire_at', 'note')})
check('none: one warning about the fallback', sum('GTD' in e['text'] for e in bot.st['events']) >= 1)
# a swing entry the same way, with a short expiry: the bot cancels it when the time passes
lim = bot.venue.limits(); sp = lim.px_buy(MK.px() * .9); sq = lim.qty(12 / sp)
sr = bot._place('manual', 'buy', sq, sp, tif='GTD', expire_ms=(bot.clock() + 30) * 1000)
check('none: short-expiry order open as GTC', sr and sr['status'] == 'open' and sr['tif'] == 'GTC', sr and sr.get('status'))
clk[0] = 120.; bot.step(); bot.step(); clk[0] = 125.; bot.step()
check('none: the bot cancelled it at its expiry', bot.st['orders'][sr['cid']]['final'] and bot.st['orders'][sr['cid']]['status'] == 'cancelled' and MK.ST['orders'][sr['cid']]['status'] == 'CANCELLED', bot.st['orders'][sr['cid']].get('status'))
check('none: the bid (longer expiry) is still resting', bot.st['bid']['state'] == 'resting' and MK.ST['orders'][b['cid']]['status'] == 'NEW')
clk[0] = b['expire'] - time.time() + 90; bot.step(); bot.step()
check('none: the bid is cancelled after its window', MK.ST['orders'][b['cid']]['status'] == 'CANCELLED' and bot.st['bid']['state'] == 'idle', (MK.ST['orders'][b['cid']]['status'], bot.st['bid']['state']))
bot.set_mode('off'); shutil.rmtree(home)

# 5. a definite refusal (HTTP 4xx) is 'rejected' at once; 429 on an order is retried
reset('fix'); bot, home, clk = newbot(); live_on(bot); bot.set_plan(dict(plan, twin=dict(plan['twin'], bid=dict(state=0)), px=MK.px())); bot.step()
lim = bot.venue.limits(); sp = lim.px_buy(MK.px() * .9); sq = lim.qty(12 / sp)
rr = bot._place('manual', 'buy', sq, sp, tif='GTD', expire_ms=None)
check('4xx: rejected at once (not unknown)', rr and rr['status'] == 'rejected' and rr['final'], rr and (rr['status'], rr.get('note')))
check('4xx: event says the exchange refused', any(e['kind'] == 'reject' for e in bot.st['events']))
MK.ST['do429'] = 1; rr = bot._place('manual', 'buy', sq, sp, tif='GTC')
check('429 on an order: retried and placed', rr and rr['status'] == 'open', rr and (rr['status'], rr.get('note'))); bot.cancel_order(rr['cid']); bot.step()

# 6. an exchange that records a different expiry (e.g. a time-zone mix-up): detected, GTD dropped, the bot keeps the time
MK.ST['exp_shift'] = -7200; rr = bot._place('manual', 'buy', sq, sp, tif='GTD', expire_ms=(bot.clock() + 3 * 3600) * 1000)
check('shift: detected and GTD dropped', bot.venue.gtd is False and any('תפוגה שונה' in e['text'] for e in bot.st['events']), bot.venue.gtd)
MK.ST['exp_shift'] = 0; rr2 = bot._place('manual', 'buy', sq, sp, tif='GTD', expire_ms=(bot.clock() + 3 * 3600) * 1000)
check('shift: next order goes as GTC', rr2 and rr2['tif'] == 'GTC' and MK.ST['orders'][rr2['cid']].get('timeInForce') == 'GTC', rr2 and rr2['tif'])
bot.step(); bot.step(); check('reconcile ok', (bot.st.get('reconcile') or {}).get('ok'), bot.st.get('reconcile'))
st = json.dumps(bot.st); check('secret not in state', MK.SECRET not in st)
bot.set_mode('off'); shutil.rmtree(home)
# 7. a failing test names the step in the result and the log (was 'None')
reset('fix', usd=5.); bot, home, clk = newbot(); logs = []; bot.log = lambda *a: logs.append(' '.join(map(str, a)))
r = bot.test_connection(trade=True)
check('failing test names the failed step', not r['ok'] and r.get('error') and 'אין מספיק דולרים' in r['error'], r.get('error'))
check('log line carries the reason', any('נכשלה —' in x and 'דולרים' in x for x in logs), logs[-1:])
shutil.rmtree(home)
# 8. rebase when bitcoin left the account: the parts are cut too, so the books match (found in the 7.2 engine run)
reset('fix'); bot, home, clk = newbot(); live_on(bot); bot.step()
bot.st['manual']['lot'] = .00016078; bot.st['swing'].update(state='holding', lot=.0001); bot.st['core']['btc'] = .0002
r = bot.rebase()          # V0.11 (live.safety.books_first): without points for the list of finished orders he is asked to press again
for _ in range(12):
    if not r['ok']: clk[0] += 35.; bot.step(); r = bot.rebase()
bot.step(); bot.step()
check('rebase cuts the parts when BTC left', r.get('ok') and bot.st['manual']['lot'] == 0 and bot.st['swing']['lot'] == 0 and bot.st['swing']['state'] == 'idle' and bot.st['core']['btc'] == 0, (bot.st['manual'], bot.st['swing'].get('state')))
check('reconcile ok after rebase', (bot.st.get('reconcile') or {}).get('ok') and not bot.st['halts'], (bot.st.get('reconcile'), bot.st['halts']))
bot.set_mode('off'); shutil.rmtree(home)
print('RESULT', 'ALL PASS' if not fails else f'{len(fails)} FAIL: {fails}')
