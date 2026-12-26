"""L2.P, component C2 of batch L2 (PREREG-2 sections 2.8 and 3): from the stored worlds to power.csv. analyse() computes every arm's power per world cell and per
effect, the binding power, the MDE80 and the power gate's label; more() names the cells that need 400 more worlds; rows() builds the table;
k9() checks it (acceptance K9).

SR enters at delta* and at no other effect (L2.P: "power at delta* only; no statistic at delta = 0 is ever printed from it"): the binding power uses it, the MDE80 and the
grid of effects do not. If the budget cut the minimum pass (L2.B rule (b)), what the cut left out is a row that says so, and an arm without a world is an estimate."""
import bisect, csv, io, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np
import l2_c1_worlds as W, l2_c1_harvest as HV, l2_c1_frames as F, l2_c1_gates as G, l2_c2_worlds as P, l2_c2_harvest as H, l2_c2_frames as FR, l2_c2_gates as K

PTY = H.YR * 100.                                                              # daily SD -> points a year
HV2_DAYS = (30, 60)                                                             # HV2's readings with a floor on the days that matter (L2.C prints kappa for both)
FAMS = ('CMQ', 'CMR', 'TFR', 'TFB'); KEYS = H.ARMS + FAMS + ('TWF',); PLAN_DISP = (.3, .55, .8); DISP = (.025, .05, .1, .15, .2, .25, .3, .35, .4, .45, .5, .55, .6, .65, .7, .75, .8, .9, 1., 1.25, 1.5, 2., 3., 4.)      # CMQ: section 8's planning dispersions, and the grid on which the one with power 0.5 is read
NOT_SR = 'not printed: no statistic at effect 0 is printed from SR (L2.P)'; ONLY_SR = 'not printed: SR gives the power at delta* only (L2.P)'; NO_DIFF = 'no difference'
CUT = 'not computed: L2.B cut rule (b)'; NO_GRID = 'not computed: only SR holds information, and SR gives the power at delta* only (L2.P)'; ESTIMATE = 'estimate (descriptive-shadow)'

MANY = .01                                                                     # the share of a cell's worlds without a test above which the arm's row names the cell
def half_text(x): return x if x is not None else f'above {DISP[-1]:g}: the power stays at 0.5 or more on the grid'
def cmq_note(z):
    """the dispersion of CMQ's differential on the worlds beside the planning range of section 8"""
    return f'dispersion kappa on the synthetic worlds {min(z):.3f} to {max(z):.3f}; section 8 planned with 0.3 to 0.8' + ('. The worlds hold almost no noise in the differential' if max(z) < .3 else '') + ': quote the label only together with the power at dispersions 0.3, 0.55 and 0.8 beside it (consequence (f), check of C2)'
TE_NOTE = 'the IR uses the tracking error over the worlds that have a test (te_pts_yr); the mean over all worlds stands beside it (te_all_worlds_pts_yr)'
COST_NOTE = ". The cost rule at the 0.25% fee: in Holm's family both HV2 arms stand at 0.25%, HV1 and MV1 at their primary cost; batch HV does the same (owner's session, second check of C2)"
CMR_NOTE = 'the registered daily average, not centred: its mean at effect 0 on PW and W0 (column mean_at_effect_0_uncentred of the cells) is part of this power (consequence (c) of D-V12-L2-18, (g) of D-V12-L2-22)'

class Inputs:
    """L2.C's results and L2's bars as the rules use them"""
    def __init__(self, c1, bars):
        self.c1 = c1; self.bars = bars; p = c1['program']; self.tight = bool(p['tighter_screen_applies']); self.desc = bool(p['descriptive_only']); self.cen = H.Centres(c1, bars['HV1']['seen_bar'], self.tight); fr = c1['frame_families']; self.proc = {f: fr[f]['primary'] for f in FAMS}; self.cal_h = bool(c1['matched_statistics_complete'])
        self.single = {f: np.array([fr[f]['single_tests']['registered']['kappa_in_the_worst_world_type'][m]['kappa'] for m in G.SPEC[f]['labels']]) for f in ('TFR', 'TFB')}

    def check(self, mu0):
        """read every value of L2.C's result that the rules and the table use, before the first world: a missing or undefined one stops the run there, not after its last world"""
        c = self.cen; v = [x for f in H.FILL4 for x in c.mu('hv1', f)] + [*c.mu('mv1', match='raw'), self.c1['hw_noise']['sd'], *np.concatenate(list(self.single.values()))]
        for n in ('hv1', 'hv2_buy', 'hv2_soft'):
            for m in ('day', 'bar'): v += [*c.mu(n, match=m), *np.atleast_1d(c.kappa(n, m)), *np.atleast_1d(c.kappa(n, m, larger=True))]
            if n != 'hv1': v += [x for d in HV2_DAYS for x in c.kappa(n, days=d)]
        G.finite("L2.C's centres, factors and noise", np.array(v, float)); return len(v), len(c1_rows(self.c1, mu0))

OPEN = 'a gate that never closes in S1i or S2'
def harvest_no_test(arm, X, cl, worlds):
    """({what: world numbers}, the share of the worlds without a test: HV2 the largest over its gate states). X: the arm's own statistics (worlds, gate states, COLS)"""
    out = {}; sh = []
    for g in range(X.shape[1]):
        v = X[:, g, 1] <= 0; q = [(K.NO_VAR, v)]; at = ''
        if X.shape[1] > 1: z = (cl[:, g, :2] == 0).any(1); q = [(OPEN, z), (K.NO_VAR, v & ~z)]; at = f', gate closed {HV.GATES[g][0]:.0%} in episodes of {HV.GATES[g][1]} days'
        sh.append(float(np.any([x for _, x in q], 0).mean())); out.update({w + at: worlds[x].tolist() for w, x in q if x.any()})
    return out, max(sh)

def pw_first(tys): return [t for t in ('PW', 'SR', 'W0', 'HW') if t in tys]

# ------------------------------------------------------------------ harvest arms
def effects(ty, xs, one):
    """the effects at which a world type is evaluated: SR at delta* alone"""
    return (one,) if ty == 'SR' else tuple(xs)

def harvest_curve(arm, ev, ds, fams, **kw):
    """{effect: array (family sizes, gate states, signs, S3 sigma-bars) of powers} of one world cell"""
    return {d: np.array([[[ev.passes(arm, d, s, g, H.fam_of(m) if isinstance(m, bool) else m, **kw).mean(0) for s in H.SIGNS[arm]] for g in range(H.NG)] for m in fams]) for d in ds}

def gate_at(r, e):
    """the imposed gate state in which a harvest cell's power is smallest at the effect e (linear between the effects of the grid)"""
    ks = sorted(r['curve']); j = min(max(bisect.bisect_left(ks, e), 1), len(ks) - 1) if len(ks) > 1 else 0; x = r['curve'][ks[j]]
    if j: a, b = ks[j - 1], ks[j]; w = (e - a) / (b - a); x = (1 - w) * r['curve'][a] + w * x
    return int(np.unravel_index(int(x.argmin()), x.shape)[1])

def te_stats(sd, has):
    """the tracking error of a harvest statistic: (mean, 10% and 90% quantile over the worlds that have a test, mean over all worlds). In a world without a test the
    two ladders do not differ (SD 0) or the gate never closes, so it says nothing about the error of a tested arm (owner's session, second check of C2)"""
    x = sd[has]; return (float(x.mean()), float(np.quantile(x, .1)), float(np.quantile(x, .9)), float(sd.mean())) if len(x) else (math.nan, math.nan, math.nan, float(sd.mean()))

