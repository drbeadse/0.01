"""9.9.24 (the real account's export of 9.12, version 9.9.23): the harvest's buys were sent and cancelled every ~80 seconds.
The budget and the exchange's minimum put the 3/4-lot boundary of HV.Ladder.n_allowed at the price of those two days: each 0.05% move
changed the size by a third, every change cancelled the buy, and the daily cap of 40 was gone by the early morning, with no buy on the
book for the rest of the day. The prices and the budget here are inputs of the test. Each scenario runs with the switch off (9.9.23) and on."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hx993 import *

BND = 50. / (4 * 1.02 * .00026)                       # where int(budget / (0.00026 x px x 1.02)) goes from 4 to 3
EXP = [47069.35, 47109.60, 47118.90, 47128.30, 47149.25, 47137.65, 47110.80, 47155.15, 47143.90, 47119.35, 47129.00, 47151.10,
       47162.45, 47200.95, 47117.65, 47134.00, 47161.35, 47159.10, 47139.70, 47112.55, 47147.30, 47166.20, 47295.55]   # prices around that boundary


def env(**safety):
    E = Env(usd=60., px=EXP[0], safety=safety); b = E.bot
    b.venue.lim = LB.Limits({'baseMin': '0.00026', 'quoteMin': '10', 'baseLotSize': '0.00000001', 'pricePrecision': 1, 'basePrecision': 8})
    E.plan['harvest'].update(vol=.02); b.set_harvest(depth=3); E.harvest_on(50.); return E


def run_export(E, rounds=12):
    for _ in range(rounds):
        for p in EXP: E.P[0] = p; E.step(3, dt=10.)


def cancels(E): return [c for _, c in E.bot.venue.cancels if c.startswith('blha')]


check('the boundary of these prices is where the code puts it', abs(BND - 47134.4) < 1 and
      HV.Ladder(cash=50.).n_allowed(47130., LB.Limits({'baseMin': '0.00026'}).min_usd(47130.)) == 4 and
      HV.Ladder(cash=50.).n_allowed(47140., LB.Limits({'baseMin': '0.00026'}).min_usd(47140.)) == 3)

# ---- the loop, reproduced: switch off = 9.9.23 (which had no kill switch: V0.06 added it, and since V0.11 it stops the harvest's buys too)
E = env(hv_n_sticky=False, hv_cap_keep=False, kill_switch=False); run_export(E)
n_off = len(cancels(E)); sizes = sorted({round(o[2] * o[3], 1) for o in E.hv_orders()})
check('9.9.23: the buys are cancelled again and again on 0.05% moves', n_off >= 20, n_off)
check('9.9.23: two sizes, one a third larger than the other', any(abs(s - 12.5) < .3 for s in sizes) and any(abs(s - 16.6) < .3 for s in sizes), sizes)
open_off = [o for o in E.hv_orders() if o[5] == 'open']
check('9.9.23: the daily cap of 40 is reached', E.bot.st['hv_day'].get(E.bot._count_today(), 0) >= 40, E.bot.st.get('hv_day'))
# V0.11 (S0-02, live.safety.one_gate): the kill switch's block (more than 12 orders of the bot in an hour) stops the harvest's new buys too;
# until V0.10 the harvest ignored it and churned on to its cap of 40
E = env(hv_n_sticky=False, hv_cap_keep=False); run_export(E); n_k = E.bot.st['hv_day'].get(E.bot._count_today(), 0)
E2 = env(hv_n_sticky=False, hv_cap_keep=False, one_gate=False); run_export(E2); n_k2 = E2.bot.st['hv_day'].get(E2.bot._count_today(), 0)
check('V0.11: with the kill switch on, the same churn is stopped by it before the cap (live.safety.one_gate; off = V0.10: the cap of 40 is reached)',
      n_k < 40 and any(e['kind'] == 'halt' and 'מתג עצירה אוטומטי' in e['text'] for e in E.bot.st['events']) and n_k2 >= 40, (n_k, n_k2))

# ---- switch on
E = env(); run_export(E)
n_on = len(cancels(E)); placed = E.bot.st['hv_day'].get(E.bot._count_today(), 0)
check('the same prices: no buy is cancelled', n_on == 0, (n_on, E.hv_orders()))
check('the same prices: three buys sent (depth 3), not 40', placed == 3, placed)
op = [o for o in E.hv_orders() if o[5] == 'open']
check('three buys rest on the book', len(op) == 3, op)
check('every resting buy is above the exchange minimum', all(o[2] >= .00026 and o[2] * o[3] >= 10 for o in op), op)
check('the lot count kept is shown in the status', E.bot.status['harvest'].get('n_keep') in (3, 4), E.bot.status['harvest'].get('n_keep'))

# a real move (more than the 0.5% band) still re-prices and re-sizes
E = env(); E.P[0] = 47100.; E.step(6); k0 = E.bot.st['harvest']['n_keep']
E.P[0] = 47100. * 1.03; E.step(12)
check('a 3% rise re-prices the buys (the anchor moved)', len(cancels(E)) >= 1, cancels(E))
check('...and the lot count follows the price out of the band', E.bot.st['harvest']['n_keep'] == 3 and k0 == 4, (k0, E.bot.st['harvest']['n_keep']))
op = [o for o in E.hv_orders() if o[5] == 'open']
check('...and every new buy is above the minimum', op and all(o[2] >= .00026 - 1e-12 and o[2] * o[3] >= 10 for o in op), op)
# inside the band the kept count stays, at the edge of the band it is let go
L_ = HV.Ladder(cash=50.); lim_ = LB.Limits({'baseMin': '0.00026'})
h_ = dict(n_keep=4)
check('inside the band: the kept 4 stays at 47,300$ (0.35% over the line)', E.bot._hv_n(h_, L_, 47300., lim_) == 4, h_)
h_ = dict(n_keep=4)
check('out of the band: at 47,500$ the count is 3', E.bot._hv_n(h_, L_, 47500., lim_) == 3, h_)
h_ = dict(n_keep=3)
check('...and back: the kept 3 stays at 46,950$ (0.4% under the line)', E.bot._hv_n(h_, L_, 46950., lim_) == 3, h_)

# ---- hv_cap_keep: a re-price the cap would not let go out keeps the resting buy
for flag in (False, True):
    E = env(hv_cap_keep=flag); E.P[0] = 47100.; E.step(6)
    d = E.bot._count_today(); E.bot.st['hv_day'][d] = 40
    E.P[0] = 47100. * 1.03; E.step(12)
    op = [o for o in E.hv_orders() if o[5] == 'open']
    if not flag: check('9.9.23: at the cap the re-price cancels and nothing replaces it (no buy on the book)', not op, op)
    else:
        check('at the cap the resting buys stay on the book', len(op) == 3 and not cancels(E), (op, cancels(E)))
        import glob, json
        rows = [json.loads(l) for f in glob.glob(f'{E.bot.dir}/blocks/*.jsonl') for l in open(f, encoding='utf-8')]
        check('...and the gate is written with its code', any(r.get('code') == 'hv_daycap' and 'נשארת' in r.get('text', '') for r in rows), [r.get('code') for r in rows])
# with room left the re-price is as before
E = env(); E.P[0] = 47100.; E.step(6); E.bot.st['hv_day'][E.bot._count_today()] = 30; E.P[0] = 47100. * 1.03; E.step(12)
check('with room under the cap the re-price goes on as before', len(cancels(E)) >= 1, cancels(E))
# cancels for other reasons are untouched by the cap
E = env(); E.P[0] = 47100.; E.step(6); E.bot.st['hv_day'][E.bot._count_today()] = 40; E.bot.set_harvest(mode='paused'); E.step(4)
check('a pause still cancels the buys at the cap', not [o for o in E.hv_orders() if o[5] == 'open'], E.hv_orders())

# ---- the code
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app', 'livebot.py'), encoding='utf-8').read()
check('both switches are in DEF, on', "hv_n_sticky=True" in src and "hv_cap_keep=True" in src)
check('the tested rule (harvest.py) is not changed by this fix', 'n_keep' not in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app', 'harvest.py'), encoding='utf-8').read())
done()
