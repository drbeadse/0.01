"""9.9.5: a second copy of the bot on the same exchange account (twin guard), the on-chain data on by default with a one-time migration,
the expected-change note instead of the integrity alarm when the on-chain source changes, and the research results shown only when they passed."""
import os, sys, time, json, tempfile, shutil, re, importlib
os.environ['BOT_CEX_PUBLIC'] = 'http://127.0.0.1:9195/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = 'http://127.0.0.1:9195/api/spot/rest'
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP); sys.path.insert(0, here)
import mock_cex as MK, livebot as LB
MK.serve(9195); time.sleep(.3); fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()

def order(cid, side, q, p, status='NEW', filled=0.):
    return dict(clientOrderId=cid, symbol='BTC-USD', side=side, orderType='Limit', amountCcy1=f'{q:.8f}', price=f'{p:.1f}', timeInForce='GTC', orderId=str(700 + len(MK.ST['orders'])),
                status=status, executedAmountCcy1=filled, executedAmountCcy2=filled * p, feeAmount=0., feeCurrency='USD', _exp=None, expireTime=None,
                serverCreateTimestamp=int(time.time() * 1000))
def reset():
    with MK.LK: MK.ST.update(orders={}, sent=[], bal={'USD': 500., 'BTC': .002}, foreign=[], do429=0, only_spaced=False, strict_types=True, candle_422=0, type_refused=0, px_fix=64000.)
PLAN = dict(t='x', px=64000.)
def iso(t): import pandas as pd_; return pd_.Timestamp(t, unit='s', tz='UTC').strftime('%Y-%m-%d %H:%M:%S+00:00')
def core_plan(target=.5, day='2026-11-22'):
    return dict(t=iso(time.time()), px=64000., twin=dict(value=1000., capital=1000., core_target=target, decision_day=day, bid=dict(state=0)), short=dict(window=False))
def bl_sent(n0): return [x['clientOrderId'] for x in MK.ST['sent'][n0:] if str(x.get('clientOrderId') or '').startswith('bl') and not str(x.get('clientOrderId')).startswith('bltest')]
def live_bot(cfg=None):
    home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); pushed = []
    # V0.08: these checks are of the twin guard and the stale cancel, so the 15-minute hold of an unknown order is off here (tested in test_v008_safety)
    c_ = dict(dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01), **(cfg or {})); c_['safety'] = dict(dict(stale_hold_s=0), **(c_.get('safety') or {}))
    b = LB.LiveBot(home, cfg=c_, notify=lambda m: pushed.append(m), log=lambda *a: None)
    b.save_keys(MK.KEY, MK.SECRET, 'sub1'); b.set_plan(dict(PLAN))
    b.set_mode('live', LB.CONFIRM); t_ = getattr(b, '_test_thread', None); (t_.join(30) if t_ else None); b.set_plan(dict(PLAN))
    return b, pushed
def steps(b, n=3):
    for _ in range(n): b._bal_t = 0; b.st['_ext_scan'] = 0; b.step(); time.sleep(.1)
def cid_at(pre, t): return f'{pre}{int(t * 1000)}{37}'

# ---------- 1. twin guard (safety.twin_guard)
check('1a. the send time is read back from a bot order id', abs(LB.LiveBot._cid_time('blco179469636615355') - 1794696366.153) < 1e-6 and LB.LiveBot._cid_time('manual-1') is None
      and LB.LiveBot._cid_time('ch179469636615355') is None, LB.LiveBot._cid_time('blco179469636615355'))
check('1a. twin is a blocking halt that needs its own phrase', 'twin' in LB.HALT_BLOCK and 'twin' in LB.HALT_HARD and LB.TWIN_CONFIRM != LB.RESUME_CONFIRM and LB.DEF['safety']['twin_guard'] is True)

reset(); bot, pushed = live_bot()
c_old = cid_at('blco', bot._boot - 3600)                        # sent an hour before this copy started: a stale order of an earlier run
with MK.LK: MK.ST['orders'][c_old] = order(c_old, 'BUY', .0002, 30000.)
steps(bot)
with MK.LK: st_old = MK.ST['orders'][c_old]['status']
check('1b. an order of the bot from before this copy started is still cancelled as stale (no twin halt)', st_old == 'CANCELLED' and not any(h['kind'] == 'twin' for h in bot.st['halts']),
      (st_old, bot.st['halts']))
c_tw = cid_at('blbi', bot._boot + 600)                          # sent 10 minutes after this copy started, by someone else
with MK.LK: MK.ST['orders'][c_tw] = order(c_tw, 'BUY', .0003, 31000.)
steps(bot)
with MK.LK: st_tw = MK.ST['orders'][c_tw]['status']
hk = [h['kind'] for h in bot.st['halts']]
check('1c. an unknown bot order sent after this copy started: left alone at the exchange (not cancelled)', st_tw == 'NEW', st_tw)
check('1c. ... and this copy stops with a twin halt and a push message that names the order and the phrase', 'twin' in hk and any(c_tw in str(p) and LB.TWIN_CONFIRM in str(p) for p in pushed), (hk, pushed[-1:]))
check('1c. ... recorded in twin_seen and not re-examined every step', [x['cid'] for x in bot.st.get('twin_seen') or []] == [c_tw] and c_tw in bot.st['ext_seen'] and c_tw not in bot.st['orders'])
n0 = len(MK.ST['sent']); bot.set_plan(core_plan(.75, '2026-11-23')); steps(bot)
check('1d. while the twin halt holds, the core sends nothing (its plan asks for a buy)', bl_sent(n0) == [], bl_sent(n0))
r1 = bot.resume(); r2 = bot.resume(confirm=LB.RESUME_CONFIRM)
check('1e. "resume" alone, or with the balance phrase, does not lift it and names the twin phrase', not r1['ok'] and r1.get('need_confirm') == LB.TWIN_CONFIRM and not r2['ok'] and r2.get('need_confirm') == LB.TWIN_CONFIRM, (r1, r2))
r3 = bot.resume(confirm=LB.TWIN_CONFIRM)
check('1f. the twin phrase lifts it, and the answer no longer says a halt is active', r3['ok'] and not any(h['kind'] == 'twin' for h in bot.st['halts']) and 'עצירה פעילה' not in str(r3.get('note') or ''), r3)
c_left = cid_at('blsw', bot._boot + 700)                          # another leftover of the closed copy, never seen before, sent before the phrase
with MK.LK: MK.ST['orders'][c_left] = order(c_left, 'SELL', .0001, 90000.)
bot._twin_after = bot._boot + 800; steps(bot)                   # (the phrase is at boot + 800 s in this test's time; both orders are older)
with MK.LK: st_left = MK.ST['orders'][c_left]['status']; st_tw2 = MK.ST['orders'][c_tw]['status']
check('1g. after the phrase, the order that caused the halt is cancelled as a leftover (it is out of ext_seen again)', st_tw2 == 'CANCELLED' and c_tw not in bot.st['ext_seen'], st_tw2)
check('1g. ... and so is a leftover never seen before; no new halt', st_left == 'CANCELLED' and not any(h['kind'] == 'twin' for h in bot.st['halts']), (st_left, bot.st['halts']))
c_new = cid_at('blbi', bot._twin_after + 1000)                  # sent well after the phrase
with MK.LK: MK.ST['orders'][c_new] = order(c_new, 'BUY', .0002, 30000.)
steps(bot)
check('1g. an order of the other copy sent after the phrase stops this copy again', any(h['kind'] == 'twin' for h in bot.st['halts']), bot.st['halts'])
bot.stop = True

