import numpy as np
rng=np.random.default_rng(20261202); N=20000
def tstat(x): return x.mean(-1)/x.std(-1,ddof=1)*np.sqrt(x.shape[-1])
for dist in ('normal','t4'):
    X=rng.standard_normal((N,730)) if dist=='normal' else rng.standard_t(4,(N,730))
    # A: seeded. window = last 365 days, looks at live day 14,21..365 (index 365+L)
    mA=np.full(N,-9.)
    for L in range(14,366,7): mA=np.maximum(mA,tstat(X[:,L:365+L]))
    # A2: seeded + live part t >= -1
    mA2=np.full(N,-9.)
    for L in range(14,366,7):
        t=tstat(X[:,L:365+L]); tl=tstat(X[:,365:365+L]); mA2=np.maximum(mA2,np.where(tl>=-1,t,-9.))
    # B: unseeded, growing window from 56 to 365 live days (data = X[:,365:])
    mB=np.full(N,-9.)
    for L in range(56,366,7): mB=np.maximum(mB,tstat(X[:,365:365+L]))
    for c in (2.0,2.2,2.4,2.5,2.6,2.8,3.0):
        print(dist,c,'seeded',round((mA>=c).mean()*100,1),'seeded+live',round((mA2>=c).mean()*100,1),'unseeded',round((mB>=c).mean()*100,1))
# power: true edge with t-per-year = 2.5 and 3.5 (sharpe of excess), seeded: history also carries the edge
for edge in (2.0,3.0):
    mu=edge/np.sqrt(365); X=rng.standard_normal((N,730))+mu
    for c,name in ((2.4,'A'),(2.5,'A'),(2.8,'B')):
        if name=='A':
            first=np.full(N,np.inf)
            for L in range(14,366,7):
                t=tstat(X[:,L:365+L]); tl=tstat(X[:,365:365+L]); hit=(t>=c)&(tl>=-1); first=np.where(hit&np.isinf(first),L,first)
        else:
            first=np.full(N,np.inf)
            for L in range(56,366,7):
                hit=tstat(X[:,365:365+L])>=c; first=np.where(hit&np.isinf(first),L,first)
        ok=~np.isinf(first); print('edge t/yr',edge,name,c,'found within a year %',round(ok.mean()*100,1),'median day',np.median(first[ok]) if ok.any() else None,'by day 14 %',round((first<=14).mean()*100,1))
