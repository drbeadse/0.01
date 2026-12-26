#!/usr/bin/env python3
"""research_V0.12 PREREG-2, review round 1: the numbers the fixes rest on, from synthetic draws and arithmetic only.

Written 2026-12-22, after the V0.11 results were seen and after two adversarial reviews of the PREREG-2 draft. It reads NO market data,
NO V0.11 outcome and NO forward-vault day: every input is a round number fixed below, a window length in days (date arithmetic), or a
rule constant of the bot's code (`app/harvest.py`, `app/hvgate.py`, `app/minmove.py`). It registers nothing and selects no arm.

Sections of the output (prereg_review_power.json; "review-power X" in PREREG.md):
  RA  acceptance probability of a size check (exact binomial): bound 0.05 + 2 MC SE vs the point-estimate rule, by world count
  RB  neighbour support (F6) under the null: share of a member's null false passes that F6 keeps, by neighbour correlation
  RC  trend episodes per state per window on synthetic daily random walks: T20 (daily) and T12 (weekly), driftless and with drift
  RD  CMQ power with the members 4h|T20 and 12h|T20 (Holm over 2, sign kills), times P(both states measured in both windows) from RC
  RE  DSR's t-equivalent at this file's family N after the review (app/trials.py formula as in prereg_rule_power.py, var_sr = 1/n)
  RF  the two-window conjunction at a per-window critical value of 2.1 (G-TF's max-t) vs the pooled one-arm screen, intraday span
  RG  HV1 power by tracking error under the seen bar max(3.8, DSR t at N), intraday span (the harvest scored from 2018)
  RH  HV2 power: two-sided Holm over 3 or 4 on the intraday span (IR at 50% / 80%)
  RI  lot arithmetic: N = min(20, floor(sleeve / (cexmin x 1.02))) and the softened lot / full lot by price and sleeve size
  RJ  the move-policy floor: the daily volatility under which the harvest target floor binds, and its annualized value
  RK  TWF: fills in a 730-day box at the fill rate implied by R3's record (arithmetic)
Run: OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 nice -n 10 python3 prereg_review_power.py   (under a minute)"""
import json, math, os, sys, time
from statistics import NormalDist

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prereg_rule_power import dsr_t          # noqa: E402  (same formula, same conventions)

ND = NormalDist()
RNG = np.random.default_rng(20261223)
INTRA = (1461, 1438, 365)                    # S1i 2018-2021, S2 2022-01-01..2025-12-08, S3 (days; date arithmetic)


def binom_cdf(k, n, p):
    """P(X <= k), X ~ Bin(n, p), exact in log space"""
    if k < 0: return 0.
    if k >= n: return 1.
    lp, lq = math.log(p), math.log1p(-p); s = 0.
    for i in range(0, k + 1):
        s += math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq)
    return min(1., s)


def section_ra():
    out = {}
    for W in (200, 1000, 2000, 4000):
        se = math.sqrt(.05 * .95 / W); bound = .05 + 2 * se
        k_bound = math.floor(bound * W + 1e-9); k_point = math.floor(.05 * W + 1e-9)
        row = dict(bound=round(bound, 4), accept_k_bound=k_bound, accept_k_point=k_point, p_accept_bound={}, p_accept_point={})
        for f in (.03, .04, .045, .05, .06, .07, .08, .10):
            row['p_accept_bound'][str(f)] = round(binom_cdf(k_bound, W, f), 3)
            row['p_accept_point'][str(f)] = round(binom_cdf(k_point, W, f), 3)
        out[str(W)] = row
    return out


def section_rb(n=4_000_000):
    """member t and nearest-neighbour t bivariate normal with correlation rho, both null. A member passes at c (one-sided); F6 keeps
    the pass if the neighbour's point estimate has the same sign and its t is not below -1.645. Output: kept share of null passes."""
    out = {}
    for c in (2.125, 1.960):
        row = {}
        for rho in (0.3, 0.5, 0.8, 0.86, 0.9, 0.95, 0.98):
            z1 = RNG.standard_normal(n); z2 = rho * z1 + math.sqrt(1 - rho * rho) * RNG.standard_normal(n)
            p = z1 >= c; kept = p & (z2 > 0) & (z2 >= -1.645)
            row[str(rho)] = round(float(kept.sum() / max(1, p.sum())), 3)
        out[f'c {c}'] = row
    return out


