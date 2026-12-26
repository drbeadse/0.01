#!/usr/bin/env python3
"""research_V0.12 PREREG-2 drafting aid: power of the screen rules written in PREREG.md section 2.8, on synthetic iid normal data.

Written 2026-12-22, after the V0.11 results were seen. It reads NO market data and NO V0.11 outcome: every input is a round number fixed
below or a window length in days (date arithmetic). It registers nothing and selects no arm; it only prices the rules of PREREG-2 so that
the owner can see what each rule can detect. The binding power numbers are computed in batch L2 on synthetic worlds with each arm's own
structure (PREREG.md section 3, L2.P), before any outcome is read.

Sections of the output (prereg_rule_power.json):
  A  power of the money-type screen rules (mean daily difference, iid normal, annualized IR) on three spans
  B  HV1: power at its effect of interest (2 points a year at the sleeve) as a function of the sleeve's tracking error
  C  CMQ: power of a forecast arm, DM t ~ g sqrt(n / DE) / kappa, under this file's pooled rule, with a design effect DE
  D  CMR: an order-of-magnitude sketch of the counter-move resolution arms, from the W0 numbers printed in design/tf28.md 8.4-8.5
  E  DSR at the V0.12 family N: the t that DSR >= 0.95 needs (app/trials.py formula, re-implemented, skew 0, kurtosis 3, var_sr = 1/n)
Run: OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 nice -n 10 python3 prereg_rule_power.py   (a few seconds)"""
import json, math, os, time
from statistics import NormalDist

import numpy as np

ND = NormalDist()
RNG = np.random.default_rng(20261222)
DRAWS = 400_000
Z = dict(one=ND.inv_cdf(.95), holm2=ND.inv_cdf(1 - .05 / 2), holm3=ND.inv_cdf(1 - .05 / 3), seen=3.8)

SPANS = {  # days per window (date arithmetic): first window, second window, S3 (kill-only, sign)
    'core S1 2014-2021 + S2': (2922, 1438, 365),
    'harvest S1h 2016-2021 + S2': (2192, 1438, 365),
    'intraday S1i 2018-2021 + S2': (1461, 1438, 365),
}
IRS = [0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0]


def window_t(ir_ann, days, e):
    """t of a window's mean daily difference: N(d sqrt(T), 1) with d the daily IR"""
    return ir_ann / math.sqrt(365.) * math.sqrt(days) + e


def rule_power(ir, T1, T2, T3, rule, n=DRAWS):
    e = RNG.standard_normal((3, n))
    t1, t2, t3 = window_t(ir, T1, e[0]), window_t(ir, T2, e[1]), window_t(ir, T3, e[2])
    tp = (math.sqrt(T1) * t1 + math.sqrt(T2) * t2) / math.sqrt(T1 + T2)          # pooled t over the first two windows
    signs = (t1 > 0) & (t2 > 0) & (t3 > 0)                                         # per-window sign kill and the S3 kill (V0.11's S3 rule)
    if rule == 'V11 (t >= 3.8 in each window)': ok = (t1 >= 3.8) & (t2 >= 3.8) & (t3 > 0)
    elif rule == 'screen, 1 arm (pooled z >= 1.645)': ok = (tp >= Z['one']) & signs
    elif rule == 'screen, Holm over 3 (pooled z >= 2.128)': ok = (tp >= Z['holm3']) & signs
    elif rule == 'seen (pooled t >= 3.8)': ok = (tp >= Z['seen']) & signs
    else: raise KeyError(rule)
    return float(ok.mean())


RULES = ['V11 (t >= 3.8 in each window)', 'screen, 1 arm (pooled z >= 1.645)', 'screen, Holm over 3 (pooled z >= 2.128)', 'seen (pooled t >= 3.8)']


def ir_at(target, T1, T2, T3, rule):
    lo, hi = 0.0, 8.0
    for _ in range(26):
        mid = (lo + hi) / 2
        if rule_power(mid, T1, T2, T3, rule, n=60_000) >= target: hi = mid
        else: lo = mid
    return round(hi, 2)


def section_a():
    out = {}
    for span, (T1, T2, T3) in SPANS.items():
        tab = {}
        for rule in RULES:
            tab[rule] = dict(power={str(ir): round(rule_power(ir, T1, T2, T3, rule), 3) for ir in IRS},
                             ir50=ir_at(.5, T1, T2, T3, rule), ir80=ir_at(.8, T1, T2, T3, rule))
        out[span] = tab
    return out


def section_b():
    """HV1: delta* = 2 points a year at the sleeve; IR = 2 / TE (TE = annualized SD of x_d in points a year); seen rule, harvest span"""
    T1, T2, T3 = SPANS['harvest S1h 2016-2021 + S2']
    rows = {}
    for te in (1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 10.0):
        ir = 2.0 / te
        rows[str(te)] = dict(ir=round(ir, 3), seen=round(rule_power(ir, T1, T2, T3, 'seen (pooled t >= 3.8)'), 3),
                             screen_1arm=round(rule_power(ir, T1, T2, T3, 'screen, 1 arm (pooled z >= 1.645)'), 3))
    return dict(delta_points=2.0, rows=rows, te_for_50pct_seen=round(2.0 / ir_at(.5, T1, T2, T3, 'seen (pooled t >= 3.8)'), 2))


