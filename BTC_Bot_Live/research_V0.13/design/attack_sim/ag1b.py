from ag import *
for sig,sv,mu,rev,hl in ((.65,.45,.7,0,5),(.65,.45,1.,0,5),(.6,.4,.5,.06,4),(.6,.4,.5,.10,6),(.7,.45,.6,.08,4)):
    te=[];mt=[];tn=[];sh=[];lo=[];mn=[]; t0=time.time()
    for i in range(20):
        P=price(100+i,2548,sig,sv,mu,.95,rev,hl,0,0,0.); r=ladder(P,2548,20,0,1.,np.zeros(2548,np.int64),.0025); x=xof(r)
        te.append(x.std()*1911); mt.append((abs(x)>=2e-5).mean()*365); tn.append(r[3].mean()*365); sh.append((r[1]*r[2]/r[0]).mean()); lo.append(r[4].mean()); mn.append(x.mean()*36500)
    print(sig,sv,mu,rev,hl,'TE %.2f days %.0f turn %.1f share %.2f lots %.1f mean x %.2f | %.2fs'%(np.median(te),np.mean(mt),np.mean(tn),np.mean(sh),np.mean(lo),np.mean(mn),time.time()-t0))
