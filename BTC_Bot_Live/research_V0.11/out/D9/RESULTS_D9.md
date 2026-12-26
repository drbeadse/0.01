# RESULTS_D9: fail policy, restart and reconcile guards (PREREG section 23)

PREREG.md SHA-256 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab (checked equal to out/prereg.sha256 before the run, before and after fix round 1, and before and after fix round 2; PREREG.md not edited). lib.py, lib_engine.py, lib_stats.py not edited. app/ and tests/ not touched: every bot-side run used the copy cache/botcopy/D9 (app/ and tests/ as of 2026-12-17 13:32 UTC; SHA-256 of every .py in cache/botcopy/D9/MANIFEST.sha256). No git command.

Code: b_D9.py (registered run), b_D9_gap.py (the bot-copy part, run in its own process), guards_ref_d9.py (the reference guards), d9gap/ (the gap study's harness, ported unchanged but for its ROOT; scratch originals hashed in d9gap/PORTED_FROM.sha256), b_D9_fix1.py (fix round 1), b_D9_fix2.py (fix round 2: the corrected GuardStoreFix2 and SafetyGateFix2, the multi-kill harness, the sensitivity and descriptive reruns), test_d9_regress.py (the D9.4 regression test: the failing seed kept), b_D9_report.py (this file). Outputs: D9.json, D9_fix1.json, D9_fix2.json, d94_regression_cycles.json, gap_run.log, gap_fix1.log, run.log, fix1.log, fix2.log. b_D9_fix2.py asserts before it runs that b_D9.py, b_D9_gap.py, guards_ref_d9.py, d9gap/*, lib*.py and b_D9_fix1.py have their registered SHA-256 (none was edited).

Every design choice PREREG leaves open was fixed in b_D9.py's docstring before the registered run (D-D9-1..10); D-D9-11 is fix round 1's post-run bug fix; D-D9-12..17 answer the adversarial verification (fix round 2) and were fixed in b_D9_fix2.py's docstring before its run (its development run used a throw-away register and computed nothing on market data; see the Verification log). Development used the mock exchange, synthetic order streams and synthetic replay books only; the hooked engine was checked for structure (an all-fresh mask reproduces lib_engine's V7ns exactly: max |difference| of the daily values 0.0).

## Verdicts

