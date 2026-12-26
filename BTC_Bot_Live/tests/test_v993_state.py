"""9.9.3 batch C5 (adaptive-intelligence report, proposal C): the operational market state (app/statemachine.py). Each state from the
inputs the engine has; crash and dislocation last at least an hour; record only by default (state.enforce false: the executor changes
nothing); when enforced only HOW orders are sent changes (slice, re-price interval, share of free cash for a new buy), never a target,
never a sale."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hx993 import *
import hx993 as HX
import statemachine as SM

C = SM.classify
pit = lambda **k: dict(pit={h: dict(r53=v, ret_pct=0.) for h, v in k.items()}, vol_pct=.5)
check('1 the data-quality record is blocked: data_degraded', C(None, dict(blocked=[dict(k='clock')]))[0] == 'data_degraded')
check('1 the live stream is down: data_degraded', C(pit(**{'1h': .5}), {}, ws_ok=False)[0] == 'data_degraded')
check('1 no live trade for 5 minutes: data_degraded', C(pit(**{'1h': .5}), dict(price=dict(age_s=300)))[0] == 'data_degraded')
check('1 CEX.IO 1.5% away from Bitstamp: dislocated', C(pit(**{'1h': .5}), {}, quotes=dict(main=60900.), px=60000.)[0] == 'dislocated')
check('1 0.5% away: not dislocated', C(pit(**{'1h': .5}), {}, quotes=dict(main=60300.), px=60000.)[0] == 'normal')
check('1 the last hour below R53\'s 1%: crash', C(pit(**{'1h': .005, '4h': .2}))[0] == 'crash')
s_ = pit(**{'1h': .3, '4h': .2}); s_['pit']['4h']['ret_pct'] = -7.; check('1 -7% in 4 hours: crash', C(s_)[0] == 'crash')
s_ = pit(**{'1h': .5}); s_['vol_pct'] = .9; check('1 volatility in the top 20% of the year: turbulent', C(s_)[0] == 'turbulent')
check('1 a move outside 2.5%-97.5%: turbulent', C(pit(**{'1h': .5, '1d': .98}))[0] == 'turbulent')
s_ = pit(**{'1h': .5}); s_['vol_pct'] = .1; check('1 volatility in the bottom 20%, nothing extreme: calm', C(s_)[0] == 'calm')
check('1 otherwise: normal', C(pit(**{'1h': .5, '4h': .4}))[0] == 'normal')
check('1 nothing known yet: normal (no guess)', C(None, None)[0] == 'normal')

h = tempfile.mkdtemp(); HOMES.append(h); os.makedirs(h + '/state'); TT = [1_900_000_000.]
mc = SM.Machine(h, clock=lambda: TT[0])
o = mc.step(pit(**{'1h': .005})); check('2 crash', o['state'] == 'crash' and o['he'] == 'קריסה' and o['enforce'] is False, o)
TT[0] += 1200; o = mc.step(pit(**{'1h': .5})); check('2 20 minutes later calm data: still crash (it lasts at least an hour)', o['state'] == 'crash' and 'נמשך' in o['why'][0], o)
TT[0] += 3000; o = mc.step(pit(**{'1h': .5})); check('2 after an hour: normal', o['state'] == 'normal', o)
check('2 the UTC hour and weekday are in the state', o['hour_utc'] == __import__('time').gmtime(TT[0]).tm_hour and o['weekday_he'], o)
v = mc.view(); check('2 the log has every change and the durations are kept', len(v['log']) >= 2 and v['durations_h'].get('crash', 0) > 1.1, v)
check('2 record only by default, with the day it began', v['record_since'] and o['record_days'] >= 0 and o['exec']['state'] == 'normal', v)
mc2 = SM.Machine(h, cfg=dict(exec=dict(crash=dict(slice=.1, max_cash_share=.2, bogus=5))), clock=lambda: TT[0])
check('2 config.json state.exec overrides a state\'s settings (unknown keys ignored)', mc2.cfg['exec']['crash']['slice'] == .1 and 'bogus' not in mc2.cfg['exec']['crash'] and mc2.cfg['exec']['turbulent']['slice'] == .5, mc2.cfg['exec'])


def state(name, enforce=True): return dict(v=1, state=name, enforce=enforce, exec=dict(SM.EXEC[name], state=name, state_he=SM.HE[name]))


def core(st=None, **cfg):
    b = mk(**cfg); pl = plan(target=.5, **({'state': st} if st is not None else {})); run(b, pl, 10); run(b, pl, 10); return b


b0 = core(); base = [o['qty'] for o in b0.venue.ords.values()]
b = core(state('crash', enforce=False)); check('3 record only (enforce false): the core order is exactly the same', [o['qty'] for o in b.venue.ords.values()] == base, ([o['qty'] for o in b.venue.ords.values()], base))
b = core(state('crash')); q_ = [o['qty'] for o in b.venue.ords.values()]; ch = list(b.st['chases'].values())
check('3 crash enforced: the core order is half the free cash at most (max_cash_share 0.5)', ch and ch[0]['qty'] * HX.P[0] <= .5 * 1000 + 1, ch)
check('3 crash enforced: each order is a quarter of the chase (slice 0.25)', q_ and abs(q_[0] - b.venue.limits().qty(ch[0]['qty'] * .25)) < 1e-8, (q_, ch))
check('3 the target is not changed (the core still aims at 50%)', b.st['core']['target'] == .5, b.st['core'])
b = core(state('data_degraded')); check('3 data_degraded enforced: no new buy at all (max_cash_share 0)', not b.venue.ords and not b.st['chases'], (b.venue.ords, b.st['chases']))
b = core(state('turbulent')); rec = next(iter(b.venue.ords.values())); p0 = rec['price']; HX.P[0] += 50
for _ in range(11): run(b, None, 60)
check('3 turbulent enforced: a resting order not at the best price is re-priced after 10 minutes (15 by default)', rec['status'] == 'cancelled', rec['status'])
HX.P[0] -= 50
b = core(state('turbulent', enforce=False)); rec = next(iter(b.venue.ords.values())); HX.P[0] += 50
for _ in range(11): run(b, None, 60)
check('3 ... and not yet without enforce', rec['status'] == 'open', rec['status'])
HX.P[0] -= 50
b = core(state('crash'), safety=dict(state_exec=False)); check('3 safety.state_exec false: ignored', [o['qty'] for o in b.venue.ords.values()] == base)
for junk in ('crash', dict(enforce=True, exec='x'), dict(enforce='yes', exec=dict(slice=.1)), dict(enforce=True, exec=dict(slice='a', max_cash_share=None, reprice_minutes='b'))):
    b = core(junk); check(f'3 a broken state field {str(junk)[:40]!r}: never a bigger order', all(x <= y + 1e-12 for x, y in zip([o['qty'] for o in b.venue.ords.values()], base)) and len(b.venue.ords) <= 1, [o['qty'] for o in b.venue.ords.values()])
# exits are never sliced or held back
b = mk(); b.venue.bal['BTC'] = .008; b.st['core']['btc'] = .008; pl = plan(target=0., state=state('data_degraded')); run(b, pl, 10); run(b, pl, 10)
sells = [o for o in b.venue.ords.values() if o['side'] == 'sell']
check('3 data_degraded enforced: a SELL to a lower target still goes', sells, b.venue.ords)
done()
