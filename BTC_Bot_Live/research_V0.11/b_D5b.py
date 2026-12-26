"""research_V0.11 batch D5b (PREREG.md section 19 'D5b'; 2.10 'Power and minimum detectable effect', 'Records'; 2.9): forward-vault power
and MDE per family, the post-B step of D5 (methodology-H1, -H15V, methodology-R5; no new hypothesis id). It selects nothing and changes no
pass or label of PREREG.md; it plans the forward test of each family before any family's vault record is hashed and reads no forward data.

One run (2.13: results written once), in this order:
 1. Checks: PREREG.md hash (out/prereg.sha256), the app snapshot (A8), D5's choices (out/D5/D5_choices.json: boundary method, variance,
    harm e-process, with their review flags), and that every B batch (B1-B10) has written its RESULTS file.
 2. Census of what D5b must plan. Shadow families are created only by a pass in a money family (F-RISK, F-SLEEVE, F-SHORT, F-MULTI,
    F-FALLBACK; 2.10 (a)/(b), 2.12); a pass in a forecast family creates a weight-0 source. Read from the register out/trials.jsonl
    (final status of every key of every B arm; archived keys are superseded) and cross-checked against quoted consequence lines of each
    batch's RESULTS file (the quotes are asserted to be present verbatim).
 3. Machinery check: D5's worlds are rebuilt with D5's own code (b_D5.py, imported, not edited) and seeds, and D5's registered operating
    characteristics (out/D5/D5.json, summary OC: return rule in the 7 single-series worlds, risk rule in the 3 lib.synthetic() joint worlds;
    tLD boundaries at alpha 0.05, 0.025, 0.0125, IR 0-3) are reproduced; the run stops if any number differs.
 4. Plans. For each shadow family: d5b_plan() (2.10: risk families (i) and (ii) jointly with futility, calendar floor, return harm bound
    and the e-process kill; return families the mean-difference GST) at half the in-sample effect, its MDE at 80% power, its probability
    of a false harm stop at a zero return difference, and its forward-descriptive label. For each weight-0 source that could be raised
    above weight 0 (2.10, first bullet: its record carries 'power statement and label (D5b)'): the same statement for the 2.10 score of
    the source (bands: interval score vs their benchmark), with the return-rule form of 2.10 (b) (interpretation D-D5b-2).
    Also printed (reference only, selects nothing): the power curve and MDE80 of each rule in D5's worlds on an IR grid.

Worlds (section 19, D5b 'Worlds: D5's null and planted worlds'): the return rule in D5's single-series worlds (iid normal, t(3),
GARCH(0.05, 0.10, 0.85), AR(1) 0.2, and the stationary bootstraps of the published v7z, v7q and V7 minus V7ns series with D5's registered
sign-preserving construction and proportional plant); the risk rule in D5's lib.synthetic() joint worlds (rho 0.3, 0.6, 0.9). Planted
effects in IR units scaled by each world's own SD, as D5 does (F2). 10,000 runs of 730 days per world and level, seeds
SeedSequence([20261221, world id, chunk]) exactly as D5 (world ids 1-7 single, 11-13 joint).

Run: python3 b_D5b.py            (registered run on the real B outputs)
     python3 b_D5b.py dev        (development: temp register, 1 chunk, synthetic stand-ins for every B input; prints nothing real)
     python3 b_D5b.py fix1       (fix round 1 after the adversarial verifier: census and quotes rerun with F-EXEC in FORECAST, every
                                  family classified and B5's quotes corrected; the S1 + S2 combination sensitivity; no simulation rerun)
     python3 b_D5b.py fix2       (fix round 2 after the second verification round: the planted IR and the MDE80 put on the in-sample
                                  (long-run, HAC) scale of each world, with a counted rerun of the record's single-series simulation at
                                  the matched plant levels; quotes and their scope corrected for B1, B2, B4, B6, B7, B10)
     python3 b_D5b.py fix2dev    (development of fix round 2: scratch copy of D5b.json, temp register, 1 chunk, synthetic stand-in effect;
                                  the report is rendered into the scratchpad only)
"""
import os, sys
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'): os.environ.setdefault(_v, '1')
sys.dont_write_bytecode = True
import json, time, re, multiprocessing as mp
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib
import lib_stats as LS
import b_D5 as D
import b_D5_report as DR

OUTD = os.path.join(lib.OUT, 'D5b')
CHOICES_P = os.path.join(lib.OUT, 'D5', 'D5_choices.json')
D5JSON_P = os.path.join(lib.OUT, 'D5', 'D5.json')
B7JSON_P = os.path.join(lib.OUT, 'B7', 'B7.json')
TRIALS_P = os.path.join(lib.OUT, 'trials.jsonl')
B_BATCHES = ('B1', 'B2', 'B3', 'B4', 'B5', 'B6', 'B7', 'B8', 'B9', 'B10')
MONEY = ('F-RISK', 'F-SLEEVE', 'F-SHORT', 'F-MULTI', 'F-FALLBACK')        # 2.10 (a) risk families and (b) return families
# a pass creates a weight-0 source (2.10 'Weight-0 forecast sources': crash monitor, HAR add-ons, bands, fill models). F-EXEC (execution cost
# and fill models) was missing from the registered run's set (verification round 1, D-D5b-8: latent, no F-EXEC arm passed); added in fix round 1
FORECAST = ('F-CRASH', 'F-VOL', 'F-DIST', 'F-EXEC')
# families whose pass creates no vault record: deterministic entries (gates and machinery, no alpha, 2.9), family 'descriptive' (B4.2's
# crash-buy shadow replay, B6.1's venue screens: counted, outside every alpha family) and F-CORECLAIM (descriptive, B4.5: no pass bar).
# Every B arm's family must be in MONEY, FORECAST or NO_VAULT (family_check), and a pass in NO_VAULT must be one reviewed below
NO_VAULT = ('deterministic', 'descriptive', 'F-CORECLAIM')
NO_VAULT_PASSES_REVIEWED = {'B10.1': 'B10.1 multi_asset-H8 (deterministic): the correlation gate of B10.2; its pre-set rule decides only whether '
                                     'B10.2 runs, so its outcome creates no shadow family, weight-0 source or vault record'}
ALPHAS = D.ALPHAS                                                       # alpha / m for m = 1, 2, 4 (2.10 split), as D5
IR_GRID = tuple(float(v) for v in np.round(np.arange(0., 4.0001, .25), 2))
SINGLE = (('iid', 1), ('t3', 2), ('garch', 3), ('ar02', 4), ('bs_v7z', 5), ('bs_v7q', 6), ('bs_V7', 7))    # D5's world ids
JSYN = ((0.3, 11), (0.6, 12), (0.9, 13))
POWER_BAR = .80
DXS = (0.0, -0.01)                                                       # D5's two planted return differences (risk rule)

# Consequence lines of each B batch's RESULTS file (asserted verbatim in the run). Fix round 2 (verification round 2, finding 2): only B3, B8
# and B9 state at batch level what the batch creates for the vault; for the other batches the quotes are the batch's verdict lines (QUOTE_SCOPE)
CONSEQUENCE_QUOTES = {
    # B1: the bold verdict of each of its 9 arms (section 'Consequences (PREREG B1.1-B1.4, 2.12)'); the registered run quoted only two of them
    'B1': ['**B1.1-F3F4: failed.**', '**B1.1-F4b: failed.**', '**B1.2-bottom: failed.**', '**B1.2-top: failed.**', '**B1.3: failed.**',
           '**B1.4-drop3sd-E7: CI contains 1.**', '**B1.4-drop3sd-E30: CI contains 1.**', '**B1.4-oiflush-E7: CI contains 1.**',
           '**B1.4-oiflush-E30: CI below 1 in its window, then killed by the S3 rule (2.3), so failed.**'],
    # B2: the bold verdict of each entry (section 'Consequences (PREREG B2.1-B2.4, 2.12)') and the batch line on live parameters (fix round 2)
    'B2': ['**B2.1: failed.**', '**B2.2: does not replicate.**', '**B2.3: failed.**', '**B2.4-A: failed (under both event definitions, fix round 1).**',
           '**B2.4-B: failed (under both event definitions, fix round 1).**',
           'No live parameter changes (2.12); every B2 arm is descriptive-shadow, report-only or a kill-only check in the power table'],
    'B3': ['No result of B3 creates a shadow family, a weight-0 source, a guard default or an owner proposal.',
           'No shadow family v7g is created, so D5b has no B3 family to plan.'],
    # B4: the consequence bullet of each entry (section 'Consequences (2.12)') and B4.4's two verdict cells (fix round 2)
    'B4': ['**B4.1-A failed:**', '**B4.1-B failed:**', '**B4.1-C failed:**', '**B4.2-b:** coded limits do not meet the keep criterion.',
           '**B4.2-e failed; B4.2-off failed:**', '**B4.3 failed:**', '| B4.4-PL | books_crypto-H11V | descriptive-shadow | 0.000 | no | 1.0 | **failed** |',
           '| B4.4-VWAP | books_crypto-H11V | descriptive-shadow | 0.000 | no | 1.0 | **failed** |', '**B4.4:** the Mayer fallback stays.',
           '**B4.5 (descriptive):**', 'No result of B4 creates a guard default or an owner proposal.'],
    # B5's RESULTS file has no batch-level sentence on what enters the vault, so B5's census rests on the register (QUOTE_SCOPE). Quoted (fix
    # round 1): the verdict and consequence cells of the three B5 arms whose pass would create a forward item (B5.1: the immediate-IOC shadow,
    # alt_px; B5.2: the fill model's forward check against real fills, a 2.10 fill-model source; B5.6: the guard's shadow log)
    'B5': ['| fail | maker-first chase (h4) stays; g* reported |', '| fail | the conservative quote-crossing rule stays |',
           '| not testable before S3 | not testable before S3; live use stays a design choice of the venue-alarm ladder',
           '| fail | recorded; untested-before-S3 label for live use |'],
    # B6: the verdicts of its two F-SHORT arms (fix round 2) and their consequence (the only B6 arms whose pass would create a vault item)
    'B6': ['**B6.2-S volatility_regimes-H4 (vol-scaled): FAILED.**', '**B6.2-Q volatility_regimes-H4 (squeeze skip): FAILED.**',
           'Consequence: the unscaled short stays in the forward-shadow spec.'],
    # B7: the summary line of each entry B7.1-B7.6 (fix round 2) and B7.5-4h's consequence cell
    'B7': ['**B7.1 fails for every arm**', '**B7.2 fails for every tail model**', '**B7.3 fails for every arm**', '**B7.4 fails**', '**B7.5 others fail:**',
           '**B7.6 fails**', 'weight-0 band source only, scored in the forward vault at all four 4-hour phases'],
    'B8': ['Nothing in B8 passed, so nothing new enters the forward vault or the bot from this batch'],
    'B9': ['Nothing in B9 passed, so nothing new enters the forward vault or the bot from this batch'],
    # B10: the verdict rows of B10.1-B10.3 (fix round 2) and the power-table label sentence
    'B10': ['| B10.1 | multi_asset-H8 (deterministic gate) | deterministic | gate open: B10.2 runs |', '| B10.2-D | multi_asset-H1V | F-MULTI | failed:',
            '| B10.2-V | multi_asset-H1V | F-MULTI | failed:', '| B10.3 | multi_asset-H2V | F-MULTI | failed:',
            'All three F-MULTI arms are labelled descriptive-shadow in the power table'],
}
# what the quotes of each batch establish: 'statement' = the batch's own batch-level statement of what it creates for the vault (B3, B8, B9);
# 'register' = the batch's RESULTS file has no such statement, so its census rests on the register and the quotes only cross-check verdicts
# (fix round 1 marked B5; fix round 2, verification round 2 finding 2, marks B1, B4 and B10 as the verifier found and, on the same test,
# B2 (its batch line is about live parameters and owner proposals), B6 and B7 (their quotes were per-arm consequence cells))
QUOTE_SCOPE = {b: 'register' for b in B_BATCHES}
for _b in ('B3', 'B8', 'B9'): QUOTE_SCOPE[_b] = 'statement'
QUOTE_NOTE = {
    'B1': "verdicts of all 9 B1 arms (its Consequences section)",
    'B2': "verdicts of each B2 entry (its Consequences section) and its line on live parameters and owner proposals",
    'B4': "consequence bullet of each B4 entry and B4.4's two verdict cells",
    'B5': "verdict and consequence cells of B5.1-policy, B5.2, B5.6-guard and B5.6-basis_window",
    'B6': "verdicts of its two F-SHORT arms (B6.2-S, B6.2-Q) and their consequence",
    'B7': "summary line of each entry B7.1-B7.6 and B7.5-4h's consequence cell",
    'B10': "verdict rows of B10.1-B10.3 and the power-table label sentence",
}

