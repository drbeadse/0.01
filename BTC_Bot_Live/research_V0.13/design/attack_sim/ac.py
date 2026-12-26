"""ATTACK on design_lost.md. SYNTHETIC ONLY, own code."""
import numpy as np, time, math
t0=time.time(); rng=np.random.default_rng(5); W=4000; n=730; g=list(range(28,n+1,28)); y1=np.array(g)<=365
def win(x): c=np.cumsum(np.pad(x,((0,0),(1,0))),1); return np.stack([c[:,k]-c[:,max(0,k-182)] for k in g],1)
print('A. bar A with the condition of 2.5 (not explained < realised amount of the cause, sums of absolute daily amounts, 182 days)')
def go(nm,miss,u,lat=90.48,frac=1.):
    dec=rng.random((W,n))<14/365; r=np.abs(rng.standard_t(5,(W,n))/math.sqrt(5/3)*.029)*1e4*.42       # bp of the account, .42 of the money per decision
    ep=miss&~np.pad(miss,((0,0),(1,0)))[:,:-1]; real=np.zeros((W,n)); stale=np.zeros(W,bool)
    for d in range(n):                                            # the old target stays until the first day that is not missed
        stale=(stale|dec[:,d])&miss[:,d]; real[:,d]=np.where(stale,r[:,d]*frac,0)
    bar=(win(miss*lat)/182>3)&(win(ep.astype(float))>=2); out=[]
    for noise in (0.,.05,.2,.5): ok=win(np.abs(rng.normal(0,1.2533*noise,(W,n))) if noise else np.zeros((W,n)))<win(real); h=bar&ok; out.append('%.0f%%/%.0f%%'%(100*h[:,y1].any(1).mean(),100*h.any(1).mean()))
    print('  %-34s without the condition %.0f%%/%.0f%% | with it, not explained 0 / 0.05 / 0.2 / 0.5 bp a day: %s'%(nm,100*bar[:,y1].any(1).mean(),100*bar.any(1).mean(),'  '.join(out)))
for k in (6,12,18,26,52): go('%d missed days a year'%k,rng.random((W,n))<k/365,0)
go('4 h late, 52 days a year',rng.random((W,n))<52/365,0,27.25,math.sqrt(4/24))
print('  P(7 missed days hold no decision) = %.2f'%((1-14/365)**7))
print('B. a healthy bot: real core looks every hour, paper core only at 00:05, band 2% of the money, no cost, no delay')
import numba as nb
@nb.njit
def band(seed,days,w,vol,lim,hourly):
    np.random.seed(seed); P=1.; E=1.; C=w; day=np.zeros(days); big=np.zeros(days); ntr=0; B=w; t=0
    for d in range(days):
        E0=E; sB=B*P/E                                               # paper starts from the real value at its own share
        if abs(sB-w)>=.02: sB=w
        B=sB*E/P
        for h in range(24):
            if (hourly or h==0) and abs(w-C*P/E)>=.02: C2=w*E/P; C=C2; ntr+=1
            r=vol/math.sqrt(8766.)*np.random.standard_normal()/math.sqrt(np.random.chisquare(5.)/5.)*math.sqrt(.6); dP=P*r; gp=B-C
            if abs(gp)*P/E>lim: day[d]+=gp*dP/E0*1e4; big[d]=1
            E+=C*dP; P+=dP
    return day,big,ntr
for vol in (.5,.8):
    for w in (.25,.5,.75):
        for lim in (.02,):
            dd=[];rr=[];tr=0;red=0;tot=0
            for s in range(200):
                d,b,k=band(s,364,w,vol,lim,True); tr+=k; op=np.abs(d)>2; rr.append(b.mean()); dd.append(op.mean()); so=np.convolve(op,np.ones(28),'valid'); sm=np.convolve(d,np.ones(28),'valid'); red+=((so>1.4)|(np.abs(sm)>10)).sum(); tot+=len(so)
            print('  target %.0f%%, volatility %.0f%%: days with money in no_reason %.1f%%, days marked open %.1f%%, light "the account closes" red on %.0f%% of days'%(100*w,100*vol,100*np.mean(rr),100*np.mean(dd),100*red/tot))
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
