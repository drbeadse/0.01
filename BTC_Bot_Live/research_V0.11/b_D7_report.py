"""research_V0.11 batch D7: writes out/D7/RESULTS_D7.md from out/D7/D7.json and out/trials.jsonl (no computation on data)."""
import os, sys, json, math
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out'); OUTD = os.path.join(OUT, 'D7')

def f(x, d=2, pct=False):
    if x is None: return 'n/a'
    if x == 'inf': return 'inf'
    if x == '-inf': return '-inf'
    if isinstance(x, bool): return 'yes' if x else 'no'
    if isinstance(x, int) and not pct: return f'{x:,}'
    x = float(x)
    if not math.isfinite(x): return 'inf' if x > 0 else '-inf'
    if pct: return f'{100 * x:.{d}f}%'
    return f'{x:,.{d}f}'

def yn(b): return 'yes' if b else 'no'
STREAMS = ('vol', 'spread', 'basis', 'tracking', 'feed')
PLANT_LABEL = dict(vol_x2='volatility doubling', spread_x2='2x spread', basis_20bp='20 bp basis jump')

def docstring_block():
    src = open(os.path.join(HERE, 'b_D7.py'), encoding='utf-8').read()
    a = src.index('D7.1 (D-D7-1)'); b = src.index('"""', a)
    return src[a:b].rstrip()