# =====================================================================================================================================
# 1. census
# =====================================================================================================================================
def census(trials_path=TRIALS_P):
    """final status of every B arm in the register: per key the last non-'registered' line; archived keys are superseded; the arm's status
    is that of its most recent non-archived key; 'passed' if any non-archived key of the arm passed"""
    rows = [json.loads(l) for l in open(trials_path) if l.strip()]
    arms = {}
    for r in rows:
        if r.get('kind') == 'vault_open': continue
        m = re.match(r'(B\d+\.\d+[^ :]*)', r.get('name', ''))
        if not m: continue
        key = (r.get('key') or '').split('|rerun')[0]
        a = arms.setdefault(m.group(1), dict(family=r.get('family'), keys={}))
        a['keys'].setdefault(key, []).append((r.get('t', ''), r.get('status'), (r.get('note') or '')))
    out = []
    for arm, a in arms.items():
        fin = []
        for key, lines in a['keys'].items():
            st = [l for l in lines if l[1] != 'registered']
            fin.append((st[-1] if st else (lines[-1][0], 'registered only', '')) + (key,))
        live = [f for f in fin if f[1] != 'archived']
        cur = max(live) if live else max(fin)
        out.append(dict(arm=arm, batch=arm.split('.')[0], family=a['family'], status=cur[1], note=cur[2][:160], t=cur[0], key=cur[3][:16],
                        n_keys=len(fin), passed=any(f[1] == 'passed' for f in live)))
    out.sort(key=lambda d: (int(d['batch'][1:]), d['arm']))
    return out

def family_check(cen):
    """every B arm's family is classified (MONEY, FORECAST or NO_VAULT), and every pass in a NO_VAULT family is a reviewed one; raises otherwise,
    so that a later rerun cannot drop an unclassified family or an unreviewed pass without notice (fix round 1)"""
    unknown = sorted({c['family'] for c in cen if c['family'] not in MONEY + FORECAST + NO_VAULT})
    if unknown: raise RuntimeError(f'B arms in unclassified families: {unknown}')
    nv = [c['arm'] for c in cen if c['family'] in NO_VAULT and c['passed']]
    unreviewed = [a for a in nv if a not in NO_VAULT_PASSES_REVIEWED]
    if unreviewed: raise RuntimeError(f'passes in families without a vault consequence not reviewed: {unreviewed}')
    fam = {}
    for c in cen: fam.setdefault(c['family'], []).append(c)
    return dict(families={f: dict(cls=('money' if f in MONEY else 'forecast' if f in FORECAST else 'no_vault'), arms=len(v),
                                  passed=sorted(c['arm'] for c in v if c['passed'])) for f, v in sorted(fam.items())},
                no_vault_passes={a: NO_VAULT_PASSES_REVIEWED[a] for a in nv},
                f_exec_passed=sorted(c['arm'] for c in cen if c['family'] == 'F-EXEC' and c['passed']))

def quotes_check():
    res = {}
    for b, qs in CONSEQUENCE_QUOTES.items():
        p = os.path.join(lib.OUT, b, f'RESULTS_{b}.md')
        txt = open(p, encoding='utf-8').read() if os.path.exists(p) else ''
        res[b] = dict(file=os.path.relpath(p, HERE), exists=bool(txt), quotes={q: (q in txt) for q in qs})
    return res

# =====================================================================================================================================
# 2. D5's worlds and boundaries
# =====================================================================================================================================
def build_P():
    """the inputs of D5's single-series and joint worlds, rebuilt with D5's code (b_D5.main, inputs section) and checked against D5.json"""
    pub = D.published()
    pairs = {}
    for nm, pr in pub['pairs'].items():
        x = D.prop_demean(pr['x']); d = D.prop_demean(pr['d'])
        bx = max(10., LS.politis_white(pr['x'])); bd = max(10., LS.politis_white(pr['d']))
        pairs[nm] = dict(x=x, d=d, block=bx, block_joint=max(bx, bd), sd=float(np.std(pr['x'])), sd_d=float(np.std(pr['d'])),
                         snap=1e-12 * float(np.std(pr['x'])), mabs=float(np.abs(x).mean()), mabs_d=float(np.abs(d).mean()),
                         sd_d_w=float(np.std(d)))
    rv_block = float(min(max(10., LS.politis_white(pub['rv'])), 200.))
    ch = json.load(open(CHOICES_P))
    bounds = {float(a): np.asarray(v, float) for a, v in ch['boundaries_t_scale'].items()}
    return dict(xsrc={k: v['x'] for k, v in pairs.items()}, pairs=pairs, rv=pub['rv'], rv_q90=pub['rv_q90'], rv_block=rv_block, bounds=bounds)

def inputs_check(P):
    """P against D5's logged inputs and boundaries (relative differences)"""
    d5 = json.load(open(D5JSON_P))['log']
    out = {}
    for nm, pr in P['pairs'].items():
        lg = d5['inputs']['pairs'][nm]
        out[nm] = max(abs(pr[k] - lg[k]) / max(abs(lg[k]), 1e-300) for k in ('block', 'block_joint', 'sd', 'sd_d', 'mabs', 'mabs_d', 'sd_d_w', 'snap'))
    out['rv_q90'] = abs(P['rv_q90'] - d5['inputs']['rv_q90']) / d5['inputs']['rv_q90']
    out['rv_block'] = abs(P['rv_block'] - d5['inputs']['rv_block']) / d5['inputs']['rv_block']
    out['bounds'] = max(float(np.max(np.abs(P['bounds'][a] - np.asarray(d5['boundaries']['t'][f'fbB1|L26|tLD|{a}'])))) for a in ALPHAS)
    return out

def single_spec(name, wid, P):
    if not name.startswith('bs_'): return dict(id=wid, name=name, kind='synth', dist=name)
    pr = P['pairs'][name[3:]]
    return dict(id=wid, name=name, kind='boot', pair=name[3:], block=pr['block'], sd=pr['sd'], mabs=pr['mabs'])

def joint_spec(rho, wid, P):
    pr = P['pairs']['v7z']
    return dict(id=wid, name=f'J_syn_{rho}', kind='syn', rho=rho, dscale=pr['sd_d'] / pr['sd'], sd_d=pr['sd_d'], sd_d_w=pr['sd_d'])

# =====================================================================================================================================
# 3. simulators (D5's single_world / joint_world restricted to the 2.10 rules; same seeds and the same arithmetic)
# =====================================================================================================================================
def sim_single(spec, P, levels, chunks=None, xscale=1.):
    """return rule of 2.10 (b) (D5's 'ret'): fixed-b GST, tLD boundaries, a crossing counts at a look >= 7 (day 196) once a top-decile RV
    day has occurred, futility from look 13; kill days of the betting and Wang-Ramdas e-processes on y = -x (the harm direction).
    `levels`: planted IR (annual, in units of the world's SD); returns per-path arrays"""
    wid, kind = spec['id'], spec['kind']; res = {}
    nch = chunks or D.R_RUNS // D.CHUNK
    lookok = np.arange(26)[None, :] >= D.FLOOR_LOOK - 1
    for ch in range(nch):
        rng = np.random.default_rng(np.random.SeedSequence([D.SEED, wid, ch]))
        if kind == 'synth':
            X0 = D.gen_synth(spec['dist'], D.CHUNK, D.T_DAYS, rng); sd = 1.; mabs = None
            ridx = D.sb_idx(D.CHUNK, D.T_DAYS, len(P['rv']), P['rv_block'], rng); RV = P['rv'][ridx]
        else:
            src = P['xsrc'][spec['pair']]; idx = D.sb_idx(D.CHUNK, D.T_DAYS, len(src), spec['block'], rng)
            X0 = src[idx]; RV = P['rv'][idx]; sd = spec['sd']; mabs = spec['mabs']
        volday = D.first_true(RV > P['rv_q90'], D.T_DAYS) + 1
        volok = D.LOOKS26[None, :] >= volday[:, None]
        part = {}
        for L in levels:
            X = D.plant(X0, L * sd / np.sqrt(365.), mabs)
            M, SE = D.look_stats(X, D.LOOKS26, ('fbB1',)); t = D.tstat(M, SE['fbB1'])
            for a in ALPHAS:
                bb = P['bounds'][a]
                _, fu = D.gst_eval(t, bb, D.LOOKS26 / 728., 12)
                ok = (t >= bb[None, :]) & volok & lookok
                part[f'ret|{a}|{L}'] = np.stack([D.first_true(ok, 26), fu]).astype(np.int8)
            Y = np.ascontiguousarray(-X)
            part[f'bet|{L}'] = D.bet_first(Y, np.log(20.), 10, 6., 28, 0.).astype(np.int16)
            part[f'wr|{L}'] = D.wr_first(Y).astype(np.int16)
        part['volday'] = volday.astype(np.int16)
        for k, v in part.items(): res.setdefault(k, []).append(v)
    return {k: np.concatenate(v, axis=-1) for k, v in res.items()}