def episodes(states):
    """number of maximal runs per state value (+1, -1) in a 1-d array of states"""
    s = np.asarray(states); ch = np.flatnonzero(np.diff(s) != 0) + 1
    starts = np.concatenate([[0], ch]); vals = s[starts]
    return int((vals > 0).sum()), int((vals < 0).sum())


def section_rc(draws=2000):
    """daily log returns N(mu, 0.035^2) (a round BTC-level daily SD; the driftless case is scale-free). T20(d) = sign(lnC(d-1) - lnC(d-21));
    T12(w) = sign(lnC(w-1) - lnC(w-13)) on weekly closes. Windows: 1,461 and 1,438 days; 208 and 205 weeks (A-3). Output per case:
    median episodes of the rarer state in each window, P(min over states and windows < 30)."""
    out = {}
    for mu_ann in (0.0, 0.40):
        mu = mu_ann / 365.
        for name, lens, step, look in (('T20', (1461, 1438), 1, 20), ('T12', (208, 205), 7, 12)):
            mins, med1 = [], []
            for _ in range(draws):
                mm = []
                for L in lens:
                    nd = (L + look + 2) * step
                    lc = np.cumsum(RNG.normal(mu, .035, nd))
                    c = lc[::step] if step > 1 else lc
                    st = np.sign(c[look:-1] - c[:-look - 1])[:L]
                    st[st == 0] = 1
                    up, dn = episodes(st); mm += [up, dn]
                mins.append(min(mm)); med1.append(mm[0])
            mins = np.array(mins)
            out[f'{name} drift {mu_ann:.0%}'] = dict(median_min_state_window=int(np.median(mins)), median_up_S1i=int(np.median(med1)),
                                                    p_min_below_30=round(float((mins < 30).mean()), 3), draws=draws)
    return out


def section_rd(p_meas_t20):
    """CMQ: DM t ~ g sqrt(n / DE) / kappa per window; pooled one-sided Holm over 2 (z >= 1.960) with sign kills in S1i, S2 and S3,
    times P(measured) (both states >= 30 episodes in both windows, RC). n: complete candles per window (A-3); 1d|T12 shown for reference."""
    cand = {'4h|T20': (8766, 8628, 2190), '12h|T20': (2922, 2876, 730), '1d|T12 (reference)': (1461, 1438, 365)}
    out = {}
    for fr, (n1, n2, n3) in cand.items():
        pm = p_meas_t20 if 'T20' in fr else 0.0
        for kappa in (0.3, 0.5, 0.8):
            for de in (1, 4, 8):
                e = RNG.standard_normal((3, 200_000)); g = .03
                t1 = g * math.sqrt(n1 / de) / kappa + e[0]; t2 = g * math.sqrt(n2 / de) / kappa + e[1]; t3 = g * math.sqrt(n3 / de) / kappa + e[2]
                tp = (math.sqrt(n1) * t1 + math.sqrt(n2) * t2) / math.sqrt(n1 + n2)
                pw = float(((tp >= ND.inv_cdf(1 - .05 / 2)) & (t1 > 0) & (t2 > 0) & (t3 > 0)).mean())
                out[f'{fr} kappa {kappa} DE {de}'] = round(pw * pm, 3)
    return dict(g=0.03, p_measured_T20=p_meas_t20, power=out)


FAMILY_N = {  # PREREG.md 2.9 after the review (planning values; L2 rebuilds the exact N from the register, BACKFILL and app/registry.py)
    'F-SLEEVE harvest arms (HV1, HV2, MV1, HVG, CML-F)': 116,
    'F-SLEEVE CMR (direction inventory added)': 1469,
    'F-DIST TFB': 107,
    'F-DIST CMQ': 111,
    'F-VOL TFR': 94,
    'F-EXEC TWF': 25,
}


def section_re():
    return {k: dict(N=N, t_n2899=dsr_t(N, 2899), t_n1438=dsr_t(N, 1438)) for k, N in FAMILY_N.items()}


def power_pooled(ir, T, crit, n=400_000, conj=None):
    T1, T2, T3 = T; e = RNG.standard_normal((3, n))
    t1 = ir / math.sqrt(365) * math.sqrt(T1) + e[0]; t2 = ir / math.sqrt(365) * math.sqrt(T2) + e[1]; t3 = ir / math.sqrt(365) * math.sqrt(T3) + e[2]
    if conj is not None: ok = (t1 >= conj) & (t2 >= conj) & (t3 > 0)
    else:
        tp = (math.sqrt(T1) * t1 + math.sqrt(T2) * t2) / math.sqrt(T1 + T2); ok = (tp >= crit) & (t1 > 0) & (t2 > 0) & (t3 > 0)
    return float(ok.mean())


