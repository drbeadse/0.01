"""research_V0.11 batch D3: writes out/D3/RESULTS_D3.md from out/D3/D3.json, D3_fix1.json, D3_fix2.json, D3_4_diagnostics_posthoc.json and out/trials.jsonl (no computation on data)."""
import os, sys, json
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out'); OUTD = os.path.join(OUT, 'D3')

def f(x, d=2, pct=False):
    if x is None: return 'n/a'
    if x == 'inf': return 'inf'
    if x == '-inf': return '-inf'
    if isinstance(x, bool): return 'yes' if x else 'no'
    if isinstance(x, (int,)) and not pct: return f'{x:,}'
    x = float(x)
    if pct: return f'{100 * x:.{d}f}%'
    return f'{x:,.{d}f}'

def yn(b): return 'yes' if b else 'no'

def main():
    R = json.load(open(os.path.join(OUTD, 'D3.json')))
    rows = [json.loads(l) for l in open(os.path.join(OUT, 'trials.jsonl'))]
    keys = R['keys']; kset = set(keys.values())
    A1, A2, A3 = R['D31'], R['D32'], R['D33']
    FX = json.load(open(os.path.join(OUTD, 'D3_fix1.json'))) if os.path.exists(os.path.join(OUTD, 'D3_fix1.json')) else None
    A4 = FX['D34'] if FX else R['D34']; A4r1 = R['D34']
    if FX: kset |= set(FX['keys'].values())
    DG = json.load(open(os.path.join(OUTD, 'D3_4_diagnostics_posthoc.json'))) if os.path.exists(os.path.join(OUTD, 'D3_4_diagnostics_posthoc.json')) else None
    FX2 = json.load(open(os.path.join(OUTD, 'D3_fix2.json'))) if os.path.exists(os.path.join(OUTD, 'D3_fix2.json')) else None
    if FX2: kset |= set(FX2['keys'].values())
    vkeys = {'vault_open|research_V0.11|D3', 'vault_open|research_V0.11|D3 fix round 1', 'vault_open|research_V0.11|D3 fix round 2'}
    trial_lines = [r for r in rows if r.get('key', '').split('|rerun')[0] in kset or r.get('key') in vkeys]
    L = []; w = L.append
    w('# RESULTS_D3: batch D3, custody, venue-loss math, venue alarms (research_V0.11)\n\n')
    w(f"PREREG.md SHA-256 {R['prereg_sha256']} (checked before the run and after it: {'unchanged' if R['prereg_after'] == R['prereg_sha256'] else 'CHANGED'}). "
      f"Code: b_D3.py (the registered run), b_D3_fix1.py (fix round 1: D3.4 rerun after a lib bug, D-D3-9), b_D3_fix2.py (fix round 2: the verifier's six minor findings, "
      f"D-D3-11..D-D3-14; see the Verification log), b_D3_report.py (this file). lib*.py not edited. "
      f"Runtime {R['elapsed_s'] / 60:.1f} min (fix round 1 {FX['elapsed_s'] / 60:.1f} min" + (f", fix round 2 {FX2['elapsed_s'] / 60:.1f} min" if FX2 else '') + "), one process (numba kernels, no pool). No download. "
      f"b_D3.py at fix round 1: SHA-256 {FX['b_D3_sha256'][:16]}... (unchanged since the registered run; PREREG unchanged after fix round 1: {'yes' if FX['prereg_after'] == R['prereg_sha256'] else 'NO'})"
      + (f"; at fix round 2: b_D3.py {FX2['b_D3_sha256'][:16]}... ({'unchanged' if FX2['b_D3_sha256'] == FX['b_D3_sha256'] else 'CHANGED'}), b_D3_fix1.py {FX2['b_D3_fix1_sha256'][:16]}..., "
         f"PREREG before and after fix round 2: {'unchanged' if FX2['prereg_sha256'] == FX2['prereg_after'] == R['prereg_sha256'] else 'CHANGED'}" if FX2 else '') + ".\n\n")
    w('Section 17 of PREREG (D3.1-D3.4), deterministic entries (family `deterministic`, 2.9; section 14). Every number a decision rule reads comes from data before S3 '
      '(the engine paths end 2025-12-08; CEX.IO quote decisions use 2024-09-30..2025-12-08); S3 (2025-12-09..2026-12-09) and its post-2026-11-21 slice are reported beside, '
      'descriptive and kill-only (section 14: a rule that fails there is reported and blocks the proposal until reviewed). D3.2 and D3.4 read S3 quotes by design. The registered '
      'run counted one `vault_open` (2.9); fix round 2 added one for fix round 1 (which, with its post-run diagnostics, read S3 again) and one for fix round 2 (its D3.2 check '
      'reads S3), following the per-run convention of most batches (D-D3-14). D3 produces no crash result, so the L.1 borderline set (coordinator decision in RESULTS_L.md) does not apply here. '
      'Consequences are shadow defaults or owner proposals only (2.12); nothing live changes.\n\n')
    # ------------------------------------------------------------------ verdict
    d2 = A2['decision']; d4 = A4['decision']
    w('## Verdict\n\n| arm | what | verdict (PREREG rule) | key numbers |\n|---|---|---|---|\n')
    B1 = FX2['D31'] if FX2 else None
    n1 = B1['n_cells_met_expected'] if B1 else A1['n_cells_met']
    w(f"| D3.1 | venue cap and sweep rule (deposits_custody_tax-H6, merged out_of_box-H15V) | {'passed' if n1 else 'failed'}: {n1} of {A1['n_cells']} cells meet the rule on both balance paths. "
      + (d31_verdict_reason(B1) if B1 else '') + ' | ' + (cells_summary_fix2(B1) if B1 else cells_summary(A1)) + ' |\n')
    w(f"| D3.2 | slow solvency-signature alarm L2a (venue_counterparty_risk-H1, merged books_crypto-H7, out_of_box-H12) | {'passed: the alarm runs in shadow (alert only)' if d2['met'] else 'failed'} | "
      f"pre-S3 false alarms {f(d2['false_alarms_per_year_pre'])}/yr (bar 0.5); detection of injected gaps >= 60 bp lasting >= 12 h {f(d2['big_detection_rate'], 2, True)} (bar 100%); "
      f"S3: {f(d2['s3_false_alarms_per_year'])} false alarms/yr ({'ok' if d2['s3_ok'] else 'FAILS: blocks the proposal until reviewed'}). Both misses are S3-placed (-100 bp, 12 h, from 2026-10-29 21:36 and 2026-10-30 02:07): "
      f"the real multi-phase S3 episode (a +32 to +103 bp premium from 22:00 to 03:00, then a +84 bp excursion at 09:00) cancels the injected discount and splits the 6-hour run (at most 5 hot hours); "
      f"pre-S3-placed detection {A2['big_detection']['20/50']['pre']['detected']}/{A2['big_detection']['20/50']['pre']['n']} (see D-D3-10: under section 14's reading the rule is met on pre-S3 data and the S3 masking blocks the proposal until reviewed) |\n")
    w(f"| D3.3 | venue diversification at size (venue_counterparty_risk-H3) | {'passed' if A3['n_pays'] else 'failed'} (register bookkeeping): the split pays in {A3['n_pays']} of {A3['n_rows']} rows, "
      'all at p 2%/LGD 100% and only through the median shift (the single venue\'s CVaR5 is 0; friction before any failure is ' + friction_txt(A3) + '). '
      'H3 as worded (pays at 1,000 USD, not at 85) is not supported: the same rows pay at both sizes | '
      + pays_summary(A3) + (f"; Monte Carlo: the 4 paying rows pay in {d33_mc_count(FX2, True)} replicate seeds; the p 1%/LGD 100% rows (at 1,000 USD and at 85 USD) are within Monte Carlo noise of the 0.5-point bar (see the MC table)" if FX2 else '') + ' |\n')
    for arm, nm in (('cusum', 'CUSUM'), ('ecusum', 'e-CUSUM')):
        d = d4[arm]
        extra = ('; the ARL band was unattainable by design: c = the design ARL is a lower bound on ARL0, and iid N(0, 1) gives ARL0 '
                 f"{f(A4['implementation_check_iid']['ecusum_spread']['arl0_years_iid'], 1)} y (spread) and {f(A4['implementation_check_iid']['ecusum_basis']['arl0_years_iid'], 1)} y (basis)") if arm == 'ecusum' else ''
        w(f"| D3.4-{arm} | change detector on venue quality, {nm} (continuous_learning-H8) | {'passed: venue-health alarm in shadow' if d['met'] else 'failed'} (fix round 1; run 1 the same) | "
          f"realized ARL0 spread {f(d['arl0_spread_years'], 3)} y, basis {f(d['arl0_basis_years'], 3)} y (bar [0.7, 1.5] y); median delay for a planted 2x spread {f(d['median_delay_spread_h'], 1)} h (bar 24 h){extra} |\n")
    w('\n')
    if FX2: w(owner_summary(A1, B1, A2, A3, FX2, A4))
    # ------------------------------------------------------------------ D3.1
    w('## D3.1 deposits_custody_tax-H6: venue cap and sweep rule\n\n')
    w('Merged: out_of_box-H15V. Balance paths: V7ns (cex0, range bid on, short 0, no interest) from 2014-01-01 with monthly deposits, read to 2025-12-08 '
      '(price-dependent minimum at 85 USD, fixed 10 USD at 1,000 USD, 2.6). Cap K = the money put in so far. Swept BTC stays in the core\'s position but off the venue; '
      'a core sell of BTC that is off the venue forces a re-deposit of all swept BTC (one more 0.000075 BTC fee and the deficit sold `delay` days later). '
      'Rule: at each check date sweep the sweepable on-venue BTC x = min(excess, on-venue BTC) iff x > B* = 0.000075 / (p x LGD) BTC.\n\n')
    w('| path | days | first | last | terminal value (USD) | money put in (USD) | max rel. error of value = cash + BTC x close |\n|---|---|---|---|---|---|---|\n')
    for nm, p in A1['paths'].items():
        w(f"| {nm} | {p['days']:,} | {p['first']} | {p['last']} | {f(p['terminal_value'])} | {f(p['contributions'])} | {p['value_identity_max_rel']:.2e} |\n")
    w(f"\n**B* table** (break-even excess = fee / (p x LGD); fee 0.000075 BTC; USD at the {A1['price_ref']['date']} engine close {f(A1['price_ref']['close'])}; "
      'expected annual venue loss at three balances):\n\n| p | LGD | B* (BTC) | B* (USD) | fee (USD) | EL/yr at 85 | at 250 | at 1,000 |\n|---|---|---|---|---|---|---|---|\n')
    for b in A1['bstar']:
        w(f"| {f(b['p'], 1, True)} | {f(b['lgd'], 0, True)} | {b['bstar_btc']:.4f} | {f(b['bstar_usd_ref'], 0)} | {f(b['fee_usd_ref'])} | {f(b['el_year_85'])} | {f(b['el_year_250'])} | {f(b['el_year_1000'])} |\n")
    if B1:
        w('\n**Per cell** (fix round 2, D-D3-11; conditions: (i) never alerts below break-even, (ii) owner actions = sweeps + re-deposit requests <= 4 in every calendar year, '
          '(iii) positive expected value, PREREG\'s metric "expected loss avoided minus fees"; each on both paths). EV expected = expected venue loss avoided - sweep fees - re-deposit fees - '
          'E[delay cost], with E[delay cost] = 0 (driftless price over the 1- or 3-day delay: the delay moves the date of a sale the core makes anyway). Beside it: the realized delay '
          f"cost on the in-sample path (deficit x (P_t - P_t+delay)), its driftless SD (sqrt of the sum over re-deposits of (deficit x P x sigma)^2 x days, sigma = SD of the "
          f"{B1['sigma_window_days']} daily log returns up to the re-deposit day), and the registered EV that subtracted the realized cost with its (iii). USD over 2014-01-01..2025-12-08. "
          f"The rerun reproduces every stored number of the registered run (max rel. difference {B1['reproduce_max_rel_diff']:.1e}).\n\n")
        w('| p | LGD | freq | delay | path | sweeps | re-deposits | max actions/yr | mean actions/yr | years > 4 actions | max sweeps/yr | loss avoided | fees | EV expected | (iii) | '
          'realized delay cost | its driftless SD | EV realized (registered) | (iii) realized | (i) | (ii) | cell met |\n|' + '---|' * 22 + '\n')
        for c in B1['cells']:
            for nm, v in c['paths'].items():
                w(f"| {f(c['p'], 1, True)} | {f(c['lgd'], 0, True)} | {c['freq']} | {c['delay']} d | {nm} | {v['n_sweeps']} | {v['n_redeposits']} | {v['max_actions_year']} | "
                  f"{f(v['mean_actions_year'], 1)} | {v['years_over_4_actions']} of 12 | {v['max_sweeps_year']} | {f(v['loss_avoided'], 0)} | {f(v['fees'], 0)} | {f(v['ev_expected'], 0)} | "
                  f"{yn(v['cond_ev_expected'])} | {f(v['delay_cost_realized'], 0)} | {f(v['delay_cost_sd_driftless'], 0)} | {f(v['ev_realized'], 0)} | {yn(v['cond_ev_realized'])} | "
                  f"{yn(v['cond_never_below'])} | {yn(v['cond_actions'])} | {yn(c['met_expected'])} |\n")
        w('\n' + d31_delay_note(B1) + '\n')
    else:
        w('\n**Per cell** (conditions: (i) never alerts below break-even, (ii) owner actions = sweeps + re-deposit requests <= 4 in every calendar year, (iii) EV > 0; '
          'each on both paths). EV = expected venue loss avoided - sweep fees - re-deposit fees - realized delay cost (USD over 2014-01-01..2025-12-08).\n\n')
        w('| p | LGD | freq | delay | path | sweeps | re-deposits | max actions/yr | max sweeps/yr | loss avoided | fees | delay cost | EV | EV ex delay | (i) | (ii) | (iii) | cell met |\n'
          '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|\n')
        for c in A1['cells']:
            for nm, v in c['paths'].items():
                w(f"| {f(c['p'], 1, True)} | {f(c['lgd'], 0, True)} | {c['freq']} | {c['delay']} d | {nm} | {v['n_sweeps']} | {v['n_redeposits']} | {v['max_actions_year']} | {v['max_sweeps_year']} | "
                  f"{f(v['loss_avoided'], 0)} | {f(v['fees_sweep'] + v['fees_redeposit'], 0)} | {f(v['delay_cost'], 0)} | {f(v['ev'], 0)} | {f(v['ev_ex_delay'], 0)} | "
                  f"{yn(v['cond_never_below'])} | {yn(v['cond_actions'])} | {yn(v['cond_ev'])} | {yn(c['met'])} |\n")
    w('\nDiagnostics (decide nothing): alerts that an excess-only rule (E > B* without checking the sweepable BTC) would have raised below break-even; and, ex post, the '
      'closed sweeps whose own loss avoided (over the days they stayed off the venue) did not cover their own sweep fee plus their share of the re-deposit fee and delay cost.\n\n'
      '| p | LGD | freq | delay | path | E-only alerts below B* | closed sweeps | of them below break-even ex post | still off the venue at the end | max off-venue (USD) |\n|---|---|---|---|---|---|---|---|---|---|\n')
    for c in A1['cells']:
        if c['delay'] != 1: continue
        for nm, v in c['paths'].items():
            w(f"| {f(c['p'], 1, True)} | {f(c['lgd'], 0, True)} | {c['freq']} | {c['delay']} d | {nm} | {v['naive_e_only_below']} | {v['closed_lots']} | {v['closed_lots_below_ex_post']} | {v['censored_lots']} | {f(v['off_venue_max_usd'], 0)} |\n")
    w('\n(The ex-post table is shown for delay 1 day; the 3-day rows are in D3.json.)\n\n')
    if B1:
        w(f"**Reading.** {B1['n_cells_met_expected']} of {B1['n_cells']} cells meet the rule on both paths (registered reading: {A1['n_cells_met']}). " + d31_reading_fix2(B1) + '\n\n')
    else:
        w(f"**Reading.** {A1['n_cells_met']} of {A1['n_cells']} cells meet the rule on both paths. " + d31_reading(A1) + '\n\n')
    w(d31_sensitivity(A1) + '\n\n')
    # ------------------------------------------------------------------ D3.2
    w('## D3.2 venue_counterparty_risk-H1: slow solvency-signature alarm (L2a)\n\n')
    w('Merged: books_crypto-H7, out_of_box-H12. **S3-informed thresholds** (2.3): 20 bp and 50 bp were set from all 801 quote days with the 2026-10-29/30 and 2026-11-21 '
      'episodes in view; they are judged on pre-S3 data only, and S3 episodes never count as detections. L2a = the UTC day\'s median gap beyond +-20 bp against Bitstamp AND '
      'USD-adjusted Binance (same sign), or hourly median gaps beyond 50 bp against both (same sign) in 6 consecutive hours. Alarm times closer than 24 h are one episode.\n\n')
    y = A2['years']
    w(f"Quote span: {A2['first_quote']} .. {A2['last_quote']}; pre-S3 {y['pre']:.3f} years, S3 {y['S3']:.3f} years (post-2026-11-21 slice {y['slice']:.3f}).\n\n")
    lv = A2['levels']
    w('| level (bp) | n | max abs | p1 | p99 |\n|---|---|---|---|---|\n')
    for k, nm in (('daily_bs_pre', 'daily median gap vs Bitstamp, pre-S3'), ('daily_bn_pre', 'daily median gap vs adjusted Binance, pre-S3'),
                  ('daily_bs_S3', 'daily median gap vs Bitstamp, S3'), ('daily_bn_S3', 'daily median gap vs adjusted Binance, S3'),
                  ('hourly_bs_pre', 'hourly median gap vs Bitstamp, pre-S3'), ('hourly_bs_S3', 'hourly median gap vs Bitstamp, S3')):
        v = lv[k]; w(f"| {nm} | {v['n']:,} | {f(v['max_abs'])} | {f(v['p1'])} | {f(v['p99'])} |\n")
    w('\n**False alarms** (the decision row is 20/50; the other rows are the pre-listed sensitivity grid, which never selects):\n\n'
      '| daily / 6-hour threshold (bp) | pre-S3 episodes | per year | S3 episodes | per year | post-2026-11-21 | pre-S3 daily / hourly fires | S3 daily / hourly fires |\n|---|---|---|---|---|---|---|---|\n')
    for k, v in A2['false_alarms'].items():
        w(f"| {k}{' (rule)' if k == '20/50' else ''} | {v['episodes_pre']} | {f(v['per_year_pre'])} | {v['episodes_S3']} | {f(v['per_year_S3'])} | {v['episodes_slice']} | {v['daily_fires_pre']} / {v['hourly_fires_pre']} | {v['daily_fires_S3']} / {v['hourly_fires_S3']} |\n")
    for k, v in A2['false_alarms'].items():
        if v['list_pre'] or v['list_S3']:
            w(f"\n- {k}: pre-S3 episodes {', '.join(e[0] for e in v['list_pre']) or 'none'}; S3 episodes {', '.join(e[0] for e in v['list_S3']) or 'none'}")
    w('\n\n**Injected gap episodes** (300 random starts per amplitude, sign and duration over the whole quote span; a detection must come no later than the end of the UTC day '
      'in which the episode ends and at a time with no alarm on the uninjected series). Detection rate and median delay (hours) at the rule thresholds 20/50:\n\n')
    import collections
    T = [r for r in A2['inj_all'] if r['Td'] == 20 and r['Th'] == 50]
    durs = sorted({r['dur_h'] for r in T}); amps = sorted({r['amp'] for r in T})
    w('| amplitude (bp) | ' + ' | '.join(f'{d} h' for d in durs) + ' |\n|---|' + '---|' * len(durs) + '\n')
    for a in amps:
        cells = []
        for d in durs:
            r = next(x for x in T if x['amp'] == a and x['dur_h'] == d)
            cells.append(f"{f(r['det_rate'], 1, True)} ({f(r['med_delay_h'], 1)} h)")
        w(f'| {a:+g} | ' + ' | '.join(cells) + ' |\n')
    w('\nDetection of gaps >= 60 bp lasting >= 12 h, by threshold pair (all placements; pre-S3 placements; S3 placements):\n\n| pair | all | pre-S3 placed | S3 placed | missed (first ones) |\n|---|---|---|---|---|\n')
    for k, v in A2['big_detection'].items():
        miss = v['all']['missed'][:6]
        w(f"| {k}{' (rule)' if k == '20/50' else ''} | {v['all']['detected']}/{v['all']['n']} | {v['pre']['detected']}/{v['pre']['n']} | {v['S3']['detected']}/{v['S3']['n']} | "
          + ('; '.join(f"{m['amp']:+g} bp {m['dur_h']} h from {m['start']}" for m in miss) or 'none') + ' |\n')
    w(f"\n**Decision.** Pre-S3 false alarms {f(d2['false_alarms_per_year_pre'])}/yr (<= 0.5: {yn(d2['cond_false_alarms'])}); detection of >= 60 bp, >= 12 h gaps "
      f"{f(d2['big_detection_rate'], 2, True)} (100%: {yn(d2['cond_detection'])}). Rule {'met: L2a runs in shadow (alert only; freezing deposits or new buys needs the owner\'s approval)' if d2['met'] else 'not met'}. "
      f"S3 (kill-only, descriptive): {f(d2['s3_false_alarms_per_year'])} false alarms/yr ({'within 0.5' if d2['s3_ok'] else 'above 0.5: blocks the proposal until reviewed'}); "
      f"S3-placed detection {f(d2['s3_placed_big_detection_rate'], 2, True)} ({'complete' if d2['s3_placed_ok'] else 'incomplete'}). "
      'The real test stays the note\'s forward one: <= 0.5 false alarms a year over the first 180 forward days with these thresholds frozen. '
      'Detection of a real failure cannot be measured here (no failed-venue data on the allowed hosts); the injected episodes are step offsets of the CEX.IO mid only.\n\n')
    bd = A2['big_detection']['20/50']
    w(f"**Reading of the miss (D-D3-10).** At the rule thresholds every pre-S3-placed injection of >= 60 bp lasting >= 12 h was detected ({bd['pre']['detected']}/{bd['pre']['n']}); the only misses "
      f"({bd['all']['n'] - bd['all']['detected']} of {bd['all']['n']}) are -100 bp, 12-hour injections starting 2026-10-29 21:36 and 2026-10-30 02:07 (S3). They overlap a real multi-phase "
      'S3 episode, not a single offset (fix round 2 corrects the earlier account, which credited the 2026-10-30 00:00-03:30 +103 bp premium alone; table below): the CEX.IO premium '
      'against Bitstamp rises from +32 bp at 22:00 to +50 bp at 23:00 and +103 bp at 00:00-02:00 (+97 at 03:00), falls to +7 bp at 04:00 and -22/-23 bp at 05:00-06:00, and returns to +42 bp at 08:00 '
      'and +84.5 bp at 09:00. With the -100 bp injection the hourly composite gap is beyond -50 bp against both references only in 04:00-08:00 (5 hours) in both cases: the real '
      '+84.5 bp excursion at 09:00 brings the injected hour back to -10 to -16 bp and breaks the run; before it, the 00:00-03:00 premium cancels the first injection (22:00-23:00 hot, '
      '2 hours), and after it the second injection has only 10:00-13:00 left (4 hours). The day\'s median never passes 20 bp (injected daily medians -8.3 to +2.3 bp). '
      + (d32_s3_table(FX2['D32']) if FX2 else '') +
      'The decision was pre-specified on all placements (D3.2\'s own text places injections "on any day"), so the registered verdict is **failed**. Section 14 also says that every '
      'number a decision rule reads on CEX.IO quotes comes from pre-S3 data and that S3 is kill-only, under which reading the rule is met on pre-S3 data and the S3 failure '
      '"is reported and blocks the proposal until reviewed". Both readings give the same consequence: L2a does not go to shadow without a review. The finding itself matters '
      'for the design: an execution-type offset of the opposite sign (the L1b condition) can mask a solvency-type gap, so L2a should not be read alone while an L1 offset is active. '
      'Flagged for owner or architect review; nothing was re-chosen.\n\n')
    # ------------------------------------------------------------------ D3.3
    w('## D3.3 venue_counterparty_risk-H3: venue diversification at size\n\n')
    w(f"V7ns daily returns (cex0) on the single venue (CEX.IO, whole capital) and on the split (half on CEX.IO at 0% + 2 bp; half on a second venue at 0.10% or 0.26% on every fill + 2 bp, "
      f"0.00006 BTC minimum). CEX.IO legs use CEX.IO's real minimum max(10 USD, 0.00026 BTC x price) at every size (2.6's fixed-lot default at 1,000 USD reported beside). "
      f"Stationary bootstrap, 5,000 paths of 10 years x 20 failure draws per venue; failures Poisson at rate p a year, independent across venues, each cutting that venue's balance by LGD. "
      f"Pays iff CVaR5(split) >= 1.10 x CVaR5(single) and CAGR(single) - CAGR(split) <= 0.5 points (CAGR of the median 10-year terminal wealth).\n\n")
    for start, st in A3['starts'].items():
        prim = start == '2014-01-01'
        w(f"### Returns from runs started {start}{' (primary)' if prim else ' (sensitivity, decides nothing)'}\n\n")
        w('| capital | historical CAGR single | split 0.10% | split 0.26% | single, fixed 10 USD lot | bootstrap span | mean block (days) | no-failure CAGR single | split 0.10% | split 0.26% |\n|---|---|---|---|---|---|---|---|---|---|\n')
        for cap, h in st['historical'].items():
            b = st['boot'][cap]; nf = b['no_failure']
            w(f"| {cap} | {f(h['single'], 2, True)} | {f(h['split0.10%'], 2, True)} | {f(h['split0.26%'], 2, True)} | {f(h.get('single_fixed'), 2, True) if 'single_fixed' in h else '-'} | "
              f"{b['first_day']}..{b['last_day']} ({b['T_src']:,} d) | {f(b['mean_block'], 1)} | {f(nf['S']['cagr_median'], 2, True)} | {f(nf['split0.10%']['cagr_median'], 2, True)} | {f(nf['split0.26%']['cagr_median'], 2, True)} |\n")
        w('\n| capital | p | LGD | single: median TW | CVaR5 | P(loss>50%) | CAGR | fee | split: median TW | CVaR5 | P(loss>50%) | CAGR | CVaR5 change | CAGR cost (pts) | pays | with transfer fee: pays |\n'
          '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|\n')
        for cap, b in st['boot'].items():
            for row in b['cells']:
                s_ = row['single']
                for fl, v in row['split'].items():
                    m = v['metrics']; imp = v['cvar_improvement']
                    imps = 'n/a (0 vs 0)' if imp is None else ('+inf (single 0)' if imp == 'inf' else f(imp, 1, True))
                    w(f"| {cap} | {f(row['p'], 0, True)} | {f(row['lgd'], 0, True)} | {f(s_['median'], 0)} | {f(s_['cvar5'], 0)} | {f(s_['p_loss50'], 1, True)} | {f(s_['cagr_median'], 2, True)} | {fl} | "
                      f"{f(m['median'], 0)} | {f(m['cvar5'], 0)} | {f(m['p_loss50'], 1, True)} | {f(m['cagr_median'], 2, True)} | {imps} | {f(100 * v['cagr_cost'], 2)} | {yn(v['pays'])} | {yn(v['with_transfer']['pays'])} |\n")
        if '1000' in st['boot'] and st['boot']['1000']['cells'] and 'vs_single_fixed' in st['boot']['1000']['cells'][0]['split']['0.10%']:
            w('\n2.6-default variant at 1,000 USD (single venue with the fixed 10 USD lot; decides nothing): pays ' + ', '.join(
                f"p {f(r['p'], 0, True)}/LGD {f(r['lgd'], 0, True)}/{fl}: {yn(v['vs_single_fixed']['pays'])}" for r in st['boot']['1000']['cells'] for fl, v in r['split'].items()) + '.\n')
        w('\n')
    w(f"**Reading.** The split pays in {A3['n_pays']} of {A3['n_rows']} primary rows. " + d33_reading(A3) + ' A row in the venue decision table is an owner decision (2.12); eligibility for a second venue is the owner\'s and is not assumed.\n\n')
    w('- **Why the split costs about 2 CAGR points at either fee.** The second half pays fees on every fill, and V7ns\'s range bid stops paying once fees are not zero: L\'s own benchmarks give '
      'V7ns at 1,000 USD 71.48% (cex0), 66.82% (cex10) and 66.40% (cex25) CAGR 2014-01-01..2025-12-08, below v7z at cex10 (67.61%). So the second venue loses about 4.7 points on its half, '
      'nearly the same at 0.10% and 0.26%, and the split costs ' + friction_txt(A3) + ' before any failure. That is far above the 0.5-point bar, so the split can pay only where failures are '
      'large and frequent enough to lift the split\'s median CAGR.\n')
    w('- **Where the CVaR rule cannot see the effect.** At LGD 100% the single venue\'s 5% CVaR is 0 whenever its 10-year failure probability exceeds 5% (p >= 1%). At p 5% the split\'s CVaR5 is 0 '
      'too (both venues fail inside 10 years in about 15% of paths), so the rule as written cannot show an improvement even though the split\'s median CAGR is about 9 points higher and '
      'P(loss > 50%) falls from about 39% to 15%. The verdict follows the rule as written; this limitation is reported, not repaired.\n')
    w('- **85 vs 1,000 USD: H3 as worded is not supported.** The note expected the split to pay at 1,000 USD and not at 85 USD; in the primary run the same rows pay at both sizes (p 2%/LGD 100%, '
      'both fees), because bootstrapping 2014-2025 returns mixes in years when the account was large against the minimum. The register\'s "passed" is the pre-set bookkeeping '
      '(the split pays in at least one row); it does not support the hypothesis as worded. In the 2022-start sensitivity (a small account at today\'s prices; decides nothing) the split pays in '
      + sens22(A3) + (d33_sens22_mc(FX2) if FX2 else '') + '.\n\n')
    if FX2: w(d33_mc_section(A3, FX2))
    # ------------------------------------------------------------------ D3.4
    w('## D3.4 continuous_learning-H8: change detector on venue quality\n\n')
    ds = A4['design']
    w(f"Hourly streams: mean log CEX.IO half-spread and the median CEX.IO - Bitstamp mid basis (bp), each minus its trailing 168-hour median and divided by its SD over the calm "
      f"hours of the fit window (spread {f(A4['scale_spread'], 4)}, basis {f(A4['scale_basis'], 3)} bp). Calm hours (no L1 condition within 24 h): pre-S3 {A4['calm_hours']['pre']:,}, "
      f"fit {A4['calm_hours']['fit']:,}, S3 {A4['calm_hours']['S3']:,}; L1 hours flagged: L1a {A4['l1_hours']['l1a']}, L1b {A4['l1_hours']['l1b']}, L1c {A4['l1_hours']['l1c']}.\n\n")
    w('| design | spread | basis (per side) |\n|---|---|---|\n')
    w(f"| planted change in SD units (delta) | {f(ds['delta_spread'], 3)} | {f(ds['delta_basis'], 3)} |\n")
    w(f"| k cap (1-year design attainable) | {f(ds['k_cap_spread'], 3)} | {f(ds['k_cap_basis'], 3)} |\n")
    w(f"| capped | {yn(ds['capped_spread'])} | {yn(ds['capped_basis'])} |\n")
    w(f"| CUSUM k / h (Brook-Evans) | {f(ds['k_spread'], 3)} / {f(ds['h_spread'], 3)} | {f(ds['k_basis'], 3)} / {f(ds['h_basis'], 3)} |\n")
    w(f"| Gaussian ARL0 at h (hours) | {f(ds['brook_evans_arl_spread'], 0)} | {f(ds['brook_evans_arl_basis_side'], 0)} |\n")
    w(f"| Siegmund's h (reference) / its ARL at the used h | {f(ds['siegmund_h_spread'], 3)} / {f(ds['siegmund_arl_at_h_spread'], 0)} | {f(ds['siegmund_h_basis_side'], 3)} / {f(ds['siegmund_arl_at_h_basis_side'], 0)} |\n")
    w(f"| e-CUSUM shifts / threshold c (hours) | {f(ds['design_shift_spread'] / 2, 3)}, {f(ds['design_shift_spread'], 3)}, {f(2 * ds['design_shift_spread'], 3)} / 8,766 | "
      f"{f(ds['design_shift_basis'] / 2, 3)}, {f(ds['design_shift_basis'], 3)}, {f(2 * ds['design_shift_basis'], 3)} / 17,532 |\n")
    ic = A4['implementation_check_iid']
    w('\n**Implementation check on iid N(0, 1) (outcome-free):** ' + '; '.join(f"{n} ARL0 {f(ic[n]['arl0_years_iid'], 3)} y, median delay at the planted shift {f(ic[n]['median_delay_h_at_delta'], 1)} h"
                                                                       for n in ('cusum_spread', 'cusum_basis', 'ecusum_spread', 'ecusum_basis')) + '.\n\n')
    w('**Realized ARL0** (5,000 stationary-bootstrap paths of one year from the calm hours; alarms with restart):\n\n| detector | pre-S3 calm: ARL0 (years) | alarms | P(alarm within 1 y) | S3 calm (kill-only): ARL0 (years) |\n|---|---|---|---|---|\n')
    for n in ('cusum_spread', 'cusum_basis', 'ecusum_spread', 'ecusum_basis'):
        a = A4['arl_pre'][n]; b = A4['arl_S3'][n]
        w(f"| {n} | {f(a['arl0_years'], 3)} | {a['alarms']:,} | {f(a['p_alarm_within_1y'], 1, True)} | {f(b['arl0_years'], 3)} |\n")
    w(f"\n(mean block pre-S3 {f(A4['arl_pre']['mean_block_h'], 0)} h over {A4['arl_pre']['n_calm_hours']:,} calm hours; S3 {f(A4['arl_S3']['mean_block_h'], 0)} h over {A4['arl_S3']['n_calm_hours']:,}.)\n\n")
    w('**Planted changes** (1,000 per type at random hours over the whole series; zero-state detector from the planted hour; confounded = the unplanted series alarms first):\n\n'
      '| change / detector | placements | confounded | median delay (h) | within 24 h | within 72 h | detected in 14 d | 90th pct delay (h) | pre-S3 placed: median | S3 placed: median |\n|---|---|---|---|---|---|---|---|---|---|\n')
    for k, v in A4['plants'].items():
        a = v['all']
        w(f"| {k} | {a['n']} | {a['n_confounded']} | {f(a['median_delay_h'], 1)} | {f(a['share_within_24h'], 1, True)} | {f(a['share_within_72h'], 1, True)} | {f(a['share_detected_14d'], 1, True)} | "
          f"{f(a['p90_delay_h'], 1)} | {f(v['pre']['median_delay_h'], 1)} | {f(v['S3']['median_delay_h'], 1)} |\n")
    hs = A4['history']
    w(f"\n**Historical alarms on the real series** (24-hour episodes; pre-S3 {hs['years']['pre']:.2f} y, S3 {hs['years']['S3']:.2f} y; S3 alarms are reviewed descriptively and are never evidence for the design):\n\n"
      '| detector | pre-S3 alarms | per year | episodes | S3 alarms | per year | episodes | after 2026-11-21 | up / down alarms |\n|---|---|---|---|---|---|---|---|---|\n')
    for n in ('cusum_spread', 'cusum_basis', 'ecusum_spread', 'ecusum_basis'):
        v = hs[n]
        w(f"| {n} | {v['alarms_pre']} | {f(v['alarms_per_year_pre'], 1)} | {v['episodes_pre']} | {v['alarms_S3']} | {f(v['alarms_per_year_S3'], 1)} | {v['episodes_S3']} | {v['episodes_slice']} | {v['up_alarms']} / {v['down_alarms']} |\n")
    fx = hs['fixed_l1c']
    w(f"| fixed L1c (spread > 25 bp, 3 h), descriptive | | | {fx['episodes_pre']} | | | {fx['episodes_S3']} | | |\n\n")
    for n in ('cusum_spread', 'cusum_basis', 'ecusum_spread', 'ecusum_basis'):
        v = hs[n]
        s3 = [e[0][:16] for e in v['list_S3']]
        w(f"- {n}: S3 episode starts ({len(s3)}): " + (', '.join(s3[:40]) + (' ...' if len(s3) > 40 else '') if s3 else 'none') + '\n')
    w('\n' + d34_episode_note(hs) + '\n\n')
    if FX:
        sc = FX['staleness_check']
        w('**Fix round 1 (D-D3-9).** The registered run read staleness from lib.cex_quotes, which is 0 on every row under pandas 3.0.5, so its calm set never excluded an L1a hour. '
          f"With the corrected copy (b_D3_fix1.py; maximum staleness {f(sc['corrected_max'], 0)} min, {f(sc['corrected_share_ge15'], 2, True)} of minutes stale for >= 15 min), L1a flags "
          f"{A4['l1_hours']['l1a']} hours (run 1: {A4r1['l1_hours']['l1a']}); calm hours pre-S3 {A4['calm_hours']['pre']:,} (run 1 {A4r1['calm_hours']['pre']:,}), fit {A4['calm_hours']['fit']:,} "
          f"({A4r1['calm_hours']['fit']:,}), S3 {A4['calm_hours']['S3']:,} ({A4r1['calm_hours']['S3']:,}). The scales and the design are unchanged; realized ARL0 pre-S3 run 1 -> fix: "
          + '; '.join(f"{n} {f(A4r1['arl_pre'][n]['arl0_years'], 4)} -> {f(A4['arl_pre'][n]['arl0_years'], 4)} y" for n in ('cusum_spread', 'cusum_basis', 'ecusum_spread', 'ecusum_basis'))
          + '. Both arms were rerun and counted as variant trials; every number in this section is from the fix round. Neither verdict changed.\n\n')
    if DG:
        w('**Why the calibration fails (post-run descriptive diagnostics, decide nothing; out/D3/D3_4_diagnostics_posthoc.json).** The standardized streams are far from the Gaussian iid '
          'model the design assumes:\n\n| stream / calm hours | n | SD | excess kurtosis | share beyond 3 SD (Gaussian 0.27%) | beyond 3.69 SD (Gaussian 0.023%) | lag-1 autocorr. | lag-24 autocorr. |\n|---|---|---|---|---|---|---|---|\n')
        for k in ('spread/fit_calm', 'spread/pre_calm', 'spread/S3_calm', 'basis/fit_calm', 'basis/pre_calm', 'basis/S3_calm'):
            v = DG[k]
            w(f"| {k} | {v['n']:,} | {f(v['sd'], 2)} | {f(v['kurt_excess'], 1)} | {f(v['share_gt3'], 2, True)} | {f(v['share_gt3p69'], 2, True)} | {f(v['acf1'], 2)} | {f(v['acf24'], 2)} |\n")
        w('\nMedian hourly CEX.IO spread by quarter (bp): ' + ', '.join(f"{k[:7]} {f(v, 2)}" for k, v in DG['median_hourly_spread_bp_by_quarter'].items()) + '. '
          'The spread regime moved from about 7 bp (Q4 2024) to one tick (H1 2025, the fit window) and back to 1-4.5 bp (H2 2025), so the scale fitted on the one-tick months '
          'understates the held-out noise (SD 1.17 and 1.52 on all pre-S3 calm hours), and threshold exceedances are 70-85 times the Gaussian rate. The real-series alarm rates agree '
          'with the bootstrap (about 78 spread and 154 basis alarms a year pre-S3), so the miss is in the streams, not in the bootstrap. Calibrating thresholds on the bot\'s own '
          'bootstrapped series (continuous_learning-R6) would be a new design; a failed test is not retried in V0.11 (2.12).\n\n')
    ic2 = A4['implementation_check_iid']
    w('**The e-CUSUM arm\'s ARL band was unattainable by design (fix round 2, D-D3-12).** Its threshold c was set equal to the design ARL (8,766 h for the spread, 17,532 h per basis side), '
      'which is the e-detector\'s finite-sample lower bound on ARL0, not a value calibrated to give an ARL0 of 1 year. The batch\'s own outcome-free check on iid N(0, 1) paths gives e-CUSUM ARL0 '
      f"{f(ic2['ecusum_spread']['arl0_years_iid'], 2)} y (spread) and {f(ic2['ecusum_basis']['arl0_years_iid'], 1)} y (basis), outside [0.7, 1.5] y even on ideal data (the CUSUM arm, calibrated by "
      f"the Brook-Evans chain, gives {f(ic2['cusum_spread']['arl0_years_iid'], 2)} and {f(ic2['cusum_basis']['arl0_years_iid'], 2)} y). So the e-CUSUM arm could not have passed on any data; on the real "
      'streams it fails on the other side by about two orders of magnitude (ARL0 0.009-0.013 y), so the verdict does not depend on this. Any re-test needs a c calibrated to the 1-year band '
      'and a new PREREG (2.12: a failed test is not retried in V0.11).\n\n')
    for arm, nm in (('cusum', 'CUSUM'), ('ecusum', 'e-CUSUM')):
        d = d4[arm]
        w(f"**Decision, {nm}.** ARL0 spread {f(d['arl0_spread_years'], 3)} y (in [0.7, 1.5]: {yn(d['cond_arl_spread'])}), basis {f(d['arl0_basis_years'], 3)} y ({yn(d['cond_arl_basis'])}); "
          f"median delay for the planted 2x spread {f(d['median_delay_spread_h'], 1)} h (<= 24: {yn(d['cond_delay'])}). Rule {'met: a venue-health alarm in shadow' if d['met'] else 'not met'}. "
          f"S3 (kill-only): ARL0 spread {f(d['s3_arl0_spread_years'], 3)} y, basis {f(d['s3_arl0_basis_years'], 3)} y, delay {f(d['s3_median_delay_spread_h'], 1)} h "
          f"({'would pass' if d['s3_ok'] else 'would fail'})." + (' The band was unattainable by design (above).' if arm == 'ecusum' else '') + "\n\n")
    # ------------------------------------------------------------------ choices and deviations
    w('## Choices PREREG leaves open (fixed before the run; b_D3.py docstring)\n\n')
    for k, t in CHOICES: w(f'- **{k}.** {t}\n')
    w('\n## Deviations (2.14)\n\n')
    for k, t in DEVIATIONS: w(f'- **{k}.** {t}\n')
    w('\n## Trial records (2.9)\n\nout/trials.jsonl, written through trials.Trials (lib.Register). Batch D3 lines:\n\n| kind | family | name | status | n | note | key (first 16) |\n|---|---|---|---|---|---|---|\n')
    for r in trial_lines:
        w(f"| {r.get('kind')} | {r.get('family')} | {r.get('name')} | {r.get('status')} | {r.get('n') if r.get('n') is not None else ''} | {(r.get('note') or '').replace('|', '/')} | {str(r.get('key'))[:16]} |\n")
    if FX2:
        w('\nCounted: 5 deterministic trials (D3.1, D3.2, D3.3, D3.4-cusum, D3.4-ecusum: PREREG names two detectors for D3.4); 4 variant trials: the fix-round-1 reruns of D3.4-cusum and '
          'D3.4-ecusum (D-D3-9; they supersede run 1, whose lines stay in the register), the fix-round-2 rerun of D3.1 (D-D3-11: (iii) on expected values; it supersedes the (iii) reading '
          'of run 1, verdict unchanged) and the fix-round-2 seed replicates of D3.3 (Monte Carlo error; decide nothing; status ran); one research/infrastructure line (the fix-round-2 '
          'descriptive check of the S3 composite gap behind the two D3.2 misses; decides nothing); and three `vault_open` lines (vault_2025): the registered run, fix round 1 '
          '(added in fix round 2, D-D3-14) and fix round 2. If the coordinator keeps 2.9\'s literal one-per-batch count, the two fix-round openings collapse into the first. '
          'The register status is bookkeeping (D3.1: passed iff at least one cell meets the rule on both paths; D3.3: passed iff the split pays in at least one row); the per-cell tables are the result.\n\n')
    else:
        w('\nCounted: 5 deterministic trials (D3.1, D3.2, D3.3, D3.4-cusum, D3.4-ecusum: PREREG names two detectors for D3.4), 2 variant trials (the fix-round reruns of D3.4-cusum and '
          'D3.4-ecusum, D-D3-9; they supersede run 1, whose lines stay in the register) and one `vault_open` (vault_2025; the fix round reads S3 again but 2.9 counts one per batch). '
          'The register status is bookkeeping (D3.1: passed iff at least one cell meets the rule on both paths; D3.3: passed iff the split pays in at least one row); the per-cell tables are the result.\n\n')
    if FX2: w(verification_log(FX2, A3))
    w('## Files\n\n- research_V0.11/b_D3.py (the registered run), b_D3_fix1.py (fix round 1), b_D3_diag.py (post-run descriptive diagnostics, not a trial), '
      'b_D3_fix2.py (fix round 2), b_D3_report.py (this file)\n- out/D3/D3.json (registered run: D3.1-D3.3 and run 1 of D3.4), '
      'D3_fix1.json (D3.4 fix round 1, used above), D3_fix2.json (fix round 2: D3.1 on expected values, D3.3 seed replicates, the D3.2 S3 check), '
      'D3_4_diagnostics_posthoc.json (post-run diagnostics), D3_2_injections.csv.gz (every injection x threshold pair), '
      'D3_4_plants.csv.gz (run 1) and D3_4_plants_fix1.csv.gz (fix round 1: every planted change), run_log.txt, run_log_fix1.txt, run_log_fix2.txt, RESULTS_D3.md\n')
    open(os.path.join(OUTD, 'RESULTS_D3.md'), 'w').write(''.join(L))
    print('written', os.path.join(OUTD, 'RESULTS_D3.md'))

