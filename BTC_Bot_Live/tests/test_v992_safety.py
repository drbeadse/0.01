"""9.9.2 (audit, stage 0): the safety fixes of the real-money path, each against the failure the audit showed with the paper venue.
Every scenario first shows the fix, and where it matters also that the switch in cfg['safety'] brings the 9.9.1 behaviour back."""
import sys, os, json, tempfile, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))
import livebot as LB, cexapi as CX, margin as MG, aibrain as AB
T = [1_800_000_000.]; P = [60000.]; LOW = [None]; HIGH = [None]; fails = []
def clock(): return T[0]
def quote():
    q = dict(bid=P[0] - 1, ask=P[0] + 1, last=P[0])
    if LOW[0] is not None: q['low'] = LOW[0]; LOW[0] = None
    if HIGH[0] is not None: q['high'] = HIGH[0]; HIGH[0] = None
    return q
def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name, '' if cond else info); (None if cond else fails.append(name))
iso = lambda t: __import__('pandas').Timestamp(t, unit='s', tz='UTC').strftime('%Y-%m-%d %H:%M:%S+00:00')
HOMES = []
def mk(usd=1000., **cfg):
    h = tempfile.mkdtemp(); HOMES.append(h); os.makedirs(h + '/state', exist_ok=True)
    b = LB.LiveBot(h, cfg=dict(dict(poll_sec=1), **cfg), clock=clock, sim_quote=quote, log=lambda *a: None); b.set_mode('shadow', usd=usd); return b
def plan(target=.5, day='2027-01-15', **x):
    p_ = dict(t=iso(T[0]), px=P[0], twin=dict(value=1000., capital=1000., core_target=target, decision_day=day, bid=dict(state=0)), short=dict(window=False)); p_.update(x); return p_
def run(bot, pl=None, sec=60, n=1):
    for _ in range(n):
        T[0] += sec
        if pl is not None: pl['px'] = P[0]; bot.set_plan(pl)
        bot.step()
def open_on_venue(bot): return [c for c, o in bot.venue.ords.items() if o['status'] == 'open']
def texts(bot, n=8): return [e['text'] for e in bot.st['events'][-n:]]

# ---- 1. the stop with a cancel that fails (audit B1)
bot = mk(); pl = plan(); run(bot, pl, 10); run(bot, pl, 10)
check('1 a core order rests on the venue', len(open_on_venue(bot)) == 1, open_on_venue(bot))
real_cancel = bot.venue.cancel
def bad_cancel(cid): raise CX.CexError('timeout', retry=True)
bot.venue.cancel = bad_cancel; bot.halt('manual', 'test stop')
check('1 a failed cancel is not reported as done', not any('בוטלו (אושר' in t for t in texts(bot)) and any('נכשלו' in t for t in texts(bot)), texts(bot))
rec = next(r for r in bot.st['orders'].values() if not r.get('final'))
check('1 the failure is kept on the order', rec.get('cancel_err') and not rec.get('cancel_req'), rec)
run(bot, None, 60); check('1 while the exchange refuses, the order is still tracked (not wiped)', not rec.get('final'), rec)
bot.venue.cancel = real_cancel; run(bot, None, 60)
check('1 the next step sends the cancel again and the venue has no open order of the bot', open_on_venue(bot) == [], open_on_venue(bot))
run(bot, None, 60)
check('1 once the exchange shows it final, a confirmation event follows', any('בוטלו (אושר מול הבורסה' in t for t in texts(bot)), texts(bot))
# repeated stop sends the cancels again (9.9.1 returned at once)
b1 = mk(); p1 = plan(); run(b1, p1, 10); run(b1, p1, 10); sent = []
rc1 = b1.venue.cancel
def count_cancel(cid): sent.append(cid); raise CX.CexError('timeout', retry=True)
b1.venue.cancel = count_cancel; b1.halt('manual', 'a'); n1 = len(sent); b1.halt('manual', 'again'); n2 = len(sent)
check('1 pressing stop again sends the cancels again', n2 > n1 >= 1, (n1, n2))
b1.venue.cancel = rc1
# the flag set before the lock: a step busy elsewhere places nothing after the stop was pressed
b1.resume('manual'); b1._halt_now = ('manual', 'pressed'); r_ = b1._place('core', 'buy', .001, P[0] - 1)
check('1 an order is refused once stop was pressed, even before the halt is recorded', r_ is None)
b1._halt_now = None
# with the switch off, the 9.9.1 message comes back
b0 = mk(safety=dict(cancel_verify=False)); p0 = plan(); run(b0, p0, 10); run(b0, p0, 10); b0.venue.cancel = bad_cancel; b0.halt('manual', 'x')
check('1 cancel_verify off: 9.9.1 behaviour (the message says all were cancelled)', any('כל הפקודות של הבוט בוטלו: x' in t for t in texts(b0)), texts(b0))

