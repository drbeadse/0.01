"""L2.C, component C1 of batch L2 (PREREG-2 sections 3, 2.7, 2.8): the test procedures and gates evaluated on the stored statistics of all worlds,
the matched-twin tables (null pass rates, size-corrected critical values, zero-skill means), the arm-level program calibration and the
contamination discount. Nothing here draws a minute path; every number is a function of the checkpoint files."""
import math, os, sys, warnings

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np
from numba import njit
import l2_c1_worlds as W, l2_c1_stats as S, l2_c1_harvest as HV, l2_c1_frames as F

ALPHA = .05; F5_SHARE = .75; T_AGAINST = -1.645; T_TIGHT = 3.; Z95 = 1.6448536269514722                               # 2.7 F5 and F6 write -1.645
GRID = (0., .25, .5, .75, 1., 1.25, 1.5, 2., 3., 4., 6., 8.)                    # effects in multiples of delta*
SPEC = dict(CMQ=dict(labels=('CMQ-4h', 'CMQ-12h'), unit=.03, joint='maxt', bar=None),
            CMR=dict(labels=('CMR-1h R-up', 'CMR-1h F-down', 'CMR-4h R-up', 'CMR-4h F-down'), unit=.15, joint='maxt', bar='CMR'),
            TFR=dict(labels=tuple(f'TFR-{x}' for x in ('1h', '2h', '4h', '12h', '1d')), unit=.045, joint='pooled', bar=None),
            TFB=dict(labels=('TFB-2h', 'TFB-12h'), unit=1. - 1. / 1.01, joint='maxt', bar='TFB'))      # TFB: the PID as good as R53, seen from the 1% margin
NEIGH = dict(CMQ=((1,), (0,)), CMR=((2,), (3,), (0,), (1,)), TFR=((1,), (0, 2), (1, 3), (2, 4), (3,)), TFB=((1,), (0,)))  # nearest nesting neighbours in the family (F6)
DELTA_UNIT = dict(CMQ='relative pinball gain g', CMR='sigma_rem', TFR='relative QLIKE gain', TFB='relative IS gain over 1.01 x R53')

def _mu(x, cells):
    """the mean of each statistic over the null worlds of its cell, broadcast back to the worlds"""
    out = np.empty_like(x)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', RuntimeWarning)                        # a window or phase that the family does not have is NaN in every world
        for c in np.unique(cells): m = cells == c; out[m] = np.nanmean(x[m], 0)
    return out

PHASES = dict(CMQ=(4, 12), CMR=(12, 12, 4, 4), TFR=(24,) * 5, TFB=(2, 12))      # phases per member (hourly; CMR 1h: five-minute phases)

def finite(what, x, positive=False):
    """stop on a value that is not finite (or, for a variance, not positive): a NaN in the pooled resampled statistics of one world makes the critical
    value NaN, every comparison false and the FWER 0, so the study would accept a joint procedure without an error (check of C1, 2026-12-23)"""
    x = np.asarray(x); bad = ~np.isfinite(x) | (x <= 0. if positive else np.zeros(x.shape, bool))
    if bad.any(): raise ValueError(f"{what}: {int(bad.sum())} of {x.size} values are not finite{' or not positive' if positive else ''} (first at {tuple(int(i) for i in np.argwhere(bad)[0])})")

def quad(v, g): return np.maximum((1 - g) ** 2 * v[..., 0] + 2 * g * (1 - g) * v[..., 1] + g * g * v[..., 2], 0.)

