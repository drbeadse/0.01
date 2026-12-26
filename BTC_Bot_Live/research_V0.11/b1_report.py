"""research_V0.11 batch B1: renders out/B1/RESULTS_B1.md from out/B1/B1.json, the register (out/trials.jsonl) and the D6 outputs.
Reads no outcome data itself; changes no result."""
import os, sys, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib

OUTD = os.path.join(lib.OUT, 'B1')

def f(x, d=4, sign=False):
    if x is None: return 'n/a'
    if isinstance(x, bool): return 'yes' if x else 'no'
    if isinstance(x, (int,)) and not isinstance(x, bool): return f'{x:,}'
    try:
        return (f'{x:+.{d}f}' if sign else f'{x:.{d}f}')
    except Exception: return str(x)

def ci(c, d=4): return f'[{f(c[0], d)}, {f(c[1], d)}]' if c else 'n/a'

def pv(p):
    if p is None: return 'n/a'
    return f'{p:.4f}' if p >= 1e-4 else f'{p:.1e}'

def yn(b): return 'yes' if b else 'no'

def s3_text(arm, v, J):
    """the S3 kill (2.3) applies only to an arm whose rule was met; for the others S3 is reported in its section"""
    if not v['rule_met']: return 'not reached (rule not met)'
    if arm.startswith('B1.4'):
        s3 = J['R14'][arm].get('s3', {})
        if not s3.get('n_origins'): return 'S3 kill not applicable (no scored post-trigger origin in S3)'
        r3 = s3['ratio']['est']
        if r3 < 1: return f'same side (S3 O/E {r3:.3f})'
        se = s3['ratio']['se']
        tail = f'more than 1 SE: contradicted in S3' if se and (r3 - 1) > se else ('SE not estimable: one cluster' if not se else 'within 1 SE')
        sc = s3.get('scored_trigger_days')
        if sc is not None and len(sc) == 1 and not se: tail = 'SE not estimable'
        cl = (f"{s3['triggers']} trigger days in S3, scored post-trigger origins only after {', '.join(sc)} (one cluster)" if sc is not None and len(sc) == 1
              else f"{s3['triggers']} triggers, {s3['ratio']['clusters']} scored cluster(s)")
        return f"**killed**: S3 O/E {r3:.3f} (O {s3['O']:.0f}, E {s3['E']:.1f}; {cl}; {tail})"
    return v.get('s3', 'n/a')

