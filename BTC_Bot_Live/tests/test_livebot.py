"""Scenario tests of the real-money executor against the paper venue with a scripted price path and a fake clock."""
import sys, os, json, math, tempfile, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))
import livebot as LB
T = [1_800_000_000.]; P = [70000.]; LOW = [None]; HIGH = [None]
def clock(): return T[0]
def quote():
    p = P[0]; q = dict(bid=p - 5, ask=p + 5, last=p, t=T[0])
    if LOW[0] is not None: q['low'] = LOW[0]
    if HIGH[0] is not None: q['high'] = HIGH[0]
    LOW[0] = HIGH[0] = None; return q
def adv(sec, steps=1):
    for _ in range(steps):
        T[0] += sec / steps
        if 'plan' in globals(): plan['px'] = P[0]; bot.set_plan(plan)
        bot.step()
home = tempfile.mkdtemp(); os.makedirs(f'{home}/state', exist_ok=True); fails = []
def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name, info); (None if cond else fails.append(name))
msgs = []
bot = LB.LiveBot(home, cfg=dict(poll_sec=1, safety=dict(swing_needs_confirm=False, swing_max_share=0)), notify=msgs.append, clock=clock, sim_quote=quote, log=lambda *a: print('LOG', *a) if a and a[0] != 'live' else None)
iso = lambda t: __import__('pandas').Timestamp(t, unit='s', tz='UTC').strftime('%Y-%m-%d %H:%M:%S+00:00')
r = bot.set_mode('shadow', usd=100.); check('shadow mode', r.get('ok'), r)
check('live refused without keys', not bot.set_mode('live').get('ok'))
plan = dict(t=iso(T[0]), px=P[0], twin=dict(value=100., capital=100., core_target=.5, decision_day='2027-01-15', bid=dict(state=0)), swing=dict(p=.5, at=iso(T[0]), theta=.65), short=dict(window=False))
bot.set_plan(plan); adv(10)
ch = bot._chase_of('core'); check('core chase created', ch is not None, ch)
o = bot.st['orders'][ch['cid']]; check('core limit at best bid (maker)', o['price'] >= P[0] - 5 and o['tif'] in ('GTC', 'GTD'), o)      # V0.06: GTD (the exchange ends it if the bot is down)
LOW[0] = P[0] - 30; adv(10)
check('core filled ~50%', abs(bot.st['core']['btc'] * P[0] / bot.equity(bot.last_quote, bot.venue.balances()) - .5) < .02, bot.st['core'])
check('reconcile ok', bot.st['reconcile']['ok'], bot.st['reconcile'])
# bid: twin places a resting buy 3% below at window start
w = iso(T[0]); plan['twin']['bid'] = dict(state=1, level=P[0] * .97, notional=50., placed=w, hold_days=2); bot.set_plan(plan); adv(10)
check('bid resting', bot.st['bid']['state'] == 'resting', bot.st['bid'])
LOW[0] = P[0] * .968; P[0] = P[0] * .975; adv(10); adv(31)
check('bid filled -> holding', bot.st['bid']['state'] == 'holding' and bot.st['bid']['lot'] > 0, bot.st['bid'])
plan['twin']['bid'] = dict(state=2); bot.set_plan(plan)
adv(2 * 86400, 8)
check('bid exiting after 2 days', bot.st['bid']['state'] in ('exiting', 'idle'), bot.st['bid'])
HIGH[0] = P[0] + 50; adv(20); adv(31); HIGH[0] = P[0] + 50; adv(20)
check('bid closed', bot.st['bid']['state'] == 'idle' and bot.st['bid']['lot'] < 1e-7, bot.st['bid'])
check('reconcile ok after bid', bot.st['reconcile']['ok'], bot.st['reconcile'])
# swing: signal 70% -> limit 1% below, fill, take profit
plan['twin']['bid'] = dict(state=0); plan['swing'] = dict(p=.70, at=iso(T[0]), theta=.65); bot.set_plan(plan); adv(10)
s = bot.st['swing']; check('swing entry order', s['state'] == 'entry', s)
LOW[0] = P[0] * .985; adv(10); adv(31)
check('swing holding with TP', bot.st['swing']['state'] == 'holding' and bot.st['swing'].get('tp_cid'), bot.st['swing'])
P[0] = bot.st['swing']['tp'] * 1.001; HIGH[0] = P[0] + 20; adv(10); adv(31); adv(10)
check('swing TP hit -> idle', bot.st['swing']['state'] == 'idle', bot.st['swing'])
# swing stop
plan['swing'] = dict(p=.72, at=iso(T[0] + 1), theta=.65); bot.set_plan(plan); adv(10); LOW[0] = P[0] * .985; adv(10); adv(31)
check('swing 2 holding', bot.st['swing']['state'] == 'holding', bot.st['swing'])
P[0] = bot.st['swing']['sl'] * .995; adv(10); adv(10); adv(31); adv(10)
check('swing stop -> idle', bot.st['swing']['state'] == 'idle' and bot.st['swing']['lot'] < 1e-7, bot.st['swing'])
check('reconcile ok after swings', bot.st['reconcile']['ok'], bot.st['reconcile'])
# core target change down to 0.25 while price moves: chase re-prices then market after 4h
plan['twin'].update(core_target=.25, decision_day='2027-01-20'); bot.set_plan(plan); adv(10)
ch = bot._chase_of('core'); check('core sell chase', ch and ch['side'] == 'sell', ch)
for i in range(20): P[0] -= 40; adv(15 * 60)
check('core sold to ~25% (re-priced or market)', abs(bot.st['core']['btc'] * P[0] / bot.equity(bot.last_quote, bot.venue.balances()) - .25) < .03, (bot.st['core'], bot._chase_of('core')))
n_orders = sum(1 for r in bot.st['orders'].values() if r['sleeve'] == 'core')
check('chase order count bounded', n_orders <= 12, n_orders)
# API failures -> pause -> recover
bot.venue.fail_next = 12
for i in range(12): adv(10)
check('api pause', 'api' in bot.st['pauses'], bot.st['pauses'])
adv(10); adv(10)
check('api resumed', 'api' not in bot.st['pauses'], bot.st['pauses'])
# unknown order -> halt everything
bot.venue.ords['xx1'] = dict(cid='xx1', side='buy', type='Limit', qty=.0002, price=1000., tif='GTC', expire=None, status='open', filled=0., quote=0., avg=None, fee=0., quote_spent=0., t=T[0], reject=None)
adv(10); check('outside order adopted, no halt', 'xx1' in bot.st['orders'] and not bot.st['halts'], bot.st['halts'])
bot.venue.ords['xx1']['status'] = 'cancelled'; adv(10); check('outside order closed', bot.st['orders']['xx1']['final']); check('reconcile ok', bot.st['reconcile']['ok'])
# expectation floor -> no entries, exits allowed
bot.st['start_equity'] = 400.; adv(10)
check('expect halt', any(h['kind'] == 'expect' for h in bot.st['halts']), bot.st.get('guard'))
plan['swing'] = dict(p=.9, at=iso(T[0]), theta=.65); bot.set_plan(plan); adv(10)
check('no swing entry under expect halt', bot.st['swing']['state'] == 'idle')
plan['twin'].update(core_target=0., decision_day='2027-01-25'); bot.set_plan(plan); adv(10)
check('core sell allowed under expect halt', bot._chase_of('core') is not None or bot.st['core']['btc'] < 1e-6, bot.st['core'])
# persistence: reload state from disk
bot.save(); b2 = LB.LiveBot(home, cfg=dict(poll_sec=1), clock=clock, sim_quote=quote)
check('state persists', b2.st['mode'] == 'shadow' and abs(b2.st['core']['btc'] - bot.st['core']['btc']) < 1e-12)
check('no key material in state', 'secret' not in json.dumps(bot.st))
print('events:', len(bot.st['events']), 'notifications:', len(msgs)); print('\n'.join(e['text'] for e in bot.st['events'][-8:]))
print('RESULT', 'ALL PASS' if not fails else f'{len(fails)} FAIL: {fails}'); shutil.rmtree(home)

