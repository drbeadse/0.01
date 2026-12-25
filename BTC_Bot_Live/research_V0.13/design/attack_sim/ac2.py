"""ATTACK on design_lost.md. SYNTHETIC ONLY, own code."""
import numpy as np, time, math
t0=time.time(); rng=np.random.default_rng(5); W=4000; n=730; g=list(range(28,n+1,28)); y1=np.array(g)<=365
def win(x): c=np.cumsum(np.pad(x,((0,0),(1,0))),1); return np.stack([c[:,k]-c[:,max(0,k-182)] for k in g],1)
print('C. ugly cases by hand, account 1,000, price 80,000')
S=80000.
print('  deposit 400 at -2.5%% of a fall to -5%%, target 50%%, core on target, order not filled yet: lost %.2f (E5 says 0)'%(400*.5/(S*.975)*(S*.95-S*.975)))
q=300/S; print('  300 of 500 filled at 79,990, then +1%%: design waiting 5.00, fill price -3.04 | by the moment of the fill: waiting %.2f, fill price %.2f, total %.2f'%(200/S*800,-q*10,200/S*800-q*10))
print('  crash inside the 60 s before the feed is written, one 500 dollar fill lost: maker 4 bp inside the middle -> books %.2f bp of the account; taker at 0.25%% -> %.2f bp (day limit 2, 28-day limit 10)'%(500*4e-4/1000*1e4,500*25e-4/1000*1e4))
print('D. lab table: own fixed-b code with and without the plain daily t of 3.75, effect -2, a year')
for s in (5.,8.,12.):
    z=rng.standard_normal((3000,364))*s-2; a=np.zeros((3000,2),bool)
    for L in range(84,365,28):
        y=z[:,:L]; mu=y.mean(1); e=y-mu[:,None]; K=int(.3*L); v=(e*e).mean(1)
        for k in range(1,K+1): v+=2*(1-k/(K+1))*(e[:,k:]*e[:,:-k]).sum(1)/L
        t=mu/np.sqrt(np.maximum(v,1e-9)/L); p=mu/(y.std(1,ddof=1)/math.sqrt(L)); a[:,0]|=t<=-5; a[:,1]|=(t<=-5)&(p<=-3.75)
    print('  scatter %.0f: decided within 364 days without 3.75 %.0f%%, with it %.0f%%'%(s,100*a[:,0].mean(),100*a[:,1].mean()),flush=True)
print('%.0fs'%(time.time()-t0))
