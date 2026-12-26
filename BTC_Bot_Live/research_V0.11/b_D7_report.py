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

def sha(p):
    import hashlib
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()

def robustness(A1):
    """Fix round 1 (verification finding 1): the D7.1 decision re-read under every reading the verifier named, by arithmetic on the
    registered rows of D7.json (fa_pre, plants_pre). No new computation on data, no new trial."""
    P = A1['plants_pre']; FA = A1['fa_pre']
    def med(kind, arm):
        v = P[kind][arm]['median_delay_h']
        return math.inf if v == 'inf' else float(v)
    rows = []
    for bench, blab in (('cusum', 'Gaussian CUSUM (registered benchmark)'), ('cusum_cal', 'bootstrap-calibrated CUSUM (D7.1-ref)')):
        for rule, rlab, bar in (('prereg', "PREREG: false alarms <= the benchmark's, delays <= 1.20 x", 1.20),
                                ('note', 'source note: false pages <= 6 a year, delays <= 1.25 x', 1.25)):
            for A in (5, 1, 6):
                arm = f'ebh_A{A}'
                fa_e = FA[arm]['false_alarms_per_year']; fa_b = FA[bench]['false_alarms_per_year']
                fa_bar = fa_b if rule == 'prereg' else 6.0
                fa_ok = fa_e <= fa_bar
                conds = {}
                for kind in PLANT_LABEL:
                    me, mb = med(kind, arm), med(kind, bench)
                    r = (0.0 if math.isfinite(me) else 1.0) if math.isinf(mb) else me / mb
                    conds[kind] = dict(ebh=me, bench=mb, ratio=r, ok=bool(r <= bar + 1e-12))
                met = fa_ok and all(c['ok'] for c in conds.values())
                fails = (['false alarms'] if not fa_ok else []) + [PLANT_LABEL[k] for k, c in conds.items() if not c['ok']]
                rows.append(dict(bench=bench, blab=blab, rule=rule, rlab=rlab, bar=bar, A=A, fa_e=fa_e, fa_b=fa_b, fa_bar=fa_bar, fa_ok=fa_ok,
                                 conds=conds, met=met, fails=fails))
    # the registered reading must reproduce the registered decision exactly
    d1 = A1['decision']
    r0 = [r for r in rows if r['bench'] == 'cusum' and r['rule'] == 'prereg' and r['A'] == 5][0]
    assert r0['met'] == d1['met'] and r0['fa_ok'] == d1['cond_false_alarms']
    for k, v in d1['delays'].items():
        assert r0['conds'][k]['ok'] == v['cond'] and abs(r0['conds'][k]['ratio'] - v['ratio']) < 1e-12
    return rows

def ratio_txt(c):
    if math.isinf(c['bench']) and math.isfinite(c['ebh']): return f"{f(c['ebh'], 0)}/inf"
    return f"{f(c['ebh'], 0)}/{f(c['bench'], 0)} = {c['ratio']:.2f}"

