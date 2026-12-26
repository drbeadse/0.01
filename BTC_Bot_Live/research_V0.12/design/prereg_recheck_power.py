#!/usr/bin/env python3
"""research_V0.12 PREREG-2, re-check round: the numbers the re-check fixes rest on, from synthetic draws and arithmetic only.

Written 2026-12-22, after the V0.11 results were seen, after two adversarial reviews of the PREREG-2 draft and a re-check of the fix round.
It reads NO market data, NO V0.11 outcome and NO forward-vault day: every input is a round number fixed below, a window length in days
(date arithmetic), a rule constant of the bot's code (`app/harvest.py`, `app/trials.py`) or a number already printed in this folder's
design notes (power.md 5.2-5.3, review-power). It registers nothing and selects no arm.

Sections of the output (prereg_recheck_power.json; "recheck-power X" in PREREG.md):
  A  GB-F's kill rule over 24 monthly points (exact binomial, symmetric misses): the first draft's rule (side clause 'more than 2/3 of
     the misses', no minimum count) against the re-check rule (side clause only with >= 6 misses, as a binomial test of side asymmetry)
  B  DSR's t-equivalent at this file's family N after the re-check (app/trials.py dsr(), skew 0, kurtosis 3), at the 1/n floor of var_sr
     and at var_sr = c^2 / n (the members' per-day Sharpe ratios with an SD of c / sqrt(n)); n = 2,899 (the intraday span)
  C  HV1 power by tracking error under the seen bar at the 1/n floor (as review-power RG, at the re-check's N)
  D  the in-sample effects that a forward record needs to be promotable at half that effect (2.10 thresholds; power.md 5.2-5.3)
  E  size checks: P(an exactly sized statistic passes the point-estimate rule in k world types) at 2,000 worlds; the true size of a
     size-corrected critical value taken as the largest of 12 cells' simulated 95th percentiles (2,000 worlds each)
  F  the R3 gate's 2% re-mark branch on a replayed reference ladder (app/harvest.Ladder.step_bar, the frozen arithmetic): the share of
     days on which an open lot is marked more than 2% above its entry at the close (driftless synthetic 1-minute GBM, 5-minute bars,
     5 paths per volatility)
  G  CMR's sketch power at the re-check's seen bar (rule-power D's pooled SEs)
Run: OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 nice -n 10 python3 prereg_recheck_power.py   (about a minute)"""
import json, math, os, sys, time
from statistics import NormalDist

import numpy as np
from scipy import stats as SS

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True                # writes no __pycache__ under app/
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..', 'app')))
import harvest as HV                          # noqa: E402  (the frozen ladder arithmetic; read-only import, no edit)

ND = NormalDist()
SEED = 20261224
RNG = np.random.default_rng(SEED)
INTRA = (1461, 1438, 365)                    # S1i 2018-2021, S2 2022-01-01..2025-12-08, S3 (days; date arithmetic)
N_INTRA = 2899

# PREREG.md 2.9 after the re-check (planning values; L2 rebuilds the bar N from the register, BACKFILL and app/registry.py)
FAMILY_N = {
    'F-SLEEVE harvest arms (HV1, HV2, MV1, HVG, CML-F)': 129,       # 37 + 70 planned keys + 22 harvest rows
    'F-SLEEVE CMR (direction inventory added)': 1482,               # 129 + 1,353
    'F-DIST TFB': 109,                                              # 65 + 10 + 6 + 28
    'F-DIST CMQ': 113,                                              # 109 + B3.3's 4 keys
    'F-VOL TFR': 95,                                                # 58 + 8 + 1 + 28
    'F-EXEC TWF': 25,                                               # 18 + 6 + 1
}


# ---------------------------------------------------------------- A: GB-F's kill rule
def binom_pmf(k, n, p): return math.comb(n, k) * p ** k * (1 - p) ** (n - k)


def cp_upper(x, n, conf=.95):
    """one-sided Clopper-Pearson upper bound of a proportion"""
    return 1. if x >= n else float(SS.beta.ppf(conf, x + 1, n - x))


def side_crit(M, a):
    """the smallest k with P(Bin(M, 1/2) >= k) <= a (the larger side tested one-sided at a); None if none"""
    for k in range(0, M + 1):
        if sum(binom_pmf(j, M, .5) for j in range(k, M + 1)) <= a: return k
    return None


def kill_rate(cov, side_rule, n=24, x_kill=None):
    """P(kill) at true coverage cov: the coverage clause (x <= x_kill inside) or the side clause on the misses (symmetric sides)"""
    tot = 0.
    for x in range(0, n + 1):
        px = binom_pmf(x, n, cov); M = n - x
        if x <= x_kill: tot += px; continue
        ps = 0.
        for s in range(0, M + 1):                     # s misses above the band, M - s below
            if side_rule(M, max(s, M - s)): ps += binom_pmf(s, M, .5)
        tot += px * ps
    return tot


