"""L2.P, component C2 of batch L2 (PREREG-2 sections 2.8 and 3): the power of every statistical arm's full rule, the MDE80, the power gate and the rows of
power.csv. Nothing here draws a price path (TWF's per-fill draws aside); every number is a function of the stored statistics and of L2.C's outputs.

Binding power = the minimum over the arm's world set (PW's 12 cells and SR for HV1, HV2, MV1; these and W0 for CMQ and CMR; PW and HW for TFR; PW and W0 for
TFB; per-fill draws for TWF), over both S3 sigma-bars and, for HV2, over the imposed gate states and both signs. The power gate (2.8):
below 0.5 the arm is an estimate (descriptive-shadow) and leaves its test family. SR is evaluated at delta* and at no other effect (L2.P: "power at
delta* only"), so the MDE80 and the grid of effects come from the other world types."""
import csv, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np, scipy.stats as sst
import l2_c1_worlds as W, l2_c1_stats as S, l2_c1_harvest as HV, l2_c1_frames as F, l2_c1_gates as G, l2_c2_worlds as P, l2_c2_harvest as H, l2_c2_frames as FR

GRID = (0., .25, .5, .75, 1., 1.25, 1.5, 2., 2.5, 3., 4., 5., 6., 8., 12., 16.)          # frame arms: planted effects in multiples of delta*
GATE = .5; STEP = 400; MIN_N = 400; MAX_N = 2000; S3S = ('2.5%', '4.0%')
SETS = {'HV1': ('PW', 'SR'), 'HV2-buy': ('PW', 'SR'), 'HV2-soft': ('PW', 'SR'), 'MV1': ('PW', 'SR'), 'CMQ': ('PW', 'SR', 'W0'), 'CMR': ('PW', 'SR', 'W0'), 'TFR': ('PW', 'HW'), 'TFB': ('PW', 'W0')}
TY = {v: k for k, v in P.TYPES.items()}
CENTRED = {'CMQ': True, 'CMR': False, 'TFR': True, 'TFB': True}                  # L2.P, "Centring of forecast arms": CMQ, TFR and TFB in each PW, W0 and HW cell. CMR is not in that list: its registered statistic, the one the in-sample run computes, is not centred
def cells_of(ty): return range(len(W.CELLS)) if ty == 'PW' else range(1)
def cell_info(ty, c):
    if ty == 'PW': q = W.CELLS[c]; return dict(world_type='PW', cell=c, sigma_day=q['sigma'], mu_yr=q['mu'], profile=q['profile'])
    return dict(world_type=ty, cell=c)

def se(p, n): return math.sqrt(max(p * (1 - p), 0.) / n) if n else math.nan
def se_half(n): return math.sqrt(GATE * (1 - GATE) / n) if n else math.nan       # the SE of a rate at the gate's 0.5, never 0: for an arm short of its minimum, where a rate of 1.00 over a few worlds would show no error
def mde(xs, ys, level=.8):
    """the smallest effect of the grid's piecewise linear power curve that reaches `level`; None when the grid does not reach it"""
    return G.interp(list(xs), list(ys), level)

# ------------------------------------------------------------------ the frame families
def with_s3(A, fam, i, src=None):
    """the arrays of `fam` for l2_c1_gates.Family with the S3 means of sigma-bar i. src: take the statistics from other fields (CME: CMR's
    event-weighted estimate; TFN: HW's noise construction)"""
    q = src or fam; out = {f'{fam}_{k}': A[f'{q}_{k}'] for k in ('m', 'v', 'ph', 'C', 'z', 'block')}; m = out[f'{fam}_m'].copy(); s = A[f'{q}_s3']
    if fam == 'CMR': m[:, :, 3] = s[:, :, i]; out['CMR_x'] = A[f'{q}_x']
    else: m[:, :, 0, 3] = s[:, :, 0, i]; m[:, :, 1, 3] = s[:, :, 1, i]
    out[f'{fam}_m'] = m
    if fam in ('CMQ', 'CMR'): out['CMQ_ep'] = A['CMQ_ep']
    if fam == 'TFB': out['TFB_cond'] = A['TFB_cond']
    if fam == 'TFR': out['TFR_b'] = A[f'{q}_b']
    return out

