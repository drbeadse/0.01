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
    fxw = res.get('fix_round_1', {}).get('when')
    W(f"PREREG.md SHA-256 {res['prereg_sha256']} (checked unchanged before the run and before fix round 1; out/prereg.sha256). Registered run on 2026-12-16 (UTC) "
      f"in {res['elapsed_s'] / 60:.0f} minutes with 2 processes (1 thread each)" + (f"; fix round 1 (B7.6 only, D-B7-12) on {fxw} UTC" if fxw else '') + f". Code: b7_forecasts.py {res['code_sha256'].get('b7_forecasts.py', '')[:12]} (registered run)" + (f" and {res['fix_round_1']['code_sha256'].get('b7_forecasts.py', '')[:12]} (fix round 1)" if fxw else '') + ", "
      f"b7_report.py; lib.py, lib_stats.py, lib_engine.py of batch L (not edited). Bot modules: magnitude, histstore, trials from batch L's snapshot; "
      f"allhz.py and rangemodel.py copied once into cache/B7_snapshot (hashes in out/B7/B7_snapshot.sha256: allhz {res['snapshot_B7']['allhz']['snapshot'][:12]}, "
      f"rangemodel {res['snapshot_B7']['rangemodel']['snapshot'][:12]}). Development used synthetic minutes (a stationary bootstrap of whole days of demeaned "
      f"1-minute returns) and a throw-away register; on real data the registered run ran once (after a first launch that failed before producing any result, D-B7-11) and fix round 1 reran B7.6 after a bug fix (D-B7-12) (2.13, 2.14). It reads S3 "
      f"outcomes, so vault_open trials are counted (vault_2025: B7, and B7 fix round 1).\n")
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
        W(f"- **One pass: B7.5-4h** (conformal PID on the 4-hour 80% band; powered). P(miss after miss) {f(p4['S1']['p_miss_after_miss'], 3)} / {f(p4['S2']['p_miss_after_miss'], 3)} (S1 / S2; 90% upper "
          f"{f(p4['S1']['pmm_ci90'][1], 3)} / {f(p4['S2']['pmm_ci90'][1], 3)}) against R53's {f(r5['S1']['r53']['p_miss_after_miss'], 3)} / {f(r5['S2']['r53']['p_miss_after_miss'], 3)}; LR_ind p "
          f"{pp(p4['S1']['lr_ind_p'])} / {pp(p4['S2']['lr_ind_p'])}; coverage {f(p4['S1']['coverage'], 3)} / {f(p4['S2']['coverage'], 3)} with 90% CIs inside [78%, 82%]; interval score "
          f"{f(p4['S1']['is_vs_r53'], 4)} / {f(p4['S2']['is_vs_r53'], 4)} relative to R53 (non-inferiority met); Holm-adjusted family p {pp(F['proposal_holm']['B7.5-4h']['family_adjusted_p'])} (max over S1, S2); "
          f"S3 on the passing side of every bound (P(m|m) {f(p4['S3']['p_miss_after_miss'], 3)}, coverage {f(p4['S3']['coverage'], 3)}). Consequence: the 4-hour PID band is logged as a weight-0 "
          f"band source for the range sleeves and the risk card. Its use in live sleeve bands is an owner proposal only, and only after the cross-family Holm over the 18 proposal arms holds "
          f"(now 'pending D1, D11': Bonferroni over 18 is not met, {pp(F['proposal_holm']['B7.5-4h']['bonferroni18'])}); before L3 any band proposal is the stricter of the live and new band, or needs t >= 3.8 where the two cannot be ordered (2.12).")
        W(f"- **B7.5 others fail:** the 1-hour PID lowers P(miss after miss) ({f(r51['S1']['pid']['p_miss_after_miss'], 3)} / {f(r51['S2']['pid']['p_miss_after_miss'], 3)} vs R53 {f(r51['S1']['r53']['p_miss_after_miss'], 3)} / {f(r51['S2']['r53']['p_miss_after_miss'], 3)}) but LR_ind still rejects (p {pp(r51['S1']['pid']['lr_ind_p'])} / {pp(r51['S2']['pid']['lr_ind_p'])}) and S2 is above 22%; the 1-day PID fails the coverage CI; the daily high-low ACI band does not beat k x sigma_HAR on the interval score.")
        W(f"- **B7.1 fails for every arm** (F-VOL; mag_1d_cal stays). The S1 leaders (equal-weight h, BOA i, HARQ c) do not hold in S2, where har5_cal_bc stays in the MCS and no arm gains 3%; GARCH and EGARCH, scored on RV5 as they are, under-predict it (fit-window mean(RV5)/mean(r^2) median {f(ratio, 2)}); PBO at 7 days {f(r1[7]['pbo']['pbo'], 2)}. j1 (cannot pass: it bundles the seen V0.06 candidates) gains {f(jg, 3)} (1 day) and {f(jg7, 3)} (7 days) in S2 but not in S1; j2 does not beat j1.")
        W('- **B7.2 fails for every tail model** (the interim budget stays): several models have acceptable coverage in some cells, but no model\'s tick loss separates from both benchmarks (the MCS keeps the benchmarks in most cells) and the exceedance-rate CIs miss the margins in some cells.')
        W(f"- **B7.3 fails for every arm** (grading unchanged): mag_1d, mag_7d and mag_1d_cal have positive Brier skill against climatology in S1 and S2 (raw BSS {f(min(bss), 3)}..{f(max(bss), 3)}, DM p < 0.05), but neither isotonic nor Platt recalibration brings MCB inside its 90% consistency band, and DSC falls by more than 5% in S1.")
        W(f"- **B7.4 fails** ((a) allhz FHS stays): no candidate keeps 80% coverage within 78-82% in every volatility tercile; the beta-transformed pool (iii) meets the combiner rule at 1 day but not the 1% non-inferiority margin at 7 days; (f) = (i) likewise.")
        W(f"- **B7.6 fails** (touch rule: {F['touch_rule']}): the allhz levels beat the reflection rule and the static frequency at most horizons, but their MCB is outside the band at the sub-day horizons in S1 and they do not beat the logistic benchmark at the sub-day horizons in S2; the logistic model does not win. Fix round 1 (D-B7-12) repaired the logistic fit and changed no verdict.")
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
        if v.get('rule_met') and st != 'passed': why = 'rule met; ' + (f"family: {v.get('family')}" if entry == 'B7.1' else f"family Holm {v.get('family_holm')}; S3: {v.get('s3')}")
        if arm == 'B7.4-f' and v.get('combiner_i'): why += f"; combiner (i) rule: {'met' if v['combiner_i']['passed'] else 'not met'} ({failed_conds(v['combiner_i'], 3)})"
        rows.append([arm, hyp, fam, v.get('power_label') or '', verdict, why, consequence(arm, v)])
    W(table(rows, ['arm', 'hypothesis', 'family', 'power label (L.11)', 'verdict', 'why', 'consequence']))
    W(f"\n**Touch rule for fill accounting (B7.6):** {F['touch_rule']}.\n")
    W('**Cross-family Holm on proposals (2.8 (i)).** Of B7, only B7.5-1h and B7.5-4h stay on the proposal list after L.11; D1.1 (11 cells) and D11.4 (5 arms) '
      'have not run, so the list of 18 is incomplete: "met" needs Bonferroni over 18 (an upper bound of the final Holm p).\n')
    W(table([[a, pp(x['family_adjusted_p']), pp(x['bonferroni18']), pp(x['holm_within_b7']), x['cross_family'], 'yes' if x['passed_arm'] else 'no']
             for a, x in F['proposal_holm'].items()], ['arm', 'family-adjusted p (max over S1, S2)', 'Bonferroni x 18', 'Holm within the 2', 'cross-family', 'arm passed']))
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
        ff = res['family_first_run']
        W('B7.6 verdicts, first run -> after the fix: ' + '; '.join(f"{a}: {ff['verdicts'][a]['status']} -> {V[a]['status']}" for a in ('B7.6-allhz', 'B7.6-logistic'))
          + f". Touch rule: {ff['touch_rule']} -> {F['touch_rule']}. Status changes of other arms after the family recompute: {fx['corrected_status'] or 'none'}. "
          + 'B7.5-4h family-adjusted p (max over S1, S2): first run ' + pp(ff['proposal_holm']['B7.5-4h']['family_adjusted_p']) + ', after the fix ' + pp(F['proposal_holm']['B7.5-4h']['family_adjusted_p']) + '.\n')
        rr = []
        for hh, Rh in res['B7.6']['h'].items():
            x = Rh.get('logit_fits_last', {})
            if x: rr.append([hh, x.get('n_fits'), f"{x.get('n_converged', {}).get('dn')} / {x.get('n_converged', {}).get('up')}", f"{f(x.get('max_abs_beta', {}).get('dn'), 3)} / {f(x.get('max_abs_beta', {}).get('up'), 3)}"])
        W('Logistic fits after the fix (per horizon: refits, converged down / up, largest |coefficient| down / up):\n'); W(table(rr, ['h (min)', 'refits', 'converged dn / up', 'max |beta| dn / up']) + '\n')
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
    # ------------------------------------------------------------ trials
    W('\n## Trial records (2.9)\n')
    rows = [[a, x['key'][:16], x['status'], f(x['sr'], 3), x['n'], x['note'][:160]] for a, x in res['trial_status'].items()]
    W('39 counted arms registered before the run (kind variant, the rerun of the failed first launch of D-B7-11, whose 39 kind-test lines are archived; family F-VOL for B7.1, F-DIST for B7.2-B7.6), each with ran and then passed / failed (sr = its S2 DM-type t '
      'where one exists; n = S2 origins); fix round 1 added 2 counted B7.6 reruns (the table shows their keys) and archived the superseded B7.6 rows; vault_open lines "research_V0.11 B7" and "research_V0.11 B7 fix round 1". The 5 V0.06 test 6 trials and mag_1d / mag_7d enter N through '
      'trials.BACKFILL (magnitude) and are not registered again; C11\'s 3 trials were registered by batch L.\n')
    W(table(rows, ['arm', 'key (first 16)', 'status', 'sr', 'n', 'note']))
    W('\n## Files\n')
    W('- research_V0.11/b7_forecasts.py, b7_report.py; cache/B7_snapshot/ (allhz.py, rangemodel.py)\n- out/B7/: B7.json (all numbers), RESULTS_B7.md, run_log.txt, '
      'B7_snapshot.sha256, B7_1_forecasts_h1.csv.gz, B7_1_forecasts_h7.csv.gz, B7_2_var.csv.gz, B7_4_crps.csv.gz, B7_5_misses.csv.gz\n- out/trials.jsonl: 39 kind-test lines of the failed first launch (registered, archived), 39 counted reruns (variant: registered, ran, passed / failed), 2 counted B7.6 fix-round reruns (the superseded B7.6 rows archived), 2 vault_open lines\n')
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
