"""9.9.3 (audit v3, K7 K8 K9, batch C1): the real-money harvest sleeve's accounting. Each scenario is the audit's reproduction
(evidence/deep/A2-harvest-accounting/e1, e2, e6, e7, e8, e9, e11) with the switch in cfg['safety'] off (9.9.2) and then on."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hx993 import *

# ---- K7: a partial fill of a resting harvest order (e1_partial)
for flag in (False, True):
    E = Env(part=.4, safety=dict(hv_partial_reconcile=flag, **({} if flag else dict(own_fill_book=False)))); E.harvest_on(100.); E.step(2)          # (own_fill_book, V0.11: a stop also waits half a minute after every fill)
    E.LOW[0] = 68500.; E.step(1); E.step(4)
    if not flag: check('K7 9.9.2: one partial buy fill halts the whole account (balance)', 'balance' in E.halts(), E.halts())
    else:
        check('K7 a partial buy fill is no mismatch: no halt', E.halts() == [] and E.bot.st['reconcile']['ok'], (E.halts(), E.bot.st['reconcile']))
        check('K7 the partial fill is shown as pending harvest BTC', E.bot.st['reconcile'].get('hv_pending_btc', 0) > 0, E.bot.st['reconcile'])
E = Env(part=.4); E.harvest_on(100.); E.step(2); E.part = 1.; E.LOW[0] = 68500.; E.step(2); E.part = .4
tp = E.lots()[0]['tp']; E.HIGH[0] = tp * 1.001; E.step(1); E.step(4)
check('K7 a partial sell fill at the target: no halt', E.halts() == [] and E.bot.st['reconcile']['ok'], (E.halts(), E.bot.st['reconcile']))
# the partial buy is cancelled (the sleeve is paused): the small lot it leaves can never be sold alone
for flag in (False, True):
    E = Env(part=.4, safety=dict(hv_merge_small=flag)); E.harvest_on(100.); E.step(2); E.LOW[0] = 68500.; E.step(1)
    E.bot.set_harvest(mode='paused'); E.step(3)
    small = [l for l in E.lots() if l['q'] * 70000 < 10]
    if not flag: check('K7 9.9.2: a lot below the exchange minimum stays in the harvest for ever', small and not E.bot.st['core']['btc'], (E.lots(), E.bot.st['core']))
    else:
        check('K7 the small lot moves to the core (which can sell it with its next change)', not small and E.bot.st['core']['btc'] > 0 and E.bot.st['reconcile']['ok'], (E.lots(), E.bot.st['core'], E.bot.st['reconcile']))
        check('K7 its closed record says what it was worth', (E.R().get('closed') or [{}])[-1].get('amt', 0) > 0, E.R().get('closed'))

# ---- K8: the budget (e2_budget)
for flag in (False, True):
    E = Env(usd=300., btc=.01, cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False)), safety=dict(hv_budget_fix=flag)); b = E.bot; E.harvest_on(100.)
    E.plan['twin'] = dict(value=1000., capital=1000., core_target=1., decision_day='2027-01-01', bid=dict(state=0)); E.step(3); E.LOW[0] = 69900.; E.step(3)
    true_free = b.venue.bal['USD'] - b.venue.balances()['USD']['hold'] - b.hv_reserved(); ask = 100. + true_free + b.hv_reserved() * .99
    r = b.set_harvest(budget=ask)
    if not flag: check('K8 9.9.2: a raise above the free dollars is accepted (the unspent cash counted twice)', r['ok'], r)
    else: check('K8 a raise above the free dollars is refused', not r['ok'], r)
for flag in (False, True):
    E = Env(safety=dict(hv_budget_fix=flag)); b = E.bot; E.harvest_on(100.); E.step(2)
    r = b.set_harvest(budget=0.)
    if not flag:
        E.LOW[0] = 68500.; E.step(3); check('K8 9.9.2: a cut to 0 with a buy resting drives the harvest cash negative', r['ok'] and E.R()['cash'] < 0, (r, E.R()['cash']))
    else: check('K8 a cut below what rests on the book is refused (can cut to the money not on the resting buy)', not r['ok'] and '88.' in r['error'], r)

# ---- K9: the emergency sale (e6_liquidate), instant and late cancels
for delay in (False, True):
    for flag in (False, True):
        E = Env(btc=.01, delay_cancel=delay, safety=dict(liq_harvest=flag)); b = E.bot; E.harvest_on(200.); E.step(2); E.LOW[0] = 68500.; E.P[0] = 68800.; E.step(3)
        r = b.liquidate('מכור הכול'); E.step(5)
        tag = 'late cancel' if delay else 'instant cancel'
        if not flag:
            if not delay: check(f'K9 9.9.2 ({tag}): the harvest lot stays as a phantom and the harvest stays on', E.lots() and b.st['harvest']['mode'] == 'real', (E.lots(), b.st['harvest']['mode']))
            else: check(f'K9 9.9.2 ({tag}): the harvest BTC is not sold', b.venue.bal['BTC'] > 1e-5, b.venue.bal['BTC'])
        else:
            check(f'K9 liquidate ({tag}): harvest lots closed, harvest off, nothing left on the exchange', not E.lots() and b.st['harvest']['mode'] == 'off' and b.venue.bal['BTC'] < 1e-8, (E.lots(), b.st['harvest']['mode'], b.venue.bal['BTC']))
            check(f'K9 liquidate ({tag}): no balance halt, the books match', 'balance' not in E.halts() and b.st['reconcile']['ok'], (E.halts(), b.st['reconcile']))
            b.resume('manual'); E.step(5)
            check(f'K9 liquidate ({tag}): after resume the harvest does not buy again', not [o for o in E.hv_orders() if o[5] == 'open'], E.hv_orders())

# ---- K9: the 8.2.1 auto-fix (e7_autofix): a harvest sale that fills between the order poll and the balance read
for flag in (False, True):
    E = Env(btc=.01, safety=dict(hv_autofix_confirm=flag)); b = E.bot; E.harvest_on(200.); E.step(2); E.LOW[0] = 68500.; E.P[0] = 68800.; E.step(3)
    tp = E.lots()[0]['tp']; V = b.venue; orig = V.balances
    def bal_with_fill(V=V, orig=orig, tp=tp, E=E):
        V.hi = tp * 1.001; V._match(dict(bid=E.P[0] - 5, ask=E.P[0] + 5)); V.balances = orig; return orig()
    V.balances = bal_with_fill; E.step(1); E.step(5)
    fixes = [e for e in b.st['events'] if e['kind'] == 'fix']
    if not flag: check('K9 9.9.2: the race "fixes" the core books and then the account halts', fixes and 'balance' in E.halts(), (len(fixes), E.halts()))
    else: check('K9 the race is not mistaken for the known cause: no fix, no halt, books right', not fixes and not E.halts() and b.st['reconcile']['ok'], (len(fixes), E.halts(), b.st['reconcile']))
# a real case of the known cause (core books took the harvest BTC) is still fixed, after a second read, with one message
E = Env(btc=.01); b = E.bot; E.harvest_on(200.); E.step(2); E.LOW[0] = 68500.; E.P[0] = 68800.; E.step(3)
b.st['core']['btc'] += b.hv_btc(); n0 = len(E.msgs); E.step(6)
fixes = [e for e in b.st['events'] if e['kind'] == 'fix']
check('K9 the known cause is still fixed (once), with no halt', len(fixes) == 1 and not E.halts() and b.st['reconcile']['ok'], (len(fixes), E.halts()))

# ---- K9: the harvest's cash against the dollars on the exchange (e11)
for flag in (False, True):
    E = Env(usd=300., btc=.01, cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False)), safety=dict(hv_cash_cap=flag)); b = E.bot; E.plan['harvest']['gate'] = False; E.harvest_on(200.)
    E.plan['twin'] = dict(value=1000., capital=1000., core_target=1., decision_day='2027-01-01', bid=dict(state=0)); E.step(3); E.LOW[0] = 69900.; E.step(3)
    btc0 = b.st['core']['btc']; b.venue.bal['USD'] -= 200.; E.step(2)
    E.plan['twin']['decision_day'] = '2027-01-02'; E.step(3); E.HIGH[0] = 70100.; E.step(3)
    if not flag: check('K9 9.9.2: after a USD withdrawal the core sells BTC to cover the harvest\'s claim', b.st['core']['btc'] < btc0 - 1e-4, (btc0, b.st['core']['btc']))
    else:
        check('K9 the harvest claim is cut to the dollars that exist; the core keeps its BTC', b.st['core']['btc'] >= btc0 - 1e-8 and E.R()['cash'] <= b.venue.bal['USD'] + .5, (btc0, b.st['core']['btc'], E.R()['cash'], b.venue.bal['USD']))
        check('K9 the cut lowers the budget too (no false loss)', E.R()['budget_in'] < 200 and abs((E.R()['cash'] - E.R()['budget_in'])) < 1., (E.R()['cash'], E.R()['budget_in']))
for flag in (False, True, None):
    # 9.9.2 had no kill switch (V0.06 added it, and since V0.11 it stops the harvest's buys too: live.safety.one_gate); None = 9.9.2's switch with the kill switch on
    E = Env(safety=dict(hv_cash_cap=bool(flag), **(dict(kill_switch=False) if flag is False else {}))); b = E.bot; E.plan['harvest']['gate'] = False; E.harvest_on(100.); E.step(2)
    b.venue.bal['USD'] -= 100.; b.venue.bal['USD'] = max(b.venue.bal['USD'], 0.)
    b.st['harvest']['real']['cash'] = 100.; E.plan['harvest']['gate'] = True
    if flag: b.st['harvest']['real']['cash'] = 100.
    real_place = b.venue.place
    def refuse(cid, side, otype, qty, price=None, tif=None, expire_ms=None, extra=None, rp=real_place):
        o = rp(cid, side, otype, qty, price, tif, expire_ms, extra)
        if cid.startswith('blha'): b.venue.ords[cid]['status'] = 'rejected'; o['status'] = 'rejected'; o['reject'] = 'Insufficient funds'
        return o
    b.venue.place = refuse; n0 = len(E.msgs); E.step(60)
    rej = [o for o in b.st['orders'].values() if o['sleeve'] == 'harvest' and o['status'] == 'rejected']
    if flag is False: check('K9 9.9.2: a refused harvest buy is sent again every step with push messages', len(rej) >= 30, len(rej))
    elif flag is None: check('V0.11: with hv_cash_cap off, the kill switch (5 refusals in 30 minutes) now stops the refused harvest buys as well', 5 <= len(rej) <= 6 and any(h['kind'] == 'kill' for h in b.st['halts']), (len(rej), b.st['halts']))
    else: check('K9 a refused harvest buy waits 10 minutes; a few messages, not one per step', len(rej) <= 2 and len(E.msgs) - n0 <= 4, (len(rej), E.msgs[n0:]))

# ---- K9: a fee reported one poll late (e9_fee_lag)
for flag in (False, True):
    E = Env(safety=dict(late_fee=flag, **({} if flag else dict(fee_measured=False)))); b = E.bot; V = b.venue; E.harvest_on(300.); E.step(2)      # V0.02: 9.9.2 had no balance check of the fee either
    orig_fill = V._fill; lag = []
    def fill_late(o, qty, px, fee, orig_fill=orig_fill, lag=lag): orig_fill(o, qty, px, fee); f_ = o['fee']; o['fee'] = 0.; lag.append((o, f_))
    V._fill = fill_late
    for k in range(3):
        lv = b.st['harvest'].get('buy', {}).get('price'); E.LOW[0] = lv * .999; E.P[0] = lv * 1.001; E.step(1)
        for o, f_ in lag: o['fee'] = f_
        lag.clear(); E.step(6)
    fees_true = sum(o['fee'] for c, o in V.ords.items() if c.startswith('blha') and o['side'] == 'buy' and o['filled'] > 0)
    in_lots = sum(l['amt'] - l['q'] * l['ent'] for l in E.lots()); jf = sum(o.get('fees') or 0 for o in b.stats()['parts'].values())
    if not flag: check('K9 9.9.2: a fee shown a poll late is lost (lot cost, journal, fee model 0)', in_lots < 1e-6 and b.fee_model()['rate'] == 0., (in_lots, b.fee_model()))
    else:
        check('K9 a late fee is booked into the lot cost', abs(in_lots - fees_true) < 1e-6 and fees_true > 0, (in_lots, fees_true))
        check('K9 and into the journal and the fee model', abs(jf - fees_true) < .02 and abs(b.fee_model()['rate'] - .0025) < 1e-4, (jf, fees_true, b.fee_model()))
        check('K9 the harvest cash equals the dollars the exchange took', abs(E.R()['cash'] - (300 - sum(o['quote_spent'] for c, o in V.ords.items() if c.startswith('blha') and o['side'] == 'buy'))) < 1e-6, E.R()['cash'])

# ---- K9: a lot sold in parts keeps every part (e8_misc b)
for flag in (False, True):
    L = HV.Ladder(cash=0.); lot = L.open_lot(0, 100., 100., .02, 2., q=1., ent=100.)
    L.close_lot(lot, 1, 110., q=.6, proceeds=.6 * 110., keep_partial=flag); L.close_lot(L.lots[0], 2, 110., q=.4, proceeds=.4 * 110., keep_partial=flag)
    c = L.closed[-1]
    if not flag: check('K9 9.9.2 (Ladder default, as the frozen rule): the closed record has the last part only', abs(c['usd'] - 4.) < 1e-6, c)
    else: check('K9 keep_partial: the closed record has the whole lot (+10$, 100$ cost, 2 parts)', abs(c['usd'] - 10.) < 1e-6 and abs(c['amt'] - 100.) < 1e-6 and c.get('parts') == 2 and abs(c['pnl'] - .1) < 1e-9, c)
E = Env(part=.4); E.harvest_on(100.); E.step(2); E.part = 1.; E.LOW[0] = 68500.; E.step(2); E.part = .6
tp = E.lots()[0]['tp']; E.HIGH[0] = tp * 1.001; E.step(1); E.part = 1.; E.HIGH[0] = tp * 1.001; E.step(1); E.step(3)
cl = E.R().get('closed') or []
check('K9 live: a harvest sale filled in parts gives one closed record with the whole result', cl and abs(cl[-1]['amt'] - 11.1107) < .01 and cl[-1]['usd'] > .3, cl)

done()