# ---- 2. an order 'lost' from view but open on the exchange (audit B2)
T[0] += 86400; bot = mk(); pl = plan(day='2027-01-16')
ro, rq = bot.venue.order, bot.venue.open_orders
bot.venue.open_orders = lambda: []; bot.venue.order = lambda cid, since=None: None
run(bot, pl, 10)
for _ in range(17): run(bot, pl, 60)
lost = [c for c, r in bot.st['orders'].items() if r['status'] == 'lost']
check('2 the hidden order is marked lost', len(lost) >= 1, lost)
check('2 a lost order gets a cancel by its id at once (so the sleeve\'s next order is no duplicate)', all(bot.venue.ords[c]['status'] != 'open' for c in lost), [bot.venue.ords[c]['status'] for c in lost])
bot.venue.open_orders, bot.venue.order = rq, ro
for _ in range(3): run(bot, pl, 60)
buys = [(c, round(o['qty'], 6)) for c, o in bot.venue.ords.items() if o['status'] == 'open' and o['side'] == 'buy']
check('2 at most one open core buy on the venue', len(buys) <= 1, buys)
bot.halt('manual', 'kill'); run(bot, None, 60)
check('2 after a stop nothing of the bot is open on the venue', open_on_venue(bot) == [], open_on_venue(bot))

# ---- 3. resume needs the kind for balance and unknown halts (audit B6)
bot = mk(); bot.halt('balance', 'mismatch', cancel=False); bot.halt('manual', 'me')
r = bot.resume(); kinds = [h['kind'] for h in bot.st['halts']]
check('3 resume without a kind lifts the manual stop but not the balance halt', kinds == ['balance'], kinds)
r = bot.resume('balance'); check('3 the balance halt needs its phrase', not r['ok'] and r.get('need_confirm') == LB.RESUME_CONFIRM, r)
r = bot.resume('balance', LB.RESUME_CONFIRM); check('3 with the phrase it is lifted', r['ok'] and not bot.st['halts'], (r, bot.st['halts']))
check('3 V0.10: the answer says what was lifted', r.get('lifted') == ['balance'], r)
bot.halt('manual', 'me'); r = bot.resume('twin', LB.TWIN_CONFIRM)
check('3 V0.10: with no halt of that kind the answer says nothing was lifted (the control page said "done")', r.get('ok') and r.get('lifted') == [] and r.get('halts') == ['manual'], r)
b9 = mk(safety=dict(resume_needs_kind=False)); b9.halt('balance', 'm', cancel=False); b9.resume()
check('3 switch off: 9.9.1 behaviour (resume clears everything)', not b9.st['halts'], b9.st['halts'])

# ---- 4. freshness: the live reference price and the plan (audit B3, B4)
bot = mk(); pl = plan(0.); run(bot, pl, 10)
bot.px_live = (P[0], T[0] - 600); run(bot, pl, 10)
check('4 a reference price 10 minutes old pauses new orders', 'feed' in bot.st['pauses'], bot.st['pauses'])
bot.px_live = (P[0], T[0]); run(bot, pl, 1); check('4 a fresh price lifts the pause', 'feed' not in bot.st['pauses'], bot.st['pauses'])
for _ in range(17): run(bot, None, 60)
check('4 no plan for 17 minutes pauses new orders', 'plan' in bot.st['pauses'], bot.st['pauses'])
bot.px_live = (P[0], T[0]); run(bot, pl, 1); check('4 a new plan lifts it', 'plan' not in bot.st['pauses'], bot.st['pauses'])
pl2 = plan(.5, day='2027-01-20'); bot.px_live = (P[0], T[0])
for _ in range(17): T[0] += 60; bot.px_live = (P[0], T[0]); bot.step()
check('4 no core order is sent on a stale plan', bot._chase_of('core') is None and 'plan' in bot.st['pauses'], bot.st['pauses'])

# ---- 5. a core buy blocked by a short pause runs when the pause ends (audit B7)
bot = mk(); pl = plan(.5, day='2027-01-21'); pl['px'] = P[0] * 1.05; bot.set_plan(pl); T[0] += 10; bot.step()
check('5 a price mismatch pauses', 'price' in bot.st['pauses'], bot.st['pauses'])
check('5 the core buy is kept pending, with the real reason', bot.st['core']['pending'] and 'השהיה' in (bot.st['core'].get('blocked_why') or ''), bot.st['core'])
run(bot, pl, 60)
check('5 when the pause ends the buy is sent the same day', bot._chase_of('core') is not None, bot.st['core'])