class Family:
    """a frame family's statistics in all worlds of one world type at every effect. A = the stacked checkpoint arrays (worlds first); cells = the cell
    of each world; s3 = the sigma-bar index of its S3 segment; centred: subtract the cell's null mean (CMQ, TFR, TFB as registered; CMR as
    a reading beside the registered uncentred statistic; centred=False for CMQ is a reading: the statistic that the in-sample run computes). base = the arrays the centring is taken from (HW's noise worlds use the null's)."""
    def __init__(self, fam, A, cells, s3, centred=True, base=None):
        self.fam = fam; self.sp = SPEC[fam]; self.J = len(self.sp['labels']); self.n = len(cells); self.s3 = np.asarray(s3); cells = np.asarray(cells); c3 = cells * 2 + self.s3; g = lambda k: A[f'{fam}_{k}']; b = (lambda k: base[f'{fam}_{k}']) if base else g; self.C = g('C'); self.z = g('z'); self.block = g('block')
        if fam == 'CMR':
            m = g('m'); mu = _mu(b('m'), cells); mu[:, :, 3] = _mu(b('m')[:, :, 3], c3); ph = g('ph'); mp = _mu(b('ph')[..., 0], cells); self.null_mean = m[:, :, 0]
            self.m = m - mu if centred else m; self.v = g('v'); self.phm = ph[..., 0] - mp if centred else ph[..., 0]; self.phv = ph[..., 1]; self.x = g('x').copy(); self.ep = A['CMQ_ep'][:, 0]
            if centred: self.x[:, :, 0] -= _mu(b('x')[:, :, 0], cells)
        else:
            m = g('m'); mu = _mu(b('m')[:, :, 0], cells); mu[:, :, 3] = _mu(b('m')[:, :, 0, 3], c3); on = 1. if centred else 0.; mu *= on; self.null_mean = m[:, :, 0, 0]; self.md = m[:, :, 0] - mu; self.mL = m[:, :, 1]; self.v = g('v'); ph = g('ph'); self.phd = ph[..., 0] - on * _mu(b('ph')[..., 0], cells); self.phL = ph[..., 1]; self.phv = ph[..., 2:]
            if fam == 'CMQ': self.ep = A['CMQ_ep'][:, 0]
            if fam == 'TFB': self.cond = A['TFB_cond']
            if not centred and fam != 'CMQ': raise ValueError('only CMQ and CMR have an uncentred reading')
            if fam == 'TFR': self.b = A['TFR_b']; self.mub = _mu(b('b')[:, :, 0], cells); self.mud = mu[:, :, 0]
        self.check(g('m'), g('ph'))

    def check(self, m, ph):
        """every input that a rate rests on is finite and every variance positive. A window mean may be undefined where a family has no such window
        (S1e) or a world no event in it: the gate is then false; such means are counted in `undefined` (S1i, S2, S3)"""
        f = self.fam; sm = m[:, :, 0] if f == 'CMR' else m[:, :, :, 0]; v = self.v if f == 'CMR' else self.v[..., [0, 2]]; finite(f'{f}: screen means', sm); finite(f'{f}: fixed-b variances', v, True); finite(f'{f}: covariances', self.C); finite(f'{f}: bootstrap variances', np.einsum('wjj->wj', self.C), True); finite(f'{f}: resampled means', self.z)
        for j, k in enumerate(PHASES[f][:self.J]): finite(f'{f}: phase means of member {j}', ph[:, j, :k, 0]); finite(f'{f}: phase variances of member {j}', ph[:, j, :k, 1 if f == 'CMR' else 2], True)
        if f == 'CMR': finite('CMR: basis points and sigma_rem', self.x)
        if f == 'TFR': finite('TFR: the arm against its own base', self.b)
        if f == 'TFB': finite("TFB: B7.5's conditions", self.cond); finite('TFB: S1e means', m[:, :, :, 4])
        w = m[:, :, 1:4] if f == 'CMR' else m[:, :, 0, 1:4]; self.undefined = int((~np.isfinite(w)).sum())

    def at(self, d):
        """the statistics at effect d (CMR: a shift in sigma_rem on the predicted side; else a relative improvement): dict of arrays, claimed side positive"""
        J = self.J
        if self.fam == 'CMR':
            s = F.CMR_SIDE; o = np.outer(s, s); M = self.m * s[None, :, None] + d; sb = np.sqrt(np.einsum('wjj->wj', self.C)); V = self.C * o; return self.checked(dict(M=M, se=np.sqrt(self.v), sb=sb, Z=self.z * s / sb, V=V, phm=self.phm * s[None, :, None] + d, phs=np.sqrt(self.phv), d=d))
        g = d; M = (1 - g) * self.md + g * self.mL; C = self.C; V = (1 - g) ** 2 * C[:, :J, :J] + g * (1 - g) * (C[:, :J, J:] + C[:, J:, :J]) + g * g * C[:, J:, J:]; sb = np.sqrt(np.einsum('wjj->wj', V))
        return self.checked(dict(M=M, se=np.sqrt(quad(self.v, g)), sb=sb, Z=((1 - g) * self.z[:, :J] + g * self.z[:, J:]) / sb, V=V, phm=(1 - g) * self.phd + g * self.phL, phs=np.sqrt(quad(self.phv, g)), d=d))

    def checked(self, s):
        """the statistics at one effect: finite, with positive standard errors (a planted effect changes the variances of a forecast member)"""
        q = f"{self.fam} at effect {s['d']:g}: "; finite(q + 'means', s['M'][:, :, 0]); finite(q + 'fixed-b standard errors', s['se'], True); finite(q + 'bootstrap standard errors', s['sb'], True); finite(q + 'resampled statistics', s['Z']); finite(q + 'covariances', s['V']); m = np.isfinite(s['phm']); finite(q + 'phase standard errors', s['phs'][m], True); return s

    # ---- the family tests under warp speed: the critical values and p-values come from the pooled resampled statistics of the world type
    def tests(self, s):
        T = s['M'][:, :, 0] / s['sb']; Z = s['Z']; n, J = T.shape; rej = {}
        # max-t with the step-down for the member list
        o = np.argsort(-T, 1); r = np.zeros((n, J), bool); act = np.ones((n, J), bool); live = np.ones(n, bool); cache = {}
        for k in range(J):
            key = act @ (1 << np.arange(J)); c = np.empty(n)
            for q in np.unique(key):
                if q not in cache: cache[q] = float(np.quantile(Z[:, [(q >> j) & 1 == 1 for j in range(J)]].max(1), 1 - ALPHA))
                c[key == q] = cache[q]
            j = o[:, k]; hit = live & (T[np.arange(n), j] >= c); r[hit, j[hit]] = True; act[np.arange(n), j] = False; live = hit
        rej['maxt'] = r; crit = cache[(1 << J) - 1]
        rej['holm'] = S.holm_rows(Family.pvalues(T, Z)) <= ALPHA
        R = s['V'] / (s['sb'][:, :, None] * s['sb'][:, None, :]); den = np.sqrt(R.sum((1, 2))); tp = T.sum(1) / den; zp = Z.sum(1) / den; cp = float(np.quantile(zp, 1 - ALPHA)); rej['pooled'] = np.repeat((tp >= cp)[:, None], J, 1)
        rej['any_holm'] = rej['holm'].any(1); return rej, dict(maxt_crit=crit, pooled_crit=cp), T, tp

    @staticmethod
    def pvalues(T, Z):
        """the bootstrap p-values under warp speed: each member's statistics against its pooled resampled statistics"""
        n, J = T.shape; p = np.empty((n, J))
        for j in range(J): q = np.sort(Z[:, j]); p[:, j] = (1 + n - np.searchsorted(q, T[:, j], 'left')) / (n + 1.)
        return p

    def support(self, s):
        """F6 per member: a nearest neighbour with the claimed sign and none with t < -1.645 against it"""
        M = s['M'][:, :, 0]; t = M / s['se']; out = np.empty(M.shape, bool)
        for j, nb in enumerate(NEIGH[self.fam]): out[:, j] = (M[:, nb] > 0).any(1) & (t[:, nb] >= T_AGAINST).all(1)
        return out

    def conditions(self, s):
        """the parts of the gate beside the family test, {name: (worlds, members)}"""
        M = s['M']; t = M[:, :, 0] / s['se']; c = dict(windows=(M[:, :, 1] > 0) & (M[:, :, 2] > 0), s3=M[:, :, 3] > 0, neighbour=self.support(s)); ok = np.isfinite(s['phm']); cv95 = S.cv(.95)
        with np.errstate(invalid='ignore'): c['phases'] = ((s['phm'] > 0).sum(2) >= F5_SHARE * ok.sum(2)) & ~((s['phm'] / s['phs'] < T_AGAINST) & ok).any(2)
        if self.fam == 'CMQ': c['hurdle'] = M[:, :, 0] / self.mL[:, :, 0] >= .02; c['episodes'] = np.repeat((self.ep >= 30)[:, None], self.J, 1)
        if self.fam == 'CMR':
            bp = self.x[:, :, 0] * F.CMR_SIDE + s['d'] * self.x[:, :, 1] * 1e4; c['hurdle'] = (M[:, :, 0] >= .10) & (bp >= 2 * (2. + HV.HALF * 1e4)); c['episodes'] = np.repeat((self.ep >= 30)[:, None], self.J, 1)
        if self.fam == 'TFR':
            g = s['d']; u = self.b; m = (u[:, :, 0] - self.mub) - g * (u[:, :, 1] + self.mud); v = np.maximum(u[:, :, 3] - 2 * g * u[:, :, 4] + g * g * u[:, :, 5], 0.); c['own_base'] = m + cv95 * np.sqrt(v) <= .01 * u[:, :, 2]
            x = np.ones_like(c['own_base']); x[:, 4] = -s['phm'][:, 4, 0] + cv95 * s['phs'][:, 4, 0] <= .01 * self.phL[:, 4, 0]; c['1d_offset0'] = x
        if self.fam == 'TFB':
            q = self.cond; c['s1e'] = M[:, :, 4] > 0; k = (q[..., 0] <= .22) & (q[..., 1] <= .25) & (q[..., 2] > .05) & (q[..., 3] - cv95 * q[..., 4] >= .78) & (q[..., 3] + cv95 * q[..., 4] <= .82); c['b75_conditions'] = k.all(2)
        return c, t