def cells_summary(A1):
    met = [c for c in A1['cells'] if c['met']]
    if not met:
        # which condition fails most
        n = len(A1['cells']); fa = sum(any(not v['cond_actions'] for v in c['paths'].values()) for c in A1['cells'])
        fe = sum(any(not v['cond_ev'] for v in c['paths'].values()) for c in A1['cells'])
        fb = sum(any(not v['cond_never_below'] for v in c['paths'].values()) for c in A1['cells'])
        return f'no cell meets it; cells failing (ii) actions <= 4/yr: {fa}/{n}, (iii) EV > 0: {fe}/{n}, (i) break-even: {fb}/{n}'
    return 'cells met: ' + '; '.join(f"p {100 * c['p']:g}%, LGD {100 * c['lgd']:g}%, {c['freq']}, delay {c['delay']} d" for c in met)

def d31_reading(A1):
    n = len(A1['cells'])
    q = [c for c in A1['cells'] if c['freq'] == 'quarterly']; m = [c for c in A1['cells'] if c['freq'] == 'monthly']
    def cnt(cs, cond): return sum(all(v[cond] for v in c['paths'].values()) for c in cs)
    return (f"Condition (ii) (owner actions <= 4 in every year, both paths) holds in {cnt(m, 'cond_actions')}/{len(m)} monthly and {cnt(q, 'cond_actions')}/{len(q)} quarterly cells; "
            f"(iii) EV > 0 on both paths in {cnt(m, 'cond_ev')}/{len(m)} monthly and {cnt(q, 'cond_ev')}/{len(q)} quarterly cells; (i) holds by construction in every cell "
            f"(the rule checks the sweepable BTC). Only the B* rows of cells that meet the rule go to the owner as a proposal for the V0.11 custody rule; the owner decides the inputs (cap, p, LGD).")

