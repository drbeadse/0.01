"""research_V0.11 batch B3: renders out/B3/RESULTS_B3.md from out/B3/B3.json, out/B3/B3_fix1.json (fix round 1), out/trials.jsonl and the
earlier batches' files it must print beside the results (D6.3 contamination discount, D6.4 program FDR, the registry's borderline set).
Reads no outcome data itself. Fix round 1: B3.3 and the F-SLEEVE family tests and verdicts come from B3_fix1.json (the registered B3.3
numbers are kept, labelled superseded); B3.1, B3.2, B3.4 and F-RISK were recomputed there and are identical to B3.json."""
import os, sys, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib
import b3_sleeves as B3

OUTD = os.path.join(lib.OUT, 'B3')

def f(x, d=2, pct=False):
    if x is None: return 'n/a'
    try:
        if isinstance(x, bool): return 'yes' if x else 'no'
        return f'{x:.{d}f}' + ('%' if pct else '')
    except Exception: return str(x)

def fp(p):
    if p is None: return 'n/a'
    return '<0.0001' if p < 1e-4 else f'{p:.4f}'

def yn(b): return 'yes' if b else 'no'

def cond_str(c): return ', '.join(k for k, v in c.items() if not v) or 'none'

def noise(c): return c.get('dcvar') is not None and abs(c['dcvar']['est']) < 1e-12

def dc3(c, scale=100, d=3):
    """dCVaR, t, p cells; 'noise' where the arm's returns equal the benchmark's to rounding (|est| < 1e-12; fix round 1, finding 5)"""
    if noise(c): return '0 (noise)', f"noise ({f(c['dcvar']['t'])})", f"noise ({fp(c['dcvar']['p'])})"
    return f(c['dcvar']['est'] * scale, d), f(c['dcvar']['t']), fp(c['dcvar']['p'])

