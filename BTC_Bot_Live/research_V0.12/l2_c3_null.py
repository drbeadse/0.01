"""L2.N, component C3 of batch L2 (PREREG-2 section 3): the size of the group-sequential test on the construction-free null, the common scale factor of
the boundaries, and the four re-tests of D5's machinery (D5.1, D5.4, D5.5, D5.6). Synthetic outcomes only; see l2_c3_worlds.py for the worlds.

The boundaries. The null pass rate of a world type is the share of its first 2,000 worlds in which the bare one-sided test (26 looks, no harm stop, no
futility, no calendar floor) crosses the nominal boundary at the record's alpha. If every zero-inflated type is at or below alpha the nominal
boundaries of D5 stand; otherwise every boundary is multiplied by one factor, the smallest at which the worst type is at or below alpha. The
levels: the slots' 0.05 and 0.0125, HVG's 0.025, and the levels a pool's recycling can produce (0.0375, 0.01875, 0.05 / 3). The worlds after
the first 2,000 never decide; the same boundaries are read on them as a check on worlds that did not set the factor.

The re-tests keep D5's registered rules and D5's readings of them (its 95% Monte Carlo band around 0.05 at the number of runs, simultaneous bands per look,
two paired standard errors), at D5's 10,000 runs, on the new null: D5's three bootstraps of the published pairs are replaced by the block sign-flip
worlds on the same pairs and by D5's three synthetic correlated worlds. IR is in units of each world type's own SD, proportional plants at c < 1.
D5.1 and D5.4 are read with the boundaries that L2.N writes; the nominal ones and PREREG-2's stricter reading (point estimate <= 0.05) stand beside."""
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np
import l2_c3_stats as S, l2_c3_worlds as W

ALPHAS = (.05, .0375, .025, .01875, .05 / 3, .0125); DECIDE = 2000; IRS = (0, 1, 2, 3); HORIZONS = (365, 730)
def akey(a): return f'{a:.6g}'
D5_SEED = 20261221                                                               # b_D5.SEED: a replay of a V0.11 value uses its recorded seed (D-V12-L2-5)
KINDS = ('iid', 'nw10', 'weekly', 'fbB1', 'fbB2', 'fbQ1', 'fbQ2')
METHODS = {'fixed-b 0.1, tLD (registered)': ('fbB1', 'tLD'), 'fixed-b 0.1, zLD': ('fbB1', 'zLD'), 'fixed-b 0.1, tLD from day 56': ('fbB1', 'tLD56'), 'fixed-b 0.1, zCal': ('fbB1', 'zCal'),
           'fixed-b 0.2, tLD': ('fbB2', 'tLD'), 'QS 0.1, tLD': ('fbQ1', 'tLD'), 'QS 0.2, tLD': ('fbQ2', 'tLD'), 'Newey-West 10, zLD': ('nw10', 'zLD'), 'weekly sums, Student': ('weekly', 'tStud'), 'iid, zLD': ('iid', 'zLD'), 'iid, Student': ('iid', 'tStud')}
REGISTERED = 'fixed-b 0.1, tLD (registered)'; CANDS = ('zLD', 'tLD', 'tLD56', 'zCal')
BOUNDS = os.path.join(HERE, 'cache', 'c3', 'boundaries.json')

OFF_LOOKS = 14 + 28 * np.arange(26)                                             # D5's sensitivity case: a start 14 days before a grid date

# ------------------------------------------------------------------ the nominal boundaries (built once by prepare)
def nominal_at(days, alpha, draws=40_000):
    """the registered method's boundaries for a record whose looks fall on `days` after its start (information = day / last look), from D5's own null
    draws. FW calls it for a record whose first grid date is not 28 days after its start, and multiplies by L2.N's factor"""
    days = np.asarray(days, int); k = (tuple(days), draws)
    if k not in _Q: _Q.clear(); _Q[k] = S.q_draws(days, draws, D5_SEED + 700)
    return [S.fb_map(c, _Q[k][int(n)]) for c, n in zip(S.ld_bounds(days / days[-1], alpha), days)]
_Q = {}

