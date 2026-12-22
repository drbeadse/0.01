# RESULTS_D14: batch D14, pre-registered diagnostics: on-chain pruning and timing luck (research_V0.11)

PREREG.md SHA-256 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab (checked before the registered run, after it (2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab), before and after the fix-round rerun (2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab, 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab) and when this file was written (2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab): unchanged). Code: b_D14.py (the registered run; SHA-256 c5d93f426394667b..., not edited after the run), b_D14_fix1.py (fix round 1: the counted rerun of D14.4 (b); SHA-256 b1fba3b48cbff70e..., recorded by the rerun and unchanged now), b_D14_report.py (this file; presentation only). lib.py, lib_engine.py and lib_stats.py were imported, not edited; frozen/ was read only. Registered run started 2026-12-17 16:16:24 UTC (682.0 s); fix-round rerun started 2026-12-22 01:17:42 UTC (292.1 s); both with 2 worker processes of 1 thread each and no download. Deterministic entries, family `deterministic` (PREREG sections 14 and 26). No data after engine day 2025-12-08 entered any computation: the Bitstamp minutes are read by UTC calendar day through 2025-12-09 and cut at 2025-12-09 00:00 UTC on load (that minute closes engine day 2025-12-08). In the registered run, two inputs held later rows and were truncated on load: lib's cached V7ns benchmark series (built on all minutes, used only by the hour-0 check) were reindexed to days up to 2025-12-08, and the full frozen/cm_btc.csv (rows to 2026-05) was reindexed to the engine's days up to 2025-12-08. The fix-round rerun reads a copy of the Coin Metrics file cut at 2025-12-08 (6184 of 6351 rows) and no cached series, and reproduces every registered D14.4 book exactly (below). So no S3 number exists here and no vault_open was counted.

Checks inside the registered run: hour 0 (the live 00:00 UTC clock) rebuilt from the minutes at the cut reproduces lib's L.5 V7ns benchmark series exactly (85 and 250 USD, price-dependent minimum; 1,000 USD, the frozen 10 USD minimum; cex0 and cex25; max relative difference 0.0 on 4,361 daily marks each); the common-clock marks rebuilt from each run's ledger match the engine's own daily values (max relative difference 2.7e-15 over 288 runs). Before the run, only the hour-0 input build was checked on real data (lib's E0 and band-size inputs reproduced, max |difference| 0).

Checks of the fix-round rerun (D-D14-10): (i) before it, an outcome-free input check built clocks 0 and 23 with the full and with the cut Coin Metrics file: every array the engine reads, at both costs, is identical (01:14:38 fix1 check clock 0 identical; 01:15:21 fix1 check clock 23 identical); (ii) the rerun's engine with one tranche reproduces all 288 registered single-hour books of D14.4 (24 clocks x 6 books x 2 costs): max relative difference of the daily marks 5.0e-08 against D14_4_marks.csv.gz (stored at 8 significant digits), and every per-hour metric of D14.json (CAGR, MaxDD, CVaR 5%, Sharpe, final value, trades, cost, minimum-blocked share, S1 and S2 CAGR) identical at its stored precision (max difference 0.0e+00); (iii) the registered sub-account reading recomputed from those books equals the registered D14.4 (b) numbers (max abs difference 0.0e+00); (iv) every account rebuilt from its order ledger equals the engine's last value (max relative difference 4.9e-15); (v) on synthetic data (2.13), the one-tranche engine equals lib_engine.run (b_D14.book) on the same inputs (max relative difference 4.3e-15, 2 schedules x 4 clocks x 6 books x 2 costs), and the multi-tranche engine equals an independent pure-Python implementation of the D-D14-10 specification (max relative difference 4.4e-16 and identical order counts in 12 configurations of both the single-account and the pooled mode).

Crash registry: no D14 entry uses a crash-registry event (E/F events of 2.7), so the borderline set of L.1 does not apply here. D14 adds nothing to any F-* family N (deterministic family).

## Verdict