def d31_sensitivity(A1):
    def met(c, actions_key, ev_key):
        return all(v['cond_never_below'] and v[actions_key] <= 4 and v[ev_key] > 0 for v in c['paths'].values())
    a = [c for c in A1['cells'] if met(c, 'max_sweeps_year', 'ev')]
    b = [c for c in A1['cells'] if met(c, 'max_sweeps_year', 'ev_ex_delay')]
    lab = lambda cs: '; '.join(f"p {100 * c['p']:g}%/LGD {100 * c['lgd']:g}%/{c['freq']}/{c['delay']} d" for c in cs) or 'none'
    return ('**Sensitivity of the reading (post hoc, decides nothing).** The verdict rests on condition (ii) as pre-set: owner actions = sweeps + re-deposit requests. '
            f"If only sweep alerts counted, {len(a)} of {len(A1['cells'])} cells would meet all three conditions on both paths ({lab(a)}); with that reading and EV taken before the realized "
            f"delay cost (the D-D3-11 reading of (iii)), {len(b)} ({lab(b)}). The realized delay cost is path noise: the in-sample V7ns path grows the 85 + 25 USD account to about 820,000 USD, so one re-deposit moves "
            'thousands of USD either way, and its sign flips between cells that share most events. Read with that caveat: a quarterly sweep does pay its own fees on a large balance, '
            'but every core sell of swept BTC then needs an owner re-deposit, which is the conflict the source notes predicted ("sweeping conflicts with the strategy").')

