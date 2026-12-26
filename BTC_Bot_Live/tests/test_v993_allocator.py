"""9.9.3 batch C5 (audit v2 stage 5.2, component 11): the Allocator (app/allocator.py), the single source of the sleeve caps.
Acceptance of stage 5.2: 10,000 random combinations, the caps of an account sum to 100% or less; a measured correlation enters the cap.
Shadow only by default: the caps are computed and recorded, and the executor changes nothing until allocator.enforce is true."""
import os, sys, random, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hx993 import *
import hx993 as HX
import allocator as AL
import pandas as pd, numpy as np

# ---- 1. the cap arithmetic on 10,000 random combinations
rng = random.Random(7); worst = 0.; bad = []
for i in range(10000):
    want = {s: rng.choice([0., rng.random(), rng.random() * 3, 1.]) for s in AL.SLEEVES}
    ceil = {s: rng.choice([1., rng.random(), 0., 2., -1.]) for s in AL.SLEEVES}
    corr = {s: rng.uniform(-1, 1) for s in AL.SLEEVES if rng.random() < .5}
    order = list(AL.SLEEVES); rng.shuffle(order)
    c = AL.caps(want, ceil, order, corr); tot = sum(c.values()); worst = max(worst, tot)
    if tot > 1 + 1e-9 or any(c[s] < 0 or c[s] > max(want[s], 0) + 1e-12 or c[s] > min(max(ceil[s], 0), 1) + 1e-12 for s in c): bad.append((want, ceil, c))
check('1 10,000 random combinations: every cap >= 0, <= what the sleeve wants, <= its own ceiling, and the sum <= 100%', not bad and worst <= 1 + 1e-9, (len(bad), worst, bad[:1]))
c = AL.caps(dict(core=.8, bid=.5, swing=.1), {}, AL.SLEEVES)
check('1 priority: the core first (80%), then swing (10%), the range buy gets what is left (10%)', abs(c['core'] - .8) < 1e-12 and abs(c['swing'] - .1) < 1e-12 and abs(c['bid'] - .1) < 1e-12, c)
c = AL.caps(dict(core=.5, harvest=.3, swing=.3), {}, AL.SLEEVES, dict(harvest=.5, swing=-.4, core=.9))
check('1 a measured correlation enters the cap: rho 0.5 -> the harvest cap is 1/1.5 of its ceiling (0.667 > want 0.3, so 0.3 stays)', abs(c['harvest'] - .3) < 1e-12, c)
c = AL.caps(dict(core=.2, harvest=.9), dict(harvest=.6), AL.SLEEVES, dict(harvest=.5))
check('1 ... with a ceiling of 60% and rho 0.5 the harvest cap is 40%', abs(c['harvest'] - .4) < 1e-12, c)
c = AL.caps(dict(core=.2, swing=.9), dict(swing=.6), AL.SLEEVES, dict(swing=-.5, core=.99))
check('1 a negative correlation changes nothing; the core is never cut by a correlation', abs(c['swing'] - .6) < 1e-12 and abs(c['core'] - .2) < 1e-12, c)

# ---- 2. what each sleeve of a real account asks for
def acct(**cfg):
    b = mk(**cfg); return b
b = mk(lab_rules=['r1']); b.set_swing(True, LB.SWING_CONFIRM)
pl = plan(target=.6, lab=[dict(id='r1', target=1.)]); pl['twin']['bid'] = dict(state=1, level=HX.P[0] * .97, notional=500., placed=iso(HX.T[0])); run(b, pl, 10)
A = AL.Allocator(b.home)
o = A.plan_for(b, HX.P[0], 'c1', plan=pl)
check('2 core 60% of the equity, lab 10% (one rule at 100% x trial share 10%), swing 10%', abs(o['want']['core'] - .6) < .01 and abs(o['want']['lab'] - .1) < .01 and abs(o['want']['swing'] - .1) < .01, o['want'])
check('2 the range buy asks 50% (500$ of a 1,000$ twin) and gets the 20% left: sum exactly 100%', abs(o['want']['bid'] - .5) < .01 and abs(o['caps']['bid'] - .2) < .01 and abs(o['sum'] - 1.) < 1e-6, o)
check('2 the range buy is listed as "would have been capped"', 'bid' in o['would_cap'], o['would_cap'])
check('2 shadow by default: enforce false in the plan field', o['enforce'] is False, o)
check('2 written to the log once (a change of the list), and again only when it changes', len(open(A.lpath, encoding='utf-8').read().splitlines()) == 1 and (A.plan_for(b, HX.P[0], 'c2', plan=pl) and len(open(A.lpath, encoding='utf-8').read().splitlines()) == 1), open(A.lpath, encoding='utf-8').read()[:300])
A.save(); check('2 the last caps are kept for the page', json.load(open(A.path, encoding='utf-8'))['accounts'][b.name]['cycle_id'] == 'c2')
b2 = mk(); A2 = AL.Allocator(b2.home, cfg=dict(on=False)); check('2 allocator.on false: no field', A2.plan_for(b2, HX.P[0], plan=plan()) is None)

# ---- 3. the executor: nothing changes while not enforced; inside the caps when enforced
def core_buy(alloc=None, **cfg):
    b = mk(**cfg); pl = plan(target=.5, **({'alloc': alloc} if alloc is not None else {})); run(b, pl, 10); run(b, pl, 10)
    ch = list(b.st['chases'].values()); return round(ch[0]['qty'] * HX.P[0], 2) if ch else 0.
base = core_buy()
check('3 caps in the plan with enforce false: the core buy is exactly the same', core_buy(dict(enforce=False, caps_usd=dict(core=50.))) == base, (base, core_buy(dict(enforce=False, caps_usd=dict(core=50.)))))
v = core_buy(dict(enforce=True, caps_usd=dict(core=120.)))
check('3 enforce true, core cap 120$: the core buy is at most 120$', 0 < v <= 120.01, v)
check('3 enforce true but safety.alloc_gate false: ignored', core_buy(dict(enforce=True, caps_usd=dict(core=120.)), safety=dict(alloc_gate=False)) == base)
for junk in (dict(enforce='true', caps_usd=dict(core=1.)), dict(enforce=True, caps_usd='x'), dict(enforce=True, caps_usd=dict(core='abc')), [1], 'x'):
    check(f'3 a broken alloc field {str(junk)[:40]!r}: no change', core_buy(junk) == base, core_buy(junk))
v = core_buy(dict(enforce=True, caps_usd=dict(core=1e9)))
check('3 a cap larger than the buy never makes it bigger', v == base, (v, base))

# ---- 4. correlations from the loop's books
idx = pd.date_range('2026-01-01', periods=60, freq='D'); r = np.random.default_rng(3).normal(0, .03, 60)
core = pd.Series(1000 * np.cumprod(1 + r), index=idx); hv = pd.Series(1000 * np.cumprod(1 + .5 * r + .001), index=idx)
books = {'v6c': core, 'hv_shadow': hv, 's1': pd.Series(1000 * np.cumprod(1 + np.random.default_rng(4).normal(0, .01, 60)), index=idx), 'v7': core, 'v7s': core}
cr = AL.corr_from_books(lambda f: books.get(f), 30)
check('4 the harvest that moves with the core: rho near 1; an independent swing: near 0', cr.get('harvest', 0) > .95 and abs(cr.get('swing', 1)) < .4, cr)
check('4 a book with fewer than 30 days gives no correlation', AL.corr_from_books(lambda f: books.get(f).iloc[:20] if f in books else None, 30) == {}, AL.corr_from_books(lambda f: books.get(f).iloc[:20], 30))
done()