# the bot's own connection-test order, open while a step runs, is not a twin
reset(); bot, pushed = live_bot(); bot._boot -= 1000; bot._twin_after = bot._boot
real_place = LB.RealVenue.place; seen_ = {}
def place_and_step(self, cid, *a, **k):
    r_ = real_place(self, cid, *a, **k)
    if str(cid).startswith('bltest') and not seen_:
        seen_['cid'] = cid
        with MK.LK: MK.ST['orders'][next(k_ for k_, o_ in MK.ST['orders'].items() if o_['clientOrderId'] == cid)]['serverCreateTimestamp'] = int((bot._boot + 900) * 1000)
        bot._bal_t = 0; bot.step()
    return r_
LB.RealVenue.place = place_and_step
try: bot.test_connection(trade=True)
finally: LB.RealVenue.place = real_place
check('1l. a step that sees this copy\'s own connection-test order open (exchange time after the start) does not halt', seen_.get('cid') in bot._my_cids and not any(h['kind'] == 'twin' for h in bot.st['halts']),
      (seen_, bot.st['halts']))
bot.stop = True

# a copy that was off: leftovers of a copy closed meanwhile are stale when it turns live
reset(); home_off = tempfile.mkdtemp(); os.makedirs(f'{home_off}/state')
b_off = LB.LiveBot(home_off, cfg=dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01, safety=dict(stale_hold_s=0)), notify=lambda m: None, log=lambda *a: None); b_off.save_keys(MK.KEY, MK.SECRET, 'sub1')
b_off._boot -= 3600; b_off._twin_after = b_off._boot
c_lo = cid_at('blha', b_off._boot + 1200)                         # sent by the old copy 20 minutes after this one started, while this one was off
with MK.LK: MK.ST['orders'][c_lo] = order(c_lo, 'BUY', .0002, 30000.)
b_off.set_plan(dict(PLAN)); r_ = b_off.set_mode('live', LB.CONFIRM); t_ = getattr(b_off, '_test_thread', None); (t_.join(30) if t_ else None)
with MK.LK: st_lo = MK.ST['orders'][c_lo]['status']
check('1m. a copy that was off turns live: an order sent before that is a leftover (cancelled), not a twin', r_.get('ok') and st_lo == 'CANCELLED' and not any(h['kind'] == 'twin' for h in b_off.st['halts']),
      (r_, st_lo, b_off.st['halts']))
b_off.stop = True

# a twin halt survives a restart: the other copy's orders are still left alone until the phrase
reset(); bot, pushed = live_bot(); home_r = bot.home; bot._boot -= 2000; bot._twin_after = bot._boot      # this copy has run for a while
c_t1 = cid_at('blbi', bot._boot + 600)                             # the other copy's order, 23 minutes ago
with MK.LK: MK.ST['orders'][c_t1] = order(c_t1, 'BUY', .0003, 31000.)
steps(bot); bot.stop = True
b2 = LB.LiveBot(home_r, cfg=dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01, safety=dict(stale_hold_s=0)), notify=lambda m: None, log=lambda *a: None)
c_t2 = cid_at('blha', b2._boot - 30)                               # the other copy sent this 30 s before the restart
with MK.LK: MK.ST['orders'][c_t2] = order(c_t2, 'SELL', .0001, 95000.)
b2.set_plan(dict(PLAN)); steps(b2)
with MK.LK: st_t2 = MK.ST['orders'][c_t2]['status']
check('1n. after a restart under the twin halt, an order of the other copy sent before the restart is not cancelled', any(h['kind'] == 'twin' for h in b2.st['halts']) and st_t2 == 'NEW', (b2.st['halts'], st_t2))
b2.resume(confirm=LB.TWIN_CONFIRM); steps(b2)
with MK.LK: st_t1 = MK.ST['orders'][c_t1]['status']; st_t2 = MK.ST['orders'][c_t2]['status']
check('1n. ... after the phrase both are cancelled as leftovers', st_t1 == 'CANCELLED' and st_t2 == 'CANCELLED', (st_t1, st_t2))
b2.stop = True

# the core places real orders without a halt (so 1d means something)
reset(); bot, pushed = live_bot(); n0 = len(MK.ST['sent']); bot.set_plan(core_plan(.75, '2026-11-23')); steps(bot)
check('1o. without a halt the same plan sends a core order (the control for 1d)', len(bl_sent(n0)) >= 1, MK.ST['sent'][n0:])
# divergence: the twin's jump at an on-chain change goes into the offset
tw_ = dict(core_plan(.75, '2026-11-23')); bot.set_plan(tw_); steps(bot, 1); d0 = bot.st.get('divergence_pct'); raw0 = bot.st.get('div_raw')
tw_ = core_plan(.75, '2026-11-23'); tw_['twin'].update(value=1100., basis='2026-11-22T01:00:00'); bot.set_plan(tw_); steps(bot, 1)
check('1p. an on-chain change on purpose (plan twin.basis): the twin\'s jump of 10 points is not a divergence', d0 is not None and abs(bot.st.get('divergence_pct') - d0) < .5 and abs(bot.st.get('div_offset') + 10.) < .5,
      (d0, raw0, bot.st.get('divergence_pct'), bot.st.get('div_offset')))
tw_ = core_plan(.75, '2026-11-23'); tw_['twin'].update(value=1150., basis='2026-11-22T01:00:00'); bot.set_plan(tw_); steps(bot, 1)
check('1p. ... a later move of the twin with the same basis still counts', abs(bot.st.get('divergence_pct') - (d0 - 5.)) < .6, (d0, bot.st.get('divergence_pct')))
bot.stop = True

reset(); bot, pushed = live_bot()
c_own = bot._new_id('blco', bot.st['orders']); t_own = LB.LiveBot._cid_time(c_own)
with MK.LK: MK.ST['orders'][c_own] = order(c_own, 'BUY', .0002, 30000.)
bot._boot -= 1000; bot._twin_after = bot._boot                                   # as if this copy started long before it sent it
steps(bot)
with MK.LK: st_own = MK.ST['orders'][c_own]['status']
check('1h. an order this process sent itself but the books lost (a mode reset) is never taken for a twin', st_own == 'CANCELLED' and not any(h['kind'] == 'twin' for h in bot.st['halts']), (st_own, bot.st['halts']))
c_f = cid_at('blco', bot._boot + 1500)
with MK.LK: MK.ST['orders'][c_f] = order(c_f, 'BUY', .0002, 64000., status='FILLED', filled=.0002); MK.ST['bal']['BTC'] += .0002
steps(bot)
check('1i. a filled order of another copy found in the archive (never seen open) also stops this copy', any(h['kind'] == 'twin' for h in bot.st['halts']), bot.st['halts'])
bot.stop = True

reset(); bot, pushed = live_bot(dict(safety=dict(twin_guard=False)))
c_tw2 = cid_at('blbi', bot._boot + 600)
with MK.LK: MK.ST['orders'][c_tw2] = order(c_tw2, 'BUY', .0003, 31000.)
steps(bot)
with MK.LK: st2 = MK.ST['orders'][c_tw2]['status']
check('1j. safety.twin_guard false brings 9.9.4 back (cancelled as stale, no halt)', st2 == 'CANCELLED' and not any(h['kind'] == 'twin' for h in bot.st['halts']), (st2, bot.st['halts']))
bot.stop = True
# 9.9.5 second review: every way a twin halt is lifted takes every twin order seen out of ext_seen, and own archived orders are not twins
reset(); bot, pushed = live_bot(); bot._boot -= 2000; bot._twin_after = bot._boot
c_m = cid_at('blbi', bot._boot + 600)
with MK.LK: MK.ST['orders'][c_m] = order(c_m, 'BUY', .0003, 31000.)
steps(bot); tw_on = any(h['kind'] == 'twin' for h in bot.st['halts'])
r_off = bot.set_mode('off'); r_live = bot.set_mode('live', LB.CONFIRM); t_ = getattr(bot, '_test_thread', None); (t_.join(30) if t_ else None); bot.set_plan(dict(PLAN)); steps(bot)
with MK.LK: st_m = MK.ST['orders'][c_m]['status']
check('1q. a twin halt removed by a mode change (off, then live with its phrase): the closed copy\'s order seen in the halt is cancelled as a leftover',
      tw_on and r_off.get('ok') and r_live.get('ok') and st_m == 'CANCELLED' and c_m not in bot.st['ext_seen'] and not any(h['kind'] == 'twin' for h in bot.st['halts']), (tw_on, r_off, r_live, st_m))