def sens22(A3):
    B = A3['starts'].get('2022-01-01', {}).get('boot', {})
    parts = []
    for cap, b in B.items():
        xs = [f"p {100 * r['p']:g}%/LGD {100 * r['lgd']:g}%/{fl}" for r in b['cells'] for fl, v in r['split'].items() if v['pays']]
        parts.append(f"{len(xs)}/12 rows at {cap} USD" + (f" ({'; '.join(xs)})" if xs else ''))
    return ', '.join(parts) + ', which is the pattern the note expected (pays at 1,000 USD only where failures are severe, never at 85 USD)' if parts else 'no rows'

def pays_summary(A3):
    out = []
    for cap in ('85', '1000'):
        xs = [x for x in A3['pays'] if x['capital'] == cap]
        out.append(f"{cap} USD: {sum(x['pays'] for x in xs)}/{len(xs)}")
    return '; '.join(out) + ' (rows = 3 hazards x 2 LGD x 2 fees)'

def d33_reading(A3):
    s = []
    for cap in ('85', '1000'):
        for fee in ('0.10%', '0.26%'):
            xs = [x for x in A3['pays'] if x['capital'] == cap and x['fee'] == fee]
            s.append(f"{cap} USD at {fee}: pays in {sum(x['pays'] for x in xs)}/{len(xs)} (p, LGD) cells")
    return '; '.join(s) + '.'

