"""research_V0.11 batch D13, verification round (D-D13-11): the synthetic check (2.13) of the D13.1 EGARCH fit. Simulated EGARCH(1,1)
years (365 days, Student-t innovations, 8 parameter sets x 6 seeds, 200 burn-in days) are fitted by b_D13.egarch_fit and by an unconstrained
brute-force search (400 wide random L-BFGS-B starts with finite-difference gradients, then a Nelder-Mead polish). Synthetic series only, no
market data, no register entry (2.13). Writes out/D13/D13_1_egarch_synthetic.json. At most 2 worker processes."""
import sys, os, math, time, json
for v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ[v] = '1'
sys.dont_write_bytecode = True
import numpy as np
from scipy import optimize as sopt
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); OUTF = os.path.join(HERE, 'out', 'D13', 'D13_1_egarch_synthetic.json')
P = [(.1, .05, .15, -.05, .95, 4), (.1, .02, .05, .05, .98, 4), (0., .3, .1, 0., .7, 5), (.2, .5, .02, .02, .3, 3), (.0, .1, .25, .1, .9, 4),
     (.1, 1.5, .05, .0, .3, 4), (.3, .3, .3, -.15, .85, 6), (.0, .04, .1, .0, .97, 30)]          # mu, omega, alpha, gamma, beta, t df (percent returns)

def sim(n, mu, om, al, ga, be, df, rng):
    lv = om / (1 - be); r = np.empty(n); c = math.sqrt(2 / math.pi)
    for t in range(n + 200):
        e = rng.standard_t(df) / math.sqrt(df / (df - 2))
        if t >= 200: r[t - 200] = mu + math.exp(lv / 2) * e
        lv = om + al * (abs(e) - c) + ga * e + be * lv
    return r / 100.

def brute(r, seed, n=400):
    import b_D13 as B
    rng = np.random.default_rng(seed); r = np.asarray(r, float) * 100.; s0 = math.log(r.var()); m = r.mean(); f = lambda x: -B._eg_ll(x, r, s0).sum()
    best = None
    for _ in range(n):
        x0 = np.clip(np.array([m + rng.normal(0, .3 * r.std()), rng.uniform(-2, 2), rng.uniform(-.5, 1.5), rng.uniform(-.6, .6), rng.uniform(-.9, .998)]), B.EG_LO, B.EG_HI)
        res = sopt.minimize(f, x0, method='L-BFGS-B', bounds=B.EG_BOUNDS)
        if np.isfinite(res.fun) and np.max(np.abs(res.x - x0)) > 1e-7 and (best is None or res.fun < best.fun): best = res
    nm = sopt.minimize(f, best.x, method='Nelder-Mead', bounds=B.EG_BOUNDS, options=dict(maxfev=40000, xatol=1e-10, fatol=1e-12, adaptive=True))
    x = nm.x if nm.fun < best.fun else best.x; ly, hit = B._eg_filter_check(x, r, s0)
    return float(-min(nm.fun, best.fun)), x, float(ly), int(hit)

def one(args):
    import b_D13 as B
    i, (mu, om, al, ga, be, df) = args
    rng = np.random.default_rng(500 + i); r = sim(365, mu, om, al, ga, be, df, rng)
    t0 = time.time(); nf = B.egarch_fit(r); tf = time.time() - t0
    lb, xb, lyb, hitb = brute(r, 900 + i)
    rp = r * 100; ly_true, _ = B._eg_filter_check(np.array([mu, om, al, ga, be]), rp, math.log(rp.var()))
    g = lambda k: (None if nf.get(k) is None else float(nf[k]))
    return dict(i=i, truth=dict(mu=mu, omega=om, alpha=al, gamma=ga, beta=be, df=df), lyapunov_true=float(ly_true), fit=dict(ok=bool(nf.get('ok')), regular=bool(nf.get('regular')),
                ll=g('ll'), gamma=g('gamma'), z=g('z'), beta=g('beta'), lyapunov=g('lyapunov'), n_reach_best=nf.get('n_reach_best'), n_admissible=nf.get('n_admissible'), secs=round(tf, 2)),
                brute=dict(ll=lb, gamma=float(xb[3]), beta=float(xb[4]), lyapunov=lyb, guard_hit=hitb))

if __name__ == '__main__':
    jobs = [(i, P[i % len(P)]) for i in range(48)]; t0 = time.time()
    with Pool(2) as pool: rows = pool.map(one, jobs, chunksize=1)
    adm = [x for x in rows if x['brute']['lyapunov'] < 0 and not x['brute']['guard_hit']]
    reg = [x for x in rows if x['fit']['ok']]
    null = [x for x in reg if x['truth']['gamma'] == 0]
    summ = dict(fits=len(rows), regular_used=len(reg), not_estimable=len(rows) - len(reg),
                brute_global_max_invertible=len(adm), fit_matches_or_beats_brute_where_brute_invertible=sum(1 for x in adm if x['fit']['ll'] >= x['brute']['ll'] - 1e-3),
                brute_global_max_not_invertible=len(rows) - len(adm),
                not_estimable_z_abs=[round(abs(x['fit']['z']), 2) for x in rows if not x['fit']['ok'] and x['fit']['z'] is not None],
                null_gamma0_regular=len(null), null_gamma0_rejected_two_sided_5pct=sum(1 for x in null if abs(x['fit']['z']) > 1.96),
                mean_abs_standardized_error_regular=round(float(np.mean([abs((x['fit']['gamma'] - x['truth']['gamma']) / (x['fit']['gamma'] / x['fit']['z'])) for x in reg if x['fit']['z']])), 3),
                median_fit_secs=float(np.median([x['fit']['secs'] for x in rows])), secs=round(time.time() - t0, 1))
    json.dump(dict(summary=summ, rows=rows), open(OUTF, 'w'), indent=1)
    print(json.dumps(summ, indent=1))
