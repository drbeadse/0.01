"""V0.02: the fee the balance shows was taken (safety.fee_measured). The real account's fills read fee 0 and the bot assumed 0.25%
(9.9.4: a 0 can be an unreported fee). Now each fill is checked against the next balance read: the dollars and bitcoin moved by
exactly the booked amounts -> checked; short by a fee -> the exchange took it without saying so, and it is booked. Maker (an order
that rested) and taker (one that crossed) apart. Each scenario with the switch off (V0.01) where it matters."""
import os, sys, json, csv, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hx993 import *
import costs as CST, errors as ERR
import pandas as pd


def env(fee=0., **safety):
    E = Env(usd=300., px=70000., safety=safety); b = E.bot; b.venue.fm = fee; b.venue.ft = fee; E.harvest_on(100.); return E


def two_fills(E):
    E.step(2); E.LOW[0] = 68500.; E.step(3)                 # the first level (70,000 less 2%) fills
    lv2 = min(l['ent'] for l in E.lots()) * .975; E.LOW[0] = lv2; E.step(3)     # the next level, 2% under the first lot
    return E


# ---- 1. the exchange takes no fee and says so: the balance confirms it
E = two_fills(env(0.)); b = E.bot; C = [c for c in b.st['costs'] if c.get('mode') == 'live']; CB = [c for c in C if c['side'] == 'buy']
check('1a. two harvest buys filled, both resting orders (maker); the lot sold at once at the bid is a taker', len(CB) == 2 and all(c.get('rest') is True for c in CB)
      and all(c.get('rest') is False for c in C if c['side'] == 'sell'), [(c.get('side'), c.get('rest'), c.get('px')) for c in C])
check('1b. each fill is checked against the balance', all(c.get('fee_verified') for c in C) and (b.st.get('fee_check') or {}).get('ok', 0) >= 2, (C, b.st.get('fee_check')))
fm = b.fee_model()
check('1c. the maker fee is measured: 0%, from 2 checked fills; the taker fee stays the declared 0.25% (no taker fill yet)',
      fm['rate'] == 0. and fm['observed'] == 0. and fm['fills'] >= 2 and abs(fm['taker'] - .0025) < 1e-12 and not fm['taker_measured'] and 'נמדד מהיתרה' in fm['source'], fm)
check('1d. the harvest prices with the measured maker fee', abs(b._hv_fee()) < 1e-12, b._hv_fee())
st = b.st
E0 = two_fills(env(0., fee_measured=False))
check('1e. switch off (V0.01): the old rule (the median of the last fills, checked or not), no maker and taker apart', 'taker' not in E0.bot.fee_model() and E0.bot.fee_model()['source'] == 'מילויים אמיתיים', E0.bot.fee_model())

# ---- 2. the exchange takes 0.25% but reports 0: found from the balance and booked
E = env(0.); V = E.bot.venue
def hidden_fill(o, qty, px, fee, V=V):
    LB.SimVenue._fill(V, o, qty, px, .0025); o['fee'] = 0.                 # the balance pays 0.25%; the order says 0
V._fill = hidden_fill; two_fills(E); b = E.bot; C = [c for c in b.st['costs'] if c.get('mode') == 'live']
K = b.st.get('fee_check') or {}
check('2a. the hidden fee is found from the balance in each window', K.get('hidden', 0) >= 2 and K.get('ok', 0) == 0, K)
check('2b. it is booked: each fill now carries 0.25% and is checked', C and all(abs(float(c['fee_rate']) - .0025) < 2e-5 and c.get('fee_verified') for c in C), [(c.get('fee_rate'), c.get('fee_verified')) for c in C])
check('2c. the maker fee measured is 0.25%, and a warning says so', abs(b.fee_model()['rate'] - .0025) < 2e-5 and any('עמלה שהבורסה לא דיווחה' in e['text'] for e in b.st['events']), b.fee_model())
check('2d. the books still match the exchange after it (no balance halt)', b.st['reconcile']['ok'] and not E.halts(), (b.st['reconcile'], E.halts()))

