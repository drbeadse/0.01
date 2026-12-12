"""9.9.3 batch C7 (review of 9.9.3, money-safety r3, r5, r6): three faults of the spot executor's 9.9.3 safety layer, each first reproduced
with its switch off (the reviewer's scripts), then shown fixed.
  1. the orderly exit (Ctrl+C, upgrade, restore) cancelled the swing's Stop Limit resting on the exchange, so the position had no stop while
     the bot was off (safety.exit_keep_stops, exit_keep_tp, exit_hold_s);
  2. a plan blocked only because the PC clock is 31 s off paused every order, also V7's core sales (safety.dq_clock_entry_only);
  3. under a blocking halt, after an outage of the cancel endpoint, the resting order's cancel was retried up to 10 minutes apart
     (safety.halt_cancel_max_gap_s, cancel_notsent_nofail)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hx993 import *


# ---------------- 1. the orderly exit keeps the orders that protect a position
def swing_env(safety=None):
    E = Env(usd=300., btc=.01, cfg=dict(sleeves=dict(core=False, bid=False, swing=True, lab=False)), safety=safety); b = E.bot
    b.st['order_types'] = dict(stop_limit=True); b.st['core']['btc'] = 0.
    b.st['swing'] = dict(state='holding', lot=.01, entry=70000., tp=73500., sl=66500., until=E.T[0] + 7 * 86400, tp_cid=None, last_at=None)
    V = b.venue; orig = V._match
    def match_no_stop(q, V=V, orig=orig):          # a resting Stop Limit does not trigger while the bid is above its stop price
        held = [o for o in V.ords.values() if o.get('type') == 'Stop Limit' and o['status'] == 'open']
        for o in held: o['status'] = '_held'
        orig(q)
        for o in held: o['status'] = 'open'
    V._match = match_no_stop
    E.P[0] = 67000.; E.step(4); return E, b
def stops(b): return [(c, o['status']) for c, o in b.venue.ords.items() if o.get('type') == 'Stop Limit']

E, b = swing_env(dict(exit_keep_stops=False, exit_keep_tp=False)); s0 = stops(b); r = b.cancel_all_bot_orders('יציאה מסודרת של המנוע (Ctrl+C)')
check('1 reproduced (exit_keep_* off): the swing\'s Stop Limit rests, then the orderly exit cancels it while the position stays',
      len(s0) == 1 and s0[0][1] == 'open' and stops(b)[0][1] == 'cancelled' and b.st['swing']['state'] == 'holding' and r['sent'] == 1, (s0, stops(b), r))
E, b = swing_env(); s0 = stops(b); r = b.cancel_all_bot_orders('יציאה מסודרת של המנוע (Ctrl+C)')
check('1 fixed: the Stop Limit stays open on the exchange after the orderly exit', len(s0) == 1 and stops(b) == s0 and r['kept'] == [s0[0][0]] and r['ok'], (s0, stops(b), r))
check('1 ... and the page/Telegram says why it stays', any('נשארות בבורסה' in t for t in E.texts()), E.texts())
E.step(3)
check('1 exit hold: steps that run before the process ends place no new order', len(b.venue.ords) == len(s0) and stops(b) == s0, (b.venue.ords.keys(), stops(b)))

# a harvest account: its resting buy is cancelled, its take-profit sell stays
E = Env(); b = E.bot; E.harvest_on(100.); E.step(2); E.LOW[0] = 68500.; E.step(2)
op = [o for o in E.hv_orders() if o[5] == 'open']
buys = [o[0] for o in op if o[1] == 'buy']; sells = [o[0] for o in op if o[1] == 'sell']
r = b.cancel_all_bot_orders('exit'); after = {o[0]: o[5] for o in E.hv_orders()}
check('1 harvest: a resting buy and a take-profit sell rest before the exit', buys and sells, op)
check('1 harvest: the exit cancels the buy (adds exposure) and keeps the take-profit sell',
      all(after[c] == 'cancelled' for c in buys) and all(after[c] == 'open' for c in sells) and sorted(r['kept']) == sorted(sells), (after, r))
E = Env(safety=dict(exit_keep_tp=False)); b = E.bot; E.harvest_on(100.); E.step(2); E.LOW[0] = 68500.; E.step(2)
r = b.cancel_all_bot_orders('exit')
check('1 harvest, exit_keep_tp off: every order of the bot is cancelled (9.9.3 before C7)', [o for o in E.hv_orders() if o[5] == 'open'] == [] and not r['kept'], (E.hv_orders(), r))
# the hold ends by itself (a process that did not end trades again), and the emergency sale is never held
E = Env(core_target=1.); b = E.bot; E.step(2); r = b.cancel_all_bot_orders('exit'); n0 = len(b.venue.ords); E.step(3)
check('1 exit hold: no core order is placed again within exit_hold_s', len(b.venue.ords) == n0, (n0, len(b.venue.ords)))
E.step(13)
check('1 ... after exit_hold_s (120 s) the core is placed again (no lasting lock if the process did not end)', len(b.venue.ords) > n0, (n0, len(b.venue.ords)))

# ---------------- 2. a PC clock off by 31 s stops entries only
def clock_env(flag, sell=True, k='clock'):
    E = Env(usd=1000., btc=0., core_target=1., safety=dict(dq_clock_entry_only=flag)); b = E.bot
    E.step(3); E.LOW[0] = 69000.; E.step(3); btc0 = b.venue.bal['BTC']
    E.plan['twin'].update(core_target=0. if sell else 1., decision_day='2027-01-02')
    E.plan['dq'] = dict(blocked=[dict(k=k, why='שעון המחשב מאחר ב-31 שניות' if k == 'clock' else 'הנר האחרון בנתונים בן 20 דקות')])
    E.step(1); E.HIGH[0] = 71000.; E.step(20); return E, b, btc0
E, b, btc0 = clock_env(False)
check('2 reproduced (dq_clock_entry_only off): V7\'s core sale 100% -> 0% does not go while the clock is 31 s off', btc0 > 0 and b.venue.bal['BTC'] == btc0 and 'dq' in b.st['pauses'], (btc0, b.venue.bal, b.st['pauses']))
E, b, btc0 = clock_env(True)
check('2 fixed: the core sale goes; no pause, an entry block instead', btc0 > 0 and b.venue.bal['BTC'] < 1e-8 and 'dq' not in b.st['pauses'] and b.st.get('dq_entry'), (btc0, b.venue.bal, b.st['pauses'], b.st.get('dq_entry')))
check('2 ... the entry block is announced once and shown on the page', sum('אין כניסות חדשות עד שהשעון יסונכרן' in e['text'] for e in b.st['events']) == 1 and b.status['safety'].get('dq_entry'), E.texts())
E.plan['twin'].update(core_target=1., decision_day='2027-01-03'); n0 = len(b.venue.ords); E.step(6)
buys = [c for c, o in b.venue.ords.items() if o['side'] == 'buy' and o['status'] == 'open' and c.startswith('blco')]
check('2 ... a new core buy is not placed while the clock is off', buys == [] and b.blocked(entry=True) and 'איכות הנתונים' in b._entry_why(), (buys, b._entry_why()))
nb0 = len([c for c, o in b.venue.ords.items() if o['side'] == 'buy' and c.startswith('blco')])
E.plan['dq'] = dict(ok=True, blocked=[]); E.step(4)
nb1 = len([c for c, o in b.venue.ords.items() if o['side'] == 'buy' and c.startswith('blco')])
check('2 ... once the clock is fine the block lifts and the core buys', not b.st.get('dq_entry') and nb1 > nb0, (b.st.get('dq_entry'), nb0, nb1))
E, b, btc0 = clock_env(True, k='candles')
check('2 stale candles still pause everything (the plan itself is old)', b.venue.bal['BTC'] == btc0 and 'dq' in b.st['pauses'] and not b.st.get('dq_entry'), (b.venue.bal, b.st['pauses']))
# harvest: the clock block stops new harvest buys (like the Risk Authority)
E = Env(); b = E.bot; E.harvest_on(100.); E.plan['dq'] = dict(blocked=[dict(k='clock', why='שעון המחשב מאחר ב-31 שניות')]); E.step(3)
check('2 harvest: no harvest buy while the clock is off', [o for o in E.hv_orders() if o[1] == 'buy' and o[5] == 'open'] == [] and 'איכות הנתונים' in str(b.st['harvest'].get('no_buy')), (E.hv_orders(), b.st['harvest'].get('no_buy')))

# ---------------- 3. halt cancels after an outage of the cancel endpoint
def outage(safety):
    E = Env(core_target=1., safety=safety); b = E.bot; E.step(2)
    buy = [c for c, o in b.venue.ords.items() if o['status'] == 'open' and o['side'] == 'buy']
    t_out = E.T[0] + 12 * 60; V = b.venue; orig = V.cancel
    def cancel(cid, V=V, orig=orig, E=E, t_out=t_out):
        if E.T[0] < t_out: V._call(); V.cancels.append((E.T[0], cid)); raise CX.CexError('do_cancel_my_order: timeout', retry=True)
        return orig(cid)
    V.cancel = cancel; b.halt('manual', 'עצירה'); t0 = E.T[0]; done_t = None
    for i in range(200):
        E.step(1)
        if all(V.ords[c]['status'] != 'open' for c in buy): done_t = E.T[0]; break
    return buy, done_t - t_out if done_t else None, len(V.cancels)
buy, late, n = outage(dict(halt_cancel_max_gap_s=0))
check('3 reproduced (halt_cancel_max_gap_s 0): the halted account\'s resting buy stays on the book minutes after the exchange answers again', buy and late is not None and late > 120, (buy, late, n))
buy, late, n = outage({})
check('3 fixed: cancelled within 30 s of the exchange answering again', buy and late is not None and late <= 30, (buy, late, n))
check('3 ... with fewer calls than one per step (73 in 9.9.2)', n < 60, n)
# a cancel that the local rate budget never sent is not a failure (no backoff from it)
E = Env(core_target=1.); b = E.bot; E.step(2); rec = next(r for r in b.st['orders'].values() if not r.get('final'))
def ns(cid): raise CX.CexError('rate budget exhausted (the request was not sent)', not_sent=True)
b.venue.cancel = ns; [b._cancel(rec, resend=True) for _ in range(8)]
check('3 a cancel not sent (rate budget) is not counted as a failed cancel', int(rec.get('cancel_fails') or 0) == 0 and rec.get('cancel_err'), rec)
E = Env(core_target=1., safety=dict(cancel_notsent_nofail=False)); b = E.bot; E.step(2); rec = next(r for r in b.st['orders'].values() if not r.get('final'))
b.venue.cancel = ns; [b._cancel(rec, resend=True) for _ in range(8)]
check('3 reproduced (cancel_notsent_nofail off): each one counted, the backoff starts', int(rec.get('cancel_fails') or 0) == 8, rec)

done()