def family_tests(T, Z, den, members, kappa=None):
    """max-t with the step-down, Holm on the bootstrap p-values and the pooled statistic of the listed members, under warp speed. T (worlds x J) the
    studentized means, Z (worlds x draws x J) the studentized resampled means, den (worlds) the pooled statistic's scale. The critical values and
    p-values come from the resampled statistics of all worlds given. kappa: factors that scale the members' critical values (a reading)"""
    m = list(members); T = T[:, m] / (1. if kappa is None else np.asarray(kappa)[m]); Zf = Z[:, :, m].reshape(-1, len(m)); n, J = T.shape; N = len(Zf); rej = {}
    o = np.argsort(-T, 1); r = np.zeros((n, J), bool); act = np.ones((n, J), bool); live = np.ones(n, bool); cache = {}
    for k in range(J):
        key = act @ (1 << np.arange(J)); c = np.empty(n)
        for q in np.unique(key):
            if q not in cache: cache[q] = float(np.quantile(Zf[:, [(q >> j) & 1 == 1 for j in range(J)]].max(1), 1 - G.ALPHA))
            c[key == q] = cache[q]
        j = o[:, k]; hit = live & (T[np.arange(n), j] >= c); r[hit, j[hit]] = True; act[np.arange(n), j] = False; live = hit
    rej['maxt'] = r; p = np.empty((n, J))
    for j in range(J): p[:, j] = (1 + N - np.searchsorted(np.sort(Zf[:, j]), T[:, j], 'left')) / (N + 1.)
    rej['holm'] = S.holm_rows(p) <= G.ALPHA; zp = Z[:, :, m].sum(2) / den[:, None]; rej['pooled'] = np.repeat((T.sum(1) / den >= float(np.quantile(zp, 1 - G.ALPHA)))[:, None], J, 1); return rej

NO_VAR, NO_EVENT, NO_WINDOW = 'a variance of 0', 'a phase without an event', 'a window without an event'
def without_a_test(fam, A, src=None):
    """{what: (worlds, members)}: the worlds in which a member has no test, although nothing is wrong with its numbers. NO_VAR: the fixed-b, the bootstrap or a
    phase variance is 0; NO_EVENT (CMR): a phase, or the whole span, holds no event, so its mean is not defined. Such a world is no pass for any
    member of the family, stays in the count and is named in the table (owner's session on the check of C2). Any other value that is not finite still stops the run"""
    q = src or fam; J = len(G.SPEC[fam]['labels']); cmr = fam == 'CMR'; v = A[f'{q}_v'][:, :, None] if cmr else A[f'{q}_v'][:, :, [0, 2]]; c = np.einsum('wjj->wj', A[f'{q}_C']); c = c[:, :, None] if cmr else np.stack([c[:, :J], c[:, J:]], 2); ph = A[f'{q}_ph']; e = np.zeros((len(v), J), bool); z = (v <= 0).any(2) | (c <= 0).any(2)
    for j, k in enumerate(G.PHASES[fam][:J]):
        z[:, j] |= (ph[:, j, :k, 1 if cmr else 2] <= 0).any(1)
        if cmr: e[:, j] = np.isnan(ph[:, j, :k, 0]).any(1)
    return {NO_VAR: z & ~e, NO_EVENT: e} if cmr else {NO_VAR: z}

def empty_windows(fam, A):
    """(worlds, members): no event in S1i, S2 or one of the S3 segments (CMR). The world has a test, but the window's sign is not defined, so the member does not pass
    (for an S3 segment: at that sigma-bar). The other families have a value on every day, so there a window that is not finite stops the run"""
    m = A[f'{fam}_m']; s = A[f'{fam}_s3']
    if fam == 'CMR': return np.isnan(m[:, :, 1:3]).any(2) | np.isnan(s).any(2)
    G.finite(f'{fam}: window means', m[:, :, :, 1:4]); G.finite(f'{fam}: S3 means', s); return np.zeros(m.shape[:2], bool)

def with_dispersion(A, fam, target):
    """the worlds of a forecast family with the noise of the differential scaled until its dispersion (per-origin SD / mean benchmark loss) is, on average over each
    cell, `target`: every statistic linear in the differential times f, its variances times f^2. The estimand stays 0 under centring, and the design effect, the
    correlations and the shape of the noise stay those of the worlds (a reading: CMQ, consequence (f) of the check of C2)"""
    B = dict(A); J = len(G.SPEC[fam]['labels']); c = A['cells']; d = A[f'{fam}_disp'][:, :, 3]; f = np.ones((len(c), J)); g = lambda k: A[f'{fam}_{k}'].copy()
    for q in np.unique(c): f[c == q] = target / d[c == q].mean(0)
    for k in ('m', 's3'): B[f'{fam}_{k}'] = x = g(k); x[:, :, 0] *= f[:, :, None]
    B[f'{fam}_v'] = v = g('v'); v[..., 0] *= f ** 2; v[..., 1] *= f; B[f'{fam}_ph'] = h = g('ph'); h[..., 0] *= f[:, :, None]; h[..., 2] *= f[:, :, None] ** 2; h[..., 3] *= f[:, :, None]
    w = np.c_[f, np.ones_like(f)]; B[f'{fam}_C'] = g('C') * w[:, :, None] * w[:, None, :]; B[f'{fam}_z'] = g('z') * w; B[f'{fam}_zk'] = g('zk') * w[:, None, :]; return B

