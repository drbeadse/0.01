# Reference form of the weekly lost-money account: synthetic numbers only. Integers: satoshi, micro-dollars; money in sat*uUSD/BTC = 1e-14 USD, so nothing is rounded.
import random, sys
S = 10**8                                    # satoshi in a BTC
ROWS = ('missed','late','gate','minimum','waiting','fault','fill_price','fee','harvest','settings','modules','hand','unexpl_gap','unexpl_books')
def frac(a, num, den): return a*num//den     # a target in satoshi, rounded once; every rung uses the same rounded number, so the ladder still telescopes
def usd_sat(u, p): return u*S//p             # micro-dollars -> satoshi at p
def split(iv):
    """one interval: P0,P1; books C,H,M,N (sat); E0 (uUSD) A_H A_out; w,we,wd (paper weight, weight as taken; per million); s (settings, per million); work (sat, signed), work_lab;
    held (sat, signed); lot (sat); path (late|missed); fills [(book,q,p,fee,kind)]; E1 measured, F flows"""
    r = dict.fromkeys(ROWS, 0); P0, P1 = iv['P0'], iv['P1']; dP = P1-P0; M6 = 10**6
    k0 = frac(usd_sat(iv['E0'],P0), iv['w'], M6)
    k1 = frac(usd_sat(iv['E0']-iv['A_H'],P0), iv['w'], M6)
    Ac = iv['E0']-iv['A_H']-iv['A_out']
    k2 = frac(usd_sat(Ac,P0), iv['w'], M6); k3 = frac(k2, iv['s'], M6)
    k4 = frac(frac(usd_sat(Ac,P0), iv['we'], M6), iv['s'], M6)
    r['harvest'] += (k0-k1)*dP - iv['H']*dP; r['settings'] += (k1-k3)*dP; r['modules'] -= iv['M']*dP; r['hand'] -= iv['N']*dP
    r[iv['path']] += (k3-k4)*dP
    g = k4-iv['C']
    def take(x): return 0 if g == 0 or x == 0 or (x > 0) != (g > 0) else (min(x, g) if g > 0 else max(x, g))
    a = take(iv['work']); g -= a; b = take(iv['held']); g -= b
    r[iv['work_lab']] += a*dP; r['gate'] += b*dP
    r['minimum' if abs(g) <= iv['lot'] else 'unexpl_gap'] += g*dP
    for bk, q, p, fee in iv['fills']:
        f = fee*S
        if bk == 'C': r['fill_price'] -= q*(P1-p); r['fee'] += f
        else: r[{'H':'harvest','M':'modules','N':'hand'}[bk]] -= q*(P1-p) - f
    paper = k0*dP; real = (iv['E1']-iv['E0']-iv['F'])*S
    r['unexpl_books'] = (paper-real) - sum(r[x] for x in ROWS if x != 'unexpl_books')
    assert sum(r.values()) == paper-real
    return r, paper-real
