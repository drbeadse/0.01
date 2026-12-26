#!/usr/bin/env python3
"""research_V0.12 design: an outcome-free power sketch for the candidate list in hypotheses.md.

Reads NO market data and NO outcome. Every series is synthetic (iid standard normal noise, a planted mean shift); the only inputs are
window lengths (calendar arithmetic) and constants quoted in hypotheses.md. It sizes three kinds of arm:
  (1) in-sample money arms on a daily differential d_t, with the fixed-b HAC t (Bartlett, b = 0.1, the Kiefer-Vogelsang partial-sum form
      that research_V0.11/lib_stats.fixedb_cv_sim uses), under three pass rules:
        V11   t >= 3.8 in S1 and in S2 separately (the V0.11 money-arm hurdle read per window), plus S3 of the same sign
        POOL  t >= 3.8 on S1 u S2 pooled, the S1, S2 and S3 means all of the arm's sign
        DOWN  pooled two-sided fixed-b test at 0.05 / m (m = 6, Bonferroni bound of Holm), S1, S2, S3 of the same sign; for arms whose
              only consequence moves the account toward V7ns or toward less risk (hypotheses.md section 2, rule R-DOWN)
      The effect is an annualized information ratio IR of d_t (365 days a year).
  (2) the hvgate G1 forward rule: the normal-mixture SPRT of app/seqtest.py (r = 0.1), read every day for 730 days, alpha 0.025.
  (3) forecast and event arms by the normal approximation (t ~ g sqrt(n) / kappa; paired events).
iid normal is optimistic for fat-tailed, clustered differentials; the PREREG-2 batch L must redo (1) and (2) on lib.synthetic worlds.
Run: OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 nice -n 10 python3 power_sketch.py   (about 1-2 minutes, one core)"""
import math, sys
import numpy as np
from statistics import NormalDist

N01 = NormalDist()
B = .1
KV95 = 1.6449 + 2.1859 * B + .3142 * B ** 2 - .3427 * B ** 3                  # one-sided 5% fixed-b critical value (KV 2005, Bartlett)
KV975 = 1.9600 + 2.9694 * B + .4160 * B ** 2 - .5324 * B ** 3                 # one-sided 2.5% (two-sided 5%)


def fixedb_parts(X):
    """X: (reps, T) noise. Returns the mean and the fixed-b HAC standard error of the mean of each row."""
    R, T = X.shape; M = int(round(B * T)); m = X.mean(1); Xc = X - m[:, None]; S = np.cumsum(Xc, 1)
    v = 2 / (T * M) * (S[:, :-1] ** 2).sum(1) - 2 / (T * M) * (S[:, :T - M - 1] * S[:, M:T - 1]).sum(1)
    return m, np.sqrt(np.maximum(v, 1e-300) / T)


def sim_windows(T1, T2, T3, reps=2000, seed=20261222, chunk=250):
    rng = np.random.default_rng(seed); out = {k: [] for k in ('m1', 's1', 'm2', 's2', 'm3', 'mp', 'sp')}
    for c in range(0, reps, chunk):
        r = min(chunk, reps - c); X1 = rng.standard_normal((r, T1)); X2 = rng.standard_normal((r, T2)); X3 = rng.standard_normal((r, T3))
        m1, s1 = fixedb_parts(X1); m2, s2 = fixedb_parts(X2); m3 = X3.mean(1); mp, sp = fixedb_parts(np.concatenate([X1, X2], 1))
        for k, v in (('m1', m1), ('s1', s1), ('m2', m2), ('s2', s2), ('m3', m3), ('mp', mp), ('sp', sp)): out[k].append(v)
    return {k: np.concatenate(v) for k, v in out.items()}


def power_money(W, ir, rule, m_down=6):
    mu = ir / math.sqrt(365.)
    t1 = (W['m1'] + mu) / W['s1']; t2 = (W['m2'] + mu) / W['s2']; tp = (W['mp'] + mu) / W['sp']; s3 = (W['m3'] + mu) > 0
    if rule == 'V11': ok = (t1 >= 3.8) & (t2 >= 3.8) & s3
    elif rule == 'POOL': ok = (tp >= 3.8) & (t1 > 0) & (t2 > 0) & s3
    elif rule == 'DOWN':
        # two-sided 0.05 / m: the fixed-b critical value at 1 - 0.025 / m, approximated by scaling the normal quantile by KV975 / 1.96
        z = N01.inv_cdf(1 - .025 / m_down) * KV975 / 1.96
        ok = (tp >= z) & (t1 > 0) & (t2 > 0) & s3
    else: raise ValueError(rule)
    return float(ok.mean())


