"""9.9.3 (audit v3, Z9 Z10 Z11 Z13, batch C1): stopping the spot executor. Each scenario first shows the failure of 9.9.2 with the switch
in cfg['safety'] off (the audit's reproduction, evidence/deep/A1-stage0-review/scripts/s_livebot.py and s_haltflag.py), then the fix."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hx993 import *

def bad_cancel(cid): raise CX.CexError('cancel: timeout', retry=True)

# ---- Z9: 'off' while a cancel fails
def z9(flag):
    bot = mk(safety=dict(mode_halt_pending=flag)); pl = plan(.5, '2027-01-15'); run(bot, pl, 10); run(bot, pl, 10)
    v = bot.venue; real_cancel = v.cancel; v.cancel = bad_cancel; n0 = len(v.ords)
    r = bot.set_mode('off'); pl2 = plan(.9, '2027-01-16')
    for _ in range(6): run(bot, pl2, 30)
    return bot, v, r, real_cancel, len(v.ords) - n0
bot, v, r, rc, new = z9(False)
check('Z9 9.9.2 (switch off): off is refused, no halt, and the bot keeps sending orders', not r['ok'] and not bot.st['halts'] and new >= 1, (r, bot.st['halts'], new))
bot, v, r, rc, new = z9(True)
check('Z9 off with a failing cancel: a blocking halt at once', not r['ok'] and r.get('pending') and [h['kind'] for h in bot.st['halts']] == ['manual'], (r, bot.st['halts']))
check('Z9 no new order while the mode change waits', new == 0, new)
rec = next(x for x in bot.st['orders'].values() if not x.get('final'))
check('Z9 the failed cancel is kept and retried', rec.get('cancel_err') and int(rec.get('cancel_fails') or 0) >= 3, rec)
check('Z9 the page sees the pending change', (bot.status.get('safety') or {}).get('pending_mode', {}).get('mode') == 'off', (bot.status.get('safety') or {}).get('pending_mode'))
v.cancel = rc
for _ in range(8): run(bot, None, 30)                     # after 6 failures the retries slow down (1, 2, 4 ... minutes)
check('Z9 once the exchange confirms, the mode changes by itself', bot.st['mode'] == 'off' and bot.venue is None and not bot.st.get('pending_mode'), (bot.st['mode'], bot.st.get('pending_mode')))
check('Z9 and nothing of the bot is left open on the exchange', [c for c, o in v.ords.items() if o['status'] == 'open'] == [], [c for c, o in v.ords.items() if o['status'] == 'open'])
bot, v, r, rc, new = z9(True); bot.resume('manual')
check('Z9 "resume" cancels the waiting mode change', not bot.st.get('pending_mode') and not bot.st['halts'], (bot.st.get('pending_mode'), bot.st['halts']))
v.cancel = rc; run(bot, None, 10); check('Z9 then the mode stays shadow', bot.st['mode'] == 'shadow', bot.st['mode'])
bot, v, r, rc, new = z9(True); r2 = bot.set_mode('shadow')
check('Z9 choosing the current mode again also drops the waiting change', r2['ok'] and not bot.st.get('pending_mode'), (r2, bot.st.get('pending_mode')))

# ---- Z10: a lost order during a halt
def z10(flag):
    T[0] += 86400; bot = mk(safety=dict(lost_cancel_backoff=flag)); pl = plan(.5, '2027-01-20')
    bot.venue.open_orders = lambda: []; bot.venue.order = lambda cid, since=None, created=None: None      # the exchange hides the order
    for _ in range(20): run(bot, pl, 60)
    calls = []
    def nf(cid): calls.append(T[0]); raise CX.CexError('cancel: Order not found', http=200)
    bot.venue.cancel = nf; bot.halt('manual', 'stop')
    for _ in range(360): run(bot, None, 10)
    return bot, calls
bot, calls = z10(False)
check('Z10 9.9.2: a lost order gets hundreds of cancels in an hour, and "confirmed" is announced', len(calls) > 300 and (bot.st.get('cancel_all') or {}).get('confirmed'), (len(calls), bot.st.get('cancel_all')))
bot, calls = z10(True)
lost = [c for c, x in bot.st['orders'].items() if x.get('lost')]
check('Z10 at most a few cancels an hour (backoff 1, 2, 4 ... 60 minutes)', len(calls) <= 30, len(calls))
check('Z10 no "all cancelled (confirmed)" while a lost order is unresolved', lost and not (bot.st.get('cancel_all') or {}).get('confirmed'), (lost, bot.st.get('cancel_all')))
check('Z10 the page is told which orders are unresolved', any('נעלמו ממעקב' in t for t in texts(bot, 60)), texts(bot, 8))
gaps = sorted(b_ - a for a, b_ in zip(calls, calls[1:]))
check('Z10 the gaps between cancels grow', len(gaps) >= 2 and gaps[-1] >= 600, gaps[-5:])
for _ in range(30): run(bot, None, 3600)
check('Z10 after 24 hours the bot stops looking, says so, and only then confirms', not [c for c, x in bot.st['orders'].items() if x.get('lost')] and (bot.st.get('cancel_all') or {}).get('confirmed')
      and any('24 שעות' in e['text'] for e in bot.st['events']), (bot.st.get('cancel_all'), texts(bot, 6)))

# ---- Z11/Z13: the early stop flag and the step's own expectation-floor halt (s_haltflag.py)
for flag in (False, True):
    b = mk(safety=dict(halt_flag_by_kind=flag)); b.last_quote = dict(mid=P[0], bid=P[0] - 1, ask=P[0] + 1)
    with b.lock:
        b._halt_now = ('manual', 'עצירה ידנית מהדף'); b.halt('expect', 'below the floor')
        kept = b._halt_now is not None; r_ = b._place('core', 'sell', .001, 61000.)
    if not flag: check('Z11 9.9.2: the step\'s own halt(expect) clears a pressed stop and an order goes out', not kept and r_ is not None, (kept, r_))
    else: check('Z11 the pressed stop survives halt(expect); no order in the rest of the step', kept and r_ is None, (b._halt_now, r_))
b.halt('manual', 'עצירה ידנית מהדף'); check('Z11 the manual halt itself clears its flag', b._halt_now is None and 'manual' in [h['kind'] for h in b.st['halts']], b._halt_now)
b2 = mk(); b2.last_quote = dict(mid=P[0], bid=P[0] - 1, ask=P[0] + 1); b2.flag_halt('manual', 'general stop')
check('Z11 flag_halt (for the engine\'s general stop): orders refused before halt() runs', b2._place('core', 'buy', .001, P[0] - 1) is None)
b2.halt('manual', 'general stop'); check('Z11 and halt() clears it', b2._halt_now is None)

# ---- Z13: a range-buy window that opens during a short pause
def bidplan(w):
    p_ = plan(0., '2027-02-01'); p_['twin']['bid'] = dict(state=1, placed=iso(w), level=P[0] * .97, notional=500., hold_days=2); return p_
for flag in (False, True):
    T[0] += 86400 * 3; b = mk(safety=dict(bid_window_pause_retry=flag)); w = T[0]; pl = bidplan(w)
    b.st['pauses']['test'] = 'השהיה לבדיקה'; run(b, pl, 30); run(b, pl, 30)
    n_paused = len([c for c, o in b.venue.ords.items() if c.startswith('blbi')])
    b.st['pauses'].pop('test'); run(b, pl, 30); run(b, pl, 30)
    bids = [c for c, o in b.venue.ords.items() if c.startswith('blbi') and o['status'] == 'open']
    if not flag: check('Z13 9.9.2: a pause at the window\'s start uses up the day\'s range buy', n_paused == 0 and bids == [] and b.st['bid'].get('last_window') == iso(w), (n_paused, bids))
    else: check('Z13 the range buy is placed in the same window once the pause ends', n_paused == 0 and len(bids) == 1 and b.st['bid']['state'] == 'resting', (n_paused, bids, b.st['bid']))
b.st['halts'].append(dict(kind='expect', reason='x', t=T[0])); T[0] += 86400; w2 = T[0]; pl2 = bidplan(w2); b.st['bid'].update(state='idle')
run(b, pl2, 30); check('Z13 under the expectation floor the window is still used up (as before: no entries)', b.st['bid'].get('last_window') == iso(w2), b.st['bid'])

# ---- shutdown: cancel_all_bot_orders (for the engine's orderly exit)
T[0] += 86400 * 2; b = mk(); w = T[0]; pl = bidplan(w); pl['twin']['core_target'] = .5; run(b, pl, 30); run(b, pl, 30)
op = open_on_venue(b); check('shutdown: a core order and a range buy rest', len(op) == 2, op)
r = b.cancel_all_bot_orders('יציאה'); check('shutdown: all cancelled and confirmed against the venue', r['ok'] and r['sent'] == 2 and r['still_open'] == [] and open_on_venue(b) == [], r)
check('shutdown: the core trade stays pending for the next start', b.st['core'].get('pending'), b.st['core'])
b._exit_until = 0          # 9.9.3 batch C7: the restart is a new process, which starts without the exit hold (safety.exit_hold_s)
run(b, pl, 30); run(b, pl, 30); op2 = open_on_venue(b)
check('shutdown: after the restart the core and the range buy are placed again', len([c for c in op2 if c.startswith('blco')]) == 1 and len([c for c in op2 if c.startswith('blbi')]) == 1, op2)
b.venue.cancel = bad_cancel; r = b.cancel_all_bot_orders('יציאה')
check('shutdown: a failing cancel is reported, not hidden', not r['ok'] and r['failed'], r)

done()
