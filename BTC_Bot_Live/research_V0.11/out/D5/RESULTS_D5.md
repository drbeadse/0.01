# RESULTS_D5: batch D5, forward-test machinery A (research_V0.11)

PREREG.md SHA-256 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab (unchanged; out/prereg.sha256). Fix round (verification round 2): every arm rerun after the joint-world bug fix F2 (D-D5-18), plus a post-hoc null-construction sensitivity (D-D5-20); the previous run is kept in out/D5/run2/. Run started 2026-12-16 20:18:38 (UTC on this machine). Code: b_D5.py, b_D5_report.py; lib.py, lib_stats.py, lib_engine.py of batch L (unchanged). 10,000 runs per world, 730 days per run, seeds SeedSequence([20261221, world, chunk]). No B batch has run; no outcome of any later batch is used. S3 is not read (worlds end 2025-12-08), so no vault_open trial.

## Verdict

| entry | decision rule met | consequence |
|---|---|---|
| D5.1 methodology-H1 (promotion test) | no | condition not met in every published-series world (table D5.1) |
| D5.2 methodology-H2 (+H16V, variance validity) | yes | iid variance is banned in research at once; banning it in the loop is an owner proposal (2.12) |
| D5.3 methodology-H3 (betting e-process) | yes | the betting e-process is the harm e-process of 2.10 |
| D5.4 methodology-H14V (fixed-b HAC) | no | the rule for keeping fixed-b is not met (table D5.4) |
| D5.5 methodology-H15V (boundaries) | no | no candidate is valid in every D5.5 world; 2.10 stays as written (LD-OBF) and the size distortion is reported; the t-based form (tLD) is used for the operating characteristics below |
| D5.6 methodology-H17V (mSPRT mixing scale) | no | r = 0.1 is kept (gain below 10% or validity not met) |

**Dependence on the null construction (fix round, F1; read with every verdict above).** The bootstrap worlds are the only decision worlds of D5.1, D5.2 and D5.4 and part of those of D5.3, D5.5 and D5.6. The verdicts above use the registered sign-preserving construction (D-D5-2), which was chosen after run 1's results had been read (D-D5-17) and is not the construction section 19 names. The same decision rules applied to the same bootstrap days under run 1's active-day shift (A) and under section 19's literal construction (C: dust-level days snapped to 0, constant demeaning, constant drift) give (section "Null-construction sensitivity"; post hoc, selects nothing):

| entry | run 1, active shift (A) | section 19 literal (C) | registered, sign-preserving (P) |
|---|---|---|---|
| D5.1 | not met | not met | not met |
| D5.2 | met | not met | met |
| D5.3 | not met (wr) | not met (wr) | met (bet) |
| D5.4 | not met | not met | not met |
| D5.5 | not met (tLD) | not met (tLD) | not met (tLD) |
| D5.6 | not met | not met | not met |

Entries whose verdict or choice differs across the three constructions: D5.2, D5.3. **D5.3's adoption of the betting e-process as the harm and kill e-process of 2.10 rests on the post-hoc sign-preserving construction** (run 1 selected wr, the literal construction selects wr); it is marked for owner or architect review before D5b runs and before any family's vault record is hashed (D5_choices.json, key review). Under A and C, wr is only 2.10's mechanical fallback: in the V7 world no harm e-process is valid under either (false kill within 730 days, bet / mSPRT / WR: A 0.271 / 0.289 / 0.242, C 0.422 / 0.474 / 0.470), because both constructions turn V7's zero and interest-only days into same-sign stretches in the harm direction (table S2: return harm bound 0.362 under A and 0.586 under C). So neither construction shows that WR is better than the betting e-process, only that the V7 null it builds is unusable for the harm side. **D5.2's ban of iid variance also rests on the construction**: it is met under P (iid variance fails only in V7: GST 0.077, mSPRT 0.148) and under A, but not under C, where in v7z and v7q every variance estimator, NW and weekly sums included, exceeds 5% in the GST and the mSPRT (table S3), because of the constant windows C creates. The ban only removes a tool from research, and its loop version is an owner proposal anyway (2.12), but it is under the same review. The other choices written for D5b (tLD boundaries, fixed-b variance, r = 0.1) are 2.10 as written; no D5 rule switches them under any of the three constructions.

Choices written for D5b and the vault specs (out/D5/D5_choices.json): boundary method **tLD**; harm e-process **bet**; variance: fixed-b HAC, Bartlett, b = 0.1 (2.8) -- D5.4 did not confirm it; see RESULTS_D5.md; iid variance banned in research: True; r* adopted: False.

