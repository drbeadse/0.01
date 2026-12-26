"""SETTLEMENT, synthetic only. Updating gate with the settled rule: a shut gate opens only when the record is ready again (>= 30 days that matter) AND m >= -1. U1 on an own pair of 20-lot ladders (line gate and updating gate). World sizes as in attack_sim/ag2.py, ag3.py."""
import sys, time; T0=time.time()
from ag_base import *
def state2(x,W=13,MB=6,NEED=30,H=-.01):
    n=len(x)//28; S=x[:n*28].reshape(n,28).sum(1); M=(np.abs(x[:n*28])>=2e-5).reshape(n,28).sum(1); st=np.zeros(len(x),np.int64); s=0; G=np.zeros(n,int); A=365/28; why=np.zeros(n,int)
    for b in range(n):
        w=min(b+1,W)
        if w>=MB:
            z=S[b+1-w:b+1]; m=z.mean(); se=z.std(ddof=1)/math.sqrt(w); k=M[b+1-w:b+1].sum()
            if s==2:
                if k>=NEED and m*A>=H: s=1
                elif k<NEED: why[b]=1
            elif k<NEED: s=0
            else: s=2 if (m+Q95[w]*se)*A<H else 1
        G[b]=s; st[(b+1)*28:(b+2)*28]=s
    return st,G,why
D=2548; Z=np.zeros(D,np.int64); WD=dict(H1=(.55,.45,.6,.95,0.,5.),H2=(.7,.45,.3,.95,0.,5.)); M1=int(sys.argv[1]); M2=int(sys.argv[2]); BT={}
y=lambda a,mo:np.mean(np.nan_to_num(np.array(a,float),nan=1e9)<=mo)*100
for w,a in WD.items():
    X=[];F=[]
    for i in range(M1):
        P=price(5000+i,D,*a,0,0,0.); r=ladder(P,D,20,0,1.,Z,.0025); X.append(xof(r)); F.append(r[3])
    X=np.array(X);F=np.array(F); base=X.mean()*36500; turn=F.mean()*365; BT[w]=(base,turn); print('world',w,'scatter of x %.2f, days with a trade %.0f, turnover %.1f, x without skill %.2f'%(np.median(X.std(1))*1911,(abs(X)>=2e-5).mean()*365,turn,base),'%.0fs'%(time.time()-T0),flush=True)
    for E in (0.,-2.,-5.,-10.,-20.):
        adj=(E-base)/100/turn; cl=rdy=shut=opn=0; sp=[]; thin=0; tot=0
        for x,f in zip(X,F):
            st,G,why=state2(x+f*adj); rdy+=(G>0).sum(); shut+=(G==2).sum(); thin+=why.sum()
            for k in np.flatnonzero((G[:-1]!=2)&(G[1:]==2))+1:
                cl+=1; z=np.flatnonzero(G[k:]!=2); sp.append(z[0]*28/30.4 if len(z) else np.nan); opn+=len(z)>0
        s=np.nan_to_num(np.array(sp,float),nan=1e9); q=lambda p:(lambda v:'%.0f'%v if v<1e8 else 'not in the run')(np.quantile(s,p,method='higher')) if len(s) else '-'
        print('  truth %5.0f | shuts per year in the ready or shut state %.3f, share of that time shut %.0f%% | of %d closures: opened again within 12 months %.0f%%, within 24 %.0f%%, ever in the run %.0f%% | months shut: middle %s, 9 in 10 under %s | of the shut dates with a thin record %.0f%%'%(E,cl/max(rdy,1)*13,100*shut/max(rdy,1),cl,100*(s<=12).mean() if cl else 0,100*(s<=24).mean() if cl else 0,100*opn/max(cl,1),q(.5),q(.9),100*thin/max(shut,1)),flush=True)
    for E in (-5.,-10.,-20.):
        a1=(E-base)/100/turn; a0=(0-base)/100/turn; t=[]
        for x,f in zip(X,F): G=state2(x+f*np.where(np.arange(D)<728,a0,a1))[1][26:]; k=np.flatnonzero(G==2); t.append(k[0]+1 if len(k) else 999)
        t=np.array(t); print('  harm %d from year 3: shut within 12 months %.0f%%, 24 months %.0f%%'%(E,100*(t<=13).mean(),100*(t<=26).mean()),flush=True)
print('U1 on the pair of 20-lot ladders, %d paths a cell'%M2)
for w,a in WD.items():
    base,turn=BT[w]; R={}
    for i in range(M2):
        P=price(9000+i,D,*a,0,0,0.); r=ladder(P,D,20,0,1.,Z,.0025); x,f=xof(r),r[3]
        for line in (1.,1.25):
            g=ladder(P,D,20,1,line,Z,.0025); gx,gf=xof(g),g[3]
            for E in (('none',0.) if line==1. else ('none',0.,2.,5.,10.,20.)):
                adj=0. if E=='none' else (E-base)/100/turn; st=state2(x+f*adj)[0]; ar=np.flatnonzero(st>0)
                if not len(ar): R.setdefault((line,E),[]).append((np.nan,)*3+(0,np.nan)); continue
                u=ladder(P,D,20,2,line,st,.0025); ux=xof(u)+u[3]*adj; m=ux-(gx+gf*adj); up,dn,fr=u1(m,ar[0]+1); mb=ux-(x+f*adj)
                R.setdefault((line,E),[]).append((up,dn,fr,(np.abs(m[ar[0]:])>=2e-5).mean()*365,(np.abs(mb[ar[0]:])>=2e-5).mean()*365))
    for k,v in R.items():
        v=np.array(v,float); print(' ',w,'line at %.2f of the first price, truth %s | ahead within 12/24/48 months of ready %.1f/%.1f/%.1f%% | behind ever %.1f%% | first reading: middle %.0f months after ready, never %.0f%% | days a year that differ: from the line ladder %.0f, from always buying %.0f'%(*k,y(v[:,0],12),y(v[:,0],24),y(v[:,0],48),y(v[:,1],1e6),np.nanmedian(v[:,2]),100*np.isnan(v[:,2]).mean(),np.nanmean(v[:,3]),np.nanmean(v[:,4])),flush=True)
    print('  %.0fs'%(time.time()-T0),flush=True)
