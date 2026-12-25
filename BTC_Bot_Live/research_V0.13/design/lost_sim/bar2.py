# Second version of the bar: the sum over the last 26 weeks is divided by the FULL window (182 days, 7 decisions), so an early short record cannot fire on two events. Synthetic only.
import numpy as np, time
t0 = time.time(); rng = np.random.default_rng(11); H = np.array([0,60,240,720,1440.]); D = np.array([0,0,27.25,65.74,90.48]); curve = lambda m: float(np.interp(min(m,1440), H, D))
WIN, GRID, W, Y = 182, 28, 4000, 2; n = 365*Y
def faults(per_year, dm, lag):
    start = rng.random((W,n)) < per_year/365; cost = np.zeros((W,n)); v = curve(lag)
    if dm <= 1: cost[start] = v
    else:
        L = rng.geometric(1/dm,(W,n)); w,d = np.nonzero(start)
        for a,b in zip(w,d): cost[a,b:b+L[a,b]] = v
    return cost, start
def sums(x, g, win): c = np.cumsum(np.pad(x,((0,0),(1,0))),1); return np.stack([c[:,k]-c[:,max(0,k-win)] for k in g],1)
g = list(range(GRID, n+1, GRID)); y1 = np.array(g) <= 365
def report(nm, hit, pts):
    f = np.where(hit.any(1), hit.argmax(1), -1); med = np.median(f[f>=0]+1)*GRID/30.4 if (f>=0).any() else float('nan')
    new = (hit & ~np.pad(hit,((0,0),(1,0)))[:,:-1]).sum(1).mean()/Y
    print(f'  {nm:52s} cost {pts:5.2f} points a year | P(proposal) year 1 {hit[:,y1].any(1).mean():5.3f}, 2 years {hit.any(1).mean():5.3f} | median month of the first {med:4.1f} | new rows a year {new:4.2f}')
print('bar A (every day): sum of the price list over 182 days / 182 > 3 bp and at least 2 separate episodes')
for nm, ny, dm, lag in [('day missed (24 h), 1 a year',1,1,1440),('day missed, 3 a year',3,1,1440),('day missed, 6 a year',6,1,1440),('day missed, 12 a year',12,1,1440),('day missed, 18 a year',18,1,1440),('day missed, 26 a year',26,1,1440),('day missed, 52 a year',52,1,1440),
        ('one break of about 7 days a year',1,7,1440),('2 breaks of about 3 days',2,3,1440),('4 h late, 12 days a year',12,1,240),('4 h late, 52 a year',52,1,240),('4 h late, 80 a year',80,1,240),('30 minutes late every day',365,1,30),('2 h late every day',400,1,120)]:
    c, s = faults(ny, dm, lag); report(nm, (sums(c,g,WIN)/WIN > 3) & (sums(s,g,WIN) >= 2), c.mean()*.42*14/100)
print('bar B (real decisions): sum over the decisions of the last 26 weeks / max(their number, 7) > 3 bp and at least 2 separate decisions')
for p, lag in [(.01,1440),(.02,1440),(.05,1440),(.1,1440),(.2,1440),(.35,1440),(.05,480),(.2,480),(.2,240),(.35,240),(1.,60)]:
    dec = rng.random((W,n)) < 14/365; bad = dec & (rng.random((W,n)) < p); nd = np.maximum(sums(dec,g,WIN),7)
    report(f'{p*100:.0f}% of decisions late by {lag/60:g} h', (sums(bad*curve(lag),g,WIN)/nd > 3) & (sums(bad,g,WIN) >= 2), p*14*curve(lag)*.42/100)
print('seconds', round(time.time()-t0,1))
