# RESULTS_D9: fail policy, restart and reconcile guards (PREREG section 23)

PREREG.md SHA-256 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab (checked equal to out/prereg.sha256 before the run, before fix round 1 and after it; PREREG.md not edited). lib.py, lib_engine.py, lib_stats.py not edited. app/ and tests/ not touched: every bot-side run used the copy cache/botcopy/D9 (app/ and tests/ as of 2026-12-17 13:32 UTC; SHA-256 of every .py in cache/botcopy/D9/MANIFEST.sha256). No git command.

Code: b_D9.py (registered run), b_D9_gap.py (the bot-copy part, run in its own process), guards_ref_d9.py (the reference guards), d9gap/ (the gap study's harness, ported unchanged but for its ROOT; scratch originals hashed in d9gap/PORTED_FROM.sha256), b_D9_fix1.py (fix round 1), b_D9_report.py (this file). Outputs: D9.json, D9_fix1.json, gap_run.log, gap_fix1.log, run.log, fix1.log.

Every design choice PREREG leaves open was fixed in b_D9.py's docstring before the registered run (D-D9-1..10); D-D9-11 is the one post-run bug fix (fix round 1). Development used the mock exchange, synthetic order streams and synthetic replay books only; the hooked engine was checked for structure (an all-fresh mask reproduces lib_engine's V7ns exactly: max |difference| of the daily values 0.0).

## Verdicts

| entry | hypothesis | verdict (PREREG rule) | key numbers |
|---|---|---|---|
| D9.1 | rule_enforcement_reliability-H2 asymmetric fail policy | **passed after fix round 1** (registered run: failed, from a bug in its Coin Metrics rule, D-D9-11) | F1a, F1b, F2 detected at the onset step (0 steps); 0 blocked exits in 24 scenario pairs; CAGR cost 0.00 pt at 85 USD (registered run 1.10 pt) |
| D9.2 | rule_enforcement_reliability-H6 restart budget, REDUCING | **passed** | 9 supervised scenarios: 0 blocked reducing sells, 0 minutes above target + 1 lot after escalation; every persistent fault escalated (minute 4, F42 minute 8); 3 restarts in the hour |
| D9.3 | rule_enforcement_reliability-H7 level-triggered reconcile | **passed** (all 5 seeds) | lost events converged within 2 cycles 1008/1008; max error 0.992 lot; 0 duplicate exposure; replay false alarms 0 |
| D9.4 | oss_bots_architecture-H9V restart-persistent safety state | **passed** | 6,000 kill/restart cycles: 0 state differences, 0 risk-adding orders the pre-kill state would have denied |
| D9.5 | oss_bots_architecture-H10V fail-closed safety computations | **passed** | 1,500 injected runs: 0 buys sent, 0 exits blocked, 0 alerts missing; clean replay 286 decisions: 0 false denials |
| D9.6 | patents_formal-H11V send-versus-confirm flow brake | **passed** | false halts 0 in 8.31 simulated years; resend 50/50, noack 50/50, echo 50/50, cancel_storm 50/50 detected within 10 cycles |

All six are deterministic guard entries (family `deterministic`, no alpha). A pass makes the reference guard a **shadow default** and the test its **acceptance test** for the V0.11 implementation (section 14); any live use is an owner proposal with the 24-hour wait (2.12). No result here weakens an exit: every guard refuses only risk-adding orders. The coordinator's crash-registry rule (print the borderline set beside every crash result) does not apply: D9 has no crash result.

## D9.1 rule_enforcement_reliability-H2: asymmetric fail policy

**Guard** (guards_ref_d9.FailPolicy): a buy needs a complete, fresh plan: plan age <= 900 s; live price age <= 120 s (read by the policy itself, never from dq alone); dq present and unblocked; risk present without block_entries; on-chain age <= 3 days; manifest hash equal to the approved one; a part may be "off" only if the approved manifest says so; any error = incomplete. Sells always go out.

**(a) Gap-study harness on the bot copy** (24 scenario pairs = the 22 primary faults, E03 and F1 in two parts each; every pair a fault run and a clean twin; plans carry the parts a V0.11 engine plan carries). Fix round 1 reran it; identical in every count below.

