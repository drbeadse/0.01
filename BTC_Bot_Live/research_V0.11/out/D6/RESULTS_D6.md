# RESULTS_D6: batch D6, forward-test machinery B (research_V0.11)

PREREG.md SHA-256 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab (unchanged; out/prereg.sha256). Run started 2026-12-16 19:16:23, ended 2026-12-16 19:47:07 (UTC on this machine), 31 minutes with 2 worker processes. Code: b_D6.py, b_D6_report.py; lib.py, lib_stats.py, lib_engine.py, lib_power.py of batch L (unchanged). No B batch has run; no outcome of any later batch is used. Every input ends on 2025-12-08 (S3 is not read), so no vault_open trial. D6.1 was rerun in full after a bug fix (D-D6-11) at 2026-12-16 19:57:48 as 3 counted variant trials. After the adversarial verification, every D6.1 and D6.6 arm was rerun after the exposure-alignment fix (D-D6-13) at 2026-12-16 20:59:59 as 11 counted variant trials; **the D6.1 and D6.6 numbers below are the D-D6-13 rerun's**; D6.2-D6.5 are the main run's (they do not use the exposure). This file was rendered at 2026-12-16 20:59:59 by b_D6.py 94d9522e5780 and b_D6_report.py 04c08bd3a711 (SHA-256, first 12 hex; D-D6-12).

## Verdict