bot.stop = True
# 9.9.5 third review: a mode switch that fails changes nothing, so the twin halt and the other copy's orders stay
reset(); bot, pushed = live_bot(); bot._boot -= 2000; bot._twin_after = bot._boot
c_v = cid_at('blbi', bot._boot + 600)
with MK.LK: MK.ST['orders'][c_v] = order(c_v, 'BUY', .0003, 31000.)
steps(bot); tw_on = any(h['kind'] == 'twin' for h in bot.st['halts']); ta0 = bot._twin_after; ven0 = bot.venue
def bad_q(): raise RuntimeError('429 Too many requests')
bot.sim_quote = bad_q; r_sh = bot.set_mode('shadow'); bot.sim_quote = None
n0 = len(MK.ST['sent']); bot.set_plan(core_plan(.5, '2026-11-23')); steps(bot)
with MK.LK: st_v = MK.ST['orders'][c_v]['status']
check('1v. a switch to shadow whose quote fails: nothing changes, the twin halt stays and the other copy\'s order is not cancelled',
      tw_on and not r_sh.get('ok') and bot.st['mode'] == 'live' and bot.venue is ven0 and bot._twin_after == ta0 and any(h['kind'] == 'twin' for h in bot.st['halts'])
      and c_v in bot.st['ext_seen'] and st_v == 'NEW' and not bl_sent(n0) and bot.st.get('start_equity'), (r_sh, bot.st['mode'], bot.st['halts'], st_v, bl_sent(n0)))
class BadPub:
    def pairs(self): raise RuntimeError('429 Too many requests')
    def __getattr__(self, k): raise RuntimeError('429 Too many requests')
pub0 = bot.public; bot.public = BadPub(); lim0 = bot.st.get('limits'); bot.st['limits'] = None
try: r_sh2 = bot.set_mode('shadow'); exc_ = None
except Exception as e: r_sh2 = {}; exc_ = e
bot.public = pub0; bot.st['limits'] = lim0 if bot.st.get('limits') is None else bot.st['limits']
n0 = len(MK.ST['sent']); steps(bot)
with MK.LK: st_v = MK.ST['orders'][c_v]['status']
check('1v. ... also when the pair limits cannot be read (9.9.4 raised and kept trading real money under "shadow")',
      exc_ is None and not r_sh2.get('ok') and bot.st['mode'] == 'live' and isinstance(bot.venue, LB.RealVenue) and any(h['kind'] == 'twin' for h in bot.st['halts']) and st_v == 'NEW' and not bl_sent(n0),
      (exc_, r_sh2, bot.st['mode'], type(bot.venue).__name__, st_v))
lost_c = 'blco' + '9' * 15
with bot.lock: bot.st['orders'][lost_c] = dict(cid=lost_c, lost=True, side='BUY', qty=.0001, price=30000., state='lost', t=bot.clock())
pushed.clear(); bot.sim_quote = bad_q
for _ in range(3): r_f = bot._switch_mode('shadow', 'live', None, None)
bot.sim_quote = None; n_lost_fail = sum('נעלמו ממעקב' in str(p_) for p_ in pushed)
check('1v. ... a switch that keeps failing does not repeat the lost-orders warning (it comes once the switch works)', not r_f.get('ok') and n_lost_fail == 0 and lost_c in bot.st['orders'], (r_f, n_lost_fail))
with bot.lock: bot.st['orders'].pop(lost_c, None)
bot.stop = True
reset(); bot, pushed = live_bot(); bot._boot -= 5000; bot._twin_after = bot._boot
c_tp = cid_at('blha', bot._boot + 600)                              # the other copy's take-profit sell, resting
with MK.LK: MK.ST['orders'][c_tp] = order(c_tp, 'SELL', .0001, 99000.)
steps(bot, 1)
ch_ = [cid_at('blch', bot._boot + 700 + 10 * i) for i in range(60)]   # then 60 re-priced orders of the other copy, each a new id
with MK.LK:
    for c_ in ch_: MK.ST['orders'][c_] = order(c_, 'BUY', .0001, 30000.)
steps(bot, 1)
with MK.LK:
    for c_ in ch_: MK.ST['orders'][c_]['status'] = 'CANCELLED'
in_seen = c_tp in [x['cid'] for x in bot.st.get('twin_seen') or []]
bot.resume(confirm=LB.TWIN_CONFIRM); steps(bot)
with MK.LK: st_tp = MK.ST['orders'][c_tp]['status']
check('1r. more than 50 orders of the other copy in the halt: the oldest (a resting take-profit sell) is still cancelled after the phrase',
      len(bot.st.get('twin_seen') or []) == 50 and not in_seen and st_tp == 'CANCELLED' and c_tp not in bot.st['ext_seen'] and not bot.st.get('twin_ext'), (in_seen, st_tp))
bot.stop = True
reset(); bot, pushed = live_bot(); bot._boot -= 2000; bot._twin_after = bot._boot
c_tw3 = cid_at('blbi', bot._boot + 600)
with MK.LK: MK.ST['orders'][c_tw3] = order(c_tw3, 'BUY', .0003, 31000.)
steps(bot, 1)
own_old = [cid_at('blha', bot._boot - 86400 * (4 + i / 7.)) for i in range(60)]   # this copy's own filled orders of earlier runs, out of the books
with MK.LK:
    for c_ in own_old: MK.ST['orders'][c_] = order(c_, 'SELL', .0001, 70000., status='FILLED', filled=.0001)
steps(bot)
ts_ = [x['cid'] for x in bot.st.get('twin_seen') or []]
check('1s. in a twin halt, this copy\'s own filled orders of earlier runs in the archive are not taken for the other copy\'s', ts_ == [c_tw3] and not (set(own_old) & set(bot.st.get('twin_ext') or [])), ts_[:5])
bot.resume(confirm=LB.TWIN_CONFIRM); steps(bot)
with MK.LK: st_3 = MK.ST['orders'][c_tw3]['status']
check('1s. ... and after the phrase the other copy\'s order is cancelled', st_3 == 'CANCELLED', st_3)
bot.stop = True
# the divergence offset belongs to one start, and is measured only against the step just before
reset(); bot, pushed = live_bot()
bot.set_plan(core_plan(.0, '2026-11-23')); steps(bot, 1)
tw_ = core_plan(.0, '2026-11-23'); tw_['twin'].update(value=1100., basis='2026-11-22T01:00:00'); bot.set_plan(tw_); steps(bot, 1); off1 = bot.st.get('div_offset')
bot.set_mode('off'); r_l = bot.set_mode('live', LB.CONFIRM); t_ = getattr(bot, '_test_thread', None); (t_.join(30) if t_ else None)
tw_ = core_plan(.0, '2026-11-23'); tw_['twin'].update(basis='2026-11-22T01:00:00'); bot.set_plan(tw_); pushed.clear(); steps(bot, 2)
check('1t. a fresh live start: the offset of the earlier run is gone, so a twin equal to the account shows no gap', off1 is not None and abs(off1 + 10.) < .5 and r_l.get('ok') and not bot.st.get('div_offset')
      and abs(bot.st.get('divergence_pct') or 0.) < 1. and not any('פער של' in str(p_) for p_ in pushed), (off1, bot.st.get('div_offset'), bot.st.get('divergence_pct')))
