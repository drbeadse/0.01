"""SETTLEMENT, synthetic only. inside_peg as livebot._quote_alt has it when the narrow spread is ONE tick: the function then returns the best price itself and the cap does not act; it acts only when the spread is wide (about 3 minutes in 10 in this world)."""
import time; T0=time.time()
from al_tick import *
@nb.njit
def dc(m,rf,hs,nd,dr):
    c=np.zeros(2); n=0; cp=0
    for t in range(20,nd*S,240):
        for sd in (1.,-1.):
            for j in range(2):
                y,z,k=order(m,rf,hs,t,sd,960,j,60,2.5,dr); c[j]+=y
                if j: cp+=k
            n+=1
    return c/n,cp/n
DD=np.array([2.5,0.,7.5])
for nm,sb,su in (('gap 1 bp, USDT 0',1.,0.),('gap 2 bp, USDT 5 bp',2.,5.),('gap 2 bp, USDT 10 bp',2.,10.)):
    S_=[];d=[]
    for r in range(4):
        m,rf,hs=world(364,.55,700+r,sb,20,su,30); C,X,cp,CO=run(m,rf,hs,364,W,PG,ST,DD,0.); z=C[0,:,2]-C[0,:,1]+25*(X[0,:,2]-X[0,:,1]); a=dc(m,rf,hs,364,0.); b=dc(m,rf,hs,364,27.25); S_.append((z.std(),z.mean(),100*cp)); d.append(b[0]-a[0])
    print(nm,'| inside_peg less today: day scatter %.2f bp, mean %.2f, under the best price at the start %.0f%%'%tuple(np.mean(S_,0)),'| extra cost of the average drift: today %.2f, inside_peg %.2f'%tuple(np.mean(d,0)),flush=True)
print('%.0fs'%(time.time()-T0))
