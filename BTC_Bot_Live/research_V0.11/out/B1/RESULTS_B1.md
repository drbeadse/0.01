# RESULTS_B1: batch B1, crash model: price/vol and implied-vol layers (research_V0.11)

PREREG.md SHA-256 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab (unchanged; out/prereg.sha256; checked before and after the run). Run 2026-12-17T01:29:12Z to 2026-12-17T01:31:06Z UTC, 1.9 minutes, one process. Code: b1_crash.py (run), b1_report.py (this file); lib.py, lib_stats.py, lib_engine.py of batch L (not edited). Code SHA-256 (first 12 hex): lib.py 1bd103fe755d, lib_stats.py 369b25b70471, lib_engine.py 0c0075eeccf5, b1_crash.py 53898024e868, magnitude.py 39e7e98387e3, histstore.py a256edc9792b, trials.py 617a975b72f5.

**Fix round 1** (adversarial verification; Verification log below): 2026-12-17T01:57:36Z to 2026-12-17T01:59:27Z UTC, `python3 b1_crash.py fix1`, 1.9 minutes, one process. lib.split_assets split TRXUSDT at 2024-12-03 without a gap (D-B1-16); B1.1 (both arms) and B1.4 (all four arms) were rerun with the corrected copy split_assets_b1 as counted variant trials (2.9, 2.14), with one more vault_open; B1.2 and B1.3 have no alt input and are carried from the registered run. Every number without an alt input was asserted identical to the registered run (0 differences). No verdict changed. The tables below are the fix-round numbers; the registered run is kept in out/B1/B1_registered_run.json and compared in the section "Fix round 1: changes against the registered run". PREREG.md SHA-256 before and after the fix round: 2b8d6648194dc2bf... / 2b8d6648194dc2bf... (unchanged). Fix-round code SHA-256 (first 12 hex): lib.py 1bd103fe755d, lib_stats.py 369b25b70471, lib_engine.py 0c0075eeccf5, b1_crash.py 89854ab46e6f, magnitude.py 39e7e98387e3, histstore.py a256edc9792b, trials.py 617a975b72f5.

Family F-CRASH. Holm over the batch's pooled tests (8 arms: B1.1, B1.2, B1.4; the 6 pooled traditional arms printed beside). Every family verdict is printed with the program FDR (D6.4, gate as written, Holm primary) 0.000, FWER 0.000. The registry stays on the engine close (L.1 failed; coordinator decision D-L19): every BTC crash result below prints the registry's borderline set (+-0.25% of a threshold) beside it.

## Verdict

| arm | hypothesis | label (power table) | power at delta* | rule met | S3 | status | key numbers |
|---|---|---|---|---|---|---|---|
| B1.1-F3F4 | crash_tail_model-H1 | descriptive-shadow | 0.000 | no | not reached (rule not met) | **failed** | pooled dLS -0.00185 (95% CI [-0.00446, 0.00089], p 0.1900, Holm-8 p 1.0000); crash - mirror +0.00263; BTC S1 +0.00282, S2 -0.00207; alts -0.00002; calibration not established |
| B1.1-F4b | crash_tail_model-H1 | descriptive-shadow | 0.000 | no | not reached (rule not met) | **failed** | pooled dLS -0.00371 (95% CI [-0.00560, -0.00188], p 0.0004, Holm-8 p 0.0032); crash - mirror +0.00109; BTC S1 -0.00231, S2 -0.00000; alts -0.00466; calibration not established |
| B1.2-bottom | crash_tail_model-H2 | descriptive-shadow | 0.000 | no | not reached (rule not met) | **failed** | sign found -; pooled dLS at that sign +0.00275; two-sided p 0.2667, Holm-8 p 1.0000; DVOL S1+S2 dLS +0.00302 |
| B1.2-top | crash_tail_model-H2 | descriptive-shadow | 0.000 | no | not reached (rule not met) | **failed** | sign found +; pooled dLS at that sign +0.00195; two-sided p 0.2595, Holm-8 p 1.0000; DVOL S1+S2 dLS -0.00238 |
| B1.3 | crash_tail_model-H8 | descriptive-shadow | 0.000 | no | not reached (rule not met) | **failed** | recalibrated: BTC cells meeting 4/16, decades 0.12; raw: 1/16, decades 0.50 |
| B1.4-drop3sd-E7 | crash_tail_model-H5 | descriptive-shadow | 0.376 | no | not reached (rule not met) | **failed** | CI contains 1; O/E 1.044 (O 2367, E 2268.0; 95% CI [0.949, 1.139]; p 0.3763, Holm-8 p 1.0000) |
| B1.4-drop3sd-E30 | crash_tail_model-H5 | powered | 0.617 | no | not reached (rule not met) | **failed** | CI contains 1; O/E 1.044 (O 1519, E 1455.2; 95% CI [0.828, 1.267]; p 0.7223, Holm-8 p 1.0000) |
| B1.4-oiflush-E7 | crash_tail_model-H5 | descriptive-shadow | 0.000 | no | not reached (rule not met) | **failed** | CI contains 1; O/E 1.002 (O 68, E 67.9; 95% CI [0.687, 1.286]; p 1.0000, Holm-8 p 1.0000) |
| B1.4-oiflush-E30 | crash_tail_model-H5 | descriptive-shadow | 0.000 | yes | **killed**: S3 O/E 15.336 (O 29, E 1.9; 2 trigger days in S3, scored post-trigger origins only after 2026-05-04 (one cluster); SE not estimable) | **failed** | CI below 1; O/E 0.274 (O 10, E 36.5; 95% CI [0.000, 0.685]; p 0.0016, Holm-8 p 0.0112) |

Program FDR (D6.4, gate as written, Holm primary) 0.000, FWER 0.000 (out/D6/program_fdr.json), printed beside every family verdict; D6.4's tighter gate does not apply.