def section_c():
    """CMQ: per-candle loss differential with relative gain g and dispersion kappa (SD of the per-candle differential over the mean loss),
    so the DM t of a window is g sqrt(n / DE) / kappa. Rule: pooled S1i + S2 one-sided Holm over 2 arms (z >= 1.960), sign kill in S1i,
    S2 and S3. n = complete candles per window from design/tf28_counts.json (one phase; pooling phases can only add, tf28.md 8.2)."""
    cand = {'4h': (8766, 8628, 2190), '1d': (1461, 1438, 365), '1w': (208, 205, 51)}
    out = {}
    for fr, (n1, n2, n3) in cand.items():
        for kappa in (0.3, 0.5, 0.8):
            for de in (1, 4, 8):
                key = f'{fr} kappa {kappa} DE {de}'
                g = 0.03
                e = RNG.standard_normal((3, 200_000))
                t1 = g * math.sqrt(n1 / de) / kappa + e[0]; t2 = g * math.sqrt(n2 / de) / kappa + e[1]; t3 = g * math.sqrt(n3 / de) / kappa + e[2]
                tp = (math.sqrt(n1) * t1 + math.sqrt(n2) * t2) / math.sqrt(n1 + n2)
                out[key] = round(float(((tp >= Z['holm2']) & (t1 > 0) & (t2 > 0) & (t3 > 0)).mean()), 3)
    return dict(g=0.03, rule='pooled one-sided Holm over 2 (z >= 1.960) + sign kills', power=out)


def section_d():
    """CMR order-of-magnitude sketch. Per event y has SD about 1 (standardized by the remaining-time sigma). Events per window = candles x
    1/2 (one trend state) x the W0 reach rate of 0.5% (tf28.md 8.4: 1h 0.302, 4h 0.577). Clustering: the W0 episode-cluster design effect
    of a between-state rate difference (tf28.md 8.5: 1h 55, 4h 8.3), used as a stand-in for the design effect of y. Family critical value:
    6 one-sided arms, Bonferroni 2.394 (conservative) and the W0 9-frame max-t 2.125 (optimistic, tf28.md 8.1); and the seen bar 3.8,
    which PREREG.md CMR applies to every arm (a conditional direction statement, tf28.md 9). delta* = 0.15. Sign kills ignored here."""
    rows = {}
    for fr, cand, reach, de in (('1h', (35064, 34512), .302, 55.0), ('4h', (8766, 8628), .577, 8.3)):
        ev = [c * .5 * reach for c in cand]
        neff = [x / de for x in ev]
        se_pool = 1 / math.sqrt(sum(neff))
        for name, c in (('bonferroni 6', ND.inv_cdf(1 - .05 / 6)), ('W0 max-t', 2.125), ('seen 3.8', 3.8)):
            mde80 = (c + ND.inv_cdf(.8)) * se_pool
            pw = 1 - ND.cdf(c - .15 / se_pool)
            rows[f'{fr} {name}'] = dict(events_per_window=[round(x) for x in ev], n_eff_per_window=[round(x) for x in neff],
                                        se_pooled=round(se_pool, 4), mde80=round(mde80, 3), power_at_015=round(pw, 3))
    return dict(delta=0.15, note='stand-in design effects; the 1d|T12 arms have too few weekly-trend episodes to sketch; L2 computes all',
                rows=rows)


def dsr_t(N, n):
    """t (= sr sqrt(n)) at which app/trials.py's dsr() reaches 0.95, with skew 0, kurtosis 3, var_sr = 1/n"""
    g = .5772156649
    em = 0. if N <= 1 else (1 - g) * ND.inv_cdf(1 - 1. / N) + g * ND.inv_cdf(1 - 1. / (N * math.e))
    sr0 = em / math.sqrt(n)
    lo, hi = 0., 10.
    for _ in range(60):
        t = (lo + hi) / 2; sr = t / math.sqrt(n)
        v = ND.cdf((sr - sr0) * math.sqrt(n - 1) / math.sqrt(1 + .5 * sr * sr))
        if v >= .95: hi = t
        else: lo = t
    return round(hi, 3)


def section_e():
    """DSR's t-equivalent on a grid of N (the V0.12 family N are in PREREG.md 2.9) and of n (days of the pooled screen spans)"""
    out = {}
    for N in (2, 3, 4, 11, 18, 19, 33, 37, 47, 54, 58, 63, 65, 68, 70, 77, 97, 100, 102, 150, 567):
        out[str(N)] = dict(t_n1438=dsr_t(N, 1438), t_n2899=dsr_t(N, 2899), t_n3630=dsr_t(N, 3630), t_n4360=dsr_t(N, 4360))
    return out


if __name__ == '__main__':
    t0 = time.time()
    res = dict(written_utc=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()), seed=20261222, draws=DRAWS, critical=Z,
               A=section_a(), B=section_b(), C=section_c(), D=section_d(), E=section_e())
    res['secs'] = round(time.time() - t0, 1)
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'prereg_rule_power.json')
    with open(p, 'w', encoding='utf-8') as f: json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))
