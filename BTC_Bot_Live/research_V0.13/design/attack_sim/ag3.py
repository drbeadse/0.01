from ag import *
import json
t0=time.time(); D=2548; Z=np.zeros(D,np.int64)
WD=dict(H1=(.55,.45,.6,.95,0.,5.,-3.94,9.3),H2=(.7,.45,.3,.95,0.,5.,-2.83,5.8)); M=int(sys.argv[1]) if len(sys.argv)>1 else 150
R={}
def rec(k,v): R.setdefault(k,[]).append(v)
for w,a in WD.items():
    base,turn=a[6],a[7]
    for i in range(M):
        P=price(9000+i,D,a[0],a[1],a[2],a[3],a[4],a[5],0,0,0.); r=ladder(P,D,20,0,1.,Z,.0025); x,f=xof(r),r[3]
        for line in (1.,1.25):
            G={}
            for N in (20,7,4):
                g=ladder(P,D,N,1,line,Z,.0025); G[N]=(xof(g),g[3])
            for E in (('none',0.) if line==1. else ('none',0.,2.,5.,10.,20.)):
                adj=0. if E=='none' else (E-base)/100/turn; st,_=state(x+f*adj); ar=np.flatnonzero(st>0)
                for N in (20,7,4):
                    if not len(ar): rec((w,E,N),(np.nan,np.nan,np.nan,0,np.nan)); continue
                    u=ladder(P,D,N,2,line,st,.0025); m=(xof(u)+u[3]*adj)-(G[N][0]+G[N][1]*adj); up,dn,fr=u1(m,ar[0]+1); rec((w,E,N),(up,dn,fr,(np.abs(m[ar[0]:])>=2e-5).mean()*365,m[ar[0]:].std()*1911))
    print(w,'%.0fs'%(time.time()-t0),flush=True)
y=lambda a,mo:np.mean(np.nan_to_num(a,nan=1e9)<=mo)*100
for k,v in R.items():
    v=np.array(v,float); print(k,'n',len(v),'| ahead within 12/24/48 mo of ready %.1f/%.1f/%.1f%% ever %.1f%% | behind ever %.1f%% | first reading median %.0f mo after ready, never %.0f%% | days that differ a year %.0f, scatter %.1f'%(y(v[:,0],12),y(v[:,0],24),y(v[:,0],48),y(v[:,0],1e6),y(v[:,1],1e6),np.nanmedian(v[:,2]),100*np.isnan(v[:,2]).mean(),np.nanmean(v[:,3]),np.nanmedian(v[:,4])))
print('%.0fs'%(time.time()-t0))