def d34_episode_note(hs):
    names = ('cusum_spread', 'cusum_basis', 'ecusum_spread', 'ecusum_basis')
    def near(lst, day):
        return any(e[0][:10] == day or e[1][:10] == day for e in lst)
    parts = []
    for day in ('2026-10-29', '2026-10-30', '2026-11-21'):
        hit = [n for n in names if near(hs[n]['list_S3'], day)]
        parts.append(f"{day}: {'alarm episode in ' + ', '.join(hit) if hit else 'no alarm episode touching that day'}")
    return 'Named S3 episodes (descriptive): ' + '; '.join(parts) + '.'

# ------------------------------------------------------------------ fix round 2 helpers (D-D3-11..D-D3-14)
def _rng(xs, d=0):
    xs = [x for x in xs if x is not None]
    if min(xs) == max(xs) or f(min(xs), d) == f(max(xs), d): return f(min(xs), d)
    return f'{f(min(xs), d)} to {f(max(xs), d)}' if min(xs) < 0 else f'{f(min(xs), d)}-{f(max(xs), d)}'

def d31_verdict_reason(B1):
    q = [v for c in B1['cells'] if c['freq'] == 'quarterly' for v in c['paths'].values()]
    m = [v for c in B1['cells'] if c['freq'] == 'monthly' for v in c['paths'].values()]
    return ('It fails on condition (ii) in every cell, on the owner re-deposit requests that the core\'s sells of swept BTC force: with quarterly checks the sweeps alone stay at '
            f"<= {max(v['max_sweeps_year'] for v in q)} a year, but every core sell of swept BTC needs a re-deposit, which takes owner actions to {max(v['max_actions_year'] for v in q)} in the worst year "
            f"(mean {_rng([v['mean_actions_year'] for v in q], 1)} a year; more than 4 in {_rng([v['years_over_4_actions'] for v in q])} of 12 years); monthly checks also exceed 4 on sweeps alone "
            f"({max(v['max_sweeps_year'] for v in m)} a year).")

