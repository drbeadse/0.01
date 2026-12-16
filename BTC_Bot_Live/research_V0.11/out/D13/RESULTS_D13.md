# RESULTS_D13: batch D13, diagnostics of data integrity and gates (research_V0.11)

PREREG.md SHA-256 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab (unchanged; checked before the run). Code: b_D13.py (the run), b_D13_report.py (this file). Run started 2026-12-16 18:11:44 UTC; D13.2 and D13.3 were rerun after a crash fix (deviation D-D13-1). Deterministic entries, family `deterministic` (PREREG section 14 and 26).

## Verdict

- **D13.1 volatility_regimes-H11V: the inverted-asymmetry rationale is recorded as ABSENT.** No year 2015-2025 shows the inverted asymmetry in at least 2 of the 3 estimators (two-sided 5%, Bitstamp, with the Binance same-sign check). Consequence (PREREG D13.1): B6.2 is read with this label; books_systematic-H3 stays closed. 2026 (S3) is reported only.
- **D13.2 volatility_regimes-H12V: jump calibration produced.** R4 sentinel threshold (shadow default for the V0.11 design, 2.12): z > 11.50; at it single-venue alarm days are 0.97% (Bitstamp), 0.69% (Binance), 0.00% (CEX.IO), two-venue alarm days 5.21% against a measured joint-jump-day rate of 85.37% (Lee-Mykland with FDR, 5-minute, Bitstamp and Binance within 5 minutes).
- **D13.3 ml_forecasting-H14V: the rule fails for top_vs_crowd.** top_vs_crowd: hit rate 40.66% under the current join, 39.37% under the strict one (d -1.28 points); logged as a data fault and re-graded on the strict record (top_vs_crowd). 12 source rows recomputed under current and strict alignment; every other one is within the tolerance. The other board sources are classified in the inventory (not run, with reasons, or out of scope because they join no daily or on-chain input). One timing violation was found in code that could not be scored here: the arena reads Coin Metrics rows from 00:00 of the next day, before they are published (see D13.3).
- **D13.4 onchain_valuation-H14V: flagged CapMVRVCur, AdrActCnt, HashRate, SplyCur, ex_flow (7-day net flow / supply).** Rule: KS p < 0.01 on 30-day changes (and the 7-day net-flow feature). Consequence: B8.1 and any V7ns ex_flow analysis report the 2021-03+ subsample beside the full one (B8.1 already requires it in its pass rule).
- **Vault:** D13.1 reports 2026 and D13.4 reads Coin Metrics rows of its S3 (2025-12-09..2026-05-23), so one vault_open trial is counted (vault_2025).

## D13.1 volatility_regimes-H11V: return-volatility asymmetry by year

Estimators per calendar year (daily returns and RV5 on the UTC-day 5-minute grid): EGARCH(1,1) asymmetry term g (Gaussian QMLE, sandwich SE); SHAR (Patton-Sheppard, levels) contrast b+ - b- (RS+ vs RS-), fixed-b HAC t (Bartlett, b = 0.1; two-sided 5% critical value 2.26) with Newey-West (lag 10) p beside it; corr(r_t, dlogRV5_t+1) with a stationary-bootstrap 95% CI. Inverted = g > 0, b+ > b-, corr > 0. "sig" = inverted with a two-sided 5% test. Leverage-sign significance is listed too.

**Bitstamp**

| year | days | EGARCH g | z | SHAR b+ - b- | t fixed-b | NW p | corr | 95% CI | inverted sig (E/S/C) | n sig | leverage sig (E/S/C) | shows |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2014 | 365 | -0.048 | -0.53 | -2.804 | -3.84 | 0.004 | -0.165 | [-0.303, 0.007] | ... | 0 | .Y. | no |
| 2015 | 362 | 0.050 | 0.69 | 0.208 | 0.19 | 0.849 | 0.098 | [-0.016, 0.245] | ... | 0 | ... | no |
| 2016 | 366 | 0.023 | 0.24 | 1.351 | 1.29 | 0.213 | 0.090 | [-0.019, 0.211] | ... | 0 | ... | no |
| 2017 | 365 | -0.022 | -0.41 | 0.860 | 1.20 | 0.218 | 0.122 | [0.023, 0.212] | ..Y | 1 | ... | no |
| 2018 | 365 | -0.090 | -2.15 | -1.926 | -2.63 | 0.012 | -0.047 | [-0.134, 0.038] | ... | 0 | YY. | no |
| 2019 | 365 | -0.001 | -0.01 | 0.347 | 0.80 | 0.418 | 0.061 | [-0.031, 0.147] | ... | 0 | ... | no |
| 2020 | 366 | -0.182 | -1.47 | -6.111 | -3.96 | 0.000 | 0.043 | [-0.090, 0.239] | ... | 0 | .Y. | no |
| 2021 | 365 | -0.045 | -1.60 | 0.477 | 1.63 | 0.206 | 0.027 | [-0.071, 0.116] | ... | 0 | ... | no |
| 2022 | 365 | -0.285 | -2.77 | -1.440 | -2.58 | 0.005 | -0.019 | [-0.112, 0.083] | ... | 0 | YY. | no |
| 2023 | 365 | 0.197 | 1.79 | 0.995 | 2.63 | 0.006 | 0.041 | [-0.038, 0.119] | .Y. | 1 | ... | no |
| 2024 | 366 | -0.019 | -0.37 | -0.700 | -1.12 | 0.246 | -0.019 | [-0.118, 0.072] | ... | 0 | ... | no |
| 2025 | 365 | -0.072 | -1.43 | -0.819 | -1.08 | 0.273 | -0.072 | [-0.183, 0.040] | ... | 0 | ... | no |
| 2026 (S3) | 342 | -0.224 | -2.37 | -1.552 | -6.36 | 0.000 | -0.073 | [-0.145, -0.004] | ... | 0 | YYY | no |