def bounds_build(path=BOUNDS):
    """D5's stored boundaries (every method at 0.05; the boundary methods at 0.025 and 0.0125) and, by a replay of D5's own draws at D5's recorded
    seed, the registered method at the levels that recycling needs. The replay must give D5's stored values at 0.05, 0.025 and 0.0125"""
    d = json.load(open(W.D5_JSON, encoding='utf-8'))['log']; b = d['boundaries']; ch = json.load(open(W.D5_CHOICES, encoding='utf-8')); Q = S.q_draws(S.LOOKS, 40_000, D5_SEED + 700); t = {}; worst = 0.
    for a in ALPHAS:
        z = S.ld_bounds(S.INFO, a); t[akey(a)] = [S.fb_map(c, Q[int(n)]) for c, n in zip(z, S.LOOKS)]; old = ch['boundaries_t_scale'].get(repr(a))
        if old is not None: worst = max(worst, float(np.abs(np.array(t[akey(a)]) / np.array(old) - 1).max())); t[akey(a)] = list(old)
    if worst > 1e-9: raise RuntimeError(f"D5's boundaries are not reproduced (largest relative difference {worst:.1e})")
    off = {}
    for a in (.05, .025, .0125): off[akey(a)] = nominal_at(OFF_LOOKS, a)
    w = float(np.abs(np.array(off[akey(.05)]) / np.array(b['off_tLD']) - 1).max())
    if w > 1e-9: raise RuntimeError(f"D5's boundaries for a start between two grid dates are not reproduced ({w:.1e})")
    m = {n: {akey(a): b['t'][f'{k}|L26|{c}|{a}'] for a in (.05, .025, .0125) if f'{k}|L26|{c}|{a}' in b['t']} for n, (k, c) in METHODS.items()}; r = d['inputs']['rstar']
    out = dict(nominal=t, off=off, methods=m, rstar={h: r[h]['r'] for h in ('365', '730')}, d5_fixed_cv={str(n): {k: b['fixed_cv'][str(n)][k] for k in ('nw10', 'fbB1')} for n in HORIZONS}, seed_of_the_replay=D5_SEED + 700, replay_max_rel_diff=0. if worst < 1e-12 else worst)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8') as f: json.dump(out, f, indent=1)
    os.replace(path + '.tmp', path); print(f"[C3] nominal boundaries at {len(ALPHAS)} levels; D5's stored ones reproduced (largest relative difference {worst:.1e})"); return out

_B = {}
def nominal():
    if not _B:
        x = json.load(open(BOUNDS, encoding='utf-8')); _B.update(nominal={k: np.array(v, float) for k, v in x['nominal'].items()}, off={k: np.array(v, float) for k, v in x['off'].items()}, methods={n: {a: np.array(v, float) for a, v in m.items()} for n, m in x['methods'].items()}, rstar={int(h): v for h, v in x['rstar'].items()}, cv=x['d5_fixed_cv'])
    return _B

# ------------------------------------------------------------------ one unit: worlds a .. b-1 of one type
def null_unit(name, a, b):
    """everything L2.N reads from a world: the t at the 26 looks per variance method at effect 0 and at IR 1-3, the single tests on days 365 and 730, the
    largest log mSPRT within them (three mixing scales, both directions), the kill days of the harm e-process and the promotion e-process at the looks"""
    sf = name in W.SF; r = [W.world(name, w, alt=sf) for w in range(a, b)]; X0 = S.dust(np.array([x[0] for x in r])); n = len(X0); B = nominal(); rs = (S.R_MIX, B['rstar'][365], B['rstar'][730])
    out = dict(worlds=np.arange(a, b), volday=np.array([x[1] for x in r]), mean_x=X0[:, :728].mean(1), mean_abs=np.abs(X0[:, :728]).mean(1), T=np.empty((n, len(IRS), S.K), np.float32), fix=np.empty((n, len(IRS), 2, 2), np.float32), ms=np.empty((n, 3, 2, 2, len(IRS)), np.float32), kill=np.empty((n, len(IRS)), np.int16))
    M, SE = S.look_stats(X0, S.LOOKS, KINDS); out.update({f'T0_{k}': S.tstat(M, SE[k]).astype(np.float32) for k in KINDS if k != 'fbB1'}); out['zero28'] = (X0[:, :28] == 0).all(1)
    if sf: out['T0_alt'] = S.look_t(S.dust(np.array([x[2] for x in r]))).astype(np.float32)
    out['E0'] = S.wr_daily(X0)[:, S.LOOKS - 1].astype(np.float32)
    for j, ir in enumerate(IRS):
        lv = W.level(name, ir); X = W.plant(name, X0, lv); out['T'][:, j] = S.tstat(M, SE['fbB1']) if ir == 0 else S.look_t(X); Y = -(X if ir == 0 else W.plant(name, X0, -lv)); out['kill'][:, j] = S.kill_day(Y)
        for h, d in enumerate(HORIZONS): m, se = S.stats_at(X, d, ('fbB1', 'nw10')); out['fix'][:, j, h, 0] = S.tstat(m, se['fbB1']); out['fix'][:, j, h, 1] = S.tstat(m, se['nw10'])
        for s, Z in enumerate((X, Y)):
            q, m, v, _, _ = S.running(Z)
            for i, rr in enumerate(rs):
                le = S.msprt_loge(q, m, v, rr)
                for h, d in enumerate(HORIZONS): out['ms'][:, i, h, s, j] = S.msprt_maxloge(le, m, q, d)
    return out