def main():
    J = json.load(open(os.path.join(OUTD, 'B3.json')))
    FDR = json.load(open(os.path.join(lib.OUT, 'D6', 'program_fdr.json')))
    CD = json.load(open(os.path.join(lib.OUT, 'D6', 'contamination_discount.json')))
    FX = json.load(open(os.path.join(OUTD, 'B3_fix1.json')))
    R31 = J['R31']; R32 = J['R32']; R34 = J['R34']; FR = J['FR']
    R33reg = J['R33']; FSreg = J['FS']; Vreg = J['V']
    R33 = FX['R33']; FS = FX['FS']; V = FX['V']                      # fix round 1 supersedes the registered B3.3, F-SLEEVE tests and verdicts
    fdr_txt = f"Program FDR (D6.4, gate as written, Holm primary) {FDR['gate_as_written']['FDR']:.3f}, FWER {FDR['gate_as_written']['FWER']:.3f} (out/D6/program_fdr.json); D6.4's tighter gate does not apply"
    cd_txt = f"contamination discount (D6.3): an S3 t below {CD['best_t_null_q95']:.2f} (NW10 {CD['best_t_nw10_null_q95']:.2f}) is consistent with selection noise"
    L = []
    A = L.append
    A('# RESULTS_B3: batch B3, crash gating of short-vol sleeves, sleeve risk controls, the core cut (research_V0.11)')
    A('')
    cs = J.get('code_sha256', {})
    A(f"PREREG.md SHA-256 {J['prereg_sha256']} before the run and {J['prereg_after']} after it (out/prereg.sha256; unchanged). Run 2026-12-17 (UTC), {J['elapsed_s'] / 60:.1f} minutes, one process. "
      f"Code: b3_sleeves.py (run), b3_report.py (this file); lib.py, lib_stats.py, lib_engine.py of batch L and b1_crash.py of batch B1 (none edited). Code SHA-256 (first 12 hex): " +
      ', '.join(f'{k} {v[:12]}' for k, v in cs.items()) + '.')
    A('')
    fcs = FX.get('code_sha256', {}); ic = FX['identity_checks']; same = ('R31', 'R32', 'R34', 'FR', 'R33_registered')
    A(f"**Fix round 1** (adversarial verifier, 6 minor findings; Verification log below): b3_fix1.py, one counted run on real data {FX['run_utc'][0]} to {FX['run_utc'][1]} UTC "
      f"(PREREG.md SHA-256 before and after: {FX['prereg_sha256'][:16]}... / {FX['prereg_after'][:16]}..., unchanged; b3_sleeves.py unchanged, SHA-256 {fcs.get('b3_sleeves.py', '')[:12]} = the registered file; "
      f"b3_fix1.py {fcs.get('b3_fix1.py', '')[:12]}). Finding 1 was a bug that changes results (in B3.3 a day with zero idle cash meant 'no minimum-order check', so the sleeve still entered), "
      "so all four B3.3 arms were rerun with the fix as 4 counted F-SLEEVE variant trials (plus 4 registrations of an aborted first attempt, also counted; D-B3-9), the F-SLEEVE family tests and verdicts were recomputed, and one more vault_open was counted (B3.3's S3 numbers were recomputed). "
      f"B3.1, B3.2, B3.4, F-RISK and the registered (unfixed) B3.3 were recomputed by the same code path and are identical to the registered run ({sum(ic[k]['leaves'] for k in same)} numeric and text leaves compared, "
      f"{sum(ic[k]['n_mismatch'] for k in same)} differences, max |difference| {max(ic[k]['max_abs'] for k in same):.1e}). **No verdict changed: every B3 arm still fails.** "
      "The B3.3 tables below are the fix-round numbers; the registered B3.3 table is kept at the end of the B3.3 section, labelled superseded.")
    A('')
    A('Families F-SLEEVE (B3.1, B3.3, B3.4) and F-RISK (B3.2). Holm is primary in every family (D6.2), StepM the cross-check; the money families pass an SPA gate first. ' + fdr_txt + ', printed beside every family verdict. '
      'The crash registry stays on the engine close (L.1 failed; coordinator decision D-L19): every crash result below prints the registry\'s borderline set (+-0.25% of a threshold) beside it.')
    A('')
    # ------------------------------------------------------------------ verdict
    A('## Verdict')
    A('')
    A('| arm | hypothesis | label (power table) | power at delta* | own rule met | family (F-SLEEVE / F-RISK) | status | key numbers (85 USD, primary configuration) |')
    A('|---|---|---|---|---|---|---|---|')
    hyp = {a: h for a, e, h, fam in B3.ARMS}
    def kn(arm):
        if arm.startswith('B3.1-G'):
            c = R31['arms'][arm]['85|cex0']; s1, s2 = c['S1'], c['S2']
            return (f"dCVaR S1 {f(s1['dcvar']['est'] * 100, 3)} pts (t {f(s1['dcvar']['t'])}, p {fp(s1['dcvar']['p'])}), S2 {f(s2['dcvar']['est'] * 100, 3)} pts (t {f(s2['dcvar']['t'])}, p {fp(s2['dcvar']['p'])}); "
                    f"CAGR S1 {f(s1['a']['cagr'], 1)} vs V7ns {f(s1['b']['cagr'], 1)} vs v7z {f(s1['v7z']['cagr'], 1)}; S2 {f(s2['a']['cagr'], 1)} vs {f(s2['b']['cagr'], 1)} vs {f(s2['v7z']['cagr'], 1)}; "
                    f"MaxDD S2 {f(s2['a']['maxdd'], 1)} vs {f(s2['b']['maxdd'], 1)} vs {f(s2['v7z']['maxdd'], 1)}")
        if arm == 'B3.1-rangebid-report':
            c = R31['rangebid']['85|cex0']
            return f"V7ns (on) - v7z (off) dCVaR S1 {f(c['S1']['dcvar']['est'] * 100, 3)} pts (t {f(c['S1']['dcvar']['t'])}), S2 {f(c['S2']['dcvar']['est'] * 100, 3)} pts (t {f(c['S2']['dcvar']['t'])})"
        if arm == 'B3.2-M0':
            c = R32['arms']['B3.2-M0']['cex0']; p = R32['precision']
            return (f"precision S1' {f(p['S1']['precision_window_days'], 3)} ({p['S1']['red_origins']} Red origins), S2 {f(p['S2']['precision_window_days'], 3)} ({p['S2']['red_origins']}); "
                    f"dCVaR S1' {f(c['S1']['dcvar']['est'] * 100, 3)} pts (t {f(c['S1']['dcvar']['t'])}), S2 {f(c['S2']['dcvar']['est'] * 100, 3)} pts (t {f(c['S2']['dcvar']['t'])}: rounding noise, the arm's S2 returns equal V7ns's within {FX['b32_drift']['cex0']['S2']['max_abs_ret_diff']:.1e} on every day; fix round 1)")
        if arm == 'B3.2-Mstar': return 'not run: no crash input passed in B1-B2'
        if arm.startswith('B3.3'):
            c = R33['arms'][arm]
            return '(fix round 1) ' + '; '.join(f"{fk}: excess S1 {f(c['85|' + fk]['S1']['sleeve']['g']['excess_pct_yr'], 2)} vs {f(c['85|' + fk]['S1']['sleeve']['u']['excess_pct_yr'], 2)} %/yr, S2 {f(c['85|' + fk]['S2']['sleeve']['g']['excess_pct_yr'], 2)} vs {f(c['85|' + fk]['S2']['sleeve']['u']['excess_pct_yr'], 2)}; account dCVaR t S1 {f(c['85|' + fk]['S1']['dcvar']['t'])}, S2 {f(c['85|' + fk]['S2']['dcvar']['t'])}" for fk in ('f0', 'f25'))
        if arm.startswith('B3.4'):
            cells = R34['venues']['bitstamp']['cells']; a = arm[5:]; out = []
            for sl in ('crashbuy', 'ladder'):
                for fk in ('f0', 'f25'):
                    c1, c2 = cells.get(f'S1|{fk}|{sl}|{a}'), cells.get(f'S2|{fk}|{sl}|{a}')
                    if c1 is None: out.append(f'{sl} {fk}: not run'); continue
                    out.append(f"{sl} {fk}: CVaR cut S1 {f(c1['cvar_cut'] * 100, 1)}% (t {f(c1['dcvar']['t'])}), S2 {f(c2['cvar_cut'] * 100, 1)}% (t {f(c2['dcvar']['t'])})")
            return '; '.join(out)
        return ''
    for arm, e, h, fam in B3.ARMS:
        v = V[arm]; famst = v.get('family', '-')
        own = v.get('own_ok'); st = v['status']
        A(f"| {arm} | {h} | {v.get('label')} | {f(v.get('power'), 3)} | {'-' if own is None else yn(own)} | {famst} | **{st}** | {kn(arm)} |")
    A('')
    A(fdr_txt + '.')
    A('')
    for arm, e, h, fam in B3.ARMS:
        v = V[arm]
        if v.get('notes'): A(f"- {arm}: " + '; '.join(v['notes']) + '.')
    mx = max(R33['arms'][a]['85|' + fk][w]['dcvar']['t'] for a in R33['arms'] for fk in ('f0', 'f25') for w in ('S1', 'S2'))
    mx1k = max(R33['arms'][a]['1000|' + fk][w]['dcvar']['t'] for a in R33['arms'] for fk in ('f0', 'f25') for w in ('S1', 'S2'))
    A(f"- **Fix round 1 (B3.3):** a day on which the V7ns path holds no idle cash now means no sleeve entry (the registered code skipped the minimum-order check on such days). "
      f"The four B3.3 arms still fail: every arm fails the account Delta-CVaR condition t >= 3.8 at both fees in both windows (largest t {f(mx)} at 85 USD, {f(mx1k)} at 1,000 USD), and most also fail the excess and drawdown conditions. "
      "The verdicts of all other arms are unchanged, and every F-SLEEVE family status is still 'not met'.")
    A("- **Rounding noise (fix round 1, finding 5).** Where an arm's daily returns equal its benchmark's on every day of a window to within about 1e-15 (B3.2 in S2 and S3 at both fees; B3.1 G2-M0 and G2-M* in S3, every configuration), "
      "the printed Delta-CVaR is 0 up to rounding (|est| < 1e-12; here at most 3.5e-17) and its t and p are floating-point noise, not evidence. Such cells are marked 'noise' in the tables. "
      "This touches B3.2's S2 cvar_better and cvar_p and F-RISK's S2 SPA p 0.015 (see B3.2 and Family tests); no verdict depends on it.")
    A('- Every B3 arm was labelled descriptive-shadow (or report-only) by the power table of L.11 before any B batch ran, so even a pass could create only a forward shadow family, never a guard default or an owner proposal; none of B3\'s arms is on the cross-family proposal list of 2.8 (i) (out/L/proposal_list.csv), so no cross-family Holm applies.')
    A('- Failed conditions per arm and window are listed in each section below; every arm fails on its own conditions before the family tests are reached, except where stated.')
    A('')
    # ------------------------------------------------------------------ verification log
    A('## Verification log')
    A('')
    ent = R33reg['entries']; enf = R33['entries']; cz = FX['cash_stats']['85|cex0']
    A('Adversarial verification of the registered run: 6 findings, all minor. Each item and what was done (fix round 1, b3_fix1.py; report b3_report.py):')
    A('')
    A('| # | severity | finding | outcome | what was done |')
    A('|---|---|---|---|---|')
    A(f"| 1 | minor | B3.3: the minimum-order check treated zero idle cash as 'no check' (capu == 0 skipped it), so the sleeve still traded on days the V7ns path held no cash; account numbers unaffected (weight 0), but sleeve-level excess, MaxDD and exposure included trades the account could not pay for; D-B3-3 implied entries were checked against idle USD | **fixed** (a bug that changes results: all 4 B3.3 arms rerun as 4 counted variant trials, 2.14; F-SLEEVE family tests and verdicts recomputed; one vault_open) | "
      f"A day without idle cash (or without a previous close) now means no entry: such days are passed to the unchanged registered simulators as 1e-300 USD, so their own check refuses the entry; every minute was asserted to map to a V7ns day. Days without idle cash: {cz['S1']['zero_or_missing']} of {cz['S1']['days']} in S1 and {cz['S2']['zero_or_missing']} of {cz['S2']['days']} in S2 (85 USD cex0). "
      f"Ungated entries at 85 USD, 0% + 2 bp: crash-buy {ent['85|f0|crashbuy|none']} -> {enf['85|f0|crashbuy|none']}, ladder {ent['85|f0|ladder|none']} -> {enf['85|f0|ladder|none']}. All four arms still fail (largest account dCVaR t {f(mx)} at 85 USD, bar 3.8); every F-SLEEVE status is still 'not met'. "
      "The note that the 2.6 minimum never binds holds for the crash-buy only: the ladder's lot (1/5 of idle cash) is refused below 5 x the minimum (B3.3 section). B3.1, B3.2, B3.4, F-RISK and the unfixed B3.3 were recomputed with 0 differences. |")
    A("| 2 | minor | B3.4: a stopped ladder lot is free and re-buys the next minute if the price is still below its level, so the stopped ladder trades over and over (2,979 closed lots against 979 at Bitstamp S1 f0, only 366 stops); this drives the 0.25% S1 cell (CVaR cut -103.6%) | **accepted, no rerun** (as the verifier advised; disclosed in D-B3-4) | "
      "Stated in the B3.4 section and D-B3-4, with the verifier's counts. Not verdict-relevant: the pass needs both sleeves and the crash-buy delayed-stop cells fail on their own (CVaR cut -4.4% S1, +0.7% S2 at 0% + 2 bp, bar 20%). Recorded for the next PREREG: state the re-entry rule after a stop. |")
    A("| 3 | minor | B3.4 ran on 1-minute Bitstamp bars, not the 5-minute bars the entry names; each window ran separately from flat; B3.4's family loss d_t is sleeve-level, while 2.8 says account-level | **accepted, no change** (as the verifier advised; all three disclosed) | "
      "D-B3-4 and D-B3-5 now call all three deviations from the letter and give the reasons (the frozen L.6 rules and L.11's power worlds are minute-based; the drawdown stop's no-restart acts within a window; B3.4 names no account). The verdicts hold either way: dd_stop fails P&L non-inferiority in every cell, the cooldown's CVaR cut is 5.6% / 7.5% against 20%. |")
    A("| 4 | minor | The cooldown gate's runs test is one-sided; the PREREG does not say one- or two-sided | **accepted; two-sided p printed** | "
      "The runs-test table now shows the two-sided p beside the one-sided p (both from the registered run): Bitstamp crash-buy 0.0293 / 0.0586 (f0) and 0.0058 / 0.0116 (f25), Binance 0.868 / 0.264 and 0.614 / 0.773, ladders 1 / 1. The run / not-run decision is the same in every cell (D-B3-10). |")
    A(f"| 5 | minor | Near-zero, seed-sensitive significance: B3.2 S2 'dCVaR 0.000 pts (t 2.01, p 0.034)' and F-RISK S2 SPA p 0.015 although the cut never acted in S2; B3.1-G1-M0's S2 cvar_p failure (p 0.0506) sits on the 0.05 line and depends on the seed | **fixed (notes and quantification)**; one correction to the diagnosis | "
      f"B3.2: the cut never acted in S2 (0 days in force while V7ns was long), and the arm's S2 daily returns equal V7ns's on every day within {FX['b32_drift']['cex0']['S2']['max_abs_ret_diff']:.1e} (0 days differ by more than 1e-12), although its account was larger ({f(FX['b32_drift']['cex0']['S2']['value_arm_before'], 2)} vs {f(FX['b32_drift']['cex0']['S2']['value_v7ns_before'], 2)} USD). So the S2 t, p, SPA p and StepM t are floating-point rounding noise, not path drift; read as exactly 0, cvar_better and cvar_p also fail in S2. "
      f"The same noise sits in B3.2 S3 and in B3.1 G2's S3 cells; all are marked 'noise' (D-B3-12). G1: 20 other bootstrap seeds give S2 p {fp(FX['seed_spread']['B3.1-G1-M0']['S2']['p_min'])} to {fp(FX['seed_spread']['B3.1-G1-M0']['S2']['p_max'])} ({round(FX['seed_spread']['B3.1-G1-M0']['S2']['share_p_below_05'] * 20)} of 20 below 0.05), t at most {f(FX['seed_spread']['B3.1-G1-M0']['S2']['t_max'])}; the cvar_p failure is not decisive, the verdict rests on cvar_t and cagr_ni (S2) and cvar_t, cagr_ni, risk_vs_v7z (S1). No verdict changes. |")
    A("| 6 | minor | PREREG 2.5 says every F-RISK arm is 'also run on and reported against v7z'; B3.2 reports the arm against v7z but does not apply the cut on the v7z engine | **accepted, not rerun** (as the verifier advised) | "
      "Stated in the B3.2 section and D-B3-11: the reading used is 'reported against v7z'. A v7z-engine run cannot change the verdict, since B3.2-M0 fails precision in S1' (0.389 on 18 Red origins, bar 0.48), a model property. For B4: state which reading is used (the literal one also runs each F-RISK overlay on the v7z engine). |")
    A('')
    A("Found during the fix round (disclosed, no verdict effect): the first attempt of the fix run stopped at the fix script's own model-hash check before any arm was computed (b3_sleeves.freeze_models(write=False) returns no hash, so the check compared None with the registered hashes; the models were not different). "
      "The check was corrected and the run repeated under new trial keys; the 4 registrations of the aborted attempt stay in the register and in every DSR N (marked 'archived' by b3_fix1_aborted.py), which raised F-SLEEVE's DSR N from 27 to 30 (D-B3-9).")
    A('')
    fv = {a: v['status'] for a, v in V.items()}
    A('Final arm verdicts after fix round 1: ' + '; '.join(f"{a} {s}" for a, s in fv.items()) + '. Nothing changed from the registered run (' + ('same' if all(Vreg[a]['status'] == V[a]['status'] for a in V) else 'CHANGED') + ').')
    A('')
    # ------------------------------------------------------------------ models
    A('## Crash models M0 and M* (frozen before any arm ran)')
    A('')
    mh = J['model_hashes']; mi = J['model_info']
    A(f"- **M0** (primary, a priori): Layer 0 of 2.7 without recalibration + F3 + F4, beta +0.4 each. **M\\*** = Layer 0 alone: no layer or flag passed in B1 or B2 (B1.1 F3+F4 and F4b, B1.2 bottom and top, B1.3 recalibration, B2.1 F1+F2, B2.3 MVRV, B2.4 (A) and (B) all failed), so M\\* differs from M0 (the B3.1 M\\* arms run) and M\\*_S1 = M\\*. The 9 composition choices are registered as 9 F-SLEEVE variant trials (note 'M* composition').")
    A(f"- Files and hashes: out/B3/m0_daily.csv (SHA-256 {mh.get('M0')}, out/m0.sha256), out/B3/mstar_daily.csv ({mh.get('Mstar')}, out/mstar.sha256), written before the arms were registered.")
    ck = mi.get('check') or {}
    A(f"- Inputs recomputed with B1's own functions (b1_crash.build_panel, fhs_layer0) and checked against out/B1/btc_layer0_flags.csv (SHA-256 {ck.get('b1_csv_sha256', 'n/a')[:16]}...): max |difference| L0_F7 {ck.get('L0_F7', {}).get('max_abs_diff')}, L0_F30 {ck.get('L0_F30', {}).get('max_abs_diff')}, F3 {ck.get('F3', {}).get('max_abs_diff')}, F4 {ck.get('F4', {}).get('max_abs_diff')}. Switch date {mi.get('switch')}.")
    A('')
    A('Share of days in each state (Amber or Red = P > 1.25 x the expanding base rate; Red = P > 2 x):')
    A('')
    A('| model | event | window | days | Amber or Red | Red |')
    A('|---|---|---|---|---|---|')
    for k, d in J['states'].items():
        m, ev = k.split('|')
        for w, s in d.items(): A(f"| {m} | {ev} | {w} | {s['days']} | {f(s['amber_or_red'] * 100, 1)}% | {f(s['red'] * 100, 1)}% |")
    A('')
    bl = J['borderline']; bc = J['borderline_state_changes_F7']
    A(f"**Borderline set (registry, +-0.25% of a threshold; L.1 fail branch).** Borderline origins F7: S1 {bl['F7']['S1']}, S2 {bl['F7']['S2']}, S3 {bl['F7']['S3']}; F30: S1 {bl['F30']['S1']}, S2 {bl['F30']['S2']}, S3 {bl['F30']['S3']} (dates in out/L/registry_borderline.json). "
      f"With the borderline F7 event flags flipped in the base rate, the number of days whose B3.1 gate would change (reference only, no engine rerun): M0 G1 S1 {bc['M0']['S1']['g1']}, S2 {bc['M0']['S2']['g1']}; G2 S1 {bc['M0']['S1']['g2']}, S2 {bc['M0']['S2']['g2']}; "
      f"M* G1 S1 {bc['Mstar']['S1']['g1']}, S2 {bc['Mstar']['S2']['g1']}; G2 S1 {bc['Mstar']['S1']['g2']}, S2 {bc['Mstar']['S2']['g2']}. B3.2's precision with borderline F30 flags flipped is in its section.")
    A('')
    # ------------------------------------------------------------------ B3.1
    A('## B3.1 crash_tail_model-H6: Amber/Red gate on range-bid buys')
    A('')
    A('Engine V7ns (short 0, no interest, range bid on), bid_mask = 0 on the day after a paused state. One path per configuration from 2014-01-01; primary configuration 85 USD cex0. Delta-CVaR = CVaR 5%(arm) - CVaR 5%(V7ns) of daily returns in percentage points (> 0 = better); t and one-sided p from the paired stationary bootstrap (5,000 draws). Conditions: cvar_better, cvar_p (p < 0.05), cvar_t (t >= 3.8), maxdd_better, cagr_ni (CAGR >= V7ns - 1), cagr_ge_v7z, risk_vs_v7z (MaxDD and CVaR no worse than v7z, or Calmar better).')
    A('')
    A('Share of days with range bids paused: ' + '; '.join(f"{a}: S1 {f(v['S1'] * 100, 1)}%, S2 {f(v['S2'] * 100, 1)}%, S3 {f(v['S3'] * 100, 1)}%" for a, v in R31['mask_share_paused'].items()) + '.')
    A('')
    A('| arm | config | window | CAGR arm / V7ns / v7z | MaxDD arm / V7ns / v7z | CVaR 5% arm / V7ns / v7z | dCVaR (pts) | t | p | mean d_t x1e6 (fixed-b t) | failed conditions |')
    A('|---|---|---|---|---|---|---|---|---|---|---|')
    for arm in ('B3.1-G1-M0', 'B3.1-G2-M0', 'B3.1-G1-Mstar', 'B3.1-G2-Mstar'):
        for cfg in ('85|cex0', '85|cex25', '1000|cex0', '1000|cex25'):
            for w in ('S1', 'S2', 'S3'):
                c = R31['arms'][arm][cfg][w]; e_, t_, p_ = dc3(c)
                A(f"| {arm} | {cfg} | {w} | {f(c['a']['cagr'], 1)} / {f(c['b']['cagr'], 1)} / {f(c['v7z']['cagr'], 1)} | {f(c['a']['maxdd'], 1)} / {f(c['b']['maxdd'], 1)} / {f(c['v7z']['maxdd'], 1)} | "
                  f"{f(c['a']['cvar5'], 2)} / {f(c['b']['cvar5'], 2)} / {f(c['v7z']['cvar5'], 2)} | {e_} | {t_} | {p_} | {f(c['d_mean'] * 1e6, 2)} ({'noise' if noise(c) else f(c['d_t'])}) | {cond_str(c['cond']) if w != 'S3' else '(S3: kill-only; ' + cd_txt + ')'} |")
    A('')
    ss = FX['seed_spread']; g = ss['B3.1-G1-M0']['S2']; gs = ss['B3.1-G1-Mstar']['S2']
    A(f"**Seed sensitivity of G1's S2 cvar_p (fix round 1, finding 5; descriptive).** B3.1-G1-M0's S2 p of record is {fp(g['registered_p'])} (the registered seed), on the 0.05 line. "
      f"The same paired bootstrap (5,000 draws) repeated with 20 other seeds ({g['seeds']}) on the recomputed series gives p {fp(g['p_min'])} to {fp(g['p_max'])} (median {fp(g['p_median'])}; {round(g['share_p_below_05'] * 20)} of 20 below 0.05) "
      f"and t {f(g['t_min'])} to {f(g['t_max'])}; G1-M* the same (p {fp(gs['p_min'])} to {fp(gs['p_max'])}). So the S2 cvar_p failure of the G1 arms depends on the seed and is not decisive. "
      "The verdict does not rest on it: in S2 both G1 arms fail cvar_t (t below 1.9 under every seed, bar 3.8) and cagr_ni (CAGR 40.4 against V7ns 43.7 - 1), and in S1 they fail cvar_t, cagr_ni and risk_vs_v7z. The p of record stays the registered seed's.")
    A('')
    A('Orders (ledger rows 2014-01-01..2026-12-08, 85 USD cex0; the gate removes range-bid buys): ' + '; '.join(f"{a}: {R31['arms'][a]['85|cex0']['orders']['arm']} vs V7ns {R31['arms'][a]['85|cex0']['orders']['v7ns']}" for a in R31['arms']) + '.')
    A('')
    A('Range-bid sleeve P&L inside F7 crash windows (sum of daily log-return differences against v7z, 85 USD cex0; descriptive):')
    A('')
    A('| arm | window | crash-window days | arm - v7z | V7ns - v7z |')
    A('|---|---|---|---|---|')
    for arm in R31['arms']:
        for w in ('S1', 'S2', 'S3'):
            c = R31['arms'][arm]['85|cex0'][w]['crash_window']; A(f"| {arm} | {w} | {c['days']} | {f(c['arm_minus_v7z'], 4)} | {f(c['v7ns_minus_v7z'], 4)} |")
    A('')
    A('**Range-bid report (venue_decision_integrated-H5; counted, no pass rule).** V7ns (range bid on) against v7z (off); dCVaR = CVaR(V7ns) - CVaR(v7z) in points (< 0: the range bid adds tail risk):')
    A('')
    A('| config | window | CAGR on / off | MaxDD on / off | CVaR on / off | dCVaR (pts) | t | p (on better) |')
    A('|---|---|---|---|---|---|---|---|')
    for cfg, d in R31['rangebid'].items():
        for w in ('S1', 'S2', 'S3'):
            c = d[w]; A(f"| {cfg} | {w} | {f(c['a']['cagr'], 1)} / {f(c['b']['cagr'], 1)} | {f(c['a']['maxdd'], 1)} / {f(c['b']['maxdd'], 1)} | {f(c['a']['cvar5'], 2)} / {f(c['b']['cvar5'], 2)} | {f(c['dcvar']['est'] * 100, 3)} | {f(c['dcvar']['t'])} | {fp(c['dcvar']['p'])} |")
    A('')
    if J.get('checks'):
        A('2.11 checks run for survivors: ' + json.dumps(J['checks']))
        A('')
    # ------------------------------------------------------------------ B3.2
    A('## B3.2 crash_tail_model-H7: core partial cut on Red')
    A('')
    A("Arm M0: target x 0.5 on the day after an M0-Red day for P(F30) (a zero target stays zero). Arm and benchmarks from 2018-01-01 at 85 USD. S1' = 2018-01-01..2021-12-31. The M* arm is **not run**: M* contains no layer or flag that passed in B1-B2 (B3.2 Runs).")
    A('')
    A("Precision (i): share of Red origins (window start .. window end - 30 days) whose next day is an F30 crash-window day (bar 0.48):")
    A('')
    A('| window | origins | Red origins | share Red | precision (window days) | share with F30 event | Red origins with V7ns long next day | precision when long | borderline Red origins | F30-event share with borderline flags flipped |')
    A('|---|---|---|---|---|---|---|---|---|---|')
    for w, p in R32['precision'].items():
        A(f"| {w} | {p['origins']} | {p['red_origins']} | {f((p['share_red'] or 0) * 100, 1)}% | {f(p['precision_window_days'], 3)} | {f(p['share_F30_event'], 3)} | {p['red_when_long']} | {f(p['precision_when_long'], 3)} | {p['borderline_red_origins']} | {f(p['share_F30_event_borderline_flipped'], 3)} |")
    A('')
    A('| fee | window | CAGR arm / V7ns | MaxDD arm / V7ns | CVaR arm / V7ns | dCVaR vs V7ns (pts) | t | p | dCVaR vs v7z (pts), t | failed conditions |')
    A('|---|---|---|---|---|---|---|---|---|---|')
    for ex in ('cex0', 'cex25'):
        for w in ('S1', 'S2', 'S3'):
            c = R32['arms']['B3.2-M0'][ex][w]; z = c['vs_v7z']; e_, t_, p_ = dc3(c)
            fc = cond_str(c['cond']) if w != 'S3' else '(S3: kill-only; ' + cd_txt + ')'
            if noise(c) and w != 'S3':
                fc += ' (registered); read with the difference as exactly 0: ' + ', '.join(k for k, v in c['cond'].items() if k in ('cvar_better', 'cvar_p', 'cvar_t', 'maxdd_better') or not v)
            A(f"| {ex} | {w} | {f(c['a']['cagr'], 1)} / {f(c['b']['cagr'], 1)} | {f(c['a']['maxdd'], 1)} / {f(c['b']['maxdd'], 1)} | {f(c['a']['cvar5'], 2)} / {f(c['b']['cvar5'], 2)} | {e_} | {t_} | {p_} | {f(z['dcvar']['est'] * 100, 3)}, {f(z['dcvar']['t'])} | {fc} |")
    A('')
    o = R32['arms']['B3.2-M0']['cex0']['orders']; A(f"Orders 2018-01-01..2026-12-08 (cex0): arm {o['arm']}, V7ns {o['v7ns']}.")
    A('')
    bd = FX['b32_drift']; b0 = bd['cex0']; b5 = bd['cex25']
    A(f"**S2 is rounding noise, not path drift (fix round 1, finding 5).** The cut was in force on a day V7ns was long on {b0['S1']['days_cut_in_force_while_long']} days of S1' and on {b0['S2']['days_cut_in_force_while_long']} days of S2 "
      "(the single S2 Red origin was followed by a day on which V7ns was flat). "
      f"The arm entered S2 with a larger account ({f(b0['S2']['value_arm_before'], 2)} against {f(b0['S2']['value_v7ns_before'], 2)} USD at cex0), but its S2 daily returns equal V7ns's on all {b0['S2']['days']} days to within {b0['S2']['max_abs_ret_diff']:.1e} "
      f"({b0['S2']['days_ret_differs_1e12']} days differ by more than 1e-12; cex25 the same: {b5['S2']['days_ret_differs_1e12']} days, max {b5['S2']['max_abs_ret_diff']:.1e}): the core's returns do not depend on the account size where the minimum order does not bind. "
      f"So the S2 Delta-CVaR is {b0['S2']['dcvar']:.1e} (cex0), and its t 2.01 and one-sided p 0.034, the S2 cell's d_t p 0.0287 (F-RISK IUT and Holm), F-RISK's S2 SPA p 0.015 and StepM t 2.24 are floating-point noise: not an effect, and not drift either (the verifier's reading). "
      "Read with the difference as exactly 0, cvar_better and cvar_p also fail in S2 (cex0) and the S2 family gate carries no evidence (p = 1). "
      f"In S1' the arm differs from V7ns on {b0['S1']['days_ret_differs_1e12']} days at cex0 ({b0['S1']['days_ret_differs_1e6']} by more than 1e-6), from the {b0['S1']['days_cut_in_force_while_long']} cut days and their after-effects. "
      "B3.2-M0's verdict (failed) does not depend on any of this: it fails precision in S1', and cvar_better, cvar_p and cvar_t there.")
    A('')
    A("**Against v7z (fix round 1, finding 6).** 2.5 says every F-RISK arm is 'also run on and reported against v7z'. B3.2 reports the V7ns-based arm against v7z (the 'dCVaR vs v7z' column) and did not also apply the cut on the v7z engine. "
      "Not rerun: B3.2-M0 fails precision in S1' (0.389 on 18 Red origins, bar 0.48), a property of the model's Red days that no engine changes, so the arm fails whatever a v7z-engine run would show. "
      "For B4 (B4.1, B4.3): state which reading is used; the literal one runs each F-RISK overlay on the v7z engine as well.")
    A('')
    # ------------------------------------------------------------------ B3.3
    A('## B3.3 tricks_lore-H4: buy the dip only in an uptrend')
    A('')
    A('Gate A: V7ns long (target > 0 on the day); gate B: the previous close above its 200-day mean. Share of days with the gate open: ' + '; '.join(f"{g}: S1 {f(v['S1'] * 100, 1)}%, S2 {f(v['S2'] * 100, 1)}%, S3 {f(v['S3'] * 100, 1)}%" for g, v in R33['gate_open_share'].items()) + '. '
      'Sleeve excess = daily sleeve P&L - (average exposure) x BTC daily return, %/yr; excess t = fixed-b HAC; sleeve MaxDD on the cumulated daily sleeve returns; account = V7ns + the sleeve on its idle cash (D-B3-3). '
      'Conditions: excess_ge, maxdd_30 (|MDD gated| <= 0.7 |MDD ungated|), excess_t_ge, cvar_better, cvar_p, cvar_t (account dCVaR). Pass at 85 USD at both fees in S1 and S2.')
    A('')
    def b33_table(R):
        A('| arm | account | fee | window | excess %/yr gated / ungated | excess t gated / ungated | sleeve MaxDD gated / ungated | exposure gated / ungated | account CVaR gated / ungated | account dCVaR (pts) | t | p | failed conditions |')
        A('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
        for arm, d in R['arms'].items():
            for cfg in ('85|f0', '85|f25', '1000|f0', '1000|f25'):
                for w in ('S1', 'S2', 'S3'):
                    c = d[cfg][w]; s = c['sleeve']
                    A(f"| {arm} | {cfg.split('|')[0]} | {cfg.split('|')[1]} | {w} | {f(s['g']['excess_pct_yr'], 2)} / {f(s['u']['excess_pct_yr'], 2)} | {f(s['g']['excess_t'])} / {f(s['u']['excess_t'])} | {f(s['g']['maxdd'], 1)} / {f(s['u']['maxdd'], 1)} | "
                      f"{f(s['g']['exposure'], 3)} / {f(s['u']['exposure'], 3)} | {f(c['a']['cvar5'], 2)} / {f(c['b']['cvar5'], 2)} | {f(c['dcvar']['est'] * 100, 3)} | {f(c['dcvar']['t'])} | {fp(c['dcvar']['p'])} | {cond_str(c['cond']) if w != 'S3' else '(S3)'} |")
        A('')
    A('**Fix round 1 (finding 1; these numbers supersede the registered B3.3 run).** The sleeve trades the V7ns path\'s idle cash; a day on which that path held no idle USD at the previous close (the core fully invested, or the first day) now means **no new sleeve entry** '
      '(crash-buy signal or ladder lot), in the gated arms and in the ungated benchmark alike. The registered simulators read 0 idle USD as \'no minimum check\', so the sleeve still entered on such days: those trades had account weight 0 (cash / value), '
      'but the sleeve-level excess, sleeve MaxDD and exposure included trades the account could not have paid for, and the ladder lots bought then changed which lots the ladder held later, on days with idle cash. Open positions and resting sells are not affected. The four arms were rerun with the registered code and seeds as 4 counted variant trials (D-B3-9).')
    A('')
    b33_table(R33)
    A('Hold (BTC) per window: ' + '; '.join(f"{w}: CAGR {f(R33['arms']['B3.3-crashbuy-A']['85|f0'][w]['sleeve']['hold']['cagr'], 1)}%, MaxDD {f(R33['arms']['B3.3-crashbuy-A']['85|f0'][w]['sleeve']['hold']['maxdd'], 1)}%" for w in ('S1', 'S2', 'S3')) + '.')
    A('')
    A('Idle cash of the V7ns path at the previous close (fix round 1): days with none (no entry) and days with some but below the minimum order of 2.6 (85 USD: max(10 USD, 0.00026 BTC x the previous close); 1,000 USD: 10 USD):')
    A('')
    A('| account, core fee | window | days | no idle cash | share | 0 < idle cash < minimum |')
    A('|---|---|---|---|---|---|')
    for k, d in FX['cash_stats'].items():
        for w, r in d.items(): A(f"| {k} | {w} | {r['days']} | {r['zero_or_missing']} | {f(r['share_zero'] * 100, 1)}% | {r['below_min_positive']} |")
    A('')
    ez = FX['entries_on_zero_cash_registered']
    A('Entries 2014-01-01..2026-12-08 (crash-buy trades / ladder lots bought), registered run -> fix round 1, and the registered run\'s closed trades / lots that were entered on a day without idle cash:')
    A('')
    A('| sleeve | gate | ' + ' | '.join(['85 f0', '85 f25', '1000 f0', '1000 f25']) + ' | registered closed entries on zero-cash days (85 f0 / 85 f25) |')
    A('|---|---|---|---|---|---|---|')
    for sl in ('crashbuy', 'ladder'):
        for g in ('none', 'A', 'B'):
            cells = [f"{R33reg['entries'][f'{c}|{sl}|{g}']} -> {R33['entries'][f'{c}|{sl}|{g}']}" for c in ('85|f0', '85|f25', '1000|f0', '1000|f25')]
            z0, z5 = ez[f'85|f0|{sl}|{g}'], ez[f'85|f25|{sl}|{g}']
            A(f"| {sl} | {g if g != 'none' else 'ungated'} | " + ' | '.join(cells) + f" | {z0['on_zero_cash']} of {z0['closed']} / {z5['on_zero_cash']} of {z5['closed']} |")
    A('')
    A("The verifier's note that the 2.6 minimum never binds in B3.3 holds for the crash-buy, whose order is the whole idle cash (no day has 0 < idle cash < minimum, table above; its 85 and 1,000 USD sleeves are identical). "
      "It does not hold for the ladder, whose lot is 1/5 of the idle cash: while the sleeve holds at least 1/5 of its budget in cash, a lot at 85 USD is refused when the idle cash is below 5 x the minimum (50 USD, or 5 x 0.00026 BTC x the price when that is larger), which is why the 85 USD ladder bought fewer lots than the 1,000 USD ladder in the registered run (1,055 against 1,122 ungated at 0% + 2 bp) and after the fix (429 against 536).")
    A('')
    l0 = R33['arms']['B3.3-ladder-A']['85|f0']['S1']['sleeve']['u']; l0r = R33reg['arms']['B3.3-ladder-A']['85|f0']['S1']['sleeve']['u']
    c0 = R33['arms']['B3.3-crashbuy-A']['85|f0']['S1']['sleeve']['u']; c0r = R33reg['arms']['B3.3-crashbuy-A']['85|f0']['S1']['sleeve']['u']
    A(f"What changed (descriptive): the ungated ladder's S1 excess at 85 USD and 0% + 2 bp fell from {f(l0r['excess_pct_yr'], 2)} to {f(l0['excess_pct_yr'], 2)} %/yr (excess t {f(l0r['excess_t'])} -> {f(l0['excess_t'])}) and its sleeve MaxDD went from {f(l0r['maxdd'], 1)}% to {f(l0['maxdd'], 1)}%: "
      f"most of the registered ladder's excess came from lots bought on days the core was fully invested, which the account could not fund. The ungated crash-buy's S1 excess fell from {f(c0r['excess_pct_yr'], 2)} to {f(c0['excess_pct_yr'], 2)} %/yr. "
      "The account-level Delta-CVaR of the crash-buy arms is almost unchanged (those trades had account weight 0), while the ladder's account numbers moved more, because a refused lot changes which lots the ladder holds later, on days with idle cash.")
    A('')
    A('**Registered run (superseded by fix round 1; kept for the record).** Same layout, with the minimum-order check skipped on days without idle cash:')
    A('')
    b33_table(R33reg)
    # ------------------------------------------------------------------ B3.4
    A('## B3.4 sizing_risk_drawdown-H6: sleeve risk controls')
    A('')
    A('Sleeve-level daily P&L (fraction of the sleeve), each window a separate run from flat (D-B3-4). CVaR cut = (CVaR arm - CVaR no stop) / |CVaR no stop| (bar >= 20%, with dCVaR p < 0.05 and t >= 3.8); P&L non-inferiority: the fixed-b 95% lower bound of mean(arm - no stop) >= -0.1 |mean(no stop)|.')
    A('')
    rt = R34['runs_test']
    A('Runs test (one-sided, fewer runs = clustered losses) on the no-stop trades, S1 + S2; the cooldown runs only where p < 0.10. The two-sided p is printed beside it (fix round 1, finding 4):')
    A('')
    A('| venue | cell | trades | losses | runs | expected | z | p (one-sided) | p (two-sided) | lag-1 autocorrelation | cooldown run | same decision two-sided |')
    A('|---|---|---|---|---|---|---|---|---|---|---|---|')
    rs = FX['runs_test_sides']
    for vn, d in rt.items():
        for k, r in d.items():
            A(f"| {vn} | {k} | {r['n']} | {r['losses']} | {r.get('runs', 'n/a')} | {f(r.get('expected'), 1)} | {f(r.get('z'))} | {fp(r['p_one'])} | {fp(r['p_two'])} | {f(r.get('ac1'), 3)} | {yn(r['p_one'] < .10)} | {yn(rs[f'{vn}|{k}']['same'])} |")
    A('')
    A("The PREREG does not say whether the runs test is one- or two-sided; the one-sided test (clustered losses, the cooldown's premise) was fixed before the run (D-B3-4). The two-sided p gives the same run / not-run decision in every cell (finding 4).")
    A('')
    A("**Re-entry after a delayed stop (fix round 1, finding 2; disclosed in D-B3-4, no rerun).** A stopped ladder lot becomes free and buys again the next minute if the price is still below its level, as a timed-out lot does in the frozen simulator. "
      "So the stopped ladder trades over and over: on Bitstamp S1 at 0% + 2 bp it closes 2,979 lots against 979 without the stop, of which only 366 are stops; most extra closes are +2% target sells of re-bought lots (the verifier's independent ladder simulation matches b34_sleeve_daily.csv to about 3e-11). "
      "This re-entry drives the 0.25% S1 cell (CVaR cut -103.6%). It decides nothing: the pass needs both sleeves, and the crash-buy delayed-stop cells fail on their own (CVaR cut -4.4% in S1 and +0.7% in S2 at 0% + 2 bp, against a 20% bar). "
      "The PREREG states no re-entry rule after a stop; a later PREREG should.")
    A('')
    A("**Bars, windows and the family loss (fix round 1, finding 3; disclosed, no change).** B3.4 ran on 1-minute Bitstamp bars, not the 5-minute bars the entry names, because the frozen L.6 rules are minute rules and L.11's power worlds used minutes; each window was run separately from flat; "
      "and B3.4's family loss d_t is sleeve-level, while 2.8 defines d_t on the account (B3.4 names no account). All three are deviations from the letter (D-B3-4, D-B3-5). The verdicts hold either way: dd_stop fails P&L non-inferiority in every cell by a wide margin (the stop fires in the first weeks of each window), "
      "the cooldown's CVaR cut on the crash-buy is 5.6% / 7.5% against a 20% bar, and the delayed stop fails as above.")
    A('')
    for vn in ('bitstamp', 'binance'):
        cells = R34['venues'][vn]['cells']
        A(f"**{vn.capitalize()}**" + (' (primary)' if vn == 'bitstamp' else ' (second venue, reported, no pass weight; windows 2017-08-17..2021-12-31, S2, S3 to 2026-11-30)') + ':')
        A('')
        A('| arm | sleeve | fee | window | mean P&L x1e4 arm / no stop | CVaR 5% arm / no stop (%) | CVaR cut | dCVaR t | p | NI lower bound x1e4 / margin x1e4 | worst DD arm / no stop (%) | trades arm / no stop | stops | dd stop day | failed conditions |')
        A('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
        for arm in ('delayed_stop', 'cooldown', 'dd_stop', 'invcap'):
            for sl in ('crashbuy', 'ladder'):
                for fk in ('f0', 'f25'):
                    for w in ('S1', 'S2', 'S3'):
                        c = cells.get(f'{w}|{fk}|{sl}|{arm}')
                        if c is None: continue
                        tr = c['trades']
                        A(f"| {arm if arm != 'invcap' else 'inventory cap (benchmark, report)'} | {sl} | {fk} | {w} | {f(c['a']['mean'] * 1e4, 3)} / {f(c['b']['mean'] * 1e4, 3)} | {f(c['a']['cvar5'], 3)} / {f(c['b']['cvar5'], 3)} | {f(c['cvar_cut'] * 100, 1)}% | {f(c['dcvar']['t'])} | {fp(c['dcvar']['p'])} | "
                          f"{f(c['ni']['lb'] * 1e4, 3)} / {f(c['ni']['margin'] * 1e4, 3)} | {f(c['worst_dd']['arm'], 1)} / {f(c['worst_dd']['nostop'], 1)} | {tr['arm']} / {tr['nostop']} | {tr['arm_stops']} | {tr['dd_day'] or '-'} | {cond_str(c['cond']) if w != 'S3' else '(S3)'} |")
        A('')
    # ------------------------------------------------------------------ family tests
    A('## Family tests')
    A('')
    for nm, F in (('F-SLEEVE', FS), ('F-RISK', FR)):
        A(f"**{nm}**" + (' (fix round 1: B3.3 cells fixed; the registered tests are summarized below the StepM list)' if nm == 'F-SLEEVE' else ' (unchanged; recomputed in fix round 1 with 0 differences)') + ' (' + fdr_txt + ').')
        A('')
        for w, r in F['windows'].items():
            nz = (nm == 'F-RISK' and w == 'S2' and noise(R32['arms']['B3.2-M0']['cex0']['S2']))
            A(f"- {w}: {len(r['cells'])} member cells of B3 on {r['days']} days ({r['first']}..{r['last']}); SPA consistent p {fp(r['spa']['p'])} (lower {fp(r['spa']['p_lower'])}, upper {fp(r['spa']['p_upper'])}); gate p < 0.10: {yn(r['spa']['p'] < .10)} (B3 members only; B4.2 and B8.2's guard have not run)"
              + (". **Rounding noise (finding 5):** the only member's S2 d_t is 0 up to floating-point rounding (the arm's S2 returns equal V7ns's within 4.4e-16 on every day), so this SPA p, the S2 IUT and Holm p below and the S2 StepM t are not evidence; read with d_t = 0 the S2 gate carries no evidence (p = 1). B3.2-M0's family status, 'not met', rests on S1 (p 0.7505)." if nz else '.'))
        A('')
        A('| arm | p (IUT over its cells) S1 / S2 | Holm within B3 S1 / S2 | Bonferroni over the planned family S1 / S2 | family status | DSR (S2, per required cell) | DSR >= 0.95 |')
        A('|---|---|---|---|---|---|---|')
        for a, o in F['arms'].items():
            ds = '; '.join(f"{k} {f(v['dsr'], 3)}" for k, v in o.get('dsr', {}).items())
            A(f"| {a} | {fp(o['S1']['p_iut'])} / {fp(o['S2']['p_iut'])} | {fp(o['S1']['holm_in_batch'])} / {fp(o['S2']['holm_in_batch'])} | {fp(o['S1']['bonf_planned'])} / {fp(o['S2']['bonf_planned'])} | {o['status']} | {ds} | {yn(o.get('dsr_ok'))} |")
        A('')
        pb = F['pbo']; A(f"PBO (CSCV, 16 blocks, S2): {f(pb.get('pbo'), 3) if pb.get('pbo') is not None else pb.get('note')}" + (f" over {pb['cells']} cells, {pb['days']} days ({pb['n_comb']} splits)" if pb.get('pbo') is not None else '') + f". DSR N = {F['dsr_N']['N']} (planned {F['dsr_N']['planned']}; register + BACKFILL {F['dsr_N']['register_plus_backfill']}).")
        A('')
        A('StepM (cross-check) per window, studentized t and step-down adjusted p:')
        A('')
        for w, r in F['windows'].items():
            A(f"- {w}: " + '; '.join(f"{k} t {f(v['t'])} p {fp(v['p_adj'])}" for k, v in r['stepm'].items()))
        A('')
        if nm == 'F-SLEEVE':
            A(f"Registered run (superseded for the B3.3 cells): SPA p S1 {fp(FSreg['windows']['S1']['spa']['p'])}, S2 {fp(FSreg['windows']['S2']['spa']['p'])}; B3.3 arm p (IUT) S1 / S2: " +
              '; '.join(f"{a} {fp(FSreg['arms'][a]['S1']['p_iut'])} / {fp(FSreg['arms'][a]['S2']['p_iut'])}" for a in R33['arms']) +
              f"; PBO {f(FSreg['pbo'].get('pbo'), 3)}; DSR N {FSreg['dsr_N']['N']} (register + BACKFILL {FSreg['dsr_N']['register_plus_backfill']} then). Every family status was 'not met' then and is 'not met' now. "
              f"The fix-round DSR N is {FS['dsr_N']['N']}: the register now also holds the 4 fix-round variants and the 4 registrations of the aborted first attempt (D-B3-9), so the DSR values above are slightly lower than the registered ones (e.g. B3.4-dd_stop ladder|f0 {f(FSreg['arms']['B3.4-dd_stop']['dsr']['ladder|f0']['dsr'], 3)} -> {f(FS['arms']['B3.4-dd_stop']['dsr']['ladder|f0']['dsr'], 3)}).")
            A('')
    # ------------------------------------------------------------------ S3
    A('## S3 (kill-only) and contamination')
    A('')
    A(f"S3 = 2025-12-09..2026-12-08 is in-sample for every question (opened more than 10 times); B3 read it and counted one vault_open in the registered run and one more in fix round 1 (B3.3's S3 numbers were recomputed). Every S3 number above is kill-only and is printed beside the {cd_txt}. The S3 kill applies only to arms whose S1 and S2 rules were met; no B3 arm reached it.")
    A('')
    # ------------------------------------------------------------------ consequences and observations
    A('## Consequences (2.12)')
    A('')
    A('- **B3.1 (all four gate arms failed):** v7z remains the reference; the Amber/Red gate on range-bid buys is recorded [N]. No shadow family v7g is created, so D5b has no B3 family to plan.')
    A('- **B3.2-M0 failed; B3.2-Mstar not run:** the core partial cut on Red is recorded [N]; no variant is retried in V0.11.')
    A('- **B3.3 (all four arms failed, in the registered run and in fix round 1):** recorded; no gate is added to the sleeves\' shadow configuration.')
    A('- **B3.4 (all three arms failed):** recorded; no control is added to the sleeves\' shadow configuration or to the V0.11 money-rule candidate list.')
    A('- No result of B3 creates a shadow family, a weight-0 source, a guard default or an owner proposal.')
    A('')
    A('## Observations (descriptive; they decide nothing)')
    A('')
    g1 = R31['arms']['B3.1-G1-M0']['85|cex0']
    A(f"- B3.1 G1 lowered tail risk against V7ns in both windows (Delta-CVaR +{f(g1['S1']['dcvar']['est'] * 100, 3)} pts in S1, +{f(g1['S2']['dcvar']['est'] * 100, 3)} in S2) but below the t >= 3.8 hurdle, at a CAGR cost of {f(g1['S1']['b']['cagr'] - g1['S1']['a']['cagr'], 1)} points in S1 and {f(g1['S2']['b']['cagr'] - g1['S2']['a']['cagr'], 1)} in S2 (the non-inferiority margin is 1 point), and v7z, which drops the range bid altogether, had a better (less negative) CVaR than every gate arm in S1 and S2.")
    A("- B3.1 in S3: G1's S3 CAGR is about 19 points below V7ns's almost entirely because of 2026-02-05/06: V7ns's range bid filled near the crash low on 02-05 and gained 14.8% on 02-06, while the paused arm stayed out. S3 is kill-only and no arm reached it.")
    p2 = R32['precision']['S2']
    A(f"- B3.2: M0 was Red for P(F30) on {R32['precision']['S1']['red_origins']} scored origins in S1' and {p2['red_origins']} in S2; S2's precision of 1.000 rests on that single origin, after which V7ns was not long, so the cut never acted in S2: the arm's S2 returns equal V7ns's to rounding (Delta-CVaR 0, its t and p are noise; fix round 1).")
    A('- B3.4 ladder: the frozen ladder buys lots of a fixed 1/5 of its starting budget, so a ladder whose equity has fallen carries more exposure relative to its equity. The delayed stop at 0.25% sells and re-buys lots (2,965 trades against 979 in S1), its equity stays near 1.0 instead of growing to about 3.8, and on 2020-03-12 it lost 34.7% of its equity against 8.8% without the stop; this is why its S1 CVaR is about twice the no-stop CVaR at 0.25% while it is unchanged at 0%.')
    A('- B3.4 drawdown stop: in every window the 5% stop fired early (S1: crash-buy 2014-02-10, ladder 2014-01-07; S2: January 2022 for three of the four cells, the crash-buy at 0% + 2 bp on 2022-09-13), after which the sleeve was flat for the rest of the window; its large CVaR cut is the CVaR of an idle sleeve, and it fails the P&L non-inferiority bound in every cell.')
    A(f"- B3.3 after fix round 1: refusing entries on days without idle cash removed {R33reg['entries']['85|f0|ladder|none'] - R33['entries']['85|f0|ladder|none']} of {R33reg['entries']['85|f0|ladder|none']} ungated ladder lots and {R33reg['entries']['85|f0|crashbuy|none'] - R33['entries']['85|f0|crashbuy|none']} of {R33reg['entries']['85|f0|crashbuy|none']} ungated crash-buy trades at 85 USD, 0% + 2 bp, and with them most of the ladder's measured excess (see the B3.3 section): the sleeves' registered sleeve-level edge leaned on trades placed while the core held no cash. Gate B (200-day mean) still cuts the crash-buy's sleeve drawdown most (S1 sleeve MaxDD -8.0% against -22.3% ungated at 0% + 2 bp) but at a lower excess at 0% + 2 bp, and no B3.3 arm comes near the account t >= 3.8.")
    A(f"- PBO over B3's {FS['pbo'].get('cells')} F-SLEEVE cells is {f(FS['pbo'].get('pbo'), 3)} (fix round 1; registered {f(FSreg['pbo'].get('pbo'), 3)}) because the drawdown-stop cells (a stopped sleeve has no downside, so d_t >= 0 on every day) are the in-sample best and stay best out of sample; it decides nothing here, since no arm met its own conditions.")
    A('- B3.4 cooldown: the crash-buy\'s win/loss sequence on Bitstamp is clustered (one-sided runs-test p 0.029 at 0% + 2 bp, 0.006 at 0.25%), so the cooldown ran there; it changed the crash-buy\'s S1 CVaR by 5.6% / 7.5% (far from the 20% bar) and not at all in S2. On Binance the same test shows no clustering. The no-stop ladder never closes a losing lot, so the cooldown cannot act on it and was not run.')
    A('')
    # ------------------------------------------------------------------ deviations
    A('## Deviations and interpretations (2.14)')
    A('')
    for k, t in DEVIATIONS:
        A(f'- **{k}** {t}')
    A('')
    # ------------------------------------------------------------------ trial records
    A('## Trial records (2.9)')
    A('')
    rows = [json.loads(x) for x in open(os.path.join(lib.OUT, 'trials.jsonl')) if x.strip()]
    keys = set(J['keys'].values()) | {J['key_infra']}
    import b3_fix1_aborted as AB
    kfix = set(FX['keys_fix'].values()) | set(AB.ABORTED.values())
    sel = [r for r in rows if r.get('key', '').split('|rerun')[0] in keys or r.get('key', '').startswith('earlier|Mstar') or r.get('key') == 'vault_open|research_V0.11|B3']
    self_ = [r for r in rows if r.get('key', '').split('|rerun')[0] in kfix or r.get('key') == 'vault_open|research_V0.11|B3 fix round 1']
    n_reg = len(sel); sel = sel + self_
    A(f"{len(sel)} lines appended to out/trials.jsonl by this batch ({n_reg} by the registered run, {len(self_)} by fix round 1: 4 variant registrations of the aborted first attempt and their 'archived' lines, "
      "4 variant registrations of the fix run with their 'ran' and 'failed' lines, one vault_open), written through trials.Trials as research_V0.06/r_v006.py::count_vault:")
    A('')
    A('| kind | family | name | status | sr | n | key (first 16) | note |')
    A('|---|---|---|---|---|---|---|---|')
    for r in sel:
        A(f"| {r['kind']} | {r['family']} | {r['name'][:90]} | {r['status']} | {r.get('sr', '')} | {r.get('n', '')} | {r['key'][:16]} | {(r.get('note') or '')[:120]} |")
    A('')
    A('## Files')
    A('')
    A('- research_V0.11/b3_sleeves.py (registered run, unchanged), b3_fix1.py (fix round 1), b3_fix1_aborted.py (status lines for the aborted first fix attempt), b3_report.py (this report)')
    A('- out/m0.sha256, out/mstar.sha256; out/B3/: m0_daily.csv, mstar_daily.csv, B3.json (every registered number; its fix_round_1 key summarizes fix round 1), B3_fix1.json (every fix-round number and check), RESULTS_B3.md, b31_daily_returns.csv, b32_daily_returns.csv, '
      'b33_sleeve_daily.csv (registered B3.3, superseded), b33_sleeve_daily_fix1.csv (fix round 1), b34_sleeve_daily.csv, run_log.txt (both runs)')
    open(os.path.join(OUTD, 'RESULTS_B3.md'), 'w').write('\n'.join(L) + '\n')
    print('written', os.path.join(OUTD, 'RESULTS_B3.md'), len(L), 'lines')

DEVIATIONS = [
    ('D-B3-1 B3.1 configuration and path.', "The pass is decided on 85 USD cex0 (2.6: 85 USD primary, 0% measured fee); 85 USD cex25 and 1,000 USD at both fees are reported. One engine path per configuration from 2014-01-01 (the entry's data line), so at 85 USD the account has grown far above 85 USD by S2 and the price-dependent minimum rarely binds there (as the L.5 benchmarks, D-L18). The gate cannot add range-bid orders; the arm's ledger rows are compared with V7ns's and the cex25 condition would be added if the arm traded more (2.6)."),
    ('D-B3-2 B3.2 reading.', "'Walk-forward from 2018' is read as arm and benchmarks starting at 2018-01-01 with 85 USD; precision (i) is the share of Red origins whose next day (the day the cut is in force) is an F30 crash-window day in the crash note's break-even definition (from which p* = 0.48 and the 0.33 base were computed), on origins up to window end - 30 days (2.3); the share of Red origins with F30_t = 1 is printed beside it. The precision condition is required in S1' and S2 (stricter reading)."),
    ('D-B3-3 B3.3 account construction.', "No entry fixes how a sleeve sits in the account. The sleeve trades the V7ns path's idle cash: account return = V7ns return + (cash / value at the previous close) x sleeve return, i.e. the sleeve is re-sized to the idle cash each day and does not compete with the core's or the range bid's orders (an approximation; the core path itself is unchanged). The minimum order of 2.6 is checked against the previous day's idle USD (crash-buy: the whole idle cash; ladder: the lot's 1/5 share); since fix round 1 a day without idle USD (or without a previous close, the first day) means no new sleeve entry, as the account could not fund it (the registered run skipped the check on such days: D-B3-9). Sleeve-level metrics (excess, sleeve MaxDD, exposure) are therefore those of a sleeve that enters only when the account has idle cash; between entries it is still re-sized daily to the idle cash at account level (weight 0 on days without cash). Gate A reads V7ns's daily target (days.target > 0, decided at the day's first bar from the previous close); gate B the previous engine close against its 200-day mean. The 'max drawdown' condition is applied to the sleeve's own cumulated daily returns (the metric list names sleeve excess, max drawdown and, separately, account CVaR). The pass is decided at 85 USD (primary); 1,000 USD is reported."),
    ('D-B3-4 B3.4 minutes, windows, stop definitions (deviation from the letter).', "The entry names 'Bitstamp 5-minute bars' and 'sleeve rules frozen (L.6)'; the L.6 rules are minute rules, so every B3.4 sleeve runs on Bitstamp 1-minute bars (as L.11's power worlds), a deviation from the 5-minute bars of the entry. Each window is a separate run from flat, a choice the entry does not make (the drawdown stop's no-auto-restart acts within a window). The delayed stop's sigma-hat is the BTC daily sigma-hat of 2.5 (EWMA before 2017-12-31, har5_cal_bc after) in force at entry, as a fraction of the position; a stopped ladder lot is free to re-buy (the next minute, if the price is still below its level), as a timed-out lot in the frozen simulator; the PREREG states no re-entry rule after a stop, and this choice makes the stopped ladder trade over and over (Bitstamp S1, 0% + 2 bp: 2,979 closed lots against 979 without the stop, 366 of them stops; fix round 1, finding 2); a later PREREG should state the rule. The cooldown's runs test is one-sided (clustered losses) per sleeve x fee cell on the S1 + S2 no-stop trades; the no-stop ladder only exits at its +2% target, so it has no losing trade and cannot show clustering (p = 1). The inventory-cap benchmark, which the PREREG names without a size, is fixed at 3 of the ladder's 5 lots (report only; the crash-buy holds one position at a time, so its cap is the no-stop rule). The CVaR-cut condition follows L.11's operationalization (point cut >= 20% plus p < 0.05 and t >= 3.8 on Delta-CVaR against 0). Binance BTCUSDT minutes are reported as the second venue without pass weight."),
    ('D-B3-5 Partial families.', "F-SLEEVE has 16 planned arms; B4.2 and B8.2's guard run later. As in D-B7-7, an arm's family condition is 'met' only if Bonferroni over the 16 planned arms is < 0.05 (an upper bound of the final Holm p) and the SPA gate over B3's cells is < 0.10, 'not met' if Holm among B3's own arms is >= 0.05 (a lower bound), else 'pending'. An arm's p is the largest p of the cells its pass needs (intersection-union: windows, fees, sleeves). SPA, StepM and PBO run over B3's member cells only; B3.4's d_t is sleeve-level (the sleeve's daily P&L as a fraction of the sleeve), a deviation from 2.8, which defines d_t on the account return: B3.4 names no account (fix round 1, finding 3); PBO therefore mixes account-level (B3.1, B3.3) and sleeve-level (B3.4) cells, which share the family's one loss form d_t. F-RISK has only B3.2-M0 here: its PBO needs 4 arms and is pending B4. DSR N = max(the planned count, F-SLEEVE 27 / F-RISK 77, the register's count + BACKFILL), var_sr = the variance of the per-day Sharpe ratios of B3's member cells in S2 (floored at 1/n); every required cell needs DSR >= 0.95."),
    ('D-B3-6 Models.', "M0 and M* are built with B1's own functions and asserted equal to B1's published panel; the base rate counts every registry origin from 2011-08-18 whose 7- or 30-day horizon had closed (label closure, 2.3); a day without a probability or base rate is not gated. The models were built and hashed (out/m0.sha256, out/mstar.sha256) after the batch's infrastructure key was registered and before any arm was registered or run."),
    ('D-B3-7 Development.', "The simulators and statistics were developed on synthetic minutes and synthetic engine paths with throw-away registers (2.13). On real data only neutral-hook runs were made before the registered run: the hooked engine with an all-green mask and with a unit target multiplier reproduced the L.5 V7ns benchmark exactly (max relative difference 0), an all-red mask reproduced v7z exactly, the generalized sleeve simulators reproduced lib_engine's sim_tp and sim_ladder exactly with every option neutral, and the model inputs reproduced out/B1/btc_layer0_flags.csv exactly; no arm outcome was computed or printed before the run."),
    ('D-B3-8 Post-run checks (no change, no rerun).', "After the registered run two surprising cells were inspected for a simulator bug before this report was written: the 0.25% ladder delayed stop (S1 CVaR about twice the no-stop CVaR) and G1's S3 CAGR gap. Both are explained by the data and the frozen rules (the fixed 1/5-of-budget ladder lot; the 2026-02-05/06 range-bid fill and bounce; see Observations). Nothing was changed and nothing was rerun for them (the fix round, D-B3-9, came from the verifier's finding 1). The batch downloaded nothing (every input is on disk)."),
    ('D-B3-9 Fix round 1: B3.3 zero idle cash (a bug that changes results; 2.14).', "In the registered simulators the minimum-order test was 'capu > 0 and capu < minimum', so a day with 0 idle USD on the V7ns path skipped the test and the sleeve entered (finding 1). Fix: such days (and the first day, without a previous close) are passed to the unchanged simulators as 1e-300 USD, so the registered test refuses the entry; positive idle cash is passed unchanged and every minute of 2014-01-01..2026-12-08 was asserted to map to a V7ns day. All four B3.3 arms and their ungated benchmarks were rerun with the registered code path and seeds (b3_sleeves.run_b33) as 4 counted F-SLEEVE variant trials, registered before anything was computed; the F-SLEEVE family tests and every verdict were recomputed from the fixed cells; B3.3's S3 numbers were recomputed, so one more vault_open was counted. B3.1, B3.2, B3.4, F-RISK and the unfixed B3.3 were recomputed by the same code path and compared with B3.json leaf by leaf (0 differences); the registered F-SLEEVE tests reproduce except DSR, whose N rose from 27 to 30 with the register count. The first attempt of the fix run stopped at the fix script's own model-hash check before computing any arm (the check compared None with the registered hashes, because b3_sleeves.freeze_models(write=False) returns no hash; the models were identical); the check was corrected and the run repeated under new keys. The aborted attempt's 4 registrations stay counted (they raise N; b3_fix1_aborted.py marks them archived). The fixed numbers supersede the registered B3.3 numbers, which are kept in the B3.3 section."),
    ('D-B3-10 Runs test sidedness.', "The PREREG does not say whether the cooldown's runs test is one- or two-sided; the one-sided test (fewer runs than independence implies: clustered losses, the cooldown's premise) was fixed before the run. The two-sided p is printed beside it and gives the same run / not-run decision in every cell (finding 4)."),
    ('D-B3-11 B3.2 against v7z.', "2.5 says every F-RISK arm is 'also run on and reported against v7z'. B3.2 uses the reading 'reported against v7z': the V7ns-based arm is compared with v7z; the cut is not also applied on the v7z engine. Not rerun, because B3.2-M0 fails precision in S1' (a model property independent of the engine). B4 should state which reading it uses (finding 6)."),
    ('D-B3-12 Rounding noise.', "A Delta-CVaR with |est| < 1e-12 (fraction units) is treated as exactly 0 and its t and p as floating-point noise (they come from a studentized difference of about 1e-17): B3.2 in S2 and S3 at both fees (the arm's returns equal V7ns's within 4.4e-16 on every day) and B3.1 G2-M0 and G2-M* in S3. Such cells are marked 'noise'; the registered numbers and condition flags are kept beside the reading (finding 5). No verdict depends on it."),
]

if __name__ == '__main__': main()
