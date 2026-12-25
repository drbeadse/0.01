"""SETTLEMENT, synthetic only. Lost-money account.
A. bar A and bar B exactly as settled: sum of the price list over 182 days / 182 (bar A) or / max(trades,7) (bar B) > 3 bp, at least 2 episodes, light green (fixed limits: at most 1 open day of 28 -> 1.4, |sum| of 28 days <= 10 bp), no comparison with a realised amount.
B. a perfect bot: real core looks every hour (own phase) with a 2% band and fills by a resting order after a few minutes; paper core (i) only at 00:05, (ii) once an hour at its own minute, (iii) at every look of the real core."""
import numpy as np, numba as nb, math, time
t0=time.time(); rng=np.random.default_rng(21); W=4000; n=730; g=list(range(28,n+1,28)); y1=np.array(g)<=365
H=np.array([0,60,240,720,1440.]); D=np.array([0,0,27.25,65.74,90.48]); price=lambda m:float(np.interp(min(m,1440),H,D))
def win(x,w=182): c=np.cumsum(np.pad(x,((0,0),(1,0))),1); return np.stack([c[:,k]-c[:,max(0,k-w)] for k in g],1)
def light(sd):                      # what is not explained: sd bp a day; one hole of 20 bp a year with probability .5 a year
    u=rng.normal(0,sd,(W,n)); u[rng.random((W,n))<.5/365]+=20.; return (win((np.abs(u)>2).astype(float),28)<=1.4)&(np.abs(win(u,28))<=10)
def rep(nm,bar,G): h=bar&G; f=np.where(h.any(1),h.argmax(1),-1); print('  %-34s year 1 %5.1f%%, 2 years %5.1f%%, median month of the first %s | without the light %5.1f%% / %5.1f%%'%(nm,100*h[:,y1].any(1).mean(),100*h.any(1).mean(),'%.0f'%(np.median(f[f>=0]+1)*28/30.4) if (f>=0).any() else '-',100*bar[:,y1].any(1).mean(),100*bar.any(1).mean()))
print('A. bar A')
for k,lag in ((0,1440),(1,1440),(3,1440),(6,1440),(12,1440),(18,1440),(26,1440),(12,240),(52,240)):
    m=rng.random((W,n))<k/365; ep=m&~np.pad(m,((0,0),(1,0)))[:,:-1]; rep('%d days a year late by %g h'%(k,lag/60),(win(m*price(lag))/182>3)&(win(ep.astype(float))>=2),light(.2))
print('   bar B')
for p,lag in ((.05,1440),(.1,1440),(.2,1440),(.2,240)):
    dec=rng.random((W,n))<14/365; bad=dec&(rng.random((W,n))<p); rep('%.0f%% of the trades late by %g h'%(100*p,lag/60),(win(bad*price(lag))/np.maximum(win(dec.astype(float)),7)>3)&(win(bad.astype(float))>=2),light(.2))
@nb.njit
def band(seed,days,w,vol,mode):
    """5-minute steps. returns money in no_reason (bp of the account) per day, share of 5-minute steps with a gap over 2% that is not an open order, trades"""
    np.random.seed(seed); P=1.; E=1.; C=w; day=np.zeros(days); lk=int(np.random.random()*12); pend=0.; tf=-1; ntr=0; bad=0
    sg=vol/math.sqrt(365.*288.)
    for d in range(days):
        E0=E; sB=(C+pend)*P/E; B=sB*E/P                              # 00:05: the paper core takes over the share of the real one (its open order counted)
        for i in range(288):
            look=(i%12==lk)
            if tf>=0 and i>=tf%288 and tf<=d*288+i: C+=pend; E-=0.; pend=0.; tf=-1
            sw=C*P/E
            if look and pend==0. and abs(sw-w)>=.02: pend=w*E/P-C; tf=d*288+i+1+int(np.random.exponential(3.)); ntr+=1
            pl=(mode==0 and i==1) or (mode==1 and i%12==1) or (mode==2 and look)
            if pl and abs(B*P/E-w)>=.02: B=w*E/P
            dP=P*sg*np.random.standard_normal()/math.sqrt(np.random.chisquare(5.)/5.)*math.sqrt(.6); gp=B-C-pend            # the open order's rest belongs to waiting
            if abs(gp)*P/E>=.02*.999: day[d]+=gp*dP/E0*1e4; bad+=1
            E+=C*dP; P+=dP
    return day,bad/(days*288),ntr
print('B. perfect bot, a year, 200 records a cell')
for vol in (.5,.8):
    for w in (.25,.5,.75):
        s=[]
        for mode in (0,1,2):
            red=tot=0; op=[]; sh=[]
            for r in range(200):
                d,b,k=band(r,364,w,vol,mode); o=np.abs(d)>2; op.append(o.mean()); sh.append(b); so=np.convolve(o,np.ones(28),'valid'); sm=np.convolve(d,np.ones(28),'valid'); red+=((so>1.4)|(np.abs(sm)>10)).sum(); tot+=len(so)
            s.append('%s: days open %.2f%%, light red %.1f%%'%(('00:05 only','hourly, own minute','at every real look')[mode],100*np.mean(op),100*red/tot))
        print('  target %.0f%%, volatility %.0f%% | '%(100*w,100*vol)+' | '.join(s),flush=True)
print('%.0fs'%(time.time()-t0))
