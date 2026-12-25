from ag import *
t0=time.time(); D=2548; Z=np.zeros(D,np.int64)
WD=dict(H1=(.55,.45,.6,.95,0.,5.),H2=(.7,.45,.3,.95,0.,5.)); res={}
for w,a in WD.items():
    X=[];F=[];PD=[]
    for i in range(300):
        P=price(5000+i,D,a[0],a[1],a[2],a[3],a[4],a[5],0,0,0.); r=ladder(P,D,20,0,1.,Z,.0025); X.append(xof(r)); F.append(r[3]); PD.append(r[2])
    X=np.array(X);F=np.array(F);PD=np.array(PD); base=X.mean()*36500; turn=F.mean()*365
    print('world',w,'TE %.2f days %.0f turn %.1f base %.2f'%(np.median(X.std(1))*1911,(abs(X)>=2e-5).mean()*365,turn,base),'%.0fs'%(time.time()-t0),flush=True); res[w]=(base,turn)
    for E in ('none',0.,-2.,-5.,-10.,-20.):
        adj=0. if E=='none' else (E-base)/100/turn
        nm=nt=nend=cl=rdy=shut=0; opn_harm=ready_days=buyline=0; ybuy=[]
        early=[]; sp=[]
        for x,f,p in zip(X,F,PD):
            y=x+f*adj; st,G=state(y); rdy+=(G>0).sum(); shut+=(G==2).sum()
            o=np.flatnonzero((G[:-1]!=2)&(G[1:]==2))+1
            for k in o:
                cl+=1; z=np.flatnonzero(G[k:]!=2)
                if len(z): 
                    sp.append(z[0]); nm+=G[k+z[0]]==1; nt+=G[k+z[0]]==0
                else: nend+=1
            # after the first closure: share of days on which the fourth ladder may buy (open, or not ready and price over the line = 1)
            if len(o):
                d0=(o[0]+1)*28; s=st[d0:]; q=p[d0:]; ybuy.append((((s==1)|((s==0)&(q>=1.)))).mean())
        print('  truth %5s | closures a ready year %.3f shut share %.1f%% | closures %d: reopened by numbers %.0f%%, left because the record thinned %.0f%%, still shut at the end %.0f%% | median closed %s months | days after the first closure on which the 4th ladder may buy: %.0f%%'%(E,cl/max(rdy,1)*13,100*shut/max(rdy,1),cl,100*nm/max(cl,1),100*nt/max(cl,1),100*nend/max(cl,1),'%.0f'%(np.median(sp)*28/30.4) if sp else '-',100*np.mean(ybuy) if ybuy else 0),flush=True)
    for E in (-5.,-10.,-20.,-40.):        # harm starts after two healthy years (truth 0)
        a1=(E-base)/100/turn; a0=(0-base)/100/turn; t=[]
        for x,f in zip(X,F):
            y=x+f*np.where(np.arange(D)<728,a0,a1); G=state(y)[1][26:]; k=np.flatnonzero(G==2); t.append(k[0]+1 if len(k) else 999)
        t=np.array(t); print('  harm %d from year 3: shut within 12 months %.0f%%, 24 months %.0f%%'%(E,100*(t<=13).mean(),100*(t<=26).mean()),flush=True)
    hw=[]
print('%.0fs'%(time.time()-t0))