d1 = bot.st.get('divergence_pct'); bot.st['div_raw_t'] = bot.clock() - 3600                    # the last step was an hour ago (the engine or this copy was stopped)
tw_ = core_plan(.0, '2026-11-23'); tw_['twin'].update(value=1100., basis='2026-11-23T01:00:00'); bot.set_plan(tw_); steps(bot, 1)
check('1u. a new basis after a pause: the old gap is not taken as the jump (no offset), the change is shown in the gap and said in the log',
      not bot.st.get('div_offset') and abs(bot.st.get('divergence_pct') - (d1 - 10.)) < .6 and bot.st.get('div_basis') == '2026-11-23T01:00:00'
      and any('כשהבוט לא רץ' in e_['text'] for e_ in bot.st['events'][-5:]), (bot.st.get('div_offset'), d1, bot.st.get('divergence_pct')))
# 9.9.5 third review: the step before was recent, but the plan it was measured against had stood still for an hour (the engine sent none)
tw_ = core_plan(.0, '2026-11-23'); tw_['twin'].update(value=1100., basis='2026-11-23T01:00:00'); bot.set_plan(tw_); steps(bot, 1)
bot.plan_at -= 3600; steps(bot, 1); d2 = bot.st.get('divergence_pct'); n_ev = len(bot.st['events'])
tw_ = core_plan(.0, '2026-11-23'); tw_['twin'].update(value=1150., basis='2026-11-24T01:00:00'); bot.set_plan(tw_); steps(bot, 1)
check('1w. a new basis after a stretch with no new plan: the gap against the stale twin is not taken as the jump, and the log says so',
      not bot.st.get('div_offset') and abs(bot.st.get('divergence_pct') - (d2 - 5.)) < .6 and bot.st.get('div_basis') == '2026-11-24T01:00:00'
      and any('לא קיבל תוכנית עדכנית' in e_['text'] for e_ in bot.st['events'][n_ev:]), (bot.st.get('div_offset'), d2, bot.st.get('divergence_pct')))
bot.stop = True
check('1k. the live page shows the twin phrase', 'twin_confirm' in src('live.html') and 'twin_confirm=TWIN_CONFIRM' in src('livebot.py'))

# ---------- 2. the on-chain data on by default, and the one-time migration of the old default (engine.migrate_995)
from eng993 import make_home, import_engine
import numpy as np, pandas as pd
home = make_home(dict(telegram_token='T', telegram_chat_id='1', data=dict(onchain_live=False)))       # an upgraded install: 9.9.4's default still in config.json
E = import_engine(home); sent = []; E.tg = lambda t: sent.append(t); E.tg_send = lambda t: None
cfg_now = json.load(open(f'{home}/config.json', encoding='utf-8'))
check('2a. an install that still has false from 9.9.4 is switched on, once, and the record is written', E.MIGR995 and E.MIGR995.get('changed') and cfg_now['data']['onchain_live'] is True
      and os.path.exists(f'{home}/state/migr_995.json') and E.DQF('onchain_live', True) is True, (E.MIGR995, cfg_now['data'].get('onchain_live')))
check('2a. ... the rest of config.json is kept as it was', cfg_now.get('telegram_chat_id') == '1' and isinstance(cfg_now.get('live'), dict) and cfg_now['data'].get('onchain_check_days') == 0)
E.conf['data']['onchain_live'] = False
check('2b. the migration does not run again: a false you set later stays', E.migrate_995() is None and E.conf['data']['onchain_live'] is False)
os.remove(f'{home}/state/migr_995.json'); E.conf.setdefault('engine_safety', {})['onchain_default_migrate'] = False
check('2c. engine_safety.onchain_default_migrate false: config.json is not touched', E.migrate_995() is None and E.conf['data']['onchain_live'] is False
      and json.load(open(f'{home}/config.json', encoding='utf-8'))['data']['onchain_live'] is True)
E.conf['engine_safety']['onchain_default_migrate'] = True; E.conf['data']['onchain_live'] = True
E.conf['data'].pop('onchain_live')
cm0_ = E.cm_frozen(); last0 = cm0_.index.max(); tail_ix = pd.date_range(last0 - pd.Timedelta(days=40), last0 + pd.Timedelta(days=5), freq='D', tz='UTC')
lvx = pd.DataFrame({c_: cm0_[c_].reindex(tail_ix).ffill().values for c_ in E.CM_FEAT if c_ in cm0_.columns}, index=tail_ix)
lvx.index = lvx.index.strftime('%Y-%m-%d'); lvx.index.name = 'time'; lvx.to_csv(E.CML)
E.OCK['res'] = None; k_ = E.cm_overlap_key(cm0_, E.cm_live_frame()); json.dump(dict(ok=True, key=k_, match_pct=100., n_days=40), open(E.OCKF, 'w'))
cm_, oci_ = E.cm_frame()
check('2d. with no onchain_live key at all and a passed check, the core reads frozen + cm_live (default on)', oci_.get('on') is True and oci_.get('source') == 'frozen+cm_live' and cm_.index.max() > last0
      and set(E.OCK.get('tail') or {}) == {str(d_.date()) for d_ in tail_ix if d_ > last0}, (oci_, list(E.OCK.get('tail') or {})[:3]))
os.remove(E.CML); os.remove(E.OCKF); E.OCK['res'] = None; E.OCK.pop('tail', None)
E.conf['data']['onchain_live'] = True
ex_ = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8'))
check('2e. a fresh install (config.example.json) has it on, and the new switches', ex_['data']['onchain_live'] is True and ex_['engine_safety'].get('onchain_default_migrate') is True
      and ex_['engine_safety'].get('onchain_expected_change') is True and ex_['engine_safety'].get('dvol_bands') is True and ex_['live']['safety'].get('twin_guard') is True and '_doc_9.9.5' in ex_)
check('2f. the migration notice is sent once at start and shown on the main page', "MIGR995.get('changed')" in src('engine.py') and 'migr995' in src('index.html'))

# ---------- 3. an on-chain change on purpose: one note instead of the integrity alarms (oc_note_change, integrity_alarms)
pr_live = dict(onchain=dict(source='frozen+cm_live'), day='2026-11-20'); pr_fz = dict(onchain=dict(source='frozen'), day='2026-11-20')
def fresh_oc():
    for f_ in (E.OCUF, E.OCKF):
        if os.path.exists(f_): os.remove(f_)
    E.OCK.pop('expect', None); E.OCK['res'] = None
fresh_oc(); E.OCK['tail'] = {'2026-11-01': [2.1, 1.0], '2026-11-02': [2.2, 1.1]}
w = E.oc_note_change(pr_live)
check('3a. the first 9.9.5 prep with live data (no record, no earlier check = frozen before): expected for every account', w and 'השתנה' in w and all(E.oc_expected(a_) for a_ in E.OC_ACCTS), w)
sent.clear(); E.S['error'] = None
E.integrity_alarms((('V7', 12), ('V6', 0), ('V5', None), ('V4', 3), ('V3', 0), ('D', -1)))
check('3b. one informational note naming what changed; no alarm text, no page error', len(sent) == 1 and sent[0].startswith('ℹ️') and 'V7: 12' in sent[0] and 'V4: 3' in sent[0]
      and 'לבדוק את הנתונים' not in sent[0] and not E.S.get('error') and (E.S.get('onchain_change') or {}).get('changed'), (sent, E.S.get('error')))
check('3b. ... the accounts that compared are done; V5 (its block failed this bar) and the control, V8 and swing accounts still expect it',
      not E.oc_expected('V7') and not E.oc_expected('V4') and E.oc_expected('V5') and E.oc_expected('ctrl') and E.oc_expected('s1'), (E.OCK.get('expect') or {}).get('pending'))