# ------------------------------------------------------------------ the boundaries of L2.N
def calibrate(st, decide=DECIDE, need=DECIDE):
    """{alpha: nominal, factor, final boundaries, the rates per type, the worst type} from the first `decide` worlds of every zero-inflated type, and
    whether the null is calibrated: every type has its `need` worlds and a finite factor was found"""
    nom = nominal()['nominal']; miss = [n for n in W.ZERO_INFLATED if n not in st or len(st[n]['T']) < need]; have = [n for n in W.ZERO_INFLATED if n in st]; out = {}; prev = None
    for a in ALPHAS:
        k = akey(a); b = nom[k]; per = {}
        for n in have: f, rate = S.scale_factor(st[n]['T'][:decide, 0], b, a); per[n] = dict(worlds=len(st[n]['T'][:decide]), rate=rate, se=S.se(rate, len(st[n]['T'][:decide])), factor=f)
        f = max([1.] + [q['factor'] for q in per.values()]); raised = False
        if prev is not None and (f * b < prev).any(): f = float(np.ceil((prev / b).max() * 1e6) / 1e6); raised = True        # a smaller level never has a lower boundary (the order that recycling needs)
        fin = f * b; prev = fin; worst = max(per, key=lambda n: (per[n]['factor'], per[n]['rate'])) if per else None
        for n in have: T0 = st[n]['T'][:decide, 0]; per[n]['rate_final'] = float((S.crossing(T0, fin) < S.K).mean()); chk = st[n]['T'][decide:, 0]; per[n].update(check_worlds=len(chk), check_nominal=float((S.crossing(chk, b) < S.K).mean()) if len(chk) else None, check_final=float((S.crossing(chk, fin) < S.K).mean()) if len(chk) else None)
        out[k] = dict(alpha=a, factor=f, nominal=b.tolist(), final=fin.tolist(), worst=worst, failing=[n for n in per if per[n]['rate'] > a], raised_for_order=raised, types=per)
    return out, dict(calibrated=not miss, types_short_of_their_worlds=miss)

DENSE_LIKE = 'the loss differential of a forecast (TFR, CMQ and TFB at 0.0125)'
def dense_check(st, cal):
    """the worlds without zero days at the final boundaries, over every world of the run. They never decide (D-V12-L2-23, reading 1); the owner's session asked
    for a sentence of its own when one of them passes too often there, because a record whose series is dense resembles them more than a zero-inflated type.
    'Too often' is the text's own rule for a type, a point estimate above alpha; whether it is more than 2 SE above stands beside, and the factor that
    these types would have set from the worlds that decide (printed, never used). `sentence` covers the six levels; by_alpha holds one sentence per level,
    written also when no type passes too often (the owner's session on the check of C3)"""
    have = [n for n in W.DENSE if n in st]; miss = [n for n in W.DENSE if n not in st]; out = {}; say = []
    for a in ALPHAS:
        k = akey(a); per = {}
        for n in have: T0 = st[n]['T'][:, 0]; p = float((S.crossing(T0, cal[k]['final']) < S.K).mean()); e = S.se(p, len(T0)); per[n] = dict(worlds=len(T0), rate_final=p, se=e, above_alpha=p > a + 1e-12, above_by_more_than_2_se=p - 2 * e > a)
        bad = [n for n in have if per[n]['above_alpha']]; out[k] = dict(alpha=a, types=per, too_often=bad, factor_they_would_need=max([1.] + [S.scale_factor(st[n]['T'][:DECIDE, 0], np.array(cal[k]['nominal']), a)[0] for n in have]) if have else None)
        names = ', '.join(f"{n} in {per[n]['rate_final']:.4f} of its {per[n]['worlds']} worlds ({'more' if per[n]['above_by_more_than_2_se'] else 'not more'} than 2 SE above)" for n in bad)
        if bad: say.append(f'at alpha {k} {names}')
        out[k]['sentence'] = (f'At alpha {k} it is not known whether a world type without zero days passes too often at the final boundaries: the run was cut before any world of these types.' if not have else
                              (f'At alpha {k} world types without zero days pass more often than alpha at the final boundaries: {names}.' if bad else f"At alpha {k} no world type without zero days ({', '.join(have)}) passes more often than alpha at the final boundaries.") + (f" Without any world, so not known: {', '.join(miss)}." if miss else ''))
    gap = f" Without any world, so not known: {', '.join(miss)}." if miss else ''
    if not have: text = 'Whether a world type without zero days passes too often at the final boundaries is not known: the run was cut before any world of these types.'
    elif say: text = f"World types without zero days pass more often than alpha at the final boundaries: {'; '.join(say)}. They do not set the boundaries, but a record whose series is dense, such as {DENSE_LIKE}, resembles them more than a zero-inflated type, so its false-pass rate can lie above its alpha by as much.{gap}"
    else: text = f"No world type without zero days ({', '.join(have)}) passes more often than alpha at the final boundaries, at any of the {len(ALPHAS)} levels.{gap}"
    return dict(sentence=text, by_alpha=out, types_without_worlds=miss)

