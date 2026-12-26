# Reference form of the weekly lost-money account, second version (after ident.py showed two faults: a balance read must close one interval AND open the next, and coins
# moved by hand need a row of their own). Synthetic numbers only. Units: satoshi, micro-dollars; money in sat*uUSD/BTC = 1e-14 USD: nothing is rounded.
import random, time
S = 10**8; M6 = 10**6
ROWS = ('missed','late','gate','minimum','waiting','fault','fill_price','fee','harvest','settings','modules','hand','unexpl_gap','unexpl_books')
def coins(w, e, p): return w*e//M6*S//p      # weight (per million) of e micro-dollars, in satoshi at p
def split(iv):
    """B, Be: the paper core's coins and the coins of the target the executor had (both fixed from 00:05 to 00:05, changed only by a decision or a flow), on the WHOLE account"""
    r = dict.fromkeys(ROWS, 0); P0, P1, E0 = iv['P0'], iv['P1'], iv['E0']; dP = P1-P0
    in_h = E0-iv['A_H']; core = in_h-iv['A_out']
    k0 = iv['B']; k1 = k0*in_h//E0; k3 = k0*core//E0*iv['s']//M6; k4 = iv['Be']*core//E0*iv['s']//M6
    r['harvest'] += (k0-k1)*dP - iv['H']*dP; r['settings'] += (k1-k3)*dP; r['modules'] -= iv['M']*dP; r['hand'] -= iv['N']*dP; r[iv['path']] += (k3-k4)*dP
    g = k4-iv['C']
    def take(x): return 0 if g == 0 or x == 0 or (x > 0) != (g > 0) else (min(x, g) if g > 0 else max(x, g))
    h = take(iv.get('by_hand', 0)); g -= h; a = take(iv['work']); g -= a; b = take(iv['held']); g -= b
    r['hand'] += h*dP; r[iv['work_lab']] += a*dP; r['gate'] += b*dP; r['minimum' if abs(g) <= iv['lot'] else 'unexpl_gap'] += g*dP
    for bk, q, p, fee in iv['fills']:
        if bk == 'C': r['fill_price'] -= q*(P1-p); r['fee'] += fee*S
        else: r[{'H':'harvest','M':'modules','N':'hand'}[bk]] -= q*(P1-p) - fee*S
    T = k0*dP - (iv['E1']-E0-iv['F'])*S; r['unexpl_books'] = T - sum(r[x] for x in ROWS if x != 'unexpl_books'); return r, T
