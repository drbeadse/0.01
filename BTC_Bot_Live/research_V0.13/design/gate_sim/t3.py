from gsim import *
import time,sys
t0=time.time(); D=1820
W=dict(like=(.75,.9,.5,-1.98,4.73),calm=(.6,.6,0.,-.99,3.37),rise=(.6,.6,.5,-1.81,6.70),fall=(.6,.6,-.5,-.42,1.50))
def chain(w,line,M,E=None,seed=21,fd=0,fall=0.,G0=364):
    sig,sv,mu,base,turn=W[w]; s=0. if E is None else (E-base)/100/turn; r={k:[] for k in ('p','p5','pr','neg','arm','sh','un','df','gap','lo','nd','cl','te','neq')}
    for i in range(M):
        V,B,P,clo,nl,st,nf=path(seed*100003+i,D,sig,sv,mu,line,s,0,.0025,fd,fall,13,6,30,-.01,-.01,G0,TQ,0.)
        a=np.flatnonzero(st>0); r['cl'].append(clo.mean())
        if not len(a): 
            for k in ('p','p5','pr','neg','arm','gap','lo','df','nd','te'): r[k].append(np.nan)
            r['sh'].append(0); r['un'].append(1); r['neq'].append(0); continue
        f=a[0]; m=(xs(V,B,P,2)-xs(V,B,P,1))[f:]; R2=V[1:,2]/V[:-1,2]-V[1:,1]/V[:-1,1]; R2=R2[f:]
        mt=np.cumsum(abs(m)>=2e-5); gd=[j for j in range(28,len(m)) if (f+j+2)%28==0 and mt[j]>=30]
        e,me=ev(m); er,mr=ev(R2)
        first=lambda c:(c[0]/30.4 if c else np.nan)
        r['p'].append(first([j for j in gd if e[j]>=40 and me[j]>0])); r['p5'].append(first([j for j in gd if e[j]>=20 and me[j]>0]))
        r['pr'].append(first([j for j in range(28,len(m)) if (f+j+2)%28==0 and er[j]>=40 and mr[j]>0])); r['neg'].append(first([j for j in gd if e[j]>=40 and me[j]<0]))
        r['arm'].append(f/30.4); r['sh'].append((st[f:]==2).mean()); r['un'].append((st[f:]==0).mean()); r['nd'].append((abs(m)>=2e-5).mean()*365); r['te'].append(m.std()*1911)
        dv=(V[f:,2]/V[f,2]-V[f:,1]/V[f,1])*100; r['gap'].append(dv[-1]); r['lo'].append(dv.min()); r['neq'].append(((st[f:]==2)|((st[f:]==0)&(clo[f:]==1))).mean())
    return {k:np.array(v,float) for k,v in r.items()}
def show(tag,r):
    y=lambda a,mo:np.mean(np.nan_to_num(a,nan=1e9)<=mo)*100
    print('%-22s closed line %.0f%% arm med %.0f mo | U1 a.025: 12m %.1f%% 24m %.1f%% 48m %.1f%% (a.05 48m %.1f%%) raw 48m %.1f%% neg 48m %.1f%% | shut %.1f%% unarmed %.0f%% upd!=buy %.0f%% | differ d/yr %.0f TE %.1f | gap p5 %.0f med %.1f p95 %.0f worst p5 %.0f | %.0fs'%(tag,r['cl'].mean()*100,np.nanmedian(r['arm']),y(r['p'],12),y(r['p'],24),y(r['p'],48),y(r['p5'],48),y(r['pr'],48),y(r['neg'],48),r['sh'].mean()*100,r['un'].mean()*100,r['neq'].mean()*100,np.nanmean(r['nd']),np.nanmedian(r['te']),*np.nanquantile(r['gap'],[.05,.5,.95]),np.nanquantile(r['lo'],.05),time.time()-t0),flush=True)
if __name__=='__main__':
    al=[]
    for w in W:
        for line in (.8,1.,1.25):
            r=chain(w,line,100); al.append(r); show(f'zero {w} line {line}',r)
    show('ALL zero',{k:np.concatenate([a[k] for a in al]) for k in al[0]})
