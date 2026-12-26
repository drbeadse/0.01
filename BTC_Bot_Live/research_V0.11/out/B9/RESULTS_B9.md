# RESULTS_B9: batch B9, HAR add-ons from new public downloads (research_V0.11)

PREREG.md SHA-256 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab before the run and 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab after it (out/prereg.sha256; unchanged). Registered run on real data, ended 2026-12-17 07:13:20 UTC, 44.7 s, one process, one numeric thread. Code SHA-256 (first 12): lib.py 1bd103fe755d, lib_stats.py 369b25b70471, lib_engine.py 0c0075eeccf5, b8_addons.py 51db1256e58b, b9_addons.py 8d8495e464bb, magnitude.py 39e7e98387e3, histstore.py a256edc9792b, trials.py 617a975b72f5. lib*.py are batch L's and b8_addons.py is B8's (neither edited). Development used synthetic minutes (a stationary bootstrap of whole days of demeaned 1-minute returns with their volume) against the real public inputs, with a throw-away register (2.13); the registered run ran once. It reads S3 outcomes, so one vault_open trial is counted (vault_2025: B9).

**Fix round 1** (2026-12-17 09:13:47 UTC, b9_fix1.py): the adversarial verifier reported four minor findings and no serious one. All are handled below (section 'Fix round 1', deviations D-B9-17..19, corrected D-B9-2 and D-B9-3, and the 'Verification log' at the end). No verdict changed and no registered number changed. Corrected: B9.1-s2's label ('not run (gated by stage 1)', PREREG 2.12), the description of B9.1's first half, and the texts of D-B9-2 and D-B9-3.

Input checks inside the run (no outcome printed): RV5 rebuilt here equals lib.rv5_daily (max rel. diff 0.0000); rv1 equals lib.rv1_daily (max rel. diff 0.0000 on 4721 days); the engine close equals lib.daily_close('engine'); har5_cal_bc recomputed here equals lib.har_benchmark (max rel. diff h=1 0.0000, h=7 0.0000); the mag_1d logistic port equals magnitude.walk(D, 1).p (max abs. diff 5.55e-15 on 3265 rows). Spread days 4720 (AR exactly 0 on 0.496 of days, CS on 0.344). Binance daily klines 3401 days (2017-08-17..2026-12-08); attention residuals from 2017-11-16. DVOL hourly rows 50064 (2021-03-24 00:00..2026-12-09 00:00), daily rows 2087; candle convention: the 23:00 hourly close equals the daily close on 1.000 of 2086 days (median abs. rel. diff 0.0000); decision-hour values missing after the start (before the 2-day carry) 0. BVOL days 1242 of 1268 (2023-06-20..2026-12-08; missing ['2023-09-25', '2023-10-24', '2024-06-11', '2024-06-12', '2024-06-30', '2025-12-15', '2025-12-16', '2025-12-17', '2025-12-18', '2025-12-19', '2025-12-20', '2025-12-21', '2025-12-22', '2025-12-23', '2025-12-24', '2025-12-25', '2025-12-26', '2025-12-27', '2025-12-28', '2025-12-29']).

Program error rates (D6.4, printed beside every family verdict): FDR 0.000, FWER 0.000 with Holm primary (D6.2); the tighter gate does not apply. Every S3 number is read with the D6.3 contamination discount: an S3 t below 2.59 (K = 145) is consistent with selection noise.

## Summary

- Passed: none. Failed: the other 7 arms. B9.1-s2 was not run (gated by stage 1; recorded as not run, PREREG 2.12).
- **B9.1**: s1-logloss failed; s1-qlike failed; s2 not run (gated by stage 1).
- **B9.2**: linear failed; gbm failed.
- **B9.3**: 1 failed; 2 failed; 3 failed.
- F-VOL is complete with B9: Holm over its 32 passable members; B9 arms with adjusted p < 0.05: none; earlier members below 0.05: B8.3-holiday (each failed its own rule in its batch, so no verdict changes).

## Reading (written after the run; it changes no verdict)

