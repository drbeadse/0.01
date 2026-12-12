"""9.9.3 (audit v2 N6, v3 K9 and A2 F6 F7 F10 F13, batch C1): deposits and withdrawals in the real account. The expectation floor, the
twin divergence and the two books measure returns without them; the detection does not invent flows from the bot's own fills; a fresh
live start begins with none. Reproductions: evidence/deep/A2-harvest-accounting/e4_flows.py, e10_restart_flows.py, e8_misc.py e)."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hx993 import *
import books as BK, pandas as pd

OFF = dict(flow_known_fills=False, flows_in_guards=False, fresh_start_flows=False)

# ---- N6 / F10: a 15% withdrawal on day 1 and the expectation floor
for flag in (False, True):
    E = Env(curves=True, safety=None if flag else OFF); b = E.bot; E.harvest_on(100.); E.step(2)
    E.step(1, dt=86400); b.venue.bal['USD'] -= 150.; E.step(4)
    fl = [(f['usd'], f.get('eq_before')) for f in b.st['flows']]
    if not flag: check('N6 9.9.2: a withdrawal trips the expectation floor (entries halted, harvest buy cancelled)', 'expect' in E.halts(), (E.halts(), fl))
    else:
        check('N6 the withdrawal is recorded once and does not trip the floor', E.halts() == [] and len(fl) == 1 and fl[0][0] == -150., (E.halts(), fl))
        check('N6 the floor ratio is the return without the withdrawal', abs(b.st['guard']['ratio'] - 1.) < 1e-3 and abs(b.st['guard']['halt_usd'] - 850 * b.st['guard']['halt_floor']) < .5, b.st['guard'])
        check('N6 the harvest keeps its resting buy', b.st['harvest'].get('no_buy') is None and [o for o in E.hv_orders() if o[5] == 'open'], (b.st['harvest'].get('no_buy'), E.hv_orders()))

# ---- F6: the bot's own large fill in a moving market is no flow
for flag in (False, True):
    out = []
    for gap in (.004, .01):
        E = Env(cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False)), safety=None if flag else OFF); b = E.bot
        E.plan['twin'] = dict(value=1000., capital=1000., core_target=1., decision_day='2027-01-01', bid=dict(state=0)); E.step(2)
        ch = b._chase_of('core'); px_o = b.st['orders'][ch['cid']]['price']; E.LOW[0] = px_o * (1 - .0005); E.P[0] = px_o * (1 - gap); E.step(1); E.step(3)
        out.append((gap, [f['usd'] for f in b.st['flows']], b.stats()['total']['pnl_usd'], round(b.equity(b.last_quote) - 1000., 2)))
    if not flag: check('F6 9.9.2: an all-in buy with the mid 0.4%/1% away at the balance read is booked as a withdrawal', all(o[1] for o in out), out)
    else: check('F6 no flow from the bot\'s own fills; the profit is the true profit', all(not o[1] and abs(o[2] - o[3]) < .02 for o in out), out)
# a real deposit is still found (on the second balance read), once and for its amount
E = Env(); b = E.bot; E.step(2); b.venue.bal['USD'] += 500.; E.step(1)
check('F6 a deposit is not recorded on the first read alone', not b.st['flows'] and b.st.get('flow_cand'), (b.st['flows'], b.st.get('flow_cand')))
E.step(3); check('F6 and is recorded once the next read agrees', [f['usd'] for f in b.st['flows']] == [500.] and b.capital() == 1500., (b.st['flows'], b.capital()))
E = Env(); b = E.bot; E.step(2); b.venue.bal['USD'] += 500.; E.step(1); b.venue.bal['USD'] -= 500.; E.step(3)
check('F6 a change the next read does not confirm is dropped', not b.st['flows'], b.st['flows'])

# ---- the time-weighted ratio and the divergence
E = Env(); b = E.bot; b.st['flows'] = [dict(id='f1', t=int(E.T[0]), usd=500., eq_before=1100.)]
check('N6 time-weighted: +10%, a 500$ deposit, +10% again = 1.21', abs(b.perf_ratio(1760.) - 1.21) < 1e-9, b.perf_ratio(1760.))
b.st['flows'].append(dict(id='f2', t=int(E.T[0]) + 1, usd=-200.))          # one flow without its value (typed on the page): the profit over the money put in
check('N6 a flow without its value: profit over money put in', abs(b.perf_ratio(1560.) - (1 + (1560 - 1000 - 300) / 1500)) < 1e-9, b.perf_ratio(1560.))
b.st['flows'] = []; check('N6 with no flow the ratio is equity / start (as 9.9.2)', b.perf_ratio(950.) == .95)
E = Env(); b = E.bot; E.step(2); b.venue.bal['USD'] += 1000.; E.step(4)
E.plan['twin'] = dict(value=2000., capital=2000., core_target=0., decision_day='2027-01-01', bid=dict(state=0)); E.step(2)
check('N6 the divergence from the twin ignores the deposit', abs(b.st.get('divergence_pct') or 0) < .1, b.st.get('divergence_pct'))

# ---- F7: a fresh live start begins with no flows (e10_restart_flows.py)
for flag in (False, True):
    E = Env(safety=None if flag else OFF); b = E.bot; V = b.venue
    class FakeApi:
        def balances(self, acc): return {'USD': {'balance': str(V.bal['USD']), 'balanceOnHold': '0'}, 'BTC': {'balance': str(V.bal['BTC']), 'balanceOnHold': '0'}}
    b.api_factory = lambda k, s: FakeApi(); b._build_venue = lambda: setattr(b, 'venue', V if b.st.get('mode') != 'off' else None); b.test_connection = lambda **k: None
    b.save_keys('key123456789', 'secret', 'acc1'); b.st.update(mode='off'); b.venue = None
    b.set_mode('live', LB.CONFIRM); E.step(2); V.bal['USD'] += 500.; E.step(4)
    b.set_mode('off'); b.set_mode('live', LB.CONFIRM); E.step(3)
    if not flag: check('F7 9.9.2: the old deposit counts again after a fresh start (capital 2000 on 1500)', b.capital() == 2000., (b.st['flows'], b.capital()))
    else: check('F7 a fresh start has no flows: capital = start value; the old ones kept apart', b.capital() == 1500. and not b.st['flows'] and len(b.st.get('flows_prev') or []) == 1, (b.capital(), b.st['flows'], b.st.get('flows_prev')))

# ---- F13: the two books of the real account (books.account) with a deposit
E = Env(); b = E.bot; d = b.dir; t0 = pd.Timestamp('2027-01-01', tz='UTC')
rows = [dict(t=str(t0 + pd.Timedelta(days=i)), twin=1000., real=1000. if i < 3 else 2000., px=70000.) for i in range(6)]
pd.DataFrame(rows).to_csv(f'{d}/history_twin.csv', index=False)
b.st['flows'] = [dict(id='f', t=int((t0 + pd.Timedelta(days=2, hours=12)).timestamp()), usd=1000.)]; b.save()
raw = BK.account(f'{d}/history_twin.csv', flows=None); adj = BK.account(f'{d}/history_twin.csv')
check('F13 9.9.2 (no flows): a 1000$ deposit on a flat price is a doubling and above the line', raw['usd_x'] == 2. and raw['excess_usd'] == 1000., raw)
check('F13 with the flows: no gain, on the line', adj['usd_x'] == 1. and abs(adj['excess_usd']) < .01 and adj['live']['value'] == 2000. and adj['flows']['net_usd'] == 1000., adj)

done()
