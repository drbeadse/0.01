"""9.9.3 batch C6: the pre-registered rules (PREREG_rules_v993.md, results of research R1). All six rules FAILED their gates, so each one
that the bot has is available in config.json and OFF by default: A1, A2, D1 (live.rules in the executor), NF (rules.no_value_floor_without_mvrv)
and B2 (rules.bid_choice_mean3q, added here to the real-money twin). B1 (the core ensemble) is not built (KNOWN_LIMITS).
B2: the range-buy setting of a quarter by the mean of each setting's score at this quarter start and the two before it."""
import os, sys, json, types, importlib.util, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eng993 import check, make_home, import_engine, done, PKG
import numpy as np, pandas as pd

home = make_home(); E = import_engine(home); import livebot as LB
C = json.load(open(f'{PKG}/config.example.json', encoding='utf-8'))

# ---- every rule is off by default, in the engine and in the executor
check('1 defaults: B2 and NF off in config.example.json "rules"', C['rules'].get('bid_choice_mean3q') is False and C['rules'].get('no_value_floor_without_mvrv') is False, C['rules'])
check('1 defaults: the engine reads them off', E.RUL('bid_choice_mean3q', False) is False and E.RUL('no_value_floor_without_mvrv', False) is False)
R = LB.DEF['rules']; RC = (C.get('live') or {}).get('rules') or {}
check('1 defaults: A1, A2, D1 off in the executor (LiveBot DEF)', R['bid_no_buy_core0'] is False and R['bid_cap_share'] == 0. and R['surprise_bid_scale'] == 1., R)
check('1 defaults: A1, A2, D1 off and documented in config.example.json live.rules', RC.get('bid_no_buy_core0') is False and RC.get('bid_cap_share') == 0 and RC.get('surprise_bid_scale') == 1, RC)

# ---- B2 in the twin: built in, and with the switch off the twin calls the frozen Z.choose itself
check('2 the twin is built and B2 is available in it (the frozen line was found once)', E.SIMRT is not None and E.RT_HOOKS['b2'] is True, E.RT_HOOKS)
g_ = E.SIMRT.__globals__
check('2 switch off: the twin\'s chooser is the frozen Z.choose', g_['_RT_B2']() is False)
E.conf.setdefault('rules', {})['bid_choice_mean3q'] = True
check('2 switch on: the twin uses choose_mean3q', g_['_RT_B2']() is True and g_['choose_mean3q'] is E.choose_mean3q)
E.conf['rules']['bid_choice_mean3q'] = False

# ---- the chooser itself, on trips made up so that one quarter and three quarters disagree
Z = E.W7.Z; mt = Z.CONFIG['min_trips']
a = pd.Timestamp('2024-07-01', tz='UTC')
def trips(rows): return pd.DataFrame(dict(t=[pd.Timestamp(t, tz='UTC') for t, _ in rows], ret=[r for _, r in rows]))
base = [(f'2023-0{m}-1{k}', .0) for m in range(1, 7) for k in range(max(mt // 6 + 1, 1))]
# g1: steady winner over 9 months; g2: one big win in the last quarter after losses (best at this quarter start only)
T = {(50, 3, 1.5): trips(base + [('2023-11-01', .05), ('2024-02-01', .05), ('2024-05-01', .05)]),
     (30, 2, 1.3): trips(base + [('2023-11-01', -.06), ('2024-02-01', -.04), ('2024-06-01', .30)]),
     (70, 5, 1.2): trips(base[:max(mt - 1, 0)])}                       # too few trips: not eligible
g0, s0, _ = Z.choose(T, a, mt); g1, s1, b1 = E.choose_mean3q(T, a, mt)
check('3 the frozen chooser takes the best score at this quarter start (the late big win)', g0 == (30, 2, 1.3), (g0, s0))
check('3 B2 takes the best mean of the three quarter starts (the steady one)', g1 == (50, 3, 1.5), (g1, s1, b1))
sc = {g: float(np.mean([float(np.log1p(x.ret[x.t < q]).sum()) for q in (a, a - pd.DateOffset(months=3), a - pd.DateOffset(months=6))])) for g, x in T.items() if (x.t < a).sum() >= mt}
check('3 B2 score = the mean of the cumulative score at a, a-3 months, a-6 months', abs(s1 - max(sc.values())) < 1e-12 and (70, 5, 1.2) not in [b[0] for b in b1], (s1, sc))
neg = {g: trips(base + [('2024-05-01', -.1)]) for g in list(T)[:2]}
check('3 B2 keeps the frozen "score > 0, else no range buy"', E.choose_mean3q(neg, a, mt)[0] is None and Z.choose(neg, a, mt)[0] is None)
same = {g: trips(base + [('2023-11-01', .05)]) for g in list(T)[:2]}
check('3 B2 keeps the frozen order on a tie (the first maximum wins)', E.choose_mean3q(same, a, mt)[0] == Z.choose(same, a, mt)[0] == list(T)[0])

# ---- a frozen V7 without the chooser line: the twin is still built, B2 is not available (never a twin disabled by the rule)
d = tempfile.mkdtemp(prefix='e993f_'); f = os.path.join(d, 'fake_v7.py')
open(f, 'w').write("Z = None\ndef simulate(I, start='2012-01-01', **kw):\n    E5 = ok = 1\n    okb = (E5 >= 0.) & (E5 <= 1.01) & ok;\n    return okb\n")
sp = importlib.util.spec_from_file_location('fake_v7', f); fm = importlib.util.module_from_spec(sp); sp.loader.exec_module(fm)
E.RT_HOOKS['b2'] = None; fn = E.make_rt(fm)
check('4 frozen source without the chooser line: the twin builds, B2 marked not available', callable(fn) and E.RT_HOOKS['b2'] is False and fn(True, None) == 1, E.RT_HOOKS)
done()