def section_a():
    n = 24
    x_kill = max(x for x in range(n + 1) if cp_upper(x, n) < .80)
    old = lambda M, big: M >= 1 and big > 2. / 3. * M
    out = dict(n=n, coverage_clause=f'kill if <= {x_kill} of {n} inside (one-sided 95% Clopper-Pearson upper bound < 0.80)', rules={})
    covs = (.9, .8, .7, .6)
    out['rules']['coverage clause alone'] = {str(c): round(kill_rate(c, lambda M, b: False, n, x_kill), 3) for c in covs}
    out['rules']['first draft: + one side > 2/3 of the misses (no minimum)'] = {str(c): round(kill_rate(c, old, n, x_kill), 3) for c in covs}
    for a, name in ((.05, 'larger side one-sided at 5%'), (.025, 'larger side one-sided at 2.5% (two-sided 5%)')):
        crit = {M: side_crit(M, a) for M in range(6, n + 1)}
        rule = (lambda cr: (lambda M, big: M >= 6 and cr.get(M) is not None and big >= cr[M]))(crit)
        out['rules'][f're-check: + side test with >= 6 misses, {name}'] = {str(c): round(kill_rate(c, rule, n, x_kill), 3) for c in covs}
        out['rules'][f're-check: + side test with >= 6 misses, {name}']['critical_counts'] = {str(M): crit[M] for M in (6, 7, 8, 9, 10, 12)}
    return out


# ---------------------------------------------------------------- B: DSR's t-equivalent
def emax(N):
    g = .5772156649
    return 0. if N <= 1 else (1 - g) * ND.inv_cdf(1 - 1. / N) + g * ND.inv_cdf(1 - 1. / (N * math.e))


def dsr_t(N, n, c=1.):
    """t (= sr sqrt(n)) at which app/trials.py's dsr() reaches 0.95, skew 0, kurtosis 3, var_sr = c^2 / n (c = 1: the 1/n floor)"""
    sr0 = math.sqrt(c * c / n) * emax(N)
    lo, hi = 0., 60.
    for _ in range(80):
        t = (lo + hi) / 2; sr = t / math.sqrt(n)
        v = ND.cdf((sr - sr0) * math.sqrt(n - 1) / math.sqrt(1 + .5 * sr * sr))
        if v >= .95: hi = t
        else: lo = t
    return round(hi, 3)


def section_b():
    out = {}
    for k, N in FAMILY_N.items():
        out[k] = dict(N=N, E_max=round(emax(N), 3), **{f't_DSR c={c:g}': dsr_t(N, N_INTRA, c) for c in (1., 1.5, 2., 3.)})
    out['note'] = 'per-day var_sr = c^2/n; c = 1 is the floor of P 2.8 (lowest possible bar); an annualized var_sr would multiply sr0 by about sqrt(365)'
    return out


# ---------------------------------------------------------------- C: HV1 power at the floor bar
def power_pooled(ir, T, crit, n=400_000):
    T1, T2, T3 = T; e = RNG.standard_normal((3, n))
    t1 = ir / math.sqrt(365) * math.sqrt(T1) + e[0]; t2 = ir / math.sqrt(365) * math.sqrt(T2) + e[1]; t3 = ir / math.sqrt(365) * math.sqrt(T3) + e[2]
    tp = (math.sqrt(T1) * t1 + math.sqrt(T2) * t2) / math.sqrt(T1 + T2)
    return float(((tp >= crit) & (t1 > 0) & (t2 > 0) & (t3 > 0)).mean())


def section_c():
    out = {}
    for c in (1., 2., 3.):
        bar = max(3.8, dsr_t(FAMILY_N['F-SLEEVE harvest arms (HV1, HV2, MV1, HVG, CML-F)'], N_INTRA, c))
        rows = {str(te): round(power_pooled(2. / te, INTRA, bar), 3) for te in (0.5, 0.75, 1.0, 1.25, 1.5, 2.0)}
        lo, hi = 0.1, 6.
        for _ in range(24):
            mid = (lo + hi) / 2
            if power_pooled(2. / mid, INTRA, bar, n=60_000) >= .5: lo = mid
            else: hi = mid
        out[f'c={c:g}'] = dict(bar=round(bar, 3), delta_points=2.0, power_by_te=rows, te_for_50pct=round(lo, 2))
    return out


# ---------------------------------------------------------------- D: in-sample effects needed for a promotable forward record
def section_d():
    yrs = N_INTRA / 365.25
    thr = {'0.05': 1.84, '0.025': 2.04, '0.0125': 2.35}            # power.md 5.2 (sim H): MDE80 IR of the 24-month GST
    hv1m_ir = 2 * thr['0.05']
    out = dict(thresholds_IR=thr,
               HV1_M=dict(slot_alpha=.05, in_sample_IR_needed=round(hv1m_ir, 2), in_sample_t_over_2899_days=round(hv1m_ir * math.sqrt(yrs), 2)))
    for name, s in (('F-VOL add-on (TFR), sigma_rel 0.31', .31), ('F-VOL or F-DIST distinct forecaster, sigma_rel 0.62', .62)):
        g = 2 * thr['0.0125'] * s / math.sqrt(365)
        out[name] = dict(slot_alpha=.0125, in_sample_relative_gain_needed_pct=round(g * 100, 2),
                         note='IR = g / sigma_rel x sqrt(365) (power.md 5.3); planned at half the in-sample gain')
    out['TWF'] = 'per-order record: plan power >= 0.8 at alpha 0.0125 on its per-order DM statistic (no IR threshold)'
    return out


