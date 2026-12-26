# RESULTS_B8: batch B8, HAR add-ons from data on disk (research_V0.11)

PREREG.md SHA-256 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab before the run and 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab after it (out/prereg.sha256; unchanged). Registered run on real data, ended 2026-12-17 06:01:41 UTC, 157.9 s, one process. Code SHA-256 (first 12): lib.py 1bd103fe755d, lib_stats.py 369b25b70471, lib_engine.py 0c0075eeccf5, b8_addons.py 51db1256e58b, magnitude.py 39e7e98387e3, macro.py 2262ef06789a, histstore.py a256edc9792b, trials.py 617a975b72f5. lib*.py are batch L's (not edited). Development used synthetic minutes (a stationary bootstrap of whole days of demeaned 1-minute returns) and a throw-away register (2.13); the registered run ran once. It reads S3 outcomes, so one vault_open trial is counted (vault_2025: B8).

Input checks inside the run (no outcome printed): RV5 rebuilt here equals lib.rv5_daily (max rel. diff 0.0000 on 4724 days); the 24 hourly RVs of a day sum to its RV5 (max rel. diff 4.44e-16); the engine close equals lib.daily_close('engine'); the har5_cal_bc reference recomputed here equals lib.har_benchmark (max rel. diff h=1 0.0000, h=7 0.0000). Hourly rows 95881, hours at the 1e-8 floor 164, hourly refits 37. USDT basis: 4742212 matched minutes, 3392 days with a median, Binance minutes to 2026-11-30 23:59. Coin Metrics to 2026-05-23.

Program error rates (D6.4, printed beside every family verdict): FDR 0.000, FWER 0.000 with Holm primary (D6.2); the tighter gate does not apply. Every S3 number is read with the D6.3 contamination discount: an S3 t below 2.59 (K = 145) is consistent with selection noise.

Fix round 1 (adversarial verification: three minor findings; 2026-12-17 08:56:53 UTC; code b8_fix1.py 9579465f5914, b8_addons.py unchanged; PREREG hash checked again): the event guard is relabelled 'not run (gated)', the alternative reading of B8.3's 'same sign before' is stated and not adopted, and the one-origin difference in window starts is logged (D-B8-20) with both conventions printed; no verdict changed. See 'Fix round 1' and 'Verification log'.

## Summary

- Passed: none. Pending the rest of F-VOL (B9): none. Every other arm failed (or, for the event guard, did not run).
- **B8.1**: txtfr failed; exflow failed; adract failed; hash failed; fee failed.
- **B8.2**: cpi failed; fomc failed; fomc_next failed; guard not run (gated).
- **B8.3**: holiday failed; dst failed.
- **B8.4**: premium failed; discount failed; intraday-1h failed; intraday-6h failed; tail failed.

## Reading

Nothing in B8 passed, so nothing new enters the forward vault or the bot from this batch: mag_1d_cal and har5_cal_bc stay as they are, no calendar, on-chain or USDT term becomes a weight-0 source, the crash monitor gets no USDT discount flag, and the event guard was not run. Most B8 forecast arms were powered (0.75 to 0.98 at an effect of interest of a 3% QLIKE gain), so these are informative fails for effects of that size: the measured gains are mostly well under 1%.

- **B8.1 (on-chain add-ons).** No add-on reaches a Holm-adjusted p below 0.05 in any of the three sub-samples (the smallest is 0.2152, the exchange-flow term in 2021-03+). The exchange net-flow term is the only one positive in all three (gains 0.0083, 0.0078, 0.0094; DM 1.26 to 1.72), well short of the bar. The seen TxTfrCnt term loses in every sub-sample (DM -1.02, -1.23, -1.48), as V0.06's TxCnt change did. At 7 days (secondary) the flow, AdrActCnt and hash terms show small positive gains (largest DM 2.49, hash in 2021-03+), the opposite of the hypothesis's 'not at longer horizons'; nothing is claimed from it. PBO across the five add-ons (reference) 0.244.
- **B8.2 (CPI and FOMC days).** The CPI-day dummy hurts in S1 (gain -0.0020, DM -2.40) and helps a little in S2 (gain 0.0034, p 0.0666, above 0.05/3); the FOMC-day and day-after dummies add nothing. So the bot's scheduled-macro volatility effect (R23) does not show up as a day-level HAR gain over har5_cal_bc on 2018-2025, and the event guard, which runs only if a dummy passes, was not run (registered, archived with the reason, not counted in N).
- **B8.3 (1), NYSE closures: a near miss, recorded as a fail.** After November 2021 the next-day closure dummy lowers QLIKE by 0.0066 (DM 2.96, p 0.0016 < 0.025), above every one of the 1,000 pseudo-holiday sets (their 95th percentile 0.0010), and closures have lower RV5 than matched open weekdays of the same month (log difference -0.5875, SE 0.1304). The rule also asks for the same sign before November 2021, and the pre-sample gain is -0.0001 (DM -0.15): essentially zero but not positive (the pre-sample contrast is -0.1663, SE 0.1539). Under the pre-registered rule this is a fail, and no variant is retried here (2.12). Its F-VOL family condition would have been pending B9 (Holm over the 24 F-VOL arms run so far 0.0374, Bonferroni over 33 0.0515); the StepM cross-check gives it p_adj 0.0278 in S2. S3 (kill-only, descriptive) has a gain of 0.0181 (DM t 3.43); S3 cannot make a test pass. The pattern fits the break the hypothesis itself names (an effect that appears after November 2021); confirming it would need a new mechanism statement and a new PREREG, judged forward. A second reading of 'with the same sign before' was raised by the verifier: the sign of the matched-date contrast, which does agree before November 2021 (-0.1663, SE 0.1539, against -0.5875 after); under it the arm's own rule would read met, and the arm would have gone on to the specification curve (2.11 d) and a family condition pending B9 (at most 'ran', never 'passed' in B8). The registered reading (the sign of the QLIKE gain, D-B8-8) was fixed before the run and is kept, so the fail stands (Verification log 2). The sign of the pre-sample gain does not depend on the start: from the first forecast origin (2017-12-31) it is -0.00013 (DM -0.19) (D-B8-20).
- **B8.3 (2), New York vs UTC hour-of-day terms.** The DST-aware terms do not beat UTC terms (post gain -0.0002, DM -0.19; pre -0.0035). The real calendar does beat 998 of 1,000 DST-like calendars (95th percentile -0.0018, median -0.0042), so the intraday volatility pattern does move with New York's clock change, but the UTC model's hour terms and lagged-volatility terms capture it about as well.
- **B8.4 daily (USDT premium and discount).** Neither signed term reaches the 2% gain bar in any sub-period at either horizon. The premium term is small but consistent (1-day gains 0.0034, 0.0019, 0.0015; Holm p < 0.05 at both horizons in 2020-2022). The discount term has one large 7-day effect in 2023-2025 (gain 0.0083, DM 5.06) with a 1-day loss in the same period. No sub-period counts, also under the 1-day-only reading.
- **B8.4 intraday.** The 1-hour and 6-hour basis changes add nothing to the intraday HAR-RV (pooled gains -3.87e-05 and 2.43e-05); the 6-hour arm's 2022-2025 p (0.0127) is not matched in 2018-2021, and neither arm exceeds its placebo around 2024-01-11.
- **B8.4 tail (USDT discount > 1%; descriptive-shadow).** 87 discount days in 6 30-day clusters (1 in 2017, 61 in 2018, 25 in 2019 and none after 2019-06-28, counted after the run from the same daily medians), 13 seven-day falls of more than 15% against 4.07 expected: ratio 3.19 (window-rate ratio 4.15), exact Poisson lower bound 7.69 above the expected count, but the cluster-bootstrap 95% CI (0.00 to 6.75) includes 1 because the events sit in two clusters (late January 2018, and mid-November to early December 2018); p 0.0942. Fail. Under the literal formula of PREREG (D-B8-1) the event set differs (34 days, 2 events, ratio 1.54). S3 has no discount day (S3 kill not applicable).
- **Methods found on synthetic data before the run** (D-B8-3, D-B8-16): with each add-on model's own Duan factor, null add-ons won or lost by the factor alone (DM t up to 10), so the reference's factor is applied to every add-on model (the own-factor reading is printed and changes no verdict: every arm fails under it too); and lib_stats.spa returns p = 0 instead of 1 when no member beats its benchmark (B8 corrects it locally; the guard did not run, so no B8 number depends on it). The second point is reported for the coordinator: a family gate where every member is worse than its benchmark reads p = 0 in lib.

## Verdict