def render(path_json=None, extra_sections=None):
    J = json.load(open(path_json or os.path.join(OUTD, 'B1.json')))
    D6f = json.load(open(os.path.join(lib.OUT, 'D6', 'program_fdr.json')))
    D6c = json.load(open(os.path.join(lib.OUT, 'D6', 'contamination_discount.json')))
    fdr = f"program FDR (D6.4, gate as written, Holm primary) {D6f['gate_as_written']['FDR']:.3f}, FWER {D6f['gate_as_written']['FWER']:.3f}"
    disc = f"D6.3 contamination discount: an S3 t below {D6c['best_t_null_q95']:.2f} (K = {D6c['K']}; {D6c['dedup_best_t_q95']:.2f} at K = {D6c['dedup_K']}) is consistent with selection noise"
    V, R11, R12, R13, R14, H, P = J['V'], J['R11'], J['R12'], J['R13'], J['R14'], J['H'], J['power']
    L = []; w = L.append
    w('# RESULTS_B1: batch B1, crash model: price/vol and implied-vol layers (research_V0.11)')
    w('')
    w(f"PREREG.md SHA-256 {J['prereg_sha256']} (unchanged; out/prereg.sha256; checked before and after the run). Run {J.get('run_started', '')} to {J.get('run_ended', '')} UTC, "
      f"{round(J['elapsed_s'] / 60, 1)} minutes, one process. Code: b1_crash.py (run), b1_report.py (this file); lib.py, lib_stats.py, lib_engine.py of batch L (not edited). "
      f"Code SHA-256 (first 12 hex): " + ', '.join(f'{k} {v[:12]}' for k, v in J['code_sha256'].items()) + '.')
    w('')
    fr = J.get('fix_round_1')
    if fr:
        try: mins = round((time.mktime(time.strptime(fr['run_ended'], '%Y-%m-%dT%H:%M:%SZ')) - time.mktime(time.strptime(fr['run_started'], '%Y-%m-%dT%H:%M:%SZ'))) / 60, 1)
        except Exception: mins = round(fr['elapsed_s'] / 60, 1)
        w(f"**Fix round 1** (adversarial verification; Verification log below): {fr.get('run_started', fr['when'])} to {fr.get('run_ended', fr['when'])} UTC, `python3 b1_crash.py fix1`, "
          f"{mins} minutes, one process. lib.split_assets split TRXUSDT at 2024-12-03 without a gap (D-B1-16); B1.1 (both arms) and B1.4 (all four arms) "
          'were rerun with the corrected copy split_assets_b1 as counted variant trials (2.9, 2.14), with one more vault_open; B1.2 and B1.3 have no alt input and are carried '
          f"from the registered run. Every number without an alt input was asserted identical to the registered run ({fr['identity_differences']} differences). No verdict changed. "
          'The tables below are the fix-round numbers; the registered run is kept in out/B1/B1_registered_run.json and compared in the section "Fix round 1: changes against the registered run". '
          f"PREREG.md SHA-256 before and after the fix round: {fr['prereg_sha256'][:16]}... / {fr['prereg_sha256_after'][:16]}... (unchanged). Fix-round code SHA-256 (first 12 hex): "
          + ', '.join(f'{k} {v[:12]}' for k, v in fr['code_sha256'].items()) + '.')
        w('')
    w('Family F-CRASH. Holm over the batch\'s pooled tests (8 arms: B1.1, B1.2, B1.4; the 6 pooled traditional arms printed beside). '
      f'Every family verdict is printed with the {fdr}. The registry stays on the engine close (L.1 failed; coordinator decision D-L19): '
      'every BTC crash result below prints the registry\'s borderline set (+-0.25% of a threshold) beside it.')
    w('')
    # ------------------------------------------------------------------ verdict table
    w('## Verdict')
    w('')
    w('| arm | hypothesis | label (power table) | power at delta* | rule met | S3 | status | key numbers |')
    w('|---|---|---|---|---|---|---|---|')
    hyp = {a: h for a, e, h in [('B1.1-F3F4', 'B1.1', 'crash_tail_model-H1'), ('B1.1-F4b', 'B1.1', 'crash_tail_model-H1'), ('B1.2-bottom', 'B1.2', 'crash_tail_model-H2'),
                                ('B1.2-top', 'B1.2', 'crash_tail_model-H2'), ('B1.3', 'B1.3', 'crash_tail_model-H8'), ('B1.4-drop3sd-E7', 'B1.4', 'crash_tail_model-H5'),
                                ('B1.4-drop3sd-E30', 'B1.4', 'crash_tail_model-H5'), ('B1.4-oiflush-E7', 'B1.4', 'crash_tail_model-H5'), ('B1.4-oiflush-E30', 'B1.4', 'crash_tail_model-H5')]}
    for arm in hyp:
        v = V[arm]; pw = P.get(arm, {})
        if arm.startswith('B1.1'):
            o = R11[arm]; d = o['pooled']['delta']
            kn = (f"pooled dLS {f(d['est'], 5, True)} (95% CI {ci(d['ci95'], 5)}, p {pv(d['p_two'])}, Holm-8 p {pv(v['holm8_p'])}); "
                  f"crash - mirror {f(o['pooled']['crash_minus_mirror']['est'], 5, True)}; BTC S1 {f(o['btc']['S1']['delta']['est'], 5, True)}, S2 {f(o['btc']['S2']['delta']['est'], 5, True)}; "
                  f"alts {f(o['alts']['delta']['est'], 5, True) if o['alts'].get('n_blocks') else 'n/a'}; {v['calibration']}")
        elif arm.startswith('B1.2'):
            o = R12[arm]; po = o['pooled']; dv = o['dvol'].get('S1+S2', {})
            kn = (f"sign found {'+' if po['sign'] > 0 else '-'}; pooled dLS at that sign {f(po['found_delta'], 5, True)}; two-sided p {pv(po['p_two'])}, Holm-8 p {pv(v['holm8_p'])}; "
                  f"DVOL S1+S2 dLS {f(dv['delta']['est'], 5, True) if dv.get('n_blocks') else 'n/a'}")
        elif arm == 'B1.3':
            c = v['conditions']; r = v['raw_meets']
            kn = f"recalibrated: BTC cells meeting {c['btc_cells_meet']}/16, decades {f(c['decade_share'], 2)}; raw: {r['btc_cells_meet']}/16, decades {f(r['decade_share'], 2)}"
        else:
            o = R14[arm]['pooled']
            kn = (f"{v['category']}; O/E {f(o['ratio']['est'], 3)} (O {f(o['O'], 0)}, E {f(o['E'], 1)}; 95% CI {ci(o['ratio']['ci95'], 3)}; p {pv(o['p_two'])}, Holm-8 p {pv(v['holm8_p'])})"
                  if o.get('n_origins') else v['category'])
        w(f"| {arm} | {hyp[arm]} | {pw.get('label')} | {f(pw.get('power'), 3)} | {yn(v['rule_met'])} | {s3_text(arm, v, J)} | **{v['status']}** | {kn} |")
    w('')
    w(f'{fdr[0].upper() + fdr[1:]} (out/D6/program_fdr.json), printed beside every family verdict; D6.4\'s tighter gate does not apply.')
    w('')
    if extra_sections and 'verdict_notes' in extra_sections:
        for x in extra_sections['verdict_notes']: w(x)
        w('')
    # ------------------------------------------------------------------ family tests
    w('## Family tests (F-CRASH)')
    w('')
    w('Holm over the batch\'s pooled tests (2.8; B1 shared). p = two-sided cluster-bootstrap p (B1.2: 2 min(p+, p-); B1.4: max of the bootstrap and exact Poisson p).')
    w('')
    w('| arm | p | Holm-8 adjusted | Holm-6 adjusted (pooled traditional only) |')
    w('|---|---|---|---|')
    for a in H['holm8']:
        w(f"| {a} | {pv(H['raw_p'][a])} | {pv(H['holm8'][a])} | {pv(H['holm6'].get(a)) if a in H['holm6'] else '(not in the 6)'} |")
    w('')
    w('BTC members of F-CRASH in B1 (mean dLS vs Layer 0; B1.1 on the standard windows, B1.2 on the DVOL windows at the pooled sign). Holm is primary (D6.2), '
      'StepM the cross-check. No B1 pass uses this test (the BTC conditions of B1 are sign and calibration kill-only conditions); B2 runs the joint test over the '
      'BTC members of B1 and B2 from out/B1/btc_dlogscore_series.csv.')
    w('')
    w('| window | member | one-sided p | Holm (B1 members) | StepM t | StepM adjusted p |')
    w('|---|---|---|---|---|---|')
    for win, o in J['fam'].items():
        for m in o['members']:
            sm = (o['stepm'] or {}).get(m, {})
            w(f"| {win} | {m} | {pv(o['p_one'][m])} | {pv(o['holm'][m])} | {f(sm.get('t'), 2)} | {pv(sm.get('p_adj'))} |")
    w('')
    # ------------------------------------------------------------------ B1.1
    w('## B1.1 crash_tail_model-H1: price-and-vol fragility layer (F3 + F4; F4b)')
    w('')
    w('Layer 0 for E30 = expanding base rate x (sigma-hat / trailing-year sigma); arm = logit P0 + 0.4 x active flags. Non-overlapping E30 blocks '
      '(21 rows for NASDAQ, Nikkei, Brent; 30 days for BTC and the alts). dLS = mean log-score difference (arm - Layer 0) per block; CI = date-cluster bootstrap '
      '(5,000 draws). Pass: (i) pooled dLS > 0 with Holm-8 p < 0.05; (ii) crash dLS - mirror dLS > 0 (95% CI excludes 0); (iii) BTC dLS > 0 in S1 and S2 with the '
      'reliability slope in [0.7, 1.3] and its 90% CI covering 1; (iv) alt block dLS > 0; S3 kill; placebo check for survivors.')
    w('')
    for arm in ('B1.1-F3F4', 'B1.1-F4b'):
        o = R11[arm]; v = V[arm]; po = o['pooled']; d = po['delta']
        w(f'### {arm}')
        w('')
        w('| sample | blocks | events (episodes) | flag active | dLS | 95% CI | two-sided p | Brier skill | clusters |')
        w('|---|---|---|---|---|---|---|---|---|')
        w(f"| pooled NASDAQ + Nikkei + Brent ({po['span'][0]}..{po['span'][1]}) | {po['n_blocks']} | {po['events']} ({po['episodes']}) | {f(po['active_share'], 3)} | {f(d['est'], 5, True)} | {ci(d['ci95'], 5)} | {pv(d['p_two'])} | {f(po['brier_skill'], 4, True)} | {d['clusters']} |")
        for a, x in po.get('by_asset', {}).items():
            w(f"| . {a} | {x['n']} | {x['events']} | | {f(x['delta'], 5, True)} | | | | |")
        al = o['alts']
        if al.get('n_blocks'):
            w(f"| alt block ({al['span'][0]}..{al['span'][1]}; {', '.join(al['assets'])}) | {al['n_blocks']} | {al['events']} ({al['episodes']}) | {f(al['active_share'], 3)} | {f(al['delta']['est'], 5, True)} | {ci(al['delta']['ci95'], 5)} | {pv(al['delta']['p_two'])} | {f(al['brier_skill'], 4, True)} | {al['delta']['clusters']} |")
        for win in ('S0', 'S1', 'S2', 'S3'):
            b = o['btc'][win]
            if not b.get('n_blocks'): w(f'| BTC {win} | 0 | | | | | | | |'); continue
            tag = ' (S3, kill-only; ' + disc + ')' if win == 'S3' else (' (S0, reported)' if win == 'S0' else '')
            w(f"| BTC {win}{tag} | {b['n_blocks']} | {b['events']} ({b['episodes']}) | {f(b['active_share'], 3)} | {f(b['delta']['est'], 5, True)} | {ci(b['delta']['ci95'], 5)} | {pv(b['delta']['p_two'])} | {f(b['brier_skill'], 4, True)} | {b['delta']['clusters']} |")
        w('')
        cm = po['crash_minus_mirror']
        w(f"- (i) pooled: dLS {f(d['est'], 5, True)}, t {f(d['t'], 2)}, Holm-8 p {pv(v['holm8_p'])} -> {'met' if v['conditions']['i_pooled'] else 'not met'}.")
        w(f"- (ii) mirror (+1.5 sigma run-up within 30 days, {po['mirror_events']} mirror events): mirror dLS {f(po['mirror_delta'], 5, True)}; crash - mirror {f(cm['est'], 5, True)} (95% CI {ci(cm['ci95'], 5)}) -> {'met' if v['conditions']['ii_mirror'] else 'not met'}.")
        for win in ('S1', 'S2'):
            c = o['btc'][win].get('calib', {})
            if c.get('ok'):
                w(f"- (iii) BTC {win}: dLS {f(o['btc'][win]['delta']['est'], 5, True)}; reliability slope {f(c['slope'], 3)} (90% CI {ci(c['ci90'], 3)}), obs/pred {f(c['obs_pred'], 3)}; point in [0.7, 1.3] {yn(c['point_ok'])}, CI covers 1 {yn(c['ci_covers_1'])}, established {yn(c['established'])}.")
            else:
                w(f"- (iii) BTC {win}: dLS {f(o['btc'][win].get('delta', {}).get('est'), 5, True)}; reliability slope not estimable ({c.get('reason')}; {c.get('events')} events in {c.get('n')} blocks).")
        w(f"  (iii) {'met' if v['conditions']['iii_btc'] else 'not met'} (sign only: {'met' if v['conditions']['iii_btc_sign_only'] else 'not met'}); {v['calibration']}.")
        w(f"- (iv) alt block: {'met' if v['conditions']['iv_alts'] else 'not met'}. S3: {s3_text(arm, v, J)} (BTC S3 dLS {f(o['btc']['S3'].get('delta', {}).get('est'), 5, True)}). Placebo (200 shifts of the flags by 30-365 days): real {f(o['placebo']['real'], 5, True)}, placebo 95th percentile {f(o['placebo']['q95'], 5, True)}, mean {f(o['placebo']['mean'], 5, True)} -> {'exceeds' if o['placebo']['exceeds'] else 'does not exceed'} (a kill check for survivors only).")
        w(f"- Pooled reliability slope (secondary): {f(po.get('calib', {}).get('slope'), 3)} (90% CI {ci(po.get('calib', {}).get('ci90'), 3)}), obs/pred {f(po.get('calib', {}).get('obs_pred'), 3)}.")
        for win in ('S1', 'S2', 'S3'):
            b = o['btc'][win].get('borderline')
            if b: w(f"- Borderline set, BTC {win} (E30 origins within +-0.25% of the threshold): {len(b['window_set'])} in the window ({', '.join(b['window_set']) or 'none'}); scored blocks on a borderline origin: {b['n']} ({', '.join(b['dates']) or 'none'}); dLS with their event flags flipped: {f(b['delta_flipped'], 5, True)}.")
        w(f"- **Verdict: {v['status']}** ({'rule met' if v['rule_met'] else 'rule not met'}; label {v['label']}). {fdr}.")
        w('')
    # ------------------------------------------------------------------ B1.2
    w('## B1.2 crash_tail_model-H2: implied-vol / VRP layer, two-sided')
    w('')
    w('VRP = IV / 100 - sigma-hat x sqrt(A) (A = 252 for VIX-SP500, VXN-NASDAQ, OVX-Brent (cross-benchmark); 365 for BTC with DVOL or BVOL). Flags: VRP in its expanding '
      'bottom (stress) or top (complacency) decile, lagged one row, active after 365 days of VRP history. The sign is not assumed: dLS of logit P0 + 0.4 x flag (+) and of '
      'logit P0 - 0.4 x flag (-); p = 2 min(p+, p-). Pass: Holm-8 p < 0.05 with the found model\'s dLS > 0, and dLS of the found-sign model > 0 on BTC with DVOL (DVOL '
      'windows S1 + S2 pooled). Gold: ' + J['notes'].get('gold', '') + '.')
    w('')
    for arm in ('B1.2-bottom', 'B1.2-top'):
        o = R12[arm]; v = V[arm]; po = o['pooled']
        w(f'### {arm}')
        w('')
        w(f"Pooled ({po['n_blocks']} blocks, {po['events']} events, {po['episodes']} episodes, flag active on {f(po['active_share'], 3)} of blocks): "
          f"dLS(+0.4) {f(po['plus']['est'], 5, True)} (95% CI {ci(po['plus']['ci95'], 5)}, one-sided p {pv(po['plus']['p_le'])}); "
          f"dLS(-0.4) {f(po['minus']['est'], 5, True)} (95% CI {ci(po['minus']['ci95'], 5)}, one-sided p {pv(po['minus']['p_le'])}); "
          f"two-sided p {pv(po['p_two'])}, Holm-8 p {pv(v['holm8_p'])}; sign found {'+' if po['sign'] > 0 else '-'}; Brier skill at that sign {f(po['brier_skill'], 4, True)}.")
        au = po.get('auc', {})
        if 'arm' in au: w(f"AUC (DeLong, paired): arm {f(au['arm'], 4)} vs Layer 0 {f(au['layer0'], 4)}, difference {f(au['diff'], 4, True)} (p {pv(au['p_two'])}).")
        w('')
        w('| pair | blocks | events | flag-active blocks | dLS at the found sign | span |')
        w('|---|---|---|---|---|---|')
        for lab, x in po['by_pair'].items(): w(f"| {lab} | {x['n']} | {x['events']} | {x['active']} | {f(x['delta'], 5, True)} | {x['span'][0]}..{x['span'][1]} |")
        w('')
        w('Observed / Layer-0-predicted E30 by expanding VRP decile (pooled blocks, decile of the lagged VRP):')
        w('')
        w('| decile | blocks | O | E | O/E |')
        w('|---|---|---|---|---|')
        for x in po['by_decile']: w(f"| {x['decile']} | {x['n']} | {x['O']} | {f(x['E'], 1)} | {f(x['ratio'], 3)} |")
        w('')
        w('| crypto sample (found sign) | blocks | events (episodes) | flag-active blocks | dLS | 95% CI | span |')
        w('|---|---|---|---|---|---|---|')
        for win in ('S1+S2', 'S1', 'S2', 'S3'):
            x = o['dvol'].get(win, {})
            if not x.get('n_blocks'): w(f'| DVOL {win} | 0 | | | | | |'); continue
            tag = ' (kill-only; ' + disc + ')' if win == 'S3' else ''
            w(f"| DVOL-BTC {win}{tag} | {x['n_blocks']} | {x['events']} ({x['episodes']}) | {x['active']} | {f(x['delta']['est'], 5, True)} | {ci(x['delta']['ci95'], 5)} | {x['span'][0]}..{x['span'][1]} |")
        for win in ('S1', 'S2'):
            x = o['bvol'].get(win, {})
            if x.get('n_blocks'): w(f"| BVOL-BTC {win} (reported) | {x['n_blocks']} | {x['events']} | {x['active']} | {f(x['delta']['est'], 5, True)} | {ci(x['delta']['ci95'], 5)} | |")
        w('')
        for win in ('S1+S2', 'S3'):
            b = o['dvol'].get(win, {}).get('borderline')
            if b: w(f"- Borderline set, DVOL {win} (E30): {len(b['window_set'])} in the window ({', '.join(b['window_set']) or 'none'}); scored blocks on a borderline origin: {b['n']}; dLS with their flags flipped: {f(b['delta_flipped'], 5, True)}.")
        w(f"- Placebo (VRP flags shifted 30-365 days, found sign): real {f(o['placebo']['real'], 5, True)}, 95th percentile {f(o['placebo']['q95'], 5, True)} -> {'exceeds' if o['placebo']['exceeds'] else 'does not exceed'}.")
        w(f"- Conditions: pooled {'met' if v['conditions']['pooled'] else 'not met'}; DVOL same sign {'met' if v['conditions']['dvol_same_sign'] else 'not met'}; S3: {s3_text(arm, v, J)}.")
        w(f"- **Verdict: {v['status']}** ({'rule met' if v['rule_met'] else 'rule not met'}; label {v['label']}). {fdr}.")
        w('')
    # ------------------------------------------------------------------ B1.3
    w('## B1.3 crash_tail_model-H8: calibration under regime shift')
    w('')
    w('Layer 0 raw (E7, E30: base rate x sigma ratio; F7, F30: filtered historical simulation) and recalibrated (expanding Platt on label-closed daily pairs, refit '
      'monthly). Cells on non-overlapping H-day blocks from each era\'s first scored origin (purge H at the era end). A cell meets the tolerance iff it has >= 2 events '
      'and >= 2 non-events, reliability slope in [0.7, 1.3] and |obs/pred - 1| <= 0.25. Era 1 uses the EWMA sigma-hat (before the switch date ' + str(J.get('switch')) + ').')
    w('')
    w('| era | event | blocks | events (episodes) | obs rate | raw: slope (90% CI) | raw obs/pred | raw meets | recal: slope (90% CI) | recal obs/pred | recal meets | borderline blocks |')
    w('|---|---|---|---|---|---|---|---|---|---|---|---|')
    def cellrow(k, c, show_b=True):
        era, e = k.split('|'); r, q = c['raw'], c['recal']
        rs = f"{f(r.get('slope'), 2)} {ci(r.get('ci90'), 2)}" if r.get('ok') else r.get('reason', 'n/a')
        qs = f"{f(q.get('slope'), 2)} {ci(q.get('ci90'), 2)}" if q.get('ok') else q.get('reason', 'n/a')
        bl = c.get('borderline', {}); bt = f"{bl.get('n', 0)}" + (f" ({', '.join(bl.get('dates', []))})" if bl.get('dates') else '') if show_b else ''
        return f"| {era} | {e} | {c['n']} | {c['events']} ({c.get('episodes', '')}) | {f(c.get('obs_rate'), 3)} | {rs} | {f(r.get('obs_pred'), 3)} | {yn(r.get('meets'))} | {qs} | {f(q.get('obs_pred'), 3)} | {yn(q.get('meets'))} | {bt} |"
    for k, c in R13['btc'].items(): w(cellrow(k, c))
    for k, c in R13['btc_s3'].items(): w(cellrow(k, c))
    w('')
    w(f"BTC cells meeting the tolerance: recalibrated {R13['btc_cells_meet']}/16, raw {R13['btc_cells_meet_raw']}/16. The S3 row is reported only ({disc}); "
      f"S3 effect (mean over the four events of |log obs/pred| raw - recalibrated): {f(R13.get('s3_effect'), 3, True)}. FHS Layer 0 first forecast: {R13['fhs_first']}.")
    w('')
    w('Daily-origin version (reference only, not the pass construction): recalibrated cells meeting ' +
      f"{sum(1 for c in R13['btc_daily_ref'].values() if c['recal'].get('meets'))}/16, raw {sum(1 for c in R13['btc_daily_ref'].values() if c['raw'].get('meets'))}/16.")
    w('')
    w('Traditional markets, pooled NASDAQ + Nikkei + Brent by calendar decade (each asset recalibrated on its own past):')
    w('')
    w('| decade | event | blocks | events | assets | raw slope (90% CI) | raw obs/pred | raw meets | recal slope (90% CI) | recal obs/pred | recal meets |')
    w('|---|---|---|---|---|---|---|---|---|---|---|')
    for k, c in R13['trad'].items():
        dec, e = k.split('|'); r, q = c['raw'], c['recal']
        rs = f"{f(r.get('slope'), 2)} {ci(r.get('ci90'), 2)}" if r.get('ok') else r.get('reason', 'n/a')
        qs = f"{f(q.get('slope'), 2)} {ci(q.get('ci90'), 2)}" if q.get('ok') else q.get('reason', 'n/a')
        w(f"| {dec} | {e} | {c['n']} | {c['events']} | {', '.join(c['assets'])} | {rs} | {f(r.get('obs_pred'), 3)} | {yn(r.get('meets'))} | {qs} | {f(q.get('obs_pred'), 3)} | {yn(q.get('meets'))} |")
    w('')
    w(f"Decades meeting the tolerance (both events): recalibrated {sum(R13['decades_meet'].values())}/{len(R13['decades_meet'])} = {f(R13['decade_share'], 2)} (cells: {f(R13['cell_share_trad'], 2)}); "
      f"raw {sum(R13['decades_meet_raw'].values())}/{len(R13['decades_meet_raw'])} = {f(R13['decade_share_raw'], 2)}.")
    if fr and fr.get('b13_tolerance'):
        w('')
        bt = fr['b13_tolerance']; dif = sorted(set(bt['recal']['btc_cells_differ'] + bt['raw']['btc_cells_differ'] + bt['recal']['trad_cells_differ'] + bt['raw']['trad_cells_differ']))
        w(f"Tolerance reading (D-B1-8, recorded in fix round 1): the code reads 'calibration-in-the-large within +-25% of the observed rate' as |obs/pred - 1| <= 0.25 (obs/pred in [0.75, 1.25]). "
          f"The literal alternative |pred/obs - 1| <= 0.25 (obs/pred in [0.8, 1.333]), recounted from the stored cells with the slope and event conditions unchanged: BTC cells recalibrated "
          f"{bt['recal']['btc_cells_alt']}/16 (coded reading {bt['recal']['btc_cells']}/16), raw {bt['raw']['btc_cells_alt']}/16 ({bt['raw']['btc_cells']}/16); decades recalibrated "
          f"{f(bt['recal']['decade_share_alt'], 2)} ({f(bt['recal']['decade_share'], 2)}), raw {f(bt['raw']['decade_share_alt'], 2)} ({f(bt['raw']['decade_share'], 2)}); daily-origin reference "
          f"recalibrated {bt['recal']['daily_ref_alt']}/16 ({bt['recal']['daily_ref']}/16); cells that meet under one reading only: {', '.join(dif) or 'none'}. "
          f"Rule met under the coded / literal reading: {yn(bt['rule_met'])} / {yn(bt['rule_met_alt'])}; the verdict does not depend on the reading.")
        w('')
    v = V['B1.3']
    w(f"- **Verdict: {v['status']}** ({'rule met' if v['rule_met'] else 'rule not met'}: needs all 16 BTC cells and >= 80% of decades, recalibrated; label {v['label']}). "
      f"'Layer 0 without recalibration does not': raw BTC cells {v['raw_meets']['btc_cells_meet']}/16, raw decades {f(v['raw_meets']['decade_share'], 2)} (reported; not part of the pass line). {fdr}.")
    w('')
    # ------------------------------------------------------------------ B1.4
    w('## B1.4 crash_tail_model-H5: post-crash and post-flush state')
    w('')
    w('O = event days among the post-trigger origins (rows t .. t + 29, or t .. t + 20 for trading-day series, union per asset), E = the sum of Layer-0 probabilities over '
      'them; ratio = O / E. p = max(two-sided date-cluster bootstrap p of ratio = 1, exact Poisson p). Holm-8. Categories: CI below 1 (advisory note only, never a guard on '
      'an order), CI contains 1 (no extra risk recorded; non-rejection is not support, 2.8), CI above 1 (guard rejected; candidate flag for a later PREREG).')
    w('')
    w('| arm | triggers (clusters) | post-trigger origins | O | E | O/E | 95% CI | p boot | p Poisson | Holm-8 p | category | S3 |')
    w('|---|---|---|---|---|---|---|---|---|---|---|---|')
    for arm in ('B1.4-drop3sd-E7', 'B1.4-drop3sd-E30', 'B1.4-oiflush-E7', 'B1.4-oiflush-E30'):
        o = R14[arm]['pooled']; v = V[arm]
        if not o.get('n_origins'): w(f"| {arm} | {o.get('triggers')} | 0 | | | | | | | | {v['category']} | {v['s3']} |"); continue
        w(f"| {arm} | {o['triggers']} ({o['trigger_clusters']}) | {o['n_origins']} | {f(o['O'], 0)} | {f(o['E'], 1)} | {f(o['ratio']['est'], 3)} | {ci(o['ratio']['ci95'], 3)} | {pv(o['p_boot'])} | {pv(o['p_pois'])} | {pv(v['holm8_p'])} | {v['category']} | {s3_text(arm, v, J)} |")
    w('')
    for arm in ('B1.4-drop3sd-E7', 'B1.4-drop3sd-E30'):
        o = R14[arm]
        w(f'{arm} by sample (descriptive): ' + '; '.join(f"{k}: O {f(x['O'], 0)}, E {f(x['E'], 1)}, O/E {f(x['ratio'], 3)}, triggers {x['triggers']}" for k, x in o['parts'].items() if x.get('O') is not None) + '.')
        s3 = o['s3']
        if s3.get('n_origins'): w(f"  BTC S3 (kill-only; {disc}): O {f(s3['O'], 0)}, E {f(s3['E'], 1)}, O/E {f(s3['ratio']['est'], 3)}, triggers {s3['triggers']}.")
        b = o.get('btc_borderline')
        if b: w(f"  Borderline set (BTC {arm[-3:].strip('-')}, 2014-01-01..2025-12-08): {len(b['window_set'])} origins in the window; post-trigger origins on a borderline origin: {b['n']} ({', '.join(b['dates']) or 'none'}); BTC O/E with their flags flipped: {f(b['ratio_flipped'], 3)}.")
        w('')
    for arm in ('B1.4-drop3sd-E7', 'B1.4-drop3sd-E30', 'B1.4-oiflush-E7', 'B1.4-oiflush-E30'):
        la = R14[arm].get('layer0_all', {})
        if la: w(f"- Context for {arm} (descriptive, not a test): Layer 0's O/E over every scored origin of the same assets and windows {f(la.get('ratio'), 3)} (O {f(la.get('O'), 0)}, E {f(la.get('E'), 1)}, {la.get('n')} origins).")
    w('')
    od = R14['B1.4-oiflush-E30']['detect']
    w(f"Open-interest flush detection (daily rule, D-B1-3): {od['days']} flush days out of {od['days_scored']} scored days after the burn-in to {od['burn_in_end'][:10]} "
      f"({od['candidate_days']} days had the day's 60-minute OI drop below the expanding 5th percentile; the price-down condition kept {od['days']}); trigger days: {', '.join(R14['_flush_days']) or 'none'}.")
    if fr and fr.get('oi_zero'):
        oz = fr['oi_zero']; un = oz['unmasked']
        w(f"- Zero open-interest rows (D-B1-17, documented in fix round 1): {oz['rows']} of {oz['rows_total']:,} rows of the Binance BTCUSDT 5-minute metrics cache have sum_open_interest = 0 "
          f"({oz['first'][:10]}..{oz['last'][:10]}; by year " + ', '.join(f'{k} {v}' for k, v in oz['by_year'].items()) + f"), on {oz['engine_days']} engine days ({oz['engine_days_after_burn_in']} after the burn-in); "
          f"{oz['nan_rows']} rows are NaN. The registered code reads a row <= 0 as missing (no log, so no 60-minute change is formed across it); none of the {od['days']} flush days falls on a day with a zero row. "
          f"Read as log(0) instead, the zeros give -inf 60-minute changes and {un['flush_days']} flush days ({len(un['added'])} added, {un['added_on_a_zero_day']} of them on a day with a zero row; {len(un['removed'])} removed): "
          'detection only, no outcome computed under that reading; the arms use the registered rule.')
    for arm in ('B1.4-oiflush-E7', 'B1.4-oiflush-E30'):
        b = R14[arm].get('btc_borderline')
        if b: w(f"- {arm} borderline: {b['n']} post-trigger origins on a borderline origin; O/E with their flags flipped: {f(b['ratio_flipped'], 3)}.")
        s3 = R14[arm]['s3']
        w(f"- {arm} S3: " + (f"O {f(s3['O'], 0)}, E {f(s3['E'], 1)}, O/E {f(s3['ratio']['est'], 3)}, triggers {s3['triggers']} ({disc})" if s3.get('n_origins') else f"no post-trigger origin in S3 (triggers {s3.get('triggers', 0)})") + '.')
    w('')
    w('Drop-trigger counts per asset: ' + ', '.join(f'{k} {v}' for k, v in R14['_trigger_counts'].items()) + '.')
    w('')
    for arm in ('B1.4-drop3sd-E7', 'B1.4-drop3sd-E30', 'B1.4-oiflush-E7', 'B1.4-oiflush-E30'):
        v = V[arm]; w(f"- **{arm}: {v['status']}** ({v['category']}{'; rule met, then killed by the S3 rule of 2.3' if v['rule_met'] and not v['passed'] else ''}; label {v['label']}). {fdr}.")
    w('')
    if extra_sections:
        for title, body in extra_sections.items():
            if title == 'verdict_notes': continue
            w(f'## {title}'); w('')
            for x in body: w(x)
            w('')
    w('*Rendered ' + time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()) + ' UTC by b1_report.py.*')
    return '\n'.join(L) + '\n'

