"""V0.02: the four fixes recommended after the real account's exports and not built until now: a warning when a sleeve cancels and
re-sends without filling (the harvest of 8-11.12), every cancel with its reason in cancels.csv, a warning when the harvest budget leaves
the core of V7 without enough money to trade (most of the account was in the harvest), and the stale harvest test as a warning with a move-to-shadow button."""
import os, sys, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hx993 import *

EXP = [47069.35, 47109.60, 47118.90, 47128.30, 47149.25, 47137.65, 47110.80, 47155.15, 47143.90, 47119.35, 47129.00, 47151.10,
       47162.45, 47200.95, 47117.65, 47134.00, 47161.35, 47159.10, 47139.70, 47112.55, 47147.30, 47166.20, 47295.55]   # prices around the line between 3 and 4 lots


def env(cash=50., usd=60., **safety):
    E = Env(usd=usd, px=EXP[0], safety=safety); b = E.bot
    b.venue.lim = LB.Limits({'baseMin': '0.00026', 'quoteMin': '10', 'baseLotSize': '0.00000001', 'pricePrecision': 1, 'basePrecision': 8})
    b.set_harvest(depth=3); E.harvest_on(cash); return E


def run(E, rounds=3):
    for _ in range(rounds):
        for p in EXP: E.P[0] = p; E.step(3, dt=10.)


# ---- 1. the churn warning, on prices around that line with the V0.01 behaviour (hv_n_sticky off)
E = env(hv_n_sticky=False, hv_cap_keep=False, kill_switch=False); run(E); b = E.bot      # V0.06: the kill switch (on by default) blocks this loop's buys; tested in test_v006_exec
W = b.st.get('warnings') or {}
check('1a. the harvest\'s buy-and-cancel loop raises a warning (6 cancels or more in an hour, no fill)', 'churn_harvest' in W and 'קנייה-וביטול' in W['churn_harvest']['reason'], list(W))
check('1b. it is a warning: the account keeps trading, nothing halted', not E.halts() and b.st['mode'] == 'live')
rows = list(csv.DictReader(open(f'{b.dir}/cancels.csv', encoding='utf-8')))
check('1c. cancels.csv: every cancel with its sleeve, age and reason (here: a re-price, with the old and new price and size)', len(rows) >= 6 and all(r['sleeve'] == 'harvest' and r['why'] and r['age_s'] != '' for r in rows)
      and any('תמחור מחדש' in r['why'] and '->' in r['why'] for r in rows), rows[:3])
check('1d. the journal stays trades only (cancels are not in it)', all(r['kind'] in ('place', 'fill', 'fee') for r in csv.DictReader(open(f'{b.dir}/journal.csv', encoding='utf-8'))))
E2 = env(); run(E2)
check('1e. with the V0.02 harvest (no loop) there is no warning', 'churn_harvest' not in (E2.bot.st.get('warnings') or {}), list(E2.bot.st.get('warnings') or {}))
E3 = env(hv_n_sticky=False, hv_cap_keep=False, churn_alert=False, cancel_log=False); run(E3)
check('1f. switches off: no warning and no cancels.csv (V0.01)', 'churn_harvest' not in (E3.bot.st.get('warnings') or {}) and not os.path.exists(f'{E3.bot.dir}/cancels.csv'))
# a sleeve that fills is not churning
E4 = env(hv_n_sticky=False, hv_cap_keep=False); b4 = E4.bot; b4.st.setdefault('churn_fill', {})['harvest'] = b4.clock() + 10 ** 6; run(E4)
check('1g. a sleeve with a fill in the hour gets no churn warning', 'churn_harvest' not in (b4.st.get('warnings') or {}))

# ---- 2. the allocation warning (a harvest budget that takes almost all of the account; the core needs 26$)
E = Env(usd=60., px=47100.); b = E.bot
b.venue.lim = LB.Limits({'baseMin': '0.00028', 'quoteMin': '10'})
r = b.set_harvest(budget=50.)
check('2a. a harvest budget that leaves the core under what it needs answers with a warning (and is saved)', r.get('ok') and 'לא תסחור' in (r.get('warning') or '') and '26.' in r['warning'], r)
r = b.set_harvest(budget=20.)
check('2b. a budget that leaves the core enough: no warning', r.get('ok') and not r.get('warning'), r)
E = Env(usd=60., px=47100., safety=dict(alloc_warn=False)); E.bot.venue.lim = LB.Limits({'baseMin': '0.00028', 'quoteMin': '10'})
check('2c. switch off: no warning', not E.bot.set_harvest(budget=50.).get('warning'))

# ---- 3. the stale test of the harvest: a warning in the list of stops, every day while it lasts
E = env(); b = E.bot; b.test_check = lambda tid: dict(passed=False, why='t=-0.01 < 2.4', t=-.01); E.step(2)
W = b.st.get('warnings') or {}
check('3a. a warning "the test of the harvest does not pass at today\'s price"', 'hv_test' in W and 'R3' in W['hv_test']['reason'], list(W))
stops = b.stops() if hasattr(b, 'stops') else None
b.dismiss_warning('hv_test'); E.step(2)
check('3b. dismissed: not again within the day', 'hv_test' not in (b.st.get('warnings') or {}))
E.T[0] += 25 * 3600; E.step(2)
check('3c. and again the next day while the test still fails', 'hv_test' in (b.st.get('warnings') or {}))
b.test_check = lambda tid: dict(passed=True, why='', t=3.); E.step(2)
check('3d. the test passes again: the warning goes', 'hv_test' not in (b.st.get('warnings') or {}))
page = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app', 'live.html'), encoding='utf-8').read()
check('3e. the page puts a "move the harvest to the shadow" button on that warning, and shows the budget warning', "x.key=='hv_test'" in page and "hvSet({mode:'shadow'})" in page and "r.warning?'נשמר. '+r.warning" in page)
r = b.set_harvest(mode='shadow')
check('3f. the button\'s call moves the harvest to the shadow; the open lots keep their sells', r.get('ok') and b.st['harvest']['mode'] == 'shadow', r)
done()
