"""L2.P, component C2 of batch L2 (PREREG-2 sections 3, 6, 7): the harvest arms HV1, HV2-buy, HV2-soft and MV1 on one power world, and their full rules on
the stored statistics.

One world = one path (PW cell or SR) with C1's compiled ladders (l2_c1_harvest.ladders: rest memory, unlimited volume except on bars without a
trade, the meta_gate open, k, m, widen = 1, 2, 1; 0% + 2 bp a side on every fill; the daily minimum of C1's price levels). Every arm draws its own
worlds (2.8), and every world carries the whole HV family, so Holm uses the companions' own p-values at effect 0. A planted effect is a constant daily
excess of delta / 365 added to the arm's own difference series: it moves every mean by the same amount and changes no variance, so the whole
grid of effects is evaluated from the stored statistics.

The rules (2.8, 6, 7; the critical values and centres are L2.C's):
  HV1   (S-S, S-P; drag) t of mean(x_d) - mu0 <= -max(3.8, t_DSR) x kappa, mu0 the most negative driftless value; Holm over the HV family with the
        p of t / kappa; the means of S1i and S2 and the S3 mean below mu0; S-P's Holm; at least 70% of the 8 cells of the specification
        curve (4 fill rules x start 2018 or 2020, each on its own mu0) on the drag side.
  HV2   (S-U; two-sided) the test must pass against both extremes of mu0 (the t against the extreme on its own side), divided by the kappa
        of the estimate's side (each side has its own corrected critical value: the 2.5th and the 97.5th null percentile), in Holm over
        the HV family; that side repeated in S1i, S2 and S3; the same at the 0.25% fee (the variant trades more than 'gated'), where Holm's family holds both
        HV2 arms at 0.25% and HV1 and MV1 at their primary cost, because section 7 writes the cost rule for buy and soft only (owner's session, second
        check of C2; batch HV does the same); under the tighter screen |t| >= 3.0 x kappa as well. Power is computed for the arm ahead and for
        'gated' ahead on each of the six imposed gate states.
  MV1   (S-U, S-P; 'different') two one-sided 2.5% tests beyond +-1 point a year (p = 2 x the smaller one) in Holm over the HV family and over
        {HV1, MV1}; that side in S1i, S2 and S3. Its centre is C1's (0 where both ladders are identical on every driftless world).
A world in which an arm has no test (no variance, or for HV2 a gate that never closes in a window) is a world without a pass."""
import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np
import l2_c1_worlds as W, l2_c1_stats as S, l2_c1_harvest as HV, l2_c2_worlds as P
from lib_stats import DUST, VAR_MIN

ALPHA = .05; PT = 365 * 100.; YR = math.sqrt(365.); MARGIN = 1. / PT; T_TIGHT = 3.   # daily mean -> points a year; MV1's margin as a daily mean
PRE = HV.PRE; NG = len(HV.GATES); D2020 = W.day_no('2020-01-01')
FEE25 = .0025                                                                  # 2.6: the declared taker fee on both sides, on top of the 2 bp a side
GRID_PT = (0., .25, .5, 1., 1.5, 2., 2.5, 3., 4., 5., 6., 8., 10., 12., 16., 20., 30., 40., 60., 100., 200.)      # effects in points a year; delta* = 2
DELTA = 2.
COLS = ('mean', 'se', 'S1i', 'S2', 'S3_2.5', 'S3_4.0', 'from_2020', 'sd', 'days_S1i', 'days_S2', 'days_S3_2.5', 'days_S3_4.0', 'days_that_matter_S1i', 'days_that_matter_S2')
DAYS = 'worlds with at least {} days in each window on which the difference is at least 2e-5 of the sleeve'      # L2.C's name of the reading of kappa (HV.MATTER: one cent on 500 USD)
FILL4 = ('p05', 'p10', 'p15', 'bp1')
ARMS = ('HV1', 'HV2-buy', 'HV2-soft', 'MV1')

