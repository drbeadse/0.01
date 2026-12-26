"""research_V0.11 batch D11, fix round 1 (PREREG 2.14), run once after the registered D11 run (out/D11/D11.json) and the registered
post-run checks (out/D11/D11_postrun.json). The adversarial verifier made 6 findings, all rated minor; none is a bug that changes a
registered number, so no D11 entry is rerun. b_D11.py and lib*.py are NOT edited: the registered keys are recomputed from the current
files and must equal the keys in out/D11/D11.json. Everything below was fixed before this script's real run (2.13): the new code was
first run on synthetic series with a throw-away register (`python3 b_D11_fix1.py dev`), which reads no outcome data. Choices of this
round (repeated in RESULTS_D11.md, section "Verification log"):

D-D11-9 DEPOSITS (finding 5). PREREG 2.6's deposit paths (25 USD a month from 85 and 250, 50 a month from 1,000, "unless an entry says
  otherwise") were not applied: D11.2-D11.5 run static capital at each size, as B4.2 (whose account D11.3 copies) did. Recorded as an
  interpretation; nothing is rerun. Not measured: with deposits the account outgrows the minimum order sooner, so the 85 and 250 USD
  rows describe the static account and may overstate how long the lot and the minimum bind.
D-D11-10 D11.1 LABEL (finding 1). The mechanical verdict stays (the rule is not met; status 'failed'; no GTD proposal), but the result is
  labelled "inconclusive (rule not met on a noisy point estimate; verdict depends on the assumed outage-length distribution)": the
  main reduction is 10.0% with a 90% outage-bootstrap CI that contains both 0 and 50%, and on the same starts a fixed outage length of
  2 h or 8 h would give a point reduction >= 50% (fixed 30 min: below 0). PREREG gives no outage-length distribution (D-D11-2 chose
  log-uniform on [10 min, 24 h] before the run). Report only; the numbers are D11.json's.
D-D11-11 D11.5-R PROPOSAL (finding 2). Wording only: the range bid's "proposed for shadow" comes from its net-SR CI including 0, not from
  cost (cost 0.0117 SR a year against the 0.08 limit), and, since the range bid is part of V7ns (2.5: share 1, the live default),
  shadowing it duplicates the existing v7z (share 0) and v7q (share 0.25) shadow families (2.5) and creates no new one. It rests on
  D-D11-6's pre-run reading that the range bid is one of the note's "5-minute sleeves" (the note names "range harvest, volatility").
D-D11-12 D11.5-H NET SERIES (finding 3). The harvest kernel (b_D11.hv_d11, B4.2's) has no half-spread input and fills at its limit
  prices, so the H "net" rerun applies the fee but not the half-spread: at 0% fee the net series equals the pre-cost series. The cost
  line (turnover x (half-spread + fee) / sigma) does charge it, so the cost verdict is right. Check on the stored numbers (no new run):
  pre-cost SR = net SR at 0% in every H cell; the net-SR CI's lower end minus the analytic half-spread cost (the 0% cost line,
  turnover x half-spread / sigma) at 0% and at 0.25% must stay > 0 for the CI condition to be unaffected. No verdict can change.
D-D11-13 REGISTER (finding 4). (a) A 'ran' line for the infrastructure registration 872091a1 (it ran in the registered run,
  2026-12-17 14:49-14:54). (b) The D11.4 arms' status lines carry sr = None. trials.Trials.add() writes no second line with the same key
  and status, so each arm's sr is recorded on a counted variant 'D11.4-x-sr-fix1' (family deterministic, kind variant, 'ran' only;
  decides nothing): sr = the TOST t of |Delta CAGR| < 0.3 point, min((d + 0.3) / se, (0.3 - d) / se), where d = Delta CAGR (points) and
  se = the SD of the paired stationary-bootstrap draws of d, recomputed with the registered function (b_D11.equiv_boot), seed
  (seed_of(1104)), 5,000 draws and block rule from the registered daily returns (out/D11/D11_4_daily_returns.csv.gz, read with
  round-trip float precision); the arm's sr = the smallest t over the three sizes and the cost levels its pass names (the counterpart
  of its p = the largest p over them, and of its cross-family p = the largest Holm p over the sizes). n = 4,360 days, as registered.
  Reproduction: every recomputed d, p_tost, p_lo, p_hi, block and 90% CI must equal D11.json's (max abs difference recorded). (c) The
  post-run checks' first run under a throw-away register (during verification, before the registered run of b_D11_post.py at
  14:58) is recorded as a counted variant of the infrastructure family ('ran'). (d) One infrastructure registration for this round.
D-D11-14 WORDING (finding 6). (i) D11.4 shadow default: where no arm is eligible and (b) is not within 0.3 point of U (85 and 250 USD),
  "(b) stays by default"; where no arm is eligible and (b) is within (1,000 USD), (b) is the only candidate. (ii) D11.5-LD at 85 USD:
  "not testable at this size" (the ladder's 8.5 USD lot is below the minimum on all 3,630 days, D11_postrun.json), not a cost result;
  the registered status 'failed' is mechanical. (iii) RESULTS_B7.md: B7.5-4h's cross-family column and the two sentences that say
  "pending D1, D11" are updated to the complete Holm over 18 (0.4023, not met), by exact string replacement (each must occur once);
  B7.json and b7_report.py are not edited (a regeneration of RESULTS_B7.md would restore the old wording; the result lives in
  out/D11/D11.json, cross_family).
"""
import os, sys, json, time, hashlib
sys.dont_write_bytecode = True
os.environ.setdefault('OMP_NUM_THREADS', '2'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1'); os.environ.setdefault('MKL_NUM_THREADS', '1')
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib
import b_D11 as X

OUTD = X.OUTD
NAME_FIX = 'batch D11 fix round 1: register corrections and relabels after verification (findings 1-6); decides nothing'
NAME_TMP = ('batch D11 post-run descriptive checks: first run under a throw-away register during verification (uncounted then; '
            'recorded in fix round 1); decides nothing')
B7_MD = os.path.join(lib.OUT, 'B7', 'RESULTS_B7.md')
B7_EDITS = [
    ('| B7.5-4h | 0.0224 | 0.4023 | 0.0447 | pending D1, D11 | yes |',
     '| B7.5-4h | 0.0224 | 0.4023 | 0.0447 | not met (complete Holm over 18: 0.4023; out/D11/RESULTS_D11.md) | yes |'),
    ('so the list of 18 is incomplete: "met" needs Bonferroni over 18 (an upper bound of the final Holm p).',
     'so the list of 18 is incomplete: "met" needs Bonferroni over 18 (an upper bound of the final Holm p). Update (D11 fix round 1, '
     '2026-12-22): D1.1 and D11.4 have since run; the complete Holm over the 18 arms (out/D11/D11.json, cross_family) gives B7.5-1h 1.0000 '
     'and B7.5-4h 0.4023, so neither is met; the cross-family column below is updated.'),
    ("the cross-family Holm is 'pending D1, D11' with Bonferroni over 18 at 0.4023 in any case",
     "the cross-family Holm, 'pending D1, D11' when this was written, is now complete and not met: Holm over 18 = 0.4023, "
     "out/D11/RESULTS_D11.md"),
]

def fix_files(): return [os.path.join(HERE, f) for f in ('b_D11_fix1.py', 'b_D11.py', 'lib.py', 'lib_engine.py', 'lib_stats.py')]

def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()

def tost_t(d, se, m):
    if not (se > 0): return dict(t_tost=None, t_lo=None, t_hi=None)
    t_lo = (d + m) / se; t_hi = (m - d) / se
    return dict(t_tost=float(min(t_lo, t_hi)), t_lo=float(t_lo), t_hi=float(t_hi))

def check_keys(R, prereg):
    """the registered keys recomputed from the current b_D11.py and lib files (unchanged code and configs)"""
    out = {}
    for arm, entry, hyp, what in X.ARMS:
        k = lib.Register.make_key(dict(X.arm_config(arm, entry, prereg), family='deterministic', name=f'{arm} {hyp}: {what}'),
                                  ('2014-01-01', '2026-12-08'), X.code_files())
        out[arm] = bool(k == R['keys'][arm])
    return dict(all_equal=bool(all(out.values())), per_arm=out)

def d114_sr(rets, old_cells, K):
    """TOST t of every D11.4 cell with the registered bootstrap (seed, draws, block rule); reproduction against D11.json"""
    m = X.MARGIN; cells = {}; arms = {}; mx = 0.
    for a in X.D4_ARMS:
        ts = []
        for C in X.SIZES:
            for ex in X.D4_COSTS[a]:
                rx = rets[f'{a}|{int(C)}|{ex}']; rU = rets[f'U|{int(C)}|{ex}']
                eq = X.equiv_boot(rx.values, rU.reindex(rx.index).values, m, seed=X.SEEDS['D11.4'], key=K[a])
                c = dict(d_cagr=eq['est'], se=eq['se'], p_tost=eq['p_tost'], p_lo=eq['p_lo'], p_hi=eq['p_hi'], ci90=list(eq['ci90']), block=eq['block'])
                c.update(tost_t(eq['est'], eq['se'], m))
                o = old_cells.get(f'{int(C)}|{ex}|{a}') if old_cells else None
                if o is not None:
                    dif = [abs(c['d_cagr'] - o['d_cagr']), abs(c['p_tost'] - o['p_tost']), abs(c['p_lo'] - o['p_ni']), abs(c['p_hi'] - o['p_hi']),
                           abs(c['block'] - o['block']), abs(c['ci90'][0] - o['d_cagr_ci90'][0]), abs(c['ci90'][1] - o['d_cagr_ci90'][1])]
                    c['repro_max_abs_diff'] = float(max(dif)); mx = max(mx, c['repro_max_abs_diff'])
                cells[f'{int(C)}|{ex}|{a}'] = c
                if c['t_tost'] is not None: ts.append((c['t_tost'], int(C), ex))
        t0 = min(ts) if ts else (None, None, None)
        arms[a] = dict(sr=t0[0], at=f'{t0[1]} USD {t0[2]}' if t0[1] else None, t_by_cell={f'{C}|{ex}': t for t, C, ex in ts})
    return dict(cells=cells, arms=arms, repro_max_abs_diff=mx)

def h_spread_check(R):
    A5 = R['D11.5']; out = {}
    for C in ('85', '250', '1000'):
        o = A5['cells'][f'H|{C}']; sc = o['f0']['cost_sr']
        out[C] = dict(pre_sr=o['pre_sr'], net_sr_f0=o['f0']['net_sr'], pre_eq_net_f0=bool(o['pre_sr'] == o['f0']['net_sr']), spread_cost_sr=sc,
                      ci_lo_f0=o['f0']['net_sr_ci90'][0], ci_lo_f0_minus_spread=o['f0']['net_sr_ci90'][0] - sc,
                      ci_lo_f25=o['f25']['net_sr_ci90'][0], ci_lo_f25_minus_spread=o['f25']['net_sr_ci90'][0] - sc)
        out[C]['ci_condition_unchanged'] = bool((out[C]['ci_lo_f0_minus_spread'] > 0) == o['f0']['net_ci_above_0'] and (out[C]['ci_lo_f25_minus_spread'] > 0) == o['f25']['net_ci_above_0'])
    return out

def edit_b7(path, apply=True):
    txt = open(path, encoding='utf-8').read(); before = sha(path); cnt = {}
    for old, new in B7_EDITS:
        cnt[old[:40]] = txt.count(old)
        if txt.count(old) != 1: raise RuntimeError(f'RESULTS_B7 edit: expected one occurrence of {old[:60]!r}, found {txt.count(old)}')
        txt = txt.replace(old, new)
    if apply: open(path, 'w', encoding='utf-8').write(txt)
    return dict(path=os.path.relpath(path, HERE), sha256_before=before, sha256_after=hashlib.sha256(txt.encode('utf-8')).hexdigest(), occurrences=cnt,
                edits=[dict(old=o, new=n) for o, n in B7_EDITS], pending_left=txt.count('pending D1, D11'))

def register_fix(REG, prereg, R):
    K = {}
    for a in X.D4_ARMS:
        K[a] = REG.register('deterministic', f'D11.4-{a}-sr-fix1 tricks_lore-H11V: {X.ARM_NAME[a]}: register sr (TOST t) recomputed in fix round 1; decides nothing',
                            dict(X.arm_config(f'D11.4-{a}', 'D11.4', prereg), fix_round=1, purpose='register sr = TOST t from the registered daily returns (D-D11-13)'),
                            ('2014-01-01', '2025-12-08'), fix_files(), kind='variant',
                            note=f'fix round 1 (verifier finding 4): sr of D11.4-{a} (key {R["keys"][f"D11.4-{a}"][:16]}); counted variant, decides nothing')
    Ktmp = REG.register('infrastructure', NAME_TMP, dict(batch='D11', purpose='record of the uncounted first run of the post-run checks', prereg=prereg, fix_round=1),
                        ('2014-01-01', '2026-11-30'), [os.path.join(HERE, f) for f in ('b_D11_fix1.py', 'b_D11_post.py', 'b_D11.py', 'lib.py', 'lib_engine.py', 'lib_stats.py')],
                        kind='variant', note='fix round 1 (verifier finding 4): recorded after the fact; counted')
    Kfix = REG.register('infrastructure', NAME_FIX, dict(batch='D11', purpose='fix round 1', prereg=prereg), ('2014-01-01', '2026-12-08'), fix_files(), kind='research',
                        note='D-D11-9..14; no D11 entry rerun')
    return K, Ktmp, Kfix

def main(dev=False):
    t0 = time.time(); prereg = lib.check_prereg(); lib.check_snapshot()
    R = json.load(open(os.path.join(OUTD, 'D11.json')))
    out = dict(prereg_sha256=prereg, d11_json_sha256=sha(os.path.join(OUTD, 'D11.json')), b_D11_sha256=sha(os.path.join(HERE, 'b_D11.py')))
    out['keys_recomputed'] = check_keys(R, prereg)
    if not out['keys_recomputed']['all_equal']: raise RuntimeError('b_D11.py, lib files or configs differ from the registered run')
    if dev:
        # synthetic daily returns with the columns of the registered file (2.13: no outcome data), throw-away register
        rng = np.random.default_rng(7); n = 600; cols = {}
        base = rng.standard_t(4, size=n) * .02
        for C in X.SIZES:
            for ex in ('cex0', 'cex25'):
                for a in X.D4_ALL: cols[f'{a}|{int(C)}|{ex}'] = base + (0 if a == 'U' else rng.normal(0, .001, n))
        rets = pd.DataFrame(cols, index=pd.date_range('2014-01-02', periods=n, freq='D'))
        with lib.temp_register() as REG:
            K, Ktmp, Kfix = register_fix(REG, prereg, R)
            s = d114_sr(rets, None, K)
            for a in X.D4_ARMS: REG.update(K[a], 'ran', sr=s['arms'][a]['sr'], n=n, note='dev')
            REG.update(Ktmp, 'ran', note='dev'); REG.update(Kfix, 'ran', note='dev')
            print(json.dumps(X.jsonable(s['arms']), indent=1)); print([ (r['status'], r.get('sr'), r['name'][:40]) for r in REG.T.rows()])
        print('h check', json.dumps(h_spread_check(R), indent=1))
        import tempfile, shutil
        d = tempfile.mkdtemp(dir=lib.SCRATCH); p = os.path.join(d, 'RESULTS_B7.md'); shutil.copy(B7_MD, p)
        print('b7 edit (scratch copy)', json.dumps(edit_b7(p), indent=1)[:1500]); shutil.rmtree(d)
        return
    REG = lib.register()
    if any(r.get('name', '') == NAME_FIX for r in REG.T.rows()): raise SystemExit('fix round 1 already registered: a rerun must be registered as a counted variant')
    n0 = len(REG.T.rows())
    K, Ktmp, Kfix = register_fix(REG, prereg, R)
    out['keys'] = dict(sr_variants=K, throwaway_record=Ktmp, fix=Kfix)
    # (b) D11.4 sr from the registered daily returns
    rets = pd.read_csv(os.path.join(OUTD, 'D11_4_daily_returns.csv.gz'), index_col=0, float_precision='round_trip')
    s = d114_sr(rets, R['D11.4']['cells'], K); out['D11.4_sr'] = s
    A4 = R['D11.4']
    for a in X.D4_ARMS:
        x = s['arms'][a]
        REG.update(K[a], 'ran', sr=x['sr'], n=A4['runs'][f'85|cex0|{a}']['days'],
                   note=(f"fix round 1 correction (D-D11-13): sr of D11.4-{a} (key {R['keys'][f'D11.4-{a}'][:16]}) = min TOST t {x['sr']:.4f} at {x['at']}; "
                         f"Holm p by size 85/250/1000 {A4['sizes']['85']['holm'][a]:.4f}/{A4['sizes']['250']['holm'][a]:.4f}/{A4['sizes']['1000']['holm'][a]:.4f}; "
                         f"cross-family p {A4['cross_family_p'][a]:.4f}; reproduction max abs diff {s['repro_max_abs_diff']:.1e}; registered 'failed' stands"))
    # (a) 'ran' for the infrastructure registration of the registered run
    ki = R['key_infra']
    if not any(r.get('key') == ki and r.get('status') == 'ran' for r in REG.T.rows()):
        REG.update(ki, 'ran', note='status line added in fix round 1 (verifier finding 4, D-D11-13): the reference runs and the engine and sleeve equivalence checks ran in the '
                                   'registered D11 run, 2026-12-17 14:49-14:54 (out/D11/run_log.txt; checks ok)')
    # (c) the throw-away first run of the post-run checks
    REG.update(Ktmp, 'ran', note='the three checks of key 2d6189f04666 (b_D11_post.py), first run once on real outputs under lib.temp_register during verification on 2026-12-17, '
                                 'before the registered run at 14:58; deterministic, printed only, not kept; decides nothing')
    # (3) H net series vs the spread
    out['D11.5_H_spread'] = h_spread_check(R)
    # (6 iii) RESULTS_B7
    out['B7_edit'] = edit_b7(B7_MD)
    # (d) the fix round itself
    REG.update(Kfix, 'ran', note=('D-D11-9..14: D11.1 labelled inconclusive (status failed stands); D11.5-R proposal from the net-SR CI, duplicates v7z/v7q; '
                                  'D11.5-LD@85 not testable (status failed mechanical); H net omits spread (CI unaffected); D11.4 sr on variants; RESULTS_B7 updated'))
    out['register_rows_added'] = list(REG.T.rows()[n0:])
    out['prereg_after'] = lib.check_prereg(); out['elapsed_s'] = time.time() - t0
    json.dump(X.jsonable(out), open(os.path.join(OUTD, 'D11_fix1.json'), 'w'), indent=1)
    print(json.dumps(X.jsonable({k: v for k, v in out.items() if k not in ('D11.4_sr', 'register_rows_added')}), indent=1)[:4000])
    print('sr', {a: (x['sr'], x['at']) for a, x in s['arms'].items()}, 'repro', s['repro_max_abs_diff'])

if __name__ == '__main__':
    main(dev=len(sys.argv) > 1 and sys.argv[1] == 'dev')
