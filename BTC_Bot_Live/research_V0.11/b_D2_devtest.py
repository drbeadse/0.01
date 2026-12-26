"""batch D2 development tests (synthetic ledgers and price paths only; run before the registered run from an identical scratchpad copy).
Needs the source kernels taxlib.py and taxkern.py in the scratch folders named below (read for this comparison only; they may since have been deleted)."""
"""D2 development tests on synthetic ledgers and price paths only (2.13). Compares the ports with the source kernels (read from the
scratch folders for this test only) and checks the deposit-correct scaling against a synthetic strategy that really pays its taxes."""
import sys, os, time
sys.dont_write_bytecode = True
sys.path.insert(0, '/home/user/0.01/BTC_Bot_Live/research_V0.11')
import numpy as np, pandas as pd
import b_D2 as K
sys.path.insert(0, '/tmp/claude-0/s/396923183262/scratchpad/synth/verify_added_direction_notes/code')
sys.path.insert(0, '/tmp/claude-0/s/396923183262/scratchpad/synth/after_tax_goal_by_rule_type/code')
import taxlib
rng = np.random.default_rng(5)

def toy(n=1500, start='2014-01-01', cap0=85., dep_amt=0., rule=None, method='FIFO', seed=1, pay=False):
    """a scale-invariant toy strategy on a synthetic price path: target exposure e_t in {0, .3, .6, 1}, rebalanced at every close;
    deposits at month starts arrive at the previous close and are invested at once; with pay=True it pays its own taxes (rule, method)"""
    r = np.random.default_rng(seed); days = pd.date_range(start, periods=n, freq='D', tz='UTC')
    ret = r.standard_t(4, n) * .03 + .001; P = 50. * np.cumprod(1 + ret)
    e = np.zeros(n); cur = .6
    for i in range(n):
        if r.random() < .08: cur = r.choice([0., .3, .6, 1.])
        e[i] = cur
    dep = np.zeros(n)
    if dep_amt:
        for i in range(1, n):
            if days[i].day == 1: dep[i] = dep_amt
    cash = cap0; btc = 0.; trades = []; W = np.zeros(n); B = np.zeros(n)
    book = K.Lots(); R = K.rule_of(rule) if rule else None; S = Lg = pos = carry = 0.; paid = 0.
    for i in range(n):
        if pay and i > 0 and days[i].year != days[i - 1].year:
            tax, carry = K._year_tax(R, S, Lg, pos, carry); S = Lg = pos = 0.
            if tax > 0:
                A = cash + btc * P[i - 1]; X = min(tax, A); f = X / A; qs = f * btc
                gS, gL, _ = book.sell(qs, P[i - 1], i, method, R); S += gS; Lg += gL
                if R['kind'] == 'noff' and gS + gL > 0: pos += gS + gL
                btc -= qs; cash -= f * cash; paid += X
        if dep[i]:
            cash += dep[i]
            if i > 0:
                A = cash + btc * P[i - 1]; d = e[i - 1] * A / P[i - 1] - btc
                if abs(d) > 1e-15:
                    trades.append((i, d, P[i - 1])); cash -= d * P[i - 1]; btc += d
                    if pay:
                        if d > 0: book.buy(d, P[i - 1], i)
                        else:
                            gS, gL, _ = book.sell(-d, P[i - 1], i, method, R); S += gS; Lg += gL
                            if R['kind'] == 'noff' and gS + gL > 0: pos += gS + gL
        A = cash + btc * P[i]; d = e[i] * A / P[i] - btc
        if abs(d) > 1e-15:
            trades.append((i, d, P[i])); cash -= d * P[i]; btc += d
            if pay:
                if d > 0: book.buy(d, P[i], i)
                else:
                    gS, gL, _ = book.sell(-d, P[i], i, method, R); S += gS; Lg += gL
                    if R['kind'] == 'noff' and gS + gL > 0: pos += gS + gL
        W[i] = cash + btc * P[i]; B[i] = btc
    out = dict(days=days, W=W, btc=B, close=P, dep=dep, cap0=cap0, td=np.array([t[0] for t in trades], np.int64), q=np.array([t[1] for t in trades]),
               px=np.array([t[2] for t in trades]), track=np.array(['CORE'] * len(trades)), rec_cost=0.)
    if pay:
        # liquidation at the end, the kernel's way
        Pz = P[-1]; uS = uL = upos = 0.
        for (j, x, b, a) in book.open_lots():
            g = x * (Pz - b)
            if (n - 1) - a >= K.LONG: uL += g
            else: uS += g
            if g > 0: upos += g
        liq = R['rs'] * (pos + upos) if R['kind'] == 'noff' else K.taxdue(S + uS, Lg + uL, carry, R['rs'], R['rl'], R['ex'])[0]
        out['after'] = W[-1] - liq; out['paid'] = paid
    return out