def harvest_arm(arm, store, inp, ds=H.GRID_PT, fams=(False, True)):
    """per world cell of a harvest arm: powers over the grid, their place and the nuisances. The arm's power in a cell is the smallest over the HV
    family with and without MV1, the gate states, the signs and the S3 sigma-bars"""
    out = []; st = H.plan(arm)[1]; nm = {'HV1': 'hv1', 'HV2-buy': 'hv2_buy', 'HV2-soft': 'hv2_soft', 'MV1': 'mv1'}[arm]; mt = 'raw' if arm == 'MV1' else 'day'
    if arm == 'MV1': fams = tuple(m for m in fams if m is not False)             # MV1 is a member of the family it is tested in
    for ty in pw_first(K.SETS[arm]):
        A = store.get((arm, ty))
        if A is None: continue
        for c in K.cells_of(ty):
            m = A['cells'] == c
            if not m.any(): continue
            ev = H.Evaluator(arm, A['X'][m], A['cl'][m], inp.cen); r = dict(ty=ty, cell=c, n=int(m.sum()), ev=ev); ix = [i for i, s in enumerate(st) if s[0] == nm and s[1:3] == ('p05', 1000) and s[4] == mt and not s[5]]; X = ev.X[:, ix]
            sd = X[:, :, 7] * PTY; has = np.column_stack([ev.valid(nm, g, X[:, g]) for g in range(H.NG)]) if X.shape[1] > 1 else X[:, :, 1] > 0; r['te'], r['te_p10'], r['te_p90'], r['te_all'] = te_stats(sd, has); r['te_state'], r['te_state_all'] = ([te_stats(sd[:, g], has[:, g])[i] for g in range(X.shape[1])] for i in (0, 3))
            r['no_test'] = float((X[:, :, 1] <= 0).mean()); r['days'] = X[:, :, 8:10].sum(2).mean(0) / W.NS; r['differs'] = bool((X[:, :, 8:10] > 0).any())
            if r['differs'] and 'worlds' in A: r['no_test_worlds'], r['no_test_max'] = harvest_no_test(arm, X, A['cl'][m], A['worlds'][m])
            if arm == 'HV1':
                for s in (85, 250): y = ev.g('hv1', 'p05', s); r[f'te_{s}'], _, _, r[f'te_{s}_all'] = te_stats(y[:, 7] * PTY, y[:, 1] > 0)
            r['curve'] = harvest_curve(arm, ev, effects(ty, ds, H.DELTA), fams) if r['differs'] else {}; r['low'] = {d: float(x.min()) for d, x in r['curve'].items()}
            if H.DELTA in r['curve']: x = r['curve'][H.DELTA]; i = np.unravel_index(int(x.argmin()), x.shape); r['at'] = dict(power=float(x.min()), s3=[float(x[..., k].min()) for k in (0, 1)], fam=len(H.fam_of(fams[i[0]]) if isinstance(fams[i[0]], bool) else fams[i[0]]), gate=int(i[1]), sign=H.SIGNS[arm][i[2]], s3i=int(i[3]))
            out.append(r)
    return out

# ------------------------------------------------------------------ frame arms
def frame_types(fam, store): return [t for t in pw_first(K.SETS[fam]) if store.get((fam, t)) is not None]

def frame_curves(fam, store, inp, ks=K.GRID, types=None, centred=None, src=None, kappa=None, proc=None, members=None):
    """{type: {k: {cell: (power (members, S3 sigma-bar), worlds)}}} of a frame family. centred: None = as registered (K.CENTRED: not CMR); SR is never
    centred and is evaluated at delta* only. HW at delta*: also under the key 'noise', the registered noise construction"""
    out = {}; bar = inp.bars[fam]['seen_bar'] if G.SPEC[fam]['bar'] else None; a = dict(proc=proc or inp.proc[fam], bar=bar, tight=inp.tight, kappa=kappa, members=members)
    for ty in types or frame_types(fam, store):
        A = store[(fam, ty)]; f = K.FramePower(fam, ty, A, A['cells'], centred=centred, src=src, **a); out[ty] = {k: K.by_cell(f.at(k), A['cells']) for k in effects(ty, ks, 1.)}
        if ty == 'HW': f = K.FramePower(fam, ty, A, A['cells'], src='TFN', **a); out[ty]['noise'] = K.by_cell(f.at(0.), A['cells'])
        if ty != 'SR': t = f.at(0. if ty == 'HW' else 1., True)[1]['t']; g = f.good; out[ty]['t'] = {int(c): np.median(t[g & (A['cells'] == c)], 0) if (g & (A['cells'] == c)).any() else np.full(t.shape[1], math.nan) for c in np.unique(A['cells'])}
    return out

def at_delta(cv, ty): return cv[ty]['noise'] if ty == 'HW' and 'noise' in cv[ty] else cv[ty][1.]

def frame_no_test(no, m, j, lab, worlds):
    """{what: numbers} of the worlds of the cell `m` in which member j has no test. A variance of 0 or a phase without an event in ANY member is no pass for the whole family,
    so the world is named for every member, with the member that lacks it (detail 5 of D-V12-L2-22; owner's session, second check of C2); an empty window concerns its own member alone"""
    return {w if i == j else f'{w} in {lab[i]}': worlds[m & x[:, i]].tolist() for w, x in no.items() for i in ([j] if w == K.NO_WINDOW else range(len(lab))) if (m & x[:, i]).any()}

def frame_cells(fam, store, inp, ks=K.GRID, **kw):
    """per member the list of its world cells, as harvest_arm's"""
    cv = frame_curves(fam, store, inp, ks, **kw); lab = G.SPEC[fam]['labels']; out = {l: [] for l in lab}
    for ty in cv:
        A = store[(fam, ty)]; no = {(q or '') + w: x for q in (None,) + (('TFN',) if ty == 'HW' else ()) for w, x in K.without_a_test(fam, A, q).items()}; good = ~np.any([x.any(1) for x in no.values()], 0); no[K.NO_WINDOW] = K.empty_windows(fam, A)
        for c in K.cells_of(ty):
            m = A['cells'] == c
            if not m.any(): continue
            for j, l in enumerate(lab):
                p, n = at_delta(cv, ty)[c]; r = dict(ty=ty, cell=c, n=n, at=dict(power=float(p[j].min()), s3=p[j].tolist(), s3i=int(p[j].argmin()), gate=None, sign=None), low={k: float(x[c][0][j].min()) for k, x in cv[ty].items() if k not in ('noise', 't')}, differs=True)
                r['no_test'] = float((~good[m]).mean()); r['no_test_worlds'] = frame_no_test(no, m, j, lab, A['worlds']) if 'worlds' in A else {}; r['no_test_max'] = float((~good | no[K.NO_WINDOW][:, j])[m].mean())
                if ty != 'SR': r['t'] = float(cv[ty]['t'][c][j])
                if ty == 'HW': r['multiplicative'] = float(cv[ty][1.][c][0][j].min())
                if (m & good).any(): r.update(frame_nuisance(fam, A, m & good, j, ty), **(hw_gain(A, m & good, j) if ty == 'HW' else {}))
                out[l].append(r)
    return out

def hw_gain(A, m, j):
    """what HW's registered noise construction really plants: the arm's mean gain over the null arm as a share of benchmark (a)'s mean loss, for the member's own frame and for the five
    frames together. The noise is scaled so that the oracle gain of the five frames together is 4.5%, which is far less than delta* per frame (consequence (i), second check of C2)"""
    g = (A['TFN_m'][m][:, :, 0, 0] - A['TFR_m'][m][:, :, 0, 0]).mean(0); l = A['TFR_m'][m][:, :, 1, 0].mean(0); return dict(gain=float(g[j] / l[j]), gain_all=float(g.sum() / l.sum()))