# ---- 3. a deposit in the same window: not decided, nothing marked
E = env(0.); b = E.bot; E.step(2); E.LOW[0] = 68500.; b.venue.bal['USD'] += 50.; E.step(1)
C = [c for c in b.st['costs'] if c.get('mode') == 'live']
check('3a. a window with a deposit marks no fill', C and not any(c.get('fee_verified') for c in C) and (b.st.get('fee_check') or {}).get('ok', 0) == 0, (C, b.st.get('fee_check')))
check('3b. a fill with fee 0 that was never checked does not count: the declared 0.25% stays', abs(b.fee_model()['rate'] - .0025) < 1e-12 and not b.fee_model()['observed'], b.fee_model())

# ---- 4. the fills from before the check, from equity.csv (the real account's numbers of 10.12)
h = tempfile.mkdtemp(prefix='t002f_'); HOMES.append(h); d = f'{h}/state/live'; os.makedirs(d)
t0 = 1796890165; tf = '2026-12-10 08:11:38'; import calendar, time as _t; tfs = calendar.timegm(_t.strptime(tf, '%Y-%m-%d %H:%M:%S'))
with open(f'{d}/equity.csv', 'w', newline='') as f_:
    w = csv.writer(f_); w.writerow(['t', 'equity', 'usd', 'btc', 'price', 'start_equity'])
    w.writerow([tfs - 200, 56.0105, 56.0105, 0., 48400., 56.0105]); w.writerow([tfs + 100, 55.9, 39.3856, .00034362, 48300., 56.0105])
with open(f'{d}/journal.csv', 'w', newline='') as f_:
    w = csv.writer(f_); w.writerow(['t', 'mode', 'kind', 'sleeve', 'side', 'qty', 'price', 'usd', 'fee', 'cid', 'note', 'cycle'])
    w.writerow([tf, 'live', 'fill', 'harvest', 'buy', '0.00034362', '48381.3', '16.62', '0.0', 'blha1', '', ''])
json.dump(dict(mode='live', orders={'blha1': dict(cid='blha1', sleeve='harvest', side='buy', type='Limit', qty=.00034362, price=48381.4, mid=50416.6, status='filled', final=True)},
               costs=[dict(t=tfs, sleeve='harvest', side='buy', qty=.00034362, px=48381.3, fee=0., fee_rate=0., mode='live', cid='blha1')]), open(f'{d}/state.json', 'w'))
B = LB.LiveBot(h, cfg=dict(poll_sec=1), log=lambda *a: None)
c = B.st['costs'][-1]
check('4a. the real fill of 10.12 (56.0105 -> 39.3856$, 0 -> 0.00034362 BTC at 48,381.3$) is checked: fee 0, a resting order',
      c.get('fee_verified') is True and c.get('rest') is True and (B.st.get('fee_backfill') or {}).get('ok') == 1, (c, B.st.get('fee_backfill')))
B2 = LB.LiveBot(h, cfg=dict(poll_sec=1), log=lambda *a: None)
check('4b. the backfill runs once', B2.st.get('fee_backfill', {}).get('t') == B.st.get('fee_backfill', {}).get('t'))

# ---- 5. what prices a trade takes it: the cost model, the error engine
F = LB.fee_measured(st, 2); Cm = CST.build(h, live_state=st, measured=True); Co = CST.build(h, live_state=st, measured=False)
check('5a. costs.build: the maker fee measured (0), the taker fee declared (0.25%)', Cm.fee_maker == 0. and abs(Cm.fee_in - .0025) < 1e-12, (Cm.fee_maker, Cm.fee_in, F))
check('5b. a resting order pays the maker fee and no slippage; one that takes the book pays the taker fee and the slippage',
      Cm.side(100, taker=False) == 0. and abs(Cm.side(100, taker=True) - (.0025 + Cm.slippage(100))) < 1e-12 and abs(Cm.rest_both(100)) < 1e-12)
