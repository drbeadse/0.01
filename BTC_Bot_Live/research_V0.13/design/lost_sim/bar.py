# How often a cause becomes a proposal. Synthetic only. Numbers used: 14 decisions a year, 0.42 of the money per decision (5.9 turnovers), one-event scatter (from the B5.4 intervals), B5.4 means at 4, 12, 24 h.
import numpy as np, time, json
t0 = time.time(); rng = np.random.default_rng(7)
H = np.array([0,60,240,720,1440.]); D = np.array([0,0,27.25,65.74,90.48])
curve = lambda m: np.interp(np.minimum(m,1440), H, D)
SD24 = (165.68-18.13)/3.92*np.sqrt(144); SD4 = (53.0-2.42)/3.92*np.sqrt(144)
print('scatter of one event, bp: 4 h %.0f, 24 h %.0f; events to prove the mean from money (5%% one-sided, 80%%): 4 h %.0f, 24 h %.0f' % (SD4, SD24, (2.4865*SD4/27.25)**2, (2.4865*SD24/90.48)**2))
WIN, GRID, MIN = 182, 28, 56
def looks(cost, ep, years=2):
    """cost: worlds x days; ep: episode starts. True at each grid day when mean over the trailing window > 3 bp and at least 2 episodes"""
    c = np.cumsum(np.pad(cost,((0,0),(1,0))),1); e = np.cumsum(np.pad(ep,((0,0),(1,0))),1); out = []
    for g in range(GRID, cost.shape[1]+1, GRID):
        if g < MIN: continue
        a = max(0, g-WIN); out.append(((c[:,g]-c[:,a])/(g-a) > 3) & (e[:,g]-e[:,a] >= 2))
    return np.array(out).T
def faults(per_year, days_mean, lag, W=4000, Y=2):
    n = 365*Y; start = rng.random((W,n)) < per_year/365; L = rng.geometric(1/days_mean, (W,n)) if days_mean > 1 else np.ones((W,n),int)
    cost = np.zeros((W,n)); w, d = np.nonzero(start)
    v = float(curve(lag))
    if days_mean <= 1: cost[start] = v
    else:
        for a,b in zip(w,d): cost[a,b:b+L[a,b]] = v
    return cost, start
print('threshold in days of the last 182: missed (24 h) %d, 12 h %d, 8 h %d, 4 h %d, 2 h %d' % tuple(int(np.floor(3*WIN/curve(m)))+1 for m in (1440,720,480,240,120)))
rows = []
for name, ny, dm, lag in [('PC off 1 separate day a year',1,1,1440),('3 separate days a year',3,1,1440),('6 a year',6,1,1440),('12 a year',12,1,1440),('24 a year',24,1,1440),('one holiday of about 7 days a year',1,7,1440),
                          ('2 breaks of about 3 days a year',2,3,1440),('4 h late, 12 days a year',12,1,240),('4 h late, 52 days a year',52,1,240),('4 h late, 120 days a year',120,1,240),('30 min late every day',365,1,30),('2 h late every day',365,1,120)]:
    c, s = faults(ny, dm, lag); x = looks(c, s); any1 = x[:,:12].any(1).mean(); any2 = x.any(1).mean(); f = np.where(x.any(1), x.argmax(1), -1)
    med = (np.median(f[f>=0])*GRID+MIN)/30.4 if (f>=0).any() else None; new = (x & ~np.pad(x,((0,0),(1,0)))[:,:-1]).sum(1).mean()/2
    true = c.mean()*0.42*14/100
    rows.append((name, round(float(c.mean()),2), round(float(true),2), round(float(any1),3), round(float(any2),3), None if med is None else round(float(med),1), round(float(new),2))); print(rows[-1])
print('columns: true mean cost bp a day; cost in points a year; P(proposal in year 1); in 2 years; median months to it; new proposals a year')
# the plain reading of the request: every week the largest REALISED cause above a bar becomes a proposal; no drift at all, a healthy bot
W, Y = 4000, 1; wk = 52*Y; dec = rng.random((W,wk)) < 14/52
wait = dec*rng.normal(0, SD4, (W,wk))*0.42*np.sqrt(rng.random((W,wk)))*0.5                 # part of the order waits part of the 4 hours
left = rng.uniform(-.0065,.0065,(W,wk))*rng.normal(0, SD24*np.sqrt(7), (W,wk))               # a leftover of up to half a minimum order (6.5 USD) on a made-up 1,000 USD
gate = (rng.random((W,wk)) < .02)*rng.normal(0, SD24, (W,wk))*0.42
fill = dec*rng.normal(0, 14, (W,wk))*0.42
hv = .5*rng.choice((0,.25,.5,.75,1.),(W,wk))*rng.normal(0, SD24*np.sqrt(7), (W,wk))*.6
for nm, A in (('causes without the harvest', [wait,left,gate,fill]), ('with the harvest', [wait,left,gate,fill,hv])):
    m = np.max(np.array(A),0); print('weekly, largest realised cause above 3 bp,', nm, ': proposals a year %.1f' % (m > 3).sum(1).mean(), '| above 0: %.1f' % (m > 0).sum(1).mean())
s52 = np.std((wait+left+gate+fill).sum(1)); print('scatter of a year of realised luck in a healthy bot, bp of the account: %.0f' % s52)
print('seconds', round(time.time()-t0,1))
