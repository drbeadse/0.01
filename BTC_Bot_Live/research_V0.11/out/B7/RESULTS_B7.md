# RESULTS_B7: batch B7, volatility, distribution and band forecasts (research_V0.11)

PREREG.md SHA-256 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab (checked unchanged before the run and before fix round 1; out/prereg.sha256). Registered run on 2026-12-16 (UTC) in 8 minutes with 2 processes (1 thread each); fix round 1 (B7.6 only, D-B7-12) on 2026-12-17 00:05:43 UTC. Code: b7_forecasts.py 9d2e2a29133e (registered run) and 564de36b9af3 (fix round 1), b7_report.py; lib.py, lib_stats.py, lib_engine.py of batch L (not edited). Bot modules: magnitude, histstore, trials from batch L's snapshot; allhz.py and rangemodel.py copied once into cache/B7_snapshot (hashes in out/B7/B7_snapshot.sha256: allhz bb14e8903229, rangemodel 64ef62a1ce63). Development used synthetic minutes (a stationary bootstrap of whole days of demeaned 1-minute returns) and a throw-away register; on real data the registered run ran once (after a first launch that failed before producing any result, D-B7-11) and fix round 1 reran B7.6 after a bug fix (D-B7-12) (2.13, 2.14). It reads S3 outcomes, so vault_open trials are counted (vault_2025: B7, and B7 fix round 1). Fix round 2 (adversarial verification; 2026-12-17 00:51:20 UTC; code b7_forecasts.py 69c428e198f4; PREREG hash checked again) reran B7.6 after a label-closure fix (D-B7-13), re-evaluated the unchanged B7.5 bands and the B7.1 j1/j2 forecasts, and logged seven interpretations (D-B7-14..20); a third vault_open ('B7 fix round 2') is counted. See 'Fix round 2' and 'Verification log'.

Input checks inside the run (no outcome printed): RV5 rebuilt here equals lib.rv5_daily (max rel. diff 0.00 on 4724 days); the engine close equals lib.daily_close('engine'); the HAR reference recomputed here equals lib.har_benchmark (max rel. diff 0.00 over h = 1, 7, with and without smearing). Switch date (2.5): 2017-12-31. Coin Metrics inputs end 2026-05-24.

## Summary

- **B7.5-4h (conformal PID on the 4-hour 80% band; powered): registered status passed, but rule met only at the pre-set 00 UTC phase; fails at the 01, 02, 03 UTC phases and pooled over the four phases (not robust).** At the evaluation phase fixed before the run (origins at 00, 04, ..., 20 UTC; logged now as D-B7-14) every condition holds: P(miss after miss) 0.219 / 0.209 (S1 / S2; 90% upper 0.236 / 0.226) against R53's 0.228 / 0.232; LR_ind p 0.0926 / 0.3993; coverage 0.795 / 0.798 with 90% CIs inside [78%, 82%]; interval score -0.0057 / -0.0037 relative to R53 (non-inferiority met); Holm-adjusted family p 0.0224; S3 on the passing side of every bound (P(m|m) 0.189, coverage 0.806). The same forecasts at the other three phases (S1 / S2): 01 UTC phase: P(m|m) 0.203 / 0.234, LR_ind p 0.8100 / <0.0001, fails S2: pmm_le_22, pmm_ci_hi_le_25, lr_ind_p_gt_05; 02 UTC phase: P(m|m) 0.201 / 0.221, LR_ind p 0.4606 / 0.0066, fails S2: pmm_le_22, lr_ind_p_gt_05; 03 UTC phase: P(m|m) 0.185 / 0.231, LR_ind p 0.2277 / 0.0010, fails S2: pmm_le_22, lr_ind_p_gt_05. Pooled over all four phases (every hourly origin, lag 4 h) the PID's P(m|m) is 0.202 / 0.224 with LR_ind p 0.4385 / <0.0001 (R53 pooled 0.212 / 0.244; fails S2: pmm_le_22, lr_ind_p_gt_05). R53 itself is least clustered at the 00 UTC phase in S2 (P(m|m) by phase 00..03: 0.232, 0.259, 0.243, 0.245). The pass also rests on the scorecaster's use of the immediately preceding miss, which is legitimately known when the next band is issued: at the 00 UTC phase, one more hour of feedback delay gives P(m|m) 0.229 / 0.229 and LR_ind p 0.0075 / 0.0016 (fails S1: pmm_le_22, lr_ind_p_gt_05; S2: pmm_le_22, lr_ind_p_gt_05); without the scorecaster LR_ind p is 0.0090 / 0.0042 (fails S1: pmm_le_22, lr_ind_p_gt_05; S2: pmm_le_22, lr_ind_p_gt_05). The status stays 'passed' because the phase was fixed before the run and nothing is re-chosen after seeing outcomes; it is not presented as a robust pass. Consequence: a weight-0 band source only, to be scored in the forward vault at all four phases; no owner proposal rests on it (a restriction beyond 2.12 that only narrows the consequence; the cross-family Holm, 'pending D1, D11' when this was written, is now complete and not met: Holm over 18 = 0.4023, out/D11/RESULTS_D11.md).
- **B7.5 others fail:** the 1-hour PID lowers P(miss after miss) (0.214 / 0.238 vs R53 0.252 / 0.286) but LR_ind still rejects (p 0.0013 / <0.0001) and S2 is above 22%; the 1-day PID fails the coverage CI; the daily high-low ACI band does not beat k x sigma_HAR on the interval score.
- **B7.1 fails for every arm** (F-VOL; mag_1d_cal stays). The S1 leaders (equal-weight h, BOA i, HARQ c) do not hold in S2, where har5_cal_bc stays in the MCS and no arm gains 3%; GARCH and EGARCH, scored on RV5 as they are, under-predict it (fit-window mean(RV5)/mean(r^2) median 1.30); PBO at 7 days 0.85. j1 (cannot pass: it bundles the seen V0.06 candidates) gains 0.057 (1 day) and 0.099 (7 days) in S2 but not in S1; j2 does not beat j1. On PREREG 2.3's funding/premium/OI windows (S1 2020-09-01..2023-06-30, S2 2023-07-01..2025-12-08; fix round 2, D-B7-17) j2 also fails: S1 QLIKE gain vs har5_cal_bc j2 -0.021 vs j1 0.001 at 1 day and j2 -0.079 vs j1 0.045 at 7 days; 8 of 14 conditions not met (e.g. S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h1_j2_beats_j1, S1_h7_mcs_in_ref_out).
- **B7.2 fails for every tail model** (the interim budget stays): several models have acceptable coverage in some cells, but no model's tick loss separates from both benchmarks (the MCS keeps the benchmarks in most cells) and the exceedance-rate CIs miss the margins in some cells.
- **B7.3 fails for every arm** (grading unchanged): mag_1d, mag_7d and mag_1d_cal have positive Brier skill against climatology in S1 and S2 (raw BSS 0.129..0.258, DM p < 0.05), but neither isotonic nor Platt recalibration brings MCB inside its 90% consistency band, and DSC falls by more than 5% in S1.
- **B7.4 fails** ((a) allhz FHS stays): no candidate keeps 80% coverage within 78-82% in every volatility tercile; the beta-transformed pool (iii) meets the combiner rule at 1 day but not the 1% non-inferiority margin at 7 days; (f) = (i) likewise.
- **B7.6 fails** (touch rule: reflection rule (labelled)): the allhz levels beat the reflection rule and the static frequency at most horizons, but their MCB is outside the band at the sub-day horizons in S1 and they do not beat the logistic benchmark at the sub-day horizons in S2; the logistic model does not win. Fix round 1 (D-B7-12) repaired the logistic fit and changed no verdict. Fix round 2 (D-B7-13) corrected the sub-day label closure of the logistic and reran B7.6: no verdict changed.
- Every B7 arm except B7.4-iii, B7.5-1h, B7.5-4h and the two B7.6 arms is descriptive-shadow in the power table (L.11), so even a pass would have created only a weight-0 source or shadow log.

## Verdict

Program error rates (D6.4, printed beside every family verdict): FDR 0.000, FWER 0.000 with Holm primary (D6.2); the tighter gate does not apply and no pass is descriptive-only. Family test: Holm (primary, D6.2), StepM reported as the cross-check.

| arm | hypothesis | family | power label (L.11) | verdict | why | consequence |
|---|---|---|---|---|---|---|
| B7.1-b | volatility_regimes-H1 | F-VOL | descriptive-shadow | fail | 8 of 10 not met, e.g. S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, S2_h1_mcs_in_ref_out, S2_h1_gain_ge_3pct | mag_1d_cal stays |
| B7.1-c | volatility_regimes-H1 | F-VOL | descriptive-shadow | fail | 6 of 10 not met, e.g. S1_h7_mcs_in_ref_out, S2_h1_mcs_in_ref_out, S2_h1_gain_ge_3pct, S2_h7_mcs_in_ref_out, S2_h7_gain_ge_3pct, pbo_h7_lt_0.5 | mag_1d_cal stays |
| B7.1-d | volatility_regimes-H1 | F-VOL | descriptive-shadow | fail | 9 of 10 not met, e.g. S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, S2_h1_mcs_in_ref_out, S2_h1_gain_ge_3pct | mag_1d_cal stays |
| B7.1-e | volatility_regimes-H1 | F-VOL | descriptive-shadow | fail | 12 of 14 not met, e.g. S1_h1_gain_ge_3pct, S1_h1_seen_dm_t_ge_3.8, S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, S1_h7_seen_dm_t_ge_3.8, S2_h1_mcs_in_ref_out | mag_1d_cal stays |
| B7.1-g | volatility_regimes-H1 | F-VOL | descriptive-shadow | fail | 9 of 10 not met, e.g. S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, S2_h1_mcs_in_ref_out, S2_h1_gain_ge_3pct | mag_1d_cal stays |
| B7.1-g2 | volatility_regimes-H1 | F-VOL | descriptive-shadow | fail | 9 of 10 not met, e.g. S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, S2_h1_mcs_in_ref_out, S2_h1_gain_ge_3pct | mag_1d_cal stays |
| B7.1-k | volatility_regimes-H1 | F-VOL | descriptive-shadow | fail | 9 of 10 not met, e.g. S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, S2_h1_mcs_in_ref_out, S2_h1_gain_ge_3pct | mag_1d_cal stays |
| B7.1-h | volatility_regimes-H1 | F-VOL | descriptive-shadow | fail | 6 of 10 not met, e.g. S1_h7_mcs_in_ref_out, S2_h1_mcs_in_ref_out, S2_h1_gain_ge_3pct, S2_h7_mcs_in_ref_out, S2_h7_gain_ge_3pct, pbo_h7_lt_0.5 | mag_1d_cal stays |
| B7.1-i | volatility_regimes-H1 | F-VOL | descriptive-shadow | fail | 7 of 10 not met, e.g. S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, S2_h1_mcs_in_ref_out, S2_h1_gain_ge_3pct, S2_h7_mcs_in_ref_out, S2_h7_gain_ge_3pct | mag_1d_cal stays |
| B7.1-j1 | volatility_regimes-H1 | F-VOL | cannot pass (report-only) | cannot pass (baseline of j2) | 5 of 10 not met, e.g. S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, pbo_h7_lt_0.5 | mag_1d_cal stays |
| B7.1-j2 | volatility_regimes-H1 | F-VOL | descriptive-shadow | fail | 9 of 14 not met, e.g. S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h1_j2_beats_j1, S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, S1_h7_j2_beats_j1 | mag_1d_cal stays |
| B7.2-t | volatility_regimes-H3 | F-DIST | descriptive-shadow | fail | 43 of 97 not met, e.g. S1_h1_L0.01_rate_ci_in_margin, S1_h1_L0.01_tick_below_both, S1_h1_L0.01_mcs_in_bench_out, S1_h1_L0.025_tick_below_both, S1_h1_L0.025_mcs_in_bench_out, S1_h1_R0.99_rate_ci_in_margin | the interim budget max(1.5 x Gaussian ES99, 2-year historical ES99) stays |
| B7.2-evt | volatility_regimes-H3 | F-DIST | descriptive-shadow | fail | 44 of 97 not met, e.g. S1_h1_L0.01_rate_ci_in_margin, S1_h1_L0.01_tick_below_both, S1_h1_L0.01_mcs_in_bench_out, S1_h1_L0.025_kupiec, S1_h1_L0.025_lr_cc, S1_h1_L0.025_rate_ci_in_margin | the interim budget max(1.5 x Gaussian ES99, 2-year historical ES99) stays |
| B7.2-evt_hmm | volatility_regimes-H3 | F-DIST | descriptive-shadow | fail | 44 of 97 not met, e.g. S1_h1_L0.01_rate_ci_in_margin, S1_h1_L0.01_tick_below_both, S1_h1_L0.01_mcs_in_bench_out, S1_h1_L0.025_tick_below_both, S1_h1_L0.025_mcs_in_bench_out, S1_h1_R0.99_rate_ci_in_margin | the interim budget max(1.5 x Gaussian ES99, 2-year historical ES99) stays |
| B7.2-cqr | volatility_regimes-H3 | F-DIST | descriptive-shadow | fail | 47 of 97 not met, e.g. S1_h1_L0.01_tick_below_both, S1_h1_L0.01_mcs_in_bench_out, S1_h1_L0.025_mcs_in_bench_out, S1_h1_R0.99_rate_ci_in_margin, S1_h1_R0.99_tick_below_both, S1_h1_R0.99_mcs_in_bench_out | the interim budget max(1.5 x Gaussian ES99, 2-year historical ES99) stays |
| B7.2-qgbm | volatility_regimes-H3 | F-DIST | descriptive-shadow | fail | 74 of 97 not met, e.g. S1_h1_L0.01_kupiec, S1_h1_L0.01_lr_cc, S1_h1_L0.01_rate_ci_in_margin, S1_h1_L0.01_tick_below_both, S1_h1_L0.01_mcs_in_bench_out, S1_h1_L0.025_kupiec | the interim budget max(1.5 x Gaussian ES99, 2-year historical ES99) stays |
| B7.3-mag_1d-isotonic | forecast_science-H1 | F-DIST | descriptive-shadow | fail | 3 of 8 not met, e.g. S1_recal_mcb_in_band, S1_dsc_not_lower_5pct, S2_recal_mcb_in_band | recorded; grading unchanged |
| B7.3-mag_1d-platt | forecast_science-H1 | F-DIST | descriptive-shadow | fail | 3 of 8 not met, e.g. S1_recal_mcb_in_band, S1_dsc_not_lower_5pct, S2_recal_mcb_in_band | recorded; grading unchanged |
| B7.3-mag_7d-isotonic | forecast_science-H1 | F-DIST | descriptive-shadow | fail | 4 of 8 not met, e.g. S1_recal_mcb_in_band, S1_dsc_not_lower_5pct, S2_recal_mcb_in_band, S2_dsc_not_lower_5pct | recorded; grading unchanged |
| B7.3-mag_7d-platt | forecast_science-H1 | F-DIST | descriptive-shadow | fail | 3 of 8 not met, e.g. S1_recal_mcb_in_band, S1_dsc_not_lower_5pct, S2_recal_mcb_in_band | recorded; grading unchanged |
| B7.3-mag_1d_cal-isotonic | forecast_science-H1 | F-DIST | descriptive-shadow | fail | 3 of 8 not met, e.g. S1_recal_mcb_in_band, S1_dsc_not_lower_5pct, S2_recal_mcb_in_band | recorded; grading unchanged |
| B7.3-mag_1d_cal-platt | forecast_science-H1 | F-DIST | descriptive-shadow | fail | 3 of 8 not met, e.g. S1_recal_mcb_in_band, S1_dsc_not_lower_5pct, S2_recal_mcb_in_band | recorded; grading unchanged |
| B7.4-b | forecast_science-H2 | F-DIST | descriptive-shadow | fail | 7 of 14 not met, e.g. S1_h1_dm_vs_a_p_lt_.05, S1_h1_cov80_terciles_78_82, S1_h7_mcs_in_a_out, S1_h7_dm_vs_a_p_lt_.05, S1_h7_cov80_terciles_78_82, S2_h1_cov80_terciles_78_82 | (a) allhz FHS band stays |
| B7.4-c | forecast_science-H2 | F-DIST | descriptive-shadow | fail | 6 of 14 not met, e.g. S1_h7_mcs_in_a_out, S1_h7_dm_vs_a_p_lt_.05, S1_h7_cov80_terciles_78_82, S2_h1_cov80_terciles_78_82, S2_h7_dm_vs_a_p_lt_.05, S2_h7_cov80_terciles_78_82 | (a) allhz FHS band stays |
| B7.4-d | forecast_science-H2 | F-DIST | descriptive-shadow | fail | 4 of 14 not met, e.g. S1_h1_cov80_terciles_78_82, S1_h7_cov80_terciles_78_82, S2_h1_cov80_terciles_78_82, S2_h7_cov80_terciles_78_82 | (a) allhz FHS band stays |
| B7.4-e | forecast_science-H2 | F-DIST | descriptive-shadow | fail | 4 of 14 not met, e.g. S1_h7_cov80_terciles_78_82, S2_h1_cov80_terciles_78_82, S2_h7_dm_vs_a_p_lt_.05, S2_h7_cov80_terciles_78_82 | (a) allhz FHS band stays |
| B7.4-f | forecast_science-H2 | F-DIST | descriptive-shadow | fail | 4 of 14 not met, e.g. S1_h1_cov80_terciles_78_82, S1_h7_cov80_terciles_78_82, S2_h1_cov80_terciles_78_82, S2_h7_cov80_terciles_78_82; combiner (i) rule: not met (2 of 6 not met, e.g. S2_h7_noninferior_1pct, S2_h7_better_than_median_member) | (a) allhz FHS band stays |
| B7.4-g | forecast_science-H2 | F-DIST | descriptive-shadow | fail | 6 of 14 not met, e.g. S1_h1_mcs_in_a_out, S1_h1_dm_vs_a_p_lt_.05, S1_h1_cov80_terciles_78_82, S1_h7_cov80_terciles_78_82, S2_h1_cov80_terciles_78_82, S2_h7_cov80_terciles_78_82 | (a) allhz FHS band stays |
| B7.4-h | forecast_science-H2 | F-DIST | descriptive-shadow | fail | 10 of 14 not met, e.g. S1_h1_dm_vs_a_p_lt_.05, S1_h1_cov80_terciles_78_82, S1_h7_mcs_in_a_out, S1_h7_dm_vs_a_p_lt_.05, S1_h7_cov80_terciles_78_82, S2_h1_mcs_in_a_out | (a) allhz FHS band stays |
| B7.4-ii | forecast_science-H2 | F-DIST | report-only (no pass rule) | report-only (no pass rule) | report-only (no pass rule of its own) | (a) allhz FHS band stays |
| B7.4-iii | forecast_science-H2 | F-DIST | powered | fail | 1 of 6 not met, e.g. S2_h7_noninferior_1pct | (a) allhz FHS band stays |
| B7.4-iv | forecast_science-H2 | F-DIST | report-only (no pass rule) | report-only (no pass rule) | report-only (no pass rule of its own) | (a) allhz FHS band stays |
| B7.4-v | forecast_science-H2 | F-DIST | report-only (no pass rule) | report-only (no pass rule) | report-only (no pass rule of its own) | (a) allhz FHS band stays |
| B7.5-1h | forecast_science-H4 | F-DIST | powered | fail | 3 of 12 not met, e.g. S1_lr_ind_p_gt_.05, S2_pmm_le_22, S2_lr_ind_p_gt_.05 | recorded |
| B7.5-4h | forecast_science-H4 | F-DIST | powered | PASS at the pre-set 00 UTC phase only (not robust) | all conditions met at the pre-set phase; rule met only at the pre-set 00 UTC phase; fails at the 01, 02, 03 UTC phases and pooled over the four phases (not robust) | weight-0 band source only, scored in the forward vault at all four 4-hour phases; no owner proposal rests on this result (not robust across phases: a restriction beyond 2.12 that only narrows the consequence) |
| B7.5-1d | forecast_science-H4 | F-DIST | descriptive-shadow | fail | 3 of 12 not met, e.g. S1_cov_ci_in_78_82, S2_pmm_ci_hi_le_25, S2_cov_ci_in_78_82 | recorded |
| B7.5-daily-hl | forecast_science-H4 | F-DIST | descriptive-shadow | fail | 4 of 12 not met, e.g. S1_is_better_than_kHAR, S1_is_better_than_kEWMA, S2_is_better_than_kHAR, year2018_cov_err_le_2pts | recorded |
| B7.6-allhz | forecast_science-H6 | F-DIST | powered | fail | 23 of 72 not met, e.g. S1_h60_mcb_in_band, S2_h60_bss_vs_logit_pos_dm, S1_h120_mcb_in_band, S2_h120_bss_vs_logit_pos_dm, S2_h120_mcb_in_band, S1_h240_mcb_in_band | see the touch rule |
| B7.6-logistic | forecast_science-H6 | F-DIST | powered | fail | 35 of 36 not met, e.g. S1_h60_brier_below_allhz_dm, S1_h60_mcb_in_band, S2_h60_brier_below_allhz_dm, S2_h60_mcb_in_band, S1_h120_brier_below_allhz_dm, S1_h120_mcb_in_band | see the touch rule |

**Touch rule for fill accounting (B7.6):** reflection rule (labelled).

**Cross-family Holm on proposals (2.8 (i)).** Of B7, only B7.5-1h and B7.5-4h stay on the proposal list after L.11; D1.1 (11 cells) and D11.4 (5 arms) have not run, so the list of 18 is incomplete: "met" needs Bonferroni over 18 (an upper bound of the final Holm p). Update (D11 fix round 1, 2026-12-22): D1.1 and D11.4 have since run; the complete Holm over the 18 arms (out/D11/D11.json, cross_family) gives B7.5-1h 1.0000 and B7.5-4h 0.4023, so neither is met; the cross-family column below is updated.

| arm | family-adjusted p (max over S1, S2) | Bonferroni x 18 | Holm within the 2 | cross-family | arm passed |
|---|---|---|---|---|---|
| B7.5-1h | 0.1502 | 1.0000 | 0.1502 | not met | no |
| B7.5-4h | 0.0224 | 0.4023 | 0.0447 | not met (complete Holm over 18: 0.4023; out/D11/RESULTS_D11.md) | yes |

B7.5-4h stays on the list with its registered (00 UTC phase) p, but whatever D1 and D11 give, no owner proposal will rest on it: its rule holds at 1 of 4 equally valid evaluation phases of the same forecasts and fails pooled (fix round 2, D-B7-14). A live band change would need the forward vault scored at every phase.

## Fix round 1 (D-B7-12): B7.6 rerun after a bug in the logistic touch fit