def sim_joint(spec, P, levels, chunks=None, xscale=1.):
    """risk rule of 2.10 (a) (D5's 'risk'): (i) the fixed-b GST on d_t crosses its tLD boundary, (ii) at that look the annualized mean of x
    is >= -1 point, at a look >= 7 with a top-decile RV day by then; futility from look 13; the return harm bound (365 x (mean x + 1.866
    fixed-b SE) < -1 point at any look); kill days of the e-processes on y = -x. `levels`: (IR on d, planted annual return difference).
    xscale multiplies the world's x before the plant (a family plan scales the world's x to the family's own SD, d5b_plan; 1 = D5)"""
    wid = spec['id']; res = {}
    nch = chunks or D.R_RUNS // D.CHUNK
    lookok = np.arange(26)[None, :] >= D.FLOOR_LOOK - 1
    for ch in range(nch):
        rng = np.random.default_rng(np.random.SeedSequence([D.SEED, wid, ch]))
        seeds = D._seeds(wid, ch, D.CHUNK)
        pv = P['pairs']['v7z']
        Z = D.lib_synth_paths(pv['x'], D.CHUNK, D.T_DAYS, 2, spec['rho'], pv['block'], seeds, pv['snap'])
        X0 = Z[0] * xscale; D0 = Z[1] * spec['dscale']
        ridx = D.sb_idx(D.CHUNK, D.T_DAYS, len(P['rv']), P['rv_block'], rng); RV = P['rv'][ridx]
        mx = float(np.abs(X0).mean()); md = float(np.abs(D0).mean())
        volday = D.first_true(RV > P['rv_q90'], D.T_DAYS) + 1
        volok = D.LOOKS26[None, :] >= volday[:, None]
        xc = {}
        part = {}
        for IR, dx in levels:
            if dx not in xc:
                X = D.plant(X0, dx / 365., mx)
                Mx, SEx = D.look_stats(X, D.LOOKS26, ('fbB1',)); ann = 365 * Mx
                ucb = 365 * (Mx + D.KV95_B1 * np.where(np.isfinite(SEx['fbB1']), SEx['fbB1'], 0.))
                Y = np.ascontiguousarray(-X)
                xc[dx] = dict(harm=D.first_true(ucb < -0.01, 26), iiok=ann >= -0.01,
                              bet=D.bet_first(Y, np.log(20.), 10, 6., 28, 0.), wr=D.wr_first(Y))
            c = xc[dx]
            Dd = D.plant(D0, IR * spec['sd_d_w'] / np.sqrt(365.), md)
            Md, SEd = D.look_stats(Dd, D.LOOKS26, ('fbB1',)); td = D.tstat(Md, SEd['fbB1'])
            for a in ALPHAS:
                bb = P['bounds'][a]; cr = td >= bb[None, :]
                _, fut = D.gst_eval(td, bb, D.LOOKS26 / 728., 12)
                part[f'risk|{a}|{IR}|{dx}'] = np.stack([D.first_true(cr, 26), D.first_true(cr & c['iiok'] & volok & lookok, 26), fut,
                                                        c['harm']]).astype(np.int8)
            for k in ('bet', 'wr'): part[f'kill|{k}|{IR}|{dx}'] = c[k].astype(np.int16)
        part['volday'] = volday.astype(np.int16)
        part['c_d'] = np.array([[IR * spec['sd_d_w'] / np.sqrt(365.) / md for IR in IR_GRID]]).T
        for k, v in part.items(): res.setdefault(k, []).append(v)
    return {k: np.concatenate(v, axis=-1) for k, v in res.items()}

def summ_ret(r, a, L, hp):
    ok, fu = r[f'ret|{a}|{L}'].astype(int); kd = r[f'{hp}|{L}'].astype(int)
    promo, _, futs, kill, okd = DR.classify(ok, fu, np.full_like(ok, 26), kd)
    return dict(promote365=float((promo & (okd <= 365)).mean()), promote730=float(promo.mean()), med_day=DR.med_pass(okd, promo),
                futility_stop=float(futs.mean()), e_kill=float(kill.mean()))

def summ_risk(r, a, IR, dx, hp):
    icr, pr, fu, hl = r[f'risk|{a}|{IR}|{dx}'].astype(int); kd = r[f'kill|{hp}|{IR}|{dx}'].astype(int)
    promo, harm, futs, kill, prd = DR.classify(pr, fu, hl, kd)
    return dict(promote365=float((promo & (prd <= 365)).mean()), promote730=float(promo.mean()), med_day=DR.med_pass(prd, promo),
                harm_stop=float(harm.mean()), futility_stop=float(futs.mean()), e_kill=float(kill.mean()), i_crossed=float((icr < 26).mean()),
                i_crossed_not_promoted=float(((icr < 26) & ~promo).mean()))

def kill_at(r, hp, tag, h=730):
    return float((r[f'{hp}|{tag}'].astype(int) <= h).mean())

def mde80(grid, pw, bar=POWER_BAR):
    """the smallest effect on the grid at which power reaches `bar`, by linear interpolation between grid points (power is taken as the
    running maximum along the grid, so Monte Carlo wiggles cannot create two crossings); None if not reached on the grid"""
    g = np.asarray(grid, float); p = np.maximum.accumulate(np.asarray(pw, float))
    if p[0] >= bar: return float(g[0])
    i = np.argmax(p >= bar)
    if p[i] < bar: return None
    return float(g[i - 1] + (bar - p[i - 1]) / max(p[i] - p[i - 1], 1e-12) * (g[i] - g[i - 1]))

def run_task(args):
    kind, spec, P, levels, chunks, xscale = args
    t0 = time.time()
    out = sim_single(spec, P, levels, chunks, xscale) if kind == 'single' else sim_joint(spec, P, levels, chunks, xscale)
    return spec['name'], out, time.time() - t0

# =====================================================================================================================================
# 4. in-sample effects
# =====================================================================================================================================
def b75_effect(b7=None):
    """the in-sample interval-score effect of the B7.5-4h PID band against R53 over S1 and S2 (S3 entries are not read), from B7's
    registered numbers: diff = mean IS(PID) - mean IS(R53) (< 0: the PID is better), and its fixed-b SE recovered from B7's one-sided 95%
    upper bound ub = diff + kv_cv(0.1, 0.95) x SE (b7_forecasts.fb_upper_p); t = -diff / SE; annual IR = t x sqrt(365 / days).
    'registered': the pre-set 00 UTC phase, 6 non-overlapping origins a day (B7.5 as registered); 'pooled': every hourly origin (24 a day),
    the four phases pooled (B7 fix round 2, the scoring B7 asks the vault for)."""
    b7 = b7 if b7 is not None else json.load(open(B7JSON_P))
    kv = LS.kv_cv(.1, .95)
    def one(r53, pid, n, per_day):
        diff = pid['is_mean'] - r53['is_mean']
        assert abs(diff - pid['is_vs_r53'] * r53['is_mean']) <= 1e-12 * max(abs(diff), 1e-30) + 1e-15
        se = (pid['is_ni_ub'] - diff) / kv
        days = n / per_day; t = -diff / se
        return dict(n=int(n), days=float(days), r53_is=float(r53['is_mean']), pid_is=float(pid['is_mean']), diff=float(diff), rel=float(pid['is_vs_r53']),
                    se=float(se), t=float(t), ir=float(t * np.sqrt(365. / days)))
    def comb(a, b):
        n = a['n'] + b['n']; diff = (a['n'] * a['diff'] + b['n'] * b['diff']) / n
        se = np.sqrt((a['n'] * a['se']) ** 2 + (b['n'] * b['se']) ** 2) / n
        r53 = (a['n'] * a['r53_is'] + b['n'] * b['r53_is']) / n; days = a['days'] + b['days']; t = -diff / se
        return dict(n=int(n), days=float(days), r53_is=float(r53), pid_is=float(r53 + diff), diff=float(diff), rel=float(diff / r53), se=float(se), t=float(t),
                    ir=float(t * np.sqrt(365. / days)))
    out = {}
    reg = {w: one(b7['B7.5']['4h']['windows'][w]['r53'], b7['B7.5']['4h']['windows'][w]['pid'], b7['B7.5']['4h']['windows'][w]['pid']['n'], 6)
           for w in ('S1', 'S2')}
    reg['S1+S2'] = comb(reg['S1'], reg['S2'])
    out['registered'] = reg
    pl = {w: one(b7['B7.5_fix2']['4h']['pooled'][w]['r53'], b7['B7.5_fix2']['4h']['pooled'][w]['pid'], b7['B7.5_fix2']['4h']['pooled'][w]['n'], 24)
          for w in ('S1', 'S2')}
    pl['S1+S2'] = comb(pl['S1'], pl['S2'])
    out['pooled'] = pl
    for k in out: out[k]['ir_planted'] = max(out[k]['S1+S2']['ir'], 0.) / 2.          # 2.10: half the in-sample effect
    return out