def study(f, bars, planted=False):
    """rates of one Family over the effect grid. The conditions of B7.5 (P(miss after miss), LR_ind, coverage) are applied at the null and taken as met
    under a plant (its registered delta*: independence and coverage planted correct). Rows: one per effect"""
    rows = []; unit = f.sp['unit']; bar = bars.get(f.sp['bar']) if f.sp['bar'] else None
    for k in ((0.,) if planted else GRID):
        s = f.at(k * unit); rej, cr, T, tp = f.tests(s); c, t = f.conditions(s); base = np.ones((f.n, f.J), bool); r = dict(effect=k, delta=k * unit, maxt_crit=cr['maxt_crit'], pooled_crit=cr['pooled_crit'], worlds=f.n)
        for name, x in c.items():
            if name == 'b75_conditions' and (k > 0 or planted): r[f'cond_{name}'] = 1.; continue
            r[f'cond_{name}'] = float(x.mean()); base &= x
        for p in ('maxt', 'holm', 'pooled'):
            a = rej[p]; full = a & base; r[f'bare_{p}'], r[f'bare_{p}_se'] = S.rate(a.any(1)); r[f'full_{p}'], r[f'full_{p}_se'] = S.rate(full.any(1)); r[f'bare_member_{p}'] = a.mean(0).tolist(); r[f'full_member_{p}'] = full.mean(0).tolist(); r[f'full_all_{p}'] = float(full.all(1).mean())
            for i in (0, 1): m = f.s3 == i; r[f'full_{p}_s3_{i}'] = float(full[m].any(1).mean()) if m.any() else math.nan; r[f'full_member_{p}_s3_{i}'] = full[m].mean(0).tolist() if m.any() else None
            if bar: g = full & (t >= bar); r[f'bar_{p}'], r[f'bar_{p}_se'] = S.rate(g.any(1)); r[f'bar_member_{p}'] = g.mean(0).tolist()
            else: g = full & (t >= T_TIGHT); r[f't3_{p}'], r[f't3_{p}_se'] = S.rate(g.any(1)); r[f't3_member_{p}'] = g.mean(0).tolist()       # the unseen families under the tighter screen
        h = rej['maxt'] if f.sp['joint'] == 'maxt' else (T >= Z95); r['f6_keep'] = float(c['neighbour'][h].mean()) if h.any() else math.nan; r['f6_keep_n'] = int(h.sum()); rows.append(r)
    return rows

def single_tests(fs):
    """the size of each member's own one-sided 5% test at effect 0, per world type, beside Holm's rates, and the factor kappa = corrected / nominal
    critical value (never below 1) that brings it to its level in the worst world type (owner's session on the check of C1, 2026-12-23:
    consequence (e), TFR and TFB; computed for every family). fs = {world type: Family}. Two forms of the single test: 'bootstrap', the test
    that Holm runs on (T = mean / bootstrap SE against the pooled resampled statistics), whose kappa is the one asked for, and 'fixed-b', the t
    of the seen bar. kappa_holm_level: the same factor at Holm's first step, 5% / members. holm_*_scaled: Holm on the bootstrap tests
    with each member's critical values scaled by its worst kappa: what the proposal for a section 16 entry would give. Printed only: the
    registered procedure (primary()) binds and nothing else reads these. Returns (rows, {member: worst kappa})"""
    q_ = lambda x, a: float(np.quantile(x, 1 - a)); cv95 = S.cv(.95); D = {}; rows = []
    for ty, f in fs.items():
        s = f.at(0.); rej, _, T, _ = f.tests(s); c, t = f.conditions(s); base = np.logical_and.reduce(list(c.values())); p = f.pvalues(T, s['Z']); D[ty] = (f, T, s['Z'], t, base, rej, p)
    J = next(iter(fs.values())).J; lab = next(iter(fs.values())).sp['labels']; kap = {}
    for j in range(J):
        for ty, (f, T, Z, t, base, rej, p) in D.items():
            r = dict(member=lab[j], world_type=ty, worlds=f.n); r['size_single_bootstrap'], r['size_single_bootstrap_se'] = S.rate(p[:, j] <= ALPHA); a, b = q_(Z[:, j], ALPHA), q_(T[:, j], ALPHA); u, v = q_(Z[:, j], ALPHA / J), q_(T[:, j], ALPHA / J); r.update(critical_nominal=a, critical_corrected=b, kappa=max(1., b / a), kappa_holm_level=max(1., v / u))
            r['size_single_fixed_b'], r['size_single_fixed_b_se'] = S.rate(t[:, j] >= cv95); r['kappa_fixed_b'] = max(1., q_(t[:, j], ALPHA) / cv95); r['holm_member_bare'] = float(rej['holm'][:, j].mean()); r['holm_member_full'] = float((rej['holm'] & base)[:, j].mean()); rows.append(r)
        w = max((r for r in rows if r['member'] == lab[j]), key=lambda r: r['kappa']); kap[lab[j]] = dict(kappa=w['kappa'], worst_world_type=w['world_type'], kappa_fixed_b=max(r['kappa_fixed_b'] for r in rows if r['member'] == lab[j]), kappa_holm_level=max(r['kappa_holm_level'] for r in rows if r['member'] == lab[j]))
    k = np.array([kap[x]['kappa'] for x in lab])
    for ty, (f, T, Z, t, base, rej, p) in D.items():
        h = S.holm_rows(f.pvalues(T / k, Z)) <= ALPHA; r = dict(member='any', world_type=ty, worlds=f.n, size_single_bootstrap=float((p <= ALPHA).any(1).mean()), size_single_fixed_b=float((t >= cv95).any(1).mean()))
        for nm, x in (('holm_bare_fwer', rej['holm']), ('holm_full_fwer', rej['holm'] & base), ('holm_bare_fwer_scaled', h), ('holm_full_fwer_scaled', h & base)): r[nm], r[nm + '_se'] = S.rate(x.any(1))
        rows.append(r)
    return rows, kap

