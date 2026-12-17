# V7 quantitative audit: where its returns come from, how robust it is, and what that means for growing a $56 account

**How the numbers were made (read this first).** I computed everything below myself on 2026-12-12, using the bot's own frozen code and the public Bitstamp minute store. Nothing in the repository was changed.
- **Data:** `data/hist/btc.sqlite`, 8,052,007 minutes, ending 2026-12-09 04:43 UTC.
- **Engine build:** the same as `research_V0.04/r_v004.py engine_on_real_minutes()`, with one config change: `exchange='cex'` and `paper_fee='exchange'`. That makes `E.EXCH='cex'` = {maker 0.15%, taker 0.25%, slippage 0.05%}.
- **V7 run:** `E.decide_v7(..., '2016-01-01', hist=True)`, starting with $1,000.
- **Variants:** called `W7.simulate(...)` in memory with the same quarterly trips, rate and funding, changing only keyword arguments.
- **Where the scripts and outputs live:** `/tmp/claude-0/s/396923183262/scratchpad/v7audit/` (files `build.py`, `analyze.py`, `alts.py`, `alts2.py`, `smallacct.py`, `small2.py` and the matching `results_*.json`). The scratchpad can be wiped, so every number that matters is also written out in these notes.

**Two modelling limits apply to every V7 number here:**
1. Funding = 0. The test home has no `funding_binance.csv`; the build log shows "funding rows 0".
2. After 2026-05-23 the core ran in "reduced" on-chain mode. The frozen `cm_btc.csv` ends that day and there is no `cm_live.csv`; the engine log shows `mode: 'reduced'`.

**Periods used:**
- "Pre-vault" = 2016-01-01 to 2025-12-11.
- "Vault" = 2025-12-12 to 2026-12-09, the last 365 days, as defined in [V0.05 PREREG](/home/user/0.01/BTC_Bot_Live/research_V0.05/PREREG.md). Vault results are always reported separately.
- Unless stated otherwise, returns are what $1,000 became, CAGR, max drawdown, and Sharpe on daily returns ×√365.
- "t" is the t-statistic of the daily return difference. Arithmetic, Newey-West (NW, 10 lags) and log versions are labelled.

Short names for sources:
- [V7code](/home/user/0.01/BTC_Bot_Live/frozen/reverse_bot_v7.py)
- [engine](/home/user/0.01/BTC_Bot_Live/app/engine.py) (decide_v7 at line 1215, core_E at line 1066)
- [build](/tmp/claude-0/s/396923183262/scratchpad/v7audit/build.log)
- [R_v7](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_v7.json)
- [R_alts](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_alts.json)
- [R_alts2](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_alts2.json)
- [R_small](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_small.json)
- [R_small2](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_small2.json)
- [R_reg](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_regimes.json)
- [yearly](/tmp/claude-0/s/396923183262/scratchpad/v7audit/yearly_compare.csv)
- [audit](/home/user/0.01/BTC_Bot_Live/app/eval_baseline_v991.json)
- [README](/home/user/0.01/BTC_Bot_Live/README.txt)
- [RES05](/home/user/0.01/BTC_Bot_Live/research_V0.05/RESULTS.md)
- [seeds](/home/user/0.01/BTC_Bot_Live/research_V0.04/out/seed_standings.json)
- [livebot](/home/user/0.01/BTC_Bot_Live/app/livebot.py)

## 1. V7's yearly returns, drawdown, exposure and trades, against buy-and-hold BTC (2016-2026), before and after the freeze

### Takeaway
At cex paper fees, $1,000 in V7 from 2016-01-01 became $578,424 by 2026-12-09 (CAGR 78.9%, max drawdown −66.4%, Sharpe 1.40). Buy-and-hold became about $109,000 (CAGR 53.6%, max drawdown −83.4%, Sharpe 0.98).

V7 trailed BTC in every bull year (2016, 2017, 2019, 2020, 2021, 2023, 2024). It won by turning the bear years (2018, 2022, 2026) and the flat year 2025 into small losses or gains. V7's freeze date is not written down anywhere. Everything up to about 2026-11-12 is effectively in-sample, and the only post-freeze window is 27 days long.

### Cited Findings
- **What V7 is:** V6 (the V3 core target, a self-tuning range bid, interest on idle cash = 3-month T-bill rate minus 1 point, exchange fees) plus a short sleeve. When the confirmed core target is ≤25% at the start of a day, V7 holds a short perpetual worth 50% of the portfolio, at 0.10% a side. Funding is booked, but basis, margin calls and exchange risk are not modelled. — [V7code](/home/user/0.01/BTC_Bot_Live/frozen/reverse_bot_v7.py)
- **How the core target is built:** the average of an ML target (`gal_targets`) and a trend basket, rounded to steps of 25 points. It is forced to at least 75% when the MVRV-based value percentile is below 10%, and capped at 50% when it is above 90%. A new level is adopted only after it holds 5 days in a row (`confirm(E,5)`). — [engine core_E](/home/user/0.01/BTC_Bot_Live/app/engine.py); [V3 confirm](/home/user/0.01/BTC_Bot_Live/frozen/reverse_bot_v3.py)
- **The run's inputs:** data to 2026-12-09; EXCH = cex {fm 0.0015, ft 0.0025, slip 0.0005}; funding rows 0; the rate file ends 2025-12-19 at 3.53% and is carried forward; on-chain mode was 'reduced' (last on-chain day 2026-05-23, 203 days old). — [build](/tmp/claude-0/s/396923183262/scratchpad/v7audit/build.log)

**Yearly table.** 2026 runs to Dec 9. Returns are measured from the previous year-end. "Net exp" = average net BTC exposure (long minus short); "Long exp" = average gross long share; "Tgt" = average core target; "Short d" = days with the short open; "Tgt chg" = core target changes; "Core / Bid / Short" = core orders, bid fills and short trades; "Turnover" = traded dollars ÷ average portfolio value; "Int" = interest earned as a % of average value. Source: [R_v7 'yearly'](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_v7.json)