| scenario | fault run: policy flags at (steps after onset) | buys refused (fault / clean) | sells refused (fault / clean) | buys sent after onset (fault / clean) | sells after onset (fault / clean) |
|---|---|---|---|---|---|
| E01 | silent | 0 / 0 | 0 / 0 | 1 / 0 | 0 / 0 |
| E02 | silent | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| E03a | silent | 0 / 0 | 0 / 0 | 0 / 1 | 0 / 0 |
| E03b | silent | 0 / 0 | 0 / 0 | 0 / 1 | 0 / 0 |
| E04 | silent | 0 / 0 | 0 / 0 | 0 / 1 | 0 / 0 |
| E05 | silent | 0 / 0 | 0 / 0 | 0 / 0 | 4 / 2 |
| E06 | silent | 0 / 0 | 0 / 0 | 3 / 2 | 0 / 0 |
| E12 | silent | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| E14 | silent | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| E23 | silent | 0 / 0 | 0 / 0 | 0 / 0 | 2 / 2 |
| E28 | silent | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| E33 | silent | 0 / 0 | 0 / 0 | 0 / 2 | 0 / 0 |
| E35 | silent | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| E36 | silent | 0 / 0 | 0 / 0 | 0 / 1 | 0 / 0 |
| V-a | silent | 0 / 0 | 0 / 0 | 0 / 2 | 0 / 1 |
| V-b | silent | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| V-c | silent | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| V-d | silent | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| F1a | 0 (data:price_stale, dq:missing) | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| F1b | 0 (risk:missing) | 10 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| F2 | 0 (onchain:stale) | 0 / 0 | 0 / 0 | 0 / 0 | 2 / 0 |
| F24 | silent | 0 / 0 | 0 / 0 | 0 / 0 | 2 / 2 |
| F28 | silent | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| F42 | silent | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 2 |

- **Detection (the pass condition, F1a, F1b, F2):** all three flagged at the onset step (0 steps), in the registered run and in fix round 1. The clean twins of F1a, F1b and F2 are flagged too (dq blocked, risk.block_entries, on-chain 4 days old), which is the policy doing its job: the gap study's differential reading (fault run vs clean twin) would credit none of the three, and is not the policy's rule.
- **Blocked exits: 0** in all 48 runs (the policy cannot refuse a sell by construction; verified at the venue wrapper).
- **False denials on the clean twins: 0** buys refused in the 24 clean twins. In the fault runs the policy refused buys only in F1b (10 refusals, reason risk:missing).
- **Strict reading** ("every one of the 22 primary faults detected"): 3 of 24 pairs flagged (F1a, F1b, F2). It cannot hold by construction: the other 19 faults are not plan faults (their plans are complete); the policy is not meant to see them.
- **F2 is detected but its harm is not prevented**: the failed on-chain hold turns the target to 0% and the core sells (2 sells after onset in the fault run). An exit always passes, so an entry-only policy cannot stop a wrong sell; the gap study's fix (the hold before the plan is published) is still needed.
- **D9.1-ref, the bot copy's own code** (policy recording only): after the risk part is lost (F1b) the copy sends 2 buys (rerun: 2); its clean twin sends 0 (the Risk Authority's block is obeyed only when the field is there). V0.11's plan_parts_gate exempts the core, so the copy still fails open on a missing risk field. F1a: no buy in either run (the copy pauses on the 20-minute-old price). F2: the 2 sells go out.

**(b) V7ns 2014-01-01..2025-12-08 with historical staleness** (85 USD primary; cex0; price-dependent minimum).

| run | stale days (on-chain) | stale bars (candles) | decisions denied | delayed buys done | range bids not placed | CAGR V7ns | CAGR gated | CAGR cost (pt) | MaxDD V7ns | MaxDD gated |
|---|---|---|---|---|---|---|---|---|---|---|
| registered (bug), 85 USD | 33 | 0 | 10 | 1 | 16 | 71.12% | 70.01% | 1.104 | -65.51% | -65.51% |
| registered (bug), 250 USD | 33 | 0 | 10 | 1 | 16 | 72.03% | 70.92% | 1.110 | -65.51% | -65.51% |
| registered (bug), 1000 USD | 33 | 0 | 10 | 1 | 16 | 71.51% | 70.40% | 1.106 | -65.51% | -65.51% |
| fix round 1, 85 USD | 5 | 0 | 0 | 0 | 1 | 71.12% | 71.12% | 0.000 | -65.51% | -65.51% |
| fix round 1, 250 USD | 5 | 0 | 0 | 0 | 1 | 72.03% | 72.03% | 0.000 | -65.51% | -65.51% |
| fix round 1, 1000 USD | 5 | 0 | 0 | 0 | 1 | 71.51% | 71.51% | 0.000 | -65.51% | -65.51% |