on_disk = json.load(open(E.OCUF, encoding='utf-8')).get('expect') or {}
check('3c. the pending expectation is saved with the record', sorted(on_disk.get('pending') or []) == sorted((E.OCK.get('expect') or {}).get('pending') or []), on_disk)
E.OCK.pop('expect', None); E.oc_restore()
check('3c. ... and comes back after a restart (the window closed before the history block ran)', E.oc_expected('V5') and not E.oc_expected('V7'), (E.OCK.get('expect') or {}).get('pending'))
sent.clear(); E.integrity_alarms((('V7', 2), ('V5', 4)))
check('3d. the next bar: V5\'s expected change is a note; a change in V7 (which already compared) is a real alarm again', any(t_.startswith('ℹ️') and 'V5: 4' in t_ for t_ in sent)
      and any(t_.startswith('⚠️ 2 החלטות קודמות של V7 השתנו') for t_ in sent) and E.S.get('error') == 'החלטות קודמות של V7 השתנו', sent)
for a_ in ('ctrl', 'v8', 's1'): E.oc_consume(a_)
check('3e. when the last account compared, the expectation ends (in memory and on disk)', not E.oc_expected() and json.load(open(E.OCUF, encoding='utf-8')).get('expect') is None)
E.OCK['expect'] = dict(why='x', t='x', t0=time.time() - E.OC_EXPECT_MAX_S - 5, t_last=time.time() - 60, run_s=E.OC_EXPECT_MAX_S - 30., pending=['s1']); E.oc_consume('V7'); still_ = E.oc_expected('s1'); E.oc_expire()
check('3e. ... and after 6 hours even if an account never compared (at the start of a bar, not by another account\'s consume)', still_ and not E.oc_expected())
E.OCK['expect'] = dict(why='x', t='x', t0=time.time() - 8 * 3600, t_last=time.time() - 7 * 3600, run_s=3600., pending=['s1']); E.oc_expire(); still_ = E.oc_expected('s1')
x_ = dict(E.OCK.get('expect') or {}); E.OCK.pop('expect', None)
check('3u. the PC slept 7 hours with the bot open: the sleep is not run time, so the swing account still expects the change', still_ and abs(x_.get('run_s', 0) - 3600 - E.OC_RUN_STEP_MAX_S) < 2, x_)
sent.clear(); E.S['error'] = None; E.integrity_alarms((('V7', 0), ('V6', 3), ('D', 5)))
check('3f. with nothing expected, the alarms are exactly 9.9.4\'s (V6: page only; D: no name)', sent == ['⚠️ 5 החלטות קודמות השתנו. לבדוק את הנתונים.'] and E.S.get('error') == 'החלטות קודמות השתנו', (sent, E.S.get('error')))
w = E.oc_note_change(dict(pr_live, day='2026-11-04'))
check('3g. the next prep with the same source and the same days: nothing expected', w is None and not E.oc_expected(), w)
E.OCK['tail'] = {'2026-11-01': [2.1, 1.0], '2026-11-02': [2.25, 1.1], '2026-11-03': [2.3, 1.2]}
w = E.oc_note_change(dict(pr_live, day='2026-11-05'))
check('3h. Coin Metrics revised a day the last prep\'s decisions read (2026-11-02, prep 2026-11-04): expected, and says which days; the new day 2026-11-03 is not counted',
      w and 'Coin Metrics' in w and '1 ימים' in w and '2026-11-02 עד 2026-11-02' in w and E.oc_expected(), w)
E.OCK.pop('expect', None); E.oc_consume('x')
E.OCK['tail'] = {'2026-11-01': [2.1, 1.0], '2026-11-02': [2.25, 1.1], '2026-11-03': [2.3, 1.2], '2026-11-04': [2.4, 1.3]}
json.dump(dict(json.load(open(E.OCUF, encoding='utf-8')), tail={'2026-11-01': [2.1, 1.0], '2026-11-02': [2.25, 1.1], '2026-11-04': [2.4, 1.3]}, day='2026-11-21'), open(E.OCUF, 'w'))
w = E.oc_note_change(dict(pr_live, day='2026-11-22'))
check('3i. a day that was missing at the last prep and came in later (2026-11-03) is a change too', w and '2026-11-03' in w and E.oc_expected(), w)
E.OCK.pop('expect', None); w = E.oc_note_change(pr_fz)
check('3j. back to the frozen file (a check failed): also expected', w and E.oc_expected(), w)
fresh_oc(); json.dump(dict(ok=True, key='k'), open(E.OCKF, 'w')); MG0 = E.MIGR995; E.MIGR995 = dict(changed=False)
w = E.oc_note_change(pr_live)
check('3k. no record but a passed check from before (live on-chain was already on in 9.9.4): no false "change"', w is None and not E.oc_expected(), w)
E.MIGR995 = MG0; fresh_oc(); E.conf['engine_safety']['onchain_expected_change'] = False
w = E.oc_note_change(pr_live)
check('3l. engine_safety.onchain_expected_change false: 9.9.4 (the alarm stays)', not E.oc_expected())
E.conf['engine_safety']['onchain_expected_change'] = True; fresh_oc()
es_ = src('engine.py')
check('3m. the loop calls one place for V7..D, the control, V8 and swing accounts consume the expectation, the old alarm lines are gone, and the recomputed past is not sent as new trades',
      es_.count('integrity_alarms((') == 1 and "oc_consume('ctrl')" in es_ and "oc_consume('v8')" in es_ and "oc_consume('s1')" in es_ and "החלטות קודמות של V5 השתנו. לבדוק" not in es_
      and "if not (oc_expected('V7') and ch7 not in (None,0)):" in es_ and 'oc_note_change(pr)' in es_ and 'oc_restore()' in es_)
cm0 = pd.DataFrame(dict(CapMVRVCur=[1., 2.], HashRate=[5., 6.]), index=pd.DatetimeIndex(['2026-05-22', '2026-05-23'], tz='UTC'))
cmm = pd.concat([cm0, pd.DataFrame(dict(CapMVRVCur=[2.123456789012, np.nan], HashRate=[7., 8.]), index=pd.DatetimeIndex(['2026-05-24', '2026-05-25'], tz='UTC'))])
tl = E.cm_tail(cmm, cm0)
check('3n. the tail fingerprint: only rows after the frozen file, rounded, missing as None', list(tl) == ['2026-05-24', '2026-05-25'] and tl['2026-05-24'][0] == 2.123456789 and tl['2026-05-25'][0] is None, tl)
# the plan carries the basis of the last change (the real account's divergence is re-based there)
E.OCK['basis'] = None; fresh_oc(); E.OCK['tail'] = {}; E.oc_note_change(pr_live); b1 = E.OCK.get('basis'); E.oc_note_change(pr_live)
check('3o. the basis of the twin is the time of the last change, kept by the next prep', b1 and E.OCK.get('basis') == b1 and 'basis=OCK.get(\'basis\')' in es_, (b1, E.OCK.get('basis')))
fresh_oc()
# 9.9.5 second review: the normal daily arrival is not a change (it fired every day), a backfill is
def oc_rec(day, tail):
    json.dump(dict(source='frozen+cm_live', tail=tail, day=day, t='2026-11-21T00:05:00', changed_t='2026-11-01T00:00:00'), open(E.OCUF, 'w')); E.OCK.pop('expect', None)
oc_rec('2026-11-21', {'2026-11-18': [2.0, 1.0], '2026-11-19': [2.1, 1.1], '2026-11-20': [2.2, None]})
E.OCK['tail'] = {'2026-11-18': [2.0, 1.0], '2026-11-19': [2.1, 1.1], '2026-11-20': [2.2, 1.2], '2026-11-21': [2.3, 1.3]}
w = E.oc_note_change(dict(pr_live, day='2026-11-22'))
check('3r. the real daily cadence (prep 2026-11-21 had on-chain to 11-20 part-filled, prep 11-22 adds 11-21 and fills 11-20): nothing expected, the basis stays',
      w is None and not E.oc_expected() and E.OCK.get('basis') == '2026-11-01T00:00:00', w)