| Year | V7 % | BTC % | V7 MDD | BTC MDD | Net exp | Long exp | Tgt | Short d | Tgt chg | Core / Bid / Short | Turnover | Int % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2016 | 63.8 | 124.3 | −27.7 | −29.8 | 83.0 | 83.0 | 77.5 | 0 | 13 | 17 / 8 / 0 | 14.2× | 0.00 |
| 2017 | 794.6 | 1332.4 | −30.1 | −35.1 | 86.6 | 87.3 | 75.1 | 5 | 17 | 41 / 24 / 2 | 34.4× | 0.02 |
| 2018 | −15.9 | −73.3 | −48.3 | −81.4 | 26.9 | 47.1 | 35.4 | 166 | 17 | 40 / 16 / 12 | 29.0× | 0.52 |
| 2019 | 73.5 | 93.6 | −49.5 | −48.7 | 79.9 | 79.9 | 74.6 | 0 | 11 | 24 / 8 / 0 | 15.4× | 0.18 |
| 2020 | 214.8 | 305.1 | −47.0 | −52.8 | 83.8 | 83.8 | 80.6 | 0 | 11 | 19 / 5 / 0 | 5.7× | 0.03 |
| 2021 | 42.7 | 59.4 | −37.9 | −53.2 | 52.8 | 61.5 | 55.4 | 66 | 20 | 53 / 20 / 8 | 32.8× | 0.00 |
| 2022 | 40.7 | −64.2 | −17.9 | −67.0 | 16.0 | 35.6 | 32.1 | 187 | 13 | 24 / 8 / 8 | 22.0× | 0.80 |
| 2023 | 88.0 | 155.7 | −16.3 | −20.1 | 61.2 | 69.9 | 69.8 | 64 | 16 | 26 / 0 / 6 | 9.4× | 1.17 |
| 2024 | 59.8 | 121.0 | −33.7 | −26.2 | 61.3 | 70.1 | 67.5 | 60 | 14 | 24 / 8 / 6 | 19.6× | 1.21 |
| 2025 | 17.1 | −6.3 | −20.7 | −32.2 | 49.4 | 60.6 | 50.8 | 91 | 12 | 14 / 22 / 3 | 41.3× | 1.25 |
| 2026* | 21.8 | −45.8 | −21.6 | −55.6 | 28.3 | 44.0 | 37.2 | 133 | 12 | 18 / 14 / 9 | 32.3× | 1.32 |

**Period summaries** — [R_v7 'periods'](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_v7.json)
- **Pre-vault:** V7 CAGR 85.2%, MDD −66.4%, Sharpe 1.44, volatility 52.8%. Hold: 71.4%, −83.4%, 1.13, volatility 68.2%. Average net exposure 60.5%, gross long 68.1%. Paper orders: about 28 core orders a year, about 12 bid fills a year, about 4.5 short trades a year, and 14.5 target changes a year. Hold trades once.
- **2018-2021:** V7 60.4% / −66.4% / 1.10. Hold 36.1% / −81.4% / 0.79.
- **2022 to pre-vault end:** V7 48.1% / −33.7% / 1.28, volatility 35.5%. Hold 18.3% / −67.0% / 0.58. Net exposure 47.8%.
- **Vault (reported separately):** V7 +26.1%, MDD −21.6%, Sharpe 1.04, volatility 25.7%. BTC −48.8%, MDD −55.6%. V7 net exposure 25.9%, gross long 43.0%. V7 vs hold: arithmetic t 2.01 (NW 1.70), log t 2.19.

**V7 vs hold, statistical tests**
- On daily returns, pre-vault: arithmetic t −0.13 (−1.6 points a year), log t +0.64 (+7.7 log points a year). Since 2022: arithmetic t 0.73, log t 1.07 (+22.5 log points a year). — [R_v7 'layer_t' v7-hold](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_v7.json)
- Block-bootstrap Sharpe difference, V7 vs hold, at cex fees: pre-vault 0.30 [−0.01, 0.65], P(≤0)=0.055; 2022 to pre-vault end 0.70 [−0.12, 1.39], P=0.087. — [R_alts2 'bootstrap'](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_alts2.json)
- The audit's version (0.25%/0.25% fees, to its own end date): 0.83 [−0.06, 1.46], P=0.068. — [test_v993_evaluate.py](/home/user/0.01/BTC_Bot_Live/tests/test_v993_evaluate.py)

**The audit baseline gives different numbers.** It used the 'account' paper fee: 0.25% maker and 0.25% taker by default. — [audit](/home/user/0.01/BTC_Bot_Live/app/eval_baseline_v991.json); [livebot fee_model_from](/home/user/0.01/BTC_Bot_Live/app/livebot.py)
- V7 from 2016: final $954,942, CAGR 87.9%, MDD −54.0%, Sharpe 1.51.
- Its yearly figures: 2016 67.6, 2017 1027.6, 2018 −17.9, 2019 59.9, 2020 302.6, 2021 60.7, 2022 15.7, 2023 94.9, 2024 66.2, 2025 6.7, 2026 30.1.
- Its exposure: average target 61.1%; 14.1% of days at target 0; 144 target changes; 560 orders.

**Freeze date and the post-freeze window**
- The changelog starts at 7.1. The README describes "V7: the main account (V6 + 50% short when the core target ≤25%)" in the section for versions 6.6-7.9. The 7.2 fix uses the example timestamp 20261112-11:30. Research 8.1, "written 2026-11-14", already uses "the bot's own V7 daily history to 2026-11-14". — [CHANGELOG](/home/user/0.01/BTC_Bot_Live/CHANGELOG.txt); [README](/home/user/0.01/BTC_Bot_Live/README.txt) (line ~1305, ~1427); [8.1 PREREG](/home/user/0.01/BTC_Bot_Live/research_8.1/PREREG.md)
- Pre-freeze (2016-01-01 to 2026-11-13): V7 81.0% / −66.4% / 1.42; hold 59.3% / −83.4% / 1.03.
- Post-freeze (2026-11-13 to 2026-12-09, 27 days): V7 −8.5% (MDD −10.9%) vs BTC −30.6% (MDD −37.0%), net exposure 22.6%. — [R_v7 'periods'](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_v7.json)

### Inferences
- V7 behaves like a downside-protected, lower-volatility BTC exposure, not a return booster. Pre-vault, its arithmetic daily excess over hold is about zero (t −0.13), yet its CAGR is 13.8 points higher.
  - The gap is variance drag. Hold's σ²/2 ≈ 0.682²/2 = 23.3 points a year; V7's ≈ 0.528²/2 = 13.9 points.
  - The ~9.4-point difference matches the +7.7 log-point excess plus the −1.6 arithmetic gap.
