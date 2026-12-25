from ag import *
t0=time.time(); D=2548; Z=np.zeros(D,np.int64)
@nb.njit
def price2(seed,days,sig,mu,sdr,hl):
    """trending world: the daily drift is an AR(1) with sd sdr (per day, log) and half-life hl days"""
    np.random.seed(seed); P=np.empty(days*SPD+1); P[0]=1.; w=0.; g=0.; a=.5**(1./hl); sd=sig/math.sqrt(365.*SPD)
    for d in range(days):
        g=a*g+math.sqrt(1-a*a)*sdr*np.random.randn()
        for i in range(SPD): w+=(mu/365.+g)/SPD-sd*sd/2+sd*np.random.randn(); P[d*SPD+i+1]=math.exp(w)
    return P
def twin(r):
    V,B,p,F,L,sk=r; e=(B*p/V); R=np.r_[0,p[1:]/p[:-1]-1]; rl=np.r_[0,V[1:]/V[:-1]-1]; c=e.mean()
    return (rl-c*R).mean()*36500
def row(nm,mk,n=60):
    X=[];T=[];S=[];sh=[]
    for i in range(n):
        r=ladder(mk(i),D,20,0,1.,Z,.0025); x=xof(r); X.append(x.mean()*36500); T.append(twin(r)); st,G=state(x+r[3]*adj); S.append((G==2).sum()); sh.append((G>0).sum())
    print('%-62s x %.1f points a year | harvest less a constant BTC share of the same mean %.1f (se %.1f) | gate shut on %.0f%% of ready dates'%(nm,np.mean(X),np.mean(T),np.std(T)/math.sqrt(n),100*np.sum(S)/max(np.sum(sh),1)),flush=True); return np.mean(X)
adj=0.; b=row('no effect (random walk)',lambda i:price2(i,D,.6,.3,0.,10.)); 
F0=np.mean([ladder(price2(i,D,.6,.3,0.,10.),D,20,0,1.,Z,.0025)[3].mean()*365 for i in range(20)]); adj=(0-b)/100/F0      # costs set so that x is exactly 0 without an effect
print('costs taken out so that x = 0 without an effect; turnover %.1f'%F0)
row('no effect, costs taken out',lambda i:price2(i,D,.6,.3,0.,10.))
row('trends of about 2 weeks, drift sd 0.5% a day',lambda i:price2(i,D,.6,.3,.005,10.))
row('trends of about 2 weeks, drift sd 1% a day',lambda i:price2(i,D,.6,.3,.010,10.))
row('trends of about 2 months, drift sd 0.7% a day',lambda i:price2(i,D,.6,.3,.007,40.))
row('swings back, sd 10%, half-life 15 days',lambda i:price(i,D,.55,.0,.3,.95,.10,15.,0,0,0.))
# long fall: 1 year of -x% then flat
for fall in (.5,.7):
    A=[]
    for i in range(60):
        P=price(700+i,1100,.6,.45,.1,.95,0.,5.,364,364,fall); r=ladder(P,1100,20,0,1.,Z[:1100],.0025); x=xof(r); st,G=state(x+r[3]*adj); g=ladder(P,1100,20,1,1.,Z[:1100],.0025); u=ladder(P,1100,20,2,1.,st,.0025); dv=lambda z:(z[0][727]/z[0][363]-1)*100
        A.append((P[728*SPD]/P[364*SPD]*100-100,dv(r),dv(g),dv(u),x[364:728].sum()*100))
    print('fall drift',fall,'BTC %.0f always %.0f today %.0f new %.0f | sum of x in the fall %.1f'%tuple(np.median(np.array(A),0)),flush=True)
print('%.0fs'%(time.time()-t0))