# ---- more scenarios on a fresh account
home2 = tempfile.mkdtemp(); os.makedirs(f'{home2}/state', exist_ok=True)
bot = LB.LiveBot(home2, cfg=dict(poll_sec=1), clock=clock, sim_quote=quote, log=lambda *a: None); bot.set_mode('shadow', usd=100.)
bot.st['limit_only'] = True
plan = dict(t=iso(T[0]), px=P[0], twin=dict(value=100., capital=100., core_target=.5, decision_day='2027-02-01', bid=dict(state=0)), swing=None, short=dict(window=False)); bot.set_plan(plan)
for i in range(24): P[0] += 30; adv(15 * 60)       # price runs away for 6 hours
ords = [r for r in bot.st['orders'].values() if r['sleeve'] == 'core']
check('limit-only: never a marketable order for the core', all(r['tif'] in ('GTC', 'GTD') for r in ords), [r['tif'] for r in ords])
check('limit-only: still chasing', bot._chase_of('core') is not None)
LOW[0] = P[0] - 200; adv(10); check('limit-only: fills when price comes back', bot.st['core']['btc'] > 0)
bot.st['limit_only'] = False
# exchange cancels the resting bid (maintenance): the bot places it again
w = iso(T[0]); plan['twin']['bid'] = dict(state=1, level=P[0] * .95, notional=30., placed=w, hold_days=2); bot.set_plan(plan); adv(10)
cid = bot.st['bid'].get('cid'); bot.venue.ords[cid]['status'] = 'cancelled'; adv(10); adv(10)
check('bid re-placed after an exchange cancel', bot.st['bid'].get('cid') != cid and bot.st['bid']['state'] == 'resting', bot.st['bid'])
# deposit outside the bot: mismatch halts, rebase fixes it
bot.venue.bal['BTC'] += .001; bot._bal_t = 0
for _ in range(4): adv(31)
check('outside BTC deposit halts', any(h['kind'] == 'balance' for h in bot.st['halts']), bot.st.get('reconcile'))
r = bot.rebase()          # V0.11 (live.safety.books_first): an order that ended this minute can still show a fill: he is asked to press again
for _ in range(4):
    if not r['ok']: adv(31); r = bot.rebase()
