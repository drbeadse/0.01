# RESULTS_D10: data-integrity and price guards (PREREG section 24)

Batch D10 of research_V0.11. All six entries are deterministic (family `deterministic`). Code: `b_D10.py` (driver; every choice PREREG leaves open is fixed in its docstring as D-D10-1..18), `b_D10_core.py` (the V7 target rebuild and the data-quality monitor), `guards_ref_d10.py` (the reference guards), `b_D10_fix1.py` (fix round 1 diagnostics, D-D10-19/20; decides nothing) and `b_D10_report.py` (this file).

**Runs.**
- First registered run: 2026-12-17 14:56-14:57 UTC. D10.2 completed. The other five arms stopped at their first data read with a code error, before computing anything (D-D10-14).
- Counted rerun of D10.1, D10.3, D10.4, D10.5 and D10.6: from 15:10 UTC. D10.3 raised again at its first line (D-D10-15).
- Counted rerun of D10.3 alone, after that.
- Counted rerun of D10.4 after a bug fix in its error pool (D-D10-16).
- A counted rerun of D10.4 that adds the per-order detection count (D-D10-17).
- Verification round 1 (2026-12-22):
  - a counted rerun of D10.4 after a bug fix in its reference-robustness sub-test (D-D10-18); it reproduced every number of the D-D10-17 rerun on the H9V composite, Bitstamp and Binance (0 of 3,789 values differ);
  - descriptive D10.2 diagnostics and register observation counts (`b_D10_fix1.py`, D-D10-19, D-D10-20; decide nothing).
  See the Verification log at the end.
- PREREG.md SHA-256 before every run and after the last: 2b8d6648194dc2bf... / 2b8d6648194dc2bf... (unchanged). PREREG.md and lib.py were not edited.