def write(path_json=None, extra_sections=None, out=None):
    s = render(path_json, extra_sections)
    with open(out or os.path.join(OUTD, 'RESULTS_B1.md'), 'w') as fh: fh.write(s)
    return s

# ===================================================================================================================== finalize
DEVIATIONS = [
    '- **D-B1-1 Download cache.** Public downloads (FRED, Binance klines and BVOL files, Deribit DVOL) are cached under the session scratchpad (r2data/) through lib.dl and logged in out/downloads.jsonl, as batch L set up (D-L1). FRED serves no free gold price series (GOLDAMGBD228NLBM answers 404), so gold is omitted from B1.2, as the entry prescribes ("gold only if FRED serves a free gold price series, otherwise omitted"); this is the pre-written branch, not a substitution.',
    '- **D-B1-2 BVOL loading.** lib.bvol concatenates every tick (~77 million rows with three text columns), which does not fit safely in this machine\'s 15 GB. b1_crash.bvol_daily reads the same daily files (same URLs and cache names, through lib.dl and lib\'s zip parser) one at a time and keeps the last tick of each UTC day. Same data, same daily value; BVOL is reported only (no pass uses it).',
    '- **D-B1-3 Open-interest flush, daily rule (interpretation, fixed on synthetic data before any real outcome).** B1.4 defines the flush as "the 60-minute OI change below its expanding 5th percentile together with a price drop" and does not say at what resolution the percentile is taken. Read per 5-minute row, about 5% of rows qualify and a flush falls on almost every day (1,730 of ~1,920 days, one date cluster, in the synthetic development run), so "post-flush" would be every day and the trigger could not describe a rare flush (the note\'s liquidation cascades; the power table assumed ~12 clustered flushes). The rule used: per engine day, the day\'s most negative 60-minute log change of sum_open_interest (5-minute grid) below the expanding 5th percentile of that daily series, with the Bitstamp price down over the same 60 minutes, after the 365-day input burn-in of 2.7 (from 2021-09-01). In the synthetic run this gave 62 flush days in 21 clusters. **Approval status (fix round 1): pending.** The verifier re-derived the rule independently (18 in-window flush days in 14 clusters, the same numbers) and asked that the owner or coordinator approve the reading; the implementer cannot approve its own interpretation, so it stays open here. The only arm that met its in-window rule, B1.4-oiflush-E30, depends on this reading; its final verdict (failed, S3 kill) does not. The in-window "CI below 1" is not cited anywhere as evidence for a post-flush guard or note.',
    '- **D-B1-4 Holm family (interpretation).** "Holm across the pooled traditional-market tests of this batch (H1, H2, H5)" is applied to all 8 arms of B1.1, B1.2 and B1.4, as the hashed power table did (\'Holm 8\'): the stricter reading (D-L10\'s policy). The 6 pooled traditional arms (without the two BTC-only open-interest arms) are printed beside it; no verdict differs between the two readings unless stated in the verdict notes.',
    '- **D-B1-5 Rows for trading-day series (interpretation).** 2.7 converts horizons (x 5/7) and the trailing year (252 rows) for trading-day series. The flag windows use the same calendar-equivalent conversion: 1-year return 252 rows, trailing 2 years 504 rows, "20 consecutive days" 14 rows, the 60-day SD 43 rows; the "365 days of input history" rule is applied in calendar days on every series.',
    '- **D-B1-6 B1.2 two-sided test (interpretation).** "Pooled two-sided p < 0.05 (Holm) in one tail" with beta fixed at 0.4 and no assumed sign: the two signed models logit P0 + 0.4 x flag and logit P0 - 0.4 x flag are each tested one-sided (cluster-bootstrap percentile p of mean dLS <= 0) and p = min(1, 2 min(p+, p-)); the sign found is the one with the smaller one-sided p. At most one of the two can have dLS > 0.',
    '- **D-B1-7 B1.2 crypto sample (interpretation).** "The same sign in the crypto DVOL sample" is judged on the DVOL windows S1 + S2 pooled (2021-03-24..2025-12-08), the one DVOL sample of the hashed power table; S1 and S2 are printed separately.',
    '- **D-B1-8 B1.3 construction (interpretation).** Cells use non-overlapping H-day blocks from each era\'s first scored origin (the power table\'s construction; the daily-origin version is printed as a reference and decides nothing); each era is a window of its own (purge H at its end, 2.3 rule 1); 2024-01-01..2024-01-10 falls in no era, as the eras are written. Traditional decades use E7 and E30 only (BTC\'s fixed thresholds of F7 and F30 are BTC-specific: about 1% of days in the equity indices, crash note section 3; the power table also modelled E7 and E30), pooled over NASDAQ, Nikkei and Brent by calendar decade, and a decade meets the tolerance only if both of its cells do (the stricter of the decade and cell readings; the cell share is printed). The pass line\'s condition is the recalibrated version; "Layer 0 without recalibration does not" is reported (the pass line does not include it, nor did the power table). Tolerance reading (recorded in fix round 1): "calibration-in-the-large within +-25% of the observed rate" is coded as |obs/pred - 1| <= 0.25; the literal reading |pred/obs - 1| <= 0.25 (the prediction within 25% of the observed rate) gives the same BTC cell, decade and daily-reference counts (recounted from the stored cells, B1.3 section), so the verdict does not depend on the reading and nothing was rerun.',
    '- **D-B1-9 B1.4 construction (interpretation).** Post-trigger origins are rows t .. t + 29 (t .. t + 20 for trading-day series), starting at the close of the trigger day (the first decision after the drop is observed), the union per asset; the BTC component of the pooled drop sample is 2014-01-01..2025-12-08 (S0 is a separate rung, S3 kill-only); p is the larger of the date-cluster bootstrap p and the exact Poisson p (the power table\'s rule that a CI is never tighter than the exact count bound). Layer 0\'s O/E over all scored origins of the same samples is printed beside each ratio as context (descriptive).',
    '- **D-B1-10 Layer 0 numerics (construction).** Layer 0 for E-events needs 365 (252) label-closed origins with a defined event and is clipped to [0.001, 0.999] so that log scores exist (clipped counts printed per asset); lib wf_base_rate\'s output is asserted equal to a cumulative computation. F-event Layer 0 (B1.3): a flat 1-day sigma-hat over the horizon, a monthly refreshed pool of label-closed standardized residuals (at least 365), 20,000 iid paths per refit.',
    '- **D-B1-11 F-CRASH StepM across B1 and B2.** B1 runs before B2, so the joint test over the BTC members of B1 and B2 cannot run here. B1 reports the B1 part (Holm primary per D6.2, StepM cross-check) and saves the per-block BTC dLS series in out/B1/btc_dlogscore_series.csv for B2. No B1 pass uses this test (B1\'s BTC conditions are sign and calibration conditions, kill-only).',
    '- **D-B1-12 Placebo construction (interpretation).** 2.11 (a): in each of 200 draws the lagged flags of every traditional asset are rolled (circularly) by the same random 30-365 calendar days (rows x 5/7 for trading days); the real pooled dLS must exceed the placebo\'s 95th percentile. A kill check for survivors only; computed for every B1.1 and B1.2 arm.',
    '- **D-B1-13 B1.3 S3 kill (interpretation).** 2.3\'s sign rule has no sign for a calibration tolerance; a B1.3 pass would be killed if the S3 mean over the four events of |log(obs/pred)| raw - |log(obs/pred)| recalibrated is <= 0 (recalibration not helping in S3).',
    '- **D-B1-14 DSR.** Not computed: 2.8\'s DSR bar applies to passes that create a shadow family or a weight-0 money source; B1\'s passes feed M* (B3 tests the money arms, with their own DSR) and the weight-0 crash monitor (not money).',
    '- **D-B1-15 Development (2.13).** The pipeline was developed on synthetic series (every price series replaced by a stationary bootstrap of its demeaned log returns via lib.synthetic; IV, DVOL, BVOL and open interest synthetic) in a throw-away register (lib.temp_register); only synthetic numbers were printed. The real input series were loaded for their dates and returns only. Two design fixes came from the synthetic runs (D-B1-3, and the descriptive Layer-0 context of D-B1-9); nothing was changed after the registered run started.',
]

