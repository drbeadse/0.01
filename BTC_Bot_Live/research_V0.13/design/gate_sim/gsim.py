"""Synthetic only (no price store, no quotes). Paper ladders of the harvest rule on made-up 5-minute prices.
ref (= always buys), gated (price line), upd (the updating gate of design_gate.md). One process, one thread.
World: daily log-vol AR(1) (half-life 30 d, spread sv), annual vol sig, daily vol shock t-like through a second fast factor; drift mu a year.
skill s: every fill (buy and sell, all ladders alike) is s better in price (fraction); s<0 = harm in the fills."""
import numpy as np, numba as nb, math, sys, time, json
from scipy.stats import t as T
TQ=np.array([0.,0.]+[T.ppf(.95,b-1) for b in range(2,80)])
SPD=96
@nb.njit(cache=True)
def path(seed,days,sig,sv,mu,line,s,s_off,tk,fall_d,fall,W_BL,MIN_BL,NEED,HARM,RE,GRID0,TQ,centre):
    np.random.seed(seed)
    N=20; K=3   # 0 ref,1 gated,2 upd
    cash=np.ones(K); q=np.zeros((K,N)); ent=np.zeros((K,N)); tp=np.zeros((K,N)); n=np.zeros(K,nb.int64); anc=np.ones(K)
    p=1.; h=0.; g=0.; a=.5**(1/30.); lr=np.zeros(30); pc=1.
    # warm vol window
    for i in range(30): lr[i]=sig/19.1*np.random.randn()
    st=0; stt=np.zeros(days,nb.int8)  # upd state: 0 unarmed(line),1 open,2 closed
    V=np.zeros((days,K)); B=np.zeros((days,K)); P=np.zeros(days); clo=np.zeros(days,nb.int8); nl=np.zeros(days,nb.int8); nf=np.zeros((days,K))
    for d in range(days):
        vol=lr.std(); 
        h=a*h+math.sqrt(1-a*a)*np.random.randn(); g=.7*g+math.sqrt(1-.49)*np.random.randn()
        sd=sig*math.exp(sv*(.8*h+.6*g)-sv*sv/2)/math.sqrt(365.*SPD)
        m=mu/(365.*SPD)-sd*sd/2
        if fall_d>0 and GRID0<=d<GRID0+fall_d: m+=math.log(1-fall)/(fall_d*SPD)
        ss=s if (s_off<=0 or d<s_off) else 0.
        c=False
        for i in range(SPD):
            p*=math.exp(m+sd*np.random.randn())
            shut=p<line
            if shut: c=True
            for k in range(K):
                j=0
                while j<n[k]:
                    if p>tp[k,j]*1.0005:
                        x=tp[k,j]*(1+ss); cash[k]+=q[k,j]*x; nf[d,k]+=1
                        for z in range(j,n[k]-1): q[k,z]=q[k,z+1]; ent[k,z]=ent[k,z+1]; tp[k,z]=tp[k,z+1]
                        n[k]-=1
                    else: j+=1
                if n[k]==0: anc[k]=max(anc[k],p)
                if n[k]>=N or cash[k]<=1e-9: 
                    continue
                ok=True
                if k==1: ok=not shut
                if k==2: ok=(st==1) or (st==0 and not shut)
                if not ok: continue
                r=anc[k] if n[k]==0 else ent[k,n[k]-1]
                v0=max(vol,.01); lv=r*(1-min(.6,v0)); px=0.; fee=0.
                if lv>=p: 
                    if lv*(1-.0005)>p and lv*(1-.004)<p: px=lv
                    else: px=p; fee=tk
                    if px==lv and p>=lv*(1-.0005): px=0.
                if px>0:
                    w=cash[k]
                    for z in range(n[k]): w+=q[k,z]*p
                    amt=min(cash[k],w/N); e=px*(1-ss)*(1+fee)
                    q[k,n[k]]=amt/e; ent[k,n[k]]=px; tp[k,n[k]]=lv*(1+max(2*vol,.003)); cash[k]-=amt; n[k]+=1; nf[d,k]+=1
        for z in range(29): lr[z]=lr[z+1]
        lr[29]=math.log(p/pc); pc=p
        P[d]=p; clo[d]=c; nl[d]=n[0]
        for k in range(K):
            b=0.
            for z in range(n[k]): b+=q[k,z]
            B[d,k]=b; V[d,k]=cash[k]+b*p
        stt[d]=st
        if d>=27 and (d+1)%28==0:
            nb_=(d+1)//28; w=min(nb_,W_BL)
            if w>=MIN_BL:
                cnt=0; tot=0.; sq=0.
                for b in range(nb_-w,nb_):
                    u=0.
                    for y in range(max(1,b*28),b*28+28):
                        x=V[y,0]/V[y-1,0]-1-B[y-1,0]*(P[y]-P[y-1])/V[y-1,0]-centre/365.
                        if abs(x)>=2e-5: cnt+=1
                        u+=x
                    tot+=u; sq+=u*u
                me=tot/w; se=math.sqrt(max(sq/w-me*me,1e-14)*w/(w-1)/w)
                A=365/28.
                if st==2:                                   # shut: only the middle of the window opens it; a thin record does not
                    if me*A>=RE: st=1 if cnt>=NEED else 0
                elif cnt<NEED: st=0
                else: st=2 if (me+TQ[w]*se)*A<HARM else 1
            else: st=0
    return V,B,P,clo,nl,stt,nf
