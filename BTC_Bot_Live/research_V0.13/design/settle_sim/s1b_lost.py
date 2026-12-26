"""SETTLEMENT, synthetic only. A bot whose core is held by a gate about 6 times a year for about 2 days, otherwise perfect. Paper core carries its own share and looks at every look of the real core.
no_reason by rule 5 as first written (a gap over 2%) against rule 5 as settled (also 'both inside the band of the same target' and 'the next look of the real core is not due yet' = inside the band)."""
import numpy as np, numba as nb, math, time
t0=time.time()
@nb.njit
def go(seed,days,w,vol):
    np.random.seed(seed); P=1.; E=1.; C=w; S=w; lk=int(np.random.random()*12); a=np.zeros(days); b=np.zeros(days); gate=0; sg=vol/math.sqrt(365.*288.); B=w; hold=0.
    for d in range(days):
        E0=E; B=S*E/P
        for i in range(288):
            if gate>0: gate-=1
            elif np.random.random()<6/365./288.: gate=int(np.random.exponential(2.)*288)+1
            look=i%12==lk
            if look:
                if abs(B*P/E-w)>=.02: B=w*E/P
                if abs(C*P/E-w)>=.02:
                    if gate==0: C=w*E/P; hold=0.
                    else: hold=1.
            gp=B-C; dP=P*sg*np.random.standard_normal()/math.sqrt(np.random.chisquare(5.)/5.)*math.sqrt(.6)
            if hold==0. and abs(gp)*P/E>=.02*1.0001:
                a[d]+=gp*dP/E0*1e4
                if not (abs(B*P/E-w)<.02 and abs(C*P/E-w)<.02) and look: b[d]+=gp*dP/E0*1e4
            E+=C*dP; P+=dP
        S=B*P/E
    return a,b
for vol in (.5,.8):
    for w in (.5,.75):
        r=np.zeros((2,2))
        for s in range(150):
            for k,d in enumerate(go(s,364,w,vol)):
                o=np.abs(d)>2; so=np.convolve(o,np.ones(28),'valid'); sm=np.convolve(d,np.ones(28),'valid'); r[k]+=o.mean()/150,((so>1.4)|(np.abs(sm)>10)).mean()/150
        print('target %.0f%%, volatility %.0f%% | rule 5 as first written: days open %.2f%%, light red %.1f%% | as settled: days open %.2f%%, light red %.1f%%'%(100*w,100*vol,*(100*r.ravel())),flush=True)
print('%.0fs'%(time.time()-t0))