def plan(arm):
    """(ladders, statistics) of a world of `arm`. A ladder: (fill rule, size, role, gate state, 0.25% fee?). A statistic: (name, fill, size, gate, match,
    0.25% fee?, ladder a, ladder b): hv1 = X_a, hv2 = X_a - X_b (daily match; XB: bar match), mv1 = R_a - R_b"""
    lad = [('p05', 1000, 'open', -1, False)]; st = [('hv1', 'p05', 1000, -1, m, False, 0, -1) for m in ('day', 'bar')]
    def gates(fee, o):
        for g in range(NG):
            a = len(lad); lad.extend([('p05', 1000, 'gated', g, fee), ('p05', 1000, 'soft', g, fee)])
            for m in ('day',) if fee else ('day', 'bar'): st.extend([('hv2_buy', 'p05', 1000, g, m, fee, o, a), ('hv2_soft', 'p05', 1000, g, m, fee, a + 1, a)])
    gates(False, 0); lad.append(('p05', 1000, 'floor05', -1, False)); st.append(('mv1', 'p05', 1000, -1, 'raw', False, len(lad) - 1, 0))
    if arm == 'HV1':
        for f, s in [(f, 1000) for f in FILL4[1:]] + [('p05', 85), ('p05', 250)]: st.append(('hv1', f, s, -1, 'day', False, len(lad), -1)); lad.append((f, s, 'open', -1, False))
    if arm in ('HV2-buy', 'HV2-soft'): o = len(lad); lad.append(('p05', 1000, 'open', -1, True)); gates(True, o)
    return lad, st

EPS = {f[0]: (f[1], f[2]) for f in HV.FILLS}

def setup(lad, nd, closed):
    J = len(lad); share = np.ones((J, nd)); budget, eps, fee, floor = (np.empty(J) for _ in range(4)); rest = np.empty(J, np.bool_)
    for j, (f, s, role, g, hi) in enumerate(lad):
        budget[j] = s / 2.; eps[j], rest[j] = EPS[f]; fee[j] = HV.COST + (FEE25 if hi else 0.); floor[j] = .005 if role == 'floor05' else (2 * FEE25 + .003 if hi else .003)
        if g >= 0: share[j, PRE:] = np.where(closed[g], .25 if role == 'soft' else 0., 1.)
    return share, budget, eps, floor, np.zeros(J, np.int64), rest, fee

def world(arm, wtype, cell, w, mn, scored=None, sr=None):
    """the statistics of one power world, (statistics, COLS), and the closed days per gate state in S1i, S2 and the two S3 segments (2.5%, 4.0%).
    mn: the minimum order per day of the main span (its last value is held through the synthetic S3: L2 reads no price of S3)"""
    nm = len(mn); H, L, C, ok, dc = P.harvest_path(arm, wtype, cell, w, PRE, nm, sr); nd = PRE + nm + P.N33; lad, st = plan(arm); closed = HV.gate_states(P.rng(arm, wtype, P.GATE, cell, w), nm + P.N33)
    share, budget, eps, floor, nfix, rest, fee = setup(lad, nd, closed); J = len(lad); R, X, XB, E = (np.empty((J, nd)) for _ in range(4)); NL = np.empty((J, nd), np.int64); TR = np.empty((J, nd), np.int64)
    HV.ladders(H, L, C, ok, 0, nd, HV.vol30(dc), np.r_[np.full(PRE, mn[0]), mn, np.full(P.N33, mn[-1])], share, budget, eps, floor, nfix, rest, fee, HV.HALF, R, X, XB, E, NL, TR)
    e = PRE + nm; ns = scored or W.NS; a = e - ns; n1 = W.N1 if scored is None else ns // 2; b20 = a + (D2020 - W.D2018 if scored is None else ns // 4); s3 = [slice(e, e + P.N3), slice(e + P.N3, e + P.N33)]; s3 = s3 if P.s3_order(w)[0] == 0 else s3[::-1]; out = np.empty((len(st), len(COLS)))
    for i, (k, f, s, g, mt, hi, p, q) in enumerate(st):
        Y = R if mt == 'raw' else (X if mt == 'day' else XB); y = Y[p].copy() if q < 0 else Y[p] - Y[q]; y[np.abs(y) < DUST] = 0.; z = y[a:e]; v = S.hac(z); t = [y[x] for x in s3]
        out[i] = z.mean(), math.sqrt(v / len(z)) if v > VAR_MIN else 0., z[:n1].mean(), z[n1:].mean(), t[0].mean(), t[1].mean(), y[b20:e].mean(), z.std(ddof=1), np.count_nonzero(z[:n1]), np.count_nonzero(z[n1:]), np.count_nonzero(t[0]), np.count_nonzero(t[1]), np.count_nonzero(np.abs(z[:n1]) >= HV.MATTER), np.count_nonzero(np.abs(z[n1:]) >= HV.MATTER)
    c = closed[:, nm - ns:]; cl = np.c_[c[:, :n1].sum(1), c[:, n1:ns].sum(1), *[c[:, ns + x.start - e:ns + x.stop - e].sum(1) for x in s3]]
    return out, cl