# ---------------------------------------------------------------- E: size checks and size-corrected critical values
def section_e(reps=10_000, W=2000, cells=12):
    p_point = .527                                                  # review-power RA: 2,000 worlds, true size 0.05
    out = dict(p_all_types_pass_point_rule={str(k): round(p_point ** k, 3) for k in (1, 2, 3, 4)})
    for s_true, name in ((0.05, 'exact size 0.05 in every cell'), (0.07, 'size 0.07 at 1.645 in every cell (scale 1.115)')):
        scale = 1. if s_true == .05 else 1.645 / ND.inv_cdf(1 - .07)
        q = np.empty(reps)
        for r in range(reps // 1000):
            z = RNG.standard_normal((1000, cells, W)) * scale
            q[r * 1000:(r + 1) * 1000] = np.quantile(z, .95, axis=2).max(axis=1)
        size = 1 - SS.norm.cdf(q / scale)
        out[name] = dict(crit_mean=round(float(q.mean()), 3), true_size_mean=round(float(size.mean()), 4),
                         true_size_p95=round(float(np.quantile(size, .95)), 4), true_size_max=round(float(size.max()), 4))
    return out


# ---------------------------------------------------------------- F: the R3 gate's 2% branch on a replayed reference ladder
def replay(sigma_d, seed, years=8, fee=.003, k=1., m=2., widen=1., N=20):
    rng = np.random.default_rng(seed)
    days = int(years * 365); mpd = 1440; bpd = 288
    r = rng.standard_normal(days * mpd) * (sigma_d / math.sqrt(mpd))
    px = 30000. * np.exp(np.cumsum(r))
    bars = px.reshape(days * bpd, 5)
    H = bars.max(axis=1); Lo = bars.min(axis=1); C = bars[:, -1]
    dc = C[bpd - 1::bpd]; lr = np.diff(np.log(dc))
    L = HV.Ladder(cash=1e7, fee=fee, nmax=N)
    above = 0; any_open = 0; counted = 0; lots_open = 0
    for d in range(31, days):
        vol = float(np.std(lr[d - 31:d - 1], ddof=1))                # the 30 daily log returns known at the close of day d-1
        b0 = d * bpd
        for b in range(b0, b0 + bpd):
            L.step_bar(b, float(H[b]), float(Lo[b]), float(C[b]), 1e15, vol, True, k, m, widen, n_allowed=N)
        if d < 61: continue                                          # 30 days of trading as a burn-in
        counted += 1; c = float(C[b0 + bpd - 1])
        if L.lots:
            any_open += 1; lots_open += len(L.lots)
            mk = max(c * (1 - fee) / (l['ent'] * (1 + fee)) - 1 for l in L.lots)
            if mk > .02: above += 1
    return dict(days=counted, share_days_open_lot_above_2pct=round(above / counted, 3), share_days_any_open_lot=round(any_open / counted, 3),
                mean_open_lots=round(lots_open / counted, 2), closed_lots=len(L.closed))


def section_f():
    out = dict(setup='driftless 1-minute GBM, flat profile, 5-minute bars (high/low of the minute closes), 8 years; k 1, m 2, widen 1; '
                     'fee 0.30% (0.25% + 0.05% slippage, as R3); N 20; unlimited volume; meta_gate open; mark at the daily close net of '
                     'the fee both ways (as harvest.stats); 30-day burn-in of trading')
    for s in (.025, .04):
        rows = [replay(s, SEED + int(s * 1000) + j) for j in range(1, 6)]
        sh = sorted(r['share_days_open_lot_above_2pct'] for r in rows)
        out[f'sigma_d {s}'] = dict(paths=rows, share_min=sh[0], share_median=sh[len(sh) // 2], share_max=sh[-1])
    return out


# ---------------------------------------------------------------- G: CMR sketch power at the re-check bar
def section_g():
    bar = max(3.8, dsr_t(FAMILY_N['F-SLEEVE CMR (direction inventory added)'], N_INTRA))
    out = dict(bar=bar)
    for fr, se in (('4h', .0407), ('1h', .0724)):                  # rule-power D's pooled SEs
        out[fr] = dict(se_pooled=se, power_at_015=round(1 - ND.cdf(bar - .15 / se), 3))
    return out


if __name__ == '__main__':
    t0 = time.time()
    res = dict(written_utc=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()), seed=SEED,
               A=section_a(), B=section_b(), C=section_c(), D=section_d(), E=section_e(), F=section_f(), G=section_g())
    res['secs'] = round(time.time() - t0, 1)
    p = os.path.join(HERE, 'prereg_recheck_power.json')
    with open(p, 'w', encoding='utf-8') as f: json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))