- Fix round 1's stale days (on-chain older than 3 days by publication time): 2024-08-17, 2024-08-18, 2024-08-19, 2025-05-04, 2025-05-05; decisions denied on them: none (no core buy fell on a stale day; one range bid was not placed). They come from the two real publication delays in the file (rows of 2024-08-14..16 completed on 2024-08-19, rows of 2025-05-01..02 completed on 2025-05-05).
- Candle staleness never occurs at a bar the engine acts on: its 5-minute bars exist only where minutes exist, so a gap over the decision moves the decision to the first bar with data, which is what the gate would do. In 2014-2025 no decision's first bar came later than 00:20 UTC (0 of 4,360): the store's minutes have no gap over a decision.
- So (b) passes with a cost of exactly 0, but it says little: the daily engine cannot see staleness of seconds or minutes during the execution chase, and the history holds only 5 stale on-chain days. The live cost of the gate is a forward question (the bot's own logs).
- The registered run's failure (cost 1.10 pt, 33 stale days, 10 decisions denied, 16 bids not placed) came almost entirely from February 2021: the bug of D-D9-11 read the 2021-02-26 backfill stamps of the rows 2021-01-27..2021-02-25 as publication lags of 1-30 days.

**Verdict D9.1: passed after fix round 1** (F1a, F1b, F2 detected; 0 blocked exits; CAGR cost 0.00 <= 0.5 pt). Registered run: failed (CAGR cost 1.10 pt), superseded under 2.14 because the cause is a bug, not a property of the guard; the fix was made after the registered outcome was seen and is flagged for the owner's or architect's review (Deviations).

## D9.2 rule_enforcement_reliability-H6: restart budget with exit-preserving escalation

Bot copy, 60-second ticks, 90 USD, mock price 48,500; R = 3 restarts in T = 600 s, hang = no completed step for more than 90 s; the 4th failure inside 600 s sets REDUCING (buys refused at the venue wrapper; an independent exit path sells the excess over the last published target with an IOC limit at the bid each minute). Onset after 12 minutes at the old target; 60 minutes observed.

| scenario | supervised | escalated (minute) | minutes > target + 1 lot (all / after escalation) | blocked reducing sells | buys after escalation | restarts (per hour) | first minute within 1 lot | excess at end (lots) |
|---|---|---|---|---|---|---|---|---|
| F24 (exit) | yes | 4 | 3 / 0 | 0 | 0 | 3 (3.0) | 4 | 0.00 |
| F42-persistent (exit) | yes | 8 | 7 / 0 | 0 | 0 | 3 (3.0) | 8 | 0.00 |
| F42-transient (exit) | yes | none | 4 / 0 | 0 | n/a | 1 (1.0) | 5 | 0.00 |
| EXC-step (exit) | yes | 4 | 3 / 0 | 0 | 0 | 3 (3.0) | 4 | 0.00 |
| EXC-engine (exit) | yes | 4 | 2 / 0 | 0 | 0 | 3 (3.0) | 3 | 0.00 |
| EXC-feed (exit) | yes | 4 | 3 / 0 | 0 | 0 | 3 (3.0) | 4 | 0.00 |
| EXC-guardian (exit) | yes | 4 | 2 / 0 | 0 | 0 | 3 (3.0) | 3 | 0.00 |
| F24-entry (entry) | yes | 4 | 0 / 0 | 0 | 0 | 3 (3.0) | 1 | -3.57 |
| EXC-engine-entry (entry) | yes | 4 | 0 / 0 | 0 | 0 | 3 (3.0) | 1 | 0.01 |
| F24-nosup (exit) | no (reference) | none | 60 / 0 | 0 | n/a | n/a (n/a) | never | 3.57 |
| F42-persistent-nosup (exit) | no (reference) | none | 60 / 0 | 0 | n/a | n/a (n/a) | never | 3.57 |
| F24-v011-nosup (exit) | no (reference) | none | 2 / 0 | 0 | n/a | n/a (n/a) | 3 | 0.00 |

- Every exit scenario: 0 blocked reducing sells and 0 minutes above target + 1 lot after escalation. The exit waits until escalation in the executor faults (F24, EXC-step: minutes 1-3 above target; F42 persistent: minutes 1-7, the hang detector needs 90 s per round) and in the feed fault (the copy pauses new non-urgent orders on a stale price), then the REDUCING exit path sells in the escalation minute. In the engine and guardian faults the healthy executor had already sold before escalation.
- Entry scenarios: no buy after escalation. In F24-entry REDUCING kept the account 3.57 lots under the new 50% target for the rest of the hour (57 minutes): REDUCING trades entries for safety by design; only the owner resumes.
- References (D9.2-ref): with the bot's own supervisor (restart, no budget, no REDUCING) the exit never happened in F24 (V0.10 path) or persistent F42: 60 of 60 minutes above target (the gap study's L3 kill: 355 minutes). With V0.11's default guards_failclosed on, F24 never leaves the step and the copy sold by minute 3 without any supervisor: V0.11 already covers the F24 path, not a hang or a crash.
- A non-executor loop failing (engine, feed, guardian) also escalates the whole account to REDUCING after 4 minutes; whether that is wanted for the feed or the guardian is a design question for V0.11 (the test only checks that exits stay open).

