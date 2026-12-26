# RESULTS_B2: batch B2, crash model, crypto flags and the Crypto Carry replication (research_V0.11)

PREREG.md SHA-256 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab (unchanged; out/prereg.sha256; checked before the run and after it: 2b8d6648194dc2bf...). Registered run 2026-12-17T02:40:15Z to 2026-12-17T02:40:26Z UTC (0.9 minutes, one process). Code: b2_crash.py (run), b2_report.py (this file); b1_crash.py (B1's Layer 0, panel and cluster helpers, imported unchanged); lib.py, lib_stats.py, lib_engine.py of batch L (not edited). Code SHA-256 (first 12 hex): lib.py 1bd103fe755d, lib_stats.py 369b25b70471, lib_engine.py 0c0075eeccf5, b1_crash.py 89854ab46e6f, b2_crash.py 2207d98641ca, magnitude.py 39e7e98387e3, histstore.py a256edc9792b, trials.py 617a975b72f5.

**Fix round 1** (adversarial verifier, 4 minor findings; Verification log below): b2_fix1.py, one counted run on real data 2026-12-17T03:07:07Z to 2026-12-17T03:07:17Z UTC (PREREG.md SHA-256 before and after: 2b8d6648194dc2bf... / 2b8d6648194dc2bf..., unchanged). b2_crash.py: docstring corrected only (SHA-256 now 0acfbb35beb5, registered 2207d98641ca; docstring-free AST hash 3959f5b0cfde = registered 3959f5b0cfde); b2_fix1.py 5865781a1752. 4 counted variant trials (F-CRASH); no vault_open: no S3 outcome enters any fix-round number (the close is cut at 2025-12-08 for B2.4; only S1/S2 blocks of B2.1 are used). The registered numbers below are unchanged; fix-round additions are marked.

Family F-CRASH. Program FDR (D6.4, gate as written, Holm primary) 0.000, FWER 0.000 (out/D6/program_fdr.json), printed beside every family verdict; D6.4's tighter gate does not apply. The registry stays on the engine close (L.1 failed; coordinator decision D-L19): every BTC crash result below prints the registry's borderline set (+-0.25% of a threshold) beside it. Every S3 number is read with the D6.3 contamination discount: an S3 t below 2.59 (K = 145; 2.49 at K = 78) is consistent with selection noise.

## Verdict

| arm | hypothesis | label (power table) | power at delta* | rule met | S3 | status | key numbers |
|---|---|---|---|---|---|---|---|
| B2.1-F7 | crash_tail_model-H4 | descriptive-shadow | 0.000 | no | not reached (rule not met); combined: same sign; F1: S3 kill not applicable; F2: same sign | **failed** | S1 dLS -0.00307 (95% CI [-0.01013, 0.00188], family Holm p 1.0000, slope 0.59); S2 dLS +0.00192 (95% CI [-0.00076, 0.00617], family Holm p 1.0000, slope 0.46); pooled t -0.41 (hurdle 3.8); calibration not established |
| B2.1-F30 | crash_tail_model-H4 | descriptive-shadow | 0.000 | no | not reached (rule not met); combined: contradicted in S3; F1: S3 kill not applicable; F2: contradicted in S3 | **failed** | S1 dLS -0.01286 (95% CI [-0.03050, -0.00000], family Holm p 1.0000, slope -0.02); S2 dLS +0.00124 (95% CI [-0.01088, 0.01217], family Holm p 1.0000, slope 1.55); pooled t -1.26 (hurdle 3.8); calibration not established |
| B2.2-BTC-skew1m | derivatives_positioning-H12V | descriptive-shadow | 0.099 | no | not reached (rule not met); same sign | **failed** | slope -0.1040 (HAC SE 0.1681, p HAC 0.5396, p boot 0.4607, n 46); Holm-2 p 0.5396, Holm-4 p 1.0000; ETH slope +0.1533 |
| B2.2-BTC-ret1m | derivatives_positioning-H12V | cannot pass (report-only) | n/a | no | not reached (rule not met) | **failed** (report-only: the return regressions cannot pass on their own (PREREG B2.2)) | slope +0.0238 (HAC SE 0.0377, p HAC 0.5316, p boot 0.6567, n 46); Holm-4 p 1.0000 |
| B2.2-ETH-skew1m | derivatives_positioning-H12V | kill-only check (no pass rule) | n/a | no | not reached (rule not met) | **failed** (kill-only sign check (no pass rule): not negative, kills a BTC skew pass at this horizon) | slope +0.1533 (HAC SE 0.1020, p HAC 0.1401, p boot 0.3003, n 46) |
| B2.2-BTC-skew3m | derivatives_positioning-H12V | descriptive-shadow | 0.101 | no | not reached (rule not met); same sign | **failed** | slope +0.7066 (HAC SE 0.3776, p HAC 0.0840, p boot 0.2232, n 15); Holm-2 p 0.4463, Holm-4 p 0.8926; ETH slope +0.2738 |
| B2.2-BTC-ret3m | derivatives_positioning-H12V | cannot pass (report-only) | n/a | no | not reached (rule not met) | **failed** (report-only: the return regressions cannot pass on their own (PREREG B2.2)) | slope +0.2360 (HAC SE 0.1848, p HAC 0.2239, p boot 0.3295, n 15); Holm-4 p 0.9886 |
| B2.2-ETH-skew3m | derivatives_positioning-H12V | kill-only check (no pass rule) | n/a | no | not reached (rule not met) | **failed** (kill-only sign check (no pass rule): not negative, kills a BTC skew pass at this horizon) | slope +0.2738 (HAC SE 0.3591, p HAC 0.4593, p boot 0.5971, n 15) |
| B2.3 | onchain_valuation-H1 | descriptive-shadow | 0.010 | no | not reached (rule not met); vs base: same sign; vs price-only: same sign | **failed** | S1 BSS vs base -0.0207 (p 0.5451), vs price-only +0.0390 (p 0.2531), family Holm p 1.0000; S2 BSS vs base -0.0226 (p 0.5747), vs price-only +0.1926 (p 0.0030), family Holm p 1.0000 |
| B2.4-A | sentiment_attention_news-H2 | descriptive-shadow | 0.378 | no | not reached (rule not met); S3 kill not applicable (no joint-flag day in S3) | **failed** | S1 R_base 1.61 (CI [1.04, 1.89], 31 events on 39 days, 8 blocks), R_match 1.59 (CI [0.71, 2.45]); S2 R_base 1.21 (CI [0.00, 2.07], 7 events on 12 days, 2 blocks), R_match 0.68 (CI [0.37, 1.17]); Holm-2 p 1.0000, F-CRASH ratio-member Holm p 1.0000 (fix round 1) |
| B2.4-A (from-origin event, co-primary; fix round 1) | sentiment_attention_news-H2 | descriptive-shadow (the power table's base rate is the from-origin event's) | 0.378 | no | not reached (rule not met); S3 kill not applicable (no joint-flag day in S3, from the flags alone) | **failed** (fails under both event definitions) | S1 R_base 1.12 (CI [0.24, 1.53], 14 events on 39 days, 8 blocks), R_match 5.03 (CI [0.60, 10.53]); S2 R_base 0.00 (CI [0.00, 0.00], 0 events on 12 days, 2 blocks), R_match 0.00 (CI [0.00, 0.00]); family p (F-CRASH ratio-member Holm) 1.0000 |
| B2.4-B | sentiment_attention_news-H2 | descriptive-shadow | 0.173 | no | not reached (rule not met); S3 kill not applicable (no joint-flag day in S3) | **failed** | S1 R_base 1.90 (CI [1.71, 2.03], 56 events on 60 days, 8 blocks), max single 1.91; S2 R_base 1.15 (CI [0.00, 1.65], 10 events on 18 days, 5 blocks), max single 1.38; Holm-2 p 1.0000, F-CRASH ratio-member Holm p 1.0000 (fix round 1); pooled log-ratio t 5.88 (hurdle 3.8) |
| B2.4-B (from-origin event, co-primary; fix round 1) | sentiment_attention_news-H2 | descriptive-shadow (the power table's base rate is the from-origin event's) | 0.173 | no | not reached (rule not met); S3 kill not applicable (no joint-flag day in S3, from the flags alone) | **failed** (fails under both event definitions) | S1 R_base 1.48 (CI [0.80, 2.63], 28 events on 60 days, 8 blocks), max single 1.53; S2 R_base 0.19 (CI [0.00, 0.83], 1 event on 18 days, 5 blocks), max single 0.48; family p (F-CRASH ratio-member Holm) 1.0000; pooled log-ratio t 0.53 (hurdle 3.8) |

Program FDR (D6.4, gate as written, Holm primary) 0.000, FWER 0.000 (out/D6/program_fdr.json), printed beside every family verdict; D6.4's tighter gate does not apply.

- B2.2 entry verdict: **does not replicate** (Crypto Carry Table 8, post-publication, 2022-02..2025-12-08).
- Arms whose pass depends on the Holm reading (B2-wide Holm >= 0.05): none.
- S3 kill labels apply only to arms whose rule was met (2.3); for the other arms the S3 numbers are reported in their sections and decide nothing.
- **B2.4 event definition (fix round 1; D-B2-8, D-B2-16, D-B2-19).** The entry writes only 'drawdown >= 15% within 30 days'. The registered primary event is the peak-to-trough drawdown (B2.3's wording); the power table (b_L.py dd_rate, out/L/setup.json DD15_30) and 2.7's fixed events use the drop from the origin. Both are now co-primary (the 'from-origin event' rows above), each against its own expanding base rate (mean in S1 / S2: peak-to-trough 0.512 / 0.495, from-origin 0.335 / 0.309). R_base(J) in S1 / S2: peak-to-trough 1.61 / 1.21 (A) and 1.90 / 1.15 (B); from-origin 1.12 / 0.00 (A) and 1.48 / 0.19 (B). The registered reference column (0.73 / 0.00 and 0.95 / 0.12) divided from-origin events by the peak-to-trough base rate and is superseded (D-B2-16). With the right base both definitions put S1 above 1 (the from-origin CIs include 1) and they part in S2, where the from-origin ratios are below 1 (A: 0 events on 12 J_A days in 2 blocks, a degenerate bootstrap CI; B: 1 event on 18 J_B days). **The sign of the S2 effect depends on the event definition, so an R_base above 1 under the peak-to-trough event must not be read as evidence that euphoria plus attention (A) or attention plus carry (B) raises crash risk.** Neither definition meets B2.4's rule in either arm, so the verdicts (failed, failed) do not depend on the definition.
- B2.4-B clears the seen hurdle under the peak-to-trough event (pooled t of log R_base 5.88 >= 3.8, driven by S1), but not under the from-origin event (t 0.53), and fails its window conditions: S2 R_base 1.15 with a CI that includes 1, and the joint flag is not above the larger single flag in S1 (1.897 vs 1.905) or S2 (1.153 vs 1.380). A hurdle met alone is not support (2.8).
- B2.3: the valuation model does not beat the expanding base rate in either window (BSS -0.0207 in S1, -0.0226 in S2), although it beats the price-only model in S2 (BSS +0.1926, one-sided p 0.0030); the pass needs both benchmarks in both windows.
- B2.2: post-publication BTC skew slopes are -0.104 (1 month, the paper's sign, p 0.540) and +0.707 (3 months, the opposite sign); the paper's OKEx in-sample values are -0.21 and -0.14. ETH slopes are +0.153 and +0.274. A failed replication (decay or no effect) is the recorded result.
- PREREG.md SHA-256 after the run: 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab (unchanged).

## Verification log

Adversarial verification of the registered run: 4 findings, all minor. While fixing finding 1 the implementer found a bug in a reference column of the registered B2.4 tables (1b). Each item and what was done (fix round 1, b2_fix1.py):

| # | severity | finding | outcome | what was done |
|---|---|---|---|---|
| 1 | minor | B2.4's primary event is the peak-to-trough drawdown (D-B2-8), while the power table (b_L.py dd_rate, out/L/setup.json DD15_30) and 2.7's fixed events use the drop from the origin; the headline R_base values change direction with the definition (registered 1.61 / 1.21 (A), 1.90 / 1.15 (B) against the from-origin reference 0.73 / 0.00, 0.95 / 0.12) | **fixed** (both B2.4 arms rerun under the from-origin event: 2 counted variant trials) | The from-origin event is co-primary in the verdict table, with full inference against its own base rate (D-B2-19): R_base S1 / S2 1.12 / 0.00 (A), 1.48 / 0.19 (B); B2.4-B's pooled t 0.53 (5.88 under peak-to-trough). The verdict notes now say that the sign of the S2 effect depends on the definition and that R_base above 1 is not evidence that euphoria plus attention raises crash risk. Neither definition meets the rule: B2.4-A failed, B2.4-B failed (unchanged). The registered peak-to-trough numbers were recomputed by the same code path with 0 differences. |
| 1b | minor (found in fix round 1) | The registered column 'ref: from-origin R_base' divided from-origin events by the expected count under the peak-to-trough base rate (mean base in S1 0.512 against 0.335 for the from-origin event), so the reference values (which the verifier reproduced) were too low, and part of the reported change of direction came from this denominator | **fixed** (D-B2-16) | Reproduced exactly, then replaced by the co-primary evaluation. With the right base both definitions give R_base above 1 in S1 (the from-origin CIs include 1); they part only in S2. The column decided nothing; it stays in the B2.4 tables labelled superseded. |
| 2 | minor | B2.4's family correction is Holm over its own 2 arms, more lenient than 2.8's rule that ratio members enter F-CRASH through Holm | **accepted; logged as a deviation** (D-B2-17), family-wide Holm printed | Holm over F-CRASH's 15 ratio and slope members and over all 23 F-CRASH arms (the from-origin variants included; B1.3 and B8.4's not-yet-run tail arm at p = 1): B2.4-A 1.000 / 1.000, B2.4-B 1.000 / 1.000, from-origin 1.000 / 1.000 (A) and 1.000 / 1.000 (B). B2.4's fix-round family p is the larger of Holm-2 and the 15-member Holm. No verdict changes. Later batches: B8.4's tail arm should enter the 15-member family. |
| 3 | minor | B2.1's secondary metric 'Brier reliability by era' was reported per window only, and the omission was not logged | **fixed** (D-B2-18; 2 counted variant trials, an identical recomputation) | Brier decomposition by BTC era (2018-21, 2022-23, 2024-01-11 onward, inside 2020-09-01..2025-12-08), pooled and per asset, in the B2.1 sections. The rebuilt blocks are identical to the registered run (dLS against b2_series.csv max abs difference 5.0e-11, the CSV's 10-digit rounding; Brier decompositions against B2.json 0.0e+00; BTC Layer 0 identical to B1's file). Reliability arm / Layer 0 by era: F7 0.0108 / 0.0073, 0.0043 / 0.0021, 0.0072 / 0.0103; F30 0.0490 / 0.0583, 0.0132 / 0.0125, 0.0071 / 0.0057. No pass depends on it. |
| 4 | minor | b2_crash.py's docstring gave the wrong ETH Layer 0 seeds (20261237 / 20261260; the code uses 20261244 / 20261267) | **fixed** (D-B2-20; documentation only) | Docstring corrected. The code's docstring-free AST hash equals the registered file's (3959f5b0cfde); the file's SHA-256 is now 0acfbb35beb5 (registered 2207d98641ca). No number changes. |

Seen in passing (for the coordinator and batch L; nothing changed here): the power table's base rate for B2.3 (DD30_90 in b_L.py dd_rate) is also the drop from the origin, while B2.3 writes 'peak-to-trough drawdown >= 30%'. B2.3 is scored on the peak-to-trough event as written; its power-table label (descriptive-shadow) stays as hashed, since no label changes after an outcome is seen (2.8). B2.3 failed on its point estimates (BSS against the base rate below 0 in S1 and S2), so the label decides nothing.

Final arm verdicts after fix round 1: B2.1-F7 failed, B2.1-F30 failed, B2.2 skew and return arms failed (does not replicate; ETH arms kill-only), B2.3 failed, B2.4-A failed and B2.4-B failed, each under both event definitions. Nothing changed from the registered run.

## Family tests (F-CRASH)

BTC forecast members of F-CRASH in B1 and B2 (mean loss statistics), per window, each member on its own window (2.8). Holm is primary (D6.2), StepM the cross-check (5,000 stationary-bootstrap draws on the union of block dates; B2.3 as 90-day block means of its two Brier differentials, its StepM p the larger). One-sided p: B1 members from out/B1/B1.json; B2.1 the cluster-bootstrap P*(dLS <= 0); B2.3 the larger of its two block-bootstrap P*(BSS <= 0).

| window | member | one-sided p | Holm (7 members) | StepM t | StepM adjusted p |
|---|---|---|---|---|---|
| S1 | B1.1-F3F4 | 0.3597 | 1.0000 | 0.74 | 0.8456 |
| S1 | B1.1-F4b | 0.9986 | 1.0000 | -2.33 | 0.9970 |
| S1 | B1.2-bottom | 0.2342 | 1.0000 | 1.03 | 0.6396 |
| S1 | B1.2-top | 0.8712 | 1.0000 | -1.03 | 0.9970 |
| S1 | B2.1-F7 | 0.8640 | 1.0000 | -0.98 | 0.9970 |
| S1 | B2.1-F30 | 0.9926 | 1.0000 | -1.39 | 0.9970 |
| S1 | B2.3 | 0.5451 | 1.0000 | -0.18 | 0.9906 |
| S2 | B1.1-F3F4 | 1.0000 | 1.0000 | -2.36 | 1.0000 |
| S2 | B1.1-F4b | 1.0000 | 1.0000 | -1.63 | 0.9998 |
| S2 | B1.2-bottom | 0.6481 | 1.0000 | -0.71 | 0.9990 |
| S2 | B1.2-top | 0.9174 | 1.0000 | -1.82 | 1.0000 |
| S2 | B2.1-F7 | 0.1804 | 1.0000 | 0.96 | 0.6638 |
| S2 | B2.1-F30 | 0.4765 | 1.0000 | 0.23 | 0.9434 |
| S2 | B2.3 | 0.5747 | 1.0000 | -0.09 | 0.9990 |

Holm-entering members (2.8: slopes and ratios):

| arm | own p | Holm (entry family) | Holm (cross-check) | B2-wide Holm (7 arms that can pass) | F-CRASH ratio/slope-member Holm (15; fix round 1) | F-CRASH-wide Holm (23; fix round 1) |
|---|---|---|---|---|---|---|
| B2.2-BTC-skew1m | 0.5396 | 0.5396 (2 skew arms) | 1.0000 (4 BTC regressions) | 1.0000 | 1.0000 | 1.0000 |
| B2.2-BTC-skew3m | 0.2232 | 0.4463 (2 skew arms) | 0.8926 (4 BTC regressions) | 1.0000 | 1.0000 | 1.0000 |
| B2.2-BTC-ret1m | 0.6567 | (report-only) | 1.0000 (4 BTC regressions) | (cannot pass) | 1.0000 | 1.0000 |
| B2.2-BTC-ret3m | 0.3295 | (report-only) | 0.9886 (4 BTC regressions) | (cannot pass) | 1.0000 | 1.0000 |
| B2.4-A | 0.7694 | 1.0000 (2 B2.4 arms; registered, D-B2-17) | | 1.0000 | 1.0000 | 1.0000 |
| B2.4-A (from-origin, co-primary) | 0.6795 | | | | 1.0000 | 1.0000 |
| B2.4-B | 0.7021 | 1.0000 (2 B2.4 arms; registered, D-B2-17) | | 1.0000 | 1.0000 | 1.0000 |
| B2.4-B (from-origin, co-primary) | 0.1832 | | | | 1.0000 | 1.0000 |
| B2.1-F7 | 0.8640 (largest over S1, S2) | (BTC-member Holm above) | | 1.0000 | - | 1.0000 |
| B2.1-F30 | 0.9926 (largest over S1, S2) | (BTC-member Holm above) | | 1.0000 | - | 1.0000 |
| B2.3 | 0.5747 (largest over S1, S2) | (BTC-member Holm above) | | 1.0000 | - | 1.0000 |

Fix round 1 (D-B2-17): the two family-wide readings use each arm's own p (B1: B1.json H.raw_p; B1.3 has no p (tolerance rule): 1; B2.1, B2.3: the largest one-sided p over S1, S2; B2.2: the arm p (max of HAC and bootstrap); B2.4: the largest over windows and comparisons; the tail arm of B8.4 has not run: 1 (conservative)). Ratio/slope members: B1.4-drop3sd-E7, B1.4-drop3sd-E30, B1.4-oiflush-E7, B1.4-oiflush-E30, B2.2-BTC-skew1m, B2.2-BTC-skew3m, B2.2-BTC-ret1m, B2.2-BTC-ret3m, B2.2-ETH-skew1m, B2.2-ETH-skew3m, B2.4-A, B2.4-B, B8.4-tail (not yet run), B2.4-A-fromorigin, B2.4-B-fromorigin. Every member of the 23: B1.1-F3F4 0.1900, B1.1-F4b 0.0004, B1.2-bottom 0.2667, B1.2-top 0.2595, B1.3 1.0000, B1.4-drop3sd-E7 0.3763, B1.4-drop3sd-E30 0.7223, B1.4-oiflush-E7 1.0000, B1.4-oiflush-E30 0.0016, B2.1-F7 0.8640, B2.1-F30 0.9926, B2.2-BTC-skew1m 0.5396, B2.2-BTC-skew3m 0.2232, B2.2-BTC-ret1m 0.6567, B2.2-BTC-ret3m 0.3295, B2.2-ETH-skew1m 0.3003, B2.2-ETH-skew3m 0.5971, B2.3 0.5747, B2.4-A 0.7694, B2.4-B 0.7021, B8.4-tail (not yet run) 1.0000, B2.4-A-fromorigin 0.6795, B2.4-B-fromorigin 0.1832. Members with an F-CRASH-wide Holm p below 0.05: B1.1-F4b 0.0092, B1.4-oiflush-E30 0.0352 (B1 arms whose B1 verdict, failed, rests on other conditions); no B1 or B2 verdict changes.

## B2.1 crash_tail_model-H4: unified crypto crash model (Layer 0 + F1 + F2), BTC and ETH pooled

Layer 0 = filtered historical simulation (BTC: lib.sigma_hat, identical to out/B1/btc_layer0_flags.csv; ETH: EWMA sigma-hat); B1.3 failed, so no recalibration. Arm: logit P0 + 0.4 x (F1 + F2). Non-overlapping 7- or 30-day blocks per asset and window; dLS = mean log-score difference (arm - Layer 0); date-cluster bootstrap (5,000 draws; clusters shared across BTC and ETH). Pass in S1 and S2: dLS > 0 with the 95% CI excluding 0, family Holm p < 0.05, calibration slope point in [0.7, 1.3] with its 90% CI not excluding 1; pooled S1 + S2 t >= 3.8 (seen); S3 kill.
Layer 0 check: identical to out/B1/btc_layer0_flags.csv (L0_F7, L0_F30). ETH Layer 0 first value: {'F7': '2018-09-01', 'F30': '2018-09-01'}.

### B2.1-F7

| window | blocks (BTC / ETH) | events (episodes) | flag active (any / F1 / F2) | dLS | 95% CI | two-sided p | one-sided p | family Holm p | Brier skill | calib slope (90% CI) | established |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | 294 (147 / 147) | 53 (10) | 0.085 / 0.058 / 0.027 | -0.00307 | [-0.01013, 0.00188] | 0.2723 | 0.8640 | 1.0000 | -0.0104 | 0.59 [0.23, 0.95] | no |
| S2 | 254 (127 / 127) | 25 (6) | 0.067 / 0.031 / 0.035 | +0.00192 | [-0.00076, 0.00617] | 0.3607 | 0.1804 | 1.0000 | +0.0034 | 0.46 [0.16, 0.76] | no |
| S3 | 104 (52 / 52) | 15 (5) | 0.048 / 0.000 / 0.048 | +0.00416 | [-0.00225, 0.01513] | 0.6951 | 0.3475 | - | +0.0067 | n/a (-) | - |

Pooled S1 + S2: 548 blocks, 78 events, dLS -0.00076 (SE 0.00186), t -0.41 (seen hurdle 3.8: no).

Per asset (dLS mean, blocks, events, blocks with an active flag):
- S1: BTC -0.00529 (147 blocks, 21 events, 17 active); ETH -0.00085 (147 blocks, 32 events, 8 active)
- S2: BTC +0.00132 (127 blocks, 5 events, 7 active); ETH +0.00253 (127 blocks, 20 events, 10 active)
- S3: BTC +0.00500 (52 blocks, 5 events, 2 active); ETH +0.00333 (52 blocks, 10 events, 3 active)

Brier decomposition (arm / Layer 0): S1 reliability 0.00446 / 0.00252, resolution 0.00548 / 0.00487; S2 reliability 0.00487 / 0.00720, resolution 0.00736 / 0.00967

Brier reliability by era (fix round 1, D-B2-18): the registered S1 and S2 blocks by origin (2022-23 holds blocks of both windows), BTC and ETH pooled; Murphy decomposition, 10 equal-width bins; arm / Layer 0. Descriptive: no pass depends on it.

| era | blocks (BTC / ETH) | span of origins | windows | events (episodes) | flag active | mean p arm / L0 | observed rate | reliability arm / L0 | resolution arm / L0 | Brier arm / L0 | reliability BTC arm / L0 | reliability ETH arm / L0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2018-21 | 140 (70 / 70) | 2020-09-01..2021-12-28 | S1 | 25 (6) | 0.121 | 0.2468 / 0.2355 | 0.1786 | 0.01085 / 0.00732 | 0.00470 / 0.00352 | 0.15477 / 0.15141 | 0.01734 / 0.01198 | 0.01116 / 0.01147 |
| 2022-23 | 208 (104 / 104) | 2022-01-04..2023-12-30 | S1, S2 | 30 (6) | 0.038 | 0.1293 / 0.1268 | 0.1442 | 0.00433 / 0.00205 | 0.01307 / 0.01126 | 0.11464 / 0.11475 | 0.00499 / 0.00512 | 0.00588 / 0.00588 |
| 2024-01-11 onward | 198 (99 / 99) | 2024-01-13..2025-11-29 | S2 | 23 (5) | 0.086 | 0.1064 / 0.1020 | 0.1162 | 0.00715 / 0.01029 | 0.00981 / 0.01295 | 0.10162 / 0.10201 | 0.00012 / 0.00052 | 0.01434 / 0.02006 |

Blocks in no era (origin 2024-01-01..2024-01-10): 2 (2024-01-06).

Conditions: S1 CI excl 0 no, family no, calibration no; S2 CI excl 0 no, family no, calibration no; hurdle no. Rule met: no. calibration not established.
S3 (2.3; D6.3 contamination discount: an S3 t below 2.59 (K = 145; 2.49 at K = 78) is consistent with selection noise): combined dLS +0.00416 (SE 0.00487, t 0.85, active share 0.048); F1 alone -0.00000 (active 0.000); F2 alone +0.00416 (active 0.048). S3 reading: combined same sign; F1 S3 kill not applicable; F2 same sign.

Borderline set (registry, +-0.25% of the threshold; BTC blocks only):
- S1: 14 borderline origins in the window (2021-05-25, 2021-05-27, 2021-09-03, 2021-09-04, 2021-11-09, 2021-11-20, 2021-11-27, 2021-12-31, 2022-03-09, 2022-08-18, 2023-03-05, 2023-03-06 ...); 2 scored BTC blocks borderline (2021-05-25, 2021-11-09); dLS with their flags flipped -0.00307.
- S2: 7 borderline origins in the window (2024-07-02, 2025-10-08, 2025-10-28, 2025-11-09, 2025-11-12, 2025-11-14, 2025-11-16); 0 scored BTC blocks borderline (); dLS with their flags flipped n/a.
- S3: 2 borderline origins in the window (2026-11-06, 2026-11-15); 0 scored BTC blocks borderline (); dLS with their flags flipped n/a.

### B2.1-F30

| window | blocks (BTC / ETH) | events (episodes) | flag active (any / F1 / F2) | dLS | 95% CI | two-sided p | one-sided p | family Holm p | Brier skill | calib slope (90% CI) | established |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | 68 (34 / 34) | 12 (5) | 0.074 / 0.059 / 0.015 | -0.01286 | [-0.03050, -0.00000] | 0.0308 | 0.9926 | 1.0000 | -0.0381 | -0.02 [-0.62, 0.58] | no |
| S2 | 58 (29 / 29) | 5 (3) | 0.052 / 0.034 / 0.017 | +0.00124 | [-0.01088, 0.01217] | 0.9530 | 0.4765 | 1.0000 | +0.0108 | 1.55 [0.30, 2.81] | no |
| S3 | 24 (12 / 12) | 6 (3) | 0.042 / 0.000 / 0.042 | -0.00466 | [-0.01397, 0.00000] | 0.0660 | 1.0000 | - | -0.0076 | n/a (-) | - |

Pooled S1 + S2: 126 blocks, 17 events, dLS -0.00637 (SE 0.00507), t -1.26 (seen hurdle 3.8: no).

Per asset (dLS mean, blocks, events, blocks with an active flag):
- S1: BTC -0.01448 (34 blocks, 5 events, 3 active); ETH -0.01124 (34 blocks, 7 events, 2 active)
- S2: BTC -0.00266 (29 blocks, 0 events, 1 active); ETH +0.00514 (29 blocks, 5 events, 2 active)
- S3: BTC +0.00000 (12 blocks, 3 events, 0 active); ETH -0.00931 (12 blocks, 3 events, 1 active)

Brier decomposition (arm / Layer 0): S1 reliability 0.03048 / 0.03325, resolution 0.00590 / 0.01488; S2 reliability 0.00471 / 0.00383, resolution 0.01131 / 0.00981

Brier reliability by era (fix round 1, D-B2-18): the registered S1 and S2 blocks by origin (2022-23 holds blocks of both windows), BTC and ETH pooled; Murphy decomposition, 10 equal-width bins; arm / Layer 0. Descriptive: no pass depends on it.

| era | blocks (BTC / ETH) | span of origins | windows | events (episodes) | flag active | mean p arm / L0 | observed rate | reliability arm / L0 | resolution arm / L0 | Brier arm / L0 | reliability BTC arm / L0 | reliability ETH arm / L0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2018-21 | 34 (17 / 17) | 2020-09-01..2021-12-25 | S1 | 7 (3) | 0.118 | 0.2755 / 0.2639 | 0.2059 | 0.04900 / 0.05829 | 0.01439 / 0.03400 | 0.19832 / 0.18754 | 0.05346 / 0.04289 | 0.06092 / 0.08166 |
| 2022-23 | 48 (24 / 24) | 2022-01-24..2023-12-28 | S1, S2 | 5 (2) | 0.021 | 0.1480 / 0.1462 | 0.1042 | 0.01323 / 0.01253 | 0.00484 / 0.00519 | 0.10035 / 0.09919 | 0.01609 / 0.01376 | 0.02345 / 0.02345 |
| 2024-01-11 onward | 44 (22 / 22) | 2024-01-27..2025-10-18 | S2 | 5 (3) | 0.068 | 0.1354 / 0.1301 | 0.1136 | 0.00714 / 0.00567 | 0.01423 / 0.01191 | 0.09138 / 0.09238 | 0.00805 / 0.00691 | 0.01695 / 0.01846 |

Blocks in no era (origin 2024-01-01..2024-01-10): 0.

Conditions: S1 CI excl 0 no, family no, calibration no; S2 CI excl 0 no, family no, calibration no; hurdle no. Rule met: no. calibration not established.
S3 (2.3; D6.3 contamination discount: an S3 t below 2.59 (K = 145; 2.49 at K = 78) is consistent with selection noise): combined dLS -0.00466 (SE 0.00444, t -1.05, active share 0.042); F1 alone -0.00000 (active 0.000); F2 alone -0.00466 (active 0.042). S3 reading: combined contradicted in S3; F1 S3 kill not applicable; F2 contradicted in S3.

Borderline set (registry, +-0.25% of the threshold; BTC blocks only):
- S1: 6 borderline origins in the window (2021-01-10, 2021-11-04, 2021-11-06, 2021-11-23, 2021-11-29, 2022-01-12); 0 scored BTC blocks borderline (); dLS with their flags flipped n/a.
- S2: 4 borderline origins in the window (2024-06-06, 2024-06-09, 2024-07-22, 2025-02-20); 1 scored BTC blocks borderline (2025-02-20); dLS with their flags flipped +0.00124.
- S3: 2 borderline origins in the window (2026-01-31, 2026-02-02); 0 scored BTC blocks borderline (); dLS with their flags flipped n/a.

## B2.2 derivatives_positioning-H12V: post-publication replication of Crypto Carry Table 8

Standardized annualized front-quarter basis (expanding, lagged one day) regressed on the next 1-month (30-day) and 3-month (90-day) realized skewness of daily returns and on the log return; non-overlapping origins from 2022-02-01; Newey-West lag 3 periods and a stationary block bootstrap (mean block 3 periods); the arm's p is the larger of the two. Paper (BIS WP 1087, Table 8, OKEx): skew -0.21 (1m), -0.14 (3m); returns -0.05, -0.14. Basis z first value: BTC 2020-07-20, ETH 2020-08-23.

| horizon | series | n | slope | HAC SE | t (HAC) | p HAC | p bootstrap (95% CI) | p (arm) | R2 | daily overlapping: n, slope, NW-lag-h t, Hjalmarsson t |
|---|---|---|---|---|---|---|---|---|---|---|
| 1m | BTC skew | 46 | -0.1040 | 0.1681 | -0.62 | 0.5396 | 0.4607 [-0.524, 0.224] | 0.5396 | 0.004 | 1377, -0.0645, -0.79, -0.36 |
| 1m | BTC ret | 46 | +0.0238 | 0.0377 | 0.63 | 0.5316 | 0.6567 [-0.059, 0.099] | 0.6567 | 0.007 | 1377, +0.0171, 0.75, 0.51 |
| 1m | ETH skew | 46 | +0.1533 | 0.1020 | 1.50 | 0.1401 | 0.3003 [-0.176, 0.366] | 0.3003 | 0.013 | 1377, +0.1226, 1.24, 0.67 |
| 1m | ETH ret | 46 | +0.0238 | 0.0346 | 0.69 | 0.4960 | 0.6255 [-0.070, 0.101] | 0.6255 | 0.005 | 1377, +0.0142, 0.43, 0.32 |
| 3m | BTC skew | 15 | +0.7066 | 0.3776 | 1.87 | 0.0840 | 0.2232 [-0.426, 1.705] | 0.2232 | 0.135 | 1317, +0.2123, 1.39, 0.80 |
| 3m | BTC ret | 15 | +0.2360 | 0.1848 | 1.28 | 0.2239 | 0.3295 [-0.302, 0.653] | 0.3295 | 0.140 | 1317, +0.0564, 0.72, 0.52 |
| 3m | ETH skew | 15 | +0.2738 | 0.3591 | 0.76 | 0.4593 | 0.5971 [-0.998, 1.009] | 0.5971 | 0.025 | 1317, +0.2986, 2.09, 1.31 |
| 3m | ETH ret | 15 | -0.0416 | 0.2461 | -0.17 | 0.8684 | 0.8246 [-0.801, 0.482] | 0.8684 | 0.003 | 1317, +0.0107, 0.12, 0.08 |

S3 (kill-only, non-overlapping origins from 2025-12-09; D6.3 contamination discount: an S3 t below 2.59 (K = 145; 2.49 at K = 78) is consistent with selection noise):
- 1m BTC skew: n 12, slope -1.0322 (HAC SE 1.2260, OLS SE 1.1795); daily overlapping slope +0.1086 (n 335); reading: same sign.
- 3m BTC skew: n 4, slope -1.2954 (HAC SE n/a, OLS SE 3.9371) (fewer than 5 observations: point estimate and OLS SE only); daily overlapping slope -0.0819 (n 275); reading: same sign.

- B2.2-BTC-skew1m: slope negative yes, Holm-2 p 0.5396 (Holm-4 1.0000); rule met no; ETH sign not negative; S3 same sign; status failed.
- B2.2-BTC-skew3m: slope negative no, Holm-2 p 0.4463 (Holm-4 0.8926); rule met no; ETH sign not negative; S3 same sign; status failed.

## B2.3 onchain_valuation-H1: valuation as a tail-risk predictor

Event: peak-to-trough drawdown >= 30% within the next 90 days (engine close). Valuation logistic [MVRV-Z (730-row sigma), log MVRV] vs (a) the expanding base rate and (b) the price-only logistic [log Mayer, log(P / ATH)]; refit quarterly, label-closed (embargo 90 days), expanding from 2012-07-17 (first refit 2012-10-01, 55 refits). BSS = 1 - Brier(model) / Brier(benchmark); 90-day block bootstrap (5,000 draws), one-sided p of BSS <= 0.

| window | origins | events (rate) | 90-day blocks | BSS vs base (95% CI) | p | BSS vs price-only (95% CI) | p | arm p | family Holm p | AUC model / base / price | own borderline n |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S0 | 275 (2013-01-01..2013-10-02) | 193 (0.702) | 4 | -0.5562 [-1.112, -0.056] | 0.9964 | -0.3690 [-0.849, 0.135] | 0.8854 | 0.9964 | - | 0.381 / 0.140 / 0.481 | 0 |
| S1 | 2832 (2014-01-01..2021-10-02) | 1193 (0.421) | 32 | -0.0207 [-0.334, 0.224] | 0.5451 | +0.0390 [-0.089, 0.143] | 0.2531 | 0.5451 | 1.0000 | 0.592 / 0.398 / 0.586 | 151 |
| S2 | 1348 (2022-01-01..2025-09-09) | 151 (0.112) | 15 | -0.0226 [-0.345, 0.257] | 0.5747 | +0.1926 [0.051, 0.337] | 0.0030 | 0.5747 | 1.0000 | 0.615 / 0.716 / 0.400 | 0 |
| S3 | 166 (2025-12-09..2026-05-23) | 42 (0.253) | 2 | +0.1780 [-0.050, 0.681] | 0.2583 | +0.0916 [-0.032, 0.515] | 0.2585 | 0.2585 | - | 1.000 / 0.118 / 0.614 | 0 |

Effective N (non-overlapping 90-day blocks) S1 + S2: 47. S0 is check (b) (reported). S3: vs base: same sign; vs price-only: same sign (D6.3 contamination discount: an S3 t below 2.59 (K = 145; 2.49 at K = 78) is consistent with selection noise). The registry has no 30%/90-day event, so its borderline set does not apply; the event's own borderline origins and the BSS with their flags flipped: S1 151 (vs base -0.0223, vs price +0.0838); S2 0 (vs base n/a, vs price n/a); S3 0 (vs base n/a, vs price n/a).

## B2.4 sentiment_attention_news-H2: euphoria with attention (A) and attention x carry (B)

Event: peak-to-trough drawdown >= 15% within 30 days. Flags (lagged one day): HR (30-day return top decile, first active 2013-02-01), AS (abnormal Binance trade count top decile, first active 2018-10-12; residual regression on 3392 rows from 2017-08-18), C (funding or premium top decile, first active 2021-01-01). R_base = observed / expected events on flag days (expected = the expanding past-only base rate); 30-day block bootstrap (5,000 draws), 95% percentile CI.

### B2.4-A

| window | origins | event rate | mean base | J_A days (blocks) | events on J_A | R_base(J_A) (95% CI) | p | R_match (95% CI) | p | M days | lift in window | registered ref: from-origin R_base (wrong base, superseded; D-B2-16) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | 1203 | 0.456 | 0.512 | 39 (8) | 31 | 1.61 [1.04, 1.89] | 0.0448 | 1.59 [0.71, 2.45] | 0.7182 | 14 | 1.74 | 0.73 |
| S2 | 1408 | 0.307 | 0.495 | 12 (2) | 7 | 1.21 [0.00, 2.07] | 0.7694 | 0.68 [0.37, 1.17] | 0.7368 | 7 | 1.90 | 0.00 |
| S3 | 335 | 0.272 | 0.450 | 0 (0) | 0 | n/a n/a | n/a | n/a n/a | n/a | 0 | n/a | n/a |

Pooled S1 + S2 bootstrap t of log R_base(J): 2.12 (log ratio +0.418, SE 0.198, finite draws 1.000) (reported; (A) has no hurdle).
Conditions: S1 Rbase 1.612, Rbase_ok True, Rmatch 1.590, Rmatch_ok False, ok False; S2 Rbase 1.212, Rbase_ok False, Rmatch 0.681, Rmatch_ok False, ok False; arm p 0.7694, Holm-2 p 1.0000. Rule met: no. S3 (D6.3 contamination discount: an S3 t below 2.59 (K = 145; 2.49 at K = 78) is consistent with selection noise): S3 kill not applicable (no joint-flag day in S3).

**B2.4-A, from-origin event (co-primary; fix round 1, D-B2-19).** Event: min over j = 1..30 of P_t+j / P_t - 1 <= -15%, against its own expanding, label-closed base rate; the same flags, windows, seeds and rule; S1 and S2 only (the engine close is cut at 2025-12-08 before any event is computed).

| window | origins | event rate | mean base | J_A days (blocks) | events on J_A | R_base(J_A) (95% CI) | p | R_match (95% CI) | p | M days | lift in window |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | 1203 | 0.240 | 0.335 | 39 (8) | 14 | 1.12 [0.24, 1.53] | 0.6795 | 5.03 [0.60, 10.53] | 0.2076 | 14 | 1.49 |
| S2 | 1408 | 0.180 | 0.309 | 12 (2) | 0 | 0.00 [0.00, 0.00] | 0.0005 | 0.00 [0.00, 0.00] | 0.0006 | 7 | 0.00 |

p = the two-sided percentile p against 1 (the registered convention). A small p with a ratio below 1 (S2) points against the hypothesis's direction, not for it; with 0 events on J_A days in 2 blocks the S2 bootstrap CI is degenerate.
Pooled S1 + S2 bootstrap t of log R_base(J): -0.30 (log ratio -0.140, SE 0.473, finite draws 0.987) (reported; (A) has no hurdle).
Conditions: S1 Rbase 1.118, Rbase_ok False, Rmatch 5.026, Rmatch_ok False, ok False; S2 Rbase 0.000, Rbase_ok False, Rmatch 0.000, Rmatch_ok False, ok False; arm p 0.6795, family p (F-CRASH ratio-member Holm) 1.0000. Rule met: no. S3: S3 kill not applicable (no joint-flag day in S3, from the flags alone) (S3 flag days: J_A 0, J_B 0).
Arm verdict with both definitions co-primary: **failed** (peak-to-trough rule met no, from-origin rule met no). The registered peak-to-trough numbers above were recomputed by the fix-round code path: every registered B2.4 number of S1, S2 and the pooled statistics recomputed identically (0 differences).

### B2.4-B

| window | origins | event rate | mean base | J_B days (blocks) | events on J_B | R_base(J_B) (95% CI) | p | R_base(AS) | R_base(C) | lift in window | registered ref: from-origin R_base (wrong base, superseded; D-B2-16) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | 881 | 0.578 | 0.512 | 60 (8) | 56 | 1.90 [1.71, 2.03] | 0.0004 | 1.57 (232 days) | 1.91 (64 days) | 1.62 | 0.95 |
| S2 | 862 | 0.219 | 0.479 | 18 (5) | 10 | 1.15 [0.00, 1.65] | 0.7021 | 0.51 (460 days) | 1.38 (33 days) | 2.53 | 0.12 |
| S3 | 335 | 0.272 | 0.450 | 0 (0) | 0 | n/a n/a | n/a | 0.55 (108 days) | n/a (0 days) | n/a | n/a |

Pooled S1 + S2 bootstrap t of log R_base(J): 5.88 (log ratio +0.547, SE 0.093, finite draws 1.000) (seen hurdle 3.8 for (B)).
Pooled t of log(R_base(J_B) / max single): -0.01 (estimate -0.000; reference).
Conditions: S1 Rbase 1.897, Rbase_ok True, max_single 1.905, above_single False, ok False; S2 Rbase 1.153, Rbase_ok False, max_single 1.380, above_single False, ok False; hurdle t 5.88 (yes); arm p 0.7021, Holm-2 p 1.0000. Rule met: no. S3 (D6.3 contamination discount: an S3 t below 2.59 (K = 145; 2.49 at K = 78) is consistent with selection noise): S3 kill not applicable (no joint-flag day in S3).

**B2.4-B, from-origin event (co-primary; fix round 1, D-B2-19).** Event: min over j = 1..30 of P_t+j / P_t - 1 <= -15%, against its own expanding, label-closed base rate; the same flags, windows, seeds and rule; S1 and S2 only (the engine close is cut at 2025-12-08 before any event is computed).

| window | origins | event rate | mean base | J_B days (blocks) | events on J_B | R_base(J_B) (95% CI) | p | R_base(AS) | R_base(C) | lift in window |
|---|---|---|---|---|---|---|---|---|---|---|
| S1 | 881 | 0.333 | 0.323 | 60 (8) | 28 | 1.48 [0.80, 2.63] | 0.1832 | 1.25 [0.72, 1.90] (232 days) | 1.53 [0.79, 2.73] (64 days) | 1.40 |
| S2 | 862 | 0.111 | 0.298 | 18 (5) | 1 | 0.19 [0.00, 0.83] | 0.0209 | 0.48 [0.17, 0.86] (460 days) | 0.20 [0.00, 0.51] (33 days) | 0.50 |

p = the two-sided percentile p against 1 (the registered convention). A small p with a ratio below 1 (S2) points against the hypothesis's direction, not for it.
Pooled S1 + S2 bootstrap t of log R_base(J): 0.53 (log ratio +0.174, SE 0.332, finite draws 1.000) (seen hurdle 3.8). Pooled t of log(R_base(J_B) / max single): 0.66 (reference).
Conditions: S1 Rbase 1.477, Rbase_ok False, max_single 1.533, above_single False, ok False; S2 Rbase 0.185, Rbase_ok False, max_single 0.481, above_single False, ok False; hurdle t 0.53 (no); arm p 0.1832, family p (F-CRASH ratio-member Holm) 1.0000. Rule met: no. S3: S3 kill not applicable (no joint-flag day in S3, from the flags alone) (S3 flag days: J_A 0, J_B 0).
Arm verdict with both definitions co-primary: **failed** (peak-to-trough rule met no, from-origin rule met no). The registered peak-to-trough numbers above were recomputed by the fix-round code path: every registered B2.4 number of S1, S2 and the pooled statistics recomputed identically (0 differences).

## Consequences (PREREG B2.1-B2.4, 2.12)

- **B2.1: failed.** F1 and F2 stay out of M*; the crash monitor logs them at weight 0.
- **B2.2: does not replicate.** F1's prior drops to [?]; B2.1's result is read with that label. The return regressions are report-only and the ETH arms kill-only sign checks.
- **B2.3: failed.** Valuation stays a display item ('no tail evidence').
- **B2.4-A: failed (under both event definitions, fix round 1).** Recorded; nothing changes.
- **B2.4-B: failed (under both event definitions, fix round 1).** Recorded; nothing changes.
- M* composition choices decided by B2 (for B3, which registers the 9 choices, D-L8): F1+F2 out, MVRV flag out, attention flag (A) out, joint flag (B) out. The daily BTC panel of B2's flags and model probabilities is in out/B2/b2_btc_flags_daily.csv.
- No live parameter changes (2.12); every B2 arm is descriptive-shadow, report-only or a kill-only check in the power table, so no pass of this batch could make an owner proposal.

## Data and construction notes

- BTC basis: coin-margined days 2351 (from 2020-06-20), USDT-margined days 2115 (from 2021-02-03), USDT-margined fills 4 days; correlation of the two on 2111 common days 0.960; combined 2020-06-20..2026-11-30; contracts cm 26, um 25.
- BTC flags: funding from 2020-01-01 (F1 funding proxy eligible from 2020-12-31), basis from 2020-06-20 (eligible from 2021-06-20), open interest from 2020-09-01 (F2 eligible from 2021-09-01; zero rows 481, read as missing); first active F1 2021-01-07, F2 2021-12-22; F1 source days: basis 1990, funding 171.
- ETH basis: coin-margined days 2317 (from 2020-07-24), USDT-margined days 2114 (from 2021-02-04), USDT-margined fills 4 days; correlation of the two on 2110 common days 0.963; combined 2020-07-24..2026-11-30; contracts cm 26, um 25.
- ETH flags: funding from 2020-01-01 (F1 funding proxy eligible from 2020-12-31), basis from 2020-07-24 (eligible from 2021-07-24), open interest from 2021-12-01 (F2 eligible from 2022-12-01; zero rows 215, read as missing); first active F1 2021-01-09, F2 2024-09-17; F1 source days: basis 1956, funding 205.
- ETHUSDT spot daily: 2017-08-17..2026-12-08 (3401 rows; monthly zips to 2026-11 and daily zips 2026-12-01..08). Switch date (2.5): 2017-12-31.

## Deviations (2.14)

- **D-B2-1 Download cache.** Public downloads (Binance spot and quarterly futures klines, ETHUSDT funding and daily metrics) are cached under the session scratchpad (r2data/) through lib.dl and logged in out/downloads.jsonl, as batch L set up (D-L1).
- **D-B2-2 B2.1 pooled sample (interpretation).** The entry's statement and data line pool BTC and ETH; the power table modelled BTC alone. The pass conditions are applied to the pooled BTC + ETH blocks (the entry's sample), with date clusters shared across the two assets (co-crashes count once, 2.8); per-asset numbers are printed. The fixed F7 and F30 thresholds (2.7 writes them for BTC) are applied unchanged to ETH, whose Layer 0 is the filtered historical simulation on its own EWMA sigma-hat (2.7: sigma-hat = EWMA for non-BTC assets).
- **D-B2-3 F1 construction (interpretation).** 'Annualized front-quarter basis, or the 30-day mean of funding as the pre-declared second proxy when the basis is missing': the coin-margined front quarter is the basis (it starts first); the USDT-margined front quarter fills days with no coin-margined kline; the basis counts as missing on days before it has 365 days of history (2.7's rule for a flag's input), so the funding proxy carries F1 then. Spot for the basis: the engine close for BTC (the 'BTC daily closes' of B2 shared), the Binance ETHUSDT spot close for ETH. Basis = (F / S - 1) x 365 / days to expiry.
- **D-B2-4 F2 construction (interpretation).** '30-day change of open interest in BTC terms minus the 30-day price change' = log(OI_t / OI_t-30) - log(P_t / P_t-30), OI = Binance sum_open_interest (coin units) at the end of the engine day, P = the coin's daily close; zero open-interest rows are missing (as D-B1-17).
- **D-B2-5 Family test (interpretation).** B2 shared names StepM across the BTC members of F-CRASH in B1 and B2 with a Holm cross-check; D6.2 made Holm primary in every family (out/D6/family_test_primary.json), so Holm over the seven BTC forecast members (B1.1 x 2, B1.2 x 2, B2.1 x 2, B2.3) per window is the family p and StepM is printed beside it. B2.1's pass needs this family p < 0.05 in S1 and S2 as well as its raw CI (the stricter reading: 2.8's within-family multiplicity control applies to every member unless the entry says otherwise; the power table did not include it). B2.3's pass names 'p < 0.05 after StepM/Holm in F-CRASH' and uses the same family p (its own p = the larger of its two one-sided p, since it must beat both benchmarks). B2.2 uses Holm over its two BTC skew arms, as the power table's bar text fixed (D-L10); Holm over the four BTC regressions is printed. B2.4 has no family wording of its own; 2.8 says ratio members enter their family through Holm, so its two arms get Holm on their own p (the largest over windows and comparisons). A B2-wide Holm over the seven arms that can pass is printed as a cross-check. (Fix round 1: the B2.4 part is a narrower family than 2.8's; see D-B2-17.)
- **D-B2-6 B2.2 construction (interpretation).** 1 month = 30 days and 3 months = 90 days (calendar days of the BTC daily close); realized skewness = the sample skewness g1 = m3 / m2^1.5 of the h daily log returns after the origin; the standardized basis uses an expanding mean and SD (at least 30 values) and is lagged one day (2.1: daily inputs from day t are first used on day t+1). 'Sampled on non-overlapping windows; HAC (Newey-West lag >= horizon in days) plus a block bootstrap': non-overlapping origins every h days from 2022-02-01 (46 and 15 periods, the power table's samples) with Newey-West lag 3 periods, i.e. 3h days (>= the horizon in days; the power table's lag), and a stationary block bootstrap of the pairs (mean block 3 periods); the arm's p is the larger of the two (both named inferences must agree). The overlapping daily regression with Newey-West lag h days and the Hjalmarsson t / sqrt(h) are printed as the cross-check the entry names. ETH (kill-only) uses the ETH quarterlies and the Binance ETHUSDT spot close.
- **D-B2-7 B2.3 construction (interpretation).** The realized-price distance is log(price / realized price) = log(CapMVRVCur); MVRV-Z = (CapMrktCurUSD - realized cap) / the SD of CapMrktCurUSD over the trailing 730 Coin Metrics rows; the price-only inputs are log(Mayer multiple) and log(price / all-time high) (the high seeded by the ext_d1 closes before 2011-08-18); every input is lagged one day. Both logistic models train expanding from the first row where all four inputs exist and are refit on the first day of each calendar quarter on label-closed rows; the base rate is lib wf_base_rate on the same rows. S3 origins are 2025-12-09..2026-05-23 as the entry writes (their 90-day outcomes close inside the standard S3 window). 'Block bootstrap with 90-day blocks' = resampling non-overlapping 90-day blocks of the daily origins (lib cluster_boot), one-sided percentile p.
- **D-B2-8 Drawdown events of B2.3 and B2.4 (interpretation).** B2.3 writes 'peak-to-trough drawdown'; B2.4 writes 'drawdown'. Both use the peak-to-trough drawdown of the daily-close path from the origin through t + H (the peak may come after the origin). The from-origin drop (min_j P_t+j / P_t - 1 <= -15%), the convention of 2.7's fixed events and of the power table's base rates, is printed beside B2.4 as a reference only and decides nothing. (Fix round 1: the from-origin event is now co-primary with its own base rate, D-B2-19; the registered reference column was computed with the wrong base rate, D-B2-16.)
- **D-B2-9 B2.4 construction (interpretation).** Abnormal trade count = the residual of log(Binance daily trades) on log RV5 and log Binance volume of the previous day, with OLS coefficients from all earlier rows (expanding, at least 30 rows); 'top-decile funding or premium' = the daily funding sum or the premium-index daily close above its own expanding 90th percentile. The base rate is 2.5's expanding past-only frequency (label-closed, from the first engine-close origin, 2011-08-18, B1's convention for Layer 0), and R_base = observed / expected events on flag days; the in-window lift is printed as a reference. (A) must clear 1.5 with a CI excluding 1 against both of its named benchmarks (the base rate and the matched high-return/no-spike group; the stricter reading); (B) against the base rate, above the larger single-flag ratio (point estimate), and the pooled bootstrap t of log R_base(J_B) >= 3.8 (the seen hurdle on its primary statistic; the power table's reading); the t of log(R_base(J_B) / max single) is printed beside it. '30-day block bootstrap' = resampling non-overlapping 30-day blocks (lib cluster_boot).
- **D-B2-10 S3 kill readings.** B2.1: the combined model where any flag is active in S3, and each flag alone where it is active (F1's own check is 'S3 kill not applicable' if F1 is never active in S3, as the entry writes). B2.2: the S3 slope from non-overlapping origins from 2025-12-09 (point estimate; with fewer than 5 points no HAC SE, the OLS SE is printed). B2.3: both S3 BSS must be > 0. B2.4: the S3 ratios must be > 1 where the joint flag has S3 days. S3 decides only arms whose rule was met in S1 and S2 (B1's reading).
- **D-B2-11 DSR.** Not computed: 2.8's DSR bar applies to passes that create a shadow family or a weight-0 money source; B2's passes feed M* (B3 tests the money arms) and the weight-0 crash monitor (D-B1-14's reading).
- **D-B2-12 Development (2.13).** The pipeline was developed on synthetic outcome prices (the BTC engine close and the ETHUSDT close replaced by a stationary bootstrap of their demeaned log returns, B1's synth_close) with the real non-outcome inputs (basis, funding, premium, open interest, trade counts, Coin Metrics) and a throw-away register (lib.temp_register); only synthetic numbers were printed.
- **D-B2-13 Borderline sets.** The registry's borderline set (L.1 fail branch, D-L19) covers E7, E30, F7 and F30; it is printed beside B2.1 (F7, F30, BTC blocks). B2.3's and B2.4's events are not registry events, so the registry set does not apply; B2.3 prints its event's own borderline origins (within +-0.25 percentage points of the 30% threshold) with the BSS recomputed with their flags flipped (reference). B2.2 has no event.
- **D-B2-14 B2.3 S0 span.** Check (b) 'S0 with Coin Metrics from 2011' is scored where the walk-forward model has a forecast: MVRV-Z needs 730 Coin Metrics rows of market cap (from 2012-07-17) and the first fit needs label-closed rows of both classes, so the S0 origins scored are those from the first forecast to 2013-10-02 (the S0 end minus 90 days); reported only.
- **D-B2-15 lib.split_assets (D-B1-16) does not affect B2.** B2 reads Binance klines through lib.binance_klines, whose asset split has the unit bug B1 found; B2 drops the asset id after checking that the spot symbols have no gap of 30 days or more (none), and never uses it for the quarterly contracts (each contract is its own symbol). lib.py is not edited.
- **D-B2-16 B2.4 reference column used the wrong base rate (bug, found in fix round 1).** The registered 'ref: from-origin R_base' divided the from-origin events on joint-flag days by the expected count under the base rate of the PEAK-TO-TROUGH event (run_b24 passed one base series to both definitions; mean base in S1 0.512 against 0.335 for the from-origin event's own rate), so it understated the from-origin ratio: registered 0.73 / 0.00 (A) and 0.95 / 0.12 (B) in S1 / S2, corrected 1.12 / 0.00 and 1.48 / 0.19. The column decided nothing; it is kept in the B2.4 tables, labelled superseded, and b2_fix1.py reproduces it exactly before replacing it. The verifier's reproduction of the registered reference values used the same denominator.
- **D-B2-17 B2.4 Holm family (interpretation, logged in fix round 1).** The registered B2.4 family p is Holm over its own two arms. That choice was in the code before the run (b2_crash.py docstring, registered SHA-256 2207d98641ca) but was not listed as a departure from 2.8, which says ratio and slope members enter F-CRASH through Holm. Fix round 1 prints two family-wide readings from the stored p values: Holm over F-CRASH's ratio and slope members (B1.4 x 4, B2.2 x 6, B2.4 x 2 plus the 2 from-origin variants, B8.4's tail arm (not yet run) at p = 1: 15 members) and over every F-CRASH arm (the 21 planned arms plus the 2 variants: 23; B1.3, which has no p, at 1). In the fix-round verdict B2.4's family p is the larger of Holm-2 and the 15-member Holm. Every reading gives 1.000 for B2.4-A and B2.4-B, so no verdict changes. B8.4's tail arm, when it runs, should enter this 15-member family, with B1's and B2's members at their recorded p.
- **D-B2-18 B2.1 Brier reliability by era (omission in the registered run, fixed in fix round 1).** The entry's metric line names 'Brier reliability by era'; the registered run printed the Brier decomposition per window only and did not log the omission. Fix round 1 adds it for the BTC eras of B1.3 (2.7; b1_crash.ERAS) inside the B2.1 span: 2018-21 (2020-09-01..2021-12-31), 2022-23, and 2024-01-11 onward (to 2025-12-08). The registered S1 and S2 blocks are rebuilt by b2_crash's own functions (identical to the registered run, asserted); a block belongs to the era of its origin, so 2022-23 holds blocks of both S1 and S2; blocks with an origin in 2024-01-01..2024-01-10 belong to no era (2 F7 blocks, origin 2024-01-06) and are listed; S3 blocks are not used. Murphy decomposition with 10 equal-width bins (lib brier_decomp), pooled BTC + ETH (the entry's sample) and per asset. Descriptive; no pass depends on it.
- **D-B2-19 B2.4 co-primary event definitions (fix round 1, at the verifier's request).** D-B2-8 made the peak-to-trough drawdown the only primary event. Because the entry writes only 'drawdown' and the power table's base rate (and 2.7's fixed events) use the from-origin drop, both definitions are now co-primary: an arm passes only if both meet B2.4's rule. The from-origin event gets its own expanding, label-closed base rate (lib wf_base_rate, H = 30, every engine-close origin from 2011-08-18); everything else is the registered evaluation (b2_crash.b24_window, the registered seeds, so both definitions share the resampled blocks). The engine close is cut at 2025-12-08 before either event is computed, so no S3 outcome enters; the S3 reading rests on flag days alone (J_A and J_B have no S3 day). The registered peak-to-trough numbers were recomputed by the same code path and are identical (0 differences). Counted as 2 variant trials (2.9).
- **D-B2-20 Docstring seeds (fix round 1).** b2_crash.py's docstring gave the ETH Layer 0 seeds as 20261237 / 20261260; the code uses SEEDS['B2.1'] + 7 / + 30 = 20261244 / 20261267. The docstring is corrected. The code is unchanged: its docstring-free AST hash equals the registered file's (3959f5b0cfde...); the file's SHA-256 is now 0acfbb35beb5 (registered 2207d98641ca).

## Trial records (2.9)

Every arm was registered before the run (status registered, family F-CRASH) and updated after it (ran, then passed or failed, with sr = its t and n = observations; report-only and kill-only arms are recorded failed with a note, B7's convention). B2 read S3 outcomes (the S3 kill checks of every entry), so one vault_open trial was added (vault_2025). V0.06 test 7's 2 trials (the seen tail signal of B2.1 F1 and B2.4 (B)) are in trials.BACKFILL ('tail', n = 2) and were not registered again (D-L8).

Fix round 1 registered 4 counted variant trials (kind variant, family F-CRASH: B2.1-F7-era, B2.1-F30-era, B2.4-A-fromorigin, B2.4-B-fromorigin) before its computation and updated them after it (ran, then the status; sr = the pooled t: for the B2.1 era recomputations the registered pooled t, the blocks being identical; for the from-origin variants the pooled bootstrap t of log R_base(J)). No vault_open: no S3 outcome entered a fix-round number.

| time | kind | family | name | status | sr | n | key (16) | note |
|---|---|---|---|---|---|---|---|---|
| 2026-12-17 02:40:15 | test | F-CRASH | B2.1-F7 crash_tail_model-H4: batch B2 (crash model, crypto f | registered |  |  | eab89e03adf94f64 |  |
| 2026-12-17 02:40:15 | test | F-CRASH | B2.1-F30 crash_tail_model-H4: batch B2 (crash model, crypto  | registered |  |  | 200ed54cb1305536 |  |
| 2026-12-17 02:40:15 | test | F-CRASH | B2.2-BTC-skew1m derivatives_positioning-H12V: batch B2 (cras | registered |  |  | ad5b7068d4fded68 |  |
| 2026-12-17 02:40:15 | test | F-CRASH | B2.2-BTC-skew3m derivatives_positioning-H12V: batch B2 (cras | registered |  |  | a70041b79ba40009 |  |
| 2026-12-17 02:40:15 | test | F-CRASH | B2.2-BTC-ret1m derivatives_positioning-H12V: batch B2 (crash | registered |  |  | e0bd72204c262169 |  |
| 2026-12-17 02:40:15 | test | F-CRASH | B2.2-BTC-ret3m derivatives_positioning-H12V: batch B2 (crash | registered |  |  | 8ebae8b28fa4b2c0 |  |
| 2026-12-17 02:40:15 | test | F-CRASH | B2.2-ETH-skew1m derivatives_positioning-H12V: batch B2 (cras | registered |  |  | b2100e837fc651bb |  |
| 2026-12-17 02:40:15 | test | F-CRASH | B2.2-ETH-skew3m derivatives_positioning-H12V: batch B2 (cras | registered |  |  | ed40b0f4f4e259fe |  |
| 2026-12-17 02:40:15 | test | F-CRASH | B2.3 onchain_valuation-H1: batch B2 (crash model, crypto fla | registered |  |  | 3e17a7ca1d7f4176 |  |
| 2026-12-17 02:40:15 | test | F-CRASH | B2.4-A sentiment_attention_news-H2: batch B2 (crash model, c | registered |  |  | 98774fb0498e98f5 |  |
| 2026-12-17 02:40:15 | test | F-CRASH | B2.4-B sentiment_attention_news-H2: batch B2 (crash model, c | registered |  |  | 53bd50174e801e64 |  |
| 2026-12-17 02:40:26 | vault_open | vault_2025 | vault opened: research_V0.11 B2 | ran |  |  | vault_open|resea |  |
| 2026-12-17 02:40:26 | test | F-CRASH | B2.1-F7 crash_tail_model-H4: batch B2 (crash model, crypto f | ran | -0.406 | 548 | eab89e03adf94f64 |  |
| 2026-12-17 02:40:26 | test | F-CRASH | B2.1-F7 crash_tail_model-H4: batch B2 (crash model, crypto f | failed | -0.406 | 548 | eab89e03adf94f64 | rule not met; label descriptive-shadow |
| 2026-12-17 02:40:26 | test | F-CRASH | B2.1-F30 crash_tail_model-H4: batch B2 (crash model, crypto  | ran | -1.256 | 126 | 200ed54cb1305536 |  |
| 2026-12-17 02:40:26 | test | F-CRASH | B2.1-F30 crash_tail_model-H4: batch B2 (crash model, crypto  | failed | -1.256 | 126 | 200ed54cb1305536 | rule not met; label descriptive-shadow |
| 2026-12-17 02:40:26 | test | F-CRASH | B2.2-BTC-skew1m derivatives_positioning-H12V: batch B2 (cras | ran | -0.618 | 46 | ad5b7068d4fded68 |  |
| 2026-12-17 02:40:26 | test | F-CRASH | B2.2-BTC-skew1m derivatives_positioning-H12V: batch B2 (cras | failed | -0.618 | 46 | ad5b7068d4fded68 | rule not met; label descriptive-shadow |
| 2026-12-17 02:40:26 | test | F-CRASH | B2.2-BTC-skew3m derivatives_positioning-H12V: batch B2 (cras | ran | 1.871 | 15 | a70041b79ba40009 |  |
| 2026-12-17 02:40:26 | test | F-CRASH | B2.2-BTC-skew3m derivatives_positioning-H12V: batch B2 (cras | failed | 1.871 | 15 | a70041b79ba40009 | rule not met; label descriptive-shadow |
| 2026-12-17 02:40:26 | test | F-CRASH | B2.2-BTC-ret1m derivatives_positioning-H12V: batch B2 (crash | ran | 0.630 | 46 | e0bd72204c262169 |  |
| 2026-12-17 02:40:26 | test | F-CRASH | B2.2-BTC-ret1m derivatives_positioning-H12V: batch B2 (crash | failed | 0.630 | 46 | e0bd72204c262169 | report-only: the return regressions cannot pass on their own (PREREG B2.2) |
| 2026-12-17 02:40:26 | test | F-CRASH | B2.2-BTC-ret3m derivatives_positioning-H12V: batch B2 (crash | ran | 1.277 | 15 | 8ebae8b28fa4b2c0 |  |
| 2026-12-17 02:40:26 | test | F-CRASH | B2.2-BTC-ret3m derivatives_positioning-H12V: batch B2 (crash | failed | 1.277 | 15 | 8ebae8b28fa4b2c0 | report-only: the return regressions cannot pass on their own (PREREG B2.2) |
| 2026-12-17 02:40:26 | test | F-CRASH | B2.2-ETH-skew1m derivatives_positioning-H12V: batch B2 (cras | ran | 1.502 | 46 | b2100e837fc651bb |  |
| 2026-12-17 02:40:26 | test | F-CRASH | B2.2-ETH-skew1m derivatives_positioning-H12V: batch B2 (cras | failed | 1.502 | 46 | b2100e837fc651bb | kill-only sign check (no pass rule): not negative, kills a BTC skew pass at this horizon |
| 2026-12-17 02:40:26 | test | F-CRASH | B2.2-ETH-skew3m derivatives_positioning-H12V: batch B2 (cras | ran | 0.763 | 15 | ed40b0f4f4e259fe |  |
| 2026-12-17 02:40:26 | test | F-CRASH | B2.2-ETH-skew3m derivatives_positioning-H12V: batch B2 (cras | failed | 0.763 | 15 | ed40b0f4f4e259fe | kill-only sign check (no pass rule): not negative, kills a BTC skew pass at this horizon |
| 2026-12-17 02:40:26 | test | F-CRASH | B2.3 onchain_valuation-H1: batch B2 (crash model, crypto fla | ran | -0.148 | 4180 | 3e17a7ca1d7f4176 |  |
| 2026-12-17 02:40:26 | test | F-CRASH | B2.3 onchain_valuation-H1: batch B2 (crash model, crypto fla | failed | -0.148 | 4180 | 3e17a7ca1d7f4176 | rule not met; label descriptive-shadow |
| 2026-12-17 02:40:26 | test | F-CRASH | B2.4-A sentiment_attention_news-H2: batch B2 (crash model, c | ran | 2.117 | 2611 | 98774fb0498e98f5 |  |
| 2026-12-17 02:40:26 | test | F-CRASH | B2.4-A sentiment_attention_news-H2: batch B2 (crash model, c | failed | 2.117 | 2611 | 98774fb0498e98f5 | rule not met; label descriptive-shadow |
| 2026-12-17 02:40:26 | test | F-CRASH | B2.4-B sentiment_attention_news-H2: batch B2 (crash model, c | ran | 5.876 | 1743 | 53bd50174e801e64 |  |
| 2026-12-17 02:40:26 | test | F-CRASH | B2.4-B sentiment_attention_news-H2: batch B2 (crash model, c | failed | 5.876 | 1743 | 53bd50174e801e64 | rule not met; label descriptive-shadow |
| 2026-12-17 03:07:07 | variant | F-CRASH | B2.1-F7-era crash_tail_model-H4: batch B2 (crash model, cryp | registered |  |  | 07ae49d8e83887d6 | fix round 1 (verifier): B2.4 from-origin event as a co-primary reading with its own base rate (the registered reference column divided by the peak-to-trough base rate); B2.1 Brier reliability by era (identical recomputation of the S1/S2 blocks); S1/S2 only, no S3 outcome; counted variants (2.9, 2.14 |
| 2026-12-17 03:07:07 | variant | F-CRASH | B2.1-F30-era crash_tail_model-H4: batch B2 (crash model, cry | registered |  |  | 3cda5983d456b196 | fix round 1 (verifier): B2.4 from-origin event as a co-primary reading with its own base rate (the registered reference column divided by the peak-to-trough base rate); B2.1 Brier reliability by era (identical recomputation of the S1/S2 blocks); S1/S2 only, no S3 outcome; counted variants (2.9, 2.14 |
| 2026-12-17 03:07:07 | variant | F-CRASH | B2.4-A-fromorigin sentiment_attention_news-H2: batch B2 (cra | registered |  |  | d9c5c871e77ad63f | fix round 1 (verifier): B2.4 from-origin event as a co-primary reading with its own base rate (the registered reference column divided by the peak-to-trough base rate); B2.1 Brier reliability by era (identical recomputation of the S1/S2 blocks); S1/S2 only, no S3 outcome; counted variants (2.9, 2.14 |
| 2026-12-17 03:07:07 | variant | F-CRASH | B2.4-B-fromorigin sentiment_attention_news-H2: batch B2 (cra | registered |  |  | 468960932136a28d | fix round 1 (verifier): B2.4 from-origin event as a co-primary reading with its own base rate (the registered reference column divided by the peak-to-trough base rate); B2.1 Brier reliability by era (identical recomputation of the S1/S2 blocks); S1/S2 only, no S3 outcome; counted variants (2.9, 2.14 |
| 2026-12-17 03:07:17 | variant | F-CRASH | B2.1-F7-era crash_tail_model-H4: batch B2 (crash model, cryp | ran | -0.406 | 548 | 07ae49d8e83887d6 |  |
| 2026-12-17 03:07:17 | variant | F-CRASH | B2.1-F7-era crash_tail_model-H4: batch B2 (crash model, cryp | failed | -0.406 | 548 | 07ae49d8e83887d6 | fix round 1 (verifier); B2.1-F7-era: identical recomputation of the registered S1/S2 blocks, Brier reliability by era (descriptive); sr = the registered pooled t |
| 2026-12-17 03:07:17 | variant | F-CRASH | B2.1-F30-era crash_tail_model-H4: batch B2 (crash model, cry | ran | -1.256 | 126 | 3cda5983d456b196 |  |
| 2026-12-17 03:07:17 | variant | F-CRASH | B2.1-F30-era crash_tail_model-H4: batch B2 (crash model, cry | failed | -1.256 | 126 | 3cda5983d456b196 | fix round 1 (verifier); B2.1-F30-era: identical recomputation of the registered S1/S2 blocks, Brier reliability by era (descriptive); sr = the registered pooled t |
| 2026-12-17 03:07:17 | variant | F-CRASH | B2.4-A-fromorigin sentiment_attention_news-H2: batch B2 (cra | ran | -0.297 | 2611 | d9c5c871e77ad63f |  |
| 2026-12-17 03:07:17 | variant | F-CRASH | B2.4-A-fromorigin sentiment_attention_news-H2: batch B2 (cra | failed | -0.297 | 2611 | d9c5c871e77ad63f | fix round 1 (verifier); B2.4-A-fromorigin: from-origin event with its own base rate (co-primary); rule not met; label descriptive-shadow |
| 2026-12-17 03:07:17 | variant | F-CRASH | B2.4-B-fromorigin sentiment_attention_news-H2: batch B2 (cra | ran | 0.525 | 1743 | 468960932136a28d |  |
| 2026-12-17 03:07:17 | variant | F-CRASH | B2.4-B-fromorigin sentiment_attention_news-H2: batch B2 (cra | failed | 0.525 | 1743 | 468960932136a28d | fix round 1 (verifier); B2.4-B-fromorigin: from-origin event with its own base rate (co-primary); rule not met; label descriptive-shadow |

## Files

- out/B2/B2.json (every number of this file; keys, code hashes), out/B2/RESULTS_B2.md, out/B2/run_log.txt
- out/B2/b2_series.csv (per-block B2.1 dLS by window and asset; B2.3 daily Brier differentials vs the base rate and the price-only model)
- out/B2/b2_btc_flags_daily.csv (BTC daily: Layer 0 F7/F30, F1, F2 and their inputs, the B2.3 probabilities and MVRV flag, the B2.4 flags)
- research_V0.11/b2_crash.py, research_V0.11/b2_report.py
- out/B2/B2_fix1.json (fix round 1: B2.4 under both event definitions with the identity checks, the family-wide Holm readings, B2.1 Brier by era, trial keys, code hashes); B2.json carries a fix_round_1 key pointing to it (its registered content is unchanged)
- out/B2/b2_fix1_blocks.csv (fix round 1: every B2.1 S1/S2 block with its era, outcome, Layer 0 and arm probabilities, number of active flags and dLS)
- out/B2/b2_fix1_b24_daily.csv (fix round 1: B2.4 origins 2018-08-17..2025-11-08 with both events, both base rates and the flags HR, AS, C, J_A, M, J_B)
- research_V0.11/b2_fix1.py (fix round 1)