def tfr_note(x): return f"on HW the registered noise plants a gain of {x['gain']:.4f} of benchmark (a)'s loss in this frame and {x['gain_all']:.4f} over the five frames together, not delta* 0.045: it is scaled so that the oracle gain of the five frames together is 4.5% (consequence (i), second check of C2). The IR is that of a gain of delta* itself"

def frame_nuisance(fam, A, m, j, ty='PW'):
    """the nuisances of a member over the worlds `m`; for SR neither the mean at effect 0 nor the ceiling is worked out here, so no row can hold it (L2.P)"""
    g = lambda k: A[f'{fam}_{k}'][m]; d = g('disp')[:, j]; o = dict(se1=float(np.sqrt(g('v')[:, j] if fam == 'CMR' else g('v')[:, j, 0]).mean()))
    if ty != 'SR': o['mean_at_0'] = float(g('m')[:, j, 0].mean() * F.CMR_SIDE[j]) if fam == 'CMR' else float(g('m')[:, j, 0, 0].mean() / g('m')[:, j, 1, 0].mean())      # before any centring, on the claimed side
    if fam == 'CMR': v = g('v')[:, j]; o.update(events=float(d[:, 0].mean()), event_sd=float(d[:, 1].mean()), design_effect=float((v * d[:, 0] / d[:, 1] ** 2).mean()), event_day_share=float(d[:, 2].mean()), dropped=float(A['CMR_drop'][m][:, j].mean()), sigma_bp=float(A['CMR_x'][m][:, j, 1].mean() * 1e4), sd_day=float(np.sqrt(g('sd')[:, j]).mean()))
    else: v = g('v')[:, j, 0]; o.update(dispersion=float(d[:, 3].mean()), design_effect=float((v * d[:, 2] / d[:, 0] ** 2).mean()), loss=float(d[:, 1].mean()), **({} if ty == 'SR' else dict(ceiling=float(np.median(g('m')[:, j, 1, 0] / np.sqrt(g('v')[:, j, 2]))))), sd=g('sd')[:, j].mean(0).tolist(), lday=float(g('m')[:, j, 1, 0].mean()))
    if fam in ('CMQ', 'CMR'): e = A['CMQ_epc'][m]; o.update(episodes={f'{w}_{s}': (float(np.quantile(e[:, i], .01)), float(np.median(e[:, i]))) for i, (w, s) in enumerate((w, s) for w in ('S1i', 'S2') for s in ('up', 'down'))}, episode_days=float(A['CMQ_ep'][m][:, 1].mean()))
    return o

def te_of(r, gate=None, every=False):
    """the tracking error of a harvest cell: HV2's in the given gate state (the state that binds), else the one of its only series; over the worlds that have a test, every: over all worlds"""
    k = '_all' if every else ''; return r['te_state' + k][gate] if gate is not None and len(r['te_state']) > 1 else r['te' + k]

def ir(arm, r, e, gate=None):
    """the annualized information ratio of the effect e (in the arm's natural unit) in the world cell r; HV2: in the gate state `gate`"""
    if arm['family_key'] in H.ARMS: te = te_of(r, gate); return e / te if te > 0 else None
    if not any(k in r for k in ('sd', 'sd_day', 'dispersion')): return None        # no world of the cell has a test
    if arm['family_key'] == 'TWF': return e / r['dispersion'] * math.sqrt(K.TWF['rate'] * 365)
    if arm['family_key'] == 'CMR': return e / r['sd_day'] * math.sqrt(365 * r['event_day_share'])
    a, b, c = r['sd']; v = (1 - e) ** 2 * a + 2 * e * (1 - e) * b + e * e * c; return e * r['lday'] / math.sqrt(v) * H.YR if v > 0 else None

def cmq_dispersion(store, inp, need):
    """CMQ's binding power at delta* when the differential's dispersion is that of the planning range, and the dispersion that brings it to 0.5: {member: ({dispersion:
    (power, cell)}, the dispersion with power 0.5 or None, the worlds' own largest)}. On PW and W0, whose cells are centred; SR has no centre (L2.P), and scaling its
    noise would scale its unknown mean too"""
    lab = G.SPEC['CMQ']['labels']; P_ = {l: {} for l in lab}; own = {l: 0. for l in lab}; T_ = [t for t in ('PW', 'W0') if store.get(('CMQ', t)) is not None]; short = [t for t in T_ if min(np.bincount(store[('CMQ', t)]['cells'], minlength=len(K.cells_of(t)))) < (need[t] if isinstance(need, dict) else need)]; T_ = ['PW'] if short or len(T_) < 2 else T_
    for x in DISP:
        for ty in T_:
            A = store[('CMQ', ty)]; B = K.with_dispersion(A, 'CMQ', x); q = K.by_cell(K.FramePower('CMQ', ty, B, B['cells'], inp.proc['CMQ'], tight=inp.tight).at(1.), B['cells'])
            for j, l in enumerate(lab):
                for c, (p, n) in q.items():
                    v = (float(p[j].min()), n, f'{ty}' + (f' cell {c}' if ty == 'PW' else '')); P_[l][x] = min(P_[l].get(x, v), v); own[l] = max(own[l], float(A['CMQ_disp'][A['cells'] == c, j, 3].mean()))
    out = {}
    for l in lab: ys = [P_[l][x][0] for x in DISP]; i = next((i for i, y in enumerate(ys) if y < K.GATE), None); out[l] = (P_[l], None if i is None else DISP[0] if i == 0 else DISP[i - 1] + (ys[i - 1] - K.GATE) / (ys[i - 1] - ys[i]) * (DISP[i] - DISP[i - 1]), own[l])
    return out

# ------------------------------------------------------------------ the binding power and the gate
def need_of(need, key): return need.get(key, K.MIN_N) if isinstance(need, dict) else need

def binding(cells, need, types):
    """the arm's binding cell: the minimum over its complete world set, or over PW alone if another world type did not reach its minimum count (cut rule (b)).
    Cells in which the arm's two ladders never differ hold no information and do not enter (MV1)"""
    ok = {t: [r for r in cells if r['ty'] == t] for t in types}; comp = {t: len(ok[t]) == len(K.cells_of(t)) and min(r['n'] for r in ok[t]) >= (need[t] if isinstance(need, dict) else need) for t in types}; use = list(types) if all(comp.values()) else ['PW']; c = [r for t in use for r in ok[t] if 'at' in r]
    return (min(c, key=lambda r: r['at']['power']) if c else None), use, all(comp.values()), comp

def mde_of(cells, use):
    """the MDE80 of the arm: from the smallest power at every effect of the grid over its cells outside SR, which gives the power at delta* only (L2.P)"""
    c = [r for r in cells if r['ty'] in use and r['ty'] != 'SR' and r['low']]
    if not c: return None, None, []
    ks = sorted({k for r in c for k in r['low']}); y = [min(r['low'][k] for r in c if k in r['low']) for k in ks]; e = K.mde(ks, y)
    if e is None: return None, None, list(zip(ks, y))
    b = min((r for r in c if any(k >= e for k in r['low'])), key=lambda r: np.interp(e, sorted(r['low']), [r['low'][k] for k in sorted(r['low'])])); return e, b, list(zip(ks, y))

def pw_gaps(cells, types):
    """PW's cells without any world (after a cut of the minimum pass)"""
    return [c for c in K.cells_of('PW') if 'PW' in types and not any(r['ty'] == 'PW' and r['cell'] == c for r in cells)]