def interp(xs, ys, level):
    """the smallest effect at which the power reaches `level` (linear between grid points); None when the grid does not reach it"""
    for i in range(1, len(xs)):
        if ys[i] >= level > ys[i - 1]: return xs[i - 1] + (level - ys[i - 1]) / (ys[i] - ys[i - 1]) * (xs[i] - xs[i - 1])
    return xs[0] if ys[0] >= level else None

def arm_corr(parts):
    """the mean correlation of the harvest arms' null means over cells (list of (worlds, arms)); an arm whose statistic never varies has no
    correlation: 0 with every other arm (independence is Holm's worst case). Returns (matrix, the constant arms)"""
    J = parts[0].shape[1]; const = [j for j in range(J) if any(x[:, j].std() == 0. for x in parts)]; live = [j for j in range(J) if j not in const]; K = np.eye(J); K[np.ix_(live, live)] = np.mean([np.corrcoef(x[:, live].T).reshape(len(live), len(live)) for x in parts], 0); return K, const

def member_corr(C, J):
    """the members' mean bootstrap correlation of the null differentials (natural sign), from the stacked covariances of one family"""
    V = C[:, :J, :J]; sb = np.sqrt(np.einsum('wjj->wj', V)); return (V / (sb[:, :, None] * sb[:, None, :])).mean(0)

def f6_normal(rho, n_nb, T=2.125):
    """F6's keep rate of a null pass at T for equicorrelated normals (2.7 F6's review-power RB, one or two neighbours), on a fixed grid of quantiles: for
    one neighbour exact integration, for two neighbours their conditional independence given the member is assumed"""
    from scipy.stats import norm
    x = norm.ppf(norm.cdf(T) + (np.arange(2000) + .5) / 2000 * norm.sf(T)); s = math.sqrt(max(1 - rho * rho, 1e-12)); up = norm.sf(-rho * x / s); bad = norm.cdf((T_AGAINST - rho * x) / s)
    return float(up.mean()) if n_nb == 1 else float(((1 - bad) ** 2 - np.maximum(1 - up - bad, 0.) ** 2).mean())

def primary(fam, null_rows):
    """2.7 F4, D-D6-14: the joint statistic is primary only if the FWER point estimate is <= 0.05 in every world type, of the bare family test and of the
    full gate; null_rows = {world type: (rows at effect 0, complete)}"""
    j = SPEC[fam]['joint']; ok = all(c and r[f'bare_{j}'] <= ALPHA and r[f'full_{j}'] <= ALPHA for r, c in null_rows.values()); return (j if ok else 'holm'), ok

# ------------------------------------------------------------------ the matched statistics
def order_ci(x, q):
    """a 95% interval of the q quantile from order statistics (binomial, normal approximation)"""
    x = np.sort(x); n = len(x); h = 1.96 * math.sqrt(n * q * (1 - q)); a = int(np.clip(math.floor(n * q - h), 0, n - 1)); b = int(np.clip(math.ceil(n * q + h), 0, n - 1)); return float(x[a]), float(x[b])

MIN_DAYS = (10, 30, 60)                                                        # differing days per window: the conditional readings of the critical values
MATTER_DAYS = (30, 60)                                                         # the same with days on which the difference is at least 2e-5 of the sleeve (HV.MATTER, one cent on 500 USD): the first is what will be proposed for HV2 (owner's session, second check of C1)
FLOORS = tuple((f'{n}_days', 3, n, f'worlds with at least {n} differing days in each window') for n in MIN_DAYS) + tuple((f'{n}_days_that_matter', 5, n, f'worlds with at least {n} days in each window on which the difference is at least 2e-5 of the sleeve') for n in MATTER_DAYS)      # (column suffix, first column of the day counts in STATS, days, name)
NO_DIFF = 'no difference'                                                      # a driftless cell in which a statistic is zero in every world (MV1, D-V12-L2-18 (d))
SETS = ('all worlds, t = 0 for a world without a test', 'worlds with a test: at least one differing day in each window')

class Extreme:
    """the most extreme quantiles over the cells and gate states, never less extreme than nominal, with the place and the number of worlds of each"""
    def __init__(self, nom): self.nom = nom; self.low = -nom; self.high = nom; self.at_low = self.at_high = None; self.fewest = None; self.empty = 0
    def add(self, q, n, at):
        if q is None: self.empty += 1; return
        self.fewest = n if self.fewest is None else min(self.fewest, n)
        if q[0] < self.low: self.low = q[0]; self.at_low = dict(at, worlds=n)
        if q[1] > self.high: self.high = q[1]; self.at_high = dict(at, worlds=n)
    def out(self): return dict(corrected_low=self.low, corrected_high=self.high, kappa_low=-self.low / self.nom, kappa_high=self.high / self.nom, kappa=max(-self.low, self.high) / self.nom, where_low=self.at_low, where_high=self.at_high, fewest_worlds_of_a_cell_state=self.fewest, cell_states_without_such_a_world=self.empty)