def cells_summary_fix2(B1):
    n = len(B1['cells'])
    fa = sum(any(not v['cond_actions'] for v in c['paths'].values()) for c in B1['cells'])
    fe = sum(any(not v['cond_ev_expected'] for v in c['paths'].values()) for c in B1['cells'])
    fr = sum(any(not v['cond_ev_realized'] for v in c['paths'].values()) for c in B1['cells'])
    fb = sum(any(not v['cond_never_below'] for v in c['paths'].values()) for c in B1['cells'])
    return (f'cells failing (ii) owner actions <= 4/yr: {fa}/{n}; (iii) EV > 0 on expected values (D-D3-11): {fe}/{n} (registered realized-delay reading: {fr}/{n}); '
            f'(i) break-even: {fb}/{n}')

def d31_reading_fix2(B1):
    q = [c for c in B1['cells'] if c['freq'] == 'quarterly']; m = [c for c in B1['cells'] if c['freq'] == 'monthly']
    def cnt(cs, cond): return sum(all(v[cond] for v in c['paths'].values()) for c in cs)
    def cnt_sw(cs): return sum(all(v['max_sweeps_year'] <= 4 for v in c['paths'].values()) for c in cs)
    return (f"Condition (ii) (owner actions <= 4 in every year, both paths) holds in {cnt(m, 'cond_actions')}/{len(m)} monthly and {cnt(q, 'cond_actions')}/{len(q)} quarterly cells "
            f"(sweeps alone would stay within 4 a year in {cnt_sw(m)}/{len(m)} monthly and {cnt_sw(q)}/{len(q)} quarterly cells: the binding burden is the re-deposit requests); "
            f"(iii) on expected values holds in {cnt(m, 'cond_ev_expected')}/{len(m)} monthly and {cnt(q, 'cond_ev_expected')}/{len(q)} quarterly cells (registered realized reading: "
            f"{cnt(m, 'cond_ev_realized')}/{len(m)} and {cnt(q, 'cond_ev_realized')}/{len(q)}); (i) holds by construction in every cell (the rule checks the sweepable BTC). "
            'Only the B* rows of cells that meet the rule go to the owner as a proposal for the V0.11 custody rule; none does.')

def d31_delay_note(B1):
    g = {}
    for c in B1['cells']:
        for nm, v in c['paths'].items(): g.setdefault((c['freq'], c['delay']), []).append(v)
    parts = []
    for (fq, dl), vs in sorted(g.items()):
        dates = sorted({v['largest_event']['date'] for v in vs if v['largest_event']})
        parts.append(f"{fq} {dl} d: realized {_rng([v['delay_cost_realized'] for v in vs])} USD against a driftless SD of {_rng([v['delay_cost_sd_driftless'] for v in vs])} USD "
                     f"(z {_rng([v['delay_cost_z'] for v in vs], 2)}); largest single re-deposit {', '.join(dates)} ({_rng([v['largest_event']['dc'] for v in vs])} USD); "
                     f"EV expected {_rng([v['ev_expected'] for v in vs])} USD")
    allv = [v for vs in g.values() for v in vs]
    zmax = max(abs(v['delay_cost_z']) for v in allv if v['delay_cost_z'] is not None)
    n_sd = sum(v['delay_cost_sd_driftless'] > v['ev_expected'] for v in allv)
    return ('**The realized delay cost is noise around its expectation (fix round 2, decides nothing).** '
            f"Every cell's realized total lies within {zmax:.2f} driftless SDs of 0, and in the 1-day cells one re-deposit carries 93-95% of it. By group: " + '; '.join(parts) + '. '
            'So the registered (iii) failures in 7 quarterly 1-day cells came from one re-deposit (2024-01-21) on a path that had grown to about 820,000 USD (85 + 25 USD) or 2.2 million USD (1,000 + 50 USD). '
            f"On expected values every cell clears (iii), but the delay exposes the re-deposited BTC to price risk whose driftless SD exceeds the expected value in {n_sd} of {len(allv)} cell-paths: "
            'PREREG\'s metric does not price that risk, and it adds to the owner burden that already fails (ii).')

def d32_s3_table(D32):
    inj = D32['injections']
    t = ('\n\nS3 hourly median gaps around the two misses (bp; fix round 2, b_D3_fix2.py, the medians and injection arithmetic of D3.2 itself; descriptive; "hot" = beyond -50 bp against '
         'Bitstamp and against adjusted Binance, the 6-hour branch needs 6 hot hours in a row):\n\n'
         f"| hour (UTC) | natural vs Bitstamp | natural vs adj. Binance | inj. from {inj[0]['start'][:16]}: vs Bitstamp | vs adj. Binance | hot | inj. from {inj[1]['start'][:16]}: vs Bitstamp | vs adj. Binance | hot |\n"
         '|---|---|---|---|---|---|---|---|---|\n')
    for i, h in enumerate(D32['hours']):
        t += (f"| {h} | {D32['natural']['hbs'][i]:+.1f} | {D32['natural']['hbn'][i]:+.1f} | {inj[0]['hbs'][i]:+.1f} | {inj[0]['hbn'][i]:+.1f} | {'yes' if inj[0]['hot_down'][i] else ''} | "
              f"{inj[1]['hbs'][i]:+.1f} | {inj[1]['hbn'][i]:+.1f} | {'yes' if inj[1]['hot_down'][i] else ''} |\n")
    nd = D32['natural_daily']
    t += (f"\nLongest run of hot hours: {inj[0]['longest_down_run_h']} h and {inj[1]['longest_down_run_h']} h (6 needed); the natural series' longest run beyond +50 bp is "
          f"{D32['natural_longest_up_run_h']} h (00:00-03:00), so it raises no alarm. Daily medians, natural (vs Bitstamp / adj. Binance): "
          + ', '.join(f"{d} {a:+.1f} / {b:+.1f}" for d, a, b in zip(nd['days'], nd['dbs'], nd['dbn'])) + '; injected: '
          + '; '.join(', '.join(f"{d} {a:+.1f} / {b:+.1f}" for d, a, b in zip(x['daily']['days'], x['daily']['dbs'], x['daily']['dbn'])) for x in inj)
          + ' (bar 20 bp). These numbers agree with the verifier\'s independent recomputation.\n\n')
    return t

def _prim_reps(FX2):
    return FX2['D33']['starts']['2014-01-01']

def d33_mc_count(FX2, paying=True):
    cnt = []
    for cap, reps in _prim_reps(FX2).items():
        for ci, row in enumerate(reps[0]['cells']):
            for fl, v in row['split'].items():
                if v['pays'] == paying: cnt.append(sum(r['cells'][ci]['split'][fl]['pays'] for r in reps[1:]))
    n = FX2['D33']['n_repl']
    return f'{min(cnt)}-{max(cnt)} of {n}' if min(cnt) != max(cnt) else f'{cnt[0]} of {n}'

def d33_sens22_mc(FX2):
    S = FX2['D33']['starts']['2022-01-01']; n = FX2['D33']['n_repl']; parts = []
    for cap, reps in S.items():
        for ci, row in enumerate(reps[0]['cells']):
            if not (row['p'] == .02 and row['lgd'] == 1.): continue
            for fl in row['split']:
                parts.append(f"{cap} USD {fl}: {sum(r['cells'][ci]['split'][fl]['pays'] for r in reps[1:])}/{n}")
    return ('. Across the 8 replicate seeds (D-D3-13) the 2022-start rows at p 2%/LGD 100% pay in ' + ', '.join(parts)
            + ' replicates, so this pattern is itself within Monte Carlo noise')

