# RESULTS_D1: batch D1, deposit policy (research_V0.11)

PREREG.md SHA-256 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab (checked before and after the run and both fix rounds: unchanged). Code: b_D1.py (run), b_D1_fix1.py (fix round 1, D1.3 rerun), b_D1_fix2.py (fix round 2: D1.2 ratio-path rerun, complete cross-family Holm, trial-filter count; see Verification log), b_D1_report.py (this file). lib*.py not edited. Runtime 11.5 min (fix round 1: 5 s; fix round 2: 127 s), one process.

Section 15 of PREREG (D1.1-D1.4), deterministic entries (family `deterministic`, 2.9), on the full frozen engine with the BID track through the engine's deposit hook (section 14): V7ns = short 0, no interest, range bid on, cex0 (0% fees + 2 bp), price-dependent minimum at 85 and 250 USD, fixed 10 USD at 1,000 USD (2.6). Every arm and benchmark run is cut at its window end (by 2025-12-08). No S3 value was read or printed: the three neutral equivalence checks, the engine set-up and the input series span the full store, but every comparison is cut at the window end (D-D1-12), so no vault_open is owed (2.9). Consequences are owner proposals only (2.12); nothing live changes.

## Verdict

| arm | what | verdict (PREREG rule) | key numbers |
|---|---|---|---|
| D1.1-b | (b) DCA over 4 weeks | failed (a) stays | wins 0.0% / 10.6%; p10 ratio 0.9656; median ratio 0.9819; Holm p 1.0000 |
| D1.1-c20 | (c) dip 20% below the 52-week high | failed (a) stays | wins 0.0% / 0.0%; p10 ratio 0.8476; median ratio 0.9534; Holm p 1.0000 |
| D1.1-c40 | (c) dip 40% below the 52-week high | failed (a) stays | wins 0.0% / 0.0%; p10 ratio 0.4365; median ratio 0.7802; Holm p 1.0000 |
| D1.1-c'5-10 | (c') 5% below the 30-day high or day 10 | failed (a) stays | wins 14.6% / 17.0%; p10 ratio 0.9729; median ratio 0.9926; Holm p 1.0000 |
| D1.1-c'5-20 | (c') 5% below the 30-day high or day 20 | failed (a) stays | wins 8.3% / 23.4%; p10 ratio 0.9710; median ratio 0.9888; Holm p 1.0000 |
| D1.1-c'10-10 | (c') 10% below the 30-day high or day 10 | failed (a) stays | wins 18.8% / 8.5%; p10 ratio 0.9025; median ratio 0.9921; Holm p 1.0000 |
| D1.1-c'10-20 | (c') 10% below the 30-day high or day 20 | failed (a) stays | wins 8.3% / 0.0%; p10 ratio 0.9016; median ratio 0.9831; Holm p 1.0000 |
| D1.1-c'15-10 | (c') 15% below the 30-day high or day 10 | failed (a) stays | wins 29.2% / 10.6%; p10 ratio 0.9027; median ratio 0.9945; Holm p 1.0000 |
| D1.1-c'15-20 | (c') 15% below the 30-day high or day 20 | failed (a) stays | wins 6.2% / 2.1%; p10 ratio 0.8981; median ratio 0.9849; Holm p 1.0000 |
| D1.1-d | (d) value averaging (g = 25%/yr) | failed (a) stays | wins 0.0% / 0.0%; p10 ratio 0.6995; median ratio 0.7951; Holm p 1.0000 |
| D1.1-e | (e) sigma-tranching | failed (a) stays | wins 2.1% / 23.4%; p10 ratio 0.9900; median ratio 0.9971; Holm p 1.0000 |
| D1.2-lump | 1,000 USD lump vs 12-month DCA: keep lump? | failed (keep-lump rule not met) | lump wins 72.9% / 64.6%; p10 lump/DCA 0.822; median 1.227 |
| D1.2-cond | conditional DCA (start 20-70% below the ATH) | failed (lump stays) | in-bucket C > lump 45.8% / 40.0% (n 24 / 35); p10 C/lump 0.562 |
| D1.3-absorb | deposit-funded drift absorption | failed (band rule stays) | 85+25: core sells -30.1%, TW 0.89%, TE +0.10 pts; 250+25: core sells -29.9%, TW 0.71%, TE +0.11 pts; 1000+50: core sells -31.5%, TW 1.11%, TE +0.10 pts |
| D1.4-glide | deposit-aware glide dial vs fixed 0.75 | passed (reported to the owner as an option) | 10 USD/mo: median 3,872 vs 2,839, p10 2,088 vs 1,849; 25 USD/mo: median 7,894 vs 5,891, p10 4,161 vs 3,723; 50 USD/mo: median 14,814 vs 10,759, p10 7,549 vs 6,691 |

