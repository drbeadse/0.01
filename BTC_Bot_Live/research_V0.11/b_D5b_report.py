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
      + ("Every B batch but B5 says the same in its own RESULTS file; B5's file has no batch-level statement, so its census rests on the register "
         '(census below).' if fx else 'Every B batch says the same in its own RESULTS file (census below).'))
    passed_nondet = sorted({c['arm'] for c in cen['arms'] if c['passed'] and c['family'] != 'deterministic'})
    others = ('the only passed arm of B1-B10 outside family deterministic' if len(passed_nondet) == 1
              else 'passed arms of B1-B10 outside family deterministic: ' + ', '.join(passed_nondet))
    for s in src:
        pl = plans.get(s['arm'])
        if pl is None: continue
        rg = pl['readings']['registered']; po = pl['readings']['pooled']
        A(f"- **One weight-0 source record planned: {s['arm']}** ({others}; B7: a weight-0 band source, no owner proposal, scored in the "
          f"forward vault at all four 4-hour phases). 2.10 gives each weight-0 source that could be raised above weight 0 a vault record whose spec carries "
          f"'power statement and label (D5b)'; section 19 defines D5b's computation only for risk and return families, so this plan is an interpretation "
          f"(D-D5b-2) for owner or architect confirmation before the record is hashed. Endpoint: the interval score of the 4-hour 80% band against R53 "
          f"(2.10's score for bands); rule: the 2.10 (b) form. In-sample effect (S1 + S2): annual IR {f3(pl['effect']['registered']['S1+S2']['ir'])} "
          f"(registered 00 UTC phase; interval score {lowhigh(pl['effect']['registered']['S1+S2']['rel'])} than R53's) and {f3(pl['effect']['pooled']['S1+S2']['ir'])} "
          f"(four phases pooled; interval score {lowhigh(pl['effect']['pooled']['S1+S2']['rel'])}); planted at half: IR {f3(rg['ir_planted'])} / {f3(po['ir_planted'])}. "
          + (f"Other ways of combining S1 and S2 give other in-sample IRs (up to {alt_max(fx)[0]:.2f} unhalved: {alt_max(fx)[1]}), all "
             f"below the smallest MDE80 of {fx['smallest_mde80_alpha05']:.2f}, so the label does not depend on the combination (D-D5b-3). " if fx else '') +
          f"**Power of the full rule within its 730-day box at alpha 0.05: {f3(min(rg['power_alpha05'].values()))}-{f3(rg['max_power_alpha05'])} "
          f"(registered) and {f3(min(po['power_alpha05'].values()))}-{f3(po['max_power_alpha05'])} (pooled) across D5's seven worlds. "
          f"Label: {pl['label']}** (power below 0.80 in every world: registered {rg['label_robust_all_worlds']}, pooled {po['label_robust_all_worlds']}; "
          'at any smaller alpha share the power is lower still). MDE at 80% power: see the B7.5-4h section. False harm stop at a zero return difference: '
          'not applicable (no money moves).')
    A('- **D5 review flags** (D5_choices.json, review): the harm e-process (bet, chosen under the post-hoc sign-preserving construction; WR is 2.10\'s fallback), '
      'the worlds of a risk family\'s d_t (open point A2) and the construction dependence of the published-series worlds are still open for the owner or '
      'architect. With no family to plan they change no D5b number; the source plan prints its power and MDE under both e-processes (kill as a competing stop) '
      'and in every D5 world' + (', and its label is the same in all of them.' if all(p['readings'][rd]['label_robust_all_worlds'] for p in plans.values() if 'readings' in p for rd in p['readings']) else '; its label differs between worlds (see its section).'))
    A('')
    # ------------------------------------------------------------------ census
    A('## Census of the B batches (what D5b must plan)')
    A('')
    fams = fx['forecast_families'] if fx else ['F-CRASH', 'F-VOL', 'F-DIST']
    A('Source: out/trials.jsonl, final status of every key of every B arm (archived keys are superseded by their counted reruns); a money-family pass would '
      f"create a shadow family (2.10, 2.12), a forecast-family ({', '.join(fams)}) pass a weight-0 source"
      + (' (2.10 lists crash monitor, HAR add-ons, bands and fill models; F-EXEC, the family of the fill models, was missing from the registered run\'s set '
         'and was added in fix round 1, D-D5b-8)' if fx else '') + '. Cross-check: the consequence lines quoted below were found verbatim in each '
      "batch's RESULTS file (asserted in the run" + ('; quotes as corrected in fix round 1' if fx else '') + ').'
      + (" For every batch but B5 the quote is the batch's own statement of what it creates; B5's RESULTS file has no batch-level statement of what enters "
         "the vault, so B5's census rests on the register alone and its quotes are only the verdict and consequence cells of its three arms whose pass would "
         'create a forward item.' if fx else ''))
    A('')
    qsrc = fx['quotes'] if fx else cen['quotes']
    ffs = fx['census_now']['weight0_source_arms'] if fx else [c['arm'] for c in src]
    A('| batch | money-family arms (family: final status) | forecast-family passes | consequence line (quoted, found) |')
    A('|---|---|---|---|')
    for b in B.B_BATCHES:
        mm = [c for c in money if c['batch'] == b]
        ff = [a for a in ffs if a.split('.')[0] == b]
        q = qsrc.get(b, {}).get('quotes', {})
        scope = (fx or {}).get('quote_scope', {}).get(b, 'statement')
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
          f"{f3(pl['readings']['registered']['ir_planted'])} (registered) and {f3(pl['readings']['pooled']['ir_planted'])} (pooled).")
        A('')
        alt = (fx or {}).get('effect_alternatives') or pl.get('effect_alternatives')
        if alt:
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
        A('**Power of the full rule within the 730-day box** (2.10 (b) form: fixed-b GST, tLD, futility from look 13, calendar floor of day 196 and one '
          'top-decile RV day, kill as a competing stop), 10,000 runs per world:')
        A('')
        A('| reading | world | alpha 0.05: promoted by day 365 / 730 | futility stop | e-kill (bet) | promoted, WR kill | alpha 0.025 | alpha 0.0125 | MDE80 (IR), alpha 0.05 / 0.025 / 0.0125 | MDE80 as IS reduction vs R53 (alpha 0.05) |')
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
        rg_, po_ = pl['readings']['registered'], pl['readings']['pooled']
        if pl['label'] == 'forward-descriptive':
            why = ('The power at half the in-sample effect is below 0.80 at alpha 0.05, the most favourable share (the source\'s share is 0.05 / m_sources, fixed in '
                   'the umbrella spec), in ' + ('every' if (rg_['label_robust_all_worlds'] and po_['label_robust_all_worlds']) else 'at least one') + ' D5 world, so '
                   'its 80%-power horizon exceeds the 730-day box: it is scored and reported on every evaluation date, but the vault alone cannot raise it above '
                   'weight 0; its record goes to the owner with that label.')
        else:
            why = 'The power at half the in-sample effect reaches 0.80 at alpha 0.05 in every D5 world under the reading(s) shown; see the table for smaller shares.'
        A(f"**Label: {pl['label']}.** " + why + ' MDE80 is in IR units of the daily score difference and, in the last column, as the relative interval-score reduction '
          'against R53 (the PID band\'s interval score that much lower than R53\'s) that the same in-sample SE implies.')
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
      'A family or source planted at half its in-sample IR needs an in-sample IR of at least twice the MDE80 to avoid the forward-descriptive label.')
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
    A('**Risk rule (2.10 (a): (i) and (ii) jointly, futility, floor, return harm bound, e-process kill), lib.synthetic() joint worlds.**')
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
        rg = pl['readings']['registered']; po = pl['readings']['pooled']
        mdes = [row[str(a0)]['mde80_ir'] if str(a0) in row else row[a0]['mde80_ir'] for row in rg['per_world'].values()]
        mdes = [m for m in mdes if m is not None]
        A(f"- **`vault_2026_{s['arm'].replace('.', '_')}`** (start: the UTC day after its record is hashed; first_eval: the first grid date after that): endpoint the "
          "interval score of the 4-hour 80% PID band vs R53, scored at all four 4-hour phases (B7); benchmark R53 (the bot's band); alpha share 0.05 / m_sources; "
          f"power statement: power of the 2.10 (b)-form rule within 730 days at half the in-sample effect {f3(min(rg['power_alpha05'].values()))}-{f3(rg['max_power_alpha05'])} "
          f"(registered phase) / {f3(min(po['power_alpha05'].values()))}-{f3(po['max_power_alpha05'])} (pooled) at alpha 0.05 across D5's worlds; MDE80 IR "
          + (f"{min(mdes):.2f}-{max(mdes):.2f}" if mdes else '> 4') + f" at alpha 0.05; false harm stop: not applicable; label: **{pl['label']}**; endpoint and rule "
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
    keys = set(log['keys'].values())
    A('| kind | family | name | status | n | key (first 16) | note |')
    A('|---|---|---|---|---|---|---|')
    for r in rows:
        if (r.get('key') or '').split('|rerun')[0] in keys:
            A(f"| {r['kind']} | {r['family']} | {r['name']} | {r['status']} | {r.get('n', '')} | {r['key'][:16]} | {(r.get('note') or '')[:240]} |")
    A('')
    A(f"Counted in family `deterministic`: {len(keys)} trial(s), one per record D5b planned (section 19, 2.9: one per family it plans; here "
      f"{len(log['families_planned'])} families and {len(log['sources_planned'])} weight-0 source record(s), D-D5b-2). " 'No vault_open (no S3 outcome read). The D5 reproduction check is an input check of D5\'s registered numbers and is not '
      'a trial.')
    A('')
    A("A D5b record is a plan, not a test: it has no pass criterion, so its last register line is 'ran' and it has no passed or failed line (2.9's "
      "'ran, then passed or failed' has no outcome to record here; D-D5b-9). Its label is carried in that line's note and in D5b.json."
      + (' Fix round 1 added no register line: it reran no simulation and changed no simulated number (2.14); its census, quote and effect checks are input '
         'checks, like the D5 reproduction.' if fx else ''))
    A('')
    A('## Files')
    A('')
    A('- research_V0.11/b_D5b.py (the run; fix round 1 via `python3 b_D5b.py fix1`), research_V0.11/b_D5b_report.py (this file); imports b_D5.py and b_D5_report.py (D5\'s, unchanged) and lib*.py (batch L\'s, unchanged)')
    A('- out/D5b/D5b.json (every number above: census, inputs check, reproduction, reference curves, plans, keys; fix_round_1 holds the fix round\'s census, '
      'family classification, quotes, effect re-derivation and combination sensitivity, and its code hashes), out/D5b/RESULTS_D5b.md, out/D5b/run_log.txt')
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
    "noisy). " + robust_sentence(pls) + alt_sentence(log),
    "D-D5b-4 (worlds). The source plan uses D5's seven single-series worlds as D5's return-rule operating characteristics do, including the published-series "
    "bootstraps with D5's registered sign-preserving construction and proportional plant, whose construction dependence is under review (D5 F1); " + world_sentence(pls)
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
    D_.append("D-D5b-9 (trial status; 2.9). 2.9 updates every arm after its run to 'ran, then passed or failed'. A D5b record is a plan: it has no pass "
              "criterion, so it has no passed or failed outcome, and its final register status is 'ran'; its label (" + ', '.join(
                  f"{k}: {p['label']}" for k, p in log['plans'].items()) + ") is carried in the 'ran' line's note and in D5b.json. No outcome line was added "
              "afterwards (an invented pass or fail would misstate the record, and the register is append-only).")
    return D_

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
    if all(p['readings'][rd]['label_robust_all_worlds'] for p in pls for rd in p['readings']):
        return 'power is below 0.80 in every world under both readings, so the label does not rest on that construction.'
    return 'the label is not the same in every world (see the table), so it depends on the world.'

def verification_log(A, log):
    fx = log['fix_round_1']; alt = fx['effect_alternatives']; fc = fx['family_check']
    pl = log['plans']['B7.5-4h']; rg = pl['effect']['registered']['S1+S2']
    A('## Verification log')
    A('')
    A('Adversarial verification of batch D5b (one round; six findings, all minor, no serious finding). Each finding and its outcome:')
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
      f"label is {', '.join(fx['labels_under_alternatives'])} under every combination. The planted IR is not re-chosen. |")
    A("| 5 | minor | The D5b trial record ends at 'ran'; 2.9 asks for 'ran, then passed or failed'; the label is carried only in the note. | **Accepted, "
      "stated** (D-D5b-9 and the Trial records section): a D5b plan record has no pass criterion and so no passed or failed outcome; its last status stays "
      "'ran' and no outcome line was added (an invented pass or fail would misstate it; the register is append-only). |")
    A("| 6 | minor | The wording 'IS gain vs R53 ... -0.49%' gave a negative number the name 'gain'. | **Fixed** (report wording): the Outcome now says "
      f"'interval score {lowhigh(rg['rel'])} than R53\'s' (pooled {lowhigh(pl['effect']['pooled']['S1+S2']['rel'])}); the effect table's column reads 'IS rel. to "
      "R53 (negative = PID lower, i.e. better)' and the MDE column 'MDE80 as IS reduction vs R53'. |")