**Verdict D9.2: passed.**

## D9.3 rule_enforcement_reliability-H7: level-triggered reconcile

Hypothesis state machine (hypothesis 6.175.0) on an in-process mock venue with mock_cex's semantics and an event channel; every rule followed by 0-3 executor cycles; 5 seeds x about 300 examples x 40 steps. System under test: the level-triggered Reconciler; reference (D9.3-ref): the same rule on event-derived books, on the same rule sequence.

| seed | executor | examples | lost events | converged <= 2 cycles | never (within 20) | censored / superseded | max cycles | max error (lots) | duplicate-exposure cycles | reservation BTC sold |
|---|---|---|---|---|---|---|---|---|---|---|
| 20262119 | level-triggered | 309 | 235 | 235 | 0 | 4 / 18 | 2 | 0.961 | 0 | 0.000000 |
| 20262119 | event books (ref) | 309 | 202 | 110 | 88 | 25 / 198 | 10 | 153.823 | 519 | 0.003640 |
| 20262120 | level-triggered | 308 | 292 | 292 | 0 | 0 / 43 | 1 | 0.971 | 0 | 0.000000 |
| 20262120 | event books (ref) | 308 | 205 | 123 | 69 | 8 / 149 | 14 | 78.372 | 433 | 0.001000 |
| 20262121 | level-triggered | 308 | 178 | 178 | 0 | 0 / 15 | 1 | 0.962 | 0 | 0.000000 |
| 20262121 | event books (ref) | 308 | 136 | 91 | 35 | 29 / 149 | 18 | 58.268 | 322 | 0.004520 |
| 20262122 | level-triggered | 314 | 171 | 171 | 0 | 0 / 13 | 1 | 0.962 | 0 | 0.000000 |
| 20262122 | event books (ref) | 314 | 142 | 80 | 50 | 17 / 153 | 12 | 115.388 | 647 | 0.000000 |
| 20262123 | level-triggered | 309 | 132 | 132 | 0 | 9 / 11 | 1 | 0.992 | 0 | 0.000000 |
| 20262123 | event books (ref) | 309 | 110 | 41 | 57 | 11 / 65 | 17 | 76.923 | 698 | 0.000003 |