def world(rng, days=60, k=10, drop=0., dup=0., cent=False, dust=0.):
    P = 80_000*M6; U = 1000*M6*S; B = dict(C=0,H=0,M=0,N=0); w = we = 0; tot = dict.fromkeys(ROWS,0); T = 0; cases = {}; q_ = 10000 if cent else 1
    shown = lambda p: (U + sum(B.values())*p)//S//q_*q_
    E = shown(P); worst_day = 0
    for d in range(days):
        if rng.random() < .3: w = rng.choice((0,250000,500000,750000,1000000))
        Bp = coins(w, E, P); Be = coins(we, E, P); P_o, E_o, F_d, pap = P, E, 0, 0; day = dict.fromkeys(ROWS,0)
        for i in range(k):
            if we != w and rng.random() < .3: we = w; Be = Bp
            A_H = min(E, B['H']*P//S + rng.choice((0,200*M6))); A_out = min(E-A_H, rng.choice((0,0,50*M6)))
            P1 = max(10**9, int(P*(1+rng.gauss(0, rng.choice((.0005,.01,.04)))))); fills = []; F = 0; c0 = dict(B)
            for _ in range(rng.choice((0,0,1,3))):
                bk = rng.choice('CCCHMN'); q = rng.randint(-20_000,30_000); q = -min(-q, B[bk]) if q < 0 else q
                p = int(P*(1+rng.uniform(-.01,.01))); fee = abs(q)*p//S*25//10000 if rng.random() < .3 else 0
                if q: fills.append((bk,q,p,fee)); U -= q*p + fee*S; B[bk] += q
            booked = [f for f in fills if rng.random() >= drop]; booked += [f for f in booked if rng.random() < dup]
            if rng.random() < .02: F = max(rng.choice((1,-1))*rng.randint(1,400)*M6, -(E//3)); U += F*S
            if rng.random() < dust: U -= 30_000*S                          # three cents that no record explains
            E1 = shown(P1); iv = dict(P0=P,P1=P1,E0=E,E1=E1,F=F,B=Bp,Be=Be,A_H=A_H,A_out=A_out,s=rng.choice((M6,700000)),work=rng.randint(-60000,60000),work_lab=rng.choice(('waiting','fault')),
                      held=rng.choice((0,rng.randint(-60000,60000))),by_hand=rng.choice((0,0,20000)),lot=18000,path=rng.choice(('late','missed')),fills=booked,**c0)
            r, t = split(iv); T += t; pap += Bp*(P1-P)
            for a in ROWS: tot[a] += r[a]; day[a] += r[a]
            if sorted(booked) != sorted(fills): c = 'caught' if abs(r['unexpl_books']) > (3*q_)*S else 'too small to see'; cases[c] = cases.get(c,0)+1
            elif not dust: assert abs(r['unexpl_books']) <= 2*q_*S+10**9, r['unexpl_books']
            if F: Bp += coins(w, F, P1) if F > 0 else -coins(w, -F, P1); Be += coins(we, F, P1) if F > 0 else -coins(we, -F, P1)      # a flow joins the paper core at the mid it was seen at
            F_d += F; P = P1; E = E1
        assert sum(day.values()) == pap - (E-E_o-F_d)*S                    # the day closes on five numbers: paper coins, two prices, two values of the account
        worst_day = max(worst_day, abs(day['unexpl_books']))
    assert sum(tot.values()) == T
    return tot, T, cases, worst_day
if __name__ == '__main__':
    t0 = time.time(); rng = random.Random(7); m = 0
    for k in range(3000): m = max(m, abs(world(rng)[0]['unexpl_books']))
    print('3000 clean worlds of 60 days: every interval, day and world closes exactly; largest books row of a world, USD:', m/1e14)
    m = 0
    for k in range(1000): m = max(m, abs(world(rng, cent=True)[0]['unexpl_books']))
    print('balances shown in whole cents: largest books row of a world of 60 days, USD:', m/1e14)
    C = {}
    for k in range(500):
        for a,b in world(rng, drop=.05, dup=.05)[2].items(): C[a] = C.get(a,0)+b
    print('a fill missing from the log or written twice:', C)
    # the total of a day does not depend on how many rows were stored
    P = [80000*M6]
    for i in range(300): P.append(int(P[-1]*(1+rng.gauss(0,.002))))
    def day(step):
        idx = list(range(0,301,step)); T = 0; R = dict.fromkeys(ROWS,0); X = 500_000; E = lambda p: (600*M6*S + X*p)//S
        for a,b in zip(idx, idx[1:]):
            r,t = split(dict(P0=P[a],P1=P[b],E0=E(P[a]),E1=E(P[b]),F=0,B=700_000,Be=700_000,A_H=0,A_out=0,s=M6,work=200_000,work_lab='waiting',held=0,lot=18000,path='late',C=X,H=0,M=0,N=0,fills=[])); T += t
            for z in ROWS: R[z] += r[z]
        return T, R['waiting']
    print('one day stored as 1, 10, 60 and 300 rows, total and waiting row (USD):', [tuple(round(v/1e14,6) for v in day(s)) for s in (300,30,5,1)])
    base = dict(P0=80000*M6,E0=1000*M6,A_H=0,A_out=0,s=M6,work=0,work_lab='waiting',held=0,lot=17875,path='late',C=0,H=0,M=0,N=0,fills=[],F=0)
    def show(n, **kw):
        iv = {**base, **kw}; iv.setdefault('Be', iv['B']); X = iv['C']+iv['H']+iv['M']+iv['N']
        iv['E1'] = iv['E0'] + (X*(iv['P1']-iv['P0']) + sum(q*(iv['P1']-p) - f*S for _,q,p,f in iv['fills']))//S + iv['F']
        r, t = split(iv); print(' ', n, '| lost', round(t/1e14,2), {a: round(b/1e14,2) for a,b in r.items() if abs(b) > 10**11})
    print('by hand: an account of 1,000 USD (made up), price 80,000')
    show('gate held a 500 USD buy, price -4%', B=625000, held=625000, P1=76800*M6)
    show('gate held a 500 USD buy, price +4%', B=625000, held=625000, P1=83200*M6)
    show('deposit of 400 USD in a 5% fall, core on target', B=625000, C=625000, P1=76000*M6, F=400*M6)
    show('hand sale of half the core at -2%, then on to -5%', B=625000, C=312500, N=312500, by_hand=312500, P1=76000*M6, fills=[('N',-312500,78400*M6,0)])
    show('300 of 500 USD filled at the bid, +1%', B=625000, work=625000, P1=80800*M6, fills=[('C',375000,79990*M6,0)])
    show('PC off over a decision to sell all, -9%', B=0, Be=1250000, path='missed', C=1250000, P1=72800*M6)
    show('PC off over a decision to sell all, +6%', B=0, Be=1250000, path='missed', C=1250000, P1=84800*M6)
    show('leftover 6 USD under the minimum, +3%', B=625000, C=617500, P1=82400*M6)
    show('half the money in the harvest, holding 100 USD of coins, +5%', B=625000, A_H=500*M6, C=312500, H=125000, P1=84000*M6)
    show('taker fee 0.25% on 500 USD', B=625000, work=625000, P1=80000*M6, fills=[('C',625000,80010*M6,1250156)])
    print('seconds', round(time.time()-t0,1))