# ---- 6. the swing sleeve needs its phrase and is capped (audit: swing on real money by default, all free cash)
bot = mk(); pl = plan(0., swing=dict(p=.7, at=iso(T[0] + 10), theta=.65)); run(bot, pl, 10)
check('6 without the phrase a swing signal is not traded', bot.st['swing']['state'] == 'idle' and any('המשפט' in t for t in texts(bot)), (bot.st['swing'], texts(bot, 3)))
r = bot.set_swing(True, 'wrong'); check('6 a wrong phrase is refused', not r['ok'], r)
r = bot.set_swing(True, LB.SWING_CONFIRM); check('6 the phrase turns it on', r['ok'] and bot.st['swing_ok']['on'], r)
pl['swing'] = dict(p=.7, at=iso(T[0] + 10), theta=.65); run(bot, pl, 10)
o = bot.st['orders'].get(bot.st['swing'].get('cid') or '') or {}
check('6 the entry is at most 10% of the account (9.9.1: all free cash)', o and o['qty'] * o['price'] <= 100.5, o and o['qty'] * o['price'])
bot.set_swing(False); check('6 off at once, without a phrase', not bot.st['swing_ok']['on'])

# ---- 7. a swing target order cut by max_order_usd: the rest gets its own target (audit B8)
bot = mk(max_order_usd=200., safety=dict(swing_max_share=0)); bot.set_swing(True, LB.SWING_CONFIRM)
pl = plan(0., swing=dict(p=.7, at=iso(T[0] + 10), theta=.65)); run(bot, pl, 10)
LOW[0] = P[0] * .985; run(bot, pl, 10); run(bot, pl, 31); run(bot, pl, 31)
s = bot.st['swing']; check('7 swing holding', s['state'] == 'holding', s)
P[0] = s['tp'] * 1.002; HIGH[0] = P[0] + 20
for _ in range(8): HIGH[0] = P[0] + 20; run(bot, pl, 31)
s = bot.st['swing']; sells = [c for c, o in bot.venue.ords.items() if o['status'] == 'open' and o['side'] == 'sell']
check('7 nothing of the swing lot is left without a target order', s['state'] == 'idle' or sells, (s, sells))
P[0] = 60000.

# ---- 8. lab rules: the phrase to add one, and a cap on all of them together
bot = mk()
r = bot.set_risk(lab_rules=['r1']); check('8 adding a lab rule needs its phrase', not r['ok'] and r.get('need_confirm') == LB.LAB_CONFIRM, r)
r = bot.set_risk(lab_rules=['r1', 'r2', 'r3'], lab_trial_share=.5, confirm=LB.LAB_CONFIRM); check('8 with the phrase it is added', r['ok'], r)
r = bot.set_risk(lab_rules=['r1']); check('8 removing a rule needs no phrase', r['ok'], r)
bot.set_risk(lab_rules=['r1', 'r2', 'r3'], confirm=LB.LAB_CONFIRM)
pl = plan(0., lab=[dict(id=f'r{i}', target=1.) for i in (1, 2, 3)]); run(bot, pl, 10)
ch = bot._chase_of('lab'); usd = ch and ch['qty'] * P[0]
check('8 three rules at full exposure x 0.5 share: capped at 20% of the account (9.9.1: 150%)', ch and usd <= 1000 * .2 + 1, usd)

# ---- 9. a mode change keeps the books while the bot's orders are still open; website orders are not cancelled (audit B9)
bot = mk(); pl = plan(); run(bot, pl, 10); run(bot, pl, 10)
bot.venue.cancel = bad_cancel; r = bot.set_mode('off')
check('9 the mode is not changed while a bot order is still open', not r['ok'] and bot.st['mode'] == 'shadow' and bot.st['orders'], r)
bot.venue.cancel = real_cancel = LB.SimVenue.cancel.__get__(bot.venue); run(bot, None, 60)
r = bot.set_mode('off'); check('9 once cancelled, the mode changes', r['ok'], r)
bot = mk(); run(bot, plan(0.), 10)
ext = bot.venue.place('web123', 'buy', 'Limit', .001, P[0] * .9, 'GTC'); run(bot, None, 60)
check('9 a website order is adopted as manual', bot.st['orders'].get('web123', {}).get('external'), bot.st['orders'].get('web123'))
bot.halt('manual', 'stop'); run(bot, None, 60)
check('9 a stop does not cancel the order you placed on the website', bot.venue.ords['web123']['status'] == 'open', bot.venue.ords['web123'])