def size_better(st, cal):
    """does another boundary or variance method keep size better in every world (the text's condition for an amendment)? The excess of a method in a type
    is its pass rate above alpha, over every world of the type. 'in every world': less excess than the registered method in every type;
    'nowhere_worse': more excess nowhere and less in at least one type (printed, no switch)"""
    m = nominal()['methods']; out = {}
    for a in (.05, .025, .0125):
        k = akey(a); have = [n for n in W.ZERO_INFLATED if n in st]; ex = {}; rate = {}
        for q, (kind, _) in METHODS.items():
            if k not in m[q]: continue
            rate[q] = {n: float((S.crossing(st[n]['T'][:, 0] if kind == 'fbB1' else st[n][f'T0_{kind}'], m[q][k]) < S.K).mean()) for n in have}; ex[q] = {n: max(0., v - a) for n, v in rate[q].items()}
        base = ex[REGISTERED]; oth = [q for q in ex if q != REGISTERED]
        out[k] = dict(rates=rate, in_every_world=[q for q in oth if have and all(ex[q][n] < base[n] for n in have)], nowhere_worse=[q for q in oth if have and all(ex[q][n] <= base[n] for n in have) and any(ex[q][n] < base[n] for n in have)])
    return out

# ------------------------------------------------------------------ the re-tests
DEC1 = W.SF + W.SYN; DEC5 = ('iid', 't3') + DEC1; DEC6 = ('iid', 't3', 'garch') + DEC1; ADOPTED = 'final'
def paired_se(a, b): d = a.astype(float) - b.astype(float); return float(d.std(ddof=1) / math.sqrt(len(d))) if len(d) > 1 else float('nan')

def retest_51(st, bounds):
    """the group-sequential test with futility against the size-adjusted mSPRT over 730 days, at one boundary"""
    out = {}
    for n in st:
        T, ms = st[n]['T'], st[n]['ms'][:, 0, 1, 0]; R = len(T); g0 = S.gst_pass(T[:, 0], bounds, fut_from=S.FUT_FROM); fp = float(g0.mean()); m0 = ms[:, 0]; thr = float(np.quantile(m0, 1 - fp)) if fp > 0 else float(np.max(m0[np.isfinite(m0)], initial=-1.) + 1e-9)
        row = dict(worlds=R, false_pass=fp, false_pass_without_futility=float(S.gst_pass(T[:, 0], bounds).mean()), size=fp <= S.d5_band(R), size_point=fp <= .05); ok = True
        for ir in (1, 2, 3): g = S.gst_pass(T[:, ir], bounds, fut_from=S.FUT_FROM); s = ms[:, ir] >= thr; d = float(g.mean() - s.mean()); e = paired_se(g, s); ok &= d >= -2 * e; row[f'IR{ir}'] = dict(gst=float(g.mean()), msprt_size_adjusted=float(s.mean()), msprt_e20=float((ms[:, ir] >= math.log(20.)).mean()), difference=d, paired_se=e)
        out[n] = dict(row, power=bool(ok))
    return out