def trial_lines():
    rows = [json.loads(l) for l in open(os.path.join(lib.OUT, 'trials.jsonl')) if l.strip()]
    return [r for r in rows if 'batch B1 (crash model' in r.get('name', '') or (r.get('kind') == 'vault_open' and (r.get('name', '').endswith(' B1') or r.get('name', '').endswith(' B1 fix round 1')))]

def finalize():
    J = json.load(open(os.path.join(OUTD, 'B1.json'))); V = J['V']
    have = lib.check_prereg()
    st = open(os.path.join(lib.SCRATCH, 'b1dev', 'run_start.txt')).read().strip() if os.path.exists(os.path.join(lib.SCRATCH, 'b1dev', 'run_start.txt')) else ''
    en = open(os.path.join(lib.SCRATCH, 'b1dev', 'run_end.txt')).read().strip() if os.path.exists(os.path.join(lib.SCRATCH, 'b1dev', 'run_end.txt')) else ''
    J['run_started'], J['run_ended'] = st or J.get('run_started', ''), en or J.get('run_ended', '')
    fr = J.get('fix_round_1')
    if fr:
        for k, fn in (('run_started', 'b1_fix1_start.txt'), ('run_ended', 'b1_fix1_end.txt')):
            pth = os.path.join(lib.SCRATCH, fn)
            if os.path.exists(pth) and not fr.get(k): fr[k] = open(pth).read().strip()
    json.dump(J, open(os.path.join(OUTD, 'B1.json'), 'w'), indent=1, default=str)
    R12, R13 = J['R12'], J['R13']
    cons = []
    for arm, layer in (('B1.1-F3F4', 'the F3 + F4 layer'), ('B1.1-F4b', 'the vol-of-vol flag F4b')):
        cons.append(f"- **{arm}: {V[arm]['status']}.** " + (f"{layer} enters the passed-layers model M* (B3's second counted arm) and the weight-0 crash monitor (crash_tail_model-R6), scored on the vault dates; label {V[arm]['label']} (a forward shadow or weight-0 source only, never a guard default or proposal)." if V[arm]['passed'] else f"{layer} is dropped from M*."))
    cons.append('- Either way B3\'s primary gate model M0 contains F3 and F4 with beta = 0.4, fixed a priori (B3 shared), whatever B1 shows. The BTC Layer 0, flags and VRP flags used here are in out/B1/btc_layer0_flags.csv for B2 and B3.')
    for arm in ('B1.2-bottom', 'B1.2-top'):
        sg = '+' if R12[arm]['pooled']['sign'] > 0 else '-'
        cons.append(f"- **{arm}: {V[arm]['status']}.** " + (f"the IV term (VRP {arm.split('-')[1]} decile) enters M* with the pooled sign ({sg}0.4) and DVOL is logged as a crash-monitor input." if V[arm]['passed'] else 'the IV term stays out of the crash model.'))
    spread = [c['recal'].get('obs_pred') for c in R13['btc'].values() if c['recal'].get('obs_pred') is not None]
    spread_raw = [c['raw'].get('obs_pred') for c in R13['btc'].values() if c['raw'].get('obs_pred') is not None]
    if V['B1.3']['passed']:
        cons.append('- **B1.3: passed.** Online recalibration becomes a required part of M* and of the live crash monitor (a safety requirement, not a trading rule; shadow and owner approval per 2.12).')
    else:
        cons.append(f"- **B1.3: failed.** The crash monitor carries an explicit \"uncalibrated\" label and its alarm band is widened to the observed spread: BTC era x event obs/pred from {f(min(spread), 2)} to {f(max(spread), 2)} recalibrated ({f(min(spread_raw), 2)} to {f(max(spread_raw), 2)} raw) over the 16 cells (weight-0 monitor setting; no live change, 2.12). M* is not required to carry the recalibration.")
    for arm in ('B1.4-drop3sd-E7', 'B1.4-drop3sd-E30', 'B1.4-oiflush-E7', 'B1.4-oiflush-E30'):
        c = V[arm]['category']
        if c == 'CI below 1' and not V[arm]['passed']:
            cons.append(f"- **{arm}: CI below 1 in its window, then killed by the S3 rule (2.3), so failed.** No advisory note is logged; nothing changes. (A pass would only have logged an advisory note with no effect on any order.) "
                        'The in-window result depends on the daily flush reading of D-B1-3 (approval pending) and is not evidence for a post-flush guard or note.')
            continue
        txt = {'CI below 1': 'an advisory note "post-flush: de-risking not urgent" is logged beside the core in shadow; it has no effect on any order, real or paper, and can never become a guard that blocks or delays a de-risking sell ("exits always pass", D9.1, 2.12).',
               'CI contains 1': 'recorded; nothing changes (the trigger is not counted as a crash flag; a non-rejection is not support by itself, 2.8).',
               'CI above 1': 'the guard is rejected and the trigger becomes a candidate flag for a later PREREG; nothing changes in V0.11.'}.get(c, 'recorded; nothing changes.')
        cons.append(f"- **{arm}: {c}.** {txt}")
    cons.append('- M* composition choices decided by B1 (for B3, which registers the 9 choices, D-L8): F3 + F4 layer ' + ('in' if V['B1.1-F3F4']['passed'] else 'out') + '; F4b ' + ('in' if V['B1.1-F4b']['passed'] else 'out') +
                '; IV/VRP bottom ' + ('in' if V['B1.2-bottom']['passed'] else 'out') + '; IV/VRP top ' + ('in' if V['B1.2-top']['passed'] else 'out') + '; recalibration ' + ('required' if V['B1.3']['passed'] else 'not required') + '. B2 decides the crypto flags.')
    data = [f"- Switch date (2.5): {J.get('switch')} (EWMA sigma-hat before, har5_cal_bc from it on), as batch L printed.",
            ('- Alt asset ids (B10 rule: a gap of 30 days or more, or a > 90% move across a gap, starts a new id; every split printed), from fix round 1 by b1_crash.split_assets_b1 (D-B1-16): ' + '; '.join(f"{s}: " + ', '.join(f"{a} {v[0]}..{v[1]} ({v[2]} rows)" for a, v in ids.items()) for s, ids in J['alt_ids'].items())
             + '. No alt has a gap of more than one day in its daily klines, so no alt splits. The registered run used lib.split_assets, which split TRXUSDT into '
             + ', '.join(f"{a} {v[0]}..{v[1]} ({v[2]} rows)" for a, v in J.get('alt_ids_lib', {}).get('TRXUSDT', {}).items())
             + ' with no gap (the unit bug of D-B1-16; TRX rose 96% on 2024-12-03); that second id had no Layer 0, so TRX\'s last 371 rows were out of the registered run\'s alt block and pooled drop sample.') if J.get('fix_round_1') else
            ('- Alt asset ids (lib.split_assets; every split printed): ' + '; '.join(f"{s}: " + ', '.join(f"{a} {v[0]}..{v[1]} ({v[2]} rows)" for a, v in ids.items()) for s, ids in J['alt_ids'].items()) + '.'),
            '- FRED SP500 covers 2016-12-16 onward (FRED\'s 10-year window), so the VIX-SP500 pair starts when SP500\'s Layer 0 exists. Every traditional and alt series is cut at 2025-12-08 before any computation.']
    for k, x in J['info'].items():
        if k.startswith('VRP_'): data.append(f"- {k}: VRP from {x['start']}; bottom-decile flag active on {f(x['bottom_share'], 3)} of rows, top {f(x['top_share'], 3)}.")
        else: data.append(f"- {k}: {x['first']}..{x['last']} ({x['rows']} rows); Layer 0 first {x['layer0_first']}; clipped {x['clipped']}; flags first active {x['flag_first_active']}, active share " + ', '.join(f'{a} {f(b, 3)}' for a, b in x['flag_share'].items()) + '.')
    fr = J.get('fix_round_1')
    if fr:
        oz = fr['oi_zero']
        data.append(f"- Binance metrics open interest (D-B1-17): {oz['rows']} rows with sum_open_interest = 0 ({oz['first'][:10]}..{oz['last'][:10]}, {oz['engine_days']} engine days), {oz['nan_rows']} NaN rows, "
                    f"of {oz['rows_total']:,}; zeros are read as missing by the registered flush rule (B1.4 section).")
    TL = trial_lines()
    allrows = [json.loads(l) for l in open(os.path.join(lib.OUT, 'trials.jsonl')) if l.strip()]
    ncrash = len({r['key'] for r in allrows if r.get('family') == 'F-CRASH' and r.get('status') != 'proposed'})
    tr = ['Every arm was registered before the run (status registered, family F-CRASH) and updated after it (ran, then passed or failed, with sr = its t and n = observations). '
          'B1 read S3 outcomes (BTC S3 kill checks, the DVOL S3, B1.3 and B1.4 S3 rows), so one vault_open trial was added (vault_2025). '
          'B1.4-oiflush-E30\'s status line says "CI below 1; rule met" with status failed: the rule was met in its window and the S3 rule of 2.3 killed it (S3 O/E 15.34). '
          'A clarifying line under the same key was attempted after the run and not written, because trials.Trials.add keeps one line per key and status; the register holds only the run\'s own lines.']
    if fr:
        tr.append('')
        tr.append(f"Fix round 1 (D-B1-16): the 6 arms of B1.1 and B1.4 were registered again as counted variant trials (kind variant, family F-CRASH, config with fix_round = 1, note 'fix round 1 ...'; "
                  "a new key, because the config and b1_crash.py changed) before the rerun, and updated after it (ran, then failed); the 6 registered-run keys got an 'archived' line "
                  "(superseded; they stay counted, trials.count counts every key once); one vault_open was added ('vault opened: research_V0.11 B1 fix round 1'), because the rerun read BTC S3 again. "
                  f"B1.2 and B1.3 were not rerun and keep their registered-run lines. F-CRASH now holds {ncrash} counted trials in out/trials.jsonl (B1: 9 + 6 reruns; B1 adds 2 vault openings to vault_2025).")
    tr += ['', '| time | kind | family | name | status | sr | n | key (16) | note |', '|---|---|---|---|---|---|---|---|---|']
    for r in TL:
        tr.append(f"| {r.get('t')} | {r.get('kind')} | {r.get('family')} | {r.get('name', '')[:60]} | {r.get('status')} | {f(r.get('sr'), 3) if r.get('sr') is not None else ''} | {r.get('n') if r.get('n') is not None else ''} | {str(r.get('key', ''))[:16]} | {r.get('note') or ''} |")
    files = ['- out/B1/B1.json (every number of this file; keys, code hashes, run log; since fix round 1 the fix-round numbers, with fix_round_1 holding the identity checks, the changes, the zero-OI count and the B1.3 tolerance recount), out/B1/RESULTS_B1.md, out/B1/run_log.txt',
             '- out/B1/B1_registered_run.json (the registered run\'s B1.json, unchanged, kept for the comparison of fix round 1)',
             '- out/B1/btc_dlogscore_series.csv (per-block BTC dLS of B1.1 and B1.2 by window, for B2\'s joint F-CRASH test; unchanged by fix round 1, asserted identical)',
             '- out/B1/btc_layer0_flags.csv (BTC daily Layer 0 raw and recalibrated for E7, E30, M30, F7, F30; sigma-hats; flags F3, F4, F4b; DVOL VRP flags), for B2 and B3 (unchanged by fix round 1, asserted identical)',
             '- code: research_V0.11/b1_crash.py (main = the registered run; fix1 = fix round 1; split_assets_b1 = the corrected split), research_V0.11/b1_report.py; out/trials.jsonl (B1 lines), out/downloads.jsonl (B1 downloads)']
    notes = []
    for arm in ('B1.1-F3F4', 'B1.1-F4b', 'B1.2-bottom', 'B1.2-top', 'B1.4-drop3sd-E7', 'B1.4-drop3sd-E30', 'B1.4-oiflush-E7', 'B1.4-oiflush-E30'):
        a8, a6 = V[arm]['holm8_p'], V[arm].get('holm6_p')
        if a6 is not None and (a8 < .05) != (a6 < .05): notes.append(f'- {arm}: the Holm-8 and Holm-6 readings disagree at 5% (Holm-8 p {pv(a8)}, Holm-6 p {pv(a6)}); the verdict uses Holm-8 (D-B1-4).')
    if not notes: notes.append('- The Holm-8 and Holm-6 readings give the same decision for every arm at 5%.')
    for arm in V:
        if V[arm]['rule_met'] and not V[arm]['passed']:
            notes.append(f"- {arm} met its rule in its scored window and failed on the S3 kill (2.3): {s3_text(arm, V[arm], J).replace('**', '')}. "
                         'Its trigger is the daily open-interest flush rule of D-B1-3, an interpretation fixed on synthetic data before the run whose approval by the owner or coordinator is still pending '
                         '(the per-row reading of the entry\'s wording would flag almost every day). The in-window result depends on that reading and rests on '
                         f"{J['R14'][arm]['pooled']['triggers']} flush days in {J['R14'][arm]['pooled']['trigger_clusters']} date clusters and O = {J['R14'][arm]['pooled']['O']:.0f} event days; "
                         f"Layer 0's own O/E over every scored origin of the same window is {J['R14'][arm]['layer0_all']['ratio']:.3f} (context); label descriptive-shadow (power 0.000 at delta*). "
                         'The in-window "CI below 1" is not evidence for a post-flush guard or advisory note and is not to be cited as such: the arm failed, it had no power at its effect of interest, '
                         'and the S3 contradiction itself rests on one scored cluster.')
    notes.append('- S3 kill labels apply only to arms whose rule was met (2.3); for the other arms the S3 numbers are reported in their sections and decide nothing.')
    notes.append(f'- PREREG.md SHA-256 after the run' + (' and after fix round 1' if fr else '') + f': {have} (unchanged).')
    devs = list(DEVIATIONS)
    extra = {'verdict_notes': notes}
    if fr:
        devs += fix_deviations(J)
        extra['Fix round 1: changes against the registered run'] = fix_changes(J)
        extra['Verification log'] = verification_log(J)
    extra.update({'Consequences (PREREG B1.1-B1.4, 2.12)': cons, 'Data and construction notes': data, 'Deviations (2.14)': devs, 'Trial records (2.9)': tr, 'Files': files})
    return write(extra_sections=extra)