- **D1.1:** 0 of 11 policy cells meet the within-entry rule; every cell fails, so the live deposit rule stays "invest at once at the target" (policy (a)).
- **D1.2:** keep-lump rule NOT met (wins >= 65% in both halves: no; p10 >= 0.80: yes); conditional arm does not replace lump.
- **D1.3:** not met at all three sizes, so failed (the source note's test, D-D1-13; per size below). The fix-round rerun reproduces every registered D1.3 number exactly; the 1,000 + 50 USD price-dependent-minimum variant gives the same path as the fixed lot (decides nothing).
- **D1.4:** glide vs fixed 0.75 met at all three deposit levels (per level below).
- Every consequence is an owner proposal at most (2.12). D1.1 and D1.2 are in-sample screens on overlapping 4-year and 2-year windows (L1 in 2.4).

## Engine checks (implementation, before any arm)

The D1 engine (a source transformation of lib_engine's hooked engine with three switches: value-averaging reserve, glide dial, drift absorption; and the run cut at the window end) was checked inside the registered run before any arm ran:

| check | max abs difference of the daily value (USD) | ledger rows equal |
|---|---|---|
| switches off vs lib_engine.run, 85 + 25 USD, 2014-01-01..2025-12-08 | 0.0 | yes |
| switches off vs lib_engine.run, 85 + 25 USD, 2018-03-01..2022-02-28 | 0.0 | yes |
| switches off vs lib_engine.run, 1,000 USD, no deposits, 2016-05-01..2018-04-30 | 0.0 | yes |
| value averaging with an infinite target = invest at once | 0.0 |  |
| glide with H = 0 = the fixed 0.75 dial hook | 0.0 |  |
| glide with H = infinity = V7ns | 0.0 |  |
| drift rule off = V7ns | 0.0 |  |

All checks: pass. Sigma-hat switch date (2.5): 2017-12-31.

## D1.1 deposits_custody_tax-H1: deposit-deployment horse race

Merged: tricks_lore-H5, out_of_box-H2, out_of_box-H3, volatility_regimes-H10. 95 four-year windows (starts 2014-01 .. 2021-11; the last ends 2025-10-31), 85 USD account at the start (invested by V7ns in every policy) and 47 deposits of 25 USD at the following month starts; cash not yet released waits outside the engine at 0% and counts at face value. Benchmark (a): each deposit invested at once at the V7ns target (the engine's band and minimum decide the order). Ratio = TW(policy) / TW(a) per window; halves = starts 2014-01..2017-12 (48) and 2018-01..2021-11 (47); p = one-sided stationary bootstrap over start months of the mean log ratio (Politis-White block, floor 10; 5,000 draws; seed 20261317); Holm over the 11 cells.

| cell | wins H1 | wins H2 | wins all | p10 ratio | median | min | max | mean log | boot t | block | p | Holm p | conds (wins/p10/Holm) | met |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| b | 0.0% | 10.6% | 5.3% | 0.9656 | 0.9819 | 0.894 | 1.051 | -0.0182 | -4.77 | 10.0 | 1.0000 | 1.0000 | nnn | no |
| c20 | 0.0% | 0.0% | 0.0% | 0.8476 | 0.9534 | 0.800 | 0.996 | -0.0811 | -3.53 | 13.1 | 1.0000 | 1.0000 | nnn | no |
| c40 | 0.0% | 0.0% | 0.0% | 0.4365 | 0.7802 | 0.323 | 0.922 | -0.3673 | -3.76 | 13.2 | 1.0000 | 1.0000 | nnn | no |
| c'5-10 | 14.6% | 17.0% | 15.8% | 0.9729 | 0.9926 | 0.897 | 1.004 | -0.0144 | -2.91 | 10.0 | 0.9984 | 1.0000 | nnn | no |
| c'5-20 | 8.3% | 23.4% | 15.8% | 0.9710 | 0.9888 | 0.897 | 1.005 | -0.0154 | -2.95 | 10.0 | 0.9980 | 1.0000 | nnn | no |
| c'10-10 | 18.8% | 8.5% | 13.7% | 0.9025 | 0.9921 | 0.887 | 1.005 | -0.0262 | -2.44 | 12.4 | 0.9908 | 1.0000 | nnn | no |
| c'10-20 | 8.3% | 0.0% | 4.2% | 0.9016 | 0.9831 | 0.888 | 1.002 | -0.0292 | -2.96 | 12.3 | 0.9988 | 1.0000 | nnn | no |
| c'15-10 | 29.2% | 10.6% | 20.0% | 0.9027 | 0.9945 | 0.883 | 1.005 | -0.0252 | -2.27 | 12.3 | 0.9854 | 1.0000 | nnn | no |
| c'15-20 | 6.2% | 2.1% | 4.2% | 0.8981 | 0.9849 | 0.877 | 1.001 | -0.0299 | -2.77 | 12.3 | 0.9972 | 1.0000 | nnn | no |
| d | 0.0% | 0.0% | 0.0% | 0.6995 | 0.7951 | 0.550 | 0.962 | -0.2350 | -8.62 | 10.0 | 1.0000 | 1.0000 | nnn | no |
| e | 2.1% | 23.4% | 12.6% | 0.9900 | 0.9971 | 0.911 | 1.050 | -0.0081 | -1.84 | 10.0 | 0.9502 | 1.0000 | nYn | no |

Conditions: wins >= 60% in both halves; p10 ratio >= 0.98; Holm p < 0.05. All three are needed.

**Descriptive metrics** (medians across the 95 windows; price-dependent minimum):

| policy | median TW (USD) | median TWR | median unit-NAV MaxDD | worst MaxDD | median BTC held | median cash outside at end | core orders / yr | median BTC ratio vs (a) | median TWR diff (pts) | median MaxDD diff (pts) |
|---|---|---|---|---|---|---|---|---|---|---|
| a | 7,923 | 107.6% | -56.3% | -65.5% | 0.14777 | 0 | 31.4 | 1 | 0 | 0 |
| b | 7,791 | 104.4% | -56.2% | -65.5% | 0.14586 | 0 | 31.2 | 0.980 | -1.58 | 0.29 |
| c20 | 7,008 | 100.0% | -56.3% | -65.5% | 0.13129 | 0 | 30.3 | 0.949 | -4.87 | 0.03 |
| c40 | 5,809 | 78.7% | -55.3% | -64.7% | 0.11869 | 50 | 28.7 | 0.690 | -18.28 | 2.33 |
| c'5-10 | 7,822 | 105.5% | -56.2% | -65.5% | 0.14703 | 0 | 31.5 | 0.993 | -0.92 | 0.00 |
| c'5-20 | 7,812 | 103.8% | -56.2% | -65.5% | 0.14733 | 0 | 31.6 | 0.989 | -0.95 | 0.00 |
| c'10-10 | 7,759 | 104.9% | -56.2% | -65.8% | 0.14609 | 0 | 31.8 | 0.992 | -1.02 | -0.00 |
| c'10-20 | 7,715 | 101.7% | -56.2% | -65.7% | 0.14452 | 0 | 31.8 | 0.983 | -1.39 | 0.01 |
| c'15-10 | 7,782 | 104.8% | -56.2% | -65.8% | 0.14543 | 0 | 31.6 | 0.995 | -0.87 | 0.00 |
| c'15-20 | 7,733 | 101.9% | -56.2% | -65.7% | 0.14430 | 0 | 31.5 | 0.985 | -1.55 | 0.06 |
| d | 6,455 | 93.1% | -53.9% | -65.2% | 0.09989 | 774 | 29.1 | 0.673 | -13.85 | 3.29 |
| e | 7,867 | 106.8% | -56.3% | -65.8% | 0.14663 | 0 | 31.3 | 0.997 | -0.33 | -0.01 |
| d-g0 | 6,014 | 88.0% | -52.8% | -65.1% | 0.08231 | 875 | 28.5 | 0.582 | -20.37 | 5.38 |

**Fixed 10 USD minimum (2.6 variant; decides nothing):**

| cell | wins H1 | wins H2 | p10 ratio | median ratio |
|---|---|---|---|---|
| b | 0.0% | 10.6% | 0.9654 | 0.9819 |
| c20 | 0.0% | 0.0% | 0.8476 | 0.9534 |
| c40 | 0.0% | 0.0% | 0.4365 | 0.7805 |
| c'5-10 | 14.6% | 17.0% | 0.9729 | 0.9926 |
| c'5-20 | 8.3% | 23.4% | 0.9710 | 0.9888 |
| c'10-10 | 18.8% | 8.5% | 0.9025 | 0.9918 |
| c'10-20 | 8.3% | 0.0% | 0.9016 | 0.9831 |
| c'15-10 | 29.2% | 8.5% | 0.9027 | 0.9945 |
| c'15-20 | 6.2% | 2.1% | 0.8981 | 0.9849 |
| d | 0.0% | 0.0% | 0.6995 | 0.7951 |
| e | 2.1% | 23.4% | 0.9900 | 0.9971 |
| d-g0 | 0.0% | 0.0% | 0.6128 | 0.7044 |

**Value averaging sensitivity (g = 0, the target rising by the deposit only; registered as a counted variant, decides nothing):** wins 0.0% / 0.0%, p10 ratio 0.6128, median ratio 0.7044, mean log ratio -0.3562.

**Cross-family Holm on proposals (2.8 (i)), complete (fix round 2, D-D1-18).** Proposal list after L.11: B7.5-1h, B7.5-4h, D1.1's 11 cells, D11.4's 5 arms (18). At the registered run D11.4 had not run, so the run gave bounds: Holm over the 13 arms with a known p (lower) and Bonferroni over 18 (upper). D11 has since run; fix round 2 reads the complete list from out/D11/D11.json (SHA-256 b0a8faea86b9423b...), checks that its D1.1 and B7.5 p-values equal this batch's (max abs difference 0 and 0) and recomputes the Holm step-down over the 18 (max abs difference from D11's 0). Met at 5%: none. B7.5 own p (largest F-DIST Holm p over S1, S2): B7.5-1h 0.1502, B7.5-4h 0.0224; D11.4 own p: D11.4-a 1.0000, D11.4-c 1.0000, D11.4-d 1.0000, D11.4-e2 1.0000, D11.4-e5 1.0000.

| cell | own p (within-entry Holm) | Holm over the 18 (complete) | registered lower bound | registered upper bound | cross-family status |
|---|---|---|---|---|---|
| D1.1-b | 1.0000 | 1.0000 | 1.0000 | 1.0000 | not met |
| D1.1-c20 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | not met |
| D1.1-c40 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | not met |
| D1.1-c'5-10 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | not met |
| D1.1-c'5-20 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | not met |
| D1.1-c'10-10 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | not met |
| D1.1-c'10-20 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | not met |
| D1.1-c'15-10 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | not met |
| D1.1-c'15-20 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | not met |
| D1.1-d | 1.0000 | 1.0000 | 1.0000 | 1.0000 | not met |
| D1.1-e | 1.0000 | 1.0000 | 1.0000 | 1.0000 | not met |

Turnover rule (2.6): no cell passed within the entry, so no cex25 rerun was needed.

**Comparison with the earlier result.** gap_verify Q6 found (a) ahead of DCA4 in 95.4% of 108 windows (2014-01..2022-12 starts; median DCA4/immediate 0.983). Here (b) beats (a) in 5.3% of 95 windows (so (a) is ahead in 94.7%), median ratio 0.9819, p10 0.9656 (different start range, the price-dependent minimum, and the windows end by 2025-10-31).

## D1.2 deposits_custody_tax-H2: a large one-off deposit

1,000 USD into the V7ns target at once (lump) vs 12 parts of 83.33 USD at S and the next 11 month starts (DCA12; the rest waits as cash at 0%); 96 starts 2014-01 .. 2021-12; terminal day S + 24 months - 1 day (12 months after the DCA period). Halves 2014-01..2017-12 and 2018-01..2021-12 (48 each). Primary: fixed 10 USD minimum (2.6 default at 1,000 USD); price-dependent minimum beside. Bootstrap: stationary over start months, Politis-White block floor 10, 5,000 draws, seed 20261318.

| minimum | lump wins H1 | H2 | all | p10 lump/DCA | median | min | max | median MaxDD lump | median MaxDD DCA12 | keep-lump rule met |
|---|---|---|---|---|---|---|---|---|---|---|
| fixed10 | 72.9% | 64.6% | 68.8% | 0.822 | 1.227 | 0.731 | 2.881 | -47.8% | -36.5% | no |
| price | 72.9% | 64.6% | 68.8% | 0.822 | 1.227 | 0.731 | 2.881 | -47.8% | -36.5% | no |

Bootstrap 90% CIs (fixed minimum): win share all 0.688 [0.531, 0.844] (block 10.0); H1 [0.458, 0.979]; H2 [0.458, 0.812]; p10 ratio 0.822 [0.766, 0.914] (block 10.0). The rule reads the point values.

By the start's drawdown from the all-time high (descriptive; fixed minimum):

| start drawdown | n | lump wins |
|---|---|---|
| <20% | 19 | 84.2% |
| 20-50% | 27 | 59.3% |
| 50-70% | 32 | 56.2% |
| >=70% | 18 | 88.9% |

**Conditional arm** (DCA12 when the start is 20-70% below the ATH at S - 1, lump otherwise): in-bucket starts 24 (H1) and 35 (H2); C beats lump in 45.8% / 40.0% of them (bar 65% in each half); p10 of C/lump in the bucket 0.562 (bar 0.80); median 0.949. Rule not met. Reference reading against DCA12 (degenerate, decides nothing): wins 45.8% / 20.8%, p10 1.000.
 Bootstrap 90% CI of C's in-bucket win share vs lump [0.237, 0.593], of the p10 [0.502, 0.750].

Price-dependent minimum: conditional arm wins 45.8% / 40.0%, p10 0.562, rule not met.

Earlier result (gap_verify Q6, 108 starts 2014-01..2022-12, 12-month horizon): lump wins 72.2%, median 1.192, p10 0.830.

**Post-DCA horizon (fix round 2, D-D1-19; counted rerun D1.2-lump-fix2, descriptive, decides nothing).** The rerun reproduces the registered terminal values (max abs difference 3.6e-12 USD) and every registered D1.2 statistic and decision (max abs difference 0; decisions equal: yes). Once the DCA period ends, both accounts follow the same V7ns target fraction and the engine scales with the account, so the lump/DCA12 ratio barely moves: from S + 12 months - 1 day to the terminal day its largest relative change is below 1e-9 in 85 of 96 starts and at most 0.28% in the other 11 (after the DCA period the two ledgers have the same order times, tracks and sides in 93 of 96 starts; in the deviating starts an order is in only one ledger or an order's size departs from the account ratio; the cause was not analysed). No win flips. The keep-lump statistics are the same at every horizon (the 12-month post-DCA horizon does not affect the D1.2 result; price-dependent minimum identical):

| terminal day | lump wins H1 | lump wins H2 | p10 lump/DCA | median | keep-lump rule met |
|---|---|---|---|---|---|
| S + 12 months - 1 day (end of the DCA period) | 72.9% (35/48) | 64.6% (31/48) | 0.8220 | 1.2266 | no |
| S + 18 months - 1 day | 72.9% (35/48) | 64.6% (31/48) | 0.8220 | 1.2266 | no |
| S + 24 months - 1 day (registered) | 72.9% (35/48) | 64.6% (31/48) | 0.8220 | 1.2266 | no |

Starts whose post-DCA ratio moves by more than 1e-9 (fixed minimum):

| start | ratio at 12 m | at 18 m | at 24 m | max rel. change | orders after DCA (lump / DCA12) | same order times and sides |
|---|---|---|---|---|---|---|
| 2014-04-01 | 0.9307 | 0.9310 | 0.9310 | 6.1e-04 | 29 / 29 | yes |
| 2014-05-01 | 0.9334 | 0.9334 | 0.9334 | 2.0e-08 | 30 / 30 | yes |
| 2014-06-01 | 0.7478 | 0.7474 | 0.7474 | 6.4e-04 | 32 / 32 | yes |
| 2014-07-01 | 0.7306 | 0.7306 | 0.7306 | 6.8e-08 | 40 / 40 | yes |
| 2014-08-01 | 0.7320 | 0.7328 | 0.7328 | 1.7e-03 | 39 / 40 | no |
| 2015-07-01 | 1.4029 | 1.4029 | 1.4029 | 1.8e-08 | 60 / 60 | yes |
| 2017-01-01 | 1.6875 | 1.6875 | 1.6875 | 1.6e-07 | 69 / 69 | yes |
| 2018-02-01 | 0.9954 | 0.9981 | 0.9981 | 2.8e-03 | 46 / 44 | no |
| 2018-03-01 | 0.8754 | 0.8760 | 0.8760 | 7.7e-04 | 49 / 48 | no |
| 2019-04-01 | 1.7199 | 1.7199 | 1.7199 | 3.4e-08 | 62 / 62 | yes |
| 2020-04-01 | 1.7727 | 1.7727 | 1.7727 | 1.7e-08 | 60 / 60 | yes |

## D1.3 deposits_custody_tax-H3: deposit-funded drift absorption

Merged: out_of_box-H1. One run per size, 2014-01-01..2025-12-08, deposits at every month start from 2014-02-01 invested at once. Rule: at a core decision a sell is skipped when the target is not below the previous decision's target and the overweight is under 2 x the band (4% of the account); a target cut, or an overweight of 4% or more, sells as today. Pass at all three sizes (the source note's proposed test, deposits_custody_tax.md H3 row: "... at all three sizes"; D-D1-13): core sells -30% or more, TW >= -0.5%, mean |exposure - target| <= +2 points. The last row is the 1,000 + 50 USD price-dependent-minimum variant run in fix round 1 (2.6 hook result; decides nothing).

| size / minimum | core sells | change | all sells | sells absorbed | FIFO realized (USD) | change | mean |exp - target| (pts) | TW (USD) | change | conds (sells/TW/TE) | met | role |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 85+25 / price | 153 -> 107 | -30.1% | 402 -> 356 | 250 | 816,070 -> 823,368 | 0.9% | 6.79 -> 6.89 | 819,730 -> 827,028 | 0.89% | YYY | yes | primary |
| 85+25 / fixed10 | 153 -> 107 | -30.1% | 402 -> 356 | 250 | 816,070 -> 823,368 | 0.9% | 6.79 -> 6.89 | 819,730 -> 827,028 | 0.89% | YYY | yes | variant |
| 250+25 / price | 157 -> 110 | -29.9% | 406 -> 359 | 280 | 929,129 -> 935,761 | 0.7% | 6.76 -> 6.87 | 932,954 -> 939,586 | 0.71% | nYY | no | primary |
| 250+25 / fixed10 | 157 -> 110 | -29.9% | 406 -> 359 | 280 | 929,129 -> 935,761 | 0.7% | 6.76 -> 6.87 | 932,954 -> 939,586 | 0.71% | nYY | no | variant |
| 1000+50 / fixed10 | 162 -> 111 | -31.5% | 414 -> 363 | 282 | 2,194,283 -> 2,218,818 | 1.1% | 6.70 -> 6.81 | 2,202,433 -> 2,226,968 | 1.11% | YYY | yes | primary |
| 1000+50 / price | 162 -> 111 | -31.5% | 414 -> 363 | 282 | 2,194,283 -> 2,218,818 | 1.1% | 6.70 -> 6.81 | 2,202,433 -> 2,226,968 | 1.11% | YYY | yes | variant (fix round 1) |

At 1,000 + 50 USD the price-dependent minimum gives the same daily value as the fixed lot (max abs difference: band rule 0.0 USD, drift absorption 0.0 USD), as D-D1-7 states for the 85 and 250 USD runs. **The FIFO realized column is not a timing measure:** every D1.3 run holds no BTC on 2025-12-08, so the total FIFO realized gain equals terminal wealth minus deposits by construction (checked in the rerun: max abs difference 9.3e-10 USD) and its change repeats the TW change.

**Realization timing (fix round 1, D-D1-10; descriptive, decides nothing).** The same FIFO lot pool, costs and ledger as above, per sell. PV = present value at 2014-01-01 with each sell discounted at 5% a year (the generic rate PREREG fixes for deferred tax in D2.5); PV ratio = PV / undiscounted total (lower = later realization); equivalent delay = ln(PV ratio band / PV ratio absorb) / ln(1.05) x 365.25 days (derived after the run from the two pre-defined ratios: the shift of the gain-weighted realization time). Taxable base = generic annual netting with loss carry-forward (no carry-back), each year discounted from 31 December; a flat rate multiplies it, so no rate is chosen. Final liquidation = the sells after the run's last buy (fixed before the rerun).

| size / minimum | realized total (USD) | change | PV5 realized (USD) | change | PV ratio | equivalent delay (days) | PV5 taxable base (USD) | change | last buy (band / absorb, UTC) | sells after it | realized in them (USD) | share realized before them |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 85+25 / price | 816,070 -> 823,368 | 0.89% | 519,624 -> 524,061 | 0.85% | 0.63674 -> 0.63648 | 3.0 | 501,389 -> 505,653 | 0.85% | 2025-12-04 17:40 / 2025-12-04 17:40 | 1 / 1 | -24,699 -> -24,918 | 103.0% -> 103.0% |
| 250+25 / price | 929,129 -> 935,761 | 0.71% | 591,644 -> 595,628 | 0.67% | 0.63677 -> 0.63652 | 3.0 | 570,884 -> 574,708 | 0.67% | 2025-12-04 17:40 / 2025-12-04 17:40 | 1 / 1 | -28,110 -> -28,310 | 103.0% -> 103.0% |
| 1000+50 / fixed10 | 2,194,283 -> 2,218,818 | 1.12% | 1,397,026 -> 1,412,050 | 1.08% | 0.63667 -> 0.63640 | 3.2 | 1,347,950 -> 1,362,401 | 1.07% | 2025-12-04 17:40 / 2025-12-04 17:40 | 1 / 1 | -66,360 -> -67,099 | 103.0% -> 103.0% |
| 1000+50 / price (variant) | 2,194,283 -> 2,218,818 | 1.12% | 1,397,026 -> 1,412,050 | 1.08% | 0.63667 -> 0.63640 | 3.2 | 1,347,950 -> 1,362,401 | 1.07% | 2025-12-04 17:40 / 2025-12-04 17:40 | 1 / 1 | -66,360 -> -67,099 | 103.0% -> 103.0% |

Realized gains by calendar year and the position at each year end, 85+25 / price (primary size; the other sizes are in out/D1/D1_fix1.json):

| year | realized band | realized absorb | difference | cumulative band | cumulative absorb | at | unrealized band | unrealized absorb | taxable base band | taxable base absorb |
|---|---|---|---|---|---|---|---|---|---|---|
| 2014 | -50 | -50 | +0 | -50 | -50 | 2014-12-31 | -24 | -24 | 0 | 0 |
| 2015 | 6 | 4 | -2 | -44 | -46 | 2015-12-31 | 403 | 401 | 0 | 0 |
| 2016 | 514 | 521 | +7 | 470 | 475 | 2016-12-31 | 801 | 804 | 470 | 475 |
| 2017 | 23,524 | 23,525 | +1 | 23,993 | 24,000 | 2017-12-31 | 304 | 292 | 23,524 | 23,525 |
| 2018 | -9,821 | -9,865 | -45 | 14,172 | 14,134 | 2018-12-31 | 265 | 309 | 0 | 0 |
| 2019 | 12,955 | 13,073 | +118 | 27,127 | 27,207 | 2019-12-31 | -56 | -27 | 3,134 | 3,208 |
| 2020 | 5,786 | 5,928 | +142 | 32,913 | 33,135 | 2020-12-31 | 68,596 | 69,276 | 5,786 | 5,928 |
| 2021 | 169,580 | 169,521 | -59 | 202,493 | 202,657 | 2021-12-31 | -8,839 | -8,846 | 169,580 | 169,521 |
| 2022 | 17,485 | 17,613 | +127 | 219,978 | 220,269 | 2022-12-31 | -619 | -619 | 17,485 | 17,613 |
| 2023 | 75,310 | 75,566 | +256 | 295,288 | 295,835 | 2023-12-31 | 144,193 | 145,799 | 75,310 | 75,566 |
| 2024 | 461,329 | 466,476 | +5,147 | 756,617 | 762,311 | 2024-12-31 | 112,778 | 114,856 | 461,329 | 466,476 |
| 2025 | 59,452 | 61,056 | +1,604 | 816,070 | 823,368 | 2025-12-08 | 0 | 0 | 59,452 | 61,056 |

Check: the lot pool's BTC equals the engine's BTC (incl. an open range-bid lot) at every year end (max abs difference 1.4e-14 BTC).

Reading: drift absorption leaves the timing of realized gains almost unchanged. Year by year the realized gains move by small amounts in both directions (slightly more in most years, in line with the higher wealth), the PV ratio falls by about 0.0003 at every size, i.e. the gain-weighted realization is later by 3.0-3.2 days, and the PV of the taxable base changes by about as much as terminal wealth. So the rule cuts core sell events by about 30% but in this sample defers realized gains only negligibly. The split at the last buy does not isolate the exit to cash: the last buy is on 2025-12-04 and only one sell follows (a realized loss); most of the exit came through earlier sells interleaved with buys, so the gains realized before it exceed the total (about 103%). For D2.3, which reuses D1.3, the after-tax comparison should use these timing measures (or D2's own tax kernel), not the change of the total realized gain.

## D1.4 out_of_box-H5: deposit-aware glide path (dial capped at 1.0)

Merged: sizing_risk_drawdown-H7. The D1.1 windows (95) with deposits of 10, 25 and 50 USD a month from 85 USD, invested at once. Glide dial = min(1, 0.75 x (1 + H/W)), H = 36 x the monthly deposit, W = equity at the decision (binds only when W > 3H: 1,080, 2,700 and 5,400 USD). Rule: glide median TW > fixed 0.75's and glide p10 TW >= fixed 0.75's (applied at each level; stated overall only at all three). Dollar drawdown share = max over days of (running peak of the account value - value) / deposits so far.

**Price-dependent minimum (primary):**

| USD/mo | policy | median TW | p10 TW | median $DD share | worst $DD share | median unit-NAV MaxDD | glide/0.75 median ratio | windows where the dial bound | rule met |
|---|---|---|---|---|---|---|---|---|---|
| 10 | dial0.5 | 2,035 | 1,576 | 71.9% | 487.8% | -48.2% |  |  |  |
| 10 | dial0.75 | 2,839 | 1,849 | 144.1% | 794.3% | -52.4% |  |  |  |
| 10 | dial1.0 | 3,950 | 2,072 | 282.8% | 1278.5% | -56.3% |  |  |  |
| 10 | glide | 3,872 | 2,088 | 225.6% | 1102.7% | -55.0% | 1.3284 | 95 | yes |
| 25 | dial0.5 | 4,303 | 3,218 | 69.4% | 471.1% | -48.2% |  |  |  |
| 25 | dial0.75 | 5,891 | 3,723 | 139.6% | 766.9% | -52.4% |  |  |  |
| 25 | dial1.0 | 7,923 | 4,126 | 271.0% | 1187.1% | -56.3% |  |  |  |
| 25 | glide | 7,894 | 4,161 | 217.8% | 1021.5% | -56.1% | 1.3250 | 95 | yes |
| 50 | dial0.5 | 8,012 | 5,852 | 68.2% | 465.6% | -48.2% |  |  |  |
| 50 | dial0.75 | 10,759 | 6,691 | 137.1% | 756.1% | -52.4% |  |  |  |
| 50 | dial1.0 | 14,770 | 7,498 | 262.3% | 1176.7% | -56.3% |  |  |  |
| 50 | glide | 14,814 | 7,549 | 214.6% | 1011.0% | -56.3% | 1.3273 | 95 | yes |

All three levels: met.

**Fixed 10 USD minimum (variant):**

| USD/mo | policy | median TW | p10 TW | median $DD share | worst $DD share | median unit-NAV MaxDD | glide/0.75 median ratio | windows where the dial bound | rule met |
|---|---|---|---|---|---|---|---|---|---|
| 10 | dial0.5 | 2,036 | 1,576 | 71.9% | 487.8% | -48.2% |  |  |  |
| 10 | dial0.75 | 2,839 | 1,849 | 144.1% | 794.3% | -52.4% |  |  |  |
| 10 | dial1.0 | 3,950 | 2,073 | 282.8% | 1278.5% | -56.3% |  |  |  |
| 10 | glide | 3,872 | 2,088 | 225.6% | 1102.7% | -55.0% | 1.3284 | 95 | yes |
| 25 | dial0.5 | 4,303 | 3,231 | 69.4% | 471.1% | -48.2% |  |  |  |
| 25 | dial0.75 | 5,891 | 3,720 | 139.6% | 766.9% | -52.4% |  |  |  |
| 25 | dial1.0 | 7,923 | 4,125 | 271.0% | 1187.1% | -56.3% |  |  |  |
| 25 | glide | 7,894 | 4,155 | 217.8% | 1021.5% | -56.1% | 1.3250 | 95 | yes |
| 50 | dial0.5 | 8,012 | 5,849 | 68.2% | 465.6% | -48.2% |  |  |  |
| 50 | dial0.75 | 10,759 | 6,691 | 137.1% | 756.1% | -52.4% |  |  |  |
| 50 | dial1.0 | 14,770 | 7,498 | 262.3% | 1176.7% | -56.3% |  |  |  |
| 50 | glide | 14,814 | 7,549 | 214.6% | 1011.0% | -56.3% | 1.3273 | 95 | yes |

All three levels: met.

**Glide against dial 1.0 (V7ns, today's rule): descriptive, computed after the run from out/D1/D1_4_windows.csv, decides nothing.** The rule above compares the glide only with fixed 0.75; the glide dial is never below 0.75 and equals 1.0 while W <= 3H, so beating fixed 0.75 in a sample where V7ns's exposure earned a large premium is close to mechanical. Paired per window (price-dependent minimum):

| USD/mo | median TW glide / dial 1.0 | p10 | min | max | windows glide > dial 1.0 | median change of the $DD share (pts) | median change of unit-NAV MaxDD (pts) |
|---|---|---|---|---|---|---|---|
| 10 | 0.9717 | 0.9206 | 0.8479 | 1.0777 | 21.1% | -49.3 | 0.00 |
| 25 | 0.9919 | 0.9346 | 0.8748 | 1.0295 | 34.7% | -38.2 | 0.00 |
| 50 | 0.9947 | 0.9359 | 0.8833 | 1.0295 | 43.2% | -30.6 | 0.00 |


## Borderline results (stated; nothing re-chosen after the run)

- **D1.2 keep-lump rule fails by one window.** Lump beats DCA12 in 35 of 48 starts in the first half (72.9%) and 31 of 48 in the second (64.6%); 65% needs 32. Two of the
  second-half losses are within 0.3% (lump/DCA ratios 0.9981 and 0.9997). The 10th-percentile condition holds (0.822 >= 0.80). Under the rule as written, "keep lump" is
  **not confirmed**. Nothing in D1.2 shows DCA12 better: DCA12 wins only 27.1% / 35.4% of the windows, the median lump/DCA ratio is 1.227, and the conditional arm fails
  clearly (in-bucket wins against lump 45.8% / 40.0%, p10 0.562). PREREG gives no branch in which a failed keep-lump rule installs DCA, so per 2.12 nothing changes; the
  owner report states that the pre-registered confirmation of lump for a large deposit failed narrowly and that no alternative passed. The miss does not depend on
  the 12-month horizon after the DCA period: at S + 12 months - 1 day and at S + 18 months - 1 day the wins (35 / 31 of 48), the p10 and the median are the same as at the
  registered terminal day (fix round 2, D-D1-19).
- **D1.3 fails at 250 USD by one sell.** The rule's "at all three sizes" is the source note's own proposed test (deposits_custody_tax.md, H3 row: "Pass: sells -30% AND
  terminal wealth >= -0.5% AND mean tracking error <= +2 percentage points, at all three sizes"), which PREREG transcribes with the three sizes and b_D1.py fixed before the
  run; D1.3 is recorded as **failed** (2.12). Descriptive remark: the miss is narrow. Core sells fall 30.1% at 85 + 25 USD, 29.9% at 250 + 25 (157 -> 110; 109 would meet the
  bar; reproduced in the fix-round rerun) and 31.5% at 1,000 + 50 (fixed lot and price-dependent minimum alike); terminal wealth rises 0.7-1.1% and the tracking error by
  about 0.1 point at every size. The total FIFO realized gain cannot show deferral (it equals terminal wealth minus deposits in every run); the timing measures of fix round 1
  show that the rule defers realized gains only negligibly (gain-weighted realization about 3 days later; D1.3 section).
- **D1.4 passes almost by construction** against fixed 0.75 (the post-hoc paired table above compares it with dial 1.0, today's rule).

## Consequences (2.12)

- **D1.1:** every alternative deposit policy fails; the live rule stays "invest each deposit at once at the V7ns target" (deposits_custody_tax-R1). No proposal is needed;
  the owner report states the result. No D1.1 cell enters the cross-family Holm as a candidate (none met its own rule).
- **D1.2:** no change. Owner report: lump for a large one-off deposit is the incumbent; its pre-registered confirmation failed by one window in the second half; DCA12 and the
  conditional DCA were not better. In this engine the lump/DCA12 comparison is settled when the DCA period ends: the 12 months after it leave the ratio unchanged in 85 of
  96 starts (at most 0.28% in the others) and the result the same (D-D1-19).
- **D1.3:** the drift-absorption rule does **not** enter the shadow configuration (failed: the sells bar is missed at 250 + 25 USD).
  D2.3 reuses the rule: its after-tax comparison should rest on realization timing (D1.3 section) or D2's tax kernel, not on the change of the total realized gain.
- **D1.4:** the glide dial is **reported to the owner as an option** (decision rule met at all three deposit levels; no leverage; the dial goes below 1 only when the account
  exceeds three times the next 36 months of planned deposits). It is not a live change: real use needs the owner's explicit approval and then the 24-hour wait (2.12). The
  deposit plan (H) belongs in the bot's private state (deposits_custody_tax-R4).
- Evidence rung: L1 in-sample screen (2.4); nothing here is confirmed beyond that.

## Deviations and interpretations (2.14)

The interpretive choices were fixed in b_D1.py's docstring before the registered run (2.13); none was changed after it. The docstring uses its own labels, which differ from
the numbers below (D-D1-17): the choices of D-D1-1, -2, -4, -5 and -6 here are the docstring's D-D1-1 (ENGINE), D-D1-2 (D1.1), D-D1-3 (D1.2), D-D1-4 (D1.3) and D-D1-5
(D1.4); the minimum-order variants of D-D1-7 are named in its ENGINE and entry paragraphs; D-D1-8 is its unlabelled development paragraph; D-D1-9's choice (bounds while
D11.4 had not run) ends its D1.1 paragraph. Written after the run: D-D1-3 (including the remark that the capped bootstrap block makes the p anti-conservative) and the
observed values quoted in D-D1-4 (the 2 USD difference between the minimum rules), D-D1-7 (identical paths) and D-D1-9 (the bounds coincide). D-D1-10..15 were added in fix
round 1 (fixed in b_D1_fix1.py's docstring before its run), D-D1-16..19 in fix round 2 (fixed in b_D1_fix2.py's docstring before its run); where they correct wording of
D-D1-1, D-D1-5, D-D1-7 or D-D1-9, the corrected text is given below and b_D1.py (registered) is left as it is.

- **D-D1-1 Engine.** Value averaging (the contribution depends on the account value), the glide dial (it depends on the current equity) and drift absorption (a sell rule)
  need the engine's own state at a decision, which no lib hook provides. They run in a source transformation of lib_engine's hooked engine made in b_D1.py (lib*.py not
  edited), with three switches that are neutral by default; with every switch off it reproduces lib_engine.run exactly, and each switch has an exact equivalence check (Engine
  checks above). Every arm and benchmark run is cut at its window's last day (the engine loop stops after that day's last bar); the three neutral checks, the engine set-up
  and the input series span the full store, but every comparison is cut at the window end and no S3 value was read or printed (D-D1-12). Each engine call requires a registered
  key (lib.register().require). One capture of the engine's set-up per start date is reused across policies; capital, deposits and the minimum are substituted (checked by the
  same equivalence tests).
- **D-D1-2 D1.1.** The initial 85 USD is the existing account (invested by V7ns in every policy); only the 25 USD deposits follow the policy. Deposits at S + 1 .. S + 47 months,
  terminal day S + 48 months - 1 day. Releases at the start of a UTC day on the previous day's close; 52-week and 30-day highs and the all-time high from daily closes (2.2), not
  intraday highs. (c) releases every pending deposit at once when the condition holds; (c') has a deadline per deposit. (d) is the no-sell form with a reserve (cash at 0%), target
  growth g = 25%/yr, fixed a priori from the published planning basis (goal_feasibility central row, goal_feasibility-R1) so that the expected contribution is the deposit ("same
  expected contributions"); g = 0 is reported as a counted sensitivity. (e) uses lib.sigma_hat (EWMA before 2017-12-31, har5_cal_bc after) for the deposit day and its
  expanding 2/3 quantile. Halves by start date (48 / 47). The 10th percentile uses numpy's linear interpolation. The Holm-adjusted p is lib_stats.paired_boot on the log terminal
  wealth (stat mean), the guarded paired stationary bootstrap of 2.8, over start months in start order.
- **D-D1-3 Overlapping windows.** Consecutive 4-year windows share 47 of 48 months, but the Politis-White block is capped at min(3 sqrt(n), n/3), about 29 start months for 95
  starts, so the bootstrap p understates the dependence (anti-conservative for a challenger). No cell came close (every p >= 0.95), so this decides nothing here.
- **D-D1-4 D1.2.** The account is the deposit alone (1,000 USD). DCA12 tranches at S and the next 11 month starts; terminal day S + 24 months - 1 day. Minimum: fixed 10 USD
  (2.6 default at 1,000 USD), price-dependent beside (it changes no statistic: max difference 2 USD in one DCA window). "The conditional arm replaces lump only if it beats
  lump on both" is read as: on the windows where it differs from lump (the in-bucket starts), it meets both of lump's bars against lump itself (wins >= 65% in each half; p10
  of C/lump >= 0.80). The other reading (its statistics against DCA12) is degenerate (ties in the bucket) and is printed only. The all-time high is the running maximum of the
  engine close from 2011-08-18.
- **D-D1-5 D1.3.** "Target unchanged" is read as "not below the previous decision's target" (a target rise with an overweight under 2 x the band is also absorbed); "sell only
  on a target cut or an overweight above 2 x the band" is applied as written. Sell count = core sells (the rule acts on core sells; all sells printed). FIFO realized gains over
  one lot pool (core and BID), lot cost including the buy cost and proceeds net of the sell cost. Tracking error = the engine's end-of-day exposure (including an open range-bid
  lot) against the target in force. Pass at all three sizes: the source note's proposed test, which PREREG transcribes (D-D1-13).
- **D-D1-6 D1.4.** H = 36 x the monthly deposit (the continuing plan, rolling, undiscounted); W = the engine's equity at the decision; target x dial rounded to 0.01 only when
  the dial is below 1 (the fixed dials use B4's hook, target x dial rounded to 0.01). The rule is applied per deposit level and stated overall only at all three. Dollar drawdown
  share = max over days of (running peak of the account value - value) / deposits so far (including the 85 USD).
- **D-D1-7 Minimum-order variants (2.6).** The fixed 10 USD minimum (85 USD runs) and the price-dependent minimum (D1.2; D1.3 at 1,000 + 50 USD, added in fix round 1,
  D-D1-11) are reported beside; they decide nothing. For the 2014-start runs of D1.3 the two minima give identical paths at all three sizes (max abs difference of the daily
  value 0 at 1,000 + 50 USD; before 2021 the price-dependent minimum is 10 USD, and after 2021 the account is far above it; D-L18).
- **D-D1-8 Development on real data.** Before the registered run, a development infrastructure key (1d4de6424338caea, registered in out/trials.jsonl) ran the neutral and
  equivalence checks of the D1 engine on real data (switches off vs lib_engine.run, timing); only differences (all 0) and run times were printed; no arm or benchmark value
  was computed for output or inspected. Schedules, metrics and statistics were developed on synthetic paths with lib.temp_register().
- **D-D1-9 Cross-family Holm (2.8 (i)).** At the registered run D11.4 had not run, so each D1.1 cell's cross-family status was given by bounds (Holm over the 13 arms with a
  known p; Bonferroni over 18). Every D1.1 cell has p = 1 after Holm, so the bounds coincide. D11 has since run: the complete Holm over the 18 is in the D1.1 section
  (D-D1-18); the bounds are moot.
- **D-D1-10 D1.3 realization timing (fix round 1, verifier finding 1).** The registered "no tax deferral" rested on the total FIFO realized gain, which equals terminal
  wealth minus deposits in every D1.3 run (no BTC is held on 2025-12-08) and cannot measure deferral; that conclusion is withdrawn. D1.3 was rerun at the registered sizes as a
  counted variant (every registered number reproduced exactly: max abs difference 0, decisions equal) with timing measures from the same FIFO lot pool: realized gains by
  calendar year (by the engine day of the fill), the gains before and in the final liquidation (sells after the last buy), their PV at 2014-01-01 at 5% a year (D2.5's
  generic rate), the PV ratio, the generic taxable base with annual netting and loss carry-forward and its PV, and the cumulative realized and unrealized gain at each year
  end. Descriptive; the D1.3 verdict is unchanged.
- **D-D1-11 1,000 + 50 USD price-dependent minimum (fix round 1, verifier finding 4).** 2.6 asks for the hook result beside the fixed-lot default at 1,000 USD; the registered
  run omitted it for D1.3. It was run in fix round 1 as its own counted variant: same path as the fixed lot, rule conditions YYY, decides nothing.
- **D-D1-12 S3 wording (fix round 1, verifier finding 2).** The registered text said "no S3 day is computed". Correct: no S3 value was read or printed; the three neutral
  equivalence checks run lib_engine.run to the data end (2026-12-09), and the engine set-up captured per start and the input series (daily closes, rolling highs, sigma-hat with
  its HAR walk) span the full store, with every run and every comparison cut at its window end (by 2025-12-08). 2.9 owes a vault_open only for reading S3 outcomes, so none
  was counted. b_D1.py's docstring keeps the registered wording (its hash is part of the keys).
- **D-D1-13 D1.3 reading (fix round 1, verifier finding 3).** "At all three sizes" comes from the source note's proposed test (deposits_custody_tax.md, H3 row), transcribed by
  PREREG; D1.3 is recorded as failed without a review flag; the 250 USD near miss is a descriptive remark (Borderline results).
- **D-D1-14 Whole lots (fix round 1, verifier finding 5).** PREREG D1.1 (a) says "invest each deposit at once at the V7ns target in whole lots". Lot-step rounding is not
  modelled: the engine trades fractional BTC above the minimum order (the price-dependent or fixed minimum of 2.6). This applies symmetrically to the benchmark and every
  policy and entry of D1; nothing was rerun for it.
- **D-D1-15 Empty sr (fix round 1, verifier finding 6).** 2.9 asks for sr (a t or a Sharpe) on the status lines. The rules of D1.2-lump, D1.2-cond, D1.3-absorb and
  D1.4-glide read win shares, percentiles, counts and medians and have no t statistic, so their sr is empty; no t was computed after the fact. The fix-round variants carry
  no t either.
- **D-D1-16 Trial-record filter (fix round 2, verifier finding 1).** b_D1_report.py selected register rows whose name contains "batch D1", which also matches the rows
  of batches D10, D11, D12 and D14 registered later on 2026-12-17 (before fix round 2: 124 rows matched, 54 of them D1's). The table committed at the first
  report was correct (written before those batches). The report now selects a row only by the D1 keys (b_D1.py, fix rounds 1 and 2) or the name pattern
  `batch D1(?!\d)` (which adds the development key of D-D1-8). Formatting only; no number changes.
- **D-D1-17 Labels (fix round 2, verifier finding 2).** Wording only: the D-D1-n numbers of this file are mapped to the docstring's labels, and the remarks written after
  the run are named, in the paragraph that opens this section.
- **D-D1-18 Cross-family Holm complete (fix round 2, verifier finding 3).** Read from out/D11/D11.json (cross_family.primary, the 18 arms); its D1.1 and B7.5 p-values
  equal this batch's, the Holm step-down was recomputed independently and reproduces D11's; no p-value was recomputed from data. Every D1.1 cell: Holm p over the 18 =
  1.0, not met. Nothing changes.
- **D-D1-19 D1.2 post-DCA ratio path (fix round 2, verifier finding 4, informational).** A counted rerun of the D1.2 engine runs (D1.2-lump-fix2, family deterministic,
  `ran`, decides nothing) with the measures fixed in b_D1_fix2.py's docstring before the run: reproduction of every registered D1.2 number, the daily lump/DCA12 ratio's
  largest relative change from S + 12 months - 1 day (and from the last tranche's day) to the terminal day, the post-DCA ledgers, and the keep-lump statistics at S + 12 and
  S + 18 months - 1 day beside the registered S + 24. Results in the D1.2 section. The D1.2 verdicts are the registered ones.
- No S3 value was read or printed and no vault_open was counted (D-D1-12; fix round 2's D1.2 windows end by 2023-11-30); no download was made (well under the 3 GB budget);
  at most one worker process was used.

## Verification log

### Fix round 1

Findings of the adversarial verifier on the first D1 report (6, all rated minor) and what was done in fix round 1 (b_D1_fix1.py, one run, 2026-12-17):

1. **D1.3 "no tax deferral" rests on a metric that cannot measure deferral** (every D1.3 run is in cash on 2025-12-08, so total FIFO realized = TW - deposits). Outcome:
   accepted and fixed (D-D1-10). The conclusion is withdrawn. D1.3 was rerun at the registered sizes as a counted variant (D1.3-absorb-fix1); every registered number was
   reproduced exactly (max abs difference 0, decisions equal). Timing measures were added (realized gains by year, PV at 5% a year, PV ratio, generic taxable base with
   carry-forward and its PV, year-end cumulative realized and unrealized gains, the split at the last buy). Result: the rule defers realized gains only negligibly
   (gain-weighted realization about 3 days later at every size; the PV of realized gains and of the taxable base changes about as much as terminal wealth). The D1.3 verdict
   is unchanged (failed). A note for D2.3, which reuses D1.3, is added under Consequences.
2. **"No S3 day was computed" overstates what was done.** Outcome: accepted (D-D1-12). Reworded in the header, D-D1-1 and the closing deviation bullet: no S3 value was read
   or printed; the three neutral checks, the engine set-up and the input series span the full store, with every comparison cut at the window end. No vault_open is owed
   (2.9: only reading S3 outcomes counts one). b_D1.py's docstring keeps the registered wording (its hash is part of the trial keys).
3. **D1.3 framed as open to "owner or architect review".** Outcome: accepted (D-D1-13). The "at all three sizes" reading is now attributed to the source note's proposed
   test (deposits_custody_tax.md, H3 row), D1.3 is recorded as failed without a review flag, and the 250 USD near miss (157 -> 110 core sells, -29.94%) stays a descriptive
   remark.
4. **D1.3 omitted the 1,000 + 50 USD price-dependent-minimum variant (2.6).** Outcome: fixed (D-D1-11). Run as a counted variant (D1.3-absorb-1000p): the same daily path as
   the fixed lot (max abs difference 0 USD), rule conditions YYY; it decides nothing. D-D1-7 now states the identity at all three sizes.
5. **Whole-lot rounding of PREREG D1.1 (a) is not modelled and was not listed.** Outcome: accepted (D-D1-14): deviation line added; it applies symmetrically to the benchmark
   and every policy; nothing rerun.
6. **sr is empty on the D1.2-lump, D1.2-cond, D1.3-absorb and D1.4-glide status lines.** Outcome: accepted (D-D1-15): these deterministic rules have no t statistic; noted
   under Trial records; no t is computed after the fact and the register lines are left as written (append-only).

### Fix round 2

Findings of the adversarial verifier on the report after fix round 1 (4, all rated minor; the fourth informational) and what was done (b_D1_fix2.py, one run, 2026-12-22):

1. **Latent bug in trial_records(): the substring "batch D1" also matches batches D10, D11, D12 and D14.** Outcome: accepted and fixed (D-D1-16). Before fix round 2
   registered anything, the old filter selected 124 register rows and the strict filter 54 (lines 1067-1120, contiguous), the same rows as the table of the
   first report. The report now selects by the D1 keys or the pattern `batch D1(?!\d)`; the rebuilt table below holds those 54 rows plus fix round 2's
   2 rows (56 in all).
2. **Deviation numbering does not match b_D1.py's docstring labels; the D-D1-3 remark was written after the run.** Outcome: accepted, wording fixed (D-D1-17): the
   paragraph that opens "Deviations and interpretations" maps each D-D1-n to the docstring's label and names the remarks written after the run. No rerun.
3. **Cross-family Holm still reported as bounds although D11 has run.** Outcome: accepted and updated (D-D1-18): the complete Holm over the 18 arms is read from
   out/D11/D11.json, checked against this batch's p-values and recomputed independently (max abs difference 0); every D1.1 cell has Holm p 1.0, not met; the
   bounds are marked moot. Nothing changes.
4. **Informational: the D1.2 lump/DCA12 ratio stops changing once the DCA period ends.** Outcome: checked with a counted rerun (D1.2-lump-fix2, D-D1-19) and stated in the
   D1.2 section and under Consequences. The rerun reproduces every registered D1.2 number (terminal values to 3.6e-12 USD; statistics and decisions exactly). The claim
   holds for the decision statistics: at S + 12 and S + 18 months - 1 day the wins (35 / 31 of 48), p10 (0.8220) and median (1.2266) equal the registered ones. Per start it
   is exact to 1e-9 in 85 of 96 starts; in 11 starts the ratio still moves, by at most 0.28% (no win flips). The keep-lump miss does not depend on the
   reading of the horizon.

Final verdicts after both fix rounds (unchanged): D1.1 all 11 cells failed ((a) stays; cross-family Holm complete: not met); D1.2-lump failed (keep-lump rule not met by
one window); D1.2-cond failed; D1.3-absorb failed; D1.4-glide passed (reported to the owner as an option).

## Trial records (2.9)

out/trials.jsonl lines of this batch: 15 arms in family `deterministic` (11 D1.1 cells, D1.2-lump (the keep-lump rule), D1.2-cond, D1.3-absorb, D1.4-glide), each
registered before the run and updated to `ran` and then `passed` or `failed` (sr = the bootstrap t of the mean log ratio for D1.1 cells; empty for D1.2-lump, D1.2-cond,
D1.3-absorb and D1.4-glide, whose rules have no t, D-D1-15; n = windows, or sizes for D1.3); one counted variant (D1.1-d-g0, value averaging with g = 0, `ran`, decides
nothing); two infrastructure keys (the development checks, and the benchmark runs and inputs). Fix round 1 added two counted variants in family `deterministic`
(D1.3-absorb-fix1, the rerun of D1.3 at the registered sizes with the timing measures, n = 5 size/minimum runs; D1.3-absorb-1000p, the 1,000 + 50 USD price-dependent
minimum, n = 1), both `ran` and deciding nothing, and one infrastructure key (the band-rule benchmark reruns). Fix round 2 added one counted variant in family
`deterministic` (D1.2-lump-fix2, the rerun of D1.2's lump and DCA12 runs for the post-DCA ratio path, n = 96 starts, `ran`, deciding nothing). The B7.5 p-values used above
are read from out/B7/B7.json (family/fdist_holm); the complete cross-family list from out/D11/D11.json. Rows are selected by the D1 keys or the name pattern
`batch D1(?!\d)` (D-D1-16).

| kind | family | name | status | sr | n | key (first 16) | note |
|---|---|---|---|---|---|---|---|
| research | infrastructure | batch D1: development neutral checks (the D1 engine with its switches off vs lib_engine.ru | registered |  |  | 1d4de6424338caea |  |
| test | deterministic | D1.1-b deposits_custody_tax-H1: batch D1 (deposit policy) | registered |  |  | 50eb37edfd1308ff |  |
| test | deterministic | D1.1-c20 deposits_custody_tax-H1: batch D1 (deposit policy) | registered |  |  | 3dbf0bb5aeeb236b |  |
| test | deterministic | D1.1-c40 deposits_custody_tax-H1: batch D1 (deposit policy) | registered |  |  | 692b5fa5237851a0 |  |
| test | deterministic | D1.1-c'5-10 deposits_custody_tax-H1: batch D1 (deposit policy) | registered |  |  | 86122b0e2b2e9cc4 |  |
| test | deterministic | D1.1-c'5-20 deposits_custody_tax-H1: batch D1 (deposit policy) | registered |  |  | dac28ef7820a355f |  |
| test | deterministic | D1.1-c'10-10 deposits_custody_tax-H1: batch D1 (deposit policy) | registered |  |  | 61faf416ff89a90b |  |
| test | deterministic | D1.1-c'10-20 deposits_custody_tax-H1: batch D1 (deposit policy) | registered |  |  | b5a3b442742a0dfb |  |
| test | deterministic | D1.1-c'15-10 deposits_custody_tax-H1: batch D1 (deposit policy) | registered |  |  | 8bcb81c2a934ecda |  |
| test | deterministic | D1.1-c'15-20 deposits_custody_tax-H1: batch D1 (deposit policy) | registered |  |  | 0dbc4bec3afd1e69 |  |
| test | deterministic | D1.1-d deposits_custody_tax-H1: batch D1 (deposit policy) | registered |  |  | 1e94ca8ba2ce905b |  |
| test | deterministic | D1.1-e deposits_custody_tax-H1: batch D1 (deposit policy) | registered |  |  | 9ac01bcf560dacdc |  |
| test | deterministic | D1.2-lump deposits_custody_tax-H2: batch D1 (deposit policy) | registered |  |  | bb561c88ed508049 |  |
| test | deterministic | D1.2-cond deposits_custody_tax-H2: batch D1 (deposit policy) | registered |  |  | 30c376ac475800d2 |  |
| test | deterministic | D1.3-absorb deposits_custody_tax-H3: batch D1 (deposit policy) | registered |  |  | a9bc2a953f9cb999 |  |
| test | deterministic | D1.4-glide out_of_box-H5: batch D1 (deposit policy) | registered |  |  | c6d132871ff7e9c7 |  |
| variant | deterministic | D1.1-d-g0 deposits_custody_tax-H1: value averaging with target growth 0 (sensitivity besid | registered |  |  | 8886accf20f77869 | sensitivity, decides nothing |
| research | infrastructure | batch D1: benchmark runs (policy (a), lump, DCA12, band rule, fixed dials, V7ns) and input | registered |  |  | b605079d6a04b34e |  |
| test | deterministic | D1.1-b deposits_custody_tax-H1: batch D1 (deposit policy) | ran | -4.771 | 95 | 50eb37edfd1308ff |  |
| test | deterministic | D1.1-b deposits_custody_tax-H1: batch D1 (deposit policy) | failed | -4.771 | 95 | 50eb37edfd1308ff | wins 0.000/0.106, p10 0.9656, Holm p 1.0000; within-entry rule not met |
| test | deterministic | D1.1-c20 deposits_custody_tax-H1: batch D1 (deposit policy) | ran | -3.526 | 95 | 3dbf0bb5aeeb236b |  |
| test | deterministic | D1.1-c20 deposits_custody_tax-H1: batch D1 (deposit policy) | failed | -3.526 | 95 | 3dbf0bb5aeeb236b | wins 0.000/0.000, p10 0.8476, Holm p 1.0000; within-entry rule not met |
| test | deterministic | D1.1-c40 deposits_custody_tax-H1: batch D1 (deposit policy) | ran | -3.757 | 95 | 692b5fa5237851a0 |  |
| test | deterministic | D1.1-c40 deposits_custody_tax-H1: batch D1 (deposit policy) | failed | -3.757 | 95 | 692b5fa5237851a0 | wins 0.000/0.000, p10 0.4365, Holm p 1.0000; within-entry rule not met |
| test | deterministic | D1.1-c'5-10 deposits_custody_tax-H1: batch D1 (deposit policy) | ran | -2.906 | 95 | 86122b0e2b2e9cc4 |  |
| test | deterministic | D1.1-c'5-10 deposits_custody_tax-H1: batch D1 (deposit policy) | failed | -2.906 | 95 | 86122b0e2b2e9cc4 | wins 0.146/0.170, p10 0.9729, Holm p 1.0000; within-entry rule not met |
| test | deterministic | D1.1-c'5-20 deposits_custody_tax-H1: batch D1 (deposit policy) | ran | -2.947 | 95 | dac28ef7820a355f |  |
| test | deterministic | D1.1-c'5-20 deposits_custody_tax-H1: batch D1 (deposit policy) | failed | -2.947 | 95 | dac28ef7820a355f | wins 0.083/0.234, p10 0.9710, Holm p 1.0000; within-entry rule not met |
| test | deterministic | D1.1-c'10-10 deposits_custody_tax-H1: batch D1 (deposit policy) | ran | -2.437 | 95 | 61faf416ff89a90b |  |
| test | deterministic | D1.1-c'10-10 deposits_custody_tax-H1: batch D1 (deposit policy) | failed | -2.437 | 95 | 61faf416ff89a90b | wins 0.188/0.085, p10 0.9025, Holm p 1.0000; within-entry rule not met |
| test | deterministic | D1.1-c'10-20 deposits_custody_tax-H1: batch D1 (deposit policy) | ran | -2.959 | 95 | b5a3b442742a0dfb |  |
| test | deterministic | D1.1-c'10-20 deposits_custody_tax-H1: batch D1 (deposit policy) | failed | -2.959 | 95 | b5a3b442742a0dfb | wins 0.083/0.000, p10 0.9016, Holm p 1.0000; within-entry rule not met |
| test | deterministic | D1.1-c'15-10 deposits_custody_tax-H1: batch D1 (deposit policy) | ran | -2.271 | 95 | 8bcb81c2a934ecda |  |
| test | deterministic | D1.1-c'15-10 deposits_custody_tax-H1: batch D1 (deposit policy) | failed | -2.271 | 95 | 8bcb81c2a934ecda | wins 0.292/0.106, p10 0.9027, Holm p 1.0000; within-entry rule not met |
| test | deterministic | D1.1-c'15-20 deposits_custody_tax-H1: batch D1 (deposit policy) | ran | -2.772 | 95 | 0dbc4bec3afd1e69 |  |
| test | deterministic | D1.1-c'15-20 deposits_custody_tax-H1: batch D1 (deposit policy) | failed | -2.772 | 95 | 0dbc4bec3afd1e69 | wins 0.062/0.021, p10 0.8981, Holm p 1.0000; within-entry rule not met |
| test | deterministic | D1.1-d deposits_custody_tax-H1: batch D1 (deposit policy) | ran | -8.623 | 95 | 1e94ca8ba2ce905b |  |
| test | deterministic | D1.1-d deposits_custody_tax-H1: batch D1 (deposit policy) | failed | -8.623 | 95 | 1e94ca8ba2ce905b | wins 0.000/0.000, p10 0.6995, Holm p 1.0000; within-entry rule not met |
| test | deterministic | D1.1-e deposits_custody_tax-H1: batch D1 (deposit policy) | ran | -1.843 | 95 | 9ac01bcf560dacdc |  |
| test | deterministic | D1.1-e deposits_custody_tax-H1: batch D1 (deposit policy) | failed | -1.843 | 95 | 9ac01bcf560dacdc | wins 0.021/0.234, p10 0.9900, Holm p 1.0000; within-entry rule not met |
| variant | deterministic | D1.1-d-g0 deposits_custody_tax-H1: value averaging with target growth 0 (sensitivity besid | ran | -11.334 | 95 | 8886accf20f77869 | sensitivity, decides nothing |
| test | deterministic | D1.2-lump deposits_custody_tax-H2: batch D1 (deposit policy) | ran |  | 96 | bb561c88ed508049 |  |
| test | deterministic | D1.2-lump deposits_custody_tax-H2: batch D1 (deposit policy) | failed |  | 96 | bb561c88ed508049 | keep-lump rule not met: wins 0.729/0.646, p10 0.8220 |
| test | deterministic | D1.2-cond deposits_custody_tax-H2: batch D1 (deposit policy) | ran |  | 96 | 30c376ac475800d2 |  |
| test | deterministic | D1.2-cond deposits_custody_tax-H2: batch D1 (deposit policy) | failed |  | 96 | 30c376ac475800d2 | conditional arm does not replace lump |
| test | deterministic | D1.3-absorb deposits_custody_tax-H3: batch D1 (deposit policy) | ran |  | 3 | a9bc2a953f9cb999 |  |
| test | deterministic | D1.3-absorb deposits_custody_tax-H3: batch D1 (deposit policy) | failed |  | 3 | a9bc2a953f9cb999 | rule not met at all three sizes |
| test | deterministic | D1.4-glide out_of_box-H5: batch D1 (deposit policy) | ran |  | 285 | c6d132871ff7e9c7 |  |
| test | deterministic | D1.4-glide out_of_box-H5: batch D1 (deposit policy) | passed |  | 285 | c6d132871ff7e9c7 | glide beats fixed 0.75 at all three deposit levels (median TW and p10) |
| variant | deterministic | D1.3-absorb-fix1 deposits_custody_tax-H3: batch D1 fix round 1, rerun of D1.3 at the regis | registered |  |  | 96bb02ca74d79e09 | fix round 1 (verifier finding 1): counted rerun of D1.3 for the realization-timing metrics; decides nothing (2.9, 2.14) |
| variant | deterministic | D1.3-absorb-1000p deposits_custody_tax-H3: batch D1 fix round 1, 1,000 + 50 USD with the p | registered |  |  | fd8088c7e41e65e3 | fix round 1 (verifier finding 4): 2.6 hook result at 1,000 USD beside the fixed-lot default; decides nothing |
| research | infrastructure | batch D1 fix round 1: band-rule benchmark reruns of D1.3 (not a hypothesis test) | registered |  |  | 2b48ee8f02b98aec | infrastructure of batch D1 fix round 1: band-rule benchmark runs |
| variant | deterministic | D1.3-absorb-fix1 deposits_custody_tax-H3: batch D1 fix round 1, rerun of D1.3 at the regis | ran |  | 5 | 96bb02ca74d79e09 | fix round 1: registered D1.3 numbers reproduced (max abs diff 0); timing metrics added; decides nothing |
| variant | deterministic | D1.3-absorb-1000p deposits_custody_tax-H3: batch D1 fix round 1, 1,000 + 50 USD with the p | ran |  | 1 | fd8088c7e41e65e3 | fix round 1: 1,000 + 50 USD price-dependent minimum; rule conditions (sells/TW/TE) YYY; same path as the fixed lot: max  |
| variant | deterministic | D1.2-lump-fix2 deposits_custody_tax-H2: batch D1 fix round 2, rerun of D1.2 (lump and DCA1 | registered |  |  | cde2836e22fcdb86 | fix round 2 (verifier finding 4, informational): counted rerun of D1.2; decides nothing (2.9, 2.14) |
| variant | deterministic | D1.2-lump-fix2 deposits_custody_tax-H2: batch D1 fix round 2, rerun of D1.2 (lump and DCA1 | ran |  | 96 | cde2836e22fcdb86 | fix round 2: registered D1.2 reproduced (TW max abs diff 3.64e-12); post-DCA lump/DCA12 ratio max rel deviation 0.00281; |

## Files

- research_V0.11/b_D1.py (the batch; engine transformation, schedules, metrics, statistics, registration), research_V0.11/b_D1_fix1.py (fix round 1: D1.3 rerun, timing
  measures, the 1,000 + 50 USD price-minimum variant), research_V0.11/b_D1_fix2.py (fix round 2: D1.2 ratio-path rerun, complete cross-family Holm, trial-filter count),
  research_V0.11/b_D1_report.py (this report)
- out/D1/D1.json (every statistic and decision; key fix_round_1 = summary of fix round 1), out/D1/D1_fix1.json (fix round 1: every D1.3 number with the timing measures, the
  reproduction check, keys), out/D1/D1_fix2.json (fix round 2: the D1.2 ratio path per start and minimum, its reproduction check, the complete cross-family Holm, the
  trial-filter counts, keys; D1.json key fix_round_2 = its summary), out/D1/D1_1_windows.csv (per window x cell x minimum), out/D1/D1_2_windows.csv,
  out/D1/D1_4_windows.csv, out/D1/run_log.txt, out/D1/run_log_fix1.txt, out/D1/run_log_fix2.txt
