"""research_V0.11 batch B5: outputs (out/B5/*.json, *.csv, RESULTS_B5.md) and the trial status lines (PREREG 2.9). Called once by
b5_execution.py after the registered run; 'python3 b5_execution.py report' re-renders from the scratch pickle without rerunning."""
import os, json, time, math
import numpy as np, pandas as pd
import lib
import b5_execution as B

OUTD = B.OUTD

def f(x, nd=2, pct=False):
    if x is None: return 'n/a'
    try:
        if isinstance(x, (bool, np.bool_)): return 'yes' if x else 'no'
        x = float(x)
    except Exception: return str(x)
    if not np.isfinite(x): return 'n/a'
    if pct: return f'{100 * x:.{nd}f}%'
    return f'{x:.{nd}f}'

def fp(p):
    if p is None: return 'n/a'
    p = float(p)
    if not np.isfinite(p): return 'n/a'
    if p == 0: return '< 0.0002'
    return f'{p:.4f}'

def ci(c, nd=2):
    if c is None: return 'n/a'
    try: return f'[{f(c[0], nd)}, {f(c[1], nd)}]'
    except Exception: return 'n/a'

def power_rows():
    d = pd.read_csv(os.path.join(lib.OUT, 'power.csv'))
    d = d[d.arm.astype(str).str.startswith('B5')]
    return {r.arm: r for r in d.itertuples()}

def t_of(mb):
    try: return float(mb['mean'] / mb['se']) if mb.get('se') and mb['se'] > 0 else None
    except Exception: return None

def update_register(res, REG):
    """ran, then passed or failed, under each arm's key (2.9)"""
    K = res['keys']; V = res['family']['verdicts']; r51, r52, r53, r54, r55, r56 = (res[k] for k in ('B5.1', 'B5.2', 'B5.3', 'B5.4', 'B5.5', 'B5.6'))
    pol = r51['policy']; dec = pol['windows'][pol['decided_on']]
    info = {}
    m = dec['fit']['R1']['diff']; info['B5.1-policy'] = (-t_of(m) if t_of(m) is not None else None, dec['fit']['R1']['n'])
    for W in B.DNF_W:
        d = r51['dnf'][W]; h = d.get('held') or {}
        info[f'B5.1-Dnf-W{W}'] = (h.get('t'), h.get('n', 0))
    h = r52['held']; g = h.get('gain'); c_ = h.get('gain_ci95')
    info['B5.2'] = ((g / ((c_[1] - c_[0]) / 3.92)) if g is not None and c_ and c_[1] > c_[0] else None, h.get('n', 0))
    p = r53['decision']['pooled']; se = (math.log(p['ci95'][1]) - math.log(p['ci95'][0])) / 3.92 if p['ci95'][0] > 0 else None
    info['B5.3'] = ((math.log(p['ratio'] / 2) / se) if se else None, p['n'])
    info['B5.4'] = (t_of(r54['events'][60]), r54['events'][60]['n'])
    for a in ('AR', 'CS'):
        x = r55['arms'][a]['held']; se = (x['rho_ci95'][1] - x['rho_ci95'][0]) / 3.92 if x.get('n', 0) >= 10 else None
        info[f'B5.5-{a}'] = (((x['rho'] - .5) / se) if se else None, x.get('n', 0))
    for a in ('guard', 'basis_window'):
        x = r56[a]['windows']['pre_buys']; info[f'B5.6-{a}'] = (t_of(x), x.get('n', 0))
    out = {}
    for arm, (sr, n) in info.items():
        v = V[arm]; k = K[arm]
        REG.update(k, 'ran', sr=sr if sr is not None and np.isfinite(sr) else None, n=n)
        if arm == 'B5.4':
            st = 'passed' if r54['urgent'] else 'failed'; note = f"descriptive entry: {r54['classification']}"
        elif arm == 'B5.3':
            st = 'passed' if r53['haircut_triggered'] else 'failed'; note = f"decision rule: {V[arm]['decision']} (pooled (a)/(b) = {p['ratio']:.3f})"
        else:
            st = 'passed' if v.get('passed') else 'failed'
            note = v.get('note') or v.get('why') or ('void: B5.4 urgent' if v.get('void_by_B54') else ('rule met' if v.get('rule_met') else 'rule not met'))
            if v.get('rule_met') and not v.get('passed'): note += '; family Holm or S3 kill not met'
        REG.update(k, st, sr=sr if sr is not None and np.isfinite(sr) else None, n=n, note=note)
        out[arm] = dict(status=st, sr=sr, n=n, note=note, key=k)
    return out

