"""ATTACK lab, part 2. SYNTHETIC ONLY. (a) months to a verdict by scatter, own fixed-b code, independent and neighbour-correlated days; (b) the average drift path against a fat-tailed drift of the same mean; (c) first-hour order count of r5"""
from al import *
t0=time.time()
@nb.njit
def looks(D,b=.3):
    """D reps x 364. returns per rep: first day of cheaper / same / dearer (0 = none) under 'same is read first'"""
    R=np.zeros((len(D),2),np.int64)
    for r in range(len(D)):
        for L in range(84,365,28):
            z=D[r,:L]; mu=z.mean(); e=z-mu; K=int(b*L); v=(e*e).mean(); sd2=v*L/(L-1)
            for k in range(1,K+1):
                s=0.
                for i in range(k,L): s+=e[i]*e[i-k]
                v+=2*(1-k/(K+1))*s/L
            se=math.sqrt(max(v,1e-12)/L); 
            if abs(mu)+5*se<=2: R[r,0]=1;R[r,1]=L;break
            if mu/se<=-5 and mu/math.sqrt(sd2/L)<=-3.75: R[r,0]=2;R[r,1]=L;break
            if mu/se>=5: R[r,0]=3;R[r,1]=L;break
    return R
rng=np.random.default_rng(7)
for rho in (0.,.3):
    for s in (2.5,5.,8.,12.):
        e=rng.standard_t(5,(1500,364))/math.sqrt(5/3)
        if rho:
            for i in range(1,364): e[:,i]=rho*e[:,i-1]+math.sqrt(1-rho*rho)*e[:,i]
        row=[]
        for d in (0.,-2.,-5.,-10.):
            R=looks(e*s+d); k=R[:,0]==(1 if d==0 else 2); c=np.sort(np.where(k,R[:,1],9999)); q=c[int(.8*len(c))-1]
            row.append('%s: 80%% by %s, in a year %.0f%%%s'%(('same' if d==0 else 'cheaper %g'%d),q if q<9999 else 'never',100*k.mean(),'' if d else ', false cheaper %.2f%%'%(100*(R[:,0]==2).mean())))
        print('corr %.1f scatter %4.1f |'%(rho,s),' | '.join(row),flush=True)
print('%.0fs'%(time.time()-t0))
@nb.njit
def dcost(m,rf,hs,nd,mode,seed):
    np.random.seed(seed); c=np.zeros(4); x=np.zeros(4); n=0; W_=(0,60,960,960); ST_=(60,60,60,20)
    for t in range(20,nd*S,240):
        for sd in (1.,-1.):
            if mode==0: dr=0.
            elif mode==1: dr=27.25
            elif mode==2: dr=100*np.random.randn()
            elif mode==3: dr=27.25+100*np.random.randn()
            else: dr=272.5 if np.random.random()<.1 else 0.
            for j in range(4):
                y,z,_=order(m,rf,hs,t,sd,W_[j],0,ST_[j],2.5,dr); c[j]+=y; x[j]+=z
            n+=1
    return c/n,x/n
A=[]
for r in range(6):
    m,rf,hs=world(364,.55,900+r,1.,20,0.,30); A.append([dcost(m,rf,hs,364,k,r) for k in range(5)])
A=np.array(A).mean(0); c=A[:,0]; x=A[:,1]
print('extra cost of the drift, bp (now, wait 15 min, today, r5): average path',np.round(c[1]-c[0],2),'| same mean, scatter of events 155 bp',np.round(c[3]-c[2],2),'| one event in ten moves 272 bp, others 0',np.round(c[4]-c[0],2))
print('share closed by crossing: none',np.round(x[0],3),'average path',np.round(x[1],3),'one in ten',np.round(x[4],3),'%.0fs'%(time.time()-t0))
