# A unified crash and tail-risk model for BTC, validated across assets

Scope and method. Written 2026-12-16 for the domain-learning research (charter: `00_charter.md`, section 9, item 3). It builds on `derivatives_positioning.md` (carry, BVOL, flushes), `volatility_regimes.md` (HAR-EVT, conformal ranges), `onchain_valuation.md` (MVRV tails) and `../מחקר תחרותי לפי המטרה/vol_targeted_core.md` (vol targeting and the drawdown brake failed), and does not repeat them. The task here is to design the model, not tune it: define crash events, measure base rates, grade the evidence for each input, plan cross-asset validation, decide how the model may act for this bot, and work out how many events a test needs.

How the work was done, and its limits:
- **Literature.** OpenAlex, the Semantic Scholar batch API and the arXiv API gave abstracts. One full text was read: the BIS working-paper PDF of "Crypto Carry" (WP 1087, 54 pages, extracted with pypdf). Everything else is abstract-level. Web search was not used (the shared budget was exhausted).
- **Local computations.** All are descriptive: base rates, event counts, overlap between assets, what V7ns absorbed in past crashes, break-even precision, and power.
  - No candidate predictor was conditioned on BTC crash outcomes, so every input stays blind for the PREREG.
  - Code: `/tmp/claude-0/s/396923183262/scratchpad/extra/crash_tail_model/code/` (`crashlib.py`, `btc_base.py`, `scaled_eras.py`, `v7ns_capture.py`, `breakeven.py`, `cross_base.py`, `power.py`, `oa.py`). Outputs are in `.../out/`; downloads are in `.../dl/`.
- **Data.**
  - BTC: Bitstamp daily candles (`bar` table, tf=12) from `BTC_Bot_Live/data/hist/btc.sqlite`, read-only, 2011-08-18 to 2026-12-09 (5,593 days, no empty days).
  - V7ns and buy-and-hold equity: the frozen-V7 runs saved by the earlier vol_core study (`goal_research/vol_core/eq_all_v2.pkl`, cex0 = 0% fee, 2014-01-01 to 2026-12-08). The buy-and-hold column tracks the Bitstamp close with a daily-return correlation of 0.998.
  - Downloaded:
    - Binance spot daily klines for ETH, LTC, XRP, BNB, ADA, DOGE, SOL and LINK (796 monthly files, all retrieved).
    - FRED: NASDAQCOM, NIKKEI225, DCOILWTICO, VIXCLS, VXNCLS, OVXCLS, GVZCLS, SP500, BAMLH0A0HYM2.
    - Deribit DVOL for BTC and ETH, and Kraken PF_XBTUSD funding.
- **Access failures.**
  - stooq.com reset every connection at the egress proxy (two tries), so no S&P 500 long history and no gold came from it.
  - FRED's LBMA gold series (GOLDAMGBD228NLBM) returned an HTML page, not data.
  - Gold is therefore missing from the cross-asset set.
  - One file listing went to the S3 endpoint behind data.binance.vision instead of data.binance.vision itself. It was a read-only listing.
- **Overlap with the vault year.** The held-out year (2025-12 to 2026-12) has been opened more than 10 times (charter §6). It is included in the descriptive counts here and gives no fresh test.

Grades follow charter §6: **[E]** out-of-sample or replicated; **[P]** partial, in-sample or a single source; **[N]** tested and failed; **[?]** claim without evidence.

## 1. Crash definitions and their base rates in BTC, 2011-2026

### Takeaway
Fixed-threshold crashes are common in BTC, but independent episodes are few:
- 2014-2026 holds 94 independent −10%/7d episodes, 56 of −15%/14d, 33 of −20%/30d and 10 of −30%/90d (2.5 −20%/30d episodes a year).
- Base rates are not stable. After the spot ETFs (2024-01-11 onward), fixed-threshold rates roughly halved, because daily vol fell from about 3.6% to 2.4%.
- Vol-scaled rates (crash measured against the trailing-year vol) moved the other way and rose post-ETF.

So no single definition is stationary. Any model needs online recalibration and an evaluation split by era.

### Cited Findings
- **Event construction used here.** A day t is an event day if the minimum close over t+1..t+H falls below the threshold, measured from the close at t. Event days are merged into independent episodes when they are separated by fewer than H non-event days. Using daily lows instead of closes is reported as a variant. "1d" events are the next day's close-to-close return. — `code/crashlib.py`
- **BTC base rates (share of days that are event days; number of independent episodes in brackets).** — `code/btc_base.py`, output `out/btc_base_rates.csv`

| Definition | 2011-08..2026-12 | 2014-2026 | 2014-17 | 2018-21 | 2022-23 | post-ETF (2024-01-11..) | deriv era (2020-09..) | BVOL era (2023-06-20..) |
|---|---|---|---|---|---|---|---|---|
| −10% within 7d (close) | 14.6% (109) | 13.5% (94) | 15.6% (29) | 18.2% (36) | 9.3% (15) | 7.1% (16) | 10.1% (43) | 6.5% (17) |
| −15% within 14d | 15.7% (65) | 13.9% (56) | 17.7% (22) | 17.0% (19) | 10.1% (8) | 6.8% (8) | 9.7% (24) | 5.8% (9) |
| −20% within 30d | 18.5% (39) | 16.9% (33) | 20.5% (13) | 21.3% (11) | 11.6% (4) | 9.5% (7) | 11.3% (15) | 7.9% (7) |
| −30% within 90d | 20.7% (13) | 20.0% (10) | 21.2% (4) | 30.5% (5) | 15.3% (1) | 6.2% (2) | 14.1% (4) | 5.1% (2) |
| next-day return ≤ −7% | 3.2% (158) | 2.6% (112) | 3.6% (46) | 3.4% (47) | 1.8% (12) | 0.75% (7) | 1.6% (35) | 0.71% (8) |
| next day in worst 1% (expanding quantile) | 0.33% (16) | 0.21% (10) | 0.14% (2) | 0.27% (4) | 0.27% (2) | 0.19% (2) | 0.22% (5) | 0.16% (2) |
| −10%/7d on intraday lows | 22.1% (130) | 20.7% (112) | 24.0% (37) | 26.2% (42) | 13.8% (15) | 13.2% (20) | 16.2% (48) | 11.8% (21) |
| −20%/30d on intraday lows | 26.1% (41) | 24.0% (36) | 30.1% (12) | 27.9% (13) | 16.6% (5) | 15.1% (8) | 17.7% (17) | 12.6% (8) |

- **The deriv-era numbers match the earlier note** (10.1% and 43 episodes for −10%/7d), so the two counts agree. — `derivatives_positioning.md` (base-rate block)
- **Vol-scaled definitions.** The event is a forward H-day minimum log return below −k × (trailing 365-day daily std at t) × √H. Results are given as k sd/H days: share of event days (episodes). — `code/scaled_eras.py`

| Definition | 2012-13 | 2014-17 | 2018-21 | 2022-23 | post-ETF | 2014-2026 |
|---|---|---|---|---|---|---|
| 1.0 sd / 7d | 12.2% (9) | 12.7% (31) | 16.2% (36) | 11.8% (18) | 18.0% (28) | 14.8% (112) |
| 1.5 sd / 30d | 4.8% (3) | 6.9% (8) | 8.8% (7) | 6.6% (2) | 12.2% (8) | 8.6% (24) |
| 2.0 sd / 30d | 2.1% (2) | 2.7% (5) | 6.2% (4) | 3.3% (1) | 6.7% (4) | 4.7% (13) |
| Median trailing-1y daily vol | 6.45% | 3.69% | 4.24% | 3.39% | 2.38% | 3.61% |