def harvest_tables(res, need):
    """res = {cell: (stats (worlds, statistics, HV.STATS), lots (worlds, ladders, HV.LOTS), closed days (worlds, gate states, 2))}. Returns (mu0
    rows, critical-value rows, TE rows, binding values, the centres, the values at 85 and 250 USD).

    The binding values are those at 1,000 USD, the account that decides, with N by element 9 (n_rule 'value'). The last item holds the same rule's
    values at 85 and 250 USD for both lot-count rules, each on its own centres (keys statistic|n_rule|size|match): readings for the readouts.

    The critical value that binds (owner's session on D-V12-L2-18, readings 5 and 6, 2026-12-23): per cell and gate state the more extreme of two
    quantiles, then the most extreme over the cells and gate states, never less extreme than nominal:
      (1) over all worlds, with t = 0 for a world without a test: its series has no variance (L2-11) or, for HV2, the gate never closes in a
          window (section 7, 'Not applicable'). A world with a variance but without a differing day in one window keeps its t here (this can only
          make the quantile more extreme than a 0 would) and does not belong to (2);
      (2) over the worlds that have a test: a variance, a gate that closes in both windows, and at least one differing day in each window.
    No floor on the number of worlds behind (2): the number is printed. Beside them, readings only: the same quantiles over the worlds with at
    least MIN_DAYS differing days in each window, and over those with at least MATTER_DAYS days in each window on which the difference is at
    least one cent on the 500 USD sleeve: many worlds of HV2 differ on many days by an amount without meaning (consequence (a)).

    The centres: mu0 per driftless cell. A cell in which the statistic is zero in every world is printed as 'no difference' and does not enter
    the extremes (owner's session on consequence (d)); a statistic without a difference in every driftless cell (two identical ladders)
    has the centre 0. `mu0_twin_pays`: the mean if the daily matched twin paid the 2 bp on its own rebalancing trades (a reading: the registered
    twin is a return formula without a fill)."""
    lad, st = HV.plan(True); lad2, st2 = HV.plan(False); pt = 365 * 100.; mu = {}; mrows = []; nod = {}
    full = lambda c: c in res and len(res[c][0]) >= need; state = lambda g: dict(gate_closed_share=HV.GATES[g][0] if g >= 0 else None, gate_episode_days=HV.GATES[g][1] if g >= 0 else None)
    for i, s in enumerate(st):
        name, f, size, g, mt, a, b = s; v = {}
        if name.startswith('te_'): continue
        for c in W.DRIFTLESS:
            if c in res: x = res[c][0][:, i]; tw = res[c][1][:, a, 2] - (res[c][1][:, b, 2] if b >= 0 else 0.); v[c] = dict(m=float(x[:, 0].mean()), se=float(x[:, 0].std(ddof=1) / math.sqrt(len(x))), te=float(x[:, 2].mean()), n=len(x), diff=int((x[:, 3:5].sum(1) > 0).sum()), big=[int((x[:, 5:7].min(1) >= n).sum()) for n in MATTER_DAYS], n0=float(res[c][1][:, a, 3].mean()), n0b=float(res[c][1][:, b, 3].mean()) if b >= 0 else None, twin=float(tw.mean()) * HV.FILLS[f][3] if mt == 'day' else None)
        if not v: continue
        d = [q['m'] for q in v.values() if q['diff']]; lo, hi = (min(d), max(d)) if d else (0., 0.); k = (name, f, size, mt); mu[(name, f, size, g, mt)] = (lo, hi) if d else None; nod.setdefault(k, []).extend(dict(cell=c, **state(g)) for c, q in v.items() if not q['diff'])
        fr, nr = HV.rules(f); r = dict(statistic=name, match=mt, fill_rule=fr, n_rule=nr, cost_bp_a_side=HV.FILLS[f][3] * 1e4, size_usd=size, **state(g), mu0_most_negative_pts_yr=lo * pt if d else NO_DIFF, mu0_least_negative_pts_yr=hi * pt if d else NO_DIFF, complete=all(full(c) for c in W.DRIFTLESS))
        for c, q in v.items(): z = lambda x: x if q['diff'] else NO_DIFF; r[f'mu0_cell{c}_pts_yr'] = z(q['m'] * pt); r[f'mu0_cell{c}_se'] = z(q['se'] * pt); r[f'te_cell{c}_pts_yr'] = z(q['te'] * math.sqrt(365) * 100); r[f'worlds_differing_cell{c}'] = q['diff']; r[f'mu0_twin_pays_cell{c}_pts_yr'] = z((q['m'] + q['twin']) * pt) if q['twin'] is not None else None
        for c, q in v.items(): r[f'share_days_N0_cell{c}'] = q['n0']; r[f'share_days_N0_comparator_cell{c}'] = q['n0b']; r.update({f'worlds_{n}_days_that_matter_cell{c}': x for n, x in zip(MATTER_DAYS, q['big'])})
        r['worlds_per_cell'] = min(q['n'] for q in v.values()); mrows.append(r)
    ext = {}
    for (name, f, size, g, mt), x in mu.items():                                   # HV2: the extremes over the gate states too
        k = (name, f, size, mt); ext.setdefault(k, None)
        if x: a = ext[k] or x; ext[k] = (min(a[0], x[0]), max(a[1], x[1]))
    cv95 = S.cv(.95); cv975 = S.cv(.975); crow = []; kap = {}; read = {}
    for i2, s in enumerate(st2):
        name, f, size, g, mt, a, b = s; i1 = st.index(next(x for x in st if x[:5] == s[:5])); one = name == 'hv1'; nom, lv = (cv95, .05) if one else (cv975, .025); lo, hi = ext.get((name, f, size, mt)) or (0., 0.)
        for c in range(len(W.CELLS)):
            if c not in res: continue
            X = res[c][0][:, i1 if c in W.DRIFTLESS else i2]; se = X[:, 1]; k = (name, f, size, mt); fr, nr = HV.rules(f); var = se > 0.; app = np.ones(len(X), bool) if g < 0 else (res[c][2][:, g] > 0).all(1); test = var & app; days = X[:, 3:5].min(1); q1 = np.where(test, se, 1.); has = test & (days >= 1)
            tl = np.where(test, (X[:, 0] - lo) / q1, 0.); th = np.where(test, (X[:, 0] - hi) / q1, 0.); at = dict(cell=c, **state(g))
            if not (np.isfinite(tl).all() and np.isfinite(th).all()): raise RuntimeError(f'a t of {name} {mt} in cell {c} is not finite')
            r = dict(statistic=name, match=mt, size_usd=size, n_rule=nr, **state(g), cell=c, sigma_day=W.CELLS[c]['sigma'], mu_yr=W.CELLS[c]['mu'], profile=W.CELLS[c]['profile'], worlds=len(X), worlds_with_a_test=int(has.sum()), complete=len(X) >= need, worlds_no_variance=int((~var).sum()), worlds_gate_open_in_a_window=int((~app).sum()), differing_days_per_window_median=float(np.median(days)), days_that_matter_per_window_median=float(np.median(X[:, 5:7].min(1))), test='one-sided 5% per side' if one else 'two-sided 5%', nominal=nom)
            def ends(m):
                """(low, high quantile, on which series each) over the worlds m; None without a world"""
                if not m.any(): return None
                if one: return float(np.quantile(tl[m], lv)), float(np.quantile(th[m], 1 - lv)), tl[m], th[m]
                a_, b_ = (float(np.quantile(x[m], lv)) for x in (tl, th)); c_, d_ = (float(np.quantile(x[m], 1 - lv)) for x in (tl, th)); return min(a_, b_), max(c_, d_), (tl if a_ < b_ else th)[m], (th if d_ > c_ else tl)[m]
            rate = (lambda x, m, low: float((x[m] <= -nom).mean() if low else (x[m] >= nom).mean())) if one else (lambda x, m, low: float((np.abs(x[m]) >= nom).mean()))
            ks = kap.setdefault(k, dict(nominal=nom, cells=set(), sets=[Extreme(nom), Extreme(nom)])); qs = []
            if len(X) >= need: ks['cells'].add(c)
            for x, m, sfx in zip(ks['sets'], (np.ones(len(X), bool), has), ('', '_tested')):
                q = ends(m); x.add(q, int(m.sum()), at); qs += [q] if q else []
                r[f'pass_low{sfx}'], r[f'pass_high{sfx}'] = (rate(tl, m, True), rate(th, m, False)) if q else (None, None); r[f'q_low{sfx}'], r[f'q_high{sfx}'] = q[:2] if q else (None, None); r[f'q_low{sfx}_ci'], r[f'q_high{sfx}_ci'] = (order_ci(q[2], lv), order_ci(q[3], 1 - lv)) if q else (None, None)
            r['q_low_more_extreme'] = min(q[0] for q in qs); r['q_high_more_extreme'] = max(q[1] for q in qs)
            for sfx, col, n, _ in FLOORS:
                m = test & (X[:, col:col + 2].min(1) >= n); q = ends(m); r[f'worlds_{sfx}'] = int(m.sum()); r[f'q_low_{sfx}'], r[f'q_high_{sfx}'] = q[:2] if q else (None, None); o = read.setdefault((*k, sfx), [Extreme(nom), Extreme(nom), {}]); o[0].add(q, int(m.sum()), at); o[1].add(q if m.sum() >= 40 else None, int(m.sum()), at)
                if col == 5: o[2].setdefault('all days' if g < 0 else 'gate closed on {0:g} of the days, episodes of {1} days'.format(*HV.GATES[g]), {})[f'cell {c}'] = int(m.sum())
            crow.append(r)
    bind = {}; sizes = {}
    for key, k in kap.items():
        name, f, size, mt = key; nr = HV.rules(f)[1]
        u, v = k['sets']; lo_, hi_ = (u if u.low <= v.low else v), (u if u.high >= v.high else v); nom = k['nominal']; w = lambda x: SETS[0 if x is u else 1]
        x = dict(nominal=nom, corrected_low=lo_.low, corrected_high=hi_.high, kappa_low=-lo_.low / nom, kappa_high=hi_.high / nom, kappa=max(-lo_.low, hi_.high) / nom, where_low=lo_.at_low, where_high=hi_.at_high, set_low=w(lo_) if lo_.at_low else 'nominal', set_high=w(hi_) if hi_.at_high else 'nominal', complete=len(k['cells']) == len(W.CELLS), two_sets={SETS[0]: u.out(), SETS[1]: v.out()},
                                    readings_not_registered={what: dict(o[0].out(), over_cell_states_with_40_such_worlds={q: x for q, x in o[1].out().items() if q.startswith('kappa')}, cell_states_with_under_40_such_worlds=o[1].empty, **(dict(worlds_per_gate_state_and_cell=o[2]) if o[2] else {})) for sfx, _, _, what in FLOORS for o in (read[(*key, sfx)],)})
        if (f, size) == (0, 1000): bind[f'{name}|{mt}'] = x
        else: sizes[f'{name}|{nr}|{size}|{mt}'] = dict(x, statistic=name, n_rule=nr, size_usd=size, match=mt)
    te = []
    for i, s in enumerate(st):
        if s[0].startswith('te_') or (s[0] == 'hv1' and s[4] == 'day' and s[1] in (0, HV.F_PRICE)):
            for c in W.DRIFTLESS:
                if c in res: x = res[c][0][:, i]; nr = HV.rules(s[1])[1]; te.append(dict(ladder=('N ' + s[0][4:]) if s[0].startswith('te_') else f"lot rule {s[2]} USD{', N by price' if nr == 'price' else ''}", n_rule='fixed' if s[0].startswith('te_') else nr, cell=c, te_pts_yr=float(x[:, 2].mean() * math.sqrt(365) * 100), te_p10=float(np.quantile(x[:, 2], .1) * math.sqrt(365) * 100), te_p90=float(np.quantile(x[:, 2], .9) * math.sqrt(365) * 100), mean_x_pts_yr=float(x[:, 0].mean() * pt), mean_open_lots=float(res[c][1][:, s[5], 0].mean()), trades_per_day=float(res[c][1][:, s[5], 1].mean()), share_days_N0=float(res[c][1][:, s[5], 3].mean()), worlds=len(x)))
    cen = {'|'.join(map(str, (n, HV.FILLS[f][0], s, mt))): dict(n_rule=HV.rules(f)[1], most_negative=x[0] * pt if x else NO_DIFF, least_negative=x[1] * pt if x else NO_DIFF, centre_most_negative=x[0] * pt if x else 0., centre_least_negative=x[1] * pt if x else 0., cell_states_with_no_difference=nod[(n, f, s, mt)]) for (n, f, s, mt), x in ext.items()}
    return mrows, crow, te, bind, cen, sizes