- Because V7's design certainly saw 2016-2026-11 and possibly part of the vault year, no clean out-of-sample V7 record exists. The 27 post-freeze days are too few for any inference. The vault is out-of-sample only for choices made in V0.05, not for V7's own rules.
- Fees change V7's headline numbers a lot. Going from 0.25%/0.25% to 0.15%/0.25% moves the final value from $955k to $578k and the max drawdown from −54% to −66%. A lower maker fee should not make results worse, so this points to path-dependence in the range-bid's quarterly setting choice (see section 3).

### Gaps
- No documented V7 freeze date. The ≤2026-11-12 bound is my inference from the 7.2 example timestamp and the 8.1 pre-registration.
- My vault V7 uses reduced on-chain mode after 2026-05-23. The README says live on-chain data would have raised the target on 46 days since 2026-08-25. — [README](/home/user/0.01/BTC_Bot_Live/README.txt) (line ~396-407)
- Funding is excluded from the short sleeve.

## 2. Return decomposition: BTC exposure in trends vs range-bid sleeve vs short sleeve vs interest vs costs

### Takeaway
Almost all of V7's return is being long BTC at a time-varying exposure.

Pre-vault, long BTC contributed +71.4 of 75.7 arithmetic points a year. Of that, +58.9 came on uptrend days (above the 200-day average). Exposure timing (the covariance of exposure with BTC returns) added about +25.6 points a year on top of a +46.8-point "average-exposure beta" part.

Measured by switching each part off (counterfactual layers, CAGR):
- **Short sleeve:** +6 to +7 points pre-vault, and about +30 in the vault.
- **Interest:** about +1 point a year (+1.5 to 1.8 since 2022).
- **Range bid:** −4 to −5 points pre-vault at cex fees, but +5.4 since 2022.
- **Costs:** 5.3 arithmetic points a year (zero fees would add about 11 CAGR points pre-vault).

In the vault the core alone made −0.3%. V7's +26% came almost entirely from the short sleeve.

### Cited Findings
**Exposure-weighted daily decomposition** (arithmetic, annualized, % points a year). Long = btc(t−1)·ΔP/V(t−1); short = −short(t−1)·ΔP/V(t−1); interest and funding come from the days table; residual = trade-day and intraday P&L, including range-bid fills, net of costs. Costs are estimated from the ledger (core 0.30% a side; bid buys 0.15%, sells 0.30%; short 0.10%). Source: [R_v7 'decomp'](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_v7.json)

| Component | Pre-vault | 2022 to pre-vault end | Vault |
|---|---|---|---|
| Total | 75.69 | 45.90 | 26.62 |
| Long BTC | 71.42 | 34.17 | −12.66 |
| Short sleeve | 0.96 | 2.94 | 26.30 |
| Interest | 0.52 | 1.12 | 1.47 |
| Residual (after costs) | 2.79 | 7.67 | 11.51 |
| Estimated costs | −5.29 | −5.31 | −8.83 |
| … core costs | −1.95 | −1.99 | −1.92 |
| … bid costs | −3.13 | −3.04 | −6.51 |
| … short costs | −0.22 | −0.29 | −0.41 |

**Trend split** (uptrend = close above the 200-day average, known at the prior close) — [R_v7](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_v7.json)
- Pre-vault: 65.6% of days were uptrend. Long contribution: +58.89 on uptrend days, +12.54 on downtrend days. Short contribution: −2.44 uptrend, +3.39 downtrend. Average net exposure: 76.8% on uptrend days, 29.3% on downtrend days. BTC's arithmetic return: 99.6% a year on uptrend days, 34.9% on downtrend days.
- 2022 to pre-vault end: exposure 68.4% vs 18.0%; BTC +57.8% vs −7.8% a year; long contribution +26.05 vs +8.12; short contribution −2.71 vs +5.66.
- Vault: 23.4% uptrend days; exposure 71.9% vs 11.7%; BTC +20.7% vs −79.1% a year.

**Beta vs timing**, using mean(e·R) = mean(e)·mean(R) + cov(e,R) on net exposure — [R_v7](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_v7.json)

| Period | Beta part | Timing part |
|---|---|---|
| Pre-vault | 46.81 (60.5% × 77.37) | +25.57 |
| 2022 to pre-vault end | 14.88 | +22.23 |
| Vault | −14.36 | +28.00 |

**Counterfactual layers** (CAGR, %). core_norf = core only, no interest, no bid, no short; v6c = core + interest; v7s = core + interest + short; core_bid_norf = core + bid; v7n = V7 without interest. Source: [R_v7 'layers'](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_v7.json)

| Layer path | Pre-vault | 2022 to pre-vault end | Vault |
|---|---|---|---|
| core_norf | 82.2 | 35.5 | −0.3 |
| + interest (v6c) | 83.2 | 37.0 | 1.4 |
| + short (v7s) | 89.2 | 42.7 | 32.1 |
| + bid = V7 | 85.2 | 48.1 | 26.3 |
| *other order:* core + bid | 77.5 | 40.9 | −4.9 |
| … + short (v7n) | 84.2 | 46.4 | 24.5 |
| … + interest = V7 | 85.2 | 48.1 | 26.3 |
| hold | 71.4 | 18.3 | −49.0 |
| V7 with zero fees | 96.3 | 51.6 | 29.7 |
| core with zero fees | 85.8 | 38.2 | 1.7 |

**t-statistic of each layer on daily log differences** (NW t in parentheses) — [R_v7 'layer_t'](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_v7.json)

| Layer | Pre-vault | Since 2022 | Vault |
|---|---|---|---|
| Interest | +0.55 pts/yr, t 34.9 (11.1) | +1.17 | +1.63, t 11.0 |
| Short | +3.26, t 0.89 (0.95) | +4.02, t 0.65 | +26.41, t 1.80 (1.55) |
| Bid | −2.16, t −0.38 (−0.48) | +3.73, t 0.79 | −4.44, t −0.19 |
| Costs (zero fees vs V7) | +5.84, t 2.17 (2.68) | +2.35, t 0.52 | +2.64, t 0.26 |
| Core alone vs hold | +6.06, t 0.54 | +13.55, t 0.82 | +66.96, t 1.67 |