| arm | hypothesis | family | power label (L.11) | power at delta* | verdict | why | family condition | S3 | consequence |
|---|---|---|---|---|---|---|---|---|---|
| B8.1-txtfr | onchain_valuation-H13V | F-VOL | descriptive-shadow | 0.111 | **failed** | own rule not met: A_holm5_p_lt_.05, A_seen_dm_t_ge_3.8, B_holm5_p_lt_.05, B_seen_dm_t_ge_3.8, C_holm5_p_lt_.05, C_seen_dm_t_ge_3.8 | not met | not reached (rule not met); S3 sign not the same | recorded |
| B8.1-exflow | onchain_valuation-H13V | F-VOL | powered | 0.809 | **failed** | own rule not met: A_holm5_p_lt_.05, B_holm5_p_lt_.05, C_holm5_p_lt_.05 | not met | not reached (rule not met); S3 sign same | recorded |
| B8.1-adract | onchain_valuation-H13V | F-VOL | powered | 0.809 | **failed** | own rule not met: A_holm5_p_lt_.05, B_holm5_p_lt_.05, C_holm5_p_lt_.05 | not met | not reached (rule not met); S3 sign same | recorded |
| B8.1-hash | onchain_valuation-H13V | F-VOL | powered | 0.809 | **failed** | own rule not met: A_holm5_p_lt_.05, B_holm5_p_lt_.05, C_holm5_p_lt_.05 | not met | not reached (rule not met); S3 sign not the same | recorded |
| B8.1-fee | onchain_valuation-H13V | F-VOL | powered | 0.809 | **failed** | own rule not met: A_holm5_p_lt_.05, B_holm5_p_lt_.05, C_holm5_p_lt_.05 | not met | not reached (rule not met); S3 sign same | recorded |
| B8.2-cpi | seasonality_calendar-H4 | F-VOL | powered | 0.902 | **failed** | own rule not met: S1_p_lt_.05/3, S1_gain_pos, S2_p_lt_.05/3 | not met | not reached (rule not met); S3 sign not the same | recorded |
| B8.2-fomc | seasonality_calendar-H4 | F-VOL | powered | 0.902 | **failed** | own rule not met: S1_p_lt_.05/3, S2_p_lt_.05/3, S2_gain_pos | not met | not reached (rule not met); S3 sign not the same | recorded |
| B8.2-fomc_next | seasonality_calendar-H4 | F-VOL | powered | 0.902 | **failed** | own rule not met: S1_p_lt_.05/3, S1_gain_pos, S2_p_lt_.05/3, S2_gain_pos | not met | not reached (rule not met); S3 sign same | recorded |
| B8.2-guard | seasonality_calendar-H4 | F-SLEEVE | descriptive-shadow | 0.000 | **not run (gated)** | not run (gated): no B8.2 dummy met its own rule, and PREREG B8.2 runs the guard only if a dummy passes; trial register: archived with the reason (not counted in N) | - | - | recorded |
| B8.3-holiday | seasonality_calendar-H16V | F-VOL | powered | 0.972 | **failed** | own rule not met: pre_gain_pos | pending B9 | not reached (rule not met); S3 sign same | recorded |
| B8.3-dst | seasonality_calendar-H16V | F-VOL | powered | 0.967 | **failed** | own rule not met: post_p_lt_.05/2, pre_gain_pos | not met | not reached (rule not met); S3 sign same | recorded |
| B8.4-premium | books_crypto-H13V | F-VOL | powered | 0.748 | **failed** | own rule not met: P1_counts_both_horizons, P2_counts_both_horizons, P3_counts_both_horizons, at_least_2_of_3 | not met | not reached (rule not met); S3 sign same | recorded |
| B8.4-discount | books_crypto-H13V | F-VOL | powered | 0.748 | **failed** | own rule not met: P1_counts_both_horizons, P2_counts_both_horizons, P3_counts_both_horizons, at_least_2_of_3 | not met | not reached (rule not met); S3 sign not the same | recorded |
| B8.4-intraday-1h | books_crypto-H13V | F-VOL | powered | 0.979 | **failed** | own rule not met: H1_holm2_p_lt_.05, H1_gain_pos, H2_holm2_p_lt_.05, H2_gain_pos, pool_gain_gt_placebo_q95 | not met | not reached (rule not met); S3 sign not the same | recorded |
| B8.4-intraday-6h | books_crypto-H13V | F-VOL | powered | 0.979 | **failed** | own rule not met: H1_holm2_p_lt_.05, H1_gain_pos, pool_gain_gt_placebo_q95 | not met | not reached (rule not met); S3 sign same | recorded |
| B8.4-tail | books_crypto-H13V | F-CRASH | descriptive-shadow | 0.035 | **failed** | own rule not met: ci95_excludes_1 | not met | S3 kill not applicable (no discount day in S3) | recorded |

## Family tests

**F-VOL** (Holm primary, D6.2; members run so far: 24 = B7.1's 10 passable arms + B8's 14; B9 not run). An arm's family p is the largest one-sided p over the cells its pass needs (D-B8-12).

| arm | family p | cells | Bonferroni x 33 | Holm over the arms run so far | status |
|---|---|---|---|---|---|
| B8.1-txtfr | 0.9301 | A 0.8462, B 0.8905, C 0.9301 | 1.0000 | 1.0000 | not met |
| B8.1-exflow | 0.1041 | A 0.1041, B 0.1011, C 0.0430 | 1.0000 | 1.0000 | not met |
| B8.1-adract | 0.7281 | A 0.7281, B 0.0454, C 0.5227 | 1.0000 | 1.0000 | not met |
| B8.1-hash | 0.5793 | A 0.2325, B 0.5793, C 0.0840 | 1.0000 | 1.0000 | not met |
| B8.1-fee | 0.9047 | A 0.2325, B 0.9047, C 0.7465 | 1.0000 | 1.0000 | not met |
| B8.2-cpi | 0.9918 | S1 0.9918, S2 0.0666 | 1.0000 | 1.0000 | not met |
| B8.2-fomc | 0.6593 | S1 0.3668, S2 0.6593 | 1.0000 | 1.0000 | not met |
| B8.2-fomc_next | 0.9580 | S1 0.9317, S2 0.9580 | 1.0000 | 1.0000 | not met |
| B8.3-holiday | 0.0016 | post 0.0016 | 0.0515 | 0.0374 | pending B9 |
| B8.3-dst | 0.5740 | post 0.5740 | 1.0000 | 1.0000 | not met |
| B8.4-premium | 0.3017 | P1 0.6085, P2 0.0071, P3 0.3017 | 1.0000 | 1.0000 | not met |
| B8.4-discount | 0.6559 | P1 0.4184, P2 0.6559, P3 0.9521 | 1.0000 | 1.0000 | not met |
| B8.4-intraday-1h | 0.7881 | H1 0.7881, H2 0.5417 | 1.0000 | 1.0000 | not met |
| B8.4-intraday-6h | 0.5395 | H1 0.5395, H2 0.0127 | 1.0000 | 1.0000 | not met |

B7.1 members at their recorded p (max of S1, S2; out/B7/B7.json): B7.1-b 0.9598, B7.1-c 0.8842, B7.1-d 0.8986, B7.1-e 0.9666, B7.1-g 1.0000, B7.1-g2 1.0000, B7.1-k 1.0000, B7.1-h 0.9993, B7.1-i 0.9986, B7.1-j2 0.8449.

StepM cross-check, S1 (F-VOL window; daily loss differentials, hourly arms as daily means; 1461 days; 5,000 draws; mean block 10.0): B8.1-txtfr t -1.01 p_adj 0.9944, B8.1-exflow t 1.01 p_adj 0.8730, B8.1-adract t -0.66 p_adj 0.9926, B8.1-hash t 0.64 p_adj 0.9590, B8.1-fee t 0.66 p_adj 0.9590, B8.2-cpi t -2.65 p_adj 0.9988, B8.2-fomc t 0.34 p_adj 0.9710, B8.2-fomc_next t -1.47 p_adj 0.9944, B8.3-holiday t 0.09 p_adj 0.9716, B8.4-premium t 2.37 p_adj 0.0956, B8.4-discount t 0.78 p_adj 0.9460, B8.3-dst t -2.27 p_adj 0.9988, B8.4-intraday-1h t -0.86 p_adj 0.9944, B8.4-intraday-6h t -0.10 p_adj 0.9716.

