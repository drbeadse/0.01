"""research_V0.11 batch D5b: RESULTS_D5b.md from the run log of b_D5b.py (called once by b_D5b.main after the run; no computation on data)."""
import os, json
import numpy as np
import lib
import b_D5b as B

f3 = lambda v: '-' if v is None or (isinstance(v, float) and not np.isfinite(v)) else f'{v:.3f}'
f4 = lambda v: '-' if v is None or (isinstance(v, float) and not np.isfinite(v)) else f'{v:.4f}'
def fmde(v): return '> 4.0 (not reached on the grid)' if v is None else f'{v:.2f}'
def fe(v): return f'{v:.3e}'
def lowhigh(rel): return f'{abs(100 * rel):.2f}% ' + ('lower' if rel < 0 else 'higher')
def alt_max(fx):
    """the largest unhalved in-sample IR over the S1 + S2 combinations of fix round 1, and where it occurs"""
    v, rd, k = max((v['ir'], rd, k) for rd, row in fx['effect_alternatives'].items() for k, v in row.items())
    return v, f'{k}, {rd}'

def fmde_h(v, mh):
    """an MDE80 on the in-sample (long-run) scale; mh = fix_round_2.mde80_hac[world]"""
    return f"> {mh['top_of_grid_hac']:.2f} (not reached on the grid)" if v is None else f'{v:.2f}'

def _and(xs):
    xs = list(xs); return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]

def statement_sentence(fx2):
    st = [b for b, s in fx2['quote_scope'].items() if s == 'statement']; rg = [b for b, s in fx2['quote_scope'].items() if s == 'register']
    return (f"{_and(st)} say so in a batch-level sentence of their own RESULTS files; the other {len(rg)} ({', '.join(rg)}) have no batch-level "
            "statement of what enters the vault, so their census rests on the register, cross-checked against their quoted verdict lines (census below).")

def scope_sentence(fx2):
    st = [b for b, s in fx2['quote_scope'].items() if s == 'statement']; rg = [b for b, s in fx2['quote_scope'].items() if s == 'register']
    return (f"For {_and(st)} the quote is the batch's own batch-level statement that it creates no shadow family or weight-0 source (nothing new "
            f"enters the vault). {_and(rg)} have no such statement in their RESULTS files (fix round 1 found this for B5; the second verification round "
            "for B1, B4 and B10; fix round 2 applied the same test to every batch and found it for B2, B6 and B7 too): their census rests on the register "
            "alone, and their quotes, listed in each row, are only verdict and consequence lines that the register's final statuses can be checked against "
            "(for B1, B2, B4, B6, B7 and B10 one or more per entry in a money or forecast family; for B5 the cells of its three arms whose pass would "
            "create a forward item).")

def unhalved_best(fx2):
    """the largest simulated power at an unhalved IR: (power, reading, combination, world)"""
    am = fx2['effect_alternatives_matched']
    return max(((p, rd, k, w) for rd, row in am.items() for k, v in row.items() for w, p in v['full']['power'].items() if p is not None))

def mc_note(p, n=10_000, bar=.8):
    se = float(np.sqrt(p * (1 - p) / n))
    return f"; within Monte Carlo error of {bar:.2f} (SE {se:.3f})" if abs(bar - p) < 3 * se else ''

def combo_sentence_fx2(fx2):
    sm = fx2['summary']; am = fx2['effect_alternatives_matched']
    allbelow = all(v['full']['below_bar_all_worlds'] for row in am.values() for v in row.values())
    lu = sm['largest_unhalved']; lp = sm['largest_power_unhalved']
    return (f"Other ways of combining S1 and S2 give other in-sample IRs (up to {lu['ir']:.2f} unhalved: {lu['combination']}, {lu['reading']}); at half of "
            f"each, the power on the in-sample scale is at most {sm['largest_power_half']:.3f} in any world, so the label does not depend on the combination "
            f"(D-D5b-3). Planted unhalved (not the 2.10 rule), the power " + ('stays below 0.80 in every world' if allbelow else 'reaches 0.80 in some world')
            + f" (largest {lp['power']:.3f}: {lp['combination']}, {lp['reading']}, in {unhalved_best(fx2)[3]}{mc_note(lp['power'])}); the smallest MDE80 on the in-sample scale is "
            f"{sm['smallest_mde80_hac_alpha05']['value']:.2f} ({sm['smallest_mde80_hac_alpha05']['world']}), not fix round 1's 2.04 in D5's units. ")

def all_robust(log):
    fx2 = log.get('fix_round_2')
    if fx2: return all(fx2['readings'][rd]['label_robust_all_worlds'] for rd in fx2['readings'])
    return all(p['readings'][rd]['label_robust_all_worlds'] for p in log['plans'].values() if 'readings' in p for rd in p['readings'])

def scale_section(A, fx2, pl):
    grid = list(B.IR_GRID); i1, i2, i4 = grid.index(1.), grid.index(2.), grid.index(4.)
    sc, ck, Ls, mh = fx2['scales'], fx2['scale_check'], fx2['L_star'], fx2['mde80_hac']
    A("**In-sample (long-run) scale of each world (fix round 2; D-D5b-10).** The in-sample IR is t x sqrt(365 / days) with t on a fixed-b HAC SE, so it "
      "measures the mean difference against the long-run SD of the series. D5's IR units, in which the registered run planted half of it, are each world's "
      "marginal SD (the raw series' SD in the bootstrap worlds). A plant of D5 level L has the in-sample-scale IR L sd / omega(L), with omega(L) the long-run "
      "SD of the planted series: constant in the synthetic worlds (constant plant), and growing with L in the bootstrap worlds, where D5's proportional plant "
      "x + c|x| is the stationary bootstrap of a transformed source and carries the volatility clustering of |x| (b_D5b.world_scale; analytic, given the "
      f"source). Checked on D5's own 10,000 paths per world (same seeds): Var(730-day mean) x 730 against the analytic 730-day value, largest "
      f"|ratio - 1| {fx2['scale_check_worst']:.3f} (Monte Carlo).")
    A('')
    A('| world | long-run variance | in-sample IR per D5 IR unit (small plants) | in-sample IR at D5 IR 1 / 2 / 4 | largest in-sample IR of a non-degenerate plant | '
      'D5 plant level for the planted IR, registered / pooled | empirical / analytic long-run variance at D5 IR 0 / 1 / 2 / 4 | fixed-b variance / long-run variance (null paths) |')
    A('|---|---|---|---|---|---|---|---|')
    for w, s in sc.items():
        g = mh[w]['grid_hac']; c = ck[w]
        emp = ' / '.join(f"{c[f'{L:.4f}']['empirical_over_analytic']:.3f}" for L in (0., 1., 2., 4.))
        A(f"| {w} | {s['why']} | {s['ratio_at_0']:.3f} | {g[i1]:.3f} / {g[i2]:.3f} / {g[i4]:.3f} | "
          + ('unbounded (constant plant)' if s['hac_max_nondegenerate'] is None else f"{s['hac_max_nondegenerate']:.3f} (plant degenerate at D5 IR {s['Lmax']:.2f})")
          + f" | {f3(Ls[w]['plan|registered'])} / {f3(Ls[w]['plan|pooled'])} | {emp} | {c['fixedb_var_over_lrv_at_0']:.3f} |")
    A('')
    ar = sc.get('ar02'); bsw = [w for w, s in sc.items() if s['kind'] == 'boot']
    rg = fx2['readings']['registered']['ir_planted']
    if ar:
        small = ', '.join(f"{w} {sc[w]['ratio_at_0']:.3f}" for w in bsw)
        bound = ', '.join(f"{w} {sc[w]['hac_max_nondegenerate']:.2f}" for w in bsw)
        top4 = ', '.join(f"{mh[w]['top_of_grid_hac']:.2f} ({w})" for w in bsw)
        lrr = [sc[w]['A'] / sc[w]['marg_var'] for w in bsw]; lr_lo, lr_hi = min(lrr), max(lrr)
        A(f"In ar02 the long-run variance is 1.5 times the marginal one, so one D5 IR unit is {ar['ratio_at_0']:.3f} on the in-sample scale: the registered "
          f"plant of {rg:.3f} was {rg * ar['ratio_at_0']:.3f} on the in-sample scale, and the plan now plants D5 level {Ls['ar02']['plan|registered']:.3f}. "
          f"In the bootstrap worlds the demeaned series are negatively autocorrelated (long-run variance {lr_lo:.2f}-{lr_hi:.2f} of the marginal variance), "
          f"so small plants read higher on the in-sample scale ({small} per D5 unit); larger plants read lower, because the proportional plant adds long-run "
          f"variance, and the in-sample-scale IR of a non-degenerate plant is bounded ({bound}): D5's IR 4 is only {top4} on the in-sample scale. "
          "So, where the MDE80 is reached, D5's units overstate it on the in-sample scale in ar02 and in the bootstrap worlds (the plan table "
          "below); in bs_v7z and bs_v7q the power stays below 0.80 up to D5's IR 4, close to their largest non-degenerate plant. The fixed-b estimator's own "
          "downward bias (last column; about 0.90 of the "
          "long-run variance where the series is uncorrelated, 1 - b + b^2/3 for the Bartlett kernel at b = 0.1) applies to the in-sample SE too: it makes "
          "the in-sample IR read about 5% high on average, which would lower every matched plant a little further. It is not corrected here (the forward "
          "test's fixed-b boundaries already account for it in the simulated power).")
        A('')