**Binance**

| year | days | EGARCH g | z | SHAR b+ - b- | t fixed-b | NW p | corr | 95% CI | inverted sig (E/S/C) | n sig | leverage sig (E/S/C) | shows |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2017 (from 08-18) | 136 | -0.120 | -1.00 | -1.513 | -1.43 | 0.154 | 0.037 | [-0.128, 0.174] | ... | 0 | ... | no |
| 2018 | 365 | -0.082 | -2.18 | -1.191 | -3.97 | 0.005 | -0.024 | [-0.104, 0.056] | ... | 0 | YY. | no |
| 2019 | 365 | -0.016 | -0.17 | 0.719 | 2.23 | 0.027 | 0.090 | [0.001, 0.168] | ..Y | 1 | ... | no |
| 2020 | 366 | -0.191 | -1.51 | -5.283 | -7.64 | 0.000 | 0.046 | [-0.083, 0.244] | ... | 0 | .Y. | no |
| 2021 | 365 | -0.045 | -1.61 | 0.250 | 1.00 | 0.492 | 0.036 | [-0.066, 0.125] | ... | 0 | ... | no |
| 2022 | 365 | -0.285 | -2.72 | -1.182 | -1.92 | 0.031 | -0.018 | [-0.114, 0.087] | ... | 0 | Y.. | no |
| 2023 | 365 | 0.199 | 1.81 | 0.852 | 2.93 | 0.003 | 0.054 | [-0.033, 0.133] | .Y. | 1 | ... | no |
| 2024 | 366 | -0.021 | -0.39 | -0.399 | -0.55 | 0.559 | -0.018 | [-0.119, 0.085] | ... | 0 | ... | no |
| 2025 | 365 | -0.073 | -1.41 | 0.359 | 0.82 | 0.421 | -0.056 | [-0.177, 0.060] | ... | 0 | ... | no |
| 2026 (S3) | 334 | -0.126 | -1.67 | -1.546 | -3.03 | 0.002 | -0.079 | [-0.153, 0.000] | ... | 0 | .Y. | no |

Rule reading per year (2015-2025):

| year | Bitstamp sig estimators | Bitstamp shows | Binance same point sign | shows | Binance alone shows |
|---|---|---|---|---|---|
| 2015 | - | no | n/a | no | n/a |
| 2016 | - | no | n/a | no | n/a |
| 2017 | corr | no | n/a | no | no |
| 2018 | - | no | n/a | no | no |
| 2019 | - | no | n/a | no | no |
| 2020 | - | no | n/a | no | no |
| 2021 | - | no | n/a | no | no |
| 2022 | - | no | n/a | no | no |
| 2023 | shar | no | n/a | no | no |
| 2024 | - | no | n/a | no | no |
| 2025 | - | no | n/a | no | no |

Observation (descriptive, no rule attached): years in which at least 2 of 3 estimators show the equity-type leverage sign (negative shocks raise volatility) with a two-sided 5% test: Bitstamp [2018, 2022], Binance [2018]; 2026 (S3) shows it in 3 of 3 on Bitstamp. Over 2014-2026 the significant signs in these data point to the leverage effect more often than to the inverted one; the significant inverted signs (the SHAR contrast in 2023 on both venues, the correlation in 2017 on Bitstamp and in 2019 on Binance) are isolated single estimators.

Reference (not the rule): years 2015-2025 with at least 2 of 3 point estimates of the inverted sign, regardless of significance: Bitstamp 6, Binance 3 (of the years each covers). 2026 (S3, reported only): Bitstamp 0 significantly inverted estimators, Binance 0. Check: the RV5 built here equals lib.rv5_daily on 4782 days (max relative difference 0.0).

## D13.2 volatility_regimes-H12V: jump frequency and sign on the bot's venues