check('5c. switch off: no maker fee, the old numbers (0.5% for two resting orders)', Co.fee_maker is None and abs(Co.rest_both(100) - (Co.fee_in + Co.fee_out)) < 1e-12)
check('5d. the saved file keeps the maker fee', CST.from_view(Cm.view()).fee_maker == 0. and CST.from_view(Co.view()).fee_maker is None)
check('5e. the sensitivity sweep with another fee prices both sides with it', Cm.with_(fee_side=.001).fee_maker is None and Cm.with_(slip_mult=2.).fee_maker == 0.)
jr = pd.DataFrame([dict(t='2026-12-10 08:11:38', kind='fill', sleeve='harvest', side='buy', qty=.00034362, price=48381.3, usd=16.62, fee=0.),
                   dict(t='2026-12-11 03:00:46', kind='fill', sleeve='harvest', side='buy', qty=.00036299, price=46377.8, usd=16.83, fee=0.)])
v0 = ERR.build(h, journals={'main': jr}, fee=.0025); v1 = ERR.build(h, journals={'main': jr}, fee=0., fee_verified=dict(maker_measured=True, maker=0.))
c0 = [c.get('title') for c in (v0.get('execution') or {}).get('causes') or []]; c1 = [c.get('title') for c in (v1.get('execution') or {}).get('causes') or []]
check('5f. the error engine: unchecked 0 = "fee unknown" (as 9.9.4); checked 0 = a fee paid of 0%, no cause', ERR.CAUSES['fee_unknown'][0] in c0 and ERR.CAUSES['fee_unknown'][0] not in c1
      and (v1['execution'] or {}).get('fee_paid_pct') == 0., (c0, c1, v1.get('execution')))
uc = [dict(t=f'2026-12-1{i} 08:00:00', sleeve='harvest', side='buy', qty=.0003, px=48000., fee=0., fee_rate=0., mode='live', cid=f'u{i}', rest=True) for i in range(3)]
Fu = LB.fee_measured(dict(fees=[.0025, .0025], costs=uc), 2)
Fv = LB.fee_measured(dict(fees=[.0025, .0025], costs=[dict(c, fee_verified=True) for c in uc]), 2)
check('5g. three fills that read 0 and were never checked against the balance are no measurement: the maker fee stays the declared 0.25%',
      Fu['maker_measured'] is False and Fu['n_maker'] == 0 and abs(Fu['maker'] - .0025) < 1e-12 and Fv['maker_measured'] is True and Fv['maker'] == 0., (Fu, Fv))

# ---- 6. post-only for resting orders, only after the order-type test accepted it
E = env(0.); b = E.bot; b.st['order_types'] = dict(post_only='accepted_unproven'); E.step(2)
po = [o for c, o in b.st['orders'].items() if c.startswith('blha') and o.get('post_only')]
check('6a. with the flag accepted, the harvest buy (it rests) goes post-only', po and all(o.get('rest') for o in po), [(c, o.get('post_only'), o.get('rest')) for c, o in b.st['orders'].items()])
E = env(0.); E.step(2)
check('6b. without the order-type test: as before, no post-only', not any(o.get('post_only') for o in E.bot.st['orders'].values()))
E = env(0., post_only_rest=False); E.bot.st['order_types'] = dict(post_only='accepted_unproven'); E.step(2)
check('6c. switch off: no post-only for the harvest', not any(o.get('post_only') for c, o in E.bot.st['orders'].items() if c.startswith('blha')))
rec = dict(cid='x', sleeve='harvest', side='buy', status='rejected', final=True, post_only=True, note='Post-only order would take liquidity', hv_q=0., hv_usd=0., hv_fee=0.)
E = env(0.); b = E.bot; b.st['orders']['x'] = rec; b._hv_final(rec)
check('6d. a post-only refusal does not back the harvest off (the next step sends again)', not b.st['harvest'].get('buy_backoff_until') and b.st['post_only'].get('rejected') == 1, (b.st['harvest'].get('buy_backoff_until'), b.st['post_only']))

# ---- 7. the engine wiring
eng = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app', 'engine.py'), encoding='utf-8').read()
check('7a. the paper accounts, the lab, costs.json and the error engine take the measured fee; a change re-runs the daily chain',
      'fee_model_from(st_,measured=fee_meas_on()' in eng and 'fm_=LVB.fee_model(); fees=(float(fm_[\'rate\'])' in eng and 'measured=fee_meas_on(),min_n=fee_min_n()' in eng
      and 'fee_verified=fee_verified_now()' in eng and 'def fee_watch(' in eng and "target=x28_daily,name='x28_daily_fee'" in eng)
done()