**Short sleeve episodes, 2016-2026** — [R_v7 'short_episodes'](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_v7.json)
- 27 episodes: 14 gained (sum ≈ +100% of portfolio), 13 lost (sum ≈ −56%).
- Best: 2022-04-11 to 07-10 (BTC −50.7%, +20.1%); 2018-03-13 to 04-05 (+12.8%); 2018-11-19 to 12-07 (+12.2%); 2026-11-21 to 12-08 (+10.1%); 2026-01-28 to 03-13 (+9.9%).
- Worst: 2021-09-25 to 10-08 (BTC +26.0%, −13.5%); 2024-01-23 to 02-13 (BTC +25.7%, −12.5%); 2024-07-07 to 07-23 (−8.7%); 2017-07-15 to 07-19 (−7.3%).

**Earlier repository findings that agree**
- V7n vs V7 over the 380 days before the vault: t −26.38, −1.81 points. V7s vs V7: t +0.23, +7.47 points. Core only (v6c) vs V7: t −1.29, −23.03 points. — [seeds](/home/user/0.01/BTC_Bot_Live/research_V0.04/out/seed_standings.json)
- In the vault, V7n vs V7: t −26.13, −1.76 points. — [RES05](/home/user/0.01/BTC_Bot_Live/research_V0.05/RESULTS.md)

### Inferences
- The core's value is mostly the trend-timing covariance: about 22-28 points a year in every sub-period, and positive even in the vault. It comes from being about 77% invested in uptrends vs about 29% in downtrends. This is what a trend filter does, with an on-chain value override layered on top.
- The short sleeve is V7's second engine. It is profitable in bear phases and painful in V-shaped reversals: win rate 52%, average win about twice the average loss. Its statistical support is weak (t ≈ 0.9 pre-vault), but it supplied essentially all of V7's vault return.
- The range-bid sleeve is the least robust part:
  - Its sign flips by period: −2.2 log points a year pre-vault, +3.7 since 2022, −4.4 in the vault.
  - Its sign flips by fee assumption: at 0.25%/0.25% the audit has V7 − V7s = 87.9 − 83.3 = +4.6 CAGR points, while at cex fees I get 85.2 − 89.2 = −4.0. — [audit](/home/user/0.01/BTC_Bot_Live/app/eval_baseline_v991.json)
  - It causes about 60% of V7's estimated trading costs.
- Interest is small but perfectly deterministic: t 11-35, roughly the rate (T-bill − 1 point) times the cash share. It is the one component a live record can "detect" within days.

### Gaps
- Funding on the short was not modelled (0 rows). [RES05](/home/user/0.01/BTC_Bot_Live/research_V0.05/RESULTS.md) reports average Binance funding (cash-and-carry) of 3.1% a year in 2026 to November and 5.1% in 2025. Rough inference: a 50% short open ~37% of vault days would have earned about +0.5 points a year.
- The residual mixes range-bid intraday P&L with the P&L of new core positions on their trade day. The days table has no separate bid-BTC column, so the bid's gross edge is only measured by counterfactual (with path-dependence).

## 3. Robustness: by regime, sub-period, start date, and parameter sensitivity

### Takeaway
V7's edge is concentrated in down-trending regimes, and it lags in up-trending ones. Upside capture is 71% and downside capture 37% (monthly, pre-vault). Over rolling 365-day windows it is ahead of BTC only 41% of the time. It beats hold in CAGR for every start year from 2017 to 2022, but not for starts in 2023 or 2024 (measured to 2025-12-11).

Within its own parameter neighbourhood, the frozen values are at or near the in-sample optimum. Confirm = 5 days beats 1, 3 and 10. None of the in-memory variants differs from V7 with |t| ≥ 2 on daily returns, except fees (zero fees, t 2.27) and the deterministic interest haircut.

The fee schedule changes the max drawdown by 11 points (−55.5% to −66.4%), through the range bid.

### Cited Findings
**Regimes** (causal 30-day volatility tercile × 100-day trend, from `evaluate.regimes`). V7 vs hold, excess annualized (t) — [R_reg](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_regimes.json)
- Pre-vault, V7: high-vol/down +29.3 (0.53); high-vol/up −26.7 (−1.05); low-vol/down +3.4 (0.08); low-vol/up −10.4 (−1.08); mid-vol/down +15.9 (0.35); mid-vol/up −3.2 (−0.19).
- Pre-vault, core alone: high/down −7.2; high/up −29.5; low/down −3.0; low/up −9.6; mid/down +26.4; mid/up −9.6.
- Vault, V7: high/down +115.2 (0.87); low/down +107.1 (1.36); low/up +54.9 (1.02); mid/down +117.6 (1.06); mid/up −14.5 (−0.64).
- The audit's 2016 regime table (0.25% fees) shows the same pattern: down regimes +18 to +30, high-vol/up −26.0 (t −1.05). — [audit 'regimes_2016'](/home/user/0.01/BTC_Bot_Live/app/eval_baseline_v991.json)

**Bull / bear / flat years**
- Bull years (BTC > +50%), V7 vs BTC: 2016 63.8 vs 124.3; 2017 794.6 vs 1332.4; 2019 73.5 vs 93.6; 2020 214.8 vs 305.1; 2021 42.7 vs 59.4; 2023 88.0 vs 155.7; 2024 59.8 vs 121.0.
- Bear years: 2018 −15.9 vs −73.3; 2022 +40.7 vs −64.2; 2026 +21.8 vs −45.8.
- Flat year: 2025 +17.1 vs −6.3. — [R_v7 'yearly'](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_v7.json)

**Capture and rolling windows** — [R_reg](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_regimes.json)
- Pre-vault, 119 months: up-capture 70.9%, down-capture 37.2%. Worst month: V7 −23.2%, BTC −37.6%. Negative months: V7 41.2%, BTC 42.9%.
- Rolling 365-day windows: V7 ahead of BTC in 40.9% of them. Median V7 − BTC = −11.7 log points; p10 −35.6; p90 +98.0. The core alone is ahead in 42.1% of windows.

**Drawdowns** — [R_v7 'dd_episodes'](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_v7.json)
- V7 max drawdown −66.4%: peak 2019-06-26, trough 2020-03-12, recovered 2020-11-17.
- The same window without the bid (core_norf, v6c, v7s, core+short): −49.5%, recovered 2020-10-22.
- core+bid and v7n: −66.4%. So the range bid added about 17 points of drawdown in the March 2020 crash.
- Since 2022: V7 −33.7% (2024-05-20 to 08-05), core −29.8%, v7s −34.1%, hold −67.0%.

**Start-date robustness** (CAGR to 2025-12-11, V7 vs hold; MDD; Sharpe) — [R_v7 'start_dates'](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_v7.json)