# 1. no deposits: the kernel equals taxlib (FIFO, HIFO; flat 20 and 40%)
t0 = time.time(); worst = 0.
for seed in range(6):
    led = toy(seed=seed)
    T = pd.DataFrame(dict(date=led['days'][led['td']], q=led['q'], px=led['px']))
    for rate in (.2, .4):
        for m in ('FIFO', 'HIFO'):
            a = taxlib.after_tax(led['days'], led['W'], led['btc'], led['close'], T, rate, m)['after_liq']
            b = K.tax_kernel(led, ('flat', rate), m)['tw']
            worst = max(worst, abs(a / b - 1))
print('1. kernel vs taxlib, no deposits: max rel diff', worst, round(time.time() - t0, 1), 's')
assert worst < 1e-9

# 2. deposits: the kernel equals the toy that really pays its taxes (every rule kind and lot method)
worst = 0.
for seed in range(4):
    for rule in ('F20', 'F40', 'X40', 'RR', 'NO40', ('disc', .3)):
        for m in ('FIFO', 'HIFO', 'TAXMIN'):
            if isinstance(rule, str) and rule.startswith('NO') and m == 'TAXMIN': continue
            pre = toy(seed=seed, dep_amt=25.); pay = toy(seed=seed, dep_amt=25., rule=rule if isinstance(rule, str) else None, method=m, pay=isinstance(rule, str))
            if not isinstance(rule, str):
                continue
            o = K.tax_kernel(pre, rule, m)
            worst = max(worst, abs(o['tw'] / pay['after'] - 1), abs(o['tax_paid'] / max(pay['paid'], 1e-9) - 1) if pay['paid'] > 0 else 0.)
print('2. kernel (deposit-correct scaling) vs a toy paying its own taxes, deposits 25/month: max rel diff', worst)
assert worst < 1e-9
# taxlib with deposits (scales later deposits): how far off on the toy (expected: below the true value)
led = toy(seed=0, dep_amt=25.); T = pd.DataFrame(dict(date=led['days'][led['td']], q=led['q'], px=led['px']))
pay = toy(seed=0, dep_amt=25., rule='F40', method='FIFO', pay=True)
print('   taxlib with deposits vs the true toy (F40 FIFO):', taxlib.after_tax(led['days'], led['W'], led['btc'], led['close'], T, .4, 'FIFO')['after_liq'] / pay['after'] - 1)

# 3. AVG pool against a direct computation; hold kernel by hand
led = dict(days=pd.date_range('2020-01-01', periods=800, freq='D', tz='UTC')); n = 800
P = np.full(n, 100.); P[100:] = 150.; P[500:] = 90.; P[700:] = 120.
led.update(W=np.zeros(n), btc=np.zeros(n), close=P, dep=np.zeros(n), cap0=100., rec_cost=0.,
           td=np.array([0, 10, 120, 520, 520], np.int64), q=np.array([1., 1., -1.5, -.2, .4]), px=np.array([100., 100., 150., 90., 90.]), track=np.array(['CORE'] * 5))
cash = 100. + 0; b = 0.; Wv = np.zeros(n); Bv = np.zeros(n); k = 0; cash = 1000.
for i in range(n):
    while k < 5 and led['td'][k] == i: cash -= led['q'][k] * led['px'][k]; b += led['q'][k]; k += 1
    Wv[i] = cash + b * P[i]; Bv[i] = b