StepM cross-check, S2 (F-VOL window; daily loss differentials, hourly arms as daily means; 1438 days; 5,000 draws; mean block 10.0): B8.1-txtfr t -1.14 p_adj 1.0000, B8.1-exflow t 1.78 p_adj 0.3216, B8.1-adract t 1.58 p_adj 0.4156, B8.1-hash t 0.14 p_adj 0.9934, B8.1-fee t -0.70 p_adj 0.9994, B8.2-cpi t 1.45 p_adj 0.4754, B8.2-fomc t -0.41 p_adj 0.9970, B8.2-fomc_next t -1.88 p_adj 1.0000, B8.3-holiday t 2.92 p_adj 0.0278, B8.4-premium t 2.38 p_adj 0.1080, B8.4-discount t -1.67 p_adj 1.0000, B8.3-dst t -0.01 p_adj 0.9952, B8.4-intraday-1h t -0.10 p_adj 0.9952, B8.4-intraday-6h t 2.24 p_adj 0.1330.

DSR (reported, no bar; S2 daily loss differential): B8.1-txtfr 0.000, B8.1-exflow 0.015, B8.1-adract 0.056, B8.1-hash 0.000, B8.1-fee 0.000, B8.2-cpi 0.006, B8.2-fomc 0.000, B8.2-fomc_next 0.000, B8.3-holiday 0.275, B8.4-premium 0.065, B8.4-discount 0.000, B8.3-dst 0.000, B8.4-intraday-1h 0.000, B8.4-intraday-6h 0.172 (N 45).

**F-CRASH (B8.4-tail)**: Holm over the 15 ratio/slope members (B1/B2 at their recorded p): 1.0000; over all 23 F-CRASH arms: 1.0000; status not met.

**F-SLEEVE (B8.2-guard)**: not run (gated): no dummy met its rule.

## Fix round 1 (adversarial verification)

Run 2026-12-17 08:56:53 UTC, 10.0 s, one process; b8_fix1.py 9579465f5914; b8_addons.py 51db1256e58b (the registered file, asserted unchanged); PREREG.md SHA-256 2b8d6648194dc2bf... before and 2b8d6648194dc2bf... after (unchanged). The verifier reported three minor findings and no serious one. No arm was rerun and no verdict was re-chosen; one infrastructure record (not a hypothesis test, D-L7 convention) covers the recomputation below; no S3 row was scored, so no vault_open was added.

**Event guard label (finding 1).** The registered run wrote the guard's verdict as 'failed' ('not run: no B8.2 dummy met its rule (gated; counted, recorded as not run)'), while the trial register has its 'registered' line followed by 'archived' and PREREG B8.2 runs the guard only if a dummy passes. B8.json's verdict is now 'not run (gated)' ('not run (gated): no B8.2 dummy met its own rule, and PREREG B8.2 runs the guard only if a dummy passes; trial register: archived with the reason (not counted in N)'); the registered label is kept beside it (status_registered_run). The register already read 'archived' and was not touched.

**One-origin window start (finding 3, D-B8-20).** har5_cal_bc's first forecast origin is 2017-12-31 (target day 2018-01-01). The registered daily forecasts were recomputed with the registered module's own functions and reproduce B8.json at the registered windows (max abs difference of n, gain, DM and p 0.0000 over 28 cells). Registered cells (they decided and stand) beside the other start convention; each arm's own rule is re-read with the changed cell and its other cells as registered.

| arm | other-convention window | h | registered: first origin | n | gain | DM | p | Holm p | other convention: first origin | n | gain | DM | p | Holm p | own rule met (registered / reading) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B8.1-txtfr | A from 2018-01-01 | 1 | 2017-12-31 | 1734 | -0.0048 | -1.02 | 0.8462 | 1.0000 | 2018-01-01 | 1733 | -0.0048 | -1.02 | 0.8466 | 1.0000 | False / False |
| B8.1-txtfr | A from 2018-01-01 | 7 | 2017-12-31 | 1728 | -0.0041 | -0.80 | 0.7889 | - | 2018-01-01 | 1727 | -0.0041 | -0.81 | 0.7903 | - | False / False |
| B8.1-exflow | A from 2018-01-01 | 1 | 2017-12-31 | 1734 | 0.0083 | 1.26 | 0.1041 | 0.5205 | 2018-01-01 | 1733 | 0.0083 | 1.26 | 0.1033 | 0.5165 | False / False |
| B8.1-exflow | A from 2018-01-01 | 7 | 2017-12-31 | 1728 | 0.0062 | 0.29 | 0.3862 | - | 2018-01-01 | 1727 | 0.0063 | 0.29 | 0.3848 | - | False / False |
| B8.1-adract | A from 2018-01-01 | 1 | 2017-12-31 | 1734 | -0.0022 | -0.61 | 0.7281 | 1.0000 | 2018-01-01 | 1733 | -0.0022 | -0.60 | 0.7267 | 1.0000 | False / False |
| B8.1-adract | A from 2018-01-01 | 7 | 2017-12-31 | 1728 | 0.0091 | 0.69 | 0.2455 | - | 2018-01-01 | 1727 | 0.0092 | 0.69 | 0.2438 | - | False / False |
| B8.1-hash | A from 2018-01-01 | 1 | 2017-12-31 | 1734 | 0.0016 | 0.73 | 0.2325 | 0.9300 | 2018-01-01 | 1733 | 0.0016 | 0.73 | 0.2323 | 0.9287 | False / False |
| B8.1-hash | A from 2018-01-01 | 7 | 2017-12-31 | 1728 | 0.0047 | 0.89 | 0.1869 | - | 2018-01-01 | 1727 | 0.0047 | 0.89 | 0.1865 | - | False / False |
| B8.1-fee | A from 2018-01-01 | 1 | 2017-12-31 | 1734 | 0.0059 | 0.73 | 0.2325 | 0.9300 | 2018-01-01 | 1733 | 0.0059 | 0.73 | 0.2322 | 0.9287 | False / False |
| B8.1-fee | A from 2018-01-01 | 7 | 2017-12-31 | 1728 | 0.0021 | 0.08 | 0.4677 | - | 2018-01-01 | 1727 | 0.0022 | 0.08 | 0.4668 | - | False / False |
| B8.4-premium | P1 from 2018-01-01 | 1 | 2017-12-31 | 730 | 0.0034 | 1.65 | 0.0502 | 0.1004 | 2018-01-01 | 729 | 0.0034 | 1.66 | 0.0484 | 0.0968 | False / False |
| B8.4-premium | P1 from 2018-01-01 | 7 | 2017-12-31 | 724 | -0.0016 | -0.28 | 0.6085 | 0.8368 | 2018-01-01 | 723 | -0.0013 | -0.23 | 0.5900 | 0.8368 | False / False |
| B8.4-discount | P1 from 2018-01-01 | 1 | 2017-12-31 | 730 | 0.0244 | 0.72 | 0.2353 | 0.2353 | 2018-01-01 | 729 | 0.0244 | 0.72 | 0.2353 | 0.2353 | False / False |
| B8.4-discount | P1 from 2018-01-01 | 7 | 2017-12-31 | 724 | 0.0291 | 0.21 | 0.4184 | 0.8368 | 2018-01-01 | 723 | 0.0291 | 0.21 | 0.4184 | 0.8368 | False / False |
| B8.2-cpi | S1 from 2017-12-31 | 1 | 2018-01-01 | 1460 | -0.0020 | -2.40 | 0.9918 | - | 2017-12-31 | 1461 | -0.0020 | -2.40 | 0.9918 | - | False / False |
| B8.2-fomc | S1 from 2017-12-31 | 1 | 2018-01-01 | 1460 | 0.0008 | 0.34 | 0.3668 | - | 2017-12-31 | 1461 | 0.0008 | 0.34 | 0.3668 | - | False / False |
| B8.2-fomc_next | S1 from 2017-12-31 | 1 | 2018-01-01 | 1460 | -0.0030 | -1.49 | 0.9317 | - | 2017-12-31 | 1461 | -0.0030 | -1.49 | 0.9317 | - | False / False |
| B8.3-holiday | pre from 2017-12-31 | 1 | 2018-01-01 | 1399 | -0.0001 | -0.15 | 0.5589 | - | 2017-12-31 | 1400 | -0.0001 | -0.19 | 0.5754 | - | False / False |

Holm p: over the 5 add-ons (B8.1, 1 day; the 7-day cells are secondary and not Holm-adjusted) or over the 2 signed terms per horizon (B8.4). Own-rule changes: none; the largest change of a raw p between the two conventions is 0.0185 (B8.4-premium P1 at 7 days, p 0.6085 to 0.5900), of a Holm-adjusted p 0.0040 (B8.1-exflow A at 1 day, Holm p 0.5205 to 0.5165). B8.1 needs all three sub-samples and B and C fail for every add-on; B8.4 needs 2 of 3 sub-periods and P2 and P3 count for neither term; B8.2 needs S2, which fails for every dummy; B8.3-holiday's pre-sample gain stays negative. Family statuses were not recomputed: they only matter once an own rule is met.