# ===================================================================================================================== fix round 1 sections
def _ab(x, d=5, sign=True): return f(x, d, sign)

def fix_changes(J):
    fr = J['fix_round_1']; ch = fr['changes']; L = []
    L.append(f"The registered run (out/B1/B1_registered_run.json) against the fix-round-1 rerun, for every number that changed. Everything else was recomputed and asserted identical "
             f"({fr['identity_differences']} differences over {len(fr['identity_checks'])} checks): B1.1's pooled traditional sample, mirror, placebo and BTC windows S0-S3; the open-interest arms "
             "(pooled, S3, borderline); the traditional and BTC parts, BTC S3 rows and borderline sets of the drop arms; the flush days; the panels of every asset but TRX; the BTC dLS series "
             "and BTC panel files written for B2 and B3; and the B1.2 and B1.3 statuses under the recomputed Holm-8 family.")
    L.append('')
    L.append('| arm | quantity | registered run | fix round 1 |')
    L.append('|---|---|---|---|')
    for arm in ('B1.1-F3F4', 'B1.1-F4b'):
        a, b = ch[arm]['alts_first'], ch[arm]['alts']
        L.append(f"| {arm} | alt block blocks; events (episodes); TRX blocks | {a['n_blocks']}; {a['events']} ({a['episodes']}); {a.get('by_asset', {}).get('TRXUSDT#0', {}).get('n')} | {b['n_blocks']}; {b['events']} ({b['episodes']}); {b.get('by_asset', {}).get('TRXUSDT#0', {}).get('n')} |")
        L.append(f"| {arm} | alt block span | {a['span'][0]}..{a['span'][1]} | {b['span'][0]}..{b['span'][1]} |")
        L.append(f"| {arm} | alt block flag active | {f(a['active_share'], 3)} | {f(b['active_share'], 3)} |")
        L.append(f"| {arm} | alt block dLS (95% CI) | {_ab(a['delta']['est'])} {ci(a['delta']['ci95'], 5)} | {_ab(b['delta']['est'])} {ci(b['delta']['ci95'], 5)} |")
        L.append(f"| {arm} | alt block two-sided p; Brier skill; clusters | {pv(a['delta']['p_two'])}; {f(a['brier_skill'], 4, True)}; {a['delta']['clusters']} | {pv(b['delta']['p_two'])}; {f(b['brier_skill'], 4, True)}; {b['delta']['clusters']} |")
        L.append(f"| {arm} | condition (iv) alt dLS > 0 | {yn(a['delta']['est'] > 0)} | {yn(b['delta']['est'] > 0)} |")
    h0, h1 = ch['holm']['first'], ch['holm']['fix']
    for arm in ('B1.4-drop3sd-E7', 'B1.4-drop3sd-E30'):
        a, b = ch[arm]['pooled_first'], ch[arm]['pooled']
        L.append(f"| {arm} | triggers (clusters); post-trigger origins | {a['triggers']} ({a['trigger_clusters']}); {a['n_origins']} | {b['triggers']} ({b['trigger_clusters']}); {b['n_origins']} |")
        L.append(f"| {arm} | O; E | {f(a['O'], 0)}; {f(a['E'], 1)} | {f(b['O'], 0)}; {f(b['E'], 1)} |")
        L.append(f"| {arm} | O/E (95% CI) | {f(a['ratio']['est'], 4)} {ci(a['ratio']['ci95'], 3)} | {f(b['ratio']['est'], 4)} {ci(b['ratio']['ci95'], 3)} |")
        L.append(f"| {arm} | p boot; p Poisson; p; Holm-8 p | {pv(a['p_boot'])}; {pv(a['p_pois'])}; {pv(a['p_two'])}; {pv(h0['holm8'][arm])} | {pv(b['p_boot'])}; {pv(b['p_pois'])}; {pv(b['p_two'])}; {pv(h1['holm8'][arm])} |")
        aa, bb = ch[arm]['alts_first'], ch[arm]['alts']
        L.append(f"| {arm} | alts part: O, E, O/E, triggers | {f(aa['O'], 0)}, {f(aa['E'], 1)}, {f(aa['ratio'], 3)}, {aa['triggers']} | {f(bb['O'], 0)}, {f(bb['E'], 1)}, {f(bb['ratio'], 3)}, {bb['triggers']} |")
        la, lb = ch[arm]['layer0_all_first'], ch[arm]['layer0_all']
        L.append(f"| {arm} | Layer-0 context O/E (origins) | {f(la['ratio'], 3)} ({la['n']}) | {f(lb['ratio'], 3)} ({lb['n']}) |")
    tc0, tc1 = ch['trigger_counts']['first'], ch['trigger_counts']['fix']
    L.append(f"| B1.4 | TRX drop triggers | " + ', '.join(f'{k} {v}' for k, v in tc0.items() if k.startswith('TRX')) + ' | ' + ', '.join(f'{k} {v}' for k, v in tc1.items() if k.startswith('TRX')) + ' |')
    L.append('| B1.1, B1.4 | Holm-8 adjusted p (all 8 arms) | ' + ', '.join(f'{k} {pv(v)}' for k, v in h0['holm8'].items()) + ' | ' + ', '.join(f'{k} {pv(v)}' for k, v in h1['holm8'].items()) + ' |')
    st = ch['status']
    L.append('| all 9 arms | status (rule met) | ' + ', '.join(f"{k} {v['first']} ({yn(v['rule_met_first'])})" for k, v in st.items()) + ' | ' + ', '.join(f"{k} {v['fix']} ({yn(v['rule_met_fix'])})" for k, v in st.items()) + ' |')
    L.append('')
    a1, b1 = ch['B1.1-F3F4']['alts_first']['delta']['est'], ch['B1.1-F3F4']['alts']['delta']['est']; a2, b2 = ch['B1.1-F4b']['alts_first']['delta']['est'], ch['B1.1-F4b']['alts']['delta']['est']
    r = {a: (ch[a]['pooled_first']['ratio']['est'], ch[a]['pooled']['ratio']['est']) for a in ('B1.4-drop3sd-E7', 'B1.4-drop3sd-E30')}
    changed = [k for k, v in st.items() if v['first'] != v['fix'] or v['rule_met_first'] != v['rule_met_fix']]
    L.append(('No verdict or rule-met flag changed' if not changed else 'Verdict or rule-met changes: ' + ', '.join(changed)) +
             f". B1.1-F3F4's alt dLS {a1:+.5f} -> {b1:+.5f}, B1.1-F4b's {a2:+.5f} -> {b2:+.5f} (condition (iv) needs > 0); the pooled drop O/E "
             + ', '.join(f"{a[-3:].strip('-')} {x:.4f} -> {y:.4f}" for a, (x, y) in r.items()) + ' (CI containing 1 in both runs).')
    return L