# ------------------------------------------------------------------ L2.C's inputs of the rules
class Centres:
    """the centres (daily means) and factors kappa that the harvest rules use, from L2C.json. bar: HV1's seen bar max(3.8, t_DSR)"""
    def __init__(self, c1, bar, tight=False):
        self.z = c1['zero_skill_extremes_pts_yr']; self.m = c1['matched_statistics']; self.bar = float(bar); self.tight = bool(tight); self.complete = bool(c1['matched_statistics_complete'])
    def mu(self, name, fill='p05', size=1000, match='day'):
        q = self.z[f'{name}|{fill}|{size}|{match}']; return float(q['centre_most_negative']) / PT, float(q['centre_least_negative']) / PT
    def kappa(self, name, match='day', days=0, larger=False):
        """HV1: the drag side's factor. HV2: (the lower side's, the upper side's); the factor of the estimate's side is used (owner's session on the check of C2; batch
        HV does the same). larger: the reading with the larger one on both sides, as L2.C's program screen has it. days: L2.C's reading over the worlds
        with at least so many days that matter"""
        q = self.m[f'{name}|{match}']; q = q['readings_not_registered'][DAYS.format(days)] if days else q
        return float(q['kappa_low']) if name == 'hv1' else (float(q['kappa']),) * 2 if larger else (float(q['kappa_low']), float(q['kappa_high']))

def of_side(kappa, t): return np.where(np.asarray(t) > 0, kappa[1], kappa[0])
def two_sided(mean, se, lo, hi, kappa, valid):
    """HV2: (t against the extreme of mu0 on the estimate's own side, 0 between the two; its two-sided p at t / kappa, kappa = (lower side, upper side); the side)"""
    q = np.where(se > 0, se, 1.); a = (mean - hi) / q; b = (mean - lo) / q; t = np.where(a > 0, a, np.where(b < 0, b, 0.)); t = np.where(valid & (se > 0), t, 0.); return t, np.where(t == 0., 1., np.minimum(1., 2 * S.p_upper(np.abs(t) / of_side(kappa, t)))), np.sign(t)

def beyond_margin(mean, se, lo, hi):
    """MV1: (its two-sided 'different' p, the side): two one-sided tests beyond +-1 point a year, against both extremes of its centre"""
    q = np.where(se > 0, se, 1.); up = (mean - hi - MARGIN) / q; dn = (mean - lo + MARGIN) / q; pu = S.p_upper(up); pd = S.p_upper(-dn); p = np.minimum(1., 2 * np.minimum(pu, pd)); ok = se > 0; return np.where(ok, p, 1.), np.where(ok, np.where(pu <= pd, 1., -1.), 0.)

