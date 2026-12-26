"""research_V0.11 batch B8, fix round 1 (adversarial verification of the registered B8 run: three minor findings, no serious one).

b8_addons.py is NOT edited (its SHA-256 is asserted equal to the registered file's, 51db1256e58b...). No arm is rerun and no verdict is
re-chosen. What this round does (repeated in RESULTS_B8.md, 'Fix round 1' and 'Verification log'):

1. EVENT GUARD LABEL (finding 1). The registered run wrote verdicts['B8.2-guard'].status = 'failed' (verdict text 'not run ... (gated;
   counted, recorded as not run)'), while the trial register has it 'archived' (not counted in N) and PREREG B8.2 runs the guard only if a
   dummy passes. B8.json's verdict is relabelled 'not run (gated)' (the registered label is kept beside as status_registered_run); the
   register already says 'archived', so it is not touched.
2. B8.3-HOLIDAY 'SAME SIGN BEFORE' (finding 2). The registered reading (D-B8-8, fixed before the run: the sign of the pre-November-2021
   QLIKE gain) stands. The alternative reading the verifier raised (the sign of the descriptive matched-date contrast) is stated beside
   with its numbers from B8.json; it is not adopted (adopting a reading after seeing which one passes would be tuning on outcomes, 2.12).
   Nothing is computed for it here beyond item 3's one-origin reading of the pre-sample gain.
3. ONE-ORIGIN WINDOW START (finding 3; logged as D-B8-20). The first forecast origin of har5_cal_bc is 2017-12-31 (target day 2018-01-01).
   B8.1's sub-sample A (2016-01-01..) and B8.4's P1 (2017-08-17..) start before it, so their registered cells include that origin, while
   B8.2's S1 and B8.3's pre sample start at the origin 2018-01-01 (as B7 and PREREG 2.5's 'F-VOL arms are scored only from 2018-01-01').
   The registered numbers stand (they decided); printed beside: (a) the 2.5-consistent cells (origins from 2018-01-01) for B8.1 A (1 and
   7 days, Holm over the 5 add-ons at 1 day) and B8.4 P1 (1 and 7 days, Holm over the 2 terms per horizon), and (b) the other convention
   (origins from 2017-12-31) for B8.2 S1 and B8.3 pre; each arm's own rule is re-read with the changed cell and the other cells as
   registered. The forecasts are recomputed with the registered module's own functions (build_data, daily_frames, var_forecast, on_rows,
   basis_daily, day_dummy, cmp_d) and first reproduced against B8.json at the registered windows (asserted, max abs diff <= 1e-9).
   No S3 row is scored (no vault_open).

Trial counting (2.9, D-L7 convention as B6's fix round): one infrastructure record ('research' kind, family 'infrastructure'; not a
hypothesis test), registered before the computation and marked ran after it; every DM call runs under its key.
Outputs: out/B8/B8.json gains a 'fix_round_1' key (the registered content is kept; only verdicts['B8.2-guard'] is relabelled, with the
registered label kept beside), out/B8/run_log_fix1.txt; RESULTS_B8.md is rewritten by b8_report.py.
Usage: python3 b8_fix1.py dev (synthetic minutes, throw-away register, no reproduction assert) | run (once, real data)."""
import os, sys, json, time, argparse
sys.dont_write_bytecode = True
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib
import b8_addons as B

T = lib.T
REGISTERED_SHA = '51db1256e58bbd816e42f9b5d6ac20eb365f9c807ac096fdd6ebafa084ec4fdb'   # b8_addons.py of the registered run (B8.json code_sha256)
FIRST_ORIGIN = T('2017-12-31')
A25 = (T('2018-01-01'), B.W81['A'][1])                 # B8.1 A, origins from 2018-01-01 (PREREG 2.5)
P125 = (T('2018-01-01'), B.W84['P1'][1])               # B8.4 P1, origins from 2018-01-01
S1FO = (FIRST_ORIGIN, B.S1F[1])                         # B8.2 S1, origins from the first forecast origin
PREFO = (FIRST_ORIGIN, B.W83['pre'][1])                 # B8.3 pre, origins from the first forecast origin
B81 = ('txtfr', 'exflow', 'adract', 'hash', 'fee')
INFRA_NAME = 'batch B8 fix round 1: one-origin window-start readings of the registered B8 daily forecasts (not a hypothesis test)'
LOGF = None