| Start | V7 CAGR | Hold CAGR | V7 MDD | Hold MDD | V7 Sharpe | Hold Sharpe |
|---|---|---|---|---|---|---|
| 2017 | 87.0 | 66.5 | −66.4 | −83.4 | 1.44 | 1.08 |
| 2018 | 52.4 | 27.0 | | | 1.11 | 0.70 |
| 2019 | 67.7 | 59.0 | | | 1.31 | 1.05 |
| 2020 | 67.4 | 53.8 | −47.0 | −76.7 | | |
| 2021 | 47.0 | 26.5 | −37.9 | −76.7 | | |
| 2022 | 48.1 | 19.2 | −33.7 | −67.0 | 1.28 | 0.60 |
| 2023 | 51.1 | 79.5 | −33.7 | −32.2 | 1.31 | 1.47 |
| 2024 | 32.1 | 49.6 | −33.7 | −32.2 | 0.93 | 1.07 |

Daily arithmetic t vs hold ranged from −1.25 to +0.69.

**Parameter sensitivity**, all other parameters frozen. Pre-vault CAGR / MDD / Sharpe, vault return, and arithmetic t of the daily difference vs V7 over pre-vault. V7 itself: 85.2 / −66.4 / 1.44, vault +26.1%, 620 orders. Source: [R_v7 'sensitivity'](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_v7.json)

| Group | Variant | CAGR | MDD | Sharpe | Vault | t | Note |
|---|---|---|---|---|---|---|---|
| Short size | 0.25 | 82.2 | −66.4 | 1.41 | 10.8 | −0.92 | |
| | 0.75 | 87.5 | −66.4 | 1.45 | 42.8 | 0.92 | |
| | 1.0 | 89.3 | −66.4 | 1.44 | 61.1 | 0.93 | |
| Short trigger | short_below 0 | 85.3 | | | 26.1 | 0.08 | |
| | short_below 0.5 | 71.4 | −58.5 | 1.47 | 32.3 | −1.75 | |
| Bid share | 0.25 | 88.8 | −54.1 | 1.56 | 31.2 | −0.18 | |
| | 0.5 | 87.9 | −58.6 | 1.53 | 30.1 | | |
| Core confirm days | 1 | 64.1 | −64.2 | 1.20 | 1.1 | −1.54 | 1,645 orders |
| | 3 | 73.4 | −65.2 | 1.31 | 14.4 | −1.11 | |
| | 10 | 78.4 | −60.7 | 1.35 | 15.9 | −0.39 | |
| Bid trigger | eps 0 | 84.1 | | | | −1.09 | |
| | eps 0.002 | 84.9 | | | 16.3 | −0.30 | |
| Interest haircut | 0 | 85.7 | | | | | deterministic |
| | 0.02 | 84.8 | | | | | deterministic |
| Short cost | perp_cost 0.2% | 84.8 | | | 25.6 | | |
| Volume caps | capd 0.02-1.0; caps 0.2-0.5 | 85.2 | | | 26.1 | | identical to V7 |
| | caps 0.05 | 85.2 | | | 34.3 | | |
| Fees | zero | 96.3 | −65.4 | 1.53 | 29.5 | 2.27 | |
| | Binance 0.1/0.1 | 88.3 | −65.9 | 1.47 | 31.0 | 1.33 | |
| | cex with maker 0 | 84.6 | −66.2 | 1.43 | 28.9 | −0.24 | |
| | Bitstamp 0.3/0.4 | 87.7 | −55.5 | 1.47 | 8.9 | 0.19 | |

The volume caps (capd, caps) never bind for a $1,000 account.

### Inferences
- Robustness by regime is asymmetric by design. V7 should be expected to trail BTC in most 12-month windows of a bull market (59% of windows pre-vault) and to win big in bear markets. Judging it over short live windows will mostly reflect the regime, not skill.
- Confirm = 5 being the best of {1, 3, 5, 10}, and short_below = 0.25 being better than 0.5, suggests that the frozen parameters are an in-sample optimum. The real-time edge is likely smaller than the backtest.
- Within-family improvements that look attractive in-sample are bigger shorts and a smaller bid share:
  - short = 1.0: +4.1 CAGR points, vault +61%.
  - bid share 0.25: +3.6 CAGR points, 12 points less drawdown.
  - Both have |t| < 1 vs V7, and a bigger short adds tail risk that is not modelled (squeezes, margin calls, funding). Treat them as hypotheses, not upgrades.
- Moving the maker fee 0.15% → 0% lowered V7's pre-vault CAGR (85.2 → 84.6), and Bitstamp's higher fees raised it (87.7) while cutting MDD to −55.5. This non-monotonicity shows the range bid's quarterly re-selection from closed trips is path-dependent, close to noise at the portfolio level.

### Gaps
- I could not perturb the core's internals: ML `gal_targets`, `trend_basket` lookbacks, `th=0.2`, the 10%/90% value-percentile override, the 25-point rounding, the 2% rebalance threshold. They are inside `core_E`/`M.*` or numba engines and are not exposed as keyword arguments. Only the confirm days were varied, by overriding `Prep.Ec` in memory.
- I did not rerun V8 (vol-scaled V7). The repository seed gives t −0.23, −0.33 points over 380 days. — [seeds](/home/user/0.01/BTC_Bot_Live/research_V0.04/out/seed_standings.json)
- Sensitivity t-values are not adjusted for multiple testing. About 30 variants were tried, so |t| ≈ 2 is expected by chance about once.

## 4. Simple transparent alternatives on the same data and costs (exploration only, not validated strategies)

### Takeaway
On the same Bitstamp daily closes, with V7's core cost (0.30% a side) and V7's interest on cash, no simple rule beat V7 pre-vault. The rules tested were:
- 50/50 rebalanced at 40/60 bands
- a 200-day moving average rule
- an equal-weight ensemble of the 50/100/200-day moving averages
- an equal-weight ensemble of 30/90/180-day momentum
- a constant 61% mix

The best simple rule, the moving-average ensemble, made 71.0% CAGR / −63.4% MDD / Sharpe 1.33, against V7's 85.2% / −66.4% / 1.44. Its t vs V7 was −1.06 (NW −1.19); the bootstrap Sharpe difference was 0.10 [−0.17, 0.38].

V7's own core target, traded at daily closes (83.4% / −49.7% / 1.54), shows that the core, not the sleeves, carries V7.