def xs(V,B,P,k): return V[1:,k]/V[:-1,k]-1-B[:-1,k]*(P[1:]-P[:-1])/V[:-1,k]
def ev(x,r=.1):
    n=np.arange(1,len(x)+1); m=np.cumsum(x)/n; v=np.maximum((np.cumsum(x*x)-n*m*m)/np.maximum(n-1,1),1e-10); t2=r*r*v; a=v+n*t2
    return np.sqrt(v/a)*np.exp(np.minimum(700,n*n*t2*m*m/(2*v*a))),m
def run(M=400,days=1825,sig=.6,sv=.5,mu=0.,line=1.,s=0.,s_off=0,tk=.0025,fall_d=0,fall=0.,W=13,MINB=6,NEED=30,HARM=-.01,RE=-.01,G0=364,seed=1,centre=0.):
    R=dict(te=[],mean=[],fc=[],nchg=[],shutshare=[],armday=[],eq=[],pass05=[],pass025=[],raw=[],matter=[],first=[],spells=[],firstclose=[],dates_open=[],closes=[],harmrev=[],dv=[],tu=[],reop=[])
    for i in range(M):
        V,B,P,clo,nl,st,nf=path(seed*100003+i,days,sig,sv,mu,line,s,s_off,tk,fall_d,fall,W,MINB,NEED,HARM,RE,G0,TQ,centre)
        x=xs(V,B,P,0); R['te'].append(x.std()*math.sqrt(365)*100); R['mean'].append(x.mean()*36500); R['matter'].append((abs(x)>=2e-5).mean()*365); R['tu'].append(nf[:,0].sum()/days*365/20)
        g=st[27::28]; g=g[:len(g)]
        s1=st[28::28]                       # the state after each grid date
        armed=np.flatnonzero(st>0); R['armday'].append(armed[0] if len(armed) else np.nan)
        op=np.flatnonzero((st[:-1]==1)&(st[1:]==2)); re=np.flatnonzero((st[:-1]==2)&(st[1:]!=2))
        R['closes'].append(len(op)); R['dates_open'].append(((st[1:]==1).sum())/28.); R['firstclose'].append(op[0] if len(op) else np.nan); R['shutshare'].append((st==2).mean()/max((st>0).mean(),1e-9))
        R['nchg'].append((np.diff(st)!=0).sum()/days*365)
        for o in op:
            z=re[re>o]; R['spells'].append((z[0]-o) if len(z) else np.nan)
        m=x*0; m=xs(V,B,P,2)-xs(V,B,P,1)
        if len(armed):
            f=armed[0]; mm=m[f:]; e,me=ev(mm); mat=np.cumsum(abs(mm)>=2e-5)
            gd=[j for j in range(len(mm)) if (f+1+j+1)%28==0 and j>=28 and mat[j]>=30]
            for a,nm in ((.05,'pass05'),(.025,'pass025')):
                pp=[j for j in gd if e[j]>=1/a and me[j]>0]; R[nm].append((pp[0]+f) if pp else np.nan)
            pp=[j for j in gd if e[j]>=40 and me[j]<0]; R['harmrev'].append(pp[0]+f if pp else np.nan)
            R['raw'].append((V[-1,2]/V[f,2]-V[-1,1]/V[f,1])*100); dd=(V[f:,2]/V[f,2]-V[f:,1]/V[f,1]); R['dv'].append(dd.min()*100)
        else:
            for nm in ('pass05','pass025','harmrev','raw','dv'): R[nm].append(np.nan)
    return {k:np.array(v,float) for k,v in R.items()}
def frac(a,upto): return float(np.mean(np.nan_to_num(a,nan=1e9)<=upto))