def label(arm, b, complete, inp, soft_merged=False, capped=False, gaps=(), lost=False):
    """(label, reason) of the power gate. After a cut of the minimum pass (complete = False, L2.B rule (b)): lost = the arm has no world; gaps = PW's cells without
    one; the distance from 0.5 is then measured with the SE that a rate of 0.5 has, because a rate of 0 or 1 over a few worlds shows no error"""
    k = arm['family_key']; est = ESTIMATE; short = '' if complete else ' on the parametric grid alone, at the worlds reached (cut rule (b))'
    if lost: return ('forward-descriptive' if k == 'TWF' else est), 'the budget ended before its first world, so it has no power estimate (cut rule (b))'
    if k == 'TWF': return ('promotable', 'power at least 0.8 at alpha 0.0125 (2.10)') if b['at']['power'] >= .8 else ('forward-descriptive', 'power below 0.8 at alpha 0.0125 (2.10); its dispersion is synthetic until P0-C1 measures it')
    if len(gaps) == len(K.cells_of('PW')): return est, 'the budget ended before the first world of its parametric grid, on which the gate rests after a cut, so it has no power estimate (cut rule (b))'
    if b is None: return est, f"its two ladders never differ {'on its world set' if complete else 'in the worlds reached (cut rule (b))'}, so its power cannot be measured; MV0 decides whether it runs at all"
    if k in H.ARMS and not inp.cal_h: return est, "L2.C has no complete size-corrected critical value or zero-skill mean for it (cut rule (d))"
    p = b['at']['power']; s = K.se(p, b['n']); near = abs(p - K.GATE) <= 2 * s
    if p < K.GATE: return est, 'binding power below 0.5' + short
    if len(gaps): return est, f'the cut left {len(gaps)} of the {len(K.cells_of("PW"))} cells of PW without a world, so the smallest power over the grid is not known (cut rule (b))'
    if not complete and abs(p - K.GATE) <= 2 * K.se_half(b['n']): return est, 'a power estimate short of its minimum number of worlds and within 2 SE of 0.5 (cut rule (b))'
    if complete and near and capped: return est, 'within 2 SE of 0.5 and the added worlds did not fit the budget (cut rule (b))'
    if k == 'HV2-soft' and soft_merged: return "not run: identical to buy at this size", "'soft' has at least 90% of the full lot on more than half of the scored days (section 7)"
    return ('test, every pass descriptive-only', "L2.C: the program FDR stays above 10% under the tighter screen") if inp.desc else ('test', 'binding power at least 0.5' + short)

# what ended the worlds added to an arm (L2.B; the owner's session on the second check of C2: the arm's row says which)
ADD_NONE, ADD_BUDGET, ADD_MIN, ADD_TWF, ADD_OPEN = 'no cell of this arm asks for more worlds', "the budget (L2.B rule (b)): cells within 2 SE of 0.5 did not get the worlds they asked for", 'the budget (L2.B rule (b)): the minimum pass was cut, so no world was added to any arm', 'not applicable: a fixed number of draws', 'not ended: a cell still asks for more worlds'
def add_cap(n): return f'the cap of {n:,} worlds per cell: its binding power is still within 2 SE of 0.5'

class Result: pass

def analyse(store, inp, need=K.MIN_N, twf=None, lots=None, full=True, capped=(), cut=False, cap=K.MAX_N):
    """every arm's cells, binding cell, MDE80 and label, and the families after the gate. full = False: at delta* only (the rule for added worlds). capped: the
    families whose added worlds did not fit; cut: the budget cut the minimum pass, so an arm may have no world; cap: the most worlds a cell can get"""
    o = Result(); o.cells = {}; o.cut = cut; o.inp = inp; o.need = need; o.twf = twf; o.lots = lots; ds = H.GRID_PT if full else (H.DELTA,); ks = K.GRID if full else (1.,)
    for a in H.ARMS:
        if any((a, t) in store for t in ('PW', 'SR')): o.cells[a] = harvest_arm(a, store, inp, ds)
    for f in FAMS:
        if frame_types(f, store): o.cells.update(frame_cells(f, store, inp, ks))
    if twf: t = [r for r in twf if r['effect'] == K.TWF['delta'] and r['law'] == 'normal']; o.cells['TWF'] = [dict(ty='per-fill draws', cell=i, n=r['worlds'], at=dict(power=r['power'], s3=None, s3i=None, gate=None, sign=None), dispersion=r['dispersion'], low={q['effect']: q['power'] for q in twf if q['law'] == 'normal' and q['dispersion'] == r['dispersion']}, differs=True) for i, r in enumerate(t)]
    merged = bool(lots and next(r for r in lots if r['size_usd'] == 1000 and r['window'] == 'both')['share_days_soft_lot_90pct'] > .5); o.arm = {}
    for a in K.ARMS:
        c = o.cells.get(a['arm'])
        if c is None:
            if cut: lab, why = label(a, None, False, inp, lost=True); o.arm[a['arm']] = dict(b=None, use=[], complete=False, comp={}, mde=None, mde_cell=None, curve=[], label=lab, why=why, lost=True, gaps=())
            continue
        if a['arm'] == 'TWF': b, use, comp, cm = min(c, key=lambda r: r['at']['power']), ['per-fill draws'], True, {}
        else: b, use, comp, cm = binding(c, need_of(need, a['family_key']), K.SETS[a['family_key']])
        e, eb, curve = mde_of(c, use) if full else (None, None, []); gaps = () if comp else pw_gaps(c, K.SETS[a['family_key']]); lab, why = label(a, b, comp, inp, merged, a['family_key'] in capped, gaps); o.arm[a['arm']] = dict(gaps=gaps, b=b, use=use, complete=comp, comp=cm, mde=e, mde_cell=eb, curve=curve, label=lab, why=why)
    for a in K.ARMS:
        if a['arm'] in o.arm: o.arm[a['arm']]['ended'] = ended(o, a, cap, capped)
    o.kept = lambda names: [n for n in names if n in o.arm and o.arm[n]['label'].startswith('test')]; o.after = {}
    if full: after_gate(o, store); o.disp = cmq_dispersion(store, inp, need_of(need, 'CMQ')) if ('CMQ', 'PW') in store else {}
    return o

def after_gate(o, store):
    """the binding power of the arms that stay, with the family's size fixed by them (2.8); the labels do not change with it"""
    hv = o.kept(H.ARMS)
    for a in hv:
        if len(hv) == 4: break
        c = harvest_arm(a, store, o.inp, (H.DELTA,), (tuple(hv),)); b = binding(c, need_of(o.need, a), K.SETS[a])[0]; o.after[a] = b['at']['power'] if b else None
    for f in FAMS:
        lab = G.SPEC[f]['labels']; k = o.kept(lab)
        if not k or len(k) == len(lab): continue
        c = frame_cells(f, store, o.inp, (1.,), members=[lab.index(x) for x in k])
        for a in k: o.after[a] = binding(c[a], need_of(o.need, f), K.SETS[f])[0]['at']['power']

def asks(o, a, cap):
    """(the arm's binding power is within 2 SE of 0.5, its cells within 2 SE of 0.5 that have fewer worlds than the cap)"""
    r = o.arm.get(a['arm']); near = lambda q: abs(q['at']['power'] - K.GATE) <= 2 * K.se(q['at']['power'], q['n'])
    if a['arm'] == 'TWF' or r is None or r['b'] is None or not r['complete'] or not near(r['b']): return False, []
    return True, [q for q in o.cells[a['arm']] if 'at' in q and near(q) and q['n'] < cap]