def d33_mc_section(A3, FX2):
    import statistics as st_
    n = FX2['D33']['n_repl']; P = _prim_reps(FX2); prim = A3['starts']['2014-01-01']
    L = ['### Monte Carlo error of the primary rows (fix round 2, D-D3-13; decides nothing)\n\n'
         f"{n} replicate seeds per capital (registered seed + 1000 r, r = 1..{n}; the same 5,000 paths x 20 failure draws; D3.d33_boot itself; replicate 0 = the registered seed, "
         f"reproduced exactly, max difference {FX2['D33']['reproduce_max_diff']:.1e}). CAGR cost in points (single - split, median 10-year terminal wealth); the registered seed's verdict stands.\n\n"
         '| capital | p | LGD | fee | CVaR5 change (registered) | CAGR cost: registered | replicate mean | SD | min | max | pays: registered | pays in replicates | label |\n'
         '|---|---|---|---|---|---|---|---|---|---|---|---|---|\n']
    nf_txt = []
    for cap, reps in P.items():
        nfs = {fl: [100 * (r['no_failure']['S'] - r['no_failure']['split' + fl]) for r in reps] for fl in ('0.10%', '0.26%')}
        nf_txt.append(f"{cap} USD: " + ', '.join(f"{fl} {nfs[fl][0]:.2f} (replicates {st_.mean(nfs[fl][1:]):.2f} +- {st_.stdev(nfs[fl][1:]):.2f})" for fl in nfs))
        for ci, row in enumerate(reps[0]['cells']):
            for fl, v in row['split'].items():
                c = [100 * r['cells'][ci]['split'][fl]['cagr_cost'] for r in reps[1:]]
                k = sum(r['cells'][ci]['split'][fl]['pays'] for r in reps[1:])
                imp = v['cvar_improvement']; imps = 'n/a (0 vs 0)' if imp is None else ('+inf (single 0)' if imp == 'inf' else f(imp, 1, True))
                if v['pays']: lab = 'pays only through the median shift at p 2%/LGD 100%; friction before failure ' + friction_txt(A3)
                elif k > 0: lab = f'within Monte Carlo noise of the 0.5-point bar (pays in {k} of {n} replicates)'
                else: lab = ''
                L.append(f"| {cap} | {f(row['p'], 0, True)} | {f(row['lgd'], 0, True)} | {fl} | {imps} | {100 * v['cagr_cost']:.2f} | {st_.mean(c):.2f} | {st_.stdev(c):.2f} | {min(c):.2f} | {max(c):.2f} | "
                         f"{yn(v['pays'])} | {k}/{n} | {lab} |\n")
    L.append('\nNo-failure friction (single - split CAGR before any failure, points; registered seed, replicate mean +- SD): ' + '; '.join(nf_txt)
             + f". Historical full-sample friction (2014-01-01..2025-12-08): 85 USD {100 * (prim['historical']['85']['single'] - prim['historical']['85']['split0.10%']):.2f} / "
             f"{100 * (prim['historical']['85']['single'] - prim['historical']['85']['split0.26%']):.2f}, 1,000 USD {100 * (prim['historical']['1000']['single'] - prim['historical']['1000']['split0.10%']):.2f} / "
             f"{100 * (prim['historical']['1000']['single'] - prim['historical']['1000']['split0.26%']):.2f} (0.10% / 0.26%).\n\n")
    L.append('**Venue decision table (owner decision, 2.12; eligibility for a second venue is not assumed).** Rows where the split pays under the registered rule:\n\n'
             '| capital | p | LGD | fee | single: median TW / P(loss > 50%) | split: median TW / P(loss > 50%) | CVaR5 single / split | CAGR cost: registered (replicate range) | label |\n|---|---|---|---|---|---|---|---|---|\n')
    for cap, reps in P.items():
        cells = prim['boot'][cap]['cells']
        for ci, row in enumerate(cells):
            for fl, v in row['split'].items():
                if not v['pays']: continue
                c = [100 * r['cells'][ci]['split'][fl]['cagr_cost'] for r in reps[1:]]
                s_ = row['single']; m = v['metrics']
                L.append(f"| {cap} | {f(row['p'], 0, True)} | {f(row['lgd'], 0, True)} | {fl} | {f(s_['median'], 0)} / {f(s_['p_loss50'], 1, True)} | {f(m['median'], 0)} / {f(m['p_loss50'], 1, True)} | "
                         f"{f(s_['cvar5'], 0)} / {f(m['cvar5'], 0)} | {100 * v['cagr_cost']:.2f} ({min(c):.2f} to {max(c):.2f}) | pays only through the median shift at p 2%/LGD 100% "
                         '(single-venue failures pull its median down; CVaR5 single is 0, counted as +inf); friction before any failure is ' + friction_txt(A3) + ' |\n')
    near = []
    for cap, reps in P.items():
        for ci, row in enumerate(reps[0]['cells']):
            if not (row['p'] == .01 and row['lgd'] == 1.): continue
            for fl, v in row['split'].items():
                c = [100 * r['cells'][ci]['split'][fl]['cagr_cost'] for r in reps[1:]]
                near.append(f"{cap} USD {fl}: registered {100 * v['cagr_cost']:.2f}, replicate mean {st_.mean(c):.2f} ({min(c):.2f} to {max(c):.2f}), pays in "
                            f"{sum(r['cells'][ci]['split'][fl]['pays'] for r in reps[1:])} of {n}")
    L.append('\nThe p 1%/LGD 100% rows (no pay in the registered seed) sit within Monte Carlo noise of the 0.5-point bar: ' + '; '.join(near) + '. At 1,000 USD the registered seed\'s '
             'values lie above every replicate\'s. On mean terminal wealth both arms get the same failure discount (failures are independent of returns), so on the mean the split '
             'always trails by its friction; the paying rows rest on the median of a distribution with an 18% chance of losing more than half the account on the single venue.\n\n')
    return ''.join(L)

def friction_txt(A3):
    pr = A3['starts']['2014-01-01']
    b = [100 * (pr['boot'][c]['no_failure']['S']['cagr_median'] - pr['boot'][c]['no_failure']['split' + fl]['cagr_median']) for c in pr['boot'] for fl in ('0.10%', '0.26%')]
    h = [100 * (pr['historical'][c]['single'] - pr['historical'][c]['split' + fl]) for c in pr['historical'] for fl in ('0.10%', '0.26%')]
    return f'about 2 points ({min(b):.1f}-{max(b):.1f} in the bootstrap without failures, {min(h):.1f}-{max(h):.1f} on the historical path)'

def owner_summary(A1, B1, A2, A3, FX2, A4):
    q = [v for c in B1['cells'] if c['freq'] == 'quarterly' for v in c['paths'].values()]
    bd = A2['big_detection']['20/50']
    return ('## Owner summary\n\n'
            '- **D3.1 custody sweep (failed).** No sweep rule qualifies. Moving profits above the money put in off CEX.IO pays its fees in expectation in every cell, but the core keeps '
            'selling BTC, and each sale of BTC that sits off the venue first needs the owner to send it back. With quarterly sweeps that means up to '
            f"{max(v['max_actions_year'] for v in q)} owner actions a year (about {_rng([v['mean_actions_year'] for v in q], 1)} on average) against the limit of 4; monthly sweeps alone are 12 a year. "
            'So D3.1 fails on the re-deposit requests forced by the core\'s sells, not on the sweep alerts. Nothing goes to you as a custody proposal. (The cap used is the money put in so far; '
            'a different cap would need its own run.)\n'
            f"- **D3.2 slow solvency alarm L2a (failed as registered).** No false alarm before S3 or in S3, and every injected gap of >= 60 bp lasting >= 12 hours placed before S3 was caught "
            f"({bd['pre']['detected']}/{bd['pre']['n']}). Two injected gaps placed on 2026-10-29/30 were missed because the real CEX.IO price swings of that night cancelled them. The alarm "
            'does not go to shadow without a review; the real test is 180 forward days. Design lesson: a real price offset in the opposite direction can hide a solvency signal.\n'
            '- **D3.3 second venue (passed only as bookkeeping).** Splitting the core across two venues costs about 2 CAGR points before any failure. It "pays" under the rule only if a '
            'venue fails 2% a year and loses everything; then the single-venue median falls and the split comes out ahead. The result is the same at 85 and 1,000 USD, which contradicts the '
            'note\'s claim that it pays only at 1,000 USD. Whether to open a second venue is your decision; your eligibility is not assumed.\n'
            '- **D3.4 venue-quality change detectors (both failed).** They would alarm every few days, not once a year. The e-CUSUM version could not have passed even on ideal data, '
            'because of how its threshold was set. Neither goes to shadow, and a new design needs a new pre-registration.\n\n')

def verification_log(FX2, A3):
    A1 = FX2['D31']
    return ('## Verification log\n\n'
            '**Fix round 1** (after the registered run): the lib.cex_quotes staleness bug (D-D3-9). Outcome: fixed. D3.4 was rerun with a corrected copy, the reruns are counted as variant trials, '
            'and neither verdict changed.\n\n'
            '**Fix round 2** (adversarial review of fix round 1: six minor findings, no serious one; the verifier independently reproduced the D3.1 replay, the D3.3 historical CAGRs, '
            'every D3.4 number and every other D3.2 number):\n\n'
            '| # | finding (severity) | outcome |\n|---|---|---|\n'
            '| 1 | D3.1\'s "failed" rests on counting owner re-deposit requests as alerts in (ii); under a sweeps-only reading every quarterly cell meets (ii) (minor) | **fixed**: the verdict line and the new Owner summary now say '
            'that D3.1 fails on the re-deposit requests forced by the core\'s sells (quarterly: sweeps <= 4 a year, actions up to 8); monthly cells also fail on sweeps alone (12 a year). The pre-set reading '
            '(D-D3-4, the stricter one, matching out_of_box-H15V) stands; the post hoc sensitivity table is kept as it was and decides nothing |\n'
            f"| 2 | D3.1 (iii) included a realized, path-dependent delay cost, not logged under 2.14 (minor) | **fixed**: logged as D-D3-11; (iii) is now read on expected values (E[delay cost] = 0, driftless), with the realized delay cost, "
            f"its driftless SD and the registered EV beside. D3.1 was rerun (variant trial; reproduction exact, max rel. difference {A1['reproduce_max_rel_diff']:.1e}); (iii) holds in all 32 cells; the verdict is unchanged "
            f"({A1['n_cells_met_expected']} of {A1['n_cells']} cells: (ii) fails everywhere) |\n"
            f"| 3 | D3.3 \"passed\" rests on choices fixed before the run and on Monte Carlo luck; no MC error reported; H3 as worded is not supported (minor) | **fixed**: {FX2['D33']['n_repl']} replicate seeds per capital "
            f"(D-D3-13, variant trial, decides nothing): the 4 paying rows pay in {d33_mc_count(FX2, True)} replicates each; the table labels them \"pays only through the median shift at p 2%/LGD 100%; friction before "
            f"failure {friction_txt(A3)}\"; the p 1%/LGD 100% rows (1,000 and 85 USD) are marked "
            'as within Monte Carlo noise of the 0.5-point bar; the verdict line and the '
            'reading now say that H3 as worded is not supported. The register\'s "passed" stays the pre-set bookkeeping |\n'
            '| 4 | The e-CUSUM arm could not meet its ARL0 band even on ideal data (c = the design ARL) (minor) | **fixed** (reporting): stated in the verdict line, in the D3.4 section and as D-D3-12; '
            'no rerun (a recalibrated c would be a new design; new PREREG, 2.12) |\n'
            '| 5 | Fix round 1 read S3 again but added no second vault_open; the program count is inconsistent across batches (minor) | **fixed**: added \'vault opened: research_V0.11 D3 fix round 1\' and, because '
            'fix round 2 reads S3 for item 6, \'... D3 fix round 2\' (D-D3-14). This follows the per-run convention of most batches; the coordinator may collapse them to one per batch |\n'
            '| 6 | RESULTS credited the 2026-10-30 00:00-03:30 +103 bp offset alone for the two S3-placed D3.2 misses (minor) | **fixed**: the narrative is corrected from my own recomputation of the hourly '
            'composite gap (table in D3.2, matching the verifier\'s numbers): the multi-phase S3 episode (22:00-03:00 premium, then a +84.5 bp excursion at 09:00) cancels the injected discount and '
            'splits the run at 5 hot hours. Verdict and both readings (D-D3-10) unchanged |\n\n')