class FramePower:
    """the full rule of a frame family on the worlds of one type. centred: subtract each cell's null mean; None = as registered (CENTRED), and never on SR, where a
    centre would be a statistic at effect 0. proc: L2.C's primary procedure; bar: L2's seen bar (CMR, TFB); tight: the unseen arms' added t of 3.0;
    src: see with_s3 (the noise construction TFN is centred on the null's own means). Worlds without a test are left out of the
    family's critical values and centres and are no pass"""
    def __init__(self, fam, ty, A, cells, proc, bar=None, tight=False, centred=None, src=None, kappa=None, members=None):
        centred = (CENTRED[fam] if centred is None else bool(centred)) and ty != 'SR'
        self.fam, self.ty, self.proc, self.bar, self.tight, self.kappa = fam, ty, proc, bar, tight, kappa; self.cells = np.asarray(cells); self.J = len(G.SPEC[fam]['labels']); self.members = tuple(range(self.J)) if members is None else tuple(members); self.noise = src == 'TFN'
        bad = np.zeros(len(self.cells), bool)
        for q in {src, None} if self.noise else {src}: bad |= np.any([x.any(1) for x in without_a_test(fam, A, q).values()], 0)
        self.good = g = ~bad; self.zk = A[f'{src or fam}_zk'][g]; part = lambda i, q: {k: v[g] for k, v in with_s3(A, fam, i, q).items()}
        self.f = [G.Family(fam, part(i, src), self.cells[g], np.full(int(g.sum()), i), centred, base=part(i, None) if self.noise else None) for i in (0, 1)] if g.any() else []

    def wide(self, x):
        """values of the worlds with a test, spread over all worlds: False or NaN in the others"""
        out = np.full((len(self.cells),) + x.shape[1:], False if x.dtype == bool else math.nan); out[self.good] = x; return out

    def at(self, k, parts=False):
        """passes (worlds, members, 2: S3 at sigma-bar 2.5%, 4.0%) at k x delta*"""
        d = k * G.SPEC[self.fam]['unit']; out = np.zeros((len(self.cells), self.J, 2), bool); keep = {} if self.f else dict(t=np.full((len(self.cells), self.J), math.nan))
        for i, f in enumerate(self.f):
            s = f.at(d); T = s['M'][:, :, 0] / s['sb']; J = self.J; z = self.zk; Z = (z * F.CMR_SIDE if self.fam == 'CMR' else (1 - d) * z[:, :, :J] + d * z[:, :, J:]) / s['sb'][:, None, :]; m = list(self.members); V = s['V'][:, m][:, :, m]; sb = s['sb'][:, m]; den = np.sqrt((V / (sb[:, :, None] * sb[:, None, :])).sum((1, 2)))
            rej = np.zeros((len(T), J), bool); rej[:, m] = family_tests(T, Z, den, m, self.kappa)[self.proc]; c, t = f.conditions(s); ok = rej
            for name, x in c.items():
                if name == 'b75_conditions' and (k > 0 or self.noise): x = np.ones_like(x)        # B7.5's registered delta*: independence and coverage planted correct
                keep[name] = self.wide(x); ok = ok & x
            if self.bar: ok = ok & (t >= self.bar)
            elif self.tight: ok = ok & (t >= G.T_TIGHT)
            out[:, :, i] = self.wide(ok); keep.update(test=self.wide(rej), t=self.wide(t), T=self.wide(T), se=self.wide(s['se']))
        return (out, keep) if parts else out

def check_unit(fam, ty, A):
    """stop at the unit that holds a value that is not finite, not at the end of the run: C1's checks on the finished worlds of one unit, at effect 0 and at delta*;
    a unit of SR at delta* alone (L2.P: "power at delta* only")"""
    empty_windows(fam, A)
    for src in (None,) + (('CME',) if fam == 'CMR' else ()) + (('TFN',) if ty == 'HW' else ()):
        f = FramePower(fam, ty, A, A['cells'], 'holm', src=src)
        for k in (1.,) if ty == 'SR' else (0., 1.): f.at(k)