def ended(o, a, cap, capped):
    """what ended the worlds added to an arm: no cell asks, the cap or the budget"""
    if a['arm'] == 'TWF': return ADD_TWF
    if o.cut: return ADD_MIN
    near, q = asks(o, a, cap); return ADD_NONE if not near else add_cap(cap) if not q else ADD_BUDGET if a['family_key'] in capped else ADD_OPEN

def more(o, have, step=K.STEP, cap=K.MAX_N):
    """L2.B: 400 more worlds while an arm's binding power is within 2 SE of 0.5, up to 2,000: {key: [(type, cell, from, to)]}. The cells whose own power is
    within 2 SE of 0.5 get them, because only they can still bind on the other side of the gate"""
    out = {}
    for a in K.ARMS:
        for q in asks(o, a, cap)[1]: out.setdefault(a['family_key'], set()).add((q['ty'], q['cell'], q['n'], min(q['n'] + step, cap)))
    return {k: sorted(v) for k, v in out.items()}

# ------------------------------------------------------------------ readings beside the registered rules (none of them changes a label)
def readings(store, inp, o):
    out = []
    def low(cells, arm): b, use, _, _ = binding(cells, need_of(o.need, arm), K.SETS[arm]); return b, use
    def add(arm, what, cells, note, grid=True):
        b, use = low(cells, next(a['family_key'] for a in K.ARMS if a['arm'] == arm))
        if b is not None: e, _, curve = mde_of(cells, use) if grid else (None, None, []); out.append(dict(arm=arm, reading=what, power_at_delta_star=b['at']['power'], power_se=K.se(b['at']['power'], b['n']), binding_world=place(b), mde80=mde_text(e, curve, unit(arm)) if grid else None, note=note))
    def hv(arm, what, note, ds=H.GRID_PT, **kw):
        cs = []
        for r in o.cells.get(arm, []):
            q = dict({k: v for k, v in r.items() if k not in ('at', 'curve')}, low={})
            if r['differs']: x = harvest_curve(arm, r['ev'], effects(r['ty'], ds, H.DELTA), (True,), **kw); q['low'] = {d: float(v.min()) for d, v in x.items()}; v = x[H.DELTA]; i = np.unravel_index(int(v.argmin()), v.shape); q['at'] = dict(power=float(v.min()), gate=int(i[1]), sign=H.SIGNS[arm][i[2]], s3i=int(i[3]))
            cs.append(q)
        if cs: add(arm, what, cs, note)
    hv('HV1', 'bar-level matched twin', "the counted reading of section 7 with its own centre and kappa; without the specification curve's other fill rules", match='bar')
    for a in ('HV2-buy', 'HV2-soft'):
        hv(a, 'bar-level matched twin', 'the counted reading of section 7 with its own centre and kappa, without the 0.25% cost rule', match='bar')
        for n in HV2_DAYS: hv(a, f'at least {n} days that matter in each window', f"kappa over the worlds, and the arm only, with at least {n} days in S1i and in S2 on which the difference is at least 2e-5 of the sleeve" + (" (what will be proposed for section 16; owner's session, second check of C1)" if n == 30 else ''), days=n)
        hv(a, 'without the 0.25% cost rule', 'what the cost rule costs', cost_rule=False)
        hv(a, 'the larger kappa on both sides', "the registered rule uses the kappa of the estimate's side; L2.C's program screen uses the larger of the two", larger=True)
    for f, what, note, kw in (('CMQ', 'uncentred', 'the proposal (b) of D-V12-L2-18: the statistic the in-sample run computes', dict(centred=False)),
                              ('CMR', 'event-weighted', 'the proposal (c) of D-V12-L2-18: every event counts once (the ratio of the day sums)', dict(centred=False, src='CME')),
                              ('CMR', 'daily average, centred', 'the other form of the proposal (c): on PW and W0 the daily average less its null mean; SR is left out, because its null mean may not be read', dict(centred=True, types=('PW', 'W0'))),
                              ('TFR', "Holm with L2.C's kappa", 'the proposal of consequence (e): Holm on tests whose critical values are scaled by the worst kappa', dict(proc='holm', kappa=inp.single['TFR'])),
                              ('TFB', "Holm with L2.C's kappa", 'the proposal of consequence (e): Holm on tests whose critical values are scaled by the worst kappa', dict(proc='holm', kappa=inp.single['TFB']))):
        t = frame_types(f, store)
        if not t: continue
        kw = dict(kw); ty = [x for x in kw.pop('types', t) if x in t]; c = frame_cells(f, store, inp, types=ty, **(dict(kw) if f != 'CMR' else dict(kw)))
        for a in G.SPEC[f]['labels']:
            x = c[a]
            if set(ty) != set(K.SETS[f]) and x: b = min(x, key=lambda r: r['at']['power']); e, _, curve = mde_of(x, ty); out.append(dict(arm=a, reading=what, power_at_delta_star=b['at']['power'], power_se=K.se(b['at']['power'], b['n']), binding_world=place(b), mde80=mde_text(e, curve, unit(a)), note=note))
            elif x: add(a, what, x, note)
    for a, (p, half, own) in getattr(o, 'disp', {}).items():
        why = "CMQ's full rule on the same worlds (PW and W0; SR has no centre) with the noise of the differential scaled to this dispersion; the worlds' own is at most " + f'{own:.3f}'
        out += [dict(arm=a, reading=f'dispersion {x:g}', dispersion_kappa=x, power_at_delta_star=p[x][0], power_se=K.se(*p[x][:2]), binding_world=p[x][2], note=why + ('; section 8 planned with 0.3 to 0.8' if x in PLAN_DISP else '')) for x in DISP]; out.append(dict(arm=a, reading='the dispersion that brings the power to 0.5', dispersion_kappa=half_text(half), power_at_delta_star=K.GATE, note=why))
    for r in o.cells.get('MV1', []):
        if r['differs'] and r['ty'] != 'SR':
            for d in (.25, .5):
                for s in (1, -1): out.append(dict(arm='MV1', reading=f'equivalence (TOST at +-1) at a true difference of {s * d:+g} points a year', power_at_delta_star=float(r['ev'].mv1_equivalent(d, s).mean()), binding_world=place(r), note='power of the equivalence claim near its delta* of 0; not computed on SR, which gives the power at the planted alternative only'))
    return out

def mde_text(e, curve, u):
    """the MDE80 in the arm's unit, or why there is none"""
    return e * u if e is not None else ('not reached on the grid' if curve else NO_GRID)

def unit(arm):
    a = next(x for x in K.ARMS if x['arm'] == arm); return 1. if a['family_key'] in H.ARMS + ('TWF',) else G.SPEC[a['family_key']]['unit']

def place(r):
    if r is None: return None
    s = f"{r['ty']}" + (f" cell {r['cell']}" if r['ty'] == 'PW' else ''); a = r.get('at', {})
    if r['ty'] == 'per-fill draws': return f"per-fill draws, dispersion {r['dispersion']:g}"
    if a.get('s3i') is not None: s += f", S3 at {K.S3S[a['s3i']]}"
    if a.get('sign') is not None and len(r.get('te_state') or ()) > 1: g = HV.GATES[a['gate']]; s += f", gate closed {g[0]:.0%} in episodes of {g[1]} days, {'variant' if a['sign'] > 0 else 'gated'} ahead"
    return s