def report(log, outd=None):
    L = []; A = L.append
    fdr = json.load(open(os.path.join(lib.OUT, 'D6', 'program_fdr.json')))
    cen = log['census']; plans = log['plans']; rc = log['reference_curves']; grid = rc['grid']
    a0 = B.ALPHAS[0]
    A('# RESULTS_D5b: batch D5b, forward-vault power and MDE per family (research_V0.11)')
    A('')
    A(f"PREREG.md SHA-256 {log['prereg_sha256']} before the run and {log['prereg_sha256_end']} after it (out/prereg.sha256; unchanged, not edited). "
      f"Run started {log['t_start']} UTC, {log['elapsed_s'] / 60:.1f} minutes, at most 2 worker processes (one thread each). Code SHA-256 (first 12): "
      + ', '.join(f'{k} {v[:12]}' for k, v in log['code_sha256'].items()) + '. lib*.py are batch L\'s and b_D5.py / b_D5_report.py are D5\'s (imported, none edited). '
      'D5b reads no forward data and no S3 outcome (B7\'s file is read for its S1 and S2 entries only), so no vault_open trial is counted. '
      'Development ran on synthetic stand-ins for every B input (one chunk, a throw-away register; `python3 b_D5b.py dev`); the registered run ran once.')
    A('')
    fx = log.get('fix_round_1')
    if fx:
        A(f"**Fix round 1** ({fx['t']} UTC, after the adversarial verifier; see the Verification log at the end; `python3 b_D5b.py fix1`, "
          f"{fx['elapsed_s']:.0f} s). PREREG.md SHA-256 {fx['prereg_sha256'][:16]}... before and {fx['prereg_sha256_end'][:16]}... after (unchanged). "
          'The census and the consequence-quote check were rerun with the corrected sets (F-EXEC added to the forecast families whose pass creates a weight-0 '
          'source; every B family classified; B5\'s quotes replaced), the in-sample effect was re-derived from B7.json\'s S1 and S2 entries and its S1 + S2 '
          'combination sensitivity added; the rest is report wording. No simulation was rerun and no simulated number changed, so the registered numbers below '
          'are the registered run\'s (D5b.json keeps them as written; the fix round\'s output is under fix_round_1) and no trial was added (2.14, 2.9). Census '
          f"after the fix: shadow-family passes {len(fx['census_now']['shadow_family_arms'])}, weight-0 source passes "
          f"{', '.join(fx['census_now']['weight0_source_arms']) or 'none'}, F-EXEC passes {len(fx['family_check']['f_exec_passed'])} "
          f"(equal to the registered run: {fx['census_equal_to_registered_run']}). Code SHA-256 (first 12) in the fix round: "
          + ', '.join(f'{k} {v[:12]}' for k, v in fx['code_sha256'].items()) + '. ' + fx.get('dry_run_note', ''))
        A('')
    fx2 = log.get('fix_round_2')
    rep_sha = lib.sha256_file(os.path.abspath(__file__))
    if fx2:
        A(f"**Fix round 2** ({fx2['t']} UTC, after the second adversarial verification round; Verification log, round 2; `python3 b_D5b.py fix2`, "
          f"{fx2['elapsed_s'] / 60:.1f} minutes, at most 2 worker processes). PREREG.md SHA-256 {fx2['prereg_sha256'][:16]}... before and "
          f"{fx2['prereg_sha256_end'][:16]}... after (unchanged). (1) The planted IR and the MDE80 are now on the in-sample scale: the in-sample IR is a "
          "t on a fixed-b HAC (long-run) SE, while D5's IR units, in which the registered run planted it, are each world's marginal SD; the two differ "
          "where the series is autocorrelated (AR(1) 0.2) or the plant adds long-run variance (the proportional plant of the published-series "
          "bootstraps). Each world's long-run scale was computed analytically and checked on D5's own paths, the plant level of each world was set "
          "so that its long-run-scale IR equals the planted IR, and the record's single-series simulation was rerun at those levels (one counted "
          f"variant trial, key {fx2['key'][:16]}, 2.14 and 2.9; 10,000 runs per world, D5's seeds). The worlds whose scale is unchanged (iid, t3, "
          f"GARCH) reproduce the registered plan exactly ({fx2['reproduction']['compared']} numbers, largest |difference| "
          f"{fx2['reproduction']['max_abs_diff']:.1e}). The MDE80 of every world is the registered power curve mapped onto the long-run scale. "
          "(2) The consequence quotes and their scope were corrected: only B3, B8 and B9 state at batch level what they create; the census of the "
          "other seven batches rests on the register, and their quotes are verdict lines. The registered run's numbers are kept in D5b.json as written "
          "and in the tables marked 'registered run'; where fix round 2 gives a number on the in-sample scale, that number is the plan's. Code "
          "SHA-256 (first 12) in fix round 2: " + ', '.join(f'{k} {v[:12]}' for k, v in fx2['code_sha256'].items()) + '. Before the run, the '
          'fix-round code was run once in development mode (`python3 b_D5b.py fix2dev`: a temp register, one chunk, a synthetic stand-in effect, the '
          'report rendered into the scratchpad and deleted).'
          + (f" b_D5b_report.py was edited after the run for report wording only (no computation; current SHA-256 first 12 "
             f"{rep_sha[:12]}), and this file was re-rendered from D5b.json." if rep_sha != fx2['code_sha256']['b_D5b_report.py'] else ''))
        A('')
    A(f"Program error rates (D6.4, printed beside every family verdict): FDR {fdr['gate_as_written']['FDR']:.3f}, FWER {fdr['gate_as_written']['FWER']:.3f} "
      f"with {fdr['primary_family_test'].capitalize()} primary (D6.2); tighter gate applies: {fdr['tighter_gate_applies']}; descriptive-only: {fdr['descriptive_only']}. "
      'D5b makes no crash result, so the crash registry\'s borderline set (L.1, D-L19) does not apply.')
    A('')
    # ------------------------------------------------------------------ outcome
    fam_arms = cen['shadow_family_arms']; src = cen['weight0_source_arms']
    money = [c for c in cen['arms'] if c['family'] in B.MONEY]
    st = {}
    for c in money: st[c['status']] = st.get(c['status'], 0) + 1
    A('## Outcome')
    A('')
    A(f"- **Shadow families to plan: {len(fam_arms)}.** No arm of B1-B10 in a money family (F-RISK, F-SLEEVE, F-SHORT, F-MULTI, F-FALLBACK) passed "
      f"({len(money)} money-family arm records in the register: " + ', '.join(f'{v} {k}' for k, v in sorted(st.items())) + '). '
      'So D5b plans no family: section 19 and 2.9 count one D5b trial per family it plans, so zero family trials; the umbrella record of vault_2026 lists '
      'no shadow family from this PREREG, and no alpha share is assigned to one. '
      + (statement_sentence(fx2) if fx2 else
         "Every B batch but B5 says the same in its own RESULTS file; B5's file has no batch-level statement, so its census rests on the register "
         '(census below).' if fx else 'Every B batch says the same in its own RESULTS file (census below).'))
    passed_nondet = sorted({c['arm'] for c in cen['arms'] if c['passed'] and c['family'] != 'deterministic'})
    others = ('the only passed arm of B1-B10 outside family deterministic' if len(passed_nondet) == 1
              else 'passed arms of B1-B10 outside family deterministic: ' + ', '.join(passed_nondet))
    for s in src:
        pl = plans.get(s['arm'])
        if pl is None: continue
        rd_src = fx2['readings'] if fx2 else pl['readings']
        rg = rd_src['registered']; po = rd_src['pooled']
        A(f"- **One weight-0 source record planned: {s['arm']}** ({others}; B7: a weight-0 band source, no owner proposal, scored in the "
          f"forward vault at all four 4-hour phases). 2.10 gives each weight-0 source that could be raised above weight 0 a vault record whose spec carries "
          f"'power statement and label (D5b)'; section 19 defines D5b's computation only for risk and return families, so this plan is an interpretation "
          f"(D-D5b-2) for owner or architect confirmation before the record is hashed. Endpoint: the interval score of the 4-hour 80% band against R53 "
          f"(2.10's score for bands); rule: the 2.10 (b) form. In-sample effect (S1 + S2): annual IR {f3(pl['effect']['registered']['S1+S2']['ir'])} "
          f"(registered 00 UTC phase; interval score {lowhigh(pl['effect']['registered']['S1+S2']['rel'])} than R53's) and {f3(pl['effect']['pooled']['S1+S2']['ir'])} "
          f"(four phases pooled; interval score {lowhigh(pl['effect']['pooled']['S1+S2']['rel'])}); planted at half: IR {f3(rg['ir_planted'])} / {f3(po['ir_planted'])}"
          + (" on the in-sample (long-run) scale of each world (fix round 2, D-D5b-10). " if fx2 else '. ')
          + (combo_sentence_fx2(fx2) if fx2 else
             f"Other ways of combining S1 and S2 give other in-sample IRs (up to {alt_max(fx)[0]:.2f} unhalved: {alt_max(fx)[1]}), all "
             f"below the smallest MDE80 of {fx['smallest_mde80_alpha05']:.2f}, so the label does not depend on the combination (D-D5b-3). " if fx else '') +
          f"**Power of the full rule within its 730-day box at alpha 0.05: {f3(min(rg['power_alpha05'].values()))}-{f3(rg['max_power_alpha05'])} "
          f"(registered) and {f3(min(po['power_alpha05'].values()))}-{f3(po['max_power_alpha05'])} (pooled) across D5's seven worlds"
          + (" (fix round 2, in-sample scale; the registered run's D5-unit figures were " + f"{f3(min(pl['readings']['registered']['power_alpha05'].values()))}-"
             f"{f3(pl['readings']['registered']['max_power_alpha05'])} and {f3(min(pl['readings']['pooled']['power_alpha05'].values()))}-"
             f"{f3(pl['readings']['pooled']['max_power_alpha05'])})" if fx2 else '') + ". "
          f"Label: {fx2['label'] if fx2 else pl['label']}** (power below 0.80 in every world: registered {rg['label_robust_all_worlds']}, pooled {po['label_robust_all_worlds']}; "
          'at any smaller alpha share the power is lower still). MDE at 80% power: see the B7.5-4h section. False harm stop at a zero return difference: '
          'not applicable (no money moves).')
    A('- **D5 review flags** (D5_choices.json, review): the harm e-process (bet, chosen under the post-hoc sign-preserving construction; WR is 2.10\'s fallback), '
      'the worlds of a risk family\'s d_t (open point A2) and the construction dependence of the published-series worlds are still open for the owner or '
      'architect. With no family to plan they change no D5b number; the source plan prints its power and MDE under both e-processes (kill as a competing stop) '
      'and in every D5 world' + (', and its label is the same in all of them.' if all_robust(log) else '; its label differs between worlds (see its section).'))
    A('')
    # ------------------------------------------------------------------ census
    A('## Census of the B batches (what D5b must plan)')
    A('')
    fams = fx['forecast_families'] if fx else ['F-CRASH', 'F-VOL', 'F-DIST']
    A('Source: out/trials.jsonl, final status of every key of every B arm (archived keys are superseded by their counted reruns); a money-family pass would '
      f"create a shadow family (2.10, 2.12), a forecast-family ({', '.join(fams)}) pass a weight-0 source"
      + (' (2.10 lists crash monitor, HAR add-ons, bands and fill models; F-EXEC, the family of the fill models, was missing from the registered run\'s set '
         'and was added in fix round 1, D-D5b-8)' if fx else '') + '. Cross-check: the consequence lines quoted below were found verbatim in each '
      "batch's RESULTS file (asserted in the run" + ('; quotes as corrected in fix rounds 1 and 2' if fx2 else '; quotes as corrected in fix round 1' if fx else '') + ').'
      + (' ' + scope_sentence(fx2) if fx2 else
         " For every batch but B5 the quote is the batch's own statement of what it creates; B5's RESULTS file has no batch-level statement of what enters "
         "the vault, so B5's census rests on the register alone and its quotes are only the verdict and consequence cells of its three arms whose pass would "
         'create a forward item.' if fx else ''))
    A('')
    fxq = fx2 or fx
    qsrc = fxq['quotes'] if fxq else cen['quotes']
    ffs = fxq['census_now']['weight0_source_arms'] if fxq else [c['arm'] for c in src]
    A('| batch | money-family arms (family: final status) | forecast-family passes | consequence line (quoted, found) |')
    A('|---|---|---|---|')
    for b in B.B_BATCHES:
        mm = [c for c in money if c['batch'] == b]
        ff = [a for a in ffs if a.split('.')[0] == b]
        q = qsrc.get(b, {}).get('quotes', {})
        scope = (fxq or {}).get('quote_scope', {}).get(b, 'statement')
        if fx2:
            pre = (f"census from the register (no batch-level statement of what enters the vault); quoted: {fx2['quote_note'][b]}: " if scope == 'register'
                   else 'batch-level statement: ')
        else:
            pre = ("checked by the register only (B5's RESULTS has no batch-level statement); verdict and consequence cells of B5.1-policy, B5.2, B5.6-guard "
                   'and B5.6-basis_window: ' if scope == 'register' else '')
        A(f"| {b} | " + ('; '.join(f"{c['arm']} ({c['family']}: {c['status']})" for c in mm) or 'none') + f" | {', '.join(ff) or 'none'} | " + pre
          + ' / '.join(f"\"{k.replace('|', '&#124;')}\" ({'yes' if v else 'NO'})" for k, v in q.items()) + ' |')
    A('')
    if fx:
        fc = fx['family_check']
        A('Family classification (fix round 1, b_D5b.family_check; asserted: every B arm\'s family is classified, and every pass in a family without a vault '
          'consequence is a reviewed one): ' + '; '.join(f"{f} {v['cls']} ({v['arms']} arms, passed: {', '.join(v['passed']) or 'none'})"
                                                         for f, v in fc['families'].items()) + '. F-EXEC passes: '
          + (', '.join(fc['f_exec_passed']) or 'none') + ' (asserted). Passes without a vault consequence: '
          + ('; '.join(f'{a}: {why}' for a, why in fc['no_vault_passes'].items()) or 'none') + '.')
        ch = fx['census_now']['status_changes_since_registered_run']
        A('')
        A(f"Census rerun in fix round 1 ({fx['census_now']['n_arms']} B arms): the same shadow-family passes "
          f"({', '.join(fx['census_now']['shadow_family_arms']) or 'none'}) and weight-0 source passes "
          f"({', '.join(fx['census_now']['weight0_source_arms']) or 'none'}) as the registered run (asserted); arms whose final status changed in the register since the registered run: "
          + ('none' if not ch else '; '.join(f"{a} {v['registered_run']} -> {v['now']}" for a, v in ch.items())) + '.')
        A('')
    if fx2:
        ch2 = fx2['census_now']['status_changes_since_registered_run']
        A(f"Census rerun in fix round 2 ({fx2['census_now']['n_arms']} B arms; the family check and the corrected quotes asserted): shadow-family passes "
          f"{', '.join(fx2['census_now']['shadow_family_arms']) or 'none'}, weight-0 source passes {', '.join(fx2['census_now']['weight0_source_arms']) or 'none'}, "
          f"F-EXEC passes {', '.join(fx2['family_check']['f_exec_passed']) or 'none'}: equal to the registered run (asserted); arms whose final status changed in "
          "the register since the registered run: " + ('none' if not ch2 else '; '.join(f"{a} {v['registered_run']} -> {v['now']}" for a, v in ch2.items())) + '.')
        A('')
    A('Not created by a pass of this PREREG, so outside D5b (D-D5b-6): the unscaled short leg that "stays in the forward-shadow spec" (B6.2 fail branch; '
      'the short-leg shadow is a forward_only collection item, short_leg_small_venue-H1); the crash monitor\'s weight-0 flags and its "uncalibrated" label '
      '(B1.3, B2.1 fail branches); v7z and v7q (V0.06 shadow families, 2.5). If the owner gives any of them a vault_2026 record that can promote, it needs its own '
      'plan (a later D5b-type step), which this batch does not make.')
    A('')
    # ------------------------------------------------------------------ choices and machinery
    cu = log['choices_used']
    A('## D5 choices used and the machinery check')
    A('')
    A(f"- Boundary {cu['boundary']} (Lan-DeMets O'Brien-Fleming-type spending in information time, t-based mapping of the fixed-b statistic; 26 looks "
      f"at days {cu['looks_days'][0]}..{cu['looks_days'][-1]}); variance: {cu['variance']}; futility: {cu['futility']}; calendar floor: {cu['calendar_floor']}; "
      f"return harm bound: {cu['return_harm_bound']}; e-process kill (harm): {cu['harm_eprocess']} (WR printed beside); alpha split: {cu['alpha_split']}.")
    ic = log['inputs_check_max_rel_diff']
    A(f"- D5's world inputs rebuilt with D5's code: largest relative difference from D5.json's logged inputs and boundaries {max(ic.values()):.1e} "
      f"(per item: {', '.join(f'{k} {v:.0e}' for k, v in ic.items())}).")
    rep = log['reproduction']
    A(f"- **D5's registered operating characteristics reproduced exactly**: {rep['compared']} numbers (return rule: 7 single-series worlds x 3 alphas x IR 0-3 x "
      f"promoted within 365 / 730 days, futility, e-kill; risk rule: 3 lib.synthetic() joint worlds x 3 alphas x IR 0-3 x return difference 0 / -1 point x 7 "
      f"quantities), largest |difference| {rep['max_abs_diff']:.1e}. The same simulator, seeds and arithmetic produce every number below.")
    A('')
    # ------------------------------------------------------------------ B7.5-4h
    for s in src:
        pl = plans.get(s['arm'])
        if pl is None: continue
        A(f"## {s['arm']}: power statement of the weight-0 band source (forecast_science-H4)")
        A('')
        A("**In-sample effect** (from out/B7/B7.json, S1 and S2 entries only): the 4-hour PID band's mean interval score minus R53's (negative = the PID is better), "
          "its fixed-b SE recovered exactly from B7's one-sided 95% upper bound (b7_forecasts.fb_upper_p: ub = mean + 1.866 SE), t = -diff / SE, annual IR = "
          "t x sqrt(365 / days). S1 + S2 combines the two windows as independent samples. Approximate: B7 did not save the per-origin scores (D-D5b-3).")
        A('')
        A('| reading | window | origins | days | IS R53 | IS PID | diff | IS rel. to R53 (negative = PID lower, i.e. better) | fixed-b SE | t | annual IR |')
        A('|---|---|---|---|---|---|---|---|---|---|---|')
        for rd in ('registered', 'pooled'):
            for w in ('S1', 'S2', 'S1+S2'):
                e = pl['effect'][rd][w]
                A(f"| {rd} | {w} | {e['n']} | {e['days']:.0f} | {f4(e['r53_is'])} | {f4(e.get('pid_is'))} | {fe(e['diff'])} | {100 * e['rel']:+.2f}% | {fe(e['se'])} | {f3(e['t'])} | {f3(e['ir'])} |")
        A('')
        A("Registered = the pre-set 00 UTC phase (6 non-overlapping origins a day; B7.5's registered evaluation). Pooled = every hourly origin, the four phases "
          "pooled (24 a day; B7 fix round 2), the scoring B7 asks the vault for. Planted (2.10: half the in-sample effect): IR "
          f"{f3(pl['readings']['registered']['ir_planted'])} (registered) and {f3(pl['readings']['pooled']['ir_planted'])} (pooled)"
          + (", on the in-sample (long-run) scale of each world (fix round 2; the plant level this is in D5's units is in the scale table below)." if fx2 else '.'))
        A('')
        if fx2: scale_section(A, fx2, pl)
        alt = (fx or {}).get('effect_alternatives') or pl.get('effect_alternatives')
        if alt and fx2:
            am = fx2['effect_alternatives_matched']
            A('**How S1 and S2 are combined** (fix round 1 table, sensitivity only; the registered planted IR stays the origin-weighted one). Origin weights are '
              'the registered choice (each window weighted by its number of origins, the SEs combined as independent); inverse-variance weights give S2, whose '
              'fixed-b SE is 3 to 3.5 times smaller, most of the weight; each window alone is shown beside. Fix round 2 simulated the power at each planted IR '
              'and at each unhalved IR exactly, on the in-sample scale of every world (alpha 0.05, 10,000 runs per world, Monte Carlo SE at most 0.005; the '
              'fix round 1 column, an upper bound read from the D5-unit reference curves, is kept beside). Unhalved = the full in-sample IR planted '
              '(sensitivity: 2.10 plants half).')
            A('')
            A('| reading | combination | diff | SE | days | t | annual IR | planted IR | power at planted IR, in-sample scale: max over worlds (fix round 2) | '
              'fix round 1 upper bound (D5 units) | power at the unhalved IR: max over worlds (worlds it cannot be planted in) | label |')
            A('|---|---|---|---|---|---|---|---|---|---|---|---|')
            for rd in ('registered', 'pooled'):
                for k, v in alt[rd].items():
                    m = am[rd][k]; un = m['full']['unreachable']
                    wmax = max((p, w) for w, p in m['full']['power'].items() if p is not None)[1]
                    A(f"| {rd} | {k} | {fe(v['diff'])} | {fe(v['se'])} | {v['days']:.0f} | {f3(v['t'])} | {f3(v['ir'])} | {f3(v['ir_planted'])} | "
                      f"{f3(m['half']['max_power'])} | {f3(v['max_power_upper_bound'])} | {f3(m['full']['max_power'])} in {wmax}"
                      + (f" ({', '.join(un)}: above the largest non-degenerate plant)" if un else '') + f" | {m['label']} |")
            A('')
        elif alt:
            A('**How S1 and S2 are combined** (fix round 1, sensitivity only; the registered planted IR stays the origin-weighted one). Origin weights are the '
              'registered choice (each window weighted by its number of origins, the SEs combined as independent); inverse-variance weights give S2, whose fixed-b '
              'SE is 3 to 3.5 times smaller, most of the weight; each window alone is shown beside. Power at the planted IR (alpha 0.05) is read from the '
              'reference curves below: the power at the next grid point at or above it bounds it from above in every world (power rises with IR).')
            A('')
            A('| reading | combination | diff | SE | days | t | annual IR | planted IR | power at planted IR, upper bound (max over worlds) | label |')
            A('|---|---|---|---|---|---|---|---|---|---|')
            for rd in ('registered', 'pooled'):
                for k, v in alt[rd].items():
                    A(f"| {rd} | {k} | {fe(v['diff'])} | {fe(v['se'])} | {v['days']:.0f} | {f3(v['t'])} | {f3(v['ir'])} | {f3(v['ir_planted'])} | "
                      f"{f3(v['max_power_upper_bound'])} | {v['label']} |")
            A('')
        if fx2:
            A('**Power of the full rule within the 730-day box, plant on the in-sample scale (fix round 2; the plan)** (2.10 (b) form: fixed-b GST, tLD, '
              'futility from look 13, calendar floor of day 196 and one top-decile RV day, kill as a competing stop), 10,000 runs per world, D5\'s seeds. '
              'MDE80 on the in-sample scale: the registered power curve of each world (reference section) with its D5-unit grid mapped onto the long-run scale.')
            A('')
            A('| reading | world | plant level in D5 units | alpha 0.05: promoted by day 365 / 730 | futility stop | e-kill (bet) | promoted, WR kill | alpha 0.025 | '
              'alpha 0.0125 | MDE80 (in-sample-scale IR), alpha 0.05 / 0.025 / 0.0125 | MDE80 as IS reduction vs R53 (alpha 0.05) |')
            A('|---|---|---|---|---|---|---|---|---|---|---|')
            for rd in ('registered', 'pooled'):
                for w, row in fx2['readings'][rd]['per_world'].items():
                    r0 = row[str(a0)]; g = lambda a: row[str(a)]; mh = fx2['mde80_hac'][w]
                    A(f"| {rd} | {w} | {f3(row['L_d5_units'])} | {f3(r0['power']['promote365'])} / {f3(r0['power']['promote730'])} | {f3(r0['power']['futility_stop'])} | "
                      f"{f3(r0['power']['e_kill'])} | {f3(r0['power_wr_kill'])} | {f3(g(B.ALPHAS[1])['power']['promote730'])} | {f3(g(B.ALPHAS[2])['power']['promote730'])} | "
                      + ' / '.join(fmde_h(g(a)['mde80_ir_hac'], mh) for a in B.ALPHAS)
                      + f" | {('-' if r0['mde80_rel_is'] is None else f'{100 * r0['mde80_rel_is']:.2f}%')} |")
            A('')
            A("Registered run (planted in D5's units, the marginal SD of each world; kept as written; superseded by the table above for ar02 and the three "
              "bootstrap worlds, identical to it for iid, t3 and GARCH):")
        else:
            A('**Power of the full rule within the 730-day box** (2.10 (b) form: fixed-b GST, tLD, futility from look 13, calendar floor of day 196 and one '
              'top-decile RV day, kill as a competing stop), 10,000 runs per world:')
        A('')
        A('| reading | world | alpha 0.05: promoted by day 365 / 730 | futility stop | e-kill (bet) | promoted, WR kill | alpha 0.025 | alpha 0.0125 | MDE80 (IR' + (", D5 units" if fx2 else '') + '), alpha 0.05 / 0.025 / 0.0125 | MDE80 as IS reduction vs R53 (alpha 0.05' + ('; D5 units read as in-sample units' if fx2 else '') + ') |')
        A('|---|---|---|---|---|---|---|---|---|---|')
        for rd in ('registered', 'pooled'):
            for w, row in pl['readings'][rd]['per_world'].items():
                r0 = row[str(a0)] if str(a0) in row else row[a0]
                g = lambda a: (row[str(a)] if str(a) in row else row[a])
                A(f"| {rd} | {w} | {f3(r0['power']['promote365'])} / {f3(r0['power']['promote730'])} | {f3(r0['power']['futility_stop'])} | {f3(r0['power']['e_kill'])} | "
                  f"{f3(r0['power_wr_kill'])} | {f3(g(B.ALPHAS[1])['power']['promote730'])} | {f3(g(B.ALPHAS[2])['power']['promote730'])} | "
                  + ' / '.join(fmde(g(a)['mde80_ir']) for a in B.ALPHAS) + f" | {('-' if r0['mde80_rel_is'] is None else f'{100 * r0['mde80_rel_is']:.2f}%')} |")
        A('')
        kz = {w: row['kill_at_zero'] for w, row in pl['readings']['registered']['per_world'].items()}
        rsrc = fx2['readings'] if fx2 else pl['readings']
        rg_, po_ = rsrc['registered'], rsrc['pooled']
        lab = fx2['label'] if fx2 else pl['label']
        if lab == 'forward-descriptive':
            why = ('The power at half the in-sample effect is below 0.80 at alpha 0.05, the most favourable share (the source\'s share is 0.05 / m_sources, fixed in '
                   'the umbrella spec), in ' + ('every' if (rg_['label_robust_all_worlds'] and po_['label_robust_all_worlds']) else 'at least one') + ' D5 world'
                   + (' (in-sample scale, fix round 2: at most ' + f"{f3(rg_['max_power_alpha05'])} registered and {f3(po_['max_power_alpha05'])} pooled)" if fx2 else '')
                   + ', so its 80%-power horizon exceeds the 730-day box: it is scored and reported on every evaluation date, but the vault alone cannot raise it '
                   'above weight 0; its record goes to the owner with that label.')
        else:
            why = 'The power at half the in-sample effect reaches 0.80 at alpha 0.05 in every D5 world under the reading(s) shown; see the table for smaller shares.'
        A(f"**Label: {lab}.** " + why + ' MDE80 is in IR units of the daily score difference'
          + (' (on the in-sample, long-run scale in the fix round 2 table; in D5\'s units in the registered-run table)' if fx2 else '')
          + ' and, in the last column, as the relative interval-score reduction against R53 (the PID band\'s interval score that much lower than R53\'s) that '
          'the same in-sample SE implies.')
        A('')
        A('**False harm stop at a zero difference:** not applicable (2.10\'s return harm bound is for risk families; a weight-0 source moves no money). For '
          'reference, the e-process false-kill probability within 730 days at a zero score difference (if a kill were applied to the source): '
          + '; '.join(f"{w} bet {f3(v['bet'])}, WR {f3(v['wr'])}" for w, v in kz.items()) + '.')
        A('')
        A("**What the label does not cover.** B7.5's claim is miss clustering (P(miss after miss) <= 22%, LR_ind p > 0.05, coverage in [78%, 82%]); the interval "
          "score was only its non-inferiority guard (not worse than R53 by more than 1%). PREREG names no forward promotion test for miss clustering, so the vault "
          "cannot test the claim itself as written. If the owner wants the band source to be promotable on its own claim, an amendment must fix that endpoint "
          "before the record is hashed (and D5b would plan it then).")
        A('')
    # ------------------------------------------------------------------ reference curves
    A('## Reference: power curves and MDE80 of the 2.10 rules in D5\'s worlds (selects nothing)')
    A('')
    A('Power within 730 days at alpha 0.05 on the IR grid (constant plant in the synthetic worlds; D5\'s proportional plant in the bootstrap worlds). '
      + ("The IR here is in D5's units (each world's marginal SD), as registered; on the in-sample (long-run) scale the grid maps as in the scale table of "
         "the B7.5-4h section (fix round 2), so a family or source planted at half its in-sample IR needs an in-sample IR of at least twice the "
         "in-sample-scale MDE80 of the B7.5-4h section's plan table (equal to the MDE80 below in iid, t3 and GARCH) to avoid the forward-descriptive label." if fx2 else
         'A family or source planted at half its in-sample IR needs an in-sample IR of at least twice the MDE80 to avoid the forward-descriptive label.'))
    A('')
    sel = [0., 0.5, 1., 1.5, 2., 2.5, 3., 3.5, 4.]
    ix = [grid.index(v) for v in sel]
    A('**Return rule (2.10 (b) form).**')
    A('')
    A('| world | ' + ' | '.join(f'IR {v:g}' for v in sel) + ' | MDE80 (bet kill) | MDE80 (WR kill) | MDE80 alpha 0.025 / 0.0125 |')
    A('|---|' + '---|' * (len(sel) + 3))
    for w, row in rc['ret'].items():
        r0 = row[str(a0)] if str(a0) in row else row[a0]
        g = lambda a: (row[str(a)] if str(a) in row else row[a])
        A(f'| {w} | ' + ' | '.join(f3(r0['power'][i]) for i in ix) + f" | {fmde(r0['mde80_power'])} | {fmde(r0['mde80_power_wr'])} | "
          f"{fmde(g(B.ALPHAS[1])['mde80_power'])} / {fmde(g(B.ALPHAS[2])['mde80_power'])} |")
    A('')
    A('**Risk rule (2.10 (a): (i) and (ii) jointly, futility, floor, return harm bound, e-process kill), lib.synthetic() joint worlds.**'
      + (" IR on d in D5's units (the SD of d); a risk family's in-sample IR on d_t would need the same long-run-scale conversion before a plan "
         '(D-D5b-10; moot here, no risk family exists).' if fx2 else ''))
    A('')
    A('| world | return difference | ' + ' | '.join(f'IR {v:g}' for v in sel) + ' | harm stop at IR 0 / 2 | MDE80 (IR on d) |')
    A('|---|---|' + '---|' * (len(sel) + 2))
    for w, row in rc['risk'].items():
        for dx in B.DXS:
            k = f'{a0}|{dx}'; r0 = row[k]
            A(f"| {w} | {'0' if dx == 0 else '-1 pt/yr'} | " + ' | '.join(f3(r0['power'][i]) for i in ix)
              + f" | {f3(r0['harm_stop'][grid.index(0.)])} / {f3(r0['harm_stop'][grid.index(2.)])} | {fmde(r0['mde80'])} |")
    cmax = max(max(row['c_d']) for row in rc['risk'].values())
    A('')
    pmax = max(max(row[f'{a0}|{dx}']['power']) for row in rc['risk'].values() for dx in B.DXS)
    reached = [row[f'{a0}|{dx}']['mde80'] for row in rc['risk'].values() for dx in B.DXS if row[f'{a0}|{dx}']['mde80'] is not None]
    A(f"Plant strength on d in the joint worlds: c = mu / mean|d| at most {cmax:.2f} on the grid ({'below 1: no saturation' if cmax < 1 else 'saturated where c >= 1'}). "
      f"Largest power of the risk rule on the grid (alpha 0.05): {f3(pmax)}; " + (f"80% is reached at IR {min(reached):.2f}-{max(reached):.2f} on d where it is reached. "
      if reached else "80% is not reached anywhere on the grid (IR up to 4), so in D5's worlds a risk family would need an in-sample d_t effect above IR 8 to avoid "
      "the forward-descriptive label. ") + "This is moot here (no risk family exists); D5 A3 describes the return harm bound's share of stops.")
    A('')
    # ------------------------------------------------------------------ spec fields
    A('## Vault spec fields written by D5b (for the V0.11 vault code; this research edits nothing in app/)')
    A('')
    A("- **Umbrella `vault_2026`**: shadow families from this PREREG: none (D5b planned 0). Weight-0 sources that could be raised above weight 0 from this PREREG: "
      + ', '.join(log['sources_planned']) + '; alpha per source 0.05 / m_sources (Bonferroni, Maurer-Bretz recycling), m_sources fixed by the umbrella spec.')
    for s in src:
        pl = plans.get(s['arm'])
        if pl is None: continue
        rsrc = fx2['readings'] if fx2 else pl['readings']
        rg = rsrc['registered']; po = rsrc['pooled']
        mkey = 'mde80_ir_hac' if fx2 else 'mde80_ir'
        mdes_all = {w: (row[str(a0)] if str(a0) in row else row[a0])[mkey] for w, row in rg['per_world'].items()}
        mdes = [m for m in mdes_all.values() if m is not None]
        nr = [w for w, m in mdes_all.items() if m is None]
        A(f"- **`vault_2026_{s['arm'].replace('.', '_')}`** (start: the UTC day after its record is hashed; first_eval: the first grid date after that): endpoint the "
          "interval score of the 4-hour 80% PID band vs R53, scored at all four 4-hour phases (B7); benchmark R53 (the bot's band); alpha share 0.05 / m_sources; "
          f"power statement: power of the 2.10 (b)-form rule within 730 days at half the in-sample effect {f3(min(rg['power_alpha05'].values()))}-{f3(rg['max_power_alpha05'])} "
          f"(registered phase) / {f3(min(po['power_alpha05'].values()))}-{f3(po['max_power_alpha05'])} (pooled) at alpha 0.05 across D5's worlds"
          + (" (plant on the in-sample scale of each world, fix round 2)" if fx2 else '') + "; MDE80 IR "
          + (f"{min(mdes):.2f}-{max(mdes):.2f}" if mdes else '> 4') + (' on the in-sample scale' if fx2 else '')
          + (f" (not reached on the grid in {', '.join(nr)})" if nr else '')
          + f" at alpha 0.05; false harm stop: not applicable; label: **{fx2['label'] if fx2 else pl['label']}**; endpoint and rule "
          "are interpretation D-D5b-2, pending owner or architect confirmation. Precondition: the D5 review flags (D-D5b-5) and D-D5b-2 are settled by the "
          "owner or architect before this record, or any other vault record, is hashed.")
    A('')
    # ------------------------------------------------------------------ deviations
    A('## Deviations and interpretations (2.14)')
    A('')
    for d in deviations(log): A(f'- {d}')
    A('')
    # ------------------------------------------------------------------ trials
    A('## Trial records (2.9)')
    A('')
    rows = [json.loads(l) for l in open(B.TRIALS_P) if l.strip()]
    keys = set(log['keys'].values()) | ({fx2['key']} if fx2 else set())
    A('| kind | family | name | status | n | key (first 16) | note |')
    A('|---|---|---|---|---|---|---|')
    for r in rows:
        if (r.get('key') or '').split('|rerun')[0] in keys:
            A(f"| {r['kind']} | {r['family']} | {r['name']} | {r['status']} | {r.get('n', '')} | {r['key'][:16]} | {(r.get('note') or '')[:240]} |")
    A('')
    A(f"Counted in family `deterministic`: {len(keys)} trial(s): one per record D5b planned (section 19, 2.9: one per family it plans; here "
      f"{len(log['families_planned'])} families and {len(log['sources_planned'])} weight-0 source record(s), D-D5b-2)"
      + (", and fix round 2's counted rerun of that record (kind variant, 2.14: a bug fix that changes results reruns the entry and the rerun is counted)"
         if fx2 else '') + '. No vault_open (no S3 outcome read). The D5 reproduction check is an input check of D5\'s registered numbers and is not a trial.')
    A('')
    A("A D5b record is a plan, not a test: it has no pass criterion, so its last register line is 'ran' and it has no passed or failed line (2.9's "
      "'ran, then passed or failed' has no outcome to record here; D-D5b-9). Its label is carried in that line's note and in D5b.json."
      + (' Fix round 1 added no register line: it reran no simulation and changed no simulated number (2.14); its census, quote and effect checks are input '
         'checks, like the D5 reproduction.' if fx else '')
      + (" Fix round 2's rerun ends at 'ran' for the same reason; its label and powers are in its note and in D5b.json (fix_round_2)." if fx2 else ''))
    A('')
    A('## Files')
    A('')
    A('- research_V0.11/b_D5b.py (the run; fix round 1 via `python3 b_D5b.py fix1`' + ('; fix round 2 via `python3 b_D5b.py fix2`, developed with '
      '`python3 b_D5b.py fix2dev`' if fx2 else '') + '), research_V0.11/b_D5b_report.py (this file); imports b_D5.py and b_D5_report.py (D5\'s, unchanged) '
      'and lib*.py (batch L\'s, unchanged)')
    A('- out/D5b/D5b.json (every number above: census, inputs check, reproduction, reference curves, plans, keys; fix_round_1 holds the fix round\'s census, '
      'family classification, quotes, effect re-derivation and combination sensitivity, and its code hashes'
      + ('; fix_round_2 holds the corrected quotes and their scope, each world\'s long-run scale and its empirical check, the matched plant levels, the '
         'rerun\'s plan readings, the in-sample-scale MDE80, the combination sensitivity at the matched scale, its key and its code hashes' if fx2 else '')
      + '), out/D5b/RESULTS_D5b.md, out/D5b/run_log.txt')
    if fx:
        A('')
        verification_log(A, log)
    open(os.path.join(outd or B.OUTD, 'RESULTS_D5b.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')

def deviations(log):
    pls = [p for p in log['plans'].values() if 'readings' in p]
    D_ = [
    "D-D5b-1 (scope; no departure). D5b plans the shadow families created by a pass (section 1 run order: 'each family created by a pass'; section 19; 2.9: "
    "'one per family it plans'). The census finds none, so no family is planned and no family trial is counted. d5b_plan() (risk and return families, as "
    "section 19 specifies) is implemented and was exercised on a synthetic family in development only; its machinery is the same simulator whose D5 rows are "
    "reproduced exactly in the run.",
    "D-D5b-2 (interpretation, for owner or architect confirmation before the record is hashed). 2.10's first bullet gives each weight-0 source that could be raised "
    "above weight 0 a vault record whose spec carries a 'power statement and label (D5b)', but section 19 defines D5b's inputs and outputs only for risk and "
    "return families. B7.5-4h is such a source (B7.5's pass consequence: its use in live bands is an owner proposal; B7 narrowed it to a weight-0 band source "
    "scored in the vault at all four phases, with no owner proposal resting on it). D5b plans it with the score 2.10 names for bands (the interval score against "
    "the benchmark, R53) and the 2.10 (b) return-family rule (the GST on a mean difference, with futility, calendar floor and the e-process kill as a competing "
    "stop), at alpha 0.05 (the most favourable share; 0.025 and 0.0125 beside). It is counted as one D5b trial (family deterministic). The forward-descriptive "
    "label does not depend on this choice of alpha or world. It does depend on the endpoint: B7.5's claim is miss clustering, for which PREREG names no forward "
    "promotion test; the label says only that the vault cannot promote the source on its 2.10 score.",
    "D-D5b-3 (data). B7 did not save the per-origin interval scores, and recomputing B7.5's bands would rerun a B7 arm and read S3. The in-sample effect is "
    "therefore recovered from B7's registered summary numbers (mean IS of PID and R53 per window, and the one-sided 95% fixed-b upper bound of their difference, "
    "inverted exactly through kv_cv(0.1, 0.95)); S1 and S2 are combined as independent windows. The IR is approximate (a fixed-b SE with b = 0.1 is itself "
    "noisy). " + (robust_sentence_fx2(log) if log.get('fix_round_2') else robust_sentence(pls) + alt_sentence(log)),
    "D-D5b-4 (worlds). The source plan uses D5's seven single-series worlds as D5's return-rule operating characteristics do, including the published-series "
    "bootstraps with D5's registered sign-preserving construction and proportional plant, whose construction dependence is under review (D5 F1); "
    + world_sentence([log['fix_round_2']] if log.get('fix_round_2') else pls)
    + " The risk-rule reference curves use only D5's lib.synthetic() joint worlds (the published-pair joint worlds are uninformative above IR 1, D5 A1/A2).",
    "D-D5b-5 (D5 review flags). D5_choices.json asks for owner or architect review 'before D5b runs': the harm e-process (bet vs WR), the worlds and null "
    "construction for a risk family's d_t (A2), and the iid-variance ban. D5b ran without that review because no family exists, so none of the flagged choices "
    "enters a family's plan; for the source the e-process enters only as a competing stop, and power and MDE80 are printed under both bet and WR. If a family is "
    "ever planned, the review must come first. No D5b number depends on the review, but it remains a precondition before any vault record (the source's "
    "vault_2026_B7_5-4h included) is hashed; the verification round (finding 3) confirmed that D5b running before it is a departure from D5's hand-off "
    "condition, disclosed here, with no effect on a number.",
    "D-D5b-6 (outside scope). Items that may enter the vault without being created by a pass of this PREREG (the unscaled short-leg shadow, B6.2's fail branch; the "
    "crash monitor's weight-0 flags, B1.3 / B2.1 fail branches; v7z and v7q from V0.06) are not planned here. If the owner gives any of them a promotable vault_2026 "
    "record, it needs its own plan before its hash.",
    "D-D5b-7 (reproduction as an input check). The run rebuilds D5's worlds with D5's code and seeds and asserts that D5's registered OC rows are reproduced "
    "(largest |difference| " + f"{log['reproduction']['max_abs_diff']:.1e}" + "); this is not a new trial.",
    ]
    fx = log.get('fix_round_1')
    if fx:
        fc = fx['family_check']
        D_.append("D-D5b-8 (census sets; bug found by the verifier, latent, fixed in fix round 1). The registered run counted only F-CRASH, F-VOL and F-DIST passes "
                  "as weight-0 sources, but 2.10 lists fill models among the weight-0 forecast sources scored in the vault, and the fill models are F-EXEC's "
                  "(B5.2's pass branch: a forward check against real fills). F-EXEC is now in the set, every B family is classified (money, forecast, or no "
                  "vault record: deterministic, descriptive, F-CORECLAIM) with a run-time assertion, and a pass in a family without a vault consequence must be "
                  "a reviewed one (only B10.1, the correlation gate of B10.2). Effect today: none. F-EXEC passes in the register: "
                  + (', '.join(fc['f_exec_passed']) or 'none') + " (asserted), so the census (0 shadow families, weight-0 sources "
                  + ', '.join(fx['census_now']['weight0_source_arms']) + ") is unchanged; no simulation was rerun (2.14: the fix changes no result). "
                  "B5's consequence quote (a table-row prefix that proved nothing) was replaced by the verdict and consequence cells of B5's arms whose pass "
                  "would create a forward item, and the B5 row is labelled as checked by the register only.")
    fx2 = log.get('fix_round_2')
    D_.append("D-D5b-9 (trial status; 2.9). 2.9 updates every arm after its run to 'ran, then passed or failed'. A D5b record is a plan: it has no pass "
              "criterion, so it has no passed or failed outcome, and its final register status is 'ran'; its label (" + ', '.join(
                  f"{k}: {p['label']}" for k, p in log['plans'].items()) + ") is carried in the 'ran' line's note and in D5b.json"
              + (f" (fix round 2's counted rerun likewise: label {fx2['label']})" if fx2 else '') + ". No outcome line was added "
              "afterwards (an invented pass or fail would misstate the record, and the register is append-only).")
    if fx2:
        D_.append(dev10(log)); D_.append(dev11(log))
    return D_

def dev10(log):
    fx2 = log['fix_round_2']; pl = log['plans']['B7.5-4h']; sc = fx2['scales']; a = '0.05'
    reg_p = pl['readings']['registered']['power_alpha05']; new_p = fx2['readings']['registered']['power_alpha05']
    chg = '; '.join(f"{w} {reg_p[w]:.3f} -> {new_p[w]:.3f}" for w in new_p if sc[w]['kind'] == 'boot' or w == 'ar02')
    m_old = {w: row[a]['mde80_ir'] for w, row in pl['readings']['registered']['per_world'].items()}
    m_new = {w: fx2['readings']['registered']['per_world'][w][a]['mde80_ir_hac'] for w in m_old}
    rel_old = pl['readings']['registered']['per_world']['ar02'][a]['mde80_rel_is']; rel_new = fx2['readings']['registered']['per_world']['ar02'][a]['mde80_rel_is']
    fm = lambda v: 'not reached' if v is None else f'{v:.2f}'
    return ("D-D5b-10 (planting scale; a bug found by the second verification round, fixed in fix round 2 with a counted rerun, 2.14). 2.10 plants half "
            "the in-sample effect. The in-sample IR is t x sqrt(365 / days) with t on a fixed-b HAC SE, i.e. on the long-run SD of the series, but the "
            "registered run planted it in D5's IR units (each world's marginal SD; the raw series' SD in the bootstrap worlds) and gave the MDE80 in the same "
            "units. The two coincide only in iid, t3 and GARCH (serially uncorrelated, constant plant). In ar02 (long-run variance 1.5, marginal 1) one D5 "
            f"unit is {sc['ar02']['ratio_at_0']:.3f} on the in-sample scale: the registered plant of {pl['readings']['registered']['ir_planted']:.3f} was "
            f"{pl['readings']['registered']['ir_planted'] * sc['ar02']['ratio_at_0']:.3f} there, so the registered ar02 power was understated and its MDE80 "
            f"overstated ({fm(m_old['ar02'])} in D5 units, {100 * rel_old:.2f}% of R53's interval score; {fm(m_new['ar02'])} and {100 * rel_new:.2f}% on the "
            "in-sample scale; the verifier estimated 2.09 and 1.01%). In the three bootstrap worlds the verifier named the mismatch but did not compute it: "
            "there the demeaned series are negatively autocorrelated, so at small plants D5's IR understates the in-sample-scale IR (the matched plant is "
            "lower and the power at the planted IR falls), while at larger plants the proportional plant adds long-run variance, so D5's IR overstates it "
            f"and the MDE80 is smaller on the in-sample scale (bs_V7: {fm(m_old['bs_V7'])} in D5 units, {fm(m_new['bs_V7'])} on the in-sample scale; bs_v7z "
            "and bs_v7q: not reached on the grid in either). Fix (b_D5b.fix2): each world's long-run scale, analytic and checked on D5's own paths; the plant level whose in-sample-scale "
            "IR is the planted IR (b_D5b.solve_L); a rerun of the record's single-series simulation at those levels (10,000 runs per world, D5's seeds; one "
            f"counted variant trial, key {fx2['key'][:16]}); iid, t3 and GARCH reproduce the registered numbers exactly. The MDE80 is the registered power "
            "curve mapped onto the long-run scale (no new simulation needed). Effect: power at the planted IR (registered reading, alpha 0.05) " + chg
            + f"; the label ({fx2['label']}, power below 0.80 in every world) is unchanged. What changes is fix round 1's stronger robustness statement: "
            "on the in-sample scale the smallest MDE80 is " + f"{fx2['summary']['smallest_mde80_hac_alpha05']['value']:.2f} "
            f"({fx2['summary']['smallest_mde80_hac_alpha05']['world']}), not 2.04 (D-D5b-3). Latent, not used: d5b_plan() (risk and return families; "
            "exercised only in development) and the risk-rule reference curves also plant in D5's units; a family plan would need the same conversion (for a "
            "risk family, on the long-run scale of d_t in the joint worlds) before it is used.")

def dev11(log):
    fx2 = log['fix_round_2']
    st = [b for b, v in fx2['quote_scope'].items() if v == 'statement']; rg = [b for b, v in fx2['quote_scope'].items() if v == 'register']
    nq = sum(len(v['quotes']) for v in fx2['quotes'].values())
    return ("D-D5b-11 (consequence quotes; second verification round, finding 2; report wording and the quote check, no number changes). Fix round 1's census "
            "section said that for every batch but B5 the quote was the batch's own statement of what it creates, and the Outcome that every B batch but B5 "
            f"says so in its RESULTS file. That holds only for {_and(st)}. Fix round 2 marks {_and(rg)} as resting on the register (b_D5b.QUOTE_SCOPE) and "
            "quotes their verdict and consequence lines instead (b_D5b.CONSEQUENCE_QUOTES, QUOTE_NOTE; " + f"{nq} quotes, all found verbatim, asserted). The "
            "census rests on the register and is unchanged (" + f"{fx2['census_now']['n_arms']} B arms; shadow-family passes "
            f"{', '.join(fx2['census_now']['shadow_family_arms']) or 'none'}; weight-0 source passes {', '.join(fx2['census_now']['weight0_source_arms'])}).")

def robust_sentence_fx2(log):
    fx2 = log['fix_round_2']; sm = fx2['summary']; am = fx2['effect_alternatives_matched']; fx = log['fix_round_1']
    rg, po = fx2['readings']['registered'], fx2['readings']['pooled']
    k0, ki, k2 = 'origin-weighted (registered)', 'inverse-variance', 'S2 only'
    g = lambda rd, k: am[rd][k]['ir']
    best = max(((p, rd, k, w) for rd, row in am.items() for k, v in row.items() for w, p in v['full']['power'].items() if p is not None))
    allbelow = all(v['full']['below_bar_all_worlds'] for row in am.values() for v in row.values())
    full_reg = max(log['plans']['B7.5-4h']['effect'][rd]['S1+S2']['ir'] for rd in ('registered', 'pooled'))
    mn = sm['smallest_mde80_hac_alpha05']
    return (f"The combination of S1 and S2 is a choice (first verification round, finding 4): weighting by origins (the registered choice) gives IR "
            f"{g('registered', k0):.3f} (registered) and {g('pooled', k0):.3f} (pooled); inverse-variance weights give {g('registered', ki):.3f} and "
            f"{g('pooled', ki):.3f}; S2 alone gives {g('registered', k2):.3f} and {g('pooled', k2):.3f}. Neither the approximation nor the combination moves "
            f"the label (fix round 2, on the in-sample scale, simulated): at half the registered combination the power at alpha 0.05 is at most "
            f"{rg['max_power_alpha05']:.3f} (registered) and {po['max_power_alpha05']:.3f} (pooled) in any world, and at half of any combination at most "
            f"{sm['largest_power_half']:.3f}. The registered run's and fix round 1's stronger statement, that even the full (unhalved) in-sample IR is below "
            f"every world's MDE80 (smallest 2.04 in D5's units), does not carry over with the same margin: on the in-sample scale the smallest MDE80 is "
            f"{mn['value']:.2f} ({mn['world']}). The registered combination's full IR ({full_reg:.2f}) is well below it; the largest unhalved IR of any "
            f"combination ({sm['largest_unhalved']['ir']:.3f}, {sm['largest_unhalved']['combination']}, {sm['largest_unhalved']['reading']}) is "
            + ('just below it' if sm['largest_unhalved']['ir'] < mn['value'] else 'at or above it') + f", and planted unhalved its power is "
            f"{best[0]:.3f} in {best[3]} ({best[2]}, {best[1]}), " + ('below 0.80 in every world where it can be planted' + mc_note(best[0]) + '. ' if allbelow else 'at or above 0.80 there. ')
            + "2.10 plants half, so the label stands; the planted IR is not re-chosen (no tuning on outcomes): the label is "
            + ', '.join(sm['labels_under_alternatives']) + " under every combination.")

def alt_sentence(log):
    fx = log.get('fix_round_1')
    if not fx: return ''
    alt = fx['effect_alternatives']; g = lambda rd, k, f: alt[rd][k][f]
    k0, ki, k2 = 'origin-weighted (registered)', 'inverse-variance', 'S2 only'
    return (f" The combination of S1 and S2 is a choice (verification round, finding 4): weighting by origins (the registered choice) gives IR "
            f"{g('registered', k0, 'ir'):.3f} (registered) and {g('pooled', k0, 'ir'):.3f} (pooled); inverse-variance weights give "
            f"{g('registered', ki, 'ir'):.3f} and {g('pooled', ki, 'ir'):.3f} (t {g('registered', ki, 't'):.3f} / {g('pooled', ki, 't'):.3f}); S2 alone gives "
            f"{g('registered', k2, 'ir'):.3f} and {g('pooled', k2, 'ir'):.3f}. None changes the label: even the largest, unhalved "
            f"({alt_max(fx)[0]:.2f}, {alt_max(fx)[1]}), is below the smallest MDE80 of {fx['smallest_mde80_alpha05']:.2f} at alpha 0.05, and at half of each "
            + ("the power bound read from the reference curves stays below 0.80 in every world (largest bound "
               f"{max(v['max_power_upper_bound'] for row in alt.values() for v in row.values()):.3f}; table in the B7.5-4h section). "
               if max(v['max_power_upper_bound'] for row in alt.values() for v in row.values()) < 0.8 else
               "the power bound read from the reference curves is below 0.80 in at least one world (table in the B7.5-4h section). ")
            + "The planted IR is not re-chosen "
            "(no tuning on outcomes): the label is " + ', '.join(fx['labels_under_alternatives']) + " under every combination.")

def robust_sentence(pls):
    out = []
    for p in pls:
        full = max(p['effect'][rd]['S1+S2']['ir'] for rd in p['effect'])
        mdes = [row[k]['mde80_ir'] for rd in p['readings'] for row in p['readings'][rd]['per_world'].values() for k in row if k in (0.05, '0.05')]
        mn = min([m for m in mdes if m is not None], default=None)
        if mn is not None and full < mn:
            out.append(f'The approximation cannot move the label: even the larger reading\'s full in-sample IR ({full:.2f}, unhalved) is below every world\'s MDE80 at alpha 0.05 (smallest {mn:.2f}).')
        else:
            out.append(f'The larger reading\'s full in-sample IR is {full:.2f} against a smallest MDE80 of ' + ('-' if mn is None else f'{mn:.2f}') + ' at alpha 0.05, so the label is sensitive to this approximation.')
    return ' '.join(out)

def world_sentence(pls):
    """pls: the plans (registered) or [fix_round_2] (its 'readings' are the matched-scale plan)"""
    if all(p['readings'][rd]['label_robust_all_worlds'] for p in pls for rd in p['readings']):
        return 'power is below 0.80 in every world under both readings, so the label does not rest on that construction.'
    return 'the label is not the same in every world (see the table), so it depends on the world.'

def verification_log(A, log):
    fx = log['fix_round_1']; alt = fx['effect_alternatives']; fc = fx['family_check']
    pl = log['plans']['B7.5-4h']; rg = pl['effect']['registered']['S1+S2']
    A('## Verification log')
    A('')
    fx2 = log.get('fix_round_2')
    A(('**Round 1.** ' if fx2 else '') + 'Adversarial verification of batch D5b (' + ('first round' if fx2 else 'one round')
      + '; six findings, all minor, no serious finding). Each finding and its outcome:')
    A('')
    A('| # | severity | finding | outcome |')
    A('|---|---|---|---|')
    A('| 1 | minor | The census counted only F-CRASH, F-VOL and F-DIST passes as weight-0 sources and left out F-EXEC, though 2.10 lists fill models among the '
      'weight-0 forecast sources scored in the vault (latent; no effect today). | **Fixed** (D-D5b-8). F-EXEC added to b_D5b.FORECAST; every B family is now '
      'classified (money, forecast, or no vault record) with a run-time assertion, and a pass in a family without a vault consequence must be a reviewed one '
      f"(B10.1 only). Census rerun in fix round 1: F-EXEC passes {len(fc['f_exec_passed'])} (asserted), shadow-family passes "
      f"{len(fx['census_now']['shadow_family_arms'])}, weight-0 sources {', '.join(fx['census_now']['weight0_source_arms'])}: equal to the registered run. "
      'No simulated number depends on the census, so no simulation was rerun and no trial added (2.14). |')
    A("| 2 | minor | B5's quoted 'consequence line' was a table-row prefix, not a statement of what B5 creates, so 'found verbatim' proved nothing for B5. | "
      "**Fixed.** B5's RESULTS file has no batch-level statement of what enters the vault, so the B5 row is now labelled 'checked by the register only', and "
      'its quotes are the verdict and consequence cells of the B5 arms whose pass would create a forward item (B5.1-policy: fail, maker-first stays; B5.2: '
      'fail, the quote-crossing rule stays; B5.6-guard: not testable before S3; B5.6-basis_window: fail), all found verbatim in the fix round. The register '
      'carries the B5 census: no F-EXEC arm has a final status of passed (finding 1). |')
    A("| 3 | minor | D5b ran before the owner or architect review that D5_choices.json requests 'before D5b runs' (harm e-process bet vs WR, the A2 worlds, the "
      'iid ban); disclosed as D-D5b-5; no D5b number depends on it. | **No change to the numbers** (as the verifier advised). D-D5b-5 and the vault spec field '
      'now state that the review (with D-D5b-2) is a precondition before any vault record, vault_2026_B7_5-4h included, is hashed. |')
    k0, ki, k2 = 'origin-weighted (registered)', 'inverse-variance', 'S2 only'
    A('| 4 | minor | The in-sample IR depends on how S1 and S2 are combined, and this was not said (origin weights 1.017 / 0.850; inverse-variance 1.169 / 1.270; '
      'S2 alone 1.393 / 1.646; registered / pooled). | **Fixed** (D-D5b-3 and a combination table in the B7.5-4h section). Re-derived in fix round 1 from '
      f"B7.json's S1 and S2 entries (largest relative difference from the registered run's effect {fx['effect_rel_diff_vs_registered']:.0e}): origin weights "
      f"IR {alt['registered'][k0]['ir']:.3f} / {alt['pooled'][k0]['ir']:.3f}, inverse-variance {alt['registered'][ki]['ir']:.3f} / {alt['pooled'][ki]['ir']:.3f} "
      f"(t {alt['registered'][ki]['t']:.3f} / {alt['pooled'][ki]['t']:.3f}), S2 alone {alt['registered'][k2]['ir']:.3f} / {alt['pooled'][k2]['ir']:.3f}: the "
      "verifier's numbers. The largest unhalved IR (" + f"{alt_max(fx)[0]:.2f}" + f") is below the smallest MDE80 ({fx['smallest_mde80_alpha05']:.2f}); the "
      f"label is {', '.join(fx['labels_under_alternatives'])} under every combination. The planted IR is not re-chosen."
      + (f" (Round 2 put the MDE80 on the in-sample scale: the smallest is then {fx2['summary']['smallest_mde80_hac_alpha05']['value']:.2f}, "
         f"{fx2['summary']['smallest_mde80_hac_alpha05']['world']}; see round 2, finding 1, and D-D5b-3.)" if fx2 else '') + ' |')
    A("| 5 | minor | The D5b trial record ends at 'ran'; 2.9 asks for 'ran, then passed or failed'; the label is carried only in the note. | **Accepted, "
      "stated** (D-D5b-9 and the Trial records section): a D5b plan record has no pass criterion and so no passed or failed outcome; its last status stays "
      "'ran' and no outcome line was added (an invented pass or fail would misstate it; the register is append-only). |")
    A("| 6 | minor | The wording 'IS gain vs R53 ... -0.49%' gave a negative number the name 'gain'. | **Fixed** (report wording): the Outcome now says "
      f"'interval score {lowhigh(rg['rel'])} than R53\'s' (pooled {lowhigh(pl['effect']['pooled']['S1+S2']['rel'])}); the effect table's column reads 'IS rel. to "
      "R53 (negative = PID lower, i.e. better)' and the MDE column 'MDE80 as IS reduction vs R53'. |")
    if fx2: verification_log_round2(A, log)

def verification_log_round2(A, log):
    fx2 = log['fix_round_2']; pl = log['plans']['B7.5-4h']; sm = fx2['summary']; sc = fx2['scales']; a = '0.05'
    reg = pl['readings']['registered']; new = fx2['readings']['registered']; po_new = fx2['readings']['pooled']
    fm = lambda v: 'not reached' if v is None else f'{v:.2f}'
    ar_old = reg['per_world']['ar02'][a]; ar_new = new['per_world']['ar02'][a]
    rg = [b for b, v in fx2['quote_scope'].items() if v == 'register']; st = [b for b, v in fx2['quote_scope'].items() if v == 'statement']
    A('')
    A('**Round 2.** Second adversarial verification of batch D5b (two findings, both minor, no serious finding). Each finding and its outcome:')
    A('')
    A('| # | severity | finding | outcome |')
    A('|---|---|---|---|')
    A("| 1 | minor | In the autocorrelated worlds (ar02 and the published-series bootstraps) the in-sample IR (fixed-b HAC, long-run SE) and the planted IR or "
      "MDE80 (each world's marginal SD) are on different scales; in ar02 the planted 0.509 is about 0.415 on the in-sample scale, so ar02's power at the "
      "planted effect is understated (0.113, about 0.14 matched) and its MDE80 overstated (2.56 and 1.24%, about 2.09 and 1.01%). The label does not change. "
      "Fix: report the ar02 and bootstrap-world MDE80 and planted IR on the long-run scale, or state the mismatch; no rerun needed for the label. | "
      "**Fixed, with a counted rerun** (D-D5b-10; fix round 2). Each world's long-run scale was computed (analytic; checked on D5's own paths, largest "
      f"|empirical / analytic - 1| {fx2['scale_check_worst']:.3f}); the plant of every world was set to the planted IR on the in-sample scale and the record's "
      f"single-series simulation rerun (one counted variant trial, key {fx2['key'][:16]}, 2.14: the fix changes reported results); iid, t3 and GARCH "
      f"reproduce the registered numbers exactly. ar02, registered reading, alpha 0.05: power {ar_old['power']['promote730']:.3f} -> "
      f"{ar_new['power']['promote730']:.3f} (plant level {new['per_world']['ar02']['L_d5_units']:.3f} in D5 units), MDE80 {fm(ar_old['mde80_ir'])} -> "
      f"{fm(ar_new['mde80_ir_hac'])}, as an interval-score reduction {100 * ar_old['mde80_rel_is']:.2f}% -> {100 * ar_new['mde80_rel_is']:.2f}% (the verifier "
      "estimated about 0.14, 2.09 and 1.01%). The bootstrap worlds, which the verifier named but did not compute: their demeaned series are negatively "
      "autocorrelated, so at small plants the in-sample scale reads higher than D5's units and the power at the planted IR falls (registered reading: "
      + '; '.join(f"{w} {reg['power_alpha05'][w]:.3f} -> {new['power_alpha05'][w]:.3f}" for w in new['power_alpha05'] if sc[w]['kind'] == 'boot')
      + "); at larger plants the proportional plant adds long-run variance, so the MDE80 falls further than in ar02 (bs_V7 "
      f"{fm(reg['per_world']['bs_V7'][a]['mde80_ir'])} in D5 units, {fm(new['per_world']['bs_V7'][a]['mde80_ir_hac'])} on the in-sample scale), and the smallest MDE80 over the worlds is "
      f"{sm['smallest_mde80_hac_alpha05']['value']:.2f} ({sm['smallest_mde80_hac_alpha05']['world']}), not t3's 2.04 as the verifier and fix round 1 had it. "
      f"The label is unchanged: {fx2['label']}, power at the planted IR at most {new['max_power_alpha05']:.3f} (registered) and "
      f"{po_new['max_power_alpha05']:.3f} (pooled) in any world, and at most {sm['largest_power_half']:.3f} at half of any S1 + S2 combination. Fix round 1's "
      "statement that even the largest unhalved IR is below every MDE80 " + ('now holds only narrowly' if sm['largest_unhalved']['ir'] < sm['smallest_mde80_hac_alpha05']['value']
      else 'no longer holds') + " on the in-sample scale (largest unhalved "
      f"{sm['largest_unhalved']['ir']:.3f} vs smallest MDE80 {sm['smallest_mde80_hac_alpha05']['value']:.2f}; largest unhalved power "
      f"{sm['largest_power_unhalved']['power']:.3f} in {unhalved_best(fx2)[3]}{mc_note(sm['largest_power_unhalved']['power'])}) and is reworded (D-D5b-3, Outcome). The registered run's numbers stay in D5b.json and in the tables "
      "marked 'registered run'. |")
    A("| 2 | minor | The consequence-quote cross-check claims more than it shows for B1, B4 and B10 (B1's quotes were 2 of its 9 verdicts; B4's quote says nothing "
      "about shadow families or weight-0 sources; B10's is a sentence about power-table labels): the RESULTS sentences 'For every batch but B5 the quote is the "
      "batch's own statement of what it creates' and 'Every B batch but B5 says the same in its own RESULTS file' overstate. The census itself rests on the "
      "register and is correct (165 B arms; 46 money-family arms: 29 failed, 15 ran, 2 archived; passes only B7.5-4h and B10.1). | **Fixed** (D-D5b-11). "
      f"Applying the same test to every batch, only {_and(st)} state at batch level what they create; {_and(rg)} are now marked 'register' "
      "(b_D5b.QUOTE_SCOPE), and their quotes are their verdict and consequence lines (B1: all 9 arm verdicts; B2: each entry's verdict; B4: each entry's "
      "consequence bullet and B4.4's verdict cells; B6: both F-SHORT verdicts; B7: each entry's summary line; B10: the B10.1-B10.3 verdict rows), all found "
      "verbatim (asserted in fix round 2). The two sentences now say which batches have a batch-level statement and that the other seven rest on the "
      f"register. The census rerun in fix round 2 is unchanged ({fx2['census_now']['n_arms']} B arms; shadow-family passes "
      f"{len(fx2['census_now']['shadow_family_arms'])}; weight-0 source passes {', '.join(fx2['census_now']['weight0_source_arms'])}). |")