def effect_alternatives(eff, ref_ret, alpha=0.05):
    """fix round 1 (verification finding 4; sensitivity only, selects nothing): the S1 + S2 in-sample IR under other ways of combining the two
    windows -- origin weights (the registered choice, b75_effect.comb), inverse-variance weights (w = 1 / SE^2), and each window alone -- with
    the IR over the days the combination covers, the planted IR (half), and the power of the return rule at the planted IR read from the
    registered reference curves (ref_ret = log['reference_curves']['ret']; power is monotone in IR, so the power at the next grid point at or
    above the planted IR bounds it from above; the linear interpolation between grid points is printed beside)"""
    grid = np.asarray(IR_GRID, float)
    out = {}
    for rd in ('registered', 'pooled'):
        s1, s2 = eff[rd]['S1'], eff[rd]['S2']
        w1, w2 = 1. / s1['se'] ** 2, 1. / s2['se'] ** 2
        cand = {'origin-weighted (registered)': (eff[rd]['S1+S2']['diff'], eff[rd]['S1+S2']['se'], s1['days'] + s2['days']),
                'inverse-variance': ((w1 * s1['diff'] + w2 * s2['diff']) / (w1 + w2), 1. / np.sqrt(w1 + w2), s1['days'] + s2['days']),
                'S1 only': (s1['diff'], s1['se'], s1['days']), 'S2 only': (s2['diff'], s2['se'], s2['days'])}
        row = {}
        for k, (diff, se, days) in cand.items():
            t = -diff / se; ir = t * np.sqrt(365. / days); irp = max(ir, 0.) / 2.
            up = {}; lin = {}
            for w, curves in ref_ret.items():
                pw = np.asarray(curves[str(alpha)]['power'] if str(alpha) in curves else curves[alpha]['power'], float)
                j = int(np.searchsorted(grid, irp - 1e-12)); lin[w] = float(np.interp(irp, grid, pw))
                up[w] = float(pw[j]) if j < len(grid) else 1.        # beyond the grid: only the trivial bound
            row[k] = dict(diff=float(diff), se=float(se), days=float(days), t=float(t), ir=float(ir), ir_planted=float(irp),
                          power_upper_bound=up, power_interp=lin, max_power_upper_bound=max(up.values()),
                          label='forward-descriptive' if min(up.values()) < POWER_BAR else 'not settled by the bound')
        out[rd] = row
    return out