class Evaluator:
    """the HV family's rules on the stored worlds of one arm in one world cell. X: (worlds, statistics, COLS); cl: (worlds, gate states, 4)"""
    def __init__(self, arm, X, cl, cen):
        self.arm = arm; self.X = X; self.cl = cl; self.c = cen; self.st = plan(arm)[1]; self.n = len(X); self.ix = {s[:6]: i for i, s in enumerate(self.st)}
    def g(self, name, fill='p05', size=1000, gate=-1, match='day', fee=False): return self.X[:, self.ix[(name, fill, size, gate, match, fee)]]
    def valid(self, name, gate, x, days=0): return (x[:, 1] > 0) & (self.cl[:, gate, :2] > 0).all(1) & (x[:, 12:14].min(1) >= days)

    def companions(self, gate, match, skip, days=0, larger=False):
        """the other members' p at effect 0: HV1's drag p, HV2's two-sided p at this gate state (each with its kappa), MV1's 'different' p. days, larger: the
        readings for the HV2 arms"""
        c = self.c; p = {}
        if skip != 'HV1': x = self.g('hv1', match=match); mu = c.mu('hv1', match=match)[0]; p['HV1'] = np.where(x[:, 1] > 0, S.p_upper(-(x[:, 0] - mu) / np.where(x[:, 1] > 0, x[:, 1], 1.) / c.kappa('hv1', match)), 1.)
        for a, nm in (('HV2-buy', 'hv2_buy'), ('HV2-soft', 'hv2_soft')):
            if skip != a: x = self.g(nm, gate=gate, match=match); p[a] = two_sided(x[:, 0], x[:, 1], *c.mu(nm, match=match), c.kappa(nm, match, days, larger), self.valid(nm, gate, x, days))[1]
        if skip != 'MV1': x = self.g('mv1', match='raw'); p['MV1'] = beyond_margin(x[:, 0], x[:, 1], *c.mu('mv1', match='raw'))[0]
        return p

    def hv1(self, d, gate, fam, match='day', parts=False):
        """passes (worlds, 2: S3 at sigma-bar 2.5%, 4.0%) with a drag of d points a year planted"""
        c = self.c; k = c.kappa('hv1', match); mu = c.mu('hv1', match=match)[0]; x = self.g('hv1', match=match); s = d / PT; has = x[:, 1] > 0; t = np.where(has, (x[:, 0] - s - mu) / np.where(has, x[:, 1], 1.), 0.); p = np.where(has, S.p_upper(-t / k), 1.); q = self.companions(gate, match, 'HV1')
        fw = S.holm_rows(np.column_stack([p] + [q[a] for a in fam if a != 'HV1']))[:, 0] <= ALPHA; sp = S.holm_rows(np.column_stack([p, q['MV1']]))[:, 0] <= ALPHA if 'MV1' in fam else p <= ALPHA
        w = (x[:, 2] - s < mu) & (x[:, 3] - s < mu); curve = np.column_stack([self.g('hv1', f)[:, j] - s < c.mu('hv1', f)[0] for f in FILL4 for j in (0, 6)]).mean(1) >= .70 if self.arm == 'HV1' and match == 'day' else np.ones(self.n, bool)
        b = has & (t <= -c.bar * k); s3 = np.column_stack([x[:, 4] - s < mu, x[:, 5] - s < mu]); ok = (b & fw & sp & w & curve)[:, None] & s3
        return (ok, dict(bar=b, holm=fw, s_p=sp, windows=w, spec_curve=curve, s3=s3)) if parts else ok

    def hv2(self, arm, d, sign, gate, fam, match='day', days=0, cost_rule=True, larger=False, parts=False):
        """passes with an effect of sign x d points a year planted on `arm`. days: the reading with a floor on the days that matter, for both HV2 arms and
        their kappa; larger: the reading with the larger kappa on both sides. The cost rule at the 0.25% fee is centred on the zero-skill mean at the primary cost (owner's session,
        second check of C1); its Holm family (q2) takes the other HV2 arm at 0.25% too, HV1 and MV1 at the primary cost (owner's session, second check of C2)"""
        c = self.c; nm = 'hv2_buy' if arm == 'HV2-buy' else 'hv2_soft'; k = c.kappa(nm, match, days, larger); mu = c.mu(nm, match=match); s = sign * d / PT; q = self.companions(gate, match, arm, days, larger)
        def crit(x, q):
            t, p, side = two_sided(x[:, 0] + s, x[:, 1], *mu, k, self.valid(nm, gate, x, days)); r = S.holm_rows(np.column_stack([p] + [q[a] for a in fam if a != arm]))[:, 0] <= ALPHA; ctr = mu[1] if sign > 0 else mu[0]
            w = (sign * (x[:, 2] + s - ctr) > 0) & (sign * (x[:, 3] + s - ctr) > 0); s3 = np.column_stack([(sign * (x[:, j] + s - ctr) > 0) | (x[:, j + 6] == 0) for j in (4, 5)]); return r & (side == sign) & (~np.bool_(c.tight) | (np.abs(t) >= T_TIGHT * of_side(k, t))), w, s3
        r, w, s3 = crit(self.g(nm, gate=gate, match=match), q); cost = np.ones((self.n, 2), bool)
        if cost_rule and match == 'day' and (nm, 'p05', 1000, gate, 'day', True) in self.ix:
            o = 'hv2_soft' if arm == 'HV2-buy' else 'hv2_buy'; oa = 'HV2-soft' if arm == 'HV2-buy' else 'HV2-buy'; y = self.g(o, gate=gate, fee=True); q2 = dict(q); q2[oa] = two_sided(y[:, 0], y[:, 1], *c.mu(o), c.kappa(o, days=days, larger=larger), self.valid(o, gate, y, days))[1]; r2, w2, s2 = crit(self.g(nm, gate=gate, fee=True), q2); cost = (r2 & w2)[:, None] & s2
        ok = (r & w)[:, None] & s3 & cost; return (ok, dict(test=r, windows=w, s3=s3, cost_rule=cost)) if parts else ok

    def mv1(self, d, sign, gate, fam, parts=False):
        """passes of 'different' with sign x d points a year planted"""
        x = self.g('mv1', match='raw'); mu = self.c.mu('mv1', match='raw'); s = sign * d / PT; p, side = beyond_margin(x[:, 0] + s, x[:, 1], *mu); q = self.companions(gate, 'day', 'MV1'); r = S.holm_rows(np.column_stack([p] + [q[a] for a in fam if a != 'MV1']))[:, 0] <= ALPHA
        sp = S.holm_rows(np.column_stack([p, q['HV1']]))[:, 0] <= ALPHA; ctr = mu[1] if sign > 0 else mu[0]; w = (sign * (x[:, 2] + s - ctr) > 0) & (sign * (x[:, 3] + s - ctr) > 0); s3 = np.column_stack([sign * (x[:, j] + s - ctr) > 0 for j in (4, 5)])
        q = np.where(x[:, 1] > 0, x[:, 1], 1.); tight = ~np.bool_(self.c.tight) | ((sign * (x[:, 0] + s - ctr) - MARGIN) / q >= T_TIGHT); ok = (r & sp & (side == sign) & w & tight)[:, None] & s3; return (ok, dict(holm=r, s_p=sp, windows=w, s3=s3)) if parts else ok

    def mv1_equivalent(self, d, sign):
        """MV1's equivalence claim (TOST at +-1 point a year, two one-sided 5% tests, outside Holm) at a true difference of sign x d"""
        x = self.g('mv1', match='raw'); lo, hi = self.c.mu('mv1', match='raw'); m = x[:, 0] + sign * d / PT; cv = S.cv(.95); return (m - lo + MARGIN - cv * x[:, 1] >= 0) & (m - hi - MARGIN + cv * x[:, 1] <= 0)

    def passes(self, arm, d, sign, gate, fam, **kw):
        if arm == 'HV1': return self.hv1(d, gate, fam, **kw)
        return self.mv1(d, sign, gate, fam) if arm == 'MV1' else self.hv2(arm, d, sign, gate, fam, **kw)