def proposal_centre(cen, complete):
    """HV1's condition for an owner proposal at 85 USD (section 7, Outcomes (ii)), in the owner's session's stricter reading (second check of C1): the mean of
    x_d at 85 USD has to lie below the most negative driftless zero-skill mean of both lot-count rules, that is below the smaller of the two"""
    v, p = (cen[f'hv1|{q}|85|day']['centre_most_negative'] for q in ('p05', HV.FILLS[HV.F_PRICE][0])); return dict(rule='mean of x_d at 85 USD, daily match, below the most negative driftless zero-skill mean under both lot-count rules', most_negative_pts_yr=dict(value=v, price=p), mean_must_be_below_pts_yr=min(v, p), complete=bool(complete))

# ------------------------------------------------------------------ the program screen at arm level ('all arms in')
PROG = (('HV', ('HV1', 'HV2-buy', 'HV2-soft', 'MV1')), ('CMQ', SPEC['CMQ']['labels']), ('CMR', SPEC['CMR']['labels']), ('TFR', SPEC['TFR']['labels']), ('TFB', SPEC['TFB']['labels']))
ARMS = tuple(a for _, x in PROG for a in x); FAM_OF = np.array([i for i, (_, x) in enumerate(PROG) for _ in x]); ARM_CLASS = {'HV': 'F-SLEEVE', 'CMR': 'F-SLEEVE', 'CMQ': 'F-DIST', 'TFB': 'F-DIST', 'TFR': 'F-VOL'}
PLANT = {'F-VOL': 3, 'F-DIST': 3, 'F-SLEEVE': 2}                               # D6.4's planted set; its one F-RISK arm has no counterpart here
IRS = (.5, 1.)

