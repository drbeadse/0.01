from gsim import *
import time,os
t0=time.time(); D=2548
if not os.path.exists('b_like.npz'):
    X=[];F=[];C=[]
    for i in range(300):
        V,B,P,clo,nl,st,nf=path(9*100003+i,D,.75,.9,.5,1.,0.,0,.0025,0,0.,13,6,30,-.01,-.01,364,TQ,0.)
        X.append(xs(V,B,P,0)); F.append(nf[1:,0]/20.); C.append([nl.mean(),(B[:,0]*P/V[:,0]).mean()])
    X=np.array(X);F=np.array(F);C=np.array(C); np.savez('b_like.npz',X=X,F=F)
    print('like TE med %.2f mean %.2f'%(np.median(X.std(1))*1911,X.std(1).mean()*1911),'x/yr %.2f'%(X.mean()*36500),'matter %.0f'%((abs(X)>=2e-5).mean()*365),'turn %.2f'%(F.mean()*365),'lots %.1f share %.2f'%tuple(C.mean(0)),'%.0fs'%(time.time()-t0),flush=True)
def gate(X,W,cvm,RE,HARM=-.01,MINB=6,NEED=30):
    n=X.shape[1]//28; Y=X[:,:n*28].reshape(len(X),n,28); S=Y.sum(2); M=(abs(Y)>=2e-5).sum(2); st=np.zeros((len(X),n),int); s=np.zeros(len(X),int); A=365/28
    for b in range(n):
        w=min(b+1,W)
        if w>=MINB:
            z=S[:,b+1-w:b+1]; me=z.mean(1); se=z.std(1,ddof=1)/math.sqrt(w); c=TQ[w] if cvm is None else cvm
            arm=M[:,b+1-w:b+1].sum(1)>=NEED; ub=(me+c*se)*A; hi=me*A
            s=np.where(s==2,np.where(hi>=RE,np.where(arm,1,0),2),np.where(~arm,0,np.where(ub<HARM,2,1)))
        st[:,b]=s
    return st
def mk(d,E,on=0,off=10**9):
    X,F=d['X'],d['F']; turn=F.mean()*365; base=X.mean()*365; adj=np.full(X.shape[1],(0.-base)/turn); adj[on:off]=(E/100-base)/turn
    return X+F*adj
R=[]
for w in ('like','calm','rise'):
    d=np.load(f'b_{w}.npz'); print('==',w)
    for W in (13,26,65):
      for cvm in (None,2.877):
        for RE in ((-.01,0.) if (W==13 and cvm is None) else (-.01,)):
            g=gate(mk(d,0.),W,cvm,RE); g54=gate(mk(d,-.54),W,cvm,RE)
            def rate(g): 
                op=((g[:,:-1]==1)&(g[:,1:]==2)).sum(); a=(g[:,:-1]==1).sum(); return op/a*100, op/(g>0).sum()*13, (g==2).sum()/(g>0).sum()*100, (np.diff(g,axis=1)!=0).sum()/(g>0).sum()*13
            s='W%2d cv %s RE %+.0f | E0 close/date %.2f%% per armed yr %.3f shut %.1f%% chg/yr %.2f | E-.54 %.3f %.1f%%'%((W,cvm or 't',RE*100)+rate(g)+(rate(g54)[1],rate(g54)[2]))
            for E in (-5,-10,-20,-40):
                g=gate(mk(d,E,on=728),W,cvm,RE); k=26; h=g[:,k:]; fc=np.where((h==2).any(1),(h==2).argmax(1)+1,999.); ln=h.shape[1]
                s+=' | %d: med %s mo, 12m %.0f%% 24m %.0f%% shut yr3+ %.0f%%'%(E,'%.0f'%(np.median(fc)*28/30.4) if np.median(fc)<900 else 'never',(fc<=13).mean()*100,(fc<=26).mean()*100,(h[:,26:]==2).mean()*100)
            # harm -20 for 3 years, then zero skill: how long it stays shut
            g=gate(mk(d,-20,on=728,off=1820),W,cvm,RE); q=g[:,64]==2; t=[]
            for r in g[q][:,65:]:
                z=np.flatnonzero(r!=2); t.append(z[0]+1 if len(z) else 99)
            s+=' | reopen after end med %.0f p90 %.0f mo'%(np.median(t)*28/30.4,np.quantile(t,.9)*28/30.4) if len(t) else ''
            print(s,flush=True)
print('%.0fs'%(time.time()-t0))