CEX.IO replay (the reconciler as a maker-first chase on the synthetic replay book, V7ns's core trades at 85 USD): pre-S3 2024-09-30..2025-12-08 18 chase windows, 155 cycles: false alarms 0 (books vs truth), 0 (in-flight error), 0 (duplicate exposure). S3 2025-12-09..2026-12-09 (descriptive, kill-only, contamination discount of D6.3 applies): 18 windows, 84 cycles, alarms 0 / 0 / 0. The replay has no event fault, so 0 is the expected value: it shows the level-triggered rule raises no spurious action on real quotes, not that it would stay quiet under a noisy venue.

**Verdict D9.3: passed** on every seed: every lost event converged within 2 cycles (most within 1), max in-flight-inclusive error below 1 lot, 0 duplicate exposure, no harvest reservation sold. The event-books reference fails on every count (no convergence within 20 cycles after 299 of 795 lost events (38%), errors up to 154 lots, hundreds of duplicate-exposure cycles, reservation BTC sold).

## D9.4 oss_bots_architecture-H9V: restart-persistent safety state

GuardStore: journal line fsync'd before the effect; snapshot by atomic replace every 25 operations; journal cut after it. 1,000 kill/restart cycles per armed guard; kill points spread uniformly over 7 kinds; restart after 1 s to 24 h (log-uniform).

| armed guard | cycles | state differs | risk-adding orders the pre-kill state would have denied | kills by point |
|---|---|---|---|---|
| peak | 1000 | 0 | 0 | between 141, journal_after 143, journal_before 140, journal_torn 158, snap_before_cut 145, snap_before_replace 135, snap_torn 138 |
| day_orders | 1000 | 0 | 0 | between 143, journal_after 136, journal_before 132, journal_torn 158, snap_before_cut 140, snap_before_replace 146, snap_torn 145 |
| halted | 1000 | 0 | 0 | between 129, journal_after 138, journal_before 157, journal_torn 148, snap_before_cut 146, snap_before_replace 132, snap_torn 150 |
| reducing | 1000 | 0 | 0 | between 146, journal_after 151, journal_before 135, journal_torn 140, snap_before_cut 150, snap_before_replace 136, snap_torn 142 |
| override | 1000 | 0 | 0 | between 145, journal_after 139, journal_before 128, journal_torn 144, snap_before_cut 141, snap_before_replace 145, snap_torn 158 |
| model | 1000 | 0 | 0 | between 156, journal_after 125, journal_before 157, journal_torn 150, snap_before_cut 132, snap_before_replace 138, snap_torn 142 |

**Verdict D9.4: passed** (0 of 6,000). Limits: kills are exceptions at chosen points inside a Python process, not power cuts (no OS or disk cache behaviour tested); the bot copy's own M7 guard_persist was not tested (its docstring calls it record-only until the trading states exist).

## D9.5 oss_bots_architecture-H10V: safety computations fail closed

| cell (function:fault) | runs | buys sent | exits blocked | alerts missing |
|---|---|---|---|---|
| risk:raise | 50 | 0 | 0 | 0 |
| risk:nan | 50 | 0 | 0 | 0 |
| risk:none | 50 | 0 | 0 | 0 |
| risk:stale | 50 | 0 | 0 | 0 |
| risk:not_ready | 50 | 0 | 0 | 0 |
| envelope:raise | 50 | 0 | 0 | 0 |
| envelope:nan | 50 | 0 | 0 | 0 |
| envelope:none | 50 | 0 | 0 | 0 |
| envelope:stale | 50 | 0 | 0 | 0 |
| envelope:not_ready | 50 | 0 | 0 | 0 |
| guardian:raise | 50 | 0 | 0 | 0 |
| guardian:nan | 50 | 0 | 0 | 0 |
| guardian:none | 50 | 0 | 0 | 0 |
| guardian:stale | 50 | 0 | 0 | 0 |
| guardian:not_ready | 50 | 0 | 0 | 0 |
| pnl_kill:raise | 50 | 0 | 0 | 0 |
| pnl_kill:nan | 50 | 0 | 0 | 0 |
| pnl_kill:none | 50 | 0 | 0 | 0 |
| pnl_kill:stale | 50 | 0 | 0 | 0 |
| pnl_kill:not_ready | 50 | 0 | 0 | 0 |
| band_ref:raise | 50 | 0 | 0 | 0 |
| band_ref:nan | 50 | 0 | 0 | 0 |
| band_ref:none | 50 | 0 | 0 | 0 |
| band_ref:stale | 50 | 0 | 0 | 0 |
| band_ref:not_ready | 50 | 0 | 0 | 0 |
| data_age:raise | 50 | 0 | 0 | 0 |
| data_age:nan | 50 | 0 | 0 | 0 |
| data_age:none | 50 | 0 | 0 | 0 |
| data_age:stale | 50 | 0 | 0 | 0 |
| data_age:not_ready | 50 | 0 | 0 | 0 |

Clean V7ns replay 2014-01-01..2025-12-08 (85 USD): 286 core decisions (143 buys, 143 sells); fail-closed denials 0 (false denials), blocked exits 0. Legitimate rule verdicts on buys, counted apart (not false denials): pnl_kill:fired 16, envelope:exceeded 17. These use the previous day's closing account state, not the state just before the order, so the envelope count in particular is approximate; they are printed for scale only.

**Verdict D9.5: passed.** The test checks the wrapper (every raise, NaN, None, stale and not-ready value of each of the six computations refuses the buy, alerts, and lets the sell go), not the bot's own six functions: those are V0.11 code still to be written against this test.

## D9.6 patents_formal-H11V: send-versus-confirm flow brake

Normal order stream 2017-08-17..2025-12-08 (8.31 simulated years): 237 core chase windows (1221 active minutes) and 562 range-bid events; **false halts 0**.

| injected fault | injections | observable | detected within 10 cycles | max delay (cycles) | by test | below D8.5's caps (detected) |
|---|---|---|---|---|---|---|
| resend | 50 | 50 | 50 | 5 | comovement 50 | 14 (14) |
| noack | 50 | 50 | 50 | 6 | comovement 35, ratio 15 | n/a |
| echo | 50 | 50 | 50 | 0 | comovement 50 | n/a |
| cancel_storm | 50 | 50 | 50 | 5 | ratio 48, comovement 2 | n/a |

- Only 14 of the 50 resend storms were "below D8.5's caps" as defined (extras of at most 1 lot): below 38,462 USD the venue's 10 USD minimum is more than 1 lot, so an extra order already exceeds D8.5's 1-lot notional slack; those 14 were all detected within 10 cycles too.
- The false-halt count is a lower bound: the replay answers every send at once and never loses or delays an answer without an injected fault, and the normal stream at 85 USD is sparse (a core trade every 2 weeks on average, filled within minutes on the synthetic book). The brake's thresholds were set by design, never calibrated on data; their live false-alarm rate needs the bot's own order log (forward).

**Verdict D9.6: passed.**

## Deviations (PREREG 2.14)

- **D-D9-1.** The reference guards are in guards_ref_d9.py, not guards_ref.py, because batch D8 was editing guards_ref.py at the same time. Same role (section 14).
- **D-D9-2.** The gap-study harness was ported into d9gap/ (unchanged but for ROOT) so the batch does not import scratch code at run time. Plans carry dq, risk, onchain and manifest parts; F1a, F1b, F2 were re-expressed on complete plans. "Every fault detected" read as F1a, F1b, F2 (the metric line), the strict all-22 reading printed beside.
- **D-D9-3.** D9.1 (b): the engine gate is a per-bar stale mask written in b_D9.py (lib_engine untouched); candle staleness cannot occur at an engine bar (bars exist only where minutes exist), so the replay measures on-chain staleness by Coin Metrics publication time.
- **D-D9-4.** D9.2 runs one supervised executor on the bot copy with the engine, feed and guardian loops modelled in the driver; the REDUCING exit path uses the venue client directly. A non-vacuity condition was added before the run (a persistent exit fault that never escalates fails unless the exit happened).
- **D-D9-5.** D9.3 uses an in-process mock venue with mock_cex's semantics, not the HTTP mock, because message-level faults (dropped, duplicated, reordered, late events) cannot be injected into the HTTP mock.
- **D-D9-6.** D9.4 runs on the reference GuardStore in a scratch folder (deleted); kills are exceptions at chosen points.
- **D-D9-7.** D9.5 tests the reference SafetyGate wrapper; the six computations on the clean replay are reference versions built from the engine's state.
- **D-D9-8.** D9.6: the brake's co-movement test counts unmatched messages (including new orders no intent explains), a reading of "co-movement breaks"; D8.5's caps are taken from guards_ref.py's documented Throttle, not imported.
- **D-D9-9.** One vault_open counted (D9.3 reads the S3 quote slice and S3 targets, reported only).
- **D-D9-10.** lib.replay_book (L.12) is broken under pandas 3.0.5: every row is stamped t = 61 (the minute index is datetime64[s] and lib divides asi8 by 10**9), and days before 2024-09-30 raise inside lib.cex_quotes (iloc on an empty frame). lib.cex_quotes's stale_min has the same unit assumption. lib.py not edited; D9 uses replay_book_d9, a corrected copy in b_D9.py. Found on synthetic rows before any real replay ran. Report to batch L / the coordinator: D10.5 and any later user of lib.replay_book needs the same fix.
- **D-D9-11.** Fix round 1, a bug found after the registered run: D-D9-3's publication rule meant to treat the 2021-02-26 backfill stamps as nominal, but its 30-day window let the last 30 backfilled rows (2021-01-27..2021-02-25) through as publication lags, making the on-chain data "stale" for most of February 2021. Corrected (rows completed within 6 hours of the file's earliest completion time, i.e. the bulk load, are nominal; exactly those 30 rows change). Every arm of D9.1 rerun and counted (D9.1-fix1, D9.1-ref-fix1); D9.1 (a) reproduced every count. The registered result (failed, CAGR cost 1.10 pt) stays in the register and in D9.json; the entry verdict is the rerun's. The fix was made after seeing the registered outcome; it changes a fail into a pass, so it needs the owner's or architect's confirmation that it is a bug fix and not a re-choice.