@njit(cache=False)
def _prog_paths(words, nd, chol, sbar):
    s = words.copy(); l = W._ln_sigma(s, nd, math.log(sbar), .98, .08); J = len(chol); X = np.empty((J, nd)); e = np.empty(J)
    for d in range(nd):
        v = math.exp(l[d])
        for j in range(J): e[j] = W._t4(s)
        for j in range(J):
            a = 0.
            for k in range(j + 1): a += chol[j, k] * e[k]
            X[j, d] = v * a
    return X

def program_world(kind, w, chol):
    """one world of 17 arm-level daily difference series: x = sigma_d (PW's daily volatility, common to the arms) x correlated t(4) shocks, over S1e, S1i,
    S2 and S3. Sufficient statistics: a mean shift changes no variance, so the planted effects are added afterwards"""
    if not np.isfinite(chol).all(): raise ValueError('the arm correlation of the program worlds is not finite')
    n1 = 1461; X = _prog_paths(W.words_of(W.A_PROGRAM, W.W_PW, kind, 0, w), n1 + W.NS + W.N3, chol, W.SIGMAS[w % 2]); Y = X[:, n1:n1 + W.NS]; g = W.rng_of(W.A_PROGRAM, W.W_PW, 2 + kind, 0, w); J = len(X); out = np.empty((J, 9)); C = np.zeros((J, J))
    out[:, 0] = Y.mean(1); out[:, 1] = Y[:, :W.N1].mean(1); out[:, 2] = Y[:, W.N1:].mean(1); out[:, 3] = X[:, n1 + W.NS:].mean(1); out[:, 4] = X[:, :n1].mean(1); out[:, 5] = Y.std(1, ddof=1)
    for i in range(len(PROG)):
        ix = np.flatnonzero(FAM_OF == i); b = S.block_len(Y[ix].mean(0), 10.); u = g.random((2, W.NS)); idx = S.sb_draw(float(g.random()), u[0], u[1], b); out[ix, 6] = Y[ix][:, idx].mean(1) - out[ix, 0]
        for p in ix:
            out[p, 7] = S.hac(Y[p]) / W.NS; out[p, 8] = b
            for q in ix:
                if q >= p: C[p, q] = C[q, p] = S.sb_var(Y[p], b) if p == q else (S.sb_var(Y[p] + Y[q], b) - S.sb_var(Y[p] - Y[q], b)) / 4.
    cand = {c: [i for i in range(J) if ARM_CLASS[PROG[FAM_OF[i]][0]] == c] for c in PLANT}; pl = np.zeros(J)
    for c, k in PLANT.items(): pl[g.choice(cand[c], k, replace=False)] = 1.
    return out, C, pl

SIDE = np.array([-1., 1., 1., 1.] + [1.] * 2 + list(F.CMR_SIDE) + [1.] * 7)

def program_pass(X, C, shift, proc, bars, kappa, tight):
    """the rule stack at arm level: (worlds, arms) passes. X, C from program_world, shift (worlds, arms) the planted daily mean on the claimed side,
    proc = {family: primary procedure}, bars = {'HV1', 'CMR', 'TFB': L2's seen bar}, kappa = {arm: factor}. HV: Holm over 4 of the fixed-b
    p of t / kappa (HV1 one-sided drag, the others two-sided); S-P's Holm over {HV1, MV1}; frame families: the primary procedure; then the
    window signs, S3's sign, F6, S1e (TFB) and the seen bars. Left out because an arm-level series cannot carry them (each can only remove
    passes): phases, hurdles, coverage conditions, specification curve, 0.25% cost rule, and MV1's margin of 1 point a year (MV1 is tested
    two-sided against zero here; its registered 'different' test is beyond the margin). tight: every unseen arm adds a pooled t of 3.0; for a
    matched statistic this bar is scaled by kappa like every other critical value of its rule (L2.C), so HV2 needs |t| >= 3.0 x kappa"""
    if not (np.isfinite(X).all() and np.isfinite(C).all()): raise ValueError('a program world holds a value that is not finite')
    n, J = X.shape[:2]; M = X[:, :, :5] * SIDE[None, :, None] + shift[:, :, None]; se = np.sqrt(X[:, :, 7]); t = M[:, :, 0] / se; ok = np.zeros((n, J), bool); two = np.array([False, True, True, True]); k = np.array([kappa.get(a, 1.) for a in ARMS]); tk = t / k; hv = slice(0, 4)
    p1 = S.p_upper(tk[:, hv]); p = np.where(two, 2 * S.p_upper(np.abs(tk[:, hv])), p1); r = S.holm_rows(p) <= ALPHA; sgn = np.where(two, np.sign(M[:, hv, 0]), 1.); keep = (np.sign(M[:, hv, 1]) == sgn) & (np.sign(M[:, hv, 2]) == sgn) & (np.sign(M[:, hv, 3]) == sgn)
    sp = S.holm_rows(p[:, [0, 3]]) <= ALPHA; r = r & keep; r[:, 0] &= sp[:, 0] & (t[:, 0] >= bars['HV1'] * k[0]); r[:, 3] &= sp[:, 1]; ok[:, hv] = r
    for i, (fam, labs) in enumerate(PROG):
        if fam == 'HV': continue
        ix = np.flatnonzero(FAM_OF == i); s = dict(M=M[:, ix], sb=np.sqrt(np.einsum('wjj->wj', C[:, ix][:, :, ix])), se=se[:, ix]); s['Z'] = X[:, ix, 6] * SIDE[ix] / s['sb']; s['V'] = C[:, ix][:, :, ix] * np.outer(SIDE[ix], SIDE[ix]); f = Family.__new__(Family); f.fam = fam; f.J = len(ix)
        a = Family.tests(f, s)[0][proc[fam]] & (M[:, ix, 1] > 0) & (M[:, ix, 2] > 0) & (M[:, ix, 3] > 0) & Family.support(f, s)
        if fam == 'TFB': a &= M[:, ix, 4] > 0
        if fam in bars: a &= t[:, ix] >= bars[fam]
        ok[:, ix] = a
    if tight: un = np.array([a != 'HV1' and FAM_OF[i] not in (2, 4) for i, a in enumerate(ARMS)]); ok &= ~un | np.where(np.r_[two, np.zeros(J - 4, bool)], np.abs(tk) >= T_TIGHT, tk >= T_TIGHT)
    return ok, np.where(np.r_[two, np.zeros(J - 4, bool)][None], np.sign(M[:, :, 0]), 1.)

