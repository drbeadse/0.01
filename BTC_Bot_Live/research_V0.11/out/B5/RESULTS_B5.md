# RESULTS_B5: batch B5, execution fidelity on CEX.IO quotes (research_V0.11)

PREREG.md SHA-256 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab (checked unchanged before the run; out/prereg.sha256). Run 2026-12-16 (one registered run on real data; code developed on synthetic series with a throw-away register, 2.13). Code: research_V0.11/b5_execution.py, b5_report.py (lib*.py of batch L unchanged). Runtime 1.4 min, at most 2 worker processes.

**Fix round 1** (2026-12-16, after the adversarial verifier; see the Verification log at the end): B5.1 was rerun after a bug fix in its D_nf arms (D-B5-13: the registered run simulated the D_nf limit as the 15-minute repricing chase, not the PREREG's static join-the-touch limit). PREREG 2.14: all five B5.1 arms were rerun and registered as counted variant trials (2.9); the policy arm's numbers are unchanged (checked equal to the registered run). B5.2-B5.6 were not rerun (code paths and inputs unchanged); their numbers are the registered run's. Two report-only corrections: D-B5-14 (oss_bots_architecture-H6 column (c)) and D-B5-15 (B5.2 fit-window scoring span). PREREG.md SHA-256 checked unchanged before the fix run (2b8d6648194dc2bf...). Fix-run runtime 0.2 min. Report re-rendered from the fix run's results on 2026-12-16 22:03 UTC (H6 reading: the share of minutes on which the 1-tick rule is looser than the current 1 bp rule added; no rerun, no new trial).

Family F-EXEC (12 arms; 17 counted trials with the 5 fix-round reruns of B5.1). Primary family test: holm (D6.2). Program error rates printed beside every family verdict (D6.4): FDR 0.000, FWER 0.000 under the gate as written; verdicts stand: yes; descriptive-only: no.

## Verdicts

| arm | hypothesis | label (power table, L.11) | own rule | Holm-adjusted p (F-EXEC) | verdict | consequence |
|---|---|---|---|---|---|---|
| B5.1-policy | execution_small-H1 | descriptive-shadow (a priori, 2.12) (power 0.079) | not met | 0.0012 | fail | maker-first chase (h4) stays; g* reported |
| B5.1-Dnf-W5 | execution_small-H9V (merged) | descriptive-shadow (a priori, 2.12) (power 0.193) | not testable | n/a | fail | H1 uses the constant D_nf |
| B5.1-Dnf-W15 | execution_small-H9V (merged) | descriptive-shadow (a priori, 2.12) (power 0.193) | not testable | n/a | fail | H1 uses the constant D_nf |
| B5.1-Dnf-W60 | execution_small-H9V (merged) | descriptive-shadow (a priori, 2.12) (power 0.193) | not testable | n/a | fail | H1 uses the constant D_nf |
| B5.1-Dnf-W240 | execution_small-H9V (merged) | descriptive-shadow (a priori, 2.12) (power 0.193) | not testable | n/a | fail | H1 uses the constant D_nf |
| B5.2 | execution_small-H2 | descriptive-shadow (power 0.480) | not met | n/a | fail | the conservative quote-crossing rule stays |
| B5.3 | execution_small-H3 | powered (power 1.000) | pooled (a)/(b) = 1.026 -> no haircut needed | 1.0000 | no haircut needed | no haircut needed: the minute trade-through rule stays (out/B5/B5_3_haircut.json) |
| B5.4 | microstructure_orderflow-H4 | descriptive-shadow (power 0.082) | no pre-set branch applies | 1.0000 | descriptive: no pre-set branch applies | no pre-set branch applies |
| B5.5-AR | microstructure_orderflow-H6 | powered (power 0.989) | not met | 1.0000 | fail | flat 2 bp stays, CEX.IO distribution as the stress |
| B5.5-CS | microstructure_orderflow-H6 | powered (power 0.989) | not met | 1.0000 | fail | flat 2 bp stays, CEX.IO distribution as the stress |
| B5.6-guard | venue_counterparty_risk-H2 | descriptive-shadow (a priori, 2.12) (power 0.006) | not testable | n/a | not testable before S3 | not testable before S3; live use stays a design choice of the venue-alarm ladder, "untested before S3" |
| B5.6-basis_window | venue_counterparty_risk-H2 | descriptive-shadow (a priori, 2.12) (power 0.006) | not met | 0.9870 | fail | recorded; untested-before-S3 label for live use |

F-EXEC Holm over the arms with a decision-test p (6 of 12; B5.2 is a calibration without a p; untestable D_nf arms and an untestable guard have none). D6.4 program FDR beside this family verdict: 0.000 (gate as written), tighter gate not applied.

| arm | raw p | definition |
|---|---|---|
| B5.1-policy | 0.0002 | second-smallest over R1-R3 of the one-sided p of H0 mean(immediate - h4) >= +1 bp, events before 2025-07-01 |
| B5.1-Dnf-W5 | n/a | one-sided p of H0 mean(|e_const| - |e_model|) <= 0, held-out non-fill events |
| B5.1-Dnf-W15 | n/a | one-sided p of H0 mean(|e_const| - |e_model|) <= 0, held-out non-fill events |
| B5.1-Dnf-W60 | n/a | one-sided p of H0 mean(|e_const| - |e_model|) <= 0, held-out non-fill events |
| B5.1-Dnf-W240 | n/a | one-sided p of H0 mean(|e_const| - |e_model|) <= 0, held-out non-fill events |
| B5.3 | 1.0000 | one-sided p of H0 pooled ratio <= 2 (log scale, day-block) |
| B5.4 | 0.6420 | two-sided p of mean drift(1 h) = 0 |
| B5.5-AR | 1.0000 | larger over fit / held of the p of H0 rho <= 0.5 |
| B5.5-CS | 1.0000 | larger over fit / held of the p of H0 rho <= 0.5 |
| B5.6-guard | n/a | one-sided p of H0 mean improvement <= 0 (pre-S3 buys) |
| B5.6-basis_window | 0.1974 | one-sided p of H0 mean improvement <= 0 (pre-S3 buys) |

## Data and events

- Events: 155 target-change days of the frozen engine's V7ns (batch L's benchmark days frame, hash checked), 2016-01-01..2026-12-08: {'fit': 139, 'S3': 11, 'held': 5}. The events of research V0.04 (66, 2022-01-05..2026-11-21 by engine day, i.e. V0.04's 2022-01-06..2026-11-22 order times) are reproduced exactly by the frozen engine (66 target changes, first 2022-01-05, last 2026-11-21); the first 39 are labelled seen.
- **Timing finding.** The frozen engine trades row D's target at the first 5-minute bar of day D (D 00:05 UTC; checked on the engine ledger). app/execlearn.events_from_v7 (used by research V0.04 and by the bot's daily execution study) places each order at D + 1 day + 5 min, one day after the engine's trade. B5 uses the engine's time (PREREG 2.2); the V0.04 timing is reported below as a descriptive reproduction. This is a bot-code issue for the V0.11 work, not changed here (app/ is not edited).
- CEX.IO quotes 2024-09-30 04:45..2026-12-09 04:44 (no internal holes); Bitstamp minutes complete 2015-12-01..2026-12-09; Binance minutes to 2026-11-30 (34 gaps). Composite reference = median of Bitstamp, Binance (USD-adjusted by the rolling 60-minute median ratio) and the CEX.IO mid.
- **CEX.IO trade prints: not run (data unavailable).** trade.cex.io refused the requests of lib.dl's client with HTTP 403 from its front end (batch L's smoke test fetched the first page of 2024-10-01 earlier the same day; that page is the only one cached). No workaround was taken and no other source was substituted (PREREG 2.1). Not run: B5.1's upper print bound, B5.3's (b') print arm, and patents_formal-H14V's prints-per-hour liquidity measure. B5.1's lower print bound needs only quotes and ran.

## B5.1 execution_small-H1: immediate collared execution vs the maker-first chase at 0/0 fees

Validation: the chase copy equals app/execlearn.simulate (snapshot) under the strict rule on all 310 event-policy pairs (max abs diff 0.00e+00 bp); day-block bootstrap helper vs lib_stats.cluster_boot: SE 1.110 vs 1.091 bp.
Decided on the raw simulations (B5.3: no haircut needed).

Mean shortfall vs the decision price (bp; positive = cost), immediate - h4 with day-block CIs:

| window | rule | n | immediate | h4 | h1 | imm - h4 | 90% CI | 95% CI | imm - h1 | P_fill(h4) | h4 fill leg (mean / contrib.) | h4 non-fill leg (mean / contrib.) | g* (bp) [90% CI] | p (H0 diff >= +1) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fit | R1 | 139 | 1.87 | 2.71 | 2.74 | -0.84 | [-2.96, 0.96] | [-3.36, 1.30] | -0.87 | 1.000 | 2.71 / 2.71 | n/a / 0.00 | 0.84 [-1.03, 2.88] | 0.0718 |
| fit | R2 | 139 | 1.87 | 8.55 | 8.58 | -6.68 | [-9.58, -3.93] | [-10.12, -3.48] | -6.72 | 1.000 | 8.55 / 8.55 | n/a / 0.00 | 6.68 [3.89, 9.63] | 0.0002 |
| fit | R3 | 139 | 1.87 | 10.04 | 10.02 | -8.18 | [-11.34, -5.29] | [-12.05, -4.80] | -8.16 | 1.000 | 10.04 / 10.04 | 1.61 / 0.00 | 8.18 [5.32, 11.33] | < 0.0002 |
| fit | LPB | 10 | 0.65 | 0.03 | 0.03 | 0.62 | [-0.36, 2.22] | [-0.55, 2.41] | 0.62 | 1.000 | n/a / n/a | n/a / n/a | -0.62 [-2.22, 0.36] | 0.3514 |
| held | R1 | 5 | 0.95 | -0.95 | -0.95 | 1.90 | [0.01, 4.47] | [0.01, 4.87] | 1.90 | 1.000 | -0.95 / -0.95 | n/a / 0.00 | -1.90 [-4.47, -0.01] | 0.7368 |
| held | R2 | 5 | 0.95 | 3.10 | 3.10 | -2.15 | [-10.26, 3.79] | [-11.74, 4.47] | -2.15 | 1.000 | 3.10 / 3.10 | n/a / 0.00 | 2.15 [-3.79, 10.26] | 0.2348 |
| held | R3 | 5 | 0.95 | 2.48 | 2.51 | -1.53 | [-5.29, 2.23] | [-5.45, 2.38] | -1.56 | 1.000 | 2.48 / 2.48 | n/a / 0.00 | 1.53 [-2.14, 5.29] | 0.1366 |
| held | LPB | 5 | 0.64 | -1.26 | -1.26 | 1.90 | [0.01, 4.47] | [0.01, 4.87] | 1.90 | 1.000 | n/a / n/a | n/a / n/a | -1.90 [-4.47, -0.01] | 0.7352 |
| S3 | R1 | 11 | 1.46 | 0.91 | 0.91 | 0.56 | [-4.51, 4.11] | [-5.38, 4.41] | 0.56 | 1.000 | 0.91 / 0.91 | n/a / 0.00 | -0.56 [-4.11, 4.59] | 0.3720 |
| S3 | R2 | 11 | 1.46 | 2.20 | 2.20 | -0.74 | [-5.63, 3.25] | [-6.59, 3.71] | -0.74 | 1.000 | 2.20 / 2.20 | n/a / 0.00 | 0.74 [-3.27, 5.66] | 0.2448 |
| S3 | R3 | 11 | 1.46 | 2.16 | 2.17 | -0.70 | [-5.48, 2.73] | [-6.19, 3.10] | -0.71 | 1.000 | 2.16 / 2.16 | n/a / 0.00 | 0.70 [-2.67, 5.56] | 0.2514 |
| S3 | LPB | 11 | 0.74 | 0.84 | 0.84 | -0.10 | [-3.49, 2.96] | [-4.19, 3.48] | -0.10 | 1.000 | n/a / n/a | n/a / n/a | 0.10 [-2.86, 3.56] | 0.2756 |
| slice | R1 | 1 | 3.77 | -3.77 | -3.77 | 7.53 | [n/a, n/a] | [n/a, n/a] | 7.53 | 1.000 | -3.77 / -3.77 | n/a / 0.00 | -7.53 n/a | n/a |
| slice | R2 | 1 | 3.77 | -3.77 | -3.77 | 7.53 | [n/a, n/a] | [n/a, n/a] | 7.53 | 1.000 | -3.77 / -3.77 | n/a / 0.00 | -7.53 n/a | n/a |
| slice | R3 | 1 | 3.77 | -3.91 | -3.91 | 7.68 | [n/a, n/a] | [n/a, n/a] | 7.68 | 1.000 | -3.91 / -3.91 | n/a / 0.00 | -7.68 n/a | n/a |
| slice | LPB | 1 | 1.37 | -6.16 | -6.16 | 7.54 | [n/a, n/a] | [n/a, n/a] | 7.54 | 1.000 | n/a / n/a | n/a / n/a | -7.54 n/a | n/a |
| fit_unseen | R1 | 100 | 1.75 | 2.72 | 2.77 | -0.98 | [-3.49, 1.24] | [-3.99, 1.57] | -1.02 | 1.000 | 2.72 / 2.72 | n/a / 0.00 | 0.98 [-1.23, 3.45] | 0.0880 |
| fit_unseen | R2 | 100 | 1.75 | 9.61 | 9.65 | -7.86 | [-11.77, -4.31] | [-12.47, -3.70] | -7.90 | 1.000 | 9.61 / 9.61 | n/a / 0.00 | 7.86 [4.38, 11.71] | 0.0002 |
| fit_unseen | R3 | 100 | 1.75 | 10.70 | 10.67 | -8.96 | [-12.56, -5.77] | [-13.25, -5.33] | -8.93 | 1.000 | 10.71 / 10.70 | 1.75 / 0.00 | 8.96 [5.75, 12.47] | < 0.0002 |
| fit_unseen | LPB | 10 | 0.65 | 0.03 | 0.03 | 0.62 | [-0.36, 2.22] | [-0.55, 2.41] | 0.62 | 1.000 | n/a / n/a | n/a / n/a | -0.62 [-2.22, 0.36] | 0.3514 |
| fit_traded85 | R1 | 134 | 1.86 | 2.89 | 2.92 | -1.03 | [-3.23, 0.86] | [-3.67, 1.19] | -1.07 | 1.000 | 2.89 / 2.89 | n/a / 0.00 | 1.03 [-0.92, 3.14] | 0.0642 |
| fit_traded85 | R2 | 134 | 1.86 | 8.16 | 8.17 | -6.31 | [-9.27, -3.58] | [-9.83, -3.04] | -6.31 | 1.000 | 8.16 / 8.16 | n/a / 0.00 | 6.31 [3.48, 9.17] | < 0.0002 |
| fit_traded85 | R3 | 134 | 1.86 | 9.05 | 9.02 | -7.20 | [-10.14, -4.57] | [-10.77, -4.02] | -7.16 | 1.000 | 9.05 / 9.05 | 1.61 / 0.00 | 7.20 [4.55, 10.10] | < 0.0002 |
| fit_traded85 | LPB | 10 | 0.65 | 0.03 | 0.03 | 0.62 | [-0.36, 2.22] | [-0.55, 2.41] | 0.62 | 1.000 | n/a / n/a | n/a / n/a | -0.62 [-2.22, 0.36] | 0.3514 |
| v004_all66 | R1 | 66 | 1.76 | 1.84 | 1.84 | -0.09 | [-2.45, 1.89] | [-2.93, 2.17] | -0.09 | 1.000 | 1.84 / 1.84 | n/a / 0.00 | 0.09 [-1.90, 2.46] | 0.1938 |
| v004_all66 | R2 | 66 | 1.76 | 4.76 | 4.90 | -3.00 | [-5.56, -0.55] | [-6.11, -0.15] | -3.14 | 1.000 | 4.76 / 4.76 | n/a / 0.00 | 3.00 [0.55, 5.65] | 0.0058 |
| v004_all66 | R3 | 66 | 1.76 | 6.17 | 6.19 | -4.41 | [-9.04, -0.85] | [-10.12, -0.41] | -4.43 | 1.000 | 6.17 / 6.17 | -5.88 / -0.00 | 4.41 [0.72, 8.91] | 0.0312 |
| v004_all66 | LPB | 26 | 0.68 | 0.12 | 0.12 | 0.56 | [-1.07, 2.03] | [-1.40, 2.30] | 0.56 | 1.000 | n/a / n/a | n/a / n/a | -0.56 [-2.07, 1.06] | 0.3054 |
| v004_unseen27 | R1 | 27 | 1.15 | 0.66 | 0.66 | 0.49 | [-1.70, 2.25] | [-2.23, 2.48] | 0.49 | 1.000 | 0.66 / 0.66 | n/a / 0.00 | -0.49 [-2.25, 1.62] | 0.2966 |
| v004_unseen27 | R2 | 27 | 1.15 | 3.22 | 3.52 | -2.07 | [-5.46, 0.82] | [-6.27, 1.29] | -2.37 | 1.000 | 3.22 / 3.22 | n/a / 0.00 | 2.07 [-0.82, 5.52] | 0.0640 |
| v004_unseen27 | R3 | 27 | 1.15 | 3.02 | 3.06 | -1.87 | [-4.44, 0.45] | [-5.02, 0.80] | -1.91 | 1.000 | 3.02 / 3.02 | n/a / 0.00 | 1.87 [-0.41, 4.47] | 0.0348 |
| v004_unseen27 | LPB | 26 | 0.68 | 0.12 | 0.12 | 0.56 | [-1.07, 2.03] | [-1.40, 2.30] | 0.56 | 1.000 | n/a / n/a | n/a / n/a | -0.56 [-2.07, 1.06] | 0.3054 |

R1 strict trade-through, R2 through by >= 5 bp, R3 strict x P = 0.25 (exact expectation), LPB lower print bound on CEX.IO quotes (events from 2024-10-01). fit = events before 2025-07-01 (from 2016); held = 2025-07-01..2025-12-08; S3 kill-only; fit_unseen = without the 39 seen V0.04 events; fit_traded85 = without the target changes the engine did not trade at 85 USD; v004_* = the V0.04 event set at the engine's timing.

Pass check (as written):

| rule | fit mean <= 0 | fit 90% CI upper <= +1 bp | held mean <= 0 | met |
|---|---|---|---|---|
| R1 | -0.84 | 0.96 | 1.90 | no |
| R2 | -6.68 | -3.93 | -2.15 | yes |
| R3 | -8.18 | -5.29 | -1.53 | yes |

Rules met: 2 of 3 (need 2). Held-out lower print bound point 1.90 bp (need <= 0): no; pre-July lower print bound point 0.62 bp (reported). Own rule not met; F-EXEC Holm-adjusted p 0.0012. **Verdict: FAIL** (descriptive-shadow a priori, 2.12).

Tracking error vs paper V7ns (fit window, R1): immediate: RMS 2.60 bp per event, account 11.00 bp/yr mean drag, 3.67 bp/yr root-sum-square; h4: RMS 14.36 bp per event, account 16.53 bp/yr mean drag, 18.95 bp/yr root-sum-square; h1: RMS 14.39 bp per event, account 16.75 bp/yr mean drag, 19.05 bp/yr root-sum-square.
Immediate needed a collar retry on 7 events (Bitstamp-based touch) and 0 (CEX.IO quotes).

V0.04 timing reproduction (descriptive, D + 1 day + 5 min, R1, 0/0 fees): 66 events immediate 1.90 bp, h4 3.89 bp; the 27 unseen: immediate 1.14, h4 4.89. At the engine's own time the same 66 events give immediate 1.76, h4 1.84.

**D_nf arms (execution_small-H9V):**

D_nf limit: static join-the-touch at the decision (Bitstamp open minus (plus) the event's half-spread for a buy (sell)), never repriced, strict trade-through, flag-1 minutes never fill (PREREG B5.1); fix round 1 replaced the registered run's 15-minute repricing chase (D-B5-13), whose non-fill counts are printed in the last column (superseded, reported only).

| W (min) | non-fill share fit / held | n non-fill fit / held / S3 | testable | constant (bp) | coefficients (intercept, log spread, log RV1h, trend) | held MAE const / model | reduction | p (boot) | Holm over 4 | F-EXEC Holm | verdict | n non-fill fit / held / S3 under the registered run's chase (superseded) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 | 0.266 / 0.000 | 37 / 0 / 1 | no | n/a | n/a | n/a / n/a | n/a | n/a | n/a | n/a | not testable | 37 / 0 / 1 |
| 15 | 0.173 / 0.000 | 24 / 0 / 1 | no | n/a | n/a | n/a / n/a | n/a | n/a | n/a | n/a | not testable | 24 / 0 / 1 |
| 60 | 0.079 / 0.000 | 11 / 0 / 1 | no | n/a | n/a | n/a / n/a | n/a | n/a | n/a | n/a | not testable | 1 / 0 / 0 |
| 240 | 0.043 / 0.000 | 6 / 0 / 0 | no | n/a | n/a | n/a / n/a | n/a | n/a | n/a | n/a | not testable | 0 / 0 / 0 |

D_nf pass needs W = 60 and 240: not met -> H1 uses the constant. Every W has 0 held-out non-fill events under both the static limit and the chase (the held-out window holds 5 core events, all filled within 5 minutes), so no D_nf arm is testable and the verdict does not depend on the limit policy.

## B5.2 execution_small-H2: survival model of fill probability for minimum-size limits

Orders: 191960 hourly synthetic limits (2 sides x 5 deltas), by window {'S3': 87610, 'fit': 65670, 'held': 38600, 'none': 80}. Refits: 2024-12-01: 14800 orders, 157565 rows, converged yes; 2024-11-01: 7600 orders, 100399 rows, converged yes; 2025-01-01: 22240 orders, 199183 rows, converged yes; 2025-02-01: 29680 orders, 246029 rows, converged yes; 2025-03-01: 36400 orders, 292019 rows, converged yes; 2025-04-01: 43840 orders, 338428 rows, converged yes; 2025-05-01: 51040 orders, 384849 rows, converged yes; 2025-06-01: 58480 orders, 435647 rows, converged yes; 2025-07-01: 65680 orders, 491188 rows, converged yes; 2025-08-01: 73120 orders, 591250 rows, converged yes; 2025-09-01: 80560 orders, 691670 rows, converged yes; 2025-10-01: 87760 orders, 802744 rows, converged yes; 2025-11-01: 95200 orders, 895725 rows, converged yes; 2025-12-01: 102400 orders, 973043 rows, converged yes; 2025-12-09: 104320 orders, 998787 rows, converged yes.

| window | orders | days | fill rate (240 min) | IBS model | IBS KM | gain vs KM [95% CI] | IBS trade-through rule | slopes 5 / 15 / 60 / 240 min | slopes in [0.8, 1.2] |
|---|---|---|---|---|---|---|---|---|---|
| fit | 58040 | 242 | 0.929 | 0.0977 | 0.1020 | 4.3% [3.2, 5.3] | 0.0992 | 1.18 / 1.08 / 0.81 / 0.54 | no |
| held | 38600 | 161 | 0.846 | 0.1717 | 0.1833 | 6.3% [4.7, 8.0] | 0.1881 | 1.63 / 1.10 / 0.74 / 0.45 | no |
| S3 | 87610 | 366 | 0.852 | 0.1621 | 0.1736 | 6.6% [5.4, 8.0] | 0.1811 | 1.96 / 1.42 / 0.90 / 0.57 | no |
| slice | 4330 | 19 | 0.924 | 0.1078 | 0.1127 | 4.3% [2.2, 7.0] | 0.1104 | 1.69 / 1.23 / 0.79 / 0.50 | no |

Brier and calibration per horizon (fit / held):

| horizon | window | events | observed | mean p | Brier model | Brier KM | slope [90% CI] | obs/pred |
|---|---|---|---|---|---|---|---|---|
| 5 min | fit | 37073 | 0.6387 | 0.5660 | 0.2151 | 0.2234 | 1.18 [1.15, 1.21] | 1.13 |
| 5 min | held | 12951 | 0.3355 | 0.4891 | 0.2239 | 0.2577 | 1.63 [1.58, 1.67] | 0.69 |
| 15 min | fit | 43775 | 0.7542 | 0.7277 | 0.1703 | 0.1819 | 1.08 [1.05, 1.11] | 1.04 |
| 15 min | held | 19273 | 0.4993 | 0.6226 | 0.2424 | 0.2703 | 1.10 [1.07, 1.13] | 0.80 |
| 60 min | fit | 50059 | 0.8625 | 0.8643 | 0.1118 | 0.1182 | 0.81 [0.78, 0.83] | 1.00 |
| 60 min | held | 27010 | 0.6997 | 0.7630 | 0.1998 | 0.2160 | 0.74 [0.72, 0.77] | 0.92 |
| 240 min | fit | 53895 | 0.9286 | 0.9381 | 0.0647 | 0.0659 | 0.54 [0.51, 0.56] | 0.99 |
| 240 min | held | 32668 | 0.8463 | 0.8590 | 0.1280 | 0.1313 | 0.45 [0.43, 0.48] | 0.99 |

Per delta (held): join: fill 0.891, IBS 0.1456 vs KM 0.1551; in1: fill 0.893, IBS 0.1436 vs KM 0.1519; m2: fill 0.868, IBS 0.1622 vs KM 0.1731; m5: fill 0.823, IBS 0.1918 vs KM 0.2060; m10: fill 0.757, IBS 0.2153 vs KM 0.2306.

**Verdict: FAIL** (own rule: IBS gain >= 10% and every slope in [0.8, 1.2] in the fit window and held out; descriptive-shadow in the power table, power 0.48).

## B5.3 execution_small-H3: the bias of minute-bar fill proxies

| window | slice | n | fill (a) Bitstamp | fill (b) CEX.IO | (a)/(b) [95% CI] | p (ratio <= 2) | markout 1 h given fill (a) / (b), bp | median minutes to fill (a) / (b) |
|---|---|---|---|---|---|---|---|---|
| decision | pooled | 104310 | 0.9158 | 0.8924 | 1.026 [1.022, 1.030] | 1.0000 | -3.12 / -4.75 | 2 / 4 |
| decision | join | 20862 | 0.9527 | 0.9311 | 1.023 [1.019, 1.027] | 1.0000 | -3.65 / -5.13 | 1 / 1 |
| decision | in1 | 20862 | 0.9528 | 0.9321 | 1.022 [1.018, 1.026] | 1.0000 | -3.64 / -5.07 | 1 / 1 |
| decision | m2 | 20862 | 0.9325 | 0.9102 | 1.024 [1.020, 1.029] | 1.0000 | -3.26 / -4.75 | 2 / 3 |
| decision | m5 | 20862 | 0.9004 | 0.8740 | 1.030 [1.025, 1.036] | 1.0000 | -2.77 / -4.58 | 4 / 6 |
| decision | m10 | 20862 | 0.8406 | 0.8144 | 1.032 [1.027, 1.038] | 1.0000 | -2.15 / -4.11 | 11 / 14 |
| decision | buy | 52155 | 0.9100 | 0.8887 | 1.024 [1.019, 1.029] | 1.0000 | -2.60 / -4.06 | 3 / 4 |
| decision | sell | 52155 | 0.9216 | 0.8960 | 1.029 [1.024, 1.033] | 1.0000 | -3.63 / -5.43 | 2 / 4 |
| fit | pooled | 65670 | 0.9219 | 0.9195 | 1.003 [1.001, 1.005] | 1.0000 | -3.44 / -3.58 | 2 / 2 |
| fit | join | 13134 | 0.9566 | 0.9549 | 1.002 [0.999, 1.005] | 1.0000 | -3.95 / -4.04 | 1 / 1 |
| fit | in1 | 13134 | 0.9566 | 0.9551 | 1.002 [0.999, 1.005] | 1.0000 | -3.95 / -4.03 | 1 / 1 |
| fit | m2 | 13134 | 0.9378 | 0.9350 | 1.003 [1.000, 1.006] | 1.0000 | -3.59 / -3.72 | 2 / 2 |
| fit | m5 | 13134 | 0.9074 | 0.9041 | 1.004 [1.001, 1.007] | 1.0000 | -3.10 / -3.30 | 4 / 4 |
| fit | m10 | 13134 | 0.8513 | 0.8486 | 1.003 [1.000, 1.006] | 1.0000 | -2.49 / -2.72 | 9 / 9 |
| fit | buy | 32835 | 0.9123 | 0.9134 | 0.999 [0.996, 1.002] | 1.0000 | -2.47 / -2.30 | 3 / 2 |
| fit | sell | 32835 | 0.9316 | 0.9256 | 1.006 [1.004, 1.009] | 1.0000 | -4.39 / -4.85 | 2 / 2 |
| held | pooled | 38600 | 0.9056 | 0.8463 | 1.070 [1.063, 1.078] | 1.0000 | -2.56 / -6.90 | 3 / 10 |
| held | join | 7720 | 0.9461 | 0.8908 | 1.062 [1.055, 1.070] | 1.0000 | -3.14 / -7.13 | 1 / 5 |
| held | in1 | 7720 | 0.9465 | 0.8930 | 1.060 [1.052, 1.068] | 1.0000 | -3.11 / -6.98 | 1 / 5 |
| held | m2 | 7720 | 0.9237 | 0.8683 | 1.064 [1.056, 1.072] | 1.0000 | -2.69 / -6.65 | 2 / 8 |
| held | m5 | 7720 | 0.8889 | 0.8229 | 1.080 [1.070, 1.091] | 1.0000 | -2.18 / -6.98 | 5 / 15 |
| held | m10 | 7720 | 0.8228 | 0.7566 | 1.087 [1.076, 1.099] | 1.0000 | -1.54 / -6.76 | 14 / 25 |
| held | buy | 19300 | 0.9062 | 0.8466 | 1.070 [1.061, 1.080] | 1.0000 | -2.82 / -7.30 | 3 / 9 |
| held | sell | 19300 | 0.9050 | 0.8460 | 1.070 [1.060, 1.079] | 1.0000 | -2.31 / -6.51 | 3 / 10 |
| S3 | pooled | 87610 | 0.9120 | 0.8516 | 1.071 [1.065, 1.077] | 1.0000 | -2.76 / -6.93 | 2 / 8 |
| S3 | join | 17522 | 0.9491 | 0.8932 | 1.063 [1.057, 1.069] | 1.0000 | -3.51 / -7.37 | 1 / 4 |
| S3 | in1 | 17522 | 0.9493 | 0.8953 | 1.060 [1.055, 1.066] | 1.0000 | -3.49 / -7.23 | 1 / 4 |
| S3 | m2 | 17522 | 0.9308 | 0.8734 | 1.066 [1.059, 1.072] | 1.0000 | -2.91 / -6.58 | 2 / 6 |
| S3 | m5 | 17522 | 0.8978 | 0.8320 | 1.079 [1.071, 1.087] | 1.0000 | -2.09 / -6.71 | 4 / 12 |
| S3 | m10 | 17522 | 0.8331 | 0.7643 | 1.090 [1.082, 1.098] | 1.0000 | -1.61 / -6.68 | 12 / 21 |
| S3 | buy | 43805 | 0.9207 | 0.8527 | 1.080 [1.071, 1.090] | 1.0000 | -3.43 / -8.13 | 2 / 8 |
| S3 | sell | 43805 | 0.9033 | 0.8506 | 1.062 [1.056, 1.068] | 1.0000 | -2.07 / -5.73 | 3 / 8 |
| slice | pooled | 4330 | 0.9381 | 0.9242 | 1.015 [1.009, 1.022] | 1.0000 | -2.79 / -4.66 | 1 / 2 |
| slice | join | 866 | 0.9538 | 0.9423 | 1.012 [1.005, 1.022] | 1.0000 | -4.52 / -5.23 | 1 / 1 |
| slice | in1 | 866 | 0.9538 | 0.9423 | 1.012 [1.005, 1.021] | 1.0000 | -4.53 / -5.21 | 1 / 1 |
| slice | m2 | 866 | 0.9457 | 0.9330 | 1.014 [1.006, 1.022] | 1.0000 | -3.19 / -4.45 | 1 / 2 |
| slice | m5 | 866 | 0.9330 | 0.9180 | 1.016 [1.006, 1.028] | 1.0000 | -1.42 / -4.82 | 2 / 3 |
| slice | m10 | 866 | 0.9042 | 0.8857 | 1.021 [1.009, 1.035] | 1.0000 | -0.13 / -3.54 | 5 / 7 |
| slice | buy | 2165 | 0.9557 | 0.9335 | 1.024 [1.013, 1.038] | 1.0000 | -5.73 / -9.01 | 1 / 2 |
| slice | sell | 2165 | 0.9206 | 0.9150 | 1.006 [1.002, 1.010] | 1.0000 | 0.26 / -0.23 | 2 / 2 |

decision = orders placed 2024-09-30..2025-12-08 (the decision rule's span). (b') print upper bound: not run (prints unavailable).
**Decision: no haircut needed** (pooled (a)/(b) = 1.026; rule: > 2 -> haircut; F-EXEC Holm-adjusted p of ratio > 2: 1.0000). Haircut multipliers (b)/(a) by delta: join 0.977, in1 0.978, m2 0.976, m5 0.971, m10 0.969, pooled 0.974 (not applied: no haircut needed). Written to out/B5/B5_3_haircut.json; lib.py is batch L's and was not edited (deviation D-B5-6).

**oss_bots_architecture-H6 (zero_fee_edge finalists, 2014-01-02..2025-12-08, 0% + 2 bp; total P&L as a fraction of the sleeve, sum of daily P&L):**

| finalist | current (1 bp trade-through, next-bar entry) | (a) touch = fill | (b) >= 1 tick (the stricter fill rule) | (c) one extra minute of latency (not a stricter fill rule) | share kept (b) / (c) | survives (b), the conservative rule | (c) keeps sign and >= 50% | trades current / (b) / (c) |
|---|---|---|---|---|---|---|---|---|
| 167 crash-buy -4% in 60 min, +1% or 240 min | 4.6791 | 4.7063 | 4.6863 | 4.9878 | 1.00 / 1.07 | yes | yes | 1025 / 1026 / 1069 |
| 190 crash-buy -4% in 240 min, +1% or 240 min | 5.1183 | 5.1537 | 5.1537 | 5.3287 | 1.01 / 1.04 | yes | yes | 1927 / 1936 / 1960 |
| 267 ladder EMA-1440, g 2%, K 5, no stop | 4.3174 | 4.3180 | 4.3140 | 4.3134 | 1.00 / 1.00 | yes | yes | 1104 / 1104 / 1103 |
| 243 ladder EMA-60, g 2%, K 5, no stop | 2.5865 | 2.5905 | 2.5905 | 2.6465 | 1.00 / 1.02 | yes | yes | 658 / 659 / 673 |
| 239 ladder EMA-60, g 1%, K 5, no stop | 4.1429 | 4.2149 | 4.2109 | 4.2709 | 1.02 / 1.03 | yes | yes | 2097 / 2131 / 2163 |

S1 / S2 split: 167: current 4.3675 / 0.3116, (b) 4.3747 / 0.3116, (c) 4.7114 / 0.2764; 190: current 4.6227 / 0.4956, (b) 4.6938 / 0.4600, (c) 4.9355 / 0.3933; 267: current 3.7855 / 0.5319, (b) 3.8015 / 0.5125, (c) 3.7895 / 0.5239; 243: current 2.3212 / 0.2654, (b) 2.3252 / 0.2654, (c) 2.3611 / 0.2853; 239: current 3.5897 / 0.5532, (b) 3.6497 / 0.5612, (c) 3.6977 / 0.5732.

Reading of the columns (fix round 1, D-B5-14). The current simulator already fills on the next bar: the crash-buy enters at the ask open of the minute after its signal and checks its take-profit limit from the minute after entry (lib_engine.sim_tp), and the ladder posts its limits from an anchor of earlier minutes. So the PREREG's "next-bar fill" condition is already the current simulator; column (c) moves every execution price one more minute later, which is pure latency, and it raised the P&L of both crash-buy finalists (167: 4.6791 -> 4.9878; 190: 5.1183 -> 5.3287). It is a latency sensitivity, not a stress test, and "(c) keeps sign and >= 50%" says little. The stricter fill rule among the PREREG's three conditions is (b), trade-through by at least 1 tick, and survival is judged on it (PREREG B5.3: "survive the conservative rule"). Note that (b) is stricter than (a) but not stricter than the current simulator's own fill rule (trade-through by 1 bp of the price), because 1 bp exceeds one tick whenever the price is above 100 USD on cent-tick days and above 10,000 USD on 1-USD-tick days, which holds on every minute of 2014-01-02..2025-12-08 (checked after the fix run on the Bitstamp minutes, descriptive: 72.1% of the minutes lie on cent-tick days and no 1-USD-tick minute is below 10,000 USD); that is why (b) keeps 100% or more of the current P&L, and why none of the three PREREG conditions is stricter than the current simulator. No sleeve verdict of this batch depends on (c), and B5.3's haircut decision rests on the fill-rate ratio (a)/(b) = 1.026 of the synthetic orders.

## B5.4 microstructure_orderflow-H4: the delay-cost curve of core trades (descriptive)

Events 2016-01-01..2025-12-08: 144 (buy share 0.493). Signed drift in the trade's direction (bp; positive = the price moved against a waiting order):

| delay | n | mean [95% CI] | median [95% CI] | random times: mean [95% CI] | events without the 39 seen: mean [95% CI] |
|---|---|---|---|---|---|
| 5 min | 144 | 0.98 [-3.08, 4.72] | 1.14 [-0.57, 3.33] | -0.92 [-2.14, 0.30] | 0.54 [-4.46, 5.48] |
| 15 min | 144 | 3.55 [-3.74, 10.63] | 2.48 [-0.86, 7.72] | -0.63 [-2.97, 1.79] | 3.91 [-5.42, 12.96] |
| 60 min | 144 | 2.55 [-7.81, 13.24] | 4.37 [-4.66, 10.43] | 0.45 [-4.22, 5.06] | 2.10 [-11.55, 16.05] |
| 240 min | 144 | 27.25 [2.42, 53.00] | 18.25 [0.88, 27.93] | 1.91 [-7.85, 11.02] | 27.70 [-4.91, 63.68] |
| 720 min | 144 | 65.74 [21.60, 112.67] | 40.60 [23.25, 70.83] | -14.19 [-29.07, 0.11] | 59.98 [-0.87, 123.41] |
| 1440 min | 144 | 90.48 [18.13, 165.68] | 28.87 [-6.77, 81.89] | -17.58 [-39.12, 3.74] | 80.40 [-12.53, 183.97] |

**Classification (pre-set rule): no pre-set branch applies.** urgent: no; waiting pays: no; CI including 0 at every delay up to 4 h: no. Two-sided p of drift(1 h) = 0: 0.6420 (F-EXEC Holm 1.0000). Descriptive entry: changes nothing by itself (2.12); B5.6 passes are not voided by B5.4.

## B5.5 microstructure_orderflow-H6: candle spread estimators as a time-varying cost model

Truth: daily mean CEX.IO minute half-spread (799 days with estimates). Estimates as half-spreads (bp) from Bitstamp daily OHLC (pair d-1, d):

| estimator | window | days | Spearman rho [95% CI] | slope of truth on estimate [95% CI] | intercept | mean truth / estimate (bp) | p (rho <= 0.5) |
|---|---|---|---|---|---|---|---|
| AR | fit | 273 | 0.063 [-0.041, 0.206] | -0.001389 [-0.003786, 0.001054] | 0.756 | 0.694 / 44.344 | 1.0000 |
| AR | held | 161 | 0.045 [-0.085, 0.193] | 0.003386 [-0.0003053, 0.006224] | 1.171 | 1.282 / 32.824 | 1.0000 |
| AR | S3 | 365 | -0.028 [-0.143, 0.065] | 0.0005071 [-0.0009049, 0.001445] | 1.111 | 1.128 / 34.040 | 1.0000 |
| AR | slice | 18 | 0.027 [-0.212, 0.341] | 0.006245 [-0.002772, 0.008915] | 2.487 | 2.613 / 20.082 | 0.9994 |
| CS | fit | 273 | 0.026 [-0.098, 0.183] | -0.001902 [-0.005992, 0.002006] | 0.781 | 0.694 / 45.380 | 1.0000 |
| CS | held | 161 | 0.007 [-0.167, 0.156] | 0.002159 [-0.002417, 0.005558] | 1.207 | 1.282 / 34.860 | 1.0000 |
| CS | S3 | 365 | 0.095 [-0.055, 0.206] | 0.001846 [7.108e-06, 0.003088] | 1.054 | 1.128 / 40.068 | 1.0000 |
| CS | slice | 18 | -0.085 [-0.485, 0.384] | -0.00101 [-0.006755, 0.00504] | 2.651 | 2.613 / 38.284 | 0.9984 |
| AR_binance | fit | 273 | 0.049 [-0.056, 0.193] | -0.001417 [-0.003901, 0.001082] | 0.756 | 0.694 / 43.495 | 1.0000 |
| AR_binance | held | 161 | 0.041 [-0.095, 0.198] | 0.003162 [-0.0004948, 0.006198] | 1.176 | 1.282 / 33.638 | 1.0000 |
| AR_binance | S3 | 357 | -0.037 [-0.155, 0.057] | 0.0004233 [-0.001082, 0.001324] | 1.078 | 1.092 / 34.277 | 1.0000 |
| AR_binance | slice | 10 | -0.231 [-0.577, 0.110] | -0.003172 [-0.06024, 0.006581] | 2.557 | 2.506 / 16.157 | 0.9886 |
| CS_binance | fit | 273 | 0.015 [-0.105, 0.183] | -0.001924 [-0.006371, 0.001983] | 0.782 | 0.694 / 45.626 | 1.0000 |
| CS_binance | held | 161 | 0.008 [-0.170, 0.150] | 0.002239 [-0.002591, 0.00545] | 1.203 | 1.282 / 35.089 | 1.0000 |
| CS_binance | S3 | 357 | 0.106 [-0.048, 0.220] | 0.001876 [-4.656e-05, 0.003096] | 1.016 | 1.092 / 40.382 | 1.0000 |
| CS_binance | slice | 10 | -0.239 [-0.779, 0.471] | -0.003202 [-0.02209, 0.002972] | 2.625 | 2.506 / 37.286 | 0.9980 |
| ARm | fit | 273 | 0.403 [0.108, 0.618] | 0.004915 [-0.4742, 0.7071] | 0.690 | 0.694 / 0.969 | 0.7800 |
| ARm | held | 161 | 0.463 [0.200, 0.615] | 1.313 [0.6135, 1.727] | 0.297 | 1.282 / 0.749 | 0.5482 |
| ARm | S3 | 365 | 0.316 [0.096, 0.462] | 0.5406 [0.2453, 0.6708] | 0.662 | 1.128 / 0.864 | 0.9484 |
| ARm | slice | 18 | 0.209 [-0.330, 0.622] | 0.3375 [-0.1503, 1.016] | 1.990 | 2.613 / 1.845 | 0.8930 |
| CSm | fit | 273 | 0.340 [0.058, 0.556] | -0.02744 [-0.9263, 1.014] | 0.706 | 0.694 / 0.418 | 0.8872 |
| CSm | held | 161 | 0.459 [0.204, 0.616] | 1.635 [0.65, 2.24] | 0.604 | 1.282 / 0.415 | 0.5526 |
| CSm | S3 | 365 | 0.271 [0.047, 0.436] | 0.6761 [0.3123, 0.8373] | 0.795 | 1.128 / 0.493 | 0.9768 |
| CSm | slice | 18 | 0.183 [-0.324, 0.534] | 0.335 [-0.1777, 1.057] | 2.175 | 2.613 / 1.306 | 0.9192 |

AR, CS: the arms (Bitstamp daily OHLC, primary). AR_binance, CS_binance: the same on Binance daily OHLC (reported). ARm, CSm: the estimators on Bitstamp minute pairs averaged within the day (descriptive sensitivity; never decides).

- AR: rho >= 0.5 in both windows no; slope CIs overlap yes; own rule not met; Holm-adjusted p 1.0000. **Verdict: FAIL**.
- CS: rho >= 0.5 in both windows no; slope CIs overlap yes; own rule not met; Holm-adjusted p 1.0000. **Verdict: FAIL**.

Measured CEX.IO half-spread 2024-09-30..2025-12-08 (the stress if the model fails): daily means p10 0.00, median 0.01, p90 3.46, mean 0.91 bp; minutes median 0.01, p90 4.00, p99 4.59, mean 0.92 bp.

## B5.6 venue_counterparty_risk-H2: calibrated stale/offset guard on risk-adding orders (descriptive-shadow)

Events with CEX.IO quotes: pre-S3 buys 7, pre-S3 sells 8, S3 buys 5. Guard condition met at a pre-S3 decision: 0 event(s) of either side; pre-S3 buys: 0.

Improvement = benchmark cost - arm cost (bp vs the Bitstamp close of the decision minute; positive = the arm is cheaper):

| arm | window | side | n | benchmark cost | arm cost | mean improvement [95% CI] | p (> 0) | worst month | guard fired | CAGR points/yr |
|---|---|---|---|---|---|---|---|---|---|---|
| guard | pre | buys | 7 | 0.51 | 0.51 | 0.00 [0.00, 0.00] | 1.0000 | 0.00 | 0 | 0.0000 |
| guard | pre | sells (descriptive) | 8 | 3.50 | 3.50 | 0.00 [0.00, 0.00] | 1.0000 | 0.00 | 0 | 0.0000 |
| guard | fit | buys | 5 | 0.46 | 0.46 | 0.00 [0.00, 0.00] | 1.0000 | 0.00 | 0 | n/a |
| guard | fit | sells (descriptive) | 5 | 2.10 | 2.10 | 0.00 [0.00, 0.00] | 1.0000 | 0.00 | 0 | n/a |
| guard | held | buys | 2 | 0.64 | 0.64 | 0.00 [0.00, 0.00] | 1.0000 | 0.00 | 0 | n/a |
| guard | held | sells (descriptive) | 3 | 5.83 | 5.83 | 0.00 [0.00, 0.00] | 1.0000 | 0.00 | 0 | n/a |
| guard | S3 | buys | 5 | 1.96 | 1.96 | 0.00 [0.00, 0.00] | 1.0000 | 0.00 | 0 | n/a |
| guard | S3 | sells (descriptive) | 6 | -0.13 | -0.13 | 0.00 [0.00, 0.00] | 1.0000 | 0.00 | 0 | n/a |
| guard | slice | buys | 0 | | | | | | | |
| guard | slice | sells (descriptive) | 1 | 0.23 | 0.23 | 0.00 [n/a, n/a] | n/a | 0.00 | 0 | n/a |
| basis_window | pre | buys | 7 | 0.51 | -5.26 | 5.77 [-7.74, 21.12] | 0.1974 | -4.86 |  | 0.2190 |
| basis_window | pre | sells (descriptive) | 8 | 3.50 | 9.08 | -5.58 [-24.26, 7.83] | 0.7544 | -63.68 |  | -0.1882 |
| basis_window | fit | buys | 5 | 0.46 | 1.46 | -1.00 [-13.09, 6.93] | 0.6418 | -4.86 |  | n/a |
| basis_window | fit | sells (descriptive) | 5 | 2.10 | 12.52 | -10.41 [-38.81, 9.93] | 0.7822 | -63.68 |  | n/a |
| basis_window | held | buys | 2 | 0.64 | -22.05 | 22.69 [1.01, 44.36] | < 0.0002 | 1.01 |  | n/a |
| basis_window | held | sells (descriptive) | 3 | 5.83 | 3.35 | 2.48 [0.00, 7.44] | 0.2572 | 0.00 |  | n/a |
| basis_window | S3 | buys | 5 | 1.96 | 2.84 | -0.87 [-2.16, -0.08] | 0.9482 | -3.41 |  | n/a |
| basis_window | S3 | sells (descriptive) | 6 | -0.13 | -3.22 | 3.09 [0.00, 8.28] | 0.0952 | 0.00 |  | n/a |
| basis_window | slice | buys | 0 | | | | | | | |
| basis_window | slice | sells (descriptive) | 1 | 0.23 | 0.23 | 0.00 [n/a, n/a] | n/a | 0.00 |  | n/a |

Sensitivity grid (pre-S3 buys; S3-informed thresholds 40/50 bp; the grid never selects):

| stale-gap / offset (bp) | buys | guard fired | mean improvement | fired on S3 buys |
|---|---|---|---|---|
| 25/35 | 7 | 0 | 0.00 | 0 |
| 25/50 | 7 | 0 | 0.00 | 0 |
| 25/75 | 7 | 0 | 0.00 | 0 |
| 40/35 | 7 | 0 | 0.00 | 0 |
| 40/50 | 7 | 0 | 0.00 | 0 |
| 40/75 | 7 | 0 | 0.00 | 0 |
| 60/35 | 7 | 0 | 0.00 | 0 |
| 60/50 | 7 | 0 | 0.00 | 0 |
| 60/75 | 7 | 0 | 0.00 | 0 |

- guard: testable before S3 no; own rule not met; Holm-adjusted p n/a; void by B5.4: no. **Verdict: not testable before S3**.

- basis_window: testable before S3 yes; own rule not met; Holm-adjusted p 0.9870; void by B5.4: no. **Verdict: FAIL**.

## S3 (kill-only, descriptive) and the contamination label (2.11 e)

Every S3 number above is printed next to the contamination discount of D6.3 (methodology-H9): under K = 145 tests a year, the null 95th percentile of the best annualized SR / t is 2.59 (Newey-West t 2.94); an S3 t below these is consistent with selection noise. S3 t-statistics: B5.1 R1 imm - h4 t 0.21; B5.6 basis window buys t -1.53. One vault_open trial was counted (vault_2025, research_V0.11 B5): this batch read S3 outcomes.

## Deviations and interpretations (2.14)

- **D-B5-1 CEX.IO trade prints unavailable.** trade.cex.io answered the requests of lib.dl with HTTP 403 (its front end refuses the client; batch L's smoke test had fetched one page the same day). No other client or source was used (2.1). Not run: B5.1 upper print bound, B5.3 (b'), H14V prints per hour. B5.1's verdict uses the three Bitstamp rules and the lower print bound as written.
- **D-B5-2 Decision time.** B5 places each core event at the engine's own trade bar, D 00:05 UTC (2.2: decision time = the frozen engine's daily decision). app/execlearn.events_from_v7, and so research V0.04, uses D + 1 day + 5 min; reported as a descriptive reproduction only.
- **D-B5-3 Event set.** Target-change days (execlearn's definition; 144 in 2016-01-01..2025-12-08). 5 of them were not traded by the engine at 85 USD (below the 10 USD minimum); they stay in the set and results without them are printed (fit_traded85).
- **D-B5-4 Policy details the PREREG leaves open.** immediate IOC re-sent each minute while the touch is outside the collar (cap 240 min); h4/h1 join the touch as execlearn does (one tick inside is not simulated); R3 scored by its exact expectation; lower print bound uses strict quote crossing (as B5.2); B5.1 held-out condition read per rule (the same >= 2 rules); "not worse under the lower print bound" read as the held-out point <= 0 under it (the pre-July point printed beside).
- **D-B5-5 Family gate.** D6.2 made Holm primary: F-EXEC Holm over the arms with a decision-test p; arms with a pass rule and a test (B5.1, B5.5, B5.6) need Holm-adjusted p < 0.05 as well as their rule; B5.3 and B5.4 are decision rules applied as written (point ratio, as the power table simulated it; the drift rule), Holm printed beside; B5.2 is a calibration (no p).
- **D-B5-6 lib.py not edited.** B5.3's consequence ("the haircut is written into lib.py") cannot be done by a later batch: lib.py is batch L's. The decision and multipliers are in out/B5/B5_3_haircut.json for later batches and for the owner's session.
- **D-B5-7 B5.2 S3 scoring.** S3 (and its post-2026-11-21 slice) is scored with the pre-S3 model (all orders closed by 2025-12-09), following "a descriptive calibration check of the pre-S3 model"; no refit on S3 data.
- **D-B5-8 B5.2 hazard specification.** interval effects as 7 piecewise-constant bins of the 48 five-minute intervals (not 48 dummies), hour as sin/cos, continuous features standardized on the training rows, max_iter 1000 for convergence (no search); side is not a covariate (the statement lists none).
- **D-B5-9 B5.5 estimator reading.** "daily OHLC" taken literally (UTC-day bars of traded Bitstamp minutes, the two-day estimators with the pair (d-1, d) assigned to day d, half-spreads); the minute-pair version is a descriptive sensitivity only.
- **D-B5-10 B5.6 details.** stale = bid and ask unchanged inside the minute and versus the previous close for >= 15 consecutive minutes (venue_counterparty_risk Q3); gap and offset against the composite (median of three, CEX.IO included); a guard that does not fire leaves the buy identical to the benchmark; the post-clear IOC is re-sent each minute (cap 24 h); "decision event meets the guard condition" read for risk-adding buys (either side printed).
- **D-B5-11 oss_bots_architecture-H6 scope.** the sleeves that passed a screen = the five zero_fee_edge finalists; column (c) = one extra minute of latency on every execution price, not a stricter fill rule (corrected in fix round 1, see D-B5-14); the range bid (frozen engine, 5 bp trade-through already) and the harvest ladder are not rerun.
- **D-B5-12 D_nf testability.** an arm needs >= 5 non-fill events before 2025-07-01 and >= 2 held out (a p-value needs two); otherwise "not testable" and H1 uses the constant.
- **D-B5-13 D_nf limit policy (bug found after the run; fixed and rerun in fix round 1).** PREREG B5.1 specifies the D_nf arm as "a join-the-touch limit with strict trade-through". The registered run simulated it as the maker-first chase with wait W (15-minute reprice), a choice stated only in the code docstring and not logged here. Repricing makes W = 60 and 240 fill almost always, so its non-fill counts understate what the specified policy gives: chase non-fills before 2025-07-01 37 / 24 / 1 / 0 (W = 5 / 15 / 60 / 240), held out 0 / 0 / 0 / 0. Fix: the D_nf limit is now posted once at the decision at the Bitstamp open minus (plus) the event's half-spread for a buy (sell), never repriced, filled on strict trade-through (flag-1 minutes never fill). Static-limit non-fills before 2025-07-01: 37 / 24 / 11 / 6; held out: 0 / 0 / 0 / 0; S3: 1 / 1 / 1 / 0 (the verifier's independent count: 37 / 24 / 11 / 6 before 2025-07-01, 0 held out at every W). PREREG 2.14: all five B5.1 arms were rerun as counted variant trials (2.9) and the original B5.1 rows were marked archived (superseded). Outcome: every held-out W still has 0 non-fill events, so each D_nf arm stays "not testable", counted as failed, and H1 uses the constant D_nf; the policy arm is unchanged (regression check against the registered run: equal).
- **D-B5-14 oss_bots_architecture-H6 column (c) relabelled (report only, no rerun).** The current simulator already fills on the next bar (entry at the minute after the signal, exits checked from the minute after entry), so the registered column "(c) next bar", which moves every execution price one more minute, is one extra minute of latency, not a stricter fill rule; it raised P&L for both crash-buy finalists. The column is now labelled so, the stricter fill rule is stated to be (b) (trade-through by >= 1 tick), and survival is judged on (b) as PREREG B5.3 says ("survive the conservative rule"); every finalist survives (b), as before. No registered verdict depends on (c); B5.3's haircut decision rests on the fill-rate ratio (a)/(b).
- **D-B5-15 B5.2 walk-forward fit-window scoring span (report only).** The hazard model's first monthly refit is 2024-11-01, so the fit-window walk-forward scores cover orders placed 2024-11-01..2025-06-30 (58040 orders on 242 days); the orders of 2024-09-30..2024-10-31 (7630 orders; the fit window has orders on 274 days) are training data only. This follows from the walk-forward design (2.3) and was stated only in the code docstring. It changes no verdict: the IBS gain over KM is 4.3% (fit) and 6.3% (held) against the 10% bar, and the 240-minute calibration slopes 0.54 / 0.45 are far outside [0.8, 1.2].

## Trial records (2.9)

out/trials.jsonl (written through trials.Trials as research_V0.06/r_v006.py::count_vault). Batch B5 registered 12 arms in F-EXEC before the run, then a ran line and a passed/failed line each, and one vault_open; fix round 1 added 5 counted variant trials (the B5.1 reruns of D-B5-13), each with a ran line and a passed or failed line, and an archived line on each superseded original B5.1 row:

| kind | family | arm | status | sr (t) | n | key (first 16) | note |
|---|---|---|---|---|---|---|---|
| test | F-EXEC | B5.1-policy | registered, ran, failed, archived (superseded by the fix-round-1 rerun) | 0.706 | 139 | 73c8ef6d109135f8 | rule not met |
| test | F-EXEC | B5.1-Dnf-W5 | registered, ran, failed, archived (superseded by the fix-round-1 rerun) | n/a | 0 | 306efb30e2ee8c35 | non-fill events: 37 before 2025-07-01 (need >= 5), 0 held out (need >= 2) |
| test | F-EXEC | B5.1-Dnf-W15 | registered, ran, failed, archived (superseded by the fix-round-1 rerun) | n/a | 0 | 9727dcf0c481a5c5 | non-fill events: 24 before 2025-07-01 (need >= 5), 0 held out (need >= 2) |
| test | F-EXEC | B5.1-Dnf-W60 | registered, ran, failed, archived (superseded by the fix-round-1 rerun) | n/a | 0 | 20065311455061f3 | non-fill events: 1 before 2025-07-01 (need >= 5), 0 held out (need >= 2) |
| test | F-EXEC | B5.1-Dnf-W240 | registered, ran, failed, archived (superseded by the fix-round-1 rerun) | n/a | 0 | f13b0d817a1f9a85 | non-fill events: 0 before 2025-07-01 (need >= 5), 0 held out (need >= 2) |
| test | F-EXEC | B5.2 | registered, ran, failed | 7.660 | 38600 | b473822c533b864d | rule not met |
| test | F-EXEC | B5.3 | registered, ran, failed | -323.242 | 104310 | 61a3a43055da1e19 | decision rule: no haircut needed (pooled (a)/(b) = 1.026) |
| test | F-EXEC | B5.4 | registered, ran, failed | 0.470 | 144 | c03fc6c210be52f8 | descriptive entry: no pre-set branch applies |
| test | F-EXEC | B5.5-AR | registered, ran, failed | -6.420 | 161 | 120604281a117bea | rule not met |
| test | F-EXEC | B5.5-CS | registered, ran, failed | -5.989 | 161 | cad5fe69bd3f16ce | rule not met |
| test | F-EXEC | B5.6-guard | registered, ran, failed | n/a | 7 | 6ce99f09d2af4f0e | not testable before S3: no pre-S3 risk-adding buy met the guard condition at its decision |
| test | F-EXEC | B5.6-basis_window | registered, ran, failed | 0.810 | 7 | 299a72bf237ab09d | rule not met |
| vault_open | vault_2025 | vault opened: research_V0.11 B5 | ran | | | vault_open\|resea | S3 outcomes read |
| variant | F-EXEC | B5.1-policy (fix round 1 rerun) | registered, ran, failed | 0.706 | 139 | cc3695c0ab36ddd8 | rule not met |
| variant | F-EXEC | B5.1-Dnf-W5 (fix round 1 rerun) | registered, ran, failed | n/a | 0 | 0bf67b04b6c3e784 | non-fill events: 37 before 2025-07-01 (need >= 5), 0 held out (need >= 2) |
| variant | F-EXEC | B5.1-Dnf-W15 (fix round 1 rerun) | registered, ran, failed | n/a | 0 | e447356c2d52a589 | non-fill events: 24 before 2025-07-01 (need >= 5), 0 held out (need >= 2) |
| variant | F-EXEC | B5.1-Dnf-W60 (fix round 1 rerun) | registered, ran, failed | n/a | 0 | f8c6db0375a54d19 | non-fill events: 11 before 2025-07-01 (need >= 5), 0 held out (need >= 2) |
| variant | F-EXEC | B5.1-Dnf-W240 (fix round 1 rerun) | registered, ran, failed | n/a | 0 | 8c6dee47336a85af | non-fill events: 6 before 2025-07-01 (need >= 5), 0 held out (need >= 2) |

The fix round added no vault_open line: its rerun reads the S3 events of this batch, already counted once. F-EXEC N from batch B5: 12 arms + 5 reruns = 17 counted trials (trials.count counts each key once).

Earlier trials in F-EXEC's N (2.9): BACKFILL `execution` (V0.05 smart entry) is in trials.BACKFILL and is not registered again. No DSR is needed in F-EXEC (no money claim).

## Files

- research_V0.11/b5_execution.py (registered run; fix round 1 via `python3 b5_execution.py fix1`), b5_report.py, b5_v004_check.py (post-run descriptive validation)
- out/B5/: B5.json (every number; fix_round_1 holds the rerun keys, regression checks and code hashes), RESULTS_B5.md, B5_1_events.csv (rewritten by fix round 1), B5_2_orders.csv.gz, B5_4_drift_events.csv, B5_5_daily.csv, B5_6_events.csv, B5_3_haircut.json, B5_5_cost_model.json, B5_v004_reproduction.json (all but B5.json, RESULTS_B5.md and B5_1_events.csv are the registered run's files, not rewritten by fix round 1)

## Post-run notes (added after the registered run; no verdict depends on them)


- **V0.04 reproduction (descriptive validation).** research_V0.11/b5_v004_check.py reruns app/execlearn.study (snapshot) on the B5 event set with V0.04's own conventions (orders at D + 1 day + 5 min via execlearn.events_from_v7, half-spread 2.2 bp, maker 0, taker 0.25%, its 60/40 split). It reproduces V0.04's published part-B table exactly: 66 events (39 train / 27 test, 2022-01-06..2026-11-22); immediate 27.2 / 27.2 bp, 15-minute limit 6.43 / 12.72 bp, 1-hour and 4-hour limit 3.20 / 3.98 bp (train / test). Output: out/B5/B5_v004_reproduction.json. This confirms that (i) the B5 event set is V0.04's, and (ii) V0.04 simulated every core order one day after the engine's trade. At the engine's own time the same 66 events cost immediate 1.76 bp and h4 1.84 bp at 0/0 fees (R1, table above), against V0.04-timing 1.90 and 3.89.
- **Reading of B5.4's outcome.** The pre-set rule has three branches and none applies: drift(1 h) is +2.55 bp but its 95% CI [-7.81, +13.24] includes 0 (so not "urgent", and B5.6 is not voided), and the 4-hour drift is +27.3 bp with a CI [+2.4, +53.0] that excludes 0 (so the "windows up to 4 h allowed" branch fails at 4 h). Waiting is not shown to cost anything up to 1 hour, but a later PREREG cannot treat 4-hour windows as free: core prices drift in the trade's direction by about 27 bp in 4 h, 66 bp in 12 h and 90 bp in 24 h (random times: +1.9, -14.2, -17.6 bp).
- **Reading of B5.1's outcome.** At 0/0 fees the maker-first chase fills every core event within 4 hours under all three Bitstamp rules (P_fill = 1.000), so h4's cost is its drift and repricing cost. Before 2025-07-01 immediate is cheaper under R2 and R3 (-6.7 and -8.2 bp, 90% CIs below 0) and non-inferior under R1 (-0.84 bp, 90% CI upper +0.96 bp). The 5 held-out events go the other way under R1 and the lower print bound (+1.90 bp each), so the pre-set rule (>= 2 rules met and the held-out lower print bound <= 0) is not met: maker-first stays. g* before 2025-07-01: +0.84 bp (R1), +6.7 (R2), +8.2 (R3), -0.62 (quote-based lower bound, 10 events). The held-out window holds 5 events, so B5.1 is descriptive-shadow a priori whatever its outcome.

## Verification log

Adversarial verification of batch B5 (one round, three minor findings, no serious finding). Each finding and its outcome:

| # | severity | finding | outcome |
|---|---|---|---|
| 1 | minor | B5.1 D_nf arms (execution_small-H9V) simulated the 15-minute repricing chase, not the PREREG's static join-the-touch limit with strict trade-through; the choice was not logged under Deviations; it understates non-fills at W = 60 and 240. | **Fixed** (bug, D-B5-13). Code corrected to the PREREG policy (b5_execution.static_limit); B5.1's five arms rerun as counted variant trials (2.14, 2.9). Non-fills before 2025-07-01: static 37 / 24 / 11 / 6 vs chase 37 / 24 / 1 / 0 (W = 5 / 15 / 60 / 240); held out: static 0 / 0 / 0 / 0. Verdicts unchanged: every D_nf arm not testable (0 held-out non-fills), counted as failed, H1 uses the constant. Policy arm regression check: equal to the registered run; other verdicts and F-EXEC Holm p: unchanged. The verifier asked only for a deviation line; the code was fixed instead because the PREREG policy is implementable, so the departure was avoidable. |
| 2 | minor | oss_bots_architecture-H6 column (c) 'next-bar fill' is one extra minute of latency, not a conservative fill rule (the simulator already fills on the next bar); it raised P&L for the crash-buy finalists, so 'survives (c)' says little. | **Fixed** (report only, D-B5-14; D-B5-11 corrected). Column relabelled 'one extra minute of latency (not a stricter fill rule)'; the stricter rule is stated to be (b), trade-through by >= 1 tick, and survival is judged on (b); also stated that (b) is not stricter than the current simulator's own 1 bp trade-through rule. No number changed; every finalist survives (b). |
| 3 | minor | B5.2's fit-window walk-forward scores start at the first monthly refit, 2024-11-01 (242 of the fit window's days scored); not stated under Deviations. | **Fixed** (report only, D-B5-15). Deviation line added; verdict unaffected (IBS gains 4.3% / 6.3% vs the 10% bar; 240-minute slopes 0.54 / 0.45). |

Final arm verdicts after the fix round: B5.1-policy fail; B5.1-Dnf-W5 not testable, counted as failed; B5.1-Dnf-W15 not testable, counted as failed; B5.1-Dnf-W60 not testable, counted as failed; B5.1-Dnf-W240 not testable, counted as failed; B5.2 fail; B5.3 no haircut needed; B5.4 descriptive, no pre-set branch applies; B5.5-AR fail; B5.5-CS fail; B5.6-guard not testable before S3; B5.6-basis_window fail.
