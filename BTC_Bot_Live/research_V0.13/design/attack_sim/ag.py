"""ATTACK on design_gate.md. SYNTHETIC ONLY (no price store, no quotes). Own code: price first, then every ladder alone on that price.
World sizes typed in from HV (committed): scatter of x 4.6 points a year, 78 days with a trade a year, 6.6 sleeves traded a year, BTC share .36."""
import numpy as np, numba as nb, math, time, sys
from scipy.stats import t as T
SPD=96; Q95=np.array([np.nan,np.nan]+[T.ppf(.95,b-1) for b in range(2,40)])
@nb.njit
def price(seed,days,sig,sv,mu,phi,rev,hl_rev,fall0,falln,fall):
    """log price = random walk + (if rev>0) a stationary part of sd rev with half-life hl_rev days"""
    np.random.seed(seed); n=days*SPD; P=np.empty(n+1); P[0]=1.; w=0.; o=0.; x=0.; a=.5**(1./(hl_rev*SPD)) if rev>0 else 0.; so=rev*math.sqrt(1-a*a)
    for d in range(days):
        x=phi*x+math.sqrt(1-phi*phi)*np.random.randn(); j=np.random.randn()/math.sqrt(np.random.chisquare(5.)/5.)*math.sqrt(.6)
        sd=sig*math.exp(sv*x-sv*sv)*max(.25,abs(j))/math.sqrt(365.*SPD)
        m=mu/(365.*SPD)-sd*sd/2
        if falln>0 and fall0<=d<fall0+falln: m+=math.log(1-fall)/(falln*SPD)
        for i in range(SPD):
            w+=m+sd*np.random.randn(); o=a*o+so*np.random.randn(); P[d*SPD+i+1]=math.exp(w+o)
    return P
@nb.njit
def ladder(P,days,N,mode,line,st,tk):
    """mode 0 always, 1 price line, 2 st[d]: 0 line, 1 open, 2 shut. returns V,B,p per day, notional per day (sleeves), lots"""
    lr=np.full(30,0.); 
    for i in range(30): lr[i]=.03*(1 if i%2 else -1)
    c=1.; q=np.zeros(N); e=np.zeros(N); tp=np.zeros(N); n=0; anc=P[0]; V=np.empty(days); B=np.empty(days); D=np.empty(days); F=np.zeros(days); L=np.zeros(days); pc=P[0]; sk=np.zeros(days)
    for d in range(days):
        vol=lr.std()
        for i in range(SPD):
            p=P[d*SPD+i+1]; j=0
            while j<n:
                if p>tp[j]*1.0005:
                    c+=q[j]*tp[j]; F[d]+=q[j]*tp[j]
                    for z in range(j,n-1): q[z]=q[z+1]; e[z]=e[z+1]; tp[z]=tp[z+1]
                    n-=1
                else: j+=1
            if n==0: anc=max(anc,p)
            if n>=N or c<=1e-9: continue
            ok=True
            if mode==1 or (mode==2 and st[d]==0): ok=p>=line
            elif mode==2: ok=st[d]==1
            ref=anc if n==0 else e[n-1]; lv=ref*(1-min(.6,max(vol,.01)))
            if p<lv*(1-.0005):
                if not ok: sk[d]+=1; continue
                pre=P[d*SPD+i]
                if pre>=lv: px=lv; fe=0.
                else: px=p; fe=tk
                w=c
                for z in range(n): w+=q[z]*p
                a=min(c,w/N); q[n]=a/(px*(1+fe)); e[n]=px; tp[n]=lv*(1+max(2*vol,.003)); c-=a; F[d]+=a; n+=1
        b=0.
        for z in range(n): b+=q[z]
        D[d]=P[(d+1)*SPD]; B[d]=b; V[d]=c+b*D[d]; F[d]/=V[d]; L[d]=n
        for z in range(29): lr[z]=lr[z+1]
        lr[29]=math.log(D[d]/pc); pc=D[d]
    return V,B,D,F,L,sk
def xof(r):
    V,B,p,F,L,sk=r; x=np.zeros(len(V)); x[1:]=V[1:]/V[:-1]-1-B[:-1]*(p[1:]-p[:-1])/V[:-1]; return x
def state(x,W=13,MB=6,NEED=30,H=-.01):
    """state in force on each day (changes the day after a grid date) and the list of the grid states"""
    n=len(x)//28; S=x[:n*28].reshape(n,28).sum(1); M=(np.abs(x[:n*28])>=2e-5).reshape(n,28).sum(1); st=np.zeros(len(x),np.int64); s=0; G=np.zeros(n,int); A=365/28
    for b in range(n):
        w=min(b+1,W)
        if w>=MB:
            z=S[b+1-w:b+1]; m=z.mean(); se=z.std(ddof=1)/math.sqrt(w); k=M[b+1-w:b+1].sum()
            if s==2:
                if m*A>=H: s=1 if k>=NEED else 0
            elif k<NEED: s=0
            else: s=2 if (m+Q95[w]*se)*A<H else 1
        G[b]=s; st[(b+1)*28:(b+2)*28]=s
    return st,G
def u1(m,f,r=.1,lim=26):
    """months (after day f) until 'ahead' / 'behind' by rule U1, nan if none. lim: grid dates after the first allowed reading"""
    y=m[f:]; n=np.arange(1,len(y)+1); mu=np.cumsum(y)/n; v=np.maximum((np.cumsum(y*y)-n*mu*mu)/np.maximum(n-1,1),1e-10); a=v+n*r*r*v; e=np.sqrt(v/a)*np.exp(np.minimum(700,n*n*r*r*v*mu*mu/(2*v*a)))
    mt=np.cumsum(np.abs(y)>=2e-5); g=[j for j in range(27,len(y)) if (f+j+1)%28==0 and mt[j]>=30]; first=g[0]/30.4 if g else np.nan; g=g[:lim]
    up=[j for j in g if e[j]>=40 and mu[j]>0]; dn=[j for j in g if e[j]>=40 and mu[j]<0]
    return (up[0]/30.4 if up else np.nan),(dn[0]/30.4 if dn else np.nan),first