**D5b** (post-B, per family) is not run by this batch: its inputs (the B batches' in-sample family effects) do not exist yet. It runs after the B batches that create shadow families and before any family's vault record is hashed, with the choices above (b_D5.d5b_plan is a stub that refuses to run).

## Inputs (published series, S1 + S2, 85 USD, cex0)

| pair (minus V7ns) | days | zero-day share | SD of x (raw / sign-preserving world) | block (PW, floor 10) | joint block (x, d) | SD of d (raw / sign-preserving world) | d active share | raw mean x (per day) |
|---|---|---|---|---|---|---|---|---|
| v7z | 4360 | 0.697 | 0.00940 / 0.00945 | 42.3 | 42.3 | 0.001882 / 0.000031 | 0.147 | -0.000162 |
| v7q | 4360 | 0.685 | 0.00717 / 0.00720 | 41.9 | 41.9 | 0.001540 / 0.000026 | 0.152 | -0.000126 |
| V7 | 4360 | 0.569 | 0.00633 / 0.00631 | 10.0 | 50.4 | 0.000299 / 0.000251 | 0.239 | 0.000121 |

A/A placebo (H16V): reconstructed V7ns (exposure x BTC return) correlates 0.9925 with the engine's V7ns; exposure changes on 0.535 of days; variance ratios of the placebo difference VR(7) 1.052, VR(28) 1.235 (= kappa), VR(91) 0.995 (200 placebo draws).
Top-decile RV threshold (sigma_RV5, 2014-01-01..2025-12-08): 0.06260; RV block 134.9. r* (Johari eq. 12 as read in the note, tau = 0.1/day, alpha 0.05): 0.1645 (M = 365), 0.1290 (M = 730).

Validation before the run: vectorized t vs lib.fixedb_t / lib_stats.lrv / lib.newey_west max abs diff 1.4e-14 (1 zero-variance windows skipped); daily NW variance vs lib 7.9e-15; mSPRT vs seqtest.judge max rel diff of e 0.0e+00, pass decisions agree: True; LD-OBF boundaries with known variance (200,000 paths): 26 looks overall 0.0490, power IR 1/2/3 0.389/0.863/0.993 (gsd.py: 0.390/0.865/0.994); 13 looks overall 0.0497, power 0.249/0.617/0.900 (gsd.py: 0.249/0.618/0.900); fixed-b b = 0.1 exact 95% quantile at n = 728: 1.840 (KV polynomial 1.866).

LD-OBF boundaries (alpha 0.05, 26 looks): z scale looks 1-3 9.925, 6.970, 5.652 ... last 3 1.931, 1.890, 1.853; t-based (fixed-b b = 0.1) looks 1-3 23.372, 13.474, 9.284 ... last 3 2.197, 2.145, 2.098; zCal constant 2.1522 (OBF shape c sqrt(26/k)).

## D5.5 methodology-H15V: boundaries with estimated variance (fixed-b statistic, alpha 0.05, 26 looks, no futility)

Null false pass (cumulative) at looks 1, 2, 3, within 365 days and overall; "band" = cumulative spending inside the simultaneous binomial band of alpha*(t) at every look (looks outside listed). Upper MC band of 5%: 0.0543. Decision worlds: iid, t3 and the three bootstraps.

| world | method | look 1 | look 2 | look 3 | within 365 | overall | overall with futility | 13-look design | band |
|---|---|---|---|---|---|---|---|---|---|
| iid | zLD | 0.0000 | 0.0000 | 0.0000 | 0.021 | 0.086 | 0.074 | 0.087 | outside at 4,5,6,7,8,9,10,11 |
| iid | tLD | 0.0000 | 0.0000 | 0.0000 | 0.008 | 0.052 | 0.044 | 0.056 | inside |
| iid | tLD56 | 0.0000 | 0.0000 | 0.0000 | 0.008 | 0.052 | 0.044 | 0.056 | inside |
| iid | zCal | 0.0000 | 0.0000 | 0.0000 | 0.011 | 0.051 | 0.044 | 0.053 | outside at 6,7,8,9,10,11,12,13 |
| iid | iid-zLD (reference) | 0.0000 | 0.0000 | 0.0000 | 0.007 | 0.046 | | | |
| iid | iid-tStud (reference) | 0.0000 | 0.0000 | 0.0000 | 0.007 | 0.046 | | | |
| iid | tLD, start 14 days before a grid date (sensitivity) | | | | 0.007 | 0.051 | | | |
| t3 | zLD | 0.0000 | 0.0000 | 0.0000 | 0.017 | 0.084 | 0.071 | 0.083 | outside at 4,5,6,7,8,9,10,11 |
| t3 | tLD | 0.0000 | 0.0000 | 0.0000 | 0.005 | 0.052 | 0.043 | 0.051 | inside |
| t3 | tLD56 | 0.0000 | 0.0000 | 0.0000 | 0.005 | 0.052 | 0.043 | 0.051 | inside |
| t3 | zCal | 0.0000 | 0.0000 | 0.0000 | 0.007 | 0.049 | 0.041 | 0.049 | outside at 10 |
| t3 | iid-zLD (reference) | 0.0000 | 0.0000 | 0.0000 | 0.006 | 0.049 | | | |
| t3 | iid-tStud (reference) | 0.0000 | 0.0000 | 0.0000 | 0.006 | 0.048 | | | |
| t3 | tLD, start 14 days before a grid date (sensitivity) | | | | 0.005 | 0.051 | | | |
| garch | zLD | 0.0000 | 0.0000 | 0.0000 | 0.019 | 0.086 | 0.074 | 0.085 | outside at 5,6,7,8,9,10,11,12 |
| garch | tLD | 0.0000 | 0.0000 | 0.0000 | 0.005 | 0.051 | 0.041 | 0.054 | inside |
| garch | tLD56 | 0.0000 | 0.0000 | 0.0000 | 0.005 | 0.051 | 0.041 | 0.054 | inside |
| garch | zCal | 0.0000 | 0.0000 | 0.0000 | 0.008 | 0.049 | 0.040 | 0.050 | outside at 12,13 |
| garch | iid-zLD (reference) | 0.0000 | 0.0000 | 0.0000 | 0.007 | 0.052 | | | |
| garch | iid-tStud (reference) | 0.0000 | 0.0000 | 0.0000 | 0.007 | 0.052 | | | |
| garch | tLD, start 14 days before a grid date (sensitivity) | | | | 0.005 | 0.051 | | | |
| ar02 | zLD | 0.0000 | 0.0000 | 0.0000 | 0.020 | 0.085 | 0.070 | 0.088 | outside at 5,6,7,8,9,10,11,12 |
| ar02 | tLD | 0.0000 | 0.0000 | 0.0000 | 0.007 | 0.051 | 0.041 | 0.056 | inside |
| ar02 | tLD56 | 0.0000 | 0.0000 | 0.0000 | 0.007 | 0.051 | 0.041 | 0.056 | inside |
| ar02 | zCal | 0.0000 | 0.0000 | 0.0000 | 0.009 | 0.050 | 0.041 | 0.055 | outside at 10,11,12,13,14,15,16,17 |
| ar02 | iid-zLD (reference) | 0.0000 | 0.0000 | 0.0000 | 0.021 | 0.102 | | | |
| ar02 | iid-tStud (reference) | 0.0000 | 0.0000 | 0.0000 | 0.019 | 0.100 | | | |
| ar02 | tLD, start 14 days before a grid date (sensitivity) | | | | 0.006 | 0.052 | | | |
| bs_v7z | zLD | 0.0000 | 0.0000 | 0.0000 | 0.000 | 0.019 | 0.016 | 0.012 | outside at 9,10,11,12,13,14,15,16 |
| bs_v7z | tLD | 0.0000 | 0.0000 | 0.0000 | 0.000 | 0.008 | 0.007 | 0.004 | outside at 9,10,11,12,13,14,15,16 |
| bs_v7z | tLD56 | 0.0000 | 0.0000 | 0.0000 | 0.000 | 0.008 | 0.007 | 0.004 | outside at 9,10,11,12,13,14,15,16 |
| bs_v7z | zCal | 0.0000 | 0.0000 | 0.0000 | 0.000 | 0.006 | 0.005 | 0.003 | outside at 9,10,11,12,13,14,15,16 |
| bs_v7z | iid-zLD (reference) | 0.0000 | 0.0000 | 0.0000 | 0.000 | 0.004 | | | |
| bs_v7z | iid-tStud (reference) | 0.0000 | 0.0000 | 0.0000 | 0.000 | 0.004 | | | |
| bs_v7z | tLD, start 14 days before a grid date (sensitivity) | | | | 0.000 | 0.007 | | | |
| bs_v7q | zLD | 0.0000 | 0.0000 | 0.0000 | 0.000 | 0.018 | 0.016 | 0.011 | outside at 9,10,11,12,13,14,15,16 |
| bs_v7q | tLD | 0.0000 | 0.0000 | 0.0000 | 0.000 | 0.005 | 0.005 | 0.003 | outside at 9,10,11,12,13,14,15,16 |
| bs_v7q | tLD56 | 0.0000 | 0.0000 | 0.0000 | 0.000 | 0.005 | 0.005 | 0.003 | outside at 9,10,11,12,13,14,15,16 |
| bs_v7q | zCal | 0.0000 | 0.0000 | 0.0000 | 0.000 | 0.004 | 0.004 | 0.002 | outside at 9,10,11,12,13,14,15,16 |
| bs_v7q | iid-zLD (reference) | 0.0000 | 0.0000 | 0.0000 | 0.000 | 0.004 | | | |
| bs_v7q | iid-tStud (reference) | 0.0000 | 0.0000 | 0.0000 | 0.000 | 0.004 | | | |
| bs_v7q | tLD, start 14 days before a grid date (sensitivity) | | | | 0.000 | 0.006 | | | |
| bs_V7 | zLD | 0.0059 | 0.0070 | 0.0075 | 0.011 | 0.070 | 0.063 | 0.066 | outside at 1,2,3,4,5,6,7,8 |
| bs_V7 | tLD | 0.0012 | 0.0013 | 0.0015 | 0.002 | 0.035 | 0.030 | 0.027 | outside at 1,2,3,4,5,6,7,8 |
| bs_V7 | tLD56 | 0.0000 | 0.0001 | 0.0003 | 0.001 | 0.034 | 0.029 | 0.024 | outside at 2,3,4,5,10,11,12,13 |
| bs_V7 | zCal | 0.0050 | 0.0059 | 0.0063 | 0.007 | 0.036 | 0.032 | 0.032 | outside at 1,2,3,4,5,6,7,8 |
| bs_V7 | iid-zLD (reference) | 0.0098 | 0.0206 | 0.0347 | 0.062 | 0.080 | | | |
| bs_V7 | iid-tStud (reference) | 0.0007 | 0.0049 | 0.0168 | 0.046 | 0.064 | | | |
| bs_V7 | tLD, start 14 days before a grid date (sensitivity) | | | | 0.002 | 0.034 | | | |

Valid in every D5.5 world (size and band): {'zLD': False, 'tLD': False, 'tLD56': False, 'zCal': False}; size only: {'zLD': False, 'tLD': True, 'tLD56': True, 'zCal': True}. **Selected: tLD** (no candidate is valid in every D5.5 world; 2.10 stays as written (LD-OBF) and the size distortion is reported; the t-based form (tLD) is used for the operating characteristics below).

## D5.1 methodology-H1: promotion test

GST = 2.10's test: fixed-b t (b = 0.1), LD-OBF boundaries (tLD), futility from look 13 (look 7 in the 13-look design). mSPRT = app/seqtest.py (plug-in variance, r = 0.1, min_n 28), daily. Size-adjusted mSPRT: its e threshold set so that its false pass equals the GST's in the same null world.

| world | GST-730 fp 365 / 730 | GST-365 fp | mSPRT e>=20 fp 365 / 730 | mSPRT e>=4.0 fp 365 | e>=5.0 fp 730 | GST iid-variance fp 730 | first 28 days all zero |
|---|---|---|---|---|---|---|---|
| iid | 0.008 / 0.044 | 0.049 | 0.006 / 0.010 | 0.052 | 0.051 | 0.039 | 0.000 |
| t3 | 0.005 / 0.043 | 0.045 | 0.004 / 0.008 | 0.042 | 0.045 | 0.040 | 0.000 |
| garch | 0.005 / 0.041 | 0.046 | 0.006 / 0.010 | 0.053 | 0.053 | 0.042 | 0.000 |
| ar02 | 0.007 / 0.041 | 0.050 | 0.025 / 0.037 | 0.121 | 0.127 | 0.080 | 0.000 |
| bs_v7z | 0.000 / 0.007 | 0.003 | 0.000 / 0.000 | 0.001 | 0.001 | 0.003 | 0.397 |
| bs_v7q | 0.000 / 0.005 | 0.003 | 0.000 / 0.000 | 0.001 | 0.001 | 0.004 | 0.381 |
| bs_V7 | 0.002 / 0.030 | 0.025 | 0.148 / 0.148 | 0.224 | 0.211 | 0.077 | 0.104 |

Power (probability of passing within the horizon) and median day of passing:

Column c: for the bootstrap worlds the drift is planted in proportion to each day's magnitude (D-D5-2), x (1 + c sign(x)) with c = mu / mean|x|: down-days shrink by the share c and up-days grow by it (an effect that scales with |x|, not a constant drift); "const" = the constant drift of section 19 (synthetic worlds).

| world | IR | c | GST-730 within 365 / 730 (median day) | GST-365 within 365 (median day) | mSPRT e>=20 365 / 730 (median) | e>=4.0 within 365 | e>=5.0 within 730 | size-adj. mSPRT 365 / 730 | GST - size-adj. 730 (2 SE) |
|---|---|---|---|---|---|---|---|---|---|
| iid | 1 | const | 0.056 / 0.313 (504.0) | 0.216 (280.0) | 0.048 / 0.118 (424.0) | 0.207 | 0.307 | 0.198 / 0.287 | +0.025 (0.008) |
| iid | 2 | const | 0.230 / 0.766 (448.0) | 0.533 (252.0) | 0.225 / 0.549 (417.0) | 0.526 | 0.773 | 0.513 / 0.756 | +0.010 (0.007) |
| iid | 3 | const | 0.555 / 0.969 (364.0) | 0.832 (224.0) | 0.565 / 0.927 (312.0) | 0.838 | 0.981 | 0.829 / 0.979 | -0.010 (0.003) |
| t3 | 1 | const | 0.056 / 0.339 (504.0) | 0.231 (280.0) | 0.047 / 0.128 (437.0) | 0.214 | 0.326 | 0.222 / 0.320 | +0.019 (0.008) |
| t3 | 2 | const | 0.266 / 0.789 (448.0) | 0.574 (252.0) | 0.255 / 0.596 (402.0) | 0.571 | 0.802 | 0.580 / 0.797 | -0.008 (0.007) |
| t3 | 3 | const | 0.606 / 0.974 (336.0) | 0.853 (224.0) | 0.630 / 0.941 (283.0) | 0.865 | 0.985 | 0.871 / 0.984 | -0.010 (0.003) |
| garch | 1 | const | 0.056 / 0.332 (504.0) | 0.236 (280.0) | 0.051 / 0.129 (427.5) | 0.221 | 0.319 | 0.201 / 0.280 | +0.053 (0.008) |
| garch | 2 | const | 0.260 / 0.786 (448.0) | 0.569 (252.0) | 0.252 / 0.571 (400.0) | 0.555 | 0.795 | 0.529 / 0.762 | +0.024 (0.007) |
| garch | 3 | const | 0.593 / 0.971 (336.0) | 0.849 (224.0) | 0.609 / 0.932 (292.0) | 0.859 | 0.982 | 0.843 / 0.977 | -0.006 (0.003) |
| ar02 | 1 | const | 0.041 / 0.240 (532.0) | 0.169 (280.0) | 0.107 / 0.207 (355.0) | 0.304 | 0.403 | 0.170 / 0.219 | +0.021 (0.007) |
| ar02 | 2 | const | 0.144 / 0.618 (476.0) | 0.409 (252.0) | 0.303 / 0.590 (359.0) | 0.573 | 0.781 | 0.411 / 0.604 | +0.014 (0.008) |
| ar02 | 3 | const | 0.365 / 0.900 (420.0) | 0.690 (252.0) | 0.590 / 0.906 (281.0) | 0.823 | 0.967 | 0.698 / 0.913 | -0.013 (0.005) |
| bs_v7z | 1 | 0.23 | 0.001 / 0.163 (644.0) | 0.058 (336.0) | 0.001 / 0.010 (570.0) | 0.036 | 0.088 | 0.061 / 0.178 | -0.015 (0.009) |
| bs_v7z | 2 | 0.46 | 0.003 / 0.473 (616.0) | 0.180 (336.0) | 0.034 / 0.238 (550.5) | 0.252 | 0.531 | 0.306 / 0.666 | -0.193 (0.011) |
| bs_v7z | 3 | 0.69 | 0.009 / 0.674 (588.0) | 0.313 (336.0) | 0.198 / 0.649 (464.0) | 0.547 | 0.876 | 0.614 / 0.934 | -0.259 (0.009) |
| bs_v7q | 1 | 0.23 | 0.001 / 0.172 (644.0) | 0.056 (336.0) | 0.001 / 0.012 (587.0) | 0.037 | 0.090 | 0.063 / 0.173 | -0.001 (0.009) |
| bs_v7q | 2 | 0.46 | 0.003 / 0.481 (616.0) | 0.192 (336.0) | 0.038 / 0.242 (542.0) | 0.246 | 0.537 | 0.302 / 0.667 | -0.187 (0.011) |
| bs_v7q | 3 | 0.69 | 0.010 / 0.679 (588.0) | 0.321 (336.0) | 0.198 / 0.659 (463.0) | 0.551 | 0.880 | 0.617 / 0.936 | -0.257 (0.009) |
| bs_V7 | 1 | 0.20 | 0.005 / 0.277 (616.0) | 0.132 (336.0) | 0.160 / 0.190 (59.0) | 0.301 | 0.363 | 0.027 / 0.033 | +0.245 (0.010) |
| bs_V7 | 2 | 0.39 | 0.022 / 0.675 (560.0) | 0.347 (308.0) | 0.232 / 0.506 (397.5) | 0.532 | 0.772 | 0.028 / 0.034 | +0.641 (0.010) |
| bs_V7 | 3 | 0.59 | 0.051 / 0.885 (532.0) | 0.550 (308.0) | 0.458 / 0.873 (353.0) | 0.789 | 0.970 | 0.031 / 0.061 | +0.824 (0.008) |

Decision worlds: {"bs_v7z": {"size": true, "power": false}, "bs_v7q": {"size": true, "power": false}, "bs_V7": {"size": true, "power": true}}. **Rule met: False.**

## D5.2 methodology-H2 (merged -H16V): variance validity (null false pass)

A/A kappa = 1.235. Fixed tests: normal critical value for iid, NW lag 10 and A/A; Student t for weekly sums; KV for fixed-b. GST: LD-OBF z boundaries for iid, NW and A/A, Student-mapped for weekly sums and iid_tStud, tLD for fixed-b; with futility. mSPRT: daily (weekly sums read weekly), r = 0.1.

| world | variance | fixed 365 | fixed 730 | GST within 365 | GST within 730 | mSPRT e>=20, 730 | mSPRT e>=4.0, 365 | mSPRT e>=5.0, 730 |
|---|---|---|---|---|---|---|---|---|
| iid | iid | 0.053 | 0.045 | 0.007 | 0.039 | 0.010 | 0.052 | 0.051 |
| iid | iid_tStud | - | - | 0.007 | 0.038 | - | - | - |
| iid | nw10 | 0.059 | 0.049 | 0.011 | 0.047 | 0.029 | 0.105 | 0.099 |
| iid | weekly | 0.052 | 0.045 | 0.006 | 0.040 | 0.001 | 0.008 | 0.011 |
| iid | aa | 0.037 | 0.031 | 0.003 | 0.025 | 0.004 | 0.026 | 0.025 |
| iid | fbB1 | 0.051 | 0.044 | 0.008 | 0.044 | - | - | - |
| t3 | iid | 0.050 | 0.048 | 0.006 | 0.040 | 0.008 | 0.042 | 0.045 |
| t3 | iid_tStud | - | - | 0.006 | 0.040 | - | - | - |
| t3 | nw10 | 0.054 | 0.050 | 0.009 | 0.047 | 0.024 | 0.090 | 0.086 |
| t3 | weekly | 0.049 | 0.048 | 0.005 | 0.041 | 0.001 | 0.007 | 0.012 |
| t3 | aa | 0.032 | 0.034 | 0.002 | 0.025 | 0.002 | 0.023 | 0.022 |
| t3 | fbB1 | 0.048 | 0.044 | 0.005 | 0.043 | - | - | - |
| garch | iid | 0.050 | 0.052 | 0.007 | 0.042 | 0.010 | 0.053 | 0.053 |
| garch | iid_tStud | - | - | 0.007 | 0.041 | - | - | - |
| garch | nw10 | 0.056 | 0.054 | 0.010 | 0.047 | 0.027 | 0.103 | 0.095 |
| garch | weekly | 0.051 | 0.052 | 0.006 | 0.042 | 0.001 | 0.007 | 0.011 |
| garch | aa | 0.034 | 0.035 | 0.003 | 0.026 | 0.004 | 0.028 | 0.028 |
| garch | fbB1 | 0.049 | 0.047 | 0.005 | 0.041 | - | - | - |
| ar02 | iid | 0.089 | 0.085 | 0.021 | 0.080 | 0.037 | 0.121 | 0.127 |
| ar02 | iid_tStud | - | - | 0.019 | 0.079 | - | - | - |
| ar02 | nw10 | 0.058 | 0.054 | 0.012 | 0.050 | 0.032 | 0.112 | 0.106 |
| ar02 | weekly | 0.054 | 0.051 | 0.007 | 0.044 | 0.003 | 0.009 | 0.014 |
| ar02 | aa | 0.068 | 0.064 | 0.011 | 0.055 | 0.019 | 0.078 | 0.080 |
| ar02 | fbB1 | 0.048 | 0.044 | 0.007 | 0.041 | - | - | - |
| bs_v7z | iid | 0.008 | 0.008 | 0.000 | 0.003 | 0.000 | 0.001 | 0.001 |
| bs_v7z | iid_tStud | - | - | 0.000 | 0.003 | - | - | - |
| bs_v7z | nw10 | 0.019 | 0.026 | 0.000 | 0.013 | 0.000 | 0.001 | 0.003 |
| bs_v7z | weekly | 0.024 | 0.026 | 0.000 | 0.015 | 0.000 | 0.000 | 0.000 |
| bs_v7z | aa | 0.002 | 0.004 | 0.000 | 0.001 | 0.000 | 0.000 | 0.000 |
| bs_v7z | fbB1 | 0.007 | 0.013 | 0.000 | 0.007 | - | - | - |
| bs_v7q | iid | 0.008 | 0.009 | 0.000 | 0.004 | 0.000 | 0.001 | 0.001 |
| bs_v7q | iid_tStud | - | - | 0.000 | 0.004 | - | - | - |
| bs_v7q | nw10 | 0.020 | 0.024 | 0.000 | 0.011 | 0.000 | 0.001 | 0.002 |
| bs_v7q | weekly | 0.022 | 0.025 | 0.000 | 0.013 | 0.000 | 0.000 | 0.001 |
| bs_v7q | aa | 0.003 | 0.004 | 0.000 | 0.001 | 0.000 | 0.000 | 0.000 |
| bs_v7q | fbB1 | 0.006 | 0.012 | 0.000 | 0.005 | - | - | - |
| bs_V7 | iid | 0.025 | 0.027 | 0.062 | 0.077 | 0.148 | 0.224 | 0.211 |
| bs_V7 | iid_tStud | - | - | 0.046 | 0.062 | - | - | - |
| bs_V7 | nw10 | 0.035 | 0.044 | 0.011 | 0.039 | 0.027 | 0.088 | 0.077 |
| bs_V7 | weekly | 0.033 | 0.040 | 0.002 | 0.026 | 0.006 | 0.016 | 0.013 |
| bs_V7 | aa | 0.013 | 0.016 | 0.050 | 0.057 | 0.125 | 0.198 | 0.185 |
| bs_V7 | fbB1 | 0.028 | 0.046 | 0.002 | 0.030 | - | - | - |

Per test type (decision worlds = the three bootstraps): {"fix365": {"iid_bad_in": [], "nw10_ok_all": true, "weekly_ok_all": true, "triggers": false}, "fix730": {"iid_bad_in": [], "nw10_ok_all": true, "weekly_ok_all": true, "triggers": false}, "gst365": {"iid_bad_in": ["bs_V7"], "nw10_ok_all": true, "weekly_ok_all": true, "triggers": true}, "gst730": {"iid_bad_in": ["bs_V7"], "nw10_ok_all": true, "weekly_ok_all": true, "triggers": true}, "ms20_365": {"iid_bad_in": ["bs_V7"], "nw10_ok_all": true, "weekly_ok_all": true, "triggers": true}, "ms20_730": {"iid_bad_in": ["bs_V7"], "nw10_ok_all": true, "weekly_ok_all": true, "triggers": true}, "mscal_365": {"iid_bad_in": ["bs_V7"], "nw10_ok_all": false, "weekly_ok_all": true, "triggers": true}, "mscal_730": {"iid_bad_in": ["bs_V7"], "nw10_ok_all": false, "weekly_ok_all": true, "triggers": true}}. **Rule met: True.**

## D5.3 methodology-H3: e-processes for harm and kill (harm direction, kill at e >= 20 from day 28)

bet = betting e-process (B_t = 6 x running SD of the past, burn-in 10 days); betor = the C4 version with the known SD (synthetic worlds only); hm = the shipped mSPRT mirrored (plug-in, r = 0.1); wr = Wang-Ramdas scale-invariant t e-process (c = 100). Kill within 365 / 730 days; median day censored at 731.

| world | level | bet | betor | mSPRT (hm) | WR |
|---|---|---|---|---|---|
| iid | null | 0.006 / 0.014 (med 731) | 0.006 / 0.014 (med 731) | 0.005 / 0.009 (med 731) | 0.005 / 0.008 (med 731) |
| iid | IR -1 | 0.055 / 0.169 (med 731) | 0.056 / 0.172 (med 731) | 0.046 / 0.123 (med 731) | 0.043 / 0.119 (med 731) |
| iid | IR -2 | 0.253 / 0.630 (med 582) | 0.256 / 0.638 (med 575) | 0.225 / 0.548 (med 672) | 0.216 / 0.541 (med 680) |
| iid | IR -3 | 0.597 / 0.952 (med 323) | 0.615 / 0.955 (med 315) | 0.576 / 0.932 (med 327) | 0.565 / 0.931 (med 332) |
| t3 | null | 0.007 / 0.013 (med 731) | 0.004 / 0.012 (med 731) | 0.004 / 0.008 (med 731) | 0.004 / 0.007 (med 731) |
| t3 | IR -1 | 0.066 / 0.198 (med 731) | 0.049 / 0.192 (med 731) | 0.050 / 0.134 (med 731) | 0.046 / 0.129 (med 731) |
| t3 | IR -2 | 0.294 / 0.687 (med 523) | 0.273 / 0.692 (med 527) | 0.265 / 0.596 (med 606) | 0.254 / 0.590 (med 613) |
| t3 | IR -3 | 0.661 / 0.968 (med 294) | 0.660 / 0.973 (med 302) | 0.638 / 0.939 (med 290) | 0.625 / 0.938 (med 299) |
| garch | null | 0.006 / 0.013 (med 731) | 0.004 / 0.012 (med 731) | 0.004 / 0.008 (med 731) | 0.004 / 0.007 (med 731) |
| garch | IR -1 | 0.058 / 0.172 (med 731) | 0.049 / 0.165 (med 731) | 0.046 / 0.124 (med 731) | 0.043 / 0.120 (med 731) |
| garch | IR -2 | 0.269 / 0.644 (med 559) | 0.257 / 0.646 (med 565) | 0.244 / 0.569 (med 641) | 0.234 / 0.564 (med 649) |
| garch | IR -3 | 0.622 / 0.950 (med 311) | 0.616 / 0.950 (med 315) | 0.597 / 0.929 (med 313) | 0.585 / 0.926 (med 320) |
| ar02 | null | 0.024 / 0.052 (med 731) | 0.024 / 0.050 (med 731) | 0.028 / 0.043 (med 731) | 0.024 / 0.040 (med 731) |
| ar02 | IR -1 | 0.116 / 0.255 (med 731) | 0.109 / 0.255 (med 731) | 0.110 / 0.210 (med 731) | 0.103 / 0.203 (med 731) |
| ar02 | IR -2 | 0.322 / 0.654 (med 524) | 0.317 / 0.656 (med 528) | 0.307 / 0.594 (med 590) | 0.296 / 0.589 (med 600) |
| ar02 | IR -3 | 0.623 / 0.932 (med 305) | 0.624 / 0.934 (med 303) | 0.608 / 0.908 (med 300) | 0.595 / 0.905 (med 309) |
| bs_v7z | null | 0.005 / 0.009 (med 731) |  | 0.000 / 0.001 (med 731) | 0.000 / 0.001 (med 731) |
| bs_v7z | IR -1 | 0.018 / 0.091 (med 731) |  | 0.003 / 0.025 (med 731) | 0.002 / 0.023 (med 731) |
| bs_v7z | IR -2 | 0.133 / 0.537 (med 692) |  | 0.066 / 0.422 (med 731) | 0.062 / 0.416 (med 731) |
| bs_v7z | IR -3 | 0.387 / 0.886 (med 425) |  | 0.344 / 0.860 (med 448) | 0.332 / 0.858 (med 454) |
| bs_v7z | -1 pt/yr | 0.005 / 0.010 (med 731) |  | 0.000 / 0.001 (med 731) | 0.000 / 0.001 (med 731) |
| bs_v7z | -5 pt/yr | 0.006 / 0.015 (med 731) |  | 0.000 / 0.002 (med 731) | 0.000 / 0.002 (med 731) |
| bs_v7z | -20 pt/yr | 0.021 / 0.121 (med 731) |  | 0.003 / 0.036 (med 731) | 0.003 / 0.034 (med 731) |
| bs_v7q | null | 0.004 / 0.007 (med 731) |  | 0.000 / 0.001 (med 731) | 0.000 / 0.001 (med 731) |
| bs_v7q | IR -1 | 0.015 / 0.085 (med 731) |  | 0.002 / 0.021 (med 731) | 0.001 / 0.019 (med 731) |
| bs_v7q | IR -2 | 0.128 / 0.543 (med 689) |  | 0.062 / 0.419 (med 731) | 0.057 / 0.412 (med 731) |
| bs_v7q | IR -3 | 0.389 / 0.889 (med 420) |  | 0.348 / 0.866 (med 446) | 0.338 / 0.863 (med 451) |
| bs_v7q | -1 pt/yr | 0.004 / 0.009 (med 731) |  | 0.000 / 0.001 (med 731) | 0.000 / 0.001 (med 731) |
| bs_v7q | -5 pt/yr | 0.006 / 0.017 (med 731) |  | 0.001 / 0.002 (med 731) | 0.000 / 0.002 (med 731) |
| bs_v7q | -20 pt/yr | 0.044 / 0.260 (med 731) |  | 0.009 / 0.123 (med 731) | 0.007 / 0.118 (med 731) |
| bs_V7 | null | 0.003 / 0.007 (med 731) |  | 0.001 / 0.002 (med 731) | 0.001 / 0.002 (med 731) |
| bs_V7 | IR -1 | 0.017 / 0.067 (med 731) |  | 0.007 / 0.033 (med 731) | 0.006 / 0.032 (med 731) |
| bs_V7 | IR -2 | 0.093 / 0.439 (med 731) |  | 0.054 / 0.331 (med 731) | 0.051 / 0.326 (med 731) |
| bs_V7 | IR -3 | 0.327 / 0.866 (med 450) |  | 0.266 / 0.817 (med 492) | 0.254 / 0.812 (med 498) |
| bs_V7 | -1 pt/yr | 0.004 / 0.008 (med 731) |  | 0.001 / 0.003 (med 731) | 0.001 / 0.003 (med 731) |
| bs_V7 | -5 pt/yr | 0.006 / 0.017 (med 731) |  | 0.002 / 0.007 (med 731) | 0.001 / 0.007 (med 731) |
| bs_V7 | -20 pt/yr | 0.050 / 0.260 (med 731) |  | 0.027 / 0.171 (med 731) | 0.026 / 0.167 (med 731) |

Decision worlds ('garch', 'bs_v7z', 'bs_v7q', 'bs_V7'): betting valid True, at least as fast True; Wang-Ramdas valid True. **Harm e-process of 2.10: bet.**

## D5.4 methodology-H14V: fixed-b HAC

Fixed-horizon one-sided 95% critical values: Bartlett b 0.1 1.866, b 0.2 2.092 (KV polynomial, as lib); QS b 0.1 1.934, b 0.2 2.316 (simulated limit, n = 1,000); NW lag 10 1.645; weekly sums Student t. GST: LD-OBF boundaries mapped to each statistic.

| world | statistic | fixed 365: fp / IR1 / IR2 | fixed 730: fp / IR1 / IR2 | GST fp 365 / 730 | GST power 730 IR1 / IR2 |
|---|---|---|---|---|---|
| iid | fbB1 | 0.051 / 0.235 / 0.594 | 0.044 / 0.378 / 0.849 | 0.008 / 0.044 | 0.313 / 0.766 |
| iid | fbB2 | 0.051 / 0.227 / 0.566 | 0.046 / 0.354 / 0.817 | 0.008 / 0.045 | 0.293 / 0.728 |
| iid | fbQ1 | 0.053 / 0.237 / 0.585 | 0.048 / 0.374 / 0.839 | 0.008 / 0.045 | 0.294 / 0.737 |
| iid | fbQ2 | 0.055 / 0.216 / 0.531 | 0.049 / 0.332 / 0.778 | 0.009 / 0.042 | 0.246 / 0.651 |
| iid | nw10 | 0.059 / 0.273 / 0.643 | 0.049 / 0.415 / 0.880 | 0.011 / 0.047 | 0.347 / 0.803 |
| iid | weekly | 0.052 / 0.255 / 0.622 | 0.045 / 0.404 / 0.875 | 0.006 / 0.040 | 0.326 / 0.791 |
| t3 | fbB1 | 0.048 / 0.256 / 0.623 | 0.044 / 0.395 / 0.862 | 0.005 / 0.043 | 0.339 / 0.789 |
| t3 | fbB2 | 0.046 / 0.242 / 0.592 | 0.044 / 0.373 / 0.835 | 0.005 / 0.041 | 0.313 / 0.751 |
| t3 | fbQ1 | 0.049 / 0.256 / 0.615 | 0.047 / 0.390 / 0.850 | 0.005 / 0.041 | 0.318 / 0.763 |
| t3 | fbQ2 | 0.047 / 0.233 / 0.559 | 0.047 / 0.351 / 0.795 | 0.006 / 0.036 | 0.266 / 0.677 |
| t3 | nw10 | 0.054 / 0.293 / 0.673 | 0.050 / 0.438 / 0.892 | 0.009 / 0.047 | 0.376 / 0.828 |
| t3 | weekly | 0.049 / 0.271 / 0.652 | 0.048 / 0.430 / 0.886 | 0.005 / 0.041 | 0.356 / 0.814 |
| garch | fbB1 | 0.049 / 0.252 / 0.623 | 0.047 / 0.389 / 0.853 | 0.005 / 0.041 | 0.332 / 0.786 |
| garch | fbB2 | 0.046 / 0.241 / 0.586 | 0.047 / 0.366 / 0.825 | 0.006 / 0.041 | 0.308 / 0.751 |
| garch | fbQ1 | 0.051 / 0.254 / 0.610 | 0.050 / 0.385 / 0.841 | 0.006 / 0.041 | 0.314 / 0.763 |
| garch | fbQ2 | 0.050 / 0.230 / 0.555 | 0.050 / 0.345 / 0.790 | 0.007 / 0.038 | 0.259 / 0.672 |
| garch | nw10 | 0.056 / 0.288 / 0.665 | 0.054 / 0.423 / 0.885 | 0.010 / 0.047 | 0.360 / 0.822 |
| garch | weekly | 0.051 / 0.267 / 0.643 | 0.052 / 0.407 / 0.880 | 0.006 / 0.042 | 0.338 / 0.810 |
| ar02 | fbB1 | 0.048 / 0.184 / 0.452 | 0.044 / 0.281 / 0.709 | 0.007 / 0.041 | 0.240 / 0.618 |
| ar02 | fbB2 | 0.046 / 0.175 / 0.431 | 0.044 / 0.267 / 0.674 | 0.006 / 0.039 | 0.220 / 0.575 |
| ar02 | fbQ1 | 0.048 / 0.182 / 0.445 | 0.046 / 0.280 / 0.695 | 0.008 / 0.039 | 0.223 / 0.583 |
| ar02 | fbQ2 | 0.047 / 0.170 / 0.401 | 0.046 / 0.256 / 0.635 | 0.007 / 0.035 | 0.185 / 0.491 |
| ar02 | nw10 | 0.058 / 0.223 / 0.514 | 0.054 / 0.325 / 0.762 | 0.012 / 0.050 | 0.272 / 0.669 |
| ar02 | weekly | 0.054 / 0.211 / 0.499 | 0.051 / 0.321 / 0.755 | 0.007 / 0.044 | 0.261 / 0.658 |
| bs_v7z | fbB1 | 0.007 / 0.101 / 0.281 | 0.013 / 0.269 / 0.640 | 0.000 / 0.007 | 0.163 / 0.473 |
| bs_v7z | fbB2 | 0.008 / 0.090 / 0.215 | 0.013 / 0.252 / 0.564 | 0.000 / 0.007 | 0.143 / 0.392 |
| bs_v7z | fbQ1 | 0.012 / 0.102 / 0.238 | 0.016 / 0.265 / 0.587 | 0.000 / 0.007 | 0.142 / 0.387 |
| bs_v7z | fbQ2 | 0.014 / 0.088 / 0.172 | 0.018 / 0.233 / 0.482 | 0.000 / 0.007 | 0.107 / 0.266 |
| bs_v7z | nw10 | 0.019 / 0.199 / 0.508 | 0.026 / 0.407 / 0.853 | 0.000 / 0.013 | 0.270 / 0.727 |
| bs_v7z | weekly | 0.024 / 0.196 / 0.517 | 0.026 / 0.398 / 0.851 | 0.000 / 0.015 | 0.263 / 0.725 |
| bs_v7q | fbB1 | 0.006 / 0.103 / 0.297 | 0.012 / 0.282 / 0.657 | 0.000 / 0.005 | 0.172 / 0.481 |
| bs_v7q | fbB2 | 0.007 / 0.088 / 0.233 | 0.012 / 0.256 / 0.571 | 0.000 / 0.006 | 0.154 / 0.404 |
| bs_v7q | fbQ1 | 0.011 / 0.102 / 0.250 | 0.014 / 0.277 / 0.601 | 0.000 / 0.007 | 0.153 / 0.400 |
| bs_v7q | fbQ2 | 0.012 / 0.089 / 0.190 | 0.015 / 0.235 / 0.484 | 0.000 / 0.008 | 0.114 / 0.278 |
| bs_v7q | nw10 | 0.020 / 0.204 / 0.525 | 0.024 / 0.411 / 0.863 | 0.000 / 0.011 | 0.274 / 0.736 |
| bs_v7q | weekly | 0.022 / 0.202 / 0.525 | 0.025 / 0.403 / 0.863 | 0.000 / 0.013 | 0.267 / 0.733 |
| bs_V7 | fbB1 | 0.028 / 0.183 / 0.455 | 0.046 / 0.375 / 0.791 | 0.002 / 0.030 | 0.277 / 0.675 |
| bs_V7 | fbB2 | 0.028 / 0.160 / 0.379 | 0.043 / 0.340 / 0.719 | 0.002 / 0.029 | 0.241 / 0.585 |
| bs_V7 | fbQ1 | 0.036 / 0.183 / 0.414 | 0.050 / 0.364 / 0.759 | 0.001 / 0.030 | 0.248 / 0.601 |
| bs_V7 | fbQ2 | 0.035 / 0.148 / 0.316 | 0.043 / 0.307 / 0.634 | 0.001 / 0.026 | 0.182 / 0.441 |
| bs_V7 | nw10 | 0.035 / 0.256 / 0.621 | 0.044 / 0.445 / 0.888 | 0.011 / 0.039 | 0.349 / 0.803 |
| bs_V7 | weekly | 0.033 / 0.250 / 0.611 | 0.040 / 0.431 / 0.886 | 0.002 / 0.026 | 0.332 / 0.797 |

c = mu / mean|x| of the proportional plant in the bootstrap worlds (IR 1 / 2): bs_v7z 0.23 / 0.46; bs_v7q 0.23 / 0.46; bs_V7 0.20 / 0.39 (down-days shrink by c, up-days grow by c; synthetic worlds: constant drift).

Decision worlds: {"bs_v7z": {"size": true, "power": false}, "bs_v7q": {"size": true, "power": false}, "bs_V7": {"size": true, "power": false}}. **Rule met: False.**

## D5.6 methodology-H17V: mSPRT mixing scale

r* = 0.1645 (365 days), 0.1290 (730 days) vs r = 0.1. Anytime version e >= 20; calibrated version: threshold for 5% within the horizon on an independent iid-normal sample ({"0.1000|365": 3.894, "0.1000|730": 4.803, "0.1645|365": 5.463, "0.1645|730": 6.314, "0.1290|365": 4.732, "0.1290|730": 5.611}).

| world | horizon | direction | fp r=0.1 / r* (e>=20) | power IR 1/2/3 r=0.1 | power IR 1/2/3 r* | gain (anytime) | gain (calibrated) |
|---|---|---|---|---|---|---|---|
| iid | 365 | promo | 0.006 / 0.012 | 0.048/0.225/0.565 | 0.071/0.269/0.614 | +0.139 | -0.071 |
| iid | 365 | harm | 0.005 / 0.012 | 0.046/0.225/0.576 | 0.066/0.271/0.620 | +0.129 | -0.071 |
| iid | 730 | promo | 0.010 / 0.013 | 0.118/0.549/0.927 | 0.127/0.556/0.927 | +0.010 | -0.026 |
| iid | 730 | harm | 0.009 / 0.013 | 0.123/0.548/0.932 | 0.133/0.557/0.934 | +0.013 | -0.026 |
| t3 | 365 | promo | 0.004 / 0.009 | 0.047/0.255/0.630 | 0.070/0.304/0.676 | +0.126 | -0.056 |
| t3 | 365 | harm | 0.004 / 0.010 | 0.050/0.265/0.638 | 0.076/0.311/0.683 | +0.124 | -0.060 |
| t3 | 730 | promo | 0.008 / 0.011 | 0.128/0.596/0.941 | 0.138/0.602/0.942 | +0.010 | -0.023 |
| t3 | 730 | harm | 0.008 / 0.010 | 0.134/0.596/0.939 | 0.145/0.604/0.942 | +0.013 | -0.023 |
| garch | 365 | promo | 0.006 / 0.012 | 0.051/0.252/0.609 | 0.077/0.301/0.657 | +0.136 | -0.061 |
| garch | 365 | harm | 0.004 / 0.010 | 0.046/0.244/0.597 | 0.071/0.293/0.642 | +0.134 | -0.062 |
| garch | 730 | promo | 0.010 / 0.013 | 0.129/0.571/0.932 | 0.138/0.581/0.934 | +0.013 | -0.022 |
| garch | 730 | harm | 0.008 / 0.010 | 0.124/0.569/0.929 | 0.134/0.578/0.930 | +0.012 | -0.025 |
| bs_v7z | 365 | promo | 0.000 / 0.000 | 0.001/0.034/0.198 | 0.002/0.048/0.231 | +0.207 | -0.199 |
| bs_v7z | 365 | harm | 0.000 / 0.000 | 0.003/0.066/0.344 | 0.004/0.085/0.381 | +0.140 | -0.154 |
| bs_v7z | 730 | promo | 0.000 / 0.000 | 0.010/0.238/0.649 | 0.011/0.238/0.651 | +0.003 | -0.069 |
| bs_v7z | 730 | harm | 0.001 / 0.001 | 0.025/0.422/0.860 | 0.026/0.423/0.861 | +0.002 | -0.043 |
| bs_v7q | 365 | promo | 0.000 / 0.000 | 0.001/0.038/0.198 | 0.002/0.049/0.232 | +0.191 | -0.187 |
| bs_v7q | 365 | harm | 0.000 / 0.001 | 0.002/0.062/0.348 | 0.003/0.081/0.384 | +0.139 | -0.167 |
| bs_v7q | 730 | promo | 0.000 / 0.000 | 0.012/0.242/0.659 | 0.012/0.243/0.661 | +0.004 | -0.069 |
| bs_v7q | 730 | harm | 0.001 / 0.001 | 0.021/0.419/0.866 | 0.022/0.419/0.865 | -0.000 | -0.045 |
| bs_V7 | 365 | promo | 0.148 / 0.194 | 0.160/0.232/0.458 | 0.210/0.298/0.522 | +0.211 | -0.066 |
| bs_V7 | 365 | harm | 0.001 / 0.002 | 0.007/0.054/0.266 | 0.011/0.071/0.306 | +0.188 | -0.178 |
| bs_V7 | 730 | promo | 0.148 / 0.173 | 0.190/0.506/0.873 | 0.219/0.529/0.879 | +0.036 | -0.022 |
| bs_V7 | 730 | harm | 0.002 / 0.002 | 0.033/0.331/0.817 | 0.035/0.332/0.816 | +0.002 | -0.052 |

Mean gain over cells: anytime {"365": 0.1554, "730": 0.0098}, calibrated {"365": -0.1109, "730": -0.0371}; r* valid in every null cell: {365: False, 730: False}. **Rule met: False.**
Plausibility check of r* (the typeset equation could not be read, D-D5-6): with the daily effect drawn from the prior |N(0, 0.1^2)| on iid normal paths, the anytime mSPRT's power within M is highest at r = 0.2 (M = 365) and r = 0.15 (M = 730); E[min(T, M)] is smallest at r = 0.25 and 0.25 (grid 0.05-0.25; out/D5/D5.json).

## Operating characteristics of the 2.10 promotion rules (D5, outcome-free)

Boundary tLD, harm e-process bet, alpha 0.05 (one family). **Risk rule**: (i) GST on d_t crosses, (ii) 365 x mean return difference >= -1 point, calendar floor (look >= day 196 and a top-decile RV day by then), futility from look 13, return harm bound (UCB < -1 point at any look), e-process kill on the return difference. The return difference is planted at 0 or at -1 point a year.

| world | IR on d | return diff. | promoted within 365 / 730 | median day | harm-bound stop | futility stop | e-kill | (i) crossed at some look | (i) crossed, not promoted |
|---|---|---|---|---|---|---|---|---|---|
| J_v7z | 0 | 0 | 0.000 / 0.013 | 644.0 | 0.049 | 0.926 | 0.003 | 0.017 | 0.004 |
| J_v7z | 0 | -1 pt | 0.000 / 0.012 | 644.0 | 0.056 | 0.919 | 0.003 | 0.017 | 0.005 |
| J_v7z | 1 | 0 | 0.000 / 0.074 | 644.0 | 0.055 | 0.780 | 0.003 | 0.116 | 0.042 |
| J_v7z | 1 | -1 pt | 0.000 / 0.070 | 644.0 | 0.065 | 0.772 | 0.003 | 0.116 | 0.046 |
| J_v7z | 2 | 0 | 0.001 / 0.259 | 644.0 | 0.094 | 0.336 | 0.005 | 0.486 | 0.228 |
| J_v7z | 2 | -1 pt | 0.001 / 0.239 | 644.0 | 0.111 | 0.332 | 0.006 | 0.486 | 0.248 |
| J_v7z | 3 | 0 | 0.007 / 0.343 | 616.0 | 0.097 | 0.213 | 0.005 | 0.656 | 0.313 |
| J_v7z | 3 | -1 pt | 0.006 / 0.317 | 616.0 | 0.114 | 0.211 | 0.006 | 0.656 | 0.339 |
| J_v7q | 0 | 0 | 0.000 / 0.013 | 630.0 | 0.048 | 0.924 | 0.004 | 0.018 | 0.004 |
| J_v7q | 0 | -1 pt | 0.000 / 0.012 | 616.0 | 0.056 | 0.916 | 0.004 | 0.018 | 0.006 |
| J_v7q | 1 | 0 | 0.000 / 0.073 | 644.0 | 0.057 | 0.789 | 0.004 | 0.112 | 0.038 |
| J_v7q | 1 | -1 pt | 0.000 / 0.068 | 644.0 | 0.069 | 0.780 | 0.004 | 0.112 | 0.043 |
| J_v7q | 2 | 0 | 0.001 / 0.259 | 644.0 | 0.088 | 0.349 | 0.005 | 0.477 | 0.218 |
| J_v7q | 2 | -1 pt | 0.001 / 0.232 | 644.0 | 0.109 | 0.344 | 0.006 | 0.477 | 0.245 |
| J_v7q | 3 | 0 | 0.007 / 0.367 | 588.0 | 0.091 | 0.203 | 0.005 | 0.672 | 0.305 |
| J_v7q | 3 | -1 pt | 0.006 / 0.330 | 588.0 | 0.113 | 0.201 | 0.006 | 0.672 | 0.342 |
| J_V7 | 0 | 0 | 0.010 / 0.017 | 336.0 | 0.031 | 0.946 | 0.003 | 0.018 | 0.001 |
| J_V7 | 0 | -1 pt | 0.010 / 0.017 | 336.0 | 0.036 | 0.940 | 0.004 | 0.018 | 0.001 |
| J_V7 | 1 | 0 | 0.011 / 0.030 | 532.0 | 0.033 | 0.913 | 0.003 | 0.035 | 0.004 |
| J_V7 | 1 | -1 pt | 0.011 / 0.029 | 504.0 | 0.039 | 0.906 | 0.004 | 0.035 | 0.006 |
| J_V7 | 2 | 0 | 0.013 / 0.105 | 616.0 | 0.046 | 0.693 | 0.007 | 0.192 | 0.088 |
| J_V7 | 2 | -1 pt | 0.013 / 0.096 | 616.0 | 0.056 | 0.687 | 0.008 | 0.192 | 0.096 |
| J_V7 | 3 | 0 | 0.014 / 0.187 | 616.0 | 0.051 | 0.511 | 0.007 | 0.338 | 0.151 |
| J_V7 | 3 | -1 pt | 0.014 / 0.169 | 616.0 | 0.062 | 0.507 | 0.008 | 0.338 | 0.169 |
| J_syn_0.3 | 0 | 0 | 0.000 / 0.008 | 644.0 | 0.100 | 0.885 | 0.002 | 0.010 | 0.002 |
| J_syn_0.3 | 0 | -1 pt | 0.000 / 0.008 | 644.0 | 0.112 | 0.873 | 0.003 | 0.010 | 0.003 |
| J_syn_0.3 | 1 | 0 | 0.002 / 0.175 | 616.0 | 0.119 | 0.594 | 0.003 | 0.277 | 0.102 |
| J_syn_0.3 | 1 | -1 pt | 0.002 / 0.166 | 616.0 | 0.134 | 0.583 | 0.003 | 0.277 | 0.111 |
| J_syn_0.3 | 2 | 0 | 0.016 / 0.435 | 560.0 | 0.149 | 0.182 | 0.003 | 0.738 | 0.303 |
| J_syn_0.3 | 2 | -1 pt | 0.015 / 0.408 | 560.0 | 0.169 | 0.178 | 0.003 | 0.738 | 0.331 |
| J_syn_0.3 | 3 | 0 | 0.039 / 0.554 | 532.0 | 0.160 | 0.036 | 0.003 | 0.922 | 0.368 |
| J_syn_0.3 | 3 | -1 pt | 0.036 / 0.521 | 532.0 | 0.181 | 0.035 | 0.003 | 0.922 | 0.402 |
| J_syn_0.6 | 0 | 0 | 0.000 / 0.009 | 616.0 | 0.106 | 0.874 | 0.003 | 0.012 | 0.003 |
| J_syn_0.6 | 0 | -1 pt | 0.000 / 0.009 | 616.0 | 0.117 | 0.864 | 0.003 | 0.012 | 0.003 |
| J_syn_0.6 | 1 | 0 | 0.003 / 0.176 | 616.0 | 0.120 | 0.600 | 0.003 | 0.267 | 0.091 |
| J_syn_0.6 | 1 | -1 pt | 0.003 / 0.168 | 616.0 | 0.137 | 0.587 | 0.003 | 0.267 | 0.099 |
| J_syn_0.6 | 2 | 0 | 0.018 / 0.442 | 560.0 | 0.155 | 0.174 | 0.003 | 0.736 | 0.294 |
| J_syn_0.6 | 2 | -1 pt | 0.017 / 0.413 | 560.0 | 0.176 | 0.170 | 0.003 | 0.736 | 0.323 |
| J_syn_0.6 | 3 | 0 | 0.044 / 0.545 | 532.0 | 0.168 | 0.036 | 0.004 | 0.921 | 0.376 |
| J_syn_0.6 | 3 | -1 pt | 0.041 / 0.512 | 532.0 | 0.190 | 0.035 | 0.004 | 0.921 | 0.409 |
| J_syn_0.9 | 0 | 0 | 0.000 / 0.008 | 644.0 | 0.083 | 0.900 | 0.003 | 0.010 | 0.002 |
| J_syn_0.9 | 0 | -1 pt | 0.000 / 0.008 | 644.0 | 0.093 | 0.889 | 0.003 | 0.010 | 0.002 |
| J_syn_0.9 | 1 | 0 | 0.002 / 0.191 | 616.0 | 0.091 | 0.622 | 0.003 | 0.255 | 0.064 |
| J_syn_0.9 | 1 | -1 pt | 0.002 / 0.178 | 616.0 | 0.104 | 0.613 | 0.003 | 0.255 | 0.076 |
| J_syn_0.9 | 2 | 0 | 0.011 / 0.425 | 588.0 | 0.129 | 0.191 | 0.003 | 0.702 | 0.278 |
| J_syn_0.9 | 2 | -1 pt | 0.010 / 0.394 | 588.0 | 0.148 | 0.186 | 0.003 | 0.702 | 0.308 |
| J_syn_0.9 | 3 | 0 | 0.026 / 0.515 | 560.0 | 0.143 | 0.050 | 0.004 | 0.888 | 0.373 |
| J_syn_0.9 | 3 | -1 pt | 0.024 / 0.478 | 560.0 | 0.162 | 0.049 | 0.004 | 0.888 | 0.410 |

Published-pair joint worlds (J_v7z, J_v7q, J_V7): d_t is planted in proportion to |d| with c = mu / mean|d| at IR 1 / 2 / 3 of v7z 0.52/1.04/1.57; v7q 0.52/1.04/1.55; V7 0.51/1.02/1.52 (fix round, F2; run 2 scaled the IR by the raw d's SD: c v7z 31.9/63.9/95.8; v7q 31.1/62.2/93.3; V7 0.6/1.2/1.8). With c >= 1 no day of d stays negative, so the rows at IR 2 and 3 of these three worlds are saturated: they describe a family that is never worse than its twin on any day, not an IR 2 or 3 shift, and are not comparable with the other worlds' rows at the same label; IR 1 (c about 0.5) is the only planted level they describe as labelled. Their x side (return difference) is unaffected.

Risk rule at alpha / 2 and alpha / 4 (the 2.10 split for m = 2 and 4 families), return difference 0, promoted within 730 days, IR 0 / 1 / 2 / 3:

| world | alpha 0.05 | alpha 0.025 | alpha 0.0125 |
|---|---|---|---|
| J_v7z | 0.013/0.074/0.259/0.343 | 0.004/0.026/0.118/0.196 | 0.001/0.008/0.045/0.096 |
| J_v7q | 0.013/0.073/0.259/0.367 | 0.004/0.025/0.116/0.213 | 0.001/0.007/0.043/0.104 |
| J_V7 | 0.017/0.030/0.105/0.187 | 0.008/0.011/0.034/0.076 | 0.004/0.005/0.013/0.028 |
| J_syn_0.3 | 0.008/0.175/0.435/0.554 | 0.002/0.082/0.302/0.448 | 0.000/0.031/0.180/0.320 |
| J_syn_0.6 | 0.009/0.176/0.442/0.545 | 0.003/0.084/0.300/0.435 | 0.000/0.034/0.181/0.306 |
| J_syn_0.9 | 0.008/0.191/0.425/0.515 | 0.001/0.090/0.277/0.389 | 0.000/0.037/0.157/0.255 |

Share of runs whose first top-decile RV day comes after day 196: J_v7z 0.013, J_v7q 0.009, J_V7 0.014, J_syn_0.3 0.021, J_syn_0.6 0.026, J_syn_0.9 0.025.

**Return rule** (F-FALLBACK): GST on the mean return difference with futility, the calendar floor and the e-process kill:

| world | IR | promoted within 365 / 730 (alpha 0.05) | median day | futility stop | e-kill | promoted within 730 at alpha 0.025 / 0.0125 |
|---|---|---|---|---|---|---|
| iid | 0 | 0.008 / 0.044 | 504.0 | 0.947 | 0.006 | 0.022 / 0.011 |
| iid | 1 | 0.055 / 0.313 | 504.0 | 0.675 | 0.000 | 0.210 / 0.135 |
| iid | 2 | 0.229 / 0.766 | 448.0 | 0.227 | 0.000 | 0.662 / 0.548 |
| iid | 3 | 0.554 / 0.969 | 364.0 | 0.030 | 0.000 | 0.942 / 0.901 |
| t3 | 0 | 0.005 / 0.043 | 532.0 | 0.947 | 0.007 | 0.020 / 0.010 |
| t3 | 1 | 0.055 / 0.339 | 504.0 | 0.648 | 0.000 | 0.231 / 0.152 |
| t3 | 2 | 0.265 / 0.789 | 448.0 | 0.204 | 0.000 | 0.686 / 0.581 |
| t3 | 3 | 0.604 / 0.974 | 336.0 | 0.026 | 0.000 | 0.949 / 0.912 |
| garch | 0 | 0.005 / 0.041 | 532.0 | 0.950 | 0.006 | 0.020 / 0.011 |
| garch | 1 | 0.056 / 0.332 | 504.0 | 0.655 | 0.000 | 0.224 / 0.149 |
| garch | 2 | 0.259 / 0.786 | 448.0 | 0.207 | 0.000 | 0.691 / 0.580 |
| garch | 3 | 0.592 / 0.971 | 336.0 | 0.029 | 0.000 | 0.944 / 0.902 |
| ar02 | 0 | 0.007 / 0.041 | 532.0 | 0.931 | 0.024 | 0.020 / 0.010 |
| ar02 | 1 | 0.040 / 0.240 | 532.0 | 0.746 | 0.005 | 0.153 / 0.092 |
| ar02 | 2 | 0.143 / 0.618 | 476.0 | 0.370 | 0.001 | 0.492 / 0.373 |
| ar02 | 3 | 0.364 / 0.900 | 420.0 | 0.096 | 0.000 | 0.831 / 0.749 |
| bs_v7z | 0 | 0.000 / 0.007 | 644.0 | 0.984 | 0.005 | 0.001 / 0.000 |
| bs_v7z | 1 | 0.001 / 0.163 | 644.0 | 0.762 | 0.001 | 0.060 / 0.019 |
| bs_v7z | 2 | 0.003 / 0.473 | 616.0 | 0.396 | 0.000 | 0.235 / 0.101 |
| bs_v7z | 3 | 0.009 / 0.674 | 588.0 | 0.196 | 0.000 | 0.405 / 0.199 |
| bs_v7q | 0 | 0.000 / 0.005 | 672.0 | 0.985 | 0.004 | 0.001 / 0.000 |
| bs_v7q | 1 | 0.001 / 0.172 | 644.0 | 0.754 | 0.001 | 0.061 / 0.018 |
| bs_v7q | 2 | 0.003 / 0.480 | 616.0 | 0.384 | 0.000 | 0.254 / 0.105 |
| bs_v7q | 3 | 0.010 / 0.679 | 588.0 | 0.191 | 0.000 | 0.415 / 0.211 |
| bs_V7 | 0 | 0.000 / 0.028 | 644.0 | 0.958 | 0.003 | 0.010 / 0.003 |
| bs_V7 | 1 | 0.004 / 0.276 | 616.0 | 0.669 | 0.000 | 0.148 / 0.067 |
| bs_V7 | 2 | 0.020 / 0.674 | 560.0 | 0.256 | 0.000 | 0.466 / 0.275 |
| bs_V7 | 3 | 0.050 / 0.885 | 532.0 | 0.069 | 0.000 | 0.721 / 0.508 |

**Alpha split across families (2.10; reported, no decision rule)**: m families of lib.synthetic() series (base v7z - V7ns) at pairwise correlation rho, GST (fixed-b, 26 looks) at alpha / m with Maurer-Bretz equal recycling; no futility and no floor (both only remove passes). Family 0 planted at IR 0-3, the others null.

| m | rho | method | FWER (global null) | null family promoted at IR 1 / 2 / 3 of family 0 | power of family 0 at IR 1 / 2 / 3 |
|---|---|---|---|---|---|
| 2 | 0.3 | tLD | 0.005 | 0.005/0.009/0.010 | 0.129/0.520/0.766 |
| 2 | 0.3 | tLD56 | 0.005 | 0.005/0.009/0.010 | 0.129/0.520/0.766 |
| 2 | 0.3 | zCal | 0.004 | 0.004/0.006/0.008 | 0.117/0.498/0.748 |
| 2 | 0.6 | tLD | 0.006 | 0.007/0.009/0.010 | 0.130/0.516/0.774 |
| 2 | 0.6 | tLD56 | 0.006 | 0.007/0.009/0.010 | 0.130/0.516/0.774 |
| 2 | 0.6 | zCal | 0.006 | 0.006/0.007/0.008 | 0.120/0.493/0.755 |
| 2 | 0.9 | tLD | 0.004 | 0.007/0.008/0.008 | 0.122/0.480/0.719 |
| 2 | 0.9 | tLD56 | 0.004 | 0.007/0.008/0.008 | 0.122/0.480/0.719 |
| 2 | 0.9 | zCal | 0.003 | 0.006/0.006/0.007 | 0.112/0.456/0.696 |
| 4 | 0.3 | tLD | 0.004 | 0.003/0.004/0.004 | 0.050/0.307/0.563 |
| 4 | 0.3 | tLD56 | 0.004 | 0.003/0.004/0.004 | 0.050/0.307/0.563 |
| 4 | 0.3 | zCal | 0.003 | 0.003/0.003/0.004 | 0.046/0.288/0.536 |
| 4 | 0.6 | tLD | 0.003 | 0.003/0.003/0.003 | 0.058/0.320/0.571 |
| 4 | 0.6 | tLD56 | 0.003 | 0.003/0.003/0.003 | 0.058/0.320/0.571 |
| 4 | 0.6 | zCal | 0.002 | 0.003/0.003/0.003 | 0.053/0.297/0.546 |
| 4 | 0.9 | tLD | 0.002 | 0.002/0.002/0.002 | 0.048/0.277/0.508 |
| 4 | 0.9 | tLD56 | 0.002 | 0.002/0.002/0.002 | 0.048/0.277/0.508 |
| 4 | 0.9 | zCal | 0.001 | 0.002/0.002/0.002 | 0.044/0.258/0.481 |

Market history (descriptive, 2014-01-01..2025-12-08; not an outcome): of 3630 possible start days, 0.007 had no day with sigma_RV5 above the in-sample 90th percentile within their first 196 days and 0.000 none within 730 days; by start year: {"2014": 0.0, "2015": 0.0, "2016": 0.0, "2017": 0.0, "2018": 0.0, "2019": 0.0, "2020": 0.0, "2021": 0.0, "2022": 0.0, "2023": 0.079}. With the whole-sample threshold the floor's volatility condition binds mainly in calm, later years (see Deviations D-D5-7).

## Null-construction sensitivity (fix round F1; post hoc, reported only, selects nothing)

Section 19 builds the null worlds from the published series "demeaned" and plants "a constant drift". The three published difference series are 0 on 57-70% of days and carry dust-level days (|x| < 1e-5: float residue, V7's interest-only days), so how they are made mean-zero matters. Three constructions are compared on the same stationary-bootstrap days (same seeds as the registered bs_ and J_ worlds):

- **P** sign-preserving (registered; run 2 and fix round): x - mean(x) |x| / mean|x|, drift mu |x| / mean|x| (D-D5-2). Chosen after run 1's results had been read (D-D5-17).
- **A** run 1 active-day shift: the mean subtracted from the active days, the drift added on active days (numbers from out/D5/run1/, except the tails table, recomputed here).
- **C** section 19 literal: dust snapped, constant demeaning, constant drift: days with |x| < 1e-5 set to 0 (d on the same days), then x - mean(x) on every day, constant drift; all arms rerun here (worlds bsC_ and JC_, registered as counted variants). **C0**: the same without snapping (tails table only).

In C and C0 the zero days become the constant -mean, so all-zero stretches (about 47% of 28-day windows of v7z - V7ns) become constant or near-constant windows; a constant window has zero variance (t = 0, D-D5-4), and a near-constant one a tiny variance and a huge |t|. In P the zero days stay 0 but up- and down-days are rescaled differently, which skews the series; in A the dust days move by the shift and form artificial same-sign runs (D-D5-17). None of the three is a faithful null for a family whose daily difference is zero whenever its positions equal the twin's; each distorts a different feature.

**S1. Moments of the null source** (whole 2014-01-01..2025-12-08 series; skewness; SD relative to the raw series):

| pair | series | skew raw | skew P | skew A | skew C | SD P / raw | SD C / raw | zero-day share raw / P / C | dust share of active days |
|---|---|---|---|---|---|---|---|---|---|
| v7z | x | 1.71 | 3.30 | 1.84 | 1.71 | 1.0052 | 1.0000 | 0.697 / 0.697 / 0.000 | 0.114 |
| v7z | d | 48.29 | 28.85 | 48.70 | 48.29 | 0.0163 | 1.0000 | 0.853 / 0.853 / 0.000 | 0.114 |
| v7q | x | 1.43 | 3.05 | 1.55 | 1.43 | 1.0043 | 1.0000 | 0.685 / 0.685 / 0.000 | 0.140 |
| v7q | d | 46.21 | 24.82 | 46.61 | 46.21 | 0.0166 | 1.0000 | 0.848 / 0.848 / 0.000 | 0.140 |
| V7 | x | 0.17 | -1.01 | 0.10 | 0.17 | 0.9966 | 1.0000 | 0.569 / 0.569 / 0.000 | 0.257 |
| V7 | d | 15.25 | 1.10 | 15.03 | 15.25 | 0.8382 | 1.0000 | 0.761 / 0.761 / 0.000 | 0.257 |

c = mu / mean|.| of the proportional plant (P) at IR 1 / 2 / 3: x: v7z 0.23/0.46/0.69; v7q 0.23/0.46/0.69; V7 0.20/0.39/0.59; d (fix round): v7z 0.52/1.04/1.57; v7q 0.52/1.04/1.55; V7 0.51/1.02/1.52. Down-days shrink by c and up-days grow by c; c >= 1 leaves no negative day (saturated). C and A plant a constant (on every day, or on active days).

**S2. Two-sided null sizes** (10,000 runs; one-sided 5% critical values: KV 1.866 for fixed-b b = 0.1, 1.645 for NW lag 10 and iid, Student t for weekly sums; "up" = false pass in the promotion direction, "lo" = the mirror in the harm direction; GST = fixed-b tLD, 26 looks, no futility; harm bound = 2.10's return harm bound at a zero return difference, 365 x (mean + 1.866 SE) < -1 point at any look; t at day 728 = fixed-b t at the last look, 5% / 50% / 95% quantiles):

| pair | construction | fixed-b 365 up / lo | fixed-b 730 up / lo | NW 730 up / lo | weekly 730 up / lo | iid 730 up / lo | GST up / lo | GST look-1 up | harm bound at 0 | t at day 728 |
|---|---|---|---|---|---|---|---|---|---|---|
| v7z | P | 0.007 / 0.029 | 0.013 / 0.059 | 0.026 / 0.047 | 0.026 / 0.049 | 0.008 / 0.023 | 0.008 / 0.041 | 0.0000 | 0.102 | -1.93 / -0.17 / 1.47 |
| v7z | A | 0.037 / 0.019 | 0.032 / 0.038 | 0.037 / 0.029 | 0.033 / 0.032 | 0.010 / 0.013 | 0.038 / 0.026 | 0.0051 | 0.071 | -1.75 / -0.09 / 1.69 |
| v7z | C | 0.077 / 0.016 | 0.049 / 0.032 | 0.049 / 0.027 | 0.044 / 0.028 | 0.014 / 0.011 | 0.209 / 0.020 | 0.0277 | 0.063 | -1.68 / -0.06 / 1.85 |
| v7z | C0 | 0.077 / 0.016 | 0.049 / 0.032 | 0.049 / 0.027 | 0.044 / 0.028 | 0.014 / 0.011 | 0.220 / 0.020 | 0.0395 | 0.063 | -1.68 / -0.06 / 1.85 |
| v7q | P | 0.006 / 0.028 | 0.012 / 0.060 | 0.024 / 0.046 | 0.025 / 0.045 | 0.009 / 0.021 | 0.005 / 0.043 | 0.0000 | 0.093 | -1.93 / -0.15 / 1.45 |
| v7q | A | 0.039 / 0.018 | 0.030 / 0.041 | 0.037 / 0.029 | 0.033 / 0.031 | 0.010 / 0.011 | 0.035 / 0.027 | 0.0052 | 0.066 | -1.78 / -0.08 / 1.64 |
| v7q | C | 0.079 / 0.016 | 0.046 / 0.034 | 0.044 / 0.025 | 0.041 / 0.028 | 0.014 / 0.011 | 0.206 / 0.021 | 0.0323 | 0.059 | -1.70 / -0.05 / 1.81 |
| v7q | C0 | 0.079 / 0.016 | 0.046 / 0.034 | 0.044 / 0.025 | 0.041 / 0.028 | 0.014 / 0.010 | 0.226 / 0.021 | 0.0498 | 0.059 | -1.70 / -0.05 / 1.81 |
| V7 | P | 0.028 / 0.035 | 0.046 / 0.043 | 0.044 / 0.043 | 0.040 / 0.041 | 0.027 / 0.031 | 0.035 / 0.035 | 0.0012 | 0.088 | -1.79 / -0.01 / 1.82 |
| V7 | A | 0.018 / 0.076 | 0.030 / 0.066 | 0.034 / 0.063 | 0.032 / 0.060 | 0.026 / 0.043 | 0.020 / 0.087 | 0.0000 | 0.362 | -2.04 / -0.04 / 1.66 |
| V7 | C | 0.016 / 0.091 | 0.026 / 0.073 | 0.033 / 0.068 | 0.032 / 0.067 | 0.026 / 0.047 | 0.018 / 0.356 | 0.0000 | 0.586 | -2.14 / -0.05 / 1.62 |
| V7 | C0 | 0.016 / 0.090 | 0.026 / 0.073 | 0.033 / 0.068 | 0.032 / 0.067 | 0.026 / 0.047 | 0.018 / 0.408 | 0.0000 | 0.586 | -2.14 / -0.05 / 1.62 |

Check: the P rows use the registered worlds' bootstrap days and reproduce the registered numbers (fixed-b and NW fixed tests at 365 and 730 days, upper tail, table D5.4): max abs difference 0.0e+00.

**S3. Decision-relevant numbers in the published-series worlds under each construction** (A = run 1, C = literal, P = registered; same definitions as the entry tables above):

| entry | quantity | world | A | C | P |
|---|---|---|---|---|---|
| D5.5 | tLD overall false pass / spending band | v7z | 0.038 / outside | 0.209 / outside | 0.008 / outside |
| D5.5 | tLD overall false pass / spending band | v7q | 0.035 / outside | 0.206 / outside | 0.005 / outside |
| D5.5 | tLD overall false pass / spending band | V7 | 0.020 / outside | 0.018 / outside | 0.035 / outside |
| D5.5 | tLD look-1 crossings; zCal overall | v7z | 0.0051; 0.041 | 0.0277; 0.231 | 0.0000; 0.006 |
| D5.5 | tLD look-1 crossings; zCal overall | v7q | 0.0052; 0.045 | 0.0323; 0.228 | 0.0000; 0.004 |
| D5.5 | tLD look-1 crossings; zCal overall | V7 | 0.0000; 0.018 | 0.0000; 0.016 | 0.0012; 0.036 |
| D5.1 | GST-730 false pass (with futility) | v7z | 0.034 | 0.206 | 0.007 |
| D5.1 | GST-730 false pass (with futility) | v7q | 0.033 | 0.203 | 0.005 |
| D5.1 | GST-730 false pass (with futility) | V7 | 0.017 | 0.015 | 0.030 |
| D5.1 | GST power 730 at IR 1/2/3 | v7z | 0.413/0.799/0.920 | 0.692/0.953/0.996 | 0.163/0.473/0.674 |
| D5.1 | GST power 730 at IR 1/2/3 | v7q | 0.431/0.799/0.927 | 0.687/0.953/0.998 | 0.172/0.481/0.679 |
| D5.1 | GST power 730 at IR 1/2/3 | V7 | 0.438/0.863/0.973 | 0.656/0.934/0.991 | 0.277/0.675/0.885 |
| D5.1 | size-adj. mSPRT power 730 at IR 1/2/3 | v7z | 0.106/0.238/0.471 | 0.451/0.466/0.480 | 0.178/0.666/0.934 |
| D5.1 | size-adj. mSPRT power 730 at IR 1/2/3 | v7q | 0.089/0.176/0.346 | 0.453/0.469/0.485 | 0.173/0.667/0.936 |
| D5.1 | size-adj. mSPRT power 730 at IR 1/2/3 | V7 | 0.594/0.923/0.995 | 0.666/0.938/0.996 | 0.033/0.034/0.061 |
| D5.1 | rule: size / power | v7z | True / True | False / True | True / False |
| D5.1 | rule: size / power | v7q | True / True | False / True | True / False |
| D5.1 | rule: size / power | V7 | True / False | True / False | True / True |
| D5.1 | shipped mSPRT (e >= 20) false pass 730 | v7z | 0.101 | 0.535 | 0.000 |
| D5.1 | shipped mSPRT (e >= 20) false pass 730 | v7q | 0.117 | 0.528 | 0.000 |
| D5.1 | shipped mSPRT (e >= 20) false pass 730 | V7 | 0.000 | 0.000 | 0.148 |
| D5.2 | fixed 730 false pass iid / NW / weekly | v7z | 0.010/0.037/0.033 | 0.014/0.049/0.044 | 0.008/0.026/0.026 |
| D5.2 | fixed 730 false pass iid / NW / weekly | v7q | 0.010/0.037/0.033 | 0.014/0.044/0.041 | 0.009/0.024/0.025 |
| D5.2 | fixed 730 false pass iid / NW / weekly | V7 | 0.026/0.034/0.032 | 0.026/0.033/0.032 | 0.027/0.044/0.040 |
| D5.2 | GST 730 false pass iid / NW / weekly | v7z | 0.060/0.052/0.044 | 0.176/0.236/0.180 | 0.003/0.013/0.015 |
| D5.2 | GST 730 false pass iid / NW / weekly | v7q | 0.068/0.062/0.048 | 0.178/0.228/0.177 | 0.004/0.011/0.013 |
| D5.2 | GST 730 false pass iid / NW / weekly | V7 | 0.014/0.019/0.017 | 0.014/0.018/0.016 | 0.077/0.039/0.026 |
| D5.2 | mSPRT e>=20 730 false pass iid / NW / weekly | v7z | 0.101/0.049/0.018 | 0.535/0.559/0.518 | 0.000/0.000/0.000 |
| D5.2 | mSPRT e>=20 730 false pass iid / NW / weekly | v7q | 0.117/0.062/0.023 | 0.528/0.553/0.510 | 0.000/0.000/0.000 |
| D5.2 | mSPRT e>=20 730 false pass iid / NW / weekly | V7 | 0.000/0.000/0.000 | 0.000/0.000/0.000 | 0.148/0.027/0.006 |
| D5.3 | false kill 730 bet / hm / wr | v7z | 0.003/0.000/0.000 | 0.002/0.000/0.000 | 0.009/0.001/0.001 |
| D5.3 | false kill 730 bet / hm / wr | v7q | 0.001/0.000/0.000 | 0.001/0.000/0.000 | 0.007/0.001/0.001 |
| D5.3 | false kill 730 bet / hm / wr | V7 | 0.271/0.289/0.242 | 0.422/0.474/0.470 | 0.007/0.002/0.002 |
| D5.3 | median day to kill IR -1/-2/-3: bet vs hm | v7z | 731/340/226 vs 731/376/203 | 28/33/31 vs 28/28/28 | 731/692/425 vs 731/731/448 |
| D5.3 | median day to kill IR -1/-2/-3: bet vs hm | v7q | 731/350/231 vs 731/398/208 | 37/39/28 vs 28/28/28 | 731/689/420 vs 731/731/446 |
| D5.3 | median day to kill IR -1/-2/-3: bet vs hm | V7 | 671/264/177 vs 731/259/145 | 28/144/48 vs 63/36/28 | 731/731/450 vs 731/731/492 |
| D5.4 | fixed-b fixed false pass 365 / 730; GST 365 / 730 | v7z | 0.037 / 0.032; 0.010 / 0.034 | 0.077 / 0.049; 0.170 / 0.206 | 0.007 / 0.013; 0.000 / 0.007 |
| D5.4 | fixed-b fixed false pass 365 / 730; GST 365 / 730 | v7q | 0.039 / 0.030; 0.010 / 0.033 | 0.079 / 0.046; 0.167 / 0.203 | 0.006 / 0.012; 0.000 / 0.005 |
| D5.4 | fixed-b fixed false pass 365 / 730; GST 365 / 730 | V7 | 0.018 / 0.030; 0.000 / 0.017 | 0.016 / 0.026; 0.000 / 0.015 | 0.028 / 0.046; 0.002 / 0.030 |
| D5.4 | fixed-b / NW power, fixed 365 and 730, IR 1 / IR 2 | v7z | 0.79, 0.83, 0.87, 0.93 | 1.00, 0.99, 1.01, 1.00 | 0.51, 0.55, 0.66, 0.75 |
| D5.4 | fixed-b / NW power, fixed 365 and 730, IR 1 / IR 2 | v7q | 0.80, 0.85, 0.87, 0.94 | 1.00, 1.00, 1.03, 1.00 | 0.51, 0.57, 0.69, 0.76 |
| D5.4 | fixed-b / NW power, fixed 365 and 730, IR 1 / IR 2 | V7 | 0.90, 0.94, 0.94, 0.96 | 0.95, 0.97, 0.97, 0.98 | 0.72, 0.73, 0.84, 0.89 |
| D5.4 | rule: size / power | v7z | True / False | False / True | True / False |
| D5.4 | rule: size / power | v7q | True / False | False / True | True / False |
| D5.4 | rule: size / power | V7 | True / False | True / True | True / False |
| D5.6 | anytime gain of r*, promotion 365 / 730 | v7z | +0.084 / +0.020 | +0.020 / +0.006 | +0.207 / +0.003 |
| D5.6 | anytime gain of r*, promotion 365 / 730 | v7q | +0.085 / +0.020 | +0.020 / +0.005 | +0.191 / +0.004 |
| D5.6 | anytime gain of r*, promotion 365 / 730 | V7 | +0.099 / +0.025 | +0.030 / +0.006 | +0.211 / +0.036 |
| D5.6 | r* (e >= 20) false pass, promotion 365 / 730 | v7z | 0.131 / 0.120 | 0.547 / 0.543 | 0.000 / 0.000 |
| D5.6 | r* (e >= 20) false pass, promotion 365 / 730 | v7q | 0.147 / 0.135 | 0.539 / 0.536 | 0.000 / 0.000 |
| D5.6 | r* (e >= 20) false pass, promotion 365 / 730 | V7 | 0.000 / 0.000 | 0.000 / 0.000 | 0.194 / 0.173 |
| OC | risk rule J_ world: promoted 730 at IR 0/1/2/3; harm-bound stop at IR 0 (return diff. 0) | v7z | 0.001/0.147/0.571/0.626; harm 0.032 | 0.000/0.121/0.712/0.762; harm 0.032 | 0.013/0.074/0.259/0.343; harm 0.049 |
| OC | risk rule J_ world: promoted 730 at IR 0/1/2/3; harm-bound stop at IR 0 (return diff. 0) | v7q | 0.001/0.123/0.581/0.638; harm 0.032 | 0.001/0.100/0.732/0.777; harm 0.028 | 0.013/0.073/0.259/0.367; harm 0.048 |
| OC | risk rule J_ world: promoted 730 at IR 0/1/2/3; harm-bound stop at IR 0 (return diff. 0) | V7 | 0.000/0.046/0.200/0.266; harm 0.249 | 0.000/0.045/0.138/0.185; harm 0.085 | 0.017/0.030/0.105/0.187; harm 0.031 |

(For C the OC rows use C's own D5.3 choice for the e-kill; A and C plant d as a constant, P in proportion with the fix-round scale.)

**Reading (fix round; every statement below is conditioned on the numbers in S2 and S3).**

- **Fixed tests, both tails.** In v7z and v7q the fixed-b test at 730 days has an upper-tail size of 0.012-0.013 and a lower-tail (harm-direction) size of 0.059-0.060 under P; under C0 0.046-0.049 up and 0.032-0.034 down, under C 0.046-0.049 / 0.032-0.034, under A 0.030-0.032 / 0.038-0.041; NW lag 10 under P 0.024-0.026 up, 0.046-0.047 down. The median fixed-b t at day 728 under P is -0.17 (v7z) and -0.15 (v7q). So the low upward size under P comes with a near-nominal or liberal downward size: the construction shifts and skews the t distribution, and run 2's reading 'the fixed-b test is very conservative where the differences are often zero' describes the sign-preserving construction, not the test. Under section 19's literal demeaning without snapping (C0) the fixed test is close to nominal upward.
- **Return harm bound at a zero return difference** (null stop rate within 730 days): P 0.102 / 0.093 / 0.088, A 0.071 / 0.066 / 0.362, C 0.063 / 0.059 / 0.586 (v7z / v7q / V7); lower-tail fixed-b sizes at 730 days under P: 0.059 / 0.060 / 0.043.
- **The literal and run-1 nulls are unusable for V7's harm side.** C snaps V7's interest-only days as dust, and with its zero days turns them into the constant -mean (V7's mean is positive), so all-zero stretches become negative constant stretches: the return harm bound stops 0.586 of the null runs, the mirrored GST crosses downward in 0.356, and every harm e-process kills 42-47% (table S3); A does the same in a weaker form (harm bound 0.362, e-processes 24-29%). Under P the V7 harm side gives a harm bound of 0.088 and e-process false kills of 0.002-0.007.
- **Fixed-b GST (tLD, no futility), null crossing upward (v7z / v7q / V7):** P 0.008 / 0.005 / 0.035; A 0.038 / 0.035 / 0.020; C 0.209 / 0.206 / 0.018; C0 0.220 / 0.226 / 0.018; look-1 crossings (t above 23.4 at day 28) for v7z: P 0.0000, A 0.0051, C 0.0277, C0 0.0395. Above the 5% band: C (v7z), C (v7q), C0 (v7z), C0 (v7q). Across constructions the GST's null rate in the same bootstrap days varies by a factor of about 41.
- **What this means for the decisions.** No construction is a clean null for a zero-inflated paired difference: P skews it (and was chosen post hoc), A and C/C0 create artificial constant or same-sign stretches. The registered verdicts are P's; the verdict caveat under the verdict table shows which of them hold under the other two. A construction-free check (a block sign-flip null of the paired days, or worlds without zero days) would be the natural next step; the choice of null for D5b is open (A2) for the owner or architect.


## Run history

Run 1 (active-day shift; superseded, D-D5-17) is kept in out/D5/run1/, run 2 (sign-preserving construction; the run the round-2 verifier checked) in out/D5/run2/ (with its code, SHA-256 as recorded there). The fix round reran every arm with the joint-world scale fixed (F2). Verdicts (decision rule met; D5.3 and D5.5 with the selected method):

| entry | run 1 | run 2 | fix round (this file) |
|---|---|---|---|
| D5.1 | not met | not met | not met |
| D5.2 | met | met | met |
| D5.3 | not met (wr) | met (bet) | met (bet) |
| D5.4 | not met | not met | not met |
| D5.5 | not met (tLD) | not met (tLD) | not met (tLD) |
| D5.6 | not met | not met | not met |

Reproduction check of the fix run against run 2 (same seeds): every arm whose code path did not change reproduces run 2 exactly: True (max abs difference over D5.1-D5.6, the return rule, the J_syn worlds, the alpha split, the floor history and the r* check: 0.0e+00). The published-pair risk-rule rows changed (bug F2): rates by up to 0.686, median days by up to 84.

Artifact indicators of run 1 against the fix round (null worlds):

| indicator | run 1 | fix round |
|---|---|---|
| bs_v7z: fixed-b GST (tLD) crossings at look 1 | 0.0051 | 0.0000 |
| bs_v7z: shipped mSPRT false pass within 730 | 0.101 | 0.000 |
| bs_v7z: bet false kill within 730 | 0.003 | 0.009 |
| bs_v7z: hm false kill within 730 | 0.000 | 0.001 |
| bs_v7z: wr false kill within 730 | 0.000 | 0.001 |
| bs_v7q: fixed-b GST (tLD) crossings at look 1 | 0.0052 | 0.0000 |
| bs_v7q: shipped mSPRT false pass within 730 | 0.117 | 0.000 |
| bs_v7q: bet false kill within 730 | 0.001 | 0.007 |
| bs_v7q: hm false kill within 730 | 0.000 | 0.001 |
| bs_v7q: wr false kill within 730 | 0.000 | 0.001 |
| bs_V7: fixed-b GST (tLD) crossings at look 1 | 0.0000 | 0.0012 |
| bs_V7: shipped mSPRT false pass within 730 | 0.000 | 0.148 |
| bs_V7: bet false kill within 730 | 0.271 | 0.007 |
| bs_V7: hm false kill within 730 | 0.289 | 0.002 |
| bs_V7: wr false kill within 730 | 0.242 | 0.002 |

## Deviations (2.14) and operational readings

- **D-D5-1 seqtest snapshot.** app/seqtest.py is not among the modules batch L snapshotted (lib does not import it). D5 copied it once, read-only, to cache/D5_snapshot/seqtest.py (SHA-256 0c2643016a6c4ebe; app/seqtest.py at run time 0c2643016a6c4ebe) and ported its formula in vectorized form; the port reproduces seqtest.judge on the validation paths (e to 0.0e+00 relative, identical pass decisions). app/ was not imported.
- **D-D5-2 Structural zero days: demeaning and planting in proportion to each day's magnitude.** The published difference series are exactly 0 on 70%, 68% and 57% of days (v7z, v7q, V7 minus V7ns: identical positions), and about 47% of 28-day windows of v7z - V7ns are all zero. Demeaning every day by the same amount (as lib.synthetic does) turns those days into a constant, and a constant drift on every day turns all-zero windows into constant windows, where every variance-based test divides by ~0 and passes or fails by arithmetic. D5 therefore demeans as x - mean(x) |x| / mean|x| (zero days stay 0, no day changes sign; up- and down-days are rescaled by 1 -+ |mean| / mean|x| = 0.075, 0.077, 0.071) and plants the drift as mu |x| / mean|x| (expected daily drift = the IR x SD / sqrt(365) of section 19; a family can differ from its twin only on days its positions differ, and by as much as they differ). Section 19 says "a constant drift": this is the deviation. Synthetic worlds (iid, t3, GARCH, AR) have no zero days and get the constant drift as written; the lib.synthetic() worlds (joint and multi-family) are planted in proportion too (their mean |x| measured on each chunk of 2,500 x 730 values). Run 1 used active-day shifts instead (D-D5-17). **Correction (fix round, F1):** this construction keeps zero days, dust days and every day's sign, but it does not keep the shape of the series: it rescales up-days and down-days by different factors and so changes the third moment (skewness of x raw -> sign-preserving: v7z 1.71 -> 3.30, v7q 1.43 -> 3.05, V7 0.17 -> -1.01), which skews the null distribution of every one-sided t statistic (one tail conservative, the other liberal; section "Null-construction sensitivity"). It was chosen after run 1's results had been read (D-D5-17), so it is a post-hoc choice, and it departs from section 19's "demeaned" as well as from its "constant drift". The proportional plant is x (1 + c sign(x)) with c = mu / mean|x| (v7z 0.23/0.46/0.69; v7q 0.23/0.46/0.69; V7 0.20/0.39/0.59 at IR 1 / 2 / 3): an effect that scales with each day's magnitude, not a constant drift; with c >= 1 no day stays negative.
- **D-D5-3 Identical days.** |r_a - r_b| < 1e-9 is set to exactly 0 in x and d: the engine value series carry float noise down to 1e-16 (and d down to 1e-21).
- **D-D5-4 Zero-variance looks.** A look or fixed test whose variance estimate is <= 1e-18 is uninformative (t = 0); lib.fixedb_t would divide by 1e-300. The mSPRT keeps seqtest's floor (v >= 1e-10).
- **D-D5-5 Vectorized statistics.** The variance estimators, fixed-b and Newey-West t, the mSPRT, the e-processes and the GST are re-implemented in b_D5.py for 10,000 x 730-day paths (the procedures are the object of study); before the run they were checked against lib's guarded fixedb_t (Bartlett b = 0.1) and newey_west (called with D5.4's registered key), lib_stats.lrv (the other kernels: lib.fixedb_t with them would write new simulated tables into batch L's cache/fixedb_cv.json) and seqtest.judge (max abs diff of t 1.4e-14).
- **D-D5-6 r* not checked against the typeset equation.** arxiv.org is not an allowed host, so Johari et al. eq. (12) could not be read here; r* uses the methodology note's reading, gamma*^2 = tau^2 Phi(-b) / (phi(b)/b - Phi(-b)), b = sqrt(2 log(1/alpha) / (M tau^2)), tau = 0.1 a day: r* = 0.1645 (M = 365), 0.1290 (M = 730), as the note's 0.165 and 0.13. A numerical plausibility check is printed in D5.6. D5.6's result is conditional on this reading; the check against the paper is open.
- **D-D5-7 Operational readings fixed before the run** (PREREG leaves them open): (a) looks: a family starting on a grid date looks at days 28, 56, ..., 728 (26 looks, information time n/728; final look day 728, the last grid date in the box); the 365-day design has 13 looks; a start 14 days before a grid date (looks 14..714) is a reported sensitivity. (b) "futility when conditional power < 10% at any look from the 13th": conditional power under the current trend (Lan-Wittes B-value, with the final boundary of the method in use) < 10% at looks 13-25 of 26 (7-12 of 13); boundaries are computed non-binding. (c) t-based boundaries: each LD-OBF z boundary is mapped to the same marginal tail of the exact finite-n null distribution of the fixed-b t under iid normal data (t = Z / sqrt(Q_n), Z independent of Q_n; 40,000 draws of Q_n per look); Student t for the iid t (n - 1 df) and weekly sums (weeks - 1 df); zCal: OBF shape c sqrt(K/k), c from 20,000 independent iid-normal paths. (d) calendar floor: look >= 7 (day 196); 2027-06-27 is implied for any family starting on or after 2026-12-13; "a top-decile realized-volatility episode" = at least one day with sigma_RV5 above its 2014-01-01..2025-12-08 90th percentile (0.06260) inside the window up to the look (bootstrap worlds: the day's RV resampled with the day; synthetic worlds: an independent stationary bootstrap of sigma_RV5). With this whole-sample threshold the floor binds rarely in the bootstrap worlds (1-3% of runs) and in market history mainly after calm starts in 2023 (0.7% of 2014-2023 start days, 7.9% of 2023 starts; the run-2 text said "often", corrected in its addendum A5); whether the vault spec should use a trailing threshold is an open point for the owner, not decided here. (e) a crossing of (i) at a look where (ii) or the floor fails does not stop the family; it can be promoted at a later look where all hold; a stop (e-process kill, harm bound, futility) on the day of an eligible promotion wins. (f) the return harm bound uses the KV value 1.866 (lib) at every look from the first; the e-process kill on the return difference is applied in the full rule as well, although 2.10's power statement lists only futility, floor and harm bound (its share is printed separately). (g) tolerances and decision readings: see the docstring of b_D5_report.py (5% = at or below 0.0543; D5.5 band = exact binomial band of alpha*(t_k), simultaneous 95%, Bonferroni over 26 looks; D5.1 "at equal size" = the mSPRT threshold set per null world so that its false pass equals the GST's, "power >=" within two paired MC SE; D5.3 "at least as fast" = median day to kill censored at 731 <= the mSPRT's at IR -1, -2, -3; D5.6 gain = mean over (world x direction) cells of the ratio of summed power at IR 1-3, minus 1). (h) decision worlds: D5.1, D5.2, D5.4 the three published-series bootstraps; D5.3 GARCH and the bootstraps; D5.5 iid, t(3) and the bootstraps; D5.6 iid, t(3), GARCH and the bootstraps.
- **D-D5-8 Betting e-process with an unknown scale.** C4 clipped at +-6 known SDs; the vault does not know the SD, so D5's betting e-process uses B_t = 6 x the running SD of the past raw values (burn-in 10 days), clips y_t to [-B_t, B_t] and caps the bet at 0.5 / B_t (wealth stays positive). The C4 known-SD version is reported in the synthetic worlds (betor). Symmetric clipping keeps the null mean only for conditionally symmetric data; D5.3's validity check on the real series is what tests it.
- **D-D5-9 A/A placebo (methodology-H16V) construction.** V7ns reconstructed as exposure_t x BTC return_t (the hold series of batch L; correlation 0.9925 with the engine's V7ns returns); placebo = the same with each exposure change delayed one day with probability 1/2 (200 draws); kappa = VR(28) of the demeaned placebo difference, pooled (1.235). A/A variance = kappa x the iid variance.
- **D-D5-10 Wang-Ramdas e-process.** The closed-form scale-invariant normal mixture (Lai), prior delta ~ N(0, 1/c), c = 1/0.1^2 = 100, two-sided mixture with the harm-sign condition (as seqtest's mSPRT uses m > 0); a one-sided prior was not implemented.
- **D-D5-11 Fixed-horizon critical values.** Bartlett: the KV polynomial of lib (b = 0.1: 1.866, b = 0.2: 2.092). QS: lib simulates a limit that is not in batch L's cache, so D5 simulated it itself (n = 1,000, 40,000 draws) instead of letting lib write into that cache. Exact finite-n values are in out/D5/D5.json.
- **D-D5-12 Alpha split across families.** Reported only (no D5 decision rule names it); no futility and no floor, so the FWER printed is an upper bound for the full rule.
- **D-D5-13 Development and blinding (2.13).** The code was developed on synthetic series in throw-away registers (lib.temp_register) at 500-1,000 runs. The code paths of the published-series worlds were exercised at 1,000 runs in a throw-away register; only array shapes, timing and the synthetic-world rows were looked at. One display artifact found there (the spending band used 10,000 as the run count) was fixed before the run. In the last development check (after the recursion fix of D-D5-16, with every method frozen), the trial-record section of the throw-away output printed the development run's decision notes (1,000 runs), which include pass or fail of the decision rules in the published-series worlds: an unintended interim look, disclosed here. Nothing in any world, test, boundary or decision rule was changed after it (the only later edit before run 1 is this sentence). After run 1, whose results were read in full, one change was made: the world-construction bug fix of D-D5-17 (2.14), with every arm rerun. Fix round (verification round 2): the new code paths (the constant construction, the tails task, the corrected joint-world scale) were exercised twice (before and after a wording change in the report code) at 500 runs per world in a throw-away register with the output written to scratch and deleted unread (only exceptions were looked at); the registered fix run then computed every arm once.
- **D-D5-14 D5b not run.** D5b is a post-B step (section 19, 2.10); b_D5.d5b_plan is a stub that refuses to run. Open point for D5b: 2.10 names the family's in-sample mean d_t and annualized return difference as inputs; whether the worlds' noise is used as is or rescaled to the family's own in-sample SD must be fixed before D5b runs (the power depends on it).
- **D-D5-15 Sample.** Worlds use S1 + S2 (2014-01-01..2025-12-08) at 85 USD, cex0; S3 is not read (no vault_open). The 85 USD paths start in 2014 (D-L18); the difference series are scale-free except for the minimum order. D5 produces no crash result, so the L.1 borderline set is not needed here.
- **D-D5-16 Aborted first attempt.** The first registered run was stopped by this batch after 2 of 19 worlds (iid, t3; nothing printed but timings) when the pre-run validation showed the LD-OBF recursion slightly conservative (known-variance overall 0.0486 with 200,000 paths; 0.0494 with 4,000,000): the tail mass was a rectangle sum, which put every cut about half a grid cell too high. Fixed to a trapezoid sum (4,000,000-path check: 0.0499, SE 0.0001) and rerun under new keys; the 7 keys of the aborted attempt are closed as archived in out/trials.jsonl and stay counted (2.9).
- **D-D5-17 World-construction bug found after run 1; all arms rerun (2.14).** Run 1 (complete, registered, every arm) demeaned the published difference series by subtracting the mean from the active (non-zero) days only and planted the drift as a constant on active days. 11-14% of the active days of v7z and v7q minus V7ns, and 26% of V7's, are dust-level (|x| < 1e-5: float residue, or V7's interest-only days), in runs of up to 8-10 (75 for V7) days; the constant shift (+5.4e-4, +4.0e-4 and -2.8e-4 a day) turned each such run into an artificial constant same-sign run. The symptom was unambiguous: in the v7z and v7q nulls the fixed-b GST crossed its first-look boundary (t > 23 at 28 days) in 0.5% of runs and the shipped mSPRT passed 10-12% of the nulls; in the V7 null every harm e-process, including the Wang-Ramdas t e-process, killed 24-29% of the runs, and the risk rule's harm bound stopped 25%. The fix keeps the stated intent of D-D5-2 (no artificial constant windows or runs): demeaning and planting in proportion to each day's magnitude (above). Every arm of every D5 entry was rerun under new keys (kind variant, note rerun; counted). The fix was chosen because of the symptom, after run 1's results were seen; run 1's outputs are kept unchanged in out/D5/run1/ and its verdicts are printed in the section "Run history", so the reader can see which conclusions depend on the world construction. The fix-round sensitivity (D-D5-20) adds section 19's literal construction on the same bootstrap indices, so all three constructions can be compared.
- **D-D5-18 Bug F2 (found by the round-2 verifier): the planted IR on d_t in the published-pair joint worlds was scaled by the wrong SD; all arms rerun (2.14).** joint_world planted d at IR x SD / sqrt(365) with the SD of the raw d (v7z 0.001882, v7q 0.001540, V7 0.000299), but the world draws from the sign-preserving demeaned d, whose SD is 3.08e-05, 2.56e-05 and 0.000251. So c = mu / mean|d| was v7z 31.9/63.9/95.8; v7q 31.1/62.2/93.3; V7 0.6/1.2/1.8 at IR 1 / 2 / 3 instead of v7z 0.52/1.04/1.57; v7q 0.52/1.04/1.55; V7 0.51/1.02/1.52, every non-zero day became positive, and J_v7z and J_v7q showed the same promotion rate at IR 1, 2 and 3. Fixed (joint_world scales by the world's own SD, sd_d_w; d5b_plan has no default worlds any more). Every arm of every D5 entry was rerun once under new keys (kind variant, counted, note fix round); arms whose code path did not change reproduce run 2 exactly (Run history). Even with the right scale the proportional plant saturates (c >= 1) at IR 2 and 3 in all three pair worlds, so those rows describe a never-worse family, not the labelled IR (A1).
- **D-D5-19 The 143 loop rules are not among D5's worlds.** Section 19's preamble lists "the 143 loop rules where D6.2 can rebuild them" among the published series for the null worlds of D5 and D6. D5 does not use them: the rebuild is D6.2's (batch D6 ported goal_research/self_loop/scripts/e2_loop.py and rebuilt them at 1,000 USD), which did not exist when D5's worlds and decision worlds were fixed (both batches run after L), and D5's questions concern one family against its twin, for which the three candidate-minus-V7ns series are the direct analogues. Adding them after D5's results were read would be a new, post-hoc analysis, so it is not done here. Consequence: D5's real-series evidence rests on three series with 57-70% zero days; the loop rules' excess series (zero share 0.18 in D6.2) have a different structure that D5 does not cover.
- **D-D5-20 Null-construction sensitivity (fix round F1; post hoc, counted).** The round-2 verifier showed that the decision-world numbers depend on how the published series is made mean-zero (sign-preserving, chosen after run 1; run 1's active shift; section 19's literal constant demeaning) and that RESULTS_D5.md did not say so. The fix round adds the literal construction C (and C0, tails only) on the same bootstrap days, all arms rerun under it (worlds bsC_, JC_) and a two-sided tails table for P, A, C and C0, registered as one counted variant per entry (note: null-construction sensitivity; status ran, no pass or fail). It selects nothing and changes no registered verdict; the verdicts are reported per construction beside the verdict table, and D5.3's choice is marked for review. Section "Null-construction sensitivity".
- **D-D5-21 IR scale on the x side.** Single bootstrap worlds, the J_ x side and the lib.synthetic() worlds scale the planted IR by the raw published series' SD; the SD of the sign-preserving world differs from it by a factor v7z 1.0052, v7q 1.0043, V7 0.9966 (x), and the lib.synthetic() d by 1.005, so the planted IR there is within 0.6% of nominal. Not rerun (immaterial at Monte Carlo precision); only d in the published-pair joint worlds was materially wrong (D-D5-18).

## Addendum (written after run 2; corrected in the fix round)

Read together with the verdict table and the null-construction sensitivity. A1, A4 and A6 were corrected in the fix round (round-2 verifier); the others are run 2's text with the fix round's numbers where they changed.

- **A1 (corrected). The risk-rule rows of the published-pair joint worlds are informative at IR 0 and 1 only.** Run 2 put their degeneracy down to the sign-preserving construction alone; the round-2 verifier found the larger cause, bug F2 (D-D5-18): the IR on d was scaled by the raw d's SD, about 61x the world's for v7z and v7q, so c = mu / mean|d| was about 32-96 and every non-zero day became positive (hence J_v7z 0.418 at IR 1, 2 and 3 alike). With the fix, c = v7z 0.52/1.04/1.57; v7q 0.52/1.04/1.55; V7 0.51/1.02/1.52 at IR 1 / 2 / 3: the proportional plant still saturates whenever c >= 1, i.e. at IR 2 and 3 in all three worlds (no negative day of d is left), so those rows describe a never-worse family rather than an IR 2 or 3 shift and are not comparable with the IR labels elsewhere (even there the d test crosses in only 48-67% of runs, because d is sparse and heavy-tailed). The construction adds to it: d of v7z and v7q is nearly one-signed by mass (|mean d| / mean|d| 0.986), so the sign-preserving null shrinks its positive days by 98.6% and its SD falls to 1.6% of the raw SD. Fix-round rows, promoted within 730 days at IR 0 / 1 / 2 / 3 (return difference 0): J_v7z 0.013/0.074/0.259/0.343; J_v7q 0.013/0.073/0.259/0.367; J_V7 0.017/0.030/0.105/0.187. Informative risk-rule numbers remain those of the lib.synthetic() joint worlds (J_syn): promoted within 730 days 0.008, 0.009, 0.008 under the null, 0.435, 0.442, 0.425 at IR 2 and 0.554, 0.545, 0.515 at IR 3 (rho 0.3 / 0.6 / 0.9). The x side of the pair worlds is not affected.
- **A2. Open point for D5b (to settle before D5b runs and before any family's vault record is hashed).** Section 19 has D5b use "D5's null and planted worlds". For the d_t side of a real risk family none of the constructions D5 tried gives a clean null (sensitivity section): constant demeaning makes constant windows, run 1's shift makes artificial runs on dust days, and the sign-preserving rescaling is degenerate for a one-signed d and skews x. Candidates: a block sign-flip (exchangeability) null for the paired days, or D5's synthetic correlated worlds only; in any case the planted effect must be scaled by the world's own SD (F2) and a proportional plant must keep c < 1. Which one D5b uses is an owner or architect decision; if it departs from "D5's worlds", it should be written as an amendment. b_D5.d5b_plan no longer has default worlds.
- **A3. The return harm bound of 2.10 stops many families that are not harmful.** With the return difference at zero, the harm bound (a one-sided 95% upper bound read at every look, not alpha-spent) stops 0.083-0.106 of risk-family runs within 730 days in the J_syn worlds under the d-null and 0.091-0.168 when d_t carries a real effect (the families then run longer). In the published-pair worlds it is 0.031-0.057 at IR 0-1 (x side, sign-preserving). Its null rate depends on the construction: in the bootstrap x worlds it is 0.102 / 0.093 / 0.088 under P and 0.063 / 0.059 / 0.586 under C (v7z / v7q / V7). D5b's "probability of a false harm stop at a zero return difference" will be of this size.
- **A4 (corrected). Condition (ii) is close to a coin flip at a zero return difference.** The annualized SE of the mean return difference over 1-2 years is about 20 points or more, so the point estimate is at or above -1 point only about half the time. In the J_syn worlds at IR 2-3, 40-42% of the runs whose d_t test crosses are not promoted with the return difference at 0, and 44-46% at -1 point a year (because of (ii), the calendar floor, the harm bound or a kill; the causes are not decomposed here; as shares of all runs: 0.278-0.376 and 0.308-0.410; run 2 printed these shares of all runs as if they were shares of the crossing runs).
- **A5. The calendar floor's volatility condition rarely binds.** It bound in 1-3% of simulated runs; in market history 0.7% of 2014-2023 start days had no top-decile RV day within 196 days (7.9% of 2023 starts, none earlier). D-D5-7 (d) is corrected accordingly.
- **A6 (corrected). What the failed decision rules mean.** PREREG names no automatic switch for D5.1, D5.4 or D5.5, so 2.10 stays as written: GST, LD-OBF spending in information time, fixed-b HAC, with the t-based boundaries (tLD) as the form used. Evidence an amendment would rest on (owner or architect, before the first family's vault record is hashed, 2.10), each with its dependence on the null construction: (a) under the registered sign-preserving construction the fixed-b GST's upward false pass in the v7z and v7q worlds is 0.008 and 0.005 (0.035 for V7) and it fails the spending band; **this is construction-dependent and is not evidence that the test is conservative**: the same construction gives harm-direction (lower-tail) fixed-b sizes of 0.059 / 0.060 / 0.043 at 730 days, under section 19's literal demeaning the v7z fixed test has 0.049 upward without snapping (C0) and the GST 0.209 upward with snapping (C), oversized, mostly from early looks on near-constant windows (table S2), and run 1's shift gives a GST rate of 0.038 (table S2). Newey-West (lag 10) has more power than fixed-b in every world of table D5.4 (at 365 days, IR 1: 0.199 vs 0.101 in v7z; in iid 0.273 vs 0.235), at a size cost that also depends on the construction (table S2). Under P the size-adjusted mSPRT beats the GST at IR 2-3 in v7z and v7q (by 0.19-0.26 in v7z), and in the iid world at IR 3 the GST - size-adjusted mSPRT difference is -0.010 (SE 0.002), beyond two SE: it would fail D5.1's power condition if iid, a world that needs no construction, were a decision world. (b) In the V7 world under P the shipped mSPRT is invalid (false pass 0.148 within 730 days), as are iid-variance tests; under A and C see table S3. (c) In iid, t(3), GARCH and AR(0.2) worlds, which have no zero days and need no construction, the t-based LD-OBF boundaries are valid in size and spending.
- **A7. Why the V7 world is hard for every mean test.** V7 - V7ns has interest-only days: 77% of its non-zero days are positive, in runs of up to 75 days. The sign-preserving null keeps these runs (it also flips the sign of V7's skewness, S1); the literal construction snaps them to 0 as dust. iid-variance tests and the plug-in mSPRT over-reject there under P; HAC, weekly sums and fixed-b do not.
- **A8. D5.2's ban rests on one world and one construction.** The iid-variance false pass exceeds 5% only in the V7 world under P (GST 0.077, mSPRT 0.148), while Newey-West and weekly sums stay at or below 5% in all three published-series worlds. That meets the pre-registered rule; it is also met under run 1's construction but not under section 19's literal one (verdict caveat). In the v7z and v7q worlds iid variance is conservative upward under P, not liberal.

## Verification log

Round 2 (adversarial verifier, 2026-12-16): each issue and its outcome in the fix round.

Hand edits after the fix run (documentation only; no number was changed; b_D5_report.py was not edited after the run, so the code SHA-256 in Files is the one that ran): the verdict caveat gained the D5.2 and V7 harm-side sentences; the Reading gained the V7 harm-side bullet; the pair-world wording in the OC note, A1 and D-D5-18 now says what the saturated rows describe; the Run history's change of the pair rows is split into rates and days; D-D5-17 names the Run history section; D-D5-13 says the development check ran twice, not once; A8 and row 1 below name the per-construction verdict of D5.2. D5_choices.json's review key gained the matching D5.2 and harm-side notes.

| # | severity | issue | outcome |
|---|---|---|---|
| 1 | serious | The published-series decision worlds depend on the null construction, which was chosen after run 1's results had been read (D-D5-17) and departs from section 19; prop_demean's docstring and D-D5-2 claimed it keeps every structural feature (it doubles the skewness of x for v7z and v7q and flips V7's); the 'fixed-b very conservative' finding and A6(a) rested on it; D5.3's verdict flipped between constructions; no sensitivity analysis. | Fixed (disclosure; registered arms unchanged): section 'Null-construction sensitivity' with S1 moments, S2 two-sided sizes for P, A, C and C0, S3 decision-relevant numbers for A, C and P (C = section 19's literal construction, all arms rerun on the same bootstrap days as counted variants); verdicts per construction beside the verdict table (D5.3: A not met (wr), C not met (wr), P met (bet)); prop_demean docstring and D-D5-2 corrected; A6(a) and the run-2 'very conservative' reading restated as construction-dependent with the lower-tail (harm-side) sizes; D5.3's adoption of bet marked for owner or architect review before D5b and before any vault record is hashed (verdict caveat, D5_choices.json key review); D5.2's ban (met under P and A, not under C) flagged the same way; under A and C no harm e-process is valid in the V7 world, so their wr is 2.10's mechanical fallback, not evidence for WR (verdict caveat); D-D5-20. |
| 2 | minor | Bug: joint_world planted the IR on d with the raw d's SD instead of the world's (about 61x for v7z and v7q); A1's diagnosis incomplete; d5b_plan defaulted to these worlds. | Fixed: joint_world scales by sd_d_w (the world's own SD); every arm rerun as a counted variant (2.14); unchanged arms reproduce run 2 exactly (True); A1 corrected (the bug plus saturation whenever c >= 1, i.e. IR 2-3 in all three pair worlds); d5b_plan has no default worlds; D-D5-18. |
| 3 | minor | A4: "28-38% of crossing runs are not promoted" were shares of all runs. | Fixed: A4 now gives the share of crossing runs (computed from the fix-round rows) and labels the shares of all runs. |
| 4 | minor | The proportional plant reshapes the alternative; its strength (c) was not stated. | Fixed: c per world and IR in the D5.1 power table, beside the D5.4 table, in table S1 and in D-D5-2; the saturation at c >= 1 is stated. |
| 5 | minor | Section 19's 143 loop rules are not used by D5 and not mentioned. | Fixed: deviation D-D5-19 (not rebuilt by D5; the rebuild is D6.2's; adding them now would be post hoc). |
| 6 | minor (record) | Blinding slip D-D5-13, r* unchecked against the typeset equation (D-D5-6), aborted attempt counted (D-D5-16). | No change beyond what was disclosed; r* is still unchecked against the paper (arxiv.org is not an allowed host). D-D5-13 gains the fix round's development note. |
| 7 | none | Verification summary (hashes, slicing, verdict booleans, key numbers reproduce independently). | Nothing to fix. The fix run reproduces run 2 exactly for every unchanged arm, and the tails table's P rows reproduce the registered fixed-test numbers (max abs difference 0.0e+00). |

## Trial records (2.9)

out/trials.jsonl (written through trials.Trials as research_V0.06/r_v006.py::count_vault), every line of batch D5 (the aborted attempt, run 1, run 2 and the fix round):

| t | kind | family | name | status | key (first 16) | n | note |
|---|---|---|---|---|---|---|---|
| 2026-12-16 18:14:56 | test | deterministic | D5.1 methodology-H1: batch D5 (forward-test machinery A) | registered | 2f6b3c0a4c31f60f |  |  |
| 2026-12-16 18:14:56 | test | deterministic | D5.2 methodology-H2: batch D5 (forward-test machinery A) | registered | 6476e2306b82bce1 |  |  |
| 2026-12-16 18:14:56 | test | deterministic | D5.3 methodology-H3: batch D5 (forward-test machinery A) | registered | 33cb467c0cacbe5b |  |  |
| 2026-12-16 18:14:56 | test | deterministic | D5.4 methodology-H14V: batch D5 (forward-test machinery A) | registered | ed67237506a1a33c |  |  |
| 2026-12-16 18:14:56 | test | deterministic | D5.5 methodology-H15V: batch D5 (forward-test machinery A) | registered | 211d1a776245f6b8 |  |  |
| 2026-12-16 18:14:56 | test | deterministic | D5.6 methodology-H17V: batch D5 (forward-test machinery A) | registered | dfd2748983f6e214 |  |  |
| 2026-12-16 18:14:56 | test | deterministic | D5-OC methodology-H1, -H15V (2.10 power statement): batch D5 (forward-test machinery A) | registered | 0adf76b81e68389f |  |  |
| 2026-12-16 18:19:50 | test | deterministic | D5.1 methodology-H1: batch D5 (forward-test machinery A) | archived | 2f6b3c0a4c31f60f |  | aborted attempt: stopped by batch D5 after 2 of 19 worlds (iid, t3) to fix the boundary recursion (D-D5-16); no result printed or inspected; superseded by the r |
| 2026-12-16 18:19:50 | test | deterministic | D5.2 methodology-H2: batch D5 (forward-test machinery A) | archived | 6476e2306b82bce1 |  | aborted attempt: stopped by batch D5 after 2 of 19 worlds (iid, t3) to fix the boundary recursion (D-D5-16); no result printed or inspected; superseded by the r |
| 2026-12-16 18:19:50 | test | deterministic | D5.3 methodology-H3: batch D5 (forward-test machinery A) | archived | 33cb467c0cacbe5b |  | aborted attempt: stopped by batch D5 after 2 of 19 worlds (iid, t3) to fix the boundary recursion (D-D5-16); no result printed or inspected; superseded by the r |
| 2026-12-16 18:19:50 | test | deterministic | D5.4 methodology-H14V: batch D5 (forward-test machinery A) | archived | ed67237506a1a33c |  | aborted attempt: stopped by batch D5 after 2 of 19 worlds (iid, t3) to fix the boundary recursion (D-D5-16); no result printed or inspected; superseded by the r |
| 2026-12-16 18:19:50 | test | deterministic | D5.5 methodology-H15V: batch D5 (forward-test machinery A) | archived | 211d1a776245f6b8 |  | aborted attempt: stopped by batch D5 after 2 of 19 worlds (iid, t3) to fix the boundary recursion (D-D5-16); no result printed or inspected; superseded by the r |
| 2026-12-16 18:19:50 | test | deterministic | D5.6 methodology-H17V: batch D5 (forward-test machinery A) | archived | dfd2748983f6e214 |  | aborted attempt: stopped by batch D5 after 2 of 19 worlds (iid, t3) to fix the boundary recursion (D-D5-16); no result printed or inspected; superseded by the r |
| 2026-12-16 18:19:50 | test | deterministic | D5-OC methodology-H1, -H15V (2.10 power statement): batch D5 (forward-test machinery A) | archived | 0adf76b81e68389f |  | aborted attempt: stopped by batch D5 after 2 of 19 worlds (iid, t3) to fix the boundary recursion (D-D5-16); no result printed or inspected; superseded by the r |
| 2026-12-16 18:19:50 | test | deterministic | D5.1 methodology-H1: batch D5 (forward-test machinery A) | registered | eb9669f4f488d215 |  |  |
| 2026-12-16 18:19:50 | test | deterministic | D5.2 methodology-H2: batch D5 (forward-test machinery A) | registered | 19f4d36b6d67f1ca |  |  |
| 2026-12-16 18:19:50 | test | deterministic | D5.3 methodology-H3: batch D5 (forward-test machinery A) | registered | 353dc58f254bf947 |  |  |
| 2026-12-16 18:19:50 | test | deterministic | D5.4 methodology-H14V: batch D5 (forward-test machinery A) | registered | 0cb388f5c21b44a8 |  |  |
| 2026-12-16 18:19:50 | test | deterministic | D5.5 methodology-H15V: batch D5 (forward-test machinery A) | registered | 40bcc8173168bae0 |  |  |
| 2026-12-16 18:19:50 | test | deterministic | D5.6 methodology-H17V: batch D5 (forward-test machinery A) | registered | 3bce9c2ec5d89645 |  |  |
| 2026-12-16 18:19:50 | test | deterministic | D5-OC methodology-H1, -H15V (2.10 power statement): batch D5 (forward-test machinery A) | registered | 0eb2f9298857caf0 |  |  |
| 2026-12-16 18:28:37 | test | deterministic | D5.1 methodology-H1: batch D5 (forward-test machinery A) | ran | eb9669f4f488d215 | 10000 |  |
| 2026-12-16 18:28:37 | test | deterministic | D5.1 methodology-H1: batch D5 (forward-test machinery A) | failed | eb9669f4f488d215 | 10000 | {"decision": {"bs_v7z": {"size": true, "power": true}, "bs_v7q": {"size": true, "power": true}, "bs_V7": {"size": true, "power": false}}, "selected": null} |
| 2026-12-16 18:28:37 | test | deterministic | D5.2 methodology-H2: batch D5 (forward-test machinery A) | ran | 19f4d36b6d67f1ca | 10000 |  |
| 2026-12-16 18:28:37 | test | deterministic | D5.2 methodology-H2: batch D5 (forward-test machinery A) | passed | 19f4d36b6d67f1ca | 10000 | {"decision": {"fix365": {"iid_bad_in": [], "nw10_ok_all": true, "weekly_ok_all": true, "triggers": false}, "fix730": {"iid_bad_in": [], "nw10_ok_all": true, "we |
| 2026-12-16 18:28:37 | test | deterministic | D5.3 methodology-H3: batch D5 (forward-test machinery A) | ran | 353dc58f254bf947 | 10000 |  |
| 2026-12-16 18:28:37 | test | deterministic | D5.3 methodology-H3: batch D5 (forward-test machinery A) | failed | 353dc58f254bf947 | 10000 | {"decision": null, "selected": "wr"} |
| 2026-12-16 18:28:37 | test | deterministic | D5.4 methodology-H14V: batch D5 (forward-test machinery A) | ran | 0cb388f5c21b44a8 | 10000 |  |
| 2026-12-16 18:28:37 | test | deterministic | D5.4 methodology-H14V: batch D5 (forward-test machinery A) | failed | 0cb388f5c21b44a8 | 10000 | {"decision": {"bs_v7z": {"size": true, "power": false}, "bs_v7q": {"size": true, "power": false}, "bs_V7": {"size": true, "power": false}}, "selected": null} |
| 2026-12-16 18:28:37 | test | deterministic | D5.5 methodology-H15V: batch D5 (forward-test machinery A) | ran | 40bcc8173168bae0 | 10000 |  |
| 2026-12-16 18:28:37 | test | deterministic | D5.5 methodology-H15V: batch D5 (forward-test machinery A) | failed | 40bcc8173168bae0 | 10000 | {"decision": {"zLD": false, "tLD": false, "tLD56": false, "zCal": false}, "selected": "tLD"} |
| 2026-12-16 18:28:37 | test | deterministic | D5.6 methodology-H17V: batch D5 (forward-test machinery A) | ran | 3bce9c2ec5d89645 | 10000 |  |
| 2026-12-16 18:28:37 | test | deterministic | D5.6 methodology-H17V: batch D5 (forward-test machinery A) | failed | 3bce9c2ec5d89645 | 10000 | {"decision": {"365": false, "730": false}, "selected": null} |
| 2026-12-16 18:28:37 | test | deterministic | D5-OC methodology-H1, -H15V (2.10 power statement): batch D5 (forward-test machinery A) | ran | 0eb2f9298857caf0 | 10000 | operating characteristics of the 2.10 promotion rules; no decision rule |
| 2026-12-16 18:35:28 | variant | deterministic | D5.1 methodology-H1: batch D5 (forward-test machinery A) | registered | 913a88850f0692de |  | rerun after the world-construction bug fix D-D5-17 (2.14); run 1 kept in out/D5/run1 |
| 2026-12-16 18:35:28 | variant | deterministic | D5.2 methodology-H2: batch D5 (forward-test machinery A) | registered | ccc58b2b509afa55 |  | rerun after the world-construction bug fix D-D5-17 (2.14); run 1 kept in out/D5/run1 |
| 2026-12-16 18:35:28 | variant | deterministic | D5.3 methodology-H3: batch D5 (forward-test machinery A) | registered | cc9d1f78b55f4cd5 |  | rerun after the world-construction bug fix D-D5-17 (2.14); run 1 kept in out/D5/run1 |
| 2026-12-16 18:35:28 | variant | deterministic | D5.4 methodology-H14V: batch D5 (forward-test machinery A) | registered | 5dd8c45027948579 |  | rerun after the world-construction bug fix D-D5-17 (2.14); run 1 kept in out/D5/run1 |
| 2026-12-16 18:35:28 | variant | deterministic | D5.5 methodology-H15V: batch D5 (forward-test machinery A) | registered | 6f8f363ec1f80c2e |  | rerun after the world-construction bug fix D-D5-17 (2.14); run 1 kept in out/D5/run1 |
| 2026-12-16 18:35:28 | variant | deterministic | D5.6 methodology-H17V: batch D5 (forward-test machinery A) | registered | c8b54878afe67803 |  | rerun after the world-construction bug fix D-D5-17 (2.14); run 1 kept in out/D5/run1 |
| 2026-12-16 18:35:28 | variant | deterministic | D5-OC methodology-H1, -H15V (2.10 power statement): batch D5 (forward-test machinery A) | registered | ebba0e2e56b41eb1 |  | rerun after the world-construction bug fix D-D5-17 (2.14); run 1 kept in out/D5/run1 |
| 2026-12-16 18:44:20 | variant | deterministic | D5.1 methodology-H1: batch D5 (forward-test machinery A) | ran | 913a88850f0692de | 10000 |  |
| 2026-12-16 18:44:20 | variant | deterministic | D5.1 methodology-H1: batch D5 (forward-test machinery A) | failed | 913a88850f0692de | 10000 | {"decision": {"bs_v7z": {"size": true, "power": false}, "bs_v7q": {"size": true, "power": false}, "bs_V7": {"size": true, "power": true}}, "selected": null} |
| 2026-12-16 18:44:20 | variant | deterministic | D5.2 methodology-H2: batch D5 (forward-test machinery A) | ran | ccc58b2b509afa55 | 10000 |  |
| 2026-12-16 18:44:20 | variant | deterministic | D5.2 methodology-H2: batch D5 (forward-test machinery A) | passed | ccc58b2b509afa55 | 10000 | {"decision": {"fix365": {"iid_bad_in": [], "nw10_ok_all": true, "weekly_ok_all": true, "triggers": false}, "fix730": {"iid_bad_in": [], "nw10_ok_all": true, "we |
| 2026-12-16 18:44:20 | variant | deterministic | D5.3 methodology-H3: batch D5 (forward-test machinery A) | ran | cc9d1f78b55f4cd5 | 10000 |  |
| 2026-12-16 18:44:20 | variant | deterministic | D5.3 methodology-H3: batch D5 (forward-test machinery A) | passed | cc9d1f78b55f4cd5 | 10000 | {"decision": null, "selected": "bet"} |
| 2026-12-16 18:44:20 | variant | deterministic | D5.4 methodology-H14V: batch D5 (forward-test machinery A) | ran | 5dd8c45027948579 | 10000 |  |
| 2026-12-16 18:44:20 | variant | deterministic | D5.4 methodology-H14V: batch D5 (forward-test machinery A) | failed | 5dd8c45027948579 | 10000 | {"decision": {"bs_v7z": {"size": true, "power": false}, "bs_v7q": {"size": true, "power": false}, "bs_V7": {"size": true, "power": false}}, "selected": null} |
| 2026-12-16 18:44:20 | variant | deterministic | D5.5 methodology-H15V: batch D5 (forward-test machinery A) | ran | 6f8f363ec1f80c2e | 10000 |  |
| 2026-12-16 18:44:20 | variant | deterministic | D5.5 methodology-H15V: batch D5 (forward-test machinery A) | failed | 6f8f363ec1f80c2e | 10000 | {"decision": {"zLD": false, "tLD": false, "tLD56": false, "zCal": false}, "selected": "tLD"} |
| 2026-12-16 18:44:20 | variant | deterministic | D5.6 methodology-H17V: batch D5 (forward-test machinery A) | ran | c8b54878afe67803 | 10000 |  |
| 2026-12-16 18:44:20 | variant | deterministic | D5.6 methodology-H17V: batch D5 (forward-test machinery A) | failed | c8b54878afe67803 | 10000 | {"decision": {"365": false, "730": false}, "selected": null} |
| 2026-12-16 18:44:20 | variant | deterministic | D5-OC methodology-H1, -H15V (2.10 power statement): batch D5 (forward-test machinery A) | ran | ebba0e2e56b41eb1 | 10000 | operating characteristics of the 2.10 promotion rules; no decision rule |
| 2026-12-16 20:18:38 | variant | deterministic | D5.1 methodology-H1: batch D5 (forward-test machinery A) | registered | bb8c5c3ba1862ceb |  | fix round (verification round 2): every arm rerun after the joint-world planting-scale bug fix F2 (D-D5-18, 2.14); D5.1-D5.6 code paths unchanged; run 2 kept in |
| 2026-12-16 20:18:38 | variant | deterministic | D5.1 methodology-H1: batch D5 (forward-test machinery A), null-construction sensitivity | registered | fbc5ee16d61383da |  | null-construction sensitivity (fix round F1, D-D5-20): post hoc, reported only, selects nothing; section 19 literal construction (constant demeaning after snapp |
| 2026-12-16 20:18:38 | variant | deterministic | D5.2 methodology-H2: batch D5 (forward-test machinery A) | registered | 40d33acf06731518 |  | fix round (verification round 2): every arm rerun after the joint-world planting-scale bug fix F2 (D-D5-18, 2.14); D5.1-D5.6 code paths unchanged; run 2 kept in |
| 2026-12-16 20:18:38 | variant | deterministic | D5.2 methodology-H2: batch D5 (forward-test machinery A), null-construction sensitivity | registered | 68a617e4ddfa5046 |  | null-construction sensitivity (fix round F1, D-D5-20): post hoc, reported only, selects nothing; section 19 literal construction (constant demeaning after snapp |
| 2026-12-16 20:18:38 | variant | deterministic | D5.3 methodology-H3: batch D5 (forward-test machinery A) | registered | ecbd567b493f2f4c |  | fix round (verification round 2): every arm rerun after the joint-world planting-scale bug fix F2 (D-D5-18, 2.14); D5.1-D5.6 code paths unchanged; run 2 kept in |
| 2026-12-16 20:18:38 | variant | deterministic | D5.3 methodology-H3: batch D5 (forward-test machinery A), null-construction sensitivity | registered | 30fa3703ab477ff8 |  | null-construction sensitivity (fix round F1, D-D5-20): post hoc, reported only, selects nothing; section 19 literal construction (constant demeaning after snapp |
| 2026-12-16 20:18:38 | variant | deterministic | D5.4 methodology-H14V: batch D5 (forward-test machinery A) | registered | 9cb2c82d9c9a2e50 |  | fix round (verification round 2): every arm rerun after the joint-world planting-scale bug fix F2 (D-D5-18, 2.14); D5.1-D5.6 code paths unchanged; run 2 kept in |
| 2026-12-16 20:18:38 | variant | deterministic | D5.4 methodology-H14V: batch D5 (forward-test machinery A), null-construction sensitivity | registered | af2e407d4099312e |  | null-construction sensitivity (fix round F1, D-D5-20): post hoc, reported only, selects nothing; section 19 literal construction (constant demeaning after snapp |
| 2026-12-16 20:18:38 | variant | deterministic | D5.5 methodology-H15V: batch D5 (forward-test machinery A) | registered | 1f4c63c9251f58e0 |  | fix round (verification round 2): every arm rerun after the joint-world planting-scale bug fix F2 (D-D5-18, 2.14); D5.1-D5.6 code paths unchanged; run 2 kept in |
| 2026-12-16 20:18:38 | variant | deterministic | D5.5 methodology-H15V: batch D5 (forward-test machinery A), null-construction sensitivity | registered | 2cd86b651b271d31 |  | null-construction sensitivity (fix round F1, D-D5-20): post hoc, reported only, selects nothing; section 19 literal construction (constant demeaning after snapp |
| 2026-12-16 20:18:38 | variant | deterministic | D5.6 methodology-H17V: batch D5 (forward-test machinery A) | registered | c57287d79c31bbce |  | fix round (verification round 2): every arm rerun after the joint-world planting-scale bug fix F2 (D-D5-18, 2.14); D5.1-D5.6 code paths unchanged; run 2 kept in |
| 2026-12-16 20:18:38 | variant | deterministic | D5.6 methodology-H17V: batch D5 (forward-test machinery A), null-construction sensitivity | registered | e022801e8a3de642 |  | null-construction sensitivity (fix round F1, D-D5-20): post hoc, reported only, selects nothing; section 19 literal construction (constant demeaning after snapp |
| 2026-12-16 20:18:38 | variant | deterministic | D5-OC methodology-H1, -H15V (2.10 power statement): batch D5 (forward-test machinery A) | registered | 66a9f8bcdeb31a0d |  | fix round (verification round 2): every arm rerun after the joint-world planting-scale bug fix F2 (D-D5-18, 2.14); D5.1-D5.6 code paths unchanged; run 2 kept in |
| 2026-12-16 20:18:38 | variant | deterministic | D5-OC methodology-H1, -H15V (2.10 power statement): batch D5 (forward-test machinery A), null-c | registered | be9cc39d088d9add |  | null-construction sensitivity (fix round F1, D-D5-20): post hoc, reported only, selects nothing; section 19 literal construction (constant demeaning after snapp |
| 2026-12-16 20:31:05 | variant | deterministic | D5.1 methodology-H1: batch D5 (forward-test machinery A) | ran | bb8c5c3ba1862ceb | 10000 |  |
| 2026-12-16 20:31:05 | variant | deterministic | D5.1 methodology-H1: batch D5 (forward-test machinery A) | failed | bb8c5c3ba1862ceb | 10000 | {"decision": {"bs_v7z": {"size": true, "power": false}, "bs_v7q": {"size": true, "power": false}, "bs_V7": {"size": true, "power": true}}, "selected": null} |
| 2026-12-16 20:31:05 | variant | deterministic | D5.2 methodology-H2: batch D5 (forward-test machinery A) | ran | 40d33acf06731518 | 10000 |  |
| 2026-12-16 20:31:05 | variant | deterministic | D5.2 methodology-H2: batch D5 (forward-test machinery A) | passed | 40d33acf06731518 | 10000 | {"decision": {"fix365": {"iid_bad_in": [], "nw10_ok_all": true, "weekly_ok_all": true, "triggers": false}, "fix730": {"iid_bad_in": [], "nw10_ok_all": true, "we |
| 2026-12-16 20:31:05 | variant | deterministic | D5.3 methodology-H3: batch D5 (forward-test machinery A) | ran | ecbd567b493f2f4c | 10000 |  |
| 2026-12-16 20:31:05 | variant | deterministic | D5.3 methodology-H3: batch D5 (forward-test machinery A) | passed | ecbd567b493f2f4c | 10000 | {"decision": null, "selected": "bet"} |
| 2026-12-16 20:31:05 | variant | deterministic | D5.4 methodology-H14V: batch D5 (forward-test machinery A) | ran | 9cb2c82d9c9a2e50 | 10000 |  |
| 2026-12-16 20:31:05 | variant | deterministic | D5.4 methodology-H14V: batch D5 (forward-test machinery A) | failed | 9cb2c82d9c9a2e50 | 10000 | {"decision": {"bs_v7z": {"size": true, "power": false}, "bs_v7q": {"size": true, "power": false}, "bs_V7": {"size": true, "power": false}}, "selected": null} |
| 2026-12-16 20:31:05 | variant | deterministic | D5.5 methodology-H15V: batch D5 (forward-test machinery A) | ran | 1f4c63c9251f58e0 | 10000 |  |
| 2026-12-16 20:31:05 | variant | deterministic | D5.5 methodology-H15V: batch D5 (forward-test machinery A) | failed | 1f4c63c9251f58e0 | 10000 | {"decision": {"zLD": false, "tLD": false, "tLD56": false, "zCal": false}, "selected": "tLD"} |
| 2026-12-16 20:31:05 | variant | deterministic | D5.6 methodology-H17V: batch D5 (forward-test machinery A) | ran | c57287d79c31bbce | 10000 |  |
| 2026-12-16 20:31:05 | variant | deterministic | D5.6 methodology-H17V: batch D5 (forward-test machinery A) | failed | c57287d79c31bbce | 10000 | {"decision": {"365": false, "730": false}, "selected": null} |
| 2026-12-16 20:31:05 | variant | deterministic | D5-OC methodology-H1, -H15V (2.10 power statement): batch D5 (forward-test machinery A) | ran | 66a9f8bcdeb31a0d | 10000 | operating characteristics of the 2.10 promotion rules (fix round, F2 fixed); no decision rule |
| 2026-12-16 20:31:05 | variant | deterministic | D5.1 methodology-H1: batch D5 (forward-test machinery A), null-construction sensitivity | ran | fbc5ee16d61383da | 10000 | sensitivity only, selects nothing; under the literal construction C: {"rule_met": false, "selected": null} |
| 2026-12-16 20:31:05 | variant | deterministic | D5.2 methodology-H2: batch D5 (forward-test machinery A), null-construction sensitivity | ran | 68a617e4ddfa5046 | 10000 | sensitivity only, selects nothing; under the literal construction C: {"rule_met": false, "selected": null} |
| 2026-12-16 20:31:05 | variant | deterministic | D5.3 methodology-H3: batch D5 (forward-test machinery A), null-construction sensitivity | ran | 30fa3703ab477ff8 | 10000 | sensitivity only, selects nothing; under the literal construction C: {"rule_met": false, "selected": "wr"} |
| 2026-12-16 20:31:05 | variant | deterministic | D5.4 methodology-H14V: batch D5 (forward-test machinery A), null-construction sensitivity | ran | af2e407d4099312e | 10000 | sensitivity only, selects nothing; under the literal construction C: {"rule_met": false, "selected": null} |
| 2026-12-16 20:31:05 | variant | deterministic | D5.5 methodology-H15V: batch D5 (forward-test machinery A), null-construction sensitivity | ran | 2cd86b651b271d31 | 10000 | sensitivity only, selects nothing; under the literal construction C: {"rule_met": false, "selected": "tLD"} |
| 2026-12-16 20:31:05 | variant | deterministic | D5.6 methodology-H17V: batch D5 (forward-test machinery A), null-construction sensitivity | ran | e022801e8a3de642 | 10000 | sensitivity only, selects nothing; under the literal construction C: {"rule_met": false, "selected": null} |
| 2026-12-16 20:31:05 | variant | deterministic | D5-OC methodology-H1, -H15V (2.10 power statement): batch D5 (forward-test machinery A), null-c | ran | be9cc39d088d9add | 10000 | sensitivity only, selects nothing; OC rows under the literal construction C (JC_ worlds) |

Counted in family `deterministic`: 35 trials (distinct keys), 7 per attempt (one per D5 entry D5.1-D5.6 and one for the 2.10 operating characteristics, D5-OC): the aborted attempt (archived, D-D5-16), run 1 (superseded, D-D5-17), run 2 (kind variant, note rerun), the fix-round rerun after bug F2 (kind variant, D-D5-18) and the fix-round null-construction sensitivity (kind variant, status ran only, D-D5-20). No vault_open (S3 is not read). D5b registers one trial per family when it runs (not now).

## Files

- research_V0.11/b_D5.py (worlds, statistics, boundaries, e-processes, registration; the fix round: `python3 b_D5.py fix`; d5b_plan stub), research_V0.11/b_D5_report.py (summaries, decision rules, this file)
- out/D5/D5.json (every number above and per-look detail; key fix_round: the construction sensitivity, the tails table, the reproduction check), out/D5/D5_choices.json (the methods D5b and the vault specs use, with the review flags), out/D5/RESULTS_D5.md
- out/D5/run1/ (run 1) and out/D5/run2/ (run 2, with its code in run2/code/: b_D5.py f444d1b34b8d67b8, b_D5_report.py 3bd262e0e803778c), both kept unchanged
- cache/D5_snapshot/seqtest.py and seqtest.sha256 (read-only copy of app/seqtest.py; not committed, like cache/)
- code SHA-256 at the fix run: {"b_D5.py": "a5af01dff10d24dc8d637ea164361185db479dff52e783340d4d41cb4b9ce101", "b_D5_report.py": "1b5ec3349452bc6be0e2c1e5e74f13973c3b350c63f566599898bf9a3cd6e570", "lib.py": "1bd103fe755d5289a70a0889a2b893557fdc2e7c64e3e4ee7ecb148cc4099c0c", "lib_stats.py": "369b25b704717cecf093289f4e71683525703b6bb14ad3e6e861cb8ddf498ada", "lib_engine.py": "0c0075eeccf5629afd56262e6ccae158b75a3df4f2ed2025a79f2c156c0e9b2a", "seqtest.py": "0c2643016a6c4ebe460429774ab53178ae63b41cd9982ed4a93b7359ef18e062"}