def msprt_power(ir, n_days=730, alpha=.025, r=.1, reps=4000, seed=7, min_n=28):
    """share of worlds in which seqtest.judge passes on some day <= n_days (daily reads, iid normal daily excess, IR annualized)"""
    rng = np.random.default_rng(seed); mu = ir / math.sqrt(365.); hit = 0
    for c in range(0, reps, 500):
        k = min(500, reps - c); X = rng.standard_normal((k, n_days)) + mu
        n = np.arange(1, n_days + 1); cs = np.cumsum(X, 1); m = cs / n
        cs2 = np.cumsum(X * X, 1); v = np.maximum((cs2 - n * m * m) / np.maximum(n - 1, 1), 1e-10)
        t2 = r * r * v; a = v + n * t2
        loge = .5 * np.log(v / a) + np.minimum(700., n * n * t2 * m * m / (2 * v * a))
        ok = (loge >= math.log(1 / alpha)) & (m > 0) & (n >= min_n)
        hit += int(ok.any(1).sum())
    return hit / reps


def main():
    print('# research_V0.12 design: outcome-free power sketch (iid normal; see the docstring)')
    print(f'fixed-b one-sided 5% cv {KV95:.3f}; one-sided 2.5% cv {KV975:.3f}')
    grid = (.25, .5, .75, 1., 1.5, 2., 3.)
    for label, T1 in (('core-span S1 2014-01-01..2021-12-31 (2922 d)', 2922), ('harvest-span S1 2016-01-01..2021-12-31 (2192 d)', 2192)):
        W = sim_windows(T1, 1438, 365)
        print(f'\n## (1) money arms, {label}; S2 2022-01-01..2025-12-08 (1438 d); S3 365 d (sign only)')
        print('| IR of d_t | ' + ' | '.join(str(g) for g in grid) + ' |'); print('|---|' + '---|' * len(grid))
        for rule in ('V11', 'POOL', 'DOWN'):
            print(f'| {rule} | ' + ' | '.join(f'{power_money(W, g, rule):.2f}' for g in grid) + ' |')
    print('\n## (2) hvgate G1 forward: mSPRT r = 0.1, alpha 0.025, daily reads, 730 days (passes on any day)')
    g2 = (.5, 1., 1.5, 2., 3., 4.)
    print('| IR | ' + ' | '.join(str(g) for g in g2) + ' |'); print('|---|' + '---|' * len(g2))
    print('| power | ' + ' | '.join(f'{msprt_power(g):.2f}' for g in g2) + ' |')
    print('| null size (IR 0) | ' + f'{msprt_power(0.):.3f}' + ' |' + ' |' * (len(g2) - 1))
    print('\nSame rule with the vault alpha split over m forward records (PREREG 2.10: alpha 0.05 / m), 2,000 worlds each:')
    g3 = (1., 2., 3., 4.)
    print('| alpha | ' + ' | '.join(f'IR {g}' for g in g3) + ' |'); print('|---|' + '---|' * len(g3))
    for a in (.025, .0125, .00625):
        print(f'| {a} | ' + ' | '.join(f'{msprt_power(g, alpha=a, reps=2000):.2f}' for g in g3) + ' |')
    print('\n## (3a) forecast arms: DM t ~ g sqrt(n) / kappa; pass = Holm over 2 arms (one-sided 2.5%) in S1 and in S2 (same sign)')
    frames = (('4h', 6.), ('12h', 2.), ('1d', 1.), ('2d', .5), ('1w', 1 / 7.))
    zb = N01.inv_cdf(1 - .025)
    for kappa in (.3, .5, .8):
        print(f'\nkappa {kappa}: power at relative gain g (S1 2922 d, S2 1438 d; candles per day as listed)')
        print('| frame | n S1 / S2 | g 2% | g 3% | g 5% |'); print('|---|---|---|---|---|')
        for f, cpd in frames:
            n1, n2 = 2922 * cpd, 1438 * cpd; row = []
            for g in (.02, .03, .05):
                p1 = 1 - N01.cdf(zb - g * math.sqrt(n1) / kappa); p2 = 1 - N01.cdf(zb - g * math.sqrt(n2) / kappa); row.append(f'{p1 * p2:.2f}')
            print(f'| {f} | {n1:,.0f} / {n2:,.0f} | ' + ' | '.join(row) + ' |')
    print('\n## (3b) paired execution events (forward): events needed for one-sided 5% at 50% / 80% power, effect 2 bp a trade')
    print('| SD of the paired difference (bp) | n (50%) | n (80%) | years at 14 / 30 / 50 events a year (80%) |'); print('|---|---|---|---|')
    for sd in (3., 5., 10., 14.):
        n50 = (1.645 * sd / 2.) ** 2; n80 = ((1.645 + .8416) * sd / 2.) ** 2
        print(f'| {sd:g} | {n50:.0f} | {n80:.0f} | {n80 / 14:.1f} / {n80 / 30:.1f} / {n80 / 50:.1f} |')


if __name__ == '__main__':
    main()