Found after the registered run, by checking the fitted models: the walk-forward logistic touch model (B7.6's logistic arm, and the third benchmark of the allhz arm) diverged at the 1, 2 and 3 day horizons (coefficients of order 1e11), because its Newton iteration had no safeguard and the design is nearly collinear (the CEX.IO spread is almost constant within each availability group, so spread, the intercept and the availability flag are close to dependent). Its predictions after the spread became available (2024-09-30) were saturated at 0 or 1. The fitter was replaced by maximum likelihood with a safeguarded Newton (minimum-norm step, likelihood line search, fallback to a cold start); it reproduces lib_stats.logistic_fit to 5 decimals on a well-posed design. Per 2.14 every B7.6 arm was rerun (2026-12-17 00:05:43 UTC) and counted (2 variant trials, keys 888b43a0b34d4cdb, 1b16f803e6c9711f; the first rows got an archived line); a second vault_open ('B7 fix round 1') is counted because B7.6's S3 numbers were read again. B7.1-B7.5 were not rerun (their code paths did not change); the family tests were recomputed.

| h (min) | window | logistic BSS vs allhz, first run | after the fix | allhz BSS vs logistic, first run | after the fix |
|---|---|---|---|---|---|
| 1440 | S1 | -0.0187 | -0.0187 | 0.0184 | 0.0184 |
| 1440 | S2 | -0.1886 | -0.0594 | 0.1587 | 0.0561 |
| 1440 | S3 | -0.6173 | -0.0036 | 0.3817 | 0.0036 |
| 2880 | S1 | -0.0239 | -0.0239 | 0.0233 | 0.0233 |
| 2880 | S2 | -0.1834 | -0.0693 | 0.1550 | 0.0648 |
| 2880 | S3 | -0.5710 | -0.0050 | 0.3634 | 0.0049 |
| 4320 | S1 | -0.0216 | -0.0216 | 0.0211 | 0.0211 |
| 4320 | S2 | -0.2274 | -0.0652 | 0.1852 | 0.0612 |
| 4320 | S3 | -0.6792 | -0.0079 | 0.4045 | 0.0078 |

(The daily horizons above are unchanged by fix round 2, which changed only the sub-day closure; "after the fix" is the result in force.)

B7.6 verdicts, first run -> after the fix: B7.6-allhz: failed -> failed; B7.6-logistic: failed -> failed. Touch rule: reflection rule (labelled) -> reflection rule (labelled). Status changes of other arms after the family recompute: none. B7.5-4h family-adjusted p (max over S1, S2): first run 0.0224, after the fix 0.0224.

Logistic fits in force after fix round 2 (per horizon: refits, converged down / up, largest |coefficient| down / up):

| h (min) | refits | converged dn / up | max |beta| dn / up |
|---|---|---|---|
| 60 | 41 | 41 / 41 | 4.347 / 4.311 |
| 120 | 41 | 41 / 41 | 4.357 / 4.544 |
| 240 | 41 | 41 / 41 | 4.255 / 4.458 |
| 360 | 41 | 41 / 41 | 4.179 / 4.330 |
| 720 | 41 | 41 / 41 | 3.787 / 3.896 |
| 1440 | 41 | 41 / 41 | 3.552 / 3.185 |
| 2880 | 41 | 41 / 41 | 3.367 / 3.234 |
| 4320 | 41 | 41 / 41 | 3.339 / 3.239 |
| 10080 | 41 | 41 / 41 | 3.220 / 3.311 |


## Fix round 2 (adversarial verification)

An adversarial verifier re-implemented parts of B7 and reported one serious and six minor issues. All were handled in fix round 2 (2026-12-17 00:51:20 UTC), after checking that PREREG.md's SHA-256 was unchanged: B7.6 was rerun with a corrected label closure (both arms, counted); the unchanged B7.5 bands and B7.1 j1 / j2 forecasts were re-evaluated (counted); seven interpretations were logged (D-B7-14..20). Seven counted variant trials (keys d31aa16430fcac2f, 264e1fc26794057f, 337dfffb954a2e6a, 8445c70dd1dcf68d, bd2ce52743951eed, 99ee6de7121c4d95, a326f2c765e93926) and one vault_open ('B7 fix round 2') were added, the superseded rows archived, and the family tests recomputed. No evaluation choice was re-made after seeing outcomes: every verdict basis is the registered one, and the new numbers are printed beside it.

Status changes against fix round 1: none. Touch rule: reflection rule (labelled) -> reflection rule (labelled). B7.5-4h family-adjusted p (max over S1, S2): 0.0224 -> 0.0224.

## Verification log

| # | severity | issue | outcome | where |
|---|---|---|---|---|
| 1 | serious | B7.5-4h passes only at the 00 UTC evaluation phase, a choice not in PREREG and not logged; fails at the other phases and pooled; rests on the scorecaster with zero-slack feedback. | Accepted. Logged as D-B7-14 (fixed in the code before the run). All four phases and the pooled lag-4 statistic are printed beside the pass (B7.5 section). Rule met by phase: 00 yes, 01 no, 02 no, 03 no; pooled no. Relabelled: 'rule met only at the pre-set 00 UTC phase; fails at the 01, 02, 03 UTC phases and pooled over the four phases (not robust)'; the summary and verdict table state it, and that the scorecaster's use of the immediately preceding miss drives it (00 UTC phase, S1 / S2 LR_ind p: one more hour of delay 0.0075 / 0.0016; no scorecaster 0.0090 / 0.0042). Registered status kept (nothing re-chosen); consequence narrowed: weight-0 source scored at every phase in the vault, no owner proposal rests on it. | Summary, Verdict, B7.5, D-B7-14 |
| 2 | minor | B7.5 S1 drops origins where the tercile band is NaN (common-origin mask) without saying so. | Accepted. Rule stated (D-B7-15); each band also scored on its own origins. 4 h PID S1 on own origins: P(m|m) 0.2187 (CP upper 0.235), LR_ind p 0.1093, coverage 0.7950 [0.7896, 0.8004], IS vs R53 -0.0057 (registered: 0.2190, 0.0926). No verdict changes. | B7.5, D-B7-15 |
| 3 | minor | B7.6 sub-day logistic closure on day-floored origins let a refit train on outcomes closing up to h hours after it. | Accepted (bug). Closure now origin time + h <= refit time; 19680 training rows (summed over sides, horizons and refits) are no longer used; their outcomes closed up to 11.0 h after the refit. Both B7.6 arms rerun and counted (D-B7-13). Verdicts: B7.6-allhz failed, B7.6-logistic failed; touch rule reflection rule (labelled) (unchanged). | Fix round 2, B7.6, D-B7-13 |
| 4 | minor | j1 / j2 windows differ from the 2.3 funding/premium/OI windows; not logged; inconsistent with B7.2's CQR funding sub-arm. | Accepted. Logged as D-B7-17; j1 / j2 re-evaluated on the 2.3 windows (counted). j2: fail (8 of 14 not met, e.g. S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h1_j2_beats_j1); verdict unchanged. | B7.1, D-B7-17 |
| 5 | minor | CORP MCB consistency bands assume independent outcomes; anti-conservative with nested, overlapping events. | Accepted. Assumption stated (D-B7-18, B7.3 and B7.6 sections); a dependence-preserving (block-resampled) band printed beside the pre-set band for B7.6, which still decides (60 min: block band 0.000009 vs MCB 0.000357; 120 min: block band 0.000010 vs MCB 0.000329; 240 min: block band 0.000012 vs MCB 0.000362). No verdict rests on the MCB band alone: every B7.3 and B7.6 arm also fails a condition that does not involve it, so none changes. | B7.3, B7.6, D-B7-18 |
| 6 | minor | B7.5-1h / 4h / 1d trial records have sr None (2.9 needs a t or Sharpe). | Accepted. sr = the S2 DM-HLN t of the per-origin interval-score differential R53 - PID at the registered origins (1h 13.09; 4h 2.81; 1d 6.04); recorded on counted fix-round-2 records, the old rows archived (D-B7-16). | Trial records, D-B7-16 |
| 7 | minor | Two interpretations not logged: the PID scorecaster's sigma is 100 x the hourly EWMA sigma; B7.4 fits from 2014 while its data line says 2016. | Accepted. Logged as D-B7-19 and D-B7-20. Not rerun: the scorecaster input is the band's own scale (a model-input choice fixed before the run), and B7.4 is scored from 2018 with every candidate's worst S2 1-day volatility tercile outside [0.78, 0.82] (b 0.856, c 0.756, d 0.747, e 0.881, f 0.841, g 0.701, h 0.760). | D-B7-19, D-B7-20 |


## B7.1 volatility_regimes-H1: forecaster horse race (F-VOL)

Target RV5 (variance), reference har5_cal_bc. Relative QLIKE gain = 1 - QLIKE(arm) / QLIKE(har5_cal_bc) on the common scored origins; DM-HLN one-sided (arm better); MCS 90% (T_max, 5,000 stationary-bootstrap draws). Pass: in the MCS while har5_cal_bc is not, gain >= 3%, family p < 0.05, at 1 and 7 days, in S1 and S2 (seen arm (e): DM t >= 3.8 as well; j2: beats j1), PBO < 0.5, S3 same sign, Binance same sign.

**h = 1 days, S1** (2018-01-01..2021-12-31, 1460 origins; har5_cal_bc QLIKE 0.3351, MSE log 0.5557, mean smearing factor 1.378, mean residual SD s 0.338; MCS keeps: c, e, h, i)
| arm | QLIKE | gain vs ref | DM stat | DM p | MCS p | MSE-log gain |
|---|---|---|---|---|---|---|
| b | 0.3559 | -0.0621 | -1.75 | 0.9598 | 0.086 | 0.1500 |
| c | 0.3250 | 0.0302 | 2.71 | 0.0034 | 0.568 | 0.0597 |
| d | 0.3341 | 0.0030 | 0.91 | 0.1807 | 0.086 | 0.0083 |
| e | 0.3268 | 0.0248 | 1.83 | 0.0337 | 0.429 | 0.0250 |
| g | 0.3676 | -0.0970 | -2.22 | 0.9869 | 0.073 | -0.1160 |
| g2 | 0.3745 | -0.1177 | -2.52 | 0.9940 | 0.038 | -0.1676 |
| k | 0.3744 | -0.1173 | -1.80 | 0.9639 | 0.082 | -0.6108 |
| h | 0.3200 | 0.0450 | 2.09 | 0.0183 | 1.000 | -0.0227 |
| i | 0.3218 | 0.0397 | 2.38 | 0.0086 | 0.568 | -0.0017 |
| har5_cal (reported) | 0.3932 | -0.1736 |  |  |  |  |
| mag_1d_cal_rv1 (reported) | 0.3231 | 0.0357 |  |  |  |  |

**h = 1 days, S2** (2022-01-01..2025-12-08, 1437 origins; har5_cal_bc QLIKE 0.2675, MSE log 0.6233, mean smearing factor 1.364, mean residual SD s 0.337; MCS keeps: ref, b, c, d, e, i)
| arm | QLIKE | gain vs ref | DM stat | DM p | MCS p | MSE-log gain |
|---|---|---|---|---|---|---|
| b | 0.2731 | -0.0209 | -0.81 | 0.7895 | 0.745 | 0.1664 |
| c | 0.2684 | -0.0030 | -0.23 | 0.5903 | 0.931 | -0.0058 |
| d | 0.2685 | -0.0036 | -1.27 | 0.8986 | 0.895 | -0.0032 |
| e | 0.2684 | -0.0033 | -0.53 | 0.7013 | 0.931 | -0.0264 |
| g | 0.3848 | -0.4383 | -8.02 | 1.0000 | 0.000 | -0.8419 |
| g2 | 0.3958 | -0.4793 | -8.77 | 1.0000 | 0.000 | -0.9352 |
| k | 0.3479 | -0.3005 | -7.86 | 1.0000 | 0.000 | -0.6124 |
| h | 0.2834 | -0.0591 | -3.21 | 0.9993 | 0.053 | -0.1772 |
| i | 0.2797 | -0.0456 | -3.00 | 0.9986 | 0.107 | -0.1440 |
| har5_cal (reported) | 0.2811 | -0.0507 |  |  |  |  |
| mag_1d_cal_rv1 (reported) | 0.2791 | -0.0433 |  |  |  |  |

**h = 1 days, S3** (2025-12-09..2026-12-08, 364 origins; har5_cal_bc QLIKE 0.2375, MSE log 0.6227, mean smearing factor 1.345, mean residual SD s 0.339; MCS keeps: b, c, e)
| arm | QLIKE | gain vs ref | DM stat | DM p | MCS p | MSE-log gain |
|---|---|---|---|---|---|---|
| b | 0.2299 | 0.0322 | 1.45 | 0.0740 | 1.000 | 0.1112 |
| c | 0.2364 | 0.0046 | 0.36 | 0.3588 | 0.519 | -0.0024 |
| d | 0.2376 | -0.0003 | -0.11 | 0.5445 | 0.088 | -0.0016 |
| e | 0.2350 | 0.0105 | 1.13 | 0.1300 | 0.519 | 0.0065 |
| g | 0.3669 | -0.5449 | -5.89 | 1.0000 | 0.000 | -0.7291 |
| g2 | 0.3747 | -0.5779 | -7.60 | 1.0000 | 0.000 | -0.8280 |
| k | 0.3049 | -0.2836 | -4.80 | 1.0000 | 0.000 | -0.4588 |
| h | 0.2523 | -0.0625 | -2.49 | 0.9934 | 0.036 | -0.1320 |
| i | 0.2492 | -0.0494 | -2.18 | 0.9849 | 0.071 | -0.1114 |
| har5_cal (reported) | 0.2499 | -0.0522 |  |  |  |  |
| mag_1d_cal_rv1 (reported) | 0.2474 | -0.0416 |  |  |  |  |

j arms, h = 1, S1 (2020-09-01..2021-12-31, 486 origins; MCS keeps ref, j1, j2): j1: gain -0.0222, DM stat -0.74, p 0.7693; j2: gain -0.0388, DM stat -0.85, p 0.8016; j2 vs j1: QLIKE gain -0.0162, DM p 0.6705.

j arms, h = 1, S2 (2022-01-01..2025-12-08, 1437 origins; MCS keeps j1, j2): j1: gain 0.0571, DM stat 7.82, p <0.0001; j2: gain 0.0884, DM stat 3.06, p 0.0011; j2 vs j1: QLIKE gain 0.0331, DM p 0.1383.

j arms, h = 1, S3 (2025-12-09..2026-05-24, 166 origins; MCS keeps j1, j2): j1: gain 0.1205, DM stat 4.73, p <0.0001; j2: gain 0.2245, DM stat 2.25, p 0.0129; j2 vs j1: QLIKE gain 0.1183, DM p 0.0977.

PBO (CSCV, 16 blocks, 2897 origins, 9 full-span arms), h = 1: 0.094.

GARCH(1,1) fits (37 refits): persistence median 0.976; fit-window mean(RV5)/mean(r^2) median 1.296 (range 1.237..1.583).
 EGARCH(1,1): 37 of 37 refits reached an invertible end (0 kept the previous fit's parameters); gamma median -0.042.
 BOA mean weights: b 0.178, c 0.172, d 0.169, e 0.172, g 0.157, k 0.153.

**h = 7 days, S1** (2018-01-01..2021-12-31, 1454 origins; har5_cal_bc QLIKE 0.3128, MSE log 0.5578, mean smearing factor 1.349, mean residual SD s 0.345; MCS keeps: ref, b, c, d, e, g, g2, k, h, i)
| arm | QLIKE | gain vs ref | DM stat | DM p | MCS p | MSE-log gain |
|---|---|---|---|---|---|---|
| b | 0.3274 | -0.0468 | -0.73 | 0.7666 | 0.699 | 0.1387 |
| c | 0.3029 | 0.0314 | 2.91 | 0.0018 | 0.938 | 0.0527 |
| d | 0.3107 | 0.0066 | 2.15 | 0.0160 | 0.699 | 0.0090 |
| e | 0.3038 | 0.0286 | 0.93 | 0.1766 | 0.938 | 0.0337 |
| g | 0.3341 | -0.0682 | -1.23 | 0.8910 | 0.455 | 0.0064 |
| g2 | 0.3274 | -0.0468 | -0.78 | 0.7813 | 0.699 | -0.0671 |
| k | 0.3412 | -0.0910 | -1.03 | 0.8479 | 0.551 | -0.4325 |
| h | 0.2998 | 0.0416 | 1.70 | 0.0450 | 1.000 | 0.0147 |
| i | 0.3041 | 0.0278 | 1.86 | 0.0313 | 0.938 | 0.0305 |
| har5_cal (reported) | 0.3549 | -0.1347 |  |  |  |  |

**h = 7 days, S2** (2022-01-01..2025-12-08, 1431 origins; har5_cal_bc QLIKE 0.2098, MSE log 0.4894, mean smearing factor 1.326, mean residual SD s 0.330; MCS keeps: ref, b, c, d, e, h, i)
| arm | QLIKE | gain vs ref | DM stat | DM p | MCS p | MSE-log gain |
|---|---|---|---|---|---|---|
| b | 0.1922 | 0.0839 | 1.28 | 0.0999 | 1.000 | 0.2460 |
| c | 0.2134 | -0.0174 | -1.20 | 0.8842 | 0.174 | -0.0139 |
| d | 0.2100 | -0.0013 | -0.50 | 0.6910 | 0.174 | 0.0004 |
| e | 0.2166 | -0.0324 | -1.83 | 0.9666 | 0.174 | -0.0595 |
| g | 0.2629 | -0.2533 | -3.39 | 0.9996 | 0.007 | -0.4297 |
| g2 | 0.2915 | -0.3897 | -4.73 | 1.0000 | 4.00e-04 | -0.6482 |
| k | 0.2922 | -0.3931 | -6.53 | 1.0000 | 0.000 | -0.6278 |
| h | 0.2197 | -0.0474 | -1.76 | 0.9606 | 0.143 | -0.1071 |
| i | 0.2155 | -0.0271 | -1.53 | 0.9374 | 0.174 | -0.0640 |
| har5_cal (reported) | 0.1816 | 0.1343 |  |  |  |  |

**h = 7 days, S3** (2025-12-09..2026-12-08, 358 origins; har5_cal_bc QLIKE 0.2031, MSE log 0.4260, mean smearing factor 1.298, mean residual SD s 0.315; MCS keeps: ref, b, c, d, e, h, i)
| arm | QLIKE | gain vs ref | DM stat | DM p | MCS p | MSE-log gain |
|---|---|---|---|---|---|---|
| b | 0.1850 | 0.0894 | 1.54 | 0.0620 | 1.000 | 0.1937 |
| c | 0.2036 | -0.0022 | -0.15 | 0.5598 | 0.392 | -0.0050 |
| d | 0.2030 | 0.0006 | 0.14 | 0.4462 | 0.392 | 0.0027 |
| e | 0.2068 | -0.0182 | -0.70 | 0.7567 | 0.359 | -0.0115 |
| g | 0.2697 | -0.3275 | -1.67 | 0.9521 | 0.065 | -0.4004 |
| g2 | 0.2940 | -0.4474 | -2.92 | 0.9981 | 0.002 | -0.6660 |
| k | 0.2671 | -0.3148 | -2.72 | 0.9966 | 0.031 | -0.5807 |
| h | 0.2110 | -0.0389 | -0.80 | 0.7881 | 0.359 | -0.0900 |
| i | 0.2084 | -0.0260 | -0.62 | 0.7328 | 0.392 | -0.0615 |
| har5_cal (reported) | 0.1888 | 0.0708 |  |  |  |  |

j arms, h = 7, S1 (2020-09-01..2021-12-31, 480 origins; MCS keeps ref, j1, j2): j1: gain 0.0175, DM stat 0.20, p 0.4212; j2: gain -0.0935, DM stat -1.02, p 0.8449; j2 vs j1: QLIKE gain -0.1130, DM p 0.8394.

j arms, h = 7, S2 (2022-01-01..2025-12-08, 1431 origins; MCS keeps j1, j2): j1: gain 0.0987, DM stat 4.75, p <0.0001; j2: gain 0.0619, DM stat 0.87, p 0.1926; j2 vs j1: QLIKE gain -0.0408, DM p 0.7317.

j arms, h = 7, S3 (2025-12-09..2026-05-24, 160 origins; MCS keeps j1, j2): j1: gain 0.1963, DM stat 2.32, p 0.0108; j2: gain 0.2332, DM stat 1.63, p 0.0526; j2 vs j1: QLIKE gain 0.0459, DM p 0.2917.

PBO (CSCV, 16 blocks, 2885 origins, 9 full-span arms), h = 7: 0.854.

GARCH(1,1) fits (37 refits): persistence median 0.976; fit-window mean(RV5)/mean(r^2) median 1.296 (range 1.237..1.583).
 EGARCH(1,1): 37 of 37 refits reached an invertible end (0 kept the previous fit's parameters); gamma median -0.042.
 BOA mean weights: b 0.203, c 0.169, d 0.165, e 0.170, g 0.155, k 0.138.

mag_1d hit rate vs its base rate (secondary metric, magnitude.grade on rv1): S1: hit 0.7089, base 0.5603, t 12.50; S2: hit 0.6479, base 0.5233, t 9.88; S3: hit 0.6703, base 0.5302, t 5.68.

F-VOL family condition per arm (p = the larger of the h = 1 and h = 7 DM p-values):

| arm | p S1 | p S2 | Holm(10) S1 | Holm(10) S2 | Bonf(33) S1 | Bonf(33) S2 | family | S3 gain h1, h7 | Binance check |
|---|---|---|---|---|---|---|---|---|---|
| b | 0.9598 | 0.7895 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | not met | 0.0322, 0.0894 |  |
| c | 0.0034 | 0.8842 | 0.0345 | 1.0000 | 0.1138 | 1.0000 | not met | 0.0046, -0.0022 |  |
| d | 0.1807 | 0.8986 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | not met | -0.0003, 0.0006 |  |
| e | 0.1766 | 0.9666 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | not met | 0.0105, -0.0182 |  |
| g | 0.9869 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | not met | -0.5449, -0.3275 |  |
| g2 | 0.9940 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | not met | -0.5779, -0.4474 |  |
| k | 0.9639 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | not met | -0.2836, -0.3148 |  |
| h | 0.0450 | 0.9993 | 0.3597 | 1.0000 | 1.0000 | 1.0000 | not met | -0.0625, -0.0389 |  |
| i | 0.0313 | 0.9986 | 0.2817 | 1.0000 | 1.0000 | 1.0000 | not met | -0.0494, -0.0260 |  |
| j2 | 0.8449 | 0.1926 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | not met | 0.2245, 0.2332 |  |

**j1 / j2 on PREREG 2.3's funding/premium/OI windows** (fix round 2, D-B7-17: S1 2020-09-01..2023-06-30, S2 2023-07-01..2025-12-08; the same walk-forward forecasts as above, re-scored; MCS over {har5_cal_bc, j1, j2}):
| h | window | origins | MCS keeps | j1 gain / DM p | j2 gain / DM p | j2 vs j1 gain / DM p |
|---|---|---|---|---|---|---|
| 1 | S1 | 1032 | ref, j1, j2 | 0.0012 / 0.4703 | -0.0211 / 0.7400 | -0.0223 / 0.7805 |
| 1 | S2 | 891 | j2 | 0.0768 / <0.0001 | 0.1413 / <0.0001 | 0.0698 / 0.0438 |
| 7 | S1 | 1026 | ref, j1, j2 | 0.0455 / 0.1302 | -0.0792 / 0.8385 | -0.1306 / 0.9532 |
| 7 | S2 | 885 | j1, j2 | 0.1295 / <0.0001 | 0.1659 / 0.0252 | 0.0418 / 0.3020 |

j1 on the 2.3 windows: cannot pass (j2 baseline only, PREREG B7.1); 5 of 10 not met, e.g. S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h7_mcs_in_ref_out, S2_h1_mcs_in_ref_out, pbo_h7_lt_0.5; p (max over h) S1 0.4703, S2 <0.0001; Bonferroni x 33 S1 1.0000, S2 <0.0001.
j2 on the 2.3 windows: fail; 8 of 14 not met, e.g. S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h1_j2_beats_j1, S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, S1_h7_j2_beats_j1, S2_h7_j2_beats_j1, pbo_h7_lt_0.5; p (max over h) S1 0.8385, S2 0.0252; Bonferroni x 33 S1 1.0000, S2 0.8313.

The j2 verdict (fail) is the same on the windows the registered run used and on the 2.3 windows.

## B7.2 volatility_regimes-H3: a calibrated tail model (F-DIST)

Per tail, level and horizon: exceedance rate and its 90% CI (fixed-b HAC), Kupiec, Christoffersen LR_ind and LR_cc p (h > 1 on non-overlapping origins), tick loss gain vs the Gaussian and historical benchmarks (DM-HLN p), MCS membership. Margins: 99% level [0.5%, 2.0%], 97.5% level [1.25%, 3.75%].

**h = 1, S1** (2018-01-01..2021-12-31, 1460 origins)
| cell | model | rate | rate 90% CI | hits/n (tests) | Kupiec p | LR_ind p | LR_cc p | tick loss | gain/p vs Gauss | gain/p vs hist | ES Z2 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L0.01 | t (MCS) | 0.0082 | [0.0042, 0.0122] | 12/1460 | 0.4804 | 0.6555 | 0.7058 | 0.001817 | -0.065 / 0.9219 | -0.105 / 0.9547 | 0.276 |
| L0.01 | evt (MCS) | 0.0082 | [0.0042, 0.0122] | 12/1460 | 0.4804 | 0.6555 | 0.7058 | 0.001825 | -0.070 / 0.9281 | -0.110 / 0.9658 | 0.114 |
| L0.01 | evt_hmm (MCS) | 0.0068 | [0.0029, 0.0108] | 10/1460 | 0.1995 | 0.7103 | 0.4099 | 0.001851 | -0.085 / 0.9626 | -0.126 / 0.9785 | 0.197 |
| L0.01 | cqr (MCS) | 0.0103 | [0.0056, 0.0149] | 15/1460 | 0.9166 | 0.5767 | 0.8510 | 0.001694 | 0.006 / 0.4593 | -0.031 / 0.7629 | n/a |
| L0.01 | qgbm (MCS) | 0.0445 | [0.0333, 0.0557] | 65/1460 | <0.0001 | 0.9492 | <0.0001 | 0.002002 | -0.174 / 0.9937 | -0.218 / 0.9798 | n/a |
| L0.01 | gauss (MCS) | 0.0123 | [0.0080, 0.0167] | 18/1460 | 0.3882 | 0.5025 | 0.5504 | 0.001705 |  |  | -0.958 |
| L0.01 | hist (MCS) | 0.0116 | [0.0060, 0.0173] | 17/1460 | 0.5384 | 0.5267 | 0.6773 | 0.001644 |  |  | -0.228 |
| L0.025 | t (MCS) | 0.0199 | [0.0137, 0.0260] | 29/1460 | 0.1925 | 0.2781 | 0.2375 | 0.003113 | -0.020 / 0.9942 | 0.029 / 0.2781 | 0.271 |
| L0.025 | evt | 0.0144 | [0.0102, 0.0186] | 21/1460 | 0.0048 | 0.4335 | 0.0138 | 0.003191 | -0.046 / 0.9993 | 0.005 / 0.4602 | 0.348 |
| L0.025 | evt_hmm | 0.0199 | [0.0138, 0.0260] | 29/1460 | 0.1925 | 0.2781 | 0.2375 | 0.003229 | -0.059 / 1.0000 | -0.007 / 0.5579 | 0.177 |
| L0.025 | cqr (MCS) | 0.0281 | [0.0221, 0.0340] | 41/1460 | 0.4593 | 0.1236 | 0.2324 | 0.003002 | 0.016 / 0.1986 | 0.064 / 0.0974 | n/a |
| L0.025 | qgbm | 0.0849 | [0.0646, 0.1053] | 124/1460 | <0.0001 | 0.0834 | <0.0001 | 0.003697 | -0.212 / 1.0000 | -0.153 / 0.9914 | n/a |
| L0.025 | gauss (MCS) | 0.0247 | [0.0185, 0.0308] | 36/1460 | 0.9331 | 0.1771 | 0.4008 | 0.003050 |  |  | -0.348 |
| L0.025 | hist (MCS) | 0.0240 | [0.0136, 0.0343] | 35/1460 | 0.8002 | 0.8616 | 0.9539 | 0.003207 |  |  | -0.006 |
| R0.99 | t | 0.0055 | [0.0024, 0.0085] | 8/1460 | 0.0576 | 0.7665 | 0.1578 | 0.001633 | -0.123 / 0.9933 | -0.217 / 0.9999 | 0.522 |
| R0.99 | evt | 0.0075 | [0.0033, 0.0118] | 11/1460 | 0.3222 | 0.6827 | 0.5635 | 0.001549 | -0.065 / 0.9626 | -0.155 / 0.9943 | 0.153 |
| R0.99 | evt_hmm | 0.0082 | [0.0037, 0.0127] | 12/1460 | 0.4804 | 0.6555 | 0.7058 | 0.001577 | -0.085 / 0.9948 | -0.176 / 0.9978 | 0.078 |
| R0.99 | cqr (MCS) | 0.0068 | [0.0028, 0.0109] | 10/1460 | 0.1995 | 0.0551 | 0.0698 | 0.001407 | 0.033 / 0.2287 | -0.049 / 0.8125 | n/a |
| R0.99 | qgbm | 0.0479 | [0.0363, 0.0596] | 70/1460 | <0.0001 | 0.1590 | <0.0001 | 0.001824 | -0.254 / 0.9990 | -0.360 / 0.9989 | n/a |
| R0.99 | gauss (MCS) | 0.0144 | [0.0086, 0.0201] | 21/1460 | 0.1142 | 0.3066 | 0.1703 | 0.001454 |  |  | -0.971 |
| R0.99 | hist (MCS) | 0.0075 | [0.0030, 0.0121] | 11/1460 | 0.3222 | 0.6827 | 0.5635 | 0.001341 |  |  | 0.272 |
| R0.975 | t | 0.0164 | [0.0102, 0.0227] | 24/1460 | 0.0256 | 0.4096 | 0.0589 | 0.002888 | -0.047 / 0.9997 | -0.034 / 0.8302 | 0.425 |
| R0.975 | evt | 0.0199 | [0.0130, 0.0267] | 29/1460 | 0.1925 | 0.6050 | 0.3742 | 0.002867 | -0.039 / 0.9996 | -0.026 / 0.7664 | 0.183 |
| R0.975 | evt_hmm | 0.0192 | [0.0119, 0.0265] | 28/1460 | 0.1376 | 0.5641 | 0.2812 | 0.002917 | -0.058 / 1.0000 | -0.044 / 0.8858 | 0.175 |
| R0.975 | cqr (MCS) | 0.0226 | [0.0159, 0.0293] | 33/1460 | 0.5510 | 0.7748 | 0.8036 | 0.002588 | 0.062 / 0.0004 | 0.074 / 0.0155 | n/a |
| R0.975 | qgbm | 0.0760 | [0.0603, 0.0917] | 111/1460 | <0.0001 | 0.3597 | <0.0001 | 0.003155 | -0.144 / 0.9970 | -0.129 / 0.9810 | n/a |
| R0.975 | gauss (MCS) | 0.0260 | [0.0182, 0.0339] | 38/1460 | 0.8027 | 0.9915 | 0.9692 | 0.002759 |  |  | -0.326 |
| R0.975 | hist (MCS) | 0.0192 | [0.0125, 0.0258] | 28/1460 | 0.1376 | 0.2952 | 0.1920 | 0.002794 |  |  | 0.249 |

CQR at the listed levels 5/10/90/95% (per-side exceedance rates, reported): 0.05: 0.0479, 0.1: 0.1082, 0.9: 0.0938, 0.95: 0.0479

**h = 1, S2** (2022-01-01..2025-12-08, 1437 origins)
| cell | model | rate | rate 90% CI | hits/n (tests) | Kupiec p | LR_ind p | LR_cc p | tick loss | gain/p vs Gauss | gain/p vs hist | ES Z2 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L0.01 | t (MCS) | 0.0063 | [0.0029, 0.0096] | 9/1437 | 0.1263 | 0.7362 | 0.2936 | 0.000968 | 0.008 / 0.4469 | 0.054 / 0.1157 | 0.523 |
| L0.01 | evt (MCS) | 0.0056 | [0.0024, 0.0088] | 8/1437 | 0.0653 | 0.7646 | 0.1749 | 0.000970 | 0.006 / 0.4591 | 0.053 / 0.1261 | 0.511 |
| L0.01 | evt_hmm (MCS) | 0.0049 | [0.0021, 0.0076] | 7/1437 | 0.0300 | 0.7934 | 0.0917 | 0.000966 | 0.010 / 0.4412 | 0.056 / 0.1503 | 0.560 |
| L0.01 | cqr (MCS) | 0.0028 | [9.896e-05, 0.0055] | 4/1437 | 0.0011 | 0.8812 | 0.0050 | 0.000994 | -0.018 / 0.5972 | 0.029 / 0.2002 | n/a |
| L0.01 | qgbm (MCS) | 0.0251 | [0.0178, 0.0323] | 36/1437 | <0.0001 | 0.3036 | <0.0001 | 0.001131 | -0.159 / 0.9822 | -0.104 / 0.8492 | n/a |
| L0.01 | gauss (MCS) | 0.0160 | [0.0105, 0.0216] | 23/1437 | 0.0353 | 0.3802 | 0.0743 | 0.000976 |  |  | -0.891 |
| L0.01 | hist (MCS) | 0.0070 | [0.0033, 0.0106] | 10/1437 | 0.2203 | 0.7080 | 0.4399 | 0.001024 |  |  | 0.323 |
| L0.025 | t (MCS) | 0.0202 | [0.0142, 0.0261] | 29/1437 | 0.2263 | 0.6145 | 0.4236 | 0.001898 | -0.006 / 0.8073 | 0.061 / 0.0276 | 0.323 |
| L0.025 | evt (MCS) | 0.0195 | [0.0132, 0.0257] | 28/1437 | 0.1639 | 0.5731 | 0.3238 | 0.001911 | -0.012 / 0.8560 | 0.055 / 0.0388 | 0.305 |
| L0.025 | evt_hmm (MCS) | 0.0181 | [0.0116, 0.0246] | 26/1437 | 0.0780 | 0.4927 | 0.1672 | 0.001894 | -0.003 / 0.5632 | 0.063 / 0.0391 | 0.339 |
| L0.025 | cqr (MCS) | 0.0167 | [0.0091, 0.0243] | 24/1437 | 0.0322 | 0.0632 | 0.0179 | 0.001858 | 0.016 / 0.2182 | 0.081 / <0.0001 | n/a |
| L0.025 | qgbm (MCS) | 0.0529 | [0.0452, 0.0606] | 76/1437 | <0.0001 | 0.6186 | <0.0001 | 0.002118 | -0.122 / 0.9919 | -0.048 / 0.8011 | n/a |
| L0.025 | gauss (MCS) | 0.0264 | [0.0206, 0.0323] | 38/1437 | 0.7283 | 0.9954 | 0.9414 | 0.001888 |  |  | -0.237 |
| L0.025 | hist (MCS) | 0.0195 | [0.0124, 0.0266] | 28/1437 | 0.1639 | 0.5731 | 0.3238 | 0.002022 |  |  | 0.255 |
| R0.99 | t (MCS) | 0.0056 | [0.0010, 0.0101] | 8/1437 | 0.0653 | 0.7646 | 0.1749 | 0.000935 | 0.009 / 0.4460 | 0.046 / 0.1119 | 0.605 |
| R0.99 | evt (MCS) | 0.0084 | [0.0037, 0.0130] | 12/1437 | 0.5178 | 0.6529 | 0.7333 | 0.000908 | 0.038 / 0.2449 | 0.074 / 0.0342 | 0.268 |
| R0.99 | evt_hmm (MCS) | 0.0077 | [0.0032, 0.0121] | 11/1437 | 0.3514 | 0.6803 | 0.5950 | 0.000919 | 0.026 / 0.3084 | 0.063 / 0.0737 | 0.305 |
| R0.99 | cqr (MCS) | 0.0056 | [0.0028, 0.0083] | 8/1437 | 0.0653 | 0.7646 | 0.1749 | 0.000922 | 0.023 / 0.3688 | 0.060 / 0.0111 | n/a |
| R0.99 | qgbm (MCS) | 0.0209 | [0.0147, 0.0271] | 30/1437 | 0.0003 | 0.1545 | 0.0005 | 0.001055 | -0.119 / 0.9736 | -0.076 / 0.8009 | n/a |
| R0.99 | gauss (MCS) | 0.0209 | [0.0159, 0.0258] | 30/1437 | 0.0003 | 0.6567 | 0.0013 | 0.000943 |  |  | -1.315 |
| R0.99 | hist (MCS) | 0.0084 | [0.0045, 0.0122] | 12/1437 | 0.5178 | 0.6529 | 0.7333 | 0.000981 |  |  | 0.197 |
| R0.975 | t (MCS) | 0.0271 | [0.0207, 0.0336] | 39/1437 | 0.6082 | 0.3999 | 0.6153 | 0.001890 | 0.011 / 0.2305 | 0.073 / 0.0068 | 0.162 |
| R0.975 | evt (MCS) | 0.0285 | [0.0218, 0.0353] | 41/1437 | 0.4015 | 0.4713 | 0.5426 | 0.001889 | 0.011 / 0.2152 | 0.073 / 0.0069 | -0.020 |
| R0.975 | evt_hmm (MCS) | 0.0285 | [0.0221, 0.0350] | 41/1437 | 0.4015 | 0.4713 | 0.5426 | 0.001901 | 0.005 / 0.3808 | 0.068 / 0.0124 | -0.040 |
| R0.975 | cqr (MCS) | 0.0160 | [0.0096, 0.0224] | 23/1437 | 0.0195 | 0.3802 | 0.0445 | 0.001876 | 0.019 / 0.2662 | 0.080 / 0.0001 | n/a |
| R0.975 | qgbm (MCS) | 0.0369 | [0.0288, 0.0450] | 53/1437 | 0.0070 | 0.9741 | 0.0263 | 0.002031 | -0.063 / 0.9066 | 0.004 / 0.4711 | n/a |
| R0.975 | gauss (MCS) | 0.0362 | [0.0277, 0.0446] | 52/1437 | 0.0108 | 0.1596 | 0.0145 | 0.001911 |  |  | -0.617 |
| R0.975 | hist | 0.0188 | [0.0116, 0.0260] | 27/1437 | 0.1150 | 0.5324 | 0.2376 | 0.002039 |  |  | 0.259 |

CQR at the listed levels 5/10/90/95% (per-side exceedance rates, reported): 0.05: 0.0404, 0.1: 0.0863, 0.9: 0.0675, 0.95: 0.0355

**h = 1, S3** (2025-12-09..2026-12-08, 364 origins)
| cell | model | rate | rate 90% CI | hits/n (tests) | Kupiec p | LR_ind p | LR_cc p | tick loss | gain/p vs Gauss | gain/p vs hist | ES Z2 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L0.01 | t (MCS) | 0.0082 | [0.0005, 0.0160] | 3/364 | 0.7281 | 0.8231 | 0.9181 | 0.000812 | 0.095 / 0.2391 | 0.337 / 0.1054 | 0.428 |
| L0.01 | evt (MCS) | 0.0082 | [0.0005, 0.0160] | 3/364 | 0.7281 | 0.8231 | 0.9181 | 0.000815 | 0.091 / 0.2437 | 0.335 / 0.1057 | 0.352 |
| L0.01 | evt_hmm (MCS) | 0.0055 | [-0.0013, 0.0122] | 2/364 | 0.3449 | 0.8817 | 0.6331 | 0.000820 | 0.086 / 0.2507 | 0.331 / 0.1036 | 0.545 |
| L0.01 | cqr (MCS) | 0.0137 | [-0.0014, 0.0289] | 5/364 | 0.4978 | 0.0492 | 0.1149 | 0.000917 | -0.023 / 0.6082 | 0.251 / 0.1421 | n/a |
| L0.01 | qgbm (MCS) | 0.0302 | [0.0048, 0.0556] | 11/364 | 0.0018 | 0.4070 | 0.0054 | 0.001084 | -0.208 / 0.9193 | 0.115 / 0.2472 | n/a |
| L0.01 | gauss (MCS) | 0.0302 | [0.0045, 0.0559] | 11/364 | 0.0018 | 0.3296 | 0.0047 | 0.000897 |  |  | -2.067 |
| L0.01 | hist (MCS) | 0.0192 | [0.0023, 0.0362] | 7/364 | 0.1163 | 0.1135 | 0.0833 | 0.001225 |  |  | -1.282 |
| L0.025 | t (MCS) | 0.0302 | [0.0045, 0.0559] | 11/364 | 0.5366 | 0.3296 | 0.5137 | 0.001786 | 0.011 / 0.2579 | 0.151 / 0.1235 | 0.035 |
| L0.025 | evt (MCS) | 0.0302 | [0.0045, 0.0559] | 11/364 | 0.5366 | 0.3296 | 0.5137 | 0.001780 | 0.014 / 0.2990 | 0.154 / 0.1305 | -0.027 |
| L0.025 | evt_hmm (MCS) | 0.0275 | [0.0034, 0.0516] | 10/364 | 0.7661 | 0.2651 | 0.5142 | 0.001718 | 0.049 / 0.1397 | 0.183 / 0.1156 | 0.060 |
| L0.025 | cqr (MCS) | 0.0220 | [0.0027, 0.0412] | 8/364 | 0.7062 | 0.1567 | 0.3417 | 0.001918 | -0.062 / 0.8778 | 0.088 / 0.1429 | n/a |
| L0.025 | qgbm (MCS) | 0.0604 | [0.0354, 0.0854] | 22/364 | 0.0002 | 0.5637 | 0.0010 | 0.002005 | -0.110 / 0.9489 | 0.047 / 0.2985 | n/a |
| L0.025 | gauss (MCS) | 0.0302 | [0.0045, 0.0559] | 11/364 | 0.5366 | 0.3296 | 0.5137 | 0.001806 |  |  | -0.399 |
| L0.025 | hist (MCS) | 0.0302 | [0.0031, 0.0574] | 11/364 | 0.5366 | 0.0361 | 0.0919 | 0.002104 |  |  | -0.479 |
| R0.99 | t (MCS) | 0.0027 | [-0.0021, 0.0076] | 1/364 | 0.0994 | 0.9407 | 0.2566 | 0.000851 | -0.086 / 0.7930 | 0.033 / 0.3708 | 0.707 |
| R0.99 | evt (MCS) | 0.0055 | [-0.0013, 0.0123] | 2/364 | 0.3449 | 0.8817 | 0.6331 | 0.000823 | -0.050 / 0.7032 | 0.065 / 0.2649 | 0.419 |
| R0.99 | evt_hmm (MCS) | 0.0055 | [-0.0013, 0.0123] | 2/364 | 0.3449 | 0.8817 | 0.6331 | 0.000824 | -0.051 / 0.7252 | 0.064 / 0.2707 | 0.406 |
| R0.99 | cqr (MCS) | 0.0027 | [-0.0021, 0.0076] | 1/364 | 0.0994 | 0.9407 | 0.2566 | 0.000797 | -0.017 / 0.5366 | 0.095 / 0.1940 | n/a |
| R0.99 | qgbm (MCS) | 0.0137 | [0.0029, 0.0245] | 5/364 | 0.4978 | 0.7086 | 0.7411 | 0.000764 | 0.025 / 0.4127 | 0.132 / 0.0294 | n/a |
| R0.99 | gauss (MCS) | 0.0165 | [-0.0051, 0.0380] | 6/364 | 0.2555 | 0.0019 | 0.0043 | 0.000784 |  |  | -0.881 |
| R0.99 | hist (MCS) | 0.0110 | [1.228e-05, 0.0220] | 4/364 | 0.8519 | 0.7653 | 0.9399 | 0.000880 |  |  | -0.057 |
| R0.975 | t (MCS) | 0.0192 | [-0.0060, 0.0445] | 7/364 | 0.4627 | 0.0042 | 0.0128 | 0.001619 | -0.025 / 0.8407 | 0.098 / 0.1169 | 0.343 |
| R0.975 | evt (MCS) | 0.0192 | [-0.0060, 0.0445] | 7/364 | 0.4627 | 0.0042 | 0.0128 | 0.001625 | -0.029 / 0.8562 | 0.095 / 0.1238 | 0.252 |
| R0.975 | evt_hmm (MCS) | 0.0165 | [-0.0047, 0.0376] | 6/364 | 0.2676 | 0.6534 | 0.4891 | 0.001623 | -0.027 / 0.7315 | 0.096 / 0.1115 | 0.330 |
| R0.975 | cqr (MCS) | 0.0110 | [-0.0002, 0.0221] | 4/364 | 0.0545 | 0.7653 | 0.1506 | 0.001620 | -0.025 / 0.6004 | 0.098 / 0.1285 | n/a |
| R0.975 | qgbm (MCS) | 0.0330 | [0.0122, 0.0537] | 12/364 | 0.3529 | 0.3650 | 0.4309 | 0.001602 | -0.014 / 0.5527 | 0.108 / 0.0507 | n/a |
| R0.975 | gauss (MCS) | 0.0247 | [0.0002, 0.0493] | 9/364 | 0.9732 | 0.0143 | 0.0497 | 0.001580 |  |  | -0.150 |
| R0.975 | hist (MCS) | 0.0302 | [0.0084, 0.0520] | 11/364 | 0.5366 | 0.0361 | 0.0919 | 0.001796 |  |  | -0.152 |

CQR at the listed levels 5/10/90/95% (per-side exceedance rates, reported): 0.05: 0.0385, 0.1: 0.1071, 0.9: 0.0659, 0.95: 0.0302

**h = 5, S1** (2018-01-01..2021-12-31, 1456 origins)
| cell | model | rate | rate 90% CI | hits/n (tests) | Kupiec p | LR_ind p | LR_cc p | tick loss | gain/p vs Gauss | gain/p vs hist | ES Z2 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L0.01 | t (MCS) | 0.0089 | [-0.0007, 0.0185] | 3/292 | 0.9626 | 0.0167 | 0.0568 | 0.003868 | -0.050 / 0.7000 | -0.094 / 0.8061 | 0.202 |
| L0.01 | evt (MCS) | 0.0096 | [-3.352e-07, 0.0192] | 3/292 | 0.9626 | 0.0167 | 0.0568 | 0.003834 | -0.041 / 0.7099 | -0.084 / 0.8093 | -0.077 |
| L0.01 | evt_hmm (MCS) | 0.0103 | [0.0009, 0.0197] | 3/292 | 0.9626 | 0.0167 | 0.0568 | 0.003833 | -0.040 / 0.6990 | -0.084 / 0.7987 | -0.142 |
| L0.01 | qgbm | 0.0659 | [0.0306, 0.1012] | 18/292 | <0.0001 | 0.4139 | <0.0001 | 0.005598 | -0.519 / 0.9972 | -0.583 / 0.9925 | n/a |
| L0.01 | gauss (MCS) | 0.0179 | [0.0055, 0.0303] | 5/292 | 0.2667 | 0.0634 | 0.0963 | 0.003685 |  |  | -1.294 |
| L0.01 | hist (MCS) | 0.0117 | [0.0027, 0.0207] | 4/292 | 0.5475 | 0.7384 | 0.7893 | 0.003537 |  |  | -0.421 |
| L0.025 | t | 0.0192 | [0.0073, 0.0312] | 5/292 | 0.3611 | 0.0634 | 0.1176 | 0.007088 | -0.029 / 0.8978 | -0.074 / 0.8800 | 0.259 |
| L0.025 | evt | 0.0192 | [0.0073, 0.0312] | 5/292 | 0.3611 | 0.0634 | 0.1176 | 0.007146 | -0.038 / 0.9434 | -0.083 / 0.9039 | 0.150 |
| L0.025 | evt_hmm | 0.0192 | [0.0073, 0.0312] | 5/292 | 0.3611 | 0.0634 | 0.1176 | 0.007183 | -0.043 / 0.9621 | -0.088 / 0.9169 | 0.143 |
| L0.025 | qgbm | 0.0934 | [0.0512, 0.1356] | 31/292 | <0.0001 | 0.1257 | <0.0001 | 0.009533 | -0.385 / 0.9976 | -0.445 / 0.9959 | n/a |
| L0.025 | gauss (MCS) | 0.0268 | [0.0120, 0.0416] | 8/292 | 0.7961 | 0.0130 | 0.0443 | 0.006886 |  |  | -0.372 |
| L0.025 | hist (MCS) | 0.0261 | [0.0107, 0.0415] | 5/292 | 0.3611 | 0.6759 | 0.6038 | 0.006599 |  |  | -0.121 |
| R0.99 | t (MCS) | 0.0062 | [-0.0008, 0.0132] | 2/292 | 0.5661 | 0.8679 | 0.8366 | 0.003529 | -0.122 / 0.9095 | -0.527 / 1.0000 | 0.481 |
| R0.99 | evt (MCS) | 0.0062 | [-0.0008, 0.0132] | 2/292 | 0.5661 | 0.8679 | 0.8366 | 0.003553 | -0.130 / 0.9264 | -0.537 / 1.0000 | 0.405 |
| R0.99 | evt_hmm | 0.0069 | [-0.0010, 0.0148] | 3/292 | 0.9626 | 0.8026 | 0.9682 | 0.003578 | -0.137 / 0.9367 | -0.548 / 1.0000 | 0.346 |
| R0.99 | qgbm (MCS) | 0.0426 | [0.0256, 0.0595] | 10/292 | 0.0011 | 0.3988 | 0.0034 | 0.003616 | -0.149 / 0.8309 | -0.564 / 0.9844 | n/a |
| R0.99 | gauss (MCS) | 0.0192 | [0.0077, 0.0308] | 5/292 | 0.2667 | 0.6759 | 0.4945 | 0.003146 |  |  | -1.299 |
| R0.99 | hist (MCS) | 0.0062 | [0.0008, 0.0115] | 2/292 | 0.5661 | 0.9064 | 0.8424 | 0.002311 |  |  | 0.465 |
| R0.975 | t | 0.0165 | [0.0056, 0.0274] | 4/292 | 0.1767 | 0.7384 | 0.3797 | 0.006687 | -0.075 / 0.9861 | -0.267 / 0.9999 | 0.406 |
| R0.975 | evt | 0.0144 | [0.0036, 0.0252] | 4/292 | 0.1767 | 0.7384 | 0.3797 | 0.006871 | -0.105 / 0.9963 | -0.302 / 1.0000 | 0.427 |
| R0.975 | evt_hmm | 0.0144 | [0.0043, 0.0246] | 4/292 | 0.1767 | 0.7384 | 0.3797 | 0.006899 | -0.109 / 0.9982 | -0.307 / 1.0000 | 0.419 |
| R0.975 | qgbm (MCS) | 0.0666 | [0.0448, 0.0885] | 18/292 | 0.0007 | 0.9570 | 0.0032 | 0.006676 | -0.073 / 0.7935 | -0.265 / 0.9779 | n/a |
| R0.975 | gauss (MCS) | 0.0316 | [0.0173, 0.0459] | 8/292 | 0.7961 | 0.5012 | 0.7714 | 0.006221 |  |  | -0.490 |
| R0.975 | hist (MCS) | 0.0199 | [0.0062, 0.0336] | 6/292 | 0.6153 | 0.6466 | 0.7935 | 0.005277 |  |  | 0.256 |

**h = 5, S2** (2022-01-01..2025-12-08, 1433 origins)
| cell | model | rate | rate 90% CI | hits/n (tests) | Kupiec p | LR_ind p | LR_cc p | tick loss | gain/p vs Gauss | gain/p vs hist | ES Z2 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L0.01 | t (MCS) | 0.0084 | [0.0011, 0.0157] | 2/287 | 0.5851 | 0.8667 | 0.8495 | 0.002426 | 0.004 / 0.4834 | 0.013 / 0.4514 | 0.308 |
| L0.01 | evt (MCS) | 0.0084 | [0.0011, 0.0157] | 2/287 | 0.5851 | 0.8667 | 0.8495 | 0.002407 | 0.012 / 0.4457 | 0.021 / 0.4210 | 0.182 |
| L0.01 | evt_hmm (MCS) | 0.0084 | [0.0011, 0.0157] | 2/287 | 0.5851 | 0.8667 | 0.8495 | 0.002407 | 0.011 / 0.4473 | 0.021 / 0.4210 | 0.176 |
| L0.01 | qgbm (MCS) | 0.0188 | [0.0073, 0.0304] | 4/287 | 0.5269 | 0.7362 | 0.7734 | 0.002828 | -0.161 / 0.8679 | -0.150 / 0.8363 | n/a |
| L0.01 | gauss (MCS) | 0.0161 | [0.0058, 0.0263] | 4/287 | 0.5269 | 0.7362 | 0.7734 | 0.002435 |  |  | -0.965 |
| L0.01 | hist (MCS) | 0.0119 | [0.0020, 0.0217] | 2/287 | 0.5851 | 0.8667 | 0.8495 | 0.002459 |  |  | -0.261 |
| L0.025 | t (MCS) | 0.0195 | [0.0092, 0.0299] | 5/287 | 0.3848 | 0.6731 | 0.6271 | 0.004707 | -0.014 / 0.7905 | -0.030 / 0.7034 | 0.283 |
| L0.025 | evt (MCS) | 0.0188 | [0.0084, 0.0293] | 5/287 | 0.3848 | 0.6731 | 0.6271 | 0.004730 | -0.019 / 0.8187 | -0.035 / 0.7341 | 0.235 |
| L0.025 | evt_hmm (MCS) | 0.0188 | [0.0084, 0.0293] | 5/287 | 0.3848 | 0.6731 | 0.6271 | 0.004727 | -0.018 / 0.7888 | -0.034 / 0.7281 | 0.231 |
| L0.025 | qgbm (MCS) | 0.0482 | [0.0294, 0.0669] | 16/287 | 0.0040 | 0.1827 | 0.0065 | 0.005276 | -0.136 / 0.9093 | -0.154 / 0.9102 | n/a |
| L0.025 | gauss (MCS) | 0.0230 | [0.0123, 0.0338] | 7/287 | 0.9470 | 0.5534 | 0.8371 | 0.004643 |  |  | -0.148 |
| L0.025 | hist (MCS) | 0.0258 | [0.0121, 0.0395] | 5/287 | 0.3848 | 0.6731 | 0.6271 | 0.004570 |  |  | -0.039 |
| R0.99 | t | 0.0056 | [-0.0012, 0.0124] | 2/287 | 0.5851 | 0.8667 | 0.8495 | 0.002373 | -0.118 / 0.9480 | -0.251 / 0.9954 | 0.491 |
| R0.99 | evt | 0.0056 | [-0.0012, 0.0124] | 2/287 | 0.5851 | 0.8667 | 0.8495 | 0.002374 | -0.119 / 0.9567 | -0.251 / 0.9939 | 0.406 |
| R0.99 | evt_hmm | 0.0056 | [-0.0012, 0.0124] | 2/287 | 0.5851 | 0.8667 | 0.8495 | 0.002366 | -0.115 / 0.9539 | -0.247 / 0.9941 | 0.412 |
| R0.99 | qgbm (MCS) | 0.0202 | [0.0095, 0.0310] | 5/287 | 0.2529 | 0.6731 | 0.4759 | 0.002110 | 0.005 / 0.4871 | -0.112 / 0.8363 | n/a |
| R0.99 | gauss (MCS) | 0.0161 | [0.0060, 0.0261] | 4/287 | 0.5269 | 0.7362 | 0.7734 | 0.002122 |  |  | -0.932 |
| R0.99 | hist (MCS) | 0.0063 | [-0.0008, 0.0134] | 2/287 | 0.5851 | 0.8667 | 0.8495 | 0.001897 |  |  | 0.349 |
| R0.975 | t (MCS) | 0.0161 | [0.0060, 0.0261] | 4/287 | 0.1908 | 0.7362 | 0.4015 | 0.004415 | -0.020 / 0.7248 | -0.098 / 0.9326 | 0.418 |
| R0.975 | evt (MCS) | 0.0126 | [0.0041, 0.0210] | 4/287 | 0.1908 | 0.7362 | 0.4015 | 0.004495 | -0.038 / 0.8444 | -0.118 / 0.9624 | 0.473 |
| R0.975 | evt_hmm (MCS) | 0.0154 | [0.0058, 0.0249] | 4/287 | 0.1908 | 0.7362 | 0.4015 | 0.004471 | -0.033 / 0.8172 | -0.112 / 0.9553 | 0.390 |
| R0.975 | qgbm (MCS) | 0.0328 | [0.0175, 0.0481] | 5/287 | 0.3848 | 0.6731 | 0.6271 | 0.004156 | 0.040 / 0.3214 | -0.034 / 0.7390 | n/a |
| R0.975 | gauss (MCS) | 0.0356 | [0.0200, 0.0512] | 10/287 | 0.3129 | 0.3946 | 0.4183 | 0.004329 |  |  | -0.594 |
| R0.975 | hist (MCS) | 0.0140 | [0.0043, 0.0236] | 5/287 | 0.3848 | 0.6731 | 0.6271 | 0.004019 |  |  | 0.429 |

**h = 5, S3** (2025-12-09..2026-12-08, 360 origins)
| cell | model | rate | rate 90% CI | hits/n (tests) | Kupiec p | LR_ind p | LR_cc p | tick loss | gain/p vs Gauss | gain/p vs hist | ES Z2 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L0.01 | t (MCS) | 0.0250 | [0.0003, 0.0497] | 1/72 | 0.7541 | 1.0000 | 0.9521 | 0.002416 | 0.245 / 0.1069 | 0.279 / 0.1581 | -0.931 |
| L0.01 | evt (MCS) | 0.0278 | [0.0017, 0.0539] | 2/72 | 0.2132 | 0.8104 | 0.4477 | 0.002527 | 0.210 / 0.1016 | 0.246 / 0.1614 | -1.493 |
| L0.01 | evt_hmm (MCS) | 0.0278 | [0.0017, 0.0539] | 2/72 | 0.2132 | 0.8104 | 0.4477 | 0.002497 | 0.219 / 0.0986 | 0.254 / 0.1554 | -1.499 |
| L0.01 | qgbm (MCS) | 0.0500 | [0.0062, 0.0938] | 3/72 | 0.0435 | 0.6755 | 0.1193 | 0.003962 | -0.238 / 0.9208 | -0.183 / 0.7735 | n/a |
| L0.01 | gauss (MCS) | 0.0361 | [0.0044, 0.0678] | 3/72 | 0.0435 | 0.6755 | 0.1193 | 0.003199 |  |  | -3.356 |
| L0.01 | hist (MCS) | 0.0333 | [0.0036, 0.0631] | 2/72 | 0.2132 | 0.8104 | 0.4477 | 0.003349 |  |  | -3.194 |
| L0.025 | t (MCS) | 0.0417 | [0.0060, 0.0774] | 3/72 | 0.4077 | 0.6755 | 0.6502 | 0.005293 | 0.026 / 0.1755 | 0.079 / 0.2169 | -0.574 |
| L0.025 | evt (MCS) | 0.0417 | [0.0060, 0.0774] | 3/72 | 0.4077 | 0.6755 | 0.6502 | 0.005301 | 0.024 / 0.2035 | 0.078 / 0.2223 | -0.730 |
| L0.025 | evt_hmm (MCS) | 0.0417 | [0.0060, 0.0774] | 3/72 | 0.4077 | 0.6755 | 0.6502 | 0.005305 | 0.024 / 0.2127 | 0.077 / 0.2237 | -0.738 |
| L0.025 | qgbm (MCS) | 0.0833 | [0.0223, 0.1444] | 6/72 | 0.0120 | 0.3989 | 0.0300 | 0.006119 | -0.126 / 0.8392 | -0.065 / 0.6658 | n/a |
| L0.025 | gauss (MCS) | 0.0472 | [0.0076, 0.0869] | 4/72 | 0.1514 | 0.5509 | 0.2992 | 0.005433 |  |  | -1.390 |
| L0.025 | hist (MCS) | 0.0528 | [0.0070, 0.0986] | 4/72 | 0.1514 | 0.1236 | 0.1092 | 0.005748 |  |  | -1.676 |
| R0.99 | t | 0.0111 | [-0.0081, 0.0304] | 1/72 | 0.7541 | 0.8658 | 0.9386 | 0.002865 | -0.020 / 0.5631 | -0.273 / 1.0000 | -0.419 |
| R0.99 | evt | 0.0111 | [-0.0081, 0.0304] | 1/72 | 0.7541 | 0.8658 | 0.9386 | 0.002870 | -0.022 / 0.5698 | -0.275 / 1.0000 | -0.626 |
| R0.99 | evt_hmm | 0.0111 | [-0.0081, 0.0304] | 1/72 | 0.7541 | 0.8658 | 0.9386 | 0.002853 | -0.016 / 0.5518 | -0.267 / 1.0000 | -0.625 |
| R0.99 | qgbm (MCS) | 0.0056 | [-0.0015, 0.0126] | 1/72 | 0.7541 | 0.8658 | 0.9386 | 0.001619 | 0.423 / 0.1452 | 0.281 / 0.1855 | n/a |
| R0.99 | gauss (MCS) | 0.0222 | [-0.0083, 0.0528] | 1/72 | 0.7541 | 0.8658 | 0.9386 | 0.002808 |  |  | -2.529 |
| R0.99 | hist (MCS) | 0.0139 | [-0.0100, 0.0378] | 1/72 | 0.7541 | 0.8658 | 0.9386 | 0.002251 |  |  | -0.720 |
| R0.975 | t | 0.0222 | [-0.0083, 0.0528] | 1/72 | 0.5103 | 0.8658 | 0.7937 | 0.004933 | -0.035 / 0.8565 | -0.257 / 0.9974 | -0.116 |
| R0.975 | evt | 0.0222 | [-0.0083, 0.0528] | 1/72 | 0.5103 | 0.8658 | 0.7937 | 0.004995 | -0.048 / 0.8690 | -0.273 / 0.9994 | -0.190 |
| R0.975 | evt_hmm | 0.0222 | [-0.0083, 0.0528] | 1/72 | 0.5103 | 0.8658 | 0.7937 | 0.004970 | -0.043 / 0.8364 | -0.267 / 0.9995 | -0.197 |
| R0.975 | qgbm (MCS) | 0.0222 | [0.0006, 0.0439] | 2/72 | 0.8821 | 0.7335 | 0.9333 | 0.003282 | 0.311 / 0.1179 | 0.164 / 0.2074 | n/a |
| R0.975 | gauss (MCS) | 0.0222 | [-0.0083, 0.0528] | 1/72 | 0.5103 | 0.8658 | 0.7937 | 0.004766 |  |  | -0.609 |
| R0.975 | hist (MCS) | 0.0222 | [-0.0038, 0.0483] | 2/72 | 0.8821 | 0.7335 | 0.9333 | 0.003923 |  |  | -0.113 |

**h = 7, S1** (2018-01-01..2021-12-31, 1454 origins)
| cell | model | rate | rate 90% CI | hits/n (tests) | Kupiec p | LR_ind p | LR_cc p | tick loss | gain/p vs Gauss | gain/p vs hist | ES Z2 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L0.01 | cqr (MCS) | 0.0131 | [0.0017, 0.0245] | 4/208 | 0.2352 | 0.0527 | 0.0757 | 0.005005 | -0.046 / 0.7671 | -0.097 / 0.7865 | n/a |
| L0.01 | gauss (MCS) | 0.0179 | [0.0024, 0.0334] | 3/208 | 0.5476 | 0.7664 | 0.7986 | 0.004785 |  |  | -1.556 |
| L0.01 | hist (MCS) | 0.0151 | [0.0032, 0.0271] | 4/208 | 0.2352 | 0.6913 | 0.4568 | 0.004563 |  |  | -0.688 |
| L0.025 | cqr (MCS) | 0.0323 | [0.0115, 0.0532] | 7/208 | 0.4473 | 0.2150 | 0.3473 | 0.008624 | -0.008 / 0.5524 | 0.002 / 0.4835 | n/a |
| L0.025 | gauss (MCS) | 0.0248 | [0.0082, 0.0413] | 4/208 | 0.5788 | 0.0527 | 0.1313 | 0.008554 |  |  | -0.412 |
| L0.025 | hist (MCS) | 0.0323 | [0.0102, 0.0544] | 8/208 | 0.2486 | 0.2950 | 0.2970 | 0.008642 |  |  | -0.375 |
| R0.99 | cqr (MCS) | 0.0076 | [0.0003, 0.0149] | 3/208 | 0.5476 | 0.7664 | 0.7986 | 0.003413 | 0.089 / 0.2385 | -0.126 / 0.9808 | n/a |
| R0.99 | gauss (MCS) | 0.0165 | [0.0023, 0.0307] | 3/208 | 0.5476 | 0.7664 | 0.7986 | 0.003744 |  |  | -1.066 |
| R0.99 | hist (MCS) | 0.0096 | [0.0024, 0.0168] | 3/208 | 0.5476 | 0.7664 | 0.7986 | 0.003030 |  |  | 0.097 |
| R0.975 | cqr (MCS) | 0.0138 | [0.0008, 0.0267] | 3/208 | 0.2892 | 0.7664 | 0.5456 | 0.007017 | 0.054 / 0.2263 | -0.065 / 0.9650 | n/a |
| R0.975 | gauss (MCS) | 0.0303 | [0.0127, 0.0479] | 5/208 | 0.9288 | 0.6188 | 0.8801 | 0.007419 |  |  | -0.449 |
| R0.975 | hist (MCS) | 0.0193 | [0.0042, 0.0343] | 3/208 | 0.2892 | 0.7664 | 0.5456 | 0.006590 |  |  | 0.240 |

CQR at the listed levels 5/10/90/95% (per-side exceedance rates, reported): 0.05: 0.0598, 0.1: 0.1190, 0.9: 0.0681, 0.95: 0.0323

**h = 7, S2** (2022-01-01..2025-12-08, 1431 origins)
| cell | model | rate | rate 90% CI | hits/n (tests) | Kupiec p | LR_ind p | LR_cc p | tick loss | gain/p vs Gauss | gain/p vs hist | ES Z2 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L0.01 | cqr (MCS) | 0.0042 | [-0.0029, 0.0113] | 1/205 | 0.4131 | 0.9209 | 0.7119 | 0.003262 | -0.154 / 0.9119 | -0.122 / 0.9240 | n/a |
| L0.01 | gauss (MCS) | 0.0154 | [0.0039, 0.0268] | 4/205 | 0.2259 | 0.6891 | 0.4434 | 0.002827 |  |  | -0.785 |
| L0.01 | hist (MCS) | 0.0126 | [0.0014, 0.0237] | 1/205 | 0.4131 | 0.9209 | 0.7119 | 0.002907 |  |  | -0.318 |
| L0.025 | cqr | 0.0112 | [-0.0002, 0.0225] | 3/205 | 0.3034 | 0.7647 | 0.5630 | 0.005880 | -0.068 / 0.8996 | -0.075 / 0.9745 | n/a |
| L0.025 | gauss (MCS) | 0.0245 | [0.0099, 0.0390] | 6/205 | 0.7030 | 0.5465 | 0.7753 | 0.005507 |  |  | -0.139 |
| L0.025 | hist (MCS) | 0.0210 | [0.0067, 0.0352] | 4/205 | 0.6009 | 0.6891 | 0.8051 | 0.005468 |  |  | 0.089 |
| R0.99 | cqr (MCS) | 0.0014 | [-0.0002, 0.0030] | 0/205 | 0.0424 | 1.0000 | 0.1274 | 0.002745 | -0.019 / 0.5464 | -0.177 / 0.9981 | n/a |
| R0.99 | gauss (MCS) | 0.0189 | [0.0047, 0.0330] | 6/205 | 0.0244 | 0.5465 | 0.0663 | 0.002694 |  |  | -1.259 |
| R0.99 | hist (MCS) | 0.0063 | [0.0012, 0.0113] | 1/205 | 0.4131 | 0.9209 | 0.7119 | 0.002331 |  |  | 0.354 |
| R0.975 | cqr (MCS) | 0.0077 | [0.0007, 0.0146] | 2/205 | 0.1114 | 0.8423 | 0.2761 | 0.005534 | -0.039 / 0.6536 | -0.089 / 0.9689 | n/a |
| R0.975 | gauss (MCS) | 0.0328 | [0.0126, 0.0530] | 8/205 | 0.2340 | 0.2999 | 0.2878 | 0.005326 |  |  | -0.533 |
| R0.975 | hist (MCS) | 0.0175 | [0.0048, 0.0302] | 4/205 | 0.6009 | 0.6891 | 0.8051 | 0.005081 |  |  | 0.306 |

CQR at the listed levels 5/10/90/95% (per-side exceedance rates, reported): 0.05: 0.0245, 0.1: 0.0811, 0.9: 0.0419, 0.95: 0.0175

**h = 7, S3** (2025-12-09..2026-12-08, 358 origins)
| cell | model | rate | rate 90% CI | hits/n (tests) | Kupiec p | LR_ind p | LR_cc p | tick loss | gain/p vs Gauss | gain/p vs hist | ES Z2 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L0.01 | cqr (MCS) | 0.0140 | [-0.0065, 0.0344] | 1/52 | 0.5528 | 1.0000 | 0.8385 | 0.002642 | 0.232 / 0.1549 | 0.308 / 0.1798 | n/a |
| L0.01 | gauss (MCS) | 0.0447 | [0.0055, 0.0838] | 2/52 | 0.1159 | 0.7762 | 0.2791 | 0.003439 |  |  | -3.983 |
| L0.01 | hist (MCS) | 0.0363 | [0.0016, 0.0711] | 2/52 | 0.1159 | 0.7762 | 0.2791 | 0.003820 |  |  | -3.371 |
| L0.025 | cqr (MCS) | 0.0391 | [0.0017, 0.0765] | 2/52 | 0.5640 | 0.7762 | 0.8132 | 0.005810 | 0.083 / 0.2253 | 0.145 / 0.1589 | n/a |
| L0.025 | gauss (MCS) | 0.0587 | [0.0088, 0.1085] | 3/52 | 0.1956 | 0.6188 | 0.3824 | 0.006335 |  |  | -1.778 |
| L0.025 | hist (MCS) | 0.0754 | [0.0122, 0.1387] | 4/52 | 0.0532 | 0.4770 | 0.1198 | 0.006795 |  |  | -2.418 |
| R0.99 | cqr (MCS) | 0.0056 | [-0.0041, 0.0153] | 0/52 | 0.3066 | 1.0000 | 0.5930 | 0.002569 | 0.250 / 0.3012 | 0.128 / 0.3840 | n/a |
| R0.99 | gauss (MCS) | 0.0168 | [-0.0119, 0.0455] | 1/52 | 0.5528 | 0.8415 | 0.8219 | 0.003427 |  |  | -2.058 |
| R0.99 | hist (MCS) | 0.0196 | [-0.0137, 0.0529] | 1/52 | 0.5528 | 0.8415 | 0.8219 | 0.002946 |  |  | -1.006 |
| R0.975 | cqr (MCS) | 0.0140 | [-0.0101, 0.0380] | 1/52 | 0.7813 | 0.8415 | 0.9432 | 0.005574 | 0.028 / 0.4543 | -0.155 / 0.7572 | n/a |
| R0.975 | gauss (MCS) | 0.0223 | [-0.0155, 0.0602] | 1/52 | 0.7813 | 0.8415 | 0.9432 | 0.005736 |  |  | -0.604 |
| R0.975 | hist (MCS) | 0.0223 | [-0.0116, 0.0563] | 2/52 | 0.5640 | 0.6861 | 0.7803 | 0.004824 |  |  | -0.123 |

CQR at the listed levels 5/10/90/95% (per-side exceedance rates, reported): 0.05: 0.0782, 0.1: 0.1229, 0.9: 0.0363, 0.95: 0.0196

CQR funding sub-arm, h = 1, funding window F1 (2020-09-01..2023-06-30): L0.01: cqr rate 0.0058 tick 0.001263, cqr_fund rate 0.0048 tick 0.001246 (Kupiec p 0.0644, LR_ind p 0.8253, gain vs Gauss 0.089); L0.025: cqr rate 0.0262 tick 0.002570, cqr_fund rate 0.0271 tick 0.002598 (Kupiec p 0.6652, LR_ind p 0.2199, gain vs Gauss 0.021); R0.99: cqr rate 0.0048 tick 0.001129, cqr_fund rate 0.0010 tick 0.001373 (Kupiec p 0.0002, LR_ind p 0.9649, gain vs Gauss -0.209); R0.975: cqr rate 0.0184 tick 0.002257, cqr_fund rate 0.0107 tick 0.002398 (Kupiec p 0.0009, LR_ind p 0.1024, gain vs Gauss -0.025)

CQR funding sub-arm, h = 1, funding window F2 (2023-07-01..2025-12-08): L0.01: cqr rate 0.0011 tick 0.000870, cqr_fund rate 0.0011 tick 0.000933 (Kupiec p 0.0007, LR_ind p 0.9622, gain vs Gauss -0.222); L0.025: cqr rate 0.0101 tick 0.001538, cqr_fund rate 0.0112 tick 0.001542 (Kupiec p 0.0032, LR_ind p 0.6335, gain vs Gauss -0.001); R0.99: cqr rate 0.0045 tick 0.000866, cqr_fund rate 0.0000 tick 0.001013 (Kupiec p <0.0001, LR_ind p 1.0000, gain vs Gauss -0.133); R0.975: cqr rate 0.0135 tick 0.001739, cqr_fund rate 0.0090 tick 0.001825 (Kupiec p 0.0004, LR_ind p 0.7032, gain vs Gauss -0.032)

CQR funding sub-arm, h = 7, funding window F1 (2020-09-01..2023-06-30): L0.01: cqr rate 0.0068 tick 0.003742, cqr_fund rate 0.0019 tick 0.005485 (Kupiec p 0.0856, LR_ind p 1.0000, gain vs Gauss -0.497); L0.025: cqr rate 0.0224 tick 0.007123, cqr_fund rate 0.0195 tick 0.008241 (Kupiec p 0.3333, LR_ind p 0.8137, gain vs Gauss -0.150); R0.99: cqr rate 0.0029 tick 0.003054, cqr_fund rate 0.0156 tick 0.003800 (Kupiec p 0.6770, LR_ind p 0.8137, gain vs Gauss -0.176); R0.975: cqr rate 0.0127 tick 0.006338, cqr_fund rate 0.0263 tick 0.007413 (Kupiec p 0.7128, LR_ind p 0.7227, gain vs Gauss -0.130)

CQR funding sub-arm, h = 7, funding window F2 (2023-07-01..2025-12-08): L0.01: cqr rate 0.0000 tick 0.002849, cqr_fund rate 0.0000 tick 0.003747 (Kupiec p 0.1101, LR_ind p 1.0000, gain vs Gauss -0.851); L0.025: cqr rate 0.0011 tick 0.004857, cqr_fund rate 0.0011 tick 0.004968 (Kupiec p 0.0112, LR_ind p 1.0000, gain vs Gauss -0.159); R0.99: cqr rate 0.0011 tick 0.002584, cqr_fund rate 0.0000 tick 0.002672 (Kupiec p 0.1101, LR_ind p 1.0000, gain vs Gauss -0.211); R0.975: cqr rate 0.0056 tick 0.005119, cqr_fund rate 0.0034 tick 0.005456 (Kupiec p 0.0112, LR_ind p 1.0000, gain vs Gauss -0.183)

PBO (CSCV on the summed 1-day tick losses, 5 arms, 2897 origins): 7.77e-04.

Acerbi-Szekely Z2 with p by simulation (each origin's tail beyond VaR drawn as VaR + (ES - VaR) x Exp(1), matching the arm's VaR and ES; not the arm's full predictive tail: reported metric only, D-B7-6). Small p = ES under-predicted.

| h | window | cell | Gauss | t | EVT | EVT-HMM | hist |
|---|---|---|---|---|---|---|---|
| 1 | S1 | L0.01 | -0.958 / 0.0010 | 0.276 / 0.8335 | 0.114 / 0.6485 | 0.197 / 0.7605 | -0.228 / 0.2150 |
| 1 | S1 | L0.025 | -0.348 / 0.0275 | 0.271 / 0.9380 | 0.348 / 0.9805 | 0.177 / 0.8435 | -0.006 / 0.4835 |
| 1 | S1 | R0.99 | -0.971 / 0.0010 | 0.522 / 0.9745 | 0.153 / 0.7070 | 0.078 / 0.5805 | 0.272 / 0.8465 |
| 1 | S1 | R0.975 | -0.326 / 0.0310 | 0.425 / 0.9925 | 0.183 / 0.8580 | 0.175 / 0.8480 | 0.249 / 0.9320 |
| 1 | S2 | L0.01 | -0.891 / <0.0001 | 0.523 / 0.9760 | 0.511 / 0.9755 | 0.560 / 0.9855 | 0.323 / 0.8995 |
| 1 | S2 | L0.025 | -0.237 / 0.0900 | 0.323 / 0.9715 | 0.305 / 0.9605 | 0.339 / 0.9825 | 0.255 / 0.9290 |
| 1 | S2 | R0.99 | -1.315 / <0.0001 | 0.605 / 0.9930 | 0.268 / 0.8530 | 0.305 / 0.8625 | 0.197 / 0.7695 |
| 1 | S2 | R0.975 | -0.617 / 0.0005 | 0.162 / 0.8135 | -0.020 / 0.4530 | -0.040 / 0.3745 | 0.259 / 0.9450 |
| 5 | S1 | L0.01 | -1.219 / 0.0275 | 0.089 / 0.5300 | -0.161 / 0.3560 | -0.183 / 0.3465 | -0.862 / 0.0855 |
| 5 | S1 | L0.025 | -0.386 / 0.1500 | 0.313 / 0.7890 | 0.210 / 0.7010 | 0.198 / 0.6835 | 0.059 / 0.5615 |
| 5 | S1 | R0.99 | -1.102 / 0.0360 | 0.450 / 0.7560 | 0.365 / 0.6920 | 0.092 / 0.5290 | 0.419 / 0.7835 |
| 5 | S1 | R0.975 | -0.339 / 0.1765 | 0.483 / 0.9010 | 0.445 / 0.8855 | 0.435 / 0.8790 | 0.251 / 0.7440 |
| 5 | S2 | L0.01 | -0.680 / 0.1465 | 0.434 / 0.7355 | 0.330 / 0.6740 | 0.319 / 0.6540 | 0.257 / 0.6280 |
| 5 | S2 | L0.025 | -0.146 / 0.3530 | 0.371 / 0.8235 | 0.313 / 0.8000 | 0.304 / 0.7755 | 0.325 / 0.7745 |
| 5 | S2 | R0.99 | -0.679 / 0.1375 | 0.470 / 0.7650 | 0.381 / 0.7155 | 0.394 / 0.7160 | 0.242 / 0.5475 |
| 5 | S2 | R0.975 | -0.533 / 0.0765 | 0.493 / 0.8945 | 0.454 / 0.8970 | 0.454 / 0.8720 | 0.265 / 0.7435 |

Power of the coverage tests against a doubled exceedance rate (L.11): B7.2-kupiec-99%: 0.886; B7.2-christoffersen_cc-99%: 0.842; B7.2-kupiec-97.5%: 0.998; B7.2-christoffersen_cc-97.5%: 1.000.

HMM (2 states on the 1-day standardized residuals, 45 refits): stress/calm variance median 3.81 / 0.38, P(stay in stress) median 0.34, mean predicted stress probability 0.228.

## B7.3 forecast_science-H1: proper scoring and recalibration of the magnitude sources (F-DIST)

BSS and log-score skill (LSS) against climatology (the share of y = 1 among the last 60 closed outcomes); DM-HLN p on the Brier (log-score) differential; CORP with tied forecasts pooled (decides) and lib_stats.corp beside it (D-B7-3); MCB band = the 90% quantile of MCB under calibration (500 resamples).

The consistency band resamples each outcome as an independent Bernoulli(p) (Dimitriadis-Gneiting-Jordan). mag_7d's labels overlap by 6 of 7 days and the 1-day labels are serially dependent through volatility clustering, so the band is too narrow (anti-conservative) and "MCB outside the band" overstates the evidence of miscalibration (D-B7-18). No B7.3 verdict rests on it alone: every B7.3 arm also fails "DSC not lower by more than 5%" in S1. A block-resampled band is printed for B7.6 (fix round 2); B7.3 was not recomputed.

**mag_1d** (h = 1, first recalibration 2018-06-29)
| window | n | forecast | BSS | DM p | LSS | DM p (log) | MCB (pooled CORP) | DSC | lib corp MCB / DSC |
|---|---|---|---|---|---|---|---|---|---|
| S1 | 1281 | raw | 0.2326 | <0.0001 | 0.1881 | <0.0001 | 0.00790 (band 0.00551, out) | 0.05989 | 0.00790 / 0.05989 |
| S1 | 1281 | isotonic | 0.1944 | 0.0002 | 0.0779 | 0.1476 | 0.01086 (band 0.00452, out) | 0.05308 | 0.01170 / 0.05393 |
| S1 | 1281 | platt | 0.1968 | 0.0001 | 0.1574 | 0.0003 | 0.01126 (band 0.00552, out) | 0.05411 | 0.01126 / 0.05411 |
| S2 | 1437 | raw | 0.1295 | <0.0001 | 0.0910 | 0.0010 | 0.01600 (band 0.00505, out) | 0.04265 | 0.01600 / 0.04265 |
| S2 | 1437 | isotonic | 0.1578 | <0.0001 | 0.0782 | 0.0293 | 0.00717 (band 0.00451, out) | 0.04106 | 0.00778 / 0.04168 |
| S2 | 1437 | platt | 0.1637 | <0.0001 | 0.1286 | <0.0001 | 0.00713 (band 0.00527, out) | 0.04254 | 0.00713 / 0.04254 |
| S3 | 364 | raw | 0.2646 | 0.0014 | 0.2156 | 0.0021 | 0.01655 (band 0.01298, out) | 0.05282 | 0.01655 / 0.05282 |
| S3 | 364 | isotonic | 0.2757 | 0.0006 | 0.2316 | 0.0006 | 0.00926 (band 0.01157, in) | 0.04876 | 0.01090 / 0.05040 |
| S3 | 364 | platt | 0.2702 | 0.0005 | 0.2254 | 0.0005 | 0.01467 (band 0.01323, out) | 0.05259 | 0.01467 / 0.05259 |

**mag_7d** (h = 7, first recalibration 2018-07-05)
| window | n | forecast | BSS | DM p | LSS | DM p (log) | MCB (pooled CORP) | DSC | lib corp MCB / DSC |
|---|---|---|---|---|---|---|---|---|---|
| S1 | 1269 | raw | 0.2584 | 0.0005 | 0.4005 | 0.0091 | 0.00934 (band 0.00563, out) | 0.03632 | 0.00934 / 0.03632 |
| S1 | 1269 | isotonic | 0.1838 | 0.0113 | 0.1262 | 0.2836 | 0.02264 (band 0.00447, out) | 0.02728 | 0.02387 / 0.02851 |
| S1 | 1269 | platt | 0.1919 | 0.0070 | 0.3546 | 0.0178 | 0.01719 (band 0.00526, out) | 0.02425 | 0.01719 / 0.02425 |
| S2 | 1431 | raw | 0.2455 | <0.0001 | 0.3179 | 0.0185 | 0.00761 (band 0.00508, out) | 0.03618 | 0.00761 / 0.03618 |
| S2 | 1431 | isotonic | 0.2456 | <0.0001 | 0.3026 | 0.0238 | 0.00456 (band 0.00439, out) | 0.03313 | 0.00520 / 0.03378 |
| S2 | 1431 | platt | 0.2495 | <0.0001 | 0.3217 | 0.0171 | 0.00530 (band 0.00509, out) | 0.03503 | 0.00530 / 0.03503 |
| S3 | 358 | raw | 0.4059 | 0.0002 | 0.5703 | 0.0646 | 0.02125 (band 0.01383, out) | 0.05446 | 0.02125 / 0.05446 |
| S3 | 358 | isotonic | 0.4112 | 0.0002 | 0.5770 | 0.0623 | 0.01313 (band 0.01124, out) | 0.04826 | 0.01484 / 0.04996 |
| S3 | 358 | platt | 0.3986 | 0.0002 | 0.5679 | 0.0655 | 0.02249 (band 0.01346, out) | 0.05306 | 0.02249 / 0.05306 |

**mag_1d_cal** (h = 1, first recalibration 2018-06-29)
| window | n | forecast | BSS | DM p | LSS | DM p (log) | MCB (pooled CORP) | DSC | lib corp MCB / DSC |
|---|---|---|---|---|---|---|---|---|---|
| S1 | 1281 | raw | 0.2415 | <0.0001 | 0.1959 | <0.0001 | 0.00760 (band 0.00548, out) | 0.06186 | 0.00760 / 0.06186 |
| S1 | 1281 | isotonic | 0.1984 | 0.0001 | 0.0523 | 0.2551 | 0.01128 (band 0.00453, out) | 0.05452 | 0.01236 / 0.05559 |
| S1 | 1281 | platt | 0.2043 | <0.0001 | 0.1642 | 0.0002 | 0.01070 (band 0.00544, out) | 0.05545 | 0.01070 / 0.05545 |
| S2 | 1437 | raw | 0.2125 | <0.0001 | 0.1655 | <0.0001 | 0.01568 (band 0.00516, out) | 0.06359 | 0.01568 / 0.06359 |
| S2 | 1437 | isotonic | 0.2383 | <0.0001 | 0.1698 | <0.0001 | 0.00652 (band 0.00458, out) | 0.06103 | 0.00718 / 0.06170 |
| S2 | 1437 | platt | 0.2397 | <0.0001 | 0.1932 | <0.0001 | 0.00861 (band 0.00520, out) | 0.06349 | 0.00861 / 0.06349 |
| S3 | 364 | raw | 0.3455 | <0.0001 | 0.2884 | <0.0001 | 0.01312 (band 0.01286, out) | 0.07280 | 0.01312 / 0.07280 |
| S3 | 364 | isotonic | 0.3444 | <0.0001 | 0.2916 | <0.0001 | 0.00897 (band 0.01185, in) | 0.06835 | 0.01048 / 0.06987 |
| S3 | 364 | platt | 0.3465 | <0.0001 | 0.2929 | <0.0001 | 0.01213 (band 0.01309, in) | 0.07213 | 0.01213 / 0.07213 |

## B7.4 forecast_science-H2: distributional horse race by CRPS (F-DIST)

CRPS = 2 x mean pinball over 99 quantiles of the h-day log return; gain vs (a) = 1 - CRPS(arm)/CRPS(a); DM-HLN one-sided p vs (a); MCS 90% over 12 members; 80% coverage per tercile of the 1-day HAR sigma-hat; interval scores at 80% and 50%; PIT variance (1/12 = calibrated dispersion); Berkowitz LR p (h = 7: non-overlapping).

**h = 1, S1** (1460 origins; MCS keeps b, c, d, e, f, h, ii, iii, iv, v)
| arm | CRPS | gain vs a | DM p | cov80 | cov80 by tercile | IS80 | IS50 | PIT var | Berkowitz p |
|---|---|---|---|---|---|---|---|---|---|
| a | 0.021198 | n/a | n/a | 0.800 | 0.797, 0.809, 0.795 | 0.14661 | 0.09456 | 0.0839 | 0.2016 |
| b | 0.021092 | 0.0050 | 0.0511 | 0.805 | 0.756, 0.792, 0.867 | 0.14430 | 0.09416 | 0.0826 | 0.3005 |
| c | 0.021116 | 0.0039 | 0.0305 | 0.799 | 0.786, 0.809, 0.803 | 0.14472 | 0.09446 | 0.0839 | 0.0415 |
| d | 0.021040 | 0.0075 | 0.0254 | 0.727 | 0.706, 0.728, 0.745 | 0.14483 | 0.09388 | 0.0991 | <0.0001 |
| e | 0.021015 | 0.0086 | 0.0044 | 0.791 | 0.795, 0.782, 0.797 | 0.14299 | 0.09385 | 0.0877 | 0.0050 |
| f | 0.020982 | 0.0102 | <0.0001 | 0.790 | 0.764, 0.796, 0.811 | 0.14238 | 0.09375 | 0.0862 | 0.1129 |
| g | 0.021126 | 0.0034 | 0.1701 | 0.700 | 0.671, 0.710, 0.719 | 0.14714 | 0.09375 | 0.1008 | <0.0001 |
| h | 0.021133 | 0.0031 | 0.1769 | 0.814 | 0.807, 0.798, 0.838 | 0.14407 | 0.09438 | 0.0811 | 0.3702 |
| ii | 0.020984 | 0.0101 | <0.0001 | 0.792 | 0.772, 0.798, 0.805 | 0.14243 | 0.09376 | 0.0867 | 0.0922 |
| iii | 0.021066 | 0.0062 | 0.0048 | 0.800 | 0.780, 0.802, 0.817 | 0.14333 | 0.09410 | 0.0835 | 0.3109 |
| iv | 0.020982 | 0.0102 | <0.0001 | 0.790 | 0.764, 0.796, 0.811 | 0.14238 | 0.09375 | 0.0862 | 0.1129 |
| v | 0.021021 | 0.0083 | 0.0058 | 0.785 | 0.772, 0.786, 0.797 | 0.14406 | 0.09375 | 0.0870 | 0.0173 |

**h = 1, S2** (1437 origins; MCS keeps b, c, d, e, f, g, ii, iii, iv, v)
| arm | CRPS | gain vs a | DM p | cov80 | cov80 by tercile | IS80 | IS50 | PIT var | Berkowitz p |
|---|---|---|---|---|---|---|---|---|---|
| a | 0.014300 | n/a | n/a | 0.800 | 0.825, 0.764, 0.810 | 0.10058 | 0.06369 | 0.0838 | 0.2968 |
| b | 0.014134 | 0.0116 | <0.0001 | 0.801 | 0.779, 0.768, 0.856 | 0.09752 | 0.06308 | 0.0841 | 0.2346 |
| c | 0.014214 | 0.0060 | 0.0005 | 0.800 | 0.818, 0.756, 0.827 | 0.09916 | 0.06320 | 0.0840 | 0.0884 |
| d | 0.014159 | 0.0098 | 0.0001 | 0.784 | 0.820, 0.747, 0.785 | 0.09785 | 0.06318 | 0.0894 | 0.2597 |
| e | 0.014189 | 0.0078 | 0.0035 | 0.847 | 0.881, 0.810, 0.850 | 0.09881 | 0.06310 | 0.0765 | <0.0001 |
| f | 0.014144 | 0.0109 | <0.0001 | 0.814 | 0.831, 0.770, 0.841 | 0.09790 | 0.06301 | 0.0826 | 0.6444 |
| g | 0.014153 | 0.0102 | 0.0001 | 0.740 | 0.724, 0.701, 0.793 | 0.09807 | 0.06290 | 0.0946 | <0.0001 |
| h | 0.014284 | 0.0011 | 0.3754 | 0.805 | 0.825, 0.760, 0.831 | 0.09961 | 0.06375 | 0.0832 | 0.9401 |
| ii | 0.014144 | 0.0109 | <0.0001 | 0.813 | 0.827, 0.770, 0.841 | 0.09794 | 0.06299 | 0.0830 | 0.7126 |
| iii | 0.014134 | 0.0116 | <0.0001 | 0.814 | 0.825, 0.772, 0.846 | 0.09781 | 0.06297 | 0.0820 | 0.7555 |
| iv | 0.014144 | 0.0109 | <0.0001 | 0.814 | 0.831, 0.770, 0.841 | 0.09790 | 0.06301 | 0.0826 | 0.6435 |
| v | 0.014173 | 0.0089 | <0.0001 | 0.805 | 0.802, 0.777, 0.837 | 0.09840 | 0.06310 | 0.0840 | 0.3726 |

**h = 1, S3** (364 origins; MCS keeps a, b, c, d, e, f, g, h, ii, iii, iv, v)
| arm | CRPS | gain vs a | DM p | cov80 | cov80 by tercile | IS80 | IS50 | PIT var | Berkowitz p |
|---|---|---|---|---|---|---|---|---|---|
| a | 0.012703 | n/a | n/a | 0.813 | 0.826, 0.802, 0.811 | 0.09023 | 0.05630 | 0.0810 | 0.0904 |
| b | 0.012513 | 0.0149 | 0.0132 | 0.808 | 0.744, 0.802, 0.877 | 0.08633 | 0.05563 | 0.0815 | 0.3130 |
| c | 0.012653 | 0.0039 | 0.0925 | 0.802 | 0.835, 0.793, 0.779 | 0.08856 | 0.05614 | 0.0807 | 0.0730 |
| d | 0.012629 | 0.0058 | 0.1216 | 0.810 | 0.826, 0.810, 0.795 | 0.08775 | 0.05615 | 0.0836 | 0.1004 |
| e | 0.012673 | 0.0023 | 0.3247 | 0.854 | 0.893, 0.826, 0.844 | 0.08930 | 0.05624 | 0.0722 | 0.0062 |
| f | 0.012587 | 0.0091 | 0.0045 | 0.816 | 0.826, 0.810, 0.811 | 0.08753 | 0.05586 | 0.0790 | 0.2199 |
| g | 0.012598 | 0.0083 | 0.0746 | 0.772 | 0.719, 0.769, 0.828 | 0.08693 | 0.05600 | 0.0908 | <0.0001 |
| h | 0.012631 | 0.0056 | 0.1524 | 0.799 | 0.802, 0.810, 0.787 | 0.08694 | 0.05612 | 0.0799 | 0.0114 |
| ii | 0.012584 | 0.0094 | 0.0042 | 0.816 | 0.818, 0.810, 0.820 | 0.08742 | 0.05584 | 0.0794 | 0.2213 |
| iii | 0.012550 | 0.0120 | 0.0033 | 0.819 | 0.802, 0.810, 0.844 | 0.08695 | 0.05570 | 0.0795 | 0.3359 |
| iv | 0.012587 | 0.0091 | 0.0045 | 0.816 | 0.826, 0.810, 0.811 | 0.08753 | 0.05586 | 0.0790 | 0.2197 |
| v | 0.012548 | 0.0121 | 0.0293 | 0.797 | 0.760, 0.802, 0.828 | 0.08653 | 0.05592 | 0.0832 | 0.1624 |

Combiner rule, h = 1, f: best S1 member e, median S2 member e; S2 one-sided 95% upper bound of mean CRPS difference 0.000002 vs margin 0.000142 (met, p 0.0005); vs the median member: gain 0.0031, DM p 0.0164.
Combiner rule, h = 1, iii: best S1 member e, median S2 member e; S2 one-sided 95% upper bound of mean CRPS difference -0.000005 vs margin 0.000142 (met, p 0.0005); vs the median member: gain 0.0039, DM p 0.0141.

PBO (CSCV, the 11 counted arms, 2897 origins), h = 1: 0.347. BLP fits: 38; last a = 0.987, b = 1.001.

**h = 7, S1** (1454 origins; MCS keeps d, e, f, g, ii, iv, v)
| arm | CRPS | gain vs a | DM p | cov80 | cov80 by tercile | IS80 | IS50 | PIT var | Berkowitz p |
|---|---|---|---|---|---|---|---|---|---|
| a | 0.061356 | n/a | n/a | 0.792 | 0.718, 0.820, 0.837 | 0.42775 | 0.27210 | 0.0827 | 0.0549 |
| b | 0.061518 | -0.0026 | 0.6810 | 0.801 | 0.724, 0.816, 0.862 | 0.42458 | 0.27386 | 0.0803 | 0.1263 |
| c | 0.061558 | -0.0033 | 0.6408 | 0.787 | 0.697, 0.824, 0.841 | 0.42817 | 0.27179 | 0.0846 | 0.0072 |
| d | 0.059164 | 0.0357 | 0.0039 | 0.752 | 0.718, 0.773, 0.767 | 0.40116 | 0.26339 | 0.0932 | 0.0009 |
| e | 0.060252 | 0.0180 | 0.0426 | 0.811 | 0.777, 0.835, 0.821 | 0.41092 | 0.27028 | 0.0821 | 0.0909 |
| f | 0.060213 | 0.0186 | 0.0002 | 0.792 | 0.722, 0.816, 0.839 | 0.41215 | 0.26819 | 0.0829 | 0.0917 |
| g | 0.059687 | 0.0272 | 0.0038 | 0.723 | 0.647, 0.723, 0.798 | 0.41186 | 0.26485 | 0.0965 | <0.0001 |
| h | 0.063198 | -0.0300 | 0.9754 | 0.779 | 0.738, 0.816, 0.781 | 0.43544 | 0.28126 | 0.0832 | 0.0192 |
| ii | 0.060152 | 0.0196 | 0.0002 | 0.794 | 0.728, 0.818, 0.837 | 0.41119 | 0.26809 | 0.0832 | 0.1608 |
| iii | 0.062032 | -0.0110 | 0.8853 | 0.811 | 0.734, 0.849, 0.849 | 0.43344 | 0.27564 | 0.0795 | 0.1020 |
| iv | 0.060219 | 0.0185 | 0.0002 | 0.792 | 0.722, 0.816, 0.839 | 0.41218 | 0.26821 | 0.0829 | 0.0915 |
| v | 0.059988 | 0.0223 | 0.0198 | 0.766 | 0.713, 0.783, 0.802 | 0.41086 | 0.26694 | 0.0883 | 0.0361 |

**h = 7, S2** (1431 origins; MCS keeps b, c, d, e, f, g, h, ii, iii, iv, v)
| arm | CRPS | gain vs a | DM p | cov80 | cov80 by tercile | IS80 | IS50 | PIT var | Berkowitz p |
|---|---|---|---|---|---|---|---|---|---|
| a | 0.040295 | n/a | n/a | 0.800 | 0.759, 0.797, 0.845 | 0.28547 | 0.17957 | 0.0848 | 0.2907 |
| b | 0.039819 | 0.0118 | 0.0035 | 0.800 | 0.732, 0.801, 0.868 | 0.27609 | 0.17776 | 0.0841 | 0.0406 |
| c | 0.039760 | 0.0133 | 0.0664 | 0.783 | 0.734, 0.780, 0.836 | 0.28033 | 0.17688 | 0.0862 | 0.1804 |
| d | 0.039309 | 0.0245 | 0.0073 | 0.855 | 0.851, 0.849, 0.864 | 0.26953 | 0.17561 | 0.0764 | 0.1949 |
| e | 0.039916 | 0.0094 | 0.2309 | 0.880 | 0.872, 0.868, 0.899 | 0.27870 | 0.17803 | 0.0695 | 0.0026 |
| f | 0.039505 | 0.0196 | 0.0004 | 0.830 | 0.805, 0.820, 0.866 | 0.27368 | 0.17649 | 0.0786 | 0.8424 |
| g | 0.039274 | 0.0253 | 0.0002 | 0.778 | 0.721, 0.776, 0.839 | 0.27048 | 0.17517 | 0.0857 | 0.0009 |
| h | 0.041000 | -0.0175 | 0.8007 | 0.780 | 0.751, 0.769, 0.820 | 0.28272 | 0.18430 | 0.0873 | 0.1158 |
| ii | 0.039515 | 0.0194 | 0.0004 | 0.823 | 0.788, 0.818, 0.862 | 0.27391 | 0.17649 | 0.0792 | 0.7554 |
| iii | 0.039549 | 0.0185 | 0.0004 | 0.837 | 0.799, 0.830, 0.883 | 0.27451 | 0.17659 | 0.0777 | 0.7610 |
| iv | 0.039505 | 0.0196 | 0.0004 | 0.830 | 0.805, 0.820, 0.866 | 0.27367 | 0.17649 | 0.0786 | 0.8412 |
| v | 0.039542 | 0.0187 | 0.0146 | 0.824 | 0.774, 0.830, 0.868 | 0.27556 | 0.17607 | 0.0808 | 0.9001 |

**h = 7, S3** (358 origins; MCS keeps a, b, c, d, e, f, g, h, ii, iii, iv, v)
| arm | CRPS | gain vs a | DM p | cov80 | cov80 by tercile | IS80 | IS50 | PIT var | Berkowitz p |
|---|---|---|---|---|---|---|---|---|---|
| a | 0.037608 | n/a | n/a | 0.799 | 0.807, 0.723, 0.867 | 0.27922 | 0.16470 | 0.0830 | 0.0563 |
| b | 0.037015 | 0.0158 | 0.0183 | 0.816 | 0.815, 0.739, 0.892 | 0.26878 | 0.16186 | 0.0825 | 0.0386 |
| c | 0.037311 | 0.0079 | 0.2889 | 0.816 | 0.815, 0.739, 0.892 | 0.27735 | 0.16435 | 0.0815 | 0.1410 |
| d | 0.037813 | -0.0054 | 0.6171 | 0.841 | 0.857, 0.782, 0.883 | 0.28038 | 0.16550 | 0.0714 | 0.1439 |
| e | 0.038080 | -0.0125 | 0.7436 | 0.841 | 0.857, 0.782, 0.883 | 0.28534 | 0.16679 | 0.0678 | 0.1045 |
| f | 0.037350 | 0.0069 | 0.1949 | 0.835 | 0.840, 0.773, 0.892 | 0.27607 | 0.16375 | 0.0759 | 0.3114 |
| g | 0.037668 | -0.0016 | 0.5437 | 0.791 | 0.798, 0.697, 0.875 | 0.27327 | 0.16546 | 0.0808 | 0.0152 |
| h | 0.037226 | 0.0102 | 0.3576 | 0.774 | 0.815, 0.739, 0.767 | 0.26865 | 0.16490 | 0.0858 | 0.0216 |
| ii | 0.037302 | 0.0082 | 0.1484 | 0.835 | 0.840, 0.773, 0.892 | 0.27549 | 0.16344 | 0.0767 | 0.2971 |
| iii | 0.037077 | 0.0141 | 0.0430 | 0.832 | 0.840, 0.773, 0.883 | 0.27246 | 0.16250 | 0.0776 | 0.3690 |
| iv | 0.037350 | 0.0069 | 0.1956 | 0.835 | 0.840, 0.773, 0.892 | 0.27608 | 0.16375 | 0.0759 | 0.3115 |
| v | 0.038092 | -0.0128 | 0.8591 | 0.807 | 0.815, 0.731, 0.875 | 0.28031 | 0.16707 | 0.0832 | 0.0328 |

Combiner rule, h = 7, f: best S1 member d, median S2 member b; S2 one-sided 95% upper bound of mean CRPS difference 0.000564 vs margin 0.000393 (not met, p 0.1776); vs the median member: gain 0.0079, DM p 0.0514.
Combiner rule, h = 7, iii: best S1 member d, median S2 member b; S2 one-sided 95% upper bound of mean CRPS difference 0.000668 vs margin 0.000393 (not met, p 0.2668); vs the median member: gain 0.0068, DM p 0.0476.

PBO (CSCV, the 11 counted arms, 2885 origins), h = 7: 0.082. BLP fits: 38; last a = 0.997, b = 1.039.

Pre-registered predictions (graded, not passes):

| prediction | h | window | grade |
|---|---|---|---|
| (g) or (b) beat the conformal-only arms (e, h) on IS80 | 1 | S1 | wrong |
| (g) or (b) beat the conformal-only arms (e, h) on IS50 | 1 | S1 | correct |
| (ii) beats (i) on CRPS only where the median member is too narrow (median PIT var 0.0839, too narrow: yes; ii better: no) | 1 | S1 | disagrees |
| (g) or (b) beat the conformal-only arms (e, h) on IS80 | 1 | S2 | correct |
| (g) or (b) beat the conformal-only arms (e, h) on IS50 | 1 | S2 | correct |
| (ii) beats (i) on CRPS only where the median member is too narrow (median PIT var 0.0840, too narrow: yes; ii better: yes) | 1 | S2 | agrees |
| (g) or (b) beat the conformal-only arms (e, h) on IS80 | 7 | S1 | wrong |
| (g) or (b) beat the conformal-only arms (e, h) on IS50 | 7 | S1 | correct |
| (ii) beats (i) on CRPS only where the median member is too narrow (median PIT var 0.0827, too narrow: no; ii better: yes) | 7 | S1 | disagrees |
| (g) or (b) beat the conformal-only arms (e, h) on IS80 | 7 | S2 | correct |
| (g) or (b) beat the conformal-only arms (e, h) on IS50 | 7 | S2 | correct |
| (ii) beats (i) on CRPS only where the median member is too narrow (median PIT var 0.0841, too narrow: yes; ii better: no) | 7 | S2 | disagrees |

## B7.5 forecast_science-H4: conformal PID control of band misses (F-DIST)

PID settings (fixed before the run): eta 0.01425, K_I 10.0, C_sat 73.16 (1 h; T = 93006); 1 d: C_sat 52.76 (T = 3876).

**1h** (scorecaster coefficients at the end: 0.779, -0.123, 0.176, 0.084, 0.047, -0.091)
| window | band | n | coverage | cov 90% CI | P(miss|miss) | 90% CI | LR_ind p | LR_cc p | IS | IS vs R53 | IS NI 1% | coverage by tercile |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | r53 | 34737 | 0.7997 | [0.7888, 0.8106] | 0.2524 | [0.244, 0.261] | <0.0001 | <0.0001 | 0.02749 | n/a |  | 0.769, 0.806, 0.824 |
| S1 | terc | 34737 | 0.7988 | [0.7838, 0.8138] | 0.2516 | [0.243, 0.260] | <0.0001 | <0.0001 | 0.02748 | -0.0003 | met | 0.789, 0.800, 0.807 |
| S1 | aci | 34737 | 0.8001 | [0.7983, 0.8018] | 0.2479 | [0.239, 0.257] | <0.0001 | <0.0001 | 0.02747 | -0.0005 | met | 0.759, 0.803, 0.837 |
| S1 | pid | 34737 | 0.8003 | [0.7983, 0.8023] | 0.2136 | [0.206, 0.222] | 0.0013 | 0.0057 | 0.02731 | -0.0066 | met | 0.763, 0.805, 0.833 |
| S2 | r53 | 34512 | 0.7995 | [0.7914, 0.8075] | 0.2857 | [0.277, 0.295] | <0.0001 | <0.0001 | 0.01848 | n/a |  | 0.766, 0.796, 0.836 |
| S2 | terc | 34512 | 0.8005 | [0.7874, 0.8137] | 0.2843 | [0.275, 0.293] | <0.0001 | <0.0001 | 0.01843 | -0.0027 | met | 0.790, 0.801, 0.811 |
| S2 | aci | 34512 | 0.8002 | [0.7990, 0.8013] | 0.2836 | [0.275, 0.293] | <0.0001 | <0.0001 | 0.01852 | 0.0017 | met | 0.760, 0.800, 0.841 |
| S2 | pid | 34512 | 0.8002 | [0.7990, 0.8015] | 0.2379 | [0.229, 0.246] | <0.0001 | <0.0001 | 0.01830 | -0.0100 | met | 0.759, 0.803, 0.839 |
| S3 | r53 | 8760 | 0.8049 | [0.7978, 0.8120] | 0.2774 | [0.260, 0.296] | <0.0001 | <0.0001 | 0.01632 | n/a |  | 0.767, 0.810, 0.838 |
| S3 | terc | 8760 | 0.8015 | [0.7887, 0.8142] | 0.2904 | [0.272, 0.309] | <0.0001 | <0.0001 | 0.01627 | -0.0029 | met | 0.799, 0.803, 0.803 |
| S3 | aci | 8760 | 0.7994 | [0.7952, 0.8037] | 0.2777 | [0.260, 0.296] | <0.0001 | <0.0001 | 0.01633 | 0.0010 | met | 0.755, 0.801, 0.842 |
| S3 | pid | 8760 | 0.7994 | [0.7950, 0.8038] | 0.2334 | [0.217, 0.251] | 0.0002 | 0.0008 | 0.01615 | -0.0105 | met | 0.755, 0.805, 0.839 |

**4h** (scorecaster coefficients at the end: 0.900, -0.199, 0.099, -0.006, -0.013, -0.111)
| window | band | n | coverage | cov 90% CI | P(miss|miss) | 90% CI | LR_ind p | LR_cc p | IS | IS vs R53 | IS NI 1% | coverage by tercile |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | r53 | 8682 | 0.7911 | [0.7775, 0.8046] | 0.2282 | [0.212, 0.245] | 0.0244 | 0.0093 | 0.05722 | n/a |  | 0.742, 0.799, 0.832 |
| S1 | terc | 8682 | 0.7923 | [0.7676, 0.8171] | 0.2429 | [0.226, 0.260] | <0.0001 | <0.0001 | 0.05708 | -0.0025 | met | 0.774, 0.802, 0.801 |
| S1 | aci | 8682 | 0.7939 | [0.7887, 0.7991] | 0.2281 | [0.212, 0.245] | 0.0106 | 0.0142 | 0.05776 | 0.0094 | not met | 0.726, 0.803, 0.853 |
| S1 | pid | 8682 | 0.7954 | [0.7896, 0.8013] | 0.2190 | [0.203, 0.236] | 0.0926 | 0.1387 | 0.05689 | -0.0057 | met | 0.734, 0.804, 0.848 |
| S2 | r53 | 8628 | 0.7949 | [0.7865, 0.8032] | 0.2316 | [0.215, 0.249] | 0.0022 | 0.0046 | 0.03841 | n/a |  | 0.743, 0.795, 0.847 |
| S2 | terc | 8628 | 0.7965 | [0.7814, 0.8116] | 0.2380 | [0.221, 0.255] | <0.0001 | 0.0003 | 0.03812 | -0.0073 | met | 0.783, 0.797, 0.809 |
| S2 | aci | 8628 | 0.7975 | [0.7932, 0.8018] | 0.2267 | [0.210, 0.244] | 0.0053 | 0.0175 | 0.03880 | 0.0102 | not met | 0.735, 0.798, 0.859 |
| S2 | pid | 8628 | 0.7982 | [0.7933, 0.8031] | 0.2091 | [0.193, 0.226] | 0.3993 | 0.6435 | 0.03826 | -0.0037 | met | 0.742, 0.800, 0.852 |
| S3 | r53 | 2190 | 0.8018 | [0.7903, 0.8134] | 0.2166 | [0.184, 0.252] | 0.2889 | 0.5570 | 0.03381 | n/a |  | 0.733, 0.810, 0.863 |
| S3 | terc | 2190 | 0.8005 | [0.7804, 0.8206] | 0.2105 | [0.179, 0.245] | 0.5264 | 0.8170 | 0.03351 | -0.0089 | met | 0.786, 0.800, 0.815 |
| S3 | aci | 2190 | 0.8041 | [0.7934, 0.8148] | 0.2145 | [0.182, 0.250] | 0.2865 | 0.5046 | 0.03425 | 0.0130 | not met | 0.722, 0.818, 0.873 |
| S3 | pid | 2190 | 0.8064 | [0.7960, 0.8168] | 0.1887 | [0.158, 0.223] | 0.7704 | 0.7229 | 0.03380 | -0.0005 | met | 0.722, 0.829, 0.868 |

**1d** (scorecaster coefficients at the end: 1.266, -0.371, -0.058, -0.176, -0.094, -0.315)
| window | band | n | coverage | cov 90% CI | P(miss|miss) | 90% CI | LR_ind p | LR_cc p | IS | IS vs R53 | IS NI 1% | coverage by tercile |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | r53 | 1447 | 0.8017 | [0.7837, 0.8196] | 0.1603 | [0.126, 0.200] | 0.0645 | 0.1787 | 0.15392 | n/a |  | 0.699, 0.805, 0.901 |
| S1 | terc | 1447 | 0.8065 | [0.7814, 0.8316] | 0.1679 | [0.132, 0.209] | 0.2178 | 0.3860 | 0.14975 | -0.0271 | met | 0.778, 0.817, 0.824 |
| S1 | aci | 1447 | 0.7996 | [0.7828, 0.8164] | 0.1724 | [0.137, 0.213] | 0.1746 | 0.3977 | 0.15511 | 0.0077 | not met | 0.691, 0.813, 0.894 |
| S1 | pid | 1447 | 0.8030 | [0.7846, 0.8215] | 0.1649 | [0.130, 0.205] | 0.1211 | 0.2884 | 0.14651 | -0.0482 | met | 0.726, 0.824, 0.859 |
| S2 | r53 | 1438 | 0.8060 | [0.7924, 0.8195] | 0.1864 | [0.149, 0.229] | 0.7135 | 0.7950 | 0.10210 | n/a |  | 0.697, 0.841, 0.879 |
| S2 | terc | 1438 | 0.8004 | [0.7756, 0.8252] | 0.2125 | [0.173, 0.256] | 0.5460 | 0.8327 | 0.09987 | -0.0218 | met | 0.768, 0.823, 0.810 |
| S2 | aci | 1438 | 0.8053 | [0.7928, 0.8178] | 0.1893 | [0.152, 0.232] | 0.7928 | 0.8514 | 0.10251 | 0.0040 | met | 0.693, 0.841, 0.881 |
| S2 | pid | 1438 | 0.8067 | [0.7876, 0.8257] | 0.2194 | [0.179, 0.264] | 0.2279 | 0.3950 | 0.09868 | -0.0335 | met | 0.716, 0.846, 0.858 |
| S3 | r53 | 365 | 0.8055 | [0.7797, 0.8313] | 0.1972 | [0.123, 0.291] | 0.9598 | 0.9649 | 0.08948 | n/a |  | 0.697, 0.810, 0.910 |
| S3 | terc | 365 | 0.7836 | [0.7465, 0.8206] | 0.2025 | [0.131, 0.291] | 0.7222 | 0.6940 | 0.08793 | -0.0174 | met | 0.754, 0.769, 0.828 |
| S3 | aci | 365 | 0.7973 | [0.7660, 0.8286] | 0.1892 | [0.118, 0.280] | 0.7338 | 0.9358 | 0.08952 | 0.0004 | met | 0.705, 0.802, 0.885 |
| S3 | pid | 365 | 0.7918 | [0.7536, 0.8299] | 0.2632 | [0.182, 0.359] | 0.1991 | 0.4063 | 0.08959 | 0.0012 | not met | 0.713, 0.810, 0.852 |

Power of LR_ind against P(miss after miss) = 30% (L.11): B7.5-LRind-1h: 1.000; B7.5-LRind-4h: 1.000; B7.5-LRind-1d: 0.993.

**Fix round 2 re-evaluation (D-B7-14..16).** The bands were recomputed with the registered code path and reproduce the registered numbers exactly (asserted: n, coverage, P(m|m), LR_ind p and mean IS of every band, window and horizon).

*Common-origin rule (D-B7-15).* The registered evaluation scores an origin only where all four bands (R53, tercile, ACI, PID) exist. The tercile band needs 500 pool samples in the origin's volatility tercile, which drops origins at the start of S1: 1h: 327 S1 origins (2018-03-01..2018-04-16); 4h: 84 S1 origins (2018-03-01..2018-04-17); 1d: 14 S1 origins (2018-03-02..2018-04-17); S2: 0, 0, 0; S3: 0, 0, 0. Each band on its own origins (R53, ACI and PID where those three exist; the tercile band where it and R53 exist; 4 h at the registered phase):

| band | window | forecast | n | coverage [90% CI] | P(m|m) [CP 90% upper] | LR_ind p | IS vs R53 | PID rule in the window |
|---|---|---|---|---|---|---|---|---|
| 1h | S1 | r53 | 35064 | 0.7997 [0.7888, 0.8105] | 0.2517 [0.260] | <0.0001 | n/a |  |
| 1h | S1 | aci | 35064 | 0.8000 [0.7983, 0.8017] | 0.2475 [0.256] | <0.0001 | -0.0006 |  |
| 1h | S1 | pid | 35064 | 0.8002 [0.7983, 0.8021] | 0.2132 [0.221] | 0.0018 | -0.0066 | fails lr_ind_p_gt_05 |
| 1h | S1 | terc | 34737 | 0.7988 [0.7838, 0.8138] | 0.2516 [0.260] | <0.0001 | -0.0003 |  |
| 1h | S2 | r53 | 34512 | 0.7995 [0.7914, 0.8075] | 0.2857 [0.295] | <0.0001 | n/a |  |
| 1h | S2 | aci | 34512 | 0.8002 [0.7990, 0.8013] | 0.2836 [0.293] | <0.0001 | 0.0017 |  |
| 1h | S2 | pid | 34512 | 0.8002 [0.7990, 0.8015] | 0.2379 [0.246] | <0.0001 | -0.0100 | fails pmm_le_22, lr_ind_p_gt_05 |
| 1h | S2 | terc | 34512 | 0.8005 [0.7874, 0.8137] | 0.2843 [0.293] | <0.0001 | -0.0027 |  |
| 1h | S3 | r53 | 8760 | 0.8049 [0.7978, 0.8120] | 0.2774 [0.296] | <0.0001 | n/a |  |
| 1h | S3 | aci | 8760 | 0.7994 [0.7952, 0.8037] | 0.2777 [0.296] | <0.0001 | 0.0010 |  |
| 1h | S3 | pid | 8760 | 0.7994 [0.7950, 0.8038] | 0.2334 [0.251] | 0.0002 | -0.0105 | fails pmm_le_22, pmm_ci_hi_le_25, lr_ind_p_gt_05 |
| 1h | S3 | terc | 8760 | 0.8015 [0.7887, 0.8142] | 0.2904 [0.309] | <0.0001 | -0.0029 |  |
| 4h | S1 | r53 | 8766 | 0.7901 [0.7768, 0.8034] | 0.2277 [0.244] | 0.0364 | n/a |  |
| 4h | S1 | aci | 8766 | 0.7935 [0.7888, 0.7983] | 0.2276 [0.244] | 0.0135 | 0.0091 |  |
| 4h | S1 | pid | 8766 | 0.7950 [0.7896, 0.8004] | 0.2187 [0.235] | 0.1093 | -0.0057 | met |
| 4h | S1 | terc | 8682 | 0.7923 [0.7676, 0.8171] | 0.2429 [0.260] | <0.0001 | -0.0025 |  |
| 4h | S2 | r53 | 8628 | 0.7949 [0.7865, 0.8032] | 0.2316 [0.249] | 0.0022 | n/a |  |
| 4h | S2 | aci | 8628 | 0.7975 [0.7932, 0.8018] | 0.2267 [0.244] | 0.0053 | 0.0102 |  |
| 4h | S2 | pid | 8628 | 0.7982 [0.7933, 0.8031] | 0.2091 [0.226] | 0.3993 | -0.0037 | met |
| 4h | S2 | terc | 8628 | 0.7965 [0.7814, 0.8116] | 0.2380 [0.255] | <0.0001 | -0.0073 |  |
| 4h | S3 | r53 | 2190 | 0.8018 [0.7903, 0.8134] | 0.2166 [0.252] | 0.2889 | n/a |  |
| 4h | S3 | aci | 2190 | 0.8041 [0.7934, 0.8148] | 0.2145 [0.250] | 0.2865 | 0.0130 |  |
| 4h | S3 | pid | 2190 | 0.8064 [0.7960, 0.8168] | 0.1887 [0.223] | 0.7704 | -0.0005 | met |
| 4h | S3 | terc | 2190 | 0.8005 [0.7804, 0.8206] | 0.2105 [0.245] | 0.5264 | -0.0089 |  |
| 1d | S1 | r53 | 1461 | 0.8001 [0.7824, 0.8178] | 0.1610 [0.201] | 0.0571 | n/a |  |
| 1d | S1 | aci | 1461 | 0.7981 [0.7818, 0.8143] | 0.1729 [0.213] | 0.1564 | 0.0075 |  |
| 1d | S1 | pid | 1461 | 0.8015 [0.7836, 0.8194] | 0.1655 [0.206] | 0.1082 | -0.0478 | met |
| 1d | S1 | terc | 1447 | 0.8065 [0.7814, 0.8316] | 0.1679 [0.209] | 0.2178 | -0.0271 |  |
| 1d | S2 | r53 | 1438 | 0.8060 [0.7924, 0.8195] | 0.1864 [0.229] | 0.7135 | n/a |  |
| 1d | S2 | aci | 1438 | 0.8053 [0.7928, 0.8178] | 0.1893 [0.232] | 0.7928 | 0.0040 |  |
| 1d | S2 | pid | 1438 | 0.8067 [0.7876, 0.8257] | 0.2194 [0.264] | 0.2279 | -0.0335 | fails pmm_ci_hi_le_25, cov_ci_in_78_82 |
| 1d | S2 | terc | 1438 | 0.8004 [0.7756, 0.8252] | 0.2125 [0.256] | 0.5460 | -0.0218 |  |
| 1d | S3 | r53 | 365 | 0.8055 [0.7797, 0.8313] | 0.1972 [0.291] | 0.9598 | n/a |  |
| 1d | S3 | aci | 365 | 0.7973 [0.7660, 0.8286] | 0.1892 [0.280] | 0.7338 | 0.0004 |  |
| 1d | S3 | pid | 365 | 0.7918 [0.7536, 0.8299] | 0.2632 [0.359] | 0.1991 | 0.0012 | fails pmm_le_22, pmm_ci_hi_le_25, cov_ci_in_78_82, is_noninferior_1pct |
| 1d | S3 | terc | 365 | 0.7836 [0.7465, 0.8206] | 0.2025 [0.291] | 0.7222 | -0.0174 |  |

No verdict changes on own origins (the PID rows decide as in the registered evaluation).

*The 4-hour band at every phase and pooled (D-B7-14).* The registered evaluation (fixed in the code before the run, not in PREREG) scores the 4-hour band on the non-overlapping origins at 00, 04, ..., 20 UTC. The three other phases (01, 05, ..., 21; 02, 06, ..., 22; 03, 07, ..., 23 UTC) are equally valid non-overlapping subsamples of the same forecasts. Pooled = every hourly origin, the Markov counts summed over the four phase chains (lag 4 h); the chains overlap, so the pooled CP bound and LR_ind p are approximate (too small), while coverage and IS use the fixed-b HAC over all origins. Common origins as registered.

| window | phase | band | n | coverage [90% CI] | P(m|m) [CP 90% upper] | LR_ind p | IS vs R53 | IS NI 1% | PID rule (S3: descriptive) | family p |
|---|---|---|---|---|---|---|---|---|---|---|
| S1 | 00 UTC (registered) | r53 | 8682 | 0.7911 [0.7775, 0.8046] | 0.2282 [0.245] | 0.0244 | n/a |  |  |  |
| S1 | 00 UTC (registered) | pid | 8682 | 0.7954 [0.7896, 0.8013] | 0.2190 [0.236] | 0.0926 | -0.0057 | met | met | 0.0012 |
| S1 | 01 UTC | r53 | 8681 | 0.7975 [0.7843, 0.8107] | 0.2077 [0.224] | 0.5441 | n/a |  |  |  |
| S1 | 01 UTC | pid | 8681 | 0.7993 [0.7950, 0.8037] | 0.2028 [0.219] | 0.8100 | -0.0036 | met | met | 0.0005 |
| S1 | 02 UTC | r53 | 8682 | 0.8023 [0.7903, 0.8144] | 0.2092 [0.226] | 0.1828 | n/a |  |  |  |
| S1 | 02 UTC | pid | 8682 | 0.8050 [0.8007, 0.8093] | 0.2014 [0.218] | 0.4606 | -0.0010 | met | met | 0.0018 |
| S1 | 03 UTC | r53 | 8686 | 0.8032 [0.7926, 0.8139] | 0.2001 [0.217] | 0.6987 | n/a |  |  |  |
| S1 | 03 UTC | pid | 8686 | 0.8046 [0.7986, 0.8107] | 0.1850 [0.201] | 0.2277 | -0.0019 | met | met | 0.0005 |
| S1 | pooled (lag 4 h) | r53 | 34731 | 0.7985 [0.7870, 0.8101] | 0.2115 [0.220] | 0.0194 | n/a |  |  |  |
| S1 | pooled (lag 4 h) | pid | 34731 | 0.8011 [0.7981, 0.8041] | 0.2023 [0.210] | 0.4385 | -0.0030 | met | met | 0.0005 |
| S2 | 00 UTC (registered) | r53 | 8628 | 0.7949 [0.7865, 0.8032] | 0.2316 [0.249] | 0.0022 | n/a |  |  |  |
| S2 | 00 UTC (registered) | pid | 8628 | 0.7982 [0.7933, 0.8031] | 0.2091 [0.226] | 0.3993 | -0.0037 | met | met | 0.0005 |
| S2 | 01 UTC | r53 | 8627 | 0.8010 [0.7930, 0.8089] | 0.2586 [0.277] | <0.0001 | n/a |  |  |  |
| S2 | 01 UTC | pid | 8627 | 0.8014 [0.7976, 0.8053] | 0.2341 [0.252] | <0.0001 | -0.0032 | met | fails pmm_le_22, pmm_ci_hi_le_25, lr_ind_p_gt_05 | 0.0670 |
| S2 | 02 UTC | r53 | 8627 | 0.8012 [0.7936, 0.8088] | 0.2426 [0.260] | <0.0001 | n/a |  |  |  |
| S2 | 02 UTC | pid | 8627 | 0.8031 [0.7988, 0.8073] | 0.2207 [0.238] | 0.0066 | -0.0019 | met | fails pmm_le_22, lr_ind_p_gt_05 | 0.0026 |
| S2 | 03 UTC | r53 | 8627 | 0.8002 [0.7894, 0.8109] | 0.2448 [0.262] | <0.0001 | n/a |  |  |  |
| S2 | 03 UTC | pid | 8627 | 0.7980 [0.7925, 0.8034] | 0.2306 [0.248] | 0.0010 | -0.0017 | met | fails pmm_le_22, lr_ind_p_gt_05 | 0.0321 |
| S2 | pooled (lag 4 h) | r53 | 34509 | 0.7993 [0.7920, 0.8066] | 0.2443 [0.253] | <0.0001 | n/a |  |  |  |
| S2 | pooled (lag 4 h) | pid | 34509 | 0.8002 [0.7985, 0.8018] | 0.2236 [0.232] | <0.0001 | -0.0027 | met | fails pmm_le_22, lr_ind_p_gt_05 | 0.0005 |
| S3 | 00 UTC (registered) | r53 | 2190 | 0.8018 [0.7903, 0.8134] | 0.2166 [0.252] | 0.2889 | n/a |  |  |  |
| S3 | 00 UTC (registered) | pid | 2190 | 0.8064 [0.7960, 0.8168] | 0.1887 [0.223] | 0.7704 | -0.0005 | met | met | 0.0167 |
| S3 | 01 UTC | r53 | 2189 | 0.8045 [0.7936, 0.8153] | 0.2319 [0.268] | 0.0384 | n/a |  |  |  |
| S3 | 01 UTC | pid | 2189 | 0.8040 [0.7926, 0.8155] | 0.2313 [0.267] | 0.0439 | -0.0024 | met | fails pmm_le_22, pmm_ci_hi_le_25, lr_ind_p_gt_05 | 0.2020 |
| S3 | 02 UTC | r53 | 2189 | 0.7944 [0.7830, 0.8059] | 0.2422 [0.278] | 0.0339 | n/a |  |  |  |
| S3 | 02 UTC | pid | 2189 | 0.7908 [0.7790, 0.8025] | 0.2358 [0.271] | 0.1211 | 0.0002 | met | fails pmm_le_22, pmm_ci_hi_le_25, cov_ci_in_78_82 | 0.2604 |
| S3 | 03 UTC | r53 | 2189 | 0.7935 [0.7851, 0.8019] | 0.2367 [0.272] | 0.0792 | n/a |  |  |  |
| S3 | 03 UTC | pid | 2189 | 0.7926 [0.7830, 0.8022] | 0.2247 [0.259] | 0.3142 | -0.0005 | met | fails pmm_le_22, pmm_ci_hi_le_25 | 0.1158 |
| S3 | pooled (lag 4 h) | r53 | 8757 | 0.7986 [0.7933, 0.8039] | 0.2320 [0.249] | 0.0004 | n/a |  |  |  |
| S3 | pooled (lag 4 h) | pid | 8757 | 0.7984 [0.7937, 0.8032] | 0.2205 [0.237] | 0.0283 | -0.0008 | met | fails pmm_le_22, lr_ind_p_gt_05 | 0.0021 |

Rule met in both S1 and S2 by phase: 00 UTC yes, 01 UTC no, 02 UTC no, 03 UTC no; pooled: no. Label: rule met only at the pre-set 00 UTC phase; fails at the 01, 02, 03 UTC phases and pooled over the four phases (not robust).

*PID diagnostics (not arms; D-B7-14).* The same PID with one more hour of feedback delay (a band's miss enters one hour after its horizon closed), without the scorecaster, and both; registered origins (4 h: 00 UTC phase), and pooled for 4 h:

| band | window | origins | PID variant | n | coverage [90% CI] | P(m|m) [CP 90% upper] | LR_ind p | IS vs R53 | rule in the window |
|---|---|---|---|---|---|---|---|---|---|
| 1h | S1 | registered | pid | 34737 | 0.8003 [0.7983, 0.8023] | 0.2136 [0.222] | 0.0013 | -0.0066 | fails lr_ind_p_gt_05 |
| 1h | S1 | registered | pid_delay+1h | 34737 | 0.8003 [0.7983, 0.8023] | 0.2513 [0.260] | <0.0001 | -0.0048 | fails pmm_le_22, pmm_ci_hi_le_25, lr_ind_p_gt_05 |
| 1h | S1 | registered | pid_no_scorecaster | 34737 | 0.8001 [0.7983, 0.8019] | 0.2497 [0.258] | <0.0001 | -0.0010 | fails pmm_le_22, pmm_ci_hi_le_25, lr_ind_p_gt_05 |
| 1h | S1 | registered | pid_no_sc_delay+1h | 34737 | 0.8001 [0.7983, 0.8018] | 0.2536 [0.262] | <0.0001 | -0.0006 | fails pmm_le_22, pmm_ci_hi_le_25, lr_ind_p_gt_05 |
| 1h | S2 | registered | pid | 34512 | 0.8002 [0.7990, 0.8015] | 0.2379 [0.246] | <0.0001 | -0.0100 | fails pmm_le_22, lr_ind_p_gt_05 |
| 1h | S2 | registered | pid_delay+1h | 34512 | 0.8002 [0.7989, 0.8014] | 0.2854 [0.294] | <0.0001 | -0.0041 | fails pmm_le_22, pmm_ci_hi_le_25, lr_ind_p_gt_05 |
| 1h | S2 | registered | pid_no_scorecaster | 34512 | 0.8003 [0.7990, 0.8015] | 0.2843 [0.293] | <0.0001 | 0.0011 | fails pmm_le_22, pmm_ci_hi_le_25, lr_ind_p_gt_05 |
| 1h | S2 | registered | pid_no_sc_delay+1h | 34512 | 0.8003 [0.7990, 0.8015] | 0.2888 [0.298] | <0.0001 | 0.0018 | fails pmm_le_22, pmm_ci_hi_le_25, lr_ind_p_gt_05 |
| 1h | S3 | registered | pid | 8760 | 0.7994 [0.7950, 0.8038] | 0.2334 [0.251] | 0.0002 | -0.0105 | fails pmm_le_22, pmm_ci_hi_le_25, lr_ind_p_gt_05 |
| 1h | S3 | registered | pid_delay+1h | 8760 | 0.7992 [0.7946, 0.8038] | 0.2791 [0.297] | <0.0001 | -0.0058 | fails pmm_le_22, pmm_ci_hi_le_25, lr_ind_p_gt_05 |
| 1h | S3 | registered | pid_no_scorecaster | 8760 | 0.7997 [0.7955, 0.8039] | 0.2769 [0.295] | <0.0001 | 0.0008 | fails pmm_le_22, pmm_ci_hi_le_25, lr_ind_p_gt_05 |
| 1h | S3 | registered | pid_no_sc_delay+1h | 8760 | 0.7998 [0.7956, 0.8039] | 0.2799 [0.298] | <0.0001 | 0.0014 | fails pmm_le_22, pmm_ci_hi_le_25, lr_ind_p_gt_05 |
| 4h | S1 | registered | pid | 8682 | 0.7954 [0.7896, 0.8013] | 0.2190 [0.236] | 0.0926 | -0.0057 | met |
| 4h | S1 | registered | pid_delay+1h | 8682 | 0.7942 [0.7881, 0.8002] | 0.2289 [0.246] | 0.0075 | -0.0050 | fails pmm_le_22, lr_ind_p_gt_05 |
| 4h | S1 | registered | pid_no_scorecaster | 8682 | 0.7942 [0.7883, 0.8001] | 0.2283 [0.245] | 0.0090 | 0.0058 | fails pmm_le_22, lr_ind_p_gt_05 |
| 4h | S1 | registered | pid_no_sc_delay+1h | 8682 | 0.7942 [0.7883, 0.8000] | 0.2306 [0.248] | 0.0041 | 0.0061 | fails pmm_le_22, lr_ind_p_gt_05 |
| 4h | S1 | pooled | pid | 34731 | 0.8011 [0.7981, 0.8041] | 0.2023 [0.210] | 0.4385 | -0.0030 | met |
| 4h | S1 | pooled | pid_delay+1h | 34731 | 0.8012 [0.7981, 0.8042] | 0.2114 [0.220] | 0.0036 | -0.0028 | fails lr_ind_p_gt_05 |
| 4h | S1 | pooled | pid_no_scorecaster | 34731 | 0.8009 [0.7983, 0.8034] | 0.2107 [0.219] | 0.0075 | 0.0066 | fails lr_ind_p_gt_05, is_noninferior_1pct |
| 4h | S1 | pooled | pid_no_sc_delay+1h | 34731 | 0.8009 [0.7983, 0.8035] | 0.2127 [0.221] | 0.0017 | 0.0068 | fails lr_ind_p_gt_05, is_noninferior_1pct |
| 4h | S2 | registered | pid | 8628 | 0.7982 [0.7933, 0.8031] | 0.2091 [0.226] | 0.3993 | -0.0037 | met |
| 4h | S2 | registered | pid_delay+1h | 8628 | 0.7982 [0.7938, 0.8026] | 0.2292 [0.246] | 0.0016 | -0.0032 | fails pmm_le_22, lr_ind_p_gt_05 |
| 4h | S2 | registered | pid_no_scorecaster | 8628 | 0.7965 [0.7920, 0.8010] | 0.2284 [0.245] | 0.0042 | 0.0073 | fails pmm_le_22, lr_ind_p_gt_05 |
| 4h | S2 | registered | pid_no_sc_delay+1h | 8628 | 0.7969 [0.7924, 0.8014] | 0.2283 [0.245] | 0.0036 | 0.0075 | fails pmm_le_22, lr_ind_p_gt_05 |
| 4h | S2 | pooled | pid | 34509 | 0.8002 [0.7985, 0.8018] | 0.2236 [0.232] | <0.0001 | -0.0027 | fails pmm_le_22, lr_ind_p_gt_05 |
| 4h | S2 | pooled | pid_delay+1h | 34509 | 0.8002 [0.7985, 0.8019] | 0.2427 [0.251] | <0.0001 | -0.0013 | fails pmm_le_22, pmm_ci_hi_le_25, lr_ind_p_gt_05 |
| 4h | S2 | pooled | pid_no_scorecaster | 34509 | 0.8002 [0.7986, 0.8017] | 0.2445 [0.253] | <0.0001 | 0.0070 | fails pmm_le_22, pmm_ci_hi_le_25, lr_ind_p_gt_05 |
| 4h | S2 | pooled | pid_no_sc_delay+1h | 34509 | 0.8002 [0.7986, 0.8018] | 0.2458 [0.255] | <0.0001 | 0.0072 | fails pmm_le_22, pmm_ci_hi_le_25, lr_ind_p_gt_05 |
| 4h | S3 | registered | pid | 2190 | 0.8064 [0.7960, 0.8168] | 0.1887 [0.223] | 0.7704 | -0.0005 | met |
| 4h | S3 | registered | pid_delay+1h | 2190 | 0.8018 [0.7909, 0.8128] | 0.2235 [0.259] | 0.1453 | 0.0007 | fails pmm_le_22, pmm_ci_hi_le_25 |
| 4h | S3 | registered | pid_no_scorecaster | 2190 | 0.8037 [0.7923, 0.8150] | 0.2209 [0.256] | 0.1585 | 0.0097 | fails pmm_le_22, pmm_ci_hi_le_25, is_noninferior_1pct |
| 4h | S3 | registered | pid_no_sc_delay+1h | 2190 | 0.8037 [0.7919, 0.8154] | 0.2233 [0.259] | 0.1229 | 0.0103 | fails pmm_le_22, pmm_ci_hi_le_25, is_noninferior_1pct |
| 4h | S3 | pooled | pid | 8757 | 0.7984 [0.7937, 0.8032] | 0.2205 [0.237] | 0.0283 | -0.0008 | fails pmm_le_22, lr_ind_p_gt_05 |
| 4h | S3 | pooled | pid_delay+1h | 8757 | 0.7984 [0.7938, 0.8031] | 0.2347 [0.252] | 0.0001 | 0.0006 | fails pmm_le_22, pmm_ci_hi_le_25, lr_ind_p_gt_05 |
| 4h | S3 | pooled | pid_no_scorecaster | 8757 | 0.7990 [0.7950, 0.8031] | 0.2365 [0.254] | <0.0001 | 0.0085 | fails pmm_le_22, pmm_ci_hi_le_25, lr_ind_p_gt_05, is_noninferior_1pct |
| 4h | S3 | pooled | pid_no_sc_delay+1h | 8757 | 0.7990 [0.7950, 0.8031] | 0.2393 [0.257] | <0.0001 | 0.0089 | fails pmm_le_22, pmm_ci_hi_le_25, lr_ind_p_gt_05, is_noninferior_1pct |
| 1d | S1 | registered | pid | 1447 | 0.8030 [0.7846, 0.8215] | 0.1649 [0.205] | 0.1211 | -0.0482 | fails cov_ci_in_78_82 |
| 1d | S1 | registered | pid_delay+1h | 1447 | 0.8023 [0.7836, 0.8211] | 0.1643 [0.205] | 0.1066 | -0.0471 | fails cov_ci_in_78_82 |
| 1d | S1 | registered | pid_no_scorecaster | 1447 | 0.7982 [0.7818, 0.8146] | 0.1815 [0.223] | 0.3255 | 0.0009 | met |
| 1d | S1 | registered | pid_no_sc_delay+1h | 1447 | 0.7982 [0.7817, 0.8147] | 0.1815 [0.223] | 0.3255 | 0.0003 | met |
| 1d | S2 | registered | pid | 1438 | 0.8067 [0.7876, 0.8257] | 0.2194 [0.264] | 0.2279 | -0.0335 | fails pmm_ci_hi_le_25, cov_ci_in_78_82 |
| 1d | S2 | registered | pid_delay+1h | 1438 | 0.8081 [0.7897, 0.8264] | 0.2029 [0.247] | 0.6132 | -0.0333 | fails cov_ci_in_78_82 |
| 1d | S2 | registered | pid_no_scorecaster | 1438 | 0.8032 [0.7887, 0.8177] | 0.1979 [0.241] | 0.9646 | 0.0010 | met |
| 1d | S2 | registered | pid_no_sc_delay+1h | 1438 | 0.8032 [0.7885, 0.8179] | 0.1979 [0.241] | 0.9646 | 0.0011 | met |
| 1d | S3 | registered | pid | 365 | 0.7918 [0.7536, 0.8299] | 0.2632 [0.359] | 0.1991 | 0.0012 | fails pmm_le_22, pmm_ci_hi_le_25, cov_ci_in_78_82, is_noninferior_1pct |
| 1d | S3 | registered | pid_delay+1h | 365 | 0.7890 [0.7515, 0.8266] | 0.2597 [0.355] | 0.2521 | 0.0014 | fails pmm_le_22, pmm_ci_hi_le_25, cov_ci_in_78_82, cov_point_79_81, is_noninferior_1pct |
| 1d | S3 | registered | pid_no_scorecaster | 365 | 0.8027 [0.7751, 0.8304] | 0.1944 [0.287] | 0.9362 | 0.0034 | fails pmm_ci_hi_le_25, cov_ci_in_78_82, is_noninferior_1pct |
| 1d | S3 | registered | pid_no_sc_delay+1h | 365 | 0.8027 [0.7751, 0.8304] | 0.1944 [0.287] | 0.9362 | 0.0035 | fails pmm_ci_hi_le_25, cov_ci_in_78_82, is_noninferior_1pct |

*Primary statistic for the register (D-B7-16):* the S2 DM-HLN t of the per-origin interval-score differential R53 - PID at the registered origins: 1h: t 13.087 (one-sided p <0.0001, n 34512); 4h: t 2.809 (one-sided p 0.0025, n 8628); 1d: t 6.036 (one-sided p <0.0001, n 1438). The daily-hl arm already had sr (DM t vs kHAR).

**Daily high-low band** (ACI gamma 0.005; k_HAR = 1.520, k_EWMA = 1.572 fitted on 2018-01-01..2019-12-31)
| window | band | n | IS | coverage | lower miss | upper miss | LR_ind p | IS gain/p vs kHAR | IS gain/p vs kEWMA |
|---|---|---|---|---|---|---|---|---|---|
| S1 | aci | 1460 | 0.19616 | 0.8068 | 0.1110 | 0.0829 | 0.4456 | -0.0121 / 0.9872 | 0.0043 / 0.3499 |
| S1 | kHAR | 1460 | 0.19381 | 0.8055 | 0.1137 | 0.0815 | 0.3732 |  |  |
| S1 | kEWMA | 1460 | 0.19701 | 0.7863 | 0.1178 | 0.0986 | 0.0011 |  |  |
| S2 | aci | 1437 | 0.12665 | 0.7996 | 0.1030 | 0.0995 | 0.1805 | -0.0023 / 0.8291 | 0.0324 / <0.0001 |
| S2 | kHAR | 1437 | 0.12636 | 0.7961 | 0.1051 | 0.1016 | 0.2459 |  |  |
| S2 | kEWMA | 1437 | 0.13089 | 0.7759 | 0.1197 | 0.1065 | 0.0007 |  |  |
| S3 | aci | 364 | 0.11324 | 0.7912 | 0.1209 | 0.0879 | 0.0296 | -0.0027 / 0.9654 | 0.0529 / 0.0047 |
| S3 | kHAR | 364 | 0.11293 | 0.8022 | 0.1154 | 0.0824 | 0.0144 |  |  |
| S3 | kEWMA | 364 | 0.11956 | 0.7527 | 0.1484 | 0.0989 | 0.0079 |  |  |

Coverage by year: 2018: ACI 0.841, kHAR 0.795, kEWMA 0.795; 2019: ACI 0.792, kHAR 0.805, kEWMA 0.805; 2020: ACI 0.795, kHAR 0.801, kEWMA 0.801; 2021: ACI 0.800, kHAR 0.822, kEWMA 0.745; 2022: ACI 0.795, kHAR 0.833, kEWMA 0.830; 2023: ACI 0.792, kHAR 0.789, kEWMA 0.789; 2024: ACI 0.814, kHAR 0.770, kEWMA 0.754; 2025: ACI 0.798, kHAR 0.792, kEWMA 0.727; 2026: ACI 0.783, kHAR 0.795, kEWMA 0.748.

## B7.6 forecast_science-H6: calibrated touch (fill) probabilities (F-DIST)

Levels part (the pass): the allhz touch levels with p = 0.8, 0.5, 0.2 per side; Brier per origin averaged over its 6 level events; BSS of allhz vs each benchmark and DM-HLN p (allhz better); MCB (pooled CORP) with its band. The logistic arm "wins" if its Brier is below allhz's (DM p < 0.05) with MCB inside the band.

| h (min) | window | origins | BS allhz | BSS/p vs reflection | vs static | vs logistic | MCB allhz | logistic BSS/p vs allhz | MCB logistic | touch rate by level |
|---|---|---|---|---|---|---|---|---|---|---|
| 60 | S1 | 35064 | 0.1915 | 0.0303 / <0.0001 | 0.0949 / <0.0001 | 0.0118 / <0.0001 | 0.00036 (out, 5.6819e-06) | -0.0120 / 1.0000 | 0.00326 (out, 0.00013) | dn0.8 0.810, dn0.5 0.528, dn0.2 0.216, up0.8 0.809, up0.5 0.524, up0.2 0.218 |
| 60 | S2 | 34512 | 0.1905 | 0.0420 / <0.0001 | 0.0996 / <0.0001 | -0.0007 / 0.7294 | 5.2340e-06 (in, 5.5489e-06) | 0.0007 / 0.2706 | 0.00129 (out, 0.00016) | dn0.8 0.801, dn0.5 0.503, dn0.2 0.198, up0.8 0.795, up0.5 0.503, up0.2 0.203 |
| 60 | S3 | 8760 | 0.1889 | 0.0426 / <0.0001 | 0.0942 / <0.0001 | -0.0038 / 0.9945 | 8.9200e-06 (in, 0.00002) | 0.0038 / 0.0055 | 0.00175 (out, 0.00037) | dn0.8 0.806, dn0.5 0.503, dn0.2 0.202, up0.8 0.804, up0.5 0.492, up0.2 0.197 |
| 120 | S1 | 35063 | 0.1910 | 0.0279 / <0.0001 | 0.0981 / <0.0001 | 0.0130 / <0.0001 | 0.00033 (out, 5.6637e-06) | -0.0132 / 1.0000 | 0.00358 (out, 0.00014) | dn0.8 0.810, dn0.5 0.530, dn0.2 0.214, up0.8 0.809, up0.5 0.523, up0.2 0.215 |
| 120 | S2 | 34511 | 0.1912 | 0.0347 / <0.0001 | 0.0949 / <0.0001 | -0.0017 / 0.9302 | 0.00001 (out, 5.7885e-06) | 0.0017 / 0.0698 | 0.00126 (out, 0.00016) | dn0.8 0.797, dn0.5 0.497, dn0.2 0.199, up0.8 0.794, up0.5 0.499, up0.2 0.204 |
| 120 | S3 | 8759 | 0.1902 | 0.0327 / <0.0001 | 0.0851 / <0.0001 | -0.0042 / 0.9955 | 0.00001 (in, 0.00002) | 0.0042 / 0.0045 | 0.00176 (out, 0.00038) | dn0.8 0.812, dn0.5 0.505, dn0.2 0.206, up0.8 0.794, up0.5 0.488, up0.2 0.202 |
| 240 | S1 | 35061 | 0.1902 | 0.0219 / <0.0001 | 0.0976 / <0.0001 | 0.0157 / <0.0001 | 0.00036 (out, 5.7272e-06) | -0.0159 / 1.0000 | 0.00435 (out, 0.00014) | dn0.8 0.817, dn0.5 0.528, dn0.2 0.216, up0.8 0.812, up0.5 0.522, up0.2 0.216 |
| 240 | S2 | 34509 | 0.1908 | 0.0250 / <0.0001 | 0.0864 / <0.0001 | -0.0035 / 0.9984 | 8.1415e-06 (out, 5.8478e-06) | 0.0035 / 0.0016 | 0.00120 (out, 0.00016) | dn0.8 0.796, dn0.5 0.496, dn0.2 0.199, up0.8 0.797, up0.5 0.496, up0.2 0.203 |
| 240 | S3 | 8757 | 0.1905 | 0.0238 / <0.0001 | 0.0782 / <0.0001 | -0.0065 / 0.9996 | 4.1758e-06 (in, 0.00002) | 0.0065 / 0.0004 | 0.00152 (out, 0.00040) | dn0.8 0.805, dn0.5 0.507, dn0.2 0.205, up0.8 0.794, up0.5 0.487, up0.2 0.200 |
| 360 | S1 | 35059 | 0.1898 | 0.0178 / <0.0001 | 0.0928 / <0.0001 | 0.0169 / <0.0001 | 0.00037 (out, 5.7199e-06) | -0.0172 / 1.0000 | 0.00464 (out, 0.00014) | dn0.8 0.819, dn0.5 0.529, dn0.2 0.217, up0.8 0.813, up0.5 0.521, up0.2 0.213 |
| 360 | S2 | 34507 | 0.1911 | 0.0193 / <0.0001 | 0.0801 / <0.0001 | -0.0023 / 0.9462 | 0.00001 (out, 5.7941e-06) | 0.0023 / 0.0538 | 0.00113 (out, 0.00016) | dn0.8 0.796, dn0.5 0.495, dn0.2 0.201, up0.8 0.798, up0.5 0.496, up0.2 0.203 |
| 360 | S3 | 8755 | 0.1910 | 0.0172 / <0.0001 | 0.0694 / <0.0001 | -0.0087 / 1.0000 | 8.7595e-06 (in, 0.00002) | 0.0086 / <0.0001 | 0.00151 (out, 0.00041) | dn0.8 0.803, dn0.5 0.508, dn0.2 0.209, up0.8 0.796, up0.5 0.494, up0.2 0.201 |
| 720 | S1 | 35053 | 0.1897 | 0.0098 / <0.0001 | 0.0806 / <0.0001 | 0.0209 / <0.0001 | 0.00034 (out, 6.1298e-06) | -0.0214 / 1.0000 | 0.00558 (out, 0.00014) | dn0.8 0.820, dn0.5 0.531, dn0.2 0.218, up0.8 0.811, up0.5 0.518, up0.2 0.209 |
| 720 | S2 | 34501 | 0.1917 | 0.0101 / <0.0001 | 0.0628 / <0.0001 | 0.0018 / 0.2288 | 0.00001 (out, 5.6792e-06) | -0.0018 / 0.7712 | 0.00120 (out, 0.00016) | dn0.8 0.796, dn0.5 0.499, dn0.2 0.203, up0.8 0.795, up0.5 0.498, up0.2 0.205 |
| 720 | S3 | 8749 | 0.1907 | 0.0106 / <0.0001 | 0.0493 / <0.0001 | -0.0123 / 0.9999 | 2.1572e-06 (in, 0.00002) | 0.0121 / <0.0001 | 0.00168 (out, 0.00041) | dn0.8 0.808, dn0.5 0.515, dn0.2 0.210, up0.8 0.789, up0.5 0.484, up0.2 0.194 |
| 1440 | S1 | 1460 | 0.1873 | 0.0191 / 0.0027 | 0.0665 / <0.0001 | 0.0184 / <0.0001 | 0.00014 (in, 0.00014) | -0.0187 / 1.0000 | 0.00437 (out, 0.00129) | dn0.8 0.823, dn0.5 0.529, dn0.2 0.205, up0.8 0.801, up0.5 0.503, up0.2 0.191 |
| 1440 | S2 | 1437 | 0.1921 | 0.0204 / <0.0001 | 0.0394 / <0.0001 | 0.0561 / 0.0006 | 0.00010 (in, 0.00014) | -0.0594 / 0.9994 | 0.00720 (out, 0.00137) | dn0.8 0.788, dn0.5 0.478, dn0.2 0.205, up0.8 0.795, up0.5 0.492, up0.2 0.199 |
| 1440 | S3 | 364 | 0.1858 | 0.0104 / 0.0437 | 0.0477 / 0.0001 | 0.0036 / 0.1862 | 0.00024 (in, 0.00054) | -0.0036 / 0.8138 | 0.00381 (out, 0.00334) | dn0.8 0.810, dn0.5 0.549, dn0.2 0.209, up0.8 0.805, up0.5 0.495, up0.2 0.165 |
| 2880 | S1 | 1459 | 0.1842 | 0.0092 / 0.0585 | 0.0646 / <0.0001 | 0.0233 / <0.0001 | 0.00022 (out, 0.00014) | -0.0239 / 1.0000 | 0.00511 (out, 0.00138) | dn0.8 0.832, dn0.5 0.522, dn0.2 0.203, up0.8 0.809, up0.5 0.502, up0.2 0.180 |
| 2880 | S2 | 1436 | 0.1925 | 0.0076 / 0.0212 | 0.0270 / 0.0037 | 0.0648 / 0.0012 | 0.00006 (in, 0.00015) | -0.0693 / 0.9988 | 0.00853 (out, 0.00145) | dn0.8 0.786, dn0.5 0.485, dn0.2 0.210, up0.8 0.794, up0.5 0.497, up0.2 0.196 |
| 2880 | S3 | 363 | 0.1863 | 0.0042 / 0.1434 | 0.0532 / <0.0001 | 0.0049 / 0.2097 | 0.00015 (in, 0.00053) | -0.0050 / 0.7903 | 0.00386 (out, 0.00331) | dn0.8 0.804, dn0.5 0.537, dn0.2 0.187, up0.8 0.799, up0.5 0.488, up0.2 0.179 |
| 4320 | S1 | 1458 | 0.1845 | 0.0038 / 0.2711 | 0.0578 / <0.0001 | 0.0211 / 0.0011 | 0.00017 (out, 0.00015) | -0.0216 / 0.9989 | 0.00515 (out, 0.00141) | dn0.8 0.831, dn0.5 0.530, dn0.2 0.198, up0.8 0.805, up0.5 0.489, up0.2 0.182 |
| 4320 | S2 | 1435 | 0.1928 | 0.0029 / 0.2352 | 0.0256 / 0.0068 | 0.0612 / 0.0009 | 0.00005 (in, 0.00015) | -0.0652 / 0.9991 | 0.00728 (out, 0.00148) | dn0.8 0.790, dn0.5 0.482, dn0.2 0.220, up0.8 0.799, up0.5 0.503, up0.2 0.197 |
| 4320 | S3 | 362 | 0.1846 | 0.0010 / 0.3955 | 0.0464 / 0.0005 | 0.0078 / 0.1734 | 0.00036 (in, 0.00058) | -0.0079 / 0.8266 | 0.00471 (out, 0.00357) | dn0.8 0.848, dn0.5 0.555, dn0.2 0.199, up0.8 0.773, up0.5 0.497, up0.2 0.169 |
| 10080 | S1 | 1454 | 0.1861 | -0.0112 / 0.9043 | 0.0320 / 0.0057 | 0.0071 / 0.2797 | 0.00010 (in, 0.00014) | -0.0071 / 0.7203 | 0.00452 (out, 0.00142) | dn0.8 0.828, dn0.5 0.523, dn0.2 0.199, up0.8 0.783, up0.5 0.460, up0.2 0.173 |
| 10080 | S2 | 1431 | 0.1935 | -0.0079 / 0.8976 | 0.0137 / 0.1526 | 0.0757 / 0.0042 | 0.00006 (in, 0.00014) | -0.0819 / 0.9958 | 0.00764 (out, 0.00151) | dn0.8 0.788, dn0.5 0.512, dn0.2 0.222, up0.8 0.794, up0.5 0.500, up0.2 0.194 |
| 10080 | S3 | 358 | 0.1882 | 0.0028 / 0.3120 | 0.0617 / 0.0102 | 0.0186 / 0.1159 | 0.00034 (in, 0.00057) | -0.0189 / 0.8841 | 0.00387 (out, 0.00373) | dn0.8 0.844, dn0.5 0.494, dn0.2 0.218, up0.8 0.746, up0.5 0.450, up0.2 0.154 |

Dense grid (offsets 0.25..3 sigma_h, reported):

| h (min) | window | origins | BS allhz | BSS/p vs reflection | BSS/p vs logistic | MCB | DSC |
|---|---|---|---|---|---|---|---|
| 60 | S1 | 35064 | 0.1075 | 0.0281 / <0.0001 | 0.0037 / <0.0001 | 0.00026 | 0.04892 |
| 60 | S2 | 34512 | 0.1119 | 0.0355 / <0.0001 | -0.0024 / 0.9799 | 0.00011 | 0.04408 |
| 60 | S3 | 8760 | 0.1131 | 0.0353 / <0.0001 | -0.0070 / 1.0000 | 0.00003 | 0.04366 |
| 120 | S1 | 35063 | 0.1098 | 0.0255 / <0.0001 | 0.0048 / <0.0001 | 0.00031 | 0.04909 |
| 120 | S2 | 34511 | 0.1157 | 0.0296 / <0.0001 | -0.0036 / 0.9996 | 0.00010 | 0.04450 |
| 120 | S3 | 8759 | 0.1168 | 0.0276 / <0.0001 | -0.0083 / 1.0000 | 0.00004 | 0.04459 |
| 240 | S1 | 35061 | 0.1127 | 0.0214 / <0.0001 | 0.0056 / <0.0001 | 0.00036 | 0.04945 |
| 240 | S2 | 34509 | 0.1201 | 0.0224 / <0.0001 | -0.0058 / 1.0000 | 0.00009 | 0.04557 |
| 240 | S3 | 8757 | 0.1203 | 0.0202 / <0.0001 | -0.0108 / 1.0000 | 0.00006 | 0.04638 |
| 360 | S1 | 35059 | 0.1151 | 0.0180 / <0.0001 | 0.0059 / <0.0001 | 0.00038 | 0.04965 |
| 360 | S2 | 34507 | 0.1228 | 0.0181 / <0.0001 | -0.0056 / 1.0000 | 0.00010 | 0.04655 |
| 360 | S3 | 8755 | 0.1229 | 0.0168 / <0.0001 | -0.0131 / 1.0000 | 0.00009 | 0.04735 |
| 720 | S1 | 35053 | 0.1196 | 0.0119 / <0.0001 | 0.0065 / <0.0001 | 0.00043 | 0.05024 |
| 720 | S2 | 34501 | 0.1278 | 0.0124 / <0.0001 | -0.0036 / 0.9571 | 0.00014 | 0.04845 |
| 720 | S3 | 8749 | 0.1276 | 0.0122 / <0.0001 | -0.0182 / 1.0000 | 0.00018 | 0.04935 |
| 1440 | S1 | 1460 | 0.1165 | 0.0155 / 0.0007 | 0.0041 / 0.0904 | 0.00041 | 0.04880 |
| 1440 | S2 | 1437 | 0.1203 | 0.0163 / <0.0001 | 0.0285 / 0.0020 | 0.00045 | 0.04621 |
| 1440 | S3 | 364 | 0.1220 | 0.0129 / 0.0009 | 0.0011 / 0.3347 | 0.00069 | 0.05113 |
| 2880 | S1 | 1459 | 0.1185 | 0.0068 / 0.0520 | 0.0019 / 0.3423 | 0.00064 | 0.05047 |
| 2880 | S2 | 1436 | 0.1207 | 0.0075 / 0.0052 | 0.0346 / 0.0036 | 0.00054 | 0.04955 |
| 2880 | S3 | 363 | 0.1227 | 0.0090 / 0.0312 | 0.0031 / 0.2668 | 0.00069 | 0.05388 |
| 4320 | S1 | 1458 | 0.1205 | 0.0028 / 0.2668 | -0.0012 / 0.5744 | 0.00076 | 0.04968 |
| 4320 | S2 | 1435 | 0.1221 | 0.0035 / 0.1459 | 0.0309 / 0.0077 | 0.00063 | 0.05091 |
| 4320 | S3 | 362 | 0.1223 | 0.0077 / 0.1078 | 0.0063 / 0.2024 | 0.00059 | 0.05525 |
| 10080 | S1 | 1454 | 0.1279 | -0.0106 / 0.9370 | -0.0145 / 0.8623 | 0.00100 | 0.04772 |
| 10080 | S2 | 1431 | 0.1265 | -0.0061 / 0.8637 | 0.1208 / 0.0043 | 0.00113 | 0.05176 |
| 10080 | S3 | 358 | 0.1271 | 0.0135 / 0.1132 | 0.0150 / 0.1263 | 0.00130 | 0.05302 |

**Fix round 2 (D-B7-13): sub-day label closure of the logistic.** A row trains iff its origin time + h <= the refit time (refits at 00:00 UTC). Rows the registered (day-floored) rule had let in, summed over the 41 refits, and the latest of their outcome closes after the refit:

| h (min) | rows dropped (dn / up) | training rows after the fix, summed over refits (dn / up) | latest close after the refit, h (dn / up) | rows added (check: 0) |
|---|---|---|---|---|
| 60 | 0 / 0 | 25570224 / 25570224 | 0.0 / 0.0 | 0 / 0 |
| 120 | 492 / 492 | 25569732 / 25569732 | 1.0 / 1.0 | 0 / 0 |
| 240 | 1476 / 1476 | 25568748 / 25568748 | 3.0 / 3.0 | 0 / 0 |
| 360 | 2460 / 2460 | 25567764 / 25567764 | 5.0 / 5.0 | 0 / 0 |
| 720 | 5412 / 5412 | 25564812 / 25564812 | 11.0 / 11.0 | 0 / 0 |

Sub-day horizons, fix round 1 -> fix round 2 (daily horizons use the day rule, which was already correct, and are unchanged):

| h (min) | window | logistic BSS vs allhz | allhz BSS / DM p vs logistic | MCB logistic |
|---|---|---|---|---|
| 60 | S1 | -0.0120 -> -0.0120 | 0.0118 / <0.0001 -> 0.0118 / <0.0001 | 0.003259 -> 0.003259 |
| 60 | S2 | 0.0007 -> 0.0007 | -0.0007 / 0.7294 -> -0.0007 / 0.7294 | 0.001287 -> 0.001287 |
| 60 | S3 | 0.0038 -> 0.0038 | -0.0038 / 0.9945 -> -0.0038 / 0.9945 | 0.001748 -> 0.001748 |
| 120 | S1 | -0.0132 -> -0.0132 | 0.0130 / <0.0001 -> 0.0130 / <0.0001 | 0.003577 -> 0.003576 |
| 120 | S2 | 0.0017 -> 0.0017 | -0.0017 / 0.9273 -> -0.0017 / 0.9302 | 0.001259 -> 0.001260 |
| 120 | S3 | 0.0042 -> 0.0042 | -0.0042 / 0.9955 -> -0.0042 / 0.9955 | 0.001756 -> 0.001756 |
| 240 | S1 | -0.0159 -> -0.0159 | 0.0157 / <0.0001 -> 0.0157 / <0.0001 | 0.004354 -> 0.004354 |
| 240 | S2 | 0.0038 -> 0.0035 | -0.0038 / 0.9994 -> -0.0035 / 0.9984 | 0.001201 -> 0.001204 |
| 240 | S3 | 0.0065 -> 0.0065 | -0.0065 / 0.9996 -> -0.0065 / 0.9996 | 0.001515 -> 0.001520 |
| 360 | S1 | -0.0172 -> -0.0172 | 0.0169 / <0.0001 -> 0.0169 / <0.0001 | 0.004646 -> 0.004644 |
| 360 | S2 | 0.0032 -> 0.0023 | -0.0032 / 0.9913 -> -0.0023 / 0.9462 | 0.001172 -> 0.001130 |
| 360 | S3 | 0.0086 -> 0.0086 | -0.0087 / 1.0000 -> -0.0087 / 1.0000 | 0.001509 -> 0.001512 |
| 720 | S1 | -0.0214 -> -0.0214 | 0.0209 / <0.0001 -> 0.0209 / <0.0001 | 0.005579 -> 0.005581 |
| 720 | S2 | -0.0010 -> -0.0018 | 0.0010 / 0.3298 -> 0.0018 / 0.2288 | 0.001208 -> 0.001198 |
| 720 | S3 | 0.0121 -> 0.0121 | -0.0123 / 0.9999 -> -0.0123 / 0.9999 | 0.001679 -> 0.001683 |

**Dependence-preserving MCB bands (D-B7-18; diagnostic, the pre-set band decides).** The pre-set band resamples every event as an independent Bernoulli(p); here outcomes are drawn as dependent Bernoulli(p) by a randomized PIT under the in-sample recalibrated forecast and a circular bootstrap of whole origins (6 level events each), with origins independent (block 1) or in blocks of max(horizon in origin steps, n^(1/3)) origins; 200 draws, 90% quantile:

| h (min) | window | block (origins) | MCB allhz | pre-set band | origins-iid band | block band | MCB logistic | pre-set band | block band |
|---|---|---|---|---|---|---|---|---|---|
| 60 | S1 | 33 | 0.000357 | 0.000006 (out) | 0.000005 (out) | 0.000009 (out) | 0.003259 | 0.000134 (out) | 0.000145 (out) |
| 60 | S2 | 33 | 0.000005 | 0.000006 (in) | 0.000004 (out) | 0.000011 (in) | 0.001287 | 0.000156 (out) | 0.000196 (out) |
| 60 | S3 | 21 | 0.000009 | 0.000022 (in) | 0.000020 (in) | 0.000044 (in) | 0.001748 | 0.000371 (out) | 0.000396 (out) |
| 120 | S1 | 33 | 0.000329 | 0.000006 (out) | 0.000005 (out) | 0.000010 (out) | 0.003576 | 0.000138 (out) | 0.000149 (out) |
| 120 | S2 | 33 | 0.000010 | 0.000006 (out) | 0.000005 (out) | 0.000012 (in) | 0.001260 | 0.000157 (out) | 0.000200 (out) |
| 120 | S3 | 21 | 0.000013 | 0.000022 (in) | 0.000023 (in) | 0.000053 (in) | 0.001756 | 0.000384 (out) | 0.000417 (out) |
| 240 | S1 | 33 | 0.000362 | 0.000006 (out) | 0.000006 (out) | 0.000012 (out) | 0.004354 | 0.000137 (out) | 0.000165 (out) |
| 240 | S2 | 33 | 0.000008 | 0.000006 (out) | 0.000004 (out) | 0.000014 (in) | 0.001204 | 0.000159 (out) | 0.000210 (out) |
| 240 | S3 | 21 | 0.000004 | 0.000023 (in) | 0.000018 (in) | 0.000064 (in) | 0.001520 | 0.000400 (out) | 0.000454 (out) |
| 360 | S1 | 33 | 0.000368 | 0.000006 (out) | 0.000005 (out) | 0.000016 (out) | 0.004644 | 0.000137 (out) | 0.000177 (out) |
| 360 | S2 | 33 | 0.000011 | 0.000006 (out) | 0.000005 (out) | 0.000019 (in) | 0.001130 | 0.000164 (out) | 0.000235 (out) |
| 360 | S3 | 21 | 0.000009 | 0.000022 (in) | 0.000019 (in) | 0.000085 (in) | 0.001512 | 0.000406 (out) | 0.000491 (out) |
| 720 | S1 | 33 | 0.000343 | 0.000006 (out) | 0.000004 (out) | 0.000021 (out) | 0.005581 | 0.000138 (out) | 0.000215 (out) |
| 720 | S2 | 33 | 0.000013 | 0.000006 (out) | 0.000004 (out) | 0.000035 (in) | 0.001198 | 0.000165 (out) | 0.000311 (out) |
| 720 | S3 | 21 | 0.000002 | 0.000022 (in) | 0.000017 (in) | 0.000111 (in) | 0.001683 | 0.000408 (out) | 0.000595 (out) |
| 1440 | S1 | 12 | 0.000136 | 0.000141 (in) | 0.000085 (out) | 0.000253 (in) | 0.004369 | 0.001289 (out) | 0.001557 (out) |
| 1440 | S2 | 12 | 0.000101 | 0.000141 (in) | 0.000104 (in) | 0.000181 (in) | 0.007197 | 0.001370 (out) | 0.001818 (out) |
| 1440 | S3 | 8 | 0.000239 | 0.000541 (in) | 0.000570 (in) | 0.000605 (in) | 0.003806 | 0.003342 (out) | 0.003666 (out) |
| 2880 | S1 | 12 | 0.000218 | 0.000143 (out) | 0.000110 (out) | 0.000222 (in) | 0.005108 | 0.001376 (out) | 0.001861 (out) |
| 2880 | S2 | 12 | 0.000063 | 0.000153 (in) | 0.000130 (in) | 0.000212 (in) | 0.008534 | 0.001449 (out) | 0.002178 (out) |
| 2880 | S3 | 8 | 0.000146 | 0.000526 (in) | 0.000392 (in) | 0.000563 (in) | 0.003860 | 0.003305 (out) | 0.003977 (in) |
| 4320 | S1 | 12 | 0.000169 | 0.000151 (out) | 0.000104 (out) | 0.000240 (in) | 0.005147 | 0.001406 (out) | 0.002100 (out) |
| 4320 | S2 | 12 | 0.000053 | 0.000153 (in) | 0.000102 (in) | 0.000206 (in) | 0.007285 | 0.001480 (out) | 0.002429 (out) |
| 4320 | S3 | 8 | 0.000357 | 0.000575 (in) | 0.000382 (in) | 0.000590 (in) | 0.004711 | 0.003570 (out) | 0.004295 (out) |
| 10080 | S1 | 12 | 0.000102 | 0.000139 (in) | 0.000106 (in) | 0.000334 (in) | 0.004518 | 0.001421 (out) | 0.002697 (out) |
| 10080 | S2 | 12 | 0.000063 | 0.000139 (in) | 0.000097 (in) | 0.000340 (in) | 0.007639 | 0.001513 (out) | 0.003361 (out) |
| 10080 | S3 | 8 | 0.000337 | 0.000572 (in) | 0.000384 (in) | 0.001023 (in) | 0.003870 | 0.003725 (out) | 0.006308 (in) |

## Family tests

F-DIST Holm (primary, D6.2) over the 26 hypotheses with a pass rule (B7.4-f enters twice: candidate rule and combiner (i) rule; the combiner rules name S2 only):

| member | p S1 | Holm S1 | p S2 | Holm S2 |
|---|---|---|---|---|
| B7.2-t | 1.0000 | 1.0000 | 0.9954 | 1.0000 |
| B7.2-evt | 1.0000 | 1.0000 | 0.9939 | 1.0000 |
| B7.2-evt_hmm | 1.0000 | 1.0000 | 0.9941 | 1.0000 |
| B7.2-qgbm | 1.0000 | 1.0000 | 0.9919 | 1.0000 |
| B7.2-cqr | 0.9808 | 1.0000 | 0.9981 | 1.0000 |
| B7.3-mag_1d-isotonic | 0.0002 | 0.0047 | <0.0001 | 0.0017 |
| B7.3-mag_1d-platt | 0.0001 | 0.0033 | <0.0001 | 0.0017 |
| B7.3-mag_7d-isotonic | 0.0113 | 0.1805 | <0.0001 | 0.0018 |
| B7.3-mag_7d-platt | 0.0070 | 0.1186 | <0.0001 | 0.0018 |
| B7.3-mag_1d_cal-isotonic | 0.0001 | 0.0033 | <0.0001 | <0.0001 |
| B7.3-mag_1d_cal-platt | <0.0001 | 0.0018 | <0.0001 | <0.0001 |
| B7.4-b | 0.6810 | 1.0000 | 0.0035 | 0.0602 |
| B7.4-c | 0.6408 | 1.0000 | 0.0664 | 0.9298 |
| B7.4-d | 0.0254 | 0.3816 | 0.0073 | 0.1169 |
| B7.4-e | 0.0426 | 0.5969 | 0.2309 | 1.0000 |
| B7.4-f | 0.0002 | 0.0047 | 0.0004 | 0.0080 |
| B7.4-g | 0.1701 | 1.0000 | 0.0002 | 0.0037 |
| B7.4-h | 0.9754 | 1.0000 | 0.8007 | 1.0000 |
| B7.4-f|comb | n/a | n/a | 0.1776 | 1.0000 |
| B7.4-iii|comb | n/a | n/a | 0.2668 | 1.0000 |
| B7.5-1h | 0.0005 | 0.0095 | 0.0100 | 0.1502 |
| B7.5-4h | 0.0012 | 0.0224 | 0.0005 | 0.0090 |
| B7.5-1d | 0.0618 | 0.8029 | 0.1333 | 1.0000 |
| B7.5-daily-hl | 0.9872 | 1.0000 | 0.8291 | 1.0000 |
| B7.6-allhz | 0.9043 | 1.0000 | 0.9984 | 1.0000 |
| B7.6-logistic | 1.0000 | 1.0000 | 0.9994 | 1.0000 |

StepM cross-check (one daily loss-differential series per member: B7.1 QLIKE vs the reference at 1 and 7 days; B7.2 summed 1-day tick loss vs Gaussian; B7.3 Brier vs climatology; B7.4 1-day CRPS vs (a); B7.5 interval score vs R53 (daily: vs kHAR); B7.6 1-day Brier vs reflection (allhz) and vs allhz (logistic)); StepM-adjusted p:

- F-VOL_S1 (1460 days): b_h1 1.0000, c_h1 0.0480, d_h1 0.8120, e_h1 0.2280, g_h1 1.0000, g2_h1 1.0000, k_h1 1.0000, h_h1 0.1295, i_h1 0.0805, j2_h1 1.0000, b_h7 1.0000, c_h7 0.0355, d_h7 0.1295, e_h7 0.7330, g_h7 1.0000, g2_h7 1.0000, k_h7 1.0000, h_h7 0.2300, i_h7 0.1295, j2_h7 1.0000
- F-DIST_S1 (1461 days): B7.2-t 1.0000, B7.2-evt 1.0000, B7.2-evt_hmm 1.0000, B7.2-cqr 0.2005, B7.2-qgbm 1.0000, B7.3-mag_1d-isotonic 0.0040, B7.3-mag_1d-platt 0.0025, B7.3-mag_7d-isotonic 0.0840, B7.3-mag_7d-platt 0.0470, B7.3-mag_1d_cal-isotonic 0.0025, B7.3-mag_1d_cal-platt 0.0025, B7.4-b 0.2785, B7.4-c 0.2005, B7.4-d 0.1390, B7.4-e 0.0805, B7.4-f 0.0010, B7.4-g 0.5590, B7.4-h 0.5590, B7.4-ii 0.0015, B7.4-iii 0.1045, B7.4-iv 0.0010, B7.4-v 0.0470, B7.5-1h 0.0015, B7.5-4h 0.2005, B7.5-1d <0.0001, B7.5-daily-hl 0.9995, B7.6-allhz 0.1340, B7.6-logistic 1.0000
- F-VOL_S2 (1437 days): b_h1 0.9990, c_h1 0.9910, d_h1 0.9995, e_h1 0.9965, g_h1 1.0000, g2_h1 1.0000, k_h1 1.0000, h_h1 0.9995, i_h1 0.9995, j2_h1 0.0055, b_h7 0.3035, c_h7 0.9995, d_h7 0.9980, e_h7 0.9995, g_h7 0.9995, g2_h7 1.0000, k_h7 1.0000, h_h7 0.9995, i_h7 0.9995, j2_h7 0.7015
- F-DIST_S2 (1438 days): B7.2-t 0.9085, B7.2-evt 0.8785, B7.2-evt_hmm 0.8995, B7.2-cqr 0.8705, B7.2-qgbm 1.0000, B7.3-mag_1d-isotonic <0.0001, B7.3-mag_1d-platt <0.0001, B7.3-mag_7d-isotonic <0.0001, B7.3-mag_7d-platt <0.0001, B7.3-mag_1d_cal-isotonic <0.0001, B7.3-mag_1d_cal-platt <0.0001, B7.4-b 0.0055, B7.4-c 0.0275, B7.4-d 0.0090, B7.4-e 0.0710, B7.4-f <0.0001, B7.4-g 0.0095, B7.4-h 0.9085, B7.4-ii <0.0001, B7.4-iii <0.0001, B7.4-iv <0.0001, B7.4-v 0.0250, B7.5-1h <0.0001, B7.5-4h 0.0305, B7.5-1d <0.0001, B7.5-daily-hl 0.9975, B7.6-allhz <0.0001, B7.6-logistic 1.0000

Deflated Sharpe of the loss-differential series (reported; not a bar for forecast arms): F-VOL:b: DSR 0.000 (N 36, var_sr 0.01165); F-VOL:c: DSR 0.000 (N 36, var_sr 0.01165); F-VOL:d: DSR 0.000 (N 36, var_sr 0.01165); F-VOL:e: DSR 0.000 (N 36, var_sr 0.01165); F-VOL:g: DSR 0.000 (N 36, var_sr 0.01165); F-VOL:g2: DSR 0.000 (N 36, var_sr 0.01165); F-VOL:k: DSR 0.000 (N 36, var_sr 0.01165); F-VOL:h: DSR 0.000 (N 36, var_sr 0.01165); F-VOL:i: DSR 0.000 (N 36, var_sr 0.01165); F-DIST:b: DSR 0.278 (N 65, var_sr 0.00313); F-DIST:c: DSR 0.027 (N 65, var_sr 0.00313); F-DIST:d: DSR 0.134 (N 65, var_sr 0.00313); F-DIST:e: DSR 0.013 (N 65, var_sr 0.00313); F-DIST:f: DSR 0.967 (N 65, var_sr 0.00313); F-DIST:g: DSR 0.084 (N 65, var_sr 0.00313); F-DIST:h: DSR 0.000 (N 65, var_sr 0.00313); F-DIST:ii: DSR 0.968 (N 65, var_sr 0.00313); F-DIST:iii: DSR 0.954 (N 65, var_sr 0.00313); F-DIST:iv: DSR 0.967 (N 65, var_sr 0.00313); F-DIST:v: DSR 0.064 (N 65, var_sr 0.00313).

## S3 (kill-only, descriptive)

Every S3 number is printed beside the contamination discount of D6.3: under the recorded use of the old vault, the null 95th percentile of the best annualized SR is 2.59 and of the best t 2.59 (K = 145); an S3 t below 2.59 is consistent with selection noise. The S3 kill was applied only to arms that met their S1/S2 rule and family condition (only B7.5-4h). Per-arm S3 statistics (the full S3 tables are above):

| arm | S3 statistic | S3 value | S3 DM t | contamination discount (best t, null q95) |
|---|---|---|---|---|
| B7.1-b | QLIKE gain vs har5_cal_bc (1 d; 7 d) | 0.0322; 0.0894 | 1.45; 1.54 | 2.59 |
| B7.1-c | QLIKE gain vs har5_cal_bc (1 d; 7 d) | 0.0046; -0.0022 | 0.36; -0.15 | 2.59 |
| B7.1-d | QLIKE gain vs har5_cal_bc (1 d; 7 d) | -0.0003; 0.0006 | -0.11; 0.14 | 2.59 |
| B7.1-e | QLIKE gain vs har5_cal_bc (1 d; 7 d) | 0.0105; -0.0182 | 1.13; -0.70 | 2.59 |
| B7.1-g | QLIKE gain vs har5_cal_bc (1 d; 7 d) | -0.5449; -0.3275 | -5.89; -1.67 | 2.59 |
| B7.1-g2 | QLIKE gain vs har5_cal_bc (1 d; 7 d) | -0.5779; -0.4474 | -7.60; -2.92 | 2.59 |
| B7.1-k | QLIKE gain vs har5_cal_bc (1 d; 7 d) | -0.2836; -0.3148 | -4.80; -2.72 | 2.59 |
| B7.1-h | QLIKE gain vs har5_cal_bc (1 d; 7 d) | -0.0625; -0.0389 | -2.49; -0.80 | 2.59 |
| B7.1-i | QLIKE gain vs har5_cal_bc (1 d; 7 d) | -0.0494; -0.0260 | -2.18; -0.62 | 2.59 |
| B7.1-j2 | QLIKE gain vs har5_cal_bc (1 d; 7 d) | 0.2245; 0.2332 | 2.25; 1.63 | 2.59 |
| B7.1-j1 | QLIKE gain vs har5_cal_bc (1 d; 7 d) | 0.1205; 0.1963 | 4.73; 2.32 | 2.59 |
| B7.2-t | tick-loss gain vs Gaussian, 1 d (L1%, L2.5%, R99%, R97.5%) | 0.095, 0.011, -0.086, -0.025 | 0.71, 0.65, -0.82, -1.00 | 2.59 |
| B7.2-evt | tick-loss gain vs Gaussian, 1 d (L1%, L2.5%, R99%, R97.5%) | 0.091, 0.014, -0.050, -0.029 | 0.70, 0.53, -0.53, -1.07 | 2.59 |
| B7.2-evt_hmm | tick-loss gain vs Gaussian, 1 d (L1%, L2.5%, R99%, R97.5%) | 0.086, 0.049, -0.051, -0.027 | 0.67, 1.08, -0.60, -0.62 | 2.59 |
| B7.2-cqr | tick-loss gain vs Gaussian, 1 d (L1%, L2.5%, R99%, R97.5%) | -0.023, -0.062, -0.017, -0.025 | -0.27, -1.17, -0.09, -0.25 | 2.59 |
| B7.2-qgbm | tick-loss gain vs Gaussian, 1 d (L1%, L2.5%, R99%, R97.5%) | -0.208, -0.110, 0.025, -0.014 | -1.40, -1.64, 0.22, -0.13 | 2.59 |
| B7.3-mag_1d-isotonic | BSS vs climatology (recalibrated) | 0.2757 | 3.27 | 2.59 |
| B7.3-mag_1d-platt | BSS vs climatology (recalibrated) | 0.2702 | 3.30 | 2.59 |
| B7.3-mag_7d-isotonic | BSS vs climatology (recalibrated) | 0.4112 | 3.65 | 2.59 |
| B7.3-mag_7d-platt | BSS vs climatology (recalibrated) | 0.3986 | 3.55 | 2.59 |
| B7.3-mag_1d_cal-isotonic | BSS vs climatology (recalibrated) | 0.3444 | 4.00 | 2.59 |
| B7.3-mag_1d_cal-platt | BSS vs climatology (recalibrated) | 0.3465 | 4.18 | 2.59 |
| B7.4-b | CRPS gain vs (a) (1 d; 7 d) | 0.0149; 0.0158 | 2.23; 2.10 | 2.59 |
| B7.4-c | CRPS gain vs (a) (1 d; 7 d) | 0.0039; 0.0079 | 1.33; 0.56 | 2.59 |
| B7.4-d | CRPS gain vs (a) (1 d; 7 d) | 0.0058; -0.0054 | 1.17; -0.30 | 2.59 |
| B7.4-e | CRPS gain vs (a) (1 d; 7 d) | 0.0023; -0.0125 | 0.45; -0.66 | 2.59 |
| B7.4-f | CRPS gain vs (a) (1 d; 7 d) | 0.0091; 0.0069 | 2.63; 0.86 | 2.59 |
| B7.4-g | CRPS gain vs (a) (1 d; 7 d) | 0.0083; -0.0016 | 1.45; -0.11 | 2.59 |
| B7.4-h | CRPS gain vs (a) (1 d; 7 d) | 0.0056; 0.0102 | 1.03; 0.37 | 2.59 |
| B7.4-ii | CRPS gain vs (a) (1 d; 7 d) | 0.0094; 0.0082 | 2.65; 1.04 | 2.59 |
| B7.4-iii | CRPS gain vs (a) (1 d; 7 d) | 0.0120; 0.0141 | 2.73; 1.72 | 2.59 |
| B7.4-iv | CRPS gain vs (a) (1 d; 7 d) | 0.0091; 0.0069 | 2.63; 0.86 | 2.59 |
| B7.4-v | CRPS gain vs (a) (1 d; 7 d) | 0.0121; -0.0128 | 1.90; -1.08 | 2.59 |
| B7.5-1h | PID: P(miss|miss), coverage, IS vs R53 | 0.233, 0.799, -0.0105 |  | 2.59 |
| B7.5-4h | PID: P(miss|miss), coverage, IS vs R53 | 0.189, 0.806, -0.0005 |  | 2.59 |
| B7.5-1d | PID: P(miss|miss), coverage, IS vs R53 | 0.263, 0.792, 0.0012 |  | 2.59 |
| B7.5-daily-hl | IS gain vs kHAR; vs kEWMA | -0.0027; 0.0529 | -1.82; 2.61 | 2.59 |
| B7.6-allhz | BSS vs reflection, 1 d horizon | 0.0104 | 1.71 | 2.59 |
| B7.6-logistic | BSS vs allhz, 1 d horizon | -0.0036 | -0.89 | 2.59 |

## Deviations and interpretations (2.14)

- D-B7-1 B7.2 CQR levels. The entry lists 5%, 10%, 90%, 95% quantile regressions, but its pass rule scores VaR at 99% and 97.5% for both tails; those levels cannot be scored from the listed ones. The CQR arm is fitted at the rule's own levels (1%, 2.5%, 97.5%, 99%); the listed levels are also fitted, conformalized and their per-side exceedance rates reported. The quantile GBM uses the same rule levels. The CQR and quantile-GBM arms produce no ES; the ES test (a metric, not part of the pass) is not applicable to them.
- D-B7-2 B7.2 tests at h > 1. Overlapping h-day windows make hits dependent by construction, so the Kupiec, Christoffersen and Acerbi-Szekely tests at 5 and 7 days use non-overlapping origins (every h-th scored origin from the window's first); the exceedance-rate CI uses all origins with the fixed-b HAC of 2.8.
- D-B7-3 Corrected CORP. lib_stats.corp runs PAV over the forecasts in sorted order without pooling ties, so its recalibrated forecast is not a function of p (it matters for B7.6's three-valued level forecasts and slightly for B7.3). b7_forecasts.corp_pooled pools ties (Dimitriadis-Gneiting-Jordan 2021) and decides; lib's numbers are printed beside for B7.3. lib.py was not edited.
- D-B7-4 B7.5 1-day band. rangemodel defines R53 and the tercile band for 1 and 4 hours only. The bot's 1-day band in this entry is the same recipe at 24 hours on the hourly series, made once a day at 00:00 UTC (the power table's "as the 1-h band, daily").
- D-B7-5 Unstated model settings fixed before the run (no search): every walk-forward model refits on the reference's schedule (90 rows, from 730; tail and quantile models from 2014 rows); PID eta = plain ACI's step at a Gaussian score, K_I = 10, C_sat from the authors' public code as recalled (could not be re-read here); scorecaster on (1, 100 sigma, last 3 closed misses, weekend), active from 1,000 pairs (daily 200); ACI band levels clipped to the pool; GARCH 9 starts, EGARCH 27 starts (invertible ends only; a refit with no invertible end keeps the parameters of the previous fit), EGARCH multi-step by 2,000 common Gaussian paths; BOA in the opera form with the gradient trick and 0.99 discounting of regret and V; j1 inputs that do not exist yet are 0 with availability dummies, j2 leaves an input out of a fit until it exists in the training rows; HMM by EM (200 iterations); EVT-HMM components weighted by the posterior state probabilities (a hard assignment was tried on synthetic data and gave an inconsistent mixture: the stress pool was selected on the outcome); the B7.4 member CDF is piecewise linear through the 99 quantiles with exponential tails of 1% mass; BLP fitted by ML from 365 closed pairs; the logistic touch model refits every 90 days from 2017-01-01 with an embargo of ceil(h / 1 day) days; logistic MCB band with 200 resamples.
- D-B7-6 The Acerbi-Szekely p-values simulate each origin's tail beyond VaR as an exponential excess matched to the arm's VaR and ES, not the arm's full predictive tail. This understates the variance of Z2 for heavy tails (too small p); the test is a reported metric only.
- D-B7-7 F-VOL spans batches. B7.1's family condition is decided now only where the bounds agree (Bonferroni over the 33 planned F-VOL arms met = met; Holm among B7.1's 10 passable arms failed = not met); otherwise "pending B8/B9". The F-DIST family is complete inside B7.
- D-B7-8 Stricter readings (as D-L10): B7.1, B7.4 and B7.6 conditions must hold at every horizon they name; B7.2 needs Kupiec, LR_ind and LR_cc and the tick-loss MCS with both benchmarks out in every tail, level and horizon cell; B7.3 needs positive skill of both the raw and the recalibrated source; the B7.4 combiner (i) (= f) is graded under both its candidate rule and the combiner rule (two Holm entries); B7.6's pass is decided on the levels part named in the rule, the dense grid is reported; the B7.1 PBO bar (computed on the 9 full-span arms) is applied to every B7.1 member, j2 included.
- D-B7-9 Daily closes. All daily returns use the engine close (2.2). The B7.1 GARCH arms and the Garman-Klass range use the RV5 day (UTC minutes 00:00..23:59; close = the last 5-minute close), so that the return and RV5 cover the same day; allhz's daily bars are built in the engine-day convention (one minute later than allhz's UTC bars).
- D-B7-11 Failed first launch. The first registered launch (39 arms registered at 23:22:35 UTC, kind test) failed before producing any result: the B7.4/B7.6 worker task could not be sent to a multiprocessing pool (a module object cannot be pickled; development had run the entries one by one, not through the launcher). It was stopped after about a minute; no outcome was printed, written or inspected. The launcher now forks a process that inherits its inputs (tested end to end on synthetic minutes). The first launch's 39 lines got an archived status line, and the run reported here is registered as 39 counted reruns (kind variant, note rerun), so both launches count in N (2.9).
- D-B7-12 Logistic touch fit (bug found after the run; fixed and rerun in fix round 1). The walk-forward logistic of B7.6 used an unsafeguarded Newton iteration; at the 1, 2 and 3 day horizons it diverged on a nearly collinear design (spread vs intercept and availability flag), giving saturated predictions after 2024-09-30. Replaced by a safeguarded ML Newton (minimum-norm step, likelihood line search); every B7.6 arm rerun and counted (2.9, 2.14); the first-run numbers are kept in B7.json (B7.6_first_run) and summarized in the fix-round section; the family tests were recomputed.
- D-B7-10 Download cache and data: no download was needed (Binance BTCUSDT minutes are in alt_day). CEX.IO spreads for B7.6 come from alt_day where available (2024-09-30 on), else 4.4 bp with an availability flag of 0.
- D-B7-13 B7.6 sub-day label closure (bug found by the verifier; fixed and rerun in fix round 2). wf_logit_warm applied lib.closed_pairs to day-floored hourly origins with H = ceil(h / 1 day) = 1, so a refit at 00:00 of day a could train on day a-1 origins whose touch outcome closed up to h hours into day a (2.3 rule 2 broken at each block start). Now a sub-day row trains iff origin time + h <= refit time (lib.closed_pairs, unit 'min'); 19680 rows (summed over sides, horizons and refits) left the training sets, the latest of which had closed 11.0 h after its refit. The daily horizons already closed correctly (an engine day's forecast is made at the next 00:00). Both B7.6 arms were rerun as counted variant trials (2.9, 2.14), the fix-round-1 rows archived; the family tests were recomputed. The effect could only have favoured the logistic; no verdict changed.
- D-B7-14 B7.5 4-hour evaluation phase (interpretation fixed in the code before the run, logged now). PREREG names no evaluation grid for the 4-hour band; the registered evaluation uses the non-overlapping origins at 00, 04, ..., 20 UTC (b7_forecasts.py docstring and run_b75 before the run). The verifier reported that the same forecasts fail the rule at the three other phases and pooled; fix round 2 prints all four phases and the pooled lag-4 statistic beside the registered result (rule met in S1 and S2 by phase: 00 UTC yes, 01 UTC no, 02 UTC no, 03 UTC no; pooled: no), plus PID diagnostics with one more hour of feedback delay and without the scorecaster. The verdict basis is unchanged (nothing re-chosen after outcomes); B7.5-4h is labelled 'rule met only at the pre-set 00 UTC phase; fails at the 01, 02, 03 UTC phases and pooled over the four phases (not robust)'; its consequence is narrowed to a weight-0 band source scored at every phase in the forward vault, and no owner proposal rests on it (a restriction beyond 2.12 that only narrows). The 1-hour band has one non-overlapping grid (every hour); the 1-day band is built once a day at 00:00 UTC (D-B7-4), so it has one phase.
- D-B7-15 B7.5 common origins (interpretation fixed in the code before the run, logged now). An origin is scored only where all four bands (R53, tercile, ACI, PID) exist, so the S1 origins where the tercile band is undefined (fewer than 500 pool samples in the origin's volatility tercile; 2018-03-01..2018-04-17) are dropped for every band: 1h 327, 4h 84, 1d 14 S1 origins. Each band is now also scored on its own origins (B7.5 section); the verdicts are the same on both.
- D-B7-16 B7.5 primary statistic in the register (2.9). The registered rows of B7.5-1h, 4h and 1d had sr = None. sr is now the S2 DM-HLN t of the per-origin interval-score differential R53 - PID at the registered origins (the arm's loss differential against its benchmark, as 2.12 defines the primary statistic; the daily-hl arm already used its DM t vs kHAR). Recorded on counted fix-round-2 variant records (same forecasts, same verdict basis); the registered rows got an archived line.
- D-B7-17 B7.1 j1 / j2 windows. The registered run scored j1 / j2 on S1 = 2020-09-01..2021-12-31 and S2 = 2022-01-01..2025-12-08 (reading the entry's 'evaluated from 2020-09 only' against B7's shared windows), while PREREG 2.3 gives sources built on Binance funding, premium and open interest S1 = 2020-09-01..2023-06-30 and S2 = 2023-07-01..2025-12-08 (B7.2's CQR funding sub-arm used those). Fix round 2 re-evaluated the stored j1 / j2 forecasts on the 2.3 windows (counted variant trials; the registered records stay); j2 fails on both, so no verdict changes (B7.1 section).
- D-B7-18 CORP consistency bands assume independence. The MCB band of corp_pooled (B7.3, B7.6) resamples every outcome as an independent Bernoulli(p). B7.6 has 6 nested level events per origin, hourly origins with horizons up to 12 hours and daily origins with horizons up to 7 days; B7.3's mag_7d labels overlap by 6 days. The bands are therefore too narrow and 'MCB outside the band' overstates the evidence. The pre-set rule is unchanged; for B7.6 a dependence-preserving band (randomized PIT under the recalibrated forecast, circular bootstrap of whole origins) is printed beside it. No verdict rests on the band alone: every B7.3 arm fails 'DSC not lower by more than 5%' in S1, B7.6-allhz fails 'BSS vs logistic, DM p < 0.05' at the sub-day horizons in S2, and B7.6-logistic fails 'Brier below allhz' at every horizon in S1.
- D-B7-19 PID scorecaster sigma (interpretation fixed before the run, logged now). PREREG's scorecaster is 'a linear model of the next nonconformity score on sigma-hat, the last 3 miss flags and weekend'. The implementation uses 100 x the hourly EWMA sigma (lambda 0.94) of hourly log returns, the R53 band's own scale, not the daily HAR sigma-hat that 2.5 defines; it was stated in the code docstring before the run. Not rerun.
- D-B7-20 B7.4 fit start. B7.4's data line says Bitstamp 2016-2025-12-08; the B7.4 quantile and FHS members fit on rows from 2014-01-01 (shared inputs with B7.2, whose data line says 2014; 2014-2017 burn-in with the EWMA sigma-hat of 2.5). D-B7-5 said 'tail and quantile models from 2014 rows' without naming the conflict. Scoring starts on 2018-01-01. Not rerun: in S2 at 1 day, where the 2014-2015 rows are a small share of each fit's training sample, every B7.4 candidate's worst volatility tercile is outside [0.78, 0.82] (b 0.856, c 0.756, d 0.747, e 0.881, f 0.841, g 0.701, h 0.760).

## Trial records (2.9)

39 counted arms registered before the run (kind variant, the rerun of the failed first launch of D-B7-11, whose 39 kind-test lines are archived; family F-VOL for B7.1, F-DIST for B7.2-B7.6), each with ran and then passed / failed (sr = its S2 DM-type t where one exists; n = S2 origins); fix round 1 added 2 counted B7.6 reruns and archived the superseded B7.6 rows; vault_open lines "research_V0.11 B7" and "research_V0.11 B7 fix round 1"; fix round 2 added 7 counted variant trials: the B7.6 reruns of D-B7-13 (allhz, logistic; the fix-round-1 B7.6 rows archived), the B7.5 re-evaluations of 1h, 4h and 1d (same forecasts and verdict basis, now with sr = the S2 DM-HLN t of the per-origin interval-score differential R53 - PID, D-B7-16; the registered B7.5 rows archived as superseded) and the j1 / j2 re-evaluations on the 2.3 windows (D-B7-17; the registered j1 / j2 rows stay), and the vault_open line "research_V0.11 B7 fix round 2". The table shows the record in force for each arm (fix-round keys where superseded) and the two 2.3-window j records. The 5 V0.06 test 6 trials and mag_1d / mag_7d enter N through trials.BACKFILL (magnitude) and are not registered again; C11's 3 trials were registered by batch L.

| arm | key (first 16) | status | sr | n | note |
|---|---|---|---|---|---|
| B7.1-b | d125d73745efb60c | failed | -0.805 | 1437 | fail: S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, S2_h1_mcs_in_ref_out, S2_h1_gain_ge_3pct, S2_h7_mcs_in_ref_out, pbo_h7_lt_0.5 |
| B7.1-c | dbf339b9b37a22c1 | failed | -0.228 | 1437 | fail: S1_h7_mcs_in_ref_out, S2_h1_mcs_in_ref_out, S2_h1_gain_ge_3pct, S2_h7_mcs_in_ref_out, S2_h7_gain_ge_3pct, pbo_h7_lt_0.5 |
| B7.1-d | dc11335a479d0188 | failed | -1.274 | 1437 | fail: S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, S2_h1_mcs_in_ref_out, S2_h1_gain_ge_3pct, S2_h7_mcs_in_ref_out, S2_h7_gain_ge_3pct, pbo_h7_lt_0.5 |
| B7.1-e | 91883fc1d95d0e33 | failed | -0.528 | 1437 | fail: S1_h1_gain_ge_3pct, S1_h1_seen_dm_t_ge_3.8, S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, S1_h7_seen_dm_t_ge_3.8, S2_h1_mcs_in_ref_out, S2_h1_gain_ge_3pct, S2_h1_seen_dm_t_ge_3.8, S2_h7_mcs_in_ref_out, S2_h7_gain_ge_3pct, S2_h7_seen_dm_t_ |
| B7.1-g | 83ccf7d5b3049aec | failed | -8.016 | 1437 | fail: S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, S2_h1_mcs_in_ref_out, S2_h1_gain_ge_3pct, S2_h7_mcs_in_ref_out, S2_h7_gain_ge_3pct, pbo_h7_lt_0.5 |
| B7.1-g2 | 3ec00315598cd110 | failed | -8.770 | 1437 | fail: S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, S2_h1_mcs_in_ref_out, S2_h1_gain_ge_3pct, S2_h7_mcs_in_ref_out, S2_h7_gain_ge_3pct, pbo_h7_lt_0.5 |
| B7.1-k | 8baaa87963461a4f | failed | -7.861 | 1437 | fail: S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, S2_h1_mcs_in_ref_out, S2_h1_gain_ge_3pct, S2_h7_mcs_in_ref_out, S2_h7_gain_ge_3pct, pbo_h7_lt_0.5 |
| B7.1-h | e27913f3b8c3859b | failed | -3.206 | 1437 | fail: S1_h7_mcs_in_ref_out, S2_h1_mcs_in_ref_out, S2_h1_gain_ge_3pct, S2_h7_mcs_in_ref_out, S2_h7_gain_ge_3pct, pbo_h7_lt_0.5 |
| B7.1-i | 4210509bbd550fc2 | failed | -2.999 | 1437 | fail: S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, S2_h1_mcs_in_ref_out, S2_h1_gain_ge_3pct, S2_h7_mcs_in_ref_out, S2_h7_gain_ge_3pct, pbo_h7_lt_0.5 |
| B7.1-j1 | dee6c73139143db1 | failed | 7.819 | 1437 | cannot pass (j2 baseline only, PREREG B7.1) |
| B7.1-j2 | eb7c7591bcb162f6 | failed | 3.058 | 1437 | fail: S1_h1_mcs_in_ref_out, S1_h1_gain_ge_3pct, S1_h1_j2_beats_j1, S1_h7_mcs_in_ref_out, S1_h7_gain_ge_3pct, S1_h7_j2_beats_j1, S2_h1_j2_beats_j1, S2_h7_j2_beats_j1, pbo_h7_lt_0.5 |
| B7.2-t | fe85e89e5b57287d | failed | 0.133 | 1437 | rule not met |
| B7.2-evt | 79aa5d1f5a0ed6ef | failed | 0.103 | 1437 | rule not met |
| B7.2-evt_hmm | 713f02587cdd514e | failed | 0.148 | 1437 | rule not met |
| B7.2-cqr | a7956a3134e1c509 | failed | -1.353 | 1431 | rule not met |
| B7.2-qgbm | 3880dd2dc0e2d911 | failed | -2.103 | 1437 | rule not met |
| B7.3-mag_1d-isotonic | dce9239fb390280a | failed | 5.072 | 1437 | rule not met |
| B7.3-mag_1d-platt | 8750d8e9a58144b2 | failed | 5.362 | 1437 | rule not met |
| B7.3-mag_7d-isotonic | cdd880afb9b1cd9f | failed | 3.958 | 1431 | rule not met |
| B7.3-mag_7d-platt | 97a5a89f3bf8686d | failed | 4.039 | 1431 | rule not met |
| B7.3-mag_1d_cal-isotonic | 8ad0a8f80ed0a90a | failed | 7.941 | 1437 | rule not met |
| B7.3-mag_1d_cal-platt | 3c64f261cf6cb6b5 | failed | 8.139 | 1437 | rule not met |
| B7.4-b | 8e441fb58ae7aa58 | failed | 4.510 | 1437 | rule not met |
| B7.4-c | 1f800c1f5d1e55e7 | failed | 3.292 | 1437 | rule not met |
| B7.4-d | 7218d6787ee28a3b | failed | 3.697 | 1437 | rule not met |
| B7.4-e | dbfbf5645b4e0f28 | failed | 2.703 | 1437 | rule not met |
| B7.4-f | 103ec4d9f621e0f5 | failed | 5.966 | 1437 | rule not met |
| B7.4-g | d206d25fc08d6c63 | failed | 3.707 | 1437 | rule not met |
| B7.4-h | 7625d12b7e5dd18d | failed | 0.318 | 1437 | rule not met |
| B7.4-ii | 0719f7855d3e8aa7 | failed | 5.992 | 1437 | rule not met |
| B7.4-iii | 63cdc971d46c8035 | failed | 6.138 | 1437 | rule not met |
| B7.4-iv | 16eea2545c802251 | failed | 5.964 | 1437 | rule not met |
| B7.4-v | 32566be82299c296 | failed | 3.750 | 1437 | rule not met |
| B7.5-1h | 337dfffb954a2e6a | failed | 13.087 | 34512 | rule not met (fix round 2 re-evaluation) |
| B7.5-4h | 8445c70dd1dcf68d | passed | 2.809 | 8628 | rule met; rule met only at the pre-set 00 UTC phase; fails at the 01, 02, 03 UTC phases and pooled over the four phases (not robust) (fix round 2 re-evaluation) |
| B7.5-1d | bd2ce52743951eed | failed | 6.036 | 1438 | rule not met (fix round 2 re-evaluation) |
| B7.5-daily-hl | b01b3273bbe670be | failed | -0.951 | 1437 | rule not met |
| B7.6-allhz | 99ee6de7121c4d95 | failed | 4.790 | 1437 | rule not met (fix round 2 rerun) |
| B7.6-logistic | a326f2c765e93926 | failed | -3.224 | 1437 | rule not met (fix round 2 rerun) |
| B7.1-j1 (2.3 windows) | d31aa16430fcac2f | failed | 9.433 | 891 | cannot pass (j2 baseline only, PREREG B7.1) on the 2.3 windows; rule not met (fix round 2 re-evaluation; the registered-window record stays) |
| B7.1-j2 (2.3 windows) | 264e1fc26794057f | failed | 3.937 | 891 | fail on the 2.3 windows; rule not met (fix round 2 re-evaluation; the registered-window record stays) |

## Files

- research_V0.11/b7_forecasts.py, b7_report.py; cache/B7_snapshot/ (allhz.py, rangemodel.py)
- out/B7/: B7.json (all numbers), RESULTS_B7.md, run_log.txt, B7_snapshot.sha256, B7_1_forecasts_h1.csv.gz, B7_1_forecasts_h7.csv.gz, B7_2_var.csv.gz, B7_4_crps.csv.gz, B7_5_misses.csv.gz (registered origins), B7_5_4h_all_origins.csv.gz (fix round 2: per-origin misses of R53, tercile, ACI, PID and the three PID diagnostics on every hourly origin of the 4-hour band, with its phase)
- out/trials.jsonl: 39 kind-test lines of the failed first launch (registered, archived), 39 counted reruns (variant: registered, ran, passed / failed), 2 counted B7.6 fix-round-1 reruns (the superseded B7.6 rows archived), 7 counted fix-round-2 variant trials (B7.6 x 2, B7.5 x 3, B7.1 j x 2; superseded rows archived as listed above), 3 vault_open lines
