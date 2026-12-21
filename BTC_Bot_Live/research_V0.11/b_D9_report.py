"""research_V0.11 batch D9: writes out/D9/RESULTS_D9.md from out/D9/D9.json (the registered run), out/D9/D9_fix1.json (fix round 1)
and the D9 rows of out/trials.jsonl. Reads no data and runs nothing."""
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
    rows = [json.loads(l) for l in open(os.path.join(HERE, 'out', 'trials.jsonl'), encoding='utf-8')]
    d9 = [r for r in rows if '(batch D9' in r.get('name', '') or r.get('key') == 'vault_open|research_V0.11|D9']
    V = R['verdicts']; FV = F['verdict']; g = R['gap']; fg = F['gap']
    L = []; w = L.append
    w('# RESULTS_D9: fail policy, restart and reconcile guards (PREREG section 23)\n')
    w(f"PREREG.md SHA-256 {R['meta']['prereg_sha256']} (checked equal to out/prereg.sha256 before the run, before fix round 1 and after it; "
      "PREREG.md not edited). lib.py, lib_engine.py, lib_stats.py not edited. app/ and tests/ not touched: every bot-side run used the copy "
      "cache/botcopy/D9 (app/ and tests/ as of 2026-12-17 13:32 UTC; SHA-256 of every .py in cache/botcopy/D9/MANIFEST.sha256). No git command.\n")
    w('Code: b_D9.py (registered run), b_D9_gap.py (the bot-copy part, run in its own process), guards_ref_d9.py (the reference guards), '
      'd9gap/ (the gap study\'s harness, ported unchanged but for its ROOT; scratch originals hashed in d9gap/PORTED_FROM.sha256), '
      'b_D9_fix1.py (fix round 1), b_D9_report.py (this file). Outputs: D9.json, D9_fix1.json, gap_run.log, gap_fix1.log, run.log, fix1.log.\n')
    w('Every design choice PREREG leaves open was fixed in b_D9.py\'s docstring before the registered run (D-D9-1..10); D-D9-11 is the one '
      'post-run bug fix (fix round 1). Development used the mock exchange, synthetic order streams and synthetic replay books only; the hooked '
      'engine was checked for structure (an all-fresh mask reproduces lib_engine\'s V7ns exactly: max |difference| of the daily values '
      f"{f(R['D9.1b_neutral_check'], 1)}).\n")

    w('## Verdicts\n')
    w('| entry | hypothesis | verdict (PREREG rule) | key numbers |')
    w('|---|---|---|---|')
    b = F['D9.1b']['runs']['85']; b0 = R['D9.1b']['runs']['85']
    w(f"| D9.1 | rule_enforcement_reliability-H2 asymmetric fail policy | **passed after fix round 1** (registered run: failed, from a bug in its "
      f"Coin Metrics rule, D-D9-11) | F1a, F1b, F2 detected at the onset step (0 steps); 0 blocked exits in 24 scenario pairs; CAGR cost "
      f"{f(b['cagr_cost_pts'], 2)} pt at 85 USD (registered run {f(b0['cagr_cost_pts'], 2)} pt) |")
    sc = [x for x in g['D9.2'] if x['supervised']]
    w(f"| D9.2 | rule_enforcement_reliability-H6 restart budget, REDUCING | **passed** | {len(sc)} supervised scenarios: 0 blocked reducing sells, "
      f"0 minutes above target + 1 lot after escalation; every persistent fault escalated (minute 4, F42 minute 8); 3 restarts in the hour |")
    M = R['D9.3_machine']
    w(f"| D9.3 | rule_enforcement_reliability-H7 level-triggered reconcile | **passed** (all 5 seeds) | lost events converged within 2 cycles "
      f"{sum(d['lt']['lost_converged_le2'] for d in M.values())}/{sum(d['lt']['lost_events'] for d in M.values())}; max error "
      f"{f(max(d['lt']['max_err_lots'] for d in M.values()), 3)} lot; 0 duplicate exposure; replay false alarms 0 |")
    t4 = R['D9.4']['total']
    w(f"| D9.4 | oss_bots_architecture-H9V restart-persistent safety state | **passed** | {f(t4['cycles'])} kill/restart cycles: {t4['state_diff']} state "
      f"differences, {t4['order_wrong']} risk-adding orders the pre-kill state would have denied |")
    i5 = R['D9.5']['injected']; c5 = R['D9.5']['clean']
    w(f"| D9.5 | oss_bots_architecture-H10V fail-closed safety computations | **passed** | {f(i5['runs'])} injected runs: {i5['buys_sent']} buys sent, "
      f"{i5['exits_blocked']} exits blocked, {i5['alerts_missing']} alerts missing; clean replay {c5['decisions']} decisions: {c5['fc_denials']} false denials |")
    f6 = R['D9.6']['false']; i6 = R['D9.6']['injected']
    w(f"| D9.6 | patents_formal-H11V send-versus-confirm flow brake | **passed** | false halts {f6['halts']} in {f(f6['years'])} simulated years; "
      + ', '.join(f"{k} {v['detected_le10']}/{v['observable']}" for k, v in i6.items()) + " detected within 10 cycles |\n")
    w('All six are deterministic guard entries (family `deterministic`, no alpha). A pass makes the reference guard a **shadow default** and the test '
      'its **acceptance test** for the V0.11 implementation (section 14); any live use is an owner proposal with the 24-hour wait (2.12). No result '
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
    w('- **Detection (the pass condition, F1a, F1b, F2):** all three flagged at the onset step (0 steps), in the registered run and in fix round 1. '
      'The clean twins of F1a, F1b and F2 are flagged too (dq blocked, risk.block_entries, on-chain 4 days old), which is the policy doing its '
      'job: the gap study\'s differential reading (fault run vs clean twin) would credit none of the three, and is not the policy\'s rule.')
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
    w(f"- Candle staleness never occurs at a bar the engine acts on: its 5-minute bars exist only where minutes exist, so a gap over the decision "
      f"moves the decision to the first bar with data, which is what the gate would do. In 2014-2025 no decision's first bar came later than 00:20 UTC "
      f"({m1['decisions_first_bar_after_0020']} of {f(m1['decisions_in_window'])}): the store's minutes have no gap over a decision.")
    w('- So (b) passes with a cost of exactly 0, but it says little: the daily engine cannot see staleness of seconds or minutes during the '
      'execution chase, and the history holds only 5 stale on-chain days. The live cost of the gate is a forward question (the bot\'s own logs).')
    w(f"- The registered run's failure (cost {f(b0['cagr_cost_pts'], 2)} pt, 33 stale days, 10 decisions denied, 16 bids not placed) came almost "
      'entirely from February 2021: the bug of D-D9-11 read the 2021-02-26 backfill stamps of the rows 2021-01-27..2021-02-25 as publication lags of '
      '1-30 days.\n')
    w(f"**Verdict D9.1: passed after fix round 1** (F1a, F1b, F2 detected; 0 blocked exits; CAGR cost {f(b['cagr_cost_pts'], 2)} <= 0.5 pt). Registered "
      f"run: failed (CAGR cost {f(b0['cagr_cost_pts'], 2)} pt), superseded under 2.14 because the cause is a bug, not a property of the guard; the fix was "
      'made after the registered outcome was seen and is flagged for the owner\'s or architect\'s review (Deviations).\n')

    # ---------------------------------------------------------------- D9.2
    w('## D9.2 rule_enforcement_reliability-H6: restart budget with exit-preserving escalation\n')
    w('Bot copy, 60-second ticks, 90 USD, mock price 48,500; R = 3 restarts in T = 600 s, hang = no completed step for more than 90 s; the 4th '
      'failure inside 600 s sets REDUCING (buys refused at the venue wrapper; an independent exit path sells the excess over the last published '
      'target with an IOC limit at the bid each minute). Onset after 12 minutes at the old target; 60 minutes observed.\n')
    w('| scenario | supervised | escalated (minute) | minutes > target + 1 lot (all / after escalation) | blocked reducing sells | buys after escalation | restarts (per hour) | first minute within 1 lot | excess at end (lots) |')
    w('|---|---|---|---|---|---|---|---|---|')
    for x in g['D9.2']:
        w(f"| {x['name']} ({x['direction']}) | {'yes' if x['supervised'] else 'no (reference)'} | {x['escalated_at_min'] if x['escalated_at_min'] is not None else 'none'} | "
          f"{x['minutes_above_target_1lot']} / {x['minutes_above_after_escalation']} | {x['blocked_reducing_sells']} | {x['buys_after_escalation'] if x['buys_after_escalation'] is not None else 'n/a'} | "
          f"{x['restarts'] if x['restarts'] is not None else 'n/a'} ({f(x['restarts_per_hour'], 1) if x['restarts_per_hour'] is not None else 'n/a'}) | "
          f"{x['first_min_within_1lot'] if x['first_min_within_1lot'] is not None else 'never'} | {f(x['excess_lots_end'], 2)} |")
    w('')
    w('- Every exit scenario: 0 blocked reducing sells and 0 minutes above target + 1 lot after escalation. The exit waits until escalation in the '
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
    w('**Verdict D9.3: passed** on every seed: every lost event converged within 2 cycles (most within 1), max in-flight-inclusive error below '
      '1 lot, 0 duplicate exposure, no harvest reservation sold. The event-books reference fails on every count (no convergence within 20 cycles after '
      '299 of 795 lost events (38%), errors up to 154 lots, hundreds of duplicate-exposure cycles, reservation BTC sold).\n')

    # ---------------------------------------------------------------- D9.4
    w('## D9.4 oss_bots_architecture-H9V: restart-persistent safety state\n')
    w('GuardStore: journal line fsync\'d before the effect; snapshot by atomic replace every 25 operations; journal cut after it. 1,000 kill/restart '
      'cycles per armed guard; kill points spread uniformly over 7 kinds; restart after 1 s to 24 h (log-uniform).\n')
    w('| armed guard | cycles | state differs | risk-adding orders the pre-kill state would have denied | kills by point |')
    w('|---|---|---|---|---|')
    for gname, v in R['D9.4']['per_guard'].items():
        w(f"| {gname} | {v['cycles']} | {v['state_diff']} | {v['order_wrong']} | " + ', '.join(f"{k} {n}" for k, n in sorted(v['kill_points'].items())) + ' |')
    w('')
    w('**Verdict D9.4: passed** (0 of 6,000). Limits: kills are exceptions at chosen points inside a Python process, not power cuts (no OS or disk '
      'cache behaviour tested); the bot copy\'s own M7 guard_persist was not tested (its docstring calls it record-only until the trading states exist).\n')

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
    w('**Verdict D9.5: passed.** The test checks the wrapper (every raise, NaN, None, stale and not-ready value of each of the six computations '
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
    ]
    for k, t in devs: w(f'- **{k}.** {t}')
    w('')

    # ---------------------------------------------------------------- trial records
    w('## Trial records (2.9)\n')
    w('Every arm was registered before it ran (family deterministic). trials.Trials.add keeps one row per key and status, so the registered D9.1 row '
      'stays "failed"; the entry\'s verdict after fix round 1 is carried by D9.1-fix1.\n')
    w('| time (UTC) | kind | key (first 12) | name | status | n | note |')
    w('|---|---|---|---|---|---|---|')
    for r in d9:
        w(f"| {r['t']} | {r['kind']} | {r['key'][:12]} | {r['name'][:90]} | {r['status']} | {r.get('n', '')} | {(r.get('note') or '')[:140]} |")
    w('')
    w(f"Counted: {sum(1 for r in d9 if r['status'] == 'registered')} trials (6 test arms, 3 reference variants, 2 fix-round variants) and 1 vault_open.\n")

    # ---------------------------------------------------------------- what V0.11 has
    w('## What the bot copy already has (acceptance-test status)\n')
    w('- D9.1: stale plan (900 s) and stale price (120 s) pauses, the engine\'s dq record (candles > 900 s), plan parts (S0-13/S0-15) with the core '
      'exempt from plan_parts_gate, the manifest guard in shadow only. It still sends buys when the risk field is lost (D9.1-ref).')
    w('- D9.2: health.Supervisor restarts dead threads with no budget and no escalation; no REDUCING state. guards_failclosed (S0-16) covers the '
      'F24 path.')
    w('- D9.3: no reconcile loop acting on desired (core target plus typed reservations) minus venue truth was found in livebot.py (a search for it, and the gap study\'s description of the executor: its own books plus re-reads and re-syncs).')
    w('- D9.4: enforce.guard_persist (M7) saves guard state with the state file, record-only until the trading states exist.')
    w('- D9.5: guards_failclosed covers exceptions raised in _guards; risk.py documents that a missing or broken risk field "changes nothing" (fail-open, matching D9.1-ref); NaN, None, stale and not-ready values of the six computations were not tested on the copy.')
    w('- D9.6: order-rate kills (kill_orders_h: 12 orders in an hour; kill_rejects_30m: 5 rejects in 30 minutes) and a daily order cap, but no comparison of what is sent with what the venue confirms.')
    w('\nEach D9 test becomes the acceptance test of the V0.11 implementation of its guard (section 14).\n')

    w('## Limits\n')
    w('- The guards tested are reference implementations, not the bot\'s code; the bot copy was used as the harness (D9.1, D9.2) and as the reference behaviour (D9.1-ref, D9.2-ref).')
    w('- Mock and replay venues answer at once and fill without queues on the mock; message faults are injected, not observed. Every false-alarm and false-halt count here is a lower bound for live use.')
    w('- D9.1 (b) cannot see staleness inside a day\'s execution; D9.2 runs 60-second ticks (production steps every 10 s); D9.4 kills are not power cuts.')
    open(os.path.join(OUTD, 'RESULTS_D9.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('written', os.path.join(OUTD, 'RESULTS_D9.md'))


if __name__ == '__main__':
    main()