| entry | decision rule met | consequence |
|---|---|---|
| D6.1 methodology-H4 (a) vol-scaled excess | no | not reported as a faster test (rule not met) |
| D6.1 methodology-H4 (b) beta-adjusted skill test | no | not reported as a faster test (rule not met) |
| D6.1 (c) volatility_regimes-H9: sigma-standardized differences (placebo false-pass part and (a)'s days part) | no | rule not met (D-D6-16): false-pass part, the placebo false pass of (a)'s statistic, 0.0232 (<= 0.05: yes); days part = (a)'s: not met. **The sigma-standardized test is not reported next to the raw test in the vault, and no later batch may cite (c) as a reason to do so.** |
| D6.2 methodology-H5 (StepM vs Holm) | no | **Holm becomes primary in every family of this PREREG (automatic, pre-specified)** |
| D6.3 methodology-H9 (contamination discount) | descriptive | null 95th percentile of the best annualized SR 2.59 and best t 2.59 (K = 145; K = 78: 2.49; K = 300: 2.73); out/D6/contamination_discount.json, printed beside every S3 number with its sensitivity rows |
| D6.4 methodology-H10 (program error rates) | yes | written gate: FDR 0.000, FWER 0.000; verdicts stand as written |
| D6.5 continuous_learning-H10V (harm CUSUM) | no | no detector is proposed: note design outside ARL0 x [0.7, 1.5] |
| D6.6 continuous_learning-H11V (detector standardization) | no | no proposal (rule not met) |

**Program FDR (D6.4), to be printed next to every family verdict in RESULTS.md:** gate as written (holm primary) FDR 0.000, FWER 0.000; tighter gate FDR 0.000, FWER 0.000 (out/D6/program_fdr.json).

Inputs: published pairs over 4360 days 2014-01-01..2025-12-08 (85 USD, cex0): v7z SD 0.00940, active share 0.303, PW block x 42.3, d 10.0; v7q SD 0.00717, active share 0.315, PW block x 41.9, d 10.0; V7 SD 0.00633, active share 0.431, PW block x 10.0, d 50.4. HAR sigma-hat switch date 2017-12-31. Validation before the run (synthetic data, guarded lib calls): {"stepm_max_abs_diff": 2.220446049250313e-16, "spa_abs_diff": 2.220446049250313e-16, "pbo_abs_diff": 0.0, "fixedb_mean_t_max_abs_diff": 4.440892098500626e-16, "fixedb_icept_t_max_abs_diff": 7.771561172376096e-16, "ok": true}; ADWIN lib vs numba alarm counts [[0, 0], [1, 1], [0, 0], [1, 1], [0, 0], [1, 1]]; Page-Hinkley [[1, 1], [6, 6], [16, 16], [2, 2], [6, 6], [20, 20]]; DDM river transcription vs numba [[1, 1], [3, 3], [0, 0], [1, 1], [1, 1], [3, 3]] (lib_stats.DDM on the same streams: [0, 3, 0, 1, 1, 3]); PYS R transcription vs numba (alarms, first) [[114, 114, 26, 26], [121, 121, 1, 1], [119, 119, 16, 16], [101, 101, 29, 29]]. Exposure alignment (D-D6-13): corr(exposure x BTC return, engine V7ns return) 0.9925 with exposure[t] (used now, as D5) and 0.9664 with exposure[t-1] (the main run and the D-D6-11 rerun).

## D6.1 methodology-H4 (+ volatility_regimes-H9): variance reduction

Promotion test: D5's choice (tLD, fixed-b Bartlett b = 0.1, 26 looks, alpha 0.05; boundaries 23.37, 13.47, 9.28 ... 2.20, 2.14, 2.10), no futility, no floor. 10,000 paths per world. 'equal fp' = the arm's boundaries scaled by c so its null false pass equals the raw test's in that world. Days: median over all paths (never = no pass within 728 days).

**World v7z** (full-sample intercept of x on R 2.98e-05, slope -0.109)

| arm | false pass as designed (SE) | c at equal fp | CM1: median days designed / equal fp (power 730) | CM2: median days designed / equal fp (power 730) | CM3: median days designed / equal fp (power 730) | CS1: median days designed / equal fp (power 730) | CS2: median days designed / equal fp (power 730) | CS3: median days designed / equal fp (power 730) |
|---|---|---|---|---|---|---|---|---|
| raw | 0.0349 (0.0018) | 0.999 | never / never (0.46) | 546 / 532 (0.83) | 476 / 476 (0.94) | never / never (0.46) | 560 / 560 (0.83) | 504 / 504 (0.94) |
| a | 0.0046 (0.0007) | 0.787 | never / 588 (0.72) | 560 / 420 (0.95) | 504 / 392 (0.99) | never / 616 (0.66) | 560 / 420 (0.95) | 476 / 364 (0.99) |
| b | 0.0186 (0.0014) | 0.896 | never / 728 (0.52) | 560 / 504 (0.86) | 476 / 420 (0.96) | never / 728 (0.50) | 560 / 504 (0.86) | 504 / 448 (0.96) |

**World v7q** (full-sample intercept of x on R 2.10e-05, slope -0.084)

| arm | false pass as designed (SE) | c at equal fp | CM1: median days designed / equal fp (power 730) | CM2: median days designed / equal fp (power 730) | CM3: median days designed / equal fp (power 730) | CS1: median days designed / equal fp (power 730) | CS2: median days designed / equal fp (power 730) | CS3: median days designed / equal fp (power 730) |
|---|---|---|---|---|---|---|---|---|
| raw | 0.0347 (0.0018) | 1.000 | never / never (0.47) | 532 / 532 (0.83) | 476 / 476 (0.95) | never / never (0.48) | 532 / 532 (0.84) | 476 / 476 (0.95) |
| a | 0.0061 (0.0008) | 0.777 | 728 / 560 (0.74) | 532 / 420 (0.96) | 476 / 364 (0.99) | never / 588 (0.69) | 532 / 420 (0.96) | 448 / 364 (0.99) |
| b | 0.0187 (0.0014) | 0.884 | never / 700 (0.54) | 532 / 476 (0.87) | 476 / 420 (0.96) | never / 728 (0.52) | 560 / 504 (0.88) | 476 / 420 (0.96) |

**World V7** (full-sample intercept of x on R 2.40e-04, slope -0.067)

| arm | false pass as designed (SE) | c at equal fp | CM1: median days designed / equal fp (power 730) | CM2: median days designed / equal fp (power 730) | CM3: median days designed / equal fp (power 730) | CS1: median days designed / equal fp (power 730) | CS2: median days designed / equal fp (power 730) | CS3: median days designed / equal fp (power 730) |
|---|---|---|---|---|---|---|---|---|
| raw | 0.0184 (0.0013) | 0.997 | never / never (0.47) | 448 / 448 (0.90) | 364 / 364 (0.98) | never / never (0.44) | 476 / 476 (0.88) | 364 / 364 (0.98) |
| a | 0.0215 (0.0015) | 1.024 | 672 / 700 (0.56) | 420 / 448 (0.93) | 336 / 364 (0.99) | never / never (0.44) | 448 / 476 (0.86) | 364 / 364 (0.98) |
| b | 0.0222 (0.0015) | 1.043 | never / never (0.34) | 504 / 504 (0.85) | 364 / 392 (0.98) | never / never (0.32) | 504 / 532 (0.82) | 392 / 420 (0.97) |

**World placebo** (placebo pairs: V7ns rebuilt as the exposure in force on day t (exposure[t], D-D6-13) x BTC return, against the same with each exposure change delayed one day with probability 1/2; 20 draws; exposure changes on 0.535 of days, placebo SD 0.00493, zero share 0.731)

| arm | false pass as designed (SE) | c at equal fp |  |
|---|---|---|
| raw | 0.0173 (0.0013) | 1.000 |  |
| a | 0.0232 (0.0015) | 1.045 |  |
| b | 0.0183 (0.0013) | 1.014 |  |

Pair worlds v7z, v7q and V7 do not use the exposure; with the same seeds they reproduce the D-D6-11 rerun exactly: v7z yes, v7q yes, V7 yes.

Decision a: (i) false pass <= 0.05 in every world (point estimate, D-D6-14): yes (v7z 0.0046, v7q 0.0061, V7 0.0215, placebo 0.0232; with the pre-run band 0.0543: yes); (ii) at least 10% fewer median days at equal fp than raw in every one of the 6 primary cells (D-D6-15): v7z CM IR 2: 420 vs 546 (ratio 0.77, ok); v7z CS IR 2: 420 vs 560 (ratio 0.75, ok); v7q CM IR 2: 420 vs 532 (ratio 0.79, ok); v7q CS IR 2: 420 vs 532 (ratio 0.79, ok); V7 CM IR 2: 448 vs 448 (ratio 1.00, no); V7 CS IR 2: 476 vs 476 (ratio 1.00, no) -> **not met**.

For information only (D-D6-15; not the rule): all paths of the 6 primary cells pooled, a 420 vs raw 532 median days (ratio 0.79, 10% fewer: yes); median of the 6 cell ratios 0.79 (<= 0.9: yes); the pooled reading with (i) would be met.

Decision b: (i) false pass <= 0.05 in every world (point estimate, D-D6-14): yes (v7z 0.0186, v7q 0.0187, V7 0.0222, placebo 0.0183; with the pre-run band 0.0543: yes); (ii) at least 10% fewer median days at equal fp than raw in every one of the 6 primary cells (D-D6-15): v7z CM IR 2: 504 vs 546 (ratio 0.92, no); v7z CS IR 2: 504 vs 560 (ratio 0.90, ok); v7q CM IR 2: 476 vs 532 (ratio 0.89, ok); v7q CS IR 2: 504 vs 532 (ratio 0.95, no); V7 CM IR 2: 504 vs 448 (ratio 1.12, no); V7 CS IR 2: 532 vs 476 (ratio 1.12, no) -> **not met**.

For information only (D-D6-15; not the rule): all paths of the 6 primary cells pooled, b 504 vs raw 532 median days (ratio 0.95, 10% fewer: no); median of the 6 cell ratios 0.94 (<= 0.9: no); the pooled reading with (i) would be not met.

Decision (c) volatility_regimes-H9 (the sigma-standardized statistic of (a) on placebo pairs; D6.1's rule has two parts, false pass <= 5% and >= 10% fewer days): false-pass part: placebo false pass of (a) 0.0232 (<= 0.05: yes; band: yes) [raw 0.0173, (b) 0.0183, for reference]; days part = (a)'s (the same statistic): not met -> **not met** (D-D6-16). volatility_regimes-H9's own CI-width metric (>= 20% narrower) is replaced in the PREREG by D6.1's days metric and is not measured here.

**Superseded runs (for the record).** The main run had no guard for degenerate windows: arm (b)'s null subtracts the full-sample intercept on every day, so a window made only of structural-zero days became a small constant, the OLS residuals were floating-point dust and the intercept t ran to about 1e15 (D-D6-11). The main run and the D-D6-11 rerun also built the placebo pairs with exposure[t-1] (D-D6-13). False pass as designed / c at equal fp:

| world | run | raw | a | b |
|---|---|---|---|---|
| v7z | main run | 0.0349 / 0.999 | 0.0046 / 0.787 | 0.0186 / 0.896 |
| v7z | D-D6-11 rerun | 0.0349 / 0.999 | 0.0046 / 0.787 | 0.0186 / 0.896 |
| v7z | D-D6-13 rerun (current) | 0.0349 / 0.999 | 0.0046 / 0.787 | 0.0186 / 0.896 |
| v7q | main run | 0.0347 / 1.000 | 0.0061 / 0.777 | 0.0187 / 0.884 |
| v7q | D-D6-11 rerun | 0.0347 / 1.000 | 0.0061 / 0.777 | 0.0187 / 0.884 |
| v7q | D-D6-13 rerun (current) | 0.0347 / 1.000 | 0.0061 / 0.777 | 0.0187 / 0.884 |
| V7 | main run | 0.0184 / 0.997 | 0.0215 / 1.024 | 0.0222 / 1.043 |
| V7 | D-D6-11 rerun | 0.0184 / 0.997 | 0.0215 / 1.024 | 0.0222 / 1.043 |
| V7 | D-D6-13 rerun (current) | 0.0184 / 0.997 | 0.0215 / 1.024 | 0.0222 / 1.043 |
| placebo | main run | 0.0352 / 0.999 | 0.0477 / 1.066 | 0.0807 / 2.08e+15 |
| placebo | D-D6-11 rerun | 0.0352 / 0.999 | 0.0477 / 1.066 | 0.0367 / 1.010 |
| placebo | D-D6-13 rerun (current) | 0.0173 / 1.000 | 0.0232 / 1.045 | 0.0183 / 1.014 |

- main run: (a) not met, (b) not met, (c) recorded met, corrected **not met** (D-D6-16: placebo false pass of (a) 0.0477, days part = (a)'s: not met).
- D-D6-11 rerun: (a) not met, (b) not met, (c) recorded met, corrected **not met** (D-D6-16: placebo false pass of (a) 0.0477, days part = (a)'s: not met).

Arms raw and (a) never meet the degenerate case of D-D6-11 (their zero days stay exactly 0, so such a window has variance 0 and t = 0 in every run).

## D6.2 methodology-H5: StepM vs Holm on the 143 loop rules

Rebuilt with lib: 143 rules x 4360 days, zero share 0.179, median pairwise correlation 0.32, world block 10.0. Reproduction check against the loop study (before demeaning): mean excess of a rule over V7ns -27.26 points a year (as a 25% satellite -6.82), 142 of 143 negative, best ('tsmom', (250,)) 0.15 (published: self_improving_loop E2: mean -6.8%/yr, 142 of 143 negative, best TSMOM(250) +0.06%/yr). 200 seeds; 14 rules planted per seed. FWER Monte Carlo SE at 5%: 0.015.

| configuration | procedure | FWER | FDR | power | mean false rejections | mean true rejections |
|---|---|---|---|---|---|---|
| null | stepm | 0.070 | 0.070 | - | 0.28 | 0.00 |
| null | holm | 0.035 | 0.035 | - | 0.09 | 0.00 |
| null | bh | 0.045 | 0.045 | - | 0.46 | 0.00 |
| null | by | 0.030 | 0.030 | - | 0.10 | 0.00 |
| null | naive | 0.625 | 0.625 | - | 8.90 | 0.00 |
| IR 0.5 | stepm | 0.065 | 0.021 | 0.167 | 0.24 | 2.34 |
| IR 0.5 | holm | 0.035 | 0.011 | 0.070 | 0.09 | 0.98 |
| IR 0.5 | bh | 0.090 | 0.036 | 0.151 | 0.88 | 2.12 |
| IR 0.5 | by | 0.040 | 0.015 | 0.052 | 0.14 | 0.73 |
| IR 0.5 | naive | 0.625 | 0.292 | 0.606 | 8.04 | 8.49 |
| IR 1.0 | stepm | 0.065 | 0.013 | 0.766 | 0.26 | 10.72 |
| IR 1.0 | holm | 0.035 | 0.005 | 0.618 | 0.09 | 8.65 |
| IR 1.0 | bh | 0.185 | 0.039 | 0.827 | 1.11 | 11.57 |
| IR 1.0 | by | 0.050 | 0.009 | 0.683 | 0.18 | 9.56 |
| IR 1.0 | naive | 0.625 | 0.244 | 0.966 | 8.04 | 13.53 |

Decision: StepM FWER (max over configurations) 0.070 (<= 0.05, the point estimate as fixed before the run and the one convention of D-D6-14: no); pooled power StepM 0.466 vs Holm 0.344 (ratio 1.36, bar 1.2) -> **Holm becomes primary in every family (automatic)**. The pre-registered expectation was a small gain (Schultzberg 2026).

## D6.3 methodology-H9: contamination discount of the old vault

Openings simulated (primary, the PREREG list read literally): 9.9.24 28, V0.03 2, V0.05 37, V0.06 11, 9.9.24 (uncounted, as recorded) 28, V0.03 (uncounted, as recorded) 2, V0.05 (uncounted, as recorded) 37 = 145 tests in one null year of 365 days; de-duplicated reading (the three 'uncounted' openings are 9.9.24, V0.03 and V0.05 themselves): 78. 10,000 null years per world (lib.synthetic of each published pair, correlation across the year's tests 0.3/0.6/0.9).

| world (pair, rho) | K 78: best SR q95 / best t q95 / best NW t q95 | K 145: best SR q95 / best t q95 / best NW t q95 | K 300: best SR q95 / best t q95 / best NW t q95 |
|---|---|---|---|
| v7z|0.6 | 2.07 / 2.07 / 2.63 | 2.17 / 2.17 / 2.74 | 2.31 / 2.31 / 2.86 |
| v7z|0.3 | 2.19 / 2.19 / 2.71 | 2.34 / 2.34 / 2.89 | 2.52 / 2.52 / 3.08 |
| v7q|0.3 | 2.28 / 2.28 / 2.77 | 2.45 / 2.45 / 2.94 | 2.62 / 2.62 / 3.13 |
| v7z|0.9 | 1.86 / 1.86 / 2.42 | 1.95 / 1.95 / 2.51 | 2.03 / 2.03 / 2.61 |
| v7q|0.9 | 1.93 / 1.93 / 2.47 | 2.01 / 2.01 / 2.55 | 2.09 / 2.09 / 2.66 |
| v7q|0.6 | 2.13 / 2.13 / 2.65 | 2.25 / 2.25 / 2.75 | 2.38 / 2.38 / 2.91 |
| V7|0.3 | 2.49 / 2.49 / 2.57 | 2.59 / 2.59 / 2.69 | 2.73 / 2.73 / 2.82 |
| V7|0.6 | 2.37 / 2.37 / 2.50 | 2.48 / 2.48 / 2.61 | 2.58 / 2.58 / 2.73 |
| V7|0.9 | 2.02 / 2.02 / 2.16 | 2.10 / 2.10 / 2.25 | 2.17 / 2.17 / 2.34 |

**Discount (primary, the largest over the 9 worlds, K = 145): best annualized SR 2.59, best t 2.59 (Newey-West t 2.94).** De-duplicated K = 78: SR 2.49, t 2.49; K = 300: SR 2.73, t 2.73. An S3 statistic below the discount is "consistent with selection noise". The K = 78 and K = 300 rows are sensitivities of the test count (D-D6-5) and are printed beside the discount wherever it is used.

Published old-vault results against the discount (t statistics as published; they are of different kinds and are compared only as written):

| result | t | above the discount t? |
|---|---|---|
| V0.05 mag_1d (HAR magnitude, vault t) | 5.59 | yes |
| V0.05 direction from 30 positioning tests (best t) | -1.83 | no |
| V0.05 direction from volatility and returns (t) | 0.59 | no |
| V0.03 R3 lots from 2022, 0.25% (t) | 0.43 | no |
| V0.03 R3 lots from 2022, 0% (t) | 1.01 | no |

## D6.4 methodology-H10: calibration of this program's own error rates

50 null and 50 planted worlds (the first half of the planted worlds at IR 0.5, the second at IR 1.0; 9 planted arms per planted world: F-VOL 3, F-DIST 3, F-SLEEVE 2, F-RISK 1). Family test primary per D6.2: **holm**. Monte Carlo SE of a 5% rate on 50 worlds: 0.031.

| gate | family test | FWER null worlds | FWER planted worlds | FDR planted worlds | FWER (max) | FDR (max) | power IR 0.5 | power IR 1.0 | null worlds with a pass |
|---|---|---|---|---|---|---|---|---|---|
| written | stepm | 0.020 | 0.000 | 0.000 | 0.020 | 0.020 | 0.000 | 0.133 | 1 of 50 |
| written | holm | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.089 | 0 of 50 |
| tight | stepm | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.022 | 0 of 50 |
| tight | holm | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.009 | 0 of 50 |

Per-family pass rate of null arms in null worlds (gate as written, holm): F-CRASH 0.0000, F-DIST 0.0000, F-EXEC 0.0000, F-FALLBACK 0.0000, F-MULTI 0.0000, F-RISK 0.0000, F-SHORT 0.0000, F-SLEEVE 0.0000, F-VOL 0.0000.

Decision: FDR <= 10% and FWER <= 5% for the gate as written (point estimates, D-D6-14): **met: verdicts stand as written**.

## D6.5 continuous_learning-H10V (+ -H1): harm CUSUM, replicated first

Design ARL0 1,825 days (5 years). Note's design threshold (Siegmund, reference IR -2, unit variance): h = 16.995. PYS replica: reference IR -1 (midpoint of 0 and -2), h recalibrated per series by bootstrap (mean block 10 days).

| world | PYS h | PYS ARL0 (ratio) | note ARL0 (ratio) | IR -2 median delay PYS / note | IR -3 | IR -5 | within 180 days at IR -3 PYS / note | PYS S1-calibrated on S2 (ratio) | note on S2 (ratio) |
|---|---|---|---|---|---|---|---|---|---|
| v7z | 5.13e+03 | 1831 (1.00) | 290 (0.16) | 378 / 33 | 364 / 32 | 292 / 30 | 0.43 / 0.95 | 1332 (0.73) | 334 (0.18) |
| v7q | 4.18e+03 | 1850 (1.01) | 296 (0.16) | 412 / 32 | 380 / 32 | 307 / 29 | 0.43 / 0.95 | 1151 (0.63) | 335 (0.18) |
| V7 | 1.74e+03 | 1854 (1.02) | 228 (0.12) | 879 / 31 | 825 / 30 | 796 / 29 | 0.33 / 0.94 | 31602 (17.32) | 320 (0.18) |
| iid | 32.6 | 1828 (1.00) | 1590 (0.87) | 259 / 227 | 179 / 143 | 107 / 80 | 0.51 / 0.62 | - | - |

Decision: PYS ARL0 within [0.7, 1.5] x design in every published world: yes; note design: no. Pooled median delay at IR -3: PYS 499, note 31 days -> **no proposal** (both arms must meet the ARL0 band; H10V: record the miss; the e-CUSUM fallback of H1 is not part of this PREREG entry).

## D6.6 continuous_learning-H11V (+ -H2): detector calibration needs standardization

Streams built with the exposure in force on day t = exposure[t] (D-D6-13), on the day and on each of its hours. Numbers of the D-D6-13 rerun; the main run's (exposure[t-1]) follow the tables.

**daily** (14,600,000 bootstrap observations; stream: 4,360 observations, SD raw 0.01555, SD standardized 0.792, zero share 0.418, block 10.0; DDM error rates raw 0.081, standardized 0.072)

| detector | input | alarms (bootstrap) | alarms (design) | ARL0 realized | ARL0 design | ratio | in [0.7, 1.5] | outside the band | ratio vs own-scale Gaussian design | note |
|---|---|---|---|---|---|---|---|---|---|---|
| ADWIN | raw | 0 | 28 | never | 521429 | n/a | no | yes | n/a | realized ARL0 > 14600000 obs, so the ratio is > 28.0 |
| ADWIN | std | 303 | 28 | 48185 | 521429 | 0.09 | no | yes | 0.08 |  |
| PH | raw | 0 | 8502 | never | 1717 | n/a | no | yes | n/a | realized ARL0 > 14600000 obs, so the ratio is > 8502.0 |
| PH | std | 5642 | 8502 | 2588 | 1717 | 1.51 | no | yes | 0.81 |  |
| PH without forgetting | raw | 0 | 8667 | never | 1685 | n/a | no | yes | n/a | realized ARL0 > 14600000 obs, so the ratio is > 8667.0 |
| PH without forgetting | std | 5801 | 8667 | 2517 | 1685 | 1.49 | yes | no | 0.81 |  |
| DDM | raw | 6444 | 2057 | 2266 | 7098 | 0.32 | no | yes | n/a |  |
| DDM | std | 4242 | 2251 | 3442 | 6486 | 0.53 | no | yes | n/a |  |

daily: standardized in band for ADWIN, PH, DDM: no; raw outside the band for 3 of 3 -> not met.

**hourly** (17,520,000 bootstrap observations; stream: 104,640 observations, SD raw 0.00314, SD standardized 0.740, zero share 0.421, block 25.2; DDM error rates raw 0.060, standardized 0.047)

| detector | input | alarms (bootstrap) | alarms (design) | ARL0 realized | ARL0 design | ratio | in [0.7, 1.5] | outside the band | ratio vs own-scale Gaussian design | note |
|---|---|---|---|---|---|---|---|---|---|---|
| ADWIN | raw | 0 | 55 | never | 318545 | n/a | no | yes | n/a | realized ARL0 > 17520000 obs, so the ratio is > 55.0 |
| ADWIN | std | 6277 | 55 | 2791 | 318545 | 0.01 | no | yes | 0.00 |  |
| PH | raw | 0 | 10901 | never | 1607 | n/a | no | yes | n/a | realized ARL0 > 17520000 obs, so the ratio is > 10901.0 |
| PH | std | 6385 | 10901 | 2744 | 1607 | 1.71 | no | yes | 0.82 |  |
| PH without forgetting | raw | 0 | 11066 | never | 1583 | n/a | no | yes | n/a | realized ARL0 > 17520000 obs, so the ratio is > 11066.0 |
| PH without forgetting | std | 6318 | 11066 | 2773 | 1583 | 1.75 | no | yes | 0.84 |  |
| DDM | raw | 20552 | 295 | 852 | 59390 | 0.01 | no | yes | n/a |  |
| DDM | std | 5765 | 409 | 3039 | 42836 | 0.07 | no | yes | n/a |  |

hourly: standardized in band for ADWIN, PH, DDM: no; raw outside the band for 3 of 3 -> not met.

Decision (daily and hourly): **not met**.

**Superseded run (main run, exposure[t-1]; D-D6-13).** Realized / design ARL0 ratio, main run vs D-D6-13 rerun (own-scale ratio in brackets):

| detector | input | daily: main run | daily: D-D6-13 | hourly: main run | hourly: D-D6-13 |
|---|---|---|---|---|---|
| ADWIN | raw | > 28.0 (no realized alarm) | > 28.0 (no realized alarm) | > 55.0 (no realized alarm) | > 55.0 (no realized alarm) |
| ADWIN | std | 0.16 [0.13] | 0.09 [0.08] | 0.01 [0.01] | 0.01 [0.00] |
| PH | raw | > 8502.0 (no realized alarm) | > 8502.0 (no realized alarm) | > 10901.0 (no realized alarm) | > 10901.0 (no realized alarm) |
| PH | std | 1.55 [0.84] | 1.51 [0.81] | 1.82 [0.93] | 1.71 [0.82] |
| PH without forgetting | raw | > 8667.0 (no realized alarm) | > 8667.0 (no realized alarm) | > 11066.0 (no realized alarm) | > 11066.0 (no realized alarm) |
| PH without forgetting | std | 1.56 [0.84] | 1.49 [0.81] | 1.88 [0.96] | 1.75 [0.84] |
| DDM | raw | 0.30 | 0.32 | 0.03 | 0.01 |
| DDM | std | 0.54 | 0.53 | 0.12 | 0.07 |

Streams, main run vs D-D6-13: daily SD standardized 0.791 vs 0.792, DDM error rate raw 0.081 vs 0.081, standardized 0.070 vs 0.072; hourly SD standardized 0.756 vs 0.740, DDM error rate raw 0.059 vs 0.060, standardized 0.048 vs 0.047. Main-run decision: not met; D-D6-13: not met.

## Notes on reading the results

- D6.2: StepM's FWER estimate in the unplanted worlds is 0.070 (14 of 200 seeds); a procedure whose true FWER is exactly 5% shows 14 or more in 0.13 of such experiments, so this run alone is weak evidence that lib's StepM is oversized (the verifier's independent run gave 0.085, 17 of 200). The rule is on the point estimate (D-D6-14), so the pre-specified switch to Holm applies; a Monte Carlo band at 200 seeds (0.080) would have kept StepM, and that reading is not used. StepM found 1.36x Holm's planted edges.
- D6.4: with the primary family test (holm) no null world produced a pass, and the program's power is small: 0.000 at IR 0.5 and 0.089 at IR 1.0 (share of planted arms passing), in line with batch L's power table (most arms descriptive-shadow). The gate stack is conservative, not leaky, in these worlds.
- D6.5: the published family-minus-V7ns series are exactly 0 on 57-70% of days. An EWMA sigma decays during a zero run and the next non-zero day becomes a very large standardized value, so the note's design with its Gaussian threshold alarms every 7-10 months (ARL0 228-296 days against 1,825; on i.i.d. data it is 0.87 x design). The PYS replica meets its ARL0 only because its threshold is recalibrated on the same series (h 1,700-5,100 against 33 on i.i.d. data); that makes its median delay at IR -3 one to two years, and calibrated on S1 and run on S2 its ARL0 is 0.63 to 17 x design. Neither arm is a usable automatic-rollback detector on these streams as specified.
- D6.6 (D-D6-13 numbers): daily: raw inputs never alarm for ADWIN, PH, PH without forgetting; standardized ratios to the unit-scale design ADWIN 0.09, PH 1.51, PH without forgetting 1.49, DDM 0.53; against an i.i.d. Gaussian at the standardized stream's own SD (0.79; the excess is exactly 0 on 42% of the days, when V7ns is fully invested) ADWIN 0.08, PH 0.81, PH without forgetting 0.81 (inside the band: PH, PH without forgetting). hourly: raw inputs never alarm for ADWIN, PH, PH without forgetting; standardized ratios to the unit-scale design ADWIN 0.01, PH 1.71, PH without forgetting 1.75, DDM 0.07; against an i.i.d. Gaussian at the standardized stream's own SD (0.74; the excess is exactly 0 on 42% of the hours, when V7ns is fully invested) ADWIN 0.00, PH 0.82, PH without forgetting 0.84 (inside the band: PH, PH without forgetting). The own-scale ratios are secondary and decide nothing.
- Trial statuses: for D6.6 a raw arm's 'passed' means its ratio is outside the band as the rule requires, a standardized arm's 'passed' means inside the band; D6.4's 'tighter gate' status records whether its FDR is <= 10%, and that gate is not applied because the gate as written met the rule.

## Deviations and interpretations (2.14)

- D-D6-1 Seeds. 2.8 says seed = 20261216 + the entry number; the D entries have no single number, so D6.k uses 20261216 + 600 + k (D5 used + 5 for its batch).
- D-D6-2 Demeaning. The published pairs are demeaned on their active (non-zero) days, as D5 did, so the structural zero days (family and V7ns in the same position) stay exactly 0; plain demeaning would turn 57-70% of the days into a small constant. Planted effects on those series are put on the active days, scaled by 1/p_active (D5's D-D5-2).
- D-D6-3 D6.1. 'Pass' = D5's promotion test as D5 chose it (tLD), without futility and floor; 'equal false pass' = a constant multiple of each arm's boundaries; arm (c) merges volatility_regimes-H9, whose statistic is (a)'s: it is (a)'s statistic on the placebo pairs, judged by both parts of D6.1's rule, its placebo false pass <= 5% and (a)'s days condition (the docstring fixed before the run says '(c) inherits (a)'s days'; the report code of the main run applied the first part only: D-D6-16); each arm runs on its own centred null; arm (b)'s null removes the full-sample intercept on every day. The decision cells (IR 2, IR 3 where the raw median is not reached) were fixed before the run.
- D-D6-4 D6.2. The loop rules are rebuilt on lib's engine close and lib's V7ns at 1,000 USD (the loop used goal_research/competitive's daily close and vol_core's V7ns); IR 0.5 and IR 1.0 are run as two configurations on the same 14 planted rules (not mixed in one world); StepM is lib's procedure, vectorized and checked against lib.stepm; Holm/BH/BY use the marginal bootstrap p-values of the same draws (with 5,000 draws a p-value is a multiple of 0.0002).
- D-D6-5 D6.3. The PREREG adds 'the three earlier uncounted openings at their recorded counts' to the four counted openings; app/trials.py and research_V0.06/RESULTS.md say those three are 9.9.24, V0.03 and V0.05 themselves (counted later in BACKFILL). The literal reading (K = 145, the larger discount, counting those three twice) is primary; the de-duplicated K = 78 is printed beside it. V0.03 counts its 2 R3 lot tests (its 28-frame cells and the 324-cell grid of that opening had no proposal alive in the vault and are not counted). The openings by the goal_research studies (self_loop, zero_fee_edge, vol_targeted_core, competitive, market_making; self_improving_loop.md) are not in the PREREG list; K = 300 is printed as a sensitivity. The tests of a year share one common factor at the pre-set correlation; they are modelled as return-difference series (annualized SR and t), although the recorded openings scored different statistics.
- D-D6-6 D6.4 is a model of the gate stack, not a rerun of every entry's own conditions: each arm is a studentized mean of a synthetic loss-differential series with its sample size and horizon; the entries' own extra conditions (CVaR and MaxDD bars, CAGR margins, calibration slopes, coverage) are not modelled (they can only remove passes, so the measured FWER and FDR are upper bounds in that respect); families are independent (the conservative direction for a union); the 7 non-passable arms are members that never pass; Holm members (2.8) get their own bootstrap p-values and Holm at the family level, separately from the StepM members (2.8 names no split); the tighter gate's 1% also applies to the Holm members; sub-daily arms (B7.5 1 h and 4 h) are capped at 2,922 observations; arms with fewer than 200 observations in a window are spread over the window as event samples; extra sub-windows (window ids 2 and 3 of spans_by_arm.csv) are not modelled; DSR uses the S2 series (as L.11).
- D-D6-7 D6.5. The PYS replica follows cusumActMgr.R on the daily difference x_t instead of monthly log excess returns, with lambda 0.10 / 0.20 per day as written; harm good IR 0 and bad IR -2 put its reference at -1; the note's design uses lambda 0.94 (2.5's EWMA) and PYS's initial sigma; sigma is floored at 1e-12 (a zero day gives IR 0). ARL0 is the renewal estimate (days / alarms) with the restart rule; harm is present from day 1. The PREREG's mean block of 10 days is used (not Politis-White).
- D-D6-8 D6.6. 'V7ns excess returns' = V7ns over hold, built as (exposure in force - 1) x BTC return for days and hours, with the exposure in force on day t = the frozen engine's exposure[t] (the day's rebalance trades at its first 5-minute bar), on the day and on each of its 24 hours; corr(exposure[t] x R_t, the engine's V7ns return) = 0.9925, the alignment of D5's A/A (corrected wording: the main run used exposure[t-1], corr 0.9664, and cited D5's 0.9925, which belongs to exposure[t]: D-D6-13). sigma-hat standardization = the forecast SD of the excess, |e - 1| x HAR sigma-hat (hourly / sqrt 24); design ARL0 = i.i.d. N(0, 1) for ADWIN and PH (the defaults' unit scale; own-scale Gaussian printed beside), i.i.d. Bernoulli at the stream's error rate for DDM; DDM's binary stream is 'a large loss' (raw below -SD, standardized below -1), since the excess series has no natural binary error stream. ADWIN and PH are lib_stats' forms (lib's ADWIN checks every split of an exact window capped at 5,000 points; river's ADWIN compresses the window into exponential buckets and adjusts m by the minimum window, which this machine cannot read: the ADWIN numbers describe lib's form). DDM follows river's source (checks from n > 30); lib_stats.DDM checks from n >= 30, a one-step difference: a corrected copy is in b_D6.py (lib.py is not edited) and both counts are printed in the validation line.
- D-D6-9 D6.3 draws its null years with lib.synthetic's construction vectorized (b_D6.synth_fast: the same standardization, stationary bootstrap and common-factor mixing; a different random stream), because 90,000 calls of lib.synthetic with 300 series each would take about an hour; a check on 200 draws matched lib.synthetic's SD, cross-correlation and kurtosis. The verifier's re-derivation with lib.synthetic itself (V7 | rho 0.3, K = 145) gave 2.57 and 2.68 on 4,000 and 1,500 years against 2.59 here; D6.4 calls lib.synthetic itself.
- D-D6-10 Aborted first attempt. The first registered start stopped while building the D6.6 inputs (pandas 3 keeps this index at a non-nanosecond resolution, so the epoch-day arithmetic in d66_streams failed) after registering its 17 trials and running the synthetic validation, before any world ran; no result was computed or printed. The day and hour arithmetic was fixed, the 17 orphaned keys were closed as archived (they stay counted, 2.9) and the batch was started again under new keys (the code hash changed).
- D-D6-11 Bug found after the first run, D6.1 rerun (2.14). Arm (b)'s null (the full-sample intercept removed on every day) turns a window of structural-zero days into a small constant; the OLS residuals of such a window are floating-point dust and the fixed-b intercept t ran to about 1e15 (first run: placebo false pass of (b) 0.081 and an equal-fp constant of 2e15). Fix: a window whose long-run variance is below 1e-12 x its mean square has t = 0 (b_D6.REL_V, in both t functions; it cannot bind on raw and (a), whose zero days stay exactly 0). All D6.1 arms were rerun on the same inputs and seeds as counted variant trials. The fix was found by its impossible value (an equal-fp constant of 2e15), not chosen for an outcome. That rerun is itself superseded by D-D6-13; both earlier runs are printed for the record.
- D-D6-12 Code edited after the main run (provenance; extended in the fix round). SHA-256 (first 12 hex) of b_D6.py / b_D6_report.py: main run (its 17 keys) ccb17cfa058d / abd10a60dfde; D-D6-11 rerun (its 3 keys) ba7cdaf2a8d7 / d809a682c986; after that rerun b_D6_report.py was edited once more without its hash being recorded (baee0b2e1666; it wrote no trial line and ran no world) and that version rendered the RESULTS_D6.md of 19:59, which this file replaces; fix round (verification): the D-D6-13 rerun's 11 keys hash 94d9522e5780 / 04c08bd3a711; every rendering of this file now appends its hashes to D6.json log.renders (2026-12-16 20:59:59: 94d9522e5780 / 04c08bd3a711; the last is this file). Edits after the main run: b_D6.py gained the D-D6-11 guard (used only by D6.1's t functions), the rerun paths, the exposure fix (D-D6-13: published, placebo_pairs, d66_streams, d61_inputs, d66_tasks) and the fix-round paragraph of its docstring (the pre-run text is unchanged); b_D6_report.py gained the rerun sections, the corrected D6.1 decision code (D-D6-14 to D-D6-16), the reading notes and the verification log. D6.2-D6.5 never call the changed code paths, so their results stand as run.
- D-D6-13 Exposure alignment bug (found by the verification), D6.1 and D6.6 rerun (2.14). published() set the exposure in force on day t to exposure[t-1]; in the frozen engine exposure[t] is already in force on day t (the day's rebalance trades at its first 5-minute bar and exposure[t] is written at its last bar). Check on the inputs: corr(exposure x R, engine V7ns return) 0.9925 with exposure[t] and 0.9664 with exposure[t-1] (D6.json log.rerun13.d61_meta.alignment; D5's A/A used exposure[t]). The bug mis-specified D6.1's placebo pairs (every arm's placebo world) and D6.6's daily and hourly V7ns excess streams; D6.1's pair worlds and D6.2-D6.5 do not use the exposure. Fix: exposure[t] (b_D6.EXPO_LAG = 0). Every D6.1 arm (3) and every D6.6 arm (8) was rerun on the same seeds as 11 counted variant trials at 2026-12-16 20:59:59; the D6.1 pair worlds reproduce the D-D6-11 rerun exactly (v7z yes, v7q yes, V7 yes). The fix follows the engine's definition and D5's alignment; it was not chosen for an outcome. The superseded numbers are printed beside the new ones.
- D-D6-14 One convention for '<= 5%' across D6 (verification). The PREREG writes 'false pass <= 5%' (D6.1), 'FWER <= 5%' (D6.2, D6.4) and 'FDR <= 10%' (D6.4), and volatility_regimes-H9 writes '<= the nominal 5%'. The one convention: the Monte Carlo point estimate against the nominal value. D6.2 and D6.4 used it as fixed before the run; D6.1's pre-run text used D5's band 0.0543 (the upper Monte Carlo band of 5% at 10,000 runs); D6.1 now uses 0.05 and prints the band beside it; every D6.1 decision is the same under both. A band at D6.2's own 200 seeds would be 0.080, which would put StepM's 0.070 inside and keep StepM primary (power ratio 1.36 >= 1.2); that reading is not used, because D6.2's rule was fixed on the point estimate before the run (and the verifier's independent run gave StepM 0.085, 17 of 200, above even 0.080). The switch to Holm stands.
- D-D6-15 Interpretation of D6.1's days condition: '>= 10% fewer median days at equal false pass in every one of the 6 primary cells (3 published pairs x 2 edge types at IR 2)'. The PREREG and methodology-H4 do not say 'in every world'; this reading was written in b_D6.py's docstring before the run, and it decides (a) (v7z and v7q ratios 0.75-0.79, V7 1.00). Beside it, for information only, the pooled reading (median days on all paths of the 6 cells pooled) and the median of the 6 cell ratios are printed; the verdict as pre-specified stands.
- D-D6-16 D6.1 (c) relabelled (verification). (c) is (a)'s statistic on the placebo pairs, so it is judged by both parts of D6.1's rule: placebo false pass <= 5% and (a)'s days condition; the report code of the main run and of the D-D6-11 rerun applied the false-pass part only and recorded (c) 'passed'. (a)'s days condition is not met in any run, so (c) is not met in every run. summarize_61 now applies both parts; the two earlier (c) keys got a correcting 'failed' line in out/trials.jsonl; the D-D6-13 (c) trial carries the corrected rule. No later batch may read (c) as a reason to report the sigma-standardized test next to the raw test in the vault.
- D-D6-17 Trial fields (2.9). sr = 'its t or Sharpe': a deterministic arm of D6 has neither, so sr is left empty on every D6 row (as D5 did) and each row's note carries its decision statistic. n = paths (D6.1: 10,000 per world), seeds or worlds (D6.2: 200; D6.4: 100), null years (D6.3: 10,000), bootstrap observations (D6.5: 2,000 x 7,300; D6.6: daily + hourly bootstrap observations, 32,120,000). The main run's D6.6 rows had no n; they got an 'archived' line with n when the D-D6-13 rerun superseded them.

## Verification log (adversarial verification of D6, fix round)

- 1 (serious) D6.1 (c) verdict did not follow the rule. **Fixed.** (c) is now judged by both parts of D6.1's rule (D-D6-16): placebo false pass of (a)'s statistic 0.0232 (<= 0.05: yes) and (a)'s days condition (not met; (a)'s cell ratios v7z CM 0.77; v7z CS 0.75; v7q CM 0.79; v7q CS 0.79; V7 CM 1.00; V7 CS 1.00) -> **not met**; also not met in the main run and the D-D6-11 rerun (corrected decisions printed in the D6.1 section). The verdict table, the summary and the trial records are corrected (a 'failed' line on the two earlier (c) keys; the D-D6-13 (c) trial is 'failed'), with the sentence that no later batch may cite (c) as a reason to report the sigma-standardized test beside the raw one. On the fragility of the false-pass part: the verifier's draws in the mis-aligned world (0.045-0.060) are superseded; in the corrected world it is 0.0232 (SE 0.0015), read against 0.05 (D-D6-14).
- 2 (serious) Off-by-one exposure alignment. **Confirmed and fixed** (D-D6-13): corr(exposure x R, engine V7ns return) 0.9925 at lag 0 vs 0.9664 at lag 1 on this machine. Every D6.1 arm and every D6.6 arm rerun on the same seeds as 11 counted variant trials. D6.1 placebo false pass (raw / a / b): mis-aligned 0.0352 / 0.0477 / 0.0367 -> corrected 0.0173 / 0.0232 / 0.0183; pair worlds unchanged (identical). D6.6 PH std ratio daily 1.55 -> 1.51, hourly 1.82 -> 1.71; ADWIN std daily 0.16 -> 0.09, hourly 0.01 -> 0.01; DDM std daily 0.54 -> 0.53, hourly 0.12 -> 0.07. Verdicts: D6.1 (a) not met, (b) not met, (c) not met; D6.6 not met (main run: not met). D-D6-8's wording is corrected.
- 3 (minor) 'every one of the 6 cells' reading not listed. **Fixed** (D-D6-15): listed as an interpretation fixed before the run; the pooled reading is printed for information: (a) 420 vs raw 532 days pooled (ratio 0.79; 10% fewer: yes), median cell ratio 0.79; (b) 504 vs 532 (ratio 0.95; no), median cell ratio 0.94. The verdicts as pre-specified stand.
- 4 (minor) '<= 5%' read two ways. **Fixed** (D-D6-14): one convention for D6, the point estimate against the nominal value; D6.1 now uses 0.05 with the pre-run band 0.0543 printed beside (no D6.1 decision changes); D6.2 unchanged (0.070 > 0.05; a band at 200 seeds, 0.080, would have kept StepM and is not used, as disclosed). The switch to Holm stands.
- 5 (minor) Provenance and trial fields. **Fixed**: D-D6-12 now lists every code hash, including the unrecorded b_D6_report.py baee0b2e1666 that rendered the superseded 19:59 file, and every rendering appends its hashes to D6.json log.renders (this file: b_D6.py 94d9522e5780, b_D6_report.py 04c08bd3a711). n: the D-D6-13 D6.6 rows carry n (32,120,000 bootstrap observations); the main run's D6.6 rows got an 'archived' line with n. sr: **not filled, with reason** (D-D6-17): a deterministic D6 arm has no t or Sharpe, as in D5; the decision statistic is in each row's note.
- 6 (minor) D6.3 test counts. **No change needed**: K = 145 (literal, counts the three uncounted openings twice, the conservative choice) stays primary with K = 78 and K = 300 printed beside it; D-D6-5 now also says that V0.03's 324-cell grid is not counted. The verifier's re-derivation with lib.synthetic itself (2.57 and 2.68 against 2.59 for V7 | rho 0.3; 2.29 against 2.34 for v7z | 0.3) is within the Monte Carlo spread of the different random streams (D-D6-9).

## Trial records (2.9)

out/trials.jsonl (written through trials.Trials as research_V0.06/r_v006.py::count_vault). Batch D6 registered 17 counted trials in family deterministic (one per listed arm) and updated each to ran and passed / failed; the 17 keys of the aborted first start are archived (D-D6-10); the D6.1 rerun (D-D6-11) added 3 counted variant trials; the D-D6-13 rerun added 11 (3 D6.1, 8 D6.6). Correcting status lines of the fix round: the (c) keys of the main run and of the D-D6-11 rerun got a 'failed' line (D-D6-16); the 8 D6.6 keys of the main run got an 'archived' line with n (superseded by the D-D6-13 rerun; D-D6-17). sr is empty on every D6 row (a deterministic arm has no t or Sharpe; D-D6-17). Every key stays counted.

| entry | arm | key (first 16) | final status | n |
|---|---|---|---|---|
| D6.1 | a vol-scaled | 9ff1099321096f83 | failed | 10000 |
| D6.1 | b beta-adjusted | c975bf1d2a762f92 | failed | 10000 |
| D6.1 | c sigma-standardized placebo | ebba2d9fa49d511e | failed | 10000 |
| D6.2 | StepM vs Holm | 1b262d58fd9155a1 | failed | 200 |
| D6.3 | discount | 31bbfd9cdaed873f | passed | 10000 |
| D6.4 | gate as written | e76ee328acd89bea | passed | 100 |
| D6.4 | tighter gate | c817e3c8f09d6c18 | passed | 100 |
| D6.5 | PYS replica | 29e9c10c7d0ed6d1 | passed | 14600000 |
| D6.5 | note design | e2b061a2db439b73 | failed | 14600000 |
| D6.6 | ADWIN raw | c2a55d2c15f78ca1 | archived | 32120000 |
| D6.6 | ADWIN std | ae31027e2099e96e | archived | 32120000 |
| D6.6 | PH raw | d8d5ee170467a2a4 | archived | 32120000 |
| D6.6 | PH std | b98be92f35bdc044 | archived | 32120000 |
| D6.6 | DDM raw | 931008301c80125c | archived | 32120000 |
| D6.6 | DDM std | ad0d3630bddd1fc8 | archived | 32120000 |
| D6.6 | PH no-forgetting raw | 6581143fe769685b | archived | 32120000 |
| D6.6 | PH no-forgetting std | 79d936cae4052c67 | archived | 32120000 |
| D6.1 rerun (D-D6-11) | a vol-scaled | b785ba2ffeb5bf4a | failed | 10000 |
| D6.1 rerun (D-D6-11) | b beta-adjusted | cca34da4e1523e4e | failed | 10000 |
| D6.1 rerun (D-D6-11) | c sigma-standardized placebo | e50fd8ca99f34068 | failed | 10000 |
| D6.1 rerun (D-D6-13) | a vol-scaled | 20507da66845582f | failed | 10000 |
| D6.1 rerun (D-D6-13) | b beta-adjusted | 87d3391e4f6e0a6f | failed | 10000 |
| D6.1 rerun (D-D6-13) | c sigma-standardized placebo | 8bab510b944d4284 | failed | 10000 |
| D6.6 rerun (D-D6-13) | ADWIN raw | a33e0016994baf1d | passed | 32120000 |
| D6.6 rerun (D-D6-13) | ADWIN std | 5289de969a56f180 | failed | 32120000 |
| D6.6 rerun (D-D6-13) | PH raw | 25aab98d0479ab73 | passed | 32120000 |
| D6.6 rerun (D-D6-13) | PH std | e0d7c0578ed135af | failed | 32120000 |
| D6.6 rerun (D-D6-13) | DDM raw | 6fba7374634e595a | passed | 32120000 |
| D6.6 rerun (D-D6-13) | DDM std | 0dded732da2de5e8 | failed | 32120000 |
| D6.6 rerun (D-D6-13) | PH no-forgetting raw | 9341d26058d0ae26 | passed | 32120000 |
| D6.6 rerun (D-D6-13) | PH no-forgetting std | 0c1984a5d7d57070 | failed | 32120000 |

No vault_open trial (no S3 outcome was read).

## Files

- research_V0.11/b_D6.py, b_D6_report.py
- out/D6/D6.json (all numbers and the run log; summary.D61 and summary.D66 are the D-D6-13 rerun, summary.D61_first_run, D61_rerun61 and D66_first_run the superseded runs; log.renders holds the code hashes of every rendering), out/D6/RESULTS_D6.md, out/D6/contamination_discount.json (D6.3, for 2.11 e), out/D6/program_fdr.json (D6.4, for every family verdict), out/D6/family_test_primary.json (D6.2)