def by_cell(ok, cells):
    """{cell: (power per member and S3 sigma-bar, worlds)}"""
    return {int(c): (ok[cells == c].mean(0), int((cells == c).sum())) for c in np.unique(cells)}

# ------------------------------------------------------------------ TWF: a forward per-order record
TWF = dict(delta=.15, alpha=.0125, box_days=730, look_days=28, first_day=196, rate=.28, dispersions=(1., 1.25, 1.5), worlds=20000, unit='relative Brier gain', grid=(0., .05, .10, .15, .20, .25, .30, .40, .50))

def ld_bounds(info, alpha):
    """one-sided Lan-DeMets O'Brien-Fleming-type boundaries (z scale) at the information fractions `info` whose spending at fraction t is
    2 - 2 Phi(z_{1-alpha/2} / sqrt t); recursive integration (Armitage, McPherson and Rowe) as V0.11's D5"""
    x = np.linspace(-12., 18., 12001); dx = x[1] - x[0]; dens = None; prev = 0.; spent = 0.; out = []; spend = lambda t: 2 * sst.norm.sf(sst.norm.isf(alpha / 2) / math.sqrt(t))
    for I in info:
        sd = math.sqrt(I - prev)
        if dens is None: dens = sst.norm.pdf(x, 0., sd)
        else: h = int(8 * sd / dx) + 1; dens = np.convolve(dens, sst.norm.pdf(np.arange(-h, h + 1) * dx, 0., sd) * dx, mode='same')
        target = spend(I) - spent; tail = np.cumsum(dens[::-1])[::-1] * dx - dens * dx / 2; i = int(np.searchsorted(-tail, -target)); i = min(max(i, 1), len(x) - 1); u = (tail[i - 1] - target) / (tail[i - 1] - tail[i]) if tail[i - 1] > tail[i] else 0.; c = x[i - 1] + u * dx
        out.append(c / math.sqrt(I)); dens = np.where(x < c, dens, 0.); spent = spend(I); prev = I
    return np.array(out)

def twf_power(worlds=None, spec=TWF):
    """per dispersion (SD of the per-fill Brier differential / the static model's mean loss), law and effect: the probability that the one-sided
    group-sequential test on the per-order t (looks every 28 days from day 196 to the end of the 730-day box, spending in calendar time) rejects at
    alpha 0.0125, and the single test at the end of the box. Fills arrive at 0.28 a day (section 12's planning
    number: R3's record of 246 closed lots in 1,773 days, a buy and a sell fill each), about 204 in the box; one set of draws serves every dispersion and effect"""
    n = worlds or spec['worlds']; looks = np.arange(spec['first_day'], spec['box_days'] + 1, spec['look_days']); bd = ld_bounds(looks / looks[-1], spec['alpha']); g = P.rng('TWF', P.W_PW, 0, 0, 0); cnt = np.cumsum(np.c_[g.poisson(spec['rate'] * spec['first_day'], n), g.poisson(spec['rate'] * spec['look_days'], (n, len(looks) - 1))], 1); mx = int(cnt.max()); out = []
    for law in ('normal', 'Student-t(4)'):
        e = g.standard_normal((n, mx)) if law == 'normal' else g.standard_t(4, (n, mx)) / math.sqrt(2.); a = np.cumsum(e, 1); b = np.cumsum(e * e, 1); r = np.arange(n)[:, None]; k = np.maximum(cnt, 2); m = a[r, k - 1] / k; v = np.maximum(b[r, k - 1] / k - m * m, 1e-12) * k / (k - 1.)
        for disp in spec['dispersions']:
            for d in spec['grid']:
                t = (d / disp + m) / np.sqrt(v / k); z = sst.norm.isf(sst.t.sf(t, k - 1)); hit = (z >= bd) & (cnt >= 2); p = float(hit.any(1).mean()); q = float((sst.t.sf(t[:, -1], k[:, -1] - 1) <= spec['alpha']).mean())
                out.append(dict(law=law, dispersion=disp, effect=d, power=p, se=se(p, n), power_single_look=q, worlds=n, fills_mean=float(cnt[:, -1].mean()), fills_sd=float(cnt[:, -1].std()), boundary_last=float(bd[-1])))
    return out