def ir_at(target, T, crit=None, conj=None):
    lo, hi = 0., 8.
    for _ in range(24):
        mid = (lo + hi) / 2
        if power_pooled(mid, T, crit, n=60_000, conj=conj) >= target: hi = mid
        else: lo = mid
    return round(hi, 2)


def section_rf():
    return {'conjunction, t >= 2.1 in each window': dict(ir50=ir_at(.5, INTRA, conj=2.1), ir80=ir_at(.8, INTRA, conj=2.1)),
            'conjunction, t >= 3.8 in each window (V0.11)': dict(ir50=ir_at(.5, INTRA, conj=3.8), ir80=ir_at(.8, INTRA, conj=3.8)),
            'pooled one-arm screen, z >= 1.645': dict(ir50=ir_at(.5, INTRA, crit=ND.inv_cdf(.95)), ir80=ir_at(.8, INTRA, crit=ND.inv_cdf(.95)))}


def section_rg():
    bar = max(3.8, dsr_t(FAMILY_N['F-SLEEVE harvest arms (HV1, HV2, MV1, HVG, CML-F)'], 2899))
    rows = {}
    for te in (0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0):
        rows[str(te)] = round(power_pooled(2.0 / te, INTRA, bar), 3)
    lo, hi = 0.2, 6.
    for _ in range(24):
        mid = (lo + hi) / 2
        if power_pooled(2.0 / mid, INTRA, bar, n=60_000) >= .5: lo = mid
        else: hi = mid
    return dict(bar=round(bar, 3), delta_points=2.0, power_by_te=rows, te_for_50pct=round(lo, 2))


def section_rh():
    out = {}
    for m in (3, 4):
        crit = ND.inv_cdf(1 - .05 / (2 * m))        # two-sided Holm, first step
        out[f'Holm over {m}, two-sided (z >= {crit:.3f})'] = dict(ir50=ir_at(.5, INTRA, crit=crit), ir80=ir_at(.8, INTRA, crit=crit))
    return out


def section_ri():
    out = {}
    for sleeve in (42.5, 125., 500.):
        row = {}
        for px in (10_000, 20_000, 30_000, 40_000, 60_000, 80_000, 100_000, 126_000):
            mn = max(10., .00026 * px); N = max(0, min(20, int(sleeve / (mn * 1.02))))
            full = sleeve / N if N else 0.; soft = min(full, max(full * .25, mn * 1.02)) if N else 0.
            row[str(px)] = dict(cexmin=round(mn, 2), N=N, full_lot=round(full, 2), soft_lot=round(soft, 2), soft_over_full=round(soft / full, 3) if full else None)
        out[f'sleeve {sleeve}'] = row
    return out


def section_rj():
    out = {}
    for name, floor in (('stage 0 at 0% fee (0.3%)', .003), ('policy (0.5%)', .005), ('stage 0 at 0.25% fee (0.8%)', .008)):
        v = floor / 2.                               # m = 2 (harvest_walk's choice; out/B4 B4.2)
        out[name] = dict(daily_sd_below=round(v * 100, 3), annualized_pct=round(v * math.sqrt(365) * 100, 2))
    return out


def section_rk():
    days_record = 1773                               # 2022-01-01..2026-11-08 (R3's record; app/harvest.py docstring)
    fills = 2 * 246                                  # 246 closed lots: a buy and a sell each (open lots ignored)
    rate = fills / days_record
    return dict(fills_per_day_at_N20=round(rate, 3), fills_in_730_days=round(rate * 730), needed_for_50pct='120-270 (hyp.md C3)')


if __name__ == '__main__':
    t0 = time.time()
    rc = section_rc()
    p_meas = round(1 - rc['T20 drift 0%']['p_min_below_30'], 3)
    res = dict(written_utc=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()), seed=20261223,
               RA=section_ra(), RB=section_rb(), RC=rc, RD=section_rd(p_meas), RE=section_re(), RF=section_rf(),
               RG=section_rg(), RH=section_rh(), RI=section_ri(), RJ=section_rj(), RK=section_rk())
    res['secs'] = round(time.time() - t0, 1)
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'prereg_review_power.json')
    with open(p, 'w', encoding='utf-8') as f: json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))
