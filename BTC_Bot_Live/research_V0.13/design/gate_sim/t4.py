from t3 import *
import t3
print('--- truth exactly 0 after costs'); al=[]
for w in ('like','calm','rise'):
    for line in (1.,1.25):
        r=chain(w,line,100,E=0.,seed=33); al.append(r); 
show('E0 all',{k:np.concatenate([a[k] for a in al]) for k in al[0]})
print('--- effect E points a year of the sleeve, after costs')
for E in (2,5,10,20):
    for w in ('like','rise'):
        r=chain(w,1.25,70,E=E,seed=44); show(f'E{E} {w} line1.25',r)
print('--- long fall')
for w in ('calm','like'):
  for fall in (.5,.7):
    sig,sv,mu,base,turn=W[w]; A=[]
    for i in range(50):
        V,B,P,clo,nl,st,nf=path(55*100003+i,1100,sig,sv,0.,1.,0.,0,.0025,364,fall,13,6,30,-.01,-.01,364,TQ,0.)
        p0=P[363]; full=np.flatnonzero(nl[364:]>=20); d=full[0] if len(full) else np.nan
        dv=lambda k:(V[727,k]/V[363,k]-1)*100
        x=xs(V,B,P,0)*100
        A.append([d,(P[364+int(d)]/p0-1)*100 if d==d else np.nan,(P[727]/p0-1)*100,dv(0),dv(1),dv(2),(st[364:728]==2).mean()*100,(st[364:728]==0).mean()*100,x[363:727].sum(),nl[364:728].mean()])
    A=np.array(A); print(w,fall,'full: share %.0f%% after med %.0f d at med %.0f%% | BTC %.0f%% | sleeve ref %.0f gated %.0f upd %.0f | shut %.0f%% unarmed %.0f%% of days | sum x_d in the fall med %.1f pts | mean lots %.1f'%(np.isfinite(A[:,0]).mean()*100,*np.nanmedian(A[:,:6],0),A[:,6].mean(),A[:,7].mean(),np.median(A[:,8]),A[:,9].mean()),'%.0fs'%(time.time()-t3.t0),flush=True)