def retest_54(st, bounds, cv):
    """fixed-b against Newey-West: the single tests on days 365 and 730, the group-sequential false pass within them, and the power at IR 1 and 2"""
    out = {}
    for n in st:
        T, F = st[n]['T'], st[n]['fix']; R = len(T); lim = S.d5_band(R); fp = {str(h): float((F[:, 0, i, 0] >= cv).mean()) for i, h in enumerate(HORIZONS)}; g = {str(h): float(S.gst_pass(T[:, 0], bounds, last=l, fut_from=S.FUT_FROM).mean()) for h, l in ((365, 12), (730, S.K - 1))}
        pw = {f'{h}|IR{ir}': dict(fixed_b=float((F[:, ir, i, 0] >= cv).mean()), nw10=float((F[:, ir, i, 1] >= 1.6449).mean())) for i, h in enumerate(HORIZONS) for ir in (1, 2)}
        out[n] = dict(worlds=R, fixed_false_pass=fp, nw10_false_pass={str(h): float((F[:, 0, i, 1] >= 1.6449).mean()) for i, h in enumerate(HORIZONS)}, gst_false_pass=g, size=all(v <= lim for v in (*fp.values(), *g.values())), size_point=all(v <= .05 for v in (*fp.values(), *g.values())), power=all(v['fixed_b'] >= .9 * v['nw10'] for v in pw.values()), powers=pw)
    return out

def retest_55(st, extra):
    """D5.5's four candidates on the fixed-b statistic at 0.05: the overall pass rate, and the cumulative crossings by look inside the exact band of the
    spending function. extra: {name: boundaries} read beside (L2.N's final ones)"""
    m = nominal()['methods']; sp = S.ld_spend(S.INFO, .05); C = {c: next(m[q][akey(.05)] for q, (k, x) in METHODS.items() if k == 'fbB1' and x == c) for c in CANDS}; out = {}
    for n in st:
        T0 = st[n]['T'][:, 0]; R = len(T0); row = {}
        for c, b in {**C, **extra}.items():
            fc = S.crossing(T0, b); cnt = np.array([(fc <= k).sum() for k in range(S.K)]); band = [S.binom_band(p, R) for p in (np.r_[0., sp[1:]] if c == 'tLD56' else sp)]; bad = [k + 1 for k, (x, (lo, hi)) in enumerate(zip(cnt, band)) if not lo <= x <= hi]
            above = [k + 1 for k, (x, (_, hi)) in enumerate(zip(cnt, band)) if x > hi]; row[c] = dict(overall=float(cnt[-1] / R), first_looks=[float(v / R) for v in cnt[:3]], within_365=float(cnt[12] / R), size=bool(cnt[-1] / R <= S.d5_band(R)), size_point=bool(cnt[-1] / R <= .05), looks_outside=bad, looks_above=above, valid=bool(cnt[-1] / R <= S.d5_band(R) and not bad))
        out[n] = dict(worlds=R, candidates=row)
    return out

def retest_56(st):
    """the mixing scale r* of Johari et al. against 0.1 for the daily-read mSPRT at e >= 20: the mean relative gain in summed power over IR 1-3"""
    lt = math.log(20.); out = {}
    for n in st:
        ms = st[n]['ms']; row = dict(worlds=len(ms))
        for h, d in enumerate(HORIZONS):
            for s, dr in enumerate(('promotion', 'harm')): p = {lab: [float((ms[:, i, h, s, j] >= lt).mean()) for j in range(len(IRS))] for lab, i in (('r01', 0), ('rstar', 1 + h))}; row[f'{d}|{dr}'] = dict(false_pass_r01=p['r01'][0], false_pass_rstar=p['rstar'][0], power_r01=p['r01'][1:], power_rstar=p['rstar'][1:], gain=sum(p['rstar'][1:]) / max(sum(p['r01'][1:]), 1e-12) - 1)
        out[n] = row
    return out