# ---- 10. the AI brain's authority (audit: no expiry, no rate limit, fallbacks and conditionals on real money)
h = tempfile.mkdtemp(); HOMES.append(h); os.makedirs(h + '/state')
ai = AB.AIBrain(h, clock=clock); ai.st['authority'] = dict(on=True, at='x')
def dec(exp, src='claude', age=0, nh=24): ai.st['decisions'].append(dict(id=f'ai{len(ai.st["decisions"])}', t=T[0] - age, exposure=exp, harvest='off', source=src, next_h=nh))
dec(1.); r = ai.real_target(base=.25)
check('10 the real target moves at most 25 points from V7 in the first day (0.25 -> 1.0 gives 0.5)', r and abs(r['target'] - .5) < 1e-9 and r['clamped'], r)
T[0] += 86400 + 60; ai.st['decisions'][-1]['t'] = T[0]; r = ai.real_target(base=.25)
check('10 a day later it may move 25 more points', r and abs(r['target'] - .75) < 1e-9, r)
dec(1., src='local'); check('10 a decision of the local brain does not move real money', ai.real_target(base=.25) is None)
dec(1., src='relay'); check('10 nor a pasted answer', ai.real_target(base=.25) is None)
dec(1., age=31 * 3600); check('10 a decision past its next time plus 6 hours gives V7 back', ai.real_target(base=.25) is None, ai.st.get('rt_why'))
dec(.75); ai.st['paper']['exposure'] = 0.; r = ai.real_target(base=.25)
# 9.9.3 (audit Z1): the three V7 gaps just above (local, relay, stale: V7 25% in force) are now the reference of the 25-point limit, so the
# decision's 75% is limited to 50%; what this check is about is unchanged: the real target follows the decision (raw 75%), not the paper's 0%
check('10 a conditional plan that moved the paper account does not move real money', r and abs(r['raw'] - .75) < 1e-9 and abs(r['target'] - .5) < 1e-9, r)
check('10 the verdict changing ends the authority', ai.check_authority('לא עדיף') and not ai.st['authority']['on'])
check('10 an unknown verdict (not read yet) does not', not AB.AIBrain(h, clock=clock).check_authority(None))

# ---- 11. margin: no second open while one is unconfirmed, positions compared, a failed close keeps it live
class FakeM:
    def __init__(s): s.pos = []; s.calls = []; s.fail_open_after = False; s.fail_close = False
    def positions(s): return list(s.pos)
    def prv(s, action, params):
        s.calls.append(action)
        if action == 'open':
            s.pos.append(dict(amount=params.get('amount')))
            if s.fail_open_after: raise RuntimeError('timeout after the exchange took it')
            return {'ok': 1}
        if action == 'close':
            if s.fail_close: raise RuntimeError('refused')
            s.pos = []; return {'ok': 1}
def mkm():
    h = tempfile.mkdtemp(); HOMES.append(h); os.makedirs(h + '/secrets')
    json.dump(dict(margin_key='mkey12345678', margin_secret='msecret12345'), open(h + '/secrets/k.json', 'w')); f = FakeM()
    m = MG.MarginBot(h, name='m1', cfg=dict(actions=dict(open='open', close='close'), deposit_usd=1000.), clock=clock, api_factory=lambda k, s: f, keys_file=h + '/secrets/k.json')
    m.checks = lambda for_stage='live': []; m.st['stage'] = 'live'; m.plan = dict(px=60000., window=True, core_target=.2); return m, f
m, f = mkm(); f.fail_open_after = True
for _ in range(3): T[0] += 61; m.step()
check('11 an open whose answer was lost is not sent again', f.calls.count('open') == 1, f.calls)
check('11 the position found on the exchange is taken into the books', m.st['live'].get('pos') is not None, m.st['live'])
m, f = mkm(); f.pos = [dict(amount='0.1')]; T[0] += 61; m.step()
check('11 a position the bot did not open halts the margin bot', m.st['live'].get('halted'), m.st['live'])
m, f = mkm(); T[0] += 61; m.step(); T[0] += 61; m.step(); f.fail_close = True; m.plan['window'] = False; T[0] += 61; m.step()
check('11 a failed close keeps the stage live and the short in the books', m.st['stage'] == 'live' and m.st['live'].get('pos'), (m.st['stage'], m.st['live']))
r = m.set_stage('read'); check('11 leaving live is refused while the short is open', not r['ok'] and m.st['stage'] == 'live', r)
f.fail_close = False; T[0] += 61; m.step(); check('11 the next step closes it', not m.st['live'].get('pos') and f.pos == [], m.st['live'])
m, f = mkm(); T[0] += 61; m.step(); T[0] += 61; m.step(); f.fail_close = True; m.halt('test')
check('11 a stop with a failing close stays live and halted', m.st['stage'] == 'live' and m.st['live']['halted'] and m.st['live']['pos'], m.st)
f.fail_close = False; T[0] += 61; m.step(); T[0] += 61; m.step()
check('11 then it closes and leaves live', not m.st['live'].get('pos') and m.st['stage'] != 'live', (m.st['stage'], m.st['live']))

for h in HOMES: shutil.rmtree(h, ignore_errors=True)
print(f'FAILED {len(fails)}: {fails}' if fails else 'FAILED: 0')
sys.exit(1 if fails else 0)