Lee-Mykland (2008) on 1- and 5-minute log returns (closes carried over empty minutes), local bipower window K = 603 (1 minute) and 270 (5 minutes), two-sided normal p-values, Benjamini-Hochberg at q = 0.05 over every tested return of a venue and frequency. Window 2018-01-01..2025-12-08; CEX.IO mid quotes 2024-09-30..2025-12-08 (its first day is the local window's warm-up, so tests start 2024-10-01). No intraday-periodicity filter (the test as named). Bitstamp zero-volume minutes in the window: 2.56% (prices kept, 2.1).

| venue, sampling | tested returns | detections | BH p threshold | days | jump days | share of days | negative by count | negative by size | skew of signed jumps |
|---|---|---|---|---|---|---|---|---|---|
| bitstamp_1m | 4,174,560 | 54,272 | 6.50e-04 | 2899 | 2898 | 100.0% | 50.4% | 50.9% | 0.14 |
| bitstamp_5m | 834,912 | 10,630 | 6.36e-04 | 2899 | 2600 | 89.7% | 51.5% | 52.2% | -0.06 |
| binance_1m | 4,173,147 | 51,436 | 6.16e-04 | 2899 | 2897 | 99.9% | 49.4% | 49.9% | -0.04 |
| binance_5m | 834,777 | 10,507 | 6.29e-04 | 2899 | 2574 | 88.8% | 51.0% | 51.3% | 0.06 |
| cex_1m | 624,960 | 14,587 | 1.17e-03 | 434 | 434 | 100.0% | 50.5% | 50.1% | -0.39 |
| cex_5m | 124,954 | 2,311 | 9.24e-04 | 434 | 393 | 90.6% | 48.9% | 48.5% | -0.24 |

Share of days with at least one jump, by year (and in brackets the share of zero returns among tested returns, which deflates the local bipower window):

| year | bitstamp_1m | bitstamp_5m | binance_1m | binance_5m | cex_1m | cex_5m |
|---|---|---|---|---|---|---|
| 2018 | 99.7% (9.5%) | 92.6% (1.3%) | 99.5% (2.5%) | 91.0% (1.0%) | - | - |
| 2019 | 100.0% (8.2%) | 90.7% (0.8%) | 100.0% (1.0%) | 90.1% (0.5%) | - | - |
| 2020 | 100.0% (3.7%) | 90.4% (0.3%) | 100.0% (0.6%) | 90.7% (0.3%) | - | - |
| 2021 | 100.0% (1.1%) | 86.6% (0.1%) | 100.0% (0.3%) | 86.0% (0.2%) | - | - |
| 2022 | 100.0% (7.7%) | 93.4% (1.7%) | 100.0% (0.3%) | 92.9% (0.0%) | - | - |
| 2023 | 100.0% (13.2%) | 89.9% (3.0%) | 100.0% (4.8%) | 88.2% (0.5%) | - | - |
| 2024 | 100.0% (6.3%) | 87.4% (0.9%) | 100.0% (2.6%) | 86.6% (0.3%) | 100.0% (1.4%) | 90.2% (0.7%) |
| 2025 | 100.0% (5.9%) | 86.3% (0.8%) | 100.0% (3.4%) | 84.5% (0.3%) | 100.0% (11.1%) | 90.6% (4.6%) |

Sign split by year (negative share by count / by size), 5-minute:

| year | bitstamp_5m | binance_5m | cex_5m |
|---|---|---|---|
| 2018 | 55% / 53% (n 1294) | 54% / 50% (n 1320) | - |
| 2019 | 52% / 55% (n 1222) | 52% / 55% (n 1210) | - |
| 2020 | 52% / 55% (n 1259) | 51% / 55% (n 1275) | - |
| 2021 | 48% / 49% (n 1102) | 46% / 48% (n 1093) | - |
| 2022 | 51% / 50% (n 1486) | 51% / 49% (n 1433) | - |
| 2023 | 51% / 51% (n 1605) | 51% / 52% (n 1554) | - |
| 2024 | 52% / 54% (n 1407) | 52% / 54% (n 1387) | 46% / 46% (n 376) |
| 2025 | 49% / 49% (n 1255) | 50% / 49% (n 1235) | 50% / 49% (n 1935) |

Two-venue coincidence (a detection on the other venue within 5 minutes):

| pair, sampling | window | jumps A | jumps B | share of A seen on B | share of B seen on A | days with both venues | joint-jump days | joint-jump-day rate |
|---|---|---|---|---|---|---|---|---|
| bitstamp_vs_binance_1m | 2018-01-01..2025-12-08 | 54272 | 51436 | 78.6% | 82.2% | 2899 | 2881 | 99.38% |
| cex_vs_bitstamp_1m | 2024-10-01..2025-12-08 | 14587 | 9783 | 66.9% | 86.1% | 434 | 434 | 100.00% |
| cex_vs_binance_1m | 2024-10-01..2025-12-08 | 14587 | 8306 | 65.3% | 93.1% | 434 | 434 | 100.00% |
| bitstamp_vs_binance_5m | 2018-01-01..2025-12-08 | 10630 | 10507 | 86.8% | 87.7% | 2899 | 2475 | 85.37% |
| cex_vs_bitstamp_5m | 2024-10-01..2025-12-08 | 2311 | 1584 | 67.9% | 93.1% | 434 | 367 | 84.56% |
| cex_vs_binance_5m | 2024-10-01..2025-12-08 | 2311 | 1554 | 67.4% | 94.5% | 434 | 364 | 83.87% |

**R4 sentinel threshold.** z = |r_5min| / (HAR sigma-hat of the day x sqrt(share of the 5-minute slot in the daily variance)), har5_cal_bc 1-day (2.5), first forecast for 2018-01-01; slot shares: Bitstamp trailing 365 days. Rule: smallest grid value with single-venue alarm days <= 1% for Bitstamp (vs Binance), Binance (vs Bitstamp) and CEX.IO (vs both). Result: theta* = 11.5; best match of the two-venue alarm-day rate to the joint-jump-day rate at theta = 3.0 (two-venue rate 70.82%; reference only). Days: 2899 (Bitstamp-Binance), 434 (CEX.IO).

| theta | single-venue days Bitstamp | Binance | CEX.IO | two-venue days Bitstamp-Binance | two-venue days CEX.IO |
|---|---|---|---|---|---|
| 3.00 | 27.87% | 25.91% | 13.36% | 70.82% | 63.13% |
| 3.50 | 18.77% | 16.76% | 10.37% | 58.95% | 47.70% |
| 4.00 | 14.97% | 12.14% | 7.83% | 48.09% | 36.18% |
| 4.50 | 10.31% | 8.83% | 4.84% | 39.57% | 29.26% |
| 5.00 | 8.62% | 6.76% | 3.92% | 32.67% | 23.50% |
| 5.50 | 6.45% | 4.97% | 3.00% | 27.39% | 17.97% |
| 6.00 | 4.73% | 4.17% | 2.53% | 22.90% | 14.06% |
| 6.50 | 4.38% | 3.28% | 1.15% | 19.08% | 11.29% |
| 7.00 | 3.10% | 2.38% | 0.92% | 16.49% | 9.22% |
| 7.50 | 2.97% | 1.83% | 0.69% | 14.35% | 7.37% |
| 8.00 | 2.45% | 1.69% | 0.69% | 12.42% | 6.45% |
| 8.50 | 1.79% | 1.41% | 0.46% | 11.00% | 5.30% |
| 9.00 | 1.76% | 1.24% | 0.00% | 9.49% | 5.07% |
| 9.50 | 2.07% | 1.17% | 0.23% | 8.24% | 4.38% |
| 10.00 | 1.76% | 1.10% | 0.23% | 7.38% | 4.15% |
| 10.50 | 1.55% | 1.10% | 0.23% | 6.38% | 3.69% |
| 11.00 | 1.21% | 1.03% | 0.69% | 5.80% | 2.53% |
| 11.50 | 0.97% | 0.69% | 0.00% | 5.21% | 2.07% |
| 12.00 | 0.83% | 0.55% | 0.00% | 4.93% | 2.07% |
| 15.00 | 0.76% | 0.48% | 0.00% | 2.86% | 1.15% |
| 20.00 | 0.38% | 0.28% | 0.00% | 1.35% | 0.23% |
| 25.00 | 0.28% | 0.17% | 0.00% | 0.83% | 0.00% |
| 30.00 | 0.10% | 0.24% | 0.00% | 0.48% | 0.00% |
| 40.00 | 0.07% | 0.07% | 0.00% | 0.24% | 0.00% |
| 50.00 | 0.03% | 0.14% | 0.00% | 0.07% | 0.00% |

Consequence (2.12): the threshold is a shadow default for the V0.11 R4 sentinel; the live bot has no such alarm yet, so there is no live value to compare; it changes nothing live without the owner's approval and the 24-hour wait.

**How to read the jump counts.** With the test as fixed (no intraday-periodicity filter, Gaussian local null, BH over millions of returns), detections fall on about 100% of days at 1 minute and about 85-93% at 5 minutes, with signs split close to 50/50 and near-zero skew. That is far above Scaillet et al.'s one jump day a week (Mt. Gox, 2011-2013) and above Saef et al.'s 66% of days. BH adapts its threshold to the number of rejections (here p below about 6e-4, |z| above about 3.4), so heavy-tailed diffusive moves and the intraday volatility pattern are counted as jumps; the counts describe how often the local-Gaussian null fails, not how often discrete jumps occur. Consequences: (i) the joint-jump-day rate (85% at 5 minutes) cannot serve as the target for two-venue "real jump" alarms: the best match sits at the floor of the threshold grid (3.0) and is reported for reference only; (ii) the operative output for R4 is the single-venue threshold, which does not depend on the jump test; (iii) about a third of CEX.IO's 1- and 5-minute detections have no detection on Bitstamp within 5 minutes (and likewise on Binance), against about 12-21% for Bitstamp and Binance with each other: venue-specific quote noise of the kind the R4 fault branch is meant to catch. A periodicity-filtered test (for example Boudt-Croux-Laurent weights) would be the natural follow-up; it is not run here because it was not pre-registered.

## D13.3 ml_forecasting-H14V: look-ahead audit of feature alignment

**Publication times used by the strict joins.** Coin Metrics rows of 2021-03..2026-05 complete a median 1.17169 days after their date (99th percentile 1.427112, max 5.932986); 4437 earlier rows carry a completion time in the February-2021 backfill, so their first publication is unknown and the strict join gives them date + the 99th-percentile lag. Rows completed more than 2 days after their date: 2024-08-14, 2024-08-15, 2024-08-16, 2024-08-17, 2025-05-01, 2025-05-02, 2025-05-03.

**Inventory of board and magnitude sources** (engine.consensus_sources and board.py; app/ read as text, never imported):

| source | where | kind | cross-timeframe inputs | current join (code) | strict assessment | status |
|---|---|---|---|---|---|---|
| v7 (core target) | engine.consensus_sources; frozen reverse_bot_v2.features, v3.build | exposure, 30 days | Coin Metrics daily rows into the daily decision | a = cm.reindex(px.index).shift(1): day D reads row D-1; traded at D+1 00:05 | row D-1 completes about D 02:00-06:00 UTC (AssetCompletionTime); late rows violate | recomputed |
| comb1 / comb7 / comb30 (combined direction) | engine.combined_refresh, app/learner.py, selfcorr.combined | prob, 1/7/30 days | Coin Metrics daily rows (learner uses M.features, the core's join) | same join as the core (row D-1 at the close of D) | same as the core | not run: the learning layer (learner.py, data/updates, learn/oos.pkl) is outside the batch-L snapshot and its inputs are owner-PC files |
| p9_dir0 (4-hour engine) | pathmodel.features, Engine (P9) | prob, 4 hours | minutes into hourly bars | features(h).shift(1): an hour reads bars that closed before it opens | strict by construction (no daily input) | recomputed |
| p9_dir0e (4-hour engine, rich model) | pathmodel.features_rich, onchain_frame | prob, 4 hours | Coin Metrics daily rows into hourly decisions | onchain_frame: row D usable from D+2 00:00 (index + 2 days, ffill to hours) | row D completes about D+1 03:00; late rows violate | recomputed |
| ai, ai_local (AI and local brain) | aibrain.AIBrain | exposure, 1 day | everything the bot shows (LLM context) | not a feature join | not assessable | not run: no reproducible history (model calls, owner key) |
| brain (continuous brain) | brainshadow.features | plan, 4 hours | hourly bars only | f.shift(1) | no daily or on-chain input | out of scope (no cross-timeframe daily input) |
| planner | pathmodel plans (P9) | plan, 4 hours | hourly bars only | features(h).shift(1) | no daily or on-chain input | out of scope (no cross-timeframe daily input) |
| scen4 / scen24 (scenario engine) | scenlive / scen | prob, 4 and 24 hours | minutes only | minute windows | no daily or on-chain input | out of scope (no cross-timeframe daily input) |
| analog_1d / 7d / 30d | analog.py | prob, 1-30 days | minute bars into hourly and daily grids | bars labelled <= T - 1 minute only | strict by construction | out of scope (explicit as-of cut on minutes) |
| arena_meta | arena.py, arenadata.hourly_z | exposure, 1 day | 11 daily series into hourly decisions | value of day D used from D+1 00:00 (2 days for FRED series) | Coin Metrics rows (mvrv, exflow) complete about D+1 02:00-06:00: the first hours of every day read a row not yet published | not run: inputs include the fear-and-greed index (alternative.me, not reachable, 2.1) and the account population is state-dependent |
| tf28_<frame> (28-frame learner) | learn28.py, tf28.py | prob, next candle | minutes into the frame's own candles | closed candles of the same frame | no cross-frame join | out of scope (no cross-timeframe join) |
| gbm28 | gbm28.features / run | prob, 1 day | daily candles; funding and fear-and-greed daily series | extra.reindex(day, ffill).shift(1): day D reads D-1 | funding of D-1 is published by D-1 16:00; strict = current | recomputed (without fear-and-greed: not reachable, 2.1) |
| analog2 | analog2.run (gbm28 features) | prob, 1 day | as gbm28 | as gbm28 | as gbm28 | recomputed (without fear-and-greed) |
| crowd_contra, top_vs_crowd | crowd.py, collector.metrics_daily | prob, 7 days | Binance daily metrics files into daily decisions | docstring and history: day D reads row D-1 | the collector fetches a day's file only from two days later (row D-2 at day D) | recomputed |
| mag_1d, mag_7d, mag_1d_cal (+ HAR level) | magnitude.py (snapshot) | prob, 1 and 7 days; HAR level | 1-minute returns into daily RV | rv of the complete UTC day t, forecast for t+1 (daily prep) | strict by construction | recomputed |
| swing (selected setup, board row "swing") | swing.features | prob, setup long 5% / 7 days | funding daily sum and the core's daily target into 4-hour decisions | day = floor(hour) - 1 day for every 4-hour close | the 00:00 close reads the core target of the day that just closed, published at 00:05 | recomputed |
| direction / cost_gate (aware horizons) | aware.py | prob, 1 minute to 4 hours | live trades and book | live only | no daily input | out of scope (live inputs, owner PC) |
| ranges (calibrated ranges) | rangemodel.py, selfcorr | coverage band | returns | future window from t+1 | coverage forecast, no base rate | out of scope (no hit-rate source; bands are B7.5's) |
| bid (range bid funding gate) | engine.funding_gate | rule | funding daily into the day's bids | day D reads D-1 (shift(1, freq=D)) | strict (events of D-1 are known by D-1 16:00) | static check only (a rule, no forecast) |

**Recomputed sources, current vs strict alignment** (2016-01-01..2025-12-08; origins end H before the window's end; each source scored on its own target; hit = the call's hit rate, base = the base rate of the same rows):

| source | n (current / strict) | hit current | hit strict | base | skill current (pts) | d hit (pts) | QLIKE current | QLIKE strict | d QLIKE | no leak | data fault |
|---|---|---|---|---|---|---|---|---|---|---|---|
| mag_1d | 2899 / 2899 | 67.89% | 67.89% | 54.19% | 13.69 | 0.000 | 0.2510 | 0.2510 | 0.000% | yes | no |
| mag_7d | 2893 / 2893 | 64.71% | 64.71% | 54.20% | 10.51 | 0.000 | 0.1967 | 0.1967 | 0.000% | yes | no |
| mag_1d_cal | 2899 / 2899 | 70.13% | 70.13% | 54.19% | 15.94 | 0.000 | 0.2290 | 0.2290 | 0.000% | yes | no |
| har5_cal_bc (RV5 reference) | 2899 / 2899 | - | - | - | - | - | 0.3014 | 0.3014 | 0.000% | yes | no |
| v7 (core target) | 3414 / 3414 | 50.79% | 50.79% | 45.93% | 4.86 | 0.000 | - | - | -% | yes | no |
| p9_dir0 (4-hour engine) | 87117 / 87117 | 54.10% | 54.10% | 51.71% | 2.40 | 0.000 | - | - | -% | yes | no |
| p9_dir0e (4-hour engine, rich model) | 87117 / 87117 | 53.80% | 53.78% | 51.71% | 2.09 | -0.022 | - | - | -% | yes | no |
| gbm28 | 3629 / 3629 | 53.40% | 53.40% | 52.47% | 0.94 | 0.000 | - | - | -% | yes | no |
| analog2 | 3629 / 3629 | 53.93% | 53.93% | 52.47% | 1.46 | 0.000 | - | - | -% | yes | no |
| crowd_contra | 694 / 694 | 41.35% | 41.21% | 36.86% | 4.49 | -0.144 | - | - | -% | yes | no |
| top_vs_crowd | 701 / 701 | 40.66% | 39.37% | 37.61% | 3.04 | -1.284 | - | - | -% | no | yes |
| swing (selected setup long 5% / 7 d, LR) | 19537 / 19537 | 52.77% | 52.70% | 51.51% | 1.26 | -0.072 | - | - | -% | yes | no |

Notes. Magnitude: minutes excluded by the strict cut 0, so the strict inputs are the current ones (a second summation differs from the bot's cache by float rounding only, max relative 0.0). Core (v7): decision days whose Coin Metrics rows were not published by D+1 00:05: 2024-08-15, 2024-08-16, 2024-08-17, 2024-08-18, 2025-05-02, 2025-05-03, 2025-05-04; the neutral rebuild reproduces the cached target (max abs diff 0.0); days on which the confirmed target differs: 0. Board grading of v7: exposure lean (>= 0.5 up, 0 down) over 30 days with the board's needed move (0.5% or a quarter of the usual 30-day move). 
p9: hours whose on-chain row was not yet published 166, hours with differing features 166, fits {'dir0': 40, 'dir0e_cur': 40, 'dir0e_str': 6, 'dir0e_str_reused': 34}; protocol: quarterly expanding refits from 2016-01-01, training rows from 2014-01-01 to 72 hours before the refit. 
gbm28 / analog2: features ['r1', 'r3', 'r7', 'r14', 'r30', 'range1', 'body1', 'high_first', 'dip_in', 'pos7', 'pos30', 'vol7', 'vol30', 'volr', 'ma50', 'ma200', 'wd']; funding dropped by the model's own >50%-coverage rule: True; rows with an unpublished input 0. 
swing: rows whose core input differs under strict alignment 144 of 21733 scored; swing.walk_forward (LR, yearly from 2017, trained on trades that ended before the year), setup SEL long 5% / 7 days. 
Crowd: current = the history's join (row D-1 on day D), strict = the collector's publication rule (row D-2); graded as the board does (lean for 7 days, needed move).

- v7 strict build 1: unpublished rows ['2024-08-14', '2024-08-15', '2024-08-16', '2024-08-17'], decision days ['2024-08-15', '2024-08-16', '2024-08-17', '2024-08-18'], E0 current [0.5, 0.5, 0.5, 0.0], strict [0.5, 0.5, 0.5, 0.0]
- v7 strict build 2: unpublished rows ['2025-05-01', '2025-05-02', '2025-05-03'], decision days ['2025-05-02', '2025-05-03', '2025-05-04'], E0 current [1.0, 1.0, 0.5], strict [1.0, 1.0, 0.5]

## D13.4 onchain_valuation-H14V: the Coin Metrics backfill (outcome-free stage)

Samples (split with AssetCompletionTime): backfilled 1127 rows 2018-01-01..2021-01-31 (completed in 2021-02); near-first-published 1910 rows 2021-03-01..2026-05-23 (completion lag median 1.17169 days, max 5.932986). Changes need both ends in the same sample. No return outcome is used.

| column / feature | kind | n backfilled | n first | KS D | KS p | flagged (p < 0.01 on changes) | p with n_eff (ref.) | share beyond 1st/99th pct (ref.) | median backfilled | median first |
|---|---|---|---|---|---|---|---|---|---|---|
| CapMVRVCur | level | 1127 | 1910 | 0.279 | 3.56e-49 | - | 2.23e-49 | 1.8% | 1.5618 | 1.8411 |
| CapMVRVCur | change30_log | 1097 | 1880 | 0.138 | 6.33e-12 | FLAGGED | 7.25e-01 | 0.0% | 0.0146 | -0.0135 |
| AdrActCnt | level | 1127 | 1910 | 0.227 | 2.04e-32 | - | 1.69e-32 | 0.9% | 740918.0000 | 844899.5000 |
| AdrActCnt | change30_log | 1097 | 1880 | 0.075 | 8.22e-04 | FLAGGED | 9.98e-01 | 0.5% | 0.0052 | -0.0049 |
| HashRate | level | 1127 | 1910 | 0.896 | 0.00e+00 | - | 0.00e+00 | 90.3% | 66020895.9353 | 436868920.7097 |
| HashRate | change30_log | 1097 | 1880 | 0.105 | 4.12e-07 | FLAGGED | 9.39e-01 | 1.9% | 0.0632 | 0.0359 |
| TxTfrCnt | level | 1127 | 1910 | 0.510 | 1.40e-168 | - | 1.89e-171 | 22.1% | 681037.0000 | 863507.0000 |
| TxTfrCnt | change30_log | 1097 | 1880 | 0.038 | 2.59e-01 | no | 1.00e+00 | 3.2% | 0.0144 | 0.0073 |
| FlowInExNtv | level | 1127 | 1910 | 0.207 | 5.16e-27 | - | 4.56e-27 | 3.7% | 31946.3675 | 26270.8990 |
| FlowInExNtv | change30_log | 1097 | 1880 | 0.029 | 5.95e-01 | no | 1.00e+00 | 2.7% | 0.0103 | -0.0077 |
| FlowOutExNtv | level | 1127 | 1910 | 0.178 | 5.27e-20 | - | 4.97e-20 | 3.4% | 31473.0833 | 26249.7925 |
| FlowOutExNtv | change30_log | 1097 | 1880 | 0.025 | 7.60e-01 | no | 1.00e+00 | 2.6% | 0.0327 | 0.0076 |
| SplyCur | level | 1127 | 1910 | 1.000 | 0.00e+00 | - | 0.00e+00 | 100.0% | 17824867.3233 | 19511383.6587 |
| SplyCur | change30_log | 1097 | 1880 | 0.844 | 0.00e+00 | FLAGGED | 6.45e-19 | 44.6% | 0.0031 | 0.0014 |
| ex_flow (7-day net flow / supply) | feature7 | 1121 | 1904 | 0.172 | 1.02e-18 | FLAGGED | 4.39e-03 | 2.7% | 0.0002 | -0.0001 |

Levels differ by construction (hash rate, supply and activity grow), so the rule reads only changes. Plain KS assumes independent draws; 30-day changes overlap, which makes the plain p far too small; the effective-sample p (n/30, n/7) is printed for reference and does not change the rule.

**How to read the flags.** The two samples are also two eras, so a KS difference cannot be laid on the backfill alone: supply growth halves at each halving (2020-05, 2024-04), which shifts SplyCur's 30-day change whatever the publication status, and hash-rate and activity growth differ between 2018-2021 and 2021-2026. With the effective sample size only SplyCur, ex_flow (7-day net flow / supply) remain below 0.01. The flags trigger the pre-registered consequence (report the 2021-03+ subsample beside the full one), which B8.1 already requires; stage 2 of the hypothesis (refit the core without a flagged column) is not part of this PREREG.

## Deviations and interpretations (2.14)

- **D-D13-1 Crash fix and counted rerun.** The registered run crashed in D13.2 (a pandas accessor in the jump summary: `.year` on a Series) and in D13.3 (a tz-naive against tz-aware comparison in a check inside the gbm28 part); neither entry had produced a result. Both were fixed and the two entries were rerun in full under new keys registered as kind variant with a note (2.9); D13.1 and D13.4 are from the first run and use none of the changed lines. Before the rerun the remaining code paths of D13.2 and D13.3 were exercised end to end on synthetic inputs (2.13). No result of any D13 entry had been read when the fixes were made.
- **D-D13-2 Daily close in D13.1.** The three estimators use the close at the end of the RV5 day (the 00:00 UTC close, 2.2's robustness variant), not the engine close: the engine close is one minute later and would make r_t overlap the next day's RV by one minute, a small look-ahead inside corr(r_t, dlogRV_t+1).
- **D-D13-3 "Shows the inverted asymmetry" (D13.1).** PREREG says "shows"; the hypothesis's own note says "a significant inverted sign". Read as: at least 2 of 3 estimators inverted with a two-sided 5% test on Bitstamp, and, for 2018-2025, the same point sign on Binance (B7.1's same-sign venue check). The point-sign-only count is printed for reference. Fixed in the module before the run.
- **D-D13-4 Choices PREREG leaves open in D13.2.** Lee-Mykland window K = ceil(sqrt(252 x returns a day)) (the paper's rule: 270 at 5 minutes, 603 at 1 minute), no intraday-periodicity filter, BH at q = 5% over all tested returns of a venue and frequency, coincidence within 5 minutes; the sentinel statistic as written in volatility_regimes-R4 with Bitstamp's trailing-365-day slot shares; threshold grid 3.00..50.00 by 0.25 and the single-venue rule of the note (<= 1% of days, every venue). Zero returns (stale prices or quotes) lower the local bipower estimate and can inflate detections; their share is printed per venue and year.
- **D-D13-5 Scope of D13.3.** "Every board and magnitude feature that mixes timeframes" was read as every source of engine.consensus_sources and of the decision board. Sources were recomputed where a daily or on-chain input enters a decision and the source can be rebuilt from btc.sqlite, cm_btc.csv and research_cache with code ported from app/ (read as text; modules outside the batch-L snapshot are never imported, 2.1). Not run, with reasons: the combined direction forecast (its learning layer needs owner-PC files outside the snapshot), the AI brains (no reproducible history), the arena (needs the fear-and-greed index, not reachable, and a state-dependent population). gbm28 and analog2 are run without the fear-and-greed series (the bot's own configuration when it lacks the file); their funding column is dropped by the models' own >50%-coverage rule over 2011-2025. Walk-forward protocols the bot leaves to live state were fixed here: p9 refits quarterly from 2016-01-01 on rows to 72 hours before the refit; swing uses its own yearly walk-forward for the selected setup. Strict = the current join with inputs delayed to their publication (never newer), so a difference can only come from information used before it was published.
- **D-D13-6 Coin Metrics publication times.** Rows of the February-2021 backfill have no first-publication time; the strict joins give them their date + the 99th percentile of the measured 2021-03..2026-05 completion lag. D13.3 therefore cannot audit pre-2021 point-in-time status; D13.4 is the stage that addresses the backfill.
- **D-D13-7 D13.4 details.** 30-day changes are log changes (as the core's features), both ends in the same sample; the effective-sample KS p and the tail shares are reference columns from the hypothesis's note, not part of the PREREG rule.
- **D-D13-8 Download location (as D-L1).** No download was needed for D13 (all inputs on disk).
- **D-D13-9 Second fix and rerun of D13.3.** Reading the first rerun's D13.3 output showed two implementation errors against the module's own pre-run specification: (a) the p9 strict on-chain join built its index with DatetimeIndex(values), which dropped the time zone, so every strict on-chain feature was NaN (all 104,640 hours differed, and the "strict" rich model was in fact a model without on-chain inputs; it scored d hit +0.22 points); (b) the publication-time rule counted rows dated 2021-02-16..2021-02-25, which were completed in the backfill batch of 2021-02-26, as late first publications, whereas the docstring gives backfill rows the imputed time (in the first rerun this added 8 v7 decision days, with E0 changed on one day, 2021-02-24, and the confirmed target on none). Both were fixed (the strict join now also checks that features differ only on hours whose row was unpublished), verified on synthetic data with a planted late batch, and D13.3 was rerun in full as a second counted variant. Results that do not use these lines (magnitude, HAR, gbm28, analog2, crowd, swing) are reproduced exactly; the first rerun's D13.3 status line (failed, on top_vs_crowd) stays in the register and is superseded by the second; its output is not kept (its numbers that differ are quoted here).
- **D-D13-10 Tolerance rule, not a test.** D13.3's rule is a fixed tolerance (|d hit| < 0.5 point), not a significance test. For the crowd sources, about 700 leans of 7 days (about 100 independent weeks) carry a sampling SE of several points, so a difference of about 1 point is within noise; the rule is applied as written regardless.

## Trial records (2.9)

| kind | family | name | status | key (first 16) | note |
|---|---|---|---|---|---|
| test | deterministic | D13.1 volatility_regimes-H11V: return-volatility asymmetry by year | registered | 60d4445a7ee7c134 |  |
| test | deterministic | D13.2 volatility_regimes-H12V: jump frequency and sign on the bot's venues | registered | f5feb869141b9782 |  |
| test | deterministic | D13.3 ml_forecasting-H14V: look-ahead audit of feature alignment | registered | 3b58892baf154bf0 |  |
| test | deterministic | D13.4 onchain_valuation-H14V: the Coin Metrics backfill (outcome-free stage) | registered | fad21623092fb9d7 |  |
| vault_open | vault_2025 | vault opened: research_V0.11 D13 | ran | vault_open|resea |  |
| test | deterministic | D13.4 onchain_valuation-H14V: the Coin Metrics backfill (outcome-free stage) | ran | fad21623092fb9d7 | D13 run |
| test | deterministic | D13.1 volatility_regimes-H11V: return-volatility asymmetry by year | ran | 60d4445a7ee7c134 | D13 run |
| test | deterministic | D13.2 volatility_regimes-H12V: jump frequency and sign on the bot's venues | ran | f5feb869141b9782 | D13 run: error, see out/D13/D13.json |
| test | deterministic | D13.3 ml_forecasting-H14V: look-ahead audit of feature alignment | ran | 3b58892baf154bf0 | D13 run: error, see out/D13/D13.json |
| test | deterministic | D13.1 volatility_regimes-H11V: return-volatility asymmetry by year | failed | 60d4445a7ee7c134 | passed = inverted asymmetry shown in some year 2015-2025; failed = rationale absent |
| variant | deterministic | D13.2 volatility_regimes-H12V: jump frequency and sign on the bot's venues | registered | 6d702683dbcb56ee | rerun after crash fixes (D-D13-1: jump_summary .dt.year; run_g28 tz-aware comparison); the crashed run produced no result for this entry |
| variant | deterministic | D13.3 ml_forecasting-H14V: look-ahead audit of feature alignment | registered | b2fbc352bd605fb6 | rerun after crash fixes (D-D13-1: jump_summary .dt.year; run_g28 tz-aware comparison); the crashed run produced no result for this entry |
| variant | deterministic | D13.2 volatility_regimes-H12V: jump frequency and sign on the bot's venues | ran | 6d702683dbcb56ee | D13 run |
| variant | deterministic | D13.3 ml_forecasting-H14V: look-ahead audit of feature alignment | ran | b2fbc352bd605fb6 | D13 run |
| variant | deterministic | D13.3 ml_forecasting-H14V: look-ahead audit of feature alignment | failed | b2fbc352bd605fb6 | passed = no leak in every source run; failed = a leak in at least one |
| variant | deterministic | D13.3 ml_forecasting-H14V: look-ahead audit of feature alignment | registered | e942a5646db25ab5 | second rerun of D13.3 after fixes D-D13-9: the p9 strict on-chain join lost its time zone (all-NaN strict features) and the Coin Metrics backfill test counted the 2021-02-16..25 rows of the backfill batch as late first publications; the first rerun's D13.3 result is superseded |
| variant | deterministic | D13.3 ml_forecasting-H14V: look-ahead audit of feature alignment | ran | e942a5646db25ab5 | D13 run |
| variant | deterministic | D13.3 ml_forecasting-H14V: look-ahead audit of feature alignment | failed | e942a5646db25ab5 | passed = no leak in every source run; failed = a leak in at least one |

Status semantics: D13.1 passed = an inverted asymmetry is shown in some year 2015-2025, failed = the rationale is absent; D13.3 passed = no leak in any source run; D13.2 and D13.4 have no pass bar (output and flag entries) and end at ran.

## Files

- research_V0.11/b_D13.py (the run), research_V0.11/b_D13_report.py (this report)
- out/D13/D13.json (every number), RESULTS_D13.md, D13_1_asymmetry_by_year.csv, D13_2_jumps_by_year.csv
- out/trials.jsonl (D13 lines appended); no download was made (out/downloads.jsonl unchanged)