oc_rec('2026-11-22', {'2026-11-17': [2.0, 1.0], '2026-11-18': [2.1, 1.1]})
E.OCK['tail'] = {'2026-11-17': [2.0, 1.0], '2026-11-18': [2.1, 1.1], '2026-11-19': [2.2, 1.2], '2026-11-20': [2.3, 1.3], '2026-11-21': [2.4, 1.4]}
w = E.oc_note_change(dict(pr_live, day='2026-11-23'))
check('3s. the collector missed days and filled them in: the days the last prep\'s decisions read (11-19, 11-20) are a change; 11-21 is not', w and '2 ימים' in w and '2026-11-19 עד 2026-11-20' in w and E.oc_expected(), w)
sent.clear(); E.integrity_alarms((('V7', 3),))
check('3v. a change found by the daily prep: the note says today\'s real core target already uses the new data', len(sent) == 1 and 'כבר מחושב עם הנתונים המעודכנים' in sent[0], sent)
oc_rec('2026-11-23', {'2026-11-17': [2.0, 1.0]}); E.OCK['tail'] = {'2026-11-17': [2.0, 1.0]}
w = E.oc_note_change(dict(pr_fz, day='2026-11-23')); sent.clear(); E.integrity_alarms((('V7', 3),))
check('3v. ... a source switch during the day: the note says the real core keeps today\'s target until the next daily decision', w and len(sent) == 1 and 'כבר קבע להיום נשאר' in sent[0] and 'מיד' in sent[0], (w, sent))
E.OCK['expect'] = dict(E.OCK.get('expect') or {}, pending=['V5']); E.OCK['prep_day'] = '2026-11-24'; sent.clear(); E.integrity_alarms((('V5', 2),))
check('3v. ... the same change still expected on a later decision day (a restart the next day): the note says today\'s target already uses it', len(sent) == 1 and 'כבר מחושב עם הנתונים המעודכנים' in sent[0], sent)
E.OCK.pop('expect', None); E.OCK.pop('prep_day', None)
E.OCK.pop('expect', None)
u_ = json.load(open(E.OCUF, encoding='utf-8')); u_['expect'] = dict(why='x', t='x', t0=time.time() - 8 * 3600, pending=list(E.OC_ACCTS)); json.dump(u_, open(E.OCUF, 'w'))
E.oc_restore(); E.oc_expire(); E.oc_consume('ctrl'); E.oc_consume('v8'); sent.clear(); E.S['error'] = None
E.integrity_alarms((('V7', 40), ('V5', 3)))
check('3t. a restart 8 hours after the change was recorded: the time limit counts from the restart, and the control and V8 consume do not end V7\'s expectation in the bar',
      len(sent) == 1 and sent[0].startswith('ℹ️') and 'V7: 40' in sent[0] and not E.S.get('error'), (sent, E.S.get('error')))
fresh_oc()

# ---------- 3x. the migration does not touch memory when config.json cannot be written
(os.remove(f'{home}/state/migr_995.json') if os.path.exists(f'{home}/state/migr_995.json') else None); E.conf['data']['onchain_live'] = False; cfg0 = E.CFG
E.CFG = f'{home}/no_such_dir/config.json'
r_ = E.migrate_995(); E.CFG = cfg0
left = [f_ for f_ in os.listdir(home) if '.tmp' in f_] + ([f_ for f_ in os.listdir(f'{home}/no_such_dir')] if os.path.isdir(f'{home}/no_such_dir') else [])
check('3p. a failed write: the running bot keeps false, says why, no record (it tries again next start), no temporary copy left', r_.get('error') and not r_.get('changed') and E.conf['data']['onchain_live'] is False
      and not os.path.exists(f'{home}/state/migr_995.json') and not left, (r_, left))
E.conf['data']['onchain_live'] = True
check('3p. ... the start tells you once (Telegram), as it does for a successful switch', "MIGR995.get('error')" in es_ and "MIGR995.get('first_on')" in es_)
# 9.9.5 third review: the write itself works and the replace fails (on Windows a config.json held by an editor or an antivirus)
import atomicio as AIO_
aio_d = tempfile.mkdtemp(); aio_p = f'{aio_d}/cfg.json'; open(aio_p, 'w').write('{"telegram_token": "old"}'); r0_ = AIO_.os.replace
def bad_rep(*a, **k): raise PermissionError(5, 'Access is denied')
AIO_.os.replace = bad_rep
try:
    try: AIO_.write_json(aio_p, dict(telegram_token='T')); raised_ = False
    except PermissionError: raised_ = True
finally: AIO_.os.replace = r0_
check('3z. atomic write: the temporary copy was written and the replace failed: it is removed, the old file stays as it was', raised_ and os.listdir(aio_d) == ['cfg.json']
      and json.load(open(aio_p)) == {'telegram_token': 'old'}, os.listdir(aio_d))
shutil.rmtree(aio_d, ignore_errors=True)
# a same-day reprep keeps the planner working; the margin short window holds for the decision day; D's new-day bar
es_ = src('engine.py')
check('3z. a same-day reprep builds the planner fields again (9.9.4: KeyError cons until the next day) and keeps the day\'s direction model',
      "if plan_day!=pr['day'] or 'cons' not in pr:" in es_ and "pr['mtf']=pr0_['mtf']" in es_ and 'new_d=new_d or plan_day' in es_)
E.MWL.clear(); (os.remove(E.MWF) if os.path.exists(E.MWF) else None)
w1 = E.margin_day_lock('2026-11-22', .25); w2 = E.margin_day_lock('2026-11-22', .5); E.MWL.clear(); w3 = E.margin_day_lock('2026-11-22', .5); w4 = E.margin_day_lock('2026-11-23', .5)
E.conf.setdefault('engine_safety', {})['margin_window_day_lock'] = False; w5 = E.margin_day_lock('2026-11-23', .25); E.conf['engine_safety'].pop('margin_window_day_lock')
check('3z. the margin short window holds the decision day\'s first target (also after a restart) and moves at the next decision; off = 9.9.4',
      (w1, w2, w3, w4, w5) == (.25, .25, .25, .5, .25), (w1, w2, w3, w4, w5))
w6 = E.margin_day_lock('2026-11-23', .25, 'short:main'); w7 = E.margin_day_lock('2026-11-23', .5, 'short:main'); w8 = E.margin_day_lock('2026-11-23', .25)
w9 = E.margin_day_lock('2026-11-23', .25, create=False); w10 = E.margin_day_lock('2026-11-24', .25, create=False); mw_ = dict(E.MWL.get('margin') or {})
check('3z. ... each window has its own lock (the spot short advice, the margin accounts); without a twin (main off) the margin only reads a lock made that day, never makes one',
      (w6, w7, w8, w9, w10) == (.25, .25, .5, .5, .25) and mw_.get('day') == '2026-11-23' and "tgs_=margin_day_lock(dday,tg_,'short:'+str(LVB.name))" in es_
      and "margin_day_lock((pr or {}).get('day'),tg_,create=False)" in es_ and 'window=bool(tgs_ is not None and tgs_<=.25)' in es_, (w6, w7, w8, w9, w10, mw_))
i_cut = es_.find("if (pr0_ is None or pr0_.get('day')!=pr['day']) and ES('d_newday_bar') and prevl is not None and len(prevl):"); i_cmp = es_.find('if dcut_ is not None:'); i_d = es_.find("stage_fail('D'")
i_oc = es_.find('try: oc_note_change(pr)', i_cut)
check('3z. at a new day\'s prep (also the first after a restart), D\'s last booked rows at a 00:00 bar made from the previous prep\'s partial row are left out of D\'s comparison in that bar only',
      0 < i_cut < i_oc < i_cmp < i_d and es_.count('dcut_=None') >= 1 and 'p_[pd.to_datetime(p_.time,utc=True)<dcut_]' in es_
      and "if pd0_ and t_==t_.normalize() and t_>pd.Timestamp(pd0_,tz='UTC'): dcut_=t_" in es_ and "pd0_=(json.load(open(LEDP,encoding='utf-8')) or {}).get('day')" in es_
      and es_.find("wjson(LEDP,dict(day=pr['day']))") > es_.find("os.replace(tmp,LED); prevl=led"), (i_cut, i_oc, i_cmp, i_d))