# ------------------------------------------------------------------ the arms (2.8, sections 6-9 and 12)
SEEN = 'S-S (seen)'; UNSEEN = 'S-U (unseen)'
def _arm(name, fam, entry, cls, cols, rule, src, delta, unit, claim, bar=None): return dict(arm=name, family_key=fam, entry=entry, family=cls, test_family=cols, screen_rule=rule, delta_rule_and_source=src, delta_star=delta, unit=unit, claimed_side=claim, bar_key=bar)
ARMS = [_arm('HV1', 'HV1', 'HV1', 'F-SLEEVE', '{HV1, HV2-buy, HV2-soft} (+ MV1)', SEEN + ', S-P', 'rule g/c: 2 points a year at the sleeve (section 7)', 2., 'points a year at the sleeve', 'drag', 'HV1'),
        _arm('HV2-buy', 'HV2-buy', 'HV2', 'F-SLEEVE', '{HV1, HV2-buy, HV2-soft} (+ MV1)', UNSEEN, 'rule g/c: 2 points a year at the sleeve, either sign (section 7)', 2., 'points a year at the sleeve', 'two-sided', 'HV2'),
        _arm('HV2-soft', 'HV2-soft', 'HV2', 'F-SLEEVE', '{HV1, HV2-buy, HV2-soft} (+ MV1)', UNSEEN, 'rule g/c: 2 points a year at the sleeve, either sign (section 7)', 2., 'points a year at the sleeve', 'two-sided', 'HV2'),
        _arm('MV1', 'MV1', 'MV1', 'F-SLEEVE', '{HV1, HV2-buy, HV2-soft, MV1}, conditional on MV0', UNSEEN + ', S-P', 'an equivalence claim (delta* 0); planted alternative +-2 points a year (section 6)', 2., 'points a year at the sleeve', "two-sided ('different')", 'HV2')]
ARMS += [_arm(x, 'CMQ', 'CMQ', 'F-DIST', 'CMQ (2 members)', UNSEEN, 'rule c: 1.5 x the 2% bar (section 8)', .03, 'relative pinball gain', 'cond better than blind', 'CMQ') for x in G.SPEC['CMQ']['labels']]
ARMS += [_arm(x, 'CMR', 'CMR', 'F-SLEEVE', 'CMR (4 members)', SEEN, 'section 8: 0.15 sigma_rem', .15, 'sigma_rem', 'trend resumption', 'CMR') for x in G.SPEC['CMR']['labels']]
ARMS += [_arm(x, 'TFR', 'TFR', 'F-VOL', 'TFR (5 members)', UNSEEN, "rule c: 1.5 x B7.1's 3% bar (section 9)", .045, 'relative QLIKE gain', "MinT better than the bot's sigma", 'TFR') for x in G.SPEC['TFR']['labels']]
ARMS += [_arm(x, 'TFB', 'TFB', 'F-DIST', 'TFB (2 members)', SEEN, "B7.5's registered delta*: the PID as good as R53, seen from the 1% margin (section 9)", 1. - 1. / 1.01, 'relative interval-score gain over 1.01 x R53', 'the PID not worse by more than 1%', 'TFB') for x in G.SPEC['TFB']['labels']]
ARMS += [_arm('TWF', 'TWF', 'TWF', 'F-EXEC', 'one record (sources pool, slot 1, alpha 0.0125)', 'forward: 2.10 group-sequential test on the per-order DM t', 'rule c: 1.5 x the 10% bar (section 12)', .15, 'relative Brier gain', 'calibrated better than static', 'TWF')]
N_ARMS = 18
assert len(ARMS) == N_ARMS and len({a['arm'] for a in ARMS}) == N_ARMS

def bars_table():
    """bar N, var_sr, t_DSR per key of ARMS' bar_key, from out/var_sr.csv through C0's reader (the seen families) and the planning rows"""
    import l2_c0_var_sr as C0
    b = C0.bars(); out = {k: dict(bar_N=int(v['N']), n_days=int(v['n_days']), var_sr=float(v['var_sr']), t_dsr=float(v['t_dsr']), seen_bar=max(3.8, float(v['bar'])), t_dsr_at_the_1_over_n_floor=float(v['t_dsr_at_floor'])) for k, v in b.items()}
    with open(os.path.join(HERE, 'out', 'var_sr.csv'), encoding='utf-8') as f:
        for r in csv.DictReader(f):
            for k in ('HV2', 'CMQ', 'TFR', 'TWF'):
                if k in r['arms'].split(', '): out[k] = dict(bar_N=int(r['N']))
    return out