CHOICES = [
    ('D-D3-1 (common)', 'Quote grid every UTC minute from 2024-09-30 00:00 to the last CEX.IO quote minute; gap definitions are the source note\'s (venue_counterparty_risk.md Q3/Q5, '
     'its scratch scripts read as text, never imported): Binance USD-adjusted by the trailing 24-hour median of the hourly Bitstamp/Binance ratio; "against the composite, same sign" '
     '= beyond the level against Bitstamp and against adjusted Binance with the same sign; Bitstamp alone where Binance has no value (it ends 2026-11-30, S3 only).'),
    ('D-D3-2 (D3.2)', 'Daily median over >= 720 minutes, hourly medians over >= 30 minutes; the 6-hour branch on hourly medians (the note\'s computation) with one sign through the run; '
     '24-hour episode merge; "6 to 72 hours" as the grid 6, 12, 18, 24, 36, 48, 72 h; 300 random starts per (amplitude, sign, duration) over the whole quote span (any day, section 14); '
     'an injection shifts bid and ask by the same factor; a detection at a time when the uninjected series alarms is not credited; detection window ends with the UTC day in which the episode ends.'),
    ('D-D3-3 (D3.4)', 'Hourly streams (mean log half-spread with a 1e-7 floor, crossed minutes dropped; median gap vs Bitstamp); trailing 168-hour median baseline; scale = SD over the fit '
     'window\'s calm hours; calm = no L1a/L1b/L1c condition of the note\'s Q5 within 24 h; design ARL0 1 year = 8,766 hourly observations; CUSUM k = delta/2 (capped so that a 1-year '
     'Gaussian design exists) and h by the Brook-Evans Markov chain (Siegmund reported beside; development on synthetic iid paths showed Siegmund\'s approximation misses by about 40% '
     'at the basis stream\'s large k, so the exact chain was adopted before any real run); e-CUSUM = mixture over {d/2, d, 2d} with threshold c = the design ARL (per side 17,532 h on the '
     'two-sided basis), the e-detector\'s finite-sample bound; restart after alarms; stationary bootstrap of calm hours (block >= 240 h, 2.8\'s 10-day floor); planted changes on the real '
     'series with the baseline recomputed, zero-state start, 14-day horizon, confounded plants left out (count reported).'),
    ('D-D3-4 (D3.1)', 'Cap = the money put in so far (the owner\'s cap is unknown); swept BTC stays in the core\'s position off the venue (out_of_box-H15V); check at month or quarter ends; '
     'only on-venue BTC is swept and the alert tests the sweepable amount against B*; a core sell of off-venue BTC forces a re-deposit of all swept BTC with a 0.000075 BTC network-fee proxy and the '
     'deficit sold `delay` days later (1 or 3 days: PREREG names the delay as an input without a value); loss avoided at rate p x LGD a year on the off-venue value; "alerts <= 4 a year" read '
     'strictly: sweeps + re-deposit requests in every calendar year; "never alerts below break-even" read at the alert (ex-post diagnostic reported, decides nothing).'),
    ('D-D3-5 (D3.3)', 'Second venue charged its taker fee on every fill (maker included) + 2 bp, as the engine\'s cex10/cex25 levels, with a 0.00006 BTC minimum and no USD floor; failures '
     'Poisson at rate p a year; a failure keeps 1 - LGD of that venue\'s balance, which carries on at the same costs; no rebalancing between venues and no deposits (so only failure counts '
     'matter); CVaR5 = mean of the lowest 5% of terminal wealth; CAGR = that of the median terminal wealth; a 0-vs-0 CVaR (both venues likely to fail inside 10 years at LGD 100%) '
     'cannot show a 10% improvement and does not pay; sensitivities (transfer fee, 2.6 default lot, 2022 start) decide nothing.'),
]

DEVIATIONS = [
    ('D-D3-6 (D3.3 minimum at 1,000 USD)', 'PREREG 2.6 makes the fixed 10 USD lot the default at 1,000 USD. D3.3 compares venues by their own lot rules, so its primary run applies '
     'CEX.IO\'s real minimum max(10 USD, 0.00026 BTC x price) to every CEX.IO leg at both sizes, the single venue included (the same rule on both sides of the comparison); the 2.6 '
     'default (single venue at 1,000 USD with the fixed lot) is reported beside and decides nothing. Decided before the run.'),
    ('D-D3-7 (D3.1 owner cap)', 'The decision rule needs a cap, which is the owner\'s choice and unknown; the run uses the money put in so far (D-D3-4). The B* table itself does not depend on the cap; '
     'the alert counts and EV do. A different owner cap changes the per-cell results and would need its own run.'),
    ('D-D3-8 (downloads)', 'none: no download was needed (all inputs are on disk), so the download log is unchanged.'),
    ('D-D3-9 (bug after the run: lib.cex_quotes staleness; fix round 1)', 'lib.cex_quotes computes stale_min from index.asi8 // 60e9, which assumes nanoseconds; under pandas 3.0.5 the quote '
     'index is datetime64[s], so stale_min is 0 on every row (B1\'s report had noted it in passing; I missed that before the run). Only D3.4 reads staleness (its L1a calm condition). '
     'lib.py is not edited: b_D3_fix1.py holds a corrected copy (minutes from Timedelta) and reruns both D3.4 arms, counted as variant trials (2.9, 2.14). The calm set lost 1 pre-S3 '
     'hour and 57 S3 hours; scales, designs and verdicts are unchanged. For the owner/coordinator: lib.cex_quotes\' stale_min column and lib.replay_book\'s t (asi8 // 1e9) are wrong '
     'under pandas 3 for any batch that uses them. B5 computes its own staleness from the minute OHLC and is not affected; batches not yet run that read the staleness column or '
     'the replay book (the CEX.IO-quote entries D10.4 and D11.1, and the guard tests D9.6 and D10.5 that use the replay book) should use a corrected copy.'),
    ('D-D3-10 (D3.2 decision reading)', 'D3.2 places injections "on any day" and asks for 100% detection; section 14 says decision numbers on CEX.IO quotes come from pre-S3 data, with S3 '
     'kill-only. The pre-set code read all placements, and the verdict is failed (2 misses, both S3-placed and masked by the real multi-phase episode of 2026-10-29 22:00..2026-10-30 09:00; '
     'fix round 2 corrected the account of the masking, D3.2 section). Under section 14\'s reading the '
     'rule is met on pre-S3 data and the S3 failure blocks the proposal until reviewed. The consequence is the same (no shadow alarm without review). Both readings are reported; '
     'nothing was re-chosen.'),
    ('D-D3-11 (D3.1 condition (iii) read on realized outcomes; fix round 2)', 'PREREG\'s D3.1 metric is "expected loss avoided minus fees" and its rule asks for "positive expected value". '
     'The registered code (D-D3-4) also subtracted the realized delay cost of each re-deposit on the in-sample path (deficit x (P_t - P_t+delay)), a path-dependent outcome, and this was not '
     'logged as a deviation. It decided (iii) in 7 of 32 cells (the quarterly 1-day cells except p 5%/LGD 100%, EV -28,273 to -2,687 USD with EV before the delay cost positive). '
     'Fix round 2 (b_D3_fix2.py) reads (iii) on expected values: expected loss avoided - sweep fees - re-deposit fees - E[delay cost], with E[delay cost] = 0 under a driftless price; '
     'the realized delay cost, its driftless SD and the registered EV are reported beside. D3.1 was rerun to get the per-event deficits (same paths and replay; every stored number '
     'reproduced exactly) and counted as a variant trial. (iii) now holds in every cell on both paths; (ii) fails in every cell, so the verdict (failed, 0 of 32) is unchanged.'),
    ('D-D3-12 (D3.4 e-CUSUM threshold not calibrated to the band; found after the run, no rerun)', 'D-D3-3 set the e-CUSUM threshold c equal to the design ARL, which is the e-detector\'s '
     'lower bound on ARL0, not a value calibrated to an ARL0 of 1 year; the batch\'s own outcome-free iid N(0, 1) check gives ARL0 of 7.5 y (spread) and 20.2 y (basis), so the arm could '
     'not meet [0.7, 1.5] y on any data. The verdict (failed, by about two orders of magnitude on the other side) does not depend on it. Not rerun: a recalibrated c would be a new design '
     'chosen after the outcome; any re-test needs a new PREREG (2.12).'),
    ('D-D3-13 (D3.3 Monte Carlo error; fix round 2)', 'The registered D3.3 run used one seed per (start, capital) and reported no Monte Carlo error. Fix round 2 adds 8 replicate seeds '
     '(registered seed + 1000 r, fixed before the run; same 5,000 paths x 20 failure draws), counted as a variant trial that decides nothing: the registered seed\'s verdict stands '
     '(nothing is re-chosen, 2.13). The 4 paying rows pay in every replicate; the p 1%/LGD 100% rows are within Monte Carlo noise of the 0.5-point bar (registered cost 0.94 and 0.99 points '
     'at 1,000 USD, paying in 2 of 8 replicates each; 0.85 and 0.91 at 85 USD, paying in 1 of 8 each).'),
    ('D-D3-14 (vault-open count convention; fix round 2)', 'The registered run counted one vault_open for the batch (2.9\'s literal wording), although fix round 1 and its post-run diagnostics '
     '(b_D3_diag.py) read S3 again. Most batches with fix rounds count one opening per run that reads S3 (B1, B3, B4, B6, B7, D12), which feeds the program-level count behind the D6.3 '
     'contamination discount. Fix round 2 therefore added \'vault opened: research_V0.11 D3 fix round 1\' and, because its own D3.2 check reads S3 quotes, \'vault opened: research_V0.11 '
     'D3 fix round 2\'. Counting more openings is the conservative direction; the coordinator may collapse them if one opening per batch is chosen.')
]

if __name__ == '__main__':
    main()