def spans(x):
    """world numbers as text, every one of them: a run of numbers as first-last (detail 5 of D-V12-L2-22 asks for the numbers, and a cell can hold 2,000 worlds)"""
    out = []
    for i in sorted(x):
        if out and i == out[-1][1] + 1: out[-1][1] = i
        else: out.append([i, i])
    return ', '.join(str(a) if a == b else f'{a}-{b}' for a, b in out)
def numbers(note):
    """the world numbers that a row `world_without_a_test` names (the inverse of spans); none when its list is not one of numbers"""
    x = note.partition('world numbers ')[2].split(', '); return [i for y in x for i in range(int(y.split('-')[0]), int(y.split('-')[-1]) + 1)] if all(re.fullmatch(r'\d+(-\d+)?', y) for y in x) else []

def no_test_text(cells):
    """the arm's line on worlds without a test: the cells in which they are more than 1% (owner's session on the check of C2)"""
    x = [f"{r['ty']}" + (f" cell {r['cell']}" if r['ty'] == 'PW' else '') + f" {r['no_test_max']:.1%}" for r in cells if r.get('no_test_max', 0.) > MANY]; more = 'gate state' if any(len(r.get('te_state') or ()) > 1 for r in cells) else ''
    if x: return 'more than 1% of the worlds have no test' + (f' in the worst {more}' if more else '') + ' and count as no pass: ' + ', '.join(x)
    return 'at most 1% of the worlds of every cell' if any(r.get('no_test_worlds') for r in cells) else 'none'

# ------------------------------------------------------------------ the table
def rows(o, store, c1, mu0, reads, extra):
    """power.csv: `kind` tells the rows apart. arm: one row per statistical arm; cell: one per arm and world cell (a cell that a cut left without a world included);
    world_without_a_test: the worlds of a cell in which the arm has no test, by number; state: HV2's grid of gate states; grid: the smallest power per
    effect over the cells outside SR; reading: a rule beside the registered one; critical_value, zero_skill_mean: L2.C's; lots, twf, input, count, runtime"""
    out = []; inp = o.inp
    for a in K.ARMS:
        n = a['arm']; r = o.arm.get(n); b = inp.bars[a['bar_key']]; k = a['family_key']; u = unit(n); d = {x: y for x, y in a.items() if x not in ('family_key', 'bar_key')}; row = dict(kind='arm', **d, seen='seen' if 'seen_bar' in b else 'unseen' if n != 'TWF' else 'forward', bar_N=b['bar_N'], var_sr=b.get('var_sr'), t_dsr=b.get('t_dsr'), seen_bar=b.get('seen_bar'), t_dsr_at_the_1_over_n_floor=b.get('t_dsr_at_the_1_over_n_floor'))
        if k in FAMS: row.update(primary_procedure=inp.proc[k], added_t_of_3=inp.tight if 'seen_bar' not in b else None)
        elif k != 'TWF':
            s = {'HV1': 'hv1', 'HV2-buy': 'hv2_buy', 'HV2-soft': 'hv2_soft'}.get(k); row.update(primary_procedure='holm', added_t_of_3=inp.tight if k != 'HV1' else None)
            lo, hi = inp.cen.mu(s or 'mv1', match='day' if s else 'raw'); row.update(centre_pts_yr=lo * H.PT if k == 'HV1' else f'{lo * H.PT:.6g} | {hi * H.PT:.6g}')
            if s: q = c1['matched_statistics'][f'{s}|day']; row.update(kappa_low=q['kappa_low'], kappa_high=q['kappa_high'] if k != 'HV1' else None, nominal_critical_value=q['nominal'], corrected_critical_value_low=q['corrected_low'], corrected_critical_value_high=q['corrected_high'])
            if k == 'HV1': row.update(critical_value_used=-b['seen_bar'] * inp.cen.kappa('hv1'))
        if r is None: out.append(dict(row, label='not computed')); continue
        row.update(added_worlds_ended_by=r['ended'])
        if r.get('lost'): out.append(dict(row, world_set=' + '.join(K.SETS.get(k, ('per-fill draws',))), world_set_used='none', world_set_complete=False, label=r['label'], reason=r['why'], power_at_delta_star=CUT, mde80=CUT, note=CUT)); continue
        q = r['b']; row.update(world_set=' + '.join(K.SETS.get(k, ('per-fill draws',))), world_set_used=' + '.join(r['use']), world_set_complete=r['complete'], label=r['label'], reason=r['why'])
        if q is None: x = CUT if len(r['gaps']) == len(K.cells_of('PW')) else NO_DIFF; row.update(power_at_delta_star=x, mde80=x, note=CUT if x == CUT else None)
        else:
            row.update(power_at_delta_star=q['at']['power'], power_se=K.se(q['at']['power'], q['n']), binding_world=place(q), worlds_in_the_binding_cell=q['n'], worlds_per_cell_min=min(x['n'] for x in o.cells[n]), mde80=mde_text(r['mde'], r['curve'], u), mde80_unit=a['unit'], mde80_world_set=' + '.join(t for t in r['use'] if t != 'SR'))
            row.update(ir_at_delta_star=ir(a, q, a['delta_star'], q['at']['gate']), mde80_ir=ir(a, r['mde_cell'], r['mde'] * u, gate_at(r['mde_cell'], r['mde']) if k in H.ARMS else None) if r['mde'] is not None else None)
            if k in H.ARMS: row.update(te_pts_yr=te_of(q, q['at']['gate']), te_all_worlds_pts_yr=te_of(q, q['at']['gate'], True), note=TE_NOTE + (COST_NOTE if k in ('HV2-buy', 'HV2-soft') else ''))
            if k == 'TFR':
                for x in o.cells[n]:
                    if 'gain' in x: row.update(realised_gain_on_hw=x['gain'], realised_gain_on_hw_five_frames=x['gain_all'], note=tfr_note(x))
            if k == 'CMR': row.update(delta_star_bp_per_event=a['delta_star'] * q['sigma_bp'] if 'sigma_bp' in q else None, mde80_bp_per_event=r['mde'] * u * r['mde_cell']['sigma_bp'] if r['mde'] is not None and 'sigma_bp' in r['mde_cell'] else mde_text(None, r['curve'], u), note=CMR_NOTE)
            if k == 'CMQ': z = [x['dispersion'] for x in o.cells[n] if 'dispersion' in x]; row.update(note=cmq_note(z) if z else None)
            if n in getattr(o, 'disp', {}): pw, half, _ = o.disp[n]; row.update({f'power_at_dispersion_{x:g}': pw[x][0] for x in PLAN_DISP}, dispersion_at_power_0_5=half_text(half))
            row.update(power_in_the_family_after_the_gate=o.after.get(n, q['at']['power'] if r['label'].startswith('test') else None))
        if n != 'TWF': row.update(worlds_without_a_test=no_test_text(o.cells[n]))
        out.append(row)
    for a in K.ARMS:
        for r in o.cells.get(a['arm'], []):
            n = a['arm']
            if n == 'TWF': continue
            sr = r['ty'] == 'SR'; mn = need_of(o.need, a['family_key']); mn = mn[r['ty']] if isinstance(mn, dict) else mn
            row = dict(kind='cell', arm=n, **K.cell_info(r['ty'], r['cell']), worlds=r['n'], minimum=mn, note=f"{r['n']} of {mn} worlds: L2.B cut rule (b)" if r['n'] < mn else None); q = r.get('at')
            if q: row.update(power_at_delta_star=q['power'], power_se=K.se(q['power'], r['n']), power_s3_sigma_2_5=q['s3'][0], power_s3_sigma_4_0=q['s3'][1], binding_world=place(r), ir_at_delta_star=ir(a, r, a['delta_star'], q['gate']))
            else: row.update(power_at_delta_star=NO_DIFF)
            if 'multiplicative' in r: row.update(power_under_a_multiplicative_plant=r['multiplicative'])
            if 'gain' in r: row.update(realised_gain_on_hw=r['gain'], realised_gain_on_hw_five_frames=r['gain_all'])
            if sr: row.update(mde80=ONLY_SR, mean_at_effect_0_uncentred=NOT_SR)
            elif r['low']: e = K.mde(sorted(r['low']), [r['low'][k] for k in sorted(r['low'])]); row['mde80'] = e * unit(n) if e is not None else 'not reached on the grid'
            row['rate_at_effect_0'] = NOT_SR if sr else r['low'].get(0.)
            if q and len(r.get('te_state') or ()) > 1: row['te_binding_state_pts_yr'] = te_of(r, q['gate']); row['te_binding_state_all_worlds_pts_yr'] = te_of(r, q['gate'], True)
            if 'no_test_max' in r: row['share_of_worlds_without_a_test'] = r['no_test_max']
            for k in ('te', 'te_p10', 'te_p90', 'te_85', 'te_250', 'te_all', 'te_85_all', 'te_250_all'):
                if k in r: row[f"{k.replace('_all', '_all_worlds')}_pts_yr"] = r[k] if r['differs'] else NO_DIFF
            if 'days' in r: row['share_of_worlds_without_a_variance'] = r['no_test']; row['share_of_days_that_differ'] = float(np.mean(r['days']))
            for k in ('dispersion', 'design_effect', 'events', 'event_sd', 'event_day_share', 'dropped', 'se1', 'episode_days', 'sigma_bp', 't', 'ceiling', 'mean_at_0'):
                if k in r: row[{'se1': 'mean_standard_error', 'mean_at_0': 'mean_at_effect_0_uncentred', 'dropped': 'events_dropped', 'dispersion': 'dispersion_kappa', 'episode_days': 'mean_episode_days', 'sigma_bp': 'mean_sigma_rem_bp', 't': 'median_pooled_t_at_delta_star', 'ceiling': 'largest_pooled_t_a_multiplicative_gain_can_reach'}.get(k, k)] = r[k]
            for k, v in r.get('episodes', {}).items(): row[f'episodes_{k}_p01'], row[f'episodes_{k}_median'] = v
            out.append(row)
            for w, x in r.get('no_test_worlds', {}).items(): out.append(dict(kind='world_without_a_test', arm=n, **K.cell_info(r['ty'], r['cell']), worlds=len(x), reason=w.replace('TFN', "HW's noise construction: "), note=('the sign of this window is not defined, so the member does not pass (for an S3 segment: at its sigma-bar)' if w == K.NO_WINDOW else 'no pass (without a variance: the ladder and its twin do not differ in this world)' if a['family_key'] in H.ARMS else 'no pass for any member of the family') + '; world numbers ' + spans(x)))
        if o.cut and a['arm'] != 'TWF':
            have = {(r['ty'], r['cell']) for r in o.cells.get(a['arm'], [])}; mn = need_of(o.need, a['family_key'])
            out += [dict(kind='cell', arm=a['arm'], **K.cell_info(t, c), worlds=0, minimum=mn[t] if isinstance(mn, dict) else mn, power_at_delta_star=CUT, mde80=ONLY_SR if t == 'SR' else CUT, rate_at_effect_0=NOT_SR if t == 'SR' else CUT, note='no world: L2.B cut rule (b)') for t in K.SETS[a['family_key']] for c in K.cells_of(t) if (t, c) not in have]
    for n in ('HV2-buy', 'HV2-soft'):
        for r in o.cells.get(n, []):
            x = r['curve'].get(H.DELTA)
            if x is None: continue
            for g, (sh, m) in enumerate(HV.GATES):
                for i, s in enumerate(H.SIGNS[n]): p = float(x[:, g, i].min()); out.append(dict(kind='state', arm=n, **K.cell_info(r['ty'], r['cell']), worlds=r['n'], gate_closed_share=sh, gate_episode_days=m, side='variant ahead' if s > 0 else 'gated ahead', power_at_delta_star=p, power_se=K.se(p, r['n']), te_pts_yr=r['te_state'][g], te_all_worlds_pts_yr=r['te_state_all'][g], share_of_days_that_differ=float(r['days'][g])))
    for a in K.ARMS:
        r = o.arm.get(a['arm'])
        if r: out += [dict(kind='grid', arm=a['arm'], effect=k * unit(a['arm']), unit=a['unit'], power=p, note='the smallest over the cells of the world set' + (' (without SR, which gives the power at delta* only)' if 'SR' in r['use'] else '')) for k, p in r['curve']]
    out += [dict(kind='reading', **r) for r in reads] + c1_rows(c1, mu0)
    out += [dict(kind='lots', **r) for r in o.lots or ()] + [dict(kind='twf', **{('power_at_the_effect' if k == 'power' else k): v for k, v in r.items()}) for r in o.twf or ()]
    return out + list(extra)