def dcut_of(times, prev_day):
    t_ = pd.to_datetime(pd.Series(times), utc=True).max(); return t_ if (prev_day and t_ == t_.normalize() and t_ > pd.Timestamp(prev_day, tz='UTC')) else None
check('3z. ... the cut is the 00:00 bar after the previous prep\'s day (also after a gap of several days); an older 00:00 bar, a same-day restart and a row inside a day cut nothing',
      dcut_of(['2026-11-20 13:05:00+00:00', '2026-11-21 00:00:00+00:00'], '2026-11-20') == pd.Timestamp('2026-11-21', tz='UTC')
      and dcut_of(['2026-11-20 00:00:00+00:00'], '2026-11-20') is None and dcut_of(['2026-11-19 00:00:00+00:00'], '2026-11-21') is None
      and dcut_of(['2026-11-21 00:05:00+00:00'], '2026-11-20') is None and dcut_of(['2026-11-21 00:00:00+00:00'], None) is None)

# ---------- 3y. the reconcile runs the frozen code on the on-chain data the core read
calls = []; real_rec = E.OPS.reconcile
E.OPS.reconcile = lambda *a, **k: (calls.append(k.get('cm_csv')), dict(status='תואם'))[1]
os.makedirs(E.OFF, exist_ok=True); open(f'{E.OFF}/btcusd_bitstamp_1min_latest.csv', 'w').write('x'); E.S['reconcile'] = None
lvx.to_csv(E.CML); E.OCK['info'] = dict(source='frozen+cm_live')
try: E.daily_reconcile('2026-11-01')
finally: E.OPS.reconcile = real_rec
used = pd.read_csv(calls[0], parse_dates=['time']).set_index('time') if calls and calls[0] else None
mg_ = E.cm_merge(E.cm_frozen(), E.cm_live_frame())
check('3q. with frozen + cm_live, the reconcile gets the merged file, row for row and in the frozen layout', used is not None and len(used) == len(mg_) and list(used.columns) == list(mg_.columns)
      and np.allclose(used.CapMVRVCur.values.astype(float), mg_.CapMVRVCur.values.astype(float), equal_nan=True) and (E.S.get('reconcile') or {}).get('onchain') == 'frozen+cm_live', calls)
calls.clear(); E.OPS.reconcile = lambda *a, **k: (calls.append(k.get('cm_csv')), dict(status='תואם'))[1]; E.S['reconcile'] = None; E.OCK['info'] = dict(source='frozen')
(os.remove(f'{E.HOME}/state/reconcile/last.json') if os.path.exists(f'{E.HOME}/state/reconcile/last.json') else None)
try: E.daily_reconcile('2026-11-01')
finally: E.OPS.reconcile = real_rec
check('3q. ... with the frozen file, as before (the frozen file itself)', calls == [None], calls)
# 9.9.5 third review: the frame the prep used and a copy of the ledger taken before the frozen run, after a pending switch has run
cmx_ = E.cm_merge(E.cm_frozen(), E.cm_live_frame()).iloc[:-3]; E.OCK.update(info=dict(source='frozen+cm_live'), cm_used=cmx_, prep_t=time.time() - 60, reprep=False)
pd.DataFrame(dict(time=['2026-11-01 00:05:00'], track=['core'], side=['buy'], price=[1.], btc=[1.], usd=[1.])).to_csv(E.LED7, index=False)
got_ = []
def rec_(home, start, led, *a, **k):
    pd.DataFrame(dict(time=['2026-11-02 00:05:00'], track=['core'], side=['sell'], price=[1.], btc=[1.], usd=[1.])).to_csv(E.LED7, index=False)   # the bar loop rewrites it meanwhile
    got_.append((pd.read_csv(led), k.get('cm_csv'))); return dict(status='תואם')
E.OPS.reconcile = rec_; E.S['reconcile'] = None; (os.remove(f'{E.HOME}/state/reconcile/last.json') if os.path.exists(f'{E.HOME}/state/reconcile/last.json') else None)
try: E.daily_reconcile('2026-11-01')
finally: E.OPS.reconcile = real_rec
used2 = pd.read_csv(got_[0][1]) if got_ and got_[0][1] else None
check('3w. the reconcile compares a copy of the ledger taken before the frozen run, with the on-chain frame the prep itself used',
      got_ and list(got_[0][0].side) == ['buy'] and used2 is not None and len(used2) == len(cmx_), (len(got_), None if used2 is None else len(used2), len(cmx_)))
E.OCK.pop('cm_used', None); E.OCK.pop('prep_t', None); os.remove(E.LED7)
os.remove(E.CML); E.OCK['info'] = None
import ops as OPSM
check('3q. ops.reconcile passes the file to the frozen command line, default the frozen file', "cm_csv or f'{home}/frozen/cm_btc.csv'" in src('ops.py'))