def log(*a):
    s = time.strftime('%H:%M:%S') + ' ' + ' '.join(str(x) for x in a)
    print(s, flush=True)
    if LOGF:
        with open(LOGF, 'a') as f: f.write(s + '\n')

def code_files():
    return B.code_files() + [os.path.join(HERE, 'b8_fix1.py')]

def cell(c):
    return {k: c.get(k) for k in ('n', 'first', 'last', 'qlike_ref', 'qlike_arm', 'gain', 'dm', 'p', 'holm5', 'holm2')}

def diff(mine, reg):
    """max abs difference of n, gain, dm, p between a recomputed cell and the registered one"""
    out = 0.
    for k in ('n', 'gain', 'dm', 'p'):
        a, b = mine.get(k), reg.get(k)
        if a is None and b is None: continue
        if a is None or b is None: return float('inf')
        out = max(out, abs(float(a) - float(b)))
    if mine.get('first') != reg.get('first'): return float('inf')
    return out

def compute(D, R8, Kinf, real):
    F = B.daily_frames(D.G)
    REF = {h: B.var_forecast(F[h], h) for h in (1, 7)}
    FC = {}
    for a in B81:
        for h in (1, 7): FC[(f'B8.1-{a}', h)] = B.var_forecast(F[h], h, B.on_rows(D.cm[a], F[h]['idx']))
    for a in ('premium', 'discount'):
        for h in (1, 7): FC[(f'B8.4-{a}', h)] = B.var_forecast(F[h], h, B.basis_daily(D, a, F[h]['idx']))
    terms = dict(cpi=(D.cpi, 0), fomc=(D.fomc, 0), fomc_next=(D.fomc, 1))
    for a, (dates, lag) in terms.items():                    # exactly run_b82's dummies
        x = B.day_dummy(dates, F[1]['idx'], 1) if lag == 0 else B.day_dummy([(pd.Timestamp(d) + pd.Timedelta(days=1)).strftime('%Y-%m-%d') for d in dates], F[1]['idx'], 1)
        FC[(f'B8.2-{a}', 1)] = B.var_forecast(F[1], 1, x)
    FC[('B8.3-holiday', 1)] = B.var_forecast(F[1], 1, B.day_dummy(D.hol, F[1]['idx'], 1))
    cd = lambda arm, h, win: B.cmp_d(REF[h], FC[(arm, h)], F[h]['rv'], F[h]['idx'], win, h, Kinf)
    first_origin = str(pd.DatetimeIndex(F[1]['idx'])[np.flatnonzero(np.isfinite(REF[1]))[0]].date())
    # ---- reproduction of the registered cells (the windows that decided)
    rep = {}
    for a in B81:
        arm = f'B8.1-{a}'
        for w, win in B.W81.items(): rep[f'{arm}|{w}|h1'] = diff(cd(arm, 1, win), R8[arm]['cells'][w])
        rep[f'{arm}|A|h7'] = diff(cd(arm, 7, B.W81['A']), R8[arm]['h7']['A'])
    for a in ('cpi', 'fomc', 'fomc_next'):
        arm = f'B8.2-{a}'; rep[f'{arm}|S1|h1'] = diff(cd(arm, 1, B.S1F), R8[arm]['cells']['S1'])
    rep['B8.3-holiday|pre|h1'] = diff(cd('B8.3-holiday', 1, B.W83['pre']), R8['B8.3-holiday']['cells']['pre'])
    for a in ('premium', 'discount'):
        arm = f'B8.4-{a}'
        for h in (1, 7): rep[f'{arm}|P1|h{h}'] = diff(cd(arm, h, B.W84['P1']), R8[arm]['cells'][f'P1_h{h}'])
    rep_max = float(max(rep.values()))
    if real and (first_origin != str(FIRST_ORIGIN.date()) or rep_max > 1e-9):
        raise RuntimeError(f'registered cells not reproduced: first origin {first_origin}, max diff {rep_max}: {rep}')
    log('reproduction', first_origin, rep_max)
    out = dict(first_forecast_origin=first_origin, reproduction=dict(max_abs_diff=rep_max, cells=rep), readings={})
    # ---- (a) B8.1 A from 2018-01-01
    c1 = {a: cd(f'B8.1-{a}', 1, A25) for a in B81}
    adj = B.holm([c1[a]['p'] for a in B81])
    for a, x in zip(B81, adj): c1[a]['holm5'] = x
    rd = {}
    for a in B81:
        arm = f'B8.1-{a}'; r = R8[arm]; c7 = cd(arm, 7, A25)
        cond = dict(r['conditions']); cond['A_holm5_p_lt_.05'] = bool(c1[a]['ok'] and c1[a]['holm5'] < .05)
        if a == 'txtfr': cond['A_seen_dm_t_ge_3.8'] = bool(c1[a]['ok'] and c1[a]['dm'] is not None and c1[a]['dm'] >= 3.8)
        rd[arm] = dict(window='A from 2018-01-01', registered=dict(h1=cell(r['cells']['A']), h7=cell(r['h7']['A'])), reading=dict(h1=cell(c1[a]), h7=cell(c7)),
                       conditions=cond, rule_met=all(cond.values()), rule_met_registered=bool(r['rule_met']),
                       family_p=float(max(c1[a]['p'], r['cells']['B']['p'], r['cells']['C']['p'])), family_p_registered=float(r['family_p']))
    # ---- (a) B8.4 P1 from 2018-01-01
    c4 = {(a, h): cd(f'B8.4-{a}', h, P125) for a in ('premium', 'discount') for h in (1, 7)}
    for h in (1, 7):
        adj = B.holm([c4[(a, h)]['p'] for a in ('premium', 'discount')])
        for a, x in zip(('premium', 'discount'), adj): c4[(a, h)]['holm2'] = x
    for a in ('premium', 'discount'):
        arm = f'B8.4-{a}'; r = R8[arm]
        okh = {h: bool(c4[(a, h)]['ok'] and c4[(a, h)]['gain'] >= .02 and c4[(a, h)]['holm2'] < .05) for h in (1, 7)}
        cond = dict(r['conditions']); cond['P1_counts_both_horizons'] = okh[1] and okh[7]
        cond['at_least_2_of_3'] = sum(cond[f'{w}_counts_both_horizons'] for w in B.W84) >= 2
        one = dict(r['reading_1day_only']['counting']); one['P1'] = okh[1]
        psub = [max(c4[(a, 1)]['p'], c4[(a, 7)]['p'])] + [max(r['cells'][f'{w}_h1']['p'], r['cells'][f'{w}_h7']['p']) for w in ('P2', 'P3')]
        rd[arm] = dict(window='P1 from 2018-01-01', registered={f'h{h}': cell(r['cells'][f'P1_h{h}']) for h in (1, 7)}, reading={f'h{h}': cell(c4[(a, h)]) for h in (1, 7)},
                       conditions=cond, rule_met=bool(cond['at_least_2_of_3']), rule_met_registered=bool(r['rule_met']),
                       reading_1day_only_met=sum(one.values()) >= 2, family_p=float(sorted(psub)[1]), family_p_registered=float(r['family_p']))
    # ---- (b) B8.2 S1 and B8.3 pre from the first forecast origin
    for a in ('cpi', 'fomc', 'fomc_next'):
        arm = f'B8.2-{a}'; r = R8[arm]; c = cd(arm, 1, S1FO)
        cond = dict(r['conditions']); cond['S1_p_lt_.05/3'] = bool(c['ok'] and c['p'] < .05 / 3); cond['S1_gain_pos'] = bool(c['ok'] and c['gain'] > 0)
        rd[arm] = dict(window='S1 from 2017-12-31', registered=dict(h1=cell(r['cells']['S1'])), reading=dict(h1=cell(c)), conditions=cond,
                       rule_met=all(cond.values()), rule_met_registered=bool(r['rule_met']))
    r = R8['B8.3-holiday']; c = cd('B8.3-holiday', 1, PREFO)
    cond = dict(r['conditions']); cond['pre_gain_pos'] = bool(c['ok'] and c['gain'] > 0)
    rd['B8.3-holiday'] = dict(window='pre from 2017-12-31', registered=dict(h1=cell(r['cells']['pre'])), reading=dict(h1=cell(c)), conditions=cond,
                              rule_met=all(cond.values()), rule_met_registered=bool(r['rule_met']))
    out['readings'] = rd
    out['verdict_changes'] = [a for a, x in rd.items() if x['rule_met'] != x['rule_met_registered']]
    return out