def program_study(null, planted, proc, bars, kappa, frame_fwer=None):
    """FWER, FDR and power of the rule stack as written and with the tighter screen (D6.4's definitions: FDR = the larger of the null worlds' FWER, where
    every pass is false, and the planted worlds' mean false share). The tighter screen applies if one of three conditions holds (2.8, in the
    stricter reading that binds, owner's session on the check of C1, 2026-12-23): the program FDR exceeds 10%; a family's FWER in these worlds
    exceeds 0.05; a frame family's full-gate FWER under the procedure that will be used for it (after the fallback to Holm) exceeds 0.05 in a
    world type. frame_fwer = {family: dict(procedure, by_world_type={type: dict(full_gate_fwer, se, worlds)})}: the full gate of the size
    study, without the seen bar (L2.C's definition)"""
    out = {}
    for tight in (False, True):
        X, C, _ = null; ok, _ = program_pass(X, C, np.zeros(X.shape[:2]), proc, bars, kappa, tight); r = dict(null_worlds=len(X)); r['program_fwer'], r['program_fwer_se'] = S.rate(ok.any(1)); r['family_fwer'] = {f: S.rate(ok[:, FAM_OF == i].any(1)) for i, (f, _) in enumerate(PROG)}; r['arm_null_pass'] = dict(zip(ARMS, ok.mean(0).tolist())); fdr = [r['program_fwer']]
        X, C, pl = planted; r['planted_worlds'] = len(X)
        for ir in IRS:
            ok, sg = program_pass(X, C, pl * ir / math.sqrt(365) * X[:, :, 5], proc, bars, kappa, tight); true = ok & (pl > 0) & (sg > 0); V = (ok & ~true).sum(1); q = V / np.maximum(ok.sum(1), 1); fdr.append(float(q.mean()))
            r[f'ir_{ir}'] = dict(fdr=float(q.mean()), fdr_se=float(q.std(ddof=1) / math.sqrt(len(q))), false_any=float((V > 0).mean()), power=float(true.sum() / pl.sum()), arm_power={a: float(true[pl[:, i] > 0, i].mean()) if (pl[:, i] > 0).any() else None for i, a in enumerate(ARMS)})
        r['program_fdr'] = max(fdr); out['tighter' if tight else 'as_written'] = r
    a = out['as_written']; fr = {f: dict(q, exceeded=any(x['full_gate_fwer'] > ALPHA for x in q['by_world_type'].values())) for f, q in (frame_fwer or {}).items()}
    c = out['conditions'] = dict(program_fdr=dict(value=a['program_fdr'], limit=.10, exceeded=a['program_fdr'] > .10), family_fwer_in_the_program_worlds=dict(values={f: v[0] for f, v in a['family_fwer'].items()}, limit=ALPHA, exceeded=any(v[0] > ALPHA for v in a['family_fwer'].values())), frame_family_full_gate_fwer=dict(families=fr, limit=ALPHA, exceeded=any(q['exceeded'] for q in fr.values())))
    ap = any(x['exceeded'] for x in c.values()); out['tighter_screen_applies'] = bool(ap); out['descriptive_only'] = bool(ap and out['tighter']['program_fdr'] > .10); out['tighter_screen'] = 'every unseen arm adds a pooled t >= 3.0; for the matched statistics (HV2) the bar is 3.0 x kappa, and batch HV scales it in the same way'; return out

# ------------------------------------------------------------------ the contamination discount (D6.3)
OPENINGS_V011 = 145                                                           # 28 + 2 + 37 + 11 + 28 + 2 + 37 (V0.11 b_D6.OPENINGS_PRIMARY)
RHOS = (.3, .6, .9); D_CHUNK = 500; D_RUNS = 10000

def discount_chunk(r, c, ks, runs=D_CHUNK):
    """the best annualized SR, t and Newey-West (10 lags) t of K driftless daily series of 365 days with pairwise correlation rho: PW's daily volatility
    path (common to the K series, as all trade one market) times sqrt(rho) z_common + sqrt(1 - rho) z_i. Returns (runs, len(ks), 2)"""
    g = W.rng_of(W.A_PROGRAM, W.W_PW, 9, r, c); K = max(ks); rho = RHOS[r]; out = np.empty((runs, len(ks), 2)); n = 365; w = 1 - np.arange(1, 11) / 11.
    for i in range(runs):
        h = np.empty(n); x = .08 / math.sqrt(1 - .98 ** 2) * g.standard_normal(); u = .08 * g.standard_normal(n)
        for d in range(n): h[d] = x; x = .98 * x + u[d]
        z = g.standard_normal((K + 1, n), dtype=np.float32); Y = (math.sqrt(rho) * z[0] + math.sqrt(1 - rho) * z[1:]) * np.exp(h).astype(np.float32); m = Y.mean(1); Y -= m[:, None]; g0 = np.einsum('ij,ij->i', Y, Y) / n; v = g0.copy(); t = m / np.sqrt(g0 / (n - 1.))
        for k in range(1, 11): v += 2 * w[k - 1] * np.einsum('ij,ij->i', Y[:, :-k], Y[:, k:]) / n
        nw = np.where(v > 0, m / np.sqrt(np.maximum(v, 1e-30) / n), 0.)
        for q, kk in enumerate(ks): out[i, q] = t[:kk].max(), nw[:kk].max()
    return out
