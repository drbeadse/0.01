"""SETTLEMENT, synthetic only. Lab. (a) valid days to a verdict with every condition (fixed-b t 5.0 AND plain t 3.75, 'same' first), independent and neighbour-correlated days.
(b) whole records of 364 days in the world of the attack (venue gap, USDT gap, the cap of _quote_alt), 'no difference' only when all six series (3 judges x 2 fees) are inside 2 bp."""
import time, sys
T0=time.time()
from al_base import *
@nb.njit
def looks(D,b=.3):
    R=np.zeros((len(D),2),np.int64)
    for r in range(len(D)):
        for L in range(84,365,28):
            z=D[r,:L]; mu=z.mean(); e=z-mu; K=max(1,int(b*L)); v=(e*e).mean(); sd2=v*L/(L-1)
            for k in range(1,K+1): v+=2*(1-k/(K+1))*np.dot(e[k:],e[:-k])/L
            se=math.sqrt(max(v,1e-12)/L)
            if abs(mu)+5*se<=2: R[r,0]=1;R[r,1]=L;break
            if mu/se<=-5 and mu/math.sqrt(sd2/L)<=-3.75: R[r,0]=2;R[r,1]=L;break
            if mu/se>=5: R[r,0]=3;R[r,1]=L;break
    return R
rng=np.random.default_rng(31)
for rho in (0.,.3):
    for s in (1.5,3.,5.,8.,12.):
        e=rng.standard_t(5,(1500,364))/math.sqrt(5/3)
        if rho:
            for i in range(1,364): e[:,i]=rho*e[:,i-1]+math.sqrt(1-rho*rho)*e[:,i]
        row=[]
        for d in (0.,-3.,-5.,-10.):
            R=looks(e*s+d); k=R[:,0]==(1 if d==0 else 2); c=np.sort(np.where(k,R[:,1],9999)); q=c[int(.8*len(c))-1]
            row.append('%s: 80%% by %s, in a year %.0f%%%s'%(('no difference' if d==0 else 'cheaper %g'%-d),q if q<9999 else 'never',100*k.mean(),'' if d else ', false cheaper %.2f%%'%(100*(R[:,0]==2).mean())))
        R=looks(e*s-2.); row.insert(1,'cheaper 2: 80%% by %s, in a year %.0f%%'%((lambda c:c if c<9999 else 'never')(np.sort(np.where(R[:,0]==2,R[:,1],9999))[int(.8*1500)-1]),100*(R[:,0]==2).mean()))
        print('corr %.1f scatter %4.1f | '%(rho,s)+' | '.join(row),flush=True)
print('%.0fs'%(time.time()-T0),flush=True)
def verdict6(D):
    for L in LOOKS:
        S=[nw(D[k][:L]) for k in D]; z=D[0,25][:L]; t,se=nw(z); mu=z.mean()
        if all(abs(D[k][:L].mean())+5*s[1]<=2 for k,s in zip(D,S)): return 'same',L
        pt=mu/(z.std(ddof=1)/math.sqrt(L))
        if t<=-5 and pt<=-3.75 and all(D[k][:L].mean()<0 for k in D): return 'cheaper',L
        if t>=5 and all(D[k][:L].mean()>0 for k in D): return 'dearer',L
    return 'open',364
DD=np.array([2.5,0.,7.5])
for nm,vol,sb,su in (('gap 1 bp, USDT 0',.55,1.,0.),('gap 2 bp, USDT 5 bp',.55,2.,5.),('gap 2 bp, USDT 10 bp',.55,2.,10.),('wild 90%, gap 3 bp, USDT 10 bp',.9,3.,10.)):
    out={2:[],3:[]}; S_=[]; cap=[]
    for r in range(6):
        m,rf,hs=world(364,vol,700+r,sb,20,su,30); C,X,cp,CO=run(m,rf,hs,364,W,PG,ST,DD,0.); cap.append(cp)
        for j in (2,3):
            D={(a,f):C[a,:,j]-C[a,:,1]+f*(X[a,:,j]-X[a,:,1]) for a in range(3) for f in (0,25)}; out[j].append(verdict6(D)); z=D[0,25]; S_.append((j,z.std(),np.corrcoef(z[1:],z[:-1])[0,1],z.mean(),D[1,25].mean(),D[2,25].mean()))
    for j in (2,3):
        q=np.array([s[1:] for s in S_ if s[0]==j]); o=out[j]
        print(nm,NM[j],'| day scatter %.2f, corr %.2f, mean main/kind/harsh %.2f/%.2f/%.2f'%tuple(q.mean(0)),'|',{k:sum(x[0]==k for x in o) for k in ('cheaper','same','dearer','open')},'days',np.median([x[1] for x in o]),'| order under the best price at the start %.0f%%'%(100*np.mean(cap)) if j==2 else '')
    print('   %.0fs'%(time.time()-T0),flush=True)