**B8.3-holiday, 'with the same sign before' (finding 2).** Registered reading: sign of the pre-2021-11 QLIKE gain (D-B8-8; docstring of b8_addons.py; fixed before the run); pre-sample gain -0.00010 (DM -0.15); with the add-on's own Duan factor -7.68e-05 (DM -0.11); from the first forecast origin -0.00013 (DM -0.19). Alternative reading: sign of the matched-date contrast (mean log RV5 on closures minus same-month same-weekday open weekdays): post -0.5875 (SE 0.1304, 41 closures), pre -0.1663 (SE 0.1539, 35 closures): same sign yes; under this reading: own rule met; then the 2.11 (d) specification curve (not run: it is not run for a reading that was not registered) and the F-VOL family condition (pending B9); at most status 'ran (pending B9)', never 'passed' in B8. Not adopted: PREREG B8.3's Pass ties 'with the same sign before' to the DM-tested effect of the same sentence (DM p < 0.05/2 in the post sample); the matched-date contrast is listed under Metric only, and power.csv attaches 'same sign before' to the DM clause; the reading was fixed before the run (D-B8-8, code SHA 51db1256e58b) and switching to the reading under which the arm would advance, after seeing both, would be tuning on outcomes (2.12). The verdict stays 'failed' (the verifier agrees).

## Verification log

| # | severity | issue | outcome | where |
|---|---|---|---|---|
| 1 | minor | The event guard (B8.2-guard) was labelled 'failed' in the Summary and Verdict table (verdict text 'not run ... gated; counted'), although it never ran: the trial register has it archived, and PREREG B8.2 runs it only if a dummy passes. | Accepted. B8.json verdicts['B8.2-guard'] relabelled 'not run (gated)' (registered label 'failed' kept beside as status_registered_run); the Summary, Verdict table and F-SLEEVE line now read 'not run (gated)', and the text says archived, not counted in N. The register already had the guard's 'archived' line (after 'registered') and was not changed. Nothing rerun. | Summary, Verdict, Fix round 1 |
| 2 | minor | B8.3-holiday's near-miss fail depends on reading 'with the same sign before' as the sign of the QLIKE gain; under the matched-date contrast the pre sign agrees and the own rule would be met. | Accepted as a reporting point; verdict unchanged (the verifier agrees). The registered reading was fixed before the run (D-B8-8, docstring, code SHA 51db1256e58b) and stands: pre gain -0.00010 (DM -0.15), own factor -7.68e-05, from 2017-12-31 -0.00013 (DM -0.19): negative under every start and factor. The alternative (contrast pre -0.1663, SE 0.1539; post -0.5875) is now stated in the near-miss note and in Fix round 1, with what it would have led to (specification curve, family pending B9; at most 'ran'), and is not adopted: PREREG ties the sign to the DM-tested effect, the contrast is listed under Metric only, and choosing the reading after seeing which one advances the arm would be tuning on outcomes (2.12). No specification curve was run for it. | Reading (B8.3), Fix round 1, D-B8-8 |
| 3 | minor | Window starts differ by one origin: B8.1 A and B8.4 P1 include the first forecast origin 2017-12-31 (n 1734 and 730 at 1 day), while B8.2 S1 and B8.3 pre start at 2018-01-01, the start PREREG 2.5 gives for F-VOL scoring. | Accepted, report only (as the verifier advised); logged as D-B8-20. The registered cells stand; the 2.5-consistent cells (B8.1 A, B8.4 P1, both horizons) and the first-origin cells (B8.2 S1, B8.3 pre) are printed in Fix round 1 from forecasts that reproduce the registered cells exactly (max abs difference 0.0000). Own-rule changes: none; the largest change of a raw p between the two conventions is 0.0185 (B8.4-premium P1 at 7 days, p 0.6085 to 0.5900), of a Holm-adjusted p 0.0040 (B8.1-exflow A at 1 day, Holm p 0.5205 to 0.5165). | Fix round 1, D-B8-20, B8.1, B8.4 |

## B8.1 onchain_valuation-H13V: on-chain add-ons at 1 day (F-VOL)