def dev_effect():
    """synthetic stand-in for b75_effect() in development (no B outcome is read)"""
    def one(n, per_day, ir):
        days = n / per_day; t = ir * np.sqrt(days / 365.); se = 1e-4; diff = -t * se
        return dict(n=n, days=days, r53_is=0.05, pid_is=0.05 + diff, diff=diff, rel=diff / 0.05, se=se, t=t, ir=ir)
    out = {}
    for rd, k in (('registered', 6), ('pooled', 24)):
        e = {'S1': one(8000 * k // 6, k, 1.0), 'S2': one(8000 * k // 6, k, 1.2)}
        e['S1+S2'] = one(16000 * k // 6, k, 1.1); e['ir_planted'] = 0.55
        out[rd] = e
    return out

# =====================================================================================================================================
# 5. d5b_plan: a shadow family (risk or return) -- the computation section 19 specifies; none exists in this PREREG (census), so the
#    registered run calls it for no family. It is exercised on a synthetic family in development.
# =====================================================================================================================================
def d5b_plan(fam, P, worlds_out, hp):
    """fam = dict(name, claim 'risk'|'return', ir_d (S1+S2 in-sample IR of mean d_t, annual), ann_x (S1+S2 annualized mean daily return
    difference, family - benchmark), ir_x (its IR, return families), alpha_share). worlds_out: the simulated worlds holding the family's
    levels (tags as in plan_levels). Returns the four outputs of section 19 per world and alpha, and the label (2.10: forward-descriptive
    if the 80%-power horizon exceeds the 730-day box, i.e. power within the box < 0.80, in any D5 world)."""
    rows = {}
    if fam['claim'] == 'risk':
        irp = max(fam['ir_d'], 0.) / 2.; dxp = fam['ann_x'] if fam['ann_x'] <= 0 else 0.
        for w, r in worlds_out.items():
            row = {}
            for a in ALPHAS:
                row[a] = dict(power=summ_risk(r, a, irp, dxp, hp), false_harm_stop_x0=summ_risk(r, a, irp, 0.0, hp)['harm_stop'],
                              mde80_ir_d=mde80(IR_GRID, [summ_risk(r, a, g, dxp, hp)['promote730'] for g in IR_GRID]))
            rows[w] = row
    else:
        irp = max(fam['ir_x'], 0.) / 2.
        for w, r in worlds_out.items():
            rows[w] = {a: dict(power=summ_ret(r, a, irp, hp), false_harm_stop_x0=None,
                               mde80_ir=mde80(IR_GRID, [summ_ret(r, a, g, hp)['promote730'] for g in IR_GRID])) for a in ALPHAS}
    a0 = fam.get('alpha_share', ALPHAS[0])
    pw = {w: rows[w][a0]['power']['promote730'] for w in rows}
    return dict(planted_ir=irp, per_world=rows, label='forward-descriptive' if min(pw.values()) < POWER_BAR else 'promotable by the vault', power_at_share=pw)

def plan_levels(fam):
    if fam['claim'] == 'risk':
        irp = max(fam['ir_d'], 0.) / 2.; dxp = fam['ann_x'] if fam['ann_x'] <= 0 else 0.
        return sorted({(irp, dxp), (irp, 0.0)} | {(g, dxp) for g in IR_GRID})
    return sorted({max(fam['ir_x'], 0.) / 2.} | set(IR_GRID))

# =====================================================================================================================================
# 6. main
# =====================================================================================================================================
def main(dev=False):
    t_start = time.time()
    os.makedirs(OUTD, exist_ok=True)
    prereg = lib.check_prereg(); lib.check_snapshot()
    choices = json.load(open(CHOICES_P))
    hp = choices['harm_eprocess_id']                                   # 'bet' (D5.3; under review, WR reported beside it)
    assert choices['boundary_method'] == 'tLD'
    missing = [b for b in B_BATCHES if not os.path.exists(os.path.join(lib.OUT, b, f'RESULTS_{b}.md'))]
    if missing and not dev: raise RuntimeError(f'D5b runs after the B batches: no RESULTS file for {missing}')
    code_files = [os.path.abspath(__file__), os.path.join(HERE, 'b_D5.py'), os.path.join(HERE, 'b_D5_report.py'), os.path.join(HERE, 'lib.py'),
                  os.path.join(HERE, 'lib_stats.py'), os.path.join(HERE, 'lib_engine.py')]
    log = dict(prereg_sha256=prereg, code_sha256={os.path.basename(p): lib.sha256_file(p) for p in code_files},
               t_start=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()), choices_used=dict(
                   boundary=choices['boundary_method'], variance=choices['variance'], harm_eprocess=hp, futility=choices['futility'],
                   calendar_floor=choices['calendar_floor'], return_harm_bound=choices['return_harm_bound'], alpha_split=choices['alpha_split'],
                   looks_days=choices['looks_days']), review_flags=choices.get('review', {}), d5_addendum=choices.get('addendum_after_run', {}),
               dev=bool(dev))

    # ---------------------------------------------------------------- census (2.10, 2.12)
    if dev:
        cen = [dict(arm='B9.9-dev', batch='B9', family='F-RISK', status='passed', note='synthetic stand-in', t='', key='dev', n_keys=1, passed=True),
               dict(arm='B9.8-dev', batch='B9', family='F-DIST', status='passed', note='synthetic stand-in', t='', key='dev', n_keys=1, passed=True)]
        qc = {}
    else:
        cen = census(); qc = quotes_check()
        bad = [(b, q) for b, v in qc.items() for q, ok in v['quotes'].items() if not ok]
        if bad: raise RuntimeError(f'consequence quotes not found: {bad}')
    log['family_check'] = family_check(cen)                             # fix round 1: every family classified, NO_VAULT passes reviewed
    fam_arms = [c for c in cen if c['family'] in MONEY and c['passed']]
    src_arms = [c for c in cen if c['family'] in FORECAST and c['passed']]
    log['census'] = dict(arms=cen, shadow_family_arms=fam_arms, weight0_source_arms=src_arms, quotes=qc)
    print(f'census: {len(cen)} B arms; money-family passes (shadow families): {len(fam_arms)}; forecast-family passes (weight-0 sources): '
          f'{[c["arm"] for c in src_arms]}', flush=True)

    # families to plan: each needs its in-sample inputs from its B entry; none exists in the registered run (census)
    families = []
    if dev:
        families = [dict(name='dev-risk', claim='risk', ir_d=1.6, ann_x=-0.004, ir_x=-0.2, alpha_share=0.05)]
    elif fam_arms:
        raise RuntimeError(f'shadow families found {[c["arm"] for c in fam_arms]}: their in-sample inputs must be wired before planning')
    # weight-0 sources that could be raised above weight 0 (2.10, first bullet): B7.5-4h (B7: a weight-0 band source scored in the vault)
    sources = []
    for c in src_arms:
        if c['arm'] == 'B7.5-4h' or dev:
            eff = b75_effect() if not dev else dev_effect()
            sources.append(dict(name='B7.5-4h', arm=c['arm'], claim='return-form (2.10 b) on the 2.10 band score', effect=eff))
            break
    unplanned = [c['arm'] for c in src_arms if c['arm'] not in [s['arm'] for s in sources]]
    if unplanned and not dev: raise RuntimeError(f'weight-0 sources without a plan: {unplanned}')

    # ---------------------------------------------------------------- registration (2.9: D5b, family deterministic, one per record it plans)
    REG_ctx = lib.temp_register() if dev else None
    REG = REG_ctx.__enter__() if dev else lib.register()
    window = ('2014-01-01', '2025-12-08')
    keys = {}
    for s in sources:
        cfg = dict(batch='D5b', record=s['name'], endpoint='interval score of the 4-hour 80% band vs R53 (2.10 weight-0 bullet)',
                   rule='2.10 (b) form: fixed-b GST, tLD (LD-OBF), futility from look 13, calendar floor, e-process kill (bet; WR beside)',
                   planted='half the S1+S2 in-sample IR (registered 00 UTC phase; pooled four phases beside)', alphas=list(ALPHAS),
                   worlds=[w for w, _ in SINGLE], runs=D.R_RUNS, days=D.T_DAYS, seed=D.SEED, grid=list(IR_GRID))
        keys[s['name']] = REG.register('deterministic', f'D5b {s["name"]} (forecast_science-H4) weight-0 band source: forward-vault power and MDE '
                                       f'(batch D5b, post-B step of D5; methodology-H1, -H15V, -R5)', cfg, window, code_files,
                                       note='D5b plan of a weight-0 source record (2.10 first bullet; interpretation D-D5b-2)')
    for f in families:
        keys[f['name']] = REG.register('deterministic', f'D5b {f["name"]}: forward-vault power and MDE (batch D5b)', dict(batch='D5b', fam=f), window, code_files)
    log['keys'] = keys
    print('registered', {k: v[:12] for k, v in keys.items()}, flush=True)

    # ---------------------------------------------------------------- worlds
    P = build_P()
    ichk = inputs_check(P)
    log['inputs_check_max_rel_diff'] = ichk
    if max(ichk.values()) > 1e-9: raise RuntimeError(f'D5 inputs not reproduced: {ichk}')
    chunks = 1 if dev else None
    s_levels = set(IR_GRID)
    for s in sources: s_levels |= {s['effect'][k]['ir_planted'] for k in ('registered', 'pooled')}
    for f in families:
        if f['claim'] == 'return': s_levels |= set(plan_levels(f))
    j_levels = {(g, dx) for g in IR_GRID for dx in DXS}
    for f in families:
        if f['claim'] == 'risk': j_levels |= set(plan_levels(f))
    s_levels = sorted(s_levels); j_levels = sorted(j_levels)
    tasks = []
    singles = SINGLE if not dev else SINGLE[:1]
    jsyns = JSYN if not dev else JSYN[:1]
    for name, wid in singles: tasks.append(('single', single_spec(name, wid, P), P, s_levels, chunks, 1.))
    for rho, wid in jsyns: tasks.append(('joint', joint_spec(rho, wid, P), P, j_levels, chunks, 1.))
    results, timing = {}, {}
    with mp.get_context('fork').Pool(2) as pool:
        for name, out, dt in pool.imap_unordered(run_task, tasks):
            results[name] = out; timing[name] = round(dt, 1); print(f'  done {name} {dt:.0f}s', flush=True)
    log['timing_s'] = timing

    # ---------------------------------------------------------------- machinery check: D5's registered OC rows reproduced
    rep = dict(ret={}, risk={}, max_abs_diff=0., compared=0)
    if not dev:
        oc = json.load(open(D5JSON_P))['summary']['OC']
        for name, _ in SINGLE:
            for a in ALPHAS:
                for IR in (0, 1, 2, 3):
                    mine = summ_ret(results[name], a, float(IR), hp); ref = oc['ret'][name][f'tLD|{a}|{IR}']
                    for k in ('promote365', 'promote730', 'futility_stop', 'e_kill'):
                        dlt = abs(mine[k] - ref[k]); rep['max_abs_diff'] = max(rep['max_abs_diff'], dlt); rep['compared'] += 1
                    rep['ret'][f'{name}|{a}|{IR}'] = dict(mine=mine['promote730'], d5=ref['promote730'])
        for rho, _ in JSYN:
            w = f'J_syn_{rho}'
            for a in ALPHAS:
                for IR in (0, 1, 2, 3):
                    for dx in DXS:
                        mine = summ_risk(results[w], a, float(IR), dx, hp); ref = oc['risk'][w][f'tLD|{a}|{IR}|{dx}']
                        for k in ('promote365', 'promote730', 'harm_stop', 'futility_stop', 'e_kill', 'i_crossed', 'i_crossed_not_promoted'):
                            dlt = abs(mine[k] - ref[k]); rep['max_abs_diff'] = max(rep['max_abs_diff'], dlt); rep['compared'] += 1
                        rep['risk'][f'{w}|{a}|{IR}|{dx}'] = dict(mine=mine['promote730'], d5=ref['promote730'])
        print(f'machinery check: {rep["compared"]} D5 numbers compared, max |difference| {rep["max_abs_diff"]:.2e}', flush=True)
        if rep['max_abs_diff'] > 1e-12: raise RuntimeError('D5 operating characteristics not reproduced')
    log['reproduction'] = rep

    # ---------------------------------------------------------------- reference power curves (selects nothing)
    ref_curves = dict(ret={}, risk={})
    for name in [n for n, _ in singles]:
        r = results[name]
        ref_curves['ret'][name] = {a: dict(power=[summ_ret(r, a, g, hp)['promote730'] for g in IR_GRID],
                                           power_wr=[summ_ret(r, a, g, 'wr')['promote730'] for g in IR_GRID]) for a in ALPHAS}
        for a in ALPHAS:
            for k in ('power', 'power_wr'): ref_curves['ret'][name][a][f'mde80_{k}'] = mde80(IR_GRID, ref_curves['ret'][name][a][k])
        ref_curves['ret'][name]['kill_at_zero'] = dict(bet=kill_at(r, 'bet', 0.0), wr=kill_at(r, 'wr', 0.0))
    for rho in [x for x, _ in jsyns]:
        w = f'J_syn_{rho}'; r = results[w]; row = {}
        for dx in DXS:
            for a in ALPHAS:
                s_ = [summ_risk(r, a, g, dx, hp) for g in IR_GRID]
                row[f'{a}|{dx}'] = dict(power=[x['promote730'] for x in s_], harm_stop=[x['harm_stop'] for x in s_],
                                        power_wr=[summ_risk(r, a, g, dx, 'wr')['promote730'] for g in IR_GRID])
                row[f'{a}|{dx}']['mde80'] = mde80(IR_GRID, row[f'{a}|{dx}']['power'])
                row[f'{a}|{dx}']['mde80_wr'] = mde80(IR_GRID, row[f'{a}|{dx}']['power_wr'])
        row['c_d'] = [float(v) for v in np.asarray(r['c_d']).mean(1)]
        ref_curves['risk'][w] = row
    log['reference_curves'] = dict(grid=list(IR_GRID), **ref_curves)

    # ---------------------------------------------------------------- plans
    plans = {}
    for s in sources:
        pl = dict(effect=s['effect'], readings={})
        for rd in ('registered', 'pooled'):
            irp = s['effect'][rd]['ir_planted']; per = {}
            for name in [n for n, _ in singles]:
                r = results[name]; row = {}
                for a in ALPHAS:
                    pb = summ_ret(r, a, irp, hp); pw_ = summ_ret(r, a, irp, 'wr')
                    m_ir = ref_curves['ret'][name][a]['mde80_power']
                    row[a] = dict(power=pb, power_wr_kill=pw_['promote730'], mde80_ir=m_ir,
                                  mde80_rel_is=(None if m_ir is None else
                                                m_ir / s['effect'][rd]['S1+S2']['ir'] * (-s['effect'][rd]['S1+S2']['rel'])))
                row['kill_at_zero'] = ref_curves['ret'][name]['kill_at_zero']
                per[name] = row
            p05 = {n: per[n][ALPHAS[0]]['power']['promote730'] for n in per}
            pl['readings'][rd] = dict(ir_planted=irp, per_world=per, power_alpha05=p05, max_power_alpha05=max(p05.values()),
                                      label='forward-descriptive' if min(p05.values()) < POWER_BAR else 'promotable by the vault',
                                      label_robust_all_worlds=bool(max(p05.values()) < POWER_BAR))
        labs = {pl['readings'][k]['label'] for k in pl['readings']}
        pl['label'] = labs.pop() if len(labs) == 1 else 'readings disagree: ' + ', '.join(f"{k} {pl['readings'][k]['label']}" for k in pl['readings'])
        pl['effect_alternatives'] = effect_alternatives(s['effect'], ref_curves['ret'])      # sensitivity only (fix round 1, D-D5b-3)
        pl['false_harm_stop_at_zero'] = 'not applicable: the return harm bound of 2.10 is defined for risk families; a weight-0 source moves no money'
        plans[s['name']] = pl
    for f in families:
        wo = {f'J_syn_{rho}': results[f'J_syn_{rho}'] for rho, _ in jsyns} if f['claim'] == 'risk' else {n: results[n] for n, _ in singles}
        plans[f['name']] = d5b_plan(f, P, wo, hp)
    log['plans'] = plans
    log['families_planned'] = [f['name'] for f in families]
    log['sources_planned'] = [s['name'] for s in sources]
    log['umbrella'] = dict(shadow_families_from_this_prereg=len(families) if not dev else 0, weight0_sources_planned=[s['name'] for s in sources],
                           alpha_per_family='none (no shadow family)', alpha_per_source='0.05 / m_sources (m fixed in the umbrella spec by the V0.11 code)')
    log['elapsed_s'] = round(time.time() - t_start, 1)
    log['prereg_sha256_end'] = lib.check_prereg()

    # ---------------------------------------------------------------- register updates and outputs
    for s in sources:
        pl = plans[s['name']]
        REG.update(keys[s['name']], 'ran', n=D.R_RUNS,
                   note=f"label {pl['label']}; power within 730 d at alpha 0.05 (registered phase): "
                        + ', '.join(f"{n} {v:.3f}" for n, v in pl['readings']['registered']['power_alpha05'].items()))
    for f in families:
        REG.update(keys[f['name']], 'ran', n=D.R_RUNS, note=f"label {plans[f['name']]['label']}")
    if dev:
        print('dev run complete (temp register discarded):', json.dumps({k: (v if k != 'plans' else '...') for k, v in log.items()
                                                                         if k in ('timing_s', 'families_planned', 'sources_planned')}, default=str))
        print('dev plan labels', {k: v.get('label') for k, v in plans.items()})
        # render the report from the synthetic log into a scratch folder (never into out/), then discard it
        import b_D5b_report, tempfile, shutil
        tmp = tempfile.mkdtemp(prefix='d5b_dev_', dir=lib.SCRATCH)
        try:
            log['census']['weight0_source_arms'] = [dict(c, arm='B7.5-4h') for c in log['census']['weight0_source_arms']]
            log['reproduction'].setdefault('max_abs_diff', 0.)
            b_D5b_report.report(log, outd=tmp)
            print('dev report rendered:', sum(1 for _ in open(os.path.join(tmp, 'RESULTS_D5b.md'))), 'lines')
            shutil.copyfile(os.path.join(tmp, 'RESULTS_D5b.md'), os.path.join(lib.SCRATCH, 'd5b_dev_RESULTS.md'))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        REG_ctx.__exit__(None, None, None)
        return log
    json.dump(log, open(os.path.join(OUTD, 'D5b.json'), 'w'), indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))
    import b_D5b_report
    b_D5b_report.report(log)
    return log

# =====================================================================================================================================
# 7. fix round 1 (after the adversarial verifier): census and quote checks rerun with the corrected sets, the in-sample effect re-derived and
#    its combination sensitivity added. No simulation is rerun: no simulated number depends on these changes (2.14), so no trial is added
#    and the registered numbers in D5b.json are kept as written; the fix round's output is added under 'fix_round_1'.
# =====================================================================================================================================
def fix1():
    t0 = time.time()
    prereg = lib.check_prereg(); lib.check_snapshot()
    jp = os.path.join(OUTD, 'D5b.json')
    log = json.load(open(jp))
    if 'fix_round_1' in log: raise RuntimeError('fix round 1 already written (2.13: results written once)')
    code_files = [os.path.abspath(__file__), os.path.join(HERE, 'b_D5b_report.py'), os.path.join(HERE, 'b_D5.py'), os.path.join(HERE, 'b_D5_report.py'),
                  os.path.join(HERE, 'lib.py'), os.path.join(HERE, 'lib_stats.py'), os.path.join(HERE, 'lib_engine.py')]
    # census with the corrected sets (F-EXEC in FORECAST; every family classified; NO_VAULT passes reviewed)
    cen = census(); fc = family_check(cen); qc = quotes_check()
    bad = [(b, q) for b, v in qc.items() for q, ok in v['quotes'].items() if not ok]
    if bad: raise RuntimeError(f'consequence quotes not found: {bad}')
    if fc['f_exec_passed']: raise RuntimeError(f"F-EXEC arms passed: {fc['f_exec_passed']}: a fill-model source needs a plan (full rerun)")
    fam_arms = sorted(c['arm'] for c in cen if c['family'] in MONEY and c['passed'])
    src_arms = sorted(c['arm'] for c in cen if c['family'] in FORECAST and c['passed'])
    reg_fam = sorted(c['arm'] for c in log['census']['shadow_family_arms']); reg_src = sorted(c['arm'] for c in log['census']['weight0_source_arms'])
    if fam_arms != reg_fam or src_arms != reg_src:
        raise RuntimeError(f'census differs from the registered run (families {fam_arms} vs {reg_fam}; sources {src_arms} vs {reg_src}): full rerun needed')
    reg_st = {c['arm']: (c['family'], c['status'], c['passed']) for c in log['census']['arms']}
    now_st = {c['arm']: (c['family'], c['status'], c['passed']) for c in cen}
    changed = {a: dict(registered_run=reg_st.get(a), now=now_st.get(a)) for a in sorted(set(reg_st) | set(now_st)) if reg_st.get(a) != now_st.get(a)}
    # the in-sample effect re-derived from B7.json's S1 and S2 entries (the registered run's reading; S3 not read) and its combination sensitivity
    eff = b75_effect(); eff_log = log['plans']['B7.5-4h']['effect']
    eff_diff = max(abs(eff[rd][w][k] - eff_log[rd][w][k]) / max(abs(eff_log[rd][w][k]), 1e-300)
                   for rd in ('registered', 'pooled') for w in ('S1', 'S2', 'S1+S2') for k in ('diff', 'se', 't', 'ir', 'days'))
    if eff_diff > 1e-12: raise RuntimeError(f'in-sample effect not reproduced: {eff_diff}')
    alt = effect_alternatives(eff, log['reference_curves']['ret'])
    mde_min = min(row['0.05']['mde80_ir'] for rd in ('registered', 'pooled') for row in log['plans']['B7.5-4h']['readings'][rd]['per_world'].values()
                  if row['0.05']['mde80_ir'] is not None)
    unhalved_max = max(v['ir'] for rd in alt for v in alt[rd].values())
    labels = {v['label'] for rd in alt for v in alt[rd].values()}
    log['fix_round_1'] = dict(
        t=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()), prereg_sha256=prereg, code_sha256={os.path.basename(p): lib.sha256_file(p) for p in code_files},
        forecast_families=list(FORECAST), no_vault_families=list(NO_VAULT), family_check=fc, quotes=qc, quote_scope=QUOTE_SCOPE,
        census_now=dict(shadow_family_arms=fam_arms, weight0_source_arms=src_arms, n_arms=len(cen), status_changes_since_registered_run=changed),
        census_equal_to_registered_run=True, effect_rel_diff_vs_registered=eff_diff, effect_alternatives=alt, smallest_mde80_alpha05=mde_min,
        largest_unhalved_ir_any_combination=unhalved_max, labels_under_alternatives=sorted(labels),
        trial='none added: no simulation rerun and no simulated number changes (2.14); census, quotes and the effect re-derivation are input checks',
        dry_run_note=('Before writing out/, the fix-round code was run once on a scratch copy of D5b.json to check that the report renders (the same '
                      'deterministic inputs and arithmetic, no simulation; the copy was deleted).'),
        elapsed_s=round(time.time() - t0, 1))
    log['fix_round_1']['prereg_sha256_end'] = lib.check_prereg()
    print(json.dumps(dict(families=fam_arms, sources=src_arms, f_exec_passed=fc['f_exec_passed'], no_vault_passes=list(fc['no_vault_passes']),
                          status_changes=len(changed), eff_diff=eff_diff, labels=sorted(labels), unhalved_max=round(unhalved_max, 3), mde_min=mde_min,
                          alt={rd: {k: (round(v['t'], 3), round(v['ir'], 3), round(v['ir_planted'], 3), round(v['max_power_upper_bound'], 3))
                                    for k, v in alt[rd].items()} for rd in alt}), indent=1), flush=True)
    json.dump(log, open(jp, 'w'), indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))
    import b_D5b_report
    b_D5b_report.report(json.load(open(jp)))
    return log