def write_files(res):
    os.makedirs(OUTD, exist_ok=True)
    fr = res['frames']
    R1 = fr['R1'].copy(); R1.to_csv(os.path.join(OUTD, 'B5_1_events.csv'), index=False, float_format='%.6g')
    fr['R4'].to_csv(os.path.join(OUTD, 'B5_4_drift_events.csv'), index=False, float_format='%.6g')
    fr['R6'].to_csv(os.path.join(OUTD, 'B5_6_events.csv'), index=False, float_format='%.6g')
    fr['J55'].to_csv(os.path.join(OUTD, 'B5_5_daily.csv'), float_format='%.6g')
    res['orders_frame'].to_csv(os.path.join(OUTD, 'B5_2_orders.csv.gz'), index=False, float_format='%.6g', compression='gzip')
    r53 = res['B5.3']
    hc = dict(written=time.strftime('%Y-%m-%d %H:%M:%S'), entry='B5.3 execution_small-H3', decision='haircut needed' if r53['haircut_triggered'] else 'no haircut needed',
              rule='pooled fill-rate ratio (a) Bitstamp minute trade-through / (b) CEX.IO strict quote crossing > 2 -> haircut (PREREG B5.3)',
              ratio_pooled=r53['decision']['pooled']['ratio'], ratio_ci95=r53['decision']['pooled']['ci95'],
              haircut_multiplier_by_delta=r53['haircut'] if r53['haircut_triggered'] else None,
              use=('multiply every Bitstamp-minute trade-through fill probability of a maker simulation by the multiplier of its delta (join for the core chase); '
                   'lib.py is written only by batch L, so later batches read it from this file') if r53['haircut_triggered'] else
                  'no haircut: the minute trade-through rule is kept for later fill simulations (lib.py unchanged; batch L owns it)',
              prereg_sha256=res['prereg_sha256'])
    json.dump(B.clean(hc), open(os.path.join(OUTD, 'B5_3_haircut.json'), 'w'), indent=1)
    r55 = res['B5.5']
    cm = dict(written=time.strftime('%Y-%m-%d %H:%M:%S'), entry='B5.5 microstructure_orderflow-H6',
              AR_passed=bool(res['family']['verdicts']['B5.5-AR']['passed']), CS_passed=bool(res['family']['verdicts']['B5.5-CS']['passed']),
              model=r55.get('cost_model') if res['family']['verdicts']['B5.5-AR']['passed'] else None,
              use=('half-spread c_t = a + b AR_t (bp) replaces the flat 2 bp for pre-2024-09 high-turnover backtests' if res['family']['verdicts']['B5.5-AR']['passed']
                   else 'flat 2 bp stays for pre-2024-09 backtests; the measured CEX.IO half-spread distribution below is the stress'),
              cex_distribution_pre_s3=r55['cex_distribution_pre_s3'], prereg_sha256=res['prereg_sha256'])
    json.dump(B.clean(cm), open(os.path.join(OUTD, 'B5_5_cost_model.json'), 'w'), indent=1)
    J = {k: v for k, v in res.items() if k not in ('frames', 'orders_frame')}
    json.dump(B.clean(J), open(os.path.join(OUTD, 'B5.json'), 'w'), indent=1, default=str)