def c1_rows(c1, mu0):
    """L2.C's size-corrected critical values, zero-skill means and centres, as rows of power.csv"""
    out = []
    for k, q in c1['matched_statistics'].items():
        s, m = k.split('|'); base = dict(kind='critical_value', statistic=s, match=m, nominal_critical_value=q['nominal']); f = lambda x: dict(corrected_critical_value_low=x['corrected_low'], corrected_critical_value_high=x['corrected_high'], kappa_low=x['kappa_low'], kappa_high=x['kappa_high'], kappa=x['kappa'])
        out.append(dict(base, basis='binding: the more extreme of the two sets', **f(q), complete=q['complete'])); out += [dict(base, basis=w, **f(x)) for w, x in q['two_sets'].items()] + [dict(base, basis='reading, not registered: ' + w, **f(x)) for w, x in q['readings_not_registered'].items()]
    for q in c1['matched_statistics_at_85_and_250_usd'].values(): out.append(dict(kind='critical_value', statistic=q['statistic'], match=q['match'], n_rule=q['n_rule'], size_usd=q['size_usd'], basis='account sizes beside the deciding one', nominal_critical_value=q['nominal'], corrected_critical_value_low=q['corrected_low'], corrected_critical_value_high=q['corrected_high'], kappa_low=q['kappa_low'], kappa_high=q['kappa_high'], kappa=q['kappa'], complete=q['complete']))
    for f, q in c1['frame_families'].items(): out += [dict(kind='critical_value', statistic=f'{f}: {m}', basis="reading, not registered: kappa of the member's own bootstrap test (L2.C, consequence (e))", kappa=x['kappa'], note=f"worst world type {x['worst_world_type']}; the registered procedure is {q['primary']}") for m, x in q.get('single_tests', {}).get('registered', {}).get('kappa_in_the_worst_world_type', {}).items()]
    return out + [dict(kind='zero_skill_mean', **r) for r in mu0] + [dict(kind='zero_skill_centre', statistic=k, mu0_most_negative_pts_yr=v['centre_most_negative'], mu0_least_negative_pts_yr=v['centre_least_negative']) for k, v in c1['zero_skill_extremes_pts_yr'].items()]

# ------------------------------------------------------------------ acceptance K9
class Row(dict):
    """a row of power.csv. A column that no row of the run fills is not in the file: these are missing when a cut (L2.B rule (b)) came before the first world of every
    harvest and frame arm (the last one when it came before TWF's draws too), and read as empty then. Any other column that is missing is an error"""
    MAYBE = ('share_of_worlds_without_a_test', 'worlds_without_a_test', 'mean_at_effect_0_uncentred', 'mde80_world_set', 'worlds_in_the_binding_cell')
    def __missing__(self, k):
        if k in self.MAYBE: return ''
        raise KeyError(k)