# ---------- 4. price ranges scaled by implied volatility (dvolband.py, C11 passed for 7 days, weak for 30)
import dvolband as DVB
days = pd.date_range('2019-01-01', '2026-11-15', freq='D', tz='UTC'); nd = len(days); rs = np.random.default_rng(3)
iv = 50 + 20 * np.sin(np.arange(nd) / 90.) + rs.normal(0, 2, nd); rr = rs.normal(0, 1, nd) * (iv / 100 / np.sqrt(365))
close = pd.Series(30000 * np.exp(np.cumsum(rr)), index=days)
dvdir = tempfile.mkdtemp(); dvp = f'{dvdir}/dvol.csv'; dd = days[days >= '2021-03-24']
pd.DataFrame(dict(t=((dd - pd.Timestamp('1970-01-01', tz='UTC')) // pd.Timedelta(milliseconds=1)).astype('int64'), close=iv[-len(dd):])).to_csv(dvp, index=False)
dv = DVB.load_dvol(dvp); v = DVB.bands(close, dv)
check('4a. bands for 7 and 30 days only (1 day did not pass), each with its evidence label', v['ok'] and [r['h'] for r in v['rows']] == [7, 30] and v['rows'][0]['status'] == 'passed' and v['rows'][1]['status'] == 'weak', v)
T = nd - 1; lc = np.log(close.values); dvs = dv.reindex(days).ffill().shift(1).values / 100 / np.sqrt(365); h = 7
y = np.array([(lc[i + h] - lc[i]) / dvs[i] for i in range(max(0, T - 729), T - h + 1) if np.isfinite(dvs[i])]); ql, qh = np.quantile(y, [.1, .9])
r7 = v['rows'][0]
check('4b. the 7-day band is the tested method exactly (windows that ended by T, the last 730 days, DVOL of the day before)', abs(r7['lo_pct'] - round(np.expm1(ql * dvs[T]) * 100, 2)) < 1e-9
      and abs(r7['hi_pct'] - round(np.expm1(qh * dvs[T]) * 100, 2)) < 1e-9 and r7['n_train'] == len(y), (r7, np.expm1(ql * dvs[T]) * 100))
dv2 = dv.copy(); dv2.loc[days[T]] = 500.; v2 = DVB.bands(close, dv2)
dv3 = dv.copy(); dv3.loc[days[T - 1]] = 500.; v3 = DVB.bands(close, dv3)
check('4c. no peeking: DVOL of the origin day itself is not used; the day before is', v2['rows'][0]['lo_pct'] == r7['lo_pct'] and v3['rows'][0]['lo_pct'] != r7['lo_pct'])
check('4d. without the DVOL file: a reason, not an error', DVB.bands(close, DVB.load_dvol(f'{dvdir}/none.csv')).get('ok') is False)
ln = DVB.lines(v)
check('4e. two lines for the brain, with the evidence label and the realized-volatility width for comparison', len(ln) == 2 and 'עבר מבחן' in ln[0] and 'ראיה חלשה' in ln[1] and 'ממומשת' in ln[0], ln)
check('4f. computed in the all-horizons view behind engine_safety.dvol_bands, and the page has its table', "v_['dvol']=DVB.bands(" in es_ and "ES('dvol_bands')" in es_ and "id=\"dvb\"" in src('timeframes.html'))


dv_old = dv[dv.index <= days[T] - pd.Timedelta(days=10)]
vs_ = DVB.bands(close, dv_old)
check('4g. a DVOL file that stopped 10 days ago: no band and a reason (9.9.5 review: it was filled with the old value and labelled "passed")', vs_.get('ok') is False and 'ישנים' in vs_.get('why', ''), vs_)
dv_gap = dv.drop(dv.index[(dv.index > days[T] - pd.Timedelta(days=400)) & (dv.index < days[T] - pd.Timedelta(days=380))])
vg_ = DVB.bands(close, dv_gap)
check('4g. ... a long gap inside the file is not filled with one value (at most 2 days), so those windows drop out of training', vg_['ok'] and vg_['rows'][0]['n_train'] < r7['n_train'] - 10, (vg_['rows'][0]['n_train'], r7['n_train']))
check('4g. the band says which DVOL day it used', v.get('dvol_last') == str((days[T] - pd.Timedelta(days=1)).date()), v.get('dvol_last'))
dv_h = dv.drop([days[T - 2], days[T - 1]]); vh_ = DVB.bands(close, dv_h)                   # a hole just before the origin, newer rows after it
check('4m. a 2-day hole just before the origin: the band names the real day of the value it used (T-3), and uses that value',
      vh_['ok'] and vh_.get('dvol_last') == str(days[T - 3].date()) and abs(vh_['rows'][0]['dvol'] - round(float(dv[days[T - 3]]), 2)) < 1e-9, (vh_.get('dvol_last'), vh_['rows'][0]['dvol'], float(dv[days[T - 3]])))
dv_h3 = dv.drop([days[T - 3], days[T - 2], days[T - 1]]); vh3_ = DVB.bands(close, dv_h3)
check('4m. ... a 3-day hole: no band, and the reason names the last real day before the origin', vh3_.get('ok') is False and 'ישנים' in vh3_.get('why', '') and vh3_.get('dvol_last') == str(days[T - 4].date())
      and 'חור' in vh3_.get('why', '') and 'האוסף לא עדכן' not in vh3_.get('why', ''), vh3_)
check('4m. ... a file that really stopped says the collector did not update it', 'האוסף לא עדכן' in vs_.get('why', ''), vs_.get('why'))
# the brains: the all-horizons dict stays a dict, the DVOL lines have their own key, and both brains read them
import localbrain as LBRM, aibrain as ABM, allhz as AHM
view_ = dict(ok=True, rows=[dict(name='יום', h=1440, past=dict(ret_pct=1.), band=dict(q10=60000, q90=70000), band80_pct=[-2., 2.], touch=dict(down=dict(p50=61000), up=dict(p50=69000)),
                              p_beyond_cost=50., who='x', who_why='y', check=dict(verdict='מכויל', inside80=80.))], dvol=v)
try: hz1, hl1, dvb1 = E.hz_ctx(view_)
except Exception as e_: hz1 = hl1 = dvb1 = None; print('hz_ctx', e_)
fake_hl = dict(trend='T', meanrev='M', vol='V', risk='R')
orig_sl = AHM.AllHz.summary_lines; AHM.AllHz.summary_lines = staticmethod(lambda v__: fake_hl)
try: hz2, hl2, dvb2 = E.hz_ctx(view_)
finally: AHM.AllHz.summary_lines = orig_sl
check('4h. hz_ctx keeps summary_lines as it is (a dict) and gives the DVOL lines their own key', hl2 is fake_hl and dvb2 == DVB.lines(v) and len(dvb2) == 2, (type(hl2), dvb2))
class FB:  # the brain fixture of test_v994 (11)
    st = dict(paper=dict(exposure=.25), cfg=dict(every_h=4))
    def calibration(self): return dict(n=0, table=[])
    def record(self): return dict(n=0)
ctx_b = dict(market=dict(v7_core_target=.25, v7_short_frac=0., dd_from_ath_pct=-50., ret_30d_pct=-20., ma200_dist_pct=-10., pos90=.2, vol30_daily_pct=2.4),
             plan=dict(core=dict(target=.25)), engine9=dict(now=dict(flat4=.3, plans=[]), skill=dict(dir0e=dict(now_pct=50., base_pct=50., trust=1.))), account=dict(halts=[]))
try:
    dl = LBRM.decide(dict(ctx_b, horizons_lines=fake_hl, dvol_bands=dvb2), FB()); ok_l = True
except Exception as e_: dl = None; ok_l = repr(e_)
check('4i. the local brain decides with the real ctx shape (9.9.5 review: a list there raised TypeError every hour), and its volatility view carries the 7-day DVOL range',
      ok_l is True and 'פס DVOL 7 ימים' in ((dl or {}).get('views') or {}).get('vol', ''), (ok_l, (dl or {}).get('views')))
try:
    dl2 = LBRM.decide(dict(ctx_b, horizons_lines=['trend', 'meanrev']), FB()); ok_l2 = True
except Exception as e_: ok_l2 = repr(e_)
check('4i. ... and a list in horizons_lines does not break it', ok_l2 is True, ok_l2)
dg_ = ABM.AIBrain.digest.__code__.co_names
check('4j. Claude\'s digest sends dvol_bands, and the prompt says what they are', "dvol_bands=ctx.get('dvol_bands')" in src('aibrain.py') and 'dvol_bands: פס 80%' in src('aibrain.py'))
# ahz_days near midnight: the last row's close comes from the minutes; a day the minutes have not reached is not complete
d_ix = pd.date_range('2026-11-18', '2026-11-21', freq='D', tz='UTC')
dfx = pd.DataFrame(dict(open=1., high=2., low=.5, close=[100., 101., 102., 999.], volume=1.), index=d_ix)          # row 2026-11-21: the day in progress at prep (00:05)
mi = pd.date_range('2026-11-21 00:01', '2026-11-22 00:03', freq='min', tz='UTC')
mx = pd.DataFrame(dict(open=1., high=np.linspace(10, 20, len(mi)), low=np.linspace(5, 1, len(mi)), close=np.linspace(500, 600, len(mi)), volume=1.), index=mi)
E.CUR.update(pr=dict(d=dfx), m=mx); dd_ = E.ahz_days()
c_end = float(mx.close.loc[:pd.Timestamp('2026-11-22 00:00', tz='UTC')].iloc[-1])
check('4k. between midnight and the next prep: the finished day takes its close, high and low from the minutes (not 00:05\'s)', len(dd_) == 4 and abs(float(dd_.close.iloc[-1]) - c_end) < 1e-9
      and abs(float(dd_.high.iloc[-1]) - float(mx.high.loc[:pd.Timestamp('2026-11-22 00:00', tz='UTC')].max())) < 1e-9, dd_.tail(2))
E.CUR.update(m=mx.loc[:pd.Timestamp('2026-11-21 18:00', tz='UTC')]); dd2 = E.ahz_days()
check('4k. ... and a day the minutes have not reached its end yet is not complete', len(dd2) == 3 and float(dd2.close.iloc[-1]) == 102., dd2.tail(2))
E.CUR.update(pr=None, m=None)
check('4l. the timeframes page draws the DVOL table also when the all-horizons model is not built yet', src('timeframes.html').index('dvb995(A);') < src('timeframes.html').index("if(!A||A.ok===false){$('ahm')"))

print(f'\n{len(fails)} failed' if fails else '\nall passed'); sys.exit(1 if fails else 0)