| entry | hypothesis | result (as pre-registered) | consequence | register status |
|---|---|---|---|---|
| D14.1 | onchain_valuation-H9 | Spearman rho on 2014-01-01..2025-12-08 outside halving windows: Puell (issuance) vs P/SMA365 **0.968**; S2F vs time **0.991**; NUPL vs MVRV **1.000** (identity); valuation momentum VM1 / VM2 vs V7's trend features (largest) **0.793 / 0.763** (both with trend_100) | **Puell, S2F and NUPL are dropped from all future families** (rho >= 0.9); **valuation momentum is not dropped** (rho < 0.9: it stays a candidate and must be counted if a later family uses it) | passed (at least one metric dropped) |
| D14.2 | onchain_valuation-H12 (merged books_crypto-H8) | 'price > VWAP155' agrees with sign(trend_100) on **89.6%** of days and with sign(trend_200) on 79.0%; larger agreement 89.6% >= 80%; rho(log P/VWAP155, trend_100) = 0.930 | **redundant: onchain_valuation-H12 and books_crypto-H8 are dropped** (no return test in a later PREREG). Reading-dependent: see the flag | failed (redundant) |
| D14.3 | onchain_valuation-H15V | counting rule recorded; the reproduction check matches the note: the sigma windows differ at 2 of 4 tops (2017, 2021) | **every sigma window of an MVRV-Z threshold rule counts as a separate trial (at least 3) in any future on-chain family** | ran |
| D14.4 (a) | books_systematic-H9V | 24 decision hours, 85 USD cex0: CAGR 49.0..71.7% (median 62.0%), **cross-hour SD 6.62 points**; MaxDD -76.6..-63.9%, **SD 3.39 points**; hour 0 (live clock) CAGR 71.0%, rank 2 of 24 | diagnostic (feeds the owner's expectations; see the flag on hour 0) | ran |
| D14.4 (b) | books_systematic-H9V | **fix round 1 (D-D14-10, supersedes the registered construction):** one account whose 4 tranches each hold 1/4 of the account at their own decisions, 1,000 USD, vs the 24 single hours: SD of CAGR 3.15 vs 6.49 (ratio **0.484**), SD of MaxDD 1.09 vs 3.39 (ratio **0.320**), median CAGR 62.00% vs 62.69% at cex0: not met (median CAGR 0.69 points lower); at cex25 ratios **0.521** / 0.392, median 58.68% vs 56.95%: not met (CAGR SD ratio 0.521 > 0.5) | **tranching is not listed; timing luck accepted** (2.12: nothing changes the live core either way). Reading-dependent: of the 7 readings computed, only 'sub-accounts' (the registered construction, which departs from the PREREG wording) meets the rule; see the flag | failed (fix round 1; the registered 'passed' line is archived as superseded) |

### Flags for the owner or the architect

- **D14.4 (a): the live 00:00 UTC clock is one of the luckiest of the 24.** At 85 USD cex0 hour 0 earns 71.0% a year (MaxDD -65.5%: the charter's V7ns figures of about 71% and -65.5%), rank 2 of 24 over 2014-01-01..2025-12-08 (rank 8 in S1, **rank 1 in S2**: 43.7% against a cross-hour median of 29.5%). The median over the 24 clocks is 62.0% and the worst hour (11:00) 49.0%. Earlier research chose V7's design on the 00:00 UTC clock with these same years (2.3: S1 and S2 are not fresh), so part of hour 0's lead may be in-sample fit rather than a property of that hour; the cross-hour median and spread are the less optimistic basis for the owner's expectations (a diagnostic, it changes nothing).
- **D14.4 (b): tranching is not listed; the registered pass did not survive the construction fix (fix round 1).** The registered run summed 4 sub-accounts that each started with 1/4 of the capital and were never brought back to 1/4 (D-D14-7). By 2025-12-08 the tranche weights inside an account had drifted to 0.09..0.50 (1,000 USD, cex0; 0.12..0.51 at cex25), so the account was no longer '4 tranches each holding 1/4 of the target', and summing compounding books adds return that does not come from tranching. That construction met the rule at both costs (cex0 SD ratios 0.418 / 0.364, median gap +0.33 points; cex25 0.456 / 0.421, +2.15). Rerun as one account in which each tranche is re-sized to 1/4 of the account at each of its decisions (D-D14-10; the re-sizing trades are real orders, charged with fees and spread), the spread across clocks falls but the rule is not met: at cex0 both SD ratios pass (0.484 / 0.320) but the tranched median CAGR is 0.69 points below the single-hour median; at cex25 the median is 1.73 points higher but the CAGR SD ratio is 0.521, above 0.5. The pooled account (one core inventory at the mean of the 4 targets, which nets the tranches' changes and drift into one order) fails at cex0 (median gap -0.86 points) and meets it at cex25. The verifier's four periodic-reset readings (the sub-books' returns set back to 1/4 after each day, month, quarter or year close, re-sizing not charged) all fail (cex0 median gaps -0.33..-0.16 points; cex25 CAGR SD ratios 0.520..0.530). Only the never-rebalanced sub-accounts pass. So, read as PREREG section 26 words it, tranching is not listed (register: failed); the label 'reading-dependent' records that one computed reading, the superseded construction, passes. (1) What tranching does at 1,000 USD in one account: it roughly halves the spread across clocks (CAGR SD 3.15 vs 6.49 points, MaxDD SD 1.09 vs 3.39 at cex0) without raising the typical outcome (median CAGR 62.00% vs 62.69% at cex0), and the schedule that contains the live hour ({0, 6, 12, 18}) earns 61.8% against hour 0's 71.4% at 1,000 USD cex0. It places about 4.1 times as many orders (190 vs 47 a year) at about the same proportional cost (0.28% vs 0.27% of mean value a year at cex0; 4.10% vs 3.99% at cex25), because the fees are proportional. (2) Caveats that apply to every reading: every book starts on 2014-01-01 and compounds (a 1,000 USD single-hour book ends at a median of 335 thousand USD on 2025-12-08), so the 0.00026 BTC minimum, which first exceeds 10 USD in 2021, hardly ever bound differently from the 10 USD minimum at 250 or 1,000 USD (the 'fixed' rows equal the price-rule rows exactly in the registered construction, and within 0.034 points of CAGR in the one-account reading, whose re-sizing orders are smaller). The test therefore does not measure the minimum-order friction of a 1,000 USD account today, which was the hypothesis's reason for a cost-aware test: at the 2025-12-08 close of 90639 USD the minimum is 23.6 USD, 9.4% of a 250 USD tranche (2.4% of a single 1,000 USD book), against V7ns's 2% rebalancing band. Each SD is taken over only 6 schedules (an SD from 6 values has a relative standard error of about 30%), and the deciding margins are small (cex25 CAGR SD ratio 0.521 against 0.5; cex0 median gap -0.69 points), so this fail means 'not shown', not 'shown harmful'. A later PREREG that wants a cost-aware tranching test at 1,000 USD should use rolling start dates or a capped account size (so the minimum binds as it would today) and a dispersion measure with more than 6 draws. The 250 USD feasibility report fails too in one account (cex0: median CAGR 2.88 points lower; cex25: CAGR SD ratio 0.537 > 0.5).
- **D14.2 is reading-dependent.** The pre-registered reading takes the larger of the two agreements (V7's trend sign = sign(trend_100) or sign(trend_200)): 89.6% with trend_100, so the proxy is redundant. Read against sign(trend_200) alone, the agreement is 79.0%, just under 80%, and the proxy would count as new information. Taking the mean of the two agreements (84.3%) also gives 'redundant'; only the reading 'must agree with both' would make the proxy new information. The other numbers point to redundancy: the continuous rho of log(P/VWAP155) with trend_100 is 0.930, and the state agrees with the trend basket's majority on 95.0% of the days without a tie.
- **D14.1: two readings matter.** (1) Puell's drop rests on the pre-registered halving exclusion: on all days rho = 0.857, because the issuance step after each halving is the only thing Puell adds to P/SMA365. (2) Valuation momentum is not dropped, but its proxy uses MVRV alone (CryptoQuant's P&L index also uses SOPR, which the frozen file does not have; D-D14-2); its largest rho is with trend_100 (0.793 / 0.763). A later on-chain family that uses valuation momentum must count it as a trial and should report its correlation with V7's trend features.

## D14.1 onchain_valuation-H9: redundancy pruning

Coin Metrics community file, own dates; SMA365 = 365-row trailing mean. Halving windows (excluded): 2012-11-28..2013-11-27, 2016-07-09..2017-07-08, 2020-05-11..2021-05-10, 2024-04-20..2025-04-19. Primary span 2014-01-01..2025-12-08 outside these windows (3265 days); the full span to 2025-12-08 and all days are printed beside. Rule: |rho| >= 0.9 on the primary span outside halving windows -> dropped.

| pair | rho, 2014-2025 outside halvings (decides) | n | rho, 2014-2025 all days | rho, full span outside halvings | rho, full span all days | metric | decision |
|---|---|---|---|---|---|---|---|
| log Puell (issuance) vs log P/SMA365 | 0.9679 | 3265 | 0.8569 | 0.9716 | 0.8855 | Puell (issuance) | dropped |
| log Puell (revenue) vs log P/SMA365 (reported) | 0.9649 | 3265 | 0.8692 | 0.9692 | 0.8942 | n/a | reported |
| S2F vs time | 0.9913 | 3265 | 0.9964 | 0.9963 | 0.9984 | S2F | dropped |
| NUPL vs MVRV (identity) | 1.0000 | 3265 | 1.0000 | 1.0000 | 1.0000 | NUPL | dropped |

Valuation momentum (MVRV-only proxy, D-D14-2) against V7's trend features, on V7's daily rows (rho, 2014-2025 outside halving windows; full span beside):

| feature | VM1 = log MVRV - SMA365 | VM1 full span | VM2 = log SMA30/SMA365 of MVRV | VM2 full span |
|---|---|---|---|---|
| trend_10 | 0.328 | 0.326 | 0.121 | 0.135 |
| trend_20 | 0.473 | 0.469 | 0.242 | 0.255 |
| trend_50 | 0.682 | 0.672 | 0.569 | 0.562 |
| trend_100 | 0.793 | 0.751 | 0.763 | 0.706 |
| trend_200 | 0.704 | 0.617 | 0.732 | 0.629 |
| trend_400 | 0.184 | 0.047 | 0.213 | 0.060 |
| trend_basket | 0.760 | 0.754 | 0.637 | 0.634 |
| mvrv_30 (V7 on-chain momentum, reported) | 0.458 | 0.444 | 0.234 | 0.231 |

Largest |rho| over the 7 trend features (trend_10..trend_400 and the basket; mvrv_30 is reported, not used): VM1 0.793 (trend_100), VM2 0.763 (trend_100): both below 0.9, so valuation momentum is not dropped. Dropped: Puell (issuance), S2F, NUPL. Kept: valuation momentum VM1, valuation momentum VM2.

## D14.2 onchain_valuation-H12 (merged books_crypto-H8): is the VWAP155 proxy new information?

VWAP155 = 155-day volume-weighted typical price of the Bitstamp minutes (flag-1 minutes carry no weight); state = engine close > VWAP155; 4360 days 2014-01-01..2025-12-08; the state is 'above' on 60.2% of days. Rule: the larger agreement with sign(trend_100) or sign(trend_200) < 80% -> new information.

| comparison | agreement | n |
|---|---|---|
| sign(trend_100) (decides with trend_200) | 89.6% | 4360 |
| sign(trend_200) (decides with trend_100) | 79.0% | 4360 |
| trend basket majority, ties excluded (reported) | 95.0% | 3530 |
| trend basket majority, ties as disagreement (reported) | 76.9% | 4360 |

Larger agreement 89.6% -> **redundant: onchain_valuation-H12 and books_crypto-H8 dropped**. S1: 88.7% / 79.4% (trend_100 / trend_200); S2: 91.5% / 78.2%.

| Spearman rho | value |
|---|---|
| log(P/VWAP155) vs trend_100 | 0.930 |
| log(P/VWAP155) vs trend_200 | 0.679 |
| state vs trend_100 | 0.793 |
| state vs trend_200 | 0.597 |
| log(P/VWAP155) vs trend_basket (reported) | 0.842 |

Agreement by year (reported):

| year | days | with trend_100 | with trend_200 | share above VWAP155 |
|---|---|---|---|---|
| 2014 | 365 | 85.8% | 62.5% | 39.7% |
| 2015 | 365 | 81.4% | 86.0% | 39.2% |
| 2016 | 366 | 79.2% | 98.4% | 98.4% |
| 2017 | 365 | 99.7% | 99.7% | 99.7% |
| 2018 | 365 | 86.3% | 70.7% | 15.1% |
| 2019 | 365 | 95.3% | 70.1% | 49.0% |
| 2020 | 366 | 88.8% | 84.4% | 83.1% |
| 2021 | 365 | 92.9% | 63.3% | 71.2% |
| 2022 | 365 | 95.3% | 84.7% | 0.0% |
| 2023 | 365 | 89.6% | 80.0% | 81.4% |
| 2024 | 366 | 90.4% | 73.8% | 79.0% |
| 2025 | 342 | 90.6% | 74.0% | 67.3% |

## D14.3 onchain_valuation-H15V: MVRV-Z thresholds are a family (counting rule)

**Recorded counting rule:** every sigma window of an MVRV-Z threshold rule counts as a separate trial in any future on-chain family (at least 3: expanding, 2-year, 1-year). The register line (deterministic, status ran) carries it. The note's result: onchain_valuation.md (H15V): expanding sigma reaches 7 before the 2013, 2017 (2017-12-06..12-19) and 2021 tops (2021-02-19..02-21) and not in 2025; 2-year and 1-year windows reach 7 only in 2013; criterion met.

Reproduction check (decides nothing): MVRV-Z = (market cap - realized cap) / SD of market cap over an expanding window (from 365 rows), 730 rows or 365 rows; days with Z >= 7 within [top - 365 days, top + 30 days]; Coin Metrics to 2025-12-08.

| cycle | top (max PriceUSD) | expanding: first..last (days) | 2-year: first..last (days) | 1-year: first..last (days) | max Z (exp / 2y / 1y) | windows differ |
|---|---|---|---|---|---|---|
| 2013 | 2013-12-04 (1135 USD) | 2013-03-27..2013-12-04 (26) | 2013-04-03..2013-11-30 (16) | 2013-04-09..2013-04-09 (1) | 10.65 / 9.48 / 7.15 | no |
| 2017 | 2017-12-16 (19641 USD) | 2017-12-06..2017-12-19 (14) | never (0) | never (0) | 10.08 / 6.25 / 5.39 | yes |
| 2021 | 2021-11-08 (67542 USD) | 2021-02-19..2021-02-21 (2) | never (0) | never (0) | 7.15 / 6.19 / 5.41 | yes |
| 2025 | 2025-10-06 (124824 USD) | never (0) | never (0) | never (0) | 3.35 / 3.26 / 5.42 | no |

The windows differ at 2 of 4 tops, so 'family, not rule' holds (reproduced); the dates match the note's (expanding sigma 2017-12-06..12-19 and 2021-02-19..02-21; 2-year and 1-year only in 2013; nothing in 2025).

## D14.4 (a) books_systematic-H9V: timing luck across 24 decision hours (diagnostic)

The whole daily clock of the frozen V7 moved to hh:00 UTC (features, model, confirmation, range-bid windows and target rebuilt on days ending at hh:00); V7ns (short 0, no interest, range bid on), start 2014-01-01 on each clock, minimum max(10 USD, 0.00026 BTC x price) per order. Every book is marked at each real UTC day's engine close (2014-01-01..2025-12-08, 4,360 daily returns). SD = cross-hour standard deviation (ddof 1) over the 24 clocks, in percentage points.

| cost | book | CAGR median | CAGR SD | CAGR min..max (worst / best hour) | MaxDD median | MaxDD SD | MaxDD min..max | CVaR 5% SD | hour 0 CAGR (rank) | own-clock SD CAGR / MaxDD | S1 / S2 CAGR SD | trades a year (median) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cex0 | 85 USD (primary) | 62.05% | **6.62** | 49.0..71.7 (11 / 20) | -67.75% | **3.39** | -76.6..-63.9 | 0.254 | 71.03% (2) | 6.61 / 3.84 | 9.87 / 6.99 | 42.0 |
| cex0 | 250 USD | 62.59% | **6.55** | 48.9..72.1 (11 / 20) | -67.90% | **3.52** | -75.6..-62.5 | 0.252 | 71.94% (2) | 6.54 / 4.10 | 9.72 / 6.99 | 43.5 |
| cex0 | 1,000 USD | 62.69% | **6.49** | 48.9..72.0 (11 / 20) | -67.67% | **3.39** | -74.9..-63.2 | 0.251 | 71.42% (3) | 6.49 / 3.98 | 9.59 / 6.99 | 46.5 |
| cex0 | 1,000 USD, 10 USD minimum (2.6 default, reported) | 62.69% | **6.49** | 48.9..72.0 (11 / 20) | -67.67% | **3.39** | -74.9..-63.2 | 0.251 | 71.42% (3) | 6.49 / 3.98 | 9.59 / 6.99 | 46.5 |
| cex0 | 62.5 USD (tranche sub-book) | 59.80% | **6.48** | 46.6..70.8 (11 / 00) | -67.81% | **3.21** | -75.5..-61.4 | 0.254 | 70.77% (1) | 6.47 / 3.64 | 9.32 / 6.99 | 40.0 |
| cex25 | 85 USD (primary) | 56.14% | **7.00** | 46.6..67.8 (12 / 03) | -68.15% | **3.16** | -76.9..-64.1 | 0.248 | 65.99% (5) | 7.00 / 3.65 | 9.63 / 7.16 | 35.3 |
| cex25 | 250 USD | 56.79% | **6.71** | 47.7..68.5 (12 / 03) | -68.49% | **3.45** | -76.1..-62.2 | 0.252 | 66.94% (3) | 6.71 / 3.94 | 9.14 / 7.16 | 37.1 |
| cex25 | 1,000 USD | 56.95% | **6.70** | 48.0..68.7 (12 / 03) | -68.44% | **3.27** | -75.6..-63.6 | 0.251 | 66.34% (5) | 6.70 / 3.81 | 9.10 / 7.16 | 40.2 |
| cex25 | 1,000 USD, 10 USD minimum (2.6 default, reported) | 56.95% | **6.70** | 48.0..68.7 (12 / 03) | -68.44% | **3.27** | -75.6..-63.6 | 0.251 | 66.34% (5) | 6.70 / 3.81 | 9.10 / 7.16 | 40.2 |
| cex25 | 62.5 USD (tranche sub-book) | 55.22% | **6.57** | 45.6..66.5 (11 / 21) | -68.07% | **3.04** | -75.8..-64.1 | 0.252 | 65.78% (2) | 6.57 / 3.43 | 8.82 / 7.16 | 34.7 |

The 1,000 USD and 250 USD books with the 10 USD minimum equal the price-rule books exactly (D-D14-6): the 0.00026 BTC term first exceeds 10 USD in 2021, when every book started in 2014 had compounded far above its starting size.

Per hour, 85 USD, cex0 (primary) and 1,000 USD, cex25:

| hour | 85 cex0 CAGR | MaxDD | CVaR 5% | Sharpe | S1 CAGR | S2 CAGR | trades/yr | cost %/yr | 1,000 cex25 CAGR | MaxDD |
|---|---|---|---|---|---|---|---|---|---|---|
| 00 | 71.03% | -65.5% | -6.57% | 1.276 | 86.4% | 43.7% | 52.1 | 0.37 | 66.34% | -63.6% |
| 01 | 62.17% | -66.6% | -6.86% | 1.154 | 80.5% | 30.4% | 48.8 | 0.32 | 63.67% | -65.8% |
| 02 | 64.19% | -67.1% | -6.67% | 1.195 | 80.5% | 35.5% | 31.6 | 0.16 | 65.26% | -66.4% |
| 03 | 69.69% | -65.8% | -6.35% | 1.275 | 92.2% | 31.8% | 31.6 | 0.19 | 68.67% | -64.5% |
| 04 | 67.42% | -66.5% | -6.64% | 1.225 | 89.7% | 29.9% | 36.1 | 0.22 | 65.70% | -65.3% |
| 05 | 55.93% | -69.5% | -7.12% | 1.067 | 82.1% | 13.8% | 44.7 | 0.31 | 53.30% | -69.8% |
| 06 | 53.54% | -73.4% | -6.99% | 1.051 | 68.7% | 26.8% | 38.3 | 0.27 | 50.06% | -74.1% |
| 07 | 51.01% | -76.6% | -6.82% | 1.033 | 64.2% | 27.3% | 60.2 | 0.54 | 50.42% | -75.4% |
| 08 | 56.61% | -71.1% | -6.62% | 1.107 | 71.3% | 30.6% | 36.8 | 0.22 | 55.99% | -71.1% |
| 09 | 64.22% | -70.5% | -6.81% | 1.175 | 87.9% | 24.9% | 48.2 | 0.35 | 56.62% | -70.5% |
| 10 | 53.57% | -70.4% | -6.95% | 1.050 | 74.3% | 18.8% | 54.6 | 0.32 | 53.03% | -70.7% |
| 11 | 48.97% | -69.6% | -7.07% | 0.991 | 65.7% | 19.9% | 53.2 | 0.31 | 48.00% | -69.3% |
| 12 | 51.94% | -73.7% | -7.02% | 1.037 | 63.3% | 31.2% | 42.4 | 0.22 | 48.00% | -75.6% |
| 13 | 60.26% | -67.9% | -6.96% | 1.121 | 80.7% | 25.6% | 45.0 | 0.30 | 56.79% | -70.0% |
| 14 | 59.29% | -75.3% | -6.98% | 1.111 | 72.4% | 35.7% | 41.5 | 0.26 | 54.20% | -74.1% |
| 15 | 63.47% | -73.2% | -6.59% | 1.185 | 79.0% | 35.9% | 36.4 | 0.16 | 65.40% | -68.6% |
| 16 | 61.93% | -66.8% | -6.82% | 1.155 | 83.1% | 26.1% | 39.8 | 0.26 | 60.71% | -67.0% |
| 17 | 60.69% | -67.5% | -6.68% | 1.150 | 82.7% | 23.8% | 43.0 | 0.32 | 55.33% | -67.7% |
| 18 | 65.29% | -63.9% | -6.52% | 1.207 | 94.4% | 18.9% | 46.4 | 0.31 | 56.09% | -67.4% |
| 19 | 61.48% | -67.5% | -6.67% | 1.158 | 80.3% | 29.1% | 34.4 | 0.25 | 57.11% | -67.4% |
| 20 | 71.66% | -67.0% | -6.54% | 1.278 | 102.0% | 23.3% | 31.2 | 0.18 | 67.65% | -67.3% |
| 21 | 67.84% | -68.3% | -6.13% | 1.281 | 88.1% | 33.1% | 30.9 | 0.17 | 66.96% | -69.2% |
| 22 | 63.54% | -66.3% | -6.66% | 1.182 | 79.4% | 35.5% | 41.7 | 0.28 | 59.83% | -68.3% |
| 23 | 70.88% | -65.5% | -6.28% | 1.304 | 90.1% | 37.5% | 59.9 | 0.32 | 67.00% | -66.8% |

Own-clock numbers (each run's own daily values on its shifted clock, pseudo days 2014-01-01..2025-12-07) are in D14_4a_hours.csv (own_cagr, own_maxdd); they differ from the common-clock CAGR by at most 0.15 points. 'min_blocked_share' in the CSV = the share of days with a wanted trade on which the engine skipped it because, after its volume and cash limits, it was below the minimum order (engine reason 4; mostly a buy wanted with less than the minimum in cash).

## D14.4 (b) books_systematic-H9V: 4 tranches deciding 6 hours apart

### Fix round 1 (decides): one account, each tranche holding 1/4 of it at its decisions (D-D14-10)

One account (one cash balance and ledger; every order pays its own fee and 2 bp slippage and meets its own minimum). Tranche k decides at hour o + 6k on its own clock (the clock-h inputs of D14.4 (a)) and keeps its own core BTC and its own range bid. At its daily decision the account value W is computed and the tranche's core is moved to its own target x W/4 if the order is at least 2% of W/4 and at least the minimum (the frozen V7ns rule on the quarter), within the bar's volume limit and the quarter's free cash; its range bid is sized on its quarter's free cash. So each tranche is brought back to 1/4 of the account at each of its decisions, and the re-sizing trades are real, charged orders. The 6 schedules start at 00..05 UTC. With one tranche the engine is the frozen engine: it reproduces all 288 single-hour books of D14.4 (a) (checks above). Rule (unchanged, D-D14-8; 1,000 USD): SD of CAGR and SD of MaxDD across the 6 schedules each <= 50% of those across the 24 single hours of the same capital and minimum rule, and median CAGR not lower, at cex0 and cex25.

| cost | account | role | tranched CAGR median / SD | single-hour CAGR median / SD | SD ratio CAGR | tranched MaxDD median / SD | single-hour MaxDD median / SD | SD ratio MaxDD | median CAGR gap | rule (CAGR and MaxDD) | CAGR-only reading | orders a year (tranched / single) | cost % a year (tranched / single) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cex0 | 1000 USD | decides | 62.00% / 3.15 | 62.69% / 6.49 | **0.484** | -67.58% / 1.09 | -67.67% / 3.39 | **0.320** | -0.69 | not met | not met | 190 / 47 | 0.28 / 0.27 |
| cex0 | 250 USD | feasibility report | 59.72% / 3.04 | 62.59% / 6.55 | **0.465** | -67.50% / 0.62 | -67.90% / 3.52 | **0.176** | -2.88 | not met | not met | 175 / 43 | 0.28 / 0.27 |
| cex0 | 1000-fixed USD | reported (2.6 default minimum at 1,000 USD) | 62.01% / 3.14 | 62.69% / 6.49 | **0.483** | -67.58% / 1.09 | -67.67% / 3.39 | **0.320** | -0.68 | not met | not met | 190 / 47 | 0.28 / 0.27 |
| cex25 | 1000 USD | decides | 58.68% / 3.49 | 56.95% / 6.70 | **0.521** | -67.98% / 1.28 | -68.44% / 3.27 | **0.392** | 1.73 | not met | not met | 161 / 40 | 4.10 / 3.99 |
| cex25 | 250 USD | feasibility report | 57.04% / 3.60 | 56.79% / 6.71 | **0.537** | -67.34% / 0.53 | -68.49% / 3.45 | **0.154** | 0.25 | not met | not met | 148 / 37 | 4.11 / 3.99 |
| cex25 | 1000-fixed USD | reported (2.6 default minimum at 1,000 USD) | 58.68% / 3.49 | 56.95% / 6.70 | **0.521** | -67.98% / 1.28 | -68.44% / 3.27 | **0.392** | 1.73 | not met | not met | 161 / 40 | 4.10 / 3.99 |

**Decision (fix round 1): not listed: timing luck accepted** (at 1,000 USD: cex0 not met (median CAGR 0.69 points lower); cex25 not met (CAGR SD ratio 0.521 > 0.5); the CAGR-only reading is not met either). Register: the counted variant b410bd0305d0c845 is 'failed'; the registered line da232322764f4490 is archived as superseded.

Every reading at 1,000 USD (only the first decides; the others are reported and decide nothing):

| reading | what it is | cex0: CAGR median / SD (24 single hours: 62.69 / 6.49) | cex0 SD ratio CAGR / MaxDD | cex0 median gap | cex25: CAGR median / SD (24 single hours: 56.95 / 6.70) | cex25 SD ratio CAGR / MaxDD | cex25 median gap | rule at both costs | orders a year, cex0 | cost % a year, cex0 / cex25 |
|---|---|---|---|---|---|---|---|---|---|---|
| single account | one account, each tranche re-sized to 1/4 at its decisions, re-sizing trades charged (D-D14-10; **decides**) | 62.00% / 3.15 | 0.484 / 0.320 | -0.69 | 58.68% / 3.49 | 0.521 / 0.392 | 1.73 | not met | 190 | 0.28 / 4.10 |
| pooled | one account, one core inventory rebalanced to the mean of the 4 targets (nets the tranches inside one order) | 61.83% / 2.92 | 0.450 / 0.285 | -0.86 | 58.83% / 3.27 | 0.488 / 0.346 | 1.88 | not met | 153 | 0.28 / 4.11 |
| sub-accounts | the registered construction: 4 sub-accounts never brought back to 1/4, summed (D-D14-7; superseded) | 63.02% / 2.72 | 0.418 / 0.364 | 0.33 | 59.10% / 3.05 | 0.456 / 0.421 | 2.15 | met | 181 | 0.29 / 4.03 |
| reset D | the verifier's reading: sub-book returns set back to 1/4 after each UTC day's close (re-sizing not charged) | 62.40% / 3.18 | 0.490 / 0.355 | -0.28 | 59.27% / 3.55 | 0.530 / 0.409 | 2.32 | not met | n/a | n/a |
| reset M | as reset D, after each month end | 62.36% / 3.16 | 0.487 / 0.353 | -0.33 | 59.16% / 3.53 | 0.527 / 0.406 | 2.21 | not met | n/a | n/a |
| reset Q | as reset D, after each quarter end | 62.37% / 3.20 | 0.493 / 0.357 | -0.32 | 59.22% / 3.53 | 0.528 / 0.411 | 2.27 | not met | n/a | n/a |
| reset Y | as reset D, after each year end | 62.52% / 3.19 | 0.491 / 0.366 | -0.16 | 59.14% / 3.48 | 0.520 / 0.420 | 2.20 | not met | n/a | n/a |

Schedules at 1,000 USD, one account (decides):

| cost | schedule (hours UTC) | CAGR | MaxDD | CVaR 5% | Sharpe | S1 CAGR | S2 CAGR | orders/yr | cost %/yr | minimum-blocked share |
|---|---|---|---|---|---|---|---|---|---|---|
| cex0 | 00, 06, 12, 18 | 61.76% | -66.81% | -6.63% | 1.170 | 80.0% | 30.2% | 197 | 0.29 | 0.156 |
| cex0 | 01, 07, 13, 19 | 60.66% | -68.54% | -6.69% | 1.149 | 79.5% | 28.3% | 212 | 0.35 | 0.117 |
| cex0 | 02, 08, 14, 20 | 64.84% | -68.66% | -6.53% | 1.207 | 84.1% | 31.7% | 157 | 0.21 | 0.118 |
| cex0 | 03, 09, 15, 21 | 68.75% | -67.79% | -6.29% | 1.268 | 90.4% | 32.1% | 161 | 0.22 | 0.153 |
| cex0 | 04, 10, 16, 22 | 62.24% | -65.80% | -6.61% | 1.171 | 82.4% | 27.9% | 182 | 0.26 | 0.197 |
| cex0 | 05, 11, 17, 23 | 60.65% | -67.38% | -6.63% | 1.154 | 82.4% | 24.1% | 222 | 0.31 | 0.111 |
| cex25 | 00, 06, 12, 18 | 55.84% | -67.17% | -6.50% | 1.111 | 73.6% | 25.2% | 165 | 4.66 | 0.208 |
| cex25 | 01, 07, 13, 19 | 57.06% | -69.14% | -6.54% | 1.119 | 76.7% | 23.7% | 168 | 3.97 | 0.110 |
| cex25 | 02, 08, 14, 20 | 61.06% | -69.22% | -6.48% | 1.166 | 81.5% | 26.4% | 149 | 3.46 | 0.125 |
| cex25 | 03, 09, 15, 21 | 65.09% | -68.03% | -6.22% | 1.231 | 87.8% | 27.1% | 151 | 3.53 | 0.148 |
| cex25 | 04, 10, 16, 22 | 60.30% | -65.80% | -6.52% | 1.156 | 80.3% | 26.3% | 158 | 4.23 | 0.183 |
| cex25 | 05, 11, 17, 23 | 56.80% | -67.93% | -6.65% | 1.107 | 75.5% | 24.8% | 176 | 4.24 | 0.122 |

### Registered construction (superseded): 4 independent sub-accounts never brought back to 1/4 (D-D14-7)

Each tranche is a full V7ns (core and range bid) on 1/4 of the capital, with its own orders, minimum, fees and 2 bp slippage; the account is the sum of the 4 tranches' marks. The 6 distinct schedules start at 00..05 UTC (hours o, o+6, o+12, o+18). Rule (1,000 USD): SD of CAGR and SD of MaxDD across the 6 schedules each <= 50% of those across the 24 single hours, and median CAGR not lower, at cex0 and cex25.

| cost | account | role | tranched CAGR median / SD | single-hour CAGR median / SD | SD ratio CAGR | tranched MaxDD median / SD | single-hour MaxDD median / SD | SD ratio MaxDD | median CAGR gap | rule (CAGR and MaxDD) | CAGR-only reading | orders a year (tranched / single) | cost % a year (tranched / single) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cex0 | 1000 USD | decides | 63.02% / 2.72 | 62.69% / 6.49 | **0.418** | -67.62% / 1.23 | -67.67% / 3.39 | **0.364** | 0.33 | met | met | 181 / 47 | 0.29 / 0.27 |
| cex0 | 250 USD | feasibility report | 61.09% / 2.90 | 62.59% / 6.55 | **0.443** | -67.36% / 1.93 | -67.90% / 3.52 | **0.548** | -1.50 | not met | not met | 170 / 43 | 0.29 / 0.27 |
| cex0 | 1000-fixed USD | reported (2.6 default minimum at 1,000 USD) | 63.02% / 2.72 | 62.69% / 6.49 | **0.418** | -67.62% / 1.23 | -67.67% / 3.39 | **0.364** | 0.33 | met | met | 181 / 47 | 0.29 / 0.27 |
| cex25 | 1000 USD | decides | 59.10% / 3.05 | 56.95% / 6.70 | **0.456** | -68.03% / 1.38 | -68.44% / 3.27 | **0.421** | 2.15 | met | met | 153 / 40 | 4.03 / 3.99 |
| cex25 | 250 USD | feasibility report | 57.20% / 3.13 | 56.79% / 6.71 | **0.466** | -67.54% / 1.49 | -68.49% / 3.45 | **0.432** | 0.41 | met | met | 142 / 37 | 4.03 / 3.99 |
| cex25 | 1000-fixed USD | reported (2.6 default minimum at 1,000 USD) | 59.10% / 3.05 | 56.95% / 6.70 | **0.456** | -68.03% / 1.38 | -68.44% / 3.27 | **0.421** | 2.15 | met | met | 153 / 40 | 4.03 / 3.99 |

**Registered decision (superseded by fix round 1): tranching listed for accounts >= 1,000 USD (shadow default and owner item, 2.12)** (rule met at 1,000 USD at cex0 and at cex25; also under the CAGR-only reading). The 1,000 USD rows with the 10 USD minimum equal the price-rule rows. The sub-accounts' weights drift apart (end weights 0.09..0.51 inside a 1,000 USD account on 2025-12-08; D14_4b_fix1_schedules.csv, columns end_weight_min / end_weight_max), which is why this construction was replaced (D-D14-7, D-D14-10).

Schedules at 1,000 USD, registered construction (superseded):

| cost | schedule (hours UTC) | CAGR | MaxDD | CVaR 5% | Sharpe | S1 CAGR | S2 CAGR | orders/yr | cost %/yr |
|---|---|---|---|---|---|---|---|---|---|
| cex0 | 00, 06, 12, 18 | 63.45% | -66.21% | -6.58% | 1.191 | 82.6% | 30.4% | 186 | 0.32 |
| cex0 | 01, 07, 13, 19 | 60.02% | -68.84% | -6.71% | 1.139 | 78.4% | 28.2% | 195 | 0.33 |
| cex0 | 02, 08, 14, 20 | 65.42% | -68.64% | -6.52% | 1.214 | 86.8% | 29.2% | 145 | 0.20 |
| cex0 | 03, 09, 15, 21 | 67.77% | -67.55% | -6.28% | 1.259 | 89.4% | 31.1% | 153 | 0.22 |
| cex0 | 04, 10, 16, 22 | 62.59% | -65.82% | -6.62% | 1.175 | 82.5% | 28.6% | 176 | 0.26 |
| cex0 | 05, 11, 17, 23 | 62.05% | -67.69% | -6.62% | 1.172 | 83.0% | 26.5% | 208 | 0.32 |
| cex25 | 00, 06, 12, 18 | 57.32% | -66.52% | -6.44% | 1.132 | 75.0% | 26.7% | 158 | 4.97 |
| cex25 | 01, 07, 13, 19 | 57.62% | -69.24% | -6.55% | 1.123 | 77.0% | 24.6% | 155 | 3.98 |
| cex25 | 02, 08, 14, 20 | 61.83% | -69.22% | -6.47% | 1.176 | 83.5% | 25.3% | 137 | 3.22 |
| cex25 | 03, 09, 15, 21 | 64.96% | -67.89% | -6.20% | 1.232 | 87.0% | 27.9% | 143 | 3.32 |
| cex25 | 04, 10, 16, 22 | 60.54% | -65.89% | -6.52% | 1.159 | 80.7% | 26.2% | 152 | 4.09 |
| cex25 | 05, 11, 17, 23 | 57.66% | -68.18% | -6.62% | 1.119 | 75.6% | 26.7% | 165 | 4.52 |

## Deviations and choices the PREREG leaves open (2.14)

D-D14-1..9 were fixed in b_D14.py's docstring before the registered run; none was made after a D14 outcome was seen. D-D14-10 and D-D14-11 are the fix round's (b_D14_fix1.py's docstring, written after the registered result and the verifier's findings were known, before the rerun): the adversarial verifier found that D-D14-7 departs from the PREREG wording of D14.4 (b), so under 2.14 every D14.4 (b) arm was rerun with the corrected construction and the rerun is counted (2.9).

- **D-D14-1 D14.1 spans and reading.** Primary span 2014-01-01..2025-12-08 (S1 + S2, the span D14.2 and D14.4 name; the entry gives none); halving windows = the 365 days from each halving (the days on which an SMA365 of issuance straddles the step: the note's 'post-halving years'); the rule read as |rho| >= 0.9; Puell = the issuance version (the note's definition), the revenue version reported. Coin Metrics rows on their own dates (each pair is two same-day functions of the same rows).
- **D-D14-2 Valuation momentum proxy.** CryptoQuant's P&L index (MVRV, NUPL, LTH/STH SOPR) has unpublished weights and SOPR is not in frozen/cm_btc.csv, so valuation momentum is proxied from MVRV alone: VM1 = log MVRV - its 365-row mean (index minus its 365-day mean) and VM2 = log(SMA30/SMA365 of MVRV) (the 30-vs-365 cross), on V7's own lagged MVRV input. V7's trend features = trend_10..trend_400 and the trend basket (the frozen reverse_bot_v2 code); each VM is decided by its largest |rho|; mvrv_30 reported. A different P&L index could correlate differently (flag above).
- **D-D14-3 D14.2 construction and reading.** VWAP155 from Bitstamp minutes: typical price (H+L+C)/3 x BTC volume over 155 engine days, flag-1 minutes weightless, zero-volume days weightless (this replaced an 'all 155 days must have volume' condition during development on synthetic data, before any real-data D14 computation, because one outage day would have removed 155 days). 'V7's trend sign' = sign(trend_100) and sign(trend_200), the two features the entry names; the larger agreement decides (redundant if it agrees >= 80% with either); the basket agreement and the rhos are reported. This reading decides the result (flag above).
- **D-D14-4 D14.3.** The entry is a counting rule ('already run'); it is registered as one deterministic line with status ran. The reproduction check (tops = max PriceUSD per cycle window; expanding sigma from 365 rows) is reported and decides nothing; it ends on 2025-12-08 (the note used Coin Metrics to 2026-05; the 2025 top's window ends 2025-11-05, so nothing after 2025-12-08 is needed).
- **D-D14-5 Decision clock.** 'The daily decision at each of 24 hourly clock times' is read as moving V7's whole daily clock (features, model, confirmation, range-bid windows, target and execution), by relabelling the minutes and rebuilding the inputs with the frozen code; Coin Metrics rows stay on their UTC dates (no added look-ahead). Moving only the execution time, with the signal from the 00:00 close, would be a delay-cost question (B5.4), not timing luck.
- **D-D14-6 Minimum order.** 'Real 0.00026 BTC rounding' = lib's hook (ii), max(10 USD, 0.00026 BTC x price) per order, at every capital and in every tranche (the entry's own wording, over 2.6's 1,000 USD default); the 1,000 USD 10 USD-minimum books are reported. They equal the price-rule books exactly (as do 250 USD), because the 0.00026 BTC term exceeds 10 USD only from 2021, when every 2014-start book was far above its starting size.
- **D-D14-7 Tranches (registered; superseded by D-D14-10).** Each tranche is an independent V7ns sub-account on 1/4 of the capital (own core orders, own range bid, own minimum, fees and slippage); nothing is netted across tranches, so every extra order and its cost is counted. The 6 distinct schedules (start hours 00..05) form the tranched distribution. **Defect found by the adversarial verifier:** the sub-accounts are never brought back to 1/4, so over 2014-2025 they drift apart (end weights 0.09..0.51 inside a 1,000 USD account) and the summed account is no longer '4 tranches ... each holding 1/4 of the target' (PREREG section 26); its median-CAGR margin comes from summing compounding books, not from tranching. The registered docstring did not justify the construction against that wording, nor say that the verdict depended on it.
- **D-D14-8 Reading of rule (b).** 'Dispersion -50%' read as (a) defines dispersion, the cross-schedule SD of both CAGR and MaxDD, each at most half that of the 24 single hours; 'median CAGR not lower' = median of the 6 tranched schedules >= median of the 24 single hours; both at cex0 and at cex25 (2.6: an arm that trades more must also pass at the declared fee). The CAGR-only reading gives the same result.
- **D-D14-9 Common clock and the cut.** Books on different clocks are compared at each real UTC day's engine close, valued from the run's ledger (cash and BTC after every fill up to that bar x its close), checked against the engine's own daily values; the minutes end at 2025-12-09 00:00 UTC (inclusive), the close of engine day 2025-12-08, so no S3 data is read; own-clock reference numbers end on pseudo day 2025-12-07 (complete at every hour).
- **D-D14-10 Tranches, fix round 1 (decides D14.4 (b)).** One account; tranche k decides at hour o + 6k on its own clock, keeps its own core BTC and range bid, and at each of its decisions moves its core to its own target x (account value / 4) under the frozen rules applied to the quarter (2% band of the quarter, minimum per order, volume limit, the quarter's free cash); its range bid is sized on its quarter's free cash. Every order (re-sizing included) pays its fee and 2 bp slippage. With one tranche the engine is the frozen engine (all 288 single-hour books reproduced). Reported beside, deciding nothing: 'pooled' (one core inventory at the mean of the 4 targets: nets the tranches inside one order), the registered sub-accounts, and the verifier's resets to 1/4 after each day, month, quarter or year close (re-sizing not charged). The rule is unchanged (D-D14-8). Not blind: specified after the registered result and the verifier's reset readings (which fail) were known; the construction is fixed by the PREREG wording, not by an outcome, and it turned a pass into a fail. The rerun is one counted variant (2.9; key b410bd0305d0c845); the registered D14.4 (b) line is archived as superseded.
- **D-D14-11 Inputs of the fix-round rerun.** Coin Metrics from a copy of frozen/cm_btc.csv cut at 2025-12-08 (scratch, deleted after the run; frozen/ not edited); a zero interest series and no funding series are passed to the frozen simulate (both enter V7ns as zero: no_rf and short 0); no cached input or benchmark series is loaded. Before the rerun, the engine inputs of clocks 0 and 23 were built with the full and with the cut file and compared: identical. The rerun's one-tranche books equal the registered ones, so no Coin Metrics row after 2025-12-08 changes any D14.4 book.

## Trial records (2.9)

Register: out/trials.jsonl (written through trials.Trials). Every D14 line:

| time (UTC) | key | kind | family | name | status | n | note |
|---|---|---|---|---|---|---|---|
| 2026-12-17 16:16:24 | ac764df76b9ceac8 | test | deterministic | D14.1 onchain_valuation-H9: redundancy pruning of on-chain metrics (batch D14) | registered |  |  |
| 2026-12-17 16:16:24 | 069b8277bf70e311 | test | deterministic | D14.2 onchain_valuation-H12 (merged books_crypto-H8): is the VWAP155 proxy new information (batch D14) | registered |  |  |
| 2026-12-17 16:16:24 | f7df9ca182d4f1a4 | test | deterministic | D14.3 onchain_valuation-H15V: MVRV-Z thresholds are a family (counting rule) (batch D14) | registered |  |  |
| 2026-12-17 16:16:24 | 96f63514b95c8c05 | test | deterministic | D14.4 (a) books_systematic-H9V: timing luck of V7ns across 24 decision hours (batch D14) | registered |  |  |
| 2026-12-17 16:16:24 | da232322764f4490 | test | deterministic | D14.4 (b) books_systematic-H9V: 4 tranches 6 hours apart at 1,000 USD (250 USD feasibility) (batch D14) | registered |  |  |
| 2026-12-17 16:27:46 | ac764df76b9ceac8 | test | deterministic | D14.1 onchain_valuation-H9: redundancy pruning of on-chain metrics (batch D14) | ran | 3265 | D14 run |
| 2026-12-17 16:27:46 | 069b8277bf70e311 | test | deterministic | D14.2 onchain_valuation-H12 (merged books_crypto-H8): is the VWAP155 proxy new information (batch D14) | ran | 4360 | D14 run |
| 2026-12-17 16:27:46 | f7df9ca182d4f1a4 | test | deterministic | D14.3 onchain_valuation-H15V: MVRV-Z thresholds are a family (counting rule) (batch D14) | ran | 5259 | D14 run |
| 2026-12-17 16:27:46 | 96f63514b95c8c05 | test | deterministic | D14.4 (a) books_systematic-H9V: timing luck of V7ns across 24 decision hours (batch D14) | ran | 4360 | D14 run |
| 2026-12-17 16:27:46 | da232322764f4490 | test | deterministic | D14.4 (b) books_systematic-H9V: 4 tranches 6 hours apart at 1,000 USD (250 USD feasibility) (batch D14) | ran | 4360 | D14 run |
| 2026-12-17 16:27:46 | ac764df76b9ceac8 | test | deterministic | D14.1 onchain_valuation-H9: redundancy pruning of on-chain metrics (batch D14) | passed | 3265 | passed = at least one metric dropped from all future families; failed = none |
| 2026-12-17 16:27:46 | 069b8277bf70e311 | test | deterministic | D14.2 onchain_valuation-H12 (merged books_crypto-H8): is the VWAP155 proxy new information (batch D14) | failed | 4360 | passed = new information (agreement < 80%); failed = redundant, both dropped |
| 2026-12-17 16:27:46 | da232322764f4490 | test | deterministic | D14.4 (b) books_systematic-H9V: 4 tranches 6 hours apart at 1,000 USD (250 USD feasibility) (batch D14) | passed | 4360 | passed = tranching listed for accounts >= 1,000 USD; failed = not listed (timing luck accepted) |
| 2026-12-22 01:17:42 | b410bd0305d0c845 | variant | deterministic | D14.4 (b) books_systematic-H9V: 4 tranches 6 hours apart at 1,000 USD (250 USD feasibility) (batch D14) | registered |  | fix round 1 rerun (2.14, D-D14-10): every D14.4 (b) arm with a single account whose 4 tranches each hold 1/4 of the account at their decision; counted |
| 2026-12-22 01:22:34 | b410bd0305d0c845 | variant | deterministic | D14.4 (b) books_systematic-H9V: 4 tranches 6 hours apart at 1,000 USD (250 USD feasibility) (batch D14) | ran | 4360 | D14 fix1 run |
| 2026-12-22 01:22:34 | b410bd0305d0c845 | variant | deterministic | D14.4 (b) books_systematic-H9V: 4 tranches 6 hours apart at 1,000 USD (250 USD feasibility) (batch D14) | failed | 4360 | passed = tranching listed for accounts >= 1,000 USD; failed = not listed (timing luck accepted); single-account reading (D-D14-10), fix round 1 (supersedes the registered D14.4 (b)) |
| 2026-12-22 01:22:34 | da232322764f4490 | test | deterministic | D14.4 (b) books_systematic-H9V: 4 tranches 6 hours apart at 1,000 USD (250 USD feasibility) (batch D14) | archived | 4360 | superseded by the counted fix-round-1 rerun (D-D14-10) under key b410bd0305d0c845: the registered construction summed 4 independent sub-accounts never brought back to 1/4 (D-D14-7), against the PREREG wording "each holding 1/4 of the target" |

Counted: 5 deterministic tests (D14.1, D14.2, D14.3, D14.4 (a), D14.4 (b)) and 1 counted variant (the fix-round rerun of every D14.4 (b) arm, 2.14 and 2.9; its status 'failed' is D14.4 (b)'s result; the registered D14.4 (b) line is archived as superseded); no vault_open (no S3 data read). The 288 engine runs of the registered D14.4 (24 clocks x 6 books x 2 costs) ran under the D14.4 (a) and (b) keys (lib's trial wrapper refuses an unregistered run); the fix round's engine runs (the 288 one-tranche reproductions and the 72 tranched accounts of 2 constructions x 6 schedules x 3 accounts x 2 costs) ran under the variant's key, through the same wrapper; they are parts of those registered entries, not separate trials. D14 adds nothing to any F-* family N.

## Files

- out/D14/D14.json: every number (entries, checks, keys, statuses).
- out/D14/D14_1_rho.csv (every D14.1 rho), D14_2_daily.csv (daily close, VWAP155, state, trend_100, trend_200, basket), D14_4a_hours.csv (per clock, book and cost), D14_4b_tranches.csv (per tranched schedule, registered construction, superseded), D14_4_marks.csv.gz (daily common-clock marks of all 288 books), run_log.txt.
- Fix round 1: D14.json key "fix1" (every reading, the checks, the keys, the status), D14_4b_fix1_schedules.csv (per reading, cost, account and schedule; columns end_weight_min / end_weight_max for the sub-accounts), D14_4b_fix1_marks.csv.gz (daily common-clock marks of the one-account and pooled accounts), run_log.txt (the input check and the rerun).
- Code: research_V0.11/b_D14.py (registered run), b_D14_fix1.py (fix round 1: input check, counted rerun of D14.4 (b)), b_D14_report.py (this file).

## Verification log

Adversarial verification of the registered run (4 findings) and what was done about each:

| # | severity | finding | outcome |
|---|---|---|---|
| 1 | serious | D14.4 (b)'s 'passed' (tranching listed for accounts >= 1,000 USD) rested on 4 sub-accounts that were never brought back to 1/4 (D-D14-7), against PREREG section 26's 'each holding 1/4 of the target'; the sub-accounts drift to weights 0.09..0.51 and the summed account's median-CAGR margin comes from summing compounding books. With the tranches reset to 1/4 the rule fails at both costs. | **Fixed (2.14), verdict changed.** Treated as a construction bug: every D14.4 (b) arm was rerun with one account whose tranches each hold 1/4 of it at their decisions (D-D14-10), as one counted variant (key b410bd0305d0c845); the registered line is archived. Result: rule not met (cex0: median CAGR 0.69 points lower; cex25: CAGR SD ratio 0.521 > 0.5): **tranching is not listed**. The verifier's reset readings were recomputed and reported (all fail), with a pooled one-account reading (fails at cex0) and the registered construction (the only reading that passes); D14.4 (b) is labelled reading-dependent for that reason. The one-tranche engine reproduces all 288 registered books (marks within 5.0e-08, metrics identical), the sub-account reading reproduces the registered (b) numbers exactly, and on synthetic data the multi-tranche engine equals an independent implementation of the specification. |
| 2 | minor | D14.2's 'redundant' depends on the reading (larger of the two agreements); disclosed and fixed before the run; the verifier's independent rebuild matched every number. | **Accepted, no rerun.** The mean-of-the-two reading (84.3%, also 'redundant') was added to the flag; only 'must agree with both' (79.0%) would make the proxy new information. |
| 3 | minor | D14.4 (b) does not test minimum-order friction at 1,000 USD (every book starts in 2014 and compounds, so the 0.00026 BTC minimum never binds differently from 10 USD), and its SDs rest on 6 schedules. Both disclosed. | **Accepted, no rerun.** The caveats now sit next to the D14.4 (b) verdict and flag (which is a fail, so no owner item goes forward); the flag records that the fail means 'not shown' and that a later PREREG should use rolling start dates or a capped account size and a dispersion measure with more than 6 draws. |
| 4 | minor | 'No input after engine day 2025-12-08 was read' was loose: lib's cached V7ns series (all minutes) and the full Coin Metrics file (to 2026-05) were loaded and then truncated. | **Fixed (wording and inputs).** The header now says that no data after engine day 2025-12-08 entered any computation and names what was truncated on load. The fix-round rerun reads a Coin Metrics copy cut at 2025-12-08 and no cached series (D-D14-11); its inputs equal the full-file build (clocks 0 and 23) and its books equal the registered ones, so nothing after the cut affected D14.4. |
