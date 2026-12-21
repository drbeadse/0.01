"""research_V0.11 batch D3: writes out/D3/RESULTS_D3.md from out/D3/D3.json and out/trials.jsonl (no computation on data)."""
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
    trial_lines = [r for r in rows if r.get('key', '').split('|rerun')[0] in kset or r.get('key') == 'vault_open|research_V0.11|D3']
    L = []; w = L.append
    w('# RESULTS_D3: batch D3, custody, venue-loss math, venue alarms (research_V0.11)\n\n')
    w(f"PREREG.md SHA-256 {R['prereg_sha256']} (checked before the run and after it: {'unchanged' if R['prereg_after'] == R['prereg_sha256'] else 'CHANGED'}). "
      f"Code: b_D3.py (the registered run), b_D3_fix1.py (fix round 1: D3.4 rerun after a lib bug, D-D3-9), b_D3_report.py (this file). lib*.py not edited. "
      f"Runtime {R['elapsed_s'] / 60:.1f} min (fix round {FX['elapsed_s'] / 60:.1f} min), one process (numba kernels, no pool). No download. "
      f"b_D3.py at the fix round: SHA-256 {FX['b_D3_sha256'][:16]}... (unchanged since the registered run; PREREG unchanged after the fix round: {'yes' if FX['prereg_after'] == R['prereg_sha256'] else 'NO'}).\n\n")
    w('Section 17 of PREREG (D3.1-D3.4), deterministic entries (family `deterministic`, 2.9; section 14). Every number a decision rule reads comes from data before S3 '
      '(the engine paths end 2025-12-08; CEX.IO quote decisions use 2024-09-30..2025-12-08); S3 (2025-12-09..2026-12-09) and its post-2026-11-21 slice are reported beside, '
      'descriptive and kill-only (section 14: a rule that fails there is reported and blocks the proposal until reviewed). D3.2 and D3.4 read S3 quotes by design, so one '
      '`vault_open` trial is counted for the batch (2.9). D3 produces no crash result, so the L.1 borderline set (coordinator decision in RESULTS_L.md) does not apply here. '
      'Consequences are shadow defaults or owner proposals only (2.12); nothing live changes.\n\n')
    # ------------------------------------------------------------------ verdict
    d2 = A2['decision']; d4 = A4['decision']
    w('## Verdict\n\n| arm | what | verdict (PREREG rule) | key numbers |\n|---|---|---|---|\n')
    w(f"| D3.1 | venue cap and sweep rule (deposits_custody_tax-H6, merged out_of_box-H15V) | {'passed' if A1['n_cells_met'] else 'failed'}: {A1['n_cells_met']} of {A1['n_cells']} cells meet the rule on both balance paths | "
      + cells_summary(A1) + ' |\n')
    w(f"| D3.2 | slow solvency-signature alarm L2a (venue_counterparty_risk-H1, merged books_crypto-H7, out_of_box-H12) | {'passed: the alarm runs in shadow (alert only)' if d2['met'] else 'failed'} | "
      f"pre-S3 false alarms {f(d2['false_alarms_per_year_pre'])}/yr (bar 0.5); detection of injected gaps >= 60 bp lasting >= 12 h {f(d2['big_detection_rate'], 2, True)} (bar 100%); "
      f"S3: {f(d2['s3_false_alarms_per_year'])} false alarms/yr ({'ok' if d2['s3_ok'] else 'FAILS: blocks the proposal until reviewed'}). Both misses are S3-placed and masked by the real 2026-10-30 +103 bp offset; "
      f"pre-S3-placed detection {A2['big_detection']['20/50']['pre']['detected']}/{A2['big_detection']['20/50']['pre']['n']} (see D-D3-10: under section 14's reading the rule is met on pre-S3 data and the S3 masking blocks the proposal until reviewed) |\n")
    w(f"| D3.3 | venue diversification at size (venue_counterparty_risk-H3) | {'passed' if A3['n_pays'] else 'failed'}: the split pays in {A3['n_pays']} of {A3['n_rows']} rows | "
      + pays_summary(A3) + ' |\n')
    for arm, nm in (('cusum', 'CUSUM'), ('ecusum', 'e-CUSUM')):
        d = d4[arm]
        w(f"| D3.4-{arm} | change detector on venue quality, {nm} (continuous_learning-H8) | {'passed: venue-health alarm in shadow' if d['met'] else 'failed'} (fix round 1; run 1 the same) | "
          f"realized ARL0 spread {f(d['arl0_spread_years'], 3)} y, basis {f(d['arl0_basis_years'], 3)} y (bar [0.7, 1.5] y); median delay for a planted 2x spread {f(d['median_delay_spread_h'], 1)} h (bar 24 h) |\n")
    w('\n')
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
      f"({bd['all']['n'] - bd['all']['detected']} of {bd['all']['n']}) are -100 bp injections starting 2026-10-29 21:36 and 2026-10-30 02:07 (S3), which overlap the real +98 to +105 bp peg offset of "
      '2026-10-30 00:00-03:30: the real premium cancels the injected discount, so the composite gap never stays beyond 50 bp for 6 hours and the day\'s median never passes 20 bp. '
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
      'nearly the same at 0.10% and 0.26%, and the split costs about 2.2-2.4 points before any failure. That is far above the 0.5-point bar, so the split can pay only where failures are '
      'large and frequent enough to lift the split\'s median CAGR.\n')
    w('- **Where the CVaR rule cannot see the effect.** At LGD 100% the single venue\'s 5% CVaR is 0 whenever its 10-year failure probability exceeds 5% (p >= 1%). At p 5% the split\'s CVaR5 is 0 '
      'too (both venues fail inside 10 years in about 15% of paths), so the rule as written cannot show an improvement even though the split\'s median CAGR is about 9 points higher and '
      'P(loss > 50%) falls from about 39% to 15%. The verdict follows the rule as written; this limitation is reported, not repaired.\n')
    w('- **85 vs 1,000 USD.** The note expected the split to pay at 1,000 USD and not at 85; here the two sizes give the same rows, because bootstrapping 2014-2025 returns mixes in '
      'years when the account was large against the minimum. In the 2022-start sensitivity (a small account at today\'s prices; decides nothing) the split pays in ' + sens22(A3) + '.\n\n')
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
    for arm, nm in (('cusum', 'CUSUM'), ('ecusum', 'e-CUSUM')):
        d = d4[arm]
        w(f"**Decision, {nm}.** ARL0 spread {f(d['arl0_spread_years'], 3)} y (in [0.7, 1.5]: {yn(d['cond_arl_spread'])}), basis {f(d['arl0_basis_years'], 3)} y ({yn(d['cond_arl_basis'])}); "
          f"median delay for the planted 2x spread {f(d['median_delay_spread_h'], 1)} h (<= 24: {yn(d['cond_delay'])}). Rule {'met: a venue-health alarm in shadow' if d['met'] else 'not met'}. "
          f"S3 (kill-only): ARL0 spread {f(d['s3_arl0_spread_years'], 3)} y, basis {f(d['s3_arl0_basis_years'], 3)} y, delay {f(d['s3_median_delay_spread_h'], 1)} h "
          f"({'would pass' if d['s3_ok'] else 'would fail'}).\n\n")
    # ------------------------------------------------------------------ choices and deviations
    w('## Choices PREREG leaves open (fixed before the run; b_D3.py docstring)\n\n')
    for k, t in CHOICES: w(f'- **{k}.** {t}\n')
    w('\n## Deviations (2.14)\n\n')
    for k, t in DEVIATIONS: w(f'- **{k}.** {t}\n')
    w('\n## Trial records (2.9)\n\nout/trials.jsonl, written through trials.Trials (lib.Register). Batch D3 lines:\n\n| kind | family | name | status | n | note | key (first 16) |\n|---|---|---|---|---|---|---|\n')
    for r in trial_lines:
        w(f"| {r.get('kind')} | {r.get('family')} | {r.get('name')} | {r.get('status')} | {r.get('n') if r.get('n') is not None else ''} | {(r.get('note') or '').replace('|', '/')} | {str(r.get('key'))[:16]} |\n")
    w('\nCounted: 5 deterministic trials (D3.1, D3.2, D3.3, D3.4-cusum, D3.4-ecusum: PREREG names two detectors for D3.4), 2 variant trials (the fix-round reruns of D3.4-cusum and '
      'D3.4-ecusum, D-D3-9; they supersede run 1, whose lines stay in the register) and one `vault_open` (vault_2025; the fix round reads S3 again but 2.9 counts one per batch). '
      'The register status is bookkeeping (D3.1: passed iff at least one cell meets the rule on both paths; D3.3: passed iff the split pays in at least one row); the per-cell tables are the result.\n\n')
    w('## Files\n\n- research_V0.11/b_D3.py (the registered run), b_D3_fix1.py (fix round 1), b_D3_diag.py (post-run descriptive diagnostics, not a trial), b_D3_report.py (this file)\n- out/D3/D3.json (registered run: D3.1-D3.3 and run 1 of D3.4), '
      'D3_fix1.json (D3.4 fix round, used above), D3_4_diagnostics_posthoc.json (post-run diagnostics), D3_2_injections.csv.gz (every injection x threshold pair), '
      'D3_4_plants.csv.gz (run 1) and D3_4_plants_fix1.csv.gz (fix round: every planted change), run_log.txt, run_log_fix1.txt, RESULTS_D3.md\n')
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
            f"delay cost, {len(b)} ({lab(b)}). The realized delay cost is path noise: the in-sample V7ns path grows the 85 + 25 USD account to about 820,000 USD, so one re-deposit moves "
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
     'kill-only. The pre-set code read all placements, and the verdict is failed (2 misses, both S3-placed and masked by the real 2026-10-30 +103 bp offset). Under section 14\'s reading the '
     'rule is met on pre-S3 data and the S3 failure blocks the proposal until reviewed. The consequence is the same (no shadow alarm without review). Both readings are reported; '
     'nothing was re-chosen.'),
]

if __name__ == '__main__':
    main()