In the vault the trend rules were roughly flat (+4% to +6%), 50/50 lost 25%, and V7 made +26%.

### Cited Findings
**Method:** a target weight decided at the close of day t−1 and traded at that close; 0.30% of traded notional; cash earns V7's rate (T-bill − 1 point, never below 0, previous day's rate) or nothing ("noint"). Bands: hold never rebalances; 50/50 at 40/60; constant 61% at 51/71; other rules trade when the weight is ≥2 points off target. — [alts.py](/tmp/claude-0/s/396923183262/scratchpad/v7audit/alts.py)

**Pre-vault** (CAGR / MDD / Sharpe; arithmetic t vs V7 (NW); points a year vs V7; trades a year) — [R_alts](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_alts.json)

| Rule | CAGR | MDD | Sharpe | t vs V7 (NW) | Pts/yr vs V7 | Trades/yr |
|---|---|---|---|---|---|---|
| Hold | 71.4 | −83.4 | 1.13 | +0.13 (0.13) | +1.6 | 0.1 |
| 50/50 band 40-60 | 40.7 | −56.7 | 1.15 | −3.72 (−3.82) | −35.5 | 2.7 |
| MA200 | 63.1 | −67.5 | 1.17 | −1.09 (−1.10) | −11.9 | 6.4 |
| MA ensemble 50/100/200 | 71.0 | −63.4 | 1.33 | −1.06 (−1.19) | −10.0 | 36.9 |
| Momentum ensemble 30/90/180 | 68.8 | −65.0 | 1.30 | −1.29 (−1.44) | −11.2 | 51.5 |
| Constant 61% | 49.9 | −62.9 | 1.18 | −2.90 | | 2.7 |
| MA200 25%/75% | 53.3 | −60.4 | 1.22 | −2.72 | | |
| V7's target at closes (replica) | 83.4 | −49.7 | 1.54 | −0.78 | | 31.5 |
| V7 (reference) | 85.2 | −66.4 | 1.44 | | | |
| V7n (reference) | 84.2 | | | | | |
| Core alone (reference) | 82.2 | −49.5 | 1.53 | | | |

**2018-2021** (CAGR / MDD / Sharpe, t vs V7): hold 36.1 / −81.4 / 0.79 (t −0.21); 50/50 27.4 / −53.7 / 0.81 (t −2.09); MA200 10.4 / −64.9 / 0.46 (t −1.85); MA ensemble 46.0 / −59.0 / 0.99 (t −0.79); momentum ensemble 36.7 / −60.8 / 0.86 (t −1.29). V7 60.4 / −66.4 / 1.10; core alone 69.8 / −49.5 / 1.29. — [R_alts](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_alts.json)

**2022 to pre-vault end** (CAGR / MDD / Sharpe, t vs V7): hold 18.3 / −67.0 / 0.58 (t −0.73); 50/50 14.5 / −39.2 / 0.65 (t −2.03); MA200 30.0 / −33.1 / 0.90 (t −0.89); MA ensemble 24.6 / −30.8 / 0.83 (t −1.50); momentum ensemble 22.2 / −30.3 / 0.77 (t −1.70); constant 61% 15.8 / −46.3 / 0.61; replica 36.9 / −29.2 / 1.11 (t −1.31). V7 48.1 / −33.7 / 1.28; core alone 35.5 / −29.8 / 1.08. — [R_alts](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_alts.json)

**Vault, reported separately** (return / MDD, t vs V7): hold −48.8% / −55.6% (t −2.01); 50/50 −25.3% / −30.0% (t −2.28); MA200 +4.3% / −17.8% (t −0.91); MA ensemble +5.5% / −12.2% (t −0.92); momentum ensemble −10.9% / −16.3% (t −1.75); constant 61% −30.8%; replica +1.5% / −18.5% (t −1.36). V7 +26.1% / −21.6%; core alone −0.3% / −18.7%. — [R_alts](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_alts.json)

**Without interest**, each rule loses about 0.6-1.8 CAGR points (for example MA200: pre-vault 62.3 vs 63.1; since 2022 28.9 vs 30.0; vault +2.4% vs +4.4%). — [R_alts](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_alts.json)

**Long/short versions** (50% short when "out", 0.30% a side, no interest on short proceeds; CAGR / MDD / Sharpe, log t vs V7) — [R_alts2](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_alts2.json)

| Rule | Pre-vault | Since 2022 | Vault |
|---|---|---|---|
| MA200 long/short | 48.3 / −78.9 / 0.96, t −1.43 | 28.3 / −42.5 | 36.9 / −18.0 / 1.21, t +0.22 |
| MA ensemble long/short | 59.5 / −71.0 / 1.15, t −1.11 | 17.0 | 33.3 / −16.1 |
| V7 target − 50% short when target ≤25% (replica, no bid) | 89.8 / −49.7 / 1.58, t +0.40 | 43.1, t −0.60 | 29.4 |

**Bootstrap Sharpe differences** (blocks of 30 days, 4,000 draws) — [R_alts2 'bootstrap'](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_alts2.json)

| Pair | Pre-vault | 2022 to pre-vault end |
|---|---|---|
| V7 vs MA ensemble | +0.10 [−0.17, 0.38], P 0.267 | +0.45 [−0.10, 0.98], P 0.09 |
| V7 vs MA200 | +0.27 [−0.06, 0.61], P 0.096 | +0.38 [−0.24, 0.99], P 0.173 |
| Core alone vs MA ensemble | +0.20 [−0.04, 0.41], P 0.091 | +0.25 [−0.06, 0.62], P 0.095 |
| V7 vs core alone | −0.09 [−0.24, 0.09], P 0.787 | +0.20 [−0.13, 0.50], P 0.185 |
| MA ensemble vs hold | +0.20 [−0.08, 0.52], P 0.125 | +0.25 [−0.38, 0.73], P 0.329 |

**The audit's benchmarks** (0.25% fees, monthly 50/50, from 2016): 50/50 33.9% / −56.2% / 1.04; MA200 56.6% / −67.4% / 1.11; hold 58.5% / −83.4% / 1.03. — [audit](/home/user/0.01/BTC_Bot_Live/app/eval_baseline_v991.json)