def retests(st, cal, cv):
    """{D5.x: verdict and the numbers behind it}. A re-test needs every decision world; without one its verdict is None ('not run')"""
    nom = nominal()['nominal'][akey(.05)]; fin = np.array(cal[akey(.05)]['final']); out = {}; ready = lambda ws: all(n in st for n in ws)
    for e, f, ws in (('D5.1', lambda b: retest_51(st, b), DEC1), ('D5.4', lambda b: retest_54(st, b, cv), DEC1)):
        r = {'final': f(fin), 'nominal': f(nom)}; v = {q: bool(all(x[n]['size'] and x[n]['power'] for n in ws)) if ready(ws) else None for q, x in r.items()}
        out[e] = dict(passed=v[ADOPTED], passed_at_nominal_boundaries=v['nominal'], passed_by_point_estimates=bool(all(r[ADOPTED][n]['size_point'] and r[ADOPTED][n]['power'] for n in ws)) if ready(ws) else None, decision_worlds=list(ws), worlds=r)
    out['D5.4']['critical_value'] = cv; kv = retest_54(st, fin, nominal()['cv']['730']['fbB1']); out['D5.4']['passed_with_the_polynomial_value'] = bool(all(kv[n]['size'] and kv[n]['power'] for n in DEC1)) if ready(DEC1) else None
    r = retest_55(st, {'final': fin}); val = {c: bool(all(r[n]['candidates'][c]['valid'] for n in DEC5)) if ready(DEC5) else None for c in (*CANDS, 'final')}; siz = {c: bool(all(r[n]['candidates'][c]['size'] for n in DEC5)) if ready(DEC5) else None for c in (*CANDS, 'final')}
    sel = 'tLD' if val['tLD'] else 'tLD56' if val['tLD56'] else 'zCal' if val['zCal'] else None
    out['D5.5'] = dict(passed=(val['tLD'] or val['tLD56']) if ready(DEC5) else None, valid=val, size_alone=siz, no_look_above_its_band={c: bool(all(not r[n]['candidates'][c]['looks_above'] for n in DEC5)) if ready(DEC5) else None for c in (*CANDS, 'final')}, first_valid=sel, decision_worlds=list(DEC5), worlds=r)
    r = retest_56(st); g = {str(h): float(np.mean([r[n][f'{h}|{d}']['gain'] for n in DEC6 for d in ('promotion', 'harm')])) if ready(DEC6) else None for h in HORIZONS}; ok = {str(h): bool(all(r[n][f'{h}|{d}']['false_pass_rstar'] <= S.d5_band(r[n]['worlds']) for n in DEC6 for d in ('promotion', 'harm'))) if ready(DEC6) else None for h in HORIZONS}
    out['D5.6'] = dict(passed=bool(all(g[h] >= .10 and ok[h] for h in g)) if ready(DEC6) else None, rstar=nominal()['rstar'], mean_gain=g, size=ok, decision_worlds=list(DEC6), worlds=r); return out

def e_processes(st):
    """the e-process O1 chose, on every type at effect 0 and in the harm direction: the false kill, the kills at IR -1 .. -3, and how often the promotion
    e-process reaches 20 and e-LOND's first bar at a look"""
    lim = {str(int(x)): math.log(x) for x in (20, 100)}
    return {n: dict(worlds=len(x['T']), false_kill_365=float((x['kill'][:, 0] <= 365).mean()), false_kill_730=float((x['kill'][:, 0] <= 730).mean()), kill_730={f'IR-{ir}': float((x['kill'][:, ir] <= 730).mean()) for ir in (1, 2, 3)}, kill_365={f'IR-{ir}': float((x['kill'][:, ir] <= 365).mean()) for ir in (1, 2, 3)}, promotion_e_at_a_look={k: float((x['E0'] >= v).any(1).mean()) for k, v in lim.items()}, mean_e_at_the_last_look=float(np.exp(np.minimum(x['E0'][:, -1].astype(float), 700.)).mean()), first_28_days_all_zero=float(x['zero28'].mean()), no_volatility_day_by_196=float((x['volday'] > 196).mean())) for n, x in st.items()}

def demeaning_check(st):
    """the sign-flip null on the source of D5's run 1 (same days, same signs): the pass rates beside, and the share of worlds whose verdict differs"""
    nom = nominal()['nominal']; out = {}
    for n in W.SF:
        if n not in st: continue
        out[n] = {}
        for a in (.05, .025, .0125): p = S.crossing(st[n]['T'][:, 0], nom[akey(a)]) < S.K; q = S.crossing(st[n]['T0_alt'], nom[akey(a)]) < S.K; out[n][akey(a)] = dict(sign_preserving=float(p.mean()), active_shift=float(q.mean()), verdicts_that_differ=float((p != q).mean()))
    return out

if __name__ == '__main__': print(__doc__)