# =====================================================================================================================================
# 8. fix round 2 (verification round 2, finding 1): the plant and the MDE80 on the in-sample (long-run, HAC) scale of each world.
#    The in-sample IR is t x sqrt(365 / days) with t on a fixed-b HAC SE, i.e. on the long-run SD of the series; D5's IR units (and the
#    registered plant) are in each world's marginal SD (synthetic worlds) or the raw series' SD (bootstrap worlds). The two coincide only
#    where the series is serially uncorrelated and the plant adds no long-run variance (iid, t3, GARCH). Fix: each world's plant level is
#    chosen so that its long-run-scale IR equals the planted (half in-sample) IR, and the simulation of the record is rerun at those levels
#    (counted, 2.14 and 2.9). The registered numbers stay in D5b.json as written; fix round 2 is under 'fix_round_2'.
# =====================================================================================================================================
LRV_SYNTH = {'iid': 1., 't3': 1., 'garch': 1., 'ar02': .96 / .8 ** 2}     # D5's synthetic worlds: marginal variance 1; long-run variance
LRV_SYNTH_WHY = {'iid': 'independent', 't3': 'independent (t(3) / sqrt(3), variance 1)',
                 'garch': 'uncorrelated (GARCH(0.05, 0.10, 0.85) errors; variance 0.05 / (1 - 0.95) = 1)',
                 'ar02': 'AR(1) 0.2 with innovation variance 0.96: marginal variance 1, long-run variance 0.96 / 0.8^2 = 1.5'}
REC_NAME = ('D5b {} (forecast_science-H4) weight-0 band source: forward-vault power and MDE (batch D5b, post-B step of D5; methodology-H1, '
            '-H15V, -R5)')                                                       # the registered record's name (main)
FIX2_NOTE = ('fix round 2 rerun (2.14; verification round 2, finding 1): the planted IR on the in-sample (long-run, HAC) scale of each world; '
             'the single-series simulation of the record rerun at the matched plant levels')

def circ_acov(z):
    """circular sample autocovariances C(0..N-1) of z about its mean"""
    zc = np.asarray(z, float) - float(np.mean(z)); n = len(zc); F = np.fft.rfft(zc)
    return np.fft.irfft(F * np.conj(F), n) / n

def lrv_sb(z, block, T=None):
    """long-run variance of D5's stationary bootstrap of the source z (D.sb_idx: geometric blocks of mean `block`, circular wrap), given z:
    Cov(X_t, X_t+k) = q^k C(k mod N) with q = 1 - 1 / block, so LRV = C(0) + 2 sum_{k >= 1} q^k C(k mod N) (geometric sum over the period
    N). With T: Var(sum of T days) / T = C(0) + 2 sum_{k < T} (1 - k / T) q^k C(k mod N) (the 730-day value, for the empirical check)"""
    C = circ_acov(z); N = len(C); q = 1. - 1. / max(block, 1.)
    if T is None:
        k = np.arange(1, N)
        return float(C[0] + 2. * (np.sum(q ** k * C[1:]) + q ** N * C[0]) / (1. - q ** N))
    k = np.arange(1, T)
    return float(C[0] + 2. * np.sum((1. - k / T) * q ** k * C[k % N]))

def lrv_synth_T(dist, T):
    if dist != 'ar02': return 1.
    k = np.arange(1, T); return float(1. + 2. * np.sum((1. - k / T) * .2 ** k))

def world_scale(spec, P):
    """the in-sample (long-run) scale of a single-series world. At plant level L (D5's units: the mean shift is L sd / sqrt(365)) the planted
    series has long-run SD omega(L), and its long-run-scale annual IR (what an in-sample fixed-b t x sqrt(365 / days) estimates in that world)
    is hac(L) = L sd / omega(L). Synthetic worlds: constant plant, omega^2 = LRV_SYNTH (no dependence on L). Bootstrap worlds: the proportional
    plant x + c|x| (c = L sd / sqrt(365) / mean|x|, D.plant) is the stationary bootstrap of the transformed source z + c|z|, so
    omega^2(c) = A + 2 B c + C c^2 with A = LRV(z), C = LRV(|z|) and B their long-run covariance (lrv_sb); the plant is degenerate at
    c >= 1 (D5), so L < Lmax = sqrt(365) mean|x| / sd."""
    if spec['kind'] == 'synth':
        om2 = LRV_SYNTH[spec['dist']]
        return dict(kind='synth', sd=1., A=om2, B=0., C=0., k=0., Lmax=None, marg_var=1., why=LRV_SYNTH_WHY[spec['dist']])
    z = P['xsrc'][spec['pair']]; bl = spec['block']
    A = lrv_sb(z, bl); C = lrv_sb(np.abs(z), bl); Bc = (lrv_sb(z + np.abs(z), bl) - A - C) / 2.
    k = spec['sd'] / np.sqrt(365.) / spec['mabs']
    return dict(kind='boot', sd=float(spec['sd']), A=A, B=float(Bc), C=C, k=float(k), Lmax=float(1. / k), marg_var=float(np.var(z)),
                why=f"stationary bootstrap (mean block {bl:.1f}) of the sign-preserving demeaned {spec['pair']} - V7ns series; proportional plant")