def k9(text, mu0, c1, bars):
    """K9: (all passed, {check: bool}) of the bytes of power.csv against L2.C's outputs and L2's bars"""
    R = [Row(r) for r in csv.DictReader(io.StringIO(text))]; by = lambda k: [r for r in R if r['kind'] == k]; A = by('arm'); near = lambda x, y: x != '' and abs(float(x) - float(y)) <= 1e-8 * max(1., abs(float(y))); c = {}
    c['one row per statistical arm'] = sorted(r['arm'] for r in A) == sorted(a['arm'] for a in K.ARMS) and len(A) == K.N_ARMS; cut = any(r['statistic'] == 'minimum' for r in by('cut')); left = lambda r: r['power_at_delta_star'] == CUT       # left out by a recorded cut of the minimum pass (L2.B rule (b)): a row that says so
    c['every arm has a power and a label'] = all(r['power_at_delta_star'] != '' and r['label'] not in ('', 'not computed') and (not left(r) or (cut and r['label'] in (ESTIMATE, 'forward-descriptive') and 'cut rule (b)' in r['reason'])) for r in A)
    e = lambda r: r['added_worlds_ended_by']; any_cut = any(r['statistic'] in ('minimum', 'more') for r in by('cut')); half = lambda r: r['world_set_complete'] == 'True' and r['power_se'] != '' and abs(float(r['power_at_delta_star']) - K.GATE) <= 2 * float(r['power_se']) - 1e-6       # within 2 SE of 0.5
    c["every arm's row says what ended its added worlds"] = all((r['arm'] == 'TWF') == (e(r) == ADD_TWF) and (e(r) in (ADD_NONE, ADD_TWF) or (e(r) == ADD_MIN and cut) or (e(r) == ADD_BUDGET and any_cut) or (r['worlds_in_the_binding_cell'] != '' and e(r) == add_cap(int(r['worlds_in_the_binding_cell'])))) and not (e(r) == ADD_NONE and half(r)) for r in A)
    seen = [(a, r) for a in K.ARMS for r in A if r['arm'] == a['arm'] and 'seen_bar' in bars[a['bar_key']]]; c["each seen family's bar N, var_sr and t_DSR"] = len(seen) == 7 and all(near(r[k], bars[a['bar_key']][k]) for a, r in seen for k in ('bar_N', 'var_sr', 't_dsr'))
    V = {(r['statistic'], r['match']): r for r in by('critical_value') if r['basis'].startswith('binding')}; c['every size-corrected critical value'] = set(V) == {tuple(k.split('|')) for k in c1['matched_statistics']} and all(near(V[tuple(k.split('|'))][f'corrected_critical_value_{s}'], q[f'corrected_{s}']) for k, q in c1['matched_statistics'].items() for s in ('low', 'high'))
    B = {(r['statistic'], r['n_rule'], r['size_usd'], r['match']): r for r in by('critical_value') if r['basis'].startswith('account sizes')}; q2 = c1['matched_statistics_at_85_and_250_usd']; c['every size-corrected critical value at 85 and 250 USD'] = set(B) == {tuple(k.split('|')) for k in q2} and all(near(B[tuple(k.split('|'))][f'corrected_critical_value_{s}'], q[f'corrected_{s}']) for k, q in q2.items() for s in ('low', 'high'))
    Z = by('zero_skill_mean'); same = lambda x, y: x == y or (x not in ('', NO_DIFF) and y not in ('', NO_DIFF) and near(x, y)); c['every zero-skill mean'] = len(Z) == len(mu0) and all(same(x[f'mu0_cell{q}_pts_yr'], y[f'mu0_cell{q}_pts_yr']) for x, y in zip(Z, mu0) for q in W.DRIFTLESS)
    sets = {(r['arm'], r['world_type'], r['cell']) for r in by('cell')}; want = {(a['arm'], t, str(q)) for a in K.ARMS if a['arm'] != 'TWF' for t in K.SETS[a['family_key']] for q in K.cells_of(t)}; c["CMQ's power beside at the planning dispersions"] = all(left(r) or all(r[f'power_at_dispersion_{x:g}'] != '' for x in PLAN_DISP) and r['dispersion_at_power_0_5'] != '' for r in A if r['arm'].startswith('CMQ')); named = {(r['arm'], r['world_type'], r['cell']) for r in by('world_without_a_test')}; hit = [r for r in by('cell') if r['share_of_worlds_without_a_test'] not in ('', '0.0', '0')]; line = {r['arm']: r['worlds_without_a_test'] for r in A}; c['worlds without a test named, and over 1% of a cell in the arm\'s row'] = {(r['arm'], r['world_type'], r['cell']) for r in hit} == named and all(('more than 1%' in line[r['arm']]) for r in hit if float(r['share_of_worlds_without_a_test']) > MANY) and all(x != '' or a == 'TWF' or cut for a, x in line.items()); by_no = {}
    for r in by('world_without_a_test'): by_no.setdefault((r['arm'], r['world_type'], r['cell']), {}).setdefault(r['reason'].partition(', gate closed ')[2], []).append(r)
    whole = lambda r: max((len({i for x in q for i in numbers(x['note'])}) for q in by_no.get((r['arm'], r['world_type'], r['cell']), {}).values()), default=0) == round(float(r['share_of_worlds_without_a_test']) * int(r['worlds']))      # HV2: the gate state with the most of them, which the share is taken from
    c['every world without a test named by its number'] = all(len(numbers(r['note'])) == int(r['worlds']) for r in by('world_without_a_test')) and all(whole(r) if r['share_of_worlds_without_a_test'] != '' else (r['worlds'] == '0' or r['power_at_delta_star'] == NO_DIFF) for r in by('cell')); c['every cell of the world sets printed'] = sets == want and len(by('cell')) == len(want) and all(r['power_at_delta_star'] != '' and (not left(r) or (cut and r['worlds'] == '0')) for r in by('cell')); c['every cell at its minimum number of worlds, or a recorded cut'] = all(int(r['worlds']) >= int(r['minimum']) or (cut and 'cut rule (b)' in r['note']) for r in by('cell')); c["TFR's realised gain on HW beside its power"] = all(r['realised_gain_on_hw'] != '' for r in by('cell') if r['world_type'] == 'HW' and r['worlds'] != '0' and r['share_of_worlds_without_a_test'] not in ('1.0', '1')); c['no SR cell for TFR or TFB'] = not any(r['world_type'] == 'SR' and r['arm'].startswith(('TFR', 'TFB')) for r in by('cell'))
    sr = [r for r in by('cell') if r['world_type'] == 'SR']; c['no statistic at effect 0 from SR'] = all(r['rate_at_effect_0'] == NOT_SR and r['mean_at_effect_0_uncentred'] in ('', NOT_SR) for r in sr); c['SR gives the power at delta* only'] = all(r['mde80'] == ONLY_SR for r in sr) and not any('SR' in r['mde80_world_set'] for r in A) and all('without SR' in r['note'] for r in by('grid') if any(a['arm'] == r['arm'] and 'SR' in a['world_set_used'] for a in A)) and not any(r['reading'].startswith('equivalence') and r['binding_world'].startswith('SR') for r in by('reading')); c['world counts and run times'] = bool(by('count')) and bool(by('runtime')); c["L2.C's output hashes"] = any(r['statistic'].endswith('L2C.json') and len(r['sha256']) == 64 for r in by('input')); return all(c.values()), c
