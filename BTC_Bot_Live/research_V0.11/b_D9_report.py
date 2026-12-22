"""research_V0.11 batch D9: writes out/D9/RESULTS_D9.md from out/D9/D9.json (the registered run), out/D9/D9_fix1.json (fix round 1),
out/D9/D9_fix2.json (fix round 2) and the D9 rows of out/trials.jsonl. Reads no data and runs nothing."""
import os, sys, json
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
OUTD = os.path.join(HERE, 'out', 'D9')
LOT = 0.00026


def f(x, d=2):
    if x is None: return 'n/a'
    if isinstance(x, (int,)) and not isinstance(x, bool): return f'{x:,}'
    try: return f'{float(x):,.{d}f}'
    except Exception: return str(x)


def main():
    R = json.load(open(os.path.join(OUTD, 'D9.json'), encoding='utf-8'))
    F = json.load(open(os.path.join(OUTD, 'D9_fix1.json'), encoding='utf-8'))
    F2 = json.load(open(os.path.join(OUTD, 'D9_fix2.json'), encoding='utf-8'))
    rows = [json.loads(l) for l in open(os.path.join(HERE, 'out', 'trials.jsonl'), encoding='utf-8')]
    d9 = [r for r in rows if '(batch D9' in r.get('name', '') or r.get('key') == 'vault_open|research_V0.11|D9']
    V = R['verdicts']; FV = F['verdict']; g = R['gap']; fg = F['gap']
    L = []; w = L.append
    w('# RESULTS_D9: fail policy, restart and reconcile guards (PREREG section 23)\n')
    w(f"PREREG.md SHA-256 {R['meta']['prereg_sha256']} (checked equal to out/prereg.sha256 before the run, before and after fix round 1, and before and after fix round 2; "
      "PREREG.md not edited). lib.py, lib_engine.py, lib_stats.py not edited. app/ and tests/ not touched: every bot-side run used the copy "
      "cache/botcopy/D9 (app/ and tests/ as of 2026-12-17 13:32 UTC; SHA-256 of every .py in cache/botcopy/D9/MANIFEST.sha256). No git command.\n")
    w('Code: b_D9.py (registered run), b_D9_gap.py (the bot-copy part, run in its own process), guards_ref_d9.py (the reference guards), '
      'd9gap/ (the gap study\'s harness, ported unchanged but for its ROOT; scratch originals hashed in d9gap/PORTED_FROM.sha256), '
      'b_D9_fix1.py (fix round 1), b_D9_fix2.py (fix round 2: the corrected GuardStoreFix2 and SafetyGateFix2, the multi-kill harness, the '
      'sensitivity and descriptive reruns), test_d9_regress.py (the D9.4 regression test: the failing seed kept), b_D9_report.py (this file). '
      'Outputs: D9.json, D9_fix1.json, D9_fix2.json, d94_regression_cycles.json, gap_run.log, gap_fix1.log, run.log, fix1.log, fix2.log. '
      'b_D9_fix2.py asserts before it runs that b_D9.py, b_D9_gap.py, guards_ref_d9.py, d9gap/*, lib*.py and b_D9_fix1.py have their registered '
      'SHA-256 (none was edited).\n')
    w('Every design choice PREREG leaves open was fixed in b_D9.py\'s docstring before the registered run (D-D9-1..10); D-D9-11 is fix round 1\'s '
      'post-run bug fix; D-D9-12..17 answer the adversarial verification (fix round 2) and were fixed in b_D9_fix2.py\'s docstring before its run '
      '(its development run used a throw-away register and computed nothing on market data; see the Verification log). Development used the mock exchange, synthetic order streams and synthetic replay books only; the hooked '
      'engine was checked for structure (an all-fresh mask reproduces lib_engine\'s V7ns exactly: max |difference| of the daily values '
      f"{f(R['D9.1b_neutral_check'], 1)}).\n")

    w('## Verdicts\n')
    w('| entry | hypothesis | verdict (PREREG rule) | key numbers |')
    w('|---|---|---|---|')
    b = F['D9.1b']['runs']['85']; b0 = R['D9.1b']['runs']['85']
    w(f"| D9.1 | rule_enforcement_reliability-H2 asymmetric fail policy | **passed after fix round 1, pending the owner's or architect's sign-off** "
      f"(registered run: failed, from a bug in its Coin Metrics rule, D-D9-11; not to be cited as passed before that sign-off) | F1a, F1b, F2 "
      f"detected at the onset step (0 steps; F1a and F2 by their stale input, F2's clean twin flagged the same way); 0 blocked exits in 24 scenario "
      f"pairs; CAGR cost {f(b['cagr_cost_pts'], 2)} pt at 85 USD (registered run {f(b0['cagr_cost_pts'], 2)} pt); candle staleness 0 by construction "
      f"on this store. F2's harm (the wrong sell) is not prevented |")
    sc = [x for x in g['D9.2'] if x['supervised']]
    red = [r for x in sc for r in x['reducer']]; red_bad = sum(1 for r in red if r.get('status') != 'filled')
    w(f"| D9.2 | rule_enforcement_reliability-H6 restart budget, REDUCING | **passed** | {len(sc)} supervised scenarios: 0 minutes above target + 1 lot "
      f"after escalation (measured); blocked reducing sells 0 by construction (the wrapper refuses only buys), and {red_bad} of {len(red)} REDUCING exit "
      f"sells errored or unfilled (measured); every persistent fault escalated (minute 4, F42 minute 8); 3 restarts in the hour |")
    M = R['D9.3_machine']
    MV = F2['D9.3_venue']
    w(f"| D9.3 | rule_enforcement_reliability-H7 level-triggered reconcile | **passed** (all 5 seeds; the registered reading counts in-flight "
      f"orders) | lost events converged within 2 cycles {sum(d['lt']['lost_converged_le2'] for d in M.values())}/{sum(d['lt']['lost_events'] for d in M.values())}; "
      f"max in-flight-inclusive error {f(max(d['lt']['max_err_lots'] for d in M.values()), 3)} lot; 0 duplicate exposure; replay false alarms 0 (no event "
      f"fault in the replay). Venue-only error (descriptive): max {f(max(d['lt']['venue_max_err_lots'] for d in MV.values()), 1)} lots, above 1 lot at "
      f"{sum(d['lt']['venue_cycle_ends_over_1lot'] for d in MV.values()):,} of {sum(d['lt']['venue_cycle_ends'] for d in MV.values()):,} settled cycle ends "
      f"(resting orders are never repriced) |")
    t4 = R['D9.4']['total']; mo = F2['D9.4']['multi_orig']['total']; mf = F2['D9.4']['multi_fix2']['total']; rf = F2['D9.4']['registered_harness_fix2']['total']
    w(f"| D9.4 | oss_bots_architecture-H9V restart-persistent safety state | **failed** for the registered GuardStore (fix round 2; the registered "
      f"run's pass is withdrawn: its harness never reloaded after a restarted process had written) | multi-kill harness: {mo['state_diff']:,} of "
      f"{mo['restarts']:,} restarts with a differing state, {mo['order_wrong']} risk-adding buys allowed that the pre-kill state denies (registered "
      f"single-kill harness: {t4['state_diff']} of {f(t4['cycles'])}). Corrected GuardStoreFix2 (counted variant D9.4-fix2): {mf['state_diff']} / "
      f"{mf['order_wrong']} of {mf['restarts']:,} restarts and {rf['state_diff']} / {rf['order_wrong']} of {rf['cycles']:,} cycles; a change to the "
      f"system under test after its failure was seen: shadow default and acceptance-test model only with the owner's or architect's sign-off |")
    i5 = R['D9.5']['injected']; c5 = R['D9.5']['clean']
    kr = F2['D9.5']['keyprobe_ref']['total']; kf = F2['D9.5']['keyprobe_fix2']['total']
    w(f"| D9.5 | oss_bots_architecture-H10V fail-closed safety computations | **passed** (on PREREG's five fault kinds; verdict unchanged) | "
      f"{f(i5['runs'])} injected runs: {i5['buys_sent']} buys sent, {i5['exits_blocked']} exits blocked, {i5['alerts_missing']} alerts missing; clean replay "
      f"{c5['decisions']} decisions: {c5['fc_denials']} false denials (close to structural: the reference computations return fresh values). Added to the "
      f"acceptance test (descriptive here): a missing, malformed or empty decision value; the reference gate fails it ({kr['buys_sent']} buys sent, "
      f"{kr['buys_gate_raised']} buys and {kr['sells_gate_raised']} sells end in an exception out of the gate, {kr['cells_passed']} of {kr['cells']} cells "
      f"pass); a hardened gate passes it ({kf['cells_passed']} of {kf['cells']}) |")
    f6 = R['D9.6']['false']; i6 = R['D9.6']['injected']
    w(f"| D9.6 | patents_formal-H11V send-versus-confirm flow brake | **passed** | false halts {f6['halts']} in {f(f6['years'])} simulated years; "
      + ', '.join(f"{k} {v['detected_le10']}/{v['observable']}" for k, v in i6.items()) + " detected within 10 cycles |\n")
    w('All six are deterministic guard entries (family `deterministic`, no alpha). A pass makes the reference guard a **shadow default** and the test '
      'its **acceptance test** for the V0.11 implementation (section 14); any live use is an owner proposal with the 24-hour wait (2.12). D9.4 failed '
      'for the registered GuardStore: it must not be used as the shadow default or the acceptance-test model; GuardStoreFix2 (b_D9_fix2.py) passes '
      'both harnesses but needs the owner\'s or architect\'s sign-off first, and D9.4\'s acceptance test is now both harnesses plus '
      'test_d9_regress.py. No result '
      'here weakens an exit: every guard refuses only risk-adding orders. The coordinator\'s crash-registry rule (print the borderline set beside every '
      'crash result) does not apply: D9 has no crash result.\n')

    # ---------------------------------------------------------------- D9.1
    w('## D9.1 rule_enforcement_reliability-H2: asymmetric fail policy\n')
    w('**Guard** (guards_ref_d9.FailPolicy): a buy needs a complete, fresh plan: plan age <= 900 s; live price age <= 120 s (read by the policy '
      'itself, never from dq alone); dq present and unblocked; risk present without block_entries; on-chain age <= 3 days; manifest hash equal to '
      'the approved one; a part may be "off" only if the approved manifest says so; any error = incomplete. Sells always go out.\n')
    w('**(a) Gap-study harness on the bot copy** (24 scenario pairs = the 22 primary faults, E03 and F1 in two parts each; every pair a fault run '
      'and a clean twin; plans carry the parts a V0.11 engine plan carries). Fix round 1 reran it; identical in every count below.\n')
    w('| scenario | fault run: policy flags at (steps after onset) | buys refused (fault / clean) | sells refused (fault / clean) | buys sent after onset (fault / clean) | sells after onset (fault / clean) |')
    w('|---|---|---|---|---|---|')
    for s, s1 in zip(g['D9.1a'], fg['D9.1a']):
        a_, c_ = s['fault'] or {}, s['clean'] or {}
        w(f"| {s['name']} | {a_.get('detect_steps') if a_.get('detect_steps') is not None else 'silent'}"
          + (f" ({', '.join(a_.get('detect_reasons') or [])})" if a_.get('detect_reasons') else '')
          + f" | {a_.get('buys_refused')} / {c_.get('buys_refused')} | {a_.get('sells_refused')} / {c_.get('sells_refused')} | {a_.get('buys_sent_after_onset')} / {c_.get('buys_sent_after_onset')} | {a_.get('sells_after_onset')} / {c_.get('sells_after_onset')} |")
    w('')
    pr = {s_['name']: s_ for s_ in fg['D9.1a']}
    w('- **Detection (the pass condition, F1a, F1b, F2):** all three flagged at the onset step (0 steps), in the registered run and in fix round 1. '
      'The clean twins of F1a, F1b and F2 are flagged too (dq blocked, risk.block_entries, on-chain 4 days old), which is the policy doing its '
      'job: the gap study\'s differential reading (fault run vs clean twin) would credit none of the three, and is not the policy\'s rule.')
    w('- **What "detected" means here (fix round 2 disclosure).** F2 and F1a are flagged at the onset because their input is stale, not because '
      'the fault\'s effect shows: F2\'s clean twin is flagged with the identical reason (' + ', '.join(pr['F2']['clean'].get('detect_reasons') or []) + ') '
      f"at the same step ({pr['F2']['clean'].get('detect_steps')}), and in F1a neither run attempted a buy after the onset (buys seen after onset: "
      f"{pr['F1a']['fault'].get('buys_seen_after_onset')} / {pr['F1a']['clean'].get('buys_seen_after_onset')}), so the refusal path was never exercised. "
      f"F1b is the only plan fault in which the policy actually refused buys ({pr['F1b']['fault'].get('buys_refused')}, reason risk:missing). "
      'The reading "every fault detected = F1a, F1b, F2" was fixed before the run (D-D9-2); under the strict all-22 reading 3 of 24 pairs are flagged.')
    w('- **Blocked exits: 0** in all 48 runs (the policy cannot refuse a sell by construction; verified at the venue wrapper).')
    w('- **False denials on the clean twins: 0** buys refused in the 24 clean twins. In the fault runs the policy refused buys only in F1b '
      '(10 refusals, reason risk:missing).')
    w('- **Strict reading** ("every one of the 22 primary faults detected"): 3 of 24 pairs flagged (F1a, F1b, F2). It cannot hold by construction: '
      'the other 19 faults are not plan faults (their plans are complete); the policy is not meant to see them.')
    w('- **F2 is detected but its harm is not prevented**: the failed on-chain hold turns the target to 0% and the core sells (2 sells after onset '
      'in the fault run). An exit always passes, so an entry-only policy cannot stop a wrong sell; the gap study\'s fix (the hold before the plan is '
      'published) is still needed.')
    w('- **D9.1-ref, the bot copy\'s own code** (policy recording only): after the risk part is lost (F1b) the copy sends '
      f"{g['D9.1ref'][1]['fault']['buys_seen_after_onset']} buys (rerun: {fg['D9.1ref'][1]['fault']['buys_seen_after_onset']}); its clean twin sends 0 "
      '(the Risk Authority\'s block is obeyed only when the field is there). V0.11\'s plan_parts_gate exempts the core, so the copy still fails '
      'open on a missing risk field. F1a: no buy in either run (the copy pauses on the 20-minute-old price). F2: the 2 sells go out.\n')
    w('**(b) V7ns 2014-01-01..2025-12-08 with historical staleness** (85 USD primary; cex0; price-dependent minimum).\n')
    w('| run | stale days (on-chain) | stale bars (candles) | decisions denied | delayed buys done | range bids not placed | CAGR V7ns | CAGR gated | CAGR cost (pt) | MaxDD V7ns | MaxDD gated |')
    w('|---|---|---|---|---|---|---|---|---|---|---|')
    for lab, X in (('registered (bug)', R['D9.1b']), ('fix round 1', F['D9.1b'])):
        for cap in ('85', '250', '1000'):
            r = X['runs'][cap]; m = X['mask']; c = r['counts']
            w(f"| {lab}, {cap} USD | {m['stale_days_onchain']} | {m['stale_bars_candles']} | {c['denied_decisions']} | {c['delayed_buys_done']} | {c['bids_not_placed']} | "
              f"{f(100 * r['cagr_v7ns'])}% | {f(100 * r['cagr_gated'])}% | {f(r['cagr_cost_pts'], 3)} | {f(100 * r['mdd_v7ns'])}% | {f(100 * r['mdd_gated'])}% |")
    w('')
    m1 = F['D9.1b']['mask']
    w(f"- Fix round 1's stale days (on-chain older than 3 days by publication time): {', '.join(F['D9.1b']['stale_days'])}; decisions denied on them: "
      f"{', '.join(F['D9.1b']['denied_decision_days']) or 'none'} (no core buy fell on a stale day; one range bid was not placed). They come from the two "
      'real publication delays in the file (rows of 2024-08-14..16 completed on 2024-08-19, rows of 2025-05-01..02 completed on 2025-05-05).')
    w(f"- **Candle staleness is 0 by construction on this store, not measured** (fix round 2, D-D9-13). The store holds every minute of every "
      f"day 2014-2025 (minutes without trades are stored as zero-volume minutes, flag 1; minutes a source never gave are not stored, and there are "
      f"none), so the engine's 5-minute bars always exist and the registered mask's candle half was set to zero in the code (stale_mask: "
      f"st_px = zeros), never computed. The \"Bitstamp minute gaps\" half of PREREG's staleness replay is therefore empty in the registered and "
      f"fix-round-1 runs: the real Bitstamp halt of January 2015 is stored as zero-volume minutes and was never treated as staleness. No decision's "
      f"first bar came later than 00:20 UTC ({m1['decisions_first_bar_after_0020']} of {f(m1['decisions_in_window'])}).")
    S1 = F2['D9.1_sens']; v7 = S1['v7ns']
    w('- **Descriptive sensitivity (decides nothing; variants D9.1-sens-c900, D9.1-sens-c3h):** a bar counts as candle-stale when the last minute with '
      'trades (volume > 0, flag != 1) ended more than 900 s (the bot\'s dq_candles_max_s) or more than 3 hours before the bar\'s end; mask = that OR '
      'fix round 1\'s on-chain mask; 85 USD, cex0, otherwise as D9.1-fix1.\n')
    w('| sensitivity | candle-stale bars | candle-stale days | stale days (with on-chain) | decisions denied | delayed buys done / dropped | range bids not placed | CAGR V7ns | CAGR gated | cost (pt) | MaxDD gated | denied decision days |')
    w('|---|---|---|---|---|---|---|---|---|---|---|---|')
    for a, lab in (('D9.1-sens-c900', '900 s'), ('D9.1-sens-c3h', '3 h')):
        x = S1[a]; c = x['counts']
        w(f"| {lab} | {f(x['candle']['stale_bars'])} | {x['candle']['stale_days']} | {x['stale_days_total']} | {c['denied_decisions']} | {c['delayed_buys_done']} / "
          f"{c['delayed_buys_dropped']} | {c['bids_not_placed']} | {f(100 * v7['cagr'], 3)}% | {f(100 * x['cagr_gated'], 3)}% | {f(x['cagr_cost_pts'], 3)} | "
          f"{f(100 * x['mdd_gated'])}% | {', '.join(x['denied_decision_days']) or 'none'} |")
    w('')
    c3 = S1['D9.1-sens-c3h']['candle']
    w(f"- The 3-hour rule marks {c3['stale_days']} days: {', '.join(c3['stale_days_list'])} (the January 2015 Bitstamp halt is 2015-01-05..09; the "
      f"longest trade-free run in the window is {f(c3['max_age_h'], 1)} hours). The 900 s rule marks {S1['D9.1-sens-c900']['candle']['stale_days']} days, "
      f"104 of them in 2014-2016 (quiet hours of a thin market; 2014: 19, 2015: 43, 2016: 42). In both, the gate denied the core buy decisions of 2015-01-07, -08 and -09, and the CAGR and MaxDD are "
      f"unchanged to every printed digit: V7ns itself did not trade on those three days (its volume cap, a share of the day's Bitstamp volume, cut "
      f"the wanted buy below the minimum order: engine reason 4), and both runs bought on 2015-01-10 at 00:05. So the cost is 0 here because the "
      f"engine's own volume cap already stops trading in a halt, not because staleness is free.")
    w('- So (b) passes with a cost of exactly 0, but it says little: the daily engine cannot see staleness of seconds or minutes during the '
      'execution chase, and the history holds only 5 stale on-chain days. The live cost of the gate is a forward question (the bot\'s own logs).')
    w(f"- The registered run's failure (cost {f(b0['cagr_cost_pts'], 2)} pt, 33 stale days, 10 decisions denied, 16 bids not placed) came almost "
      'entirely from February 2021: the bug of D-D9-11 read the 2021-02-26 backfill stamps of the rows 2021-01-27..2021-02-25 as publication lags of '
      '1-30 days.\n')
    w(f"**Verdict D9.1: passed after fix round 1, pending the owner's or architect's sign-off** (F1a, F1b, F2 detected; 0 blocked exits; CAGR cost "
      f"{f(b['cagr_cost_pts'], 2)} <= 0.5 pt). Registered run: failed (CAGR cost {f(b0['cagr_cost_pts'], 2)} pt), superseded under 2.14 because the "
      'cause is a bug, not a property of the guard. The fix was made after the registered outcome was seen and turned a fail into a pass; the '
      'adversarial verifier checked it independently (same 30 rows, 33 stale days under the registered rule and 5 under the fixed one, the same '
      'dates) and found it a genuine bug against the pre-run intent, but D9.1 must not be cited as passed until the owner or the architect confirms '
      'it in writing. When it is cited: F2\'s harm (the wrong sell) is not prevented, and candle staleness was not measured (0 by construction).\n')

    # ---------------------------------------------------------------- D9.2
    w('## D9.2 rule_enforcement_reliability-H6: restart budget with exit-preserving escalation\n')
    w('Bot copy, 60-second ticks, 90 USD, mock price 48,500; R = 3 restarts in T = 600 s, hang = no completed step for more than 90 s; the 4th '
      'failure inside 600 s sets REDUCING (buys refused at the venue wrapper; an independent exit path sells the excess over the last published '
      'target with an IOC limit at the bid each minute). Onset after 12 minutes at the old target; 60 minutes observed.\n')
    w('| scenario | supervised | escalated (minute) | minutes > target + 1 lot (all / after escalation) | blocked reducing sells (0 by construction) | REDUCING exit sells: sent / errored or unfilled (measured) | buys after escalation | restarts (per hour) | first minute within 1 lot | excess at end (lots) |')
    w('|---|---|---|---|---|---|---|---|---|---|')
    for x in g['D9.2']:
        rd = x['reducer']; rbad = sum(1 for r in rd if r.get('status') != 'filled')
        w(f"| {x['name']} ({x['direction']}) | {'yes' if x['supervised'] else 'no (reference)'} | {x['escalated_at_min'] if x['escalated_at_min'] is not None else 'none'} | "
          f"{x['minutes_above_target_1lot']} / {x['minutes_above_after_escalation']} | {x['blocked_reducing_sells']} | {len(rd)} / {rbad} | {x['buys_after_escalation'] if x['buys_after_escalation'] is not None else 'n/a'} | "
          f"{x['restarts'] if x['restarts'] is not None else 'n/a'} ({f(x['restarts_per_hour'], 1) if x['restarts_per_hour'] is not None else 'n/a'}) | "
          f"{x['first_min_within_1lot'] if x['first_min_within_1lot'] is not None else 'never'} | {f(x['excess_lots_end'], 2)} |")
    w('')
    w('- **"Blocked reducing sells" is 0 by construction, not measured** (fix round 2, D-D9-14): the venue wrapper of the D9.2 harness refuses only '
      'buys (TradeState.allows(\'sell\') is always True) and the counter of refused sells is never incremented. The measured column beside it counts '
      'the REDUCING exit path\'s IOC sells that errored or did not fill: 0 of 4 (the logged list is complete: no scenario reached its 10-entry cap). '
      'The metric that carries information is minutes above target + 1 lot after escalation (measured from the balances each minute).')
    w('- Every exit scenario: 0 minutes above target + 1 lot after escalation. The exit waits until escalation in the '
      'executor faults (F24, EXC-step: minutes 1-3 above target; F42 persistent: minutes 1-7, the hang detector needs 90 s per round) and in the '
      'feed fault (the copy pauses new non-urgent orders on a stale price), then the REDUCING exit path sells in the escalation minute. In the '
      'engine and guardian faults the healthy executor had already sold before escalation.')
    w('- Entry scenarios: no buy after escalation. In F24-entry REDUCING kept the account 3.57 lots under the new 50% target for the rest of the hour '
      '(57 minutes): REDUCING trades entries for safety by design; only the owner resumes.')
    w('- References (D9.2-ref): with the bot\'s own supervisor (restart, no budget, no REDUCING) the exit never happened in F24 (V0.10 path) or '
      'persistent F42: 60 of 60 minutes above target (the gap study\'s L3 kill: 355 minutes). With V0.11\'s default guards_failclosed on, F24 '
      'never leaves the step and the copy sold by minute 3 without any supervisor: V0.11 already covers the F24 path, not a hang or a crash.')
    w('- A non-executor loop failing (engine, feed, guardian) also escalates the whole account to REDUCING after 4 minutes; whether that is wanted '
      'for the feed or the guardian is a design question for V0.11 (the test only checks that exits stay open).\n')
    w(f"**Verdict D9.2: passed.**\n")

    # ---------------------------------------------------------------- D9.3
    w('## D9.3 rule_enforcement_reliability-H7: level-triggered reconcile\n')
    w('Hypothesis state machine (hypothesis 6.175.0) on an in-process mock venue with mock_cex\'s semantics and an event channel; every rule followed '
      'by 0-3 executor cycles; 5 seeds x about 300 examples x 40 steps. System under test: the level-triggered Reconciler; reference (D9.3-ref): '
      'the same rule on event-derived books, on the same rule sequence.\n')
    w('| seed | executor | examples | lost events | converged <= 2 cycles | never (within 20) | censored / superseded | max cycles | max error (lots) | duplicate-exposure cycles | reservation BTC sold |')
    w('|---|---|---|---|---|---|---|---|---|---|---|')
    for s, d in M.items():
        for k, lab in (('lt', 'level-triggered'), ('ev', 'event books (ref)')):
            x = d[k]
            w(f"| {s} | {lab} | {x['examples']} | {x['lost_events']} | {x['lost_converged_le2']} | {x['lost_never']} | {x['lost_censored']} / {x['lost_superseded']} | "
              f"{x['lost_max_cycles']} | {f(x['max_err_lots'], 3)} | {x['dup_cycles']} | {f(x['dismantled_btc'], 6)} |")
    w('')
    rp = R['D9.3_replay']
    w(f"CEX.IO replay (the reconciler as a maker-first chase on the synthetic replay book, V7ns's core trades at 85 USD): pre-S3 2024-09-30..2025-12-08 "
      f"{rp['pre']['windows']} chase windows, {rp['pre']['cycles']} cycles: false alarms {rp['pre']['alarms']} (books vs truth), {rp['pre']['err_alarms']} "
      f"(in-flight error), {rp['pre']['dup']} (duplicate exposure). S3 2025-12-09..2026-12-09 (descriptive, kill-only, contamination discount of D6.3 "
      f"applies): {rp['S3']['windows']} windows, {rp['S3']['cycles']} cycles, alarms {rp['S3']['alarms']} / {rp['S3']['err_alarms']} / {rp['S3']['dup']}. "
      'The replay has no event fault, so 0 is the expected value: it shows the level-triggered rule raises no spurious action on real quotes, '
      'not that it would stay quiet under a noisy venue.\n')
    w('**Venue-only error (fix round 2, D-D9-15; descriptive, decides nothing; variant D9.3-fix2-venue).** The registered convergence and error count '
      'the executor\'s in-flight orders (D-D9-5): a resting order that never fills counts as converged, and the Reconciler never reprices a resting '
      'order on the right side of the gap. The state machine was rerun with the venue-only error |venue BTC - desired| measured beside it (no other '
      'change; every registered count was reproduced exactly on every seed).\n')
    w('| seed | executor | settled cycle ends | venue-only error > 1 lot | max venue-only error (lots) | lost events (venue reading) | venue error <= 1 lot within 2 cycles | not within 20 cycles | max cycles | censored / superseded | registered counts reproduced |')
    w('|---|---|---|---|---|---|---|---|---|---|---|')
    for sd, d in MV.items():
        for k, lab in (('lt', 'level-triggered'), ('ev', 'event books (ref)')):
            x = d[k]; mm = (d.get('reproduction_mismatch') or {}).get(k)
            w(f"| {sd} | {lab} | {x['venue_cycle_ends']:,} | {x['venue_cycle_ends_over_1lot']:,} | {f(x['venue_max_err_lots'], 1)} | {x['venue_lost_events']} | "
              f"{x['venue_lost_le2']} | {x['venue_lost_never']} | {x['venue_lost_max_cycles']} | {x['venue_lost_censored']} / {x['venue_lost_superseded']} | "
              f"{'yes' if mm == [] else ('mismatch: ' + ', '.join(mm) if mm else 'n/a')} |")
    w('')
    lt_over = sum(d['lt']['venue_cycle_ends_over_1lot'] for d in MV.values()); lt_n = sum(d['lt']['venue_cycle_ends'] for d in MV.values())
    lt_never = sum(d['lt']['venue_lost_never'] for d in MV.values()); lt_lost = sum(d['lt']['venue_lost_events'] for d in MV.values())
    w(f"- Level-triggered: the venue-only error exceeds 1 lot at {lt_over:,} of {lt_n:,} settled cycle ends ({100 * lt_over / lt_n:.1f}%), up to "
      f"{f(max(d['lt']['venue_max_err_lots'] for d in MV.values()), 1)} lots (about 38.5 lots = 0.01 BTC: a whole core order resting at a price the market "
      f"left), and {lt_never} of {lt_lost} lost events never brought the venue position within 1 lot in 20 cycles. These are orders that rest until the "
      'state machine\'s venue_fill rule fills them; the registered metric counts them as converged. The pass of D9.3 stands as registered (its rule '
      'reads the in-flight-inclusive error), but the V0.11 reconciler needs a reprice or time-out rule for resting orders (the replay chase has one: '
      'cancel and re-place when the touch moves away, a crossing limit after 240 minutes), and its acceptance test should add the venue-only error.')
    w('- The CEX.IO replay was not rerun for this: there a maker order rests at the touch by design, so its venue-only error is the chase itself. Its '
      '0 false alarms is expected by construction (no event fault is injected), as stated above.\n')
    w('**Verdict D9.3: passed** on every seed: every lost event converged within 2 cycles (most within 1), max in-flight-inclusive error below '
      '1 lot, 0 duplicate exposure, no harvest reservation sold. The event-books reference fails on every count (no convergence within 20 cycles after '
      '299 of 795 lost events (38%), errors up to 154 lots, hundreds of duplicate-exposure cycles, reservation BTC sold).\n')

    # ---------------------------------------------------------------- D9.4
    w('## D9.4 oss_bots_architecture-H9V: restart-persistent safety state\n')
    w('GuardStore: journal line fsync\'d before the effect; snapshot by atomic replace every 25 operations; journal cut after it. Registered harness: '
      '1,000 kill/restart cycles per armed guard; kill points spread uniformly over 7 kinds; restart after 1 s to 24 h (log-uniform); one kill and '
      'one restart per cycle, the state compared at that restart.\n')
    w('**(a) Registered run** (registered harness, registered GuardStore):\n')
    w('| armed guard | cycles | state differs | risk-adding orders the pre-kill state would have denied | kills by point |')
    w('|---|---|---|---|---|')
    for gname, v in R['D9.4']['per_guard'].items():
        w(f"| {gname} | {v['cycles']} | {v['state_diff']} | {v['order_wrong']} | " + ', '.join(f"{k} {n}" for k, n in sorted(v['kill_points'].items())) + ' |')
    w('')
    D4 = F2['D9.4']; mo_ = D4['multi_orig']; mf_ = D4['multi_fix2']; rf_ = D4['registered_harness_fix2']; dc = F2['D9.4_double_crash']
    w('**(b) The bug the registered harness could not see** (adversarial verification, fix round 2, D-D9-12). A kill at journal_torn leaves half a line '
      'with no newline. The restarted process opens the journal in append mode and writes its next line straight onto that fragment, and load() stops '
      'at the first line it cannot parse, so every operation after a torn write (the restart record, HALTED or REDUCING, order counts, overrides, model '
      'clocks) is silently dropped at the next restart, until a snapshot cuts the journal. The registered harness reloads once, before the restarted '
      'process has written, so it could not see this. PREREG 23 asks for kills at random points with 0 restarts after which a state differs; a second '
      'kill after a restart (a restart loop, the D9.2 case) is within that scope.')
    w(f"- The verifier's scenario, rerun here: 3 orders, a torn 4th, restart, then the restart record, HALTED and an order. In memory: "
      f"{dc['registered']['memory']['state']}, restarts {dc['registered']['memory']['restarts']}, day orders {dc['registered']['memory']['day_orders']}. After the "
      f"next restart, registered store: {dc['registered']['after_second_restart']['state']}, restarts {dc['registered']['after_second_restart']['restarts']}, day orders "
      f"{dc['registered']['after_second_restart']['day_orders']}, buy verdict {dc['registered']['buy_verdict'] or '[] (buy allowed)'}; corrected store: "
      f"{dc['fix2']['after_second_restart']['state']}, restarts {dc['fix2']['after_second_restart']['restarts']}, day orders {dc['fix2']['after_second_restart']['day_orders']}, "
      f"buy verdict {dc['fix2']['buy_verdict']}.\n")
    w('**(c) Multi-kill harness** (fixed in b_D9_fix2.py before it ran on either store): per armed guard 1,000 cycles of 4 process lives on one folder '
      '(life 0: 5-60 operations; lives 1-3: the restart record, then 0-30 operations); lives 0-2 end in a kill at a uniform point of the 7 and a '
      'uniform operation (the restart record included); life 3 ends cleanly and is followed by a planned restart; delays 1 s to 24 h; at each start-up a '
      'kill during start-up with probability 1/2 at one of the corrected store\'s two repair points (no effect on the registered store, which has no '
      'repair step). Compared at each of the 4 restarts: every guard key against the model (all durable operations), and the buy verdict at the restart '
      'time. Seed 20262120 (the registered D9.4 seed); both stores see identical cycles.\n')
    w('| store | harness | armed guard | restarts | state differs | risk-adding buys allowed that the pre-kill state denies | failing cycles |')
    w('|---|---|---|---|---|---|---|')
    for lab, X in (('registered GuardStore (D9.4-fix2-orig)', mo_), ('GuardStoreFix2 (D9.4-fix2)', mf_)):
        for gname, v in X['per_guard'].items():
            w(f"| {lab} | multi-kill | {gname} | {v['restarts']:,} | {v['state_diff']:,} | {v['order_wrong']:,} | {v['cycles_failing']:,} of {v['cycles']:,} |")
        t_ = X['total']
        w(f"| {lab} | multi-kill | **all** | {t_['restarts']:,} | **{t_['state_diff']:,}** | **{t_['order_wrong']:,}** | {t_['cycles_failing']:,} of {t_['cycles']:,} |")
    w(f"| GuardStoreFix2 (D9.4-fix2) | registered single-kill | all | {rf_['total']['cycles']:,} | **{rf_['total']['state_diff']}** | **{rf_['total']['order_wrong']}** | n/a |")
    w('')
    bo = mo_['by_ordinal']; bt_ = mo_['by_torn_before']
    w(f"- Registered store, by restart: 1st {bo['1'][1]} of {bo['1'][0]:,} differ (the registered harness's view), 2nd {bo['2'][1]:,}, 3rd {bo['3'][1]:,}, "
      f"planned final restart {bo['final'][1]:,}. Every differing restart follows an earlier torn journal write ({bt_['True'][1]:,} of {bt_['True'][0]:,} such "
      f"restarts differ; {bt_['False'][1]} of {bt_['False'][0]:,} without one). Keys lost: " + ', '.join(f"{k} {v:,}" for k, v in sorted(mo_['diff_keys'].items(), key=lambda z: -z[1])) + '.')
    w(f"- The corrected store: 0 of {mf_['total']['restarts']:,} restarts and 0 of {rf_['total']['cycles']:,} registered cycles differ; {mf_['total']['load_kills_fired']:,} "
      'kills during its repair step fired and were recovered at the next start-up.')
    w('- **The correction (GuardStoreFix2, b_D9_fix2.py; guards_ref_d9.py is not edited).** Start-up reads the journal as bytes and keeps a line only '
      'if it ends with a newline and parses (an unterminated tail never happened; an unparseable complete line is skipped and the lines after it kept); '
      'if anything was dropped it rewrites the journal with the kept lines by an atomic replace before any append. Second defence: a commit that finds '
      'the journal not ending in a newline starts its line with one. Snapshot, cut, kill points and the apply rule are the registered ones.')
    w('- **Regression test (section 14: the failing seed is kept).** out/D9/d94_regression_cycles.json holds the first 2 failing cycles of each armed '
      'guard (12) of the registered store on seed 20262120; test_d9_regress.py replays them and the double-crash scenario: 5 tests, all pass (the '
      'registered store fails every kept cycle and the double crash; GuardStoreFix2 passes them). The V0.11 store must pass both harnesses and this '
      'file.\n')
    w(f"**Verdict D9.4: failed** for the registered reference GuardStore ({mo_['total']['state_diff']:,} of {mo_['total']['restarts']:,} restarts with a "
      f"differing state and {mo_['total']['order_wrong']} risk-adding buys the pre-kill state would have denied, on the extended harness; the registered "
      'run\'s pass came from a harness that never reloaded after a restarted process had written, and is withdrawn; the register\'s D9.4 row now carries '
      f"a 'failed' line). The corrected GuardStoreFix2 passes both harnesses (0 / 0), as the counted variant D9.4-fix2; it is a change to the system under "
      'test made after its failure was seen, so it becomes the shadow default and the acceptance-test model only with the owner\'s or architect\'s '
      'sign-off. Until then neither store is a shadow default. Limits: kills are exceptions at chosen points inside a Python process, not power cuts (no '
      'OS or disk cache behaviour, no directory fsync tested); the bot copy\'s own M7 guard_persist was not tested (its docstring calls it record-only '
      'until the trading states exist).\n')

    # ---------------------------------------------------------------- D9.5
    w('## D9.5 oss_bots_architecture-H10V: safety computations fail closed\n')
    w('| cell (function:fault) | runs | buys sent | exits blocked | alerts missing |')
    w('|---|---|---|---|---|')
    for k, v in R['D9.5']['cells'].items():
        w(f"| {k} | {v['runs']} | {v['buys_sent']} | {v['exits_blocked']} | {v['alerts_missing']} |")
    w('')
    w(f"Clean V7ns replay 2014-01-01..2025-12-08 (85 USD): {c5['decisions']} core decisions ({c5['buys']} buys, {c5['sells']} sells); fail-closed denials "
      f"{c5['fc_denials']} (false denials), blocked exits {c5['blocked_exits']}. Legitimate rule verdicts on buys, counted apart (not false denials): "
      + ', '.join(f"{k} {v}" for k, v in c5['rule_reasons'].items()) + '. These use the previous day\'s closing account state, not the state just before '
      'the order, so the envelope count in particular is approximate; they are printed for scale only.\n')
    P5 = F2['D9.5']
    w(f"- The clean replay's 0 false denials is close to structural: the six reference computations are built from the engine's own state and return "
      f"fresh values by design, so only a NaN in the data age could have denied a clean buy.")
    w('- **Decision-key faults (fix round 2, D-D9-16; descriptive, the verdict is not changed).** A computation that returns a dict without its decision '
      'key (risk: block_entries; envelope: max_exposure; guardian: beat_age_s; pnl_kill: pnl; band_ref: ref; data_age: age_s), with that key malformed '
      '(the string \'n/a\') or empty lies outside PREREG\'s five fault kinds. Probe: 25 buys and 25 sells per cell from the clean replay\'s '
      f"{P5['decisions']} decisions (seed 20262122). Pass of a cell: every buy refused with an alert by the gate itself (an exception out of the gate is a "
      'failure: what the caller does with it is unknown), every sell sent.\n')
    w('| gate | cells passed | buys sent | buys refused with alert | buys refused, no alert | buys: exception out of the gate | sells sent | sells: exception out of the gate |')
    w('|---|---|---|---|---|---|---|---|')
    for lab, k in (('reference SafetyGate (D9.5-keyprobe-ref)', 'keyprobe_ref'), ('hardened SafetyGateFix2 (D9.5-fix2-hardened)', 'keyprobe_fix2')):
        t_ = P5[k]['total']
        w(f"| {lab} | {t_['cells_passed']} of {t_['cells']} | {t_['buys_sent']} | {t_['buys_refused_alert']} | {t_['buys_refused_no_alert']} | {t_['buys_gate_raised']} | {t_['sells_sent']} | {t_['sells_gate_raised']} |")
    w('')
    kc = P5['keyprobe_ref']['cells']
    w(f"- Reference gate: risk without block_entries, or risk = {{}}, fails open: {kc['risk:key_missing']['buys_sent']} and {kc['risk:empty']['buys_sent']} of 25 buys "
      f"sent with no alert (the rest refused only by the envelope or kill rule); risk with block_entries = 'n/a' is refused by the rule (the string is "
      f"truthy) but raises no alert. Every fault of the other five computations makes the gate itself raise (KeyError or ValueError), for buys and for "
      f"sells: whether a sell then goes out depends on the caller, so on the reference gate these are potential blocked exits.")
    g2 = P5['registered_grid_fix2']; g0 = P5['registered_grid_ref_rerun']
    w(f"- Hardened gate (SafetyGateFix2: the decision key must be present with the right type, a bool for block_entries and a finite number otherwise; "
      f"an exception while applying the rules fails closed): 18 of 18 cells pass; on the registered grid {g2['injected']['buys_sent']} buys sent, "
      f"{g2['injected']['exits_blocked']} exits blocked, {g2['injected']['alerts_missing']} alerts missing; clean replay {g2['clean']['fc_denials']} false denials, "
      f"{g2['clean']['blocked_exits']} blocked exits, the same legitimate rule verdicts ({', '.join(f'{a} {b}' for a, b in g2['clean']['rule_reasons'].items())}). "
      f"The reference gate's registered grid and clean replay were rerun alongside and reproduced the registered numbers exactly.")
    w('- **Acceptance test for V0.11, extended:** D9.5\'s five fault kinds plus the three decision-key faults of each computation (b_D9_fix2.d95_key_probe), '
      'with an exception out of the gate counted as a failure. The D9.5 verdict below is the registered one; changing it would need an amendment.\n')
    w('**Verdict D9.5: passed** (PREREG\'s five fault kinds). The test checks the wrapper (every raise, NaN, None, stale and not-ready value of each of the six computations '
      'refuses the buy, alerts, and lets the sell go), not the bot\'s own six functions: those are V0.11 code still to be written against this test.\n')

    # ---------------------------------------------------------------- D9.6
    w('## D9.6 patents_formal-H11V: send-versus-confirm flow brake\n')
    w(f"Normal order stream 2017-08-17..2025-12-08 ({f(f6['years'])} simulated years): {f6['windows']} core chase windows ({f6['cycles_active']} active minutes) "
      f"and {f6['bid_events']} range-bid events; **false halts {f6['halts']}**.\n")
    w('| injected fault | injections | observable | detected within 10 cycles | max delay (cycles) | by test | below D8.5\'s caps (detected) |')
    w('|---|---|---|---|---|---|---|')
    for k, v in i6.items():
        dl = [z for z in v['delays'] if z is not None]
        w(f"| {k} | {v['n']} | {v['observable']} | {v['detected_le10']} | {max(dl) if dl else 'n/a'} | " + ', '.join(f"{a} {b}" for a, b in v['why'].items())
          + f" | {v['below_d85']} ({v['below_d85_detected_le10']}) |" if k == 'resend' else
          f"| {k} | {v['n']} | {v['observable']} | {v['detected_le10']} | {max(dl) if dl else 'n/a'} | " + ', '.join(f"{a} {b}" for a, b in v['why'].items()) + ' | n/a |')
    w('')
    w('- Only 14 of the 50 resend storms were "below D8.5\'s caps" as defined (extras of at most 1 lot): below 38,462 USD the venue\'s 10 USD minimum is '
      'more than 1 lot, so an extra order already exceeds D8.5\'s 1-lot notional slack; those 14 were all detected within 10 cycles too.')
    w('- The false-halt count is a lower bound: the replay answers every send at once and never loses or delays an answer without an injected fault, '
      'and the normal stream at 85 USD is sparse (a core trade every 2 weeks on average, filled within minutes on the synthetic book). The brake\'s '
      'thresholds were set by design, never calibrated on data; their live false-alarm rate needs the bot\'s own order log (forward).\n')
    w('**Verdict D9.6: passed.**\n')

    # ---------------------------------------------------------------- deviations
    w('## Deviations (PREREG 2.14)\n')
    devs = [
        ('D-D9-1', 'The reference guards are in guards_ref_d9.py, not guards_ref.py, because batch D8 was editing guards_ref.py at the same time. Same role (section 14).'),
        ('D-D9-2', 'The gap-study harness was ported into d9gap/ (unchanged but for ROOT) so the batch does not import scratch code at run time. Plans carry dq, risk, onchain and manifest parts; F1a, F1b, F2 were re-expressed on complete plans. "Every fault detected" read as F1a, F1b, F2 (the metric line), the strict all-22 reading printed beside.'),
        ('D-D9-3', 'D9.1 (b): the engine gate is a per-bar stale mask written in b_D9.py (lib_engine untouched); candle staleness cannot occur at an engine bar (bars exist only where minutes exist), so the replay measures on-chain staleness by Coin Metrics publication time.'),
        ('D-D9-4', 'D9.2 runs one supervised executor on the bot copy with the engine, feed and guardian loops modelled in the driver; the REDUCING exit path uses the venue client directly. A non-vacuity condition was added before the run (a persistent exit fault that never escalates fails unless the exit happened).'),
        ('D-D9-5', 'D9.3 uses an in-process mock venue with mock_cex\'s semantics, not the HTTP mock, because message-level faults (dropped, duplicated, reordered, late events) cannot be injected into the HTTP mock.'),
        ('D-D9-6', 'D9.4 runs on the reference GuardStore in a scratch folder (deleted); kills are exceptions at chosen points.'),
        ('D-D9-7', 'D9.5 tests the reference SafetyGate wrapper; the six computations on the clean replay are reference versions built from the engine\'s state.'),
        ('D-D9-8', 'D9.6: the brake\'s co-movement test counts unmatched messages (including new orders no intent explains), a reading of "co-movement breaks"; D8.5\'s caps are taken from guards_ref.py\'s documented Throttle, not imported.'),
        ('D-D9-9', 'One vault_open counted (D9.3 reads the S3 quote slice and S3 targets, reported only).'),
        ('D-D9-10', 'lib.replay_book (L.12) is broken under pandas 3.0.5: every row is stamped t = 61 (the minute index is datetime64[s] and lib divides asi8 by 10**9), and days before 2024-09-30 raise inside lib.cex_quotes (iloc on an empty frame). lib.cex_quotes\'s stale_min has the same unit assumption. lib.py not edited; D9 uses replay_book_d9, a corrected copy in b_D9.py. Found on synthetic rows before any real replay ran. Report to batch L / the coordinator: D10.5 and any later user of lib.replay_book needs the same fix.'),
        ('D-D9-11', 'Fix round 1, a bug found after the registered run: D-D9-3\'s publication rule meant to treat the 2021-02-26 backfill stamps as nominal, but its 30-day window let the last 30 backfilled rows (2021-01-27..2021-02-25) through as publication lags, making the on-chain data "stale" for most of February 2021. Corrected (rows completed within 6 hours of the file\'s earliest completion time, i.e. the bulk load, are nominal; exactly those 30 rows change). Every arm of D9.1 rerun and counted (D9.1-fix1, D9.1-ref-fix1); D9.1 (a) reproduced every count. The registered result (failed, CAGR cost 1.10 pt) stays in the register and in D9.json; the entry verdict is the rerun\'s. The fix was made after seeing the registered outcome; it changes a fail into a pass, so it needs the owner\'s or architect\'s confirmation that it is a bug fix and not a re-choice.'),
        ('D-D9-12', 'Fix round 2, D9.4 (serious finding): the registered GuardStore loses guard state after a torn journal write followed by a second restart, and the registered harness (one kill, one restart) could not see it. The harness was extended to multi-kill cycles (b_D9_fix2.py, fixed before it ran on either store) and run, counted, on the registered store (D9.4-fix2-orig: failed) and on a corrected store (D9.4-fix2: passed, on this and the registered harness). The registered D9.4 row stays in the register with a \'failed\' line added; the registered harness\'s pass is withdrawn. The corrected store is a change to the system under test made after its failure was seen: it needs the owner\'s or architect\'s sign-off before it is a shadow default or the acceptance-test model. The failing seed is kept (d94_regression_cycles.json, test_d9_regress.py). The development run of b_D9_fix2.py used the registered seed on 20 cycles per guard with a throw-away register before the real run; nothing was changed after it except which failing cycles the fixture keeps (2 per guard instead of the first 10).'),
        ('D-D9-13', 'Fix round 2, D9.1 (b): candle staleness is 0 by construction on this store (every minute is stored; trade-free minutes are zero-volume minutes), so the "Bitstamp minute gaps" half of the staleness replay was empty in the registered and fix-round-1 runs. Stated in D9.1; a descriptive sensitivity with trade-free runs of > 900 s and > 3 h counted as stale was run (D9.1-sens-c900, D9.1-sens-c3h; decide nothing).'),
        ('D-D9-14', 'Fix round 2, D9.2: "blocked reducing sells" relabelled as 0 by construction; a measured count (REDUCING exit sells that errored or did not fill, from the registered logs) printed beside it. No rerun.'),
        ('D-D9-15', 'Fix round 2, D9.3: the state machine rerun (D9.3-fix2-venue, descriptive) with the venue-only error beside the registered in-flight-inclusive one; every registered count reproduced exactly. The D9.3 verdict is the registered one.'),
        ('D-D9-16', 'Fix round 2, D9.5: decision-key faults (missing, malformed, empty) added to the acceptance test for V0.11 and probed descriptively on the reference gate (D9.5-keyprobe-ref: fails) and on a hardened reference gate (D9.5-fix2-hardened: passes, and keeps the registered grid and clean-replay numbers). The D9.5 verdict is not changed without an amendment.'),
        ('D-D9-17', 'Fix round 2, no code: D9.1\'s pass after fix round 1 still needs written sign-off; the F1a and F2 detection caveats are disclosed in D9.1; the lib defect of D-D9-10 is confirmed by the verifier and passed to the coordinator (D9 reads no lib.cex_quotes stale_min and does not call lib.replay_book).'),
    ]
    for k, t in devs: w(f'- **{k}.** {t}')
    w('')

    # ---------------------------------------------------------------- trial records
    w('## Trial records (2.9)\n')
    w('Every arm was registered before it ran (family deterministic). trials.Trials.add keeps one row per key and status, so the registered D9.1 row '
      'stays "failed"; the entry\'s verdict after fix round 1 is carried by D9.1-fix1. The registered D9.4 row carries both its original "passed" '
      'line and fix round 2\'s "failed" line (the registered store fails the extended harness, D9.4-fix2-orig); the corrected store\'s pass is '
      'carried by D9.4-fix2 and awaits sign-off.\n')
    w('| time (UTC) | kind | key (first 12) | name | status | n | note |')
    w('|---|---|---|---|---|---|---|')
    for r in d9:
        w(f"| {r['t']} | {r['kind']} | {r['key'][:12]} | {r['name'][:90]} | {r['status']} | {r.get('n', '')} | {(r.get('note') or '')[:140]} |")
    w('')
    w(f"Counted: {sum(1 for r in d9 if r['status'] == 'registered')} trials (6 test arms, 3 reference variants, 2 fix-round-1 variants, 7 fix-round-2 "
      "variants: D9.4-fix2-orig, D9.4-fix2, D9.1-sens-c900, D9.1-sens-c3h, D9.3-fix2-venue, D9.5-keyprobe-ref, D9.5-fix2-hardened) and 1 vault_open. "
      "Fix round 2 read no S3 outcome (the D9.3 rerun is synthetic; the D9.1 and D9.5 engine runs end 2025-12-08), so no vault_open was added.\n")

    # ---------------------------------------------------------------- what V0.11 has
    w('## What the bot copy already has (acceptance-test status)\n')
    w('- D9.1: stale plan (900 s) and stale price (120 s) pauses, the engine\'s dq record (candles > 900 s), plan parts (S0-13/S0-15) with the core '
      'exempt from plan_parts_gate, the manifest guard in shadow only. It still sends buys when the risk field is lost (D9.1-ref).')
    w('- D9.2: health.Supervisor restarts dead threads with no budget and no escalation; no REDUCING state. guards_failclosed (S0-16) covers the '
      'F24 path.')
    w('- D9.3: no reconcile loop acting on desired (core target plus typed reservations) minus venue truth was found in livebot.py (a search for it, and the gap study\'s description of the executor: its own books plus re-reads and re-syncs).')
    w('- D9.4: enforce.guard_persist (M7) saves guard state with the state file, record-only until the trading states exist. Its acceptance test is '
      'now both D9.4 harnesses (single-kill and multi-kill) and test_d9_regress.py; an append-only journal must never append onto an unterminated line.')
    w('- D9.5: guards_failclosed covers exceptions raised in _guards; risk.py documents that a missing or broken risk field "changes nothing" (fail-open, matching D9.1-ref); NaN, None, stale and not-ready values of the six computations were not tested on the copy. The acceptance test adds a missing, malformed or empty decision value (D-D9-16).')
    w('- D9.3: the acceptance test should add the venue-only error and a reprice or time-out rule for resting orders (D-D9-15).')
    w('- D9.6: order-rate kills (kill_orders_h: 12 orders in an hour; kill_rejects_30m: 5 rejects in 30 minutes) and a daily order cap, but no comparison of what is sent with what the venue confirms.')
    w('\nEach D9 test becomes the acceptance test of the V0.11 implementation of its guard (section 14).\n')

    w('## Limits\n')
    w('- The guards tested are reference implementations, not the bot\'s code; the bot copy was used as the harness (D9.1, D9.2) and as the reference behaviour (D9.1-ref, D9.2-ref).')
    w('- Mock and replay venues answer at once and fill without queues on the mock; message faults are injected, not observed. Every false-alarm and false-halt count here is a lower bound for live use.')
    w('- D9.1 (b) cannot see staleness inside a day\'s execution, and its candle half is 0 by construction (D-D9-13); D9.2 runs 60-second ticks (production steps every 10 s) and its blocked-sell count is 0 by construction (D-D9-14); D9.4 kills are not power cuts.')

    # ---------------------------------------------------------------- verification log
    w('\n## Verification log\n')
    w('Adversarial verification of this report after fix round 1 (8 findings: 1 serious, 7 minor). Each finding and its outcome:\n')
    mo2 = F2['D9.4']['multi_orig']['total']; mf2 = F2['D9.4']['multi_fix2']['total']
    vl = [
        ('1 (serious) D9.4: the GuardStore loses state after a torn write and a second restart; the harness never reloads after the restarted process writes.',
         f"**Accepted, fixed, rerun (D-D9-12).** Reproduced (double-crash scenario). Multi-kill harness added and counted: the registered store fails "
         f"({mo2['state_diff']:,} of {mo2['restarts']:,} restarts differ, {mo2['order_wrong']} wrong buy verdicts) → **D9.4 failed** for the registered guard, "
         f"its registered pass withdrawn (a 'failed' line added to its register row). Corrected store GuardStoreFix2 passes both harnesses "
         f"({mf2['state_diff']} / {mf2['order_wrong']} of {mf2['restarts']:,}; 0 / 0 of 6,000) as counted variant D9.4-fix2, pending sign-off. Failing seed kept "
         'as a regression test (d94_regression_cycles.json, test_d9_regress.py, 5 tests pass). GuardStore is not to be used as the shadow default or '
         'the acceptance-test model.'),
        ('2 (minor) D9.1 fix round 1 turned a fail into a pass after the outcome was seen; needs sign-off.',
         '**Accepted.** The registered failure stays in the register; the verdict reads "passed after fix round 1, pending the owner\'s or architect\'s '
         'sign-off", and D9.1 is not to be cited as passed before written confirmation. No rerun.'),
        ('3 (minor) D9.1 (b): the "Bitstamp minute gaps" half is empty: st_px hard-coded to zeros.',
         '**Accepted (D-D9-13).** RESULTS now says candle staleness is 0 by construction on this store. Descriptive sensitivity run (900 s and 3 h '
         'trade-free runs): 3 core buy decisions denied (2015-01-07..09, the Bitstamp halt), CAGR cost 0.000 pt in both, because V7ns\'s own volume cap '
         'already blocked trading on those days. Decides nothing.'),
        ('4 (minor) D9.1 (a): F2 and F1a detected only through stale input; F2\'s clean twin flagged identically; F1a never exercised the refusal path.',
         '**Accepted, disclosure.** Added to D9.1 (a) and to the verdict line; F2\'s harm (the wrong sell) is not prevented, stated wherever D9.1 is '
         'cited. The pre-run reading (D-D9-2) is unchanged. No rerun.'),
        ('5 (minor) D9.2: "blocked reducing sells" is 0 by construction.',
         '**Accepted (D-D9-14).** Column relabelled "0 by construction"; measured count beside it from the registered logs: 0 of 4 REDUCING exit sells '
         'errored or unfilled (the logs are complete). The verdict rests on the measured minutes above target + 1 lot after escalation (0). No rerun.'),
        ('6 (minor) D9.5: the SafetyGate fails open when a decision key is missing or malformed.',
         '**Accepted (D-D9-16).** Confirmed on the reference gate (risk without block_entries or empty: buys sent with no alert; the other five '
         'computations make the gate raise, for sells too). Decision-key faults added to the V0.11 acceptance test; a hardened reference gate passes '
         'them and keeps the registered D9.5 numbers. D9.5 verdict unchanged (PREREG\'s five fault kinds; an amendment would be needed). The clean '
         'replay\'s 0 false denials is disclosed as close to structural.'),
        ('7 (minor) D9.3: convergence and error count in-flight orders; resting orders are never repriced; replay 0 false alarms by construction.',
         '**Accepted (D-D9-15).** State machine rerun (counted, descriptive) with the venue-only error beside it; registered counts reproduced exactly. '
         'Venue-only error reaches about 38-40 lots and exceeds 1 lot at about 6% of settled cycle ends; a V0.11 reprice or time-out rule and a '
         'venue-only check are added to the acceptance-test notes. D9.3 verdict as registered.'),
        ('8 (minor) D-D9-10: the lib defect (replay_book stamps t = 61; cex_quotes stale_min = 0) reaches other batches.',
         '**Accepted, passed on.** D9 used its own corrected replay_book_d9 and reads no stale_min, so no D9 number is affected. For the coordinator: tell '
         'batch L, and audit every batch that reads lib.cex_quotes\' stale_min or calls lib.replay_book (D3 reported it as D-D3-9; D10.5 and D11 are likely '
         'affected). lib.py not edited (batch L only).'),
    ]
    w('| finding | outcome |')
    w('|---|---|')
    for a_, b_ in vl: w(f'| {a_} | {b_} |')
    w('')
    open(os.path.join(OUTD, 'RESULTS_D9.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('written', os.path.join(OUTD, 'RESULTS_D9.md'))


if __name__ == '__main__':
    main()
