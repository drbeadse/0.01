# RESULTS_D7: batch D7, monitors and simulator calibration (research_V0.11)

PREREG.md SHA-256 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab (checked before the run and after it: unchanged). Code: b_D7.py (the registered run; SHA-256 36e91bd3d84552f1...), b_D7_report.py (this file). lib*.py not edited (hashes in the trial keys: lib.py 1bd103fe755d, lib_engine.py 0c0075eeccf5, lib_stats.py 369b25b70471). Runtime 8.1 min, one process (numba kernels; D7.4's engine runs one after another). No download. Run started 2026-12-17 13:18:20 UTC.

Section 21 of PREREG (D7.1-D7.4), deterministic entries (family `deterministic`, 2.9; section 14). Every number a decision rule reads comes from data before S3: D7.1 from CEX.IO quotes, Bitstamp and Binance minutes and the family equity of 2024-09-30..2025-12-08 (scales from the fit window 2024-09-30..2025-06-30); D7.2 from V7ns daily returns to 2025-12-08. S3 (2025-12-09..2026-12-09) is reported beside, descriptive and kill-only: D7.1's S3 calm hours, D7.2's full calendar 2025, and the windows of D7.4's four 2025 starts. One `vault_open` trial is counted for the batch (2.9). D7 produces no crash result, so the L.1 borderline set (coordinator decision in RESULTS_L.md) does not apply. Consequences are shadow defaults, labels or owner proposals only (2.12); nothing live changes.

**Fix round 1** (adversarial verifier, 7 minor findings; Verification log below), rendered 2026-12-22 00:58 UTC. Documentation only: no computation was rerun, so no number of the registered run changed, no verdict changed and no trial was added. The new text and the D7.1 robustness table are arithmetic on the registered rows of D7.json. Checked at rendering: PREREG.md SHA-256 2b8d6648194dc2bf... = out/prereg.sha256 (unchanged); b_D7.py 36e91bd3d845, b_D7_diag.py e8ccd4813a2e, D7.json a158a496089b and D7_1_diagnostics_posthoc.json 5a31d90595b0 are the registered files (asserted). b_D7_report.py was edited to add the fix-round text (SHA-256 now 49cd30da7ae9; the registered rendering was fb14412a364e). The edits are: the D7.1 verdict line, the S3-informed label of the calm-hour thresholds, the robustness table under the D7.1 decision, two sentences in the D7.1 reading, the history-uncertainty sentence under the D7.3 card, D-D7-R9 and the Verification log.

## Verdict

| arm | what | verdict (PREREG rule) | key numbers |
|---|---|---|---|
| D7.1 | multi-stream alarm control (continuous_learning-H12V) | failed: per-stream CUSUMs stay the planned budget | false alarms a year across the 5 streams (pre-S3 calm bootstrap): e-BH 475.40 vs CUSUM 570.07 (ok); median delays e-BH vs CUSUM: volatility doubling 11 h vs 9 h (worse by more than 20%); 2x spread 28 h vs 20 h (worse by more than 20%); 20 bp basis jump 1 h vs 1 h (ok). The benchmark's realized total exceeds the 6-page cap. S3 (kill-only): false alarms e-BH 392.81 vs CUSUM 473.58 a year; rule not met there. Neither arm keeps its own budget on the real streams: the benchmark realizes 114x its design total of 5 a year (95x the 6-page cap), e-BH 95x its nominal 5 a year (post-run diagnostic below). The fail holds under every reading checked (12 readings: the Gaussian and the bootstrap-calibrated benchmark, A = 1, 5 and 6, PREREG's rule and the source note's 6-page / 25% rule; met in 0); the 2x-spread condition alone decides it in every reading; the volatility condition is borderline (11 vs 9 h, one hour at hourly resolution; fix round 1). |
| D7.1-ref | reference arms (no decision) | ran | see the D7.1 tables (e-BH at 1 and 6 a year, e-Bonferroni, bootstrap-calibrated CUSUM) |
| D7.2 | walk-forward calibration of the simulator (goal_feasibility-H3) | passed: calibrated for goal cards | 8 PIT ranks (2018-2025, 2025 to 2025-12-08): KS p TWR 0.451, MaxDD 0.804 (bar > 0.10); ranks outside [0.025, 0.975]: TWR 1 [2018], MaxDD 1 [2023] (bar: at most 2 over both); widening TWR x1.05, MaxDD x1.17. Per-metric reading: calibrated |
| D7.2-ref | the goal_feasibility simulator's own setting (block 60, 10,000 paths) | ran (no decision) | KS p TWR 0.549, MaxDD 0.778; outside TWR 1, MaxDD 1; would be calibrated |
| D7.3 | drawdown-expectation card (sizing_risk_drawdown-H8V) | ran (output only, one counted run) | cap 1.0: P(drawdown >= 50% within 3 y) bootstrap 34.2% vs GBM 38.7% (-4.5 points: the card may show either; the bootstrap numbers are given); P(NAV below 50% of today within 3 y) 5.9% |
| D7.4 | small-account friction (gap_verify_added_direction_notes-H2) | ran (output only) | TWR gap 85 vs 10,000 USD, price-dependent minimum: mean -0.88 points, p10 -2.23 (32 starts as stated; 4 windows reach S3); pre-S3 28 windows: mean -0.86, p10 -1.96 |
| D7.4-ref | fixed 10 USD minimum (no decision) | ran | mean -0.56, p10 -1.56 (32); the source note's Q1: mean -0.55, p10 -1.57 |

## D7.1 continuous_learning-H12V: multi-stream alarm control

Hour grid 2024-09-30 00:00:00+00:00 to the last CEX.IO quote minute 2026-12-09 04:44:00+00:00. Calm hours (all four hourly streams defined, no L1 condition within 24 h): pre-S3 10,298 (fit window 6,483), S3 8,310. L1 hours: L1a 0, L1b 9, L1c 9; hours within 24 h of one 359. Tracking stream: v7z - V7ns daily returns 2014-01-01..2026-12-08 (share of exactly-zero differences 43.3%). Mean block (hours): pre-S3 240, S3 240, fit 240.

**S3-informed thresholds (2.3), calm-hour definition only (fix round 1).** The L1 thresholds that define the calm hours come from D3.4 and venue_counterparty_risk Q5: the 40 bp of L1a and the 50 bp of L1b are the venue-guard thresholds that PREREG 2.3 labels S3-informed (set from the 801-day quote file with the 2026-10-29/30 and 2026-11-21 episodes in view); the 25 bp of L1c comes from the same quote study and is labelled S3-informed here as well. In D7.1 they only decide which hours count as calm (359 hours within 24 h of an L1 hour are left out, against 18,608 calm hours kept over the whole grid). Through that exclusion they shape the fit-window scales and the bootstrap pools, but no decision threshold, design shift or pass bar uses them, and they are not judged as alarms here, so the sensitivity grid that 2.3 prescribes where these thresholds are themselves evaluated (B5.6, D3.2) is not run for D7.1.

**Design (outcome-free except the fit-window scale).** z = e / s, s the SD of e over the fit window's calm hours. CUSUM threshold h from the Brook-Evans chain for the design ARL0 (iid N(0, 1)); calibrated h (reference) from a 1,000-year bootstrap path of the fit-window calm hours.

| stream | sides | obs a year | scale s | design shift delta (SD) | k | capped | h (Gaussian) | h (calibrated, ref) | e-detector shifts |
|---|---|---|---|---|---|---|---|---|---|
| vol | one (up) | 8,766.00 | 0.5279 | 1.313 | 0.657 | no | 5.648 | 91.905 | 0.657, 1.313, 2.626 |
| spread | one (up) | 8,766.00 | 0.8054 | 0.861 | 0.430 | no | 8.238 | 3.313 | 0.430, 0.861, 1.721 |
| basis | two | 8,766.00 | 1.1449 | 17.469 | 3.686 | yes | 0.173 | 63.237 | 3.686, 7.371, 14.742 |
| tracking | two | 365.25 | 31.9651 | 1.000 | 0.500 | no | 4.761 | 15.910 | 0.500, 1.000, 2.000 |
| feed | two | 8,766.00 | 2.8787 | 1.000 | 0.500 | no | 7.922 | 68.076 | 0.500, 1.000, 2.000 |

e-BH / e-Bonferroni single-stream threshold K / alpha (log): A = 5/yr: 8,766, A = 1/yr: 43,830, A = 6/yr: 7,305. The tracking stream's M is multiplied by 24.

**Implementation check on iid N(0, 1) streams (outcome-free), false alarms a year (design: CUSUM 5; e-BH and e-Bonferroni at most A).**

| arm | cusum | cusum_cal | ebh_A5 | ebh_A1 | ebh_A6 | ebonf_A5 | ebonf_A1 | ebonf_A6 |
|---|---|---|---|---|---|---|---|---|
| iid | 4.877 | 75.416 | 0.579 | 0.130 | 0.690 | 0.579 | 0.130 | 0.688 |

**False alarms a year, 5,000 one-year bootstrap paths of the pre-S3 (decision) calm hours.**

| arm | total a year | alarm events a year | P(any alarm in a year) | vol | spread | basis | tracking | feed |
|---|---|---|---|---|---|---|---|---|
| cusum (benchmark) | 570.069 | 553.896 | 1.000 | 107.169 | 76.192 | 249.932 | 0.846 | 135.930 |
| cusum_cal | 183.957 | 183.951 | 1.000 | 0.593 | 181.551 | 0.850 | 0.038 | 0.924 |
| ebh_A5 (primary) | 475.399 | 455.749 | 1.000 | 78.312 | 77.363 | 203.856 | 0.846 | 115.022 |
| ebh_A1 | 399.473 | 385.308 | 1.000 | 66.058 | 65.312 | 172.374 | 0.846 | 94.883 |
| ebh_A6 | 489.779 | 468.746 | 1.000 | 82.167 | 78.701 | 210.557 | 0.846 | 117.507 |
| ebonf_A5 | 471.362 | 459.544 | 1.000 | 76.130 | 77.312 | 202.975 | 0.846 | 114.099 |
| ebonf_A1 | 399.293 | 389.271 | 1.000 | 65.962 | 65.306 | 172.354 | 0.846 | 94.824 |
| ebonf_A6 | 485.481 | 472.911 | 1.000 | 80.021 | 78.221 | 209.703 | 0.846 | 116.690 |

**False alarms a year, 5,000 one-year bootstrap paths of the S3 (kill-only, descriptive) calm hours.**

| arm | total a year | alarm events a year | P(any alarm in a year) | vol | spread | basis | tracking | feed |
|---|---|---|---|---|---|---|---|---|
| cusum (benchmark) | 473.580 | 460.800 | 1.000 | 96.148 | 135.680 | 191.175 | 0.001 | 50.576 |
| cusum_cal | 398.529 | 398.523 | 1.000 | 0.920 | 397.605 | 0.000 | 0.000 | 0.004 |
| ebh_A5 (primary) | 392.811 | 368.135 | 1.000 | 71.080 | 130.958 | 150.888 | 0.000 | 39.885 |
| ebh_A1 | 328.611 | 310.576 | 1.000 | 56.652 | 114.086 | 126.730 | 0.000 | 31.143 |
| ebh_A6 | 406.744 | 381.538 | 1.000 | 73.298 | 137.472 | 154.174 | 0.000 | 41.800 |
| ebonf_A5 | 389.519 | 375.511 | 1.000 | 69.849 | 129.889 | 150.832 | 0.000 | 38.949 |
| ebonf_A1 | 322.849 | 315.848 | 1.000 | 54.868 | 112.910 | 125.683 | 0.000 | 29.387 |
| ebonf_A6 | 400.455 | 387.021 | 1.000 | 70.459 | 135.997 | 154.011 | 0.000 | 39.989 |

**Delays (hours from the change start to the end of the alarm hour), 5,000 plants per change on pre-S3 (decision) calm bootstrap paths; detectors from zero at the change.**

| change | arm | median delay | share <= 24 h | share <= 72 h | detected within 336 h | p90 | confounded |
|---|---|---|---|---|---|---|---|
| volatility doubling | cusum | 9 | 0.828 | 0.990 | 0.999 | 39 | 10 of 5000 |
| volatility doubling | cusum_cal | inf | 0.000 | 0.040 | 0.116 | inf | 35 of 5000 |
| volatility doubling | ebh_A5 | 11 | 0.787 | 0.977 | 0.999 | 45 | 11 of 5000 |
| volatility doubling | ebh_A1 | 12 | 0.756 | 0.967 | 0.998 | 49 | 15 of 5000 |
| volatility doubling | ebh_A6 | 11 | 0.790 | 0.978 | 0.999 | 44 | 11 of 5000 |
| volatility doubling | ebonf_A5 | 11 | 0.787 | 0.977 | 0.999 | 45 | 12 of 5000 |
| volatility doubling | ebonf_A1 | 13 | 0.755 | 0.966 | 0.998 | 49 | 15 of 5000 |
| volatility doubling | ebonf_A6 | 11 | 0.789 | 0.977 | 0.999 | 44 | 11 of 5000 |
| 2x spread | cusum | 20 | 0.791 | 0.921 | 0.953 | 54 | 118 of 5000 |
| 2x spread | cusum_cal | 8 | 0.923 | 0.977 | 0.986 | 17 | 165 of 5000 |
| 2x spread | ebh_A5 | 28 | 0.243 | 0.894 | 0.935 | 78 | 142 of 5000 |
| 2x spread | ebh_A1 | 32 | 0.173 | 0.878 | 0.923 | 93 | 109 of 5000 |
| 2x spread | ebh_A6 | 27 | 0.263 | 0.896 | 0.936 | 77 | 133 of 5000 |
| 2x spread | ebonf_A5 | 28 | 0.236 | 0.894 | 0.935 | 78 | 141 of 5000 |
| 2x spread | ebonf_A1 | 33 | 0.171 | 0.876 | 0.922 | 93 | 110 of 5000 |
| 2x spread | ebonf_A6 | 27 | 0.255 | 0.896 | 0.936 | 77 | 132 of 5000 |
| 20 bp basis jump | cusum | 1 | 1.000 | 1.000 | 1.000 | 1 | 127 of 5000 |
| 20 bp basis jump | cusum_cal | 5 | 1.000 | 1.000 | 1.000 | 5 | 3 of 5000 |
| 20 bp basis jump | ebh_A5 | 1 | 1.000 | 1.000 | 1.000 | 1 | 80 of 5000 |
| 20 bp basis jump | ebh_A1 | 1 | 1.000 | 1.000 | 1.000 | 1 | 59 of 5000 |
| 20 bp basis jump | ebh_A6 | 1 | 1.000 | 1.000 | 1.000 | 1 | 85 of 5000 |
| 20 bp basis jump | ebonf_A5 | 1 | 1.000 | 1.000 | 1.000 | 1 | 80 of 5000 |
| 20 bp basis jump | ebonf_A1 | 1 | 1.000 | 1.000 | 1.000 | 1 | 59 of 5000 |
| 20 bp basis jump | ebonf_A6 | 1 | 1.000 | 1.000 | 1.000 | 1 | 85 of 5000 |

Basis jump by sign (median delay, h): cusum: +20 bp 1, -20 bp 1; ebh_A5: +20 bp 1, -20 bp 1.

**Delays (hours from the change start to the end of the alarm hour), 5,000 plants per change on S3 (kill-only, descriptive) calm bootstrap paths; detectors from zero at the change.**

| change | arm | median delay | share <= 24 h | share <= 72 h | detected within 336 h | p90 | confounded |
|---|---|---|---|---|---|---|---|
| volatility doubling | cusum | 8 | 0.840 | 0.991 | 0.999 | 34 | 14 of 5000 |
| volatility doubling | cusum_cal | inf | 0.000 | 0.039 | 0.105 | inf | 48 of 5000 |
| volatility doubling | ebh_A5 | 11 | 0.808 | 0.990 | 0.999 | 38 | 6 of 5000 |
| volatility doubling | ebh_A1 | 12 | 0.773 | 0.982 | 0.997 | 44 | 6 of 5000 |
| volatility doubling | ebh_A6 | 11 | 0.811 | 0.990 | 0.999 | 38 | 6 of 5000 |
| volatility doubling | ebonf_A5 | 11 | 0.808 | 0.990 | 0.999 | 39 | 6 of 5000 |
| volatility doubling | ebonf_A1 | 12 | 0.772 | 0.981 | 0.996 | 44 | 3 of 5000 |
| volatility doubling | ebonf_A6 | 11 | 0.810 | 0.990 | 0.999 | 38 | 6 of 5000 |
| 2x spread | cusum | 17 | 0.649 | 0.904 | 0.968 | 70 | 391 of 5000 |
| 2x spread | cusum_cal | 7 | 0.872 | 0.975 | 0.998 | 30 | 428 of 5000 |
| 2x spread | ebh_A5 | 24 | 0.504 | 0.866 | 0.959 | 87 | 411 of 5000 |
| 2x spread | ebh_A1 | 29 | 0.423 | 0.828 | 0.939 | 109 | 437 of 5000 |
| 2x spread | ebh_A6 | 24 | 0.512 | 0.868 | 0.962 | 87 | 420 of 5000 |
| 2x spread | ebonf_A5 | 24 | 0.504 | 0.865 | 0.958 | 88 | 409 of 5000 |
| 2x spread | ebonf_A1 | 30 | 0.419 | 0.823 | 0.939 | 113 | 433 of 5000 |
| 2x spread | ebonf_A6 | 24 | 0.511 | 0.866 | 0.961 | 88 | 410 of 5000 |
| 20 bp basis jump | cusum | 1 | 1.000 | 1.000 | 1.000 | 1 | 86 of 5000 |
| 20 bp basis jump | cusum_cal | 5 | 1.000 | 1.000 | 1.000 | 5 | 0 of 5000 |
| 20 bp basis jump | ebh_A5 | 1 | 1.000 | 1.000 | 1.000 | 1 | 33 of 5000 |
| 20 bp basis jump | ebh_A1 | 1 | 1.000 | 1.000 | 1.000 | 1 | 22 of 5000 |
| 20 bp basis jump | ebh_A6 | 1 | 1.000 | 1.000 | 1.000 | 1 | 34 of 5000 |
| 20 bp basis jump | ebonf_A5 | 1 | 1.000 | 1.000 | 1.000 | 1 | 33 of 5000 |
| 20 bp basis jump | ebonf_A1 | 1 | 1.000 | 1.000 | 1.000 | 1 | 22 of 5000 |
| 20 bp basis jump | ebonf_A6 | 1 | 1.000 | 1.000 | 1.000 | 1 | 34 of 5000 |

Basis jump by sign (median delay, h): cusum: +20 bp 1, -20 bp 1; ebh_A5: +20 bp 1, -20 bp 1.

**Decision (PREREG: adopt e-BH if its false alarms are <= the benchmark's and its delay is not worse by more than 20%).**

| condition | e-BH (A = 5) | CUSUM | met |
|---|---|---|---|
| false alarms a year | 475.399 | 570.069 | yes |
| median delay, volatility doubling (h) | 11 | 9 | no (ratio 1.22; bar 1.20) |
| median delay, 2x spread (h) | 28 | 20 | no (ratio 1.40; bar 1.20) |
| median delay, 20 bp basis jump (h) | 1 | 1 | yes (ratio 1.00; bar 1.20) |
| **rule** | | | **no** |

S3 (kill-only): false alarms e-BH 392.811 vs CUSUM 473.580; delays volatility doubling 11 vs 8 h; 2x spread 24 vs 17 h; 20 bp basis jump 1 vs 1 h; the rule is not met in S3.

**Robustness of the fail (fix round 1; arithmetic on the registered pre-S3 rows above, no new run, no new trial).** The benchmark as built does not meet its own PREREG specification on these streams (ARL0 = 1 year and at most 6 pages a year: it realizes 570.1 a year against a design of 5), so the registered decision compares two arms that are both about 100x over budget. The table re-reads the decision against the bootstrap-calibrated CUSUM (the reference arm closest to "ARL0 = 1 year" on these data, although it too realizes 184.0 a year, 181.6 of them on spread), at A = 1, 5 and 6, and under the source note's own rule (continuous_learning-H12V: total false pages <= 6 a year and every median delay within 25% of the benchmark). Delay cells are e-BH / benchmark median hours = ratio.

| benchmark | rule | e-BH level A | false alarms e-BH / bar | false-alarm condition | volatility doubling | 2x spread | 20 bp basis jump | met | fails on |
|---|---|---|---|---|---|---|---|---|---|
| Gaussian CUSUM (registered benchmark) | PREREG: false alarms <= the benchmark's, delays <= 1.20 x | 5 (primary) | 475.4 / 570.1 | yes | 11/9 = 1.22 (no) | 28/20 = 1.40 (no) | 1/1 = 1.00 (yes) | no | volatility doubling, 2x spread |
| Gaussian CUSUM (registered benchmark) | PREREG: false alarms <= the benchmark's, delays <= 1.20 x | 1 | 399.5 / 570.1 | yes | 12/9 = 1.33 (no) | 32/20 = 1.60 (no) | 1/1 = 1.00 (yes) | no | volatility doubling, 2x spread |
| Gaussian CUSUM (registered benchmark) | PREREG: false alarms <= the benchmark's, delays <= 1.20 x | 6 | 489.8 / 570.1 | yes | 11/9 = 1.22 (no) | 27/20 = 1.35 (no) | 1/1 = 1.00 (yes) | no | volatility doubling, 2x spread |
| Gaussian CUSUM (registered benchmark) | source note: false pages <= 6 a year, delays <= 1.25 x | 5 | 475.4 / 6.0 | no | 11/9 = 1.22 (yes) | 28/20 = 1.40 (no) | 1/1 = 1.00 (yes) | no | false alarms, 2x spread |
| Gaussian CUSUM (registered benchmark) | source note: false pages <= 6 a year, delays <= 1.25 x | 1 | 399.5 / 6.0 | no | 12/9 = 1.33 (no) | 32/20 = 1.60 (no) | 1/1 = 1.00 (yes) | no | false alarms, volatility doubling, 2x spread |
| Gaussian CUSUM (registered benchmark) | source note: false pages <= 6 a year, delays <= 1.25 x | 6 | 489.8 / 6.0 | no | 11/9 = 1.22 (yes) | 27/20 = 1.35 (no) | 1/1 = 1.00 (yes) | no | false alarms, 2x spread |
| bootstrap-calibrated CUSUM (D7.1-ref) | PREREG: false alarms <= the benchmark's, delays <= 1.20 x | 5 | 475.4 / 184.0 | no | 11/inf (yes) | 28/8 = 3.50 (no) | 1/5 = 0.20 (yes) | no | false alarms, 2x spread |
| bootstrap-calibrated CUSUM (D7.1-ref) | PREREG: false alarms <= the benchmark's, delays <= 1.20 x | 1 | 399.5 / 184.0 | no | 12/inf (yes) | 32/8 = 4.00 (no) | 1/5 = 0.20 (yes) | no | false alarms, 2x spread |
| bootstrap-calibrated CUSUM (D7.1-ref) | PREREG: false alarms <= the benchmark's, delays <= 1.20 x | 6 | 489.8 / 184.0 | no | 11/inf (yes) | 27/8 = 3.38 (no) | 1/5 = 0.20 (yes) | no | false alarms, 2x spread |
| bootstrap-calibrated CUSUM (D7.1-ref) | source note: false pages <= 6 a year, delays <= 1.25 x | 5 | 475.4 / 6.0 | no | 11/inf (yes) | 28/8 = 3.50 (no) | 1/5 = 0.20 (yes) | no | false alarms, 2x spread |
| bootstrap-calibrated CUSUM (D7.1-ref) | source note: false pages <= 6 a year, delays <= 1.25 x | 1 | 399.5 / 6.0 | no | 12/inf (yes) | 32/8 = 4.00 (no) | 1/5 = 0.20 (yes) | no | false alarms, 2x spread |
| bootstrap-calibrated CUSUM (D7.1-ref) | source note: false pages <= 6 a year, delays <= 1.25 x | 6 | 489.8 / 6.0 | no | 11/inf (yes) | 27/8 = 3.38 (no) | 1/5 = 0.20 (yes) | no | false alarms, 2x spread |

inf: the calibrated CUSUM's median volatility-doubling delay is infinite (it detects 11.6% of the doublings within 336 h), so any finite e-BH median meets that condition. "Pages" in the source note's rule are read as the total false alarms a year; alarm events (hours with at least one alarm) give the same answer (e-BH: A = 5 455.7, A = 1 385.3, A = 6 468.7 a year, all > 6).

**The D7.1 fail holds against the Gaussian benchmark, against the bootstrap-calibrated benchmark, at A = 1, 5 and 6, and under the source note's rule: met in 0 of 12 readings.** The 2x-spread condition alone decides the fail: it fails in every reading (registered: 28 vs 20 h, ratio 1.40 against 1.20). The volatility-doubling condition is borderline and is not needed for the verdict: 11 vs 9 h (ratio 1.22 against 1.20) is one hour at hourly resolution (10 h would have passed), it passes under the source note's 25% margin at A = 5 and 6, and it moves with Monte Carlo noise: the verifier's independent 2,000-plant run gave 12 vs 9 h with the registered absorption emulation and 11 vs 9 h without it, while its spread medians reproduced 28 vs 20 h exactly in every variant. Each arm's median is also taken over its own non-confounded plants, so the two medians are over slightly different plant sets (confounded plants, CUSUM / e-BH A = 5: volatility 10 / 11, spread 118 / 142, basis 127 / 80 of 5,000; D-D7-3 as registered).

**Alarms on the real hourly series (descriptive; zero start, restart after each alarm; real episodes included).** Pre-S3 1.19 years, S3 1.00 years.

| arm | a year pre-S3 | a year S3 | pre-S3 by stream | S3 by stream |
|---|---|---|---|---|
| cusum | 571.81 | 558.85 | vol 127, spread 92, basis 298, tracking 1, feed 163 | vol 117, spread 145, basis 235, tracking 0, feed 63 |
| cusum_cal | 188.08 | 425.13 | vol 1, spread 219, basis 2, tracking 0, feed 2 | vol 2, spread 416, basis 8, tracking 0, feed 0 |
| ebh_A5 | 477.76 | 476.02 | vol 93, spread 93, basis 244, tracking 1, feed 138 | vol 90, spread 143, basis 194, tracking 0, feed 50 |
| ebh_A1 | 402.19 | 403.17 | vol 79, spread 78, basis 207, tracking 1, feed 114 | vol 73, spread 123, basis 169, tracking 0, feed 39 |
| ebh_A6 | 492.88 | 491.99 | vol 98, spread 95, basis 252, tracking 1, feed 141 | vol 93, spread 149, basis 199, tracking 0, feed 52 |
| ebonf_A5 | 473.57 | 468.04 | vol 90, spread 93, basis 243, tracking 1, feed 137 | vol 88, spread 138, basis 194, tracking 0, feed 49 |
| ebonf_A1 | 402.19 | 395.19 | vol 79, spread 78, basis 207, tracking 1, feed 114 | vol 71, spread 120, basis 168, tracking 0, feed 37 |
| ebonf_A6 | 487.84 | 483.01 | vol 95, spread 94, basis 251, tracking 1, feed 140 | vol 90, spread 147, basis 198, tracking 0, feed 49 |

**Post-run descriptive diagnostic (b_D7_diag.py, registered as a counted variant; it changes no verdict, label or number above).** The standardized streams over the calm hours of each window. Gaussian iid reference: SD 1, autocorrelation 0, share |z| > 3 = 0.27%, > 4 = 0.0063%, excess kurtosis 0.

| window | stream | n | mean | SD | lag-1 ACF | sum ACF 1-24 | share abs z > 3 | > 4 | > 6 | max abs z | excess kurtosis |
|---|---|---|---|---|---|---|---|---|---|---|---|
| fit | vol | 6,483 | 0.011 | 1.000 | 0.792 | 8.71 | 0.57% | 0.06% | 0.00% | 4.8 | 0.5 |
| fit | spread | 6,483 | -0.141 | 1.000 | 0.924 | 18.39 | 1.88% | 1.56% | 1.34% | 8.2 | 51.6 |
| fit | basis | 6,483 | -0.043 | 1.000 | 0.199 | 1.47 | 0.37% | 0.22% | 0.09% | 65.6 | 2,854.9 |
| fit | tracking | 270 | -0.058 | 1.000 | -0.005 | -0.13 | 0.37% | 0.37% | 0.37% | 16.4 | 261.8 |
| fit | feed | 6,483 | 0.036 | 1.000 | 0.827 | 4.43 | 1.79% | 0.49% | 0.05% | 27.0 | 85.2 |
| held_out | vol | 3,815 | 0.039 | 0.959 | 0.741 | 7.70 | 0.39% | 0.05% | 0.00% | 4.4 | 0.4 |
| held_out | spread | 3,815 | 0.008 | 1.414 | 0.713 | 10.59 | 5.95% | 1.94% | 0.31% | 6.9 | 2.9 |
| held_out | basis | 3,815 | -0.105 | 2.658 | 0.322 | 1.69 | 12.29% | 6.76% | 1.83% | 65.7 | 148.7 |
| held_out | tracking | 158 | 0.019 | 0.143 | 0.406 | 0.31 | 0.00% | 0.00% | 0.00% | 1.5 | 81.3 |
| held_out | feed | 3,815 | 0.031 | 0.911 | 0.596 | 2.77 | 0.31% | 0.18% | 0.10% | 37.9 | 820.3 |
| pre_S3 | vol | 10,298 | 0.022 | 0.985 | 0.774 | 8.36 | 0.50% | 0.06% | 0.00% | 4.8 | 0.4 |
| pre_S3 | spread | 10,298 | -0.086 | 1.173 | 0.811 | 14.21 | 3.39% | 1.70% | 0.96% | 8.2 | 20.3 |
| pre_S3 | basis | 10,298 | -0.066 | 1.802 | 0.298 | 1.65 | 4.79% | 2.64% | 0.74% | 65.7 | 434.1 |
| pre_S3 | tracking | 428 | -0.030 | 0.799 | 0.002 | -0.07 | 0.23% | 0.23% | 0.23% | 16.4 | 409.2 |
| pre_S3 | feed | 10,298 | 0.034 | 0.968 | 0.751 | 3.88 | 1.24% | 0.38% | 0.07% | 37.9 | 299.4 |
| S3 | vol | 8,310 | -0.016 | 1.077 | 0.754 | 8.30 | 0.79% | 0.13% | 0.00% | 5.5 | 0.6 |
| S3 | spread | 8,310 | 0.033 | 1.292 | 0.554 | 6.25 | 3.62% | 1.29% | 0.24% | 7.2 | 3.4 |
| S3 | basis | 8,310 | -0.006 | 1.631 | 0.206 | 1.71 | 6.34% | 1.89% | 0.32% | 26.6 | 14.9 |
| S3 | tracking | 346 | -0.011 | 0.173 | 0.018 | 0.03 | 0.29% | 0.00% | 0.00% | 3.1 | 308.6 |
| S3 | feed | 8,310 | 0.034 | 0.571 | 0.911 | 6.45 | 0.08% | 0.00% | 0.00% | 3.7 | 3.8 |

**Reading (written after the run; descriptive, it changes nothing above).** The PREREG rule fails on the delays: e-BH is slower than the benchmark by 22% for a volatility doubling and by 40% for a 2x spread, and equal for the basis jump. The rule also fails in S3. The larger finding is that neither arm is usable as designed. Both thresholds assume iid Gaussian standardized inputs: the CUSUM through its Brook-Evans design, the e-detector through its likelihood-ratio bound. On these streams the trailing-median baseline and a constant fit-window scale leave strong autocorrelation (lag-1 ACF about 0.75-0.92 for vol, spread and feed) and very heavy tails (basis, feed, spread). The spread and basis scales also widened after the fit window. The implementation check on iid data reproduces both designs, and the alarm counts on the real series match the bootstrap. The inflation therefore comes from the streams, not from the code. The per-stream bootstrap-calibrated CUSUM (continuous_learning-R6, reference) held its budget out of window for vol, basis, tracking and feed, but not for spread (about 180 a year pre-S3 and 400 in S3 against 1). Its volatility threshold then detected almost no doublings within 14 days. A monitor design for V0.11 therefore needs a standardization that removes the persistence (for example a forecast-based scale with an intraday profile) and thresholds recalibrated on the bot's own recent series before either layer can keep a page budget. This is a proposal for the V0.11 design, not a tested rule. Per 2.12, no variant of D7.1 is retried in V0.11.

**Added to the reading in fix round 1 (verification findings 3 and 5; descriptive, changes nothing above).** (a) "The same budget" (D-D7-R1, A = 5) is the same nominal budget, not the same effective false-alarm rate. On the iid N(0, 1) check the CUSUM realizes 4.88 a year (its design 5) while e-BH at A = 5 realizes 0.58 a year, about 8x fewer (at A = 6: 0.69): the e-detector's bound is conservative. Part of e-BH's longer delays therefore follows by construction from its lower effective false-alarm rate. A comparison at equal realized rates was not registered and is not run here (its level would be chosen after the outcome was seen). (b) The tracking stream does nothing by construction: a design defect of D-D7-R2. The EWMA (lambda 0.94) tracking-error variance decays geometrically through runs of exactly-zero v7z - V7ns differences (43.3% of days), so the first non-zero difference after a run gives a very large z. The fit-window SD of z is therefore 31.97, and the stream standardized by it is near zero almost always, with rare spikes (fit window: excess kurtosis 261.8, max |z| 16.4). It gives 0.85 alarms a year pre-S3 (bootstrap; the same for every e-BH arm) and 0.00 in S3. No change is planted on it, so no delay and no verdict depends on it and no rerun is needed, but it is useless as a monitor input. Any V0.11 monitor of the family tracking error must avoid this, for example with a floor on sigma or a scale estimated on non-zero days only (compare the winsorized EWMA of continuous_learning-H10V).

## D7.2 goal_feasibility-H3: walk-forward calibration of the simulator

V7ns daily returns (85 USD, cex0, batch L's benchmark days) from 2014-01-02. Per Y: stationary bootstrap of the returns to Y-12-31 only (Politis-White block, floor 10; 5,000 paths) over the next year's days; PIT of the realized TWR and MaxDD.

| Y | next year | train days | test days (last) | block | real TWR | sim TWR 2.5% / 50% / 97.5% | PIT TWR | real MaxDD | sim MaxDD 2.5% / 50% / 97.5% | PIT MaxDD |
|---|---|---|---|---|---|---|---|---|---|---|
| 2017 | 2018 | 1,460 | 365 (2018-12-31) | 10.0 | -38.2% | -30.9% / 106.5% / 626.2% | 0.014 | -56.3% | -58.1% / -33.6% / -18.5% | 0.033 |
| 2018 | 2019 | 1,825 | 365 (2019-12-31) | 10.0 | 78.8% | -41.4% / 62.3% / 462.6% | 0.567 | -48.7% | -62.6% / -36.9% / -19.8% | 0.181 |
| 2019 | 2020 | 2,190 | 366 (2020-12-31) | 10.0 | 255.5% | -42.2% / 67.0% / 450.7% | 0.899 | -46.9% | -62.9% / -36.5% / -19.8% | 0.210 |
| 2020 | 2021 | 2,556 | 365 (2021-12-31) | 10.0 | 71.5% | -41.3% / 86.1% / 543.9% | 0.443 | -36.5% | -63.9% / -36.1% / -18.7% | 0.489 |
| 2021 | 2022 | 2,921 | 365 (2022-12-31) | 10.0 | 13.1% | -39.3% / 81.8% / 525.1% | 0.201 | -22.4% | -63.8% / -35.9% / -18.7% | 0.921 |
| 2022 | 2023 | 3,286 | 365 (2023-12-31) | 10.0 | 99.0% | -42.2% / 73.3% / 464.5% | 0.589 | -15.2% | -63.1% / -35.5% / -18.2% | 0.995 |
| 2023 | 2024 | 3,651 | 366 (2024-12-31) | 10.0 | 97.1% | -38.1% / 74.0% / 470.7% | 0.590 | -24.3% | -61.1% / -33.5% / -17.1% | 0.810 |
| 2024 | 2025 | 4,017 | 342 (2025-12-08) | 10.0 | -6.1% | -35.1% / 71.6% / 429.8% | 0.115 | -25.7% | -58.9% / -31.5% / -15.9% | 0.710 |
| 2024 | 2025 (full calendar, S3 overlap, reported) | 4,017 | 365 (2025-12-31) | 10.0 | -5.9% | -34.8% / 77.7% / 444.4% | 0.115 | -25.7% | -59.6% / -32.6% / -16.7% | 0.745 |

| rank set | ranks | KS p TWR | KS p MaxDD | outside TWR | outside MaxDD | calibrated (pooled, primary) | calibrated (per metric) | widening TWR | widening MaxDD |
|---|---|---|---|---|---|---|---|---|---|
| primary: 2018-2025, 2025 to 2025-12-08 | 8 | 0.451 | 0.804 | 1 [2018] | 1 [2023] | yes | yes | 1.05 | 1.17 |
| 2018-2024 only | 7 | 0.607 | 0.740 | 1 [2018] | 1 [2023] | yes | yes | 1.05 | 1.17 |
| with full calendar 2025 (S3, kill-only) | 8 | 0.451 | 0.636 | 1 [2018] | 1 [2023] | yes | yes | 1.05 | 1.17 |
| reference: block 60 days, 10,000 paths | 8 | 0.549 | 0.778 | 1 [2018] | 1 [2023] | yes | yes | 1.03 | 1.22 |

Widening = the factor by which the simulated 2.5-97.5% band's half-width around its median must grow to cover the farthest miss (1 = no miss). With 8 ranks the KS test has little power (goal_feasibility-H3: "a fail is informative and a pass is not").

**Reading (written after the run; descriptive).** The rule is met: KS p 0.451 for TWR and 0.804 for MaxDD, and 2 misses (2018 TWR low, 2023 MaxDD shallow). It is met on the 7-rank set, with the full calendar 2025, and with the goal_feasibility block of 60 days. But with 8 ranks a pass is weak evidence. The MaxDD PITs since 2022 (0.92, 0.995, 0.81, 0.71) all lie in the upper half: the realized drawdowns of the last four years were shallower than the simulator expected from the more volatile earlier history. For the goal card this suggests that the bootstrap drawdown bands are conservative in the recent regime, not too narrow.

Reference rows (block 60 days, 10,000 paths):

| next year | PIT TWR | PIT MaxDD |
|---|---|---|
| 2018 | 0.017 | 0.046 |
| 2019 | 0.574 | 0.194 |
| 2020 | 0.853 | 0.309 |
| 2021 | 0.465 | 0.536 |
| 2022 | 0.252 | 0.950 |
| 2023 | 0.611 | 0.996 |
| 2024 | 0.598 | 0.827 |
| 2025 | 0.146 | 0.716 |

## D7.3 sizing_risk_drawdown-H8V: drawdown-expectation card

V7ns daily returns 2014-01-02..2025-12-08 (4,359 days, 85 USD, cex0); cap c = c x V7ns's exposure, the rest in cash at 0%. Stationary bootstrap (Politis-White block 10.0 days, floor 10; 5,000 paths of 6 years, the same paths for every cap). In brackets: Monte Carlo 95% intervals (they do not include the uncertainty of the 12-year history; the S1-only and S2-only rows below show that). GBM: daily log returns N(mu - s^2/2, s^2) at the stream's measured mean and SD (simulated, daily monitoring; closed form, continuous monitoring).

| cap | annual mean | annual SD | Sharpe | log drift a year |
|---|---|---|---|---|
| 1 | 68.1% | 53.4% | 1.28 | 53.9% |
| 0.75 | 51.1% | 40.0% | 1.28 | 43.1% |
| 0.5 | 34.1% | 26.7% | 1.28 | 30.5% |

**P(peak-to-trough drawdown >= d within T).**

| cap | level | T | bootstrap [95% MC] | GBM simulated | GBM closed form | S1-only bootstrap | S2-only bootstrap |
|---|---|---|---|---|---|---|---|
| 1 | 30% | 1 y | 56.0% [54.6%, 57.4%] | 67.6% | n/a | 67.9% | 18.9% |
| 1 | 30% | 3 y | 94.0% [93.3%, 94.6%] | 97.0% | n/a | 97.5% | 56.1% |
| 1 | 30% | 6 y | 99.6% [99.4%, 99.7%] | 99.8% | n/a | 99.9% | 82.8% |
| 1 | 50% | 1 y | 9.3% [8.5%, 10.2%] | 11.3% | n/a | 14.9% | 0.4% |
| 1 | 50% | 3 y | 34.2% [32.9%, 35.5%] | 38.7% | n/a | 45.9% | 4.2% |
| 1 | 50% | 6 y | 59.3% [58.0%, 60.7%] | 64.0% | n/a | 73.8% | 10.8% |
| 1 | 65% | 1 y | 0.7% [0.5%, 1.0%] | 1.2% | n/a | 2.0% | 0.0% |
| 1 | 65% | 3 y | 6.5% [5.8%, 7.2%] | 7.8% | n/a | 10.6% | 0.2% |
| 1 | 65% | 6 y | 15.1% [14.1%, 16.1%] | 17.5% | n/a | 22.8% | 0.8% |
| 0.75 | 30% | 1 y | 30.5% [29.3%, 31.8%] | 36.3% | n/a | 40.7% | 4.9% |
| 0.75 | 30% | 3 y | 72.6% [71.4%, 73.9%] | 78.2% | n/a | 83.1% | 23.1% |
| 0.75 | 30% | 6 y | 93.4% [92.6%, 94.0%] | 95.7% | n/a | 97.6% | 43.9% |
| 0.75 | 50% | 1 y | 1.7% [1.4%, 2.1%] | 2.5% | n/a | 3.3% | 0.0% |
| 0.75 | 50% | 3 y | 9.4% [8.7%, 10.3%] | 12.3% | n/a | 14.8% | 0.5% |
| 0.75 | 50% | 6 y | 21.0% [19.9%, 22.1%] | 25.7% | n/a | 30.7% | 1.7% |
| 0.75 | 65% | 1 y | 0.0% [0.0%, 0.1%] | 0.0% | n/a | 0.2% | 0.0% |
| 0.75 | 65% | 3 y | 0.7% [0.5%, 0.9%] | 1.3% | n/a | 1.7% | 0.0% |
| 0.75 | 65% | 6 y | 2.2% [1.8%, 2.6%] | 3.7% | n/a | 4.5% | 0.1% |
| 0.5 | 30% | 1 y | 5.9% [5.3%, 6.6%] | 7.9% | n/a | 9.9% | 0.2% |
| 0.5 | 30% | 3 y | 23.8% [22.7%, 25.0%] | 29.6% | n/a | 33.0% | 2.6% |
| 0.5 | 30% | 6 y | 44.4% [43.0%, 45.7%] | 52.8% | n/a | 58.1% | 6.8% |
| 0.5 | 50% | 1 y | 0.0% [0.0%, 0.1%] | 0.0% | n/a | 0.1% | 0.0% |
| 0.5 | 50% | 3 y | 0.5% [0.4%, 0.8%] | 1.1% | n/a | 1.2% | 0.0% |
| 0.5 | 50% | 6 y | 1.6% [1.3%, 1.9%] | 3.1% | n/a | 3.3% | 0.0% |
| 0.5 | 65% | 1 y | 0.0% [0.0%, 0.1%] | 0.0% | n/a | 0.0% | 0.0% |
| 0.5 | 65% | 3 y | 0.0% [0.0%, 0.1%] | 0.0% | n/a | 0.0% | 0.0% |
| 0.5 | 65% | 6 y | 0.0% [0.0%, 0.1%] | 0.2% | n/a | 0.1% | 0.0% |

**P(NAV ever below x of today's value within T).**

| cap | level | T | bootstrap [95% MC] | GBM simulated | GBM closed form | S1-only bootstrap | S2-only bootstrap |
|---|---|---|---|---|---|---|---|
| 1 | 70% | 1 y | 17.8% [16.8%, 18.9%] | 20.8% | 21.1% | 22.1% | 5.8% |
| 1 | 70% | 3 y | 22.4% [21.2%, 23.6%] | 24.7% | 25.3% | 26.1% | 8.6% |
| 1 | 70% | 6 y | 22.9% [21.8%, 24.1%] | 25.3% | 25.9% | 26.6% | 9.2% |
| 1 | 50% | 1 y | 3.3% [2.9%, 3.9%] | 3.2% | 3.8% | 4.8% | 0.1% |
| 1 | 50% | 3 y | 5.9% [5.3%, 6.6%] | 6.3% | 6.7% | 7.4% | 0.8% |
| 1 | 50% | 6 y | 6.2% [5.6%, 6.9%] | 6.9% | 7.2% | 7.8% | 0.9% |
| 1 | 35% | 1 y | 0.2% [0.1%, 0.4%] | 0.3% | 0.5% | 0.8% | 0.0% |
| 1 | 35% | 3 y | 1.3% [1.0%, 1.6%] | 1.2% | 1.6% | 2.1% | 0.1% |
| 1 | 35% | 6 y | 1.5% [1.2%, 1.9%] | 1.5% | 1.8% | 2.4% | 0.1% |
| 0.75 | 70% | 1 y | 9.6% [8.9%, 10.5%] | 10.0% | 10.9% | 11.6% | 1.5% |
| 0.75 | 70% | 3 y | 13.0% [12.1%, 13.9%] | 13.2% | 14.2% | 14.5% | 3.2% |
| 0.75 | 70% | 6 y | 13.2% [12.3%, 14.2%] | 13.8% | 14.6% | 14.9% | 3.5% |
| 0.75 | 50% | 1 y | 0.6% [0.4%, 0.8%] | 0.7% | 0.9% | 1.2% | 0.0% |
| 0.75 | 50% | 3 y | 1.6% [1.3%, 2.0%] | 1.7% | 2.1% | 2.6% | 0.1% |
| 0.75 | 50% | 6 y | 1.8% [1.4%, 2.2%] | 2.0% | 2.4% | 2.8% | 0.2% |
| 0.75 | 35% | 1 y | 0.0% [0.0%, 0.1%] | 0.0% | 0.0% | 0.1% | 0.0% |
| 0.75 | 35% | 3 y | 0.2% [0.1%, 0.3%] | 0.3% | 0.3% | 0.3% | 0.0% |
| 0.75 | 35% | 6 y | 0.2% [0.1%, 0.4%] | 0.4% | 0.3% | 0.4% | 0.0% |
| 0.5 | 70% | 1 y | 1.9% [1.6%, 2.4%] | 2.1% | 2.6% | 2.8% | 0.0% |
| 0.5 | 70% | 3 y | 3.5% [3.0%, 4.0%] | 3.8% | 4.5% | 4.4% | 0.5% |
| 0.5 | 70% | 6 y | 3.7% [3.2%, 4.2%] | 4.0% | 4.7% | 4.6% | 0.6% |
| 0.5 | 50% | 1 y | 0.0% [0.0%, 0.1%] | 0.0% | 0.0% | 0.1% | 0.0% |
| 0.5 | 50% | 3 y | 0.1% [0.1%, 0.3%] | 0.2% | 0.2% | 0.2% | 0.0% |
| 0.5 | 50% | 6 y | 0.2% [0.1%, 0.3%] | 0.3% | 0.3% | 0.3% | 0.0% |
| 0.5 | 35% | 1 y | 0.0% [0.0%, 0.1%] | 0.0% | 0.0% | 0.0% | 0.0% |
| 0.5 | 35% | 3 y | 0.0% [0.0%, 0.1%] | 0.0% | 0.0% | 0.0% | 0.0% |
| 0.5 | 35% | 6 y | 0.0% [0.0%, 0.1%] | 0.0% | 0.0% | 0.0% | 0.0% |

GBM closed form, ever (infinite horizon): cap 1: below 70% 25.9%, below 50% 7.3%, below 35% 1.9%; cap 0.75: below 70% 14.7%, below 50% 2.4%, below 35% 0.4%; cap 0.5: below 70% 4.7%, below 50% 0.3%, below 35% 0.0%.

S1-only block 10.0 days, S2-only block 10.0 days. Note rule (sizing_risk_drawdown-H8V): bootstrap P(>= 50% drawdown within 3 y) at cap 1.0 = 34.2%, GBM 38.7%, difference -4.5 points -> within 10 points.

**The owner's card in its two-number form (sizing_risk_drawdown-R4), from the bootstrap:**

| cap | P(NAV ever below 50% of today, 3 y) | P(some drawdown >= 50%, 3 y) | P(NAV below 50%, 6 y) | P(some drawdown >= 50%, 6 y) |
|---|---|---|---|---|
| 1 | 5.9% | 34.2% | 6.2% | 59.3% |
| 0.75 | 1.6% | 9.4% | 1.8% | 21.0% |
| 0.5 | 0.1% | 0.5% | 0.2% | 1.6% |

These are in-sample resamples of 2014-2025 V7ns history (grade P, descriptive), not a forecast.

**History uncertainty dominates (fix round 1, verification finding 7).** The bracketed intervals are Monte Carlo (Wilson) intervals, not the bootstrap intervals over the 12-year history that the source note asks for; they leave out the uncertainty of the history itself, which is far larger. At cap 1, P(some drawdown >= 50% within 3 y) is 34.2% [32.9%, 35.5%] from the whole history, but 45.9% from S1 alone and 4.2% from S2 alone. A card that shows one number should show the S1-only / S2-only range beside it.

## D7.4 gap_verify_added_direction_notes-H2: small-account friction

V7ns (cex0, range bid on, short 0, no interest) from each quarterly start, 1-year windows, at 85 and 10,000 USD. Gap = TWR(85) - TWR(10,000) in points. Primary: the price-dependent minimum max(10 USD, 0.00026 BTC x price) at both sizes; reference: the fixed 10 USD minimum.

| summary | rule | n | mean | p10 | median | p90 | share < 0 | min | max |
|---|---|---|---|---|---|---|---|---|---|
| 32 starts as stated (4 reach S3) | price | 32 | -0.88 | -2.23 | -0.50 | 0.34 | 75% | -4.51 | 1.05 |
| 28 pre-S3 windows | price | 28 | -0.86 | -1.96 | -0.50 | 0.40 | 75% | -4.51 | 1.05 |
| 32 starts as stated (4 reach S3) | fixed | 32 | -0.56 | -1.56 | -0.42 | 0.36 | 72% | -3.15 | 1.05 |
| 28 pre-S3 windows | fixed | 28 | -0.62 | -1.58 | -0.49 | 0.40 | 71% | -3.15 | 1.05 |

Source note's Q1 (10 USD minimum, 32 quarterly starts 2018-2025 (gap_verify_added_direction_notes.md Q1)): mean -0.55, median -0.42, p10 -1.57, p90 0.37, worse in 72% of starts. Note rule (mean below -1 point -> subtract it from the no-deposit planning rows): 32 starts no, pre-S3 28 no.

| start | reaches S3 | TWR 85 (price) | TWR 10,000 (price) | gap (price) | orders 85 / 10,000 (price) | gap (fixed 10 USD) |
|---|---|---|---|---|---|---|
| 2018-01-01 | no | -44.53% | -43.83% | -0.70 | 47 / 70 | -0.70 |
| 2018-04-01 | no | -19.91% | -19.40% | -0.51 | 35 / 50 | -0.51 |
| 2018-07-01 | no | 80.40% | 82.70% | -2.30 | 35 / 48 | -2.30 |
| 2018-10-01 | no | 44.37% | 45.76% | -1.39 | 40 / 50 | -1.39 |
| 2019-01-01 | no | 72.51% | 74.08% | -1.57 | 28 / 41 | -1.57 |
| 2019-04-01 | no | 35.42% | 36.37% | -0.96 | 39 / 56 | -0.96 |
| 2019-07-01 | no | -24.83% | -24.34% | -0.49 | 43 / 62 | -0.49 |
| 2019-10-01 | no | 17.97% | 18.86% | -0.89 | 36 / 53 | -0.89 |
| 2020-01-01 | no | 256.60% | 255.55% | 1.05 | 28 / 39 | 1.05 |
| 2020-04-01 | no | 652.87% | 657.13% | -4.26 | 52 / 59 | -3.15 |
| 2020-07-01 | no | 323.18% | 324.99% | -1.82 | 63 / 73 | -1.29 |
| 2020-10-01 | no | 361.65% | 366.15% | -4.51 | 67 / 80 | 0.36 |
| 2021-01-01 | no | 68.04% | 69.63% | -1.59 | 65 / 92 | -1.59 |
| 2021-04-01 | no | 6.54% | 6.86% | -0.32 | 41 / 61 | -0.32 |
| 2021-07-01 | no | 55.71% | 57.03% | -1.32 | 41 / 57 | -1.32 |
| 2021-10-01 | no | 23.96% | 25.46% | -1.51 | 38 / 50 | -1.51 |
| 2022-01-01 | no | 10.42% | 11.43% | -1.01 | 42 / 51 | -1.01 |
| 2022-04-01 | no | 38.74% | 39.21% | -0.46 | 44 / 56 | -0.46 |
| 2022-07-01 | no | 33.34% | 33.71% | -0.37 | 32 / 45 | -0.37 |
| 2022-10-01 | no | 19.67% | 19.17% | 0.50 | 34 / 44 | 0.50 |
| 2023-01-01 | no | 98.56% | 98.21% | 0.35 | 27 / 37 | 0.35 |
| 2023-04-01 | no | 98.78% | 98.15% | 0.63 | 36 / 40 | 0.63 |
| 2023-07-01 | no | 87.71% | 87.51% | 0.20 | 48 / 53 | 0.20 |
| 2023-10-01 | no | 97.64% | 97.61% | 0.03 | 55 / 61 | 0.03 |
| 2024-01-01 | no | 87.86% | 87.83% | 0.02 | 55 / 61 | 0.02 |
| 2024-04-01 | no | 21.05% | 21.26% | -0.21 | 48 / 56 | -0.21 |
| 2024-07-01 | no | 52.36% | 52.85% | -0.49 | 36 / 42 | -0.49 |
| 2024-10-01 | no | 72.66% | 72.73% | -0.07 | 27 / 30 | -0.07 |
| 2025-01-01 | yes | -8.02% | -6.04% | -1.98 | 64 / 70 | -0.20 |
| 2025-04-01 | yes | 4.98% | 7.24% | -2.26 | 74 / 76 | -0.22 |
| 2025-07-01 | yes | -9.33% | -9.22% | -0.11 | 72 / 73 | -0.11 |
| 2025-10-01 | yes | -0.99% | -1.05% | 0.07 | 72 / 76 | 0.22 |

## Deviations (2.14) and choices PREREG leaves open

All choices below were fixed in the b_D7.py docstring before the registered run; none was changed after an outcome was seen. Readings that depart from, or add to, the literal PREREG text:

- **D-D7-R1 (D7.1, e-BH level).** PREREG names "e-detectors with e-BH (error-over-patience control)" without a level. The primary level is the benchmark's own design total (5 false alarms a year: 5 streams x 1/ARL0), so both arms promise the same budget; 1 and 6 a year (the page cap) are reported. The Dandapanthula-Ramdas paper could not be read from this machine (arxiv.org is not an allowed host), so the multi-stream algorithm is this reading: per-stream mixture e-CUSUMs, e-BH over the current values every hour, a flagged stream restarts.
- **D-D7-R2 (D7.1, feed and tracking streams).** PREREG lists the streams and sources but not their statistics: feed = Bitstamp against USD-adjusted Binance, tracking = v7z - V7ns daily returns (batch L's family equity), EWMA tracking-error standardized; both carry no planted change and a generic 1-SD design shift.
- **D-D7-R3 (D7.1, plants on bootstrap paths).** "Block-bootstrapped calm periods with planted ..." is read as planting into the bootstrap paths (D3.4 planted on the real series). The baseline's absorption of a lasting change is emulated on the path (D-D7-3). Delay ties are resolved at hourly resolution, so a 1-hour against a 2-hour median is a 100% difference.
- **D-D7-R4 (D7.2, 2025 and the miss count).** 2025's year is cut at 2025-12-08 for the decision (342 days); the full calendar 2025 is reported, kill-only. "No more than two ranks outside [0.025, 0.975]" is read over both metrics together (the stricter reading); the per-metric reading is reported. The bootstrap follows 2.8 (Politis-White block, floor 10, 5,000 draws), since the entry names no other; the goal_feasibility simulator's own block 60 is a counted reference.
- **D-D7-R5 (D7.3, caps).** "Exposure caps 1.0 / 0.75 / 0.5 of V7ns" is read as a fixed fraction of V7ns's exposure (r_c = c r, cash at 0%), Derivation 3's fraction c; the x levels of "P(NAV ever below x)" are Derivation 3's 0.70, 0.50 and 0.35.
- **D-D7-R6 (D7.4, S3 windows).** The 32 stated starts include 2025's four, whose 1-year windows reach S3 (section 14: results on S3 are reported as kill-only); both the 32-window and the 28 pre-S3-window figures are given. Both sizes use the price-dependent minimum ("the engine with the price-dependent minimum hook").
- **D-D7-R7 (counting).** Three counted reference trials (D7.1-ref, D7.2-ref, D7.4-ref, kind `variant`) were added beside the four entries, so every reported variant is in the register.
- **D-D7-R8 (post-run diagnostic).** After the registered run, b_D7_diag.py computed descriptive statistics of the D7.1 standardized streams (autocorrelation, tails) to explain why both arms miss their budgets. It was registered before it ran as a counted variant (D7.1-diag). It reads the same data and changes no verdict, label or number of the run.
- **D-D7-R9 (fix round 1, documentation only).** The adversarial verifier's 7 minor findings were answered by text and by a table that re-reads the registered D7.1 rows (Verification log). No computation on data was rerun and no trial was added: every added number is read from the registered D7.json and D7_1_diagnostics_posthoc.json (both asserted unchanged at rendering). The re-readings cannot change a verdict: the registered D7.1 rule had already failed, and none of the re-readings meets its rule. Two design points of the registered run are now named as defects or limits, not fixed: the tracking stream's collapsing EWMA scale (D-D7-R2) and the unequal effective false-alarm rates behind the equal nominal budget (D-D7-R1). The S3-informed label of the L1 calm-hour thresholds (2.3) was missing and is added.

The full text of the choices (b_D7.py docstring):

```
D7.1 (D-D7-1) STREAMS. Hourly UTC grid from 2024-09-30 00:00 to the last CEX.IO quote minute (lib.cex_quotes, Bitstamp minutes
  lib.minutes, Binance BTCUSDT minutes lib.binance_minutes, which end 2026-11-30). Five streams, each value summarising the minutes of
  its hour (known at the hour's end):
    vol      x = 0.5 log(sum of squared 1-minute log returns of the Bitstamp closes in the hour), at least 30 finite returns; one-sided
             upward; planted change: volatility doubling (x + log 2).
    spread   x = mean over the hour of log(max(CEX.IO half-spread, 1e-7)) (crossed minutes dropped, at least 30); one-sided upward;
             planted change: 2x spread (x + log 2). (As D3.4.)
    basis    y = hourly median (at least 30 minutes) of g_bs = (CEX.IO mid / Bitstamp close - 1) x 1e4 bp; two-sided; planted change:
             a 20 bp basis jump (y +- 20 bp, sign alternating over the plants). (As D3.4.)
    feed     y = hourly median (at least 30) of (Bitstamp close / adjusted Binance close - 1) x 1e4 bp, Binance adjusted by the trailing
             24-hour median (hours i-24..i-1, at least 6) of the hourly median ratio Bitstamp/Binance (D3's adjustment): the decision
             feed against an independent venue; two-sided; no planted change (false alarms only).
    tracking the daily return difference d_t = r(v7z) - r(V7ns) of batch L's benchmark days (85 USD, cex0; hashes checked against
             out/bench.sha256): the shadow family v7z against its V7ns twin ("family equity"); z_t = d_t / sigma_{t-1}, sigma the
             EWMA (lambda 0.94) tracking-error SD from 2014; placed on the hour that starts at D+1 00:00 (the engine close of day D is
             known then), NaN on the other hours; two-sided; no planted change.
  Hourly streams (vol, spread, basis, feed): e = x - (trailing median of the previous 168 hourly values, at least 84) (D3.4's baseline).
  Tracking: e = z (no baseline; the standardized difference has a null mean near 0). Scale s_k = SD of e_k over the calm hours (days for
  tracking) of the CEX.IO fit window 2024-09-30..2025-06-30 (2.3); z_k = e_k / s_k. Calm hour: the four hourly e defined and no L1
  condition of venue_counterparty_risk Q5 within 24 h before or after (D3.4's definition: L1a a minute with staleness >= 15 min and
  |g_bs| >= 40 bp; L1b hourly median gap beyond 50 bp against Bitstamp and adjusted Binance with the same sign; L1c hourly median spread
  > 25 bp in each of >= 3 consecutive hours). Windows (section 14): every number a decision reads comes from pre-S3 calm hours
  (2024-09-30..2025-12-08); S3 calm hours (2025-12-09..2026-12-09) are reported beside, descriptive and kill-only.
D7.1 (D-D7-2) DETECTORS. Design ARL0 = 1 year per stream: 8,766 observations for the hourly streams, 365.25 for the daily tracking
  stream. Design shift delta_k in SD units: log 2 / s_k (vol, spread), 20 / s_basis (basis), 1 (feed, tracking: no planted change, a
  generic 1-SD design). Benchmark (PREREG's "per-stream CUSUMs, ARL0 = 1 year, at most 6 pages a year"): per stream a Gaussian CUSUM
  C = max(0, C + z - k) with k = delta/2 (capped as in D3.4 when delta/2 admits no 1-year design: k <= isf(2/ARL) one-sided, isf(2/(2 ARL))
  per side), threshold h from the Brook-Evans Markov chain so that the iid N(0, 1) ARL0 is the design (two-sided streams: each side at
  2 x the design, the union about 1 year); 5 streams x 1 a year = 5 design pages a year (<= the 6-page cap). e-detectors
  (Shin-Ramdas-Rinaldo): per stream the mixture e-CUSUM over the design shifts {D/2, D, 2D} (D = 2k, weights 1/3; the recursion
  L <- max(L, 0) + d z - d^2/2 per shift), M = mean of exp(L) over the shifts; two-sided streams M = (M_up + M_down)/2. The tracking
  stream's M is multiplied by 24 (it updates once in 24 hours, so 24 M is an e-detector in hourly time). e-BH (Wang-Ramdas) at every
  hour over the K = 5 current M values at the error-over-patience level alpha = A / 8,766 per hour: the r* streams with the largest M
  alarm, r* = the largest r with M_(r) >= K / (alpha r). PRIMARY A = 5 a year, the benchmark's own design total (sum of 1/ARL0 over the
  streams), so both arms promise the same budget. Every alarm restarts that stream's detector (both arms); a missing value holds the
  state. The algorithm of Dandapanthula-Ramdas (arXiv 2501.04130) could not be read from this machine; this is the reading of "e-detectors
  with e-BH" implemented here. Reported beside (no decision; one counted reference trial, D7.1-ref): e-BH at A = 1 and 6 a year;
  e-Bonferroni (a stream alarms iff its M >= K / alpha) at A = 1, 5, 6; and the benchmark with bootstrap-calibrated thresholds
  (continuous_learning-R6: h per stream set by bisection so that a 1,000-year stationary-bootstrap path of the fit-window calm hours has
  1 alarm a year). An outcome-free check runs every arm on iid N(0, 1) streams (reported).
D7.1 (D-D7-3) EVALUATION. False alarms: 5,000 stationary-bootstrap paths of 8,766 hours (1 year) drawn jointly (one index per hour
  carries all five streams) from the pre-S3 calm hours; mean block = max(Politis-White of each hourly z over the calm hours, 240 h =
  2.8's 10-day floor); seed 20261917. False alarms a year across streams = all stream alarms / 5,000 (alarm events, hours with >= 1
  alarm, reported beside). Delays: 5,000 plants per planted change, each on its own stationary-bootstrap path of 504 calm hours (same
  block; one generator seeded 20261917 + 10 for the three changes in turn, + 20 for S3; the calibration path + 3, the iid check + 4 and
  + 5, the S3 false alarms + 1); the change starts at hour 168 on its stream: z' = z + delta from hour 168 on, minus the drift of
  the trailing-168-hour median that the shift causes (the median of the shifted window minus that of the unshifted one, computed on the
  path), so the baseline absorbs a lasting change as it does on the real series; every detector of both arms starts from zero at hour
  168 on all five streams; delay = the end of the first hour in which the planted stream alarms - the change start, within 336 hours
  (none = not detected, infinite). A plant whose unplanted path (same zero start) alarms on that stream at or before the planted alarm is
  confounded and left out (count reported). Median delay per planted change over the plants (infinite counts). Decision (as written):
  adopt e-BH iff its false alarms a year <= the benchmark's AND, for each of the 3 planted changes, its median delay <= 1.2 x the
  benchmark's. S3 kill-only: the same false alarms and delays on S3 calm hours; a pass that fails there is reported and blocks the
  proposal until reviewed. Also reported: per-stream realized ARL0, the benchmark's realized total against the 6-page cap, both arms'
  alarm counts on the real hourly series (pre-S3 and S3). Consequence of a pass: the e-BH layer as a shadow default and an owner
  proposal (2.12).
D7.2 (D-D7-4). Series: V7ns daily returns from batch L's benchmark days (85 USD, cex0, hash checked), first return 2014-01-02. For
  Y = 2017..2024: a stationary bootstrap (2.8: mean block = Politis-White of the training returns, floor 10 days; 5,000 paths; seed
  20261918 + Y) of the returns 2014-01-02..Y-12-31 only, path length = the number of return days of year Y+1; simulated TWR = prod(1 + r)
  - 1, MaxDD = the deepest drawdown of the path from a start value of 1. Realized: V7ns in year Y+1. PIT = (#sim < real + 0.5 #sim =
  real) / 5,000, for TWR and for MaxDD. 2025 (S3 overlap): its year is cut at 2025-12-08, the end of S2, with a 342-day simulated
  horizon, so no S3 day enters the decision; the full calendar 2025 (to 2025-12-31, 23 S3 days) is reported beside, kill-only.
  Decision (as written, the stricter reading): KS p > 0.10 (exact two-sided KS of the 8 PITs against U(0, 1)) for TWR and for MaxDD,
  AND at most 2 ranks outside [0.025, 0.975] counted over both metrics together (16 ranks) -> "calibrated for goal cards"; the
  per-metric reading (<= 2 of 8 per metric) is reported beside. Otherwise the card's bands are widened by the observed misses: per metric
  the factor by which the simulated 2.5-97.5% band's half-width around the median must grow to cover each miss; the largest is the
  widening. Reported beside (no decision; one counted reference trial, D7.2-ref): the goal_feasibility simulator's own setting (fixed
  mean block 60 days, 10,000 paths, goal_feasibility.md), the 7 ranks 2018-2024 and the 8 ranks with the full calendar 2025.
D7.3 (D-D7-5). V7ns daily returns 2014-01-02..2025-12-08 (85 USD, cex0). Exposure cap c of V7ns (c in 1.0, 0.75, 0.5) = c x V7ns's
  exposure with the rest in cash at 0% (no_rf), daily rebalanced: r_c = c r (Derivation 3's fraction c; B4.1's "fixed 0.75 x V7ns").
  Stationary bootstrap (Politis-White block of r, floor 10; 5,000 paths of 2,192 days = 6 years; seed 20261919; the same paths for
  every cap). Per path: NAV from 1; P(peak-to-trough drawdown >= 30, 50, 65% within 1, 3, 6 years = 365, 1,096, 2,192 days, the start
  value counting as a peak) and P(NAV ever below x of today's value within 1, 3, 6 years), x in 0.70, 0.50, 0.35 (Derivation 3's
  depths). GBM at the stream's measured daily mean and SD (log returns N(mu - s^2/2, s^2), 5,000 paths, seed 20261920) beside, with the
  closed-form first-passage probability (within T and ever). MC 95% Wilson intervals; the same probabilities from S1-only and S2-only
  bootstraps as a history-stability check. Output only; the note's rule (bootstrap P(>= 50% drawdown within 3 years) at cap 1.0 more
  than 10 points from GBM -> the card uses the bootstrap numbers) is reported.
D7.4 (D-D7-6). lib_engine.run (V7ns: short 0, no interest, range bid on, cex0) from each of 32 quarterly starts 2018-01-01..2025-10-01,
  at 85 and at 10,000 USD, both with the price-dependent minimum max(10 USD, 0.00026 BTC x price) (min_rule 'price'); TWR of the 1-year
  window [start, start + 1 year - 1 day] = value at its last day / starting capital - 1; gap = TWR(85) - TWR(10,000) in points. Output:
  mean and 10th percentile (numpy linear) of the gap, with median, p90 and share negative. The windows of the 4 starts in 2025 reach
  S3 (section 14: S3 results are reported as kill-only): the output is given for all 32 starts as stated and for the 28 windows that end
  before S3 (starts 2018-01-01..2024-10-01). Reference (no decision; one counted reference trial, D7.4-ref): the same with the fixed
  10 USD minimum at both sizes (min_rule 'fixed', the source note's Q1 setting: mean -0.55 points over 32 starts).
COMMON (D-D7-7). D7.1, D7.2 (full-2025 rank) and D7.4 (2025 windows) read S3, so one vault_open trial is counted for the batch (2.9).
REGISTER STATUS (D-D7-8). D7.1 passed iff its decision holds; D7.2 passed iff "calibrated"; D7.3 and D7.4 'ran' with note "output only";
  the reference trials 'ran'. Every consequence is a shadow default or an owner proposal (2.12, section 14).
```

## Verification log

Fix round 1 (adversarial verifier of D7; 7 findings, all minor). Each finding and its outcome. No finding changed a number of the registered run or a verdict; nothing was rerun (D-D7-R9).

| # | severity | finding | outcome |
|---|---|---|---|
| 1 | minor | D7.1: the Gaussian Brook-Evans benchmark does not meet its own PREREG specification on the real streams (ARL0 = 1 year, at most 6 pages a year), so the decision compares two arms that are both about 100x over budget; RESULTS said the benchmark exceeds the cap but not that the fail holds under every reading. | Fixed: robustness table and a bold sentence under the D7.1 decision, and a clause in the verdict line. The fail holds in all 12 readings: against the calibrated CUSUM e-BH fails the false-alarm condition (475.4 > 184.0) and the spread delay (28/8 = 3.50); at A = 1 it fails on delays (volatility 12/9 = 1.33, spread 32/20 = 1.60), at A = 6 too (volatility 11/9 = 1.22, spread 27/20 = 1.35); under the source note's rule it fails on pages (475.4 > 6) and spread (28/20 = 1.40 > 1.25). The verifier's numbers are reproduced exactly from D7.json. |
| 2 | minor | D7.1: the volatility-doubling delay condition is borderline (11 vs 9 h, ratio 1.22 against 1.20) and moves with Monte Carlo noise; the two arms' medians are over different plant sets (each arm drops its own confounded plants). | Fixed (text): the D7.1 decision now states that the 2x-spread condition alone decides the fail (it fails in every reading, asserted when the report is rendered) and that the volatility condition is borderline, quotes the verifier's independent 12 vs 9 h and 11 vs 9 h as theirs, and gives the confounded-plant counts per arm. No rerun: the verdict does not depend on the volatility condition. |
| 3 | minor | D7.1: "the same budget" (D-D7-R1, A = 5) is not an equal effective false-alarm rate: on iid data e-BH at A = 5 is about 8x more conservative than the CUSUM, which by construction explains part of its longer delays. | Fixed: sentence (a) added to the D7.1 reading (iid: CUSUM 4.88 a year vs e-BH A = 5 0.58; the verifier's independent check 4.86 vs 0.63). A comparison at equal realized rates is not run (it would set a level after the outcome was seen). |
| 4 | minor | D7.1: the L1 thresholds that define the calm hours (40 bp, 50 bp, 25 bp from D3.4 and venue_counterparty_risk Q5) are S3-informed under PREREG 2.3, and RESULTS_D7 did not say so. | Fixed: an "S3-informed thresholds (2.3), calm-hour definition only" paragraph at the top of D7.1. The 25 bp of L1c, which 2.3 does not name, is labelled S3-informed too because it comes from the same quote study. They affect only which hours count as calm (359 hours left out); no decision threshold uses them. |
| 5 | minor | D7.1: the tracking stream does nothing by construction: the EWMA tracking-error SD collapses during runs of exactly-zero v7z - V7ns differences, z explodes, and the fit-window scale is huge. | Fixed (text): sentence (b) added to the D7.1 reading. It names this as a design defect of D-D7-R2 that any V0.11 monitor of the family tracking error must avoid (a floor on sigma or a scale on non-zero days only). The mechanism was confirmed in b_D7.py (the variance recursion decays by 0.94 a day on zero days). Numbers: zero days 43.3%, scale 31.97, 0.85 alarms a year pre-S3 and 0.00 in S3. No rerun: no change is planted on the stream. |
| 6 | minor | D7.2: the primary uses the PREREG 2.8 block (Politis-White, floor 10), while the goal cards' simulator uses block 60, and the 8-rank set includes 2025 cut at 2025-12-08 although PREREG says "2025 is reported"; both are disclosed in D-D7-R4 and every alternative reading also passes. | No change needed (the verifier asks for none): D-D7-R4 and the rank-set table already give the block-60 reference (KS p 0.549 / 0.778), the 2018-2024 ranks (0.607 / 0.740) and the full calendar 2025 (0.451 / 0.636); all are calibrated, and the D7.2 reading already says that with 8 ranks a pass is weak evidence. The "calibrated" label stands. |
| 7 | minor | D7.3: the source note asks for bootstrap intervals; the brackets are Monte Carlo Wilson intervals that leave out the uncertainty of the 12-year history (disclosed, with S1-only and S2-only rows beside). | No change needed. The optional addition was made: a 'History uncertainty dominates' sentence under the owner's card (cap 1, 3 y, drawdown >= 50%: 34.2% pooled vs 45.9% S1-only and 4.2% S2-only). |

## Trial records (2.9)

out/trials.jsonl (written through trials.Trials as research_V0.06/r_v006.py::count_vault). Batch D7 registered:

| kind | family | name | status | key (first 16) | note |
|---|---|---|---|---|---|
| test | deterministic | D7.1 continuous_learning-H12V: multi-stream alarm control: e-detectors with e-BH vs per-stream CUSUMs (batch D7) | registered | 7964ed7fd06858bb |  |
| variant | deterministic | D7.1-ref continuous_learning-H12V: reference arms: e-BH at 1 and 6 a year, e-Bonferroni, bootstrap-calibrated CUSUM (reported, no decision) (batch D7) | registered | 5b25ee244707ad79 | reference arm, reported, no decision |
| test | deterministic | D7.2 goal_feasibility-H3: walk-forward calibration of the simulator (batch D7) | registered | 3f1f1da7a0942e22 |  |
| variant | deterministic | D7.2-ref goal_feasibility-H3: reference: the goal_feasibility simulator's own block 60 days, 10,000 paths (reported, no decision) (batch D7) | registered | 6032d059da28344f | reference arm, reported, no decision |
| test | deterministic | D7.3 sizing_risk_drawdown-H8V: drawdown-expectation card (output only) (batch D7) | registered | 50e63399b7086676 |  |
| test | deterministic | D7.4 gap_verify_added_direction_notes-H2: small-account friction (output only) (batch D7) | registered | 5fecefc6843ac488 |  |
| variant | deterministic | D7.4-ref gap_verify_added_direction_notes-H2: reference: fixed 10 USD minimum at both sizes (reported, no decision) (batch D7) | registered | 5d0826c92bc2a457 | reference arm, reported, no decision |
| vault_open | vault_2025 | vault opened: research_V0.11 D7 | ran | vault_open|resea |  |
| test | deterministic | D7.1 continuous_learning-H12V: multi-stream alarm control: e-detectors with e-BH vs per-stream CUSUMs (batch D7) | ran | 7964ed7fd06858bb |  |
| test | deterministic | D7.1 continuous_learning-H12V: multi-stream alarm control: e-detectors with e-BH vs per-stream CUSUMs (batch D7) | failed | 7964ed7fd06858bb | false alarms a year: e-BH 475.399 vs CUSUM 570.069; median delays (h) e-BH/CUSUM vol_x2 11.0/9.0; spread_x2 28.0/20.0; basis_20bp 1.0/1.0 |
| variant | deterministic | D7.1-ref continuous_learning-H12V: reference arms: e-BH at 1 and 6 a year, e-Bonferroni, bootstrap-calibrated CUSUM (reported, no decision) (batch D7) | ran | 5b25ee244707ad79 | reference arms, reported, no decision |
| test | deterministic | D7.2 goal_feasibility-H3: walk-forward calibration of the simulator (batch D7) | ran | 3f1f1da7a0942e22 |  |
| test | deterministic | D7.2 goal_feasibility-H3: walk-forward calibration of the simulator (batch D7) | passed | 3f1f1da7a0942e22 | KS p TWR 0.451, MaxDD 0.804; ranks outside [0.025, 0.975]: TWR 1, MaxDD 1 |
| variant | deterministic | D7.2-ref goal_feasibility-H3: reference: the goal_feasibility simulator's own block 60 days, 10,000 paths (reported, no decision) (batch D7) | ran | 6032d059da28344f | reference (block 60 days, 10,000 paths), reported, no decision |
| test | deterministic | D7.3 sizing_risk_drawdown-H8V: drawdown-expectation card (output only) (batch D7) | ran | 50e63399b7086676 | output only (one counted run): the drawdown-expectation card |
| test | deterministic | D7.4 gap_verify_added_direction_notes-H2: small-account friction (output only) (batch D7) | ran | 5fecefc6843ac488 | output only: TWR gap 85 vs 10,000 USD mean -0.882 pts, p10 -2.230 (32 starts; pre-S3 28: mean -0.856, p10 -1.961) |
| variant | deterministic | D7.4-ref gap_verify_added_direction_notes-H2: reference: fixed 10 USD minimum at both sizes (reported, no decision) (batch D7) | ran | 5d0826c92bc2a457 | reference (fixed 10 USD minimum), reported, no decision |
| variant | deterministic | D7.1-diag continuous_learning-H12V: post-run descriptive diagnostic of the stream statistics (batch D7) | registered | 9853004967ae11d3 | post-run descriptive diagnostic, no decision, no label change |
| variant | deterministic | D7.1-diag continuous_learning-H12V: post-run descriptive diagnostic of the stream statistics (batch D7) | ran | 9853004967ae11d3 | post-run descriptive diagnostic, no decision |

Keys: D7.1 7964ed7fd06858bbf08fa89b2436925b643912d1efa075718bce4e269744b0a5, D7.1-ref 5b25ee244707ad79e9f472071574c6e61c99eb8b2ec4969a3439ae52af9ac1bd, D7.2 3f1f1da7a0942e2238adc7a3ec7b7b2ded9f087c8b9612daf0dcc84006816ba6, D7.2-ref 6032d059da28344f0e17c686a6e9e21e17703e0487468029872aa551bb7a57a9, D7.3 50e63399b70866762c9320b09ebe1e6cec7cf4f9625efa31635be2a91c602870, D7.4 5fecefc6843ac4884309890fbeb175bc394c5e055ee6b60db89bffe5f5b722cc, D7.4-ref 5d0826c92bc2a4576beac2555152d1bc1d67d96b0a78b64f317517c4990aec83.

Fix round 1 added no trial: it reran nothing and read no data; every added number comes from the registered D7.json and D7_1_diagnostics_posthoc.json (D-D7-R9).

## Files

- research_V0.11/b_D7.py (the registered run), b_D7_diag.py (post-run descriptive diagnostic of the D7.1 streams, a counted variant), b_D7_report.py (this file; edited in fix round 1 to add the fix-round text and the D7.1 robustness table)
- out/D7/D7.json (all numbers), out/D7/D7_1_diagnostics_posthoc.json, out/D7/run_log.txt, out/D7/RESULTS_D7.md
- inputs read: batch L's benchmark pickles cache/bench_V7ns_85_cex0_2014-01-01.pkl and cache/bench_v7z_85_cex0_2014-01-01.pkl (hashes checked against out/bench.sha256), the read-only store (Bitstamp minutes, alt_day Binance and CEX.IO), the engine inputs of batch L (cache/I.pkl, F.pkl, trips.pkl)
