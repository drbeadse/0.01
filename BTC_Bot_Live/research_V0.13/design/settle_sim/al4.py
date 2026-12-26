"""ATTACK lab, part 3. SYNTHETIC ONLY. inside_peg as the code has it (cap = reference less 1 bp) under the average drift path, against today; every start in 3 worlds"""
from al import *
t0=time.time()
@nb.njit
def dc(m,rf,hs,nd,dr):
    c=np.zeros(2); x=np.zeros(2); n=0; cp=0; nar=0; cn=0
    for t in range(20,nd*S,240):
        for sd in (1.,-1.):
            for j in range(2):
                y,z,k=order(m,rf,hs,t,sd,960,j,60,2.5,dr); c[j]+=y; x[j]+=z
                if j: cp+=k; nar+=hs[t]<1.; cn+=k*(hs[t]<1.)
            n+=1
    return c/n,x/n,cp/n,cn/max(nar,1)
for sb,su in ((1.,0.),(2.,5.),(2.,10.)):
    A=[]
    for r in range(4):
        m,rf,hs=world(364,.55,300+r,sb,20,su,30); a=dc(m,rf,hs,364,0.); b=dc(m,rf,hs,364,27.25); u=dc(m,rf,hs,364,53.)
        A.append(np.r_[b[0]-a[0],u[0]-a[0],a[1],b[1],a[2],a[3]])
    q=np.mean(A,0); print('venue gap %g, USDT gap %g | extra cost, average path: today %.2f, inside_peg %.2f | 53 bp in 4 h: today %.2f, inside_peg %.2f | crossed at the end, no drift: %.4f, %.4f; average path %.4f, %.4f | cap under the best price at the start: all %.0f%%, narrow spread only %.0f%%'%(sb,su,*q[:4],*q[4:8],100*q[8],100*q[9]),flush=True)
print('%.0fs'%(time.time()-t0))