def world(rng, n=400, drop=0., dup=0., cent=False):
    """a random account with every ugly case; the books are kept by an independent ledger (cash and coins), so unexpl_books is a real check"""
    P = 80_000*10**6; U = 1000*10**6*S; B = dict(C=0,H=0,M=0,N=0); w = we = 0; tot = dict.fromkeys(ROWS,0); T = 0; cases = {}
    for i in range(n):
        X = sum(B.values()); E0n = U + X*P; E0 = E0n//S; res0 = E0n - E0*S
        A_H = min(E0, B['H']*P//S + rng.choice((0,0,200*10**6))); A_out = min(E0-A_H, rng.choice((0,0,0,50*10**6)))
        if rng.random() < .06: w = rng.choice((0,250000,500000,750000,1000000))
        if rng.random() < .5: we = w                                  # else the executor still has the old target: late or missed
        P1 = max(10**9, int(P*(1+rng.gauss(0, rng.choice((.0005,.02,.08))))));  fills = []; flow = 0
        for _ in range(rng.choice((0,0,1,3))):
            bk = rng.choice('CCCHMN'); q = rng.randint(-20_000,30_000)
            if q < 0: q = -min(-q, B[bk])
            p = int(P*(1+rng.uniform(-.01,.01))); fee = abs(q)*p//S*25//10000 if rng.random() < .3 else 0
            if q: fills.append((bk,q,p,fee))
        if rng.random() < .05: flow = rng.choice((1,-1))*rng.randint(1,400)*10**6      # a deposit or a withdrawal, also inside a fall
        booked = []
        iv = dict(P0=P,P1=P1,E0=E0,A_H=A_H,A_out=A_out,w=w,we=we,s=rng.choice((10**6,10**6,700000)),work=rng.randint(-60000,60000),work_lab=rng.choice(('waiting','fault')),
                  held=rng.choice((0,0,rng.randint(-60000,60000))),lot=18000,path=rng.choice(('late','missed')),**B)
        for f in fills:
            bk,q,p,fee = f; U -= q*p + fee*S; B[bk] += q
            if rng.random() >= drop: booked.append(f)
            if rng.random() < dup: booked.append(f)
        U += flow*S; X1 = sum(B.values()); E1n = U + X1*P1; E1 = E1n//S
        if cent: E1 = E1//10000*10000                                  # the exchange shows cents
        iv.update(fills=booked,E1=E1,F=flow); r, t = split(iv)
        for k in ROWS: tot[k] += r[k]
        T += t; lim = 2*S if not cent else 10001*S
        if not booked != (not fills): pass
        if booked == fills: assert abs(r['unexpl_books']) <= lim, (i, r['unexpl_books'])
        else: cases['caught' if abs(r['unexpl_books']) > lim else 'too small to see'] = cases.get('caught' if abs(r['unexpl_books']) > lim else 'too small to see',0)+1
        P = P1
    assert sum(tot.values()) == T
    return tot, T, cases
if __name__ == '__main__':
    rng = random.Random(7); m = 0
    for k in range(2000):
        tot, T, c = world(rng); m = max(m, abs(tot['unexpl_books']))
    print('2000 clean worlds x 400 intervals: every interval and every sum closes exactly; largest |books row| of a whole world, USD:', m/1e14)
    m = 0
    for k in range(500): tot, T, c = world(rng, cent=True); m = max(m, abs(tot['unexpl_books']))
    print('balances shown in cents: largest |books row| of a world of 400 intervals, USD:', m/1e14)
    C = {}
    for k in range(500):
        tot, T, c = world(rng, drop=.05, dup=.05)
        for a,b in c.items(): C[a] = C.get(a,0)+b
    print('a fill missing from the order log or written twice (5% each):', C)
    # the four named ugly cases, one interval each, by hand. 1000 USD, price 80,000
    base = dict(P0=80000*10**6,E0=1000*10**6,A_H=0,A_out=0,s=10**6,work=0,work_lab='waiting',held=0,lot=17875,path='late',C=0,H=0,M=0,N=0,fills=[],F=0)
    def show(n, **kw):
        iv = {**base, **kw}; iv['E1'] = kw.get('E1', None)
        if iv['E1'] is None:
            X = iv['C']+iv['H']+iv['M']+iv['N']; iv['E1'] = iv['E0'] + (X*(iv['P1']-iv['P0']) + sum(q*(iv['P1']-p) - f*S for _,q,p,f in iv['fills']))//S + iv['F']
        r, t = split(iv); print(n, 'lost', round(t/1e14,4), {a: round(b/1e14,4) for a,b in r.items() if abs(b) > 10**10})
    show('gate held a 500 USD buy, price -4%', w=500000, we=500000, held=625000, P1=76800*10**6)
    show('gate held a 500 USD buy, price +4%', w=500000, we=500000, held=625000, P1=83200*10**6)
    show('deposit of 400 USD inside a 5% fall, core on target', w=500000, we=500000, C=625000, P1=76000*10**6, F=400*10**6)
    show('hand sale of half the core at -2%, then -5%', w=500000, we=500000, C=312500, N=312500, P1=76000*10**6, fills=[('N',-312500,78400*10**6,0)])
    show('partial fill: 300 of 500 USD filled at the bid, +1%', w=500000, we=500000, work=625000, P1=80800*10**6, fills=[('C',375000,79990*10**6,0)])
    show('PC off over a decision to sell all, -9%', w=0, we=1000000, path='missed', C=1250000, P1=72800*10**6)
    show('leftover 6 USD under the minimum, +3%', w=500000, we=500000, C=617500, P1=82400*10**6)
    show('taker fee 0.25% on 500 USD', w=500000, we=500000, work=625000, P1=80000*10**6, fills=[('C',625000,80010*10**6,1250063)])