### Inferences
- Simple trend rules get most of the way to V7's core. The MA ensemble's Sharpe is within 0.1-0.2 of V7 pre-vault, and its trend-timing behaviour is the same mechanism. V7's core adds roughly 6-11 points a year pre-vault, but with t ≈ 1. A simple ensemble is a credible, transparent fallback, not an improvement.
- Simple shorting rules fail outside bear years. They whipsaw in 2018-2021: MA200 long/short −11.5% CAGR in that period. V7's short only works because it is gated by the 5-day-confirmed core target ≤25%. The replica that combines V7's target with the short and drops the bid (89.8% / −49.7% / 1.58) dominates V7 pre-vault. That again points at the range bid as V7's weakest link (exploration; t +0.40).
- None of these comparisons reaches the loop's t ≥ 2.5 bar either way, except the 50/50 and constant-mix rules, which are clearly worse.

### Gaps
- My alternatives trade at daily closes, while V7 trades at the start of the day on 5-minute bars, with a volume cap and its own threshold. The replica's −0.78 t vs V7 reflects both the sleeves and this execution difference.
- Short costs in my long/short rules use 0.30% (spot) instead of V7's 0.10% perpetual cost. No funding is included.
- The lookback choices (50/100/200; 30/90/180) were not optimized. They are conventional, but any selection among rule families inflates apparent edges.

## 5. Small-account effects: a $56 account with a ~$13 minimum order following V7's target changes

### Takeaway
None of V7's target changes is too small for a $56 account. V7's target moves in steps of 25 points, and 25% × $56 = $14 is just above the $13 minimum. What a $56 account cannot follow are V7's drift rebalances: half of V7's paper core orders, about 2% moves, worth $1-6 at this size. Skipping them costs almost nothing (tracking error 0.7-2.4% a year).

The cliff is just below the current size. Under about $52 a 25-point step falls under $13, and at $40 tracking costs 2.5-4.6 points a year, with 8-15% of days more than 10 points off target.