- **Cycle-scale drawdowns from the all-time high.** Counted once per ATH cycle, BTC fell 30% or more from an ATH 10 times, 50% or more 7 times and 75% or more 4 times (crossing dates 2011-10, 2015-01, 2018-11, 2022-11). — `code/btc_base.py`
- **List of the 39 −20%/30d episode onsets (2011-2026)**, for the PREREG event registry: 2011-08-18, 2012-01-05, 2012-08-02, 2012-10-02, 2013-03-27, 2013-09-02, 2013-11-18, 2014-07-18, 2014-12-04, 2015-03-11, 2015-07-24, 2015-11-03, 2015-12-16, 2016-06-16, 2016-12-28, 2017-02-23, 2017-06-11, 2017-08-15, 2017-11-04, 2018-07-23, 2018-10-20, 2019-06-26, 2019-10-25, 2020-02-09, 2021-01-07, 2021-02-21, 2021-04-13, 2021-09-05, 2021-11-07, 2022-04-09, 2022-08-08, 2022-10-25, 2024-06-05, 2024-07-21, 2025-02-20, 2025-10-21, 2026-01-05, 2026-05-05, 2026-10-15. — `code/btc_base.py`
- **Definitions used in the literature differ.**
  - Drawdown-based definitions: a run of losses interrupted only by a rebound smaller than ε, measured from a local peak. Johansen and Sornette argue that the largest drawdowns are "outliers" relative to the bulk distribution [P]. — [Johansen & Sornette, J. Risk 2001](https://doi.org/10.21314/jor.2002.058)
  - The same ε-drawdown labels are used for BTC crash classification (window 30 days, horizon 14 days). — [Liu, Shu & Zhu, Stats 2024 (MDPI)](https://doi.org/10.3390/stats7020025)
  - The BIS "Crypto Carry" paper defines no crash events. It uses realized skewness of daily returns over the next 1 to 3 months, and the 25-delta risk reversal as the price of crash risk. — [BIS WP 1087 PDF](https://www.bis.org/publications/working-paper-1087-crypto-carry.pdf)
  - Chen, Hong and Stein forecast negative skewness (not events) in the cross-section of stocks. — [JFE 2001](https://doi.org/10.1016/s0304-405x(01)00066-6)

### Inferences
- **Declare four primary event definitions in the PREREG, before any conditional look:**
  - E7: 1.0 sd/7d, vol-scaled;
  - E30: 1.5 sd/30d, vol-scaled;
  - F7: −10%/7d, fixed;
  - F30: −20%/30d, fixed.
- **Why both kinds.** Fixed thresholds are what hurts the account. Vol-scaled events are what a model can transfer across assets, and they stop the vol forecast from winning by construction. Report both. Choose one primary metric per hypothesis.
- **Count independent episodes, not days, for power and inference.** BTC 2014-2026 offers about 10 to 112 episodes depending on the definition.
- **Too rare for classification.** The "worst 1% day" definition (10 episodes in 2014-2026) and the −30%/90d definition (10 episodes) are too rare. They belong to EVT tail fitting (volatility_regimes-H3) and to cycle-scale description, not to a classifier.
- **The post-ETF break cuts both ways.** A model fitted on 2014-2021 fixed-threshold events would overpredict after 2024 (rates halved). A vol-scaled model would underpredict (rates rose). Both need online recalibration (see §5). Calibration must be reported by era, not pooled.
- **Close vs intraday low matters.** Using daily lows raises rates by about half (13.5% vs 20.7% for −10%/7d). Use closes for the model, because the core decides on daily closes. Use lows only for liquidation-distance work (any short or leverage route).

### Gaps
- Coin Metrics or Glassnode MVRV-based "cycle crash" labels were not reconstructed here. They are cycle-scale with about 4-5 events per tail (onchain note).
- No source was found that compares crash definitions for predictive stability across eras in crypto.

## 2. Which inputs have published evidence for crash prediction, at what horizon, in or out of sample

### Takeaway
No input has out-of-sample evidence for predicting BTC crashes:
- **Carry.** The only peer-reviewed crypto-specific result is carry → more negative realized skew and higher crash-insurance prices over 1 to 3 months. It is in-sample (March 2019 to January 2022), significant on OKEx and weaker on CME. The published Management Science abstract no longer mentions crash prediction.
- **Cross-asset analogs** (FX carry → crash risk; industry run-ups → crash probability) are in-sample. The 2026 extension of the run-up result to 1792-2024 finds that booms predict higher volatility in both directions, not crashes.
- **Volatility.** Conditional volatility (HAR-EVT) is the only robust [E] input for tail quantiles. It does not warn of crashes that start from calm (March 2020).
- **Everything else** has no systematic out-of-sample scoring: LPPLS bubble indicators, critical-slowing-down signals, ML crash classifiers, liquidation-cascade precursors and MVRV extremes. These are case studies, single splits or about 5 events.

### Cited Findings
- **Crypto carry (Schmeling, Schrimpf, Todorov; BIS WP 1087, full text read).**
  - Sample and method: daily data, March 2019 to January 2022, with Newey-West standard errors.
  - Table 8: carry is the 1-month BTC basis, standardized. Each cell gives the coefficient, its standard error in brackets, and the stars as printed.

    | Venue (N) | Risk reversal, same day | Realized skew, next 1m | Realized skew, next 3m | Spot return, next 1m | Spot return, next 3m |
    |---|---|---|---|---|---|
    | OKEx (912-952) | −4.44 (0.61)\*\*\* | −0.21 (0.06)\*\*\* | −0.14 (0.04)\*\*\* | −0.05 (0.01)\*\*\* | −0.14 (0.02)\*\*\* |
    | CME (286-340) | −5.48 (0.65)\*\*\* | −0.09 (0.08), n.s. | −0.12 (0.05)\*\* | −0.05 (0.03), n.s. | −0.12 (0.05)\*\* |

  - Adjusted R² is 0.07 for the 1-month skew regression and 0.10 for the 3-month return regression (OKEx).
  - ETH results are similar but weaker: OKEx 1-month skew −0.14\*\*\*, 3-month skew not significant.
  - The authors: a one-dollar rise in 1-month carry "predicts a five dollar decline in spot prices which is overcompensated by a six dollar decline in futures prices". Option measures explain 42-44% of carry's variation.
  - Grade [P]: in-sample, about 3 years, overlapping monthly windows (about 35 independent months).
  - Source: [BIS WP 1087 PDF](https://www.bis.org/publications/working-paper-1087-crypto-carry.pdf); [BIS page](https://www.bis.org/publications/working-paper-1087-crypto-carry)
- **The published version (Management Science, 2026).** The abstract emphasizes carry "sometimes exceeding 40% per annum", an "inconvenience yield", and the two forces (trend-chasing small investors and limited arbitrage capital). It does not mention crash prediction. Whether Table 8 survived in the published version could not be checked: the full text was not available. — [Semantic Scholar record, doi 10.1287/mnsc.2024.05069](https://doi.org/10.1287/mnsc.2024.05069)
- **FX carry crashes (Brunnermeier, Nagel, Pedersen 2008).**
  - Carry-currency moves are negatively skewed because carry trades unwind suddenly when risk appetite and funding liquidity fall.
  - "Funding liquidity measures predict exchange rate movements".
  - "Carry-trade losses reduce future crash risk, but increase the price of crash risk".
  - Grade [P] (in-sample; replicated in spirit in many later FX papers, which were not checked here).
  - Source: [NBER Macro Annual, doi 10.1086/593088](https://doi.org/10.1086/593088)
- **Run-ups and crashes in stocks.**
  - Greenwood, Shleifer and You (1926-2014 US industries, 1985-2014 international sectors): sharp price increases do not predict low average returns, but they do predict "a substantially heightened probability of a crash". Volatility, turnover, issuance and the price path of the run-up help forecast the crash. Grade [P]. — [JFE 2019](https://doi.org/10.1016/j.jfineco.2018.09.002); [NBER w23191](https://doi.org/10.3386/w23191)
  - Goetzmann, Manninen and Tyler (2026) extend that analysis to 2024 and to Cowles data from 1871-1938. They find that "Booms do not reliably predict crashes, but they do predict higher subsequent volatility, increasing the likelihood of both large gains and large losses". Grade [P]: out-of-sample, and it weakens the crash-specific reading. — [NBER w34903](https://doi.org/10.3386/w34903)
- **After crashes.** Across 101 markets from 1692 to 2015, extremely large annual declines are typically followed by positive returns; smaller declines are not. Grade [P]. — [Goetzmann & Kim, NBER w23830](https://doi.org/10.3386/w23830)
- **Turnover and past returns forecast negative skewness in individual stocks** (cross-section). Grade [E] for stocks: widely replicated, 2,194 citations. Its transfer to a single asset's time series is untested. — [Chen, Hong & Stein, JFE 2001](https://doi.org/10.1016/s0304-405x(01)00066-6)
- **Momentum crashes** are partly forecastable: they occur "in panic states, following market declines and when market volatility is high", at market rebounds. For a long-only trend core, this is the opposite risk (a whipsaw at the rebound), not a crash. A 2026 pre-registered replication plan exists, but no results were visible. Grade [E] for the original. — [Daniel & Moskowitz, JFE 2016](https://doi.org/10.1016/j.jfineco.2015.12.002); [OSF replication plan](https://doi.org/10.17605/osf.io/jq3zk)
- **Critical slowing down** (rising autocorrelation and variance before a transition). There is evidence before Black Monday 1987; results are "mixed or insignificant" for 1997, 2000 and 2008. Grade [P], mostly negative. — [Diks, Hommes & Wang, Empirical Economics 2018](https://doi.org/10.1007/s00181-018-1527-3)
- **LPPLS bubble diagnostics for BTC.**
  - On daily data, the LPPLS confidence indicator "fails to provide effective warnings" when price moves sharply over a short time. The authors' fix (1-hour and 30-minute data) is a case study, not a scored forecast. — [Shu & Zhu, Physica A 2020](https://doi.org/10.1016/j.physa.2020.124477); [arXiv 1905.09647](http://arxiv.org/abs/1905.09647v2)
  - Metcalfe-based fundamental value plus LPPLS on at least four bubbles; case analysis. — [Wheatley et al., R. Soc. Open Sci. 2019](https://doi.org/10.1098/rsos.180538); [Gerlach et al. 2019](https://doi.org/10.1098/rsos.180643)
  - Grade [?] to [P].
- **ML crash classifier for BTC** (contrastive learning). Labels come from ε-drawdown peaks; window 30 days, horizon 14 days; one 80/20 time split; the paper reports +15.8% balanced accuracy over six baselines. Grade [P], weak: one split and few peaks in the test set. The count was not extracted. — [Liu, Shu & Zhu, Stats 2024](https://doi.org/10.3390/stats7020025)
- **Conditional EVT (vol filter, then a GPD tail)** is the standard tail-quantile method. Grade [E] as a method. For BTC, a Bayesian GPD puts the daily 99% VaR near −13.6% and the ES near −22.1% (preprint, [P]). — [McNeil & Frey, JEF 2000](https://doi.org/10.1016/s0927-5398(00)00012-8); [Bhat et al. preprint](https://doi.org/10.20944/preprints202509.2093.v1); details in `volatility_regimes.md` §4
- **The vol forecast did not warn of V7's worst drawdown.** That drawdown (−65.5%, 2019-06 to 2020-03-12) began in a calm market, and the forecast rose only after the crash began. [E, this bot] — `vol_targeted_core.md` §2.5
- **Liquidation cascades** (seven BTCUSDT events, 2022-2025). No price, leverage or order-flow metric warned before all seven. Taker-flow variance fell before six of the seven, "too weakly to flag an individual crash". Grade [P], unreviewed. — [arXiv 2607.27070](https://arxiv.org/pdf/2607.27070) via `derivatives_positioning.md` §2
- **MVRV extremes.** CM MVRV fell below 1 in about 5 bear episodes since 2011. Its expanding top-5% fired only in 2013, 2017 and early 2021, and never after March 2021. Cycle-top MVRV levels shrank every cycle (8.07 → 2.78). That leaves about 4-5 events per tail. Grade [P] for description, untestable for prediction. — `onchain_valuation.md` Q1
- **Implied volatility.**
  - BTC: no peer-reviewed test of IV, VRP or term-structure inversion as a crash predictor was found (earlier note).
  - Equities: the variance premium (VIX² minus conditional variance) predicts stock returns, while conditional variance predicts economic activity. Grade [P]. — [Bekaert & Hoerova, NBER w18995](https://doi.org/10.3386/w18995)
  - DVOL exceeded subsequent 30-day realized vol on about 74% of days in 2022-2026 (earlier note, [P]).
- **Crash dependence across coins.** Across 13 large coins (late 2021 to 2025), lower-tail dependence is "near-complete and stable", and standard models underestimate market-wide crash probability "by roughly eight-fold". Grade [P]. — [arXiv 2606.16840](https://arxiv.org/abs/2606.16840) via `volatility_regimes.md`
- **Vol management fails out of sample in equities.** Across 103 equity strategies, volatility-managed portfolios "do not systematically outperform" the unmanaged ones out of sample, because of "structural instability in the underlying spanning regressions". This matches the bot's own failure of vol targeting. Grade [E]. — [Cederburg, O'Doherty, Wang & Yan, JFE 2020](https://doi.org/10.1016/j.jfineco.2020.04.015)
- **Trend-following in crises.** Time-series momentum "performed well in 8 out of 10 of the largest crisis periods" since 1880 (crises defined by 60/40 drawdowns). This is evidence that a trend core already handles slow crashes. Grade [E]. — [Hurst, Ooi & Pedersen, JPM 2017](https://doi.org/10.3905/jpm.2017.44.1.015)
- **Real-time bubble dating (PSY/GSADF)** was developed for "warning alerts" on S&P 500 history. It is a candidate cross-asset input for "explosive run-up". Grade [P] as a crash predictor. — [Phillips, Shi & Yu, IER 2015](https://doi.org/10.1111/iere.12132)

### Inferences
Input shortlist for a unified model. The prior sign is fixed from the literature, so nothing is fitted on BTC.

| Input | Prior sign and target | Horizon in the source | In/out of sample | Grade | Transfers across assets? |
|---|---|---|---|---|---|
| HAR σ̂ + conditional EVT | Scales the fixed-threshold crash probability (mechanical) | 1-10 days | Out of sample (method) | E | Yes (all assets) |
| Carry (funding 30-day average, quarterly basis) | High → more crash risk / negative skew | 1-3 months | In-sample 2019-2022 | P | Crypto only; FX carry is a prior analog |
| Leverage build-up (OI vs market cap, OI growth > price) | High → fragility | Weeks | Practitioner, n≈6 | ? | Crypto only |
| Run-up / explosiveness (1-2y return percentile, PSY) | High → more volatility in both tails (GMT 2026); crash claim weakened | 1-2 years | In-sample; partly replicated out of sample | P | Yes |
| IV minus HAR (VRP) | Sign ambiguous: stress vs complacency | 1 month | In-sample | P/? | Yes, where an IV index exists |
| Calm compression | Low vol for long → fat-tail risk (V7's 2020 drawdown) | Weeks | Untested | ? | Yes |
| Post-flush / post-crash state | Lower future crash risk (BNP); rebound after extreme declines (Goetzmann-Kim) | 1-30 days | In-sample | P | Yes (as "after a ≥3 sd day") |
| MVRV extreme | High → cycle top | Months | About 3 events | P/untestable | BTC only |

- **The crash literature mostly predicts skewness or tail prices, not events,** and mostly in-sample. The honest prior for any single input adding a ΔAUC of 0.05 or more over a vol-plus-trend baseline is low.
- **Carry is the only input with a crypto-specific peer-reviewed tail result.** Its paper sample ended in January 2022. That makes February 2022 to November 2026 a genuine out-of-sample window for replicating that very regression (H3 below), the cleanest test this note can offer.

### Gaps
- The Brunnermeier-Nagel-Pedersen, Greenwood-Shleifer-You and Goetzmann-Manninen-Tyler effect sizes (crash probabilities by run-up bucket) were not visible in the abstracts. No numbers are quoted.
- No out-of-sample crash-prediction study for BTC was found that uses proper scoring (Brier/log score) against a vol baseline.

## 3. Cross-asset validation: what transfers and what is crypto-specific

### Takeaway
Fixed BTC thresholds are nearly useless outside crypto:
- NASDAQ had 10 and the Nikkei 12 episodes of −20%/30d in 56 and 76 years.
- Vol-scaled definitions give 92 to 141 episodes per traditional index and 68 for WTI.

Pooling other coins adds much less independent information than it seems:
- Since 2018-06, the 8 alts plus BTC produced 208 −20%/30d asset-episodes, but they fall into only 35 distinct 30-day clusters, against BTC's own 20 episodes.
- Many alt episodes (ETH 15/24, BNB 16/24) start inside a BTC crash window, about twice the chance rate.

Traditional-market crash onsets overlap BTC windows at about chance rates. They are genuinely independent events, and the only route to the 200-400 events that power requires (§5). What transfers is the price-and-vol layer plus implied vol. Carry, open interest, liquidations and MVRV are crypto-only.

### Cited Findings
- **Cross-asset base rates.** Share of days that are event days (independent episodes in brackets). Traditional markets use horizons in trading days (H × 5/7). Vol scaling uses the trailing-year daily std. — `code/cross_base.py`, output `out/cross_base_rates.csv`

| Asset (source, start) | Years | Annual vol | −10%/7d | −20%/30d | −30%/90d | 1.0 sd/7d | 1.5 sd/30d | 2.0 sd/30d |
|---|---|---|---|---|---|---|---|---|
| BTC (Bitstamp, 2011-08) | 15.3 | 0.82 | 14.6% (109) | 18.5% (39) | 20.7% (13) | 14.3% (121) | 8.1% (27) | 4.4% (15) |
| ETH (Binance, 2017-08) | 9.3 | 0.87 | 20.0% (91) | 25.0% (24) | 34.0% (10) | 16.6% (87) | 10.7% (16) | 4.6% (9) |
| LTC (2017-12) | 9.0 | 0.91 | 22.5% (99) | 29.8% (26) | 37.1% (10) | 16.0% (85) | 8.0% (18) | 2.6% (6) |
| XRP (2018-05) | 8.6 | 0.97 | 19.0% (85) | 25.2% (25) | 28.8% (10) | 11.7% (67) | 5.5% (12) | 3.0% (5) |
| BNB (2017-11) | 9.1 | 0.93 | 15.6% (80) | 18.9% (24) | 24.1% (7) | 12.8% (72) | 7.6% (18) | 3.4% (7) |
| ADA (2018-04) | 8.6 | 0.98 | 25.9% (107) | 33.5% (25) | 44.4% (7) | 14.9% (82) | 8.0% (14) | 3.0% (7) |
| DOGE (2019-07) | 7.4 | 1.24 | 22.6% (81) | 28.3% (24) | 32.7% (7) | 13.3% (64) | 3.9% (11) | 0.3% (4) |
| SOL (2020-08) | 6.3 | 1.13 | 27.5% (78) | 35.0% (22) | 40.0% (6) | 15.2% (56) | 9.3% (10) | 4.9% (6) |
| LINK (2019-01) | 7.9 | 1.06 | 26.0% (97) | 29.9% (27) | 33.0% (8) | 15.6% (75) | 7.9% (16) | 2.5% (9) |
| NASDAQ Composite (FRED, 1971-02) | 55.9 | 0.20 | 0.8% (35) | 1.0% (10) | 1.8% (9) | 20.6% (492) | 14.1% (92) | 8.3% (68) |
| Nikkei 225 (FRED, 1949-05) | 76.4 | 0.20 | 0.5% (32) | 0.6% (12) | 1.0% (5) | 18.1% (653) | 11.7% (141) | 6.3% (84) |
| WTI crude (FRED, 1986-01; floored at $1 for April 2020) | 37.9 | 0.74 | 4.8% (122) | 4.9% (32) | 6.6% (17) | 19.3% (360) | 10.9% (68) | 5.0% (41) |

- **Dependence on BTC.** Each cell gives an asset's episode onsets that fall within ±7 days of a BTC event day (same definition, overlapping span), with the chance rate (share of days within ±7 days of a BTC event day) in brackets. — `code/cross_base.py`

| Asset | −20%/30d | 1.5 sd/30d | −10%/7d |
|---|---|---|---|
| ETH | 15/24 (30%) | 12/16 (16%) | 58/91 (42%) |
| BNB | 16/24 (29%) | 12/18 (17%) | 55/80 (42%) |
| LTC | 10/26 (29%) | 10/18 (17%) | 51/99 (41%) |
| XRP | 10/25 (26%) | 7/12 (16%) | 46/85 (39%) |
| ADA | 6/25 (27%) | 7/14 (16%) | 39/107 (39%) |
| DOGE | 9/24 (25%) | 5/11 (17%) | 36/81 (37%) |
| SOL | 7/22 (23%) | 6/10 (19%) | 30/78 (36%) |
| LINK | 7/27 (24%) | 8/16 (17%) | 39/97 (37%) |
| NASDAQ | 1/1 | 4/17 (17%) | 8/8 |
| Nikkei | 2/3 | 5/26 (17%) | 5/7 |
| WTI | 5/14 (34%) | 6/33 (17%) | 26/48 (43%) |

- **Pooled independence since 2018-06** (30-day clustering of onsets). — `code/cross_base.py`

| Definition | BTC episodes | 9 crypto assets: asset-episodes | 9 crypto assets: distinct clusters | NASDAQ + Nikkei + WTI, full history |
|---|---|---|---|---|
| −20%/30d | 20 | 208 | 35 | 54 (10 + 12 + 32) |
| 1.5 sd/30d | 15 | 130 | 26 | 301 (92 + 141 + 68) |

- **Literature support.** Lower-tail dependence across 13 large coins is near-complete. [P] — [arXiv 2606.16840](https://arxiv.org/abs/2606.16840)
- **Implied-vol indices available for a cross-asset IV/VRP test.** All were verified here by download.

| Index | Asset | Source | Start (verified 2026-12-16) |
|---|---|---|---|
| VIX | S&P 500 | FRED | 1990-01-02 |
| VXN | Nasdaq-100 | FRED | 2001-02-02 |
| OVX | Oil | FRED | 2007-05-10 |
| GVZ | Gold | FRED | 2008-06-03 |
| DVOL | BTC and ETH | Deribit public API (daily candles) | 2021-03-24 (both coins); an earlier note left the DVOL launch date unverified |
| BVOL | BTC | data.binance.vision | 2023-06-20 (earlier note) |
| BVOL | ETH | data.binance.vision | 2023-06-20 (first daily file present) |

  Sources: [FRED VIXCLS](https://fred.stlouisfed.org/graph/fredgraph.csv?id=VIXCLS); [FRED VXNCLS](https://fred.stlouisfed.org/graph/fredgraph.csv?id=VXNCLS); [FRED OVXCLS](https://fred.stlouisfed.org/graph/fredgraph.csv?id=OVXCLS); [FRED GVZCLS](https://fred.stlouisfed.org/graph/fredgraph.csv?id=GVZCLS); [Deribit get_volatility_index_data](https://www.deribit.com/api/v2/public/get_volatility_index_data?currency=BTC&start_timestamp=1577836800000&end_timestamp=1640995200000&resolution=1D); [data.binance.vision BVOLIndex](https://data.binance.vision/?prefix=data/option/daily/BVOLIndex/)
- **Crypto derivatives for a pooled carry test.**
  - Binance ETHUSDT funding: monthly files from 2020-01 (2019-12 absent).
  - ETHUSDT 5-minute metrics: from 2021-12-01 (BTC's from 2020-09).
  - Coin-margined ETHUSD_PERP daily klines: present from 2020-09.
  - SOLUSDT funding: present in 2021-01.
  - Source: [data.binance.vision fundingRate](https://data.binance.vision/?prefix=data/futures/um/monthly/fundingRate/); [metrics](https://data.binance.vision/?prefix=data/futures/um/daily/metrics/ETHUSDT/)
- **Kraken Futures funding (PF_XBTUSD)** returned 8,903 hourly rates from 2025-12-10 to 2026-12-16 only, so it is useful for forward monitoring, not history. — [Kraken historicalfundingrates](https://futures.kraken.com/derivatives/api/v4/historicalfundingrates?symbol=PF_XBTUSD)
- **Carry predicts the futures-spot convergence in commodities too.** The BIS paper reports gold, silver, oil and gas β estimates in Figure A.1 (graph only; no crash test). — [BIS WP 1087 PDF](https://www.bis.org/publications/working-paper-1087-crypto-carry.pdf)

### Inferences
- **Recommended validation order (reverses the usual one, to protect BTC's few events):**
  - (1) **Develop** the price-and-vol layer and the IV layer on traditional markets: NASDAQ 1971+, Nikkei 1949+, WTI 1986+, with VIX, VXN and OVX for IV, and S&P 500 and gold added on the owner's PC from stooq.
  - (2) **Check transfer** on the alts as one block. The cluster count, not the asset count, is the sample size.
  - (3) **Confirm** on BTC with the spec frozen. BTC is only asked for the same sign and calibration, not for significance (power is too low; §5).
- **Transfers (structure is common across assets):** volatility clustering, conditional EVT, vol compression, run-up or explosiveness, drawdown state, the IV−RV premium and post-crash dynamics.
- **Crypto-specific, with no direct cross-asset test:**
  - funding and basis (FX carry is only a prior analog, and stock-index basis is not on the allowed hosts);
  - OI and liquidation flushes;
  - MVRV;
  - 24/7 cascades.
- **Pooling for the crypto-specific layer.** These inputs can be pooled only across BTC, ETH and a few alts with perps (ETH funding 2020-01+, ETH metrics 2021-12+). Clustering by date then leaves about 25-35 independent events, so the crypto layer stays underpowered even when pooled.
- **Vol-scaled events are the right cross-asset target.** BTC's fixed −10%/7d is about a 1-sd weekly move for BTC but a 1-in-150-year event for the Nikkei. The 1.5 sd/30d event happens on about 8-14% of days in every asset (BTC 8.1%, ETH 10.7%, NASDAQ 14.1%, Nikkei 11.7%, WTI 10.9%), so one model with one threshold can be scored across assets.
- **What is unlikely to transfer:** anything tied to BTC's secular vol decline (daily vol fell from 6.45% in 2012-13 to 2.38% post-ETF) and to BTC's drift. Drift reduces min-based event rates, which helps explain why BTC's vol-scaled rates are lower than the equity indices'.

### Gaps
- No long S&P 500 daily history or gold series came through (stooq connection resets; FRED's LBMA gold series not available). These are owner-PC downloads.
- FX carry data (for a direct carry-crash replication outside crypto) is not on the allowed hosts.
- The overlap test is crude: a fixed ±7-day window, against the share of days in BTC windows. A proper test would use tail-dependence estimators.

## 4. How a crash model should act for this bot, and what V7ns already captures

### Takeaway
V7ns already absorbs only part of each crash:
- Median capture is about two-thirds of buy-and-hold's crash-window loss (0.67-0.75 depending on the definition).
- It avoids 39-46% of buy-and-hold's crash log-loss over 2014-2026. It does this best in slow bear markets (2022) and worst in crashes from calm (2019-06 to 2020-03, capture 1.05).

Going flat on a crash flag is a disguised daily direction forecast:
- To break even, flagged days must be crash-window days 30% of the time (7-day windows, base 22%), 48% of the time (30-day windows, base 33%) or 56% of the time (90-day windows, base 34%).
- That is a 1.3-1.65× lift in daily timing, which no direction source has delivered (charter §3). It is the same reason vol targeting and the drawdown brake failed: V7ns earns most on volatile days.

So the crash model's first job is to **gate short-volatility sleeves** (range buy on idle cash, harvest ladder, resting bids). Being wrong costs little there, and dropping the range buy outright already helped. Its second job is risk cards, loss budgets and a "don't sell into a flush" execution guard. A partial core cut is allowed only as one pre-registered hypothesis with the break-even rule built in.

### Cited Findings
- **What V7ns absorbed in past BTC crash episodes.** Return from onset to the episode's trough, from frozen-V7 V7ns equity at 0% fee, 2014-01-01 to 2026-12-08. — `code/v7ns_capture.py`

| Definition (2014-2026) | Episodes | Median BH loss | Median V7ns loss | Median capture | Capture < 0.25 | Capture > 0.75 | Sum of log losses, BH → V7ns |
|---|---|---|---|---|---|---|---|
| −10%/7d | 94 | −15.4% | −11.5% | 0.68 | 11% | 43% | −21.00 → −12.86 (ratio 0.61) |
| −20%/30d | 33 | −23.7% | −19.2% | 0.67 | 15% | 30% | −13.29 → −7.19 (0.54) |
| −30%/90d | 10 | −47.7% | −27.9% | 0.68 | 10% | 20% | −7.59 → −4.23 (0.56) |
| next day ≤ −7% | 112 | −9.6% | −7.0% | 0.75 | 12% | 51% | −13.48 → −9.43 (0.70) |

- **Trend works best in slow bears and worst from calm.** V7ns, onset to trough. — `code/v7ns_capture.py`

| Episode | BH | V7ns |
|---|---|---|
| 2021-10-15 → 2022-11-09 | −74.2% | −12.4% |
| 2022-04-09 → 2022-06-18 | −55.7% | −8.8% |
| 2019-06-26 → 2020-03-12 | −62.5% | −65.5% |
| 2020-02-09 → 2020-03-12 | −52.4% | −46.4% |
| 2017-01-04 → 2017-01-11 (fast crash) | −30.2% | −29.9% |

- **The capture ratio is improving slowly by era.** Median capture for −20%/30d episodes was 0.73 (2014-17), 0.67 (2018-21) and 0.61 (2022-26); for −10%/7d it was 0.74, 0.66 and 0.62. One artifact: the 2017-11-04 −20%/30d episode merges into a run that extends past the December 2017 top, so its capture ratio (−3.3) is meaningless. — `code/v7ns_capture.py`
- **Break-even precision for a binary "go flat" flag on V7ns.** Window days run from the day after onset to the trough. p* = g/(g+l), where g is V7ns's mean daily log return outside windows and l is the mean daily loss inside them. — `code/breakeven.py`

| Definition | Window days (share) | V7ns in window | V7ns outside | p* for V7ns | p* for BH |
|---|---|---|---|---|---|
| −10%/7d | 1,057 (22.4%) | −1.22%/day | +0.525%/day | 0.30 | 0.26 |
| −20%/30d | 1,533 (32.5%) | −0.47%/day | +0.425%/day | 0.48 | 0.39 |
| −30%/90d | 1,601 (33.9%) | −0.26%/day | +0.340%/day | 0.56 | 0.44 |

- **Illustrative value per year on V7ns** (log points, before costs and path effects):
  - −20%/30d windows: recall 30% at precision 30% gives −18.6 points; recall 30% at precision 50% gives +1.5; recall 20% at precision 60% gives +4.4.
  - −10%/7d windows: recall 30% at precision 50% gives +17.0. But that needs a 2.3× lift in picking which days fall, which is a daily direction forecast.
  - Source: `code/breakeven.py`
- **Earlier failures** (do not repeat):
  - Vol targeting the core: ΔSharpe −0.016 (90% range −0.094 to +0.063, p = 0.63).
  - Drawdown brake: −14.5 CAGR points a year, and it failed in the held-out year too.
  - Why: V7ns's Sharpe is 1.90 in the most volatile quintile and 0.92 in the calmest, with no leverage effect (correlation +0.02).
  - Source: `vol_targeted_core.md` (Hebrew summary)
- **The short-vol sleeve is the weak spot.**
  - The range buy on idle cash, not the core, bought into March 2020.
  - Dropping it (v7z) gave a walk-forward MaxDD of −49.0% vs −65.5%, Sharpe +0.14 and CAGR +2.5 points (2018-2025). Not significant after counting; in shadow.
  - Source: `vol_targeted_core.md`; `volatility_regimes.md` §2
- **Cross-asset logic for the same choice.**
  - Vol management does not beat unmanaged portfolios out of sample (Cederburg et al., [E]). — [JFE 2020](https://doi.org/10.1016/j.jfineco.2020.04.015)
  - Trend already performs in most large crises (Hurst-Ooi-Pedersen, [E]). — [JPM 2017](https://doi.org/10.3905/jpm.2017.44.1.015)
  - Carry losses lower future crash risk (BNP). — [NBER Macro Annual 2008](https://doi.org/10.1086/593088)
  - Extreme declines are followed by positive returns (Goetzmann-Kim). — [NBER w23830](https://doi.org/10.3386/w23830)

### Inferences
**Proposed design.** The structure and constants are to be frozen in PREREG before any conditional look; nothing below was fitted.
- **Output.** Daily calibrated probabilities P(E7), P(E30), P(F7) and P(F30) for the next 7 and 30 days, published with the base rate beside them.
- **Layer 0, the vol channel.**
  - For fixed-threshold events: filtered historical simulation, i.e. HAR σ̂ times the empirical standardized residuals (or HAR-EVT GPD tails, volatility_regimes-H3). This gives P(min over h ≤ θ).
  - For vol-scaled events: the expanding base rate times a vol-ratio term (σ̂_HAR / trailing-year σ).
  - This layer is the benchmark every other input must beat.
- **Layer 1, fragility flags.** Binary flags, each at its own expanding 90th percentile with a one-day lag, signs fixed a priori:
  - F1 carry extreme (crypto);
  - F2 leverage build-up (crypto);
  - F3 run-up/explosiveness (all assets);
  - F4 calm compression (all assets).
  - Combination: logit P = logit P0 + β × (number of active flags).
  - β is either fixed a priori (for example log-odds +0.4 per flag, about 1.5× odds) or estimated once on the pooled traditional-market data for F3-F4 and frozen. Crypto flags reuse the same β; nothing is fitted on BTC.
  - The IV/VRP term enters only after a two-sided pooled test (H2) fixes its sign.
- **Layer 2, state modifiers. These never raise exposure.**
  - S1, a post-flush or post-≥3 sd-day state: blocks non-urgent core sells for N hours (derivatives_positioning-H6) and, per BNP and Goetzmann-Kim, is not counted as extra crash risk unless H5 says so.
  - S2: V7ns's own exposure, which already captures part of the risk (see above).
- **Calibration.** Online recalibration (expanding Platt or isotonic, or an adaptive-conformal-style update of the event threshold). This is needed because base rates shift by era (§1). Method: [Gibbs & Candès, arXiv 2106.00170](https://arxiv.org/abs/2106.00170v3).
- **Actions, in priority order.**
  - (a) Amber (P above 1.25× base) and Red (P above 2× base) pause new short-vol sleeve buys (range buy on idle cash, ladder bids) and widen offsets. Must beat both always-on and always-off (v7z) (H6).
  - (b) USD risk card and sleeve loss budgets (volatility_regimes-R5, R8).
  - (c) Execution guard during flushes.
  - (d) A core cut to 50% on Red while V7ns is long: only as H7, with the break-even precision as part of the pass rule. Expected to fail.
- **What the model must never do:** add exposure, leverage or shorts, or override the 24-hour risk-raise rule. Exposure steps stay binary because of the minimum-order granularity at about 85 USD (derivatives_positioning-R5).
- **Why sleeves first.** A sleeve's unconditional value is about zero or negative (v7z), so a mediocre crash model (AUC about 0.6) can still help there. On the core, the bar is p* of 0.48 for 30-day windows, against a base of 0.33.

### Gaps
- V7ns's exposure series at each onset was not extracted (capture was measured from equity returns). An exposure-level attribution would show whether misses come from being long into calm crashes or from re-entering too early.
- The sleeve P&L in crash windows (range buy, ladder) was not separated out here. It needs the sleeve-level trip logs.

## 5. Power analysis, proper scoring and the calibration plan

### Takeaway
With BTC's 33-43 independent crash episodes, a test that the model beats a vol-plus-trend baseline of AUC 0.65 by ΔAUC 0.05 has only 35-44% power at α = 0.05, and 10-16% at α = 0.005 (Holm-like). Some other thresholds:
- ΔAUC 0.03 needs about 200-400 episodes for 74-96% power at α = 0.05.
- Only ΔAUC 0.10 is detectable with 43-94 events.
- Showing AUC > 0.5 at all with 80% power takes 28-30 events for AUC 0.65, or 52-55 at α = 0.005.

Forward BTC data accrues about 2.5 −20%/30d episodes a year, so 30 forward events take more than 10 years. Pooled traditional-market vol-scaled events (about 300) are the only realistic route to a powered test. BTC can only confirm sign and calibration. Use the log score as primary, Brier with its decomposition and reliability by era as secondary, and AUC as a check. Infer with episode-clustered bootstrap or DeLong.

### Cited Findings
- **Events needed for 80% power to show AUC > 0.5** (one-sided Hanley-McNeil z test; π = event share among independent windows). — `code/power.py`; method: [Hanley & McNeil, Radiology 1982](https://doi.org/10.1148/radiology.143.1.7063747)

| π, α | AUC 0.60 | AUC 0.65 | AUC 0.70 | AUC 0.75 | AUC 0.80 |
|---|---|---|---|---|---|
| π 0.14, α 0.05 | 63 | 28 | 15 | 9 | 6 |
| π 0.14, α 0.005 | 119 | 52 | 28 | 17 | 10 |
| π 0.21, α 0.05 | 68 | 30 | 16 | 10 | 6 |
| π 0.21, α 0.005 | 127 | 55 | 30 | 18 | 11 |

- **Power to beat a baseline of AUC 0.65** (binormal simulation, 1,500 runs; paired DeLong for AUC; Diebold-Mariano on Brier and log loss; true probabilities known, so these are upper bounds). Power at one-sided α = 0.05 / α = 0.005, π = 0.21. — `code/power.py`; methods: [DeLong et al., Biometrics 1988](https://doi.org/10.2307/2531595); [Diebold, JBES 2015](https://doi.org/10.1080/07350015.2014.983236)

| ΔAUC | 15 events | 33 events | 43 events | 94 events | 200 events | 400 events |
|---|---|---|---|---|---|---|
| 0.03 (AUC) | 0.16 / 0.03 | 0.22 / 0.04 | 0.27 / 0.07 | 0.46 / 0.15 | 0.74 / 0.39 | 0.94 / 0.72 |
| 0.05 (AUC) | 0.22 / 0.04 | 0.35 / 0.10 | 0.41 / 0.12 | 0.70 / 0.32 | 0.94 / 0.72 | 1.00 / 0.96 |
| 0.10 (AUC) | 0.38 / 0.11 | 0.66 / 0.30 | 0.77 / 0.41 | 0.96 / 0.82 | 1.00 / 0.99 | 1.00 / 1.00 |
| 0.05 (Brier DM) | 0.21 / 0.04 | 0.33 / 0.07 | 0.39 / 0.10 | 0.68 / 0.28 | 0.90 / 0.66 | 1.00 / 0.95 |
| 0.05 (log DM) | 0.24 / 0.06 | 0.36 / 0.10 | 0.42 / 0.14 | 0.71 / 0.33 | 0.92 / 0.72 | 1.00 / 0.97 |

  π = 0.14 gives very similar numbers (for example ΔAUC 0.05 at 43 events: 0.44 / 0.16; at 94 events: 0.72 / 0.35). The Brier-score DM test is slightly less powerful than the log-score or AUC tests.
- **Event supply** (§1, §3):
  - BTC 2014-2026: 33 F30 events, 94 F7, 24 E30.
  - Deriv era: 15 F30, 43 F7.
  - BVOL era: 7 F30, 17 F7.
  - Pooled 1.5 sd/30d: 301 traditional-market and 26 crypto clusters (since 2018-06).
  - Forward rate about 2.5 F30 a year (2014-2026 mean 2.57; post-ETF 2.47).
- **Proper scoring rules** (the log score and the Brier score are strictly proper) are the basis for forecast evaluation and estimation. — [Annual Review of Statistics 2025](https://doi.org/10.1146/annurev-statistics-042424-050626)
- **Brier decompositions** (reliability, resolution, uncertainty) are documented in the probability-score literature. — [Decompositions of the mean probability score, OBHP 1982](https://doi.org/10.1016/0030-5073(82)90237-9)
- **DM tests compare forecasts, not models.** Diebold warns that DM tests "were not intended for comparing models". This matters when the forecasts come from estimated models with shared training windows. — [Diebold 2015](https://doi.org/10.1080/07350015.2014.983236)

### Inferences
**Scoring and calibration plan for the PREREG:**
- **Unit of observation.** One forecast per non-overlapping H-day block, or daily forecasts with episode-clustered (block) bootstrap. Report the number of independent episodes beside every metric.
- **Primary metric.** Mean log score difference vs Layer 0 (vol only) and vs the expanding base rate.
- **Secondary metrics.** Brier skill score with the reliability/resolution split; reliability diagrams with 5 bins, per era (2014-17, 2018-21, 2022-23, post-ETF); AUC and precision-recall (rare events); calibration slope and intercept.
- **Economic metric.** For the sleeve gate and the core cut: sleeve CVaR and maxDD, and core CAGR, maxDD and CVaR, judged by the charter rule (at least V7ns CAGR − 1 point).
- **Inference.**
  - Paired DeLong for AUC.
  - Diebold-Mariano with HAC variance on per-block score differences. Read it as a forecast comparison and refit nothing after looking.
  - Cluster bootstrap by date cluster for pooled cross-asset tests, so co-crashes count once.
- **Pass thresholds should match power.**
  - BTC alone: require only (i) the same sign as the pooled result and (ii) reliability-slope CI covering 1. A significance demand would be a coin flip.
  - Pooled traditional markets: require Δlog-score > 0 with a cluster-bootstrap 95% CI excluding 0.
  - Any core action: requires both, plus the economic rule.
- **Multiplicity.** Put all crash-model tests into one Holm family with derivatives_positioning H1-H8, volatility_regimes H3 and H6, and the earlier positioning tests. Count every variant (charter §6).
- **Forward monitoring.** Run a weight-0 crash monitor from now, logging daily P(E7, E30, F7, F30) with fixed scoring dates (for example quarterly). It is a calibration alarm, not a proof device: about 2.5 F30 episodes a year means more than 10 years to 30 events.

### Gaps
- Power was computed for a binormal model with known probabilities. Real tests estimate weights (more noise) and use overlapping windows, so the event counts needed are lower bounds.
- Power for the economic test (maxDD on one path) cannot be computed this way. MaxDD has an effective sample of a handful of cycles. Prefer CVaR over episode outcomes.

## Candidate hypotheses

| id | idea | source(s) | evidence grade | requires | testable now on the charter's data | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| crash_tail_model-H1 | **Price-and-vol fragility layer transfers across assets.** Run-up/explosiveness (1y-return expanding 90th percentile, or PSY BSADF above its 95% critical value) and calm compression (σ̂ in the bottom decile of 2 years for ≥ 20 days) raise P(1.5 sd/30d) beyond the vol-only Layer 0 | Greenwood-Shleifer-You 2019; Goetzmann-Manninen-Tyler 2026 (booms → volatility in both tails); Phillips-Shi-Yu 2015; volatility_regimes-H6; bot's 2020 drawdown from calm | P / ? | none (traditional data downloaded here; S&P 500 and gold optional on owner's PC) | yes | Development: NASDAQ 1971+, Nikkei 1949+, WTI 1986+ (FRED). Transfer: 8 alts as one block. Confirmation: BTC 2014-2026. Metric: mean log-score difference vs Layer 0, plus Brier skill score; the mirror event (+1.5 sd/30d run-up) is reported too, to tell a tail signal from a volatility signal. Benchmark: Layer 0 (HAR σ̂ / trailing σ plus expanding base rate). Pass: pooled traditional-market Δlog-score > 0 with date-cluster-bootstrap 95% CI excluding 0 (Holm); the lift on crashes larger than on run-ups; BTC the same sign with a reliability-slope CI covering 1. Otherwise drop the layer. |
| crash_tail_model-H2 | **IV/VRP layer, two-sided.** The IV index minus HAR σ̂ (VRP) in its extreme deciles changes 30-day crash probability beyond Layer 0. Sign not assumed: stress vs complacency | Bekaert-Hoerova (VIX decomposition); Schmeling et al. (carry ↔ IV and skew); derivatives_positioning-H4 | P / ? | none | yes | Data: VIX/S&P 500 proxy (NASDAQ or the FRED SP500 10-year series), VXN/NASDAQ 2001+, OVX/WTI 2007+, GVZ (gold later); BTC/ETH confirmation with Deribit DVOL 2021-03-24+ and BVOL 2023-06+. Metric: Δlog-score and AUC for E30 by VRP decile vs Layer 0. Pass: pooled two-sided p < 0.05 (Holm) in one pre-declared tail, with the same sign in the crypto DVOL sample. The sign found sets the sign used in the unified model; if it fails, IV stays out of the model. |
| crash_tail_model-H3 | **Out-of-sample replication of "Crypto Carry" Table 8.** The 1-month BTC (and ETH) basis predicts more negative realized skewness of daily returns over the next 1 and 3 months, and lower 3-month spot returns, after the paper's sample ended (January 2022) | Schmeling-Schrimpf-Todorov (BIS WP 1087, Table 8: OKEx skew 1m −0.21 (0.06), 3m −0.14 (0.04)); BNP 2008 | P | none | yes | Data: Binance coin-margined/USDT-margined quarterly klines, interpolated to a constant 1-month basis (or 30-day average funding as a pre-declared second proxy), with Bitstamp/Binance spot, 2022-02-01 to 2026-11-30, BTC and ETH. Metric: the same regressions as the paper (standardized basis, Newey-West lags equal to the horizon), plus the logit of the E30 event on basis. Benchmark: zero slope. Pass: BTC 1-month and 3-month realized-skew slopes negative with t ≤ −2. Report the ETH result and the 2024+ (post-ETF) subsample without a separate pass; a positive or zero slope is reported as a failed replication (decay). |
| crash_tail_model-H4 | **Unified crypto model** (Layer 0 + F1 carry extreme + F2 leverage build-up, β fixed a priori at +0.4 log-odds per flag) gives better-calibrated P(F7, F30) than Layer 0 on BTC and ETH pooled | derivatives_positioning-H1/H7 (same family); BIS WP 1087; Amberdata/K33 (weak) | P / ? | none | yes | Data: Binance funding (BTC 2020-01+, ETH 2020-01+), quarterly basis 2020-09+, OI metrics (BTC 2020-09+, ETH 2021-12+), Coin Metrics supply, Bitstamp/Binance daily. Walk-forward with no fitted weights except online recalibration. Metric: Δlog-score and Brier reliability by era vs Layer 0; date-cluster bootstrap. Pass: Δlog-score CI excluding 0 and calibration slope CI covering 1 in both 2020-09..2023-12 and 2024+. Expected underpowered (about 25-40 date clusters), so the likely outcome is forward shadow only. |
| crash_tail_model-H5 | **Post-crash and post-flush state.** After a ≥ 3 sd daily drop (all assets) or a detected OI flush (crypto), the next 7-day and 30-day vol-scaled crash frequency is not above what Layer 0 implies (it may be lower). This supports "do not sell into the flush" and rules out treating the flush as extra crash risk | Brunnermeier-Nagel-Pedersen ("losses reduce future crash risk"); Goetzmann-Kim; arXiv 2607.27070; derivatives_positioning-H6 | P | none | yes | Data: NASDAQ, Nikkei, WTI, BTC and alts daily (all assets); Binance 5-minute OI for flush detection (BTC 2020-09+). Metric: observed / Layer-0-predicted E7 and E30 frequency in the 30 days after the trigger; date-cluster bootstrap. Pass (two-sided): ratio CI either below 1 (then a "do not de-risk after a flush" guard is supported) or containing 1 (no extra risk). A ratio CI above 1 rejects the guard. |
| crash_tail_model-H6 | **Sleeve gate.** Amber/Red states of the unified model (or of Layer 0 alone if H1-H4 fail) pause new short-vol sleeve buys (range buy on idle cash, harvest-ladder bids). This improves sleeve CVaR and maxDD vs always-on and is no worse than always-off (v7z) | vol_targeted_core.md (v7z: MaxDD −49.0% vs −65.5%); volatility_regimes-H5 | P | none | yes | Data: frozen V7 run with the range bid (Bitstamp minutes 2014-2026), the earlier v7z code path. Metric: account CAGR, maxDD and CVaR(95) of daily returns; sleeve P&L in crash windows. Benchmark: V7ns (range bid always on) and v7z (always off). Pass: maxDD and CVaR better than V7ns at CAGR ≥ V7ns − 1 point, and CAGR ≥ v7z's. Thresholds (1.25× and 2× base rate) fixed in PREREG. Shadow first. |
| crash_tail_model-H7 | **Core partial cut.** When the model is Red (P above 2× base) and V7ns is long, hold 50% of V7ns's target. Expected to fail; tested once to close the question | Break-even analysis here (p* = 0.48 for −20%/30d windows vs base 0.33); BIS carry; failures of vol targeting and the brake | ? | none | yes | Data: frozen V7 code with a target hook (the vol_core run_ctrl.py pattern), 2014-2026, walk-forward from 2018 with the model frozen. Metrics: (i) the precision of Red days on crash-window days; (ii) CAGR, maxDD and CVaR vs V7ns. Pass: precision ≥ the pre-computed p* for the matching window definition (0.48 for F30), AND maxDD and CVaR better at CAGR ≥ V7ns − 1 point, AND the Holm-adjusted bootstrap p < 0.05 on ΔCVaR. Otherwise mark [N] and never retry variants. |
| crash_tail_model-H8 | **Calibration under regime shift.** Online-recalibrated crash probabilities stay calibrated after the ETF break (reliability slope within [0.7, 1.3], calibration-in-the-large within ±25% of the observed rate). The same model without recalibration does not | Base-rate shift here (F7 rate 13.5% → 7.1%; E30 rate 8.6% → 12.2% post-ETF); Gibbs-Candès ACI; volatility_regimes-H2 | E (method) / P | none | yes | Data: BTC 2014-2026 and pooled traditional markets. Metric: calibration slope and intercept and the observed/predicted ratio per era, for Layer 0 with and without online recalibration. Pass: the recalibrated version meets the tolerance in every era of BTC and in at least 80% of traditional-market decades. Used as a safety requirement for any live crash monitor, not as a trading rule. |

## Recommendations

| id | idea | area | what it needs from the owner |
|---|---|---|---|
| crash_tail_model-R1 | **Event registry in PREREG.** Four primary definitions (E7 1.0 sd/7d, E30 1.5 sd/30d vol-scaled; F7 −10%/7d, F30 −20%/30d fixed, on closes), the declustering rule (merge runs separated by fewer than H days), and the episode lists from §1. Fixed before any predictor is conditioned on outcomes. Report every result with its independent-episode count and by era. | research hygiene | nothing |
| crash_tail_model-R2 | **Reverse validation order.** Develop on traditional markets (NASDAQ, Nikkei, WTI, VIX/VXN/OVX), check transfer on the alts as one block, and confirm on BTC with the spec frozen. Count crypto alts by date cluster, not by asset (208 asset-episodes = 35 clusters). | research method | optional: download S&P 500 and gold daily history from stooq on the PC (stooq was unreachable here) |
| crash_tail_model-R3 | **The crash model acts on short-vol sleeves first.** Pause new range-buy and ladder bids and widen offsets in Amber/Red. Allow any core action only through H7, with the break-even precision written into the pass rule. Never add exposure, leverage or shorts. Keep steps binary. | safety / money rules (V0.11 money-rule bot) | approval before any live gate (24-hour rule) |
| crash_tail_model-R4 | **Scoring standard for every probabilistic forecaster in the bot.** Log score primary; Brier with reliability/resolution; reliability diagrams per era; AUC and PR secondary; paired DeLong or HAC Diebold-Mariano; date-cluster bootstrap. A forecast without a calibration report gets weight 0. | forecast science / rule enforcement | nothing |
| crash_tail_model-R5 | **Power gate.** Do not run a BTC-only significance test for a crash input with fewer than about 30 independent events, or claim ΔAUC below 0.10 from BTC alone (power 0.35-0.44 for ΔAUC 0.05 at 33-43 events). Such tests go to the forward shadow or to the pooled cross-asset design. | research hygiene | nothing |
| crash_tail_model-R6 | **Weight-0 crash monitor from now.** Log daily P(E7, E30, F7, F30), Layer-0 inputs and flag states with point-in-time timestamps, score quarterly, and alarm if the observed/predicted ratio leaves its band (H8). Purpose: a calibration alarm and owner information, not a proof (about 2.5 F30 events a year). | continuous learning / monitoring | run on the PC with the bot (no extra cost) |
| crash_tail_model-R7 | **Download now (all free and reachable here):** Deribit DVOL for BTC and ETH (2021-03-24+), ETHBVOL (2023-06-20+), Binance ETH funding (2020-01+) and ETH metrics (2021-12+), quarterly klines for BTC and ETH (2020-09+), FRED VIX/VXN/OVX/GVZ/NASDAQ/Nikkei/WTI. Store them in the research cache with source and retrieval date. Record that Kraken funding history covers only about 1 year. | data | nothing (on the PC: stooq S&P 500 and gold) |
| crash_tail_model-R8 | **USD risk card.** Show P(crash) next to its base rate (for example "F30 next 30 days: 18% vs a 17% base rate"), the HAR-EVT worst day for the current exposure, and V7ns's historical crash capture (about two-thirds of buy-and-hold losses). State plainly that a high reading is not an instruction to sell the core. | owner communication | nothing |
| crash_tail_model-R9 | **One Holm family.** crash_tail_model H1-H8 together with derivatives_positioning H1-H8, volatility_regimes H3 and H6, and the earlier 10 positioning tests; every variant counted (deflated Sharpe for economic tests). Run H3 (the out-of-sample carry replication) first: it is the cheapest test with the clearest prior. | research hygiene | nothing |
| crash_tail_model-R10 | **Library entries:** Schmeling-Schrimpf-Todorov (Crypto Carry, WP 1087 and Management Science 2026); Brunnermeier-Nagel-Pedersen 2008; Greenwood-Shleifer-You 2019; Goetzmann-Manninen-Tyler 2026; Goetzmann-Kim (Negative Bubbles); Chen-Hong-Stein 2001; Daniel-Moskowitz 2016; Diks-Hommes-Wang 2018; Phillips-Shi-Yu 2015; Hurst-Ooi-Pedersen 2017; Cederburg et al. 2020; Shu-Zhu 2020; Wheatley et al. 2019; Liu-Shu-Zhu 2024; Johansen-Sornette 2001; McNeil-Frey 2000; Hanley-McNeil 1982; DeLong et al. 1988; Diebold 2015. | knowledge library | nothing |