def hac_ir(sc, L):
    L = np.asarray(L, float); c = sc['k'] * L
    return L * sc['sd'] / np.sqrt(sc['A'] + 2. * sc['B'] * c + sc['C'] * c * c)

def hac_max(sc):
    """the largest long-run-scale IR of a non-degenerate plant (c < 1); None (unbounded) for the synthetic worlds"""
    return None if sc['kind'] == 'synth' else float(hac_ir(sc, sc['Lmax'] * (1. - 1e-9)))

def solve_L(sc, target):
    """the plant level L (D5's units) whose long-run-scale IR is `target`; None if no non-degenerate plant reaches it"""
    if target <= 0: return 0.
    if sc['kind'] == 'synth': return float(target * np.sqrt(sc['A']))         # exact: target itself where the long-run variance is 1
    hi = sc['Lmax'] * (1. - 1e-9)
    if float(hac_ir(sc, hi)) < target: return None
    lo = 0.
    for _ in range(200):
        mid = .5 * (lo + hi)
        if float(hac_ir(sc, mid)) < target: lo = mid
        else: hi = mid
    return float(.5 * (lo + hi))

def scale_check(spec, P, sc, levels):
    """empirical check of the long-run scale on D5's own paths (same seeds and rng order as sim_single up to the base paths X0): for each
    level, Var(730-day path mean) x 730 over the 10,000 runs against the analytic 730-day value; at level 0 also the mean fixed-b (Bartlett,
    b = 0.1) variance at day 728 against the long-run variance (the estimator's own downward bias)"""
    wid = spec['id']; X0s = []
    for ch in range(D.R_RUNS // D.CHUNK):
        rng = np.random.default_rng(np.random.SeedSequence([D.SEED, wid, ch]))
        if spec['kind'] == 'synth': X0s.append(D.gen_synth(spec['dist'], D.CHUNK, D.T_DAYS, rng))
        else:
            src = P['xsrc'][spec['pair']]; X0s.append(src[D.sb_idx(D.CHUNK, D.T_DAYS, len(src), spec['block'], rng)])
    X0 = np.concatenate(X0s); out = {}
    sd = 1. if spec['kind'] == 'synth' else spec['sd']; mabs = None if spec['kind'] == 'synth' else spec['mabs']
    for L in levels:
        X = D.plant(X0, L * sd / np.sqrt(365.), mabs)
        emp = float(X.mean(1).var(ddof=1) * D.T_DAYS)
        if spec['kind'] == 'synth': an = lrv_synth_T(spec['dist'], D.T_DAYS)
        else:
            z = P['xsrc'][spec['pair']]; c = sc['k'] * L; an = lrv_sb(z + c * np.abs(z), spec['block'], D.T_DAYS)
        out[f'{L:.4f}'] = dict(L=float(L), empirical_over_analytic=emp / an, analytic_T_over_infinite=an / float(
            (sc['A'] + 2 * sc['B'] * sc['k'] * L + sc['C'] * (sc['k'] * L) ** 2)))
    _, SE = D.look_stats(X0, np.array([728]), ('fbB1',))
    out['fixedb_var_over_lrv_at_0'] = float(np.mean(SE['fbB1'][:, 0] ** 2 * 728) / sc['A'])
    return out

def matched_targets(eff, alt):
    """the long-run-scale IRs the fix round plants: the registered plan's two planted IRs (half the origin-weighted S1 + S2 IR, registered and
    pooled readings), half of every S1 + S2 combination of fix round 1 (sensitivity), and every unhalved IR (sensitivity: the full in-sample
    effect planted)"""
    t = {f'plan|{rd}': float(eff[rd]['ir_planted']) for rd in ('registered', 'pooled')}
    for rd, row in alt.items():
        for k, v in row.items():
            t[f'half|{rd}|{k}'] = float(v['ir_planted']); t[f'full|{rd}|{k}'] = float(max(v['ir'], 0.))
    return t

def fix2(dev=False):
    """fix round 2 (after the second adversarial verification): (1) the census and quote checks rerun with the corrected quotes and scopes;
    (2) each world's long-run scale; (3) a counted rerun of the record's single-series simulation with the plant at the long-run-scale
    planted IR; (4) the MDE80 of every world mapped onto the long-run scale from the registered power curves; (5) the S1 + S2 combination
    sensitivity at the matched scale. dev: a scratch copy of D5b.json, a temp register, one chunk and a synthetic stand-in effect."""
    t0 = time.time()
    prereg = lib.check_prereg(); lib.check_snapshot()
    jp = os.path.join(OUTD, 'D5b.json')
    log = json.load(open(jp))
    if 'fix_round_1' not in log: raise RuntimeError('fix round 2 runs after fix round 1')
    if 'fix_round_2' in log: raise RuntimeError('fix round 2 already written (2.13: results written once)')
    code_files = [os.path.abspath(__file__), os.path.join(HERE, 'b_D5b_report.py'), os.path.join(HERE, 'b_D5.py'), os.path.join(HERE, 'b_D5_report.py'),
                  os.path.join(HERE, 'lib.py'), os.path.join(HERE, 'lib_stats.py'), os.path.join(HERE, 'lib_engine.py')]
    hp = log['choices_used']['harm_eprocess']
    # ------------------------------------------------------------ (1) census and quotes (input checks)
    cen = census(); fc = family_check(cen); qc = quotes_check()
    bad = [(b, q) for b, v in qc.items() for q, ok in v['quotes'].items() if not ok]
    if bad: raise RuntimeError(f'consequence quotes not found: {bad}')
    if fc['f_exec_passed']: raise RuntimeError(f"F-EXEC arms passed: {fc['f_exec_passed']}")
    fam_arms = sorted(c['arm'] for c in cen if c['family'] in MONEY and c['passed'])
    src_arms = sorted(c['arm'] for c in cen if c['family'] in FORECAST and c['passed'])
    reg_fam = sorted(c['arm'] for c in log['census']['shadow_family_arms']); reg_src = sorted(c['arm'] for c in log['census']['weight0_source_arms'])
    if fam_arms != reg_fam or src_arms != reg_src:
        raise RuntimeError(f'census differs from the registered run (families {fam_arms} vs {reg_fam}; sources {src_arms} vs {reg_src})')
    reg_st = {c['arm']: (c['family'], c['status'], c['passed']) for c in log['census']['arms']}
    now_st = {c['arm']: (c['family'], c['status'], c['passed']) for c in cen}
    changed = {a: dict(registered_run=reg_st.get(a), now=now_st.get(a)) for a in sorted(set(reg_st) | set(now_st)) if reg_st.get(a) != now_st.get(a)}
    # ------------------------------------------------------------ (2) worlds and their long-run scale
    P = build_P(); ichk = inputs_check(P)
    if max(ichk.values()) > 1e-9: raise RuntimeError(f'D5 inputs not reproduced: {ichk}')
    eff = dev_effect() if dev else b75_effect()
    if not dev:
        eff_log = log['plans']['B7.5-4h']['effect']
        ed = max(abs(eff[rd][w][k] - eff_log[rd][w][k]) / max(abs(eff_log[rd][w][k]), 1e-300)
                 for rd in ('registered', 'pooled') for w in ('S1', 'S2', 'S1+S2') for k in ('diff', 'se', 't', 'ir', 'days'))
        if ed > 1e-12: raise RuntimeError(f'in-sample effect not reproduced: {ed}')
    alt = effect_alternatives(eff, log['reference_curves']['ret'])
    targets = matched_targets(eff, alt)
    specs = {name: single_spec(name, wid, P) for name, wid in SINGLE}
    scales = {name: world_scale(specs[name], P) for name, _ in SINGLE}
    for name, sc in scales.items():
        if sc['kind'] == 'boot':
            g = np.linspace(0., sc['Lmax'] * (1 - 1e-9), 4001); h = hac_ir(sc, g)
            if not np.all(np.diff(h) > 0): raise RuntimeError(f'long-run-scale IR not increasing in L in {name}')
            if max(IR_GRID) >= sc['Lmax']: raise RuntimeError(f'grid reaches a degenerate plant in {name}')
    Lstar = {name: {tk: solve_L(scales[name], tv) for tk, tv in targets.items()} for name, _ in SINGLE}
    for name in Lstar:
        for tk, L in Lstar[name].items():
            if L is not None and abs(float(hac_ir(scales[name], L)) - targets[tk]) > 1e-9: raise RuntimeError(f'solve_L failed: {name} {tk}')
    checks = {name: scale_check(specs[name], P, scales[name], sorted({0., 1., 2., 4.} | {Lstar[name]['plan|registered']})) for name, _ in SINGLE}
    worst = max(abs(v['empirical_over_analytic'] - 1.) for c in checks.values() for k, v in c.items() if isinstance(v, dict))
    if worst > .05: raise RuntimeError(f'empirical long-run variance differs from the analytic one by {worst:.3f}')
    print('long-run scale: ' + ', '.join(f"{n} ratio at 0 {s['sd'] / np.sqrt(s['A']):.4f}" + ('' if s['kind'] == 'synth' else f" max {hac_max(s):.3f}")
                                          for n, s in scales.items()) + f'; empirical check worst |emp/an - 1| {worst:.4f}', flush=True)
    # ------------------------------------------------------------ (3) registration and the counted rerun
    REG_ctx = lib.temp_register() if dev else None
    REG = REG_ctx.__enter__() if dev else lib.register()
    window = ('2014-01-01', '2025-12-08')
    cfg = dict(batch='D5b', record='B7.5-4h', fix='fix round 2: plant on the in-sample (long-run, HAC) scale (verification round 2, finding 1)',
               endpoint='interval score of the 4-hour 80% band vs R53 (2.10 weight-0 bullet)',
               rule='2.10 (b) form: fixed-b GST, tLD (LD-OBF), futility from look 13, calendar floor, e-process kill (bet; WR beside)',
               planted='half the S1+S2 in-sample IR, on the long-run scale of each world (pooled beside; combinations and unhalved as sensitivity)',
               targets={k: round(v, 12) for k, v in sorted(targets.items())}, alphas=list(ALPHAS), worlds=[w for w, _ in SINGLE], runs=D.R_RUNS,
               days=D.T_DAYS, seed=D.SEED)
    key = REG.register('deterministic', REC_NAME.format('B7.5-4h'), cfg, window, code_files, kind='variant', note=FIX2_NOTE)
    print('registered (fix round 2)', key[:12], flush=True)
    chunks = 1 if dev else None
    tasks = [('single', specs[name], P, sorted({L for L in Lstar[name].values() if L is not None}), chunks, 1.) for name, _ in SINGLE]
    results, timing = {}, {}
    with mp.get_context('fork').Pool(2) as pool:
        for name, out, dt in pool.imap_unordered(run_task, tasks):
            results[name] = out; timing[name] = round(dt, 1); print(f'  done {name} {dt:.0f}s', flush=True)
    # ------------------------------------------------------------ machinery check: the worlds whose scale is unchanged reproduce the registered plan
    rep = dict(compared=0, max_abs_diff=0.)
    if not dev:
        for rd in ('registered', 'pooled'):
            for name in ('iid', 't3', 'garch'):
                L = Lstar[name][f'plan|{rd}']
                if L != log['plans']['B7.5-4h']['readings'][rd]['ir_planted']: raise RuntimeError(f'{name}: matched level differs from the registered one')
                row = log['plans']['B7.5-4h']['readings'][rd]['per_world'][name]
                for a in ALPHAS:
                    mine = summ_ret(results[name], a, L, hp); ref = row[str(a)]['power']
                    for kk in ('promote365', 'promote730', 'futility_stop', 'e_kill'):
                        rep['max_abs_diff'] = max(rep['max_abs_diff'], abs(mine[kk] - ref[kk])); rep['compared'] += 1
                    d_wr = abs(summ_ret(results[name], a, L, 'wr')['promote730'] - row[str(a)]['power_wr_kill']) if a == ALPHAS[0] else 0.
                    rep['max_abs_diff'] = max(rep['max_abs_diff'], d_wr); rep['compared'] += int(a == ALPHAS[0])
        print(f"machinery check (iid, t3, garch at the registered plant): {rep['compared']} numbers, max |difference| {rep['max_abs_diff']:.2e}", flush=True)
        if rep['max_abs_diff'] > 1e-12: raise RuntimeError('registered plan not reproduced in the worlds whose scale is unchanged')
    # ------------------------------------------------------------ (4) MDE80 on the long-run scale (the registered curves, mapped)
    rc = log['reference_curves']['ret']; grid = np.asarray(IR_GRID, float)
    mde = {}
    for name, _ in SINGLE:
        h = hac_ir(scales[name], grid); row = {}
        for a in ALPHAS:
            c = rc[name][str(a)]
            row[str(a)] = dict(mde80=mde80(h, c['power']), mde80_wr=mde80(h, c['power_wr']), mde80_d5_units=c['mde80_power'])
        mde[name] = dict(grid_hac=[float(v) for v in h], top_of_grid_hac=float(h[-1]), power_top=float(rc[name][str(ALPHAS[0])]['power'][-1]),
                         hac_max_nondegenerate=hac_max(scales[name]), **row)
    # ------------------------------------------------------------ the plan on the matched scale
    readings = {}
    for rd in ('registered', 'pooled'):
        e = eff[rd]['S1+S2']; per = {}
        for name, _ in SINGLE:
            L = Lstar[name][f'plan|{rd}']; r = results[name]; row = dict(L_d5_units=L, ir_planted_hac=targets[f'plan|{rd}'])
            for a in ALPHAS:
                m_ir = mde[name][str(a)]['mde80']
                row[str(a)] = dict(power=summ_ret(r, a, L, hp), power_wr_kill=summ_ret(r, a, L, 'wr')['promote730'], mde80_ir_hac=m_ir,
                                   mde80_wr_ir_hac=mde[name][str(a)]['mde80_wr'],
                                   mde80_rel_is=(None if m_ir is None else m_ir / e['ir'] * (-e['rel'])))
            row['kill_at_zero'] = rc[name]['kill_at_zero']
            per[name] = row
        p05 = {n: per[n][str(ALPHAS[0])]['power']['promote730'] for n in per}
        readings[rd] = dict(ir_planted=targets[f'plan|{rd}'], per_world=per, power_alpha05=p05, max_power_alpha05=max(p05.values()),
                            label='forward-descriptive' if min(p05.values()) < POWER_BAR else 'promotable by the vault',
                            label_robust_all_worlds=bool(max(p05.values()) < POWER_BAR))
    labs = {readings[k]['label'] for k in readings}
    label = labs.pop() if len(labs) == 1 else 'readings disagree: ' + ', '.join(f"{k} {readings[k]['label']}" for k in readings)
    # ------------------------------------------------------------ (5) the S1 + S2 combinations at the matched scale (sensitivity)
    alt_m = {}
    for rd, row in alt.items():
        alt_m[rd] = {}
        for k, v in row.items():
            ent = dict(ir=v['ir'], ir_planted=v['ir_planted'])
            for which in ('half', 'full'):
                pw = {}
                for name, _ in SINGLE:
                    L = Lstar[name][f'{which}|{rd}|{k}']
                    pw[name] = None if L is None else summ_ret(results[name], ALPHAS[0], L, hp)['promote730']
                vals = [p for p in pw.values() if p is not None]
                ent[which] = dict(power=pw, max_power=max(vals), min_power=min(vals),
                                  unreachable=[n for n, p in pw.items() if p is None],
                                  below_bar_all_worlds=bool(max(vals) < POWER_BAR))
            ent['label'] = 'forward-descriptive' if ent['half']['min_power'] < POWER_BAR else 'promotable by the vault'
            alt_m[rd][k] = ent
    mde05 = {n: mde[n][str(ALPHAS[0])]['mde80'] for n, _ in SINGLE}
    reached = {n: v for n, v in mde05.items() if v is not None}
    smallest = min(reached.items(), key=lambda kv: kv[1])
    full_max = max(((v['full']['max_power'], rd, k) for rd, row in alt_m.items() for k, v in row.items()))
    unhalved_max = max(((v['ir'], rd, k) for rd, row in alt_m.items() for k, v in row.items()))
    log['fix_round_2'] = dict(
        t=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()), dev=bool(dev), prereg_sha256=prereg,
        code_sha256={os.path.basename(p): lib.sha256_file(p) for p in code_files},
        family_check=fc, quotes=qc, quote_scope=dict(QUOTE_SCOPE), quote_note=dict(QUOTE_NOTE),
        census_now=dict(shadow_family_arms=fam_arms, weight0_source_arms=src_arms, n_arms=len(cen), status_changes_since_registered_run=changed),
        census_equal_to_registered_run=True, inputs_check_max_rel_diff=ichk,
        scales={n: dict(s, ratio_at_0=float(s['sd'] / np.sqrt(s['A'])), hac_max_nondegenerate=hac_max(s)) for n, s in scales.items()}, scale_check=checks,
        scale_check_worst=worst, targets=targets, L_star=Lstar, key=key, reproduction=rep, timing_s=timing,
        mde80_hac=mde, readings=readings, label=label, effect_alternatives_matched=alt_m,
        summary=dict(smallest_mde80_hac_alpha05=dict(world=smallest[0], value=smallest[1]), mde80_hac_alpha05=mde05,
                     not_reached=[n for n, v in mde05.items() if v is None],
                     largest_unhalved=dict(ir=unhalved_max[0], reading=unhalved_max[1], combination=unhalved_max[2]),
                     largest_power_unhalved=dict(power=full_max[0], reading=full_max[1], combination=full_max[2]),
                     largest_power_half=max(v['half']['max_power'] for row in alt_m.values() for v in row.values()),
                     labels_under_alternatives=sorted({v['label'] for row in alt_m.values() for v in row.values()})),
        trial='one counted variant trial (family deterministic): the record\'s single-series simulation rerun at the matched plant levels (2.14, 2.9)')
    log['fix_round_2']['elapsed_s'] = round(time.time() - t0, 1)
    log['fix_round_2']['prereg_sha256_end'] = lib.check_prereg()
    REG.update(key, 'ran', n=D.R_RUNS, note=f"fix round 2 (long-run scale): label {label}; power within 730 d at alpha 0.05 (registered phase): "
               + ', '.join(f"{n} {v:.3f}" for n, v in readings['registered']['power_alpha05'].items()))
    s2 = log['fix_round_2']['summary']
    print(json.dumps(dict(label=label, power_registered={n: round(v, 3) for n, v in readings['registered']['power_alpha05'].items()},
                          power_pooled={n: round(v, 3) for n, v in readings['pooled']['power_alpha05'].items()},
                          mde80_hac_alpha05={n: (None if v is None else round(v, 3)) for n, v in mde05.items()},
                          smallest_mde80=s2['smallest_mde80_hac_alpha05'], largest_unhalved=s2['largest_unhalved'],
                          largest_power_unhalved=s2['largest_power_unhalved'], largest_power_half=round(s2['largest_power_half'], 3),
                          quote_scope={b: s for b, s in QUOTE_SCOPE.items()}, status_changes=len(changed)), indent=1, default=str), flush=True)
    import b_D5b_report
    if dev:
        import tempfile, shutil
        tmp = tempfile.mkdtemp(prefix='d5b_fix2dev_', dir=lib.SCRATCH)
        try:
            b_D5b_report.report(json.loads(json.dumps(log, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))), outd=tmp)
            shutil.copyfile(os.path.join(tmp, 'RESULTS_D5b.md'), os.path.join(lib.SCRATCH, 'd5b_fix2dev_RESULTS.md'))
            print('dev report rendered:', os.path.join(lib.SCRATCH, 'd5b_fix2dev_RESULTS.md'))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        REG_ctx.__exit__(None, None, None)
        return log
    json.dump(log, open(jp, 'w'), indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))
    b_D5b_report.report(json.load(open(jp)))
    return log

if __name__ == '__main__':
    arg = sys.argv[1] if len(sys.argv) > 1 else ''
    if arg == 'fix1': fix1()
    elif arg in ('fix2', 'fix2dev'): fix2(dev=arg == 'fix2dev')
    else: main(dev=arg == 'dev')