def main():
    R = json.load(open(os.path.join(OUTD, 'D7.json')))
    rows = [json.loads(l) for l in open(os.path.join(OUT, 'trials.jsonl'))]
    keys = R['keys']; kset = set(keys.values())
    _dg = os.path.join(OUTD, 'D7_1_diagnostics_posthoc.json')
    if os.path.exists(_dg): kset.add(json.load(open(_dg))['key'])
    trial_lines = [r for r in rows if r.get('key', '').split('|rerun')[0] in kset or r.get('key') == 'vault_open|research_V0.11|D7']
    A1, A2, A3, A4 = R['D71'], R['D72'], R['D73'], R['D74']
    L = []; w = L.append
    w('# RESULTS_D7: batch D7, monitors and simulator calibration (research_V0.11)\n\n')
    w(f"PREREG.md SHA-256 {R['prereg_sha256']} (checked before the run and after it: {'unchanged' if R['prereg_after'] == R['prereg_sha256'] else 'CHANGED'}). "
      f"Code: b_D7.py (the registered run; SHA-256 {R['code_sha256']['b_D7.py'][:16]}...), b_D7_report.py (this file). lib*.py not edited (hashes in the trial keys: "
      f"lib.py {R['code_sha256']['lib.py'][:12]}, lib_engine.py {R['code_sha256']['lib_engine.py'][:12]}, lib_stats.py {R['code_sha256']['lib_stats.py'][:12]}). "
      f"Runtime {R['elapsed_s'] / 60:.1f} min, one process (numba kernels; D7.4's engine runs one after another). No download. Run started {R['t_start']} UTC.\n\n")
    w('Section 21 of PREREG (D7.1-D7.4), deterministic entries (family `deterministic`, 2.9; section 14). Every number a decision rule reads comes from data '
      'before S3: D7.1 from CEX.IO quotes, Bitstamp and Binance minutes and the family equity of 2024-09-30..2025-12-08 (scales from the fit window '
      '2024-09-30..2025-06-30); D7.2 from V7ns daily returns to 2025-12-08. S3 (2025-12-09..2026-12-09) is reported beside, descriptive and kill-only: '
      'D7.1\'s S3 calm hours, D7.2\'s full calendar 2025, and the windows of D7.4\'s four 2025 starts. One `vault_open` trial is counted for the batch (2.9). '
      'D7 produces no crash result, so the L.1 borderline set (coordinator decision in RESULTS_L.md) does not apply. Consequences are shadow defaults, '
      'labels or owner proposals only (2.12); nothing live changes.\n\n')
    # ------------------------------------------------------------------ verdict
    d1 = A1['decision']; p2 = A2['primary']; g4 = A4['price']
    w('## Verdict\n\n| arm | what | verdict (PREREG rule) | key numbers |\n|---|---|---|---|\n')
    dl = '; '.join(f"{PLANT_LABEL[k]} {f(v['median_delay_ebh_h'], 0)} h vs {f(v['median_delay_cusum_h'], 0)} h ({'ok' if v['cond'] else 'worse by more than 20%'})" for k, v in d1['delays'].items())
    s3txt = ''
    if 'S3' in d1:
        s3txt = (f" S3 (kill-only): false alarms e-BH {f(d1['S3']['false_alarms_ebh'])} vs CUSUM {f(d1['S3']['false_alarms_cusum'])} a year; rule "
                 f"{'met' if d1['S3']['met'] else 'not met'} there" + ('; a pass that fails in S3 blocks the proposal until reviewed' if d1.get('S3_kill') else '') + '.')
    w(f"| D7.1 | multi-stream alarm control (continuous_learning-H12V) | {'passed: adopt e-BH (shadow default and owner proposal, 2.12)' if d1['met'] else 'failed: per-stream CUSUMs stay the planned budget'} | "
      f"false alarms a year across the 5 streams (pre-S3 calm bootstrap): e-BH {f(d1['false_alarms_ebh'])} vs CUSUM {f(d1['false_alarms_cusum'])} "
      f"({'ok' if d1['cond_false_alarms'] else 'more than the benchmark'}); median delays e-BH vs CUSUM: {dl}. The benchmark's realized total "
      f"{'is within' if d1['benchmark_within_6_page_cap'] else 'exceeds'} the 6-page cap.{s3txt} Neither arm keeps its own budget on the real streams: "
      f"the benchmark realizes {f(d1['false_alarms_cusum'] / 5., 0)}x its design total of 5 a year ({f(d1['false_alarms_cusum'] / 6., 0)}x the 6-page cap), e-BH "
      f"{f(d1['false_alarms_ebh'] / 5., 0)}x its nominal 5 a year (post-run diagnostic below). |\n")
    w(f"| D7.1-ref | reference arms (no decision) | ran | see the D7.1 tables (e-BH at 1 and 6 a year, e-Bonferroni, bootstrap-calibrated CUSUM) |\n")
    w(f"| D7.2 | walk-forward calibration of the simulator (goal_feasibility-H3) | {'passed: calibrated for goal cards' if p2['calibrated'] else 'failed: not calibrated; card bands widened by the observed misses'} | "
      f"8 PIT ranks (2018-2025, 2025 to 2025-12-08): KS p TWR {f(p2['ks_p_twr'], 3)}, MaxDD {f(p2['ks_p_maxdd'], 3)} (bar > 0.10); ranks outside [0.025, 0.975]: "
      f"TWR {p2['outside_twr']} {p2['misses_twr']}, MaxDD {p2['outside_maxdd']} {p2['misses_maxdd']} (bar: at most 2 over both); widening TWR x{f(p2['widening_twr'])}, MaxDD x{f(p2['widening_maxdd'])}. "
      f"Per-metric reading: {'calibrated' if p2['calibrated_per_metric_reading'] else 'not calibrated'} |\n")
    w(f"| D7.2-ref | the goal_feasibility simulator's own setting (block 60, 10,000 paths) | ran (no decision) | KS p TWR {f(A2['ref_L60']['ks_p_twr'], 3)}, MaxDD {f(A2['ref_L60']['ks_p_maxdd'], 3)}; "
      f"outside TWR {A2['ref_L60']['outside_twr']}, MaxDD {A2['ref_L60']['outside_maxdd']}; would be {'calibrated' if A2['ref_L60']['calibrated'] else 'not calibrated'} |\n")
    c1 = A3['bootstrap']['1']; nr = A3['note_rule']
    w(f"| D7.3 | drawdown-expectation card (sizing_risk_drawdown-H8V) | ran (output only, one counted run) | cap 1.0: P(drawdown >= 50% within 3 y) bootstrap {f(c1['dd50_3y']['p'], 1, True)} vs GBM "
      f"{f(A3['gbm_sim']['1']['dd50_3y']['p'], 1, True)} ({f(nr['diff_points'], 1)} points: the card {'uses the bootstrap numbers' if nr['use_bootstrap'] else 'may show either; the bootstrap numbers are given'}); "
      f"P(NAV below 50% of today within 3 y) {f(c1['below50_3y']['p'], 1, True)} |\n")
    w(f"| D7.4 | small-account friction (gap_verify_added_direction_notes-H2) | ran (output only) | TWR gap 85 vs 10,000 USD, price-dependent minimum: mean {f(g4['all_32']['mean'])} points, p10 {f(g4['all_32']['p10'])} "
      f"(32 starts as stated; 4 windows reach S3); pre-S3 28 windows: mean {f(g4['pre_S3_28']['mean'])}, p10 {f(g4['pre_S3_28']['p10'])} |\n")
    w(f"| D7.4-ref | fixed 10 USD minimum (no decision) | ran | mean {f(A4['fixed']['all_32']['mean'])}, p10 {f(A4['fixed']['all_32']['p10'])} (32); the source note's Q1: mean -0.55, p10 -1.57 |\n\n")
    # ------------------------------------------------------------------ D7.1
    w('## D7.1 continuous_learning-H12V: multi-stream alarm control\n\n')
    w(f"Hour grid {A1['first_hour']} to the last CEX.IO quote minute {A1['last_quote']}. Calm hours (all four hourly streams defined, no L1 condition within 24 h): "
      f"pre-S3 {f(A1['n_calm_hours']['pre'])} (fit window {f(A1['n_calm_hours']['fit'])}), S3 {f(A1['n_calm_hours']['S3'])}. L1 hours: L1a {A1['l1']['l1a']}, L1b {A1['l1']['l1b']}, "
      f"L1c {A1['l1']['l1c']}; hours within 24 h of one {A1['l1']['hours_near_l1']}. Tracking stream: v7z - V7ns daily returns {A1['tracking_days']['first']}..{A1['tracking_days']['last']} "
      f"(share of exactly-zero differences {f(A1['tracking_days']['share_zero'], 1, True)}). Mean block (hours): pre-S3 {f(A1['mean_block_h']['pre'], 0)}, S3 {f(A1['mean_block_h']['S3'], 0)}, fit {f(A1['mean_block_h']['fit'], 0)}.\n\n")
    Dz = A1['design']
    w('**Design (outcome-free except the fit-window scale).** z = e / s, s the SD of e over the fit window\'s calm hours. CUSUM threshold h from the Brook-Evans chain for '
      'the design ARL0 (iid N(0, 1)); calibrated h (reference) from a 1,000-year bootstrap path of the fit-window calm hours.\n\n')
    w('| stream | sides | obs a year | scale s | design shift delta (SD) | k | capped | h (Gaussian) | h (calibrated, ref) | e-detector shifts |\n|---|---|---|---|---|---|---|---|---|---|\n')
    for i, s in enumerate(STREAMS):
        w(f"| {s} | {'two' if s in ('basis', 'tracking', 'feed') else 'one (up)'} | {f(Dz['arl_obs'][i], 2)} | {f(A1['scale'][s], 4)} | {f(Dz['delta'][i], 3)} | {f(Dz['k'][i], 3)} | "
          f"{yn(Dz['capped'][i])} | {f(Dz['h'][i], 3)} | {f(A1['calibrated_h'][i], 3)} | {', '.join(f(x, 3) for x in Dz['DD'][i])} |\n")
    w(f"\ne-BH / e-Bonferroni single-stream threshold K / alpha (log): " + ', '.join(f"A = {f(A, 0)}/yr: {f(math.exp(t), 0)}" for A, t in zip(Dz['A_list'], Dz['logthr'])) + '. The tracking stream\'s M is multiplied by 24.\n\n')
    w('**Implementation check on iid N(0, 1) streams (outcome-free), false alarms a year (design: CUSUM 5; e-BH and e-Bonferroni at most A).**\n\n| arm | ' + ' | '.join(A1['arm_names']) + ' |\n|' + '---|' * (len(A1['arm_names']) + 1) + '\n')
    w('| iid | ' + ' | '.join(f(A1['iid_check'][a]['false_alarms_per_year'], 3) for a in A1['arm_names']) + ' |\n\n')
    for per, key in (('pre-S3 (decision)', 'fa_pre'), ('S3 (kill-only, descriptive)', 'fa_S3')):
        if key not in A1: continue
        FA = A1[key]
        w(f"**False alarms a year, 5,000 one-year bootstrap paths of the {per} calm hours.**\n\n| arm | total a year | alarm events a year | P(any alarm in a year) | " + ' | '.join(STREAMS) + ' |\n|' + '---|' * (4 + len(STREAMS)) + '\n')
        for a in A1['arm_names']:
            x = FA[a]
            w(f"| {a}{' (benchmark)' if a == 'cusum' else (' (primary)' if a == 'ebh_A5' else '')} | {f(x['false_alarms_per_year'], 3)} | {f(x['alarm_events_per_year'], 3)} | {f(x['p_any_alarm_within_year'], 3)} | "
              + ' | '.join(f(x['per_stream_per_year'][s], 3) for s in STREAMS) + ' |\n')
        w('\n')
    for per, key in (('pre-S3 (decision)', 'plants_pre'), ('S3 (kill-only, descriptive)', 'plants_S3')):
        if key not in A1: continue
        P = A1[key]
        w(f"**Delays (hours from the change start to the end of the alarm hour), 5,000 plants per change on {per} calm bootstrap paths; detectors from zero at the change.**\n\n"
          '| change | arm | median delay | share <= 24 h | share <= 72 h | detected within 336 h | p90 | confounded |\n|---|---|---|---|---|---|---|---|\n')
        for kind, lab in PLANT_LABEL.items():
            for a in A1['arm_names']:
                x = P[kind][a]
                w(f"| {lab} | {a} | {f(x.get('median_delay_h'), 0)} | {f(x.get('share_within_24h'), 3)} | {f(x.get('share_within_72h'), 3)} | {f(x.get('share_detected'), 3)} | "
                  f"{f(x.get('p90_delay_h'), 0)} | {x['n_confounded']} of {x['n_plants']} |\n")
        if 'basis_20bp' in P:
            w('\nBasis jump by sign (median delay, h): ' + '; '.join(f"{a}: +20 bp {f(P['basis_20bp'][a]['plus_20bp'].get('median_delay_h'), 0)}, -20 bp {f(P['basis_20bp'][a]['minus_20bp'].get('median_delay_h'), 0)}" for a in ('cusum', 'ebh_A5')) + '.\n')
        w('\n')
    w('**Decision (PREREG: adopt e-BH if its false alarms are <= the benchmark\'s and its delay is not worse by more than 20%).**\n\n| condition | e-BH (A = 5) | CUSUM | met |\n|---|---|---|---|\n')
    w(f"| false alarms a year | {f(d1['false_alarms_ebh'], 3)} | {f(d1['false_alarms_cusum'], 3)} | {yn(d1['cond_false_alarms'])} |\n")
    for k, v in d1['delays'].items():
        w(f"| median delay, {PLANT_LABEL[k]} (h) | {f(v['median_delay_ebh_h'], 0)} | {f(v['median_delay_cusum_h'], 0)} | {yn(v['cond'])} (ratio {f(v['ratio'], 2)}; bar 1.20) |\n")
    w(f"| **rule** | | | **{yn(d1['met'])}** |\n\n")
    if 'S3' in d1:
        s3 = d1['S3']
        w(f"S3 (kill-only): false alarms e-BH {f(s3['false_alarms_ebh'], 3)} vs CUSUM {f(s3['false_alarms_cusum'], 3)}; delays " + '; '.join(f"{PLANT_LABEL[k]} {f(v['median_delay_ebh_h'], 0)} vs {f(v['median_delay_cusum_h'], 0)} h" for k, v in s3['delays'].items())
          + f"; the rule is {'met' if s3['met'] else 'not met'} in S3" + (' (blocks the proposal until reviewed).' if d1.get('S3_kill') else '.') + '\n\n')
    RS = A1['real_series']
    w(f"**Alarms on the real hourly series (descriptive; zero start, restart after each alarm; real episodes included).** Pre-S3 {f(RS['years_pre'], 2)} years, S3 {f(RS['years_S3'], 2)} years.\n\n"
      '| arm | a year pre-S3 | a year S3 | pre-S3 by stream | S3 by stream |\n|---|---|---|---|---|\n')
    for a in A1['arm_names']:
        x = RS['arms'][a]
        w(f"| {a} | {f(x['per_year_pre'], 2)} | {f(x['per_year_S3'], 2)} | " + ', '.join(f"{s} {x['pre'][s]}" for s in STREAMS) + ' | ' + ', '.join(f"{s} {x['S3'][s]}" for s in STREAMS) + ' |\n')
    w('\n')
    DG = json.load(open(os.path.join(OUTD, 'D7_1_diagnostics_posthoc.json'))) if os.path.exists(os.path.join(OUTD, 'D7_1_diagnostics_posthoc.json')) else None
    if DG:
        w('**Post-run descriptive diagnostic (b_D7_diag.py, registered as a counted variant; it changes no verdict, label or number above).** The standardized streams over '
          'the calm hours of each window. Gaussian iid reference: SD 1, autocorrelation 0, share |z| > 3 = 0.27%, > 4 = 0.0063%, excess kurtosis 0.\n\n'
          '| window | stream | n | mean | SD | lag-1 ACF | sum ACF 1-24 | share abs z > 3 | > 4 | > 6 | max abs z | excess kurtosis |\n|---|---|---|---|---|---|---|---|---|---|---|---|\n')
        for wn in ('fit', 'held_out', 'pre_S3', 'S3'):
            for s in STREAMS:
                x = DG['windows'][wn][s]
                if 'sd' not in x: continue
                w(f"| {wn} | {s} | {f(x['n'])} | {f(x['mean'], 3)} | {f(x['sd'], 3)} | {f(x['acf1'], 3)} | {f(x['acf_sum_1_24'], 2)} | {f(x['share_abs_gt3'], 2, True)} | "
                  f"{f(x['share_abs_gt4'], 2, True)} | {f(x['share_abs_gt6'], 2, True)} | {f(x['max_abs'], 1)} | {f(x['excess_kurtosis'], 1)} |\n")
        w('\n')
    w('**Reading (written after the run; descriptive, it changes nothing above).** The PREREG rule fails on the delays: e-BH is slower than the benchmark by 22% for a '
      'volatility doubling and by 40% for a 2x spread, and equal for the basis jump. The rule also fails in S3. The larger finding is that neither arm is usable as designed. '
      'Both thresholds assume iid Gaussian standardized inputs: the CUSUM through its Brook-Evans design, the e-detector through its likelihood-ratio bound. '
      'On these streams the trailing-median baseline and a constant fit-window scale leave strong autocorrelation (lag-1 ACF about 0.75-0.92 for vol, spread and feed) and very heavy '
      'tails (basis, feed, spread). The spread and basis scales also widened after the fit window. The implementation check on iid data reproduces both designs, and the alarm '
      'counts on the real series match the bootstrap. The inflation therefore comes from the streams, not from the code. The per-stream bootstrap-calibrated '
      'CUSUM (continuous_learning-R6, reference) held its budget out of window for vol, basis, tracking and feed, but not for spread (about 180 a year pre-S3 and 400 in S3 against '
      '1). Its volatility threshold then detected almost no doublings within 14 days. A monitor design for V0.11 therefore needs a standardization that removes the persistence '
      '(for example a forecast-based scale with an intraday profile) and thresholds recalibrated on the bot\'s own recent series before either layer can keep a page budget. '
      'This is a proposal for the V0.11 design, not a tested rule. Per 2.12, no variant of D7.1 is retried in V0.11.\n\n')
    # ------------------------------------------------------------------ D7.2
    w('## D7.2 goal_feasibility-H3: walk-forward calibration of the simulator\n\n')
    w(f"V7ns daily returns (85 USD, cex0, batch L's benchmark days) from {A2['first_return']}. Per Y: stationary bootstrap of the returns to Y-12-31 only "
      '(Politis-White block, floor 10; 5,000 paths) over the next year\'s days; PIT of the realized TWR and MaxDD.\n\n')
    w('| Y | next year | train days | test days (last) | block | real TWR | sim TWR 2.5% / 50% / 97.5% | PIT TWR | real MaxDD | sim MaxDD 2.5% / 50% / 97.5% | PIT MaxDD |\n|---|---|---|---|---|---|---|---|---|---|---|\n')
    for r in A2['primary_rows'] + [dict(A2['full_2025_row'], _full=True)]:
        tq = r['sim_twr_q']; mq = r['sim_maxdd_q']
        lab = f"{r['test_year']}" + (' (full calendar, S3 overlap, reported)' if r.get('_full') else '')
        w(f"| {r['Y']} | {lab} | {f(r['n_train'])} | {r['n_test']} ({r['test_last']}) | {f(r['mean_block'], 1)} | {f(r['real_twr'], 1, True)} | {f(tq['q025'], 1, True)} / {f(tq['q50'], 1, True)} / {f(tq['q975'], 1, True)} | "
          f"{f(r['pit_twr'], 3)} | {f(r['real_maxdd'], 1, True)} | {f(mq['q025'], 1, True)} / {f(mq['q50'], 1, True)} / {f(mq['q975'], 1, True)} | {f(r['pit_maxdd'], 3)} |\n")
    w('\n| rank set | ranks | KS p TWR | KS p MaxDD | outside TWR | outside MaxDD | calibrated (pooled, primary) | calibrated (per metric) | widening TWR | widening MaxDD |\n|---|---|---|---|---|---|---|---|---|---|\n')
    for nm, x in (('primary: 2018-2025, 2025 to 2025-12-08', A2['primary']), ('2018-2024 only', A2['ranks_2018_2024']), ('with full calendar 2025 (S3, kill-only)', A2['with_full_2025']),
                  ('reference: block 60 days, 10,000 paths', A2['ref_L60'])):
        w(f"| {nm} | {x['n_ranks']} | {f(x['ks_p_twr'], 3)} | {f(x['ks_p_maxdd'], 3)} | {x['outside_twr']} {x['misses_twr']} | {x['outside_maxdd']} {x['misses_maxdd']} | {yn(x['calibrated'])} | "
          f"{yn(x['calibrated_per_metric_reading'])} | {f(x['widening_twr'])} | {f(x['widening_maxdd'])} |\n")
    w('\nWidening = the factor by which the simulated 2.5-97.5% band\'s half-width around its median must grow to cover the farthest miss (1 = no miss). '
      'With 8 ranks the KS test has little power (goal_feasibility-H3: "a fail is informative and a pass is not").\n\n')
    w('**Reading (written after the run; descriptive).** The rule is met: KS p 0.451 for TWR and 0.804 for MaxDD, and 2 misses (2018 TWR low, 2023 MaxDD shallow). It is met '
      'on the 7-rank set, with the full calendar 2025, and with the goal_feasibility block of 60 days. But with 8 ranks a pass is weak evidence. The MaxDD PITs since 2022 '
      '(0.92, 0.995, 0.81, 0.71) all lie in the upper half: the realized drawdowns of the last four years were shallower than the simulator expected from the more volatile '
      'earlier history. For the goal card this suggests that the bootstrap drawdown bands are conservative in the recent regime, not too narrow.\n\n')
    w('Reference rows (block 60 days, 10,000 paths):\n\n| next year | PIT TWR | PIT MaxDD |\n|---|---|---|\n')
    for r in A2['ref_L60_rows']: w(f"| {r['test_year']} | {f(r['pit_twr'], 3)} | {f(r['pit_maxdd'], 3)} |\n")
    w('\n')
    # ------------------------------------------------------------------ D7.3
    w('## D7.3 sizing_risk_drawdown-H8V: drawdown-expectation card\n\n')
    w(f"V7ns daily returns {A3['first']}..{A3['last']} ({f(A3['n'])} days, 85 USD, cex0); cap c = c x V7ns's exposure, the rest in cash at 0%. Stationary bootstrap "
      f"(Politis-White block {f(A3['mean_block'], 1)} days, floor 10; 5,000 paths of 6 years, the same paths for every cap). In brackets: Monte Carlo 95% intervals (they do not "
      'include the uncertainty of the 12-year history; the S1-only and S2-only rows below show that). GBM: daily log returns N(mu - s^2/2, s^2) at the stream\'s measured mean and SD '
      '(simulated, daily monitoring; closed form, continuous monitoring).\n\n')
    w('| cap | annual mean | annual SD | Sharpe | log drift a year |\n|---|---|---|---|---|\n')
    for c in ('1', '0.75', '0.5'):
        s = A3['stream'][c]; w(f"| {c} | {f(s['ann_mean'], 1, True)} | {f(s['ann_sd'], 1, True)} | {f(s['sr'])} | {f(s['log_drift_ann'], 1, True)} |\n")
    for title, pre in (('P(peak-to-trough drawdown >= d within T)', 'dd'), ('P(NAV ever below x of today\'s value within T)', 'below')):
        w(f"\n**{title}.**\n\n| cap | level | T | bootstrap [95% MC] | GBM simulated | GBM closed form | S1-only bootstrap | S2-only bootstrap |\n|---|---|---|---|---|---|---|---|\n")
        levels = (30, 50, 65) if pre == 'dd' else (70, 50, 35)
        for c in ('1', '0.75', '0.5'):
            for lv in levels:
                for y in (1, 3, 6):
                    k = f'{pre}{lv}_{y}y'; b = A3['bootstrap'][c][k]
                    cf = A3['gbm_closed'][c].get(k) if pre == 'below' else None
                    w(f"| {c} | {lv}% | {y} y | {f(b['p'], 1, True)} [{f(b['ci95'][0], 1, True)}, {f(b['ci95'][1], 1, True)}] | {f(A3['gbm_sim'][c][k]['p'], 1, True)} | "
                      f"{f(cf, 1, True) if cf is not None else 'n/a'} | {f(A3['S1_only'][c][k]['p'], 1, True)} | {f(A3['S2_only'][c][k]['p'], 1, True)} |\n")
    w('\nGBM closed form, ever (infinite horizon): ' + '; '.join(f"cap {c}: " + ', '.join(f"below {x}% {f(A3['gbm_closed'][c][f'below{x}_ever'], 1, True)}" for x in (70, 50, 35)) for c in ('1', '0.75', '0.5')) + '.\n\n')
    w(f"S1-only block {f(A3['S1_block'], 1)} days, S2-only block {f(A3['S2_block'], 1)} days. Note rule (sizing_risk_drawdown-H8V): bootstrap P(>= 50% drawdown within 3 y) at cap 1.0 = "
      f"{f(nr['boot_p_dd50_3y_cap1'], 1, True)}, GBM {f(nr['gbm_p_dd50_3y_cap1'], 1, True)}, difference {f(nr['diff_points'], 1)} points -> "
      f"{'more than 10 points: the card must use the bootstrap numbers' if nr['use_bootstrap'] else 'within 10 points'}.\n\n")
    w('**The owner\'s card in its two-number form (sizing_risk_drawdown-R4), from the bootstrap:**\n\n| cap | P(NAV ever below 50% of today, 3 y) | P(some drawdown >= 50%, 3 y) | P(NAV below 50%, 6 y) | P(some drawdown >= 50%, 6 y) |\n|---|---|---|---|---|\n')
    for c in ('1', '0.75', '0.5'):
        b = A3['bootstrap'][c]; w(f"| {c} | {f(b['below50_3y']['p'], 1, True)} | {f(b['dd50_3y']['p'], 1, True)} | {f(b['below50_6y']['p'], 1, True)} | {f(b['dd50_6y']['p'], 1, True)} |\n")
    w('\nThese are in-sample resamples of 2014-2025 V7ns history (grade P, descriptive), not a forecast.\n\n')
    # ------------------------------------------------------------------ D7.4
    w('## D7.4 gap_verify_added_direction_notes-H2: small-account friction\n\n')
    w('V7ns (cex0, range bid on, short 0, no interest) from each quarterly start, 1-year windows, at 85 and 10,000 USD. Gap = TWR(85) - TWR(10,000) in points. '
      'Primary: the price-dependent minimum max(10 USD, 0.00026 BTC x price) at both sizes; reference: the fixed 10 USD minimum.\n\n')
    w('| summary | rule | n | mean | p10 | median | p90 | share < 0 | min | max |\n|---|---|---|---|---|---|---|---|---|---|\n')
    for mr in ('price', 'fixed'):
        for nm, k in (('32 starts as stated (4 reach S3)', 'all_32'), ('28 pre-S3 windows', 'pre_S3_28')):
            x = A4[mr][k]
            w(f"| {nm} | {mr} | {x['n']} | {f(x['mean'])} | {f(x['p10'])} | {f(x['median'])} | {f(x['p90'])} | {f(x['share_negative'], 0, True)} | {f(x['min'])} | {f(x['max'])} |\n")
    q = A4['note_q1_reference']
    w(f"\nSource note's Q1 ({q['setting']}): mean {q['mean']}, median {q['median']}, p10 {q['p10']}, p90 {q['p90']}, worse in {int(q['share_worse'] * 100)}% of starts. "
      f"Note rule (mean below -1 point -> subtract it from the no-deposit planning rows): 32 starts {yn(A4['note_rule_mean_below_minus1']['all_32'])}, pre-S3 28 {yn(A4['note_rule_mean_below_minus1']['pre_S3_28'])}.\n\n")
    w('| start | reaches S3 | TWR 85 (price) | TWR 10,000 (price) | gap (price) | orders 85 / 10,000 (price) | gap (fixed 10 USD) |\n|---|---|---|---|---|---|---|\n')
    for r in A4['rows']:
        p = r['price']; fx = r['fixed']
        w(f"| {r['start']} | {yn(r['reaches_S3'])} | {f(p['twr_85'], 2, True)} | {f(p['twr_10000'], 2, True)} | {f(p['gap_pts'])} | {p['orders_85']} / {p['orders_10000']} | {f(fx['gap_pts'])} |\n")
    w('\n')
    # ------------------------------------------------------------------ deviations
    w('## Deviations (2.14) and choices PREREG leaves open\n\n')
    w('All choices below were fixed in the b_D7.py docstring before the registered run; none was changed after an outcome was seen. Readings that depart from, '
      'or add to, the literal PREREG text:\n\n')
    w('- **D-D7-R1 (D7.1, e-BH level).** PREREG names "e-detectors with e-BH (error-over-patience control)" without a level. The primary level is the benchmark\'s own design total '
      '(5 false alarms a year: 5 streams x 1/ARL0), so both arms promise the same budget; 1 and 6 a year (the page cap) are reported. The Dandapanthula-Ramdas paper could not be read '
      'from this machine (arxiv.org is not an allowed host), so the multi-stream algorithm is this reading: per-stream mixture e-CUSUMs, e-BH over the current values every hour, a flagged '
      'stream restarts.\n')
    w('- **D-D7-R2 (D7.1, feed and tracking streams).** PREREG lists the streams and sources but not their statistics: feed = Bitstamp against USD-adjusted Binance, tracking = v7z - V7ns daily '
      'returns (batch L\'s family equity), EWMA tracking-error standardized; both carry no planted change and a generic 1-SD design shift.\n')
    w('- **D-D7-R3 (D7.1, plants on bootstrap paths).** "Block-bootstrapped calm periods with planted ..." is read as planting into the bootstrap paths (D3.4 planted on the real series). '
      'The baseline\'s absorption of a lasting change is emulated on the path (D-D7-3). Delay ties are resolved at hourly resolution, so a 1-hour against a 2-hour median is a 100% difference.\n')
    w('- **D-D7-R4 (D7.2, 2025 and the miss count).** 2025\'s year is cut at 2025-12-08 for the decision (342 days); the full calendar 2025 is reported, kill-only. "No more than two ranks '
      'outside [0.025, 0.975]" is read over both metrics together (the stricter reading); the per-metric reading is reported. The bootstrap follows 2.8 (Politis-White block, floor 10, '
      '5,000 draws), since the entry names no other; the goal_feasibility simulator\'s own block 60 is a counted reference.\n')
    w('- **D-D7-R5 (D7.3, caps).** "Exposure caps 1.0 / 0.75 / 0.5 of V7ns" is read as a fixed fraction of V7ns\'s exposure (r_c = c r, cash at 0%), Derivation 3\'s fraction c; the x '
      'levels of "P(NAV ever below x)" are Derivation 3\'s 0.70, 0.50 and 0.35.\n')
    w('- **D-D7-R6 (D7.4, S3 windows).** The 32 stated starts include 2025\'s four, whose 1-year windows reach S3 (section 14: results on S3 are reported as kill-only); both the 32-window '
      'and the 28 pre-S3-window figures are given. Both sizes use the price-dependent minimum ("the engine with the price-dependent minimum hook").\n')
    w('- **D-D7-R7 (counting).** Three counted reference trials (D7.1-ref, D7.2-ref, D7.4-ref, kind `variant`) were added beside the four entries, so every reported variant is in the register.\n'
      '- **D-D7-R8 (post-run diagnostic).** After the registered run, b_D7_diag.py computed descriptive statistics of the D7.1 standardized streams (autocorrelation, tails) to explain why both arms miss their budgets. It was registered before it ran as a counted variant (D7.1-diag). It reads the same data and changes no verdict, label or number of the run.\n\n')
    w('The full text of the choices (b_D7.py docstring):\n\n```\n' + docstring_block() + '\n```\n\n')
    # ------------------------------------------------------------------ trials
    w('## Trial records (2.9)\n\nout/trials.jsonl (written through trials.Trials as research_V0.06/r_v006.py::count_vault). Batch D7 registered:\n\n'
      '| kind | family | name | status | key (first 16) | note |\n|---|---|---|---|---|---|\n')
    for r in trial_lines:
        w(f"| {r.get('kind')} | {r.get('family')} | {r.get('name')} | {r.get('status')} | {str(r.get('key'))[:16]} | {str(r.get('note') or '')[:160]} |\n")
    w(f"\nKeys: " + ', '.join(f"{k} {v}" for k, v in keys.items()) + '.\n\n')
    w('## Files\n\n- research_V0.11/b_D7.py (the registered run), b_D7_diag.py (post-run descriptive diagnostic of the D7.1 streams, a counted variant), b_D7_report.py (this file)\n'
      '- out/D7/D7.json (all numbers), out/D7/D7_1_diagnostics_posthoc.json, out/D7/run_log.txt, out/D7/RESULTS_D7.md\n'
      '- inputs read: batch L\'s benchmark pickles cache/bench_V7ns_85_cex0_2014-01-01.pkl and cache/bench_v7z_85_cex0_2014-01-01.pkl (hashes checked against out/bench.sha256), '
      'the read-only store (Bitstamp minutes, alt_day Binance and CEX.IO), the engine inputs of batch L (cache/I.pkl, F.pkl, trips.pkl)\n')
    open(os.path.join(OUTD, 'RESULTS_D7.md'), 'w').write(''.join(L))
    print('wrote', os.path.join(OUTD, 'RESULTS_D7.md'))

if __name__ == '__main__':
    main()