def main():
    R = json.load(open(os.path.join(OUTD, 'D7.json')))
    rows = [json.loads(l) for l in open(os.path.join(OUT, 'trials.jsonl'))]
    keys = R['keys']; kset = set(keys.values())
    _dg = os.path.join(OUTD, 'D7_1_diagnostics_posthoc.json')
    if os.path.exists(_dg): kset.add(json.load(open(_dg))['key'])
    trial_lines = [r for r in rows if r.get('key', '').split('|rerun')[0] in kset or r.get('key') == 'vault_open|research_V0.11|D7']
    A1, A2, A3, A4 = R['D71'], R['D72'], R['D73'], R['D74']
    # fix round 1: documentation only; the registered outputs must be the ones the verifier read
    FIX1_REGISTERED = {'out/D7/D7.json': 'a158a496089bb2396c112c72a45a25882c125d1c5d9c667a66b536b56705dc58',
                       'out/D7/D7_1_diagnostics_posthoc.json': '5a31d90595b0368b6d914ea4e31b3194eaed15be82b695edbb49c3d4f244ce3d',
                       'b_D7.py': '36e91bd3d84552f160587c520087213ad3cc1a0ab93dbae479bcf1165c90b5c7',
                       'b_D7_diag.py': 'e8ccd4813a2ee00a92e2af4f62e2a05e796a8623b21e5d4424a77e8fee7fb7ac'}
    fix_same = {p: sha(os.path.join(HERE, p)) == h for p, h in FIX1_REGISTERED.items()}
    assert all(fix_same.values()), fix_same
    assert R['code_sha256']['b_D7.py'] == FIX1_REGISTERED['b_D7.py']
    prereg_now = sha(os.path.join(HERE, 'PREREG.md'))
    prereg_file = open(os.path.join(OUT, 'prereg.sha256')).read().split()[0]
    assert prereg_now == prereg_file == R['prereg_sha256'], 'PREREG.md changed'
    ROB = robustness(A1)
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
    import datetime as _dt
    w(f"**Fix round 1** (adversarial verifier, 7 minor findings; Verification log below), rendered {_dt.datetime.now(_dt.timezone.utc).strftime('%Y-%m-%d %H:%M')} UTC. "
      'Documentation only: no computation was rerun, so no number of the registered run changed, no verdict changed and no trial was added. '
      'The new text and the D7.1 robustness table are arithmetic on the registered rows of D7.json. '
      f"Checked at rendering: PREREG.md SHA-256 {prereg_now[:16]}... = out/prereg.sha256 (unchanged); b_D7.py {FIX1_REGISTERED['b_D7.py'][:12]}, b_D7_diag.py "
      f"{FIX1_REGISTERED['b_D7_diag.py'][:12]}, D7.json {FIX1_REGISTERED['out/D7/D7.json'][:12]} and D7_1_diagnostics_posthoc.json "
      f"{FIX1_REGISTERED['out/D7/D7_1_diagnostics_posthoc.json'][:12]} are the registered files (asserted). b_D7_report.py was edited to add the fix-round text "
      f"(SHA-256 now {sha(os.path.abspath(__file__))[:12]}; the registered rendering was fb14412a364e). The edits are: the D7.1 verdict line, the S3-informed label of the calm-hour thresholds, "
      'the robustness table under the D7.1 decision, two sentences in the D7.1 reading, the history-uncertainty sentence under the D7.3 card, D-D7-R9 and the Verification log.\n\n')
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
      f"{f(d1['false_alarms_ebh'] / 5., 0)}x its nominal 5 a year (post-run diagnostic below). "
      f"The fail holds under every reading checked ({len(ROB)} readings: the Gaussian and the bootstrap-calibrated benchmark, A = 1, 5 and 6, PREREG's rule and the source note's "
      f"6-page / 25% rule; met in {sum(r['met'] for r in ROB)}); the 2x-spread condition alone decides it in every reading; the volatility condition is borderline "
      f"({f(d1['delays']['vol_x2']['median_delay_ebh_h'], 0)} vs {f(d1['delays']['vol_x2']['median_delay_cusum_h'], 0)} h, one hour at hourly resolution; fix round 1). |\n")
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
    n_grid = A1['n_calm_hours']['pre'] + A1['n_calm_hours']['S3']
    w('**S3-informed thresholds (2.3), calm-hour definition only (fix round 1).** The L1 thresholds that define the calm hours come from D3.4 and venue_counterparty_risk Q5: '
      'the 40 bp of L1a and the 50 bp of L1b are the venue-guard thresholds that PREREG 2.3 labels S3-informed (set from the 801-day quote file with the 2026-10-29/30 and '
      '2026-11-21 episodes in view); the 25 bp of L1c comes from the same quote study and is labelled S3-informed here as well. In D7.1 they only decide which hours count as calm '
      f"({A1['l1']['hours_near_l1']} hours within 24 h of an L1 hour are left out, against {f(n_grid)} calm hours kept over the whole grid). Through that exclusion they shape the "
      'fit-window scales and the bootstrap pools, but no decision threshold, design shift or pass bar uses them, and they are not judged as alarms here, so the sensitivity grid that 2.3 '
      'prescribes where these thresholds are themselves evaluated (B5.6, D3.2) is not run for D7.1.\n\n')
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
    # fix round 1: robustness of the fail (verification findings 1 and 2)
    assert all('2x spread' in r['fails'] for r in ROB) and not any(r['met'] for r in ROB)
    assert all(r['conds']['vol_x2']['ok'] for r in ROB if r['rule'] == 'note' and r['bench'] == 'cusum' and r['A'] in (5, 6))
    assert 10. <= 1.2 * d1['delays']['vol_x2']['median_delay_cusum_h'] < d1['delays']['vol_x2']['median_delay_ebh_h']
    w('**Robustness of the fail (fix round 1; arithmetic on the registered pre-S3 rows above, no new run, no new trial).** The benchmark as built does not meet its own '
      f"PREREG specification on these streams (ARL0 = 1 year and at most 6 pages a year: it realizes {f(d1['false_alarms_cusum'], 1)} a year against a design of 5), so the registered "
      'decision compares two arms that are both about 100x over budget. The table re-reads the decision against the bootstrap-calibrated CUSUM (the reference arm closest to '
      f'"ARL0 = 1 year" on these data, although it too realizes {f(A1["fa_pre"]["cusum_cal"]["false_alarms_per_year"], 1)} a year, {f(A1["fa_pre"]["cusum_cal"]["per_stream_per_year"]["spread"], 1)} of them on spread), at A = 1, 5 and 6, and under the source note\'s own rule '
      '(continuous_learning-H12V: total false pages <= 6 a year and every median delay within 25% of the benchmark). Delay cells are e-BH / benchmark median hours = ratio.\n\n'
      '| benchmark | rule | e-BH level A | false alarms e-BH / bar | false-alarm condition | volatility doubling | 2x spread | 20 bp basis jump | met | fails on |\n'
      '|---|---|---|---|---|---|---|---|---|---|\n')
    for r in ROB:
        c = r['conds']
        w(f"| {r['blab']} | {r['rlab']} | {r['A']}{' (primary)' if r['A'] == 5 and r['bench'] == 'cusum' and r['rule'] == 'prereg' else ''} | {f(r['fa_e'], 1)} / {f(r['fa_bar'], 1)} | "
          f"{yn(r['fa_ok'])} | {ratio_txt(c['vol_x2'])} ({yn(c['vol_x2']['ok'])}) | {ratio_txt(c['spread_x2'])} ({yn(c['spread_x2']['ok'])}) | "
          f"{ratio_txt(c['basis_20bp'])} ({yn(c['basis_20bp']['ok'])}) | {yn(r['met'])} | {', '.join(r['fails'])} |\n")
    vx = d1['delays']['vol_x2']; sx = d1['delays']['spread_x2']
    pv = A1['plants_pre']
    w(f"\ninf: the calibrated CUSUM's median volatility-doubling delay is infinite (it detects {f(pv['vol_x2']['cusum_cal']['share_detected'], 1, True)} of the doublings within 336 h), "
      'so any finite e-BH median meets that condition. "Pages" in the source note\'s rule are read as the total false alarms a year; alarm events (hours with at least one alarm) give '
      f"the same answer (e-BH: A = 5 {f(A1['fa_pre']['ebh_A5']['alarm_events_per_year'], 1)}, A = 1 {f(A1['fa_pre']['ebh_A1']['alarm_events_per_year'], 1)}, "
      f"A = 6 {f(A1['fa_pre']['ebh_A6']['alarm_events_per_year'], 1)} a year, all > 6).\n")
    w(f"\n**The D7.1 fail holds against the Gaussian benchmark, against the bootstrap-calibrated benchmark, at A = 1, 5 and 6, and under the source note's rule: met in "
      f"{sum(r['met'] for r in ROB)} of {len(ROB)} readings.** The 2x-spread condition alone decides the fail: it fails in every reading (registered: {f(sx['median_delay_ebh_h'], 0)} vs "
      f"{f(sx['median_delay_cusum_h'], 0)} h, ratio {sx['ratio']:.2f} against 1.20). The volatility-doubling condition is borderline and is not needed for the verdict: "
      f"{f(vx['median_delay_ebh_h'], 0)} vs {f(vx['median_delay_cusum_h'], 0)} h (ratio {vx['ratio']:.2f} against 1.20) is one hour at hourly resolution (10 h would have passed), "
      'it passes under the source note\'s 25% margin at A = 5 and 6, and it moves with Monte Carlo noise: the verifier\'s independent 2,000-plant run gave 12 vs 9 h with the '
      'registered absorption emulation and 11 vs 9 h without it, while its spread medians reproduced 28 vs 20 h exactly in every variant. Each arm\'s median is also taken over its '
      f"own non-confounded plants, so the two medians are over slightly different plant sets (confounded plants, CUSUM / e-BH A = 5: volatility "
      f"{pv['vol_x2']['cusum']['n_confounded']} / {pv['vol_x2']['ebh_A5']['n_confounded']}, spread {pv['spread_x2']['cusum']['n_confounded']} / "
      f"{pv['spread_x2']['ebh_A5']['n_confounded']}, basis {pv['basis_20bp']['cusum']['n_confounded']} / {pv['basis_20bp']['ebh_A5']['n_confounded']} of 5,000; D-D7-3 as registered).\n\n")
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
    iid = A1['iid_check']; fit_tr = DG['windows']['fit']['tracking'] if DG else None
    w('**Added to the reading in fix round 1 (verification findings 3 and 5; descriptive, changes nothing above).** '
      f"(a) \"The same budget\" (D-D7-R1, A = 5) is the same nominal budget, not the same effective false-alarm rate. On the iid N(0, 1) check the CUSUM realizes "
      f"{f(iid['cusum']['false_alarms_per_year'], 2)} a year (its design 5) while e-BH at A = 5 realizes {f(iid['ebh_A5']['false_alarms_per_year'], 2)} a year, about "
      f"{iid['cusum']['false_alarms_per_year'] / iid['ebh_A5']['false_alarms_per_year']:.0f}x fewer (at A = 6: {f(iid['ebh_A6']['false_alarms_per_year'], 2)}): the e-detector's "
      'bound is conservative. Part of e-BH\'s longer delays therefore follows by construction from its lower effective false-alarm rate. A comparison at equal realized rates was '
      'not registered and is not run here (its level would be chosen after the outcome was seen). '
      f"(b) The tracking stream does nothing by construction: a design defect of D-D7-R2. The EWMA (lambda 0.94) tracking-error variance decays geometrically through runs of "
      f"exactly-zero v7z - V7ns differences ({f(A1['tracking_days']['share_zero'], 1, True)} of days), so the first non-zero difference after a run gives a very large z. The fit-window SD "
      f"of z is therefore {f(A1['scale']['tracking'], 2)}, and the stream standardized by it is near zero almost always, with rare spikes"
      + (f" (fit window: excess kurtosis {f(fit_tr['excess_kurtosis'], 1)}, max |z| {f(fit_tr['max_abs'], 1)})" if fit_tr else '') +
      f". It gives {f(A1['fa_pre']['cusum']['per_stream_per_year']['tracking'], 2)} alarms a year pre-S3 (bootstrap; the same for every e-BH arm) and "
      f"{f(A1['fa_S3']['cusum']['per_stream_per_year']['tracking'], 2)} in S3. No change is planted on it, so no delay and no verdict depends on it and no rerun is needed, but it is useless "
      'as a monitor input. Any V0.11 monitor of the family tracking error must avoid this, for example with a floor on sigma or a scale estimated on non-zero days only '
      '(compare the winsorized EWMA of continuous_learning-H10V).\n\n')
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
    b1 = A3['bootstrap']['1']['dd50_3y']
    w(f"**History uncertainty dominates (fix round 1, verification finding 7).** The bracketed intervals are Monte Carlo (Wilson) intervals, not the bootstrap intervals over the "
      f"12-year history that the source note asks for; they leave out the uncertainty of the history itself, which is far larger. At cap 1, P(some drawdown >= 50% within 3 y) is "
      f"{f(b1['p'], 1, True)} [{f(b1['ci95'][0], 1, True)}, {f(b1['ci95'][1], 1, True)}] from the whole history, but {f(A3['S1_only']['1']['dd50_3y']['p'], 1, True)} from S1 alone and "
      f"{f(A3['S2_only']['1']['dd50_3y']['p'], 1, True)} from S2 alone. A card that shows one number should show the S1-only / S2-only range beside it.\n\n")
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
      '- **D-D7-R8 (post-run diagnostic).** After the registered run, b_D7_diag.py computed descriptive statistics of the D7.1 standardized streams (autocorrelation, tails) to explain why both arms miss their budgets. It was registered before it ran as a counted variant (D7.1-diag). It reads the same data and changes no verdict, label or number of the run.\n'
      '- **D-D7-R9 (fix round 1, documentation only).** The adversarial verifier\'s 7 minor findings were answered by text and by a table that re-reads the registered D7.1 rows '
      '(Verification log). No computation on data was rerun and no trial was added: every added number is read from the registered D7.json and D7_1_diagnostics_posthoc.json '
      '(both asserted unchanged at rendering). The re-readings cannot change a verdict: the registered D7.1 rule had already failed, and none of the re-readings meets its rule. '
      'Two design points of the registered run are now named as defects or limits, not fixed: the tracking stream\'s collapsing EWMA scale (D-D7-R2) and the unequal effective '
      'false-alarm rates behind the equal nominal budget (D-D7-R1). The S3-informed label of the L1 calm-hour thresholds (2.3) was missing and is added.\n\n')
    w('The full text of the choices (b_D7.py docstring):\n\n```\n' + docstring_block() + '\n```\n\n')
    # ------------------------------------------------------------------ verification log
    rc = [r for r in ROB if r['bench'] == 'cusum_cal' and r['rule'] == 'prereg' and r['A'] == 5][0]
    rn = [r for r in ROB if r['bench'] == 'cusum' and r['rule'] == 'note' and r['A'] == 5][0]
    ra1 = [r for r in ROB if r['bench'] == 'cusum' and r['rule'] == 'prereg' and r['A'] == 1][0]
    ra6 = [r for r in ROB if r['bench'] == 'cusum' and r['rule'] == 'prereg' and r['A'] == 6][0]
    w('## Verification log\n\nFix round 1 (adversarial verifier of D7; 7 findings, all minor). Each finding and its outcome. No finding changed a number of the registered run or a verdict; '
      'nothing was rerun (D-D7-R9).\n\n| # | severity | finding | outcome |\n|---|---|---|---|\n')
    VL = [
        ('minor', 'D7.1: the Gaussian Brook-Evans benchmark does not meet its own PREREG specification on the real streams (ARL0 = 1 year, at most 6 pages a year), so the decision compares two arms that are both about 100x over budget; RESULTS said the benchmark exceeds the cap but not that the fail holds under every reading.',
         f"Fixed: robustness table and a bold sentence under the D7.1 decision, and a clause in the verdict line. The fail holds in all {len(ROB)} readings: against the calibrated CUSUM e-BH fails the false-alarm condition "
         f"({f(rc['fa_e'], 1)} > {f(rc['fa_b'], 1)}) and the spread delay ({ratio_txt(rc['conds']['spread_x2'])}); at A = 1 it fails on delays (volatility {ratio_txt(ra1['conds']['vol_x2'])}, spread "
         f"{ratio_txt(ra1['conds']['spread_x2'])}), at A = 6 too (volatility {ratio_txt(ra6['conds']['vol_x2'])}, spread {ratio_txt(ra6['conds']['spread_x2'])}); under the source note's rule it fails on pages "
         f"({f(rn['fa_e'], 1)} > 6) and spread ({ratio_txt(rn['conds']['spread_x2'])} > 1.25). The verifier's numbers are reproduced exactly from D7.json."),
        ('minor', 'D7.1: the volatility-doubling delay condition is borderline (11 vs 9 h, ratio 1.22 against 1.20) and moves with Monte Carlo noise; the two arms\' medians are over different plant sets (each arm drops its own confounded plants).',
         'Fixed (text): the D7.1 decision now states that the 2x-spread condition alone decides the fail (it fails in every reading, asserted when the report is rendered) and that the volatility condition is borderline, '
         'quotes the verifier\'s independent 12 vs 9 h and 11 vs 9 h as theirs, and gives the confounded-plant counts per arm. No rerun: the verdict does not depend on the volatility condition.'),
        ('minor', 'D7.1: "the same budget" (D-D7-R1, A = 5) is not an equal effective false-alarm rate: on iid data e-BH at A = 5 is about 8x more conservative than the CUSUM, which by construction explains part of its longer delays.',
         f"Fixed: sentence (a) added to the D7.1 reading (iid: CUSUM {f(iid['cusum']['false_alarms_per_year'], 2)} a year vs e-BH A = 5 {f(iid['ebh_A5']['false_alarms_per_year'], 2)}; the verifier's independent check 4.86 vs 0.63). "
         'A comparison at equal realized rates is not run (it would set a level after the outcome was seen).'),
        ('minor', 'D7.1: the L1 thresholds that define the calm hours (40 bp, 50 bp, 25 bp from D3.4 and venue_counterparty_risk Q5) are S3-informed under PREREG 2.3, and RESULTS_D7 did not say so.',
         'Fixed: an "S3-informed thresholds (2.3), calm-hour definition only" paragraph at the top of D7.1. The 25 bp of L1c, which 2.3 does not name, is labelled S3-informed too because it comes from the same quote study. '
         f"They affect only which hours count as calm ({A1['l1']['hours_near_l1']} hours left out); no decision threshold uses them."),
        ('minor', 'D7.1: the tracking stream does nothing by construction: the EWMA tracking-error SD collapses during runs of exactly-zero v7z - V7ns differences, z explodes, and the fit-window scale is huge.',
         f"Fixed (text): sentence (b) added to the D7.1 reading. It names this as a design defect of D-D7-R2 that any V0.11 monitor of the family tracking error must avoid (a floor on sigma or a scale on non-zero days only). "
         f"The mechanism was confirmed in b_D7.py (the variance recursion decays by 0.94 a day on zero days). Numbers: zero days {f(A1['tracking_days']['share_zero'], 1, True)}, scale {f(A1['scale']['tracking'], 2)}, "
         f"{f(A1['fa_pre']['cusum']['per_stream_per_year']['tracking'], 2)} alarms a year pre-S3 and {f(A1['fa_S3']['cusum']['per_stream_per_year']['tracking'], 2)} in S3. No rerun: no change is planted on the stream."),
        ('minor', 'D7.2: the primary uses the PREREG 2.8 block (Politis-White, floor 10), while the goal cards\' simulator uses block 60, and the 8-rank set includes 2025 cut at 2025-12-08 although PREREG says "2025 is reported"; both are disclosed in D-D7-R4 and every alternative reading also passes.',
         f"No change needed (the verifier asks for none): D-D7-R4 and the rank-set table already give the block-60 reference (KS p {f(A2['ref_L60']['ks_p_twr'], 3)} / {f(A2['ref_L60']['ks_p_maxdd'], 3)}), "
         f"the 2018-2024 ranks ({f(A2['ranks_2018_2024']['ks_p_twr'], 3)} / {f(A2['ranks_2018_2024']['ks_p_maxdd'], 3)}) and the full calendar 2025 ({f(A2['with_full_2025']['ks_p_twr'], 3)} / {f(A2['with_full_2025']['ks_p_maxdd'], 3)}); "
         'all are calibrated, and the D7.2 reading already says that with 8 ranks a pass is weak evidence. The "calibrated" label stands.'),
        ('minor', 'D7.3: the source note asks for bootstrap intervals; the brackets are Monte Carlo Wilson intervals that leave out the uncertainty of the 12-year history (disclosed, with S1-only and S2-only rows beside).',
         f"No change needed. The optional addition was made: a 'History uncertainty dominates' sentence under the owner's card (cap 1, 3 y, drawdown >= 50%: {f(b1['p'], 1, True)} pooled vs "
         f"{f(A3['S1_only']['1']['dd50_3y']['p'], 1, True)} S1-only and {f(A3['S2_only']['1']['dd50_3y']['p'], 1, True)} S2-only)."),
    ]
    for i, (sev, what, out) in enumerate(VL, 1):
        w(f"| {i} | {sev} | {what} | {out} |\n")
    w('\n')
    # ------------------------------------------------------------------ trials
    w('## Trial records (2.9)\n\nout/trials.jsonl (written through trials.Trials as research_V0.06/r_v006.py::count_vault). Batch D7 registered:\n\n'
      '| kind | family | name | status | key (first 16) | note |\n|---|---|---|---|---|---|\n')
    for r in trial_lines:
        w(f"| {r.get('kind')} | {r.get('family')} | {r.get('name')} | {r.get('status')} | {str(r.get('key'))[:16]} | {str(r.get('note') or '')[:160]} |\n")
    w(f"\nKeys: " + ', '.join(f"{k} {v}" for k, v in keys.items()) + '.\n\n')
    w('Fix round 1 added no trial: it reran nothing and read no data; every added number comes from the registered D7.json and D7_1_diagnostics_posthoc.json (D-D7-R9).\n\n')
    w('## Files\n\n- research_V0.11/b_D7.py (the registered run), b_D7_diag.py (post-run descriptive diagnostic of the D7.1 streams, a counted variant), b_D7_report.py (this file; edited in fix round 1 to add the fix-round text and the D7.1 robustness table)\n'
      '- out/D7/D7.json (all numbers), out/D7/D7_1_diagnostics_posthoc.json, out/D7/run_log.txt, out/D7/RESULTS_D7.md\n'
      '- inputs read: batch L\'s benchmark pickles cache/bench_V7ns_85_cex0_2014-01-01.pkl and cache/bench_v7z_85_cex0_2014-01-01.pkl (hashes checked against out/bench.sha256), '
      'the read-only store (Bitstamp minutes, alt_day Binance and CEX.IO), the engine inputs of batch L (cache/I.pkl, F.pkl, trips.pkl)\n')
    open(os.path.join(OUTD, 'RESULTS_D7.md'), 'w').write(''.join(L))
    print('wrote', os.path.join(OUTD, 'RESULTS_D7.md'))

if __name__ == '__main__':
    main()