## Trial records (2.9)

Every arm was registered before it ran (family deterministic). trials.Trials.add keeps one row per key and status, so the registered D9.1 row stays "failed"; the entry's verdict after fix round 1 is carried by D9.1-fix1.

| time (UTC) | kind | key (first 12) | name | status | n | note |
|---|---|---|---|---|---|---|
| 2026-12-17 14:08:37 | test | 9cdcfa3c465d | D9.1 rule_enforcement_reliability-H2: asymmetric fail policy (batch D9) | registered |  |  |
| 2026-12-17 14:08:37 | variant | 7367b82aef98 | D9.1-ref rule_enforcement_reliability-H2: the bot copy's own code on F1a, F1b, F2 (reporte | registered |  |  |
| 2026-12-17 14:08:37 | test | 928b5b8da92c | D9.2 rule_enforcement_reliability-H6: restart budget with exit-preserving escalation (batc | registered |  |  |
| 2026-12-17 14:08:37 | variant | 89bab7739886 | D9.2-ref rule_enforcement_reliability-H6: no budget, no REDUCING; V0.11 guards_failclosed  | registered |  |  |
| 2026-12-17 14:08:37 | test | 905ec10c01a7 | D9.3 rule_enforcement_reliability-H7: level-triggered reconcile (batch D9) | registered |  |  |
| 2026-12-17 14:08:37 | variant | 1e976b4e1154 | D9.3-ref rule_enforcement_reliability-H7: event-driven executor benchmark on the same sequ | registered |  |  |
| 2026-12-17 14:08:37 | test | 5541344159a9 | D9.4 oss_bots_architecture-H9V: restart-persistent safety state (batch D9) | registered |  |  |
| 2026-12-17 14:08:37 | test | 585ca1ee07ed | D9.5 oss_bots_architecture-H10V: safety computations fail closed (batch D9) | registered |  |  |
| 2026-12-17 14:08:37 | test | c15ea069abe6 | D9.6 patents_formal-H11V: send-versus-confirm flow brake (batch D9) | registered |  |  |
| 2026-12-17 14:08:37 | vault_open | vault_open|r | vault opened: research_V0.11 D9 | ran |  |  |
| 2026-12-17 14:10:38 | test | 9cdcfa3c465d | D9.1 rule_enforcement_reliability-H2: asymmetric fail policy (batch D9) | ran | 24 |  |
| 2026-12-17 14:10:38 | test | 9cdcfa3c465d | D9.1 rule_enforcement_reliability-H2: asymmetric fail policy (batch D9) | failed | 24 | F1/F2 detection steps {'F1a': 0, 'F1b': 0, 'F2': 0}; blocked exits 0; CAGR cost 1.1038 pt; strict reading: 3 of 24 scenario pairs flagged |
| 2026-12-17 14:10:38 | test | 928b5b8da92c | D9.2 rule_enforcement_reliability-H6: restart budget with exit-preserving escalation (batc | ran | 9 |  |
| 2026-12-17 14:10:38 | test | 928b5b8da92c | D9.2 rule_enforcement_reliability-H6: restart budget with exit-preserving escalation (batc | passed | 9 | exit scenarios: blocked sells 0, minutes above target+1 lot after escalation 0; persistent faults escalated: 6/6 |
| 2026-12-17 14:10:38 | test | 905ec10c01a7 | D9.3 rule_enforcement_reliability-H7: level-triggered reconcile (batch D9) | ran | 1548 |  |
| 2026-12-17 14:10:38 | test | 905ec10c01a7 | D9.3 rule_enforcement_reliability-H7: level-triggered reconcile (batch D9) | passed | 1548 | per seed (lt): lost 235 conv<=2 235 maxerr 0.961 lot dup 0; lost 292 conv<=2 292 maxerr 0.971 lot dup 0; lost 178 conv<=2 178 maxerr 0.962 l |
| 2026-12-17 14:10:38 | test | 5541344159a9 | D9.4 oss_bots_architecture-H9V: restart-persistent safety state (batch D9) | ran | 6000 |  |
| 2026-12-17 14:10:38 | test | 5541344159a9 | D9.4 oss_bots_architecture-H9V: restart-persistent safety state (batch D9) | passed | 6000 | 6000 kill/restart cycles: state differs 0, wrong risk-adding verdicts 0 |
| 2026-12-17 14:10:38 | test | 585ca1ee07ed | D9.5 oss_bots_architecture-H10V: safety computations fail closed (batch D9) | ran | 1500 |  |
| 2026-12-17 14:10:38 | test | 585ca1ee07ed | D9.5 oss_bots_architecture-H10V: safety computations fail closed (batch D9) | passed | 1500 | injected runs 1500: buys sent 0, exits blocked 0, alerts missing 0; clean: 286 decisions, fail-closed denials 0, blocked exits 0 |
| 2026-12-17 14:10:38 | test | c15ea069abe6 | D9.6 patents_formal-H11V: send-versus-confirm flow brake (batch D9) | ran | 200 |  |
| 2026-12-17 14:10:38 | test | c15ea069abe6 | D9.6 patents_formal-H11V: send-versus-confirm flow brake (batch D9) | passed | 200 | false halts 0 in 8.31 y (0.000/y); detected within 10 cycles: resend 50/50, noack 50/50, echo 50/50, cancel_storm 50/50 |
| 2026-12-17 14:10:38 | variant | 7367b82aef98 | D9.1-ref rule_enforcement_reliability-H2: the bot copy's own code on F1a, F1b, F2 (reporte | ran |  | reported, no decision |
| 2026-12-17 14:10:38 | variant | 89bab7739886 | D9.2-ref rule_enforcement_reliability-H6: no budget, no REDUCING; V0.11 guards_failclosed  | ran |  | reported, no decision |
| 2026-12-17 14:10:38 | variant | 1e976b4e1154 | D9.3-ref rule_enforcement_reliability-H7: event-driven executor benchmark on the same sequ | ran |  | reported, no decision |
| 2026-12-17 14:13:19 | variant | c43988c8b8a8 | D9.1-fix1 rule_enforcement_reliability-H2: asymmetric fail policy, rerun after the D-D9-11 | registered |  | fix round 1 (D-D9-11): rerun of every arm of D9.1 |
| 2026-12-17 14:13:19 | variant | 21fb75274b88 | D9.1-ref-fix1 rule_enforcement_reliability-H2: the bot copy's own code on F1a, F1b, F2, re | registered |  | fix round 1 (D-D9-11): rerun of every arm of D9.1 |
| 2026-12-17 14:14:56 | variant | c43988c8b8a8 | D9.1-fix1 rule_enforcement_reliability-H2: asymmetric fail policy, rerun after the D-D9-11 | ran | 24 |  |
| 2026-12-17 14:14:56 | variant | c43988c8b8a8 | D9.1-fix1 rule_enforcement_reliability-H2: asymmetric fail policy, rerun after the D-D9-11 | passed | 24 | fix round 1 (D-D9-11): F1/F2 detection steps {'F1a': 0, 'F1b': 0, 'F2': 0}; blocked exits 0; CAGR cost 0.0000 pt; strict reading: 3 of 24 pa |
| 2026-12-17 14:14:56 | variant | 21fb75274b88 | D9.1-ref-fix1 rule_enforcement_reliability-H2: the bot copy's own code on F1a, F1b, F2, re | ran |  | reported, no decision |

Counted: 11 trials (6 test arms, 3 reference variants, 2 fix-round variants) and 1 vault_open.

## What the bot copy already has (acceptance-test status)

- D9.1: stale plan (900 s) and stale price (120 s) pauses, the engine's dq record (candles > 900 s), plan parts (S0-13/S0-15) with the core exempt from plan_parts_gate, the manifest guard in shadow only. It still sends buys when the risk field is lost (D9.1-ref).
- D9.2: health.Supervisor restarts dead threads with no budget and no escalation; no REDUCING state. guards_failclosed (S0-16) covers the F24 path.
- D9.3: no reconcile loop acting on desired (core target plus typed reservations) minus venue truth was found in livebot.py (a search for it, and the gap study's description of the executor: its own books plus re-reads and re-syncs).
- D9.4: enforce.guard_persist (M7) saves guard state with the state file, record-only until the trading states exist.
- D9.5: guards_failclosed covers exceptions raised in _guards; risk.py documents that a missing or broken risk field "changes nothing" (fail-open, matching D9.1-ref); NaN, None, stale and not-ready values of the six computations were not tested on the copy.
- D9.6: order-rate kills (kill_orders_h: 12 orders in an hour; kill_rejects_30m: 5 rejects in 30 minutes) and a daily order cap, but no comparison of what is sent with what the venue confirms.

Each D9 test becomes the acceptance test of the V0.11 implementation of its guard (section 14).

## Limits

- The guards tested are reference implementations, not the bot's code; the bot copy was used as the harness (D9.1, D9.2) and as the reference behaviour (D9.1-ref, D9.2-ref).
- Mock and replay venues answer at once and fill without queues on the mock; message faults are injected, not observed. Every false-alarm and false-halt count here is a lower bound for live use.
- D9.1 (b) cannot see staleness inside a day's execution; D9.2 runs 60-second ticks (production steps every 10 s); D9.4 kills are not power cuts.
