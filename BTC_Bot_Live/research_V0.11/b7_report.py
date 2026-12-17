"""RESULTS_B7.md writer for batch B7 (research_V0.11, PREREG section 10). Reads the result dict of b7_forecasts.main(); writes text only."""
import os, sys, json, time
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
import lib
import b7_forecasts as B

def f(x, d=3, pct=False):
    if x is None: return 'n/a'
    try:
        if isinstance(x, (bool, np.bool_)): return 'yes' if x else 'no'
        v = float(x)
        if not np.isfinite(v): return 'n/a'
        if pct: return f'{100 * v:.{d}f}%'
        if v != 0 and (abs(v) < 10 ** -d or abs(v) >= 1e5): return f'{v:.{max(d - 1, 1)}e}'
        return f'{v:.{d}f}'
    except Exception: return str(x)

def pp(p):
    if p is None: return 'n/a'
    p = float(p)
    return '<0.0001' if p < 1e-4 else f'{p:.4f}'

def table(rows, head):
    out = ['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)]
    for r in rows: out.append('| ' + ' | '.join(str(x) for x in r) + ' |')
    return '\n'.join(out)

def failed_conds(v, k=6):
    c = v.get('conditions', {}); bad = [n for n, x in c.items() if not x]
    if not bad: return 'all conditions met'
    return f'{len(bad)} of {len(c)} not met, e.g. ' + ', '.join(bad[:k])

def consequence(arm, v):
    st = v.get('status'); lab = v.get('power_label') or ''
    e = arm.split('-')[0]
    rb = v.get('robustness')
    if st == 'passed' and rb and not rb.get('robust'):
        return ('weight-0 band source only, scored in the forward vault at all four 4-hour phases; no owner proposal rests on this result '
                '(not robust across phases: a restriction beyond 2.12 that only narrows the consequence)')
    if st == 'pending': return 'rule met; F-VOL family Holm decided after B8/B9'
    if st != 'passed':
        return {'B7.1': 'mag_1d_cal stays', 'B7.2': 'the interim budget max(1.5 x Gaussian ES99, 2-year historical ES99) stays', 'B7.3': 'recorded; grading unchanged',
                'B7.4': '(a) allhz FHS band stays', 'B7.5': 'recorded', 'B7.6': 'see the touch rule'}.get(e, 'recorded')
    if 'descriptive-shadow' in lab: return 'weight-0 source / shadow log only (descriptive-shadow, 2.12): no owner proposal before L3'
    return {'B7.4': 'weight-0 band source', 'B7.5': 'weight-0 band source; owner proposal only if the cross-family Holm holds (2.8 (i), 2.12)',
            'B7.6': 'touch model for fill accounting in sleeve simulations'}.get(e, 'weight-0 source')

def report(res, path=None):
    out = path or os.path.join(B.OUTD, 'RESULTS_B7.md'); F = res['family']; V = F['verdicts']; L = []
    W = L.append
    W('# RESULTS_B7: batch B7, volatility, distribution and band forecasts (research_V0.11)\n')
    fxw = res.get('fix_round_1', {}).get('when'); fx2 = res.get('fix_round_2', {}).get('when')
    W(f"PREREG.md SHA-256 {res['prereg_sha256']} (checked unchanged before the run and before fix round 1; out/prereg.sha256). Registered run on 2026-12-16 (UTC) "
      f"in {res['elapsed_s'] / 60:.0f} minutes with 2 processes (1 thread each)" + (f"; fix round 1 (B7.6 only, D-B7-12) on {fxw} UTC" if fxw else '') + f". Code: b7_forecasts.py {res['code_sha256'].get('b7_forecasts.py', '')[:12]} (registered run)" + (f" and {res['fix_round_1']['code_sha256'].get('b7_forecasts.py', '')[:12]} (fix round 1)" if fxw else '') + ", "
      f"b7_report.py; lib.py, lib_stats.py, lib_engine.py of batch L (not edited). Bot modules: magnitude, histstore, trials from batch L's snapshot; "
      f"allhz.py and rangemodel.py copied once into cache/B7_snapshot (hashes in out/B7/B7_snapshot.sha256: allhz {res['snapshot_B7']['allhz']['snapshot'][:12]}, "
      f"rangemodel {res['snapshot_B7']['rangemodel']['snapshot'][:12]}). Development used synthetic minutes (a stationary bootstrap of whole days of demeaned "
      f"1-minute returns) and a throw-away register; on real data the registered run ran once (after a first launch that failed before producing any result, D-B7-11) and fix round 1 reran B7.6 after a bug fix (D-B7-12) (2.13, 2.14). It reads S3 "
      f"outcomes, so vault_open trials are counted (vault_2025: B7, and B7 fix round 1)."
      + (f" Fix round 2 (adversarial verification; {fx2} UTC; code b7_forecasts.py {res['fix_round_2']['code_sha256'].get('b7_forecasts.py', '')[:12]}; PREREG hash checked again) reran B7.6 after a label-closure fix (D-B7-13), re-evaluated the unchanged B7.5 bands and the B7.1 j1/j2 forecasts, and logged seven interpretations (D-B7-14..20); a third vault_open ('B7 fix round 2') is counted. See 'Fix round 2' and 'Verification log'." if fx2 else '') + "\n")
    W('Input checks inside the run (no outcome printed): RV5 rebuilt here equals lib.rv5_daily (max rel. diff '
      f"{f(res['checks'].get('rv5_vs_lib_max_rel'), 2)} on {res['checks'].get('rv5_days')} days); the engine close equals lib.daily_close('engine'); the HAR "
      f"reference recomputed here equals lib.har_benchmark (max rel. diff {f(max(res['checks']['har_vs_lib'].values()), 2)} over h = 1, 7, with and without "
      f"smearing). Switch date (2.5): {res['B7.2']['switch'].get(1)}. Coin Metrics inputs end {res.get('cm_end', '')[:10]}.\n")
    # ------------------------------------------------------------ summary
    W('## Summary\n')
    try:
        r1 = res['B7.1']['h']; r5 = res['B7.5']['4h']['windows']; r51 = res['B7.5']['1h']['windows']; r73 = res['B7.3']
        g = r1[1]['info'].get('fits_g', []); ratio = np.median([x['ratio_rv5_r2'] for x in g if 'ratio_rv5_r2' in x]) if g else None
        jg = r1[1]['j_windows']['S2']['arms']['j1']['gain']; jg7 = r1[7]['j_windows']['S2']['arms']['j1']['gain']
        bss = [r73[s_]['windows'][w]['raw']['bss'] for s_ in r73 for w in ('S1', 'S2') if 'raw' in r73[s_]['windows'][w]]
        p4 = {w: r5[w]['pid'] for w in ('S1', 'S2', 'S3')}
        cr = res['B7.4']['h']
        if res.get('B7.5_fix2'):
            W(summary_b75_4h(res, F, p4, r5))
        else:
          W(f"- **One pass: B7.5-4h** (conformal PID on the 4-hour 80% band; powered). P(miss after miss) {f(p4['S1']['p_miss_after_miss'], 3)} / {f(p4['S2']['p_miss_after_miss'], 3)} (S1 / S2; 90% upper "
          f"{f(p4['S1']['pmm_ci90'][1], 3)} / {f(p4['S2']['pmm_ci90'][1], 3)}) against R53's {f(r5['S1']['r53']['p_miss_after_miss'], 3)} / {f(r5['S2']['r53']['p_miss_after_miss'], 3)}; LR_ind p "
          f"{pp(p4['S1']['lr_ind_p'])} / {pp(p4['S2']['lr_ind_p'])}; coverage {f(p4['S1']['coverage'], 3)} / {f(p4['S2']['coverage'], 3)} with 90% CIs inside [78%, 82%]; interval score "
          f"{f(p4['S1']['is_vs_r53'], 4)} / {f(p4['S2']['is_vs_r53'], 4)} relative to R53 (non-inferiority met); Holm-adjusted family p {pp(F['proposal_holm']['B7.5-4h']['family_adjusted_p'])} (max over S1, S2); "
          f"S3 on the passing side of every bound (P(m|m) {f(p4['S3']['p_miss_after_miss'], 3)}, coverage {f(p4['S3']['coverage'], 3)}). Consequence: the 4-hour PID band is logged as a weight-0 "
          f"band source for the range sleeves and the risk card. Its use in live sleeve bands is an owner proposal only, and only after the cross-family Holm over the 18 proposal arms holds "
          f"(now 'pending D1, D11': Bonferroni over 18 is not met, {pp(F['proposal_holm']['B7.5-4h']['bonferroni18'])}); before L3 any band proposal is the stricter of the live and new band, or needs t >= 3.8 where the two cannot be ordered (2.12).")
        W(f"- **B7.5 others fail:** the 1-hour PID lowers P(miss after miss) ({f(r51['S1']['pid']['p_miss_after_miss'], 3)} / {f(r51['S2']['pid']['p_miss_after_miss'], 3)} vs R53 {f(r51['S1']['r53']['p_miss_after_miss'], 3)} / {f(r51['S2']['r53']['p_miss_after_miss'], 3)}) but LR_ind still rejects (p {pp(r51['S1']['pid']['lr_ind_p'])} / {pp(r51['S2']['pid']['lr_ind_p'])}) and S2 is above 22%; the 1-day PID fails the coverage CI; the daily high-low ACI band does not beat k x sigma_HAR on the interval score.")
        W(f"- **B7.1 fails for every arm** (F-VOL; mag_1d_cal stays). The S1 leaders (equal-weight h, BOA i, HARQ c) do not hold in S2, where har5_cal_bc stays in the MCS and no arm gains 3%; GARCH and EGARCH, scored on RV5 as they are, under-predict it (fit-window mean(RV5)/mean(r^2) median {f(ratio, 2)}); PBO at 7 days {f(r1[7]['pbo']['pbo'], 2)}. j1 (cannot pass: it bundles the seen V0.06 candidates) gains {f(jg, 3)} (1 day) and {f(jg7, 3)} (7 days) in S2 but not in S1; j2 does not beat j1."
          + (" On PREREG 2.3's funding/premium/OI windows (S1 2020-09-01..2023-06-30, S2 2023-07-01..2025-12-08; fix round 2, D-B7-17) j2 also fails: " + j23_brief(res) if res.get('B7.1_j23') else ''))
        W('- **B7.2 fails for every tail model** (the interim budget stays): several models have acceptable coverage in some cells, but no model\'s tick loss separates from both benchmarks (the MCS keeps the benchmarks in most cells) and the exceedance-rate CIs miss the margins in some cells.')
        W(f"- **B7.3 fails for every arm** (grading unchanged): mag_1d, mag_7d and mag_1d_cal have positive Brier skill against climatology in S1 and S2 (raw BSS {f(min(bss), 3)}..{f(max(bss), 3)}, DM p < 0.05), but neither isotonic nor Platt recalibration brings MCB inside its 90% consistency band, and DSC falls by more than 5% in S1.")
        W(f"- **B7.4 fails** ((a) allhz FHS stays): no candidate keeps 80% coverage within 78-82% in every volatility tercile; the beta-transformed pool (iii) meets the combiner rule at 1 day but not the 1% non-inferiority margin at 7 days; (f) = (i) likewise.")
        W(f"- **B7.6 fails** (touch rule: {F['touch_rule']}): the allhz levels beat the reflection rule and the static frequency at most horizons, but their MCB is outside the band at the sub-day horizons in S1 and they do not beat the logistic benchmark at the sub-day horizons in S2; the logistic model does not win. Fix round 1 (D-B7-12) repaired the logistic fit and changed no verdict." + (" Fix round 2 (D-B7-13) corrected the sub-day label closure of the logistic and reran B7.6: no verdict changed." if res.get('fix_round_2') else ''))
        W('- Every B7 arm except B7.4-iii, B7.5-1h, B7.5-4h and the two B7.6 arms is descriptive-shadow in the power table (L.11), so even a pass would have created only a weight-0 source or shadow log.\n')
    except Exception as e:
        W(f'(summary not rendered: {e})\n')
    # ------------------------------------------------------------ verdict
    W('## Verdict\n')
    fdr = F['program_fdr']
    W(f"Program error rates (D6.4, printed beside every family verdict): FDR {fdr['gate_as_written']['FDR']:.3f}, FWER {fdr['gate_as_written']['FWER']:.3f} "
      f"with Holm primary (D6.2); the tighter gate does not apply and no pass is descriptive-only. Family test: Holm (primary, D6.2), StepM reported as the cross-check.\n")
    rows = []
    for arm, entry, hyp, fam in B.ARMS:
        v = V[arm]; st = v.get('status')
        verdict = {'passed': 'PASS', 'failed': 'fail', 'pending': 'pending (F-VOL Holm after B8/B9)'}.get(st, st)
        if arm == 'B7.1-j1': verdict = 'cannot pass (baseline of j2)'
        if arm in ('B7.4-ii', 'B7.4-iv', 'B7.4-v'): verdict = 'report-only (no pass rule)'
        why = v.get('note') or failed_conds(v)
        rb = v.get('robustness')
        if st == 'passed' and rb and not rb.get('robust'):
            verdict = 'PASS at the pre-set 00 UTC phase only (not robust)'; why = 'all conditions met at the pre-set phase; ' + rb['label']
        if v.get('rule_met') and st != 'passed': why = 'rule met; ' + (f"family: {v.get('family')}" if entry == 'B7.1' else f"family Holm {v.get('family_holm')}; S3: {v.get('s3')}")
        if arm == 'B7.4-f' and v.get('combiner_i'): why += f"; combiner (i) rule: {'met' if v['combiner_i']['passed'] else 'not met'} ({failed_conds(v['combiner_i'], 3)})"
        rows.append([arm, hyp, fam, v.get('power_label') or '', verdict, why, consequence(arm, v)])
    W(table(rows, ['arm', 'hypothesis', 'family', 'power label (L.11)', 'verdict', 'why', 'consequence']))
    W(f"\n**Touch rule for fill accounting (B7.6):** {F['touch_rule']}.\n")
    W('**Cross-family Holm on proposals (2.8 (i)).** Of B7, only B7.5-1h and B7.5-4h stay on the proposal list after L.11; D1.1 (11 cells) and D11.4 (5 arms) '
      'have not run, so the list of 18 is incomplete: "met" needs Bonferroni over 18 (an upper bound of the final Holm p).\n')
    W(table([[a, pp(x['family_adjusted_p']), pp(x['bonferroni18']), pp(x['holm_within_b7']), x['cross_family'], 'yes' if x['passed_arm'] else 'no']
             for a, x in F['proposal_holm'].items()], ['arm', 'family-adjusted p (max over S1, S2)', 'Bonferroni x 18', 'Holm within the 2', 'cross-family', 'arm passed']))
    if (V.get('B7.5-4h', {}).get('robustness') or {}).get('robust') is False:
        W('\nB7.5-4h stays on the list with its registered (00 UTC phase) p, but whatever D1 and D11 give, no owner proposal will rest on it: its rule holds at 1 of 4 '
          'equally valid evaluation phases of the same forecasts and fails pooled (fix round 2, D-B7-14). A live band change would need the forward vault scored at every phase.')
    # ------------------------------------------------------------ fix round 1
    if res.get('fix_round_1'):
        fx = res['fix_round_1']; W('\n## Fix round 1 (D-B7-12): B7.6 rerun after a bug in the logistic touch fit\n')
        W(f"Found after the registered run, by checking the fitted models: the walk-forward logistic touch model (B7.6's logistic arm, and the third benchmark of the allhz arm) "
          f"diverged at the 1, 2 and 3 day horizons (coefficients of order 1e11), because its Newton iteration had no safeguard and the design is nearly collinear (the CEX.IO "
          f"spread is almost constant within each availability group, so spread, the intercept and the availability flag are close to dependent). Its predictions after the "
          f"spread became available (2024-09-30) were saturated at 0 or 1. The fitter was replaced by maximum likelihood with a safeguarded Newton (minimum-norm step, likelihood "
          f"line search, fallback to a cold start); it reproduces lib_stats.logistic_fit to 5 decimals on a well-posed design. Per 2.14 every B7.6 arm was rerun "
          f"({fx['when']} UTC) and counted (2 variant trials, keys {', '.join(k[:16] for k in fx['keys'].values())}; the first rows got an archived line); a second vault_open "
          f"('B7 fix round 1') is counted because B7.6's S3 numbers were read again. B7.1-B7.5 were not rerun (their code paths did not change); the family tests were recomputed.\n")
        o = res.get('B7.6_first_run', {}).get('h', {}); rr = []
        for h in (1440, 2880, 4320):
            for w in ('S1', 'S2', 'S3'):
                a = (o.get(h) or o.get(str(h)) or {}).get('windows', {}).get(w, {}); b = res['B7.6']['h'].get(h, {}).get('windows', {}).get(w, {})
                if 'logit_vs_allhz' in a and 'logit_vs_allhz' in b:
                    rr.append([h, w, f(a['logit_vs_allhz']['bss'], 4), f(b['logit_vs_allhz']['bss'], 4), f(a['allhz_vs_logit']['bss'], 4), f(b['allhz_vs_logit']['bss'], 4)])
        W(table(rr, ['h (min)', 'window', 'logistic BSS vs allhz, first run', 'after the fix', 'allhz BSS vs logistic, first run', 'after the fix']) + '\n')
        if res.get('fix_round_2'): W('(The daily horizons above are unchanged by fix round 2, which changed only the sub-day closure; "after the fix" is the result in force.)\n')
        ff = res['family_first_run']
        W('B7.6 verdicts, first run -> after the fix: ' + '; '.join(f"{a}: {ff['verdicts'][a]['status']} -> {V[a]['status']}" for a in ('B7.6-allhz', 'B7.6-logistic'))
          + f". Touch rule: {ff['touch_rule']} -> {F['touch_rule']}. Status changes of other arms after the family recompute: {fx['corrected_status'] or 'none'}. "
          + 'B7.5-4h family-adjusted p (max over S1, S2): first run ' + pp(ff['proposal_holm']['B7.5-4h']['family_adjusted_p']) + ', after the fix ' + pp(F['proposal_holm']['B7.5-4h']['family_adjusted_p']) + '.\n')
        rr = []
        for hh, Rh in res['B7.6']['h'].items():
            x = Rh.get('logit_fits_last', {})
            if x: rr.append([hh, x.get('n_fits'), f"{x.get('n_converged', {}).get('dn')} / {x.get('n_converged', {}).get('up')}", f"{f(x.get('max_abs_beta', {}).get('dn'), 3)} / {f(x.get('max_abs_beta', {}).get('up'), 3)}"])
        W('Logistic fits ' + ('in force after fix round 2' if res.get('fix_round_2') else 'after the fix') + ' (per horizon: refits, converged down / up, largest |coefficient| down / up):\n'); W(table(rr, ['h (min)', 'refits', 'converged dn / up', 'max |beta| dn / up']) + '\n')
    if res.get('fix_round_2'): fix2_section(res, W)
    # ------------------------------------------------------------ B7.1
    R = res['B7.1']; W('\n## B7.1 volatility_regimes-H1: forecaster horse race (F-VOL)\n')
    W('Target RV5 (variance), reference har5_cal_bc. Relative QLIKE gain = 1 - QLIKE(arm) / QLIKE(har5_cal_bc) on the common scored origins; DM-HLN one-sided '
      '(arm better); MCS 90% (T_max, 5,000 stationary-bootstrap draws). Pass: in the MCS while har5_cal_bc is not, gain >= 3%, family p < 0.05, at 1 and 7 days, '
      'in S1 and S2 (seen arm (e): DM t >= 3.8 as well; j2: beats j1), PBO < 0.5, S3 same sign, Binance same sign.\n')
    for h in (1, 7):
        Rh = R['h'][h]
        for w in ('S1', 'S2', 'S3'):
            e = Rh['windows'][w]
            if 'arms' not in e: W(f'h = {h}, {w}: {e.get("note")}\n'); continue
            W(f"**h = {h} days, {w}** ({e['window'][0]}..{e['window'][1]}, {e['n']} origins; har5_cal_bc QLIKE {f(e['ref_qlike'], 4)}, MSE log {f(e['ref_mse_log'], 4)}, "
              f"mean smearing factor {f(e.get('ref_smear_mean'), 3)}, mean residual SD s {f(e.get('ref_s_mean'), 3)}; MCS keeps: {', '.join(e['mcs']['included'])})")
            rr = [[a, f(x['qlike'], 4), f(x['gain'], 4, pct=False), f(x['dm_stat'], 2), pp(x['dm_p']), f(e['mcs']['p'].get(a), 3), f(x['mse_gain'], 4)] for a, x in e['arms'].items()]
            for k, x in (e.get('reported') or {}).items(): rr.append([k + ' (reported)', f(x['qlike'], 4), f(x['gain'], 4), '', '', '', ''])
            W(table(rr, ['arm', 'QLIKE', 'gain vs ref', 'DM stat', 'DM p', 'MCS p', 'MSE-log gain']) + '\n')
        for w in ('S1', 'S2', 'S3'):
            e = Rh['j_windows'][w]
            if 'arms' not in e: continue
            jj = e.get('j2_vs_j1', {})
            W(f"j arms, h = {h}, {w} ({e['window'][0]}..{e['window'][1]}, {e['n']} origins; MCS keeps {', '.join(e['mcs']['included'])}): "
              + '; '.join(f"{a}: gain {f(x['gain'], 4)}, DM stat {f(x['dm_stat'], 2)}, p {pp(x['dm_p'])}" for a, x in e['arms'].items())
              + f"; j2 vs j1: QLIKE gain {f(jj.get('gain'), 4)}, DM p {pp(jj.get('dm_p'))}.\n")
        W(f"PBO (CSCV, 16 blocks, {Rh['pbo']['n']} origins, 9 full-span arms), h = {h}: {f(Rh['pbo']['pbo'], 3)}.\n")
        info = Rh['info']
        g = [x for x in info.get('fits_g', []) if 'alpha' in x]; g2 = [x for x in info.get('fits_g2', []) if x.get('ok')]
        if g: W(f"GARCH(1,1) fits ({len(g)} refits): persistence median {f(np.median([x['persistence'] for x in g]), 3)}; fit-window mean(RV5)/mean(r^2) median {f(np.median([x['ratio_rv5_r2'] for x in g]), 3)} (range {f(min(x['ratio_rv5_r2'] for x in g), 3)}..{f(max(x['ratio_rv5_r2'] for x in g), 3)}).")
        if info.get('fits_g2'): W(f" EGARCH(1,1): {sum(1 for x in g2 if not x.get('carried'))} of {len(info['fits_g2'])} refits reached an invertible end ({sum(1 for x in g2 if x.get('carried'))} kept the previous fit's parameters); gamma median {f(np.median([x['gamma'] for x in g2]), 3) if g2 else 'n/a'}.")
        if info.get('boa_weights_mean'): W(f" BOA mean weights: " + ', '.join(f"{k} {f(v, 3)}" for k, v in info['boa_weights_mean'].items()) + '.\n')
    W('mag_1d hit rate vs its base rate (secondary metric, magnitude.grade on rv1): ' + '; '.join(f"{w}: hit {f(x.get('hit'), 4)}, base {f(x.get('base'), 4)}, t {f(x.get('t'), 2)}" for w, x in R['mag_1d_hit'].items()) + '.\n')
    rows = []
    for a in B.B71_PASSABLE:
        v = V[f'B7.1-{a}']
        rows.append([a, pp(v['family_p']['S1']), pp(v['family_p']['S2']), pp(v['holm_within_b71']['S1']), pp(v['holm_within_b71']['S2']), pp(v['bonferroni33']['S1']), pp(v['bonferroni33']['S2']), v['family'],
                     ', '.join(f(x, 4) for x in v.get('s3_gain', [])), str(v.get('binance', '') or '')])
    W('F-VOL family condition per arm (p = the larger of the h = 1 and h = 7 DM p-values):\n')
    W(table(rows, ['arm', 'p S1', 'p S2', 'Holm(10) S1', 'Holm(10) S2', 'Bonf(33) S1', 'Bonf(33) S2', 'family', 'S3 gain h1, h7', 'Binance check']) + '\n')
    if res.get('B7.1_j23'): j23_tables(res, W)
    # ------------------------------------------------------------ B7.2
    R = res['B7.2']; W('## B7.2 volatility_regimes-H3: a calibrated tail model (F-DIST)\n')
    W('Per tail, level and horizon: exceedance rate and its 90% CI (fixed-b HAC), Kupiec, Christoffersen LR_ind and LR_cc p (h > 1 on non-overlapping origins), '
      'tick loss gain vs the Gaussian and historical benchmarks (DM-HLN p), MCS membership. Margins: 99% level [0.5%, 2.0%], 97.5% level [1.25%, 3.75%].\n')
    for h in (1, 5, 7):
        for w in ('S1', 'S2', 'S3'):
            ow = R['eval'][h].get(w, {})
            if not ow.get('cells'): continue
            W(f"**h = {h}, {w}** ({ow['window'][0]}..{ow['window'][1]}, {ow['n']} origins)")
            rr = []
            for cell, cv in ow['cells'].items():
                for a, x in cv.items():
                    if a.startswith('_'): continue
                    rr.append([cell, a + (' (MCS)' if a in cv['_mcs']['included'] else ''), f(x['rate'], 4), f'[{f(x["rate_ci90"][0], 4)}, {f(x["rate_ci90"][1], 4)}]', f"{x['hits_test']}/{x['n_test']}",
                               pp(x['kupiec_p']), pp(x['lr_ind_p']), pp(x['lr_cc_p']), f(x['tick'], 6),
                               (f"{f(x['dm_vs_gauss']['gain'], 3)} / {pp(x['dm_vs_gauss']['p'])}" if 'dm_vs_gauss' in x else ''),
                               (f"{f(x['dm_vs_hist']['gain'], 3)} / {pp(x['dm_vs_hist']['p'])}" if 'dm_vs_hist' in x else ''), f(x.get('es_z2'), 3)])
            W(table(rr, ['cell', 'model', 'rate', 'rate 90% CI', 'hits/n (tests)', 'Kupiec p', 'LR_ind p', 'LR_cc p', 'tick loss', 'gain/p vs Gauss', 'gain/p vs hist', 'ES Z2']) + '\n')
            if 'cqr_literal_coverage' in ow: W('CQR at the listed levels 5/10/90/95% (per-side exceedance rates, reported): ' + ', '.join(f'{k}: {f(v, 4)}' for k, v in ow['cqr_literal_coverage'].items()) + '\n')
    for h in (1, 7):
        for w in ('F1', 'F2'):
            ow = R['eval'][h].get(w, {})
            if not ow.get('cells'): continue
            W(f"CQR funding sub-arm, h = {h}, funding window {w} ({ow['window'][0]}..{ow['window'][1]}): " + '; '.join(
                f"{cell}: cqr rate {f(cv['cqr']['rate'], 4)} tick {f(cv['cqr']['tick'], 6)}, cqr_fund rate {f(cv['cqr_fund']['rate'], 4)} tick {f(cv['cqr_fund']['tick'], 6)} (Kupiec p {pp(cv['cqr_fund']['kupiec_p'])}, LR_ind p {pp(cv['cqr_fund']['lr_ind_p'])}, gain vs Gauss {f(cv['cqr_fund']['dm_vs_gauss']['gain'], 3)})"
                for cell, cv in ow['cells'].items() if 'cqr_fund' in cv) + '\n')
    W(f"PBO (CSCV on the summed 1-day tick losses, 5 arms, {R['pbo']['n']} origins): {f(R['pbo']['pbo'], 3)}.\n")
    W('Acerbi-Szekely Z2 with p by simulation (each origin\'s tail beyond VaR drawn as VaR + (ES - VaR) x Exp(1), matching the arm\'s VaR and ES; not the arm\'s '
      'full predictive tail: reported metric only, D-B7-6). Small p = ES under-predicted.\n')
    rr = []
    for h in (1, 5):
        for w, ow in R['es'][h].items():
            for cell, d in ow.items():
                rr.append([h, w, cell] + [f"{f(d[a]['z2'], 3)} / {pp(d[a]['p'])}" for a in ('gauss', 't', 'evt', 'evt_hmm', 'hist')])
    W(table(rr, ['h', 'window', 'cell', 'Gauss', 't', 'EVT', 'EVT-HMM', 'hist']) + '\n')
    P = pd.read_csv(os.path.join(lib.OUT, 'power.csv')); nr = P[(P.kind == 'nonrejection') & (P.entry == 'B7.2')]
    W('Power of the coverage tests against a doubled exceedance rate (L.11): ' + '; '.join(f"{r.arm}: {f(r.power_at_misspec, 3)}" for r in nr.itertuples()) + '.\n')
    hm = R['diag'][1].get('hmm', [])
    if hm: W(f"HMM (2 states on the 1-day standardized residuals, {len(hm)} refits): stress/calm variance median {f(np.median([x['stress_var'] for x in hm]), 2)} / {f(np.median([x['calm_var'] for x in hm]), 2)}, P(stay in stress) median {f(np.median([x['p_stay_stress'] for x in hm]), 2)}, mean predicted stress probability {f(np.median([x['mean_pred_stress'] for x in hm]), 3)}.\n")
    # ------------------------------------------------------------ B7.3
    R = res['B7.3']; W('## B7.3 forecast_science-H1: proper scoring and recalibration of the magnitude sources (F-DIST)\n')
    W('BSS and log-score skill (LSS) against climatology (the share of y = 1 among the last 60 closed outcomes); DM-HLN p on the Brier (log-score) differential; CORP '
      'with tied forecasts pooled (decides) and lib_stats.corp beside it (D-B7-3); MCB band = the 90% quantile of MCB under calibration (500 resamples).\n')
    if res.get('fix_round_2'):
        W('The consistency band resamples each outcome as an independent Bernoulli(p) (Dimitriadis-Gneiting-Jordan). mag_7d\'s labels overlap by 6 of 7 days and the 1-day labels are serially dependent through volatility clustering, so the band is too narrow (anti-conservative) and "MCB outside the band" overstates the evidence of miscalibration (D-B7-18). No B7.3 verdict rests on it alone: every B7.3 arm also fails "DSC not lower by more than 5%" in S1. A block-resampled band is printed for B7.6 (fix round 2); B7.3 was not recomputed.\n')
    for s, x in R.items():
        W(f"**{s}** (h = {x['h']}, first recalibration {x['first_recal']})")
        rr = []
        for w, ow in x['windows'].items():
            if 'raw' not in ow: rr.append([w, ow.get('n'), ow.get('note', ''), '', '', '', '', '', '', '']); continue
            for k in ('raw', 'isotonic', 'platt'):
                y = ow[k]; c = y['corp']
                rr.append([w, ow['n'], k, f(y['bss'], 4), pp(y['dm_p']), f(y['lss'], 4), pp(y['dm_log_p']), f"{f(c['mcb'], 5)} (band {f(c['mcb_band_hi'], 5)}, {'in' if c['mcb_inside'] else 'out'})",
                           f(c['dsc'], 5), f"{f(y['corp_lib']['mcb'], 5)} / {f(y['corp_lib']['dsc'], 5)}"])
        W(table(rr, ['window', 'n', 'forecast', 'BSS', 'DM p', 'LSS', 'DM p (log)', 'MCB (pooled CORP)', 'DSC', 'lib corp MCB / DSC']) + '\n')
    # ------------------------------------------------------------ B7.4
    R = res['B7.4']; W('## B7.4 forecast_science-H2: distributional horse race by CRPS (F-DIST)\n')
    W('CRPS = 2 x mean pinball over 99 quantiles of the h-day log return; gain vs (a) = 1 - CRPS(arm)/CRPS(a); DM-HLN one-sided p vs (a); MCS 90% over 12 members; '
      '80% coverage per tercile of the 1-day HAR sigma-hat; interval scores at 80% and 50%; PIT variance (1/12 = calibrated dispersion); Berkowitz LR p (h = 7: non-overlapping).\n')
    for h in (1, 7):
        Rh = R['h'][h]
        for w in ('S1', 'S2', 'S3'):
            ow = Rh['windows'].get(w, {})
            if 'arms' not in ow: continue
            W(f"**h = {h}, {w}** ({ow['n']} origins; MCS keeps {', '.join(ow['mcs']['included'])})")
            rr = [[a, f(x['crps'], 6), f(x.get('gain_vs_a'), 4), pp(x.get('dm_p')), f(x['cov80'], 3), ', '.join(f(c, 3) for c in x['cov80_terc']), f(x['is80'], 5), f(x['is50'], 5), f(x['pit_var'], 4), pp(x['berkowitz']['p'])]
                  for a, x in ow['arms'].items()]
            W(table(rr, ['arm', 'CRPS', 'gain vs a', 'DM p', 'cov80', 'cov80 by tercile', 'IS80', 'IS50', 'PIT var', 'Berkowitz p']) + '\n')
        for cmb, x in Rh.get('combiner_rule', {}).items():
            W(f"Combiner rule, h = {h}, {cmb}: best S1 member {x['best_member']}, median S2 member {x['median_member']}; S2 one-sided 95% upper bound of mean CRPS difference {f(x['ni_ub'], 6)} vs margin {f(x['ni_margin'], 6)} ({'met' if x['ni_met'] else 'not met'}, p {pp(x['ni_p'])}); vs the median member: gain {f(x['vs_median_gain'], 4)}, DM p {pp(x['vs_median_dm_p'])}.")
        W(f"\nPBO (CSCV, the 11 counted arms, {Rh['pbo']['n']} origins), h = {h}: {f(Rh['pbo']['pbo'], 3)}. BLP fits: {len(Rh['combiners']['blp'])}; last a = {f(Rh['combiners']['blp'][-1]['a'], 3) if Rh['combiners']['blp'] else 'n/a'}, b = {f(Rh['combiners']['blp'][-1]['b'], 3) if Rh['combiners']['blp'] else 'n/a'}.\n")
    # graded predictions
    W('Pre-registered predictions (graded, not passes):\n')
    gp = []
    for h in (1, 7):
        for w in ('S1', 'S2'):
            ow = R['h'][h]['windows'].get(w, {}); a = ow.get('arms')
            if not a: continue
            for lvl in ('is80', 'is50'):
                gp.append([f'(g) or (b) beat the conformal-only arms (e, h) on {lvl.upper()}', h, w, 'correct' if min(a['g'][lvl], a['b'][lvl]) < min(a['e'][lvl], a['h'][lvl]) else 'wrong'])
            medpit = float(np.median([a[m]['pit_var'] for m in B.B74_MEMBERS])); narrow = medpit > 1 / 12; ii_better = a['ii']['crps'] < a['f']['crps']
            gp.append([f'(ii) beats (i) on CRPS only where the median member is too narrow (median PIT var {f(medpit, 4)}, too narrow: {"yes" if narrow else "no"}; ii better: {"yes" if ii_better else "no"})', h, w, 'agrees' if narrow == ii_better else 'disagrees'])
    W(table(gp, ['prediction', 'h', 'window', 'grade']) + '\n')
    # ------------------------------------------------------------ B7.5
    R = res['B7.5']; W('## B7.5 forecast_science-H4: conformal PID control of band misses (F-DIST)\n')
    pr = R['1h']['params']; W(f"PID settings (fixed before the run): eta {f(pr['eta'], 5)}, K_I {pr['KI']}, C_sat {f(pr['Csat'], 2)} (1 h; T = {pr['T']}); "
                              f"1 d: C_sat {f(R['1d']['params']['Csat'], 2)} (T = {R['1d']['params']['T']}).\n")
    for a in ('1h', '4h', '1d'):
        W(f"**{a}** (scorecaster coefficients at the end: {', '.join(f(x, 3) for x in R[a]['pid_beta'])})")
        rr = []
        for w, ow in R[a]['windows'].items():
            for nm in ('r53', 'terc', 'aci', 'pid'):
                x = ow.get(nm)
                if not x: continue
                rr.append([w, nm, ow['n'], f(x['coverage'], 4), f'[{f(x["cov_ci90"][0], 4)}, {f(x["cov_ci90"][1], 4)}]', f(x['p_miss_after_miss'], 4), f'[{f(x["pmm_ci90"][0], 3)}, {f(x["pmm_ci90"][1], 3)}]',
                           pp(x['lr_ind_p']), pp(x['lr_cc_p']), f(x['is_mean'], 5), f(x.get('is_vs_r53'), 4), ('met' if x.get('is_ni_met') else ('not met' if 'is_ni_met' in x else '')), ', '.join(f(c, 3) for c in x['cov_terc'])])
        W(table(rr, ['window', 'band', 'n', 'coverage', 'cov 90% CI', 'P(miss|miss)', '90% CI', 'LR_ind p', 'LR_cc p', 'IS', 'IS vs R53', 'IS NI 1%', 'coverage by tercile']) + '\n')
    nr = P[(P.kind == 'nonrejection') & (P.entry == 'B7.5')]
    W('Power of LR_ind against P(miss after miss) = 30% (L.11): ' + '; '.join(f"{r.arm}: {f(r.power_at_misspec, 3)}" for r in nr.itertuples()) + '.\n')
    if res.get('B7.5_fix2'): b75_fix2_tables(res, W)
    d = R['daily-hl']; W(f"**Daily high-low band** (ACI gamma 0.005; k_HAR = {f(d['kHAR'], 3)}, k_EWMA = {f(d['kEWMA'], 3)} fitted on 2018-01-01..2019-12-31)")
    rr = []
    for w, ow in d['windows'].items():
        for k in ('aci', 'kHAR', 'kEWMA'):
            x = ow.get(k)
            if not x: continue
            rr.append([w, k, ow['n'], f(x['is_mean'], 5), f(x['coverage'], 4), f(x['miss_lo'], 4), f(x['miss_hi'], 4), pp(x['lr_ind_p']),
                       (f"{f(x['dm_vs_kHAR']['gain'], 4)} / {pp(x['dm_vs_kHAR']['p'])}" if 'dm_vs_kHAR' in x else ''), (f"{f(x['dm_vs_kEWMA']['gain'], 4)} / {pp(x['dm_vs_kEWMA']['p'])}" if 'dm_vs_kEWMA' in x else '')])
    W(table(rr, ['window', 'band', 'n', 'IS', 'coverage', 'lower miss', 'upper miss', 'LR_ind p', 'IS gain/p vs kHAR', 'IS gain/p vs kEWMA']) + '\n')
    W('Coverage by year: ' + '; '.join(f"{y}: ACI {f(x['aci'], 3)}, kHAR {f(x['kHAR'], 3)}, kEWMA {f(x['kEWMA'], 3)}" for y, x in d['years'].items()) + '.\n')
    # ------------------------------------------------------------ B7.6
    R = res['B7.6']; W('## B7.6 forecast_science-H6: calibrated touch (fill) probabilities (F-DIST)\n')
    W('Levels part (the pass): the allhz touch levels with p = 0.8, 0.5, 0.2 per side; Brier per origin averaged over its 6 level events; BSS of allhz vs each benchmark and '
      'DM-HLN p (allhz better); MCB (pooled CORP) with its band. The logistic arm "wins" if its Brier is below allhz\'s (DM p < 0.05) with MCB inside the band.\n')
    rr = []
    for h, Rh in R['h'].items():
        for w, ow in Rh['windows'].items():
            if 'bs' not in ow: continue
            ca, cl = ow['corp_allhz'], ow['corp_logit']
            rr.append([h, w, ow['n_origins'], f(ow['bs']['p_allhz'], 4)] + [f"{f(ow[f'allhz_vs_{b}']['bss'], 4)} / {pp(ow[f'allhz_vs_{b}']['dm_p'])}" for b in ('refl', 'static', 'logit')]
                      + [f"{f(ca['mcb'], 5)} ({'in' if ca['mcb_inside'] else 'out'}, {f(ca['mcb_band_hi'], 5)})", f"{f(ow['logit_vs_allhz']['bss'], 4)} / {pp(ow['logit_vs_allhz']['dm_p'])}",
                         f"{f(cl['mcb'], 5)} ({'in' if cl['mcb_inside'] else 'out'}, {f(cl['mcb_band_hi'], 5)})", ', '.join(f"{k} {f(v, 3)}" for k, v in ow['touch_rate_by_level'].items())])
    W(table(rr, ['h (min)', 'window', 'origins', 'BS allhz', 'BSS/p vs reflection', 'vs static', 'vs logistic', 'MCB allhz', 'logistic BSS/p vs allhz', 'MCB logistic', 'touch rate by level']) + '\n')
    rr = []
    for h, Rh in R['h'].items():
        for w, ow in Rh['windows'].items():
            g = ow.get('grid')
            if not g: continue
            rr.append([h, w, g['n_origins'], f(g['bs']['grid_p'], 4), f"{f(g['vs_grid_refl']['bss'], 4)} / {pp(g['vs_grid_refl']['dm_p'])}", f"{f(g['vs_grid_logit']['bss'], 4)} / {pp(g['vs_grid_logit']['dm_p'])}", f(g['corp']['mcb'], 5), f(g['corp']['dsc'], 5)])
    W('Dense grid (offsets 0.25..3 sigma_h, reported):\n'); W(table(rr, ['h (min)', 'window', 'origins', 'BS allhz', 'BSS/p vs reflection', 'BSS/p vs logistic', 'MCB', 'DSC']) + '\n')
    if res.get('fix_round_2'): b76_fix2_tables(res, W)
    # ------------------------------------------------------------ family tests
    W('## Family tests\n')
    fh = F['fdist_holm']; rr = []
    for n in F['fdist_names']:
        rr.append([n, pp(fh['S1_raw'].get(n)), pp(fh['S1'].get(n)), pp(fh['S2_raw'].get(n)), pp(fh['S2'].get(n))])
    W('F-DIST Holm (primary, D6.2) over the 26 hypotheses with a pass rule (B7.4-f enters twice: candidate rule and combiner (i) rule; the combiner rules name S2 only):\n')
    W(table(rr, ['member', 'p S1', 'Holm S1', 'p S2', 'Holm S2']) + '\n')
    W('StepM cross-check (one daily loss-differential series per member: B7.1 QLIKE vs the reference at 1 and 7 days; B7.2 summed 1-day tick loss vs Gaussian; B7.3 Brier vs '
      'climatology; B7.4 1-day CRPS vs (a); B7.5 interval score vs R53 (daily: vs kHAR); B7.6 1-day Brier vs reflection (allhz) and vs allhz (logistic)); StepM-adjusted p:\n')
    for k, x in F['stepm_cross'].items():
        if not x: continue
        W(f"- {k} ({x['n_days']} days): " + ', '.join(f"{n} {pp(p)}" for n, p in x['p_adj'].items()))
    W('\nDeflated Sharpe of the loss-differential series (reported; not a bar for forecast arms): ' + '; '.join(f"{k}: DSR {f(x['dsr'], 3)} (N {x['N']}, var_sr {f(x['var_sr'], 5)})" for k, x in F['dsr'].items()) + '.\n')
    # ------------------------------------------------------------ S3
    cd = F['contamination_discount']
    W('## S3 (kill-only, descriptive)\n')
    W(f"Every S3 number is printed beside the contamination discount of D6.3: under the recorded use of the old vault, the null 95th percentile of the best annualized SR is {f(cd['best_annualized_sr_null_q95'], 2)} and of the best t {f(cd['best_t_null_q95'], 2)} (K = {cd['K']}); an S3 t below {f(cd['best_t_null_q95'], 2)} is consistent with selection noise. The S3 kill was applied only to arms that met their S1/S2 rule and family condition (only B7.5-4h). Per-arm S3 statistics (the full S3 tables are above):\n")
    rr = []; disc = f(cd['best_t_null_q95'], 2)
    def g(d, *ks):
        for k in ks:
            if not isinstance(d, dict) or k not in d: return None
            d = d[k]
        return d
    for a in B.B71_PASSABLE + ['j1']:
        key = 'j_windows' if a in ('j1', 'j2') else 'windows'
        x1 = g(res['B7.1'], 'h', 1, key, 'S3', 'arms', a) or {}; x7 = g(res['B7.1'], 'h', 7, key, 'S3', 'arms', a) or {}
        rr.append([f'B7.1-{a}', 'QLIKE gain vs har5_cal_bc (1 d; 7 d)', f"{f(x1.get('gain'), 4)}; {f(x7.get('gain'), 4)}", f"{f(x1.get('dm_stat'), 2)}; {f(x7.get('dm_stat'), 2)}", disc])
    for a, h in (('t', 1), ('evt', 1), ('evt_hmm', 1), ('cqr', 1), ('qgbm', 1)):
        c = g(res['B7.2'], 'eval', h, 'S3', 'cells') or {}
        vals = [(cell, g(cv, a, 'dm_vs_gauss')) for cell, cv in c.items()]
        rr.append([f'B7.2-{a}', 'tick-loss gain vs Gaussian, 1 d (L1%, L2.5%, R99%, R97.5%)', ', '.join(f(v['gain'], 3) for _, v in vals if v), ', '.join(f(v['stat'], 2) for _, v in vals if v), disc])
    for s_ in B.B73_SRC:
        for m in ('isotonic', 'platt'):
            x = g(res['B7.3'], s_, 'windows', 'S3', m) or {}
            rr.append([f'B7.3-{s_}-{m}', 'BSS vs climatology (recalibrated)', f(x.get('bss'), 4), f(x.get('dm_stat'), 2), disc])
    for a in B.B74_COUNTED:
        x1 = g(res['B7.4'], 'h', 1, 'windows', 'S3', 'arms', a) or {}; x7 = g(res['B7.4'], 'h', 7, 'windows', 'S3', 'arms', a) or {}
        rr.append([f'B7.4-{a}', 'CRPS gain vs (a) (1 d; 7 d)', f"{f(x1.get('gain_vs_a'), 4)}; {f(x7.get('gain_vs_a'), 4)}", f"{f(x1.get('dm_stat'), 2)}; {f(x7.get('dm_stat'), 2)}", disc])
    for a in ('1h', '4h', '1d'):
        x = g(res['B7.5'], a, 'windows', 'S3', 'pid') or {}
        rr.append([f'B7.5-{a}', 'PID: P(miss|miss), coverage, IS vs R53', f"{f(x.get('p_miss_after_miss'), 3)}, {f(x.get('coverage'), 3)}, {f(x.get('is_vs_r53'), 4)}", '', disc])
    x = g(res['B7.5'], 'daily-hl', 'windows', 'S3', 'aci') or {}
    rr.append(['B7.5-daily-hl', 'IS gain vs kHAR; vs kEWMA', f"{f(g(x, 'dm_vs_kHAR', 'gain'), 4)}; {f(g(x, 'dm_vs_kEWMA', 'gain'), 4)}", f"{f(g(x, 'dm_vs_kHAR', 'stat'), 2)}; {f(g(x, 'dm_vs_kEWMA', 'stat'), 2)}", disc])
    o6 = g(res['B7.6'], 'h', 1440, 'windows', 'S3') or {}
    rr.append(['B7.6-allhz', 'BSS vs reflection, 1 d horizon', f(g(o6, 'allhz_vs_refl', 'bss'), 4), f(g(o6, 'allhz_vs_refl', 'dm_stat'), 2), disc])
    rr.append(['B7.6-logistic', 'BSS vs allhz, 1 d horizon', f(g(o6, 'logit_vs_allhz', 'bss'), 4), f(g(o6, 'logit_vs_allhz', 'dm_stat'), 2), disc])
    W(table(rr, ['arm', 'S3 statistic', 'S3 value', 'S3 DM t', 'contamination discount (best t, null q95)']) + '\n')
    # ------------------------------------------------------------ deviations
    W('## Deviations and interpretations (2.14)\n')
    for d in DEVIATIONS: W(f'- {d}')
    if res.get('fix_round_2'):
        for d in deviations_fix2(res): W(f'- {d}')
    # ------------------------------------------------------------ trials
    W('\n## Trial records (2.9)\n')
    rows = [[a, x['key'][:16], x['status'], f(x['sr'], 3), x['n'], x['note'][:240]] for a, x in res['trial_status'].items()]
    W('39 counted arms registered before the run (kind variant, the rerun of the failed first launch of D-B7-11, whose 39 kind-test lines are archived; family F-VOL for B7.1, F-DIST for B7.2-B7.6), each with ran and then passed / failed (sr = its S2 DM-type t '
      'where one exists; n = S2 origins); fix round 1 added 2 counted B7.6 reruns and archived the superseded B7.6 rows; vault_open lines "research_V0.11 B7" and "research_V0.11 B7 fix round 1"'
      + ('; fix round 2 added 7 counted variant trials: the B7.6 reruns of D-B7-13 (allhz, logistic; the fix-round-1 B7.6 rows archived), the B7.5 re-evaluations of 1h, 4h and 1d (same forecasts and verdict basis, now with sr = the S2 DM-HLN t of the per-origin interval-score differential R53 - PID, D-B7-16; the registered B7.5 rows archived as superseded) and the j1 / j2 re-evaluations on the 2.3 windows (D-B7-17; the registered j1 / j2 rows stay), and the vault_open line "research_V0.11 B7 fix round 2". The table shows the record in force for each arm (fix-round keys where superseded) and the two 2.3-window j records' if res.get('fix_round_2') else '')
      + '. The 5 V0.06 test 6 trials and mag_1d / mag_7d enter N through trials.BACKFILL (magnitude) and are not registered again; C11\'s 3 trials were registered by batch L.\n')
    W(table(rows, ['arm', 'key (first 16)', 'status', 'sr', 'n', 'note']))
    W('\n## Files\n')
    fx2f = bool(res.get('fix_round_2'))
    W('- research_V0.11/b7_forecasts.py, b7_report.py; cache/B7_snapshot/ (allhz.py, rangemodel.py)\n- out/B7/: B7.json (all numbers), RESULTS_B7.md, run_log.txt, '
      'B7_snapshot.sha256, B7_1_forecasts_h1.csv.gz, B7_1_forecasts_h7.csv.gz, B7_2_var.csv.gz, B7_4_crps.csv.gz, B7_5_misses.csv.gz (registered origins)'
      + (', B7_5_4h_all_origins.csv.gz (fix round 2: per-origin misses of R53, tercile, ACI, PID and the three PID diagnostics on every hourly origin of the 4-hour band, with its phase)' if fx2f else '')
      + '\n- out/trials.jsonl: 39 kind-test lines of the failed first launch (registered, archived), 39 counted reruns (variant: registered, ran, passed / failed), 2 counted B7.6 fix-round-1 reruns (the superseded B7.6 rows archived), '
      + ('7 counted fix-round-2 variant trials (B7.6 x 2, B7.5 x 3, B7.1 j x 2; superseded rows archived as listed above), 3 vault_open lines\n' if fx2f else '2 vault_open lines\n'))
    open(out, 'w').write('\n'.join(L))
    return out

DEVIATIONS = [
    'D-B7-1 B7.2 CQR levels. The entry lists 5%, 10%, 90%, 95% quantile regressions, but its pass rule scores VaR at 99% and 97.5% for both tails; those levels cannot be scored from the listed ones. The CQR arm is fitted at the rule\'s own levels (1%, 2.5%, 97.5%, 99%); the listed levels are also fitted, conformalized and their per-side exceedance rates reported. The quantile GBM uses the same rule levels. The CQR and quantile-GBM arms produce no ES; the ES test (a metric, not part of the pass) is not applicable to them.',
    'D-B7-2 B7.2 tests at h > 1. Overlapping h-day windows make hits dependent by construction, so the Kupiec, Christoffersen and Acerbi-Szekely tests at 5 and 7 days use non-overlapping origins (every h-th scored origin from the window\'s first); the exceedance-rate CI uses all origins with the fixed-b HAC of 2.8.',
    'D-B7-3 Corrected CORP. lib_stats.corp runs PAV over the forecasts in sorted order without pooling ties, so its recalibrated forecast is not a function of p (it matters for B7.6\'s three-valued level forecasts and slightly for B7.3). b7_forecasts.corp_pooled pools ties (Dimitriadis-Gneiting-Jordan 2021) and decides; lib\'s numbers are printed beside for B7.3. lib.py was not edited.',
    'D-B7-4 B7.5 1-day band. rangemodel defines R53 and the tercile band for 1 and 4 hours only. The bot\'s 1-day band in this entry is the same recipe at 24 hours on the hourly series, made once a day at 00:00 UTC (the power table\'s "as the 1-h band, daily").',
    'D-B7-5 Unstated model settings fixed before the run (no search): every walk-forward model refits on the reference\'s schedule (90 rows, from 730; tail and quantile models from 2014 rows); PID eta = plain ACI\'s step at a Gaussian score, K_I = 10, C_sat from the authors\' public code as recalled (could not be re-read here); scorecaster on (1, 100 sigma, last 3 closed misses, weekend), active from 1,000 pairs (daily 200); ACI band levels clipped to the pool; GARCH 9 starts, EGARCH 27 starts (invertible ends only; a refit with no invertible end keeps the parameters of the previous fit), EGARCH multi-step by 2,000 common Gaussian paths; BOA in the opera form with the gradient trick and 0.99 discounting of regret and V; j1 inputs that do not exist yet are 0 with availability dummies, j2 leaves an input out of a fit until it exists in the training rows; HMM by EM (200 iterations); EVT-HMM components weighted by the posterior state probabilities (a hard assignment was tried on synthetic data and gave an inconsistent mixture: the stress pool was selected on the outcome); the B7.4 member CDF is piecewise linear through the 99 quantiles with exponential tails of 1% mass; BLP fitted by ML from 365 closed pairs; the logistic touch model refits every 90 days from 2017-01-01 with an embargo of ceil(h / 1 day) days; logistic MCB band with 200 resamples.',
    'D-B7-6 The Acerbi-Szekely p-values simulate each origin\'s tail beyond VaR as an exponential excess matched to the arm\'s VaR and ES, not the arm\'s full predictive tail. This understates the variance of Z2 for heavy tails (too small p); the test is a reported metric only.',
    'D-B7-7 F-VOL spans batches. B7.1\'s family condition is decided now only where the bounds agree (Bonferroni over the 33 planned F-VOL arms met = met; Holm among B7.1\'s 10 passable arms failed = not met); otherwise "pending B8/B9". The F-DIST family is complete inside B7.',
    'D-B7-8 Stricter readings (as D-L10): B7.1, B7.4 and B7.6 conditions must hold at every horizon they name; B7.2 needs Kupiec, LR_ind and LR_cc and the tick-loss MCS with both benchmarks out in every tail, level and horizon cell; B7.3 needs positive skill of both the raw and the recalibrated source; the B7.4 combiner (i) (= f) is graded under both its candidate rule and the combiner rule (two Holm entries); B7.6\'s pass is decided on the levels part named in the rule, the dense grid is reported; the B7.1 PBO bar (computed on the 9 full-span arms) is applied to every B7.1 member, j2 included.',
    'D-B7-9 Daily closes. All daily returns use the engine close (2.2). The B7.1 GARCH arms and the Garman-Klass range use the RV5 day (UTC minutes 00:00..23:59; close = the last 5-minute close), so that the return and RV5 cover the same day; allhz\'s daily bars are built in the engine-day convention (one minute later than allhz\'s UTC bars).',
    'D-B7-11 Failed first launch. The first registered launch (39 arms registered at 23:22:35 UTC, kind test) failed before producing any result: the B7.4/B7.6 worker task could not be sent to a multiprocessing pool (a module object cannot be pickled; development had run the entries one by one, not through the launcher). It was stopped after about a minute; no outcome was printed, written or inspected. The launcher now forks a process that inherits its inputs (tested end to end on synthetic minutes). The first launch\'s 39 lines got an archived status line, and the run reported here is registered as 39 counted reruns (kind variant, note rerun), so both launches count in N (2.9).',
    'D-B7-12 Logistic touch fit (bug found after the run; fixed and rerun in fix round 1). The walk-forward logistic of B7.6 used an unsafeguarded Newton iteration; at the 1, 2 and 3 day horizons it diverged on a nearly collinear design (spread vs intercept and availability flag), giving saturated predictions after 2024-09-30. Replaced by a safeguarded ML Newton (minimum-norm step, likelihood line search); every B7.6 arm rerun and counted (2.9, 2.14); the first-run numbers are kept in B7.json (B7.6_first_run) and summarized in the fix-round section; the family tests were recomputed.',
    'D-B7-10 Download cache and data: no download was needed (Binance BTCUSDT minutes are in alt_day). CEX.IO spreads for B7.6 come from alt_day where available (2024-09-30 on), else 4.4 bp with an availability flag of 0.',
]

# ===================================================================================================================== fix round 2 (adversarial verification)
def _bad(x):
    r = (x or {}).get('rule') or {}; bad = [k for k, v in r.items() if not v]
    return 'met' if r and not bad else ('fails ' + ', '.join(bad) if bad else '')

def _pm(x): return f"{f(x['p_miss_after_miss'], 4)} [{f(x['pmm_ci90'][1], 3)}]"

def _ci(x): return f"{f(x['coverage'], 4)} [{f(x['cov_ci90'][0], 4)}, {f(x['cov_ci90'][1], 4)}]"

def _rule_txt(xs):
    """xs: {window: band metrics with 'rule'} -> 'met in S1 and S2' or the failed conditions per window"""
    bad = {w: [k for k, v in (x.get('rule') or {}).items() if not v] for w, x in xs.items()}
    if not any(bad.values()): return 'rule met in S1 and S2'
    return 'fails ' + '; '.join(f"{w}: {', '.join(b)}" for w, b in bad.items() if b)

def summary_b75_4h(res, F, p4, r5):
    R = res['B7.5_fix2']['4h']; V = F['verdicts']['B7.5-4h']; rb = V.get('robustness') or {}
    ph, po, va = R['phases'], R['pooled'], R['variants']
    oth = '; '.join(f"{k:02d} UTC phase: P(m|m) {f(ph['S1'][k]['pid']['p_miss_after_miss'], 3)} / {f(ph['S2'][k]['pid']['p_miss_after_miss'], 3)}, LR_ind p {pp(ph['S1'][k]['pid']['lr_ind_p'])} / {pp(ph['S2'][k]['pid']['lr_ind_p'])}, "
                    + _rule_txt({w: ph[w][k]['pid'] for w in ('S1', 'S2')}) for k in (1, 2, 3))
    r53s2 = [ph['S2'][k]['r53']['p_miss_after_miss'] for k in range(4)]
    r53txt = (f"R53 itself is least clustered at the 00 UTC phase in S2 (P(m|m) by phase 00..03: {', '.join(f(x, 3) for x in r53s2)})" if int(np.argmin(r53s2)) == 0
              else f"R53's S2 P(m|m) by phase 00..03: {', '.join(f(x, 3) for x in r53s2)}")
    d1 = {w: va[w]['pid_delay+1h'] for w in ('S1', 'S2')}; ns = {w: va[w]['pid_no_scorecaster'] for w in ('S1', 'S2')}
    dep = not all(x.get('rule_met') for x in list(d1.values()) + list(ns.values()))
    st = 'registered status passed' if V.get('status') == 'passed' else 'registered status ' + str(V.get('status'))
    return (f"- **B7.5-4h (conformal PID on the 4-hour 80% band; powered): {st}, but {rb.get('label', '')}.** At the evaluation phase fixed before the run (origins at 00, 04, ..., 20 UTC; "
            f"logged now as D-B7-14) every condition holds: P(miss after miss) {f(p4['S1']['p_miss_after_miss'], 3)} / {f(p4['S2']['p_miss_after_miss'], 3)} (S1 / S2; 90% upper "
            f"{f(p4['S1']['pmm_ci90'][1], 3)} / {f(p4['S2']['pmm_ci90'][1], 3)}) against R53's {f(r5['S1']['r53']['p_miss_after_miss'], 3)} / {f(r5['S2']['r53']['p_miss_after_miss'], 3)}; LR_ind p "
            f"{pp(p4['S1']['lr_ind_p'])} / {pp(p4['S2']['lr_ind_p'])}; coverage {f(p4['S1']['coverage'], 3)} / {f(p4['S2']['coverage'], 3)} with 90% CIs inside [78%, 82%]; interval score "
            f"{f(p4['S1']['is_vs_r53'], 4)} / {f(p4['S2']['is_vs_r53'], 4)} relative to R53 (non-inferiority met); Holm-adjusted family p {pp(F['proposal_holm']['B7.5-4h']['family_adjusted_p'])}; "
            f"S3 on the passing side of every bound (P(m|m) {f(p4['S3']['p_miss_after_miss'], 3)}, coverage {f(p4['S3']['coverage'], 3)}). The same forecasts at the other three phases "
            f"(S1 / S2): {oth}. Pooled over all four phases (every hourly origin, lag 4 h) the PID's P(m|m) is {f(po['S1']['pid']['p_miss_after_miss'], 3)} / {f(po['S2']['pid']['p_miss_after_miss'], 3)} "
            f"with LR_ind p {pp(po['S1']['pid']['lr_ind_p'])} / {pp(po['S2']['pid']['lr_ind_p'])} (R53 pooled {f(po['S1']['r53']['p_miss_after_miss'], 3)} / {f(po['S2']['r53']['p_miss_after_miss'], 3)}; "
            f"{_rule_txt({w: po[w]['pid'] for w in ('S1', 'S2')})}). {r53txt}. "
            + (f"The pass also rests on the scorecaster's use of the immediately preceding miss, which is legitimately known when the next band is issued: " if dep else "Diagnostics of the scorecaster and the feedback delay: ")
            + f"at the 00 UTC phase, one more hour of feedback delay gives P(m|m) {f(d1['S1']['p_miss_after_miss'], 3)} / {f(d1['S2']['p_miss_after_miss'], 3)} and LR_ind p {pp(d1['S1']['lr_ind_p'])} / {pp(d1['S2']['lr_ind_p'])} "
            f"({_rule_txt(d1)}); without the scorecaster LR_ind p is {pp(ns['S1']['lr_ind_p'])} / {pp(ns['S2']['lr_ind_p'])} ({_rule_txt(ns)}). "
            + ("The status stays 'passed' because the phase was fixed before the run and nothing is re-chosen after seeing outcomes; it is not presented as a robust pass. Consequence: a weight-0 "
               f"band source only, to be scored in the forward vault at all four phases; no owner proposal rests on it (a restriction beyond 2.12 that only narrows the consequence; the cross-family "
               f"Holm is 'pending D1, D11' with Bonferroni over 18 at {pp(F['proposal_holm']['B7.5-4h']['bonferroni18'])} in any case)." if not rb.get('robust') else 'The rule holds at every phase and pooled.'))

def j23_brief(res):
    J = res['B7.1_j23']; v = J['verdicts']['j2']; bad = [k for k, x in v['conditions'].items() if not x]
    g = {(h, w, a): J['h'][h][w].get('arms', {}).get(a, {}).get('gain') for h in (1, 7) for w in ('S1', 'S2') for a in ('j1', 'j2')}
    return (f"S1 QLIKE gain vs har5_cal_bc j2 {f(g[(1, 'S1', 'j2')], 3)} vs j1 {f(g[(1, 'S1', 'j1')], 3)} at 1 day and j2 {f(g[(7, 'S1', 'j2')], 3)} vs j1 {f(g[(7, 'S1', 'j1')], 3)} at 7 days; "
            f"{len(bad)} of {len(v['conditions'])} conditions not met (e.g. {', '.join(bad[:4])}).")

def j23_tables(res, W):
    J = res['B7.1_j23']
    W(f"**j1 / j2 on PREREG 2.3's funding/premium/OI windows** (fix round 2, D-B7-17: S1 {J['windows']['S1'][0]}..{J['windows']['S1'][1]}, S2 {J['windows']['S2'][0]}..{J['windows']['S2'][1]}; "
      "the same walk-forward forecasts as above, re-scored; MCS over {har5_cal_bc, j1, j2}):")
    rr = []
    for h in (1, 7):
        for w in ('S1', 'S2'):
            e = J['h'][h][w]
            if 'arms' not in e: rr.append([h, w, e.get('n'), e.get('note', ''), '', '', '']); continue
            jj = e.get('j2_vs_j1', {})
            rr.append([h, w, e['n'], ', '.join(e['mcs']['included'])] + [f"{f(e['arms'][a]['gain'], 4)} / {pp(e['arms'][a]['dm_p'])}" for a in ('j1', 'j2')] + [f"{f(jj.get('gain'), 4)} / {pp(jj.get('dm_p'))}"])
    W(table(rr, ['h', 'window', 'origins', 'MCS keeps', 'j1 gain / DM p', 'j2 gain / DM p', 'j2 vs j1 gain / DM p']) + '\n')
    for a in ('j1', 'j2'):
        v = J['verdicts'][a]
        W(f"{a} on the 2.3 windows: {v['verdict']}; {failed_conds(v, 8)}; p (max over h) S1 {pp(v['family_p']['S1'])}, S2 {pp(v['family_p']['S2'])}; Bonferroni x 33 S1 {pp(v['bonferroni33']['S1'])}, S2 {pp(v['bonferroni33']['S2'])}.")
    same = (not J['verdicts']['j2']['rule_met']) and res['family']['verdicts']['B7.1-j2'].get('status') == 'failed'
    W('\n' + ('The j2 verdict (fail) is the same on the windows the registered run used and on the 2.3 windows.' if same else
               f"j2 on the registered windows: {res['family']['verdicts']['B7.1-j2'].get('status')}; on the 2.3 windows the rule is {'met' if J['verdicts']['j2']['rule_met'] else 'not met'} (see above).") + '\n')

def b75_fix2_tables(res, W):
    X = res['B7.5_fix2']
    W('**Fix round 2 re-evaluation (D-B7-14..16).** The bands were recomputed with the registered code path and reproduce the registered numbers exactly (asserted: n, coverage, P(m|m), LR_ind p and mean IS of every band, window and horizon).\n')
    W('*Common-origin rule (D-B7-15).* The registered evaluation scores an origin only where all four bands (R53, tercile, ACI, PID) exist. The tercile band needs 500 pool samples in the origin\'s volatility tercile, which drops origins at the start of S1: '
      + '; '.join(f"{a}: {X[a]['n_dropped_common'].get('S1', 0)} S1 origins" + (f" ({X[a]['dropped_span']['S1'][0][:10]}..{X[a]['dropped_span']['S1'][1][:10]})" if X[a]['dropped_span'].get('S1') else '') for a in ('1h', '4h', '1d'))
      + '; S2: ' + ', '.join(str(X[a]['n_dropped_common'].get('S2', 0)) for a in ('1h', '4h', '1d')) + '; S3: ' + ', '.join(str(X[a]['n_dropped_common'].get('S3', 0)) for a in ('1h', '4h', '1d')) + '. Each band on its own origins (R53, ACI and PID where those three exist; the tercile band where it and R53 exist; 4 h at the registered phase):\n')
    rr = []
    for a in ('1h', '4h', '1d'):
        for w in ('S1', 'S2', 'S3'):
            e = X[a]['own'][w]
            for nm in ('r53', 'aci', 'pid'):
                x = e.get(nm)
                if not x: continue
                rr.append([a, w, nm, e['n'], _ci(x), _pm(x), pp(x['lr_ind_p']), f(x.get('is_vs_r53'), 4), _bad(x) if nm == 'pid' else ''])
            et = X[a]['own_terc'][w]; x = et.get('terc')
            if x: rr.append([a, w, 'terc', et['n'], _ci(x), _pm(x), pp(x['lr_ind_p']), f(x.get('is_vs_r53'), 4), ''])
    W(table(rr, ['band', 'window', 'forecast', 'n', 'coverage [90% CI]', 'P(m|m) [CP 90% upper]', 'LR_ind p', 'IS vs R53', 'PID rule in the window']) + '\n')
    W('No verdict changes on own origins (the PID rows decide as in the registered evaluation).\n')
    r4 = X['4h']
    W('*The 4-hour band at every phase and pooled (D-B7-14).* The registered evaluation (fixed in the code before the run, not in PREREG) scores the 4-hour band on the non-overlapping origins at 00, 04, ..., 20 UTC. '
      'The three other phases (01, 05, ..., 21; 02, 06, ..., 22; 03, 07, ..., 23 UTC) are equally valid non-overlapping subsamples of the same forecasts. Pooled = every hourly origin, the Markov counts summed over the four phase chains '
      '(lag 4 h); the chains overlap, so the pooled CP bound and LR_ind p are approximate (too small), while coverage and IS use the fixed-b HAC over all origins. Common origins as registered.\n')
    rr = []
    for w in ('S1', 'S2', 'S3'):
        for k in range(4):
            e = r4['phases'][w][k]
            for nm in ('r53', 'pid'):
                x = e[nm]; rr.append([w, f"{k:02d} UTC" + (' (registered)' if k == 0 else ''), nm, e['n'], _ci(x), _pm(x), pp(x['lr_ind_p']), f(x.get('is_vs_r53'), 4),
                                      ('met' if x.get('is_ni_met') else 'not met') if nm == 'pid' else '', _bad(x) if nm == 'pid' else '', pp(x.get('family_p')) if nm == 'pid' else ''])
        e = r4['pooled'][w]
        for nm in ('r53', 'pid'):
            x = e[nm]; rr.append([w, 'pooled (lag 4 h)', nm, e['n'], _ci(x), _pm(x), pp(x['lr_ind_p']), f(x.get('is_vs_r53'), 4),
                                  ('met' if x.get('is_ni_met') else 'not met') if nm == 'pid' else '', _bad(x) if nm == 'pid' else '', pp(x.get('family_p')) if nm == 'pid' else ''])
    W(table(rr, ['window', 'phase', 'band', 'n', 'coverage [90% CI]', 'P(m|m) [CP 90% upper]', 'LR_ind p', 'IS vs R53', 'IS NI 1%', 'PID rule (S3: descriptive)', 'family p']) + '\n')
    rb = res['family']['verdicts']['B7.5-4h'].get('robustness') or {}
    W(f"Rule met in both S1 and S2 by phase: " + ', '.join(f"{k:02d} UTC {'yes' if v else 'no'}" for k, v in rb.get('phase_rule_met', {}).items())
      + f"; pooled: {'yes' if rb.get('pooled_rule_met') else 'no'}. Label: {rb.get('label')}.\n")
    W('*PID diagnostics (not arms; D-B7-14).* The same PID with one more hour of feedback delay (a band\'s miss enters one hour after its horizon closed), without the scorecaster, and both; registered origins (4 h: 00 UTC phase), and pooled for 4 h:\n')
    rr = []
    for a in ('1h', '4h', '1d'):
        for w in ('S1', 'S2', 'S3'):
            e = X[a]['variants'][w]
            for nm in ('pid', 'pid_delay+1h', 'pid_no_scorecaster', 'pid_no_sc_delay+1h'):
                x = e.get(nm)
                if x: rr.append([a, w, 'registered', nm, e['n'], _ci(x), _pm(x), pp(x['lr_ind_p']), f(x.get('is_vs_r53'), 4), _bad(x)])
            if a == '4h':
                e = r4['pooled'][w]
                for nm in ('pid', 'pid_delay+1h', 'pid_no_scorecaster', 'pid_no_sc_delay+1h'):
                    x = e.get(nm)
                    if x: rr.append([a, w, 'pooled', nm, e['n'], _ci(x), _pm(x), pp(x['lr_ind_p']), f(x.get('is_vs_r53'), 4), _bad(x)])
    W(table(rr, ['band', 'window', 'origins', 'PID variant', 'n', 'coverage [90% CI]', 'P(m|m) [CP 90% upper]', 'LR_ind p', 'IS vs R53', 'rule in the window']) + '\n')
    W('*Primary statistic for the register (D-B7-16):* the S2 DM-HLN t of the per-origin interval-score differential R53 - PID at the registered origins: '
      + '; '.join(f"{a}: t {f(X[a]['sr_s2']['stat'], 3)} (one-sided p {pp(X[a]['sr_s2']['p'])}, n {X[a]['sr_s2']['n']})" for a in ('1h', '4h', '1d')) + '. The daily-hl arm already had sr (DM t vs kHAR).\n')

def b76_fix2_tables(res, W):
    R = res['B7.6']; O = res.get('B7.6_fix1', {}).get('h', {})
    W('**Fix round 2 (D-B7-13): sub-day label closure of the logistic.** A row trains iff its origin time + h <= the refit time (refits at 00:00 UTC). Rows the registered (day-floored) rule had let in, summed over the 41 refits, and the latest of their outcome closes after the refit:\n')
    rr = []
    for h in B.H_SUB:
        c = R['h'][h].get('logit_fits_last', {}).get('closure', {})
        dn, up = c.get('dn') or {}, c.get('up') or {}
        rr.append([h, f"{dn.get('n_dropped_vs_day_rule')} / {up.get('n_dropped_vs_day_rule')}", f"{dn.get('n_train_rows_total')} / {up.get('n_train_rows_total')}", f"{f(dn.get('max_close_after_refit_h'), 1)} / {f(up.get('max_close_after_refit_h'), 1)}", f"{dn.get('n_added_vs_day_rule')} / {up.get('n_added_vs_day_rule')}"])
    W(table(rr, ['h (min)', 'rows dropped (dn / up)', 'training rows after the fix, summed over refits (dn / up)', 'latest close after the refit, h (dn / up)', 'rows added (check: 0)']) + '\n')
    rr = []
    for h in B.H_SUB:
        for w in ('S1', 'S2', 'S3'):
            a = (O.get(h) or O.get(str(h)) or {}).get('windows', {}).get(w, {}); b = R['h'][h]['windows'].get(w, {})
            if 'logit_vs_allhz' not in a or 'logit_vs_allhz' not in b: continue
            rr.append([h, w, f"{f(a['logit_vs_allhz']['bss'], 4)} -> {f(b['logit_vs_allhz']['bss'], 4)}", f"{f(a['allhz_vs_logit']['bss'], 4)} / {pp(a['allhz_vs_logit']['dm_p'])} -> {f(b['allhz_vs_logit']['bss'], 4)} / {pp(b['allhz_vs_logit']['dm_p'])}",
                       f"{f(a['corp_logit']['mcb'], 6)} -> {f(b['corp_logit']['mcb'], 6)}"])
    W('Sub-day horizons, fix round 1 -> fix round 2 (daily horizons use the day rule, which was already correct, and are unchanged):\n')
    W(table(rr, ['h (min)', 'window', 'logistic BSS vs allhz', 'allhz BSS / DM p vs logistic', 'MCB logistic']) + '\n')
    W('**Dependence-preserving MCB bands (D-B7-18; diagnostic, the pre-set band decides).** The pre-set band resamples every event as an independent Bernoulli(p); here outcomes are drawn as dependent Bernoulli(p) by a randomized PIT under the in-sample recalibrated forecast and a circular bootstrap of whole origins (6 level events each), with origins independent (block 1) or in blocks of max(horizon in origin steps, n^(1/3)) origins; 200 draws, 90% quantile:\n')
    rr = []
    for h, Rh in R['h'].items():
        for w in ('S1', 'S2', 'S3'):
            ow = Rh['windows'].get(w, {}); cd = ow.get('corp_dep')
            if not cd: continue
            ca, cl = ow['corp_allhz'], ow['corp_logit']
            rr.append([h, w, cd['block_len'], f(ca['mcb'], 6), f"{f(ca['mcb_band_hi'], 6)} ({'in' if ca['mcb_inside'] else 'out'})", f"{f(cd['allhz']['origin_iid']['mcb_band_hi'], 6)} ({'in' if cd['allhz']['origin_iid']['mcb_inside'] else 'out'})",
                       f"{f(cd['allhz']['block']['mcb_band_hi'], 6)} ({'in' if cd['allhz']['block']['mcb_inside'] else 'out'})", f(cl['mcb'], 6), f"{f(cl['mcb_band_hi'], 6)} ({'in' if cl['mcb_inside'] else 'out'})",
                       f"{f(cd['logit']['block']['mcb_band_hi'], 6)} ({'in' if cd['logit']['block']['mcb_inside'] else 'out'})"])
    W(table(rr, ['h (min)', 'window', 'block (origins)', 'MCB allhz', 'pre-set band', 'origins-iid band', 'block band', 'MCB logistic', 'pre-set band', 'block band']) + '\n')

def fix2_section(res, W):
    F = res['family']; V = F['verdicts']; fx = res['fix_round_2']; X = res['B7.5_fix2']; J = res['B7.1_j23']; R6 = res['B7.6']
    W('\n## Fix round 2 (adversarial verification)\n')
    W(f"An adversarial verifier re-implemented parts of B7 and reported one serious and six minor issues. All were handled in fix round 2 ({fx['when']} UTC), after checking that PREREG.md's SHA-256 was unchanged: "
      f"B7.6 was rerun with a corrected label closure (both arms, counted); the unchanged B7.5 bands and B7.1 j1 / j2 forecasts were re-evaluated (counted); seven interpretations were logged (D-B7-14..20). "
      f"Seven counted variant trials (keys {', '.join(k[:16] for k in fx['keys'].values())}) and one vault_open ('B7 fix round 2') were added, the superseded rows archived, and the family tests recomputed. "
      f"No evaluation choice was re-made after seeing outcomes: every verdict basis is the registered one, and the new numbers are printed beside it.\n")
    ff = res.get('family_fix1', {})
    W('Status changes against fix round 1: ' + ('; '.join(f"{a}: {ff['verdicts'][a]['status']} -> {V[a]['status']}" for a in ff.get('verdicts', {}) if ff['verdicts'][a]['status'] != V[a].get('status')) or 'none')
      + f". Touch rule: {ff.get('touch_rule')} -> {F['touch_rule']}. B7.5-4h family-adjusted p (max over S1, S2): {pp(ff.get('proposal_holm', {}).get('B7.5-4h', {}).get('family_adjusted_p'))} -> {pp(F['proposal_holm']['B7.5-4h']['family_adjusted_p'])}.\n")
    # verification log
    r4 = X['4h']; rb = V['B7.5-4h'].get('robustness') or {}
    s1o = X['4h']['own']['S1']['pid']; s1r = res['B7.5']['4h']['windows']['S1']['pid']
    clo = {h: R6['h'][h].get('logit_fits_last', {}).get('closure', {}) for h in B.H_SUB}
    drop = sum((c.get('dn') or {}).get('n_dropped_vs_day_rule', 0) + (c.get('up') or {}).get('n_dropped_vs_day_rule', 0) for c in clo.values())
    late = max(max((c.get('dn') or {}).get('max_close_after_refit_h', 0), (c.get('up') or {}).get('max_close_after_refit_h', 0)) for c in clo.values())
    jv = J['verdicts']['j2']
    dep = []
    for h in B.H_SUB:
        cd = R6['h'][h]['windows'].get('S1', {}).get('corp_dep')
        if cd: dep.append(f"{h} min: block band {f(cd['allhz']['block']['mcb_band_hi'], 6)} vs MCB {f(R6['h'][h]['windows']['S1']['corp_allhz']['mcb'], 6)}")
    sr = '; '.join(f"{a} {f(X[a]['sr_s2']['stat'], 2)}" for a in ('1h', '4h', '1d'))
    dep4 = not all(r4['variants'][w][nm].get('rule_met') for w in ('S1', 'S2') for nm in ('pid_delay+1h', 'pid_no_scorecaster'))
    W('## Verification log\n')
    rows = [
        ['1', 'serious', 'B7.5-4h passes only at the 00 UTC evaluation phase, a choice not in PREREG and not logged; fails at the other phases and pooled; rests on the scorecaster with zero-slack feedback.',
         f"Accepted. Logged as D-B7-14 (fixed in the code before the run). All four phases and the pooled lag-4 statistic are printed beside the pass (B7.5 section). Rule met by phase: "
         + ', '.join(f"{k:02d} {'yes' if v else 'no'}" for k, v in rb.get('phase_rule_met', {}).items()) + f"; pooled {'yes' if rb.get('pooled_rule_met') else 'no'}. "
         + (f"Relabelled: '{rb.get('label')}'; the summary and verdict table state it" if not rb.get('robust') else 'The rule holds at every phase and pooled')
         + (", and that the scorecaster's use of the immediately preceding miss drives it" if dep4 else '; scorecaster and delay diagnostics printed')
         + f" (00 UTC phase, S1 / S2 LR_ind p: one more hour of delay {pp(r4['variants']['S1']['pid_delay+1h']['lr_ind_p'])} / {pp(r4['variants']['S2']['pid_delay+1h']['lr_ind_p'])}; no scorecaster {pp(r4['variants']['S1']['pid_no_scorecaster']['lr_ind_p'])} / {pp(r4['variants']['S2']['pid_no_scorecaster']['lr_ind_p'])}). "
         + ("Registered status kept (nothing re-chosen); consequence narrowed: weight-0 source scored at every phase in the vault, no owner proposal rests on it." if not rb.get('robust') else ''), 'Summary, Verdict, B7.5, D-B7-14'],
        ['2', 'minor', 'B7.5 S1 drops origins where the tercile band is NaN (common-origin mask) without saying so.',
         f"Accepted. Rule stated (D-B7-15); each band also scored on its own origins. 4 h PID S1 on own origins: P(m|m) {f(s1o['p_miss_after_miss'], 4)} (CP upper {f(s1o['pmm_ci90'][1], 3)}), LR_ind p {pp(s1o['lr_ind_p'])}, coverage {_ci(s1o)}, IS vs R53 {f(s1o.get('is_vs_r53'), 4)} (registered: {f(s1r['p_miss_after_miss'], 4)}, {pp(s1r['lr_ind_p'])}). No verdict changes.", 'B7.5, D-B7-15'],
        ['3', 'minor', 'B7.6 sub-day logistic closure on day-floored origins let a refit train on outcomes closing up to h hours after it.',
         f"Accepted (bug). Closure now origin time + h <= refit time; {drop} training rows (summed over sides, horizons and refits) are no longer used; their outcomes closed up to {f(late, 1)} h after the refit. Both B7.6 arms rerun and counted (D-B7-13). Verdicts: "
         + ', '.join(f"{a} {V[a]['status']}" for a in ('B7.6-allhz', 'B7.6-logistic')) + f"; touch rule {F['touch_rule']} (unchanged).", 'Fix round 2, B7.6, D-B7-13'],
        ['4', 'minor', 'j1 / j2 windows differ from the 2.3 funding/premium/OI windows; not logged; inconsistent with B7.2\'s CQR funding sub-arm.',
         f"Accepted. Logged as D-B7-17; j1 / j2 re-evaluated on the 2.3 windows (counted). j2: {jv['verdict']} ({failed_conds(jv, 3)}); verdict unchanged.", 'B7.1, D-B7-17'],
        ['5', 'minor', 'CORP MCB consistency bands assume independent outcomes; anti-conservative with nested, overlapping events.',
         f"Accepted. Assumption stated (D-B7-18, B7.3 and B7.6 sections); a dependence-preserving (block-resampled) band printed beside the pre-set band for B7.6, which still decides ({'; '.join(dep[:3])}). " + mcb_only(res), 'B7.3, B7.6, D-B7-18'],
        ['6', 'minor', 'B7.5-1h / 4h / 1d trial records have sr None (2.9 needs a t or Sharpe).',
         f"Accepted. sr = the S2 DM-HLN t of the per-origin interval-score differential R53 - PID at the registered origins ({sr}); recorded on counted fix-round-2 records, the old rows archived (D-B7-16).", 'Trial records, D-B7-16'],
        ['7', 'minor', 'Two interpretations not logged: the PID scorecaster\'s sigma is 100 x the hourly EWMA sigma; B7.4 fits from 2014 while its data line says 2016.',
         'Accepted. Logged as D-B7-19 and D-B7-20. Not rerun: the scorecaster input is the band\'s own scale (a model-input choice fixed before the run), and B7.4 is scored from 2018 with every candidate\'s worst S2 1-day volatility tercile outside [0.78, 0.82] (' + b74_worst(res) + ').', 'D-B7-19, D-B7-20'],
    ]
    W(table(rows, ['#', 'severity', 'issue', 'outcome', 'where']) + '\n')

def deviations_fix2(res):
    X = res['B7.5_fix2']; R6 = res['B7.6']; rb = res['family']['verdicts']['B7.5-4h'].get('robustness') or {}
    clo = {h: R6['h'][h].get('logit_fits_last', {}).get('closure', {}) for h in B.H_SUB}
    drop = sum((c.get('dn') or {}).get('n_dropped_vs_day_rule', 0) + (c.get('up') or {}).get('n_dropped_vs_day_rule', 0) for c in clo.values())
    late = max(max((c.get('dn') or {}).get('max_close_after_refit_h', 0), (c.get('up') or {}).get('max_close_after_refit_h', 0)) for c in clo.values())
    return [
        f"D-B7-13 B7.6 sub-day label closure (bug found by the verifier; fixed and rerun in fix round 2). wf_logit_warm applied lib.closed_pairs to day-floored hourly origins with H = ceil(h / 1 day) = 1, so a refit at 00:00 of day a could train on day a-1 origins whose touch outcome closed up to h hours into day a (2.3 rule 2 broken at each block start). Now a sub-day row trains iff origin time + h <= refit time (lib.closed_pairs, unit 'min'); {drop} rows (summed over sides, horizons and refits) left the training sets, the latest of which had closed {f(late, 1)} h after its refit. The daily horizons already closed correctly (an engine day's forecast is made at the next 00:00). Both B7.6 arms were rerun as counted variant trials (2.9, 2.14), the fix-round-1 rows archived; the family tests were recomputed. The effect could only have favoured the logistic; no verdict changed.",
        f"D-B7-14 B7.5 4-hour evaluation phase (interpretation fixed in the code before the run, logged now). PREREG names no evaluation grid for the 4-hour band; the registered evaluation uses the non-overlapping origins at 00, 04, ..., 20 UTC (b7_forecasts.py docstring and run_b75 before the run). The verifier reported that the same forecasts fail the rule at the three other phases and pooled; fix round 2 prints all four phases and the pooled lag-4 statistic beside the registered result (rule met in S1 and S2 by phase: " + ', '.join(f"{k:02d} UTC {'yes' if v else 'no'}" for k, v in rb.get('phase_rule_met', {}).items()) + f"; pooled: {'yes' if rb.get('pooled_rule_met') else 'no'}), plus PID diagnostics with one more hour of feedback delay and without the scorecaster. The verdict basis is unchanged (nothing re-chosen after outcomes); B7.5-4h is labelled '{rb.get('label')}'" + ("; its consequence is narrowed to a weight-0 band source scored at every phase in the forward vault, and no owner proposal rests on it (a restriction beyond 2.12 that only narrows)." if not rb.get('robust') else ".") + f" The 1-hour band has one non-overlapping grid (every hour); the 1-day band is built once a day at 00:00 UTC (D-B7-4), so it has one phase.",
        "D-B7-15 B7.5 common origins (interpretation fixed in the code before the run, logged now). An origin is scored only where all four bands (R53, tercile, ACI, PID) exist, so the S1 origins where the tercile band is undefined (fewer than 500 pool samples in the origin's volatility tercile; 2018-03-01..2018-04-17) are dropped for every band: "
        + ', '.join(f"{a} {X[a]['n_dropped_common'].get('S1', 0)}" for a in ('1h', '4h', '1d')) + " S1 origins. Each band is now also scored on its own origins (B7.5 section); the verdicts are the same on both.",
        "D-B7-16 B7.5 primary statistic in the register (2.9). The registered rows of B7.5-1h, 4h and 1d had sr = None. sr is now the S2 DM-HLN t of the per-origin interval-score differential R53 - PID at the registered origins (the arm's loss differential against its benchmark, as 2.12 defines the primary statistic; the daily-hl arm already used its DM t vs kHAR). Recorded on counted fix-round-2 variant records (same forecasts, same verdict basis); the registered rows got an archived line.",
        "D-B7-17 B7.1 j1 / j2 windows. The registered run scored j1 / j2 on S1 = 2020-09-01..2021-12-31 and S2 = 2022-01-01..2025-12-08 (reading the entry's 'evaluated from 2020-09 only' against B7's shared windows), while PREREG 2.3 gives sources built on Binance funding, premium and open interest S1 = 2020-09-01..2023-06-30 and S2 = 2023-07-01..2025-12-08 (B7.2's CQR funding sub-arm used those). Fix round 2 re-evaluated the stored j1 / j2 forecasts on the 2.3 windows (counted variant trials; the registered records stay); j2 fails on both, so no verdict changes (B7.1 section).",
        "D-B7-18 CORP consistency bands assume independence. The MCB band of corp_pooled (B7.3, B7.6) resamples every outcome as an independent Bernoulli(p). B7.6 has 6 nested level events per origin, hourly origins with horizons up to 12 hours and daily origins with horizons up to 7 days; B7.3's mag_7d labels overlap by 6 days. The bands are therefore too narrow and 'MCB outside the band' overstates the evidence. The pre-set rule is unchanged; for B7.6 a dependence-preserving band (randomized PIT under the recalibrated forecast, circular bootstrap of whole origins) is printed beside it. No verdict rests on the band alone: every B7.3 arm fails 'DSC not lower by more than 5%' in S1, B7.6-allhz fails 'BSS vs logistic, DM p < 0.05' at the sub-day horizons in S2, and B7.6-logistic fails 'Brier below allhz' at every horizon in S1.",
        "D-B7-19 PID scorecaster sigma (interpretation fixed before the run, logged now). PREREG's scorecaster is 'a linear model of the next nonconformity score on sigma-hat, the last 3 miss flags and weekend'. The implementation uses 100 x the hourly EWMA sigma (lambda 0.94) of hourly log returns, the R53 band's own scale, not the daily HAR sigma-hat that 2.5 defines; it was stated in the code docstring before the run. Not rerun.",
        "D-B7-20 B7.4 fit start. B7.4's data line says Bitstamp 2016-2025-12-08; the B7.4 quantile and FHS members fit on rows from 2014-01-01 (shared inputs with B7.2, whose data line says 2014; 2014-2017 burn-in with the EWMA sigma-hat of 2.5). D-B7-5 said 'tail and quantile models from 2014 rows' without naming the conflict. Scoring starts on 2018-01-01. Not rerun: in S2 at 1 day, where the 2014-2015 rows are a small share of each fit's training sample, every B7.4 candidate's worst volatility tercile is outside [0.78, 0.82] (" + b74_worst(res) + ").",
    ]

def b74_worst(res):
    out = []
    for a in ('b', 'c', 'd', 'e', 'f', 'g', 'h'):
        t = res['B7.4']['h'][1]['windows']['S2']['arms'][a]['cov80_terc']
        w = max(t, key=lambda q: max(.78 - q, q - .82, 0.)); out.append(f"{a} {f(w, 3)}")
    return ', '.join(out)

def mcb_only(res):
    """does any B7.3 / B7.6 verdict rest on the MCB band alone?"""
    V = res['family']['verdicts']; only = []
    for a, v in V.items():
        if not a.startswith(('B7.3', 'B7.6')): continue
        bad = [k for k, x in v.get('conditions', {}).items() if not x]
        if bad and all('mcb' in k for k in bad): only.append(a)
    return ('No verdict rests on the MCB band alone: every B7.3 and B7.6 arm also fails a condition that does not involve it, so none changes.' if not only
            else 'The MCB band is the only failed condition of: ' + ', '.join(only) + ' (the pre-set rule still decides).')