adv(31); check('rebase clears the mismatch', r['ok'] and not any(h['kind'] == 'balance' for h in bot.st['halts']) and bot.st['reconcile']['ok'], bot.st.get('reconcile'))
# daily order cap. V0.11 (S0-07, live.safety.daycap_decisions): a chase is one decision; it counts once a day, and its re-prices are neither counted
# nor refused (until V0.10 the chase's first re-price hit the cap here and paused). A new decision at the cap is refused and pauses, as before
d_cap = bot._count_today(); n_cap = bot.st['day'].get(d_cap, 0); o_cap = set(bot.st['orders'])
bot.cfg['max_orders_per_day'] = n_cap + 1; plan['twin'].update(core_target=1., decision_day='2027-02-03'); bot.set_plan(plan)
for _ in range(10): P[0] += 50; adv(16 * 60)
co_cap = [r for c, r in bot.st['orders'].items() if c not in o_cap and r['sleeve'] == 'core']
check('daily cap: a chase that took the last slot is re-priced, counted once, and nothing pauses', len(co_cap) >= 2 and 'daycap' not in bot.st['pauses'] and bot.st['day'].get(d_cap, n_cap + 1) == n_cap + 1, (len(co_cap), bot.st['day'], bot.st['pauses']))
r_cap = bot._place('core', 'buy', .0002, P[0] * .9)
check('daily cap pauses', r_cap is None and 'daycap' in bot.st['pauses'], bot.st['pauses'])
bot.cfg['max_orders_per_day'] = 30; adv(86400)
check('daily cap lifts next day', 'daycap' not in bot.st['pauses'], bot.st['pauses'])
# emergency sale
r = bot.liquidate('מכור הכול'); adv(10)
check('liquidation sells all BTC and halts', r.get('ok') and bot.venue.bal['BTC'] < 1e-6 and any(h['kind'] == 'manual' for h in bot.st['halts']), (r, bot.venue.bal))
shutil.rmtree(home2)
print('RESULT2', 'ALL PASS' if not fails else f'{len(fails)} FAIL: {fails}')