- The Holm-8 and Holm-6 readings give the same decision for every arm at 5%.
- B1.4-oiflush-E30 met its rule in its scored window and failed on the S3 kill (2.3): killed: S3 O/E 15.336 (O 29, E 1.9; 2 trigger days in S3, scored post-trigger origins only after 2026-05-04 (one cluster); SE not estimable). Its trigger is the daily open-interest flush rule of D-B1-3, an interpretation fixed on synthetic data before the run whose approval by the owner or coordinator is still pending (the per-row reading of the entry's wording would flag almost every day). The in-window result depends on that reading and rests on 18 flush days in 14 date clusters and O = 10 event days; Layer 0's own O/E over every scored origin of the same window is 0.857 (context); label descriptive-shadow (power 0.000 at delta*). The in-window "CI below 1" is not evidence for a post-flush guard or advisory note and is not to be cited as such: the arm failed, it had no power at its effect of interest, and the S3 contradiction itself rests on one scored cluster.
- S3 kill labels apply only to arms whose rule was met (2.3); for the other arms the S3 numbers are reported in their sections and decide nothing.
- PREREG.md SHA-256 after the run and after fix round 1: 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab (unchanged).

## Family tests (F-CRASH)

Holm over the batch's pooled tests (2.8; B1 shared). p = two-sided cluster-bootstrap p (B1.2: 2 min(p+, p-); B1.4: max of the bootstrap and exact Poisson p).

| arm | p | Holm-8 adjusted | Holm-6 adjusted (pooled traditional only) |
|---|---|---|---|
| B1.1-F3F4 | 0.1900 | 1.0000 | 0.9498 |
| B1.1-F4b | 0.0004 | 0.0032 | 0.0024 |
| B1.2-bottom | 0.2667 | 1.0000 | 1.0000 |
| B1.2-top | 0.2595 | 1.0000 | 1.0000 |
| B1.4-drop3sd-E7 | 0.3763 | 1.0000 | 1.0000 |
| B1.4-drop3sd-E30 | 0.7223 | 1.0000 | 1.0000 |
| B1.4-oiflush-E7 | 1.0000 | 1.0000 | (not in the 6) |
| B1.4-oiflush-E30 | 0.0016 | 0.0112 | (not in the 6) |

BTC members of F-CRASH in B1 (mean dLS vs Layer 0; B1.1 on the standard windows, B1.2 on the DVOL windows at the pooled sign). Holm is primary (D6.2), StepM the cross-check. No B1 pass uses this test (the BTC conditions of B1 are sign and calibration kill-only conditions); B2 runs the joint test over the BTC members of B1 and B2 from out/B1/btc_dlogscore_series.csv.

| window | member | one-sided p | Holm (B1 members) | StepM t | StepM adjusted p |
|---|---|---|---|---|---|
| S1 | B1.1-F3F4 | 0.3597 | 1.0000 | 0.75 | 0.6446 |
| S1 | B1.1-F4b | 0.9986 | 1.0000 | -2.45 | 0.9880 |
| S1 | B1.2-bottom | 0.2342 | 0.9366 | 1.17 | 0.3196 |
| S1 | B1.2-top | 0.8712 | 1.0000 | -1.02 | 0.9874 |
| S2 | B1.1-F3F4 | 1.0000 | 1.0000 | -2.53 | 0.9988 |
| S2 | B1.1-F4b | 1.0000 | 1.0000 | -1.49 | 0.9978 |
| S2 | B1.2-bottom | 0.6481 | 1.0000 | -0.67 | 0.9972 |
| S2 | B1.2-top | 0.9174 | 1.0000 | -1.77 | 0.9988 |

## B1.1 crash_tail_model-H1: price-and-vol fragility layer (F3 + F4; F4b)

Layer 0 for E30 = expanding base rate x (sigma-hat / trailing-year sigma); arm = logit P0 + 0.4 x active flags. Non-overlapping E30 blocks (21 rows for NASDAQ, Nikkei, Brent; 30 days for BTC and the alts). dLS = mean log-score difference (arm - Layer 0) per block; CI = date-cluster bootstrap (5,000 draws). Pass: (i) pooled dLS > 0 with Holm-8 p < 0.05; (ii) crash dLS - mirror dLS > 0 (95% CI excludes 0); (iii) BTC dLS > 0 in S1 and S2 with the reliability slope in [0.7, 1.3] and its 90% CI covering 1; (iv) alt block dLS > 0; S3 kill; placebo check for survivors.

### B1.1-F3F4

| sample | blocks | events (episodes) | flag active | dLS | 95% CI | two-sided p | Brier skill | clusters |
|---|---|---|---|---|---|---|---|---|
| pooled NASDAQ + Nikkei + Brent (1951-02-27..2025-11-06) | 1923 | 253 (144) | 0.162 | -0.00185 | [-0.00446, 0.00089] | 0.1900 | -0.0049 | 834 |
| . NASDAQ | 637 | 88 | | -0.00613 | | | | |
| . NIKKEI | 884 | 109 | | +0.00176 | | | | |
| . BRENT | 402 | 56 | | -0.00302 | | | | |
| alt block (2019-05-28..2025-10-30; ADAUSDT#0, BCHUSDT#0, BNBUSDT#0, ETHUSDT#0, LINKUSDT#0, LTCUSDT#0, TRXUSDT#0, XRPUSDT#0) | 553 | 31 (10) | 0.204 | -0.00002 | [-0.00599, 0.00833] | 0.8946 | +0.0022 | 74 |
| BTC S0 (S0, reported) | 7 | 0 (0) | 0.143 | -0.00305 | [-0.00914, 0.00000] | 0.6619 | -0.4201 | 7 |
| BTC S1 | 97 | 7 (7) | 0.082 | +0.00282 | [-0.00215, 0.01150] | 0.7195 | +0.0005 | 97 |
| BTC S2 | 47 | 2 (2) | 0.085 | -0.00207 | [-0.00423, -0.00042] | 0.0036 | -0.0059 | 47 |
| BTC S3 (S3, kill-only; D6.3 contamination discount: an S3 t below 2.59 (K = 145; 2.49 at K = 78) is consistent with selection noise) | 12 | 3 (3) | 0.000 | +0.00000 | [0.00000, 0.00000] | 1.0000 | +0.0000 | 12 |

- (i) pooled: dLS -0.00185, t -1.34, Holm-8 p 1.0000 -> not met.
- (ii) mirror (+1.5 sigma run-up within 30 days, 241 mirror events): mirror dLS -0.00449; crash - mirror +0.00263 (95% CI [-0.00154, 0.00693]) -> not met.
- (iii) BTC S1: dLS +0.00282; reliability slope -0.135 (90% CI [-1.170, 0.900]), obs/pred 1.236; point in [0.7, 1.3] no, CI covers 1 no, established no.
- (iii) BTC S2: dLS -0.00207; reliability slope 0.782 (90% CI [-2.854, 4.417]), obs/pred 0.592; point in [0.7, 1.3] yes, CI covers 1 yes, established no.
  (iii) not met (sign only: not met); calibration not established.
- (iv) alt block: not met. S3: not reached (rule not met) (BTC S3 dLS +0.00000). Placebo (200 shifts of the flags by 30-365 days): real -0.00185, placebo 95th percentile -0.00021, mean -0.00175 -> does not exceed (a kill check for survivors only).
- Pooled reliability slope (secondary): 0.764 (90% CI [0.554, 0.975]), obs/pred 0.925.
- Borderline set, BTC S1 (E30 origins within +-0.25% of the threshold): 4 in the window (2016-12-30, 2017-08-16, 2017-08-28, 2017-09-05); scored blocks on a borderline origin: 0 (none); dLS with their event flags flipped: n/a.
- Borderline set, BTC S2 (E30 origins within +-0.25% of the threshold): 5 in the window (2022-04-17, 2022-04-23, 2022-04-27, 2022-10-29, 2025-02-20); scored blocks on a borderline origin: 0 (none); dLS with their event flags flipped: n/a.
- Borderline set, BTC S3 (E30 origins within +-0.25% of the threshold): 0 in the window (none); scored blocks on a borderline origin: 0 (none); dLS with their event flags flipped: n/a.
- **Verdict: failed** (rule not met; label descriptive-shadow). program FDR (D6.4, gate as written, Holm primary) 0.000, FWER 0.000.

### B1.1-F4b

| sample | blocks | events (episodes) | flag active | dLS | 95% CI | two-sided p | Brier skill | clusters |
|---|---|---|---|---|---|---|---|---|
| pooled NASDAQ + Nikkei + Brent (1951-02-27..2025-11-06) | 1923 | 253 (144) | 0.091 | -0.00371 | [-0.00560, -0.00188] | 0.0004 | -0.0120 | 834 |
| . NASDAQ | 637 | 88 | | -0.00705 | | | | |
| . NIKKEI | 884 | 109 | | -0.00244 | | | | |
| . BRENT | 402 | 56 | | -0.00120 | | | | |
| alt block (2019-05-28..2025-10-30; ADAUSDT#0, BCHUSDT#0, BNBUSDT#0, ETHUSDT#0, LINKUSDT#0, LTCUSDT#0, TRXUSDT#0, XRPUSDT#0) | 553 | 31 (10) | 0.105 | -0.00466 | [-0.00765, -0.00208] | 0.0004 | -0.0222 | 74 |
| BTC S0 (S0, reported) | 7 | 0 (0) | 0.000 | +0.00000 | [0.00000, 0.00000] | 1.0000 | +0.0000 | 7 |
| BTC S1 | 97 | 7 (7) | 0.062 | -0.00231 | [-0.00417, -0.00068] | 0.0032 | -0.0060 | 97 |
| BTC S2 | 47 | 2 (2) | 0.000 | -0.00000 | [-0.00000, 0.00000] | 0.2563 | +0.0000 | 47 |
| BTC S3 (S3, kill-only; D6.3 contamination discount: an S3 t below 2.59 (K = 145; 2.49 at K = 78) is consistent with selection noise) | 12 | 3 (3) | 0.083 | -0.00444 | [-0.01331, 0.00000] | 0.7187 | -0.0046 | 12 |

- (i) pooled: dLS -0.00371, t -3.96, Holm-8 p 0.0032 -> not met.
- (ii) mirror (+1.5 sigma run-up within 30 days, 241 mirror events): mirror dLS -0.00479; crash - mirror +0.00109 (95% CI [-0.00157, 0.00383]) -> not met.
- (iii) BTC S1: dLS -0.00231; reliability slope -0.233 (90% CI [-1.192, 0.726]), obs/pred 1.218; point in [0.7, 1.3] no, CI covers 1 no, established no.
- (iii) BTC S2: dLS -0.00000; reliability slope 1.014 (90% CI [-2.485, 4.512]), obs/pred 0.609; point in [0.7, 1.3] yes, CI covers 1 yes, established no.
  (iii) not met (sign only: not met); calibration not established.
- (iv) alt block: not met. S3: not reached (rule not met) (BTC S3 dLS -0.00444). Placebo (200 shifts of the flags by 30-365 days): real -0.00371, placebo 95th percentile +0.00031, mean -0.00145 -> does not exceed (a kill check for survivors only).
- Pooled reliability slope (secondary): 0.672 (90% CI [0.479, 0.865]), obs/pred 0.938.
- Borderline set, BTC S1 (E30 origins within +-0.25% of the threshold): 4 in the window (2016-12-30, 2017-08-16, 2017-08-28, 2017-09-05); scored blocks on a borderline origin: 0 (none); dLS with their event flags flipped: n/a.
- Borderline set, BTC S2 (E30 origins within +-0.25% of the threshold): 5 in the window (2022-04-17, 2022-04-23, 2022-04-27, 2022-10-29, 2025-02-20); scored blocks on a borderline origin: 0 (none); dLS with their event flags flipped: n/a.
- Borderline set, BTC S3 (E30 origins within +-0.25% of the threshold): 0 in the window (none); scored blocks on a borderline origin: 0 (none); dLS with their event flags flipped: n/a.
- **Verdict: failed** (rule not met; label descriptive-shadow). program FDR (D6.4, gate as written, Holm primary) 0.000, FWER 0.000.

## B1.2 crash_tail_model-H2: implied-vol / VRP layer, two-sided

VRP = IV / 100 - sigma-hat x sqrt(A) (A = 252 for VIX-SP500, VXN-NASDAQ, OVX-Brent (cross-benchmark); 365 for BTC with DVOL or BVOL). Flags: VRP in its expanding bottom (stress) or top (complacency) decile, lagged one row, active after 365 days of VRP history. The sign is not assumed: dLS of logit P0 + 0.4 x flag (+) and of logit P0 - 0.4 x flag (-); p = 2 min(p+, p-). Pass: Holm-8 p < 0.05 with the found model's dLS > 0, and dLS of the found-sign model > 0 on BTC with DVOL (DVOL windows S1 + S2 pooled). Gold: omitted: FRED serves no free gold price series (GOLDAMGBD228NLBM: FileNotFoundError).

### B1.2-bottom

Pooled (606 blocks, 74 events, 39 episodes, flag active on 0.149 of blocks): dLS(+0.4) -0.00640 (95% CI [-0.01146, -0.00117], one-sided p 0.9908); dLS(-0.4) +0.00275 (95% CI [-0.00239, 0.00744], one-sided p 0.1334); two-sided p 0.2667, Holm-8 p 1.0000; sign found -; Brier skill at that sign +0.0077.
AUC (DeLong, paired): arm 0.7060 vs Layer 0 0.6890, difference +0.0169 (p 0.1167).

| pair | blocks | events | flag-active blocks | dLS at the found sign | span |
|---|---|---|---|---|---|
| OVX-BRENT | 223 | 31 | 26 | +0.00533 | 2007-05-10..2025-10-17 |
| VIX-SP500 | 86 | 11 | 9 | -0.00048 | 2018-09-28..2025-11-05 |
| VXN-NASDAQ | 297 | 32 | 55 | +0.00175 | 2001-02-02..2025-10-21 |

Observed / Layer-0-predicted E30 by expanding VRP decile (pooled blocks, decile of the lagged VRP):

| decile | blocks | O | E | O/E |
|---|---|---|---|---|
| 1 | 90 | 11 | 17.7 | 0.621 |
| 2 | 71 | 6 | 10.9 | 0.551 |
| 3 | 69 | 6 | 9.0 | 0.665 |
| 4 | 65 | 5 | 8.7 | 0.575 |
| 5 | 56 | 9 | 7.3 | 1.227 |
| 6 | 55 | 9 | 6.8 | 1.327 |
| 7 | 58 | 6 | 6.8 | 0.880 |
| 8 | 43 | 4 | 5.2 | 0.771 |
| 9 | 47 | 5 | 5.3 | 0.938 |
| 10 | 50 | 12 | 6.8 | 1.764 |

| crypto sample (found sign) | blocks | events (episodes) | flag-active blocks | dLS | 95% CI | span |
|---|---|---|---|---|---|---|
| DVOL-BTC S1+S2 | 57 | 5 (4) | 4 | +0.00302 | [0.00037, 0.00648] | 2021-03-24..2025-10-29 |
| DVOL-BTC S1 | 33 | 3 (2) | 1 | +0.00138 | [-0.00000, 0.00428] | 2021-03-24..2023-11-09 |
| DVOL-BTC S2 | 23 | 2 (2) | 4 | -0.01260 | [-0.04734, 0.00697] | 2024-01-01..2025-10-22 |
| DVOL-BTC S3 (kill-only; D6.3 contamination discount: an S3 t below 2.59 (K = 145; 2.49 at K = 78) is consistent with selection noise) | 12 | 3 (3) | 2 | +0.00562 | [0.00000, 0.01366] | 2025-12-09..2026-11-04 |
| BVOL-BTC S1 (reported) | 15 | 0 | 1 | +0.00211 | [-0.00000, 0.00632] | |
| BVOL-BTC S2 (reported) | 14 | 1 | 1 | +0.00253 | [0.00000, 0.00758] | |

- Borderline set, DVOL S1+S2 (E30): 6 in the window (2022-04-17, 2022-04-23, 2022-04-27, 2022-10-29, 2025-02-20, 2025-10-20); scored blocks on a borderline origin: 0; dLS with their flags flipped: n/a.
- Borderline set, DVOL S3 (E30): 0 in the window (none); scored blocks on a borderline origin: 0; dLS with their flags flipped: n/a.
- Placebo (VRP flags shifted 30-365 days, found sign): real +0.00275, 95th percentile +0.00437 -> does not exceed.
- Conditions: pooled not met; DVOL same sign met; S3: not reached (rule not met).
- **Verdict: failed** (rule not met; label descriptive-shadow). program FDR (D6.4, gate as written, Holm primary) 0.000, FWER 0.000.

### B1.2-top

Pooled (606 blocks, 74 events, 39 episodes, flag active on 0.071 of blocks): dLS(+0.4) +0.00195 (95% CI [-0.00123, 0.00548], one-sided p 0.1298); dLS(-0.4) -0.00326 (95% CI [-0.00698, 0.00005], one-sided p 0.9722); two-sided p 0.2595, Holm-8 p 1.0000; sign found +; Brier skill at that sign +0.0083.
AUC (DeLong, paired): arm 0.6915 vs Layer 0 0.6890, difference +0.0025 (p 0.7305).

| pair | blocks | events | flag-active blocks | dLS at the found sign | span |
|---|---|---|---|---|---|
| OVX-BRENT | 223 | 31 | 25 | +0.00605 | 2007-05-10..2025-10-17 |
| VIX-SP500 | 86 | 11 | 14 | -0.00018 | 2018-09-28..2025-11-05 |
| VXN-NASDAQ | 297 | 32 | 4 | -0.00052 | 2001-02-02..2025-10-21 |

Observed / Layer-0-predicted E30 by expanding VRP decile (pooled blocks, decile of the lagged VRP):

| decile | blocks | O | E | O/E |
|---|---|---|---|---|
| 1 | 90 | 11 | 17.7 | 0.621 |
| 2 | 71 | 6 | 10.9 | 0.551 |
| 3 | 69 | 6 | 9.0 | 0.665 |
| 4 | 65 | 5 | 8.7 | 0.575 |
| 5 | 56 | 9 | 7.3 | 1.227 |
| 6 | 55 | 9 | 6.8 | 1.327 |
| 7 | 58 | 6 | 6.8 | 0.880 |
| 8 | 43 | 4 | 5.2 | 0.771 |
| 9 | 47 | 5 | 5.3 | 0.938 |
| 10 | 50 | 12 | 6.8 | 1.764 |

| crypto sample (found sign) | blocks | events (episodes) | flag-active blocks | dLS | 95% CI | span |
|---|---|---|---|---|---|---|
| DVOL-BTC S1+S2 | 57 | 5 (4) | 3 | -0.00238 | [-0.00531, 0.00000] | 2021-03-24..2025-10-29 |
| DVOL-BTC S1 | 33 | 3 (2) | 1 | -0.00184 | [-0.00568, 0.00000] | 2021-03-24..2023-11-09 |
| DVOL-BTC S2 | 23 | 2 (2) | 2 | -0.00264 | [-0.00687, 0.00000] | 2024-01-01..2025-10-22 |
| DVOL-BTC S3 (kill-only; D6.3 contamination discount: an S3 t below 2.59 (K = 145; 2.49 at K = 78) is consistent with selection noise) | 12 | 3 (3) | 0 | +0.00000 | [0.00000, 0.00000] | 2025-12-09..2026-11-04 |
| BVOL-BTC S1 (reported) | 15 | 0 | 0 | -0.00000 | [-0.00000, 0.00000] | |
| BVOL-BTC S2 (reported) | 14 | 1 | 0 | +0.00000 | [0.00000, 0.00000] | |

- Borderline set, DVOL S1+S2 (E30): 6 in the window (2022-04-17, 2022-04-23, 2022-04-27, 2022-10-29, 2025-02-20, 2025-10-20); scored blocks on a borderline origin: 0; dLS with their flags flipped: n/a.
- Borderline set, DVOL S3 (E30): 0 in the window (none); scored blocks on a borderline origin: 0; dLS with their flags flipped: n/a.
- Placebo (VRP flags shifted 30-365 days, found sign): real +0.00195, 95th percentile +0.00127 -> exceeds.
- Conditions: pooled not met; DVOL same sign not met; S3: not reached (rule not met).
- **Verdict: failed** (rule not met; label descriptive-shadow). program FDR (D6.4, gate as written, Holm primary) 0.000, FWER 0.000.

## B1.3 crash_tail_model-H8: calibration under regime shift

Layer 0 raw (E7, E30: base rate x sigma ratio; F7, F30: filtered historical simulation) and recalibrated (expanding Platt on label-closed daily pairs, refit monthly). Cells on non-overlapping H-day blocks from each era's first scored origin (purge H at the era end). A cell meets the tolerance iff it has >= 2 events and >= 2 non-events, reliability slope in [0.7, 1.3] and |obs/pred - 1| <= 0.25. Era 1 uses the EWMA sigma-hat (before the switch date 2017-12-31).

| era | event | blocks | events (episodes) | obs rate | raw: slope (90% CI) | raw obs/pred | raw meets | recal: slope (90% CI) | recal obs/pred | recal meets | borderline blocks |
|---|---|---|---|---|---|---|---|---|---|---|---|
| E1 | E7 | 208 | 25 (16) | 0.120 | 1.04 [0.35, 1.74] | 1.334 | no | 1.19 [-0.09, 2.47] | 0.955 | yes | 1 (2017-08-16) |
| E1 | E30 | 48 | 3 (3) | 0.062 | -0.22 [-1.92, 1.49] | 1.570 | no | -0.26 [-0.85, 0.33] | 0.954 | no | 0 |
| E1 | F7 | 208 | 30 (18) | 0.144 | 0.40 [0.02, 0.77] | 1.132 | no | 0.64 [-0.12, 1.39] | 0.892 | no | 0 |
| E1 | F30 | 48 | 10 (8) | 0.208 | 0.56 [-0.11, 1.24] | 1.522 | no | 0.55 [-0.48, 1.58] | 0.952 | no | 1 (2016-07-19) |
| E2 | E7 | 208 | 31 (16) | 0.149 | 0.43 [-0.21, 1.07] | 1.098 | no | 0.49 [-0.41, 1.40] | 0.839 | no | 3 (2018-12-03, 2018-12-24, 2019-05-27) |
| E2 | E30 | 48 | 5 (4) | 0.104 | -0.89 [-2.45, 0.67] | 1.480 | no | -2.78 [-5.60, 0.04] | 1.089 | no | 0 |
| E2 | F7 | 208 | 38 (15) | 0.183 | 0.49 [0.07, 0.91] | 1.032 | no | 0.85 [0.08, 1.62] | 0.946 | yes | 2 (2018-06-04, 2020-03-23) |
| E2 | F30 | 48 | 13 (8) | 0.271 | -0.07 [-0.53, 0.39] | 1.467 | no | -0.49 [-1.43, 0.45] | 1.098 | no | 0 |
| E3 | E7 | 104 | 11 (8) | 0.106 | 0.15 [-1.07, 1.37] | 1.127 | no | 0.25 [-1.55, 2.04] | 0.804 | no | 2 (2022-09-10, 2023-12-09) |
| E3 | E30 | 24 | 1 (1) | 0.042 | fewer than 2 events or non-events | n/a | no | fewer than 2 events or non-events | n/a | no | 0 |
| E3 | F7 | 104 | 10 (7) | 0.096 | 0.27 [-0.17, 0.72] | 1.572 | no | 0.50 [-0.37, 1.36] | 0.962 | no | 1 (2023-04-15) |
| E3 | F30 | 24 | 4 (3) | 0.167 | 0.37 [-0.46, 1.20] | 1.516 | no | 1.18 [-1.54, 3.90] | 0.907 | yes | 0 |
| E4 | E7 | 99 | 17 (7) | 0.172 | 0.66 [-0.81, 2.13] | 1.088 | no | 0.75 [-1.52, 3.03] | 0.969 | yes | 2 (2024-08-08, 2024-09-26) |
| E4 | E30 | 23 | 2 (2) | 0.087 | -6.67 [-14.85, 1.50] | 1.176 | no | -25.91 [-61.06, 9.24] | 1.126 | no | 0 |
| E4 | F7 | 99 | 8 (6) | 0.081 | 0.77 [-0.28, 1.81] | 0.845 | yes | 1.25 [-0.59, 3.09] | 0.650 | no | 0 |
| E4 | F30 | 23 | 1 (1) | 0.043 | fewer than 2 events or non-events | n/a | no | fewer than 2 events or non-events | n/a | no | 1 (2024-06-09) |
| S3 | E7 | 52 | 12 (5) | 0.231 | 2.26 [0.32, 4.20] | 1.454 | no | 3.20 [0.38, 6.02] | 1.272 | no | 0 |
| S3 | E30 | 12 | 3 (3) | 0.250 | -1.69 [-4.96, 1.57] | 2.960 | no | -12.44 [-30.46, 5.59] | 2.977 | no | 0 |
| S3 | F7 | 52 | 5 (3) | 0.096 | 0.68 [-0.46, 1.82] | 1.358 | no | 1.14 [-0.84, 3.12] | 0.961 | yes | 0 |
| S3 | F30 | 12 | 3 (3) | 0.250 | -0.29 [-1.12, 0.54] | 3.089 | no | -1.19 [-3.59, 1.21] | 1.801 | no | 0 |

BTC cells meeting the tolerance: recalibrated 4/16, raw 1/16. The S3 row is reported only (D6.3 contamination discount: an S3 t below 2.59 (K = 145; 2.49 at K = 78) is consistent with selection noise); S3 effect (mean over the four events of |log obs/pred| raw - recalibrated): +0.233. FHS Layer 0 first forecast: {'F7': '2012-09-01', 'F30': '2012-09-01'}.

Daily-origin version (reference only, not the pass construction): recalibrated cells meeting 3/16, raw 2/16.

Traditional markets, pooled NASDAQ + Nikkei + Brent by calendar decade (each asset recalibrated on its own past):

| decade | event | blocks | events | assets | raw slope (90% CI) | raw obs/pred | raw meets | recal slope (90% CI) | recal obs/pred | recal meets |
|---|---|---|---|---|---|---|---|---|---|---|
| 1950s | E30 | 103 | 9 | NIKKEI | 0.18 [-0.85, 1.22] | 1.351 | no | 0.08 [-0.32, 0.47] | 0.719 | no |
| 1950s | E7 | 438 | 68 | NIKKEI | 0.85 [0.18, 1.51] | 1.110 | yes | 0.03 [-0.28, 0.35] | 0.949 | no |
| 1960s | E30 | 119 | 15 | NIKKEI | 0.48 [-0.88, 1.84] | 1.222 | no | -0.02 [-1.76, 1.71] | 0.913 | no |
| 1960s | E7 | 500 | 97 | NIKKEI | 1.56 [1.00, 2.13] | 1.147 | no | 1.39 [0.84, 1.94] | 0.965 | no |
| 1970s | E30 | 201 | 32 | NASDAQ, NIKKEI | 0.70 [0.25, 1.16] | 0.956 | yes | 0.43 [0.21, 0.65] | 0.688 | no |
| 1970s | E7 | 848 | 174 | NASDAQ, NIKKEI | 0.80 [0.57, 1.02] | 0.921 | yes | 0.33 [0.13, 0.52] | 0.850 | no |
| 1980s | E30 | 248 | 34 | BRENT, NASDAQ, NIKKEI | 1.21 [0.61, 1.81] | 0.930 | yes | 1.02 [0.23, 1.81] | 0.874 | yes |
| 1980s | E7 | 1048 | 187 | BRENT, NASDAQ, NIKKEI | 1.02 [0.74, 1.30] | 0.905 | yes | 1.16 [0.82, 1.51] | 0.926 | yes |
| 1990s | E30 | 330 | 46 | BRENT, NASDAQ, NIKKEI | 0.83 [0.24, 1.42] | 0.951 | yes | 0.18 [-0.31, 0.67] | 1.023 | no |
| 1990s | E7 | 1388 | 283 | BRENT, NASDAQ, NIKKEI | 0.85 [0.60, 1.09] | 1.001 | yes | 0.81 [0.55, 1.06] | 1.045 | yes |
| 2000s | E30 | 341 | 50 | BRENT, NASDAQ, NIKKEI | 0.94 [0.27, 1.62] | 1.090 | yes | 1.06 [0.24, 1.88] | 1.117 | yes |
| 2000s | E7 | 1440 | 291 | BRENT, NASDAQ, NIKKEI | 1.44 [1.14, 1.73] | 1.029 | no | 1.62 [1.29, 1.95] | 1.031 | no |
| 2010s | E30 | 355 | 38 | BRENT, NASDAQ, NIKKEI | 1.22 [0.45, 2.00] | 0.820 | yes | 1.32 [0.55, 2.09] | 0.830 | no |
| 2010s | E7 | 1497 | 278 | BRENT, NASDAQ, NIKKEI | 0.79 [0.50, 1.07] | 0.973 | yes | 0.79 [0.51, 1.07] | 0.971 | yes |
| 2020s | E30 | 211 | 26 | BRENT, NASDAQ, NIKKEI | 1.93 [1.11, 2.75] | 0.972 | no | 1.60 [0.83, 2.36] | 0.992 | no |
| 2020s | E7 | 887 | 163 | BRENT, NASDAQ, NIKKEI | 1.05 [0.76, 1.34] | 0.964 | yes | 1.01 [0.72, 1.30] | 0.960 | yes |

Decades meeting the tolerance (both events): recalibrated 1/8 = 0.12 (cells: 0.38); raw 4/8 = 0.50.

Tolerance reading (D-B1-8, recorded in fix round 1): the code reads 'calibration-in-the-large within +-25% of the observed rate' as |obs/pred - 1| <= 0.25 (obs/pred in [0.75, 1.25]). The literal alternative |pred/obs - 1| <= 0.25 (obs/pred in [0.8, 1.333]), recounted from the stored cells with the slope and event conditions unchanged: BTC cells recalibrated 4/16 (coded reading 4/16), raw 1/16 (1/16); decades recalibrated 0.12 (0.12), raw 0.50 (0.50); daily-origin reference recalibrated 3/16 (3/16); cells that meet under one reading only: none. Rule met under the coded / literal reading: no / no; the verdict does not depend on the reading.

- **Verdict: failed** (rule not met: needs all 16 BTC cells and >= 80% of decades, recalibrated; label descriptive-shadow). 'Layer 0 without recalibration does not': raw BTC cells 1/16, raw decades 0.50 (reported; not part of the pass line). program FDR (D6.4, gate as written, Holm primary) 0.000, FWER 0.000.

## B1.4 crash_tail_model-H5: post-crash and post-flush state

O = event days among the post-trigger origins (rows t .. t + 29, or t .. t + 20 for trading-day series, union per asset), E = the sum of Layer-0 probabilities over them; ratio = O / E. p = max(two-sided date-cluster bootstrap p of ratio = 1, exact Poisson p). Holm-8. Categories: CI below 1 (advisory note only, never a guard on an order), CI contains 1 (no extra risk recorded; non-rejection is not support, 2.8), CI above 1 (guard rejected; candidate flag for a later PREREG).

| arm | triggers (clusters) | post-trigger origins | O | E | O/E | 95% CI | p boot | p Poisson | Holm-8 p | category | S3 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B1.4-drop3sd-E7 | 417 (220) | 11235 | 2367 | 2268.0 | 1.044 | [0.949, 1.139] | 0.3763 | 0.0397 | 1.0000 | CI contains 1 | not reached (rule not met) |
| B1.4-drop3sd-E30 | 417 (220) | 11189 | 1519 | 1455.2 | 1.044 | [0.828, 1.267] | 0.7223 | 0.0983 | 1.0000 | CI contains 1 | not reached (rule not met) |
| B1.4-oiflush-E7 | 18 (14) | 469 | 68 | 67.9 | 1.002 | [0.687, 1.286] | 0.9914 | 1.0000 | 1.0000 | CI contains 1 | not reached (rule not met) |
| B1.4-oiflush-E30 | 18 (14) | 469 | 10 | 36.5 | 0.274 | [0.000, 0.685] | 0.0016 | 4.6e-07 | 0.0112 | CI below 1 | **killed**: S3 O/E 15.336 (O 29, E 1.9; 2 trigger days in S3, scored post-trigger origins only after 2026-05-04 (one cluster); SE not estimable) |

B1.4-drop3sd-E7 by sample (descriptive): traditional: O 1654, E 1537.0, O/E 1.076, triggers 336; alts: O 587, E 596.2, O/E 0.985, triggers 65; BTC S1: O 94, E 96.2, O/E 0.977, triggers 35; BTC S2: O 32, E 38.6, O/E 0.829, triggers 9.
  BTC S3 (kill-only; D6.3 contamination discount: an S3 t below 2.59 (K = 145; 2.49 at K = 78) is consistent with selection noise): O 8, E 11.8, O/E 0.678, triggers 3.
  Borderline set (BTC E7, 2014-01-01..2025-12-08): 57 origins in the window; post-trigger origins on a borderline origin: 15 (2014-04-03, 2014-04-04, 2014-09-28, 2014-10-02, 2015-08-22, 2016-01-24, 2018-12-03, 2021-05-25, 2021-06-04, 2022-06-24, 2022-08-21, 2022-08-23, 2022-08-25, 2022-09-10, 2025-10-14); BTC O/E with their flags flipped: 0.972.

B1.4-drop3sd-E30 by sample (descriptive): traditional: O 1221, E 1054.2, O/E 1.158, triggers 336; alts: O 231, E 333.6, O/E 0.692, triggers 65; BTC S1: O 27, E 46.7, O/E 0.578, triggers 35; BTC S2: O 40, E 20.6, O/E 1.940, triggers 9.
  BTC S3 (kill-only; D6.3 contamination discount: an S3 t below 2.59 (K = 145; 2.49 at K = 78) is consistent with selection noise): O 0, E 6.1, O/E 0.000, triggers 3.
  Borderline set (BTC E30, 2014-01-01..2025-12-08): 12 origins in the window; post-trigger origins on a borderline origin: 2 (2025-10-20, 2025-11-08); BTC O/E with their flags flipped: 0.995.

- Context for B1.4-drop3sd-E7 (descriptive, not a test): Layer 0's O/E over every scored origin of the same assets and windows 1.030 (O 10802, E 10485.5, 61651 origins).
- Context for B1.4-drop3sd-E30 (descriptive, not a test): Layer 0's O/E over every scored origin of the same assets and windows 0.958 (O 6546, E 6833.3, 61164 origins).
- Context for B1.4-oiflush-E7 (descriptive, not a test): Layer 0's O/E over every scored origin of the same assets and windows 1.129 (O 231, E 204.6, 1553 origins).
- Context for B1.4-oiflush-E30 (descriptive, not a test): Layer 0's O/E over every scored origin of the same assets and windows 0.857 (O 91, E 106.2, 1530 origins).

Open-interest flush detection (daily rule, D-B1-3): 20 flush days out of 1926 scored days after the burn-in to 2021-09-01 (31 days had the day's 60-minute OI drop below the expanding 5th percentile; the price-down condition kept 20); trigger days: 2021-09-07, 2021-12-04, 2022-06-08, 2023-01-21, 2023-04-26, 2023-06-30, 2023-07-14, 2023-08-17, 2023-09-27, 2023-11-09, 2023-12-11, 2024-01-03, 2024-01-09, 2024-02-28, 2024-03-05, 2024-04-13, 2024-08-05, 2025-02-25, 2026-05-04, 2026-12-04.
- Zero open-interest rows (D-B1-17, documented in fix round 1): 481 of 659,174 rows of the Binance BTCUSDT 5-minute metrics cache have sum_open_interest = 0 (2021-05-22..2026-10-15; by year 2021 10, 2022 117, 2023 16, 2024 305, 2025 25, 2026 8), on 24 engine days (23 after the burn-in); 0 rows are NaN. The registered code reads a row <= 0 as missing (no log, so no 60-minute change is formed across it); none of the 20 flush days falls on a day with a zero row. Read as log(0) instead, the zeros give -inf 60-minute changes and 37 flush days (17 added, 17 of them on a day with a zero row; 0 removed): detection only, no outcome computed under that reading; the arms use the registered rule.
- B1.4-oiflush-E7 borderline: 7 post-trigger origins on a borderline origin; O/E with their flags flipped: 1.046.
- B1.4-oiflush-E7 S3: O 11, E 3.6, O/E 3.030, triggers 2 (D6.3 contamination discount: an S3 t below 2.59 (K = 145; 2.49 at K = 78) is consistent with selection noise).
- B1.4-oiflush-E30 borderline: 0 post-trigger origins on a borderline origin; O/E with their flags flipped: n/a.
- B1.4-oiflush-E30 S3: O 29, E 1.9, O/E 15.336, triggers 2 (D6.3 contamination discount: an S3 t below 2.59 (K = 145; 2.49 at K = 78) is consistent with selection noise).

Drop-trigger counts per asset: NASDAQ 128, NIKKEI 146, BRENT 72, ETHUSDT#0 30, LTCUSDT#0 23, XRPUSDT#0 26, BNBUSDT#0 23, ADAUSDT#0 14, BCHUSDT#0 13, LINKUSDT#0 18, TRXUSDT#0 22, BTC 54.

- **B1.4-drop3sd-E7: failed** (CI contains 1; label descriptive-shadow). program FDR (D6.4, gate as written, Holm primary) 0.000, FWER 0.000.
- **B1.4-drop3sd-E30: failed** (CI contains 1; label powered). program FDR (D6.4, gate as written, Holm primary) 0.000, FWER 0.000.
- **B1.4-oiflush-E7: failed** (CI contains 1; label descriptive-shadow). program FDR (D6.4, gate as written, Holm primary) 0.000, FWER 0.000.
- **B1.4-oiflush-E30: failed** (CI below 1; rule met, then killed by the S3 rule of 2.3; label descriptive-shadow). program FDR (D6.4, gate as written, Holm primary) 0.000, FWER 0.000.

## Fix round 1: changes against the registered run

The registered run (out/B1/B1_registered_run.json) against the fix-round-1 rerun, for every number that changed. Everything else was recomputed and asserted identical (0 differences over 41 checks): B1.1's pooled traditional sample, mirror, placebo and BTC windows S0-S3; the open-interest arms (pooled, S3, borderline); the traditional and BTC parts, BTC S3 rows and borderline sets of the drop arms; the flush days; the panels of every asset but TRX; the BTC dLS series and BTC panel files written for B2 and B3; and the B1.2 and B1.3 statuses under the recomputed Holm-8 family.

| arm | quantity | registered run | fix round 1 |
|---|---|---|---|
| B1.1-F3F4 | alt block blocks; events (episodes); TRX blocks | 541; 31 (10); 57 | 553; 31 (10); 69 |
| B1.1-F3F4 | alt block span | 2019-05-28..2025-10-30 | 2019-05-28..2025-10-30 |
| B1.1-F3F4 | alt block flag active | 0.209 | 0.204 |
| B1.1-F3F4 | alt block dLS (95% CI) | -0.00002 [-0.00613, 0.00850] | -0.00002 [-0.00599, 0.00833] |
| B1.1-F3F4 | alt block two-sided p; Brier skill; clusters | 0.8946; +0.0022; 74 | 0.8946; +0.0022; 74 |
| B1.1-F3F4 | condition (iv) alt dLS > 0 | no | no |
| B1.1-F4b | alt block blocks; events (episodes); TRX blocks | 541; 31 (10); 57 | 553; 31 (10); 69 |
| B1.1-F4b | alt block span | 2019-05-28..2025-10-30 | 2019-05-28..2025-10-30 |
| B1.1-F4b | alt block flag active | 0.102 | 0.105 |
| B1.1-F4b | alt block dLS (95% CI) | -0.00451 [-0.00750, -0.00190] | -0.00466 [-0.00765, -0.00208] |
| B1.1-F4b | alt block two-sided p; Brier skill; clusters | 0.0004; -0.0212; 74 | 0.0004; -0.0222; 74 |
| B1.1-F4b | condition (iv) alt dLS > 0 | no | no |
| B1.4-drop3sd-E7 | triggers (clusters); post-trigger origins | 415 (220); 11152 | 417 (220); 11235 |
| B1.4-drop3sd-E7 | O; E | 2367; 2264.2 | 2367; 2268.0 |
| B1.4-drop3sd-E7 | O/E (95% CI) | 1.0454 [0.950, 1.143] | 1.0437 [0.949, 1.139] |
| B1.4-drop3sd-E7 | p boot; p Poisson; p; Holm-8 p | 0.3607; 0.0326; 0.3607; 1.0000 | 0.3763; 0.0397; 0.3763; 1.0000 |
| B1.4-drop3sd-E7 | alts part: O, E, O/E, triggers | 587, 592.4, 0.991, 63 | 587, 596.2, 0.985, 65 |
| B1.4-drop3sd-E7 | Layer-0 context O/E (origins) | 1.032 (61280) | 1.030 (61651) |
| B1.4-drop3sd-E30 | triggers (clusters); post-trigger origins | 415 (220); 11129 | 417 (220); 11189 |
| B1.4-drop3sd-E30 | O; E | 1519; 1453.9 | 1519; 1455.2 |
| B1.4-drop3sd-E30 | O/E (95% CI) | 1.0448 [0.829, 1.268] | 1.0439 [0.828, 1.267] |
| B1.4-drop3sd-E30 | p boot; p Poisson; p; Holm-8 p | 0.7155; 0.0915; 0.7155; 1.0000 | 0.7223; 0.0983; 0.7223; 1.0000 |
| B1.4-drop3sd-E30 | alts part: O, E, O/E, triggers | 231, 332.3, 0.695, 63 | 231, 333.6, 0.692, 65 |
| B1.4-drop3sd-E30 | Layer-0 context O/E (origins) | 0.960 (60793) | 0.958 (61164) |
| B1.4 | TRX drop triggers | TRXUSDT#0 19, TRXUSDT#1 0 | TRXUSDT#0 22 |
| B1.1, B1.4 | Holm-8 adjusted p (all 8 arms) | B1.1-F3F4 1.0000, B1.1-F4b 0.0032, B1.2-bottom 1.0000, B1.2-top 1.0000, B1.4-drop3sd-E7 1.0000, B1.4-drop3sd-E30 1.0000, B1.4-oiflush-E7 1.0000, B1.4-oiflush-E30 0.0112 | B1.1-F3F4 1.0000, B1.1-F4b 0.0032, B1.2-bottom 1.0000, B1.2-top 1.0000, B1.4-drop3sd-E7 1.0000, B1.4-drop3sd-E30 1.0000, B1.4-oiflush-E7 1.0000, B1.4-oiflush-E30 0.0112 |
| all 9 arms | status (rule met) | B1.1-F3F4 failed (no), B1.1-F4b failed (no), B1.2-bottom failed (no), B1.2-top failed (no), B1.3 failed (no), B1.4-drop3sd-E7 failed (no), B1.4-drop3sd-E30 failed (no), B1.4-oiflush-E7 failed (no), B1.4-oiflush-E30 failed (yes) | B1.1-F3F4 failed (no), B1.1-F4b failed (no), B1.2-bottom failed (no), B1.2-top failed (no), B1.3 failed (no), B1.4-drop3sd-E7 failed (no), B1.4-drop3sd-E30 failed (no), B1.4-oiflush-E7 failed (no), B1.4-oiflush-E30 failed (yes) |

No verdict or rule-met flag changed. B1.1-F3F4's alt dLS -0.00002 -> -0.00002, B1.1-F4b's -0.00451 -> -0.00466 (condition (iv) needs > 0); the pooled drop O/E E7 1.0454 -> 1.0437, E30 1.0448 -> 1.0439 (CI containing 1 in both runs).

## Verification log

Adversarial verification of the registered run (4 findings, all minor). Each finding and what was done:

| # | severity | finding | outcome | what was done |
|---|---|---|---|---|
| 1 | minor | lib.split_assets (batch L) splits TRXUSDT at 2024-12-03 with no gap: under pandas 3 the kline index is in ms and the median step (computed for ns) is 1e-06 days, so any daily move above 90% starts a new id; TRX's last 371 rows dropped out of the B1.1 alt block and the B1.4 pooled drop sample | **fixed** (counted rerun, 2.14) | corrected copy split_assets_b1 in b1_crash.py (lib.py not edited); B1.1 and B1.4 rerun as 6 counted variant trials plus one vault_open; B1.2 and B1.3 carried; every number without an alt input asserted identical (0 differences); alt block 553 blocks, F4b alt dLS -0.00466, F3F4 alt dLS -0.00002, drop triggers 417, O/E E7 1.0437 and E30 1.0439, as the verifier computed; no verdict changed; D-B1-16; reported to the coordinator and batch L (B10) |
| 2 | minor | 481 zero sum_open_interest rows in the Binance metrics cache, silently treated as missing by the flush rule and not mentioned in the data notes | **fixed** (documented; no rerun needed) | the treatment (masked as missing) was already in the registered code and stays; D-B1-17 and the data and B1.4 notes give the count, the dates, and the detection count under the log(0) reading (37 flush days vs 20, matching the verifier) |
| 3 | minor | B1.3's tolerance coded as abs(obs/pred - 1) <= 0.25; the literal reading abs(pred/obs - 1) <= 0.25 was not listed among the D-B1-8 interpretations | **fixed** (documented; no rerun needed) | D-B1-8 records the coded reading; both readings recounted from the stored cells: recalibrated 4/16 and 4/16, raw 1/16 and 1/16, decades 0.12 and 0.12 (raw 0.50 and 0.50); no cell differs; the B1.3 verdict is the same |
| 4 | minor | D-B1-3's daily open-interest flush rule makes the trigger much rarer than the per-row wording; the only arm that met its in-window rule (oiflush-E30) depends on it; the in-window "CI below 1" should not be cited as evidence for a post-flush guard | **open: needs the owner's or coordinator's approval** (documented; the verdict does not depend on it) | the implementer cannot approve its own interpretation: D-B1-3 now says approval is pending; the verdict notes and consequences say the in-window result depends on the reading and is not evidence for a post-flush guard or note; the S3 kill is stated to rest on one scored cluster (S3 trigger days 2026-05-04, 2026-12-04; scored post-trigger origins only after 2026-05-04); the arm stays failed whatever the approval |

For the coordinator and batch L (not changed by B1, which may not edit lib.py): lib.split_assets needs the unit-independent step before B10 runs, since B10 applies the rule to every USDT pair and would otherwise split any coin with a daily move above 90% without a gap. Seen in passing: lib.cex_quotes computes stale_min from index.asi8 // 60e9 and lib.replay_book computes t from index.asi8 // 1e9, both assuming nanoseconds while lib.minutes and lib.cex_quotes return second-unit indexes under pandas 3 (stale_min is then always 0); B1 uses neither, B5 computes its own staleness.

## Consequences (PREREG B1.1-B1.4, 2.12)

- **B1.1-F3F4: failed.** the F3 + F4 layer is dropped from M*.
- **B1.1-F4b: failed.** the vol-of-vol flag F4b is dropped from M*.
- Either way B3's primary gate model M0 contains F3 and F4 with beta = 0.4, fixed a priori (B3 shared), whatever B1 shows. The BTC Layer 0, flags and VRP flags used here are in out/B1/btc_layer0_flags.csv for B2 and B3.
- **B1.2-bottom: failed.** the IV term stays out of the crash model.
- **B1.2-top: failed.** the IV term stays out of the crash model.
- **B1.3: failed.** The crash monitor carries an explicit "uncalibrated" label and its alarm band is widened to the observed spread: BTC era x event obs/pred from 0.65 to 1.13 recalibrated (0.85 to 1.57 raw) over the 16 cells (weight-0 monitor setting; no live change, 2.12). M* is not required to carry the recalibration.
- **B1.4-drop3sd-E7: CI contains 1.** recorded; nothing changes (the trigger is not counted as a crash flag; a non-rejection is not support by itself, 2.8).
- **B1.4-drop3sd-E30: CI contains 1.** recorded; nothing changes (the trigger is not counted as a crash flag; a non-rejection is not support by itself, 2.8).
- **B1.4-oiflush-E7: CI contains 1.** recorded; nothing changes (the trigger is not counted as a crash flag; a non-rejection is not support by itself, 2.8).
- **B1.4-oiflush-E30: CI below 1 in its window, then killed by the S3 rule (2.3), so failed.** No advisory note is logged; nothing changes. (A pass would only have logged an advisory note with no effect on any order.) The in-window result depends on the daily flush reading of D-B1-3 (approval pending) and is not evidence for a post-flush guard or note.
- M* composition choices decided by B1 (for B3, which registers the 9 choices, D-L8): F3 + F4 layer out; F4b out; IV/VRP bottom out; IV/VRP top out; recalibration not required. B2 decides the crypto flags.

## Data and construction notes

- Switch date (2.5): 2017-12-31 (EWMA sigma-hat before, har5_cal_bc from it on), as batch L printed.
- Alt asset ids (B10 rule: a gap of 30 days or more, or a > 90% move across a gap, starts a new id; every split printed), from fix round 1 by b1_crash.split_assets_b1 (D-B1-16): ETHUSDT: ETHUSDT#0 2017-08-17..2025-12-08 (3036 rows); LTCUSDT: LTCUSDT#0 2017-12-13..2025-12-08 (2918 rows); XRPUSDT: XRPUSDT#0 2018-05-04..2025-12-08 (2776 rows); BNBUSDT: BNBUSDT#0 2017-11-06..2025-12-08 (2955 rows); ADAUSDT: ADAUSDT#0 2018-04-17..2025-12-08 (2793 rows); BCHUSDT: BCHUSDT#0 2019-11-28..2025-12-08 (2203 rows); LINKUSDT: LINKUSDT#0 2019-01-16..2025-12-08 (2519 rows); TRXUSDT: TRXUSDT#0 2018-06-11..2025-12-08 (2738 rows). No alt has a gap of more than one day in its daily klines, so no alt splits. The registered run used lib.split_assets, which split TRXUSDT into TRXUSDT#0 2018-06-11..2024-12-02 (2367 rows), TRXUSDT#1 2024-12-03..2025-12-08 (371 rows) with no gap (the unit bug of D-B1-16; TRX rose 96% on 2024-12-03); that second id had no Layer 0, so TRX's last 371 rows were out of the registered run's alt block and pooled drop sample.
- FRED SP500 covers 2016-12-16 onward (FRED's 10-year window), so the VIX-SP500 pair starts when SP500's Layer 0 exists. Every traditional and alt series is cut at 2025-12-08 before any computation.
- NASDAQ: 1971-02-05..2025-12-08 (13828 rows); Layer 0 first {'E7': '1972-10-19', 'E30': '1972-11-13', 'M30': '1972-11-13'}; clipped {'E7': 0, 'E30': 0, 'M30': 0}; flags first active {'F3': '1975-07-10', 'F4': '1972-09-05', 'F4b': '1973-02-02'}, active share F3 0.142, F4 0.067, F4b 0.111.
- NIKKEI: 1949-05-16..2025-12-08 (19013 rows); Layer 0 first {'E7': '1951-02-02', 'E30': '1951-02-27', 'M30': '1951-02-27'}; clipped {'E7': 0, 'E30': 0, 'M30': 0}; flags first active {'F3': '1951-05-18', 'F4': '1950-06-20', 'F4b': '1950-07-20'}, active share F3 0.052, F4 0.060, F4b 0.095.
- BRENT: 1987-05-20..2025-12-08 (8894 rows); Layer 0 first {'E7': '1989-02-02', 'E30': '1989-02-24', 'M30': '1989-02-24'}; clipped {'E7': 0, 'E30': 0, 'M30': 0}; flags first active {'F3': '1989-07-04', 'F4': '1989-09-19', 'F4b': '1990-01-15'}, active share F3 0.112, F4 0.059, F4b 0.062.
- SP500: 2016-12-16..2025-12-08 (2256 rows); Layer 0 first {'E7': '2018-09-06', 'E30': '2018-09-28', 'M30': '2018-09-28'}; clipped {'E7': 0, 'E30': 0, 'M30': 0}; flags first active {'F3': '2019-11-22', 'F4': '2024-06-27', 'F4b': '2018-02-22'}, active share F3 0.104, F4 0.012, F4b 0.074.
- ETHUSDT#0: 2017-08-17..2025-12-08 (3036 rows); Layer 0 first {'E7': '2019-05-05', 'E30': '2019-05-28', 'M30': '2019-05-28'}; clipped {'E7': 0, 'E30': 0, 'M30': 0}; flags first active {'F3': '2019-09-06', 'F4': '2019-05-09', 'F4b': '2018-12-26'}, active share F3 0.177, F4 0.060, F4b 0.060.
- LTCUSDT#0: 2017-12-13..2025-12-08 (2918 rows); Layer 0 first {'E7': '2019-08-31', 'E30': '2019-09-23', 'M30': '2019-09-23'}; clipped {'E7': 0, 'E30': 0, 'M30': 0}; flags first active {'F3': '2019-12-14', 'F4': '2019-09-22', 'F4b': '2019-04-01'}, active share F3 0.093, F4 0.049, F4b 0.121.
- XRPUSDT#0: 2018-05-04..2025-12-08 (2776 rows); Layer 0 first {'E7': '2020-01-20', 'E30': '2020-02-12', 'M30': '2020-02-12'}; clipped {'E7': 0, 'E30': 0, 'M30': 0}; flags first active {'F3': '2020-08-02', 'F4': '2020-07-04', 'F4b': '2020-03-16'}, active share F3 0.209, F4 0.045, F4b 0.110.
- BNBUSDT#0: 2017-11-06..2025-12-08 (2955 rows); Layer 0 first {'E7': '2019-07-25', 'E30': '2019-08-17', 'M30': '2019-08-17'}; clipped {'E7': 0, 'E30': 0, 'M30': 0}; flags first active {'F3': '2019-11-20', 'F4': '2020-06-26', 'F4b': '2019-01-06'}, active share F3 0.076, F4 0.049, F4b 0.070.
- ADAUSDT#0: 2018-04-17..2025-12-08 (2793 rows); Layer 0 first {'E7': '2020-01-03', 'E30': '2020-01-26', 'M30': '2020-01-26'}; clipped {'E7': 0, 'E30': 0, 'M30': 0}; flags first active {'F3': '2020-07-02', 'F4': '2019-09-19', 'F4b': '2019-09-29'}, active share F3 0.112, F4 0.048, F4b 0.154.
- BCHUSDT#0: 2019-11-28..2025-12-08 (2203 rows); Layer 0 first {'E7': '2021-08-15', 'E30': '2021-09-07', 'M30': '2021-09-07'}; clipped {'E7': 0, 'E30': 0, 'M30': 0}; flags first active {'F3': '2023-07-01', 'F4': '2022-10-28', 'F4b': '2021-05-22'}, active share F3 0.057, F4 0.039, F4b 0.051.
- LINKUSDT#0: 2019-01-16..2025-12-08 (2519 rows); Layer 0 first {'E7': '2020-10-03', 'E30': '2020-10-26', 'M30': '2020-10-26'}; clipped {'E7': 0, 'E30': 0, 'M30': 0}; flags first active {'F3': '2021-01-16', 'F4': '2022-04-08', 'F4b': '2020-03-17'}, active share F3 0.029, F4 0.034, F4b 0.038.
- TRXUSDT#0: 2018-06-11..2025-12-08 (2738 rows); Layer 0 first {'E7': '2020-02-27', 'E30': '2020-03-21', 'M30': '2020-03-21'}; clipped {'E7': 0, 'E30': 0, 'M30': 0}; flags first active {'F3': '2020-08-09', 'F4': '2020-07-11', 'F4b': '2020-03-14'}, active share F3 0.088, F4 0.072, F4b 0.100.
- BTC: 2011-08-18..2026-12-08 (5592 rows); Layer 0 first {'E7': '2013-05-05', 'E30': '2013-05-28', 'M30': '2013-05-28'}; clipped {'E7': 0, 'E30': 0, 'M30': 0}; flags first active {'F3': '2013-11-07', 'F4': '2012-11-30', 'F4b': '2012-10-17'}, active share F3 0.016, F4 0.053, F4b 0.050.
- VRP_VIX: VRP from 2016-12-16; bottom-decile flag active on 0.115 of rows, top 0.113.
- VRP_VXN: VRP from 2001-02-02; bottom-decile flag active on 0.077 of rows, top 0.012.
- VRP_OVX: VRP from 2007-05-10; bottom-decile flag active on 0.070 of rows, top 0.049.
- VRP_DVOL: VRP from 2021-03-24; bottom-decile flag active on 0.031 of rows, top 0.013.
- VRP_BVOL: VRP from 2023-06-20; bottom-decile flag active on 0.014 of rows, top 0.006.
- Binance metrics open interest (D-B1-17): 481 rows with sum_open_interest = 0 (2021-05-22..2026-10-15, 24 engine days), 0 NaN rows, of 659,174; zeros are read as missing by the registered flush rule (B1.4 section).

## Deviations (2.14)

- **D-B1-1 Download cache.** Public downloads (FRED, Binance klines and BVOL files, Deribit DVOL) are cached under the session scratchpad (r2data/) through lib.dl and logged in out/downloads.jsonl, as batch L set up (D-L1). FRED serves no free gold price series (GOLDAMGBD228NLBM answers 404), so gold is omitted from B1.2, as the entry prescribes ("gold only if FRED serves a free gold price series, otherwise omitted"); this is the pre-written branch, not a substitution.
- **D-B1-2 BVOL loading.** lib.bvol concatenates every tick (~77 million rows with three text columns), which does not fit safely in this machine's 15 GB. b1_crash.bvol_daily reads the same daily files (same URLs and cache names, through lib.dl and lib's zip parser) one at a time and keeps the last tick of each UTC day. Same data, same daily value; BVOL is reported only (no pass uses it).
- **D-B1-3 Open-interest flush, daily rule (interpretation, fixed on synthetic data before any real outcome).** B1.4 defines the flush as "the 60-minute OI change below its expanding 5th percentile together with a price drop" and does not say at what resolution the percentile is taken. Read per 5-minute row, about 5% of rows qualify and a flush falls on almost every day (1,730 of ~1,920 days, one date cluster, in the synthetic development run), so "post-flush" would be every day and the trigger could not describe a rare flush (the note's liquidation cascades; the power table assumed ~12 clustered flushes). The rule used: per engine day, the day's most negative 60-minute log change of sum_open_interest (5-minute grid) below the expanding 5th percentile of that daily series, with the Bitstamp price down over the same 60 minutes, after the 365-day input burn-in of 2.7 (from 2021-09-01). In the synthetic run this gave 62 flush days in 21 clusters. **Approval status (fix round 1): pending.** The verifier re-derived the rule independently (18 in-window flush days in 14 clusters, the same numbers) and asked that the owner or coordinator approve the reading; the implementer cannot approve its own interpretation, so it stays open here. The only arm that met its in-window rule, B1.4-oiflush-E30, depends on this reading; its final verdict (failed, S3 kill) does not. The in-window "CI below 1" is not cited anywhere as evidence for a post-flush guard or note.
- **D-B1-4 Holm family (interpretation).** "Holm across the pooled traditional-market tests of this batch (H1, H2, H5)" is applied to all 8 arms of B1.1, B1.2 and B1.4, as the hashed power table did ('Holm 8'): the stricter reading (D-L10's policy). The 6 pooled traditional arms (without the two BTC-only open-interest arms) are printed beside it; no verdict differs between the two readings unless stated in the verdict notes.
- **D-B1-5 Rows for trading-day series (interpretation).** 2.7 converts horizons (x 5/7) and the trailing year (252 rows) for trading-day series. The flag windows use the same calendar-equivalent conversion: 1-year return 252 rows, trailing 2 years 504 rows, "20 consecutive days" 14 rows, the 60-day SD 43 rows; the "365 days of input history" rule is applied in calendar days on every series.
- **D-B1-6 B1.2 two-sided test (interpretation).** "Pooled two-sided p < 0.05 (Holm) in one tail" with beta fixed at 0.4 and no assumed sign: the two signed models logit P0 + 0.4 x flag and logit P0 - 0.4 x flag are each tested one-sided (cluster-bootstrap percentile p of mean dLS <= 0) and p = min(1, 2 min(p+, p-)); the sign found is the one with the smaller one-sided p. At most one of the two can have dLS > 0.
- **D-B1-7 B1.2 crypto sample (interpretation).** "The same sign in the crypto DVOL sample" is judged on the DVOL windows S1 + S2 pooled (2021-03-24..2025-12-08), the one DVOL sample of the hashed power table; S1 and S2 are printed separately.
- **D-B1-8 B1.3 construction (interpretation).** Cells use non-overlapping H-day blocks from each era's first scored origin (the power table's construction; the daily-origin version is printed as a reference and decides nothing); each era is a window of its own (purge H at its end, 2.3 rule 1); 2024-01-01..2024-01-10 falls in no era, as the eras are written. Traditional decades use E7 and E30 only (BTC's fixed thresholds of F7 and F30 are BTC-specific: about 1% of days in the equity indices, crash note section 3; the power table also modelled E7 and E30), pooled over NASDAQ, Nikkei and Brent by calendar decade, and a decade meets the tolerance only if both of its cells do (the stricter of the decade and cell readings; the cell share is printed). The pass line's condition is the recalibrated version; "Layer 0 without recalibration does not" is reported (the pass line does not include it, nor did the power table). Tolerance reading (recorded in fix round 1): "calibration-in-the-large within +-25% of the observed rate" is coded as |obs/pred - 1| <= 0.25; the literal reading |pred/obs - 1| <= 0.25 (the prediction within 25% of the observed rate) gives the same BTC cell, decade and daily-reference counts (recounted from the stored cells, B1.3 section), so the verdict does not depend on the reading and nothing was rerun.
- **D-B1-9 B1.4 construction (interpretation).** Post-trigger origins are rows t .. t + 29 (t .. t + 20 for trading-day series), starting at the close of the trigger day (the first decision after the drop is observed), the union per asset; the BTC component of the pooled drop sample is 2014-01-01..2025-12-08 (S0 is a separate rung, S3 kill-only); p is the larger of the date-cluster bootstrap p and the exact Poisson p (the power table's rule that a CI is never tighter than the exact count bound). Layer 0's O/E over all scored origins of the same samples is printed beside each ratio as context (descriptive).
- **D-B1-10 Layer 0 numerics (construction).** Layer 0 for E-events needs 365 (252) label-closed origins with a defined event and is clipped to [0.001, 0.999] so that log scores exist (clipped counts printed per asset); lib wf_base_rate's output is asserted equal to a cumulative computation. F-event Layer 0 (B1.3): a flat 1-day sigma-hat over the horizon, a monthly refreshed pool of label-closed standardized residuals (at least 365), 20,000 iid paths per refit.
- **D-B1-11 F-CRASH StepM across B1 and B2.** B1 runs before B2, so the joint test over the BTC members of B1 and B2 cannot run here. B1 reports the B1 part (Holm primary per D6.2, StepM cross-check) and saves the per-block BTC dLS series in out/B1/btc_dlogscore_series.csv for B2. No B1 pass uses this test (B1's BTC conditions are sign and calibration conditions, kill-only).
- **D-B1-12 Placebo construction (interpretation).** 2.11 (a): in each of 200 draws the lagged flags of every traditional asset are rolled (circularly) by the same random 30-365 calendar days (rows x 5/7 for trading days); the real pooled dLS must exceed the placebo's 95th percentile. A kill check for survivors only; computed for every B1.1 and B1.2 arm.
- **D-B1-13 B1.3 S3 kill (interpretation).** 2.3's sign rule has no sign for a calibration tolerance; a B1.3 pass would be killed if the S3 mean over the four events of |log(obs/pred)| raw - |log(obs/pred)| recalibrated is <= 0 (recalibration not helping in S3).
- **D-B1-14 DSR.** Not computed: 2.8's DSR bar applies to passes that create a shadow family or a weight-0 money source; B1's passes feed M* (B3 tests the money arms, with their own DSR) and the weight-0 crash monitor (not money).
- **D-B1-15 Development (2.13).** The pipeline was developed on synthetic series (every price series replaced by a stationary bootstrap of its demeaned log returns via lib.synthetic; IV, DVOL, BVOL and open interest synthetic) in a throw-away register (lib.temp_register); only synthetic numbers were printed. The real input series were loaded for their dates and returns only. Two design fixes came from the synthetic runs (D-B1-3, and the descriptive Layer-0 context of D-B1-9); nothing was changed after the registered run started.
- **D-B1-16 lib.split_assets unit bug (a bug found after the run; fix round 1; counted rerun).** lib.split_assets (batch L) takes the median step of the kline index as median(diff(index.asi8)) / 86400e9, which assumes a nanosecond index. Under pandas 3.0.5 the Binance kline index is in milliseconds, so the step comes out as 1e-06 days, "gap > 1.5 x step" holds on every row, and any daily move above 90% starts a new asset id without a gap. TRXUSDT rose 96% on 2024-12-03 with no gap and was split into TRXUSDT#0 2018-06-11..2024-12-02 (2367 rows), TRXUSDT#1 2024-12-03..2025-12-08 (371 rows); the second id had no Layer 0, so TRX's last year was out of the B1.1 alt block and the B1.4 pooled drop sample, and RESULTS_B1 printed the split as legitimate. The B10 rule splits only on a gap of 30 days or more or on a > 90% move across a gap. b1_crash.split_assets_b1 is a corrected copy (the step is the median gap in days from Timedelta seconds, independent of the index unit; the rest is lib's code); lib.py is batch L's file and is not edited. With it no alt splits (no alt has a gap of more than one day). Per 2.14 every arm of the affected entries (B1.1: 2 arms; B1.4: 4 arms, the open-interest arms included although they have no alt input) was rerun and counted (6 variant trials and one vault_open, 2.9); B1.2 and B1.3 have no alt input and were carried. Changes: alt block 541 -> 553 blocks; B1.1-F4b alt dLS -0.00451 -> -0.00466; B1.1-F3F4 alt dLS unchanged at -0.00002; pooled drop sample 415 -> 417 triggers, O/E E7 1.0454 -> 1.0437, E30 1.0448 -> 1.0439. These are exactly the verifier's independent numbers. No verdict changed. Reported to the coordinator and batch L: B10 (every USDT pair, survivorship-free) relies on lib.split_assets through lib.binance_klines and would split any coin with a daily move above 90%; the same nanosecond arithmetic appears in lib.cex_quotes (stale_min) and lib.replay_book (t) on second-unit indexes (not used by B1).
- **D-B1-17 Zero open-interest rows (a data defect, documented in fix round 1).** The Binance BTCUSDT metrics cache has 481 rows with sum_open_interest = 0 (2021-05-22..2026-10-15, on 24 engine days) and 0 NaN rows. The registered flush rule reads a row <= 0 as missing (b1_crash.oi_flush_days: log of g.where(g > 0)), so no 60-minute change is formed across a zero row; this was in the registered code but was not stated in the data notes or deviations. None of the 20 flush days falls on a day with a zero row. Read as log(0) instead, the zeros would give -inf 60-minute changes and 37 flush days (17 added, 17 of them on a day with a zero row), the count the verifier found with its own code; the verifier reproduced the registered 20 flush days only with the zeros masked. Nothing was rerun for this entry: the treatment is unchanged, only documented.

## Trial records (2.9)

Every arm was registered before the run (status registered, family F-CRASH) and updated after it (ran, then passed or failed, with sr = its t and n = observations). B1 read S3 outcomes (BTC S3 kill checks, the DVOL S3, B1.3 and B1.4 S3 rows), so one vault_open trial was added (vault_2025). B1.4-oiflush-E30's status line says "CI below 1; rule met" with status failed: the rule was met in its window and the S3 rule of 2.3 killed it (S3 O/E 15.34). A clarifying line under the same key was attempted after the run and not written, because trials.Trials.add keeps one line per key and status; the register holds only the run's own lines.

Fix round 1 (D-B1-16): the 6 arms of B1.1 and B1.4 were registered again as counted variant trials (kind variant, family F-CRASH, config with fix_round = 1, note 'fix round 1 ...'; a new key, because the config and b1_crash.py changed) before the rerun, and updated after it (ran, then failed); the 6 registered-run keys got an 'archived' line (superseded; they stay counted, trials.count counts every key once); one vault_open was added ('vault opened: research_V0.11 B1 fix round 1'), because the rerun read BTC S3 again. B1.2 and B1.3 were not rerun and keep their registered-run lines. F-CRASH now holds 15 counted trials in out/trials.jsonl (B1: 9 + 6 reruns; B1 adds 2 vault openings to vault_2025).

| time | kind | family | name | status | sr | n | key (16) | note |
|---|---|---|---|---|---|---|---|---|
| 2026-12-17 01:29:13 | test | F-CRASH | B1.1-F3F4 crash_tail_model-H1: batch B1 (crash model, price/ | registered |  |  | 0e9c592f9256523d |  |
| 2026-12-17 01:29:13 | test | F-CRASH | B1.1-F4b crash_tail_model-H1: batch B1 (crash model, price/v | registered |  |  | 3efca2f803d1da2f |  |
| 2026-12-17 01:29:13 | test | F-CRASH | B1.2-bottom crash_tail_model-H2: batch B1 (crash model, pric | registered |  |  | 15a6fc7d764a590e |  |
| 2026-12-17 01:29:13 | test | F-CRASH | B1.2-top crash_tail_model-H2: batch B1 (crash model, price/v | registered |  |  | b70a5085a013ab95 |  |
| 2026-12-17 01:29:13 | test | F-CRASH | B1.3 crash_tail_model-H8: batch B1 (crash model, price/vol a | registered |  |  | cb70bb7b6825d998 |  |
| 2026-12-17 01:29:13 | test | F-CRASH | B1.4-drop3sd-E7 crash_tail_model-H5: batch B1 (crash model,  | registered |  |  | 08fa7292fd737c38 |  |
| 2026-12-17 01:29:13 | test | F-CRASH | B1.4-drop3sd-E30 crash_tail_model-H5: batch B1 (crash model, | registered |  |  | 9ece1491886d4916 |  |
| 2026-12-17 01:29:13 | test | F-CRASH | B1.4-oiflush-E7 crash_tail_model-H5: batch B1 (crash model,  | registered |  |  | 4b528caabd42b9f9 |  |
| 2026-12-17 01:29:13 | test | F-CRASH | B1.4-oiflush-E30 crash_tail_model-H5: batch B1 (crash model, | registered |  |  | d83c16e1ac2ea4ae |  |
| 2026-12-17 01:31:06 | vault_open | vault_2025 | vault opened: research_V0.11 B1 | ran |  |  | vault_open|resea |  |
| 2026-12-17 01:31:06 | test | F-CRASH | B1.1-F3F4 crash_tail_model-H1: batch B1 (crash model, price/ | ran | -1.343 | 1923 | 0e9c592f9256523d |  |
| 2026-12-17 01:31:06 | test | F-CRASH | B1.1-F3F4 crash_tail_model-H1: batch B1 (crash model, price/ | failed | -1.343 | 1923 | 0e9c592f9256523d | rule not met; label descriptive-shadow |
| 2026-12-17 01:31:06 | test | F-CRASH | B1.1-F4b crash_tail_model-H1: batch B1 (crash model, price/v | ran | -3.956 | 1923 | 3efca2f803d1da2f |  |
| 2026-12-17 01:31:06 | test | F-CRASH | B1.1-F4b crash_tail_model-H1: batch B1 (crash model, price/v | failed | -3.956 | 1923 | 3efca2f803d1da2f | rule not met; label descriptive-shadow |
| 2026-12-17 01:31:06 | test | F-CRASH | B1.2-bottom crash_tail_model-H2: batch B1 (crash model, pric | ran | 1.102 | 606 | 15a6fc7d764a590e |  |
| 2026-12-17 01:31:06 | test | F-CRASH | B1.2-bottom crash_tail_model-H2: batch B1 (crash model, pric | failed | 1.102 | 606 | 15a6fc7d764a590e | rule not met; label descriptive-shadow |
| 2026-12-17 01:31:06 | test | F-CRASH | B1.2-top crash_tail_model-H2: batch B1 (crash model, price/v | ran | 1.132 | 606 | b70a5085a013ab95 |  |
| 2026-12-17 01:31:06 | test | F-CRASH | B1.2-top crash_tail_model-H2: batch B1 (crash model, price/v | failed | 1.132 | 606 | b70a5085a013ab95 | rule not met; label descriptive-shadow |
| 2026-12-17 01:31:06 | test | F-CRASH | B1.3 crash_tail_model-H8: batch B1 (crash model, price/vol a | ran |  | 1524 | cb70bb7b6825d998 |  |
| 2026-12-17 01:31:06 | test | F-CRASH | B1.3 crash_tail_model-H8: batch B1 (crash model, price/vol a | failed |  | 1524 | cb70bb7b6825d998 | rule not met; label descriptive-shadow |
| 2026-12-17 01:31:06 | test | F-CRASH | B1.4-drop3sd-E7 crash_tail_model-H5: batch B1 (crash model,  | ran | 0.925 | 11152 | 08fa7292fd737c38 |  |
| 2026-12-17 01:31:06 | test | F-CRASH | B1.4-drop3sd-E7 crash_tail_model-H5: batch B1 (crash model,  | failed | 0.925 | 11152 | 08fa7292fd737c38 | CI contains 1; rule not met; label descriptive-shadow |
| 2026-12-17 01:31:06 | test | F-CRASH | B1.4-drop3sd-E30 crash_tail_model-H5: batch B1 (crash model, | ran | 0.400 | 11129 | 9ece1491886d4916 |  |
| 2026-12-17 01:31:06 | test | F-CRASH | B1.4-drop3sd-E30 crash_tail_model-H5: batch B1 (crash model, | failed | 0.400 | 11129 | 9ece1491886d4916 | CI contains 1; rule not met; label powered |
| 2026-12-17 01:31:06 | test | F-CRASH | B1.4-oiflush-E7 crash_tail_model-H5: batch B1 (crash model,  | ran | 0.011 | 469 | 4b528caabd42b9f9 |  |
| 2026-12-17 01:31:06 | test | F-CRASH | B1.4-oiflush-E7 crash_tail_model-H5: batch B1 (crash model,  | failed | 0.011 | 469 | 4b528caabd42b9f9 | CI contains 1; rule not met; label descriptive-shadow |
| 2026-12-17 01:31:06 | test | F-CRASH | B1.4-oiflush-E30 crash_tail_model-H5: batch B1 (crash model, | ran | -3.971 | 469 | d83c16e1ac2ea4ae |  |
| 2026-12-17 01:31:06 | test | F-CRASH | B1.4-oiflush-E30 crash_tail_model-H5: batch B1 (crash model, | failed | -3.971 | 469 | d83c16e1ac2ea4ae | CI below 1; rule met; label descriptive-shadow |
| 2026-12-17 01:58:49 | variant | F-CRASH | B1.1-F3F4 crash_tail_model-H1: batch B1 (crash model, price/ | registered |  |  | 7cc58c8e6d108618 | fix round 1 (verifier, D-B1-16): rerun with split_assets_b1, the corrected copy of lib.split_assets, which split TRXUSDT at 2024-12-03 without a gap (ns step on a ms index); every arm of B1.1 and B1.4 rerun and counted (2.14); B1.2, B1.3 carried |
| 2026-12-17 01:58:49 | variant | F-CRASH | B1.1-F4b crash_tail_model-H1: batch B1 (crash model, price/v | registered |  |  | 11e22997960c1b2d | fix round 1 (verifier, D-B1-16): rerun with split_assets_b1, the corrected copy of lib.split_assets, which split TRXUSDT at 2024-12-03 without a gap (ns step on a ms index); every arm of B1.1 and B1.4 rerun and counted (2.14); B1.2, B1.3 carried |
| 2026-12-17 01:58:49 | variant | F-CRASH | B1.4-drop3sd-E7 crash_tail_model-H5: batch B1 (crash model,  | registered |  |  | 9abc6c71a0e2cb4a | fix round 1 (verifier, D-B1-16): rerun with split_assets_b1, the corrected copy of lib.split_assets, which split TRXUSDT at 2024-12-03 without a gap (ns step on a ms index); every arm of B1.1 and B1.4 rerun and counted (2.14); B1.2, B1.3 carried |
| 2026-12-17 01:58:49 | variant | F-CRASH | B1.4-drop3sd-E30 crash_tail_model-H5: batch B1 (crash model, | registered |  |  | 5bb9444be0442787 | fix round 1 (verifier, D-B1-16): rerun with split_assets_b1, the corrected copy of lib.split_assets, which split TRXUSDT at 2024-12-03 without a gap (ns step on a ms index); every arm of B1.1 and B1.4 rerun and counted (2.14); B1.2, B1.3 carried |
| 2026-12-17 01:58:49 | variant | F-CRASH | B1.4-oiflush-E7 crash_tail_model-H5: batch B1 (crash model,  | registered |  |  | 27b44deab59bef3c | fix round 1 (verifier, D-B1-16): rerun with split_assets_b1, the corrected copy of lib.split_assets, which split TRXUSDT at 2024-12-03 without a gap (ns step on a ms index); every arm of B1.1 and B1.4 rerun and counted (2.14); B1.2, B1.3 carried |
| 2026-12-17 01:58:49 | variant | F-CRASH | B1.4-oiflush-E30 crash_tail_model-H5: batch B1 (crash model, | registered |  |  | f52a5de405a885b4 | fix round 1 (verifier, D-B1-16): rerun with split_assets_b1, the corrected copy of lib.split_assets, which split TRXUSDT at 2024-12-03 without a gap (ns step on a ms index); every arm of B1.1 and B1.4 rerun and counted (2.14); B1.2, B1.3 carried |
| 2026-12-17 01:59:25 | vault_open | vault_2025 | vault opened: research_V0.11 B1 fix round 1 | ran |  |  | vault_open|resea |  |
| 2026-12-17 01:59:25 | variant | F-CRASH | B1.1-F3F4 crash_tail_model-H1: batch B1 (crash model, price/ | ran | -1.343 | 1923 | 7cc58c8e6d108618 |  |
| 2026-12-17 01:59:25 | variant | F-CRASH | B1.1-F3F4 crash_tail_model-H1: batch B1 (crash model, price/ | failed | -1.343 | 1923 | 7cc58c8e6d108618 | rule not met; label descriptive-shadow (fix round 1 rerun) |
| 2026-12-17 01:59:25 | test | F-CRASH | B1.1-F3F4 crash_tail_model-H1: batch B1 (crash model, price/ | archived |  |  | 0e9c592f9256523d | superseded by the counted fix-round-1 rerun (D-B1-16) under key 7cc58c8e6d108618 |
| 2026-12-17 01:59:25 | variant | F-CRASH | B1.1-F4b crash_tail_model-H1: batch B1 (crash model, price/v | ran | -3.956 | 1923 | 11e22997960c1b2d |  |
| 2026-12-17 01:59:25 | variant | F-CRASH | B1.1-F4b crash_tail_model-H1: batch B1 (crash model, price/v | failed | -3.956 | 1923 | 11e22997960c1b2d | rule not met; label descriptive-shadow (fix round 1 rerun) |
| 2026-12-17 01:59:25 | test | F-CRASH | B1.1-F4b crash_tail_model-H1: batch B1 (crash model, price/v | archived |  |  | 3efca2f803d1da2f | superseded by the counted fix-round-1 rerun (D-B1-16) under key 11e22997960c1b2d |
| 2026-12-17 01:59:25 | variant | F-CRASH | B1.4-drop3sd-E7 crash_tail_model-H5: batch B1 (crash model,  | ran | 0.894 | 11235 | 9abc6c71a0e2cb4a |  |
| 2026-12-17 01:59:25 | variant | F-CRASH | B1.4-drop3sd-E7 crash_tail_model-H5: batch B1 (crash model,  | failed | 0.894 | 11235 | 9abc6c71a0e2cb4a | CI contains 1; rule not met; label descriptive-shadow (fix round 1 rerun) |
| 2026-12-17 01:59:25 | test | F-CRASH | B1.4-drop3sd-E7 crash_tail_model-H5: batch B1 (crash model,  | archived |  |  | 08fa7292fd737c38 | superseded by the counted fix-round-1 rerun (D-B1-16) under key 9abc6c71a0e2cb4a |
| 2026-12-17 01:59:25 | variant | F-CRASH | B1.4-drop3sd-E30 crash_tail_model-H5: batch B1 (crash model, | ran | 0.392 | 11189 | 5bb9444be0442787 |  |
| 2026-12-17 01:59:25 | variant | F-CRASH | B1.4-drop3sd-E30 crash_tail_model-H5: batch B1 (crash model, | failed | 0.392 | 11189 | 5bb9444be0442787 | CI contains 1; rule not met; label powered (fix round 1 rerun) |
| 2026-12-17 01:59:25 | test | F-CRASH | B1.4-drop3sd-E30 crash_tail_model-H5: batch B1 (crash model, | archived |  |  | 9ece1491886d4916 | superseded by the counted fix-round-1 rerun (D-B1-16) under key 5bb9444be0442787 |
| 2026-12-17 01:59:25 | variant | F-CRASH | B1.4-oiflush-E7 crash_tail_model-H5: batch B1 (crash model,  | ran | 0.011 | 469 | 27b44deab59bef3c |  |
| 2026-12-17 01:59:25 | variant | F-CRASH | B1.4-oiflush-E7 crash_tail_model-H5: batch B1 (crash model,  | failed | 0.011 | 469 | 27b44deab59bef3c | CI contains 1; rule not met; label descriptive-shadow (fix round 1 rerun) |
| 2026-12-17 01:59:25 | test | F-CRASH | B1.4-oiflush-E7 crash_tail_model-H5: batch B1 (crash model,  | archived |  |  | 4b528caabd42b9f9 | superseded by the counted fix-round-1 rerun (D-B1-16) under key 27b44deab59bef3c |
| 2026-12-17 01:59:25 | variant | F-CRASH | B1.4-oiflush-E30 crash_tail_model-H5: batch B1 (crash model, | ran | -3.971 | 469 | f52a5de405a885b4 |  |
| 2026-12-17 01:59:25 | variant | F-CRASH | B1.4-oiflush-E30 crash_tail_model-H5: batch B1 (crash model, | failed | -3.971 | 469 | f52a5de405a885b4 | CI below 1; rule met; label descriptive-shadow (fix round 1 rerun) |
| 2026-12-17 01:59:25 | test | F-CRASH | B1.4-oiflush-E30 crash_tail_model-H5: batch B1 (crash model, | archived |  |  | d83c16e1ac2ea4ae | superseded by the counted fix-round-1 rerun (D-B1-16) under key f52a5de405a885b4 |

## Files

- out/B1/B1.json (every number of this file; keys, code hashes, run log; since fix round 1 the fix-round numbers, with fix_round_1 holding the identity checks, the changes, the zero-OI count and the B1.3 tolerance recount), out/B1/RESULTS_B1.md, out/B1/run_log.txt
- out/B1/B1_registered_run.json (the registered run's B1.json, unchanged, kept for the comparison of fix round 1)
- out/B1/btc_dlogscore_series.csv (per-block BTC dLS of B1.1 and B1.2 by window, for B2's joint F-CRASH test; unchanged by fix round 1, asserted identical)
- out/B1/btc_layer0_flags.csv (BTC daily Layer 0 raw and recalibrated for E7, E30, M30, F7, F30; sigma-hats; flags F3, F4, F4b; DVOL VRP flags), for B2 and B3 (unchanged by fix round 1, asserted identical)
- code: research_V0.11/b1_crash.py (main = the registered run; fix1 = fix round 1; split_assets_b1 = the corrected split), research_V0.11/b1_report.py; out/trials.jsonl (B1 lines), out/downloads.jsonl (B1 downloads)

*Rendered 2026-12-17 02:03:24 UTC by b1_report.py.*