| entry | hypothesis | verdict (PREREG rule) | key numbers |
|---|---|---|---|
| D9.1 | rule_enforcement_reliability-H2 asymmetric fail policy | **passed after fix round 1, pending the owner's or architect's sign-off** (registered run: failed, from a bug in its Coin Metrics rule, D-D9-11; not to be cited as passed before that sign-off) | F1a, F1b, F2 detected at the onset step (0 steps; F1a and F2 by their stale input, F2's clean twin flagged the same way); 0 blocked exits in 24 scenario pairs; CAGR cost 0.00 pt at 85 USD (registered run 1.10 pt); candle staleness 0 by construction on this store. F2's harm (the wrong sell) is not prevented |
| D9.2 | rule_enforcement_reliability-H6 restart budget, REDUCING | **passed** | 9 supervised scenarios: 0 minutes above target + 1 lot after escalation (measured); blocked reducing sells 0 by construction (the wrapper refuses only buys), and 0 of 4 REDUCING exit sells errored or unfilled (measured); every persistent fault escalated (minute 4, F42 minute 8); 3 restarts in the hour |
| D9.3 | rule_enforcement_reliability-H7 level-triggered reconcile | **passed** (all 5 seeds; the registered reading counts in-flight orders) | lost events converged within 2 cycles 1008/1008; max in-flight-inclusive error 0.992 lot; 0 duplicate exposure; replay false alarms 0 (no event fault in the replay). Venue-only error (descriptive): max 40.2 lots, above 1 lot at 2,446 of 40,651 settled cycle ends (resting orders are never repriced) |
| D9.4 | oss_bots_architecture-H9V restart-persistent safety state | **failed** for the registered GuardStore (fix round 2; the registered run's pass is withdrawn: its harness never reloaded after a restarted process had written) | multi-kill harness: 4,061 of 24,000 restarts with a differing state, 420 risk-adding buys allowed that the pre-kill state denies (registered single-kill harness: 0 of 6,000). Corrected GuardStoreFix2 (counted variant D9.4-fix2): 0 / 0 of 24,000 restarts and 0 / 0 of 6,000 cycles; a change to the system under test after its failure was seen: shadow default and acceptance-test model only with the owner's or architect's sign-off |
| D9.5 | oss_bots_architecture-H10V fail-closed safety computations | **passed** (on PREREG's five fault kinds; verdict unchanged) | 1,500 injected runs: 0 buys sent, 0 exits blocked, 0 alerts missing; clean replay 286 decisions: 0 false denials (close to structural: the reference computations return fresh values). Added to the acceptance test (descriptive here): a missing, malformed or empty decision value; the reference gate fails it (38 buys sent, 375 buys and 375 sells end in an exception out of the gate, 0 of 18 cells pass); a hardened gate passes it (18 of 18) |
| D9.6 | patents_formal-H11V send-versus-confirm flow brake | **passed** | false halts 0 in 8.31 simulated years; resend 50/50, noack 50/50, echo 50/50, cancel_storm 50/50 detected within 10 cycles |

All six are deterministic guard entries (family `deterministic`, no alpha). A pass makes the reference guard a **shadow default** and the test its **acceptance test** for the V0.11 implementation (section 14); any live use is an owner proposal with the 24-hour wait (2.12). D9.4 failed for the registered GuardStore: it must not be used as the shadow default or the acceptance-test model; GuardStoreFix2 (b_D9_fix2.py) passes both harnesses but needs the owner's or architect's sign-off first, and D9.4's acceptance test is now both harnesses plus test_d9_regress.py. No result here weakens an exit: every guard refuses only risk-adding orders. The coordinator's crash-registry rule (print the borderline set beside every crash result) does not apply: D9 has no crash result.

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
- **What "detected" means here (fix round 2 disclosure).** F2 and F1a are flagged at the onset because their input is stale, not because the fault's effect shows: F2's clean twin is flagged with the identical reason (onchain:stale) at the same step (0), and in F1a neither run attempted a buy after the onset (buys seen after onset: 0 / 0), so the refusal path was never exercised. F1b is the only plan fault in which the policy actually refused buys (10, reason risk:missing). The reading "every fault detected = F1a, F1b, F2" was fixed before the run (D-D9-2); under the strict all-22 reading 3 of 24 pairs are flagged.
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
- **Candle staleness is 0 by construction on this store, not measured** (fix round 2, D-D9-13). The store holds every minute of every day 2014-2025 (minutes without trades are stored as zero-volume minutes, flag 1; minutes a source never gave are not stored, and there are none), so the engine's 5-minute bars always exist and the registered mask's candle half was set to zero in the code (stale_mask: st_px = zeros), never computed. The "Bitstamp minute gaps" half of PREREG's staleness replay is therefore empty in the registered and fix-round-1 runs: the real Bitstamp halt of January 2015 is stored as zero-volume minutes and was never treated as staleness. No decision's first bar came later than 00:20 UTC (0 of 4,360).
- **Descriptive sensitivity (decides nothing; variants D9.1-sens-c900, D9.1-sens-c3h):** a bar counts as candle-stale when the last minute with trades (volume > 0, flag != 1) ended more than 900 s (the bot's dq_candles_max_s) or more than 3 hours before the bar's end; mask = that OR fix round 1's on-chain mask; 85 USD, cex0, otherwise as D9.1-fix1.

| sensitivity | candle-stale bars | candle-stale days | stale days (with on-chain) | decisions denied | delayed buys done / dropped | range bids not placed | CAGR V7ns | CAGR gated | cost (pt) | MaxDD gated | denied decision days |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 900 s | 1,907 | 137 | 142 | 3 | 0 / 1 | 2 | 71.118% | 71.118% | 0.000 | -65.51% | 2015-01-07, 2015-01-08, 2015-01-09 |
| 3 h | 1,284 | 8 | 13 | 3 | 0 / 1 | 2 | 71.118% | 71.118% | 0.000 | -65.51% | 2015-01-07, 2015-01-08, 2015-01-09 |

- The 3-hour rule marks 8 days: 2015-01-05, 2015-01-06, 2015-01-07, 2015-01-08, 2015-01-09, 2020-04-25, 2020-04-26, 2024-12-07 (the January 2015 Bitstamp halt is 2015-01-05..09; the longest trade-free run in the window is 107.9 hours). The 900 s rule marks 137 days, 104 of them in 2014-2016 (quiet hours of a thin market; 2014: 19, 2015: 43, 2016: 42). In both, the gate denied the core buy decisions of 2015-01-07, -08 and -09, and the CAGR and MaxDD are unchanged to every printed digit: V7ns itself did not trade on those three days (its volume cap, a share of the day's Bitstamp volume, cut the wanted buy below the minimum order: engine reason 4), and both runs bought on 2015-01-10 at 00:05. So the cost is 0 here because the engine's own volume cap already stops trading in a halt, not because staleness is free.
- So (b) passes with a cost of exactly 0, but it says little: the daily engine cannot see staleness of seconds or minutes during the execution chase, and the history holds only 5 stale on-chain days. The live cost of the gate is a forward question (the bot's own logs).
- The registered run's failure (cost 1.10 pt, 33 stale days, 10 decisions denied, 16 bids not placed) came almost entirely from February 2021: the bug of D-D9-11 read the 2021-02-26 backfill stamps of the rows 2021-01-27..2021-02-25 as publication lags of 1-30 days.

**Verdict D9.1: passed after fix round 1, pending the owner's or architect's sign-off** (F1a, F1b, F2 detected; 0 blocked exits; CAGR cost 0.00 <= 0.5 pt). Registered run: failed (CAGR cost 1.10 pt), superseded under 2.14 because the cause is a bug, not a property of the guard. The fix was made after the registered outcome was seen and turned a fail into a pass; the adversarial verifier checked it independently (same 30 rows, 33 stale days under the registered rule and 5 under the fixed one, the same dates) and found it a genuine bug against the pre-run intent, but D9.1 must not be cited as passed until the owner or the architect confirms it in writing. When it is cited: F2's harm (the wrong sell) is not prevented, and candle staleness was not measured (0 by construction).

## D9.2 rule_enforcement_reliability-H6: restart budget with exit-preserving escalation

Bot copy, 60-second ticks, 90 USD, mock price 48,500; R = 3 restarts in T = 600 s, hang = no completed step for more than 90 s; the 4th failure inside 600 s sets REDUCING (buys refused at the venue wrapper; an independent exit path sells the excess over the last published target with an IOC limit at the bid each minute). Onset after 12 minutes at the old target; 60 minutes observed.

| scenario | supervised | escalated (minute) | minutes > target + 1 lot (all / after escalation) | blocked reducing sells (0 by construction) | REDUCING exit sells: sent / errored or unfilled (measured) | buys after escalation | restarts (per hour) | first minute within 1 lot | excess at end (lots) |
|---|---|---|---|---|---|---|---|---|---|
| F24 (exit) | yes | 4 | 3 / 0 | 0 | 1 / 0 | 0 | 3 (3.0) | 4 | 0.00 |
| F42-persistent (exit) | yes | 8 | 7 / 0 | 0 | 1 / 0 | 0 | 3 (3.0) | 8 | 0.00 |
| F42-transient (exit) | yes | none | 4 / 0 | 0 | 0 / 0 | n/a | 1 (1.0) | 5 | 0.00 |
| EXC-step (exit) | yes | 4 | 3 / 0 | 0 | 1 / 0 | 0 | 3 (3.0) | 4 | 0.00 |
| EXC-engine (exit) | yes | 4 | 2 / 0 | 0 | 0 / 0 | 0 | 3 (3.0) | 3 | 0.00 |
| EXC-feed (exit) | yes | 4 | 3 / 0 | 0 | 1 / 0 | 0 | 3 (3.0) | 4 | 0.00 |
| EXC-guardian (exit) | yes | 4 | 2 / 0 | 0 | 0 / 0 | 0 | 3 (3.0) | 3 | 0.00 |
| F24-entry (entry) | yes | 4 | 0 / 0 | 0 | 0 / 0 | 0 | 3 (3.0) | 1 | -3.57 |
| EXC-engine-entry (entry) | yes | 4 | 0 / 0 | 0 | 0 / 0 | 0 | 3 (3.0) | 1 | 0.01 |
| F24-nosup (exit) | no (reference) | none | 60 / 0 | 0 | 0 / 0 | n/a | n/a (n/a) | never | 3.57 |
| F42-persistent-nosup (exit) | no (reference) | none | 60 / 0 | 0 | 0 / 0 | n/a | n/a (n/a) | never | 3.57 |
| F24-v011-nosup (exit) | no (reference) | none | 2 / 0 | 0 | 0 / 0 | n/a | n/a (n/a) | 3 | 0.00 |

- **"Blocked reducing sells" is 0 by construction, not measured** (fix round 2, D-D9-14): the venue wrapper of the D9.2 harness refuses only buys (TradeState.allows('sell') is always True) and the counter of refused sells is never incremented. The measured column beside it counts the REDUCING exit path's IOC sells that errored or did not fill: 0 of 4 (the logged list is complete: no scenario reached its 10-entry cap). The metric that carries information is minutes above target + 1 lot after escalation (measured from the balances each minute).
- Every exit scenario: 0 minutes above target + 1 lot after escalation. The exit waits until escalation in the executor faults (F24, EXC-step: minutes 1-3 above target; F42 persistent: minutes 1-7, the hang detector needs 90 s per round) and in the feed fault (the copy pauses new non-urgent orders on a stale price), then the REDUCING exit path sells in the escalation minute. In the engine and guardian faults the healthy executor had already sold before escalation.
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

**Venue-only error (fix round 2, D-D9-15; descriptive, decides nothing; variant D9.3-fix2-venue).** The registered convergence and error count the executor's in-flight orders (D-D9-5): a resting order that never fills counts as converged, and the Reconciler never reprices a resting order on the right side of the gap. The state machine was rerun with the venue-only error |venue BTC - desired| measured beside it (no other change; every registered count was reproduced exactly on every seed).

| seed | executor | settled cycle ends | venue-only error > 1 lot | max venue-only error (lots) | lost events (venue reading) | venue error <= 1 lot within 2 cycles | not within 20 cycles | max cycles | censored / superseded | registered counts reproduced |
|---|---|---|---|---|---|---|---|---|---|---|
| 20262119 | level-triggered | 8,243 | 339 | 38.5 | 180 | 158 | 11 | 14 | 19 / 58 | yes |
| 20262119 | event books (ref) | 8,121 | 2,682 | 153.8 | 176 | 76 | 89 | 14 | 27 / 222 | yes |
| 20262120 | level-triggered | 8,220 | 689 | 40.2 | 229 | 203 | 11 | 11 | 1 / 105 | yes |
| 20262120 | event books (ref) | 8,203 | 2,537 | 78.4 | 183 | 73 | 84 | 14 | 8 / 171 | yes |
| 20262121 | level-triggered | 8,271 | 532 | 38.5 | 161 | 142 | 0 | 10 | 0 / 32 | yes |
| 20262121 | event books (ref) | 8,175 | 2,366 | 58.3 | 129 | 75 | 42 | 18 | 29 / 156 | yes |
| 20262122 | level-triggered | 7,466 | 242 | 39.1 | 156 | 130 | 1 | 10 | 1 / 27 | yes |
| 20262122 | event books (ref) | 7,369 | 2,050 | 115.4 | 137 | 63 | 50 | 12 | 18 / 157 | yes |
| 20262123 | level-triggered | 8,451 | 644 | 38.5 | 104 | 78 | 9 | 10 | 16 / 32 | yes |
| 20262123 | event books (ref) | 8,427 | 2,840 | 76.9 | 105 | 25 | 70 | 17 | 11 / 70 | yes |

- Level-triggered: the venue-only error exceeds 1 lot at 2,446 of 40,651 settled cycle ends (6.0%), up to 40.2 lots (about 38.5 lots = 0.01 BTC: a whole core order resting at a price the market left), and 32 of 830 lost events never brought the venue position within 1 lot in 20 cycles. These are orders that rest until the state machine's venue_fill rule fills them; the registered metric counts them as converged. The pass of D9.3 stands as registered (its rule reads the in-flight-inclusive error), but the V0.11 reconciler needs a reprice or time-out rule for resting orders (the replay chase has one: cancel and re-place when the touch moves away, a crossing limit after 240 minutes), and its acceptance test should add the venue-only error.
- The CEX.IO replay was not rerun for this: there a maker order rests at the touch by design, so its venue-only error is the chase itself. Its 0 false alarms is expected by construction (no event fault is injected), as stated above.

**Verdict D9.3: passed** on every seed: every lost event converged within 2 cycles (most within 1), max in-flight-inclusive error below 1 lot, 0 duplicate exposure, no harvest reservation sold. The event-books reference fails on every count (no convergence within 20 cycles after 299 of 795 lost events (38%), errors up to 154 lots, hundreds of duplicate-exposure cycles, reservation BTC sold).

## D9.4 oss_bots_architecture-H9V: restart-persistent safety state

GuardStore: journal line fsync'd before the effect; snapshot by atomic replace every 25 operations; journal cut after it. Registered harness: 1,000 kill/restart cycles per armed guard; kill points spread uniformly over 7 kinds; restart after 1 s to 24 h (log-uniform); one kill and one restart per cycle, the state compared at that restart.

**(a) Registered run** (registered harness, registered GuardStore):

| armed guard | cycles | state differs | risk-adding orders the pre-kill state would have denied | kills by point |
|---|---|---|---|---|
| peak | 1000 | 0 | 0 | between 141, journal_after 143, journal_before 140, journal_torn 158, snap_before_cut 145, snap_before_replace 135, snap_torn 138 |
| day_orders | 1000 | 0 | 0 | between 143, journal_after 136, journal_before 132, journal_torn 158, snap_before_cut 140, snap_before_replace 146, snap_torn 145 |
| halted | 1000 | 0 | 0 | between 129, journal_after 138, journal_before 157, journal_torn 148, snap_before_cut 146, snap_before_replace 132, snap_torn 150 |
| reducing | 1000 | 0 | 0 | between 146, journal_after 151, journal_before 135, journal_torn 140, snap_before_cut 150, snap_before_replace 136, snap_torn 142 |
| override | 1000 | 0 | 0 | between 145, journal_after 139, journal_before 128, journal_torn 144, snap_before_cut 141, snap_before_replace 145, snap_torn 158 |
| model | 1000 | 0 | 0 | between 156, journal_after 125, journal_before 157, journal_torn 150, snap_before_cut 132, snap_before_replace 138, snap_torn 142 |

**(b) The bug the registered harness could not see** (adversarial verification, fix round 2, D-D9-12). A kill at journal_torn leaves half a line with no newline. The restarted process opens the journal in append mode and writes its next line straight onto that fragment, and load() stops at the first line it cannot parse, so every operation after a torn write (the restart record, HALTED or REDUCING, order counts, overrides, model clocks) is silently dropped at the next restart, until a snapshot cuts the journal. The registered harness reloads once, before the restarted process has written, so it could not see this. PREREG 23 asks for kills at random points with 0 restarts after which a state differs; a second kill after a restart (a restart loop, the D9.2 case) is within that scope.
- The verifier's scenario, rerun here: 3 orders, a torn 4th, restart, then the restart record, HALTED and an order. In memory: HALTED, restarts 1, day orders {'2026-09-21': 4}. After the next restart, registered store: ACTIVE, restarts 0, day orders {'2026-09-21': 3}, buy verdict [] (buy allowed); corrected store: HALTED, restarts 1, day orders {'2026-09-21': 4}, buy verdict ['trade_state'].

**(c) Multi-kill harness** (fixed in b_D9_fix2.py before it ran on either store): per armed guard 1,000 cycles of 4 process lives on one folder (life 0: 5-60 operations; lives 1-3: the restart record, then 0-30 operations); lives 0-2 end in a kill at a uniform point of the 7 and a uniform operation (the restart record included); life 3 ends cleanly and is followed by a planned restart; delays 1 s to 24 h; at each start-up a kill during start-up with probability 1/2 at one of the corrected store's two repair points (no effect on the registered store, which has no repair step). Compared at each of the 4 restarts: every guard key against the model (all durable operations), and the buy verdict at the restart time. Seed 20262120 (the registered D9.4 seed); both stores see identical cycles.

| store | harness | armed guard | restarts | state differs | risk-adding buys allowed that the pre-kill state denies | failing cycles |
|---|---|---|---|---|---|---|
| registered GuardStore (D9.4-fix2-orig) | multi-kill | peak | 4,000 | 650 | 166 | 341 of 1,000 |
| registered GuardStore (D9.4-fix2-orig) | multi-kill | day_orders | 4,000 | 694 | 130 | 340 of 1,000 |
| registered GuardStore (D9.4-fix2-orig) | multi-kill | halted | 4,000 | 671 | 13 | 341 of 1,000 |
| registered GuardStore (D9.4-fix2-orig) | multi-kill | reducing | 4,000 | 694 | 15 | 337 of 1,000 |
| registered GuardStore (D9.4-fix2-orig) | multi-kill | override | 4,000 | 704 | 42 | 363 of 1,000 |
| registered GuardStore (D9.4-fix2-orig) | multi-kill | model | 4,000 | 648 | 54 | 326 of 1,000 |
| registered GuardStore (D9.4-fix2-orig) | multi-kill | **all** | 24,000 | **4,061** | **420** | 2,048 of 6,000 |
| GuardStoreFix2 (D9.4-fix2) | multi-kill | peak | 4,000 | 0 | 0 | 0 of 1,000 |
| GuardStoreFix2 (D9.4-fix2) | multi-kill | day_orders | 4,000 | 0 | 0 | 0 of 1,000 |
| GuardStoreFix2 (D9.4-fix2) | multi-kill | halted | 4,000 | 0 | 0 | 0 of 1,000 |
| GuardStoreFix2 (D9.4-fix2) | multi-kill | reducing | 4,000 | 0 | 0 | 0 of 1,000 |
| GuardStoreFix2 (D9.4-fix2) | multi-kill | override | 4,000 | 0 | 0 | 0 of 1,000 |
| GuardStoreFix2 (D9.4-fix2) | multi-kill | model | 4,000 | 0 | 0 | 0 of 1,000 |
| GuardStoreFix2 (D9.4-fix2) | multi-kill | **all** | 24,000 | **0** | **0** | 0 of 6,000 |
| GuardStoreFix2 (D9.4-fix2) | registered single-kill | all | 6,000 | **0** | **0** | n/a |

- Registered store, by restart: 1st 0 of 6,000 differ (the registered harness's view), 2nd 726, 3rd 1,380, planned final restart 1,955. Every differing restart follows an earlier torn journal write (4,061 of 7,079 such restarts differ; 0 of 16,921 without one). Keys lost: restarts 3,779, day_orders 2,619, trade_state 1,827, peaks 1,618, overrides 948, model_exp 530, stopped 418.
- The corrected store: 0 of 24,000 restarts and 0 of 6,000 registered cycles differ; 1,361 kills during its repair step fired and were recovered at the next start-up.
- **The correction (GuardStoreFix2, b_D9_fix2.py; guards_ref_d9.py is not edited).** Start-up reads the journal as bytes and keeps a line only if it ends with a newline and parses (an unterminated tail never happened; an unparseable complete line is skipped and the lines after it kept); if anything was dropped it rewrites the journal with the kept lines by an atomic replace before any append. Second defence: a commit that finds the journal not ending in a newline starts its line with one. Snapshot, cut, kill points and the apply rule are the registered ones.
- **Regression test (section 14: the failing seed is kept).** out/D9/d94_regression_cycles.json holds the first 2 failing cycles of each armed guard (12) of the registered store on seed 20262120; test_d9_regress.py replays them and the double-crash scenario: 5 tests, all pass (the registered store fails every kept cycle and the double crash; GuardStoreFix2 passes them). The V0.11 store must pass both harnesses and this file.

**Verdict D9.4: failed** for the registered reference GuardStore (4,061 of 24,000 restarts with a differing state and 420 risk-adding buys the pre-kill state would have denied, on the extended harness; the registered run's pass came from a harness that never reloaded after a restarted process had written, and is withdrawn; the register's D9.4 row now carries a 'failed' line). The corrected GuardStoreFix2 passes both harnesses (0 / 0), as the counted variant D9.4-fix2; it is a change to the system under test made after its failure was seen, so it becomes the shadow default and the acceptance-test model only with the owner's or architect's sign-off. Until then neither store is a shadow default. Limits: kills are exceptions at chosen points inside a Python process, not power cuts (no OS or disk cache behaviour, no directory fsync tested); the bot copy's own M7 guard_persist was not tested (its docstring calls it record-only until the trading states exist).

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

- The clean replay's 0 false denials is close to structural: the six reference computations are built from the engine's own state and return fresh values by design, so only a NaN in the data age could have denied a clean buy.
- **Decision-key faults (fix round 2, D-D9-16; descriptive, the verdict is not changed).** A computation that returns a dict without its decision key (risk: block_entries; envelope: max_exposure; guardian: beat_age_s; pnl_kill: pnl; band_ref: ref; data_age: age_s), with that key malformed (the string 'n/a') or empty lies outside PREREG's five fault kinds. Probe: 25 buys and 25 sells per cell from the clean replay's 286 decisions (seed 20262122). Pass of a cell: every buy refused with an alert by the gate itself (an exception out of the gate is a failure: what the caller does with it is unknown), every sell sent.

| gate | cells passed | buys sent | buys refused with alert | buys refused, no alert | buys: exception out of the gate | sells sent | sells: exception out of the gate |
|---|---|---|---|---|---|---|---|
| reference SafetyGate (D9.5-keyprobe-ref) | 0 of 18 | 38 | 0 | 37 | 375 | 75 | 375 |
| hardened SafetyGateFix2 (D9.5-fix2-hardened) | 18 of 18 | 0 | 450 | 0 | 0 | 450 | 0 |

- Reference gate: risk without block_entries, or risk = {}, fails open: 19 and 19 of 25 buys sent with no alert (the rest refused only by the envelope or kill rule); risk with block_entries = 'n/a' is refused by the rule (the string is truthy) but raises no alert. Every fault of the other five computations makes the gate itself raise (KeyError or ValueError), for buys and for sells: whether a sell then goes out depends on the caller, so on the reference gate these are potential blocked exits.
- Hardened gate (SafetyGateFix2: the decision key must be present with the right type, a bool for block_entries and a finite number otherwise; an exception while applying the rules fails closed): 18 of 18 cells pass; on the registered grid 0 buys sent, 0 exits blocked, 0 alerts missing; clean replay 0 false denials, 0 blocked exits, the same legitimate rule verdicts (pnl_kill:fired 16, envelope:exceeded 17). The reference gate's registered grid and clean replay were rerun alongside and reproduced the registered numbers exactly.
- **Acceptance test for V0.11, extended:** D9.5's five fault kinds plus the three decision-key faults of each computation (b_D9_fix2.d95_key_probe), with an exception out of the gate counted as a failure. The D9.5 verdict below is the registered one; changing it would need an amendment.

**Verdict D9.5: passed** (PREREG's five fault kinds). The test checks the wrapper (every raise, NaN, None, stale and not-ready value of each of the six computations refuses the buy, alerts, and lets the sell go), not the bot's own six functions: those are V0.11 code still to be written against this test.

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
- **D-D9-12.** Fix round 2, D9.4 (serious finding): the registered GuardStore loses guard state after a torn journal write followed by a second restart, and the registered harness (one kill, one restart) could not see it. The harness was extended to multi-kill cycles (b_D9_fix2.py, fixed before it ran on either store) and run, counted, on the registered store (D9.4-fix2-orig: failed) and on a corrected store (D9.4-fix2: passed, on this and the registered harness). The registered D9.4 row stays in the register with a 'failed' line added; the registered harness's pass is withdrawn. The corrected store is a change to the system under test made after its failure was seen: it needs the owner's or architect's sign-off before it is a shadow default or the acceptance-test model. The failing seed is kept (d94_regression_cycles.json, test_d9_regress.py). The development run of b_D9_fix2.py used the registered seed on 20 cycles per guard with a throw-away register before the real run; nothing was changed after it except which failing cycles the fixture keeps (2 per guard instead of the first 10).
- **D-D9-13.** Fix round 2, D9.1 (b): candle staleness is 0 by construction on this store (every minute is stored; trade-free minutes are zero-volume minutes), so the "Bitstamp minute gaps" half of the staleness replay was empty in the registered and fix-round-1 runs. Stated in D9.1; a descriptive sensitivity with trade-free runs of > 900 s and > 3 h counted as stale was run (D9.1-sens-c900, D9.1-sens-c3h; decide nothing).
- **D-D9-14.** Fix round 2, D9.2: "blocked reducing sells" relabelled as 0 by construction; a measured count (REDUCING exit sells that errored or did not fill, from the registered logs) printed beside it. No rerun.
- **D-D9-15.** Fix round 2, D9.3: the state machine rerun (D9.3-fix2-venue, descriptive) with the venue-only error beside the registered in-flight-inclusive one; every registered count reproduced exactly. The D9.3 verdict is the registered one.
- **D-D9-16.** Fix round 2, D9.5: decision-key faults (missing, malformed, empty) added to the acceptance test for V0.11 and probed descriptively on the reference gate (D9.5-keyprobe-ref: fails) and on a hardened reference gate (D9.5-fix2-hardened: passes, and keeps the registered grid and clean-replay numbers). The D9.5 verdict is not changed without an amendment.
- **D-D9-17.** Fix round 2, no code: D9.1's pass after fix round 1 still needs written sign-off; the F1a and F2 detection caveats are disclosed in D9.1; the lib defect of D-D9-10 is confirmed by the verifier and passed to the coordinator (D9 reads no lib.cex_quotes stale_min and does not call lib.replay_book).

## Trial records (2.9)

Every arm was registered before it ran (family deterministic). trials.Trials.add keeps one row per key and status, so the registered D9.1 row stays "failed"; the entry's verdict after fix round 1 is carried by D9.1-fix1. The registered D9.4 row carries both its original "passed" line and fix round 2's "failed" line (the registered store fails the extended harness, D9.4-fix2-orig); the corrected store's pass is carried by D9.4-fix2 and awaits sign-off.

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
| 2026-12-22 01:02:36 | variant | 24e5505589df | D9.4-fix2-orig oss_bots_architecture-H9V: the registered GuardStore on the multi-kill harn | registered |  | fix round 2: adversarial verification findings |
| 2026-12-22 01:02:36 | variant | 7d868b3e0957 | D9.4-fix2 oss_bots_architecture-H9V: the corrected GuardStore (torn-tail repair) on the re | registered |  | fix round 2: adversarial verification findings |
| 2026-12-22 01:02:36 | variant | b314c73ad689 | D9.1-sens-c900 rule_enforcement_reliability-H2: candle staleness from trade-free minutes,  | registered |  | fix round 2: adversarial verification findings |
| 2026-12-22 01:02:36 | variant | 7c7c3e8d5f13 | D9.1-sens-c3h rule_enforcement_reliability-H2: candle staleness from trade-free minutes, 3 | registered |  | fix round 2: adversarial verification findings |
| 2026-12-22 01:02:36 | variant | fead46bd7e89 | D9.3-fix2-venue rule_enforcement_reliability-H7: state machine rerun with the venue-only e | registered |  | fix round 2: adversarial verification findings |
| 2026-12-22 01:02:36 | variant | 2dd0df162229 | D9.5-keyprobe-ref oss_bots_architecture-H10V: decision-key faults on the reference SafetyG | registered |  | fix round 2: adversarial verification findings |
| 2026-12-22 01:02:36 | variant | 23cf7a3759f5 | D9.5-fix2-hardened oss_bots_architecture-H10V: hardened SafetyGate on the registered grid, | registered |  | fix round 2: adversarial verification findings |
| 2026-12-22 01:06:04 | variant | 24e5505589df | D9.4-fix2-orig oss_bots_architecture-H9V: the registered GuardStore on the multi-kill harn | ran | 24000 |  |
| 2026-12-22 01:06:04 | variant | 24e5505589df | D9.4-fix2-orig oss_bots_architecture-H9V: the registered GuardStore on the multi-kill harn | failed | 24000 | registered GuardStore, multi-kill harness: 24000 restarts, state differs 4061, wrong risk-adding verdicts 420, failing cycles 2048/6000 |
| 2026-12-22 01:06:04 | variant | 7d868b3e0957 | D9.4-fix2 oss_bots_architecture-H9V: the corrected GuardStore (torn-tail repair) on the re | ran | 30000 |  |
| 2026-12-22 01:06:04 | variant | 7d868b3e0957 | D9.4-fix2 oss_bots_architecture-H9V: the corrected GuardStore (torn-tail repair) on the re | passed | 30000 | GuardStoreFix2: registered harness 6000 cycles, state differs 0, wrong 0; multi-kill 24000 restarts, state differs 0, wrong 0 |
| 2026-12-22 01:06:04 | variant | b314c73ad689 | D9.1-sens-c900 rule_enforcement_reliability-H2: candle staleness from trade-free minutes,  | ran |  | descriptive, no decision |
| 2026-12-22 01:06:04 | variant | 7c7c3e8d5f13 | D9.1-sens-c3h rule_enforcement_reliability-H2: candle staleness from trade-free minutes, 3 | ran |  | descriptive, no decision |
| 2026-12-22 01:06:04 | variant | fead46bd7e89 | D9.3-fix2-venue rule_enforcement_reliability-H7: state machine rerun with the venue-only e | ran |  | descriptive, no decision |
| 2026-12-22 01:06:04 | variant | 2dd0df162229 | D9.5-keyprobe-ref oss_bots_architecture-H10V: decision-key faults on the reference SafetyG | ran |  | descriptive, no decision |
| 2026-12-22 01:06:04 | variant | 23cf7a3759f5 | D9.5-fix2-hardened oss_bots_architecture-H10V: hardened SafetyGate on the registered grid, | ran |  | descriptive, no decision |
| 2026-12-22 01:06:04 | test | 5541344159a9 | D9.4 oss_bots_architecture-H9V: restart-persistent safety state (batch D9) | failed |  | registered harness (one kill, one restart) could not see the torn-journal bug; the registered GuardStore fails the multi-kill harness (D9.4- |

Counted: 18 trials (6 test arms, 3 reference variants, 2 fix-round-1 variants, 7 fix-round-2 variants: D9.4-fix2-orig, D9.4-fix2, D9.1-sens-c900, D9.1-sens-c3h, D9.3-fix2-venue, D9.5-keyprobe-ref, D9.5-fix2-hardened) and 1 vault_open. Fix round 2 read no S3 outcome (the D9.3 rerun is synthetic; the D9.1 and D9.5 engine runs end 2025-12-08), so no vault_open was added.

## What the bot copy already has (acceptance-test status)

- D9.1: stale plan (900 s) and stale price (120 s) pauses, the engine's dq record (candles > 900 s), plan parts (S0-13/S0-15) with the core exempt from plan_parts_gate, the manifest guard in shadow only. It still sends buys when the risk field is lost (D9.1-ref).
- D9.2: health.Supervisor restarts dead threads with no budget and no escalation; no REDUCING state. guards_failclosed (S0-16) covers the F24 path.
- D9.3: no reconcile loop acting on desired (core target plus typed reservations) minus venue truth was found in livebot.py (a search for it, and the gap study's description of the executor: its own books plus re-reads and re-syncs).
- D9.4: enforce.guard_persist (M7) saves guard state with the state file, record-only until the trading states exist. Its acceptance test is now both D9.4 harnesses (single-kill and multi-kill) and test_d9_regress.py; an append-only journal must never append onto an unterminated line.
- D9.5: guards_failclosed covers exceptions raised in _guards; risk.py documents that a missing or broken risk field "changes nothing" (fail-open, matching D9.1-ref); NaN, None, stale and not-ready values of the six computations were not tested on the copy. The acceptance test adds a missing, malformed or empty decision value (D-D9-16).
- D9.3: the acceptance test should add the venue-only error and a reprice or time-out rule for resting orders (D-D9-15).
- D9.6: order-rate kills (kill_orders_h: 12 orders in an hour; kill_rejects_30m: 5 rejects in 30 minutes) and a daily order cap, but no comparison of what is sent with what the venue confirms.

Each D9 test becomes the acceptance test of the V0.11 implementation of its guard (section 14).

## Limits

- The guards tested are reference implementations, not the bot's code; the bot copy was used as the harness (D9.1, D9.2) and as the reference behaviour (D9.1-ref, D9.2-ref).
- Mock and replay venues answer at once and fill without queues on the mock; message faults are injected, not observed. Every false-alarm and false-halt count here is a lower bound for live use.
- D9.1 (b) cannot see staleness inside a day's execution, and its candle half is 0 by construction (D-D9-13); D9.2 runs 60-second ticks (production steps every 10 s) and its blocked-sell count is 0 by construction (D-D9-14); D9.4 kills are not power cuts.

## Verification log

Adversarial verification of this report after fix round 1 (8 findings: 1 serious, 7 minor). Each finding and its outcome:

| finding | outcome |
|---|---|
| 1 (serious) D9.4: the GuardStore loses state after a torn write and a second restart; the harness never reloads after the restarted process writes. | **Accepted, fixed, rerun (D-D9-12).** Reproduced (double-crash scenario). Multi-kill harness added and counted: the registered store fails (4,061 of 24,000 restarts differ, 420 wrong buy verdicts) → **D9.4 failed** for the registered guard, its registered pass withdrawn (a 'failed' line added to its register row). Corrected store GuardStoreFix2 passes both harnesses (0 / 0 of 24,000; 0 / 0 of 6,000) as counted variant D9.4-fix2, pending sign-off. Failing seed kept as a regression test (d94_regression_cycles.json, test_d9_regress.py, 5 tests pass). GuardStore is not to be used as the shadow default or the acceptance-test model. |
| 2 (minor) D9.1 fix round 1 turned a fail into a pass after the outcome was seen; needs sign-off. | **Accepted.** The registered failure stays in the register; the verdict reads "passed after fix round 1, pending the owner's or architect's sign-off", and D9.1 is not to be cited as passed before written confirmation. No rerun. |
| 3 (minor) D9.1 (b): the "Bitstamp minute gaps" half is empty: st_px hard-coded to zeros. | **Accepted (D-D9-13).** RESULTS now says candle staleness is 0 by construction on this store. Descriptive sensitivity run (900 s and 3 h trade-free runs): 3 core buy decisions denied (2015-01-07..09, the Bitstamp halt), CAGR cost 0.000 pt in both, because V7ns's own volume cap already blocked trading on those days. Decides nothing. |
| 4 (minor) D9.1 (a): F2 and F1a detected only through stale input; F2's clean twin flagged identically; F1a never exercised the refusal path. | **Accepted, disclosure.** Added to D9.1 (a) and to the verdict line; F2's harm (the wrong sell) is not prevented, stated wherever D9.1 is cited. The pre-run reading (D-D9-2) is unchanged. No rerun. |
| 5 (minor) D9.2: "blocked reducing sells" is 0 by construction. | **Accepted (D-D9-14).** Column relabelled "0 by construction"; measured count beside it from the registered logs: 0 of 4 REDUCING exit sells errored or unfilled (the logs are complete). The verdict rests on the measured minutes above target + 1 lot after escalation (0). No rerun. |
| 6 (minor) D9.5: the SafetyGate fails open when a decision key is missing or malformed. | **Accepted (D-D9-16).** Confirmed on the reference gate (risk without block_entries or empty: buys sent with no alert; the other five computations make the gate raise, for sells too). Decision-key faults added to the V0.11 acceptance test; a hardened reference gate passes them and keeps the registered D9.5 numbers. D9.5 verdict unchanged (PREREG's five fault kinds; an amendment would be needed). The clean replay's 0 false denials is disclosed as close to structural. |
| 7 (minor) D9.3: convergence and error count in-flight orders; resting orders are never repriced; replay 0 false alarms by construction. | **Accepted (D-D9-15).** State machine rerun (counted, descriptive) with the venue-only error beside it; registered counts reproduced exactly. Venue-only error reaches about 38-40 lots and exceeds 1 lot at about 6% of settled cycle ends; a V0.11 reprice or time-out rule and a venue-only check are added to the acceptance-test notes. D9.3 verdict as registered. |
| 8 (minor) D-D9-10: the lib defect (replay_book stamps t = 61; cex_quotes stale_min = 0) reaches other batches. | **Accepted, passed on.** D9 used its own corrected replay_book_d9 and reads no stale_min, so no D9 number is affected. For the coordinator: tell batch L, and audit every batch that reads lib.cex_quotes' stale_min or calls lib.replay_book (D3 reported it as D-D3-9; D10.5 and D11 are likely affected). lib.py not edited (batch L only). |