def alt_reading_b83(R8):
    """finding 2: the alternative reading of 'with the same sign before' (the matched-date contrast), from B8.json only; not adopted"""
    h = R8['B8.3-holiday']; mc = h['matched_contrast']; c = h['conditions']
    same = (mc['pre']['mean_log_rv5_diff'] is not None and mc['post']['mean_log_rv5_diff'] is not None
            and np.sign(mc['pre']['mean_log_rv5_diff']) == np.sign(mc['post']['mean_log_rv5_diff']))
    return dict(registered_reading='sign of the pre-2021-11 QLIKE gain (D-B8-8; docstring of b8_addons.py; fixed before the run)',
                registered_pre_gain=h['cells']['pre']['gain'], registered_pre_dm=h['cells']['pre']['dm'],
                own_factor_pre_gain=h['own_factor_reading']['pre'].get('gain'), own_factor_pre_dm=h['own_factor_reading']['pre'].get('dm'),
                alternative_reading='sign of the matched-date contrast (mean log RV5 on closures minus same-month same-weekday open weekdays)',
                contrast_post=mc['post'], contrast_pre=mc['pre'], contrast_same_sign=bool(same),
                own_rule_under_alternative=bool(c['post_gain_gt_placebo_q95'] and c['post_p_lt_.05/2'] and same),
                adopted=False,
                why=("PREREG B8.3's Pass ties 'with the same sign before' to the DM-tested effect of the same sentence (DM p < 0.05/2 in the post sample); "
                     "the matched-date contrast is listed under Metric only, and power.csv attaches 'same sign before' to the DM clause; the reading was "
                     "fixed before the run (D-B8-8, code SHA 51db1256e58b) and switching to the reading under which the arm would advance, after seeing "
                     "both, would be tuning on outcomes (2.12)"),
                would_have_led_to=("own rule met; then the 2.11 (d) specification curve (not run: it is not run for a reading that was not registered) "
                                   "and the F-VOL family condition (pending B9); at most status 'ran (pending B9)', never 'passed' in B8"))

