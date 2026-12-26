"""ATTACK on design_lab.md. SYNTHETIC ONLY. Own world: 15 s steps, a common price, CEX.IO's gap to it (fast), the USDT/USD gap of Binance (slow, days), half-spread 0.01 or 4 bp.
inside_peg WITH the cap of livebot._quote_alt (never above the mean of Binance and Bitstamp less 1 bp), which the designer's simulation leaves out."""
import numpy as np, numba as nb, math, time, json
S=5760; H4=960; TK=.001
@nb.njit
def world(nd,vol,seed,sb,hb,su,hu):
    np.random.seed(seed); n=nd*S+H4+5; m=np.empty(n); rf=np.empty(n); hs=np.empty(n); p=0.; b=0.; x=0.; u=su*np.random.randn(); w=0
    ab=.5**(1/hb); au=.5**(1/(hu*S)); s0=vol/math.sqrt(365.*S)*1e4
    for i in range(n):
        if i%S==0: x=.9*x+math.sqrt(1-.81)*.5*np.random.randn()
        p+=s0*math.exp(x-.25)*np.random.randn()/math.sqrt(np.random.chisquare(5.)/5.)*math.sqrt(.6); b=ab*b+math.sqrt(1-ab*ab)*sb*np.random.randn(); u=au*u+math.sqrt(1-au*au)*su*np.random.randn()
        if w: 
            if np.random.random()<1/480.: w=0
        elif np.random.random()<.2987/480.: w=1
        m[i]=p+b; rf[i]=p+u*.5; hs[i]=4. if w else .01
    return m,rf,hs
@nb.njit
def order(m,rf,hs,t0,sd,wait,peg,step,d,dr):
    """cost bp vs mid at t0; crossed?; share of time the cap bound at the start. dr: total drift in 4 h in the trade's direction (straight line)"""
    m0=m[t0]
    if wait==0: return sd*(m[t0+1]-m0)+hs[t0+1],1,0
    def_=0; pl=-1; lim=0.; nrep=-1; cap0=0
    for i in range(t0,t0+wait+1):
        g=sd*dr*(i-t0)/H4; mi=m[i]+g; best=mi-sd*hs[i]
        if pl>=0:
            if sd*(mi-lim)<=-d: return sd*(lim-m0),0,cap0
            ev=step if nrep<6 else 4*step
            if not (i-pl>=ev and sd*(lim-best)<0): continue
        q=best+sd*TK if hs[i]>1. else best
        if peg and hs[i]>1.:
            room=max(2*hs[i]-2*TK,0.); q=best+sd*(TK+(i-t0)/H4*room*.5); c=rf[i]+g-sd*1.
            if sd*(q-c)>0: q=c; cap0+=(i==t0)
        lim=q; pl=i; nrep+=1
    e=t0+wait+1; return sd*(m[e]-m0)+dr*(wait+1)/H4+hs[e],1,cap0
@nb.njit
def run(m,rf,hs,nd,W,PG,ST,DD,dr):
    P=len(W); C=np.empty((len(DD),nd,P)); X=np.empty((len(DD),nd,P)); cp=0.; CO=np.empty((nd*48,P))
    for a in range(len(DD)):
        for day in range(nd):
            for j in range(P):
                c=0.;x=0.
                for h in range(24):
                    for s in (1.,-1.):
                        y,z,k=order(m,rf,hs,day*S+h*240+20,s,W[j],PG[j],ST[j],DD[a],dr); c+=y; x+=z
                        if a==0 and PG[j]: cp+=k
                        if a==0: CO[day*48+h*2+(s<0),j]=y
                C[a,day,j]=c/48; X[a,day,j]=x/48
    return C,X,cp/(nd*48),CO
NM=['now','today','inside_peg','r5']; W=np.array([0,960,960,960]); PG=np.array([0,0,1,0]); ST=np.array([60,60,60,20])
def nw(z,b=.3):
    n=len(z); mu=z.mean(); e=z-mu; L=max(1,int(b*n)); v=(e*e).mean()
    for k in range(1,L+1): v+=2*(1-k/(L+1))*(e[k:]*e[:-k]).sum()/n
    return mu/math.sqrt(max(v,1e-12)/n),math.sqrt(max(v,1e-12)/n)
LOOKS=range(84,365,28)
def verdict(D,crit=5.):
    """D: dict (judge,fee) -> daily series of 364 days; the design's rule. main = judge 0, fee 25. returns outcome, days"""
    for L in LOOKS:
        z=D[0,25][:L]; t,se=nw(z); mu=z.mean()
        if abs(mu)+crit*se<=2: return 'same',L
        pt=mu/(z.std(ddof=1)/math.sqrt(L))
        if t<=-crit and pt<=-3.75 and all(D[k][:L].mean()<0 for k in D): return 'cheaper',L
        if t>=crit: return 'dearer',L
    return 'open',364
if __name__=='__main__':
    t0=time.time(); DD=np.array([2.5,0.,7.5]); ND=364
    for nm,vol,sb,hb,su,hu in (('gap 1 bp, USDT gap 0',.55,1.,20,0.,30),('gap 2 bp, USDT gap 5 bp, slow',.55,2.,20,5.,30),('gap 2 bp, USDT gap 10 bp, slow',.55,2.,20,10.,30)):
        out={2:[],3:[]}; S_=[]; cap=[]; mean=[]; ac=[]
        for r in range(12):
            m,rf,hs=world(ND,vol,100+r,sb,hb,su,hu); C,X,cp,CO=run(m,rf,hs,ND,W,PG,ST,DD,0.); cap.append(cp)
            for j in (2,3):
                D={(a,f):C[a,:,j]-C[a,:,1]+f*(X[a,:,j]-X[a,:,1]) for a in range(3) for f in (0,25)}
                out[j].append(verdict(D)); z=D[0,25]; S_.append((j,z.std(),np.corrcoef(z[1:],z[:-1])[0,1],z.mean(),D[1,25].mean(),D[2,25].mean()))
        for j in (2,3):
            q=np.array([s[1:] for s in S_ if s[0]==j]); o=out[j]
            print(nm,NM[j],'| scatter of a day %.2f, day to day corr %.2f, mean diff main %.2f kind %.2f harsh %.2f'%tuple(q.mean(0)),'| outcomes',{k:sum(x[0]==k for x in o) for k in ('cheaper','same','dearer','open')},'median days',np.median([x[1] for x in o]),'| cap below the best price at the start %.0f%% of orders'%(100*np.mean(cap)) if j==2 else '')
        print('   %.0fs'%(time.time()-t0),flush=True)