Relative QLIKE gain = 1 - QLIKE(arm) / QLIKE(har5_cal_bc) on the common scored origins; DM-HLN one-sided (arm better), lag 5; Holm over the 5 add-ons per sub-sample. Sub-samples: A 2016-01-01..2022-09-30 (scored from the first forecast origin, 2017-12-31, one origin before PREREG 2.5's 2018-01-01; D-B8-20), B 2022-10-01..2025-12-08, C 2021-03-01..2025-12-08 (rows not backfilled; D13.4 flagged AdrActCnt, HashRate, SplyCur and the exchange-flow feature, so C is the near-first-published check).

| add-on | sub-sample | n | QLIKE ref | QLIKE arm | gain | DM | p | Holm (5) p |
|---|---|---|---|---|---|---|---|---|
| txtfr | A | 1734 | 0.3128 | 0.3142 | -0.0048 | -1.02 | 0.8462 | 1.0000 |
| txtfr | B | 1164 | 0.2839 | 0.2848 | -0.0032 | -1.23 | 0.8905 | 1.0000 |
| txtfr | C | 1743 | 0.2697 | 0.2710 | -0.0050 | -1.48 | 0.9301 | 1.0000 |
| exflow | A | 1734 | 0.3128 | 0.3102 | 0.0083 | 1.26 | 0.1041 | 0.5205 |
| exflow | B | 1164 | 0.2839 | 0.2817 | 0.0078 | 1.28 | 0.1011 | 0.4045 |
| exflow | C | 1743 | 0.2697 | 0.2671 | 0.0094 | 1.72 | 0.0430 | 0.2152 |
| adract | A | 1734 | 0.3128 | 0.3134 | -0.0022 | -0.61 | 0.7281 | 1.0000 |
| adract | B | 1164 | 0.2839 | 0.2829 | 0.0037 | 1.69 | 0.0454 | 0.2270 |
| adract | C | 1743 | 0.2697 | 0.2697 | -0.0002 | -0.06 | 0.5227 | 1.0000 |
| hash | A | 1734 | 0.3128 | 0.3122 | 0.0016 | 0.73 | 0.2325 | 0.9300 |
| hash | B | 1164 | 0.2839 | 0.2840 | -0.0003 | -0.20 | 0.5793 | 1.0000 |
| hash | C | 1743 | 0.2697 | 0.2690 | 0.0024 | 1.38 | 0.0840 | 0.3358 |
| fee | A | 1734 | 0.3128 | 0.3109 | 0.0059 | 0.73 | 0.2325 | 0.9300 |
| fee | B | 1164 | 0.2839 | 0.2849 | -0.0034 | -1.31 | 0.9047 | 1.0000 |
| fee | C | 1743 | 0.2697 | 0.2703 | -0.0022 | -0.66 | 0.7465 | 1.0000 |

Seen arm (txtfr) needs DM t >= 3.8 in every sub-sample: A -1.02, B -1.23, C -1.48.

7-day QLIKE (secondary, no gain expected; a loss is reported): txtfr: A gain -0.0041 (DM -0.80), B gain -0.0028 (DM -0.77), C gain -0.0036 (DM -1.16); exflow: A gain 0.0062 (DM 0.29), B gain 0.0167 (DM 1.11), C gain 0.0221 (DM 1.87); adract: A gain 0.0091 (DM 0.69), B gain 0.0176 (DM 1.71), C gain 0.0115 (DM 1.24); hash: A gain 0.0047 (DM 0.89), B gain 0.0045 (DM 1.19), C gain 0.0102 (DM 2.49); fee: A gain 0.0021 (DM 0.08), B gain -0.0161 (DM -1.12), C gain -0.0121 (DM -0.74).

S3 (2025-12-09..2026-05-23, kill-only and descriptive): txtfr gain -0.0049 (DM t -1.88); exflow gain 0.0160 (DM t 2.16); adract gain 0.0098 (DM t 2.64); hash gain -0.0020 (DM t -0.84); fee gain 0.0062 (DM t 1.03).

Own-factor reading (D-B8-3; never decides), gain / DM per sub-sample: txtfr: A -0.0049 / -1.02, B -0.0031 / -1.20, C -0.0049 / -1.43; exflow: A 0.0084 / 1.28, B 0.0098 / 1.65, C 0.0112 / 2.06; adract: A -0.0023 / -0.62, B 0.0038 / 1.76, C -3.15e-05 / -0.01; hash: A 0.0017 / 0.73, B -7.66e-05 / -0.06, C 0.0026 / 1.50; fee: A 0.0057 / 0.69, B -0.0028 / -1.09, C -0.0017 / -0.48.

PBO across the 5 add-ons (CSCV, 16 blocks, pooled 2018-01-01..2025-12-08 daily loss differentials; reference only, no bar, D-B8-12): 0.244 (12870 combinations, 2898 days).

## B8.2 seasonality_calendar-H4: CPI and FOMC terms, and an event guard (F-VOL; guard F-SLEEVE)

Dummies of the target day; 1-day RV5; pass: p < 0.05/3 and gain > 0 in S1 and in S2 (D-B8-5).

| dummy | event rows | window | n | QLIKE ref | QLIKE arm | gain | DM | p |
|---|---|---|---|---|---|---|---|---|
| cpi | 129 | S1 | 1460 | 0.3351 | 0.3358 | -0.0020 | -2.40 | 0.9918 |
| cpi | 129 | S2 | 1437 | 0.2675 | 0.2666 | 0.0034 | 1.50 | 0.0666 |
| fomc | 87 | S1 | 1460 | 0.3351 | 0.3348 | 0.0008 | 0.34 | 0.3668 |
| fomc | 87 | S2 | 1437 | 0.2675 | 0.2676 | -0.0002 | -0.41 | 0.6593 |
| fomc_next | 86 | S1 | 1460 | 0.3351 | 0.3361 | -0.0030 | -1.49 | 0.9317 |
| fomc_next | 86 | S2 | 1437 | 0.2675 | 0.2678 | -0.0010 | -1.73 | 0.9580 |

S3 (2025-12-09..2026-12-08): cpi gain -0.0029 (DM t -1.36); fomc gain -0.0003 (DM t -0.19); fomc_next gain 1.93e-05 (DM t 0.06).

Own-factor reading (never decides): cpi: S1 -0.0020 / -2.19, S2 0.0039 / 1.70; fomc: S1 0.0008 / 0.34, S2 -0.0003 / -0.47; fomc_next: S1 -0.0030 / -1.48, S2 -0.0010 / -1.73.

**Event guard:** not run (gated): no B8.2 dummy met its rule (the guard runs only if a dummy passes). Registered and recorded as not run (status archived with the reason, as B3.2-Mstar); it does not count in N (it never ran).

## B8.3 seasonality_calendar-H16V: NYSE-holiday and DST-aware US-session terms (F-VOL)

**(1) Next-day NYSE closure dummy** (daily HAR; 103 closure target days on the rows). Closure list check against the published lists as recalled (D-B8-6): rule + special closures 2016-2026 105 days, recalled list 105, identical True (only in the rule list: []; only in the recalled list: []).

| window | n | QLIKE ref | QLIKE arm | gain | DM | p |
|---|---|---|---|---|---|---|
| post | 1498 | 0.2645 | 0.2627 | 0.0066 | 2.96 | 0.0016 |
| pre | 1399 | 0.3414 | 0.3414 | -0.0001 | -0.15 | 0.5589 |

Pseudo-holiday placebo (1000 sets): 95th percentile of the post-sample gain 0.0010, median -0.0003; share of placebo gains >= the real gain 0.000.
Matched-date contrast (descriptive): mean log RV5 on closures minus same-month same-weekday open weekdays: post -0.5875 (SE 0.1304, 41 closures), pre -0.1663 (SE 0.1539, 35 closures).
S3: gain 0.0181 (DM t 3.43). Own-factor reading: post 0.0069 / 3.09, pre -7.68e-05 / -0.11.

**(2) Hour-of-day terms in New York time vs UTC** (hourly RV, next hour; DM on daily means; the zoneinfo New York hour equals the DST rule: True).

| window | hours | days | QLIKE ref (UTC) | QLIKE arm (NY) | gain | DM | p |
|---|---|---|---|---|---|---|---|
| post | 35976 | 1499 | 0.4866 | 0.4867 | -0.0002 | -0.19 | 0.5740 |
| pre | 33600 | 1400 | 0.5560 | 0.5579 | -0.0035 | -2.19 | 0.9857 |

DST-like placebo (1000 calendars): 95th percentile of the post-sample gain -0.0018, median -0.0042; share >= real 0.002. S3: gain 0.0049 (DM t 1.85). Own-factor reading: post -0.0003 / -0.25, pre -0.0035 / -2.21.

## B8.4 books_crypto-H13V: signed USDT-peg stress (F-VOL; tail F-CRASH)

USDT price p = Bitstamp BTCUSD / Binance BTCUSDT (D-B8-1); premium = max(p - 1, 0), discount = max(1 - p, 0), daily median. A sub-period counts if at 1 and 7 days the gain is >= 2% and the Holm (2 terms) p < 0.05 (D-B8-9). P1 is scored from the first forecast origin, 2017-12-31 (D-B8-20).

| arm | sub-period | h | n | gain | DM | p | Holm (2) p | counts |
|---|---|---|---|---|---|---|---|---|
| premium | P1 | 1 | 730 | 0.0034 | 1.65 | 0.0502 | 0.1004 | False |
| premium | P1 | 7 | 724 | -0.0016 | -0.28 | 0.6085 | 0.8368 |  |
| premium | P2 | 1 | 1095 | 0.0019 | 2.46 | 0.0071 | 0.0142 | False |
| premium | P2 | 7 | 1089 | 0.0033 | 3.05 | 0.0012 | 0.0024 |  |
| premium | P3 | 1 | 1072 | 0.0015 | 1.99 | 0.0232 | 0.0464 | False |
| premium | P3 | 7 | 1066 | 0.0011 | 0.52 | 0.3017 | 0.3017 |  |
| discount | P1 | 1 | 730 | 0.0244 | 0.72 | 0.2353 | 0.2353 | False |
| discount | P1 | 7 | 724 | 0.0291 | 0.21 | 0.4184 | 0.8368 |  |
| discount | P2 | 1 | 1095 | -1.75e-05 | -0.02 | 0.5062 | 0.5062 | False |
| discount | P2 | 7 | 1089 | -0.0011 | -0.40 | 0.6559 | 0.6559 |  |
| discount | P3 | 1 | 1072 | -0.0009 | -1.67 | 0.9521 | 0.9521 | False |
| discount | P3 | 7 | 1066 | 0.0083 | 5.06 | <0.0001 | <0.0001 |  |

premium: days with a non-zero term on the rows 2018; 1-day-only reading (never decides): counting {'P1': False, 'P2': False, 'P3': False}, met False; S3 (to 2026-11-30) gain h1 0.0014 / h7 0.0035.

discount: days with a non-zero term on the rows 1379; 1-day-only reading (never decides): counting {'P1': False, 'P2': False, 'P3': False}, met False; S3 (to 2026-11-30) gain h1 -0.0004 / h7 0.0072.

**Intraday arms** (basis change over the past 1 h / 6 h as a regressor of the next 1 h / 6 h RV; DM on daily means; Holm over the 2 horizons per half; D-B8-10).

| arm | window | hours | gain | DM | p | Holm (2) p |
|---|---|---|---|---|---|---|
| 1h | H1 | 35064 | -7.16e-05 | -0.80 | 0.7881 | 1.0000 |
| 1h | H2 | 34512 | -1.42e-06 | -0.10 | 0.5417 | 0.5417 |
| 1h | pooled 2018-2025 | 69576 | -3.87e-05 | -0.81 | 0.7899 | 0.7899 |
| 6h | H1 | 35059 | -5.93e-06 | -0.10 | 0.5395 | 1.0000 |
| 6h | H2 | 34507 | 6.12e-05 | 2.24 | 0.0127 | 0.0254 |
| 6h | pooled 2018-2025 | 69571 | 2.43e-05 | 0.69 | 0.2450 | 0.4900 |

1h: placebo around 2024-01-11 (200 draws): q95 6.35e-05, median -0.0002, share >= real 0.310; pre-ETF gain -4.72e-05 (DM -0.81), post-ETF gain 1.49e-07 (DM 0.02); S3 gain -4.62e-06; non-zero share of the regressor 0.847. Own-factor reading: H1 -7.40e-05 / -0.82, H2 -1.66e-06 / -0.12.

6h: placebo around 2024-01-11 (200 draws): q95 0.0002, median -0.0006, share >= real 0.100; pre-ETF gain 1.81e-05 (DM 0.43), post-ETF gain 5.24e-05 (DM 1.67); S3 gain 2.48e-05; non-zero share of the regressor 0.849. Own-factor reading: H1 -7.21e-06 / -0.12, H2 6.62e-05 / 2.42.

**Tail arm** (discount > 1% on day t; event: 7-day return < -15%; 2017-08-17..2025-12-08; D-B8-11): condition days 87 in 6 clusters, events 13, expected 4.073, ratio 3.192 (95% cluster CI 0.000..6.751), exact Poisson lower bound of the count 7.690, bootstrap p (ratio <= 1) 0.0942; window-rate ratio 4.152 (condition rate 0.1494 vs window rate 0.0360). Event dates: ['2018-01-28', '2018-01-29', '2018-01-31', '2018-11-12', '2018-11-13', '2018-11-14', '2018-11-15', '2018-11-16', '2018-11-17', '2018-11-18', '2018-11-19', '2018-11-29', '2018-12-01']. Borderline set of the tail event on condition days (+-0.25 points of -15%): ['2018-11-30']; registry F7 borderline days (L.1 fail branch) in the window 35, on condition days []. Literal-formula reference (BTCUSDT / BTCUSD < 0.99; never decides): {'condition_days': 34, 'events': 2, 'expected': 1.2970866652912592, 'ratio': 1.5419170156613264, 'ratio_window_rate': 1.634646519158122}. S3 (to 2026-11-30): {'condition_days': 0, 'events': 0, 'expected': 0.0, 'ratio': None} (S3 kill not applicable).

## Deviations and interpretations (2.14)

- **D-B8-1 USDT price convention.** PREREG writes the implied USDT/USD rate as Binance BTCUSDT / Bitstamp BTCUSD, but names the terms by the price of USDT in USD (premium = USDT above 1, discount = below 1; Lyons-Viswanath-Natraj's March-2020 premium). That price is BTCUSD / BTCUSDT, the inverse of the written ratio. The economic definition is used (p = Bitstamp close / Binance close). Under the literal ratio the two daily arms only swap labels (both are tested under the same rule); the tail arm's event differs, so the literal-formula tail (BTCUSDT / BTCUSD < 0.99) is printed beside, never deciding.
- **D-B8-2 Inputs that do not exist.** 2.7's rule (an input that does not exist on a day is 0) is applied to the add-ons: the basis terms are 0 before 2017-08-17 and after a data gap longer than the carry-forward (7 days daily, 6 hours hourly); no availability dummy is added, so each add-on model has exactly one regressor more than its reference. Coin Metrics rows after 2026-05-23 have no add-on value: those rows are left out of the add-on fits and get no forecast (outside every pass window).
- **D-B8-3 One Duan factor per refit (the reference's).** The shared design asks for 'the same walk-forward Duan correction as the reference ... so a gain is never the bias correction'. With each model's own factor, development on synthetic null worlds (8 seeds of bootstrapped days; real Coin Metrics and calendar add-ons, no relation to the synthetic RV) gave DM-HLN statistics with SD 2.44 across seeds and 12.5% two-sided rejections at 5% (up to t = 10 for the hash and AdrActCnt add-ons), because the factor difference is constant within each 90-row refit block; for the hourly models the factor (median 8 on synthetic data) dominated QLIKE, and a model without hour-of-day dummies 'beat' the UTC model. With the reference's factor applied to the add-on model (the literal reading), the SD was 1.25 and the rejection rate 5.4%, and the hourly comparisons ranked as expected. The reference's factor therefore decides; the own-factor reading is printed beside each B8.1-B8.4 F-VOL arm and never decides. Fixed on synthetic data before the run.
- **D-B8-4 Calendar dummies.** Dummies refer to the target day (t + 1), as magnitude's weekend and Monday terms (known in advance). Only scheduled CPI and FOMC dates of app/macro.py (batch L snapshot) are used; the two 2020 emergency FOMC actions (FOMC_UNSCHEDULED) were not known the day before.
- **D-B8-5 B8.2 horizon and windows.** B8.2 is evaluated at 1 day only (its DM HAC lag 5 is the 1-day lag). 'p < 0.05/3 with the same sign in S1 and S2' is read as p < 0.05/3 and a positive gain in each of S1 = 2018-01-01..2021-12-31 and S2 = 2022-01-01..2025-12-08 (the stricter reading; the power table's world tests both windows).
- **D-B8-6 NYSE closures.** Holidays are generated by rule and the two published unscheduled closures (2018-12-05, 2025-01-09, national days of mourning, announced days ahead) are added. nyse.com is not an allowed host, so the check is against NYSE's published lists for 2016-2026 as recalled (printed in the B8.3 section).
- **D-B8-7 Hourly models.** PREREG names 'the UTC hour-of-day intraday model' (B8.3) and 'intraday HAR-RV' (B8.4) without a specification. Fixed here: hourly RV = squared 5-minute returns of RV5's grid summed per UTC hour (floor 1e-8); log next-h-hour volatility on the log volatility of the last 1, 6, 24, 168 hours, 23 hour-of-day dummies of the target's first hour (UTC; New York time for the DST arm) and a weekend dummy; least squares refit every 90 days from 2018-01-01 at 00:00 UTC on every row from 2016-01-01 whose target closed by the refit time; the DM test runs on daily means of the hourly loss differential with HAC lag 5 (the daily-equivalent sample of L.11's power worlds).
- **D-B8-8 B8.3 effect and placebos.** The 'real effect' compared with the placebos is the relative QLIKE gain in the post-November-2021 sample. Pseudo-holidays: each closure replaced by a random date of the same month and weekday that is not a closure (1,000 sets). DST-like calendars: per year, the real spring and autumn switch times shifted by one random offset of +-4 to +-26 weeks (1,000 calendars). The pre-2021-11 condition is the sign of the gain, as written. (Fix round 1: the matched-date contrast reading of 'the same sign before' is stated beside and not adopted; Verification log 2.)
- **D-B8-9 B8.4 daily horizons.** The arms name next-1-day and next-7-day RV; as in D-B7-8 every named horizon must meet the condition: a sub-period counts if at both horizons the gain is >= 2% and the Holm-adjusted p over the two signed terms is < 0.05. The 1-day-only reading is printed beside (it never decides).
- **D-B8-10 B8.4 intraday.** 'p < 0.05 after Holm over the 2 horizons, same sign in 2017-2021 and 2022-2025-12-08' is read as Holm-adjusted p < 0.05 and a positive gain in each half (the stricter reading, as the power world); the pooled 2018-2025 p is printed. 'Not explained by a pseudo-date placebo around 2024-01-11' is operationalized as: the pooled gain must exceed the 95th percentile of 200 placebos in which the basis-change regressor is circularly shifted by a random 30-365 days separately within 2017-08-17..2024-01-10 and from 2024-01-11 on (each era keeps its distribution and the break; the timing is destroyed); pre- and post-ETF gains are printed.
- **D-B8-11 B8.4 tail.** Event: the engine close 7 days later below 85% of the engine close on the condition day. Base rate: the expanding, label-closed event share over origins from 2014-01-01 (2.5); ratio = events / sum of the base rates over the condition days. Clusters: 30-day date clusters. p = the cluster-bootstrap share of ratios <= 1. The window-rate ratio is printed beside. The tail enters F-CRASH through Holm over the 15 ratio/slope members with B1's and B2's recorded p (as B2's fix round asked). L.1's fail branch: the registry's F7 borderline days on the condition days are printed with the tail event's own borderline set (+-0.25 points of -15%).
- **D-B8-12 Family tests.** Holm primary (D6.2), StepM cross-check. An arm's family p = the largest one-sided p over its required cells (second smallest for 2 of 3). F-VOL is complete only after B9: met = Bonferroni over its 33 planned arms < 0.05; not met = Holm over the arms run so far (B7.1's 10 passable at the larger of S1 / S2 p, and B8's 14) >= 0.05; else pending B9. One p per arm over all its windows is stricter than B7's per-window Holm (Holm is monotone). No PBO bar: batch L lists B7.1 as F-VOL's only horse race; B8.1's 5-arm PBO is printed for reference.
- **D-B8-13 DSR.** DSR is printed for the F-VOL arms (N = 33 planned + 8 earlier + 2 + 2 BACKFILL magnitude lines = 45; var_sr across B8's arms, floored at 1/n); it is not a bar for forecast sources that can only become weight-0 sources (2.8).
- **D-B8-14 Survivor checks.** 2.11 (a) and (d) run only for arms whose own rule is met (kill-only). B8.1 and B8.4 daily: the add-on circularly shifted by 30-365 days (200 draws); B8.2: 1,000 pseudo-event sets of the same month and weekday; statistic = the pooled 2018-01-01..2025-12-08 gain at every required horizon. (d): start years 2014 / 2016 / 2018 x lookbacks 0.5 / 1 / 1.5 where the add-on has one; >= 70% positive. Cost levels and decision hours do not apply to a volatility forecast.
- **D-B8-15 S3.** S3 gains are computed for every arm (descriptive; the kill applies only to candidates); one vault_open trial (vault_2025) is counted. B8.1's S3 is the Coin Metrics part (2025-12-09..2026-05-23); B8.4's ends with the Binance minutes on 2026-11-30.
- **D-B8-16 lib_stats.spa at T = 0.** lib_stats.spa returns p = mean(T* > T) with a strict inequality, so a single clearly worse member (T = 0) gets p = 0 instead of 1. B8 sets p = 1 when T = 0 (used only by the event guard's F-SLEEVE gate); lib's value is printed beside. lib.py and lib_stats.py were not edited; reported to the coordinator (any family gate where every member is worse than its benchmark is affected; a pass still needs the members' own conditions).
- **D-B8-17 Event guard.** The guard replays the frozen harvest arithmetic (lib_engine.harvest_sleeve) on the engine's 5-minute bars with batch L's benchmark settings (1,000 USD, 0% fee, the previous day's 30-day SD); the gate blocks new lots on bars labelled in (event - 2 h, event + 4 h] around the scheduled CPI (08:30 New York) and FOMC (14:00 New York) times; take-profit sells always run (no guard may block an exposure-reducing sell, 2.12). Its d_t is sleeve-level (as B3.4, D-B3-5) and its F-SLEEVE PBO waits for the complete family.
- **D-B8-19 Coin Metrics lag.** At origin t (the end of day t) the B8.1 add-ons use Coin Metrics day t - 1 (lib.cm(lag_days=1) read on the origin's row, as B7's j1 did): a Coin Metrics day completes about a day after its date (AssetCompletionTime), so day t is not yet known at the end of day t.
- **D-B8-18 First forecast.** The reference needs 730 rows from 2016-01-01, so every daily and hourly arm is scored from about 2018-01-01 even where a window starts earlier (B8.1 A from 2016-01-01, B8.4 P1 and H1 from 2017-08-17).

- **D-B8-20 Window start by one origin (fix round 1).** har5_cal_bc's first daily forecast origin is 2017-12-31 (target day 2018-01-01). Windows whose stated start is earlier (B8.1 A from 2016-01-01, B8.4 P1 from 2017-08-17) were scored from that origin (1 and 7 days), while B8.2 S1, B8.3 pre, the pooled, S1F / S2F (StepM, DSR, PBO) and every hourly window start at 2018-01-01, the start PREREG 2.5 gives ('F-VOL ... arms are scored only from 2018-01-01') and B7 used; D-B8-18's 'from about 2018-01-01' did not say so. The extra origin in A and P1 follows from window starts written before the run (not chosen on outcomes); the registered cells decided and stand, and both conventions are printed in 'Fix round 1': no own rule changes.

## Trial records (2.9)

| time (UTC) | kind | family | name | status | sr | n | key (first 16) | note |
|---|---|---|---|---|---|---|---|---|
| 2026-12-17 05:59:03 | test | F-VOL | B8.1-txtfr onchain_valuation-H13V: batch B8 (HAR add-ons fro | registered |  |  | 5a23b0311f234e8d |  |
| 2026-12-17 05:59:03 | test | F-VOL | B8.1-exflow onchain_valuation-H13V: batch B8 (HAR add-ons fr | registered |  |  | 1d78b93cc741d3e9 |  |
| 2026-12-17 05:59:03 | test | F-VOL | B8.1-adract onchain_valuation-H13V: batch B8 (HAR add-ons fr | registered |  |  | e65820f462cb65af |  |
| 2026-12-17 05:59:03 | test | F-VOL | B8.1-hash onchain_valuation-H13V: batch B8 (HAR add-ons from | registered |  |  | bb2db7e17c1f927c |  |
| 2026-12-17 05:59:03 | test | F-VOL | B8.1-fee onchain_valuation-H13V: batch B8 (HAR add-ons from  | registered |  |  | fe8d28e95a71b0e0 |  |
| 2026-12-17 05:59:03 | test | F-VOL | B8.2-cpi seasonality_calendar-H4: batch B8 (HAR add-ons from | registered |  |  | e7acb6cbc88a3014 |  |
| 2026-12-17 05:59:03 | test | F-VOL | B8.2-fomc seasonality_calendar-H4: batch B8 (HAR add-ons fro | registered |  |  | 8a88a873f12013cb |  |
| 2026-12-17 05:59:03 | test | F-VOL | B8.2-fomc_next seasonality_calendar-H4: batch B8 (HAR add-on | registered |  |  | 1d28dac39e45bdab |  |
| 2026-12-17 05:59:03 | test | F-SLEEVE | B8.2-guard seasonality_calendar-H4: batch B8 (HAR add-ons fr | registered |  |  | be44e69822c77f89 |  |
| 2026-12-17 05:59:03 | test | F-VOL | B8.3-holiday seasonality_calendar-H16V: batch B8 (HAR add-on | registered |  |  | a9c2ce1215715328 |  |
| 2026-12-17 05:59:03 | test | F-VOL | B8.3-dst seasonality_calendar-H16V: batch B8 (HAR add-ons fr | registered |  |  | 89c8646fa05ddcf9 |  |
| 2026-12-17 05:59:03 | test | F-VOL | B8.4-premium books_crypto-H13V: batch B8 (HAR add-ons from d | registered |  |  | 5e6a001a5c1ab285 |  |
| 2026-12-17 05:59:03 | test | F-VOL | B8.4-discount books_crypto-H13V: batch B8 (HAR add-ons from  | registered |  |  | 750b65d6474773f4 |  |
| 2026-12-17 05:59:03 | test | F-VOL | B8.4-intraday-1h books_crypto-H13V: batch B8 (HAR add-ons fr | registered |  |  | f50fe67522b6e932 |  |
| 2026-12-17 05:59:03 | test | F-VOL | B8.4-intraday-6h books_crypto-H13V: batch B8 (HAR add-ons fr | registered |  |  | ed5ee3c83deb5ce9 |  |
| 2026-12-17 05:59:03 | test | F-CRASH | B8.4-tail books_crypto-H13V: batch B8 (HAR add-ons from data | registered |  |  | f5337f53a43d920d |  |
| 2026-12-17 05:59:03 | research | infrastructure | batch B8: shared inputs, the har5_cal_bc reference and the i | registered |  |  | f7f454dbdaaf02be |  |
| 2026-12-17 06:01:41 | test | F-VOL | B8.1-txtfr onchain_valuation-H13V: batch B8 (HAR add-ons fro | ran | -1.4773 | 2898 | 5a23b0311f234e8d | B8 run |
| 2026-12-17 06:01:41 | test | F-VOL | B8.1-txtfr onchain_valuation-H13V: batch B8 (HAR add-ons fro | failed | -1.4773 | 2898 | 5a23b0311f234e8d | own rule not met: A_holm5_p_lt_.05, A_seen_dm_t_ge_3.8, B_holm5_p_lt_.05, B_seen_dm_t_ge_3.8, C_holm5_p_lt_.05, C_seen_d |
| 2026-12-17 06:01:41 | test | F-VOL | B8.1-exflow onchain_valuation-H13V: batch B8 (HAR add-ons fr | ran | 1.259 | 2898 | 1d78b93cc741d3e9 | B8 run |
| 2026-12-17 06:01:41 | test | F-VOL | B8.1-exflow onchain_valuation-H13V: batch B8 (HAR add-ons fr | failed | 1.259 | 2898 | 1d78b93cc741d3e9 | own rule not met: A_holm5_p_lt_.05, B_holm5_p_lt_.05, C_holm5_p_lt_.05; label powered |
| 2026-12-17 06:01:41 | test | F-VOL | B8.1-adract onchain_valuation-H13V: batch B8 (HAR add-ons fr | ran | -0.6073 | 2898 | e65820f462cb65af | B8 run |
| 2026-12-17 06:01:41 | test | F-VOL | B8.1-adract onchain_valuation-H13V: batch B8 (HAR add-ons fr | failed | -0.6073 | 2898 | e65820f462cb65af | own rule not met: A_holm5_p_lt_.05, B_holm5_p_lt_.05, C_holm5_p_lt_.05; label powered |
| 2026-12-17 06:01:41 | test | F-VOL | B8.1-hash onchain_valuation-H13V: batch B8 (HAR add-ons from | ran | -0.2001 | 2898 | bb2db7e17c1f927c | B8 run |
| 2026-12-17 06:01:41 | test | F-VOL | B8.1-hash onchain_valuation-H13V: batch B8 (HAR add-ons from | failed | -0.2001 | 2898 | bb2db7e17c1f927c | own rule not met: A_holm5_p_lt_.05, B_holm5_p_lt_.05, C_holm5_p_lt_.05; label powered |
| 2026-12-17 06:01:41 | test | F-VOL | B8.1-fee onchain_valuation-H13V: batch B8 (HAR add-ons from  | ran | -1.3097 | 2898 | fe8d28e95a71b0e0 | B8 run |
| 2026-12-17 06:01:41 | test | F-VOL | B8.1-fee onchain_valuation-H13V: batch B8 (HAR add-ons from  | failed | -1.3097 | 2898 | fe8d28e95a71b0e0 | own rule not met: A_holm5_p_lt_.05, B_holm5_p_lt_.05, C_holm5_p_lt_.05; label powered |
| 2026-12-17 06:01:41 | test | F-VOL | B8.2-cpi seasonality_calendar-H4: batch B8 (HAR add-ons from | ran | -2.4035 | 2898 | e7acb6cbc88a3014 | B8 run |
| 2026-12-17 06:01:41 | test | F-VOL | B8.2-cpi seasonality_calendar-H4: batch B8 (HAR add-ons from | failed | -2.4035 | 2898 | e7acb6cbc88a3014 | own rule not met: S1_p_lt_.05/3, S1_gain_pos, S2_p_lt_.05/3; label powered |
| 2026-12-17 06:01:41 | test | F-VOL | B8.2-fomc seasonality_calendar-H4: batch B8 (HAR add-ons fro | ran | -0.4106 | 2898 | 8a88a873f12013cb | B8 run |
| 2026-12-17 06:01:41 | test | F-VOL | B8.2-fomc seasonality_calendar-H4: batch B8 (HAR add-ons fro | failed | -0.4106 | 2898 | 8a88a873f12013cb | own rule not met: S1_p_lt_.05/3, S2_p_lt_.05/3, S2_gain_pos; label powered |
| 2026-12-17 06:01:41 | test | F-VOL | B8.2-fomc_next seasonality_calendar-H4: batch B8 (HAR add-on | ran | -1.7288 | 2898 | 1d28dac39e45bdab | B8 run |
| 2026-12-17 06:01:41 | test | F-VOL | B8.2-fomc_next seasonality_calendar-H4: batch B8 (HAR add-on | failed | -1.7288 | 2898 | 1d28dac39e45bdab | own rule not met: S1_p_lt_.05/3, S1_gain_pos, S2_p_lt_.05/3, S2_gain_pos; label powered |
| 2026-12-17 06:01:41 | test | F-SLEEVE | B8.2-guard seasonality_calendar-H4: batch B8 (HAR add-ons fr | archived |  |  | be44e69822c77f89 | not run: no B8.2 dummy met its rule (the guard runs only if a dummy passes) |
| 2026-12-17 06:01:41 | test | F-VOL | B8.3-holiday seasonality_calendar-H16V: batch B8 (HAR add-on | ran | 2.9605 | 1498 | a9c2ce1215715328 | B8 run |
| 2026-12-17 06:01:41 | test | F-VOL | B8.3-holiday seasonality_calendar-H16V: batch B8 (HAR add-on | failed | 2.9605 | 1498 | a9c2ce1215715328 | own rule not met: pre_gain_pos; label powered |
| 2026-12-17 06:01:41 | test | F-VOL | B8.3-dst seasonality_calendar-H16V: batch B8 (HAR add-ons fr | ran | -0.1866 | 35976 | 89c8646fa05ddcf9 | B8 run |
| 2026-12-17 06:01:41 | test | F-VOL | B8.3-dst seasonality_calendar-H16V: batch B8 (HAR add-ons fr | failed | -0.1866 | 35976 | 89c8646fa05ddcf9 | own rule not met: post_p_lt_.05/2, pre_gain_pos; label powered |
| 2026-12-17 06:01:41 | test | F-VOL | B8.4-premium books_crypto-H13V: batch B8 (HAR add-ons from d | ran | 0.5196 | 2898 | 5e6a001a5c1ab285 | B8 run |
| 2026-12-17 06:01:41 | test | F-VOL | B8.4-premium books_crypto-H13V: batch B8 (HAR add-ons from d | failed | 0.5196 | 2898 | 5e6a001a5c1ab285 | own rule not met: P1_counts_both_horizons, P2_counts_both_horizons, P3_counts_both_horizons, at_least_2_of_3; label powe |
| 2026-12-17 06:01:41 | test | F-VOL | B8.4-discount books_crypto-H13V: batch B8 (HAR add-ons from  | ran | -0.4014 | 2898 | 750b65d6474773f4 | B8 run |
| 2026-12-17 06:01:41 | test | F-VOL | B8.4-discount books_crypto-H13V: batch B8 (HAR add-ons from  | failed | -0.4014 | 2898 | 750b65d6474773f4 | own rule not met: P1_counts_both_horizons, P2_counts_both_horizons, P3_counts_both_horizons, at_least_2_of_3; label powe |
| 2026-12-17 06:01:41 | test | F-VOL | B8.4-intraday-1h books_crypto-H13V: batch B8 (HAR add-ons fr | ran | -0.8 | 69576 | f50fe67522b6e932 | B8 run |
| 2026-12-17 06:01:41 | test | F-VOL | B8.4-intraday-1h books_crypto-H13V: batch B8 (HAR add-ons fr | failed | -0.8 | 69576 | f50fe67522b6e932 | own rule not met: H1_holm2_p_lt_.05, H1_gain_pos, H2_holm2_p_lt_.05, H2_gain_pos, pool_gain_gt_placebo_q95; label powere |
| 2026-12-17 06:01:41 | test | F-VOL | B8.4-intraday-6h books_crypto-H13V: batch B8 (HAR add-ons fr | ran | -0.0993 | 69571 | ed5ee3c83deb5ce9 | B8 run |
| 2026-12-17 06:01:41 | test | F-VOL | B8.4-intraday-6h books_crypto-H13V: batch B8 (HAR add-ons fr | failed | -0.0993 | 69571 | ed5ee3c83deb5ce9 | own rule not met: H1_holm2_p_lt_.05, H1_gain_pos, pool_gain_gt_placebo_q95; label powered |
| 2026-12-17 06:01:41 | test | F-CRASH | B8.4-tail books_crypto-H13V: batch B8 (HAR add-ons from data | ran | 1.1607 | 87 | f5337f53a43d920d | B8 run |
| 2026-12-17 06:01:41 | test | F-CRASH | B8.4-tail books_crypto-H13V: batch B8 (HAR add-ons from data | failed | 1.1607 | 87 | f5337f53a43d920d | own rule not met: ci95_excludes_1; label descriptive-shadow |
| 2026-12-17 06:01:41 | research | infrastructure | batch B8: shared inputs, the har5_cal_bc reference and the i | ran |  |  | f7f454dbdaaf02be | B8 shared inputs and references |
| 2026-12-17 06:01:41 | vault_open | vault_2025 | vault opened: research_V0.11 B8 | ran |  |  | vault_open|resea |  |
| 2026-12-17 08:56:44 | research | infrastructure | batch B8 fix round 1: one-origin window-start readings of th | registered |  |  | 4012db7a0035f321 | infrastructure of batch B8 fix round 1 (D-L7 convention): reproduction of registered daily forecasts and one-origin wind |
| 2026-12-17 08:56:53 | research | infrastructure | batch B8 fix round 1: one-origin window-start readings of th | ran |  |  | 4012db7a0035f321 | B8 fix round 1: reproduction max abs diff 0.00e+00; rule changes under the one-origin readings: none |

Every arm was registered before the run (status registered) and updated after it (ran, then passed or failed, with sr = its decision t (the smallest DM t over its required cells; the guard: the dCVaR t; the tail: log ratio) and n = scored origins); the event guard, which did not run, got an archived line with the reason (as B3.2-Mstar). The 5 V0.06 test 6 trials (B8.1 seen) are in trials.BACKFILL and batch L's earlier-trial lines and were not registered again.

Fix round 1 added one infrastructure record (the last lines above: family 'infrastructure', kind 'research', not a hypothesis test; registered, then ran): it covers the reproduction of the registered daily forecasts and the one-origin readings. No arm was rerun, no status line of an arm was added (the guard's register line was already 'archived'), and no vault_open was added (no S3 row was scored).

## Files

- research_V0.11/b8_addons.py (all of B8, the report writer included; SHA-256 51db1256e58b at the registered run, unchanged), research_V0.11/b8_report.py (this file's reading section; reads B8.json only)
- out/B8/B8.json (every number), out/B8/RESULTS_B8.md, out/B8/run_log.txt, out/B8/B8_daily_forecasts_h1.csv.gz (har5_cal_bc and the daily add-on models at 1 day), out/B8/B8_hourly_forecasts.csv.gz (the intraday reference and the hourly arms)
- Fix round 1: research_V0.11/b8_fix1.py (one run on real data; a synthetic dev run with a throw-away register first), out/B8/run_log_fix1.txt; out/B8/B8.json gained a `fix_round_1` key (every fix-round number; the registered content is kept, and verdicts['B8.2-guard'] is relabelled with its registered label kept beside).