def report(res, REG):
    write_files(res)
    tr = update_register(res, REG)
    res['trial_status'] = tr
    json.dump(B.clean({k: v for k, v in res.items() if k not in ('frames', 'orders_frame')}), open(os.path.join(OUTD, 'B5.json'), 'w'), indent=1, default=str)
    PW = power_rows()
    fdr = json.load(open(os.path.join(lib.OUT, 'D6', 'program_fdr.json'))); cd = json.load(open(os.path.join(lib.OUT, 'D6', 'contamination_discount.json')))
    prim = json.load(open(os.path.join(lib.OUT, 'D6', 'family_test_primary.json')))
    V = res['family']['verdicts']; HA = res['family']['holm_adj']; PR = res['family']['p_raw']
    r51, r52, r53, r54, r55, r56 = (res[k] for k in ('B5.1', 'B5.2', 'B5.3', 'B5.4', 'B5.5', 'B5.6'))
    pol = r51['policy']; dec = pol['windows'][pol['decided_on']]
    L = []; A = L.append
    A('# RESULTS_B5: batch B5, execution fidelity on CEX.IO quotes (research_V0.11)\n')
    A(f"PREREG.md SHA-256 {res['prereg_sha256']} (checked unchanged before the run; out/prereg.sha256). Run {time.strftime('%Y-%m-%d')} (one registered run on real data; "
      f"code developed on synthetic series with a throw-away register, 2.13). Code: research_V0.11/b5_execution.py, b5_report.py (lib*.py of batch L unchanged). "
      f"Runtime {res['elapsed_s'] / 60:.1f} min, at most 2 worker processes.\n")
    A('Family F-EXEC (12 counted arms). Primary family test: ' + prim['primary'] + ' (D6.2). '
      f"Program error rates printed beside every family verdict (D6.4): FDR {fdr['gate_as_written']['FDR']:.3f}, FWER {fdr['gate_as_written']['FWER']:.3f} under the gate as written; verdicts stand: {f(fdr['verdicts_stand'])}; descriptive-only: {f(fdr['descriptive_only'])}.\n")
    # ---------------------------------------------------------------- verdict table
    A('## Verdicts\n')
    A('| arm | hypothesis | label (power table, L.11) | own rule | Holm-adjusted p (F-EXEC) | verdict | consequence |')
    A('|---|---|---|---|---|---|---|')
    cons = {}
    v = V['B5.1-policy']
    cons['B5.1-policy'] = ('immediate collared IOC logged in shadow beside each core order (alt_px) while g < g*; no live change (descriptive-shadow, owner approval needed)' if v['passed']
                           else 'maker-first chase (h4) stays; g* reported')
    for W in B.DNF_W: cons[f'B5.1-Dnf-W{W}'] = 'D_nf model used in g*' if res['family']['dnf_passes_60_240'] else 'H1 uses the constant D_nf'
    cons['B5.2'] = 'model adopted for research fill accounting; forward check vs >= 30 real fills' if V['B5.2']['passed'] else 'the conservative quote-crossing rule stays'
    cons['B5.3'] = ('haircut written to out/B5/B5_3_haircut.json; every maker-policy result is rerun with it (B5.1 here)' if r53['haircut_triggered'] else 'no haircut needed: the minute trade-through rule stays (out/B5/B5_3_haircut.json)')
    cons['B5.4'] = r54['classification']
    for a in ('AR', 'CS'): cons[f'B5.5-{a}'] = ('cost model c_t = a + b AR_t for pre-2024-09 high-turnover backtests' if (a == 'AR' and V['B5.5-AR']['passed']) else
                                               ('passes, but the pre-registered cost model names AR' if V[f'B5.5-{a}']['passed'] else 'flat 2 bp stays, CEX.IO distribution as the stress'))
    for a in ('guard', 'basis_window'):
        x = V[f'B5.6-{a}']
        cons[f'B5.6-{a}'] = ('shadow log beside each risk-adding core order (never delays a sell)' if x['passed'] else
                             ('void: B5.4 urgent' if x.get('void_by_B54') else ('not testable before S3; live use stays a design choice of the venue-alarm ladder, "untested before S3"' if not x.get('testable', True) else 'recorded; untested-before-S3 label for live use')))
    for arm, entry, hyp in B.ARMS:
        x = V[arm]; pw = PW.get(arm)
        lab = f"{pw.label} (power {f(pw.power_at_delta, 3)})" if pw is not None else 'n/a'
        if arm == 'B5.3': own = f"pooled (a)/(b) = {f(x['ratio'], 3)} -> {x['decision']}"; verdict = x['decision']
        elif arm == 'B5.4': own = r54['classification']; verdict = 'descriptive: ' + r54['classification']
        else:
            own = 'met' if x.get('rule_met') else ('not testable' if x.get('testable') is False else 'not met')
            verdict = 'PASS' if x.get('passed') else ('void (B5.4 urgent)' if x.get('void_by_B54') else ('not testable before S3' if (arm == 'B5.6-guard' and not x.get('testable', True)) else 'fail'))
            if x.get('s3'): verdict += f" ({x['s3']})"
        A(f"| {arm} | {hyp} | {lab} | {own} | {fp(HA.get(arm))} | {verdict} | {cons[arm]} |")
    A('')
    A(f"F-EXEC Holm over the arms with a decision-test p ({len(HA)} of 12; B5.2 is a calibration without a p; untestable D_nf arms and an untestable guard have none). "
      f"D6.4 program FDR beside this family verdict: {fdr['gate_as_written']['FDR']:.3f} (gate as written), tighter gate not applied.\n")
    A('| arm | raw p | definition |'); A('|---|---|---|')
    defs = {'B5.1-policy': 'second-smallest over R1-R3 of the one-sided p of H0 mean(immediate - h4) >= +1 bp, events before 2025-07-01',
            'B5.3': 'one-sided p of H0 pooled ratio <= 2 (log scale, day-block)', 'B5.4': 'two-sided p of mean drift(1 h) = 0', 'B5.5-AR': 'larger over fit / held of the p of H0 rho <= 0.5',
            'B5.5-CS': 'larger over fit / held of the p of H0 rho <= 0.5', 'B5.6-guard': 'one-sided p of H0 mean improvement <= 0 (pre-S3 buys)', 'B5.6-basis_window': 'one-sided p of H0 mean improvement <= 0 (pre-S3 buys)'}
    for W in B.DNF_W: defs[f'B5.1-Dnf-W{W}'] = 'one-sided p of H0 mean(|e_const| - |e_model|) <= 0, held-out non-fill events'
    for k, p in PR.items(): A(f"| {k} | {fp(p)} | {defs.get(k, '')} |")
    A('')
    # ---------------------------------------------------------------- data and events
    m = res['meta']
    A('## Data and events\n')
    A(f"- Events: {m['n_events']} target-change days of the frozen engine's V7ns (batch L's benchmark days frame, hash checked), 2016-01-01..2026-12-08: {m['events_by_window']}. "
      f"The events of research V0.04 (66, 2022-01-05..2026-11-21 by engine day, i.e. V0.04's 2022-01-06..2026-11-22 order times) are {'reproduced exactly' if m.get('v004_reproduced') else 'NOT reproduced'} by the frozen engine ({m['v004_events']} target changes, first {m['v004_first'][:10] if m['v004_first'] else 'n/a'}, last {m['v004_last'][:10] if m['v004_last'] else 'n/a'}); the first 39 are labelled seen.")
    A('- **Timing finding.** The frozen engine trades row D\'s target at the first 5-minute bar of day D (D 00:05 UTC; checked on the engine ledger). app/execlearn.events_from_v7 (used by research V0.04 and by the bot\'s daily execution study) '
      'places each order at D + 1 day + 5 min, one day after the engine\'s trade. B5 uses the engine\'s time (PREREG 2.2); the V0.04 timing is reported below as a descriptive reproduction. This is a bot-code issue for the V0.11 work, not changed here (app/ is not edited).')
    A(f"- CEX.IO quotes 2024-09-30 04:45..2026-12-09 04:44 (no internal holes); Bitstamp minutes complete 2015-12-01..2026-12-09; Binance minutes to 2026-11-30 (34 gaps). Composite reference = median of Bitstamp, Binance (USD-adjusted by the rolling 60-minute median ratio) and the CEX.IO mid.")
    A('- **CEX.IO trade prints: not run (data unavailable).** trade.cex.io refused the requests of lib.dl\'s client with HTTP 403 from its front end (batch L\'s smoke test fetched the first page of 2024-10-01 earlier the same day; that page is the only one cached). '
      'No workaround was taken and no other source was substituted (PREREG 2.1). Not run: B5.1\'s upper print bound, B5.3\'s (b\') print arm, and patents_formal-H14V\'s prints-per-hour liquidity measure. B5.1\'s lower print bound needs only quotes and ran.\n')
    # ---------------------------------------------------------------- B5.1
    A('## B5.1 execution_small-H1: immediate collared execution vs the maker-first chase at 0/0 fees\n')
    A(f"Validation: the chase copy equals app/execlearn.simulate (snapshot) under the strict rule on all {r51['validation_chase_vs_execlearn']['n']} event-policy pairs (max abs diff {r51['validation_chase_vs_execlearn']['max_abs_diff_bp']:.2e} bp); "
      f"day-block bootstrap helper vs lib_stats.cluster_boot: SE {f(r51['validation_boot']['mean_boot_se'], 3)} vs {f(r51['validation_boot']['cluster_boot_se'], 3)} bp.")
    A(f"Decided on the {'haircut (B5.3 triggered, maker legs thinned by H_join)' if pol['decided_on'] == 'haircut' else 'raw simulations (B5.3: no haircut needed)'}.\n")
    A('Mean shortfall vs the decision price (bp; positive = cost), immediate - h4 with day-block CIs:\n')
    A('| window | rule | n | immediate | h4 | h1 | imm - h4 | 90% CI | 95% CI | imm - h1 | P_fill(h4) | h4 fill leg (mean / contrib.) | h4 non-fill leg (mean / contrib.) | g* (bp) [90% CI] | p (H0 diff >= +1) |')
    A('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    for wn in ('fit', 'held', 'S3', 'slice', 'fit_unseen', 'fit_traded85', 'v004_all66', 'v004_unseen27'):
        for rule in ('R1', 'R2', 'R3', 'LPB'):
            s = dec[wn][rule]
            if not s.get('n'): A(f"| {wn} | {rule} | 0 | | | | | | | | | | | | |"); continue
            d = s['diff']
            A(f"| {wn} | {rule} | {s['n']} | {f(s['mean_imm'])} | {f(s['mean_h4'])} | {f(s['mean_h1'])} | {f(d['mean'])} | {ci(d.get('ci90'))} | {ci(d.get('ci95'))} | {f(s['diff_h1']['mean'])} | {f(s['p_fill_h4'], 3)} | "
              f"{f(s.get('leg_fill_mean'))} / {f(s.get('leg_fill_contrib'))} | {f(s.get('leg_nf_mean'))} / {f(s.get('leg_nf_contrib'))} | {f(s.get('g_star_bp'))} {ci(s.get('g_star_ci90'))} | {fp(s.get('p_ni'))} |")
    A('')
    A('R1 strict trade-through, R2 through by >= 5 bp, R3 strict x P = 0.25 (exact expectation), LPB lower print bound on CEX.IO quotes (events from 2024-10-01). fit = events before 2025-07-01 (from 2016); held = 2025-07-01..2025-12-08; S3 kill-only; '
      'fit_unseen = without the 39 seen V0.04 events; fit_traded85 = without the target changes the engine did not trade at 85 USD; v004_* = the V0.04 event set at the engine\'s timing.\n')
    if pol['decided_on'] == 'haircut':
        raw = pol['windows']['raw']
        A('Without the haircut (reported): ' + '; '.join(f"{rule} fit {f(raw['fit'][rule]['diff']['mean'])} held {f(raw['held'][rule]['diff']['mean']) if raw['held'][rule].get('n') else 'n/a'}" for rule in ('R1', 'R2', 'R3')) + '\n')
    A('Pass check (as written):\n')
    A('| rule | fit mean <= 0 | fit 90% CI upper <= +1 bp | held mean <= 0 | met |'); A('|---|---|---|---|---|')
    for rule, x in pol['per_rule'].items(): A(f"| {rule} | {f(x['fit_mean'])} | {f(x['fit_ci90_upper'])} | {f(x['held_mean'])} | {f(x['met'])} |")
    A(f"\nRules met: {pol['n_rules_met']} of 3 (need 2). Held-out lower print bound point {f(pol['lpb_held_mean'])} bp (need <= 0): {f(pol['lpb_held_ok'])}; pre-July lower print bound point {f(pol['lpb_fit_mean'])} bp (reported). "
      f"Own rule {'met' if pol['rule_met'] else 'not met'}; F-EXEC Holm-adjusted p {fp(HA.get('B5.1-policy'))}. **Verdict: {'PASS' if V['B5.1-policy']['passed'] else 'FAIL'}** (descriptive-shadow a priori, 2.12).\n")
    A('Tracking error vs paper V7ns (fit window, R1): ' + '; '.join(f"{k}: RMS {f(v['rms_bp'])} bp per event, account {f(v['account_bp_per_year_mean'])} bp/yr mean drag, {f(v['account_te_bp_per_year'])} bp/yr root-sum-square" for k, v in dec['fit']['R1']['tracking'].items()) + '.')
    R1c = res['frames']['R1']
    n_lpb_c = int(R1c['imm_lpb_collar'].fillna(False).astype(bool).sum()) if 'imm_lpb_collar' in R1c else 0
    A(f"Immediate needed a collar retry on {int(R1c.imm_collar.sum())} events (Bitstamp-based touch) and {n_lpb_c} (CEX.IO quotes).\n")
    R1f = res['frames']['R1']
    v4 = R1f[R1f.v004]
    if 'v004t_h4' in R1f and len(v4):
        A(f"V0.04 timing reproduction (descriptive, D + 1 day + 5 min, R1, 0/0 fees): 66 events immediate {f(v4.v004t_imm.mean())} bp, h4 {f(v4.v004t_h4.mean())} bp; the 27 unseen: immediate {f(v4[~v4.v004_seen].v004t_imm.mean())}, h4 {f(v4[~v4.v004_seen].v004t_h4.mean())}. "
          f"At the engine's own time the same 66 events give immediate {f(dec['v004_all66']['R1']['mean_imm'])}, h4 {f(dec['v004_all66']['R1']['mean_h4'])}.\n")
    A('**D_nf arms (execution_small-H9V):**\n')
    A('| W (min) | non-fill share fit / held | n non-fill fit / held / S3 | testable | constant (bp) | coefficients (intercept, log spread, log RV1h, trend) | held MAE const / model | reduction | p (boot) | Holm over 4 | F-EXEC Holm | verdict |')
    A('|---|---|---|---|---|---|---|---|---|---|---|---|')
    for W in B.DNF_W:
        d = r51['dnf'][W]; vv = V[f'B5.1-Dnf-W{W}']; h = d.get('held') or {}
        co = d.get('coef'); cs_ = ', '.join(f(c_, 2) for c_ in co.values()) if co else 'n/a'
        A(f"| {W} | {f(d.get('nonfill_share_fit'), 3)} / {f(d.get('nonfill_share_held'), 3)} | {d['n_fit_nonfill']} / {d['n_held_nonfill']} / {d['n_s3_nonfill']} | {f(d.get('testable'))} | {f(d.get('const'))} | {cs_} | "
          f"{f(h.get('mae_const'))} / {f(h.get('mae_model'))} | {f(h.get('reduction'), 1, True) if h else 'n/a'} | {fp(h.get('p_boot'))} | {fp(res['family']['dnf_holm4'].get(f'B5.1-Dnf-W{W}'))} | {fp(HA.get(f'B5.1-Dnf-W{W}'))} | {'PASS' if vv['passed'] else ('not testable' if not d.get('testable') else 'fail')} |")
    A(f"\nD_nf pass needs W = 60 and 240: {'met' if res['family']['dnf_passes_60_240'] else 'not met'} -> {'the model' if res['family']['dnf_passes_60_240'] else 'H1 uses the constant'}.\n")
    # ---------------------------------------------------------------- B5.2
    A('## B5.2 execution_small-H2: survival model of fill probability for minimum-size limits\n')
    A(f"Orders: {res['orders']['n']} hourly synthetic limits (2 sides x 5 deltas), by window {res['orders']['by_window']}. Refits: " +
      '; '.join(f"{k}: {v['n_train']} orders, {v['info']['rows']} rows, converged {f(v['info']['converged'])}" for k, v in r52['fits'].items()) + '.\n')
    A('| window | orders | days | fill rate (240 min) | IBS model | IBS KM | gain vs KM [95% CI] | IBS trade-through rule | slopes 5 / 15 / 60 / 240 min | slopes in [0.8, 1.2] |')
    A('|---|---|---|---|---|---|---|---|---|---|')
    for wn in ('fit', 'held', 'S3', 'slice'):
        x = r52[wn]
        if not x.get('n'): A(f"| {wn} | 0 | | | | | | | | |"); continue
        sl = ' / '.join(f(x['horizons'][h].get('slope'), 2) for h in B.HZ)
        A(f"| {wn} | {x['n']} | {x['days']} | {f(x['fill_rate_240'], 3)} | {f(x['ibs_model'], 4)} | {f(x['ibs_km'], 4)} | {f(x['gain'], 1, True)} {ci([100 * x['gain_ci95'][0], 100 * x['gain_ci95'][1]], 1)} | {f(x['ibs_tradethrough'], 4)} | {sl} | {f(x['slopes_ok'])} |")
    A('')
    A('Brier and calibration per horizon (fit / held):\n')
    A('| horizon | window | events | observed | mean p | Brier model | Brier KM | slope [90% CI] | obs/pred |'); A('|---|---|---|---|---|---|---|---|---|')
    for h in B.HZ:
        for wn in ('fit', 'held'):
            x = r52[wn].get('horizons', {}).get(h, {})
            A(f"| {h} min | {wn} | {x.get('events', 'n/a')} | {f(x.get('obs'), 4)} | {f(x.get('mean_p'), 4)} | {f(x.get('brier_model'), 4)} | {f(x.get('brier_km'), 4)} | {f(x.get('slope'))} {ci(x.get('slope_ci90'))} | {f(x.get('obs_pred'))} |")
    A('\nPer delta (held): ' + '; '.join(f"{dl}: fill {f(x['fill_rate'], 3)}, IBS {f(x['ibs_model'], 4)} vs KM {f(x['ibs_km'], 4)}" for dl, x in r52['held'].get('per_delta', {}).items()) + '.')
    A(f"\n**Verdict: {'PASS' if V['B5.2']['passed'] else 'FAIL'}** (own rule: IBS gain >= 10% and every slope in [0.8, 1.2] in the fit window and held out; descriptive-shadow in the power table, power 0.48).{(' ' + V['B5.2']['s3']) if V['B5.2'].get('s3') else ''}\n")
    # ---------------------------------------------------------------- B5.3
    A('## B5.3 execution_small-H3: the bias of minute-bar fill proxies\n')
    A('| window | slice | n | fill (a) Bitstamp | fill (b) CEX.IO | (a)/(b) [95% CI] | p (ratio <= 2) | markout 1 h given fill (a) / (b), bp | median minutes to fill (a) / (b) |')
    A('|---|---|---|---|---|---|---|---|---|')
    for wn in ('decision', 'fit', 'held', 'S3', 'slice'):
        x = r53[wn]
        if not x.get('pooled'): continue
        rows = [('pooled', x['pooled'])] + [(dl, x['per_delta'][dl]) for dl in B.DELTAS] + [(s, x['per_side'][s]) for s in ('buy', 'sell')]
        for nm, y in rows:
            if not y.get('n'): continue
            A(f"| {wn} | {nm} | {y['n']} | {f(y['fill_a'], 4)} | {f(y['fill_b'], 4)} | {f(y['ratio'], 3)} {ci(y['ci95'], 3)} | {fp(y['p_gt2'])} | {f(y['markout_a'])} / {f(y['markout_b'])} | {f(y['median_minutes_a'], 0)} / {f(y['median_minutes_b'], 0)} |")
    A(f"\ndecision = orders placed 2024-09-30..2025-12-08 (the decision rule's span). (b') print upper bound: not run (prints unavailable).")
    A(f"**Decision: {V['B5.3']['decision']}** (pooled (a)/(b) = {f(V['B5.3']['ratio'], 3)}; rule: > 2 -> haircut; F-EXEC Holm-adjusted p of ratio > 2: {fp(HA.get('B5.3'))}). "
      f"Haircut multipliers (b)/(a) by delta: {', '.join(f'{k} {f(v_, 3)}' for k, v_ in r53['haircut'].items())}{' (applied)' if r53['haircut_triggered'] else ' (not applied: no haircut needed)'}. Written to out/B5/B5_3_haircut.json; lib.py is batch L\'s and was not edited (deviation D-B5-6).\n")
    sl = r53['sleeves']
    A('**oss_bots_architecture-H6 (zero_fee_edge finalists, 2014-01-02..2025-12-08, 0% + 2 bp; total P&L as a fraction of the sleeve, sum of daily P&L):**\n')
    if isinstance(sl, dict):
        A('| finalist | current | (a) touch = fill | (b) >= 1 tick | (c) next bar | share kept (b) / (c) | survives (b) and (c) | trades current / (b) / (c) |'); A('|---|---|---|---|---|---|---|---|')
        for k, x in sl.items():
            A(f"| {k} {x['label']} | {f(x['current']['total'], 4)} | {f(x['touch']['total'], 4)} | {f(x['tick']['total'], 4)} | {f(x['nextbar']['total'], 4)} | {f(x['tick'].get('share_of_current'), 2)} / {f(x['nextbar'].get('share_of_current'), 2)} | {f(x['survives_b_and_c'])} | {x['current']['trades']} / {x['tick']['trades']} / {x['nextbar']['trades']} |")
        A('\nS1 / S2 split: ' + '; '.join(f"{k}: current {f(x['current']['S1'], 4)} / {f(x['current']['S2'], 4)}, (b) {f(x['tick']['S1'], 4)} / {f(x['tick']['S2'], 4)}, (c) {f(x['nextbar']['S1'], 4)} / {f(x['nextbar']['S2'], 4)}" for k, x in sl.items()) + '.\n')
    else: A(str(sl) + '\n')
    # ---------------------------------------------------------------- B5.4
    A('## B5.4 microstructure_orderflow-H4: the delay-cost curve of core trades (descriptive)\n')
    A(f"Events 2016-01-01..2025-12-08: {r54['n_events']} (buy share {f(r54['buy_share'], 3)}). Signed drift in the trade's direction (bp; positive = the price moved against a waiting order):\n")
    A('| delay | n | mean [95% CI] | median [95% CI] | random times: mean [95% CI] | events without the 39 seen: mean [95% CI] |'); A('|---|---|---|---|---|---|')
    for h in B.DRIFT_H:
        e = r54['events'][h]; rr = r54['random'][h]; u = r54['events_unseen'][h]
        A(f"| {h} min | {e['n']} | {f(e['mean'])} {ci(e.get('ci95'))} | {f(e.get('median'))} {ci(e.get('median_ci95'))} | {f(rr['mean'])} {ci(rr.get('ci95'))} | {f(u['mean'])} {ci(u.get('ci95'))} |")
    A(f"\n**Classification (pre-set rule): {r54['classification']}.** urgent: {f(r54['urgent'])}; waiting pays: {f(r54['waiting_pays'])}; CI including 0 at every delay up to 4 h: {f(r54['windows_4h_allowed'])}. "
      f"Two-sided p of drift(1 h) = 0: {fp(r54['p_two_1h'])} (F-EXEC Holm {fp(HA.get('B5.4'))}). Descriptive entry: changes nothing by itself (2.12); "
      f"{'every rule waiting > 15 min is rejected a priori and a B5.6 pass is void' if r54['urgent'] else 'B5.6 passes are not voided by B5.4'}.\n")
    # ---------------------------------------------------------------- B5.5
    A('## B5.5 microstructure_orderflow-H6: candle spread estimators as a time-varying cost model\n')
    A(f"Truth: daily mean CEX.IO minute half-spread ({r55['n_days']} days with estimates). Estimates as half-spreads (bp) from Bitstamp daily OHLC (pair d-1, d):\n")
    A('| estimator | window | days | Spearman rho [95% CI] | slope of truth on estimate [95% CI] | intercept | mean truth / estimate (bp) | p (rho <= 0.5) |'); A('|---|---|---|---|---|---|---|---|')
    for grp in ('arms', 'binance', 'sensitivity'):
        for col, x in r55[grp].items():
            for wn in ('fit', 'held', 'S3', 'slice'):
                y = x.get(wn, {})
                if y.get('n', 0) < 10: A(f"| {col} | {wn} | {y.get('n', 0)} | | | | | |"); continue
                g4 = lambda z: 'n/a' if z is None or not np.isfinite(z) else f'{z:.4g}'
                A(f"| {col} | {wn} | {y['n']} | {f(y['rho'], 3)} {ci(y['rho_ci95'], 3)} | {g4(y['slope'])} [{g4(y['slope_ci95'][0])}, {g4(y['slope_ci95'][1])}] | {f(y['intercept'], 3)} | {f(y['mean_truth'], 3)} / {f(y['mean_est'], 3)} | {fp(y['p_rho_gt_half'])} |")
    A('\nAR, CS: the arms (Bitstamp daily OHLC, primary). AR_binance, CS_binance: the same on Binance daily OHLC (reported). ARm, CSm: the estimators on Bitstamp minute pairs averaged within the day (descriptive sensitivity; never decides).\n')
    for a in ('AR', 'CS'):
        x = r55['arms'][a]
        A(f"- {a}: rho >= 0.5 in both windows {f(x['rho_ok'])}; slope CIs overlap {f(x['slopes_overlap'])}; own rule {'met' if x['rule_met'] else 'not met'}; Holm-adjusted p {fp(HA.get(f'B5.5-{a}'))}. **Verdict: {'PASS' if V[f'B5.5-{a}']['passed'] else 'FAIL'}**{(' (' + V[f'B5.5-{a}']['s3'] + ')') if V[f'B5.5-{a}'].get('s3') else ''}.")
    dd = r55['cex_distribution_pre_s3']
    A(f"\nMeasured CEX.IO half-spread 2024-09-30..2025-12-08 (the stress if the model fails): daily means p10 {f(dd['daily_mean_bp']['p10'])}, median {f(dd['daily_mean_bp']['p50'])}, p90 {f(dd['daily_mean_bp']['p90'])}, mean {f(dd['daily_mean_bp']['mean'])} bp; "
      f"minutes median {f(dd['minute_bp']['p50'])}, p90 {f(dd['minute_bp']['p90'])}, p99 {f(dd['minute_bp']['p99'])}, mean {f(dd['minute_bp']['mean'])} bp.")
    if r55.get('rescore'):
        A(f"\nCost model {r55['cost_model']}. Re-score of the zero_fee_edge finalists 2014-01-02..2024-09-29 (total P&L, flat 2 bp vs cost model): " +
          '; '.join(f"{k}: {f(x['flat2bp']['total'], 4)} vs {f(x['costmodel']['total'], 4)}" for k, x in r55['rescore'].items()) + f". Ranks: flat {r55['rescore_ranks']['flat2bp']}, cost model {r55['rescore_ranks']['costmodel']} (no promotion from this).")
    A('')
    # ---------------------------------------------------------------- B5.6
    A('## B5.6 venue_counterparty_risk-H2: calibrated stale/offset guard on risk-adding orders (descriptive-shadow)\n')
    A(f"Events with CEX.IO quotes: pre-S3 buys {r56['n']['pre_buys']}, pre-S3 sells {r56['n']['pre_sells']}, S3 buys {r56['n']['S3_buys']}. Guard condition met at a pre-S3 decision: {r56['fired_pre_any_side']} event(s) of either side; "
      f"pre-S3 buys: {r56['guard']['windows']['pre_buys'].get('n_fired', 0)}.\n")
    A('Improvement = benchmark cost - arm cost (bp vs the Bitstamp close of the decision minute; positive = the arm is cheaper):\n')
    A('| arm | window | side | n | benchmark cost | arm cost | mean improvement [95% CI] | p (> 0) | worst month | guard fired | CAGR points/yr |'); A('|---|---|---|---|---|---|---|---|---|---|---|')
    for a in ('guard', 'basis_window'):
        for wn in ('pre', 'fit', 'held', 'S3', 'slice'):
            for sd in ('buys', 'sells'):
                x = r56[a]['windows'][f'{wn}_{sd}']
                if not x.get('n'): A(f"| {a} | {wn} | {sd} | 0 | | | | | | | |"); continue
                A(f"| {a} | {wn} | {sd}{' (descriptive)' if sd == 'sells' else ''} | {x['n']} | {f(x.get('mean_bench'))} | {f(x.get('mean_arm'))} | {f(x['mean'])} {ci(x.get('ci95'))} | {fp(x.get('p_gt0'))} | {f(x.get('worst_month'))} | {x.get('n_fired', '')} | {f(x.get('cagr_points'), 4)} |")
    A('\nSensitivity grid (pre-S3 buys; S3-informed thresholds 40/50 bp; the grid never selects):\n')
    A('| stale-gap / offset (bp) | buys | guard fired | mean improvement | fired on S3 buys |'); A('|---|---|---|---|---|')
    for k, x in r56['grid'].items(): A(f"| {k} | {x['n']} | {x['fired']} | {f(x['mean_improvement'])} | {x['fired_S3_buys']} |")
    for a in ('guard', 'basis_window'):
        x = V[f'B5.6-{a}']
        A(f"\n- {a}: testable before S3 {f(x.get('testable', True))}; own rule {'met' if x['rule_met'] else 'not met'}; Holm-adjusted p {fp(HA.get(f'B5.6-{a}'))}; void by B5.4: {f(x.get('void_by_B54'))}. "
          f"**Verdict: {'PASS (shadow log only)' if x['passed'] else ('not testable before S3' if not x.get('testable', True) else 'FAIL')}**{(' (' + x['s3'] + ')') if x.get('s3') else ''}.")
    A('')
    # ---------------------------------------------------------------- S3
    A('## S3 (kill-only, descriptive) and the contamination label (2.11 e)\n')
    A(f"Every S3 number above is printed next to the contamination discount of D6.3 (methodology-H9): under K = {cd['K']} tests a year, the null 95th percentile of the best annualized SR / t is {cd['best_t_null_q95']:.2f} "
      f"(Newey-West t {cd['best_t_nw10_null_q95']:.2f}); an S3 t below these is consistent with selection noise. S3 t-statistics: "
      f"B5.1 R1 imm - h4 t {f(t_of(dec['S3']['R1']['diff']) if dec['S3']['R1'].get('n') else None)}; B5.6 basis window buys t {f(t_of(r56['basis_window']['windows']['S3_buys']) if r56['basis_window']['windows']['S3_buys'].get('n', 0) > 1 else None)}. "
      'One vault_open trial was counted (vault_2025, research_V0.11 B5): this batch read S3 outcomes.\n')
    # ---------------------------------------------------------------- deviations
    A('## Deviations and interpretations (2.14)\n')
    devs = [
        ('D-B5-1', 'CEX.IO trade prints unavailable', 'trade.cex.io answered the requests of lib.dl with HTTP 403 (its front end refuses the client; batch L\'s smoke test had fetched one page the same day). No other client or source was used (2.1). Not run: B5.1 upper print bound, B5.3 (b\'), H14V prints per hour. B5.1\'s verdict uses the three Bitstamp rules and the lower print bound as written.'),
        ('D-B5-2', 'Decision time', 'B5 places each core event at the engine\'s own trade bar, D 00:05 UTC (2.2: decision time = the frozen engine\'s daily decision). app/execlearn.events_from_v7, and so research V0.04, uses D + 1 day + 5 min; reported as a descriptive reproduction only.'),
        ('D-B5-3', 'Event set', 'Target-change days (execlearn\'s definition; 144 in 2016-01-01..2025-12-08). 5 of them were not traded by the engine at 85 USD (below the 10 USD minimum); they stay in the set and results without them are printed (fit_traded85).'),
        ('D-B5-4', 'Policy details the PREREG leaves open', 'immediate IOC re-sent each minute while the touch is outside the collar (cap 240 min); h4/h1 join the touch as execlearn does (one tick inside is not simulated); R3 scored by its exact expectation; lower print bound uses strict quote crossing (as B5.2); B5.1 held-out condition read per rule (the same >= 2 rules); "not worse under the lower print bound" read as the held-out point <= 0 under it (the pre-July point printed beside).'),
        ('D-B5-5', 'Family gate', 'D6.2 made Holm primary: F-EXEC Holm over the arms with a decision-test p; arms with a pass rule and a test (B5.1, B5.5, B5.6) need Holm-adjusted p < 0.05 as well as their rule; B5.3 and B5.4 are decision rules applied as written (point ratio, as the power table simulated it; the drift rule), Holm printed beside; B5.2 is a calibration (no p).'),
        ('D-B5-6', 'lib.py not edited', 'B5.3\'s consequence ("the haircut is written into lib.py") cannot be done by a later batch: lib.py is batch L\'s. The decision and multipliers are in out/B5/B5_3_haircut.json for later batches and for the owner\'s session.'),
        ('D-B5-7', 'B5.2 S3 scoring', 'S3 (and its post-2026-11-21 slice) is scored with the pre-S3 model (all orders closed by 2025-12-09), following "a descriptive calibration check of the pre-S3 model"; no refit on S3 data.'),
        ('D-B5-8', 'B5.2 hazard specification', 'interval effects as 7 piecewise-constant bins of the 48 five-minute intervals (not 48 dummies), hour as sin/cos, continuous features standardized on the training rows, max_iter 1000 for convergence (no search); side is not a covariate (the statement lists none).'),
        ('D-B5-9', 'B5.5 estimator reading', '"daily OHLC" taken literally (UTC-day bars of traded Bitstamp minutes, the two-day estimators with the pair (d-1, d) assigned to day d, half-spreads); the minute-pair version is a descriptive sensitivity only.'),
        ('D-B5-10', 'B5.6 details', 'stale = bid and ask unchanged inside the minute and versus the previous close for >= 15 consecutive minutes (venue_counterparty_risk Q3); gap and offset against the composite (median of three, CEX.IO included); a guard that does not fire leaves the buy identical to the benchmark; the post-clear IOC is re-sent each minute (cap 24 h); "decision event meets the guard condition" read for risk-adding buys (either side printed).'),
        ('D-B5-11', 'oss_bots_architecture-H6 scope', 'the sleeves that passed a screen = the five zero_fee_edge finalists; next-bar fill = one more minute of latency on every execution price; the range bid (frozen engine, 5 bp trade-through already) and the harvest ladder are not rerun.'),
        ('D-B5-12', 'D_nf testability', 'an arm needs >= 5 non-fill events before 2025-07-01 and >= 2 held out (a p-value needs two); otherwise "not testable" and H1 uses the constant.'),
    ]
    for k, t_, d_ in devs: A(f"- **{k} {t_}.** {d_}")
    A('')
    # ---------------------------------------------------------------- trials
    A('## Trial records (2.9)\n')
    A('out/trials.jsonl (written through trials.Trials as research_V0.06/r_v006.py::count_vault). Batch B5 registered 12 arms in F-EXEC before the run, then a ran line and a passed/failed line each, and one vault_open:\n')
    A('| kind | family | arm | status | sr (t) | n | key (first 16) | note |'); A('|---|---|---|---|---|---|---|---|')
    for arm, x in tr.items():
        A(f"| test | F-EXEC | {arm} | registered, ran, {x['status']} | {f(x['sr'], 3)} | {x['n']} | {x['key'][:16]} | {x['note']} |")
    A('| vault_open | vault_2025 | vault opened: research_V0.11 B5 | ran | | | vault_open\\|resea | S3 outcomes read |')
    A('\nEarlier trials in F-EXEC\'s N (2.9): BACKFILL `execution` (V0.05 smart entry) is in trials.BACKFILL and is not registered again. No DSR is needed in F-EXEC (no money claim).\n')
    A('## Files\n')
    A('- research_V0.11/b5_execution.py, b5_report.py')
    A('- out/B5/: B5.json (every number), RESULTS_B5.md, B5_1_events.csv, B5_2_orders.csv.gz, B5_4_drift_events.csv, B5_5_daily.csv, B5_6_events.csv, B5_3_haircut.json, B5_5_cost_model.json')
    open(os.path.join(OUTD, 'RESULTS_B5.md'), 'w').write('\n'.join(L) + '\n')
    print('wrote', os.path.join(OUTD, 'RESULTS_B5.md'), flush=True)
