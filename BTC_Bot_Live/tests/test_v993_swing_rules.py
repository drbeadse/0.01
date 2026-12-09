"""9.9.3 (audit v3 K1/K2; PREREG_rules_v993 A1 A2 D1; batch C1): the swing sleeve in a live account is paper-only unless
safety.swing_real is on and its phrase was typed; and the three strategy-rule hooks of the executor, all off by default."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hx993 import *

SW = dict(sleeves=dict(core=False, bid=False, swing=True, lab=False))
def swing_plan(E, p=.8): E.plan['swing'] = dict(p=p, at=iso(E.T[0]), theta=.65)
def sw_orders(E): return [c for c in E.bot.venue.ords if c.startswith('blsw')]

# ---- K1/K2: live entries are paper unless swing_real AND the phrase
E = Env(cfg=SW); b = E.bot; b.set_swing(True, LB.SWING_CONFIRM); swing_plan(E); E.step(2)
check('K1 default: a live swing signal with the phrase sends no real order', sw_orders(E) == [], sw_orders(E))
check('K1 it is tracked on paper instead', (b.st.get('swing_paper') or {}).get('state') == 'entry' and any('נייר' in t for t in E.texts()), (b.st.get('swing_paper'), E.texts(4)))
pe = b.st['swing_paper']['price']; E.P[0] = pe - 10; E.step(1); check('K1 the paper entry fills when the ask reaches it', b.st['swing_paper']['state'] == 'holding', b.st['swing_paper'])
E.P[0] = pe * 1.06; E.step(1); tr = b.st['swing_paper']['trades']
check('K1 the paper trade closes at its 5% target, net of fees', tr and tr[-1]['result'] == 'יעד' and 4.4 < tr[-1]['pnl_pct'] < 4.6, tr)
check('K1 the page sees the paper record and the switch', (b.status.get('safety') or {}).get('swing_real') is False and (b.status['safety'].get('swing_paper') or {}).get('trades'), b.status.get('safety', {}).get('swing_paper'))
E = Env(cfg=SW, safety=dict(swing_real=True)); swing_plan(E); E.step(2)
check('K1 swing_real on but no phrase: no real order (the 9.9.2 phrase still needed)', sw_orders(E) == [] and any('המשפט' in t for t in E.texts()), (sw_orders(E), E.texts(3)))
E = Env(cfg=SW, safety=dict(swing_real=True)); E.bot.set_swing(True, LB.SWING_CONFIRM); swing_plan(E); E.step(2)
check('K1 swing_real on and the phrase: the real entry order is sent (9.9.2 behaviour)', len(sw_orders(E)) == 1, sw_orders(E))
# an open real swing lot is still managed with swing_real off
E = Env(btc=.002, cfg=SW); b = E.bot; b.st['core']['btc'] = 0.; b.st['swing'].update(state='holding', lot=.002, entry=70000., tp=73500., sl=66500., until=E.T[0] + 7 * 86400, tp_cid=None); E.step(2)
check('K1 an open real swing lot keeps its target order', len([c for c in sw_orders(E) if b.venue.ords[c]['side'] == 'sell']) == 1, sw_orders(E))
b2 = mk(sleeves=dict(core=False, bid=False, swing=True, lab=False)); b2.set_swing(True, LB.SWING_CONFIRM); pl = plan(0.); pl['swing'] = dict(p=.8, at=iso(T[0]), theta=.65); run(b2, pl, 10); run(b2, pl, 10)
check('K1 shadow mode is unchanged (the paper venue enters with the phrase)', len([c for c in b2.venue.ords if c.startswith('blsw')]) == 1, list(b2.venue.ords))

# ---- the rule hooks (shadow, the range buy)
def bid_usd(rules=None, core=.5, surprise=None, ago=0.):
    T[0] += 86400 * 3; b = mk(sleeves=dict(core=False, bid=True, swing=False, lab=False), **({'rules': rules} if rules else {}))
    pl = plan(core, '2027-03-01'); pl['twin']['v7_target'] = core; pl['twin']['bid'] = dict(state=1, placed=iso(T[0] - ago), level=P[0] * .97, notional=500., hold_days=2)
    if surprise is not None: pl['surprise'] = surprise
    run(b, pl, 30); run(b, pl, 30)
    o = [x for c, x in b.venue.ords.items() if c.startswith('blbi')]
    return (round(o[0]['qty'] * o[0]['price'], 2) if o else 0.), b
u0, _ = bid_usd(); check('rules off: the range buy is the plan\'s notional share (500$ of 1000$)', 495 < u0 < 500, u0)
u, b = bid_usd(core=0.); check('A1 off (default): a range buy on a day whose core target is 0 is placed', u > 0, u)
u, b = bid_usd(dict(bid_no_buy_core0=True), core=0.); check('A1 on: no range buy when the confirmed core target is 0', u == 0. and any('A1' in t for t in texts(b)), (u, texts(b, 3)))
u, b = bid_usd(dict(bid_no_buy_core0=True), core=.25); check('A1 on: placed on a day with a core target above 0', 495 < u < 500, u)
u, b = bid_usd(dict(bid_cap_share=.2)); check('A2 on (20%): the range buy is capped at 20% of the account', 195 < u <= 200 and any('A2' in t for t in texts(b)), (u, texts(b, 3)))
u, b = bid_usd(dict(bid_cap_share=0.)); check('A2 0 = off', 495 < u < 500, u)
u, b = bid_usd(surprise=dict(t=T[0])); check('D1 off (1.0): a surprise changes nothing', 495 < u < 500, u)
u, b = bid_usd(dict(surprise_bid_scale=.5), surprise=dict(t=T[0] + 86400 * 3 - 3600)); check('D1 on (x0.5): within 24 h of the surprise the range buy is halved', 245 < u < 251, u)
u, b = bid_usd(dict(surprise_bid_scale=.5), surprise=dict(t=T[0] + 86400 * 3 - 25 * 3600)); check('D1 on: after 24 h the full size again', 495 < u < 500, u)
u, b = bid_usd(dict(surprise_bid_scale=.5), surprise=dict(at=iso(T[0] + 86400 * 3 - 600))); check('D1 reads a text time too', 245 < u < 251, u)
u, b = bid_usd(dict(surprise_bid_scale=.5), surprise=True); check('D1 a surprise with no time counts from when the bot first saw it', 245 < u < 251, u)
u, b = bid_usd(dict(surprise_bid_scale=.5), surprise='garbage'); check('D1 an unreadable surprise does not break the bot', 245 < u < 251 or 495 < u < 500, u)
check('rules are in the defaults, all off', LB.DEF['rules'] == dict(bid_no_buy_core0=False, bid_cap_share=0., surprise_bid_scale=1.), LB.DEF['rules'])

done()