The large gaps between the real account and V7 come from elsewhere:
- no short sleeve in spot (≈26 of V7's ≈26.6 vault points)
- no interest (≈1.8 points a year)
- money parked in the harvest ($50 of $56 per the README)

### Cited Findings
**Target levels and changes** — [R_small](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_small.json)
- Days at each target level (2016-2026): 0% → 586; 25% → 186; 50% → 1,563; 75% → 403; 100% → 1,257.
- Target changes, pre-vault: 144 (14.5 a year). Sizes: 25 points ×55, 50 ×82, 75 ×5, 100 ×2.
- Since 2022 (to pre-vault end): 55 changes (13.9 a year): 15 / 35 / 3 / 2.
- Vault: 12 changes: 25 points ×2, 50 ×7, 75 ×3.
- At account sizes of $56, $100, $200, $500 and $1,000, 0.0% of target changes are below $13 or below $6.5.

**V7's paper core orders as a share of the portfolio** — [R_small](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_small.json)
- Pre-vault: 282 core orders, 141 on target-change days and 141 drift rebalances. Median order = 23.3% of the portfolio. At $56, 49.6% of core orders are below $13 and 48.2% below $6.5; these are the drift rebalances.
- Since 2022: 88 orders (55 target changes / 33 drift), 39.8% below $13 at $56.
- Vault: 18 orders (12 / 6), 33.3% below $13.
- Range-bid buys are a median 50.1% of the portfolio pre-vault (87.5% since 2022, 89.6% in the vault). Only 0.9% of them would be below $13 at $56.
- Short orders are about 50% of the portfolio (2.2% below $13 at $56).

**The live rule** (from the live code):
- A gap ≥ the minimum trades in full.
- A gap between half the minimum and the minimum becomes one minimum-size order (×1.02), unless it would reverse the core's last trade within 3 days.
- A smaller gap waits, and is rechecked hourly.
- The core is declared "too small" when 25% of its capital is below half the minimum.
- A code comment notes that on the real account, between 14.11 and 2.12, 10 of 19 core fills were minimum-size and 11 of 18 reversed the previous one within 36 hours. — [livebot `_core` and `explain`](/home/user/0.01/BTC_Bot_Live/app/livebot.py)

**Constant-size simulation.** The account is held at $A each day (returns-based), follows V7's daily core target with the live rule, pays 0.30% a side and earns no interest. It is compared with the same target followed with V7's 2% rule at unlimited size. Source: [R_small2](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_small2.json)

| Period | Size | CAGR | Reference CAGR | Log gap (pts/yr) | Tracking error | Trades/yr | Days >10 pts off |
|---|---|---|---|---|---|---|---|
| Pre-vault | $56 | 84.3 | 82.2 | +1.11 | 2.37 | 16.8 (3.9 min-size) | 1.6% |
| | $40 | 76.0 | 82.2 | −3.50 | 4.15 | | 15.3% |
| | $26 | 77.3 | 82.2 | −2.78 | 5.58 | | 13.3% |
| | $100 | | | −0.30 | 1.49 | | |
| | $1,000 | | | −0.31 | 0.42 | 83.7 (45.3 min-size) | |
| Since 2022 | $56 | 35.6 | 35.9 | −0.21 | 0.66 | 14.2 | 0% |
| | $40 | | | −2.51 | 2.84 | | 8.2% |
| | $26 | | | −2.29 | 5.0 | | 11.0% |
| Vault | $56 | +1.4 | −0.1 | +1.51 | 0.65 | | |
| | $40 | −4.7 | | −4.64 | | | 13.2% |

At unlimited size the reference makes 32.8 trades a year pre-vault.

**Account context from the README**
- The real account's harvest held $50 of $56 in the 11.12 backup. If authority is off, that money lags V7. — [README](/home/user/0.01/BTC_Bot_Live/README.txt) (line ~23)
- The paper V7 earns interest that the CEX.IO account does not, so even a perfect copy lags (t ≈ −26). — [README](/home/user/0.01/BTC_Bot_Live/README.txt) (lines ~8-11); [RES05](/home/user/0.01/BTC_Bot_Live/research_V0.05/RESULTS.md)
- A real-money short requires a derivatives account and a lab-approved short rule. 0 of 386 short rules passed; R6b (half of V7's short) passed at the edge of the gate. — [KNOWN_LIMITS](/home/user/0.01/BTC_Bot_Live/KNOWN_LIMITS.txt) (line ~56)

### Inferences
- At $56 the minimum order is not what holds back tracking of V7's core: target changes are tradable and skipped drift costs about 0 ± 1 point a year. The real risk is a small drawdown. A ~7% loss pushes the account under $52, where every 25-point step becomes a rounded-up minimum order. Below $26 steps fall under half the minimum and are skipped.
- For larger accounts, the live rule's "round up from half the minimum" trades drift far more often than V7's 2% rule: 84 vs 33 trades a year at $1,000, with no tracking benefit. That is a small, avoidable cost leak once the account grows.
- The core cannot replicate V7's short sleeve or its interest. Against V7 as shown on paper, a perfectly executed spot core gives up about 1.8 points a year of interest plus the short's 3-4 points a year in normal times, and much more in bear years: in the vault, core alone −0.3% vs V7 +26.1%.

### Gaps
- My simulation checks once a day at the close, while the live bot rechecks hourly and uses limit-then-market execution. Measured maker fee 0% and about 4 bp per core trade at the 4-hour wait are documented in [README](/home/user/0.01/BTC_Bot_Live/README.txt) and [exec_study](/home/user/0.01/BTC_Bot_Live/research_V0.04/out/exec_study.json) but were not simulated here.
- I did not read the real account's state (the task excludes it). Its $56 / $50-harvest split comes only from the README text.

## 6. Implications: is improving on V7 realistic, and where is the leverage for growing the real account?

### Takeaway
Beating V7 by a statistically verifiable margin with a different trading rule is not realistic on the bot's time scales. Any structurally different variant has a tracking error of 11-38 points a year vs V7, so confirming a 5-points-a-year edge at t ≥ 2.5 would take about 18 to 370 years of data.

The detectable, controllable levers are deterministic or structural:
- **Costs:** zero fees vs cex paper is worth about +11 CAGR points pre-vault, t 2.2.
- **Interest:** about 1-1.8 points a year, t 11-35.
- **Not diluting the core:** the $50 in the harvest.
- **The bear-market short sleeve:** if a derivatives account were ever permitted.
- **Deposits:** at $56, a 5-points-a-year edge is worth $2.80 a year.

### Cited Findings
**Tracking error and statistical power vs V7** (daily log differences, pre-vault). "Years" = years of data needed for t = 2.5 on a 5-points-a-year edge. Source: [R_power](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_power.json)

| Variant | Tracking error (pts/yr) | Observed excess (log pts/yr) | Years for t = 2.5 at 5 pts/yr |
|---|---|---|---|
| V7n | 0.1 | −0.5 | — (t = 2.5 reached in about 21 days) |
| Binance fees | 4.1 | +1.7 | 4.3 |
| Zero fees | 8.5 | +5.8 | 18 |
| short = 1.0 | 11.4 | +2.2 | 32 |
| bid share 0.25 | 13.6 | +1.9 | 46 |
| v7s | 18.1 | +2.2 | 82 |
| confirm 3 | 18.8 | −6.6 | 88 |
| core_norf | 19.1 | −1.7 | 91 |
| MA ensemble | 30.9 | −8.0 | 238 |
| MA200 | 35.4 | −12.7 | 314 |
| Hold | 38.3 | −7.7 | 367 |

**How the bot's own loop judges candidates**
- It requires 14 live days that do not contradict the history, plus t ≥ 2.5 vs V7. V8 starts at t −0.23, V7-without-bid at +0.23, core-only at −1.29, V7-without-interest at −26.4. — [README](/home/user/0.01/BTC_Bot_Live/README.txt) (V0.04 section)
- Every price-direction rule tested through V0.05 failed its bar. The strongest crowd-positioning signal had t −1.83 vs a bar of 3.14. — [RES05](/home/user/0.01/BTC_Bot_Live/research_V0.05/RESULTS.md)

**Measured levers**
- Interest: +0.55 / +1.17 / +1.63 points a year in pre-vault / since 2022 / vault (t 11-35). — [R_v7](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_v7.json)
- Costs: zero fees vs cex +5.8 log points a year, t 2.17 (NW 2.68) pre-vault. Binance fees +3.1 CAGR points. — [R_v7](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_v7.json)
- The execution study found that a limit order for 1 to 4 hours, then market, costs about 3-4 bp per core trade vs 27 bp immediate, at the measured maker fee of 0%. — [exec_study](/home/user/0.01/BTC_Bot_Live/research_V0.04/out/exec_study.json)
- Short sleeve: +3.3 log points a year pre-vault (t 0.89), +26.4 in the vault (t 1.80). — [R_v7](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_v7.json)
- Range bid at full share: −2.2 log points a year pre-vault, +17 points of extra drawdown in 2020, sign flips with fee assumption. — [R_v7](/tmp/claude-0/s/396923183262/scratchpad/v7audit/results_v7.json); [audit](/home/user/0.01/BTC_Bot_Live/app/eval_baseline_v991.json)

### Inferences
**The judging rule cannot see a real edge.** With tracking errors of 11-38 points a year, a 14- to 56-day live verdict at t ≥ 2.5 vs V7 can essentially only be passed by luck or by deterministic differences such as fees and interest. "Improving on V7" through new price rules should be expected to produce noise verdicts. The loop's bar will rarely be met legitimately.

**Growth levers for the real account, ordered by expected impact per unit of evidence:**
1. **Capital.** At $56, edges are worth cents to a few dollars a year: 5 points a year = $2.80. Growth of the real account is dominated by deposits, and by staying above the roughly $52 level where 25-point steps remain tradable.
2. **Put idle capital into the core.** $50 of $56 sits in the harvest; the README calls this the biggest lever the user controls.
3. **Execution cost.** Maker-first execution is already in place. Keep the live rule from over-trading drift as the account grows.
4. **Interest on idle cash** (about 1.8 points a year), if any venue or product offers it safely. This is outside the bot's scope.
5. **The short sleeve.** It is the largest single component in bear years but is unavailable in spot. It carries unmodelled squeeze and funding risk, and is statistically weak pre-vault.

**The range-bid sleeve is the clearest candidate for down-weighting.** It is noisy, cost-heavy, adds drawdown and is fee-path-dependent. Any such change would still need to pass the bot's pre-registered test, and the power table says no live window will prove it either way. The argument has to rest on risk reduction (drawdown −66 → −50 to −54) and lower cost, not on a t vs V7.

### Gaps
- The power table assumes independent daily differences. With autocorrelation (NW t is close to plain t here), the required years are similar.
- I did not evaluate an interest-bearing cash option for the real account or its counterparty risk; that is out of scope for this market-data-only audit.
- I did not compute the effect of deposits or contributions on the goal, because the account's goal amount and timeline were not in the materials I read.