def fix_deviations(J):
    fr = J['fix_round_1']; ch = fr['changes']; oz = fr['oi_zero']; un = oz['unmasked']
    lib_trx = ', '.join(f"{a} {v[0]}..{v[1]} ({v[2]} rows)" for a, v in J.get('alt_ids_lib', {}).get('TRXUSDT', {}).items())
    a3, b3 = ch['B1.1-F4b']['alts_first']['delta']['est'], ch['B1.1-F4b']['alts']['delta']['est']
    e7a, e7b = ch['B1.4-drop3sd-E7']['pooled_first'], ch['B1.4-drop3sd-E7']['pooled']; e30a, e30b = ch['B1.4-drop3sd-E30']['pooled_first'], ch['B1.4-drop3sd-E30']['pooled']
    return [
        '- **D-B1-16 lib.split_assets unit bug (a bug found after the run; fix round 1; counted rerun).** lib.split_assets (batch L) takes the median step of the kline index as '
        'median(diff(index.asi8)) / 86400e9, which assumes a nanosecond index. Under pandas 3.0.5 the Binance kline index is in milliseconds, so the step comes out as 1e-06 days, '
        '"gap > 1.5 x step" holds on every row, and any daily move above 90% starts a new asset id without a gap. TRXUSDT rose 96% on 2024-12-03 with no gap and was split into '
        f'{lib_trx}; the second id had no Layer 0, so TRX\'s last year was out of the B1.1 alt block and the B1.4 pooled drop sample, and RESULTS_B1 printed the split as legitimate. '
        'The B10 rule splits only on a gap of 30 days or more or on a > 90% move across a gap. b1_crash.split_assets_b1 is a corrected copy (the step is the median gap in days from '
        'Timedelta seconds, independent of the index unit; the rest is lib\'s code); lib.py is batch L\'s file and is not edited. With it no alt splits (no alt has a gap of more than one day). '
        'Per 2.14 every arm of the affected entries (B1.1: 2 arms; B1.4: 4 arms, the open-interest arms included although they have no alt input) was rerun and counted (6 variant trials '
        'and one vault_open, 2.9); B1.2 and B1.3 have no alt input and were carried. Changes: alt block 541 -> 553 blocks; B1.1-F4b alt dLS '
        f"{a3:+.5f} -> {b3:+.5f}; B1.1-F3F4 alt dLS unchanged at -0.00002; pooled drop sample {e7a['triggers']} -> {e7b['triggers']} triggers, O/E E7 {e7a['ratio']['est']:.4f} -> {e7b['ratio']['est']:.4f}, "
        f"E30 {e30a['ratio']['est']:.4f} -> {e30b['ratio']['est']:.4f}. These are exactly the verifier's independent numbers. No verdict changed. Reported to the coordinator and batch L: B10 "
        '(every USDT pair, survivorship-free) relies on lib.split_assets through lib.binance_klines and would split any coin with a daily move above 90%; the same nanosecond arithmetic '
        'appears in lib.cex_quotes (stale_min) and lib.replay_book (t) on second-unit indexes (not used by B1).',
        '- **D-B1-17 Zero open-interest rows (a data defect, documented in fix round 1).** The Binance BTCUSDT metrics cache has '
        f"{oz['rows']} rows with sum_open_interest = 0 ({oz['first'][:10]}..{oz['last'][:10]}, on {oz['engine_days']} engine days) and {oz['nan_rows']} NaN rows. The registered flush rule reads a row <= 0 "
        'as missing (b1_crash.oi_flush_days: log of g.where(g > 0)), so no 60-minute change is formed across a zero row; this was in the registered code but was not stated in the data notes '
        f"or deviations. None of the {len(J['R14']['_flush_days'])} flush days falls on a day with a zero row. Read as log(0) instead, the zeros would give -inf 60-minute changes and "
        f"{un['flush_days']} flush days ({len(un['added'])} added, {un['added_on_a_zero_day']} of them on a day with a zero row), the count the verifier found with its own code; the verifier "
        'reproduced the registered 20 flush days only with the zeros masked. Nothing was rerun for this entry: the treatment is unchanged, only documented.',
    ]