Nothing in B9 passed, so nothing new enters the forward vault or the bot from this batch: mag_1d, mag_1d_cal and har5_cal_bc stay as they are, DVOL stays a crash-monitor input only (B9.3's fail branch), and no spread, attention or BVOL term becomes a weight-0 source. F-VOL is now complete and none of its 32 passable members (B7.1, B8, B9) met its own rule. Power context (L.11, fixed before any run): every B9 arm except B9.3-3 was descriptive-shadow (B9.1-s1-qlike 0.417, B9.3-1 0.302, the rest about 0), so most of these fails say little about effects near the effect of interest; B9.3-3 was powered (0.995 at a 3% gain), so its fail is informative.

- **B9.1 (spread proxies).** Abdi-Ranaldo and Corwin-Schultz add nothing once log volume and absolute return are in the baseline: log-loss gains -0.0004 / -0.0003 and QLIKE gains -0.0002 / +0.0029 (largest DM 1.17) in the two halves, far from the 1% and 2% bars. Stage 2 (VPIN, Roll, Kyle lambda, Amihud) did not run and the 1-minute klines were not downloaded. Descriptive only, not a pre-registered test: the baseline extras themselves improve on the bare benchmarks (har5_cal + log volume + absolute return vs har5_cal_bc: QLIKE +0.0525 in 2018-2019 and +0.0293 in 2020-2025, DM 2.23 / 3.94; the mag_1d log loss +0.0119 in 2020-2025, DM 3.68). Bitstamp's BTC volume trends down over the sample, so part of this may be the level effect described in D-B9-15 and D-B9-16. Nothing is claimed from it.
- **B9.2 (residual attention).** Linear: small gains in S1 (+0.0127 at 1 day, DM 1.19; +0.0288 at 7 days, DM 0.81) and losses in S2 (-0.0042; -0.0319 at 7 days, DM -2.11). The GBM with attention is worse than the GBM without it in S1 (-0.0700 and -0.1515) and worse than har5_cal_bc in every cell. The GBM without attention also loses to har5_cal_bc (-0.031 to -0.090), as Pindza 2026 reports for gradient boosting under leakage control. The nonlinear rescue that Brauneis-Sahiner suggest does not appear here.
- **B9.3 (1), DVOL at the decision hour (seen).** The fresher DVOL value is better than C11's day-before value in all four cells, but only slightly: QLIKE +0.0035 (S1, DM 0.48) and +0.0165 (S2, DM 4.89); 1-day band interval score +0.0088 (DM 2.85) and +0.0047 (DM 2.23). Every 3% bar fails. A DM t of 4.9 on a 1.65% gain is the pattern that synthetic null worlds produced from level differences alone (D-B9-16: the null SD of this t was 3 to 5), so the t carries little weight. The sign is consistent across the four cells and in S3 (QLIKE +0.0260, IS +0.0131; doubly contaminated, kill-only). The fresher value probably helps a little, but far less than a material improvement, so re-timing does not rescue C11's 1-day near miss. Both DVOL models beat har5_cal_bc in S2 (+0.0481 arm, +0.0322 C11 timing), but those numbers include the post-2021 intercept of the availability dummy (D-B9-15). No dummy-only reading was computed for DVOL, so they do not show DVOL's own information.
- **B9.3 (2), BVOL (descriptive-shadow a priori).** With the availability dummy on both sides, S2 shows gains of +0.0250 at 1 day (p 0.019) and +0.0290 at 7 days (p 0.024), but the 121-day S1 (2024-06..09) fails (+0.0040, p 0.36; -0.0167 at 7 days). Fail. The comparison with har5_cal_bc as written would show +0.0569 and +0.1747 in S2 (DM 3.41 / 3.84). The availability dummy alone, a free post-2023-06 intercept, gives +0.0327 and +0.1501 (DM 3.44 / 3.78), so most of that literal gain is a level effect: har5_cal_bc's expanding fit implies a different mean level from the one seen in 2024-2025. That is an observation about the reference, not about BVOL.
- **B9.3 (3), HAR x DVOL band combination (powered).** The equal-weight log average of HAR sigma and VRP-adjusted DVOL does not beat either FHS band at 7 days. CRPS gains are -0.0020 / +0.0020 against HAR-FHS and -0.0027 / -0.0037 against DVOL-FHS; IS80 gains are -0.0103 / -0.0039 and -0.0075 / -0.0154; no cell has p < 0.05. This is an informative fail at the 3% effect of interest. All three 7-day bands cover close to 80% (73-81% by year). At 30 days (reported, never decides) the combination beats DVOL-FHS on C11's day-before timing in S1 (CRPS +0.0137, p 0.008) but not the decision-hour DVOL-FHS, and nothing is claimed. This is consistent with Becker-Clements (implied volatility is not better than model forecasts in combination).
- **Methods found on synthetic data before the run** (D-B9-15, D-B9-16). (1) When an input starts late, an availability dummy is a free intercept for the years after its start. Against har5_cal_bc it won by itself in null worlds (DM t up to 31), and on real data it carries most of the literal BVOL gain. Every arm with a dummy was therefore judged against its benchmark plus the same dummy. (2) When two nested add-on models differ by a near-constant level, the DM t mostly measures the window's forecast bias, so a large t on a small gain is weak evidence; the gain bars carry the protection. Reported for the coordinator: this applies to every nested add-on comparison in F-VOL. No recorded verdict depends on it: every B7.1 and B8 F-VOL arm failed its own rule, and B7.1 j1 (dummies against har5_cal_bc) could not pass.
- **F-VOL final Holm.** No B9 arm is below 0.05. B8.3-holiday comes out at 0.0499 now that the family is complete, but it failed its own rule in B8 (the pre-2021-11 sign condition), so no verdict changes.
- **Fix round 1: B9.2 on MSE of log RV** (D-B9-17; secondary, never decides). The MSE reading changes nothing. Linear vs har5_cal_bc: S1_h1 -0.0198 (DM -2.48), S2_h1 -0.0152 (DM -3.05), S1_h7 -0.0406 (DM -1.51), S2_h7 -0.0335 (DM -2.17). GBM with vs without attention: S1_h1_vs_gbm0 -0.0509 (DM -2.63), S2_h1_vs_gbm0 0.0156 (DM 1.05), S1_h7_vs_gbm0 -0.1028 (DM -2.22), S2_h7_vs_gbm0 -0.0129 (DM -0.57); GBM with attention vs har5_cal_bc: DM -4.27 to -0.58. No reading of the DM t >= 2 rule (on MSE instead of QLIKE, on both, or on MSE alone; with or without the Duan factor) is met by either arm.
- **Fix round 1: B9.3 (2) against har5_cal_bc as written** (verifier finding 3). It also fails: S1_h1 0.0209 (DM 1.11, p 0.1341), S1_h7 0.1057 (DM 0.80, p 0.2127). The benchmark change of D-B9-15 therefore decides nothing here.
- **Fix round 1: StepM over the whole F-VOL family** (cross-check). Members rejected at 5%: S1 none; S2 B7.1-j2, B8.3-holiday (B7.1-j2: S2 t 2.91, p_adj 0.0488; B7.1-j2 was already rejected in S2 by B7's own StepM (1 day, p_adj 0.0055) and failed its own rule (every S1 condition, 'j2 beats j1' in both windows and the 7-day PBO bar); B8.3-holiday: S2 t 2.90, p_adj 0.0492; B8.3-holiday was already rejected in S2 by B8's own StepM (p_adj 0.0278) and failed its own rule (the pre-2021-11 sign, D-B8-8)). Holm is primary (D6.2), every F-VOL pass needs both S1 and S2, and every F-VOL member failed its own rule, so no verdict depends on the StepM.

## Verdict

| arm | hypothesis | family | power label (L.11) | power at delta* | verdict | why | F-VOL Holm | S3 | consequence |
|---|---|---|---|---|---|---|---|---|---|
| B9.1-s1-logloss | microstructure_orderflow-H11V | F-VOL | descriptive-shadow | 0.001 | **failed** | own rule not met: H1_gain_ge_0.01, H1_holm2_p_lt_.05, H2_gain_ge_0.01, H2_holm2_p_lt_.05 | not met | not reached (rule not met); S3 sign same | recorded |
| B9.1-s1-qlike | microstructure_orderflow-H11V | F-VOL | descriptive-shadow | 0.417 | **failed** | own rule not met: H1_gain_ge_0.02, H1_holm2_p_lt_.05, H2_gain_ge_0.02, H2_holm2_p_lt_.05 | not met | not reached (rule not met); S3 sign same | recorded |
| B9.1-s2 | microstructure_orderflow-H11V | F-VOL | descriptive-shadow | 0.000 | **not run (gated by stage 1)** | not run (gated by stage 1): neither stage-1 arm met its rule, and PREREG B9.1 runs stage 2 only after a stage-1 pass (both stage-1 arms, D-L10); the 1-minute klines were not downloaded; trial register: archived with the reason | not run (p = 1) | - | recorded |
| B9.2-linear | sentiment_attention_news-H1 | F-VOL | descriptive-shadow | 0.000 | **failed** | own rule not met: S1_h1_dm_ge_2, S1_h1_gain_ge_.02, S2_h1_dm_ge_2, S2_h1_gain_ge_.02, S1_h7_dm_ge_2, S2_h7_dm_ge_2, S2_h7_gain_ge_.02 | not met | not reached (rule not met); S3 sign same | recorded |
| B9.2-gbm | sentiment_attention_news-H12V (merged) | F-VOL | descriptive-shadow | 0.000 | **failed** | own rule not met: S1_h1_vs_gbm0_dm_ge_2, S1_h1_vs_har_dm_ge_2, S2_h1_vs_gbm0_dm_ge_2, S2_h1_vs_har_dm_ge_2, S1_h7_vs_gbm0_dm_ge_2, S1_h7_vs_har_dm_ge_2, S2_h7_vs_gbm0_dm_ge_2, S2_h7_vs_har_dm_ge_2 | not met | not reached (rule not met); S3 sign same | recorded |
| B9.3-1 | forward_data_plan-H2 | F-VOL | descriptive-shadow | 0.302 | **failed** | own rule not met: S1_qlike_gain_ge_.03, S1_qlike_dm_t_ge_3.8, S1_is_gain_ge_.03, S1_is_dm_t_ge_3.8_powerworld, S2_qlike_gain_ge_.03, S2_is_gain_ge_.03, S2_is_dm_t_ge_3.8_powerworld | not met | not reached (rule not met); S3 sign same | recorded; DVOL stays a crash-monitor input only |
| B9.3-2 | forward_data_plan-H2 | F-VOL | descriptive-shadow (a priori, 2.12) | 0.000 | **failed** | own rule not met: S1_h1_gain_ge_.02, S1_h1_p_lt_.05, S1_h7_gain_ge_.02, S1_h7_p_lt_.05 | not met | not reached (rule not met); S3 sign same | recorded; DVOL stays a crash-monitor input only |
| B9.3-3 | forward_data_plan-H2 | F-VOL | powered | 0.995 | **failed** | own rule not met: S1_crps_vs_har_p_lt_.05, S1_crps_vs_dvol_p_lt_.05, S1_is80_vs_har_p_lt_.05, S1_is80_vs_dvol_p_lt_.05, S2_crps_vs_har_p_lt_.05, S2_crps_vs_dvol_p_lt_.05, S2_is80_vs_har_p_lt_.05, S2_is80_vs_dvol_p_lt_.05 | not met | not reached (rule not met); S3 sign not the same | recorded; DVOL stays a crash-monitor input only |

## Family tests

**F-VOL, complete** (Holm primary, D6.2; 32 passable members = B7.1's 10 + B8's 14 + B9's 8; D-B9-11). An arm's family p is the largest one-sided p over the cells its pass needs.

| arm | family p | cells | Bonferroni x 33 | Holm over F-VOL | status |
|---|---|---|---|---|---|
| B9.1-s1-logloss | 0.6076 | H1 0.5322, H2 0.6076 | 1.0000 | 1.0000 | not met |
| B9.1-s1-qlike | 0.5146 | H1 0.5146, H2 0.1206 | 1.0000 | 1.0000 | not met |
| B9.1-s2 | 1.0000 |  | 1.0000 | 1.0000 | not met |
| B9.2-linear | 0.9826 | S1_h1 0.1172, S2_h1 0.8253, S1_h7 0.2094, S2_h7 0.9826 | 1.0000 | 1.0000 | not met |
| B9.2-gbm | 0.9795 | S1_h1_vs_gbm0 0.9700, S1_h1_vs_har 0.9667, S2_h1_vs_gbm0 0.3163, S2_h1_vs_har 0.9092, S1_h7_vs_gbm0 0.9795, S1_h7_vs_har 0.9599, S2_h7_vs_gbm0 0.7422, S2_h7_vs_har 0.9791 | 1.0000 | 1.0000 | not met |
| B9.3-1 | 0.3147 | S1_qlike 0.3147, S2_qlike <0.0001, S1_is 0.0023, S2_is 0.0130 | 1.0000 | 1.0000 | not met |
| B9.3-2 | 0.9642 | S1_h1 0.3556, S2_h1 0.0191, S1_h7 0.9642, S2_h7 0.0243 | 1.0000 | 1.0000 | not met |
| B9.3-3 | 0.9562 | S1_crps_vs_har 0.7797, S1_crps_vs_dvol 0.7951, S1_is80_vs_har 0.9562, S1_is80_vs_dvol 0.7786, S2_crps_vs_har 0.2413, S2_crps_vs_dvol 0.8292, S2_is80_vs_har 0.6402, S2_is80_vs_dvol 0.8950 | 1.0000 | 1.0000 | not met |

Final F-VOL Holm of the B7.1 and B8 members (no verdict depends on it; each failed its own rule): B7.1-b 1.0000, B7.1-c 1.0000, B7.1-d 1.0000, B7.1-e 1.0000, B7.1-g 1.0000, B7.1-g2 1.0000, B7.1-k 1.0000, B7.1-h 1.0000, B7.1-i 1.0000, B7.1-j2 1.0000, B8.1-txtfr 1.0000, B8.1-exflow 1.0000, B8.1-adract 1.0000, B8.1-hash 1.0000, B8.1-fee 1.0000, B8.2-cpi 1.0000, B8.2-fomc 1.0000, B8.2-fomc_next 1.0000, B8.3-holiday 0.0499, B8.3-dst 1.0000, B8.4-premium 1.0000, B8.4-discount 1.0000, B8.4-intraday-1h 1.0000, B8.4-intraday-6h 1.0000.

StepM cross-check, S1 (F-VOL window; B9's per-origin loss differentials at 1 day, B9.3-3 weekly; 1460 days; 5,000 draws; mean block 10.0): B9.1-s1-logloss t -0.12 p_adj 0.8210, B9.1-s1-qlike t 0.97 p_adj 0.4124, B9.2-linear t 1.21 p_adj 0.3696, B9.2-gbm t -1.91 p_adj 0.9578, B9.3-1 t 1.32 p_adj 0.3696.

StepM cross-check, S2 (F-VOL window; B9's per-origin loss differentials at 1 day, B9.3-3 weekly; 1437 days; 5,000 draws; mean block 10.0): B9.1-s1-logloss t -0.25 p_adj 0.8294, B9.1-s1-qlike t 0.02 p_adj 0.8280, B9.2-linear t -0.81 p_adj 0.8294, B9.2-gbm t 0.47 p_adj 0.8174, B9.3-1 t 1.52 p_adj 0.3550, B9.3-2 t 0.53 p_adj 0.8174, B9.3-3 t 0.67 p_adj 0.8064.

DSR (reported, no bar; S2 loss differential): B9.1-s1-logloss 0.003, B9.1-s1-qlike 0.006, B9.2-linear 0.002, B9.2-gbm 0.022, B9.3-1 0.180, B9.3-2 0.022, B9.3-3 0.500 (N 45).

## B9.1 microstructure_orderflow-H11V: spread proxies, then an order-flow block (F-VOL)

Stage 1: benchmark = mag_1d + log volume + absolute return (log loss of the mag_1d target) and har5_cal + log volume + absolute return (QLIKE of next-day RV5); arm = benchmark + Abdi-Ranaldo + Corwin-Schultz half-spreads. Halves H1 (origins 2017-12-31..2019-12-30: the first forecast origin to the end of 2019; D-B9-2, and the 2018-01-01 reading under Fix round 1) and H2 (2020-01-01..2025-12-08); Holm over the 2 stage-1 tests per half.

| arm | half | n | loss ref | loss arm | gain | DM | p | Holm (2) p |
|---|---|---|---|---|---|---|---|---|
| B9.1-s1-logloss | H1 | 730 | 0.5828 | 0.5830 | -0.0004 | -0.08 | 0.5322 | 1.0000 |
| B9.1-s1-logloss | H2 | 2168 | 0.6202 | 0.6204 | -0.0003 | -0.27 | 0.6076 | 0.6076 |
| B9.1-s1-qlike | H1 | 730 | 0.3657 | 0.3658 | -0.0002 | -0.04 | 0.5146 | 1.0000 |
| B9.1-s1-qlike | H2 | 2168 | 0.2649 | 0.2642 | 0.0029 | 1.17 | 0.1206 | 0.2412 |

Brier of the mag_1d target (secondary): H1 gain -0.0008 (DM -0.16); H2 gain -0.0003 (DM -0.20).
Baseline extras alone (descriptive): mag_1d + log volume + absolute return vs mag_1d, log-loss gain H1 -0.0068 (DM -0.54); H2 0.0119 (DM 3.68); har5_cal + log volume + absolute return vs har5_cal_bc, QLIKE gain H1 0.0525 (DM 2.23); H2 0.0293 (DM 3.94).
S3 (2025-12-09..2026-12-08; kill-only, descriptive): log loss gain 0.0024 (DM 1.52), QLIKE gain 0.0093 (DM 2.78). Own-factor reading of the QLIKE arm (never decides): H1 -0.0004 / -0.09, H2 0.0031 / 1.26.

**Stage 2 (B9.1-s2):** not run: stage 1 did not pass (both stage-1 arms must meet their rules; PREREG B9.1 and D-L10); the 1-minute klines were not downloaded. Registered and recorded as not run (status archived with the reason, as B8.2-guard).

## B9.2 sentiment_attention_news-H1: residual attention from Binance trade counts (F-VOL)

Residual attention (rolling 365-row OLS on lagged RV5 and lagged Binance volume; D-B9-5); non-zero rows at 1 day 3310. **Linear** (har5_cal + ab_tr + ab_vol vs har5_cal_bc; pass: DM t >= 2 and gain >= 2% at 1 and 7 days in S1 and S2):

| cell | n | first | last | loss ref | loss arm | gain | DM | p |
|---|---|---|---|---|---|---|---|---|
| S1_h1 | 1460 | 2018-01-01 | 2021-12-30 | 0.3351 | 0.3308 | 0.0127 | 1.19 | 0.1172 |
| S2_h1 | 1437 | 2022-01-01 | 2025-12-07 | 0.2675 | 0.2687 | -0.0042 | -0.94 | 0.8253 |
| S1_h7 | 1454 | 2018-01-01 | 2021-12-24 | 0.3128 | 0.3038 | 0.0288 | 0.81 | 0.2094 |
| S2_h7 | 1431 | 2022-01-01 | 2025-12-01 | 0.2098 | 0.2165 | -0.0319 | -2.11 | 0.9826 |

S3: h1 gain 0.0049 (DM 1.24), h7 gain 0.0129 (DM 0.78). Own-factor reading: S1_h1 0.0128 / 1.21, S2_h1 -0.0034 / -0.77, S1_h7 0.0295 / 0.85, S2_h7 -0.0295 / -1.92.

**GBM** (2.8 settings; with vs without the attention terms, and with vs har5_cal_bc; the reference's Duan factor; pass: DM t >= 2 against both at 1 and 7 days in S1 and S2):

| cell | n | first | last | loss ref | loss arm | gain | DM | p |
|---|---|---|---|---|---|---|---|---|
| S1_h1_vs_gbm0 | 1460 | 2018-01-01 | 2021-12-30 | 0.3489 | 0.3733 | -0.0700 | -1.88 | 0.9700 |
| S1_h1_vs_har | 1460 | 2018-01-01 | 2021-12-30 | 0.3351 | 0.3733 | -0.1139 | -1.84 | 0.9667 |
| S2_h1_vs_gbm0 | 1437 | 2022-01-01 | 2025-12-07 | 0.2770 | 0.2746 | 0.0087 | 0.48 | 0.3163 |
| S2_h1_vs_har | 1437 | 2022-01-01 | 2025-12-07 | 0.2675 | 0.2746 | -0.0264 | -1.34 | 0.9092 |
| S1_h7_vs_gbm0 | 1454 | 2018-01-01 | 2021-12-24 | 0.3226 | 0.3715 | -0.1515 | -2.04 | 0.9795 |
| S1_h7_vs_har | 1454 | 2018-01-01 | 2021-12-24 | 0.3128 | 0.3715 | -0.1877 | -1.75 | 0.9599 |
| S2_h7_vs_gbm0 | 1431 | 2022-01-01 | 2025-12-01 | 0.2285 | 0.2349 | -0.0277 | -0.65 | 0.7422 |
| S2_h7_vs_har | 1431 | 2022-01-01 | 2025-12-01 | 0.2098 | 0.2349 | -0.1197 | -2.04 | 0.9791 |

GBM without attention vs har5_cal_bc (descriptive): h1: S1 -0.0411 (DM -1.24), S2 -0.0354 (DM -1.49); h7: S1 -0.0314 (DM -0.41), S2 -0.0895 (DM -1.68). Median own in-sample Duan factor: h1 {'gbm0': 1.2540218275489765, 'gbm1': 1.211735571761698, 'ref': 1.3636121492585955}; h7 {'gbm0': 1.1993517307611474, 'gbm1': 1.167328759927, 'ref': 1.3316367981116861}. Own-factor reading: S1_h1_vs_gbm0 -0.0850 / -1.84, S1_h1_vs_har -0.1541 / -1.89, S2_h1_vs_gbm0 0.0147 / 0.72, S2_h1_vs_har -0.0005 / -0.02, S1_h7_vs_gbm0 -0.1807 / -1.92, S1_h7_vs_har -0.2415 / -1.63, S2_h7_vs_gbm0 -0.0138 / -0.26, S2_h7_vs_har -0.0297 / -0.41. S3: s3_h1_vs_gbm0 0.0156, s3_h1_vs_har 0.1306, s3_h7_vs_gbm0 0.0515, s3_h7_vs_har 0.1526.

## B9.3 forward_data_plan-H2: implied volatility at the decision hour (F-VOL)

**(1) DVOL at the decision hour vs the C11 V1 day-before DVOL (seen; HLN DM t >= 3.8).** QLIKE of next-day RV5 (har5_cal + log iv + availability dummy, both models):

| DVOL window | n | first | last | loss ref | loss arm | gain | DM | p |
|---|---|---|---|---|---|---|---|---|
| S1 | 1012 | 2021-03-24 | 2023-12-30 | 0.3041 | 0.3030 | 0.0035 | 0.48 | 0.3147 |
| S2 | 707 | 2024-01-01 | 2025-12-07 | 0.2218 | 0.2182 | 0.0165 | 4.89 | <0.0001 |

Interval score of the 1-day 80% band (C11 FHS; D-B9-8):

| DVOL window | n | first | last | loss ref | loss arm | gain | DM | p |
|---|---|---|---|---|---|---|---|---|
| S1 | 811 | 2021-10-11 | 2023-12-30 | 0.1060 | 0.1051 | 0.0088 | 2.85 | 0.0023 |
| S2 | 707 | 2024-01-01 | 2025-12-07 | 0.0922 | 0.0917 | 0.0047 | 2.23 | 0.0130 |

Coverage of the 1-day bands: S1 arm 0.821 / C11 0.815; S2 arm 0.767 / C11 0.765. Bar-text reading (IS t not required): met False. Against har5_cal_bc (descriptive): S1 arm -0.0041 (DM -0.37), C11 benchmark -0.0076 (DM -1.01); S2 arm 0.0481 (DM 4.58), C11 benchmark 0.0322 (DM 4.22). DVOL rows in the fits behind the first scored forecasts: [0, 79, 169, 259, 349, 439]; reading on fits with >= 180 DVOL rows (never decides): S1 gain 0.0044 (DM 0.46, n 751); S2 gain 0.0165 (DM 4.89, n 707). S3 (doubly contaminated (C11 also used 2025-12..2026-11)): QLIKE gain 0.0260 (DM 4.16), IS gain 0.0131. Own-factor reading: S1 0.0034 / 0.47, S2 0.0165 / 4.71.

**(2) BVOL as a HAR input (descriptive-shadow a priori; scored from 2024-06-01; har5_cal + log iv_bvol + availability dummy vs har5_cal + the same dummy, D-B9-15).**

| cell | n | first | last | loss ref | loss arm | gain | DM | p |
|---|---|---|---|---|---|---|---|---|
| S1_h1 | 121 | 2024-06-01 | 2024-09-29 | 0.2585 | 0.2575 | 0.0040 | 0.37 | 0.3556 |
| S2_h1 | 433 | 2024-10-01 | 2025-12-07 | 0.2191 | 0.2136 | 0.0250 | 2.08 | 0.0191 |
| S1_h7 | 115 | 2024-06-01 | 2024-09-23 | 0.1467 | 0.1491 | -0.0167 | -1.82 | 0.9642 |
| S2_h7 | 427 | 2024-10-01 | 2025-12-01 | 0.1437 | 0.1396 | 0.0290 | 1.98 | 0.0243 |

Against har5_cal_bc as written (never decides, D-B9-15): S1_h1 gain 0.0209 (DM 1.11), S2_h1 gain 0.0569 (DM 3.41), S1_h7 gain 0.1057 (DM 0.80), S2_h7 gain 0.1747 (DM 3.84); the availability dummy alone vs har5_cal_bc: S1_h1 gain 0.0170 (DM 0.70), S2_h1 gain 0.0327 (DM 3.44), S1_h7 gain 0.1204 (DM 0.94), S2_h7 gain 0.1501 (DM 3.78).

BVOL rows in the fit behind the first scored forecast: h1 342, h7 336. S3 (doubly contaminated (C11 also used 2025-12..2026-11)): h1 gain 0.0237, h7 gain 0.0083. Own-factor reading: S1_h1 0.0040 / 0.37, S2_h1 0.0244 / 2.04, S1_h7 -0.0168 / -1.81, S2_h7 0.0285 / 1.93.

**(3) Equal-weight log average of HAR sigma and VRP-adjusted DVOL, 7-day band (deciding) on non-overlapping 7-day origins** (first 7-day band 2022-01-13; VRP ratio median 1.196, 10-90% 1.051..1.381). Loss = CRPS or IS80 of the 7-day log return; benchmark HAR-FHS, DVOL-FHS (decision hour) and, beside, DVOL-FHS with C11's day-before DVOL:

| cell | n | first | last | loss ref | loss arm | gain | DM | p |
|---|---|---|---|---|---|---|---|---|
| S1_crps_vs_har | 101 | 2022-01-19 | 2023-12-20 | 0.0434 | 0.0435 | -0.0020 | -0.77 | 0.7797 |
| S1_crps_vs_dvol | 101 | 2022-01-19 | 2023-12-20 | 0.0434 | 0.0435 | -0.0027 | -0.83 | 0.7951 |
| S1_crps_vs_dvol_c11 | 101 | 2022-01-19 | 2023-12-20 | 0.0432 | 0.0435 | -0.0079 | -3.34 | 0.9994 |
| S1_is80_vs_har | 101 | 2022-01-19 | 2023-12-20 | 0.3189 | 0.3222 | -0.0103 | -1.73 | 0.9562 |
| S1_is80_vs_dvol | 101 | 2022-01-19 | 2023-12-20 | 0.3198 | 0.3222 | -0.0075 | -0.77 | 0.7786 |
| S1_is80_vs_dvol_c11 | 101 | 2022-01-19 | 2023-12-20 | 0.3169 | 0.3222 | -0.0166 | -1.84 | 0.9653 |
| S2_crps_vs_har | 101 | 2024-01-01 | 2025-12-01 | 0.0392 | 0.0391 | 0.0020 | 0.70 | 0.2413 |
| S2_crps_vs_dvol | 101 | 2024-01-01 | 2025-12-01 | 0.0390 | 0.0391 | -0.0037 | -0.96 | 0.8292 |
| S2_crps_vs_dvol_c11 | 101 | 2024-01-01 | 2025-12-01 | 0.0390 | 0.0391 | -0.0027 | -0.73 | 0.7650 |
| S2_is80_vs_har | 101 | 2024-01-01 | 2025-12-01 | 0.2660 | 0.2671 | -0.0039 | -0.36 | 0.6402 |
| S2_is80_vs_dvol | 101 | 2024-01-01 | 2025-12-01 | 0.2630 | 0.2671 | -0.0154 | -1.26 | 0.8950 |
| S2_is80_vs_dvol_c11 | 101 | 2024-01-01 | 2025-12-01 | 0.2631 | 0.2671 | -0.0151 | -1.42 | 0.9206 |

30-day band (reported, never decides; non-overlapping 30-day origins):

| cell | n | first | last | loss ref | loss arm | gain | DM | p |
|---|---|---|---|---|---|---|---|---|
| S1_crps_vs_har | 27 | 2021-09-20 | 2023-11-09 | 0.1108 | 0.1115 | -0.0063 | -0.73 | 0.7631 |
| S1_crps_vs_dvol | 27 | 2021-09-20 | 2023-11-09 | 0.1115 | 0.1115 | 0.0006 | 0.08 | 0.4676 |
| S1_crps_vs_dvol_c11 | 27 | 2021-09-20 | 2023-11-09 | 0.1130 | 0.1115 | 0.0137 | 2.60 | 0.0076 |
| S1_is80_vs_har | 27 | 2021-09-20 | 2023-11-09 | 0.6701 | 0.6703 | -0.0002 | -0.00 | 0.5018 |
| S1_is80_vs_dvol | 27 | 2021-09-20 | 2023-11-09 | 0.6700 | 0.6703 | -0.0004 | -0.01 | 0.5051 |
| S1_is80_vs_dvol_c11 | 27 | 2021-09-20 | 2023-11-09 | 0.6967 | 0.6703 | 0.0380 | 1.97 | 0.0301 |
| S2_crps_vs_har | 23 | 2024-01-01 | 2025-10-22 | 0.0801 | 0.0803 | -0.0026 | -0.29 | 0.6135 |
| S2_crps_vs_dvol | 23 | 2024-01-01 | 2025-10-22 | 0.0804 | 0.0803 | 0.0013 | 0.12 | 0.4528 |
| S2_crps_vs_dvol_c11 | 23 | 2024-01-01 | 2025-10-22 | 0.0803 | 0.0803 | -0.0002 | -0.03 | 0.5113 |
| S2_is80_vs_har | 23 | 2024-01-01 | 2025-10-22 | 0.5475 | 0.5510 | -0.0063 | -0.18 | 0.5709 |
| S2_is80_vs_dvol | 23 | 2024-01-01 | 2025-10-22 | 0.5454 | 0.5510 | -0.0102 | -0.31 | 0.6209 |
| S2_is80_vs_dvol_c11 | 23 | 2024-01-01 | 2025-10-22 | 0.5442 | 0.5510 | -0.0125 | -0.45 | 0.6711 |

Coverage of the 80% bands per year (non-overlapping origins; S1, S2 and S3): 7 days: 2022 n 50 har 0.80 dvol 0.80 comb 0.80, 2023 n 51 har 0.80 dvol 0.75 comb 0.73, 2024 n 53 har 0.77 dvol 0.74 comb 0.77, 2025 n 52 har 0.81 dvol 0.77 comb 0.81, 2026 n 48 har 0.79 dvol 0.75 comb 0.77; 30 days: 2021 n 4 har 0.25 dvol 0.25 comb 0.25, 2022 n 12 har 0.83 dvol 0.83 comb 0.83, 2023 n 11 har 0.91 dvol 0.64 comb 0.82, 2024 n 13 har 0.85 dvol 0.85 comb 0.85, 2025 n 11 har 0.91 dvol 0.91 comb 0.91, 2026 n 11 har 0.64 dvol 0.64 comb 0.64.
S3 (doubly contaminated (C11 also used 2025-12..2026-11)): crps_vs_har gain -0.0013, crps_vs_dvol gain 0.0015, crps_vs_dvol_c11 gain 0.0035, is80_vs_har gain -0.0023, is80_vs_dvol gain 0.0004, is80_vs_dvol_c11 gain 0.0147.

## Fix round 1 (adversarial verification; nothing here changes a verdict)

Run 2026-12-17 09:13:47 UTC, 44.9 s, one process (b9_fix1.py, SHA-256 7fece0434acb; b9_addons.py 8d8495e464bb and b8_addons.py 51db1256e58b asserted equal to the registered files; the report-writing part of b9_fix1.py was edited after the run to add context (current SHA-256 d11d632fbd11); no computed number changed). PREREG.md SHA-256 2b8d6648194dc2bf... before and 2b8d6648194dc2bf... after. One infrastructure trial (key 301f9399ce80a064; D-L7 convention, not a hypothesis test). No S3 row was scored, so no vault_open. The registered forecasts were reproduced first: B9.2 (all S1 / S2 QLIKE cells, max abs. diff 0.0e+00), B9.1 (H1 and H2 of both stage-1 arms, max abs. diff 0.0e+00; first forecast origin 2017-12-31).

### (1) B9.2: MSE of log RV (D-B9-17; secondary, never decides)

Same origins as the QLIKE cells (S1 2018-01-01..2021-12-31, S2 2022-01-01..2025-12-08). MSE = mean of (log RV - log f)^2 on the h-day RV5 variance, f the Duan-corrected variance forecast that QLIKE scores (B7.1); gain = 1 - MSE(arm) / MSE(benchmark); one-sided DM-HLN. The no-Duan columns score the log forecast without the factor.

Linear (har5_cal + ab_tr + ab_vol vs har5_cal_bc):

| cell | n | MSE ref | MSE arm | MSE gain | MSE DM | MSE p | QLIKE gain (registered) | QLIKE DM | no-Duan MSE gain | no-Duan DM |
|---|---|---|---|---|---|---|---|---|---|---|
| S1_h1 | 1460 | 0.5557 | 0.5667 | -0.0198 | -2.48 | 0.9934 | 0.0127 | 1.19 | -0.0050 | -0.71 |
| S2_h1 | 1437 | 0.6233 | 0.6328 | -0.0152 | -3.05 | 0.9988 | -0.0042 | -0.94 | -0.0047 | -2.05 |
| S1_h7 | 1454 | 0.5578 | 0.5805 | -0.0406 | -1.51 | 0.9343 | 0.0288 | 0.81 | -0.0037 | -0.13 |
| S2_h7 | 1431 | 0.4894 | 0.5058 | -0.0335 | -2.17 | 0.9849 | -0.0319 | -2.11 | -0.0231 | -1.42 |

GBM (with vs without attention, and with attention vs har5_cal_bc):

| cell | n | MSE ref | MSE arm | MSE gain | MSE DM | MSE p | QLIKE gain (registered) | QLIKE DM | no-Duan MSE gain | no-Duan DM |
|---|---|---|---|---|---|---|---|---|---|---|
| S1_h1_vs_gbm0 | 1460 | 0.6258 | 0.6577 | -0.0509 | -2.63 | 0.9957 | -0.0700 | -1.88 | -0.0409 | -2.21 |
| S1_h1_vs_har | 1460 | 0.5557 | 0.6577 | -0.1836 | -4.27 | 1.0000 | -0.1139 | -1.84 | -0.1884 | -4.81 |
| S2_h1_vs_gbm0 | 1437 | 0.6412 | 0.6311 | 0.0156 | 1.05 | 0.1476 | 0.0087 | 0.48 | 0.0308 | 2.06 |
| S2_h1_vs_har | 1437 | 0.6233 | 0.6311 | -0.0126 | -0.58 | 0.7174 | -0.0264 | -1.34 | -0.0023 | -0.12 |
| S1_h7_vs_gbm0 | 1454 | 0.6411 | 0.7071 | -0.1028 | -2.22 | 0.9866 | -0.1515 | -2.04 | -0.1110 | -2.45 |
| S1_h7_vs_har | 1454 | 0.5578 | 0.7071 | -0.2676 | -2.99 | 0.9986 | -0.1877 | -1.75 | -0.2890 | -3.07 |
| S2_h7_vs_gbm0 | 1431 | 0.5652 | 0.5725 | -0.0129 | -0.57 | 0.7148 | -0.0277 | -0.65 | 0.0008 | 0.03 |
| S2_h7_vs_har | 1431 | 0.4894 | 0.5725 | -0.1698 | -2.86 | 0.9979 | -0.1197 | -2.04 | -0.2355 | -3.30 |

GBM without attention vs har5_cal_bc (descriptive):

| cell | n | MSE ref | MSE arm | MSE gain | MSE DM | MSE p | QLIKE gain (registered) | QLIKE DM | no-Duan MSE gain | no-Duan DM |
|---|---|---|---|---|---|---|---|---|---|---|
| S1_h1 | 1460 | 0.5557 | 0.6258 | -0.1263 | -4.09 | 1.0000 | -0.0411 | -1.24 | -0.1416 | -5.27 |
| S2_h1 | 1437 | 0.6233 | 0.6412 | -0.0286 | -1.39 | 0.9176 | -0.0354 | -1.49 | -0.0342 | -1.79 |
| S1_h7 | 1454 | 0.5578 | 0.6411 | -0.1494 | -2.35 | 0.9906 | -0.0314 | -0.41 | -0.1603 | -2.31 |
| S2_h7 | 1431 | 0.4894 | 0.5652 | -0.1548 | -2.55 | 0.9946 | -0.0895 | -1.68 | -0.2365 | -3.29 |

Rule re-read on MSE (B7.1 definition): B9.2-linear, DM t >= 2 on MSE in place of QLIKE's: not met (7 of its conditions fail); B9.2-linear, DM t >= 2 on both QLIKE and MSE: not met (11 of its conditions fail); B9.2-linear, MSE alone (DM t >= 2 and MSE gain >= 2%): not met (8 of its conditions fail); B9.2-gbm, DM t >= 2 on MSE in place of QLIKE's: not met (8 of its conditions fail); B9.2-gbm, DM t >= 2 on both QLIKE and MSE: not met (16 of its conditions fail). (The linear arm keeps its 2% QLIKE gain bar in the first two readings.)
Rule re-read on MSE without the Duan factor: B9.2-linear, DM t >= 2 on MSE in place of QLIKE's: not met (7 of its conditions fail); B9.2-linear, DM t >= 2 on both QLIKE and MSE: not met (11 of its conditions fail); B9.2-linear, MSE alone (DM t >= 2 and MSE gain >= 2%): not met (8 of its conditions fail); B9.2-gbm, DM t >= 2 on MSE in place of QLIKE's: not met (7 of its conditions fail); B9.2-gbm, DM t >= 2 on both QLIKE and MSE: not met (15 of its conditions fail). (The linear arm keeps its 2% QLIKE gain bar in the first two readings.)

### (2) B9.1: H1 with origins from 2018-01-01 (D-B9-18 (1); PREREG 2.5)

| arm | n | first | last | gain | DM | p | Holm (2) p | registered H1 (n, gain, DM, Holm p) | rule met (this reading / registered) |
|---|---|---|---|---|---|---|---|---|---|
| B9.1-s1-logloss | 729 | 2018-01-01 | 2019-12-30 | -0.0002 | -0.05 | 0.5205 | 1.0000 | 730, -0.0004, -0.08, 1.0000 | False / False |
| B9.1-s1-qlike | 729 | 2018-01-01 | 2019-12-30 | -0.0004 | -0.08 | 0.5314 | 1.0000 | 730, -0.0002, -0.04, 1.0000 | False / False |

Family p with this H1 cell (never decides): B9.1-s1-logloss 0.6076 (registered 0.6076), B9.1-s1-qlike 0.5314 (registered 0.5146).

Minutes behind the B9.1 inputs, 2014-01-01..2025-12-08 (D-B9-18 (2)): flag 0 5673839, flag 1 604561 (excluded from the volume and the daily OHLC), flag 2 0, flag 3 0; days with a flag-2 or flag-3 minute: 0 of 4360.

### (3) B9.3 (2): the benchmark as written (verifier finding 3; no change)

B9.3 (2) is decided against har5_cal + the availability dummy (D-B9-15, fixed on synthetic null worlds before the run). Against har5_cal_bc alone, as PREREG B9.3 (2) writes the benchmark, with the arm's own rule (gain >= 2% and one-sided DM p < 0.05 at 1 and 7 days in both BVOL windows):

| cell | n | first | last | gain | DM | p |
|---|---|---|---|---|---|---|
| S1_h1 | 121 | 2024-06-01 | 2024-09-29 | 0.0209 | 1.11 | 0.1341 |
| S2_h1 | 433 | 2024-10-01 | 2025-12-07 | 0.0569 | 3.41 | 0.0004 |
| S1_h7 | 115 | 2024-06-01 | 2024-09-23 | 0.1057 | 0.80 | 0.2127 |
| S2_h7 | 427 | 2024-10-01 | 2025-12-01 | 0.1747 | 3.84 | <0.0001 |

Rule met as written: False (failing: S1_h1_p_lt_.05, S1_h7_p_lt_.05); registered reading: False. The verdict is the same under both benchmarks: the 121-day S1 decides it. D-B9-15 and D-B9-16 are method notes for the program (they apply to every late-starting input and every nested add-on comparison), not B9 results.

### (4) StepM over the whole F-VOL family (D-B9-18 (3); cross-check, Holm stays primary)

One 1-day loss-differential series per member on the F-VOL windows (B7.1's 10 passable arms on each race's common origins, B8's 14 with its hourly arms averaged per day, B9's arms that ran with B9.3-3's weekly 7-day series); 5,000 draws, Romano-Wolf studentized step-down (lib_stats.stepm). Inputs checked: the B7.1 and B8 series rebuilt from their registered forecast files match B7.json / B8.json (max abs. gain diff 5.9e-07, origin counts equal: True); B9's registered StepM was reproduced from the recomputed series (S1 max abs. t diff 0.0e+00; S2 max abs. t diff 1.7e-04).

**S1** (1461 days; members B7 10, B8 14, B9 5; mean block 10.0; rejected at 5%: none): B7.1-c t 2.70 p_adj 0.0830, B7.1-i t 2.44 p_adj 0.1436, B8.4-premium t 2.41 p_adj 0.1526, B7.1-h t 2.20 p_adj 0.2370, B7.1-e t 1.88 p_adj 0.4150, B9.3-1 t 1.34 p_adj 0.8180, B9.2-linear t 1.23 p_adj 0.8656, B8.1-exflow t 1.01 p_adj 0.9538, B9.1-s1-qlike t 0.98 p_adj 0.9576, B7.1-d t 0.89 p_adj 0.9704, B8.4-discount t 0.80 p_adj 0.9792, B8.1-hash t 0.64 p_adj 0.9912, B8.1-fee t 0.66 p_adj 0.9912, B8.2-fomc t 0.34 p_adj 0.9980, B8.3-holiday t 0.08 p_adj 0.9998, B7.1-b t -1.80 p_adj 1.0000, B7.1-g t -2.22 p_adj 1.0000, B7.1-g2 t -2.49 p_adj 1.0000, B7.1-k t -1.92 p_adj 1.0000, B7.1-j2 t -0.84 p_adj 1.0000, B8.1-txtfr t -1.01 p_adj 1.0000, B8.1-adract t -0.66 p_adj 1.0000, B8.2-cpi t -2.67 p_adj 1.0000, B8.2-fomc_next t -1.48 p_adj 1.0000, B8.3-dst t -2.25 p_adj 1.0000, B8.4-intraday-1h t -0.84 p_adj 1.0000, B8.4-intraday-6h t -0.10 p_adj 1.0000, B9.1-s1-logloss t -0.12 p_adj 1.0000, B9.2-gbm t -1.89 p_adj 1.0000.

**S2** (1438 days; members B7 10, B8 14, B9 7; mean block 10.0; rejected at 5%: B7.1-j2, B8.3-holiday): B7.1-j2 t 2.91 p_adj 0.0488, B8.3-holiday t 2.90 p_adj 0.0492, B8.4-premium t 2.37 p_adj 0.1668, B8.4-intraday-6h t 2.27 p_adj 0.2050, B8.1-exflow t 1.75 p_adj 0.5468, B8.1-adract t 1.60 p_adj 0.6620, B9.3-1 t 1.51 p_adj 0.7142, B8.2-cpi t 1.43 p_adj 0.7618, B9.3-3 t 0.67 p_adj 0.9944, B9.3-2 t 0.53 p_adj 0.9968, B9.2-gbm t 0.47 p_adj 0.9984, B7.1-b t -0.80 p_adj 1.0000, B7.1-c t -0.23 p_adj 1.0000, B7.1-d t -1.25 p_adj 1.0000, B7.1-e t -0.52 p_adj 1.0000, B7.1-g t -6.87 p_adj 1.0000, B7.1-g2 t -7.55 p_adj 1.0000, B7.1-k t -7.19 p_adj 1.0000, B7.1-h t -2.85 p_adj 1.0000, B7.1-i t -2.64 p_adj 1.0000, B8.1-txtfr t -1.14 p_adj 1.0000, B8.1-hash t 0.14 p_adj 1.0000, B8.1-fee t -0.69 p_adj 1.0000, B8.2-fomc t -0.40 p_adj 1.0000, B8.2-fomc_next t -1.86 p_adj 1.0000, B8.4-discount t -1.65 p_adj 1.0000, B8.3-dst t -0.01 p_adj 1.0000, B8.4-intraday-1h t -0.11 p_adj 1.0000, B9.1-s1-logloss t -0.25 p_adj 1.0000, B9.1-s1-qlike t 0.02 p_adj 1.0000, B9.2-linear t -0.80 p_adj 1.0000.

## Deviations and interpretations (2.14)

- **D-B9-1 Shared design inherited from B8.** B9's shared design is B8's (PREREG section 12). B8's fixed choices carry over unchanged: the add-on models use the reference's walk-forward Duan factor of the same refit (D-B8-3; the own-factor reading is printed beside every QLIKE arm and never decides), every daily arm is scored from about 2018-01-01 because the reference needs 730 rows from 2016-01-01 (D-B8-18), DM-HLN with HAC lag max(h - 1, 5), Holm primary (D6.2) and the stricter reading of window and horizon conditions as the power table's world (D-L10). b8_addons.py is imported unchanged (its walk, frames, scoring and helpers) and is part of every B9 trial key.
- **D-B9-2 B9.1 rows and halves.** The mag_1d and har5_cal benchmarks have rows from 2016-01-01 and 730 rows of training, so their first forecast origin is 2017-12-31 (target day 2018-01-01). The first half '2014-2019' is scored on origins 2017-12-31..2019-12-30 (n = 730, as L.11's power world) and the second on 2020-01-01..2025-12-07 (window 2020-01-01..2025-12-08). Bitstamp minutes from 2014 feed the rolling regressors. (Corrected in fix round 1: the registered text said the first half is scored from 2018-01-01. PREREG 2.5 scores F-VOL arms from 2018-01-01; the reading with that start, n = 729, is printed under D-B9-18 and changes nothing.)
- **D-B9-3 B9.1 regressors.** PREREG names 'log volume' and 'absolute return' without units: log volume = log of the UTC day's Bitstamp volume in BTC over every minute except the flag-1 zero-volume minutes (flags 0, 2 and 3: traded, repaired and live-recorded; PREREG 2.1 excludes only flag 1 from trade-based features); absolute return = |log close-to-close| of the model frame's own daily close (the RV5 frame for QLIKE, the rv1 frame for log loss). The spread proxies are B5.5's construction (daily OHLC of the same minutes, flag != 1; the pair (t-1, t) assigned to day t, half-spread in bp, negative estimates set to 0) and enter together as one block (the entry has 2 stage-1 tests, not 2 per proxy). The logistic is the bot's magnitude._logit with magnitude.walk's schedule; with no extra column it reproduces magnitude.walk(D, 1).p (asserted on real data). (Corrected in fix round 1: the registered text and the module docstring said 'traded (flag-0) minutes'; the code, daily_ohlcv, has always used flag != 1. The docstring of the registered b9_addons.py is left as run because its SHA-256 is part of every B9 trial key.)
- **D-B9-4 B9.1 pass and stage 2.** Stage-1 pass per arm: in each half gain >= its bar and the Holm-adjusted one-sided DM p over the two stage-1 tests of that half < 0.05 (the power world's per-window reading; 'same sign in both halves' then holds). Stage 2 runs only if both stage-1 arms meet their rules (D-L10). The stage-2 'one block test' is fixed as QLIKE of next-day RV5 (F-VOL's loss) of the stage-1 arm model plus the block against the stage-1 arm model, one-sided DM p < 0.05 and gain > 0 in each half; the block's construction is in the module docstring (VPIN exact and bulk, Roll, Kyle lambda, log Amihud; 0 with an availability dummy before 2017-08-17). The 1-minute klines (about 0.3 GB) are downloaded only when stage 2 runs.
- **D-B9-5 B9.2 residual attention and the GBM.** 'A rolling regression on past data' is fixed as an OLS on the last 365 valid daily rows before t (at least 90) of log trades_t (log volume_t) on [1, log RV5_{t-1}, log Binance volume_{t-1}] (B2.4's regressors and calendar-day lags; B2.4 used an expanding window, as its own entry says). The residuals ab_tr and ab_vol of day t are used at origin t, together as one block; in the linear arm they are 0 where they do not exist (a residual's neutral value; 2.7 and D-B8-2), in the GBM NaN (B7.1 j2). Both horizons (1 and 7 days) must meet the rule (D-L10). The GBM forecasts the log h-day RV5 volatility with the 2.8 settings on the reference's schedule; its variance forecast uses the reference's Duan factor (the D-B8-3 reading: a GBM's own in-sample factor is biased low by its fit and would decide a comparison by itself); the own-factor reading is printed.
- **D-B9-6 Late-starting implied-vol inputs.** DVOL starts on 2021-03-24 and BVOL on 2023-06-20, years after the reference's rows. 2.7's rule (an input that does not exist is 0) is applied with one availability dummy, because 0 is not a neutral value of a log implied vol (B7.1 j1's convention): log iv is 0 and the dummy 0 before the series exists, and the reference's rows and refit schedule are kept, so before the first refit that contains an implied-vol row the add-on model equals its benchmark exactly. After the start a missing value is carried forward at most 2 days (dvolband's FILL_DAYS); a longer gap leaves the row without a forecast. The number of DVOL rows in the fits behind the first scored forecasts and a reading restricted to fits with >= 180 DVOL rows are printed (never decide).
- **D-B9-7 Decision hour and the C11 benchmark.** V7ns decides and trades at D 00:05 UTC (B5's D-B5-2), so 'the last full hour before the core's daily decision' for an origin at the end of day t is the DVOL hourly candle t 23:00-24:00 (its close, the value at t+1 00:00). The C11 V1 benchmark is dvolband's 'DVOL of the day before the origin': the daily candle close of day t-1 (the value at t 00:00), a full day older. The candle convention (tick = the candle's start) is checked: the 23:00 hourly close equals the same day's daily close. BVOL (arm 2) is read at the decision hour as the last index tick of day t (23:59:59).
- **D-B9-8 B9.3 (1) band and pass reading.** The 1-day band is the C11 FHS band: past 1-day engine-close log returns divided by the implied daily vol at their own origin, the 10th and 90th percentiles over the last 730 days of closed windows (at least 200), times today's implied daily vol: decision-hour iv for the arm, day-before iv for the benchmark, on the origins where both exist. C11's 1-day training rule is not documented (only its 7- and 30-day rules are), so its 7-day rule is used. The bar text needs QLIKE gain >= 3% with DM t >= 3.8 in both DVOL windows and an interval-score gain >= 3%; the power table's world also required the interval-score DM t >= 3.8 in both windows. That stricter reading decides; the bar-text reading is printed.
- **D-B9-9 B9.3 (2) windows.** 'Walk-forward from 2024-06' is read as scoring from 2024-06-01 on the BVOL windows of 2.3 (S1 2024-06-01..2024-09-30, as L.11's 120 days; S2 2024-10-01..2025-12-08), with the BVOL coefficient fitted on the reference's schedule from 2023-06-20 (about a year of BVOL rows behind the first scored forecast, printed). Both horizons and both windows must meet the rule.
- **D-B9-10 B9.3 (3) construction.** Decided at 7 days on non-overlapping 7-day origins (the pass text and L.11's world); the 30-day band is reported on non-overlapping 30-day origins and never decides (forecast_science-H11 is merged as a secondary). 'Beats both benchmarks' needs both metrics named (CRPS and IS80) against both benchmarks in both DVOL windows (the stricter reading). The combination and DVOL-FHS use the decision-hour DVOL (the entry's subject), so the arm isolates the combination; DVOL-FHS with C11's day-before DVOL is printed beside. The trailing IV/RV ratio is the 90-day mean of the implied daily vol over the 90-day mean of sqrt(RV5). FHS training follows C11 (7 days: the last 730 days of closed windows, at least 200; 30 days: all closed windows, at least 60) on the common origins where all three sigmas exist; DM-HLN with h = 1 (lag 5) on the non-overlapping series.
- **D-B9-11 F-VOL family complete.** B9 is the last F-VOL batch, so the family test is final: Holm over F-VOL's 32 passable members (B7.1's 10 at the larger of their S1 / S2 family p, B8's 14 at their recorded family p, B9's 8; an arm that did not run at p = 1; B7.1 j1 cannot pass). An arm's family p is the largest one-sided p over the cells its pass needs. The final Holm values of the B7.1 and B8 members are printed; no B7 or B8 verdict depends on them (every B7.1 and B8 F-VOL arm failed its own rule).
- **D-B9-12 Survivor checks.** 2.11 (a) and (d) run only for an arm whose own rule is met (kill-only). (a): the add-on circularly shifted by a random 30-365 days (200 draws), the pooled gain on every required cell (2018-01-01..2025-12-08; DVOL arms from 2021-03-24, BVOL from 2024-06-01) above the placebo's 95th percentile. (d): rows from 2014 / 2016 / 2018 x lookbacks x0.5 / x1 / x1.5 where the arm has one (B9.2's 365-day attention window, B9.3-1's 730-day band window, B9.3-3's VRP and band windows, B9.1-s2's 50-bucket VPIN window); >= 70% of the specifications positive on every required cell. Cost levels and decision hours do not apply to a volatility forecast.
- **D-B9-13 S3.** S3 (2025-12-09..2026-12-08) is computed for every arm (descriptive; the kill applies only to candidates), so one vault_open trial is counted (vault_2025: B9). B9.3's S3 is doubly contaminated (C11 also used 2025-12..2026-11) and is labelled so. Binance daily klines for 2026-12-01..08 and BVOL days 2025-12-09..2026-12-08 were downloaded for S3 only.
- **D-B9-15 Availability dummy in the benchmark.** Found on synthetic data before the run (12 null worlds: real BVOL, DVOL and Binance inputs against bootstrapped Bitstamp outcomes). With the late-input treatment of D-B9-6, the availability dummy alone acts as a free intercept for the years after the input starts: HAR + dummy against har5_cal_bc gave DM t from -13 to +31 and QLIKE gains up to 7% in null worlds, and B9.3 (2) as written (HAR + log BVOL + dummy against har5_cal_bc) gave t up to 13 and gains up to 6.8%, with one null world meeting the 1-day part of its rule. With the same dummy in the benchmark (HAR + log BVOL + dummy against HAR + dummy), the null DM t had SD 0.9 to 2.3 and no null world met the rule. So every arm with an availability dummy is judged against its benchmark plus the same dummy: B9.3 (2) against har5_cal + dummy, and B9.1-s2 against the stage-1 arm model + dummy (B9.3 (1) already has the dummy on both sides). The comparison with har5_cal_bc as written, and the dummy alone against har5_cal_bc, are printed for B9.3 (2) and never decide.
- **D-B9-16 DM t of nested add-ons with a level shift (method note).** The same null worlds showed that when two add-on models differ by a nearly constant level (slightly different fitted coefficients, constant within each 90-row refit block), the DM t mostly measures the window's forecast bias (the mean of 1 - RV/f), not the add-on's information, so its null spread is wide: for B9.3 (1) (decision-hour vs day-before DVOL, both with the dummy) the DM t had SD 3.2 in S1 and 4.9 in S2 across 12 null worlds (fixed-b HAC, b = 0.1, about halves it). The null QLIKE gains stayed small (largest 1.4%), so the 3% gain bar, not the t >= 3.8 hurdle, is what blocks false passes there, and no null world met B9.3 (1)'s full rule; the interval-score comparison behaved (t SD 1.0 to 1.2). B9.2's linear and GBM arms behaved (t SD 1.0 to 1.6; no null world met either rule). The pre-registered DM-HLN test is kept as written; this note is the reason a large DM t on a small gain carries little weight in the reading.
- **D-B9-14 BVOL loader.** lib.bvol() keeps every index tick of every day in memory (about 100 million rows for 2023-06..2026-12), so B9 reads the daily files one at a time and keeps the last tick of each day (derived cache cache/b9_bvol_last.csv; the zips stay in the download cache). lib.py was not edited.
- **D-B9-17 MSE of log RV for B9.2 (fix round 1, verifier finding 1).** PREREG B9.2's Metric line reads 'QLIKE and MSE of log RV; DM-HLN'. The registered run computed and reported only QLIKE and logged no deviation for leaving MSE out. Added in fix round 1 (b9_fix1.py): the B9.2 forecasts were recomputed with the registered module's own functions and reproduced every registered S1 / S2 QLIKE cell (max abs. diff 0.0e+00); MSE of log RV was then scored on the same origins with B7.1's definition (b7_forecasts.eval_race, the only earlier F-VOL implementation): (log RV - log f)^2 with f the same Duan-corrected variance forecast that QLIKE scores, relative gain and one-sided DM-HLN as for QLIKE. The log forecast without the Duan factor is printed beside. MSE is read as a secondary metric (as B7.1: QLIKE primary, MSE of log RV5 secondary), and the pass's DM t is QLIKE's, as fixed in the module docstring before the run. That reading decides. The rule was also re-read with the DM t on MSE in place of QLIKE's, with both t, and on MSE alone, for both MSE definitions; no arm meets its rule under any of them, so no verdict depends on the reading.
- **D-B9-18 Window start of B9.1 H1 and the minute flags (fix round 1, verifier finding 4).** (1) The registered H1 cells of both stage-1 arms start at the first forecast origin 2017-12-31 (target day 2018-01-01), one origin before PREREG 2.5's '(F-VOL arms) scored only from 2018-01-01'. This is the same one-origin difference as B8's D-B8-20. The registered numbers stand (they decided). The 2.5-consistent cells (origins 2018-01-01..2019-12-30) are printed under Fix round 1 with each stage-1 rule re-read; rule changes: none. (2) Minutes behind the B9.1 inputs (2014-01-01..2025-12-08): flag 0 5673839, flag 1 604561 (excluded), flag 2 0, flag 3 0; days with a flag-2 or flag-3 minute 0 of 4360. No flag-2 or flag-3 minute exists in these dates, so 'flag 0' and 'flag != 1' select the same minutes there: the erratum is textual and nothing was recomputed for it. (3) The registered StepM cross-check covered B9's arms only. A StepM over the whole F-VOL family (29 members with a series in S1, 31 in S2) is added under Fix round 1 as a cross-check; Holm stays primary (D6.2).
- **D-B9-19 Label of the gated stage 2 (fix round 1, verifier finding 2).** The registered run wrote verdicts['B9.1-s2'].status = 'failed' (its verdict text already said 'not run'), while PREREG 2.12 records a gated arm as 'not run' with its reason. B9.json's verdict is relabelled 'not run (gated by stage 1)'; the registered label is kept beside it (status_registered_run). The trial register already had it archived with the reason (registered, archived), so it was not touched. Its F-VOL family p stays 1 (an arm that did not run, D-B9-11).

## Trial records (2.9)

| time (UTC) | kind | family | name | status | sr | n | key (first 16) | note |
|---|---|---|---|---|---|---|---|---|
| 2026-12-17 07:12:36 | test | F-VOL | B9.1-s1-logloss microstructure_orderflow-H11V: batch B9 (HAR | registered |  |  | eafad1aa66804985 |  |
| 2026-12-17 07:12:36 | test | F-VOL | B9.1-s1-qlike microstructure_orderflow-H11V: batch B9 (HAR a | registered |  |  | e24829d5e6c6922d |  |
| 2026-12-17 07:12:36 | test | F-VOL | B9.1-s2 microstructure_orderflow-H11V: batch B9 (HAR add-ons | registered |  |  | 73e07d5a40c87556 |  |
| 2026-12-17 07:12:36 | test | F-VOL | B9.2-linear sentiment_attention_news-H1: batch B9 (HAR add-o | registered |  |  | 8ac50aa54f28c050 |  |
| 2026-12-17 07:12:36 | test | F-VOL | B9.2-gbm sentiment_attention_news-H12V (merged): batch B9 (H | registered |  |  | 5b34c5d98fc2d44e |  |
| 2026-12-17 07:12:36 | test | F-VOL | B9.3-1 forward_data_plan-H2: batch B9 (HAR add-ons from new  | registered |  |  | baff3ff8374e45d3 |  |
| 2026-12-17 07:12:36 | test | F-VOL | B9.3-2 forward_data_plan-H2: batch B9 (HAR add-ons from new  | registered |  |  | a8c4e265936bc23b |  |
| 2026-12-17 07:12:36 | test | F-VOL | B9.3-3 forward_data_plan-H2: batch B9 (HAR add-ons from new  | registered |  |  | 1a59af54db7201c4 |  |
| 2026-12-17 07:12:36 | research | infrastructure | batch B9: shared inputs, the har5_cal_bc and mag_1d referenc | registered |  |  | ea1947763151a46b |  |
| 2026-12-17 07:13:20 | test | F-VOL | B9.1-s1-logloss microstructure_orderflow-H11V: batch B9 (HAR | ran | -0.2731 | 2898 | eafad1aa66804985 | B9 run |
| 2026-12-17 07:13:20 | test | F-VOL | B9.1-s1-logloss microstructure_orderflow-H11V: batch B9 (HAR | failed | -0.2731 | 2898 | eafad1aa66804985 | own rule not met: H1_gain_ge_0.01, H1_holm2_p_lt_.05, H2_gain_ge_0.01, H2_holm2_p_lt_.05; label descriptive-shadow |
| 2026-12-17 07:13:20 | test | F-VOL | B9.1-s1-qlike microstructure_orderflow-H11V: batch B9 (HAR a | ran | -0.0365 | 2898 | e24829d5e6c6922d | B9 run |
| 2026-12-17 07:13:20 | test | F-VOL | B9.1-s1-qlike microstructure_orderflow-H11V: batch B9 (HAR a | failed | -0.0365 | 2898 | e24829d5e6c6922d | own rule not met: H1_gain_ge_0.02, H1_holm2_p_lt_.05, H2_gain_ge_0.02, H2_holm2_p_lt_.05; label descriptive-shadow |
| 2026-12-17 07:13:20 | test | F-VOL | B9.1-s2 microstructure_orderflow-H11V: batch B9 (HAR add-ons | archived |  |  | 73e07d5a40c87556 | not run: stage 1 did not pass (both stage-1 arms must meet their rules; PREREG B9.1 and D-L10); the 1-minute klines were |
| 2026-12-17 07:13:20 | test | F-VOL | B9.2-linear sentiment_attention_news-H1: batch B9 (HAR add-o | ran | -2.1122 | 2898 | 8ac50aa54f28c050 | B9 run |
| 2026-12-17 07:13:20 | test | F-VOL | B9.2-linear sentiment_attention_news-H1: batch B9 (HAR add-o | failed | -2.1122 | 2898 | 8ac50aa54f28c050 | own rule not met: S1_h1_dm_ge_2, S1_h1_gain_ge_.02, S2_h1_dm_ge_2, S2_h1_gain_ge_.02, S1_h7_dm_ge_2, S2_h7_dm_ge_2, S2_h |
| 2026-12-17 07:13:20 | test | F-VOL | B9.2-gbm sentiment_attention_news-H12V (merged): batch B9 (H | ran | -2.0449 | 2898 | 5b34c5d98fc2d44e | B9 run |
| 2026-12-17 07:13:20 | test | F-VOL | B9.2-gbm sentiment_attention_news-H12V (merged): batch B9 (H | failed | -2.0449 | 2898 | 5b34c5d98fc2d44e | own rule not met: S1_h1_vs_gbm0_dm_ge_2, S1_h1_vs_har_dm_ge_2, S2_h1_vs_gbm0_dm_ge_2, S2_h1_vs_har_dm_ge_2, S1_h7_vs_gbm |
| 2026-12-17 07:13:20 | test | F-VOL | B9.3-1 forward_data_plan-H2: batch B9 (HAR add-ons from new  | ran | 0.4827 | 1720 | baff3ff8374e45d3 | B9 run |
| 2026-12-17 07:13:20 | test | F-VOL | B9.3-1 forward_data_plan-H2: batch B9 (HAR add-ons from new  | failed | 0.4827 | 1720 | baff3ff8374e45d3 | own rule not met: S1_qlike_gain_ge_.03, S1_qlike_dm_t_ge_3.8, S1_is_gain_ge_.03, S1_is_dm_t_ge_3.8_powerworld, S2_qlike_ |
| 2026-12-17 07:13:20 | test | F-VOL | B9.3-2 forward_data_plan-H2: batch B9 (HAR add-ons from new  | ran | -1.8186 | 555 | a8c4e265936bc23b | B9 run |
| 2026-12-17 07:13:20 | test | F-VOL | B9.3-2 forward_data_plan-H2: batch B9 (HAR add-ons from new  | failed | -1.8186 | 555 | a8c4e265936bc23b | own rule not met: S1_h1_gain_ge_.02, S1_h1_p_lt_.05, S1_h7_gain_ge_.02, S1_h7_p_lt_.05; label descriptive-shadow (a prio |
| 2026-12-17 07:13:20 | test | F-VOL | B9.3-3 forward_data_plan-H2: batch B9 (HAR add-ons from new  | ran | -1.7251 | 202 | 1a59af54db7201c4 | B9 run |
| 2026-12-17 07:13:20 | test | F-VOL | B9.3-3 forward_data_plan-H2: batch B9 (HAR add-ons from new  | failed | -1.7251 | 202 | 1a59af54db7201c4 | own rule not met: S1_crps_vs_har_p_lt_.05, S1_crps_vs_dvol_p_lt_.05, S1_is80_vs_har_p_lt_.05, S1_is80_vs_dvol_p_lt_.05,  |
| 2026-12-17 07:13:20 | research | infrastructure | batch B9: shared inputs, the har5_cal_bc and mag_1d referenc | ran |  |  | ea1947763151a46b | B9 shared inputs and references |
| 2026-12-17 07:13:20 | vault_open | vault_2025 | vault opened: research_V0.11 B9 | ran |  |  | vault_open|resea |  |
| 2026-12-17 09:13:03 | research | infrastructure | batch B9 fix round 1: MSE of log RV for B9.2, one-origin H1  | registered |  |  | 301f9399ce80a064 | infrastructure of batch B9 fix round 1 (D-L7 convention): reproduction of registered B9.1 / B9.2 forecasts, MSE of log R |
| 2026-12-17 09:13:47 | research | infrastructure | batch B9 fix round 1: MSE of log RV for B9.2, one-origin H1  | ran |  |  | 301f9399ce80a064 | B9 fix round 1: reproduction max abs diff B9.2 0.00e+00, B9.1 0.00e+00; MSE readings met: False; H1 rule changes: none |

Every arm was registered before the run (status registered) and updated after it (ran, then passed or failed, with sr = its decision t (the smallest DM t over its required cells) and n = scored origins); B9.1-s2, gated by stage 1, got an archived line with the reason (as B8.2-guard). C11's 3 horizon trials (B9.3 arm 1 seen) are batch L's earlier-trial lines (earlier|C11|0..2) and were not registered again. Fix round 1 added one infrastructure record (registered, then ran; family 'infrastructure', not a hypothesis test, D-L7 convention as B6's and B8's fix rounds): it reran no arm and scored no S3 row.

## Files

- research_V0.11/b9_addons.py (all of B9, the report writer included; imports b8_addons.py unchanged)
- out/B9/B9.json (every number), out/B9/RESULTS_B9.md, out/B9/run_log.txt, out/B9/B9_daily_forecasts_h1.csv.gz (har5_cal_bc and the 1-day add-on models), out/B9/B9_1_logistic_probs.csv.gz (mag_1d, the B9.1 benchmark and arm probabilities), out/B9/B9_3_3_band_losses_h7.csv.gz (7-day CRPS and IS80 per origin and source)
- research_V0.11/b9_fix1.py (fix round 1: the MSE of log RV, the H1 reading, the whole-F-VOL StepM, the relabel and this report), out/B9/run_log_fix1.txt

## Verification log

| # | severity | finding | outcome | where |
|---|---|---|---|---|
| 1 | minor | B9.2's pre-registered secondary metric 'MSE of log RV' (PREREG B9.2 Metric) was never computed or reported, and no deviation was logged. | Fixed. MSE of log RV computed for both arms, both horizons, S1 and S2 (and GBM without attention vs har5_cal_bc), with B7.1's definition and without the Duan factor, after reproducing the registered B9.2 forecasts (max abs. diff 0.0e+00). Logged as D-B9-17. No arm meets its rule under any MSE reading (confirmed); verdicts unchanged (both failed). The no-Duan columns agree with the verifier's own recomputation (GBM with vs without attention: S1_h1 -4.1% (DM -2.21), S2_h1 +3.1% (DM 2.06), S1_h7 -11.1% (DM -2.45), S2_h7 +0.1% (DM 0.03)). | Fix round 1 (1); D-B9-17; B9.json fix_round_1.mse_b92 |
| 2 | minor | B9.1-s2 was shown as 'failed' in the verdict table and in B9.json, while PREREG 2.12 records a gated arm as 'not run' with its reason. | Fixed. B9.json verdicts['B9.1-s2'].status is now 'not run (gated by stage 1)' (registered label kept beside as status_registered_run); the verdict table and the summary say so. The trial register line was already 'archived' with the reason; family p stays 1. | Verdict table; Summary; D-B9-19; B9.json verdicts |
| 3 | minor | B9.3 (2)'s benchmark was changed from 'HAR alone' to 'HAR + availability dummy' (D-B9-15). | No change needed (as the verifier says). The literal comparison is now read against the arm's own rule: met False (S1 fails at both horizons), so the verdict is the same under both benchmarks. D-B9-15 and D-B9-16 are flagged for the coordinator as program-level method notes, not B9 results. | Fix round 1 (3); Reading |
| 4.1 | minor | D-B9-2 said B9.1 H1 is scored from 2018-01-01; the first scored origin is 2017-12-31 (n = 730). | Fixed. D-B9-2 corrected. The registered cells stand; the PREREG 2.5-consistent H1 cells (origins from 2018-01-01, n = 729) are printed with both stage-1 rules re-read: rule changes none. Logged as D-B9-18 (1). | D-B9-2; D-B9-18; Fix round 1 (2) |
| 4.2 | minor | D-B9-3 and the docstring said log volume uses 'traded (flag-0) minutes', but the code uses flag != 1 (flags 0, 2, 3), which is what PREREG 2.1 prescribes. | Fixed in RESULTS (D-B9-3 corrected; the spread proxies' daily OHLC uses the same minutes). The registered b9_addons.py docstring is left as run because its SHA-256 is part of every B9 trial key; the correction is recorded here and in b9_fix1.py. The minute counts by flag show no flag-2 or flag-3 minute in 2014-01-01..2025-12-08 (flag 0 5673839, flag 1 604561), so the two descriptions select the same minutes there and no number changes. | D-B9-3; D-B9-18 (2); Fix round 1 (2) |
| 4.3 | minor | The StepM cross-check covers only B9's arms, not all of F-VOL. | Done (optional fix). A StepM over the whole F-VOL family was added (S1 29 members, S2 31), with inputs checked against the registered files. Rejections at 5%: S1 none; S2 B7.1-j2, B8.3-holiday (B7.1-j2: S2 t 2.91, p_adj 0.0488; B7.1-j2 was already rejected in S2 by B7's own StepM (1 day, p_adj 0.0055) and failed its own rule (every S1 condition, 'j2 beats j1' in both windows and the 7-day PBO bar); B8.3-holiday: S2 t 2.90, p_adj 0.0492; B8.3-holiday was already rejected in S2 by B8's own StepM (p_adj 0.0278) and failed its own rule (the pre-2021-11 sign, D-B8-8)). Holm stays primary (D6.2); no verdict depends on it. | Fix round 1 (4); D-B9-18 (3) |

Final arm verdicts after fix round 1 (unchanged): B9.1-s1-logloss failed; B9.1-s1-qlike failed; B9.1-s2 not run (gated by stage 1); B9.2-linear failed; B9.2-gbm failed; B9.3-1 failed; B9.3-2 failed; B9.3-3 failed.