def relabel_guard(V):
    g = dict(V['B8.2-guard'])
    if g.get('status') == 'not run (gated)': return g
    g['status_registered_run'] = g.get('status'); g['verdict_registered_run'] = g.get('verdict')
    g['status'] = 'not run (gated)'
    g['verdict'] = ('not run (gated): no B8.2 dummy met its own rule, and PREREG B8.2 runs the guard only if a dummy passes; '
                    'trial register: archived with the reason (not counted in N)')
    return g

def run(real=True, seed=1):
    global LOGF
    t0 = time.time()
    outdir = B.OUTD if real else os.path.join(lib.SCRATCH, 'rB8_fix1_dev'); os.makedirs(outdir, exist_ok=True)
    LOGF = os.path.join(outdir, 'run_log_fix1.txt')
    pre = lib.check_prereg(); lib.check_snapshot()
    have = lib.sha256_file(os.path.join(HERE, 'b8_addons.py'))
    if have != REGISTERED_SHA: raise SystemExit(f'b8_addons.py differs from the registered file: {have}')
    J = json.load(open(os.path.join(B.OUTD, 'B8.json')))
    if J.get('code_sha256', {}).get('b8_addons.py') != REGISTERED_SHA or not J.get('real'): raise SystemExit('B8.json does not name the registered b8_addons.py')
    log('PREREG', pre[:16], 'b8_addons.py registered', have[:12], 'real' if real else f'synthetic seed {seed}')
    REG = lib.register()
    Kinf = REG.register('infrastructure', INFRA_NAME, dict(batch='B8', stage='fix1-infra', prereg=pre, windows=dict(A25=B.wtxt(A25), P125=B.wtxt(P125), S1FO=B.wtxt(S1FO), PREFO=B.wtxt(PREFO))),
                        ('2016-01-01', '2022-09-30'), code_files(), kind='research',
                        note='infrastructure of batch B8 fix round 1 (D-L7 convention): reproduction of registered daily forecasts and one-origin window-start readings; no arm rerun, no S3 row')
    log('registered infrastructure', Kinf[:16])
    D = B.build_data(real, seed); log('data built', D.checks)
    fx = compute(D, J['results'], Kinf, real)
    fx['alt_reading_b83_holiday'] = alt_reading_b83(J['results'])
    guard_new = relabel_guard(J['verdicts'])
    fx.update(time=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()), prereg_sha256=pre, prereg_sha256_after=lib.check_prereg(), infra_key=Kinf,
              code_sha256={os.path.basename(p): lib.sha256_file(p) for p in (os.path.join(HERE, 'b8_fix1.py'), os.path.join(HERE, 'b8_addons.py'))},
              guard_relabel=dict(before=dict(status=J['verdicts']['B8.2-guard'].get('status_registered_run', J['verdicts']['B8.2-guard'].get('status')),
                                             verdict=J['verdicts']['B8.2-guard'].get('verdict_registered_run', J['verdicts']['B8.2-guard'].get('verdict'))),
                                 after=dict(status=guard_new['status'], verdict=guard_new['verdict']),
                                 register_status=[x.get('status') for x in REG.T.rows() if x.get('key') == J['keys']['B8.2-guard']]),
              elapsed_s=round(time.time() - t0, 1), real=real)
    log('readings', {a: (x['rule_met_registered'], x['rule_met']) for a, x in fx['readings'].items()}, 'verdict changes', fx['verdict_changes'])
    REG.update(Kinf, 'ran', note=f"B8 fix round 1: reproduction max abs diff {fx['reproduction']['max_abs_diff']:.2e}; rule changes under the one-origin readings: {fx['verdict_changes'] or 'none'}")
    if real:
        J['verdicts']['B8.2-guard'] = guard_new
        J['fix_round_1'] = B.jsafe(fx)
        with open(os.path.join(B.OUTD, 'B8.json'), 'w') as f: json.dump(B.jsafe(J), f, indent=1)
        log('written', os.path.join(B.OUTD, 'B8.json'))
    else:
        with open(os.path.join(outdir, 'B8_fix1_dev.json'), 'w') as f: json.dump(B.jsafe(fx), f, indent=1)
        log('dev written', outdir)
    log('done', round(time.time() - t0, 1), 's')
    return fx

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('mode', choices=['dev', 'run']); ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()
    if a.mode == 'dev':
        with lib.temp_register():
            run(real=False, seed=a.seed)
    else:
        run(real=True)
