# RESULTS_D2: batch D2, tax lots and after-tax comparisons under generic rule types (research_V0.11)

PREREG.md SHA-256 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab (checked before and after the run: unchanged). Code: b_D2.py (registered run; imports b_D1.py read-only for D1's switchable engine), b_D2_fix1.py (fix round 1: the 2.6 minimum-order variant and two register status lines), b_D2_report.py (this file; fix round 2 changed only its D2.5 verdict cells, no rerun). lib*.py not edited. Runtime 3.9 min (fix round 1: 3.8 min), one process, numba limited to 2 threads.

Section 16 of PREREG (D2.1-D2.5), deterministic entries (family `deterministic`, 2.9), on the full frozen engine with the BID track through the engine's deposit hook (section 14): V7ns = short 0, no interest, range bid on, cex0 (0% fees + 2 bp), price-dependent minimum at 85 USD, fixed 10 USD at 1,000 USD (2.6; the other rule of 2.6 at each size is reported in the fix-round section, D-D2-13), 2014-01-01..2025-12-08. **No jurisdiction is assumed.** Every rate is a round number for a generic rule type (F20/F40 flat on net realized gains with carry-forward; X20/X40 short-held gains taxed, long-held (>= 365 days) exempt; RR 40% short / 20% long; B45 business-income reclassification at 45%; NO no loss offset; AVG average-cost pooling). Any recommendation about lots or tax is a question for the owner's accountant. No S3 value was read or printed: every arm and benchmark run is cut at its window end (by 2025-12-08); the five neutral checks run lib_engine.run, which computes to the end of the store in memory, and compare only the days up to the window end, so no S3 value reaches any output (D-D2-12); the D2.4 bootstrap source ends 2025-12-08; CEX.IO quotes are read to 2025-12-08 23:59. No vault_open is owed (2.9). This batch has no crash result, so the crash-registry borderline set (batch L, L.1 fail branch) does not apply here.

## Verdict

| arm | what | verdict (PREREG rule) | key numbers |
|---|---|---|---|
| D2.1-HIFO | HIFO vs FIFO on identical trades | passed: listed as a question for the accountant under F20, F40, X20, X40, RR | F20: 85 +7.0%, 85+25 +7.6%, 1000 +7.3%; F40: 85 +13.1%, 85+25 +14.4%, 1000 +13.8%; X20: 85 +22.8%, 85+25 +21.5%, 1000 +22.8%; X40: 85 +60.3%, 85+25 +55.7%, 1000 +60.2%; RR: 85 +33.4%, 85+25 +32.5%, 1000 +34.2%; 2.6 minimum-order variant (price-dependent minimum at 1,000 USD, fixed 10 USD at 85 and 85 + 25 USD): the same daily path and every number identical (max abs difference 0) |
| D2.1-TAXMIN | TAXMIN vs FIFO on identical trades | passed: listed as a question for the accountant under F20, F40, X20, X40, RR | F20: 85 +7.0%, 85+25 +7.6%, 1000 +7.3%; F40: 85 +13.1%, 85+25 +14.4%, 1000 +13.8%; X20: 85 +25.1%, 85+25 +25.0%, 1000 +25.2%; X40: 85 +64.2%, 85+25 +63.3%, 1000 +64.3%; RR: 85 +36.0%, 85+25 +35.3%, 1000 +36.6%; 2.6 minimum-order variant (price-dependent minimum at 1,000 USD, fixed 10 USD at 85 and 85 + 25 USD): the same daily path and every number identical (max abs difference 0) |
| D2.2 | after-tax V7ns vs hold: t*, 5-year windows | ran (output only); flag t* < 50% (never sold): **RAISED** | t* 85 FIFO flat sold 65.2%; t* 85 FIFO flat never_sold 45.2%; t* 85+25 FIFO flat sold 66.7%; t* 85+25 FIFO flat never_sold 46.9%; 2.6 variant (fixed 10 USD at 85 USD): t* and flag unchanged; 30 of 168 window runs differ (starts 2018-2020); all P(beat) values unchanged, median gaps within 0.20 pts |
| D2.3 | BID-off / low-turnover core (output only) | ran (screening) | 85 USD: sells/yr V7ns 26.1, v7z 14.1, v7z+absorb 9.4; after-tax gap v7z(F20) - V7ns(B45) +9.11 pts/yr (full-span in-sample history ledgers, no timing haircut; not the note's central-row 5-year metric, D-D2-14); pre-tax gap v7z - V7ns -3.46 pts/yr |
| D2.4-HS30 | 30% never-sold hold sleeve vs V-TAXMIN under X40 | failed; the fail rests on the central row, which fails under the registered 60-day block and under the Politis-White block alike (D-D2-15) | central, no deposits: CAGR diff 3 y -1.64 / 5 y -1.82 pts (bar +0.5), MaxDD diff 3 y -3.87 / 5 y -4.09 pts (bar -3); all four cells: not met; registered block: no cell meets the rule; Politis-White block (counted variant): central row not met |
| D2.5-L10 | 0%-fee loss harvesting at L = 10% (upper bound) | ran (output only) | 85 USD: net PV value (share of the PV of tax without harvesting) -47 USD (-0.7%) at 20%, -35 USD (-0.3%) at 40%; harvests/yr 11.0; 2.6 minimum-order variant: every number identical (max abs difference 0) |
| D2.5-L20 | 0%-fee loss harvesting at L = 20% (upper bound) | ran (output only) | 85 USD: net PV value (share of the PV of tax without harvesting) -6 USD (-0.1%) at 20%, -4 USD (-0.0%) at 40%; harvests/yr 3.9; 2.6 minimum-order variant: every number identical (max abs difference 0) |

Every consequence is at most a question for the owner's accountant or an owner report (2.12); nothing live changes, and no lot method or rule type is set by this research. Evidence rung: L1 in-sample (2.4).

## Engine and kernel checks (before any arm)

| check | max abs difference of the daily value (USD) | ledger rows equal |
|---|---|---|
| D2 engine vs lib_engine.run: v7ns_85 (2014-01-01..2025-12-08, capital 85, monthly 0, share 1) | 0.0 | yes |
| D2 engine vs lib_engine.run: v7ns_85_25 (2014-01-01..2025-12-08, capital 85, monthly 25, share 1) | 0.0 | yes |
| D2 engine vs lib_engine.run: v7ns_1000 (2014-01-01..2025-12-08, capital 1000, monthly 0, share 1) | 0.0 | yes |
| D2 engine vs lib_engine.run: v7z_85 (2014-01-01..2025-12-08, capital 85, monthly 0, share 0) | 0.0 | yes |
| D2 engine vs lib_engine.run: v7ns_window (2016-05-01..2021-04-30, capital 85, monthly 0, share 1) | 0.0 | yes |

All neutral checks: pass. Lot book vs m x engine BTC on every day (F40, FIFO and HIFO, all three ledgers): max relative difference 2.85e-15.

Kernel checks on synthetic ledgers only (development, before the run; scratchpad test, not part of the registered run): the exact-ledger kernel equals the source taxlib.after_tax without deposits (max relative difference 2e-16, FIFO and HIFO, 20% and 40%); with 25 USD a month it equals a synthetic fixed-fraction strategy that really pays its taxes (every rule kind and lot method, max relative difference 2e-15), where taxlib's scaling of later deposits was 4.5% too low (F40 FIFO); hand-computed examples for F20, X40, RR, NO40, AVG20, the TAXMIN orders and hold; the taxkern port equals the source kernel on synthetic inputs bit for bit.

**Exact engine calibration of the scaling kernel (D-D2-9; decides nothing).** The tax is paid inside the engine as a withdrawal on 1 January, iterated year by year; after-tax terminal wealth of that run vs the kernel's (the kernel scales the pre-tax ledger):

| ledger | rule | lot | exact TW (USD) | kernel TW (USD) | kernel / exact - 1 | exact taxes | kernel taxes | min engine cash (USD) |
|---|---|---|---|---|---|---|---|---|
| 85 | F20 | FIFO | 27,610 | 27,411 | -0.72% | 6,881 | 6,831 | -57.13 |
| 85 | F20 | HIFO | 29,434 | 29,325 | -0.37% | 7,337 | 7,310 | -22.94 |
| 85 | F40 | FIFO | 12,813 | 12,802 | -0.08% | 8,485 | 8,478 | -9.91 |
| 85 | F40 | HIFO | 14,542 | 14,485 | -0.40% | 9,638 | 9,600 | -42.36 |
| 85+25 | F20 | FIFO | 400,051 | 434,046 | +8.50% | 99,098 | 107,597 | -900.40 |
| 85+25 | F20 | HIFO | 427,543 | 467,107 | +9.25% | 105,971 | 115,862 | -299.83 |
| 85+25 | F40 | FIFO | 188,156 | 204,024 | +8.43% | 122,997 | 133,576 | -99.13 |
| 85+25 | F40 | HIFO | 214,584 | 233,450 | +8.79% | 140,616 | 153,193 | -576.94 |

| ledger | rule | HIFO uplift, exact engine | HIFO uplift, kernel |
|---|---|---|---|
| 85 | F20 | +6.61% | +6.98% |
| 85 | F40 | +13.50% | +13.15% |
| 85+25 | F20 | +6.87% | +7.62% |
| 85+25 | F40 | +14.05% | +14.42% |

## D2.1 gap_after_tax_goal_by_rule_type-H1: lot method on identical trades

Merged: deposits_custody_tax-H4. Exact frozen-engine ledgers 2014-01-01..2025-12-08; annual netting by calendar year with carry-forward, the tax paid on 1 January out of the account (its BTC part sold by the same lot method), liquidation of every lot at the 2025-12-08 close. TAXMIN = the lot with the least tax per unit at each sale under the rule type (= HIFO under F rules). Rule: uplift >= +2% vs FIFO at all three account sizes -> listed as a question for the accountant.

| ledger | rule | after-tax TW FIFO | HIFO | TAXMIN | uplift HIFO | uplift TAXMIN | after-tax CAGR FIFO | taxes paid + liquidation, FIFO | long-held share of realized gains FIFO / HIFO / TAXMIN |
|---|---|---|---|---|---|---|---|---|---|
| 85 | F20 | 27,411 | 29,325 | 29,325 | +6.98% | +6.98% | 62.2% | 6,831 | 0.0% / 10.9% / 10.9% |
| 85 | F40 | 12,802 | 14,485 | 14,485 | +13.15% | +13.15% | 52.2% | 8,478 | 0.0% / 13.4% / 13.4% |
| 85 | X20 | 27,411 | 33,662 | 34,286 | +22.80% | +25.08% | 62.2% | 6,831 | 0.0% / 10.2% / 13.8% |
| 85 | X40 | 12,802 | 20,524 | 21,024 | +60.32% | +64.22% | 52.2% | 8,478 | 0.0% / 11.6% / 15.1% |
| 85 | RR | 12,802 | 17,083 | 17,413 | +33.44% | +36.02% | 52.2% | 8,478 | 0.0% / 12.5% / 13.0% |
| 85 | T0 (pre-tax) | 51,716 |  |  |  |  | 71.1% (MaxDD -65.5%) |  |  |
| 85+25 | F20 | 434,046 | 467,107 | 467,107 | +7.62% | +7.62% | 63.6% | 107,597 | 0.0% / 9.6% / 9.6% |
| 85+25 | F40 | 204,024 | 233,450 | 233,450 | +14.42% | +14.42% | 53.3% | 133,576 | 0.0% / 11.8% / 11.8% |
| 85+25 | X20 | 434,046 | 527,569 | 542,630 | +21.55% | +25.02% | 63.6% | 107,597 | 0.0% / 9.1% / 13.6% |
| 85+25 | X40 | 204,024 | 317,590 | 333,102 | +55.66% | +63.27% | 53.3% | 133,576 | 0.0% / 10.4% / 14.9% |
| 85+25 | RR | 204,024 | 270,406 | 276,089 | +32.54% | +35.32% | 53.3% | 133,576 | 0.0% / 11.1% / 11.8% |
| 85+25 | T0 (pre-tax) | 819,730 |  |  |  |  | 72.7% (MaxDD -65.5%) |  |  |
| 1000 | F20 | 330,399 | 354,503 | 354,503 | +7.30% | +7.30% | 62.6% | 82,350 | 0.0% / 10.8% / 10.8% |
| 1000 | F40 | 153,845 | 175,074 | 175,074 | +13.80% | +13.80% | 52.5% | 101,896 | 0.0% / 13.3% / 13.3% |
| 1000 | X20 | 330,399 | 405,701 | 413,503 | +22.79% | +25.15% | 62.6% | 82,350 | 0.0% / 10.1% / 13.8% |
| 1000 | X40 | 153,845 | 246,434 | 252,719 | +60.18% | +64.27% | 52.5% | 101,896 | 0.0% / 11.5% / 15.1% |
| 1000 | RR | 153,845 | 206,536 | 210,134 | +34.25% | +36.59% | 52.5% | 101,896 | 0.0% / 12.4% / 13.0% |
| 1000 | T0 (pre-tax) | 625,082 |  |  |  |  | 71.5% (MaxDD -65.5%) |  |  |

| method | rule | sizes meeting +2% | listed | size-dependent |
|---|---|---|---|---|
| HIFO | F20 | 85, 85+25, 1000 | yes | no |
| HIFO | F40 | 85, 85+25, 1000 | yes | no |
| HIFO | X20 | 85, 85+25, 1000 | yes | no |
| HIFO | X40 | 85, 85+25, 1000 | yes | no |
| HIFO | RR | 85, 85+25, 1000 | yes | no |
| TAXMIN | F20 | 85, 85+25, 1000 | yes | no |
| TAXMIN | F40 | 85, 85+25, 1000 | yes | no |
| TAXMIN | X20 | 85, 85+25, 1000 | yes | no |
| TAXMIN | X40 | 85, 85+25, 1000 | yes | no |
| TAXMIN | RR | 85, 85+25, 1000 | yes | no |

## D2.2 deposits_custody_tax-H5: after-tax V7ns vs hold

Merged: out_of_box-H6, gap_after_tax_goal_by_rule_type-H2. **Part 1, t\*** (full span 2014-01-01..2025-12-08): the flat rate at which V7ns's after-tax CAGR (time-weighted; deposits as flows, taxes as losses) equals hold's; "disc" = long-held gains at half the rate. Hold buys at the daily close of the start and of each deposit day.

| ledger | lot | rule | hold | t* | grid sign changes | gap at t = 0 (pts) | gap at 20% | gap at 40% |
|---|---|---|---|---|---|---|---|---|
| 85 | FIFO | flat | sold | 65.2% | 1 | +21.75 | +15.63 | +9.05 |
| 85 | FIFO | flat | never sold | 45.2% | 1 | +21.75 | +12.89 | +2.86 |
| 85 | FIFO | disc | sold | 51.5% | 1 | +21.75 | +14.19 | +5.60 |
| 85 | FIFO | disc | never sold | 45.2% | 1 | +21.75 | +12.89 | +2.86 |
| 85 | HIFO | flat | sold | 70.3% | 1 | +21.75 | +16.55 | +10.64 |
| 85 | HIFO | flat | never sold | 48.3% | 1 | +21.75 | +13.81 | +4.45 |
| 85 | HIFO | disc | sold | 64.0% | 1 | +21.75 | +15.92 | +9.33 |
| 85 | HIFO | disc | never sold | 54.5% | 1 | +21.75 | +14.62 | +6.59 |
| 85+25 | FIFO | flat | sold | 66.7% | 1 | +23.40 | +16.95 | +10.05 |
| 85+25 | FIFO | flat | never sold | 46.9% | 1 | +23.40 | +14.23 | +3.91 |
| 85+25 | FIFO | disc | sold | 53.1% | 1 | +23.40 | +15.52 | +6.63 |
| 85+25 | FIFO | disc | never sold | 46.9% | 1 | +23.40 | +14.23 | +3.91 |
| 85+25 | HIFO | flat | sold | 73.7% | 1 | +23.40 | +18.07 | +12.04 |
| 85+25 | HIFO | flat | never sold | 50.8% | 1 | +23.40 | +15.35 | +5.90 |
| 85+25 | HIFO | disc | sold | 66.2% | 1 | +23.40 | +17.38 | +10.58 |
| 85+25 | HIFO | disc | never sold | 56.8% | 1 | +23.40 | +16.09 | +7.86 |

Flag (t* < 50% in any never-sold cell): **raised**.

**Part 2, 5-year windows** (84 starts 2014-01..2020-12, 85 USD, FIFO lots; halves 2014-01..2017-06 and 2017-07..2020-12). P(beat) = share of windows where V7ns's after-tax terminal wealth exceeds hold's (hold liquidated under the same rule; F20 for B45); gap = median paired after-tax CAGR difference.

*No deposits* (pre-tax: P(beat) 100.0%, median gap +25.55 pts)

| rule (hold rule) | P(beat) | first half | second half | P(beat hold never sold) | median gap (pts) | p10 / p90 gap | median gap halves | median CAGR V7ns / hold |
|---|---|---|---|---|---|---|---|---|
| F20 (F20) | 89.3% | 78.6% | 100.0% | 73.8% | +19.01 | -1.0 / +34.4 | +9.49 / +19.65 | 79.2% / 58.7% |
| F40 (F40) | 77.4% | 54.8% | 100.0% | 39.3% | +11.68 | -6.7 / +27.7 | +0.89 / +13.35 | 64.1% / 50.8% |
| NO20 (NO20) | 60.7% | 26.2% | 95.2% | 52.4% | +7.08 | -21.9 / +19.5 | -14.93 / +8.98 | 68.3% / 58.7% |
| NO40 (NO40) | 2.4% | 4.8% | 0.0% | 0.0% | -14.69 | -55.5 / -6.4 | -43.14 / -11.23 | 35.7% / 50.8% |
| AVG20 (AVG20) | 89.3% | 78.6% | 100.0% | 73.8% | +18.93 | -1.2 / +34.2 | +9.25 / +19.57 | 79.1% / 58.7% |
| AVG40 (AVG40) | 77.4% | 54.8% | 100.0% | 39.3% | +11.56 | -7.0 / +27.4 | +0.43 / +13.25 | 63.8% / 50.8% |
| B45 (F20) | 51.2% | 23.8% | 78.6% | 29.8% | +0.10 | -23.3 / +20.4 | -14.47 / +3.24 | 59.8% / 58.7% |

t* per window (FIFO, flat, hold sold at the end; descriptive): median 79.4%, p10 16.5%, share < 50% 28.6%, share 0 (hold ahead pre-tax) 0.0%, share >= 99.9% 22.6%.

t* per window (FIFO, flat, hold never sold; descriptive): median 37.0%, p10 7.0%, share < 50% 76.2%, share 0 (hold ahead pre-tax) 0.0%, share >= 99.9% 0.0%.

*25 USD a month* (pre-tax: P(beat) 100.0%, median gap +27.70 pts)

| rule (hold rule) | P(beat) | first half | second half | P(beat hold never sold) | median gap (pts) | p10 / p90 gap | median gap halves | median CAGR V7ns / hold |
|---|---|---|---|---|---|---|---|---|
| F20 (F20) | 100.0% | 100.0% | 100.0% | 78.6% | +20.85 | +0.2 / +38.0 | +12.57 / +22.52 | 82.4% / 60.3% |
| F40 (F40) | 90.5% | 81.0% | 100.0% | 34.5% | +14.16 | -5.6 / +29.8 | +2.92 / +15.69 | 69.1% / 54.0% |
| NO20 (NO20) | 58.3% | 21.4% | 95.2% | 40.5% | +10.68 | -21.7 / +24.8 | -12.21 / +12.52 | 71.3% / 60.3% |
| NO40 (NO40) | 13.1% | 0.0% | 26.2% | 1.2% | -7.51 | -51.2 / +0.6 | -41.59 / -4.19 | 43.2% / 54.0% |
| AVG20 (AVG20) | 100.0% | 100.0% | 100.0% | 78.6% | +20.81 | -0.0 / +37.8 | +12.42 / +22.50 | 82.2% / 60.3% |
| AVG40 (AVG40) | 90.5% | 81.0% | 100.0% | 34.5% | +14.07 | -5.8 / +29.4 | +2.47 / +15.60 | 68.8% / 54.0% |
| B45 (F20) | 46.4% | 19.0% | 73.8% | 28.6% | +4.80 | -20.5 / +23.1 | -12.30 / +7.55 | 65.6% / 60.3% |

t* per window (FIFO, flat, hold sold at the end; descriptive): median 82.2%, p10 22.1%, share < 50% 27.4%, share 0 (hold ahead pre-tax) 0.0%, share >= 99.9% 13.1%.

t* per window (FIFO, flat, hold never sold; descriptive): median 44.4%, p10 10.0%, share < 50% 71.4%, share 0 (hold ahead pre-tax) 0.0%, share >= 99.9% 0.0%.

Per-window rows: out/D2/D2_2_windows.csv.

## D2.3 gap_after_tax_goal_by_rule_type-H3: cost of a BID-off, low-turnover core

Engine with and without the BID track (V7ns vs v7z) and with D1.3's drift absorption, 2014-01-01..2025-12-08; after-tax CAGR on the exact ledgers (FIFO). Output only (screening). The note's informational bar ("BID-off under F20 beats BID-on under B45 by >= 2 pts/yr") is printed, not applied. The last column (the note's classification-hedge number) is computed here on the full-span in-sample history ledgers (exact, no timing haircut); the note defined its bar on its central bootstrap row at 5 years (50% timing haircut), so this column is not the note's metric and is not compared with that bar as if it were (D-D2-14). The central-row figure was not computed.

| ledger | variant | sells/yr (core / BID) | buys/yr | pre-tax CAGR | MaxDD | after-tax CAGR F20 | B45 | gap vs V7ns, F20 (pts) | gap vs V7ns, B45 (pts) | variant F20 - V7ns B45 (pts) |
|---|---|---|---|---|---|---|---|---|---|---|
| 85 | V7ns | 26.1 (12.0 / 14.1) | 26.1 | 71.1% | -65.5% | 62.2% | 49.5% | +0.00 | +0.00 | +12.78 |
| 85 | v7z | 14.1 (14.1 / 0.0) | 13.2 | 67.6% | -60.5% | 58.6% | 45.6% | -3.66 | -3.82 | +9.11 |
| 85 | V7ns+absorb | 22.9 (8.8 / 14.1) | 25.0 | 71.2% | -65.2% | 62.3% | 49.5% | +0.06 | +0.04 | +12.83 |
| 85 | v7z+absorb | 9.4 (9.4 / 0.0) | 11.6 | 67.6% | -60.5% | 58.5% | 45.6% | -3.73 | -3.88 | +9.05 |
| 85+25 | V7ns | 33.7 (12.8 / 20.9) | 35.9 | 72.7% | -65.5% | 63.6% | 50.4% | +0.00 | +0.00 | +13.14 |
| 85+25 | v7z | 15.7 (15.7 / 0.0) | 16.8 | 68.8% | -59.9% | 59.4% | 46.2% | -4.15 | -4.25 | +8.99 |
| 85+25 | V7ns+absorb | 29.8 (9.0 / 20.9) | 34.6 | 72.8% | -65.2% | 63.7% | 50.5% | +0.08 | +0.05 | +13.23 |
| 85+25 | v7z+absorb | 10.1 (10.1 / 0.0) | 14.7 | 68.6% | -59.9% | 59.3% | 46.1% | -4.29 | -4.36 | +8.86 |

## D2.4 gap_after_tax_goal_by_rule_type-H5: conditional hold sleeve under an X40-type rule

The note's kernel (taxkern.sim, ported unchanged) on a stationary bootstrap (mean block 60 days, 10,000 paths, seed 20261420) of this research's V7ns (85 USD, no deposits) daily series 2014-01-02..2025-12-08 (4359 days; 516 trade days, 84 target-cut days; in-sample timing 24.5 pts/yr; central drift shift 7.16 bp/day). Rule X40. Decision (strict): in all four cells at 3 y and 5 y, median CAGR(HS30) >= median CAGR(TAXMIN) + 0.5 point and median MaxDD(HS30) >= median MaxDD(TAXMIN) - 3 points.

| row | deposits | horizon | V-TAXMIN CAGR / MaxDD | V-HS30 CAGR / MaxDD | V-FIFO CAGR / MaxDD | hold CAGR / MaxDD | HS30 - TAXMIN CAGR (pts) | MaxDD (pts) | P(beat hold) TAXMIN / HS30 | CVaR5 TAXMIN / HS30 | met |
|---|---|---|---|---|---|---|---|---|---|---|---|
| H0 | 0 | 1y | 36.5% / -32.3% | 39.2% / -36.4% | 36.3% / -32.3% | 44.6% / -49.0% | +2.68 | -4.09 | 43.9% / 43.8% | -41.7% / -47.4% |  |
| H0 | 0 | 3y | 45.6% / -51.0% | 44.4% / -55.2% | 42.2% / -52.8% | 47.1% / -65.7% | -1.12 | -4.17 | 48.4% / 44.1% | -14.1% / -19.2% | no |
| H0 | 0 | 5y | 47.8% / -57.7% | 45.8% / -62.2% | 43.8% / -59.5% | 47.7% / -73.1% | -1.93 | -4.44 | 50.6% / 44.4% | -3.0% / -7.8% | no |
| H0 | 25 | 1y | 43.3% / -32.4% | 42.1% / -36.6% | 43.2% / -32.4% | 35.5% / -49.1% | -1.27 | -4.12 | 49.5% / 49.3% | -41.5% / -47.6% |  |
| H0 | 25 | 3y | 49.1% / -50.0% | 47.2% / -54.4% | 45.6% / -51.5% | 46.2% / -65.8% | -1.96 | -4.44 | 44.2% / 40.3% | -13.6% / -19.5% | no |
| H0 | 25 | 5y | 50.2% / -56.9% | 47.7% / -61.6% | 46.1% / -58.6% | 47.4% / -73.2% | -2.48 | -4.69 | 44.3% / 38.4% | -2.9% / -8.3% | no |
| H1 | 0 | 1y | 11.4% / -38.6% | 11.6% / -42.4% | 11.4% / -38.6% | 11.3% / -53.3% | +0.23 | -3.84 | 46.2% / 46.1% | -56.4% / -60.3% |  |
| H1 | 0 | 3y | 15.7% / -59.2% | 14.0% / -63.0% | 13.8% / -60.4% | 13.3% / -72.8% | -1.64 | -3.87 | 51.8% / 48.5% | -35.8% / -38.9% | no |
| H1 | 0 | 5y | 16.8% / -67.4% | 15.0% / -71.5% | 14.8% / -68.7% | 13.8% / -81.0% | -1.82 | -4.09 | 54.7% / 50.4% | -27.2% / -30.0% | no |
| H1 | 25 | 1y | 12.9% / -38.7% | 11.8% / -42.7% | 12.9% / -38.7% | 6.7% / -53.5% | -1.08 | -3.93 | 48.4% / 48.4% | -56.0% / -60.3% |  |
| H1 | 25 | 3y | 16.9% / -58.4% | 15.1% / -62.4% | 14.8% / -59.6% | 12.5% / -72.9% | -1.84 | -4.02 | 47.0% / 44.4% | -34.5% / -38.4% | no |
| H1 | 25 | 5y | 17.7% / -66.8% | 15.7% / -71.1% | 15.3% / -68.0% | 13.4% / -81.1% | -1.96 | -4.29 | 47.5% / 43.5% | -25.7% / -29.4% | no |

All four cells: not met; the note's own pre-set cell (central, no deposits): not met; cells meeting the rule with the registered block: none.

**Calibration (the note's pre-set bar: after-tax wealth within 10%, long-held share within 5 points):** the kernel in historical order (one path) vs the exact-ledger kernel, 85 USD.

| rule, lot | reconstruction after-tax (USD) | exact (USD) | difference | long-held share recon / exact | difference (pts) |
|---|---|---|---|---|---|
| F20|FIFO | 26,994 | 27,411 | -1.5% | 0.0% / 0.0% | +0.0 |
| F20|HIFO | 28,658 | 29,325 | -2.3% | 11.2% / 10.9% | +0.3 |
| F40|FIFO | 12,478 | 12,802 | -2.5% | 0.0% / 0.0% | +0.0 |
| F40|HIFO | 14,033 | 14,485 | -3.1% | 13.8% / 13.4% | +0.3 |

Calibration: pass.

**Counted variant D2.4-HS30-pwblock (decides nothing):** mean block = Politis-White of V7ns's daily returns = 10.0 days.

| row | deposits | HS30 - TAXMIN CAGR 3 y / 5 y (pts) | MaxDD 3 y / 5 y (pts) | met |
|---|---|---|---|---|
| H0 | 0 | +1.71 / +1.55 | -2.61 / -2.88 | yes |
| H0 | 25 | +0.31 / +0.79 | -3.25 / -3.24 | no |
| H1 | 0 | -0.12 / -0.02 | -3.11 / -3.17 | no |
| H1 | 25 | -0.56 / -0.15 | -3.44 / -3.43 | no |

**Reading of the D2.4 decision (D-D2-15).** The "all four cells" reading is this batch's own (fixed in b_D2.py's docstring before the run). With the registered 60-day block no cell meets the rule, so D2.4 fails under every reading (all cells, any cell, the note's central cell). Under the Politis-White block (counted variant) an "any cell" reading would be met by the history row without deposits; the central row fails under both blocks, so any reading that includes the note's own central cell gives "failed". The verdict rests on the central row.

## D2.5 out_of_box-H7: 0%-fee loss harvesting (upper bound)

FIFO lots of the D2.1 ledgers; at each day's close every lot at least L below its basis is sold at the bid and rebought at the ask (half-spread from CEX.IO quotes from 2024-09-30, else 2.2 bp a side); no tax feedback. Value = PV at 5% a year of the tax without harvesting minus with harvesting, minus the PV of the spread. **Upper bound: wash-sale-type and same-day matching rules are not modelled; whether this is allowed at all is the accountant's question.**

| ledger | rate | L | PV tax, no harvest | PV tax, harvest | PV spread | net value (USD) | net / PV tax | harvests/yr | total tax no harvest / harvest |
|---|---|---|---|---|---|---|---|---|---|
| 85 | 20% | 10% | 6,353 | 6,341 | 58.10 | -47 | -0.7% | 11.0 | 10,326 / 10,308 |
| 85 | 20% | 20% | 6,353 | 6,351 | 7.28 | -6 | -0.1% | 3.9 | 10,326 / 10,324 |
| 85 | 40% | 10% | 12,706 | 12,683 | 58.10 | -35 | -0.3% | 11.0 | 20,653 / 20,617 |
| 85 | 40% | 20% | 12,706 | 12,703 | 7.28 | -4 | -0.0% | 3.9 | 20,653 / 20,648 |
| 85+25 | 20% | 10% | 100,286 | 100,109 | 904.22 | -727 | -0.7% | 16.3 | 163,214 / 162,936 |
| 85+25 | 20% | 20% | 100,286 | 100,265 | 107.98 | -87 | -0.1% | 5.9 | 163,214 / 163,184 |
| 85+25 | 40% | 10% | 200,571 | 200,218 | 904.22 | -551 | -0.3% | 16.3 | 326,428 / 325,872 |
| 85+25 | 40% | 20% | 200,571 | 200,529 | 107.98 | -66 | -0.0% | 5.9 | 326,428 / 326,368 |
| 1000 | 20% | 10% | 76,789 | 76,652 | 702.22 | -565 | -0.7% | 15.0 | 124,816 / 124,601 |
| 1000 | 20% | 20% | 76,789 | 76,772 | 87.94 | -71 | -0.1% | 5.4 | 124,816 / 124,792 |
| 1000 | 40% | 10% | 153,579 | 153,304 | 702.22 | -427 | -0.3% | 15.0 | 249,633 / 249,202 |
| 1000 | 40% | 20% | 153,579 | 153,544 | 87.94 | -54 | -0.0% | 5.4 | 249,633 / 249,584 |

CEX.IO half-spread used on 435 days (median 0.01 bp); 2.2 bp on the other days.

## 2.6 minimum-order variant (fix round 1, D-D2-13; decides nothing)

PREREG 2.6: at 1,000 USD the fixed lot is the default and the hook result (the price-dependent minimum) is reported; at 85 USD the price-dependent minimum is the default and the fixed lot is the reported variant. The registered run used the defaults only. Fix round 1 (b_D2_fix1.py, counted variant `D2-minorder`, key 628e4425d224af32, 195 engine runs) reran every D2 arm with b_D2.py's own functions and the other rule: the price-dependent minimum at 1,000 USD (D2.1, D2.5) and the fixed 10 USD minimum at 85 and 85 + 25 USD (D2.1-D2.5). Every full-span configuration was run under both rules in the fix round and compared day by day; every arm number was compared with out/D2/D2.json.

| full-span run (2014-01-01..2025-12-08) | registered rule | variant rule | max abs difference of the daily value (USD) | ledger rows registered / variant | ledgers equal |
|---|---|---|---|---|---|
| 85 V7ns | price-dependent | fixed 10 USD | 0.0 | 622 / 622 | yes |
| 85 v7z | price-dependent | fixed 10 USD | 0.0 | 326 / 326 | yes |
| 85 V7ns+absorb | price-dependent | fixed 10 USD | 0.0 | 571 / 571 | yes |
| 85 v7z+absorb | price-dependent | fixed 10 USD | 0.0 | 250 / 250 | yes |
| 85+25 V7ns | price-dependent | fixed 10 USD | 0.0 | 830 / 830 | yes |
| 85+25 v7z | price-dependent | fixed 10 USD | 0.0 | 388 / 388 | yes |
| 85+25 V7ns+absorb | price-dependent | fixed 10 USD | 0.0 | 769 / 769 | yes |
| 85+25 v7z+absorb | price-dependent | fixed 10 USD | 0.0 | 295 / 295 | yes |
| 1000 V7ns | fixed 10 USD | price-dependent | 0.0 | 669 / 669 | yes |

| arm | numeric fields compared | fields that differ | max abs difference |
|---|---|---|---|
| D2.1 at 85 | 124 | 0 | 0 |
| D2.1 at 85+25 | 124 | 0 | 0 |
| D2.1 at 1000 | 124 | 0 | 0 |
| D2.2 | 883 | 26 | 0.201 |
| D2.3 | 128 | 0 | 0 |
| D2.4 | 1118 | 0 | 0 |
| D2.5 at 85 | 42 | 0 | 0 |
| D2.5 at 85+25 | 42 | 0 | 0 |
| D2.5 at 1000 | 42 | 0 | 0 |

At 1,000 USD the price-dependent minimum gives the same path as the fixed lot (difference 0.0), so D2.1 and D2.5 are unchanged; at 85 and 85 + 25 USD the full-span paths are also identical (the account is far above the minimum by 2021, D-L18), so D2.1, D2.2 part 1 (t*), D2.3, D2.4 and D2.5 are unchanged.

D2.2 part 2 (5-year windows at 85 USD): 30 of 168 window runs differ (27 without deposits, 3 with 25 USD a month; starts 2018-01..2020-12, whose small accounts reach 2021 and later, when the price-dependent minimum is above 10 USD (BTC above about 38,500 USD); pre-tax terminal value at most 1.7% apart). The summary fields that change (every P(beat), the part 1 t* values and the flag are unchanged):

| field | registered | variant (fixed 10 USD) |
|---|---|---|
| no deposits, AVG20, median gap, second half | +19.57 pts | +19.55 pts |
| no deposits, AVG20, median after-tax CAGR gap | +18.93 pts | +19.09 pts |
| no deposits, AVG20, median after-tax CAGR of V7ns | +79.12% | +79.09% |
| no deposits, AVG40, median gap, second half | +13.25 pts | +13.23 pts |
| no deposits, AVG40, median after-tax CAGR gap | +11.56 pts | +11.67 pts |
| no deposits, AVG40, median after-tax CAGR of V7ns | +63.80% | +63.80% |
| no deposits, B45, median gap, second half | +3.24 pts | +3.17 pts |
| no deposits, B45, median after-tax CAGR gap | +0.10 pts | +0.30 pts |
| no deposits, B45, median after-tax CAGR of V7ns | +59.78% | +59.78% |
| no deposits, F20, median gap, second half | +19.65 pts | +19.62 pts |
| no deposits, F20, median after-tax CAGR gap | +19.01 pts | +19.16 pts |
| no deposits, F20, median after-tax CAGR of V7ns | +79.16% | +79.13% |
| no deposits, F40, median gap, second half | +13.35 pts | +13.32 pts |
| no deposits, F40, median after-tax CAGR gap | +11.68 pts | +11.82 pts |
| no deposits, F40, median after-tax CAGR of V7ns | +64.08% | +64.08% |
| no deposits, NO20, median gap, second half | +8.98 pts | +9.11 pts |
| no deposits, NO20, median after-tax CAGR gap | +7.08 pts | +7.26 pts |
| no deposits, NO20, median after-tax CAGR of V7ns | +68.32% | +68.30% |
| no deposits, NO40, median gap, second half | -11.23 pts | -11.29 pts |
| no deposits, NO40, median after-tax CAGR gap | -14.69 pts | -14.63 pts |
| no deposits, NO40, median after-tax CAGR of V7ns | +35.68% | +35.67% |
| no deposits, pre-tax, median pre-tax CAGR gap | +25.55 pts | +25.52 pts |
| no deposits, t* per window, hold never sold, median t* | +37.01% | +37.22% |
| no deposits, t* per window, hold sold, median t* | +79.42% | +79.40% |
| 25 USD a month, NO20, median gap, second half | +12.52 pts | +12.57 pts |
| 25 USD a month, pre-tax, median pre-tax CAGR gap | +27.70 pts | +27.74 pts |

Decisions under the variant: identical to the registered run (D2.1 listed rules, D2.2 flag, D2.4 all cells and the note's cell, the pw-block cells). Per-window rows of the variant: out/D2/D2_fix1_minorder_windows.csv; all numbers: out/D2/D2_fix1.json.

## Where the 85 + 25 USD calibration gap comes from (post-run diagnostic, D-D2-11; decides nothing)

The exact-engine calibration (D-D2-9) puts the scaling kernel within 0.1-0.7% of the engine that really pays its taxes at 85 USD. At 85 + 25 USD the kernel is
8.4-9.3% high. A counted post-run diagnostic (b_D2_diag.py; infrastructure key "batch D2: post-run diagnostic ..."; out/D2/D2_calibration_diagnostic.json)
compared the two paths year by year (F20, FIFO). Ratio = the kernel's after-tax account / the exact engine's account:

| year end | 85 + 25: ratio | 85: ratio |
|---|---|---|
| 2016 | 1.0000 | 1.0000 |
| 2017 | 0.9999 | 1.0022 |
| 2018 | 0.9965 | 0.9986 |
| 2019 | 0.9968 | 0.9986 |
| 2020 | 0.9964 | 0.9982 |
| 2021 | **1.0945** | 0.9959 |
| 2022 | 1.0891 | 0.9956 |
| 2023 | 1.0882 | 0.9957 |
| 2024 | 1.0881 | 0.9956 |
| 2025-12-08 | 1.0843 | 0.9922 |

The gap is one event, not a drift.
- The 2020 tax (925 USD, about 1% of the account) was withdrawn from cash on 2021-01-01. That is below the engine's 2% band, so the engine did not sell, and its cash stayed slightly negative (about -800 USD on 2021-01-10).
- Negative cash blocks the range-bid track, which places one order at a time with all idle cash. The two accounts therefore took different range-bid round trips on 11-14 January 2021. The exact account bought at 35,937 and sold at 33,529 USD (1.44 BTC, about -3.5k USD). The pre-tax account bought at 33,466 and sold at 37,958 USD (2.01 BTC, about +9.0k USD). Each trade was about half of its account.
- Before that episode the two paths agree within 0.4%. After it the ratio stays between 1.084 and 1.095.

So the kernel is exact up to the engine's path dependence. A small change in cash timing can shift one all-cash range-bid round trip, and that moves after-tax wealth by up to about 9% at 85 + 25 USD. The "exact" engine run carries the same sensitivity, because how a real tax payment is funded is not specified. The scaling kernel stays the method of record (PREREG section 14 names the ported taxlib/taxkern kernels).

Read every 85 + 25 USD and 1,000 USD after-tax level in this file with that uncertainty of several percent. Ratios between lot methods on the same ledger are much less affected:
- HIFO uplift, exact engine vs kernel: +6.87% vs +7.62% (F20) and +14.05% vs +14.42% (F40) at 85 + 25 USD;
- +6.61% vs +6.98% and +13.50% vs +13.15% at 85 USD.

No D2 decision changes under the exact numbers: D2.1's +2% bar is met either way, and D2.2's flag rests on the 85 USD cells, where the calibration is within 0.7%.

## Reading the results

- **Everything here is in-sample history (L1), 2014-01-01..2025-12-08.** V7ns earned 71% a year pre-tax over this span (85 USD; MaxDD -65.5%). Its timing edge is not haircut anywhere except in D2.4's central row. The D2.2 window P(beat) numbers are therefore the optimistic "history" reading. Pre-tax, V7ns beats hold in 100% of the 84 five-year windows. The note's central row, with a 50% timing haircut, is the planning basis (gap_after_tax_goal_by_rule_type.md Q2).
- **D2.1 (lot method).** On identical trades, HIFO raises after-tax terminal wealth by +7.0 to +7.6% under F20 and +13.1 to +14.4% under F40. That matches gap_verify Q6's expected +7 to +16%. Under holding-period rules the effect is much larger: X20 +21.5 to +22.8%, X40 +55.7 to +60.3%, RR +32.5 to +34.2%.
  - The reason: under FIFO, V7ns realizes **0.0%** of its gains on lots held 365 days or more. Every disposed FIFO unit is younger than a year, so an exemption or reduced rate never applies. HIFO (and TAXMIN) leave the old low-basis lots in place until they are a year old, so 9-15% of realized gains become long-held.
  - TAXMIN (the rule-specific per-unit order) equals HIFO under the flat rules and adds 2.3 to 7.6 points of uplift under X and RR.
  - The 2.6 minimum-order variant (price-dependent minimum at 1,000 USD, fixed 10 USD at 85 and 85 + 25 USD) gives the same daily paths and identical numbers (D-D2-13).
  - Both methods meet the +2% bar at all three sizes under every rule type. This is a question for the owner's accountant: which lot methods are permitted, and how a choice must be recorded at the time of sale. It is not a default.
- **D2.2 (V7ns vs hold after tax).**
  - **t\*.** Against a hold that is liquidated at the end, V7ns stays ahead up to a flat rate of 65% (FIFO) to 70% (HIFO) at 85 USD, and 67 to 74% at 85 + 25 USD.
  - **Never-sold hold.** Against a hold that is never sold (no tax ever), t\* is **45.2% (FIFO)** and 48.3% (HIFO) at 85 USD, and 46.9% / 50.8% at 85 + 25 USD. With the holding-period discount it is 45.2% / 54.5%. The FIFO discount cell equals the flat one because FIFO realizes no long-held gains.
  - **The pre-registered flag (t\* < 50% under never-sold hold) is raised.** In-sample, above a flat rate of about 45% on realized gains, a buy-and-never-sell hold ends with more after-tax wealth than V7ns traded with FIFO lots.
  - **Per 5-year window** (descriptive) the never-sold t\* is lower: median 37% (44% with 25 USD a month), and below 50% in 76% (71%) of windows. The full span's 2014-2017 compounding flatters V7ns.
- **D2.2 windows by rule type** (hold liquidated under the same rule):
  - The flat rules and average-cost pooling keep V7ns ahead in most windows: F20 89%, F40 77%, AVG20 89%, AVG40 77% without deposits; 100% / 90% with deposits. The weak windows are the starts in 2014-01..2017-06; P(beat) under F40 is 55% there.
  - **No loss offset at 40% reverses the result:** V7ns beats hold in 2.4% of windows (13.1% with deposits), with a median after-tax CAGR gap of -14.7 points (-7.5 with deposits).
  - No loss offset at 20%: 61% (58%), and only 26% (21%) in the first half.
  - **Reclassification (B45 for the bot, hold at F20): about a coin flip.** P 51% (46% with deposits), median gap +0.1 (+4.8) points; first half 24% (19%).
  - Under the 2.6 fixed-lot variant at 85 USD, 30 of the 168 window runs (starts 2018-2020) change slightly; every P(beat) and the part 1 t* values are unchanged and the median gaps move by at most 0.2 points (D-D2-13).
  - These rows extend the note's one-path no-offset result to 84 windows. The merged H2's informational flag ("P < 50% under any rule with offset at 20% or less") is printed only, not applied (it is not a PREREG rule): no rule with offset at 20% has P < 50% over all windows, but NO20 is at 26% in the first-half windows.
- **D2.3 (BID-off, low-turnover core).**
  - Turning the BID track off (v7z) cuts disposals from 26.1 to 14.1 a year at 85 USD, and from 33.7 to 15.7 with deposits. v7z plus D1.3's drift absorption gives 9.4 and 10.1 a year.
  - The cost is 3.5 to 4.1 points of pre-tax CAGR in-sample, with a better MaxDD (-60.5% vs -65.5%). The after-tax gap under F20 is -3.7 to -4.3 points.
  - The classification-hedge difference (v7z under F20 minus V7ns under B45) is **+9.1 points a year** at 85 USD (+9.0 with deposits). This is the full-span in-sample history figure from the exact ledgers, with no timing haircut. It is **not** the note's metric: the note set its informational ">= 2 points" on its central bootstrap row at 5 years (50% timing haircut), and that central-row figure was not computed here. The two are therefore not compared (D-D2-14). D2.3 is output only, so nothing depends on it.
  - That number is worth something only if (a) a business-income classification is a real risk for the owner, and (b) dropping the BID track would change it. Both are questions for the accountant. The research supplies the counts and the trade-off.
  - Drift absorption alone (V7ns + absorb) cuts core sells from 12.0 to 8.8 a year, with no measurable after-tax effect (+0.06 points), as D1.3 found.
- **D2.4 (30% never-sold hold sleeve, X40).**
  - It fails in every cell, as the note expected. The verdict rests on the central row, which fails under the registered 60-day block and under the Politis-White block alike (D-D2-15). At 3 and 5 years its median after-tax CAGR is 1.1 to 2.5 points *below* V-TAXMIN (the bar was +0.5), and its median MaxDD is 3.9 to 4.7 points deeper (the bar allowed -3).
  - Lot selection (TAXMIN) dominates the hold sleeve under X40, in line with the note's R4.
  - The reconstruction kernel meets the note's calibration bar (after-tax wealth within -1.5% to -3.1% of the exact kernel; long-held share within 0.3 points).
  - The counted variant with the Politis-White block (10 days, the floor) meets the rule only in the history row without deposits (+1.7 / +1.5 points, MaxDD -2.6 / -2.9 points). It fails the central row and every row with deposits. It decides nothing; the history-row result is sensitive to the block length. An "any cell" reading would be met there under that block only; the "all four cells" reading is this batch's own, fixed before the run, and every reading that includes the note's central cell gives "failed" (D-D2-15).
- **D2.5 (0%-fee loss harvesting).** Even as an upper bound (no wash-sale or matching rule), harvesting has **negative** net value at every size, rate and threshold: -0.7% to -0.0% of the PV of the tax (85 USD: -47 / -6 USD at 20%, L = 10 / 20%).
  - The reason: V7ns's lots are short-lived. Its own sells already realize losses within days, so harvesting only shifts small amounts across year ends. The reset bases (and FIFO reordering) give most of it back.
  - The spread cost (2.2 bp a side before 2024-09-30) is larger than the deferral.
  - The measured CEX.IO day-end half-spread from 2024-09-30 has a median of 0.01 bp, the same as B5's measurement (minutes: median 0.01 bp, mean 0.92 bp).

## Consequences (2.12)

- **D2.1:** HIFO and the specific-lot order (TAXMIN) are **listed as a question for the owner's accountant** under every generic rule type tested (F20, F40, X20, X40, RR). The question: are these methods permitted, and how must the lot chosen be recorded at each sale (gap_after_tax_goal_by_rule_type-R2, -R6)? No default lot method is set without that answer. The bot's tax ledger should be able to record the lot chosen at each sale either way.
- **D2.2:** output only. **Owner flag raised:** in-sample, a never-sold hold beats V7ns (FIFO) after tax at flat rates above about 45% (window median 37%). Under a no-loss-offset rule at 40%, V7ns loses to a liquidated hold in almost every 5-year window. Under a business-income reclassification it is a coin flip.
  - "Better than hold" therefore depends on the owner's rule type. The owner should identify the applicable row privately with an accountant (gap_after_tax_goal_by_rule_type-R1, -R3). The repository keeps only these generic rows.
- **D2.3:** output only. The counts and the trade-off go to the owner and the accountant as numbers: about 14 sells a year without the BID track (9-10 with drift absorption) against 26-34 with it, for about -3.5 to -4 points of pre-tax CAGR in-sample. No rule changes.
- **D2.4:** failed. No hold-sleeve option is recorded; lot selection is the better tool under an X40-type rule (gap_after_tax_goal_by_rule_type-R4 stands).
- **D2.5:** output only, upper bound, negative. No harvesting proposal; legality would be the accountant's question in any case.
- Nothing here changes a live value. Every item is at most a written note or question for the owner, kept generic in the repository (2.12, charter section 9). Evidence rung: L1 in-sample (2.4).

## Borderline results (stated; nothing re-chosen after the run)

- D2.2's flag rests on t\* = 45.2% (85 USD, FIFO, never sold), 4.8 points under the 50% bar. The HIFO cell (48.3%) is 1.7 points under it, and the 85 + 25 HIFO cell (50.8%) is just above it.
  - The 85 USD kernel is within 0.7% of the exact engine.
  - At 85 + 25 USD the kernel overstates V7ns's after-tax wealth by about 8.5% (D-D2-11). The exact-engine t\* there would be lower, not higher.
- D2.4's pw-block variant meets the rule in one cell (history, no deposits); the registered run meets it in none. The "all four cells" reading is this batch's own (D-D2-15). The verdict rests on the central row, which fails under both blocks, so no reading that includes the note's central cell would pass.

## Deviations and interpretations (2.14)

Interpretations D-D2-1..D-D2-9 were fixed in b_D2.py's docstring before the registered run (2.13); none was changed after it. D-D2-10 and D-D2-11 were added after the run, and D-D2-12..D-D2-16 in fix round 1 (see the Verification log). b_D2.py's docstring keeps the registered wording, because its hash is part of the trial keys. In short:

- **D-D2-1 Engine.** D1's switchable source transformation of lib_engine's hooked engine (b_D1.py imported read-only), with the BID share as a parameter (v7z) and D1.3's drift switch. Every arm and benchmark run is cut at its window end. The five neutral checks run lib_engine.run, which computes to the end of the store in memory, and compare only the days up to the window end; all five give a difference of 0 (wording corrected in fix round 1, D-D2-12). Fills are dated by the engine's own day of the bar.
- **D-D2-2 Tax kernel.** taxlib.after_tax was ported and extended with holding periods, the note's rule types, no-offset and average-cost pooling, and costs in basis and proceeds. **Deviation from taxlib:** taxlib scales every later fill and every later deposit by S after a tax payment, which understates wealth with deposits (4.5% too low on a synthetic check). The port tracks the after-tax account as m x the engine's, where deposits enter unscaled and are reconciled with a buy at the previous close. It is identical to taxlib without deposits and exact for a scale-invariant strategy with deposits. Real-engine accuracy: D-D2-9 / D-D2-11.
- **D-D2-3 D2.1.** TAXMIN follows PREREG's wording ("the specific lot that minimizes tax at each sale"): a rule-specific per-unit tax order, equal to HIFO under F rules. The note's rule-agnostic TAXMIN order is used only in D2.4, which PREREG ties to the note's kernel. The +2% bar is read as "at all three sizes".
- **D-D2-4 D2.2.**
  - t\* is computed on the full span (the windows are reserved for the rule-type rows), with a grid scan plus bisection. Every cell has exactly one sign change on the grid.
  - The note's extra flag condition (a 10-point forward haircut) is not in PREREG and is not applied.
  - Average-cost pooling has no same-day or 30-day matching.
  - Under no-offset, a disposal during the run is one sell order (net over its lots), and at liquidation each lot is a disposal (as nooffset.py).
  - The window P(beat) compares after-tax terminal wealth; the CAGR gap is TWR-based.
- **D-D2-5 D2.3.** Drift absorption is applied as D1.3's rule, also at 85 USD without deposits.
- **D-D2-6 D2.4. Deviation from 2.8's bootstrap convention:** the entry names the note's kernel and rows. They were run on the note's scenario bootstrap (mean block 60 days, 10,000 paths), with the seed from this research's convention (seed_of(204)). The Politis-White block (10 days) is a counted variant; see Borderline results.
  - The decision is read as "in all four cells at 3 and 5 years" (strict reading). PREREG does not say whether one cell is enough; this reading is this batch's own choice, fixed in b_D2.py's docstring before the run (D-D2-15).
  - The source series ends 2025-12-08. The note's ended 2026-12-08, which includes S3; S3 is not read here.
  - Timing measured here: 24.5 points a year (the note: 26.3-26.5).
- **D-D2-7 D2.5.** No tax feedback. The day-end CEX.IO half-spread comes from 2024-09-30, else 2.2 bp a side. Harvests happen at the daily close.
- **D-D2-8 Trials** as listed below. No D2 arm is on the proposal list of 2.8 (i). Fix round 1 added one counted variant (`D2-minorder`, D-D2-13) and `ran` lines for two infrastructure keys (D-D2-16).
- **D-D2-9 Exact engine calibration** (decides nothing): see the checks section.
- **D-D2-10 Aborted first attempt** (2026-12-17 11:46 UTC). The run crashed at the start of D2.2's windows: `deps_for` passed a tz-aware timestamp to `lib.T`.
  - D2.1 had been computed in memory only. Nothing was written, printed or inspected.
  - Its 9 keys (8 arms and the infrastructure key) were set to `archived` with that note, as D5 did for its aborted attempt. Its log, with the traceback, is out/D2/run_log_attempt1_aborted.txt.
  - The fix was to pass the dates as strings. The rerun has new keys because the code hash changed.
  - **Corrected in fix round 1 (verifier finding 5b).** The first report said the whole of main() was dry-run on a synthetic toy engine with a temporary register before the rerun. That cannot be verified from the files: the scratchpad copy it ran from no longer exists, and the repository copy b_D2_dryrun.py was written at 11:57, after the run (11:50-11:54). It is kept as an unverified process statement only, and nothing rests on it. What can be verified: the verifier recomputed the trial keys from the code on disk and they equal the registered rerun keys, so the code on disk is the code that ran.
- **D-D2-11 Post-run calibration diagnostic** (added after the run; decides nothing). It explains the D-D2-9 gap at 85 + 25 USD (section above) and is counted under its own infrastructure key. b_D2_diag.py holds its code (run from identical scratchpad copies) and the development neutral-check script.
- **D-D2-12 S3 wording (fix round 1, verifier finding 5a).** The first report said "every engine run is cut at its window end". Correct: every arm and benchmark run is cut at its window end. The five neutral checks call lib_engine.run, which runs to the end of the store; its S3 bars are computed in memory and filtered out before the comparison, and no S3 value reaches any output. 2.9 owes a vault_open only for reading S3 outcomes, so none was counted. Reworded in the header and in D-D2-1.
- **D-D2-13 2.6 minimum-order variant (fix round 1, verifier finding 1).** 2.6 asks for the hook result (price-dependent minimum) beside the fixed-lot default at 1,000 USD, and names the fixed lot as the reported variant at 85 USD. The registered run reported the defaults only. Fix round 1 reran every D2 arm with the other rule as one counted variant (`D2-minorder`, b_D2_fix1.py, 195 engine runs). Result:
  - At 1,000 USD the price-dependent minimum gives the same path as the fixed lot (difference 0.0), so D2.1 and D2.5 are unchanged.
  - At 85 and 85 + 25 USD every full-span path is identical too, so D2.1, D2.2 part 1, D2.3, D2.4 and D2.5 are unchanged.
  - Only 30 of D2.2's 168 window runs change (starts 2018-2020). Every P(beat) is unchanged; median gaps move by at most 0.2 points.
  - Every decision is the same. Details: the fix-round section above.
- **D-D2-14 D2.3 classification-hedge number (fix round 1, verifier finding 2).** The "v7z under F20 minus V7ns under B45" column is computed on the full-span in-sample history ledgers (exact, no timing haircut). The note defined its informational ">= 2 points a year" bar on its central bootstrap row at 5 years (50% timing haircut). The first report compared +9.1 points with that bar; that comparison is withdrawn. +9.1 is labelled as the history figure, and the central-row figure was not computed. D2.3 is output only, so no verdict changes.
- **D-D2-15 D2.4 decision reading (fix round 1, verifier finding 3).** The "all four cells" reading and the 60-day block / 10,000 paths (D-D2-6) were fixed in the docstring before the run, and the Politis-White block is a counted variant. With the registered block no cell meets the rule. Under the Politis-White block with an "any cell" reading, the history row without deposits would meet it. The central row (the note's own pre-set cell) fails under both blocks: 3 y / 5 y CAGR difference -1.64 / -1.82 points with MaxDD -3.87 / -4.09 points (60-day block), and -0.12 / -0.02 points with MaxDD -3.11 / -3.17 points (Politis-White block). Any reading that includes the central cell therefore gives "failed", and the verdict rests on that row. No rerun.
- **D-D2-16 Register status lines (fix round 1, verifier finding 4).** The development neutral-check key (b128ce005e35997d) and the benchmark-run key of the registered run (f487d8b6ab5fd3cc) were registered but never set to `ran`. Fix round 1 appended a `ran` line for each, with a note saying when it ran. The register is append-only, so the earlier lines stay as written.
- **Not modelled** (applies to arm and benchmark alike):
  - whole-lot rounding (as D-D1-14);
  - the bot's other sleeves (harvest, lab, swing, experiment), which add disposals and realized short-held P&L in the live bot, so the disposal counts here are a lower bound for the live account;
  - allowances, brackets, social charges, withholding and FX conversion;
  - wash-sale-type and same-day matching rules.

  Tax years are calendar years, with tax paid on 1 January out of the account. The liquidation is on paper at the 2025-12-08 close, without cost.
- No S3 value was read or printed and no vault_open was counted (D-D2-12). No download was made. At most one process with 2 numba threads was used, in the registered run and in fix round 1.
- lib.py, lib_engine.py and lib_stats.py were not edited. No lib bug blocked this batch. One small usability note for lib: `lib.T` raises on a tz-aware Timestamp, which is what caused D-D2-10. It was handled in b_D2.py.

## Verification log

The adversarial verifier reviewed the first D2 report and raised six findings, all rated minor. Fix round 1 (b_D2_fix1.py, one run, 2026-12-17 12:17-12:21 UTC) handled them as follows. PREREG.md was checked unchanged before and after.

1. **2.6 hook result at 1,000 USD missing for D2.1 and D2.5.** Outcome: **fixed** (D-D2-13).
   - Every D2 arm was rerun with the other minimum-order rule of 2.6, as one counted variant (`D2-minorder`). That is the price-dependent minimum at 1,000 USD and, for completeness, the fixed 10 USD lot at 85 and 85 + 25 USD.
   - At 1,000 USD the price-dependent minimum gives the same path as the fixed lot (difference 0.0), so D2.1 and D2.5 are unchanged. This matches the verifier's own check.
   - At 85 USD only 30 of D2.2's 168 window runs change, with no change to any P(beat), t* or decision.
2. **D2.3's +9.1 points compared with a bar defined on another metric.** Outcome: **fixed** (D-D2-14).
   - +9.1 is now labelled as the full-span in-sample history figure (no timing haircut) and is no longer compared with the note's central-row ">= 2 points" bar.
   - The central-row figure was not computed. D2.3 is output only, so no verdict changes.
3. **D2.4 bootstrap convention and "all four cells" reading.** Outcome: **accepted, no rerun** (D-D2-15).
   - The verdict line now says the fail rests on the central row, which fails under both the 60-day and the Politis-White block.
   - D-D2-6 now names the "all four cells" reading as this batch's own choice, fixed before the run.
   - With the registered block no cell meets the rule, so D2.4 fails under every reading.
4. **Two infrastructure keys never set to `ran`.** Outcome: **fixed** (D-D2-16). `ran` lines were appended for b128ce005e35997d (development neutral checks) and f487d8b6ab5fd3cc (benchmark runs).
5. **Wording.** Outcome: **fixed**.
   - (a) "Every engine run is cut at its window end" is now "every arm and benchmark run is cut at its window end; the neutral checks run lib_engine.run and are filtered to the window" (D-D2-12). This is in the header and D-D2-1; b_D2.py's docstring keeps the registered wording because its hash is in the keys.
   - (b) The claimed dry run of main() before the rerun cannot be verified from the files. It is now stated as unverified, and nothing rests on it (D-D2-10). The verifier's recomputed keys show that the code on disk is the code that ran.
6. **Two numbers rounded differently in the summary and the verdict table.** Outcome: **fixed**.
   - X20 85 + 25 HIFO is +21.547% unrounded (+21.55% at two decimals), so +21.5% at one decimal. RR 1,000 HIFO is +34.24995% unrounded (+34.25% at two decimals), so +34.2% at one decimal. The first summary had rounded the two-decimal figures a second time.
   - The reading now says "X20 +21.5 to +22.8%" and "RR +32.5 to +34.2%", the same as the verdict table.
   - A check of the other one-decimal figures in the reading against the unrounded values in D2.json found one more case of the same kind: the D2.4 pw-block history cell at 5 years is +1.549 points (+1.55 in the table), so +1.5, not +1.6. It is corrected. Every other figure checked was rounded once.

A second verifier pass raised two findings, both rated minor. Fix round 2 (2026-12-22) changed only b_D2_report.py (the two D2.5 cells of the verdict table and one header sentence) and this log. No arm was rerun, no market data was read, out/D2/D2.json and out/D2/D2_fix1.json are unchanged, and D2 appended no line to out/trials.jsonl. PREREG.md was checked unchanged (SHA-256 2b8d6648...28014ab) before and after.

7. **One share of the PV of tax given for two rates in the D2.5 verdict cells.** Outcome: **fixed**.
   - The D2.5-L10 cell read "-47 USD at 20%, -35 USD at 40% (-0.3% of the PV of tax)". The -0.3% is the 40% share only. The D2.5-L20 cell had the same layout ("-0.0%", also the 40% share).
   - From out/D2/D2.json (85 USD), L = 10%: net -46.73 USD against a PV of tax of 6,352.8 USD at 20% (-0.74%), and -35.36 USD against 12,705.6 USD at 40% (-0.28%). L = 20%: -5.86 USD (-0.09%) at 20% and -4.45 USD (-0.04%) at 40%. These match the verifier's re-derivation.
   - b_D2_report.py now prints one share per rate, at one decimal like the D2.5 detail table: L = 10%: -47 USD (-0.7%) at 20%, -35 USD (-0.3%) at 40%; L = 20%: -6 USD (-0.1%) at 20%, -4 USD (-0.0%) at 40%. RESULTS_D2.md was regenerated from it. The D2.5 detail table and the reading ("-0.7% to -0.0%") were already correct and are unchanged. The arm is output only, so no verdict depends on it.
8. **Verifier disclosure: 5 rows of the full-store V7ns benchmark ledger dated 2026-12-03 to 2026-12-09 (S3) were printed by one of the verifier's own exploratory scripts.** Outcome: **noted; not a D2 defect; no change to D2; the register decision is left to the coordinator.**
   - The read happened in the verifier's script, not in any D2 code. D2's code still reads and prints no S3 value (D-D2-12), and no D2 number or verdict depends on the rows (the verifier's later scripts cut at 2025-12-08).
   - PREREG owes one `vault_open` (in `vault_2025`) for "any batch that reads S3 outcomes" (2.3; the register line is set out in 2.9). D2 did not read them, so this batch appends no `vault_open` line: a line written under D2's name would record a read that D2 did not make. Whether the program-level register counts the verifier's read as one opening is the coordinator's decision under 2.9, as the verifier says.
   - For the coordinator: if it is counted, it enters only the `vault_2025` count that feeds the contamination discount (D6.3), not any family's N (2.9). S3 is already kill-only and was already opened more than 10 times (PREREG 2.3). The rows are V7ns benchmark rows, not a candidate's, and they end on 2026-12-09, before the forward vault starts on 2026-12-13, so the forward vault was not touched.

Final verdicts after fix rounds 1 and 2 (unchanged):
- D2.1-HIFO and D2.1-TAXMIN: passed. Each is listed as a question for the accountant under F20, F40, X20, X40 and RR.
- D2.2: ran, output only. The t* < 50% (never sold) flag is raised.
- D2.3: ran, output only (screening).
- D2.4-HS30: failed. The fail rests on the central row.
- D2.5-L10 and D2.5-L20: ran, output only. Both are upper bounds with negative net value.

## Trial records (2.9)

out/trials.jsonl lines of this batch (append-only). Registered run: 7 arms in family `deterministic` (D2.1-HIFO, D2.1-TAXMIN, D2.2, D2.3, D2.4-HS30, D2.5-L10, D2.5-L20), each registered before the run and updated to `ran` (and `passed` or `failed` where the entry has a decision rule; sr is empty: no entry of D2 has a t statistic); one counted variant (D2.4-HS30-pwblock); infrastructure keys for the development neutral checks, the benchmark runs and the post-run diagnostic (D-D2-11). The 9 keys of the aborted first attempt are `archived` (D-D2-10). Fix round 1 added one counted variant (`D2-minorder`, the 2.6 minimum-order rule, `ran`, decides nothing) and the `ran` lines of the development and benchmark infrastructure keys (D-D2-16).

| kind | family | name | status | sr | n | key (first 16) | note |
|---|---|---|---|---|---|---|---|
| research | infrastructure | batch D2: development neutral checks of the D2 engine wrapper (share switch, cut at the window  | registered |  |  | b128ce005e35997d |  |
| test | deterministic | D2.1-HIFO gap_after_tax_goal_by_rule_type-H1: batch D2 (tax lots and after-tax comparisons, gen | registered |  |  | 480421318c8d91d6 |  |
| test | deterministic | D2.1-TAXMIN gap_after_tax_goal_by_rule_type-H1: batch D2 (tax lots and after-tax comparisons, g | registered |  |  | 0c28054d77e70321 |  |
| test | deterministic | D2.2 deposits_custody_tax-H5: batch D2 (tax lots and after-tax comparisons, generic rule types) | registered |  |  | b0312c41b052553a |  |
| test | deterministic | D2.3 gap_after_tax_goal_by_rule_type-H3: batch D2 (tax lots and after-tax comparisons, generic  | registered |  |  | 4468299daefb823d |  |
| test | deterministic | D2.4-HS30 gap_after_tax_goal_by_rule_type-H5: batch D2 (tax lots and after-tax comparisons, gen | registered |  |  | 96008a7055e0857b |  |
| test | deterministic | D2.5-L10 out_of_box-H7: batch D2 (tax lots and after-tax comparisons, generic rule types) | registered |  |  | e24906c3a5ee74e4 |  |
| test | deterministic | D2.5-L20 out_of_box-H7: batch D2 (tax lots and after-tax comparisons, generic rule types) | registered |  |  | e308db36fe1c28d6 |  |
| variant | deterministic | D2.4-HS30-pwblock gap_after_tax_goal_by_rule_type-H5: the D2.4 runs with the Politis-White mean | registered |  |  | 34cc157a1344e735 | sensitivity, decides nothing |
| research | infrastructure | batch D2: benchmark runs (V7ns, v7z and drift-absorption ledgers, 5-year windows, hold, bootstr | registered |  |  | 12bc6d88d74a66dc |  |
| test | deterministic | D2.1-HIFO gap_after_tax_goal_by_rule_type-H1: batch D2 (tax lots and after-tax comparisons, gen | archived |  |  | 480421318c8d91d6 | aborted attempt: crashed at the start of D2.2 windows (tz-aware timestamp passed to lib.T, D-D2-10); D2.1 computed in memory only; no result written, printed or inspected; superseded by the rerun |
| test | deterministic | D2.1-TAXMIN gap_after_tax_goal_by_rule_type-H1: batch D2 (tax lots and after-tax comparisons, g | archived |  |  | 0c28054d77e70321 | aborted attempt: crashed at the start of D2.2 windows (tz-aware timestamp passed to lib.T, D-D2-10); D2.1 computed in memory only; no result written, printed or inspected; superseded by the rerun |
| test | deterministic | D2.2 deposits_custody_tax-H5: batch D2 (tax lots and after-tax comparisons, generic rule types) | archived |  |  | b0312c41b052553a | aborted attempt: crashed at the start of D2.2 windows (tz-aware timestamp passed to lib.T, D-D2-10); D2.1 computed in memory only; no result written, printed or inspected; superseded by the rerun |
| test | deterministic | D2.3 gap_after_tax_goal_by_rule_type-H3: batch D2 (tax lots and after-tax comparisons, generic  | archived |  |  | 4468299daefb823d | aborted attempt: crashed at the start of D2.2 windows (tz-aware timestamp passed to lib.T, D-D2-10); D2.1 computed in memory only; no result written, printed or inspected; superseded by the rerun |
| test | deterministic | D2.4-HS30 gap_after_tax_goal_by_rule_type-H5: batch D2 (tax lots and after-tax comparisons, gen | archived |  |  | 96008a7055e0857b | aborted attempt: crashed at the start of D2.2 windows (tz-aware timestamp passed to lib.T, D-D2-10); D2.1 computed in memory only; no result written, printed or inspected; superseded by the rerun |
| test | deterministic | D2.5-L10 out_of_box-H7: batch D2 (tax lots and after-tax comparisons, generic rule types) | archived |  |  | e24906c3a5ee74e4 | aborted attempt: crashed at the start of D2.2 windows (tz-aware timestamp passed to lib.T, D-D2-10); D2.1 computed in memory only; no result written, printed or inspected; superseded by the rerun |
| test | deterministic | D2.5-L20 out_of_box-H7: batch D2 (tax lots and after-tax comparisons, generic rule types) | archived |  |  | e308db36fe1c28d6 | aborted attempt: crashed at the start of D2.2 windows (tz-aware timestamp passed to lib.T, D-D2-10); D2.1 computed in memory only; no result written, printed or inspected; superseded by the rerun |
| variant | deterministic | D2.4-HS30-pwblock gap_after_tax_goal_by_rule_type-H5: the D2.4 runs with the Politis-White mean | archived |  |  | 34cc157a1344e735 | aborted attempt: crashed at the start of D2.2 windows (tz-aware timestamp passed to lib.T, D-D2-10); D2.1 computed in memory only; no result written, printed or inspected; superseded by the rerun |
| research | infrastructure | batch D2: benchmark runs (V7ns, v7z and drift-absorption ledgers, 5-year windows, hold, bootstr | archived |  |  | 12bc6d88d74a66dc | aborted attempt: crashed at the start of D2.2 windows (tz-aware timestamp passed to lib.T, D-D2-10); D2.1 computed in memory only; no result written, printed or inspected; superseded by the rerun |
| test | deterministic | D2.1-HIFO gap_after_tax_goal_by_rule_type-H1: batch D2 (tax lots and after-tax comparisons, gen | registered |  |  | cb2108a53d980f65 |  |
| test | deterministic | D2.1-TAXMIN gap_after_tax_goal_by_rule_type-H1: batch D2 (tax lots and after-tax comparisons, g | registered |  |  | 0f453dd6bd415d6c |  |
| test | deterministic | D2.2 deposits_custody_tax-H5: batch D2 (tax lots and after-tax comparisons, generic rule types) | registered |  |  | 7e5056ab365cc0b0 |  |
| test | deterministic | D2.3 gap_after_tax_goal_by_rule_type-H3: batch D2 (tax lots and after-tax comparisons, generic  | registered |  |  | 43cc1439e95c8460 |  |
| test | deterministic | D2.4-HS30 gap_after_tax_goal_by_rule_type-H5: batch D2 (tax lots and after-tax comparisons, gen | registered |  |  | 0e0b82d38841f303 |  |
| test | deterministic | D2.5-L10 out_of_box-H7: batch D2 (tax lots and after-tax comparisons, generic rule types) | registered |  |  | cbdf2085d3cdbb46 |  |
| test | deterministic | D2.5-L20 out_of_box-H7: batch D2 (tax lots and after-tax comparisons, generic rule types) | registered |  |  | 7455a7ee3314fd6a |  |
| variant | deterministic | D2.4-HS30-pwblock gap_after_tax_goal_by_rule_type-H5: the D2.4 runs with the Politis-White mean | registered |  |  | e0188c45a6e4ef0f | sensitivity, decides nothing |
| research | infrastructure | batch D2: benchmark runs (V7ns, v7z and drift-absorption ledgers, 5-year windows, hold, bootstr | registered |  |  | f487d8b6ab5fd3cc |  |
| test | deterministic | D2.1-HIFO gap_after_tax_goal_by_rule_type-H1: batch D2 (tax lots and after-tax comparisons, gen | ran |  | 3 | cb2108a53d980f65 |  |
| test | deterministic | D2.1-HIFO gap_after_tax_goal_by_rule_type-H1: batch D2 (tax lots and after-tax comparisons, gen | passed |  | 3 | cb2108a53d980f65 | listed for the accountant under F20,F40,X20,X40,RR (>= +2% vs FIFO at all three sizes) |
| test | deterministic | D2.1-TAXMIN gap_after_tax_goal_by_rule_type-H1: batch D2 (tax lots and after-tax comparisons, g | ran |  | 3 | 0f453dd6bd415d6c |  |
| test | deterministic | D2.1-TAXMIN gap_after_tax_goal_by_rule_type-H1: batch D2 (tax lots and after-tax comparisons, g | passed |  | 3 | 0f453dd6bd415d6c | listed for the accountant under F20,F40,X20,X40,RR (>= +2% vs FIFO at all three sizes) |
| test | deterministic | D2.2 deposits_custody_tax-H5: batch D2 (tax lots and after-tax comparisons, generic rule types) | ran |  | 168 | 7e5056ab365cc0b0 | output only; flag t* < 50% (never sold): raised |
| test | deterministic | D2.3 gap_after_tax_goal_by_rule_type-H3: batch D2 (tax lots and after-tax comparisons, generic  | ran |  | 8 | 43cc1439e95c8460 | output only (screening) |
| test | deterministic | D2.4-HS30 gap_after_tax_goal_by_rule_type-H5: batch D2 (tax lots and after-tax comparisons, gen | ran |  | 10000 | 0e0b82d38841f303 |  |
| test | deterministic | D2.4-HS30 gap_after_tax_goal_by_rule_type-H5: batch D2 (tax lots and after-tax comparisons, gen | failed |  | 10000 | 0e0b82d38841f303 | rule not met in all four cells at 3 and 5 y (central no-deposit cell: not met) |
| variant | deterministic | D2.4-HS30-pwblock gap_after_tax_goal_by_rule_type-H5: the D2.4 runs with the Politis-White mean | ran |  | 10000 | e0188c45a6e4ef0f | sensitivity, decides nothing |
| test | deterministic | D2.5-L10 out_of_box-H7: batch D2 (tax lots and after-tax comparisons, generic rule types) | ran |  | 3 | cbdf2085d3cdbb46 | output only; upper bound (wash-sale-type rules not modelled) |
| test | deterministic | D2.5-L20 out_of_box-H7: batch D2 (tax lots and after-tax comparisons, generic rule types) | ran |  | 3 | 7455a7ee3314fd6a | output only; upper bound (wash-sale-type rules not modelled) |
| research | infrastructure | batch D2: post-run diagnostic of the exact-engine calibration gap of the tax kernel at 85 + 25  | registered |  |  | ae574db59e9adc67 |  |
| research | infrastructure | batch D2: post-run diagnostic of the exact-engine calibration gap of the tax kernel at 85 + 25  | ran |  |  | ae574db59e9adc67 | post-run diagnostic, decides nothing |
| variant | deterministic | D2-minorder gap_after_tax_goal_by_rule_type-H1/-H3/-H5, deposits_custody_tax-H5, out_of_box-H7: | registered |  |  | 628e4425d224af32 | 2.6 minimum-order variant, decides nothing |
| research | infrastructure | batch D2: development neutral checks of the D2 engine wrapper (share switch, cut at the window  | ran |  |  | b128ce005e35997d | status line added in fix round 1 (verifier finding 4): the development neutral checks ran on 2026-12-17 before the first registered attempt (code: b_D2_diag.py, DEV_NEUTRAL); only differences and run times were printed |
| research | infrastructure | batch D2: benchmark runs (V7ns, v7z and drift-absorption ledgers, 5-year windows, hold, bootstr | ran |  |  | f487d8b6ab5fd3cc | status line added in fix round 1 (verifier finding 4): the benchmark runs, ledgers, bootstrap inputs and exact-engine calibration of the registered run (2026-12-17 11:50-11:54 UTC) |
| variant | deterministic | D2-minorder gap_after_tax_goal_by_rule_type-H1/-H3/-H5, deposits_custody_tax-H5, out_of_box-H7: | ran |  | 195 | 628e4425d224af32 | 2.6 minimum-order variant of every D2 arm, decides nothing |