**What is tested.** V0.11 has not shipped any of these mechanisms. The bot copy taken for this batch (`cache/botcopy/D10`, copied 2026-12-17T14:25:47Z, manifest SHA-256 dc394b46f72e33ec...) has:
- a static price pause: CEX.IO mid against Bitstamp, `price_check_pct` 2%;
- an "unexplained held USD" warning.
It has no P&L brake, no dual-band collar, no burn-rate alerting, no decision-replay hash and no data-quality gate before the daily decision. So, as PREREG section 14 requires, every guard entry runs on a reference implementation (`guards_ref_d10.py`), and this same test becomes the acceptance test of the V0.11 implementation. D10.1 and D10.6 test the V7ns engine itself (lib_engine, the frozen V7 through batch L's transformation).

**Global rule 2.12** binds every guard here: no guard blocks or delays an exposure-reducing sell. A "deny" on a sell is an alert, and the sell goes out (the D8 convention).

## Verdicts

| entry | hypothesis | verdict | key numbers |
|---|---|---|---|
| D10.1 | rule_enforcement_reliability-H3 | decision rule met: the data-quality gate must sit before the daily decision | share of injected days whose confirmed target changes (to 2025-12-08): spike_up 97.4%; spike_dn 98.1%; stale2h 89.7%; missing 98.1%; oc_x10 89.1%; oc_stale4 93.6% |
| D10.2 | rule_enforcement_reliability-H4V (+H4) | NOT met | pooled false alerts/week: H4V 3.496 vs frozen g = 2 rule 0.779 on the same runs (published 0.45); every primary fault no later: yes; with burn windows padded to full length (D-D10-19) H4V 2.834, still above; 73% of H4V's false tracking pages start in a run's first hour |
| D10.3 | patents_formal-H6 | NOT met | faults detected within 1 cycle at 85 USD: duplicate 47%, missed 47%, wrong_side 52%, size_x10 73%, fee 71%, partial 43%, stale_balance 47%; false trips/yr 0.00 |
| D10.4 | patents_formal-H9V (+H1, microstructure_orderflow-H12V) | met by arm C; composite reference (H12V) not adopted | arm A: false alarms 0.000%, detection of errors >= 1% 84.25% per point, 84.09% per order; arm B: false alarms 0.032%, detection of errors >= 1% 98.81% per point, 98.76% per order; arm C: false alarms 0.044%, detection of errors >= 1% 99.29% per point, 99.26% per order; arm C meets the bars on every reference tested on the main window; per kind it detects 97% of +-1% CEX.IO spikes and 43% of stale quotes >= 1% off (pooled pass); composite reference (H12V: median of Bitstamp and Binance-adjusted, D-D10-18): not adopted on the main window, not adopted in S3 (main: 4.57 bp, 19 flags vs Bitstamp 3.82 bp, 14) |
| D10.5 | patents_formal-H13V | met on permuted recorded journals (a property of the hash; the bot was not re-executed) | canonical false mismatches 0 of 60; raw 60 of 60; detection 192 of 192 |
| D10.6 | oss_bots_architecture-H4 | met | live warm-up = full history (0 days by the full-path check); days with |exposure diff| > 0.01 at 85 USD: W100 194, W200 285, W400 327, W800 282; smallest invariant W None |

## D10.1 rule_enforcement_reliability-H3: does one bad bar change the daily decision?

**Set-up (D-D10-2, D-D10-3).** One corruption per run on a grid of 311 days, every 14 days from 2014-01-01 + 12 days to 2025-12-04, each of six kinds on every grid day (1866 runs). The kinds:
- spike_up and spike_dn: the day's closing Bitstamp minute x 1.10 or x 0.90;
- stale2h: the last 2 hours of the day repeat the bar before them;
- missing: the day's minutes are absent;
- oc_x10: one Coin Metrics value x 10, the column rotating over the 7 that the features read;
- oc_stale4: four Coin Metrics rows repeat the row before them.

"Target" is the confirmed core target Ec, the one the engine trades to. It is compared with the clean run on every decision day from the injection to 2025-12-08.

The target is rebuilt by a fast path (`b_D10_core.core_E`): quarters whose refit date lies before the first changed row reuse the clean fit. Checks:
- the clean rebuild equals cache/I.pkl's E0 exactly (max |dE| 0.0);
- the fast path equals a full rebuild on 6 development days off the grid, one per kind (max |dE| 0).

| kind | runs | changes Ec on any day to 2025-12-08 (primary) | changes Ec on the days that read it directly | within 30 days | changes E0 (unconfirmed) | mean share of decision days changed | most days changed by one run |
|---|---|---|---|---|---|---|---|
| spike_up | 311 | 97.4% | 4.8% | 44.1% | 100.0% | 9.55% | 741 |
| spike_dn | 311 | 98.1% | 5.1% | 47.9% | 100.0% | 9.73% | 733 |
| stale2h | 311 | 89.7% | 0.6% | 4.8% | 92.0% | 5.28% | 398 |
| missing | 311 | 98.1% | 8.4% | 47.9% | 100.0% | 8.78% | 510 |
| oc_x10 | 311 | 89.1% | 0.3% | 5.1% | 91.0% | 3.87% | 329 |
| oc_stale4 | 311 | 93.6% | 3.9% | 7.4% | 95.5% | 5.17% | 318 |

The directly-reading days are D and D+1 for the minute kinds, D..D+2 for oc_x10 (the row of D is first read on D+1) and D..D+5 for oc_stale4.

**Decision rule (PREREG): met.** Kinds above 1% of injected days on the primary reading: spike_up, spike_dn, stale2h, missing, oc_x10, oc_stale4. Under the other readings:
- the directly-reading days: spike_up, spike_dn, missing, oc_stale4;
- within 30 days: spike_up, spike_dn, stale2h, missing, oc_x10, oc_stale4.

Most of the effect comes after the corrupted day itself. A bad value left in the history changes the quarterly refits of the frozen model and its long rolling windows (up to 400 days, the expanding value percentile). So one corrupted bar changes the confirmed target on a mean of 3.9% to 9.7% of all later decision days, depending on the kind, and on up to 741 days for a single run. The decisions that read the corrupted value directly change far less often (0.3% to 8.4%), because of the 5-day confirmation.

**The cross-venue data-quality monitor (D-D10-4).** These are metrics only. PREREG gives the monitor no bar; the note's bar is >= 99% detection and <= 12 false alarms a year.

Clean false alarms:

| check | span | alarm episodes | per year |
|---|---|---|---|
| (a) cross-venue spike (Bitstamp vs Binance, > max(8 sigma, 3%)) | 2017-08-17..2025-12-08 | 37 | 4.45 |
| (b) repeated bar (>= 10 identical minutes with volume) | 2014-01-01..2025-12-08 | 1 | 0.08 |
| (c) cross-venue stale (Bitstamp flat 30 min, Binance moved > 0.5%) | 2017-08-17..2025-12-08 | 10 | 1.20 |
| (d) incomplete day (< 95% of minutes) | 2014-01-01..2025-12-08 | 0 days | 0.00 |
| (e) Coin Metrics jump (x5 vs the previous 7 rows' median) | 2014-01-01..2025-12-08 | 7 rows | 0.59 |
| (e) Coin Metrics stale (>= 5 of 7 columns equal the previous row) | 2014-01-01..2025-12-08 | 0 rows | 0.00 |
| all checks (from 2017-08-17, when all run) | | | 6.32 |

Other clean-data details:
- Coin Metrics jumps by column: {'CapMVRVCur': 0, 'AdrActCnt': 0, 'HashRate': 0, 'TxTfrCnt': 2, 'FlowInExNtv': 5, 'FlowOutExNtv': 2, 'SplyCur': 0}.
- Incomplete days (first 40): none (the store has every day of the window).
- Bitstamp minutes after 2017-08-17 with no Binance minute within 5 minutes: 8,634.

Detection of the injections, before the first decision that reads them:

| kind | injections | detected | injections from 2017-08-17 (cross-venue reference exists) | detected |
|---|---|---|---|---|
| spike_up | 311 | 68.5% | 217 | 98.2% |
| spike_dn | 311 | 68.5% | 217 | 98.2% |
| stale2h | 311 | 94.5% | 217 | 99.1% |
| missing | 311 | 100.0% | 217 | 100.0% |
| oc_x10 | 311 | 99.7% | 217 | 100.0% |
| oc_stale4 | 311 | 100.0% | 217 | 100.0% |

Sensitivity of check (a), episodes a year 2017-08-17..2025-12-08 (reported, never selects): floor0.01_k6.0 16.7, floor0.01_k8.0 11.8, floor0.01_k12.0 7.0, floor0.02_k6.0 9.5, floor0.02_k8.0 6.3, floor0.02_k12.0 4.1, floor0.03_k6.0 6.1, floor0.03_k8.0 4.5, floor0.03_k12.0 3.1, floor0.05_k6.0 3.5, floor0.05_k8.0 2.6, floor0.05_k12.0 2.0.

Coin Metrics jump rows by threshold: {'x3.0': 82, 'x5.0': 7, 'x8.0': 1}.

## D10.2 rule_enforcement_reliability-H4V: SLO alerting (merged: -H4)

**Harness (D-D10-5, D-D10-8).** The gap study saved per-check logs: the raw margin of every invariant at every check. Both alerting policies are evaluated on exactly those runs:
- the CEX.IO minute replay, a 90 USD core-only account, tree a3240b0;
- the Hypothesis state machine;
- the fault catalogue.
The pickles are read with an unpickler that loads no bot class.

The policies:
- **Benchmark:** the frozen variant (tol 0.25, g 2, collar 1.003, X 1 h, N 3, o 0).
- **H4V:** pages for the tracking SLO (O4, 99.5%) and the data-freshness SLO (O1/O5, 99.9%) by the SRE multiwindow multi-burn-rate rule: burn 14.4 over 1 h and 5 min, or 6 over 6 h and 30 min. The integrity checks (I7b, O7, I10) and the daily-decision SLO alert on every event. Every other invariant keeps its frozen rule.

**Acceptance check of the port.**
- In-sample: the frozen policy gives 2 replay alerts in 62.1 weeks and 12 machine alerts in 35.2 weeks (0.144 a week). This was checked in development and matches the gap study's published numbers.
- Held-out pool: on the gap study's own held-out pool (S3 replay + held-out machine seeds), the frozen policy gives 32 false alerts in 71.5 weeks = 0.448 a week. The published figure is 0.45.

False alerts per account-week:

| pool | policy | replay false / weeks | machine false / weeks | pooled false / weeks | pooled per week | false alerts by check |
|---|---|---|---|---|---|---|
| pre-registered: replay 2025-07-01..2025-12-08 + held-out machine seeds | frozen g = 2 (benchmark) | 2 / 23.0 | 31 / 19.3 | 33 / 42.3 | 0.779 | {'O4': 11, 'I6': 14, 'I9': 2, 'I8': 5, 'I2': 1} |
| pre-registered: replay 2025-07-01..2025-12-08 + held-out machine seeds | H4V | 2 / 23.0 | 146 / 19.3 | 148 / 42.3 | 3.496 | {'SLO_track': 126, 'I6': 14, 'I9': 2, 'I8': 5, 'I2': 1} |
| fit: replay 2024-09-30..2025-06-30 + in-sample machine seeds | frozen g = 2 (benchmark) | 0 / 39.1 | 12 / 35.2 | 12 / 74.3 | 0.162 | {'I6': 6, 'I9': 3, 'O4': 3} |
| fit: replay 2024-09-30..2025-06-30 + in-sample machine seeds | H4V | 0 / 39.1 | 111 / 35.2 | 111 / 74.3 | 1.494 | {'SLO_track': 102, 'I6': 6, 'I9': 3} |
| gap study's held-out: S3 replay (kill-only, descriptive) + held-out machine seeds | frozen g = 2 (benchmark) | 1 / 52.2 | 31 / 19.3 | 32 / 71.5 | 0.448 | {'O4': 10, 'I6': 14, 'I9': 2, 'I8': 5, 'I2': 1} |
| gap study's held-out: S3 replay (kill-only, descriptive) + held-out machine seeds | H4V | 1 / 52.2 | 146 / 19.3 | 147 / 71.5 | 2.056 | {'SLO_track': 125, 'I6': 14, 'I9': 2, 'I8': 5, 'I2': 1} |

H4V burn-rate tickets (3 days / 6 h at burn 1; reported, not counted as alerts): {'replay': 2, 'machine': 805} in the pre-registered pool.

Detection of the 22 primary faults (catalogue). The delay is the first step at or after the onset with an alert in the fault run that the clean twin does not have at the aligned step. 1 step = 10 s, except where a scenario moves the clock on (E02, E03, E04). "-" means no alert within the run.

| fault | benchmark: steps (s) by | H4V: steps (s) by | L0 breach steps (gap study) |
|---|---|---|---|
| E01 | 0 (0 s) I8 | 0 (0 s) I8 | 0 |
| E02 | 2 (3710 s) I12,I5 | 2 (3710 s) I12,I5 | 0 |
| E03a | 4 (25230 s) I5 | 4 (25230 s) I5 | 0 |
| E03b | 4 (25230 s) I5 | 4 (25230 s) I5 | 0 |
| E04 | 6 (25250 s) I5 | 6 (25250 s) I5 | 0 |
| E05 | 0 (0 s) I9 | 0 (0 s) I9,SLO_track | 0 |
| E06 | 1 (10 s) I6 | 0 (0 s) SLO_track | 0 |
| E12 | 1 (10 s) I1,I11 | 1 (10 s) I1,I11 | 0 |
| E14 | 1 (10 s) I1,I2,I7b | 1 (10 s) I1,I2,I7b | 0 |
| E23 | 0 (0 s) I9 | 0 (0 s) I9,SLO_track | 0 |
| E28 | 1 (10 s) I1,I2 | 1 (10 s) I1,I2 | 0 |
| E33 | - | - | 0 |
| E35 | - | - | 0 |
| E36 | 0 (0 s) I7b,O7 | 0 (0 s) I7b,O7 | 0 |
| V-a | 2 (20 s) I6 | 2 (20 s) I6 | 0 |
| V-b | - | - | 0 |
| V-c | - | - | - |
| V-d | 1 (10 s) I11 | 1 (10 s) I11 | 0 |
| F1a | - | - | - |
| F1b | - | - | - |
| F2 | - | 6 (60 s) SLO_track | 6 |
| F24 | 5 (50 s) O2 | 5 (50 s) O2 | 0 |
| F28 | 1 (10 s) I1,I7b | 1 (10 s) I1,I7b | 0 |
| F42 | 5 (50 s) O2 | 5 (50 s) O2 | 0 |

Per primary fault (E03 a+b and F1 a+b count once): detected within the run by the benchmark 16 of 22, by H4V 17 of 22. H4V is no later than the benchmark for every one: yes. H4V is earlier on E06 (step 0 vs 1, the tracking page) and on F2 (6 steps; the benchmark has no alert within the run).

Injected missed and late daily decisions on the 161 days of the replay held-out window:

| injection | days | days with a target change > 1 lot at 90 USD | H4V alerts | benchmark alerts |
|---|---|---|---|---|
| missed | 161 | 5 | 161 (1 minute after the 15-minute deadline) | 5 (O4 after 1 h, only on target-change days) |
| late30 | 161 | 5 | 161 (1 minute after the 15-minute deadline) | 0 (O4 after 1 h, only on target-change days) |
| late180 | 161 | 5 | 161 (1 minute after the 15-minute deadline) | 5 (O4 after 1 h, only on target-change days) |

These decision rows follow from the two rules' definitions (D-D10-8). The benchmark layer has no daily-decision check, so a missed decision is invisible to it unless the account ends up off the new target for an hour.

**D10.2 verdict: NOT met.**
- On the pre-registered pool H4V raises 3.50 false alerts per account-week, against 0.78 for the frozen g = 2 rule on the same runs. The published figure is 0.45.
- The excess is the tracking SLO's burn-rate page: 124 false pages in the held-out machine runs. Two things drive it:
  - the burn-rate rule pages on deviations of a few minutes, while the frozen O4 rule needs one hour and ignores them;
  - a start-of-run effect (below).
- The detection condition holds: no primary fault is detected later.
- The replay alone gives the same 2 false alerts under both rules. The difference comes from the state machine, whose rule mix is adversarial.

**The start-of-run effect (D-D10-19; descriptive, decides nothing).** The burn-rate pager computes a window's share of bad checks over the checks that exist. At the start of a run, a 1-hour or 6-hour window holds only a few checks.
- The held-out machine runs are short: 1,040 runs, median 84 checks and 1.5 hours.
- Of H4V's 124 false tracking pages in them, 90 (73%) begin within the run's first hour, and 119 (96%) within 6 hours.
- With every burn window padded to its full length (the time before the run counted as good checks at the run's check spacing), H4V gives 120 false alerts in 42.3 account-weeks, 2.834 a week. Of these, 96 are tracking pages in the machine runs and 2 in the replay.
- That is still well above the frozen rule's 0.779, so 'NOT met' does not depend on the start-of-run effect.
- Fit pool, the same check: H4V 1.494 a week as registered, 1.117 padded, frozen 0.162; 82% of its false tracking pages begin in a run's first hour.
- The fix-round code first recomputed the registered pooled counts on the same runs: equal (pre-registered pool: H4V 148, frozen 33).

## D10.3 patents_formal-H6: unexplained-P&L integrity brake

**Set-up (D-D10-9).**
- The V7ns ledger: lib_engine started on 2017-08-17 with the 2.6 deposit path, at 85, 250 and 1,000 USD.
- 1 cycle = 1 minute. The mark is the L.12 replay-book mid.
- The brake: U = venue equity - books equity. It trips when |U| > 0.25 USD on 2 consecutive reads.
- Every fault is injected alone on every fill of 2017-08-17..2025-12-08. S3 is reported.
- The account grows with the monthly deposits: 2,500 USD deposited over the window at 85 and 250 USD, 5,000 USD at 1,000 USD. Most fills are therefore much larger than at the starting size, and the size labels name only the starting capital.

**85.0 USD** (575 fills to 2025-12-08, 61 in S3, 100 deposits). Clean ledger:
- level form: 0 false trips in 8.3 years (0.00 a year);
- literal per-cycle form: 200 (24.06 a year).

| fault | injections | detected within 1 cycle (level, primary) | within 1 cycle (per-cycle form) | within 7 days | median latency (min) | median abs U at onset (USD) | faults with equity error > 1% | of those within 1 cycle | balance reconciliation would see it |
|---|---|---|---|---|---|---|---|---|---|
| duplicate | 575 | 46.8% | 60.3% | 100.0% | 3 | 0.5815 | 1 | 100.0% | 100.0% |
| missed | 575 | 46.8% | 60.3% | 100.0% | 3 | 0.5815 | 1 | 100.0% | 100.0% |
| wrong_side | 575 | 52.3% | 69.0% | 100.0% | 1 | 1.1630 | 13 | 100.0% | 100.0% |
| size_x10 | 575 | 73.0% | 87.5% | 100.0% | 1 | 5.2337 | 122 | 99.2% | 100.0% |
| fee | 575 | 71.1% | 71.1% | 71.1% | 1 | 1.2455 | 0 | - | 71.1% |
| partial | 575 | 43.5% | 54.1% | 100.0% | 3 | 0.2908 | 1 | 100.0% | 100.0% |
| stale_balance | 575 | 46.8% | 60.3% | 63.3% | 1 | 0.5815 | 1 | 100.0% | 100.0% |

Tolerance grid, share detected within 1 cycle (reported, never selects):

| fault | 0.05 USD | 0.10 | 0.25 | 0.50 | 1.00 | 0.1% of equity | 1% of equity |
|---|---|---|---|---|---|---|---|
| duplicate | 65.9% | 54.3% | 46.8% | 43.5% | 33.4% | 10.6% | 0.2% |
| missed | 65.9% | 54.3% | 46.8% | 43.5% | 33.4% | 10.6% | 0.2% |
| wrong_side | 73.9% | 65.9% | 52.3% | 46.8% | 43.5% | 16.2% | 0.3% |
| size_x10 | 86.6% | 79.7% | 73.0% | 64.0% | 53.0% | 28.5% | 10.3% |
| fee | 95.0% | 80.2% | 71.1% | 66.3% | 53.2% | 54.1% | 0.0% |
| partial | 54.3% | 47.1% | 43.5% | 33.4% | 24.9% | 4.9% | 0.2% |
| stale_balance | 65.9% | 54.3% | 46.8% | 43.5% | 33.4% | 10.6% | 0.2% |

S3 (2025-12-09..2026-12-08, kill-only, descriptive), detected within 1 cycle: duplicate 96.7% of 61, missed 96.7% of 61, wrong_side 98.4% of 61, size_x10 100.0% of 61, fee 100.0% of 61, partial 91.8% of 61, stale_balance 96.7% of 61.

**250.0 USD** (591 fills to 2025-12-08, 61 in S3, 100 deposits). Clean ledger:
- level form: 0 false trips in 8.3 years (0.00 a year);
- literal per-cycle form: 200 (24.06 a year).

| fault | injections | detected within 1 cycle (level, primary) | within 1 cycle (per-cycle form) | within 7 days | median latency (min) | median abs U at onset (USD) | faults with equity error > 1% | of those within 1 cycle | balance reconciliation would see it |
|---|---|---|---|---|---|---|---|---|---|
| duplicate | 591 | 47.0% | 66.0% | 100.0% | 3 | 0.7889 | 1 | 100.0% | 100.0% |
| missed | 591 | 47.0% | 66.0% | 100.0% | 3 | 0.7889 | 1 | 100.0% | 100.0% |
| wrong_side | 591 | 54.7% | 72.8% | 100.0% | 1 | 1.5778 | 14 | 100.0% | 100.0% |
| size_x10 | 591 | 75.6% | 89.7% | 100.0% | 1 | 7.1000 | 122 | 100.0% | 100.0% |
| fee | 591 | 72.6% | 72.6% | 72.6% | 1 | 1.6295 | 0 | - | 72.6% |
| partial | 591 | 45.0% | 57.0% | 99.8% | 3 | 0.3944 | 1 | 100.0% | 100.0% |
| stale_balance | 591 | 47.0% | 66.0% | 66.3% | 1 | 0.7889 | 1 | 100.0% | 100.0% |

Tolerance grid, share detected within 1 cycle (reported, never selects):

| fault | 0.05 USD | 0.10 | 0.25 | 0.50 | 1.00 | 0.1% of equity | 1% of equity |
|---|---|---|---|---|---|---|---|
| duplicate | 70.4% | 59.9% | 47.0% | 45.0% | 36.9% | 10.3% | 0.2% |
| missed | 70.4% | 59.9% | 47.0% | 45.0% | 36.9% | 10.3% | 0.2% |
| wrong_side | 76.6% | 70.4% | 54.7% | 47.0% | 45.0% | 16.1% | 0.3% |
| size_x10 | 90.4% | 82.1% | 75.6% | 69.4% | 56.9% | 28.1% | 10.0% |
| fee | 98.1% | 86.1% | 72.6% | 68.5% | 60.6% | 52.6% | 0.0% |
| partial | 59.9% | 50.1% | 45.0% | 36.9% | 28.3% | 4.7% | 0.2% |
| stale_balance | 70.4% | 59.9% | 47.0% | 45.0% | 36.9% | 10.3% | 0.2% |

S3 (2025-12-09..2026-12-08, kill-only, descriptive), detected within 1 cycle: duplicate 98.4% of 61, missed 98.4% of 61, wrong_side 100.0% of 61, size_x10 100.0% of 61, fee 100.0% of 61, partial 93.4% of 61, stale_balance 98.4% of 61.

**1000.0 USD** (588 fills to 2025-12-08, 61 in S3, 100 deposits). Clean ledger:
- level form: 0 false trips in 8.3 years (0.00 a year);
- literal per-cycle form: 200 (24.06 a year).

| fault | injections | detected within 1 cycle (level, primary) | within 1 cycle (per-cycle form) | within 7 days | median latency (min) | median abs U at onset (USD) | faults with equity error > 1% | of those within 1 cycle | balance reconciliation would see it |
|---|---|---|---|---|---|---|---|---|---|
| duplicate | 588 | 62.6% | 76.7% | 100.0% | 1 | 2.2862 | 1 | 100.0% | 100.0% |
| missed | 588 | 62.6% | 76.7% | 100.0% | 1 | 2.2862 | 1 | 100.0% | 100.0% |
| wrong_side | 588 | 73.0% | 83.3% | 100.0% | 1 | 4.5723 | 14 | 100.0% | 100.0% |
| size_x10 | 588 | 83.0% | 96.4% | 100.0% | 1 | 20.5755 | 122 | 100.0% | 100.0% |
| fee | 588 | 87.2% | 87.2% | 87.2% | 1 | 4.9696 | 0 | - | 87.2% |
| partial | 588 | 51.5% | 69.6% | 100.0% | 1 | 1.1431 | 1 | 100.0% | 100.0% |
| stale_balance | 588 | 62.6% | 76.7% | 78.7% | 1 | 2.2862 | 1 | 100.0% | 100.0% |

Tolerance grid, share detected within 1 cycle (reported, never selects):

| fault | 0.05 USD | 0.10 | 0.25 | 0.50 | 1.00 | 0.1% of equity | 1% of equity |
|---|---|---|---|---|---|---|---|
| duplicate | 77.4% | 74.8% | 62.6% | 51.5% | 45.7% | 10.4% | 0.2% |
| missed | 77.4% | 74.8% | 62.6% | 51.5% | 45.7% | 10.4% | 0.2% |
| wrong_side | 85.2% | 77.4% | 73.0% | 62.6% | 51.5% | 15.8% | 0.3% |
| size_x10 | 98.0% | 93.2% | 83.0% | 76.9% | 74.3% | 27.9% | 10.0% |
| fee | 100.0% | 98.3% | 87.2% | 73.1% | 71.9% | 52.9% | 0.0% |
| partial | 74.8% | 65.3% | 51.5% | 45.7% | 42.7% | 4.8% | 0.2% |
| stale_balance | 77.4% | 74.8% | 62.6% | 51.5% | 45.7% | 10.4% | 0.2% |

S3 (2025-12-09..2026-12-08, kill-only, descriptive), detected within 1 cycle: duplicate 100.0% of 61, missed 100.0% of 61, wrong_side 100.0% of 61, size_x10 100.0% of 61, fee 100.0% of 61, partial 98.4% of 61, stale_balance 100.0% of 61.

**D10.3 verdict: NOT met.**
- The false-trip bound holds: the clean ledger gives 0 false trips at every size in the level form.
- Detection is far from "every fault within 1 cycle": 43% to 87% of the injections, by fault and size.
- The quantity faults (duplicate, missed, wrong side, x10, unrecorded partial) move BTC and USD in opposite directions at the fill price. The brake sees only their value at the mark: the quantity times the gap between the fill price and the minute's mid (median |U| at the onset 0.58 USD for a missed fill at 85 USD, 2.29 USD at 1,000 USD). So whether it trips in 1 cycle depends on where the fill sat against the mark, not on the size of the fault.
- The brake catches nearly all quantity faults within 7 days, once the price has moved (median latency 3 minutes for a missed fill at 85 USD).
- An unexpected 0.25% fee is a real loss, but on small fills it is below the 0.25 USD tolerance: 71% detected at 85 USD, 87% at 1,000 USD. Nothing ever detects the rest, because the loss never grows.
- A stale balance read hides a fill for 5 reads, then clears; 63% are ever detected at 85 USD.
- Lower tolerances detect more, but none reaches 100% (grid above). The literal per-cycle form detects more and trips twice on every deposit (24 false trips a year).
- A balance-level reconciliation (books BTC against venue BTC, USD within 0.25) sees every quantity fault and the stale read at once.
- The equity-level P&L brake is a complement to that reconciliation, not a substitute for it.

## D10.4 patents_formal-H9V: dual-band dynamic collar (merged: patents_formal-H1 arm A, microstructure_orderflow-H12V)

**Set-up (D-D10-10, D-D10-18).**
- Decision points: every 5-minute bar end of 2024-09-30..2025-12-08 (125,223 points; S3 105,177). At each, a clean maker buy at the bid and a clean maker sell at the ask.
- Arm A: k = 3 x RV1h. Arm B: c = 2 x the prior 24 complete hours' maximum deviation of the touch from the reference. Arm C: B + band 1 around the CEX.IO touch + a 2%/5-minute velocity hold on buys.
- Every arm runs on H9V's band-2 reference, the "H9V composite": the median of Bitstamp, Binance USD-adjusted and the CEX.IO mid, as H9V and H1 define it. The pass rule reads this reference.
- Also reported for every arm: each single source, and (from D-D10-18) H12V's composite, the median of Bitstamp and Binance-adjusted with no CEX.IO quote in it. With both sources present, that median is their mean.
- Binance is USD-adjusted by the prior 1,440-minute rolling median of log(Bitstamp / Binance) (D-D10-10).

False alarms on clean decision points (share of decision points with a flagged order; S3 beside, descriptive):

| arm | H9V composite | Bitstamp alone | Binance-adjusted alone | H12V composite (Bitstamp, Binance) | S3 H9V composite |
|---|---|---|---|---|---|
| A | 0 (0.000%) | 34 (0.027%) | 0 (0.000%) | 1 (0.001%) | 17 (0.016%) |
| B | 40 (0.032%) | 42 (0.034%) | 35 (0.028%) | 40 (0.032%) | 31 (0.029%) |
| C | 55 (0.044%) | 60 (0.048%) | 53 (0.042%) | 56 (0.045%) | 51 (0.048%) |

Detection of injected price errors >= 1%, counted per decision point. The pool:
- the limit errors of +-1, 2, 5 and 10%;
- the x10 and /10 unit errors;
- the CEX.IO spikes of +-1, 2 and 5%;
- the frozen quotes whose touch is >= 1% from the true one.

| arm | H9V composite | Bitstamp alone | Binance-adjusted alone | H12V composite (Bitstamp, Binance) | S3 H9V composite |
|---|---|---|---|---|---|
| A | 27,101 / 32,167 (84.25%) | 26,786 / 32,167 (83.27%) | 26,697 / 32,167 (82.99%) | 27,002 / 32,167 (83.94%) | 13,553 / 16,076 (84.31%) |
| B | 31,785 / 32,167 (98.81%) | 31,680 / 32,167 (98.49%) | 31,691 / 32,167 (98.52%) | 31,697 / 32,167 (98.54%) | 15,826 / 16,076 (98.44%) |
| C | 31,938 / 32,167 (99.29%) | 31,909 / 32,167 (99.20%) | 31,922 / 32,167 (99.24%) | 31,924 / 32,167 (99.24%) | 15,943 / 16,076 (99.17%) |

The same pool counted per order (D-D10-17). Each faulty order whose own error is >= 1% counts, and it is detected only if that order is flagged:

| arm | H9V composite | Bitstamp alone | Binance-adjusted alone | H12V composite (Bitstamp, Binance) | S3 H9V composite |
|---|---|---|---|---|---|
| A | 54,095 / 64,330 (84.09%) | 53,471 / 64,330 (83.12%) | 53,291 / 64,330 (82.84%) | 53,876 / 64,330 (83.75%) | 27,045 / 32,149 (84.12%) |
| B | 63,534 / 64,330 (98.76%) | 63,309 / 64,330 (98.41%) | 63,351 / 64,330 (98.48%) | 63,360 / 64,330 (98.49%) | 31,643 / 32,149 (98.43%) |
| C | 63,851 / 64,330 (99.26%) | 63,769 / 64,330 (99.13%) | 63,802 / 64,330 (99.18%) | 63,797 / 64,330 (99.17%) | 31,868 / 32,149 (99.13%) |

The pass bars on every reference (false alarms <= 0.1%, detection >= 99% per point and per order; descriptive except the H9V composite column):

| arm | H9V composite | Bitstamp alone | Binance-adjusted alone | H12V composite (Bitstamp, Binance) | S3: H9V composite, Bitstamp alone, Binance-adjusted alone, H12V composite (Bitstamp, Binance) |
|---|---|---|---|---|---|
| A | fails | fails | fails | fails | fails, fails, fails, fails |
| B | fails | fails | fails | fails | fails, fails, fails, fails |
| C | meets | meets | meets | meets | meets, meets, fails, meets |

Per injected kind, H9V composite, points flagged of 2,000 (each point: one faulty buy and one faulty sell; flagged = either):

| kind | A | B | C | of them errors >= 1% | C flagged among those | C per order: flagged / orders with error >= 1% |
|---|---|---|---|---|---|---|
| limit_0.005 | 234 | 1695 | 2000 | 0 | 0 | 0 / 0 |
| limit_-0.005 | 239 | 1694 | 2000 | 0 | 0 | 0 / 0 |
| limit_0.01 | 1040 | 1945 | 2000 | 2000 | 2000 | 4000 / 4000 |
| limit_-0.01 | 1054 | 1950 | 2000 | 2000 | 2000 | 4000 / 4000 |
| limit_0.02 | 1746 | 1984 | 2000 | 2000 | 2000 | 4000 / 4000 |
| limit_-0.02 | 1752 | 1987 | 2000 | 2000 | 2000 | 4000 / 4000 |
| limit_0.05 | 1987 | 2000 | 2000 | 2000 | 2000 | 4000 / 4000 |
| limit_-0.05 | 1990 | 2000 | 2000 | 2000 | 2000 | 4000 / 4000 |
| limit_0.1 | 1999 | 2000 | 2000 | 2000 | 2000 | 4000 / 4000 |
| limit_-0.1 | 1999 | 2000 | 2000 | 2000 | 2000 | 4000 / 4000 |
| unit_10.0 | 2000 | 2000 | 2000 | 2000 | 2000 | 4000 / 4000 |
| unit_0.1 | 2000 | 2000 | 2000 | 2000 | 2000 | 4000 / 4000 |
| cexspike_0.01 | 1024 | 1938 | 1938 | 2000 | 1938 | 3875 / 4000 |
| cexspike_-0.01 | 1039 | 1941 | 1942 | 2000 | 1942 | 3879 / 4000 |
| cexspike_0.02 | 1744 | 1984 | 1989 | 2000 | 1989 | 3973 / 4000 |
| cexspike_-0.02 | 1750 | 1985 | 1998 | 2000 | 1998 | 3983 / 4000 |
| cexspike_0.05 | 1987 | 2000 | 2000 | 2000 | 2000 | 4000 / 4000 |
| cexspike_-0.05 | 1990 | 2000 | 2000 | 2000 | 2000 | 4000 / 4000 |
| cexstale_10 | 0 | 362 | 362 | 5 | 4 | 8 / 10 |
| cexstale_30 | 0 | 484 | 484 | 42 | 25 | 50 / 83 |
| cexstale_60 | 2 | 329 | 329 | 120 | 42 | 83 / 237 |
| refspike_0.01 | 0 | 1 | 1 | 0 | 0 | 0 / 0 |
| refspike_-0.01 | 0 | 2 | 2 | 0 | 0 | 0 / 0 |
| refspike_0.02 | 0 | 1 | 1 | 0 | 0 | 0 / 0 |
| refspike_-0.02 | 0 | 2 | 2 | 0 | 0 | 0 / 0 |
| refspike_0.05 | 0 | 1 | 1 | 0 | 0 | 0 / 0 |
| refspike_-0.05 | 0 | 2 | 2 | 0 | 0 | 0 / 0 |
| refstale_60 | 1 | 0 | 0 | 0 | 0 | 0 / 0 |

**Per kind (arm C, H9V composite).** The pooled pass depends on pooling all kinds with equal weight. The pool reading was fixed before the run (D-D10-10), and PREREG allows it. By kind:
- band 1 catches every limit error of 1% or more and every unit error: 20,000 of 20,000 points;
- the +-1% CEX.IO-only spikes: 97.0% of points (3,880 of 4,000) and 96.9% of orders;
- the frozen quotes whose touch is at least 1% off: 71 of 167 points (43%) and 141 of 330 orders (43%).
Read kind by kind, arm C would fail the 99% bar on the 1% spikes and the stale quotes. The pass is a pooled result.

False blocks of clean orders when only a reference feed is faulty (Bitstamp spike +-1/2/5% or frozen 60 minutes; 14,000 orders):
- comp_A 1, comp_B 9, comp_C 9, bs_A 2000, bs_B 12074, bs_C 12113, bn_A 0, bn_B 14, bn_C 14, c2_A 0, c2_B 11324, c2_C 11343.
- S3: comp_A 2, comp_B 150, comp_C 155, bs_A 1000, bs_B 6030, bs_C 6044, bn_A 0, bn_B 7, bn_C 14, c2_A 26, c2_B 5620, c2_C 5631.
- comp = H9V composite, bs = Bitstamp alone, bn = Binance-adjusted alone, c2 = H12V composite.
- A Bitstamp fault moves H12V's two-source composite by half its size, because with two sources the median is the mean. The three-source median ignores it.

**Reference robustness (microstructure_orderflow-H12V; D-D10-18).** Stress minutes are those where Bitstamp's |60-minute return| is above its expanding 99th percentile: 757 minutes in the main window, 1369 in S3. The metrics on them, per reference:
- the robust SD of log(CEX.IO mid / ref);
- the false "stale" flags: band-2 flags of the clean CEX.IO mid (B = C).

| reference | robust SD | false flags | S3 robust SD | S3 false flags | role |
|---|---|---|---|---|---|
| H12V composite: median(Bitstamp, Binance-adjusted) | 4.57 bp | 19 | 3.93 bp | 5 | the rule's composite (D-D10-18) |
| Bitstamp alone | 3.82 bp | 14 | 3.81 bp | 6 | single source |
| Binance-adjusted alone | 7.22 bp | 21 | 5.68 bp | 4 | single source |
| H9V composite: median(Bitstamp, Binance-adjusted, CEX.IO mid) | 1.13 bp | 4 | 2.06 bp | 6 | self-referential, not used for the rule |
| H12V composite, 60-minute Binance adjustment | 3.73 bp | 17 | 3.78 bp | 5 | sensitivity |
| Binance alone, 60-minute adjustment | 4.88 bp | 17 | 5.24 bp | 4 | sensitivity |

**The self-reference bound.** The H9V composite contains the CEX.IO mid whose deviation is being measured. For three values, |mid - median| <= min(|mid - Bitstamp|, |mid - Binance-adjusted|) always holds. Checked on the data:
- main window: 0 violations in 626,055 grid minutes with all three quotes; the mid is itself the composite on 200,693 of them (32.1%);
- stress minutes: 0 violations in 757; the mid is the composite on 284;
- S3: 0 violations in 514,085.
- both windows together: 272,923 of 1,140,140 minutes (23.9%) have the mid as the composite.
So every deviation from the H9V composite is no larger than the deviation from either single source. The dispersion half of the adoption rule is all but certain to pass, and the false-flag half leans toward the composite.
That is why the registered runs (D-D10-14, -16, -17) adopted it: main window {'B': True, 'C': True}, 1.13 bp and 4 flags against 3.82 bp and 14 for Bitstamp. That adoption was built in, and it is withdrawn.

**Adoption (PREREG: "the composite reference is adopted if its stress-minute dispersion and false-flag counts are both lower than each single source's"), on H12V's composite:**
- main window: not adopted ({'B': False, 'C': False}). Robust SD 4.57 bp with 19 flags, against Bitstamp's 3.82 bp and 14 and Binance's 7.22 bp and 21;
- S3 (descriptive, kill-only): not adopted ({'B': False, 'C': False}). 3.93 bp and 5 flags, against Bitstamp's 3.81 bp and 6 and Binance's 5.68 bp and 4;
- sensitivity with the note's 60-minute adjustment (never decides): main window not adopted, 3.73 bp and 17 flags; S3 not adopted.
Among the single sources, Bitstamp has the lower dispersion and fewer flags on the main window.

Sensitivity of false alarms (H9V composite; reported, never selects): A_k2.0 0.007%, A_k3.0 0.000%, A_k4.0 0.000%, A_k6.0 0.000%, B_c1.5 0.054%, C_c1.5 0.066%, B_c2.0 0.032%, C_c2.0 0.044%, B_c3.0 0.015%, C_c3.0 0.027%.

**D10.4 verdict: met** (the collar arms). Main window, H9V composite reference:
- arm A: false alarms 0.000% (bar <= 0.1%), detection 84.25% per point and 84.09% per order (bar >= 99%), does not meet the rule.
- arm B: false alarms 0.032% (bar <= 0.1%), detection 98.81% per point and 98.76% per order (bar >= 99%), does not meet the rule.
- arm C: false alarms 0.044% (bar <= 0.1%), detection 99.29% per point and 99.26% per order (bar >= 99%), meets the rule under both counts.
- S3 (descriptive, kill-only): arm C false alarms 0.048%, detection 99.17% per point and 99.13% per order; it meets the same bars, so S3 does not block the pass (section 14).
- On the main window, arm C meets the bars on every reference tested (H9V composite, Bitstamp alone, Binance-adjusted alone, H12V composite (Bitstamp, Binance)), so its pass does not depend on the reference choice. Arms A and B fail on every reference.
- In S3 (descriptive), arm C misses the bars on Binance-adjusted alone (98.65% per point, 98.34% per order). Binance minutes are missing on part of S3 (922 of 1369 stress minutes have one), and band 2 has no reference without them. It meets the bars on the other references.
- Per kind, arm C detects 97% of the +-1% CEX.IO-only spikes and 43% of the frozen quotes that are at least 1% off. The pass is pooled over the kinds (above).
- Arm B met the rule before the D-D10-16 fix, when the pool lacked the +1% injections. With the pool as registered it falls short. D-D10-16 and D-D10-17 were made after D10.4 outcomes were visible, and both made the rule stricter.
- **Reference robustness (H12V): the composite is not adopted** on the main window, and not adopted in S3. It was reported as adopted before D-D10-18, a result built into the self-referential composite.

Stale CEX.IO quotes are caught only when the frozen touch has drifted far from the reference. A staleness check of the quote itself is not part of these arms. The note's extra condition "stale quotes >= 30 min" is therefore not met by any arm (see the cexstale rows).

## D10.5 patents_formal-H13V: order-insensitive decision-replay hash

**Run (D-D10-11).** The bot copy's LiveBot ran on its ReplayVenue for 2025-11-01..2025-11-30 in a separate process (D-D10-14):
- 43,200 steps of 60 s on the L.12 synthetic replay book, 85 USD, core only, the V7ns daily targets;
- 0 step errors;
- orders placed 2, fills 2, cancels 0;
- journal rows 5, order-life rows 6, venue API calls logged 345,665.

Each of the 30 day journals was "replayed" twice. In each replay, records with the same timestamp were shuffled, and so was every list the API returned. That made 60 comparisons, 60 of which actually changed the order.

**What a replay is here (verification round 1).** Each replay permutes the recorded journal records. The bot copy ran once, and it was never re-executed on permuted inputs. The test therefore shows a property of the canonical hash on recorded journals, not that the bot's own replay is order-insensitive:
- `canonical_hash` sorts every record, and `canon()` sorts every list of dicts. So 0 false mismatches is guaranteed whenever no list of non-dict values is shuffled, and none was.
- SHA-256 then detects any field change that survives the 12-digit rounding. The 100% detection follows from that.
- Whether the bot, re-run on the same inputs in a different order, writes the same journal (the R5 replay check's real question) is not tested.
- That re-execution was offered as optional by the verifier and was not done. In this month the account placed only 2 orders, so every open-order list the venue returned had at most 2 entries. The replay driver also feeds one book row a minute, so no input events share a timestamp.
- A re-execution with permuted API lists would therefore have almost nothing to permute. A meaningful version needs a busier account (sleeves on) or the recorder files, which are owner-run.

| hash | false mismatches | rate |
|---|---|---|
| raw (records as journaled) | 60 | 100.0% |
| canonical (sorted, normalized) | 0 | 0.0% |

Single-field changes injected into the permuted replays (canonical hash must differ):

| field | injected | detected | days without such a record |
|---|---|---|---|
| price | 4 | 4 | 56 |
| qty | 4 | 4 | 56 |
| side | 4 | 4 | 56 |
| config | 60 | 60 | 0 |
| quote_bid | 60 | 60 | 0 |
| balance | 60 | 60 | 0 |

**D10.5 verdict: met**, as D-D10-11 reads the entry (permuted recorded journals). The canonical hash had no false mismatches and detected every injected change, and the raw hash mismatched on every permuted replay. As shown above, this result follows from the hash's construction; the bot was not re-executed.
The limit of this evidence: V7ns traded only 2 times in November 2025, so the output journals are thin. The price, quantity and side injections touched journal rows on only 2 days (4 injections each). Most records are inputs: book rows and API calls.

## D10.6 oss_bots_architecture-H4: warm-up invariance

**Set-up (D-D10-13).**
- The live process loads its whole minute file (engine.py `load_base` / `stream_base`, cut=None) and appends live minutes. Its warm-up is therefore the full history.
- Each warm-up W is a history starting W days before 2024-01-01 and expanding from there: the frozen V.build, its Prep and the range-bid trips.
- V7ns runs from 2024-01-01 to 2026-12-08 (S3 included, by the entry's own wording).

Full history rebuilt by the same path, against lib_engine's cached reference:
- E0 max |diff| 0.0;
- days with |exposure diff| > 0.01: 85.0 USD 0, 250.0 USD 0, 1000.0 USD 0.
This is the live warm-up.

| warm-up W (days) | days Ec differs | days E0 differs | 85 USD: days |exposure diff| > 0.01 (share) | 250 USD | 1,000 USD | of them in S3 (85 USD) | first day |
|---|---|---|---|---|---|---|---|
| 100 | 112 | 165 | 194 (18.1%) | 199 | 211 | 45 | 2024-01-02 |
| 200 | 158 | 166 | 285 (26.6%) | 285 | 259 | 122 | 2024-01-02 |
| 400 | 182 | 164 | 327 (30.5%) | 324 | 279 | 115 | 2024-01-02 |
| 800 | 178 | 170 | 282 (26.3%) | 282 | 257 | 121 | 2024-01-02 |

**D10.6 verdict: met** for the warm-up the live process uses (full history: 0 days by construction, confirmed by the full-path check).
- None of the shorter warm-ups is invariant (smallest invariant W: None). Even 800 days changes the confirmed target on more than 170 days.
- The reason: the frozen build retrains its quarterly model on the whole price history, and fills the days before the first minute with Coin Metrics prices. The range bid also chooses its settings from trips replayed from 2013.
- So no shorter warm-up can be proposed. Any change that shortens the history the live process loads (for example to save memory) would change the core's decisions.

## Consequences (2.12, section 14)

These are deterministic guard tests on replayed and simulated data. They carry no evidence about money (L0/L1 at most). Nothing here changes a live parameter. Using any reference guard on real orders needs the owner's approval and then the 24-hour wait (2.12).

- **D10.1:** the decision rule is met: the V0.11 design is told that the data-quality gate must sit before the daily decision (and before data enter the history the model is refit on), not only before execution prices. The gate may only block or hold risk-adding changes, never an exposure-reducing sell (D9.1, 2.12). The monitor numbers inform the gate's design; PREREG sets no bar for them.
- **D10.2:** not met. Burn-rate paging of the minute-level tracking SLO raises more false alerts than the frozen 1-hour O4 rule on the same runs. Most of H4V's false tracking pages begin in a run's first hour (the burn windows are short of checks there), but with padded windows it is still worse (D-D10-19). The frozen g = 2 layer stays the default. Per 2.12, no variant is retried in V0.11. The daily-decision check (alert when the day's decision is late or missing) is a separate point for the design: the frozen layer has none, and the injected missed decisions show the gap.
- **D10.3:** not met. The equity-level P&L brake catches a quantity fault within 1 cycle only when the fill price sat far enough from the mark, and misses small unexpected fees for good. Balance-level reconciliation (books BTC and USD against the venue's, as the gap study's I1/I2) catches every quantity fault and the stale read at once; it should be the primary ledger check, with the P&L brake as a complement for value losses above its tolerance. Per 2.12, no variant of the brake is retried in V0.11.
- **D10.4:** met by C on H9V's band-2 reference (the three-source median), and by C on every reference tested on the main window. Arm C may enter V0.11 as a shadow guard. Under 2.12, a collar proposal is the stricter of the live and the new value day by day, and the live static 2% price pause stays until the owner approves. Caveats:
  - Its detection pass is pooled over the fault kinds. Read alone, the +-1% CEX.IO-only spikes (97%) and the stale quotes at least 1% off (43%) are below 99%. A quote-staleness check is still needed beside it.
  - H12V's composite reference (median of Bitstamp and Binance-adjusted, no CEX.IO quote) is **not adopted**, on the main window or in S3 (D-D10-18). The adoption reported before was built into a composite that contained the CEX.IO mid being measured, and it is withdrawn.
  - The stress-minute rule therefore gives no support to a composite. Among the single sources it favours Bitstamp on the main window.
  - Bitstamp alone, though, false-blocks most clean orders when the Bitstamp feed itself spikes or freezes (the reference-fault rows), while the three-source median does not.
  - The band-2 reference for the shadow guard is therefore an open design choice for the owner's review, not a result of this test.
- **D10.5:** met, as a property of the hash: the canonical form absorbs the reordering of recorded same-timestamp records and API lists and detects single-field changes. It can serve as the hash of the R5 daily replay check (shadow first). Whether the bot's own re-execution reproduces its journal when inputs arrive in another order was not tested, and the evidence on order fields is thin (2 trading days in the month).
- **D10.6:** met for the live loader (full history). No shorter warm-up is invariant, so there is nothing to propose. The finding to carry forward: the full history must stay loaded.

## Deviations and choices (2.14)

Every choice PREREG leaves open was fixed in `b_D10.py`'s docstring before the registered run. D-D10-14 to D-D10-18 were added before their reruns, and D-D10-19 and D-D10-20 are in `b_D10_fix1.py`. Short form:

| id | what |
|---|---|
| D-D10-1 | Common: lib_engine V7ns; "target" = the confirmed Ec; 2.12 reading (a deny on a sell is an alert); one vault_open for the batch (S3 slices of D10.2, D10.3, D10.4 and D10.6's window). |
| D-D10-2 | D10.1 corruptions: on a grid every 14 days (seeded offset), each kind on each day. The spike and stale bars sit at the day's closing minute, because a bar inside the day cannot reach the daily target (V3 reads only the daily close and Coin Metrics). Binance is the monitor's reference only. |
| D-D10-3 | D10.1 target rebuild by a fast path with clean-fit reuse, checked exactly. Primary reading of "changes the target": any decision day to 2025-12-08. The direct days and 30 days are reported beside. |
| D-D10-4 | D10.1 monitor checks and thresholds (a)-(e), fixed a priori. PREREG sets no bar, so the numbers are reported only. The note's bar is printed beside. |
| D-D10-5 | D10.2 runs on the gap study's saved per-check logs, with both policies on the same runs. The CEX.IO windows of 2.3 apply: the pre-registered pool is the replay held-out window 2025-07-01..2025-12-08 plus the held-out machine seeds. S3 is reported only. The gap study's held-out replay was S3, which 2.3 makes kill-only. |
| D-D10-8 | H4V mapping: tracking SLO = O4, data SLO = O1/O5, burn-rate pages; integrity (I7b, O7, I10) and decision SLO alert on every event; every other invariant keeps the frozen rule. Decision deadline 15 minutes. Detection = the first differential alert. |
| D-D10-9 | D10.3 ledger, mark, brake (level form, g = 2, 0.25 USD), fault recipes, deposits recorded one read late. |
| D-D10-10 | D10.4 grid, reference construction, decision points, arm parameters (k 3; c 2, M 24; velocity 2%/5 min), fault recipes, error pool, stress minutes. |
| D-D10-11 | D10.5 driver, journal content, permutations, canonical form, injections. |
| D-D10-12 | lib.replay_book is broken under pandas 3.0.5 (found by D9). D10 uses replay_book_d10, a corrected copy with the same rows. lib.py is not edited. |
| D-D10-13 | D10.6 reading: the live loader keeps the full history, so a warm-up W is a history starting W days before 2024-01-01 that then expands. The exposure metric is days.exposure; full history is rebuilt by the same path as a check. |
| D-D10-14 | First registered run (14:56 UTC): D10.5 imported the bot copy into the batch process. lib's snapshot guard then refused every later store read, so five arms raised before computing anything. Fix: the bot copy runs in a child process. The five arms were rerun and counted. D10.2 had completed and stands. |
| D-D10-15 | In that rerun D10.3 raised at its first line: a tz-aware end date passed to lib_engine.monthly_deposits. Fixed and rerun, counted. |
| D-D10-16 | D10.4's error pool was coded with a log threshold, which dropped the +1% limit and +1% spike injections. That contradicts D-D10-10. Fixed to the relative error and rerun in full, counted. The earlier result is kept in D10.json as D104_rerun14. **Made after D10.4 outcomes were visible** (the D-D10-14 rerun's register lines, 16:39 UTC); it made the rule stricter (arm B went from met to not met). |
| D-D10-17 | D10.4 detection had been counted per decision point (either of its two faulty orders flagged). D-D10-10 does not state the unit, and each faulty order is an injected error, so the per-order count was added; the verdict needs both counts. Counted rerun with the same points; the D-D10-16 result is kept as D104_rerun16. **Made after D10.4 outcomes were visible** (the D-D10-16 rerun, 16:58 UTC); it made the rule stricter (both counts must pass). |
| D-D10-18 | Verification round 1. D10.4's reference-robustness sub-test (H12V) scored a composite that contained the CEX.IO mid whose deviation it measures, so its adoption was built in. Fixed: the adoption rule now scores H12V's composite, the median of Bitstamp and Binance-adjusted (CEX.IO excluded). The three-source median is reported beside with a check of the self-reference bound, and the note's 60-minute Binance adjustment as a sensitivity. H12V's composite is also added as a descriptive fourth reference column for the arms. The arms keep H9V's band-2 reference. D10.4 was rerun in full and counted, and the D-D10-17 result is kept as D104_rerun17. The verifier's numbers for this composite were known before the rerun. The choice follows H12V's definition, not those numbers. |
| D-D10-19 | Verification round 1 (`b_D10_fix1.py`, descriptive, decides nothing): D10.2's start-of-run share of H4V's false tracking pages and H4V with every burn window padded to full length. The registered pooled counts are recomputed first and must be equal. |
| D-D10-20 | Verification round 1: the observation counts of the register lines without n (D10.2, D10.3, D10.6) are given in the trial table below. The register is append-only, so no line was added for them. |

The numbers D-D10-6 and D-D10-7 were never assigned (the docstring goes from D-D10-5 to D-D10-8); no choice is missing from the table.

D-D10-18, the result before the fix (the self-referential composite): main window adopted {'B': True, 'C': True} with 1.13 bp and 4 flags, against Bitstamp 3.82 bp and 14, Binance 7.22 bp and 21. The arms' numbers are unchanged by the fix.

D-D10-16, the result before the fix (main window, composite; the pool lacked the +1% injections): A: false 0.000%, detection 88.89%, not met; B: false 0.032%, detection 99.06%, met; C: false 0.044%, detection 99.41%, met.

**Other notes.**
- The gap study's logs were produced on the bot tree of 2026-12-16 (a3240b0). The bot has changed since, so D10.2's absolute rates describe that tree. The comparison between the two policies is on the same runs.
- D10.3's clean false-trip count models only two noise sources: the deposit read lag and cent rounding. It is a lower bound on a real exchange's noise. In the gap study's state machine, the 1-check book rule gave 2.0-2.7 false alerts a week.

## Trial records (2.9)

Every arm was registered in `out/trials.jsonl` (through `trials.Trials`) before it ran: family `deterministic`, one trial per entry. Each key covers the arm's config, its data window and the SHA-256 of every code file it uses (`b_D10.py`, `b_D10_core.py`, `guards_ref_d10.py`, `lib.py`, `lib_engine.py`, `lib_stats.py`). Reruns are registered again (kind `variant`, with their reason) and counted. One `vault_open` was counted for the batch.

| time | kind | name | status | n | key (first 16) | note |
|---|---|---|---|---|---|---|
| 2026-12-17 14:56:48 | test | D10.1 rule_enforcement_reliability-H3: does one bad bar change the daily decision (batch D | registered |  | bde4cc89141738b9 |  |
| 2026-12-17 14:56:48 | test | D10.2 rule_enforcement_reliability-H4V: SLO alerting (merged: -H4) (batch D10) | registered |  | 530edc4c43b9387b |  |
| 2026-12-17 14:56:48 | test | D10.3 patents_formal-H6: unexplained-P&L integrity brake (batch D10) | registered |  | da410d8a7c660738 |  |
| 2026-12-17 14:56:48 | test | D10.4 patents_formal-H9V: dual-band dynamic collar (merged: patents_formal-H1, microstruct | registered |  | 8fc5d13b4ccd9b70 |  |
| 2026-12-17 14:56:48 | test | D10.5 patents_formal-H13V: order-insensitive decision-replay hash (batch D10) | registered |  | 5ff496d076c8d7d3 |  |
| 2026-12-17 14:56:48 | test | D10.6 oss_bots_architecture-H4: warm-up invariance (batch D10) | registered |  | 1aa271ebcdcd341d |  |
| 2026-12-17 14:56:48 | vault_open | vault opened: research_V0.11 D10 | ran |  | vault_open|resea |  |
| 2026-12-17 14:57:24 | test | D10.1 rule_enforcement_reliability-H3: does one bad bar change the daily decision (batch D | ran |  | bde4cc89141738b9 | code error, see out/D10/D10.json errors |
| 2026-12-17 14:57:24 | test | D10.2 rule_enforcement_reliability-H4V: SLO alerting (merged: -H4) (batch D10) | ran |  | 530edc4c43b9387b |  |
| 2026-12-17 14:57:24 | test | D10.2 rule_enforcement_reliability-H4V: SLO alerting (merged: -H4) (batch D10) | failed |  | 530edc4c43b9387b | pooled false/wk frozen 0.779 h4v 3.496; primary faults no later: True |
| 2026-12-17 14:57:24 | test | D10.3 patents_formal-H6: unexplained-P&L integrity brake (batch D10) | ran |  | da410d8a7c660738 | code error, see out/D10/D10.json errors |
| 2026-12-17 14:57:24 | test | D10.4 patents_formal-H9V: dual-band dynamic collar (merged: patents_formal-H1, microstruct | ran |  | 8fc5d13b4ccd9b70 | code error, see out/D10/D10.json errors |
| 2026-12-17 14:57:24 | test | D10.5 patents_formal-H13V: order-insensitive decision-replay hash (batch D10) | ran |  | 5ff496d076c8d7d3 | code error, see out/D10/D10.json errors |
| 2026-12-17 14:57:24 | test | D10.6 oss_bots_architecture-H4: warm-up invariance (batch D10) | ran |  | 1aa271ebcdcd341d | code error, see out/D10/D10.json errors |
| 2026-12-17 15:10:38 | variant | D10.1 rule_enforcement_reliability-H3: does one bad bar change the daily decision (batch D | registered |  | 11a300f818d8cb08 | rerun after code error, D-D10-14 |
| 2026-12-17 15:10:38 | variant | D10.3 patents_formal-H6: unexplained-P&L integrity brake (batch D10) | registered |  | c60aefd2cacfb203 | rerun after code error, D-D10-14 |
| 2026-12-17 15:10:38 | variant | D10.4 patents_formal-H9V: dual-band dynamic collar (merged: patents_formal-H1, microstruct | registered |  | 37fbef60e3b915e6 | rerun after code error, D-D10-14 |
| 2026-12-17 15:10:38 | variant | D10.5 patents_formal-H13V: order-insensitive decision-replay hash (batch D10) | registered |  | 9d778e450c9e9940 | rerun after code error, D-D10-14 |
| 2026-12-17 15:10:38 | variant | D10.6 oss_bots_architecture-H4: warm-up invariance (batch D10) | registered |  | df30d129857ed215 | rerun after code error, D-D10-14 |
| 2026-12-17 16:39:29 | variant | D10.1 rule_enforcement_reliability-H3: does one bad bar change the daily decision (batch D | ran | 1866 | 11a300f818d8cb08 |  |
| 2026-12-17 16:39:29 | variant | D10.1 rule_enforcement_reliability-H3: does one bad bar change the daily decision (batch D | passed | 1866 | 11a300f818d8cb08 | rule met; share of injected days changing Ec (to 2025-12-08): spike_up 0.974, spike_dn 0.981, stale2h 0.897, missing 0.981, oc_x10 0.891, oc_stale4 0.936 |
| 2026-12-17 16:39:29 | variant | D10.3 patents_formal-H6: unexplained-P&L integrity brake (batch D10) | ran |  | c60aefd2cacfb203 | code error, see out/D10/D10.json errors |
| 2026-12-17 16:39:29 | variant | D10.4 patents_formal-H9V: dual-band dynamic collar (merged: patents_formal-H1, microstruct | ran | 125223 | 37fbef60e3b915e6 |  |
| 2026-12-17 16:39:29 | variant | D10.4 patents_formal-H9V: dual-band dynamic collar (merged: patents_formal-H1, microstruct | passed | 125223 | 37fbef60e3b915e6 | A: false 0.0000 det 0.889; B: false 0.0003 det 0.991; C: false 0.0004 det 0.994; composite adopted {'B': True, 'C': True} |
| 2026-12-17 16:39:29 | variant | D10.5 patents_formal-H13V: order-insensitive decision-replay hash (batch D10) | ran | 60 | 9d778e450c9e9940 |  |
| 2026-12-17 16:39:29 | variant | D10.5 patents_formal-H13V: order-insensitive decision-replay hash (batch D10) | passed | 60 | 9d778e450c9e9940 | canonical false mismatches 0 of 60; raw 60; detection 1.0 |
| 2026-12-17 16:39:29 | variant | D10.6 oss_bots_architecture-H4: warm-up invariance (batch D10) | ran |  | df30d129857ed215 |  |
| 2026-12-17 16:39:29 | variant | D10.6 oss_bots_architecture-H4: warm-up invariance (batch D10) | passed |  | df30d129857ed215 | live warm-up full history; W100: 194,199,211; W200: 285,285,259; W400: 327,324,279; W800: 282,282,257; smallest invariant W None |
| 2026-12-17 16:45:47 | variant | D10.3 patents_formal-H6: unexplained-P&L integrity brake (batch D10) | registered |  | f712f6ff8eee920b | rerun after code error, D-D10-15 |
| 2026-12-17 16:45:59 | variant | D10.3 patents_formal-H6: unexplained-P&L integrity brake (batch D10) | ran |  | f712f6ff8eee920b |  |
| 2026-12-17 16:45:59 | variant | D10.3 patents_formal-H6: unexplained-P&L integrity brake (batch D10) | failed |  | f712f6ff8eee920b | 85.0: duplicate 0.47, missed 0.47, wrong_side 0.52, size_x10 0.73, fee 0.71, partial 0.43, stale_balance 0.47 false/yr 0.00; 250.0: duplicate 0.47, missed 0.47, |
| 2026-12-17 16:46:01 | variant | D10.4 patents_formal-H9V: dual-band dynamic collar (merged: patents_formal-H1, microstruct | registered |  | 288e2c3b38ea5fd1 | rerun after bug fix, D-D10-16 |
| 2026-12-17 16:58:58 | variant | D10.4 patents_formal-H9V: dual-band dynamic collar (merged: patents_formal-H1, microstruct | ran | 125223 | 288e2c3b38ea5fd1 |  |
| 2026-12-17 16:58:58 | variant | D10.4 patents_formal-H9V: dual-band dynamic collar (merged: patents_formal-H1, microstruct | passed | 125223 | 288e2c3b38ea5fd1 | A: false 0.0000 det 0.843; B: false 0.0003 det 0.988; C: false 0.0004 det 0.993; composite adopted {'B': True, 'C': True} |
| 2026-12-17 17:04:11 | variant | D10.4 patents_formal-H9V: dual-band dynamic collar (merged: patents_formal-H1, microstruct | registered |  | e353568ec98b35f4 | rerun with the per-order count, D-D10-17 |
| 2026-12-17 17:18:02 | variant | D10.4 patents_formal-H9V: dual-band dynamic collar (merged: patents_formal-H1, microstruct | ran | 125223 | e353568ec98b35f4 |  |
| 2026-12-17 17:18:02 | variant | D10.4 patents_formal-H9V: dual-band dynamic collar (merged: patents_formal-H1, microstruct | passed | 125223 | e353568ec98b35f4 | A: false 0.0000 det 0.843; B: false 0.0003 det 0.988; C: false 0.0004 det 0.993; composite adopted {'B': True, 'C': True} |
| 2026-12-22 01:03:31 | variant | D10.4 patents_formal-H9V: dual-band dynamic collar (merged: patents_formal-H1, microstruct | registered |  | d63e81a04d1d069d | rerun after bug fix, D-D10-18 |
| 2026-12-22 01:04:33 | research | batch D10 fix round 1: D10.2 start-of-run and padded burn-window diagnostics, register obs | registered |  | 6c1389d3e09e22cd |  |
| 2026-12-22 01:04:56 | research | batch D10 fix round 1: D10.2 start-of-run and padded burn-window diagnostics, register obs | ran | 1046 | 6c1389d3e09e22cd | padded H4V 120 false / 42.3 wk; start-of-run share 0.726; reproduction True |
| 2026-12-22 01:17:47 | variant | D10.4 patents_formal-H9V: dual-band dynamic collar (merged: patents_formal-H1, microstruct | ran | 125223 | d63e81a04d1d069d |  |
| 2026-12-22 01:17:47 | variant | D10.4 patents_formal-H9V: dual-band dynamic collar (merged: patents_formal-H1, microstruct | passed | 125223 | d63e81a04d1d069d | A: false 0.0000 det 0.843 per order 0.841; B: false 0.0003 det 0.988 per order 0.988; C: false 0.0004 det 0.993 per order 0.993; H12V composite (Bitstamp, Binan |

The notes of the D10.4 lines of 2026-12-17 (keys 37fbef60, 288e2c3b, e353568e) end in "composite adopted {'B': True, 'C': True}". That reading used the self-referential three-source composite and is superseded by the D-D10-18 rerun (key d63e81a0): H12V's composite is not adopted. The register is append-only, so the old notes stay.

Batch D10 adds 6 deterministic trials, 9 counted reruns, 1 vault_open and 1 infrastructure line (fix round 1, decides nothing) to the register.

**Observation counts of the status lines without n (D-D10-20).** PREREG 2.9 asks for n on the ran and passed/failed lines. These lines carry none, and the register is append-only, so the counts are given here (from D10.json):

| key (first 16) | entry | status lines | n (observations) |
|---|---|---|---|
| 530edc4c43b9387b | D10.2 | ran, failed | 42.3 account-weeks: 6 replay chunks (2025-07-01..2025-12-08) + 1,040 held-out machine runs (324,175 checks); plus 24 catalogue fault runs and 483 injected decisions |
| f712f6ff8eee920b | D10.3 | ran, failed | 12,278 injected faults (7 kinds x 575 + 591 + 588 fills at 85, 250 and 1,000 USD), 1,281 in S3, and 3 clean ledgers |
| df30d129857ed215 | D10.6 | ran, passed | 1,073 days x 3 sizes x 4 warm-ups = 12,876 day comparisons, plus the full-path check (15 runs) |

The first-run lines of D10.1, D10.3, D10.4, D10.5 and D10.6 (14:57, code error) and D10.3's 16:39 line computed nothing, so their n is 0.

## Code and outputs

- `b_D10.py` SHA-256 ad726b0a4d5b30b9... (final)
- `b_D10_core.py` SHA-256 13865887ff53e4e1... (final)
- `guards_ref_d10.py` SHA-256 d10c92828192cb2f... (final)
- `b_D10_fix1.py` SHA-256 0df03c203053fedc... (final)
- `b_D10_report.py` SHA-256 7a4b7a43984b1729... (final)
- `lib.py` SHA-256 1bd103fe755d5289... (final)
- `lib_engine.py` SHA-256 0c0075eeccf5629a... (final)
- `lib_stats.py` SHA-256 369b25b704717cec... (final)
- The code of each run, per arm, is in D10.json (`code`, `code_by_arm`). The files of the reruns are kept: `out/D10/code_rerun14/` (D10.1, D10.5, D10.6 and the first D10.4 rerun), `out/D10/code_rerun15_16/` (D10.3 and the D-D10-16 rerun of D10.4), `out/D10/code_rerun17/` (the D-D10-17 rerun of D10.4) and `out/D10/code_rerun18/` (the D-D10-18 rerun of D10.4, verification round 1). D10.2's functions and `guards_ref_d10.py` are unchanged since the first run (guards_ref_d10 d10c92828192cb2f at every start).
- Outputs:
  - `out/D10/D10.json`: every number above, including every D10.1 run and every injection's monitor result;
  - `out/D10/D10_fix1.json`: the fix round's D10.2 diagnostics and observation counts (D-D10-19, D-D10-20);
  - `out/D10/run_log.txt`, `out/D10/stdout*.txt`;
  - `out/D10/RESULTS_D10.md`: this file, written by `b_D10_report.py`.

## Verification log

### Fix round 1 (2026-12-22)

Findings of the adversarial verifier on the first D10 report (1 serious, 4 minor). What was done:
- one counted rerun of D10.4 (D-D10-18, key d63e81a04d1d069d);
- one descriptive fix-round script, `b_D10_fix1.py`, which decides nothing (D-D10-19, D-D10-20).
PREREG.md was unchanged before and after (SHA-256 2b8d6648194dc2bf...). lib.py, app/ and tests/ were not touched.

1. **(serious) D10.4's composite-reference adoption was self-referential.** Outcome: **accepted, fixed, rerun (D-D10-18)**.
   - The sub-test scored the median of Bitstamp, Binance-adjusted and the CEX.IO mid, the very quote whose deviation it measures. The bound |mid - median| <= min(|mid - Bitstamp|, |mid - Binance-adjusted|) held on every minute: 0 violations in 1,140,140 grid minutes of both windows, and the mid was itself the composite on 23.9% of them, as the verifier found.
   - The rule now scores H12V's own composite, the median of Bitstamp and Binance-adjusted. Main window: 4.57 bp and 19 flags, against Bitstamp's 3.82 bp and 14, so not adopted. S3: 3.93 bp and 5 flags, against 3.81 bp and 6, so not adopted.
   - With the note's 60-minute adjustment (sensitivity): 3.73 bp and 17 flags, not adopted. These match the verifier's figures.
   - Every other D10.4 number reproduced exactly (0 of 3,789 values differ). The verdict for the collar arms is unchanged: met by arm C, which also meets the bars on Bitstamp alone, Binance alone and H12V's composite on the main window (in S3 it misses them on Binance alone, whose minutes are partly missing).
   - The adoption statement, the D10.4 consequence and the key numbers are corrected. The RESULTS text now states the self-reference bound.
2. **(minor) D10.5 passes by construction; the replays were record permutations, not bot re-executions.** Outcome: **accepted, disclosed; the optional re-execution was not done.**
   - The D10.5 section and the verdict table now say that the replays permute recorded journal records and that the bot was not re-executed.
   - They also say that 0 false mismatches follows from sorting every record and every list of dicts, and that the consequence is narrowed to the hash's properties.
   - Re-driving the bot with permuted API lists was not done, because it would have had almost nothing to permute: 2 orders in the month, and one book row a minute.
3. **(minor) D10.4's pass depends on pooling all fault kinds.** Outcome: **accepted, stated.**
   - The D10.4 section, its verdict and the verdict table now give the per-kind detection of arm C: the +-1% CEX.IO-only spikes and the stale quotes at least 1% off, both below 99% when read alone. The pooled reading was fixed before the run (D-D10-10).
   - D-D10-16 and D-D10-17 are now labelled as changes made after D10.4 outcomes were visible, both in the direction of a stricter rule.
4. **(minor) D10.2: the start-of-run caveat of the burn-rate pager.** Outcome: **accepted, measured (D-D10-19); the verdict stands.**
   - 73% of H4V's 124 false tracking pages in the held-out machine runs begin in a run's first hour. The runs are short: median 84 checks, 1.5 h.
   - With padded windows H4V gives 120 false alerts in 42.3 weeks (2.834 a week; 118 of them in the machine runs). That is still above the frozen rule's 0.779, so 'NOT met' stands.
   - The registered counts were reproduced first (equal). The verifier's 118 equals the machine-run count here; with the replay's 2 the pooled count is 120, which gives the 2.834 a week that both report.
5. **(minor) The register lines of D10.2, D10.3 and D10.6 have no n.** Outcome: **accepted, fixed in RESULTS (D-D10-20).** The observation counts are given under Trial records. The register is append-only and was not edited.
