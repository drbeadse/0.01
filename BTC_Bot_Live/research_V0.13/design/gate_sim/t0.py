from gsim import *
import time
t=time.time(); r=run(M=2); print('compile',time.time()-t)
for sig,sv in ((.45,.4),(.6,.6),(.75,.8),(.75,1.0)):
    t=time.time(); r=run(M=150,sig=sig,sv=sv); print(sig,sv,'TE med %.2f mean %.2f'%(np.median(r['te']),r['te'].mean()),'mean x %.2f'%r['mean'].mean(),'matter/yr %.0f'%r['matter'].mean(),'sleeves turned %.1f'%r['tu'].mean(),'closes/5y %.2f'%r['closes'].mean(),'dates open %.0f'%r['dates_open'].mean(),'arm med',np.nanmedian(r['armday']),'%.1fs'%(time.time()-t),flush=True)
