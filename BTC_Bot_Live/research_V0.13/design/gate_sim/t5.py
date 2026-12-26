from gsim import *
import re
src=open('t2.py').read().split("R=[]")[0]; exec(src)
print('--- reopening while the harm goes on (window 13, t, RE -1)')
for w in ('like','rise'):
    d=np.load(f'b_{w}.npz')
    for E in (0,-2,-5,-10,-20):
        g=gate(mk(d,E),13,None,-.01); sp=[];lu=0;un=0;n=0
        for r in g:
            o=np.flatnonzero((r[:-1]==1)&(r[1:]==2))+1
            for a in o:
                z=np.flatnonzero(r[a:]!=2); n+=1
                if len(z): sp.append(z[0]); lu+=r[a+z[0]]==1; un+=r[a+z[0]]==0
                else: sp.append(999)
        sp=np.array(sp); arm=g>0
        print(w,'truth',E,'closures',n,'| spell med %.0f mo'%(np.median(sp)*28/30.4 if n else 0),'| back open within 12 mo by the numbers %.0f%%'%(100*lu/max(n,1)),'(any time) , left because the record thinned %.0f%%'%(100*un/max(n,1)),'| of armed dates shut %.0f%%'%(100*(g==2).sum()/arm.sum()),'| changes a year %.2f max in any 364 d %d'%((np.diff(g,axis=1)!=0).sum()/g.size*13, max(int(np.convolve(r,np.ones(13),'valid').max()) for r in (np.diff(g,axis=1)!=0).astype(int))))
    X=d['X']; n=X.shape[1]//28; Y=(abs(X[:,:n*28].reshape(len(X),n,28))>=2e-5).sum(2); c=np.cumsum(Y,1); a=(c>=30).argmax(1)+1; print(w,'grid dates until 30 days that matter: med %d p90 %d'%(np.median(a),np.quantile(a,.9)),'matter a yr %.0f'%(Y.mean()*13))
    S=X[:,:n*28].reshape(len(X),n,28).sum(2); hw=[]
    for b in range(12,n):
        z=S[:,b-12:b+1]; ok=Y[:,b-12:b+1].sum(1)>=30; hw+=list((TQ[13]*z.std(1,ddof=1)/math.sqrt(13)*1303.6)[ok])
    print(w,'half width of the one-sided 95%% bound at 13 blocks, armed windows: p10 %.1f med %.1f p90 %.1f pts a year'%tuple(np.quantile(hw,[.1,.5,.9])))