SIGNS = {'HV1': (-1,), 'HV2-buy': (1, -1), 'HV2-soft': (1, -1), 'MV1': (1, -1)}
def fam_of(mv1): return ARMS if mv1 else ARMS[:3]

# ------------------------------------------------------------------ lot arithmetic on price levels
def lot_table(mn):
    """per account size and window: the lot count N of a sleeve at its starting value (min(20, floor(value / (minimum x 1.02)))), and the share of days
    on which 'soft''s lot is at least 90% of the full lot (the merge rule of section 7). Aggregates only"""
    a = len(mn) - W.NS; win = dict(S1i=slice(a, a + W.N1), S2=slice(a + W.N1, len(mn)), both=slice(a, len(mn))); out = []
    for size in (85, 250, 1000):
        v = size / 2.; N = W.n_lots(v, mn); full = np.where(N > 0, v / np.maximum(N, 1), np.nan); soft = np.where(full * .25 < mn * 1.02, np.minimum(full, mn * 1.02), full * .25)
        for k, s in win.items(): n = N[s]; r = (soft[s] / full[s])[n > 0]; out.append(dict(size_usd=size, window=k, days=len(n), lots_min=int(n.min()), lots_p10=float(np.quantile(n, .1)), lots_median=float(np.median(n)), lots_max=int(n.max()), share_days_without_a_lot=float((n == 0).mean()), share_days_soft_lot_90pct=float((r >= .9).mean()) if len(r) else None))
    return out