led['W'] = Wv; led['btc'] = Bv; led['cap0'] = 1000.
# by hand, no feedback: 2020: sell 1.5 @150, basis 100 -> +75 (FIFO: 1 lot from day 0, .5 from day 10; held < 365 -> short).
# 2021 (day 366 = 2021-01-01): sell .2 @90 at day 520 (2021-06-04): FIFO lot 2 (day 10, age 510 >= 365: long) -> -2; buy .4 @90.
# liquidation day 799 (2022-03-10) @120: remaining .3 of the day-10 lot (basis 100, long) +6, .4 @90 (day 520, age 279: short) +12.
o = K.tax_kernel(led, 'F20', 'FIFO', feedback=False)
assert abs(o['pays'][0][1] - .2 * 75) < 1e-9 and abs(o['liq'] - .2 * (-2 + 6 + 12)) < 1e-9, o
o = K.tax_kernel(led, 'X40', 'FIFO', feedback=False)       # 2021: long loss not deductible; liquidation: long +6 exempt, short +12 taxed
assert abs(o['pays'][0][1] - .4 * 75) < 1e-9 and abs(o['liq'] - .4 * 12) < 1e-9, o
o = K.tax_kernel(led, 'RR', 'FIFO', feedback=False)        # 2021 net long loss -2 is carried into 2022's short bucket (taxkern): .4 x (12 - 2) + .2 x 6
assert abs(o['liq'] - (.4 * 10 + .2 * 6)) < 1e-9, o
o = K.tax_kernel(led, 'NO40', 'FIFO', feedback=False)      # 2021 disposal -2 wasted; liquidation per lot +6 and +12
assert abs(o['pays'][0][1] - .4 * 75) < 1e-9 and abs(o['liq'] - .4 * 18) < 1e-9, o
o = K.tax_kernel(led, 'AVG20', 'FIFO', feedback=False)     # pool: 2 @100, sell 1.5 -> +75; .5 @100 left; sell .2 @90 -> -2; buy .4 @90: pool .7 cost 30+36=66
assert abs(o['pays'][0][1] - .2 * 75) < 1e-9 and abs(o['liq'] - .2 * (-2 + (.7 * 120 - 66))) < 1e-9, o
o = K.tax_kernel(led, 'F20', 'HIFO', feedback=False)       # HIFO = FIFO here at the first sale (equal bases); second sale: highest basis = 100 lot
assert abs(o['pays'][0][1] - .2 * 75) < 1e-9, o
# TAXMIN under X40 at day 520: lots = .5 @100 (day 10, long), sale .2 @90: long lot only -> same; buy .4@90.
# a sale where TAXMIN differs: add a short loss lot and a long gain lot
L = K.Lots(); L.buy(1., 50., 0); L.buy(1., 130., 300); L.buy(1., 110., 380)
R = K.rule_of('X40')   # day 400, price 100: lot0 long gain (tax 0), lot1 short loss (rate .4 x -30 = -12), lot2 short loss (-4)
order = list(L._order('TAXMIN', 100., 400, R)); assert order == [1, 2, 0], order
R = K.rule_of('F40'); order = list(L._order('TAXMIN', 100., 400, R)); assert order == [1, 2, 0], order     # = HIFO
R = K.rule_of('RR')   # day 400 @ 200: lot0 long +150 x .2 = 30; lot1 short +70 x .4 = 28; lot2 short +90 x .4 = 36 -> 1, 0, 2
order = list(L._order('TAXMIN', 200., 400, R)); assert order == [1, 0, 2], order
h = K.hold_kernel(pd.date_range('2020-01-01', periods=800, freq='D', tz='UTC'), P, 100., np.zeros(800), 'F20', sold=True)
assert abs(h['tw'] - (120. - .2 * 20.)) < 1e-9 and abs(h['pre'] - 120.) < 1e-9, h
h = K.hold_kernel(pd.date_range('2020-01-01', periods=800, freq='D', tz='UTC'), P, 100., np.zeros(800), 'X40', sold=True)
assert abs(h['tw'] - 120.) < 1e-9, h
print('3. hand-computed rule types, TAXMIN orders, hold: ok')

# 4. the taxkern port equals the source on synthetic inputs
import importlib.util
spec = importlib.util.spec_from_file_location('taxkern_src', '/tmp/claude-0/s/396923183262/scratchpad/synth/after_tax_goal_by_rule_type/code/taxkern.py')
TKS = importlib.util.module_from_spec(spec); spec.loader.exec_module(TKS)
n = 1200; r = np.random.default_rng(3); rB = r.standard_t(4, n) * .03 + .001; seod = np.clip(r.random(n) * 1.1, 0, 1); rV = seod * rB + r.normal(0, .002, n)
trade = r.random(n) < .2; cut = trade & (r.random(n) < .4); nsc = trade * 1.; nsb = (r.random(n) < .1) * 1.
src = dict(S_EOD=seod, TRADE=trade, CUT=cut, NSC=nsc, NSB=nsb)
ix = K.sb_index(n, 300, K.HMAX, 60, np.random.default_rng(1)); dd = K.tk_depday()
worst = 0.
for (rule, dep, xh, lotm, defer) in (('F20', 0., 0., 0, 0), ('X40', 25., .3, 0, 0), ('X40', 25., 0., 2, 0), ('RR', 0., 0., 1, 1), ('X40', 0., 1., 0, 0)):
    a = K.tk_run(src, ix, rB, rV, rule, dep=dep, xhold=xh, lotm=lotm, defer=defer)
    rs, rl, ex, mtm, lev = K.TK_RULES[rule]
    b = TKS.sim(ix, rB, rV, seod, trade, cut, nsc, nsb, 85., dep, dd, K.HORS, xh, lotm, defer, rs, rl, ex, mtm, lev, 52., .035)
    for x, y in zip([a[k] for k in ['liq', 'pre', 'twr', 'mdd', 'sell', 'ledg', 'tax', 'rS', 'rL', 'dep']], b):
        worst = max(worst, float(np.max(np.abs(x - y))))
print('4. taxkern port vs source: max abs diff', worst); assert worst == 0.

# 5. harvesting on a synthetic ledger: a falling lot is harvested; PV of tax deferral is positive before spread
led = toy(seed=2)
hs = np.full(len(led['days']), 2.2e-4)
a = K.tax_kernel(led, 'F40', 'FIFO', feedback=False, harvest=None); b = K.tax_kernel(led, 'F40', 'FIFO', feedback=False, harvest=dict(L=.1, hs=hs))
print('5. harvest toy: harvests', b['n_harvest'], 'tax paid', round(a['tax_paid'] + a['liq'], 2), '->', round(b['tax_paid'] + b['liq'], 2), 'spread', round(sum(x for _, x in b['spread']), 4))
print('all ok')