def verification_log(J):
    fr = J['fix_round_1']; ch = fr['changes']; bt = fr['b13_tolerance']; oz = fr['oi_zero']
    s3 = J['R14']['B1.4-oiflush-E30']['s3']
    L = ['Adversarial verification of the registered run (4 findings, all minor). Each finding and what was done:', '',
         '| # | severity | finding | outcome | what was done |', '|---|---|---|---|---|']
    L.append('| 1 | minor | lib.split_assets (batch L) splits TRXUSDT at 2024-12-03 with no gap: under pandas 3 the kline index is in ms and the median step (computed for ns) is 1e-06 days, '
             'so any daily move above 90% starts a new id; TRX\'s last 371 rows dropped out of the B1.1 alt block and the B1.4 pooled drop sample | **fixed** (counted rerun, 2.14) | '
             'corrected copy split_assets_b1 in b1_crash.py (lib.py not edited); B1.1 and B1.4 rerun as 6 counted variant trials plus one vault_open; B1.2 and B1.3 carried; every number '
             f"without an alt input asserted identical ({fr['identity_differences']} differences); alt block 553 blocks, F4b alt dLS {ch['B1.1-F4b']['alts']['delta']['est']:+.5f}, F3F4 alt dLS "
             f"{ch['B1.1-F3F4']['alts']['delta']['est']:+.5f}, drop triggers {ch['B1.4-drop3sd-E7']['pooled']['triggers']}, O/E E7 {ch['B1.4-drop3sd-E7']['pooled']['ratio']['est']:.4f} and E30 "
             f"{ch['B1.4-drop3sd-E30']['pooled']['ratio']['est']:.4f}, as the verifier computed; no verdict changed; D-B1-16; reported to the coordinator and batch L (B10) |")
    L.append(f"| 2 | minor | {oz['rows']} zero sum_open_interest rows in the Binance metrics cache, silently treated as missing by the flush rule and not mentioned in the data notes | "
             '**fixed** (documented; no rerun needed) | the treatment (masked as missing) was already in the registered code and stays; D-B1-17 and the data and B1.4 notes give the count, '
             f"the dates, and the detection count under the log(0) reading ({oz['unmasked']['flush_days']} flush days vs 20, matching the verifier) |")
    L.append(f"| 3 | minor | B1.3's tolerance coded as abs(obs/pred - 1) <= 0.25; the literal reading abs(pred/obs - 1) <= 0.25 was not listed among the D-B1-8 interpretations | "
             '**fixed** (documented; no rerun needed) | D-B1-8 records the coded reading; both readings recounted from the stored cells: recalibrated '
             f"{bt['recal']['btc_cells']}/16 and {bt['recal']['btc_cells_alt']}/16, raw {bt['raw']['btc_cells']}/16 and {bt['raw']['btc_cells_alt']}/16, decades {f(bt['recal']['decade_share'], 2)} "
             f"and {f(bt['recal']['decade_share_alt'], 2)} (raw {f(bt['raw']['decade_share'], 2)} and {f(bt['raw']['decade_share_alt'], 2)}); no cell differs; the B1.3 verdict is the same |")
    L.append('| 4 | minor | D-B1-3\'s daily open-interest flush rule makes the trigger much rarer than the per-row wording; the only arm that met its in-window rule (oiflush-E30) depends on it; '
             'the in-window "CI below 1" should not be cited as evidence for a post-flush guard | **open: needs the owner\'s or coordinator\'s approval** (documented; the verdict does not depend on it) | '
             'the implementer cannot approve its own interpretation: D-B1-3 now says approval is pending; the verdict notes and consequences say the in-window result depends on the reading and is not '
             f"evidence for a post-flush guard or note; the S3 kill is stated to rest on one scored cluster (S3 trigger days {', '.join(s3.get('trigger_days', []))}; scored post-trigger origins only after "
             f"{', '.join(s3.get('scored_trigger_days', []))}); the arm stays failed whatever the approval |")
    L.append('')
    L.append('For the coordinator and batch L (not changed by B1, which may not edit lib.py): lib.split_assets needs the unit-independent step before B10 runs, since B10 applies the rule to every '
             'USDT pair and would otherwise split any coin with a daily move above 90% without a gap. Seen in passing: lib.cex_quotes computes stale_min from index.asi8 // 60e9 and lib.replay_book '
             'computes t from index.asi8 // 1e9, both assuming nanoseconds while lib.minutes and lib.cex_quotes return second-unit indexes under pandas 3 (stale_min is then always 0); B1 uses neither, '
             'B5 computes its own staleness.')
    return L

if __name__ == '__main__':
    finalize()
