from gsim import *
import time
t0=time.time(); D=2548; out={}
for nm,(sig,sv,mu) in dict(calm=(.6,.6,0.),wild=(.75,.8,0.),rise=(.6,.6,.5),fall=(.6,.6,-.5)).items():
    X=[];F=[];C=[]
    for i in range(300):
        V,B,P,clo,nl,st,nf=path(7*100003+i,D,sig,sv,mu,1.,0.,0,.0025,0,0.,13,6,30,-.01,-.01,364,TQ,0.)
        X.append(xs(V,B,P,0)); F.append(nf[1:,0]/20.); C.append([nl.mean(),(B[:,0]*P/V[:,0]).mean()])
    X=np.array(X);F=np.array(F);C=np.array(C); np.savez(f'b_{nm}.npz',X=X,F=F)
    print(nm,'TE med %.2f mean %.2f'%(np.median(X.std(1))*1911,X.std(1).mean()*1911),'x/yr %.2f'%(X.mean()*36500),'matter %.0f'%((abs(X)>=2e-5).mean()*365),'turn %.2f'%(F.mean()*365),'lots %.1f share %.2f'%tuple(C.mean(0)),'%.0fs'%(time.time()-t0),flush=True)
